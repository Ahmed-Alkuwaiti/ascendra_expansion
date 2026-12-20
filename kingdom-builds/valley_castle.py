"""The second castle: Sunhaven Palace, in the mesa valley beside the jungle village, climbing the east mountain.

Mesa palette (red sandstone, terracotta, copper domes, gold, cream trim) and built on the real terrain: every
building stands at its own ground height, the courtyards are terraced to follow the ups and downs, and a chain of
halls, towers and arched viaducts climbs the slope east of the valley to a domed citadel on the summit.

World coordinates (from the user's region files): valley palace around X 1000..1100, Z -305..-180 (ground Y ~180-197);
the summit citadel around X 1166..1196, Z -292..-246 (ground Y ~255-272). The front faces north, toward the village.
"""
import math

import numpy as np

from voxel import World, render, AIR
import realterrain

WALL = 'smooth_red_sandstone'
BASE = 'red_sandstone'
BAND = 'cut_red_sandstone'
ACCENT = 'chiseled_red_sandstone'
TRIM = 'smooth_sandstone'          # cream trim, like the chateau reference
TRIM2 = 'cut_sandstone'
ROOF = 'red_terracotta'
ROOF2 = 'brown_terracotta'
DOME = 'waxed_copper_block'
GOLD = 'gold_block'
GLASS = 'orange_stained_glass'
GLASS2 = 'yellow_stained_glass'
FLOORING = 'spruce_planks'
CX = 1050


class Site:
    """The real ground (top solid block per column) plus a record of where terrain must be cut away."""

    def __init__(self, H, hx0, hz0):
        self.H, self.hx0, self.hz0 = H, hx0, hz0
        self.cut = {}                       # (x, z) -> clear every terrain block at or above this y

    def g(self, x, z):
        return int(self.H[z - self.hz0, x - self.hx0])

    def median(self, x0, z0, x1, z1):
        return int(round(float(np.median(self.H[z0 - self.hz0:z1 - self.hz0 + 1, x0 - self.hx0:x1 - self.hx0 + 1]))))

    def clear(self, x, z, y):
        self.cut[(x, z)] = min(self.cut.get((x, z), 10 ** 6), y)


# ---------------------------------------------------------------- small details
def pinnacle(w, x, y, z, h=3):
    for k in range(h):
        w.set(x, y + k, z, TRIM2)
    w.set(x, y + h, z, GOLD)
    w.set(x, y + h + 1, z, 'end_rod')


def banner(w, x, y, z, length=6):
    for k in range(length):
        w.set(x, y - k, z, 'red_wool')
    w.set(x, y - length, z, 'yellow_wool')
    w.set(x, y + 1, z, GOLD)


def tree(w, x, y, z):
    """A flat-topped acacia, at home in the mesa."""
    h = 4 + (x * 3 + z) % 3
    for k in range(h):
        w.set(x, y + k, z, 'acacia_log')
    lean = 1 if (x + z) % 2 else -1
    w.set(x + lean, y + h, z, 'acacia_log')
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if abs(dx) + abs(dz) <= 4:
                w.set(x + lean + dx, y + h + 1, z + dz, 'acacia_leaves')
            if abs(dx) + abs(dz) <= 2:
                w.set(x + lean + dx, y + h + 2, z + dz, 'acacia_leaves')


def foundation(w, site, x, z, top, name=BASE):
    """Fill a column from the real ground up to `top`, and cut any terrain that stands above `top`."""
    for y in range(site.g(x, z) + 1, top + 1):
        w.set(x, y, z, name)
    site.clear(x, z, top + 1)


