"""City sidewalk: squares of 1.5 m with tooled round edges, a trowelled band and a broomed field, fibre joint every fourth, one square lifted by a root, one replaced last year. Aprons of the driveways between sidewalk and curb.
build(ctx, s0, s1, side=1|-1, aprons=[[c0, c1, w0, w1], ...] (at the curb, at the sidewalk), lifted=[index], new=[index], cracks=[[x0, y0, x1, y1], ...] hairlines from edge to edge, wet=[x, y, degrees] names, hands and paws in the concrete (site_wet.mjs), damp=[[x, y, length, width], ...], far, seed). World metres: place at (0, 0, 0)."""
import math
import numpy as np
import site_common as S
META = {"id": "site_walk", "size": [16, 1.5, 0.1], "room": "ext_street"}
SQ = 1.5; GAP = 0.007

def flared(c0, c1, w0, w1):
    """Apron that is as wide as the driveway at the sidewalk and runs out to c0, c1 at the curb."""
    def f(x, y): k = (np.abs(np.asarray(y, float) - S.MID) - S.D_CURB) / (S.D_WALK0 - S.D_CURB); return S.bend(S.lerp(c0, c1, (np.asarray(x, float) - w0) / (w1 - w0)) * (1 - k) + np.asarray(x, float) * k, y)
    return f

