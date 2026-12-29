"""What one sees from the driver's seat of the Brenner Vale: dash board, steering wheel, vents, keys, door trim, mirror housing, seams. Used by suv_inside_common.py and outside/car_suv.py.
Material "cars_cabin" is one picture (assets-src/generated/car_cabin/make.mjs) with leather, cloth, walnut, brushed metal, seams and marks; "cars_frit" is the dotted print at the edge of the glass.
Names here: "c:lea_dark" = a surface that repeats, uv in metres (a face that is larger than the picture is cut, so the grain keeps its size); "c#keys_l" = a print, uv 0..1.
Seams are not lines of small solids but bands of a picture with groove and thread: they cost 8 triangles for 5.6 cm and do not flicker."""
import json, math
import numpy as np
import cars_common as cc
import carfit_common as fit
from cars_common import Line, line, offset, panel, strip, loft, cap, box, cyl, ball, lathe, tube, sweep, prism, picture, smooth, unit, rounded, fill, steps, rotm, RAD, ROOT

_c = json.load(open(f"{ROOT}/assets-src/generated/car_cabin/cabin_cells.json", encoding="utf-8")); CELL, SIZE = _c["cells"], _c["size"]
CAB, FRIT = "cars_cabin", "cars_frit"

def _clip(poly, axis, s):
    """Convex polygon [(uv, p, n)] cut at every multiple of s along one axis of uv."""
    lo, hi = min(q[0][axis] for q in poly), max(q[0][axis] for q in poly); a, b = math.floor(lo / s + 1e-6), math.ceil(hi / s - 1e-6); out = []; rest = poly
    for k in range(a + 1, b):
        v = k * s; low, high = [], []
        for i, q in enumerate(rest):
            r = rest[(i + 1) % len(rest)]; (low if q[0][axis] <= v else high).append(q)
            if (q[0][axis] <= v) != (r[0][axis] <= v): t = (v - q[0][axis]) / (r[0][axis] - q[0][axis]); m = tuple(q[j] + (r[j] - q[j]) * t for j in range(3)); low.append(m); high.append(m)
        if len(low) > 2: out.append(low)
        rest = high
        if len(rest) < 3: break
    if len(rest) > 2: out.append(rest)
    return out
def _cut(P, N, U, F, s):
    G, extra, new, at = [], [], [], len(P)
    for f in F:
        for ax in (0, 1): pass
        big = np.zeros(len(f), bool)
        for ax in (0, 1): u = U[f][:, :, ax] / s[ax]; big |= np.ceil(u.max(1) - 1e-6) - np.floor(u.min(1) + 1e-6) > 1
        if (~big).any(): G.append(f[~big])
        for row in f[big]:
            for a in _clip([(U[i], P[i], N[i]) for i in row], 0, s[0]):
                for b in _clip(a, 1, s[1]): extra.append(b)
    if not extra: return P, N, U, F
    by = {}
    for b in extra: by.setdefault(len(b), []).append(list(range(at, at + len(b)))); at += len(b); new += b
    return np.concatenate([P, [q[1] for q in new]]), np.concatenate([N, [q[2] for q in new]]), np.concatenate([U, [q[0] for q in new]]), G + [np.array(v, int) for v in by.values()]

class Part(cc.Part):
    """Part of the kit that also knows the names "c:..." and "c#...", and "frit" (u in metres along the edge, v from 0 at the solid side to 1)."""
    def add(self, P, F, N, uv, mat, text=True):
        if mat[:2] == "c:":
            c = CELL[mat[2:]]; s = (c["w"] / c["ppm"], c["h"] / c["ppm"]); self.k += 1; h = (self.seed * 0.7548 + self.k * 0.5698) % 1.0; P, N, uv = np.asarray(P, float), np.asarray(N, float), np.asarray(uv, float) + [h * s[0] * 2, ((h * 7.31) % 2) * s[1]]
            if not len(F): return
            if not isinstance(F, np.ndarray): by = {}; [by.setdefault(len(f), []).append(f) for f in F]; F = [np.array(v, int) for v in by.values()]
            else: F = [F]
            P, N, uv, F = _cut(P, N, uv, F, s); q = (uv / s) % 2.0; q = 0.008 + 0.984 * np.where(q > 1, 2 - q, q); U = np.stack([(c["x"] + q[:, 0] * c["w"]) / SIZE[0], 1 - (c["y"] + (1 - q[:, 1]) * c["h"]) / SIZE[1]], 1)
            for f in F: super().add(P, f, N, U, CAB, False)
            return
        super().add(P, F, N, uv, mat, text)
    def _uv(self, uv, mat, s, text):
        if mat[:2] == "c#": c = CELL[mat[2:]]; u = 1 - uv[:, 0] if s < 0 and text else uv[:, 0]; return np.stack([(c["x"] + np.clip(u, 0, 1) * c["w"]) / SIZE[0], 1 - (c["y"] + (1 - np.clip(uv[:, 1], 0, 1)) * c["h"]) / SIZE[1]], 1), CAB
        if mat == "frit": return np.stack([uv[:, 0], 0.0003 + 0.0252 * uv[:, 1]], 1), FRIT
        return super()._uv(uv, mat, s, text)

# ------------------------------------------------------------------ small tools
WHEEL, TILT = (0.37, -0.475, 0.965), (-65.0, 0.0, 0.0)                    # steering wheel: local z along the column towards the driver, local -y up, local +x to his left
BACK = (0, 0, 180)                                                        # a print on the dash board looks to the rear
quad = np.array([[0, 1, 2, 3]])
def flat(p, pts, n, mat, uv=None):
    pts = np.asarray(pts, float); a = pts[1] - pts[0]; b = pts[-1] - pts[0]; la, lb = np.linalg.norm(a), np.linalg.norm(b); p.add(pts, quad, [n] * 4, uv or [(0, 0), (la, 0), (la, lb), (0, lb)], mat)
