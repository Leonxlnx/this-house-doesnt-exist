"""Concrete curb and gutter in one pour: 45 cm pan, battered face, rounded top, tooled joints every 3 m, lowered to a 25 mm lip at driveways. inlet: gap of the storm drain, with its curb hood.
build(ctx, s0, s1, side=1 (north) | -1 (south), cuts=[[s0, s1], ...], inlet=station or None, far, seed). World metres: place at (0, 0, 0)."""
import math
import numpy as np
import site_common as S
META = {"id": "site_curb", "size": [16, 0.6, 0.15], "room": "ext_street"}
FULL = np.array([(3.9, -0.879), (4.12, -0.888), (4.32, -0.896), (4.345, -0.888), (4.356, -0.870), (4.364, -0.828), (4.372, -0.785), (4.378, -0.768), (4.392, -0.757), (4.41, -0.754), (4.45, -0.753), (4.487, -0.752), (4.497, -0.755), (4.5, -0.765), (4.5, -0.830)])
LOW = np.array([(3.9, -0.879), (4.12, -0.888), (4.32, -0.896), (4.341, -0.893), (4.349, -0.887), (4.355, -0.881), (4.361, -0.8765), (4.370, -0.8735), (4.385, -0.872), (4.405, -0.8705), (4.45, -0.867), (4.487, -0.8635), (4.497, -0.863), (4.5, -0.864), (4.5, -0.930)])
PAN = 3                # points of the pan (gutter material)

def section(s, cuts, drop=0.0, inset=0.0):
    k = S.curb_k(s, cuts)[:, None, None]; P = FULL[None] + (LOW - FULL)[None] * k; n = np.array([(0, 1), (0, 1), (-0.1, 1), (-0.7, 0.7), (-1, 0.2), (-1, 0.1), (-1, 0.1), (-0.8, 0.5), (-0.5, 0.8), (-0.1, 1), (0, 1), (0.3, 0.9), (0.8, 0.5), (1, 0), (1, 0)], float); n /= np.linalg.norm(n, axis=1)[:, None]; return P - n[None] * np.reshape(drop, (-1, 1, 1))

