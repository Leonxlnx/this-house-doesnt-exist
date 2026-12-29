"""Kit of the pack "green": branching skeletons (space colonisation), bark tubes, leaf cards cut from the atlases of cook/lanes/C_tools/green_tex.mjs.
A card is one square of an atlas (4 x 4 cells) folded along its diagonal, where the twig lies: two triangles that never look flat.
Atlas cells: 0..7 sunlit sprays, 8, 9 middle, 10, 11 shade sprays, 12, 13 light boughs, 14 middle, 15 dark bough. Everything is numpy and deterministic."""
import math
import bpy
import numpy as np
import hl

UP = np.array([0.0, 0.0, 1.0])
def unit(v, axis=-1): return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-9)
def rng(*key): return np.random.default_rng(hl.stable("green", *key, mod=2 ** 31))

# ------------------------------------------------------------------ mesh collector
class Mesh:
    """Collects triangles and quads as numpy blocks: vertices, faces, one UV and one normal per face corner."""
    def __init__(self): self.V, self.F, self.UV, self.N, self.MI, self.mats, self.n = [], [], [], [], [], [], 0
    def slot(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)
    def add(self, V, F, UV, N, mat):
        """V (v,3), F (f,3 or 4) vertex numbers, UV (f,k,2), N (f,k,3)."""
        if not len(F): return
        self.V.append(np.asarray(V, float)); self.F.append(np.asarray(F, int) + self.n); self.UV.append(np.asarray(UV, float)); self.N.append(np.asarray(N, float)); self.MI.append(np.full(len(F), self.slot(mat))); self.n += len(V)
    def tris(self): return sum(len(f) * (f.shape[1] - 2) for f in self.F)
    def obj(self, name, parent=None, shadow=True):
        me = bpy.data.meshes.new(name); V = np.concatenate(self.V); k = np.concatenate([np.full(len(f), f.shape[1]) for f in self.F]); L = np.concatenate([f.ravel() for f in self.F])
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32)); me.polygons.add(len(k))
        me.polygons.foreach_set("loop_start", (np.cumsum(k) - k).astype(np.int32)); me.polygons.foreach_set("material_index", np.concatenate(self.MI).astype(np.int32)); me.update(calc_edges=True)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.concatenate([u.reshape(-1, 2) for u in self.UV]).astype(np.float32).ravel())
        for m in self.mats: me.materials.append(m)
        me.shade_smooth(); me.normals_split_custom_set(unit(np.concatenate([n.reshape(-1, 3) for n in self.N])).tolist())
        o = bpy.data.objects.new(name, me); hl.link(o, parent); o.visible_shadow = shadow
        return o

def tube(M, P, R, mat, n=8, tile=(1.0, 1.0), wobble=None, cap=False, v0=0.0, whole=True):
    """Round branch along P (k,3) with radii R. The bark goes round a whole number of times on thick parts. wobble(z, angle, r) -> factor on the radius."""
    P = np.asarray(P, float); R = np.asarray(R, float); k = len(P); T = np.zeros_like(P); T[1:-1] = P[2:] - P[:-2]; T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]; T = unit(T)
    a = np.array([1.0, 0, 0]) if abs(T[0][0]) < 0.9 else np.array([0, 1.0, 0]); N = np.zeros_like(P); N[0] = unit(a - T[0] * a.dot(T[0]))
    for i in range(1, k): v = N[i - 1] - T[i] * N[i - 1].dot(T[i]); N[i] = unit(v)
    B = np.cross(T, N); th = np.arange(n + 1) / n * 2 * math.pi; c, s = np.cos(th), np.sin(th); D = N[:, None] * c[None, :, None] + B[:, None] * s[None, :, None]; rr = np.repeat(R[:, None], n + 1, 1)
    if wobble is not None: rr = rr * wobble(P[:, 2][:, None], th[None], rr)
    V = P[:, None] + D * rr[..., None]; circ = 2 * math.pi * R.max(); u = (max(1, round(circ / tile[0])) * tile[0] if whole and circ > 0.45 * tile[0] else circ) * th / (2 * math.pi)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) + v0; idx = lambda i, j: i * (n + 1) + j
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij"); i, j = i.ravel(), j.ravel(); F = np.stack([idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)], 1)
    UV = np.stack([np.stack([u[j], d[i]], 1), np.stack([u[j + 1], d[i]], 1), np.stack([u[j + 1], d[i + 1]], 1), np.stack([u[j], d[i + 1]], 1)], 1); NN = np.stack([D[i, j], D[i, j + 1], D[i + 1, j + 1], D[i + 1, j]], 1)
    M.add(V.reshape(-1, 3), F, UV, NN, mat)
    if cap: M.add(np.concatenate([V[-1, :n], [P[-1]]]), np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1), np.stack([np.stack([c[:-1], s[:-1]], 1), np.stack([c[1:], s[1:]], 1), np.zeros((n, 2))], 1) * R[-1], np.repeat(T[-1][None, None], n, 0).repeat(3, 1), mat)