def tray(p, x0, x1, y0, y1, z0, z1, mat, skip=""):
    """Open box seen from above and inside."""
    a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1); flat(p, [(*q, z0) for q in (a, b, c, d)], (0, 0, 1), mat)
    for k, (q, r, n) in {"f": (a, b, (0, 1, 0)), "l": (b, c, (-1, 0, 0)), "b": (c, d, (0, -1, 0)), "r": (d, a, (1, 0, 0))}.items():
        if k not in skip: flat(p, [(*q, z0), (*r, z0), (*r, z1), (*q, z1)], n, mat)
def plate(p, outline, holes, z, mat):
    """Level face with holes, seen from above."""
    L = line(("g", outline)); H = [line(("g", h), hole=True) for h in holes]; V, F, _ = fill(L, H, steps(L.q[:, 0].min(), L.q[:, 0].max(), 0.06), steps(L.q[:, 1].min(), L.q[:, 1].max(), 0.06)); p.add(np.column_stack([V, np.full(len(V), z)]), F, [(0, 0, 1)] * len(V), V[:, ::-1] if mat == "c:walnut" else V, mat)
def mark(p, cell, w, at, rot=(0, 0, 0), h=None): c = CELL[cell]; picture(p, "", w, h or w * c["h"] / c["w"], at, rot, "c#" + cell)
def along(P, t):
    """Points at the lengths t of a line."""
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
def stitch(p, A, B, cell, toward, m=2, mat=None, step=None):
    """Band between two lines of points that wears one picture after the other along its length: seams, frit."""
    A, B = np.asarray(A, float), np.asarray(B, float); M = (A + B) / 2; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]); L = step or CELL[cell]["w"] / CELL[cell]["ppm"]; k = max(1, round(s[-1] / L)); t = np.linspace(0, s[-1], k * m + 1)
    a, b, w = (np.stack([np.interp(t, s, Q[:, i]) for i in range(3)], 1) for Q in (A, B, np.broadcast_to(np.asarray(toward, float), A.shape)))
    T = np.gradient(a + b, axis=0); n = unit(np.cross(T, b - a)); n = n * np.where((n * w).sum(1) < 0, -1, 1)[:, None]; i = np.arange(k * m); u = (i % m) / m
    P = np.stack([a[i], a[i + 1], b[i + 1], b[i]], 1).reshape(-1, 3); N = np.stack([n[i], n[i + 1], n[i + 1], n[i]], 1).reshape(-1, 3); z = np.zeros(len(i)); U = np.stack([np.stack([u, z], 1), np.stack([u + 1 / m, z], 1), np.stack([u + 1 / m, z + 1], 1), np.stack([u, z + 1], 1)], 1).reshape(-1, 2)
    if mat: U = U * [L, 1]
    p.add(P, np.arange(len(P)).reshape(-1, 4), N, U, mat or "c#" + cell, False)
def ribbon(p, P, N, cell, lift=0.0007, width=None, m=2):
    """A seam laid along a path on a surface with the normals N."""
    P = np.asarray(P, float); N = unit(np.broadcast_to(np.asarray(N, float), P.shape)); w = width or CELL[cell]["h"] / CELL[cell]["ppm"]; T = unit(np.gradient(P, axis=0)); S = unit(np.cross(N, T)); stitch(p, P - S * w / 2 + N * lift, P + S * w / 2 + N * lift, cell, N, m)
def skin(p, rows, mat, toward=(0, 0.6, 0.8), crease=50): loft(p, np.array(rows), mat, closed=False, toward=toward, crease=crease)
def bead(p, P, r=0.0022, mat="k:satin", n=6): tube(p, P, r, mat, n)
def split(L, z):
    """Outline cut at the heights z (chart v) -> outlines from below to above."""
    P = [tuple(q) for q in L.q]; out = []
    for v in z: lo = cc._half(P, 1, v, -1); hi = cc._half(P, 1, v, 1); out.append(lo[0] if lo else None); P = hi[0]
    return [Line(np.array(q), ["g"] * len(q)) if q else None for q in [*out, P]]

