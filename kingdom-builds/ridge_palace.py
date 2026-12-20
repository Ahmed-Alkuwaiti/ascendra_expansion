"""Location 1: the Obsidian Crown, a dark palace along the basalt ridge, with farms and a dungeon inside the rock.

The ridge here is a mock-up; once the real world save is in, the terrain is read from the region files instead.
"""
import math
import random

from voxel import World, render, AIR

random.seed(7)
LEN, WID = 240, 90
SPINE = 45                     # z of the ridge's spine
TOP = 46                       # y of the flattened summit the palace stands on
CUT = 40                       # z of the cutaway slice


def ridge_height(x, z):
    wobble = 3 * math.sin(x / 23.0) + 2 * math.sin(x / 9.0 + 1.3)
    d = abs(z - SPINE - wobble * 0.4)
    ends = min(x, LEN - 1 - x)
    taper = min(1.0, ends / 40.0)
    if d < 15:
        h = TOP
    else:
        h = TOP - (d - 15) ** 1.35 * 1.2 + wobble
    h = h * (0.35 + 0.65 * taper) + random.random() * 1.2
    return max(0, int(h))


def rock(x, y, z):
    r = (x * 7 + y * 13 + z * 3) % 17
    if y < 12:
        return 'deepslate' if r < 12 else 'tuff'
    if r < 9:
        return 'basalt'
    if r < 13:
        return 'smooth_basalt'
    return 'blackstone'


