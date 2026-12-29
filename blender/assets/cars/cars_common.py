"""Kit of the pack "cars": the body as a formula, panels cut out of it, simple solids, wheels. Plain numpy, bpy only in Part.obj, so cook/lanes/C_tools/cars_check.py can
measure a whole car without Blender.

Frame of every car: metres, origin on the ground in the middle of the footprint, front looks to -Y, the driver sits at +X (left hand drive). Everything is written for the
left half (x > 0); the right half is the same thing mirrored.

BODY   f(x, y, z) < 0 is inside. It is the meeting of five smooth surfaces: side |x| = half(y, z), top z = top(x, y), front y = nose(x, z), rear y = tail(x, z), floor. smax() rounds the edge
       between two of them; a radius r needs k = 1.76 r. Normals are the gradient of f, so reflections do not depend on the mesh.
CHART  a flat map of a part of the body: (u, v) in metres -> the place where a ray from the inside leaves the body. S side (y, z), T top (x, y), A side and roof edge (y, v), F front (u, z) that runs
       round the corner and becomes the side view (u = y), R the same at the rear.
PANEL  an outline in a chart. Edge tags: "g" gap (the panel stays 2 mm back and has a rolled edge), "s" seam to a panel of the same sheet (3 mm tuck under it, no gap), "c" centre line x = 0 (mirrored).
KIT    material "k:name" = plain cell of the picture cars_kit (colour, roughness, metal, grain), "#name" = print cell, "%name" = dirt or letters with alpha (cars_ink), any other name = a material of materials/*.json with UV in metres."""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
GAP, LIP = 0.002, 0.0025                    # half of a 4 mm panel gap; radius of the rolled sheet edge
RAD = math.radians

# ------------------------------------------------------------------ numbers
def spline(pts):
    """Natural cubic spline through [(x, y), ...], straight beyond both ends. Smooth to the second derivative: no breaks in reflections."""
    x, y = np.array(pts, float).T; n = len(x); h = np.diff(x); A = np.zeros((n, n)); b = np.zeros(n); A[0, 0] = A[-1, -1] = 1.0
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b); s0 = (y[1] - y[0]) / h[0] - h[0] * m[1] / 6; s1 = (y[-1] - y[-2]) / h[-1] + h[-1] * m[-2] / 6
    def f(q):
        q = np.asarray(q, float); i = np.clip(np.searchsorted(x, q) - 1, 0, n - 2); a, c = x[i + 1] - q, q - x[i]; H = h[i]
        v = (m[i] * a ** 3 + m[i + 1] * c ** 3) / (6 * H) + (y[i] / H - m[i] * H / 6) * a + (y[i + 1] / H - m[i + 1] * H / 6) * c
        return np.where(q < x[0], y[0] + s0 * (q - x[0]), np.where(q > x[-1], y[-1] + s1 * (q - x[-1]), v))
    f.lo, f.hi = float(x[0]), float(x[-1]); return f
def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * h * k / 6
def smin(a, b, k): return -smax(-a, -b, k)
def sstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rotm(rot):
    """Matrix of a Blender Euler rotation XYZ in degrees."""
    a, b, c = (RAD(t) for t in rot); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cb * cc, sa * sb * cc - ca * sc, ca * sb * cc + sa * sc], [cb * sc, sa * sb * sc + ca * cc, ca * sb * sc - sa * cc], [-sb, sa * cb, ca * cb]])

# ------------------------------------------------------------------ the body
class Body:
    """Shape of a car. All numbers of a car are keyword arguments; the defaults are the Brenner Vale 2021 (family SUV, 4.83 x 1.88 x 1.68 m without rails and mirrors)."""
    D = dict(
        low=[(0.20, 0.858), (0.30, 0.892), (0.45, 0.905), (0.60, 0.917), (0.78, 0.932), (0.92, 0.940), (1.10, 0.944)],     # half width below the shoulder line, over height
        crease=(0.905, 0.938, 0.022), lean=(0.25, 0.13), kc=0.022,       # shoulder line: height at y = 0, half width there, rise per metre; above it the side leans in: x = w - a t - b t^2
        scoop=(0.011, 0.475, 0.070, 0.030),                              # hollow along the doors: depth, height at y = 0, half height, rise per metre
        flare=0.012, arch=0.415, axles=(-1.485, 1.335), hub=0.358,       # wheel arches
        taper=(-0.50, 0.050, 0.90, 0.045, 0.070),                        # plan: from y forward, metres at 1.7 m; from y backward, metres at 1.4 m, more per metre above z = 1
        hood=[(-2.50, 0.862), (-2.30, 0.955), (-2.00, 1.012), (-1.60, 1.058), (-1.10, 1.098), (-0.80, 1.112)], hood_crown=0.055, dome=0.009,
        glass=(-1.06, 1.095, 0.64, 0.05, 0.26),                          # windscreen: foot y, foot z, slope, curvature, how far the sides sweep back (per x^2)
        roof=[(-0.40, 1.575), (-0.10, 1.630), (0.30, 1.668), (0.70, 1.678), (1.20, 1.664), (1.70, 1.625), (2.10, 1.575), (2.40, 1.53)], roof_crown=0.060,
        back=None, deck=None, deck_crown=0.05,                           # rear window as part of the top (sedan, pickup): foot y, foot z, slope, curvature, sweep; boot lid heights
        nose=[(0.18, -2.29), (0.30, -2.385), (0.50, -2.412), (0.70, -2.405), (0.86, -2.375), (1.00, -2.33), (1.20, -2.20)], nose_bow=(0.17, 2.6),
        tail=[(0.20, 2.33), (0.35, 2.395), (0.52, 2.415), (0.70, 2.405), (0.80, 2.375), (1.00, 2.335), (1.10, 2.295), (1.30, 2.205), (1.55, 2.085), (1.70, 2.01)], tail_bow=(0.10, 2.4),
        floor=0.215, kt=(0.11, 0.17), kws=0.16, kf=0.30, kr=0.24, kb=0.04,
        wf=(0.50, 1.85, 0.56), wr=(0.48, 1.80, 0.52))                    # middle and radius of the round corners in the charts F and R
    def __init__(self, **kw):
        bad = set(kw) - set(self.D)
        if bad: raise KeyError(f"unknown body numbers {sorted(bad)}")
        self.__dict__.update(self.D); self.__dict__.update(kw); self.low_, self.hood_, self.roof_, self.nose_, self.tail_ = (spline(v) for v in (self.low, self.hood, self.roof, self.nose, self.tail)); self.deck_ = spline(self.deck) if self.deck else None
        y = np.arange(-3.1, 3.1001, 0.02); x, z = self.corner(y); w = np.exp(-0.5 * (np.arange(-14, 15) * 0.02 / 0.09) ** 2); w /= w.sum()
        soft = lambda a: np.convolve(np.pad(a, 14, mode="edge"), w, mode="valid"); self._cx, self._cz = (lambda q, a=soft(x): np.interp(q, y, a)), (lambda q, a=soft(z): np.interp(q, y, a))
        self.S, self.T, self.A, self.B = Side(self), Top(self), Section(self), Slant(self); self.F, self.R = Wrap(self, -1), Wrap(self, 1)
    # -- the five surfaces
    def crease_z(self, y): return self.crease[0] + self.crease[2] * y
    def half(self, y, z):
        y, z = np.asarray(y, float), np.asarray(z, float); t = z - self.crease_z(y); h = smin(self.low_(z), self.crease[1] - self.lean[0] * t - self.lean[1] * t * t, self.kc)
        y0, d0, y1, d1, d2 = self.taper; h = h - d0 * (np.maximum(y0 - y, 0) / 1.7) ** 2.3 - (d1 + d2 * np.maximum(z - 1.0, 0)) * (np.maximum(y - y1, 0) / 1.4) ** 2.2
        d, zs, hs, r = self.scoop; h = h - d * np.exp(-((z - zs - r * y) / hs) ** 2) * sstep(self.axles[0] + 0.45, self.axles[0] + 0.85, y) * (1 - sstep(self.axles[1] - 0.85, self.axles[1] - 0.45, y))
        for a in self.axles: q = np.maximum(np.hypot(y - a, z - self.hub) - self.arch, 0); h = h + self.flare * np.exp(-(q / 0.075) ** 2)
        return h
    def top(self, x, y):
        x, y = np.abs(np.asarray(x, float)), np.asarray(y, float); H = self.hood_(np.minimum(y, self.hood_.hi)) - self.hood_crown * (x / 0.75) ** 2.2 + self.dome * (1 - sstep(0.34, 0.47, x + 0.05 * (y + 1.1))) * sstep(-2.32, -1.95, y)
        if self.deck_ is not None: H = np.where(y > 0.2, self.deck_(np.maximum(y, self.deck_.lo)) - self.deck_crown * (x / 0.75) ** 2.2, H)
        return smax(H, self.cabin(x, y), 0.03)
    def cabin(self, x, y):
        gy, gz, a, b, s = self.glass; t = y - gy - s * x * x; c = smin(gz + a * t - b * t * np.abs(t), self.roof_(y) - self.roof_crown * (x / 0.62) ** 2.4, self.kws)
        if self.back: gy, gz, a, b, s = self.back; t = gy - s * x * x - y; c = smin(c, gz + a * t - b * t * np.abs(t), self.kws * 0.8)
        return c
    def f(self, P):
        P = np.asarray(P, float); x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
        k = self.kt[0] + (self.kt[1] - self.kt[0]) * sstep(-1.0, -0.4, y)
        if self.back: k = k + (self.kt[0] - k) * sstep(self.back[0] - 0.5, self.back[0] + 0.05, y)
        a = smax(x - self.half(y, z), z - self.top(x, y), k); a = smax(a, self.nose_(z) + self.nose_bow[0] * (x / 0.8) ** self.nose_bow[1] - y, self.kf); a = smax(a, y - self.tail_(z) + self.tail_bow[0] * (x / 0.8) ** self.tail_bow[1], self.kr)
        return smax(a, self.floor - z, self.kb)
    def normal(self, P):
        P = np.asarray(P, float); e = 2e-4; g = np.empty(P.shape)
        for i in range(3): d = np.zeros(3); d[i] = e; g[..., i] = self.f(P + d) - self.f(P - d)
        return unit(g)
    def corner(self, y):
        """Where side and top would meet without the round edge, for sections across the car: (x, z)."""
        y = np.asarray(y, float); z = np.full(y.shape, 1.2)
        for _ in range(40): z = 0.5 * z + 0.5 * self.top(self.half(y, z), y)
        return self.half(y, z), z

