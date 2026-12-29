"""What is in the two drawers of the console in the foyer (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f1_foyer"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    M, C = "inside_misc.", "console_foyer"
    # left: what one grabs on the way out. The dog lead lies on top of everything else that is flat
    K.fill(ctx, C, K.console("foyer", -1), [I("dog_things.leash", 0.30, 0.60, 3), I("glasses.sun", 0.94, 0.56, 88, state="folded"), I(M + "waste_bags", 0.80, 0.14, 8), I(M + "waste_bags", 0.90, 0.30, 100, n=1), I("toiletries.lip_balm", 0.70, 0.30, 40), I("coins.quarter", 0.60, 0.88, 0), I("coins.dime", 0.67, 0.92, 0), I("coins.penny", 0.10, 0.08, 0), I(M + "tag_ring", 0.92, 0.90, 30)], "fl", seed=1)
    # right: post things. Stamps, envelopes, pens that nearly work, Mark's old wallet, one key nobody knows
    K.fill(ctx, C, K.console("foyer", 1), [I("mail.envelope", 0.32, 0.26, 5, n=0), I("mail.envelope", 0.33, 0.28, -7, n=3), I(M + "stamps", 0.22, 0.30, 12), I("wallet.", 0.82, 0.26, -14, n=1), I("pen.click", 0.30, 0.62, 4, n=1), I("pen.stick", 0.34, 0.74, -11, n=2), I("tape.clear", 0.88, 0.62, 0), I(M + "mint_tin", 0.66, 0.80, 25), I("key.", 0.62, 0.52, 200, n=2), I("key.", 0.55, 0.46, 75, n=1), I("card.business", 0.80, 0.86, 9, n=2), I("card.loyalty", 0.78, 0.88, -18), I("battery.aaa", 0.12, 0.92, 15, n=1), I("clips.clip", 0.45, 0.90, 60), I(M + "ticket", 0.10, 0.70, 97), I("inside_medicine.strip", 0.5, 0.94, 8)], "fr", seed=2)
