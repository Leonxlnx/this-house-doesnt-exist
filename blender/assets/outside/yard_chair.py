"""Seats of the garden. kind: sling (stacking dining chair, bronze tube with a grey sling), adirondack (paint = teak | teal | white), lounger (chaise, the back turns: joint hinge 0 to 72 degrees, start = the angle it was left at; cushion=True: a piped cushion in five parts and a small pillow at the head).
Origin: ground, middle of the feet; one sits looking to -Y. SEAT = height of the seat in its middle."""
from yard_kit import *
META = {"id": "yard_chair", "size": [0.60, 0.66, 0.93], "room": "ext_yard", "prop": True}
SEAT = {"sling": 0.395, "adirondack": 0.330, "lounger": 0.318}

def sling(ctx, seed=0, faded=False):
    """22 x 26 x 36.6 inches. The sling hangs through between the rails; the front hem is worn thin on one chair of the six."""
    root = ctx.root("yard_chair"); M = Y(); g = rng("chair", seed); f = "#bronze"; r = 0.0125
    rail = [(-0.262, 0.418), (-0.225, 0.430), (0.150, 0.396), (0.178, 0.412), (0.325, 0.925)]
    for s in (-1, 1):
        M.pipe([(s * 0.243, y, z) for y, z in rail], r, f, 10, 0.05); x = s * 0.271
        M.pipe([(x, -0.262, 0.010), (x, -0.226, 0.640), (x, 0.236, 0.628)], r, f, 10, 0.075); M.rod((x, 0.318, 0.010), (x, 0.060, 0.404), r, f, 10)          # front leg goes over into the arm; back leg
        M.rod((s * 0.241, 0.2405, 0.6275), (x, 0.2360, 0.6280), 0.008, f, 8); M.rod((s * 0.241, 0.060, 0.404), (x, 0.060, 0.404), 0.009, f, 8); M.rod((s * 0.241, -0.2385, 0.4235), (x, -0.2385, 0.4235), 0.009, f, 8)
        for y in (-0.262, 0.318): M.foot((x, y, 0), 0.0155, 0.014)
    M.rod((-0.243, 0.110, 0.383), (0.243, 0.110, 0.383), r * 0.9, f, 10); M.rod((-0.243, -0.190, 0.398), (0.243, -0.190, 0.398), r * 0.9, f, 10); M.rod((-0.243, 0.3245, 0.9225), (0.243, 0.3245, 0.9225), r, f, 10)
    pr, L = along(S.catmull(np.array([(-0.254, 0.424), (-0.225, 0.432), (-0.04, 0.4135), (0.140, 0.399), (0.176, 0.418), (0.250, 0.664), (0.322, 0.912)]), 5), 22); u = np.linspace(-1, 1, 9); T = np.gradient(pr, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); k = np.arange(22) / 21; sag = 0.017 * np.sin(np.pi * np.clip(k * 1.02, 0, 1)) ** 0.7 * (1 + 0.3 * g.uniform(-1, 1)); P = np.zeros((9, 22, 3))          # N looks up and to the front
    P[..., 0] = u[:, None] * 0.236; P[..., 1] = pr[None, :, 0] - N[None, :, 0] * sag * (1 - u[:, None] ** 2); P[..., 2] = pr[None, :, 1] + 0.003 - N[None, :, 1] * sag * (1 - u[:, None] ** 2); mt = "yard_sling"; M.skin(P, mt, np.broadcast_to(u[:, None] * 0.236, (9, 22)), np.broadcast_to(k[None] * L, (9, 22)), back=mt, gap=0.0018)
    M.done(ctx, "yard_chair", root); C = lambda *a: S.col(ctx, root, *a)
    C((0.50, 0.40, 0.022), (0, -0.045, 0.400), (-5.0, 0, 0)); C((0.50, 0.022, 0.52), (0, 0.250, 0.668), (-16.0, 0, 0))
    for s in (-1, 1): rail_col(ctx, root, (s * 0.271, -0.262, 0), (s * 0.271, -0.228, 0.62), 0.026, up=(0, 1, 0)); rail_col(ctx, root, (s * 0.271, 0.318, 0), (s * 0.271, 0.060, 0.404), 0.026, up=(0, 1, 0)); rail_col(ctx, root, (s * 0.271, -0.225, 0.639), (s * 0.271, 0.236, 0.628), 0.027)
    ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "patio chair"}, (0, -0.05, 0.402), root); return prop(ctx, root, "patio chair", 4.3, "metal_thin", (0, 0.03, 0.40), soft="chair")

