import sys, numpy as np
sys.path.insert(0, '/home/user/ascendra_expansion/kingdom-builds')
import valley_castle as vc
from voxel import render
S = sys.argv[1]
H = np.load(S + '/map/basin_H.npy'); N = np.load(S + '/map/basin_N.npy', allow_pickle=True)
allv, w, site, t = vc.compose(H, N, 880, -480)
sky = ((120, 170, 225), (235, 205, 170))
ix, _, iz = t['iron']
lv = t['iron'][1] - 17
# iron farm, cut open on the south and east faces
cut = {k: v for k, v in allv.items() if ix - 16 <= k[0] <= ix and iz - 16 <= k[2] <= iz + 16 and k[1] >= lv - 3}
render(cut, S + '/renders/iron_farm_cutaway.png', 'Sunhaven iron farm (cut open)', size=1600, bg=sky,
       labels=[(ix, lv + 13, iz, 'Villager pod (3 beds) + zombie cell', -120, -260),
               (ix, lv + 7, iz + 5, 'Spawning platform', 220, 60),
               (ix, lv + 6, iz, 'Lava blade on signs', 240, 30),
               (ix, lv + 3, iz + 1, 'Hoppers into 9 barrels', 240, 120)],
       subtitle='Golems spawn on the stone floor, walk into the 3x3 pit, die in the lava; iron drops into the barrels below')
views = []
for kind in ('crops', 'barns', 'trade'):
    dx, _, dz = t[kind]
    views.append({k: v for k, v in allv.items() if dx - 16 <= k[0] <= dx + 16 and dz - 16 <= k[2] <= dz + 16 and k[1] >= t[kind][1] - 20})
for kind, b in zip(('crops', 'barns', 'trade'), views):
    render(b, S + f'/renders/district_{kind}.png', {'crops': 'Crop fields', 'barns': 'Barns + paddocks', 'trade': 'Villager trading hall'}[kind],
           size=1200, bg=sky)