class Chart:
    reach = 1.7
    def __init__(self, body): self.b = body
    def hit(self, o, d, what=None):
        o, d = np.broadcast_arrays(np.asarray(o, float), np.asarray(d, float)); lo, hi = np.zeros(o.shape[:-1]), np.full(o.shape[:-1], self.reach); bad = self.b.f(o) >= 0
        if bad.any(): raise ValueError(f"{type(self).__name__}: outside of the body at {np.round(np.asarray(what)[bad][:4], 3).tolist() if what is not None else o[bad][:4]}")
        for _ in range(4): m = 0.5 * (lo + hi); inside = self.b.f(o + d * m[..., None]) < 0; lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        fl, fh = self.b.f(o + d * lo[..., None]), self.b.f(o + d * hi[..., None]); last = np.zeros(lo.shape)
        for _ in range(14):                                               # regula falsi (Illinois): about seven steps where halving needs 27
            m = np.clip((lo * fh - hi * fl) / np.where(fh - fl == 0, 1, fh - fl), lo, hi); v = self.b.f(o + d * m[..., None])
            if np.abs(v).max(initial=0) < 2e-8: break
            inside = v < 0; fh2 = np.where(inside, np.where(last < 0, fh / 2, fh), v); fl2 = np.where(inside, v, np.where(last > 0, fl / 2, fl)); lo, hi, fl, fh, last = np.where(inside, m, lo), np.where(inside, hi, m), fl2, fh2, np.where(inside, -1.0, 1.0)
        return o + d * m[..., None]
    def pos(self, uv, depth=0.0):
        """Point on the body, `depth` metres further inside along the ray (negative: proud of the body)."""
        uv = np.asarray(uv, float); o, d = self.ray(uv); return self.hit(o, d, uv) - d * np.asarray(depth, float)[..., None] if np.ndim(depth) else self.hit(o, d, uv) - d * depth
    def dirs(self, uv): return self.ray(np.asarray(uv, float))[1]
class Side(Chart):
    """(y, z), rays along +x."""
    def ray(self, q): o = np.zeros(q.shape[:-1] + (3,)); o[..., 1], o[..., 2] = q[..., 0], q[..., 1]; d = np.zeros(o.shape); d[..., 0] = 1; return o, d
    def inv(self, P): return np.asarray(P, float)[..., 1:3]
class Top(Chart):
    """(x, y), rays upwards."""
    def ray(self, q): o = np.zeros(q.shape[:-1] + (3,)); o[..., 0], o[..., 1], o[..., 2] = q[..., 0], q[..., 1], 0.5; d = np.zeros(o.shape); d[..., 2] = 1; return o, d
    def inv(self, P): return np.asarray(P, float)[..., :2]
class Slant(Chart):
    """(x, w), parallel rays backwards and up at 45 degrees: for a boot lid or the upper edge of a tailgate, where the body turns from the top to the rear. w grows from the roof down to the bumper."""
    y0, z0, reach = 1.30, 0.80, 2.4
    def ray(self, q): h = math.sqrt(0.5); x, w = q[..., 0], q[..., 1]; o = np.stack([x, self.y0 + h * w, self.z0 - h * w], -1); d = np.zeros(o.shape); d[..., 1] = d[..., 2] = h; return o, d
    def inv(self, P): P = np.asarray(P, float); h = math.sqrt(0.5); return np.stack([P[..., 0], h * ((P[..., 1] - self.y0) - (P[..., 2] - self.z0))], -1)
