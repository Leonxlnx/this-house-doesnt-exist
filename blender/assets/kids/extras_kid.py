"""What else an eight year old keeps (Theo's room, cook/FAMILY.md f2_kid). Written blind on 25 Dec by the second reader of topic kid. kind:
peg (n 0..5, side: wooden peg person, 35 to 38 mm, fits into the open wagon), tree (n 0 pine, 1 round, 2 small pine, side), station (folded paper sign STASHON), domino (n 0..5, lie: 24 x 48 x 7.5 mm),
castle (parcel box of Tamarack with cut battlements, gate with a drawbridge on strings, a flag on a straw), kite (0.60 x 0.70, tail with four bows), pennant (Comets, felt), medal (on its ribbon),
egg (half of an egg carton for six: EGG_Z and EGG_AT for what lies in it), wrapper (Pip & Tully, empty), cracker (n 2 = broken), bowl (plastic, BOWL_Z = its floor inside), bit (lost piece of a puzzle, n 0 grey back up, 1 picture up),
marble (n colour), binoculars (two paper rolls, tape, string), crown (paper, 8 on its front), balloon (two weeks old, limp), cone (pine cone), acorn, cap (crown cap, n colour, up = open side up), magnet (horseshoe), sword (wood).
Everything stands or lies on z = 0. kite, pennant and medal hang: origin = pin on the wall, front -Y (behaviour gadget_stuck). All plain colours and prints come from kid_atlas, so these things share one material."""
from kid_common import *
META = {"id": "extras_kid", "size": [0.34, 0.38, 0.35], "room": "f2_kid"}
EGG_P = 0.050; EGG_Z = 0.0016 + GAP; EGG_AT = [(x * EGG_P, y * EGG_P) for y in (-0.5, 0.5) for x in (-1, 0, 1)]; BOWL_Z = 0.0036 + GAP
HANG = {"collider": "compound", "behavior": ["gadget_stuck", "use_target"], "hang": [0, 0, 0]}
ALL = lambda n, c: np.ones(len(n), bool)

def lay(o, side, rot=(90, 0, 0)):
    """side: lies the way it fell, else it stands."""
    return center(rest(pose(o, rot))) if side else pose(o)

# ---------------------------------------------------------------- the village in the ring
def peg(ctx, k, root, n=0, side=False, **_):
    body, hat = (("pred", "pnavy"), ("porange", "pgreen"), ("pblue", "pyellow"), ("psage", "pred"), ("pyellow", "kbrown"), ("pwhite", "kblack"))[n % 6]; s = (1.10, 1.0, 1.04, 1.0, 1.08, 1.02)[n % 6]
    P = [k.c(hl.lathe("body", [(0, 0), (0.0086, 0), (0.0092, 0.0010), (0.0090, 0.0090), (0.0068, 0.0170), (0.0056, 0.0205), (0, 0.0212)], (0, 0, 0), None, None, 14), body), k.c(hl.sphere("head", 0.0070, (0, 0, 0.0262), None, None, 12), "kbeech"), k.c(hl.lathe("hat", [(0, 0.0268), (0.0074, 0.0268), (0.0074, 0.0281), (0.0060, 0.0317), (0.0034, 0.0341), (0, 0.0347)], (0, 0, 0), None, None, 14), hat)]
    P += [k.c(hl.cyl("eye", 0.0009, 0.0007, (q * 0.0024, -0.0062, 0.0258), None, None, 0, 6, axis="y"), "kblack") for q in (-1, 1)]
    o = bake(hl.join([bake(p) for p in P], "peg")); o.data.transform(Matrix.Scale(s, 4)); o.data.update(); return k.one(root, [lay(o, side)], "peg", 0.006, "wood", "peg person", rolls=side)

