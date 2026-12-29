"""Paper of the study and the office that belongs to the bridge, the taxes and the piano lessons. kind:
lying, origin in the middle of the underside, top of the page to +Y:
  plan_a    general plan of the Mill Street Bridge, 610 x 457 mm, notes in red and pencil. Was folded twice. `free` = the corner (sx, sy) that curls up, the other three lie flat (weights go there)
  plan_b    joint L6, 11 x 17 in, long side along X
  sketch_a  pencil sketch of the gusset plate, letter        sketch_b  the porch step on squared paper, 140 x 216 mm
  practice  Nora's practice table, letter                     receipt   tax receipt, letter, was folded in three for an envelope
  testpage  the test page that jammed: folded like an accordion near its lower end by the rollers, 210 mm long now
  lesson    Jess's pad with the lessons of the week, 5 x 8 in, 7 mm thick
  stickers  the sheet of Bravo stickers, 100 x 150 mm, a corner turned up
  tuner     card of the piano tuner, 89 x 51 mm
  flash     note card for the little ones, 63 x 89 mm; n = 0 the note F, 1 the note C, down=True: the blue back with the answer is up
  program   standing, card of the recital in May, 140 x 216 mm, folded, open by 50 degrees; origin in the middle under it, the title looks to -Y
hanging, origin in the middle of the upper edge on the surface, front to -Y:
  wall      n = plan_b, sketch_a, practice, sketch_b, thanks (drawing of the pupils, 279 x 216 mm), clip (cut out of the Courier, 112 x 158 mm) ...: held by masking tape at its corners; loose = -1 or 1: that lower corner has come off
            fifths = circle of fifths, 11 x 17 in
  map       the map of Tarrow County, 914 x 610 mm, folded as a road map once, with pins on the bridges, the red string of the detour (loose since this morning) and Mark's notes; its lower right pin is gone
  licence   his licence of 2010 in a black frame, 376 x 312 mm; origin in the middle of its back on the wall, hangs crooked by `tilt` degrees
  note      sticky note 3 x 3 in, n = quarry, lunch, bolts, pw, coat, fsharp (Jess, on the piano), theo (his question, Mark's answer)"""
from ls_common import ATLAS2, PAPER, RAD, Kit, bend, dogear, hl, join, json, lay, limp, math, move, np, paint, prop, random, reading, rest, size_of, slab  # noqa: F401
META = {"id": "ls_paper", "size": [0.432, 0.279, 0.013], "room": "f2_office"}

NAME = {"plan_a": "bridge plan", "plan_b": "plan of a joint", "sketch_a": "pencil sketch", "sketch_b": "porch sketch", "practice": "practice table", "receipt": "tax receipt", "testpage": "test page", "lesson": "lesson pad", "stickers": "sticker sheet", "thanks": "drawing of Room 12", "clip": "newspaper clipping", "tuner": "card of the tuner", "fifths": "circle of fifths"}
BOND = 0.080                                                                                        # kg per square metre
step = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))

def flat(ctx, root, kind, fn, nx, ny, back="paper", t=0.00022, top=0.0012, lift=0.0, **more):
    """One sheet that lies: fn(x, y) -> (x, y, z). The collider is a plate of 1.2 mm, what lies on the sheet rests on it. lift: the sheet that one sees lies that much over the bottom of the plate."""
    w, h = size_of(kind); o = rest(slab(ctx, kind, w, h, kind, back, fn=fn, nx=nx, ny=ny, t=t)); o = move(o, (0, 0, lift)) or o; o.parent = root; ctx.col(root, (w - 0.006, h - 0.006, top), (0, 0, top / 2))
    return prop(ctx, root, more.pop("mass", round(w * h * BOND + 0.0004, 4)), "paper", NAME[kind], behavior=PAPER, **{**reading(0.30 + 0.30 * max(w, h), 60), **more})