class Section(Chart):
    """(y, v): in the plane y = const first the side view (v = z), then a fan round the roof edge, then the top. r: distance from the middle of the fan to the edge."""
    r = 0.17
    def mid(self, y): return self.b._cx(y) - self.r, self.b._cz(y) - self.r
    def ray(self, q):
        y, v = q[..., 0], q[..., 1]; cx, cz = self.mid(y); a = np.clip((v - cz) / self.r, 0, math.pi / 2); over = np.maximum(v - cz - self.r * math.pi / 2, 0)
        return np.stack([cx - over, y, np.minimum(v, cz)], -1), np.stack([np.cos(a), np.zeros(y.shape), np.sin(a)], -1)
    def inv(self, P):
        P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]; cx, cz = self.mid(y); dx, dz = x - cx, z - cz
        return np.stack([y, np.where(dz <= 0, z, np.where(dx <= 0, cz + self.r * math.pi / 2 - dx, cz + self.r * np.arctan2(dz, np.maximum(dx, 1e-9))))], -1)
    def edge(self, y, add=0.0):
        """v of the line that lies `add` metres above the roof edge (45 degrees round the fan)."""
        return self.mid(np.asarray(y, float))[1] + self.r * math.pi / 4 + add
class Wrap(Chart):
    """(u, z): level sections. u = y along the side, then round the corner, then across the front (e = -1) or the rear (e = +1); the centre line is u = self.mid."""
    def __init__(self, body, e): super().__init__(body); self.e = e; self.cx, self.cy, self.r = body.wf if e < 0 else body.wr; self.mid = e * (self.cy + self.r * math.pi / 2 + self.cx)
    def ray(self, q):
        w, z = self.e * q[..., 0], q[..., 1]; a = np.clip((w - self.cy) / self.r, 0, math.pi / 2); over = np.clip(w - self.cy - self.r * math.pi / 2, 0, 2 * self.cx)
        return np.stack([np.where(w < self.cy, 0, self.cx - over), self.e * np.minimum(w, self.cy), z], -1), np.stack([np.cos(a), self.e * np.sin(a), np.zeros(z.shape)], -1)
    def inv(self, P):
        P = np.asarray(P, float); x, y, z = P[..., 0], self.e * P[..., 1], P[..., 2]; dx, dy = x - self.cx, y - self.cy
        return np.stack([self.e * np.where(dy <= 0, y, np.where(dx <= 0, self.cy + self.r * math.pi / 2 - dx, self.cy + self.r * np.arctan2(dy, np.maximum(dx, 1e-9)))), z], -1)
    def x(self, xz):
        """Points given as (x, z) seen from the front or the rear -> chart."""
        q = np.asarray(xz, float); o = np.zeros(q.shape[:-1] + (3,)); o[..., 0], o[..., 1], o[..., 2] = q[..., 0], self.e * min(1.35, self.cy), q[..., 1]; d = np.zeros(o.shape); d[..., 1] = self.e; return self.inv(self.hit(o, d, q))

# ------------------------------------------------------------------ outlines
class Line:
    """Closed outline: corners q (n, 2) and a tag for the edge that starts at each corner. Runs with the inside on its left."""
    def __init__(self, q, tags): self.q, self.tags = np.asarray(q, float), list(tags)
    def __len__(self): return len(self.q)
def area(q): q = np.asarray(q, float); n = np.roll(q, -1, 0); return 0.5 * float((q[:, 0] * n[:, 1] - n[:, 0] * q[:, 1]).sum())
def line(*segs, hole=False, step=0.03):
    """Outline from pieces (tag, points). A piece ends where the next begins. Doubled points go, long edges are divided, the direction is put right."""
    q, t = [], []
    for tag, pts in segs:
        for p in np.atleast_2d(np.asarray(pts, float)):
            if q and np.hypot(*(p - q[-1])) < 1e-4: t[-1] = tag; continue
            q.append(p); t.append(tag)
    if np.hypot(*(q[0] - q[-1])) < 1e-4: q.pop(); t.pop()
    if (area(q) < 0) != hole: q = q[::-1]; t = t[::-1]; t = t[1:] + t[:1]
    Q, G = [], []
    for i, p in enumerate(q):
        e = q[(i + 1) % len(q)]; n = max(1, int(math.ceil(np.hypot(*(e - p)) / step - 1e-6))); Q += [p + (e - p) * k / n for k in range(n)]; G += [t[i]] * n
    return Line(Q, G)
