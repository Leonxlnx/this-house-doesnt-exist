"""Plates, bowls, mugs, glasses, cutlery, knives, block, boards, trays, pitchers and the peg board as plain numpy shapes. No bpy, see tableware_geo_common.py.
Every function returns a Shape: mesh, hs metadata, colliders, empties. Origin: underside, centre of the footprint, front -Y.
Sizes are those of ordinary shop goods (sources in cook/refs/B/tableware/sources.md); masses follow from the volume of the mesh and the density of the material.
Hollow round things carry no colliders of their own: app/src/physics/vessel.js cuts a hollow compound out of the mesh (floor, stem, wall in twelve wedges), so plates nest."""
import json, math, os
import numpy as np
from tableware_geo_common import (Geo, RAD, V, arc, corner_decal, fair, handled, leaf, normals, put_rows, spun, thin, curve, edged, euler, fillet, frames, holed, inset, lathe, level, lip, loft, matrix, rot, rrect, slab, smooth, solid, spline, sweep)

GAP = 0.0005
RHO = {"ceramic": 2350, "glass": 2480, "metal": 7850, "wood": 690, "plastic": 960}
GLAZE = {"white": "k_porcelain", "speckled": "k_stoneware", "blue": "k_stoneware_blue", "green": "k_stoneware_green"}
BARE = {"white": "tableware_bisque", "speckled": "k_stoneware_raw", "blue": "k_stoneware_raw", "green": "k_stoneware_raw"}          # the unglazed ring it stands on
STEEL, BLADE, POM, PRINT, DIP, GLASS = "tableware_flatware", "tableware_blade", "tableware_pom", "tableware_print", "tableware_dip", "k_glass"
DECAL, ETCH, WEAR, POOL, BRUSHED = "tableware_decal", "tableware_etch", "tableware_wear", "tableware_pool", "tableware_brushed"          # mug pictures under the glaze, marks on blades, knife marks on boards, glaze in a corner, steel sheet
MAPLE, WALNUT, OAK, INSERT, BLACK = "tableware_maple", "k_walnut", "k_oak", "tableware_bamboo", "k_black_metal"
_J_REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tableware_regions.json"), encoding="utf-8")); _REG = {k: (*v, *_J_REG["_sheets"][s]) for s in _J_REG["_sheets"] for k, v in _J_REG[s].items()}

def region(name, e=1.0):
    """UV box (u0, v0, u1, v1) of a picture on its sheet."""
    x, y, w, h, W, H = _REG[name]; return ((x + e) / W, 1 - (y + h - e) / H, (x + w - e) / W, 1 - (y + e) / H)

class Shape:
    def __init__(self, geo, mat, name, mass=None, collider="compound", cols=(), fx=(), **hs):
        self.geo, self.cols, self.fx = geo, list(cols), list(fx); self.hs = {"prop": True, "mass": round(mass if mass else geo.volume() * RHO[mat], 4), "mat": mat, "collider": collider, "name": name, **hs}
    def shift(self, t):
        t = np.asarray(t, float); self.geo.move(t); self.cols = [("hull", c[1] + t) if c[0] == "hull" else (c[0], c[1], tuple(np.asarray(c[2]) + t), *c[3:]) for c in self.cols]; self.fx = [(n, d, tuple(np.asarray(p) + t)) for n, d, p in self.fx]; return self
    def rest(self):
        """Centre of the footprint over the origin, lowest point on z = 0."""
        l, h = self.geo.lo, self.geo.hi; return self.shift((-(l[0] + h[0]) / 2, -(l[1] + h[1]) / 2, -l[2]))

def box(size, at, turn=(0, 0, 0)): return ("box", tuple(size), tuple(at), tuple(turn))
def cells(geo, ys, xs=(), since=-9):
    """Convex pieces of a long thing: all corners of the faces whose middle lies between two cuts across (ys) and along (xs, only beyond y = since)."""
    C = np.array([geo.P[list(f)].mean(0) for f in geo.F]); iy, ix = np.searchsorted(ys, C[:, 1]), np.where(C[:, 1] > since, np.searchsorted(xs, C[:, 0]), 0) if len(xs) else np.zeros(len(C), int); out = []
    for k in sorted(set(zip(iy.tolist(), ix.tolist()))):
        idx = sorted({i for f, a, b in zip(geo.F, iy, ix) if (a, b) == k for i in f}); p = geo.P[idx]
        if len(p) >= 6 and np.ptp(p, axis=0).min() > 2e-4: out.append(("hull", p))
    return out

# ------------------------------------------------------------------ turned pottery
def base(foot, hf, first, r=0.0010):
    """Underside: recess, foot ring (inner, outer radius) with round corners, up to the first point of the outside."""
    a, b = foot; r = min(r, 0.40 * (b - a)); return fillet([(0, hf), (a - 0.45 * hf, hf), (a, 0, r), (b, 0, r), (b + 0.0003, first[1] * 0.75), tuple(first)], 45)

FINE = 1.3e-4          # how far a drawn row may leave the true curve: less than half a screen pixel at 30 cm, the normals are smooth (weight: cook/lanes/D/budget.md, 25 Dec 22:40)
def round_in(inn, s, turn=12):
    """Inside from the rim down to the axis, level in the middle. inn ends on the axis."""
    q = [tuple(p) for p in inn]; m = q + [(-r, z) for r, z in q[-2::-1]]; f = fair(spline(m, 14), s); f = f[: int(np.argmax(f[:, 0] <= 0)) or None]; i = thin(f[f[:, 0] > min(0.012, 0.35 * f[0, 0])], turn, FINE); return [tuple(p) for p in i] + [(0.0, float(f[-1, 1]))]

def pot(out, inn, foot, hf, s=(0.0016, 0.0030), turn=12, rim=6):
    """Section of a turned vessel: recess under the bottom, foot ring, outside up to the rim, rounded lip, inside down to the axis. One smooth curve per side, points only where it bends."""
    o = thin(fair(spline(out, 14), s[0]), turn, FINE); i = round_in(inn, s[1], turn); return base(foot, hf, o[0]) + [tuple(p) for p in o[1:]] + lip(o[-1], i[0], rim) + i

def line(prof, r, top):
    """Highest (top) or lowest point of a section at radius r."""
    z = [z0 + (z1 - z0) * (r - r0) / (r1 - r0) if abs(r1 - r0) > 1e-9 else (max if top else min)(z0, z1) for (r0, z0), (r1, z1) in zip(prof, prof[1:]) if min(r0, r1) - 1e-9 <= r <= max(r0, r1) + 1e-9]; return (max if top else min)(z) if z else None

def pitch(prof, slack=0.0010, upper=None):
    """Height from one thing to the next when equal ones are stacked, each up to `slack` off centre."""
    up = upper or prof; R = max(r for r, _ in prof); best = 0.0
    for r in np.linspace(0, R - 1e-5, 260):
        t = line(prof, r, True)
        for d in (-slack, 0, slack):
            b = line(up, abs(r + d), False)
            if t is not None and b is not None: best = max(best, t - b)
    return best

AWAY = 360 - 360 * 6.4137 / 12          # degrees: the same cut for things with a handle on +X, on the far side from it
def wobble(g, R, seed, foot, amp, cut=None):
    """Hand-made: the rim is a hair oval and not quite level, the foot stays flat. The long axis lies near the plane in which the engine reads the hollow (cut): where that cut is 0.7 % narrower than the rest, vessel.js takes the thing for solid."""
    q = np.random.default_rng(seed + 5); a, b = q.uniform(0, 6.28, 2); a = -2 * RAD(CUT if cut is None else cut) + (a / 6.28 - 0.5) * 1.1; e, w = amp * q.uniform(0.6, 1.0), amp * q.uniform(0.6, 1.0)
    def fn(P): r = np.hypot(P[:, 0], P[:, 1]); t = np.arctan2(P[:, 1], P[:, 0]); k = smooth((r - foot) / max(R - foot, 1e-6)); s = 1 + e / R * np.cos(2 * t + a) * k; P[:, 0] *= s; P[:, 1] *= s; P[:, 2] += w * k * (0.6 * np.cos(2 * t + b) + 0.4 * np.cos(3 * t + a)); return P
    return g.bend(fn)

_P = ([(0.0776, 0.0026), (0.0812, 0.0037), (0.090, 0.0053), (0.106, 0.0090), (0.121, 0.0148), (0.1305, 0.0199), (0.1350, 0.0230)], [(0.1326, 0.0257), (0.1282, 0.0232), (0.1180, 0.0182), (0.1040, 0.0136), (0.0880, 0.0101), (0.0730, 0.0088), (0.0440, 0.0083), (0, 0.0080)], (0.0740, 0.0772), 0.0030)
def _scaled(s, x, z): o, i, f, h = s; return ([(r * x, a * z) for r, a in o], [(r * x, a * z) for r, a in i], (f[0] * x, f[1] * x), h * z)
PLATE = {"dinner": _P, "salad": _scaled(_P, 0.7778, 0.86), "bread": _scaled(_P, 0.6111, 0.74),
         "pasta": ([(0.0577, 0.0028), (0.0620, 0.0042), (0.0720, 0.0072), (0.0850, 0.0165), (0.0915, 0.0275), (0.0965, 0.0338), (0.1050, 0.0378), (0.1175, 0.0412)], [(0.1160, 0.0444), (0.1050, 0.0419), (0.0935, 0.0378), (0.0868, 0.0310), (0.0800, 0.0186), (0.0690, 0.0108), (0.0540, 0.0080), (0.0290, 0.0067), (0, 0.0063)], (0.0538, 0.0572), 0.0030)}
BOWL = {"cereal": ([(0.0377, 0.0036), (0.0418, 0.0054), (0.0500, 0.0092), (0.0618, 0.0195), (0.0698, 0.0340), (0.0748, 0.0510), (0.0782, 0.0660)], [(0.0751, 0.0668), (0.0717, 0.0520), (0.0663, 0.0358), (0.0582, 0.0226), (0.0462, 0.0128), (0.0300, 0.0092), (0.0150, 0.0083), (0, 0.0080)], (0.0312, 0.0372), 0.0040),          # walls lean out to the rim, so they stand in each other closely
        "small": ([(0.0284, 0.0030), (0.0318, 0.0044), (0.0390, 0.0076), (0.0476, 0.0164), (0.0532, 0.0296), (0.0582, 0.0488)], [(0.0554, 0.0494), (0.0506, 0.0312), (0.0445, 0.0190), (0.0353, 0.0108), (0.0230, 0.0078), (0.0110, 0.0069), (0, 0.0066)], (0.0238, 0.0280), 0.0032),
        "serving": ([(0.0545, 0.0046), (0.0600, 0.0066), (0.0760, 0.0112), (0.1040, 0.0290), (0.1270, 0.0560), (0.1390, 0.0800), (0.1450, 0.0975)], [(0.1392, 0.0993), (0.1330, 0.0800), (0.1208, 0.0560), (0.0985, 0.0318), (0.0715, 0.0168), (0.0480, 0.0122), (0.0240, 0.0112), (0, 0.0108)], (0.0475, 0.0540), 0.0052)}
AROUND = {"dinner": 64, "pasta": 64, "salad": 56, "bread": 48, "cereal": 56, "small": 48, "serving": 72, "saucer": 48}          # columns: the outline leaves the true circle by 0.12 to 0.18 mm, half a pixel at arm's length

_CACHE = {}
def section(kind):
    if kind not in _CACHE: _CACHE[kind] = pot(*(PLATE.get(kind) or BOWL[kind]))
    return _CACHE[kind]
def _section(kind):
    if kind in PLATE or kind in BOWL: return section(kind)
    if kind == "saucer": return saucer_section()
    return mug_section(kind)[0]
_N = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data", "tableware_nest.json"); _NEST = json.load(open(_N, encoding="utf-8")) if os.path.exists(_N) else {}
def nest(kind, upper=None):
    """Height from the origin of one thing to the origin of the next one that stands in or on it, for the layout. Measured with the physics of the app (cook/tools_b/tableware_nest.mjs), whose
    simplified plates lie up to 1.3 mm higher than the drawn ones: with the drawn height a stack of eight would rise 6 mm when the room loads. Otherwise from the sections, with 0.4 mm of air."""
    k = f"{kind}|{upper or kind}"
    if k in _NEST: return _NEST[k]
    return pitch(_section(kind), upper=_section(upper) if upper else None) + 0.0004