def terrain(w, solid_slab):
    hs = {}
    for x in range(LEN):
        for z in range(WID):
            hs[(x, z)] = ridge_height(x, z)
    for x in range(LEN):
        for z in range(WID):
            h = hs[(x, z)]
            if h == 0:
                w.set(x, 0, z, 'grass_block')
                continue
            nmin = min(hs.get((x + dx, z + dz), 0) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            low = 0 if solid_slab(z) else max(0, min(h - 3, nmin - 1))
            for y in range(low, h + 1):
                w.set(x, y, z, rock(x, y, z))
    return hs


def palace(w):
    T = TOP + 1
    wall = 'polished_blackstone_bricks'
    dark = 'deepslate_tiles'
    glass = 'purple_stained_glass'
    # level the summit and pave a courtyard
    w.box(26, TOP - 2, 31, 214, TOP, 59, 'polished_blackstone')
    w.box(26, T, 31, 214, T + 40, 59, AIR)
    # curtain wall with a wall-walk and battlements
    w.walls(26, T, 31, 214, T + 9, 59, wall, hollow=False)
    w.box(27, T, 32, 213, T + 9, 58, AIR)
    w.battlements(26, T + 10, 31, 214, 59, 'polished_blackstone_brick_wall')
    # wall towers, every ~30 blocks
    for x in (26, 56, 86, 154, 184, 214):
        for z in (31, 59):
            w.tower(x, z, T - 2, T + 20, 3, wall, dark, tip='crying_obsidian', glass=glass,
                    crown='polished_blackstone_brick_wall')
    # gatehouse on the south side, with a stair down the ridge
    w.walls(112, T, 26, 128, T + 16, 34, wall, hollow=True)
    w.box(117, T, 26, 123, T + 8, 34, AIR)
    w.box(116, T + 9, 26, 124, T + 9, 26, 'chiseled_polished_blackstone')
    w.gable_roof(112, T + 17, 26, 128, 34, dark, along='x', trim=wall)
    w.tower(110, 26, T - 2, T + 24, 3, wall, dark, tip='crying_obsidian', glass=glass)
    w.tower(130, 26, T - 2, T + 24, 3, wall, dark, tip='crying_obsidian', glass=glass)
    for i in range(30):                                   # switchback stair down the slope
        z = 25 - i
        y = TOP - i * 1.4
        for x in range(117, 124):
            w.set(x, int(y), z, 'polished_blackstone_bricks')
        if i % 5 == 0:
            w.set(116, int(y) + 1, z, 'soul_lantern')
            w.set(124, int(y) + 1, z, 'soul_lantern')
    # great hall (west wing)
    w.walls(58, T, 36, 98, T + 16, 54, wall, floor='polished_deepslate')
    w.windows(58, 36, 98, 54, T + 5, glass, step=4, h=7)
    w.gable_roof(58, T + 17, 36, 98, 54, dark, along='x', trim=wall)
    # the keep and its great spire
    w.walls(102, T, 34, 138, T + 30, 56, wall, floor='polished_deepslate')
    w.windows(102, 34, 138, 56, T + 6, glass, step=5, h=6)
    w.windows(102, 34, 138, 56, T + 18, glass, step=5, h=6)
    w.gable_roof(102, T + 31, 34, 138, 56, dark, along='x', trim=wall)
    w.tower(120, 45, T + 30, T + 58, 5, wall, dark, tip='end_rod', glass=glass, crown='polished_blackstone_brick_wall')
    for cx, cz in ((102, 34), (138, 34), (102, 56), (138, 56)):
        w.tower(cx, cz, T, T + 38, 3, wall, dark, tip='crying_obsidian', glass=glass)
    # throne tower (east)
    w.walls(144, T, 37, 176, T + 22, 53, wall, floor='polished_deepslate')
    w.windows(144, 37, 176, 53, T + 6, 'tinted_glass', step=4, h=8)
    w.gable_roof(144, T + 23, 37, 176, 53, dark, along='x', trim=wall)
    w.tower(176, 45, T, T + 44, 6, wall, dark, tip='crying_obsidian', glass=glass, crown='polished_blackstone_brick_wall')
    # courtyard braziers
    for x in range(40, 210, 12):
        if 98 < x < 144:
            continue
        w.set(x, T, 33, 'polished_blackstone_brick_wall')
        w.set(x, T + 1, 33, 'soul_campfire')
    # iron farm (west end, inside the wall): a sealed spawning chamber on a tower, villagers in pods, lava blade, hoppers
    w.walls(30, T, 36, 46, T + 26, 52, 'deepslate_bricks')
    w.walls(29, T + 20, 35, 47, T + 30, 53, 'tinted_glass', floor='deepslate_tiles')
    for x in range(31, 46, 3):                             # villager beds and work stations round the rim
        w.set(x, T + 21, 36, 'red_bed')
        w.set(x, T + 21, 52, 'red_bed')
    w.box(36, T + 21, 42, 40, T + 21, 46, 'lava')            # the lava blade over the collection funnel
    w.box(35, T + 1, 41, 41, T + 1, 47, 'hopper')
    w.set(38, T + 1, 44, 'chest')
    # crop and animal terraces on the north slope, stepping down the ridge
    for i, z0 in enumerate(range(62, 82, 5)):
        y = TOP - 4 - i * 5
        w.box(40, y - 3, z0, 200, y, z0 + 4, 'polished_blackstone')       # terrace retaining wall
        w.box(40, y + 1, z0, 200, y + 1, z0 + 4, AIR)
        for x in range(40, 201):
            for z in range(z0, z0 + 4):
                w.set(x, y, z, 'water' if (x - 40) % 9 == 4 else 'farmland')
                w.set(x, y + 1, z, ('wheat', 'carrots', 'potatoes', 'wheat')[i] if (x - 40) % 9 != 4 else AIR)
        for x in range(40, 201, 20):
            w.set(x, y + 1, z0 + 4, 'soul_lantern')
    return T


def dungeon(w):
    """Three levels carved into the ridge under the keep, all within the cutaway slice."""
    rooms = []
    # level 1: guard halls and cells
    y1 = TOP - 14
    w.walls(70, y1, 33, 170, y1 + 7, 47, 'deepslate_bricks', floor='polished_deepslate', ceil='deepslate_tiles')
    for x in range(74, 168, 8):                             # prison cells along the corridor
        w.walls(x, y1, 33, x + 6, y1 + 5, 38, 'deepslate_bricks', hollow=True)
        for xx in range(x + 1, x + 6):
            for yy in range(y1 + 1, y1 + 4):
                w.set(xx, yy, 38, 'iron_bars')
    for x in range(72, 170, 6):
        w.set(x, y1 + 6, 42, 'soul_lantern')
        w.set(x, y1, 40, 'glowstone')
    # level 2: spawner chambers and a lava moat
    y2 = TOP - 26
    w.walls(60, y2, 32, 180, y2 + 9, 48, 'polished_blackstone_bricks', floor='polished_blackstone', ceil='deepslate_tiles')
    for x in range(64, 178, 3):
        for z in range(39, 42):
            w.set(x, y2, z, 'lava')
    for x in (80, 110, 140, 168):
        w.walls(x - 4, y2, 33, x + 4, y2 + 6, 38, 'cracked_deepslate_bricks')
        w.set(x, y2 + 1, 35, 'spawner')
        w.set(x - 3, y2 + 1, 34, 'chest')
    for x in range(62, 180, 8):
        w.set(x, y2 + 1, 46, 'skeleton_skull')
        w.set(x, y2 + 8, 40, 'shroomlight')
    # level 3: the treasure vault
    y3 = TOP - 38
    w.walls(95, y3, 31, 145, y3 + 11, 49, 'polished_blackstone_bricks', floor='gilded_blackstone', ceil='polished_blackstone')
    for x in range(98, 143, 4):
        w.set(x, y3 + 1, 33, 'chest')
        w.set(x + 1, y3 + 1, 33, 'gold_block')
    w.box(115, y3 + 1, 37, 125, y3 + 3, 43, 'gold_block')
    w.box(118, y3 + 4, 39, 122, y3 + 5, 41, 'diamond_block')
    w.box(119, y3 + 6, 40, 121, y3 + 6, 40, 'emerald_block')
    for x in (100, 140):
        for y in range(y3 + 1, y3 + 11):
            w.set(x, y, 46, 'crying_obsidian')
    for x in range(97, 144, 5):
        w.set(x, y3 + 10, 40, 'shroomlight')
    # stair shaft from the keep down through all three levels
    for y in range(y3, TOP + 1):
        for x in (118, 119, 120, 121):
            for z in (44, 45, 46):
                w.set(x, y, z, AIR)
        w.set(118 + (y % 4), y, 44 + (y % 3), 'polished_blackstone_bricks')
    rooms.append((y1, y2, y3))
    return y1, y2, y3


def build(slab):
    w = World()
    terrain(w, slab)
    T = palace(w)
    lv = dungeon(w)
    return w, T, lv


if __name__ == '__main__':
    import sys
    out = sys.argv[1]
    w, T, (y1, y2, y3) = build(lambda z: False)
    render(w.b, f'{out}/1_ridge_palace.png', 'The Obsidian Crown: dark palace on the basalt ridge',
           subtitle='Location 1  |  about 190 x 30 blocks of palace on the ridge top, terraced farms down the north slope',
           labels=[(120, T + 66, 45, 'Great spire (keep)', 40, -40), (78, T + 26, 45, 'Great hall', -170, -70),
                   (160, T + 30, 45, 'Throne tower', 30, -80), (38, T + 31, 44, 'Iron farm', -150, 10),
                   (120, T + 18, 26, 'Gatehouse (far side), stair down the ridge', 60, -150),
                   (120, TOP - 9, 66, 'Crop terraces', 80, 40)])
    w2, T, (y1, y2, y3) = build(lambda z: z >= CUT - 3)
    sliced = {k: v for k, v in w2.cut(CUT).items() if 52 <= k[0] <= 188 and k[1] <= TOP + 14}
    render(sliced, f'{out}/2_ridge_dungeon_cutaway.png', 'The Obsidian Crown: cutaway of the dungeon in the ridge',
           subtitle='Three levels under the keep: cells, spawner chambers over a lava moat, and the treasure vault',
           labels=[(150, y1 + 3, 40, 'Level 1: guard hall + prison cells', 40, -40),
                   (168, y2 + 2, 40, 'Level 2: spawner chambers + lava moat', 40, -10),
                   (120, y3 + 6, 40, 'Level 3: treasure vault', 50, 40),
                   (120, TOP + 12, 40, 'Keep and courtyard above (cut away)', 40, -60)])
