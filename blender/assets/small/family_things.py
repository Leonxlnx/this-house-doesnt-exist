"""Things that only this family leaves lying about (lane D, dress_living; story in cook/FAMILY.md). kind:
button, dog_tag, maple (winged seed from the tree in front), leaf (n of the olive tree), thread (n: end of embroidery floss), popcorn (n loose, spread), popcorn_heap (r, h: the rest in the bowl),
strings (bracelet begun in three colours, taped down with washi: origin = edge of the table, +Y = onto the table, the ends hang over it), track (shape curve or straight, length), wagon (color), excavator (turn),
bridge (of bricks, two piers), battery_lid (of a controller), cardigan_sofa (over the back of the sofa), glove (batting glove of a child), clock (of Carol's mother, eight minutes slow). Everything stands or lies on z = 0."""
from small_home_common import *
META = {"id": "family_things", "size": [0.10, 0.10, 0.05], "room": "f1_living"}
FLOSS = ["crimson", "teal", "wheat", "lavender", "navy", "rose"]

def _lay(k, root, parts, name, mass, mat, collider="hull", slim=None, **more):
    o = hl.join(parts, name) if len(parts) > 1 else parts[0]; pose(o); join_at([o], name, root)
    if slim: k.cols(root, slim)
    return k.prop(root, mass, mat, more.pop("label", name.replace("_", " ")), "compound" if slim else collider, **more)

def button(ctx, k, root, **_):
    o = hl.lathe("button", [(0, 0), (0.0074, 0), (0.0084, 0.0008), (0.0084, 0.0020), (0.0074, 0.0026), (0.0060, 0.0019), (0, 0.0019)], n=22); P = [k.c(o, "navy")]
    P += [k.c(hl.cyl("hole", 0.00085, 0.0002, (x, y, 0.00185), n=8, bev=0), "black") for x in (-0.0016, 0.0016) for y in (-0.0016, 0.0016)]; return _lay(k, root, P, "button", 0.0009, "plastic", slim=((0.0150, 0.0150, 0.0024), (0, 0, 0.0017)))

def dog_tag(ctx, k, root, **_):
    P = [k.c(hl.cyl("tag", 0.0145, 0.0015, (0, 0, 0), n=30, bev=0.0004), "blue"), k.c(hl.text("t", "BISCUIT", 0.0052, 0.00022, (0, -0.0022, 0.0015), rot=(0, 0, 0)), "silver")]
    a = [2 * math.pi * i / 18 for i in range(18)]; P.append(k.c(hl.tube("ring", [(0.0062 * math.cos(q), 0.0160 + 0.0062 * math.sin(q), 0.0009 + 0.0009 * (1 + math.sin(-q))) for q in a], 0.0006, n=6, closed=True), "silver")); return _lay(k, root, P, "tag", 0.0055, "metal_thin", label="Biscuit's spare tag", slim=((0.0270, 0.0340, 0.0018), (0, 0.003, 0.0014)))

def maple(ctx, k, root, **_):
    P = []; open_ = 62 + 9 * math.sin(k.seed * 2.1)
    for s in (-1, 1):
        n = 9; t = np.linspace(0, 1, n); L = 0.031 + 0.002 * s; w0 = 0.0016 + 0.0052 * np.sin(np.pi * np.clip(t * 0.86 + 0.07, 0, 1)) ** 0.8; g = np.zeros((n, 4, 3)); y = 0.004 + t * L; mid = 0.0035 * t ** 2
        for i, u in enumerate((-1, -0.35, 0.35, 1)): g[:, i, 0] = mid + w0 * u * (0.85 if u < 0 else 1.1); g[:, i, 1] = y; g[:, i, 2] = 0.0007 + 0.0020 * t ** 2 * (1.3 + s) + 0.0005 * np.sin(t * 19 + i) + (u > 0.9) * 0.0004
        w = sheet("wing", g, t=0.00025); seed = blob("seed", 0.0032, (0, 0.0040, 0.0016), 9, (0.85, 1.35, 0.46)); q = hl.join([k.c(w, "leafdry"), k.c(seed, "brown")], "half"); bake(q); q.data.transform(Matrix.Rotation(RAD(s * open_), 4, "Z")); P.append(q)
    return _lay(k, root, P, "maple_seed", 0.0003, "paper", slim=((0.050, 0.020, 0.0022), (0, 0.012, 0.0016)))

def _leaf(k, L, seed):
    n = 9; t = np.linspace(0, 1, n); w = 0.0068 * np.sin(np.pi * np.clip(t, 0.02, 0.985)) ** 0.75; r = random.Random(seed); bow, curl, tw = r.uniform(0.002, 0.007), r.uniform(-0.006, 0.006), r.uniform(-0.6, 0.6); g = np.zeros((n, 3, 3))
    for i, u in enumerate((-1, 0, 1)): a = tw * (t - 0.5); g[:, i, 0] = u * w * np.cos(a) + curl * (t - 0.5) ** 2 * 4; g[:, i, 1] = (t - 0.5) * L; g[:, i, 2] = 0.0008 + bow * (1 - 4 * (t - 0.5) ** 2) * (1 if seed % 2 else 0.4) + abs(u) * 0.0011 + u * w * np.sin(a)
    o = sheet("leaf", g, t=0.0004); k.c(o, "sage"); k.c(o, "forest", lambda n, c: n[:, 2] > 0.2)
    if seed % 3 == 0: k.c(o, "leafdry")
    s = k.c(hl.tube("stem", [(0, -L / 2 - 0.0045, 0.0008), (0, -L / 2 + 0.004, 0.0012)], 0.0006, n=5), "leafdry"); return hl.join([o, s], "leaf")