def cards(M, p, t, n, a, cell, mat, fold=0.16, droop=0.10, shade=None, mix=0.45, flip=None, grid=4, sag=UP, inset=0.0025):
    """Folded squares. p foot of the twig, t its direction, n which way the upper side looks, a edge length (all arrays), cell number in the atlas,
    shade: direction that the shading normal leans to (out of the crown), mix how much."""
    p, t, n = np.asarray(p, float), unit(np.asarray(t, float)), np.asarray(n, float); m = len(p)
    if not m: return
    a = np.broadcast_to(np.asarray(a, float), m)[:, None]; fold = np.broadcast_to(np.asarray(fold, float), m)[:, None]; droop = np.broadcast_to(np.asarray(droop, float), m)[:, None]; cell = np.broadcast_to(np.asarray(cell, int), m)
    n = unit(n - t * (n * t).sum(1, keepdims=True)); s = np.cross(n, t); h = a / math.sqrt(2); mid = p + t * h; V = np.stack([p, mid - s * h - n * fold * a, p + t * h * 2 - sag * droop * a, mid + s * h - n * fold * a], 1)       # foot, right, tip, left
    c, r = cell % grid, cell // grid; e = inset; L, Rr, Bt, Tp = c / grid + e, (c + 1) / grid - e, 1 - (r + 1) / grid + e, 1 - r / grid - e; uv = np.stack([np.stack([L, Bt], 1), np.stack([Rr, Bt], 1), np.stack([Rr, Tp], 1), np.stack([L, Tp], 1)], 1)
    if flip is not None: f = np.asarray(flip, bool); uv[f] = uv[f][:, [0, 3, 2, 1]]
    base = n if shade is None else unit(n * (1 - mix) + unit(np.asarray(shade, float)) * mix); NV = np.stack([base, base - s * 0.30, base + t * 0.15, base + s * 0.30], 1)
    q = np.arange(m) * 4; F = np.concatenate([np.stack([q, q + 1, q + 2], 1), np.stack([q, q + 2, q + 3], 1)]); UV = np.concatenate([uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]); NN = np.concatenate([NV[:, [0, 1, 2]], NV[:, [0, 2, 3]]]); M.add(V.reshape(-1, 3), F, UV, NN, mat)

PIECE = {"laurel": (0, 1), "laurel_fresh": (2,), "laurel_old": (3,), "hydrangea": (4, 5), "basil": (6,), "mint": (7,), "blue": (8,), "violet": (9,), "white": (10,), "greenish": (11,), "plume": (12,), "brown": (13,), "kousa": (14,), "bud": (15,)}          # cells of bits.png
def sheets(M, p, t, n, L, cell, mat, fold=0.12, droop=0.15, wide=1.0, shade=None, mix=0.2, grid=4):
    """Single leaves out of bits.png, four triangles each: folded along the midrib and bent over its length. p foot, t direction, n upper side, L length, fold: how far the rims sink (share of the length, negative = cupped), droop: how far the tip sinks, wide: share of the cell that the leaf fills across (saves empty surface)."""
    p, t, n = np.asarray(p, float), unit(np.asarray(t, float)), np.asarray(n, float); m = len(p)
    if not m: return
    f1 = lambda x: np.broadcast_to(np.asarray(x, float), m)[:, None]; L, fold, droop = f1(L), f1(fold), f1(droop); cell = np.broadcast_to(np.asarray(cell, int), m); n = unit(n - t * (n * t).sum(1, keepdims=True)); s = np.cross(n, t); h = L / 1.89; mid = p + t * h
    V = np.stack([p, mid + s * -h * wide - n * fold * L, p + t * h * 2 - n * droop * L, mid + s * h * wide - n * fold * L, mid + n * droop * L * 0.12], 1); c, r = cell % grid, cell // grid; e = 0.0025; x0, x1, y0, y1 = c / grid + e, (c + 1) / grid - e, 1 - (r + 1) / grid + e, 1 - r / grid - e; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hx, hy = (x1 - x0) / 2 * wide, (y1 - y0) / 2 * wide
    uv = np.stack([np.stack([x0, y0], 1), np.stack([cx + hx, cy - hy], 1), np.stack([x1, y1], 1), np.stack([cx - hx, cy + hy], 1), np.stack([cx, cy], 1)], 1); N = np.stack([n - t * droop * 0.4, n - s * fold * 3.2, n + t * droop * 1.6, n + s * fold * 3.2, n], 1)
    if shade is not None: N = unit(N) * (1 - mix) + unit(np.asarray(shade, float))[:, None] * mix
    q = np.arange(m) * 5; T = ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)); M.add(V.reshape(-1, 3), np.concatenate([np.stack([q + a, q + b, q + d], 1) for a, b, d in T]), np.concatenate([uv[:, list(k)] for k in T]), np.concatenate([unit(N)[:, list(k)] for k in T]), mat)

