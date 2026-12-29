"""Bathroom and handbag things. kind: hand_cream (art 0..1, stand), lip_balm (stand), hair_tie (n, color), hairbrush (color, even seeds lie bristles up), pill_bottle (art 0 amber, 1 white; lying), claw_clip (color), bobby_pin (n, color)."""
from small_home_common import *
META = {"id": "toiletries", "size": [0.06, 0.145, 0.04], "room": "f2_primary_bath"}

def hand_cream(ctx, k, root, art=0, stand=False, **_):
    L, N, s = 0.122, 30, k.seed; ts = np.linspace(0, 1, 13); used = k.r.uniform(0.25, 0.75); rings = []
    for t in ts:
        a = 0.0163 + 0.0112 * hl_step(t); b = 0.0163 * (1 - t) ** 0.62 + 0.0007; b *= 1 - used * 0.55 * math.exp(-((t - 0.62) / 0.26) ** 2); q = superellipse(a, b, N, 2.0 + 1.2 * t); rings.append(np.column_stack([q, np.full(N, 0.021 + L * t)]))
    o = loft("tube", rings); c = coords(o); t = (c[:, 2] - 0.021) / L; g = np.clip(t * 3, 0, 1) * np.clip((1 - t) * 6, 0, 1); front = np.clip(-c[:, 1] / 0.010, -1, 1)
    c[:, 1] += front * g * (0.0036 * creases(c, (28, 1, 30), s + 1, 0.35) + 0.0018 * noise(c, (50, 1, 40), s + 2)) - 0.012 * np.clip(t - 0.80, 0, 1) ** 1.3 * (1 if s % 2 else -0.4) * 3; c[:, 0] += 0.0022 * t * math.sin(s * 2.1); set_coords(o, c)
    k.pic(o, f"cream{art % 2}", "-y", rect=(-0.0275, 0.0275, 0.021, 0.021 + L), limit=0.0); k.pic(o, f"cream{art % 2}", "y", rect=(-0.0275, 0.0275, 0.021, 0.021 + L), limit=-0.0001, sub=(0, 0, 1, 1))
    ribs = [(0.0168 + 0.00035 * (i % 2)) for i in range(48)]; cap = loft("cap", [np.column_stack([np.array([[r * q * math.cos(2 * math.pi * i / 48), r * q * math.sin(2 * math.pi * i / 48)] for i, r in enumerate(ribs)]), np.full(48, z)]) for q, z in ((0.93, 0.0), (1.0, 0.0012), (1.0, 0.0205), (0.95, 0.0215))], angle=35); k.c(cap, ["white", "cream"][art % 2])
    o = hl.join([o, cap], "tube"); pose(o, (0, 0, 0) if stand else (-96.3, 0, 0)); center(o); join_at([o], "hand_cream", root); return k.prop(root, 0.03 + 0.055 * (1 - used), "plastic", "hand cream", strength=99)

def lip_balm(ctx, k, root, stand=False, **_):
    r = 0.0082; o = hl.lathe("body", [(0, 0), (r - 0.0006, 0), (r, 0.0006), (r, 0.0075), (r - 0.0005, 0.0079), (r - 0.0005, 0.0084), (r, 0.0088), (r, 0.0455), (r - 0.0004, 0.0459), (r - 0.0004, 0.0464), (r, 0.0468), (r, 0.0666), (r - 0.0009, 0.0675), (0, 0.0675)], n=24)
    k.c(o, "yellow"); k.wrap(o, "balm", 0.0088, 0.0455, faces=lambda n, c: (c[:, 2] > 0.0088) & (c[:, 2] < 0.0455)); pose(o, (0, 0, k.r.uniform(0, 90)) if stand else (-90, k.r.uniform(-60, 60), 0)); center(o); join_at([o], "lip_balm", root); return k.prop(root, 0.0095, "plastic", "lip balm")

def hair_tie(ctx, k, root, n=1, color=None, **_):
    for i in range(n):
        R = k.r.uniform(0.0195, 0.0235); e = k.r.uniform(0.78, 0.97); w = k.r.uniform(0, 6.28); rr = 0.0026; q = [(R * math.cos(a) * (1 + 0.05 * math.sin(3 * a + w)), R * e * math.sin(a) * (1 + 0.04 * math.sin(2 * a + w)), GAP + rr * 0.8 + 0.0009 * (1 + math.sin(2 * a + w))) for a in np.arange(26) / 26 * 2 * math.pi]
        o = hl.sweep("tie", q, hl.circle(rr, 7, rr * 0.8), closed=True); k.c(o, ["black", "brown", "blush", "teal", "navy"][(k.r.randrange(5) if color is None else color + i) % 5]); a = k.r.uniform(0, 6.28); d = 0 if n == 1 else 0.030 + 0.012 * i; k.child(root, o, f"hair_tie_{i}", 0.0016, "fabric", (d * math.cos(a + i * 2.4), d * math.sin(a + i * 2.4), 0), (0, 0, k.r.uniform(0, 360)), "hair tie")
    return root

