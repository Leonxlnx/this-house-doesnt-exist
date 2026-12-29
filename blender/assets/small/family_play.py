"""Theo's corner (lane D, dress_living). kind:
tub (color): soft plastic tub with two loop handles, lies on its side with the mouth to -Y, a little squashed by its own weight; hollow, things lie in it.
brick (nx, ny, color, low): one building brick, 8 mm pitch, stands on z = 0. stuck (n): bricks that still hold together.
engine: wooden locomotive for the track, runs along Y. track (shape curve or straight, dark): the rails of family_things in real beech, grooves worn by wheels.
petals: what fell off a dried bunch (n over spread), stays where it is."""
from small_home_common import *
META = {"id": "family_play", "size": [0.34, 0.27, 0.32], "room": "f1_living"}
BRICKS = ["brickred", "brickyellow", "brickblue", "brickgreen", "brickwhite", "brickgrey", "brickorange"]

def tub(ctx, k, root, color="teal", r0=0.122, r1=0.152, h=0.235, **_):
    t = 0.0032; N = 48; prof = [(0.0, 0.0), (r0 - 0.012, 0.0), (r0 - 0.003, 0.0025), (r0, 0.011), (r0 + (r1 - r0) * 0.5, h * 0.5), (r1 - 0.001, h - 0.014), (r1 + 0.0035, h - 0.010), (r1 + 0.0045, h - 0.004), (r1 + 0.0025, h), (r1 - t + 0.001, h - 0.0015), (r1 - t - 0.0005, h - 0.012), (r0 + (r1 - r0) * 0.5 - t, h * 0.5), (r0 - t - 0.001, 0.013), (r0 - 0.014, 0.0048), (0.0, 0.0046)]
    o = hl.lathe("tub", prof, n=N); P = [o]
    for s in (-1, 1):                                                                # loop handles grow out of the rim
        a = [(s * (r1 + 0.001 + 0.004 * math.sin(math.pi * q)), 0.052 * math.cos(math.pi * q), h - 0.006 + 0.052 * math.sin(math.pi * q) ** 0.75) for q in np.linspace(0, 1, 13)]; P.append(hl.tube("handle", a, 0.0062, n=9)); P += [hl.box("root", (0.0110, 0.0260, 0.0150), (s * (r1 + 0.0005), y, h - 0.0060), None, None, 0.0040, 2) for y in (-0.052, 0.052)]
    o = bake(hl.join(P, "tub")); k.c(o, color); a = math.degrees(math.atan2(r1 - r0, h - 0.02)); o.data.transform(Matrix.Rotation(RAD(90), 4, "X")); c = coords(o); y = -c[:, 1] / h                    # axis along -Y now, mouth at -Y; let it down onto its side
    c[:, 2] += (r0 + (r1 - r0) * np.clip(y, 0, 1)); q = np.clip(1 - c[:, 2] / 0.030, 0, 1); c[:, 2] = np.where(c[:, 2] < 0.030, 0.030 - (0.030 - c[:, 2]) * (1 - 0.45 * q), c[:, 2]); c[:, 2] = c[:, 2] * (0.955 - 0.03 * np.clip(y, 0, 1)); c[:, 0] *= 1.018 + 0.018 * np.clip(y, 0, 1); c[:, 2] -= c[:, 2].min(); set_coords(o, c); hl.smooth(o, 50); pose(o); c = coords(o); my = (c[:, 1].min() + c[:, 1].max()) / 2; c[:, 1] -= my; set_coords(o, c, False); join_at([o], "tub", root)
    zt = c[:, 2].max(); M = 14                                                       # walls of the collider: staves around the axis, each tilted like the wall, and the bottom
    for i in range(M):
        q = 2 * math.pi * (i + 0.5) / M; rm = (r0 + r1) / 2 - t * 0.5; cz = (zt - 0.006) / 2; low = math.cos(q) > 0.95; x, z = rm * 1.025 * math.sin(q), GAP + 0.0021 if low else cz - rm * 0.965 * math.cos(q); size = np.array([2 * r1 * math.tan(math.pi / M) * 1.03, h - 0.006, 0.0040]); S = Matrix.Identity(3) if low else Matrix.Rotation(-q, 3, "Y") @ Matrix.Rotation(RAD(-a), 3, "X")
        zz = (np.array([[u, v, w] for u in (-.5, .5) for v in (-.5, .5) for w in (-.5, .5)]) * size @ np.array(S).T)[:, 2]; z += max(0, GAP - z - zz.min()) - max(0, z + zz.max() - zt); e = S.to_euler(); ctx.col(root, tuple(size), (x, -my - h / 2, z), tuple(math.degrees(v) for v in e))
    ctx.col(root, (r0 * 1.55, 0.0045, r0 * 1.50), (0, -my - 0.003, r0 * 0.93)); return k.prop(root, 0.62, "plastic", "toy tub", "compound", friction=0.7)