def dome(w, cx, y0, cz, r, lantern=True):
    """Copper dome with gold ribs and an optional open lantern with a gold finial."""
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            for y in range(y0, y0 + r + 1):
                d = math.sqrt((x - cx) ** 2 + (z - cz) ** 2 + ((y - y0) * 1.15) ** 2)
                if r - 1.0 < d <= r + 0.3:
                    ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
                    w.set(x, y, z, GOLD if (ang < 3.5 or ang > 41.5) and y > y0 else DOME)
    top = y0 + int(r / 1.15)
    if lantern and r >= 6:
        for y in range(top, top + 4):
            for x in range(cx - 2, cx + 3):
                for z in range(cz - 2, cz + 3):
                    if abs(x - cx) == 2 and abs(z - cz) == 2:
                        w.set(x, y, z, TRIM2)
                    elif abs(x - cx) == 2 or abs(z - cz) == 2:
                        w.set(x, y, z, GLASS2 if y > top else TRIM)
        dome(w, cx, top + 4, cz, 2, lantern=False)
        top += 6
    for k in range(1, 3):
        w.set(cx, top + k, cz, GOLD)
    w.set(cx, top + 3, cz, 'end_rod')
    return top + 3


def drum(w, cx, cz, y0, y1, r):
    for y in range(y0, y1 + 1):
        for x in range(cx - r - 1, cx + r + 2):
            for z in range(cz - r - 1, cz + r + 2):
                d = math.hypot(x - cx, z - cz)
                if r - 0.6 < d <= r + 0.5:
                    ang = int(math.degrees(math.atan2(z - cz, x - cx)) % 360)
                    if y in (y0, y1):
                        name = TRIM
                    elif ang % 24 < 6:
                        name = TRIM2
                    elif y0 + 2 <= y <= y1 - 2:
                        name = GLASS
                    else:
                        name = WALL
                    w.set(x, y, z, name)
                elif d <= r - 0.6:
                    w.set(x, y, z, AIR)
                elif r + 0.5 < d <= r + 1.4 and y == y1:
                    w.set(x, y, z, TRIM)


def turret(w, cx, cz, y0, y1, r=2, roof=ROOF):
    """Slim round turret with window slits, a cream ring, and a steep cone with a gold tip."""
    for y in range(y0, y1 + 1):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = math.hypot(x - cx, z - cz)
                if d <= r + 0.5:
                    w.set(x, y, z, WALL if d > r - 0.6 else AIR)
    for y in range(y0 + 3, y1 - 1, 5):
        for (dx, dz) in ((r, 0), (-r, 0), (0, r), (0, -r)):
            w.set(cx + dx, y, cz + dz, GLASS)
    for x in range(cx - r - 1, cx + r + 2):
        for z in range(cz - r - 1, cz + r + 2):
            if r + 0.4 < math.hypot(x - cx, z - cz) <= r + 1.5:
                w.set(x, y1, z, TRIM)
    y = y1 + 1
    rr = r + 1
    while rr >= 0:
        for _ in range(3 if rr > 0 else 1):
            for x in range(cx - rr, cx + rr + 1):
                for z in range(cz - rr, cz + rr + 1):
                    if rr - 0.6 < math.hypot(x - cx, z - cz) <= rr + 0.5 or rr == 0:
                        w.set(x, y, z, roof)
            y += 1
        rr -= 1
    w.set(cx, y, cz, GOLD)
    w.set(cx, y + 1, cz, GOLD)
    w.set(cx, y + 2, cz, 'end_rod')
    return y + 2


# ---------------------------------------------------------------- buildings
def facade_run(w, cells, y0, storeys, sh, out):
    """Decorate one wall. `cells` is the list of (x, z) along the wall, `out` is the outward (dx, dz).

    Every 4 blocks: a cream pilaster standing proud; between them a window two wide with a cream sill, a carved
    lintel and a cream hood; a red cornice at every storey line; a cream cornice and balustrade on top."""
    ox, oz = out
    n = len(cells)
    for i, (x, z) in enumerate(cells):
        bay = i % 4
        for s in range(storeys):
            ys = y0 + s * sh
            if bay == 0 or i in (0, n - 1):
                for y in range(ys, ys + sh):
                    w.set(x + ox, y, z + oz, TRIM2)
            elif bay in (1, 2) and 1 < i < n - 2:
                for y in range(ys + 2, ys + sh - 1):
                    w.set(x, y, z, GLASS)
                w.set(x, ys + 1, z, TRIM)
                w.set(x + ox, ys + 1, z + oz, TRIM)
                w.set(x, ys + sh - 1, z, ACCENT)
                w.set(x + ox, ys + sh - 1, z + oz, TRIM)
            w.set(x + ox, ys + sh, z + oz, BAND)
        w.set(x + ox, y0 + storeys * sh, z + oz, TRIM)
        w.set(x + ox, y0 + storeys * sh + 1, z + oz, 'sandstone_wall' if i % 2 else TRIM2)


