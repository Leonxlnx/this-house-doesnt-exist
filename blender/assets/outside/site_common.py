"""Kit of the topic "site": heights of the whole plot and street, the bend of the street, and a numpy mesh builder.
Nothing here needs bpy until Mesh.obj(), so cook/lanes/C_tools/site_check.py can build and measure every asset with plain Python.

Heights (world metres): ground(x, y) = soil of our lot, the same numbers as ground() in layout/ext_yard_parts/green.py; terrain(s, y) = soil anywhere;
section(d) = street profile at the distance d from its middle line y = MID. bend(s, y) = world place of station s and offset y (straight for S0 < s < S1).
Mesh: every add() takes corner UVs in metres; normals come from the faces (smooth below `sharp` degrees, large faces win) unless they are given."""
import math, os, zlib
import numpy as np
try: import bpy
except ImportError: bpy = None
import hl

UP = np.array([0.0, 0.0, 1.0]); TAU = 2 * math.pi
MID = -19.1                       # middle of the street
S0, S1, BEND = -52.0, 62.0, 140.0 # straight part and radius of the bends
NEAR = (-24.0, 40.0)              # stations with baked light and full detail
D_ASPH, D_PAN, D_CURB, D_WALK0, D_WALK1 = 3.90, 4.35, 4.50, 6.50, 8.00
DRIVE = (16.8, 22.4); WALK = (5.0, 6.6); PATIO = (4.9, 15.1, 11.9, 16.55); PATIO_Z = -0.15
DRIVE_Y, WALK_Y = 1.088, -2.995    # house ends of driveway and front walk
LOT = (-6.0, 29.0, -11.1, 26.0)
CONC = 1.8                         # metres of one tile of the concrete pictures (materials/c_site.json)
TONE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets-src/generated/site/tone.json"))

def rng(*key): return np.random.default_rng(zlib.crc32(repr(("site",) + key).encode()) % (2 ** 31))
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (np.asarray(b) - a) * t

# ------------------------------------------------------------------ heights
def lot(y):
    """Soil of any lot: -0.75 at the sidewalk, -0.45 at the house front (y 0), rising to -0.30 behind it."""
    y = np.asarray(y, float); return np.where(y < 0, -0.45 - 0.30 * np.clip((-y - 3.0) / 8.0, 0, 1), -0.45 + 0.15 * smooth((y - 5.0) / 8.0))
def uneven(x, y):
    """A lawn is never flat: up to 9 mm. The same sum of sines is in app/src/behaviors/lawn.js."""
    x, y = np.asarray(x, float), np.asarray(y, float); return 0.0045 * np.sin(0.9 * x + 1.3) * np.sin(0.7 * y + 0.4) + 0.003 * np.sin(2.1 * x + 0.8 * y + 2.0) + 0.0015 * np.sin(4.3 * y - 2.9 * x)
def ground(x, y):
    """Soil of our lot without the small unevenness. Behind the garage a shallow swale keeps the water away from its back door."""
    x, y = np.asarray(x, float), np.asarray(y, float); z = lot(y); k = smooth(np.minimum(x, 16.0 - x) / 1.0) * (y > 8.0); z = lerp(z, -0.30, k)
    w = smooth((x - 16.6) / 1.4) * smooth((24.8 - x) / 1.4) * (1 - smooth((y - 8.8) / 3.2)) * (y > 7.4); return lerp(z, np.minimum(z, -0.462), w)
def strip_z(d): return -0.766 + 0.024 * np.clip(1 - ((np.asarray(d, float) - 5.5) / 1.0) ** 2, 0, 1)      # planting strip, slightly crowned
def walk_z(d): return -0.765 + 0.030 * (np.asarray(d, float) - D_WALK0) / (D_WALK1 - D_WALK0)             # sidewalk, falls 2 % to the street
def road_z(d):
    """Asphalt: crown 7.5 cm, faint ruts where the wheels run."""
    d = np.abs(np.asarray(d, float)); t = d / D_ASPH; return -0.797 - 0.0775 * (0.35 * t + 0.65 * t * t) - 0.0035 * (np.exp(-((d - 1.15) / 0.28) ** 2) + np.exp(-((d - 2.75) / 0.28) ** 2))
def terrain(s, y):
    """Soil anywhere outside the walks: north lots, strips, south lots (mirrored at MID)."""
    s, y = np.asarray(s, float), np.asarray(y, float); d = np.abs(y - MID); n = np.where(y > MID, y, 2 * MID - y); z = lot(n); ours = (s > LOT[0] - 0.5) & (s < LOT[1] + 0.5) & (y > -1); z = np.where(ours, ground(s, y), z)
    return np.where(d < D_CURB, -1.0, np.where(d < D_WALK0, strip_z(d), np.where(d < D_WALK1, walk_z(d) - 0.05, z)))
def bend(s, y):
    """Station and offset to world x, y."""
    s, y = np.asarray(s, float), np.asarray(y, float); q = y - MID; a = np.maximum(s - S1, 0) / BEND; b = np.maximum(S0 - s, 0) / BEND; r, R = BEND - q, BEND + q
    x = np.where(s > S1, S1 + r * np.sin(a), np.where(s < S0, S0 - R * np.sin(b), s)); return x, np.where(s > S1, MID + BEND - r * np.cos(a), np.where(s < S0, MID - BEND + R * np.cos(b), y))
