"""Built-in bookcase beside the chimney breast: painted base cabinet with two inset shaker doors and an oak counter, open oak shelves above
in a painted face frame. Origin: wall plane at the floor, centre; front faces -Y. Params: w (width), h (height), flush ("left"|"right": side that
touches the chimney breast, gets no end panel moulding). Shelf tops (for the layout): SHELVES.
to = ceiling height: a panelled frieze closes the case up to the ceiling and carries the crown of the room, in the paint of the case; LIGHT = height of the library light in its middle (fine/g_library_light)."""
import hl
from living_common import join_at, np_mesh
from fireplace import _crown_profile
import lean
META = {"id": "built_in", "size": [1.15, 0.42, 2.62], "room": "f1_living"}
BASE_D, UP_D, KICK, BASE_H, TOP_T = 0.40, 0.300, 0.095, 0.800, 0.034       # depths, toe kick, height of the counter's upper face, counter thickness
SHELVES = [0.800, 1.262, 1.702, 2.142]; ST = 0.032                         # upper faces of counter and shelves
LIGHT = 2.785

@lean.on
def build(ctx, seed=0, w=1.15, h=2.62, flush="none", to=0.0):
    root = ctx.root("built_in"); m = ctx.mat; paint, oak, brass = m("liv_painted_green"), m("liv_oak"), m("liv_brass"); t, st = 0.019, 0.045; hw = w / 2; P = []
    B = lambda n, a, b, mat=paint, bev=0.0012, grain="long", sd=None: P.append(hl.box(n, [b[i] - a[i] for i in range(3)], [(a[i] + b[i]) / 2 for i in range(3)], mat, None, bev, 2, grain=grain, seed=sd))
    ct = BASE_H - TOP_T; yb = -BASE_D; yu = -UP_D
    # base cabinet: sides, bottom, back, one shelf, toe kick, face frame
    for s in (-1, 1): B("side", (s * hw - (t if s > 0 else 0), yb + 0.019, 0), (s * hw + (t if s < 0 else 0), -0.001, ct))
    B("bottom", (-hw + t, yb + 0.019, KICK), (hw - t, -0.007, KICK + t)); B("back", (-hw + t, -0.007, KICK), (hw - t, -0.001, ct)); B("inner_shelf", (-hw + t + 0.001, yb + 0.055, 0.440), (hw - t - 0.001, -0.008, 0.459), oak, grain="x", sd=5)
    B("kick", (-hw + t, yb + 0.070, 0.0), (hw - t, yb + 0.086, KICK), paint)
    for s in (-1, 1): B("stile", (s * hw - (st if s > 0 else 0), yb, 0 if s else 0), (s * hw + (st if s < 0 else 0), yb + 0.0195, ct), grain="z")
    B("rail_low", (-hw + st - 0.001, yb, KICK - 0.010), (hw - st + 0.001, yb + 0.0195, KICK + 0.030)); B("rail_top", (-hw + st - 0.001, yb, ct - 0.040), (hw - st + 0.001, yb + 0.0195, ct))
    # oak counter
    P.append(hl.box("counter", (w - 0.002, BASE_D + 0.016, TOP_T), (0, -(BASE_D + 0.016) / 2 - 0.001, BASE_H - TOP_T / 2), oak, None, 0.0030, 3, grain="x", seed=seed + 41))
    # upper case: sides, back panel, face frame, shelves, head
    z0, z1 = BASE_H, h
    for s in (-1, 1):
        B("upside", (s * hw - (t if s > 0 else 0), yu + 0.019, z0), (s * hw + (t if s < 0 else 0), -0.001, z1), grain="z"); B("upstile", (s * hw - (st if s > 0 else 0), yu, z0), (s * hw + (st if s < 0 else 0), yu + 0.0195, z1), grain="z")
    B("upback", (-hw + t, -0.010, z0), (hw - t, -0.001, z1)); n = 9; bw = (w - 2 * t) / n                    # tongue and groove boards
    for i in range(n): B("board", (-hw + t + i * bw + 0.0004, -0.016, z0), (-hw + t + (i + 1) * bw - 0.0004, -0.009, z1 - 0.03), bev=0.0016, grain="z")
    B("head", (-hw + st - 0.001, yu, z1 - 0.085), (hw - st + 0.001, yu + 0.0195, z1)); B("top", (-hw, yu + 0.002, z1 - 0.019), (hw, -0.001, z1))
    prof = [(0, 0), (0, 0.050), (0.030, 0.050), (0.030, 0.040), (0.024, 0.036), (0.016, 0.026), (0.010, 0.012), (0.008, 0.0)]          # small cap moulding: x = outwards
    y0 = yu + 0.001; path = [(-hw + 0.0005, y0, z1 - 0.050), (hw - 0.0005, y0, z1 - 0.050)]; cap = hl.sweep("cap", path, prof[::-1], mat=paint); P.append(cap)
    for i, z in enumerate(SHELVES[1:]):
        P.append(hl.box("shelf", (w - 2 * t - 0.001, UP_D - 0.016 - 0.021, ST), (0, -0.016 - (UP_D - 0.037) / 2, z - ST / 2), oak, None, 0.0022, 2, grain="x", seed=seed + 51 + i))
        P.append(hl.box("nosing", (w - 2 * st - 0.0005, 0.021, ST), (0, yu + 0.0135, z - ST / 2), oak, None, 0.0028, 2, grain="x", seed=seed + 51 + i))
    if to:                                                             # frieze: board, side to the wall, two fields with a fine bead, crown like that of the room
        B("frieze", (-hw, yu, z1 - 0.004), (hw, yu + 0.0195, to), bev=0); y1 = yu + 0.0004; free = [s for s in (-1, 1) if flush != ("left" if s < 0 else "right")]
        for s in free: B("frieze_side", (s * hw - (t if s > 0 else 0), yu + 0.019, z1 - 0.004), (s * hw + (t if s < 0 else 0), -0.001, to), bev=0)
        path = ([(-hw, 0, to)] if -1 in free else []) + [(-hw, y1, to), (hw, y1, to)] + ([(hw, 0, to)] if 1 in free else []); P.append(hl.sweep("crown", path, _crown_profile()[::-1], mat=paint, caps=False))
        bead = [(0, 0), (0.0014, 0.0046), (0.0052, 0.0066), (0.0098, 0.0050), (0.0118, 0.0022), (0.0160, 0.0016), (0.0160, 0)]
        for s in (-1, 1): x0, x1 = sorted((s * 0.052, s * (hw - 0.052))); P.append(hl.sweep("bead", [(x0, y1, z1 + 0.046), (x1, y1, z1 + 0.046), (x1, y1, to - 0.150), (x0, y1, to - 0.150)], bead, mat=paint, closed=True, up=(0, -1, 0)))
    join_at(P, "bookcase", root)
    # doors, inset, pivot on the front edge of the hinge side
    gap = 0.0025; z_lo, z_hi = KICK + 0.030 + gap, ct - 0.040 - gap; dw = (w - 2 * st - 3 * gap) / 2; dh = z_hi - z_lo
    for s, side in ((-1, "left"), (1, "right")):
        d = hl.shaker_front(ctx, f"door_{side}", dw, dh, paint, (s * (hw - st - gap), yb + 0.0002, (z_lo + z_hi) / 2), None, 0.020, 0.060, 0.008, side); T = d.location.copy(); d.location = (0, 0, 0)
        for v in d.data.vertices: v.co.y += 0.020
        parts = [d]; kx = -s * (dw - 0.030); r = min(0.060, dw * 0.3, dh * 0.3); c = -s * dw / 2; o = (c - dw / 2 + r, c + dw / 2 - r, -dh / 2 + r, dh / 2 - r); q = (o[0] + 0.0036, o[1] - 0.0036, o[2] + 0.0026, o[3] - 0.0066); y = 0.0098
        V = [(k[i], y, k[j]) for k in (o, q) for i, j in ((0, 2), (1, 2), (1, 3), (0, 3))]          # the shadow in the corner of the frame, too narrow for the light map: the paint one tone deeper
        parts.append(np_mesh("corner", V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], [(V[k][0], V[k][2]) for i in range(4) for k in (i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i)], m("liv_painted_green_in"), None, angle=30))
        parts.append(hl.lathe("knob", [(0.0095, 0), (0.0095, 0.0015), (0.0060, 0.003), (0.0052, 0.010), (0.0060, 0.0145), (0.0125, 0.0185), (0.0145, 0.0225), (0.0135, 0.0262), (0.0085, 0.0282), (0, 0.0286)], (kx, 0, dh / 2 - 0.075), brass, None, 28, axis="y"))
        for z in (-dh / 2 + 0.075, dh / 2 - 0.075): parts.append(hl.cyl("hinge", 0.0033, 0.050, (0, -0.0022, z - 0.025), brass, None, 0.0008, 12)); parts += [hl.sphere("finial", 0.0040, (0, -0.0022, z + q * 0.0265), brass, None, 10) for q in (-1, 1)]
        d = join_at(parts, f"door_{side}", root, T); ctx.hs(d, {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": 0, "max": 108, "name": f"{side} cabinet door", "feel": "cabinet_soft"}); ctx.col(d, (dw, 0.020, dh), (-s * dw / 2, 0.010, 0))
    # colliders
    ctx.col(root, (w, BASE_D - 0.02, KICK + t), (0, -(BASE_D - 0.02) / 2, (KICK + t) / 2)); ctx.col(root, (w, BASE_D + 0.016, TOP_T), (0, -(BASE_D + 0.016) / 2, BASE_H - TOP_T / 2)); ctx.col(root, (w - 0.05, BASE_D - 0.07, 0.019), (0, -(BASE_D - 0.07) / 2, 0.4495))
    for s in (-1, 1): ctx.col(root, (t, BASE_D, ct), (s * (hw - t / 2), -BASE_D / 2, ct / 2)); ctx.col(root, (st, UP_D, h - BASE_H), (s * (hw - st / 2), -UP_D / 2, (h + BASE_H) / 2))
    ctx.col(root, (w, 0.016, h), (0, -0.008, h / 2)); ctx.col(root, (w, UP_D, 0.085), (0, -UP_D / 2, h - 0.0425))
    if to: ctx.col(root, (w, UP_D, to - h), (0, -UP_D / 2, (to + h) / 2))
    for z in SHELVES[1:]: ctx.col(root, (w - 0.03, UP_D - 0.010, ST), (0, -(UP_D - 0.010) / 2 - 0.004, z - ST / 2))
    return root
