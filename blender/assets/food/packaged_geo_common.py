"""Shapes for the packages (topic packaged, cook/lanes/B/packaged.md). numpy only, no bpy: cook/tools_b/packaged_check.py measures them with the shell Python, packaged_common.py makes them into objects.
Metres, z up, the front looks to -Y, the bottom stands on z = 0. Angles phi count from the front to the right (+X): x = r sin phi, y = -r cos phi.
Every point is welded by its place, so neighbouring bands are shaded as one surface; UV belong to the corners of the faces."""
import math, json, os, sys
import numpy as np
PI = math.pi
ROOT = os.environ.get("HOUSE_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")).replace("\\", "/")
GEN = ROOT + "/assets-src/generated/b_packaged"
if ROOT + "/blender/lib" not in sys.path: sys.path.append(ROOT + "/blender/lib")
import lighter          # which points may be left out (part diet, cook/lanes/D/diet.md)
def cols(r, n):
    """Columns of a round body of radius r, at most n: the middle of an edge lies 0.25 to 0.29 mm inside the circle (half a pixel at 40 cm). In steps, so that a label or a filling with nearly the same radius gets the same columns."""
    return min(n, next((k for q, k in ((0.0086, 12), (0.0127, 16), (0.0207, 20), (0.0306, 24), (0.0456, 28), (0.0600, 32), (0.0760, 36)) if r <= q), 40))

# ------------------------------------------------------------------ prints and plain colours
PAL = ["white", "cream", "red", "darkred", "blue", "navy", "green", "darkgreen", "yellow", "mustard", "orange", "black", "grey", "board", "boardin", "kraft", "teal", "copper", "gold", "purple", "hdpe", "hdpeblue", "ketchup", "ranch", "mayo", "peanut", "sauce", "salsa", "jamred", "jamdark", "pickle", "pickle2", "brine", "honey", "flour", "sugar", "coffee", "mint", "sky", "cork", "wood", "steel", "mustardseed", "olive", "bag", "lemon", "pulp", "capsule", "wine", "maple", "sage", "straw", "grainbrown", "lidblue", "foil", "dark", "raisin", "chip", "oat", "tea", "wax", "string", "rust", "milk",
       "sauce2", "herb", "onion", "chili", "tomatobit", "salsabase", "seedbit", "peachy", "cerealbase", "crackerbase", "hdpemilk", "hdpeair", "caps", "teabag", "foildark", "honeycap", "glue", "brass"]
_REG = None
def region(name):
    """(material, (x, y, w, h)) of a print, y counts up like UV."""
    global _REG
    if _REG is None:
        _REG = {}
        for g in ("label", "can", "film", "board"):
            with open(f"{GEN}/art_{g}.json", encoding="utf-8") as f: _REG.update(json.load(f))
    p, x, y, w, h = _REG[name]["at"]; return "packaged_" + p + ("_" + KIND[name] if name in KIND else ""), (x, y, w, h)
