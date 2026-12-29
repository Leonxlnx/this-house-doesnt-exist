"""Seams inside a light map. A curtain, a plaster hood or a blanket is cut into hundreds of charts, by the way the cloth faces. Every chart has its own few texels, its own
noise and its own clean-up, so neighbours that are one smooth surface ended up to twice as bright as each other: upright bars on curtains, squares on the hood (27 Dec).

Light on a smooth surface has no step where the mesh happens to be cut. So every corner of every chart gets a correction, a factor for its light:
  - where two charts meet and the surface goes on smoothly, both sides must come out the same,
  - inside a chart the correction changes slowly,
  - and it stays small, the larger the chart the smaller: a scrap follows the wall, never the other way round.
That is one large set of linear equations, solved by conjugate gradients in numpy. No scene is needed.
"""
import numpy as np
import inside

SOFT = 0.90                       # cosine between the normals of both sides: from here on the surface goes on
SEAM, STIFF, HOLD = 30.0, 1.0, 0.25          # weights: no step at a seam, no change inside a chart (per triangle edge), no change at all (per m2 / 0.01)
ROUNDS, ENOUGH = 240, 1e-3
HIDDEN, MOST = 1.6, 1.1          # logarithms: sides further apart than a factor of 5 belong to a hidden place; no texel is changed by more than a factor of 3

