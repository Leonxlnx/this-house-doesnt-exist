"""Wool. kind: ball (color 0 rose, 1 grey green, 2 cream; a loose end lies beside it), skein (twisted hank with a paper band), knitting (a scarf begun on two needles with its ball)."""
from small_home_common import *
META = {"id": "yarn", "size": [0.09, 0.09, 0.085], "room": "f1_living"}

def _wind(k, R, color, seed):
    """Bands of strands wound over a ball, every band in another direction."""
    r = random.Random(seed); P = [k.scrap(hl.sphere("core", R * 0.985, n=18), f"yarn{color}", 0.045)]
    for i in range(9):
        ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); u = ax.orthogonal().normalized(); v = ax.cross(u); off = r.uniform(-0.35, 0.35); w = r.uniform(0.26, 0.40); a0 = r.uniform(0, 6.28); span = r.uniform(2.6, 4.4); g = []; rr = R * (1.0 + 0.010 * (i % 5))
        for b in np.linspace(-1, 1, 5):
            row = []
            for a in np.linspace(0, 1, 17): t = a0 + span * a; lat = off + b * w * (0.35 + 0.65 * math.sin(math.pi * a) ** 0.5); p = (u * math.cos(t) + v * math.sin(t)) * math.cos(lat) + ax * math.sin(lat); e = min(1, (1 - abs(b)) * 6) * min(1, math.sin(math.pi * a) * 5 + 0.15); row.append(tuple(p * (rr - R * 0.030 * (1 - e))))
            g.append(row)
        o = sheet("band", g, angle=80); u0, v0, u1, v1 = RECT[f"yarn{color}"]; uv = uv_get(o); L = 0.045; l, lf, lt, nn = loops(o); I = 17; gi = np.array([(q // I, q % I) for q in l], float); uv[:, 0] = u0 + (0.03 + 0.94 * gi[:, 0] / 4) * (u1 - u0); cc = np.bincount(lf, gi[:, 1]) / 4; cell = np.floor(cc / 2)[lf]; uv[:, 1] = v0 + (0.03 + 0.94 * np.clip((gi[:, 1] - cell * 2) / 2, 0, 1)) * (v1 - v0); uv_set(o, uv); k._sheet(o)
        n = np.array([p.normal @ Vector(p.center) for p in o.data.polygons]).mean()
        if n < 0: o.data.flip_normals()
        P.append(o)
    o = bake(hl.join(P, "ball")); c = coords(o); return set_coords(o, c * (1 + 0.025 * noise(c, 26, seed))[:, None] * [1, 1, 0.94])

def ball(ctx, k, root, color=None, **_):
    c = (k.seed if color is None else color) % 3; R = 0.042; o = _wind(k, R, c, k.seed + 3); pose(o); r = k.r; a = r.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); q = [d * R * 0.80 + Vector((0, 0, 0.022)), d * (R * 1.02) + Vector((0, 0, 0.008)), *[(d * math.cos(t) + s * math.sin(t)) * e + Vector((0, 0, 0.0021)) for t, e in ((0.30, 0.049), (0.75, 0.054), (1.25, 0.051), (1.70, 0.056), (2.0 + r.uniform(0, 0.5), 0.063))]]          # the loose end lies round its foot
    t = hl.tube("end", hl.catmull([tuple(p) for p in q], 5), 0.0015, n=6); k.scrap(t, f"yarn{c}", 0.02); join_at([o, t], "yarn_ball", root); k.cols(root, *[(s_, (0, 0, R * 0.94), rt) for s_, rt in (((R * 1.32, R * 1.32, R * 1.32), (0, 0, 0)), ((R * 1.86, R * 0.75, R * 0.75), (0, 0, 0)), ((R * 0.75, R * 1.86, R * 0.75), (0, 0, 0)), ((R * 0.75, R * 0.75, R * 1.86), (0, 0, 0)))]); return k.prop(root, 0.05, "fabric", "ball of yarn", "compound", rolls=True)

def skein(ctx, k, root, color=None, **_):
    c = (k.seed + 1 if color is None else color) % 3; P = []; L = 0.165; n = 12; mv = lambda t, p: ((0.0125 + 0.0045 * math.sin(math.pi * t)) * math.cos(4.4 * t * math.pi / 1.4 + p), (t - 0.5) * L, (0.0125 + 0.0045 * math.sin(math.pi * t)) * math.sin(4.4 * t * math.pi / 1.4 + p) + 0.026)
    for p in (0, math.pi): path = [mv(t, p) for t in np.linspace(0, 1, 30)]; sc = [0.55 + 0.50 * math.sin(math.pi * min(1, max(0, t))) ** 0.4 for t in np.linspace(0, 1, 30)]; o = hl.sweep("ply", path, hl.circle(0.0165, n), scale=sc); P.append(_along(k, o, c, n))
    for s in (-1, 1): o = hl.tube("loop", [(0.010 * math.cos(a) * 1.4, s * (L / 2 + 0.002 + 0.006 * math.sin(a)), 0.026 + 0.004 * math.cos(2 * a)) for a in np.arange(14) / 14 * 6.283], 0.0068, n=8, closed=True); P.append(k.scrap(o, f"yarn{c}", 0.03))
    b = hl.lathe("paper", [(0.0312, -0.024), (0.0314, -0.0238), (0.0314, 0.0238), (0.0312, 0.024)], n=28, rot=(90, 0, 0), at=(0, 0, 0.026)); bake(b); k.c(b, "cream"); k.wrap(b, "candle", 0, 1, faces=lambda n, q: q[:, 0] > 1e9); k.pic(b, "candle", "z", rect=(-0.026, 0.026, -0.024, 0.024), limit=0.3); q = coords(b); q[:, 2] = 0.026 + (q[:, 2] - 0.026) * 0.90; set_coords(b, q); P.append(b); o = bake(hl.join(P, "skein")); pose(o); press(o, 0.002); center(o); join_at([o], "skein", root); return k.prop(root, 0.10, "fabric", "yarn", "hull")

def _along(k, o, c, n):
    """Strand picture along a sweep: U around, V along (kept in pieces)."""
    uv = uv_get(o); return k.scrap(uv_set(o, uv), f"yarn{c}", 0.045, keep=True)

def knitting(ctx, k, root, color=None, **_):
    c = (k.seed if color is None else color) % 3; m = k.m(["shm_knit_rust", "shm_knit_grey", "liv_knit"][c]); W, L = 0.175, 0.30; nx, ny = 15, 26; r = k.r; X, Y = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny)); f = 0.105
    s = Y * L; z = 0.0045 + 0.004 * np.maximum(0, noise(np.stack([X.ravel() * 0.09, s.ravel(), 0 * s.ravel()], 1), 14, k.seed).reshape(X.shape)); y = -s.copy(); fold = s > 0.215; e = np.clip((s - 0.215) / 0.022, 0, 1); y = np.where(fold, -0.215 - 0.007 * np.sin(e * math.pi) + np.maximum(0, s - 0.237), y); z = np.where(fold, z + 0.0085 * e, z); x = X * W / 2 * (1 - 0.06 * np.sin(Y * 9)) + 0.018 * np.sin(Y * 3.0) + np.where(fold, 0.010 * e, 0); z += 0.010 * np.abs(X) ** 4 * np.exp(-Y * 2) * 0.6
    P = [sheet("scarf", np.stack([x, y, z + GAP], 2)[:, ::-1], m, t=0.0042, angle=90, uv=np.stack([X * W / 2 * 0.75, s * 0.75], 2)[:, ::-1])]; wood = "matchwood"
    def needle(a, b): q = hl.tube("needle", [a, b], 0.0024, n=10); return [k.c(q, wood), k.c(blob("knob", 0.0052, a, 10), "darkbrown"), k.c(hl.lathe("tip", [(0.0024, 0), (0.0009, 0.010), (0, 0.0112)], n=10), wood)]
    A = Vector((-0.150, 0.012, 0.0085)); B = Vector((0.115, 0.004, 0.0085)); q = needle(A, B); d = (B - A).normalized(); q[2].matrix_basis = Matrix.Translation(B) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(); bake(q[2]); P += q
    A2 = Vector((0.170, -0.085, 0.0065)); B2 = Vector((-0.070, 0.030, 0.0135)); q = needle(A2, B2); d = (B2 - A2).normalized(); q[2].matrix_basis = Matrix.Translation(B2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(); bake(q[2]); P += q
    st = [hl.tube("stitch", [(0.0062 * math.cos(a) * 0.35 + x_, 0.0085 + 0.0038 * math.cos(a), 0.0082 + 0.0040 * math.sin(a)) for a in np.arange(7) / 7 * 6.283], 0.0013, n=4, closed=True) for x_ in np.linspace(-0.080, 0.080, 24)]; P.append(k.c(hl.join(st, "stitches"), ["rose", "sage", "cream"][c])); bl = _wind(k, 0.036, c, k.seed + 9); pose(bl, (0, 0, 0), (0.150, 0.075, None)); P.append(bl)
    yq = [(0.078, 0.009, 0.010), (0.100, 0.022, 0.003), (0.092, 0.050, 0.0021), (0.060, 0.082, 0.0021), (0.085, 0.112, 0.0021), (0.125, 0.105, 0.006), (0.135, 0.092, 0.022)]; t = hl.tube("yarn", hl.catmull(yq, 6), 0.0015, n=5); P.append(k.scrap(t, f"yarn{c}", 0.02)); o = bake(hl.join(P, "knitting")); pose(o); press(o, 0.004); center(o); join_at([o], "knitting", root); H = float(coords(o)[:, 2].max()); lo, hi = coords(o).min(0), coords(o).max(0); k.cols(root, ((W, 0.24, 0.014), ((lo[0] + hi[0]) / 2 - 0.03, (lo[1] + hi[1]) / 2 - 0.02, 0.0075)), ((0.055, 0.055, 0.060), (hi[0] - 0.038, hi[1] - 0.036, 0.034))); return k.prop(root, 0.16, "fabric", "knitting", "compound")

KINDS = {f.__name__: f for f in (ball, skein, knitting)}
def build(ctx, seed=0, kind="ball", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("yarn_" + kind), **p)
