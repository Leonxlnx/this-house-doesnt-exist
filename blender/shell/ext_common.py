"""Kit of the house exterior: facts, outside wall faces, siding, trim boards, roof planes, shingles, soffits, gutters.
Used by exterior.py, roof.py and porch.py. Geometry goes into common_shell.Buf (world coordinates, UVs in metres).

Wall build-up, measured outwards from the wall's CENTRE LINE (d): structure to 0.100 in the plan; here the sheathing face is
at d = 0.085, siding reaches 0.1035, trim boards 0.116, so the finished outside face stays within 16 mm of the plan's 0.100.
"""
import math, os, random, sys

from mathutils import Vector

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import common_shell as cs  # noqa: E402
from common_shell import Buf, frame, col, light  # noqa: E402,F401
import hl  # noqa: E402

EXT, GARAGE = "ext_house", "garage"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------ heights and roof planes (absolute z)
GRADE = -0.45                 # ground at the house, everything goes BURY below it
BURY = 0.20
SHEATH, SIDING, TRIM = 0.085, 0.1035, 0.116
OUT = 0.10                    # nominal outside face

K, RY, RZ = 10 / 12, 5.9, 11.2                 # main roof, deck top: z = RZ - K * |y - RY|
OH, RAKE = 0.45, 0.20                          # overhang beyond OUT at eaves and at the gable ends
DROP = 0.20                                    # vertical distance from deck top to soffit
Y_S, Y_N = -OUT - OH, 11.8 + OUT + OH          # fascia planes of the main roof
X_W, X_E = -OUT - RAKE, 16 + OUT + RAKE        # rake planes of the main roof
def main_z(y): return RZ - K * abs(y - RY)
CX = 2.3                                       # front cross-gable 12:12, ridge along Y
CHW = CX - X_W                                 # half width at the eave
CZ = main_z(Y_S) + CHW                         # its valleys start exactly in the eave corners
def cross_z(x): return CZ - abs(x - CX)
def valley_half(y): return CZ - main_z(y)      # half width of the cross-gable where it meets the main roof
Y_CROSS = RY - (RZ - CZ) / K                   # here the cross ridge dies into the main roof
GK, GY, GZ = 4 / 12, 4.8, 2.95 + 3.6 * 4 / 12  # garage roof 4:12 (win_hall_e, sill 4.20, sits right above its ridge)
GOH, GDROP = 0.40, 0.17
GY_S, GY_N, GX_E = 1.2 - OUT - GOH, 8.4 + OUT + GOH, 23 + OUT + 0.30
def garage_z(y): return GZ - GK * abs(y - GY)
FRIEZE_Z = 5.75                                # underside of the frieze = heads of the F2 windows
PK, PZ, PY = 2.5 / 12, 3.45, -2.72             # porch roof: z = PZ + PK * (y + OUT), eave plane at PY
PX0, PX1 = 4.36, 16.26
def porch_z(y): return PZ + PK * (y + OUT)
DECK_Z = -0.02

def norm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / l for c in v)
def add(*terms):
    """Sum of (scalar, vector) pairs."""
    return tuple(sum(s * v[i] for s, v in terms) for i in range(3))
def neg(v): return tuple(-c for c in v)

# ------------------------------------------------------------------ outside wall faces
class Face:
    """Outside of a wall. u runs to the RIGHT when you stand outside and look at it, d = metres outwards from the centre line."""
    T = {"S": (1, 0), "N": (-1, 0), "E": (0, 1), "W": (0, -1)}

    def __init__(self, side, line, house=None, walls=()):
        self.side, self.line = side, line
        self.t = self.T[side]; self.ax = 0 if side in "SN" else 1; self.sg = self.t[self.ax]
        self.n = (self.t[1], -self.t[0], 0.0); self.tv = (self.t[0], self.t[1], 0.0)
        self.ops = []
        for o in (house or {}).get("openings", ()):
            if o["wall"] in walls:
                a, b = sorted((self.u(o["from"]), self.u(o["to"]))); self.ops.append((a, b, o["sill"], o["head"], o))

    def u(self, c): return c * self.sg
    def p(self, u, d, z):
        o = self.line + d * self.n[1 - self.ax]
        return (u * self.sg, o, z) if self.ax == 0 else (o, u * self.sg, z)
    def M(self):
        """Local x = u, y = outwards, z = up."""
        return frame(self.p(0, 0, 0), self.tv, self.n, Z)
    def box(self, buf, u0, u1, z0, z1, d0, d1, mat, bev=0.002, seed=None, skip="-y", grain=None):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4: buf.box((u0, d0, z0), (u1, d1, z1), mat, bev, grain, seed, self.M(), skip)
    def holes(self, grow=0.0): return [(a - grow, b + grow, c - grow, d + grow) for a, b, c, d, _ in self.ops]
    def rect(self, u0, u1): return lambda z: [(u0, u1)]

