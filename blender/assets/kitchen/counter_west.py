"""West counter: white quartz with a 40 mm built-up edge, cut out for the apron sink. Two slabs, the seam is far from the sink (world y 9.30) and the veins run on across it.
Origin: wall plane at the middle of the sink (world 0.10, 8.00, 0), rot 90. Local x runs north, the front edge is at y=-0.64."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "counter_west", "size": [5.22, 0.64, 0.92], "room": "f1_kitchen"}
CUT_X, CUT_Y, SEAM = 0.404, -0.154, 1.30        # sink cut-out: half width, back edge; seam between the two slabs

@lean.on
def build(ctx, seed=0):
    root = ctx.root("counter_west"); g = 0.0003; F = -0.64
    sc.slab(ctx, "stone_a", [(-1.52, F, 0.004, 1), (-CUT_X, F, 0.010, 1), (-CUT_X, CUT_Y, 0.012, 1), (CUT_X, CUT_Y, 0.012, 1), (CUT_X, F, 0.010, 1), (SEAM - g, F, 0, 0), (SEAM - g, 0, 0, 0), (-1.52, 0, 0, 1)], root, off=sc.CUTS["west_a"])
    sc.slab(ctx, "stone_b", [(SEAM + g, F, 0, 1), (3.06, F, 0, 0, "L"), (3.70, F, 0, 0), (3.70, 0, 0, 0), (SEAM + g, 0, 0, 0)], root, off=sc.CUTS["west_b"])
    sc.seam(ctx, "seam", (SEAM, F), (SEAM, -0.002), root, 2 * g, front=True)
    for x0, x1, y0 in ((-1.52, -CUT_X, F), (-CUT_X, CUT_X, CUT_Y), (CUT_X, 3.70, F)): ctx.col(root, (x1 - x0, -y0, 0.04), ((x0 + x1) / 2, y0 / 2, 0.90))
    return root
