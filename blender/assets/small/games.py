"""Games on paper. kind: cards (deck in its box), deck (loose pile, top card shown), hand (n cards spread, one thing), card (one card, face 0..7 or -1 = back up), dice (n, every die a prop),
board_game (art 0 square, 1, 2 = an old one), puzzle_box (art 0..1), puzzle (half built, loose pieces are props, n pieces)."""
from small_home_common import *
META = {"id": "games", "size": [0.40, 0.27, 0.055], "room": "f1_living"}
CW, CH = 0.063, 0.088

def _card(k, face=-1, curl=0.0, t=0.00035):
    o = sheet("card", [[(x * CW / 2, y * CH / 2, curl * (x * x * 0.7 + 0.3 * y * y)) for x in (-1, -0.95, -0.5, 0, 0.5, 0.95, 1)] for y in (-1, -0.965, 0, 0.965, 1)], t=t, angle=40); c = coords(o); e = (np.abs(c[:, 0]) > CW / 2 - 1e-6) & (np.abs(c[:, 1]) > CH / 2 - 1e-6); c[e] *= [0.982, 0.988, 1]; set_coords(o, c)
    k.c(o, "white"); up = lambda n, c: n[:, 2] > 0.6; dn = lambda n, c: n[:, 2] < -0.6; f = f"card{max(face, 0) % 8}"; k.pic(o, "cardback" if face < 0 else f, "z", faces=up); k.pic(o, "cardback" if face >= 0 else f, "-z", faces=dn); return o

def cards(ctx, k, root, **_):
    w, d, h = 0.0640, 0.0905, 0.0185; o = carton(k, "box", (w, d, h), 0.0008, 0.02, bulge=0.0009, seed=k.seed, at=(0, 0, GAP), crush=0.0014); k.c(o, "navy"); k.pic(o, "deckbox", "z"); k.pic(o, "cardback", "-z"); k.pic(o, "deckbox", "x", sub=(0.02, 0.02, 0.10, 0.98), turn=1); k.pic(o, "deckbox", "-x", sub=(0.02, 0.02, 0.10, 0.98), turn=1)
    P = [o]
    if k.seed % 2: flap = sheet("flap", [[(x * 0.026, d / 2 - 0.0004 + y * 0.010 * math.cos(q), GAP + h * 0.98 + y * 0.010 * math.sin(q)) for x in (-1, -0.6, 0.6, 1)] for y, q in ((0, 0.6), (0.6, 0.7), (1, 0.9))], t=0.0004); P.append(k.c(flap, "white"))          # only made when it is used: a flap left over was a second mesh without material
    join_at(P, "cards", root); return k.prop(root, 0.098, "cardboard", "playing cards", "hull")

def deck(ctx, k, root, face=None, n=11, **_):
    z = GAP; P = []; hN = 0.0159 / n; face = k.r.choice([-1, 1, 4]) if face is None else face
    for i in range(n):
        last = i == n - 1; h = hN if not last else 0.0004; o = _card(k, face if last else -1, 0.0004 if last else 0, h - 0.00005); pose(o, (0, 0, k.r.gauss(0, 1.5) + (k.r.uniform(-14, 14) if i > n - 3 else 0)), (k.r.gauss(0, 0.0012), k.r.gauss(0, 0.0014), z)); P.append(o); z += h
    join_at(P, "deck", root); k.cols(root, ((CW, CH, z), (0, 0, GAP + z / 2))); return k.prop(root, 0.094, "paper", "playing cards", "compound", behavior=["use_target", "use_deck"])

def hand(ctx, k, root, n=7, **_):
    P = []; order = [k.r.randrange(8) for _ in range(n)]; spread = k.r.uniform(8, 13)
    for i, f in enumerate(order): a = (i - (n - 1) / 2) * spread + k.r.gauss(0, 2.0); o = _card(k, f, 0.0011); R = 0.105; pose(o, (0, 0, -a), (0, 0, None)); o.data.transform(Matrix.Translation((R * math.sin(RAD(a)), R * math.cos(RAD(a)) - R, i * 0.00042))); o.data.update(); P.append(o)
    join_at([center(rest(hl.join(P, "hand")))], "hand", root); return k.prop(root, 0.0018 * n, "paper", "playing cards")

