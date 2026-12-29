"""Small kitchen things that every house has and no catalogue picture shows. All loose, origin on the surface below their middle; everything uses the materials of the cookware pack. kind:
cookie_cutter  n 0 star (steel), 1 heart (red plastic), 2 round with a wavy edge (steel), 3 dinosaur (green plastic, Theo's). Cutting edge down, bead on top
scrubber       ball of curly steel ribbon, flattened by use
bottle_brush   on a twisted wire, lying along X, loop at -X
scale          flat kitchen scale, white, steel plate on top (things stand on it at SCALE_TOP), display to -Y
funnel         stands on its wide mouth
jug            glass measuring jug for two cups, red marks to -Y, handle to +X, lip to -X; level 0..1 = milk that is left (a film with a tide line, no liquid to pour)
sieve          fine kitchen sieve, lies on its rim, handle to +X, ears at -X; flour=True leaves white in the mesh
goods          one loose piece, what = penne | kernel | almond | chip
gasket         spare rubber ring of a clip jar, tab to +Y
lid_old        lid of a pot that is long gone: aluminium with a black knob, dented (d = width)"""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "kitchen_extras", "size": [0.12, 0.12, 0.08], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
SCALE_TOP = 0.0232                                                   # height of the plate over the counter, with the half millimetre of air

def closed(pts, steps=5):
    """Smooth closed line through 2D points (Catmull-Rom), counter-clockwise."""
    P = np.array(pts, float); n = len(P); out = []
    for i in range(n):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for q in range(steps): t = q / steps; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return np.array(out)

def normals2(P): t = np.roll(P, -1, 0) - np.roll(P, 1, 0); n = np.stack([t[:, 1], -t[:, 0]], 1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)          # outwards for a counter-clockwise line

DINO = [(-48, 6), (-35, -1), (-28, -7), (-27, -24), (-16, -24), (-14, -11), (6, -11), (8, -24), (18, -24), (20, -6), (26, 6), (32, 20), (40, 21), (47, 25), (45, 31), (36, 34), (27, 32), (21, 24), (13, 13), (0, 17), (-14, 15), (-28, 10)]          # a long neck, 95 mm
def cookie_cutter(ctx, k, root, n):
    star = [(r * math.sin(math.pi * i / 5) * -1, r * math.cos(math.pi * i / 5)) for i in range(10) for r in (0.038 if i % 2 == 0 else 0.0175,)]
    if n == 0: P = np.concatenate([np.array(star[i]) + (np.array(star[(i + 1) % 10]) - star[i]) * np.linspace(0.06, 0.94, 4)[:, None] for i in range(10)])
    elif n == 1: t = np.linspace(0, 2 * math.pi, 48, endpoint=False); P = np.stack([-0.0355 * np.sin(t) ** 3, 0.00222 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) + 0.003], 1)
    elif n == 2: t = np.linspace(0, 2 * math.pi, 60, endpoint=False); P = np.stack([np.cos(t), np.sin(t)], 1) * (0.0310 + 0.0016 * np.cos(12 * t))[:, None]
    else: P = closed(np.array(DINO) * 0.001, 3)
    if ((P * np.roll(np.roll(P, -1, 0), 1, 1) * [1, -1]).sum()) < 0: P = P[::-1]
    soft = n in (1, 3); t, h = (0.0011, 0.0190) if soft else (0.0004, 0.0215); b = 0.0011 if soft else 0.0009; N = normals2(P); ring = lambda d, z: [(p[0] + m[0] * d, p[1] + m[1] * d, z) for p, m in zip(P, N)]
    rings = [ring(-t / 4, 0), ring(t / 4, 0), ring(t / 2, 0.0030), ring(t / 2, h - 0.0024), ring(t / 2 + b, h - 0.0018), ring(t / 2 + b, h - 0.0005), ring(t / 2 + b * 0.5, h), ring(-t / 2, h), ring(-t / 2, 0.0030), ring(-t / 4, 0)]; o = cw.loft("cutter", rings, None if soft else k.steel(), caps=False, angle=50)
    if soft: k.c(o, "red" if n == 1 else "green")
    e = k.body(root, [o], "cutter"); e.location = (0, 0, G)          # twelve walls as colliders, so that the middle stays open
    m = 12; j = np.linspace(0, len(P), m, endpoint=False).astype(int); A = P[j]; B = np.roll(A, -1, 0)
    for u, v in zip(A, B): d = v - u; ctx.col(root, (float(np.linalg.norm(d)) + 0.001, 0.0016, h), (*(float(x) for x in (u + v) / 2), h / 2 + G), (0, 0, math.degrees(math.atan2(d[1], d[0]))))
    return k.done(root, 0.014 if soft else 0.019, "plastic" if soft else "metal_thin", "cookie cutter", "compound")

