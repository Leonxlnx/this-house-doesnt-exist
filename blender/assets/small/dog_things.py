"""Things of the dog. kind: bed (cushioned, dented where it sleeps), bowl (fill 0 empty, 1 food, 2 water), leash (hang: origin = hook; else coiled on a flat place), rope (chew toy with two knots), bone (nylon, chewed ends), biscuits (n)."""
from small_home_common import *
META = {"id": "dog_things", "size": [0.82, 0.62, 0.20], "room": "f1_mudroom"}

def bed(ctx, k, root, **_):
    A, B, sd = 0.325, 0.225, k.seed; n, m = 64, 14; out = k.m("shm_twill_olive"); fur = k.m("liv_teddy"); P = []; rings = []; uv = []; t = np.arange(n) / n * 2 * math.pi; c = superellipse(A, B, n, 2.9); nr = np.roll(c, -1, 0) - np.roll(c, 1, 0); nr = np.stack([nr[:, 1], -nr[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    front = np.clip(-c[:, 1] / B, 0, 1) ** 2 * np.exp(-(c[:, 0] / 0.17) ** 2); R = 0.083 * (1 - 0.40 * front) * (1 + 0.07 * np.sin(3 * t + sd) + 0.05 * np.sin(5 * t + 1.3)); P3 = np.column_stack([c, 0 * t]); R *= 1 + 0.10 * noise(P3, 7, sd); g = np.zeros((m, n, 3)); ph = np.arange(m) / m * 2 * math.pi
    for j, a in enumerate(ph): rr = R * (1.06 * math.cos(a)); z = R * 0.98 * math.sin(a); z = np.where(z < -R * 0.72, -R * 0.72 + (z + R * 0.72) * 0.15, z); g[j] = np.column_stack([c + nr * rr[:, None], z + R * 0.76])
    q = g.reshape(-1, 3); w = 0.0055 * noise(q, 26, sd + 1) + 0.0075 * creases(q, 11, sd + 2, 0.3); d = q - np.repeat(np.column_stack([c, R * 0.76])[None], m, 0).reshape(-1, 3); q = q + d / np.linalg.norm(d, axis=1, keepdims=True) * w[:, None] * (q[:, 2] > 0.02)[:, None]; g = q.reshape(m, n, 3); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(c, -1, 0) - c, axis=1))]); F, UV = [], []; arc = 0.52 / m
    for j in range(m):
        for i in range(n): f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([(b % m) * n + a % n for a, b in f]); UV += [(per[a], b * arc) for a, b in f]
    inner = np.array([[math.cos(ph[j] + math.pi / m) < -0.05 or (math.sin(ph[j] + math.pi / m) > 0.55 and math.cos(ph[j]) < 0.35)] * n for j in range(m)]).ravel(); P.append(np_mesh("bolster", q, F, UV, [out, fur], None, angle=95, mat_index=inner.astype(np.int32)))
    k_ = 9; rows = []
    for j in range(k_ + 1):
        s = 1 - j / k_ * 0.94; e = c * 0.885 * s; dome = 0.074 * (1 - s ** 5); dent = -0.030 * np.exp(-(((e[:, 0] - 0.03) / 0.17) ** 2 + ((e[:, 1] + 0.02) / 0.115) ** 2)); z = 0.012 + dome + dent; z = z + (0.007 * creases(np.column_stack([e, 0 * z]), 8, sd + 4, 0.35) + 0.004 * noise(np.column_stack([e, 0 * z]), 13, sd + 5)) * (1 - s ** 6); rows.append(np.column_stack([e, z]))
    G = np.array(rows); P.append(loft("cushion", G, fur, uv=lambda i, j: tuple(G[j][i % n][:2]), angle=95)); under = np.array([np.column_stack([c * 1.02, 0 * t + GAP + z]) for z in (0.0, 0.012)]); P.append(loft("under", under, out)); near = q[(np.abs(q[:, 0] - A * 0.55) < 0.025) & (np.abs(q[:, 2] - 0.050) < 0.025) & (q[:, 1] < 0)]; P.append(k.c(hl.box("tag", (0.026, 0.0012, 0.018), (A * 0.55, near[:, 1].min() - 0.0002, 0.050), None, None, 0, rot=(-6, 0, 6)), "offwhite"))
    o = bake(hl.join(P, "bed")); pose(o); join_at([o], "dog_bed", root); k.cols(root, ((0.60, 0.40, 0.07), (0, 0, 0.036)), ((0.74, 0.12, 0.135), (0, B + 0.005, 0.068)), ((0.12, 0.50, 0.13), (-A, 0, 0.066)), ((0.12, 0.50, 0.13), (A, 0, 0.066)), ((0.70, 0.10, 0.085), (0, -B, 0.043))); return k.prop(root, 2.4, "fabric", "dog bed", "compound")