def tree_(ctx, k, root, n=0, side=False, **_):
    s = 0.74 if n == 2 else 1.0; P = [k.c(hl.cyl("foot", 0.0105, 0.0035, (0, 0, 0), None, None, 0.0006, 14), "kbeech"), k.c(hl.cyl("trunk", 0.0028, 0.0150, (0, 0, 0.0030), None, None, 0, 8), "kbrown")]
    if n == 1: P.append(k.c(hl.sphere("crown", 0.0155, (0, 0, 0.0315), None, None, 12), "pgreen"))
    else: P.append(k.c(hl.lathe("crown", [(0, 0.0120), (0.0150, 0.0120), (0.0152, 0.0136), (0.0068, 0.0290), (0.0115, 0.0290), (0.0117, 0.0304), (0.0048, 0.0440), (0.0082, 0.0440), (0.0084, 0.0452), (0, 0.0610)], (0, 0, 0), None, None, 12), "kgreen" if n else "psage"))
    o = bake(hl.join([bake(p) for p in P], "tree")); o.data.transform(Matrix.Scale(s, 4)); o.data.update(); return k.one(root, [lay(o, side)], "toy_tree", 0.009 * s ** 3, "wood", "wooden tree", rolls=side)

def station(ctx, k, root, **_):
    h, w, a = 0.038, 0.120, 22; dy, dz = h * math.sin(RAD(a)), h * math.cos(RAD(a)); prof = [(-dy, 0), (-dy * 0.5, dz * 0.5), (0, dz), (dy * 0.5, dz * 0.5), (dy, 0)]; x = np.linspace(-w / 2, w / 2, 5)
    o = sheet("sign", np.stack([np.stack([x, y + 0 * x, z + 0.0006 * np.cos(x * 40 + y * 60)], 1) for y, z in prof]), t=0.0004, angle=50); k.c(o, "kpaper"); k.pic(o, "station", "-y", rect=(-w / 2, w / 2, 0, dz), faces=lambda n, c: (n[:, 1] < -0.6) & (c[:, 1] < 0))
    return k.one(root, [o], "station_sign", 0.003, "paper", "station sign", cols=[((w, 0.0012, h), (0, s * dy / 2, dz / 2 + GAP), (s * a, 0, 0)) for s in (-1, 1)])

def domino(ctx, k, root, n=0, lie=False, **_):
    w, t, h = 0.024, 0.0075, 0.048; o = bake(hl.box("domino", (w, t, h), (0, 0, h / 2), None, None, 0.0012, 1)); k.both(o, "kblack", "dom_" + ("64", "55", "31", "26", "40", "12")[n % 6], "-y", rect=(-w / 2, w / 2, 0, h))
    if lie: center(pose(o, (-90, 0, 0)))                                                      # the points look up
    return k.one(root, [o], "domino", 0.0062, "wood", "domino", cols=[((w, h, t) if lie else (w, t, h), (0, 0, (t if lie else h) / 2 + GAP))], friction=0.3)

