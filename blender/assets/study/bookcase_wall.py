"""Built-in library of the study, 4.40 x 0.45 x 2.56 m: five bays of 0.88 m, painted base cabinets with inset shaker doors, oak counter, open shelves with a face frame,
tongue and groove backs and a cap moulding. The middle bay has an open base with four compartments for records and a high niche above the counter for the record player.
Origin: wall plane at the floor, middle of the unit; front faces -Y. Fillers close the last centimetres to the side walls (param fill, metres on each side).
For the layout: BAYS (x of the middles), COUNTER, SHELVES (upper faces, outer bays), SHELVES_MID (middle bay), REC (floors of the record compartments), depth of the upper shelves UP_D.
to = ceiling height: a frieze with one field per bay closes the wall up to the ceiling and carries the crown of the room. LIGHT = height of the library lights on it (fine/g_library_light), RAIL = (y, z) of the ladder rail (fine/g_ladder)."""
import hl
from study_common import B as _B, bead, join_at
from fireplace import _crown_profile
import lean
META = {"id": "bookcase_wall", "size": [4.44, 0.47, 2.56], "room": "f1_study"}
BW, N, BASE_D, UP_D, KICK, COUNTER, TOP_T, H, ST = 0.880, 5, 0.450, 0.300, 0.095, 0.860, 0.034, 2.560, 0.028
BAYS = [(i - 2) * BW for i in range(N)]
SHELVES = [0.860, 1.268, 1.606, 1.944, 2.232]; SHELVES_MID = [0.860, 1.606, 1.944, 2.232]; REC = [0.122, 0.470]; FR = 0.046       # FR = width of the stiles
LIGHT, RAIL = 2.730, (-0.300 - 0.046, 2.400)

