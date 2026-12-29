"""Clothes of an eight year old, taken off and dropped. kind: camp (yellow T-shirt of Ashby Falls Day Camp, the green pine on the chest looks up, one sleeve and one corner of the hem folded over), shorts (olive, a stick looks out of the pocket), pajama (plaid top, a loose heap on the duvet: lies on kids/bedding_twin at the place `at`, turn `rot`, both in the frame of the bed).
Flat pattern (metres) -> place in space through one function, so that print, seams and cloth stay together. Hand-shaped; the pajama top uses the simulated tee of small_home. Props."""
from kid_common import *
from garment_small_home_common import cloth, shape
META = {"id": "clothes_kid", "size": [0.46, 0.50, 0.05], "room": "f2_kid"}

def lie(ridges, folds, seed, amp=0.0045, bend=0.0):
    """Returns F(x, y, e) -> (n, 3): e = 0 at an edge of the cloth .. 1 inside. ridges: (x, y, direction in degrees, half length, height, half width). folds: (x, y, direction the flap points to in degrees, radius): what lies beyond that line is laid back over the rest."""
    def F(x, y, e):
        x, y, e = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(e, float)); sh_ = x.shape; x, y, e = x.ravel().copy(), y.ravel().copy(), e.ravel(); q = np.stack([x, y, 0 * x], 1); z = amp * (noise(q, 9, seed) * 0.6 + 0.55) + 0.0016 * noise(q, 31, seed + 1); dx, dy = np.zeros_like(x), np.zeros_like(x)
        for cx, cy, a, L, h, w in ridges:
            c, s = math.cos(RAD(a)), math.sin(RAD(a)); u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c; v = v + 0.012 * np.sin(u * 23 + cx * 40); f = np.exp(-np.abs(u / L) ** 3); z = z + h * f * np.exp(-(v / w) ** 2); pull = -0.55 * h * f * np.tanh(v / w); dx += -s * pull; dy += c * pull             # a fold draws the cloth together from both sides
        x, y, z = x + dx, y + dy, np.maximum(z, 0) * (0.12 + 0.88 * e)
        for cx, cy, a, r in folds:
            c, s = math.cos(RAD(a)), math.sin(RAD(a)); d = (x - cx) * c + (y - cy) * s; o = np.maximum(d, 0); arc = np.minimum(o / r, math.pi); new = r * np.sin(arc) - np.maximum(o - math.pi * r, 0); x, y = x + (new - o) * c, y + (new - o) * s; z = np.where(d > 0, r * (1 - np.cos(arc)) + z * np.cos(arc) * np.where(arc > 1.5, 0.35, 1) + 0.0030 * (arc / math.pi), z)
        if bend: b = bend * y; x, y = x * np.cos(b) - 0 * y - bend * y * y / 2, y + x * np.sin(b)
        return np.stack([x, y, z + 0.0016], 1).reshape(*sh_, 3)
    return F

def _part(name, F, x, y, mat, t=0.0026, lift=0.0, edges=(1, 1, 1, 1), soft=2.2, side=1):
    """Grid of pattern places -> closed cloth. edges: which borders (low v, high v, low u, high u) come down to the floor."""
    J, I = x.shape; j, i = np.meshgrid(np.arange(J), np.arange(I), indexing="ij"); far = 99 * np.ones((J, I)); far = np.minimum(far, np.where(edges[0], j, 99)); far = np.minimum(far, np.where(edges[1], J - 1 - j, 99)); far = np.minimum(far, np.where(edges[2], i, 99)); far = np.minimum(far, np.where(edges[3], I - 1 - i, 99)); P = F(x, y, np.clip(far / soft, 0, 1)); P[..., 2] += lift
    return sheet(name, P, mat, t=t, uv=np.stack([x, y], 2), angle=110, side=side)

