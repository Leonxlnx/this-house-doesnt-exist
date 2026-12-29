"""Shapes of the pack food as plain numpy arrays, no bpy: so sizes, closed skins and resting poses can be tested without Blender (cook/tools_b/produce_check.py).
Metres, z up. Triangles only. Every skin is closed and shares its points across the seam of the picture (uv belongs to the corners), therefore knife() can cut it anywhere and close it with a cut face.
globe(fn) = skin over (angle, height) from a lower to an upper pole. knife() = one cut. rest() = the pose in which a thing really lies.
"""
import json, math, os
import numpy as np
from produce_atlas import DISC, PATCH, cell
TAU = 2 * math.pi
_HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ noise
def _hash(i, j, k, s):
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 1440662683 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF * 2 - 1

def noise(p, f=1.0, seed=0):
    """Smooth value noise -1..1 for points (..., 3), f in 1/m."""
    p = np.asarray(p, float); q = p.reshape(-1, 3) * np.asarray(f, float) + 57.3; i = np.floor(q); t = q - i; t = t * t * t * (t * (t * 6 - 15) + 10); i = i.astype(np.int64); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): out = out + (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2]) * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)
    return out.reshape(p.shape[:-1])

def fbm(p, f, octaves=4, seed=0, gain=0.5):
    out = 0; a = 1.0; n = 0; p = np.asarray(p, float); turn = np.isscalar(f)          # every octave is turned, so the lattice of the noise does not show
    for o in range(octaves): out = out + a * noise(p @ _TURN[o % 4] if turn else p, np.asarray(f, float) * 2 ** o, seed + o * 7); n += a; a *= gain
    return out / n

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def bump(x, m, w): return np.exp(-(((np.asarray(x, float) - m) / w) ** 2))
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def rot(axis, deg):
    """Rotation matrix about x, y, z or a vector, for column vectors."""
    a = unit({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K

_TURN = [rot((1, 0.3, 0.2), 33), rot((0.2, 1, 0.5), 51), rot((0.4, 0.2, 1), 27), rot((1, 1, 0.3), 74)]

# ------------------------------------------------------------------ mesh
class Mesh:
    """V (n, 3), F (m, 3) counter-clockwise from outside, UV (m, 3, 2) of the atlas, MI (m,) numbers into mats (material names). marks: points that move along (middle and half axes of the uncut thing)."""
    marks = np.zeros((0, 3)); pole = 2
    def __init__(s, V, F, UV, mat):
        s.V = np.asarray(V, float).reshape(-1, 3); s.F = np.asarray(F, int).reshape(-1, 3); s.UV = np.asarray(UV, float).reshape(-1, 3, 2); s.mats = [mat] if isinstance(mat, str) else list(mat); s.MI = np.zeros(len(s.F), int)
    def copy(s): m = Mesh(s.V.copy(), s.F.copy(), s.UV.copy(), s.mats); m.MI = s.MI.copy(); m.marks = s.marks.copy(); m.pole = s.pole; return m
    def slot(s, mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)
    def turn(s, R): R = np.asarray(R, float); s.V = s.V @ R.T; s.marks = s.marks @ R.T; return s
    def move(s, x=0, y=0, z=0): s.V = s.V + np.array([x, y, z], float); s.marks = s.marks + np.array([x, y, z], float); return s
    def scale(s, k):
        k = np.asarray(k, float) * np.ones(3); s.V = s.V * k; s.marks = s.marks * k
        if np.prod(k) < 0: s.F = s.F[:, ::-1]; s.UV = s.UV[:, ::-1]
        return s
    def bend(s, fn): s.V = np.asarray(fn(s.V), float); return s
    def box(s): return s.V.min(0), s.V.max(0)
    def size(s): a, b = s.box(); return b - a
    def _six(s): a, b, c = (s.V[s.F[:, i]] for i in range(3)); return np.einsum("ij,ij->i", a, np.cross(b, c)) / 6, (a + b + c) / 4
    def volume(s): return float(s._six()[0].sum())
    def com(s): v, c = s._six(); t = v.sum(); return (v[:, None] * c).sum(0) / t if abs(t) > 1e-12 else s.V.mean(0)
    def edges(s):
        """How many edges are open, and how many are used twice in the same direction (faces that look the wrong way)."""
        e = np.concatenate([s.F[:, [0, 1]], s.F[:, [1, 2]], s.F[:, [2, 0]]]); n = len(s.V) + 1; k = e[:, 0] * n + e[:, 1]; b = e[:, 1] * n + e[:, 0]; u, c = np.unique(k, return_counts=True); return int((~np.isin(k, b)).sum()), int((c > 1).sum())
    def drop(s): """Lowest point to z = 0, middle of the footprint to the origin."""; a, b = s.box(); return s.move(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])
    def floor(s): """Only the height."""; return s.move(z=-s.box()[0][2])
    def add(s, o):
        n = len(s.V); mi = np.array([s.slot(m) for m in o.mats])[o.MI] if len(o.F) else o.MI; s.V = np.concatenate([s.V, o.V]); s.F = np.concatenate([s.F, o.F + n]); s.UV = np.concatenate([s.UV, o.UV]); s.MI = np.concatenate([s.MI, mi]); return s

def join(*parts):
    L = [p for q in parts for p in (q if isinstance(q, (list, tuple)) else [q]) if p is not None]; m = L[0].copy()
    for o in L[1:]: m.add(o)
    return m

def to_cell(uv, name):
    """0..1 -> place in the atlas."""
    m, u0, v0, u1, v1 = cell(name); uv = np.clip(np.asarray(uv, float), 0, 1); return np.stack([u0 + uv[..., 0] * (u1 - u0), v0 + uv[..., 1] * (v1 - v0)], -1), m

def patch(P, name, at=(0.0, 0.0), size=None):
    """Flat patch of a picture in real size: P (..., 2) metres. at = where in the patch the origin lies (metres). What goes over the edge is reflected, so nothing runs into the neighbour."""
    w, h = size if size is not None else PATCH.get(name, (0.08, 0.08)); q = (np.asarray(P, float) + at) / (w, h); q = np.abs((q + 1) % 2 - 1); return to_cell(q, name)

# ------------------------------------------------------------------ skins
def heights(ts): return np.arange(1, ts) / ts if np.isscalar(ts) else np.asarray(ts, float)
def globe(fn, nu, ts, name, axis="z", th=None):
    """fn(angle, t) -> points, t from 0 (lower pole) to 1 (upper pole). ts: heights of the rings without the poles, or their number. u goes round, v = t.
    axis 'z': angle counter-clockwise seen from above. axis 'x': poles on -x and +x, angle from +y to +z."""
    # th: angles of the columns, one list or one per ring (rings, columns), rising from 0 to below 2 pi: dense where the form needs it, the picture stays where it is
    ts = heights(ts); nr = len(ts); th = np.arange(nu) / nu * TAU if th is None else np.asarray(th, float); nu = th.shape[-1]; A = np.broadcast_to(th, (nr, nu)); T = np.broadcast_to(ts[:, None], (nr, nu)); UU = np.concatenate([A / TAU, np.ones((nr, 1))], 1)
    P = np.asarray(fn(A, T), float).reshape(-1, 3); z = np.zeros(1)
    V = np.concatenate([P, np.asarray(fn(z, z), float).reshape(1, 3), np.asarray(fn(z, z + 1), float).reshape(1, 3)]); lo, hi = nr * nu, nr * nu + 1; i = np.arange(nu); j = (i + 1) % nu; F, UV = [], []
    um = lambda k: (UU[k, i] + UU[k, i + 1]) / 2; pack = lambda *c: np.stack([np.stack([np.broadcast_to(a, nu), np.broadcast_to(b, nu)], 1) for a, b in c], 1)
    F.append(np.stack([np.full(nu, lo), j, i], 1)); UV.append(pack((um(0), 0.0), (UU[0, i + 1], ts[0]), (UU[0, i], ts[0])))
    for k in range(nr - 1):
        a, b = k * nu, (k + 1) * nu; F.append(np.stack([a + i, a + j, b + j], 1)); UV.append(pack((UU[k, i], ts[k]), (UU[k, i + 1], ts[k]), (UU[k + 1, i + 1], ts[k + 1]))); F.append(np.stack([a + i, b + j, b + i], 1)); UV.append(pack((UU[k, i], ts[k]), (UU[k + 1, i + 1], ts[k + 1]), (UU[k + 1, i], ts[k + 1])))
    a = (nr - 1) * nu; F.append(np.stack([a + i, a + j, np.full(nu, hi)], 1)); UV.append(pack((UU[-1, i], ts[-1]), (UU[-1, i + 1], ts[-1]), (um(-1), 1.0)))
    F, UV = np.concatenate(F), np.concatenate(UV)
    uv, m = to_cell(UV, name); return Mesh(V, F, uv, m)

def tube(path, r, n, name, u=(0, 1), v=(0, 1), caps=None, flat=1.0, up=(0, 0, 1)):
    """Round stem along points (k, 3), r = one radius or one per point. Closed at both ends; caps = picture of the ends (default: the same)."""
    P = np.asarray(path, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); T = np.gradient(P, axis=0); T = unit(T); a = np.asarray(up, float)
    if abs(T[0] @ unit(a)) > 0.95: a = np.array([1.0, 0, 0]) if abs(T[0][0]) < 0.9 else np.array([0, 1.0, 0])
    N = np.zeros_like(P); N[0] = unit(a - T[0] * (a @ T[0]))
    for i in range(1, k): q = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = unit(q)
    B = np.cross(T, N); th = np.arange(n) / n * TAU; ring = P[:, None] + (N[:, None] * np.cos(th)[None, :, None] + B[:, None] * np.sin(th)[None, :, None] * flat) * r[:, None, None]
    V = np.concatenate([ring.reshape(-1, 3), P[[0, -1]]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); d = v[0] + (v[1] - v[0]) * d / max(d[-1], 1e-9); i = np.arange(n); j = (i + 1) % n; F, UV = [], []
    uu = lambda q: u[0] + (u[1] - u[0]) * np.asarray(q, float) / n; pk = lambda *c: np.stack([np.stack([np.broadcast_to(x, n), np.broadcast_to(y, n)], 1) for x, y in c], 1)
    for q in range(k - 1): A, C = q * n, (q + 1) * n; F += [np.stack([A + i, A + j, C + j], 1), np.stack([A + i, C + j, C + i], 1)]; UV += [pk((uu(i), d[q]), (uu(i + 1), d[q]), (uu(i + 1), d[q + 1])), pk((uu(i), d[q]), (uu(i + 1), d[q + 1]), (uu(i), d[q + 1]))]
    F, UV = np.concatenate(F), np.concatenate(UV); uv, m = to_cell(UV, name); M = Mesh(V, F, uv, m); L = (k - 1) * n; c, s = np.cos(th) * 0.5 * DISC + 0.5, np.sin(th) * 0.5 * DISC + 0.5; j2 = (i + 1) % n
    E = np.concatenate([np.stack([np.full(n, k * n), j, i], 1), np.stack([np.full(n, k * n + 1), L + i, L + j], 1)]); cu = np.concatenate([pk((0.5, 0.5), (c[j2], s[j2]), (c, s)), pk((0.5, 0.5), (c, s), (c[j2], s[j2]))]); cuv, cm = to_cell(cu, caps or name)
    M.F = np.concatenate([M.F, E]); M.UV = np.concatenate([M.UV, cuv]); M.MI = np.concatenate([M.MI, np.full(len(E), M.slot(cm))]); return M

def block(size, r, step, name, deform=None, at=(0.0, 0.0), sides=None):
    """Rounded box around the origin with a lattice, one closed skin. Pictures lie flat on every side in real size (patch). sides: {'z': name, '-z': ..., 'x': ...} other pictures."""
    h = np.asarray(size, float) / 2; r = min(r, h.min() * 0.95); ax = []
    for i in range(3):
        f = h[i] - r; n = max(1, int(round(2 * f / step))); a = np.linspace(0, math.pi / 4, 3)[1:]; ax.append(np.concatenate([-(f + r * np.tan(a[::-1])), np.linspace(-f, f, n + 1), f + r * np.tan(a)]))
    n = [len(a) for a in ax]; idx = {}; P = []; F = []; UV = []; MI = []; mats = []
    def vert(i, j, k):
        q = (i, j, k)
        if q not in idx: idx[q] = len(P); P.append((ax[0][i], ax[1][j], ax[2][k]))
        return idx[q]
    for d in range(3):
        a, b = [(1, 2), (2, 0), (0, 1)][d]                       # a x b = +d
        for s in (1, -1):
            pic = (sides or {}).get(("" if s > 0 else "-") + "xyz"[d], name)
            for i in range(n[a] - 1):
                for j in range(n[b] - 1):
                    c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; c = c if s > 0 else c[::-1]; ids = []; uv = []
                    for p, q in c: t = [0, 0, 0]; t[d] = n[d] - 1 if s > 0 else 0; t[a] = p; t[b] = q; ids.append(vert(*t)); uv.append((ax[a][p] * s, ax[b][q]) if d != 1 else (ax[b][q] * -s, ax[a][p]))
                    uv, m = patch(np.array(uv) + h.max(), pic, at)
                    if m not in mats: mats.append(m)
                    for t in ((0, 1, 2), (0, 2, 3)): F.append([ids[x] for x in t]); UV.append(uv[list(t)]); MI.append(mats.index(m))
    P = np.array(P); I = np.clip(P, -(h - r), h - r); D = P - I; P = I + unit(D) * r; M = Mesh(P, F, UV, mats); M.MI = np.array(MI)
    if deform is not None: M.V = np.asarray(deform(M.V), float)
    return M

def sheet(G, name, uv=None, sub=(0, 0, 1, 1), both=False):
    """Thin leaf, skin or paper from a grid of points (rows, columns, 3); columns go to the right, rows up, front = right x up. both: a second layer looks the other way (materials that are not two-sided)."""
    G = np.asarray(G, float); J, I = G.shape[:2]; V = G.reshape(-1, 3); j, i = np.meshgrid(np.arange(J - 1), np.arange(I - 1), indexing="ij"); j, i = j.ravel(), i.ravel(); q = lambda a, b: a * I + b
    U = np.stack(np.meshgrid(np.linspace(sub[0], sub[2], I), np.linspace(sub[1], sub[3], J)), -1) if uv is None else np.asarray(uv, float); U = U.reshape(-1, 2)
    F = np.concatenate([np.stack([q(j, i), q(j, i + 1), q(j + 1, i + 1)], 1), np.stack([q(j, i), q(j + 1, i + 1), q(j + 1, i)], 1)]); k, m = to_cell(U[F], name); M = Mesh(V, F, k, m)
    if both: B = M.copy(); B.F = B.F[:, ::-1]; B.UV = B.UV[:, ::-1]; M.add(B)
    return M

# ------------------------------------------------------------------ knife
def knife(m, n, d, face, mode="disc", centre=None, axes=None, radii=None, rim=None, turn=0.0, at=(0.0, 0.0), relief=None):
    """Keeps the part with n.p <= d and closes it with the cut face. face = picture of the cut.
    mode 'disc': the outline of the cut fits the rim of the round picture. 'frame': the picture stays where it is in the fruit (centre, axes = (right, up), radii = half width and height of the whole section), for wedges and halves of halves.
    'patch': real size (bread, cheese), rim = (picture, width) a strip along the outline. Several separate outlines are closed one by one. relief = function of the places in the patch (m) -> depth (m): the face gets hollows (crumb). The result carries `cuts`: per outline (point numbers, number of the middle point, right, up), for shapes that go on from there."""
    n = unit(n); s = m.V @ n - d; s[np.abs(s) < 1e-9] = -1e-9; keep = s < 0; V = list(m.V); new = {}
    if keep.all(): return m.copy()
    def cut(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in new: t = s[k[0]] / (s[k[0]] - s[k[1]]); new[k] = len(V); V.append(m.V[k[0]] + (m.V[k[1]] - m.V[k[0]]) * t)
        return new[k]
    F, UV, MI = [], [], []; follow = {}; c = keep[m.F].sum(1); full = c == 3; F0, U0, M0 = m.F[full], m.UV[full], m.MI[full]
    for f, uv, mi in zip(m.F[(c > 0) & ~full], m.UV[(c > 0) & ~full], m.MI[(c > 0) & ~full]):
        poly = []; out = back = None
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            if keep[a]: poly.append((a, uv[k]))
            if keep[a] != keep[b]:
                t = s[a] / (s[a] - s[b]); x = cut(a, b); poly.append((x, uv[k] + (uv[(k + 1) % 3] - uv[k]) * t))
                if keep[a]: out = x
                else: back = x
        for k in range(1, len(poly) - 1): F.append([poly[0][0], poly[k][0], poly[k + 1][0]]); UV.append([poly[0][1], poly[k][1], poly[k + 1][1]]); MI.append(mi)
        follow[back] = out                                   # the face of the cut runs against the skin
    r = Mesh(np.array(V), np.concatenate([F0, np.array(F, int).reshape(-1, 3)]), np.concatenate([U0, np.array(UV, float).reshape(-1, 3, 2)]), m.mats); r.MI = np.concatenate([M0, np.array(MI, int)]); r.marks = m.marks.copy()
    r.cuts = []; loops = []; left = dict(follow)
    while left:
        a, b = left.popitem(); L = [a]
        while b != a and b in left: L.append(b); b = left.pop(b)
        if len(L) > 2: loops.append(L)
    e1 = unit(axes[0]) if axes is not None else unit(np.cross((0, 0, 1) if abs(n[2]) < 0.9 else (0, 1, 0), n)); e2 = unit(axes[1]) if axes is not None else np.cross(n, e1)
    if turn: R = rot(n, turn); e1, e2 = R @ e1, R @ e2
    flat = lambda q: np.stack([q @ e1, q @ e2], -1); area = lambda Q: 0.5 * float(np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - Q[:, 1] * np.roll(Q[:, 0], -1))) * (1 if np.dot(np.cross(e1, e2), n) > 0 else -1)
    for L in loops:
        Q = flat(r.V[L]); k = len(L); A = area(Q)
        if abs(A) < 1e-9: continue
        x, y = Q[:, 0], Q[:, 1]; w = x * np.roll(y, -1) - np.roll(x, -1) * y; g = np.array([((x + np.roll(x, -1)) * w).sum(), ((y + np.roll(y, -1)) * w).sum()]) / (3 * w.sum()); mid = r.V[L].mean(0); mid = mid + e1 * (g[0] - mid @ e1) + e2 * (g[1] - mid @ e2)
        start = len(r.V); pts = [mid]; tri, tu = [], []; ring = list(L); inner = None
        if mode == "patch" and rim:                          # strip of crust between the outline and a line `width` further in
            name, wd = rim; D = r.V[L] - mid; l = np.linalg.norm(D, axis=1); I = mid + D * np.maximum(0.2, 1 - wd / np.maximum(l, 1e-9))[:, None]; r.V = np.concatenate([r.V, I]); inner = [start + i for i in range(k)]; start += k
            acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1))]); st, sm = [], []
            for i in range(k):
                j = (i + 1) % k; quad = [(L[i], acc[i], 1), (L[j], acc[i + 1], 1), (inner[j], acc[i + 1], 0), (inner[i], acc[i], 0)]
                for t in ((0, 1, 2), (0, 2, 3)): st.append([quad[q][0] for q in t]); sm.append([(quad[q][1], quad[q][2] * PATCH[name][1]) for q in t])
            uv, mat = patch(np.array(sm), name); r.F = np.concatenate([r.F, st]); r.UV = np.concatenate([r.UV, uv]); r.MI = np.concatenate([r.MI, np.full(len(st), r.slot(mat))]); ring = inner
        r.V = np.concatenate([r.V, pts]); RV = r.V[ring]
        if mode == "patch": uvr = flat(RV - mid); uvm = np.zeros(2); wrap = lambda q: patch(q, face, np.array(PATCH[face]) / 2 + at)
        elif mode == "frame":
            o = np.asarray(centre, float); uvr = flat(RV - o) / np.asarray(radii, float); uvm = flat(mid - o) / np.asarray(radii, float); lim = np.maximum(np.linalg.norm(uvr, axis=1, keepdims=True) / 1.0, 1.0); uvr = uvr / lim; wrap = lambda q: to_cell(q * 0.5 * DISC + 0.5, face)
        else: uvr = unit(flat(RV - mid)); uvm = np.zeros(2); wrap = lambda q: to_cell(q * 0.5 * DISC + 0.5, face)
        if relief is not None and mode == "patch":           # rings towards the middle, fewer points further in; the outline itself stays flat
            Pn, Fn, Un = hollow(RV - mid, uvr, relief, n, np.array(PATCH[face]) / 2 + at); base = len(r.V) - 1; r.V = np.concatenate([r.V[:-1], mid + Pn[k:]]); idx = np.concatenate([np.array(ring), np.arange(len(Pn) - k) + base]); uv, mat = wrap(Un); r.F = np.concatenate([r.F, idx[Fn]]); r.UV = np.concatenate([r.UV, uv]); r.MI = np.concatenate([r.MI, np.full(len(Fn), r.slot(mat))]); r.cuts.append((list(ring), len(r.V) - 1, e1, e2)); continue
        for i in range(k): j = (i + 1) % k; tri.append([start, ring[i], ring[j]]); tu.append([uvm, uvr[i], uvr[j]])
        uv, mat = wrap(np.array(tu)); r.F = np.concatenate([r.F, tri]); r.UV = np.concatenate([r.UV, uv]); r.MI = np.concatenate([r.MI, np.full(len(tri), r.slot(mat))]); r.cuts.append((list(ring), start, e1, e2))
    return tidy(r)