def rect_cells(x0, z0, x1, z1):
    """The four walls as (cells, outward) pairs: north, south, west, east."""
    return [([(x, z0) for x in range(x0, x1 + 1)], (0, -1)), ([(x, z1) for x in range(x0, x1 + 1)], (0, 1)),
            ([(x0, z) for z in range(z0, z1 + 1)], (-1, 0)), ([(x1, z) for z in range(z0, z1 + 1)], (1, 0))]


def mansard(w, x0, z0, x1, z1, y, steep=3):
    """A French-style roof: a steep lower slope with dormers every 6 blocks, then a gentler hipped top."""
    k = 0
    while True:
        a, b, c, d = x0 + k, x1 - k, z0 + k, z1 - k
        if b - a <= 1 or d - c <= 1:
            for x in range(a, b + 1):
                for z in range(c, d + 1):
                    w.set(x, y, z, ROOF2)
            return y
        for _ in range(2 if k < steep else 1):
            for x in range(a, b + 1):
                w.set(x, y, c, ROOF)
                w.set(x, y, d, ROOF)
            for z in range(c, d + 1):
                w.set(a, y, z, ROOF)
                w.set(b, y, z, ROOF)
            y += 1
        if k == 0:                                         # dormers on the first step
            for x in range(a + 3, b - 2, 6):
                for z in (c, d):
                    w.set(x, y - 2, z, GLASS)
                    w.set(x, y - 1, z, GLASS)
                    for dxx in (-1, 1):
                        w.set(x + dxx, y - 2, z, TRIM)
                        w.set(x + dxx, y - 1, z, TRIM)
                    w.set(x, y, z, TRIM)
                    w.set(x, y + 1, z, GOLD)
            for z in range(c + 3, d - 2, 6):
                for x in (a, b):
                    w.set(x, y - 2, z, GLASS)
                    w.set(x, y - 1, z, GLASS)
                    w.set(x, y, z, TRIM)
                    w.set(x, y + 1, z, GOLD)
        k += 1


def building(w, site, x0, z0, x1, z1, storeys=2, sh=6, floor=None, turrets=True, roof=True):
    """A chateau-style block standing at its own ground height, with a foundation down to the real ground."""
    if floor is None:
        floor = site.median(x0, z0, x1, z1)
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            foundation(w, site, x, z, floor)
            w.set(x, floor, z, TRIM if (x + z) % 2 else BAND)
    y0 = floor + 1
    top = y0 + storeys * sh
    w.walls(x0, y0, z0, x1, top, z1, WALL)
    for s in range(1, storeys):
        w.box(x0 + 1, y0 + s * sh, z0 + 1, x1 - 1, y0 + s * sh, z1 - 1, FLOORING)
    for (cells, out) in rect_cells(x0, z0, x1, z1):
        facade_run(w, cells, y0, storeys, sh, out)
    for x in range(x0 - 1, x1 + 2):                         # bands on tall foundations (the downhill sides)
        for z in (z0 - 1, z1 + 1):
            for y in range(site.g(x, z) + 1, floor):
                if (floor - y) % 5 == 0:
                    w.set(x, y, z + (-1 if z == z0 - 1 else 1), BAND)
    for z in range(z0 - 1, z1 + 2):
        for x in (x0 - 1, x1 + 1):
            for y in range(site.g(x, z) + 1, floor):
                if (floor - y) % 5 == 0:
                    w.set(x + (-1 if x == x0 - 1 else 1), y, z, BAND)
    rtop = top + 2
    if roof:
        rtop = mansard(w, x0, z0, x1, z1, top + 2)
    if turrets:
        for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            turret(w, x, z, y0, top + 6, 2)
    return floor, top, rtop


