"""Whole-build checks on the voxel model: which indoor floors are dark enough for mobs to spawn, and which places a
player can walk to from the north gate. Used by light_pass() in the generator and by check_static.py."""
from collections import deque

import numpy as np

PASS_KEYS = ('air', 'water', 'carpet', 'sign', 'torch', 'flower', 'poppy', 'dandelion', 'cornflower', 'allium', 'daisy',
             'tulip', 'short_grass', 'tall_grass', 'fern', 'vine', 'sugar_cane', 'wheat', 'carrots', 'potatoes', 'beetroots',
             'nether_wart', 'door', 'gate', 'trapdoor', 'rail', 'button', 'pressure_plate', 'lily_pad',
             'banner', 'sapling', 'bush', 'snow', 'cobweb', 'redstone_wire', 'lever', 'ladder')
TRANS_KEYS = PASS_KEYS + ('glass', 'pane', 'leaves', 'slab', 'stairs', 'wall', 'fence', 'bars', 'chain', 'lantern', 'end_rod',
                          'bed', 'chest', 'hopper', 'lectern', 'brewing_stand', 'cauldron', 'enchanting_table', 'anvil',
                          'campfire', 'grindstone', 'stonecutter', 'bell', 'beehive', 'spawner', 'farmland', 'composter',
                          'lightning_rod', 'pot', 'candle', 'head', 'skull', 'scaffolding', 'dripstone', 'ice', 'lava')
LIGHT = {'lantern': 15, 'soul_lantern': 10, 'torch': 14, 'sea_lantern': 15, 'glowstone': 15, 'shroomlight': 15,
         'end_rod': 14, 'lava': 15, 'jack_o_lantern': 15, 'froglight': 15, 'beacon': 15, 'redstone_lamp[lit=true]': 15,
         'fire': 15, 'candle': 3, 'magma_block': 3}


def kind(name):
    if name is None:
        return True, True, 0
    key = name.split(':', 1)[1]
    base = key.split('[')[0]
    lit = 0
    for k, v in LIGHT.items():
        if base == k or base.endswith('_' + k) or key == k:
            lit = max(lit, v)
    if base == 'campfire' and 'lit=false' not in key:
        lit = 15
    if base == 'light':                      # the invisible light block
        lv = key.split('level=')[1][:2].rstrip(',]') if 'level=' in key else '15'
        return True, True, int(lv)
    passable = any(k in base for k in PASS_KEYS) and 'stairs' not in base and 'slab' not in base
    if base in ('chest', 'barrel', 'hopper') or base.endswith('_wall') or base.endswith('fence'):
        passable = False
    transparent = passable or any(k in base for k in TRANS_KEYS)
    return passable, transparent, lit