def florets(M, p, n, r, cell, mat, G, grid=4):
    """Small flowers lying across n: one square each, picture centred on p, r half the width."""
    m = len(p); r = np.broadcast_to(np.asarray(r, float), m)[:, None]; n = unit(n); b = unit(np.cross(n, unit(G.normal(0, 1, (m, 3))))); e = np.cross(n, b); V = np.stack([p - b * r - e * r, p + b * r - e * r, p + b * r + e * r, p - b * r + e * r], 1); cell = np.broadcast_to(np.asarray(cell, int), m); c, w = cell % grid, cell // grid; i = 0.012; x0, x1, y0, y1 = (c + i) / grid, (c + 1 - i) / grid, 1 - (w + 1 - i) / grid, 1 - (w + i) / grid
    N = np.stack([unit(n - b * 0.35 - e * 0.35), unit(n + b * 0.35 - e * 0.35), unit(n + b * 0.35 + e * 0.35), unit(n - b * 0.35 + e * 0.35)], 1); M.add(V.reshape(-1, 3), np.arange(m * 4).reshape(-1, 4), np.stack([np.stack([x0, y0], 1), np.stack([x1, y0], 1), np.stack([x1, y1], 1), np.stack([x0, y1], 1)], 1), N, mat)

# ------------------------------------------------------------------ skeletons
class Bones:
    """Nodes with parents. Index order: a parent always comes before its children."""
    def __init__(self): self.P, self.par = [], []
    def add(self, p, parent=-1): self.P.append(np.asarray(p, float)); self.par.append(parent); return len(self.P) - 1
    def line(self, pts, parent=-1):
        ids = []
        for p in pts: parent = self.add(p, parent); ids.append(parent)
        return ids
    def grow(self, A, G, step=0.24, reach=2.2, kill=0.5, up=0.12, jitter=0.18, first=0, most=260):
        """Space colonisation: every free point of the crown pulls at the nearest branch, which grows towards all that pull at it."""
        A = np.asarray(A, float); live = np.ones(len(A), bool); near = np.zeros(len(A), int); dist = np.full(len(A), 1e9); new = np.arange(first, len(self.P)); kids = {}
        for i, q in enumerate(self.par): kids.setdefault(q, []).append(i)
        for _ in range(most):
            ix = np.nonzero(live)[0]
            if not len(ix) or not len(new): break
            Q = np.array([self.P[i] for i in new])
            for s in range(0, len(Q), 256):
                d = np.linalg.norm(A[ix][:, None] - Q[None, s:s + 256], axis=2); b = d.argmin(1); d = d[np.arange(len(ix)), b]; w = d < dist[ix]; dist[ix[w]] = d[w]; near[ix[w]] = new[s + b[w]]
            live &= dist > kill; act = live & (dist < reach)
            if not act.any():
                if not live.any(): break
                act = live & (dist < dist[live].min() + step)
            nd = near[act]; g, inv = np.unique(nd, return_inverse=True); base = np.array([self.P[i] for i in g]); v = unit(A[act] - base[inv]); acc = np.zeros((len(g), 3)); np.add.at(acc, inv, v); old = np.array([self.P[i] - self.P[self.par[i]] if self.par[i] >= 0 else UP for i in g])
            d = unit(unit(acc) + unit(old) * 0.35 + UP * up + G.normal(0, jitter, acc.shape)); out = []
            for i, q, dv in zip(g, base, d):
                w = q + dv * step
                if any(np.linalg.norm(self.P[c] - w) < step * 0.55 for c in kids.get(i, ())) or len(kids.get(i, ())) >= 4: dist[near == i] += step * 0.12; continue       # it would grow the same twig again
                c = self.add(w, int(i)); kids.setdefault(int(i), []).append(c); out.append(c)
            if not out and not (dist[live] < reach).any(): break
            new = np.array(out, int)
        return self
    def finish(self, r0, power=0.5, smooth=2, fixed=0, tip=0.0):
        """Smoothed positions, load (number of tips), radii and depth order."""
        P = np.array(self.P); par = np.array(self.par); n = len(P); w = np.zeros(n); k = np.bincount(par[par >= 0], minlength=n)
        for i in range(n - 1, -1, -1):
            w[i] += 1.0 if k[i] == 0 else 0.30
            if par[i] >= 0: w[par[i]] += w[i]
        main = np.full(n, -1); best = np.zeros(n)
        for i in range(n):
            q = par[i]
            if q >= 0 and w[i] > best[q]: best[q] = w[i]; main[q] = i
        for _ in range(smooth):
            m = np.nonzero((par >= 0) & (main >= 0))[0]; m = m[m >= fixed]; Q = P.copy(); Q[m] = 0.5 * P[m] + 0.25 * P[par[m]] + 0.25 * P[main[m]]; P = Q
        roots = np.nonzero(par < 0)[0]; root = np.arange(n)
        for i in range(n):
            if par[i] >= 0: root[i] = root[par[i]]
        self.X, self.parent, self.w, self.main, self.kids, self.root = P, par, w, main, k, root; self.r = np.maximum(r0 * (w / w[root]) ** power, tip); return self
    def chains(self, least=0.0):
        """Lists of node numbers from the foot of a branch to its end; every branch starts inside its parent."""
        out = []
        for i in range(len(self.X)):
            q = self.parent[i]
            if q >= 0 and self.main[q] == i: continue
            c = [i]
            while self.main[c[-1]] >= 0: c.append(self.main[c[-1]])
            if self.r[c[0]] >= least: out.append(([q] if q >= 0 else []) + c)
        return out

