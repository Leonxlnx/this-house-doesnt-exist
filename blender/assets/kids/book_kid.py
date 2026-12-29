"""Picture books of Theo and Nora, hardcover, boards 2.2 mm over a sewn block. title: late, bugs, machines, pelican, moon, sticky, atlas, trains (covers: sheet print of assets-src/generated/kid, sizes in kid_common.BOOKS), plain0 .. plain13 = early readers and older books in one colour with a stripe (sizes PLAIN).
pose stand: origin under the middle, spine to -Y, front cover to +X. pose flat: front cover up, read from -Y. pose open: 1001 Bugs open in the middle, face up, five paper bookmarks. pose down: open, face down, a tent with its spine up (put aside while reading).
Marks: late has a chewed corner, machines a spine of tape. size(title) = (width, height, thickness) metres for the layout. Behaviour use_book opens them in the hand."""
from kid_common import *
META = {"id": "book_kid", "size": [0.23, 0.23, 0.012], "room": "f2_kid"}
NAMES = {"late": "The Dinosaur Who Was Late", "bugs": "1001 Bugs", "machines": "Big Machines, Slow Machines", "pelican": "Captain Pelican", "moon": "The Moon Has a Mailbox", "sticky": "Why Is It Sticky?", "atlas": "My First Atlas of Everything", "trains": "Trains of the World"}
PLAIN = [((152, 229, 7), "kteal", "kcream"), ((152, 229, 6), "kred", "kwhite"), ((140, 210, 14), "kdark", "kgold"), ((203, 254, 9), "kgreen", "kyellow"), ((190, 190, 8), "ksky", "kwhite"), ((152, 229, 5), "korange", "kwhite"), ((178, 229, 16), "kbrown", "kcream"), ((216, 279, 8), "kyellow", "kblue"), ((130, 198, 19), "kpurple", "kwhite"), ((203, 203, 7), "kpink", "kcream"), ((152, 229, 6), "kblue", "kyellow"), ((229, 254, 11), "kmint", "kdark"), ((165, 235, 8), "klime", "kblack"), ((178, 254, 10), "kcream", "kred")]
B, OV = 0.0022, 0.0030                                                                    # board; how far it stands over the pages
def size(title): s = PLAIN[int(title[5:]) % len(PLAIN)][0] if title.startswith("plain") else BOOKS[title]["size"]; return tuple(v / 1000 for v in s)

