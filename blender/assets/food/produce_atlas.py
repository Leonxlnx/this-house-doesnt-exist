"""Where every picture of the pack food lies: name -> (sheet, x, y, w, h) in pixels of a 2048 sheet, y from the top. Plain Python, also read by cook/tools_b/produce_tex.py.
Sheets: scan_a, scan_b (skins of the CC0 scans), skin (skins drawn here), cut (cut faces), bread (crust and crumb), leaf (cut-outs with alpha), print (labels)."""
SIZE = 2048
MAT = {"scan_a": "produce_scan_a", "scan_b": "produce_scan_b", "skin": "produce_skin", "cut": "produce_cut", "bread": "produce_bread", "leaf": "produce_leaf", "print": "produce_print"}
R = {
    # ---- scans, the uv of the scan fills the cell
    "apple": ("scan_a", 0, 0, 1024, 1024), "lemon": ("scan_a", 1024, 0, 1024, 1024), "banana": ("scan_a", 0, 1024, 1024, 1024), "onion": ("scan_a", 1024, 1024, 1024, 1024),
    "avocado": ("scan_b", 0, 0, 1024, 1024), "croissant": ("scan_b", 1024, 0, 1024, 1024), "lime": ("scan_b", 0, 1024, 512, 512), "kiwi": ("scan_b", 512, 1024, 512, 512), "sweet_potato": ("scan_b", 1024, 1024, 512, 512), "pomegranate": ("scan_b", 1536, 1024, 512, 512),
    "bun": ("scan_b", 0, 1536, 512, 512), "ginger": ("scan_b", 512, 1536, 512, 512), "apple_green": ("scan_b", 1024, 1536, 512, 512), "onion_red": ("scan_b", 1536, 1536, 512, 512),
    # ---- drawn skins: u once round, v from the lower pole to the upper one
    "orange": ("skin", 0, 0, 1024, 512), "russet": ("skin", 1024, 0, 1024, 512), "garlic": ("skin", 0, 512, 512, 512), "tomato": ("skin", 512, 512, 512, 256), "potato_gold": ("skin", 512, 768, 512, 256),
    "pepper_red": ("skin", 1024, 512, 512, 256), "pepper_yellow": ("skin", 1024, 768, 512, 256), "pepper_green": ("skin", 1536, 512, 512, 256), "carrot": ("skin", 1536, 768, 512, 256),
    "broccoli": ("skin", 0, 1024, 512, 512), "stalk": ("skin", 512, 1024, 256, 512), "cheddar": ("skin", 768, 1024, 512, 512), "rind": ("skin", 1280, 1024, 512, 256), "egg_brown": ("skin", 1280, 1280, 512, 256), "film": ("skin", 1792, 1024, 256, 512),
    "egg_white": ("skin", 0, 1536, 512, 256), "egg_cream": ("skin", 0, 1792, 512, 256), "butter": ("skin", 512, 1536, 256, 256), "clove": ("skin", 512, 1792, 256, 256), "stem_green": ("skin", 768, 1536, 256, 256), "stem_dry": ("skin", 768, 1792, 256, 256),
    "pit": ("skin", 1536, 1536, 256, 256), "peel": ("skin", 1536, 1792, 256, 256), "pith": ("skin", 1792, 1536, 256, 256), "crumbs": ("skin", 1792, 1792, 256, 256), "pepper_in": ("skin", 1024, 1792, 256, 256), "blueberry": ("skin", 1280, 1792, 256, 256),
    # ---- cut faces: a disc that touches the edges of the cell at DISC, or a flat patch
    "lemon_x": ("cut", 0, 0, 512, 512), "orange_x": ("cut", 512, 0, 512, 512), "lime_x": ("cut", 1024, 0, 512, 512), "lemon_l": ("cut", 1536, 0, 512, 512), "apple_l": ("cut", 0, 512, 512, 512), "avocado_l": ("cut", 512, 512, 512, 512), "tomato_x": ("cut", 1024, 512, 512, 512), "onion_x": ("cut", 1536, 512, 512, 512),
    "onion_l": ("cut", 0, 1024, 512, 512), "kiwi_x": ("cut", 512, 1024, 512, 512), "cheddar_f": ("cut", 1024, 1024, 512, 512), "parmesan_f": ("cut", 1536, 1024, 512, 512), "pomegranate_x": ("cut", 512, 1536, 512, 512),
    "aril": ("cut", 0, 1536, 256, 256), "onion_red_x": ("cut", 256, 1536, 256, 256), "onion_red_l": ("cut", 0, 1792, 256, 256), "crystal": ("cut", 256, 1792, 256, 256),          # aril = skin of one pomegranate seed coat, crystal = broken parmesan in close view
    "lime_l": ("cut", 1024, 1536, 256, 256), "apple_x": ("cut", 1280, 1536, 256, 256), "potato_x": ("cut", 1024, 1792, 256, 256), "carrot_x": ("cut", 1280, 1792, 256, 256), "banana_x": ("cut", 1536, 1536, 256, 256), "garlic_x": ("cut", 1792, 1536, 256, 256), "sweet_potato_x": ("cut", 1536, 1792, 256, 256), "stalk_x": ("cut", 1792, 1792, 256, 256),
    # ---- bread: crust once round, crumb patches in real size (PATCH), edge = from the crust inwards
    "crust": ("bread", 0, 0, 2048, 960), "crust_edge": ("bread", 0, 960, 2048, 64), "crumb": ("bread", 0, 1024, 1024, 1024), "crust_cake": ("bread", 1024, 1024, 1024, 512), "crumb_cake": ("bread", 1024, 1536, 1024, 512),
    # ---- leaves with alpha, foot at the bottom
    "lettuce_a": ("leaf", 0, 0, 512, 1024), "lettuce_b": ("leaf", 512, 0, 512, 1024), "lettuce_c": ("leaf", 1024, 0, 512, 1024), "lettuce_d": ("leaf", 1536, 0, 512, 1024),
    "lettuce_e": ("leaf", 1024, 1536, 256, 512), "lettuce_f": ("leaf", 1280, 1536, 256, 512), "brocco_leaf": ("leaf", 512, 1024, 256, 512),
    "basil_a": ("leaf", 0, 1024, 256, 256), "basil_b": ("leaf", 256, 1024, 256, 256), "mint_a": ("leaf", 0, 1280, 256, 256), "mint_b": ("leaf", 256, 1280, 256, 256), "parsley_a": ("leaf", 768, 1024, 256, 256), "parsley_b": ("leaf", 768, 1280, 256, 256),
    "onion_flake": ("leaf", 1024, 1024, 512, 512), "onion_flake_b": ("leaf", 1536, 1024, 512, 512), "onion_flake_c": ("leaf", 1536, 1536, 256, 256), "onion_flake_d": ("leaf", 1792, 1536, 256, 256), "garlic_flake": ("leaf", 0, 1536, 512, 512), "garlic_flake_b": ("leaf", 512, 1536, 512, 512), "garlic_flake_c": ("leaf", 1536, 1792, 256, 256),
    # ---- print
    "eggs_top": ("print", 0, 0, 1536, 448), "eggs_front": ("print", 0, 448, 1536, 128), "butter_wrap": ("print", 0, 576, 1024, 1024), "cheddar_label": ("print", 1024, 576, 768, 448), "parmesan_label": ("print", 1024, 1024, 512, 384), "eggs_side": ("print", 1536, 0, 512, 128), "bread_tag": ("print", 1536, 128, 512, 256),
    "plu_0": ("print", 1024, 1408, 160, 160), "plu_1": ("print", 1184, 1408, 160, 160), "plu_2": ("print", 1344, 1408, 160, 160), "plu_3": ("print", 1504, 1408, 160, 160), "band_label": ("print", 0, 1600, 1024, 128), "berry_label": ("print", 1024, 1600, 512, 256),
}
# plain colours in the free block of the skin sheet: 8 by 8 patches of 64 pixels at (1024, 1536)
PLAIN = ["rubber_blue", "rubber_violet", "twist_white", "wire", "white", "cream", "black", "brown", "red", "yellow", "green", "leaf", "seed_apple", "seed_lemon", "seed_tomato", "seed_melon", "steel", "handle", "handle_dark", "ceramic", "glaze_blue", "wax_red", "tan", "grey", "foil", "sage", "peel_banana_in", "peel_orange_in", "char", "honey", "salt", "pepper"]
DISC = 0.97                      # share of the cell that the disc of a cut face covers
PATCH = {"crumb": (0.160, 0.160), "crumb_cake": (0.165, 0.0825), "cheddar": (0.080, 0.080), "cheddar_f": (0.080, 0.080), "parmesan_f": (0.110, 0.110), "butter": (0.040, 0.040), "broccoli": (0.060, 0.060), "stalk": (0.040, 0.080), "film": (0.05, 0.10), "crust_edge": (0.36, 0.010), "rind": (0.16, 0.08)}          # metres a flat patch covers

