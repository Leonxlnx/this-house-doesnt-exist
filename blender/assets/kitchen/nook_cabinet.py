"""Coffee and toast nook of the tall run, 0.80 wide: base cabinet with three drawers (top z 0.88, the stone comes from topic surfaces),
oak-lined niche z 0.92 to 1.84 with one oak shelf (top z 1.49, 0.26 deep), strip light, doors above.
Origin: centre of the 0.66 deep footprint, front faces -Y. The base is 0.62 deep, so the 0.64 deep stone reaches 20 mm over its fronts; 5 mm of shadow lie under it.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "nook_cabinet", "size": [0.80, 0.66, 2.52], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.80, color=cc.WHITE, label="coffee"):
    root = ctx.root("nook_cabinet"); BACK = cc.TALL_D / 2; T, S = cc.T, cc.S; z0 = cc.KICK
    yb = BACK - 0.60; hl.box("kick", (w, 0.016, z0 - 0.002), (0, yb + kc.KICK_IN, (z0 - 0.002) / 2), cc.paint(ctx, color), root, 0.001, grain="x"); ctx.col(root, (w, 0.50, z0), (0, 0.06, z0 / 2))
    b = hl.empty("base", (0, BACK - 0.30, 0), root); kc.carcase(ctx, w, kc.BASE_H - z0, 0.60, z0, b, cc.WOOD); z = kc.BASE_H - 0.0040
    for i, dh in enumerate((0.151, 0.310, 0.310)): cc.drawer(ctx, f"drawer{i}", w, dh - cc.G, color, (0, yb, z - dh / 2), root, label=f"{label} drawer {i + 1}", box_h=None if dh > 0.2 else 0.081); z -= dh
    # niche: veneered back and sides standing on the stone, solid lipping on the front edges, ceiling, one shelf
    m, v = ctx.mat(cc.OAK), ctx.mat(cc.VENEER); n0, n1 = 0.92, cc.TALL_LINE; d = 0.64; H = n1 - n0
    e = (w - 0.004) / 4                                                       # four leaves of veneer, 199 mm each, slipped side by side as they came off the flitch
    for i in range(4): hl.box("niche_back", (e, 0.012, H), ((i - 1.5) * e, BACK - 0.0065, n0 + H / 2), v, root, 0, grain="z", seed=21 + 4 * i)
    ctx.col(root, (w, 0.012, H), (0, BACK - 0.006, n0 + H / 2))
    for s in (-1, 1):
        x = s * (w / 2 - S / 2 - 0.0004); hl.box("niche_side", (S, d - 0.015, H - 0.0006), (x, BACK - 0.0128 - (d - 0.017) / 2 + 0.001, n0 + H / 2 + 0.0003), v, root, 0.0005, grain="z", seed=24 + 3 * s)
        hl.box("lipping", (S, 0.0032, H - 0.0006), (x, BACK - 0.0128 - (d - 0.013) + 0.0016, n0 + H / 2 + 0.0003), m, root, 0.0012, grain="z", seed=90 + s); ctx.col(root, (S, d, H), (s * (w / 2 - S / 2), BACK - d / 2, n0 + H / 2))
    hl.box("niche_top", (w - 2 * S, d - 0.013, 0.010), (0, BACK - 0.0128 - (d - 0.013) / 2, n1 - 0.005), v, root, 0.0004, grain="x", seed=28)
    hl.box("valance", (w - 2 * S - 0.001, 0.018, 0.024), (0, BACK - 0.0128 - (d - 0.013) + 0.0095, n1 - 0.010 - 0.0118), m, root, 0.0014, grain="x", seed=29)      # hides the strip light
    cc.board(ctx, "niche_shelf", (w - 2 * S - 0.0016, 0.26, 0.028), (0, BACK - 0.0128 - 0.130, 1.476), root, "x", cuts=(0.012,), seed=31); ctx.col(root, (w - 2 * S, 0.26, 0.028), (0, BACK - 0.143, 1.476))
    cc.led(ctx, root, w - 2 * S - 0.05, (0, -BACK + T + 0.045, n1 - 0.010), 3); cc.led(ctx, root, w - 2 * S - 0.03, (0, BACK - 0.241, 1.4625), 3)      # second one 25 mm behind the front edge of the shelf
    # upper cabinet
    u = hl.empty("upper", (0, T / 2, 0), root); kc.carcase(ctx, w, cc.TALL_TOP - n1, 0.64, n1, u, cc.WOOD, shelves=(2.180,))
    cc.bores(ctx, u, w, -0.32 + 0.037, 0.25, [(2.19, 5)])
    cc.doors2(ctx, root, "top", w, n1, cc.TALL_TOP, cc.TF, color, "bottom", f"{label} top")
    return root