def leaf(ctx, k, root, **_): L = 0.052 + 0.010 * math.sin(k.seed * 1.3); return _lay(k, root, [_leaf(k, L, k.seed)], "leaf", 0.0004, "paper", label="olive leaf", slim=((0.0110, L * 0.86, 0.0030), (0, 0, 0.0020)))

def thread(ctx, k, root, color=None, **_):
    r = k.r; a = r.uniform(0, 6.28); p = [(0.0, 0.0)]
    for i in range(9): a += r.uniform(-0.75, 0.75); q = r.uniform(0.0055, 0.0095); p.append((p[-1][0] + q * math.cos(a), p[-1][1] + q * math.sin(a)))
    p = np.array(p) - np.mean(p, 0); c = np.cov(p.T); w, v = np.linalg.eigh(c); p = p @ v[:, ::-1]; pts = hl.catmull([(x, y, 0.0009 + 0.0009 * (i % 3 == 1)) for i, (x, y) in enumerate(p)], 3); o = hl.tube("thread", pts, 0.0007, n=5); k.c(o, FLOSS[(k.seed if color is None else color) % 6]); s = np.ptp(np.array(pts), axis=0)
    return _lay(k, root, [o], "thread", 0.0004, "fabric", label="string end", slim=((max(s[0], 0.012), max(s[1] * 0.7, 0.006), 0.0018), (0, 0, 0.0014)))

def _kernel(k, r, scale=1.0, n=8):
    P = [k.c(blob("k", 0.0066, (0, 0, 0), n + 1, (1.05, 0.9, 0.85)), "ivory")]; m = r.choice((3, 4, 4))
    for i in range(m): a = 6.283 * i / m + r.uniform(-0.4, 0.4); e = r.uniform(-0.5, 0.9); q = r.uniform(0.0056, 0.0074); P.append(k.c(blob("l", q, (0.0068 * math.cos(a) * math.cos(e), 0.0068 * math.sin(a) * math.cos(e), 0.0058 * math.sin(e)), n, (1, 1, 0.9)), r.choice(("offwhite", "ivory", "offwhite", "cream"))))
    P.append(k.c(blob("hull", 0.0026, (0.001, 0.001, -0.0046), 6, (1.2, 1.0, 0.7)), "matchwood")); o = hl.smooth(bake(hl.join(P, "kernel")), 180); o.data.transform(Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(0, 6.28), 4, "X") @ Matrix.Scale(scale, 4)); return o

def popcorn(ctx, k, root, n=1, spread=0.05, **_):
    r = k.r; at = []
    if n == 1: o = _kernel(k, r, r.uniform(0.85, 1.1)); pose(o); join_at([o], "popcorn", root); return k.prop(root, 0.0005, "paper", "popcorn", "hull", friction=0.8)
    for i in range(n):
        for _ in range(40):
            p = (r.uniform(-.5, .5) * spread, r.uniform(-.5, .5) * spread) if n > 1 else (0, 0)
            if all(math.dist(p, q) > 0.021 for q in at): break
        at.append(p); o = _kernel(k, r, r.uniform(0.85, 1.1)); pose(o); k.child(root, o, f"popcorn_{i}", 0.00012 * 4, "paper", (*p, 0), label="popcorn", friction=0.8)
    return root

def popcorn_heap(ctx, k, root, r=0.050, h=0.024, foot=0.030, n=26, **_):
    """The rest at the bottom of a bowl: one lump, loose kernels are laid on it by the layout. r = its radius at the top, foot = at the bottom."""
    R = k.r; P = []
    for i in range(n): t = (i + 0.5) / n; a = 2.39996 * i; q = math.sqrt(t) * r; z = 0.0065 + h * (0.55 + 0.45 * math.cos(q / r * 1.6)) * R.uniform(0.80, 1.0); z = max(z, 0.0065 + max(0, q - foot) * 0.55); o = _kernel(k, R, R.uniform(0.9, 1.12), 7); o.data.transform(Matrix.Translation((q * math.cos(a), q * math.sin(a), z))); P.append(o)
    for i in range(10): a = 2.39996 * i + 1; q = math.sqrt((i + 0.5) / 10) * foot; o = _kernel(k, R, 1.0, 6); o.data.transform(Matrix.Translation((q * math.cos(a), q * math.sin(a), 0.0062))); P.append(o)
    o = hl.smooth(hl.join(P, "heap"), 180); pose(o); join_at([o], "popcorn_heap", root); z = h * 0.74 + 0.010; k.cols(root, ((foot * 1.5, foot * 1.5, z), (0, 0, z / 2 + GAP)), ((r * 1.42, r * 1.42, z * 0.45), (0, 0, z * 0.72 + GAP))); return k.prop(root, 0.021, "paper", "popcorn", "compound", friction=0.9)

