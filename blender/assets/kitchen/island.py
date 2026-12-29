"""Kitchen island without its stone. Origin: centre of the 2.90 x 1.30 stone, on the floor. The working side faces -Y (place with rot -90 so that it
looks west), the seating side +Y with 0.30 overhang. Body: x -1.42 to 1.42, y -0.625 to 0.35, top z 0.88.
Fronts from left to right: drawers4 0.50 | drawers3 0.90 | drawer over doors 0.90 | drawers4 0.50. Ends and seating side: fixed shaker panelling with a plinth.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "island", "size": [2.84, 0.975, 0.88], "room": "f1_kitchen"}
X, YF, YB = 1.42, -0.625, 0.35              # outer faces of the body

@lean.on
def build(ctx, seed=0, color=cc.GREEN):
    root = ctx.root("island"); T, G, S = cc.T, cc.G, cc.S; H, z0 = kc.BASE_H, cc.KICK; yf = YF + T; d = 0.58; m = cc.paint(ctx, color)
    hl.box("kick", (2 * X - 2 * T, 0.016, z0 - 0.002), (0, yf + kc.KICK_IN, (z0 - 0.002) / 2), m, root, 0.001, grain="x"); ctx.col(root, (2 * X - 0.05, 0.50, z0), (0, yf + 0.33, z0 / 2))
    def drawers(x, w, hs, top, label):
        z = top
        for i, dh in enumerate(hs): cc.drawer(ctx, f"dr_{label.replace(' ', '_')}{i}", w, dh - G, color, (x, yf, z - dh / 2), root, label=f"island {label} drawer {i + 1}", box_h=None if dh > 0.2 else max(0.07, dh - 0.07), wood=cc.WOOD); z -= dh
        return z
    x = -X + T
    for i, (w, kind, label) in enumerate(((0.50, "d4", "tools"), (0.90, "d3", "mixing"), (0.90, "dd", "serving"), (0.50, "d4", "wrap"))):
        cx = x + w / 2; x += w; b = hl.empty(f"body{i}", (cx, yf + d / 2, 0), root)
        kc.carcase(ctx, w, H - z0, d, z0, b, cc.WOOD, shelves=(0.40,) if kind == "dd" else ())
        if kind == "d4": drawers(cx, w, (0.155, 0.20, 0.21, 0.21), H, label)
        elif kind == "d3": drawers(cx, w, (0.155, 0.31, 0.31), H, label)
        else:
            z = drawers(cx, w, (0.155,), H, label); cc.bores(ctx, b, w, -d / 2 + 0.037, d / 2 - 0.05, [(0.41, 7)])
            cc.doors2(ctx, root, "door", w, z0, z, yf, color, "top", f"island {label}", x=cx)
    # fixed sides: panelling to the floor, plinth around three sides
    D = YB - YF; cy = (YB + YF) / 2
    cc.panelling(ctx, "end_a", D, H, color, (-X + T, cy, 0), root, -90, cols=2, foot=0.165)
    cc.panelling(ctx, "end_b", D, H, color, (X - T, cy, 0), root, 90, cols=2, foot=0.165)
    cc.panelling(ctx, "back", 2 * X - 2 * T, H, color, (0, YB - T, 0), root, 180, cols=4, foot=0.165)
    cc.moulding(ctx, "plinth", [(X, YF + 0.0012, 0), (X, YB, 0), (-X, YB, 0), (-X, YF + 0.0012, 0)], cc.PLINTH, color, root)
    for s in (-1, 1): ctx.col(root, (T + 0.014, D, H), (s * (X - T / 2 + 0.007), cy, H / 2))
    yi = yf + d; ctx.col(root, (2 * X, YB - yi + 0.014, H), (0, (YB + yi) / 2 + 0.007, H / 2))
    # inside: plywood deck over the hollow, steel flats that carry the overhang
    hl.box("deck", (2 * X - 2 * T - 0.002, YB - T - yi - 0.002, S), (0, (YB - T + yi) / 2, H - S / 2 - 0.0062), ctx.mat(cc.WOOD), root, 0.0006, grain="x", seed=77)
    for i in range(5):
        px = (i - 2) * 0.66; hl.box("support", (0.0635, 0.52, 0.0062), (px, YB + 0.215 - 0.26, H - 0.0032), ctx.mat("k_black_metal"), root, 0.0006)
    return root