def offset(L, d, only="g"):
    """Every edge with a tag in `only` moved d metres to the inside (negative: outside). Same number of corners."""
    q = L.q; e = np.roll(q, -1, 0) - q; n = np.stack([-e[:, 1], e[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); D = np.array([d if t in only else 0.0 for t in L.tags]); n0, D0 = np.roll(n, 1, 0), np.roll(D, 1)
    det = n0[:, 0] * n[:, 1] - n0[:, 1] * n[:, 0]; dot = (n0 * n).sum(1); soft = np.abs(det) < 0.08; dd = np.where(soft, 1, det)
    a = np.where(soft[:, None], (n0 * D0[:, None] + n * D[:, None]) / np.maximum(1 + dot, 0.2)[:, None], np.stack([(D0 * n[:, 1] - D * n0[:, 1]) / dd, (D * n0[:, 0] - D0 * n[:, 0]) / dd], 1))
    l = np.linalg.norm(a, axis=1, keepdims=True); a = a * np.minimum(1, 2.5 * abs(d) / np.maximum(l, 1e-12)); Q = q + a
    for _ in range(6):                                                    # corners rounder than the offset fold over: draw the folded edges together
        E = np.roll(Q, -1, 0) - Q; bad = np.nonzero((E * e).sum(1) < 0)[0]
        if not len(bad): break
        for i in bad: j = (i + 1) % len(Q); Q[i] = Q[j] = 0.5 * (Q[i] + Q[j])
    return Line(Q, L.tags)
def rounded(pts, r, seg=5):
    """Open or closed corners made round. pts: [(a, b) or (a, b, radius)]; closed outline. Returns the points."""
    out, n = [], len(pts)
    for i in range(n):
        p0, p, p1 = (np.array(pts[(i + k) % n][:2], float) for k in (-1, 0, 1)); rr = pts[i][2] if len(pts[i]) > 2 else r; a, b = p0 - p, p1 - p; la, lb = np.hypot(*a), np.hypot(*b); a, b = a / max(la, 1e-9), b / max(lb, 1e-9); c = float(np.clip(a @ b, -1, 1)); h = math.acos(c) / 2
        if rr <= 0 or h > 1.52: out.append(p); continue
        t = min(rr / math.tan(h), 0.49 * min(la, lb)); s, e = p + a * t, p + b * t
        for k in range(seg + 1): w = k / seg; out.append((1 - w) ** 2 * s + 2 * w * (1 - w) * p + w * w * e)          # quadratic curve: softer than an arc, like pressed sheet
    return np.array(out)
def bend(pts, r, seg=5):
    """The same for an open line: the ends stay."""
    q = rounded([(*p[:2], 0) if i in (0, len(pts) - 1) else p for i, p in enumerate(pts)], r, seg); return q
def arc(c, r, a0, a1, n=24): t = np.radians(np.linspace(a0, a1, n + 1)); return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1)
def steps(a, b, d, *extra):
    """Grid lines from a to b about d apart, with every number of extra on a line."""
    H = [a] + sorted(v for v in extra if a + 0.004 < v < b - 0.004) + [b]; H = [H[0]] + [v for p, v in zip(H, H[1:]) if v - p > 0.0035] ; out = []
    for p, q in zip(H, H[1:]): n = max(1, int(math.ceil((q - p) / d - 1e-6))); out += [p + (q - p) * k / n for k in range(n)]
    return np.array(out + [H[-1]])

def _cross(L, axis, G):
    """Puts a corner where an edge crosses a grid line."""
    Q, T = [], []; q = L.q
    for i in range(len(q)):
        p, e = q[i], q[(i + 1) % len(q)]; Q.append(p); T.append(L.tags[i]); a, b = p[axis], e[axis]
        if abs(a - b) < 1e-9: continue
        g = G[(G > min(a, b) + 1e-7) & (G < max(a, b) - 1e-7)]
        for v in (g if a < b else g[::-1]): w = p + (e - p) * (v - a) / (b - a); w[axis] = v; Q.append(w); T.append(L.tags[i])
    Q = np.array(Q); k = np.searchsorted(G, Q[:, axis]).clip(0, len(G) - 1)                                                                # corners closer than 0.1 um to a line lie on it
    for j in (k, (k - 1).clip(0)): on = np.abs(Q[:, axis] - G[j]) < 1e-7; Q[on, axis] = G[j][on]
    return Line(Q, T)
def _half(P, axis, v, keep):
    """Parts of a polygon (corners (a, b), inside on the left) on one side of a line, as a list of polygons. keep = +1: above. A corner on the line counts as above it."""
    n = len(P); up = [p[axis] >= v for p in P]; ins = [u == (keep > 0) for u in up]
    if all(ins): return [P]
    if not any(ins): return []
    def meet(p, e):
        t = min(max((v - p[axis]) / (e[axis] - p[axis]), 0.0), 1.0); w = [p[0] + (e[0] - p[0]) * t, p[1] + (e[1] - p[1]) * t]; w[axis] = v; return tuple(w)
    k0 = next(i for i in range(n) if ins[i] and not ins[i - 1]); runs = []; run = None
    for q in range(n):
        i = (k0 + q) % n; p, e = P[i], P[(i + 1) % n]
        if ins[i]:
            if run is None: run = [meet(P[i - 1], p)]
            run.append(p)
            if not ins[(i + 1) % n]: run.append(meet(p, e)); runs.append(run); run = None
    d = keep * (1 if axis else -1); o = 1 - axis; ends = sorted([(d * r[-1][o], 0, k) for k, r in enumerate(runs)] + [(d * r[0][o], 1, k) for k, r in enumerate(runs)]); nxt, wait = {}, []
    for c, kind, k in ends:                                               # along the line: where a run leaves, the next one to enter goes on
        if kind == 0: wait.append(k)
        elif wait: nxt[wait.pop()] = k
        else: nxt.setdefault(None, k)
    left = set(runs_ for runs_ in range(len(runs))); out = []
    while left:
        k = min(left); loop = []; 
        while k in left: left.discard(k); loop += runs[k]; k = nxt.get(k)
        out.append(loop)
    return out
def _tidy(P):
    out = []
    for p in P:
        if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 2e-7: out.append(p)
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) <= 2e-7: out.pop()
    i = 0
    while len(out) > 2 and i < len(out):                                  # out and back again on the same line (left over from cutting): take the tip off
        p, q, r = out[i - 1], out[i], out[(i + 1) % len(out)]; ax, ay, bx, by = q[0] - p[0], q[1] - p[1], r[0] - q[0], r[1] - q[1]
        if abs(ax * by - ay * bx) < 1e-13 and ax * bx + ay * by < 0 or abs(bx) + abs(by) < 2e-7: out.pop(i); i = max(i - 2, 0)
        else: i += 1
    return out
def ears(P):
    """Polygon -> convex pieces as lists of corner numbers: itself when it is convex, else triangles."""
    n = len(P); c = lambda a, b, d: (b[0] - a[0]) * (d[1] - b[1]) - (b[1] - a[1]) * (d[0] - b[0])
    if n < 3: return []
    turn = lambda i: (P[i - 1][0] - P[i - 2][0]) * (P[i][0] - P[i - 1][0]) + (P[i - 1][1] - P[i - 2][1]) * (P[i][1] - P[i - 1][1])
    if n <= 8 and all(c(P[i - 2], P[i - 1], P[i]) > (-1e-12 if turn(i) > 0 else 1e-12) for i in range(n)): return [list(range(n))]
    ix, out, guard = list(range(n)), [], 0
    while len(ix) > 3 and guard < 4 * n:
        guard += 1; best = None
        for k in range(len(ix)):
            i, j, l = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]; A, B, C = P[i], P[j], P[l]; w = c(A, B, C)
            if w <= 1e-13: continue
            if any(c(A, B, P[m]) > 1e-12 and c(B, C, P[m]) > 1e-12 and c(C, A, P[m]) > 1e-12 for m in ix if m not in (i, j, l)): continue
            s = min(math.dist(A, B), math.dist(B, C), math.dist(C, A)); q = w / max(math.dist(A, C) ** 2 + s * s, 1e-12)
            if best is None or q > best[0]: best = (q, k)
        if best is None:                                                  # only flat corners are left: drop one
            k = min(range(len(ix)), key=lambda k: abs(c(P[ix[k - 1]], P[ix[k]], P[ix[(k + 1) % len(ix)]]))); ix.pop(k); continue
        k = best[1]; out.append([ix[k - 1], ix[k], ix[(k + 1) % len(ix)]]); ix.pop(k)
    if len(ix) == 3 and c(*(P[i] for i in ix)) > 1e-13: out.append(ix)
    return out
def fill(outer, holes, gu, gv, skew=0.0):
    """Region between outlines -> points (n, 2) and faces, cut by grid lines u = gu and v - skew u = gv. Also returns the outlines with a corner on every grid line they cross, so that nothing gaps."""
    sk = lambda q, s: np.stack([q[:, 0], q[:, 1] + s * q[:, 0]], 1); ring = [Line(sk(l.q, -skew), l.tags) for l in (outer, *holes)]; gu = np.asarray(gu, float); gv = np.asarray(gv, float)
    slit = [float(h.q[np.argmax(h.q[:, 1]), 0]) for h in ring[1:]]; gu = np.array(sorted(set(gu.tolist()) | set(slit)))
    ring = [_cross(_cross(l, 0, gu), 1, gv) for l in ring]; out = [tuple(p) for p in ring[0].q]
    for h, u in zip(ring[1:], slit):                                      # a slit straight up from the highest corner of the hole joins it to the outline
        k = int(np.argmax(h.q[:, 1])); H = [tuple(p) for p in h.q]; H = H[k:] + H[:k] + [H[k]]; c = [i for i, p in enumerate(out) if abs(p[0] - u) < 1e-6 and p[1] > H[0][1]]
        if not c: raise ValueError("a hole reaches out of its panel")
        i = min(c, key=lambda i: out[i][1]); out = out[:i + 1] + H + out[i:]
    ix, V, F = {}, [], []
    def add(P):
        P = _tidy(P)
        for t in ears(P):
            a = []
            for i in t:
                p = P[i]; k = (round(p[0] * 1e6), round(p[1] * 1e6)); j = ix.get(k)
                if j is None: j = ix[k] = len(V); V.append(p)
                if j not in a: a.append(j)
            if len(a) > 2: F.append(a)
    lo, hi = min(p[0] for p in out), max(p[0] for p in out); rest = [out]
    for u in [g for g in gu if lo + 1e-7 < g < hi - 1e-7] + [None]:
        cols = rest if u is None else [q for p in rest for q in _half(p, 0, u, -1)]; rest = [] if u is None else [q for p in rest for q in _half(p, 0, u, 1)]
        for col in cols:
            if len(col) < 3: continue
            a, b = min(p[1] for p in col), max(p[1] for p in col); col = [col]
            for v in [g for g in gv if a + 1e-7 < g < b - 1e-7] + [None]:
                for q in (col if v is None else [q for p in col for q in _half(p, 1, v, -1)]): add(q)
                col = [] if v is None else [q for p in col for q in _half(p, 1, v, 1)]
    return sk(np.array(V), skew), F, [Line(sk(l.q, skew), l.tags) for l in ring]