def inner(prof, base):
    """container.inner for the app: radius a little above the floor, radius at the rim, depth."""
    top = max(z for _, z in prof); k = max(range(len(prof)), key=lambda i: prof[i][1]); i = prof[k:]; at = lambda z: next((r0 + (r1 - r0) * (z - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(i, i[1:]) if min(z0, z1) <= z <= max(z0, z1) and abs(z1 - z0) > 1e-9), i[0][0]); d = top - base
    v = sum(math.pi * (r0 * r0 + r0 * r1 + r1 * r1) / 3 * abs(z1 - z0) for (r0, z0), (r1, z1) in zip(i, i[1:])); return {"capacity": round(v * 970, 3), "inner": [round(at(base + 0.12 * d), 4), round(at(top - 0.04 * d), 4), round(d, 4)], "base": round(base, 4), "profile": [[round(float(at(base + f * d)), 4), round(base + (f if f > 0.02 else 0) * d, 4)] for f in (0.012, 0.05, 0.13, 0.27, 0.45, 0.64, 0.83, 1.0)]}

def way(prof): return np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(prof, prof[1:])])])
def glazed(prof, glaze, seed):
    """Where the glaze ends. Porcelain is wiped off the ring it stands on; stoneware is bare clay for some 3 mm above the table and the edge of the glaze is wavy (it was wiped by hand).
    Returns the section with a row on each edge, mat(s, r, z) and shift(s, angle) for spun()."""
    a = way(prof); k = [i for i, (r, z) in enumerate(prof[: len(prof) // 2]) if z < 1e-6]; s0, s1 = a[k[0]], a[k[-1]]; up, low = (0.0009, 0.0007) if glaze == "white" else (0.0034, 0.0020); e0, e1 = s0 - low, s1 + up; R, Z = np.array(prof).T; rows = sorted(set([float(v) for v in a if min(abs(v - e0), abs(v - e1)) > 0.00025] + [e0, e1])); P = [(float(np.interp(v, a, R)), float(np.interp(v, a, Z))) for v in rows]
    if glaze == "white": return P, (lambda s, r, z: BARE[glaze] if e0 < s < e1 else GLAZE[glaze]), None
    q = np.random.default_rng(seed + 31).uniform(0, 6.28, 5); wave = lambda t, i: 0.45 * math.sin(3 * t + q[i]) + 0.35 * math.sin(7 * t + q[i + 1]) + 0.25 * math.sin(16 * t + q[i + 2])
    return P, (lambda s, r, z: BARE[glaze] if e0 < s < e1 else GLAZE[glaze]), (lambda s, t: 0.0008 * wave(t, 0) * max(0.0, 1 - abs(s - e1) / 0.0030) + 0.0004 * wave(t, 2) * max(0.0, 1 - abs(s - e0) / 0.0016))

def keel(g, prof, mat, cut=None, clear=0.00006):
    """One small face inside the clay, where nobody can see it. The engine (app/src/physics/vessel.js) reads the hollow from one cut through the mesh and takes the first height above the floor as the start of the wall:
    with a floor that curves gently from the middle on it would fill the well up to 6 mm. This face stands in that cut where the floor has risen by the engine's own measure, so it finds the edge of the well again."""
    k = max(range(len(prof)), key=lambda i: prof[i][1]); i = prof[k:][::-1]; H = prof[k][1]; z0 = i[0][1]; up = z0 + max(0.0012, 0.04 * H); r = next(r0 + (r1 - r0) * (up - a) / (b - a) for (r0, a), (r1, b) in zip(i, i[1:]) if a <= up < b); c = RAD(CUT if cut is None else cut); P = [(r * math.cos(c + d), r * math.sin(c + d), z) for d, z in ((-0.03, z0 - 0.0003), (0.03, z0 - 0.0003), (0.03, up - clear), (-0.03, up - clear))]; return g.add(P, [(0, 1, 2, 3)], [[(0, 0), (0.01, 0), (0.01, 0.01), (0, 0.01)]], mat)
def sparse(prof, foot, inner):
    """Where half the columns are enough: under the bottom as far as the foot stands on the table, and on the flat floor inside the radius `inner`."""
    top = max(z for _, z in prof); return lambda k, r, z: (r <= foot[1] + 1e-5 and z < 0.0052 and k < 12) or (r < inner and k > 14 and z < 0.4 * top)
def pottery(kind, prof, glaze, seed, foot, n, hand=None, angles=None, extra=()):
    p, mat, shift = glazed(prof, glaze, seed); g, _ = spun(p, np.linspace(0, 2 * math.pi, n, endpoint=False) if angles is None else angles, mat, "polar", shift=shift, half=sparse(p, foot, 0.62 * max(r for r, _ in prof))); R = max(r for r, _ in prof); amp = hand if hand is not None else (0.00030 if glaze == "white" else 0.00048) * min(1.0, R / 0.11); vol = g.volume(); g.merge(*extra)
    if kind in PLATE or kind in BOWL: keel(g, prof, GLAZE[glaze])
    return wobble(g, R, seed, foot[1], amp) if amp else g, vol

def stamp(g, r, z, glaze="white", mat=PRINT, turn=0):
    """Maker's mark on the underside, legible from below, turned by `turn` degrees: nobody lines a stamp up with the handle."""
    u0, v0, u1, v1 = region("stamp" if glaze == "white" else "stamp_ellie"); c, q = math.cos(RAD(turn)), math.sin(RAD(turn)); P = [(x * c - y * q, x * q + y * c, z - 0.00008) for x, y in ((-r, -r), (-r, r), (r, r), (r, -r))]; return g.add(P, [(0, 1, 2, 3)], [[(u1, v0), (u1, v1), (u0, v1), (u0, v0)]], mat)

def sheet(prof, r, name, turn=0, rings=5, n=30, lift=0.00015):
    """Round decal of radius r on the top side of a dish, follows the section. Open by a hair at CUT, see band."""
    u0, v0, u1, v1 = region(name); g = sorted([360 * i / n for i in range(n)] + [CUT - SLIT, CUT + SLIT]); hole = g.index(CUT - SLIT); m = len(g); R = [0.0015] + [r * i / rings for i in range(1, rings + 1)]; P = [(q * math.cos(RAD(a)), q * math.sin(RAD(a)), line(prof, q, True) + lift) for q in R for a in g]
    F = [(k * m + i, (k + 1) * m + i, (k + 1) * m + (i + 1) % m, k * m + (i + 1) % m) for k in range(rings) for i in range(m) if i != hole]; c, s = math.cos(RAD(turn)) / r / 2, math.sin(RAD(turn)) / r / 2
    uv = lambda p: (u0 + (u1 - u0) * (0.5 + p[0] * c - p[1] * s), v0 + (v1 - v0) * (0.5 + p[0] * s + p[1] * c)); return Geo().add(P, F, [[uv(P[i]) for i in f] for f in F], PRINT)

SLIT = 0.006          # half width of that opening in degrees: 0.03 mm on a bowl, nobody can see it
CUT = 360 - 360 * 0.4137 / 12          # degrees: here app/src/physics/vessel.js reads the wall of a round thing without a handle. A layer outside the wall must be open there, or it is taken for the wall
def band(line_, a0, a1, name, lift=0.0002, n=24, mat=PRINT, gap=None):
    """Printed strip on a turned thing. line_ = points (r, z) in the order of the section (outside up, over the lip, inside down), a0..a1 degrees (-90 = front); the picture stands upright outside."""
    u0, v0, u1, v1 = region(name); q = np.array(line_, float); T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); d /= d[-1]; q = q + np.stack([T[:, 1], -T[:, 0]], 1) * lift; m = len(q); v = v0 + (v1 - v0) * (d if line_[0][1] < line_[-1][1] or line_[0][0] < line_[-1][0] - 0.003 else 1 - d)
    g = sorted([a0 + (a1 - a0) * i / n for i in range(n + 1)] + ([gap - SLIT, gap + SLIT] if gap else [])); hole = g.index(gap - SLIT) if gap else -1; A = [RAD(v) for v in g]; P = [(r * math.cos(t), r * math.sin(t), z) for t in A for r, z in q]; u = [u0 + (u1 - u0) * (v_ - a0) / (a1 - a0) for v_ in g]; n = len(g) - 1; N = [i for i in range(n) if i != hole]
    F = [(i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1) for i in N for k in range(m - 1)]; U = [[(u[i], v[k]), (u[i + 1], v[k]), (u[i + 1], v[k + 1]), (u[i], v[k + 1])] for i in N for k in range(m - 1)]; return Geo().add(P, F, U, mat)

def outer(prof, z0, z1=None):
    """Part of a section on the outside between two heights; without z1 up to the lip and 3 mm down the inside."""
    k = max(range(len(prof)), key=lambda i: prof[i][1]); o = [p for p in prof[:k + 1] if p[0] > 0.3 * prof[k][0]]; f = lambda z: next(((r0 + (r1 - r0) * (z - a) / (b - a), z) for (r0, a), (r1, b) in reversed(list(zip(o, o[1:]))) if a <= z <= b and b > a), o[0])
    if z1 is not None: return [f(z0)] + [p for p in o if z0 + 1e-4 < p[1] < z1 - 1e-4] + [f(z1)]
    return [f(z0)] + [p for p in o if p[1] > z0 + 1e-4] + [p for p in prof[k + 1:] if p[1] > prof[k][1] - 0.003]
def inside(prof, z0, z1):
    """The same on the inside, from z1 down to z0."""
    k = max(range(len(prof)), key=lambda i: prof[i][1]); i = prof[k:]; f = lambda z: next(((r0 + (r1 - r0) * (z - a) / (b - a), z) for (r0, a), (r1, b) in zip(i, i[1:]) if b <= z <= a and a > b), i[0]); return [f(z1)] + [p for p in i if z0 + 1e-4 < p[1] < z1 - 1e-4] + [f(z0)]

def plate(kind="dinner", glaze="white", seed=0, used=False, chip=False):
    s = section(kind); foot = PLATE[kind][2]; n = AROUND[kind]; R = max(r for r, _ in s); ang = None
    if chip: ang = sorted(list(np.linspace(0, 2 * math.pi, n, endpoint=False)[1:]) + [2 * math.pi - x for x in (0.004, 0.012, 0.022, 0.034)] + [0.006, 0.016, 0.028])       # finer steps where the edge is chipped
    g, vol = pottery(kind, s, glaze, seed, foot, n, angles=ang, extra=[sheet(s, 0.066 if kind != "bread" else 0.040, "fork_marks", turn=seed * 47 % 360)] if used else ())
    if chip:                                              # a flake of 7 x 2 mm is gone from the rim, the bare clay shows
        def bite(P): t = (np.arctan2(P[:, 1], P[:, 0]) + 0.003); r = np.hypot(P[:, 0], P[:, 1]); d = np.clip(1 - (t * R / 0.0042) ** 2, 0, 1) * np.clip((r - (R - 0.0060)) / 0.0060, 0, 1); k = 1 - 0.0021 * d / np.maximum(r, 1e-6); P[:, 0] *= k; P[:, 1] *= k; P[:, 2] -= 0.0009 * d; return P
        g.bend(bite); g.paint("k_stoneware_raw", lambda c, m: abs(math.atan2(c[1], c[0]) + 0.003) * R < 0.0036 and math.hypot(c[0], c[1]) > R - 0.0046)
    sh = Shape(g, "ceramic", {"dinner": "dinner plate", "salad": "salad plate", "bread": "side plate", "pasta": "pasta bowl"}[kind], mass=vol * RHO["ceramic"], breakable=True, top=round(line(s, 0.02, True), 4)); stamp(g, 0.021 if kind != "bread" else 0.017, line(s, 0, False), glaze, turn=37 + 71 * seed)
    return sh

def bowl(kind="cereal", glaze="white", seed=0, dip=None):
    """dip = "dip_a" or "dip_run": thrown by hand, rim dipped into blue glaze; on the second one the blue ran."""
    if kind == "salad":                                   # turned walnut, 9 mm wall, flat foot
        o = [(0.0700, 0.0026), (0.0900, 0.0086), (0.1200, 0.0270), (0.1430, 0.0540), (0.1530, 0.0820), (0.1550, 0.1000)]; i = [(0.1478, 0.1012), (0.1445, 0.0820), (0.1335, 0.0570), (0.1110, 0.0330), (0.0820, 0.0180), (0.0520, 0.0124), (0.0260, 0.0108), (0, 0.0104)]; o = thin(fair(spline(o, 14), 0.002), 10, FINE)
        g = lathe([(0, 0.0012), (0.0560, 0.0012), (0.0580, 0.0002), (0.0590, 0), (0.0660, 0), (0.0676, 0.0006)] + [tuple(p) for p in o] + lip(o[-1], i[0], 7) + round_in(i, 0.003), 72, WALNUT).box_uv("y", seed); return Shape(g, "wood", "salad bowl")
    s = section(kind); foot = BOWL[kind][2]; n = AROUND[kind]; H = max(z for _, z in s); g, vol = pottery(kind, s, glaze, seed, foot, n, extra=[band(outer(s, 0.10 * H if dip == "dip_run" else 0.36 * H), 0, 360, dip, n=n, mat=DIP, gap=CUT)] if dip else ()); sh = Shape(g, "ceramic", {"cereal": "cereal bowl", "small": "small bowl", "serving": "serving bowl"}[kind], mass=vol * RHO["ceramic"], breakable=True, behavior="pour")
    sh.hs["container"] = {**inner(s, line(s, 0, True)), "content": None, "level": 0, "drink": kind == "cereal"}; stamp(g, 0.015 if kind != "serving" else 0.022, line(s, 0, False), glaze, turn=112 + 71 * seed); return sh

# ------------------------------------------------------------------ mugs
# handle: heights of its joints, way between them as (clear of the wall, share of the height), half thickness, half width (at the top, at the bottom), radius of the round into the wall (top, bottom)
_C = ((0.45, 0.990), (0.80, 0.885), (0.985, 0.680), (0.955, 0.410), (0.715, 0.175), (0.40, 0.040))
_E = ((0.42, 1.020), (0.78, 0.960), (1.00, 0.740), (0.930, 0.450), (0.640, 0.200), (0.34, 0.055))          # pulled by hand: high shoulder, then it falls
MUG = {
    "classic": dict(name="mug", ear=(0.0790, 0.0230, 0.0305), way=_C, a=0.0036, b=0.0058, blend=(0.0038, 0.0042), n=48), "studio": dict(name="mug", ear=(0.0715, 0.0275, 0.0290), way=_E, a=(0.0044, 0.0034), b=(0.0088, 0.0066), blend=(0.0060, 0.0072), n=48, cells=(6, 4), thumb=0.0011, root=1.15),
    "diner": dict(name="mug", ear=(0.0715, 0.0255, 0.0265), way=_C, a=0.0047, b=0.0068, blend=(0.0040, 0.0045), n=48), "espresso": dict(name="espresso cup", ear=(0.0455, 0.0170, 0.0195), way=_C, a=0.0025, b=0.0040, blend=(0.0022, 0.0025), n=40, cells=(4, 4)), "kid": dict(name="cup", ear=(0.0645, 0.0205, 0.0260), way=_C, a=0.0034, b=0.0056, blend=(0.0034, 0.0038), n=46)}
_BODY = curve([(0, 0.0372), (0.06, 0.0392), (0.30, 0.0430), (0.55, 0.0438), (0.80, 0.0424), (1, 0.0432)])
def mug_section(kind):
    if kind in ("classic", "kid"):          # straight wall down to 6 mm above the table, a 5 mm round, a foot set in by 3 mm
        R, h, w, r, f, hf, c = (0.0415, 0.0940, 0.0041, 0.0050, (0.0348, 0.0386), 0.0024, 0.0110) if kind == "classic" else (0.0385, 0.0780, 0.0039, 0.0046, (0.0322, 0.0358), 0.0022, 0.0110)
        o = arc((R - r, r + 0.0012), r, -60, 0, 6) + [(R, h)]; i = fillet([(R - w, h), (R - w, hf + 0.0066, c), (0.006, hf + 0.0058), (0, hf + 0.0057)], 13)
    elif kind == "espresso": f, hf = (0.0150, 0.0182), 0.0026; o = thin(fair(spline([(0.0186, 0.0022), (0.0236, 0.0070), (0.0276, 0.0220), (0.0298, 0.0420), (0.0305, 0.0552)], 14), 0.0014), 12, FINE); i = round_in([(0.0275, 0.0556), (0.0266, 0.0420), (0.0244, 0.0235), (0.0200, 0.0112), (0.0110, 0.0073), (0, 0.0066)], 0.0020)
    elif kind == "diner": f, hf = (0.0302, 0.0344), 0.0030; o = thin(fair(spline([(0.0348, 0.0022), (0.0394, 0.0076), (0.0402, 0.0260), (0.0384, 0.0480), (0.0394, 0.0700), (0.0420, 0.0875)], 14), 0.0014), 12, FINE); i = round_in([(0.0370, 0.0880), (0.0338, 0.0700), (0.0322, 0.0480), (0.0326, 0.0270), (0.0290, 0.0150), (0.0190, 0.0113), (0, 0.0104)], 0.0026)          # thick wall, slight waist
    else:                                                 # studio: thrown, wide round inside where the fingers were, foot cut free with a tool
        f, hf = (0.0290, 0.0350), 0.0024; z = np.append(np.linspace(0.0052, 0.0540, 23), [0.0610, 0.0680, 0.0750, 0.0820, 0.0872]); o = [(0.0356, 0.0036)] + [(float(_BODY((q - 0.001) / 0.0865)), float(q)) for q in z]; wl = lambda q: float(_BODY((q - 0.001) / 0.0865)) - 0.0044 - 0.0010 * float(smooth((0.030 - q) / 0.02))
        i = [(wl(q), q + 0.0006) for q in np.append([0.0872, 0.0815, 0.0745, 0.0675], np.linspace(0.0610, 0.0215, 15))]; i += arc((i[-1][0] - 0.0125, i[-1][1]), 0.0125, 0, -78, 7)[1:]; x, y = i[-1]; i += [(x * 0.62, y - 0.0005), (x * 0.30, y - 0.0008), (0, y - 0.0009)]
    o = [tuple(map(float, p)) for p in o]; i = [tuple(map(float, p)) for p in i]; return base(f, hf, o[0]) + o[1:] + lip(o[-1], i[0], 7) + i, f

def thrown(g, prof, H, seed):
    """What a hand leaves in clay on the wheel: one spiral from the foot up, half a millimetre deep, gone near the rim and where the handle was smoothed on; the rim no perfect circle."""
    k = max(range(len(prof)), key=lambda i: prof[i][1]); o = [p for p in prof[: k + 1] if p[1] > 0.0036 and p[0] > 0.034]; i = prof[k:]; wo = lambda z: np.interp(z, [p[1] for p in o], [p[0] for p in o]); wi = lambda z: np.interp(z, [p[1] for p in i[::-1]], [p[0] for p in i[::-1]]); q = np.random.default_rng(seed + 77).uniform(0, 6.28, 3); pit = 0.0092
    def fn(P):
        r = np.hypot(P[:, 0], P[:, 1]); t = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]; rise = smooth((z - 0.006) / 0.008) * (1 - smooth((z - 0.45 * H) / (0.42 * H)) * 0.92); a = 0.00026 * rise * (1 + 0.35 * np.sin(z / 0.021 + q[0])); w = 2 * math.pi * (z + 0.0011 * np.sin(z / 0.013 + q[1])) / pit - t; away = 1 - np.exp(-(t / 0.62) ** 2)
        out, inn = np.abs(r - wo(z)) < 0.0007, (np.abs(r - wi(z)) < 0.0007) & (z > 0.012); d = np.where(out, a * away * np.sin(w), 0) + np.where(inn & ~out, -0.8 * a * np.sin(w + 1.1), 0); s = 1 + d / np.maximum(r, 1e-6); P[:, 0] *= s; P[:, 1] *= s; return P
    return g.bend(fn)

def mug(kind="classic", glaze="white", seed=0, print=None, content=None, level=0, used=False):
    s, f = mug_section(kind); m = MUG[kind]; R = max(r for r, _ in s); H = max(z for _, z in s); raw = kind == "studio"; solid_ = lathe(s, 48).volume(); inn = line(s, 0, True); z1, z0, out = m["ear"]; s, mat, shift = glazed(s, glaze if not raw or glaze != "white" else "speckled", seed)
    ear = dict(top=z1, low=z0, path=[(out * c, z0 + (z1 - z0) * k) for c, k in m["way"]], a=m["a"], b=m["b"], blend=m["blend"], cells=m.get("cells", (6, 4)), root=m.get("root", 1.18), fade=0.006 if kind == "espresso" else 0.010, thumb=m.get("thumb", 0))
    g, rings, wall, corner = handled(s, m["n"], mat, ear, GLAZE[glaze], shift=shift, half=sparse(s, f, 0.86 * R)); body = g.volume(); sk = s if not raw else [p for p in s]; keel(g, s, GLAZE[glaze], AWAY, 0.0005 if raw else 0.00006)
    if raw: thrown(g, s, H, seed)
    u = region("pool_white" if glaze == "white" else "pool"); g.merge(corner_decal(g, corner, u, POOL))          # the glaze gathers in the corner of the handle
    if print:                                             # the same picture on both sides, as mugs are printed
        w = outer(sk, 0.017, H - 0.013); arc_ = math.degrees((w[-1][1] - w[0][1]) * (340 / 300) / R)
        for a in (-90, 90): g.merge(band(w, a - arc_ / 2, a + arc_ / 2, print, n=18, mat=DECAL, lift=0.00012))
    if used or content:                                   # dried line of coffee inside; one drop ran over the rim and down where one drinks
        zf = inn + (H - inn) * min(max(level, 0.08) + 0.10, 0.8); g.merge(band(inside(sk, zf - 0.0030, zf + 0.0042), 0, 360, "ring", n=48), band(outer(sk, H - 0.044), -157, -137, "drip", n=5, lift=0.00012))
    wobble(g, R, seed, f[1], 0.0007 if raw else 0.00014, AWAY); mass = body * RHO["ceramic"]
    sh = Shape(g, "ceramic", m["name"], mass=mass, breakable=True, behavior="pour"); sh.hs["container"] = {**inner(s, inn), "content": content, "level": level}
    if kind != "espresso": stamp(g, 0.013, line(s, 0, False), glaze, turn={"classic": 24, "studio": 158, "diner": -71, "kid": 95}[kind] + 71 * seed)
    return sh

def saucer_section():
    o = [(0.0316, 0.0021), (0.0350, 0.0030), (0.0400, 0.0044), (0.0500, 0.0092), (0.0600, 0.0150)]; i = thin(fair(spline([(0.0586, 0.0176), (0.0490, 0.0126), (0.0390, 0.0082), (0.0290, 0.0063), (0.0246, 0.0061)], 14), 0.0012), 10, 6e-5); well = fillet([tuple(i[-1]), (0.0232, 0.0060, 0.0008), (0.0212, 0.0047, 0.0010), (0, 0.0046)], 22); o = thin(fair(spline(o, 14), 0.0012), 10, 6e-5); return base((0.0280, 0.0312), 0.0022, o[0]) + [tuple(p) for p in o[1:]] + lip(o[-1], i[0], 7) + [tuple(p) for p in i[:-1]] + well          # the cup stands in a well
def saucer(glaze="white", seed=0):
    s = saucer_section(); g, vol = pottery("saucer", s, glaze, seed, (0.0280, 0.0312), AROUND["saucer"]); stamp(g, 0.0125, line(s, 0, False), glaze, turn=-48 + 71 * seed)
    return Shape(g, "ceramic", "saucer", mass=vol * RHO["ceramic"], breakable=True, top=0.0046)

# ------------------------------------------------------------------ glasses
def wine_section(kind):
    """Blown in one piece: the stem is drawn out of the bowl, a lens of 7 to 8 mm of glass stays where they meet. The white one is a glass of its own, not a narrow red one: lower, more open."""
    if kind == "wine_red": f, st, z_in, r_in, up = 0.0400, 0.0033, 0.1068, 0.0215, [(0.0033, 0.0560), (0.0034, 0.0790), (0.0047, 0.0905), (0.0098, 0.0988), (0.0215, 0.1068), (0.0385, 0.1225), (0.0486, 0.1430), (0.0500, 0.1580), (0.0455, 0.1880), (0.0365, 0.2254)]
    else: f, st, z_in, r_in, up = 0.0365, 0.0031, 0.1010, 0.0190, [(0.0031, 0.0540), (0.0032, 0.0750), (0.0044, 0.0858), (0.0090, 0.0935), (0.0190, 0.1003), (0.0325, 0.1140), (0.0392, 0.1310), (0.0400, 0.1450), (0.0378, 0.1750), (0.0328, 0.2124)]
    o = fair(spline([(f - 0.0009, 0.0020), (f * 0.80, 0.0029), (f * 0.52, 0.0046), (f * 0.32, 0.0074), (f * 0.18, 0.0128), (st * 1.28, 0.0215), (st, 0.0360)] + up, 14), 0.0026); w = np.interp(o[:, 1], [z_in, up[-1][1]], [0.0019, 0.00105]); T = np.gradient(o, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); q = o + np.stack([-T[:, 1], T[:, 0]], 1) * w[:, None]; q = q[(q[:, 0] > r_in - 0.001) & (o[:, 1] > z_in - 0.004)][::-1]
    w_ = q[::16]; w_ = w_ if np.allclose(w_[-1], q[-1]) else np.vstack([w_, q[-1:]]); (ra, za), (rb, zb) = w_[-2], w_[-1]; m = (za - zb) / (ra - rb); cap = [(rb * f, zb - m * rb / 2.6 * (1 - f ** 2.6)) for f in np.linspace(1, 0, 11)[1:]]          # the bottom runs on from the wall, steeper outside, level in the middle
    i = [tuple(map(float, p)) for p in thin(fair(np.array([tuple(p) for p in w_] + cap), 0.0022), 11, FINE)]; o = thin(o, 12, FINE); return [(0, 0.0009), (f - 0.0080, 0.0005)] + fillet([(f - 0.0042, 0), (f, 0.0001, 0.0009), tuple(o[0])], 40) + [tuple(p) for p in o[1:]] + lip(o[-1], i[0], 3) + i
def _lens(r, z, low): return [(r * f, low + (z - low) * f * f) for f in (1, 0.5, 0)]          # floor of a pressed glass: one shallow curve, no kink in the middle
def glass_section(kind):
    if kind == "tumbler": return fillet([(0, 0.0014), (0.0215, 0.0014), (0.0238, 0, 0.0012), (0.0319, 0, 0.0050), (0.0405, 0.0974)], 22) + lip((0.0405, 0.0974), (0.0386, 0.0975), 4) + fillet([(0.0386, 0.0975), (0.0303, 0.0116, 0.009)] + _lens(0.0160, 0.01075, 0.0104), 18)
    if kind == "highball": return fillet([(0, 0.0016), (0.0235, 0.0016), (0.0258, 0, 0.0012), (0.03405, 0, 0.0048), (0.0362, 0.1453)], 22) + lip((0.0362, 0.1453), (0.0345, 0.1454), 4) + fillet([(0.0345, 0.1454), (0.0315, 0.0132, 0.008)] + _lens(0.0170, 0.01250, 0.0122), 18)
    if kind == "juice": return fillet([(0, 0.0012), (0.0175, 0.0012), (0.0196, 0, 0.0010), (0.0263, 0, 0.0044), (0.0325, 0.0854)], 22) + lip((0.0325, 0.0854), (0.0310, 0.0855), 4) + fillet([(0.0310, 0.0855), (0.0245, 0.0097, 0.008)] + _lens(0.0130, 0.00908, 0.0088), 18)
    return wine_section(kind)

def wall_cols(rows, wall, k=10, bend=None):
    """Hollow collider of a vessel that vessel.js cannot read (a lip, a straw): rings of k wedges between rows of (z, outer radius)."""
    out = []
    for (za, ra), (zb, rb) in zip(rows, rows[1:]):
        for j in range(k): q = [(j + v) * 2 * math.pi / k for v in (0, 1)]; P = np.array([((r - w) * math.cos(a), (r - w) * math.sin(a), z) for a in q for z, r in ((za, ra), (zb, rb)) for w in (0, wall)]); out.append(("hull", bend(P) if bend else P))
    return out

def glass(kind="tumbler", seed=0, content=None, level=0, used=None):
    """used = "milk" | "water": dried line where the last drink stood."""
    if kind == "straw":                                   # Theo's cup: orange plastic, a paper straw leans in it
        s = fillet([(0, 0.0016), (0.0240, 0.0016), (0.0260, 0, 0.001), (0.0285, 0.0004, 0.003), (0.0390, 0.1172)]) + lip((0.0390, 0.1172), (0.0374, 0.1174)) + fillet([(0.0374, 0.1174), (0.0268, 0.0050, 0.004), (0, 0.0034)], 14); g = lathe(s, 40, "tableware_orange", planar=0.6); v = g.volume(); a, b = V(-0.0215, -0.004, 0.0068), V(0.0520, 0.0110, 0.1890); d = (b - a) / np.linalg.norm(b - a); k = [a + (b - a) * f for f in (0, 0.02, 0.5, 0.98, 1.0)]
        w = sweep(k, 0.0029, 0.0029, 12, "k_plastic_white", up=(0, 1, 0)); g.merge(w); cols = [("hull", np.array([(r * math.cos(q), r * math.sin(q), z) for q in np.arange(16) * math.pi / 8 for r, z in ((0.0282, 0), (0.0288, 0.0045))]))] + wall_cols([(0.004, 0.0290), (0.1190, 0.0392)], 0.0018); m = a + d * 0.125; cols.append(("hull", np.array([p + V(*o) * 0.0028 for p in (m, b) for o in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))])))
        return Shape(g, "plastic", "cup", mass=0.036, cols=cols, behavior="pour", container={**inner(s, 0.0034), "content": content, "level": level})
    s = glass_section(kind); wine = kind.startswith("wine"); g = lathe(s, {"wine_red": 48, "wine_white": 44, "juice": 40}.get(kind, 44), GLASS); v = g.volume(); b = s[-1][1]
    if used: H = max(z for _, z in s); z = b + (H - b) * 0.62; g.merge(band(inside(s, z - 0.0022, z + 0.0030), 0, 360, "ring_milk", n=40, lift=0.0001))
    sh = Shape(g, "glass", {"tumbler": "glass", "highball": "tall glass", "juice": "juice glass"}.get(kind, "wine glass"), mass=v * RHO["glass"], breakable=True, behavior="pour"); sh.hs["container"] = {**inner(s, b), "content": content, "level": level, **({"fill": 0.38} if wine else {})}
    if wine: sh.hs["strength"] = 1.9
    return sh