def scrubber(ctx, k, root):
    m = 620; t = np.linspace(0, 1, m); a, b = t * 2 * math.pi * 11, t * 2 * math.pi * 7.13; R = 0.0225 + 0.0065 * np.sin(t * 2 * math.pi * 17.7 + 1); C = np.stack([R * np.cos(a) * np.cos(b * 0.5), R * np.sin(a) * np.cos(b * 0.5), 0.0100 * np.sin(b * 0.5)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.cross(T, (0.13, 0.21, 0.97)); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(T, U); f = t * 2 * math.pi * 74
    P = C + 0.0040 * (np.cos(f)[:, None] * U + np.sin(f)[:, None] * V); o = hl.tube("curl", [tuple(map(float, p)) for p in P], 0.00065, mat=k.steel(), n=3); cw.bend(o, lambda Q: np.stack([Q[:, 0], Q[:, 1], Q[:, 2] - Q[:, 2].min()], 1) * (1, 1, 0.92)); e = k.body(root, [o], "scrubber"); e.location = (0, 0, G); k.hull(root, e, max_verts=28)
    return k.done(root, 0.024, "metal_thin", "steel scrubber", "hull", friction=0.9)

def bottle_brush(ctx, k, root):
    """Built along Z (loop below, bristles above), then laid down where it comes to rest."""
    st = k.steel(); W = [hl.tube("wire", [(0.0011 * math.cos(q * 0.75 + s), 0.0011 * math.sin(q * 0.75 + s), 0.020 + 0.0048 * q) for q in range(48)], 0.0009, mat=st, n=5) for s in (0, math.pi)]; W.append(hl.tube("loop", [(0.0090 * math.sin(cw.RAD(a)), 0, 0.0105 - 0.0098 * math.cos(cw.RAD(a))) for a in range(-160, 161, 20)], 0.0010, mat=st, n=5))
    z0, L = 0.158, 0.092; prof = [(0.0010, z0)]; i = 0
    while i * 0.0026 < L: z = z0 + i * 0.0026; r = 0.0215 * min(1.0, 0.45 + (z - z0) / 0.018) * (1.0 if z < z0 + L - 0.016 else 0.86); prof += [(r, z + 0.0003), (r * 0.80, z + 0.0016)]; i += 1
    prof.append((0.0010, z0 + L + 0.0006)); b = hl.lathe("bristles", prof, n=20); cw.bend(b, lambda P: P * np.stack([1 + 0.05 * cw.noise(P, 90, 3), 1 + 0.05 * cw.noise(P, 90, 4), np.ones(len(P))], 1)); k.scrap(b, "bristle", 0.050); o = k.body(root, W + [b], "brush"); M = cw.Matrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]); o.data.transform(M); o.data.update()
    com = cw.settle(o, (0.165, 0, 0)); k.hull(root, o, max_verts=40); return k.done(root, 0.034, "plastic", "bottle brush", "hull", com=[round(float(c), 4) for c in com])

