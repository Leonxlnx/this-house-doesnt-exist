"""Drawers and bays of the vanity in the children's bath: Nora left, Theo wherever he drops it (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f2_hallbath"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    V, B, A, T, H = "vanity_hall", "inside_bath.", "inside_makeup.", "toiletries.", "inside_medicine."
    K.fill(ctx, V, K.vanity(0), [I(B + "toothpaste", 0.26, 0.12, 5), I(B + "toothpaste", 0.70, 0.16, 172, seed=1), I(B + "toothbrush", 0.10, 0.52, 4, n=0), I(B + "toothbrush", 0.20, 0.54, -7, n=1), I(B + "floss", 0.36, 0.40, 12), I(B + "comb", 0.50, 0.55, 8, n=1), I(B + "elastics", 0.72, 0.44, 5), I(B + "pins", 0.80, 0.76, -10), I(T + "hair_tie", 0.40, 0.80, 0, color=2), I(T + "hair_tie", 0.55, 0.88, 0, color=3), I("toys.car", 0.16, 0.90, 60, model=0), I(T + "lip_balm", 0.92, 0.56, 80)], "hv0", seed=1)
    # the drawer Theo knows best
    K.fill(ctx, V, K.vanity(1), [I(H + "plasters", 0.20, 0.14, 6), I(H + "plasters", 0.52, 0.18, -22, seed=1), I(H + "strip", 0.34, 0.34, 35), I(H + "strip", 0.44, 0.40, -50, seed=1), I(H + "strip", 0.24, 0.42, 80, seed=2), I(H + "ointment", 0.74, 0.36, 12), I(H + "thermometer", 0.10, 0.60, 5), I(H + "bandage", 0.86, 0.14, 30), I(H + "cold_pack", 0.56, 0.76, 6), I(B + "swabs", 0.14, 0.88, 9), I(H + "drops", 0.86, 0.58, 96), I(B + "tweezers", 0.26, 0.66, 24)], "hv1", seed=2)
    K.fill(ctx, V, K.vanity(2), [I(T + "hairbrush", 0.18, 0.34, 6, color=2), I(T + "hairbrush", 0.42, 0.36, 186, color=0), I(T + "claw_clip", 0.70, 0.12, 12, color=2), I(T + "claw_clip", 0.86, 0.26, 70, color=3), I(A + "polish", 0.64, 0.34, 0, n=4), I(A + "polish", 0.74, 0.38, 0, n=2), I(A + "pouch", 0.66, 0.66, -5, n=1), I(T + "hair_tie", 0.12, 0.80, 0, color=4), I(T + "hair_tie", 0.24, 0.88, 0, color=1)], "hv2", seed=3)
    K.fill(ctx, V, K.vanity(3), [I("inside_linen.washcloth", 0.22, 0.24, -5, n=2), I("inside_linen.washcloth", 0.23, 0.25, 8, n=0, seed=1), I("inside_linen.washcloth", 0.64, 0.22, 3, n=1), I("inside_linen.washcloth", 0.65, 0.23, -12, n=2, seed=1), I("inside_bath.toothpaste_box", 0.28, 0.66, 4), I("inside_bath.toothpaste_box", 0.29, 0.67, -3, seed=1), I("inside_clothes.sock_one", 0.76, 0.68, 34, n=2)], "hv3", seed=4)
    K.fill(ctx, V, K.vanity_bay(-1), [I(B + "dryer", 0.74, 0.28, 2, n=1), I(B + "toilet_roll", 0.12, 0.76, 0), I(B + "toilet_roll", 0.33, 0.80, 0), I(B + "toilet_roll", 0.15, 0.46, 0), I(B + "toilet_roll", 0.55, 0.78, 0), I(B + "lotion", 0.80, 0.72, 30, n=1), I("cloths.sponge", 0.10, 0.12, 14, n=1)], "hbl", seed=5)
    K.fill(ctx, V, K.vanity_bay(1), [I("inside_sink.caddy", 0.26, 0.62, 8), I("bottles.bleach", 0.62, 0.74, -14, level=0.5), I("cloths.sponge", 0.82, 0.30, -8, n=0), I("balls.bouncy", 0.92, 0.70, 0, color=1), I("tissues.cube", 0.58, 0.24, 10)], "hbr", seed=6)
