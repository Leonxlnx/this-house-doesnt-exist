"""Things of the study (cook/FAMILY.md 12, f1_study) and of the office. All rest at z = 0 of their own. kind:
forks      box of eight tuning forks for school, 262 x 200 x 41 mm with its lid (joint "lid", modelled shut, use open=0.95), felt, the place of A is empty; two forks lie loose
fork       one tuning fork, note = C D E F G A B H (H = the high C); lies along Y, tines to +Y
brush      record brush, walnut with a black velvet pad, 115 x 38 x 30 mm, lies on the velvet
coaster    glass coaster, 96 mm, on four felt dots
snowed     "Snowed In", record in its sleeve, 315 mm. pose "flat": front up, reads from -Y; out > 0: the disc and its paper look out of the opening at +X by so many
           metres (only flat); "stand": origin in the middle of the lower edge, front to -Y (the layout leans it)
songs43    "Songs for Forty Third Graders", wire bound, 216 x 279 x 9 mm, lies, reads from -Y
songbooks  n copies of "Sing Out" (190 x 260 x 4.6 mm) with a wide rubber band
shells     Carol's bowl with four shells from Harbor Point and a sand dollar beside it. Every shell is a prop
dino       long neck of building bricks, 120 mm, head to -X"""
from ls_common import Kit, PAPER, RAD, child, hl, join, lay, limp, math, move, np, paint, prop, random, reading, rest, size_of, slab, dogear, Matrix, PACKS, sys  # noqa: F401
META = {"id": "ls_things", "size": [0.216, 0.279, 0.014], "room": "f1_study"}
FORK = {"C": 0.165, "D": 0.158, "E": 0.151, "F": 0.147, "G": 0.140, "A": 0.134, "B": 0.128, "H": 0.125}         # length by pitch, 256 to 512 Hz

def _fork(k, note, at=(0, 0, 0), a=0.0):
    """U of 4.5 x 6 mm steel, stem 5 mm, a ball at its end. Underside at z = 0, middle at the origin."""
    L = FORK[note]; q, z = 0.0078, 0.0034; yc = L / 2 - L * 0.62; c, s = math.cos(RAD(a)), math.sin(RAD(a)); P = lambda x, y: (at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z)
    path = [P(-q, L / 2), P(-q, yc)] + [P(-q * math.cos(t), yc - q * math.sin(t)) for t in (math.pi * i / 6 for i in range(1, 6))] + [P(q, yc), P(q, L / 2)]
    k.sweep(path, hl.rounded_rect(0.0045, 0.0060, 0.0007, 1), "ls_blued"); k.rod(P(0, yc - q + 0.0006), P(0, -L / 2 + 0.003), 0.0025, "ls_blued", 8, 0); k.ball(0.0034, P(0, -L / 2 + 0.0034), "ls_blued", 8)

def fork(ctx, root, seed, note="A", **_):
    k = Kit(ctx, seed); _fork(k, note); k.done("fork_body", root); L = FORK[note]; ctx.col(root, (0.020, L * 0.68, 0.0066), (0, L * 0.16, 0.0033)); ctx.col(root, (0.0060, L * 0.34, 0.0066), (0, -L * 0.33, 0.0033))
    return prop(ctx, root, 0.050, "metal", "tuning fork", behavior="use_target")