def _closed(k, title):
    """Flat book, spine at x = 0, front cover up, z 0 .. t, y centred."""
    w, h, t = size(title); y0, y1 = -h / 2, h / 2; bite = title == "late"; eat = [(w - 0.0170, y0), (w - 0.0135, y0 + 0.0060), (w - 0.0070, y0 + 0.0075), (w - 0.0060, y0 + 0.0135)] + [(w, y0 + 0.0170)]   # the corner next to the reader's right thumb
    bd = lambda z: hl.extrude("board", [(0.0062, y0)] + (eat if bite else [(w, y0)]) + [(w, y1), (0.0062, y1)], B, (0, 0, z), None, None, 0.0004, 1); under, over = bake(bd(0)), bake(bd(t - B)); sp = bake(hl.box("spine", (0.0016, h, t - 0.0004), (0.0008, 0, t / 2), None, None, 0.0005, 1)); hinge = [bake(hl.box("joint", (0.0060, h - 0.0004, 0.0010), (0.0036, 0, z), None, None, 0, 1)) for z in (0.0013, t - 0.0013)]
    P = [under, over, sp] + hinge; block = bake(hl.extrude("pages", [(0.0016, y0 + OV)] + ([(w - 0.0190, y0 + OV), (w - 0.0150, y0 + 0.0070), (w - 0.0085, y0 + 0.0090), (w - 0.0072, y0 + 0.0150), (w - OV, y0 + 0.0180)] if bite else [(w - OV, y0 + OV)]) + [(w - OV, y1 - OV), (0.0016, y1 - OV)], t - 2 * B, (0, 0, B), None, None, 0, 1)); k.pic(block, "pages", "z", faces=lambda n, c: np.ones(len(n), bool))
    for look, a in (("-y", 0), ("y", 0), ("x", 1)): k.pic(block, "pages", look, rect=(-0.060 if not a else y0, 0.12 if not a else y1, B, t - B), sub=(0.05, 0.1, 0.95, 0.9))
    if title.startswith("plain"):
        _, c0, c1 = PLAIN[int(title[5:]) % len(PLAIN)]
        for p in P: k.c(p, c0)
        k.c(block, "kpaper"); zt = t / 2; a = 0.30 if int(title[5:]) % 2 else -0.26; P.append(k.c(bake(hl.box("stripe", (0.0012, h * 0.10, t - 0.0010), (0.0004, h * a, zt), None, None, 0, 1)), c1)); P.append(k.c(bake(hl.box("label", (w * 0.62, h * 0.20, 0.0004), (w * 0.53, h * 0.17, t + 0.00005), None, None, 0, 1)), c1)); return P + [block]
    cell = "book_" + title; tot = BOOKS[title]["back"] / 1000 + t + w; s0, s1 = BOOKS[title]["back"] / 1000 / tot, (BOOKS[title]["back"] / 1000 + t) / tot; f = (0, w, y0, y1); al = lambda n, c: np.ones(len(n), bool); q = (sp, *hinge)
    k.pic(over, cell, "z", rect=f, faces=al, sub=(s1, 0, 1, 1)); k.pic(under, cell, "-z", rect=f, faces=al, sub=(0, 0, s0, 1)); k.pic(sp, cell, "z", rect=(0, 0.002, y0, y1), faces=al, sub=((s0 + s1) / 2 - 0.002, 0, (s0 + s1) / 2 + 0.002, 1)); sv = coords(sp)
    lv, lf, lt, n = loops(sp); c = sv[lv]; uv = uv_get(sp); on = np.abs(n[lf][:, 0]) > 0.5; u0, v0, u1, v1 = RECT[cell]; uu = s0 + np.clip(c[:, 2] / t, 0, 1) * (s1 - s0); uv[on] = np.stack([u0 + uu * (u1 - u0), v0 + np.clip((c[:, 1] - y0) / h, 0, 1) * (v1 - v0)], 1)[on]; uv_set(sp, uv)
    for j, (o, s) in enumerate(zip(hinge, (s0, s1))): k.pic(o, cell, "-z" if j == 0 else "z", rect=(0, 0.008, y0, y1), faces=al, sub=((0, 0, s0, 1) if j == 0 else (s1, 0, min(1, s1 + 0.02), 1)))
    if title == "machines": P += [k.c(bake(hl.box("tape", s, p, None, None, 0, 1)), "ktape") for s, p in (((0.0005, h - 0.006, t + 0.0006), (-0.0002, 0.001, t / 2)), ((0.0190, h - 0.006, 0.0003), (0.0093, 0.001, t + 0.0001)), ((0.0160, h - 0.006, 0.0003), (0.0078, 0.001, -0.0001)))]
    return P + [block]

def _open(ctx, k, root, title="bugs", **_):
    """Spread 432 x 280: both halves of the block rise from the gutter, 6 mm at the fore edge, 11 mm at the highest. The boards lie flat below."""
    w, h, t = size(title); th = 0.0052; P = []; cell = "book_" + title; tot = BOOKS[title]["back"] / 1000 + t + w; s1 = (BOOKS[title]["back"] / 1000 + t) / tot; wp = w - OV - 0.002; x = np.linspace(0, 1, 13)
    top = lambda q: B + th + 0.0062 * np.sin(np.pi * np.clip(q, 0, 1) ** 0.55) * (1 - 0.35 * q) - 0.0040 * np.exp(-q * 14)
    for s in (-1, 1):
        o = hl.box("board", (w - 0.004, h, B), (s * (w / 2 + 0.004), 0, B / 2), None, None, 0.0004, 1); P.append(k.pic(o, cell, "-z", faces=lambda n, c: np.ones(len(n), bool), sub=(s1, 0, 1, 1) if s < 0 else (0, 0, s1 - t / tot, 1)))
        pts = [(s * 0.0006, B)] + [(s * (0.0006 + q * wp), float(top(q))) for q in x] + [(s * (wp + 0.0016), B)]; pts = pts if s > 0 else pts[::-1]; r = [[(a, y, z) for a, z in pts] for y in (-h / 2 + OV, h / 2 - OV)]; b = loft("half", r, angle=30); k.pic(b, "pages", "z", faces=lambda n, c: np.ones(len(n), bool)); P.append(k.pic(b, "bugpage", "z", rect=(-w, w, -h / 2, h / 2), faces=lambda n, c: (n[:, 2] > 0.25) & (c[:, 2] > B + 0.001)))
    P.append(k.c(hl.box("gutter", (0.010, h, 0.0012), (0, 0, 0.0008), None, None, 0, 1), "kdark"))
    for i, (px, c, ln, a) in enumerate(((-0.150, "sgreen", 0.021, 3), (-0.071, "sorange", 0.013, -4), (0.046, "sred", 0.026, 5), (0.121, "syellow", 0.017, -2), (0.139, "sblue", 0.030, 7))): P.append(k.c(hl.box("mark", (0.0170, 0.030 + ln, 0.0003), (px, h / 2 - OV - 0.030 + (0.030 + ln) / 2, 0.0052 + 0.0008 * i), None, None, 0, 1, (0, 0, a)), c))
    o = k.one(root, P, "book_bugs_open", w * h * t * 720, "cardboard", NAMES[title], cols=[((2 * w, h, B), (0, 0, B / 2 + GAP)), *[((w - 0.012, h - 0.008, 0.0088), (s * w / 2, 0, B + 0.0044 + GAP)) for s in (-1, 1)]]); return o