# ------------------------------------------------------------------ cutlery, handle end at -Y
def _done(g, name, cuts, xcuts=(), mat="metal", mass=None, **hs):
    """Welds, lays it down as it would lie on a table and cuts it into convex pieces."""
    g.weld().outward(); g.turn(rot("x", level(g.P))); g.move((0, 0, -g.lo[2])); L, y0 = np.ptp(g.P[:, 1]), g.lo[1]; sh = Shape(g, mat, name, mass=mass, cols=cells(g, [y0 + c * L for c in cuts], xcuts, y0 + 0.70 * L), **hs); return sh.rest()

def _round_end(w, y0, r):
    """Half width with a rounded end at y0."""
    return lambda y: float(w(y)) * math.sqrt(max(1 - max(1 - (y - y0) / r, 0) ** 2, 0.0025))
_END = [0.0002, 0.0007, 0.0016, 0.0030, 0.0050, 0.0080]
_vec = lambda f: (lambda x: np.array([f(float(q)) for q in np.atleast_1d(x)]))

def fork(L=0.204, W=0.0252, neck=0.0036, end=0.0100, tine=0.050, tines=4, tip=0.00105, arch=1.0):
    """Tines of equal width that narrow all the way to a small round tip, slots that end in half circles, the middle one a little deeper: stamped, then ground."""
    y0 = L - tine; w0 = W / (tines + 0.62 * (tines - 1)); gap = 0.62 * w0; g2 = gap / 2; pitch_ = w0 + gap; mid = [(j - tines / 2) * pitch_ for j in range(tines + 1)]          # middle lines of the slots; first and last are only the outside
    w = _round_end(curve([(0, end), (0.10 * L, end * 0.99), (0.32 * L, end * 0.76), (0.50 * L, neck * 1.30), (0.585 * L, neck), (0.63 * L, neck * 1.12), (0.675 * L, W * 0.29), (0.72 * L, W * 0.455), (y0, W * 0.5), (L, W * 0.5)]), 0, 0.0075); bul = lambda y: 0.40 * T1(y)
    zc = curve([(0, 0.0016), (0.12 * L, 0.0028), (0.35 * L, 0.0078), (0.54 * L, 0.0126), (0.63 * L, 0.0130), (0.71 * L, 0.0086), (0.79 * L, 0.0030), (0.86 * L, 0.0011), (0.92 * L, 0.0026), (L, 0.0094)]); T1 = curve([(0, 0.0021), (0.30 * L, 0.0026), (0.55 * L, 0.0036), (0.63 * L, 0.0037), (0.71 * L, 0.0027), (0.79 * L, 0.0022), (0.92 * L, 0.0019), (L, 0.0013)]); hw = _vec(w)
    def Z(x, y): h = np.maximum(hw(y), 1e-4); v = np.clip(x / h, -1.2, 1.2); return arch * zc(y) + 0.0004 * np.minimum(1, h / 0.006) * (1 - v * v) - 0.0010 * smooth((y - 0.66 * L) / (0.10 * L)) * (1 - v * v)
    TH = lambda x, y: T1(y); flat = w(y0) - bul(y0); V_ = [-1.0] + [v for j in range(tines) for v in ((max(mid[j], -flat) + min(mid[j + 1], flat)) / 2 / flat, min(mid[j + 1], flat) / flat)]; V_ = np.array(V_); deep = np.array([0.0015 * (1 if tines % 2 == 0 else 0) * math.exp(-(v * flat / (0.42 * pitch_)) ** 2) for v in V_]); R = []
    ys = np.concatenate([_END, np.linspace(0.016, 0.50 * L, 8), np.linspace(0.54 * L, y0, 12)])
    for k, y in enumerate(ys): q = float(smooth((y - y0 + 0.016) / 0.016)); yy = y - deep * q; b = min(bul(y), w(y) * 0.5); R.append((V_ * (w(y) - b), yy, b, (-1, 0), (1, 0)))
    g = leaf(R, Z, TH, STEEL, caps=(True, False)); m = len(V_); last = leaf(R[-2:], Z, TH, STEEL).P[2 * m + 4:]; rt = min(0.0008, tip * 0.9)
    ph = [math.radians(a) for a in (0, 14, 30, 48, 68, 90)]; far = [0.20, 0.34, 0.50, 0.66, 0.80, 0.92]; soft = [math.sin(a) ** 1.3 for a in ph] + [1.0] * 12
    for i in range(tines):
        c0 = (mid[i] + mid[i + 1]) / 2; half0 = w0 / 2; RR = []; close = 0.965          # the row of tips is a little narrower than the root
        lo_s, hi_s = i > 0, i < tines - 1; d0, dm, d1 = deep[2 * i], deep[2 * i + 1], deep[2 * i + 2]
        rows = [(1.25 * g2 * (1 - math.cos(a)), g2 * math.sin(a)) for a in ph] + [(tine * f, None) for f in far] + [(tine - rt * (1 - math.sin(a)), ("tip", a)) for a in (0, math.radians(35), math.radians(65), math.radians(88))]
        for k, (dy, op) in enumerate(rows):
            u = dy / tine; cx = c0 * (1 - (1 - close) * u); half = half0 + (tip - half0) * max(0.0, (dy - 0.0005) / tine) ** 0.92; fade_ = 1 - float(smooth((dy - g2) / (0.35 * tine)))
            if isinstance(op, tuple): half = tip - rt * (1 - math.cos(op[1]))
            y = y0 + dy; b = min(bul(y), half * 0.55); a0, a1 = cx - half + b, cx + half - b; yl = y - np.array([d0, dm, d1]) * fade_
            if op is not None and not isinstance(op, tuple):          # in the arch of the slot: from its middle line out to the flank
                if lo_s: a0 = mid[i] * (1 - (1 - close) * u) + op + b * soft[k]
                if hi_s: a1 = mid[i + 1] * (1 - (1 - close) * u) - op - b * soft[k]
            bl = b * (soft[k] if lo_s else 1); br = b * (soft[k] if hi_s else 1); RR.append((np.array([a0, (a0 + a1) / 2, a1]), yl, (bl, br), (-1, 0), (1, 0)))
        def TT(x, y): return T1(y) * (1 - 0.55 * smooth((y - (L - rt)) / rt))
        t = leaf([(x, y, 1.0, (ol[0] * b_[0], 0), (or_[0] * b_[1], 0)) for x, y, b_, ol, or_ in RR], Z, TT, STEEL, caps=(False, True), scaled=True); n = 10; q = t.P; q[0:3] = last[2 * i:2 * i + 3]; q[5:8] = last[m + 2:2 * m + 2][::-1][2 * i:2 * i + 3][::-1]          # the first ring of a tine is the last one of the head
        if i == 0: q[8:10] = last[2 * m + 2:2 * m + 4]
        if i == tines - 1: q[3:5] = last[m:m + 2]
        g.merge(t)
    return g