def clip(t, lo, hi):
    """Clip a trapezoid (left, right at the bottom, left, right at the top) to lo..hi. None when nothing is left."""
    r = []
    for a, b in ((t[0], t[1]), (t[2], t[3])):
        a, b = max(a, lo), min(b, hi)
        if b < a: a = b = min(max(a, lo), hi)
        r += [a, b]
    return tuple(r) if max(r[1] - r[0], r[3] - r[2]) > 1e-4 else None

def traps(spans, a, b):
    """Trapezoids of a region between two heights. spans(z) -> [(u0, u1), ...]."""
    A, B = spans(a + 1e-6), spans(b - 1e-6)
    if len(A) != len(B): A = B = spans((a + b) / 2)
    return [(p[0], p[1], q[0], q[1]) for p, q in zip(A, B) if max(p[1] - p[0], q[1] - q[0]) > 1e-4]

def without(ts, holes, a, b):
    """Take the rectangles that are open between a and b out of the trapezoids."""
    m = (a + b) / 2
    for u0, u1, z0, z1 in holes:
        if z0 < m < z1: ts = [q for t in ts for q in (clip(t, -1e9, u0), clip(t, u1, 1e9)) if q]
    return ts

def levels(a, b, holes):
    return sorted({a, b} | {z for h in holes for z in h[2:4] if a + 1e-4 < z < b - 1e-4})

EXPO, LIP = 0.1524, 0.012     # 6 inch exposure, 12 mm step at every butt
def lap(buf, F, z0, z1, spans, holes=(), mat="ext_lap", seed=1, length=3.66):
    """Lap siding: real boards of about 3.66 m that lean out 12 mm at the foot, with an eased lower edge and butt joints.
    U runs across the board from its foot: ext_lap has 8 courses per tile, with the shade under the next lip in its occlusion map."""
    r = random.Random(seed); z = z0; b = 0.0014; prev = 0.0
    lo = min(s[0] for q in (z0 + 0.01, z1 - 0.01, (z0 + z1) / 2) for s in spans(q)); hi = max(s[1] for q in (z0 + 0.01, z1 - 0.01, (z0 + z1) / 2) for s in spans(q))
    nf = norm(add((1, F.n), (LIP / EXPO, Z)))
    while z < z1 - 0.004:
        zt = min(z + EXPO, z1); shift = r.uniform(0.35, length)
        while abs(shift - prev) < 0.4: shift = r.uniform(0.35, length)
        prev = shift; j = lo + shift - length; zs = levels(z, zt, holes)
        while j < hi:
            j0, j1 = j + 0.0006, j + length - 0.0006; j += length
            if j1 <= lo or j0 >= hi: continue
            dd = r.gauss(0, 0.00035); ou, ov = r.randrange(8) * EXPO, r.uniform(0, 2); tw = r.gauss(0, 0.0004)
            dep = lambda q, u: SIDING + dd + tw * (u - j0) / length - (q - z) / EXPO * LIP
            for a, c in zip(zs, zs[1:]):
                first = a == z
                for t in without([q for q in (clip(t, j0, j1) for t in traps(spans, a, c)) if q], holes, a, c):
                    a2 = a + b if first else a
                    P = [(t[0], a2), (t[1], a2), (t[3], c), (t[2], c)]
                    buf.face([F.p(u, dep(q, u), q) for u, q in P], nf, [(q - z + ou, u + ov) for u, q in P], mat)
                    if first and t[1] - t[0] > 1e-3:
                        d0, d1 = dep(z, t[0]), dep(z, t[1]); uv = lambda k: [(k, t[0] + ov), (k, t[1] + ov), (k - 0.002, t[1] + ov), (k - 0.002, t[0] + ov)]
                        nd = (0, 0, -1)
                        buf.face([F.p(t[0], d0, a2), F.p(t[1], d1, a2), F.p(t[1], d1 - b, z), F.p(t[0], d0 - b, z)], [nf, nf, nd, nd], uv(ou + 0.003), mat)
                        buf.face([F.p(t[0], d0 - b, z), F.p(t[1], d1 - b, z), F.p(t[1], SHEATH, z), F.p(t[0], SHEATH, z)], nd, uv(ou + 0.004), mat)
        z += EXPO

