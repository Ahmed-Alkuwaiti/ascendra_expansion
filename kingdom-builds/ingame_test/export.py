"""Export Sunhaven's working parts as structure files plus a test plan, for a real Minecraft 26.1.2 server to run.

    python3 ingame_test/export.py <scratchpad>       (needs map/basin_H.npy and map/basin_N.npy)

Writes ingame_test/pack/ (a datapack with one structure per test area), ingame_test/plan.json (what to place, what to
summon, how long to run and what to check) and ingame_test/all_states.json (every block state the whole build uses)."""
import json
import math
import os
import sys

import nbtlib
from nbtlib import Compound, List, Int, String

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import valley_castle as vc

DATA_VERSION = 4790


def parse(name):
    base, _, props = name.partition('[')
    out = {}
    if props:
        for kv in props.rstrip(']').split(','):
            k, v = kv.split('=')
            out[k] = v
    return base, out


def block_entity(name):
    base = name.split('[')[0]
    if base == 'minecraft:spawner':
        return Compound({'id': String('minecraft:mob_spawner'),
                         'SpawnData': Compound({'entity': Compound({'id': String('minecraft:zombie')})}),
                         'SpawnPotentials': List[Compound]([Compound({'weight': Int(1), 'data': Compound({
                             'entity': Compound({'id': String('minecraft:zombie')})})})])})
    return None


def cell(allv, w, site, x, y, z):
    """What the real world will hold at this spot once the build is written."""
    b = allv.get((x, y, z))
    if b:
        return b
    if (x, y, z) in w.carved:
        return 'minecraft:air'
    if y <= site.g(x, z) and y < site.cut.get((x, z), 10 ** 6):
        return 'minecraft:stone'                        # the real ground under the surface shell
    return 'minecraft:air'


def save_structure(path, allv, w, site, box):
    x0, y0, z0, x1, y1, z1 = box
    palette, index, blocks = [], {}, []
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                name = cell(allv, w, site, x, y, z)
                if y == y0 and name == 'minecraft:air' and (x, y, z) not in w.carved:
                    name = 'minecraft:stone'           # a floor under the whole test area so nothing leaks into the void
                if name not in index:
                    index[name] = len(palette)
                    base, props = parse(name)
                    entry = {'Name': String(base)}
                    if props:
                        entry['Properties'] = Compound({k: String(v) for k, v in props.items()})
                    palette.append(Compound(entry))
                b = {'pos': List[Int]([Int(x - x0), Int(y - y0), Int(z - z0)]), 'state': Int(index[name])}
                be = block_entity(name)
                if be is not None:
                    b['nbt'] = be
                blocks.append(Compound(b))
    root = Compound({'DataVersion': Int(DATA_VERSION),
                     'size': List[Int]([Int(x1 - x0 + 1), Int(y1 - y0 + 1), Int(z1 - z0 + 1)]),
                     'palette': List[Compound](palette), 'blocks': List[Compound](blocks), 'entities': List[Compound]([])})
    nbtlib.File(root, gzipped=True).save(path)
    return len(blocks), len(palette)