def plan_a(ctx, root, seed, free=(1, -1), **_):
    w, h = size_of("plan_a"); L = limp(seed, 0.0004, 7)
    def fn(x, y):
        z = L(x, y) + 0.0030 * np.exp(-np.abs(y) / 0.012) * (1 - step((np.abs(x) - 0.20) / 0.10)) + 0.0020 * np.exp(-np.abs(x) / 0.010) * (1 - step((np.abs(y) - 0.14) / 0.08))          # the two old folds stand up a little, not at the weights
        return x, y, dogear(x, y, z + 0.0050 * step((y * free[1] - 0.150) / 0.078) * np.exp(-(x / 0.10) ** 2), free[0] * w / 2, free[1] * h / 2, 0.115, 0.027)
    return flat(ctx, root, "plan_a", fn, 26, 20, top=0.0022, lift=0.0010)            # 22 g under 700 g of mug, tape and bolt: the solver presses it 1.1 mm into the floor

def plan_b(ctx, root, seed, **_):
    L = limp(seed, 0.0008, 9); return flat(ctx, root, "plan_b", lambda x, y: (x, y, L(x, y) + 0.0040 * np.exp(-np.abs(x) / 0.016) + 0.012 * step((np.abs(x) - 0.13) / 0.09) ** 2), 26, 10)

def sketch_a(ctx, root, seed, **_):
    L = limp(seed, 0.0006, 11); return flat(ctx, root, "sketch_a", lambda x, y: (x, y, dogear(x, y, L(x, y) + 0.35 * y * y, 0.108, 0.1395, 0.05, 0.011)), 8, 14)

def sketch_b(ctx, root, seed, **_):
    L = limp(seed, 0.0005, 14); return flat(ctx, root, "sketch_b", lambda x, y: (x, y, dogear(x, y, L(x, y), -0.07, -0.108, 0.045, 0.009)), 7, 11)

def practice(ctx, root, seed, **_):
    L = limp(seed, 0.0006, 10); return flat(ctx, root, "practice", lambda x, y: (x, y, dogear(x, y, L(x, y) + 0.25 * x * x, 0.108, -0.1395, 0.06, 0.013)), 9, 12)

def receipt(ctx, root, seed, **_):
    """Folded in three, opened again: the upper third stands up 9 degrees, the lower one 6."""
    L = limp(seed, 0.0004, 12); f = bend([(0.0465, 9, 0.0020), (-0.0465, 6, 0.0020)], None, 0.30, 0.0)
    def fn(x, y): a, z = f(y); return x, a, z + L(x, y)
    return flat(ctx, root, "receipt", fn, 6, 18)

def testpage(ctx, root, seed, **_):
    """43 rows: every 2 rows (12.98 mm) a fold of the accordion, sharper on the right side, where the rollers pulled harder."""
    w, h = size_of("testpage"); d = h / 43; at = [-h / 2 + d * i for i in (6, 8, 10, 12, 14, 16, 18)]; L = limp(seed, 0.0011, 17); turn = (1, -2, 2, -2, 2, -2, 1)                   # sums to 0: flat before and behind
    low, high = [bend([(s, q * a, 0.0006) for s, q in zip(at, turn)], None, h, h * 0.4, 3000) for a in (34, 63)]
    def fn(x, y):
        u = x / w + 0.5; (a0, z0), (a1, z1) = low(y), high(y); return x + 0.004 * u * np.sin(y * 60), a0 * (1 - u) + a1 * u, z0 * (1 - u) + z1 * u + L(x, y)
    o = rest(slab(ctx, "testpage", w, h, "testpage", "paper", fn=fn, nx=8, ny=43)); lo, hi = [min(v.co.y for v in o.data.vertices), max(v.co.y for v in o.data.vertices)]; m = (lo + hi) / 2; move(o, (0, -m, 0)); o.parent = root; hl_ = hi - lo
    y0, y1 = low(np.array(at[0]))[0] * 0.5 + high(np.array(at[0]))[0] * 0.5 - m, low(np.array(at[-1]))[0] - m
    ctx.col(root, (w - 0.006, hl_ - 0.006, 0.0014), (0, 0, 0.0007)); ctx.col(root, (w - 0.030, float(y1 - y0), 0.0085), (0, float(y0 + y1) / 2, 0.00425))
    return prop(ctx, root, round(w * h * BOND, 4), "paper", NAME["testpage"], behavior=PAPER, **reading(0.38, 60))

