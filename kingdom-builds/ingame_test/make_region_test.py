"""Cut a small vanilla-only test copy of the written region files: the chunks round the iron farm tower and the XP
farm spawner, with every modded block, biome and block entity swapped for vanilla ones so a vanilla server loads them.

    python3 make_region_test.py <written region dir>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..')]
import write_regions as wr  # noqa: E402
from nbt import Tag, COMPOUND, LIST, STRING  # noqa: E402
import nbt  # noqa: E402

IX, IZ, LV = 1131, -264, 207
SPAWNER = (1097, 200, -169)
CHUNKS = {(cx, cz) for cx in range(68, 73) for cz in range(-19, -14)} | \
         {(cx, cz) for cx in range(67, 70) for cz in range(-12, -9)}


def vanilla(root):
    swapped = 0
    for s in root.v['sections'].v[1]:
        for key, fallback in (('block_states', 'minecraft:stone'), ('biomes', 'minecraft:plains')):
            c = s.v.get(key)
            if c is None:
                continue
            pal = c.v['palette'].v[1]
            for i, p in enumerate(pal):
                name = p.v['Name'].v if p.t == COMPOUND else p.v
                if not name.startswith('minecraft:'):
                    swapped += 1
                    pal[i] = Tag(COMPOUND, {'Name': Tag(STRING, fallback)}) if p.t == COMPOUND else Tag(STRING, fallback)
    bel = root.v.get('block_entities')
    if bel is not None:
        root.v['block_entities'] = Tag(LIST, (COMPOUND, [b for b in bel.v[1] if b.v['id'].v.startswith('minecraft:')]))
    root.v['structures'] = Tag(COMPOUND, {'starts': Tag(COMPOUND, {}), 'References': Tag(COMPOUND, {})})
    for k in list(root.v):
        if ':' in k:
            root.v.pop(k)
    return swapped


def main(src):
    raw = wr.read_raw(os.path.join(src, 'r.2.-1.mca'))
    out = {}
    for (cx, cz) in CHUNKS:
        i = (cx & 31) + (cz & 31) * 32
        ts, comp, payload, _ = raw[i]
        root = nbt.decode_chunk(comp, payload)
        vanilla(root)
        out[i] = [ts, comp, payload, root]
    wr.write_raw(os.path.join(HERE, 'region', 'r.2.-1.mca'), out)
    lights = [[IX - 2, LV + 6, IZ - 2, 15], [IX - 2, LV + 7, IZ - 2, 13], [IX, 300, IZ, 15]]
    json.dump({'ix': IX, 'iz': IZ, 'lv': LV, 'spawner': SPAWNER, 'lights': lights,
               'chunks': sorted(CHUNKS)}, open(os.path.join(HERE, 'region', 'plan.json'), 'w'))
    print('wrote', len(out), 'chunks')


if __name__ == '__main__':
    main(sys.argv[1])
