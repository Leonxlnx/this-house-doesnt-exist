"""Which surfaces can anybody ever see? About half of a furnished kitchen is cabinet backs, sides that touch, insides of closed drawers and the wall
behind it all. Texels spent there are bake time taken away from the walls in the picture.

Three classes per piece of surface:
  SEEN    a person in the room (or next door, or outside at the window) has a free line of sight while every door and drawer is closed
  INSIDE  only when something is open, or only with the head under the furniture: gets a thin light map, baked without the doors
  NOBODY  touches something or lies in a closed hollow: no light map, assemble.py sends it to one dark spot of the atlas
"Everywhere a person can be" is found with a grid of points in the air: points with a free way to each other are one space, and spaces as small as a
cupboard are not the room.
"""
import numpy as np
from mathutils.bvhtree import BVHTree
import lightmap

SEEN, INSIDE, NOBODY = 0, 1, 2
STEP, AROUND = 0.25, 1.2                       # grid of eye points, and how far it reaches beyond the box of the room
LEAST = 110                                   # points: a smaller space is a cupboard, no room (1.7 m3)
GAP = 0.0015                                  # rays start this far above the surface
FREE_IN, FREE_OUT = 0.35, 1.0                  # outdoors, and for the class INSIDE, "open" means that a random ray gets this far

def tree(tris): return BVHTree.FromPolygons(tris.reshape(-1, 3).tolist(), np.arange(len(tris) * 3).reshape(-1, 3).tolist(), all_triangles=True)

def eyes(bvh, box):
    """Points (n,3) in the air of the rooms in and around a box."""
    lo, hi = np.array(box[0], float), np.array(box[1], float); lo[:2] -= AROUND; hi[:2] += AROUND; lo[2] += 0.45; hi[2] -= 0.12; c = np.maximum(((hi - lo) / STEP).astype(int), 1) + 1          # boxes of rooms start 0.3 below the floor
    g = np.stack(np.meshgrid(*[np.arange(k) for k in c], indexing="ij"), -1).reshape(-1, 3); p = lo + 0.0137 + g * STEP; n = len(p); num = np.arange(n).reshape(c); cast = bvh.ray_cast; A, B = [], []
    for k in range(3):
        a = np.take(num, np.arange(c[k] - 1), k).ravel(); b = np.take(num, np.arange(1, c[k]), k).ravel(); d = [0.0, 0.0, 0.0]; d[k] = 1.0; free = np.array([cast(q, d, STEP)[0] is None for q in p[a].tolist()], bool)
        if len(a): A.append(a[free]); B.append(b[free])
    lab, m = lightmap.compact(lightmap.components(n, np.concatenate(A), np.concatenate(B))); size = np.bincount(lab, minlength=m)
    wide = np.stack([lightmap.group_max(g[:, k].astype(float), lab, m) - lightmap.group_min(g[:, k].astype(float), lab, m) for k in range(3)], 1) + 1
    return p[((size >= LEAST) & (wide >= 3).all(1))[lab]]                       # the hollow of a wall is long and high, but one or two points thick

def points(P, N, ch, nc, area, rng):
    """Random points on every piece, more on larger ones: (piece, position, normal)."""
    o = np.argsort(ch, kind="stable"); cum = np.concatenate(([0], np.cumsum(area[o].astype(np.float64) + 1e-12))); st = np.searchsorted(ch[o], np.arange(nc + 1)); a, b = cum[st[:-1]], cum[st[1:]]; k = np.clip(np.rint((b - a) * 60), 6, 64).astype(int); c = np.repeat(np.arange(nc), k)
    t = o[np.minimum(np.searchsorted(cum, a[c] + (b - a)[c] * rng.random(len(c)), "right") - 1, len(o) - 1)]; r1, r2 = np.sqrt(rng.random(len(c))), rng.random(len(c)); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1) * 0.97 + 0.01
    return c, (P[t] * w[..., None]).sum(1) + N[t] * GAP, N[t]