def lesson(ctx, root, seed, **_):
    """40 sheets glued at the top on grey board; the first sheet curls up at its lower right corner."""
    w, h = size_of("lesson"); t = 0.0068; L = limp(seed, 0.0002, 12)
    P = [slab(ctx, "block", w, h, "s_yellow", "pad_back", "s_yellow", t=t, nx=2, ny=3, r=0.0012), slab(ctx, "sheet", w - 0.0006, h - 0.0006, "lesson", "s_yellow", "s_yellow", nx=9, ny=14, fn=lambda x, y: (x, y, dogear(x, y, t + 0.0001 + L(x, y) * step((h / 2 - y) / 0.05), w / 2, -h / 2, 0.085, 0.015)))]
    o = join(P, "pad", root); ctx.col(root, (w, h, t), (0, 0, t / 2)); return prop(ctx, root, 0.125, "paper", NAME["lesson"], behavior=PAPER, **reading(0.34, 60))

def stickers(ctx, root, seed, **_):
    L = limp(seed, 0.0003, 14); return flat(ctx, root, "stickers", lambda x, y: (x, y, dogear(x, y, L(x, y) + 0.5 * y * y, -0.05, 0.075, 0.040, 0.010)), 6, 9, "sheet_white", 0.00026)

def tuner(ctx, root, seed, **_):
    return flat(ctx, root, "tuner", lambda x, y: (x, y, 0.9 * x * x), 4, 2, "label", 0.00032, 0.0012, mass=0.0019)

def wall(ctx, root, seed, n="plan_b", loose=0, **_):
    """Sheet with four strips of masking tape. Its middle stands 3 mm off the wall, a loose corner 20 to 30 mm."""
    w, h = size_of(n); r = random.Random(seed * 61 + len(n)); big = max(w, h); k = r.uniform(0.7, 1.2)
    def off(x, z):                                                                                  # metres in front of the wall at (x, z), z = 0 upper edge, -h lower edge
        v = -z / h; b = 0.0006 + 0.0034 * k * np.sin(np.clip(v, 0, 1) * math.pi) * (0.7 + 0.3 * np.cos(x / w * 5 + seed)) * np.clip(1 - (np.abs(x) / (w / 2)) ** 6, 0, 1) + 0.0018 * step((v - 0.75) / 0.25) * np.cos(x / w * math.pi)
        return b if not loose else b + 0.105 * big * np.clip(1 - np.hypot(x - loose * w / 2, z + h) / (0.36 * big), 0, 1) ** 1.8
    P = [slab(ctx, "sheet", w, h, n, "paper", fn=lambda x, y: (x, -off(x, y - h / 2), y - h / 2), nx=max(6, round(w / 0.026)), ny=max(8, round(h / 0.024)))]; tp = "tape2" if n in ATLAS2 else "tape"
    for sx in (-1, 1):
        for low in (0, 1):
            if low and sx == loose: continue
            tl, tw, a = 0.024 * r.uniform(1.9, 2.8), 0.024, RAD(sx * (1 if low else -1) * r.uniform(24, 60)); c, s = math.cos(a), math.sin(a); cx, cz = sx * (w / 2 - r.uniform(0.001, 0.006)), -(h - 0.004) if low else -r.uniform(0.002, 0.007)
            def fn(x, y, c=c, s=s, cx=cx, cz=cz):
                X, Z = cx + x * c - y * s, cz + x * s + y * c; ins = step(np.minimum(np.minimum(w / 2 - np.abs(X), -Z), Z + h) / 0.0025 + 1.0); return X, -(0.00025 + (off(X, Z) + 0.0003) * ins), Z     # on the wall outside the sheet, on the sheet inside
            P.append(slab(ctx, "tape", tl, tw, tp, tp, tp, t=0.00012, fn=fn, nx=9, ny=4))
    join(P, "sheet", root); ctx.col(root, (w - 0.006, 0.0012, h - 0.006), (0, -0.0011, -h / 2))
    return prop(ctx, root, round(w * h * BOND + 0.0008, 4), "paper", NAME[n], behavior=["gadget_stuck", "use_target"], hang=[0, 0, 0], **reading(0.26 + 0.5 * big, -12, round(0.45 * h - 0.10, 3)))