def strings(ctx, k, root, **_):
    P = []; r = k.r; cs = (0, 1, 2)
    y = np.linspace(0.118, 0.056, 34)                                                                     # the braid
    for i in range(3):
        a = 2 * math.pi * i / 3; w = np.arange(len(y)) * 0.86 + a; P.append(k.c(hl.tube("braid", [(0.0016 * math.sin(q), v, 0.0014 + 0.0007 * math.cos(2 * q)) for q, v in zip(w, y)], 0.0010, n=5), FLOSS[cs[i]]))
    for i in range(6):                                                                                    # two threads of every colour, they fall over the edge
        c = FLOSS[cs[i % 3]]; x = (i - 2.5) * 0.0062 + r.uniform(-0.003, 0.003); l = 0.120 + r.uniform(0, 0.085); q = r.uniform(-0.012, 0.012)
        p = [(0, 0.057, 0.0014), (x * 0.45, 0.040, 0.0012 + 0.0008 * (i % 2)), (x, 0.018, 0.0010), (x * 1.15, 0.001, 0.0008), (x * 1.2, -0.0075, -0.0045), (x * 1.2 + q * 0.3, -0.0105, -0.022), (x * 1.1 + q * 0.7, -0.0110, -0.022 - l * 0.45), (x * 1.0 + q, -0.0100, -0.022 - l)]; P.append(k.c(hl.tube("end", hl.catmull(p, 4), 0.0008, n=5), c))
        P.append(k.c(hl.tube("tail", hl.catmull([(0.0004 * i - 0.001, 0.118, 0.0014), (x * 0.4, 0.131, 0.0011), (x * 0.9 + 0.004, 0.141 + 0.004 * (i % 3), 0.0009)], 3), 0.0008, n=5), c))
    X = np.linspace(-0.027, 0.024, 18); g = np.array([[(x, 0.1195 + v + 0.0022 * math.sin(RAD(4)) * x * 8, 0.0004 + 0.0021 * math.exp(-(x / 0.0052) ** 2) + 0.0008 * (x > 0.0235)) for x in X] for v in (-0.0072, 0.0072)]); P.append(k.c(sheet("tape", g, t=0.00015), "mint"))
    o = hl.join(P, "strings"); bake(o); join_at([o], "strings", root); k.cols(root, ((0.040, 0.082, 0.0024), (0, 0.090, 0.0017))); return ctx.hs(root, {"prop": True, "mass": 0.004, "mat": "fabric", "collider": "compound", "name": "bracelet, just begun"})

def _rail(k, C, T, name):
    """Wooden rail along centre line C with side vectors T: 40 mm wide, 12 mm high, two grooves."""
    pr = [(-0.0200, 0.0012), (-0.0200, 0.0108), (-0.0190, 0.0118), (-0.0160, 0.0118), (-0.0160, 0.0088), (-0.0095, 0.0088), (-0.0095, 0.0118), (0.0095, 0.0118), (0.0095, 0.0088), (0.0160, 0.0088), (0.0160, 0.0118), (0.0190, 0.0118), (0.0200, 0.0108), (0.0200, 0.0012), (0.0188, 0), (-0.0188, 0)]
    return loft(name, [[(c[0] + t[0] * x, c[1] + t[1] * x, z) for x, z in pr] for c, t in zip(C, T)], angle=35)

def track(ctx, k, root, shape="curve", length=0.144, r=0.182, arc=45, **_):
    """Peg at one end, a slot at the other, the origin in the middle of the piece."""
    e = 0.0165; P = []
    if shape == "curve":
        a = np.radians(np.linspace(-arc / 2, arc / 2, 15)); s0 = e / r; f = lambda q: ((r * math.cos(q) - r, r * math.sin(q)), (math.cos(q), math.sin(q))); a = np.concatenate([[a[0] + s0], a[a > a[0] + s0 * 1.2]]); st, en = f(math.radians(-arc / 2)), f(math.radians(arc / 2)); C, T = zip(*[f(q) for q in a])
    else: C, T = [(0, -length / 2 + e), (0, length / 2)], [(1, 0), (1, 0)]; st, en = ((0, -length / 2), (1, 0)), ((0, length / 2), (1, 0))
    P.append(_rail(k, C, T, "rail")); c0, t0 = st; d0 = (-t0[1], t0[0])                                       # the slot end: two cheeks, a throat of 6 mm, a round hole behind it
    at = lambda x, y: (c0[0] + t0[0] * x + d0[0] * y, c0[1] + t0[1] * x + d0[1] * y); yaw = math.degrees(math.atan2(t0[1], t0[0]))
    for s in (-1, 1): P.append(hl.box("cheek", (0.0122, e, 0.0106), (*at(s * 0.0137, e / 2), 0.0056), None, None, 0.0007, 1, (0, 0, yaw))); P.append(hl.box("lip", (0.0054, 0.0052, 0.0106), (*at(s * 0.0058, 0.0026), 0.0056), None, None, 0.0007, 1, (0, 0, yaw)))
    c1, t1 = en; d1 = (-t1[1], t1[0]); y1 = math.degrees(math.atan2(t1[1], t1[0])); q = lambda y: (c1[0] + d1[0] * y, c1[1] + d1[1] * y, 0.0058)
    P.append(hl.box("neck", (0.0046, 0.0090, 0.0092), q(0.0040), None, None, 0.0005, 1, (0, 0, y1))); P.append(hl.cyl("peg", 0.0056, 0.0092, (*q(0.0112)[:2], 0.0012), None, None, 0.0007, 16)); o = hl.join(P, "track"); k.c(o, "matchwood"); bake(o); join_at([o], "track", root)
    if shape == "curve":
        for i in range(3): m = math.radians(-arc / 2 + arc * (i + 0.5) / 3); p = f(m)[0]; ctx.col(root, (0.040, 2 * r * math.tan(math.radians(arc / 6)) * 1.02, 0.0118), (p[0], p[1], 0.0059 + GAP), (0, 0, math.degrees(m)))
    else: ctx.col(root, (0.040, length, 0.0118), (0, 0, 0.0059 + GAP))
    return k.prop(root, 0.048 if shape == "curve" else 0.31 * length, "wood", "train track", "compound", track={"z": 0.0093, "len": round(r * math.radians(arc), 5), "r": r, "arc": arc} if shape == "curve" else {"z": 0.0093, "len": length})