FINE, FEW, LARGE = 0.03, 24, 0.01              # metres between two places, rounds of looks, m2 from which on a piece is asked again
def again(P, N, ch, nc, area, closed, opened, where, outdoor, kind, rng, most=4000):
    """Pieces that are NOBODY and larger than LARGE, once more with a point on every FINE x FINE of them. Changes kind.
    A floor board of 1.8 m whose last 7 cm come out from under a rug gets 20 points above, none of them there in 45 of 100 cases: it got no light, and the pack took it out."""
    size = np.bincount(ch, weights=area, minlength=nc); t = np.nonzero((kind[ch] == NOBODY) & (size[ch] > LARGE) & (area > 1e-7))[0]
    if not len(t) or (not outdoor and not len(where)): return 0
    k = np.clip(np.ceil(area[t] / FINE ** 2).astype(int), 1, most); i = np.repeat(t, k); r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i)); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    p = (P[i].astype(np.float64) * w[..., None]).sum(1) + N[i] * GAP; n = N[i].astype(np.float64); c = ch[i]
    # most of them touch what hides them: a short ray straight up sorts them out once and for all
    free = np.fromiter((closed.ray_cast(a, b, 0.02)[0] is None for a, b in zip(p.tolist(), n.tolist())), bool, len(p)); p, n, c = p[free], n[free], c[free]; before = int((kind == NOBODY).sum())
    for bvh, cls in ((closed, SEEN), (opened, INSIDE)):
        for _ in range(FEW if cls == SEEN else FEW // 3):
            j = np.nonzero(kind[c] == NOBODY)[0]
            if not len(j): break
            if outdoor: d = rng.normal(size=(len(j), 3)); d = d / np.linalg.norm(d, axis=1, keepdims=True) + n[j] * 1.02; far = np.full(len(j), FREE_OUT if cls == SEEN else FREE_IN)
            else: d = where[rng.integers(len(where), size=len(j))] - p[j]; far = np.linalg.norm(d, axis=1); f = (d * n[j]).sum(1) > 0.02 * far; j, d, far = j[f], d[f], far[f]
            d = d / np.linalg.norm(d, axis=1, keepdims=True); hit = np.fromiter((bvh.ray_cast(a, b, l)[0] is None for a, b, l in zip(p[j].tolist(), d.tolist(), far.tolist())), bool, len(j)); kind[c[j[hit]]] = cls
    return before - int((kind == NOBODY).sum())

EDGE, SHARE = 0.006, 0.35                      # metres: a narrower piece is a broken edge; share of its length that must hang on a wider piece
def edges(P, ch, nc, area, kind):
    """Broken edges (bevels of floor boards, tiles, doors) that are NOBODY take the class of the wider piece they hang on. Changes kind, returns how many.
    The bevel of a board is 1 to 2 mm wide and leans away: its few points start inside the next board or see nobody at 1.5 mm, so it got no light and the pack
    took it out: a black line along the joint (27 Dec: 3 of 100 m of all joints of the oak floors). As part of the board it borrows the light at its edge and costs no texel."""
    ext = np.zeros(nc); size = np.bincount(ch, weights=area, minlength=nc)
    for k in range(3): ext = np.maximum(ext, lightmap.group_max(P[..., k].max(1).astype(np.float64), ch, nc) - lightmap.group_min(P[..., k].min(1).astype(np.float64), ch, nc))
    slim = size < EDGE * np.maximum(ext, 1e-9); t = np.nonzero(slim[ch] & (kind[ch] == NOBODY))[0]; w = np.nonzero(~slim[ch] & (kind[ch] != NOBODY))[0]
    if not len(t) or not len(w): return 0
    def place(i): q = np.rint(P[i].reshape(-1, 3).astype(np.float64) * 1e4).astype(np.int64) & 0x1FFFFF; return q[:, 0] << 42 | q[:, 1] << 21 | q[:, 2]
    v, a = np.unique(place(t), return_inverse=True); a = a.reshape(-1, 3); q = place(w); b = np.minimum(np.searchsorted(v, q), len(v) - 1); b = np.where(v[b] == q, b, -1).reshape(-1, 3); m = (b >= 0).sum(1) > 1; b, w = b[m], w[m]
    if not len(w): return 0
    def sides(x): e = np.concatenate([x[:, [0, 1]], x[:, [1, 2]], x[:, [2, 0]]]); return np.where((e >= 0).all(1), e.min(1).astype(np.int64) * len(v) + e.max(1), -1)
    ka, kb = sides(a), sides(b); tb = np.tile(w, 3)[kb >= 0]; kb = kb[kb >= 0]; key, inv = np.unique(kb, return_inverse=True); best = np.full(len(key), NOBODY, np.int64); np.minimum.at(best, inv.reshape(-1), kind[ch[tb]].astype(np.int64))
    if not len(key): return 0
    at = np.minimum(np.searchsorted(key, ka), len(key) - 1); hit = key[at] == ka; T = np.tile(t, 3)[hit]; p = P[t].astype(np.float64); long = np.concatenate([np.linalg.norm(p[:, i] - p[:, j], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))])[hit]
    held = np.bincount(ch[T], weights=long, minlength=nc); cls = np.full(nc, NOBODY, np.int64); np.minimum.at(cls, ch[T], best[at][hit]); go = (held > SHARE * ext) & slim & (kind == NOBODY); kind[go] = cls[go]
    return int(go.sum())