def drive_z(x, y):
    """Top of our driveway, and of anything that lies on it. Sheds a little to both sides."""
    y = np.asarray(y, float); z = np.interp(-y, [-DRIVE_Y, 2.4, 3.4, 11.1], [-0.4125, -0.4315, -0.4475, -0.7350]); return z - 0.006 * (np.asarray(x, float) - 19.6) ** 2 / 7.84
def path_z(x, y):
    """Top of the front walk."""
    y = np.asarray(y, float); return np.interp(-y, [2.0, 3.2, 11.1], [-0.4360, -0.4400, -0.7350]) - 0.004 * ((np.asarray(x, float) - 5.8) / 0.8) ** 2

# ------------------------------------------------------------------ small helpers
def move(at=(0, 0, 0), rz=0.0, ry=0.0, rx=0.0, scale=1.0):
    """4x4 matrix, degrees, order X then Y then Z."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Z @ Y @ X @ np.diag(np.ones(3) * scale); M[:3, 3] = at; return M
def S_(A, M): return A if M is None else M @ A
def rounded(w, h, r, n=5):
    """Outline of a rounded rectangle, counter-clockwise."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); return np.array([(cx + r * math.cos(a0 + math.pi / 2 * i / n), cy + r * math.sin(a0 + math.pi / 2 * i / n)) for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, math.pi / 2), (r - w / 2, r - h / 2, math.pi), (w / 2 - r, r - h / 2, 1.5 * math.pi)) for i in range(n + 1)])
def ring(r, n=24, a0=0.0): t = a0 + np.arange(n) / n * TAU; return np.stack([r * np.cos(t), r * np.sin(t)], 1)
def catmull(P, k=6, closed=False):
    P = np.asarray(P, float); n = len(P); out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (P[(i + j) % n] if closed else P[min(max(i + j, 0), n - 1)] for j in (-1, 0, 1, 2)); t = (np.arange(k) / k)[:, None]; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out + ([] if closed else [P[-1:]]))
def even(P, step):
    """The same path with points at equal distances."""
    P = np.asarray(P, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.linspace(0, L[-1], max(2, int(round(L[-1] / step)) + 1)); return np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1)
def ears(P):
    """Triangles of a simple polygon (counter-clockwise)."""
    P = np.asarray(P, float); ix = list(range(len(P))); T = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); guard = 0
    while len(ix) > 3 and guard < 4000:
        guard += 1
        for k in range(len(ix)):
            i, j, l = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]; a, b, c = P[i], P[j], P[l]
            if cr(a, b, c) <= 1e-12: continue
            if any(cr(a, b, P[q]) >= -1e-12 and cr(b, c, P[q]) >= -1e-12 and cr(c, a, P[q]) >= -1e-12 for q in ix if q not in (i, j, l)): continue
            T.append((i, j, l)); ix.pop(k); break
        else: ix.pop(0)
    return np.array(T + [tuple(ix)])
def inside(p, R):
    """Points (n,2) in the polygon R."""
    a, b = np.asarray(R, float), np.roll(np.asarray(R, float), -1, 0); y = p[:, 1:2]; c = (a[:, 1] > y) != (b[:, 1] > y); x = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0]; return (c & (p[:, 0:1] < x)).sum(1) % 2 == 1

def corner_normals(V, faces, sharp):
    """Area weighted normals per corner; faces that meet at more than `sharp` degrees stay apart. faces: list of (f, k) index arrays."""
    _, w = np.unique(np.round(V * 2e4).astype(np.int64), axis=0, return_inverse=True); w = w.reshape(-1); cv, cf, fn, fa, nf = [], [], [], [], 0
    for F in faces:
        P = V[F]; c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) if F.shape[1] == 3 else np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); a = np.linalg.norm(c, axis=1); fn.append(c / np.maximum(a, 1e-14)[:, None]); fa.append(a / 2); cv.append(w[F].ravel()); cf.append(np.repeat(np.arange(len(F)) + nf, F.shape[1])); nf += len(F)
    cv, cf, fn, fa = (np.concatenate(x) for x in (cv, cf, fn, fa)); o = np.argsort(cv, kind="stable"); g = cv[o]; cnt = np.bincount(g, minlength=w.max() + 1); st = np.concatenate([[0], np.cumsum(cnt)[:-1]]); m = cnt[cv]; i = np.repeat(np.arange(len(cv)), m); j = o[st[cv[i]] + np.arange(len(i)) - np.repeat(np.concatenate([[0], np.cumsum(m)[:-1]]), m)]
    ok = (fn[cf[i]] * fn[cf[j]]).sum(1) > math.cos(math.radians(sharp)); i, j = i[ok], j[ok]; q = fa[cf[j]] + 1e-12; N = np.stack([np.bincount(i, weights=fn[cf[j], k] * q, minlength=len(cv)) for k in range(3)], 1); return unit(N)

