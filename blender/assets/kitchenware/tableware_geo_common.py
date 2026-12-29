"""Meshes in plain numpy for the topic tableware: turned, lofted, swept, extruded. No bpy in here, so every shape can be measured outside Blender
(cook/tools_b/tableware_check.py) and fed to the physics of the app in node. tableware_common.py turns a Geo into a Blender object.
Metres, Blender axes, faces counter-clockwise from outside, UVs in metres unless a function says otherwise."""
import math
import numpy as np

RAD = math.radians
V = lambda *p: np.array(p, float)

class Geo:
    """P (n, 3) vertices, F faces (index tuples), UV one list of (u, v) per face, M material slot per face, mats their names."""
    def __init__(self): self.P, self.F, self.UV, self.M, self.mats = np.zeros((0, 3)), [], [], [], []
    def slot(self, name):
        if name not in self.mats: self.mats.append(name)
        return self.mats.index(name)
    def add(self, P, F, UV, mat):
        n = len(self.P); self.P = np.vstack([self.P, np.asarray(P, float).reshape(-1, 3)]); self.F += [tuple(int(i) + n for i in f) for f in F]; self.UV += [[(float(a), float(b)) for a, b in uv] for uv in UV]
        self.M += [self.slot(m) for m in ([mat] * len(F) if isinstance(mat, str) else mat)]; return self
    def merge(self, *gs):
        for g in gs: self.add(g.P, g.F, g.UV, [g.mats[i] for i in g.M])
        return self
    def copy(self): return Geo().merge(self)
    def move(self, t): self.P = self.P + np.asarray(t, float); return self
    def turn(self, R, at=(0, 0, 0)): at = np.asarray(at, float); self.P = (self.P - at) @ np.asarray(R).T + at; return self
    def bend(self, fn): self.P = fn(self.P.copy()); return self
    def flip(self): self.F = [f[::-1] for f in self.F]; self.UV = [u[::-1] for u in self.UV]; return self
    @property
    def lo(self): return self.P.min(0)
    @property
    def hi(self): return self.P.max(0)
    @property
    def tris(self): return sum(len(f) - 2 for f in self.F)
    def soup(self):
        """Triangle corners (t, 3, 3), fans; good for volumes of flat many-sided faces even when they are not convex."""
        I = [(f[0], f[i], f[i + 1]) for f in self.F for i in range(1, len(f) - 1)]; return self.P[np.array(I, int)]
    def volume(self): T = self.soup(); return float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
    def middle(self):
        """Centre of mass of the solid."""
        T = self.soup(); v = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])); return (T.sum(1) * v[:, None]).sum(0) / 4 / v.sum()
    def outward(self): return self.flip() if self.volume() < 0 else self
    def weld(self, eps=1e-6):
        """Joins equal points and drops faces that collapse."""
        key = {}; new = np.empty(len(self.P), int); keep = []
        for i, q in enumerate(np.rint(self.P / eps).astype(np.int64)):
            k = tuple(q)
            if k not in key: key[k] = len(keep); keep.append(i)
            new[i] = key[k]
        F, U, M = [], [], []
        for f, uv, m in zip(self.F, self.UV, self.M):
            g = [int(new[i]) for i in f]; on = [j for j in range(len(g)) if g[j] != g[j - 1]]
            if len(on) >= 3 and len({g[j] for j in on}) >= 3: F.append(tuple(g[j] for j in on)); U.append([uv[j] for j in on]); M.append(m)
        self.P, self.F, self.UV, self.M = self.P[keep], F, U, M; return self
    def open_edges(self):
        """Edges that do not have exactly one neighbour in the other direction: 0 for a closed solid."""
        c = {}
        for f in self.F:
            for a, b in zip(f, f[1:] + f[:1]): c[(a, b)] = c.get((a, b), 0) + 1
        return sum(1 for (a, b), n in c.items() if n != 1 or c.get((b, a), 0) != 1)
    def box_uv(self, grain="y", seed=0, shift=None):
        """Projects UVs from the main direction of every face, wood grain (V) along one axis, like hl._uv_box."""
        r = np.random.default_rng(seed); o = r.uniform(0, 5, 2) if shift is None else shift; g = "xyz".index(grain)
        for k, f in enumerate(self.F):
            p = self.P[list(f)]; n = sum((np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(f) - 1)), np.zeros(3)); d = int(np.argmax(np.abs(n))); a, b = [i for i in range(3) if i != d]; v, u = (g, a if g == b else b) if g in (a, b) else (b, a)
            s = (1 if n[d] >= 0 else -1) * (1 if (u + 1) % 3 == v else -1); self.UV[k] = [(q[u] * s + o[0] + d * 0.37, q[v] + o[1] + d * 0.53) for q in p]
        return self
    def paint(self, mat, test):
        """Another material for the faces where test(centre, normal) is true."""
        s = self.slot(mat)
        for k, f in enumerate(self.F):
            p = self.P[list(f)]; n = sum((np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(f) - 1)), np.zeros(3)); l = np.linalg.norm(n)
            if l > 0 and test(p.mean(0), n / l): self.M[k] = s
        return self

