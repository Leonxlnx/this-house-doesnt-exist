"""Paper of the office. Every sheet is a thing of its own that can be crumpled, written on and cut (use_paper, use_target). kind:
deck    print of the bridge deck, 11 x 17 in, with the red circles of the inspector; was folded once, one corner up. Long side along X.
bus     page n (0, 1) of the bus plan, letter, top of the page to +Y
catalog Field & Furrow seed catalog, open, lying on its back: 40 x 26 cm, two pages printed, leaves stand up in the fold
ream    pack of paper, torn open at one end (long side along X, the opening at +X), a third used
roll    rolled plans with a rubber band, along X, n = 0 (62 cm, thick), 1 (45 cm, thin). stand=True: upright
print   framed drawing of the bridge from 1928, 50 x 34 cm. Origin: middle on the wall, front -Y
photo   the four of them on the closed bridge, 6 x 4 in in a thin black frame that stands on the desk, a little dust on its top edge
sticky  yellow note stuck to something, n = 0 "review 7/31", 1 "crown!!", 2 "page 3 is STUCK (not me) N". Origin: middle of its upper edge on the surface, front -Y"""
import numpy as np
import hl
from office_common import ATLAS, PAPER, Kit, bend, dk, join, limp, math, move, np_mesh, prop, random, rest, slab
META = {"id": "office_paper", "size": [0.279, 0.216, 0.012], "room": "f2_office"}

def lying(ctx, root, o, w, h, t, mass, name, **more):
    rest(o); o.parent = root; ctx.col(root, (w - 0.004, h - 0.004, max(t, 0.0012)), (0, 0, max(t, 0.0012) / 2)); return prop(ctx, root, mass, "paper", name, behavior=PAPER, **more)

def deck(ctx, seed, n):
    root = ctx.root("deck_print"); L = limp(seed, 0.0010, 9); f = bend([(0.004, 9, 0.003)], lambda s: 0.9 * np.sin(s * 9), 0.45)            # one fold across the middle, pressed flat again
    def fn(x, y): a, z = f(x); return a, y, np.abs(z) * 0.55 + L(x, y) + 0.030 * np.clip((x + y * 0.8 - 0.235) / 0.090, 0, 1) ** 1.8
    return lying(ctx, root, slab(ctx, "sheet", 0.432, 0.279, "deck", fn=fn, nx=26, ny=14), 0.432, 0.279, 0.001, 0.0125, "bridge plan", **dk.reading(0.42, 58))

def bus(ctx, seed, n):
    root = ctx.root("bus_plan"); L = limp(seed + n, 0.0005, 12); c = 0.85 + 0.35 * n                             # a laser printer leaves a curl along the way of the paper
    def fn(x, y): return x, y, 0.5 * c * (y * y) + L(x, y)
    return lying(ctx, root, slab(ctx, "sheet", 0.2159, 0.2794, f"bus{n % 2 + 1}", fn=fn, nx=6, ny=14), 0.216, 0.279, 0.001, 0.0046, "bus plan", **dk.reading(0.38, 62))

def catalog(ctx, seed, n):
    root = ctx.root("catalog"); P = []; r = random.Random(seed)
    def side(s, lift, amp):                                     # a page falls from the staples in an arch and lies flat towards its edge
        def fn(x, y): d = (x * s + 0.100); return x + s * 0.100, y, lift * np.exp(-d / 0.020) * (d / 0.006).clip(0, 1) + amp * np.sin(np.clip(d / 0.2, 0, 1) * math.pi) * (1 + 0.25 * np.sin(y * 9 + s)) + 0.0002
        return fn
    P.append(slab(ctx, "left", 0.200, 0.260, "cat_l", "paper", fn=side(-1, 0.0060, 0.0050), t=0.0026, nx=14, ny=6, lines=False)); P.append(slab(ctx, "right", 0.200, 0.260, "cat_r", "paper", fn=side(1, 0.0070, 0.0075), t=0.0034, nx=14, ny=6))
    # three leaves that do not lie down
    for i, a in enumerate((16, 27, 41)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); curl = 9 + 6 * i
        def fn(x, y, c=c, s=s, curl=curl): d = x + 0.100; b = d - 0.0 ; z = d * s * np.exp(-d * curl * 0.42) + 0.0075; return d * (c * 0.6 + 0.4), y, z + 0.0012 * np.sin(y * 13 + i)
        P.append(slab(ctx, "leaf", 0.196, 0.258, "cat_r", "cat_l", fn=fn, nx=10, ny=6))
    o = join(P, "catalog"); rest(o); o.parent = root; ctx.col(root, (0.396, 0.256, 0.0070), (0, 0, 0.0035)); return prop(ctx, root, 0.118, "paper", "garden catalog", behavior=PAPER, **dk.reading(0.42, 60))