def note(ctx, root, seed, n="quarry", **_):
    """3 x 3 in: 15 mm of glue at the top hold it flat, below it curls away by 8 to 20 mm."""
    a = 0.0762; r = random.Random(seed * 3 + len(n)); q, sk = r.uniform(5, 12), r.uniform(-0.25, 0.25); f = bend((), lambda s: q * np.clip((0.022 - s) / 0.06, 0, 1) ** 0.8, 0.1, 0.036); back = {"lunch": "s_orange", "fsharp": "s_orange", "pw": "s_green", "coat": "s_pink"}.get(n, "s_yellow")
    def fn(x, y): Y, Z = f(y + sk * x * 0.4 * (y < 0.02)); return x, -(Z + 0.0003), y + (Y - y) * 0.9 - a / 2
    slab(ctx, "note", a, a, "s_" + n, back, back, fn=fn, nx=5, ny=12, parent=root); ctx.col(root, (a - 0.004, 0.0012, a - 0.004), (0, -0.0012, -a / 2))
    return prop(ctx, root, 0.0009, "paper", "note", behavior=["gadget_stuck", "use_sticky", "use_target"], hang=[0, 0, 0], **reading(0.30, -14, -0.07))

def flash(ctx, root, seed, n=0, down=False, **_):
    a = "fl_f" if n % 2 == 0 else "fl_c"; top, back = ("fl_g", a) if down else (a, "fl_g"); w, h = size_of(a); c = 1.1 + 0.5 * (seed % 3)
    o = rest(slab(ctx, "card", w, h, top, back, "card2", t=0.00040, r=0.0040, nx=4, ny=5, fn=lambda x, y: (x, y, c * (0.4 * x * x + y * y)))); o.parent = root; ctx.col(root, (w - 0.004, h - 0.004, 0.0014), (0, 0, 0.0007))
    return prop(ctx, root, 0.0024, "paper", "note card", behavior=PAPER, **reading(0.26, 60))

def program(ctx, root, seed, **_):
    """Two leaves from the spine at the left; the front one goes 14 degrees to the reader, the back one 36 away. Heavy paper, each leaf bends 2 mm."""
    w, h = size_of("program"); sx, sy = -0.0640, -0.0110; P = []
    for a, top, back in ((-14.0, "program", "cream2"), (36.0, "cream2", "cream2")):
        c, s = math.cos(RAD(a)), math.sin(RAD(a)); b = 0.0020 if a < 0 else -0.0024
        def fn(x, y, c=c, s=s, b=b): u = x + w / 2; q = b * np.sin(u / w * math.pi); return sx + u * c + q * s, sy + u * s - q * c, y + h / 2
        P.append(slab(ctx, "leaf", w, h, top, back, "cream2", t=0.00030, nx=6, ny=2, fn=fn)); ctx.col(root, (w, 0.0014, h), (sx + w / 2 * c, sy + w / 2 * s, h / 2), (0, 0, a))
    join(P, "program", root); return prop(ctx, root, 0.0135, "paper", "recital program", behavior=PAPER, **reading(0.36, -10, 0.0))