# ------------------------------------------------------------------ curves
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def curve(table):
    """Monotone cubic through [(x, y), ...]: no overshoot, so a table of measured widths stays what it is."""
    x, y = np.array(table, float).T; h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else (3 * (h[i - 1] + h[i])) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1]); i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(h) - 1); t = (q - x[i]) / h[i]
        return (1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]
    return f

def spline(pts, seg=4):
    """Centripetal Catmull-Rom through points of any dimension, seg steps per piece."""
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = [p[1]]
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]; t0 = 0; t1 = t0 + max(np.linalg.norm(b - a), 1e-9) ** 0.5; t2 = t1 + max(np.linalg.norm(c - b), 1e-9) ** 0.5; t3 = t2 + max(np.linalg.norm(d - c), 1e-9) ** 0.5
        for s in range(1, seg + 1):
            t = t1 + (t2 - t1) * s / seg; A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return np.array(out)

def fillet(pts, step=22):
    """Polyline of (x, y) or (x, y, radius): corners with a radius become arcs, one point per `step` degrees."""
    out = []; n = len(pts)
    for i, q in enumerate(pts):
        p = V(*q[:2]); r = q[2] if len(q) > 2 else 0
        if not r or i in (0, n - 1): out.append(p); continue
        a, b = V(*pts[i - 1][:2]) - p, V(*pts[i + 1][:2]) - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; w = math.acos(max(-1, min(1, float(a @ b))))
        if w > math.pi - 1e-3: out.append(p); continue
        d = min(r / math.tan(w / 2), la * 0.499, lb * 0.499); rr = d * math.tan(w / 2); c = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(w / 2); u, v = (p + a * d - c) / rr, (p + b * d - c) / rr; full = math.pi - w; k = max(2, math.ceil(math.degrees(full) / step))
        for j in range(k + 1): t = j / k; out.append(c + rr * (math.sin((1 - t) * full) * u + math.sin(t * full) * v) / math.sin(full))
    return [tuple(map(float, p)) for p in out]

def lip(a, b, n=3):
    """Points of a half circle from a to b (without both), bulging to the right of a -> b: the rounded rim from the outer wall (a) over to the inner wall (b)."""
    a, b = V(*a), V(*b); m, r = (a + b) / 2, (a - b) / 2; o = V(-r[1], r[0]); return [tuple(map(float, m + math.cos(t) * r + math.sin(t) * o)) for t in (math.pi * (i + 1) / (n + 1) for i in range(n))]

def rrect(w, h, r, seg=5):
    """Rounded rectangle, counter-clockwise, same number of points for every size."""
    r = max(min(r, w / 2 - 1e-6, h / 2 - 1e-6), 1e-6); out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)): out += [(cx + r * math.cos(RAD(a0 + 90 * i / seg)), cy + r * math.sin(RAD(a0 + 90 * i / seg))) for i in range(seg + 1)]
    return np.array(out)

def inset(poly, d):
    """Moves the sides of a counter-clockwise convex outline inwards by d."""
    p = np.array(poly, float); e = np.roll(p, -1, 0) - p; e /= np.linalg.norm(e, axis=1, keepdims=True); n = np.stack([-e[:, 1], e[:, 0]], 1); a = np.roll(n, 1, 0); return p + (a + n) / (1 + (a * n).sum(1, keepdims=True)) * d

def rot(axis, deg):
    c, s = math.cos(RAD(deg)), math.sin(RAD(deg)); return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]

def euler(R):
    """Blender XYZ euler angles in degrees of a rotation matrix (R = Rz Ry Rx)."""
    y = -math.asin(max(-1, min(1, float(R[2, 0])))); c = math.cos(y)
    if abs(c) > 1e-6: return tuple(math.degrees(a) for a in (math.atan2(R[2, 1], R[2, 2]), y, math.atan2(R[1, 0], R[0, 0])))
    return (math.degrees(math.atan2(-R[1, 2], R[1, 1])), math.degrees(y), 0.0)

def matrix(deg): return rot("z", deg[2]) @ rot("y", deg[1]) @ rot("x", deg[0])