# ---------------------------------------------------------------- big home-made things
def castle(ctx, k, root, **_):
    """0.34 x 0.26, walls 4 mm, 0.235 to the gaps, merlons 24 to 30 mm, cut by a boy with kitchen scissors. The gate is 94 wide and 125 high, its door lies in front of it on the floor."""
    W, D, H, t = 0.340, 0.260, 0.235, 0.004; g, z0, up = 0.047, 0.082, 0.043; r = k.r; P = []; FR = -D / 2
    def crest(a, b, n):
        s = (b - a) / (2 * n - 1); Q = []
        for i in range(n):
            l = a + 2 * i * s; h = 0.028 + r.uniform(-0.004, 0.002); l0 = l + (r.uniform(-0.002, 0.002) if i else 0); l1 = l + s + (r.uniform(-0.002, 0.002) if i < n - 1 else 0)
            Q += ([(l0, H)] if i else []) + [(l0, H + h), (l1, H + h + r.uniform(-0.0015, 0.0015))] + ([(l1, H)] if i < n - 1 else [])
        return Q[::-1]
    arch = [(-g, 0)] + [(g * math.cos(a), z0 + up * math.sin(a)) for a in np.linspace(math.pi, 0, 9)] + [(g, 0)]
    o = hl.extrude("front", [(-W / 2, 0)] + arch + [(W / 2, 0)] + crest(-W / 2, W / 2, 5), t, (0, FR + t, 0), None, None, 0, 1, plane="xz"); k.c(o, "kboard"); P.append(k.pic(o, "castle_f", "-y", rect=(-0.170, 0.170, 0, 0.270)))
    o = hl.extrude("back", [(-W / 2, 0), (W / 2, 0)] + crest(-W / 2, W / 2, 5), t, (0, D / 2, 0), None, None, 0, 1, plane="xz"); k.c(o, "kboard"); P.append(k.pic(o, "castle_s", "y", rect=(-0.170, 0.170, 0, 0.270)))
    d = D - 2 * t
    for s in (-1, 1): o = hl.extrude("side", [(-d / 2, 0), (d / 2, 0)] + crest(-d / 2, d / 2, 4), t, (-W / 2 if s < 0 else W / 2 - t, 0, 0), None, None, 0, 1, plane="yz"); k.c(o, "kboard"); P.append(k.pic(o, "castle_s", "x" if s > 0 else "-x", rect=(-0.130, 0.130, 0, 0.270)))
    P.append(k.c(hl.box("floor", (W - 2 * t, d, 0.003), (0, 0, 0.0015), None, None, 0, 1), "kboard")); L = 0.124; P.append(k.c(hl.box("door", (2 * g - 0.004, L + t + 0.001, t), (0, FR - L / 2 + (t + 0.001) / 2, t / 2), None, None, 0, 1), "kboard"))
    for s in (-1, 1): a, b = Vector((s * 0.038, FR - 0.112, 0.0045)), Vector((s * 0.030, FR + 0.001, 0.117)); m = (a + b) / 2 - Vector((0, 0, 0.012)); P.append(k.c(hl.tube("string", [tuple(a), tuple(a.lerp(m, 0.5)), tuple(m), tuple(m.lerp(b, 0.5) - Vector((0, 0, 0.003))), tuple(b)], 0.0008, n=5), "kcream"))
    x, y = W / 2 - t - 0.0024, FR + t + 0.0024; P.append(k.c(hl.tube("straw", [(x, y, 0.120), (x, y, 0.240), (x + 0.004, y - 0.003, 0.345)], 0.0024, n=8), "kwhite")); P.append(k.c(hl.box("tape", (0.0006, 0.030, 0.018), (W / 2 - t - 0.0050, y + 0.006, 0.170), None, None, 0, 1, (12, 0, 0)), "ktape"))
    P.append(k.c(hl.extrude("flag", [(0, 0), (0, 0.046), (-0.074, 0.020)], 0.0005, (x + 0.003, y - 0.0015, 0.294), None, None, 0, 1, (0, 0, 24), plane="xz"), "sorange"))
    q = W / 2 - g; C = [((W, D, 0.004), (0, 0, 0.002 + GAP)), ((2 * g, t, H - z0 - up), (0, FR + t / 2, (H + z0 + up) / 2)), ((W, t, H + 0.012), (0, D / 2 - t / 2, (H + 0.012) / 2)), ((2 * g - 0.004, L, 0.004), (0, FR - L / 2, 0.002 + GAP))] + [((q, t, H + 0.012), (s * (g + q / 2), FR + t / 2, (H + 0.012) / 2)) for s in (-1, 1)] + [((t, D, H + 0.012), (s * (W - t) / 2, 0, (H + 0.012) / 2)) for s in (-1, 1)]
    return k.one(root, P, "box_castle", 0.26, "cardboard", "castle", cols=C, friction=0.5)

def _pin(k, x=0.0, z=0.0, c="kred"): return k.c(hl.cyl("pin", 0.0046, 0.0120, (x, -0.0004, z), None, None, 0.0012, 10, axis="y"), c)
def _hung(ctx, k, root, P, name, mass, mat, cols, up, dist=0.6):
    join_at([bake(p) for p in P], name, root); k.cols(root, *cols); ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "name": name, **HANG, "grip": {"rot": [-8, 0, 0], "dist": dist, "right": 0.02, "up": up, "upright": True}}); return root

