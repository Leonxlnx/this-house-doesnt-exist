"""Chrome rod for hanging things to dry, between two cabinets. Origin: middle of the rod, along X. length: from side panel to side panel."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, range_common as rc
META = {"id": "hang_rail", "size": [1.49, 0.06, 0.06], "room": "f1_laundry"}

def build(ctx, seed=0, length=1.49):
    root = ctx.root("hang_rail"); m = ctx.mat("chrome"); L = length; hl.cyl("rod", 0.0130, L - 0.004, (-L / 2 + 0.002, 0, 0), m, root, 0, 32, axis="x")
    for s in (-1, 1):
        f = hl.lathe("flange", [(0.0310, 0), (0.0312, 0.0016), (0.0290, 0.0032), (0.0190, 0.0036), (0.0172, 0.0050), (0.0170, 0.0170), (0.0160, 0.0180), (0.0132, 0.0182)], (s * L / 2, 0, 0), m, root, 36, rot=(0, 0, 0 if s < 0 else 180), axis="x")
        for a in (-1, 1): q = rc.small_screw(ctx, "flange_screw", 0.0034, (0, 0, 0), m, None); q.parent = root; q.location = (s * (L / 2 - 0.0033), 0, a * 0.0245); q.rotation_euler = (0, 0, hl.RAD(90 * s) * -1)
    ctx.col(root, (L, 0.024, 0.024)); ctx.hs(root, {"name": "hanging rail", "body": "static", "mat": "metal"}); return root
