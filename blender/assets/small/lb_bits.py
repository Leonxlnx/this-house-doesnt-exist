"""Small things of the grown-ups' bedrooms that no other list has (cook/lanes/D/life_bedrooms.md). Origin: middle of the footprint, 0.5 mm of air below, front -Y. kind:
crown: paper crown of Father's Day (June 21), yellow craft paper taped to a ring, DAD in crayon, stickers, one point bent; stands.
card: look theo (folded card, stands open like a book, front cover towards -Y: "GET WELL MOM", a sun, from last winter), sketch (leaf of a graph pad with a truss in pencil, Mark, small capitals).
jewel: look chain (thin gold chain, as it slid off the hand), studs (pair of ear studs, one without its back), plugs (two foam ear plugs, one squeezed).
gift_bag: teal paper bag with the mitt for Nora's birthday, tissue paper on top; its leather is seen from above only."""
import math
import numpy as np
import hl
from small_home_common import *
META = {"id": "lb_bits", "size": [0.186, 0.168, 0.106], "room": "f2_primary"}
VARIANTS = {"card": [{"look": "theo"}, {"look": "sketch"}], "jewel": [{"look": "chain"}, {"look": "studs"}, {"look": "plugs"}]}

# strokes of the letters somebody draws by hand, in a box 0.7 wide and 1 high
FONT = {"A": [[(0, 0), (0.33, 1), (0.68, 0)], [(0.14, 0.38), (0.56, 0.40)]], "D": [[(0.02, 0), (0, 1), (0.40, 0.90), (0.64, 0.52), (0.42, 0.10), (0.02, 0)]], "E": [[(0.60, 1), (0.02, 0.98), (0, 0.02), (0.62, 0)], [(0.02, 0.52), (0.50, 0.50)]], "G": [[(0.62, 0.86), (0.30, 1), (0.02, 0.66), (0.06, 0.18), (0.36, 0), (0.64, 0.18), (0.63, 0.44), (0.38, 0.44)]], "L": [[(0.02, 1), (0, 0.02), (0.56, 0)]],
        "M": [[(0, 0), (0.06, 1), (0.34, 0.36), (0.64, 1), (0.70, 0)]], "O": [[(0.34, 1), (0.05, 0.74), (0.04, 0.24), (0.34, 0), (0.62, 0.26), (0.62, 0.72), (0.34, 1)]], "T": [[(0, 0.98), (0.68, 1)], [(0.34, 0.99), (0.32, 0)]], "W": [[(0, 1), (0.16, 0), (0.35, 0.62), (0.54, 0), (0.72, 1)]],
        "1": [[(0.16, 0.78), (0.34, 1), (0.34, 0)]], "2": [[(0.06, 0.78), (0.32, 1), (0.58, 0.74), (0.04, 0), (0.62, 0.02)]], "6": [[(0.52, 0.98), (0.12, 0.52), (0.10, 0.12), (0.36, 0), (0.58, 0.24), (0.34, 0.48), (0.10, 0.30)]], "8": [[(0.34, 0.54), (0.10, 0.78), (0.34, 1), (0.58, 0.78), (0.34, 0.54), (0.06, 0.24), (0.34, 0), (0.62, 0.24), (0.34, 0.54)]], "'": [[(0.10, 1), (0.08, 0.74)]], "-": [[(0.06, 0.46), (0.52, 0.48)]], "#": [[(0.2, 1), (0.14, 0)], [(0.46, 1), (0.40, 0)], [(0, 0.66), (0.62, 0.68)], [(0, 0.32), (0.60, 0.34)]]}