def hairbrush(ctx, k, root, color=0, **_):
    ys = np.array([-0.115, -0.112, -0.09, -0.05, -0.022, -0.006, 0.012, 0.035, 0.062, 0.088, 0.106, 0.1145]); hw = np.array([0.004, 0.0085, 0.0105, 0.0125, 0.0100, 0.0100, 0.0205, 0.0310, 0.0350, 0.0310, 0.0190, 0.006]); ht = np.array([0.004, 0.0075, 0.0095, 0.0105, 0.0090, 0.0080, 0.0085, 0.0085, 0.0085, 0.0080, 0.0070, 0.004]); zc = np.array([-.002, -.002, -.003, -.004, -.002, 0, 0, -.001, -.0015, -.001, 0, 0.001])
    f = lambda a, y: np.interp(y, ys, a); Y = np.concatenate([[-0.115, -0.1143], np.linspace(-0.112, 0.110, 22), [0.1135, 0.1145]]); body = loft("body", [np.column_stack([superellipse(max(f(hw, y), 0.003), f(ht, y), 20, 2.3)[:, 0], np.full(20, y), superellipse(max(f(hw, y), 0.003), f(ht, y), 20, 2.3)[:, 1] + f(zc, y)]) for y in Y]); k.c(body, ["blackgloss", "tan"][color % 2])
    pad = hl.sphere("pad", 1, (0, 0.061, 0.0068), None, None, 24, (0.0275, 0.0445, 0.0062)); k.c(pad, ["rose", "blackmatte"][color % 2]); pins = []; tips = []
    for j in range(-6, 7):
        for i in range(-4, 5):
            x, y = (i + 0.5 * (j % 2)) * 0.0060, j * 0.0062; e = (x / 0.0255) ** 2 + (y / 0.0415) ** 2
            if e > 1: continue
            z = 0.0068 + 0.0062 * math.sqrt(max(0, 1 - (x / 0.0275) ** 2 - (y / 0.0445) ** 2)); d = Vector((x * 5.5 + k.r.gauss(0, 0.05), y * 3.2 + k.r.gauss(0, 0.05), 1)).normalized(); L = 0.0165; a = Vector((x, y + 0.061, z - 0.0006)); b = a + d * L; pins.append(hl.tube("pin", [a, b], 0.00055, n=3)); tips.append(hl.sphere("tip", 0.00105, b, n=5))
    p = k.c(hl.join(pins, "pins"), ["blackgloss", "tan"][color % 2]); t = k.c(hl.join(tips, "tips"), "black"); hairs = []
    for i in range(9): w = k.r.uniform(0, 6.28); c = [(0.017 * math.cos(w + q * 1.1) * k.r.uniform(0.5, 1.15), 0.061 + 0.030 * math.sin(w + q * 1.1) * k.r.uniform(0.6, 1.2), 0.0165 + k.r.uniform(-0.002, 0.008)) for q in range(6)]; hairs.append(hl.tube("hair", hl.catmull(c, 5), 0.00016, n=3))
    h = k.c(hl.join(hairs, "hairs"), "brown"); o = hl.join([body, pad, p, t, h], "brush"); up = k.seed % 2 == 0; pose(o, (0 if up else 180 - 10, 0, 0)); rest(o); center(o); join_at([o], "hairbrush", root); return k.prop(root, 0.088, "plastic", "hairbrush")

