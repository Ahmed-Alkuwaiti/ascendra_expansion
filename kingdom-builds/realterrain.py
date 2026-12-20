"""Turn extracted surface heights/blocks into renderable voxels (surface shell only)."""
import numpy as np

UNDER = {'minecraft:grass_block': 'minecraft:dirt', 'minecraft:podzol': 'minecraft:dirt', 'minecraft:mycelium': 'minecraft:dirt',
         'minecraft:sand': 'minecraft:sandstone', 'minecraft:red_sand': 'minecraft:red_sandstone', 'minecraft:water': 'minecraft:water'}


def voxels(H, N, x0, z0, step_floor=None, depth=4, shell=True):
    """{(x, y, z): name} in world coordinates. Columns go down to just below the lowest neighbour, so cliffs show."""
    out = {}
    L, W = H.shape
    for j in range(L):
        for i in range(W):
            h = H[j, i]
            if h == -999 or N[j, i] is None:
                continue
            nb = [H[jj, ii] for jj, ii in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)) if 0 <= jj < L and 0 <= ii < W and H[jj, ii] != -999]
            low = min([h - depth] + [v - 1 for v in nb]) if shell else (step_floor or h - depth)
            if step_floor is not None:
                low = max(low, step_floor)
            top = N[j, i]
            under = UNDER.get(top, top)
            out[(x0 + i, h, z0 + j)] = top
            for y in range(low, h):
                out[(x0 + i, y, z0 + j)] = under
    return out
