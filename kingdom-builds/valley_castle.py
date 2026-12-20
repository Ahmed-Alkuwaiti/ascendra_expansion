"""The second castle: Highvale Castle, in the valley ringed by mesa mountains beside the jungle village.

World coordinates (from the user's region files): site X 995..1105, Z -305..-175, valley floor Y 183. The gate faces
north, toward the village.
"""
import math

import numpy as np

from voxel import World, render, AIR
import realterrain

X0, X1, Z0, Z1 = 995, 1105, -305, -175
FLOOR = 183
WALL = 'deepslate_bricks'
TRIM = 'polished_deepslate'
ROOF = 'blue_terracotta'
GLASS = 'orange_stained_glass'
TIP = 'gold_block'


def spire(w, cx, cz, y0, y1, r, roof=ROOF):
    """Gothic tower: walls, lit windows, a ring of buttress spikes, a tall steep cone and a gold finial."""
    top = w.tower(cx, cz, y0, y1, r, WALL, roof, tip=TIP, glass=GLASS, crown='deepslate_tile_wall')
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        px, pz = cx + int(round((r + 1) * math.cos(ang))), cz + int(round((r + 1) * math.sin(ang)))
        for y in range(y1 - 3, y1 + 4):
            w.set(px, y, pz, TRIM)
        w.set(px, y1 + 4, pz, TIP)
    return top


