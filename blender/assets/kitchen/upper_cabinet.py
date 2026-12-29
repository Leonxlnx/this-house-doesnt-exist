"""Wall cabinet of the north run, frameless, full overlay. Origin: wall plane (y=0), centre of the width, bottom at z=0 (mount at 1.42). Front faces -Y.
kind: doors2 | glass (glazed doors, oak veneer inside) | open (oak cubby without doors). Shelf tops at 0.378 and 0.738 above the bottom, inner floor 0.018.
The cubby lines up with the floating shelves beside it (tops at world z 1.46 and 1.84): its floor is at 0.040, its shelves at 0.420 and 0.755.
deg: opening limit per door, for doors next to the hood or the floating shelves.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "upper_cabinet", "size": [0.895, 0.34, 1.10], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.895, h=1.10, kind="doors2", color=cc.WHITE, left_end=False, right_end=False, label="upper", light=True, deg=None):
    root = ctx.root("upper_cabinet"); D = 0.34; T, S, LR = cc.T, cc.S, cc.LIGHT_RAIL; color = cc.ALIAS.get(color, color)
    if kind == "open":                                    # solid oak box, flush with the doors of the neighbour
        m = ctx.mat(cc.OAK); t = 0.022
        for s in (-1, 1): hl.box("side", (t, D, h), (s * (w / 2 - t / 2), -D / 2, h / 2), m, root, 0.0014, grain="z", seed=11 + s); ctx.col(root, (t, D, h), (s * (w / 2 - t / 2), -D / 2, h / 2))
        for i, (top, tt, d) in enumerate(((0.040, 0.040, D), (0.420, t, D - 0.004), (0.755, t, D - 0.004), (h, t, D))):
            hl.box("shelf", (w - 2 * t + 0.001, d - 0.004, tt), (0, -d / 2 + 0.002, top - tt / 2), m, root, 0.0014, grain="x", seed=20 + i); ctx.col(root, (w - 2 * t, d, tt), (0, -d / 2, top - tt / 2))
        hl.box("back", (w - 2 * t + 0.002, 0.008, h - 0.01), (0, -0.0045, h / 2), ctx.mat(cc.VENEER), root, 0, grain="z", seed=31); ctx.col(root, (w, 0.010, h), (0, -0.005, h / 2))
        hl.box("light_rail", (w, 0.018, LR), (0, -D + 0.0095, 0.0002 - LR / 2), m, root, 0.0014, grain="x", seed=33)
        if light: cc.led(ctx, root, w - 0.06, (0, -0.285, 0), 1.5)
        return root
    d = D - T; yf = -d; b = hl.empty("body", (0, -d / 2, 0), root); wood = cc.VENEER if kind == "glass" else cc.WOOD
    kc.carcase(ctx, w, h, d, 0, b, wood, (0.360, 0.720), color if left_end else None, color if right_end else None)
    cc.bores(ctx, b, w, -d / 2 + 0.037, d / 2 - 0.045, [(0.369, 7), (0.729, 7)])
    m = ctx.mat(color); hl.box("bottom_skin", (w - 0.001, d - 0.016, 0.0024), (0, -0.008, -0.0011), m, b, 0.0004, grain="x")
    hl.box("caulk", (w, 0.0034, 0.0030), (0, -0.0112, -0.0034), ctx.mat(cc.CAULK), root, 0.0012, grain="x")                  # bead between the cabinet and the top tile
    x0, x1 = -w / 2 - (0.019 if left_end else 0), w / 2 + (0.019 if right_end else 0)      # light rail under the front, returned at free ends
    hl.box("light_rail", (x1 - x0, 0.018, LR), ((x0 + x1) / 2, yf + 0.009, -LR / 2), m, root, 0.0016, grain="x")
    for on, x in ((left_end, x0 + 0.0095), (right_end, x1 - 0.0095)):
        if on: hl.box("light_rail", (0.019, d - 0.036, LR), (x, yf / 2 + 0.002, -LR / 2), m, root, 0.0016, grain="y")
    if light: cc.led(ctx, root, w - 0.10, (0, yf + 0.045, -0.0023), round(4.5 * w, 1))
    if kind == "glass" and light: cc.led(ctx, root, w - 0.10, (0, yf + 0.030, h - cc.S), 3)
    cc.doors2(ctx, root, "door", w, 0, h, yf, color, "bottom", label, glass=kind == "glass", deg=deg)
    return root