# ------------------------------------------------------------------ dash board. y, z of the section at x = 0; the ends lean back
XE = 0.818                                                                # its ends: 1 to 3 cm beside the door trim
def back(x, y): return y - 0.03 * (abs(x) / 0.785) ** 2
def low(x, z): return z - 0.008 * (abs(x) / 0.785) ** 3
def foot(x): return -(1.036 - 0.253 * x * x)                              # inner edge of the windscreen
HOOD = (0.370, 0.158)                                                     # middle and half width of the place for the instruments: there the pad lies lower, it hid the lower third of them
def row(X, y, z): return np.array([(x, back(x, y), low(x, z) if abs(x - HOOD[0]) > HOOD[1] or not -0.655 < y < -0.585 else min(z, 1.0035)) for x in X])
def vent(p, x, y, z, w, h, blades=5, lean=8, wheel=0, turn=0.0):
    """Air outlet that looks to the rear: metal frame, leaves across, upright vanes behind them, a slider to aim it and a ribbed wheel to close it (wheel = -1 or +1: on which side)."""
    with p.fr((x, y, z), (0, 0, 180 + turn)):
        e = 0.014 if wheel else 0.0; f = lambda w_, h_, r, d, o=0.0: (lambda q: np.column_stack([q[:, 0] + o, np.full(len(q), d), q[:, 1]]))(rounded([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2)], r, 4)); ox = -wheel * e / 2; W, H = w - 0.010 - e, h - 0.009
        loft(p, np.array([f(w, h, 0.009, 0.006), f(w, h, 0.009, -0.0030), f(w - 0.0018, h - 0.0018, 0.0085, -0.0042), f(w - 0.0062, h - 0.0062, 0.007, -0.0042), f(w - 0.0080, h - 0.0080, 0.006, -0.0028)]), "c:brushed", crease=30); loft(p, np.array([f(w - 0.0078, h - 0.0078, 0.006, -0.0014), f(W, H, 0.005, -0.0016, ox)]), "k:gloss", toward=(0, -1, 0))
        if wheel:
            with p.fr((wheel * (w / 2 - 0.0125), 0.0028, 0)):
                q = [(0.0072, -0.0030), (0.0085, -0.0022), (0.0085, 0.0022), (0.0072, 0.0030)]; lathe(p, q, (0, 0, 0), "k:satin", "x", 28, crease=8); [box(p, (0.0046, 0.0012, 0.0012), (0, -0.0085 * math.cos(RAD(a)), 0.0085 * math.sin(RAD(a))), "k:button", 0.0004, (a, 0, 0), seg=1) for a in range(-60, 61, 15)]
        loft(p, np.array([f(W, H, 0.005, -0.0016, ox), f(W, H, 0.005, 0.030, ox)]), "k:gloss", toward=lambda m: [ox, 0, 0] - m * [1, 0, 1]); cap(p, f(W, H, 0.005, 0.030, ox), (0, -1, 0), "k:gap")
        for k in range(blades): box(p, (W - 0.001, 0.0150, 0.0021), (ox, 0.0068, -H / 2 + H * (k + 0.62) / (blades + 0.24)), "k:alloy_dark", 0.0009, (lean, 0, 0), seg=2)
        for k in range(8): box(p, (0.0013, 0.010, H), (ox - W / 2 + W * (k + 0.5) / 8, 0.0215, 0), "k:button", 0.0004, (0, 0, 7), seg=1)
        box(p, (0.0130, 0.0105, 0.0075), (ox, -0.0008, -H / 2 + H * 2.62 / (blades + 0.24)), "k:satin", 0.002, (lean, 0, 0), seg=2); box(p, (0.0085, 0.0012, 0.0012), (ox, -0.0064, -H / 2 + H * 2.62 / (blades + 0.24) - 0.0004), "k:gap", 0.0004, (lean, 0, 0), seg=1)
