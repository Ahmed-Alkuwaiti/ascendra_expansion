"""Walk-and-light check of the whole Sunhaven build. python3 check_static.py <scratchpad>"""
import math
import sys

import numpy as np

import valley_castle as vc
from checks import Grid

S = sys.argv[1]
H = np.load(S + '/map/basin_H.npy')
N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
allv, w, site, tops = vc.compose(H, N, 880, -480)
CX, CZ = vc.CX, vc.CZ
WL = site.median(CX - 12, CZ - 12, CX + 12, CZ + 12)
P, T2 = WL + 27, WL + 18
box = (vc.RX0 - 40, 140, vc.RZ0 - 40, vc.RX1 + 40, 319, vc.RZ1 + 40)
g = Grid(allv, box)
print('grid', g.shape)

xp = (CX + 30, CZ + 30)


def in_xp_room(x, y, z):
    return abs(x - xp[0]) <= 4 and abs(z - xp[1]) <= 4 and T2 - 1 <= y <= T2 + 3


dark = g.dark_spawn_spots(in_xp_room)
print('dark indoor floor spots where mobs could spawn:', len(dark))
grid = {}
for x, y, z in dark:
    grid.setdefault((x // 32, z // 32), 0)
    grid[(x // 32, z // 32)] += 1
for k, v in sorted(grid.items(), key=lambda kv: -kv[1])[:12]:
    print('  area', (k[0] * 32, k[1] * 32), v)

# walk from the road outside the north gate
sx, sz = CX, vc.RZ0 - 20
sy = max(y for (x, y, z) in allv if x == sx and z == sz) + 1
seen = g.reachable((sx, sy, sz))
print('reachable standing spots', int(seen.sum()))


def reach(name, pts):
    ok = any(seen[x - g.x0, y - g.y0, z - g.z0] for x, y, z in pts)
    print(('OK   ' if ok else 'MISS ') + name)
    return ok


def ring(y, r0, r1):
    return [(CX + dx, y, CZ + dz) for dx in range(-24, 25) for dz in range(-24, 25) if r0 <= math.hypot(dx, dz) <= r1]


for i, (nm, y) in enumerate((('keep: storage vault', P + 1), ('keep: smelting hall', P + 15), ('keep: enchanting library', P + 27),
                             ('keep: brewery', P + 39), ('keep: bedchamber', P + 49))):
    reach(nm, ring(y, 0, 20))
for a, nm in ((135, 'chapel: sugar cane'), (225, 'chapel: wool'), (315, 'chapel: bees')):
    cx = CX + int(round(43 * math.cos(math.radians(a))))
    cz = CZ + int(round(43 * math.sin(math.radians(a))))
    reach(nm, [(cx + dx, y, cz + dz) for dx in range(-3, 4) for dz in range(-3, 4) for y in (T2 + 1, T2 + 2)])
hx = xp[0] + 3
reach('XP farm killing booth', [(hx + 2, WL + 2, xp[1]), (hx + 3, WL + 2, xp[1])])
for (dx, dz, k) in vc.DISTRICTS:
    lv = site.median(dx - 14, dz - 14, dx + 14, dz + 14)
    reach(f'district: {k}', [(dx + a, lv + 1, dz + b) for a in range(-12, 13) for b in range(-12, 13)])
ix, iz = next((a, b) for (a, b, k) in vc.DISTRICTS if k == 'iron')
lv = site.median(ix - 14, iz - 14, ix + 14, iz + 14)
for _k in range(3):
    reach(f'iron farm module {_k + 1} collection room', [(ix + a, lv + 1 + 28 * _k, iz + b) for a in range(-3, 4) for b in range(-3, 4)])
tx, tz = next((a, b) for (a, b, k) in vc.DISTRICTS if k == 'trade')
lv = site.median(tx - 14, tz - 14, tx + 14, tz + 14)
reach('trading hall interior', [(tx + a, lv + 1, tz + b) for a in range(-10, 11) for b in range(-5, 6)])