def hollow(D, uv, depth, n, at, step=0.0028):
    """Face inside the outline D (k, 3, from the middle) as rings that shrink towards the middle, pushed in by depth(place in the patch). -> points (the outline first), faces, uv in metres per corner."""
    k = len(D); size = np.linalg.norm(D, axis=1); m = max(3, int(np.median(size) / step)); P, U, F = [D], [uv], []; idx = np.arange(k); prev = np.arange(k); nv = k
    for j in range(1, m):
        f = 1 - j / m; L = np.linalg.norm((np.roll(D[idx], -1, 0) - D[idx]) * f, axis=1).mean(); now = idx
        if L < step * 0.62 and len(idx) % 2 == 0 and len(idx) > 12: now = idx[::2]
        u = uv[now] * f; w = min(1.0, j / 2.0); P.append(D[now] * f - n * (depth(u + at) * w)[:, None]); U.append(u); a = prev; b = np.arange(len(now)) + nv; nv += len(now)
        if len(a) == len(b): q = np.roll(a, -1); r = np.roll(b, -1); F += [np.stack([a, q, r], 1), np.stack([a, r, b], 1)]
        else: a0, a1, a2 = a[::2], a[1::2], np.roll(a[::2], -1); r = np.roll(b, -1); F += [np.stack([a0, a1, b], 1), np.stack([a1, r, b], 1), np.stack([a1, a2, r], 1)]
        prev, idx = b, now
    P.append((-n * depth(np.zeros((1, 2)) + at)[:, None])); U.append(np.zeros((1, 2))); F.append(np.stack([prev, np.roll(prev, -1), np.full(len(prev), nv)], 1)); F = np.concatenate(F); U = np.concatenate(U); return np.concatenate(P), F, U[F]