def dash(c):
    p = c.main; X = np.array(sorted([*np.linspace(-XE, 0.150, 19), *np.linspace(0.590, XE, 6), *(HOOD[0] + s * (HOOD[1] + e) for s in (1, -1) for e in (-0.002, 0.002)), 0.270, 0.320, 0.370, 0.420, 0.470])); T = c.b.T
    # up to the glass, defroster, the soft top, a seam over the whole width, the padded edge
    F = np.array([(x, foot(x), 0.0) for x in X]); g = T.pos(F[:, :2] + [0, 0.018], 0.0056); up = lambda d, z: np.array([(x, foot(x) + d, low(x, z)) for x in X]); a = 0.108
    top = lambda t: np.array([(x, (foot(x) + a) * (1 - t) + back(x, -0.6610) * t, low(x, 1.0500 + 0.0050 * math.sin(math.pi * min(1, t * 1.15)) - 0.0110 * t ** 2.2)) for x in X])
    skin(p, [g, up(0.030, 1.0660), up(0.058, 1.0508), up(0.064, 1.0492)], "c:soft"); skin(p, [up(0.064, 1.0484), up(0.100, 1.0486)], "c:mesh"); [strip(p, up(d, 1.0492), up(d, 1.0480), "k:gap", (0, s, 0.3), closed=False) for d, s in ((0.064, 1), (0.100, -1))]; skin(p, [up(0.100, 1.0492), top(0.0), top(0.12), top(0.35), top(0.6), top(0.82), top(1.0)], "c:soft")
    stitch(p, top(1.0), row(X, -0.6488, 1.0370), "seam_soft", (0, 0.2, 1)); skin(p, [row(X, -0.6488, 1.0370), row(X, -0.628, 1.0325), row(X, -0.606, 1.0240), row(X, -0.588, 1.0125), row(X, -0.576, 0.9990), row(X, -0.5705, 0.9860), row(X, -0.5725, 0.9815), row(X, -0.5850, 0.9800)], "c:lea_dark", (0, 0.8, 0.5))
    # walnut from door to door between two fine metal lines, the vents sit in it; below it a padded band in the leather of the seats
    V = [(-0.814, -0.6575), (-0.146, -0.007), (0.007, 0.146), (0.6575, 0.814)]; at = lambda z: -0.5800 - 0.0006 * max(0.0, 1 - ((z - 0.954) / 0.026) ** 2)          # open behind the vents
    wood = lambda a, b, *z: skin(p, [row(np.array([a, *X[(X > a + 0.004) & (X < b - 0.004)], b]), at(q), q) for q in z], "c:walnut", (0, 1, 0))
    for a, b in zip([-XE, *[v[1] for v in V]], [*[v[0] for v in V], XE]): wood(a, b, 0.9800, 0.9540, 0.9290)
    for a, b in V: wood(a, b, 0.9800, 0.9725); wood(a, b, 0.9345, 0.9290)
    bead(p, row(X, -0.5792, 0.9782)); bead(p, row(X, -0.5786, 0.9290), 0.0024)
    skin(p, [row(X, -0.5850, 0.9275), row(X, -0.5790, 0.9235), row(X, -0.5768, 0.9150), row(X, -0.5764, 0.8850), row(X, -0.5768, 0.8560)], "c:lea_stone", (0, 1, 0)); stitch(p, row(X, -0.5768, 0.8560), row(X, -0.5776, 0.8440), "seam_stone", (0, 1, 0)); skin(p, [row(X, -0.5776, 0.8440), row(X, -0.5800, 0.8320), row(X, -0.5860, 0.8220), row(X, -0.5960, 0.8160)], "c:lea_stone", (0, 1, -0.2))
    for s in (1, -1):                                                     # its ends
        q = [(-0.96, 0.80), (-0.60, 0.80), (-0.596, 0.816), (-0.577, 0.840), (-0.577, 0.915), (-0.585, 0.928), (-0.580, 0.978), (-0.571, 0.986), (-0.588, 1.0125), (-0.6488, 1.037), (foot(XE) + a + 0.024, 1.050)]; cap(p, [(s * XE, back(XE, y), low(XE, z)) for y, z in q], (s, 0, 0), "c:lea_dark")
    lo = [(-0.590, 0.816), (-0.602, 0.770), (-0.632, 0.700), (-0.700, 0.620), (-0.800, 0.570), (-0.960, 0.560)]
    for x in ([-0.786, -0.622], [-0.186, 0.0, 0.20, 0.45, 0.62, 0.786]): skin(p, [row(x, y, z) for y, z in lo], "c:lea_dark", (0, 1, -0.3))
    for s in (1, -1): vent(p, 0.728 * s, back(0.728, -0.5796), low(0.728, 0.9535), 0.150, 0.043, wheel=s, turn=-3.9 * s)
    for s in (1, -1): vent(p, 0.0765 * s, -0.5794, 0.9535, 0.146, 0.043, wheel=-s)
    # climate panel, keys and the sockets under it
    box(p, (0.306, 0.060, 0.270), (0, -0.592, 0.7890), "k:gloss", 0.010, seg=3); bead(p, [(-0.150, -0.5628, 0.7925), (0.150, -0.5628, 0.7925)], 0.0012); zc, yf = 0.838, -0.5615; picture(p, "climate", 0.282, 0.0682, (0, yf, zc), BACK)
    for s, nm in ((1, "temperature knob"), (-1, "temperature knob, right side")):
        x = s * 0.0992; tag = "temp_" + ("l" if s > 0 else "r"); k = c.part(tag, (x, yf, zc - 0.0014), {"joint": "rotary", "axis": "y", "min": -135, "max": 135, "name": nm, "feel": "knob", "detents": list(range(-135, 136, 27)), "part": tag})
        with k.fr((x, yf, zc - 0.0014), (-90, 0, 0)): lathe(k, [(0.0, 0.0198), (0.0120, 0.0198), (0.0135, 0.0215), (0.0165, 0.0215), (0.0178, 0.0203)], (0, 0, 0), "c:brushed", "z", 30); lathe(k, [(0.0178, 0.0203), (0.0188, 0.004), (0.0200, 0.0)], (0, 0, 0), "k:satin", "z", 44, crease=5); box(k, (0.0016, 0.0075, 0.0008), (0, -0.0132, 0.0217), "k:white", 0.0003, seg=1)
    for x in (0.045, 0.012): box(p, (0.0165, 0.006, 0.0085), (x, -0.5605, 0.762), "k:satin", 0.0030, seg=3); box(p, (0.0128, 0.0022, 0.0048), (x, -0.5580, 0.762), "k:gap", 0.0018, seg=2)
    lathe(p, [(0.0132, 0.0), (0.0132, 0.0032), (0.0118, 0.0038), (0.0110, 0.0030), (0.0, 0.0030)], (-0.045, -0.5625, 0.762), "k:satin", "y", 28); mark(p, "usb", 0.036, (-0.005, yf - 0.0001, 0.742), BACK)
    box(p, (0.260, 0.080, 0.006), (0, -0.590, 0.7060), "k:rubber", 0.002); box(p, (0.264, 0.0028, 0.010), (0, -0.5535, 0.7090), "c:brushed", 0.0012)          # shelf for a phone
    st = c.part("start", (0.232, -0.5815, 0.884), {"joint": "press", "axis": "-y", "depth": 0.003, "name": "start button", "feel": "button", "part": "start"}); cyl(st, 0.0170, 0.012, (0.232, -0.5875, 0.884), "k:button", "y", 28, bev=0.0015); picture(st, "start", 0.0310, 0.0310, (0.232, -0.5752, 0.884), BACK); lathe(p, [(0.0178, 0.0), (0.0178, 0.0085), (0.0205, 0.0090), (0.0222, 0.0075), (0.0225, 0.0)], (0.232, -0.5850, 0.884), "c:brushed", "y", 32)
    hz = c.part("hazard", (0.0, -0.5615, 0.888), {"joint": "press", "axis": "-y", "depth": 0.003, "name": "hazard lights", "feel": "button", "part": "hazard"}); box(hz, (0.040, 0.010, 0.0250), (0.0, -0.5630, 0.888), "k:button", 0.002); picture(hz, "hazard", 0.036, 0.0224, (0.0, -0.5576, 0.888), BACK)
    # the screen stands behind the edge, 9 degrees back
    S = (0.0, -0.578, 1.075); R = (-9, 0, 180); box(p, (0.270, 0.0125, 0.1610), S, "k:gloss", 0.0055, R, seg=4, rc=0.010); box(p, (0.2715, 0.0055, 0.1625), tuple(np.array(S) + rotm(R) @ np.array([0, 0.0022, 0])), "c:brushed", 0.002, R, seg=2, rc=0.0105); box(p, (0.110, 0.048, 0.064), (0, -0.612, 1.016), "k:gloss", 0.012, seg=3); sc = c.part("screen", S, {"part": "screen", "name": "car screen"}); n = rotm(R) @ np.array([0, -0.0076, 0]); picture(sc, "", 0.252, 0.1418, tuple(np.array(S) + n), R, "screen_black")
    hoodlet(c)
    # glove box: a cave with the papers in it, the lid turns about its lower edge
    tray(p, -0.618, -0.190, -0.880, -0.600, 0.690, 0.812, "c:soft", "b"); [flat(p, [(-0.640, -0.880, z), (-0.140, -0.880, z), (-0.140, -0.5830, z), (-0.640, -0.5920, z)], (0, 0, n), "k:trim_dark") for z, n in ((0.8126, -1), (0.8130, 1))]; box(p, (0.150, 0.195, 0.017), (-0.330, -0.745, 0.6995), "k:paper", 0.002); picture(p, "manual", 0.150, 0.195, (-0.330, -0.745, 0.7083), (-90, 0, 180)); box(p, (0.105, 0.165, 0.008), (-0.505, -0.745, 0.695), "k:paper", 0.001); picture(p, "map", 0.105, 0.165, (-0.505, -0.745, 0.6993), (-90, 0, 180))
    g = c.part("glovebox", (-0.404, -0.640, 0.688), {"joint": "hinge", "axis": "-x", "min": 0, "max": 58, "name": "glove box", "feel": "lid", "gravity": False, "mass": 0.8, "friction": 1.2, "damping": 3.5, "hold": 14, "part": "glovebox"}); ys = [(-0.594, 0.8115), (-0.5865, 0.803), (-0.594, 0.760), (-0.620, 0.700), (-0.634, 0.686), (-0.650, 0.694), (-0.632, 0.735), (-0.606, 0.800)]
    loft(g, np.array([[(x, back(x, y), z) for y, z in ys] for x in (-0.6175, -0.50, -0.38, -0.27, -0.1905)]), "c:lea_dark", caps=(True, True), crease=40); box(g, (0.095, 0.010, 0.022), (-0.404, -0.594, 0.782), "c:brushed", 0.004, (-18, 0, 0)); box(g, (0.080, 0.004, 0.010), (-0.404, -0.5885, 0.778), "k:gap", 0.0015, (-18, 0, 0), seg=1); q = np.array([(x, back(x, -0.5925), 0.7655) for x in np.linspace(-0.610, -0.198, 9)]); ribbon(g, q, (0, 1, -0.17), "row_dark", 0.0012)
    # column shroud, hood release, the light switch on its plate, plates and marks one finds in every car
    with p.fr(WHEEL, TILT): loft(p, np.array([[(w * math.cos(t), 0.006 + h * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 25)[:-1]] for z, w, h in ((-0.235, 0.060, 0.058), (-0.140, 0.062, 0.058), (-0.060, 0.056, 0.052), (-0.046, 0.053, 0.050), (-0.040, 0.046, 0.044))]), "c:soft", caps=(False, True))
    hr = c.part("hood_release", (0.655, -0.700, 0.660), {"joint": "press", "axis": "-y", "depth": 0.010, "name": "hood release", "feel": "button", "part": "hood_release"}); box(hr, (0.060, 0.030, 0.014), (0.655, -0.680, 0.640), "k:button", 0.004)
    y = back(0.690, -0.5764); box(p, (0.076, 0.007, 0.066), (0.690, y, 0.8925), "k:gloss", 0.0032, (0, 0, -3.9), seg=2, rc=0.007); picture(p, "lightstalk", 0.054, 0.018, (0.690, y + 0.0040, 0.9145), (0, 0, 180 - 3.9))
    v = np.array([(0.560, foot(0.56) + 0.0600, 0.0)]); mark(p, "vin", 0.062, (0.560, float(v[0, 1]) - 0.012, 1.0595), (-62, 0, 0))          # number of the car at the foot of the glass, read from outside