def _brick(k, nx, ny, col, h, studs=True, hollow=True):
    from toys import brick as b
    return b(k, nx, ny, col, h, studs, hollow)

def brick(ctx, k, root, nx=4, ny=2, color="brickred", low=False, **_):
    from toys import BH
    h = BH / 3 if low else BH; o = _brick(k, nx, ny, color, h); pose(o); join_at([o], "brick", root); return k.prop(root, 0.0003 * nx * ny * (0.45 if low else 1), "plastic", "brick", "hull", friction=0.32, behavior=["use_target", "use_brick"])

def stuck(ctx, k, root, n=3, **_):
    from toys import BH as h, PITCH as p
    r = k.r; P = []; x = y = 0; C = []; pal = BRICKS[:]; r.shuffle(pal)
    for i in range(n):
        nx, ny = r.choice([(4, 2), (4, 2), (2, 2), (6, 2), (3, 2)]) if i == 0 else r.choice([(4, 2), (2, 2), (3, 2), (2, 2)]); q = (nx + 0) % 2; o = _brick(k, nx, ny, pal[i % 7], h, True, i == 0); o.data.transform(Matrix.Translation(((x + q * 0.5) * p, y * p, GAP + i * h))); P.append(o); C.append(((nx * p, ny * p, h), ((x + q * 0.5) * p, y * p, GAP + (i + 0.5) * h))); x += r.choice([-1, 1, 1, 2]); y += r.choice([0, 0, 1, -1])
    o = hl.join(P, "bricks"); join_at([o], "bricks", root); k.cols(root, *C); return k.prop(root, 0.0022 * n, "plastic", "bricks", "compound", friction=0.32, behavior="use_target")

def engine(ctx, k, root, **_):
    wr = 0.0088; L = 0.080; P = [k.c(softbox("bed", (0.0300, L, 0.0090), 0.0022, 0.03, 2, None, None, None, (0, 0, 0.0152)), "blackmatte"), k.c(hl.cyl("boiler", 0.0132, 0.0500, (0, -0.0100, 0.0320), None, None, 0.0020, 26, axis="y", origin="center"), "cargreen")]
    P += [k.c(hl.cyl("hoop", 0.0136, 0.0030, (0, y, 0.0320), None, None, 0.0006, 26, axis="y", origin="center"), "caryellow") for y in (-0.0290, 0.0060)] + [k.c(hl.cyl("face", 0.0108, 0.0030, (0, -0.0355, 0.0320), None, None, 0.0010, 22, axis="y", origin="center"), "charcoal")]
    P += [k.c(softbox("cab", (0.0290, 0.0210, 0.0310), 0.0022, 0.03, 2, None, None, None, (0, 0.0255, 0.0350)), "cargreen"), k.c(softbox("roof", (0.0330, 0.0270, 0.0050), 0.0020, 0.03, 2, None, None, None, (0, 0.0260, 0.0528)), "carred")] + [k.c(hl.box("window", (0.0006, 0.0110, 0.0100), (s * 0.01465, 0.0255, 0.0410), None, None, 0.0003, 1), "glassdark") for s in (-1, 1)]
    P += [k.c(hl.lathe("stack", [(0, 0), (0.0042, 0), (0.0042, 0.0090), (0.0062, 0.0125), (0.0062, 0.0150), (0.0036, 0.0150), (0.0036, 0.0110), (0, 0.0110)], (0, -0.0240, 0.0440), n=18), "blackmatte"), k.c(blob("dome", 0.0056, (0, -0.0060, 0.0445), 12, (1, 1, 0.9)), "caryellow")]
    for s in (-1, 1): P.append(k.c(hl.cyl("magnet", 0.0042, 0.0046, (0, s * (L / 2 + 0.0008), 0.0150), None, None, 0.0006, 14, axis="y", origin="center"), "silver")); P += [k.c(hl.cyl("wheel", wr, 0.0062, (s * 0.0126, y, wr), None, None, 0.0012, 20, axis="x", origin="center"), "carred") for y in (-0.0235, 0.0235)] + [k.c(hl.cyl("hub", 0.0032, 0.0072, (s * 0.0126, y, wr), None, None, 0.0006, 10, axis="x", origin="center"), "silver") for y in (-0.0235, 0.0235)]
    for i in range(6): s = 1 if i % 2 else -1; P.append(k.c(blob("chip", 0.0009, (s * 0.0146, 0.0160 + 0.0040 * i, 0.0265 + 0.0045 * (i % 4)), 6, (0.25, 1.3, 0.8)), "matchwood"))            # paint knocked off, wood looks out
    o = hl.join(P, "engine"); pose(o); join_at([o], "engine", root); k.cols(root, ((0.0300, L, 0.0110), (0, 0, 0.0165)), ((0.0262, 0.0500, 0.0250), (0, -0.0100, 0.0330)), ((0.0310, 0.0250, 0.0330), (0, 0.0255, 0.0385)), *[((0.0310, 0.0095, wr * 1.5), (0, y, wr * 0.75 + GAP)) for y in (-0.0235, 0.0235)])
    return k.prop(root, 0.071, "wood", "train engine", "compound", friction=0.12, rolls=True, com=[0, 0, 0.018], behavior="train", train={"half": 0.0431, "base": 0.0235, "motor": True})

