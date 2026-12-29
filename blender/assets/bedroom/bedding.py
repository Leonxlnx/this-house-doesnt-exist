"""Duvet in a plain washed linen cover, its upper end folded back over the bed, and a waffle throw across the foot end. Simulated in node: _sim/duvet.mjs, then pillows.mjs (they dent the duvet), then
throw.mjs; the results lie in _data/bed_<size> and _data/throw_king. Same origin as bed_king (place both at the same spot). size "king" | "queen"; throw=False leaves the throw out (king only)."""
import math, random
import numpy as np
import hl
from bed_common import bag_index, grid_faces, grid_normals, np_mesh, simdata, thin
from bed_spec import FOLD_Y, MAT, TOP, spec
META = {"id": "bedding", "size": [2.60, 1.85, 0.8], "room": "f2_primary"}

def _sheet(name, G, uv, mat, flip=False, keep=None):
    m, n = G.shape[0] - 1, G.shape[1] - 1; F = np.array(grid_faces(m, n, 0, flip, keep)); used = np.unique(F); ren = np.zeros((m + 1) * (n + 1), int); ren[used] = np.arange(len(used)); return np_mesh(name, G.reshape(-1, 3)[used], ren[F], uv.reshape(-1, 2)[F.ravel()], mat)
def _all(h): return ~(h[:-1, :-1] & h[1:, :-1] & h[:-1, 1:] & h[1:, 1:])

def duvet(size, mat, lining, keep):
    d = simdata("bed_" + size); A, B, M = d["duvet_top"], d["duvet_bot"], d["meta"]; m, n = A.shape[0] - 1, A.shape[1] - 1; W, L, s1 = M["width"], M["len"], M["s1"]; u, s = np.meshgrid(d["us"], d["ss"]); uv = np.stack([u, s], 2); s1 = s1 + M.get("slope", 0) * (u / W - 0.5)
    w = spec(size)["mattress"] / 2; low = (np.abs(B[..., 0]) < w - 0.05) & (B[..., 1] > MAT[0] + 0.07) & (s < s1 - 0.10); end = L - 2 * (L - s1)                 # lies on the mattress
    cov = (s > end + 0.10) & (s < s1 - 0.07) & (np.abs(u - W / 2) < W / 2 - 0.12); inn = (s > s1 + 0.07) & (s < L - 0.09) & (np.abs(u - W / 2) < W / 2 - 0.12)                     # covered by the folded part, and its own underside
    front, back = bag_index(m, n); V = np.concatenate([A.reshape(-1, 3), B[1:-1, 1:-1].reshape(-1, 3)]); F, UV, MI = [], [], []                       # one closed bag: both layers share the rim, so no slit opens there when triangles are saved
    for q, (I, K) in enumerate(((front, _all(cov | inn)), (back, _all(low)))):
        G = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2)[K]; T = np.stack([uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1]], 2)[K]; G, T = (G[:, ::-1], T[:, ::-1] * [-1, 1] + 0.41) if q else (G, T); F.append(G); UV.append(T.reshape(-1, 2)); MI += [q] * len(G)
    F = np.concatenate(F); used = np.unique(F); ren = np.zeros(len(V), int); ren[used] = np.arange(len(used)); P = [thin(np_mesh("duvet_bag", V[used], ren[F], np.concatenate(UV), [mat, lining], mat_index=MI), keep)]
    k = int(np.argmin(np.abs(d["ss"] - 0.010))); a = int(np.argmin(np.abs(d["ss"] - M["s1"]))); r = 0.0008                                            # the seam: thread in the groove 1 cm inside the rim, on the side one sees
    for G, j0, j1, s_ in ((A, k, a - 6, 1), (B, a + 6, m - k, -1)):
        N = grid_normals(G); q = G + N * s_ * 0.0005; row = q[k, k:n - k + 1:2] if s_ > 0 else q[m - k, k:n - k + 1:2]; sides = [q[j0:j1:2, k], q[j0:j1:2, n - k]]; pts = np.concatenate([sides[0][::-1], row, sides[1]]) if s_ > 0 else np.concatenate([sides[0], row, sides[1][::-1]])
        P.append(hl.tube("duvet_stitch", [tuple(p) for p in pts], r, mat=mat if s_ > 0 else lining, n=4))
    return hl.join(P, "duvet")