_CRUMB = None
def crumb_depth(q, most=0.0040):
    """Depth (m) of the large holes at places of the patch "crumb" (m from its lower left corner), the same ones as in the picture."""
    global _CRUMB
    if _CRUMB is None:
        with open(os.path.join(_HERE, "_data", "crumb.json"), encoding="utf-8") as f: d = json.load(f)
        _CRUMB = (np.array(d["d"], float).reshape(d["n"], d["n"]) * 0.00005, d["n"], d["span"])
    D, n, span = _CRUMB; w, h = PATCH["crumb"]; q = np.asarray(q, float) / (w, h); q = np.abs((q + 1) % 2 - 1); x = np.clip(q[:, 0] / span * n - 0.5, 0, n - 1.001); y = np.clip((1 - q[:, 1]) / span * n - 0.5, 0, n - 1.001); i, j = x.astype(int), y.astype(int); a, b = x - i, y - j
    return np.minimum((D[j, i] * (1 - a) + D[j, i + 1] * a) * (1 - b) + (D[j + 1, i] * (1 - a) + D[j + 1, i + 1] * a) * b, most)

def tidy(m):
    """Leaves out points nobody uses and faces without area."""
    a, b, c = (m.V[m.F[:, i]] for i in range(3)); ok = (m.F[:, 0] != m.F[:, 1]) & (m.F[:, 1] != m.F[:, 2]) & (m.F[:, 2] != m.F[:, 0]); m.F, m.UV, m.MI = m.F[ok], m.UV[ok], m.MI[ok]; del a, b, c
    used = np.unique(m.F); k = np.full(len(m.V), -1); k[used] = np.arange(len(used)); m.V = m.V[used]; m.F = k[m.F]
    if getattr(m, "cuts", None): m.cuts = [([int(k[i]) for i in L], int(k[c]), x, y) for L, c, x, y in m.cuts]
    return m