def hoodlet(c):
    """Hood over the instruments: leather with a seam behind its rolled edge, metal rings round the two dials."""
    p = c.main; x0 = 0.370; m = 37; a = np.linspace(math.pi, 0, 73)
    def arch(w, h, y, z): q = np.stack([x0 + w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.7, np.full(73, y), z + h * np.sin(a) ** 0.75], 1); s = np.linalg.norm(np.diff(q, axis=0), axis=1).sum(); return along(q, np.linspace(0, s, m))
    out = lambda q: q - [x0, -0.7, 0.98]; A = [arch(0.150, 0.012, -0.800, 1.040), arch(0.168, 0.060, -0.700, 1.030), arch(0.172, 0.086, -0.625, 1.016), arch(0.1722, 0.0885, -0.6060, 1.0115)]; B = arch(0.1715, 0.0892, -0.5935, 1.0082); L = [B, arch(0.1705, 0.0888, -0.5820, 1.006), arch(0.1685, 0.0865, -0.5765, 1.006), arch(0.1655, 0.0833, -0.5765, 1.006), arch(0.1640, 0.0818, -0.5810, 1.006)]
    loft(p, np.array(A), "c:lea_dark", closed=False, toward=out, crease=50); stitch(p, A[-1], B, "seam_dark", out(B), 4); loft(p, np.array(L), "c:lea_dark", closed=False, toward=lambda q: q - [x0, -0.60, 1.045], crease=70)
    loft(p, np.array([L[-1], arch(0.150, 0.070, -0.648, 1.012)]), "c:soft", closed=False, toward=lambda q: [x0, -0.6, 0.98] - q); flat(p, [(x0 - 0.150, -0.648, 1.012), (x0 + 0.150, -0.648, 1.012), (x0 + 0.165, -0.580, 1.006), (x0 - 0.165, -0.580, 1.006)], (0, 0, 1), "c:soft"); cl = c.part("cluster", (x0, -0.643, 1.045), {"part": "cluster"}); picture(cl, "", 0.250, 0.0660, (x0, -0.645, 1.0465), (0, 0, 180), "screen_black"); cap(p, arch(0.151, 0.071, -0.6485, 1.011), (0, 1, 0), "k:gap")
    for s in (1, -1): lathe(p, [(0.0283, 0.0), (0.0283, 0.0052), (0.0292, 0.0062), (0.0302, 0.0052), (0.0306, 0.0)], (x0 + 0.079 * s, -0.6447, 1.0425), "k:chrome", "y", 48)

