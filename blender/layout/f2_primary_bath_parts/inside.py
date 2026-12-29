"""Drawers and bays of the double vanity in the primary bath: hers above, his below (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f2_primary_bath"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    V, B, A, T = "vanity_primary", "inside_bath.", "inside_makeup.", "toiletries."
    c = K.insert(ctx, V, K.vanity(0), "vanity", "mkp")
    if c:
        K.fill(ctx, V, c[0], [I(A + "brush", 0.30, 0.26, 3, n=0), I(A + "brush", 0.72, 0.28, -4, n=1), I(A + "powder_brush", 0.22, 0.74, 177), I(A + "mascara", 0.52, 0.76, 2, n=0), I(A + "mascara", 0.70, 0.78, -3, n=1)], "mk0", seed=1, share=True)
        K.fill(ctx, V, c[1], [I(A + "blush", 0.30, 0.24, 0, open=False), I(A + "blush", 0.72, 0.66, 0, open=True), I(A + "sponge", 0.24, 0.74, 20), I(A + "lipstick", 0.80, 0.18, 14, n=1)], "mk1", seed=2, share=True)
        K.fill(ctx, V, c[2], [I(B + "pins", 0.46, 0.78, 3), I(A + "lipstick", 0.16, 0.20, 3, n=0), I(A + "lipstick", 0.36, 0.24, -8, n=2), I(A + "lipstick", 0.55, 0.20, 170, n=3), I(B + "tweezers", 0.80, 0.30, 5), I(B + "clipper", 0.90, 0.76, 12)], "mk2", seed=3, share=True)
        K.fill(ctx, V, c[3], [I(A + "shadows", 0.5, 0.26, 90), I(A + "blush", 0.30, 0.82, 0, open=False, seed=1), I(T + "lip_balm", 0.78, 0.78, 6), I(A + "mascara", 0.94, 0.70, 178, n=2)], "mk3", seed=4, share=True)
        K.fill(ctx, V, c[4], [I(B + "floss", 0.22, 0.30, 5), I(B + "lens_case", 0.64, 0.22, -8), I(T + "hair_tie", 0.30, 0.76, 0, color=1), I(T + "hair_tie", 0.70, 0.74, 0, color=4), I(T + "claw_clip", 0.60, 0.66, 20, color=1)], "mk4", seed=5, share=True)
    K.fill(ctx, V, K.vanity(1), [I(A + "pouch", 0.30, 0.18, 4), I(A + "polish", 0.74, 0.10, 0, n=0), I(A + "polish", 0.84, 0.12, 0, n=1), I(A + "polish", 0.94, 0.16, 0, n=2), I(A + "polish", 0.80, 0.22, 0, n=3), I(A + "foundation", 0.92, 0.34, 20), I(T + "hand_cream", 0.70, 0.60, 8), I(B + "swabs", 0.18, 0.56, 6), I(B + "pads", 0.40, 0.70, 84), I(T + "hair_tie", 0.10, 0.88, 0, color=0)], "va1", seed=6)
    K.fill(ctx, V, K.vanity(2), [I(B + "razor", 0.16, 0.24, 6, n=0), I(B + "razor", 0.32, 0.30, -14, n=1), I(B + "razor_heads", 0.24, 0.62, 8), I(B + "comb", 0.50, 0.32, 5, n=0), I(B + "toothpaste_box", 0.30, 0.82, 3), I(B + "toothbrush", 0.64, 0.30, -3, n=2), I(T + "pill_bottle", 0.84, 0.18, 70, art=1, lying=True), I("inside_medicine.plasters_flat", 0.82, 0.46, 11), I(B + "floss", 0.70, 0.76, 40), I("coins.quarter", 0.90, 0.90, 0), I("inside_medicine.ointment", 0.62, 0.92, 176)], "va2", seed=7)
    K.fill(ctx, V, K.vanity(3), [I("inside_linen.washcloth", 0.22, 0.22, 4, n=0), I("inside_linen.washcloth", 0.23, 0.23, -7, n=1), I("inside_linen.washcloth", 0.22, 0.22, 10, n=0, seed=1), I("inside_linen.washcloth", 0.66, 0.24, -3, n=2), I(B + "soap_box", 0.24, 0.68, 6), I(B + "soap_box", 0.24, 0.86, -5, seed=1), I(T + "hairbrush", 0.62, 0.72, 80, color=1), I("inside_medicine.bandage", 0.90, 0.60, 20)], "va3", seed=8)
    # behind the doors: paper and tall bottles left, her hair things and his foam right
    K.fill(ctx, V, K.vanity_bay(-1), [I(B + "toilet_roll", 0.12, 0.76, 0), I(B + "toilet_roll", 0.34, 0.78, 0), I(B + "toilet_roll", 0.14, 0.42, 0), I("bottles.glass_cleaner", 0.86, 0.72, 70, level=0.7), I("cloths.sponge", 0.60, 0.24, -16, n=0), I(B + "lotion", 0.62, 0.66, 15, n=0)], "vbl", seed=9)
    K.fill(ctx, V, K.vanity_bay(1), [I(B + "dryer", 0.26, 0.40, 14, n=0), I(B + "hairspray", 0.60, 0.70, 0), I(B + "shave", 0.72, 0.78, 0), I(B + "deodorant", 0.84, 0.66, 12), I(B + "lotion", 0.70, 0.34, -24, n=1), I(B + "pads_stand", 0.90, 0.30, 0), I(A + "concealer", 0.52, 0.10, 40)], "vbr", seed=10)
