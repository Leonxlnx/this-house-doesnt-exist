"""Which texels of a light map lie inside of something: wall behind a casing, floor under a cabinet, board against board.

Such texels are black, and a texel that is half covered comes out half dark: a dirty rim around every casing and skirting. Light alone cannot tell
them from a real shadow, geometry can: a ray along the surface normal that leaves a solid before it entered one started inside of it. The same goes
for gaps too narrow to look into (wall 1 cm behind a cabinet).
bake.py fills these texels from their neighbours in the same chart.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import scenelib as sl

STEP = 1e-4                                    # so far behind a surface the ray goes on
GAP, SLOT, REACH = 0.002, 0.025, 0.25          # solids closer than GAP count as touching, closer than SLOT nobody sees the surface. REACH: how far the way out is looked for

def raster(npz):
    """Texel -> triangle number (S,S, -1 = none), and per triangle the place of texel (0,0) and the steps to the next texel in x and y."""
    S = int(npz["size"]); P = npz["P"].astype(np.float64); q = npz["uv"].astype(np.float64) * S - 0.5; T = len(P); e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; good = np.abs(det) > 1e-9; inv = np.where(good, 1 / np.where(good, det, 1), 0)[:, None]
    A, B = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; Jx, Jy = (A * e2[:, 1:] - B * e1[:, 1:]) * inv, (B * e1[:, :1] - A * e2[:, :1]) * inv; O = P[:, 0] - q[:, 0, :1] * Jx - q[:, 0, 1:] * Jy
    lo, hi = np.maximum(np.ceil(q.min(1) - 1e-3), 0).astype(np.int64), np.minimum(np.floor(q.max(1) + 1e-3), S - 1).astype(np.int64); w, h = np.maximum(hi - lo + 1, 0).T; n = np.where(good, w * h, 0); tid = np.full(S * S, -1, np.int32); end = np.cumsum(n); a = 0
    while a < T:
        b = max(int(np.searchsorted(end, (end[a - 1] if a else 0) + 3_000_000, "right")), a + 1); m = n[a:b]; t = np.repeat(np.arange(a, b), m); k = np.arange(len(t)) - np.repeat(np.cumsum(m) - m, m); x, y = lo[t, 0] + k % np.maximum(w[t], 1), lo[t, 1] + k // np.maximum(w[t], 1)
        dx, dy = x - q[t, 0, 0], y - q[t, 0, 1]; s, r = (dx * e2[t, 1] - dy * e2[t, 0]) * inv[t, 0], (dy * e1[t, 0] - dx * e1[t, 1]) * inv[t, 0]; ok = (s > -1e-4) & (r > -1e-4) & (s + r < 1.0001); tid[y[ok] * S + x[ok]] = t[ok]; a = b
    return tid.reshape(S, S), O, Jx, Jy

def solids(objs, lo, hi):
    """Search tree over all triangles of some objects near a box, their number, and the number of the object of every triangle."""
    keep, own = [], []
    for o in objs:
        P, _, _, _, _ = sl.geometry(o.data)
        if not len(P): continue
        P2, _, order = sl.transform(P, P, o.matrix_world); P2 = P2[:, order]; m = (P2.max(1) > lo).all(1) & (P2.min(1) < hi).all(1); keep.append(P2[m]); own.append(np.full(int(m.sum()), len(own)))
    P = np.concatenate(keep) if keep else np.zeros((0, 3, 3)); return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True), len(P), np.concatenate(own) if own else np.zeros(0, int)

def starts_inside(tree, own, p, d):
    """0 free, 1 inside of a solid, 2 in a slot too narrow to look into. own: the object of every triangle.
    Inside of an object: the ray leaves it without having entered it. At every hit all surfaces are counted that the next step would jump over, because two boards
    that touch have their faces in one plane: the ray saw the way out of the first and missed the way into the second, so everything up to REACH in front of a cabinet
    with an end panel counted as covered (black and stained patches beside the kitchen hood, 27 Dec), and wall behind a board that touches it as free."""
    way, left = {}, REACH; p, d = Vector(p), Vector(d)
    for k in range(12):
        hit, n, i, far = tree.ray_cast(p, d, left)
        if hit is None: return 0
        if k == 0 and far < SLOT: return 1 if n.dot(d) > 0 else 2
        here = {(own[i], n.dot(d) > 0)}
        for q, m, j, _ in tree.find_nearest_range(hit, STEP * 1.5):
            w = m.dot(d)
            if abs(w) > 0.2 and -1e-6 <= (q - hit).dot(d) <= STEP * 1.01: here.add((own[j], w > 0))
        for o, out in here: way[o] = way.get(o, 0) + (1 if out else -1)
        if any(way[o] > 0 for o, _ in here): return 1
        p = hit + d * STEP; left -= far + STEP
        if left <= 0: return 0
    return 0

def texels(npz, objs, mask):
    """Masks (S,S, first row at the bottom): texels inside of a solid, texels partly inside or in a slot, texels with a surface. And a note for the log."""
    tid, O, Jx, Jy = raster(npz); P = npz["P"].astype(np.float64); N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); mid = P.mean(1); R = npz["rects"][npz["chart"]]; lo, hi = P.min((0, 1)) - 0.3, P.max((0, 1)) + 0.3; tree, count, own = solids(objs, lo, hi); own = own.tolist()
    def test(y, x, ox=0.0, oy=0.0):
        t = tid[y, x]; r = R[t]; u, v = np.clip(x + ox, r[:, 0], r[:, 0] + r[:, 2] - 1), np.clip(y + oy, r[:, 1], r[:, 1] + r[:, 3] - 1); p = O[t] + u[:, None] * Jx[t] + v[:, None] * Jy[t]
        c = mid[t] - p; far = np.linalg.norm(c, axis=1, keepdims=True); p += c * np.minimum(0.0015 / np.maximum(far, 1e-9), 1) + N[t] * GAP           # off the edge: there the surface touches its neighbours
        return np.fromiter((starts_inside(tree, own, a, b) for a, b in zip(p.tolist(), N[t].tolist())), np.uint8, len(t))
    kind = np.zeros(tid.shape, np.uint8); y, x = np.nonzero(mask & (tid >= 0)); kind[y, x] = test(y, x); out = kind > 0; full = int(out.sum())
    near = out.copy(); near[1:] |= out[:-1]; near[:-1] |= out[1:]; near[:, 1:] |= near[:, :-1].copy(); near[:, :-1] |= near[:, 1:].copy(); y, x = np.nonzero(near & ~out & mask & (tid >= 0)); part = np.zeros(len(y), bool)
    for ox, oy in ((-0.48, -0.48), (0.48, -0.48), (0.48, 0.48), (-0.48, 0.48)): part |= test(y, x, ox, oy) > 0
    slot = kind == 2; slot[y[part], x[part]] = True; return kind == 1, slot, tid >= 0, f"{count} solid triangles, {full} texels covered, {int(part.sum())} partly"