CLOSE, LOOKS = 3.5, 32                         # metres and tries of the last look
def close(P, N, ch, nc, area, closed, where, kind, rng):
    """Pieces that are INSIDE and larger than LARGE, once more, only from eyes that stand near and in front of them. Changes kind, returns m2.
    The eyes are drawn from the whole room: a tread at the end of a stair well is in sight of one in a hundred of them, and a board of 0.4 x 0.2 m had bad luck. As INSIDE it got 16 texels a metre."""
    if not len(where): return 0.0
    size = np.bincount(ch, weights=area, minlength=nc); m = (kind[ch] == INSIDE) & (size[ch] > LARGE)
    if not m.any(): return 0.0
    c, p, n = points(P[m], N[m], ch[m], nc, area[m], rng); on = (kind[c] == INSIDE) & (size[c] > LARGE); c, p, n = c[on], p[on], n[on]; E = where.astype(np.float32); E2 = (E * E).sum(1); was = kind == INSIDE; cast = closed.ray_cast
    for s in range(0, len(c), 1024):
        q, u = p[s:s + 1024].astype(np.float32), n[s:s + 1024].astype(np.float32); far = (q * q).sum(1)[:, None] + E2[None] - 2 * q @ E.T; front = u @ E.T - (u * q).sum(1)[:, None]
        rank = rng.random(far.shape, np.float32) + ((far > CLOSE ** 2) | (front < 0.02 * np.sqrt(np.maximum(far, 0)))) * 9; k = min(LOOKS, len(E) - 1); near = np.argpartition(rank, k, 1)[:, :k]; good = np.take_along_axis(rank, near, 1) < 9
        for i in range(len(q)):
            if kind[c[s + i]] != INSIDE: continue
            a = p[s + i].tolist()
            for e in near[i][good[i]]:
                d = where[e] - p[s + i]; l = float(np.linalg.norm(d))
                if cast(a, (d / l).tolist(), l)[0] is None: kind[c[s + i]] = SEEN; break
    return float(size[was & (kind == SEEN)].sum())

def classify(P, N, ch, nc, area, closed, opened, where, outdoor=False, seed=7):
    """P (T,3,3), N (T,3) geometric normals, ch (T) piece number of every triangle. closed, opened: search trees with and without doors and drawers.
    where: eye points. Returns the class of every piece."""
    rng = np.random.default_rng(seed); c, p, n = points(P.astype(np.float64), N.astype(np.float64), ch, nc, area, rng); kind = np.full(nc, NOBODY, np.int8)
    def shoot(bvh, live, d, far):
        cast = bvh.ray_cast; free = np.fromiter((cast(a, b, l)[0] is None for a, b, l in zip(p[live].tolist(), d.tolist(), far.tolist())), bool, len(live)); return c[live[free]]
    def look(bvh, cls, rounds):
        for _ in range(rounds if len(where) else 0):
            i = np.nonzero(kind[c] == NOBODY)[0]; d = where[rng.integers(len(where), size=len(i))] - p[i]; l = np.linalg.norm(d, axis=1); front = (d * n[i]).sum(1) > 0.02 * l; i, d, l = i[front], d[front], l[front]; kind[shoot(bvh, i, d / l[:, None], l)] = cls
    def open_air(bvh, cls, rounds, far):
        for _ in range(rounds):
            i = np.nonzero(kind[c] == NOBODY)[0]; d = rng.normal(size=(len(i), 3)); d = d / np.linalg.norm(d, axis=1, keepdims=True) + n[i] * 1.02; d /= np.linalg.norm(d, axis=1, keepdims=True); kind[shoot(bvh, i, d, np.full(len(i), far))] = cls
    if outdoor: open_air(closed, SEEN, 24, FREE_OUT)
    else: look(closed, SEEN, 30)
    if not outdoor: look(opened, INSIDE, 8)
    open_air(opened, INSIDE, 16, FREE_IN); again(P, N, ch, nc, area, closed, opened, where, outdoor, kind, rng)
    if not outdoor: close(P.astype(np.float64), N.astype(np.float64), ch, nc, area, closed, where, kind, rng)
    edges(P, ch, nc, area, kind)
    return kind
