"""Small voxel toolkit for the ATM11 builds: a block dict plus shapes, mock terrain helpers and a labelled renderer."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import render_structure as rs  # noqa: E402  (colour table)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

AIR = None
EXTRA_COLORS = {
    'chest': (160, 110, 40), 'barrel': (125, 90, 50), 'furnace': (110, 110, 110), 'blast_furnace': (90, 90, 95), 'smoker': (95, 80, 65),
    'hopper': (70, 70, 75), 'enchanting_table': (120, 30, 40), 'bookshelf': (140, 100, 60), 'chiseled_bookshelf': (150, 110, 70),
    'lectern': (170, 130, 80), 'brewing_stand': (200, 180, 90), 'water_cauldron': (60, 90, 200), 'anvil': (70, 70, 70),
    'smithing_table': (60, 50, 60), 'grindstone': (140, 140, 140), 'stonecutter': (130, 130, 130), 'crafting_table': (150, 100, 55),
    'cartography_table': (110, 80, 60), 'ender_chest': (30, 60, 60), 'spawner': (40, 50, 70), 'sugar_cane': (140, 190, 90),
    'beehive': (190, 150, 80), 'soul_sand': (80, 60, 50), 'nether_wart': (150, 30, 40), 'red_wool': (160, 40, 40),
    'red_carpet': (170, 45, 45), 'white_carpet': (235, 235, 235), 'red_bed': (180, 40, 40), 'dark_oak_planks': (66, 43, 20),
    'dark_oak_fence': (66, 43, 20), 'chain': (60, 65, 75), 'poppy': (200, 30, 30), 'dandelion': (240, 220, 40),
    'cornflower': (70, 100, 220), 'allium': (180, 110, 220), 'oxeye_daisy': (240, 240, 230), 'campfire': (120, 90, 50),
    'sand': (219, 207, 163), 'oak_sign': (160, 130, 80), 'glass': (200, 225, 235),
    'smooth_basalt': (72, 72, 78), 'polished_blackstone_brick_wall': (48, 42, 48), 'farmland': (82, 52, 30),
    'wheat': (196, 178, 72), 'carrots': (230, 140, 40), 'potatoes': (190, 160, 70), 'red_bed': (170, 30, 30),
    'hopper': (70, 70, 74), 'spawner': (36, 50, 62), 'iron_block': (216, 216, 216), 'diamond_block': (98, 237, 228),
    'emerald_block': (42, 203, 87), 'light_gray_terracotta': (135, 107, 98), 'brown_terracotta': (77, 51, 36),
    'mud_bricks': (137, 103, 79), 'dark_oak_slab': (66, 43, 20), 'soul_fire': (60, 210, 230), 'fire': (255, 140, 30),
    'ochre_froglight': (250, 236, 180), 'glowstone': (250, 205, 120), 'redstone_lamp': (230, 170, 100),
    'stripped_crimson_stem': (137, 57, 90), 'crimson_planks': (101, 48, 70), 'black_stained_glass': (25, 25, 30),
    'tinted_glass': (44, 38, 46), 'chiseled_tuff_bricks': (98, 100, 92), 'tuff_bricks': (98, 100, 92),
    'polished_tuff': (98, 104, 98), 'cut_red_sandstone': (189, 101, 31), 'waxed_oxidized_copper': (82, 162, 132),
    'oxidized_copper': (82, 162, 132), 'oak_leaves': (60, 120, 40), 'flowering_azalea_leaves': (100, 130, 60),
    'cyan_stained_glass': (76, 127, 153), 'blue_terracotta': (74, 60, 91), 'deepslate_tile_wall': (54, 54, 55), 'deepslate_brick_wall': (70, 70, 71), 'black_wool': (20, 21, 25), 'red_carpet': (160, 39, 34), 'hay_block': (166, 136, 38),
    'sandstone': (216, 203, 155), 'sandstone_wall': (205, 192, 145), 'quartz_pillar': (238, 233, 226), 'birch_log': (216, 215, 210),
    'azalea_leaves': (90, 125, 45), 'glass': (200, 225, 235), 'dirt_path': (148, 122, 65), 'yellow_stained_glass': (229, 229, 51),
    'poppy': (200, 40, 30), 'dandelion': (240, 220, 40), 'cornflower': (70, 100, 220), 'rose_bush': (190, 40, 50),
    'quartz_slab': (236, 230, 223), 'smooth_sandstone_slab': (223, 214, 170), 'white_wool': (234, 236, 236), 'yellow_wool': (248, 197, 39),
    'red_sandstone_wall': (176, 92, 30), 'acacia_log': (103, 96, 86), 'acacia_leaves': (96, 140, 40), 'oak_log': (109, 85, 50),
    'stripped_acacia_log': (174, 92, 59), 'polished_granite': (154, 106, 89), 'raw_gold_block': (221, 169, 46),
    'cyan_glazed_terracotta': (52, 132, 140), 'light_blue_glazed_terracotta': (94, 164, 208), 'oxidized_cut_copper': (79, 160, 130), 'oxidized_copper': (82, 162, 132), 'white_glazed_terracotta': (210, 225, 215), 'exposed_cut_copper': (160, 120, 100), 'spruce_trapdoor': (110, 80, 50), 'dark_oak_trapdoor': (66, 43, 20), 'pointed_dripstone': (150, 120, 100), 'polished_diorite': (200, 201, 202), 'diorite_wall': (188, 188, 190), 'polished_diorite_stairs': (200, 201, 202), 'polished_diorite_slab': (200, 201, 202), 'bricks': (150, 90, 75), 'brick_wall': (150, 90, 75), 'brick_stairs': (150, 90, 75), 'brick_slab': (150, 90, 75), 'polished_granite': (175, 110, 90), 'polished_granite_stairs': (175, 110, 90), 'polished_granite_slab': (175, 110, 90), 'granite_wall': (160, 105, 85), 'chiseled_tuff_bricks': (110, 112, 104), 'tuff_bricks': (98, 100, 92), 'tuff_brick_wall': (98, 100, 92), 'polished_andesite': (135, 137, 136), 'polished_andesite_slab': (135, 137, 136), 'polished_deepslate': (72, 72, 74), 'polished_deepslate_stairs': (64, 64, 66), 'polished_deepslate_slab': (64, 64, 66), 'polished_deepslate_wall': (64, 64, 66), 'deepslate_tiles': (54, 54, 56), 'deepslate_tile_stairs': (54, 54, 56), 'polished_blackstone': (53, 48, 56), 'mud_bricks': (137, 104, 79), 'mud_brick_wall': (137, 104, 79), 'calcite': (223, 224, 220), 'blue_stained_glass': (60, 90, 190), 'beetroots': (150, 60, 50), 'sugar_cane': (130, 190, 90), 'oak_fence': (162, 130, 78), 'smoker': (90, 80, 70), 'cauldron': (60, 60, 65), 'grindstone': (140, 140, 140), 'fletching_table': (200, 180, 130), 'stonecutter': (120, 120, 120), 'brewing_stand': (120, 110, 90), 'smooth_sandstone_slab': (223, 214, 170), 'pumpkin': (200, 120, 30), 'carved_pumpkin': (200, 120, 30), 'melon': (110, 150, 40), 'oak_planks': (162, 130, 78), 'oak_sign': (162, 130, 78), 'smooth_stone': (160, 160, 160), 'ladder': (150, 110, 60), 'iron_door': (200, 200, 200), 'oak_door': (150, 120, 70), 'lily_pad': (32, 128, 48),
}
rs.COLORS.update(EXTRA_COLORS)


class World:
    def __init__(self):
        self.b = {}
        self.carved = set()
        self.reserved = set()                      # cells that must end up empty, whatever later passes add
        self.flow_ok = set()                       # water sources meant to flow out (farm streams)

    def set(self, x, y, z, name):
        if y > 319:                                # above the build limit: never written
            self.over = getattr(self, 'over', 0) + 1
            return
        if name is None:
            self.b.pop((x, y, z), None)
            self.carved.add((x, y, z))             # remembered so the region writer clears real ground here too
        else:
            self.b[(x, y, z)] = name if ':' in name else 'minecraft:' + name
            self.carved.discard((x, y, z))

    def keep_open(self, x, y, z):
        self.set(x, y, z, None)
        self.reserved.add((x, y, z))

    def get(self, x, y, z):
        return self.b.get((x, y, z))

    def box(self, x0, y0, z0, x1, y1, z1, name):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, name)

    def walls(self, x0, y0, z0, x1, y1, z1, name, floor=None, ceil=None, hollow=True):
        """Four walls of a room; optional floor and ceiling; the inside is cleared."""
        if hollow:
            self.box(x0 + 1, y0 + 1, z0 + 1, x1 - 1, y1 - 1, z1 - 1, AIR)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, z0, name)
                self.set(x, y, z1, name)
            for z in range(z0, z1 + 1):
                self.set(x0, y, z, name)
                self.set(x1, y, z, name)
        if floor:
            self.box(x0, y0, z0, x1, y0, z1, floor)
        if ceil:
            self.box(x0, y1, z0, x1, y1, z1, ceil)

    def windows(self, x0, z0, x1, z1, y, glass, step=4, h=3):
        """Tall windows punched every `step` blocks round a rectangle at height y."""
        for x in range(x0 + 2, x1 - 1, step):
            for dy in range(h):
                self.set(x, y + dy, z0, glass)
                self.set(x, y + dy, z1, glass)
        for z in range(z0 + 2, z1 - 1, step):
            for dy in range(h):
                self.set(x0, y + dy, z, glass)
                self.set(x1, y + dy, z, glass)

    def battlements(self, x0, y, z0, x1, z1, name):
        for x in range(x0, x1 + 1):
            if (x - x0) % 2 == 0:
                self.set(x, y, z0, name)
                self.set(x, y, z1, name)
        for z in range(z0, z1 + 1):
            if (z - z0) % 2 == 0:
                self.set(x0, y, z, name)
                self.set(x1, y, z, name)

    def gable_roof(self, x0, y, z0, x1, z1, name, along='x', trim=None):
        """A steep pitched roof over a rectangle, ridge running along x (or z)."""
        if along == 'x':
            half = (z1 - z0) // 2
            for k in range(half + 1):
                for x in range(x0 - 1, x1 + 2):
                    self.set(x, y + k, z0 + k, name)
                    self.set(x, y + k, z1 - k, name)
                for zz in range(z0 + k, z1 - k + 1):     # gable ends
                    self.set(x0 - 1, y + k, zz, trim or name)
                    self.set(x1 + 1, y + k, zz, trim or name)
        else:
            half = (x1 - x0) // 2
            for k in range(half + 1):
                for z in range(z0 - 1, z1 + 2):
                    self.set(x0 + k, y + k, z, name)
                    self.set(x1 - k, y + k, z, name)
                for xx in range(x0 + k, x1 - k + 1):
                    self.set(xx, y + k, z0 - 1, trim or name)
                    self.set(xx, y + k, z1 + 1, trim or name)

    def tower(self, cx, cz, y0, y1, r, wall, roof, tip=None, glass=None, crown=None):
        """Round tower with a steep cone roof."""
        for y in range(y0, y1 + 1):
            for x in range(cx - r, cx + r + 1):
                for z in range(cz - r, cz + r + 1):
                    d = math.hypot(x - cx, z - cz)
                    if d <= r + 0.5:
                        self.set(x, y, z, wall if d > r - 0.6 else AIR)
        if glass:
            for y in range(y0 + 4, y1 - 2, 6):
                for dy in range(3):
                    self.set(cx + r, y + dy, cz, glass)
                    self.set(cx, y + dy, cz + r, glass)
                    self.set(cx - r, y + dy, cz, glass)
                    self.set(cx, y + dy, cz - r, glass)
        if crown:
            for x in range(cx - r - 1, cx + r + 2):
                for z in range(cz - r - 1, cz + r + 2):
                    if r + 0.5 < math.hypot(x - cx, z - cz) <= r + 1.5 and (x + z) % 2 == 0:
                        self.set(x, y1 + 1, z, crown)
        rr = r + 1
        y = y1 + 1
        while rr >= 0:
            for _ in range(2):
                for x in range(cx - rr, cx + rr + 1):
                    for z in range(cz - rr, cz + rr + 1):
                        if rr - 0.6 < math.hypot(x - cx, z - cz) <= rr + 0.5 or rr == 0:
                            self.set(x, y, z, roof)
                y += 1
            rr -= 1
        if tip:
            for k in range(3):
                self.set(cx, y + k, cz, tip)
        return y

    def dome(self, cx, y0, cz, r, name, ring=None):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                for y in range(y0, y0 + r + 1):
                    d = math.sqrt((x - cx) ** 2 + (z - cz) ** 2 + (y - y0) ** 2)
                    if r - 1.0 < d <= r + 0.3:
                        self.set(x, y, z, name)
        if ring:
            for x in range(cx - r, cx + r + 1):
                for z in range(cz - r, cz + r + 1):
                    if r - 0.6 < math.hypot(x - cx, z - cz) <= r + 0.5:
                        self.set(x, y0, z, ring)

    def cut(self, cut_z):
        return {k: v for k, v in self.b.items() if k[2] <= cut_z}


def render(blocks, out, title, labels=(), size=1700, bg=((18, 18, 26), (58, 52, 70)), subtitle=None):
    """Isometric render (the Aurelia previews' painter) plus labelled callouts at block positions."""
    x0 = min(k[0] for k in blocks); y0 = min(k[1] for k in blocks); z0 = min(k[2] for k in blocks)
    shifted = {(x - x0, y - y0, z - z0): v for (x, y, z), v in blocks.items()}
    W = max(k[0] for k in shifted) + 1; H = max(k[1] for k in shifted) + 1; L = max(k[2] for k in shifted) + 1
    img = rs.draw(shifted, [], W, H, L, None, title=None, size=size, bg=bg, dots=False)
    scale = size / (W + L) / 1.05
    sx, sy = scale * math.cos(math.radians(30)), scale * 0.5
    ox, oy = L * sx + 20, 40 + H * scale

    def proj(x, y, z):
        return (ox + (x - x0 - (z - z0)) * sx, oy + (x - x0 + z - z0) * sy - (y - y0) * scale)

    d = ImageDraw.Draw(img)
    try:
        ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
        fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
        fl = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
    except OSError:
        ft = fs = fl = ImageFont.load_default()
    d.text((22, 16), title, fill=(255, 214, 150), font=ft)
    if subtitle:
        d.text((24, 60), subtitle, fill=(215, 210, 225), font=fs)
    for (x, y, z, text, dx, dy) in labels:
        px, py = proj(x + 0.5, y + 1, z + 0.5)
        tx, ty = px + dx, py + dy
        d.line([(px, py), (tx, ty)], fill=(255, 230, 170), width=2)
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 230, 170))
        bb = d.textbbox((tx, ty), text, font=fl)
        d.rectangle([bb[0] - 6, bb[1] - 4, bb[2] + 6, bb[3] + 4], fill=(20, 18, 28), outline=(255, 214, 150))
        d.text((tx, ty), text, fill=(255, 236, 200), font=fl)
    img.save(out)
    print('wrote', out, len(blocks), 'blocks')
