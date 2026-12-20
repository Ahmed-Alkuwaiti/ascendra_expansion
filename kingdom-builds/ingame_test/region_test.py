"""Load the written region files (a vanilla-only cut of them, see make_region_test.py) in a real 26.1.2 server and
check what only the region writer can get wrong: lighting, heightmaps, block entities, and that the iron farm runs
straight from the saved world. Run from a folder holding server.jar."""
import glob
import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, 'region', 'plan.json')))
open('eula.txt', 'w').write('eula=true\n')
open('server.properties', 'w').write('\n'.join([
    'level-type=minecraft\\:flat', 'online-mode=false', 'view-distance=4', 'simulation-distance=4',
    'difficulty=normal', 'max-tick-time=-1', 'level-name=rworld', '']))
lines = queue.Queue()
log = open('region_console.log', 'w')


def start():
    p = subprocess.Popen(['java', '-Xmx4G', '-jar', 'server.jar', 'nogui'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, bufsize=1)

    def pump():
        for line in p.stdout:
            log.write(line)
            log.flush()
            lines.put(line.rstrip('\n'))
    threading.Thread(target=pump, daemon=True).start()
    return p


def wait_for(pattern, timeout=600):
    end, got = time.time() + timeout, []
    while time.time() < end:
        try:
            line = lines.get(timeout=1)
        except queue.Empty:
            continue
        got.append(line)
        if re.search(pattern, line):
            return got
    raise SystemExit(f'timed out waiting for {pattern!r}')


proc = None
n = [0]


def send(cmd):
    proc.stdin.write(cmd + '\n')
    proc.stdin.flush()


def run(cmd, timeout=300):
    n[0] += 1
    send(cmd)
    send(f'say MARK{n[0]}')
    return [g for g in wait_for(rf'\[Server\] MARK{n[0]}\b', timeout) if 'MARK' not in g]


# 1. make a world, then drop the written region file into its overworld region folder
proc = start()
wait_for(r'Done \(', 900)
send('stop')
proc.wait()
dirs = [os.path.dirname(f) for f in glob.glob('rworld/**/r.*.mca', recursive=True)]
over = [d for d in dirs if d.endswith('/region') and 'nether' not in d and 'the_end' not in d]
target = sorted(over, key=len)[0] if over else 'rworld/region'
print('world folders with regions:', sorted(set(dirs)), '-> using', target)
os.makedirs(target, exist_ok=True)
shutil.copy(os.path.join(HERE, 'region', 'r.2.-1.mca'), os.path.join(target, 'r.2.-1.mca'))

# 2. load it and check
proc = start()
wait_for(r'Done \(', 900)
results = []


def check(what, ok, detail=''):
    results.append(ok)
    print(('PASS ' if ok else 'FAIL ') + f'{what}: {detail}')


for (cx, cz) in P['chunks']:
    run(f'forceload add {cx * 16} {cz * 16}')
run('tick sprint 200', 120)
time.sleep(5)
ix, iz, lv = P['ix'], P['iz'], P['lv']
x, y, z = P['spawner']
out = run(f'data get block {x} {y} {z} SpawnData')
check('XP farm spawner kept its zombie SpawnData', any('zombie' in l for l in out), ' | '.join(out)[-200:])
out = run(f'data get block {ix - 2} {lv + 3} {iz - 2}')
check('iron farm hopper has its block entity', any('block data' in l for l in out), ' | '.join(out)[-160:])
for (a, b, c, mn) in P['lights']:
    pred = '{condition:"minecraft:location_check",predicate:{light:{light:{min:%d}}}}' % mn
    out = run(f'execute positioned {a} {b} {c} if predicate {pred}')
    check(f'light at {a} {b} {c} is at least {mn}', any('Test passed' in l for l in out), ' | '.join(out)[-120:])
out = run(f'execute positioned {ix} 0 {iz - 13} positioned over world_surface unless block ~ ~-1 ~ minecraft:air')
check('heightmap rebuilt (surface sits on a block, not in the air)', any('Test passed' in l for l in out), ' | '.join(out)[-120:])
# 3. the iron farm straight from the saved world
run('time set 12500')
for k in range(3):
    b = lv + 28 * k
    for px in (ix - 4, ix - 1, ix + 3):
        run(f'summon minecraft:villager {px + 0.5} {b + 12} {iz + 0.5} {{PersistenceRequired:1b}}')
    run(f'summon minecraft:zombie {ix + 0.5} {b + 12} {iz + 8.5} {{PersistenceRequired:1b}}')
box = f'x={ix - 14},y={lv - 3},z={iz - 14},dx=28,dy=90,dz=28'


def diag(when):
    for kind in ('villager', 'zombie', 'iron_golem'):
        out = [l for l in run(f'execute as @e[type=minecraft:{kind},{box}] run data get entity @s Pos') if 'entity data' in l]
        print(f'  {when}: {len(out)} {kind}', '; '.join(re.sub(r'.*entity data: ', '', l) for l in out[:9]))
    out = [l for l in run(f'execute as @e[type=minecraft:iron_golem,x={ix},y={lv + 40},z={iz},distance=..80] run data get entity @s Health') if 'entity data' in l]
    print(f'  {when}: golem health', '; '.join(re.sub(r'.*entity data: ', '', l) for l in out[:12]))
    out = [l for l in run(f'execute as @e[type=minecraft:item,x={ix},y={lv + 40},z={iz},distance=..80] run data get entity @s') if 'entity data' in l]
    print(f'  {when}: {len(out)} items lying around', '; '.join(re.sub(r'.*entity data: ', '', l)[:300] for l in out[:4]))
    for yy in range(2, 9):
        out = run(f'execute if block {ix - 1} {lv + yy} {iz - 1} minecraft:lava')
        print(f'  {when}: lava at b+{yy}?', out[-1][-30:] if out else '')
    for a2 in range(-2, 2):
        out = run(f'data get block {ix + a2} {lv + 3} {iz - 1} Items')
        print(f'  {when}: hopper {a2}:', out[-1][-160:] if out else '')
    out = [l for l in run(f'execute as @e[type=minecraft:iron_golem,x={ix},y={lv + 40},z={iz},distance=..80] run data get entity @s Pos') if 'entity data' in l]
    print(f'  {when}: {len(out)} golems within 80', '; '.join(re.sub(r'.*entity data: ', '', l) for l in out[:12]))
    out = run(f'data get entity @e[type=minecraft:villager,limit=1,sort=nearest,x={ix - 1},y={lv + 12},z={iz}] Brain.memories')
    print(f'  {when} villager memories:', ' | '.join(l[-400:] for l in out[-2:]))
    out = run(f'data get block {ix - 2} {lv + 2} {iz - 2}')
    print(f'  {when} barrel:', ' | '.join(l[-300:] for l in out[-2:]))


print('  summon output:', ' | '.join(run(f'summon minecraft:villager {ix + 0.5} {lv + 30} {iz + 13.5}')[-1:]))
run(f'kill @e[type=minecraft:villager,x={ix},y={lv + 30},z={iz + 13},distance=..2]')
# collection test on its own: an item dropped over a hopper, and a golem dropped into module 1's pit
run(f'summon minecraft:item {ix - 0.5} {lv + 4.5} {iz - 0.5} {{Item:{{id:"minecraft:iron_nugget",count:7}}}}')
run(f'summon minecraft:iron_golem {ix + 0.5} {lv + 7} {iz + 0.5}')
for step in range(6):
    run('tick sprint 100', 120)
    time.sleep(1)
    g = [l for l in run(f'execute as @e[type=minecraft:iron_golem,x={ix},y={lv + 5},z={iz},distance=..6] run data get entity @s') if 'entity data' in l]
    print(f'  pit test {step}: golem', ' | '.join(re.sub(r'.*entity data: ', '', l)[:500] for l in g[:1]))
    it = [l for l in run(f'execute as @e[type=minecraft:item,x={ix},y={lv + 5},z={iz},distance=..8] run data get entity @s') if 'entity data' in l]
    print(f'  pit test {step}: {len(it)} items', ' | '.join(re.sub(r'.*entity data: ', '', l)[:260] for l in it[:4]))
    for a2 in range(-2, 2):
        for c2 in range(-2, 2):
            for yy in (2, 3):
                out = run(f'data get block {ix + a2} {lv + yy} {iz + c2} Items')
                if out and '[]' not in out[-1] and 'Items' not in out[-1][-8:]:
                    print(f'  pit test {step}: {"barrel" if yy == 2 else "hopper"} {a2},{c2}:', out[-1][-200:])
for yy in range(1, 9):
    out = run(f'execute if block {ix} {lv + yy} {iz} minecraft:air')
    print(f'  pit column b+{yy} air?', out[-1][-12:] if out else '')
print('  gamerules:', [run(f'gamerule {g}')[-1][-60:] for g in ('doMobLoot', 'mob_drops', 'doTileDrops')])
diag('after setup')
left = 24000
while left > 0:
    send('tick sprint 3000')
    wait_for(r'[Ss]print (completed|finished)', 1800)
    left -= 3000
    diag(f'{24000 - left} ticks')
for k in range(3):
    b = lv + 28 * k
    total = 0
    for a in range(-2, 2):
        for c in range(-2, 2):
            for l in run(f'data get block {ix + a} {b + 2} {iz + c} Items'):
                for m in re.finditer(r'count: (\d+), id: "minecraft:iron_ingot"|id: "minecraft:iron_ingot", count: (\d+)', l):
                    total += int(m.group(1) or m.group(2))
    check(f'iron farm module {k + 1} made iron from the saved world', total >= 3, f'{total} ingots in 24000 ticks')
send('stop')
proc.wait(timeout=300)
errs = [l for l in open('region_console.log') if re.search(r'Tried to load a block entity|Couldn.t load chunk|Failed to load|'
                                                           r'wrong location|Recoverable errors|Exception', l)]
check('no chunk or block entity load errors in the log', not errs, ' | '.join(e.strip() for e in errs[:5])[-600:])
print(f'{sum(results)}/{len(results)} checks passed')
raise SystemExit(0 if all(results) else 1)
