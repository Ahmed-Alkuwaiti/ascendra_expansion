"""The second castle: Sunhaven Palace, in the valley ringed by mesa mountains beside the jungle village.

A bright palace (sandstone, quartz, turquoise roofs, gold), after the user's reference pictures: terraced water
gardens in front, a cathedral front with twin towers and a rose window, a great ribbed dome, arcaded wings with
domed pavilions, corner towers and a cloister garden behind.

World coordinates (from the user's region files): site X 995..1105, Z -305..-175, valley floor Y 183. The front
faces north, toward the village.
"""
import math

import numpy as np

from voxel import World, render, AIR
import realterrain

X0, X1, Z0, Z1 = 995, 1105, -305, -175
FLOOR = 183
CX = 1050                      # the palace's centre line (x)

WALL = 'smooth_sandstone'
BAND = 'cut_sandstone'
ACCENT = 'chiseled_sandstone'
TRIM = 'smooth_quartz'
PILLAR = 'quartz_pillar'
ROOF = 'prismarine_bricks'
RIDGE = 'dark_prismarine'
GLASS = 'light_blue_stained_glass'
WARM = 'orange_stained_glass'
GOLD = 'gold_block'

PLAT = 192                     # top of the palace platform
PF = PLAT + 1                  # palace ground floor


# ---------------------------------------------------------------- details
def lancets(w, x0, x1, z, y, h, step=4):
    """Pairs of tall pointed windows along a wall at constant z, with a keystone and quartz sills."""
    for x in range(x0 + 2, x1 - 1, step):
        for dy in range(h):
            w.set(x, y + dy, z, GLASS)
            w.set(x + 1, y + dy, z, GLASS)
        w.set(x, y + h, z, ACCENT)
        w.set(x + 1, y + h, z, ACCENT)
        w.set(x, y - 1, z, TRIM)
        w.set(x + 1, y - 1, z, TRIM)


def lancets_z(w, z0, z1, x, y, h, step=4):
    for z in range(z0 + 2, z1 - 1, step):
        for dy in range(h):
            w.set(x, y + dy, z, GLASS)
            w.set(x, y + dy, z + 1, GLASS)
        w.set(x, y + h, z, ACCENT)
        w.set(x, y + h, z + 1, ACCENT)
        w.set(x, y - 1, z, TRIM)
        w.set(x, y - 1, z + 1, TRIM)


def pilasters(w, x0, x1, z0, z1, y0, y1, step=4):
    """Quartz columns at every bay, standing one block proud of the wall."""
    for x in range(x0, x1 + 1, step):
        for y in range(y0, y1 + 1):
            w.set(x, y, z0 - 1, PILLAR)
            w.set(x, y, z1 + 1, PILLAR)
    for z in range(z0, z1 + 1, step):
        for y in range(y0, y1 + 1):
            w.set(x0 - 1, y, z, PILLAR)
            w.set(x1 + 1, y, z, PILLAR)


def band(w, x0, x1, z0, z1, y, name=BAND, out=1):
    for x in range(x0 - out, x1 + out + 1):
        w.set(x, y, z0 - out, name)
        w.set(x, y, z1 + out, name)
    for z in range(z0 - out, z1 + out + 1):
        w.set(x0 - out, y, z, name)
        w.set(x1 + out, y, z, name)


def hipped_roof(w, x0, z0, x1, z1, y):
    """A roof that slopes on all four sides, with a dark ridge and a quartz eave."""
    band(w, x0, x1, z0, z1, y - 1, TRIM, out=0)
    k = 0
    while True:
        a, b, c, d = x0 + k, x1 - k, z0 + k, z1 - k
        if b - a <= 1 or d - c <= 1:
            for x in range(a, b + 1):
                for z in range(c, d + 1):
                    w.set(x, y + k, z, RIDGE)
            return y + k
        for x in range(a, b + 1):
            w.set(x, y + k, c, ROOF)
            w.set(x, y + k, d, ROOF)
        for z in range(c, d + 1):
            w.set(a, y + k, z, ROOF)
            w.set(b, y + k, z, ROOF)
        k += 1


def pinnacle(w, x, y, z, h=3):
    for k in range(h):
        w.set(x, y + k, z, PILLAR)
    w.set(x, y + h, z, GOLD)
    w.set(x, y + h + 1, z, 'end_rod')


