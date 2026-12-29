"""Sideboard of the dining room in walnut: two dovetailed drawers on steel runners, below them two doors with panels of woven cane, one oak shelf inside, tapered legs on brass glides. 0.96 x 0.36 x 0.86 m.
Origin: floor, middle; back at +Y. For the layout: H = top; BOX = insides (x0, x1, y0, y1, floor, room above it) of the drawers "left", "right" and of the cupboard "low" and "high"."""
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import board_top, join_at, leg
import lean
META = {"id": "g_sideboard", "size": [0.96, 0.36, 0.86], "room": "f1_dining"}
W, D, H, T, S, Z0 = 0.96, 0.36, 0.86, 0.022, 0.019, 0.130; CW, CD = W - 0.018, D - 0.010; IW = CW - 2 * S; ROW, RAIL, G = 0.124, 0.018, 0.0024; YF = -CD / 2 + 0.002          # YF: front face of the case
ZT = H - T; ZR = ZT - ROW - 2 * G - RAIL; DW = (IW - RAIL) / 2 - 2 * G; DX = (RAIL + DW) / 2 + G; SHELF = 0.415
BOX = {s: (k * DX - DW / 2 + 0.028, k * DX + DW / 2 - 0.028, YF + 0.036, YF + 0.290, ZT - G - ROW + 0.0278, 0.079) for s, k in (("left", -1), ("right", 1))}
BOX["low"] = (-IW / 2 + 0.004, IW / 2 - 0.004, YF + 0.045, CD / 2 - 0.016, Z0 + S + 0.0005, SHELF - 0.018 - Z0 - S - 0.010); BOX["high"] = (-IW / 2 + 0.004, IW / 2 - 0.004, YF + 0.060, CD / 2 - 0.016, SHELF + 0.0005, ZR - SHELF - 0.012)