def prism(buf, O, ex, ey, n, pts, t0, t1, mat, bev=0.002, along=None, seed=None, back=False):
    """Board with any outline: points (x, y) in the frame O + x*ex + y*ey, thickness from t0 to t1 along n, eased front edges.
    along: 2D direction of the grain (default: the longest edge)."""
    m = len(pts); area = sum(pts[i][0] * pts[(i + 1) % m][1] - pts[(i + 1) % m][0] * pts[i][1] for i in range(m))
    if area < 0: pts = pts[::-1]
    if along is None:
        e = max(((pts[(i + 1) % m][0] - pts[i][0], pts[(i + 1) % m][1] - pts[i][1]) for i in range(m)), key=lambda d: math.hypot(*d)); along = e
    l = math.hypot(*along); gx, gy = along[0] / l, along[1] / l; ou = ov = 0.0
    if seed is not None: r = random.Random(seed); ou, ov = r.uniform(0, 5), r.uniform(0, 5)
    uv = lambda p, k=0.0: (p[0] * gy - p[1] * gx + ou + k, p[0] * gx + p[1] * gy + ov)
    pos = lambda p, t: add((1, O), (p[0], ex), (p[1], ey), (t, n))
    L = []
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]; q = math.dist(a, b) or 1; nx, ny = (b[1] - a[1]) / q, -(b[0] - a[0]) / q
        L.append((nx, ny, nx * a[0] + ny * a[1] - bev))
    ins = []
    for i in range(m):
        (a, b, c), (d, e, f) = L[i - 1], L[i]; det = a * e - b * d
        ins.append(((c * e - b * f) / det, (a * f - c * d) / det) if abs(det) > 1e-6 else (pts[i][0] - L[i][0] * bev, pts[i][1] - L[i][1] * bev))
    front = [range(m)] if m < 5 else cs.tessellate_polygon([[Vector((p[0], p[1], 0)) for p in ins]])      # may be concave
    for f in front: buf.face([pos(ins[i], t1) for i in f], n, [uv(ins[i]) for i in f], mat)
    for i in range(m):
        j = (i + 1) % m; s = add((L[i][0], ex), (L[i][1], ey))
        if bev: buf.face([pos(ins[i], t1), pos(ins[j], t1), pos(pts[j], t1 - bev), pos(pts[i], t1 - bev)], [n, n, s, s], [uv(ins[i]), uv(ins[j]), uv(pts[j]), uv(pts[i])], mat)
        buf.face([pos(pts[i], t1 - bev), pos(pts[j], t1 - bev), pos(pts[j], t0), pos(pts[i], t0)], s, [uv(pts[i]), uv(pts[j]), uv(pts[j], 0.02), uv(pts[i], 0.02)], mat)
    if back: buf.face([pos(p, t0) for p in pts], neg(n), [uv(p) for p in pts], mat)

def plank(buf, F, pts, d0, d1, mat="ext_trim", bev=0.002, seed=None, back=False):
    """prism() on a wall face: outline points (u, z)."""
    prism(buf, F.p(0, 0, 0), F.tv, Z, F.n, pts, d0, d1, mat, bev, None, seed, back)