def spoon(L=0.202, W=0.0425, bowl=0.0640, deep=0.0088, neck=0.0036, end=0.0100, wide=0.43, sharp=0.0, arch=1.0, waist=0.76, thick=1.0):
    """Bowl drawn over an even grid that ends in a row along the tip: no point in which the reflections run together. wide = widest place, counted from the neck."""
    y0 = L - bowl; yw = y0 + wide * bowl; lt = L - yw; R0 = W / 2; s = lambda f: y0 + f * bowl
    han = curve([(0, end), (0.10 * L, end * 0.99), (0.32 * L, end * waist), (0.50 * L, neck * 1.32), (0.60 * L, neck), (s(0), neck * 1.15), (L, neck * 1.5)]); q = np.linspace(0.60 * L, yw, 240); ln = wide * bowl + 0.0015; out_ = fair(np.stack([q, np.maximum(han(q), R0 * np.sqrt(np.clip(1 - ((yw - q) / ln) ** 2, 0, 1)) ** 0.94)], 1), 0.0034 * bowl / 0.064)          # half an ellipse that runs into the neck over a soft shoulder
    w = _round_end(lambda y: han(y) if y <= 0.60 * L else float(np.interp(y, out_[:, 0], out_[:, 1])), 0, 0.0075)
    zc = curve([(0, 0.0016), (0.12 * L, 0.0028), (0.35 * L, 0.0080), (0.55 * L, 0.0134), (s(0), 0.0136), (s(0.15), 0.0112), (s(0.45), 0.0098), (s(0.8), 0.0094), (L, 0.0098)]); T1 = curve([(0, 0.0022 * thick), (0.30 * L, 0.0026 * thick), (0.55 * L, 0.0035 * thick), (s(0), 0.0033 * thick), (s(0.2), 0.0018), (s(0.6), 0.0014), (L, 0.0013)]); along = curve([(0, 0), (s(0.01), 0), (s(0.14), 0.44), (s(0.30), 0.86), (yw, 1.0), (L, 1.0)]); hw = _vec(w); nar = lambda v: 1 - sharp * v * v
    def rho(x, y): v = np.clip((y - yw) / lt, 0, 1.05); return np.where(y > yw, np.sqrt((x / (R0 * nar(v))) ** 2 + v * v), np.abs(x) / np.maximum(hw(y), 1e-4))
    def Z(x, y): x, y = np.atleast_1d(x), np.atleast_1d(y); r = np.clip(rho(x, y), 0, 1.15); h = np.maximum(hw(np.minimum(y, yw)), 1e-4); return arch * zc(y) + 0.0003 * np.minimum(1, h / 0.006) * (1 - np.clip(x / h, -1, 1) ** 2) * (y < s(0.05)) - deep * along(y) * (1 - r ** 2.3)
    TH = lambda x, y: T1(y); m = 11; v = np.linspace(-1, 1, m); R = []
    for y in np.concatenate([_END, np.linspace(0.016, 0.50 * L, 8), np.linspace(0.55 * L, s(0.02), 5), [s(wide * f) for f in (0.10, 0.17, 0.24, 0.32, 0.41, 0.52, 0.65, 0.79, 0.92)]]): b = min(float(T1(y)) * 0.40, float(w(y)) * 0.5); R.append((v * (w(y) - b), np.full(m, y), b, (-1, 0), (1, 0)))
    b = 0.00055
    for t in (0.0, 0.16, 0.32, 0.48, 0.63, 0.77, 0.89, 1.0):          # a square laid over the half ellipse of the tip
        X = v * math.sqrt(1 - t * t / 2); Y = t * np.sqrt(1 - v * v / 2); x, y = X * nar(Y) * (R0 - b), yw + Y * (lt - b); o = V(X[-1] * lt, Y[-1] * R0); o /= np.linalg.norm(o); R.append((x, y, b, (-o[0], o[1]), (o[0], o[1])))
    n = np.stack([X * lt, Y * R0], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); body = len(R)          # over the edge of the tip: two more rows, thinner and further out
    for k, (f, c) in enumerate(((0.62, 0.72), (0.98, 0.26))): R.append((x + n[:, 0] * b * f, y + n[:, 1] * b * f, b * (1 - f) + 2e-5, (-o[0], o[1]), (o[0], o[1])))
    cnt = {"k": 0}
    def TT(x_, y_): cnt["k"] += 1; k = cnt["k"] - 1; return T1(y_) * (1 if k < body else (0.72, 0.26)[k - body])
    return leaf(R, Z, TT, STEEL, caps=(True, "strip"))

def _oval(w, t, n=14, p=2.4): a = 2 * math.pi * np.arange(n) / n; e = 2 / p; return np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * w, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * t], 1)