# ------------------------------------------------------------------ solids
def lathe(prof, n=48, mat="k_porcelain", angles=None, planar=0.12):
    """Turns [(r, z), ...] about Z. Bottom axis -> outside -> rim -> inside -> top axis gives outward faces. mat: name, or f(r, z of the middle, index) -> name.
    Parts flatter than `planar` (slope) get UVs from above, the rest runs around (U) and along (V). First point = last point makes a ring."""
    p = [(max(float(r), 0.0), float(z)) for r, z in prof]; p = [q for i, q in enumerate(p) if i == 0 or math.dist(q, p[i - 1]) > 1e-7]; ring = math.dist(p[0], p[-1]) < 1e-7 and p[0][0] > 1e-6; Q = p[:-1] if ring else p
    A = np.linspace(0, 2 * math.pi, n, endpoint=False) if angles is None else np.array(sorted(angles)); n = len(A); C, S = np.cos(A), np.sin(A); B = np.append(A, 2 * math.pi + A[0]); P, R = [], []
    for r, z in Q:
        if r < 1e-7: R.append([len(P)] * n); P.append((0, 0, z))
        else: R.append(list(range(len(P), len(P) + n))); P += [(r * c, r * s, z) for c, s in zip(C, S)]
    acc = [0.0]
    for i in range(1, len(p)): acc.append(acc[-1] + math.dist(p[i], p[i - 1]))
    rm = max(r for r, _ in Q); F, U, M = [], [], []
    for k in range(len(p) - 1):
        (r0, z0), (r1, z1) = p[k], p[k + 1]; a, b = R[k], R[(k + 1) % len(R)]; flat = abs(z1 - z0) < planar * abs(r1 - r0); name = mat if isinstance(mat, str) else mat((r0 + r1) / 2, (z0 + z1) / 2, k)
        if r0 < 1e-7 and r1 < 1e-7: continue
        for i in range(n):
            j = (i + 1) % n; q = [(a[i], B[i], acc[k]), (a[j], B[i + 1], acc[k]), (b[j], B[i + 1], acc[k + 1]), (b[i], B[i], acc[k + 1])]
            if r0 < 1e-7: q = [(a[0], (B[i] + B[i + 1]) / 2, acc[k]), q[2], q[3]]
            elif r1 < 1e-7: q = [q[0], q[1], (b[0], (B[i] + B[i + 1]) / 2, acc[k + 1])]
            F.append(tuple(x[0] for x in q)); U.append([(P[x[0]][0], P[x[0]][1]) if flat else (x[1] * rm, x[2]) for x in q]); M.append(name)
    return Geo().add(P, F, U, M)