def banner(w, x, y, z, length=6):
    for k in range(length):
        w.set(x, y - k, z, 'red_wool')
        w.set(x + 1, y - k, z, 'red_wool')
    w.set(x, y - length, z, 'yellow_wool')
    w.set(x + 1, y - length, z, 'yellow_wool')
    w.set(x, y + 1, z, GOLD)
    w.set(x + 1, y + 1, z, GOLD)


def rose_window(w, cx, cy, z, r):
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            d = math.hypot(dx, dy)
            if d > r + 0.4:
                continue
            if d > r - 0.8:
                name = TRIM
            elif d < 1.2:
                name = GOLD
            elif dx == 0 or dy == 0 or abs(dx) == abs(dy):
                name = TRIM
            else:
                name = WARM if (dx + dy) % 2 else GLASS
            w.set(cx + dx, cy + dy, z, name)


def ribbed_dome(w, cx, y0, cz, r, lantern=True):
    """A white dome with eight gold ribs, a windowed lantern and a gold finial on top."""
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            for y in range(y0, y0 + r + 1):
                d = math.sqrt((x - cx) ** 2 + (z - cz) ** 2 + (y - y0) ** 2)
                if r - 1.0 < d <= r + 0.3:
                    ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
                    rib = (ang < 3.5 or ang > 41.5) and y > y0
                    w.set(x, y, z, GOLD if rib else TRIM)
    top = y0 + r
    if not lantern:
        w.set(cx, top + 1, cz, GOLD)
        w.set(cx, top + 2, cz, GOLD)
        w.set(cx, top + 3, cz, 'end_rod')
        return top + 3
    for y in range(top, top + 5):                        # lantern
        for x in range(cx - 2, cx + 3):
            for z in range(cz - 2, cz + 3):
                if abs(x - cx) == 2 or abs(z - cz) == 2:
                    corner = abs(x - cx) == 2 and abs(z - cz) == 2
                    w.set(x, y, z, PILLAR if corner or y == top else GLASS)
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            w.set(x, top + 5, z, TRIM)
    for k in range(2):
        w.set(cx, top + 6 + k, cz, GOLD)
    w.set(cx, top + 8, cz, 'end_rod')
    w.set(cx, top + 9, cz, 'end_rod')
    return top + 9


def drum(w, cx, cz, y0, y1, r):
    """Round base under a dome: wall, a window in every bay, quartz columns."""
    for y in range(y0, y1 + 1):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = math.hypot(x - cx, z - cz)
                if r - 0.6 < d <= r + 0.5:
                    ang = int(math.degrees(math.atan2(z - cz, x - cx)) % 360)
                    if y in (y0, y1):
                        name = BAND
                    elif ang % 30 < 7:
                        name = PILLAR
                    elif y0 + 2 <= y <= y1 - 2:
                        name = GLASS
                    else:
                        name = WALL
                    w.set(x, y, z, name)
                elif d <= r - 0.6:
                    w.set(x, y, z, AIR)


def round_tower(w, cx, cz, y0, y1, r):
    """Sandstone tower with windows, rings, a quartz crown and a tall turquoise cone with a gold tip."""
    top = w.tower(cx, cz, y0, y1, r, WALL, ROOF, tip=GOLD, glass=GLASS, crown=TRIM)
    for y in range(y0 + 6, y1, 8):
        for x in range(cx - r - 1, cx + r + 2):
            for z in range(cz - r - 1, cz + r + 2):
                if r + 0.4 < math.hypot(x - cx, z - cz) <= r + 1.2:
                    w.set(x, y, z, BAND)
    w.set(cx, top + 3, cz, 'end_rod')
    return top + 3


