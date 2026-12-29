"""Finished ends of cabinet runs.
kind "tall": shaker end of the tall run (w = depth 0.66, h 2.52), back at y=0, standing on the floor, seen side -Y.
kind "corner": L-shaped filler where the west and the north base run meet, not rotated: origin = inner corner of the two front planes, room towards +X, -Y.
It stands 17 mm behind the fronts, so the edges of the doors beside it show as in a real corner.
west: width of its west leg (0.0185 when the last west cabinet ends at y 11.06, 0.0535 when it ends at 11.025).
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "end_panel", "size": [0.66, 0.02, 2.52], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, kind="tall", w=0.66, h=2.52, color=cc.WHITE, west=0.0185, back=0.017):
    root = ctx.root("end_panel"); m = cc.paint(ctx, color)
    if kind == "tall":
        cc.panelling(ctx, "panel", w, h, color, (0, 0, 0), root, 0, 1, rails=(0.90, cc.TALL_LINE), stile=0.085, rail=0.085, foot=0.19)
        cc.moulding(ctx, "plinth", [(-w / 2 + 0.0012, -cc.T, 0), (w / 2 - 0.0012, -cc.T, 0)], cc.PLINTH, color, root); ctx.col(root, (w, cc.T, h), (0, -cc.T / 2, h / 2)); return root
    z0, H = cc.KICK, kc.BASE_H; zc, hh = (z0 + H) / 2, H - z0 - 0.0015; q = back; o = lambda n, sx, sy, sz, x, y, z: hl.box(n, (sx, sy, sz), (x, y, z), m, root, 0.0015, grain="z")
    # west leg looks to +X at x = -back, north leg looks to -Y at y = +back; each ends where the cabinet beside it begins
    y0, y1 = -west + 0.0004, q + 0.007; o("west", 0.019, y1 - y0, hh, -q - 0.0095, (y0 + y1) / 2, zc); o("north", 0.0184 + q + 0.0002, 0.019, hh, (0.0184 - q - 0.0002) / 2, q + 0.0095, zc)
    zk = z0 - 0.002; o("kick_w", 0.016, west + 0.1045, zk, -0.095, (0.1015 - west) / 2, zk / 2); o("kick_n", 0.107, 0.016, zk, -0.0335, 0.095, zk / 2)
    ctx.col(root, (0.06, 0.06, H), (-0.03 - q / 2, 0.03 + q / 2, H / 2)); return root