# ------------------------------------------------------------------ one object
_cells = None
def cells():
    global _cells
    if _cells is None:
        try: _cells = json.load(open(f"{ROOT}/assets-src/generated/cars/cars_cells.json", encoding="utf-8"))
        except OSError: _cells = {"size": 2048, "cells": {}}
    return _cells
KIT = "cars_kit"
MIRROR = np.diag([-1.0, 1.0, 1.0])

class _With:
    def __init__(self, a, b): self.a, self.b = a, b
    def __enter__(self): self.a()
    def __exit__(self, *x): self.b()

class Part:
    """Collects surfaces in the frame of the car and becomes one object whose origin is `at` (the pivot of a door, the hub of a wheel). side = -1: everything is mirrored to the right half.
    sides = (1, -1): every surface twice, left and right. rot: turn of the object's own axes in degrees (for a joint that does not lie along x, y or z)."""
    def __init__(self, name, at=(0, 0, 0), side=1, rot=(0, 0, 0), seed=0, pose=0.0):
        self.pose = pose                                                  # degrees about the object's own z it is turned after it was built (folded mirror)
        self.name, self.at, self.rot, self.sides, self.side, self.seed = name, np.array(at, float), rot, (side,), side, seed; self.d, self.frames, self.k = [], [(np.eye(3), np.zeros(3))], 0
    def both(self): old = self.sides; return _With(lambda: setattr(self, "sides", (1, -1)), lambda: setattr(self, "sides", old))
    def only(self, s): old = self.sides; return _With(lambda: setattr(self, "sides", (s,)), lambda: setattr(self, "sides", old))
    def fr(self, at=(0, 0, 0), rot=(0, 0, 0)):
        """Inside `with part.fr(at, rot):` all points are local to that place."""
        def push(): R, o = self.frames[-1]; self.frames.append((R @ rotm(rot), R @ np.asarray(at, float) + o))
        return _With(push, lambda: self.frames.pop())
    def _uv(self, uv, mat, s, text):
        if mat[0] == "#":
            c = cells()["cells"].get(mat[1:], {"x": 0, "y": 0, "w": 64, "h": 64}); S = cells()["size"]; u = 1 - uv[:, 0] if s < 0 and text else uv[:, 0]; u, v = np.clip(u, 0, 1) * 0.994 + 0.003, np.clip(uv[:, 1], 0, 1) * 0.994 + 0.003
            return np.stack([(c["x"] + u * c["w"]) / S, 1 - (c["y"] + (1 - v) * c["h"]) / S], 1), KIT
        if mat[:2] == "k:":
            c = cells()["cells"].get(mat[2:], {"x": 0, "y": 0, "w": 64, "h": 64, "ppm": 800}); S = cells()["size"]; self.k += 1; h = (self.seed * 0.7548 + self.k * 0.5698) % 1.0; q = (uv * c["ppm"] / [c["w"], c["h"]] + [h * 2, (h * 7.31) % 2]) % 2.0
            q = 0.03 + 0.94 * np.where(q > 1, 2 - q, q); return np.stack([(c["x"] + q[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - q[:, 1]) * c["h"]) / S], 1), KIT
        if mat[0] == "%":
            c = cells().get("ink", {"size": 1024, "cells": {}}); S = c["size"]; c = c["cells"].get(mat[1:], {"x": 0, "y": 0, "w": 64, "h": 64}); u = 1 - uv[:, 0] if s < 0 and text else uv[:, 0]; return np.stack([(c["x"] + np.clip(u, 0, 1) * c["w"]) / S, 1 - (c["y"] + (1 - np.clip(uv[:, 1], 0, 1)) * c["h"]) / S], 1), "cars_ink"
        return uv, mat
    def add(self, P, F, N, uv, mat, text=True):
        """P, N (n, 3), uv (n, 2) per point; F: array (m, k) or a list of corner lists. The winding follows the normals."""
        P, N, uv = np.asarray(P, float), np.asarray(N, float), np.asarray(uv, float)
        if not len(F): return
        if not isinstance(F, np.ndarray): by = {}; [by.setdefault(len(f), []).append(f) for f in F]; F = [np.array(v, int) for v in by.values()]
        else: F = [F]
        R, o = self.frames[-1]; P, N = P @ R.T + o, unit(N @ R.T); G = []
        for f in F:
            g = np.cross(P[f[:, 2]] - P[f[:, 0]], P[f[:, -1]] - P[f[:, 1]]) if f.shape[1] > 3 else np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
            ok = np.linalg.norm(g, axis=1) > 1e-10; f, g = f[ok], g[ok]; neg = (g * N[f].sum(1)).sum(1) < 0; f = f.copy(); f[neg] = f[neg][:, ::-1]
            if len(f): G.append(f)
        if not G: return
        for s in self.sides:
            U, m = self._uv(uv, mat, s, text)
            if s > 0: self.d.append((P, N, U, G, m))
            else: self.d.append((P @ MIRROR, N @ MIRROR, U, [f[:, ::-1] for f in G], m))
    def tris(self): return sum(len(f) * (f.shape[1] - 2) for d in self.d for f in d[3])
    def points(self): return np.concatenate([d[0] for d in self.d]) if self.d else np.zeros((0, 3))
    def frame(self): R = rotm(self.rot); a = self.at; return (R, a) if self.side > 0 else (MIRROR @ R @ MIRROR, a @ MIRROR)
    def obj(self, ctx, parent=None, base=None, hs=None, group=None):
        """The object. parent: Blender object, base: the Part it came from (None = root of the car)."""
        import bpy, hl
        R, a = self.frame(); Rb, ab = base.frame() if base is not None else (np.eye(3), np.zeros(3)); r = Rb.T @ R; at = (a - ab) @ Rb
        r = r @ rotm((0, 0, self.pose * self.side)) if self.pose else r; rx, ry, rz = math.atan2(r[2, 1], r[2, 2]), math.asin(max(-1.0, min(1.0, -r[2, 0]))), math.atan2(r[1, 0], r[0, 0])
        if not self.d: o = hl.empty(self.name, tuple(at), parent, tuple(math.degrees(t) for t in (rx, ry, rz)))
        else:
            P = np.concatenate([d[0] for d in self.d]); N = np.concatenate([d[1] for d in self.d]); U = np.concatenate([d[2] for d in self.d]); P, N = (P - a) @ R, N @ R; _, first, ix = np.unique(np.rint(P * 2e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); ix = ix.reshape(-1)
            mats, by, off = [], {}, 0
            for d in self.d:
                if d[4] not in mats: mats.append(d[4])
                for f in d[3]:
                    c = f + off; v = ix[c]; k = v.shape[1]; twin = np.zeros(len(v), bool)
                    for i in range(k): twin |= v[:, i] == v[:, (i + 1) % k]
                    by.setdefault((k, mats.index(d[4])), []).append(c[~twin])
                    for row in c[twin]:                                   # corners that fell together: a triangle fan of a round cap
                        keep = [j for j in range(k) if ix[row[j]] != ix[row[j - 1]]]
                        if len(keep) > 2: by.setdefault((len(keep), mats.index(d[4])), []).append(row[keep][None])
                off += len(d[0])
            F = [(k, m, np.concatenate(v)) for (k, m), v in by.items()]; F = [x for x in F if len(x[2])]; L = np.concatenate([x[2].ravel() for x in F]); n = np.concatenate([np.full(len(x[2]), x[0]) for x in F])
            me = bpy.data.meshes.new(self.name); V = P[first]; me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", ix[L].astype(np.int32))
            me.polygons.add(len(n)); me.polygons.foreach_set("loop_start", (np.cumsum(n) - n).astype(np.int32)); me.polygons.foreach_set("material_index", np.concatenate([np.full(len(x[2]), x[1]) for x in F]).astype(np.int32)); me.update(calc_edges=True)
            uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", U[L].astype(np.float32).ravel())
            for m in mats: me.materials.append(ctx.mat(m))
            me.shade_smooth(); me.normals_split_custom_set(N[L].tolist()); o = bpy.data.objects.new(self.name, me); hl.link(o, parent); o.location = tuple(at); o.rotation_euler = (rx, ry, rz)
        if group: o["group"] = group
        if hs or group: ctx.hs(o, {**({"group": group} if group else {}), **(hs or {})})
        return o

# ------------------------------------------------------------------ sheet metal
def panel(p, chart, L, mat, holes=(), step=(0.07, 0.05), gu=(), gv=(), skew=0.0, lift=0.0, flange=0.014, gap=GAP, lip=LIP, back=True, inside=False, uv0=(0, 0)):
    """A sheet on the body inside the outline L. lift: metres proud of the body. gu, gv: extra grid lines. skew: rise of the grid (follows the shoulder line). back: black strip behind the gaps.
    inside: seen from inside (trim), no edges."""
    edge = 0.0 if inside else gap + lip; L0, H0 = offset(L, edge), [offset(h, edge) for h in holes]; w = L0.q[:, 1] - skew * L0.q[:, 0]
    V, F, rings = fill(L0, H0, steps(L0.q[:, 0].min(), L0.q[:, 0].max(), step[0], *gu), steps(w.min(), w.max(), step[1], *gv), skew)
    d = chart.dirs(V); S = chart.pos(V); N = p_normal(chart, S); p.add(S + d * lift, F, -N if inside else N, V + uv0, mat)
    if inside: return
    for r in rings:
        g = np.array([t == "g" for t in r.tags]); s = np.array([t == "s" for t in r.tags]); q0 = r.q; d0 = chart.dirs(q0); S0 = chart.pos(q0); n = p_normal(chart, S0)
        if g.any():
            q2 = offset(r, -lip).q; d2 = chart.dirs(q2); S2 = chart.pos(q2); t = S2 - S0; t = unit(t - n * (t * n).sum(1)[:, None]); uv = q0 + uv0
            if lip >= 0.002: q1 = offset(r, -lip * 0.7).q; lay = [(S0, d0, 0.0, n), (chart.pos(q1), chart.dirs(q1), lip * 0.29, unit(n + t)), (S2, d2, lip, t), (S2, d2, flange, t)]
            else: lay = [(S0, d0, 0.0, unit(n + 0.4 * t)), (S2, d2, max(flange, 0.004), t)]
            m = len(q0); i = np.nonzero(g)[0]; j = (i + 1) % m
            for a, b in zip(lay, lay[1:]): p.add(np.concatenate([a[0] + a[1] * (lift - a[2]), b[0] + b[1] * (lift - b[2])]), np.stack([i, j, j + m, i + m], 1), np.concatenate([a[3], b[3]]), np.concatenate([uv, uv]), mat)
            if back:
                a, b = offset(r, -(edge + 0.007)).q, offset(r, 0.007).q; A, B = chart.pos(a, flange - lift - 0.001), chart.pos(b, flange - lift - 0.001); p.add(np.concatenate([A, B]), np.stack([i, j, j + m, i + m], 1), np.concatenate([n, n]), np.concatenate([a, b]), "k:gap")
        if s.any(): q1 = offset(r, -0.003, "s").q; m = len(q0); i = np.nonzero(s)[0]; j = (i + 1) % m; p.add(np.concatenate([S0 + d0 * lift, chart.pos(q1, 0.0005 - lift)]), np.stack([i, j, j + m, i + m], 1), np.concatenate([n, n]), np.concatenate([q0, q1]) + uv0, mat)
def p_normal(chart, S): return chart.b.normal(S)

def _soft(FN, closed, crease):
    """Corner normals of a grid of quads: FN (k, n, 3) face normals times area -> (k, n, 4, 3) for the corners (i, j), (i, j+1), (i+1, j+1), (i+1, j). Faces that turn by more than the crease stay apart."""
    k, n = FN.shape[:2]; U = unit(FN); c = math.cos(RAD(crease)); out = np.zeros((k, n, 4, 3)); I, J = np.arange(k), np.arange(n)
    for q, (di, dj) in enumerate(((-1, -1), (-1, 1), (1, 1), (1, -1))):
        s = np.zeros((k, n, 3))
        for a, b in ((0, 0), (di, 0), (0, dj), (di, dj)):
            i, j = I + a, J + b; ok = (i >= 0) & (i < k); oj = np.ones(n, bool) if closed else (j >= 0) & (j < n); i, j = i.clip(0, k - 1), j % n if closed else j.clip(0, n - 1); G = FN[i][:, j]; same = (U[i][:, j] * U).sum(-1) > c; s += G * (same & ok[:, None] & oj[None])[..., None]
        out[:, :, q] = s
    return unit(out)
def loft(p, R, mat, closed=True, caps=(False, False), crease=42, toward=None, uv=None, capmat=None):
    """Skin over rings R (k, n, 3). closed: the rings are closed loops. toward: a point or a direction field the skin faces (default: away from the middle of every ring). caps: flat ends."""
    R = np.asarray(R, float); k, n = R.shape[:2]; m = n if closed else n - 1; j1 = (np.arange(m) + 1) % n; a, b, c, d = R[:-1, :m], R[:-1][:, j1], R[1:][:, j1], R[1:, :m]; FN = 0.5 * np.cross(c - a, d - b); mid = (a + b + c + d) / 4
    if toward is None: ref = mid - (R[:-1].mean(1) + R[1:].mean(1))[:, None] / 2
    elif callable(toward): ref = toward(mid)
    else: ref = np.broadcast_to(np.asarray(toward, float), mid.shape)
    if (FN * ref).sum() < 0: FN = -FN
    N = _soft(FN, closed, crease); P = np.stack([a, b, c, d], 2).reshape(-1, 3)
    if uv is None: ring = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=1), axis=2).mean(0))]); ring = np.append(ring, ring[-1] + np.linalg.norm(R[:, 0] - R[:, -1], axis=1).mean()); along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]); U = np.broadcast_to(ring[None], (k, n + 1)); W = np.broadcast_to(along[:, None], (k, n + 1))
    else: U, W = uv
    j = np.arange(m); UV = np.stack([np.stack([U[:-1][:, j], W[:-1][:, j]], -1), np.stack([U[:-1][:, j + 1], W[:-1][:, j + 1]], -1), np.stack([U[1:][:, j + 1], W[1:][:, j + 1]], -1), np.stack([U[1:][:, j], W[1:][:, j]], -1)], 2).reshape(-1, 2)
    p.add(P, np.arange(len(P)).reshape(-1, 4), N.reshape(-1, 3), UV, mat)
    for on, ring, other in ((caps[0], R[0], R[1]), (caps[1], R[-1], R[-2])):
        if on: cap(p, ring, ring.mean(0) - other.mean(0), capmat or mat)