def sheath(buf, F, outline, holes, mat="ext_trim"):
    """Closed wall skin behind the siding with holes (give them 16 mm larger than the openings: the jambs are 14 mm thick) and their returns."""
    U0, U1, zmin = min(u for u, _ in outline), max(u for u, _ in outline), min(z for _, z in outline)
    H = [(a, b, c, d) for a, b, c, d in holes if a > U0 and b < U1]; low = [h for h in H if h[2] < zmin + 1e-3]; H = [h for h in H if h not in low]      # a door that starts below the skin (garage: 0.87 m) cuts a notch into its lower edge. As a hole it left 1 mm of skin, a white line across the open door
    for a, b, c, d in low:
        for i, (p, q) in enumerate(zip(outline, outline[1:] + outline[:1])):
            if abs(p[1] - zmin) < 1e-6 and abs(q[1] - zmin) < 1e-6 and min(p[0], q[0]) <= a and b <= max(p[0], q[0]): u, v = (a, b) if p[0] < q[0] else (b, a); outline = outline[:i + 1] + [(u, zmin), (u, d), (v, d), (v, zmin)] + outline[i + 1:]; break
        else: H.append((a, b, zmin + 1e-3, d)); continue
        for (u0, z0), (u1, z1), nn in (((a, zmin), (a, d), F.tv), ((b, zmin), (b, d), neg(F.tv)), ((a, d), (b, d), (0, 0, -1))): buf.face([F.p(u0, SHEATH, z0), F.p(u1, SHEATH, z1), F.p(u1, 0.03, z1), F.p(u0, 0.03, z0)], nn, [(0, 0), (0, 1), (0.05, 1), (0.05, 0)], mat)
    buf.poly(F.p(0, SHEATH, 0), F.tv, Z, F.n, outline, [[(a, c), (b, c), (b, d), (a, d)] for a, b, c, d in H], mat)
    for a, b, c, d in H:
        for (u0, z0), (u1, z1), nn in (((a, c), (a, d), F.tv), ((b, c), (b, d), neg(F.tv)), ((a, d), (b, d), (0, 0, -1)), ((a, c), (b, c), Z)):
            buf.face([F.p(u0, SHEATH, z0), F.p(u1, SHEATH, z1), F.p(u1, 0.03, z1), F.p(u0, 0.03, z0)], nn, [(0, 0), (0, 1), (0.05, 1), (0.05, 0)], mat)

MOULD, CAS = 0.055, 0.088     # black brick mould of the openings module (edge to 55 mm outside the opening), then this white casing
def casing(buf, F, op, seed=0, top=None, w=CAS, head=0.105, sill=True, z0=None):
    """White casing around the black brick mould: legs, head with a cap, sub-sill under the window's own nose. top: limit of the head (frieze above).
    Returns the rectangle the siding leaves out."""
    a, b, c, d = op[:4]; c = c if z0 is None else z0; i, o = MOULD - 0.015, MOULD + w; mat = "ext_trim"; zt = d + MOULD + head; zt = zt if top is None else min(zt, top)
    F.box(buf, a - o, a - i, c - (0.024 if sill else 0), min(zt, d + i), SHEATH, TRIM, mat, seed=seed + 1); F.box(buf, b + i, b + o, c - (0.024 if sill else 0), min(zt, d + i), SHEATH, TRIM, mat, seed=seed + 2)
    if zt - d - i > 0.012:
        F.box(buf, a - o - 0.010, b + o + 0.010, d + i, zt, SHEATH, TRIM + 0.005, mat, seed=seed + 3)
        if top is None or zt < top - 1e-4: F.box(buf, a - o - 0.028, b + o + 0.028, zt, zt + 0.017, SHEATH, TRIM + 0.028, mat, 0.004, seed=seed + 4)
    if sill: F.box(buf, a - o - 0.012, b + o + 0.012, c - 0.072, c - 0.024, SHEATH, TRIM + 0.014, mat, 0.003, seed=seed + 5)
    return (a - o + 0.02, b + o - 0.02, c - 0.05 if sill else c - 1.0, zt - 0.02)

def louver(buf, F, u0, u1, z0, z1, pitch=0.052, mat="ext_trim"):
    """Gable vent: flat casing, sloped blades, dark screen behind."""
    w = 0.075
    for a, b, c, d in ((u0 - w, u0, z0 - w, z1 + w), (u1, u1 + w, z0 - w, z1 + w), (u0, u1, z1, z1 + w), (u0, u1, z0 - w, z0)): F.box(buf, a, b, c, d, SHEATH, TRIM + 0.004, mat)
    F.box(buf, u0 - w - 0.02, u1 + w + 0.02, z0 - w - 0.03, z0 - w, SHEATH, TRIM + 0.03, mat, 0.004)
    buf.quad([F.p(u0, 0.045, z0), F.p(u1, 0.045, z0), F.p(u1, 0.045, z1), F.p(u0, 0.045, z1)], F.n, "ext_dark")
    k = max(1, round((z1 - z0) / pitch)); g = (z1 - z0) / k
    for i in range(k):                                  # blade: high inside, low outside
        z = z0 + i * g; prism(buf, F.p(u0, 0, 0), F.n, Z, neg(F.tv), [(0.050, z + g * 1.02), (0.106, z + g * 0.18), (0.110, z + g * 0.30), (0.056, z + g * 1.20)], -(u1 - u0), 0.0, mat, 0.0008, along=(1, 0))