def round_tower(w, site, cx, cz, r, height, roof_dome=False):
    floor = min(site.g(x, z) for x in range(cx - r, cx + r + 1) for z in range(cz - r, cz + r + 1))
    for x in range(cx - r - 1, cx + r + 2):
        for z in range(cz - r - 1, cz + r + 2):
            if math.hypot(x - cx, z - cz) <= r + 0.5:
                for y in range(floor - 3, site.g(x, z) + 1):
                    w.set(x, y, z, BASE)
    y1 = floor + height
    for y in range(floor + 1, y1 + 1):
        for x in range(cx - r - 1, cx + r + 2):
            for z in range(cz - r - 1, cz + r + 2):
                d = math.hypot(x - cx, z - cz)
                if d <= r + 0.5:
                    w.set(x, y, z, WALL if d > r - 0.6 else AIR)
                    site.clear(x, z, floor + 1)
        if (y - floor) % 8 == 0:
            for x in range(cx - r - 1, cx + r + 2):
                for z in range(cz - r - 1, cz + r + 2):
                    if r + 0.4 < math.hypot(x - cx, z - cz) <= r + 1.2:
                        w.set(x, y, z, BAND)
    for y in range(floor + 4, y1 - 3, 8):
        for (dx, dz) in ((r, 0), (-r, 0), (0, r), (0, -r)):
            for k in range(3):
                w.set(cx + dx, y + k, cz + dz, GLASS)
            w.set(cx + dx, y + 3, cz + dz, ACCENT)
    for x in range(cx - r - 1, cx + r + 2):                 # crown
        for z in range(cz - r - 1, cz + r + 2):
            d = math.hypot(x - cx, z - cz)
            if r + 0.4 < d <= r + 1.5:
                w.set(x, y1, z, TRIM)
                if (x + z) % 2 == 0:
                    w.set(x, y1 + 1, z, TRIM2)
    if roof_dome:
        drum(w, cx, cz, y1 + 1, y1 + 4, r - 1)
        return dome(w, cx, y1 + 5, cz, r - 1)
    return turret(w, cx, cz, y1 + 1, y1 + 3, r - 1)


def viaduct(w, site, a, b, width=5):
    """An arched bridge from a=(x, y, z) to b=(x, y, z): a sloping deck with cream parapets and lanterns, carried on
    piers that go down to the real ground, with round arches between them. Where the ground is higher than the
    deck, the path is cut into the slope."""
    (xa, ya, za), (xb, yb, zb) = a, b
    n = max(abs(xb - xa), abs(zb - za))
    ux, uz = (xb - xa) / n, (zb - za) / n
    px, pz = -uz, ux
    half = width // 2
    for i in range(n + 1):
        cx, cz = xa + ux * i, za + uz * i
        deck = int(round(ya + (yb - ya) * i / n))
        pier = i % 8 == 0
        arch_h = 0 if pier else int(round(5 * math.sin(math.pi * (i % 8) / 8)))
        for s in range(-half - 1, half + 2):
            x, z = int(round(cx + px * s)), int(round(cz + pz * s))
            ground = site.g(x, z)
            edge = abs(s) == half + 1
            if ground >= deck:
                for y in range(ground - 1, deck):
                    w.set(x, y, z, BASE)
            else:
                bottom = ground + 1 if pier else max(ground + 1, deck - 2 - arch_h)
                for y in range(bottom, deck):
                    w.set(x, y, z, TRIM2 if pier and edge else BAND if y == deck - 1 else WALL)
            w.set(x, deck, z, TRIM if edge else (BAND if s == 0 else 'smooth_sandstone'))
            if edge:
                w.set(x, deck + 1, z, 'sandstone_wall' if i % 4 else TRIM2)
                if i % 8 == 4:
                    w.set(x, deck + 2, z, 'lantern')
            site.clear(x, z, deck + 1)
        if pier and 0 < i < n:
            for s in (-half - 1, half + 1):
                x, z = int(round(cx + px * s)), int(round(cz + pz * s))
                pinnacle(w, x, deck + 1, z, 2)