def track(ctx, k, root, shape="curve", dark=False, length=0.144, r=0.182, arc=45, **_):
    from family_things import track as rails
    m = ctx.mat("fam_beech_dark" if dark else "kid_beech"); root = rails(ctx, k, root, shape, length, r, arc); o = next(q for q in hl.walk(root) if q.type == "MESH" and not q.name.startswith("col_")); hl.uv_box(o); uv = uv_get(o); w = k.seed * 0.137 + 0.05; uv = uv @ np.array([[1.0, 0.0], [0.0, 0.85]]) + [w, k.seed * 0.291]; uv_set(o, uv); o.data.materials.clear(); o.data.materials.append(m)
    a = math.radians(arc / 2); f = (lambda q: ((r * math.cos(q) - r, r * math.sin(q)), (math.cos(q), math.sin(q)))) if shape == "curve" else None; Q = [f(q) for q in np.linspace(-a * 0.80, a * 0.93, 12)] if f else [((0, y), (1, 0)) for y in np.linspace(-length * 0.36, length * 0.47, 5)]; P = []
    for s in (-1, 1):                                                               # what wheels leave in the grooves: darker, uneven in width
        g = np.array([[(c[0] + n[0] * x, c[1] + n[1] * x, 0.00885 + GAP) for x in (s * 0.01275 - 0.0011 - 0.0007 * math.sin(i * 1.9 + k.seed), s * 0.01275 + 0.0012 + 0.0006 * math.sin(i * 2.7 + s))] for i, (c, n) in enumerate(Q)]); P.append(k.c(aim(sheet("wear", g), (0, 0, 1)), "tan"))
    e = Q[0]; P += [k.c(blob("dent", 0.0017, (e[0][0] + e[1][0] * x, e[0][1] + e[1][1] * x + 0.003 * y, 0.0118 + GAP), 7, (1.2, 0.8, 0.10)), "tan") for x, y in ((0.0180, 0), (-0.0175, 1), (0.0070, 2))]
    join_at(P, "wear", root); return root

def petals(ctx, k, root, n=14, spread=(0.11, 0.05), **_):
    r = k.r; P = []
    for i in range(n): c = r.choice(("lavender", "lavender", "wheat", "leafdry", "wheat")); o = blob("p", 0.0016, (0, 0, 0), 5, (0.62, r.uniform(1.0, 2.1), 0.40)); pose(o, (0, 0, r.uniform(0, 180)), (r.gauss(0, 0.28) * spread[0], r.gauss(0, 0.28) * spread[1], None)); P.append(k.c(o, c))
    join_at(P, "petals", root); return root

KINDS = {f.__name__: f for f in (tub, brick, stuck, engine, track, petals)}
def build(ctx, seed=0, kind="tub", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("play_" + kind), **p)
