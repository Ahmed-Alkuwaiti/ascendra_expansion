"""Read (and later write) block columns in Minecraft 26.1 region files, with numpy for the packed section data."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'atm10_world'))
import nbt  # noqa: E402
from nbt import Tag, COMPOUND, LIST, STRING, LONG_ARRAY  # noqa: E402

AIRS = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}


def bits_for(n):
    return max(4, (n - 1).bit_length())


def unpack(longs, bits, size=4096):
    per = 64 // bits
    arr = np.array(longs, dtype=np.int64).view(np.uint64)
    shifts = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    vals = (arr[:, None] >> shifts[None, :]) & np.uint64((1 << bits) - 1)
    return vals.reshape(-1)[:size].astype(np.int32)


def pack(values, bits):
    per = 64 // bits
    n = math.ceil(len(values) / per)
    v = np.zeros(n * per, dtype=np.uint64)
    v[:len(values)] = np.asarray(values, dtype=np.uint64)
    v = v.reshape(n, per)
    shifts = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    out = np.bitwise_or.reduce(v << shifts[None, :], axis=1)
    return [int(x) for x in out.view(np.int64)]


def state_name(entry):
    return entry.v['Name'].v


def section_blocks(sec):
    """(palette list of compound tags, 4096 index array in y,z,x order) or None for an all-air section."""
    bs = sec.v.get('block_states')
    if bs is None:
        return None
    pal = bs.v['palette'].v[1]
    if len(pal) == 1:
        return pal, np.zeros(4096, dtype=np.int32)
    return pal, unpack(bs.v['data'].v, bits_for(len(pal)))


def region_chunks(path):
    """Yield (chunk_x, chunk_z, root_tag) for every fully generated chunk in a region file."""
    for i, (ts, comp, payload) in nbt.read_region(path).items():
        try:
            root = nbt.decode_chunk(comp, payload)
        except Exception:
            continue
        st = root.v.get('Status')
        if st is None or st.v not in ('minecraft:full', 'full'):
            continue
        yield root.v['xPos'].v, root.v['zPos'].v, root


SKIP = ('leaves', 'short_grass', 'tall_grass', 'fern', 'flower', 'vine', 'bush', 'sapling', 'tulip', 'poppy', 'dandelion', 'torch',
        'mushroom', 'roots', 'carpet', 'snow[',  'button', 'rail', 'sign', 'lichen', 'moss_carpet', 'dripleaf', 'azalea', 'kelp', 'seagrass')


def surface(root):
    """Top solid block per column: (16x16 heights, 16x16 palette names). Water counts as solid (shows lakes)."""
    secs = sorted(root.v['sections'].v[1], key=lambda s: -s.v['Y'].v)
    h = np.full((16, 16), -999, dtype=np.int32)
    names = np.empty((16, 16), dtype=object)
    for sec in secs:
        sb = section_blocks(sec)
        if sb is None:
            continue
        pal, idx = sb
        pn = [state_name(p) for p in pal]
        solid = np.array([(n not in AIRS) and n != 'minecraft:snow' and ('water' in n or not any(k in n for k in SKIP)) for n in pn])
        if not solid.any():
            continue
        cube = solid[idx].reshape(16, 16, 16)       # y, z, x
        rev = cube[::-1]
        has = rev.any(axis=0)
        top = 15 - rev.argmax(axis=0)
        sel = has & (h == -999)
        if sel.any():
            base = sec.v['Y'].v * 16
            ids = idx.reshape(16, 16, 16)
            for z, x in zip(*np.nonzero(sel)):
                y = top[z, x]
                h[z, x] = base + y
                names[z, x] = pn[ids[y, z, x]]
        if (h != -999).all():
            break
    return h, names