def pill_bottle(ctx, k, root, art=0, lying=False, **_):
    if art % 2 == 0:
        r, h = 0.0185, 0.0640; o = hl.lathe("vial", [(0, 0.0004), (r - 0.002, 0), (r, 0.0018), (r, h - 0.010), (r - 0.0014, h - 0.007), (r - 0.0014, h), (r - 0.0026, h), (r - 0.0026, 0.0022), (0, 0.0022)], mat=k.m("shm_amber"), n=32)
        cap = loft("cap", [np.column_stack([superellipse(q, q, 60) * (1 + 0.012 * (np.arange(60) % 3 == 0))[:, None], np.full(60, z)]) for q, z in ((0.0205, h - 0.0065), (0.0207, h - 0.0055), (0.0207, h + 0.0100), (0.0196, h + 0.0112))], angle=35); k.c(cap, "white"); P = [o, cap]
        lab = hl.lathe("label", [(r + 0.00012, 0.0085), (r + 0.00016, 0.0088), (r + 0.00016, 0.0505), (r + 0.00012, 0.0508)], n=32); k.wrap(lab, "rx", 0.0085, 0.0508, arc=318); k.c(lab, "label", faces=lambda n, c: np.abs(np.degrees(np.arctan2(c[:, 0], -c[:, 1]))) > 157); P.append(lab)
        for i in range(k.r.randint(5, 12)): a, q = k.r.uniform(0, 6.28), k.r.uniform(0.002, 0.0115); P.append(k.c(hl.sphere("pill", 1, (q * math.cos(a), q * math.sin(a), 0.0046 + 0.0042 * (i // 4)), None, None, 8, (0.0068, 0.0038, 0.0026)), "blush"))
        mass, nm = 0.032, "pill bottle"
    else:
        r, h = 0.0300, 0.0860; o = hl.lathe("bottle", hl.catmull([(0, 0.001), (r - 0.004, 0.0002), (r, 0.0035)], 4) + [(r, h - 0.014)] + hl.catmull([(r - 0.0005, h - 0.0115), (r - 0.0045, h - 0.0045), (0.0215, h - 0.0015), (0.0205, h + 0.002)], 4), n=36); k.c(o, "white"); k.wrap(o, "vitamin", 0.008, 0.074, arc=345, faces=lambda n, c: (c[:, 2] > 0.004) & (c[:, 2] < h - 0.012))
        lab = hl.lathe("label", [(r + 0.0001, 0.008), (r + 0.00022, 0.0083), (r + 0.00022, 0.0737), (r + 0.0001, 0.074)], n=36); k.wrap(lab, "vitamin", 0.008, 0.074, arc=360); P = [k.c(o, "white"), lab]
        cap = loft("cap", [np.column_stack([superellipse(q, q, 72) * (1 + 0.011 * (np.arange(72) % 2))[:, None], np.full(72, z)]) for q, z in ((0.0238, h + 0.0012), (0.0241, h + 0.002), (0.0241, h + 0.0172), (0.0228, h + 0.0188))], angle=35); P.append(k.c(cap, "orange")); mass, nm = 0.115, "vitamin bottle"
    o = hl.join(P, "bottle"); pose(o, (90, 0, 0) if lying else (0, 0, k.r.uniform(-25, 25))); rest(o) if lying else None; center(o); join_at([o], "pill_bottle", root); return k.prop(root, mass, "plastic", nm)

def claw_clip(ctx, k, root, color=0, **_):
    col = ["brown", "blackgloss", "cream"][color % 3]; P = []; W = 0.074
    for s in (-1, 1):
        g = []
        for a in np.linspace(math.radians(68), math.radians(-28), 9): g.append([(x * (1 - 0.10 * math.sin(max(0, a))), s * (0.0205 * math.cos(a) + 0.001), 0.0185 + 0.0165 * math.sin(a)) for x in np.linspace(-W / 2, W / 2, 9)])
        o = sheet("jaw", g if s < 0 else [q[::-1] for q in g], t=0.0024, angle=60); P.append(o)
        for i in range(6): x = (i - 2.5) * W / 6 + s * 0.0028; q = [(x, s * (0.0205 * math.cos(a) - 0.0005), 0.0185 + 0.0165 * math.sin(a)) for a in np.radians([-20, -45, -70, -95, -112])]; P.append(hl.sweep("tooth", q, hl.rounded_rect(0.0066, 0.0022, 0.0008, 1), up=(1, 0, 0), scale=[1.1, 1, 0.85, 0.6, 0.3]))
        P.append(hl.box("grip", (0.020, 0.0026, 0.0190), (0, s * 0.0080, 0.0405), None, None, 0.0010, rot=(s * 26, 0, 0)))
    P.append(hl.cyl("pin", 0.0024, 0.034, (0, 0, 0.0330), None, None, 0.0004, 12, axis="x", origin="center")); o = hl.join(P, "clip"); k.c(o, col); pose(o, (96, 0, 0)); rest(o); center(o); join_at([o], "claw_clip", root); return k.prop(root, 0.018, "plastic", "hair clip")

def bobby_pin(ctx, k, root, n=3, color=None, **_):
    """Hair pins as they lie about: a straight and a wavy leg, some pulled open."""
    r = k.r
    for i in range(n):
        g = r.choice((0.0006, 0.0010, 0.0035)); y = np.linspace(-0.0235, 0.0225, 12); wave = [(0.0016 + g + 0.0011 * math.sin((v + 0.0235) * 480) * (0 < j < 9) + 0.0010 * (j == 0), v, 0.0012) for j, v in enumerate(y)]; path = [(-0.0016, -0.0250, 0.0012), (-0.0016, 0.0, 0.0012), (-0.0016, 0.0225, 0.0012), (-0.0010, 0.0245, 0.0012), (0.0004 + g * 0.4, 0.0250, 0.0012), (0.0014 + g, 0.0240, 0.0012)] + wave[::-1]
        o = hl.sweep("pin", path, hl.rounded_rect(0.0014, 0.0007, 0.0002, 1), up=(1, 0, 0)); k.c(o, ["black", "brown"][(r.randrange(2) if color is None else color) % 2]); pose(o); center(o); a = i * 2.4 + r.uniform(-0.5, 0.5); d = 0 if n == 1 else 0.018 + 0.013 * i; k.child(root, o, f"bobby_pin_{i}", 0.0005, "metal_thin", (d * math.cos(a), d * math.sin(a), 0), (0, 0, r.uniform(0, 360)), "hair pin")
    return root

def hl_step(t): return t * t * (3 - 2 * t)
KINDS = {f.__name__: f for f in (hand_cream, lip_balm, hair_tie, hairbrush, pill_bottle, claw_clip, bobby_pin)}
def build(ctx, seed=0, kind="hand_cream", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("toiletries_" + kind), **p)