def table_knife(L=0.236, blade=0.112):
    """Forged in one piece: heavy oval handle, a collar, blade with a straight back and a full cutting side (-X) that meet in a blunt round end high up at the back; ground teeth on its front half."""
    y0 = L - blade; n = 12; hw = _round_end(curve([(0, 0.0098), (0.2 * y0, 0.0094), (0.7 * y0, 0.0073), (0.94 * y0, 0.0060), (y0, 0.0060)]), 0, 0.0070); ht = curve([(0, 0.0021), (0.3 * y0, 0.0034), (0.8 * y0, 0.0037), (0.94 * y0, 0.0031), (y0, 0.0030)]); L0 = []; ring = lambda y, a, t, p=2.4: L0.append((lambda q: np.stack([q[:, 0], np.full(n, y), q[:, 1]], 1))(_oval(a, t, n, p)))
    for y in [0.0002, 0.0010, 0.0028, 0.0058, 0.012, 0.030, 0.055, 0.080, 0.100, y0 - 0.0068]: ring(y, hw(y), float(ht(y)) * (0.55 + 0.45 * min(1, y / 0.006)))
    for dy, a, t in ((-0.0060, 0.0059, 0.0029), (-0.0056, 0.0064, 0.0035), (-0.0048, 0.0068, 0.0038), (-0.0030, 0.0069, 0.0038), (-0.0018, 0.0067, 0.0034), (-0.0011, 0.0064, 0.0026)): ring(y0 + dy, a, t)          # the collar: 4 mm, rounded on both sides
    xb, rt, k = 0.0076, 0.0070, 0.027; xt = xb - rt; run = curve([(0, -0.0064), (0.007, -0.0098), (0.018, -0.0110), (0.045, -0.0117), (blade - k, -0.0120), (blade, -0.0120)]); T_ = curve([(0, 0.0024), (0.008, 0.0014), (0.020, 0.00118), (0.070, 0.0010), (blade, 0.00062)])
    back = lambda y: float(np.interp(y, [0, 0.006], [0.0062, xb])) if y < blade - rt else xt + math.sqrt(max(rt * rt - (y - blade + rt) ** 2, 0)); cut = lambda y: float(run(y)) if y < blade - k else xt - (xt - float(run(y))) * math.sqrt(max(1 - ((y - blade + k) / k) ** 2, 0))
    ys = [0.0004, 0.002, 0.0045, 0.008, 0.013, 0.020, 0.030, 0.0385] + list(np.arange(0.042, 0.0975, 0.0006)) + [blade - k * (1 - math.sin(RAD(a))) for a in (27, 36, 45, 53, 60, 66, 72, 77, 81.5, 85, 87.5)]; a = 2 * math.pi * np.arange(n) / n
    for i, y in enumerate(sorted(ys)):
        x1, x0 = back(y), cut(y); tooth = 0.0003 * (i % 2) if 0.042 < y < 0.097 else 0; c, h = (x0 + tooth + x1) / 2, (x1 - x0 - tooth) / 2; q = _oval(h, 1, n, 2.2); u = (q[:, 0] / h + 1) / 2; z = np.sign(q[:, 1]) * float(T_(y)) * np.minimum(1, np.abs(q[:, 1]) ** 0.5 * 1.1) * (0.16 + 0.84 * smooth(u / 0.72)); L0.append(np.stack([c + q[:, 0], np.full(n, y0 + y), z], 1))
    return loft(L0, STEEL)

