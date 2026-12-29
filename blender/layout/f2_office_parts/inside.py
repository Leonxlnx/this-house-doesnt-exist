"""Drawers of Mark's desk in the office: pens and small stuff, cables that fit nothing, manuals and gym socks (part "drawers", cook/lanes/D/drawers.md). The pedestal is found by its asset; f2_office.py places it. The filing cabinet is full of hanging files already. Check: python blender/assets/small/inside_kit.py f2_office"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    M, O = "inside_misc.", "office/office_things."; p = K.find(ctx, "office/pedestal")
    if not p: return
    K.fill(ctx, p, K.pedestal(0), [I("calculator.", 0.20, 0.26, 4, n=1), I("pen.marker", 0.52, 0.10, 86, n=0), I("pen.marker", 0.56, 0.17, 95, n=1), I("pen.highlighter", 0.54, 0.25, 82, n=0), I("pen.click", 0.52, 0.33, 99, n=0), I("pen.permanent", 0.55, 0.41, 88, n=0), I("pen.pencil", 0.52, 0.49, 93, n=1), I("pen.pencil", 0.50, 0.56, 80, n=2), I("stationery.ruler", 0.48, 0.92, 1), I("note.pad", 0.20, 0.66, -8), I("note.pad", 0.21, 0.67, 14, seed=1),
        I("stationery.eraser", 0.88, 0.32, -20), I("clips.binder", 0.86, 0.46, 30), I("clips.binder", 0.90, 0.56, -45, seed=1), I("clips.clip", 0.70, 0.66, None, n=0), I("clips.clip", 0.76, 0.72, None, seed=1), I("clips.pin", 0.64, 0.74, None), I("usb_stick.", 0.50, 0.68, 25, n=0), I("usb_stick.", 0.44, 0.76, 160, n=1), I("card.business", 0.80, 0.80, 11, n=0), I("card.business", 0.81, 0.81, -16, n=1), I(M + "mint_tin", 0.60, 0.82, 6), I("coins.quarter", 0.36, 0.84, 0), I("battery.aa", 0.94, 0.70, 4, n=1)], "pd1", seed=1)
    K.fill(ctx, p, K.pedestal(1), [I("charger.cable", 0.23, 0.21, 8, n=0), I("charger.cable", 0.66, 0.20, 12, n=1), I(O + "ties", 0.30, 0.53, 6), I("stapler.staples", 0.84, 0.46, 78), I(M + "adapter", 0.92, 0.66, 12), I("glasses.sun", 0.27, 0.74, 7, state="folded"), I("earbuds.", 0.66, 0.60, 24), I("tape.clear", 0.88, 0.86, 0), I(M + "carabiner", 0.60, 0.80, 104, n=0), I("battery.nine", 0.12, 0.90, 80), I("coins.dime", 0.40, 0.92, 0), I("battery.coin", 0.80, 0.92, 0), I("desk_bits.twist_tie", 0.55, 0.92, None)], "pd2", seed=2)
    # the deep one: paper nobody throws away, and what he needs for the treadmill
    K.fill(ctx, p, K.pedestal(2), [I("notebook.spiral", 0.32, 0.34, 2, n=1), I("notebook.spiral", 0.33, 0.34, -1.5, n=0), I("tissues.flat", 0.36, 0.85, 1), I(M + "manual", 0.30, 0.32, 5), I(M + "manual", 0.31, 0.33, -7, seed=1), I("mail.envelope", 0.32, 0.34, 82, n=2), I("headphones.", 0.80, 0.28, 4, n=0), I("inside_clothes.sock_roll", 0.86, 0.64, 60, n=2), I(M + "whistle", 0.28, 0.30, 20)], "pd3", seed=3)