# ------------------------------------------------------------------ how things lie
def rest(m, start=None, steps=700):
    """Turns the thing (from the pose `start`, a matrix) to the nearest pose in which it lies still: the lowest height of the centre of mass around there. Then the lowest point goes to z = 0 and the footprint to the origin."""
    if start is not None: m.turn(start)
    c = m.com(); q = m.V - c; d = np.array([0, 0, -1.0]); best = (9e9, d)
    for i in range(steps):
        h = q @ d; k = int(h.argmax()); best = min(best, (h[k], d), key=lambda x: x[0]); g = q[k] - d * h[k]; l = np.linalg.norm(g)
        if l < 1e-7: break
        d = unit(d - g / l * math.radians(4.0) * (1 - i / steps) ** 2.2)
    d = best[1]; a = np.array([0, 0, -1.0]); v = np.cross(d, a); s = np.linalg.norm(v)
    if s > 1e-9: m.turn(rot(v / s, math.degrees(math.atan2(s, d @ a))))
    return m.drop()

def wobble(m):
    """How far the centre of mass stands above its lowest resting height nearby, in mm: 0 = lies still. For the check."""
    c = m.com(); q = m.V - c; h0 = (q @ np.array([0, 0, -1.0])).max(); w = 0.0
    for a in np.arange(12) / 12 * TAU: w = max(w, h0 - (q @ unit([math.sin(0.03) * math.cos(a), math.sin(0.03) * math.sin(a), -math.cos(0.03)])).max())
    return w * 1000