def plates(u, z, pw, pl, seed, around):
    """Bark in loose plates: 0 in the furrows, about 1 on the plates (every plate a little different). u runs round the trunk in metres, around = girth, pw and pl width and length of a plate."""
    n = max(3, int(round(around / pw))); a, b = u / around * n, z / pl; i0, j0 = np.floor(a).astype(int), np.floor(b).astype(int); d1, d2, best = np.full(a.shape, 9.0), np.full(a.shape, 9.0), np.zeros(a.shape)
    def h(i, j, k): x = np.sin((i % n) * 127.1 + j * 311.7 + k * 74.7 + seed) * 43758.5453; return x - np.floor(x)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1): i, j = i0 + di, j0 + dj; d = np.hypot(i + 0.15 + 0.7 * h(i, j, 1) - a, (j + 0.1 + 0.8 * h(i, j, 2) - b)); new = d < d1; d2 = np.where(new, d1, np.minimum(d2, d)); best = np.where(new, h(i, j, 3), best); d1 = np.minimum(d1, d)
    e = np.clip((d2 - d1) / 0.30, 0, 1); return e * e * (3 - 2 * e) * (0.62 + 0.38 * best)

def trunk_skin(M, X, r, mat, damp, w, seg, tile, relief, seed, G):
    """The part of the trunk that one stands beside: a fine grid with bark plates that break the outline, a darker damp foot, a scar where a limb was cut off. relief: (plate width, plate length, depth) in metres."""
    pw, pl, dep = relief; z0, z1 = X[0][2], X[-1][2]; z = [z0]
    while z[-1] < z1 - 0.02: z.append(z[-1] + 0.033 + 0.026 * min(1, max(0, (z[-1] - z0 - 0.5) / 1.6)))
    z[-1] = z1; z = np.array(z); C = np.stack([np.interp(z, X[:, 2], X[:, c]) for c in range(3)], 1); R = np.interp(z, X[:, 2], r); th = np.arange(seg + 1) / seg * 2 * math.pi; Z, TH = np.meshgrid(z, th, indexing="ij"); RR = np.repeat(R[:, None], seg + 1, 1); RR = RR * w(Z, TH, RR); g = 2 * math.pi * float(np.median(R)); u = TH / (2 * math.pi) * g
    lean = 0.35 * pw * np.sin(Z * 2.3 + seed) + 0.25 * pw * np.sin(Z * 6.1 + 2 * seed); h = 0.72 * plates(u + lean, Z, pw, pl, seed, g) + 0.28 * plates(u + lean * 0.5 + 0.3 * pw, Z + 0.4 * pl, pw * 0.55, pl * 0.45, seed + 3, g); fade = np.clip((z1 - Z) / 0.35, 0, 1); RR = RR + dep * (h - 0.75) * fade * np.clip(RR / 0.16, 0.35, 1.0)
    a0 = G.uniform(0, 6.28); zs = z0 + min(1.95, (z1 - z0) * 0.62); da = np.angle(np.exp(1j * (TH - a0))) * RR; q = np.hypot(da, Z - zs) / 0.085; RR = RR + 0.030 * np.exp(-((q - 1.0) / 0.42) ** 2) - 0.022 * np.exp(-(q / 0.62) ** 4)          # healed scar: a ring of new bark round a hollow
    V = C[:, None] + np.stack([np.cos(TH), np.sin(TH), 0 * TH], 2) * RR[..., None]; dz = np.gradient(V, axis=0); dt = np.gradient(np.concatenate([V[:, -2:-1], V, V[:, 1:2]], 1), axis=1)[:, 1:-1]; N = unit(np.cross(dt, dz)); N[:, -1] = N[:, 0]
    circ = 2 * math.pi * R.max(); U = np.repeat((max(1, round(circ / tile[0])) * tile[0] * th / (2 * math.pi))[None], len(z), 0); UV = np.stack([U, Z - z0], 2).reshape(-1, 2); i, j = [x.ravel() for x in np.meshgrid(np.arange(len(z) - 1), np.arange(seg), indexing="ij")]; k = lambda a, b: a * (seg + 1) + b; F = np.stack([k(i, j), k(i, j + 1), k(i + 1, j + 1), k(i + 1, j)], 1); NN = N.reshape(-1, 3)
    wet = z[i] - z0 < 0.36 + 0.10 * np.sin(th[j] * 3 + seed) + 0.07 * np.sin(th[j] * 7 + 1) + 0.08 * (np.sin(j * 91.7 + i * 47.3) * 0.5 + 0.5)
    M.add(V.reshape(-1, 3), F[~wet], UV[F[~wet]], NN[F[~wet]], mat); M.add(np.zeros((0, 3)), F[wet] - V.shape[0] * V.shape[1], UV[F[wet]], NN[F[wet]], damp or mat)