def box_uv(V, F, seed=None):
    """Box projection in metres, one offset per call."""
    P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); d = np.argmax(np.abs(n) + [0, 1e-9, 2e-9], 1); u = np.take_along_axis(P, np.array([1, 0, 0])[d][:, None, None], 2)[..., 0]; v = np.take_along_axis(P, np.array([2, 2, 1])[d][:, None, None], 2)[..., 0]
    s = np.array([1.0, -1.0, 1.0])[d] * np.where(np.take_along_axis(n, d[:, None], 1)[:, 0] < 0, -1, 1); o = rng("uv", seed).uniform(0, 7, 2) if seed is not None else (0.0, 0.0); return np.stack([u * s[:, None] + o[0], v + o[1]], 2)

# ------------------------------------------------------------------ mesh builder
class Mesh:
    def __init__(self): self.parts, self.mats = [], []
    def add(self, V, F, UV, mat, N=None, sharp=48, M=None, z=None):
        """V (v,3), F (f,3|4) or a list of such arrays, UV per corner like F. M: 4x4 matrix applied to the points. z: function(x, y) added to the heights."""
        Fs = F if isinstance(F, list) else [F]; Us = UV if isinstance(UV, list) else [UV]; keep = [k for k, f in enumerate(Fs) if len(f)]; Fs, Us = [np.asarray(Fs[k], int) for k in keep], [np.asarray(Us[k], float) for k in keep]
        if not Fs: return self
        V = np.array(V, float)
        if M is not None:
            V = V @ M[:3, :3].T + M[:3, 3]
            if np.linalg.det(M[:3, :3]) < 0: Fs, Us = [f[:, ::-1] for f in Fs], [u[:, ::-1] for u in Us]
        if z is not None: V[:, 2] += z(V[:, 0], V[:, 1])
        NN = corner_normals(V, Fs, sharp) if N is None else np.concatenate([np.asarray(n, float).reshape(-1, 3) for n in (N if isinstance(N, list) else [N])])
        if mat not in self.mats: self.mats.append(mat)
        self.parts.append((V, Fs, Us, NN, self.mats.index(mat))); return self
    def tris(self): return sum(len(f) * (f.shape[1] - 2) for p in self.parts for f in p[1])
    def bounds(self): V = np.concatenate([p[0] for p in self.parts]); return V.min(0), V.max(0)

    # ---- solids
    def box(self, size, at=(0, 0, 0), mat="", bev=0.002, M=None, seed=None, round_=False, z=None):
        """Box around `at` with chamfered (or round_) edges. M is applied after `at`."""
        h = np.asarray(size, float) / 2; b = min(bev, h.min() * 0.95); A = np.eye(4); A[:3, 3] = at; A = A if M is None else M @ A
        if b <= 0:
            V = np.array([(x, y, w) for x in (-1, 1) for y in (-1, 1) for w in (-1, 1)]) * h; F = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); return self.add(V, F, box_uv(V, F, seed), mat, M=A, z=z)
        if round_:
            c = [np.array([-v, b - v, v - b, v]) for v in h]; V, F = [], []
            for a in range(3):
                u, w = [k for k in range(3) if k != a]
                for s in (-1, 1):
                    P = np.zeros((4, 4, 3)); P[..., a] = s * h[a]; P[..., u] = c[u][:, None]; P[..., w] = c[w][None]; n0 = sum(len(x) for x in V); V.append(P.reshape(-1, 3)); i, j = np.meshgrid(np.arange(3), np.arange(3), indexing="ij"); i, j = i.ravel(), j.ravel(); q = np.stack([i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1], 1) + n0; F.append(q if (s > 0) == ((u + 1) % 3 == w) else q[:, ::-1])
            V, F = np.concatenate(V), np.concatenate(F); core = np.clip(V, -(h - b), h - b); V = core + unit(V - core) * b * (np.linalg.norm(V - core, axis=1, keepdims=True) > 1e-9); return self.add(V, F, box_uv(V, F, seed), mat, M=A, z=z, sharp=60)
        S = np.array([(x, y, w) for x in (-1, 1) for y in (-1, 1) for w in (-1, 1)], float); V = np.concatenate([S * np.where(np.arange(3) == a, h, h - b) for a in range(3)]); ix = lambda c, a: a * 8 + c; Q, T = [], []; bit = (4, 2, 1)
        for a in range(3):
            u, w = [k for k in range(3) if k != a]
            for s in (0, 1): c = s * bit[a]; q = [ix(c, a), ix(c + bit[u], a), ix(c + bit[u] + bit[w], a), ix(c + bit[w], a)]; Q.append(q)
            for p in (0, 1):
                for r in (0, 1): c = p * bit[u] + r * bit[w]; Q.append([ix(c, u), ix(c + bit[a], u), ix(c + bit[a], w), ix(c, w)])
        T = [[ix(c, 0), ix(c, 1), ix(c, 2)] for c in range(8)]; Q, T = np.array(Q), np.array(T)
        for F in (Q, T): P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); bad = (n * P.mean(1)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
        return self.add(V, [Q, T], [box_uv(V, Q, seed), box_uv(V, T, seed)], mat, M=A, z=z, sharp=60)

    def prism(self, P, z0, z1, mat, bev=0.0, M=None, seed=None, bottom=False, sharp=48, z=None):
        """Polygon P (counter-clockwise, 2D) from z0 up to z1; the upper edge gets a chamfer of `bev`."""
        P = np.asarray(P, float); n = len(P); a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P; na, nb = (np.stack([v[:, 1], -v[:, 0]], 1) / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None] for v in (a, b)); m = na + nb; m /= np.maximum((m * na).sum(1), 0.35)[:, None]
        R = [(P, z0), (P, z1 - bev), (P - m * bev, z1)] if bev > 0 else [(P, z0), (P, z1)]; V = np.concatenate([np.column_stack([q, np.full(n, h)]) for q, h in R]); i = np.arange(n); j = (i + 1) % n; L = np.concatenate([[0], np.cumsum(np.linalg.norm(b, axis=1))]); o = rng("uv", seed).uniform(0, 7, 2) if seed is not None else np.zeros(2); F, U = [], []
        for k in range(len(R) - 1): F.append(np.stack([k * n + i, k * n + j, k * n + n + j, k * n + n + i], 1)); va, vb = R[k][1], R[k + 1][1]; U.append(np.stack([np.stack([L[i], 0 * i + va], 1), np.stack([L[i + 1], 0 * i + va], 1), np.stack([L[i + 1], 0 * i + vb], 1), np.stack([L[i], 0 * i + vb], 1)], 1) + o)
        T = ears(R[-1][0]); top = (len(R) - 1) * n; F.append(T + top); U.append(R[-1][0][T] + o)
        if bottom: F.append(T[:, ::-1]); U.append(P[T[:, ::-1]] + o)
        Q = np.concatenate(F[:len(R) - 1]); T3 = np.concatenate(F[len(R) - 1:]); return self.add(V, [Q, T3], [np.concatenate(U[:len(R) - 1]), np.concatenate(U[len(R) - 1:])], mat, M=M, sharp=sharp, z=z)

    def loft(self, P, mat, closed=False, loop=False, uv=None, sharp=48, M=None, flip=False, caps=False, seed=None, N=None):
        """Skin over sections P (n sections, m points, 3). closed: the section is a ring, loop: the path is one. Outside is to the left of travel x section order; flip turns it.
        uv: (n, m, 2) or None (metres along the section and along the path)."""
        P = np.asarray(P, float); n, m = P.shape[:2]; o = rng("uv", seed).uniform(0, 7, 2) if seed is not None else np.zeros(2); mm = m + 1 if closed else m; nn = n + 1 if loop else n; Q = P if not closed else np.concatenate([P, P[:, :1]], 1); Q = Q if not loop else np.concatenate([Q, Q[:1]], 0)
        if uv is None:
            du = np.linalg.norm(np.diff(Q, axis=1), axis=2).max(0); u = np.concatenate([[0], np.cumsum(du)]); dv = np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1); v = np.concatenate([[0], np.cumsum(dv)]); uv = np.stack(np.broadcast_arrays(u[None], v[:, None]), 2)
        uv = np.asarray(uv, float) + o; V = Q.reshape(-1, 3); i, j = np.meshgrid(np.arange(nn - 1), np.arange(mm - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); F = np.stack([i * mm + j, i * mm + j + 1, (i + 1) * mm + j + 1, (i + 1) * mm + j], 1)
        if flip: F = F[:, ::-1]
        A = V[F]; ok = np.linalg.norm(np.cross(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]), axis=1) > 1e-12; F = F[ok]; self.add(V, F, uv.reshape(-1, 2)[F], mat, M=M, sharp=sharp, N=None if N is None else np.asarray(N, float).reshape(-1, 3)[F])
        if caps:
            for k, s in ((0, True), (n - 1, False)):
                c = P[k].mean(0); W = np.concatenate([P[k], [c]]); a = np.arange(m); T = np.stack([a, (a + 1) % m, np.full(m, m)], 1); T = T[:, ::-1] if s == (not flip) else T; e1 = unit(P[k][0] - c); nr = unit(np.cross(P[k][0] - c, P[k][m // 3] - c)); e2 = np.cross(nr, e1); q = np.stack([(W - c) @ e1, (W - c) @ e2], 1) + o; self.add(W, T, q[T], mat, M=M, sharp=sharp)
        return self

    def lathe(self, prof, mat, n=32, M=None, sharp=48, seed=None, wobble=None, a0=0.0):
        """Turns [(r, z), ...] from bottom to top (outside to the right of travel) around Z. wobble(angle) scales the radius (flutes, nuts)."""
        prof = np.asarray(prof, float); t = a0 + np.arange(n) / n * TAU; w = np.ones(n) if wobble is None else wobble(t); r = prof[:, 0][:, None] * w[None]; P = np.stack([r * np.cos(t), r * np.sin(t), np.repeat(prof[:, 1][:, None], n, 1)], 2); return self.loft(P, mat, closed=True, M=M, sharp=sharp, seed=seed)

    def tube(self, path, r, mat, n=10, closed=False, M=None, caps=True, seed=None, flat=1.0):
        """Round bar along a path; r one number or one per point. flat squeezes the section across the path's up side."""
        P = np.asarray(path, float); k = len(P); d = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T = unit(d); a = np.array([1.0, 0, 0]) if abs(T[0][2]) > 0.9 else UP; X = np.zeros_like(P); X[0] = unit(a - T[0] * a.dot(T[0]))
        for i in range(1, k): X[i] = unit(X[i - 1] - T[i] * X[i - 1].dot(T[i]))
        Y = np.cross(T, X); t = np.arange(n) / n * TAU; R = np.broadcast_to(np.asarray(r, float), k)[:, None, None]; return self.loft(P[:, None] + R * (X[:, None] * np.cos(t)[None, :, None] * flat + Y[:, None] * np.sin(t)[None, :, None]), mat, closed=True, loop=closed, M=M, caps=caps and not closed, seed=seed)

    def hexa(self, A, B, mat, seed=None):
        """Solid between two quads with the same order of corners. A is counter-clockwise seen from B's side."""
        V = np.concatenate([np.asarray(A, float), np.asarray(B, float)]); F = np.array([(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); return self.add(V, F, box_uv(V, F, seed), mat, sharp=30)

    def nut(self, at, r, h, mat, n=5, M=None, axis=(0, 0, 0), bev=0.12):
        """Bolt head (n = 6) or the five-sided nut of a hydrant. axis = (rx, ry, rz) degrees."""
        T = S_(move(at, rx=axis[0], ry=axis[1], rz=axis[2]), M); return self.lathe([(r, 0), (r, h * (1 - bev * 2)), (r * (1 - bev), h), (0, h)], mat, n, M=T, sharp=25)

    def sheet(self, xs, ys, zf, mat, uv=None, skip=None, M=None, place=None, up=True):
        """Height field over the lines xs and ys. zf(x, y) -> z. skip(cx, cy) -> True where a cell is left out. place(x, y) -> world x, y. uv(x, y) -> u, v."""
        xs, ys = np.asarray(xs, float), np.asarray(ys, float); X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = np.broadcast_to(np.asarray(zf(X, Y), float), X.shape); u, v = (X, Y) if uv is None else uv(X, Y); x, y = (X, Y) if place is None else place(X, Y); V = np.stack([x, y, Z], 2).reshape(-1, 3); UV = np.stack([u, v], 2).reshape(-1, 2); m = len(ys)
        i, j = np.meshgrid(np.arange(len(xs) - 1), np.arange(m - 1), indexing="ij"); i, j = i.ravel(), j.ravel()
        if skip is not None: k = ~np.asarray(skip((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2), bool); i, j = i[k], j[k]
        F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1)
        if not len(F): return self
        q = np.unique(F); r = np.zeros(len(V), int); r[q] = np.arange(len(q)); return self.add(V[q], r[F], UV[F], mat, M=M, sharp=80)

    def slab(self, x0, x1, y0, y1, zf, mat, edge=None, side=None, r=0.006, band=0.045, skirt=0.05, nx=1, ny=1, across=True, seed=None, place=None, tilt=(0, 0, 0), ylines=(), worn=None):
        """One square of flatwork as a mason leaves it: broom finish inside, a trowelled smooth band along the tooled round edges, sides going down `skirt` (material side, darker from the soil; edge if not given).
        zf(x, y) -> top. across: the broom ran along y (ridges parallel to y). tilt: (dz, dz/dx, dz/dy) of a slab that has settled. worn: where the feet have smoothed the broom marks (a line along the walk: y if across, else x); the concrete picture is worn along the middle of its height. ylines: extra grid lines where the slope changes."""
        if not edge: band = r
        def lines(a, b, n, extra=()): q = [a + r, a + band] + [a + band + (b - a - 2 * band) * k / n for k in range(1, n)] + [b - band, b - r] + [e for e in extra if a + band + 0.02 < e < b - band - 0.02]; return np.array(sorted({round(v, 6) for v in q}))
        X, Y = lines(x0, x1, nx), lines(y0, y1, ny, ylines); a, b = len(X), len(Y); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = lambda x, y: zf(x, y) + tilt[0] + tilt[1] * (x - cx) + tilt[2] * (y - cy); gx, gy = np.meshgrid(X, Y, indexing="ij"); T = np.stack([gx, gy], 2).reshape(-1, 2)
        i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); F = np.stack([i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1], 1); rim = (i == 0) | (j == 0) | (i == a - 2) | (j == b - 2)
        ring = np.concatenate([np.arange(a) * b, (a - 1) * b + np.arange(1, b), (np.arange(a - 2, -1, -1)) * b + b - 1, np.arange(b - 2, 0, -1)]); P = T[ring]; o = np.stack([(P[:, 0] > x1 - r - 1e-6).astype(float) - (P[:, 0] < x0 + r + 1e-6), (P[:, 1] > y1 - r - 1e-6).astype(float) - (P[:, 1] < y0 + r + 1e-6)], 1); m = len(ring)
        XY, DZ = [T], [np.zeros(len(T))]
        for t in (30, 60, 90): XY.append(P + o * r * math.sin(math.radians(t))); DZ.append(np.full(m, -r * (1 - math.cos(math.radians(t)))))
        XY.append(P + o * r); DZ.append(np.full(m, -skirt)); XY, DZ = np.concatenate(XY), np.concatenate(DZ); Z = h(XY[:, 0], XY[:, 1]) + DZ; n0 = len(T); k = np.arange(m); q = (k + 1) % m; S = []; rows = [ring] + [n0 + c * m + k for c in range(4)]
        for u, w in zip(rows[:-1], rows[1:]): S.append(np.stack([w[k], w[q], u[q], u[k]], 1))
        S = np.concatenate(S); wx, wy = (XY[:, 0], XY[:, 1]) if place is None else place(XY[:, 0], XY[:, 1]); V = np.stack([wx, wy, Z], 1); allF = np.concatenate([F, S]); N = corner_normals(V, [allF], 60).reshape(-1, 4, 3); off = rng("slab", seed).uniform(0, 5, 2) if seed is not None else np.zeros(2); off[1] = off[1] if worn is None else CONC / 2 - worn + (off[1] - 2.5) * 0.05; out = XY - np.concatenate([np.zeros((len(T), 2))] + [o] * 4) * DZ[:, None]; UV = (out if across else out[:, ::-1]) + off
        G = np.concatenate([rim, np.ones(len(S), bool)]) if edge else np.zeros(len(allF), bool)
        D_ = np.zeros(len(allF), bool); D_[-m:] = bool(side); G = G & ~D_
        for sel, mt in ((~G & ~D_, mat), (G, edge), (D_, side)):
            if sel.any(): self.add(V, allF[sel], UV[allF[sel]], mt, N=N[sel])
        return self

    def blades(self, P, G, h=0.055, w=0.0036, out=None, lean=(0.05, 0.6), mat="green_blade", M=None):
        """Single grass blades at the points P (n, 3), two bends each. out (n, 2): the way they like to hang. Normals look up, like a lawn does."""
        P = np.asarray(P, float); n = len(P)
        if not n: return self
        a = G.uniform(0, TAU, n); dr = np.stack([np.cos(a), np.sin(a)], 1) * 0.6 + (0 if out is None else np.asarray(out, float)); dr /= np.maximum(np.linalg.norm(dr, axis=1, keepdims=True), 1e-6); L = h * G.uniform(0.6, 1.25, n); q = G.uniform(*lean, n); f = a * 1.7; sd = np.stack([np.cos(f), np.sin(f), 0 * f], 1) * (w * G.uniform(0.7, 1.2, n))[:, None] / 2; dr = np.column_stack([dr, np.zeros(n)]); C = [P - UP * 0.004, P + dr * (L * q * 0.28)[:, None] + UP * (L * 0.55)[:, None], P + dr * (L * q)[:, None] + UP * (L * (1 - 0.42 * q))[:, None]]
        V = np.stack([C[0] - sd, C[0] + sd, C[1] + sd * 0.85, C[1] - sd * 0.85, C[2]], 1).reshape(-1, 3); b = np.arange(n) * 5; s = G.integers(0, 8, n); u0, u1 = (s + 0.12) / 8, (s + 0.88) / 8; v = G.uniform(0, 0.25, n); N = unit(UP * 0.85 + dr * 0.25 + G.normal(0, 0.22, (n, 3))); st = lambda *t: np.stack([np.stack(x, 1) for x in t], 1)
        return self.add(V, [np.stack([b, b + 1, b + 2, b + 3], 1), np.stack([b + 3, b + 2, b + 4], 1)], [st((u0, v), (u1, v), (u1, v + 0.4), (u0, v + 0.4)), st((u0, v + 0.4), (u1, v + 0.4), ((u0 + u1) / 2, v + 0.74))], mat, N=[np.repeat(N[:, None], 4, 1), np.repeat(N[:, None], 3, 1)], M=M)

    def stain(self, cell, at, size, zf, rot=0.0, lift=0.002, nx=4, ny=4, mat="site_stain", place=None, flip=False):
        """A soft dark overlay draped over zf. Cells of stain_a.png: 0 old oil (0.62 m), 1 oil of last week (0.62 m), 2 leaf prints (0.8 m), 3 mottle; of stain_b.png: 4 gutter dirt (curb face at u = 1), 5 drips (0.7 m), 6 other leaf prints (0.8 m), 7 washed soil (edge of the slab at u = 0). u goes along size[0], v along size[1]. Tyres: track()."""
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing="ij"); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); x, y = (u - 0.5) * size[0], (v - 0.5) * size[1]; X, Y = at[0] + x * c - y * s, at[1] + x * s + y * c; Z = zf(X, Y) + lift; W = (X, Y) if place is None else place(X, Y); i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij"); i, j = i.ravel(), j.ravel(); m = ny + 1; F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1)
        p = 0.012; uu, vv = p + (1 - 2 * p) * u, p + (1 - 2 * p) * (1 - v if flip else v); UV = np.stack([(cell % 2 + uu) / 2, (1 - cell % 4 // 2 + vv) / 2], 2).reshape(-1, 2); return self.add(np.stack([*W, Z], 2).reshape(-1, 3), F, UV[F], mat + "_b" * (cell > 3 and mat == "site_stain"), sharp=80)

    def track(self, path, col, zf, width=0.25, lift=0.0024, v0=0.0, step=0.4, whole=False, flip=False):
        """Print of a tyre along path (n, 2), any length. Columns of marks.png, 0.25 m wide, 1.6 m long, 0 to 2 repeat: 0 a pass, 1 a fainter pass, 2 one clear print that starts and ends, 3 skid fan. whole: the picture once over the whole length (2 and 3)."""
        P = even(path, step); t = unit(np.gradient(P, axis=0)); n = np.stack([t[:, 1], -t[:, 0]], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); v = L / L[-1] if whole else L / 1.6 + v0; q = np.array([-0.5, 0.0, 0.5]); A = P[:, None] + n[:, None] * (q * width)[None, :, None]; Z = zf(A[..., 0], A[..., 1]) + lift; u = (col + 0.5 + q * 0.985 * (-1 if flip else 1)) / 4; V = np.concatenate([A, Z[..., None]], 2).reshape(-1, 3); UV = np.stack(np.broadcast_arrays(u[None], v[:, None]), 2).reshape(-1, 2); i, j = (k.ravel() for k in np.meshgrid(np.arange(len(P) - 1), np.arange(2), indexing="ij")); F = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], 1); return self.add(V, F, UV[F], "site_marks", sharp=80)

    def patch(self, P, cell, mat="site_wear", flip=False, box=(0, 1, 0, 1), grid=(2, 2), lift=0.0, uv=None):
        """Overlay on a curved surface: P (n, m, 3) with u along n and v along m, its front is u x v (flip turns it). cell: number in an atlas of grid = (columns, rows), box: part of the cell. wear.png: 0 rust, 1 road spray (from below), 2 scuffs, 3 dirt on cast iron."""
        P = np.asarray(P, float); n, m = P.shape[:2]; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij") if uv is None else uv; u, v = box[0] + (box[1] - box[0]) * u, box[2] + (box[3] - box[2]) * v; c, r = grid; UV = np.stack([(cell % c + 0.004 + 0.992 * u) / c, (r - 1 - cell // c + 0.004 + 0.992 * v) / r], 2).reshape(-1, 2); i, j = (t.ravel() for t in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")); F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1); F = F[:, ::-1] if flip else F; V = P.reshape(-1, 3)
        if lift: V = V + unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))).reshape(-1, 3) * (-lift if flip else lift)
        return self.add(V, F, UV[F], mat, sharp=80)

    def wrap(self, prof, cell, a=(0.0, 180.0), n=25, lift=0.0005, wobble=None, **k):
        """Overlay round a lathed part: prof = [(radius, z), ...] from below (or from outside) to the top, a = from and to in degrees."""
        t = np.radians(np.linspace(*a, n)); p = np.array(prof, float); w = np.ones(n) if wobble is None else wobble(t); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; r, z = p[:, 0] + lift * d[:, 1], p[:, 1] - lift * d[:, 0]; return self.patch(np.stack([np.outer(np.cos(t) * w, r), np.outer(np.sin(t) * w, r), np.outer(np.ones(n), z)], 2), cell, **k)

    def obj(self, name, parent=None, planar=False, shadow=True, at=(0, 0, 0), rot=(0, 0, 0)):
        """One Blender object. planar: ground sheets, one light map chart per piece, never cut into cells."""
        if not self.parts: return None
        me = bpy.data.meshes.new(name); V = np.concatenate([p[0] for p in self.parts]); o = np.cumsum([0] + [len(p[0]) for p in self.parts]); F = [f + o[k] for k, p in enumerate(self.parts) for f in p[1]]; k_ = np.concatenate([np.full(len(f), f.shape[1]) for f in F]); L = np.concatenate([f.ravel() for f in F]); mi = np.concatenate([np.full(sum(len(f) for f in p[1]), p[4]) for p in self.parts])
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32)); me.polygons.add(len(k_)); me.polygons.foreach_set("loop_start", (np.cumsum(k_) - k_).astype(np.int32)); me.polygons.foreach_set("material_index", mi.astype(np.int32)); me.update(calc_edges=True)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.concatenate([u.reshape(-1, 2) for p in self.parts for u in p[2]]).astype(np.float32).ravel()); ctx = hl.Ctx()
        for m in self.mats: me.materials.append(ctx.mat(m) if not isinstance(m, tuple) else m[0])
        me.shade_smooth(); me.normals_split_custom_set(np.concatenate([p[3] for p in self.parts]).tolist()); ob = bpy.data.objects.new(name, me); hl.link(ob, parent); ob.location = at; ob.rotation_euler = [math.radians(v) for v in rot]; ob.visible_shadow = shadow
        if planar: ob["lm_planar"] = 1
        return ob