def terraces(w, site, x0, z0, x1, z1, cell=10, skip=()):
    """Courtyards that follow the ground: each cell is levelled to its own height (in steps of 2), with retaining
    walls, balustrades and steps where it meets a lower cell; gardens, fountains and lantern posts on top."""
    def skipped(x, z, m=0):
        return any(sx0 - m <= x <= sx1 + m and sz0 - m <= z <= sz1 + m for (sx0, sz0, sx1, sz1) in skip)

    levels = {}
    for cx in range(x0, x1, cell):
        for cz in range(z0, z1, cell):
            levels[(cx, cz)] = 2 * round(site.median(cx, cz, min(cx + cell - 1, x1), min(cz + cell - 1, z1)) / 2)
    for (cx, cz), lv in levels.items():
        ex, ez = min(cx + cell - 1, x1), min(cz + cell - 1, z1)
        kind = ((cx - x0) // cell + (cz - z0) // cell) % 3
        for x in range(cx, ex + 1):
            for z in range(cz, ez + 1):
                if skipped(x, z):
                    continue
                foundation(w, site, x, z, lv, BASE)
                w.set(x, lv, z, 'grass_block' if kind == 0 else (TRIM if (x + z) % 2 else BAND))
        for (nx, nz, edge) in ((cx + cell, cz, 'e'), (cx - cell, cz, 'w'), (cx, cz + cell, 's'), (cx, cz - cell, 'n')):
            nl = levels.get((nx, nz))
            if nl is None or nl >= lv:
                continue
            cells = ([(ex, z) for z in range(cz, ez + 1)] if edge == 'e' else [(cx, z) for z in range(cz, ez + 1)] if edge == 'w'
                     else [(x, ez) for x in range(cx, ex + 1)] if edge == 's' else [(x, cz) for x in range(cx, ex + 1)])
            mid = len(cells) // 2
            for i, (x, z) in enumerate(cells):
                if skipped(x, z):
                    continue
                w.set(x, lv - 1, z, ACCENT if i % 3 == 0 else BAND)
                if abs(i - mid) > 1:
                    w.set(x, lv + 1, z, 'red_sandstone_wall' if i % 3 else TRIM2)
                else:
                    w.set(x, lv, z, 'smooth_sandstone')
        mx, mz = (cx + ex) // 2, (cz + ez) // 2
        if skipped(mx, mz, 3):
            continue
        if kind == 0:
            tree(w, mx, lv + 1, mz)
            for (dx, dz) in ((-3, -3), (3, 3), (-3, 3), (3, -3)):
                w.set(mx + dx, lv + 1, mz + dz, ('poppy', 'dandelion', 'cornflower', 'rose_bush')[(mx + dx) % 4])
        elif kind == 1:
            for x in range(mx - 2, mx + 3):
                for z in range(mz - 2, mz + 3):
                    w.set(x, lv + 1, z, TRIM if abs(x - mx) == 2 or abs(z - mz) == 2 else 'water')
            w.set(mx, lv + 2, mz, TRIM2)
            w.set(mx, lv + 3, mz, GOLD)
            w.set(mx, lv + 4, mz, 'water')
        else:
            for y in range(lv + 1, lv + 4):
                w.set(mx, y, mz, TRIM2)
            w.set(mx, lv + 4, mz, 'lantern')
    return levels


def chateau(w, site):
    """The main palace in the valley: a chateau front with two towered wings, a tall centre, and a grand stair."""
    floor = site.median(1018, -262, 1082, -226)
    building(w, site, 1018, -258, 1036, -228, storeys=3, sh=6, floor=floor)
    building(w, site, 1064, -258, 1082, -228, storeys=3, sh=6, floor=floor)
    _, top, _ = building(w, site, 1036, -254, 1064, -222, storeys=4, sh=6, floor=floor, turrets=False, roof=False)
    mansard(w, 1035, -255, 1065, -221, top + 2, steep=4)
    # the central pavilion: taller, with a carved gable, a rose window and a spirelet
    for x in range(1041, 1060):
        for z in range(-263, -253):
            foundation(w, site, x, z, floor)
    w.walls(1042, floor + 1, -262, 1058, top + 8, -254, WALL)
    for (cells, out) in rect_cells(1042, -262, 1058, -254)[:1] + rect_cells(1042, -262, 1058, -254)[2:]:
        facade_run(w, cells, floor + 1, 4, 6, out)
    for k in range(9):
        for x in range(1042 + k, 1059 - k):
            w.set(x, top + 9 + k, -262, ACCENT if x in (1042 + k, 1058 - k) else WALL)
            for z in range(-261, -253):
                if x in (1042 + k, 1058 - k):
                    w.set(x, top + 9 + k, z, ROOF)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            d = math.hypot(dx, dy)
            if d <= 3.4:
                w.set(CX + dx, top + 12 + dy, -263, GOLD if d < 1 else (TRIM if d > 2.5 or dx == 0 or dy == 0 else GLASS2))
    sp = turret(w, CX, -258, top + 18, top + 22, 3, roof=ROOF2)
    # the great door: a round arch with a cream frame, gold keystone and dark oak doors
    for y in range(floor + 1, floor + 10):
        half = 3 if y < floor + 7 else int(round(math.sqrt(max(0, 9 - (y - floor - 6) ** 2))))
        for x in range(CX - half, CX + half + 1):
            w.set(x, y, -262, AIR)
            w.set(x, y, -261, AIR)
        w.set(CX - half - 1, y, -263, TRIM)
        w.set(CX + half + 1, y, -263, TRIM)
    w.set(CX, floor + 10, -263, GOLD)
    w.box(CX - 3, floor + 1, -260, CX + 3, floor + 6, -260, 'dark_oak_planks')
    # a grand stair fanning down the front, with lantern plinths
    for k in range(8):
        for x in range(CX - 6 - k // 2, CX + 7 + k // 2):
            z = -264 - k
            foundation(w, site, x, z, floor - k // 2)
            w.set(x, floor - k // 2, z, TRIM if k % 2 == 0 else 'smooth_sandstone')
    for x in (CX - 10, CX + 10):
        for y in range(floor - 3, floor + 3):
            w.set(x, y, -268, TRIM2)
        w.set(x, floor + 3, -268, GOLD)
        w.set(x, floor + 4, -268, 'lantern')
    for x in (1027, 1073):
        banner(w, x, floor + 17, -260, 8)
    for x in (1045, 1055):
        banner(w, x, floor + 22, -263, 9)
    return floor, top, sp


def roof_terrace(w, x0, z0, x1, z1, y):
    """A flat roof made into a walkable terrace: chequered paving, a balustrade and gold-tipped pinnacles."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, y, z, TRIM if (x + z) % 2 else BAND)
            if x in (x0, x1) or z in (z0, z1):
                w.set(x, y + 1, z, 'sandstone_wall')
    for x in range(x0, x1 + 1, 4):
        pinnacle(w, x, y + 1, z0, 2)
        pinnacle(w, x, y + 1, z1, 2)
    for z in range(z0, z1 + 1, 4):
        pinnacle(w, x0, y + 1, z, 2)
        pinnacle(w, x1, y + 1, z, 2)


def basilica(w, site):
    """Behind the chateau: a domed hall on a windowed drum, with four small domes at its corners."""
    cx, cz = CX, -200
    x0, z0, x1, z1 = cx - 16, cz - 14, cx + 16, cz + 14
    f, top, _ = building(w, site, x0, z0, x1, z1, storeys=3, sh=6, turrets=False, roof=False)
    roof_terrace(w, x0, z0, x1, z1, top + 1)
    drum(w, cx, cz, top + 2, top + 12, 11)
    t = dome(w, cx, top + 13, cz, 11)
    for (dx, dz) in ((-12, -10), (12, -10), (-12, 10), (12, 10)):
        drum(w, cx + dx, cz + dz, top + 2, top + 5, 3)
        dome(w, cx + dx, top + 6, cz + dz, 3)
    return t


def gatehouse(w, site):
    """The north gate, facing the village: twin round towers, an arched passage and a lantern road out."""
    floor = site.median(1038, -310, 1062, -300)
    for x in range(1036, 1065):
        for z in range(-312, -299):
            foundation(w, site, x, z, floor)
    w.walls(1041, floor + 1, -310, 1059, floor + 16, -301, WALL)
    for (cells, out) in rect_cells(1041, -310, 1059, -301):
        facade_run(w, cells, floor + 1, 2, 7, out)
    for y in range(floor + 1, floor + 11):
        half = 3 if y < floor + 8 else 2 if y < floor + 10 else 1
        for x in range(CX - half, CX + half + 1):
            for z in range(-311, -300):
                w.set(x, y, z, AIR)
    w.set(CX, floor + 11, -311, GOLD)
    for x in range(1041, 1060):
        if x % 2:
            w.set(x, floor + 17, -310, TRIM2)
            w.set(x, floor + 17, -301, TRIM2)
    t1 = round_tower(w, site, 1037, -306, 4, 26)
    t2 = round_tower(w, site, 1063, -306, 4, 26)
    for x in (1046, 1054):
        banner(w, x, floor + 15, -311, 7)
    for z in range(-330, -311):
        for x in range(CX - 3, CX + 4):
            w.set(x, site.g(x, z), z, 'smooth_sandstone' if x in (CX - 3, CX + 3) else BAND)
        if z % 5 == 0:
            for x in (CX - 4, CX + 4):
                gy = site.g(x, z)
                w.set(x, gy + 1, z, TRIM2)
                w.set(x, gy + 2, z, 'lantern')
    return floor, max(t1, t2)


def walls_round(w, site, pts, h=9):
    """A curtain wall that rides up and down with the ground between the points, with a crenellated top."""
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        n = max(abs(xb - xa), abs(zb - za))
        for i in range(n + 1):
            x = int(round(xa + (xb - xa) * i / n))
            z = int(round(za + (zb - za) * i / n))
            g = site.g(x, z)
            for y in range(g - 1, g + h):
                w.set(x, y, z, BAND if y == g + h - 3 else WALL)
            w.set(x, g + h, z, TRIM)
            if i % 2 == 0:
                w.set(x, g + h + 1, z, TRIM2)
            site.clear(x, z, g + 1)


def climb(w, site):
    """The chain up the east mountain: a hall on the lower slope, a domed tower, a hall higher up, and the citadel
    on the summit, each at its own ground height and joined by arched viaducts (references 2 and 4)."""
    out = {}
    fa, ta, _ = building(w, site, 1100, -262, 1118, -240, storeys=2, sh=6)
    out['hall'] = (1109, ta, -251)
    gb = min(site.g(x, z) for x in range(1131, 1142) for z in range(-257, -247))
    tb = round_tower(w, site, 1136, -252, 5, 30, roof_dome=True)
    out['tower'] = (1136, tb, -252)
    fc, tc, _ = building(w, site, 1148, -274, 1164, -258, storeys=2, sh=6)
    out['upper'] = (1156, tc, -266)
    fs, ts, _ = building(w, site, 1170, -288, 1192, -256, storeys=3, sh=7, turrets=False, roof=False)
    roof_terrace(w, 1170, -288, 1192, -256, ts + 1)
    drum(w, 1181, -272, ts + 2, ts + 9, 8)
    citadel_top = dome(w, 1181, ts + 10, -272, 8)
    for (x, z) in ((1169, -289), (1193, -289), (1169, -255), (1193, -255)):
        round_tower(w, site, x, z, 3, ts - site.g(x, z) + 6, roof_dome=True)
    out['citadel'] = (1181, citadel_top, -272)
    viaduct(w, site, (1083, fa + 1, -243), (1099, fa + 1, -243))
    viaduct(w, site, (1119, fa + 7, -252), (1130, gb + 10, -252))
    viaduct(w, site, (1142, gb + 10, -254), (1147, fc + 1, -264))
    viaduct(w, site, (1165, fc + 7, -268), (1169, fs + 1, -270))
    return out


def palace(w, site):
    gate_floor, gate_top = gatehouse(w, site)
    floor, top, spire = chateau(w, site)
    btop = basilica(w, site)
    climb_pts = climb(w, site)
    skip = [(1015, -270, 1085, -218), (1033, -215, 1067, -185), (1034, -313, 1066, -298)]
    terraces(w, site, 1000, -296, 1098, -180, cell=10, skip=skip)
    walls_round(w, site, [(996, -300), (996, -178), (1098, -178)])
    walls_round(w, site, [(996, -300), (1032, -300)])
    walls_round(w, site, [(1068, -300), (1098, -300), (1098, -268)])
    for (x, z) in ((996, -300), (996, -178), (1098, -178)):
        round_tower(w, site, x, z, 3, 18)
    return {'gate': (CX, gate_top, -306), 'chateau': (CX, spire, -258), 'basilica': (CX, btop, -200), **climb_pts}


# ---------------------------------------------------------------- terrain fit and rendering
def compose(H, N, hx0, hz0, floor_cut=140):
    site = Site(H, hx0, hz0)
    w = World()
    tops = palace(w, site)
    terrain = realterrain.voxels(H, N, hx0, hz0, step_floor=floor_cut)
    terrain = {k: v for k, v in terrain.items() if k[1] < site.cut.get((k[0], k[2]), 10 ** 6)}
    terrain.update(w.b)
    return terrain, w, site, tops


def turn(blocks, labels, cx=1095, cz=-240):
    """Rotate 180 degrees, so the renderer (which shows south and east faces) shows the north front instead."""
    b = {(2 * cx - x, y, 2 * cz - z): v for (x, y, z), v in blocks.items()}
    lab = [(2 * cx - x, y, 2 * cz - z, t, dx, dy) for (x, y, z, t, dx, dy) in labels]
    return b, lab


if __name__ == '__main__':
    import sys
    S = sys.argv[1]
    H = np.load(S + '/map/basin_H.npy')
    N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
    hx0, hz0 = 880, -480
    allv, w, site, t = compose(H, N, hx0, hz0)
    print('palace blocks', len(w.b), {k: v[1] for k, v in t.items()})
    sky = ((120, 170, 225), (235, 205, 170))
    lab = [(*t['citadel'], 'Summit citadel', 120, -60), (*t['chateau'], 'Sunhaven Palace', -260, -80),
           (1000, site.g(1000, -400), -400, 'Jungle village', -220, -40)]
    b, lab = turn(allv, lab)
    render(b, S + '/renders/valley_castle_wide.png', 'Sunhaven Palace, in your valley and up the east mountain', labels=lab,
           bg=sky, subtitle='Seen from the village side (north). Real terrain; everything stands at its own ground height')
    close = {k: v for k, v in allv.items() if 982 <= k[0] <= 1205 and -335 <= k[2] <= -165 and k[1] >= 172}
    lab = [(*t['citadel'], f"Summit citadel (dome top Y {t['citadel'][1]})", 60, -60),
           (*t['upper'], 'Upper hall', 140, -30), (*t['tower'], 'Domed tower', 170, 10),
           (*t['hall'], 'Slope hall + viaducts', 200, 60),
           (*t['basilica'], 'Domed basilica', -120, -110), (*t['chateau'], 'Chateau + great door', -330, -40),
           (*t['gate'], 'North gatehouse (toward the village)', -380, 80),
           (1020, site.g(1020, -285) + 2, -285, 'Terraced gardens that follow the ground', -420, 160)]
    b, lab = turn(close, lab)
    render(b, S + '/renders/valley_castle_close.png', 'Sunhaven Palace: close-up', labels=lab, bg=sky, size=2400,
           subtitle='Red sandstone, terracotta, copper domes and gold; climbing the slope from the valley to the summit')
