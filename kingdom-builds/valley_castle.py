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


def terraces(w, site, x0, z0, x1, z1, cell=10, skip=()):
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
WALL_H = 26
WALL_T = 6
GATE_HALF = 34                                    # gatehouse + its towers take this much of the wall either side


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
        for i in range(22, len(cells) - 10, 45):                         # wall towers
            x, z = cells[i]
            if any(abs(x - gx) + abs(z - gz) <= GATE_HALF + 8 for (gx, gz) in gates):
                continue
            round_tower(w, site, x - nx * 2, z - nz * 2, 5, site.sg(x, z) - min(site.g(x + a, z + b) for a in (-5, 0, 5) for b in (-5, 0, 5)) + WALL_H + 10, roof_dome=(i // 45) % 2 == 0)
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
        y0, y1 = tiers[0][1] + 1, WL + 84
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
        for by in (WL + 30, WL + 52, WL + 72):                                    # balconies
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
    drum(w, CX, CZ, P + 1, P + 40, 12)
    for y in range(P + 9, P + 40, 7):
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
                w.set(x, P + 41, z, TRIM)
                if d > 13.5:
                    w.set(x, P + 42, z, GOLD if int(math.degrees(math.atan2(z - CZ, x - CX))) % 15 < 3 else 'sandstone_wall')
    top = dome(w, CX, P + 41, CZ, 16)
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
            if t % 12 == 3:
                for u in (-10, 10):
                    tree(w, x + ax * u, site.g(x + ax * u, z + az * u) + 1, z + az * u)


def palace(w, site):
    smooth_ground(site)
    gate_list = [(CX, RZ0, (0, -1)), (CX, RZ1, (0, 1)), (RX0, CZ, (-1, 0)), (RX1, CZ, (1, 0))]
    out = {}
    corner_tops = ring_wall(w, site, [(gx, gz) for (gx, gz, _) in gate_list])
    for name, (gx, gz, nrm) in zip(('north', 'south', 'west', 'east'), gate_list):
        G, t = gate(w, site, gx, gz, nrm)
        out[name] = (gx, t, gz)
    avenues(w, site, gate_list)

    def skip(x, z, m=0):
        return (math.hypot(x - CX, z - CZ) <= 51 + m or abs(x - CX) <= 11 + m or abs(z - CZ) <= 11 + m
                or not (RX0 + WALL_T + 2 + m <= x <= RX1 - WALL_T - 2 - m and RZ0 + WALL_T + 2 + m <= z <= RZ1 - WALL_T - 2 - m))
    terraces(w, site, RX0 + WALL_T + 2, RZ0 + WALL_T + 2, RX1 - WALL_T - 2, RZ1 - WALL_T - 2, cell=10, skip=skip)
    out.update(centrepiece(w, site))
    out['corner'] = (RX1, corner_tops[(RX1, RZ0)], RZ0)
    return out


# ---------------------------------------------------------------- terrain fit and rendering
def compose(H, N, hx0, hz0, floor_cut=140):
    site = Site(H, hx0, hz0)
    w = World()
    tops = palace(w, site)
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
    close = {k: v for k, v in allv.items() if RX0 - 14 <= k[0] <= RX1 + 14 and RZ0 - 22 <= k[2] <= RZ1 + 14 and k[1] >= 165}
    lab = [(*t['dome'], f"Great dome (top Y {t['dome'][1]})", -360, -40),
           (*t['minaret'], 'Minarets', 170, -50),
           (*t['north'], 'North gate (to the village)', -420, 40),
           (*t['west'], 'West gate', 150, -60), (*t['east'], 'East gate', -260, -70),
           (*t['south'], 'South gate', 110, -40),
           (*t['falls'], 'Waterfalls from the tiers', 330, 260),
           (*t['lake'], 'Lake, bridges + grand stairs', -460, 200)]
    b, lab = turn(close, lab)
    render(b, S + '/renders/valley_castle_close.png', 'Sunhaven: close-up', labels=lab, bg=sky, size=2600,
           subtitle='A 26-high wall with four giant gates; the lake island, its waterfalls, minarets and the great dome')