def bowl(ctx, k, root, fill=None, **_):
    fill = k.seed % 3 if fill is None else int(fill); R, H = 0.102, 0.062; f = lambda p, s=3: [(a, b) for a, b, _ in hl.catmull([(a, b, 0) for a, b in p], s)]
    o = hl.lathe("bowl", [(0, 0.0040), (R - 0.022, 0.0040), (R - 0.018, 0), (R - 0.006, 0)] + f([(R - 0.001, 0.003), (R - 0.002, 0.020), (R - 0.009, 0.050), (R - 0.0105, 0.0590), (R - 0.0135, H), (R - 0.0170, 0.0595), (R - 0.0180, 0.050), (R - 0.0190, 0.022), (R - 0.030, 0.0125), (R - 0.050, 0.0110)], 2) + [(0, 0.0110)], n=48); k.c(o, "sage"); k.c(o, "offwhite", faces=lambda n, c: (np.hypot(c[:, 0], c[:, 1]) < R - 0.0145) & (c[:, 2] > 0.008)); k.wrap(o, "bowlname", 0.010, 0.046, arc=78, faces=lambda n, c: (c[:, 2] > 0.004) & (c[:, 2] < 0.050) & (np.hypot(c[:, 0], c[:, 1]) > R - 0.0135) & (np.abs(np.degrees(np.arctan2(c[:, 0], -c[:, 1]))) < 39)); P = [o]; mass = 0.62; r = k.r
    if fill == 1:
        ri = R - 0.021; n, m = 30, 7; g = []; lean = r.uniform(0, 6.28)
        for j in range(m + 1): s = 1 - j / m * 0.97; t = np.arange(n) / n * 2 * math.pi; x, y = ri * s * np.cos(t), ri * s * np.sin(t); z = 0.029 + 0.015 * (1 - s ** 2) + 0.007 * s * np.cos(t - lean); z += 0.0035 * noise(np.column_stack([x, y, 0 * x]), 70, k.seed) * (s < 0.98); g.append(np.column_stack([x, y, z]))
        G = np.array(g); P.append(k.scrap(loft("food", G, None, angle=25), "kibble", 0.06)); tree_z = lambda x, y: 0.029 + 0.015 * (1 - (x * x + y * y) / ri ** 2) + 0.007 * (x * math.cos(lean) + y * math.sin(lean)) / ri
        for i in range(52): a, q = r.uniform(0, 6.28), ri * 0.92 * math.sqrt(r.random()); x, y = q * math.cos(a), q * math.sin(a); bq = 0.0052 * r.uniform(0.85, 1.12); ba = np.arange(7) / 7 * 2 * math.pi; b = loft("bit", [np.column_stack([bq * s_ * np.cos(ba), bq * s_ * np.sin(ba), np.full(7, z_)]) for s_, z_ in ((0.72, -0.0027), (1.0, -0.0014), (1.0, 0.0014), (0.72, 0.0027))], angle=60); pose(b, (r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(0, 360)), (x, y, tree_z(x, y) + 0.0024)); P.append(k.scrap(b, "kibble", 0.06))
        mass += 0.16
    if fill == 2: P.append(hl.lathe("water", [(0, 0.0112), (R - 0.050, 0.0112), (R - 0.030, 0.0127), (R - 0.0193, 0.0222), (R - 0.0186, 0.0395), (0, 0.0395)], mat=k.m("k_water"), n=40)); mass += 0.70
    b = bake(hl.join(P, "bowl")); pose(b, (0, 0, r.uniform(-25, 25))); join_at([b], "dog_bowl", root); k.cols(root, ((R * 1.44, R * 1.44, 0.030 if fill else 0.012), (0, 0, 0.0155 if fill else 0.0065)), *[((0.016, R * 0.86, 0.056), (math.cos(a) * (R - 0.011), math.sin(a) * (R - 0.011), 0.029), (0, 0, math.degrees(a))) for a in np.arange(8) / 8 * 2 * math.pi]); return k.prop(root, mass, "ceramic", "dog bowl", "compound", breakable=True)