def scale(ctx, k, root):
    w, d = 0.205, 0.158; b = k.c(cw.plate("base", hl.rounded_rect(w, d, 0.014, 5), 0.0155, 0.0030, None, 0.0022, segs=2), "white"); P = [b]; P += [k.c(hl.cyl("foot", 0.0075, 0.0034, (sx * 0.082, sy * 0.060, 0), k.sheet, None, 0.0005, 16), "grey") for sx in (-1, 1) for sy in (-1, 1)]
    P.append(cw.plate("post", hl.rounded_rect(0.110, 0.080, 0.010, 4), 0.0022, 0.0184, k.m("k_plastic_grey"), 0)); P.append(cw.plate("plate", hl.rounded_rect(0.176, 0.112, 0.012, 5), 0.0017, 0.0208, k.satin(), 0.0005)); P[-1].data.transform(cw.Matrix.Translation((0, 0.0150, 0))); P[-2].data.transform(cw.Matrix.Translation((0, 0.0150, 0)))
    s = hl.box("display", (0.050, 0.0150, 0.0006), (-0.016, -0.0600, 0.0187), k.sheet, None, 0); P.append(k.c(s, "gloss")); P += [k.c(hl.cyl("button", 0.0052, 0.0008, (x, -0.0600, 0.0184), k.sheet, None, 0.0002, 18), "grey") for x in (0.042, 0.060)]
    o = k.body(root, P, "scale"); o.location = (0, 0, G); ctx.col(root, (w, d, 0.0185), (0, 0, 0.0185 / 2 + G)); ctx.col(root, (0.176, 0.112, 0.0042), (0, 0.0150, 0.0206 + G)); return k.done(root, 0.41, "plastic", "kitchen scale", "compound", friction=0.8)

def funnel(ctx, k, root):
    t = 0.0011; out = [(0.0480, 0), (0.0487, 0.0010), (0.0487, 0.0032), (0.0474, 0.0040), (0.0470, 0.0090), (0.0095, 0.0560), (0.0085, 0.0590), (0.0066, 0.0980), (0.0061, 0.0985)]; ins = [(0.0056, 0.0980), (0.0074, 0.0590), (0.0084, 0.0550), (0.0456, 0.0085), (0.0462, 0.0034), (0.0462, 0.0005), (0.0480, 0)]
    a = k.c(hl.lathe("funnel", out + ins, n=36), "mint"); ear = k.c(hl.tube("ear", [(0.0555 + 0.0085 * x, 0.0085 * y, 0.0022) for x, y in hl.circle(1.0, 18)], 0.0017, mat=k.sheet, n=6, closed=True), "mint"); o = k.body(root, [a, ear], "funnel"); o.location = (0, 0, G)
    k.hull(root, pts=[(r * x, r * y, z + G) for r, z in ((0.0487, 0.0), (0.0487, 0.0036), (0.0100, 0.0560), (0.0066, 0.0980)) for x, y in hl.circle(1.0, 12)]); return k.done(root, 0.026, "plastic", "funnel", "hull")

