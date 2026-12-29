"""What cooking left behind: flat traces without physics, nothing to take (the same way as food/scraps kind crumbs). They lie 0.1 mm above the surface: place them at its height. kind:
handprint  flour print of a right hand, fingers to +Y, thumb to -X (Jess, 178 mm): she leaned on the island. Origin: middle of the palm
grains     loose grains, what = salt | sugar | flour | brown | spice (spice = number of a spice jar, cookware_atlas_common.SPICES); n of them, most near the middle, long = how much longer the patch is along X, spread in metres
batter     pancake batter that ran over a front edge and dried: a puddle on the rim (along X), a tongue 27 mm down the front with a bead at its end. Origin: on the edge itself, surface behind it to +Y, front face to -Y
splat      three dried drops of batter, each with a darker rim
ring       dried ring that a wet bottle of radius r left, not closed"""
import hl
import cookware_common as cw
META = {"id": "kitchen_traces", "size": [0.17, 0.20, 0.002], "room": "f1_kitchen"}
np, math = cw.np, cw.math
UP = 0.0001                                                         # air below everything here
OCTA = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
TRI = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
CELL = {"salt": "c_salt", "sugar": "sugar", "flour": "flour", "brown": "brown"}

def grains(k, xy, size, cell, flat=0.75, seed=0):
    """One mesh of small uneven grains (8 triangles each) at the points xy; size = radius of every one."""
    g = np.random.default_rng(1000 + seed); V, F, UV = [], [], []; u0, v0, u1, v1 = cw.sh.RECT[cell]
    for i, ((x, y), s) in enumerate(zip(xy, size)):
        a = g.normal(size=3); a /= np.linalg.norm(a) + 1e-9; t = g.uniform(0, 2 * math.pi); K = np.array([(0, -a[2], a[1]), (a[2], 0, -a[0]), (-a[1], a[0], 0)]); M = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
        q = OCTA * g.uniform(0.62, 1.2, (6, 1)) * s @ M.T; q[:, 2] *= flat; q[:, 2] += UP - q[:, 2].min(); q[:, 0] += x; q[:, 1] += y; V.append(q); F.append(TRI + 6 * i); c = g.uniform(0.15, 0.85, 2); UV.append(np.tile([u0 + (u1 - u0) * c[0], v0 + (v1 - v0) * c[1]], (24, 1)) + OCTA[TRI].reshape(-1, 3)[:, :2] * 0.0012)
    return cw.np_mesh("grains", np.concatenate(V), np.concatenate(F).tolist(), np.concatenate(UV), k.sheet, None, angle=30)

# contact zones of a hand that leans on a table: (x, y, half width, half length, turn, share of the grains)
PALM = ((-0.0270, -0.0260, 0.0175, 0.0290, 22, 0.22), (0.0245, -0.0290, 0.0145, 0.0320, -6, 0.18), (-0.0285, 0.0230, 0.0105, 0.0090, 0, 0.06), (-0.0095, 0.0265, 0.0105, 0.0090, 0, 0.06), (0.0100, 0.0240, 0.0100, 0.0088, 0, 0.055), (0.0275, 0.0175, 0.0095, 0.0085, 0, 0.05))
FINGER = ((-0.0300, 0.0460, -0.0365, 0.0960, 0.0074, 0.08), (-0.0100, 0.0500, -0.0115, 0.1090, 0.0076, 0.09), (0.0110, 0.0470, 0.0140, 0.1010, 0.0072, 0.08), (0.0290, 0.0370, 0.0385, 0.0790, 0.0064, 0.055), (-0.0510, -0.0150, -0.0790, 0.0170, 0.0088, 0.07))          # from, to, half width

def handprint(k, n=560):
    g = np.random.default_rng(77 + k.seed); P = []; S = []
    def put(p, m, big=1.0): P.append(p); S.append(big * (0.00022 + 0.00075 * g.random(m) ** 2.6))
    edge = lambda m: np.where(g.random(m) < 0.45, g.uniform(0.86, 1.06, m), np.sqrt(g.random(m)))          # powder is pushed out: more of it lies along the outline
    for x, y, a, b, t, w in PALM: m = int(n * w); r, f = edge(m), g.uniform(0, 2 * math.pi, m); q = np.stack([a * r * np.cos(f), b * r * np.sin(f)], 1); c, s = math.cos(cw.RAD(t)), math.sin(cw.RAD(t)); put(q @ np.array([(c, s), (-s, c)]) + (x, y), m)
    for x0, y0, x1, y1, w0, w in FINGER:
        m = int(n * w); A, B = np.array([x0, y0]), np.array([x1, y1]); d = B - A; L = np.linalg.norm(d); d /= L; nrm = np.array([-d[1], d[0]]); s = g.random(m); s = np.where(np.abs(s - 0.52) < 0.055, s + 0.13, s); u = edge(m) * np.where(g.random(m) < 0.5, 1, -1); put(A + d * (s * L)[:, None] + nrm * (u * w0 * (1 - 0.25 * (s > 0.92)))[:, None], m)          # a gap at the joint
    m = int(n * 0.10); f, r = g.uniform(0, 2 * math.pi, m), 0.045 + 0.050 * g.random(m); put(np.stack([r * np.cos(f), r * np.sin(f) + 0.01], 1), m, 0.8)
    q, s = np.concatenate(P), np.concatenate(S); slip = (q[:, 1] < -0.02) & (g.random(len(q)) < 0.25); q[slip, 1] -= 0.016 * g.random(slip.sum())          # the heel of the hand slipped when she stood up
    return grains(k, q, s, "flour", 0.45, k.seed)