def loft(loops, mat="k_steel", caps=(True, True), closed=False, by=None):
    """Skin over loops (k, n, 3) with equal counts. by(segment i, row k) -> material name. closed joins the last loop to the first."""
    L = np.array(loops, float); K, n = L.shape[:2]; g = Geo(); F, U, M = [], [], []; per = np.linalg.norm(np.roll(L, -1, 1) - L, axis=2).mean(0); u = np.concatenate([[0], np.cumsum(per)]); c = L.mean(1); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); v = v if v[-1] > 1e-9 else np.arange(K) * 0.001
    rows = K if closed else K - 1; end = v[-1] + np.linalg.norm(c[0] - c[-1])
    for k in range(rows):
        q = (k + 1) % K; w = v[q] if q else end
        for i in range(n): j = (i + 1) % n; F.append((k * n + i, k * n + j, q * n + j, q * n + i)); U.append([(u[i], v[k]), (u[i + 1], v[k]), (u[i + 1], w), (u[i], w)]); M.append(by(i, k) if by else mat)
    for on, k in ((caps[0] and not closed, 0), (caps[1] and not closed, K - 1)):
        if not on: continue
        f = tuple(k * n + i for i in range(n)); f = f[::-1] if k == 0 else f; e = L[k] - c[k]; a = e[0] / max(np.linalg.norm(e[0]), 1e-9); nn = np.cross(e[0], e[n // 3]); b = np.cross(nn, a); b /= max(np.linalg.norm(b), 1e-9); F.append(f); U.append([(float(e[i % n] @ a), float(e[i % n] @ b)) for i in (x - k * n for x in f)]); M.append(by(-1, k) if by else mat)
    return g.add(L.reshape(-1, 3), F, U, M)

def solid(outline, levels, mat="k_oak", plane="xy"):
    """Extrudes an outline through levels [(inset, height), ...] with caps. outline: f(inset) -> (n, 2), or a convex polygon. plane xy goes up, yz goes along X, xz along -Y."""
    f = outline if callable(outline) else (lambda d: inset(outline, d) if d else np.array(outline, float)); L = []
    for d, h in levels: q = f(d); z = np.full(len(q), h); L.append(np.stack({"xy": (q[:, 0], q[:, 1], z), "yz": (z, q[:, 0], q[:, 1]), "xz": (q[:, 0], -z, q[:, 1])}[plane], 1))
    return loft(L, mat).outward()

def slab(size, bev=0.001, r=0.0, mat="k_oak", at=(0, 0, 0), seg=2, grain="x", seed=0):
    """Box (centre at `at`) with rounded edges; r > 0 rounds the four upright corners too."""
    w, d, h = size; b = min(bev, min(size) * 0.45); r = max(r, b); arc = [(b * (1 - math.sin(RAD(90 * i / seg))), -h / 2 + b * (1 - math.cos(RAD(90 * i / seg)))) for i in range(seg + 1)]
    lv = arc + [(i, -z) for i, z in arc[::-1]]; k = 1 if r <= b * 1.01 and seg < 3 else max(3, seg + 1); return solid(lambda i: rrect(w - 2 * i, d - 2 * i, r - i * 0.999, max(k, seg)), lv, mat).move(at).box_uv(grain, seed)

def holed(outline, hole, levels, mat="k_oak", plane="xy"):
    """Extruded plate with one hole. outline (n, 2) counter-clockwise and seen completely from the middle of the hole; hole = (x, y, r), (x, y, w, h, r) for a rounded slot or (x, y, f, n): radius f(angle), n points. levels as in solid, both edges get them."""
    c = V(*hole[:2]); H = [(math.cos(RAD(15 * i)), math.sin(RAD(15 * i))) for i in range(24)] if len(hole) == 3 else [(math.cos(2 * math.pi * i / hole[3]), math.sin(2 * math.pi * i / hole[3])) for i in range(hole[3])] if callable(hole[2]) else rrect(hole[2], hole[3], hole[4], 6); O = []; src = np.array(outline, float); ha = sorted(math.atan2(y, x) for x, y in H)
    for p, q in zip(src, np.roll(src, -1, 0)):            # the outline gets a point wherever a ray to a corner of the hole crosses it, so the hole is as round as it should be
        O.append(p); a = math.atan2(*(p - c)[::-1]); w = (math.atan2(*(q - c)[::-1]) - a) % (2 * math.pi)
        for t in sorted((h - a) % (2 * math.pi) for h in ha):
            if 0.01 < t < w - 0.01: d = V(math.cos(a + t), math.sin(a + t)); e = q - p; k = np.linalg.solve(np.stack([d, -e], 1), p - c)[1]; O.append(p + e * k)
    O = np.array(O); ang = np.arctan2(*(O - c).T[::-1]); u = np.stack([np.cos(ang), np.sin(ang)], 1)
    def ray(d):
        if len(hole) == 3: return c + u * (hole[2] + d)
        if callable(hole[2]): return c + u * np.array([hole[2](math.atan2(v[1], v[0])) + d for v in u])[:, None]
        w, h, r = hole[2] / 2 + d, hole[3] / 2 + d, hole[4] + d; t = np.full(len(u), 1e9); s = np.linspace(0, max(w, h) * 1.5, 4001)[1:, None]        # march to the rounded slot
        for i, q in enumerate(u):
            p = np.abs(s * q); k = np.maximum(p - (V(w, h) - r), 0); sd = np.hypot(k[:, 0], k[:, 1]) + np.minimum(np.maximum(p[:, 0] - w + r, p[:, 1] - h + r), 0) - r; t[i] = s[np.argmax(sd > 0), 0]
        return c + u * t[:, None]
    f = lambda d: inset(O, d) if d else O; L = [(f(d), h) for d, h in levels] + [(ray(d), h) for d, h in levels[::-1]]; Q = []
    for q, h in L: z = np.full(len(q), h); Q.append(np.stack({"xy": (q[:, 0], q[:, 1], z), "yz": (z, q[:, 0], q[:, 1]), "xz": (q[:, 0], -z, q[:, 1])}[plane], 1))
    return loft(Q, mat, closed=True).outward()

def frames(path, up=(0, 0, 1)):
    P = np.array(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = V(*up); n = u - T[0] * (u @ T[0]); n = n if np.linalg.norm(n) > 1e-6 else np.cross(T[0], V(1, 0.3, 0)); N = [n / np.linalg.norm(n)]
    for i in range(1, len(P)): n = N[-1] - T[i] * (N[-1] @ T[i]); N.append(n / np.linalg.norm(n))
    N = np.array(N); return P, T, N, np.cross(T, N)

def sweep(path, a, b=None, n=12, mat="k_porcelain", up=(0, 0, 1), power=2.0):
    """Tube with an oval section: a = half size sideways, b = half size along `up`; numbers or one per path point. power > 2 makes the section squarer."""
    P, T, N, B = frames(path, up); K = len(P); a = np.broadcast_to(np.asarray(a, float), (K,)); b = a if b is None else np.broadcast_to(np.asarray(b, float), (K,)); t = 2 * math.pi * np.arange(n) / n; c, s = np.cos(t), np.sin(t); e = 2 / power; c, s = np.sign(c) * np.abs(c) ** e, np.sign(s) * np.abs(s) ** e
    return loft([P[k] + np.outer(c, B[k]) * a[k] + np.outer(s, N[k]) * b[k] for k in range(K)], mat).outward()

def edged(top, bot, left, right, e=2):
    """Closed loop around a thin strip: top points from left to right, a rounded right edge, the underside back, a rounded left edge. left/right: how far the edges bulge."""
    top, bot = np.asarray(top, float), np.asarray(bot, float)
    def side(a, b, out, k): m, r = (a + b) / 2, (a - b) / 2; return [m + math.cos(t) * r + math.sin(t) * k * out for t in (math.pi * (i + 1) / (e + 1) for i in range(e))]
    d = top[-1] - top[0]; l = np.linalg.norm(d); d = d / l if l > 1e-9 else V(1, 0, 0); return np.vstack([top, side(top[-1], bot[-1], d, right), bot[::-1], side(bot[0], top[0], -d, left)])

def level(P, axis=1, mid=None):
    """Angle (degrees about X for axis 1) that brings the lowest points of both halves of a long thing to the same height: how it lies on a table."""
    y = P[:, axis]; mid = (y.min() + y.max()) / 2 if mid is None else mid; lo, hi = -20.0, 20.0
    f = lambda a: (lambda Q: Q[y < mid, 2].min() - Q[y >= mid, 2].min())(P @ rot("x", a).T)
    for _ in range(40):
        m = (lo + hi) / 2
        if f(m) > 0: lo = m
        else: hi = m
    return (lo + hi) / 2

# ------------------------------------------------------------------ fair curves: no kinks, no visible corners, no more points than needed
def fair(p, s=0.0015, step=0.00025):
    """Evens out a curve of any dimension: ends and end directions stay, jumps of direction and curvature are spread over about s metres. Returns points every `step`."""
    p = np.array(p, float); p = p[np.append(True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-9)]; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); n = max(8, int(round(d[-1] / step))); q = np.linspace(0, d[-1], n + 1); e = np.stack([np.interp(q, d, p[:, i]) for i in range(p.shape[1])], 1); h = d[-1] / n
    w = min(max(1, int(round(3 * s / h))), n); k = np.exp(-0.5 * (np.arange(-w, w + 1) * h / s) ** 2); k /= k.sum(); x = np.vstack([2 * e[0] - e[w:0:-1], e, 2 * e[-1] - e[-2:-w - 2:-1]]); return np.stack([np.convolve(x[:, i], k, "valid") for i in range(p.shape[1])], 1)

def thin(p, turn=6.0, dev=3e-5, far=0.03):
    """The points of a fine curve that are needed: no piece turns by more than `turn` degrees, leaves the curve by more than `dev` or is longer than `far`."""
    p = np.array(p, float); T = np.diff(p, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12); out = [0]; i = 0; n = len(p) - 1; c = math.cos(RAD(turn))
    while i < n:
        j = i + 1
        while j < n:
            m = j + 1; d = p[m] - p[i]; l = np.linalg.norm(d)
            if T[i] @ T[m - 1] < c or l > far: break
            q = p[i + 1:m] - p[i]; q = q - np.outer(q @ d, d) / max(l * l, 1e-18)
            if np.linalg.norm(q, axis=1).max() > dev: break
            j = m
        out.append(j); i = j
    return p[out]

def arc(c, r, a0, a1, n=8):
    """Points of a circle about c from a0 to a1 degrees."""
    return [(c[0] + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(RAD(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def put_rows(prof, zs, lo, hi, clear=0.0008):
    """Section with extra points on its rising outside at the heights zs; points of the section closer than `clear` to the band lo..hi are replaced by them."""
    k = max(range(len(prof)), key=lambda i: prof[i][1]); up = 0
    for i in range(k, 0, -1):          # first point of the outside: from here to the rim the height only rises
        if prof[i - 1][1] >= prof[i][1] - 1e-9: up = i; break
    f = lambda z: float(np.interp(z, [q[1] for q in prof[up:k + 1]], [q[0] for q in prof[up:k + 1]])); new = [(f(z), float(z)) for z in zs]; stay = [tuple(q) for q in prof[up:k + 1] if not lo - clear < q[1] < hi + clear]; return [tuple(q) for q in prof[:up]] + sorted(stay + new, key=lambda q: q[1]) + [tuple(q) for q in prof[k + 1:]]

# ------------------------------------------------------------------ turned things with a skin that can be opened
def spun(S, A, mat="k_porcelain", uv="polar", skip=None, shift=None, planar=0.6, half=None):
    """Turns a section S [(r, z), ...] (axis - underside - outside - rim - inside - axis) about Z over the angles A (radians, rising).
    uv: polar = unrolled from the axis on both sides, no seam but at the rim; wrap = around and along where it is steep, from above where it is flat.
    mat: name, or f(s, r, z) with the way s along the section, radius and height of the middle of a row. skip(row, column) leaves that cell open.
    shift(s, angle) moves a point along the section by metres (wavy edge of a glaze, the shape stays).
    half(row, r, z): True where every second column is enough (underside, flat floor). Needs an even number of columns.
    Returns the Geo and the numbers of the vertices [row][column]."""
    S = [(max(float(r), 0.0), float(z)) for r, z in S]; S = [q for i, q in enumerate(S) if i == 0 or math.dist(q, S[i - 1]) > 1e-7]; A = np.asarray(A, float); n = len(A); K = len(S); B = np.append(A, A[0] + 2 * math.pi); R, Z = np.array(S).T; acc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(R), np.diff(Z)))]); top = int(np.argmax(Z)); rm = R.max(); P = []; I = []; s = np.repeat(acc[:, None], n, 1); rr = np.repeat(R[:, None], n, 1); zz = np.repeat(Z[:, None], n, 1)
    if shift:
        for k in range(1, K - 1):
            d = np.array([shift(acc[k], a) for a in A])
            if np.any(d): s[k] = acc[k] + d; rr[k] = np.interp(s[k], acc, R); zz[k] = np.interp(s[k], acc, Z)
    C = [bool(half and n % 2 == 0 and half(k, R[k], Z[k])) for k in range(K)]; C = [C[k] or (R[k] < 1e-7 and any(C[max(k - 1, 0):k + 2])) for k in range(K)]
    for k in range(K):
        if R[k] < 1e-7: I.append([len(P)] * n); P.append((0, 0, Z[k]))
        elif C[k]: I.append([len(P) + j // 2 for j in range(n)]); P += list(zip((rr[k] * np.cos(A))[::2].tolist(), (rr[k] * np.sin(A))[::2].tolist(), zz[k][::2].tolist()))
        else: I.append(list(range(len(P), len(P) + n))); P += list(zip((rr[k] * np.cos(A)).tolist(), (rr[k] * np.sin(A)).tolist(), zz[k].tolist()))
    F, U, M = [], [], []
    for k in range(K - 1):
        if R[k] < 1e-7 and R[k + 1] < 1e-7: continue
        name = mat if isinstance(mat, str) else mat((acc[k] + acc[k + 1]) / 2, (R[k] + R[k + 1]) / 2, (Z[k] + Z[k + 1]) / 2); flat = abs(Z[k + 1] - Z[k]) < planar * abs(R[k + 1] - R[k]); inner_ = k >= top
        at = lambda row, j: (I[row][j % n], row, j % n, B[j]); cells = []
        for j in range(0, n, 2 if C[k] or C[k + 1] else 1):
            if skip and skip(k, j): continue
            if C[k] and not C[k + 1]: cells += [[at(k, j), at(k, j + 2), at(k + 1, j + 2), at(k + 1, j + 1)], [at(k, j), at(k + 1, j + 1), at(k + 1, j)]]; continue
            if C[k + 1] and not C[k]: cells += [[at(k, j), at(k, j + 1), at(k + 1, j)], [at(k, j + 1), at(k, j + 2), at(k + 1, j + 2), at(k + 1, j)]]; continue
            w = 2 if C[k] else 1; q = [at(k, j), at(k, j + w), at(k + 1, j + w), at(k + 1, j)]
            if R[k] < 1e-7: q = [(q[0][0], k, j, (B[j] + B[j + w]) / 2), q[2], q[3]]
            elif R[k + 1] < 1e-7: q = [q[0], q[1], (q[2][0], k + 1, j, (B[j] + B[j + w]) / 2)]
            cells.append(q)
        for q in cells:
            F.append(tuple(x[0] for x in q)); M.append(name)
            if uv == "polar": e = [(acc[-1] - s[x[1], x[2]] if inner_ else s[x[1], x[2]], x[3]) for x in q]; U.append([(l * math.cos(a), l * math.sin(a)) for l, a in e])
            else: U.append([(P[x[0]][0], P[x[0]][1]) if flat else (x[3] * rm, s[x[1], x[2]]) for x in q])
    return Geo().add(P, F, U, M), I

def normals(P, F):
    """Area weighted normals of the points."""
    T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)], int); m = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], m)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-18)