def kite(ctx, k, root, **_):
    """Two sticks behind a cloth of four fields. Pin through its upper tip."""
    A, L, V = 0.300, 0.700, 0.300; v = np.concatenate([np.linspace(0, V, 4), np.linspace(V, 1, 8)[1:]]); u = np.linspace(-1, 1, 9); w = np.maximum(np.where(v < V, v / V, (1 - v) / (1 - V)), 0.012) * A
    g = np.stack([np.stack([u * ww, -0.0134 + 0.0050 * (4 * np.abs(u) * (1 - np.abs(u))) * min(1, ww / 0.15), 0 * u - L * q], 1) for q, ww in zip(v, w)]); o = sheet("sail", g, t=0.0004, angle=60); k.c(o, "korange"); P = [k.c(o, "kgreen", faces=lambda n, c: (c[:, 0] > 0) != (c[:, 2] > -L * V))]
    P += [k.c(hl.tube("spine", [(0, -0.0045, -0.004), (0, -0.0045, -L * 0.5), (0, -0.0045, -L + 0.004)], 0.0030, n=8), "kbeech"), k.c(hl.tube("spar", [(-A + 0.004, -0.0095, -L * V), (0, -0.0095, -L * V), (A - 0.004, -0.0095, -L * V)], 0.0026, n=8), "kbeech"), _pin(k, 0, -0.012)]
    q = np.linspace(0, 1, 9); tail = [(0.030 * math.sin(a * 5.2), -0.0065, -L + 0.006 - 0.330 * a) for a in q]; P.append(k.c(hl.tube("tail", tail, 0.0011, n=5), "kwhite"))
    for i, (j, c) in enumerate(((2, "kyellow"), (4, "kblue"), (6, "korange"), (8, "kpink"))): P.append(k.c(hl.extrude("bow", [(-0.026, -0.011), (0, -0.0024), (0.026, -0.010), (0.024, 0.011), (0, 0.0024), (-0.025, 0.009)], 0.0008, (tail[j][0], -0.0060, tail[j][2]), None, None, 0, 1, (0, (14, -22, 6, 31)[i], 0), plane="xz"), c))
    return _hung(ctx, k, root, P, "kite", 0.085, "fabric", [((0.10, 0.006, 0.62), (0, -0.010, -0.33)), ((0.46, 0.006, 0.13), (0, -0.010, -0.22)), ((0.26, 0.006, 0.30), (0, -0.010, -0.29))], 0.16, 0.7)

def pennant(ctx, k, root, **_):
    W, H, X = 0.460, 0.100, 0.150; x = np.linspace(0, W, 9); b = H * (1 - x / W) + 0.002; g = np.stack([np.stack([x - X, -0.0050 - 0.0060 * np.sin(x * 11) ** 2 * (x / W), b * s - H], 1) for s in (-1, 0, 1)]); o = sheet("felt", g, t=0.0016, angle=60); k.c(o, "pnavy"); k.pic(o, "pennant", "-y", rect=(-X, W - X, -2 * H, 0), faces=lambda n, c: n[:, 1] < -0.5)
    return _hung(ctx, k, root, [o, _pin(k, -X + 0.012, -0.012, "kwhite"), _pin(k, -X + 0.012, -2 * H + 0.014, "kyellow"), _pin(k, W - X - 0.022, -H, "kwhite")], "pennant", 0.030, "fabric", [((0.24, 0.004, 0.120), (-0.030, -0.004, -H)), ((0.44, 0.004, 0.045), (0.070, -0.004, -H))], 0.04, 0.5)

def medal(ctx, k, root, **_):
    P = []; L = 0.300
    for s, y in ((-1, -0.0012), (1, -0.0024)): c, n = math.cos(RAD(2.2)), math.sin(RAD(2.2)); m = (s * n * L / 2, -c * L / 2 + 0.006); P.append(k.c(hl.box("ribbon", (0.0180, 0.0008, L), (m[0], y, m[1]), None, None, 0, 1, (0, -s * 2.2, 0)), "pnavy")); P.append(k.c(hl.box("stripe", (0.0050, 0.0004, L - 0.002), (m[0], y - 0.0005, m[1]), None, None, 0, 1, (0, -s * 2.2, 0)), "kwhite"))
    z = -L - 0.018; d = hl.cyl("disc", 0.0250, 0.0030, (0, -0.0008, z), None, None, 0.0006, 26, axis="y"); k.c(d, "kgold"); P += [k.pic(d, "medal", "-y", rect=(-0.025, 0.025, z - 0.025, z + 0.025)), _pin(k, 0, -0.002, "kwhite")]; return _hung(ctx, k, root, P, "medal", 0.032, "metal", [((0.030, 0.003, L), (0, -0.0025, -L / 2)), ((0.044, 0.004, 0.044), (0, -0.0025, z))], 0.12, 0.42)

