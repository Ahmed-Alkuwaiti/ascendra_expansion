"""Top-down map of the uploaded region files: colour by surface block, shaded by height; also saves heights."""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import worldio
import voxel  # noqa: F401  (extends the colour table)
import render_structure as rs

src, out = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(src, 'r.*.mca')))
regs = [tuple(int(v) for v in os.path.basename(f).split('.')[1:3]) for f in files]
rx0 = min(r[0] for r in regs); rz0 = min(r[1] for r in regs)
rx1 = max(r[0] for r in regs); rz1 = max(r[1] for r in regs)
W, L = (rx1 - rx0 + 1) * 512, (rz1 - rz0 + 1) * 512
H = np.full((L, W), -999, dtype=np.int32)
img = np.zeros((L, W, 3), dtype=np.uint8)
cache = {}
for f, (rx, rz) in zip(files, regs):
    n = 0
    for cx, cz, root in worldio.region_chunks(f):
        h, names = worldio.surface(root)
        ox, oz = cx * 16 - rx0 * 512, cz * 16 - rz0 * 512
        H[oz:oz + 16, ox:ox + 16] = h
        for z in range(16):
            for x in range(16):
                nm = names[z, x]
                if nm is None:
                    continue
                c = cache.get(nm)
                if c is None:
                    c = cache[nm] = rs.color(nm)
                img[oz + z, ox + x] = c
        n += 1
    print(os.path.basename(f), n, 'chunks', flush=True)
# hillshade
valid = H != -999
Hf = np.where(valid, H, 0).astype(float)
gx = np.zeros_like(Hf); gz = np.zeros_like(Hf)
gx[:, 1:] = Hf[:, 1:] - Hf[:, :-1]
gz[1:, :] = Hf[1:, :] - Hf[:-1, :]
shade = np.clip(1.0 + (gx + gz) * 0.06, 0.55, 1.35)
lit = np.clip(img.astype(float) * shade[..., None], 0, 255).astype(np.uint8)
lit[~valid] = (20, 20, 26)
im = Image.fromarray(lit)
d = ImageDraw.Draw(im)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
for bx in range(rx0 * 512, (rx1 + 1) * 512 + 1, 256):
    x = bx - rx0 * 512
    d.line([(x, 0), (x, L)], fill=(255, 255, 255) if bx % 512 == 0 else (120, 120, 120), width=1)
    d.text((x + 4, 4), f'X {bx}', fill=(255, 255, 0), font=f)
for bz in range(rz0 * 512, (rz1 + 1) * 512 + 1, 256):
    z = bz - rz0 * 512
    d.line([(0, z), (W, z)], fill=(255, 255, 255) if bz % 512 == 0 else (120, 120, 120), width=1)
    d.text((4, z + 4), f'Z {bz}', fill=(255, 255, 0), font=f)
im.save(os.path.join(out, 'world_map.png'))
np.save(os.path.join(out, 'heights.npy'), H)
with open(os.path.join(out, 'origin.txt'), 'w') as fh:
    fh.write(f'{rx0 * 512} {rz0 * 512}\n')
print('map', W, L, 'origin', rx0 * 512, rz0 * 512, 'height range', H[valid].min(), H[valid].max())