def card(ctx, k, root, face=None, **_): join_at([pose(_card(k, k.r.randrange(-1, 8) if face is None else face, k.r.uniform(0.0004, 0.0022)))], "card", root); k.cols(root, ((CW, CH, 0.0016), (0, 0, 0.0013))); return k.prop(root, 0.0018, "paper", "playing card", "compound", behavior=["use_target", "use_card"])

def dice(ctx, k, root, n=2, **_):
    s = 0.016; q = 0
    for i in range(n):
        o = hl.box("die", (s, s, s), bev=0.0018, segs=2); k.c(o, "ivory"); top = k.r.randrange(6); fs = ["z", "-z", "x", "-x", "y", "-y"]
        for j, look in enumerate(fs): v = [1, 6, 2, 5, 3, 4][j]; k.pic(o, "dice", look, limit=0.95, rect=(-s / 2, s / 2, -s / 2, s / 2), sub=((v - 1) / 6 + 0.002, 0.02, v / 6 - 0.002, 0.98))
        pose(o, [(0, 0, 0), (90, 0, 0), (180, 0, 0), (270, 0, 0), (0, 90, 0), (0, 270, 0)][top]); a = k.r.uniform(0, 6.28) if not i else q + 2.4; q = a; d = 0 if n == 1 else 0.022 + 0.010 * i; k.child(root, o, f"die_{i}", 0.0048, "plastic", (d * math.cos(a), d * math.sin(a), 0), (0, 0, k.r.uniform(0, 90)), "die", "box", behavior=["use_target", "use_die"])
    return root

def _boxed(ctx, k, root, W, D, H, top, side, mass, name, base="board"):
    lid = 0.80; lift = k.r.uniform(0.0015, 0.0035); s = k.seed; b = carton(k, "base", (W - 0.004, D - 0.004, H - 0.003), 0.0006, 0.09, at=(0, 0, GAP), seed=s); k.c(b, base); o = carton(k, "lid", (W, D, H * lid), 0.0009, 0.045, bulge=0.0010, dent=0.0010 + 0.0026 * k.r.random(), seed=s + 1, crush=0.0032, skip="-z"); k.c(o, "white")
    k.pic(o, top, "z", rect=(-W / 2, W / 2, -D / 2, D / 2)); part = D / W
    for look in ("-y", "y"): k.pic(o, side, look, rect=(-W / 2, W / 2, 0, H * lid))
    for look in ("x", "-x"): k.pic(o, side, look, rect=(-D / 2, D / 2, 0, H * lid), sub=(0.5 - part * 0.5, 0, 0.5 + part * 0.5, 1))
    pose(o, (k.r.uniform(-0.35, 0.35), k.r.uniform(-0.3, 0.3), k.r.uniform(-0.3, 0.3)), (0, 0, GAP + H * (1 - lid) + lift)); join_at([b, o], "box", root); k.cols(root, ((W, D, H + lift), (0, 0, GAP + (H + lift) / 2))); return k.prop(root, mass, "cardboard", name, "compound")

def board_game(ctx, k, root, art=None, **_):
    a = (k.seed if art is None else art) % 3; return _boxed(ctx, k, root, *[(0.272, 0.272, 0.068), (0.400, 0.270, 0.052), (0.390, 0.263, 0.046)][a], f"game{a}", f"game{a}side", [1.05, 0.85, 0.72][a], "board game")

def puzzle_box(ctx, k, root, art=None, **_): a = (k.seed if art is None else art) % 2; return _boxed(ctx, k, root, 0.330, 0.250, 0.050, f"puzzle{a}", f"puzzle{a}side", 0.62, "puzzle")

NX, NY = 28, 20; PS = 0.0168                                   # pieces of the picture `puzzlecut`
def _outline(i, j, rnd, m=5):
    """Border of one puzzle piece in piece units, tabs and holes agree with the neighbours."""
    s = lambda a, b, d: 1 if hl.stable("tab", a, b, d) % 2 else -1; tab = [(0, 0), (0.36, 0.02), (0.40, 0.05), (0.355, 0.13), (0.40, 0.205), (0.50, 0.225), (0.60, 0.205), (0.645, 0.13), (0.60, 0.05), (0.64, 0.02)]; P = []
    for c, (a, b), sg, on in (((0, 0), (1, 0), -s(i, j, 0), j > 0), ((1, 0), (0, 1), s(i + 1, j, 1), i < NX - 1), ((1, 1), (-1, 0), s(i, j + 1, 0), j < NY - 1), ((0, 1), (0, -1), -s(i, j, 1), i > 0)):
        nx, ny = b, -a
        for t, h in (tab if on else [(0, 0)]): P.append((c[0] + a * t + nx * h * sg, c[1] + b * t + ny * h * sg))
    return P