def cutlery(kind="fork", seed=0):
    if kind in ("fork", "fork_salad", "fork_serving"):
        a = {"fork": dict(), "fork_salad": dict(L=0.178, W=0.0250, tine=0.043, neck=0.0034, end=0.0094), "fork_serving": dict(L=0.238, W=0.0340, tine=0.060, tines=3, neck=0.0046, end=0.0118)}[kind]; return _done(fork(**a), {"fork": "fork", "fork_salad": "salad fork", "fork_serving": "serving fork"}[kind], (0.32, 0.56, 0.68, 0.80, 0.91))
    if kind in ("spoon", "teaspoon", "spoon_serving"):
        a = {"spoon": dict(), "teaspoon": dict(L=0.158, W=0.0322, bowl=0.0480, deep=0.0066, neck=0.0027, end=0.0074, wide=0.40, sharp=0.12, arch=0.91, waist=0.70, thick=0.92), "spoon_serving": dict(L=0.236, W=0.0560, bowl=0.0800, deep=0.0128, neck=0.0044, end=0.0118)}[kind]; W = a.get("W", 0.0425); return _done(spoon(**a), {"spoon": "spoon", "teaspoon": "teaspoon", "spoon_serving": "serving spoon"}[kind], (0.32, 0.58, 0.70, 0.86), (-0.20 * W, 0.20 * W))
    if kind == "knife": return _done(table_knife(), "table knife", (0.508,), blade=True)
    if kind in ("fork_kid", "spoon_kid"):                 # steel head in a fat plastic handle
        head = fork(L=0.150, W=0.0215, tine=0.026, tines=3, neck=0.0032, end=0.0060) if kind == "fork_kid" else spoon(L=0.150, W=0.0310, bowl=0.0440, deep=0.0062, neck=0.0032, end=0.0060); col = "tableware_teal" if kind == "fork_kid" else "tableware_orange"; y = np.array([-0.004, -0.0035, -0.002, 0.001, 0.008, 0.025, 0.045, 0.062, 0.071, 0.0745, 0.0755]); w = curve([(-0.004, 0.0030), (-0.0035, 0.0052), (-0.002, 0.0074), (0.001, 0.0088), (0.008, 0.0098), (0.025, 0.0092), (0.045, 0.0078), (0.062, 0.0076), (0.071, 0.0070), (0.0745, 0.0058), (0.0755, 0.0046)]); zc = curve([(-0.004, 0.0016), (0.02, 0.0026), (0.045, 0.0058), (0.0755, 0.0106)])
        head.weld().outward(); h = loft([np.stack([q[:, 0], np.full(16, a), q[:, 1] + float(zc(a))], 1) for a in y for q in [_oval(float(w(a)), float(w(a)) * 0.62, 16)]], col).outward(); m = h.volume() * 1050 + head.volume() * 0.72 * RHO["metal"]; g = Geo().merge(head, h); g.turn(rot("x", level(g.P))); g.move((0, 0, -g.lo[2])); return Shape(g, "plastic", "kids fork" if kind == "fork_kid" else "kids spoon", mass=m, cols=cells(g, [0.030, 0.0765, 0.105, 0.130])).rest()
    if kind == "chopstick":
        y = np.array([0, 0.0006, 0.0025, 0.06, 0.11, 0.16, 0.2225, 0.2246, 0.225]); r = [0.0022, 0.0036, 0.0041, 0.0039, 0.0034, 0.0026, 0.0016, 0.0012, 0.0006]; p = [5, 5, 5, 5, 4, 2.4, 2, 2, 2]; g = loft([np.stack([q[:, 0], np.full(12, a), q[:, 1]], 1) for a, b, c in zip(y, r, p) for q in [_oval(b, b, 12, c)]], POM).outward(); g.paint("k_maple", lambda c, n: 0.012 < c[1] < 0.075); g.move((0, 0, 0.0041)); g.turn(rot("x", level(g.P))); g.move((0, 0, -g.lo[2])); return Shape(g, "wood", "chopstick", mass=g.volume() * 760, cols=cells(g, [0.11])).rest()
    if kind == "opener":                                  # flat bar opener, stamped from 2.4 mm sheet: a slot for the crown cap with a tab that catches its edge
        n = 64; ang = np.linspace(-math.pi / 2, 1.5 * math.pi, n, endpoint=False); head = np.array([(0.0218 * math.cos(q), 0.0165 * math.sin(q) * (1.0 if q < math.pi or q > 2 * math.pi else 1.0)) for q in ang]); arm = [(0.0092, -0.1090), (0.0088, -0.0760), (0.0080, -0.0420), (0.0082, -0.0300), (0.0104, -0.0190)]
        end = [(0.0092 * math.cos(q), -0.1090 + 0.0092 * math.sin(q)) for q in np.linspace(-math.pi / 2, 0, 9)[:-1]]; half = end + arm; keep = [p for p in head if p[1] > -0.0095 and p[0] >= 0]; right = thin(fair(spline(np.array(half[8:] + [tuple(p) for p in keep]), 6), 0.0042), 7, 3e-5); right = np.vstack([np.array(end), right]); right[-1, 0] = 0.0; left = right[1:-1][::-1] * (-1, 1); out = np.vstack([right, left])
        def slot(q):          # superellipse 32 x 18 mm, the side towards the handle carries the tab
            c, d = abs(math.cos(q)) / 0.0160, abs(math.sin(q)) / 0.0090; r = (c ** 2.7 + d ** 2.7) ** (-1 / 2.7); w = (q + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi; return r - 0.0030 * float(smooth((0.62 - abs(w)) / 0.16))
        g = holed(out, (0, 0.0012, slot, n), [(0.0006, -0.0012), (0.00015, -0.00098), (0, -0.0006), (0, 0.0006), (0.00015, 0.00098), (0.0006, 0.0012)], BRUSHED); return Shape(g, "metal", "bottle opener", collider="hull").rest()
    raise ValueError(kind)

# ------------------------------------------------------------------ kitchen knives: blade frame first (heel at y 0, tip +Y, spine x 0, edge -X, plane z 0)
KNIFE = {   # blade length, height, spine at the heel, line of the spine, line of the edge (share of the length, share of the height), handle length
    "chef": dict(name="chef's knife", L=0.205, H=0.0465, s=0.00115, spine=[(0, 0), (0.55, 0), (0.80, 0.055), (0.93, 0.19), (1, 0.38)], edge=[(0, 1), (0.35, 0.985), (0.60, 0.925), (0.78, 0.81), (0.90, 0.655), (0.97, 0.50), (1, 0.40)], hl=0.122),
    "santoku": dict(name="santoku", L=0.172, H=0.0465, s=0.0010, spine=[(0, 0), (0.60, 0.01), (0.80, 0.09), (0.92, 0.30), (0.975, 0.55), (1, 0.80)], edge=[(0, 1), (0.6, 0.99), (0.85, 0.96), (0.96, 0.905), (1, 0.84)], hl=0.120),
    "bread": dict(name="bread knife", L=0.203, H=0.0330, s=0.0010, spine=[(0, 0), (0.80, 0.0), (0.92, 0.10), (0.975, 0.34), (1, 0.62)], edge=[(0, 1), (0.5, 1.0), (0.9, 0.97), (0.97, 0.88), (1, 0.70)], hl=0.122),
    "utility": dict(name="utility knife", L=0.150, H=0.0265, s=0.0009, spine=[(0, 0), (0.60, 0.02), (0.85, 0.13), (1, 0.36)], edge=[(0, 1), (0.4, 0.97), (0.75, 0.80), (0.92, 0.57), (1, 0.40)], hl=0.108),
    "paring": dict(name="paring knife", L=0.088, H=0.0205, s=0.0008, spine=[(0, 0), (0.55, 0.02), (0.82, 0.15), (1, 0.40)], edge=[(0, 1), (0.45, 0.96), (0.78, 0.78), (0.93, 0.56), (1, 0.44)], hl=0.098)}
TANG = 0.0011

def _notch(k):
    """Finger notch between handle and heel: radius, and the height x of its edge at y (-radius to 0)."""
    small = min(1.0, k["hl"] / 0.122); hb = 0.0205 * small; r = min(0.0075, k["H"] - hb - 0.0012); return r, (lambda y: -hb if y <= -r else -(hb + r) + math.sqrt(max(r * r - (min(y, 0.0) + r) ** 2, 0)))

def _blade(k, kind):
    """Loops of eight points: rounded spine, flat grind, and the small polished bevel of the edge. Behind the heel the plate runs on into the bolster, its lower edge is the finger notch."""
    L, H = k["L"], k["H"]; sp, ed = curve(k["spine"]), curve(k["edge"]); out = []; r, no = _notch(k); t0 = k["s"]
    def row(x0, x1, y, t, g, b, c): out.append([(x0, y, -0.6 * t), (x0, y, 0.6 * t), (x0 - c, y, t), (x1 + g, y, b), (x1, y, 0.00004), (x1, y, -0.00004), (x1 + g, y, -b), (x0 - c, y, -t)])
    for q in [-r - 0.0030, -r] + [-r + r * math.sin(RAD(a)) for a in (15, 30, 44, 57, 69, 80)] + [0.0]: row(0, no(q) + (0.0003 if q < -0.0012 else 0.0), q, t0, 0.0004, t0 * 0.75, 0.0004)
    if kind == "bread": n = 26; f = np.unique(np.concatenate([[0.002, 0.02, 0.035]] + [0.05 + (i + np.array([0.0, 0.22, 0.5, 0.78])) * (0.90 / n) for i in range(n)] + [[0.95, 0.965, 0.978, 0.989, 0.996, 1.0]]))
    else: f = np.concatenate([[0.0022, 0.02], np.linspace(0.08, 0.72, 9), np.linspace(0.77, 0.96, 9), [0.975, 0.987, 0.995, 1.0]])
    row(0, -H * float(ed(0)) + 0.0005, 0.00001, t0, 0.0010, t0 * 0.17, 0.0004)          # the corner of the heel is broken, not sharp
    for s in f:
        x0, x1 = -H * float(sp(s)), -H * float(ed(s))
        if kind == "bread" and 0.05 <= s <= 0.95: q = ((s - 0.05) / 0.90 * 26) % 1.0; x1 += 0.0016 * math.sin(math.pi * q) ** 0.8          # scallops with sharp points between them
        h = max(x0 - x1, 0.0007); t = t0 * (1 - 0.42 * s) * min(1, 0.45 + 0.55 * h / (0.35 * H)); g = min(0.0008 if kind != "bread" else 0.0034, h * 0.4); b = max(0.00020, t * 0.15) if kind != "bread" else t * 0.8; row(x0, x0 - h, s * L, t, g, b, min(0.0004, h * 0.2))
    return np.array(out)

def knife_geo(kind):
    k = KNIFE[kind]; hl_, small = k["hl"], min(1.0, k["hl"] / 0.122); g = Geo(); B = _blade(k, kind); b = loft(B, BLADE, by=lambda i, r: STEEL if i in (3, 4, 5) and r > 8 else BLADE); b.UV = [[(p[1], p[0]) if len(f) == 4 else (p[0], p[2]) for p in b.P[list(f)]] for f in b.F]; g.merge(b.weld(1e-7).outward())          # grinding lines run from the spine to the edge; the edge itself is a polished band of its own
    top = curve([(0, -0.0006), (0.10, -0.0010), (0.30, 0.0004), (0.55, 0.0012), (0.80, 0.0002), (0.93, -0.0026), (1, -0.0060)]); low = curve([(0, -0.0205), (0.08, -0.0216), (0.28, -0.0232), (0.50, -0.0226), (0.72, -0.0230), (0.88, -0.0275), (0.96, -0.0282), (1, -0.0240)]); th = curve([(0, 0.0066), (0.2, 0.0082), (0.55, 0.0090), (0.85, 0.0086), (0.95, 0.0076), (1, 0.0058)]); yb = -0.0150 * small; F = [0, 0.02, 0.06, 0.12, 0.20, 0.30, 0.42, 0.55, 0.68, 0.79, 0.87, 0.93, 0.97, 0.99, 1.0]; R = []
    def ring(x1, x0, t, y, r, tg=TANG):                    # x1 spine side, x0 edge side, half thickness t: flat strips for the tang at both narrow sides, corners rounded
        a = [RAD(q) for q in (22, 45, 68)]; r = min(r, t - tg - 1e-5, (x1 - x0) * 0.45); h = []; c = [(x1 - r, t - r, 0), (x0 + r, t - r, 1)]
        h += [(x1, -tg), (x1, tg)] + [(c[0][0] + r * math.cos(q), c[0][1] + r * math.sin(q)) for q in a] + [(c[0][0], t), (c[1][0], t)] + [(c[1][0] - r * math.sin(q), c[1][1] + r * math.cos(q)) for q in a] + [(x0, tg), (x0, -tg)]
        h += [(c[1][0] - r * math.cos(q), -c[1][1] - r * math.sin(q)) for q in a] + [(c[1][0], -t), (c[0][0], -t)] + [(c[0][0] + r * math.sin(q), -c[0][1] - r * math.cos(q)) for q in a]; return np.array([(x, y, z) for x, z in h])
    H = lambda s: (float(top(s)) * small, float(low(s)) * small)
    for s in F: (x1, x0), e = H(s), 1.0 if s < 0.985 else 0.90; m = (x1 + x0) / 2; R.append(ring(m + (x1 - m) * e, m + (x0 - m) * e, float(th(s)) * small * (e if s < 1 else 0.72), yb - (hl_ + yb) * s, 0.0052 * small))
    g.merge(loft(R, POM, by=lambda i, r: STEEL if i in (0, 10) or i == -1 and r == 0 else POM).outward())          # segments 0 and 10 are the edges of the tang
    x1, x0 = H(0); r_, no = _notch(k); ease = curve([(0, 1.0), (0.10, 1.0), (0.26, 0.84), (0.45, 0.50), (0.64, 0.22), (0.82, 0.065), (0.93, 0.015), (1, 0)]); y1 = 0.0012; N = []          # forged bolster: level with the scales, then it sweeps down to the blade over 14 mm; its underside is the finger notch
    for u in (-0.03, 0.0, 0.07, 0.14, 0.21, 0.28, 0.36, 0.44, 0.52, 0.60, 0.68, 0.76, 0.84, 0.91, 0.96, 1.0): y = yb + u * (y1 - yb); q = float(ease(max(u, 0))); t = k["s"] * 0.95 + (0.0066 * small - k["s"] * 0.95) * q; N.append(ring((x1 - 0.0003) * (1 - max(u, 0)) - 0.0001, (no(y) if y < 0 else no(0)) + 0.0002 + 0.0010 * max(0.0, u - 0.8) / 0.2, t, y, 0.0045 * small * max(q, 0.05), min(TANG, 0.8 * t)))
    g.merge(loft(N, STEEL).outward())
    for s in (0.17, 0.47, 0.77):                          # three rivets, ground flush, a tenth of a millimetre proud
        (x1, x0), t, y, r = H(s), float(th(s)) * small, yb - (hl_ + yb) * s, 0.0037 * small
        for sg in (-1, 1): d = lathe([(0, -0.0006), (r, -0.0006), (r, 0.00006), (r * 0.94, 0.00011), (0, 0.00015)], 20, STEEL); d = d if sg > 0 else d.turn(rot("x", 180)); g.merge(d.move(((x1 + x0) / 2, y, sg * t)))
    # etched mark near the heel on the side that lies up, a bit more than a quarter of the blade long
    name = "blade_" + kind; u0, v0, u1, v1 = region(name); a, w = 0.010 if kind != "paring" else 0.007, 0.273 * k["L"]; hh = w * _REG[name][3] / _REG[name][2]; xa = -min(0.24 * k["H"], 0.0100); xm = xa - hh; zz = lambda x: k["s"] + (k["s"] * 0.15 - k["s"]) * (-x / k["H"]) * 0.80 + 0.00010; g.add([(xm, a, zz(xm)), (xm, a + w, zz(xm)), (xa, a + w, zz(xa)), (xa, a, zz(xa))], [(3, 2, 1, 0)], [[(u1, v1), (u0, v1), (u0, v0), (u1, v0)]], ETCH); return g

def _lie(kind):
    """How the blade frame lies on a table: rotation and shift of the resting pose."""
    g = knife_geo(kind); P = g.P; A = rot("x", level(P)); Q = P @ A.T; l, h = Q.min(0), Q.max(0); return A, np.array([-(l[0] + h[0]) / 2, -(l[1] + h[1]) / 2, -l[2]]), g

def knife(kind="chef", seed=0):
    k = KNIFE[kind]; A, t, g = _lie(kind); small = min(1.0, k["hl"] / 0.122); m = {"chef": 0.232, "santoku": 0.188, "bread": 0.176, "utility": 0.112, "paring": 0.078}[kind]; y = g.P[:, 1]; hull = lambda p: ("hull", p @ A.T + t)
    ends = [np.array(p) for p in ((-k["H"] * 0.995, 0.004, 0), (-k["H"] * curve(k["edge"])(0.97), k["L"] * 0.97, 0))]; ends = [tuple(round(float(c), 4) for c in A @ p + t) for p in ends]; cols = [hull(g.P[y < -0.0060 * small]), hull(g.P[(y >= 0) & (np.abs(g.P[:, 2]) < k["s"] * 1.02)])]
    g.turn(A).move(t); mid = tuple((np.array(ends[0]) + np.array(ends[1])) / 2)
    return Shape(g, "metal", k["name"], mass=m, cols=cols, fx=[("blade", {"part": "blade", "from": list(ends[0]), "to": list(ends[1])}, (0, 0, 0))], behavior="cutter", sharp=True, grip={"rot": [0, -90, 0], "dist": 0.44, "right": 0.12, "up": -0.17, "upright": False})

# ------------------------------------------------------------------ knife block: side view in (y, z), slots at a right angle to the sloping face
LEAN = 33.0; _n, _e = V(0, -math.sin(RAD(LEAN)), math.cos(RAD(LEAN))), V(0, math.cos(RAD(LEAN)), math.sin(RAD(LEAN)))          # out of the slots, up along the face
A1 = V(0, -0.1275, 0.125); FACE = 0.165; SLOT = 0.0040; BACK = 0.1250
BLOCK = {"chef": (-0.0325, 0.103, 0.158, 0.178, 0.212), "santoku": (0.0, 0.103, 0.158, 0.180, 0.180), "bread": (0.0325, 0.118, 0.158, 0.198, 0.211), "utility": (-0.0325, 0.050, 0.082, 0.158, 0.158), "paring": (0.0, 0.058, 0.084, 0.096, 0.096), "spare": (0.0325, 0.050, 0.082, 0.150, 0.150)}          # x, from, to along the face, depth at both ends
def in_block(kind):
    """Place and turn (Blender degrees) of a knife in the frame of the block: the bolster rests on the face, the edge looks down, half a millimetre of air."""
    A, t, g = _lie(kind); k = KNIFE[kind]; x, a, b, *_ = BLOCK[kind]; B = np.stack([_e, -_n, V(-1, 0, 0)], 1); heel = A1 + _e * (b - 0.0035) - _n * 0.0040 + V(x, 0, 0); R = B @ A.T; at = heel - R @ t; return tuple(float(c) for c in at), euler(R)          # blade frame: spine (+X) up the face, tip (+Y) into the block

HOLE = (-0.01625, 0.136, 0.0045)          # x, along the face, radius: for a honing steel. The family owns a sharpener instead, so it stays empty
def _grain(g, seed):
    """Grain along the slots, as such blocks are glued up: long grain on the sides, end grain on the sloping face."""
    q = np.random.default_rng(seed).uniform(0, 3, 2); end = g.slot("tableware_oak_end")
    for i, f in enumerate(g.F):
        p = g.P[list(f)]; n = sum((np.cross(p[j] - p[0], p[j + 1] - p[0]) for j in range(1, len(f) - 1)), np.zeros(3)); n = n / max(np.linalg.norm(n), 1e-15); u, v = (_e, _n) if abs(n[0]) > 0.7 else (V(1, 0, 0), _e if abs(n @ _n) > 0.7 else V(0, 0, 1)); g.UV[i] = [(float(c @ u) + q[0], float(c @ v) + q[1]) for c in p]
        if abs(n @ _n) > 0.7: g.M[i] = end
    return g
def _drill(g, at, r, deep, n=22):
    """Round hole into the largest face that looks along _n."""
    best = max((i for i, f in enumerate(g.F) if len(f) == 4 and np.cross(g.P[f[1]] - g.P[f[0]], g.P[f[2]] - g.P[f[0]]) @ _n > 0), key=lambda i: (np.cross(g.P[g.F[i][1]] - g.P[g.F[i][0]], g.P[g.F[i][2]] - g.P[g.F[i][0]]) @ _n)); f, m = g.F.pop(best), g.M.pop(best); g.UV.pop(best); mid = A1 + _e * at[1] + V(at[0], 0, 0); ex = V(1, 0, 0); ax = lambda p: math.atan2((p - mid) @ _e, (p - mid) @ ex) % (2 * math.pi); s = 0.0004
    a = np.arange(n) * 2 * math.pi / n; rings = [(r + s, 0.0), (r, s), (r, deep)]; k = len(g.P); g.P = np.vstack([g.P] + [np.array([mid + (ex * math.cos(q) + _e * math.sin(q)) * c - _n * d for q in a]) for c, d in rings] + [(mid - _n * (deep + 0.001))[None]]); co = sorted(f, key=lambda v: ax(g.P[v])); ca = [ax(g.P[v]) for v in co]; own = [min(range(4), key=lambda c: abs((q + math.pi / n - ca[c] + math.pi) % (2 * math.pi) - math.pi)) for q in a]; F = []
    for i in range(n):
        j = (i + 1) % n; F.append((k + j, k + i, co[own[i]]))
        if own[j] != own[i]: F.append((k + j, co[own[i]], co[own[j]]))
        F += [(k + i, k + j, k + n + j, k + n + i), (k + n + i, k + n + j, k + 2 * n + j, k + 2 * n + i), (k + 2 * n + i, k + 2 * n + j, k + 3 * n)]
    g.F += F; g.UV += [[(0, 0)] * len(q) for q in F]; g.M += [m] * len(F); return g

def knife_block(seed=0):
    top = A1 + FACE * _e; zb = float(top[2] - (BACK - top[1]) / math.tan(RAD(LEAN))); prof = [(-0.1275, 0.0), (BACK, 0.0), (BACK, zb), (float(top[1]), float(top[2])), (float(A1[1]), float(A1[2]))]          # the lower back is cut upright, so the block is no longer than it must be
    soft = np.array(fillet([(0, 0), (*prof[1], 0.004), (*prof[2], 0.010), (*prof[3], 0.004), (*prof[4], 0.004), (*prof[0], 0.003), (0, 0)], 22)[:-1])
    w = 0.110; xs = sorted({q[0] for q in BLOCK.values()}); cuts = [-w / 2] + [v for x in xs for v in (x - SLOT / 2, x + SLOT / 2)] + [w / 2]; g = Geo(); cols = []
    for i in range(0, len(cuts), 2):                       # the solid staves, their edges broken by a hair: that is the glue joint one sees
        a, b = cuts[i], cuts[i + 1]; r = 0.0028; j = 0.00018; lv = [(r, a), (r * 0.62, a + r * 0.076), (r * 0.293, a + r * 0.293), (r * 0.076, a + r * 0.62), (0, a + r)] if i == 0 else [(j, a), (0, a + j)]; lv += [(0, b - r), (r * 0.076, b - r * 0.62), (r * 0.293, b - r * 0.293), (r * 0.62, b - r * 0.076), (r, b)] if i == len(cuts) - 2 else [(0, b - j), (j, b)]
        st = solid(soft, lv, OAK if i % 4 == 0 else "tableware_oak_b", "yz"); st = _drill(st, HOLE, HOLE[2], 0.150) if a < HOLE[0] < b else st; g.merge(_grain(st, 31 + i)); pad = 0.0004; cols.append(("hull", np.array([(x, y, z) for x in (a + (pad if i else 0), b - (pad if i < len(cuts) - 2 else 0)) for y, z in prof])))
    for x in xs:                                           # between them a layer as thick as a blade, cut out where the slots are
        on = sorted((q for q in BLOCK.values() if q[0] == x), key=lambda q: q[1]); sk = inset(soft, 0.0001); fa = max(range(len(sk)), key=lambda i: float((sk[i] - sk[(i + 1) % len(sk)]) @ _e[1:]) if abs(float((sk[i] - sk[(i + 1) % len(sk)]) @ _n[1:])) < 1e-5 else -1); p = [tuple(map(float, q)) for q in sk[: fa + 1]]; at = lambda e, d: tuple(float(c) for c in (A1 + _e * e - _n * d)[1:])
        for q in on[::-1]: p += [at(q[2], 0.0001), at(q[2], q[4]), at(q[1], q[3]), at(q[1], 0.0001)]
        p += [tuple(map(float, q)) for q in sk[fa + 1:]]; g.merge(_grain(solid(lambda d, p=p: np.array(p), [(0, x - SLOT / 2), (0, x + SLOT / 2)], OAK, "yz"), 47 + int(x * 1000)))
        lo = 0.0
        for q in on + [None]:                              # what stays of the layer, as convex pieces: ribs between the slots and the part below them
            hi = q[1] if q else FACE; D = 0.150; c = [A1 + _e * lo, A1 + _e * hi, A1 + _e * hi - _n * D, A1 + _e * lo - _n * D]
            if hi - lo > 0.004: cols.append(("hull", np.array([(X, c_[1], max(c_[2], 0.0)) for X in (x - SLOT / 2 - pad, x + SLOT / 2 + pad) for c_ in c])))
            lo = q[2] if q else lo
        for q in on:                                       # rims rubbed dark by years of blades, strongest at the lower end where the edge goes in
            u0, v0, u1, v1 = region("pool"); vm = (v0 + v1) / 2
            for sg in (-1, 1):
                rows = [(x + sg * (SLOT / 2 + 0.0002), 0.0, vm), (x + sg * (SLOT / 2 + 0.0026), 0.0, v0)]; pt = lambda e, X: tuple(A1 + _e * e + _n * 0.00006 + V(X, 0, 0)); f = [pt(q[1] - 0.0015, rows[0][0]), pt(q[2] + 0.0015, rows[0][0]), pt(q[2] + 0.0015, rows[1][0]), pt(q[1] - 0.0015, rows[1][0])]; uv = [(u0, vm), (u1, vm), (u1, v0), (u0, v0)]
                if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])) @ _n < 0: f, uv = f[::-1], uv[::-1]
                g.add(f, [(0, 1, 2, 3)], [uv], POOL)
    pl = slab((0.0340, 0.0010, 0.0130), 0.0003, 0.0016, BRUSHED, (0, -0.1279, 0.0400), grain="x"); g.merge(pl)          # small plate of the maker, two pins
    for x in (-0.0146, 0.0146): g.merge(lathe([(0, 0), (0.0010, 0), (0.00085, 0.0003), (0, 0.0005)], 12, STEEL).turn(rot("x", 90)).move((x, -0.1284, 0.0400)))
    u0, v0, u1, v1 = region("blade_paring"); yq = -0.12852; g.add([(-0.0118, yq, 0.0359), (0.0118, yq, 0.0359), (0.0118, yq, 0.0441), (-0.0118, yq, 0.0441)], [(0, 1, 2, 3)], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], ETCH)
    for sx in (-1, 1):                                     # rubber feet
        for y in (-0.108, BACK - 0.020): g.merge(lathe([(0, -0.0020), (0.0062, -0.0020), (0.0070, -0.0014), (0.0070, 0.0004), (0, 0.0004)], 20, "k_rubber_black").move((sx * 0.040, y, 0)))
    cols.append(box((0.092, 0.227, 0.0020), (0, -0.0015, -0.0010))); sh = Shape(g, "wood", "knife block", mass=2.25, cols=cols); return sh.shift((0, 0, 0.0020))
