"""North counter, two pieces left and right of the range. Origin: wall plane at the middle of the range (world 2.90, 11.70, 0). Front edge at y=-0.64."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "counter_north", "size": [3.88, 0.64, 0.92], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0):
    root = ctx.root("counter_north"); F = -0.64; X0 = -2.16; g = 0.0006
    sc.slab(ctx, "stone_l", [(X0 + g, F, 0, 1), (-0.460, F, 0.003, 1), (-0.460, 0, 0, 0), (X0 + g, 0, 0, 0)], root, off=sc.CUTS["north_l"])
    sc.slab(ctx, "stone_r", [(0.460, F, 0.003, 1), (1.72, F, 0.004, 1), (1.72, 0, 0, 0), (0.460, 0, 0, 1)], root, off=sc.CUTS["north_r"])
    sc.seam(ctx, "seam", (X0 + g / 2, F + 0.0018), (X0 + g / 2, -0.002), root, g)          # starts in the inside corner of the L
    for x0, x1 in ((X0, -0.460), (0.460, 1.72)): ctx.col(root, (x1 - x0, 0.64, 0.04), ((x0 + x1) / 2, F / 2, 0.90))
    return root