# ------------------------------------------------------------------ scans
_S = None
SCAN = {"apple": ("apple", 0.082), "apple_green": ("apple", 0.078), "lemon": ("lemon", 0.088), "lime": ("lime", 0.060), "avocado": ("avocado", 0.105), "kiwi": ("kiwi", 0.068), "onion": ("onion", 0.096), "onion_red": ("onion", 0.086), "ginger": ("ginger", 0.118), "pomegranate": ("pomegranate", 0.098), "sweet_potato": ("sweet_potato", 0.165),
        "croissant": ("croissant", 0.150), "bun_a": ("bun_a", 0.108), "bun_b": ("bun_b", 0.106), "banana_bunch": ("banana_bunch", 0.225), "banana_a": ("banana_a", 0.185), "banana_b": ("banana_b", 0.190), "banana_c": ("banana_c", 0.196)}          # longest side of the real thing
PIC = {"bun_a": "bun", "bun_b": "bun", "banana_bunch": "banana", "banana_a": "banana", "banana_b": "banana", "banana_c": "banana"}

def scan(kind, k=1.0, stretch=(1, 1, 1)):
    """A scanned fruit in the pose of the scan (stem up), centre of its box at the origin, longest side as in SCAN times k."""
    global _S
    if _S is None:
        with open(os.path.join(_HERE, "_data", "scans.json"), encoding="utf-8") as f: _S = json.load(f)
    src, size = SCAN[kind]; d = _S[src]; V = np.array(d["p"], float).reshape(-1, 3); a, b = V.min(0), V.max(0); V = (V - (a + b) / 2) * (size * k / (b - a).max()) * np.asarray(stretch, float)
    uv, m = to_cell(np.array(d["uv"], float).reshape(-1, 3, 2), PIC.get(kind, kind)); return Mesh(V, np.array(d["f"], int).reshape(-1, 3), uv, m)

