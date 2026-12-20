"""Read a Sponge .schem (v2 or v3) into {(x,y,z): 'ns:name[props]'}."""
import sys, collections, pickle
import nbtlib

def load(path):
    t = nbtlib.load(path)
    root = t['Schematic'] if 'Schematic' in t else t
    W, H, L = int(root['Width']), int(root['Height']), int(root['Length'])
    if 'Blocks' in root:
        pal, data = root['Blocks']['Palette'], root['Blocks']['Data']
    else:
        pal, data = root['Palette'], root['BlockData']
    inv = {int(v): str(k) for k, v in pal.items()}
    raw = bytes(int(b) & 0xff for b in data)
    vals, i = [], 0
    while i < len(raw):
        v, s = 0, 0
        while True:
            b = raw[i]; i += 1
            v |= (b & 0x7f) << s; s += 7
            if not b & 0x80:
                break
        vals.append(v)
    blocks = {}
    for idx, v in enumerate(vals):
        name = inv[v]
        if name.startswith('minecraft:air') or name.startswith('minecraft:cave_air'):
            continue
        y, rem = divmod(idx, W * L)
        z, x = divmod(rem, W)
        blocks[(x, y, z)] = name
    return blocks, (W, H, L), int(root.get('DataVersion', 0))

if __name__ == '__main__':
    for p in sys.argv[1:-1]:
        b, size, dv = load(p)
        c = collections.Counter(n.split('[')[0] for n in b.values())
        print(p, 'size', size, 'DataVersion', dv, 'blocks', len(b))
        for n, k in c.most_common(45):
            print(f'   {k:7d} {n}')
        pickle.dump(b, open(sys.argv[-1] + '/' + p.split('/')[-1] + '.pkl', 'wb'))