def main(S):
    H = np.load(S + '/map/basin_H.npy')
    N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
    allv, w, site, tops = vc.compose(H, N, 880, -480)
    CX, CZ = vc.CX, vc.CZ
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    P, T2 = WL + 27, WL + 18
    tests = []

    # --- iron farm
    ix, iz = next((dx, dz) for (dx, dz, k) in vc.DISTRICTS if k == 'iron')
    h = vc.DISTRICT_HALF
    lv = site.median(ix - h, iz - h, ix + h, iz + h)
    pods = [(ix + dx, lv + 12, iz + dz) for dx in (-3, 3) for dz in (-2, 2)]
    vsel = f'@e[type=minecraft:villager,x={ix - 9},y={lv + 10},z={iz - 9},dx=18,dy=6,dz=18]'
    tests.append({
        'name': 'iron_farm', 'box': [ix - 14, lv - 3, iz - 14, ix + 14, lv + 30, iz + 14],
        'pre': ['time set 12500'],                       # dusk: the villagers go to bed first, then wake up and panic
        'summon': [['villager', p] for p in pods[:3]] + [['zombie', [ix, lv + 12, iz]]],
        'ticks': 36000, 'probe': ['villager', 'zombie', 'iron_golem'],
        'diag': [f'execute as {vsel} run data get entity @s Brain.memories', 'time query gametime', 'time query day',
                 f'execute as {vsel} run data get entity @s SleepingY',
                 f'execute if block {ix - 1} {lv + 5} {iz - 1} minecraft:lava', f'execute if block {ix} {lv + 6} {iz} minecraft:oak_wall_sign'],
        'checks': [
            {'what': 'iron in the collection barrels', 'data_blocks': [[ix + a, lv + 2, iz + b] for a in (-1, 0) for b in (-1, 0)],
             'item': 'minecraft:iron_ingot', 'min': 1},
            {'what': 'villagers still alive', 'count': 'villager', 'area': [ix - 9, lv + 10, iz - 9, 18, 6, 18], 'min': 3},
            {'what': 'zombie still in its cell', 'count': 'zombie', 'area': [ix - 1, lv + 10, iz - 1, 2, 5, 2], 'min': 1},
            {'what': 'no golems escaped the platform', 'count': 'iron_golem', 'area': [ix - 30, lv - 3, iz - 30, 60, 3 + 6, 60], 'max': 0},
        ]})

    # --- XP farm chapel (45 degrees)
    cx = CX + int(round(43 * math.cos(math.radians(45))))
    cz = CZ + int(round(43 * math.sin(math.radians(45))))
    hx = cx + 3
    inside = [(dx, dz) for dx in range(-3, 4) for dz in range(-3, 4) if math.hypot(dx, dz) <= 3.4]
    zombies = [[cx + u, T2 + 1, cz] for u in (-2, -1, 0, 1, 2)]
    tests.append({
        'name': 'xp_farm', 'box': [cx - 6, WL - 2, cz - 7, hx + 14, T2 + 14, cz + 7],
        'summon': [['zombie', p] for p in zombies],
        'ticks': 1200, 'probe': ['zombie', 'drowned'],
        'diag': [f'execute if block {hx} {y} {cz} minecraft:water' for y in range(WL + 1, T2 + 3)] +
                [f'data get block {hx} {T2} {cz}', f'execute if block {hx} {T2} {cz} minecraft:oak_sign[waterlogged=true]'] +
                [f'execute if block {cx + u} {T2 + 1} {cz} minecraft:water' for u in range(-3, 5)],
        'checks': [
            {'what': 'spawner is set to zombies', 'data_get': [cx, T2 + 2, cz + 1, 'SpawnData']},
            {'what': 'zombies washed into the killing booth', 'count': 'zombie', 'area': [hx, WL + 2, cz, 0, 2, 0], 'min': 3},
            {'what': 'no zombies left in the spawner room', 'count': 'zombie', 'area': [cx - 4, T2 + 1, cz - 4, 8, 8, 8], 'max': 0},
            {'what': 'zombies in the booth are hurt by the fall', 'health_below': [hx, WL + 2, cz, 20]},
            {'what': 'drop shaft not flooded', 'not_block': [hx, WL + 8, cz, 'minecraft:water']},
            {'what': 'killing booth not flooded', 'not_block': [hx, WL + 2, cz, 'minecraft:water']},
            {'what': 'player side of the booth not flooded', 'not_block': [hx + 2, WL + 2, cz, 'minecraft:water']},
        ]})

    # --- smelting hall in the keep, and the other keep floors
    y0 = P + 15
    sx_, sz_ = CX + 2, CZ - 13
    tests.append({
        'name': 'keep', 'box': [CX - 26, P - 2, CZ - 26, CX + 26, P + 60, CZ + 26],
        'items': [[sx_, y0 + 4, sz_, 'minecraft:raw_iron', 8], [sx_, y0 + 3, sz_ - 1, 'minecraft:coal', 8]],
        'ticks': 2400,
        'checks': [
            {'what': 'auto-smelter turned raw iron into ingots', 'data_blocks': [[sx_, y0, sz_]], 'item': 'minecraft:iron_ingot', 'min': 1},
            {'what': 'enchanting table in the library', 'block': [CX, P + 27, CZ, 'minecraft:enchanting_table']},
            {'what': 'nether wart planted on soul sand', 'block_any': [[CX + 17, P + 41, CZ + dz] for dz in range(-6, 7)] +
             [[CX - 17, P + 41, CZ + dz] for dz in range(-6, 7)], 'id': 'minecraft:nether_wart'},
            {'what': 'royal bed in place', 'block': [CX + 8, P + 49, CZ, 'minecraft:red_bed']},
        ]})

    # --- sugar cane chapel (135 degrees)
    ccx = CX + int(round(43 * math.cos(math.radians(135))))
    ccz = CZ + int(round(43 * math.sin(math.radians(135))))
    cset = set(inside)
    cane = [[ccx + dx, T2 + 1, ccz + dz] for dx, dz in inside if dz % 3 and any((dx, dz + k) in cset and (dz + k) % 3 == 0 for k in (-1, 1))]
    tests.append({
        'name': 'cane_chapel', 'box': [ccx - 6, T2 - 3, ccz - 6, ccx + 6, T2 + 14, ccz + 6],
        'ticks': 2400,
        'checks': [{'what': 'sugar cane survived (every stalk next to water)', 'block_all': cane, 'id': 'minecraft:sugar_cane'}]})

    # --- crop fields
    fx, fz = next((dx, dz) for (dx, dz, k) in vc.DISTRICTS if k == 'crops')
    flv = site.median(fx - h, fz - h, fx + h, fz + h)
    corners = [[fx + ox + a, flv, fz + oz + b] for ox in (-7, 7) for oz in (-7, 7) for a in (-4, 4) for b in (-4, 4)]
    tests.append({
        'name': 'crop_fields', 'box': [fx - 14, flv - 3, fz - 14, fx + 14, flv + 6, fz + 14],
        'ticks': 2400,
        'checks': [{'what': 'farmland stays wet (crops will not pop off)', 'block_all': corners, 'id': 'minecraft:farmland',
                    'props': 'moisture=7'}]})

    # --- golem lab: the iron farm's villager pods and zombie pit on a plain open stone floor (no water, no
    # glass under them), to tell a villager problem from a spawning-platform problem
    LX, LY, LZ = 1500, 100, -300
    lab = {}
    for x in range(LX - 12, LX + 13):
        for z in range(LZ - 12, LZ + 13):
            lab[(x, LY, z)] = 'minecraft:stone'
            lab[(x, LY + 14, z)] = 'minecraft:glowstone' if (x + z) % 4 == 0 else 'minecraft:stone'
    lv = LY - 10
    for dx in (-3, 3):
        for dz in (-2, 2):
            zz = LZ + dz
            for y in range(lv + 11, lv + 15):
                for x in range(LX + dx - 1, LX + dx + 2):
                    for z in range(zz - 1, zz + 3):
                        edge = x in (LX + dx - 1, LX + dx + 1) or z in (zz - 1, zz + 2)
                        b_ = {lv + 11: 'minecraft:cut_sandstone' if edge else None,
                              lv + 12: 'minecraft:glowstone' if edge else None,
                              lv + 13: None, lv + 14: None if edge else 'minecraft:glass'}[y]
                        if b_:
                            lab[(x, y, z)] = b_
            lab[(LX + dx, lv + 11, zz)] = 'minecraft:red_bed[facing=south,part=foot]'
            lab[(LX + dx, lv + 11, zz + 1)] = 'minecraft:red_bed[facing=south,part=head]'
    for x in range(LX - 1, LX + 2):
        for z in range(LZ - 1, LZ + 2):
            mid = x == LX and z == LZ
            lab[(x, lv + 11, z)] = 'minecraft:cut_sandstone'
            if not mid:
                lab[(x, lv + 12, z)] = 'minecraft:glowstone'
            else:
                lab[(x, lv + 14, z)] = 'minecraft:glowstone'

    class _W:
        carved = set()

    class _S:
        cut = {}

        @staticmethod
        def g(x, z):
            return -999
    lab_box = (LX - 12, LY, LZ - 12, LX + 12, LY + 14, LZ + 12)
    lpods = [(LX + dx, LY + 2, LZ + dz) for dx in (-3, 3) for dz in (-2, 2)]
    labs = [('golem_lab', lab, lab_box, lpods[:3], [LX, LY + 2, LZ])]

    # two plain pens: 3 villagers loose on a stone floor with 3 beds, roofed (so the zombie never burns), the
    # zombie in the middle either behind glass or penned by a ring of fences (eye line passes over a fence)
    for name, PX, cage in (('golem_pen_glass', 1600, 'glass'), ('golem_pen_fence', 1700, 'fence')):
        pen = {}
        for x in range(PX - 6, PX + 7):
            for z in range(LZ - 6, LZ + 7):
                pen[(x, LY, z)] = 'minecraft:stone'
                pen[(x, LY + 6, z)] = 'minecraft:glowstone' if (x + z) % 3 == 0 else 'minecraft:stone'
                if max(abs(x - PX), abs(z - LZ)) == 6:
                    for y in range(LY + 1, LY + 6):
                        pen[(x, y, z)] = 'minecraft:stone'
        for k, bx in enumerate((PX - 3, PX, PX + 3)):
            pen[(bx, LY + 1, LZ - 5)] = 'minecraft:red_bed[facing=north,part=head]'
            pen[(bx, LY + 1, LZ - 4)] = 'minecraft:red_bed[facing=north,part=foot]'
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx or dz:
                    if cage == 'glass':
                        pen[(PX + dx, LY + 1, LZ + dz)] = 'minecraft:glass'
                        pen[(PX + dx, LY + 2, LZ + dz)] = 'minecraft:glass'
                    else:
                        pen[(PX + dx, LY + 1, LZ + dz)] = 'minecraft:oak_fence'
        if cage == 'glass':
            pen[(PX, LY + 3, LZ)] = 'minecraft:glass'
        labs.append((name, pen, (PX - 6, LY, LZ - 6, PX + 6, LY + 6, LZ + 6),
                     [(PX - 3, LY + 1, LZ + 4), (PX, LY + 1, LZ + 4), (PX + 3, LY + 1, LZ + 4)], [PX, LY + 1, LZ]))
    _labs.clear()
    for name, blocks, box, vil, zom in reversed(labs):
        _labs[name] = blocks
        tests.insert(0, {
            'name': name, 'box': list(box), 'lab': True,
            'pre': ['time set 12500'],
            'summon': [['villager', p] for p in vil] + [['zombie', zom]],
            'ticks': 24000, 'probe': ['villager', 'zombie', 'iron_golem'],
            'diag': [f'execute as @e[type=minecraft:villager,x={box[0]},y={box[1]},z={box[2]},dx={box[3]-box[0]},'
                     f'dy={box[4]-box[1]},dz={box[5]-box[2]}] run data get entity @s Brain.memories'],
            'checks': [{'what': 'villagers summon an iron golem', 'count': 'iron_golem',
                        'area': [box[0] - 20, box[1] - 20, box[2] - 20, 60, 60, 60], 'min': 1}]})

    os.makedirs(HERE + '/pack/data/sunhaven/structure', exist_ok=True)
    with open(HERE + '/pack/pack.mcmeta', 'w') as f:
        json.dump({'pack': {'description': 'Sunhaven in-game tests', 'pack_format': 101, 'min_format': 101, 'max_format': 101}}, f, indent=2)
    for t in tests:
        if t.get('lab'):
            n, p = save_structure(f"{HERE}/pack/data/sunhaven/structure/{t['name']}.nbt", _labs[t['name']], _W, _S, _box(t['box']))
            print(t['name'], 'blocks', n, 'palette', p)
            continue
        n, p = save_structure(f"{HERE}/pack/data/sunhaven/structure/{t['name']}.nbt", allv, w, site, _box(t['box']))
        print(t['name'], 'blocks', n, 'palette', p)
    with open(HERE + '/plan.json', 'w') as f:
        json.dump(tests, f, indent=1)
    states = sorted(set(allv.values()) | {'minecraft:stone', 'minecraft:air'})
    with open(HERE + '/all_states.json', 'w') as f:
        json.dump(states, f, indent=0)
    print('distinct block states in the whole build', len(states))


_labs = {}


def _box(b):
    x0, y0, z0, x1, y1, z1 = b
    return (x0, y0, z0, x1, y1, z1)


if __name__ == '__main__':
    main(sys.argv[1])