# ---------------------------------------------------------------- collections
def egg(ctx, k, root, **_):
    """Six cups, 50 mm apart, 34 deep, walls 1.6 of grey pulp. Cut off its lid."""
    s = EGG_P / 6; x, y = np.arange(-9, 10) * s, np.arange(-6, 7) * s; X, Y = np.meshgrid(x, y); r = np.min([np.hypot(X - a, Y - b) for a, b in EGG_AT], axis=0); q = np.clip((r - 0.0115) / 0.0130, 0, 1); q = q * q * (3 - 2 * q); Z = 0.0016 + 0.034 * q * (1 - 0.10 * (np.abs(Y) < s * 0.5))
    e = (np.abs(X) > x[-1] - 1e-6) | (np.abs(Y) > y[-1] - 1e-6); Z = np.where(e, 0.0060 + 0.0012 * np.sin(X * 90 + Y * 70), Z); X = X + np.sign(X) * 0.003 * (np.abs(X) > x[-1] - 1e-6); Y = Y + np.sign(Y) * 0.003 * (np.abs(Y) > y[-1] - 1e-6)
    o = k.c(sheet("carton", np.stack([X, Y, Z], 2), t=0.0016, side=-1, angle=50), "kgrey"); w = 0.0022; h = 0.031; C = [((0.146, 0.096, 0.0016), (0, 0, 0.0008 + GAP))] + [((w, 0.102, h), (a, 0, h / 2 + 0.002)) for a in (-0.076, -0.025, 0.025, 0.076)] + [((0.152, w, h - (0.004 if b == 0 else 0)), (0, b, h / 2 + 0.002)) for b in (-0.051, 0, 0.051)]
    return k.one(root, [o], "egg_carton", 0.014, "cardboard", "egg carton", cols=C)

def cone(ctx, k, root, **_):
    n, m = 24, 11; th = np.arange(n) / n * 2 * math.pi; R = []
    for j in range(m): q = j / (m - 1); rad = 0.0190 * math.sin(math.pi * (0.10 + 0.86 * q)) ** 0.7; R.append(np.stack([rad * (0.84 + 0.30 * np.abs(np.sin(4 * th + (j % 2) * math.pi / 4))) * np.cos(th), rad * (0.84 + 0.30 * np.abs(np.sin(4 * th + (j % 2) * math.pi / 4))) * np.sin(th), 0 * th + 0.046 * q + (0.0025 if j % 2 else 0)], 1))
    o = k.scrap(loft("cone", R, angle=30), "bark", 0.050); return k.one(root, [lay(o, True)], "pine_cone", 0.007, "wood", "pine cone", rolls=True)

def acorn(ctx, k, root, **_):
    P = [k.c(hl.lathe("nut", [(0, 0), (0.0012, 0.0006), (0.0055, 0.0050), (0.0072, 0.0125), (0.0066, 0.0175), (0, 0.0178)], (0, 0, 0), None, None, 12), "kbrown"), k.scrap(hl.lathe("cup", [(0, 0.0165), (0.0082, 0.0165), (0.0084, 0.0185), (0.0068, 0.0225), (0.0030, 0.0245), (0.0010, 0.0250), (0.0009, 0.0285), (0, 0.0287)], (0, 0, 0), None, None, 12), "bark", 0.050)]
    return k.one(root, [lay(bake(hl.join([bake(p) for p in P], "acorn")), True)], "acorn", 0.0024, "wood", "acorn", rolls=True)

