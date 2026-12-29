"""Nightstands and dresser of the primary bedroom. What f2_primary.py put into them stays; this fills the rest (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f2_primary"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def nightstands(ctx):
    M, T, H, B = "inside_misc.", "toiletries.", "inside_medicine.", "inside_bath."
    t, b = K.nightstand(0), K.nightstand(1); x = lambda v: (v - t.x0) / (t.x1 - t.x0)
    # Jess (l): cream at (-.13, .01) and a book at (.09, 0) are there: 0.17 x 0.24 x 0.03 turned by 84 degrees
    K.fill(ctx, "nightstand_l", t, [I(T + "lip_balm", 0.10, 0.12, 20), I(T + "hair_tie", 0.24, 0.12, 0, color=1), I(T + "hair_tie", 0.10, 0.84, 0, color=4), I("pen.stick", 0.75, 0.93, 3, n=0), I(H + "strip", 0.86, 0.16, 5), I("clips.pin", 0.36, 0.10, 30)], "nl1", seed=1, share=True, solid=((-0.190, -0.070, -0.058, 0.078, 0.075), (-0.050, 0.225, -0.116, 0.116, 0.045)))
    K.fill(ctx, "nightstand_l", b, [I("mail.envelope", 0.32, 0.26, 4, n=2), I("mail.envelope", 0.33, 0.27, -6, n=1), I("card.postcard", 0.30, 0.28, 13), I("notebook.journal", 0.80, 0.42, 5, n=2), I("charger.cable", 0.24, 0.76, 12, n=1), I(M + "mint_tin", 0.80, 0.42, 18), I("card.photo", 0.55, 0.62, -20, n=2), I("glasses.reading", 0.66, 0.90, 5, n=0, state="folded"), I(H + "vitamins", 0.95, 0.90, 0)], "nl0", seed=2)
    # Mark (r): watch at (.12, 0), book at (-.08, 0)
    K.fill(ctx, "nightstand_r", t, [I("coins.quarter", 0.94, 0.12, 0), I("coins.nickel", 0.88, 0.20, 0), I("coins.penny", 0.96, 0.24, 0), I("coins.dime", 0.90, 0.32, 0), I("pen.pencil", 0.72, 0.94, 4, n=2), I(T + "pill_bottle", 0.90, 0.72, 78, art=0, lying=True), I("earbuds.", 0.74, 0.10, 12, n=1), I(M + "tag_ring", 0.60, 0.08, 60)], "nr1", seed=3, share=True, solid=((-0.215, 0.050, -0.110, 0.110, 0.045), (0.075, 0.165, -0.045, 0.045, 0.070)))
    K.fill(ctx, "nightstand_r", b, [I("charger.cable", 0.22, 0.30, 8, n=0), I("toiletries.hair_tie", 0.10, 0.80, 0, color=0), I(M + "adapter", 0.50, 0.14, 0), I("charger.plug", 0.52, 0.40, 14), I(M + "manual", 0.80, 0.42, 6), I("receipt.", 0.78, 0.44, 12, n=0, size=(0.090, 0.200, 0.022)), I("flashlight.metal", 0.74, 0.92, 4), I("battery.aa", 0.52, 0.70, 60, n=1), I("usb_stick.", 0.50, 0.86, 22, n=1)], "nr0", seed=4)

def dresser(ctx):
    """Free places beside the folded clothes: socks and underwear once stood in rows."""
    C, M = "inside_clothes.", "inside_misc."; D = "dresser"
    # top right, beside the two shirts: his socks and boxers
    K.fill(ctx, D, K.dresser(2, 1).part(0.515, 1.0), [I(C + "sock_roll", 0.18 + 0.33 * (q % 3), 0.10 + 0.22 * (q // 3), (2, -6, 5, 178, -3, 4)[q], n=(0, 1, 0, 2, 3, 0, 1)[q]) for q in range(6)] + [I(C + "boxer", 0.32, 0.90, 90, n=0), I(C + "boxer", 0.33, 0.89, 92, n=1), I(C + "sock_flat", 0.94, 0.90, 2, n=3)], "d21", seed=1, share=True)
    # middle left: the oat knits lie in the middle, hers on both sides
    K.fill(ctx, D, K.dresser(1, 0).part(0.0, 0.275), [I(C + "tights", 0.40, 0.12, 6, n=0), I(C + "tights", 0.62, 0.40, -8, n=1), I(C + "sock_roll", 0.34, 0.66, 5, n=4), I(C + "sock_roll", 0.62, 0.92, -4, n=5)], "d10", seed=2, share=True)
    K.fill(ctx, D, K.dresser(1, 0).part(0.725, 1.0), [I(C + "sock_roll", 0.36, 0.14, -7, n=6), I(C + "sock_roll", 0.60, 0.36, 88, n=7), I(C + "sock_flat", 0.46, 0.74, 8, n=5), I(C + "sock_flat", 0.48, 0.75, -11, n=4)], "d1r", seed=3, share=True)
    # middle right, beside the sweatshirts: underwear in two rows that slid into each other
    K.fill(ctx, D, K.dresser(1, 1).part(0.0, 0.485), [I(C + "bra", 0.30, 0.17, 2, n=0), I(C + "bra", 0.30, 0.55, -2.5, n=1)] + [I(C + "brief", (0.86, 0.87, 0.86, 0.87, 0.86, 0.86)[q], (0.16, 0.45, 0.80, 0.17, 0.79, 0.46)[q], (89, 91, 88, 93, 85, 90)[q], n=q) for q in range(6)], "d11", seed=4, share=True)
    # bottom right, beside the jeans
    K.fill(ctx, D, K.dresser(0, 1).part(0.515, 1.0), [I(C + "pyjama", 0.46, 0.34, 86, n=0), I(C + "pyjama", 0.48, 0.35, 95, n=1), I(C + "swim", 0.40, 0.84, 6, n=0), I(C + "swim", 0.84, 0.86, -20, n=1)], "d01", seed=5, share=True)
    # bottom left: winter and holidays. Under the pyjamas the puzzle for Nora's birthday
    K.fill(ctx, D, K.dresser(0, 0), [I("games.puzzle_box", 0.28, 0.42, 3, art=1), I(C + "pyjama", 0.27, 0.40, 88, n=2), I(C + "camisole", 0.64, 0.26, 5, n=0), I(C + "camisole", 0.65, 0.27, -7, n=1), I(C + "camisole", 0.64, 0.26, 12, n=2), I(C + "swim", 0.90, 0.22, 90, n=2), I(C + "sock_one", 0.66, 0.74, 78, n=0), I(C + "sock_one", 0.88, 0.70, 12, n=3), I(C + "sock_roll", 0.60, 0.92, 4, n=1, seed=2)], "d00", seed=6)

def place(ctx): nightstands(ctx); dresser(ctx)