def wall_cols(ctx, parent, F, u0, u1, z0, z1, room=EXT, d0=0.0, d1=0.10):
    """Box colliders of a wall face with its openings left free."""
    us = sorted({u0, u1} | {min(max(x, u0), u1) for o in F.ops for x in o[:2]})
    for a, b in zip(us, us[1:]):
        if b - a < 2e-3: continue
        z = z0
        for lo, hi in sorted((o[2], o[3]) for o in F.ops if o[0] < (a + b) / 2 < o[1] and o[3] > z0 and o[2] < z1) + [(z1, z1)]:
            if lo - z > 2e-3:
                p, q = F.p(a, d0, z), F.p(b, d1, min(lo, z1)); col(ctx, parent, [min(p[i], q[i]) for i in range(3)], [max(p[i], q[i]) for i in range(3)], room)
            z = max(z, hi)

# ------------------------------------------------------------------ sloped planes
class Plane:
    """Inclined plane: u level, s up the slope, h along the outward normal."""
    def __init__(self, O, eu, es):
        self.O, self.eu, self.es = O, norm(eu), norm(es); e, s = self.eu, self.es
        self.n = (e[1] * s[2] - e[2] * s[1], e[2] * s[0] - e[0] * s[2], e[0] * s[1] - e[1] * s[0])
    def p(self, u, s, h=0.0): return add((1, self.O), (u, self.eu), (s, self.es), (h, self.n))
    def M(self): return frame(self.O, self.eu, self.es, self.n)
    def flipped(self, h):
        """The underside at distance h below: same u and s, normal turned down."""
        q = Plane(self.p(0, 0, -h), self.eu, self.es); q.n = neg(self.n); return q

SH = 0.143                    # shingle exposure 5 5/8 in
def shingles(buf, P, s0, s1, spans, holes=(), seed=3, mat="ext_shingle", start=0):
    """Architectural shingles: every course is a row of thick tabs over a darker base layer, each with its own patch of the 8-row texture."""
    r = random.Random(seed); s = s0; row = start
    while s < s1 - 0.004:
        t1 = min(s + SH, s1); f = (t1 - s) / SH; T = without(traps(spans, s, t1), holes, s, t1)
        if T:
            lo = min(min(t[0], t[2]) for t in T); hi = max(max(t[1], t[3]) for t in T); u = lo - r.uniform(0, 0.25); tab = r.random() < 0.6
            while u < hi:
                w = r.uniform(0.10, 0.27) if tab else r.uniform(0.07, 0.19)
                hb, ht = (0.0112, 0.0048) if tab else (0.0062, 0.0008); hb += r.uniform(-0.0006, 0.0010); ht = hb + (ht - hb) * f
                v = (r.randrange(6) if tab else 6 + r.randrange(2)) * SH; ru = r.uniform(0, 2.288); nf = norm(add((1, P.n), ((hb - ht) / (t1 - s), P.es)))
                for t in T:
                    c = clip(t, u, u + w)
                    if not c: continue
                    Q = [(c[0], s, hb), (c[1], s, hb), (c[3], t1, ht), (c[2], t1, ht)]
                    buf.face([P.p(*q) for q in Q], nf, [(q[0] + ru, q[1] - s + v + 0.0005) for q in Q], mat)
                    if c[1] - c[0] > 1e-3: buf.face([P.p(c[0], s, 0), P.p(c[1], s, 0), P.p(c[1], s, hb), P.p(c[0], s, hb)], neg(P.es), [(c[0] + ru, v), (c[1] + ru, v), (c[1] + ru, v + hb), (c[0] + ru, v + hb)], mat)
                u += w; tab = not tab
        s += SH; row += 1

