"""Fridge niche of the tall run, 0.95 wide and 1.80 high: a finished panel on each side that runs to the floor, flush with the doors beside it, and a
bridge cabinet above. side: thickness of the panels. A 0.91 wide fridge keeps 6 mm of air left and right and 20 mm on top. The fridge is an asset of its own."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "fridge_surround", "size": [0.95, 0.66, 2.52], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.95, color=cc.WHITE, niche=1.80, side=0.0140, label="fridge top"):
    root = cc.tall(ctx, "fridge_surround", w, shelves=(2.180,), z0=niche, kick=False, color=color); yf = cc.TF; m = cc.paint(ctx, color); D = cc.TALL_D - cc.T; F = cc.TALL_D; z1 = cc.TALL_LINE - cc.G / 2
    for s in (-1, 1): hl.box("side_panel", (side - 0.001, F, z1), (s * (w / 2 - side / 2 - 0.0005), 0, z1 / 2), m, root, 0.0016, grain="z", seed=5 + s); ctx.col(root, (side, F, z1), (s * (w / 2 - side / 2), 0, z1 / 2))
    iw = w - 2 * side; hl.box("ceiling_skin", (iw, D, 0.0025), (0, cc.T / 2, niche - 0.00125), m, root, 0.0004, grain="x")
    hl.box("rail", (iw - 0.001, cc.T - 0.001, z1 - niche + 0.002), (0, yf - cc.T / 2 + 0.0005, (niche - 0.002 + z1) / 2), m, root, 0.0014, grain="x", seed=8)
    cc.bores(ctx, root, w, yf + 0.037, 0.26, [(2.19, 5)])
    cc.doors2(ctx, root, "top", w, cc.TALL_LINE, cc.TALL_TOP, yf, color, "bottom", label)
    return root