def curb_k(s, cuts, run=0.9):
    """0 = full curb, 1 = lowered for a driveway. cuts: [[s0, s1], ...] at the curb."""
    s = np.asarray(s, float); k = np.zeros_like(s)
    for a, b in cuts: k = np.maximum(k, smooth(np.clip(np.minimum(s - (a - run), (b + run) - s) / run, 0, 1)))
    return k
def strip_top(s, d, cuts): return strip_z(d) - 0.106 * curb_k(s, cuts) * np.clip((D_WALK0 - np.asarray(d, float)) / (D_WALK0 - D_CURB), 0, 1)
def lines(a, b, step, *extra):
    """Grid lines from a to b with every number in extra on a line (and a step of about `step`)."""
    H = sorted({round(v, 4) for v in (a, b, *extra) if a - 1e-6 <= v <= b + 1e-6}); out = []
    for p, q in zip(H[:-1], H[1:]): n = max(1, int(math.ceil((q - p) / step - 1e-6))); out += [p + (q - p) * k / n for k in range(n)]
    return np.array(out + [H[-1]])
def near_rect(x, y, R):
    """Distance to the rectangle R = (x0, x1, y0, y1), negative inside."""
    dx, dy = np.maximum(R[0] - x, x - R[1]), np.maximum(R[2] - y, y - R[3]); return np.where((dx > 0) & (dy > 0), np.hypot(dx, dy), np.maximum(dx, dy))
