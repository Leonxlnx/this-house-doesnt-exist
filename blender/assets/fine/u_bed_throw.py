"""Wool blanket, folded in thirds, laid straight across the foot of a made bed (bedroom/bedding with throw=False): three soft layers, both ends hang down equally.
Same origin as the bed (place it at the same spot with the same turn). It follows the duvet of the simulation (_data/bed_<size>), so it neither floats nor cuts in. mat: cloth of the blanket, y0/y1: from where to where along the bed, hang: how far down the sides."""
import math, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/bedroom" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/bedroom")
from bed_common import join_at, noise, np_mesh, simdata
META = {"id": "u_bed_throw", "size": [2.24, 0.52, 0.36], "room": "f2_primary"}
T, LAYERS = 0.0072, 3                                    # one layer pressed by the ones above it

def _taut(P):
    """Upper hull of points (x, z): what a heavy blanket does over a duvet."""
    P = P[np.lexsort((P[:, 1], P[:, 0]))]; H = []
    for p in P:
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) >= 0: H.pop()
        H.append((float(p[0]), float(p[1])))
    return np.array(H)

def path(size, y0, y1, hang, n):
    """n points (x, z) and normals of the way across the bed: over the duvet, round both edges, down to `hang` below the top."""
    A = simdata("bed_" + size)["duvet_top"].reshape(-1, 3); A = A[(A[:, 1] > y0 - 0.02) & (A[:, 1] < y1 + 0.02)]; top = float(np.median(A[np.abs(A[:, 0]) < 0.5][:, 2])); H = _taut(A[A[:, 2] > top - 0.33][:, [0, 2]]); H = H[H[:, 1] > top - 0.20]; low = top - hang
    H = np.concatenate([[(H[0, 0] - 0.004, low)], H, [(H[-1, 0] + 0.004, low)]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(H, axis=0).T))]); q = np.linspace(0, s[-1], 400); C = np.stack([np.interp(q, s, H[:, 0]), np.interp(q, s, H[:, 1])], 1)
    for _ in range(60): C[1:-1] = C[1:-1] * 0.5 + (C[:-2] + C[2:]) * 0.25                       # wool does not break over an edge
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))]); k = np.abs(np.gradient(np.unwrap(np.arctan2(np.gradient(C[:, 1]), np.gradient(C[:, 0]))))) + 0.004; w = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2)]); q = np.interp(np.linspace(0, w[-1], n), w, np.linspace(0, s[-1], 400))
    C = np.stack([np.interp(q, s, C[:, 0]), np.interp(q, s, C[:, 1])], 1); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); return C, np.stack([-t[:, 1], t[:, 0]], 1), q, top

def build(ctx, seed=0, size="king", mat="bed_waffle", y0=-0.815, y1=-0.305, hang=0.255):
    root = ctx.root("u_bed_throw"); C, N, s, top = path(size, y0, y1, hang, 58); half = (y1 - y0) / 2; ym = (y0 + y1) / 2; r = T * 0.48; O = []
    for L in range(LAYERS):                              # a flat loop with round folds, drawn along the way across the bed
        w = half - 0.0035 * (L % 2) - 0.0015 * L; prof = [(-w + r * (1 - math.cos(a)) , r * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 5)] + [(-w * 0.55, r * 1.10), (0, r * 1.16), (w * 0.55, r * 1.10)] + [(w - r * (1 - math.cos(a)), r * math.sin(a)) for a in np.linspace(math.pi / 2, -math.pi / 2, 5)] + ([(0, -r)] if L else [(w * 0.5, -r), (-w * 0.5, -r)])
        pr = np.array(prof); m = len(pr); g = np.arange(len(C)); e = 0.0045 * (L - 1); u = np.repeat(s[:, None], m, 1); v = np.repeat(pr[None, :, 0], len(C), 0); q = np.stack([u.ravel(), v.ravel(), 0 * u.ravel() + L * 3.0], 1); up = 0.0016 * noise(q, 2.6, 11 + seed).reshape(u.shape) * (1 if L == LAYERS - 1 else 0.3); drift = 0.0045 * noise(np.stack([s, 0 * s, 0 * s], 1), 1.3, 5 + seed)
        h = 0.0022 + r + L * T + pr[None, :, 1] + up; X = C[:, None, 0] + N[:, None, 0] * h; Z = C[:, None, 1] + N[:, None, 1] * h; Y = ym + v + drift[:, None]; Z[0] -= e; Z[-1] -= e; V = np.stack([X, Y, Z], 2).reshape(-1, 3); arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.concatenate([pr, pr[:1]]), axis=0).T))]); F, UV = [], []
        for i in g[:-1]:
            for j in range(m): k = (j + 1) % m; F.append([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k]); UV += [(s[i], arc[j]), (s[i + 1], arc[j]), (s[i + 1], arc[j + 1]), (s[i], arc[j + 1])]      # outwards: the app draws front faces only
        F += [[j for j in range(m)], [(len(C) - 1) * m + j for j in range(m)][::-1]]; UV += [(pr[j, 0], pr[j, 1]) for j in range(m)] + [(pr[j, 0], pr[j, 1]) for j in range(m)][::-1]; O.append(np_mesh("layer", V, F, UV, ctx.mat(mat), angle=70))
    o = join_at(O, "bed_blanket", root); ctx.hs(root, {"soft": "bed", "name": "blanket"}); ctx.hs(o, {"soft": "bed", "behavior": "seat", "name": "bed"}); w = float(np.abs(C[:, 0]).max()); ctx.col(root, (2 * w - 0.24, y1 - y0, LAYERS * T), (0, ym, top + LAYERS * T / 2 + 0.001)); return root