def ream(ctx, seed, n):
    """216 x 279 x 52 mm when full; the wrapper is torn at +X and folded back, the sheets have slid a little."""
    root = ctx.root("paper_pack"); k = Kit(ctx, seed); w, d, t = 0.279, 0.216, 0.034; r = k.rng; L = limp(seed, 0.0006, 10)
    for i in range(4): a, b = 0.0008 + i * t / 4, 0.0004 + (i + 1) * t / 4; k.box((-w / 2 + 0.003 + r.uniform(0, 0.004), -d / 2 + 0.002 + r.uniform(-0.001, 0.001), a), (w / 2 + r.uniform(0, 0.005), d / 2 - 0.002 + r.uniform(-0.001, 0.001), b), "paper_edge", 0.0004, 1)
    k.add(slab(ctx, "top", w, d, "paper", fn=lambda x, y: (x + 0.004, y, t + 0.0009 + L(x, y) + 0.010 * np.clip((x - 0.09) / 0.05, 0, 1) ** 2 * np.clip(y / 0.1, 0, 1)), nx=10, ny=6))
    ex = 0.052                                                  # the wrapper reaches to here, its edge is torn
    def wrap(x, y): u = (x / 0.196); return x - w / 2 + 0.098 + 0.004 * np.sin(y * 85) * (u > 0.42) + 0.0025 * np.sin(y * 210) * (u > 0.42), y, t + 0.0022 + 0.017 * np.clip((x - 0.060) / 0.038, 0, 1) ** 1.6 + 0.0008 * np.sin(x * 60 + y * 25)
    k.add(slab(ctx, "wrapper", 0.196, d + 0.002, "ream", "paper", fn=wrap, nx=12, ny=12, crop=(0, 0, 0.70, 1)))
    for s in (-1, 1): k.box((-w / 2 - 0.0006, s * (d / 2 + 0.0008), 0.0002), (ex - 0.005 * (s + 1), s * (d / 2 + 0.0002), t + 0.0026), "p_white", 0.0002, 1)
    k.box((-w / 2 - 0.0012, -d / 2 - 0.0008, 0.0002), (-w / 2 - 0.0004, d / 2 + 0.0008, t + 0.0026), "p_teal", 0.0002, 1); k.done("pack", root); ctx.col(root, (w + 0.004, d, t + 0.002), (0, 0, (t + 0.002) / 2)); return prop(ctx, root, 1.55, "paper", "printer paper")