def handled(prof, n, mat, H, mat_h, uv="wrap", planar=0.6, shift=None, half=None):
    """A turned body with a handle on +X, one closed skin: the wall is opened at both joints and flows into the handle over a round of real radius. No faces inside the wall, so it is right for glass too.
    H: path = [(clear of the wall, height), ...] of the handle between its joints, top / low = heights of the joints, a / b = half thickness (in its plane) / half width (or a pair: at the top, at the bottom), blend = radius of the round at the top / at the bottom,
    root = how much thicker it is at the joints, fade = over how many metres, cells = (across, up) of the opening, power = squareness of its section, thumb = depth of a dent for the thumb on top.
    Returns Geo, rings of the handle (k, m, 3), wall(z), the two loops of the openings with their first rings (for a decal in the corner)."""
    top_i = max(range(len(prof)), key=lambda i: prof[i][1]); up = 0
    for i in range(top_i, 0, -1):
        if prof[i - 1][1] >= prof[i][1] - 1e-9: up = i; break
    wr, wz = np.array(prof[up:top_i + 1]).T; wall = lambda z: float(np.interp(z, wz, wr)); (a, a2), (b, b2) = (v if isinstance(v, tuple) else (v, v) for v in (H["a"], H["b"])); root, fade, pw = H.get("root", 1.2), H.get("fade", 0.010), H.get("power", 2.3); mc, kr = H.get("cells", (6, 6)); J = []
    for z, rho, qa, qb in zip((H["top"], H["low"]), H["blend"], (a, a2), (b, b2)): J.append(dict(z=z, rho=rho, hh=(qa * root + rho) * 1.10 + 0.0003, hw=(qb * root + rho) * 1.10 + 0.0003, r=wall(z)))
    th = max(math.asin(min(j["hw"] / j["r"], 0.95)) for j in J); cols = [th * (2 * i / mc - 1) for i in range(mc + 1)]; rest = n - mc; A = cols + [th + (2 * math.pi - 2 * th) * i / rest for i in range(1, rest)]
    S = [tuple(q) for q in prof]
    for j in J: zs = [j["z"] + j["hh"] * (2 * i / kr - 1) for i in range(kr + 1)]; S = put_rows(S, zs, zs[0], zs[-1]); j["zs"] = zs
    zr = [q[1] for q in S]; ti = int(np.argmax(zr)); rows = [[max(i for i in range(ti + 1) if abs(zr[i] - z) < 1e-9) for z in j["zs"]] for j in J]; holes = [(r[0], r[-1]) for r in rows]; g, I = spun(S, A, mat, uv, lambda k, j: j < mc and any(q0 <= k < q1 for q0, q1 in holes), shift, planar, half)
    # path in its plane (x, z): leaves the wall square, comes back to it square
    p0, p1 = V(J[0]["r"], J[0]["z"]), V(J[1]["r"], J[1]["z"]); r1, r2 = J[0]["rho"], J[1]["rho"]; mid = [V(J[0]["r"] + (J[1]["r"] - J[0]["r"]) * (J[0]["z"] - z) / (J[0]["z"] - J[1]["z"]) + o, z) for o, z in H["path"]]
    c = fair(spline([p0, p0 + (r1 * 0.55, 0), p0 + (r1 * 1.1, 0)] + mid + [p1 + (r2 * 1.1, 0), p1 + (r2 * 0.55, 0), p1], 14), H.get("ease", 0.0030)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); L = d[-1]; T = np.gradient(c, d, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    for e, s in ((0, 1), (-1, -1)):          # the last millimetres stand square on the wall
        w = 1 - smooth(np.abs(d - d[e]) / (1.2 * (r1 if s > 0 else r2))); t = np.outer(w, V(s, 0)) + T * (1 - w)[:, None]; T = t / np.linalg.norm(t, axis=1, keepdims=True)
    fl = [math.radians(18 * i) for i in range(6)]; ds = [r1 * (1 - math.cos(q)) for q in fl]; body = thin(c[(d > ds[-1]) & (d < L - r2)], H.get("turn", 15), 1e-4, 0.016); db = [float(d[np.argmin(np.linalg.norm(c - q, axis=1))]) for q in body[1:-1]]; ds += db + [L - r2 * (1 - math.cos(q)) for q in fl[::-1]]
    loops = []
    for j, (k0, k1), sg in zip(J, holes, (1, -1)):
        ring = [(k0, i) for i in range(mc)] + [(k, mc) for k in range(k0, k1)] + [(k1, i) for i in range(mc, 0, -1)] + [(k, 0) for k in range(k1, k0, -1)]; v = [I[k][i] for k, i in ring]; q = g.P[v]; t = np.arctan2(q[:, 1] / j["hw"], sg * (q[:, 2] - j["z"]) / j["hh"]) % (2 * math.pi); o = np.argsort(t); loops.append(([v[i] for i in o], t[o]))
    m = len(loops[0][0]); t0, t1 = loops[0][1], loops[1][1]; t1 = t1 + 2 * math.pi * np.rint((t0 - t1) / (2 * math.pi)); R = []
    for s in ds:
        u = s / L; t = t0 * (1 - u) + t1 * u; x = np.array([np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1])]); tx, tz = (float(np.interp(s, d, T[:, i])) for i in (0, 1)); l = math.hypot(tx, tz); tx, tz = tx / l, tz / l; f = 1 + (root - 1) * (math.exp(-(s / fade) ** 2) + math.exp(-((L - s) / fade) ** 2)); e = 0.0
        for q, rho in ((s, r1), (L - s, r2)):
            if q < rho: e = rho - math.sqrt(max(rho * rho - (rho - q) ** 2, 0))
        ct, st = np.cos(t), np.sin(t); ep = 2 / pw; ca, sa = np.sign(ct) * np.abs(ct) ** ep, np.sign(st) * np.abs(st) ** ep; ha = np.full(m, (a + (a2 - a) * u) * f + e); hb = (b + (b2 - b) * u) * f + e
        if H.get("thumb"): ha = ha - H["thumb"] * math.exp(-((s - H.get("thumb_at", 0.016)) / 0.007) ** 2) * np.clip(ct, 0, 1) ** 2
        off = ca * ha; y = sa * hb; X = x[0] - tz * off; Zp = x[1] + tx * off          # across the path: (-tz, tx) points up at the upper joint
        for q, rho, j in ((s, r1, J[0]), (L - s, r2, J[1])):
            w = float(1 - smooth(q / (2.0 * rho)))
            if w > 0: X = X + w * np.array([math.sqrt(max(wall(zz) ** 2 - yy * yy, 0)) - j["r"] for yy, zz in zip(y, Zp)])
        R.append(np.stack([X, y, Zp], 1))
    R = np.array(R); n0 = len(g.P); K = len(R); vid = lambda k, i: n0 + k * m + i % m; F, U = [], []; per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(R[K // 2], -1, 0) - R[K // 2], axis=1))]); have = {(f[i], f[(i + 1) % len(f)]) for f in g.F for i in range(len(f))}
    P_all = np.vstack([g.P, R.reshape(-1, 3)]); wv = max(wall(z) for z in wz)
    for k in range(K - 1):
        for i in range(m): F.append((vid(k, i), vid(k, i + 1), vid(k + 1, i + 1), vid(k + 1, i))); U.append([(per[i], ds[k]), (per[i + 1], ds[k]), (per[i + 1], ds[k + 1]), (per[i], ds[k + 1])])
    for (lp, _), k in zip(loops, (0, K - 1)):
        for i in range(m):
            q = [lp[i], lp[(i + 1) % m], vid(k, i + 1), vid(k, i)]; q = q if k == 0 else q[::-1]; F.append(tuple(q)); U.append([(math.atan2(P_all[v][1], P_all[v][0]) * wv, P_all[v][2]) for v in q])
    if (loops[0][0][0], loops[0][0][1]) in have: F = [f[::-1] for f in F]; U = [u[::-1] for u in U]
    g.P = P_all; s = g.slot(mat_h); g.F += F; g.UV += U; g.M += [s] * len(F); corner = [([lp for lp in loops[0][0]], [[vid(k, i) for i in range(m)] for k in range(5)]), ([lp for lp in loops[1][0]], [[vid(K - 1 - k, i) for i in range(m)] for k in range(5)])]
    return g, R, wall, corner

def corner_decal(g, corner, box, mat, lift=0.00008, turn=0):
    """Soft strip in the round between wall and handle (glaze that gathered there). box = UV box of a picture whose middle is the strongest."""
    N = normals(g.P, g.F); u0, v0, u1, v1 = box; h = Geo()
    for loop, rings in corner:
        rows = [rings[4], rings[3], rings[2], rings[1], rings[0], loop]; m = len(loop); P = []; vs = (0.0, 0.25, 0.5, 0.68, 0.84, 1.0)
        for k, r in enumerate(rows): q = g.P[r] + N[r] * lift; P += list(q if k < 5 else (q * 0.5 + (g.P[rows[4]] + N[rows[4]] * lift) * 0.5))
        F = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(5) for i in range(m)]; U = [[(u0 + (u1 - u0) * a, v0 + (v1 - v0) * vs[c]) for a, c in ((i / m, k), ((i + 1) / m, k), ((i + 1) / m, k + 1), (i / m, k + 1))] for k in range(5) for i in range(m)]; e = Geo().add(P, F, U, mat)
        q = e.P[list(F[0])]; w = np.cross(q[1] - q[0], q[2] - q[0]); h.merge(e if w @ N[rows[0][0]] > 0 else e.flip())
    return h

# ------------------------------------------------------------------ thin curved leaves (cutlery)
def leaf(rows, Z, T, mat="k_steel", caps=(True, True), e=2, scaled=False):
    """Skin of a thin thing over a height function. rows: (x[m], y[m], bulge, out_left, out_right) with the directions in which the edges bulge (scaled: their length is the bulge); Z(x, y) = middle surface, T(x, y) = thickness, measured square to the surface.
    caps: start and end, True, False or for the end "strip"."""
    h = 1e-5; L = []
    for x, y, b, ol, or_ in rows:
        x, y = np.asarray(x, float), np.asarray(y, float); z = Z(x, y); n = np.stack([-(Z(x + h, y) - Z(x - h, y)) / (2 * h), -(Z(x, y + h) - Z(x, y - h)) / (2 * h), np.ones(len(x))], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); P = np.stack([x, y, z], 1); t = T(x, y)[:, None] / 2; up, lo = P + n * t, P - n * t
        def side(p, q, o, k):
            w_ = math.hypot(*o); k = w_ if scaled else k; o = V(*o, 0.0) / max(w_, 1e-12) if w_ > 1e-12 else V(1.0, 0, 0); s = Z(p[0] + o[0] * h, p[1] + o[1] * h) - Z(p[0] - o[0] * h, p[1] - o[1] * h); o = o + V(0, 0, float(np.ravel(s)[0]) / (2 * h)); o = o / np.linalg.norm(o); c, r = (p + q) / 2, (p - q) / 2; return [c + math.cos(w) * r + math.sin(w) * k * o for w in (math.pi * (i + 1) / (e + 1) for i in range(e))]
        L.append(np.vstack([up, side(up[-1], lo[-1], or_, b), lo[::-1], side(lo[0], up[0], ol, b)]))
    g = loft(L, mat, caps=(caps[0] is True, caps[1] is True)); m = len(rows[0][0]); n = 2 * m + 2 * e
    if caps[1] == "strip":          # a last row that is curved: closed with small faces from its upper to its lower side
        k = len(g.P) - n; q = [(i, i + 1, 2 * m + e - 2 - i, 2 * m + e - 1 - i) for i in range(m - 1)] + [tuple(range(m - 1, m + e + 1)), (*range(2 * m + e - 1, n), 0)]; F = [tuple(k + i for i in f) for f in q]; s = g.slot(mat); g.F += F; g.UV += [[(g.P[v][0], g.P[v][1]) for v in f] for f in F]; g.M += [s] * len(F)
    return g