def strokes(k, lines, w, place, colour, name="strokes"):
    """Lines of a pencil or a crayon on a surface. lines: [[(u, v), ...]] in metres on the paper; place(u, v) -> (point, normal). Each line is one flat ribbon, 0.12 mm above."""
    V, F = [], []
    for L in lines:
        Q = []
        for (a, b), (c, d) in zip(L, L[1:]): n = max(1, int(math.hypot(c - a, d - b) / 0.012)); Q += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
        Q.append(L[-1]); b0 = len(V)
        for i, (u, v) in enumerate(Q):
            a, c = Q[max(i - 1, 0)], Q[min(i + 1, len(Q) - 1)]; t = math.hypot(c[0] - a[0], c[1] - a[1]) or 1; nx, ny = -(c[1] - a[1]) / t, (c[0] - a[0]) / t; e = w * (0.42 + 0.16 * math.sin(i * 1.7 + len(V)))
            for s in (-1, 1): p, n = place(u + nx * e * s, v + ny * e * s); V.append(tuple(np.array(p) + np.array(n) * 0.00012))
        for i in range(len(Q) - 1): j = b0 + 2 * i; F.append((j + 1, j, j + 2, j + 3))          # seen from the side of the normal: left, right, on
    o = np_mesh(name, V, F, [(0, 0)] * (4 * len(F)), None, normals=False); return k.c(o, colour)

def write(text, h, x, y, r, slant=0.0, gap=0.24, wobble=0.10, down=0.0):
    """Lines of a word, height h, beginning at x, y; every letter a little different. down: how far the line sinks per metre of its length (Theo's hand runs downhill)."""
    out = []; x0 = x
    for ch in text:
        if ch == " ": x += h * 0.55; continue
        s, dy, a = h * r.uniform(1 - wobble, 1 + wobble), h * r.uniform(-wobble, wobble) * 0.7, r.uniform(-wobble, wobble) * 0.8
        for L in FONT[ch]: out.append([(x + s * (u * math.cos(a) - v * math.sin(a) + slant * v), y + dy - down * (x - x0) + s * (u * math.sin(a) + v * math.cos(a))) for u, v in L])
        x += h * (0.70 + gap) * r.uniform(1 - wobble / 2, 1 + wobble / 2)
    return out