def roll(ctx, seed, n, stand=False):
    root = ctx.root("plans"); LL, R0 = ((0.620, 0.031), (0.455, 0.022))[n % 2]; k = Kit(ctx, seed); r = random.Random(seed + n); turns = 3.2; m = 64; V, F, UV = [], [], []; xs = np.linspace(-LL / 2, LL / 2, 7); out = 1.0
    for j, x in enumerate(xs):                                  # a spiral: the outer turns are a little loose at the ends
        e = (abs(x) / (LL / 2)) ** 2
        for i in range(m + 1): a = i / m * turns * 2 * math.pi; q = R0 - 0.0026 * (a / (2 * math.pi)) * (1 + 0.5 * e) - 0.0010 * e; V.append((x + 0.006 * math.sin(a * 0.5) * (j in (0, 6)), q * math.cos(a), q * math.sin(a)))
    for j in range(6):
        for i in range(m): f = [j * (m + 1) + i, (j + 1) * (m + 1) + i, (j + 1) * (m + 1) + i + 1, j * (m + 1) + i + 1]; F.append(f); UV += [(0, 0)] * 4
    o = np_mesh("plans", V, F, UV, None, None, 80); k.add(o, "paper"); hl.solidify(o, 0.0004, 0); hl.smooth(o, 80)
    x = r.uniform(-0.06, 0.10); k.tube([(x, (R0 + 0.0012) * math.cos(a), (R0 + 0.0012) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], 0.0011, "p_red" if n else "leather_tan", 6, closed=True)
    o = k.done("plans", root, (0, 0, R0 + 0.0026) if not stand else (0, 0, LL / 2 + 0.007), (0, 0, 0) if not stand else (0, 90, 0))
    if stand: ctx.col(root, (2 * R0, 2 * R0, LL), (0, 0, LL / 2))
    else: ctx.col(root, (LL, 1.5 * R0, 2 * R0), (0, 0, R0 + 0.0014)); ctx.col(root, (LL, 2 * R0, 1.4 * R0), (0, 0, R0 + 0.0014))
    return prop(ctx, root, 0.34 if n % 2 == 0 else 0.15, "paper", "rolled plans")

def framed(ctx, seed, n):
    root = ctx.root("bridge_print"); k = Kit(ctx, seed); W, H, w, d = 0.560, 0.410, 0.018, 0.020
    for s in (-1, 1): k.box((-W / 2, -d, s * (H / 2 - w / 2) - w / 2), (W / 2, -0.0010, s * (H / 2 - w / 2) + w / 2), "oak_furniture", 0.0015, grain="x"); k.box((s * (W / 2 - w / 2) - w / 2, -d, -H / 2 + w), (s * (W / 2 - w / 2) + w / 2, -0.0010, H / 2 - w), "oak_furniture", 0.0015, grain="z")
    k.box((-W / 2 + w - 0.002, -0.0080, -H / 2 + w - 0.002), (W / 2 - w + 0.002, -0.0040, H / 2 - w + 0.002), "p_white", 0, 1); k.print("print", 0.500, 0.340, (0.0005, -0.0081, 0.001), "-y", 0.0002, sw="p_cream"); k.done("frame", root)
    g = hl.box("glass", (W - 2 * w + 0.002, 0.0018, H - 2 * w + 0.002), (0, -0.0130, 0), ctx.mat("glass_thin"), root, 0); ctx.col(root, (W, d - 0.001, H), (0, -d / 2 - 0.0005, 0)); return ctx.hs(root, {"prop": True, "mass": 1.3, "mat": "wood", "collider": "compound", "name": "drawing of the bridge", "breakable": True, "hang": True})

def photo(ctx, seed, n):
    root = ctx.root("photo"); k = Kit(ctx, seed); W, H, t, a = 0.174, 0.124, 0.012, math.radians(13)
    for s in (-1, 1): k.box((-W / 2, 0, H / 2 + s * H / 2), (W / 2, t, H / 2 + s * (H / 2 - 0.012)), "p_soft", 0.0012); k.box((s * W / 2, 0, 0.012), (s * (W / 2 - 0.012), t, H - 0.012), "p_soft", 0.0012)
    k.box((-W / 2 + 0.010, 0.0045, 0.010), (W / 2 - 0.010, 0.0085, H - 0.010), "kraft", 0, 1); k.print("photo4", 0.152, 0.102, (0, 0.0044, H / 2), "-y", 0.0002); k.box((-0.075, 0.002, H), (0.040, 0.010, H + 0.0002), "p_grey" if "p_grey" in ATLAS else "p_light", 0, 1)
    k.box((-0.0140, 0.0080, 0.0760), (0.0140, 0.0122, 0.0860), "p_soft", 0.0006, 1)                                  # plate the strut is hinged on
    o = k.done("photo", root); o.data.transform(hl.Matrix.Rotation(-a, 4, "X")); g = hl.box("glass", (W - 0.022, 0.0014, H - 0.022), (0, 0.0030, H / 2), ctx.mat("glass_thin"), None, 0, 1); hl.update(); g.data.transform(hl.Matrix.Rotation(-a, 4, "X") @ hl.world(g)); g.matrix_basis = hl.Matrix.Identity(4); g.parent = root
    lift = t * math.sin(a); o.data.transform(hl.Matrix.Translation((0, -0.028, lift))); g.data.transform(hl.Matrix.Translation((0, -0.028, lift))); o.data.update(); g.data.update()
    # strut: hinge at two thirds of the height on the back, foot 62 mm behind the front edge
    y, z = 0.080 * math.sin(a) + t * math.cos(a) - 0.028, 0.080 * math.cos(a) - t * math.sin(a) + lift; k.bar((0, y, z), (0, 0.040, 0.0012), 0.046, 0.0022, "p_soft", (0, 1, 0.3), 0.0006); k.done("strut", root)
    ctx.col(root, (W, t, H), (0, -0.028 + H / 2 * math.sin(a) + t / 2 * math.cos(a), lift + H / 2 * math.cos(a) - t / 2 * math.sin(a)), (-math.degrees(a), 0, 0)); ctx.col(root, (0.046, 0.050, 0.030), (0, 0.017, 0.015)); return prop(ctx, root, 0.21, "wood", "family photo", breakable=True, **dk.reading(0.34, 0))

def sticky(ctx, seed, n):
    root = ctx.root("note"); r = random.Random(seed * 3 + n); a = 0.0762; q = r.uniform(5, 13); sk = r.uniform(-0.25, 0.25); f = bend((), lambda s: q * np.clip((0.022 - s) / 0.06, 0, 1) ** 0.8, 0.1, anchor=0.036)
    def fn(x, y): Y, Z = f(y + sk * x * 0.4 * (y < 0.02)); return x, y + (Y - y) * 0.9, Z
    o = slab(ctx, "note", a, a, ("sticky_a", "sticky_b", "sticky_c")[n % 3], ("p_yellow", "p_orange", "p_yellow")[n % 3], ("p_yellow", "p_orange", "p_yellow")[n % 3], fn=fn, nx=5, ny=12); rest(o); move(o, (0, -a / 2, 0.0002)); o = join([o], "note"); move(o, (0, 0, 0), (90, 0, 0)); o.parent = root
    ctx.col(root, (a - 0.004, 0.0012, a - 0.004), (0, -0.0012, -a / 2)); return prop(ctx, root, 0.0009, "paper", "note", behavior=["gadget_stuck", "use_sticky", "use_target"], hang=[0, 0, 0], **dk.reading(0.30, -14, -0.07))

def build(ctx, seed=0, kind="deck", n=0, stand=False):
    if kind == "roll": return roll(ctx, seed, n, stand)
    return {"deck": deck, "bus": bus, "catalog": catalog, "ream": ream, "print": framed, "photo": photo, "sticky": sticky}[kind](ctx, seed, n)
