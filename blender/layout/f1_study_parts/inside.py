"""Cupboards at the foot of the library: binders, albums, sheet music for lessons, the good camera (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f1_study"""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I

def place(ctx):
    M, B = "inside_misc.", "library"
    K.fill(ctx, B, K.library(0, 0), [I(M + "binder", 0.24, 0.55, 3, n=0), I(M + "binder", 0.25, 0.56, -4, n=1), I(M + "binder", 0.24, 0.54, 6, n=2), I("mail.stack", 0.72, 0.42, 5), I("mail.stack", 0.73, 0.43, -8, seed=1), I("calculator.", 0.72, 0.42, 20, n=1)], "l0a", seed=1)
    K.fill(ctx, B, K.library(0, 1), [I("notebook.spiral", 0.20, 0.50, 3, n=0), I("notebook.composition", 0.21, 0.52, -6, n=0), I("notebook.spiral", 0.20, 0.50, 8, n=1), I("notebook.journal", 0.48, 0.46, -10, n=0), I("notebook.journal", 0.49, 0.47, 4, n=1), I("stapler.staples", 0.68, 0.20, 12), I("tape.dispenser", 0.76, 0.52, 24), I("pen.highlighter", 0.66, 0.80, 5, n=0), I("pen.marker", 0.80, 0.84, -14, n=1), I("clips.band_ball", 0.93, 0.24, 0)], "l0b", seed=2)
    # her lessons: editions, loose sheets, a book for the little ones, stickers
    K.fill(ctx, B, K.library(1, 0), [I("magazine.", 0.24, 0.42, 3, n=0), I("magazine.", 0.25, 0.43, -5, n=2), I("notebook.composition", 0.24, 0.42, 9, n=1), I("sheet.", 0.25, 0.42, 84, n=0), I(M + "binder", 0.72, 0.52, -4, n=1, seed=1), I(M + "binder", 0.73, 0.53, 3, n=0, seed=2), I(M + "whistle", 0.50, 0.12, 30)], "l1a", seed=3)
    K.fill(ctx, B, K.library(1, 1), [I("tissues.flat", 0.18, 0.26, 6), I("toys.crayon_box", 0.44, 0.30, 14, seed=1), I("pen.crayon_pencil", 0.52, 0.68, 20, n=0), I("pen.crayon_pencil", 0.55, 0.72, -8, n=2), I("note.jotter", 0.74, 0.40, 7), I("note.index", 0.74, 0.40, -12, n=0), I("games.cards", 0.16, 0.78, 11), I("inside_wraps.straws", 0.92, 0.45, 3), I("yarn.ball", 0.92, 0.84, 0, color=0)], "l1b", seed=4)
    # pictures
    K.fill(ctx, B, K.library(3, 0), [I(M + "album", 0.24, 0.52, 2, n=0, seed=1), I(M + "album", 0.25, 0.53, -5, n=1, seed=1), I(M + "album", 0.24, 0.52, 7, n=2), I("extension_cord.coil", 0.73, 0.50, 3, turns=4)], "l3a", seed=5)
    K.fill(ctx, B, K.library(3, 1), [I(M + "camera", 0.12, 0.24, 8), I(M + "camera", 0.14, 0.62, -30, seed=1), I("card.photo", 0.38, 0.30, 4, n=0), I("card.photo", 0.39, 0.32, -9, n=2), I("card.photo", 0.38, 0.31, 17, n=1), I("card.postcard", 0.37, 0.32, -28), I(M + "film", 0.66, 0.40, 88, n=2), I(M + "film", 0.67, 0.41, 95, n=0), I("battery.nine", 0.52, 0.74, 10), I("usb_stick.", 0.60, 0.88, 40, n=0), I(M + "disc", 0.88, 0.32, 0, n=0), I(M + "disc", 0.89, 0.34, 0, n=1), I("glasses.reading", 0.86, 0.80, 8, n=2, state="folded")], "l3b", seed=6)
    # what has no place anywhere: parcel tape, string, wrapping things, a puzzle nobody finished
    K.fill(ctx, B, K.library(4, 0), [I("games.puzzle_box", 0.25, 0.42, 5, art=0), I("tape_rolls.packing", 0.62, 0.30, 0), I("tape_rolls.masking", 0.80, 0.34, 0), I(M + "string", 0.62, 0.70, 0), I("light_bulbs.box", 0.90, 0.72, 11)], "l4a", seed=7)
    K.fill(ctx, B, K.library(4, 1), [I("tablet.bare", 0.18, 0.44, 4, n=0), I("charger.cable", 0.18, 0.46, 30, n=0), I("headphones.", 0.46, 0.46, -14, n=0), I("mail.envelope", 0.74, 0.24, 3, n=2), I("mail.envelope", 0.75, 0.25, -5, n=0), I("mail.envelope", 0.73, 0.26, 9, n=1), I(M + "stamps", 0.74, 0.26, 21, seed=1), I("scissors.", 0.76, 0.70, 8, n=0), I("stationery.ruler", 0.70, 0.90, 2), I("stationery.correction", 0.94, 0.62, 60)], "l4b", seed=8)
    # the box under the lid of the piano bench holds two editions already