# ------------------------------------------------------------------ drawn fruit and vegetables: form functions, also used by the pictures
ORANGE_T = np.concatenate([np.linspace(1 / 22, 0.93, 19), [0.955, 0.970, 0.9775, 0.986]])          # rings close together around the button of the stem
def f_orange(A, T, R=0.0385):
    """The button where the stem was (6 mm) stands 0.6 mm up in a small dip."""
    p = math.pi * T; r = R * (1 - 0.050 * bump(p, math.pi, 0.24) - 0.07 * bump(p, 0, 0.11) + 0.016 * bump(p, 0.24, 0.09) + 0.016 * smooth(0.088, 0.066, math.pi - p)); r = r * (1 + 0.012 * np.cos(2 * A + 1) * np.sin(p) + 0.008 * np.cos(3 * A) * np.sin(p) ** 2); return np.stack([r * np.sin(p) * np.cos(A), r * np.sin(p) * np.sin(A), -0.965 * r * np.cos(p)], -1)

def f_tomato(A, T, R=0.0335, ribs=5, seed=0):
    p = math.pi * T; top = smooth(0.52, 0.95, T); rib = 0.5 + 0.5 * np.cos(ribs * A + seed); q = np.sin(p) ** 0.90 * (1 - 0.055 * (1 - rib) * top * np.sin(p) ** 0.5) * (1 + 0.014 * np.cos(2 * A + seed * 2.1)); z = -0.80 * R * np.cos(p) * (1 - 0.06 * bump(p, 0, 0.5)) - 0.0062 * bump(q * R, 0, 0.0085) * smooth(0.7, 0.9, T) + 0.0010 * bump(p, 0, 0.12); return np.stack([R * q * np.cos(A), R * q * np.sin(A), z], -1)

def f_pepper(A, T, R=0.0415, H=0.092, lobes=4, seed=0):
    p = math.pi * T; q = np.sin(p) ** 0.50; ph = lobes * A / 2 + seed * 1.7; l = np.abs(np.cos(ph)) ** 0.55; w = 1 + 0.055 * np.cos(A + seed) + 0.035 * np.cos(2 * A + seed * 3)
    r = R * q * w * (1 - (0.17 * smooth(0.02, 0.3, T) * (1 - 0.35 * bump(T, 0.62, 0.22)) + 0.10 * (1 - smooth(0.0, 0.25, T))) * (1 - l)) * (1 - 0.16 * (1 - T) ** 1.6)
    z = H * (0.5 - 0.5 * np.cos(p * 0.96 + 0.02 * math.pi)) * (1 + 0.03 * np.cos(A * 2 + seed)); z = z - 0.0165 * bump(r, 0, 0.0145) * smooth(0.6, 0.85, T) + 0.0085 * bump(r, 0, 0.0100) * (1 - smooth(0.15, 0.4, T)) + 0.0035 * l * smooth(0.72, 0.9, T) * np.clip(q, 0, 1) * bump(r, R * 0.6, R * 0.35); return np.stack([r * np.cos(A), r * np.sin(A), z - H / 2], -1)

EYES = {s: [((0.13 + 0.618034 * i + 0.05 * math.sin(i * 7.1 + s)) % 1 * TAU, 0.12 + 0.76 * ((i * 0.754878 + 0.21 * s) % 1)) for i in range(11)] for s in range(6)}
def f_potato(A, T, seed=0, size=(0.112, 0.066, 0.056), rough=1.0):
    """Long axis along x. The eyes sit where the picture of the skin has them."""
    p = math.pi * T; s = np.sin(p) ** 0.86; P = np.stack([-np.cos(p) * size[0] / 2, np.cos(A) * s * size[1] / 2, np.sin(A) * s * size[2] / 2], -1); n = unit(P / np.array(size) ** 2); d = 0.0042 * rough * noise(P + seed, 24, seed) + 0.0016 * rough * noise(P, 62, seed + 3)
    for a, t in EYES[seed % 6]: da = (A - a + math.pi) % TAU - math.pi; d = d - 0.0011 * np.exp(-((da * s * size[1] / 2 / 0.0040) ** 2) - ((T - t) * size[0] / 0.0026) ** 2)
    return P + n * d[..., None]

def f_carrot(A, T, L=0.178, R=0.0142, seed=0):
    """Tip at -x, cut greens at +x."""
    t = np.asarray(T, float); r = np.interp(t, [0, 0.012, 0.05, 0.14, 0.32, 0.60, 0.85, 0.94, 0.975, 0.992, 1.0], [0.0, 0.055, 0.17, 0.33, 0.52, 0.76, 0.96, 1.0, 0.88, 0.50, 0.0]) * R; x = (t - 0.5) * L - 0.0030 * bump(t, 1.0, 0.012); g = 1 + 0.030 * noise(np.stack([x * 1.0, 0 * x, 0 * x + seed], -1), 260, seed) + 0.030 * np.cos(2 * A + seed) + 0.02 * np.cos(3 * A + seed + t * 5)
    y0 = 0.0050 * np.sin(math.pi * t * 1.1 + seed) * (1 + 0.3 * math.sin(seed * 5)); z0 = 0.0018 * np.cos(math.pi * t * 1.7 + seed * 2); return np.stack([x, y0 + r * g * np.cos(A), z0 + r * g * np.sin(A)], -1)

