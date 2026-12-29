"""Chest of drawers of the guest room, painted cream over an older green that shows at the edges people touch; oak top; two small and three wide drawers with turned wooden knobs, one knob is missing its paint.
Origin: floor, middle; back at +Y. row 0 = the two small ones at the top. floor_z(row) = inside of a drawer, X = middle of the two small drawers, IN = (half width, half depth) that is free in a wide drawer."""
from decor_common import *
META = {"id": "chest_drawers", "size": [0.90, 0.44, 0.92], "room": "f2_guest"}
W, D, H, T, S = 0.90, 0.44, 0.92, 0.022, 0.018; BASE = 0.095; G = 0.0025; RAIL = 0.016; ROWS = (0.132, 0.172, 0.195, 0.214); CW, CD = W - 0.024, D - 0.014; TOP = H
def _z(row):                                                        # middle of the fronts of a row
    z = H - T
    for i in range(row + 1): m = z - G - ROWS[i] / 2; z -= ROWS[i] + 2 * G + RAIL
    return m
def floor_z(row): return _z(row) - ROWS[row] / 2 + 0.028
IW = CW - 2 * S; SW = (IW - 0.018) / 2 - 2 * G; X = 0.009 + G + SW / 2; IN = (IW / 2 - 0.032, (CD - 0.050) / 2 - 0.030)

def build(ctx, seed=0):
    k = K(ctx, seed); root = ctx.root("chest_drawers"); N = hl.load_asset("bedroom/nightstand"); DESK = hl.load_asset("decor/writing_desk"); paint, old, oak, end, pine = k.m("decor_paint_cream"), k.m("liv_painted_green"), k.m("oak_furniture"), k.m("cabinetry_oak_end"), k.m("oak_cabinet"); zt = H - T; zb = _z(3) - ROWS[3] / 2 - G - RAIL; yf = -CD / 2
    P = [board_top("top", hl.rounded_rect(W, D, 0.008, 3), T, 4, oak, end, None, (0, 0, H), edge=0.0050, seed=seed + 11, grain="x")]
    for s in (-1, 1): P.append(hl.box("side", (S, CD, zt - 0.004), (s * (CW - S) / 2, 0, zt / 2 + 0.002), paint, None, 0.0016, 2, grain="z", seed=2 + s)); P.append(hl.box("wear", (0.0016, 0.0016, 0.36), (s * (CW / 2 - 0.0009), yf + 0.0009, 0.60 + 0.02 * s), old, None, 0.0005, 1))          # rubbed through along the front edges
    P += [hl.box("back", (IW + 0.002, 0.008, zt - BASE), (0, CD / 2 - 0.006, (zt + BASE) / 2), pine, None, 0, 1, grain="z"), hl.box("bottom", (IW + 0.002, CD - 0.020, 0.012), (0, 0.004, zb - 0.0040), pine, None, 0, 1, grain="x")]
    for r in range(4): z = _z(r) - ROWS[r] / 2 - G - RAIL / 2; P.append(hl.box("rail", (IW + 0.002, 0.040, RAIL), (0, yf + 0.0215, z), paint, None, 0.0010, 1, grain="x", seed=20 + r)); P += [hl.box("runner", (0.022, CD - 0.055, RAIL), (s * (IW / 2 - 0.011), 0.015, z), pine, None, 0.0008, 1, grain="y") for s in (-1, 1)]
    P.append(hl.box("divider", (0.018, CD - 0.022, ROWS[0] + 2 * G + 0.001), (0, 0.004, _z(0)), paint, None, 0.0010, 1, grain="y"))
    # curved apron between the feet
    a = [(-IW / 2 - 0.001, zb + 0.002), (-IW / 2 - 0.001, 0.004), (-IW / 2 + 0.055, 0.004)] + [(-IW / 2 + 0.055 + 0.070 * t, 0.004 + 0.052 * (1 - math.cos(math.pi * t)) / 2) for t in (0.25, 0.5, 0.75, 1)]; a += [(-x, z) for x, z in reversed(a)]; P.append(hl.extrude("apron", a, 0.018, (0, yf + 0.0200, 0), paint, None, 0.0016, 2, plane="xz", grain="x"))
    P += [hl.cyl("glide", 0.010, 0.0045, (sx * (CW / 2 - 0.009), sy * (CD / 2 - 0.022), 0), k.m("liv_felt"), None, 0.0008, 14) for sx in (-1, 1) for sy in (-1, 1)]; join_at([bake(p) for p in P], "chest_body", root); dep = CD - 0.034
    F = [(0, -X, SW, "small drawer left"), (0, X, SW, "small drawer right")] + [(r, 0.0, IW - 2 * G, f"drawer {r + 1}") for r in (1, 2, 3)]
    for i, (r, x, w, label) in enumerate(F):
        o = N.drawer(ctx, root, f"chest_drawer_{i}", w, ROWS[r], dep, (x, yf + 0.0016, _z(r)), paint, pine, seed + 60 + 7 * i, 0.27, end, t=0.019, knobs=(), sides=0.0120, label=label); xs = (0.0,) if r == 0 else (-0.235, 0.235); kn = []
        for j, q in enumerate(xs): b = DESK.wooden_knob(k, 0.0165, "liv_painted_green" if (i, j) == (3, 1) else "decor_paint_cream"); b.location = (q, 0.0002, 0.002); kn.append(bake(b))
        join_at(kn, "knob", o)
    ctx.col(root, (W, D, T), (0, 0, H - T / 2)); ctx.col(root, (CW, 0.012, zt - 0.05), (0, CD / 2 - 0.006, zt / 2 + 0.02)); ctx.col(root, (IW, 0.018, zb), (0, yf + 0.011, zb / 2)); [ctx.col(root, (S, CD, zt), (s * (CW - S) / 2, 0, zt / 2)) for s in (-1, 1)]
    for r in range(4): ctx.col(root, (IW, CD - 0.02, 0.008), (0, 0, _z(r) - ROWS[r] / 2 - G - RAIL / 2))
    return root