def forks(ctx, root, seed, **_):
    k = Kit(ctx, seed); W, D, H, t = 0.262, 0.200, 0.030, 0.008; wood = "liv_walnut"; fl = 0.0070
    k.box((-W / 2 + 0.003, -D / 2 + 0.003, 0), (W / 2 - 0.003, D / 2 - 0.003, 0.0055), wood, 0.0005, 1, "x")
    for s in (-1, 1): k.box((-W / 2, s * D / 2, 0.0004), (W / 2, s * (D / 2 - t), H), wood, 0.0012, 1, "x"); k.box((s * W / 2, -D / 2 + t - 0.0005, 0.0004), (s * (W / 2 - t), D / 2 - t + 0.0005, H), wood, 0.0010, 1, "y")
    k.box((-W / 2 + t, -D / 2 + t, 0.0050), (W / 2 - t, D / 2 - t, fl), "felt_red", 0, 1); X = lambda i: (i - 3.5) * 0.0295
    for i in range(9):
        for y in (-0.030, 0.034): k.cyl(0.0021, 0.0100, (X(i) - 0.01475, y, fl - 0.0005), wood, bev=0, n=7)                       # pegs that keep them apart
    r = k.rng; ys = {}
    for i, note in enumerate("CDEFGABH"):
        ys[note] = -0.090 + t * 0 + FORK[note] / 2 + 0.002 + r.uniform(0, 0.004)
        if note in "CDEFG": _fork(k, note, (X(i), ys[note], fl), r.uniform(-1.2, 1.2))
    k.done("box_body", root)
    for i, note in ((6, "B"), (7, "H")):
        e = child(ctx, root, "fork_" + note, (X(i), ys[note], fl + 0.0004), (0, 0, 1.6 if note == "B" else -2.0)); _fork(k, note); k.done("fork_body", e); L = FORK[note]; ctx.col(e, (0.020, L * 0.68, 0.0066), (0, L * 0.16, 0.0033)); ctx.col(e, (0.0060, L * 0.34, 0.0066), (0, -L * 0.33, 0.0033)); prop(ctx, e, 0.046, "metal", "tuning fork", behavior="use_target")
    # lid: hinge at the back edge, shut in the file; the label is glued inside, upright when the lid stands open
    k.box((-W / 2, -D, 0), (W / 2, 0, 0.0100), wood, 0.0014, 1, "x"); k.box((-W / 2 + t + 0.001, -D + t + 0.001, -0.0012), (W / 2 - t - 0.001, -t - 0.001, 0.0002), "felt_red", 0, 1)
    lab = hl.box("label", (0.090, 0.034, 0.0004), (0.006, -D / 2 - 0.004, -0.0014), None, None, 0, 1, (0, 0, 0.8)); k.add(lay(ctx, move(lab), "forklabel", "-z", rest="paper", turn=2)); k.cyl(0.0050, 0.0060, (0, -D - 0.0005, 0.0050), "liv_brass", "y", 0.0008, 12)
    lid = k.done("lid", root, (0, D / 2, H + 0.0006)); ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 104, "name": "lid", "feel": "lid"}); ctx.col(lid, (W, D, 0.0095), (0, -D / 2, 0.0053))
    ctx.col(root, (W, D, fl - 0.0002), (0, 0, fl / 2)); ctx.col(root, (0.146, 0.168, 0.0070), (X(2), -0.004, fl + 0.0035))
    for s in (-1, 1): ctx.col(root, (W, t, H), (0, s * (D - t) / 2, H / 2)); ctx.col(root, (t, D, H), (s * (W - t) / 2, 0, H / 2))
    return prop(ctx, root, 0.95, "wood", "box of tuning forks")

def brush(ctx, root, seed, **_):
    k = Kit(ctx, seed); k.box((-0.0575, -0.019, 0.0085), (0.0575, 0.019, 0.0300), "liv_walnut", 0.0045, 2, "x"); k.box((-0.0565, -0.0175, 0), (0.0565, 0.0175, 0.0090), "velvet", 0.0030, 1); k.done("brush_body", root)
    ctx.col(root, (0.114, 0.037, 0.0300), (0, 0, 0.0150)); return prop(ctx, root, 0.085, "wood", "record brush", behavior="use_target")

def coaster(ctx, root, seed, **_):
    k = Kit(ctx, seed); k.cyl(0.0480, 0.0060, (0, 0, 0.0010), "liv_glass", bev=0.0012, n=48)
    for a in (40, 130, 220, 310): k.cyl(0.0042, 0.0012, (0.037 * math.cos(RAD(a)), 0.037 * math.sin(RAD(a)), 0), "paper", bev=0, n=8)
    k.done("coaster_body", root); [ctx.col(root, (0.086, 0.040, 0.0070), (0, 0, 0.0035), (0, 0, a)) for a in (0, 60, 120)]; return prop(ctx, root, 0.108, "glass", "glass coaster", breakable=True)