def crown(ctx, k, root, **_):
    """Band 55 mm high, nine points to 106 mm, 56 cm round: the ring is an egg, because he wore it through a whole breakfast and it has stood between the vase and the wall since. Taped at the back with 6 cm of overlap."""
    A, B, N, n = 0.093, 0.084, 9, 9 * 8; r = k.r
    def at(t, z, off=0.0):                             # t 0 to 1 round the head, 0 the middle of the front (-Y)
        a = -math.pi / 2 + 2 * math.pi * t; q = 1 + 0.035 * math.cos(2 * a + 0.7) + 0.012 * math.sin(3 * a); f = 1 + 0.55 * z * (0.8 + 0.4 * math.sin(a * 2 + 1)) + 0.010 * math.sin(a * 5) * z / 0.1; e = off; return np.array([(A * q * f + e) * math.cos(a), (B * q * f + e) * math.sin(a), GAP + z])
    def out(t, z): p, u, v = at(t, z), at(t + 0.002, z), at(t, z + 0.002); m = np.cross(u - p, v - p); return p, m / np.linalg.norm(m)
    top = [0.055 + 0.050 * (1 - abs(((i / n * N) % 1) * 2 - 1)) ** 1.05 + (r.uniform(-0.004, 0.004) if i % 8 == 4 else 0) for i in range(n + 1)]; top[-1] = top[0]; rows = 6; G = np.zeros((rows + 1, n + 1 + 7, 3)); U = np.zeros((rows + 1, n + 8, 2))
    for i in range(n + 8):                             # the last 7 columns lie over the beginning, 1 mm outside
        t = (i - n / 2 - 4) / n + 0.0; h = 0.055 + 0.050 * (1 - abs((((t * n + 4) / 8) % 1) * 2 - 1)) ** 1.05; h += 0.004 * math.sin(int((t * n + 4) // 8 % N) * 2.4); lay = 0.0011 * min(1, max(0, i - n + 1) / 2)
        for j in range(rows + 1): G[j, i] = at(t, h * j / rows, lay); U[j, i] = t * 0.56, h * j / rows
    k7 = [i for i in range(n + 8) if abs((((i - n / 2 - 4) + 4) / 8) - 2.5) < 0.52]                       # one point has been bent outwards
    for i in k7:
        for j in range(rows + 1):
            z = G[j, i, 2] - 0.058
            if z > 0: a = min(1.9, z / 0.018); d = np.array([G[j, i, 0], G[j, i, 1], 0]); d /= np.linalg.norm(d); G[j, i] += d * 0.018 * (1 - math.cos(a)) + [0, 0, 0.018 * math.sin(a) - z]
    band = sheet("band", G, t=0.0004, uv=U, angle=50, side=1); P = [k.c(band, "yellow")]
    P.append(strokes(k, write("DAD", 0.034, -0.047, 0.011, r, gap=0.30, wobble=0.13), 0.0042, lambda u, v: out(u / 0.56, v), "blue", "crayon"))
    for i, (t, z, s, c) in enumerate(((-0.165, 0.030, 0.0075, "red"), (-0.128, 0.060, 0.0060, "green"), (0.137, 0.022, 0.0080, "pink"), (0.171, 0.047, 0.0065, "red"), (0.245, 0.028, 0.0075, "teal"), (-0.262, 0.024, 0.0070, "orange"), (0.335, 0.040, 0.0060, "purple"), (-0.352, 0.044, 0.0080, "green"))):          # paper dots, glued on by Theo, who was still seven that Sunday
        ring = [out(t + s * math.cos(a) / 0.56, z + s * math.sin(a) * (0.94 + 0.05 * (i % 3))) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]; c0, n0 = out(t, z); V = [c0 + n0 * 0.0009, *[p + q * 0.00065 for p, q in ring]]; P.append(k.c(np_mesh("dot", V, [(0, j + 1, (j + 1) % 10 + 1) for j in range(10)], [(0, 0)] * 30, None, normals=False), c))
    P.append(k.c(sheet("tape", [[at(0.5 + t, z, 0.0024) for t in (-0.045, -0.02, 0.005, 0.03)] for z in (0.014, 0.024, 0.033)], t=0.0002, angle=50), "ivory")); o = hl.join(P, "crown"); c = coords(o); o.data.transform(Matrix.Translation((0, 0, GAP - c[:, 2].min()))); join_at([o], "crown", root)
    for i in range(8): a = 2 * math.pi * i / 8; ctx.col(root, (0.004, 0.075, 0.070), (0.096 * math.cos(a), 0.087 * math.sin(a), GAP + 0.035), (0, 0, math.degrees(math.atan2(math.sin(a) * 0.096, math.cos(a) * 0.087))))
    return k.prop(root, 0.021, "paper", "paper crown", "compound")

def card(ctx, k, root, look="theo", **_):
    r = k.r; P = []
    if look == "theo":                                 # half a letter sheet folded once: 14.0 x 10.8 closed. It stands open 52 degrees like a book: the fold at the left, the front cover towards -Y (the one sees), the back cover goes 52 degrees to the back
        W, H = 0.140, 0.108; nx, ny = 7, 4
        for s, deg in ((1, 0), (-1, 52)):              # u runs from the fold along the cover, n is its outer side; on the front cover u goes to the right of who looks at it, so the writing reads
            c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); d, n = np.array([c_, s_, 0.0]), np.array([s_, -c_, 0.0]) * s; at = lambda u, v, d=d, n=n: d * u + n * 0.006 * math.sin(math.pi * u / W) + np.array([0, 0, GAP + v])          # each cover bows outwards by 6 mm
            G = [[at(W * i / nx, H * j / ny + (0.0015 * math.sin(i) if j == ny else 0)) for i in range(nx + 1)] for j in range(ny + 1)]; P.append(k.c(sheet("leaf", G, t=0.0003, angle=60), "paper"))
            if s > 0:                                  # written with four crayons, every line runs downhill and he ran out of room at the end
                f = lambda u, v, at=at, n=n: (at(u, v) + n * 0.0002, n)
                for t, x, y, h, c in (("GET", 0.014, 0.077, 0.021, "red"), ("WELL", 0.010, 0.047, 0.021, "orange"), ("MOM", 0.026, 0.017, 0.023, "blue")): P.append(strokes(k, write(t, h, x, y, r, wobble=0.15, down=0.08), 0.0026, f, c, "crayon"))
                cx, cy = 0.114, 0.080; sun = [[(cx + 0.011 * math.cos(q), cy + 0.011 * math.sin(q)) for q in np.linspace(0, 6.6, 15)]] + [[(cx + 0.014 * math.cos(q), cy + 0.014 * math.sin(q)), (cx + 0.021 * math.cos(q + 0.1), cy + 0.021 * math.sin(q + 0.1))] for q in np.arange(0, 6.2, 0.78)]; P.append(strokes(k, sun, 0.0024, f, "yellow", "crayon"))
        o = hl.join(P, "card"); c = coords(o); m = (c.max(0) + c.min(0)) / 2; o.data.transform(Matrix.Translation((-m[0], -m[1], GAP - c[:, 2].min()))); join_at([o], "card", root)
        for deg in (0, 52): c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); ctx.col(root, (W * 0.98, 0.0022, H), (c_ * W / 2 - m[0], s_ * W / 2 - m[1], GAP + H / 2), (0, 0, deg))
        return k.prop(root, 0.0052, "paper", "card from Theo", "compound")
    W, H = 0.127, 0.203; nx, ny = 8, 11; lift = lambda x, y: 0.0002 + 0.0085 * max(0, (y - 0.055) / 0.046) ** 2 * (0.6 + 0.4 * x / W) + 0.0030 * max(0, (-x - 0.040) / 0.024) ** 2          # torn off a 5 x 8 pad: the glued edge rolls up
    G = [[(x + (0.0008 * math.sin(i * 2.1) if j == ny else 0), y, GAP + lift(x, y)) for i, x in enumerate(np.linspace(-W / 2, W / 2, nx + 1))] for j, y in enumerate(np.linspace(-H / 2, H / 2, ny + 1))]; P = [k.c(sheet("leaf", G, t=0.0002, angle=60, side=1), "paper")]
    f = lambda u, v: ((u, v, GAP + lift(u, v) + 0.00028), (0, 0, 1)); g = 0.00635 * 2; P.append(strokes(k, [[(x, -H / 2 + 0.003), (x, H / 2 - 0.004)] for x in np.arange(-W / 2 + 0.006, W / 2 - 0.002, g)] + [[(-W / 2 + 0.002, y), (W / 2 - 0.002, y)] for y in np.arange(-H / 2 + 0.008, H / 2 - 0.004, g)], 0.00035, f, "sky", "grid"))
    j = lambda: r.uniform(-0.0009, 0.0009); X = [-0.050 + 0.0125 * i for i in range(9)]; y0, h = 0.012, 0.019; top = [(x + j(), y0 + h + 0.006 * math.sin(math.pi * i / 8) + j()) for i, x in enumerate(X)]; low = [(x + j(), y0 + j()) for x in X]          # through truss, half finished
    L = [low, [(x, y - 0.0016) for x, y in low], top[1:8], [low[0], top[1]], [low[8], top[7]], *[[low[i], top[i]] for i in range(1, 8)], *[[low[i], top[i + 1]] if i < 4 else [low[i + 1], top[i]] for i in range(1, 7)], [(-0.058, y0 - 0.010), (-0.050, y0 - 0.001), (-0.046, y0 - 0.012)], [(0.044, y0 - 0.012), (0.050, y0 - 0.001), (0.057, y0 - 0.011)], [(-0.050, y0 - 0.020), (0.050, y0 - 0.0205)], [(-0.050, y0 - 0.024), (-0.050, y0 - 0.016)], [(0.050, y0 - 0.024), (0.050, y0 - 0.016)]]
    q = np.linspace(0, 6.9, 13); L += [[(X[6] + 0.0060 * math.cos(a), y0 + 0.0065 * math.sin(a)) for a in q], [(X[6] + 0.004, y0 - 0.006), (0.034, -0.034)]]; L += write("126'", 0.0055, -0.009, y0 - 0.0290, r, wobble=0.05) + write("#8", 0.0060, 0.020, -0.045, r, wobble=0.05) + write("2-1", 0.0050, -0.052, -0.052, r, wobble=0.05)          # the bolt that would not turn, marked with a circle
    P.append(strokes(k, L, 0.00065, f, "charcoal", "pencil")); o = hl.join(P, "leaf"); join_at([o], "leaf", root); k.cols(root, ((W - 0.004, H - 0.012, 0.0008), (0, -0.003, GAP + 0.0004))); return k.prop(root, 0.0021, "paper", "bridge sketch", "compound")