def _down(ctx, k, root, title="pelican", **_):
    """Lies face down, half open: each side slopes from the spine to the fore edge."""
    w, h, t = size(title); a = 9.0; cell = "book_" + title; tot = BOOKS[title]["back"] / 1000 + t + w; s0, s1 = BOOKS[title]["back"] / 1000 / tot, (BOOKS[title]["back"] / 1000 + t) / tot; Q = []; r = RAD(a); zs = (w - 0.003) * math.sin(r) + 0.5 * t * math.cos(r)
    for s in (-1, 1):
        b = hl.box("board", (w - 0.004, h, B), (s * w / 2, 0, -B / 2), None, None, 0.0004, 1); k.pic(b, cell, "z", faces=lambda n, c: np.ones(len(n), bool), sub=(s1, 0, 1, 1) if s > 0 else (0, 0, s0, 1)); p = k.pic(hl.box("pages", (w - 0.006, h - 2 * OV, t / 2 - B), (s * (w / 2 - 0.001), 0, -B - (t / 2 - B) / 2), None, None, 0, 1), "pages", "z", faces=lambda n, c: np.ones(len(n), bool))
        for o in (b, p): bake(o); o.data.transform(Matrix.Translation((0, 0, zs)) @ Matrix.Rotation(s * r, 4, "Y")); o.data.update(); Q.append(o)
    e = hl.box("spine", (0.0070, h, 0.0016), (0, 0, zs - 0.0006), None, None, 0.0005, 1); Q.append(k.pic(e, cell, "z", faces=lambda n, c: np.ones(len(n), bool), sub=(s0, 0, s1, 1)))
    return k.one(root, Q, "book_down", w * h * t * 720, "cardboard", NAMES[title], cols=[((w, h, t / 2), (s * w / 2 * math.cos(r) - s * math.sin(r) * t / 4, 0, zs - w / 2 * math.sin(r) - t / 4 * math.cos(r) + 0.0012), (0, s * a, 0)) for s in (-1, 1)])

def build(ctx, seed=0, title="late", pose="stand"):
    k = K(ctx, seed); root = ctx.root(f"book_kid_{title}_{pose}")
    if pose in ("open", "down"): return (_open if pose == "open" else _down)(ctx, k, root, title)
    w, h, t = size(title); o = hl.join(_closed(k, title), "book"); M = Matrix(((0, 0, 1, -t / 2), (1, 0, 0, -w / 2), (0, 1, 0, h / 2), (0, 0, 0, 1))) if pose == "stand" else Matrix.Translation((-w / 2, 0, 0)); o.data.transform(M); o.data.transform(Matrix.Translation((0, 0, GAP - coords(o)[:, 2].min()))); o.data.update(); join_at([o], "book_body", root)
    ctx.col(root, (t, w, h) if pose == "stand" else (w, h, t), (0, 0, (h if pose == "stand" else t) / 2 + GAP)); return k.prop(root, w * h * t * 720, "cardboard", NAMES.get(title, "book"), "compound", behavior="use_book", inside="text")