def snowed(ctx, root, seed, pose="flat", out=0.0, **_):
    """A sleeve that was in a box in the basement: it bows 3 mm, one corner is knocked in. With the disc in it, it cannot bow (0.8 mm), and its opening shows as a dark slit."""
    a = 0.315; T = 0.0034; bow = 0.0026 if out <= 0 else 0.0008
    def fn(x, y):
        c = np.clip((x + y - 0.297) / 0.018, 0, 1); return x - 0.004 * c, y - 0.004 * c, bow * ((x / 0.1575) ** 2 * 0.7 + (y / 0.1575) ** 2 * 0.3) - 0.0009 * c * (out <= 0)
    o = rest(slab(ctx, "sleeve", a, a, "snowed", "sleeve_green", "sleeve_green", t=T, fn=fn, nx=12, ny=12))
    if pose == "stand": move(o, (0, 0, a / 2), (90, 0, 0)); o.data.transform(Matrix.Translation((0, 0, 0.0002))); o.data.update(); ctx.col(root, (a, 0.0040, a), (0, -0.0022, a / 2))
    else: ctx.col(root, (a - 0.002, a - 0.002, 0.0042), (0, 0, 0.0021))
    if out > 0 and pose == "flat":                                                                  # sleeve: 0.0 to 3.4 mm in the middle, 0.6 to 4.0 at the opening. The disc (2.3 mm) lies at 0.9 to 3.2, so it is inside everywhere; its paper follows for a third of the way
        if PACKS + "/study" not in sys.path: sys.path.append(PACKS + "/study")
        import study_common as sc
        d = sc.disc(ctx, 5); d.data.transform(Matrix.Translation((0.005 + out, 0, 0.0009)) @ Matrix.Rotation(2.1, 4, "Z")); d.data.update(); P = [d]; e = min(out - 0.02, out * 0.4)
        P.append(paint(ctx, hl.box("slit", (0.0006, 0.296, 0.0026), (a / 2 + 0.0001, 0, 0.0022), None, None, 0, 1), "velvet"))
        # of the paper only what looks out is there, from 5 cm inside the opening: 0.1075 to 0.1575 + e
        x0, x1 = 0.1075, a / 2 + e; m = (x0 + x1) / 2; free = lambda x: np.clip((x + m - 0.150) / 0.03, 0, 1)
        for z, q, w in ((0.0007, -1, 0.004), (0.0033, 1, -0.003)): P.append(slab(ctx, "inner", x1 - x0, 0.302, "sleeve_in", "sleeve_in", "sleeve_in", t=0.0002, nx=6, ny=10, fn=lambda x, y, z=z, q=q, w=w: (x + m + w * np.sin(y * 13 + q) * free(x), y, z + 0.0004 * q * (np.sin(y * 24 + x * 9) + (q > 0)) * free(x) * (q > 0) + 0 * x)))
        join(P, "disc", root); ctx.col(root, (out + 0.02, 0.200, 0.0030), (0.1575 + out / 2 - 0.01, 0, 0.0018))
    o.parent = root; return prop(ctx, root, 0.24 if out <= 0 else 0.36, "cardboard", "record sleeve", behavior="use_target", **reading(0.46, 0 if pose == "stand" else 62))

def songs43(ctx, root, seed, **_):
    """The wire carries the left edge 3 mm above the table, the right edge lies on it. The cover does not close any more."""
    w, h = size_of("songs43"); t = 0.0072; L = limp(seed, 0.0003, 9); lift = lambda x: 0.0030 * (0.5 - x / w)
    P = [slab(ctx, "block", w - 0.003, h - 0.004, "paper", "cover_blue", "paper_edge", t=t, fn=lambda x, y: (x, y, lift(x)), nx=2, ny=2, lines=True)]
    P.append(slab(ctx, "cover", w, h, "songs43", "cover_blue", "cover_blue", t=0.0005, nx=12, ny=10, fn=lambda x, y: (x, y, dogear(x, y, lift(x) + t + 0.0002 + L(x, y) * (x > -0.09) + 0.0030 * np.clip((x + 0.05) / 0.158, 0, 1) ** 2, w / 2, -h / 2, 0.075, 0.012))))
    zc = 0.0030 + t / 2; R = 0.0060                                                         # 21 loops, 12.7 mm apart, around a block of 7.2 mm
    for i in range(21): y = (i - 10) * 0.0127; P.append(paint(ctx, hl.tube("ring", [(-w / 2 + 0.0015 + R * 1.05 * math.cos(q), y + 0.0004 * math.sin(q), zc + R * math.sin(q)) for q in (2 * math.pi * j / 8 for j in range(8))], 0.0007, n=3, closed=True), "coil", seed=i))
    o = rest(join(P, "songs43", root)); del o; ctx.col(root, (w, h, 0.0100), (0, 0, 0.0050)); return prop(ctx, root, 0.42, "paper", "Songs for Forty Third Graders", behavior=PAPER, **reading(0.44, 60))