def jewel(ctx, k, root, look="chain", **_):
    r = k.r; go = k.m("bed_brass")
    if look == "chain":                                # 45 cm of fine chain that ran out of a hand: two bights and a pendant, 1.1 mm links are only felt, so the line is slightly knotted
        p = [(0.034, 0.030), (0.044, 0.012), (0.036, -0.010), (0.014, -0.018), (-0.010, -0.008), (-0.022, 0.012), (-0.010, 0.030), (0.012, 0.028), (0.022, 0.008), (0.008, -0.030), (-0.018, -0.036), (-0.040, -0.022), (-0.046, 0.002), (-0.036, 0.020), (-0.020, 0.036), (0.006, 0.043), (0.026, 0.040), (0.034, 0.030)]
        q = np.array(hl.catmull([(x, y, 0.0) for x, y in p], 7)); s = np.arange(len(q)); z = GAP + 0.00055 + 0.0011 * np.clip(np.sin(s * 0.21 + 0.8), 0, 1) ** 3; q[:, 2] = z; q[1::2, :2] += 0.00016; q[::2, :2] -= 0.00016; P = [hl.tube("chain", [tuple(v) for v in q], 0.00055, mat=go, n=5, closed=False)]
        P.append(hl.lathe("pendant", [(0, 0), (0.0052, 0), (0.0056, 0.0004), (0.0052, 0.0011), (0.0040, 0.0011), (0.0038, 0.0008), (0, 0.0008)], (-0.0205, -0.0405, GAP), go, None, 20)); P.append(hl.sphere("stone", 0.0013, (-0.0205, -0.0405, GAP + 0.0014), k.m("bed_pearl"), None, 8)); P.append(hl.cyl("clasp", 0.0011, 0.0065, (0.030, 0.0345, GAP + 0.0012), go, None, 0.0002, 8, axis="x"))
        join_at(P, "necklace", root); k.cols(root, ((0.070, 0.064, 0.0022), (0, 0, GAP + 0.0011)), ((0.012, 0.016, 0.0022), (-0.0205, -0.0390, GAP + 0.0011))); return k.prop(root, 0.0021, "metal_thin", "necklace", "compound")
    if look == "studs":                                # pearl, post, butterfly; the second back lies beside
        P = []
        for i, (x, y, yaw, back) in enumerate(((-0.009, 0.003, 24, True), (0.013, -0.004, 151, False))):
            c, s = math.cos(RAD(yaw)), math.sin(RAD(yaw)); a = (x, y, GAP + 0.0030); e = 0.0105; dz = -0.0022 if back else -0.0026; P += [hl.sphere("pearl", 0.0030, a, k.m("bed_pearl"), None, 12), hl.tube("post", [a, (x + c * e, y + s * e, a[2] + dz)], 0.00040, mat=go, n=5)]
            if back: P.append(hl.sphere("back", 0.0021, (x + c * 0.0092, y + s * 0.0092, GAP + 0.0012), go, None, 8, (0.55, 1, 0.55)))
        P.append(hl.sphere("back", 0.0021, (0.004, 0.013, GAP + 0.0012), go, None, 8, (1, 0.7, 0.55))); join_at(P, "studs", root); k.cols(root, ((0.034, 0.016, 0.0044), (0.001, 0.001, GAP + 0.0022))); return k.prop(root, 0.0016, "metal_thin", "ear studs", "compound")
    P = []                                             # plugs: 12.5 mm foam cones, 24 long, lying; each is a prop of its own weight
    for i, (x, y, yaw, sq) in enumerate(((-0.010, 0.004, 31, 1.0), (0.014, -0.009, 117, 0.72))):
        o = hl.lathe("plug", [(0, 0), (0.0052, 0.0002), (0.0062, 0.0014), (0.0062, 0.009), (0.0052, 0.017), (0.0040, 0.0225), (0.0022, 0.0242), (0, 0.0246)], mat=None, n=16); bake(o); c = coords(o); c[:, 0] *= sq; c[:, 1] *= 1 + (1 - sq) * 0.35; set_coords(o, c); pose(o, (90, 0, yaw)); c = coords(o); m = (c.max(0) + c.min(0)) / 2; o.data.transform(Matrix.Translation((x - m[0], y - m[1], 0))); P.append(k.c(o, "orange"))
    join_at(P, "ear plugs", root); k.cols(root, ((0.040, 0.026, 0.0100), (0.002, -0.002, GAP + 0.0050))); return k.prop(root, 0.0009, "rubber", "ear plugs", "compound")