def lawn_offset(rect, seed):
    """Where the picture of the lawn starts on a piece of it. lawn.py lays it out like this and lawn.js looks up the colour of its blades with the same numbers."""
    return [round(float(v), 3) for v in rng("lawn offset", tuple(round(float(q), 2) for q in rect), seed).uniform(0, 6.6, 2)]
def lawn_clouds(rect, seed, n, blocked):
    """Places where the grass is dry (thin, straw) or lush, 0.5 to 6 m: [[x, y, size, degrees, cell of tone.png, +1 dry | -1 lush], ...]. lawn.py paints them, lawn.js makes the standing blades lower and thinner there."""
    G = rng("clouds", tuple(round(float(q), 2) for q in rect), seed); x0, x1, y0, y1 = rect; out = []
    for k in range(n * 6):
        s = 0.5 * 12 ** G.random(); r = s * 0.5; x, y = G.uniform(x0, x1), G.uniform(y0, y1); a, c = G.uniform(0, 360), int(G.integers(8)); e = s * 0.62 if s > 1.2 else s * 0.72
        if len(out) >= n: break
        if x - e < x0 or x + e > x1 or y - e < y0 or y + e > y1 or any(h[0] < x + e and h[1] > x - e and h[2] < y + e and h[3] > y - e for h in blocked): continue
        if any(math.hypot(x - o[0], y - o[1]) < (s + o[2]) * 0.36 for o in out): continue
        out.append([round(float(x), 3), round(float(y), 3), round(float(s), 3), round(float(a), 1), c, 1 if len(out) % 5 in (0, 2, 3) else -1])
    return out