JUG = dict(r=0.0520, h=0.1080, t=0.0036, floor=0.0060)
def jug(ctx, k, root, level):
    r, h, t, f = (JUG[q] for q in ("r", "h", "t", "floor")); r0 = r - 0.0060; at = lambda z: r0 + (r - r0) * min(1, z / h) ** 0.8          # a little wider at the top
    out = [(0, 0.0016), (0.0300, 0.0016), (0.0390, 0.0), (r0 - 0.0030, 0.0), (r0, 0.0032)] + [(at(z), z) for z in (0.015, 0.035, 0.055, 0.075, 0.092)] + [(r + 0.0002, h - 0.0050), (r + 0.0014, h - 0.0018), (r + 0.0006, h)]; ins = [(r - t + 0.0014, h), (r - t + 0.0002, h - 0.0020)] + [(at(z) - t, z) for z in (0.092, 0.075, 0.055, 0.035, 0.015)] + [(r0 - t - 0.0050, f), (0, f)]
    def lip(P): a = np.abs(np.arctan2(P[:, 1], -P[:, 0])); g = np.exp(-(a / 0.24) ** 2) * np.clip((P[:, 2] - 0.066) / 0.042, 0, 1) ** 1.7 * (np.hypot(P[:, 0], P[:, 1]) > 0.03); q = P.copy(); q[:, 0] -= 0.0125 * g; q[:, 1] *= 1 - 0.22 * g; q[:, 2] -= 0.0010 * g; return q
    gl = k.m("k_glass_thin"); b = cw.bend(hl.lathe("jug", out + ins, mat=gl, n=48), lip); x = at(0.085); H = cw.bar("handle", [(x - 0.0012, 0, 0.0890), (x + 0.0130, 0, 0.0920), (x + 0.0330, 0, 0.0860), (x + 0.0355, 0, 0.0620), (x + 0.0290, 0, 0.0400), (x + 0.0200, 0, 0.0330)], [0.0190, 0.0165, 0.0150, 0.0140, 0.0135, 0.0120], [0.0090, 0.0080, 0.0078, 0.0078, 0.0076, 0.0070], gl, up=(0, 1, 0.0001), steps=4, n=12, p=2.4, round_ends=(0, 1)); P = [b, H]
    # red print: a line on the left, one tick for every quarter cup (59 ml), longer at the half and full cups
    vol = lambda z: sum(math.pi * (at(q) - t) ** 2 * 0.0005 for q in np.arange(f, z, 0.0005)); zs = []; z = f; v = 0.0; q = 1
    while z < 0.0935 and q <= 8:
        v += math.pi * (at(z) - t) ** 2 * 0.0002; z += 0.0002
        if v >= q * 59.1e-6: zs.append((z, q)); q += 1
    def arc(a0, a1, z0, z1, n): A = np.linspace(a0, a1, n); return cw.sheet("mark", [[((at(z) + 0.0002) * math.cos(cw.RAD(a)), (at(z) + 0.0002) * math.sin(cw.RAD(a)), z) for a in A] for z in (z0, z1)], None)
    P += [k.c(arc(-104, -104 + (24 if q % 4 == 0 else 17 if q % 2 == 0 else 10), z - 0.0005, z + 0.0005, 6), "red") for z, q in zs]; P.append(k.c(arc(-105.4, -104, zs[0][0] - 0.0005, zs[-1][0] + 0.0005, 2), "red"))
    if level > 0: zl = f + 0.0002 + 0.085 * level; m = k.c(hl.lathe("milk", [(0, f + 0.0002), (r0 - t - 0.0054, f + 0.0002), (at(0.015) - t - 0.0003, 0.0136), (at(zl) - t - 0.0003, max(zl, 0.0142)), (0, max(zl, 0.0142) - 0.0003)], n=40), "offwhite"); P.append(m)
    o = k.body(root, P, "jug"); o.location = (0, 0, G); sh = (out, [(r - t, h), (r0 - t, f + 0.006), (0, f)]); k.cols_round(root, sh, 12, 0.0040, [((0.0360, 0.0150, 0.0090), (x + 0.0170, 0, 0.0890 + G)), ((0.0090, 0.0140, 0.0560), (x + 0.0325, 0, 0.0620 + G), (0, 8, 0))], tiers=(0.05, 1.0)); return k.done(root, 0.46 + 0.35 * level, "glass", "measuring jug", "compound", breakable=True, com=[0.006, 0, 0.044])