def gift_bag(ctx, k, root, **_):
    """Kraft bag, teal outside, 26 x 12.5 x 32 cm, its sides pushed in by a baseball mitt that is too wide for it. Two rope handles, one has fallen over. Tissue paper that has been looked under twice."""
    W, D, H = 0.260, 0.125, 0.320; r = k.r; P = []; ny = 8
    def ring(z, e=0.0):                                # half of the depth folds in at the sides (gusset), more at the top; the belly is pushed out by what is inside
        t = z / H; g = 0.006 + 0.020 * t ** 1.5; b = 0.010 * math.sin(math.pi * min(1, t * 1.15)) ** 1.3; w, d = W / 2 + e, D / 2 + e; X = [-1, -0.6, -0.2, 0.2, 0.6, 1]; F = [(x * w, -d - b * (1 - x * x) + 0.012 * t * t) for x in X]; B = [(-x * w, d + b * (1 - x * x) * 0.8 - 0.010 * t * t) for x in X]; return [(*p, z + GAP) for p in (*F, (w - g, 0.0), *B, (-w + g, 0.0))]
    rows = [H * j / ny for j in range(ny + 1)]; skin = loft("paper", [ring(z) for z in rows], caps=False, angle=35); inner = loft("inside", [[*reversed(ring(z, -0.0006))] for z in rows], caps=False, angle=35); base = np_mesh("base", ring(0.0002), [tuple(range(14))[::-1]], [(0, 0)] * 14, None, normals=False); P += [k.c(skin, "teal"), k.c(inner, "kraft"), k.c(base, "teal")]
    rim = hl.tube("rim", ring(H), 0.0007, mat=None, n=4, closed=True); P.append(k.c(rim, "teal"))
    for s, lean, up in ((-1, -0.030, 0.074), (1, 0.066, 0.034)):                                               # rope handles through two eyelets each
        y = s * (D / 2 - 0.010 + (0.012 if s > 0 else 0)); y = -D / 2 + 0.0095 if s < 0 else D / 2 - 0.0085; z = H - 0.028 + GAP; o_ = s * 0.0022; path = [(-0.052, y - s * 0.004, z), (-0.052, y + o_, z + 0.004), (-0.054, y + o_ + lean * 0.35, z + 0.028 + up * 0.45), (-0.030, y + o_ + lean * 0.85, z + 0.028 + up * 0.92), (0.002, y + o_ + lean, z + 0.028 + up), (0.034, y + o_ + lean * 0.85, z + 0.028 + up * 0.90), (0.055, y + o_ + lean * 0.35, z + 0.028 + up * 0.42), (0.052, y + o_, z + 0.004), (0.052, y - s * 0.004, z)]; P.append(k.c(hl.tube("rope", hl.catmull(path, 4), 0.0022, mat=None, n=6), "ivory"))
    mitt = softbox("mitt", (0.215, 0.070, 0.235), 0.032, 0.040, 2, lambda p: np.stack([p[:, 0] * (1 - 0.16 * np.clip(p[:, 2] / 0.12, 0, 1)), p[:, 1] + 0.012 * np.sin(p[:, 0] * 18), p[:, 2] + 0.016 * np.cos(p[:, 0] * 58) * np.clip(p[:, 2] / 0.10, 0, 1) + 0.03 * p[:, 0]], 1), None, None, (0.004, 0.006, GAP + 0.146), (4, 5, 0)); P.append(k.scrap(bake(mitt), "leather", 0.10))          # crown of a youth mitt, four fingers and the thumb as waves along its upper edge: more of it is never seen
    for i, (x, y, w, h, yaw, tl, c) in enumerate(((-0.070, -0.014, 0.17, 0.135, 12, -16, "white"), (0.052, -0.020, 0.19, 0.120, -20, -10, "white"), (-0.012, 0.030, 0.21, 0.150, 5, 13, "blush"), (0.086, 0.022, 0.13, 0.110, 48, 9, "white"))):          # tissue: sheets pinched below and open above
        n, m = 11, 7; G = np.zeros((m, n, 3)); q = r.uniform(0, 9)
        for j in range(m):
            v = j / (m - 1)
            for a in range(n): u = a / (n - 1) * 2 - 1; wide = w / 2 * (0.34 + 0.66 * v ** 0.8); G[j, a] = u * wide, 0.030 * (0.25 + 0.75 * v) * math.sin(u * 5.3 + q + 1.6 * v) + 0.007 * math.sin(u * 13 + 4 * v + q), h * v - 0.022 * v * abs(math.sin(u * 2.7 + q)) - 0.014 * v * u * u
        o = bake(sheet("tissue", G, t=0.00025, angle=75)); o.data.transform(Matrix.Translation((x, y, GAP + H - 0.090)) @ Matrix.Rotation(RAD(yaw), 4, "Z") @ Matrix.Rotation(RAD(-tl), 4, "X")); q3 = coords(o); up = np.maximum(0, q3[:, 2] - H) * 1.3; q3[:, 1] = np.clip(q3[:, 1], -D / 2 + 0.016 - up, D / 2 - 0.015 + up); q3[:, 0] = np.clip(q3[:, 0], -W / 2 + 0.030 - up, W / 2 - 0.030 + up); set_coords(o, q3); P.append(k.c(o, c))          # below the rim it stays inside
    tag = sheet("tag", [[(x, 0.0008 * math.sin(3 * x), z) for x in (-0.018, 0, 0.018)] for z in (0, 0.024, 0.048)], t=0.0004); bake(tag); tag.data.transform(Matrix.Translation((-0.058, -D / 2 - 0.0105, GAP + H - 0.098)) @ Matrix.Rotation(RAD(9), 4, "Y") @ Matrix.Rotation(RAD(-4), 4, "X")); P.append(k.c(tag, "ivory")); P.append(k.c(hl.tube("string", [(-0.050, -D / 2 - 0.0105, GAP + H - 0.052), (-0.052, -D / 2 - 0.007, GAP + H - 0.030), (-0.0525, -D / 2 + 0.004, GAP + H - 0.018)], 0.0006, mat=None, n=5), "string"))
    o = hl.join(P, "gift bag"); join_at([o], "gift bag", root); t = 0.006; k.cols(root, ((W - 0.01, D, 0.24), (0, 0, GAP + 0.12)), ((W - 0.03, t, 0.078), (0, -D / 2 + 0.004, GAP + 0.279)), ((W - 0.03, t, 0.078), (0, D / 2 - 0.004, GAP + 0.279)), ((0.20, 0.07, 0.09), (0, 0, GAP + H + 0.005))); return k.prop(root, 0.46, "paper", "gift bag", "compound")

KINDS = {"crown": crown, "card": card, "jewel": jewel, "gift_bag": gift_bag}
def build(ctx, seed=0, kind="crown", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("lb_" + kind), **p)