def _piece(k, i, j, face=True, h=0.0019, bev=0):
    o = hl.extrude("piece", _outline(i, j, None), h, (0, 0, 0), None, None, bev); k.c(o, "board"); k.pic(o, "puzzlecut", "z", rect=(-i, NX - i, -j, NY - j)); o.data.transform(Matrix.Diagonal((PS, PS, 1, 1)) @ Matrix.Translation((-0.5, -0.5, 0))); o.data.update()
    if not face: o.data.transform(Matrix.Rotation(math.pi, 4, "X"))
    return o

def puzzle(ctx, k, root, n=14, **_):
    r = k.r; x0, y0 = 0, NY - 9; on = {}; low = [int(6 + 3.0 * math.sin(i * 0.55 + k.seed) + 2.2 * math.sin(i * 1.3) + r.uniform(-1, 1.6)) for i in range(19)]; cells = [(i, NY - 1 - j) for i in range(19) for j in range(max(1, low[i]))] + [(0, j) for j in range(4, NY)] + [(i, 0) for i in range(0, 0)]; cells = sorted(set(cells)); have = set(cells); P = []; q = []
    inner = [c for c in cells if all((c[0] + a, c[1] + b) in have or not (0 <= c[0] + a < NX and 0 <= c[1] + b < NY) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]; ins = set(inner); h = 0.0019
    for i, j in cells:
        if (i, j) in ins: continue
        o = _piece(k, i, j); o.data.transform(Matrix.Translation(((i + 0.5) * PS, (j + 0.5) * PS, 0))); P.append(o)
    V, F = [], []                                              # pieces with neighbours all round: flat squares below which nothing shows
    for i, j in inner: b = len(V); V += [((i + a) * PS, (j + c) * PS, h - 0.00002) for a, c in ((0, 0), (1, 0), (1, 1), (0, 1))]; F.append([b, b + 1, b + 2, b + 3])
    flat = np_mesh("flat", V, F); k.pic(flat, "puzzlecut", "z", rect=(0, NX * PS, 0, NY * PS)); done_ = hl.join(P + [flat], "done"); c = coords(done_); cx, cy = (c[:, 0].min() + c[:, 0].max()) / 2, (c[:, 1].min() + c[:, 1].max()) / 2; done_.data.transform(Matrix.Translation((-cx, -cy, 0))); done_.data.update(); w, d = np.ptp(c[:, 0]), np.ptp(c[:, 1])
    e = k.child(root, done_, "puzzle_part", 0.09, "cardboard", (0, 0.03, GAP), (0, 0, 0), "half a puzzle", "compound"); k.cols(e, ((w * 0.96, 5 * PS, 0.002), (0, d / 2 - 2.5 * PS, 0.001)), ((1.0 * PS, d, 0.002), (-w / 2 + 0.5 * PS, 0, 0.001))); free = [(i, j) for i in range(1, 27) for j in range(0, 18) if (i, j) not in have]; r.shuffle(free); spots = []
    while len(spots) < n: p = (r.uniform(-0.12, 0.26), r.uniform(-0.20, -0.02)); spots.append(p) if all(math.dist(p, s) > 0.026 for s in spots) or r.random() < 0.02 else None
    for (i, j), p in zip(free, spots): fu = r.random() < 0.72; o = _piece(k, i, j, fu, bev=0); pose(o, (0, 0, 0)); k.child(root, o, f"piece_{i}_{j}", 0.0009, "cardboard", (p[0], p[1], 0), (0, 0, r.uniform(0, 360)), "puzzle piece")
    return root

KINDS = {f.__name__: f for f in (cards, deck, hand, card, dice, board_game, puzzle_box, puzzle)}
def build(ctx, seed=0, kind="board_game", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("game_" + kind), **p)
