"""Clockwork metronome, 0.115 x 0.115 x 0.222 m: walnut pyramid with an open front, printed brass scale, steel pendulum with a sliding brass weight, winding key at the right side.
Origin: middle of the footprint; front faces -Y. Parts for app/src/behaviors/metronome.js: "pendulum" (pivot low in the case, turned about y), child "weight" (moves along the rod: hs.lo and hs.hi
= heights above the pivot for 208 and 40 beats a minute), "key"."""
import math
from mathutils import Matrix
import hl
from study_common import B, block, join_at, lettering, ringed, rod
import lean
META = {"id": "metronome", "size": [0.12, 0.12, 0.222], "room": "f1_study"}
W0, W1, Z0, Z1 = 0.0540, 0.0225, 0.022, 0.212                             # half width at the foot and at the top of the pyramid
half = lambda z: W0 + (W1 - W0) * (z - Z0) / (Z1 - Z0)
PZ, LO, HI = 0.046, 0.030, 0.136                                           # pivot of the pendulum, reach of the weight

@lean.on
def build(ctx, seed=0):
    root = ctx.root("metronome"); wood, br, st, bk = ctx.mat("study_walnut"), ctx.mat("study_brass_satin"), ctx.mat("study_steel"), ctx.mat("study_felt_black"); P = []; t = 0.0070
    # base with a rounded edge, four sides leaning in, cap; the front is open above a low board
    P.append(hl.box("base", (0.116, 0.116, 0.0120), (0, 0, 0.0100), wood, None, 0.0035, 4, grain="x", seed=3)); P.append(hl.box("step", (0.1115, 0.1115, 0.0070), (0, 0, 0.0190), wood, None, 0.0020, 3, grain="x", seed=4))
    q = lambda x0, x1, y0, y1, z: [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; a, b = half(Z0), half(Z1)
    for s in (-1, 1): lo = sorted((s * a, s * (a - t))); hi = sorted((s * b, s * (b - t))); P.append(block("side", q(*lo, -a, a, Z0), q(*hi, -b, b, Z1), wood, bev=0.0012, segs=2, seed=6 + s))
    P.append(block("rear", q(-a + t - 0.0005, a - t + 0.0005, a - t, a, Z0), q(-b + t - 0.0005, b - t + 0.0005, b - t, b, Z1), wood, bev=0.0008, segs=1, seed=9)); z = 0.0410; c = half(z)
    P.append(block("front_low", q(-a + t - 0.0005, a - t + 0.0005, -a, -a + t, Z0), q(-c + t - 0.0005, c - t + 0.0005, -c, -c + t, z), wood, bev=0.0010, segs=2, seed=11))
    P.append(hl.box("cap", (2 * b + 0.0065, 2 * b + 0.0065, 0.0065), (0, 0, Z1 + 0.0028), wood, None, 0.0026, 3, grain="x", seed=12))
    for x in (-1, 1): P += [hl.cyl("foot", 0.0065, 0.0046, (x * 0.044, y * 0.044, 0), ctx.mat("study_rubber"), None, 0.0008, 16) for y in (-1, 1)]
    # inside: dark board that leans back, the scale on it. The pendulum hangs upright in front of them, so its upper half is free to swing past the sides
    zt = Z1 - 0.004; P.append(block("inner", q(-a + t, a - t, -0.0350, -0.0332, Z0), q(-b + t, b - t, -0.0182, -0.0166, zt), bk, bev=0.0002, segs=1))
    y0, y1, z0, z1 = -0.0322, -0.0199, 0.060, 0.196; P.append(block("scale", q(-0.0090, 0.0090, y0 - 0.0009, y0, z0), q(-0.0090, 0.0090, y1 - 0.0009, y1, z1), br, bev=0.0003, segs=1)); tilt = math.degrees(math.atan2(y1 - y0, z1 - z0)); ink = ctx.mat("study_print_dark")
    at = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0) - 0.00095; marks = [208, 184, 160, 138, 120, 104, 88, 76, 66, 58, 50, 44, 40]
    for i, m in enumerate(marks): h = PZ + LO + (HI - LO) * i / (len(marks) - 1); s = -1 if i % 2 else 1; P.append(hl.box("tick", (0.0052, 0.0002, 0.0003), (s * 0.0060, at(h), h), ink, None, 0, 1)); P.append(lettering("mark", str(m), 0.0036, ink, (s * 0.0050 - s * 0.0100, at(h), h), "sans", 0.0001, (90 - tilt, 0, 0)))
    # works seen through the opening: pivot bridge, spring barrel, escapement wheel
    y = -0.0340; P.append(hl.box("bridge", (0.036, 0.0022, 0.016), (0, y, PZ - 0.001), br, None, 0.0005, 1)); P.append(hl.cyl("arbor", 0.0016, 0.0068, (0, y, PZ), st, None, 0.0003, 10, axis="y")); P += [hl.cyl("screw", 0.0018, 0.0012, (s * 0.0145, y - 0.0010, PZ - 0.001), st, None, 0.0003, 10, axis="y") for s in (-1, 1)]
    P.append(hl.lathe("collar", [(0.0036, 0), (0.0066, 0.0006), (0.0060, 0.0020), (0.0036, 0.0024)], (W0 - 0.0021, 0, 0.0405), br, None, 20, axis="x")); join_at(P, "metronome_body", root)
    # pendulum: flat steel rod, lead at its lower end behind the low front board, arrow tip
    y = -0.0415; L = 0.151; Q = [hl.box("rod", (0.0022, 0.0009, L), (0, 0, L / 2 - 0.004), st, None, 0.0002, 1), hl.cyl("hub", 0.0042, 0.0036, (0, 0.0018, 0), br, None, 0.0005, 18, axis="y"), hl.cyl("lead", 0.0095, 0.0060, (0, 0.0030, -0.0135), st, None, 0.0010, 22, axis="y"), hl.box("tail", (0.0030, 0.0010, 0.0140), (0, 0, -0.0070), st, None, 0.0002, 1)]
    Q += [hl.box("notch", (0.0030, 0.0011, 0.0003), (0, 0, LO + (HI - LO) * i / 12), bk, None, 0, 1) for i in range(13)]; Q.append(hl.extrude("tip", [(-0.0022, 0), (0.0022, 0), (0.0, 0.0065)], 0.0009, (0, 0.00045, L - 0.0045), st, None, 0.0001, 1, plane="xz")); p = join_at(Q, "pendulum", root, (0, y, PZ)); ctx.hs(p, {"part": "pendulum"})
    # weight: brass trapezium with a spring at the back
    h = 0.0150; w = block("weight", [(-0.0062, -0.0036, -h / 2), (0.0062, -0.0036, -h / 2), (0.0062, 0.0016, -h / 2), (-0.0062, 0.0016, -h / 2)], [(-0.0092, -0.0036, h / 2), (0.0092, -0.0036, h / 2), (0.0092, 0.0016, h / 2), (-0.0092, 0.0016, h / 2)], br, bev=0.0008, segs=3); w = join_at([w, hl.box("spring", (0.0060, 0.0005, 0.0100), (0, 0.0021, 0), st, None, 0.0001, 1)], "metronome_weight", p, (0, 0, LO + (HI - LO) * 7 / 12)); ctx.hs(w, {"part": "weight", "lo": LO, "hi": HI})
    # winding key
    k = [hl.cyl("shaft", 0.0020, 0.0135, (0, 0, 0), br, None, 0.0004, 12, axis="x")]; k.append(hl.extrude("wing", hl.catmull([(0.0, -0.0020), (0.006, -0.0085), (0.013, -0.0115), (0.0175, -0.0060), (0.0150, 0.0), (0.0175, 0.0060), (0.013, 0.0115), (0.006, 0.0085), (0.0, 0.0020)], 3), 0.0016, (0.0125, 0.0008, 0), br, None, 0.0005, 2, plane="xz")); k = join_at(k, "winding_key", root, (W0 - 0.0010, 0, 0.0405)); ctx.hs(k, {"part": "key"})
    for z0, z1 in ((0, 0.024), (0.024, 0.085), (0.085, 0.150), (0.150, 0.218)): w = 0.116 if z1 < 0.03 else 2 * half((z0 + z1) / 2); ctx.col(root, (w, w, z1 - z0), (0, 0, (z0 + z1) / 2))
    ctx.hs(root, {"prop": True, "mass": 0.62, "mat": "wood", "collider": "compound", "name": "metronome", "behavior": "metronome"}); return root