# ------------------------------------------------------------------ steering wheel. Local frame: z along the column to the driver, -y up, +x to his left
def steering(c):
    p = c.main; w = c.part("steering_wheel", WHEEL, {"joint": "rotary", "axis": "z", "min": -430, "max": 430, "name": "steering wheel", "feel": "knob", "mass": 1.4, "friction": 6, "damping": 3.2, "hand": 45, "spring": 0, "part": "steering_wheel"}, rot=TILT); r = 0.1835
    grip = lambda t: 0.0010 + 0.0022 * (math.exp(-((math.cos(t) ** 2 - 1) / 0.32) ** 2)) + 0.0016 * math.exp(-((abs(math.cos(t)) - 0.80) / 0.06) ** 2) * (math.sin(t) < 0)          # thicker where the hands lie, a rest for the thumbs at ten and two
    def ring(t, m=16, k=1.0, z=0.0): a = np.linspace(0, 2 * math.pi, m + 1)[:-1]; b = 0.0148 + grip(t); return np.stack([(r + k * b * np.cos(a)) * math.cos(t), (r + k * b * np.cos(a)) * math.sin(t), z + k * (b + 0.0012) * np.sin(a)], 1)
    with w.fr(WHEEL, TILT):
        ts = np.linspace(0, 2 * math.pi, 73); loft(w, np.array([ring(t) for t in ts]), "c:lea_dark", crease=80)
        q = lambda a, lift: np.array([((r - (0.0148 + grip(t) + lift) * math.cos(a)) * math.cos(t), (r - (0.0148 + grip(t) + lift) * math.cos(a)) * math.sin(t), (0.0160 + grip(t) + lift) * math.sin(a)) for t in ts]); stitch(w, q(RAD(20), 0.0006), q(RAD(48), 0.0006), "cross", np.stack([-np.cos(ts) * 0.8, -np.sin(ts) * 0.8, np.full(73, 0.6)], 1), 3)          # sewn on the inner side, seen from the seat
        for d in (42, 138, 222, 318):                                     # where two pieces of leather meet
            for e, k, mat in ((-0.35, 1.012, "k:gap"), (0.35, 1.012, "k:gap")): t0 = RAD(d + e); loft(w, np.array([ring(t0 - 0.0022, 16, k), ring(t0 + 0.0022, 16, k)]), mat, crease=80)
        for s in (1, -1):                                                 # side spokes: a metal bow around a black field with the keys
            O = np.array([s * 0.1130, 0.0030, 0.0])
            loft(w, np.array([[(s * x, y0 + u * h, z + d) for u, d in ((-1, -0.014), (-1, -0.001), (-0.93, 0.0035), (-0.80, 0.0045), (0.80, 0.0045), (0.93, 0.0035), (1, -0.001), (1, -0.014))] for x, y0, h, z in ((0.060, 0.004, 0.0350, -0.012), (0.085, 0.004, 0.0340, -0.0095), (0.113, 0.003, 0.0310, -0.0065), (0.142, 0.002, 0.0265, -0.0035), (0.1745, 0.000, 0.0230, -0.0010))]), "c:brushed", crease=50)
            loft(w, np.array([[(s * x, y0 + u * h, z + d) for u, d in ((-1, 0.0035), (-0.97, 0.0052), (0.97, 0.0052), (1, 0.0035))] for x, y0, h, z in ((0.0785, 0.004, 0.0260, -0.0100), (0.0800, 0.004, 0.0275, -0.0100), (0.113, 0.003, 0.0255, -0.0065), (0.1440, 0.002, 0.0205, -0.0033), (0.1455, 0.002, 0.0195, -0.0032))]), "k:gloss", crease=50)
            tilt = s * math.degrees(math.atan2(0.0063, 0.064)); K = O + [0, 0, 0.0]
            with w.fr((K[0], K[1], -0.0065), (0, -tilt, 0)):
                lathe(w, [(0.0218, 0.0040), (0.0218, 0.0066), (0.0210, 0.0074), (0.0200, 0.0068)], (0, 0, 0), "k:gap", "z", 36); mark(w, "keys_l" if s > 0 else "keys_r", 0.0480, (0, 0, 0.0070), (-90, 0, 180)); lathe(w, [(0.0078, 0.0066), (0.0078, 0.0080), (0.0070, 0.0088), (0.0062, 0.0084)], (0, 0, 0), "k:satin", "z", 24)
        loft(w, np.array([[(u * ww, y, z + d) for u, d in ((-1, -0.012), (-1, 0.001), (-0.86, 0.0042), (0.86, 0.0042), (1, 0.001), (1, -0.012))] for y, ww, z in ((0.048, 0.0330, -0.014), (0.085, 0.0250, -0.0115), (0.130, 0.0235, -0.0065), (0.1755, 0.0300, -0.0010))]), "c:brushed", crease=50); loft(w, np.array([[(u * ww, y, z + d) for u, d in ((-1, 0.0030), (-0.9, 0.0052), (0.9, 0.0052), (1, 0.0030))] for y, ww, z in ((0.0700, 0.0130, -0.0125), (0.0720, 0.0150, -0.0123), (0.130, 0.0135, -0.0065), (0.1570, 0.0165, -0.0033), (0.1585, 0.0150, -0.0031))]), "k:gloss", crease=50)
        cyl(w, 0.052, 0.028, (0, 0, -0.050), "c:soft", "z", 28, bev=0.006)
    h = c.part("horn", WHEEL, {"joint": "press", "axis": "-z", "depth": 0.004, "name": "horn", "feel": "button", "part": "horn"}, w, rot=TILT)
    with h.fr(WHEEL, TILT):
        o = rounded([(-0.040, -0.047), (0.040, -0.047), (0.0690, -0.030), (0.0670, 0.026), (0.036, 0.057), (-0.036, 0.057), (-0.0670, 0.026), (-0.0690, -0.030)], 0.024, 5); f = lambda k, z: np.column_stack([o * k, np.full(len(o), z)]); loft(h, np.array([f(1.0, -0.030), f(1.0, -0.0030), f(0.985, 0.0030), f(0.94, 0.0080), f(0.86, 0.0118), f(0.72, 0.0145), f(0.45, 0.0165), f(0.30, 0.0168)]), "c:lea_dark", caps=(False, True), crease=70)
        P = np.vstack([f(0.905, 0.0100), f(0.905, 0.0100)[:1]]); N = unit(np.column_stack([P[:, :2] * 6, np.full(len(P), 1.0)])); ribbon(h, along(P, np.linspace(0, np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), 65)), np.stack([np.interp(np.linspace(0, 1, 65), np.linspace(0, 1, len(N)), N[:, i]) for i in range(3)], 1), "row_dark", 0.0010, m=4)
        # emblem of the Brenner cars: a metal ring with three lines in it like mist in a valley, no letters
        lathe(h, [(0.0165, 0.0160), (0.0165, 0.0188), (0.0173, 0.0196), (0.0188, 0.0196), (0.0196, 0.0188), (0.0198, 0.0160)], (0, 0, 0), "k:chrome", "z", 44); cyl(h, 0.0166, 0.0014, (0, 0, 0.0164), "k:gloss", "z", 36, bev=0.0002)
        for y, k in ((-0.0062, 0.0112), (0.0, 0.0082), (0.0062, 0.0050)): box(h, (2 * k, 0.0021, 0.0016), (0, y, 0.0183), "k:chrome", 0.0007, seg=2, rc=0.0010)          # (local -y is up)
    for s, tag, nm, det, cell in ((1, "turn_signal", "turn signal", [-9, 0, 9], "stalk_l"), (-1, "wiper", "wiper stalk", [0, 7, 14, 21], "stalk_r")):
        k = c.part(tag, WHEEL, {"joint": "rotary", "axis": "z", "min": det[0], "max": det[-1], "name": nm, "feel": "knob_click", "detents": det, "start": 0, "part": tag}, rot=TILT)
        with k.fr(WHEEL, TILT):
            y = 0.004; e = lambda P: np.array([[(s * x, y + a * math.cos(t), -0.095 + 0.10 * (x - 0.05) + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)[:-1]] for x, a, b in P]); loft(k, e(((0.045, 0.0085, 0.0075), (0.085, 0.0090, 0.0070), (0.100, 0.0115, 0.0078), (0.145, 0.0128, 0.0080))), "k:button"); loft(k, e(((0.145, 0.0132, 0.0084), (0.1485, 0.0132, 0.0084))), "k:satin"); loft(k, e(((0.1485, 0.0128, 0.0080), (0.172, 0.0128, 0.0080), (0.176, 0.0118, 0.0070), (0.178, 0.0085, 0.0045))), "k:button", caps=(False, True))
            mark(k, cell, 0.036, (s * 0.122, y, -0.0790), (-90, s * 5.7, 180))
    y = back(0.690, -0.5764) + 0.0035; hd = c.part("headlights", (0.690, -0.606, 0.888), {"joint": "rotary", "axis": "y", "min": 0, "max": 70, "name": "headlights", "feel": "knob_click", "detents": [0, 35, 70], "part": "headlights"})
    with hd.fr((0.690, y, 0.8835), (-90, 0, 0)): lathe(hd, [(0.0, 0.0125), (0.0120, 0.0125), (0.0140, 0.0140), (0.0158, 0.0140), (0.0170, 0.0125)], (0, 0, 0), "c:brushed", "z", 28); lathe(hd, [(0.0170, 0.0125), (0.0176, 0.0030), (0.0185, 0.0)], (0, 0, 0), "k:satin", "z", 40, crease=5); box(hd, (0.0016, 0.0070, 0.0008), (0, -0.0110, 0.0141), "k:white", 0.0003, seg=1)