def camp(ctx, k, root, **_):
    """Size 8: chest 0.38, length 0.52, sleeve 0.13. Collar at +y."""
    HW, L, m = 0.190, 0.520, ctx.mat("kid_camp"); F = lie([(-0.085, -0.120, 62, 0.15, 0.021, 0.013), (0.070, -0.050, 108, 0.17, 0.015, 0.012), (0.020, 0.185, 12, 0.12, 0.013, 0.012), (0.120, -0.190, 25, 0.10, 0.022, 0.015), (-0.140, 0.080, 80, 0.10, 0.011, 0.010)], [(-0.150, -0.215, 232, 0.0065)], 3, bend=0.35); P = []
    v = np.linspace(0, 1, 34); u = np.linspace(-1, 1, 28); U, V = np.meshgrid(u, v); half = HW * (1 - 0.045 * np.sin(math.pi * V) ** 2 - 0.075 * np.clip((V - 0.70) / 0.3, 0, 1)); X = U * half; top = L / 2 - 0.036 * np.abs(U) ** 1.1 - 0.052 * np.sqrt(np.clip(1 - (U / 0.42) ** 2, 0, 1)) * (np.abs(U) < 0.42); Y = -L / 2 + (top + L / 2) * V; P.append(_part("body", F, X, Y, m))
    un = np.linspace(-0.46, 0.46, 11); vn = np.linspace(0, 1, 4); UN, VN = np.meshgrid(un, vn); P.append(_part("back", F, UN * 0.177, L / 2 - 0.070 + (0.058 - 0.030 * np.abs(UN) ** 1.1 - 0.010 * (1 - (UN / 0.46) ** 2)) * VN, m, lift=-0.0012, soft=1))          # inside of the back, seen through the neck
    nk = np.linspace(-0.42, 0.42, 21); ny = L / 2 - 0.036 * np.abs(nk) ** 1.1 - 0.052 * np.sqrt(np.clip(1 - (nk / 0.42) ** 2, 0, 1)); rib = F(nk * 0.1758, ny - 0.004, 0.75); rib[:, 2] += 0.0026; P.append(hl.sweep("rib", [tuple(p) for p in rib], hl.rounded_rect(0.0135, 0.0028, 0.0012, 1), mat=m, up=(0, 0, 1)))
    for s in (-1, 1):                                                                         # the sleeve on the right is laid over the shoulder
        a0, a1 = np.array([s * 0.170, L / 2 - 0.040]), np.array([s * 0.182, L / 2 - 0.185]); d = np.array([s * math.cos(RAD(38)), -math.sin(RAD(38))]); n = np.array([d[1] * s, -d[0] * s]); c = (a0 + a1) / 2 + d * 0.125; b0, b1 = c - n * 0.066 * 1.0, c + n * 0.066; b0, b1 = (b0, b1) if b0[1] > b1[1] else (b1, b0); p, q = np.meshgrid(np.linspace(-0.10, 1, 12), np.linspace(0, 1, 9)); g = ((a1 * (1 - p[..., None]) + b1 * p[..., None]) * (1 - q[..., None]) + (a0 * (1 - p[..., None]) + b0 * p[..., None]) * q[..., None]); Fs = F if s < 0 else (lambda x, y, e: _over(F, x, y, e))
        P.append(_part("sleeve", Fs, g[..., 0] if s > 0 else g[..., 0], g[..., 1], m, lift=-0.0004, edges=(1, 1, 0, 1), soft=1.6, side=1 if s > 0 else -1))
    body = bake(hl.join([bake(p) for p in P], "shirt")); wp, hp = 0.135, 0.163; x, y = np.meshgrid(np.linspace(-wp / 2, wp / 2, 15), np.linspace(0.008 - hp / 2, 0.008 + hp / 2, 18)); g = F(x, y, 1.0); g[..., 2] += 0.0026 + 0.0008; dec = k.pic(sheet("print", g, angle=110), "pine", "z", faces=lambda n, c: np.ones(len(n), bool)); uv = np.stack([(x / wp + 0.5), (y - 0.008) / hp + 0.5], 2); u0, v0, u1, v1 = RECT["pine"]; lv = loops(dec)[0]; Q = uv.reshape(-1, 2)[lv]; uv_set(dec, np.stack([u0 + Q[:, 0] * (u1 - u0), v0 + Q[:, 1] * (v1 - v0)], 1)); z = GAP - coords(body)[:, 2].min()
    for o in (body, dec): o.data.transform(Matrix.Translation((0, 0, z))); o.data.update()
    join_at([body], "shirt", root); join_at([dec], "shirt_print", root); hl.update(); k.cols(root, ((0.33, 0.42, 0.012), (0, -0.01, 0.0065)), ((0.44, 0.13, 0.008), (0, 0.13, 0.0045))); return k.prop(root, 0.11, "fabric", "camp T-shirt", "compound", friction=0.9)

def _over(F, x, y, e):
    """The right sleeve lies folded back on the shirt: mirrored at the line of its seam (x = 0.176), 6 mm over the shirt."""
    r = 0.0050; d = np.asarray(x, float) - 0.182; o = np.maximum(d, 0); arc = np.minimum(o / r, math.pi); x2 = np.where(d > 0, 0.182 + r * np.sin(arc) - np.maximum(o - math.pi * r, 0), x); P = F(x2, y, np.where(d > 0, 1.0, e)); P[..., 2] += np.where(d > 0, r * (1 - np.cos(arc)) + 0.0020 * arc / math.pi, 0); return P