BLOCK_Z = 0.0020          # the feet lift the block: add this to in_block

# ------------------------------------------------------------------ boards and trays
def crumbs(n, w, d, z, seed, mat="tableware_crumb", spot=(0, 0)):
    """Bread crumbs: crooked little octahedra, dense in the middle."""
    q = np.random.default_rng(seed); g = Geo()
    for _ in range(n):
        r = 0.0005 + 0.0011 * q.random() ** 2; x, y = spot[0] + q.normal(0, w), spot[1] + q.normal(0, d); p = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float) * r * q.uniform(0.6, 1.35, (6, 1)); p[:, 2] *= 0.75; p = p @ rot("z", q.uniform(0, 360)).T; p += (x, y, z - p[:, 2].min()); F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]; g.add(p, F, [[(p[i][0], p[i][1]) for i in f] for f in F], mat)
    return g

def flat(name, w, h, at, turn=0, z=0.0, mat=PRINT):
    """Flat picture lying up."""
    u0, v0, u1, v1 = region(name); c, s = math.cos(RAD(turn)), math.sin(RAD(turn)); P = [(at[0] + a * c - b * s, at[1] + a * s + b * c, z) for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]; return Geo().add(P, [(0, 1, 2, 3)], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], mat)

BOARD = {"maple": (0.460, 0.305, 0.0220), "walnut": (0.380, 0.250, 0.0200), "endgrain": (0.400, 0.300, 0.0380), "plastic": (0.360, 0.250, 0.0090)}
def cutting_board(kind="maple", seed=0, crumb=0, used=True):
    w, d, h = BOARD[kind]; end = lambda c, n: abs(n[0]) > 0.7
    if kind == "maple":                                    # edge glued staves, juice groove 11 x 4 mm
        r = 0.0030; lv = [(r, 0), (r * 0.29, r * 0.29), (0, r), (0, h - r), (r * 0.29, h - r * 0.29), (r, h), (0.0140, h), (0.0158, h - 0.0026), (0.0195, h - 0.0040), (0.0232, h - 0.0026), (0.0250, h)]; g = solid(lambda i: rrect(w - 2 * i, d - 2 * i, 0.012 - min(i, 0.003), 4), lv, MAPLE).box_uv("x", 60 + seed); g.paint("tableware_endgrain", end)
        g.merge(flat("burn_maple", 0.050, 0.025, (w / 2 - 0.058, -d / 2 + 0.044), 0, h + 0.00012)); mass, nm = 2.05, "cutting board"
    elif kind == "walnut":
        r = 0.0035; lv = [(r, 0), (r * 0.29, r * 0.29), (0, r), (0, h - r), (r * 0.29, h - r * 0.29), (r, h)]; g = holed(rrect(w, d, 0.028, 7), (w / 2 - 0.036, 0, 0.0130), lv, WALNUT).box_uv("x", 70 + seed); g.merge(flat("burn_walnut", 0.045, 0.0135, (-w / 2 + 0.050, -d / 2 + 0.028), 0, h + 0.00012)); mass, nm = 1.15, "cutting board"
    elif kind == "plastic":
        r = 0.0015; lv = [(r, 0), (0, r), (0, h - r), (r, h)]; g = holed(rrect(w, d, 0.022, 6), (w / 2 - 0.026, 0, 0.020, 0.088, 0.0095), lv, "tableware_hdpe").box_uv("x", seed); mass, nm = 0.74, "cutting board"
    else:                                                  # blocks of end grain, each from another place of the log, joints not in line
        r = 0.0030; q = np.random.default_rng(80 + seed); g = solid(lambda i: rrect(w - 2 * i, d - 2 * i, 0.010 - min(i, 0.003), 4), [(r, 0), (r * 0.29, r * 0.29), (0, r), (0, h - r), (r * 0.29, h - r * 0.29), (r, h)], "tableware_endgrain"); g.box_uv("z", seed); nx = 9; bw, bd = (w - 2 * r) / nx, (d - 2 * r) / 7; P, F, U = [], [], []
        for z, up in ((h + 0.00008, 1), (-0.00008, 0)):    # the caps are replaced by a mosaic a hair above them
            for i in range(nx):
                x0 = -w / 2 + r + i * bw; off = (0.5 * bd if i % 2 else 0); ys = [-d / 2 + r] + [-d / 2 + r + off + j * bd for j in range(1, 7 + (1 if off else 0)) if off + j * bd < d - 2 * r - 1e-6] + [d / 2 - r]
                if off: ys.insert(1, -d / 2 + r + off)
                for a, b in zip(ys, ys[1:]):
                    c = 0.010 if (i in (0, nx - 1) and (a == ys[0] or b == ys[-1])) else 0; x1 = x0 + bw; k = len(P); o = q.uniform(0, 0.48, 2); t = RAD(q.choice((0, 90, 180, 270)) + q.uniform(-7, 7)); pts = [(x0, a), (x1, a), (x1, b), (x0, b)]
                    if c:                                  # the four corners of the board are round
                        cx, cy = (0 if i == 0 else 1), (0 if a == ys[0] else 1); m = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}[(cx, cy)]; p0 = V(*pts[m]); nxt, prv = V(*pts[(m + 1) % 4]), V(*pts[(m - 1) % 4]); cc = 0.0075; pts[m:m + 1] = [tuple(p0 + (prv - p0) / np.linalg.norm(prv - p0) * cc), tuple(p0 + (prv - p0) / np.linalg.norm(prv - p0) * cc * 0.29 + (nxt - p0) / np.linalg.norm(nxt - p0) * cc * 0.29), tuple(p0 + (nxt - p0) / np.linalg.norm(nxt - p0) * cc)]
                    P += [(x, y, z) for x, y in pts]; f = tuple(range(k, k + len(pts))); uv = [(o[0] + x * math.cos(t) - y * math.sin(t), o[1] + x * math.sin(t) + y * math.cos(t)) for x, y in pts]; F.append(f if up else f[::-1]); U.append(uv if up else uv[::-1])
        mosaic = Geo().add(P, F, U, "tableware_endgrain"); mass, nm = 3.0, "butcher block"; g.merge(mosaic)
    if used and kind != "endgrain": a = 0.050 if kind == "maple" else 0.002; g.merge(flat("wear_" + kind, w - a, d - a, (0, 0), 0, h + 0.00006, WEAR))          # every board has marks of its own over its whole face
    if crumb: g.merge(crumbs(crumb, 0.050, 0.032, h, seed + 9, spot=(0.05, 0.01)))
    return Shape(g, "plastic" if kind == "plastic" else "wood", nm, mass=mass, collider="box" if not crumb else "compound", cols=[box((w, d, h), (0, 0, h / 2))] if crumb else ())

def tray(kind="oak", seed=0):
    if kind == "black":                                    # spun sheet steel, powder coated, rolled rim
        o = fillet([(0, 0), (0.1580, 0, 0.010), (0.1720, 0.0190)], 15); i = [(r - 0.0009 * (1 if z > 0.004 else 0.4), z + 0.0011) for r, z in o][::-1]; rim = [(0.1735, 0.0200), (0.1748, 0.0204), (0.1758, 0.0217), (0.1755, 0.0232), (0.1742, 0.0241), (0.1727, 0.0238), (0.1717, 0.0226), (0.1714, 0.0212)]; g = lathe(o + rim + i[1:-1] + [(0, 0.0011)], 80, BLACK, planar=0.6); return Shape(g, "metal_thin", "round tray", mass=0.86)
    w, d, t, b, hc, n = 0.460, 0.320, 0.0110, 0.0080, 0.0420, 6; fh = hc / n; g = slab((w - 2 * t + 0.006, d - 2 * t + 0.006, b), 0.0006, mat=OAK, at=(0, 0, 0.003 + b / 2), grain="x", seed=90 + seed); cols = [box((w, d, b + 0.003), (0, 0, (b + 0.003) / 2))]; END = "tableware_oak_end"; rd = 0.0016
    edge = lambda c: [(rd, -c), (rd * 0.62, -c + rd * 0.076), (rd * 0.293, -c + rd * 0.293), (rd * 0.076, -c + rd * 0.62), (0, -c + rd), (0, c - rd), (rd * 0.076, c - rd * 0.62), (rd * 0.293, c - rd * 0.293), (rd * 0.62, c - rd * 0.076), (rd, c)]
    for s in (-1, 1): g.merge(solid(rrect(t, hc, rd, 4), [(0, -(w / 2 - t) + 0.00002), (0, w / 2 - t - 0.00002)], OAK, "yz").move((0, s * (d - t) / 2, hc / 2)).box_uv("x", seed=93 + s)); cols.append(box((w, t, hc), (0, s * (d - t) / 2, hc / 2)))
    top = fair(spline([(d / 2 - t + 0.0016, hc), (0.128, hc + 0.0002), (0.104, hc + 0.0026), (0.080, hc + 0.0104), (0.056, hc + 0.0146), (0.028, hc + 0.0154), (0, hc + 0.0155)], 14), 0.006); top = [tuple(map(float, q)) for q in thin(top, 4.5, 6e-5, 0.03)]; out = np.array([(-d / 2 + t - 0.0016, 0.0), (d / 2 - t + 0.0016, 0.0)] + top + [(-y, z) for y, z in top[-2::-1]])          # one smooth rise to the grip
    for s in (-1, 1):                                      # ends with a slot for the hand, all its edges round
        m = s * (w - t) / 2; q = 0.0036; lv = [(q * (1 - math.sin(RAD(a))), m - t / 2 + q * (1 - math.cos(RAD(a)))) for a in (0, 22, 45, 67, 90)]; lv += [(i, 2 * m - x) for i, x in lv[::-1]]; g.merge(_ends(out, (0, 0.0335, 0.104, 0.0230, 0.0114), t, m, lv).box_uv("y", 97 + s)); cols += [box((t, d, 0.0215), (m, 0, 0.01075)), box((t, 0.150, 0.0120), (m, 0, 0.0508)), *[box((t, 0.1035, hc - 0.018), (m, q_ * 0.108, (hc + 0.018) / 2)) for q_ in (-1, 1)]]
    for sx in (-1, 1):                                     # the corners: six fingers, by turns of the long and of the short side, so end grain and long grain take turns on both faces
        for sy in (-1, 1):
            for k in range(n):
                long_ = k % 2 == 0; o = [(-t / 2, -t / 2), (t / 2, -t / 2), (t / 2, t / 2), (-t / 2, t / 2)]; c = [(x, y, rd if x * sx > 0 and y * sy > 0 else 0) for x, y in o]; i = next(j for j in range(4) if not c[j][2]); c = c[i:] + c[:i]; o = np.array(fillet(c + [c[0]], 30)[:-1]); e = 0.00018; up = rd if k == n - 1 else e; dn = 0.0010 if k == 0 else e
                rows = [(dn, 0), (0, dn)] + ([(0, fh - e - 0.00002), (e, fh - 0.00002)] if up == e else [(rd * (1 - math.cos(RAD(a))), fh - rd * (1 - math.sin(RAD(a)))) for a in (0, 22, 45, 67, 90)]); f = solid(o, rows, OAK); far = np.array([-sx * t / 2, -sy * t / 2])
                for a in range(2): near = np.abs(np.tile(o[:, a], len(rows)) - far[a]) < 1e-7; f.P[near, a] = far[a]          # no groove where the block meets the boards
                f = f.box_uv("x" if long_ else "y", 101 + k + 7 * sx + 3 * sy); f.paint(END, (lambda p, q: abs(q[0]) > 0.75) if long_ else (lambda p, q: abs(q[1]) > 0.75)); g.merge(f.move((sx * (w - t) / 2, sy * (d - t) / 2, k * fh)))
    return Shape(g, "wood", "tray", mass=1.15, cols=cols)