def _snap(k, at, rot):
    """Bolt snap: swivel eye, body, hook with its slide. Hook to -Z."""
    m = k.m("chrome"); P = [hl.tube("eye", [(0.0115 * math.cos(a), 0, 0.0120 * math.sin(a) + 0.013) for a in np.arange(14) / 14 * 6.283], 0.0019, mat=m, n=7, closed=True), hl.lathe("body", [(0, 0.0015), (0.0040, 0.0010), (0.0052, -0.004), (0.0040, -0.008), (0.0046, -0.012), (0.0046, -0.030), (0.0030, -0.032), (0, -0.032)], mat=m, n=12), hl.tube("hook", hl.catmull([(0.0030, 0, -0.026), (0.0085, 0, -0.034), (0.0095, 0, -0.046), (0.0040, 0, -0.056), (-0.0040, 0, -0.054), (-0.0075, 0, -0.045), (-0.0050, 0, -0.036), (-0.001, 0, -0.031)], 3), 0.0022, mat=m, n=7), hl.cyl("knob", 0.0016, 0.0060, (0, -0.0040, -0.020), m, None, 0.0005, 8, axis="y")]
    o = hl.join(P, "snap"); return pose(o, rot, at)

def leash(ctx, k, root, hang=False, **_):
    w, t = 0.019, 0.0026; r = k.r; col = ["rope1", "teal", "crimson"][k.seed % 3]; col = "teal" if col == "rope1" else col; P = []
    if hang:                                             # origin = the hook, wall behind (+Y)
        pts = [(-0.004, -0.018, -0.215), (-0.022, -0.017, -0.150), (-0.030, -0.016, -0.080), (-0.018, -0.015, -0.018), (0.0, -0.014, 0.003), (0.018, -0.015, -0.018), (0.029, -0.016, -0.080), (0.020, -0.017, -0.150), (0.004, -0.0205, -0.215)]
        nn = [(1, 0, 0.2), (1, 0, 0.3), (1, 0, 0), (0.8, 0, -0.6), (0, 0, -1), (-0.8, 0, -0.6), (-1, 0, 0), (-1, 0, 0.3), (-1, 0, 0.2)]; P.append(k.c(web("grip", pts, nn, w, t, None, 4), col));
        body = [(0.0, -0.019, -0.195), (0.003, -0.020, -0.30), (-0.004, -0.021, -0.42), (0.002, -0.020, -0.52), (0.0, -0.020, -0.575)]; bn = [(1, 0, 0), (0.7, -0.7, 0), (0, -1, 0), (0.5, -0.85, 0), (0.1, -1, 0)]; P.append(k.c(web("strap", body, bn, w, t, None, 6), col)); P.append(k.c(hl.box("stitch", (0.0075, w + 0.001, 0.030), (0.0, -0.0192, -0.205), None, None, 0.001, 1), col)); P.append(_snap(k, (0, -0.0205, -0.592), (0, 0, 14))); o = bake(hl.join(P, "leash")); c = coords(o); c[:, 1] = np.minimum(c[:, 1], -0.0015); set_coords(o, c); join_at([o], "leash", root); k.cols(root, ((0.05, 0.022, 0.20), (0, -0.018, -0.11)), ((0.024, 0.020, 0.44), (0, -0.020, -0.42))); return k.prop(root, 0.16, "fabric", "dog leash", "compound")
    n = 3; pts = []; lift = lambda i: 0.0030 + 0.0040 * i
    for i in range(n * 9): a = i / 9 * 2 * math.pi; ln = i / 9; rx, ry = 0.090 + 0.013 * math.sin(ln * 2.6 + k.seed), 0.072 + 0.014 * math.cos(ln * 2.1 + 1); pts.append((rx * math.cos(a) + 0.010 * math.sin(ln * 3), ry * math.sin(a) + 0.012 * math.cos(ln * 2.4), lift(ln)))
    end = pts[-1]; pts += [(end[0] + 0.034, end[1] - 0.024, 0.0085), (end[0] + 0.064, end[1] - 0.030, 0.0030)]; N = [(0.18 * math.sin(i * 1.7), 0.18 * math.cos(i * 1.3), 1) for i in range(len(pts))]; P.append(k.c(web("strap", pts, N, w, t, None, 5), col)); q = np.array(pts[0]); g = [q + [0, 0, 0], q + [-0.030, 0.030, 0.004], q + [-0.072, 0.050, 0.004], q + [-0.106, 0.026, 0.0], q + [-0.096, -0.012, -0.001], q + [-0.060, -0.010, 0.011], q + [0.0, 0.004, 0.012]]; P.append(k.c(web("grip", g, [(0, 0, 1), (0.2, 0.2, 1), (0, 0.8, 0.6), (-0.8, 0.1, 0.6), (0, -0.7, 0.7), (0, -0.2, 1), (0, 0, 1)], w, t, None, 5), col)); e = np.array(pts[-1]); P.append(_snap(k, tuple(e + [0.010, -0.002, 0.0065]), (90, 0, 88)))
    o = bake(hl.join(P, "leash")); pose(o); press(o, 0.005); center(o); join_at([o], "leash", root); return k.prop(root, 0.16, "fabric", "dog leash", "hull")