def ridge(buf, A, B, k, lift=0.0, seed=5, mat="ext_shingle", half=0.160):
    """Hip and ridge caps from A to B, butts facing A. k: slope of both sides (rise over run). lift: height of a ridge vent under the caps."""
    r = random.Random(seed); d = norm(add((1, B), (-1, A))); L = math.dist(A, B); side = norm((d[1], -d[0], 0)); c = 1 / math.sqrt(1 + k * k)
    down = [add((sg * c, side), (-k * c, Z)) for sg in (-1, 1)]; nr = [norm(add((sg * k * c, side), (c, Z))) for sg in (-1, 1)]
    nose = add((c * 0.030 * k, (0, 0, -1)))                     # the bend takes the peak off
    n = math.ceil(L / SH); g = L / n
    if lift:                                                    # ridge vent body: dark slot under the caps
        for q, m in zip(down, nr):
            e = [add((1, X_), (0.125, q), (hh, m)) for X_ in (A, B) for hh in (0.004, lift)]
            buf.face([e[0], e[2], e[3], e[1]], q, [(0, 0), (L, 0), (L, 0.02), (0, 0.02)], "ext_dark")
    for i in range(n):
        hb, ht = lift + 0.026 + r.uniform(-0.002, 0.002), lift + 0.011; v = r.randrange(6) * SH; ru = r.uniform(0, 2.2); P = []
        for t, h in ((i * g, hb), ((i + 1) * g, ht)):
            o = add((1, A), (t, d)); P.append([add((1, o), (half, down[0]), (h, nr[0])), add((1, o), (0.03, down[0]), (h, nr[0])), add((1, o), (0.55, nose), (h, Z)), add((1, o), (0.03, down[1]), (h, nr[1])), add((1, o), (half, down[1]), (h, nr[1]))])
        N = [nr[0], nr[0], Z, nr[1], nr[1]]; w = [0, half - 0.03, half, half + 0.03, 2 * half]
        for j in range(4):
            buf.face([P[0][j], P[0][j + 1], P[1][j + 1], P[1][j]], [N[j], N[j + 1], N[j + 1], N[j]], [(w[j] + ru, v), (w[j + 1] + ru, v), (w[j + 1] + ru, v + g), (w[j] + ru, v + g)], mat)
            q = 0.017; Q = [P[0][j], P[0][j + 1], add((1, P[0][j + 1]), (-q, N[j + 1])), add((1, P[0][j]), (-q, N[j]))]
            buf.face(Q, neg(d), [(w[j] + ru, v), (w[j + 1] + ru, v), (w[j + 1] + ru, v + q), (w[j] + ru, v + q)], mat)
        for sg, e in ((0, 0), (1, 4)):                          # long sides
            buf.face([P[0][e], P[1][e], add((1, P[1][e]), (-0.012, nr[sg])), add((1, P[0][e]), (-0.012, nr[sg]))], down[sg], [(0, v), (g, v), (g, v + 0.012), (0, v + 0.012)], mat)

def boards(buf, P, s0, s1, spans, w=0.089, mat="ext_trim", seed=7, groove=0.0045, length=3.66, holes=(), vent=()):
    """Tongue-and-groove boards along u on the visible side (+n) of a plane. vent: s positions of continuous vent strips that replace a board."""
    r = random.Random(seed); n = max(1, round((s1 - s0) / w)); w = (s1 - s0) / n; g = groove
    for i in range(n):
        a, b = s0 + i * w, s0 + (i + 1) * w; T = without(traps(spans, a, b), holes, a, b)
        if any(a <= q < b for q in vent):                       # three slotted ribs over a dark gap
            for t in T:
                buf.face([P.p(t[0], a, -0.006), P.p(t[1], a, -0.006), P.p(t[3], b, -0.006), P.p(t[2], b, -0.006)], P.n, [(0, 0), (1, 0), (1, w), (0, w)], "ext_dark"); m = 7
                for k in range(m):
                    q0, q1 = a + (k + 0.10) * w / m, a + (k + 0.62) * w / m; c = [(t[0], q0, 0.0), (t[1], q0, 0.0), (t[1], q1, -0.0008), (t[0], q1, -0.0008)]
                    buf.face([P.p(*q) for q in c], P.n, [(q[1], q[0]) for q in c], mat)
            continue
        lo = min(min(t[0], t[2]) for t in T) if T else 0; hi = max(max(t[1], t[3]) for t in T) if T else 0; j = lo - r.uniform(0.2, length - 0.2)
        while j < hi:
            j0, j1 = j + 0.0004, j + length - 0.0004; j += length; ou, ov = r.uniform(0, 7), r.uniform(0, 7); dh = r.uniform(0, 0.0004)
            for t in T:
                c = clip(t, j0, j1)
                if not c: continue
                def q(u, s, h): return P.p(u, s, h)
                la = lambda s: c[0] + (c[2] - c[0]) * (s - a) / w
                ra = lambda s: c[1] + (c[3] - c[1]) * (s - a) / w
                R = [(a, -g * 0.8), (a + g, dh), (b - g, dh), (b, -g * 0.8)]; nn = [norm(add((1, P.n), (-0.8, P.es))), P.n, P.n, norm(add((1, P.n), (0.8, P.es)))]
                for k in range(3):
                    (sa, ha), (sb, hb) = R[k], R[k + 1]
                    buf.face([q(la(sa), sa, ha), q(ra(sa), sa, ha), q(ra(sb), sb, hb), q(la(sb), sb, hb)], [nn[k], nn[k], nn[k + 1], nn[k + 1]], [(sa + ou, la(sa) + ov), (sa + ou, ra(sa) + ov), (sb + ou, ra(sb) + ov), (sb + ou, la(sb) + ov)], mat)