def throw_mesh(ctx, size, mat, yarn, keep):
    d = simdata("throw_" + size); G, M = d["throw"], d["meta"]; m, n = G.shape[0] - 1, G.shape[1] - 1; u, l = np.meshgrid(np.linspace(0, M["B"], n + 1), np.linspace(0, M["L"], m + 1)); uv = np.stack([u, l], 2); N = grid_normals(G); half = M["B"] / 2; t = M["t"]; flip = d["flip"] > 0.5; rolled = flip.any(1)[:, None] & (u > M["B"] - 0.30)
    up = N[(u > half + 0.1) & (u < M["B"] - 0.32) & (np.abs(l - M["L"] / 2) < 0.5)][:, 2].mean(); N = N * (1 if up > 0 else -1); top, bot = G + N * t, G - N * t; hid = (u < half - 0.07) & (u > 0.07) & (l > 0.09) & (l < M["L"] - 0.09)            # N points up on the upper layer
    hidu = (u > half + 0.07) & (u < M["B"] - 0.07) & (l > 0.09) & (l < M["L"] - 0.09) & ~rolled; f = up > 0
    P = [_sheet("throw_a", top, uv, mat, not f, _all(hid)), _sheet("throw_b", bot, uv + 0.3, mat, f, _all(hidu | hid))]; P = [thin(p, keep) for p in P]; ring = np.concatenate([G[0, :-1], G[:-1, -1], G[-1, :0:-1], G[:0:-1, 0]]); P.append(hl.tube("throw_hem", [tuple(p) for p in ring[::2]], 0.0042, mat=mat, n=6, closed=True))
    r = random.Random(7); cell = M["B"] / n                    # fringe: twisted ends of the warp, knotted at the hem
    for j, k in ((0, 4), (m, m - 4)):
        i = 0.35
        while i < n:
            a, b = int(i), min(int(i) + 1, n); f_ = i - a; p = G[j, a] * (1 - f_) + G[j, b] * f_; q = G[k, a] * (1 - f_) + G[k, b] * f_; d_ = p - q; d_ /= np.linalg.norm(d_); nn = N[j, a] * (1 if abs(N[j, a][2]) < 0.5 else np.sign(N[j, a][2])); o = np.array([math.copysign(1, p[0]), 0, 0]); L = 0.054 + r.uniform(-0.007, 0.007); s = np.array([0, r.uniform(-0.3, 0.3), 0]); pts = [p]
            for h in (0.10, 0.4, 0.72, 1.0): e = d_ * (1 - h * 0.6) + np.array([0, 0, -0.9]) * h + s * h + o * 0.10 * h; e /= np.linalg.norm(e); pts.append(pts[-1] + e * L * 0.27 + np.array([r.uniform(-1, 1), r.uniform(-1, 1), 0]) * 0.0016)
            P.append(hl.tube("fringe", [tuple(c) for c in pts], 0.0021, mat=yarn, n=4)); i += r.uniform(0.85, 1.05) * 0.0135 / cell
    return hl.join(P, "throw")

def heights(size):
    """Strips (y0, y1, z): how high the duvet lies on the mattress (the side one sees)."""
    d = simdata("bed_" + size); M = d["meta"]; s = d["ss"][:, None] - (M["s1"] + M["slope"] * (d["us"][None] / M["width"] - 0.5)); w = spec(size)["mattress"] / 2 - 0.12; A = np.concatenate([d["duvet_top"][s < -0.03], d["duvet_bot"][s > 0.03]]); A = A[np.abs(A[:, 0]) < w]
    P = np.concatenate([v.reshape(-1, 3) for k, v in d.items() if k.endswith(("_f", "_b")) and not k.startswith("duvet")]); out = []; Y = [MAT[0], -0.55, -0.25, 0.06, *np.arange(0.12, 0.61, 0.06)]
    for a, b in zip(Y[:-1], Y[1:]):
        q = A[(A[:, 1] >= a) & (A[:, 1] < b)]; p = P[(P[:, 1] >= a - 0.01) & (P[:, 1] < b + 0.01)]
        if len(q) < 40: break
        z = min(float(np.percentile(q[:, 2], 60)) - 0.004, float(p[:, 2].min()) - 0.001 if len(p) else 9)
        if z > TOP + 0.008: out.append((float(a), float(b), z))
    return out

def build(ctx, size="king", mat="bed_linen_white", lining="bed_linen_oat", throw=True, throw_mat="bed_waffle", yarn="bed_yarn", keep=0.32):
    root = ctx.root("bedding"); o = duvet(size, ctx.mat(mat), ctx.mat(lining), keep); o.parent = root; ctx.hs(root, {"soft": "bed", "name": "bed"}); ctx.hs(o, {"soft": "bed", "behavior": "seat", "name": "bed"})
    if throw and size == "king": throw_mesh(ctx, size, ctx.mat(throw_mat), ctx.mat(yarn), keep * 1.1).parent = root
    w = spec(size)["mattress"]                              # collider from the cloth: one plate up to the folded end, then strips that leave room for the pillows standing in it
    for y0, y1, z in heights(size): ctx.col(root, (w, y1 - y0, z - TOP), (0, (y0 + y1) / 2, (z + TOP) / 2))
    return root