def square_tower(w, x0, z0, s, y0, y1):
    """Square cathedral tower: bands, tall windows on every face, corner pinnacles and an eight-sided spire."""
    x1, z1 = x0 + s - 1, z0 + s - 1
    w.walls(x0, y0, z0, x1, y1, z1, WALL)
    for y in range(y0 + 8, y1, 9):
        band(w, x0, x1, z0, z1, y, BAND)
    for y in range(y0 + 10, y1 - 3, 9):
        for x in (x0 + s // 2 - 1, x0 + s // 2 + 1):
            for dy in range(5):
                w.set(x, y + dy, z0, GLASS)
                w.set(x, y + dy, z1, GLASS)
        for z in (z0 + s // 2 - 1, z0 + s // 2 + 1):
            for dy in range(5):
                w.set(x0, y + dy, z, GLASS)
                w.set(x1, y + dy, z, GLASS)
    for (x, z) in ((x0 - 1, z0 - 1), (x1 + 1, z0 - 1), (x0 - 1, z1 + 1), (x1 + 1, z1 + 1)):
        for y in range(y0, y1 + 1):
            w.set(x, y, z, PILLAR)
        pinnacle(w, x, y1 + 1, z, 4)
    band(w, x0, x1, z0, z1, y1 + 1, TRIM)
    cx, cz = x0 + s // 2, z0 + s // 2
    y = y1 + 2
    rr = s / 2 + 0.3
    while rr > 0.2:                                       # octagonal spire
        for _ in range(3):
            for x in range(x0 - 1, x1 + 2):
                for z in range(z0 - 1, z1 + 2):
                    a, b = abs(x - cx), abs(z - cz)
                    m = max(a, b) * 0.85 + min(a, b) * 0.35
                    if rr - 1.1 < m <= rr:
                        w.set(x, y, z, ROOF)
            y += 1
        rr -= 0.7
    for k in range(3):
        w.set(cx, y + k, cz, GOLD)
    w.set(cx, y + 3, cz, 'end_rod')
    return y + 3


def tree(w, x, y, z, kind=0):
    h = 4 + (x + z) % 3
    for k in range(h):
        w.set(x, y + k, z, 'birch_log' if kind else 'oak_log')
    leaves = 'flowering_azalea_leaves' if kind else 'azalea_leaves'
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in range(-1, 2):
                if abs(dx) + abs(dz) + abs(dy) <= 3 and not (dx == 0 and dz == 0 and dy < 1):
                    w.set(x + dx, y + h + dy, z + dz, leaves)
    w.set(x, y + h + 2, z, leaves)


def balustrade(w, x0, x1, z, y, posts=4):
    for x in range(x0, x1 + 1):
        w.set(x, y, z, 'sandstone_wall' if (x - x0) % posts else PILLAR)


# ---------------------------------------------------------------- parts
def terraces(w):
    """Three terraces of water gardens stepping up to the palace, with a grand central stair (reference 7)."""
    steps = [(-305, -290, FLOOR), (-289, -276, 186), (-275, -262, 189), (-261, -176, PLAT)]
    for i, (za, zb, top) in enumerate(steps):
        xa, xb = (X0 + 4, X1 - 4) if i == 3 else (X0 + 9, X1 - 9)
        w.box(xa, FLOOR + 1, za, xb, top, zb, WALL)
        for x in range(xa, xb + 1):                        # chequered paving
            for z in range(za, zb + 1):
                w.set(x, top, z, 'smooth_sandstone' if (x + z) % 2 else 'cut_sandstone')
        if top > FLOOR:
            for x in range(xa, xb + 1):                    # carved terrace face and a balustrade on top
                w.set(x, top - 1, za, ACCENT if x % 4 == 0 else BAND)
            balustrade(w, xa, xb, za, top + 1)
            for x in range(CX - 7, CX + 8):
                w.set(x, top + 1, za, AIR)
        if i == 3:
            continue
        # two long reflecting pools with fountains, flanked by trees and flower beds
        for (pa, pb) in ((xa + 8, CX - 12), (CX + 12, xb - 8)):
            w.box(pa - 1, top, za + 3, pb + 1, top, zb - 4, TRIM)
            w.box(pa, top, za + 4, pb, top, zb - 5, 'water')
            fx, fz = (pa + pb) // 2, (za + 4 + zb - 5) // 2
            for y in range(top + 1, top + 4):
                w.set(fx, y, fz, PILLAR)
            w.set(fx, top + 4, fz, GOLD)
            w.set(fx, top + 5, fz, 'water')
            for x in range(pa, pb + 1, 5):
                w.set(x, top + 1, za + 2, 'lantern')
            for x in (pa - 4, pb + 4):
                tree(w, x, top + 1, (za + zb) // 2, kind=i % 2)
            for x in range(pa, pb + 1):
                w.set(x, top, zb - 2, 'grass_block')
                w.set(x, top + 1, zb - 2, ('poppy', 'dandelion', 'cornflower', 'rose_bush')[x % 4])
        # the grand stair up the middle to the next terrace
        nz, ntop = steps[i + 1][0], steps[i + 1][2]
        for k in range(ntop - top):
            for x in range(CX - 6, CX + 7):
                for y in range(FLOOR + 1, top + k + 2):
                    w.set(x, y, nz - (ntop - top) + k, WALL)
                w.set(x, top + k + 1, nz - (ntop - top) + k, 'cut_sandstone' if x in (CX - 6, CX + 6) else 'smooth_sandstone')
        for x in (CX - 7, CX + 7):
            for y in range(top + 1, ntop + 3):
                w.set(x, y, nz - 1, PILLAR)
            w.set(x, ntop + 3, nz - 1, GOLD)
            w.set(x, ntop + 4, nz - 1, 'lantern')
    # plaza at the bottom: a round fountain on the axis
    for x in range(CX - 6, CX + 7):
        for z in range(-304, -292):
            d = math.hypot(x - CX, z + 298)
            if d <= 5.5:
                w.set(x, FLOOR + 1, z, TRIM if d > 4.5 else 'water')
    for y in range(FLOOR + 1, FLOOR + 6):
        w.set(CX, y, -298, PILLAR)
    w.set(CX, FLOOR + 6, -298, GOLD)
    w.set(CX, FLOOR + 7, -298, 'water')
    # a road of path blocks out toward the village
    for z in range(-320, -305):
        for x in range(CX - 3, CX + 4):
            w.set(x, FLOOR, z, 'smooth_sandstone' if x in (CX - 3, CX + 3) else 'cut_sandstone')


def corner_towers(w):
    for (x, z) in ((X0 + 4, Z0 + 4), (X1 - 4, Z0 + 4), (X0 + 4, Z1 - 4), (X1 - 4, Z1 - 4)):
        round_tower(w, x, z, FLOOR + 1, PF + 26, 4)
    # the platform's outer faces: buttresses, bands and a balustrade round the sides and back
    for z in range(-261, Z1 - 3):
        for x, out in ((X0 + 4, -1), (X1 - 4, 1)):
            w.set(x, PLAT - 2, z, BAND)
            w.set(x, PLAT + 1, z, 'sandstone_wall' if z % 4 else PILLAR)
            if z % 6 == 0:
                for y in range(FLOOR + 1, PLAT + 1):
                    w.set(x + out, y, z, ACCENT if y == PLAT else BAND)
    for x in range(X0 + 4, X1 - 3):
        w.set(x, PLAT - 2, Z1 - 4, BAND)
        w.set(x, PLAT + 1, Z1 - 4, 'sandstone_wall' if x % 4 else PILLAR)
        if x % 6 == 0:
            for y in range(FLOOR + 1, PLAT + 1):
                w.set(x, y, Z1 - 3, ACCENT if y == PLAT else BAND)
    # the front: a low balustrade wall either side of the plaza
    for x in list(range(X0 + 8, CX - 7)) + list(range(CX + 8, X1 - 7)):
        w.set(x, FLOOR + 1, Z0 + 4, WALL)
        w.set(x, FLOOR + 2, Z0 + 4, 'sandstone_wall' if x % 4 else PILLAR)


def wing(w, x0, x1, z0, z1):
    """A two-storey wing: pilasters, two rows of windows, cornice, hipped turquoise roof and a front arcade."""
    h = 18
    w.walls(x0, PF, z0, x1, PF + h, z1, WALL, floor=TRIM)
    pilasters(w, x0, x1, z0, z1, PF, PF + h)
    band(w, x0, x1, z0, z1, PF + 8, BAND)
    band(w, x0, x1, z0, z1, PF + h, ACCENT)
    for (y, hh) in ((PF + 2, 5), (PF + 11, 5)):
        lancets(w, x0, x1, z0, y, hh)
        lancets(w, x0, x1, z1, y, hh)
        lancets_z(w, z0, z1, x0, y, hh)
        lancets_z(w, z0, z1, x1, y, hh)
    hipped_roof(w, x0 - 1, z0 - 1, x1 + 1, z1 + 1, PF + h + 2)
    for x in range(x0, x1 + 1, 6):
        pinnacle(w, x, PF + h + 1, z0 - 2)
        pinnacle(w, x, PF + h + 1, z1 + 2)
    for x in range(x0, x1 + 1):                            # the arcade
        for z in range(z0 - 5, z0 - 1):
            w.set(x, PF + 6, z, TRIM)
        w.set(x, PF + 6, z0 - 5, BAND)
        w.set(x, PF + 7, z0 - 5, 'sandstone_wall' if x % 2 else PILLAR)
        if (x - x0) % 3 == 0:
            for y in range(PF, PF + 6):
                w.set(x, y, z0 - 5, PILLAR)
        else:
            w.set(x, PF + 5, z0 - 5, ACCENT)


def pavilion(w, cx, cz, top):
    """A square domed pavilion at the corner of a wing."""
    s = 4
    w.walls(cx - s, PF, cz - s, cx + s, top, cz + s, WALL)
    for y in range(PF + 3, top - 2, 7):
        for d in (-1, 0, 1):
            for dy in range(4):
                w.set(cx + d, y + dy, cz - s, GLASS)
                w.set(cx + d, y + dy, cz + s, GLASS)
                w.set(cx - s, y + dy, cz + d, GLASS)
                w.set(cx + s, y + dy, cz + d, GLASS)
    for (x, z) in ((cx - s - 1, cz - s - 1), (cx + s + 1, cz - s - 1), (cx - s - 1, cz + s + 1), (cx + s + 1, cz + s + 1)):
        for y in range(PF, top + 1):
            w.set(x, y, z, PILLAR)
        pinnacle(w, x, top + 1, z, 2)
    band(w, cx - s, cx + s, cz - s, cz + s, top, ACCENT)
    drum(w, cx, cz, top + 1, top + 4, s)
    return ribbed_dome(w, cx, top + 5, cz, s, lantern=False)


def main_block(w):
    """The central palace: a tall hall, the cathedral front with twin towers, and the great dome."""
    x0, x1, z0, z1 = 1024, 1076, -248, -202
    h = 26
    w.walls(x0, PF, z0, x1, PF + h, z1, WALL, floor=TRIM)
    pilasters(w, x0, x1, z0, z1, PF, PF + h)
    for y in (PF + 9, PF + 18):
        band(w, x0, x1, z0, z1, y, BAND)
    band(w, x0, x1, z0, z1, PF + h, ACCENT)
    for (y, hh) in ((PF + 2, 6), (PF + 11, 6), (PF + 20, 4)):
        lancets(w, x0, x1, z0, y, hh)
        lancets(w, x0, x1, z1, y, hh)
        lancets_z(w, z0, z1, x0, y, hh)
        lancets_z(w, z0, z1, x1, y, hh)
    hipped_roof(w, x0 - 1, z0 - 1, x1 + 1, z1 + 1, PF + h + 2)
    for x in range(x0, x1 + 1, 8):
        pinnacle(w, x, PF + h + 1, z1 + 2, 4)
    for z in range(z0, z1 + 1, 8):
        pinnacle(w, x0 - 2, PF + h + 1, z, 4)
        pinnacle(w, x1 + 2, PF + h + 1, z, 4)
    # the great dome rises out of the roof
    dz = -224
    w.box(CX - 14, PF + h + 1, dz - 14, CX + 14, PF + h + 16, dz + 14, AIR)
    drum(w, CX, dz, PF + h + 1, PF + h + 16, 13)
    dome_top = ribbed_dome(w, CX, PF + h + 17, dz, 13)
    for ang in range(15, 360, 30):                        # pinnacles round the drum
        px = CX + int(round(14.6 * math.cos(math.radians(ang))))
        pz = dz + int(round(14.6 * math.sin(math.radians(ang))))
        pinnacle(w, px, PF + h + 1, pz, 16)

    # the cathedral front (references 11 and 12), projecting north from the hall
    fx0, fx1, fz = CX - 13, CX + 13, -258
    w.walls(fx0, PF, fz, fx1, PF + 34, z0, WALL)
    pilasters(w, fx0, fx1, fz, z0, PF, PF + 34, step=3)
    for y in (PF + 12, PF + 27):
        band(w, fx0, fx1, fz, z0, y, BAND)
    for k in range(14):                                   # pointed gable above the front, roofed back to the hall
        for x in range(fx0 + k, fx1 - k + 1):
            w.set(x, PF + 35 + k, fz, ACCENT if x in (fx0 + k, fx1 - k) else WALL)
        for z in range(fz + 1, z0 + 1):
            w.set(fx0 + k, PF + 35 + k, z, ROOF)
            w.set(fx1 - k, PF + 35 + k, z, ROOF)
    for z in range(fz, z0 + 1):
        w.set(CX, PF + 49, z, RIDGE)
    pinnacle(w, CX, PF + 49, fz, 5)
    rose_window(w, CX, PF + 20, fz - 1, 6)
    for x in (CX - 10, CX - 9, CX + 9, CX + 10):          # tall lancets either side of the rose
        for dy in range(10):
            w.set(x, PF + 15 + dy, fz - 1, GLASS)
        w.set(x, PF + 25, fz - 1, ACCENT)
    for x in range(fx0, fx1 + 1, 3):                      # a row of small arches under the gable
        for dy in range(3):
            w.set(x, PF + 29 + dy, fz - 1, GLASS)
    # the great door: a tall pointed arch, deep, with quartz jambs, gold keystone and dark oak doors
    for y in range(PF, PF + 13):
        half = 4 if y < PF + 8 else 4 - (y - PF - 7)
        if half < 0:
            break
        for x in range(CX - half, CX + half + 1):
            for z in range(fz - 2, fz + 3):
                w.set(x, y, z, AIR)
        for z in range(fz - 3, fz + 1):
            w.set(CX - half - 1, y, z, PILLAR)
            w.set(CX + half + 1, y, z, PILLAR)
    w.set(CX, PF + 13, fz - 2, GOLD)
    w.box(CX - 4, PF, fz + 3, CX + 4, PF + 7, fz + 3, 'dark_oak_planks')
    for x in (CX - 9, CX + 9):                            # side doors
        for y in range(PF, PF + 6):
            for dx in (0, 1 if x > CX else -1):
                w.set(x + dx, y, fz, AIR)
        w.set(x, PF + 6, fz - 1, GOLD)
    # twin towers
    tops = [square_tower(w, fx0 - 8, fz - 3, 7, PF, PF + 52), square_tower(w, fx1 + 2, fz - 3, 7, PF, PF + 52)]
    for x in (fx0 + 2, fx1 - 3):
        banner(w, x, PF + 33, fz - 2, 9)
    for x in (fx0 - 6, fx1 + 4):
        banner(w, x, PF + 30, fz - 5, 8)
    return dome_top, tops


def cloister(w):
    """Behind the hall: an arcaded garden court with a fountain, and a bell tower."""
    x0, x1, z0, z1 = 1024, 1076, -198, -183
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, PLAT, z, 'grass_block')
    for x in range(x0, x1 + 1):
        for z in (z0, z1):
            for y in range(PF, PF + 5):
                w.set(x, y, z, PILLAR if (x - x0) % 3 == 0 else (ACCENT if y == PF + 4 else AIR))
            w.set(x, PF + 5, z, ROOF)
    for z in range(z0, z1 + 1):
        for x in (x0, x1):
            for y in range(PF, PF + 5):
                w.set(x, y, z, PILLAR if (z - z0) % 3 == 0 else (ACCENT if y == PF + 4 else AIR))
            w.set(x, PF + 5, z, ROOF)
    for x in range(CX - 4, CX + 5):
        for z in range(-195, -186):
            d = math.hypot(x - CX, z + 190)
            if d <= 4.2:
                w.set(x, PF, z, TRIM if d > 3.2 else 'water')
    w.set(CX, PF + 1, -190, PILLAR)
    w.set(CX, PF + 2, -190, GOLD)
    for (x, z) in ((1031, -193), (1069, -193), (1031, -188), (1069, -188), (1040, -187), (1060, -187)):
        tree(w, x, PF, z, kind=1)
    top = round_tower(w, CX, -179, PF, PF + 44, 4)
    w.set(CX, PF + 40, -184, 'bell')
    return top


def palace(w):
    terraces(w)
    corner_towers(w)
    wing(w, 1000, 1018, -244, -208)
    wing(w, 1082, 1100, -244, -208)
    for (cx, cz) in ((1005, -250), (1095, -250), (1005, -202), (1095, -202)):
        pavilion(w, cx, cz, PF + 24)
    dome_top, tower_tops = main_block(w)
    bell_top = cloister(w)
    for x in range(X0 + 14, X1 - 13, 5):                   # lanterns along the platform's front edge
        if abs(x - CX) > 7:
            w.set(x, PF, -260, 'lantern')
    return dome_top, tower_tops, bell_top


# ---------------------------------------------------------------- terrain fit and rendering
def fit_to_terrain(w, H, hx0, hz0):
    """Foundations: every column of the site is filled with sandstone from the ground up to the floor."""
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            i, j = x - hx0, z - hz0
            for y in range(int(H[j, i]) + 1, FLOOR):
                w.set(x, y, z, 'sandstone')
            if (x, FLOOR, z) not in w.b:
                w.set(x, FLOOR, z, 'grass_block')
    cols = {(x, z) for (x, y, z) in w.b if y >= FLOOR}
    for (x, z) in cols:
        i, j = x - hx0, z - hz0
        if 0 <= j < H.shape[0] and 0 <= i < H.shape[1]:
            for y in range(int(H[j, i]) + 1, FLOOR):
                w.set(x, y, z, 'sandstone')


def compose(H, N, hx0, hz0, floor_cut=150):
    terrain = realterrain.voxels(H, N, hx0, hz0, step_floor=floor_cut)
    terrain = {k: v for k, v in terrain.items()
               if not (X0 - 4 <= k[0] <= X1 + 4 and Z0 - 16 <= k[2] <= Z1 + 4 and k[1] > FLOOR)}
    w = World()
    tops = palace(w)
    fit_to_terrain(w, H, hx0, hz0)
    terrain.update(w.b)
    return terrain, w, tops


def turn(blocks, labels, cx=CX, cz=-240):
    """Rotate 180 degrees about the palace, so the renderer (which shows south and east faces) shows the front."""
    b = {(2 * cx - x, y, 2 * cz - z): v for (x, y, z), v in blocks.items()}
    lab = [(2 * cx - x, y, 2 * cz - z, t, dx, dy) for (x, y, z, t, dx, dy) in labels]
    return b, lab


if __name__ == '__main__':
    import sys
    S = sys.argv[1]
    H = np.load(S + '/map/basin_H.npy')
    N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
    hx0, hz0 = 880, -480
    allv, w, (dome_top, tower_tops, bell_top) = compose(H, N, hx0, hz0)
    print('blocks in the palace:', len(w.b), 'dome top', dome_top, 'towers', tower_tops)
    sky = ((120, 170, 225), (235, 205, 170))
    b, lab = turn(allv, [(CX, dome_top, -224, 'Sunhaven Palace', 220, -60),
                         (1000, int(H[-400 - hz0, 1000 - hx0]), -400, 'Jungle village', -220, -60)])
    render(b, S + '/renders/valley_castle_wide.png', 'Sunhaven Palace, in your valley beside the jungle village', labels=lab,
           bg=sky, subtitle='Seen from the village side (north). Your real terrain; site X 995..1105, Z -305..-175, valley floor Y 183')
    close = {k: v for k, v in allv.items() if 985 <= k[0] <= 1115 and -322 <= k[2] <= -165 and k[1] >= 178}
    b, lab = turn(close, [(CX, dome_top, -224, f'Great dome (top Y {dome_top})', -330, -30),
                          (CX - 18, tower_tops[0], -258, 'Twin towers', -260, 30),
                          (CX, PF + 20, -259, 'Rose window + great door', 230, 250),
                          (1005, PF + 38, -250, 'Domed pavilions', 160, -80),
                          (1009, PF + 12, -249, 'Arcaded wings', 230, 120),
                          (1030, 190, -268, 'Terraced water gardens', 250, 150),
                          (X1 - 4, PF + 40, Z0 + 4, 'Corner towers', -250, -40),
                          (CX, bell_top, -179, 'Bell tower + cloister garden', 150, -40)])
    render(b, S + '/renders/valley_castle_close.png', 'Sunhaven Palace: close-up', labels=lab, bg=sky, size=2200,
           subtitle='Sandstone and quartz, turquoise roofs and gold, after your reference pictures. Seen from the front (north)')