# ------------------------------------------------------------------ sheet metal
_G_OUT = [(0.0, 0.0), (0.0, -0.085), (0.068, -0.085), (0.071, -0.076), (0.081, -0.057), (0.098, -0.041), (0.108, -0.027), (0.123, -0.019), (0.127, -0.011), (0.127, 0.0)]
_G_IN = [(0.114, 0.0), (0.114, -0.003), (0.1245, -0.003), (0.1245, -0.0095), (0.1215, -0.0165), (0.1065, -0.0245), (0.0965, -0.0385), (0.079, -0.0550), (0.0685, -0.0750), (0.066, -0.0830), (0.002, -0.0830), (0.002, 0.0)]
def gutter(buf, a, b, out, mat="ext_metal_black"):
    """5 inch K-style gutter from a to b (top edge at the back). out: horizontal direction away from the fascia."""
    d = norm(add((1, b), (-1, a)))
    if (-d[1] * out[0] + d[0] * out[1]) < 0: a, b = b, a; d = neg(d)
    buf.sweep([a, b], _G_OUT + _G_IN, mat, sharp=50)
    for p, s in ((a, -1), (b, 1)): buf.poly(add((1, p), (s * 0.0012, d)), out, Z, tuple(s * c for c in d), _G_OUT, [], mat); buf.poly(add((1, p), (-s * 0.001, d)), out, Z, tuple(-s * c for c in d), _G_OUT, [], mat)
    L = math.dist(a, b); n = max(1, round(L / 0.61))
    for i in range(n):                                         # hidden hangers
        p = add((1, a), ((i + 0.5) * L / n, d)); buf.box((0, -0.011, -0.012), (0.122, 0.011, -0.010), "ext_flashing", 0, M=frame(p, out, d, Z))

def _flutes(w=0.076, t=0.051):
    """Corrugated 2 x 3 inch downspout outline: x across the wall, y away from it."""
    f = 0.0035; a, b = w / 2, t / 2; P = []
    for i in range(6): x = -a + 0.006 + (w - 0.012) * i / 5; P.append((x, -b + (f if i % 2 else 0)))
    for i in range(4): y = -b + 0.006 + (t - 0.012) * i / 3; P.append((a - (f if i % 2 else 0), y))
    for i in range(6): x = a - 0.006 - (w - 0.012) * i / 5; P.append((x, b - (f if i % 2 else 0)))
    for i in range(4): y = b - 0.006 - (t - 0.012) * i / 3; P.append((-a + (f if i % 2 else 0), y))
    return P
DOWN = _flutes()
def downspout(buf, path, t, n, straps=(), mat="ext_metal_black"):
    """Downspout along a polyline that stays in the plane of n and Z. t: direction along the wall, n: away from it. straps: heights on the last long run."""
    buf.sweep(path, [(y, x) for x, y in DOWN][::-1], mat, sharp=30, up=t)
    x, y = path[-2][:2] if len(path) > 2 else path[0][:2]
    for z in straps:
        M = frame((x, y, z), t, n, Z); buf.box((-0.041, 0.0245, -0.013), (0.041, 0.0270, 0.013), mat, 0.0006, M=M)
        for s in (-1, 1): buf.box((s * 0.0385, -0.030, -0.013), (s * 0.0410, 0.0265, 0.013), mat, 0.0006, M=M); buf.box((s * 0.040, -0.030, -0.013), (s * 0.068, -0.0275, 0.013), mat, 0.0006, M=M)

def flash(buf, pts, n, mat="ext_flashing"):
    """Single sheet of flashing (planar polygon)."""
    buf.quad(pts, n, mat)