def build(ctx, s0=-8.0, s1=8.0, side=1, aprons=(), lifted=(), new=(), far=False, seed=0, grass=True, cracks=(), wet=None, damp=()):
    root = ctx.root("site_walk"); M = S.Mesh(); G = S.rng("walk", s0, side, seed); Y = lambda d: S.MID + side * np.asarray(d); zf = lambda x, y: S.walk_z(np.abs(np.asarray(y) - S.MID)); za = lambda x, y: -0.862 + 0.097 * (np.abs(np.asarray(y) - S.MID) - S.D_CURB) / (S.D_WALK0 - S.D_CURB)
    y0, y1 = sorted((float(Y(S.D_WALK0)), float(Y(S.D_WALK1)))); a0, a1 = sorted((float(Y(S.D_CURB)), float(Y(S.D_WALK0))))
    if far:
        X = S.lines(s0, s1, 4.0 if s0 < S.S0 or s1 > S.S1 else 12.0); d = np.array([S.D_WALK0 - 0.004, S.D_WALK0, S.D_WALK1, S.D_WALK1 + 0.004]); M.sheet(X, np.sort(Y(d)), lambda x, y: np.where((np.abs(y - S.MID) < S.D_WALK0) | (np.abs(y - S.MID) > S.D_WALK1), -0.86, zf(x, y)), "site_conc_far", uv=lambda x, y: (x, y), place=S.bend)
        for c0, c1, w0, w1 in aprons: M.sheet([w0, w1], [a0, a1], za, "site_conc_far", place=flared(c0, c1, w0, w1))
        J = S.Mesh()
        for v in np.arange(math.ceil(s0 / SQ) * SQ, s1, SQ):
            x, y = S.bend(np.array([[v - 0.006, v - 0.006], [v + 0.006, v + 0.006]]), np.array([[y0, y1], [y0, y1]])); J.loft(np.stack([x, y, zf(0, np.array([[y0, y1], [y0, y1]])) + 0.004], 2), "site_joint", flip=True) if abs(v - 8.0) < 48 else None
        S.obj(ctx, M, "walk_far", root, planar=True); S.obj(ctx, J, "walk_far_joints", root, shadow=False); return root
    st = np.arange(round(s0 / SQ) * SQ, s1 - 0.1, SQ); P = []; T = []; ctx.hs(root, {"write": True})          # chalk draws on it
    for k, a in enumerate(st):
        b = a + SQ; i = int(round(a / SQ)); t = [G.normal(0, 0.0012), G.normal(0, 0.0012), G.normal(0, 0.0010)]
        if i in lifted: t = [0.007, 0.0095, 0.0]                              # a root of the street maple below its edge
        if i - 1 in lifted: t = [0.004, -0.0070, 0.0]
        T.append(t); w = GAP if i % 4 else 0.013; mt = "site_conc_new" if i in new else ("site_conc", "site_conc_d", "site_conc_b", "site_conc", "site_conc_c", "site_conc_b", "site_conc_d")[(i * 5) % 7]
        M.slab(a + w / 2, b - (GAP if (i + 1) % 4 else 0.013) / 2, y0, y1, zf, mt, "site_conc_edge", "site_conc_side", seed=(i, side), tilt=t, place=S.bend, worn=(y0 + y1) / 2 + 0.06 * math.sin(i * 1.3))
        M.sheet([a - 0.012, a + 0.012], [y0 + 0.004, y1 - 0.004], lambda x, y: zf(x, y) - (0.0046 if i % 4 else 0.0055), "site_joint" if i % 4 else "site_felt", place=S.bend)
        if grass and i % 4 and G.random() < 0.42:                             # weeds and grass in the joint, never everywhere
            n = int(G.integers(5, 34)); yy = np.clip(G.normal(G.choice([y0 + 0.12, y1 - 0.12, (y0 + y1) / 2]), 0.13, n), y0, y1); P.append(np.stack([np.full(n, a) + G.normal(0, 0.0025, n), yy, zf(0, yy) - 0.010], 1))
    for c0, c1, w0, w1 in aprons:                                             # apron: two squares, flared to the curb
        zc = (w0 + w1) / 2; o = w1 - w0
        for q, (u0, u1) in enumerate(((0, 0.5), (0.5, 1))):
            M.slab(w0 + o * u0 + 0.004 * (q > 0), w0 + o * u1 - 0.004 * (q < 1), a0 + 0.006, a1 - 0.006, za, "site_conc", "site_conc_edge", "site_conc_side", ny=2, nx=2, across=False, seed=("apron", w0, q), place=flared(c0, c1, w0, w1), skirt=0.08)
        M.sheet([zc - 0.012, zc + 0.012], [a0, a1], lambda x, y: za(x, y) - 0.010, "site_joint", place=S.bend); M.sheet(S.lines(w0, w1, 2.8), sorted((float(Y(S.D_WALK0 - 0.012)), float(Y(S.D_WALK0 + 0.012)))), lambda x, y: np.full(np.shape(x), -0.772), "site_felt", place=S.bend); M.sheet(S.lines(c0, c1, 2.8), sorted((float(Y(S.D_CURB - 0.012)), float(Y(S.D_CURB + 0.012)))), lambda x, y: np.full(np.shape(x), -0.874), "site_felt", place=S.bend)
        S.col(ctx, root, (max(o, c1 - c0) - 0.2, 2.03, 0.10), (zc, (a0 + a1) / 2, (-0.862 - 0.765) / 2 - 0.05), (side * math.degrees(math.atan2(0.097, 2.0)), 0, 0), mat="stone", name="concrete_apron")
    S.obj(ctx, M, "sidewalk", root, planar=True)
    if P: B = S.Mesh(); B.blades(np.concatenate(P), G, h=0.038, w=0.0030, lean=(0.2, 0.9)); S.obj(ctx, B, "joint_grass", root, shadow=False)
    def own(x, y):                          # top of the squares as they really lie
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); k = np.clip(np.floor((x - st[0]) / SQ).astype(int), 0, len(st) - 1); t = np.array(T)[k]; return zf(x, y) + t[..., 0] + t[..., 1] * (x - st[k] - SQ / 2) + t[..., 2] * (y - (y0 + y1) / 2)
    D = S.Mesh(); bad = [float(a) + d for a in st for q in lifted if int(round(a / SQ)) in (q, q + 1) for d in (0.0, SQ)]          # edges that stand up: no stain runs over them
    for k in range(int((s1 - s0) / 3.2)):
        s = s0 + G.uniform(0.5, s1 - s0 - 0.5); c = int(G.choice([2, 3, 5, 6, 2]))
        if any(abs(s - b) < 0.6 for b in bad): continue
        D.stain(c, (s, G.uniform(y0 + 0.55, y1 - 0.55)), {2: (0.8, 0.8), 6: (0.8, 0.8), 3: (1.0, 0.75), 5: (0.7, 0.7)}[c], own, rot=G.uniform(0, 360) if c != 3 else 180 * G.integers(2), lift=0.0016, nx=4, ny=4)
    for q, (xa, ya, xb, yb) in enumerate(cracks):          # 1.5 to 3 mm wide, dirt in it; it wanders and forks once
        g = S.rng("walk crack", xa, ya); a, b = np.array([xa, ya]), np.array([xb, yb]); n = max(10, int(np.linalg.norm(b - a) / 0.045)); t = np.linspace(0, 1, n); d = (b - a) / np.linalg.norm(b - a); side_ = np.array([-d[1], d[0]]); w = np.cumsum(g.normal(0, 0.011, n)); w = w - w[-1] * t - w[0] * (1 - t); P = a + (b - a) * t[:, None] + side_ * w[:, None]; k = n * 2 // 5; e = P[k] + (P[-1] - P[k]) * 0.34 + side_ * g.choice([-1, 1]) * 0.13; F_ = np.linspace(P[k], e, 7) + g.normal(0, 0.006, (7, 2)); F_[0] = P[k]
        for R, thick in ((P, 0.0011), (F_, 0.0006)): T_ = S.unit(np.gradient(R, axis=0)); m = np.stack([-T_[:, 1], T_[:, 0]], 1) * (thick * np.clip(1 + g.normal(0, 0.35, len(R)), 0.4, 1.7) * (1 if R is P else np.linspace(1, 0.2, len(R))))[:, None]; A = np.stack([R - m, R + m], 1); M_ = np.concatenate([A, (own(A[..., 0], A[..., 1]) + 0.0009)[..., None]], 2); D.loft(M_, "site_crack", flip=True)
    for x, y, l, w in damp:          # fan of a sprinkler (damp.png), over the squares as they really lie
        u, v = np.meshgrid(np.linspace(0, 1, 27), np.linspace(0, 1, 5), indexing="ij"); X, Y_ = x + (u - 0.5) * l, y + (v - 0.5) * w; D.patch(np.stack([X, Y_, own(X, Y_) + 0.0026], 2), 0, "site_damp", grid=(1, 1))
    if wet:
        u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 3), indexing="ij"); c, s = math.cos(math.radians(wet[2])), math.sin(math.radians(wet[2])); lx, ly = (u - 0.5) * 0.90, (v - 0.5) * 0.45; X, Y_ = wet[0] + lx * c - ly * s, wet[1] + lx * s + ly * c; D.patch(np.stack([X, Y_, own(X, Y_) + 0.0012], 2), 0, "site_wet", grid=(1, 1))
    S.obj(ctx, D, "sidewalk_stains", root, shadow=False)
    up = [k for k, a in enumerate(st) if int(round(a / SQ)) in lifted or int(round(a / SQ)) - 1 in lifted]; run = []          # one long box, the squares that the root has tilted for themselves: you feel the edge
    for k in range(len(st) + 1):
        if k < len(st) and k not in up: run.append(k); continue
        if run: S.col_slab(ctx, root, float(st[run[0]]), float(st[run[-1]] + SQ), y0, y1, zf, 0.12, "stone", "concrete_walk"); run = []
        if k < len(st): S.col_slab(ctx, root, float(st[k]), float(st[k] + SQ), y0, y1, lambda x, y, t=T[k], c=float(st[k]) + SQ / 2: zf(x, y) + t[0] + t[1] * (np.asarray(x) - c), 0.12, "stone", "concrete_walk")
    return root