def cap(ctx, k, root, n=0, up=False, **_):
    m = 28; th = np.arange(m) / m * 2 * math.pi; z = np.where(np.arange(m) % 2, 1.0, 0.0); ring = lambda r, h, a=0.0: np.stack([(r + a * z) * np.cos(th), (r + a * z) * np.sin(th), 0 * th + h], 1)
    o = loft("cap", [ring(0.0122, 0.0060), ring(0.0138, 0.0051), ring(0.0156, 0.0, 0.0009), ring(0.0147, 0.0004, 0.0009), ring(0.0120, 0.0046)], angle=40); k.c(o, "ksteel"); k.c(o, ("kred", "kgold", "kgreen", "kblue")[n % 4], faces=lambda q, c: (q[:, 2] > 0.2) & (c[:, 2] > 0.0020)); return k.one(root, [pose(o, (180, 0, 0) if up else (0, 0, 0))], "bottle_cap", 0.0022, "metal", "bottle cap")

def marble(ctx, k, root, n=0, **_): return k.one(root, [k.c(hl.sphere("marble", 0.0079, (0, 0, 0.0079), None, None, 12), ("kgreen", "kblue", "kwhite", "kteal", "kred", "kyellow")[n % 6])], "marble", 0.0052, "glass", "marble", collider="sphere", rolls=True, restitution=0.4, com=[0, 0, 0.0079 + GAP])

def bit(ctx, k, root, n=0, **_):
    r = 0.0042; arc = lambda cx, a0, a1: [(cx + r * math.cos(RAD(a)), r * math.sin(RAD(a))) for a in np.linspace(a0, a1, 7)]; pts = [(-0.0110, -0.0095), (0.0110, -0.0095), (0.0110, -0.0032)] + arc(0.0142, -130, 130) + [(0.0110, 0.0032), (0.0110, 0.0095), (-0.0110, 0.0095), (-0.0110, 0.0032)] + arc(-0.0078, 130, -130) + [(-0.0110, -0.0032)]
    o = hl.extrude("bit", [(float(a), float(b)) for a, b in pts], 0.0019, (0, 0, 0), None, None, 0, 1); k.c(o, "kboard"); k.c(o, "ksky", faces=lambda q, c: q[:, 2] > 0.5 if n else q[:, 2] < -0.5); return k.one(root, [o], "puzzle_piece", 0.0006, "cardboard", "lost puzzle piece", cols=[((0.024, 0.019, 0.0019), (0.0010, 0, 0.00095 + GAP))])

# ---------------------------------------------------------------- food
def wrapper(ctx, k, root, **_):
    w, h = 0.110, 0.160; X, Y = np.meshgrid(np.linspace(-1, 1, 8), np.linspace(-1, 1, 10)); p = np.stack([X.ravel() * w / 2, Y.ravel() * h / 2, 0 * X.ravel() + k.seed], 1); Z = 0.0060 + 0.0075 * noise(p, 26, k.seed + 2).reshape(X.shape) + 0.010 * np.clip(Y - 0.55, 0, 1) ** 2 * (1 + X)
    o = sheet("wrapper", np.stack([X * w / 2 * (1 - 0.05 * np.abs(Y)), Y * h / 2, Z - Z.min()], 2), t=0.0003, angle=30); k.c(o, "kfoil"); k.pic(o, "wrapper", "z", rect=(-w / 2, w / 2, -h / 2, h / 2), faces=lambda n, c: n[:, 2] > 0.05); return k.one(root, [o], "wrapper", 0.0028, "paper", "empty cracker bag", cols=[((w * 0.9, h * 0.92, 0.0070), (0, 0, 0.0035 + GAP))])

def cracker(ctx, k, root, n=0, **_):
    a, t = 0.0125, 0.0042; o = hl.extrude("cracker", [(-a, -a), (a, -a), (a, 0.0015), (0.006, -0.0015), (0.001, 0.003), (-0.006, 0.0005), (-a, 0.004)], t, (0, 0, 0), None, None, 0.0008, 1) if n % 3 == 2 else hl.box("cracker", (2 * a, 2 * a, t), (0, 0, t / 2), None, None, 0.0012, 1); P = [k.c(o, "pyellow")]
    P.append(k.c(hl.cyl("hole", 0.0015, 0.0003, (0, -0.004 if n % 3 == 2 else 0, t - 0.0001), None, None, 0, 6), "porange")); return k.one(root, P, "cracker", 0.0022 if n % 3 < 2 else 0.0013, "food_hard", "cheese square")

