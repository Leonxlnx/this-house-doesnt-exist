"""Island stone, one slab 2.90 x 1.30 with a 40 mm built-up edge. Origin: middle of the island on the floor, same frame as kitchen/island (rot -90)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "island_top", "size": [2.90, 1.30, 0.92], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=2.90, d=1.30):
    root = ctx.root("island_top"); x, y = w / 2, d / 2; r = 0.008
    sc.slab(ctx, "stone", [(-x, -y, r, 1), (x, -y, r, 1), (x, y, r, 1), (-x, y, r, 1)], root, r=0.0018, off=sc.CUTS["island"])
    ctx.col(root, (w, d, 0.04), (0, 0, 0.90)); return root