def rope(ctx, k, root, **_):
    r = k.r; P = []; L = 0.115; cols = ["rope1", "rope2", "rope1"]
    for p in range(3): path = [(0.0085 * math.cos(t * 9 + p * 2.094) + 0.012 * math.sin(t * 2.2), (t - 0.5) * L, 0.0085 * math.sin(t * 9 + p * 2.094)) for t in np.linspace(0, 1, 18)]; P.append(k.c(hl.tube("ply", path, 0.0082, n=8), cols[p]))
    for s in (-1, 1):
        y0 = s * (L / 2 + 0.010)
        for p in range(3): kn = [((0.0150 + 0.003 * math.sin(3 * a)) * math.cos(a + p * 2.09), y0 + 0.0135 * math.sin(2 * a + p * 1.1) * 0.9, (0.0150 + 0.003 * math.cos(2 * a)) * math.sin(a + p * 2.09)) for a in np.arange(16) / 16 * 2 * math.pi]; P.append(k.c(hl.tube("knot", kn, 0.0088, n=8, closed=True), cols[p]))
        for i in range(30): a = r.uniform(0, 6.28); q = 0.012 * math.sqrt(r.random()); e = r.uniform(0.030, 0.047); sp = 1 + r.uniform(0.5, 1.4); P.append(k.c(hl.tube("fray", [(q * math.cos(a), y0 + s * 0.012, q * math.sin(a)), (q * sp * math.cos(a), y0 + s * (0.012 + e * 0.55), q * sp * math.sin(a)), (q * sp * 1.4 * math.cos(a + 0.3), y0 + s * (0.012 + e), q * sp * 1.4 * math.sin(a + 0.3) - 0.004)], 0.0017, n=4), cols[i % 3]))
    low = min(coords(p)[:, 2].min() for p in P if p.name.startswith("knot")); o = bake(hl.join(P, "rope")); c = coords(o); c[:, 2] = 0.0016 * np.logaddexp(0, (c[:, 2] - low) * 0.94 / 0.0016); set_coords(o, c); pose(o); center(o)         # it lies on its knots, the loose strands spread on the floor
    join_at([o], "rope_toy", root); k.cols(root, ((0.026, 0.19, 0.026), (0, 0, 0.022)), ((0.040, 0.034, 0.040), (0, -0.068, 0.022)), ((0.040, 0.034, 0.040), (0, 0.068, 0.022))); return k.prop(root, 0.11, "fabric", "rope toy", "compound")

