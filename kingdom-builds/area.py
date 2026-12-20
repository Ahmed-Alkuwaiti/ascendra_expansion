"""Extract surface heights and blocks for a box of the world, from the uploaded region files."""
import os
import numpy as np
import worldio


def extract(region_dir, x0, z0, x1, z1):
    W, L = x1 - x0 + 1, z1 - z0 + 1
    H = np.full((L, W), -999, dtype=np.int32)
    N = np.empty((L, W), dtype=object)
    regs = {(x >> 9, z >> 9) for x in (x0, x1) for z in (z0, z1)}
    regs = {(rx, rz) for rx in range(x0 >> 9, (x1 >> 9) + 1) for rz in range(z0 >> 9, (z1 >> 9) + 1)}
    for rx, rz in regs:
        p = os.path.join(region_dir, f'r.{rx}.{rz}.mca')
        if not os.path.exists(p):
            continue
        for cx, cz, root in worldio.region_chunks(p):
            bx, bz = cx * 16, cz * 16
            if bx + 15 < x0 or bx > x1 or bz + 15 < z0 or bz > z1:
                continue
            h, names = worldio.surface(root)
            for z in range(16):
                for x in range(16):
                    wx, wz = bx + x, bz + z
                    if x0 <= wx <= x1 and z0 <= wz <= z1:
                        H[wz - z0, wx - x0] = h[z, x]
                        N[wz - z0, wx - x0] = names[z, x]
    return H, N
