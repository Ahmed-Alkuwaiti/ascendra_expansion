"""Write Sunhaven into copies of the player's region files.

    python3 write_regions.py <scratch dir with build.pkl> <input region dir> <output region dir>

build.pkl comes from valley_castle.compose (see save_build below). Only the chunks the build touches change; every
other chunk is copied byte for byte. In the changed chunks:
  * the build's blocks are written, and its carved cells become air;
  * terrain the build cut away (site.cut) and loose plants above the ground inside the city become air;
  * block entities are added for the build's chests, hoppers, beds, spawner and so on, and old block entities,
    scheduled ticks on cells that changed are dropped;
  * stored light is dropped and isLightOn cleared (here and in the neighbouring chunks), so the game relights them
    when they load; heightmaps are dropped, so the game rebuilds them.
"""
import os
import pickle
import struct
import sys
import zlib
from collections import defaultdict, deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools', 'atm10_world'))
import nbt  # noqa: E402
from nbt import Tag, BYTE, INT, STRING, LIST, COMPOUND, LONG_ARRAY  # noqa: E402

AIR = 'minecraft:air'
MIN_Y, MAX_Y = -64, 319

BE_IDS = {
    'chest': 'chest', 'trapped_chest': 'trapped_chest', 'ender_chest': 'ender_chest', 'barrel': 'barrel',
    'hopper': 'hopper', 'furnace': 'furnace', 'blast_furnace': 'blast_furnace', 'smoker': 'smoker',
    'spawner': 'mob_spawner', 'brewing_stand': 'brewing_stand', 'enchanting_table': 'enchanting_table',
    'lectern': 'lectern', 'bell': 'bell', 'campfire': 'campfire', 'soul_campfire': 'campfire',
    'beehive': 'beehive', 'bee_nest': 'beehive', 'chiseled_bookshelf': 'chiseled_bookshelf',
    'jukebox': 'jukebox', 'dispenser': 'dispenser', 'dropper': 'dropper', 'decorated_pot': 'decorated_pot',
}


def be_id(base):
    b = base.split(':', 1)[1]
    if b in BE_IDS:
        return BE_IDS[b]
    if b.endswith('_hanging_sign') or b.endswith('_wall_hanging_sign'):
        return 'hanging_sign'
    if b.endswith('_sign'):
        return 'sign'
    if b.endswith('_bed'):
        return 'bed'
    if b.endswith('_banner'):
        return 'banner'
    return None


def norm(name):
    base, _, props = name.partition('[')
    if ':' not in base:
        base = 'minecraft:' + base
    return base + ('[' + props if props else '')


def state_tag(name):
    base, _, props = name.partition('[')
    d = {'Name': Tag(STRING, base)}
    if props:
        d['Properties'] = Tag(COMPOUND, {k: Tag(STRING, v) for k, v in
                                         (kv.split('=') for kv in props.rstrip(']').split(','))})
    return Tag(COMPOUND, d)


def state_key(tag):
    d = tag.v
    props = d.get('Properties')
    if props is None or not props.v:
        return d['Name'].v
    return d['Name'].v + '[' + ','.join(f'{k}={v.v}' for k, v in sorted(props.v.items())) + ']'


def canon(name):
    """Same key format as state_key, from a block string."""
    return state_key(state_tag(name))


def bits_for(n):
    return max(4, (n - 1).bit_length())


def unpack(longs, bits):
    per = 64 // bits
    arr = np.array(longs, dtype=np.int64).view(np.uint64)
    shifts = np.arange(per, dtype=np.uint64) * np.uint64(bits)
    vals = (arr[:, None] >> shifts[None, :]) & np.uint64((1 << bits) - 1)
    return vals.reshape(-1)[:4096].astype(np.int64)


