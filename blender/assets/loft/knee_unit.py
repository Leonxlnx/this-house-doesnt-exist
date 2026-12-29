"""Built-in cupboard along a knee wall, green like the bar, walnut top: doors (shaker, brass knobs, hinges, one shelf inside) and open bays with two boards. A strip behind it closes the gap over the baseboard.
bays: one letter each, D door hinged left, E door hinged right, O open; w = whole width, h = height with the top, wide = how far the two outer doors open (92 beside a wall; the inner ones 94, their edge would cut the upright). Origin: floor at the wall plane, middle; front -Y. BOARDS(w, bays) -> x range of every bay, SHELF_Z heights of the boards inside."""
import hl
from loft_common import *
META = {"id": "knee_unit", "size": [3.060, 0.380, 0.900], "room": "f3_loft"}
T, DEEP, KICK, GAPW, TOPT = 0.019, 0.340, 0.090, 0.0225, 0.034

def inside(w, bays):
    """Clear x range of every bay."""
    n = len(bays); b = (w - 0.040 - T * (n + 1)) / n; return [(-w / 2 + 0.020 + T + i * (b + T), -w / 2 + 0.020 + T + i * (b + T) + b) for i in range(n)]

def shelf_z(h, kind): z0 = KICK + T; c = h - TOPT - z0; return [z0, z0 + round(c * 0.50, 4)]

def build(ctx, seed=0, w=3.060, h=0.900, bays="DEOODE", wide=105):
    m = ctx.mat; root = ctx.root("knee_unit"); green, wood, brass, steel, ply = m("cabinet_green"), m("walnut"), m("metal_brass_aged"), m("stainless_brushed"), m("cabinet_white"); P = []; yb, yf, zt = -GAPW, -DEEP, h - TOPT; X = inside(w, bays); x0, x1 = -w / 2 + 0.020, w / 2 - 0.020
    c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    # top of two glued boards with an eased front edge
    for i, (a, b) in enumerate(((-DEEP - 0.028, -0.176), (-0.176, -0.0012))): B(P, "top", (-w / 2, a, zt), (w / 2, b, h), wood, 0.0022 if i == 0 else 0.0008, 2, grain="x", seed=41 + i + seed)
    c((-w / 2, -DEEP - 0.028, zt), (w / 2, -0.001, h))
    # uprights, floor, back, kick, closing strips to the wall
    ups = [x0] + [b for _, b in X]
    for i, x in enumerate(ups): end = i in (0, len(ups) - 1); B(P, "side", (x, yf, 0.0005 if end else KICK), (x + T, yb, zt), green, 0.0012, 1, grain="z", seed=3 + i); c((x, yf, 0), (x + T, yb, zt))
    B(P, "floor", (x0 + T, yf + 0.002, KICK), (x1 - T, yb - 0.006, KICK + T), green, 0.0008, 1, grain="x", seed=11); B(P, "back", (x0 + T, yb - 0.006, KICK), (x1 - T, yb, zt), green, 0, 1, grain="x", seed=12); B(P, "kick", (x0 + T, yf + 0.055, 0.0005), (x1 - T, yf + 0.071, KICK), green, 0.0006, 1, grain="x", seed=13); B(P, "rail", (x0 + T, yf + 0.002, zt - 0.030), (x1 - T, yf + 0.020, zt), green, 0.0008, 1, grain="x", seed=14)
    for x in (x0, x1 - T): B(P, "scribe", (x, yb, 0.1450), (x + T, -0.0008, zt), green, 0.0004, 1, grain="z", seed=15)
    c((x0, yf + 0.01, 0.0), (x1, yb, KICK + T)); c((x0, yb - 0.010, KICK), (x1, -0.001, zt)); mid = shelf_z(h, "O")[1]
    for i, (k, (a, b)) in enumerate(zip(bays, X)):
        B(P, "board", (a, yf + (0.012 if k == "O" else 0.045), mid - T), (b, yb - 0.006, mid), wood if k == "O" else ply, 0.0014, 1, grain="x", seed=21 + i); c((a, yf + 0.012 + (k != "O") * 0.033, mid - T), (b, yb, mid))
        for x in (a + 0.0006, b - 0.0006):                       # row of holes for the shelf pins, as in every good cupboard
            if k == "O": P.append(merged("pin", (hl.cyl("p", 0.0026, 0.0008, (0, 0, 0), brass, None, 0, 8, axis="x"), [Matrix.Translation((x - 0.0004, y, mid + q * 0.032)) for y in (yf + 0.045, yb - 0.050) for q in (-4, -3, 2, 3, 4)]), brass))
    n = 0
    for i, (k, (a, b)) in enumerate(zip(bays, X)):
        if k == "O": continue
        s = -1 if k == "D" else 1; e0, e1 = a - T / 2 + 0.0015, b + T / 2 - 0.0015; e0 = x0 + 0.0015 if i == 0 else e0; e1 = x1 - 0.0015 if i == len(bays) - 1 else e1; dw, z0, z1 = e1 - e0, KICK + 0.0025, zt - 0.0035; hh = z1 - z0; n += 1; px = -s * (dw - 0.0285)
        d = hl.shaker_front(ctx, "door", dw, hh, green, (0, 0, 0), None, 0.020, 0.057, 0.009, "left" if s < 0 else "right"); knob = hl.lathe("knob", [(0.0095, 0), (0.0095, 0.0014), (0.0048, 0.0036), (0.0044, 0.0130), (0.0090, 0.0175), (0.0142, 0.0215), (0.0150, 0.0255), (0.0120, 0.0290), (0, 0.0300)], (px, -0.020, hh / 2 - 0.085), brass, None, 16, axis="y")
        H = [hl.lathe("cup", [(0.0180, 0), (0.0178, 0.0009), (0.0166, 0.0004), (0, 0.0004)], (-s * 0.0225, 0, q * (hh / 2 - 0.100)), steel, None, 16, rot=(-90, 0, 0)) for q in (-1, 1)]
        o = join_at([d, knob] + H, f"knee_door_{n}", root, (e0 if s < 0 else e1, yf - 0.0015, (z0 + z1) / 2)); ctx.hs(o, {"joint": "hinge", "axis": "-z" if s < 0 else "z", "min": 0, "max": wide if i == (0 if s < 0 else len(bays) - 1) else 94, "feel": "cabinet_soft", "name": "cupboard door", "part": f"door_{n}"}); ctx.col(o, (dw, 0.020, hh), (-s * dw / 2, -0.010, 0)); ctx.col(o, (0.030, 0.028, 0.030), (px, -0.036, hh / 2 - 0.085))
        f = a if s < 0 else b
        for q in (-1, 1): z = (z0 + z1) / 2 + q * (hh / 2 - 0.100); lo, hi = sorted((f, f - s * 0.0100)); B(P, "arm", (lo, yf + 0.004, z - 0.0060), (hi, yf + 0.066, z + 0.0060), steel, 0.0012, 1, seed=31); lo, hi = sorted((f, f - s * 0.0016)); B(P, "plate", (lo, yf + 0.028, z - 0.0220), (hi, yf + 0.052, z + 0.0220), steel, 0.0004, 1, seed=32)
    one(P, "knee_body", root); ctx.hs(root, {"name": "built-in cupboard", "mat": "wood"}); return root