# ------------------------------------------------------------------ door trim: what lies inside of the painted frame. s: side, f: front door
def door_trim(c, d, lo, S, f, s, sill):
    dep = 0.085; q = [v for v in lo.q if abs(v[1] - sill(v[0]) + 0.024) < 0.003]; ya, yb = min(v[0] for v in q), max(v[0] for v in q); inn = lambda y, z, e=0.0: S.pos(np.stack([np.asarray(y, float), np.broadcast_to(np.asarray(z, float), np.shape(y))], 1), dep + e)
    z1, z2, z3 = 0.600, 0.868, 0.912; bands = split(lo, (z1, z2, z3))
    for L, mat in zip(bands, ("c:lea_dark", "c:lea_stone", "c:walnut", "c:lea_dark")): panel(d, S, L, mat, step=(0.12, 0.08), lift=-dep, inside=True) if L else None
    span = lambda z: (lambda P: (min(P) + 0.004, max(P) - 0.004))([a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(lo.q, np.roll(lo.q, -1, 0)) if (a[1] - z) * (b[1] - z) < 0])
    for z, r in ((z2, 0.0024), (z3, 0.0024), (z1, 0.0016)): a, b = span(z); bead(d, inn(np.linspace(a, b, 13), z), r, "k:satin" if z > 0.7 else "k:gap")
    a, b = span(0.845); y = np.linspace(a, b, 25); P = inn(y, 0.846); ribbon(d, P, (-1, 0, 0), "seam_stone", 0.0010); a, b = span(0.985); y = np.linspace(a, b, 25); ribbon(d, inn(y, sill(y) - 0.062), (-1, 0, 0), "seam_dark", 0.0010)
def armrest(c, d, P, ya, yb, zt, f, s):
    """Padded rest with the hollow one pulls the door shut with; the seam runs round its top."""
    R = [];
    for y in np.linspace(ya, yb, 15): t = (y - ya) / (yb - ya); w = 0.064 * (0.30 + 0.70 * min(1, 5 * min(t, 1 - t) + 0.12)); z = zt(t); xx = P(y, 0.74)[0]; R.append([(xx + 0.004, y, z), (xx - w * 0.55, y, z + 0.003), (xx - w * 0.86, y, z + 0.0005), (xx - w, y, z - 0.011), (xx - w, y, z - 0.034), (xx - w * 0.86, y, z - 0.050), (xx - w * 0.5, y, z - 0.062), (xx + 0.004, y, z - 0.072)])
    R = np.array(R); loft(d, R, "c:lea_dark", caps=(True, True), crease=60); q = R[1:-1, 2] * 0.35 + R[1:-1, 3] * 0.65; ribbon(d, q, (-0.75, 0, 0.66), "row_dark", 0.0016)