def cap(p, ring, out, mat, uv=None):
    """Flat face inside a closed loop of points."""
    ring = np.asarray(ring, float); q = np.roll(ring, -1, 0); n = np.cross(ring - ring.mean(0), q - ring.mean(0)).sum(0); l = np.linalg.norm(n)
    if l < 1e-10: return
    n = n / l; e = max(np.eye(3), key=lambda e: 1 - abs(e @ n)); a = unit(np.cross(e, n)); b = np.cross(n, a); q = np.stack([ring @ a, ring @ b], 1); F = ears([tuple(x) for x in (q if area(q) > 0 else q)])
    if n @ np.asarray(out, float) < 0: n = -n
    if F: p.add(ring, F, np.repeat(n[None], len(ring), 0), q if uv is None else uv, mat)

def strip(p, A, B, mat, toward, closed=True, keep=None, crease=40):
    """Band between two lines of points (n, 3). toward: vector(s) on the side it is seen from. keep: which edges."""
    A, B = np.asarray(A, float), np.asarray(B, float); n = len(A); i = np.arange(n if closed else n - 1); i = i if keep is None else i[np.asarray(keep)[i]]; j = (i + 1) % n; FN = 0.5 * np.cross(B[j] - A[i], B[i] - A[j]); w = np.broadcast_to(np.asarray(toward, float), A.shape)
    s = np.sign((FN * (w[i] + w[j])).sum(1)); FN = FN * np.where(s == 0, 1, s)[:, None]; full = np.zeros((1, n, 3)); full[0, i] = FN; N = _soft(full, closed, crease)[0][i]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(A, -1, 0) - A, axis=1))]); h = np.linalg.norm(B - A, axis=1)
    P = np.stack([A[i], A[j], B[j], B[i]], 1).reshape(-1, 3); U = np.stack([np.stack([L[i], 0 * h[i]], 1), np.stack([L[i + 1], 0 * h[i]], 1), np.stack([L[i + 1], h[j]], 1), np.stack([L[i], h[i]], 1)], 1).reshape(-1, 2); p.add(P, np.arange(len(P)).reshape(-1, 4), N.reshape(-1, 3), U, mat)