def songbooks(ctx, root, seed, n=8, **_):
    w, h = size_of("songbook"); t = 0.0046; r = random.Random(seed + 77); P = []; z = 0.0012; k = Kit(ctx, seed)
    for i in range(n):
        dx, dy, a = r.uniform(-0.003, 0.003), r.uniform(-0.004, 0.004), r.uniform(-0.8, 0.8); turn = i % 3 == 1; top = i == n - 1; o = slab(ctx, "book", w, h, "songbook" if top else "cover_red", "cover_red", "paper_edge", t=t - 0.0001, nx=6 if top else 1, ny=6 if top else 1, lines=True, fn=lambda x, y, z=z, top=top: (x, y, z + (0.0022 * np.clip(x / 0.095, 0, 1) ** 2 * (1 - np.exp(-((y - 0.03) / 0.03) ** 2)) if top else 0 * x)))
        s = 1 if turn and not top else -1; b = paint(ctx, hl.box("fold", (0.0008, h, t - 0.0002), (s * (w / 2 + 0.0001), 0, z + t / 2), None, None, 0, 1), "cover_red"); P += [move(o, (dx, dy, 0), (0, 0, a)), move(b, (dx, dy, 0), (0, 0, a))]; z += t                                # every third one lies the other way round, that keeps the pile level
    x = w / 2 + 0.0046; band = hl.sweep("band", hl.fillet_path([(-x, 0.030, 0.0006), (x, 0.030, 0.0006), (x, 0.030, z + 0.0006), (-x, 0.030, z + 0.0006), (-x, 0.030, 0.0007)], 0.0022, 3), hl.rounded_rect(0.0010, 0.0062, 0.0003, 1), up=(0, 1, 0)); P.append(paint(ctx, band, "band")); del k
    join(P, "books", root); ctx.col(root, (w + 0.004, h + 0.004, z), (0, 0, z / 2)); return prop(ctx, root, round(0.150 * n, 2), "paper", "school songbooks", behavior="use_target")

def _fan(ctx, R, high, ribs, cell, name, seed):
    """Half a scallop or cockle, hollow side down: fan of 140 degrees from the hinge, ribs, a wavy rim. Hinge towards -Y, its middle about at the origin."""
    A = RAD(72)
    def fn(x, y):
        g, q = x * 2 * A, np.clip(y + 0.5, 0.02, 1); rib = np.cos(g * ribs * math.pi / A); e = q * R * (1 + 0.025 * rib * q ** 3) * (1 - 0.10 * np.abs(g / A) ** 3); return e * np.sin(g), e * np.cos(g) - 0.55 * R, high * (1 - (q * 1.02 - 0.42) ** 2 / 0.36) * np.cos(g * 0.95) ** 0.7 + 0.022 * R * rib * q
    return rest(slab(ctx, name + "_m", 1, 1, cell, "sh_white", "sh_white", t=0.0014, fn=fn, nx=ribs * 4, ny=6, angle=60))