@lean.on
def build(ctx, seed=0):
    root = ctx.root("sideboard"); m = ctx.mat; wal, oak, brass, cane = m("liv_walnut"), m("liv_oak"), m("liv_brass"), m("liv_cord_weave"); N = hl.load_asset("bedroom/nightstand"); s0 = seed + 71; P = []
    P.append(board_top("top", hl.rounded_rect(W, D, 0.007, 3), T, 4, wal, wal, None, (0, 0, H), edge=0.0045, under=(0.006, 0.005), seed=s0, grain="x"))
    for s in (-1, 1): P.append(hl.box("side", (S, CD - 0.002, ZT - Z0), (s * (CW - S) / 2, 0.001, (ZT + Z0) / 2), wal, None, 0.0016, 2, grain="z", seed=s0 + 2 + s))
    P.append(hl.box("bottom", (IW + 0.001, CD - 0.006, S), (0, 0.002, Z0 + S / 2), wal, None, 0.0014, 1, grain="x", seed=s0 + 5)); P.append(hl.box("back", (IW + 0.001, 0.007, ZT - Z0), (0, CD / 2 - 0.008, (ZT + Z0) / 2), oak, None, 0, 1, grain="z", seed=s0 + 6))
    P.append(hl.box("shelf", (IW - 0.002, CD - 0.066, 0.018), (0, 0.022, SHELF - 0.009), oak, None, 0.0016, 1, grain="x", seed=s0 + 7))
    P.append(hl.box("rail", (IW + 0.001, 0.034, RAIL), (0, YF + 0.017, ZR + RAIL / 2), wal, None, 0.0012, 1, grain="x", seed=s0 + 8)); P.append(hl.box("divider", (RAIL, CD - 0.022, ROW + 2 * G + 0.001), (0, 0.002, ZT - ROW / 2 - G), wal, None, 0.0012, 1, grain="z", seed=s0 + 9))
    P += [hl.box("runner", (0.018, CD - 0.055, RAIL), (s * k, 0.012, ZR + RAIL / 2), oak, None, 0, 1, grain="y") for s in (-1, 1) for k in (IW / 2 - 0.009, 0.010)]
    P += [hl.cyl("pin", 0.0025, 0.006, (s * (IW / 2 + 0.0005 - (0.006 if s > 0 else 0)), y, SHELF - 0.0205), brass, None, 0, 8, axis="x") for s in (-1, 1) for y in (-0.085, 0.115)]
    lx, ly = CW / 2 - 0.040, CD / 2 - 0.040
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        P.append(leg("leg", Z0 - 0.0165, (0.036, 0.036), (0.021, 0.021), wal, None, (x * lx, y * ly, 0.017), (x * 0.012, y * 0.008), 0.0028, s0 + 11 + i)); X, Y = x * (lx + 0.012), y * (ly + 0.008)
        P.append(hl.box("ferrule", (0.0226, 0.0226, 0.026), (X - x * 0.0008, Y - y * 0.0006, 0.0155), brass, None, 0.0012, 1)); P.append(hl.cyl("pad", 0.0095, 0.0027, (X, Y, 0), m("liv_felt"), None, 0.0004, 12))
    join_at(P, "sideboard_body", root)
    for s, side in ((-1, "left"), (1, "right")): N.drawer(ctx, root, f"drawer_{side}", DW, ROW, CD - 0.040, (s * DX, YF + 0.0004, ZT - G - ROW / 2), wal, oak, s0 + 30 + s, 0.235, None, t=0.019, knobs=(0.0,), knob_r=0.0135, label=f"{side} drawer")
    # doors: frame with mitre-free joints, cane set back 7 mm behind a fine bead, oak back so that nobody looks through
    z0, z1 = Z0 + S + G, ZR - G; dh = z1 - z0; dw = (IW - 3 * G) / 2; f, t = 0.050, 0.020
    for s, side in ((-1, "left"), (1, "right")):
        o = (s * (IW / 2 - G), YF + 0.0004, (z0 + z1) / 2); c = -s * dw / 2; Q = [hl.box("stile", (f, t, dh), (c + k * (dw - f) / 2, t / 2, 0), wal, None, 0.0016, 2, grain="z", seed=s0 + 41 + 2 * s + k) for k in (-1, 1)]
        Q += [hl.box("rail", (dw - 2 * f + 0.001, t - 0.0006, f), (c, t / 2, k * (dh - f) / 2), wal, None, 0.0016, 2, grain="x", seed=s0 + 51 + 2 * s + k) for k in (-1, 1)]; a, b = dw / 2 - f, dh / 2 - f
        Q.append(hl.box("cane", (2 * a + 0.004, 0.0024, 2 * b + 0.004), (c, 0.0082, 0), cane, None, 0, grain="z")); Q.append(hl.box("lining", (2 * a + 0.004, 0.0040, 2 * b + 0.004), (c, 0.0140, 0), oak, None, 0, grain="z", seed=s0 + 60))
        Q.append(hl.sweep("bead", [(c - a, 0.0068, -b), (c + a, 0.0068, -b), (c + a, 0.0068, b), (c - a, 0.0068, b)], [(0, 0), (0, 0.0040), (0.0024, 0.0046), (0.0046, 0.0024), (0.0052, 0)], mat=wal, closed=True, up=(0, -1, 0)))
        k = N.knob(ctx, "knob", 0.0135, seed + 7 + s); k.location = (-s * (dw - f / 2), 0, 0.085); Q.append(k)
        for z in (-dh / 2 + 0.070, dh / 2 - 0.070): Q.append(hl.cyl("hinge", 0.0032, 0.046, (0, -0.0020, z - 0.023), brass, None, 0.0006, 10)); Q += [hl.sphere("finial", 0.0038, (0, -0.0020, z + e * 0.0245), brass, None, 8) for e in (-1, 1)]
        d = join_at(Q, f"door_{side}", root, o); ctx.hs(d, {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": 0, "max": 105, "name": f"{side} cabinet door", "feel": "cabinet_soft"}); ctx.col(d, (dw, t, dh), (c, t / 2, 0))
    C = lambda size, at: ctx.col(root, size, at); C((W, D, T), (0, 0, H - T / 2)); C((CW, CD, S), (0, 0, Z0 + S / 2)); C((IW, CD - 0.066, 0.018), (0, 0.022, SHELF - 0.009)); C((IW, 0.008, ZT - Z0), (0, CD / 2 - 0.0085, (ZT + Z0) / 2)); C((IW, CD - 0.02, RAIL), (0, 0.004, ZR + RAIL / 2)); C((RAIL, CD - 0.022, ROW), (0, 0.002, ZT - ROW / 2 - G))
    for s in (-1, 1): C((S, CD, ZT - Z0), (s * (CW - S) / 2, 0, (ZT + Z0) / 2)); [C((0.030, 0.030, Z0), (s * (lx + 0.006), y * (ly + 0.004), Z0 / 2)) for y in (-1, 1)]
    return root