def _ends(out, hole, t, m, lv):
    """End board of the tray: outer edges with a smaller round than the slot for the hand."""
    a = holed(out, hole, [(min(i, 0.0016) if i < 0.0036 else 0.0016, x) for i, x in lv], OAK, "yz"); n = len(lv); N = len(a.P) // (2 * n); return a if N * 2 * n != len(a.P) else _slot(a, n, N, lv, hole)
def _slot(a, n, N, lv, hole):
    """The rings of the hole get their own, larger round."""
    c = V(hole[0], hole[1])
    for k in range(n):
        ring = slice((n + k) * N, (n + k + 1) * N); i = lv[::-1][k][0]; j = min(i, 0.0016) if i < 0.0036 else 0.0016; q = a.P[ring][:, 1:] - c; l = np.linalg.norm(q, axis=1, keepdims=True); a.P[ring, 1:] = c + q * (l + (i - j)) / l
    return a

# ------------------------------------------------------------------ pitchers: handle +X, lip -X
_J = ((0.42, 1.010), (0.80, 0.925), (1.00, 0.700), (0.965, 0.420), (0.72, 0.175), (0.42, 0.030))
def pitcher(kind="ceramic", glaze="white", seed=0, content=None, level=0):
    if kind == "glass": h, wall, o = 0.2150, 0.0026, [(0.0452, 0.0014), (0.0520, 0.0070), (0.0545, 0.0400), (0.0560, 0.1100), (0.0545, 0.1700), (0.0560, 0.2140)]; f, hf, fl = (0.0370, 0.0438), 0.0016, 0.0110; ear = dict(top=0.1780, low=0.0640, out=0.0400, a=0.0056, b=0.0072, blend=(0.0070, 0.0100), root=1.45, fade=0.014)
    else: h, wall, o = 0.2150, 0.0050, [(0.0436, 0.0030), (0.0540, 0.0120), (0.0610, 0.0400), (0.0605, 0.0750), (0.0520, 0.1200), (0.0430, 0.1580), (0.0415, 0.1820), (0.0465, 0.2136)]; f, hf, fl = (0.0385, 0.0432), 0.0032, 0.0092; ear = dict(top=0.1860, low=0.0790, out=0.0425, a=(0.0052, 0.0044), b=(0.0092, 0.0078), blend=(0.0060, 0.0075), root=1.22, fade=0.013, thumb=0.0010)
    glassy = kind == "glass"; p = fair(spline(o, 14), 0.0022); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); i = (p + np.stack([-T[:, 1], T[:, 0]], 1) * wall)[::-1]; i = i[i[:, 1] > fl + 0.012]; r0 = float(i[-1][0]); i = round_in([tuple(q) for q in i[::20]] + [(r0 - 0.0016, fl + 0.0060), (r0 - 0.0070, fl + 0.0014), (r0 * 0.55, fl + 0.0002), (0, fl)], 0.0022); p = thin(p, 12, FINE); s = base(f, hf, p[0]) + [tuple(q) for q in p[1:]] + lip(p[-1], i[0], 7) + i; base_ = i[-1][1]
    s0 = s; more = []                                      # the lip is bent out of these rows: every 7 mm where it curves
    for a, b in zip(s, s[1:] + s[-1:]): more += [a] + sorted([(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]), z) for z in (h - 0.050 + 0.0070 * k for k in range(8)) if min(a[1], b[1]) + 0.0015 < z < max(a[1], b[1]) - 0.0015], key=lambda q: q[1], reverse=bool(b[1] < a[1]))
    s = [tuple(map(float, q)) for q in more]; mat, shift = (lambda *_: GLASS), None
    if not glassy: s, mat, shift = glazed(s, glaze, seed)
    ear["path"] = [(ear["out"] * c, ear["low"] + (ear["top"] - ear["low"]) * k) for c, k in _J]; g, R, wl, corner = handled(s, 50, mat, ear, GLASS if glassy else GLAZE[glaze], shift=shift, half=sparse(s, f, 0.040)); vol = g.volume()
    if not glassy: g.merge(corner_decal(g, corner, region("pool_white" if glaze == "white" else "pool"), POOL)); stamp(g, 0.021, line(s, 0, False), glaze, turn=66 + 71 * seed)
    def pull(P): k = np.clip((P[:, 2] - (h - 0.050)) / 0.050, 0, 1) ** 2; t = np.arctan2(P[:, 1], -P[:, 0]); s = np.exp(-(t / 0.34) ** 2) * k; side = np.exp(-((np.abs(t) - 0.62) / 0.24) ** 2) * k; r = np.hypot(P[:, 0], P[:, 1]); q = 1 + (0.0190 * s - 0.0040 * side) / np.maximum(r, 1e-6) * (r > 0.02); P[:, 0] *= q; P[:, 1] *= q; P[:, 2] += 0.0050 * s; return P          # the lip is pulled out with one finger between two
    g.bend(pull); c = inner([(float(r), float(z)) for r, z in s0], base_); m = vol * RHO["glass" if glassy else "ceramic"]; E = R.reshape(-1, 3); z1, z0 = ear["top"], ear["low"]
    cols = [("hull", np.array([(r * math.cos(q), r * math.sin(q), z) for q in np.arange(16) * math.pi / 8 for r, z in ((f[1], 0), (0.0598 if not glassy else 0.052, base_ + 0.004))]))]; k = 10; zc = [(0.0120, 0.0540) if not glassy else (0.0070, 0.0520)] + ([(0.040, 0.0610), (0.080, 0.0600), (0.150, 0.0445), (h, 0.0460)] if not glassy else [(0.110, 0.0560), (h, 0.0555)])
    cols += wall_cols(zc[:-1], wall, k) + wall_cols(zc[-2:], wall, 12, pull)          # the lip belongs to the uppermost ring
    cols += [("hull", E[(E[:, 2] > q0) & (E[:, 2] <= q1)]) for q0, q1 in ((0, (z0 + z1) / 2 - 0.02), ((z0 + z1) / 2 - 0.028, (z0 + z1) / 2 + 0.028), ((z0 + z1) / 2 + 0.02, 1))]
    return Shape(g, "glass" if glassy else "ceramic", "pitcher", mass=m, cols=cols, breakable=True, container={**c, "content": content, "level": level}, behavior="pour", fx=[("spout", {"part": "spout"}, tuple(float(c) for c in g.P[np.argmin(g.P[:, 0])]))])

# ------------------------------------------------------------------ peg board of the plate drawer (the insert for the cutlery is small/inside_utensils, topic drawers)
PEG_W, PEG_D, PEG_T, PEG_P = 0.688, 0.462, 0.0125, 0.048          # board, distance of its holes
PEG_STACKS = ((-0.144, 0.0, 2.5, 2), (0.144, 0.0, 1.5, 2))          # middle of a stack, its pegs this many holes away: every peg stands in a hole
def plate_pegs(seed=0, stacks=PEG_STACKS, tall=0.105, spare=((0.264, 0.192), (0.312, 0.144))):
    """Peg board of a plate drawer: 14 x 9 holes, thick turned pegs stand in holes around every stack, two that nobody needs stand at the back."""
    q = np.random.default_rng(5 + seed); T, rh, rp, m = PEG_T, 0.0121, 0.0116, 12; nx, ny = 14, 9; W, D = PEG_W, PEG_D; r = 0.0015; P, F, U, M = [], [], [], []; at = lambda i, j: ((i - (nx - 1) / 2) * PEG_P, (j - (ny - 1) / 2) * PEG_P); xs = [at(i, 0)[0] - PEG_P / 2 for i in range(nx + 1)]; ys = [at(0, j)[1] - PEG_P / 2 for j in range(ny + 1)]; vid = {}
    def v(p):
        k = tuple(np.rint(np.array(p) * 1e7).astype(int))
        if k not in vid: vid[k] = len(P); P.append(p)
        return vid[k]
    A = [2 * math.pi * k / m + math.pi / m for k in range(m)]; 
    for i in range(nx):
        for j in range(ny):
            cx, cy = at(i, j); c = [(xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]), (xs[i], ys[j]), (xs[i + 1], ys[j])]; ring = lambda rr, z: [v((cx + rr * math.cos(a), cy + rr * math.sin(a), z)) for a in A]; a, e = ring(rh, T), ring(rh, 0.0022); co = [v((*p, T)) for p in c]
            for k in range(m):
                l = (k + 1) % m; own = int(((A[k] + math.pi / m) % (2 * math.pi)) // (math.pi / 2)); F.append((a[l], a[k], co[own])); nxt = int(((A[l] + math.pi / m) % (2 * math.pi)) // (math.pi / 2))
                if nxt != own: F.append((a[l], co[own], co[nxt]))
                F.append((a[k], a[l], e[l], e[k]))
            F.append(tuple(e))
    side = [(x, ys[0]) for x in xs] + [(xs[-1], y) for y in ys[1:]] + [(x, ys[-1]) for x in xs[-2::-1]] + [(xs[0], y) for y in ys[-2:0:-1]]; ox, oy = xs[-1], ys[-1]          # margin, rounded edge, underside
    def ring2(d, z): return [v((x * ((W / 2 - d) / ox if abs(abs(x) - ox) < 1e-9 else 1), y * ((D / 2 - d) / oy if abs(abs(y) - oy) < 1e-9 else 1), z)) for x, y in side]
    L = [[v((x, y, T)) for x, y in side]] + [ring2(r * (1 - math.sin(RAD(a))), T - r * (1 - math.cos(RAD(a)))) for a in (0, 30, 60, 90)] + [ring2(0, r), ring2(r * 0.3, r * 0.3), ring2(r, 0)]
    for a, b in zip(L, L[1:]):
        for k in range(len(side)): l = (k + 1) % len(side); F.append((a[l], a[k], b[k], b[l]))
    F.append(tuple(L[-1][::-1])); g = Geo().add(P, F, [[(0, 0)] * len(f) for f in F], INSERT); g = g if g.volume() > 0 else g.flip(); g.box_uv("x", 7); cols = [box((W, D, T), (0, 0, T / 2))]
    pegs = [(x + sx * ax * PEG_P, y + sy * ay * PEG_P) for x, y, ax, ay in stacks for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; snap = lambda v, n: (min(max(round(v / PEG_P + (n - 1) / 2), 0), n - 1) - (n - 1) / 2) * PEG_P; pegs = [(snap(x, nx), snap(y, ny)) for x, y in pegs]; g_end = "tableware_bamboo_end"
    for k, (px, py) in enumerate(pegs + list(spare)):          # turned pegs, 23 mm; two stand a little crooked in their holes, each has its own grain
        h = T + tall; s = [(0, 0.0024), (rp - 0.0008, 0.0024), (rp, 0.0032), (rp, h - 0.0024)] + arc((rp - 0.0024, h - 0.0024), 0.0024, 0, 90, 5)[1:] + [(0, h + 0.0002)]; p = lathe(s, 16, lambda r_, z, i: g_end if z > h - 0.0005 else INSERT, planar=0.4); o = q.uniform(0, 1.5, 2); p.UV = [[(a + o[0], b + o[1]) for a, b in uv] for uv in p.UV]; lean = {1: 0.9, 6: -0.7}.get(k, 0.0)
        if lean: p.turn(rot("x", lean), (0, 0, T))
        g.merge(p.move((px, py, 0))); R_ = rot("x", lean); cols.append(("hull", np.array([R_ @ np.array([rp * math.cos(a), rp * math.sin(a), z - T]) + (px, py, T) for a in np.arange(12) * math.pi / 6 for z in (T, h)])))
    return Shape(g, "wood", "peg board", mass=2.6, cols=cols, friction=0.7)

ALL = {"plate": plate, "bowl": bowl, "mug": mug, "saucer": saucer, "glass": glass, "cutlery": cutlery, "knife": knife, "knife_block": knife_block, "cutting_board": cutting_board, "tray": tray, "pitcher": pitcher, "plate_pegs": plate_pegs}
