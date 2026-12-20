"""Locations 2 and 3: the mesa mountain. Inside its great cave, the underground city of the kingdom; on its flat
summit, the Sun Palace, joined to the city by a shaft and a spiral stair.

The mountain here is a mock-up; with the world save the real cave and summit replace it.
"""
import math
import random

from voxel import World, render, AIR

random.seed(11)
CX, CZ = 110, 85
RX, RZ = 100, 75
TOP = 74
FLOOR = 12                      # cave floor
CAVE = dict(cx=110, cy=30, cz=85, rx=74, ry=22, rz=52)
CUT = 85

BANDS = ['terracotta', 'orange_terracotta', 'terracotta', 'yellow_terracotta', 'brown_terracotta', 'terracotta',
         'white_terracotta', 'orange_terracotta', 'light_gray_terracotta', 'red_terracotta', 'terracotta', 'orange_terracotta']


def band(y):
    return BANDS[(y // 4) % len(BANDS)] if y > 2 else 'red_sandstone'


def mesa_height(x, z):
    r = math.hypot((x - CX) / RX, (z - CZ) / RZ)
    r += 0.03 * math.sin(math.atan2(z - CZ, x - CX) * 7)
    if r <= 0.9:
        return TOP
    if r >= 1.1:
        return 0
    t = (r - 0.9) / 0.2
    h = TOP * (1 - t ** 0.6)
    if 0.45 < t < 0.6:              # a ledge part-way down
        h = TOP * 0.42
    return max(0, int(h + random.random() * 1.5))


def in_cave(x, y, z):
    c = CAVE
    if y <= FLOOR:
        return False
    return ((x - c['cx']) / c['rx']) ** 2 + ((y - c['cy']) / c['ry']) ** 2 + ((z - c['cz']) / c['rz']) ** 2 < 1.0


def terrain(w, solid_slab):
    hs = {(x, z): mesa_height(x, z) for x in range(-5, 2 * CX + 6) for z in range(-5, 2 * CZ + 6)}
    for (x, z), h in hs.items():
        if h == 0:
            w.set(x, 0, z, 'red_sand')
            continue
        nmin = min(hs.get((x + dx, z + dz), 0) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        low = 0 if solid_slab(z) else max(0, min(h - 3, nmin - 1))
        for y in range(low, h + 1):
            if in_cave(x, y, z):
                continue
            w.set(x, y, z, 'red_sand' if y == h and h == TOP else band(y))
    # the cave's own walls: rock just outside the cave, so the cutaway shows a lit hollow, not open sky
    c = CAVE
    for x in range(c['cx'] - c['rx'] - 2, c['cx'] + c['rx'] + 3):
        for z in range(c['cz'] - c['rz'] - 2, c['cz'] + c['rz'] + 3):
            for y in range(FLOOR - 2, c['cy'] + c['ry'] + 3):
                if not in_cave(x, y, z) and any(in_cave(x + dx, y + dy, z + dz)
                                                for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                    w.set(x, y, z, 'stone' if y < 20 else band(y))
    for (x, z), h in hs.items():
        if in_cave(x, FLOOR + 1, z):
            w.set(x, FLOOR, z, 'smooth_red_sandstone')
    return hs


def house(w, x, z, rnd):
    wd, dp, ht = rnd.choice((5, 6, 7)), rnd.choice((5, 6)), rnd.choice((4, 5, 6))
    wall = rnd.choice(('mud_bricks', 'cut_red_sandstone', 'white_terracotta', 'tuff_bricks'))
    w.walls(x, FLOOR + 1, z, x + wd, FLOOR + ht, z + dp, wall, floor='dark_oak_planks')
    w.windows(x, z, x + wd, z + dp, FLOOR + 3, 'orange_stained_glass', step=3, h=1)
    w.gable_roof(x, FLOOR + ht + 1, z, x + wd, z + dp, rnd.choice(('dark_oak_planks', 'brown_terracotta', 'crimson_planks')),
                 along='x' if wd >= dp else 'z')
    w.set(x + wd // 2, FLOOR + ht + 1, z - 1, 'lantern')


def city(w):
    rnd = random.Random(3)
    c = CAVE
    # a lava river across the cave floor, crossed by three stone bridges
    for x in range(c['cx'] - c['rx'], c['cx'] + c['rx'] + 1):
        zr = c['cz'] + 14 + int(4 * math.sin(x / 9.0))
        for z in range(zr, zr + 4):
            if in_cave(x, FLOOR + 1, z):
                w.set(x, FLOOR, z, 'lava')
    for bx in (70, 110, 150):
        for x in range(bx - 2, bx + 3):
            for z in range(c['cz'] + 6, c['cz'] + 26):
                w.set(x, FLOOR + 1, z, 'tuff_bricks')
            w.set(x, FLOOR + 2, c['cz'] + 6, AIR)
        for z in range(c['cz'] + 6, c['cz'] + 26, 4):
            w.set(bx - 2, FLOOR + 2, z, 'lantern')
            w.set(bx + 2, FLOOR + 2, z, 'lantern')
    # streets and houses
    for x in range(50, 172, 11):
        for z in range(42, 128, 10):
            if abs(x - 110) < 18 and abs(z - 72) < 16:          # the great hall's square
                continue
            if c['cz'] + 4 < z < c['cz'] + 28:                    # the river
                continue
            if not (in_cave(x, FLOOR + 8, z) and in_cave(x + 8, FLOOR + 8, z + 7)):
                continue
            if rnd.random() < 0.85:
                house(w, x, z, rnd)
    # the great hall of the underground kingdom
    w.walls(94, FLOOR + 1, 60, 126, FLOOR + 14, 84, 'polished_tuff', floor='polished_deepslate')
    w.windows(94, 60, 126, 84, FLOOR + 4, 'cyan_stained_glass', step=4, h=6)
    w.dome(110, FLOOR + 15, 72, 11, 'waxed_oxidized_copper', ring='chiseled_tuff_bricks')
    for cx, cz in ((94, 60), (126, 60), (94, 84), (126, 84)):
        w.tower(cx, cz, FLOOR + 1, FLOOR + 20, 2, 'tuff_bricks', 'waxed_oxidized_copper', tip='lantern')
    # glowing "suns" set in the cave roof, and a waterfall into a pool
    for x in range(50, 172, 14):
        for z in range(45, 128, 14):
            for y in range(c['cy'] + c['ry'], FLOOR, -1):
                if in_cave(x, y, z):
                    w.box(x - 1, y, z - 1, x + 1, y, z + 1, 'ochre_froglight')
                    break
    for y in range(FLOOR + 1, c['cy'] + c['ry']):
        if in_cave(160, y, 60):
            w.set(160, y, 60, 'water')
            w.set(161, y, 60, 'water')
    w.box(156, FLOOR, 56, 165, FLOOR, 64, 'water')
    # the gate where the tunnel from the cliff enters the cave
    w.box(36, FLOOR + 1, 78, 46, FLOOR + 9, 92, AIR)
    w.walls(40, FLOOR + 1, 76, 44, FLOOR + 14, 94, 'polished_blackstone_bricks', hollow=False)
    w.box(40, FLOOR + 1, 81, 44, FLOOR + 9, 89, AIR)
    w.tower(42, 74, FLOOR + 1, FLOOR + 18, 3, 'polished_blackstone_bricks', 'deepslate_tiles', tip='lantern')
    w.tower(42, 96, FLOOR + 1, FLOOR + 18, 3, 'polished_blackstone_bricks', 'deepslate_tiles', tip='lantern')
    for x in range(0, 40):                                        # tunnel out through the west cliff
        for z in range(81, 90):
            for y in range(FLOOR + 1, FLOOR + 10):
                w.set(x, y, z, AIR)
            w.set(x, FLOOR, z, 'smooth_red_sandstone')


def palace(w):
    T = TOP + 1
    wall = 'cut_red_sandstone'
    trim = 'chiseled_red_sandstone'
    roof = 'polished_blackstone_bricks'
    w.walls(40, T, 30, 180, T + 10, 140, wall, hollow=False)
    w.box(41, T, 31, 179, T + 10, 139, AIR)
    w.battlements(40, T + 11, 30, 180, 140, trim)
    for x in (40, 75, 110, 145, 180):
        for z in (30, 140):
            w.tower(x, z, T - 3, T + 22, 3, wall, roof, tip='gold_block', crown=trim)
    for z in (65, 105):
        w.tower(40, z, T - 3, T + 22, 3, wall, roof, tip='gold_block', crown=trim)
        w.tower(180, z, T - 3, T + 22, 3, wall, roof, tip='gold_block', crown=trim)
    # the main palace block with a great copper dome and four minarets
    w.walls(80, T, 60, 140, T + 22, 110, wall, floor='smooth_quartz')
    w.windows(80, 60, 140, 110, T + 6, 'red_stained_glass', step=5, h=9)
    w.box(80, T + 23, 60, 140, T + 23, 110, 'smooth_red_sandstone')
    w.battlements(80, T + 24, 60, 140, 110, trim)
    w.dome(110, T + 24, 85, 20, 'waxed_oxidized_copper', ring='gold_block')
    for k in range(4):
        w.set(110, T + 45 + k, 85, 'gold_block')
    for cx, cz in ((80, 60), (140, 60), (80, 110), (140, 110)):
        w.tower(cx, cz, T, T + 46, 4, wall, 'waxed_oxidized_copper', tip='gold_block', glass='red_stained_glass', crown=trim)
    # side wings
    for (x0, x1) in ((48, 76), (144, 172)):
        w.walls(x0, T, 70, x1, T + 14, 100, wall, floor='smooth_quartz')
        w.windows(x0, 70, x1, 100, T + 5, 'red_stained_glass', step=4, h=6)
        w.gable_roof(x0, T + 15, 70, x1, 100, roof, along='z', trim=trim)
    # gardens and pools in the courtyard
    for (x0, z0) in ((46, 36), (146, 36), (46, 114), (146, 114)):
        w.box(x0, T - 1, z0, x0 + 26, T - 1, z0 + 18, 'grass_block')
        w.box(x0 + 8, T - 1, z0 + 6, x0 + 18, T - 1, z0 + 12, 'water')
        for tx, tz in ((x0 + 3, z0 + 3), (x0 + 23, z0 + 3), (x0 + 3, z0 + 15), (x0 + 23, z0 + 15)):
            w.box(tx, T, tz, tx, T + 3, tz, 'dark_oak_log')
            w.box(tx - 2, T + 3, tz - 2, tx + 2, T + 5, tz + 2, 'flowering_azalea_leaves')
    # grand avenue from the south gate
    w.box(104, T - 1, 31, 116, T - 1, 60, 'polished_blackstone')
    for z in range(32, 60, 4):
        w.set(103, T, z, 'lantern')
        w.set(117, T, z, 'lantern')
    w.box(105, T, 30, 115, T + 9, 30, AIR)
    w.box(104, T + 10, 30, 116, T + 10, 30, 'gold_block')
    # the royal shaft: a spiral stair from under the dome down to the city's great hall
    for y in range(FLOOR + 15, T + 1):
        for x in range(105, 116):
            for z in range(80, 91):
                if math.hypot(x - 110, z - 85) <= 5.5:
                    w.set(x, y, z, AIR)
        a = y * 0.45
        for rr in (3, 4, 5):
            w.set(110 + int(round(rr * math.cos(a))), y, 85 + int(round(rr * math.sin(a))), 'polished_blackstone_bricks')
        if y % 6 == 0:
            w.set(110, y, 85, 'chain')
    return T


def build(slab):
    w = World()
    terrain(w, slab)
    city(w)
    T = palace(w)
    return w, T


if __name__ == '__main__':
    import sys
    out = sys.argv[1]
    w, T = build(lambda z: False)
    render(w.b, f'{out}/3_mesa_sun_palace.png', 'The Sun Palace on the mesa summit',
           subtitle='Location 3  |  a walled palace across the flat summit, about 140 x 110 blocks, with gardens and a copper dome',
           bg=((40, 30, 44), (150, 110, 96)),
           labels=[(110, T + 46, 85, 'Great dome over the throne hall', 60, -60), (80, T + 52, 60, 'Minarets', -150, -40),
                   (60, T + 6, 124, 'Walled gardens + pools', -160, 70), (110, T + 10, 30, 'South gate + avenue', -60, 110),
                   (158, T + 18, 85, 'East wing', 70, -40)])
    # the mountain with its top lifted off at the cave's roof line, so the whole city shows from above
    cap = FLOOR + 20                 # just above the rooftops, where the cave is widest
    terrain_names = {'minecraft:' + b for b in BANDS + ['red_sandstone', 'red_sand', 'stone']}
    c = CAVE
    xb = (c['cx'] - c['rx'] - 8, c['cx'] + c['rx'] + 8)
    zb = (c['cz'] - c['rz'] - 8, c['cz'] + c['rz'] + 8)
    w2, T = build(lambda z: False)
    lid = {k: v for k, v in w2.b.items()
           if xb[0] <= k[0] <= xb[1] and zb[0] <= k[2] <= zb[1] and k[1] <= T + 1
           and not (v in terrain_names and k[1] > cap)}
    for x in range(xb[0], xb[1] + 1):
        for z in range(zb[0], zb[1] + 1):
            if mesa_height(x, z) >= cap and not in_cave(x, cap, z):
                lid[(x, cap, z)] = 'minecraft:' + band(cap)
    lid = {k: v for k, v in lid.items() if k[1] <= cap or v not in terrain_names}
    lid = {k: v for k, v in lid.items() if k[1] <= cap + 30 and k[1] >= FLOOR - 3
           and not (v == 'minecraft:ochre_froglight' and k[1] > cap)}
    render(lid, f'{out}/4_mesa_kingdom_inside.png', 'Inside the mesa: the underground kingdom',
           subtitle='Location 2  |  the mountain cut open above the rooftops: a city in the great cave, lit by glowstone "suns" in its roof',
           bg=((30, 24, 34), (120, 90, 80)),
           labels=[(110, FLOOR + 27, 72, 'Great hall of the kingdom', 80, -120), (150, FLOOR + 1, 101, 'Lava river + bridges', 60, 70),
                   (66, FLOOR + 8, 112, 'Houses and streets', -190, 60), (42, FLOOR + 18, 74, 'City gate + tunnel out of the cliff', -230, -80),
                   (110, cap, 85, 'Spiral stair up to the Sun Palace', 70, -90), (160, FLOOR + 20, 60, 'Waterfall', 60, -60)
                   ])