def sieve(ctx, k, root, flour):
    r = 0.0760; hz = 0.0560; n = 12; A = [(r * math.cos(cw.RAD(90 * i / n)), 0.0022 + hz * math.sin(cw.RAD(90 * i / n))) for i in range(n + 1)]; A[-1] = (0, A[-1][1]); inn = [(max(0.0, x - 0.0006), z - 0.0006) for x, z in A[::-1]]; o = hl.lathe("mesh", A + inn, n=44); k.scrap(o, "mesh", 0.030); P = [o]
    st = k.steel(); P.append(hl.tube("rim", [(r * x, r * y, 0.0022) for x, y in hl.circle(1.0, 44)], 0.0022, mat=st, n=8, closed=True)); P.append(cw.bar("handle", [(r + 0.0008, 0, 0.0034), (r + 0.020, 0, 0.0036), (r + 0.060, 0, 0.0040), (r + 0.118, 0, 0.0042), (r + 0.140, 0, 0.0042)], [0.0160, 0.0085, 0.0100, 0.0170, 0.0150], [0.0030, 0.0044, 0.0050, 0.0066, 0.0060], st, steps=4, n=12, p=2.8, round_ends=(0, 1)))
    P += [cw.bar("ear", [(-r - 0.0004, y, 0.0026), (-r - 0.0110, y * 0.82, 0.0026), (-r - 0.0180, y * 0.35, 0.0026)], 0.0052, 0.0018, st, steps=3, n=8, p=3, round_ends=(0, 1)) for y in (0.020, -0.020)]
    if flour:                                                  # what stayed in the mesh and on the rim, seen from above: only a thin patch near the middle, lying on the dome
        g = np.random.default_rng(5 + k.seed); m = 130; a, q = g.uniform(0, 2 * math.pi, m), 0.052 * g.random(m) ** 0.7; import kitchen_traces as T; f = T.grains(k, np.stack([q * np.cos(a) + 0.01, q * np.sin(a)], 1), 0.0003 + 0.0007 * g.random(m) ** 2, "flour", 0.4, 6); cw.bend(f, lambda V: V + np.stack([0 * V[:, 0], 0 * V[:, 0], 0.0022 + hz * np.sqrt(np.clip(1 - (np.hypot(V[:, 0], V[:, 1]) / r) ** 2, 0, 1))], 1)); P.append(f)
    o = k.body(root, P, "sieve"); o.location = (0, 0, G); k.hull(root, pts=[(rr * x, rr * y, z + G) for rr, z in ((r + 0.002, 0.0), (r + 0.002, 0.0044), (r * 0.80, 0.036), (r * 0.40, 0.0545)) for x, y in hl.circle(1.0, 14)]); ctx.col(root, (0.138, 0.0140, 0.0060), (r + 0.072, 0, 0.0042 + G)); return k.done(root, 0.108, "metal_thin", "kitchen sieve", "compound")

def goods(ctx, k, root, what):
    if what == "penne":                                        # tube of 38 mm, both ends cut at 45 degrees
        r, ri, L = 0.0046, 0.0032, 0.0330; n = 14; ring = lambda q, s: [(s * L / 2 + q * y, q * x * (1 + 0.05 * (i % 2)), q * y) for i, (x, y) in enumerate(hl.circle(1.0, n))]; o = cw.loft("piece", [ring(r, -1), ring(r, -0.4), ring(r, 0.4), ring(r, 1), ring(ri, 1), ring(ri, 0), ring(ri, -1), ring(r, -1)], None, caps=False, angle=40); m = 0.0011; k.c(o, "cream"); name = "piece of pasta"
    else:
        a, b, c = {"kernel": (0.0042, 0.0034, 0.0024), "almond": (0.0116, 0.0064, 0.0037), "chip": (0.0047, 0.0047, 0.0042)}[what]; m = {"kernel": 0.00016, "almond": 0.0012, "chip": 0.0003}[what]; name = {"kernel": "popcorn kernel", "almond": "almond", "chip": "chocolate chip"}[what]
        o = hl.lathe("piece", [(0, -1), (0.55, -0.83), (0.90, -0.42), (1, 0), (0.90, 0.42), (0.55, 0.83), (0, 1)] if what != "chip" else [(0, 0), (0.86, 0), (1, 0.12), (0.86, 0.42), (0.40, 0.76), (0.14, 1.0), (0, 1.12)], n=16); cw.bend(o, lambda P: np.stack([a * P[:, 0], b * P[:, 1] * (1 - 0.36 * P[:, 0] * (what != "chip")), c * P[:, 2]], 1)); k.c(o, {"kernel": "yellow", "almond": "rust", "chip": "brown"}[what])
    z = cw.low([o]); o = k.body(root, [o], "piece"); o.location = (0, 0, G - z); return k.done(root, m, "food_hard" if what != "chip" else "food_soft", name, "hull", thin=True)

