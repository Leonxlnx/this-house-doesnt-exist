"""Stone of the coffee nook in the tall run, exactly as wide as its cabinet. The oak sides stand on it, its front edge stands 8 mm in front of them, clear silicone closes the joint on three sides.
Origin: wall plane, middle of the nook (world 4.00, 4.86, 0), rot 180."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc, kitchen_common as kc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "counter_nook", "size": [0.80, 0.648, 0.92], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.7992):
    root = ctx.root("counter_nook"); x = w / 2; F = -0.648; xi, yi = 0.80 / 2 - kc.STUD - 0.0004, -0.0128          # inner faces of the oak lining (nook_cabinet)
    sc.slab(ctx, "stone", [(-x, F, 0, 1), (x, F, 0.003, 1), (x, 0, 0, 0), (-x, 0, 0, 0)], root, off=sc.CUTS["nook"])
    r = 0.0022; sec = [(-0.0004, 0.0001), (r, 0.0001), (r * 0.62, r * 0.17), (r * 0.30, r * 0.38), (r * 0.10, r * 0.70), (0.0, r), (-0.0004, r)]
    hl.sweep("bead", [(-xi, -0.637, 0.92), (-xi, yi, 0.92), (xi, yi, 0.92), (xi, -0.637, 0.92)], sec, mat=ctx.mat("surfaces_silicone"), parent=root)
    ctx.col(root, (w, 0.648, 0.04), (0, -0.324, 0.90)); return root
