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
            w.set(mx, lv + 4, mz, 'water')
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
RX0, RX1, RZ0, RZ1 = 962, 1140, -300, -122       # the outer face of the curtain wall
CZ = -211                                         # the centre of the valley (x is CX)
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
            top = site.sg(x, z) + WALL_H
            for t in range(WALL_T):                       # t = 0 is the outer face, inward from there
                xx, zz = x - nx * t, z - nz * t
                for y in range(site.g(xx, zz) - 2, top + 1):
                    w.set(xx, y, zz, WALL)
                site.clear(xx, zz, top + 1)
                w.set(xx, top, zz, TRIM if (xx + zz) % 2 else BAND)      # the wall-walk
            for y in range(top - WALL_H, top):                           # outer face carving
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

    G = int(round(np.mean([site.sg(*at(u, v)) for u in range(-20, 21, 5) for v in range(-6, 7, 3)])))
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
        w.set(x, G + 25, z, 'chain')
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
    tiers = [(32.5, WL + 7), (25.5, WL + 14), (18.5, WL + 21)]
    R_LAKE, R_RIM = 46.5, 49.5

    def tier_top(d):
        t = None
        for r, top in tiers:
            if d <= r:
                t = top
        return t

    for x in range(CX - 50, CX + 51):
        for z in range(CZ - 50, CZ + 51):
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
    for base_ang in (45, 135, 225, 315):
        for off in (-12, 12):
            ang = math.radians(base_ang + off)
            for r, top in tiers[:2]:
                lower = WL if r == tiers[0][0] else tiers[0][1]
                for s in (-1, 0, 1):
                    x = CX + int(round((r + 1) * math.cos(ang) - s * math.sin(ang)))
                    z = CZ + int(round((r + 1) * math.sin(ang) + s * math.cos(ang)))
                    for y in range(lower + 1, top + 1):
                        w.set(x, y, z, 'water')
                    for dr in range(1, 5):                              # the channel feeding it
                        xx = CX + int(round((r - dr) * math.cos(ang) - s * math.sin(ang)))
                        zz = CZ + int(round((r - dr) * math.sin(ang) + s * math.cos(ang)))
                        w.set(xx, top, zz, 'water')
                        w.set(xx, top + 1, zz, AIR)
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
        x = CX + int(round(29 * math.cos(math.radians(a))))
        z = CZ + int(round(29 * math.sin(math.radians(a))))
        y0, y1 = tiers[0][1] + 1, WL + 104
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
        for by in (WL + 30, WL + 52, WL + 74, WL + 94):                                    # balconies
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
        x = CX + int(round(21.5 * math.cos(math.radians(a))))
        z = CZ + int(round(21.5 * math.sin(math.radians(a))))
        drum(w, x, z, tiers[1][1] + 1, tiers[1][1] + 7, 3)
        dome(w, x, tiers[1][1] + 8, z, 3)
    # the palace on top: a colonnade ring, a tall drum with doors on the axes, and the great dome
    P = tiers[2][1]
    n = int(2 * math.pi * 16.5)
    for k in range(n):
        ang = 2 * math.pi * k / n
        x, z = CX + int(round(16.5 * math.cos(ang))), CZ + int(round(16.5 * math.sin(ang)))
        if k % 3 == 0:
            for y in range(P + 1, P + 13):
                w.set(x, y, z, TRIM2)
        w.set(x, P + 13, z, TRIM)
        w.set(x, P + 14, z, 'sandstone_wall' if k % 3 else GOLD)
    for x in range(CX - 17, CX + 18):
        for z in range(CZ - 17, CZ + 18):
            if 12.5 < math.hypot(x - CX, z - CZ) <= 16.5:
                w.set(x, P + 13, z, ROOF2)
    drum(w, CX, CZ, P + 1, P + 56, 12)
    for y in range(P + 9, P + 56, 7):
        for x in range(CX - 13, CX + 14):
            for z in range(CZ - 13, CZ + 14):
                if 11.4 < math.hypot(x - CX, z - CZ) <= 12.5:
                    w.set(x, y, z, BAND)
    for (dx, dz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):                 # doors
        ax, az = abs(dz), abs(dx)
        for u in range(-3, 4):
            for y in range(P + 1, P + 11):
                if y < P + 8 or math.hypot(u, y - (P + 7)) <= 3.4:
                    for t in (11, 12, 13):
                        w.set(CX + dx * t + ax * u, y, CZ + dz * t + az * u, AIR)
                elif math.hypot(u, y - (P + 7)) <= 4.6:
                    w.set(CX + dx * 13 + ax * u, y, CZ + dz * 13 + az * u, GOLD if u == 0 else TRIM)
    for x in range(CX - 15, CX + 16):                               # a gold-railed gallery round the top of the drum
        for z in range(CZ - 15, CZ + 16):
            d = math.hypot(x - CX, z - CZ)
            if 12.4 < d <= 14.5:
                w.set(x, P + 57, z, TRIM)
                if d > 13.5:
                    w.set(x, P + 58, z, GOLD if int(math.degrees(math.atan2(z - CZ, x - CX))) % 15 < 3 else 'sandstone_wall')
    top = dome(w, CX, P + 57, CZ, 17)
    for k in range(4):
        w.set(CX, top + 1 + k, CZ, GOLD)
    w.set(CX, top + 5, CZ, 'end_rod')
    w.set(CX, top + 6, CZ, 'end_rod')
    return {'dome': (CX, top + 6, CZ), 'minaret': (CX + 21, max(mtops), CZ - 21), 'lake': (CX - 40, WL, CZ - 8),
            'falls': (CX - int(33 * math.cos(math.radians(33))), tiers[0][1], CZ - int(33 * math.sin(math.radians(33))))}