def batter(k):
    """Skin over the metal, closed by it: thin at its edges. Runs from the rim (z = 0) over a rounded edge of 2.2 mm down the front."""
    r = 0.0022; flat = 0.0032; quarter = r * math.pi / 2
    s = np.array([0.0, 0.0010, 0.0024, 0.0040, 0.0054, 0.0068, 0.0090, 0.0115, 0.0150, 0.0190, 0.0230, 0.0262, 0.0290, 0.0312, 0.0326, 0.0334]); w = np.interp(s, [0, 0.0010, 0.0030, 0.0060, 0.0090, 0.0130, 0.0170, 0.0230, 0.0290, 0.0320, 0.0334], [0.0052, 0.0100, 0.0128, 0.0112, 0.0066, 0.0042, 0.0034, 0.0033, 0.0043, 0.0030, 0.0004]); h = np.interp(s, [0, 0.0010, 0.0030, 0.0070, 0.0150, 0.0230, 0.0290, 0.0322, 0.0334], [0.0001, 0.0007, 0.0011, 0.0010, 0.0008, 0.0011, 0.0020, 0.0011, 0.0001])
    a = np.clip((s - flat) / quarter, 0, 1) * math.pi / 2; back = np.maximum(flat - s, 0); down = np.maximum(s - flat - quarter, 0); y0, z0 = back + r - r * np.sin(a), -(r - r * np.cos(a)) - down; ny, nz = -np.sin(a), np.cos(a)
    t = np.sin(np.linspace(math.pi / 2, -math.pi / 2, 13)); mid = 0.0016 * np.sin(s * 160) * (s > 0.008); wob = 1 + 0.10 * np.sin(s[:, None] * 420 + 2.0 * np.sign(t)[None, :]); X = mid[:, None] + w[:, None] * t[None, :] * wob; H = UP + h[:, None] * np.clip(1 - t ** 2, 0, 1)[None, :] ** 0.45
    P = np.stack([X, y0[:, None] + ny[:, None] * H, z0[:, None] + nz[:, None] * H], 2); o = cw.sheet("batter", P, None, 0.0, angle=80); m = P.shape[1] - 1; k.c(o, "cream"); return k.c(o, "core", lambda n, c: (np.arange(len(c)) % m == 0) | (np.arange(len(c)) % m == m - 1) | (np.arange(len(c)) >= len(c) - m))

def drop(k, x, y, r, h, seed):
    o = hl.lathe("drop", [(r, UP), (r * 0.985, UP + h * 0.75), (r * 0.90, UP + h), (r * 0.80, UP + h * 0.72), (r * 0.45, UP + h * 0.62), (0, UP + h * 0.60)], n=26); cw.bend(o, lambda P: P * [[1, 1, 1]] * np.stack([1 + 0.10 * np.sin(2 * np.arctan2(P[:, 1], P[:, 0]) + seed) + 0.05 * np.sin(5 * np.arctan2(P[:, 1], P[:, 0]) + 2 * seed)] * 2 + [np.ones(len(P))], 1) + (x, y, 0)); k.c(o, "cream")
    return k.c(o, "core", lambda n, c: np.hypot(c[:, 0] - x, c[:, 1] - y) > r * 0.86)

def ring(k, r):
    """Flat band around the circle where the bottle stood: thin, uneven, open for 60 degrees."""
    n = 46; a = np.linspace(cw.RAD(18), cw.RAD(318), n); q = np.stack([np.cos(a) * 3, np.sin(a) * 3, 0 * a], 1); w = 0.00085 * np.clip(0.75 + 0.6 * cw.noise(q, 1.0, 4 + k.seed), 0.18, 1.6) * np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 5, 0.1, 1); R = r + 0.0004 * cw.noise(q, 2.0, 9 + k.seed)
    P = np.array([[((R[i] + u * w[i]) * math.cos(a[i]), (R[i] + u * w[i]) * math.sin(a[i]), UP + 0.00016 * (1 - u * u)) for i in range(n)] for u in (1, 0.5, 0, -0.5, -1)]); return k.c(cw.sheet("ring", P, None, 0.0, angle=80), "steam")

def build(ctx, seed=0, kind="grains", what="salt", spice=0, n=120, spread=0.035, long=1.0, r=0.0325):
    k = cw.Kit(ctx, seed); root = ctx.root("trace_" + kind)
    if kind == "handprint": P = [handprint(k)]
    elif kind == "batter": P = [batter(k)]
    elif kind == "splat": P = [drop(k, *q) for q in ((0.0, 0.0, 0.0078, 0.0008, 0.4), (0.0165, 0.0072, 0.0042, 0.0007, 1.9), (-0.0062, 0.0168, 0.0026, 0.0005, 3.1))]
    elif kind == "ring": P = [ring(k, r)]
    else:
        g = np.random.default_rng(31 + seed); d = spread * np.abs(g.normal(0, 0.45, n)); a = g.uniform(0, 2 * math.pi, n); big = {"salt": 0.00055, "sugar": 0.00030, "flour": 0.00060, "brown": 0.00055, "spice": 0.00045}[what]          # radius: kosher salt is coarse, sugar fine
        P = [grains(k, np.stack([d * long * np.cos(a), d * np.sin(a)], 1), big * g.uniform(0.55, 1.35, n), CELL.get(what, f"c_s{spice}"), 0.4 if what in ("flour", "spice") else 0.8, seed)]
    k.body(root, P, "trace"); return root
