"""Thick white-oak wall shelf on hidden steel rods: 48 mm, solid, two staves, end grain at the free end. Origin: wall plane, middle of the length, TOP surface at z=0. Front faces -Y."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "floating_shelf", "size": [1.70, 0.25, 0.048], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=1.70, d=0.25, t=0.048):
    root = ctx.root("floating_shelf"); cuts = (-0.012 - 0.02 * (seed % 2),) if d < 0.3 else (-0.05, 0.06)
    cc.board(ctx, "shelf", (w, d - 0.0008, t), (0, -d / 2 - 0.0004, -t / 2), root, "x", cuts=cuts, seed=80 + seed, bev=0.0020)
    ctx.col(root, (w, d, t), (0, -d / 2, -t / 2)); return root