def build(ctx, s0=-8.0, s1=8.0, side=1, cuts=(), inlet=None, far=False, seed=0):
    root = ctx.root("site_curb"); M = S.Mesh(); G = S.rng("curb", s0, side, seed); L = 3.0; a = math.floor(s0 / L + 0.5) * L if not far else s0
    def run(p, q, joints=True):
        if q - p < 0.05: return
        W = [p, p + 0.004, p + 0.010] if joints else [p]; E = [q - 0.010, q - 0.004, q] if joints else [q]; mid = S.lines(W[-1], E[0], 24.0 if not cuts and p > S.S0 and q < S.S1 else 0.5, *[v + d for c in cuts for v, d in ((c[0], -0.9), (c[0], -0.6), (c[0], -0.3), (c[0], 0), (c[1], 0), (c[1], 0.3), (c[1], 0.6), (c[1], 0.9))]) if not far else S.lines(p, q, 4.0 if p < S.S0 or q > S.S1 else 12.0, *[v + d for c in cuts for v, d in ((c[0], -0.9), (c[0], -0.6), (c[0], -0.3), (c[0], 0), (c[1], 0), (c[1], 0.3), (c[1], 0.6), (c[1], 0.9))])
        s = np.concatenate([W[:-1], mid, E[1:]]) if joints else mid; drop = np.interp(s, [p, p + 0.004, p + 0.010, q - 0.010, q - 0.004, q], [0.006, 0.0015, 0, 0, 0.0015, 0.006]) if joints else np.zeros(len(s)); P = section(s, cuts, drop); P[:, -1, 1] -= 0.03 * (not far); y = S.MID + side * P[..., 0]; x, yy = S.bend(np.repeat(s[:, None], P.shape[1], 1), y); Q = np.stack([x, yy, P[..., 1]], 2)
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(FULL, axis=0), axis=1))]); o = G.uniform(0, 3, 2); uv = np.stack(np.broadcast_arrays(l[None] + o[0], s[:, None] + o[1]), 2); f = side > 0
        V, m = Q.reshape(-1, 3), Q.shape[1]; i, j = (t.ravel() for t in np.meshgrid(np.arange(len(s) - 1), np.arange(m - 1), indexing="ij")); F = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], 1); F = F[:, ::-1] if f else F; N = S.corner_normals(V, [F], 40).reshape(-1, 4, 3); U = uv.reshape(-1, 2)[F]
        for sel, mt in (((j < PAN - 1), "site_conc_far" if far else "site_conc_gutter"), ((j >= PAN - 1), "site_conc_far" if far else "site_conc_curb")): M.add(V, F[sel], U[sel], mt, N=N[sel])
        if joints: M.sheet([p - 0.02, p + 0.02], np.sort(S.MID + side * np.array([3.905, 4.33])), lambda x, y: np.full(np.shape(x), -0.904) + 0.0 * x, "site_joint", place=S.bend); JW.append(p)
    JW = []
    if far:
        run(s0, s1, False)
        S.obj(ctx, M, "curb_far", root); return root
    st = [s0] + [v for v in np.arange(a, s1 + 0.01, L) if s0 + 0.3 < v < s1 - 0.3] + [s1]; g = None if inlet is None else (inlet - 0.62, inlet + 0.62)
    if g: st = sorted([v for v in st if not g[0] - 0.4 < v < g[1] + 0.4] + list(g))
    for p, q in zip(st[:-1], st[1:]):
        if g and abs(p - g[0]) < 1e-6: continue
        run(p + 0.002, q - 0.002)
    for p in JW:                        # the joint seen in the curb face: a dark tongue behind the slit
        P = section(np.array([p, p]), cuts, 0.010); y = S.MID + side * P[0, 2:, 0]; Z = P[0, 2:, 1]; w = np.array([p - 0.012, p + 0.010])[:, None]; x, yy = S.bend(np.broadcast_to(w, (2, len(y))), np.broadcast_to(y, (2, len(y)))); M.loft(np.stack([x, yy, np.broadcast_to(Z, x.shape)], 2), "site_joint", flip=side > 0)
    S.obj(ctx, M, "curb", root)
    D = S.Mesh(); zf = lambda x, y: np.interp(np.abs(y - S.MID), FULL[:3, 0], FULL[:3, 1])
    for k, s in enumerate(np.arange(s0 + 0.9, s1 - 0.9, 1.72)):      # sand and leaf dust that the last rain left in the gutter
        if g and g[0] - 0.87 < s < g[1] + 0.87: continue
        if G.random() < 0.88: _dust(D, s, side, zf, k)
    S.obj(ctx, D, "gutter_dust", root, shadow=False)
    for p, q in _parts(s0, s1, cuts):     # colliders: pan, and the curb as a box you step over
        full = S.curb_k((p + q) / 2, cuts) < 0.5; t = -0.752 if full else -0.866; S.col(ctx, root, (q - p, 0.45, 0.10), ((p + q) / 2, S.MID + side * 4.125, -0.938), mat="stone", name="concrete_gutter"); S.col(ctx, root, (q - p, 0.135, 0.25), ((p + q) / 2, S.MID + side * 4.432, t - 0.125), mat="stone", name="concrete_curb")
    return root

def _dust(D, s, side, zf, k):
    u0, u1 = 0.01 / 2, 0.99 / 2; X = np.array([s - 0.86, s, s + 0.86]); d = np.array([4.02, 4.17, 4.325]); xx, dd = np.meshgrid(X, d, indexing="ij"); y = S.MID + side * dd; V = np.stack([xx, y, zf(xx, y) + 0.0022], 2).reshape(-1, 3); v = np.array([0, 0.5, 1.0]) if k % 2 else np.array([1.0, 0.5, 0]); uu = u0 + (u1 - u0) * (dd - 4.02) / 0.305; vv = np.broadcast_to((1.012 + 0.976 * v)[:, None] / 2, uu.shape); UV = np.stack([uu, vv], 2).reshape(-1, 2); F = np.array([(i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1) for i in range(2) for j in range(2)]); F = F if side > 0 else F[:, ::-1]; D.add(V, F, UV[F], "site_stain_b", sharp=80)

def _parts(s0, s1, cuts):
    c = sorted({s0, s1, *[v for a, b in cuts for v in (a - 0.45, b + 0.45) if s0 < v < s1]}); return list(zip(c[:-1], c[1:]))