def roots(M, G, r0, mat, n, tile, reach=(0.45, 1.0), z0=0.0):
    """Ridges that run from the trunk into the lawn: thick and high at the trunk, bent, sinking into the ground."""
    a = G.uniform(0, 6.28)
    for i in range(n):
        a += 2 * math.pi / n * G.uniform(0.72, 1.28); L = r0 * 1.1 + G.uniform(*reach); q = np.linspace(0, 1, 8); b = a + G.uniform(-0.45, 0.45) * q ** 1.5 + 0.10 * np.sin(q * 7 + i); d = r0 * 0.55 + (L - r0 * 0.55) * q; rr = r0 * G.uniform(0.40, 0.56) * (1 - 0.74 * q ** 0.7); z = z0 + 0.20 * r0 / 0.26 * (1 - q) ** 3.0 - rr * (0.20 + 0.95 * q ** 0.9); tube(M, np.stack([np.cos(b) * d, np.sin(b) * d, z], 1), rr, mat, 9, tile, wobble=lambda zz, th, r: 1 + 0.10 * np.sin(th * 3 + zz * 19 + i) + 0.07 * np.sin(th * 5 - zz * 41))

def bark(M, B, mat, twig_mat=None, least=0.006, tile=(1.0, 1.0), sides=((0.15, 14), (0.08, 10), (0.04, 7), (0.018, 5), (0.0, 3)), flare=0.0, thin=0.5, G=None, lod=0, relief=None, damp=None):
    """Tubes for all branches of the skeleton. flare: how much the trunk widens in the ground. relief: bark plates on the lowest 2.6 m (see trunk_skin), only lod 0."""
    ph = G.uniform(0, 6.28, 3) if G is not None else (0, 0, 0)
    for c in B.chains(least):
        X, r = B.X[c], B.r[c].copy(); q = B.parent[c[0]] < 0
        if len(c) > 1 and not q: r[0] = min(r[0], r[1] * 1.25)
        collar = not q and lod == 0 and len(X) > 2 and r[1] > 0.016
        r[-1] *= thin; cut = np.nonzero(r < least * 0.8)[0]
        if len(cut) and cut[0] > 1 and lod: X, r = X[:cut[0] + 1], r[:cut[0] + 1]
        s = next(k for lim, k in sides if r[:2].max() >= lim); s = max(3, s - 2 * lod)
        st = 1 + (r.max() < 0.05) + (r.max() < 0.018) + lod
        if st > 1: keep = np.unique(np.concatenate([[0], np.arange(1, len(X), st), [len(X) - 1]])); X, r = X[keep], r[keep]
        w = None
        if collar:          # the swollen ring where a limb leaves the trunk
            v = X[1] - X[0]; l = np.linalg.norm(v); rp = B.r[B.parent[c[0]]]; at = np.array([0.0, 0.75, 1.15, 1.8]) * min(rp, l * 0.45) / max(l, 1e-6); at = np.append(at[at < 0.93], 1.0); f = np.interp(at * l, [0, rp * 0.75, rp * 1.15, rp * 1.8, 9], [1.45, 1.45, 1.30, 1.06, 1.0]); X = np.concatenate([X[0] + v * at[:, None], X[2:]]); r = np.concatenate([r[1] * f, r[2:]])
        if q and flare and lod == 0 and len(X) > 3 and not relief:          # finer rings where the roots spread
            zz = np.arange(len(X)); f = np.unique(np.concatenate([np.arange(0, 3.01, 0.25), zz.astype(float)])); X = np.stack([np.interp(f, zz, X[:, c_]) for c_ in range(3)], 1); r = np.interp(f, zz, r); s += 8 if r.max() > 0.12 else 2
        if q and flare:
            z0 = X[0][2]; w = lambda z, a, rr: 1 + flare * np.exp(-(z - z0) / 0.34) * (0.50 + 1.2 * (0.5 + 0.5 * np.cos(a * 5 + ph[0] + 0.7 * np.sin(a + ph[1]))) ** 2.2 * (0.7 + 0.3 * np.sin(a * 2 + ph[1]))) + 0.045 * np.sin(a * 3 + z * 0.9 + ph[1]) * np.exp(-(z - z0) / 1.6) + 0.035 * np.sin(a * 2 + z * 1.7 + ph[2]) + 0.02 * np.sin(a * 5 - z * 3.1)
        if q and relief and lod == 0:
            t = int(np.searchsorted(X[:, 2], X[0][2] + 2.75)); t = min(max(t, 2), len(X) - 2); trunk_skin(M, X[:t + 1], r[:t + 1], mat, damp, w, relief[3], tile, relief[:3], ph[0], rng("scar", len(B.X))); X, r = X[t:], r[t:]
        tube(M, X, r, mat if (twig_mat is None or r.max() > 0.03) else twig_mat, s, tile, w, v0=0.37 * (c[0] % 17))