def bone(ctx, k, root, **_):
    sd = k.seed; out = []; L, w = 0.0600, 0.0125                       # half length to the lobe centres
    for s in (1, -1): out += [(s * (0.0148 + 0.0148 * math.cos(a)) * 1.0, s * (L + 0.0148 * math.sin(a))) for a in np.linspace(-0.95, 2.35, 9)] + [(s * (-0.0148 + 0.0148 * math.cos(a)), s * (L + 0.0148 * math.sin(a))) for a in np.linspace(0.80, 4.09, 9)]
    o = hl.extrude("bone", out, 0.023, (0, 0, 0), None, None, 0.0085, 4); m = o.modifiers.new("s", "SUBSURF"); m.levels = 1; hl.apply_mods(o); c = coords(o); c[:, 2] -= 0.0115; e = np.clip((np.abs(c[:, 1]) - 0.045) / 0.02, 0, 1); n = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-6); c += n * (-0.0022 * np.clip(noise(c, 160, sd), 0, 1) - 0.0016 * creases(c, 120, sd + 1, 0.4))[:, None] * e[:, None]; c[:, 2] *= 1 + 0.18 * e; set_coords(o, c); hl.smooth(o, 60); k.c(o, "bone"); rest(o); center(o); join_at([o], "bone", root); return k.prop(root, 0.13, "rubber", "chew bone", "hull")

def biscuits(ctx, k, root, n=3, **_):
    """Dog biscuits, baked a little uneven, one of them is only a half. Each is a prop."""
    r = k.r
    for i in range(n):
        q = r.uniform(0.9, 1.08); s_ = 0.0052; L = 0.0125; out = []
        for s in (1, -1): out += [(s * (s_ + s_ * math.cos(a)), s * (L + s_ * math.sin(a))) for a in np.linspace(-0.95, 2.35, 7)] + [(s * (-s_ + s_ * math.cos(a)), s * (L + s_ * math.sin(a))) for a in np.linspace(0.80, 4.09, 7)]
        half = i == 1 and n > 1; pts = [(x * q, max(y, -0.0015 + 0.0016 * math.sin(x * 900)) * q if half else y * q) for x, y in out]
        if half: pts = [p for j, p in enumerate(pts) if j == 0 or math.dist(p, pts[j - 1]) > 2e-4]
        o = hl.extrude("biscuit", pts, 0.0075, (0, 0, 0), None, None, 0.0016, 2); c = coords(o); c[:, 2] += 0.0008 * noise(c, 140, k.seed + i); set_coords(o, c); k.c(o, ["wheat", "tan", "brown"][r.randrange(3)]); rest(o); center(o); a = i * 2.3 + r.uniform(-0.5, 0.5); d = 0 if n == 1 else 0.022 + 0.013 * i; k.child(root, o, f"biscuit_{i}", 0.0028 if half else 0.0052, "food_hard", (d * math.cos(a), d * math.sin(a), 0), (0, 0, r.uniform(0, 360)), "dog biscuit")
    return root

KINDS = {f.__name__: f for f in (bed, bowl, leash, rope, bone, biscuits)}
def build(ctx, seed=0, kind="bowl", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("dog_" + kind), **p)