def avenues(w, site, gates):
    """Paved avenues from each gate to the lake, following the ground, lined with lanterns, acacias and obelisks."""
    for (gx, gz, (nx, nz)) in gates:
        ax, az = abs(nz), abs(nx)
        t0 = 13
        for t in range(t0, 200):
            x, z = gx - nx * t, gz - nz * t
            if math.hypot(x - CX, z - CZ) <= 49.5:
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
            if math.hypot(x - CX, z - CZ) > 60 and t > 16:               # a colonnade along each side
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


def statue(w, site, bx, bz, nx, nz):
    """A colossal robed guardian (about 45 blocks tall) on a carved pedestal, facing out along (nx, nz), holding a
    gold-crowned staff with a glowing orb; red cape, gold belt, gold crown."""
    ax, az = abs(nz), abs(nx)

    def at(u, v):
        return bx + u * ax + v * nx, bz + u * az + v * nz

    base = max(site.g(*at(u, v)) for u in (-4, 0, 4) for v in (-4, 0, 4))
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
    tiers = [(32.5, WL + 7), (25.5, WL + 14), (18.5, WL + 21)]
    P = tiers[2][1]
    for a in (45, 135, 225, 315):                        # flying buttresses
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for level, (r0, r1, y0, y1) in enumerate(((25.6, 13.4, WL + 44, P + 30), (25.6, 13.4, WL + 66, P + 46), (25.6, 13.4, WL + 86, P + 56))):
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
        x = CX + int(round(29 * math.cos(math.radians(a))))
        z = CZ + int(round(29 * math.sin(math.radians(a))))
        y = tiers[0][1]
        for (dx, dz) in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            for k in range(1, 6):
                w.set(x + dx, y + k, z + dz, TRIM2)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                w.set(x + dx, y + 6, z + dz, TRIM if abs(dx) == 3 or abs(dz) == 3 else BAND)
        drum(w, x, z, y + 7, y + 8, 2)
        dome(w, x, y + 9, z, 2, lantern=False)
        w.set(x, y + 1, z, 'water')
        w.set(x, y + 4, z, 'lantern')
    for r, top in tiers:                                 # hanging gardens over the tier edges
        n = int(2 * math.pi * (r + 1))
        for k in range(n):
            ang = 2 * math.pi * k / n
            x, z = CX + int(round((r + 1) * math.cos(ang))), CZ + int(round((r + 1) * math.sin(ang)))
            if w.get(x, top, z) is not None or _h(x, top, z) < 0.35:
                continue
            length = 2 + int(_h(x, 0, z, 1) * 5)
            for dy in range(length):
                if w.get(x, top - dy, z) is None:
                    w.set(x, top - dy, z, ('azalea_leaves', 'flowering_azalea_leaves', 'vine')[int(_h(x, dy, z, 2) * 3)])
    for x in range(CX - 47, CX + 48):                    # lily pads
        for z in range(CZ - 47, CZ + 48):
            if w.get(x, WL, z) == 'minecraft:water' and w.get(x, WL + 1, z) is None and _h(x, WL, z, 3) < 0.05:
                w.set(x, WL + 1, z, 'lily_pad')
    for k in range(48):                                  # obelisks round the promenade
        a = 2 * math.pi * k / 48
        if min(abs(math.degrees(a) % 90 - d) for d in (0, 90)) < 9:
            continue
        x, z = CX + int(round(48 * math.cos(a))), CZ + int(round(48 * math.sin(a)))
        for y in range(WL + 3, WL + 9):
            w.set(x, y, z, TRIM2)
        w.set(x, WL + 9, z, GOLD)
        w.set(x, WL + 10, z, 'lantern')
    return {}