def suckers(M, G, B, mat, leaf, n, z0, z1, L=(0.18, 0.40), size=0.30):
    """Leafy shoots out of the bark of an old trunk, with leaves from their middle on."""
    t = np.nonzero((B.X[:, 2] > z0) & (B.X[:, 2] < z1) & (B.root == B.root[0]) & (B.r > 0.05))[0]
    for _ in range(n if len(t) else 0):
        i = G.choice(t); a = G.uniform(0, 6.28); o = np.array([math.cos(a), math.sin(a), 0]); l = G.uniform(*L); d = unit(o + UP * G.uniform(0.3, 0.9)); X = [B.X[i] + o * B.r[i] * 0.8]
        for _k in range(4): d = unit(d + UP * 0.12 + G.normal(0, 0.10, 3)); X.append(X[-1] + d * l / 4)
        tube(M, X, [0.009, 0.0055, 0.0042, 0.0034, 0.0022], mat, 5); X = np.array(X); k = 4; q = G.uniform(0.45, 0.95, k); p = np.stack([np.interp(q * 4, np.arange(5), X[:, c]) for c in range(3)], 1); td = unit(np.tile(d, (k, 1)) + G.normal(0, 0.5, (k, 3))); cards(M, p - td * 0.03, td, unit(UP + G.normal(0, 0.4, (k, 3)) + o * 0.3), size * G.uniform(0.7, 1.0, k), G.integers(0, 8, k), leaf, G.uniform(0.14, 0.28, k), G.uniform(0.05, 0.25, k), o + UP * 0.4, 0.4)

def deadwood(M, G, B, mat, n, z0, z1, L=(0.25, 0.85), r=(0.006, 0.014), fork=0.7):
    """Leafless twigs and stubs at the trunk below the crown: grey, bent, some broken off."""
    t = np.nonzero((B.X[:, 2] > z0) & (B.X[:, 2] < z1) & (B.root == B.root[0]))[0]
    if not len(t): return
    for _ in range(n):
        p = B.X[G.choice(t)] + 0; a = G.uniform(0, 6.28); o = np.array([math.cos(a), math.sin(a), 0]); l, r0 = G.uniform(*L), G.uniform(*r); d = unit(o + UP * G.uniform(-0.1, 0.6)); X = [p]; k = 5
        for i in range(k): d = unit(d + G.normal(0, 0.16, 3) - UP * 0.05); X.append(X[-1] + d * l / k)
        tube(M, X, np.linspace(r0, r0 * G.uniform(0.2, 0.55), k + 1), mat, 5)
        if G.random() < fork: q = X[3]; e = unit(d + np.cross(d, UP) * G.choice([-1, 1]) * 0.9 + G.normal(0, 0.2, 3)); tube(M, [q, q + e * l * 0.16, q + e * l * 0.34 + UP * 0.02], [r0 * 0.5, r0 * 0.36, r0 * 0.15], mat, 4)