def wagon(ctx, k, root, color=None, **_):
    c = ["cargreen", "carred", "carblue"][(k.seed if color is None else color) % 3]; wr = 0.0088; L = 0.070; P = [k.c(softbox("bed", (0.0300, L, 0.0090), 0.0022, 0.03, 2, None, None, None, (0, 0, 0.0152)), c)]
    for s in (-1, 1):
        P.append(k.c(softbox("board", (0.0040, L - 0.004, 0.0120), 0.0014, 0.03, 1, None, None, None, (s * 0.0126, 0, 0.0250)), c)); P.append(k.c(softbox("end", (0.0240, 0.0040, 0.0120), 0.0014, 0.03, 1, None, None, None, (0, s * (L / 2 - 0.0045), 0.0250)), c))
        P.append(k.c(hl.cyl("magnet", 0.0042, 0.0046, (0, s * (L / 2 + 0.0008), 0.0150), None, None, 0.0006, 14, axis="y", origin="center"), "silver"))
        for y in (-0.0205, 0.0205): P += [k.c(hl.cyl("wheel", wr, 0.0062, (s * 0.0126, y, wr), None, None, 0.0012, 20, axis="x", origin="center"), "blackmatte"), k.c(hl.cyl("hub", 0.0032, 0.0072, (s * 0.0126, y, wr), None, None, 0.0006, 10, axis="x", origin="center"), "silver")]
    P += [k.c(hl.cyl("log", 0.0052, 0.052, (x, 0.001 * i, z), None, None, 0.0008, 12, axis="y", origin="center"), "matchwood") for i, (x, z) in enumerate(((-0.0053, 0.0250), (0.0053, 0.0252), (0.0004, 0.0340)))]
    o = hl.join(P, "wagon"); pose(o); join_at([o], "wagon", root); k.cols(root, ((0.0300, L, 0.0200), (0, 0, 0.0215)), ((0.014, 0.050, 0.012), (0, 0, 0.0335)), *[((0.0310, 0.0095, wr * 1.5), (0, y, wr * 0.75 + GAP)) for y in (-0.0205, 0.0205)]); return k.prop(root, 0.052, "wood", "train wagon", "compound", friction=0.12, rolls=True, com=[0, 0, 0.012])

def _stick(k, poly, place, col, d=0.00025, deep=0.0012):
    """A sticker: outline poly [(right, up), ...] counter clockwise as seen from outside, place(right, up, out) -> xyz. Its back lies inside the body, so nothing flickers."""
    n = len(poly); V = np.array([place(u, v, -deep) for u, v in poly] + [place(u, v, d) for u, v in poly], float); return k.c(np_mesh("sticker", V, [list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], angle=30), col)

def _rub(k, at, axis, length, w=0.0008, col="cream"):
    """Where the colour is rubbed pale along an edge."""
    return k.c(blob("rub", 1.0, at, 8, tuple(length / 2 if i == axis else w for i in range(3))), col)