def pack(values, bits):
    per = 64 // bits
    n = -(-4096 // per)
    v = np.zeros(n * per, dtype=np.uint64)
    v[:4096] = values.astype(np.uint64)
    v = v.reshape(n, per)
    shifts = np.arange(per, dtype=np.uint64) * np.uint64(bits)
    out = np.bitwise_or.reduce(v << shifts[None, :], axis=1)
    return [int(x) for x in out.view(np.int64)]


def plan(build):
    """Per-chunk work: explicit block writes and per-column 'clear from this y up' heights."""
    writes = {}
    for k, v in build['b'].items():
        writes[(int(k[0]), int(k[1]), int(k[2]))] = norm(v)
    for k in build['carved']:
        k = (int(k[0]), int(k[1]), int(k[2]))
        if k not in writes:
            writes[k] = AIR
    H, hx0, hz0 = build['H'], build['hx0'], build['hz0']

    def g(x, z):
        i, j = z - hz0, x - hx0
        if 0 <= i < H.shape[0] and 0 <= j < H.shape[1]:
            return int(H[i, j])
        return -999

    # the city zone: every column the build touches, plus columns it encloses
    foot = {(x, z) for (x, y, z) in writes}
    xs = [c[0] for c in foot]
    zs = [c[1] for c in foot]
    x0, x1, z0, z1 = min(xs) - 1, max(xs) + 1, min(zs) - 1, max(zs) + 1
    seen = set()
    q = deque([(x, z) for x in range(x0, x1 + 1) for z in (z0, z1)] + [(x, z) for z in range(z0, z1 + 1) for x in (x0, x1)])
    while q:
        c = q.popleft()
        if c in seen or c in foot or not (x0 <= c[0] <= x1 and z0 <= c[1] <= z1):
            continue
        seen.add(c)
        x, z = c
        q.extend(((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)))
    zone = {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if (x, z) not in seen}
    clear = {}
    for (x, z) in zone:
        gy = g(x, z)
        if gy > -100:
            clear[(x, z)] = gy + 1                  # loose plants and snow above the real ground
    for (x, z), y in build['cut'].items():
        x, z, y = int(x), int(z), int(y)
        clear[(x, z)] = min(clear.get((x, z), 10 ** 6), y)
    per_chunk = defaultdict(lambda: ({}, {}))
    for (x, y, z), v in writes.items():
        per_chunk[(x >> 4, z >> 4)][0][(x, y, z)] = v
    for (x, z), y in clear.items():
        per_chunk[(x >> 4, z >> 4)][1][(x, z)] = y
    return per_chunk, len(zone)


def apply_chunk(root, wr, cl, stats):
    cx, cz = root.v['xPos'].v, root.v['zPos'].v
    secs = root.v['sections'].v[1]
    by_y = {s.v['Y'].v: s for s in secs}
    changed = set()
    # group writes by section
    sec_writes = defaultdict(list)
    for (x, y, z), v in wr.items():
        if MIN_Y <= y <= MAX_Y:
            sec_writes[y >> 4].append((x - cx * 16, y & 15, z - cz * 16, v))
    clear_cols = [(x - cx * 16, z - cz * 16, y) for (x, z), y in cl.items()]
    for sy in range(MIN_Y >> 4, (MAX_Y >> 4) + 1):
        sw = sec_writes.get(sy, [])
        sc = [(lx, lz, max(0, y - sy * 16)) for (lx, lz, y) in clear_cols if y <= sy * 16 + 15]
        if not sw and not sc:
            continue
        sec = by_y.get(sy)
        if sec is None:
            # a missing section: create it as air, with the biomes of the nearest section
            near = min(by_y, key=lambda yy: abs(yy - sy))
            sec = Tag(COMPOUND, {'Y': Tag(BYTE, sy),
                                 'block_states': Tag(COMPOUND, {'palette': Tag(LIST, (COMPOUND, [state_tag(AIR)]))}),
                                 'biomes': by_y[near].v['biomes']})
            secs.append(sec)
            by_y[sy] = sec
        bs = sec.v['block_states'].v
        pal = list(bs['palette'].v[1])
        idx = np.zeros(4096, dtype=np.int64) if len(pal) == 1 else unpack(bs['data'].v, bits_for(len(pal)))
        old = idx.copy()
        keys = {state_key(p): i for i, p in enumerate(pal)}

        def pid(name):
            k = canon(name)
            if k not in keys:
                keys[k] = len(pal)
                pal.append(state_tag(name))
            return keys[k]
        air = pid(AIR)
        cube = idx.reshape(16, 16, 16)          # y, z, x
        for lx, lz, ly in sc:
            cube[ly:, lz, lx] = air
        explicit = np.zeros(4096, dtype=bool).reshape(16, 16, 16)
        for lx, ly, lz, v in sw:
            cube[ly, lz, lx] = pid(v)
            explicit[ly, lz, lx] = True
        idx = cube.reshape(-1)
        # a cell changed if its state differs; explicit writes count too (they get fresh block entities)
        allkeys = np.array([state_key(p) for p in pal], dtype=object)
        diff = (allkeys[idx] != allkeys[old]) | explicit.reshape(-1)
        for i in np.nonzero(diff)[0]:
            ly, lz, lx = i >> 8, (i >> 4) & 15, i & 15
            changed.add((cx * 16 + lx, sy * 16 + ly, cz * 16 + lz))
        stats['cells'] += int(diff.sum())
        used = np.unique(idx)
        remap = np.zeros(len(pal), dtype=np.int64)
        remap[used] = np.arange(len(used))
        newpal = [pal[i] for i in used]
        idx = remap[idx]
        nb = {'palette': Tag(LIST, (COMPOUND, newpal))}
        if len(newpal) > 1:
            nb['data'] = Tag(LONG_ARRAY, pack(idx, bits_for(len(newpal))))
        sec.v['block_states'] = Tag(COMPOUND, nb)
    secs.sort(key=lambda s: s.v['Y'].v)
    # block entities: drop the old ones on changed cells, add the build's
    bel = root.v.get('block_entities')
    items = list(bel.v[1]) if bel is not None else []
    keep = []
    for be in items:
        p = (be.v['x'].v, be.v['y'].v, be.v['z'].v)
        if p in changed:
            stats['be_dropped'] += 1
        else:
            keep.append(be)
    for (x, y, z), v in wr.items():
        base = v.split('[')[0]
        bid = be_id(base)
        if bid is None or (x, y, z) not in changed:
            continue
        d = {'id': Tag(STRING, 'minecraft:' + bid), 'x': Tag(INT, x), 'y': Tag(INT, y), 'z': Tag(INT, z),
             'keepPacked': Tag(BYTE, 0)}
        if bid == 'mob_spawner':
            ent = Tag(COMPOUND, {'entity': Tag(COMPOUND, {'id': Tag(STRING, 'minecraft:zombie')})})
            d['SpawnData'] = ent
            d['SpawnPotentials'] = Tag(LIST, (COMPOUND, [Tag(COMPOUND, {'weight': Tag(INT, 1), 'data': ent})]))
        keep.append(Tag(COMPOUND, d))
        stats['be_added'] += 1
    root.v['block_entities'] = Tag(LIST, (COMPOUND, keep))
    for tk in ('block_ticks', 'fluid_ticks'):
        t = root.v.get(tk)
        if t is not None:
            root.v[tk] = Tag(LIST, (COMPOUND, [e for e in t.v[1] if (e.v['x'].v, e.v['y'].v, e.v['z'].v) not in changed]))
    root.v.pop('Heightmaps', None)
    return changed


def unlight(root):
    for s in root.v['sections'].v[1]:
        s.v.pop('SkyLight', None)
        s.v.pop('BlockLight', None)
    root.v['isLightOn'] = Tag(BYTE, 0)


def read_raw(path):
    with open(path, 'rb') as fh:
        data = fh.read()
    out = {}
    for i in range(1024):
        (loc,) = struct.unpack('>I', data[i * 4:i * 4 + 4])
        (ts,) = struct.unpack('>I', data[4096 + i * 4:4096 + i * 4 + 4])
        off, cnt = loc >> 8, loc & 0xFF
        if off == 0 or cnt == 0:
            continue
        s = off * 4096
        (length,) = struct.unpack('>I', data[s:s + 4])
        comp = data[s + 4]
        if comp & 0x80:
            raise SystemExit(f'{path}: chunk {i} is stored in an external .mcc file; not supported')
        out[i] = [ts, comp, data[s + 5:s + 4 + length], None]
    return out


def write_raw(path, chunks):
    header = bytearray(8192)
    body = bytearray()
    sector = 2
    for i in sorted(chunks):
        ts, comp, payload, root = chunks[i]
        if root is not None:
            comp, payload = 2, zlib.compress(nbt.dumps(root), 6)
        blob = struct.pack('>IB', len(payload) + 1, comp) + payload
        blob += b'\x00' * ((-len(blob)) % 4096)
        n = len(blob) // 4096
        if n > 255:
            raise SystemExit(f'chunk {i} too large for {path}')
        struct.pack_into('>I', header, i * 4, (sector << 8) | n)
        struct.pack_into('>I', header, 4096 + i * 4, ts)
        body += blob
        sector += n
    with open(path, 'wb') as fh:
        fh.write(header)
        fh.write(body)


def main(build_path, src, dst):
    build = pickle.load(open(build_path, 'rb'))
    per_chunk, zone_cols = plan(build)
    print(f'{len(per_chunk)} chunks to change, city zone {zone_cols} columns')
    regions = defaultdict(list)
    for (cx, cz) in per_chunk:
        regions[(cx >> 5, cz >> 5)].append((cx, cz))
    os.makedirs(dst, exist_ok=True)
    stats = defaultdict(int)
    missing = []
    for (rx, rz), cs in sorted(regions.items()):
        name = f'r.{rx}.{rz}.mca'
        p = os.path.join(src, name)
        if not os.path.exists(p):
            missing.append((name, len(cs)))
            continue
        raw = read_raw(p)
        touched = set(cs)
        relight = {(cx + dx, cz + dz) for (cx, cz) in cs for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
        for (cx, cz) in sorted(relight):
            if (cx >> 5, cz >> 5) != (rx, rz):
                continue
            i = (cx & 31) + (cz & 31) * 32
            if i not in raw:
                if (cx, cz) in touched:
                    missing.append((f'{name} chunk {cx},{cz} (never generated)', 1))
                continue
            ent = raw[i]
            root = nbt.decode_chunk(ent[1], ent[2])
            st = root.v.get('Status')
            if (cx, cz) in touched:
                if st is None or st.v not in ('minecraft:full', 'full'):
                    missing.append((f'{name} chunk {cx},{cz} (not fully generated: {st.v if st else None})', 1))
                    continue
                wr, cl = per_chunk[(cx, cz)]
                apply_chunk(root, wr, cl, stats)
                stats['chunks'] += 1
            unlight(root)
            stats['relit'] += 1
            ent[3] = root
        write_raw(os.path.join(dst, name), raw)
        print('wrote', name)
    print(dict(stats))
    if missing:
        print('NOT WRITTEN (missing from the uploads):', missing)
    return stats, missing


def save_build(S):
    """Run the generator and save what the writer needs."""
    import numpy as np
    sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools')]
    import valley_castle as vc
    Hh = np.load(S + '/map/basin_H.npy')
    Nn = np.load(S + '/map/basin_N.npy', allow_pickle=True)
    allv, w, site, t = vc.compose(Hh, Nn, 880, -480)
    pickle.dump({'b': w.b, 'carved': w.carved, 'cut': site.cut, 'H': Hh, 'hx0': 880, 'hz0': -480},
                open(S + '/build.pkl', 'wb'))


if __name__ == '__main__':
    if sys.argv[1] == '--save-build':
        save_build(sys.argv[2])
    else:
        main(*sys.argv[1:4])