def bowl(ctx, k, root, **_):
    o = k.c(hl.lathe("bowl", [(0, 0), (0.0340, 0), (0.0360, 0.0020), (0.0500, 0.0160), (0.0640, 0.0430), (0.0655, 0.0450), (0.0630, 0.0452), (0.0610, 0.0430), (0.0475, 0.0175), (0.0335, 0.0040), (0, 0.0036)], (0, 0, 0), None, None, 28), "kteal"); n = 10; w = 2 * 0.0560 * math.tan(math.pi / n); lean = math.degrees(math.atan2(0.0280, 0.0410))
    C = [((0.050, 0.050, 0.0036), (0, 0, 0.0018 + GAP)), ((0.050, 0.050, 0.0036), (0, 0, 0.0018 + GAP), (0, 0, 45))] + [((0.0026, w, 0.0495), (0.0500 * math.cos(a), 0.0500 * math.sin(a), 0.0236), (0, lean, math.degrees(a))) for a in (2 * math.pi * i / n for i in range(n))]; return k.one(root, [o], "bowl", 0.052, "plastic", "snack bowl", cols=C)

# ---------------------------------------------------------------- made with tape, and what is left of the birthday
def binoculars(ctx, k, root, **_):
    R, L, x0 = 0.0210, 0.102, 0.0212; P = []
    for s in (-1, 1): o = hl.lathe("roll", [(R, 0), (R, L), (R - 0.0014, L), (R - 0.0014, 0), (R, 0)], (0, 0, 0), None, None, 20); bake(o); o.data.transform(Matrix.Translation((s * x0, L / 2, R)) @ Matrix.Rotation(RAD(90), 4, "X")); o.data.update(); P.append(k.c(o, "kboard"))
    q = R + 0.0005; ring = [(x0 + q * math.cos(a), 0.012, R + q * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)] + [(-x0 + q * math.cos(a), 0.012, R + q * math.sin(a)) for a in np.linspace(math.pi / 2, 1.5 * math.pi, 9)]; P.append(k.c(hl.sweep("tape", ring, hl.rounded_rect(0.0006, 0.0200, 0.0001, 1), closed=True, up=(0, 1, 0)), "kblue"))
    y = L / 2 - 0.008; P.append(k.c(hl.tube("string", hl.catmull([(x0 + R - 0.0006, y, 0.0200), (0.0540, 0.062, 0.0060), (0.0600, 0.100, 0.0016), (0.0120, 0.138, 0.0016), (-0.0440, 0.112, 0.0016), (-0.0530, 0.066, 0.0060), (-x0 - R + 0.0006, y, 0.0200)], 3), 0.0010, n=5), "kcream"))
    return k.one(root, P, "roll_binoculars", 0.016, "cardboard", "binoculars", cols=[(b, (s * x0, 0, R + GAP)) for s in (-1, 1) for b in ((0.0420, L, 0.0180), (0.0180, L, 0.0420), (0.0320, L, 0.0320))], rolls=False)

def crown(ctx, k, root, **_):
    n = 48; i = np.arange(n + 1); a = i / n * 2 * math.pi - math.pi / 2; tip = 1 - np.abs((i % 4) / 2 - 1); A, B = 0.088, 0.079; row = lambda z, f: np.stack([(A + f) * np.cos(a), (B + f) * np.sin(a), z], 1); o = sheet("crown", np.stack([row(0 * a, 0.0), row(0.044 + 0.028 * tip * (1 + 0.06 * np.sin(i * 1.3)), 0.0035)]), t=0.0006, angle=50)
    k.c(o, "kgold"); k.wrap(o, "crown", 0.0, 0.075, faces=lambda q, c: q[:, 0] * c[:, 0] + q[:, 1] * c[:, 1] > 0); w = 2 * 0.0835 * math.tan(math.pi / 8); return k.one(root, [o], "paper_crown", 0.010, "paper", "paper crown", cols=[((0.0014, w, 0.050), (A * math.cos(q), B * math.sin(q), 0.025 + GAP), (0, 0, math.degrees(q))) for q in (2 * math.pi * j / 8 for j in range(8))])

