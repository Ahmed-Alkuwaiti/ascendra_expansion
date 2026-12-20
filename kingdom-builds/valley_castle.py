"""The second castle: Sunhaven Palace, in the mesa valley beside the jungle village, climbing the east mountain.

Mesa palette (red sandstone, terracotta, copper domes, gold, cream trim), built on the real terrain. A huge curtain
wall rides the ground right round the valley, up the mountain slopes on the east and west, with a giant gatehouse in
the middle of each of the four sides. Avenues lead from the four gates to the centrepiece: a round lake with an
island that rises in three arcaded tiers with waterfalls, crowned by a great domed palace and four tall minarets.

World coordinates (from the user's region files): wall X 962..1140, Z -300..-122; centre X 1050, Z -212; valley
floor Y ~180-190. The north gate faces the jungle village.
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
CX = 1067
MAX_Y = 316                                       # stay under the world's build limit (319)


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


def tile_band(w, cx, cz, r, y, rows=3):
    """A Persian tile frieze round a cylinder: turquoise and white checker, glazed tiles, a gold dot course."""
    for x in range(int(cx - r - 2), int(cx + r + 3)):
        for z in range(int(cz - r - 2), int(cz + r + 3)):
            d = math.hypot(x - cx, z - cz)
            if not (r - 0.6 < d <= r + 0.5):
                continue
            for k in range(rows):
                yy = y + k
                if k == 0 or k == rows - 1:
                    name = 'cyan_glazed_terracotta' if (x + z) % 2 else 'white_glazed_terracotta'
                else:
                    name = 'light_blue_glazed_terracotta' if (x + z + yy) % 3 else GOLD
                w.set(x, yy, z, name)


def muqarnas(w, cx, cz, r, y, depth=3):
    """Stepped corbels under a balcony: rings that grow outward as they rise."""
    for k in range(depth):
        rr = r + k * 0.8
        for x in range(int(cx - rr - 2), int(cx + rr + 3)):
            for z in range(int(cz - rr - 2), int(cz + rr + 3)):
                d = math.hypot(x - cx, z - cz)
                if rr - 0.5 < d <= rr + 0.5:
                    w.set(x, y - depth + k, z, (ACCENT, TRIM, 'cyan_glazed_terracotta')[(k + x + z) % 3] if k == depth - 1 else (BAND if (x + z) % 2 else TRIM))


def dome(w, cx, y0, cz, r, lantern=True, squash=1.15):
    """Copper dome with gold ribs and an optional open lantern with a gold finial."""
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            for y in range(y0, y0 + r + 1):
                d = math.sqrt((x - cx) ** 2 + (z - cz) ** 2 + ((y - y0) * squash) ** 2)
                if r - 1.0 < d <= r + 0.3:
                    ang = math.degrees(math.atan2(z - cz, x - cx)) % 45
                    if (ang < 3.5 or ang > 41.5) and y > y0:
                        name = GOLD
                    elif r >= 4 and (y - y0) % 4 == 0:
                        name = 'cut_copper'                       # horizontal courses
                    elif r >= 4 and (int(ang // 7.5) + (y - y0)) % 4 == 0:
                        name = 'oxidized_cut_copper'              # turquoise diamonds
                    else:
                        name = DOME
                    w.set(x, y, z, name)
    top = y0 + int(r / squash)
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
    y1 = min(floor + height, 286 - 3 * r)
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
    for y in range(floor + 6, y1 - 1, 8):                   # patterned bands, kremlin style
        for x in range(cx - r - 1, cx + r + 2):
            for z in range(cz - r - 1, cz + r + 2):
                d = math.hypot(x - cx, z - cz)
                if r - 0.6 < d <= r + 0.5 and w.get(x, y, z) == 'minecraft:' + WALL:
                    w.set(x, y, z, 'yellow_terracotta' if (x + z) % 2 else 'white_terracotta')
                    if w.get(x, y + 1, z) == 'minecraft:' + WALL and (x + z) % 2 == 0:
                        w.set(x, y + 1, z, 'red_terracotta')
    for (dx, dz) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):   # four crown spires
        k = int(round((r + 0.8) / math.sqrt(2)))
        pinnacle(w, cx + dx * k, y1 + 1, cz + dz * k, 3 + r // 2)
    r2 = max(2, r - 2)                                     # a second, narrower stage with arched windows
    s1 = y1 + 1 + max(4, r)
    for y in range(y1 + 1, s1 + 1):
        for x in range(cx - r2 - 1, cx + r2 + 2):
            for z in range(cz - r2 - 1, cz + r2 + 2):
                d = math.hypot(x - cx, z - cz)
                if r2 - 0.6 < d <= r2 + 0.5:
                    ang = int(math.degrees(math.atan2(z - cz, x - cx)) % 360)
                    if y in (y1 + 1, s1):
                        w.set(x, y, z, TRIM)
                    elif ang % 45 < 12:
                        w.set(x, y, z, TRIM2)
                    elif y < s1 - 1:
                        w.set(x, y, z, GLASS)
                    else:
                        w.set(x, y, z, ACCENT)
                elif d <= r2 - 0.6:
                    w.set(x, y, z, AIR)
    if roof_dome:
        drum(w, cx, cz, s1 + 1, s1 + 2, r2)
        return dome(w, cx, s1 + 3, cz, r2)
    return turret(w, cx, cz, s1 + 1, s1 + 2, r2)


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


def terraces(w, site, x0, z0, x1, z1, cell=10, skip=(), city=False):
    """Courtyards that follow the ground: each cell is levelled to its own height (in steps of 2), with retaining
    walls, balustrades and steps where it meets a lower cell; gardens, fountains and lantern posts on top."""
    def skipped(x, z, m=0):
        if callable(skip):
            return skip(x, z, m)
        return any(sx0 - m <= x <= sx1 + m and sz0 - m <= z <= sz1 + m for (sx0, sz0, sx1, sz1) in skip)

    levels = {}
    for cx in range(x0, x1, cell):
        for cz in range(z0, z1, cell):
            levels[(cx, cz)] = 2 * round(site.median(cx, cz, min(cx + cell - 1, x1), min(cz + cell - 1, z1)) / 2)
    for (cx, cz), lv in levels.items():
        ex, ez = min(cx + cell - 1, x1), min(cz + cell - 1, z1)
        kind = ((cx - x0) // cell + (cz - z0) // cell) % 3
        seed = (cx * 7919 + cz * 104729) & 0xffff
        if city and seed % 9 not in (0, 1):
            kind = 3                                       # a house
        for x in range(cx, ex + 1):
            for z in range(cz, ez + 1):
                if skipped(x, z):
                    continue
                foundation(w, site, x, z, lv, BASE)
                w.set(x, lv, z, 'grass_block' if kind == 0 else (TRIM if (x + z) % 2 else BAND) if kind < 3 else
                      ('smooth_sandstone' if (x + z) % 3 else 'cut_red_sandstone'))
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
        if kind == 3:
            if not any(skipped(x, z) for x in (cx, ex) for z in (cz, ez)):
                if seed % 11 == 4:
                    market_stall(w, cx + 1, cz + 2, ex - 1, ez - 2, lv, seed)
                elif seed % 11 == 7:
                    well(w, mx, mz, lv)
                else:
                    house(w, cx + 1, cz + 1, ex - 1, ez - 1, lv, seed)
        elif kind == 0:
            tree(w, mx, lv + 1, mz)
            for (dx, dz) in ((-3, -3), (3, 3), (-3, 3), (3, -3)):
                w.set(mx + dx, lv + 1, mz + dz, ('poppy', 'dandelion', 'cornflower', 'rose_bush')[(mx + dx) % 4])
        elif kind == 1:
            for x in range(mx - 2, mx + 3):
                for z in range(mz - 2, mz + 3):
                    w.set(x, lv + 1, z, TRIM if abs(x - mx) == 2 or abs(z - mz) == 2 else 'water')
            w.set(mx, lv + 2, mz, TRIM2)
            w.set(mx, lv + 3, mz, GOLD)
            w.set(mx, lv + 4, mz, 'lantern')
        else:
            for y in range(lv + 1, lv + 4):
                w.set(mx, y, mz, TRIM2)
            w.set(mx, lv + 4, mz, 'lantern')
    return levels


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


# ---------------------------------------------------------------- the great wall and its four gates
RX0, RX1, RZ0, RZ1 = 936, 1198, -300, -100       # the outer face of the curtain wall
CZ = -200                                         # the centre of the valley (x is CX)
WALL_H = 32
WALL_T = 8
GATE_HALF = 34
GATES = [(CX, RZ0, (0, -1)), (CX, RZ1, (0, 1)), (RX0, CZ, (-1, 0)), (RX1, CZ, (1, 0))]                                    # gatehouse + its towers take this much of the wall either side


def smooth_ground(site, r=4):
    """Ground heights averaged over a (2r+1) square, so the wall rides the hills without jagging at every block."""
    H = site.H.astype(float)
    c = np.pad(H, r, mode='edge').cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    n = 2 * r + 1
    S = (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)
    site.S = S
    site.sg = lambda x, z: int(round(S[z - site.hz0, x - site.hx0]))


def ring_wall(w, site, gates):
    """The curtain wall, riding the ground right round the valley: 26 high, 6 thick, a battered base, buttresses
    with pinnacles, carved bands, a blind arcade on the inside, a paved wall-walk and crenellations; towers every
    ~45 blocks. `gates` are the (x, z) centres where a gatehouse replaces the wall."""
    sides = [([(x, RZ0) for x in range(RX0, RX1 + 1)], (0, -1)), ([(x, RZ1) for x in range(RX0, RX1 + 1)], (0, 1)),
             ([(RX0, z) for z in range(RZ0, RZ1 + 1)], (-1, 0)), ([(RX1, z) for z in range(RZ0, RZ1 + 1)], (1, 0))]
    for cells, (nx, nz) in sides:
        for i, (x, z) in enumerate(cells):
            if any(abs(x - gx) + abs(z - gz) <= GATE_HALF for (gx, gz) in gates):
                continue
            top = min(site.sg(x, z) + WALL_H, 292)
            for t in range(WALL_T):                       # t = 0 is the outer face, inward from there
                xx, zz = x - nx * t, z - nz * t
                for y in range(site.g(xx, zz) - 2, top + 1):
                    w.set(xx, y, zz, WALL)
                site.clear(xx, zz, top + 1)
                w.set(xx, top, zz, TRIM if (xx + zz) % 2 else BAND)      # the wall-walk
            for y in range(site.g(x, z), top):                           # outer face carving
                if (top - y) % 7 == 0:
                    w.set(x, y, z, BAND)
                if (top - y) == 13 and i % 6 == 3:
                    w.set(x, y, z, ACCENT)
                    w.set(x, y + 1, z, ACCENT)
            for k, hgt in ((1, 7), (2, 3)):                              # battered base
                for y in range(site.g(x + nx * k, z + nz * k) - 1, site.sg(x, z) + hgt):
                    w.set(x + nx * k, y, z + nz * k, BASE)
            w.set(x + nx, top - 1, z + nz, BAND)                          # corbels under the parapet
            w.set(x + nx, top, z + nz, TRIM)
            w.set(x + nx, top + 1, z + nz, TRIM2 if i % 2 == 0 else AIR)  # crenellations
            if i % 2 == 0:
                w.set(x + nx, top + 2, z + nz, TRIM2)
            xi, zi = x - nx * (WALL_T - 1), z - nz * (WALL_T - 1)
            w.set(xi, top + 1, zi, 'sandstone_wall')
            if i % 12 == 6:                                              # buttress with a pinnacle
                for k in (1, 2):
                    for y in range(site.g(x + nx * k, z + nz * k) - 1, top - 3 - 2 * k):
                        w.set(x + nx * k, y, z + nz * k, TRIM2 if k == 2 else BASE)
                pinnacle(w, x + nx, top - 4, z + nz, 3)
            if i % 6 in (1, 2, 3):                                       # blind arcade on the inner face
                base = site.sg(x, z) + 1
                for y in range(base, base + 9 - (1 if i % 6 != 2 else 0)):
                    w.set(xi, y, zi, AIR)
                w.set(xi - nx, base, zi - nz, TRIM)
            if i % 24 == 12:
                banner(w, x + nx * 3, top - 3, z + nz * 3, 10)
            if i % 24 == 0 and 4 < i < len(cells) - 4:            # a corbelled bartizan hanging off the wall
                bx, bz = x + nx * 2, z + nz * 2
                for k, rr in enumerate((0.5, 1.0, 1.5, 2.0)):
                    for xx in range(bx - 2, bx + 3):
                        for zz in range(bz - 2, bz + 3):
                            if math.hypot(xx - bx, zz - bz) <= rr:
                                w.set(xx, top - 5 + k, zz, BAND if k % 2 else ACCENT)
                turret(w, bx, bz, top - 1, top + 5, 2)
        for i in range(16, len(cells) - 10, 30):                         # wall towers
            x, z = cells[i]
            if any(abs(x - gx) + abs(z - gz) <= GATE_HALF + 8 for (gx, gz) in gates):
                continue
            round_tower(w, site, x - nx * 2, z - nz * 2, 5, site.sg(x, z) - min(site.g(x + a, z + b) for a in (-5, 0, 5) for b in (-5, 0, 5)) + WALL_H + 10, roof_dome=(i // 30) % 2 == 0)
    tops = {}
    for (x, z) in ((RX0, RZ0), (RX1, RZ0), (RX0, RZ1), (RX1, RZ1)):     # big corner towers
        tops[(x, z)] = round_tower(w, site, x, z, 7, site.sg(x, z) - site.g(x, z) + WALL_H + 16, roof_dome=True)
    return tops


def gate(w, site, cx, cz, normal):
    """A colossal gatehouse in the wall: a 15-wide, 26-high round arch with a carved frame and gold keystone, a
    golden sun above it, rows of windows, a crown with a spire, two guardian obelisks, banners, and two great domed
    towers either side."""
    nx, nz = normal
    ax, az = abs(nz), abs(nx)

    def at(u, v):
        return cx + u * ax + v * nx, cz + u * az + v * nz

    G = min(int(round(np.mean([site.sg(*at(u, v)) for u in range(-20, 21, 5) for v in range(-6, 7, 3)]))), 246)  # cut into the peak, under the limit
    top = G + 44
    for u in range(-21, 22):                                             # body
        for v in range(-7, 8):
            x, z = at(u, v)
            foundation(w, site, x, z, G)
            if abs(u) <= 20 and abs(v) <= 6:
                shell = abs(u) == 20 or abs(v) == 6
                for y in range(G + 1, top + 1):
                    w.set(x, y, z, WALL if shell or y in (G + 12, G + 24, G + 36, top) else AIR)
            site.clear(x, z, G + 1)
    for u in range(-21, 22):                                             # carving on both faces
        for v in (7, -7):
            x, z = at(u, v)
            for y in range(G + 1, top + 1):
                if u % 4 == 0:
                    w.set(x, y, z, TRIM2)
                elif y in (G + 12, G + 24, G + 36):
                    w.set(x, y, z, BAND)
            xo, zo = at(u, 6 if v > 0 else -6)
            if abs(u) > 9 and u % 4 in (1, 2, 3) and u % 4 != 2:
                for row in (G + 3, G + 14, G + 26):
                    for y in range(row, row + 7):
                        w.set(xo, y, zo, GLASS)
                    w.set(xo, row - 1, zo, TRIM)
                    w.set(xo, row + 7, zo, ACCENT)
            w.set(x, top, z, TRIM)
            w.set(x, top + 1, z, TRIM2 if u % 2 == 0 else AIR)
            if u % 2 == 0:
                w.set(x, top + 2, z, TRIM2)
    # the arch: straight jambs to G+18, then a half circle; cut right through, with a carved frame
    for u in range(-10, 11):
        for y in range(G + 1, G + 28):
            r_in = 7.5
            inside = abs(u) <= 7 and (y <= G + 18 or math.hypot(u, y - (G + 18)) <= r_in)
            ring = not inside and (abs(u) <= 9 and (y <= G + 18 and abs(u) >= 8 or y > G + 18 and math.hypot(u, y - (G + 18)) <= r_in + 2))
            for v in range(-7, 8):
                x, z = at(u, v)
                if inside:
                    w.set(x, y, z, AIR)
                elif ring and abs(v) == 7:
                    w.set(x, y, z, GOLD if (u == 0 and y >= G + 26) else (ACCENT if (u + y) % 3 == 0 else TRIM))
    for v in range(-6, 7, 3):                                            # lanterns hanging in the passage
        x, z = at(0, v)
        w.set(x, G + 25, z, 'iron_chain')
        w.set(x, G + 24, z, 'lantern')
    for u in range(-7, 8):                                               # paved road through
        for v in range(-12, 13):
            x, z = at(u, v)
            foundation(w, site, x, z, G)
            w.set(x, G, z, TRIM if abs(u) in (6, 7) else ('smooth_sandstone' if (u + v) % 2 else BAND))
    # the golden sun above the arch
    sx, sz = at(0, 8)
    for du in range(-6, 7):
        for dy in range(-6, 7):
            d = math.hypot(du, dy)
            x, z = at(du, 8)
            if d <= 2.5:
                w.set(x, G + 33 + dy, z, GOLD)
            elif d <= 6.3 and (du == 0 or dy == 0 or abs(du) == abs(dy)):
                w.set(x, G + 33 + dy, z, GOLD if d < 5 else GLASS2)
    # crown: a stepped pediment and a central spire
    for k in range(10):
        for u in range(-12 + k, 13 - k):
            x, z = at(u, 7)
            w.set(x, top + 1 + k, z, ACCENT if abs(u) == 12 - k else WALL)
            for v in range(-6, 7):
                if abs(u) == 12 - k:
                    xx, zz = at(u, v)
                    w.set(xx, top + 1 + k, zz, ROOF)
    sx, sz = at(0, 0)
    spire = turret(w, sx, sz, top + 8, top + 14, 3, roof=ROOF2)
    # guardian obelisks and banners
    for u in (-11, 11):
        for du in (0, 1 if u > 0 else -1):
            for dv in (8, 9):
                x, z = at(u + du, dv)
                foundation(w, site, x, z, G)
                for y in range(G + 1, G + 23):
                    w.set(x, y, z, TRIM2 if y < G + 20 else TRIM)
        x, z = at(u + (1 if u > 0 else 0), 8)
        w.set(x, G + 23, z, GOLD)
        w.set(x, G + 24, z, GOLD)
        w.set(x, G + 25, z, 'lantern')
    for u in (-15, -14, 14, 15):
        x, z = at(u, 8)
        banner(w, x, top - 4, z, 16)
    # the two great towers
    tower_tops = []
    for u in (-27, 27):
        x, z = at(u, 0)
        tower_tops.append(round_tower(w, site, x, z, 7, G - min(site.g(*at(u + a, b)) for a in (-7, 0, 7) for b in (-7, 0, 7)) + 54, roof_dome=True))
    return G, top


# ---------------------------------------------------------------- the centrepiece
def centrepiece(w, site):
    """A round lake with an island rising in three arcaded tiers, waterfalls pouring from them, four bridges and grand
    stairs on the axes, four minarets, four domed chapels, and on top a colonnaded drum carrying a great copper dome."""
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    tiers = [(64, WL + 9), (50, WL + 18), (36, WL + 27)]
    R_LAKE, R_RIM = 67.5, 70.5

    def tier_top(d):
        t = None
        for r, top in tiers:
            if d <= r:
                t = top
        return t

    for x in range(CX - 72, CX + 73):
        for z in range(CZ - 72, CZ + 73):
            d = math.hypot(x - CX, z - CZ)
            if d > R_RIM:
                continue
            if d > R_LAKE:                                              # promenade round the lake
                foundation(w, site, x, z, WL + 2)
                w.set(x, WL + 2, z, TRIM if int(math.degrees(math.atan2(z - CZ, x - CX))) % 4 < 2 else BAND)
                if d > R_RIM - 1:
                    w.set(x, WL + 3, z, 'sandstone_wall')
                elif d <= R_LAKE + 1:
                    w.set(x, WL + 3, z, 'sandstone_wall')
                    w.set(x, WL + 2, z, TRIM)
            elif d > tiers[0][0]:                                        # the lake
                foundation(w, site, x, z, WL - 4)
                w.set(x, WL - 4, z, 'smooth_sandstone')
                for y in range(WL - 3, WL + 1):
                    w.set(x, y, z, 'water')
                site.clear(x, z, WL - 3)
            else:                                                        # the island
                top = tier_top(d)
                foundation(w, site, x, z, top)
                w.set(x, top, z, TRIM if (x + z) % 2 else BAND)
    # tier faces: arcades of lit arches between cream pilasters, a cornice and a balustrade
    for r, top in tiers:
        lower = WL if r == tiers[0][0] else tiers[[t[0] for t in tiers].index(r) - 1][1]
        n = int(2 * math.pi * r)
        for k in range(n):
            ang = 2 * math.pi * k / n
            x, z = CX + int(round(r * math.cos(ang))), CZ + int(round(r * math.sin(ang)))
            for y in range(lower + 1, top):
                if k % 4 == 0:
                    w.set(x, y, z, TRIM2)
                elif top - 6 <= y <= top - 2 and not (k % 4 == 2 and y == top - 2):
                    w.set(x, y, z, GLASS if y < top - 2 else ACCENT)
                elif y == top - 1:
                    w.set(x, y, z, BAND)
            w.set(x, top + 1, z, TRIM2 if k % 4 == 0 else 'sandstone_wall')
    # waterfalls: eight, pouring from each tier edge, either side of the diagonals
    fall_chan, fall_exit = set(), set()
    for base_ang in (45, 135, 225, 315):
        for off in (-20, 20):                    # clear of the chapels' booth stairways on the diagonals
            ang = math.radians(base_ang + off)
            for r, top in tiers[:2]:
                lower = WL if r == tiers[0][0] else tiers[0][1]
                # a source channel on the tier top runs out over the edge; the falling water (written as falling,
                # not as sources, so it doesn't spread) lands in a sunken pool of sources, where it stops
                for s in (-1, 0, 1):
                    x = CX + int(round((r + 1) * math.cos(ang) - s * math.sin(ang)))
                    z = CZ + int(round((r + 1) * math.sin(ang) + s * math.cos(ang)))
                    for y in range(lower + 1, top + 1):
                        w.set(x, y, z, 'water[level=8]')
                    for dr in (1, 2):
                        px_ = CX + int(round((r + dr) * math.cos(ang) - s * math.sin(ang)))
                        pz_ = CZ + int(round((r + dr) * math.sin(ang) + s * math.cos(ang)))
                        w.set(px_, lower, pz_, 'water')
                    for dr in range(0, 5):                              # the channel feeding it
                        xx = CX + int(round((r - dr) * math.cos(ang) - s * math.sin(ang)))
                        zz = CZ + int(round((r - dr) * math.sin(ang) + s * math.cos(ang)))
                        w.set(xx, top, zz, 'water')
                        w.set(xx, top + 1, zz, AIR)
                        fall_chan.add((xx, top, zz))
                    fall_exit.add((x, top, z))
    # seal each channel: only its waterfall end is open; every other side and the floor are solid
    for (x, y, z) in fall_chan:
        if w.get(x, y - 1, z) is None or 'water' in w.get(x, y - 1, z):
            w.set(x, y - 1, z, TRIM)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (x + dx, y, z + dz)
            if c not in fall_chan and c not in fall_exit:
                w.set(*c, TRIM)
    # four bridges and grand stairs on the axes
    for (dx, dz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        ax, az = abs(dz), abs(dx)
        for t in range(int(tiers[0][0]), int(R_RIM) + 1):
            for u in range(-5, 6):
                x, z = CX + dx * t + ax * u, CZ + dz * t + az * u
                foundation(w, site, x, z, WL + 1) if t > R_LAKE else None
                w.set(x, WL + 2, z, TRIM if abs(u) == 5 else (BAND if u == 0 else 'smooth_sandstone'))
                if abs(u) == 5:
                    w.set(x, WL + 3, z, TRIM2 if t % 4 == 0 else 'sandstone_wall')
                    if t % 8 == 0:
                        w.set(x, WL + 4, z, TRIM2)
                        w.set(x, WL + 5, z, 'lantern')
                if t % 4 == 0 and t <= R_LAKE:
                    for y in range(WL - 3, WL + 2):
                        w.set(x, y, z, ACCENT if y == WL + 1 else BASE)
                elif t <= R_LAKE:
                    w.set(x, WL + 1, z, AIR)
        # stairs: each one is cut into its tier and climbs one block per block
        level = WL + 2
        t = int(tiers[0][0])
        for r, top in tiers:
            while level < top:
                for u in range(-4, 5):
                    x, z = CX + dx * t + ax * u, CZ + dz * t + az * u
                    level_y = level + 1
                    for y in range(level_y, top + 2):
                        w.set(x, y, z, AIR)
                    w.set(x, level_y, z, TRIM if abs(u) == 4 else 'smooth_sandstone')
                    w.set(x, level_y - 1, z, BASE)
                for u in (-5, 5):
                    x, z = CX + dx * t + ax * u, CZ + dz * t + az * u
                    w.set(x, level + 2, z, 'sandstone_wall')
                level += 1
                t -= 1
            t -= 1
        for u in (-6, 6):                                               # statues at the bridge heads
            x, z = CX + dx * int(R_RIM) + ax * u, CZ + dz * int(R_RIM) + az * u
            for y in range(WL + 3, WL + 13):
                w.set(x, y, z, TRIM2)
            w.set(x, WL + 13, z, GOLD)
            w.set(x, WL + 14, z, GOLD)
            w.set(x, WL + 15, z, 'lantern')
    # four minarets on the first tier, on the diagonals
    mtops = []
    for a in (45, 135, 225, 315):
        x = CX + int(round(57 * math.cos(math.radians(a))))
        z = CZ + int(round(57 * math.sin(math.radians(a))))
        y0, y1 = tiers[0][1] + 1, WL + 116
        for y in range(y0, y1 + 1):
            for xx in range(x - 3, x + 4):
                for zz in range(z - 3, z + 4):
                    d = math.hypot(xx - x, zz - z)
                    if d <= 3.5:
                        w.set(xx, y, zz, WALL if d > 2.4 else AIR)
            if (y - y0) % 9 == 4:
                for (ddx, ddz) in ((3, 0), (-3, 0), (0, 3), (0, -3)):
                    w.set(x + ddx, y, z + ddz, GLASS)
                    w.set(x + ddx, y + 1, z + ddz, GLASS)
        for yb in range(y0 + 8, y1 - 4, 11):
            tile_band(w, x, z, 3, yb, 2)
        for by in (WL + 32, WL + 54, WL + 76, WL + 96, WL + 112):
            muqarnas(w, x, z, 3.6, by, 3)                                    # balconies
            for xx in range(x - 5, x + 6):
                for zz in range(z - 5, z + 6):
                    d = math.hypot(xx - x, zz - z)
                    if 3.4 < d <= 5.4:
                        w.set(xx, by, zz, TRIM)
                        if d > 4.5:
                            w.set(xx, by + 1, zz, 'sandstone_wall')
                    if 3.4 < d <= 4.4:
                        w.set(xx, by - 1, zz, BAND)
        drum(w, x, z, y1 + 1, y1 + 4, 3)
        mtops.append(dome(w, x, y1 + 5, z, 3))
    # four domed chapels on the second tier
    for a in (45, 135, 225, 315):
        x = CX + int(round(43 * math.cos(math.radians(a))))
        z = CZ + int(round(43 * math.sin(math.radians(a))))
        drum(w, x, z, tiers[1][1] + 1, tiers[1][1] + 9, 4)
        dome(w, x, tiers[1][1] + 10, z, 4)
    # the palace on top: a colonnade ring, a tall drum with doors on the axes, and the great dome
    P = tiers[2][1]
    n = int(2 * math.pi * 30.5)
    for k in range(n):
        ang = 2 * math.pi * k / n
        x, z = CX + int(round(30.5 * math.cos(ang))), CZ + int(round(30.5 * math.sin(ang)))
        if k % 3 == 0:
            for y in range(P + 1, P + 15):
                w.set(x, y, z, TRIM2)
        w.set(x, P + 15, z, TRIM)
        w.set(x, P + 16, z, 'sandstone_wall' if k % 3 else GOLD)
    for x in range(CX - 31, CX + 32):
        for z in range(CZ - 31, CZ + 32):
            if 24.5 < math.hypot(x - CX, z - CZ) <= 30.5:
                w.set(x, P + 15, z, ROOF2)
    drum(w, CX, CZ, P + 1, P + 58, 24)
    for y in range(P + 9, P + 58, 7):
        for x in range(CX - 25, CX + 26):
            for z in range(CZ - 25, CZ + 26):
                if 23.4 < math.hypot(x - CX, z - CZ) <= 24.5:
                    w.set(x, y, z, BAND)
    for yb in (P + 17, P + 31, P + 45, P + 55):                        # tile friezes round the drum
        tile_band(w, CX, CZ, 24, yb, 3)
    for k in range(24):                                               # projecting ribs up the drum
        a = 2 * math.pi * (k + 0.5) / 24
        x, z = CX + int(round(25 * math.cos(a))), CZ + int(round(25 * math.sin(a)))
        for y in range(P + 16, P + 58):
            w.set(x, y, z, TRIM2 if (y - P) % 7 else GOLD)
        pinnacle(w, x, P + 61, z, 3)
    for (dx, dz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):                 # doors
        ax, az = abs(dz), abs(dx)
        for u in range(-4, 5):
            for y in range(P + 1, P + 14):
                if y < P + 9 or math.hypot(u, y - (P + 8)) <= 4.4:
                    for t in (23, 24, 25):
                        w.set(CX + dx * t + ax * u, y, CZ + dz * t + az * u, AIR)
                elif math.hypot(u, y - (P + 8)) <= 5.6:
                    w.set(CX + dx * 25 + ax * u, y, CZ + dz * 25 + az * u, GOLD if u == 0 else TRIM)
    for x in range(CX - 27, CX + 28):                               # a gold-railed gallery round the top of the drum
        for z in range(CZ - 27, CZ + 28):
            d = math.hypot(x - CX, z - CZ)
            if 24.4 < d <= 26.5:
                w.set(x, P + 59, z, TRIM)
                if d > 25.5:
                    w.set(x, P + 60, z, GOLD if int(math.degrees(math.atan2(z - CZ, x - CX))) % 15 < 3 else 'sandstone_wall')
    top = dome(w, CX, P + 59, CZ, 34, squash=1.86)      # wide and low: 69 across, same height as before
    for k in range(4):
        w.set(CX, top + 1 + k, CZ, GOLD)
    w.set(CX, top + 5, CZ, 'end_rod')
    w.set(CX, top + 6, CZ, 'end_rod')
    return {'dome': (CX, top + 6, CZ), 'minaret': (CX + 40, max(mtops), CZ - 40), 'lake': (CX - 66, WL, CZ - 8),
            'falls': (CX - int(65 * math.cos(math.radians(25))), tiers[0][1], CZ - int(65 * math.sin(math.radians(25))))}


def avenues(w, site, gates):
    """Paved avenues from each gate to the lake, following the ground, lined with lanterns, acacias and obelisks."""
    for (gx, gz, (nx, nz)) in gates:
        ax, az = abs(nz), abs(nx)
        t0 = 13
        for t in range(t0, 200):
            x, z = gx - nx * t, gz - nz * t
            if math.hypot(x - CX, z - CZ) <= 70.5:
                break
            y = site.sg(x, z)
            for u in range(-6, 7):
                xx, zz = x + ax * u, z + az * u
                foundation(w, site, xx, zz, y)
                w.set(xx, y, zz, TRIM if abs(u) == 6 else (BAND if abs(u) == 3 or u == 0 else 'smooth_sandstone'))
            if t % 6 == 0:
                for u in (-7, 7):
                    xx, zz = x + ax * u, z + az * u
                    foundation(w, site, xx, zz, y)
                    for k in range(1, 4):
                        w.set(xx, y + k, zz, TRIM2)
                    w.set(xx, y + 4, zz, 'lantern')
            if math.hypot(x - CX, z - CZ) > 80 and t > 16:               # a colonnade along each side
                for u in (-9, 9):
                    xx, zz = x + ax * u, z + az * u
                    foundation(w, site, xx, zz, y)
                    if t % 3 == 0:
                        for k in range(1, 9):
                            w.set(xx, y + k, zz, TRIM2 if k not in (1, 8) else TRIM)
                    w.set(xx, y + 9, zz, BAND)
                    w.set(xx, y + 10, zz, TRIM)
                    w.set(xx, y + 11, zz, 'sandstone_wall' if t % 2 else GOLD)
                    for uu in (u - 1 if u > 0 else u + 1, u + 1 if u > 0 else u - 1):
                        xx2, zz2 = x + ax * uu, z + az * uu
                        w.set(xx2, y + 9, zz2, ROOF)


# ---------------------------------------------------------------- the city, the statues, the extra ornament
def _h(x, y, z, salt=0):
    """A cheap, stable hash of a block position into [0, 1)."""
    v = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (salt * 2654435761)
    return ((v * 2246822519) & 0xffffffff) / 2 ** 32


def house(w, x0, z0, x1, z1, lv, seed):
    """A mesa town house: 2-4 storeys of red sandstone or terracotta, framed windows, a door with a striped
    awning and a lantern, a balcony, and one of four roofs (garden terrace, hipped, little dome, lookout)."""
    st = 2 + seed % 4
    sh = 4
    mats = [WALL, 'white_terracotta', 'orange_terracotta', 'terracotta', 'smooth_sandstone', WALL]
    mat = mats[(seed // 3) % len(mats)]
    top = lv + st * sh
    w.walls(x0, lv + 1, z0, x1, top, z1, mat)
    for s in range(1, st):
        w.box(x0 + 1, lv + s * sh, z0 + 1, x1 - 1, lv + s * sh, z1 - 1, FLOORING)
        for (cells, (ox, oz)) in rect_cells(x0, z0, x1, z1):
            for (x, z) in cells:
                w.set(x + ox, lv + s * sh, z + oz, BAND if mat != WALL else TRIM)
    for (cells, (ox, oz)) in rect_cells(x0, z0, x1, z1):
        for i, (x, z) in enumerate(cells):
            if 0 < i < len(cells) - 1 and i % 2 == 1:
                for s in range(st):
                    y = lv + s * sh + 2
                    w.set(x, y, z, GLASS if (seed + i + s) % 5 else GLASS2)
                    w.set(x, y + 1, z, GLASS)
                    w.set(x + ox, y - 1, z + oz, TRIM)
                    w.set(x + ox, y + 2, z + oz, ACCENT if mat != WALL else TRIM2)
            if i in (0, len(cells) - 1):
                for y in range(lv + 1, top + 1):
                    w.set(x + ox, y, z + oz, TRIM2 if mat == WALL else BAND)
            w.set(x + ox, top + 1, z + oz, TRIM)
    # the door, its awning and lantern, on a side picked by the seed
    cells, (ox, oz) = rect_cells(x0, z0, x1, z1)[seed % 4]
    mx, mz = cells[len(cells) // 2]
    w.set(mx, lv + 1, mz, AIR)
    w.set(mx, lv + 2, mz, AIR)
    w.set(mx + ox, lv + 4, mz + oz, 'lantern')
    stripe = ('red_wool', 'white_wool') if seed % 2 else ('orange_wool', 'white_wool')
    for k in range(-2, 3):
        ax, az = abs(oz), abs(ox)
        for d in (1, 2):
            w.set(mx + ax * k + ox * d, lv + 3 + (1 if d == 1 else 0), mz + az * k + oz * d, stripe[(k + 4) % 2])
    if st >= 3:                                          # a balcony on the second floor
        bc, (bx, bz) = rect_cells(x0, z0, x1, z1)[(seed + 1) % 4]
        for (x, z) in bc[1:-1]:
            w.set(x + bx, lv + sh + 1, z + bz, TRIM)
            w.set(x + 2 * bx, lv + sh + 2, z + 2 * bz, 'sandstone_wall')
            w.set(x + bx, lv + sh + 1, z + bz, TRIM)
            w.set(x + 2 * bx, lv + sh + 1, z + 2 * bz, TRIM)
    roof = (seed // 7) % 4
    if roof == 0:                                        # roof garden with a pergola
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1):
                    w.set(x, top + 2, z, 'sandstone_wall' if (x + z) % 3 else TRIM2)
                elif (x + z) % 4 == 0:
                    w.set(x, top + 2, z, 'azalea_leaves' if (x * z) % 3 else 'flowering_azalea_leaves')
        for x in (x0 + 1, x1 - 1):
            for y in range(top + 2, top + 5):
                w.set(x, y, z0 + 1, 'stripped_acacia_log')
        for x in range(x0 + 1, x1):
            w.set(x, top + 5, z0 + 1, 'stripped_acacia_log')
    elif roof == 1:
        mansard(w, x0, z0, x1, z1, top + 2, steep=1)
    elif roof == 2:
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        r = max(2, min(x1 - x0, z1 - z0) // 2 - 1)
        drum(w, cx, cz, top + 2, top + 3, r)
        dome(w, cx, top + 4, cz, r, lantern=False)
    else:
        turret(w, x1 - 1, z1 - 1, top + 1, top + 7, 1, roof=ROOF2)
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                w.set(x, top + 2, z, TRIM2 if x % 2 else AIR)
    for (sx, sz) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):  # corner finials
        if (seed + sx + sz) % 3:
            pinnacle(w, sx, top + 2, sz, 1 + (seed + sx) % 3)
    if seed % 5 == 2:                                    # a chimney
        for y in range(top + 1, top + 5):
            w.set(x0 + 1, y, z1 - 1, 'bricks')
        w.set(x0 + 1, top + 5, z1 - 1, 'campfire')


def statue(w, site, bx, bz, nx, nz):
    """A colossal robed guardian (about 45 blocks tall) on a carved pedestal, facing out along (nx, nz), holding a
    gold-crowned staff with a glowing orb; red cape, gold belt, gold crown."""
    ax, az = abs(nz), abs(nx)

    def at(u, v):
        return bx + u * ax + v * nx, bz + u * az + v * nz

    base = min(max(site.g(*at(u, v)) for u in (-4, 0, 4) for v in (-4, 0, 4)), 268)
    for u in range(-5, 6):                               # pedestal
        for v in range(-5, 6):
            x, z = at(u, v)
            foundation(w, site, x, z, base)
            for y in range(base + 1, base + 8):
                edge = abs(u) == 5 or abs(v) == 5
                if edge:
                    w.set(x, y, z, TRIM2 if (abs(u) == 5 and abs(v) == 5) or y in (base + 1, base + 7) else (ACCENT if y == base + 4 else WALL))
                else:
                    w.set(x, y, z, WALL)
            w.set(x, base + 8, z, TRIM)
    for v in range(-6, 7):                               # steps up the front
        for u in range(-3, 4):
            x, z = at(u, 6)
            foundation(w, site, x, z, base + 1)
    y0 = base + 9
    for y in range(y0, y0 + 18):                         # robe, with folds
        r = 4.2 - (y - y0) * 0.11
        for u in range(-5, 6):
            for v in range(-5, 6):
                d = math.hypot(u, v * 1.15)
                if d <= r:
                    x, z = at(u, v)
                    ang = int(math.degrees(math.atan2(v, u)) % 360)
                    w.set(x, y, z, GOLD if y == y0 else ('smooth_sandstone' if ang % 40 < 14 else 'white_terracotta'))
    belt = y0 + 11
    for u in range(-4, 5):
        for v in range(-4, 5):
            if 1.8 < math.hypot(u, v * 1.15) <= 3.2:
                x, z = at(u, v)
                w.set(x, belt, z, GOLD)
    for y in range(y0 + 18, y0 + 24):                    # chest and shoulders
        for u in range(-5, 6):
            for v in range(-3, 4):
                wide = 3.2 + (1.4 if y >= y0 + 21 else 0)
                if (u / wide) ** 2 + (v / 2.2) ** 2 <= 1:
                    x, z = at(u, v)
                    w.set(x, y, z, 'white_terracotta' if abs(u) < 3 else 'smooth_sandstone')
    for y in range(y0 + 4, y0 + 23):                     # cape behind
        for u in range(-3 - (y0 + 23 - y) // 6, 4 + (y0 + 23 - y) // 6):
            x, z = at(u, -3 if y > y0 + 12 else -4)
            w.set(x, y, z, 'red_wool')
    for y in range(y0 + 12, y0 + 22):                    # right arm hanging
        x, z = at(5, 0)
        w.set(x, y, z, 'smooth_sandstone')
        x, z = at(5, 1)
        w.set(x, y, z, 'white_terracotta')
    for k in range(3):                                   # left arm reaching to the staff
        x, z = at(-5 - (k > 1), 1 + k)
        w.set(x, y0 + 19 - k, z, 'smooth_sandstone')
        w.set(x, y0 + 20 - k, z, 'smooth_sandstone')
    for y in range(base + 9, y0 + 34):                   # the staff
        x, z = at(-6, 3)
        w.set(x, y, z, 'stripped_acacia_log')
    x, z = at(-6, 3)
    for (du, dv, dy) in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (0, 0, 2)):
        xx, zz = at(-6 + du, 3 + dv)
        w.set(xx, y0 + 34 + dy, zz, GOLD if dy != 1 or (du, dv) == (0, 0) else GOLD)
    xx, zz = at(-6, 3)
    w.set(xx, y0 + 35, zz, 'glowstone')
    w.set(xx, y0 + 37, zz, 'end_rod')
    hc = y0 + 27                                         # the head
    for u in range(-3, 4):
        for v in range(-3, 4):
            for dy in range(-3, 4):
                if math.sqrt(u * u + v * v + (dy * 0.9) ** 2) <= 2.6:
                    x, z = at(u, v)
                    w.set(x, hc + dy, z, 'smooth_sandstone' if v < 2 else 'cut_sandstone')
    x, z = at(0, 3)
    w.set(x, hc, z, 'chiseled_sandstone')
    for y in range(y0 + 24, y0 + 25):                    # neck
        for u in (-1, 0, 1):
            x, z = at(u, 0)
            w.set(x, y, z, 'smooth_sandstone')
    for u in range(-3, 4):                               # the crown
        for v in range(-3, 4):
            d = math.hypot(u, v)
            if 1.6 < d <= 2.9:
                x, z = at(u, v)
                w.set(x, hc + 3, z, GOLD)
                if (u + v) % 2 == 0:
                    w.set(x, hc + 4, z, GOLD)
    x, z = at(0, 0)
    w.set(x, hc + 4, z, 'glowstone')
    return y0 + 37


def gate_statues(w, site, gx, gz, normal):
    """Two colossal guardians outside each gate, facing whoever comes up the road."""
    nx, nz = normal
    ax, az = abs(nz), abs(nx)
    for u in (-17, 17):
        statue(w, site, gx + u * ax + 18 * nx, gz + u * az + 18 * nz, nx, nz)


def centre_extras(w, site):
    """Flying buttresses from the minarets to the drum, eight domed kiosks on the lowest tier, hanging gardens
    spilling over the tiers, lily pads, and a ring of obelisks round the promenade."""
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    tiers = [(64, WL + 9), (50, WL + 18), (36, WL + 27)]
    P = tiers[2][1]
    for a in (45, 135, 225, 315):                        # flying buttresses
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for level, (r0, r1, y0, y1) in enumerate(((53.6, 25.4, WL + 46, P + 30), (53.6, 25.4, WL + 68, P + 46), (53.6, 25.4, WL + 90, P + 57))):
            steps = 60
            for i in range(steps + 1):
                t = i / steps
                r = r0 + (r1 - r0) * t
                y = int(round(y0 + (y1 - y0) * t + 5 * math.sin(math.pi * t)))
                for s in (-1, 0, 1):
                    x = CX + int(round(r * ca - s * sa))
                    z = CZ + int(round(r * sa + s * ca))
                    w.set(x, y, z, TRIM2 if s == 0 else WALL)
                    w.set(x, y - 1, z, BAND)
                if i % 12 == 6:
                    x, z = CX + int(round(r * ca)), CZ + int(round(r * sa))
                    pinnacle(w, x, y + 1, z, 2)
    for a in [22.5 + 45 * k for k in range(8)]:          # kiosks on the first tier
        x = CX + int(round(57 * math.cos(math.radians(a))))
        z = CZ + int(round(57 * math.sin(math.radians(a))))
        y = tiers[0][1]
        for (dx, dz) in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            for k in range(1, 6):
                w.set(x + dx, y + k, z + dz, TRIM2)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                w.set(x + dx, y + 6, z + dz, TRIM if abs(dx) == 3 or abs(dz) == 3 else BAND)
        drum(w, x, z, y + 7, y + 8, 2)
        dome(w, x, y + 9, z, 2, lantern=False)
        w.set(x, y, z, 'water')                          # a sunken basin, so the water stays put
        w.set(x, y + 4, z, 'lantern')
    for r, top in tiers:                                 # hanging gardens over the tier edges
        n = int(2 * math.pi * (r + 1))
        for k in range(n):
            ang = 2 * math.pi * k / n
            x, z = CX + int(round((r + 1) * math.cos(ang))), CZ + int(round((r + 1) * math.sin(ang)))
            if w.get(x, top, z) is not None or _h(x, top, z) < 0.35 or abs(x - CX) <= 7 or abs(z - CZ) <= 7:
                continue                                  # (never over the grand stairs on the axes)
            length = 2 + int(_h(x, 0, z, 1) * 5)
            for dy in range(length):
                if w.get(x, top - dy, z) is None:
                    w.set(x, top - dy, z, ('azalea_leaves', 'flowering_azalea_leaves', 'vine')[int(_h(x, dy, z, 2) * 3)])
    for x in range(CX - 68, CX + 69):                    # lily pads
        for z in range(CZ - 68, CZ + 69):
            if w.get(x, WL, z) == 'minecraft:water' and w.get(x, WL + 1, z) is None and _h(x, WL, z, 3) < 0.05:
                w.set(x, WL + 1, z, 'lily_pad')
    for k in range(48):                                  # obelisks round the promenade
        a = 2 * math.pi * k / 48
        if min(abs(math.degrees(a) % 90 - d) for d in (0, 90)) < 9:
            continue
        x, z = CX + int(round(69 * math.cos(a))), CZ + int(round(69 * math.sin(a)))
        for y in range(WL + 3, WL + 9):
            w.set(x, y, z, TRIM2)
        w.set(x, WL + 9, z, GOLD)
        w.set(x, WL + 10, z, 'lantern')
    return {}


# ---------------------------------------------------------------- interiors: the keep's five floors and the chapel farms
CARD = {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}


def _card(dx, dz):
    if abs(dx) >= abs(dz):
        return 'east' if dx > 0 else 'west'
    return 'south' if dz > 0 else 'north'


def keep_floors(w, site):
    """The great drum becomes a five-storey keep joined by a spiral stair along its wall:
    storage vault, smelting hall, enchanting library, brewery with a nether wart garden, and the royal bedchamber."""
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    P = WL + 27
    floors = [P + 14, P + 26, P + 38, P + 48]
    cells = [(dx, dz) for dx in range(-24, 25) for dz in range(-24, 25) if math.hypot(dx, dz) <= 23.4]
    for fy in floors:
        for dx, dz in cells:
            d = math.hypot(dx, dz)
            w.set(CX + dx, fy, CZ + dz, 'polished_granite' if int(d) % 4 == 0 else 'dark_oak_planks')
    # hanging lanterns under every ceiling
    for top in floors + [P + 58]:
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            x, z = CX + int(round(10 * math.cos(a))), CZ + int(round(10 * math.sin(a)))
            w.set(x, top - 1, z, 'iron_chain')
            w.set(x, top - 2, z, 'lantern[hanging=true]')

    def ring(r0, r1, y0, y1, name, gap=12, face_in=True):
        for dx, dz in cells:
            d = math.hypot(dx, dz)
            if not (r0 < d <= r1):
                continue
            ang = math.degrees(math.atan2(dz, dx)) % 90
            if min(ang, 90 - ang) < gap:
                continue                                  # walkways on the four axes
            f = _card(-dx, -dz) if face_in else _card(dx, dz)
            for y in range(y0, y1 + 1):
                w.set(CX + dx, y, CZ + dz, name.format(f=f))

    # 0. storage vault (ground floor, the four doors open into it)
    y0 = P + 1
    ring(16.5, 17.5, y0, y0 + 2, 'chest[facing={f}]', gap=8)
    ring(13.5, 14.5, y0, y0 + 2, 'chest[facing={f}]', face_in=False, gap=8)
    ring(8.5, 9.5, y0, y0 + 1, 'barrel[facing=up]', gap=12)
    w.set(CX, y0, CZ, 'crafting_table')
    w.set(CX + 1, y0, CZ, 'ender_chest[facing=east]')
    w.set(CX - 1, y0, CZ, 'cartography_table')
    # 1. smelting hall: 32 auto-smelters on four straight rows (input chest > hopper > furnace > hopper > output chest,
    #    with a fuel chest and hopper feeding each furnace from behind)
    y0 = P + 15
    kinds = ('furnace', 'blast_furnace', 'smoker', 'furnace')
    for side, (nx, nz) in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))):
        inward = CARD[(-nx, -nz)]
        for t in range(-9, 10):
            if abs(t) <= 1:
                continue
            ax, az = (t, 13 * nz) if nx == 0 else (13 * nx, t)
            x, z = CX + ax, CZ + az
            w.set(x, y0, z, f'chest[facing={inward}]')
            w.set(x, y0 + 1, z, 'hopper[facing=down]')
            w.set(x, y0 + 2, z, f'{kinds[side]}[facing={inward}]')
            w.set(x, y0 + 3, z, 'hopper[facing=down]')
            w.set(x, y0 + 4, z, f'chest[facing={inward}]')
            w.set(x + nx, y0 + 2, z + nz, f'hopper[facing={inward}]')
            w.set(x + nx, y0 + 3, z + nz, f'chest[facing={inward}]')
    for (dx, dz, name) in ((0, 0, 'crafting_table'), (2, 0, 'anvil[facing=north]'), (-2, 0, 'smithing_table'),
                           (0, 2, 'grindstone[face=floor,facing=north]'), (0, -2, 'stonecutter[facing=north]')):
        w.set(CX + dx, y0, CZ + dz, name)
    # 2. enchanting library: a table ringed by 24 shelves (max level), bookcases round the wall, lecterns
    y0 = P + 27
    w.set(CX, y0, CZ, 'enchanting_table')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2 and not (dx == 0 or dz == 0):
                w.set(CX + dx, y0, CZ + dz, 'bookshelf')
                w.set(CX + dx, y0 + 1, CZ + dz, 'bookshelf')
    ring(16.5, 17.5, y0, y0 + 5, 'bookshelf', gap=8)
    ring(16.5, 17.5, y0 + 2, y0 + 2, 'chiseled_bookshelf[facing={f}]', gap=8)
    ring(12.5, 13.5, y0, y0 + 2, 'bookshelf', gap=14)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, z = CX + int(round(9 * math.cos(a))), CZ + int(round(9 * math.sin(a)))
        w.set(x, y0, z, f'lectern[facing={_card(CX - x, CZ - z)}]')
    w.set(CX + 4, y0, CZ + 4, 'anvil[facing=north]')
    # 3. brewery: eight brewing stations and a nether wart garden in soul sand planters
    y0 = P + 39
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = CX + int(round(11 * math.cos(a))), CZ + int(round(11 * math.sin(a)))
        w.set(x, y0, z, 'polished_diorite')
        w.set(x, y0 + 1, z, 'brewing_stand')
        tx, tz = CX + int(round(12 * math.cos(a + 0.12))), CZ + int(round(12 * math.sin(a + 0.12)))
        w.set(tx, y0, tz, 'water_cauldron[level=3]')
        cx2, cz2 = CX + int(round(12 * math.cos(a - 0.12))), CZ + int(round(12 * math.sin(a - 0.12)))
        w.set(cx2, y0, cz2, f'chest[facing={_card(CX - cx2, CZ - cz2)}]')
    ring(16.6, 17.5, y0, y0, 'polished_deepslate', gap=8)
    for dx, dz in cells:
        d = math.hypot(dx, dz)
        ang = math.degrees(math.atan2(dz, dx)) % 90
        if 16.6 < d <= 17.5 and min(ang, 90 - ang) >= 8:
            w.set(CX + dx, y0 + 1, CZ + dz, 'soul_sand')
            w.set(CX + dx, y0 + 2, CZ + dz, 'nether_wart[age=3]')
    w.set(CX, y0, CZ, 'ender_chest[facing=north]')
    # 4. royal bedchamber under the dome: a canopy bed, a real bed to set your spawn, wardrobes and carpet
    y0 = P + 49
    for dx, dz in cells:
        if math.hypot(dx, dz) <= 16.5:
            w.set(CX + dx, y0, CZ + dz, 'red_carpet')
    for dx in range(-3, 4):
        for dz in range(-4, 5):
            x, z = CX + dx, CZ + dz
            w.set(x, y0, z, 'dark_oak_planks')
            w.set(x, y0 + 1, z, 'white_wool' if dz <= -3 else 'red_wool')
            w.set(x, y0 + 2, z, 'white_carpet' if dz <= -3 and abs(dx) in (1, 2) else ('red_carpet' if dz > -2 else None))
            if abs(dx) == 3 or abs(dz) == 4:
                w.set(x, y0 + 7, z, 'red_wool')                  # canopy rim
                w.set(x, y0 + 6, z, 'red_carpet' if (dx + dz) % 2 else None)
            if abs(dx) == 3 and abs(dz) == 4:
                for y in range(y0 + 1, y0 + 7):
                    w.set(x, y, z, 'dark_oak_fence')
                w.set(x, y0 + 8, z, 'lantern')
    for dx in range(-2, 3):
        w.set(CX + dx, y0 + 1, CZ - 5, 'dark_oak_planks')        # headboard
        w.set(CX + dx, y0 + 2, CZ - 5, 'dark_oak_planks')
        w.set(CX + dx, y0 + 3, CZ - 5, 'dark_oak_trapdoor[facing=south,half=bottom,open=false]')
    w.set(CX + 8, y0, CZ - 1, 'red_bed[facing=north,part=head]')
    w.set(CX + 8, y0, CZ, 'red_bed[facing=north,part=foot]')
    for k in range(16):                                           # wardrobes along the wall
        a = math.radians(200 + 9 * k)
        x, z = CX + int(round(16 * math.cos(a))), CZ + int(round(16 * math.sin(a)))
        for y in (y0, y0 + 1):
            w.set(x, y, z, f'barrel[facing={_card(CX - x, CZ - z)}]')
    w.set(CX - 8, y0, CZ + 2, 'ender_chest[facing=east]')
    # the spiral stair along the wall, from the vault to the bedchamber (cuts its own stairwell through each floor)
    top = floors[-1]
    for y in range(P + 1, top + 1):
        a0 = math.radians(20 + 9 * (y - P - 1))
        for dx, dz in cells:
            d = math.hypot(dx, dz)
            if not 20.5 < d <= 23.4:
                continue
            a = math.atan2(dz, dx)
            da = (a - a0) % (2 * math.pi)
            if da < math.radians(9):
                x, z = CX + dx, CZ + dz
                f = _card(-math.sin(a), math.cos(a))
                w.set(x, y, z, f'polished_deepslate_stairs[facing={f},half=bottom]')
                for c in range(1, 5):
                    if y + c <= top + 2:
                        w.set(x, y + c, z, AIR)
    return {}


def chapel_farms(w, site):
    """The four domed chapels round the keep become working buildings: a spawner XP farm, a sugar cane farm,
    a sheep pen for wool, and an apiary."""
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    T2 = WL + 18
    out = {}
    for a, use in ((45, 'xp'), (135, 'cane'), (225, 'wool'), (315, 'bees')):
        cx = CX + int(round(43 * math.cos(math.radians(a))))
        cz = CZ + int(round(43 * math.sin(math.radians(a))))
        sx = 1 if cx > CX else -1
        sz = 1 if cz > CZ else -1
        inside = [(dx, dz) for dx in range(-4, 5) for dz in range(-4, 5) if math.hypot(dx, dz) <= 3.4]
        out['chapel_' + use] = (cx, T2 + 10, cz)
        if use != 'xp':                                    # a door facing the keep, and light so nothing spawns
            for y in range(T2 + 1, T2 + 4):
                w.keep_open(cx - 4 * sx, y, cz)
                w.keep_open(cx - 5 * sx, y, cz)
            w.set(cx, T2 + 8, cz, 'iron_chain')
            w.set(cx, T2 + 7, cz, 'lantern[hanging=true]')
        if use == 'xp':
            # dark spawner room: water from the back wall washes mobs into a trench along the front, which drains through
            # a sign-capped hole into a 15-block drop to a killing booth; a stair climbs from the booth to the terrace
            for y in range(T2 + 1, T2 + 10):
                for dx in range(-5, 6):
                    for dz in range(-5, 6):
                        if 3.4 < math.hypot(dx, dz) <= 4.5 and w.get(cx + dx, y, cz + dz) == 'minecraft:' + GLASS:
                            w.set(cx + dx, y, cz + dz, WALL)
            # the room is filled solid except one 1-wide, 2-high corridor along the diagonal axis; the spawner sits in
            # the corridor's side wall, a source at the back washes every zombie forward through the sign into the drop
            for dx, dz in inside:
                for y in range(T2 + 1, T2 + 4):
                    w.set(cx + dx, y, cz + dz, WALL)
            hx = cx + 3 * sx
            for u in range(-3, 4):
                for y in (T2 + 1, T2 + 2):
                    w.keep_open(cx + u * sx, y, cz)
            w.set(cx, T2 + 2, cz + 1, 'spawner')             # zombie spawner in the side wall (SpawnData written with the region file)
            w.set(cx - 3 * sx, T2 + 1, cz, 'water')
            w.reserved.discard((cx - 3 * sx, T2 + 1, cz))
            w.flow_ok.add((cx - 3 * sx, T2 + 1, cz))
            # a wall sign (fixed to the block beyond the drop) holds the water back; a standing sign would need a
            # block under it, which the drop doesn't have
            w.set(hx, T2, cz, f"oak_wall_sign[facing={'west' if sx > 0 else 'east'}]")
            for y in range(WL + 2, T2):
                w.keep_open(hx, y, cz)
            # killing booth: the mob lands in a 1x1 glass cell; hit its feet through the slab gap; drops go to a chest
            w.set(hx, WL + 1, cz, 'hopper[facing=down]')
            w.set(hx, WL, cz, 'chest[facing=east]')
            for y in (WL + 2, WL + 3):
                for (ddx, ddz) in ((0, 1), (0, -1), (-sx, 0)):
                    w.set(hx + ddx, y, cz + ddz, 'glass')
            w.keep_open(hx + sx, WL + 2, cz)
            w.set(hx + sx, WL + 3, cz, 'polished_deepslate_slab[type=bottom]')
            for u in range(1, 4):
                for v in (-1, 0, 1):
                    w.set(hx + sx * u, WL + 1, cz + v, 'polished_deepslate')
                    for y in range(WL + 2, WL + 5):
                        if not (u == 1 and v == 0 and y <= WL + 3):
                            w.keep_open(hx + sx * u, y, cz + v)
            w.set(hx + sx * 2, WL + 4, cz + 1, 'lantern')
            f = 'east' if sx > 0 else 'west'
            for k in range(1, 9):                           # stair up to the first-tier terrace
                x = hx + sx * (3 + k)
                for v in (-1, 0, 1):
                    w.set(x, WL + 1 + k, cz + v, f'polished_deepslate_stairs[facing={f},half=bottom]')
                    for y in range(WL + 2 + k, WL + 6 + k):
                        w.keep_open(x, y, cz + v)
        elif use == 'cane':
            cells = set(inside)
            for dx, dz in inside:
                if dz % 3 == 0:
                    w.set(cx + dx, T2, cz + dz, 'water')
                else:
                    w.set(cx + dx, T2, cz + dz, 'sand')
                    wet = any((dx, dz + k) in cells and (dz + k) % 3 == 0 for k in (-1, 1))
                    for y in range(T2 + 1, T2 + 4):
                        w.set(cx + dx, y, cz + dz, 'sugar_cane' if wet else None)
        elif use == 'wool':
            for dx, dz in inside:
                w.set(cx + dx, T2, cz + dz, 'grass_block')
                if 2.4 < math.hypot(dx, dz):
                    w.set(cx + dx, T2 + 1, cz + dz, 'dark_oak_fence')
            w.set(cx - 3 * sx, T2 + 1, cz, f"dark_oak_fence_gate[facing={'east' if sx < 0 else 'west'}]")
            w.set(cx, T2 + 1, cz, 'hay_block')
        elif use == 'bees':
            for dx, dz in inside:
                w.set(cx + dx, T2, cz + dz, 'grass_block')
                w.set(cx + dx, T2 + 1, cz + dz, ('poppy', 'dandelion', 'cornflower', 'allium', 'oxeye_daisy')[(dx * 3 + dz) % 5])
            for (dx, dz) in ((0, 2), (0, -2), (2, 0), (-2, 0)):
                w.set(cx + dx, T2 + 1, cz + dz, f'beehive[facing={_card(dx, dz)}]')
                w.set(cx + dx, T2 + 2, cz + dz, f'beehive[facing={_card(dx, dz)}]')
            w.set(cx, T2 + 1, cz, 'campfire[lit=false]')
    return out


def facade_detail(w, site):
    """A builder's pass over every big flat face. Foundations and retaining walls get a blind arcade: projecting
    cream ribs, string courses, shadowed arches with lit slit windows. Walls get pilasters, sills, lintels,
    lit windows and projecting cornices. Faces against the mountain are left alone."""
    H, hx0, hz0 = site.H, site.hx0, site.hz0
    nzr, nxr = H.shape

    def terrain(x, y, z):
        i, j = z - hz0, x - hx0
        if not (0 <= i < nzr and 0 <= j < nxr):
            return False
        return y <= H[i, j] and y < site.cut.get((x, z), 10 ** 6)

    b = w.b
    base_n, wall_n = 'minecraft:' + BASE, 'minecraft:' + WALL
    edits, adds = {}, {}
    for (x, y, z), name in b.items():
        if name != base_n and name != wall_n:
            continue
        for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            o = (x + dx, y, z + dz)
            if o in b or terrain(*o):
                continue
            # only faces at least 3 high and 3 wide get the treatment (ignore thin edges)
            if not ((x, y + 1, z) in b and (x, y - 1, z) in b):
                break
            u = z if dx else x
            out = (x + dx, y, z + dz)
            if name == base_n:
                a, v = u % 8, y % 12
                if v == 0:
                    edits[(x, y, z)] = BAND
                    adds[out] = 'smooth_sandstone_slab'
                elif a == 0:
                    edits[(x, y, z)] = TRIM2
                    adds[out] = TRIM2 if v != 11 else TRIM          # projecting rib
                elif 2 <= a <= 6 and (v <= 7 or math.hypot(a - 4, v - 7) <= 2.3):
                    if a == 4 and 3 <= v <= 5:
                        edits[(x, y, z)] = GLASS                     # lit slit window
                    else:
                        edits[(x, y, z)] = 'brown_terracotta'        # the shadowed arch
                elif 1 <= a <= 7 and v <= 10 and math.hypot(a - 4, v - 7) <= 3.4:
                    edits[(x, y, z)] = TRIM                          # the arch's frame
            else:
                a, v = u % 6, y % 8
                if v == 0:
                    edits[(x, y, z)] = BAND
                    if y % 16 == 0:
                        adds[out] = 'smooth_sandstone_slab'          # projecting cornice
                elif a == 0:
                    edits[(x, y, z)] = TRIM2
                elif a in (2, 3) and 3 <= v <= 5:
                    glass = GLASS if (u // 6 + y // 8) % 5 else GLASS2
                    back = (x - dx, y, z - dz)
                    if b.get(back) in (base_n, wall_n) and (x - 2 * dx, y, z - 2 * dz) in b:
                        edits[back] = glass                          # set the window one block deep
                        edits[(x, y, z)] = None
                    else:
                        edits[(x, y, z)] = glass
                elif a in (2, 3) and v == 6:
                    edits[(x, y, z)] = ACCENT
                elif a in (2, 3) and v == 2:
                    edits[(x, y, z)] = TRIM
                    adds[out] = 'smooth_sandstone_slab'              # sill
            break
    for k, v in edits.items():
        if v is None:
            b.pop(k, None)
        else:
            b[k] = 'minecraft:' + v
    for k, v in adds.items():
        if k not in b:
            b[k] = 'minecraft:' + v
    return len(edits), len(adds)


FACING = {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}
RED_FAMILY = {WALL, BASE, BAND, ACCENT, 'red_sandstone', 'terracotta', 'orange_terracotta', 'red_terracotta', 'brown_terracotta',
              'granite', 'bricks', 'yellow_terracotta'}
CREAM_FAMILY = {TRIM, TRIM2, 'sandstone', 'cut_sandstone', 'white_terracotta', 'smooth_sandstone'}


def shape_pass(w, site):
    """The second builder's pass, using shaped blocks the way the reference builds do (about 40% of their blocks
    are stairs, slabs, walls and trapdoors). On every outdoor face: an upside-down stair cornice at the top, a
    stepped plinth at the foot, wall-post ribs between the windows, slab string courses, and arched window heads.
    Interiors are left alone (a cell only counts as outdoors if nothing of the build is above it)."""
    H, hx0, hz0 = site.H, site.hx0, site.hz0
    nzr, nxr = H.shape
    b = w.b

    def terrain(x, y, z):
        i, j = z - hz0, x - hx0
        if not (0 <= i < nzr and 0 <= j < nxr):
            return False
        return y <= H[i, j] and y < site.cut.get((x, z), 10 ** 6)

    top = {}
    for (x, y, z) in b:
        if y > top.get((x, z), -999):
            top[(x, z)] = y
    red = {'minecraft:' + n for n in RED_FAMILY}
    cream = {'minecraft:' + n for n in CREAM_FAMILY}
    adds = {}
    for (x, y, z), name in b.items():
        if name not in red and name not in cream:
            continue
        up, dn, dn2 = (x, y + 1, z) in b, (x, y - 1, z) in b, (x, y - 2, z) in b
        for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            o = (x + dx, y, z + dz)
            if o in b or o in adds or terrain(*o) or y < top.get((o[0], o[2]), -999):
                continue
            wall_side = FACING[(-dx, -dz)]
            u = z if dx else x
            is_red = name in red
            below = (o[0], y - 1, o[2])
            below2 = (o[0], y - 2, o[2])
            # nothing may go where a player could be standing: ornament only hangs over at least 2 empty cells
            hanging = not (below in b or below in adds or terrain(*below) or below2 in b or below2 in adds or terrain(*below2))
            tall = (x, y + 1, z) in b and (x, y + 2, z) in b and (x, y + 3, z) in b
            if not up and dn and dn2 and hanging:                       # cornice
                adds[o] = f'smooth_sandstone_stairs[facing={wall_side},half=top]'
            elif dn and tall and (below in b or terrain(*below)) and not (below in adds):
                adds[o] = f'red_sandstone_stairs[facing={wall_side},half=bottom]'   # stepped plinth at the foot of a tall wall
            elif up and dn and hanging and u % 6 == 0:
                adds[o] = 'sandstone_wall' if is_red else 'red_sandstone_wall'      # rib
            elif up and dn and hanging and u % 6 in (1, 4) and 3 <= y % 8 <= 5 and name == 'minecraft:' + WALL:
                adds[o] = f'dark_oak_trapdoor[facing={FACING[(dx, dz)]},open=true]'  # shutters beside the windows
            elif up and dn and hanging and y % 8 == 0:
                adds[o] = 'smooth_sandstone_slab[type=top]'                          # string course
    # arched heads over recessed windows: the empty face cell above a recessed pane gets an upside-down stair
    for (x, y, z), name in list(b.items()):
        if 'stained_glass' not in name or (x, y + 1, z) not in b:
            continue
        for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f = (x + dx, y + 1, z + dz)
            if f not in b and (x + dx, y + 2, z + dz) in b and (x + dx, y, z + dz) not in b:
                adds[f] = f'smooth_sandstone_stairs[facing={FACING[(-dx, -dz)]},half=top]'
    for k, v in adds.items():
        b[k] = 'minecraft:' + v
    return len(adds)


# the reference style (the user's kreml_1 schematic): white diorite walls, red brick, pink granite, dark deepslate
# cornices and frames, tuff accents, blue glass.  Applied as a final remap so the whole generator keeps one
# vocabulary; set THEME = 'mesa' to keep the red-sandstone look instead.
THEME = 'mesa'
KREMLIN = {
    'smooth_red_sandstone': 'polished_diorite', 'red_sandstone': 'bricks', 'cut_red_sandstone': 'polished_granite',
    'chiseled_red_sandstone': 'chiseled_tuff_bricks', 'smooth_sandstone': 'polished_andesite', 'cut_sandstone': 'polished_deepslate',
    'sandstone': 'tuff_bricks', 'sandstone_wall': 'diorite_wall', 'red_sandstone_wall': 'brick_wall',
    'smooth_sandstone_stairs': 'polished_deepslate_stairs', 'red_sandstone_stairs': 'polished_granite_stairs',
    'smooth_sandstone_slab': 'polished_deepslate_slab', 'terracotta': 'mud_bricks', 'orange_terracotta': 'polished_granite',
    'brown_terracotta': 'mud_bricks', 'red_terracotta': 'deepslate_tiles', 'white_terracotta': 'calcite',
    'orange_stained_glass': 'blue_stained_glass', 'granite': 'granite',
}


def restyle(w):
    if THEME != 'kremlin':
        return
    for k, name in list(w.b.items()):
        base, _, props = name.partition('[')
        ns, key = base.split(':')
        new = KREMLIN.get(key)
        if new:
            w.b[k] = f'{ns}:{new}' + ('[' + props if props else '')


def weather(w, site):
    """Break up every big surface the way a builder would: walls mix several red stones, darker and more weathered
    near the ground; roofs, domes, trim and paving get their own small mixes."""
    if THEME == 'kremlin':          # the reference builds use clean polished surfaces, so only a light foot grime
        for (x, y, z), name in list(w.b.items()):
            if name == 'minecraft:' + WALL and y - site.g(x, z) < 3 and _h(x, y, z, 7) < 0.35:
                w.b[(x, y, z)] = 'minecraft:' + BAND
        return
    mixes = {
        'minecraft:' + WALL: [(0.62, WALL), (0.78, 'red_sandstone'), (0.88, BAND), (0.95, 'orange_terracotta'), (1.0, 'granite')],
        'minecraft:' + BASE: [(0.45, BASE), (0.65, 'terracotta'), (0.8, 'brown_terracotta'), (0.92, 'granite'), (1.0, 'orange_terracotta')],
        'minecraft:' + ROOF: [(0.7, ROOF), (0.85, 'brown_terracotta'), (1.0, 'terracotta')],
        'minecraft:' + DOME: [(0.55, DOME), (0.8, 'cut_copper'), (1.0, 'copper_block')],
        'minecraft:' + TRIM: [(0.8, TRIM), (0.92, TRIM2), (1.0, 'sandstone')],
    }
    for (x, y, z), name in list(w.b.items()):
        mix = mixes.get(name)
        if not mix:
            continue
        r = _h(x, y, z, 7)
        if name == 'minecraft:' + WALL:
            gnd = site.g(x, z)
            if y - gnd < 5 and r < 0.5:                  # grime at the foot of the walls
                w.b[(x, y, z)] = 'minecraft:' + ('red_sandstone' if r < 0.3 else 'terracotta')
                continue
            r = (r + 0.25 * _h(x // 3, y // 3, z // 3, 9)) / 1.25      # small patches, not salt and pepper
        for lim, pick in mix:
            if r < lim:
                w.b[(x, y, z)] = 'minecraft:' + pick
                break


def inner_ring(w, site):
    """A second, inner wall round the lake promenade: 16 high with a wall-walk, eight domed towers, and a carved
    round-arched gate on each avenue."""
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    top = WL + 16
    arch_floor = {}
    for (dx, dz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        arch_floor[(dx, dz)] = site.sg(CX + dx * 63, CZ + dz * 63)
    for x in range(CX - 66, CX + 67):
        for z in range(CZ - 66, CZ + 67):
            d = math.hypot(x - CX, z - CZ)
            if not 61.5 < d <= 65.5:
                continue
            for y in range(site.g(x, z) - 1, top + 1):
                w.set(x, y, z, WALL)
            site.clear(x, z, top + 1)
            w.set(x, top, z, TRIM if (x + z) % 2 else BAND)
            if d > 64.6:
                for y in range(site.g(x, z), top):
                    if (top - y) % 5 == 0:
                        w.set(x, y, z, BAND)
                w.set(x, top + 1, z, TRIM2 if (x + z) % 2 == 0 else AIR)
            elif d <= 62.5:
                w.set(x, top + 1, z, 'sandstone_wall')
    for (dx, dz), fl in arch_floor.items():              # gates on the avenues
        ax, az = abs(dz), abs(dx)
        for t in range(60, 68):
            for u in range(-7, 8):
                x, z = CX + dx * t + ax * u, CZ + dz * t + az * u
                for y in range(fl + 1, fl + 13):
                    inside = abs(u) <= 5 and (y <= fl + 8 or math.hypot(u, y - (fl + 8)) <= 5.4)
                    frame = not inside and abs(u) <= 7 and (y <= fl + 8 and abs(u) >= 6 or math.hypot(u, y - (fl + 8)) <= 7.2)
                    if inside:
                        w.set(x, y, z, AIR)
                    elif frame and t in (61, 66):
                        w.set(x, y, z, GOLD if u == 0 else (ACCENT if (u + y) % 3 == 0 else TRIM))
        x, z = CX + dx * 67, CZ + dz * 67
        banner(w, x + ax * 9, top - 1, z + az * 9, 9)
        banner(w, x - ax * 9, top - 1, z - az * 9, 9)
    tops = []
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = CX + int(round(63.5 * math.cos(a))), CZ + int(round(63.5 * math.sin(a)))
        tops.append(round_tower(w, site, x, z, 4, top - min(site.g(x + p, z + q) for p in (-4, 4) for q in (-4, 4)) + 10, roof_dome=k % 2 == 0))
    return max(tops)


def aqueduct(w, site, a, b):
    """A two-tier Roman aqueduct from a=(x, y, z) to b=(x, y, z): big lower arches, twice as many small upper
    arches, a water channel on top, ending in a waterfall."""
    (xa, ya, za), (xb, yb, zb) = a, b
    n = int(max(abs(xb - xa), abs(zb - za)))
    ux, uz = (xb - xa) / n, (zb - za) / n
    px, pz = -uz, ux
    stop = n                                     # stop short of the farm districts and the palace's moat
    for i in range(n + 1):
        cx, cz = xa + ux * i, za + uz * i
        if any(in_district(int(round(cx + px * s_)), int(round(cz + pz * s_)), 4) or
               math.hypot(cx + px * s_ - CX, cz + pz * s_ - CZ) < 76 for s_ in (-3, 0, 3)):
            stop = i - 1
            break
    for i in range(stop + 1):
        cx, cz = xa + ux * i, za + uz * i
        deck = int(round(ya + (yb - ya) * i / n))
        mid = deck - 10
        p_low, p_up = (i % 8) / 8, (i % 4) / 4
        low_pier, up_pier = i % 8 == 0, i % 4 == 0
        for s in range(-3, 4):
            x, z = int(round(cx + px * s)), int(round(cz + pz * s))
            g = site.g(x, z)
            edge = abs(s) == 3
            for y in range(g - 1, deck + 1):
                if y <= mid:
                    open_ = (not low_pier) and abs(s) < 3.5 and y <= mid - 2 - round(4 * (1 - math.sin(math.pi * p_low))) and y > g
                    if edge and not low_pier:
                        open_ = open_ and False or (y <= mid - 2 - round(4 * (1 - math.sin(math.pi * p_low))) and y > g)
                else:
                    open_ = (not up_pier) and mid + 1 < y <= deck - 2 - round(2 * (1 - math.sin(math.pi * p_up)))
                if open_:
                    w.set(x, y, z, AIR)
                else:
                    if y == mid or y == mid + 1:
                        name = BAND if not edge else TRIM
                    elif y == deck - 1:
                        name = TRIM
                    else:
                        name = TRIM2 if (low_pier and edge and y <= mid) or (up_pier and edge and y > mid) else WALL
                    w.set(x, y, z, name)
            if abs(s) <= 1:
                w.set(x, deck, z, 'water')
            else:
                w.set(x, deck, z, TRIM)
                w.set(x, deck + 1, z, TRIM if abs(s) == 2 else AIR)
            site.clear(x, z, g + 1)
    # seal the channel: a diagonal channel leaves gaps between its rounded cells, and the deck steps up the slope,
    # so close every side of every water cell that isn't more channel water, and make sure each has a floor
    chan = set()
    for i in range(stop + 1):
        cx, cz = xa + ux * i, za + uz * i
        deck = int(round(ya + (yb - ya) * i / n))
        for s in (-1, 0, 1):
            chan.add((int(round(cx + px * s)), deck, int(round(cz + pz * s))))
    for (x, y, z) in chan:
        w.set(x, y, z, 'water')
        if w.get(x, y - 1, z) in (None, 'minecraft:water'):
            w.set(x, y - 1, z, TRIM)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (x + dx, y, z + dz)
            if c not in chan and (w.get(*c) is None or 'water' in w.get(*c)):
                w.set(*c, TRIM)
    # cap both ends of the channel so the water stays in it, with a gold finial on each end pier
    for i_end, i_cap in ((stop, stop + 1), (0, -1)):
        deck = int(round(ya + (yb - ya) * i_end / n))
        ex, ez = xa + ux * i_cap, za + uz * i_cap
        for s in range(-3, 4):
            x, z = int(round(ex + px * s)), int(round(ez + pz * s))
            for y in range(site.g(x, z) - 1, deck + 2):
                w.set(x, y, z, TRIM2 if abs(s) == 3 else WALL)
            site.clear(x, z, site.g(x, z) + 1)
        x, z = int(round(ex)), int(round(ez))
        w.set(x, deck + 2, z, GOLD)
        w.set(x, deck + 3, z, 'lantern')


def outer_wall(w, site, gates):
    """A lower outer wall 30 blocks out, riding the mountain slopes on the east, south and west (the north side
    is left open for the village), with turrets and a gate opposite each main gate."""
    off = 30
    sides = [([(x, RZ1 + off) for x in range(RX0 - off, RX1 + off + 1)], (0, 1)),
             ([(RX0 - off, z) for z in range(RZ0 - 10, RZ1 + off + 1)], (-1, 0)),
             ([(RX1 + off, z) for z in range(RZ0 - 10, RZ1 + off + 1)], (1, 0))]
    for cells, (nx, nz) in sides:
        for i, (x, z) in enumerate(cells):
            if any(abs(x - gx) + abs(z - gz) <= off + 7 for (gx, gz) in gates):
                continue
            top = site.sg(x, z) + 13
            for t in range(4):
                xx, zz = x - nx * t, z - nz * t
                for y in range(site.g(xx, zz) - 1, top + 1):
                    w.set(xx, y, zz, WALL if t else (BAND if (top - y) % 5 == 0 else WALL))
                site.clear(xx, zz, top + 1)
                w.set(xx, top, zz, TRIM if (xx + zz) % 2 else BAND)
            w.set(x, top + 1, z, TRIM2 if i % 2 == 0 else AIR)
            for y in range(site.g(x + nx, z + nz) - 1, site.sg(x, z) + 4):
                w.set(x + nx, y, z + nz, BASE)
            if i % 24 == 0:
                turret(w, x + nx, z + nz, site.g(x + nx, z + nz), top + 5, 2)
    for (gx, gz, (nx, nz)) in [(g[0], g[1], g[2]) for g in GATES if g[2] != (0, -1)]:
        ax, az = abs(nz), abs(nx)
        for u in (-8, 8):
            x, z = gx + nx * off + ax * u, gz + nz * off + az * u
            turret(w, x, z, site.g(x, z), site.sg(x, z) + 20, 3)


def more_statues(w, site):
    for (gx, gz, (nx, nz)) in GATES:
        ax, az = abs(nz), abs(nx)
        for u in (-33, 33):
            statue(w, site, gx + u * ax + 18 * nx, gz + u * az + 18 * nz, nx, nz)


# ---------------------------------------------------------------- the working districts: iron farm, trading hall, crops, barns
DISTRICT_HALF = 14
DISTRICTS = [(CX + 64, CZ - 64, 'iron'), (CX - 64, CZ - 64, 'trade'), (CX + 64, CZ + 64, 'crops'), (CX - 64, CZ + 64, 'barns')]


def in_district(x, z, m=0):
    return any(abs(x - dx) <= DISTRICT_HALF + m and abs(z - dz) <= DISTRICT_HALF + m for (dx, dz, _) in DISTRICTS)


def district_base(w, site, cx, cz):
    """Level a 29x29 yard, pave it, and ring it with a low balustrade with gaps in the middle of each side."""
    h = DISTRICT_HALF
    lv = site.median(cx - h, cz - h, cx + h, cz + h)
    for x in range(cx - h, cx + h + 1):
        for z in range(cz - h, cz + h + 1):
            foundation(w, site, x, z, lv, BASE)
            site.clear(x, z, lv + 1)
            edge = abs(x - cx) == h or abs(z - cz) == h
            w.set(x, lv, z, TRIM if edge else ('smooth_sandstone' if (x + z) % 4 else BAND))
            if edge and abs(x - cx) > 3 and abs(z - cz) > 3 or (edge and (abs(x - cx) == h) == (abs(z - cz) == h)):
                w.set(x, lv + 1, z, 'sandstone_wall' if (x + z) % 4 else TRIM2)
                if (x + z) % 8 == 0:
                    w.set(x, lv + 2, z, 'lantern')
    return lv


def iron_farm(w, site, ix, iz):
    """A working iron farm: a mesa tower holding three stacked farm modules (classic villager-pod + lava layout).

    Each module needs 3 villagers (one per pod) and 1 zombie (name-tag it) in its cage. Golems spawn on the
    module's platform, the water washes them into the 4x4 hole in the middle, they die in the lava held up by signs,
    and their iron falls through hoppers into barrels in that module's collection room. A ladder in the north-east
    corner climbs through all three. Modules are 28 blocks apart: villagers that sense any golem within 16 blocks
    stop calling for one for 30 seconds, so modules closer together would only slow each other down."""
    lv = district_base(w, site, ix, iz)
    S = 11                                                  # shell half-width
    MODS, GAP = 3, 28
    top = lv + GAP * (MODS - 1) + 20                    # 3 above the top villagers' +6 golem-spawn reach
    # the shell: thick mesa walls with cream pilasters and lit windows, a door on the south side
    for x in range(ix - S, ix + S + 1):
        for z in range(iz - S, iz + S + 1):
            if max(abs(x - ix), abs(z - iz)) != S:
                continue
            for y in range(lv + 1, top + 1):
                corner = abs(x - ix) == S and abs(z - iz) == S
                pil = (x - ix) % 3 == 0 and (z - iz) % 3 == 0 or corner
                win = not pil and 3 <= (y - lv) % 6 <= 4 and abs(x - ix) + abs(z - iz) < 2 * S - 2
                w.set(x, y, z, TRIM2 if pil else (GLASS if win else (BAND if (y - lv) % 6 == 0 else WALL)))
            w.set(x, top + 1, z, 'sandstone_wall' if (x + z) % 2 else TRIM2)
    for y in (lv + 1, lv + 2):                              # door
        w.keep_open(ix, y, iz + S)
        w.keep_open(ix, y, iz + S + 1)
        w.keep_open(ix, y, iz + S - 1)
    w.set(ix, lv + 4, iz + S + 1, 'lantern')
    def module(b, floor):
        """One farm module standing on level b (b+1..b+2 collection room, b+3..b+6 platform, b+7..b+9 golem room,
        b+10 glass ceiling, b+11..b+14 villagers and zombie)."""
        if floor:
            for x in range(ix - S + 1, ix + S):
                for z in range(iz - S + 1, iz + S):
                    w.set(x, b, z, WALL)
        # the kill pit: a 4x4 hole in the middle of the platform (lv+6) under the water. Its cells hold invisible light
        # blocks, which water can't flow into but which have no hitbox, so a golem (and its iron) drops straight
        # through; lava at lv+5 held up by signs at lv+4 standing on hoppers (lv+3) that pour into barrels (lv+2) in
        # the collection room below. The golem lands on the hoppers with its body in the lava; its iron drops at its
        # feet, under the lava, into the hoppers. 4x4 because a golem is 1.4 wide and only falls once all of it is
        # over the hole: a 2x2 hole needs it within 0.3 of dead centre, which the water alone never manages.
        pit = [(x, z) for x in range(ix - 2, ix + 2) for z in range(iz - 2, iz + 2)]
        for x in range(ix - S + 1, ix + S):                     # the platform, solid from lv+3 to lv+6
            for z in range(iz - S + 1, iz + S):
                if (x, z) in pit:
                    continue
                for y in (b + 3, b + 4, b + 5, b + 6):
                    w.set(x, y, z, 'smooth_stone' if y == b + 6 else WALL)
        for (x, z) in pit:
            w.set(x, b + 2, z, 'barrel')
            w.set(x, b + 3, z, 'hopper[facing=down]')
            w.set(x, b + 4, z, 'oak_sign[rotation=0]')
            w.set(x, b + 5, z, 'lava')
            w.set(x, b + 6, z, 'light[level=15]')
        # The golem room is an even 10x10 (x and z from -5 to +4) so that it is centred on the corner the four pit
        # cells share, not on a block: the water then meets exactly over the middle of the 2x2 hole, which is the only
        # place a 1.4-wide golem fits through. (Centred on a block, the water parks golems half a block off the hole.)
        # 10 wide, not more: the game weakens water's push when it is under 0.4 deep, and water four steps from its
        # source is still 0.44 deep, so the current stays strong all the way to the hole.
        def inside(x, z):
            return ix - 5 <= x <= ix + 4 and iz - 5 <= z <= iz + 4
        # water along the room's edge washes every golem to the middle, over the pit
        for x in range(ix - 5, ix + 5):
            for z in range(iz - 5, iz + 5):
                if x in (ix - 5, ix + 4) or z in (iz - 5, iz + 4):
                    w.set(x, b + 7, z, 'water')
                    w.flow_ok.add((x, b + 7, z))
                    # glass under the sources: golems can't spawn on glass, so none appears standing in still source
                    # water (which doesn't push) where it would wait forever
                    w.set(x, b + 6, z, 'glass')
                    # and a glass roof one block over them: a golem (2.7 tall) can't step in, so it always stands in
                    # moving water instead of parking in the still sources nearest the villagers' beds
                    w.set(x, b + 8, z, 'glass')
                else:
                    # the water already spread: a block written into a world never gets its first flow update, so the
                    # sources would sit still and push nothing. Level = steps from the nearest edge (4 at the middle).
                    d = min(x - (ix - 5), (ix + 4) - x, z - (iz - 5), (iz + 4) - z)
                    w.set(x, b + 7, z, f'water[level={d}]')
                    w.flow_ok.add((x, b + 7, z))
        # containment: glass from the platform up to the pod floor all round the room (nothing left a golem could
        # spawn in); glass ceiling = the pod floor (golems need 3 blocks)
        for x in range(ix - S + 1, ix + S):
            for z in range(iz - S + 1, iz + S):
                if not inside(x, z):
                    for y in range(b + 7, b + 10):
                        w.set(x, y, z, 'glass')
                w.set(x, b + 10, z, 'glass')
        # The villagers and the zombie, on the room's glass ceiling. Minecraft 26.1 rules (read from the game code): a
        # villager panics while it sees a zombie within 8 blocks, and only a panicking villager calls for a golem (with
        # 3 villagers that slept in the last day). A panicking villager does not go back to its schedule, so does not
        # sleep, until it calms down, which needs the zombie out of reach. So each villager gets a 3-long pod running
        # straight away from the zombie: the front cell is 7 blocks from it (panic), the bed at the back is 9 away
        # (calm, and asleep at night). A villager that wanders to the front panics, flees to its bed, calms down; over
        # and over all day. Three pods side by side keep all three villagers within 10 blocks of each other. The beds
        # beds sit right over the kill hole: golems stroll towards villagers, so that pull leads them into the hole along
        # with the water. Pod cells: front at +2 (6-7.2 blocks from the zombie at +8), bed at 0/-1 (9-9.9 away).
        zx, zz = ix, iz + 8                                     # the zombie's cell
        for px in (ix - 4, ix - 1, ix + 3):
            for y in range(b + 11, b + 15):
                for x in range(px - 1, px + 2):
                    for z in range(iz - 2, iz + 4):
                        edge = x != px or z in (iz - 2, iz + 3)
                        if y == b + 11:
                            blk = WALL
                        elif y == b + 12:
                            blk = 'glowstone' if edge else AIR
                        elif y == b + 13:
                            blk = AIR
                        else:
                            blk = AIR if edge else 'glass'       # lid: stops golems spawning in the pod
                        w.set(x, y, z, blk)
            w.set(px, b + 11, iz, 'red_bed[facing=north,part=foot]')
            w.set(px, b + 11, iz - 1, 'red_bed[facing=north,part=head]')
        # the zombie: a 1x1 pit rimmed and roofed with glowstone; the open gap between rim and roof is its eye level, so
        # villagers at the front of their pods see it through air
        for x in range(zx - 1, zx + 2):
            for z in range(zz - 1, zz + 2):
                mid = x == zx and z == zz
                w.set(x, b + 11, z, WALL)
                w.set(x, b + 12, z, AIR if mid else 'glowstone')
                w.set(x, b + 13, z, AIR)
                w.set(x, b + 14, z, 'glowstone' if mid else AIR)
        # a job block at the front of each pod: a villager with a job spends the working day standing next to it,
        # in sight of the zombie, so it panics over and over instead of only when it happens to wander forward
        for px in (ix - 4, ix - 1, ix + 3):
            w.set(px, b + 12, iz + 3, 'fletching_table')
            w.set(px, b + 14, iz + 3, 'glass')              # no air on the table: golems can't spawn on it

    w.golem_zones = getattr(w, 'golem_zones', []) + [(ix - 12, ix + 11, iz - 10, iz + 11, lv + GAP * k + 4, lv + GAP * k + 17)
                                                      for k in range(MODS)]
    for k in range(MODS):
        module(lv + GAP * k, k > 0)
    # the ladder up through every module, in the north-east corner on the tower wall; it opens into each collection
    # room. (Golems can't spawn in a ladder shaft: nothing in it has air above a solid block.)
    for y in range(lv + 1, lv + GAP * (MODS - 1) + 3):
        w.set(ix + S - 1, y, iz - S + 1, 'ladder[facing=west]')
    for x in range(ix - S + 1, ix + S):                     # roof: slabs (golems can't spawn on them) and a parapet
        for z in range(iz - S + 1, iz + S):
            w.set(x, top, z, 'smooth_sandstone_slab')
    for (dx, dz) in ((-S, -S), (S, -S), (-S, S), (S, S)):
        turret(w, ix + dx, iz + dz, top + 1, top + 6, 2)
    # an iron-block sign of what it makes, over the door
    w.set(ix - 1, lv + 4, iz + S, 'iron_block')
    w.set(ix + 1, lv + 4, iz + S, 'iron_block')
    w.set(ix, lv + 4, iz + S, GOLD)
    return top


def trading_hall(w, site, tx, tz):
    """A long hall with 16 villager stalls, each with its job block, glass fronts, and a domed roof lantern."""
    lv = district_base(w, site, tx, tz)
    x0, x1, z0, z1 = tx - 12, tx + 12, tz - 7, tz + 7
    h = 10
    w.walls(x0, lv + 1, z0, x1, lv + h, z1, WALL)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, lv, z, 'smooth_sandstone' if (x + z) % 2 else 'cut_red_sandstone')
            if x in (x0, x1) or z in (z0, z1):
                if (x - x0) % 3 == 0:
                    for y in range(lv + 1, lv + h + 1):
                        w.set(x, y, z, TRIM2)
                elif 5 <= (lv + h) - 0 and 6 <= 0 + 7:
                    w.set(x, lv + 6, z, GLASS)
                    w.set(x, lv + 7, z, GLASS)
    jobs = ['lectern', 'composter', 'blast_furnace', 'smoker', 'cartography_table', 'fletching_table', 'brewing_stand',
            'smithing_table', 'stonecutter', 'loom', 'barrel', 'grindstone', 'cauldron', 'lectern', 'blast_furnace', 'fletching_table']
    k = 0
    for z, face in ((z0 + 1, 1), (z1 - 1, -1)):            # stalls along both long walls
        for x in range(x0 + 2, x1 - 1, 3):
            w.set(x, lv + 1, z, jobs[k % len(jobs)])
            for y in (lv + 2, lv + 3):
                w.set(x - 1, y, z, TRIM)
                w.set(x + 1, y, z, TRIM)
                w.set(x, y, z + face, 'glass')
            w.set(x, lv + 4, z, TRIM)
            w.set(x, lv + 1, z + face, 'smooth_sandstone_slab')
            k += 1
    for (x, z, o) in ((x0, tz, -1), (x1, tz, 1)):          # doors at both short ends, onto the centre aisle
        for y in (lv + 1, lv + 2, lv + 3):
            for zz in (z - 1, z, z + 1):
                for xx in (x - o, x, x + o):
                    w.keep_open(xx, y, zz)
        w.set(x + o, lv + 4, z, 'lantern')
    mansard(w, x0, z0, x1, z1, lv + h + 1, steep=2)
    drum(w, tx, tz, lv + h + 5, lv + h + 7, 3)
    dome(w, tx, lv + h + 8, tz, 3)
    for y in range(lv + 1, lv + 4):                         # a bell in the yard (villagers gather to it)
        w.set(tx + 3, y, tz + 11, TRIM2)
    w.set(tx + 3, lv + 4, tz + 11, 'bell[attachment=floor,facing=north]')
    return lv + h + 12


def crop_fields(w, site, fx, fz):
    """Four 11x11 fields (wheat, carrots, potatoes, beetroot) each watered from a centre source, sugar cane along
    a channel, scarecrows, a composter and a small grain barn."""
    lv = district_base(w, site, fx, fz)
    crops = ['wheat', 'carrots', 'potatoes', 'beetroots']
    for i, (ox, oz) in enumerate(((-7, -7), (7, -7), (-7, 7), (7, 7))):
        cx, cz = fx + ox, fz + oz
        for x in range(cx - 5, cx + 6):
            for z in range(cz - 5, cz + 6):
                if max(abs(x - cx), abs(z - cz)) == 5:
                    w.set(x, lv, z, 'spruce_log' if (x + z) % 2 else 'stripped_acacia_log')
                    continue
                if x == cx and z == cz:
                    w.set(x, lv, z, 'water')
                    w.set(x, lv + 1, z, 'lily_pad')
                else:
                    w.set(x, lv, z, 'farmland[moisture=7]')
                    w.set(x, lv + 1, z, crops[i])
        sx, sz = cx + (3 if ox < 0 else -3), cz + (3 if oz < 0 else -3)  # a scarecrow in each field
        w.set(sx, lv + 1, sz, 'oak_fence')
        w.set(sx, lv + 2, sz, 'hay_block')
        w.set(sx, lv + 3, sz, 'carved_pumpkin')
    for x in range(fx - 13, fx + 14):                        # the channel down the middle with sugar cane
        w.set(x, lv, fz, 'water')
        if abs(x - fx) > 2:
            w.set(x, lv, fz - 1, 'sand')
            w.set(x, lv + 1, fz - 1, 'sugar_cane')
            w.set(x, lv + 2, fz - 1, 'sugar_cane')
    for (x, z) in ((fx - 1, fz), (fx, fz), (fx + 1, fz)):    # a little footbridge
        w.set(x, lv + 1, z, 'smooth_sandstone_slab')
    for dz in (-1, 1):
        w.set(fx, lv + 1, fz + dz * 12, 'composter')
    # a grain barn on the north edge, outside the fields
    return lv + 4


def barns(w, site, bx, bz):
    """Two fenced paddocks with hay and water troughs, a gabled barn between them and a chicken coop."""
    lv = district_base(w, site, bx, bz)
    for ox in (-7, 7):                                      # paddocks
        cx = bx + ox
        for x in range(cx - 6, cx + 7):
            for z in range(bz - 13, bz + 1):
                w.set(x, lv, z, 'grass_block')
                if abs(x - cx) == 6 or z in (bz - 13, bz):
                    if not (z == bz and abs(x - cx) <= 1):
                        w.set(x, lv + 1, z, 'oak_fence')
                        if (x + z) % 5 == 0:
                            w.set(x, lv + 2, z, 'lantern')
                    else:
                        w.set(x, lv + 1, z, 'oak_fence')   # gate gap closed by fence (open it in game)
        for (x, z) in ((cx - 4, bz - 11), (cx - 3, bz - 11), (cx - 4, bz - 10)):
            w.set(x, lv + 1, z, 'hay_block')
        for x in range(cx + 2, cx + 5):                     # water trough
            w.set(x, lv + 1, bz - 3, 'cauldron')
    # the barn: gabled, red terracotta roof, big doors
    x0, x1, z0, z1 = bx - 8, bx + 8, bz + 3, bz + 13
    w.walls(x0, lv + 1, z0, x1, lv + 7, z1, 'stripped_acacia_log')
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            w.set(x, lv, z, 'spruce_planks')
            if (x in (x0, x1) or z in (z0, z1)) and (x - x0) % 4 and (z - z0) % 5:
                for y in range(lv + 2, lv + 7):
                    w.set(x, y, z, 'orange_terracotta' if y % 2 else 'red_terracotta')
    for x in range(bx - 2, bx + 3):
        for y in range(lv + 1, lv + 6):
            w.set(x, y, z0, AIR)
    w.gable_roof(x0 - 1, lv + 8, z0 - 1, x1 + 1, z1 + 1, ROOF, along='x', trim=TRIM)
    for x in range(bx - 1, bx + 2):
        for z in range(bz + 5, bz + 8):
            w.set(x, lv + 1, z, 'hay_block')
            w.set(x, lv + 2, z, 'hay_block')
    # chicken coop
    for x in range(bx + 10, bx + 14):
        for z in range(bz + 4, bz + 8):
            for y in range(lv + 1, lv + 4):
                w.set(x, y, z, 'oak_planks' if max(abs(x - bx - 11.5), abs(z - bz - 5.5)) > 1 else AIR)
            w.set(x, lv + 4, z, ROOF2)
    return lv + 14


def column_top(w, site, x, z, below=319):
    for y in range(below, site.g(x, z), -1):
        n = w.b.get((x, y, z))
        if n and not any(k in n for k in ('lantern', 'wall', 'fence', 'leaves', 'vine', 'carpet', 'flower', 'grass', 'air')):
            return y
    return site.g(x, z)


def crops_ramp(w, site):
    """The crop yard's ledge stands ~9 above the street that runs past its north-west
    corner. A 3-wide ramp cut eastwards into the ledge joins them."""
    x0, z0 = CX + 55, CZ + 43          # street foot of the ramp (feet at 184)
    for i in range(10):
        x, feet = x0 + i, 184 + i
        for dz in (-1, 0, 1):
            z = z0 + dz
            for y in range(feet - 6, feet - 1):
                if (x, y, z) not in w.b:
                    w.set(x, y, z, 'cut_sandstone')
            w.set(x, feet - 1, z, 'smooth_sandstone_stairs[facing=east,half=bottom]')
            for y in range(feet, feet + 4):
                w.keep_open(x, y, z)
        for dz in (-2, 2):                 # low parapet wall either side
            w.set(x, feet, z0 + dz, 'sandstone_wall')
    w.set(x0 + 4, 189, z0 - 2, 'lantern')
    w.set(x0 + 4, 189, z0 + 2, 'lantern')


def district_stairs(w, site):
    """A 5-wide stairway out of the middle of each side of every farm yard, climbing or descending one block per block
    until it meets the street or ground outside, so every yard can be walked into."""
    h = DISTRICT_HALF
    for (cx, cz, kind) in DISTRICTS:
        lv = site.median(cx - h, cz - h, cx + h, cz + h)
        for (nx, nz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ax, az = abs(nz), abs(nx)
            y = lv
            for t in range(h + 1, h + 60):
                x0, z0 = cx + nx * t, cz + nz * t
                if not (RX0 + WALL_T + 1 <= x0 <= RX1 - WALL_T - 1 and RZ0 + WALL_T + 1 <= z0 <= RZ1 - WALL_T - 1):
                    break
                ground = column_top(w, site, x0, z0, y + 25)
                if ground == y:
                    break                                   # met the street
                y += 1 if ground > y else -1
                for u in range(-2, 3):
                    x, z = x0 + ax * u, z0 + az * u
                    foundation(w, site, x, z, y)
                    w.set(x, y, z, TRIM if abs(u) == 2 else BAND)
                    for yy in range(y + 1, y + 5):
                        if abs(u) < 2:
                            w.keep_open(x, yy, z)
                        else:
                            w.set(x, yy, z, AIR)
                    site.clear(x, z, y + 1)
                    if abs(u) == 2:
                        w.set(x, y + 1, z, 'sandstone_wall')
                        if t % 4 == 0:
                            w.set(x, y + 2, z, 'lantern')


def districts(w, site):
    out = {}
    for (dx, dz, kind) in DISTRICTS:
        top = {'iron': iron_farm, 'trade': trading_hall, 'crops': crop_fields, 'barns': barns}[kind](w, site, dx, dz)
        out[kind] = (dx, top, dz)
    return out


def market_stall(w, x0, z0, x1, z1, lv, seed):
    """Little market stalls with striped awnings, crates and goods — mixed into the city between houses."""
    cols = [('red_wool', 'white_wool'), ('orange_wool', 'white_wool'), ('yellow_wool', 'white_wool')]
    goods = ['melon', 'pumpkin', 'hay_block', 'barrel', 'composter', 'carved_pumpkin']
    for sx in range(x0, x1 - 1, 4):
        for (dx, dz) in ((0, 0), (2, 0), (0, 2), (2, 2)):
            for y in range(lv + 1, lv + 4):
                w.set(sx + dx, y, z0 + dz, 'spruce_fence' if False else 'stripped_acacia_log')
        a, b = cols[(seed + sx) % 3]
        for dx in range(-1, 4):
            for dz in range(-1, 4):
                w.set(sx + dx, lv + 4, z0 + dz, a if (dx + 10) % 2 else b)
        w.set(sx + 1, lv + 1, z0 + 1, goods[(seed + sx) % len(goods)])
        w.set(sx + 1, lv + 1, z0 + 2, 'barrel')


def well(w, cx, cz, lv):
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            edge = max(abs(x - cx), abs(z - cz)) == 2
            w.set(x, lv + 1, z, TRIM2 if edge else 'water')
            w.set(x, lv, z, BASE if edge else 'water')
    for (dx, dz) in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in range(lv + 2, lv + 5):
            w.set(cx + dx, y, cz + dz, 'stripped_acacia_log')
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            w.set(x, lv + 5, z, ROOF if max(abs(x - cx), abs(z - cz)) == 2 else ROOF2)
    w.set(cx, lv + 6, cz, GOLD)
    w.set(cx, lv + 4, cz, 'iron_chain')
    w.set(cx, lv + 3, cz, 'lantern')


def palace(w, site):
    smooth_ground(site)
    gate_list = GATES
    out = {}
    corner_tops = ring_wall(w, site, [(gx, gz) for (gx, gz, _) in gate_list])
    for name, (gx, gz, nrm) in zip(('north', 'south', 'west', 'east'), gate_list):
        G, t = gate(w, site, gx, gz, nrm)
        out[name] = (gx, t, gz)
    avenues(w, site, gate_list)

    def skip(x, z, m=0):
        return (math.hypot(x - CX, z - CZ) <= 72 + m or in_district(x, z, m) or abs(x - CX) <= 11 + m or abs(z - CZ) <= 11 + m
                or not (RX0 + WALL_T + 2 + m <= x <= RX1 - WALL_T - 2 - m and RZ0 + WALL_T + 2 + m <= z <= RZ1 - WALL_T - 2 - m))
    terraces(w, site, RX0 + WALL_T + 2, RZ0 + WALL_T + 2, RX1 - WALL_T - 2, RZ1 - WALL_T - 2, cell=10, skip=skip, city=True)
    for (gx, gz, nrm) in gate_list:
        gate_statues(w, site, gx, gz, nrm)
    out.update(districts(w, site))
    out.update(centrepiece(w, site))
    out.update(centre_extras(w, site))
    more_statues(w, site)

    def skip_out(x, z, m=0):                          # the outer town: between the great wall and the outer wall
        inside = (RX0 - 3 - m <= x <= RX1 + 3 + m and RZ0 - 3 - m <= z <= RZ1 + 3 + m)
        beyond = not (RX0 - 26 + m <= x <= RX1 + 26 - m and z <= RZ1 + 26 - m)
        return inside or beyond or z < RZ0 + 6 or abs(x - CX) <= 11 + m or abs(z - CZ) <= 11 + m
    terraces(w, site, RX0 - 26, RZ0 + 6, RX1 + 26, RZ1 + 26, cell=10, skip=skip_out, city=True)
    outer_wall(w, site, [(gx, gz) for (gx, gz, _) in gate_list])
    WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    for (x, z) in ((RX0, RZ0), (RX1, RZ0), (RX0, RZ1), (RX1, RZ1)):
        dx, dz = (CX - x), (CZ - z)
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        a = (x + ux * 12, min(site.sg(x, z) + WALL_H, 292), z + uz * 12)
        b = (CX - ux * 50, WL + 24, CZ - uz * 50)
        aqueduct(w, site, (int(a[0]), int(a[1]), int(a[2])), (int(b[0]), int(b[1]), int(b[2])))
    out['aqueduct'] = (int(CX - 0.7 * 110), WL + 30, int(CZ - 0.7 * 110))
    district_stairs(w, site)
    crops_ramp(w, site)
    keep_floors(w, site)                       # interiors and farms last, so nothing built later can overwrite them
    out.update(chapel_farms(w, site))
    out['corner'] = (RX1, corner_tops[(RX1, RZ0)], RZ0)
    return out


# ---------------------------------------------------------------- terrain fit and rendering
def light_pass(allv, w, site):
    """Light every roofed floor a mob could spawn on (block light 0), except the XP farm's dark room.
    Rooms a player can walk into get real lanterns against a wall; sealed hollows inside walls and
    roofs get the invisible light block. Repeats until nothing is dark."""
    from checks import Grid
    WLc = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    T2c = WLc + 18
    xp = (CX + 30, CZ + 30)

    def in_xp(x, y, z):
        return abs(x - xp[0]) <= 4 and abs(z - xp[1]) <= 4 and T2c - 1 <= y <= T2c + 3

    box = (RX0 - 40, 140, RZ0 - 40, RX1 + 40, 319, RZ1 + 40)
    sx, sz = CX, RZ0 - 20
    sy = max(y for (x, y, z) in allv if x == sx and z == sz) + 1
    placed = {'lantern': 0, 'light': 0}
    for it in range(8):
        g = Grid(allv, box)
        dark = g.dark_spawn_spots(in_xp)
        print(f'  light pass {it}: {len(dark)} dark spots')
        if not dark:
            break
        seen = g.reachable((sx, sy, sz)) if it == 0 else seen
        P = g.passable
        cells = {}
        reach_r, seal_r = 9, 6

        def covered(x, y, z, r):
            for cx in range((x - r) // 8, (x + r) // 8 + 1):
                for cz in range((z - r) // 8, (z + r) // 8 + 1):
                    for (px, py, pz) in cells.get((cx, cz), ()):
                        if abs(px - x) + abs(py - y) + abs(pz - z) <= r:
                            return True
            return False

        for (x, y, z) in sorted(dark, key=lambda c: (c[1], c[0], c[2])):
            i, j, k = x - g.x0, y - g.y0, z - g.z0
            walk = 0 <= i < g.shape[0] and bool(seen[i, j, k]) if it == 0 else bool(seen[i, j, k])
            if covered(x, y, z, reach_r if walk else seal_r):
                continue
            here = allv.get((x, y, z))
            wet = here is not None and 'water' in here
            name = 'minecraft:light[level=15,waterlogged=%s]' % ('true' if wet else 'false')
            if walk and not wet and (x, y, z) not in w.reserved:
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ni, nk, oi, ok_ = i + dx, k + dz, i - dx, k - dz
                    if not (0 < ni < g.shape[0] - 1 and 0 < nk < g.shape[2] - 1 and 0 < oi < g.shape[0] - 1 and 0 < ok_ < g.shape[2] - 1):
                        continue
                    side = [P[i + dz, j, k + dx], P[i - dz, j, k - dx]]
                    if not P[ni, j, nk] and not P[ni, j + 1, nk] and P[oi, j, ok_] and P[oi, j + 1, ok_] and all(side):
                        name = 'minecraft:lantern[hanging=false]'
                        break
            allv[(x, y, z)] = name
            w.b[(x, y, z)] = name
            w.carved.discard((x, y, z))
            placed['lantern' if 'lantern' in name else 'light'] += 1
            cells.setdefault((x // 8, z // 8), []).append((x, y, z))
    print('  lights placed', placed)
    return placed


def seal_water(allv, w, site):
    """Last pass: every still-water source with an open side (air, or something water washes away) gets that side
    closed with trim, so no pool, channel or well spills once the game starts running its water. Farm streams
    that are meant to flow are left alone. A source beside a cell that must stay open becomes trim instead."""
    from checks import kind
    HOLD = ('sign', 'door', 'gate', 'trapdoor', 'light', 'ladder', 'water')

    def is_open(c):
        n = allv.get(c)
        if n is None:
            return c[1] > site.g(c[0], c[2])
        base = n.split(':')[1].split('[')[0]
        return kind(n)[0] and not any(h in base for h in HOLD)

    sealed = dried = 0
    for c in [c for c, v in allv.items() if v == 'minecraft:water' and c not in w.flow_ok]:
        x, y, z = c
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + dx, y, z + dz)
            if not is_open(nb):
                continue
            if nb in w.reserved:
                allv[c] = w.b[c] = 'minecraft:' + TRIM
                dried += 1
                break
            allv[nb] = w.b[nb] = 'minecraft:' + TRIM
            w.carved.discard(nb)
            sealed += 1
        below = (x, y - 1, z)
        if allv.get(c) == 'minecraft:water' and is_open(below):
            allv[below] = w.b[below] = 'minecraft:' + TRIM
            sealed += 1
    print('  water sealed', sealed, 'dried', dried)


def compose(H, N, hx0, hz0, floor_cut=140, light=True):
    site = Site(H, hx0, hz0)
    w = World()
    tops = palace(w, site)
    print('facade detail', facade_detail(w, site))
    print('shaped blocks added', shape_pass(w, site))
    weather(w, site)
    restyle(w)
    # keep every waterfall's falling column clear to the pool at its foot (decoration may have landed in it)
    for (x, y, z) in sorted([c for c, v in w.b.items() if v == 'minecraft:water[level=8]'], key=lambda c: -c[1]):
        yy = y - 1
        while yy > y - 40:
            below = w.b.get((x, yy, z))
            if below is not None and below.split('[')[0] == 'minecraft:water':
                break
            if below is None and yy <= site.g(x, z):
                w.set(x, yy, z, 'water')                 # reached the ground: a pool
                break
            w.set(x, yy, z, 'water[level=8]')
            yy -= 1
    for c in w.reserved:                      # doors, shafts, booths and stairwells stay open
        w.b.pop(c, None)
        w.carved.add(c)
    terrain = realterrain.voxels(H, N, hx0, hz0, step_floor=floor_cut)
    terrain = {k: v for k, v in terrain.items() if k[1] < site.cut.get((k[0], k[2]), 10 ** 6) and k not in w.carved}
    terrain.update(w.b)
    seal_water(terrain, w, site)
    if light:
        light_pass(terrain, w, site)
    golem_guard(terrain, w)
    return terrain, w, site, tops


NO_GOLEM_FLOOR = ('glass', 'glowstone', 'sea_lantern', 'leaves', 'light', 'water', 'lava', 'carpet', 'sign', 'torch',
                  'flower', 'poppy', 'dandelion', 'rail', 'button', 'pressure_plate', 'lantern', 'vine', 'iron_chain')


def golem_guard(allv, w):
    """Iron golems summoned by a module's villagers can appear on any block with collision within 8 blocks sideways
    and 6 up or down of them. Every such spot outside the kill rooms (ledges, cornices, the roof) gets an invisible
    light block (level 0) on top: not air, so no golem can spawn there."""
    def empty(c):
        v = allv.get(c)
        return v is None or c in w.carved and v is None
    placed = 0
    for (x0, x1, z0, z1, y0, y1) in getattr(w, 'golem_zones', []):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                for y in range(y0, y1 + 1):
                    v = allv.get((x, y, z))
                    if v is None or any(k in v for k in NO_GOLEM_FLOOR):
                        continue
                    if empty((x, y + 1, z)) and empty((x, y + 2, z)) and empty((x, y + 3, z)):
                        name = 'minecraft:light[level=0]'
                        w.set(x, y + 1, z, name)
                        allv[(x, y + 1, z)] = name
                        placed += 1
    print('  golem guard: blocked', placed, 'stray golem spawn spots')
    return placed


def turn(blocks, labels, cx=CX, cz=CZ):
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
    print('palace blocks', len(w.b), 'over limit', getattr(w, 'over', 0), 'max y', max(k[1] for k in w.b), {k: v[1] for k, v in t.items()})
    sky = ((120, 170, 225), (235, 205, 170))
    lab = [(*t['dome'], 'Sunhaven', 200, -60), (1000, site.g(1000, -400), -400, 'Jungle village', -220, -40)]
    b, lab = turn(allv, lab)
    render(b, S + '/renders/valley_castle_wide.png', 'Sunhaven: the walled valley', labels=lab, bg=sky,
           subtitle='Seen from the village side (north). Real terrain; the wall rides the ground right round the valley')
    close = {k: v for k, v in allv.items() if RX0 - 34 <= k[0] <= RX1 + 34 and RZ0 - 24 <= k[2] <= RZ1 + 36 and k[1] >= 165}
    lab = [(*t['dome'], f"Great dome (top Y {t['dome'][1]})", -360, -40),
           (*t['minaret'], 'Minarets', 170, -50),
           (*t['north'], 'North gate (to the village)', -420, 40),
           (*t['west'], 'West gate', 150, -60), (*t['east'], 'East gate', -260, -70),
           (*t['south'], 'South gate', 110, -40),
           (*t['falls'], 'Waterfalls from the tiers', 330, 260),
           (*t['lake'], 'Lake, bridges + grand stairs', -460, 200),
           (*t['iron'], 'Iron farm', 120, 60)]
    b, lab = turn(close, lab)
    render(b, S + '/renders/valley_castle_close.png', 'Sunhaven: close-up', labels=lab, bg=sky, size=2600,
           subtitle='The wall climbs both mountains, with the east and west gates on the peaks; a city, farms, aqueducts and the great dome in the middle')
    street = {k: v for k, v in allv.items() if CX - 75 <= k[0] <= CX + 75 and RZ0 - 26 <= k[2] <= CZ + 26 and k[1] >= 170}
    lab = [(*t['north'], 'North gate', -300, 60), (*t['dome'], 'Great dome', 200, -40)]
    b, lab = turn(street, lab)
    render(b, S + '/renders/valley_castle_street.png', 'Sunhaven: the north quarter', labels=lab, bg=sky, size=2600,
           subtitle='Closer in: the north gate, the city terraces with their arcaded foundations, and the lake island')
    gate_zoom = {k: v for k, v in allv.items() if CX - 45 <= k[0] <= CX + 45 and RZ0 - 26 <= k[2] <= RZ0 + 40 and k[1] >= 176}
    b, lab = turn(gate_zoom, [])
    render(b, S + '/renders/valley_castle_gate_zoom.png', 'Sunhaven: the north gate up close', labels=lab, bg=sky, size=2600,
           subtitle='Stair cornices, stepped plinths, wall-post ribs, slab string courses, recessed arched windows, tiered towers')
    # cutaway of the keep's floors and of the XP farm chapel
    WLc = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
    Pk = WLc + 27
    keep = {k: v for k, v in w.b.items() if math.hypot(k[0] - CX, k[2] - CZ) <= 25.5 and k[2] <= CZ and Pk - 1 <= k[1] <= Pk + 58}
    render(keep, S + '/renders/keep_cutaway.png', 'Sunhaven keep: five floors inside the great drum',
           labels=[(CX - 26, Pk + 6, CZ, 'Storage vault', 330, 0), (CX - 26, Pk + 20, CZ, 'Smelting hall', 330, 0),
                   (CX - 26, Pk + 32, CZ, 'Enchanting library', 330, 0), (CX - 26, Pk + 43, CZ, 'Brewery', 330, 0),
                   (CX - 26, Pk + 53, CZ, 'Royal bedchamber', 330, 0)],
           size=1500, subtitle='Cut open through the middle; a spiral stair climbs the wall through every floor')
    for name, (x, y, z) in t.items():
        if not name.startswith('chapel_'):
            continue
        cut = {k: v for k, v in w.b.items() if abs(k[0] - x) <= 16 and z - 6 <= k[2] <= z and WLc - 1 <= k[1] <= y + 6}
        render(cut, S + f'/renders/{name}.png', 'Sunhaven: ' + name.replace('_', ' '), size=1000, subtitle='Cut open through the middle')