def shorts(ctx, k, root, **_):
    """Waist 0.27 flat, length 0.35, legs 0.17 wide at the hem. The stick is 0.26 long, two thirds of it look out of the pocket on the right."""
    L, m = 0.350, ctx.mat("shm_twill_olive"); F = lie([(-0.060, -0.020, 70, 0.10, 0.019, 0.013), (0.085, -0.060, 115, 0.10, 0.016, 0.012), (0.010, 0.090, 5, 0.11, 0.015, 0.013), (-0.110, -0.110, 30, 0.07, 0.020, 0.014)], [(-0.120, -0.150, 250, 0.0060)], 11, 0.005, bend=-0.5); P = []; v = np.linspace(0, 1, 24); p = np.linspace(0, 1, 13); Pp, V = np.meshgrid(p, v); y = -L / 2 + L * V
    out = 0.135 + 0.055 * (1 - V) ** 0.8 + 0.012 * np.sin(math.pi * V); inn = np.where(V > 0.42, -0.004, 0.020 * (1 - V / 0.42) - 0.004)                                # crotch at 42 percent of the height
    for s in (-1, 1): X = s * (inn + (out - inn) * Pp); X, Y = (X, y) if s > 0 else (X[:, ::-1], y); P.append(_part("leg", F, X, Y, m, 0.0040, edges=(1, 0, 0, 1) if s > 0 else (1, 0, 1, 0), lift=0.0006 * (s > 0)))
    w = np.linspace(-0.136, 0.136, 40); wv = 0.0016 * np.sin(w * 460); band = F(w, L / 2 - 0.004 + 0 * w, 0.8); band[:, 2] += 0.0030 + wv; P.append(hl.sweep("waist", [tuple(q) for q in band], hl.rounded_rect(0.030, 0.0070, 0.0030, 2), mat=m, up=(0, 0, 1)))
    c0 = F(np.array([0.010]), np.array([L / 2 - 0.012]), 0.8)[0]; zt = c0[2] + 0.0085; cord = "kcream"; Q = [k.c(hl.tube("cord", hl.catmull([(c0[0] + a, c0[1] + b, z) for a, b, z in ((s * 0.006, 0, zt), (s * 0.020, -0.030, zt + 0.002), (s * 0.012, -0.062, zt + 0.001), (s * 0.034, -0.088, zt - 0.002))], 4), 0.0017, n=6), cord) for s in (-1, 1)]
    pk = F(np.array([0.120, 0.150]), np.array([L / 2 - 0.060, L / 2 - 0.130]), 1.0); seam = F(np.linspace(0.088, 0.142, 9), np.linspace(L / 2 - 0.022, L / 2 - 0.105, 9), 0.9); seam[:, 2] += 0.0042; P.append(hl.sweep("pocket", [tuple(q) for q in seam], hl.rounded_rect(0.0110, 0.0030, 0.0012, 1), mat=m, up=(0, 0, 1)))
    a, b = np.array([0.098, L / 2 - 0.098, 0.0130]), np.array([0.236, L / 2 + 0.098, 0.0062]); n = 12; ts = np.linspace(0, 1, n); path = a[None] * (1 - ts[:, None]) + b[None] * ts[:, None]; path[:, 0] += 0.004 * np.sin(ts * 9); path[:, 2] += 0.0010 * np.sin(ts * 14); Q.append(k.scrap(hl.sweep("stick", [tuple(q) for q in path], hl.circle(0.0046, 8), scale=[1.12 - 0.34 * i / (n - 1) + 0.07 * math.sin(i * 2.4) for i in range(n)]), "bark", 0.060))
    o = bake(hl.join([bake(q) for q in P], "shorts")); e = bake(hl.join([bake(q) for q in Q], "shorts_bits")); z = GAP - min(coords(o)[:, 2].min(), coords(e)[:, 2].min())
    for q in (o, e): q.data.transform(Matrix.Translation((0, 0, z))); q.data.update()
    join_at([o], "shorts", root); join_at([e], "shorts_bits", root); hl.update(); k.cols(root, ((0.29, 0.31, 0.014), (0, 0, 0.0075)), ((0.012, 0.24, 0.010), (0.167, L / 2, 0.0095), (0, 0, -35))); return k.prop(root, 0.13, "fabric", "shorts", "compound", friction=0.9)

def pajama(ctx, k, root, at=(0.16, -0.60), rot=20.0, **_):
    """Origin on the frame of the bed at `at`, z = 0 is the top of the mattress there (bed_twin.TOP): place it at (at, TOP) with the turn rot of the bed plus `rot`."""
    import bedding_twin as BT
    o = cloth(shape("tee_1"), "pajama", ctx.mat("shm_plaid"), 2200, 0.0016, squash=0.60); pose(o, (0, 0, 0), scale=0.76); center(o); c = coords(o); q, s = math.cos(RAD(rot)), math.sin(RAD(rot)); X, Y = at[0] + c[:, 0] * q - c[:, 1] * s, at[1] + c[:, 0] * s + c[:, 1] * q
    g = {}; key = lambda x, y: (round(x / 0.02), round(y / 0.02)); base = np.array([g.setdefault(key(x, y), BT.duvet_z(x, y)) for x, y in zip(X, Y)]) - BT.TOP; r_ = 0.115; hi = BT.step_z(at[1] - r_, at[1] + r_) + GAP - BT.TOP; c[:, 2] += np.maximum(base, hi - 0.045) + 0.0010; set_coords(o, c); join_at([o], "pajama_top", root)
    k.cols(root, ((0.27, 0.22, 0.035), (0, 0, hi + 0.0175))); ctx.hs(root, {"prop": True, "mass": 0.12, "mat": "fabric", "collider": "compound", "friction": 1.0, "name": "pajama top"}); return root

build = assembler({"camp": camp, "shorts": shorts, "pajama": pajama}, "clothes_")