# ------------------------------------------------------------------ at the windscreen: dots at its black edge, the housing of the camera, the mirror
def glass_edge(c):
    p, sh = c.main, c.sh; D, T = sh.D, sh.b.T; r = lambda q: D[q][::-1]; L = sh.L(T, ("g", D["wb"]), ("g", D["k_w"]), ("g", r("hd")), ("c", np.array([D["hd"][0], D["wb"][0]]))); a, b = offset(L, 0.0375), offset(L, 0.0635); q = np.array([i for i in range(len(L)) if L.tags[i] == "g"]); k = int(np.nonzero(np.array(L.tags) == "c")[0][0]); ix = [(k + 1 + i) % len(L) for i in range(len(L))]; A, B = a.q[ix], b.q[ix]
    n = lambda Q: unit(-sh.b.normal(Q)); PA, PB = T.pos(A, 0.0052), T.pos(B, 0.0052)
    with p.both(): stitch(p, PA, PB, None, n(PA), 2, "frit", 0.013 * 4)
def mirror_inside(c):
    """Clean black housing for camera and rain sensor at the glass, one slim arm, a mirror without a rim. The driver's eyes at (0.375, 0.10, 1.32) see the middle of the rear window in it."""
    p, T, b = c.main, c.b.T, c.b; o = rounded([(-0.062, -0.345), (0.062, -0.345), (0.043, -0.520), (-0.043, -0.520)], 0.026, 6); m = o.mean(0); at = lambda k, d: T.pos(m + (o - m) * k, d)
    loft(p, np.array([at(1.0, 0.0056), at(1.0, 0.016), at(0.96, 0.024), at(0.86, 0.0300), at(0.66, 0.0335), at(0.30, 0.0345)]), "k:plastic", caps=(False, True), crease=60, toward=lambda q: q - at(0.0, 0.0)[0] + [0, 0.004, -0.012]); O = at(1.0, 0.0052); W = at(1.42, 0.0052)
    V = lambda k: T.pos(m + (o - m) * k + 0.0, 0.0050); e = np.vstack([V(1.0), V(1.0)[:1]]); g = np.vstack([T.pos(m + (o - m) * (1 + 0.020 / np.linalg.norm(o - m, axis=1))[:, None], 0.0050)] * 2)[:len(o) + 1]; stitch(p, e, g, None, (0, 0.4, -1), 2, "frit", 0.013 * 3)
    G = T.pos(np.array([[0.0, -0.470]]), 0.030)[0]; M = T.pos(np.array([[0.0, -0.460]]), 0.004)[0] + [0, 0.052, -0.070]; tube(p, smooth([G, G + [0, 0.014, -0.012], M + [0, -0.010, 0.006], M + [0, -0.006, 0.0]], 5), 0.0062, "k:plastic", 10); LOOK = (-4, 0, -18.5)
    with p.fr(M, LOOK):
        q = rounded([(-0.1225, -0.030), (0.1225, -0.030), (0.1170, 0.0335), (-0.1170, 0.0335)], 0.020, 6); f = lambda k, y: np.column_stack([q[:, 0] - np.sign(q[:, 0]) * k, np.full(len(q), y), q[:, 1] - np.sign(q[:, 1]) * k]); loft(p, np.array([f(0.012, -0.0170), f(0.004, -0.0120), f(0.0, -0.0020), f(0.0, 0.0095), f(0.0008, 0.0112)]), "k:gloss", caps=(True, False), crease=60, toward=lambda v: v - [0, -0.002, 0]); loft(p, np.array([f(0.0008, 0.0112), f(0.0022, 0.0114)]), "k:satin", toward=(0, 1, 0)); cap(p, f(0.0022, 0.0114), (0, 1, 0), "k:reflector"); cyl(p, 0.0042, 0.0030, (0.0, 0.0085, -0.0300), "k:button", "z", 14, (180, 0, 0)); ball(p, 0.0012, (0.012, 0.0100, -0.0302), "k:yellow", 6)

# ------------------------------------------------------------------ seats: piping round the middle field, quilting seams across it
def height(w, d, h, bol, x, y):
    """Top of cushion_() of carfit_common.py at a place of its own frame."""
    t, k = fit.ROUND; s = np.clip(np.asarray(y) / d + 0.5, 0, 1); kw, kh = np.interp(s, t, [a for a, _ in k]), np.interp(s, t, [b for _, b in k]); u = np.clip(np.abs(x) / (w / 2 * kw), 0, 0.999) ** (1 / 0.55); return h * kh * np.sqrt(1 - u * u) ** 0.45 + bol * np.clip(np.abs(x) / (w / 2) * 1.9 - 0.95, 0, 1) ** 1.3 * kh
def seams(p, at, rot, w, d, h, bol, half, mid, rows=(), pipe="c:lea_dark"):
    """mid: the raised middle field (width, length, height, centre along the cushion)."""
    H = lambda x, y: float(max(height(w, d, h, bol, x, y), height(mid[0], mid[1], mid[2], 0.0, x, y - mid[3]) if abs(x) < mid[0] / 2 and abs(y - mid[3]) < mid[1] / 2 else 0))
    with p.fr(at, rot):
        for s in (1, -1): y = np.linspace(-d * 0.43, d * 0.43, 15); P = np.array([(s * half, v, H(s * half, v) + 0.0008) for v in y]); tube(p, P, 0.0026, pipe, 6)
        for v in rows: x = np.linspace(-half + 0.006, half - 0.006, 13); P = np.array([(u, v, H(u, v)) for u in x]); ribbon(p, P, (0, 0, 1), "row_stone", 0.0012)