# ------------------------------------------------------------------ stone
def ledgestone(buf, F, u0, u1, z0, z1, seed=11, base=0.060, holes=(), ends=(False, False), cell=0.055):
    """Dry-stacked split-face ledgestone, every stone modelled. base: depth of the wall behind; the mortar bed shows 16 mm in front of it. ends: turn the corner at u0 / u1 (alternating long and short stones)."""
    r = random.Random(seed); rows = random.Random(7); bands = []; z = z0       # same bands on every face, so corners match
    while z < z1 - 1e-6:
        h = rows.uniform(0.085, 0.165); h = z1 - z if z1 - z - h < 0.07 else h; bands.append((z, z + h)); z += h
    bed = base + 0.016; buf.quad([F.p(u0, bed, z0), F.p(u1, bed, z0), F.p(u1, bed, z1), F.p(u0, bed, z1)], F.n, "ext_stone_bed")
    k = 0
    for bi, (a, b) in enumerate(bands):
        e0 = u0 - (0.034 if ends[0] and bi % 2 else 0.0); e1 = u1 + (0.034 if ends[1] and bi % 2 == 0 else 0.0); u = e0
        while u < e1 - 1e-6:
            w = r.uniform(0.32, 0.78); w = e1 - u if e1 - u - w < 0.20 else w; h = b - a
            q = r.random(); parts = [a, b] if h < 0.11 and q < 0.55 else [a, a + h * r.uniform(0.34, 0.66), b] if q < 0.78 or h < 0.13 else [a, a + h * r.uniform(0.26, 0.38), a + h * r.uniform(0.60, 0.74), b]
            for c, d in zip(parts, parts[1:]):
                x = u
                while x < u + w - 1e-6:
                    v = r.uniform(0.14, 0.42); v = u + w - x if u + w - x - v < 0.10 else v
                    for t in without([(x, x + v, x, x + v)], holes, c, d): _stone(buf, F, t[0], t[1], c, d, base, r, k, cell)
                    x += v; k += 1
            u += w

def _stone(buf, F, u0, u1, z0, z1, base, r, k, cell):
    g = 0.0012; u0 += g; u1 -= g; z0 += g; z1 -= g
    if u1 - u0 < 0.02 or z1 - z0 < 0.015: return
    mat = r.choices(("ext_ledge_grey", "ext_ledge_tan", "ext_ledge_dark"), (6, 5, 1.6))[0]
    nx, nz = max(2, round((u1 - u0) / cell)), max(2, round((z1 - z0) / (cell * 0.72))); face = base + r.uniform(0.030, 0.056); ou, ov = r.uniform(0, 3), r.uniform(0, 3); o = Vector((r.uniform(0, 90), r.uniform(0, 90), 0))
    tu, tz = r.gauss(0, 0.020), r.gauss(0, 0.035); G = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, y = i / nx, j / nz; u, z = u0 + (u1 - u0) * x, z0 + (z1 - z0) * y; q = Vector((u * 11, z * 17, 0)) + o
            d = face + cs.noise.noise(q) * 0.012 + cs.noise.noise(q * 2.7) * 0.005 + (x - 0.5) * tu * 0.4 + (y - 0.5) * tz * 0.3
            e = (0.006 if i in (0, nx) else 0) + (0.006 if j in (0, nz) else 0); d -= e * r.uniform(0.3, 1.1)
            if 0 < i < nx: u += r.uniform(-0.12, 0.12) * cell
            G.append((F.p(u, max(d, base + 0.018), z), (u + ou, z + ov)))
    V = lambda i, j: G[j * (nx + 1) + i]
    for j in range(nz):
        for i in range(nx):
            c = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
            for T in ((c[0], c[1], c[2]), (c[0], c[2], c[3])) if (i + j) % 2 else ((c[0], c[1], c[3]), (c[1], c[2], c[3])):
                a, b, d = (Vector(t[0]) for t in T); m = (b - a).cross(d - a); m = m if m.dot(Vector(F.n)) > 0 else -m
                m.normalize(); buf.face([t[0] for t in T], tuple(m * 0.75 + Vector(F.n) * 0.25), [t[1] for t in T], mat)
    rim = [(V(i, 0), V(i + 1, 0), (0, 0, -1)) for i in range(nx)] + [(V(i, nz), V(i + 1, nz), Z) for i in range(nx)] + [(V(0, j), V(0, j + 1), neg(F.tv)) for j in range(nz)] + [(V(nx, j), V(nx, j + 1), F.tv) for j in range(nz)]
    back = lambda p: tuple(F.line + base * F.n[1 - F.ax] if i == 1 - F.ax else p[i] for i in range(3))
    for a, b, n in rim: buf.face([a[0], b[0], back(b[0]), back(a[0])], n, [a[1], b[1], (b[1][0] + 0.03, b[1][1] + 0.03), (a[1][0] + 0.03, a[1][1] + 0.03)], mat)

def root(ctx, name, room=EXT):
    r = ctx.root(name); r["room"] = room; return r