def ring_wall(p, chart, LA, da, LB, db, mat, look, keep=None):
    """Band between outline LA at depth da and outline LB (same corners) at depth db. look: "in" / "out" = seen from the middle of the outline / from around it, "up" / "down" = from outside / inside of the car."""
    A, B = chart.pos(LA.q, da), chart.pos(LB.q, db); d = chart.dirs(LA.q)
    if look in ("up", "down"): w = d if look == "up" else -d
    else:
        e = np.roll(LA.q, -1, 0) - np.roll(LA.q, 1, 0); m = np.stack([-e[:, 1], e[:, 0]], 1); m = 0.002 * m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); w = unit(chart.pos(LA.q + m) - chart.pos(LA.q)) * (1 if look == "in" else -1)
    strip(p, A, B, mat, w, keep=None if keep is None else [t in keep for t in LA.tags])

# ------------------------------------------------------------------ solids (all in the current frame of the part)
def _rr(w, d, r, seg):
    """Rounded rectangle, 4 (seg + 1) points."""
    r = max(min(r, w / 2 - 1e-5, d / 2 - 1e-5), 1e-5); t = np.radians(np.concatenate([np.linspace(q * 90, q * 90 + 90, seg + 1) for q in range(4)])); cx = np.repeat([1, -1, -1, 1], seg + 1) * (w / 2 - r); cy = np.repeat([1, 1, -1, -1], seg + 1) * (d / 2 - r); return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)
def box(p, size, at, mat, r=0.003, rot=(0, 0, 0), seg=2, taper=(1, 1), rc=None, caps=(True, True)):
    """Box with rounded edges, `at` = its middle. taper: size of the top against the bottom. rc: radius of the four upright edges when it differs."""
    w, d, h = size; r = min(r, w * 0.49, d * 0.49, h * 0.49); rc = r if rc is None else min(rc, w * 0.49, d * 0.49); a = np.linspace(0, 1, seg + 1) * math.pi / 2; lv = [(r * (1 - math.sin(t)), -h / 2 + r * (1 - math.cos(t))) for t in a] + [(r * (1 - math.cos(t)), h / 2 - r * (1 - math.sin(t))) for t in a]
    R = []
    for i, z in lv: k = (z + h / 2) / h; q = _rr(w - 2 * i, d - 2 * i, max(rc - i, 1e-4), max(seg, 2 if rc > r else 1)) * [1 + (taper[0] - 1) * k, 1 + (taper[1] - 1) * k]; R.append(np.column_stack([q, np.full(len(q), z)]))
    with p.fr(at, rot): loft(p, np.array(R), mat, caps=caps, crease=50)
AX = {"x": np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float), "y": np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), "z": np.eye(3)}       # local z -> x, y, z
def lathe(p, prof, at, mat, axis="z", n=24, rot=(0, 0, 0), crease=35, arc_=(0, 360), uv=None, out=None):
    """Turned shape: prof = [(radius, height along the axis)] going so that the outside is on its right or left, both work: it faces away from the axis (out = -1: towards it)."""
    prof = np.asarray(prof, float); t = np.radians(np.linspace(arc_[0], arc_[1], n + 1)); full = abs(arc_[1] - arc_[0] - 360) < 1e-6; t = t[:-1] if full else t; R = np.stack([np.stack([r * np.cos(t), r * np.sin(t), np.full(len(t), h)], 1) for r, h in prof]) @ AX[axis].T
    e = np.diff(prof, axis=0); nr = np.stack([e[:, 1], -e[:, 0]], 1); q = (prof[:-1] + prof[1:]) / 2; s = (nr[:, 0] * q[:, 0] * np.hypot(*e.T)).sum(); s = (1 if s >= 0 else -1) * (out or 1)      # the side that looks away from the axis
    m = len(t) if full else len(t) - 1; tm = t + (math.pi / n if full else 0) if full else (t[:-1] + t[1:]) / 2; W = np.stack([np.stack([a * s * np.cos(tm[:m]), a * s * np.sin(tm[:m]), np.full(m, b * s)], 1) for a, b in nr]) @ AX[axis].T
    with p.fr(at, rot): loft(p, R, mat, closed=full, crease=crease, toward=lambda mid: W, uv=uv)
