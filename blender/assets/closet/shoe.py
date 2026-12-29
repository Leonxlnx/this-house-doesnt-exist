"""One shoe (side=1 left, -1 right). kind: sneaker, runner, loafer, chelsea, pump, slipper. Built like the real one: outsole, upper lofted from the sole edge to the top line,
lining, insole, laces or elastic. Prop, origin: floor, middle of the length; the toe points to -Y. LEN[kind] = length."""
import math
import numpy as np
import hl
import lighter
from mathutils import Matrix, Vector
from garment_kit import lattice, np_mesh
META = {"id": "shoe", "size": [0.11, 0.29, 0.12], "room": "f2_closet"}
LEN = {"sneaker": 0.292, "runner": 0.300, "loafer": 0.290, "chelsea": 0.295, "pump": 0.248, "slipper": 0.265}
MATS = {"sneaker": ("bed_shoe_white", "bed_shoe_sole", "bed_shoe_tan", "bed_shoe_lining"), "runner": ("bed_shoe_mesh", "bed_shoe_sole", "bed_shoe_orange", "bed_shoe_dark"), "loafer": ("bed_leather_brown", "bed_shoe_heel", "bed_leather_brown", "bed_shoe_tan"),
        "chelsea": ("bed_suede_tan", "bed_shoe_heel", "bed_shoe_elastic", "bed_shoe_tan"), "pump": ("leather_black", "leather_black", "leather_black", "bed_shoe_nude"), "slipper": ("bed_wool_grey", "bed_suede_tan", "bed_shoe_shearling", "bed_shoe_shearling")}
OUT = [(0, 0.0), (0.012, 0.045), (0.05, 0.090), (0.11, 0.126), (0.20, 0.160), (0.33, 0.180), (0.48, 0.168), (0.62, 0.142), (0.78, 0.128), (0.90, 0.110), (0.97, 0.070), (1.0, 0.0)]
INN = [(0, 0.0), (0.012, 0.050), (0.05, 0.098), (0.11, 0.134), (0.20, 0.164), (0.33, 0.176), (0.48, 0.140), (0.62, 0.112), (0.78, 0.114), (0.90, 0.104), (0.97, 0.068), (1.0, 0.0)]
# opening: middle (share of the length from the toe), half length, half width, height front, side, back above the insole; pitch of the heel, thickness of the sole front/heel
FORM = {"sneaker": dict(c=0.735, a=0.205, b=0.108, hf=0.082, hs=0.056, hb=0.072, pitch=0.004, sole=(0.028, 0.032), lip=0.012, wide=1.0), "runner": dict(c=0.735, a=0.200, b=0.110, hf=0.082, hs=0.054, hb=0.076, pitch=0.010, sole=(0.024, 0.036), lip=0.006, wide=1.0),
        "loafer": dict(c=0.700, a=0.250, b=0.112, hf=0.056, hs=0.046, hb=0.060, pitch=0.022, sole=(0.0065, 0.0065), lip=0.0, wide=0.95), "chelsea": dict(c=0.770, a=0.170, b=0.108, hf=0.128, hs=0.118, hb=0.132, pitch=0.026, sole=(0.0080, 0.0080), lip=0.0, wide=0.97),
        "pump": dict(c=0.610, a=0.345, b=0.120, hf=0.018, hs=0.034, hb=0.056, pitch=0.070, sole=(0.0040, 0.0040), lip=0.0, wide=0.82), "slipper": dict(c=0.690, a=0.250, b=0.118, hf=0.060, hs=0.044, hb=0.052, pitch=0.0, sole=(0.012, 0.012), lip=0.0, wide=1.05)}

def LOOSE(kind, side, mats): return kind == "sneaker" and side < 0 and bool(mats)          # the right one of the dark pair was not tied again

def _outline(L, wide, point, n=36):
    """Half outlines from toe to heel, denser at the ends. Returns x (outer positive), s for one closed loop: toe, outside, heel, inside."""
    s = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, n + 1)); f = lambda T: np.interp(s, *zip(*T)); g = lambda x: np.convolve(np.pad(x, 2, mode="edge"), [0.08, 0.22, 0.4, 0.22, 0.08], "valid") * np.where((s < 1e-9) | (s > 1 - 1e-9), 0, 1); a, b = g(f(OUT)), g(f(INN))
    if point: k = np.clip(s / 0.33, 0, 1) ** 0.40; a, b = a * k, b * k
    return np.concatenate([a, -b[-2:0:-1]]) * L * wide, np.concatenate([s, s[-2:0:-1]])