def shells(ctx, root, seed, **_):
    b = child(ctx, root, "bowl"); o = hl.lathe("bowl_body", [(0, 0.0020), (0.0340, 0.0020), (0.0355, 0), (0.0400, 0), (0.0420, 0.0040), (0.0660, 0.0140), (0.0830, 0.0330), (0.0875, 0.0460), (0.0864, 0.0478), (0.0846, 0.0468), (0.0800, 0.0350), (0.0620, 0.0180), (0.0440, 0.0105), (0, 0.0092)], mat=ctx.mat("liv_ceramic_clay"), n=36, parent=b); del o
    for a in (0, 45): ctx.col(b, (0.076, 0.076, 0.0092), (0, 0, 0.0046), (0, 0, a))
    for i in range(8): a = RAD(22.5 + 45 * i); ctx.col(b, (0.0560, 0.0560, 0.0040), (0.0640 * math.cos(a), 0.0640 * math.sin(a), 0.0245), (0, -40, math.degrees(a)))
    prop(ctx, b, 0.41, "ceramic", "bowl", breakable=True)
    def one(o, name, x, y, z, a, kg, label): e = child(ctx, root, name, (x, y, z), (0, 0, a)); o.name = name + "_body"; o.parent = e; prop(ctx, e, kg, "ceramic", label, "hull", behavior="use_target")
    one(_fan(ctx, 0.050, 0.0125, 9, "sh_pink", "scallop", 1), "scallop", -0.0170, 0.0120, 0.0113, 14, 0.013, "scallop shell"); one(_fan(ctx, 0.030, 0.0125, 8, "sh_cream", "cockle", 2), "cockle", 0.0215, -0.0265, 0.0112, 205, 0.006, "cockle shell"); one(_fan(ctx, 0.0215, 0.0090, 7, "sh_brown", "cockle_small", 3), "cockle_small", -0.0150, -0.0355, 0.0110, -71, 0.003, "small cockle")
    # moon snail: a tube that winds up on a cone and grows by a half every turn, lying on its side
    p, sc = [], []; N = 46
    for i in range(N + 1): f = i / N; g = f * 3.1 * 2 * math.pi; R = 0.0022 * 6.2 ** f; p.append((R * math.cos(g), R * math.sin(g), 0.019 * (1 - f ** 1.4))); sc.append(max(0.16, 0.92 * R / 0.0136))
    w = paint(ctx, hl.tube("snail_m", p, 0.0108, n=10, scale=sc), "sh_brown"); w = rest(move(w, (0, 0, 0), (118, 0, 30))); c = [sum(v.co[i] for v in w.data.vertices) / len(w.data.vertices) for i in (0, 1)]; w.data.transform(Matrix.Translation((-c[0], -c[1], 0))); w.data.update(); one(w, "snail", 0.0440, 0.0180, 0.0140, 40, 0.012, "moon snail")
    s = paint(ctx, hl.lathe("dollar_m", [(0, 0), (0.0250, 0.0004), (0.0285, 0.0018), (0.0278, 0.0034), (0.0170, 0.0062), (0, 0.0074)], n=22), "sh_white"); one(s, "sand_dollar", 0.1180, -0.0210, 0, 33, 0.014, "sand dollar")
    return root

BRICKS = ((2, 2, 2, 0, "brickgreen"), (2, 2, 6, 0, "brickgreen"), (4, 2, 1, 1, "brickgreen"), (4, 2, 5, 1, "brickblue"), (2, 2, 0, 2, "brickgreen"), (6, 2, 2, 2, "brickgreen"), (4, 2, 8, 2, "brickgreen"), (2, 2, 0, 3, "brickyellow"), (1, 1, 3, 3, "brickred"), (1, 1, 5, 3, "brickred"), (2, 1, 7, 3, "brickorange"),
          (2, 2, -1, 4, "brickgreen"), (2, 2, -1, 5, "brickgreen"), (3, 2, -3, 6, "brickgreen"), (1, 1, -2, 7, "brickwhite"))                    # nx, ny, x of the left stud, row, colour: he ran out of green once. 0-4 and 11 are covered on top: no studs
def dino(ctx, root, seed, **_):
    import toys; from small_home_common import Kit as Home
    k = Home(ctx, seed); P = []; r = random.Random(seed + 9)
    for i, (nx, ny, x, row, col) in enumerate(BRICKS):
        o = toys.brick(k, nx, ny, col, toys.BH, i not in (0, 1, 2, 3, 4, 11), row == 0); y = 0 if ny == 2 else r.choice((-0.5, 0.5)); P.append(move(o, ((x + nx / 2 - 4.5) * toys.PITCH, y * toys.PITCH, row * (toys.BH + 0.00008)), (0, 0, r.uniform(-0.25, 0.25))))
    join(P, "dino", root); u, h = toys.PITCH, toys.BH; ctx.col(root, (8 * u, 2 * u, 3 * h), (0.5 * u, 0, 1.5 * h)); ctx.col(root, (4 * u, 2 * u, h), (5.5 * u, 0, 2.5 * h)); ctx.col(root, (2 * u, 2 * u, 5 * h), (-4.5 * u + 0.5 * u, 0, 4.0 * h)); ctx.col(root, (3 * u, 2 * u, h), (-6.0 * u, 0, 6.5 * h))
    return prop(ctx, root, 0.034, "plastic", "brick dinosaur", behavior="use_target")

KIND = {f.__name__: f for f in (forks, fork, brush, coaster, snowed, songs43, songbooks, shells, dino)}
def build(ctx, seed=0, kind="songs43", **p): return KIND[kind](ctx, ctx.root("ls_" + kind), seed, **p)