def f_garlic(A, T, R=0.0275, seed=0):
    t = np.asarray(T, float); q = np.interp(t, [0, 0.02, 0.05, 0.10, 0.20, 0.34, 0.48, 0.62, 0.74, 0.84, 0.93, 0.985, 1.0], [0, 0.20, 0.33, 0.62, 0.92, 1.0, 0.90, 0.63, 0.34, 0.20, 0.155, 0.15, 0.0]); z = np.interp(t, [0, 0.05, 0.10, 0.20, 0.34, 0.48, 0.62, 0.74, 0.84, 0.93, 0.985, 1.0], [0.0022, 0.0012, 0.0002, 0.0052, 0.0150, 0.0245, 0.0325, 0.0385, 0.0450, 0.0530, 0.0590, 0.0585]); B = A + 0.22 * np.sin(2 * A + seed) + 0.12 * np.sin(3 * A + seed * 2); l = np.abs(np.cos(4.5 * B + seed)) ** 0.6; w = smooth(0.05, 0.16, t) * (1 - smooth(0.60, 0.80, t)); r = R * q * (1 - 0.135 * (1 - l) * w) * (1 + 0.05 * np.cos(A + seed) * w); lean = smooth(0.6, 1.0, t) * 0.0045; return np.stack([r * np.cos(A) + lean * math.cos(seed * 2.4), r * np.sin(A) + lean * math.sin(seed * 2.4), z], -1)

def f_clove(A, T, L=0.030, seed=0):
    t = np.asarray(T, float); q = np.interp(t, [0, 0.03, 0.12, 0.30, 0.52, 0.75, 0.90, 0.97, 1.0], [0, 0.42, 0.72, 0.98, 1.0, 0.72, 0.34, 0.14, 0.0]); y = np.sin(A) * 0.0076 * q; y = np.where(y > 0, y * 0.62, y); return np.stack([np.cos(A) * 0.0085 * q * (1 + 0.05 * seed), y + 0.0042 * np.sin(math.pi * t) - 0.002, (t - 0.5) * L], -1)

def f_egg(A, T, L=0.0572, D=0.0440):
    """Blunt end down."""
    p = math.pi * T; q = np.sin(p) * (1 + 0.125 * np.cos(p) - 0.018 * np.cos(2 * p)); q = q / 1.0275; return np.stack([D / 2 * q * np.cos(A), D / 2 * q * np.sin(A), -L / 2 * np.cos(p)], -1)

def f_berry(A, T, R=0.0068):
    """Blueberry, 13.6 mm, the little crown on top."""
    p = math.pi * T; q = np.sin(p); star = 0.5 + 0.5 * np.cos(5 * A); z = -0.88 * R * np.cos(p) + 0.0011 * bump(q * R, 0.0027, 0.0009) * (T > 0.5) * (0.4 + 0.6 * star) - 0.0013 * bump(q * R, 0, 0.0018) * (T > 0.5); return np.stack([R * q * np.cos(A), R * q * np.sin(A), z], -1)

# ---- bread. x runs along the loaf, z = 0 is the table. One long cut along the top: the crust on its +y side stands up as an ear, the dough beside it tore open.
LOAF = (0.236, 0.146, 0.098); OPEN = 0.043; EAR = 0.0115; ROUND = 0.068          # sizes, widest opening, height of the ear, metres of crust per radian
def loaf_score(x, a):
    """Distance (m, over the crust) from the cut of the baker's blade, positive on the side that opened; how high the ear stands there (0..1); width of the opening (m)."""
    u = np.asarray(x, float) / LOAF[0] + 0.015; mid = math.radians(77) + 0.15 * np.sin(u * 3.0 + 0.6) + 0.10 * u + 0.035 * np.sin(u * 17 + 1); w = np.sqrt(np.clip(1 - (u / 0.405) ** 2, 0, 1)); return (a - mid) * ROUND, w, OPEN * w * (1 + 0.10 * np.sin(u * 13 + 2) + 0.02 * np.sin(u * 31)) 
_EAR = np.array([[-0.030, 0.10, 0.02], [-0.022, 0.20, 0.05], [-0.015, 0.36, 0.12], [-0.010, 0.55, 0.24], [-0.006, 0.77, 0.45], [-0.003, 0.93, 0.70], [-0.0010, 1.0, 0.92], [0.0, 1.0, 1.0], [0.0013, 0.86, 1.05], [0.0030, 0.45, 0.45], [0.0050, 0.02, -0.02], [0.0075, -0.24, -0.16], [0.012, -0.24, -0.06], [0.020, -0.17, 0], [0.030, -0.08, 0]])          # distance, height and overhang in parts of the ear
def loaf_columns(ts):
    """Angles of the columns for every ring: close together along the ear and at the far edge of the opening."""
    x = -np.cos(math.pi * heights(ts)) * LOAF[0] / 2; d0, _, W = loaf_score(x, 0.0); mid = -d0 / ROUND; W = np.maximum(W, 0.020); D = np.concatenate([np.repeat(np.array([-0.030, -0.022, -0.015, -0.010, -0.006, -0.003, -0.0010, 0.0, 0.0013, 0.0030, 0.0050, 0.0075])[None], len(x), 0), 0.0075 + (W[:, None] - 0.0075) * np.array([0.14, 0.30, 0.46, 0.62, 0.78, 0.92, 1.0]), W[:, None] + np.array([0.0014, 0.0050, 0.0100])], 1) / ROUND + mid[:, None]
    a = np.linspace(0, 1, 8)[:-1] * D[:, :1]; b = D[:, -1:] + (TAU - D[:, -1:]) * np.linspace(0, 1, 42)[1:-1]; return np.concatenate([a, D, b], 1)