def build(ctx, seed=0, kind="sneaker", side=1, mats=None):
    root = ctx.root("shoe"); L = LEN[kind]; F = FORM[kind]; up_, so, ac, li = (ctx.mat(m) for m in (mats or MATS[kind])); x, s = _outline(L, F["wide"], kind == "pump"); n = len(x); y = (s - 0.5) * L; P = []
    ss = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1)); spring = lambda q: 0.009 * np.clip(1 - q / 0.26, 0, 1) ** 2; pitch = lambda q: F["pitch"] * ss(0.34, 0.80, q); ts = lambda q: F["sole"][0] + (F["sole"][1] - F["sole"][0]) * ss(0.3, 0.8, q); zt = lambda q: pitch(q) + spring(q) + ts(q); cx = 0.012 * L * np.clip(1 - s / 0.4, 0, 1) * -1; x = x + cx
    cy = (F["c"] - 0.5) * L; ang = np.arctan2(x * 1.0, -(y - cy)); th = ang                                          # 0 = toe, +-pi = heel
    a, b = F["a"] * L, F["b"] * L; col = np.stack([b * np.sin(th) * (1 - 0.10 * np.cos(th)), cy - a * np.cos(th) * np.where(np.cos(th) > 0, 1.0, 0.93)], 1); c = np.cos(th); hz = np.where(c > 0, F["hs"] + (F["hf"] - F["hs"]) * c ** 2, F["hs"] + (F["hb"] - F["hs"]) * c ** 2); q1 = col[:, 1] / L + 0.5
    P0 = np.stack([x * 0.985, y * 0.985, zt(s) - F["lip"]], 1); P1 = np.stack([col[:, 0], col[:, 1], zt(np.clip(q1, 0, 1)) + hz], 1); d = np.linalg.norm(P1 - P0, axis=1, keepdims=True); fr = np.clip(c, 0, 1)[:, None] ** 0.8
    out = np.stack([x, y - cy * 0.6, x * 0], 1); out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9); T0 = (np.array([0, 0, 1.0]) + out * (0.30 if kind != "pump" else 0.10)) * d * (0.95 - 0.10 * fr); inst = np.array([0, 0.90, 0.42 if kind != "chelsea" else 1.4]); T1 = (fr * inst + (1 - fr) * (np.array([0, 0, 1.0]) - out * (0.18 if kind != "chelsea" else 0.0))) * d * (1.0 + 0.25 * fr)
    if kind == "pump": T1 = (fr * np.array([0, 0.9, 0.05]) + (1 - fr) * (np.array([0, 0, 1.0]) - out * 0.12)) * d
    def U(v, idx=slice(None)):
        h = lambda A: A[idx]; return (2 * v ** 3 - 3 * v ** 2 + 1) * h(P0) + (v ** 3 - 2 * v ** 2 + v) * h(T0) + (-2 * v ** 3 + 3 * v ** 2) * h(P1) + (v ** 3 - v ** 2) * h(T1)
    vs = np.linspace(0, 1, 15); G = np.array([U(v) for v in vs]); A = np.degrees(np.abs(th)); m = len(vs); Fc, UV, MI = [], [], []; ring = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(G[4], -1, 0) - G[4], axis=1))]); ht = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G.mean(1), axis=0), axis=1))])
    def region(j, i):
        v, w = (vs[j] + vs[j + 1]) / 2, (A[i] + A[(i + 1) % n]) / 2
        if kind == "sneaker": return 1 if w > 163 and v > 0.55 else 0
        if kind == "runner": return 1 if (w > 150 and v > 0.45) or (v < 0.22 and w < 40) or (52 < w - 26 * v < 62) or (72 < w - 26 * v < 82) else 0
        if kind == "chelsea": return 1 if 74 < w < 118 and v > 0.40 else 0
        return 0
    t = 0.0026 if kind not in ("pump", "loafer") else 0.0016; I = []
    for v in (1.0, 0.985, 0.90, 0.78, 0.62, 0.45): Q = U(v); ce = np.array([0, cy, 0]); w = (Q - ce) * [1, 1, 0]; w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9); I.append(Q if v == 1.0 else Q - w * t + np.concatenate([np.zeros((n, 2)), -0.0004 - (t * fr if v < 0.98 else 0 * fr)], 1))
    I = np.array(I); R = np.array([[region(j, i) for i in range(n)] for j in range(m - 1)]); mr, mc = lighter.borders(R, True); jr, ic = lighter.loft(G, 0.0009, True, mr, mc); ic = sorted({*ic, *lighter.pick(I, 0.0005, True)}); w = len(ic); jl = lighter.pick(np.swapaxes(I, 0, 1), 0.0010, must=(1,))          # as drawn first: 14 x 72 fields, now only the rows and columns that carry the shape (0.9 mm, a soft and matt thing; a pixel at 40 cm is 0.5); the borders of the materials stay where they were
    for a_, b_ in zip(range(len(jr) - 1), range(1, len(jr))):
        for q in range(w): i, k = ic[q], (q + 1) % w; e = ring[ic[k]] + (ring[n] if not k else 0); Fc.append([a_ * w + q, a_ * w + k, b_ * w + k, b_ * w + q]); UV += [(ring[i], ht[jr[a_]]), (e, ht[jr[a_]]), (e, ht[jr[b_]]), (ring[i], ht[jr[b_]])]; MI.append(int(R[jr[a_], i]))
    P.append(np_mesh("upper", G[np.ix_(jr, ic)].reshape(-1, 3), Fc, UV, [up_, ac], mat_index=MI, angle=55)); P.append(lattice("lining", I[np.ix_(jl, ic)], li, True, False, angle=60)); ins = np.stack([x * 0.90, y * 0.93, zt(s) + 0.0035], 1); ins = ins[ic]; P.append(np_mesh("insole", ins, [list(range(w))], [(p[0], p[1]) for p in ins], li)); P.append(lattice("inwall", np.array([I[-1][ic], ins]), li, True, False, angle=60))
    P.append(hl.tube("topline", lighter.path(P1, 0.0006, True), 0.0011 if kind != "slipper" else 0.0085, mat=up_ if kind != "slipper" else ac, n=5 if kind != "slipper" else 8, closed=True))
    # sole
    e = {"sneaker": 0.0035, "runner": 0.0060, "loafer": 0.0040, "chelsea": 0.0050, "pump": 0.0010, "slipper": 0.0030}[kind]; O = np.stack([x + out[:, 0] * e, y + out[:, 1] * e, x * 0], 1); top, bot = zt(s), pitch(s) + spring(s); lift = np.array([0, 0, 1.0])
    rows = [(0.94, top + 0.0004), (0.998, top), (1.0, top - 0.0015), (1.0 if kind != "runner" else 1.012, (top * 0.55 + bot * 0.45)), (0.995 if kind != "runner" else 1.0, bot + 0.0018), (0.975, bot)]
    S = np.array([np.stack([O[:, 0] * k, O[:, 1] * k, z], 1) for k, z in rows]); sc = lighter.pick(S, 0.0002, True); S = S[:, sc]; P.append(lattice("sole", S[::-1], so, True, False, angle=40)); P.append(np_mesh("tread", S[-1], [list(range(len(sc)))[::-1]], [(p[0], p[1]) for p in S[-1][::-1]], so if kind not in ("runner",) else li))
    if kind in ("loafer", "chelsea", "pump"): P.append(lattice("welt", np.array([np.stack([O[sc, 0] * 0.992 + out[sc, 0] * d_, O[sc, 1] * 0.992 + out[sc, 1] * d_, top[sc] + z_], 1) for z_, d_ in ((-0.0006, 0.0009), (0.0006, 0.0010), (0.0013, 0.0), (0.0006, -0.0012))]), so if kind != "pump" else up_, True, False, angle=80))          # the visible three sides of the cord between sole and upper
    if kind in ("loafer", "chelsea"):                       # stacked heel
        i = np.where(s > 0.735)[0]; H = O[i] * [0.985, 0.992, 0]; H = H[np.argsort(np.arctan2(H[:, 0], H[:, 1] - 0.36 * L))]; H = H[lighter.pick(H, 0.0003)]; k = len(H); z1 = pitch(np.clip(H[:, 1] / L + 0.5, 0, 1)) + 0.0004; rowsH = np.array([np.stack([H[:, 0], H[:, 1], z1], 1), np.stack([H[:, 0] * 0.975, H[:, 1] * 0.992, z1 * 0 + 0.0045], 1), np.stack([H[:, 0] * 0.975, H[:, 1] * 0.992, z1 * 0], 1)]); P.append(lattice("heel", rowsH, so, True, True, angle=40)); P.append(np_mesh("heel_b", rowsH[-1], [list(range(k))], [(p[0], p[1]) for p in rowsH[-1]], so))
    if kind == "pump":
        hz_ = F["pitch"]; R = []
        for f in np.linspace(0, 1, 9): r = 0.0062 + 0.0200 * (1 - f) ** 3.2; z = (hz_ + 0.0015) * (1 - f); yc = 0.5 * L - 0.026 + 0.004 * math.sin(math.pi * f) - 0.004 * f; R.append([(r * math.sin(q) * (0.95 if f < 0.2 else 1), yc - r * math.cos(q) * (1.0 + 0.25 * (1 - f) ** 3) * (0.8 if math.cos(q) > 0 else 1), z if f else hz_ + 0.002) for q in np.linspace(0, 2 * math.pi, 17)[:-1]])
        R = np.array(R)[::-1]; P.append(lattice("stiletto", R[np.ix_(*lighter.loft(R, 0.0004, True))], so, True, True, angle=60)); P.append(hl.cyl("tip", 0.0064, 0.004, (0, 0.5 * L - 0.030, 0), li, None, 0.0006, 16))
    on = lambda deg, v, l=0.0: (lambda i, Q: Q + (np.array([Q[0] * 0, -0.35 * max(0, math.cos(math.radians(deg))), 1.0]) * l))(int(np.argmin(np.abs(np.degrees(th) - deg))), U(v, int(np.argmin(np.abs(np.degrees(th) - deg)))))
    def eyelet(deg, v):
        i = int(np.argmin(np.abs(np.degrees(th) - deg))); d = np.cross(U(v, (i + 1) % n) - U(v, i - 1), U(v + 0.01, i) - U(v - 0.01, i)); d = d / np.linalg.norm(d) * (1 if d[2] > 0 else -1); o = hl.lathe("eye", [(0.0024, -0.0006), (0, 0.0015)], mat=li, n=8); o.data.transform(Matrix.Translation(Vector(tuple(U(v, i) + d * 0.0016))) @ Vector((0, 0, 1)).rotation_difference(Vector(tuple(d))).to_matrix().to_4x4()); return o          # a shallow cone of 8 triangles with round shading on the stay (which lies 1.6 mm up); its open side is in the leather
    if kind in ("sneaker", "runner"):
        lc = ctx.mat("bed_shoe_lace"); T = []                  # tongue, eyestays, laces, bow
        for v in np.linspace(0.36, 1.0, 9): a_, b_ = on(-15, v), on(15, v); T.append([a_ * (1 - u) + b_ * u + np.array([0, 0.0, -0.0010 + 0.0050 * math.sin(math.pi * u)]) for u in np.linspace(0, 1, 7)])
        e_ = np.array(T[-1]); T += [e_ + [0, 0.010, 0.016], e_ + [0, 0.014, 0.026]]; T = np.array(T); P.append(lattice("tongue", T[np.ix_(*lighter.loft(T, 0.0005))], up_ if kind == "sneaker" else ac, False, False, angle=60, both=0.0030)); V = np.linspace(0.42, 0.95, 6)
        for sx in (-1, 1): P.append(lattice("stay", np.array([[on(sx * d_, v, 0.0016 if 0 < k_ < 3 else -0.0006) for k_, d_ in list(enumerate((13, 14, 27, 28)))[::sx]] for v in np.linspace(0.36, 0.992, 9)]), up_ if kind == "sneaker" else ac, False, False, angle=60)); P += [eyelet(sx * 19, v) for v in V]
        for q, v in enumerate(V): A_, B_ = on(-19, v, 0.0028), on(19, v, 0.0028); P.append(hl.tube("lace", [tuple(A_ * (1 - u) + B_ * u + np.array([0, 0, 0.0046 * math.sin(math.pi * u)])) for u in np.linspace(0, 1, 5)], 0.0024, mat=lc, n=6, scale=None))
        c0 = (on(-19, V[-1], 0.0) + on(19, V[-1], 0.0)) / 2 + np.array([0, -0.003, 0.0085])
        q = lambda w: hl.stable("lace", kind, mats, side, w) / 499 - 1          # -1 to 1: nobody ties two bows alike
        if LOOSE(kind, side, mats):                             # stepped out of without untying the other one: the ends hang over the sides
            for sx in (-1, 1): long = 0.62 - 0.16 * sx * q("end"); P.append(hl.tube("end", lighter.path(hl.catmull([tuple(on(sx * 19, V[-1], 0.0024)), tuple(on(sx * 27, 0.965, 0.0060)), *[tuple(on(sx * d_, 0.96 - long * t, 0.0010) + np.array([sx * 0.0036, -0.0012, 0])) for d_, t in ((44, 0.10), (56, 0.40), (61 + 5 * q("side"), 0.72), (70 + 7 * q("tip"), 1.0))]], 5), 0.0004, turn=45), 0.0021, mat=lc, n=6))
        else:
            for sx in (-1, 1): a_, b_ = 1 + 0.26 * q(("loop", sx)), 1 + 0.30 * q(("end", sx)); f_ = np.array([a_, a_, 1]); P.append(hl.tube("bow", lighter.path(hl.catmull([tuple(c0), tuple(c0 + np.array([sx * 0.018, -0.010, 0.006]) * f_), tuple(c0 + np.array([sx * 0.036, -0.016, -0.004]) * f_), tuple(c0 + np.array([sx * 0.030, -0.026, -0.010]) * f_), tuple(c0 + [sx * 0.010, -0.010, -0.001]), tuple(c0)], 4), 0.0004, turn=45), 0.0021, mat=lc, n=6)); P.append(hl.tube("end", lighter.path(hl.catmull([tuple(c0), tuple(c0 + [sx * 0.012, -0.020, 0.001]), tuple(c0 + [sx * (0.024 + 0.006 * q("side")), -0.044 * b_, -0.012]), tuple(c0 + [sx * (0.030 + 0.010 * q("tip")), -0.062 * b_, -0.012 - 0.008 * b_])], 4), 0.0004, turn=45), 0.0021, mat=lc, n=6))
            P.append(hl.sphere("knot", 0.0050, tuple(c0), lc, None, 8, (1.2, 0.9, 0.8)))
    if kind == "sneaker": mz = (top * 0.62 + bot * 0.38)[sc]; P.append(lattice("foxing", np.array([np.stack([O[sc, 0] * 1.0002 + out[sc, 0] * d_, O[sc, 1] * 1.0002 + out[sc, 1] * d_, mz + z_], 1) for z_, d_ in ((-0.0013, -0.0004), (-0.0006, 0.0014), (0.0006, 0.0014), (0.0013, -0.0004))]), ac, True, False, angle=80))
    if kind == "loafer":
        P.append(hl.tube("apron", lighter.path([tuple(on(d_, 0.56 + 0.10 * (abs(d_) / 62) ** 2, 0.0008)) for d_ in np.linspace(-62, 62, 33)], 0.0006), 0.0021, mat=up_, n=6)); P.append(lattice("strap", np.array([[on(d_, v, 0.0030 if 0 < k_ < 3 else 0.0002) for d_ in np.linspace(-64, 64, 21)] for k_, v in enumerate((0.70, 0.715, 0.88, 0.895))]), up_, False, False, angle=60))
    if kind == "chelsea":
        for d_ in (0, 180): A_ = on(d_, 0.96, 0); sy = 1 if d_ == 180 else -1; P.append(hl.sweep("pull", lighter.path(hl.catmull([tuple(A_ + [0, sy * 0.002, -0.014]), tuple(A_ + [0, sy * 0.0045, 0.006]), tuple(A_ + [0, sy * 0.002, 0.022]), tuple(A_ + [0, -sy * 0.003, 0.008])], 4), 0.0004, turn=40), hl.rounded_rect(0.015, 0.0018, 0.0006, 1), mat=ac, up=(0, 1, 0)))
    o = hl.join(P, "shoe_body")
    if side < 0:
        o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
    o.parent = root; w = float(np.abs(x).max()) * 2; hb = F["hb"] + F["pitch"] + F["sole"][1]; ctx.col(root, (w, L * 0.98, 0.030 if kind != "pump" else 0.02), (0, 0, 0.016)); ctx.col(root, (w * 0.72, L * 0.56, hb * 0.80), (0, L * 0.20, hb * 0.42)); ctx.col(root, (w * 0.80, L * 0.42, 0.055), (0, -L * 0.22, 0.034))
    ctx.hs(root, {"prop": True, "mass": {"chelsea": 0.55, "slipper": 0.18, "pump": 0.26}.get(kind, 0.36), "mat": "rubber" if kind in ("sneaker", "runner", "slipper") else "wood", "collider": "compound", "friction": 0.9, "name": {"runner": "running shoe", "chelsea": "ankle boot"}.get(kind, kind)}); return root