def blobs(G, n, c, R, fill=(0.62, 0.86), size=(0.17, 0.25), low=-0.55, skip=0.12, squash=0.85):
    """Leaf masses that make up a crown: evenly spread over an ellipsoid (centre c, half axes R), jittered, a few left out. Returns centres and radii."""
    k = np.arange(n) + 0.5; z = 1 - (1 - low) * k / n; th = math.pi * (1 + 5 ** 0.5) * k + G.uniform(0, 6.28); q = np.sqrt(np.maximum(1 - z * z, 0)); D = np.stack([np.cos(th) * q, np.sin(th) * q, z], 1); D = unit(D + G.normal(0, 0.16, D.shape))
    keep = G.random(n) > skip; D = D[keep]; f = G.uniform(*fill, len(D))[:, None]; R = np.asarray(R, float); return np.asarray(c) + D * f * R, G.uniform(*size, len(D)) * 2 * R.min() * np.array([1.0])

def fill(G, C, r, per, squash=0.85, shell=0.45):
    """Points inside the leaf masses, more of them near the surface."""
    i = np.repeat(np.arange(len(C)), per); d = unit(G.normal(0, 1, (len(i), 3))); q = (shell + (1 - shell) * G.random(len(i))) ** 0.7; return C[i] + d * (q * r[i])[:, None] * np.array([1, 1, squash]), i

def depth_of(p, c, cell=0.55, steps=5, weight=1.0):
    """How many leaf cards lie outwards and above each card (optical depth), from a coarse grid."""
    lo = p.min(0) - cell; g = np.floor((p - lo) / cell).astype(int); s = g.max(0) + 2; H = np.zeros(s); np.add.at(H, tuple(g.T), weight); d = unit(unit(p - c) + UP * 0.9); t = np.zeros(len(p))
    for k in range(1, steps + 1): q = np.floor((p + d * cell * k - lo) / cell).astype(int); ok = ((q >= 0) & (q < s)).all(1); t[ok] += H[tuple(q[ok].T)]
    return t

def leaves(M, B, G, count, size, mat, centre, C=None, leaf_r=0.02, bough=False, up=0.75, out=0.55, wild=0.5, along=0.6, fold=(0.10, 0.24), droop=(0.02, 0.22), mix=0.42, floor=None, dark=(0.35, 0.72), prune=0.92, cell=0.55, ends=2.6, special=None, cross=1):
    """cross: that many cards on every place, turned round the twig against each other, so that no view meets a single flat sheet. Hangs `count` cards on the thin branches. dark: quantiles of the optical depth where the middle and the shade cells begin."""
    ok = np.nonzero((B.r < leaf_r) & (B.parent >= 0))[0]; w = np.where(B.kids[ok] == 0, ends, 1.0); L = np.linalg.norm(B.X[ok] - B.X[B.parent[ok]], axis=1); w = w * L; m = int(count / max(prune, 1e-3)) // cross; i = ok[G.choice(len(ok), m, p=w / w.sum())]
    a, b = B.X[B.parent[i]], B.X[i]; f = G.random(m)[:, None]; f = np.where((B.kids[i] == 0)[:, None], 0.35 + 0.65 * f, f); p = a + (b - a) * f; o = unit(p - centre)
    if C is not None: near = np.linalg.norm(p[:, None] - C[None], axis=2).argmin(1); o = unit(unit(p - C[near]) + 0.6 * o)
    t = unit(unit(b - a) * along + G.normal(0, 0.55, (m, 3)) + o * 0.35 + UP * 0.05); n = unit(UP * up + o * out + G.normal(0, wild, (m, 3)))
    if cross > 1:
        n = unit(n - t * (n * t).sum(1, keepdims=True)); s = np.cross(t, n); P_, T_, N_, O_ = [p], [t], [n], [o]
        for k in range(1, cross): g = (math.pi * k / cross + G.normal(0, 0.28, m))[:, None]; g = np.where(G.random((m, 1)) < 0.5, g, -g); P_.append(p + t * G.uniform(-0.04, 0.04, (m, 1))); T_.append(unit(t + G.normal(0, 0.38, (m, 3)))); N_.append(n * np.cos(g) + s * np.sin(g) + UP * 0.25); O_.append(o)
        p, t, n, o = [np.concatenate(x) for x in (P_, T_, N_, O_)]; m = len(p)
    d = depth_of(p, centre, cell); q = d.argsort().argsort() / m; keep = q < prune
    if floor is not None: keep &= p[:, 2] > floor
    p, t, n, o, q = p[keep], t[keep], n[keep], o[keep], q[keep] / prune; m = len(p); r = G.random(m)
    if bough: ce = np.where(q < dark[0], 12 + (r * 2).astype(int), np.where(q < dark[1], 14, 15))
    else: ce = np.where(q < dark[0], (r * 8).astype(int), np.where(q < dark[1], np.where(r < 0.5, (r * 16).astype(int), 8 + (r * 4).astype(int) - 2), 10 + (r * 2).astype(int)))
    if special is not None: ce = special(ce, q, p, r)
    a = size * G.uniform(0.78, 1.22, m); B.sprays = (p, t, n, a, q)          # for flowers that sit on the sprays
    cards(M, p - t * 0.02, t, n, a, ce, mat, G.uniform(*fold, m), G.uniform(*droop, m), o, mix, G.random(m) < 0.5); return p, q