def weather(w, site):
    """Break up every big surface the way a builder would: walls mix several red stones, darker and more weathered
    near the ground; roofs, domes, trim and paving get their own small mixes."""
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
        arch_floor[(dx, dz)] = site.sg(CX + dx * 53, CZ + dz * 53)
    for x in range(CX - 56, CX + 57):
        for z in range(CZ - 56, CZ + 57):
            d = math.hypot(x - CX, z - CZ)
            if not 51.5 < d <= 55.5:
                continue
            for y in range(site.g(x, z) - 1, top + 1):
                w.set(x, y, z, WALL)
            site.clear(x, z, top + 1)
            w.set(x, top, z, TRIM if (x + z) % 2 else BAND)
            if d > 54.6:
                for y in range(site.g(x, z), top):
                    if (top - y) % 5 == 0:
                        w.set(x, y, z, BAND)
                w.set(x, top + 1, z, TRIM2 if (x + z) % 2 == 0 else AIR)
            elif d <= 52.5:
                w.set(x, top + 1, z, 'sandstone_wall')
    for (dx, dz), fl in arch_floor.items():              # gates on the avenues
        ax, az = abs(dz), abs(dx)
        for t in range(50, 58):
            for u in range(-7, 8):
                x, z = CX + dx * t + ax * u, CZ + dz * t + az * u
                for y in range(fl + 1, fl + 13):
                    inside = abs(u) <= 5 and (y <= fl + 8 or math.hypot(u, y - (fl + 8)) <= 5.4)
                    frame = not inside and abs(u) <= 7 and (y <= fl + 8 and abs(u) >= 6 or math.hypot(u, y - (fl + 8)) <= 7.2)
                    if inside:
                        w.set(x, y, z, AIR)
                    elif frame and t in (51, 56):
                        w.set(x, y, z, GOLD if u == 0 else (ACCENT if (u + y) % 3 == 0 else TRIM))
        x, z = CX + dx * 57, CZ + dz * 57
        banner(w, x + ax * 9, top - 1, z + az * 9, 9)
        banner(w, x - ax * 9, top - 1, z - az * 9, 9)
    tops = []
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = CX + int(round(53.5 * math.cos(a))), CZ + int(round(53.5 * math.sin(a)))
        tops.append(round_tower(w, site, x, z, 4, top - min(site.g(x + p, z + q) for p in (-4, 4) for q in (-4, 4)) + 10, roof_dome=k % 2 == 0))
    return max(tops)