def gasket(ctx, k, root):
    r = S.JARS["clip"]["r"] - 0.0030; a = k.c(hl.lathe("rubber", [(r - 0.0010, 0.0), (r + 0.0050, 0.0), (r + 0.0054, 0.0010), (r + 0.0050, 0.0020), (r - 0.0010, 0.0020), (r - 0.0010, 0.0)], n=40), "rust"); b = k.c(hl.box("tab", (0.013, 0.015, 0.0020), (0, r + 0.0110, 0.0010), k.sheet, None, 0.0006), "rust"); o = k.body(root, [a, b], "gasket"); cw.bend(o, lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0030 * np.clip(P[:, 0] / r, 0, 1) ** 2], 1)); o.location = (0, 0, G)
    for i in range(8): b = cw.RAD(45 * i + 22.5); ctx.col(root, (0.0060, 0.0420, 0.0026), ((r + 0.002) * math.cos(b), (r + 0.002) * math.sin(b), 0.0013 + G), (0, 0, 45 * i + 22.5))
    return k.done(root, 0.007, "rubber", "jar ring", "compound", friction=0.9)

def lid_old(ctx, k, root, d):
    r = d / 2; out = [(r, 0.0), (r + 0.0006, 0.0006), (r + 0.0004, 0.0040), (r - 0.0030, 0.0052), (r - 0.0080, 0.0056), (r * 0.72, 0.0140), (r * 0.40, 0.0200), (0.0120, 0.0222), (0, 0.0223)]; o = hl.lathe("lid", out + [(x * 0.988 if i else 0, z - 0.0011) for i, (x, z) in enumerate(out[:1:-1])] + [(r, 0.0)], mat=k.m("cookware_alu"), n=48)
    def dent(P): q = np.exp(-(((P[:, 0] - r * 0.62) ** 2 + (P[:, 1] + r * 0.30) ** 2) / 0.00042)) * np.clip((r - np.hypot(P[:, 0], P[:, 1])) / 0.012, 0, 1); return P - np.stack([0 * q, 0 * q, 0.0042 * q], 1)
    cw.bend(o, dent); b = k.c(hl.lathe("knob", [(0, 0.0215), (0.0120, 0.0215), (0.0095, 0.0250), (0.0090, 0.0290), (0.0165, 0.0350), (0.0180, 0.0390), (0.0150, 0.0425), (0, 0.0440)], n=28), "black"); s = hl.lathe("screw", [(0, 0.0436), (0.0034, 0.0436), (0.0030, 0.0450), (0, 0.0455)], mat=k.steel(), n=12); e = k.body(root, [o, b, s], "lid"); e.location = (0, 0, G)
    k.hull(root, pts=[(q * x, q * y, z + G) for q, z in ((r, 0.0), (r, 0.0050), (r * 0.42, 0.0200)) for x, y in hl.circle(1.0, 16)]); k.hull(root, pts=[(q * x, q * y, z + G) for q, z in ((0.0110, 0.0200), (0.0180, 0.0390), (0.0130, 0.0440)) for x, y in hl.circle(1.0, 10)]); return k.done(root, 0.17, "metal_thin", "old pot lid", "compound")

def build(ctx, seed=0, kind="cookie_cutter", n=0, level=0.0, flour=False, what="penne", d=0.176):
    k = cw.Kit(ctx, seed); root = ctx.root(kind); more = {"cookie_cutter": (n,), "jug": (level,), "sieve": (flour,), "goods": (what,), "lid_old": (d,)}.get(kind, ())
    {"cookie_cutter": cookie_cutter, "scrubber": scrubber, "bottle_brush": bottle_brush, "scale": scale, "funnel": funnel, "jug": jug, "sieve": sieve, "goods": goods, "gasket": gasket, "lid_old": lid_old}[kind](ctx, k, root, *more); return root