def f_loaf(A, T, size=LOAF, seed=0):
    L, W, H = size; x = -np.cos(math.pi * T); X = x * L / 2; e = np.maximum(1 - np.abs(x) ** 2.35, 0) ** 0.50; c, s = np.cos(A), np.sin(A); zb = 0.030 * e ** 0.7       # height of the widest line
    y = W / 2 * e * np.sign(c) * np.abs(c) ** 0.92; up = (H - 0.030) * e ** 0.86 * np.abs(s) ** 0.92; dn = zb * (1 - (1 - np.abs(s)) ** 2.4); z = np.where(s >= 0, zb + up, zb - dn); d, w, wide = loaf_score(X, A); w = w * smooth(0.0, 0.12, s)
    d = np.asarray(d, float); rise = np.interp(d, _EAR[:, 0], _EAR[:, 1], 0, 0) * EAR; hang = np.interp(d, _EAR[:, 0], _EAR[:, 2], 0, 0) * 0.0046; far = 0.0016 * smooth(-0.0012, 0.0008, d - wide) * np.exp(-np.maximum(d - wide, 0) / 0.007); puff = 0.0030 * np.sin(math.pi * np.clip(d / np.maximum(wide, 0.004), 0, 1)) ** 2 * noise(np.stack([X, 0 * X, d], -1), 42, 8)
    P = np.stack([X, y, z], -1); n = unit(np.stack([X * 0.12, y * 0.9, np.where(s >= 0, (z - zb) * 1.4, -0.02)], -1)); t = np.stack([0 * X, -n[..., 2], n[..., 1]], -1); wave = 1 + 0.22 * noise(np.stack([X, 0 * X, 0 * X], -1), 95, 6); k = (rise * wave + far + puff) * w + 0.0016 * noise(P, 38, 5 + seed) * smooth(0.0, 0.02, z) * e; return P + n * k[..., None] + t * (hang * w * wave)[..., None]

CAKE = (0.208, 0.108, 0.082)
CAKE_BERRIES = ((-0.071, 0.021, 0.0062), (-0.058, 0.0335, 0.0048), (-0.044, -0.029, 0.0066), (-0.019, 0.030, 0.0058), (-0.0085, 0.0385, 0.0042), (0.010, -0.024, 0.0050), (0.033, 0.026, 0.0068), (0.0465, -0.034, 0.0055), (0.064, 0.0145, 0.0060), (0.0745, -0.0205, 0.0046), (-0.086, -0.014, 0.0050), (0.004, 0.009, 0.0052))          # berries that broke through the top: x, y, radius
def cake_crack(X, Y): return bump(Y / 0.054 + 0.13 * np.sin(X * 38) + 0.05 * np.sin(X * 97 + 1), 0.04, 0.115 + 0.04 * np.sin(X * 61)) * smooth(0.46, 0.33, np.abs(X / CAKE[0]))
_ce = lambda x: np.maximum(1 - np.abs(x) ** 9, 0) ** 0.5
_cx = -np.cos(np.linspace(0, math.pi, 4001)); _cl = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_cx) * CAKE[0] / 2, np.diff(_ce(_cx)) * 0.050))]); _cl /= _cl[-1]
_CU, _CY, _CZ = np.array([0, 0.06, 0.23, 0.77, 0.94, 1.0]), np.array([0, 1, 1, -1, -1, 0.0]), np.array([-1, -1, 1, 1, -1, -1.0])          # once round the section: from the middle of the base up the +y side; the top gets half of the picture, the seam lies under the cake
def cake_columns(): return np.concatenate([np.linspace(0, 0.06, 4)[:-1], np.linspace(0.06, 0.23, 9)[:-1], np.linspace(0.23, 0.77, 31)[:-1], np.linspace(0.77, 0.94, 9)[:-1], np.linspace(0.94, 1.0, 4)[:-1]]) * TAU
def f_cake(A, T, size=CAKE):
    """Loaf cake from the pan: straight sides that lean out, a dome that split along the middle, berries that push through. Height T runs over the skin in even steps (end, long side, end), so nothing is stretched."""
    L, W, H = size; T = np.asarray(T, float); x = np.interp(T, _cl, _cx); X = x * L / 2; e = _ce(x); u = np.clip(np.asarray(A, float) / TAU, 0, 1); y = np.interp(u, _CU, _CY); z = np.interp(u, _CU, _CZ)
    side = 0.5 + 0.5 * z; Y = y * W / 2 * (0.87 + 0.13 * side) * e * (1 - 0.06 * (np.abs(y) * np.abs(z)) ** 8); base = 0.060; Z = base * side * e + base * 0.5 * (1 - e); on = smooth(0.6, 1.0, z) * smooth(0.0, 0.5, e); dome = (H - base) * np.maximum(1 - y ** 2, 0) ** 0.7 * np.maximum(1 - x ** 4, 0) ** 0.6 * smooth(0.6, 1.0, z); k = dome - 0.0056 * cake_crack(X, Y) * on + 0.0022 * (bump(cake_crack(X, Y), 0.35, 0.22) - bump(0, 0.35, 0.22)) * on
    for bx, by, r in CAKE_BERRIES: q = np.hypot(X - bx, Y - by) / r; k = k + on * (0.0034 * np.sqrt(np.maximum(1 - (q / 1.12) ** 2, 0)) - 0.0012 * np.exp(-(q / 0.55) ** 2))
    return np.stack([X, Y, Z + k + 0.0012 * noise(np.stack([X, Y, Z], -1), 90, 4)], -1)
