"""Slim console under the hall window: black steel frame, oak top, one shelf near the floor. 0.86 x 0.26 x 0.76 m.
Origin: floor, middle; back edge at +Y (keep 15 mm off the wall for the baseboard). TOP and SHELF = heights that carry things, IN = free half width and half depth of the shelf."""
from decor_common import *
META = {"id": "console_hall", "size": [0.86, 0.26, 0.76], "room": "f2_hall"}
W, D, H, T, S = 0.86, 0.26, 0.76, 0.024, 0.019; TOP = H; SHELF = 0.182; IN = (W / 2 - 0.030, D / 2 - 0.026)

def build(ctx, seed=0):
    k = K(ctx, seed); root = ctx.root("console_hall"); m, oak, end = k.m("liv_metal_black"), k.m("oak_furniture"), k.m("cabinetry_oak_end"); zt = H - T; hx, hy = W / 2 - 0.012 - S / 2, D / 2 - 0.010 - S / 2; bar = lambda n, size, at: hl.box(n, size, at, m, None, 0.0016, 2)
    P = [board_top("top", hl.rounded_rect(W, D, 0.006, 3), T, 2, oak, end, None, (0, 0, H), edge=0.0035, seed=seed + 5, grain="x"), board_top("shelf", hl.rounded_rect(2 * hx - S - 0.004, 2 * hy + S - 0.006, 0.003, 2), 0.018, 2, oak, end, None, (0, 0, SHELF), edge=0.0025, seed=seed + 8, grain="x")]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(bar("leg", (S, S, zt - 0.0042), (sx * hx, sy * hy, 0.0042 + (zt - 0.0042) / 2))); P.append(hl.cyl("glide", 0.0080, 0.0046, (sx * hx, sy * hy, 0), k.m("liv_plastic_black"), None, 0.0008, 14))
        P += [bar("cap", (S, 2 * hy - S + 0.001, S), (sx * hx, 0, zt - S / 2)), bar("low", (S, 2 * hy - S + 0.001, S), (sx * hx, 0, SHELF - 0.018 - S / 2 + 0.0092))]
    for sy in (-1, 1): P += [bar("long", (2 * hx - S + 0.001, S, S), (0, sy * hy, zt - S / 2)), bar("shelf_rail", (2 * hx - S + 0.001, S * 0.7, S * 0.7), (0, sy * (hy - 0.003), SHELF - 0.018 - S * 0.35 + 0.0002))]
    join_at([bake(p) for p in P], "console_body", root); k.cols(root, ((W, D, T), (0, 0, H - T / 2)), ((2 * hx, 2 * hy + S, 0.018), (0, 0, SHELF - 0.009)), *[((S, S, zt), (sx * hx, sy * hy, zt / 2)) for sx in (-1, 1) for sy in (-1, 1)]); return root