@lean.on
def build(ctx, seed=0, fill=0.020, to=0.0):
    root = ctx.root("bookcase_wall"); m = ctx.mat; paint, oak, brass = m("study_cabinet"), m("study_oak"), m("study_brass_satin"); P = []; t = 0.019; W = BW * N; hw = W / 2; yb, yu = -BASE_D, -UP_D; ct = COUNTER - TOP_T
    def B(n, a, b, mat=paint, bev=0.0012, grain="long", sd=None): return _B(P, n, a, b, mat, bev, 1 if n in ("board", "part", "upart", "inner_shelf") or bev <= 0.0012 else 2, grain, sd)
    # partitions between the bays, base and upper part
    for i in range(N + 1):
        x = -hw + i * BW; x0, x1 = (x, x + t) if i == 0 else (x - t, x) if i == N else (x - t / 2, x + t / 2); B("part", (x0, yb + 0.019, 0), (x1, -0.001, ct), grain="z", sd=i); B("upart", (x0, yu + 0.019, COUNTER), (x1, -0.001, H - 0.02), grain="z", sd=i + 9)
        s0, s1 = (x - fill, x + FR) if i == 0 else (x - FR, x + fill) if i == N else (x - FR / 2 - 0.004, x + FR / 2 + 0.004); B("stile", (s0, yb, 0.0), (s1, yb + 0.0195, ct), grain="z", sd=i + 20, bev=0.0018); B("ustile", (s0, yu, COUNTER), (s1, yu + 0.0195, H - 0.02), grain="z", sd=i + 30, bev=0.0018)
        for y in (yb - 0.0002, ): B("plinth", (s0, y - 0.0065, 0.0), (s1, y + 0.002, KICK - 0.012), sd=i + 40, bev=0.0022)
    B("plinth_long", (-hw - fill, yb - 0.0060, 0.0), (hw + fill, yb + 0.0135, KICK - 0.013), bev=0.0022); B("rail_low", (-hw, yb + 0.0005, KICK - 0.014), (hw, yb + 0.0193, KICK + 0.026)); B("rail_top", (-hw, yb + 0.0005, ct - 0.036), (hw, yb + 0.0193, ct)); B("bottom", (-hw + 0.002, yb + 0.019, KICK + 0.007), (hw - 0.002, -0.007, KICK + 0.026)); B("back", (-hw, -0.007, KICK), (hw, -0.001, ct))
    for i in (0, 1, 3, 4): B("inner_shelf", (BAYS[i] - BW / 2 + t, yb + 0.060, 0.462), (BAYS[i] + BW / 2 - t, -0.008, 0.481), sd=i + 50)
    # record compartments: one shelf and one divider
    B("rec_shelf", (-BW / 2 + t / 2, yb + 0.004, REC[1] - 0.022), (BW / 2 - t / 2, -0.008, REC[1]), oak, 0.0016, "x", 61); B("rec_div", (-0.011, yb + 0.006, KICK + 0.026), (0.011, -0.008, ct - 0.001), paint, 0.0016, "z", 62); B("rec_floor", (-BW / 2 + t / 2, yb + 0.004, KICK + 0.0255), (BW / 2 - t / 2, -0.008, REC[0]), oak, 0.0010, "x", 63)
    # counter in one length with a shadow gap below, upper back in boards
    B("counter", (-hw - fill, yb - 0.016, ct), (hw + fill, -0.001, COUNTER), oak, 0.0030, "x", 64); B("upback", (-hw, -0.009, COUNTER), (hw, -0.001, H - 0.02)); bw = BW / 8
    for i in range(N * 8): B("board", (-hw + i * bw + 0.0004, -0.0145, COUNTER), (-hw + (i + 1) * bw - 0.0004, -0.0085, H - 0.03), bev=0.0014, grain="z", sd=i % 7)
    B("head", (-hw - fill, yu + 0.0005, H - 0.100), (hw + fill, yu + 0.0193, H - 0.018)); B("top", (-hw - fill, yu + 0.001, H - 0.020), (hw + fill, -0.001, H - 0.001)); y0 = yu + 0.001; prof = [(0, 0), (0, 0.070), (0.044, 0.070), (0.044, 0.060), (0.038, 0.055), (0.031, 0.045), (0.021, 0.030), (0.013, 0.018), (0.010, 0.010), (0.010, 0.0)]
    P.append(hl.sweep("cap", [(-hw - fill, y0, H - 0.070), (hw + fill, y0, H - 0.070)], prof[::-1], mat=paint)); P.append(hl.sweep("astragal", [(-hw - fill, y0, H - 0.106), (hw + fill, y0, H - 0.106)], [(0, 0), (0, 0.012), (0.004, 0.0115), (0.006, 0.006), (0.004, 0.0005)][::-1], mat=paint))
    if to:
        B("frieze", (-hw - fill, yu + 0.0005, H - 0.004), (hw + fill, yu + 0.0195, to), bev=0); y1 = yu + 0.0009; P.append(hl.sweep("crown", [(-hw - fill, y1, to), (hw + fill, y1, to)], _crown_profile()[::-1], mat=m("paint_trim_white"), caps=False))
        for i in range(N): bead(P, "field", BAYS[i] - BW / 2 + 0.046, BAYS[i] + BW / 2 - 0.046, H + 0.046, to - 0.150, y1, paint, [(0, 0), (0.0014, 0.0046), (0.0052, 0.0066), (0.0098, 0.0050), (0.0118, 0.0022), (0.0160, 0.0016), (0.0160, 0)])
    # shelves: painted boards with a solid front edge, on brass pins
    for i in range(N):
        for k, z in enumerate((SHELVES_MID if i == 2 else SHELVES)[1:]):
            x = BAYS[i]; B("shelf", (x - BW / 2 + t / 2 + 0.0008, yu + 0.020, z - ST), (x + BW / 2 - t / 2 - 0.0008, -0.0148, z), paint, 0.0012, "x", i * 7 + k); B("nosing", (x - BW / 2 + FR / 2 + 0.0045, yu + 0.0035, z - ST - 0.004), (x + BW / 2 - FR / 2 - 0.0045, yu + 0.0215, z), paint, 0.0024, "x", i * 7 + k + 80)
    join_at(P, "bookcase", root)
    # doors: two per bay, inset with an even gap, knob and two hinges with finials
    gap = 0.0024; z0, z1 = KICK + 0.026 + gap, ct - 0.036 - gap; dh = z1 - z0
    for i in (0, 1, 3, 4):
        xl = -hw + FR if i == 0 else BAYS[i] - BW / 2 + FR / 2 + 0.004; xr = hw - FR if i == 4 else BAYS[i] + BW / 2 - FR / 2 - 0.004; dw = (xr - xl - 3 * gap) / 2
        for s, side in ((-1, "left"), (1, "right")):
            hx = xl + gap if s < 0 else xr - gap; d = hl.shaker_front(ctx, f"door_{i}{side}", dw, dh, paint, (0, 0, 0), None, 0.020, 0.058, 0.008, side); q = [d]; kx = -s * (dw - 0.029)
            for v in d.data.vertices: v.co.y += 0.020
            q.append(hl.lathe("knob", [(0.0095, 0), (0.0095, 0.0015), (0.0060, 0.003), (0.0052, 0.010), (0.0060, 0.0145), (0.0125, 0.0185), (0.0145, 0.0225), (0.0135, 0.0262), (0.0085, 0.0282), (0, 0.0286)], (kx, 0, dh / 2 - 0.075), brass, None, 24, axis="y", rot=(0, 0, 0)))
            for z in (-dh / 2 + 0.075, dh / 2 - 0.075): q.append(hl.cyl("hinge", 0.0033, 0.050, (0, -0.0022, z - 0.025), brass, None, 0.0008, 10)); q += [hl.sphere("finial", 0.0040, (0, -0.0022, z + e * 0.0265), brass, None, 8) for e in (-1, 1)]
            d = join_at(q, f"door_{i}_{side}", root, (hx, yb + 0.0002, (z0 + z1) / 2)); ctx.hs(d, {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": 0, "max": 92 if (i, side) in ((0, "left"), (4, "right")) else 105, "name": "cabinet door", "feel": "cabinet_soft"}); ctx.col(d, (dw, 0.020, dh), (-s * dw / 2, 0.010, 0))
    # colliders
    C = lambda a, b: ctx.col(root, [abs(b[k] - a[k]) for k in range(3)], [(a[k] + b[k]) / 2 for k in range(3)])
    C((-hw - fill, yb, 0), (hw + fill, 0, KICK + 0.0265)); C((-hw - fill, yb - 0.016, ct - 0.02), (hw + fill, 0, COUNTER)); C((-hw, -0.0145, 0), (hw, 0, H)); C((-hw - fill, yu - 0.03, H - 0.1), (hw + fill, 0, H)); C((-0.44, yb + 0.004, REC[1] - 0.022), (0.44, 0, REC[1])); C((-0.011, yb + 0.006, 0.1), (0.011, 0, ct))
    if to: C((-hw - fill, yu, H), (hw + fill, 0, to))
    for i in range(N + 1): x = -hw + i * BW; C((x - FR / 2, yb, 0), (x + FR / 2, 0, ct)); C((x - FR / 2, yu, COUNTER), (x + FR / 2, 0, H - 0.05))
    for i in range(N):
        for z in (SHELVES_MID if i == 2 else SHELVES)[1:]: C((BAYS[i] - BW / 2, yu + 0.004, z - ST), (BAYS[i] + BW / 2, 0, z))
        if i != 2: C((BAYS[i] - BW / 2, yb + 0.060, 0.462), (BAYS[i] + BW / 2, 0, 0.481))
    return root
