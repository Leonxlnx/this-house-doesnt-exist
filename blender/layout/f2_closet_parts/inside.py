"""Drawers of the closet: the three of the tower and what is free in the chest under the window (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f2_closet"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    C, M, W, D = "inside_clothes.", "inside_misc.", "closet_west", "closet_drawers"
    # tower, from below: sleep things, sport socks and swim things, underwear of the week
    K.fill(ctx, W, K.closet("west", 0, 0), [I(C + "pyjama", 0.28, 0.26, 4, n=0), I(C + "pyjama", 0.29, 0.27, -5, n=2), I(C + "pyjama", 0.76, 0.26, 91, n=1), I(C + "swim", 0.80, 0.86, 7, n=0), I(C + "swim", 0.80, 0.88, -9, n=2)], "cw0", seed=1)
    K.fill(ctx, W, K.closet("west", 0, 1), [I(C + "sock_flat", 0.14, 0.18, 3, n=0), I(C + "sock_flat", 0.15, 0.19, -8, n=1), I(C + "sock_flat", 0.36, 0.17, 6, n=2), I(C + "sock_flat", 0.37, 0.18, -3, n=0, seed=1), I(C + "sock_flat", 0.60, 0.20, 14, n=3)] + [I(C + "sock_roll", 0.14 + 0.22 * (q % 4), 0.54 + 0.17 * (q // 4), (8, -14, 96, 3, 170, 27, -5)[q], n=(3, 0, 5, 3, 1, 6, 2)[q]) for q in range(7)], "cw1", seed=2)
    K.fill(ctx, W, K.closet("west", 0, 2), [I(C + "boxer", 0.20, 0.24, 3, n=0, seed=1), I(C + "boxer", 0.21, 0.25, -6, n=1), I(C + "boxer", 0.20, 0.24, 9, n=2), I(C + "boxer", 0.56, 0.24, -4, n=1, seed=1), I(C + "boxer", 0.57, 0.25, 5, n=0, seed=2), I(C + "sock_roll", 0.88, 0.14, 84, n=0), I(C + "sock_roll", 0.90, 0.34, 100, n=2), I(M + "padlock", 0.88, 0.56, 30), I(C + "bra", 0.28, 0.72, 6, n=0, seed=1), I(C + "tights", 0.62, 0.70, -10, n=1), I(C + "brief", 0.84, 0.78, 8, n=3), I(C + "brief", 0.60, 0.90, 95, n=5)], "cw2", seed=3)
    # chest: the two deep drawers are empty until now, the others have one stack left of the middle
    K.fill(ctx, D, K.closet("drawers", 0, 0), [I("umbrella.folded", 0.94, 0.50, 1), I("inside_linen.tablecloth", 0.40, 0.50, 3, n=2), I(C + "pyjama", 0.40, 0.50, 7, n=1)], "cd0", seed=4)
    K.fill(ctx, D, K.closet("drawers", 1, 0), [I("gloves.work", 0.76, 0.42, 3), I("inside_linen.hand_towel", 0.20, 0.30, 88, n=2), I("inside_linen.hand_towel", 0.21, 0.31, 94, n=0), I(M + "shoe_polish", 0.14, 0.72, 0, n=0), I(M + "shoe_polish", 0.34, 0.76, 0, n=1), I(M + "string", 0.54, 0.68, 0)], "cd1", seed=5)
    r = lambda i, j: K.closet("drawers", i, j).part(0.545, 1.0)
    K.fill(ctx, D, r(0, 1), [I(C + "camisole", 0.48, 0.24, 92, n=0), I(C + "camisole", 0.50, 0.25, 84, n=2), I(C + "sock_roll", 0.30, 0.66, 10, n=6), I(C + "sock_roll", 0.70, 0.72, -20, n=7)], "c01", seed=6, share=True)
    K.fill(ctx, D, r(0, 2), [I(C + "brief", 0.32, 0.16, 4, n=0), I(C + "brief", 0.78, 0.20, 12, n=2), I(C + "brief", 0.34, 0.42, -9, n=4), I(C + "sock_flat", 0.62, 0.70, 88, n=2)], "c02", seed=7, share=True)
    K.fill(ctx, D, r(1, 1), [I(C + "tights", 0.32, 0.16, 5, n=0), I(C + "tights", 0.34, 0.42, -12, n=1), I(C + "sock_flat", 0.50, 0.76, 80, n=4)], "c11", seed=8, share=True)
    K.fill(ctx, D, r(1, 2), [I(C + "boxer", 0.5, 0.28, 2, n=2), I(C + "sock_roll", 0.34, 0.74, 15, n=2), I("card.gift", 0.78, 0.86, 20, n=0)], "c12", seed=9, share=True)
    K.fill(ctx, D, r(1, 3), [I("inside_makeup.mirror", 0.52, 0.76, 88), I("glasses.sun", 0.42, 0.14, 8, n=1, state="folded"), I(M + "tag_ring", 0.20, 0.40, 50), I("coins.few", 0.62, 0.48, 0, n=0), I("inside_makeup.lipstick", 0.30, 0.74, 70, n=1)], "c13", seed=10, share=True)