def aqueduct(w, site, a, b):
    """A two-tier Roman aqueduct from a=(x, y, z) to b=(x, y, z): big lower arches, twice as many small upper
    arches, a water channel on top, ending in a waterfall."""
    (xa, ya, za), (xb, yb, zb) = a, b
    n = int(max(abs(xb - xa), abs(zb - za)))
    ux, uz = (xb - xa) / n, (zb - za) / n
    px, pz = -uz, ux
    for i in range(n + 1):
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
    for s in (-1, 0, 1):                                 # the waterfall at the end
        x, z = int(round(xb + px * s)), int(round(zb + pz * s))
        for y in range(yb - 30, yb):
            if w.get(x, y, z) is None:
                w.set(x, y, z, 'water')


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
        return (math.hypot(x - CX, z - CZ) <= 57 + m or abs(x - CX) <= 11 + m or abs(z - CZ) <= 11 + m
                or not (RX0 + WALL_T + 2 + m <= x <= RX1 - WALL_T - 2 - m and RZ0 + WALL_T + 2 + m <= z <= RZ1 - WALL_T - 2 - m))
    terraces(w, site, RX0 + WALL_T + 2, RZ0 + WALL_T + 2, RX1 - WALL_T - 2, RZ1 - WALL_T - 2, cell=10, skip=skip, city=True)
    for (gx, gz, nrm) in gate_list:
        gate_statues(w, site, gx, gz, nrm)
    out.update(centrepiece(w, site))
    out.update(centre_extras(w, site))
    out['inner'] = (CX, inner_ring(w, site), CZ - 54)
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
        a = (x + ux * 12, site.sg(x, z) + WALL_H, z + uz * 12)
        b = (CX - ux * 45, WL + 19, CZ - uz * 45)
        aqueduct(w, site, (int(a[0]), int(a[1]), int(a[2])), (int(b[0]), int(b[1]), int(b[2])))
    out['aqueduct'] = (int(CX - 0.7 * 70), WL + 22, int(CZ - 0.7 * 70))
    out['corner'] = (RX1, corner_tops[(RX1, RZ0)], RZ0)
    return out


# ---------------------------------------------------------------- terrain fit and rendering
def compose(H, N, hx0, hz0, floor_cut=140):
    site = Site(H, hx0, hz0)
    w = World()
    tops = palace(w, site)
    weather(w, site)
    terrain = realterrain.voxels(H, N, hx0, hz0, step_floor=floor_cut)
    terrain = {k: v for k, v in terrain.items() if k[1] < site.cut.get((k[0], k[2]), 10 ** 6)}
    terrain.update(w.b)
    return terrain, w, site, tops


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
    print('palace blocks', len(w.b), {k: v[1] for k, v in t.items()})
    sky = ((120, 170, 225), (235, 205, 170))
    lab = [(*t['dome'], 'Sunhaven', 200, -60), (1000, site.g(1000, -400), -400, 'Jungle village', -220, -40)]
    b, lab = turn(allv, lab)
    render(b, S + '/renders/valley_castle_wide.png', 'Sunhaven: the walled valley', labels=lab, bg=sky,
           subtitle='Seen from the village side (north). Real terrain; the wall rides the ground right round the valley')
    close = {k: v for k, v in allv.items() if RX0 - 36 <= k[0] <= RX1 + 36 and RZ0 - 24 <= k[2] <= RZ1 + 36 and k[1] >= 165}
    lab = [(*t['dome'], f"Great dome (top Y {t['dome'][1]})", -360, -40),
           (*t['minaret'], 'Minarets', 170, -50),
           (*t['north'], 'North gate (to the village)', -420, 40),
           (*t['west'], 'West gate', 150, -60), (*t['east'], 'East gate', -260, -70),
           (*t['south'], 'South gate', 110, -40),
           (*t['falls'], 'Waterfalls from the tiers', 330, 260),
           (*t['lake'], 'Lake, bridges + grand stairs', -460, 200)]
    b, lab = turn(close, lab)
    render(b, S + '/renders/valley_castle_close.png', 'Sunhaven: close-up', labels=lab, bg=sky, size=2600,
           subtitle='A 32-high wall with four giant gates and guardian statues, a city inside, aqueducts, and the lake island with its great dome')