def hall(w, x0, z0, x1, z1, y0, h, along='x'):
    w.walls(x0, y0, z0, x1, y0 + h, z1, WALL, floor='polished_deepslate')
    w.windows(x0, z0, x1, z1, y0 + 4, GLASS, step=4, h=max(3, h // 2))
    w.gable_roof(x0, y0 + h + 1, z0, x1, z1, ROOF, along=along, trim=TRIM)


def castle(w):
    F = FLOOR + 1
    # curtain wall with a wall-walk, battlements and towers
    w.walls(X0, F, Z0, X1, F + 14, Z1, WALL, hollow=False)
    w.box(X0 + 1, F, Z0 + 1, X1 - 1, F + 14, Z1 - 1, AIR)
    w.battlements(X0, F + 15, Z0, X1, Z1, 'deepslate_brick_wall')
    for x in range(X0, X1 + 1, 22):
        spire(w, x, Z0, F - 2, F + 26, 4)
        spire(w, x, Z1, F - 2, F + 26, 4)
    for z in range(Z0 + 26, Z1, 26):
        spire(w, X0, z, F - 2, F + 26, 4)
        spire(w, X1, z, F - 2, F + 26, 4)
    # north gatehouse, facing the village
    gx = 1050
    w.walls(gx - 10, F, Z0 - 6, gx + 10, F + 22, Z0 + 6, WALL)
    w.box(gx - 3, F, Z0 - 6, gx + 3, F + 10, Z0 + 6, AIR)
    w.gable_roof(gx - 10, F + 23, Z0 - 6, gx + 10, Z0 + 6, ROOF, along='x', trim=TRIM)
    spire(w, gx - 12, Z0 - 6, F - 2, F + 34, 4)
    spire(w, gx + 12, Z0 - 6, F - 2, F + 34, 4)
    for z in range(Z0 - 20, Z0 - 6):                       # causeway out toward the village
        for x in range(gx - 3, gx + 4):
            w.set(x, FLOOR, z, 'polished_deepslate')
        if z % 4 == 0:
            w.set(gx - 4, F, z, 'lantern')
            w.set(gx + 4, F, z, 'lantern')
    # courtyard: paths, a fountain, lanterns, gardens
    w.box(gx - 3, FLOOR, Z0 + 1, gx + 3, FLOOR, Z1 - 1, 'polished_deepslate')
    w.box(X0 + 1, FLOOR, -262, X1 - 1, FLOOR, -258, 'polished_deepslate')
    w.box(gx - 6, F, -266, gx + 6, F, -254, 'deepslate_bricks')
    w.box(gx - 5, F, -265, gx + 5, F, -255, 'water')
    for (x0, z0) in ((1002, -298), (1076, -298)):
        w.box(x0, FLOOR, z0, x0 + 24, FLOOR, z0 + 30, 'grass_block')
        for tx in range(x0 + 3, x0 + 24, 7):
            for tz in range(z0 + 3, z0 + 30, 9):
                w.box(tx, F, tz, tx, F + 3, tz, 'dark_oak_log')
                w.box(tx - 2, F + 3, tz - 2, tx + 2, F + 5, tz + 2, 'flowering_azalea_leaves')
    # west great hall and east chapel
    hall(w, 1000, -250, 1028, -190, F, 16, along='z')
    hall(w, 1074, -250, 1100, -205, F, 20, along='z')
    spire(w, 1087, -252, F, F + 48, 4)
    # the keep: a stepped mass with a cluster of spires (reference picture 3)
    hall(w, 1032, -248, 1070, -182, F, 22, along='z')
    w.walls(1040, F + 23, -240, 1062, F + 44, -192, WALL)
    w.windows(1040, -240, 1062, -192, F + 28, GLASS, step=4, h=6)
    w.gable_roof(1040, F + 45, -240, 1062, -192, ROOF, along='z', trim=TRIM)
    spire(w, 1051, -216, F + 44, F + 92, 6)                  # the great spire
    for cx, cz, h in ((1040, -240, 68), (1062, -240, 64), (1040, -192, 62), (1062, -192, 70),
                      (1032, -248, 46), (1070, -248, 50), (1032, -182, 44), (1070, -182, 48), (1051, -248, 56)):
        spire(w, cx, cz, F, F + h, 3)
    # lanterns along the walls
    for x in range(X0 + 4, X1, 8):
        w.set(x, F + 1, Z0 + 2, 'lantern')
        w.set(x, F + 1, Z1 - 2, 'lantern')


def fit_to_terrain(w, H, hx0, hz0):
    """Foundations: every structure column is filled with stone from the ground up to the floor."""
    cols = {}
    for (x, y, z) in w.b:
        if y >= FLOOR:
            cols[(x, z)] = True
    for (x, z) in cols:
        i, j = x - hx0, z - hz0
        if 0 <= j < H.shape[0] and 0 <= i < H.shape[1]:
            for y in range(int(H[j, i]) + 1, FLOOR):
                w.set(x, y, z, 'cobbled_deepslate')
    # the whole courtyard is levelled to the floor
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            i, j = x - hx0, z - hz0
            for y in range(int(H[j, i]) + 1, FLOOR):
                w.set(x, y, z, 'cobbled_deepslate')
            if (x, FLOOR, z) not in w.b:
                w.set(x, FLOOR, z, 'coarse_dirt' if (x * 7 + z * 3) % 5 else 'gravel')


def compose(H, N, hx0, hz0, floor_cut=150):
    terrain = realterrain.voxels(H, N, hx0, hz0, step_floor=floor_cut)
    # inside the site, everything above the floor is dug away (the castle replaces it)
    terrain = {k: v for k, v in terrain.items() if not (X0 - 6 <= k[0] <= X1 + 6 and Z0 - 20 <= k[2] <= Z1 + 6 and k[1] > FLOOR)}
    w = World()
    castle(w)
    fit_to_terrain(w, H, hx0, hz0)
    terrain.update(w.b)
    return terrain, w


if __name__ == '__main__':
    import sys
    S = sys.argv[1]
    H = np.load(S + '/map/basin_H.npy')
    N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
    hx0, hz0 = 880, -480
    F = FLOOR + 1
    allv, w = compose(H, N, hx0, hz0)
    render(allv, S + '/renders/valley_castle_wide.png', 'Highvale Castle, in your valley beside the jungle village',
           subtitle='Your real terrain. Castle site X 995..1105, Z -305..-175, floor Y 183; the gate faces the village (north)',
           labels=[(1051, F + 100, -216, 'Highvale Castle', -330, -60),
                   (1000, int(H[-400 - hz0, 1000 - hx0]), -400, 'Jungle village', 150, -110)])
    close = {k: v for k, v in allv.items() if 960 <= k[0] <= 1140 and -340 <= k[2] <= -140 and k[1] >= 160}
    render(close, S + '/renders/valley_castle_close.png', 'Highvale Castle: close-up',
           subtitle='Curtain wall with 16 towers, gatehouse, great hall, chapel, gardens, fountain, and the keep with its spire cluster',
           labels=[(1051, F + 100, -216, 'Keep + great spire (Y ~285)', -380, -60), (1014, F + 20, -220, 'Great hall', -170, 10),
                   (1087, F + 52, -252, 'Chapel + bell spire', 90, -20), (1050, F + 36, -305, 'Gatehouse (north, toward the village)', 60, -120)])