def adirondack(ctx, seed=0, paint="teak"):
    """29 x 36 x 35 inches: two long sides that are also the back legs, six seat boards, seven boards in a fan. The paint of the old one has gone from the arms."""
    root = ctx.root("adirondack"); M = Y(); g = rng("adirondack", seed); mt = {"teak": "yard_teak", "teal": "#teal", "white": "#white"}[paint]; n = [0]
    def b(a, c, w, t, up=(0, 0, 1), m=None, bev=0.004, taper=1.0): n[0] += 1; M.plank(a, c, w, t, m or mt, up=up, bev=bev, seed=seed * 60 + n[0], taper=taper)
    A, B = np.array([-0.370, 0.315]), np.array([0.460, 0.045]); d = (B - A) / np.linalg.norm(B - A); q = np.array([-d[1], d[0]]); at = lambda s, h: A + d * s + q * h          # d = down the sides to the back, q = up from them
    for s in (-1, 1):
        x = s * 0.262; b((x, *A), (x, *B), 0.022, 0.090, up=(0, q[0], q[1])); b((s * 0.284, -0.330, 0), (s * 0.284, -0.330, 0.535), 0.022, 0.090, up=(0, 1, 0))
        b((s * 0.335, -0.440, 0.546), (s * 0.325, 0.415, 0.546), 0.130, 0.022, m="yard_teak_new" if paint == "teal" else None, bev=0.007); b((s * 0.306, -0.330, 0.400), (s * 0.306, -0.330, 0.534), 0.022, 0.050, up=(0, 1, 0))
        for p in ((s * 0.300, -0.345, 0.5572), (s * 0.300, -0.312, 0.5572), (s * 0.325, 0.350, 0.5572)): M.screw(p, r=0.005, mat="#soilrust")
    for i in range(6): p = at(0.045 + i * 0.093, 0.0545); e = g.uniform(-0.003, 0.003); b((-0.275 + e, *p), (0.275 + e, *p), 0.085, 0.018, up=(0, q[0], q[1]), bev=0.006 if i else 0.009)
    b((-0.262, -0.383, 0.300), (0.262, -0.383, 0.300), 0.022, 0.085)
    lo = np.array([0.182, 0.150]); tl = math.radians(28); e = np.array([math.sin(tl), math.cos(tl)]); f = np.array([-e[1], e[0]])          # back: along e, its front looks along f
    for i in range(7): c = i - 3; ln = 0.800 - 0.018 * c * c; x0, x1 = c * 0.0755, c * 0.0885; b((x0, *lo), (x1, *(lo + e * ln + [0, g.uniform(-0.003, 0.003)])), 0.070, 0.017, up=(0, f[0], f[1]), bev=0.0045, taper=1.16)
    for t, L in ((0.060, 0.500), (0.400, 0.720), (0.660, 0.500)): p = lo + e * t - f * 0.0205; b((-L / 2, *p), (L / 2, *p), 0.022, 0.044, up=(0, e[0], e[1]))
    M.done(ctx, "adirondack", root); C = lambda *a: S.col(ctx, root, *a); p = at(0.28, 0.054); C((0.55, 0.56, 0.022), (0, *p), (-18.0, 0, 0)); p = lo + e * 0.40 - f * 0.012; C((0.58, 0.045, 0.80), (0, *p), (-28.0, 0, 0))
    for s in (-1, 1): C((0.130, 0.855, 0.022), (s * 0.330, -0.012, 0.546)); C((0.030, 0.090, 0.535), (s * 0.286, -0.330, 0.2675)); rail_col(ctx, root, (s * 0.262, *A), (s * 0.262, *B), 0.022, 0.090)
    ctx.fx("seat", {"seat": True, "eye": 0.70, "name": "garden chair"}, (0, -0.10, 0.335), root); return prop(ctx, root, "garden chair", 15.5, "wood", (0, 0.02, 0.32))