def mm(name): region(name); return _REG[name]["mm"]
def pal(c, m="packaged_plain"): i = PAL.index(c); return {"m": m, "c": ((i % 8 + 0.5) / 8, 1 - (i // 8 + 0.5) / 16)}          # 8 x 16 fields, cook/tools_b/packaged_plain.mjs
# one page, several surfaces: <page>_<this> in materials/b_packaged.json has the same picture with its own gloss
KIND = {**{k: "uncoated" for k in ("beer_front", "beer_back", "beer_neck", "wine_red", "wine_red_b", "wine_white", "wine_white_b", "olio", "olio_back", "maple", "carrier", "carrier_end", "jam_rasp", "jam_straw", "honey", "flap_in", "liner_top", "teabags")},
        **{k: "foil" for k in ("yog_straw_lid", "yog_rasp_lid", "yog_lemon_lid")}, **{k: "lacquer" for k in ("lid_morella", "lid_marlow", "lid_dorset", "beercap")}, **{k: "plastic" for k in ("yog_straw", "yog_rasp", "yog_lemon", "yogtub", "yogtub_lid", "jug_wrap", "ketchup", "ketchup_back", "mustard", "ranch", "jug", "jug_back", "orange", "orange_back", "soda2l")},
        **{k: "sack" for k in ("flour", "sugar")}, **{k: "matte" for k in ("granola", "coffee", "popcorn", "popcorn_back", "lentils", "lentils_back")}}
def pr(name, kind="wrap", **q): m, r = region(name); return {"m": m, "r": r, "map": kind, **q}
def sub(spec, x, y, w, h):
    """A part of a print, x y w h in 0..1 of the print (y up)."""
    r = spec["r"]; return {**spec, "r": (r[0] + r[2] * x, r[1] + r[3] * y, r[2] * w, r[3] * h)}
def tile(m, su=0.1, sv=None): return {"m": m, "tile": (su, sv or su)}

class Geo:
    def __init__(s): s.P, s.F, s.UV, s.M, s.mats, s._at = [], [], [], [], [], {}
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def v(s, p):
        k = (round(float(p[0]), 6), round(float(p[1]), 6), round(float(p[2]), 6)); i = s._at.get(k)
        if i is None: i = s._at[k] = len(s.P); s.P.append(k)
        return i
    def face(s, pts, uv, m):
        ids, q = [], []
        for p, t in zip(pts, uv):
            i = s.v(p)
            if ids and (i == ids[-1] or i == ids[0]): continue
            ids.append(i); q.append((float(t[0]), float(t[1])))
        if len(ids) >= 3 and len(set(ids)) == len(ids): s.F.append(tuple(ids)); s.UV.append(q); s.M.append(s.mi(m))
    def grid(s, P, spec, U=None, flip=False):
        """P: rows x cols x 3, right hand: cols x rows points outwards. U: rows x cols x 2 in 0..1 of the print, or metres for tiles."""
        P = np.asarray(P, float); a, b = P.shape[:2]
        for i in range(a - 1):
            for j in range(b - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; q = q[::-1] if flip else q; s.face([P[k] for k in q], [s.tx(spec, U[k] if U is not None else (0, 0)) for k in q], spec["m"])
    def tx(s, spec, t):
        if "c" in spec: return spec["c"]
        if "tile" in spec: return (t[0] / spec["tile"][0], t[1] / spec["tile"][1])
        r = spec["r"]; return (r[0] + r[2] * min(1, max(0, t[0])), r[1] + r[3] * min(1, max(0, t[1])))
    def move(s, fn):
        """Moves all points: fn(array) -> array. Welding stays."""
        s.P = [tuple(map(float, p)) for p in fn(np.array(s.P, float))]; s._at = {}
    def join(s, o):
        n = len(s.P); s.P += o.P; s.F += [tuple(i + n for i in f) for f in o.F]; s.UV += o.UV; s.M += [s.mi(o.mats[m]) for m in o.M]; return s
    def tris(s): return sum(len(f) - 2 for f in s.F)

# ------------------------------------------------------------------ outlines
def rnd(pts, seg=3):
    """Outline [(r, z, radius of the corner)] with rounded corners."""
    out = []
    for i, p in enumerate(pts):
        rad = p[2] if len(p) > 2 else 0
        if not rad or i in (0, len(pts) - 1): out.append((p[0], p[1])); continue
        a, b, c = np.array(pts[i - 1][:2], float), np.array(p[:2], float), np.array(pts[i + 1][:2], float); u, w = a - b, c - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); u, w = u / lu, w / lw
        ang = math.acos(max(-1, min(1, float(u @ w))));
        if ang > 3.10: out.append((p[0], p[1])); continue
        t = min(rad / math.tan(ang / 2), lu * 0.499, lw * 0.499); r = t * math.tan(ang / 2); m = (u + w) / np.linalg.norm(u + w); ce = b + m * (r / math.sin(ang / 2)); s, e = b + u * t - ce, b + w * t - ce; th = math.pi - ang
        for k in range(seg + 1): f = k / seg; q = (s * math.sin((1 - f) * th) + e * math.sin(f * th)) / math.sin(th); out.append(tuple(ce + q))
    return out
def round_(phi, r, z): return r * np.sin(phi), -r * np.cos(phi)
def squircle(e=5.0, sx=1.0, sy=1.0, neck=None):
    """Section of a square bottle with soft corners. neck: (z0, z1) where it turns round."""
    def f(phi, r, z):
        k = 0.0 if neck is None else min(1.0, max(0.0, (z - neck[0]) / (neck[1] - neck[0]))); k = k * k * (3 - 2 * k); q = 1 / (1 / e + (0.5 - 1 / e) * k); a, b = sx + (1 - sx) * k, sy + (1 - sy) * k; s, c = np.sin(phi), np.cos(phi); w = (np.abs(s) ** q + np.abs(c) ** q) ** (-1 / q); return r * w * s * a, -r * w * c * b
    return f
def ribs(n, depth): return lambda phi, r, z: ((r - depth * (0.5 - 0.5 * np.cos(phi * n))) * np.sin(phi), -(r - depth * (0.5 - 0.5 * np.cos(phi * n))) * np.cos(phi))
def even(sec, n, r=1.0, z=0.0):
    """n + 1 angles from the back round the front to the back, evenly along the outline, with a point in the middle of the front."""
    t = np.linspace(-PI, PI, 1441); x, y = sec(t, r, z); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); return np.interp(np.linspace(0, L[-1], n + 1), L, t)

def lathe(g, prof, specs, n=40, sec=round_, phi=None, at=(0, 0, 0), wob=None, front=0.5, full=False, err=0.0001):
    """A plain round body takes no more columns than cols() says, and points of the outline that carry less than err are left out (full: neither). err: metres. Turned body. prof: [(r, z)] from the middle of the bottom outwards and up (then inwards), specs: one spec for all or [(index of the first segment, spec), ...]. wob(phi, z) moves the radius. front: which place of a print that goes round (0..1) looks to the front."""
    specs = [(0, specs)] if isinstance(specs, dict) else specs; X = []
    if sec is round_ and wob is None and not full:
        n = n if phi is not None else cols(max(p[0] for p in prof), n); keep = lighter.pick(np.array(prof, float), err, must=[a for a, _ in specs if 0 < a < len(prof) - 1], turn=36); specs = [(keep.index(min(a, len(prof) - 1)), sp) for a, sp in specs]; prof = [prof[i] for i in keep]
    ph = np.linspace(-PI, PI, n + 1) + (0.5 - front) * 2 * PI if phi is None else np.asarray(phi)
    for r, z in prof:
        x, y = sec(ph, np.maximum(r + (wob(ph, z) if wob is not None and r > 1e-6 else 0), 0) if r > 1e-6 else 0.0, z); X.append(np.stack([np.broadcast_to(x, ph.shape), np.broadcast_to(y, ph.shape), np.full(ph.shape, z)], 1))
    X = np.array(X)
    if abs(ph[-1] - ph[0] - 2 * PI) < 1e-6: X[:, -1] = X[:, 0]          # once round: closed exactly. An arc keeps its two ends
    X = X + np.asarray(at, float)
    for i, (a, sp) in enumerate(specs):
        b = specs[i + 1][0] if i + 1 < len(specs) else len(prof) - 1
        if b <= a or sp is None: continue
        seg = X[a:b + 1]; pr_ = prof[a:b + 1]; U = np.zeros(seg.shape[:2] + (2,)); uu = (ph - ph[0]) / (ph[-1] - ph[0])
        if sp.get("map") == "disc": U[..., 0] = 0.5 + (seg[..., 0] - at[0]) / (2 * sp["R"]); U[..., 1] = 0.5 + (seg[..., 1] - at[1]) / (2 * sp["R"])
        else:
            L = np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(pr_, pr_[1:])])]); ring = np.concatenate([[0], np.cumsum(np.hypot(np.diff(seg[len(seg) // 2, :, 0]), np.diff(seg[len(seg) // 2, :, 1])))])
            if "tile" in sp: U[..., 0] = ring[None]; U[..., 1] = L[:, None]
            else: U[..., 0] = uu[None] if sp.get("even", True) else (ring / ring[-1])[None]; U[..., 1] = (L / L[-1])[:, None] if "z" not in sp else np.array([(z - sp["z"][0]) / (sp["z"][1] - sp["z"][0]) for r, z in pr_])[:, None]
        g.grid(seg, sp, U)
    return g

def patch(g, prof, sec, z0, z1, width, spec, nx=None, nz=1, lift=0.00015, mid=0.0, n=1440, round_c=0.0015, edge="white", sag=None):
    """A label glued on a turned body: follows its surface, `width` metres along the outline, middle at the angle mid, corners rounded with round_c, its cut edge visible (edge: a plain colour, or None).
    Columns lie so close that the label never cuts into the round body behind it."""
    rr = np.array([p[0] for p in prof]); zz = np.array([p[1] for p in prof]); t = np.linspace(mid - PI, mid + PI, n + 1); h = z1 - z0; sag = sag or max(0.00003, min(0.0001, lift - 0.00005)); rm = float(np.interp((z0 + z1) / 2, zz, rr)); nx = nx or max(8, int(math.ceil(width / math.sqrt(8 * rm * sag))))
    m_ = 5 if round_c > 0.004 else 3; q = [round_c * (1 - math.cos(k / m_ * PI / 2)) for k in range(m_ + 1)] if round_c > 0 else [0.0]; Z = sorted([z0 + v for v in q] + [z1 - v for v in q] + [z0 + h * k / nz for k in range(1, nz)] + [float(v) for v in zz if z0 + round_c + 0.0010 < v < z1 - round_c - 0.0010]); Z = [v for i, v in enumerate(Z) if not i or v - Z[i - 1] > 1e-6]; rows = []
    for z in Z:
        x, y = sec(t, float(np.interp(z, zz, rr)) + lift, z); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); L -= np.interp(mid, t, L); e = min(z - z0, z1 - z); cut = 0.0 if round_c <= 0 or e >= round_c else round_c - math.sqrt(max(0, round_c ** 2 - (round_c - e) ** 2)); a = np.interp(np.linspace(-width / 2 + cut, width / 2 - cut, nx + 1), L, t); x, y = sec(a, float(np.interp(z, zz, rr)) + lift, z)
        x0, y0 = sec(a, float(np.interp(z, zz, rr)) - 0.00004, z); rows.append((np.stack([x, y, np.full(nx + 1, z)], 1), np.stack([np.linspace(cut / width, 1 - cut / width, nx + 1), np.full(nx + 1, (z - z0) / h)], 1), np.stack([x0, y0, np.full(nx + 1, z)], 1)))
    A = np.array([r[0] for r in rows]); g.grid(A, spec, np.array([r[1] for r in rows]))
    if edge: B = np.array([r[2] for r in rows]); e = pal(edge); g.grid(np.array([B[0], A[0]]), e); g.grid(np.array([A[-1], B[-1]]), e); g.grid(np.array([A[:, 0], B[:, 0]]).transpose(1, 0, 2)[:, ::-1], e); g.grid(np.array([A[:, -1], B[:, -1]]).transpose(1, 0, 2), e)
    return g
def ring_plate(g, out, hole, z0, z1, spec, b=0.00035):
    """Flat piece with a hole and rounded rims (a pull tab, a ring): out and hole have equally many points, counter clockwise."""
    def ins(P, d): P = np.array(P, float); c = P.mean(0); v = P - c; return c + v * (1 - d / np.linalg.norm(v, axis=1)[:, None])
    k = min(b, (z1 - z0) * 0.4); R = [(out, z0), (out, z1 - k), (ins(out, b), z1), (ins(hole, -b), z1), (hole, z1 - k), (hole, z0), (out, z0)]; loft(g, [[(p[0], p[1], z) for p in np.asarray(q, float)] for q, z in R], spec); return g

def loft(g, rings, spec, U=None, cap0=None, cap1=None, close=True):
    """Rings of equally many points (counter clockwise from above, bottom to top)."""
    R = np.array(rings, float)
    if close: R = np.concatenate([R, R[:, :1]], 1)
    if U is None: d = np.linalg.norm(np.diff(R, axis=1), axis=2); L = np.concatenate([np.zeros((len(R), 1)), np.cumsum(d, 1)], 1); H = np.concatenate([[0], np.cumsum([np.abs(np.linalg.norm(R[i + 1] - R[i], axis=1)).mean() for i in range(len(R) - 1)])]); U = np.stack([L if "tile" in spec else L / L[:, -1:], np.broadcast_to((H if "tile" in spec else H / H[-1])[:, None], L.shape)], 2)
    g.grid(R, spec, U)
    for ring, sp, up in ((rings[0], cap0, False), (rings[-1], cap1, True)):
        if sp is not None: cap(g, ring, sp, up)
    return g
def cap(g, ring, spec, up=True, U=None):
    """Closes a ring with a fan round its middle. U(p) -> place in the print."""
    q = np.array(ring, float); c = q.mean(0); f = U or (lambda p: (p[0], p[1])); n = len(q)
    for i in range(n): a, b = q[i], q[(i + 1) % n]; t = [c, a, b] if up else [c, b, a]; g.face(t, [g.tx(spec, f(p)) for p in t], spec["m"])
def rrect(w, d, r, z, seg=3, x=0.0, y=0.0):
    """Rounded rectangle, counter clockwise from above, starts at the left end of the front edge."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, -d / 2 + r, -90), (w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180)):
        for k in range(seg + 1): a = math.radians(a0 + 90 * k / seg); out.append((x + cx + r * math.cos(a), y + cy + r * math.sin(a), z))
    return out
def plate(g, outer, inner, z0, z1, spec, U=None):
    """Flat piece with a hole (or without: inner None). outer, inner: equally many (x, y), counter clockwise. U(p) -> place in the print or metres."""
    f = U or (lambda p: (p[0], p[1])); n = len(outer); P = lambda q, z: (q[0], q[1], z)
    def fc(pts): g.face(pts, [g.tx(spec, f(p)) for p in pts], spec["m"])
    if inner is None:
        cap(g, [P(q, z1) for q in outer], spec, True, U); cap(g, [P(q, z0) for q in outer], spec, False, U)
    for i in range(n):
        j = (i + 1) % n; a, b = outer[i], outer[j]; fc([P(a, z0), P(b, z0), P(b, z1), P(a, z1)])
        if inner is not None: c, d = inner[i], inner[j]; fc([P(a, z1), P(b, z1), P(d, z1), P(c, z1)]); fc([P(b, z0), P(a, z0), P(c, z0), P(d, z0)]); fc([P(d, z0), P(c, z0), P(c, z1), P(d, z1)])
def tube(g, path, r, spec, n=10, sy=1.0, up=(0, 0, 1), ends=True, at=(0, 0, 0)):
    """Round or oval rod along points. r: number or one per point."""
    P = np.array(path, float) + np.asarray(at, float); m = len(P); rr = np.broadcast_to(np.asarray(r, float), (m,)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; R = []; ref = np.asarray(up, float)
    for i in range(m):
        s = np.cross(T[i], ref); s /= np.linalg.norm(s) + 1e-12; w = np.cross(s, T[i]); ref = w; a = np.linspace(0, 2 * PI, n, endpoint=False); R.append(P[i] + rr[i] * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * w * sy))
    vol = np.dot(np.cross(R[0][1] - R[0][0], R[0][2] - R[0][0]), T[0]); R = R if vol > 0 else [q[::-1] for q in R]; loft(g, R, spec, cap0=spec if ends else None, cap1=spec if ends else None); return g
def turn(p, rx=0.0, ry=0.0, rz=0.0, at=(0, 0, 0)):
    """Degrees about X, then Y, then Z, then shift."""
    p = np.asarray(p, float); a, b, c = map(math.radians, (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return p @ (Z @ Y @ X).T + np.asarray(at, float)

# ------------------------------------------------------------------ smooth noise
def noise(seed, n=9, lo=1.0, hi=3.0, dim=3):
    """Sum of a few waves in random directions, about -1..1. f(points in units of the wave length)."""
    r = np.random.default_rng(seed); K = r.standard_normal((n, dim)); K = K / np.linalg.norm(K, axis=1)[:, None] * r.uniform(lo, hi, n)[:, None] * 2 * PI; ph = r.uniform(0, 2 * PI, n); a = r.uniform(0.5, 1.0, n); a /= np.sqrt((a ** 2).sum() / 2) * 1.6
    return lambda p: (np.sin(np.asarray(p, float) @ K.T + ph) * a).sum(-1)
def ridge(f): return lambda p: 1 - 2 * np.abs(f(p))          # sharp folds between flat faces
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

class Shape:
    """One package: body, loose or moving parts, empties, record for the engine."""
    def __init__(s, size, mass, mat, name, collider="cylinder", **hs): s.geo = Geo(); s.parts = []; s.cols = []; s.fx = []; s.size = size; s.hs = {"prop": True, "mass": round(mass, 3), "mat": mat, "collider": collider, "name": name, **hs}
    def part(s, name, at=(0, 0, 0), hs=None): g = Geo(); s.parts.append((name, g, at, hs or {})); return g
