"""Drive a vanilla Minecraft server through Sunhaven's in-game tests (see plan.json). Run from a folder holding
server.jar; the datapack in ./pack is installed into the test world first. Prints PASS/FAIL per check."""
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
plan = json.load(open(os.path.join(HERE, 'plan.json')))

os.makedirs('world/datapacks', exist_ok=True)
shutil.copytree(os.path.join(HERE, 'pack'), 'world/datapacks/sunhaven', dirs_exist_ok=True)
open('eula.txt', 'w').write('eula=true\n')
open('server.properties', 'w').write('\n'.join([
    'level-type=minecraft\\:flat', 'online-mode=false', 'spawn-protection=0', 'view-distance=4',
    'simulation-distance=4', 'difficulty=normal', 'spawn-monsters=true', 'max-tick-time=-1', '']))

proc = subprocess.Popen(['java', '-Xmx4G', '-jar', 'server.jar', 'nogui'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, bufsize=1)
lines = queue.Queue()
log = open('server_console.log', 'w')


def pump():
    for line in proc.stdout:
        log.write(line)
        log.flush()
        lines.put(line.rstrip('\n'))


threading.Thread(target=pump, daemon=True).start()


def wait_for(pattern, timeout=600):
    end = time.time() + timeout
    got = []
    while time.time() < end:
        try:
            line = lines.get(timeout=1)
        except queue.Empty:
            if proc.poll() is not None:
                raise SystemExit('server died')
            continue
        got.append(line)
        if re.search(pattern, line):
            return got
    raise SystemExit(f'timed out waiting for {pattern!r}')


def send(cmd):
    proc.stdin.write(cmd + '\n')
    proc.stdin.flush()


n = [0]


def run(cmd, timeout=120):
    """Run one command and return the console lines it printed."""
    n[0] += 1
    tag = f'MARK{n[0]}'
    send(cmd)
    send(f'say {tag}')
    got = wait_for(rf'\[Server\] {tag}\b', timeout)
    return [g for g in got if 'MARK' not in g]


wait_for(r'Done \(', 900)
print('\n'.join(run('datapack list')))
run('datapack enable "file/sunhaven"')
run('time set midnight')
results = []


def check(test, what, ok, detail):
    results.append((test, what, ok))
    print(('PASS ' if ok else 'FAIL ') + f'[{test}] {what}: {detail}')


def items(lines_, item):
    total = 0
    for chunk in re.findall(r'\{[^{}]*\}', ' '.join(lines_)):
        if f'"{item}"' in chunk:
            m = re.search(r'count: (\d+)', chunk)
            total += int(m.group(1)) if m else 1
    return total


def sel(kind, area):
    x, y, z, dx, dy, dz = area
    return f'@e[type=minecraft:{kind},x={x},y={y},z={z},dx={dx},dy={dy},dz={dz}]'


for t in plan:
    name = t['name']
    x0, y0, z0, x1, y1, z1 = t['box']
    print(f'==== {name}')
    print(' '.join(run(f'forceload add {x0 - 16} {z0 - 16} {x1 + 16} {z1 + 16}')[-1:]))
    out = run(f'place template sunhaven:{name} {x0} {y0} {z0}', 300)
    placed = any(re.search(r'Loaded template|placed', l, re.I) for l in out) and not any('not found' in l for l in out)
    check(name, 'structure placed', placed, ' | '.join(out[-2:]))
    if not placed:
        continue
    for x, y, z, item, count in t.get('items', []):
        run(f'item replace block {x} {y} {z} container.0 with {item} {count}')
    for cmd in t.get('pre', []):
        run(cmd)
    for kind, (x, y, z) in t.get('summon', []):
        run(f'summon minecraft:{kind} {x + 0.5} {y} {z + 0.5} {{PersistenceRequired:1b}}')
    def probe(when):
        for kind in t.get('probe', []):
            area = [x0, y0, z0, x1 - x0, y1 - y0, z1 - z0]
            where = [l for l in run(f'execute as {sel(kind, area)} run data get entity @s Pos') if 'entity data' in l]
            print(f'  probe {when}: {len(where)} {kind}', '; '.join(re.sub(r'.*entity data: ', '', l) for l in where[:6]))
        for cmd in t.get('diag', []):
            print(f'  diag {when} [{cmd[:70]}]:', ' | '.join(re.sub(r'^\[[^]]*\] \[[^]]*\]: ', '', l)[-330:] for l in run(cmd)[-4:]))
    probe('after setup')
    left = t['ticks']
    while left > 0:
        step = min(left, t.get('step', 6000))
        send(f'tick sprint {step}')
        wait_for(r'[Ss]print (completed|finished)', 1800)
        left -= step
        probe(f'{t["ticks"] - left} ticks')
    for c in t['checks']:
        what = c['what']
        if 'data_blocks' in c:
            total = sum(items(run(f'data get block {x} {y} {z} Items'), c['item']) for x, y, z in c['data_blocks'])
            check(name, what, total >= c.get('min', 1), f'{total} x {c["item"]}')
        elif 'count' in c:
            k = len([l for l in run(f'execute as {sel(c["count"], c["area"])} run data get entity @s Pos') if 'entity data' in l])
            ok = (k >= c['min']) if 'min' in c else (k <= c['max'])
            check(name, what, ok, f'{k} {c["count"]}')
        elif 'data_get' in c:
            x, y, z, path = c['data_get']
            out = ' '.join(run(f'data get block {x} {y} {z} {path}'))
            check(name, what, 'zombie' in out, out[-200:])
        elif 'health_below' in c:
            x, y, z, hp = c['health_below']
            out = ' '.join(run(f'data get entity @e[type=minecraft:zombie,x={x},y={y},z={z},dx=0,dy=2,dz=0,limit=1] Health'))
            m = re.search(r'data: ([\d.]+)f', out)
            check(name, what, bool(m) and float(m.group(1)) < hp, out[-160:])
        elif 'not_block' in c:
            x, y, z, bid = c['not_block']
            out = ' '.join(run(f'execute unless block {x} {y} {z} {bid}'))
            check(name, what, 'passed' in out, out[-120:])
        elif 'block' in c:
            x, y, z, bid = c['block']
            out = ' '.join(run(f'execute if block {x} {y} {z} {bid}'))
            check(name, what, 'passed' in out, out[-120:])
        elif 'block_any' in c or 'block_all' in c:
            spots = c.get('block_any') or c.get('block_all')
            bid = c['id'] + (f'[{c["props"]}]' if 'props' in c else '')
            hits = sum('passed' in ' '.join(run(f'execute if block {x} {y} {z} {bid}')) for x, y, z in spots)
            ok = hits > 0 if 'block_any' in c else hits == len(spots)
            check(name, what, ok, f'{hits}/{len(spots)} spots')
    run(f'forceload remove {x0 - 16} {z0 - 16} {x1 + 16} {z1 + 16}')

send('stop')
try:
    proc.wait(timeout=120)
except subprocess.TimeoutExpired:
    proc.kill()
fails = [r for r in results if not r[2]]
print(f'\n{len(results) - len(fails)}/{len(results)} checks passed')
sys.exit(1 if fails else 0)