def cell(name, inset=1.5):
    """(material, u0, v0, u1, v1) with v upwards, as in Blender."""
    if name in PLAIN:
        i = PLAIN.index(name); s, x, y, w, h = "skin", 1024 + (i % 8) * 64, 1536 + (i // 8) * 64, 64, 64; inset = 8
    else: s, x, y, w, h = R[name]
    return MAT[s], (x + inset) / SIZE, 1 - (y + h - inset) / SIZE, (x + w - inset) / SIZE, 1 - (y + inset) / SIZE

def disc(name):
    """Centre and radius of a cut face in uv, for the cutting behaviour of the app: (material, u, v, radius)."""
    m, u0, v0, u1, v1 = cell(name, 0); return m, (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 * DISC

if __name__ == "__main__":       # no two pictures may overlap
    A = [(k, *v) for k, v in R.items()] + [("plain", "skin", 1024, 1536, 512, 256)]
    for i, a in enumerate(A):
        assert a[2] + a[4] <= SIZE and a[3] + a[5] <= SIZE, a
        for b in A[i + 1:]: assert a[1] != b[1] or a[2] + a[4] <= b[2] or b[2] + b[4] <= a[2] or a[3] + a[5] <= b[3] or b[3] + b[5] <= a[3], (a, b)
    print(len(A), "pictures, none overlaps")