PINS = {"pin_blue": (403, 406, 412, 420, 423, 428, 432, 444, 451, 455), "pin_red": (415, 424, 437), "pin_yellow": (422, 429, 446, 457), "pin_green": (418,)}          # seen this year, needs work, photos, open again
def county_map(ctx, root, seed, **_):
    """Folds at 228, 457 and 686 mm and at half the height: the first and the third stand 5 mm off the wall, where it is pinned it lies on it."""
    w, h = size_of("map"); J = json.load(open(f"{hl.ROOT}/assets-src/generated/d_life_study_office/map.json", encoding="utf-8")); B = {b["n"]: (b["x"] / 1000 - w / 2, -b["y"] / 1000) for b in J["bridges"]}; r = random.Random(seed + 7)
    def off(x, z):
        v = -z / h; q = (x + w / 2) / (w / 4); zig = 1 - np.abs(np.mod(q, 2) - 1); return 0.0006 + 0.0048 * zig * (0.35 + 0.65 * np.sin(np.clip(v, 0, 1) * math.pi) ** 0.6) + 0.0022 * np.exp(-np.abs(v - 0.5) / 0.03) + 0.0012 * np.sin(v * math.pi) + 0.034 * np.clip(1 - np.hypot(x - w / 2, z + h) / 0.200, 0, 1) ** 1.8
    k = Kit(ctx, seed); k.add(slab(ctx, "sheet", w, h, "map", "paper", nx=32, ny=16, fn=lambda x, y: (x, -off(x, y - h / 2), y - h / 2)))
    def pin(x, z, m, out=0.0088):
        y = -float(off(np.array(x), np.array(z))); d = (r.uniform(-0.0014, 0.0014), r.uniform(-0.0012, 0.0012)); k.rod((x, y + 0.0002, z), (x + d[0], y - out, z + d[1]), 0.00045, "steel2", 4, 0); k.ball(0.0031, (x + d[0], y - out, z + d[1]), m, 8); return x + d[0] * 0.5, y - out * 0.5, z + d[1] * 0.5
    for m, ns in PINS.items():
        for n in ns: pin(*B[n], m)
    for x, z in ((-w / 2 + 0.012, -0.010), (w / 2 - 0.013, -0.011), (-w / 2 + 0.010, -h + 0.013)): pin(x, z, "pin_white", 0.0060)
    # the detour of two years: State Route 39, 214 to Maple Grove, across to Halden and back on 7. He pulled the last pin this noon, the string hangs down from Halden
    q = [pin(x / 1000 - w / 2, -y / 1000, "pin_white") for x, y in ((266, 307), (384, 122), (471, 190))]; a, b, c = q; hang = [(c[0] + 0.0030 * math.sin(i * 0.9) + 0.0011 * i, c[1] - 0.0010, c[2] - 0.0125 * i) for i in range(1, 12)]; e = hang[-1]
    mid = lambda p, s, d: tuple((p[i] + s[i]) / 2 - (d if i == 2 else 0) for i in range(3)); k.tube(hl.catmull([a, mid(a, b, 0.0035), b, mid(b, c, 0.0020), c, *hang[::2], (e[0] + 0.006, e[1], e[2] - 0.004), (e[0] + 0.012, e[1] - 0.002, e[2] + 0.005), (e[0] + 0.008, e[1] - 0.003, e[2] + 0.011)], 2), 0.00065, "thread_red", 4)
    k.done("map", root); ctx.col(root, (w - 0.006, 0.0014, h - 0.006), (0, -0.0016, -h / 2)); return prop(ctx, root, 0.060, "paper", "county map", behavior=["gadget_stuck", "use_target"], hang=[0, 0, 0], **reading(0.62, -12, 0.20))

def licence(ctx, root, seed, tilt=0.8, **_):
    w, h = size_of("licence"); W, H, f, d = 0.376, 0.312, 0.0125, 0.0180; e = hl.empty("tilt", (0, 0, 0), root, (0, tilt, 0)); k = Kit(ctx, seed)
    for s in (-1, 1): k.box((-W / 2, -d, s * H / 2), (W / 2, -0.0012, s * (H / 2 - f)), "metal_black", 0.0010, 1); k.box((s * W / 2, -d + 0.0002, -H / 2 + f - 0.0004), (s * (W / 2 - f), -0.0012, H / 2 - f + 0.0004), "metal_black", 0.0010, 1)
    k.box((-W / 2 + f - 0.002, -0.0105, -H / 2 + f - 0.002), (W / 2 - f + 0.002, -0.0030, H / 2 - f + 0.002), "mat2", 0, 1); k.add(slab(ctx, "print", w, h, "licence", "paper", nx=2, ny=2, t=0.0002, fn=lambda x, y: (x, 0 * x - 0.0106, y + 0.004))); k.done("frame", e)
    g = hl.box("glass", (W - 2 * f, 0.0016, H - 2 * f), (0, 0, 0), ctx.mat("glass_thin"), None, 0, 1); hl.update(); move(g, (0, -0.0140, 0)); g.parent = e; ctx.col(root, (W, d - 0.001, H), (0, -d / 2 - 0.0006, 0)); return prop(ctx, root, 1.10, "wood", "framed licence", hang=[0, 0, round(H / 2 - 0.020, 4)], breakable=True, **reading(0.55, 0, 0.0))

KIND = {f.__name__: f for f in (plan_a, plan_b, sketch_a, sketch_b, practice, receipt, testpage, lesson, stickers, tuner, wall, note, flash, program, licence)}; KIND["map"] = county_map
def build(ctx, seed=0, kind="plan_b", **p):
    return KIND[kind](ctx, ctx.root("ls_" + kind), seed, **p)