def trunk_line(G, h, lean=0.03, step=0.24, wave=0.05, z0=-0.12, at=(0, 0)):
    k = max(3, int((h - z0) / step)); z = np.linspace(z0, h, k + 1); a, b = G.uniform(0, 6.28, 2); s = (z - z0) / (h - z0); g = lean * h * s ** 1.4; return np.stack([at[0] + np.cos(a) * g + wave * np.sin(z * 1.1 + b) * s, at[1] + np.sin(a) * g + wave * np.cos(z * 0.9 + b) * s, z], 1)

def agree(V, F, UV, N):
    """Turns round every face whose winding looks away from its normals: seen from the light side it would count as a back face and be lit from below."""
    P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) if F.shape[1] == 3 else np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); k = (n * N.mean(1)).sum(1) < 0; F, UV, N = F.copy(), UV.copy(), N.copy(); F[k], UV[k], N[k] = F[k][:, ::-1], UV[k][:, ::-1], N[k][:, ::-1]; return F, UV, N

NARROW = [[0, 0.05], [0.05, 0.22], [0.16, 0.52], [0.34, 0.80], [0.52, 0.92], [0.70, 0.78], [0.84, 0.50], [0.94, 0.20], [1, 0.01]]          # narrow leaf, widest in the middle: olive, sage, daisy
def small_leaves(M, foot, d, up, L, W, G, top, low=None, outline=NARROW, cell=7, droop=(0.05, 0.5), cup=0.16, v=(0.0, 0.16, 0.50, 0.82, 1.0)):
    """Many small stiff leaves at once, each a real sheet with a fold along the midrib and a second sheet as its paler underside. foot, d, up (k,3), L, W (k). cell: of the 4 x 2 atlas house.png (green_house_leaf and what extends it)."""
    k = len(foot); v = np.array(v); T = np.array(outline, float); w = np.interp(v, T[:, 0], T[:, 1]); u = np.array([-1.0, 0.0, 1.0]); d = unit(d); n = unit(up - d * (up * d).sum(1, keepdims=True)); s = np.cross(d, n)
    a = (G.uniform(*droop, k)[:, None] * v)[..., None]; di = d[:, None] * np.cos(a) - n[:, None] * np.sin(a); no = n[:, None] * np.cos(a) + d[:, None] * np.sin(a); C = foot[:, None] + np.cumsum(di * (np.diff(v, prepend=0.0)[None] * L[:, None])[..., None], 1)
    hw = (w[None] * W[:, None] / 2)[..., None]; P = C[:, :, None] + s[:, None, None] * (hw * u)[..., None] + no[:, :, None] * (hw * np.abs(u) * 2 * cup)[..., None]; N = unit(no[:, :, None] - s[:, None, None] * (np.sign(u) * 2 * cup)[None, None, :, None])
    c, r = cell % 4, cell // 4; UV = np.stack([np.broadcast_to((c + 0.5 + u[None] * w[:, None] * 0.47) / 4, (len(v), 3)), np.broadcast_to(1 - (r + 1) / 2 + v[:, None] * 0.94 / 2, (len(v), 3))], 2)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(len(v) - 1), np.arange(2), indexing="ij")]; q = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], 1); F = (q[None] + (np.arange(k) * len(v) * 3)[:, None, None]).reshape(-1, 4); uv, Nf = np.tile(UV.reshape(-1, 2), (k, 1)), N.reshape(-1, 3)
    M.add(P.reshape(-1, 3), F, uv[F], Nf[F], top)
    if low: B = F[:, ::-1]; M.add((P - no[:, :, None] * 0.0004).reshape(-1, 3), B, uv[B], -Nf[B], low)