OURS = [16.2, 23.0]                # our apron at the curb
HOUSE = ((0.0, 16.0, 0.0, 11.8), (15.9, 23.0, 1.2, 8.4), (4.56, 16.04, -2.34, 0.1))        # what stands on the lot, up to the middle of its walls
STOOP = (21.40, 22.72, 8.52, 9.62); STOOP_Z = -0.415
STONES = [(21.75, 10.05), (21.35, 10.62), (20.82, 11.10), (20.36, 11.68), (19.80, 12.10), (19.32, 12.66), (18.98, 13.30), (18.62, 13.92), (18.44, 14.62), (18.10, 15.24), (17.86, 15.92), (17.42, 16.48), (16.96, 17.02), (16.28, 17.30), (15.56, 17.22), (14.90, 17.36), (14.30, 17.02)]     # stepping stones from the back door of the garage to the patio

def obj(ctx, M, name, parent=None, **kw):
    """Mesh.obj with the material table of this ctx (the assembler uses named stubs)."""
    old = hl.Ctx
    try: hl.Ctx = lambda: ctx; return M.obj(name, parent, **kw)
    finally: hl.Ctx = old
def col(ctx, parent, size, at, rot=(0, 0, 0), mat=None, name=None):
    """Box collider. name: what the foot lands on (lawn, concrete, asphalt), the step sound listens to it."""
    o = ctx.col(parent, size, at, rot)
    if name: o.name = "col_" + name
    if mat: ctx.hs(o, {"mat": mat})
    return o
def col_slab(ctx, parent, x0, x1, y0, y1, zf, thick, mat, name=None):
    """Collider under a sloping rectangle: a thin box turned like the plane through its corners. zf(x, y) -> top."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; sx = float(zf(x1, cy) - zf(x0, cy)) / (x1 - x0); sy = float(zf(cx, y1) - zf(cx, y0)) / (y1 - y0); z = float(np.mean([zf(x0, cy), zf(x1, cy), zf(cx, y0), zf(cx, y1)])); n = unit([-sx, -sy, 1]); rx, ry = math.degrees(math.atan(sy)), -math.degrees(math.atan(sx))
    return col(ctx, parent, ((x1 - x0) * math.sqrt(1 + sx * sx), (y1 - y0) * math.sqrt(1 + sy * sy), thick), (cx - n[0] * thick / 2, cy - n[1] * thick / 2, z - n[2] * thick / 2), (rx, ry, 0), mat, name)
