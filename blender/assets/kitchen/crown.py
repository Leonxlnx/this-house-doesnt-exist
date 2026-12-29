"""Crown moulding on top of a cabinet run: riser, step, cove, bead and top fillet, 100 mm high, with its mitres, a scarf joint every 2.4 m and caulk at the wall.
Origin: wall plane, middle of the run, z=0 = top of the cabinets. w: width of the run, d: depth to the front plane of the doors.
left / right: True where the run ends free (the moulding turns back to the wall there)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "crown", "size": [2.0, 0.40, 0.10], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=2.0, d=0.34, left=True, right=True, color=cc.WHITE):
    root = ctx.root("crown"); x = w / 2; P = ([(-x, -0.001, 0)] if left else []) + [(-x, -d, 0), (x, -d, 0)] + ([(x, -0.001, 0)] if right else []); k = 1 if left else 0
    cc.moulding(ctx, "crown", P, cc.CROWN, color, root); n = int(w // 2.4); cc.joints(ctx, "joints", P, cc.CROWN, root, [(k, w * 0.56 if n == 1 else 2.4 * (i + 1)) for i in range(n)], (0, -1))
    ctx.col(root, (w + 0.08, d + 0.05, 0.10), (0, -d / 2 - 0.02, 0.05)); return root