def excavator(ctx, k, root, turn=28, **_):
    """Sand toy, 25 cm long, tracks along Y, the arm looks to -Y and is turned aside by `turn` degrees. The bucket rests on the ground."""
    y_, bk, ch = "caryellow", "blackmatte", "charcoal"; P = []; L, H = 0.122, 0.038
    for s in (-1, 1):
        x = s * 0.0410; P.append(k.c(softbox("track", (0.0230, L, H - 0.003), 0.0165, 0.02, 3, None, None, None, (x, 0, H / 2)), ch)); n = 26; st = L - H; per = 2 * st + math.pi * H
        for i in range(n):
            d = per * (i + 0.5) / n; R = H / 2 - 0.0008
            if d < st: q, z, a = -st / 2 + d, H - 0.0008, 0
            elif d < st + math.pi * H / 2: t = (d - st) / (H / 2); q, z, a = st / 2 + R * math.sin(t), H / 2 + R * math.cos(t), -math.degrees(t)
            elif d < 2 * st + math.pi * H / 2: q, z, a = st / 2 - (d - st - math.pi * H / 2), 0.0008, 180
            else: t = (d - 2 * st - math.pi * H / 2) / (H / 2); q, z, a = -st / 2 - R * math.sin(t), H / 2 - R * math.cos(t), 180 - math.degrees(t)
            P.append(k.c(hl.box("shoe", (0.0262, 0.0070, 0.0022), (x, q, z), None, None, 0, 1, (a, 0, 0)), bk))
        P += [k.c(hl.cyl("wheel", w, 0.0035, (x + s * 0.0118, q, z), None, None, 0.0008, 16, axis="x", origin="center"), y_) for q, w, z in ((-0.041, 0.0105, H / 2), (0.041, 0.0105, H / 2), (-0.0135, 0.0065, 0.0105), (0.0135, 0.0065, 0.0105))]
    P += [k.c(softbox("frame", (0.062, 0.074, 0.0150), 0.003, 0.03, 1, None, None, None, (0, 0, 0.0270)), bk), k.c(hl.cyl("ring", 0.0270, 0.0080, (0, 0, 0.0340), n=26, bev=0.0008), ch)]
    U = [k.c(softbox("deck", (0.0800, 0.1120, 0.0130), 0.0035, 0.03, 2, None, None, None, (0, 0.012, 0.0480)), y_), k.c(softbox("hood", (0.0740, 0.0520, 0.0340), 0.0080, 0.02, 2, None, None, None, (0, 0.038, 0.0700)), y_), k.c(softbox("weight", (0.0800, 0.0190, 0.0330), 0.0060, 0.02, 2, None, None, None, (0, 0.0690, 0.0600)), ch)]
    U += [k.c(softbox("cab", (0.0360, 0.0500, 0.0560), 0.0050, 0.02, 2, None, None, None, (-0.0205, -0.0150, 0.0800)), y_), k.c(softbox("roof", (0.0390, 0.0540, 0.0050), 0.0022, 0.03, 1, None, None, None, (-0.0205, -0.0150, 0.1085)), y_)]
    U += [k.c(hl.box("pane", (0.0008, 0.0360, 0.0320), (-0.0205 + s * 0.0179, -0.0150, 0.0855), None, None, 0.0003, 1), "glassdark") for s in (-1, 1)] + [k.c(hl.box("pane", (0.0270, 0.0008, 0.0340), (-0.0205, -0.0398, 0.0855), None, None, 0.0003, 1), "glassdark"), k.c(hl.cyl("pipe", 0.0032, 0.0170, (0.022, 0.050, 0.0850), n=12, bev=0.0006), ch)]
    U += [k.c(hl.box("slit", (0.0006, 0.0300, 0.0022), (s * 0.0371, 0.038, 0.066 + 0.0055 * i), None, None, 0, 1), ch) for s in (-1, 1) for i in range(3)]
    # four years in the sand: a number on the door with one corner gone, a striped warning label whose end is scraped off, pale edges
    yb, xc = 0.0785, -0.0385                                        # back of the counterweight, outside of the door
    for i, (lo, hi) in enumerate(((0, 1), (0, 1), (0, 1), (0, 1), (0, 0.62), (0.45, 0.80))): a = -0.0290 + 0.0100 * i; h = 0.0100; U.append(_stick(k, [(a + 0.0050 * lo, h * lo), (a + 0.0052 + 0.0050 * lo - (0.0012 if i > 3 else 0), h * lo + (0.0008 if i > 3 else 0)), (a + 0.0052 + 0.0050 * hi, h * hi), (a + 0.0050 * hi, h * hi - (0.0011 if i > 3 else 0))], lambda u, v, d: (-u, yb + d, 0.0550 + v), y_))
    door = lambda u, v, d: (xc - d, -0.0150 - u, 0.0565 + v)
    U.append(_stick(k, [(-0.0125, 0), (0.0125, 0), (0.0125, 0.0070), (0.0105, 0.0088), (0.0088, 0.0092), (0.0074, 0.0125), (-0.0125, 0.0125)], door, "offwhite"))
    U += [_stick(k, p, door, "charcoal", 0.00045) for p in ([(-0.0060, 0.0022), (-0.0038, 0.0022), (-0.0038, 0.0104), (-0.0060, 0.0104), (-0.0080, 0.0088), (-0.0060, 0.0086)], [(0.0002, 0.0022), (0.0026, 0.0022), (0.0062, 0.0086), (0.0062, 0.0104), (-0.0012, 0.0104), (-0.0012, 0.0084), (0.0036, 0.0084)])]
    U += [_rub(k, (sx * (0.0400 - 0.0014), y, 0.0545 - 0.0014), 1, q) for sx, y, q in ((-1, -0.034, 0.013), (-1, 0.030, 0.007), (1, -0.021, 0.018), (1, 0.052, 0.009))] + [_rub(k, (0.012, -0.0440 + 0.0014, 0.0545 - 0.0014), 0, 0.017), _rub(k, (-0.0205 - 0.0195 + 0.0010, -0.028, 0.1110 - 0.0010), 1, 0.015), _rub(k, (-0.0290, -0.0420 + 0.0010, 0.1110 - 0.0010), 0, 0.009), _rub(k, (0.0370 - 0.0027, 0.046, 0.0870 - 0.0027), 1, 0.012)]
    bx = 0.0190
    def arm(pts, w, hs, col): rings = []; p = np.array(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.stack([-d[:, 1], d[:, 0]], 1); return k.c(loft("arm", [[(bx - w / 2, *(q - u * h / 2)), (bx + w / 2, *(q - u * h / 2)), (bx + w / 2, *(q + u * h / 2)), (bx - w / 2, *(q + u * h / 2))] for q, u, h in zip(p, up, hs)], angle=40), col)
    U += [arm([(-0.036, 0.0560), (-0.056, 0.0960), (-0.084, 0.1270), (-0.122, 0.1420), (-0.150, 0.1430)], 0.0150, (0.0160, 0.0220, 0.0240, 0.0190, 0.0130), y_), arm([(-0.132, 0.1540), (-0.149, 0.1400), (-0.166, 0.1000), (-0.176, 0.0600)], 0.0125, (0.0100, 0.0190, 0.0160, 0.0110), y_)]
    U += [k.c(hl.tube("rod", [(bx, *a), (bx, *b)], 0.0024, n=8), "silver") for a, b in (((-0.050, 0.064), (-0.092, 0.112)), ((-0.088, 0.148), (-0.134, 0.160)), ((-0.139, 0.152), (-0.176, 0.082)))] + [k.c(hl.tube("ram", [(bx, *a), (bx, *b)], 0.0040, n=9), ch) for a, b in (((-0.050, 0.064), (-0.072, 0.0890)), ((-0.088, 0.148), (-0.114, 0.1548)), ((-0.139, 0.152), (-0.160, 0.1120)))]
    U += [k.c(hl.cyl("pin", 0.0036, 0.0185, (bx, *q), None, None, 0.0006, 10, axis="x", origin="center"), ch) for q in ((-0.038, 0.058), (-0.150, 0.143), (-0.176, 0.060))]
    t = np.radians(np.linspace(-62, 128, 11)); R = 0.0245; c = (-0.170, 0.0330); g = np.array([[(bx + x, c[0] - R * math.sin(q) * 1.02, c[1] - R * math.cos(q)) for q in t] for x in (-0.0210, 0.0210)]); U.append(k.c(sheet("bucket", g, t=0.0022, angle=50), ch))
    for s in (-1, 1): m = [(bx + s * 0.0205, c[0] - R * math.sin(q) * 1.02, c[1] - R * math.cos(q)) for q in t]; w = np_mesh("side", np.array([(x + e, y, z) for e in (-0.0010, 0.0010) for x, y, z in m]), [list(range(11))[::-1], list(range(11, 22))], angle=30); U.append(k.c(w, ch))
    U += [k.c(hl.box("tooth", (0.0055, 0.0085, 0.0024), (bx + x, c[0] - R * math.sin(t[0]) * 1.02 + 0.0010, c[1] - R * math.cos(t[0]) + 0.0010), None, None, 0.0004, 1, (-62, 0, 0)), "silver") for x in (-0.0165, -0.0055, 0.0055, 0.0165)]
    u = bake(hl.join(U, "upper")); u.data.transform(Matrix.Rotation(RAD(turn), 4, "Z")); o = hl.join([hl.join(P, "lower"), u], "excavator"); bake(o); z0 = coords(o)[:, 2].min(); o.data.transform(Matrix.Translation((0, 0, GAP - z0))); o.data.update(); join_at([o], "excavator", root)
    Rz = lambda x, y: (x * math.cos(RAD(turn)) - y * math.sin(RAD(turn)), x * math.sin(RAD(turn)) + y * math.cos(RAD(turn))); up = lambda s, x, y, z, a=0: ctx.col(root, s, (*Rz(x, y), z), (a, 0, turn))
    for s in (-1, 1): ctx.col(root, (0.0262, 0.092, H), (s * 0.0410, 0, H / 2 + GAP)); ctx.col(root, (0.0262, L, H * 0.5), (s * 0.0410, 0, H / 2 + GAP))
    up((0.080, 0.118, 0.034), 0, 0.017, 0.0560); up((0.074, 0.052, 0.018), 0, 0.038, 0.0790); up((0.038, 0.052, 0.050), -0.0205, -0.0150, 0.0860); up((0.015, 0.024, 0.090), bx, -0.0600, 0.0950, 38); up((0.015, 0.060, 0.022), bx, -0.1200, 0.1400, 6); up((0.0125, 0.017, 0.090), bx, -0.1630, 0.1030, -15); up((0.042, 0.046, 0.044), bx, -0.1700, 0.0310)
    return k.prop(root, 0.38, "plastic", "toy excavator", "compound", com=[0, 0, 0.040])

def bridge(ctx, k, root, **_):
    """Two piers of bricks and a deck of long ones, wide enough for a train underneath. One brick of the top row is missing."""
    from toys import BH as h, PITCH as p, brick
    r = k.r; P = []; cols = ("brickred", "brickyellow", "brickblue", "brickwhite", "brickgreen", "brickgrey", "brickorange")
    def put(nx, ny, x, y, row, c=None, studs=False, turn=False):
        o = brick(k, nx, ny, c or r.choice(cols), h, studs, False)
        if turn: o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
        o.data.transform(Matrix.Translation((x * p, y * p, GAP + row * h))); P.append(o)
    for s in (-1, 1):
        for row in range(7):
            if row % 2 == 0: put(4, 2, s * 6, -1, row); put(4, 2, s * 6, 1, row)
            else: put(4, 2, s * 6 - 1, 0, row, turn=True); put(4, 2, s * 6 + 1, 0, row, turn=True)
    for y in (-1, 1): put(8, 2, -4, y, 7, "brickgrey", True); put(8, 2, 4, y, 7, "brickgrey" if y < 0 else "brickblue", True)
    put(8, 2, 0, -1, 8, "brickred", True); put(4, 2, -2, 1, 8, "brickyellow", True); put(2, 2, 5, 1, 8, "brickwhite", True)
    o = hl.join(P, "bridge"); join_at([o], "bridge", root); k.cols(root, *[((4 * p, 4 * p, 7 * h), (s * 6 * p, 0, 3.5 * h + GAP)) for s in (-1, 1)], ((16 * p, 4 * p, h), (0, 0, 7.5 * h + GAP)), ((8 * p, 2 * p, h), (0, -p, 8.5 * h + GAP)), ((4 * p, 2 * p, h), (-2 * p, p, 8.5 * h + GAP)), ((2 * p, 2 * p, h), (5 * p, p, 8.5 * h + GAP)))
    return k.prop(root, 0.078, "plastic", "bridge of bricks", "compound")

def glove(ctx, k, root, **_):
    """Right hand, back up, fingers half curled the way it came off."""
    P = []; ell = lambda c, w, h, n=12: [(c[0] + w * math.cos(2 * math.pi * i / n), c[1], c[2] + h * math.sin(2 * math.pi * i / n)) for i in range(n)]
    palm = loft("palm", [ell(c, w, h) for c, w, h in (((0, -0.070, .0085), .027, .0070), ((0, -0.052, .0100), .0275, .0090), ((0, -0.028, .0110), .0320, .0105), ((-0.001, 0.000, .0115), .0365, .0108), ((-0.001, 0.016, .0110), .0350, .0095), ((-0.001, 0.021, .0105), .0330, .0070))]); P.append(k.c(palm, "navy"))
    for i, (x, L, a) in enumerate(((-0.0265, 0.044, 9), (-0.0095, 0.054, 3), (0.0085, 0.057, -2), (0.0255, 0.050, -8))):
        q = np.linspace(0, 1, 7); d = np.array([-math.sin(RAD(a)), math.cos(RAD(a))]); curl = 0.55 + 0.25 * math.sin(k.seed + i * 1.9); rings = []
        for t in q: w = 0.0086 * (1 if t < 0.8 else 0.78 if t < 0.95 else 0.34); y = t * L; z = 0.0105 + 0.006 * math.sin(math.pi * t) * curl - 0.0035 * t; rings.append([(x + d[0] * y + w * math.cos(2 * math.pi * j / 10), 0.012 + d[1] * y, z + 0.0068 * (w / 0.0086) * math.sin(2 * math.pi * j / 10)) for j in range(10)])
        P.append(k.c(loft("finger", rings), "navy" if i % 3 else "white"))
    th = [(0.030, -0.030, .0105, .0095), (0.041, -0.017, .0110, .0092), (0.050, -0.002, .0105, .0088), (0.054, 0.012, .0095, .0078), (0.0555, 0.019, .0090, .0035)]; P.append(k.c(loft("thumb", [[(x + w * math.cos(2 * math.pi * j / 10) * 0.9, y - w * math.cos(2 * math.pi * j / 10) * 0.45, z + 0.0070 * w / 0.0095 * math.sin(2 * math.pi * j / 10)) for j in range(10)] for x, y, z, w in th]), "white"))
    band = loft("band", [ell((0, y, .0092), .0284, .0088) for y in (-0.0705, -0.0560)]); P.append(k.c(band, "white")); P.append(k.c(softbox("strap", (0.030, 0.0120, 0.0022), 0.0009, 0.01, 1, None, None, None, (0.004, -0.0632, 0.0186), (2, 5, 6)), "carred"))
    o = hl.join(P, "glove"); c = coords(o) if not bake(o) else coords(o); c = c + 0.0012 * noise(c, 55, k.seed)[:, None]; set_coords(o, c); press(o, 0.0030); join_at([o], "glove", root); k.cols(root, ((0.070, 0.082, 0.0190), (0, -0.026, 0.0100)), ((0.072, 0.056, 0.0140), (0, 0.040, 0.0075)), ((0.022, 0.040, 0.0150), (0.049, -0.006, 0.0080))); return k.prop(root, 0.034, "fabric", "batting glove", "compound")

def clock(ctx, k, root, late=8, **_):
    """Walnut mantel clock with a round shoulder. Its hands sit `late` minutes behind on their arbors: the behaviour turns the arbors to the real time."""
    W, H, D = 0.204, 0.140, 0.058; wood = ctx.mat("walnut"); x = np.linspace(-0.0900, 0.0900, 41); sh = 0.030 + (H - 0.016 - 0.030) * np.exp(-(np.abs(x) / 0.0520) ** 2.6); top = [(float(a), float(b) + 0.014) for a, b in zip(x, sh)]; P = []
    P.append(hl.extrude("body", [(-0.0900, 0.014), (0.0900, 0.014)] + top[::-1], D - 0.010, (0, D / 2 - 0.004, 0), wood, None, 0.0030, 2, plane="xz")); P.append(hl.box("base", (W, D, 0.0150), (0, 0, 0.0095), wood, None, 0.0030, 2)); P += [k.c(hl.cyl("foot", 0.0070, 0.0025, (sx * 0.086, sy * 0.019, 0), n=14, bev=0.0004), "black") for sx in (-1, 1) for sy in (-1, 1)]
    R, cz = 0.0400, 0.0880; f = -(D / 2 - 0.006) - 0.0002; ax = lambda name, prof, **kw: bake(hl.lathe(name, prof, (0, f, cz), rot=(90, 0, 0), **kw)); brass = ctx.mat("metal_brass_aged")
    P.append(ax("bezel", [(R + 0.0050, -0.001), (R + 0.0050, 0.0014), (R + 0.0030, 0.0040), (R + 0.0004, 0.0046), (R - 0.0010, 0.0034), (R - 0.0016, 0.0010)], n=44, mat=brass)); d = ax("dial", [(R - 0.0008, 0.0012), (0, 0.0012)], n=36); aim(d, (0, -1, 0)); k.c(d, "ivory"); k.pic(d, "dial", "-y", rect=(-R, R, cz - R, cz + R), limit=0.2); P.append(d)
    o = bake(hl.join(P, "clock")); dz = GAP - coords(o)[:, 2].min(); pose(o); join_at([o], "clock", root)
    for n, (L, w, a, dy, back) in {"hour": (0.0200, 0.0032, 116, 0.0020, late / 2), "minute": (0.0300, 0.0022, 312, 0.0028, late * 6)}.items():
        e = hl.empty(n + "_hand", (0, f - dy, cz + dz), root, (0, a, 0)); m = np_mesh(n, np.array([(-w * 0.4, 0, -L * 0.16), (w * 0.4, 0, -L * 0.16), (w * 0.62, 0, L * 0.62), (0.0003, 0, L), (-0.0003, 0, L), (-w * 0.62, 0, L * 0.62)]), [[0, 1, 2, 3, 4, 5]], None, None, None, angle=30); k.c(m, "black"); m.data.transform(Matrix.Rotation(RAD(-back), 4, "Y")); join_at([m], n, e); ctx.hs(e, {"part": n})
    k.cols(root, ((W, D, 0.030), (0, 0, 0.0155)), ((0.150, D - 0.010, 0.040), (0, 0, 0.050)), ((0.108, D - 0.010, 0.066), (0, 0, 0.1020))); return k.prop(root, 0.92, "wood", "mantel clock", "compound", behavior="alarm_clock")

def battery_lid(ctx, k, root, **_):
    """Back of a controller, lies on its outside: one sees the ribs."""
    P = [k.c(softbox("lid", (0.0640, 0.0310, 0.0022), 0.0010, 0.01, 1, lambda p: p + np.stack([0 * p[:, 0], 0 * p[:, 0], 0.0022 * (p[:, 1] / 0.0155) ** 2], 1)), "charcoal"), k.c(hl.box("latch", (0.0100, 0.0050, 0.0016), (0, 0.0172, 0.0026), None, None, 0.0004, 1), "charcoal")]
    P += [k.c(hl.box("rib", (0.0008, 0.0230, 0.0014), (x, 0, 0.0016), None, None, 0, 1), "blackmatte") for x in (-0.022, 0, 0.022)] + [k.c(hl.box("hook", (0.0050, 0.0030, 0.0012), (x, -0.0165, 0.0026), None, None, 0.0003, 1), "charcoal") for x in (-0.024, 0.024)]
    return _lay(k, root, P, "battery_lid", 0.004, "plastic", label="battery cover", slim=((0.0620, 0.0300, 0.0030), (0, 0, 0.0020)))

def cardigan_sofa(ctx, k, root, edge=0.170, cloth_="shm_knit_grey", **_):
    """Cardigan over the back of a sofa: the inner half is pushed down between frame and cushions, so only the outer half and the edge touch anything. Origin = top of the frame, edge along X, the cushions are at -Y."""
    from garment_small_home_common import cloth, shape
    o = cloth(shape("cardigan_over"), "cardigan", ctx.mat(cloth_), 2700, 0.0032); c = coords(o); c[:, 1] += np.clip(c[:, 1] / 0.02, -1, 1) * (edge - 0.04) / 2; c[:, 2] += 0.0012; inner = c[:, 1] < -edge / 2 + 0.01
    c[:, 1] = np.where(inner, np.maximum(c[:, 1], -edge / 2 - 0.012), c[:, 1]); hung = np.clip((-0.012 - c[:, 2]) / 0.03, 0, 1) * (c[:, 1] > 0); d = edge / 2 + 0.020 - c[:, 1]; c[:, 1] += hung * np.where(d > -0.010, d + 0.010 * np.exp(-(np.maximum(d, -0.010) + 0.010) / 0.010), 0); set_coords(o, c); join_at([o], "cardigan", root); lo = c[:, 2].min(); k.cols(root, ((0.40, edge - 0.054, 0.012), (0, 0.024, 0.0065)), ((0.36, 0.020, -lo * 0.8), (0, edge / 2 + 0.034, lo * 0.4)))
    return ctx.hs(root, {"prop": True, "mass": 0.48, "mat": "fabric", "collider": "compound", "name": "cardigan", "com": [0, 0.02, 0], "friction": 1.0})

KINDS = {f.__name__: f for f in (button, dog_tag, maple, leaf, thread, popcorn, popcorn_heap, strings, battery_lid, track, wagon, excavator, bridge, glove, clock, battery_lid, cardigan_sofa)}
def build(ctx, seed=0, kind="button", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root(kind), **p)