def cyl(p, r, h, at, mat, axis="z", n=20, rot=(0, 0, 0), bev=0.0015, r2=None):
    """Cylinder with softened rims, `at` = middle of its lower end, grows along the axis."""
    b = r if r2 is None else r2; e = min(bev, h * 0.45, min(r, b) * 0.9); lathe(p, [(0, 0), (r - e, 0), (r, e), (b, h - e), (b - e, h), (0, h)], at, mat, axis, n, rot, 50)
def ball(p, r, at, mat, n=16, scale=(1, 1, 1), rot=(0, 0, 0), a0=-90, a1=90):
    t = np.radians(np.linspace(a0, a1, max(4, n // 2) + 1)); s = np.linspace(0, 2 * math.pi, n + 1)[:-1]; R = np.stack([np.stack([r * math.cos(a) * np.cos(s) * scale[0], r * math.cos(a) * np.sin(s) * scale[1], np.full(n, r * math.sin(a) * scale[2])], 1) for a in t])
    with p.fr(at, rot): loft(p, R, mat, crease=80, toward=lambda mid: mid)
def smooth(pts, n=6, closed=False):
    """Catmull-Rom line through the points."""
    P = np.asarray(pts, float); m = len(P); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (P[(i + k) % m] if closed else P[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2))
        for j in range(n): t = j / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return np.array(out + ([] if closed else [P[-1]]))
def frames(P, up=None, closed=False):
    """Unit tangents and two side directions along a path (no twist). up: wanted direction of the second one."""
    P = np.asarray(P, float); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); 
    if not closed: T[0], T[-1] = unit(P[1] - P[0]), unit(P[-1] - P[-2])
    if up is not None: U = np.broadcast_to(np.asarray(up, float), P.shape); U = unit(U - T * (U * T).sum(1)[:, None]); return T, np.cross(T, U), U
    e = np.eye(3)[int(np.argmin(np.abs(T[0])))]; u = unit(e - T[0] * (e @ T[0])); U = [u]
    for i in range(1, len(P)): u = unit(u - T[i] * (u @ T[i])); U.append(u)
    U = np.array(U); return T, np.cross(T, U), U
def sweep(p, P, sec, mat, up=None, closed=False, caps=True, scale=None, crease=42):
    """Section [(side, up)] along a path."""
    P = np.asarray(P, float); T, S, U = frames(P, up, closed); sec = np.asarray(sec, float); k = np.ones(len(P)) if scale is None else np.broadcast_to(np.asarray(scale, float), (len(P),)); R = P[:, None] + (S[:, None] * sec[None, :, :1] + U[:, None] * sec[None, :, 1:]) * k[:, None, None]
    if closed: R = np.concatenate([R, R[:1]])
    loft(p, R, mat, caps=(caps and not closed,) * 2, crease=crease)
def tube(p, P, r, mat, n=8, closed=False, caps=True, up=None):
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]; sweep(p, P, np.stack([np.cos(t), np.sin(t)], 1), mat, up, closed, caps, r, 80)
def prism(p, outline, h, at, mat, rot=(0, 0, 0), r=0.0015, seg=1, caps=(True, True), capmat=None):
    """Outline (x, y) pulled up by h, edges softened. `at` = its origin at the lower face."""
    q = np.asarray(outline, float); L = Line(q if area(q) > 0 else q[::-1], ["g"] * len(q)); e = min(r, h * 0.45); a = np.linspace(0, 1, seg + 1) * math.pi / 2
    lv = [(e * (1 - math.sin(t)), e * (1 - math.cos(t))) for t in a] + [(e * (1 - math.cos(t)), h - e * (1 - math.sin(t))) for t in a]; R = [np.column_stack([offset(L, i).q if i > 1e-7 else L.q, np.full(len(q), z)]) for i, z in lv]
    with p.fr(at, rot): loft(p, np.array(R), mat, caps=caps, crease=40, capmat=capmat)
def rail(p, chart, line_, w, h, mat, lift=0.0, r=0.002, foot=0.004, closed=False, taper=True, crease=42):
    """Moulding on the body along a chart line: w wide, h proud, its foot 4 mm under the surface. Used for chrome strips, seals, slats, window edges."""
    q = np.asarray(line_, float); S = chart.pos(q); N = p_normal(chart, S); P = S + N * lift; k = np.ones(len(q))
    if taper and not closed: k[[0, -1]] = 0.25
    r = min(r, w * 0.45, h * 0.8); sec = np.array([(-w / 2, -foot), (-w / 2, h - r), (-w / 2 + r * 0.3, h - r * 0.3), (-w / 2 + r, h), (w / 2 - r, h), (w / 2 - r * 0.3, h - r * 0.3), (w / 2, h - r), (w / 2, -foot)]); T, B, U = frames(P, N, closed); R = P[:, None] + B[:, None] * sec[None, :, :1] * k[:, None, None] + U[:, None] * sec[None, :, 1:]
    if closed: R = np.concatenate([R, R[:1]])
    loft(p, R, mat, closed=False, crease=crease, toward=lambda mid: mid - (R[:-1].mean(1) + R[1:].mean(1))[:, None] / 2 + np.broadcast_to(0.0, mid.shape))
def picture(p, cell, w, h, at, rot=(0, 0, 0), mat=None):
    """A print w x h standing upright, facing -Y, its middle at `at`."""
    a, b = w / 2, h / 2
    with p.fr(at, rot): p.add([(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b)], np.array([[0, 1, 2, 3]]), [(0, -1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], mat or (cell if cell[0] in "#%" else f"#{cell}"))
def sticker(p, chart, at, w, h, cell, turn=0.0, lift=0.0008, n=(4, 2)):
    """A print glued to the body, its middle at the chart point `at`. Seen from outside its first letter is on the left."""
    a = np.linspace(-0.5, 0.5, n[0] + 1); b = np.linspace(-0.5, 0.5, n[1] + 1); A, B = np.meshgrid(a, b, indexing="ij"); c, s = math.cos(RAD(turn)), math.sin(RAD(turn)); q0 = np.array([at], float); S0 = chart.pos(q0)[0]; e = 1e-3; du, dv = (chart.pos(q0 + [e, 0])[0] - S0) / e, (chart.pos(q0 + [0, e])[0] - S0) / e; N0 = p_normal(chart, S0[None])[0]
    sg = 1.0 if np.cross(du, dv) @ N0 > 0 else -1.0; X, Y = A * w * c - B * h * s, A * w * s + B * h * c; q = np.stack([at[0] + sg * X / np.linalg.norm(du), at[1] + Y / np.linalg.norm(dv)], -1).reshape(-1, 2); S = chart.pos(q); N = p_normal(chart, S); m = n[1] + 1
    F = np.array([[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1] for i in range(n[0]) for j in range(n[1])]); p.add(S + N * lift, F, N, np.stack([A.ravel() + 0.5, B.ravel() + 0.5], 1), cell if cell[0] in "#%" else f"#{cell}")