class Grid:
    def __init__(self, blocks, box):
        self.x0, self.y0, self.z0, x1, y1, z1 = box
        self.shape = (x1 - self.x0 + 1, y1 - self.y0 + 1, z1 - self.z0 + 1)
        names = sorted(set(blocks.values()))
        idx = {n: i + 1 for i, n in enumerate(names)}
        table = [kind(None)] + [kind(n) for n in names]
        self.names = [None] + names
        ids = np.zeros(self.shape, np.int32)
        for (x, y, z), n in blocks.items():
            i, j, k = x - self.x0, y - self.y0, z - self.z0
            if 0 <= i < self.shape[0] and 0 <= j < self.shape[1] and 0 <= k < self.shape[2]:
                ids[i, j, k] = idx[n]
        self.ids = ids
        t = np.array(table, dtype=np.int32)
        self.passable = t[:, 0].astype(bool)[ids]
        self.transparent = t[:, 1].astype(bool)[ids]
        self.emit = t[:, 2].astype(np.int8)[ids]
        self.ladder = np.isin(ids, [i for i, n in enumerate(self.names) if n and 'ladder' in n])

    def block_light(self):
        L = self.emit.astype(np.int8)
        for _ in range(15):
            n = np.zeros_like(L)
            for ax in range(3):
                for s in (1, -1):
                    sh = np.roll(L, s, axis=ax)
                    edge = [slice(None)] * 3
                    edge[ax] = 0 if s == 1 else -1
                    sh[tuple(edge)] = 0
                    n = np.maximum(n, sh)
            n = np.where(self.transparent, np.maximum(n - 1, 0), 0).astype(np.int8)
            L2 = np.maximum(L, n)
            if np.array_equal(L2, L):
                break
            L = L2
        return L

    def roofed(self):
        """True where some light-blocking block stands anywhere above (so no direct sky light)."""
        opaque = ~self.transparent
        return np.flip(np.logical_or.accumulate(np.flip(opaque, axis=1), axis=1), axis=1) & ~opaque

    def standable(self):
        p = self.passable
        s = np.zeros_like(p)
        s[:, 1:-1, :] = p[:, 1:-1, :] & p[:, 2:, :] & (~p[:, :-2, :] | self.ladder[:, 1:-1, :])
        return s

    def dark_spawn_spots(self, exclude=lambda x, y, z: False):
        L = self.block_light()
        roof = np.zeros_like(self.passable)
        roof[:, :-1, :] = self.roofed()[:, 1:, :]       # the head cell is under a roof
        st = self.standable()
        below = np.zeros(self.shape, np.int32)
        below[:, 1:, :] = self.ids[:, :-1, :]
        floor_ok = np.ones_like(st)
        bad = {i for i, n in enumerate(self.names) if n and any(k in n for k in ('slab[type=bottom', 'slab"', 'glass', 'leaves',
                                                                                 'stairs', 'water', 'bed', 'farmland',
                                                                                 'chest', 'hopper', 'barrel', 'carpet'))}
        bad |= {i for i, n in enumerate(self.names) if n and n.split('[')[0].endswith('_slab') and 'type=top' not in n and 'type=double' not in n}
        if bad:
            floor_ok = ~np.isin(below, list(bad))
        here_ok = ~np.isin(self.ids, [i for i, n in enumerate(self.names) if n and ('carpet' in n or 'ladder' in n)])
        spots = np.argwhere(st & roof & (L == 0) & floor_ok & here_ok)
        out = []
        for i, j, k in spots:
            x, y, z = i + self.x0, j + self.y0, k + self.z0
            if not exclude(x, y, z):
                out.append((x, y, z))
        return out

    def can_move(self, a, b):
        """Can a player step from standing spot a to the horizontally adjacent standing spot b?"""
        p = self.passable
        (x, y, z), (nx, ny, nz) = a, b
        if ny == y + 1:
            return bool(p[x, y + 2, z])
        if ny == y:
            return True
        if y - 3 <= ny < y:
            return all(p[nx, yy, nz] for yy in range(ny, y + 2))
        return False

    def reach_back(self, target):
        """Every standing spot from which the target can be walked to."""
        st = self.standable()
        seen = np.zeros_like(st)
        t = (target[0] - self.x0, target[1] - self.y0, target[2] - self.z0)
        seen[t] = True
        q = deque([t])
        X, Y, Z = self.shape
        while q:
            c = q.popleft()
            x, y, z = c
            for py in (y - 1, y + 1):                       # climbing a ladder
                if 1 <= py < Y - 2 and st[x, py, z] and not seen[x, py, z] and (self.ladder[x, y, z] or self.ladder[x, py, z]):
                    seen[x, py, z] = True
                    q.append((x, py, z))
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px, pz = x + dx, z + dz
                if not (0 <= px < X and 0 <= pz < Z):
                    continue
                for py in range(y - 1, y + 4):
                    if 1 <= py < Y - 2 and st[px, py, pz] and not seen[px, py, pz] and self.can_move((px, py, pz), c):
                        seen[px, py, pz] = True
                        q.append((px, py, pz))
        return seen

    def reachable(self, start, limit=4_000_000):
        st = self.standable()
        sx, sy, sz = start[0] - self.x0, start[1] - self.y0, start[2] - self.z0
        seen = np.zeros_like(st)
        if not st[sx, sy, sz]:
            raise ValueError('start is not a standing spot')
        q = deque([(sx, sy, sz)])
        seen[sx, sy, sz] = True
        X, Y, Z = self.shape
        while q:
            c = q.popleft()
            x, y, z = c
            for ny in (y - 1, y + 1):                       # climbing a ladder
                if 1 <= ny < Y - 2 and st[x, ny, z] and not seen[x, ny, z] and (self.ladder[x, y, z] or self.ladder[x, ny, z]):
                    seen[x, ny, z] = True
                    q.append((x, ny, z))
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if not (0 <= nx < X and 0 <= nz < Z):
                    continue
                for ny in range(y - 3, y + 2):
                    if 1 <= ny < Y - 2 and st[nx, ny, nz] and not seen[nx, ny, nz] and self.can_move(c, (nx, ny, nz)):
                        seen[nx, ny, nz] = True
                        q.append((nx, ny, nz))
        return seen