def nodes(npz):
    """A node is a corner place in one chart. Returns (node of every triangle corner, chart, sum of normals, area) and the pairs of nodes where charts meet softly."""
    P, N, c = npz["P"].astype(np.float64), npz["N"].astype(np.float64), npz["chart"].astype(np.int64); T = len(P); q = np.rint(P.reshape(-1, 3) * 1e4).astype(np.int64) & 0x1FFFFF
    _, v = np.unique(q[:, 0] << 42 | q[:, 1] << 21 | q[:, 2], return_inverse=True); v = v.reshape(-1); cc = np.repeat(c, 3); _, first, n = np.unique(v * (int(c.max()) + 1) + cc, return_index=True, return_inverse=True); n = n.reshape(-1); k = len(first)
    a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; area = np.bincount(n, weights=np.repeat(a / 3, 3), minlength=k); nn = np.stack([np.bincount(n, weights=N.reshape(-1, 3)[:, i], minlength=k) for i in range(3)], 1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    # the nodes of one place are neighbours in this order: link every one with the next few
    place = v[first]; o = np.argsort(place, kind="stable"); A, B = [], []
    for d in (1, 2, 3):
        i, j = o[:-d], o[d:]; m = (place[i] == place[j]) & ((nn[i] * nn[j]).sum(1) > SOFT); A.append(i[m]); B.append(j[m])
    return n.reshape(T, 3), first, area, np.concatenate(A), np.concatenate(B)

def sample(pic, uv):
    """Bilinear, uv in 0..1 with v up, first row at the bottom."""
    S = pic.shape[0]; x = np.clip(uv * S - 0.5, 0, S - 1.001); i = x.astype(np.int64); f = x - i; a, b = i[:, 0], i[:, 1]; u, v = f[:, :1], f[:, 1:]
    return (pic[b, a] * (1 - u) + pic[b, a + 1] * u) * (1 - v) + (pic[b + 1, a] * (1 - u) + pic[b + 1, a + 1] * u) * v

def solve(n, A, B, E, F, seam, stiff, hold, want):
    """Least squares: g[A] - g[B] = want (weight seam), g[E] = g[F] (stiff), g = 0 (hold). want (pairs, 3)."""
    k = want.shape[1]; add = lambda i, x: np.stack([np.bincount(i, weights=x[:, c], minlength=n) for c in range(k)], 1); s, t = seam[:, None], stiff[:, None]; diag = (np.bincount(A, weights=seam, minlength=n) + np.bincount(B, weights=seam, minlength=n) + np.bincount(E, weights=stiff, minlength=n) + np.bincount(F, weights=stiff, minlength=n) + hold)[:, None]
    def mul(g): d = s * (g[A] - g[B]); e = t * (g[E] - g[F]); return add(A, d) - add(B, d) + add(E, e) - add(F, e) + hold[:, None] * g
    r = add(A, s * want) - add(B, s * want); g = np.zeros((n, k)); z = r / diag; p = z.copy(); rz = (r * z).sum(0); start = np.maximum(rz, 1e-30); used = 0
    for used in range(1, ROUNDS + 1):
        q = mul(p); al = rz / np.maximum((p * q).sum(0), 1e-30); g += al * p; r -= al * q; z = r / diag; new = (r * z).sum(0)
        if (new <= ENOUGH ** 2 * start).all(): break
        p = z + new / np.maximum(rz, 1e-30) * p; rz = new
    return g, used

def finish(pic, npz, A, clean):
    """pic (S,S,3), linear, first row at the bottom; A: clean.Atlas. Returns the levelled map and what it did: mean step at the seams before and after, relative to the light there."""
    tri, first, area, a, b = nodes(npz)
    if not len(a): return pic, {"seams": 0}
    n = len(first); uv = npz["uv"].astype(np.float64).reshape(-1, 2); src = pic.astype(np.float64); val = sample(src, uv); cnt = np.bincount(tri.ravel(), minlength=n); f = np.stack([np.bincount(tri.ravel(), weights=val[:, i], minlength=n) for i in range(3)], 1) / cnt[:, None]
    L = f @ clean.LUM; lit = L > 0; low = 0.02 * np.median(L[lit]) if lit.any() else 1e-9; l = np.log(np.maximum(f, low))          # a factor is fair to both sides; a sum counted relative to the light pulled the bright side down to the dark one (a quarter of the light of the living room, 27 Dec)
    keep = np.abs(np.log(np.maximum(L[a], low) / np.maximum(L[b], low))) < HIDDEN; a, b = a[keep], b[keep]          # one side lies under something else and is black: nothing to learn from it
    if not len(a): return pic, {"seams": 0}
    e, h = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2]]), np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0]]); mean = max(float((area * L).sum() / max(area.sum(), 1e-12)), 1e-12)
    g, used = solve(n, a, b, e, h, np.full(len(a), SEAM), np.full(len(e), STIFF), HOLD * area / 0.01 * (0.1 + L / mean) + 1e-6, l[b] - l[a]); g = np.clip(g, -MOST, MOST)
    step = lambda x: np.abs((x[a] - x[b]) @ clean.LUM) / np.maximum(0.5 * (L[a] + L[b]) + low, 1e-12); before, after = np.minimum(step(f), 2), np.minimum(step(np.maximum(f, low) * np.exp(g)), 2)
    # the correction of the corners -> the texels
    S = pic.shape[0]; tid, O, Jx, Jy = inside.raster(npz); y, x = np.nonzero(tid >= 0); t = tid[y, x]; q = npz["uv"].astype(np.float64)[t] * S - 0.5; e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; dx, dy = x - q[:, 0, 0], y - q[:, 0, 1]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)
    s, r = np.clip((dx * e2[:, 1] - dy * e2[:, 0]) / det, 0, 1), np.clip((dy * e1[:, 0] - dx * e1[:, 1]) / det, 0, 1); w = np.maximum(s + r, 1); s, r = s / w, r / w; G = g[tri[t]]; D = np.zeros(pic.shape, np.float32); D[y, x] = G[:, 0] * (1 - s - r)[:, None] + G[:, 1] * s[:, None] + G[:, 2] * r[:, None]
    ok = np.zeros((S, S), bool); ok[y, x] = True; D = clean.fill(D, ok, A); out = np.where(A.on[..., None], src * np.exp(D), src); had = float(src[ok].sum()); out[A.on] *= had / max(float(out[ok].sum()), 1e-30) if had > 0 else 1
    return out.astype(pic.dtype), {"seams": len(a), "step": [round(float(before.mean()), 4), round(float(after.mean()), 4)], "bad": [round(float((before > 0.15).mean()), 4), round(float((after > 0.15).mean()), 4)], "rounds": used, "light": round(float(out[ok].sum()) / max(had, 1e-30), 4)}