HINGE = (0.180, 0.318)           # y, z of the axis of the back
def lounger(ctx, seed=0, start=38, cushion=None):
    """76 x 24.5 inches. Frame of flat tube; the back leans on a bow that drops into one of five notches."""
    root = ctx.root("yard_lounger"); M = Y(); f = "#bronze"; hy, hz = HINGE; r = 0.0135
    for s in (-1, 1):
        x = s * 0.297; M.pipe([(x, -0.955, 0.300), (x, 0.955, 0.300)], r, f, 10, flat=1.3)
        for y, dy in ((-0.700, -0.06), (0.520, 0.07)): M.pipe([(x, y - dy, 0.292), (x, y + dy, 0.010)], r * 0.95, f, 10); M.foot((x, y + dy, 0), 0.0165, 0.016)
        M.box((0.016, 0.300, 0.020), (s * 0.277, 0.610, 0.300), f, 0.003); [M.box((0.017, 0.007, 0.010), (s * 0.277, 0.500 + 0.055 * i, 0.3140), "#black", 0.001) for i in range(5)]          # bar with notches
    M.rod((-0.297, -0.955, 0.300), (0.297, -0.955, 0.300), r, f, 10); M.rod((-0.297, 0.955, 0.300), (0.297, 0.955, 0.300), r, f, 10); M.rod((-0.297, hy, 0.2915), (0.297, hy, 0.2915), r * 0.9, f, 10);
    ny = 26; u = np.linspace(-1, 1, 9); y = np.linspace(-0.945, hy - 0.012, ny); k = (y - y[0]) / (y[-1] - y[0]); P = np.zeros((9, ny, 3)); sag = 0.020 * (1 - u[:, None] ** 2) * (0.35 + 0.65 * np.sin(np.pi * k) ** 0.6 + 0.35 * np.exp(-((k - 0.78) / 0.16) ** 2)); P[..., 0] = u[:, None] * 0.290; P[..., 1] = y; P[..., 2] = 0.3165 - sag
    M.skin(P, "yard_sling", np.broadcast_to(u[:, None] * 0.29, (9, ny)), np.broadcast_to(y[None], (9, ny)), back="yard_sling", gap=0.0018); M.done(ctx, "yard_lounger", root)
    # the back: its own frame inside the long tubes, sling, the bow behind it, a headrest that has slipped to one side
    b = Y(); L = 0.735; W = 0.252
    b.pipe([(-W, 0.0, 0), (-W, L, 0), (W, L, 0), (W, 0.0, 0)], 0.0115, f, 10, 0.05); b.rod((-0.274, 0, 0), (0.274, 0, 0), 0.0105, f, 10); y = np.linspace(0.004, L + 0.008, 18); k = y / L; P = np.zeros((9, 18, 3)); P[..., 0] = u[:, None] * 0.250; P[..., 1] = y; P[..., 2] = 0.0135 - 0.018 * (1 - u[:, None] ** 2) * np.sin(np.pi * np.clip(k, 0, 1)) ** 0.7; b.skin(P, "yard_sling", np.broadcast_to(u[:, None] * 0.25, (9, 18)), np.broadcast_to(y[None], (9, 18)), back="yard_sling", gap=0.0018)
    a = math.radians(start); low = np.array([0, 0.62 - hy, 0.3125 - hz]); c, s_ = math.cos(a), math.sin(a); q = np.array([low[1] * c + low[2] * s_, -low[1] * s_ + low[2] * c]); b.pipe([(-W + 0.013, 0.430, -0.004), (-W + 0.013, q[0], q[1]), (W - 0.013, q[0], q[1]), (W - 0.013, 0.430, -0.004)], 0.0070, f, 8, 0.02)          # bow: stands in its notch at the start angle
    if cushion:                                              # three parts on the seat, two on the back that turn with it; piping round each
        m = "yard_cushion"; c_ = Y(); [c_.pad(0.505, 0.357, 0.072, m, M=move((0, hy - 0.022 - 0.359 * (i + 0.5), 0.3135)), seed=seed * 7 + i, n=12, dent=0.10, welt=m, r=0.030) for i in range(3)]; c_.done(ctx, "yard_lounger_cushion", root)
        [b.pad(0.470, 0.336, 0.072, m, M=move((0, 0.046 + 0.338 * (i + 0.5), 0.0125)), seed=seed * 7 + 3 + i, n=12, dent=0.10, welt=m, r=0.030) for i in range(2)]; b.pad(0.400, 0.165, 0.085, m, M=move((0, 0.610, 0.0755)), seed=seed * 7 + 5, n=12, dent=0.06, welt=m, r=0.040)
    back = b.done(ctx, "yard_lounger_back", root, at=(0, hy, hz), rot=(start, 0, 0)); ctx.hs(back, {"joint": "hinge", "axis": "x", "min": 0, "max": 72, "rest": start, "name": "back of the lounger", "feel": "generic", "mass": 2.4, "friction": 6.0, "damping": 1.5, "detents": [0, 18, 38, 55, 72], "part": "back"})
    S.col(ctx, back, (0.52, L, 0.024), (0, L / 2, 0.002)); up = 0.066 if cushion else 0.0; C = lambda *v: S.col(ctx, root, *v); C((0.60, 1.13, 0.030), (0, -0.385, 0.297))
    for s in (-1, 1):
        rail_col(ctx, root, (s * 0.297, 0.18, 0.300), (s * 0.297, 0.955, 0.300), 0.030)
        for y in (-0.700, 0.520): dy = -0.06 if y < 0 else 0.07; rail_col(ctx, root, (s * 0.297, y - dy, 0.285), (s * 0.297, y + dy, 0.0), 0.026, up=(0, 1, 0))
    C((0.60, 0.030, 0.030), (0, 0.955, 0.300)); ctx.fx("lie", {"seat": True, "lie": True, "eye": 0.17, "name": "lounger"}, (0, hy + 0.52 * c, hz + 0.52 * s_ + 0.03 + up), root); ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "lounger"}, (0, -0.30, 0.318 + up), root)
    if cushion: C((0.48, 1.06, 0.058), (0, -0.380, 0.349)); S.col(ctx, back, (0.45, 0.66, 0.058), (0, 0.385, 0.046))
    return prop(ctx, root, "lounger", 9.5, "metal_thin", (0, 0, 0.28), soft="chair")

build = assembler({"sling": sling, "adirondack": adirondack, "lounger": lounger})