def balloon(ctx, k, root, **_):
    o = bake(hl.lathe("balloon", [(0, 0), (0.0220, 0.0035), (0.0480, 0.0180), (0.0630, 0.0450), (0.0660, 0.0720), (0.0580, 0.1020), (0.0400, 0.1280), (0.0200, 0.1480), (0.0085, 0.1600), (0.0050, 0.1660), (0.0064, 0.1700), (0.0048, 0.1735), (0, 0.1738)], (0, 0, 0), None, None, 26)); c = coords(o); th = np.arctan2(c[:, 1], c[:, 0]); f = np.clip((c[:, 2] - 0.095) / 0.045, 0, 1) * np.clip((0.166 - c[:, 2]) / 0.01, 0, 1); q = 1 + 0.075 * f * np.sin(9 * th) + 0.012 * np.sin(3 * th + c[:, 2] * 40); c[:, 0] *= q; c[:, 1] *= q; set_coords(o, c)
    s = bake(hl.tube("thread", [(0.004, 0, 0.1655), (0.012, 0.004, 0.175), (0.010, 0.018, 0.192), (0.022, 0.024, 0.206)], 0.0009, n=5)); o = hl.join([k.c(o, "korange"), k.c(s, "kwhite")], "balloon"); pose(o, (97, 0, 0)); press(o, 0.0030); return k.one(root, [center(o)], "limp_balloon", 0.0042, "rubber", "balloon from the birthday", restitution=0.45, friction=0.5)

def magnet(ctx, k, root, **_):
    R = 0.0190; p = [(-R, -0.040), (-R, -0.029), (-R, -0.0285), (-R, 0)] + [(-R * math.cos(a), R * math.sin(a)) for a in np.linspace(0, math.pi, 9)[1:-1]] + [(R, 0), (R, -0.0285), (R, -0.029), (R, -0.040)]; o = hl.sweep("horseshoe", [(x, y, 0.0050) for x, y in p], hl.rounded_rect(0.0110, 0.0100, 0.0014, 1)); k.c(o, "kred"); k.c(o, "ksteel", faces=lambda n, c: c[:, 1] < -0.0288)
    return k.one(root, [o], "horseshoe_magnet", 0.046, "metal", "magnet", cols=[((0.0110, 0.050, 0.0100), (s * R, -0.015, 0.0050 + GAP)) for s in (-1, 1)] + [((0.036, 0.011, 0.0100), (0, R - 0.001, 0.0050 + GAP))])

def sword(ctx, k, root, **_):
    P = [k.c(hl.extrude("blade", [(-0.0160, 0), (0.0160, 0), (0.0155, 0.310), (0.0020, 0.352), (-0.0155, 0.306)], 0.0070, (0, 0, -0.0035), None, None, 0.0016, 1), "kbeech"), k.c(hl.box("guard", (0.112, 0.0200, 0.0130), (0, -0.0060, 0), None, None, 0.0022, 1, (0, 0, 1.6)), "kbeech"), k.c(hl.cyl("grip", 0.0095, 0.0980, (0, -0.0140, 0), None, None, 0.0010, 14, axis="y"), "kbeech"), k.c(hl.cyl("tape", 0.0102, 0.0600, (0, -0.0220, 0), None, None, 0.0006, 14, axis="y"), "kred"), k.c(hl.sphere("knob", 0.0135, (0, -0.1180, 0), None, None, 14), "kbeech")]
    o = rest(bake(hl.join([bake(p) for p in P], "sword"))); return k.one(root, [center(o)], "wooden_sword", 0.120, "wood", "wooden sword")

build = assembler({"peg": peg, "tree": tree_, "station": station, "domino": domino, "castle": castle, "kite": kite, "pennant": pennant, "medal": medal, "egg": egg, "wrapper": wrapper, "cracker": cracker, "bowl": bowl, "bit": bit, "marble": marble, "binoculars": binoculars, "crown": crown, "balloon": balloon, "cone": cone, "acorn": acorn, "cap": cap, "magnet": magnet, "sword": sword}, "extra_")
