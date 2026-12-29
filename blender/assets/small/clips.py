"""Small metal and rubber. kind = clip (paper clip, n = 0 steel, 1..4 colours, 5 bent open), binder (fold-back clip, n = size 0..1), pin (push pin on its side, n = 0..4), band (rubber band, n = 0..2), band_ball, tack (flat),
scatter (SET, n = 0..2: what lies at the bottom of a drawer), dish (SET: a small dish with clips and pins in it)."""
import math, random
import hl
from desk_common import child, join, move, noise2, paint, pick, prop, rest
META = {"id": "clips", "size": [0.033, 0.008, 0.001], "room": "f2_office"}
COL = ["m_steel", "p_red", "p_blue", "p_yellow", "p_green", "m_steel"]

def arc(cx, cy, r, a0, a1, n=5): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def clip(ctx, root, n=0, seed=0):
    p = [(0.0045, -0.0024)] + arc(-0.0090, 0.0003, 0.0027, 270, 90) + arc(0.0118, -0.0004, 0.0034, 90, -90) + arc(-0.0124, -0.00085, 0.00295, 270, 90) + [(0.0070, 0.0021)]; r = random.Random(seed + n); lift = 0.010 if n == 5 else r.uniform(0.0001, 0.0009)
    o = hl.tube("clip", [(x, y, 0.0005 + lift * max(0, (i - 17) / 6) ** 1.4 * (1 if n == 5 else 0.6)) for i, (x, y) in enumerate(p)], 0.00045, n=6); paint(ctx, o, COL[n % 6]); rest(o); o.parent = root; ctx.col(root, (0.031, 0.0078, 0.0011), (0, 0, 0.0006)); return prop(ctx, root, 0.0005 if n == 0 else 0.0006, "metal_thin", "paper clip")

def binder(ctx, root, n=0, seed=0):
    W, D, H = [(0.032, 0.0150, 0.0165), (0.019, 0.0085, 0.0100)][n % 2]; t = 0.0006; prof = [(0.0010, H), (D / 2 - 0.0006, 0.0012), (D / 2 - 0.0016, 0), (-D / 2 + 0.0016, 0), (-D / 2 + 0.0006, 0.0012), (-0.0010, H), (-0.0010 - t, H - 0.0003), (-D / 2, 0.0010), (-D / 2 + 0.0012, -t), (D / 2 - 0.0012, -t), (D / 2, 0.0010), (0.0010 + t, H - 0.0003)][::-1]
    b = hl.extrude("body", prof, W, (-W / 2, 0, t), None, None, 0, plane="yz"); paint(ctx, b, "m_black"); P = [b]
    for s in (-1, 1): q = hl.tube("grip", hl.fillet_path([(-W * 0.24, 0.0010 * s, H - 0.0010), (-W * 0.20, s * 0.0015, H + W * 0.42), (-W * 0.11, s * 0.0018, H + W * 0.62), (W * 0.11, s * 0.0018, H + W * 0.62), (W * 0.20, s * 0.0015, H + W * 0.42), (W * 0.24, 0.0010 * s, H - 0.0010)], W * 0.09, 3), 0.0007, n=6); P.append(paint(ctx, q, "m_steel"))
    for s, q in zip((-1, 1), P[1:]):                                           # one grip folded down against the body, one up: as they lie in a drawer
        if s < 0: q.data.transform(hl.Matrix.Translation((0, 0, H)) @ hl.Matrix.Rotation(math.radians(158), 4, "X") @ hl.Matrix.Translation((0, 0, -H)))
    o = join(P, "binder"); rest(o); o.parent = root; ctx.col(root, (W, D * 0.96, H * 0.5), (0, 0, H * 0.25)); ctx.col(root, (W, D * 0.5, H * 0.5), (0, 0, H * 0.75)); ctx.col(root, (W * 0.5, 0.0030, W * 0.6), (0, 0, H + W * 0.3)); return prop(ctx, root, [0.0085, 0.0026][n % 2], "metal_thin", "binder clip")

def pin(ctx, root, n=0, seed=0):
    c = pick(["p_red", "p_white", "p_blue", "p_yellow", "p_green"], n); a = hl.lathe("head", [(0, 0), (0.0050, 0), (0.0055, 0.0006), (0.0052, 0.0012), (0.0026, 0.0024), (0.0020, 0.0050), (0.0026, 0.0088), (0.0044, 0.0104), (0.0046, 0.0110), (0.0040, 0.0116), (0, 0.0118)], n=16); paint(ctx, a, c); b = hl.lathe("needle", [(0.0005, 0.0002), (0.0005, -0.0080), (0.0002, -0.0100), (0, -0.0102)], n=8); paint(ctx, b, "m_steel"); o = join([a, b], "pin"); move(o, (0, 0, 0), (0, 90 + math.degrees(math.atan2(0.0055 - 0.0046, 0.0110 - 0.0006)), 0)); rest(o); o.parent = root; ctx.col_hull(o, root, 24); return prop(ctx, root, 0.0009, "plastic", "push pin")

def tack(ctx, root, n=0, seed=0):
    o = hl.lathe("tack", [(0, 0), (0.0030, 0.0001), (0.0048, 0.0010), (0.0050, 0.0014), (0.0044, 0.0014), (0.0008, 0.0009), (0.0005, 0.0012), (0.0004, 0.0080), (0, 0.0095)], n=16); paint(ctx, o, "m_brass"); o.parent = root; ctx.col(root, (0.008, 0.008, 0.0016), (0, 0, 0.0008)); return prop(ctx, root, 0.0006, "metal_thin", "thumbtack")

def band(ctx, root, n=0, seed=0):
    a0, b0, w = [(0.030, 0.021, 0.0016), (0.024, 0.017, 0.0030), (0.036, 0.013, 0.0016)][n % 3]; r = random.Random(seed + n * 7); k = [r.uniform(-0.16, 0.16) for _ in range(6)]; pts = []
    for i in range(34): a = 2 * math.pi * i / 34; q = 1 + k[0] * math.sin(2 * a + 1) + k[1] * math.cos(3 * a) + 0.5 * k[2] * math.sin(5 * a + k[3] * 9); pts.append((a0 * q * math.cos(a), b0 * q * math.sin(a) + k[4] * 0.03 * math.cos(a) ** 2, w / 2 + 0.0002 + 0.0009 * max(0, math.sin(a * 2 + k[5] * 9))))
    o = hl.sweep("band", pts, hl.rounded_rect(0.0010, w, 0.0002, 1), closed=True); paint(ctx, o, ["rubber_tan", "rubber_blue", "rubber_tan"][n % 3]); rest(o); o.parent = root; co = [v.co for v in o.data.vertices]; X, Y = max(c.x for c in co), max(c.y for c in co)
    for i in range(10): a = 2 * math.pi * i / 10; ctx.col(root, (0.0030, 0.018 * a0 / 0.03, w), (X * 0.94 * math.cos(a), Y * 0.94 * math.sin(a), w / 2 + 0.0002), (0, 0, 36 * i))
    return prop(ctx, root, 0.0006 + 0.0006 * (n % 3 == 1), "rubber", "rubber band")

def band_ball(ctx, root, n=0, seed=0):
    r = random.Random(seed + 3); R = 0.0195; P = [paint(ctx, hl.sphere("core", R - 0.0004, (0, 0, 0), n=14), "rubber_tan")]
    for i in range(15):
        u = hl.Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); v = u.orthogonal().normalized(); w = u.cross(v); o = r.uniform(-0.35, 0.35) * R; q = math.sqrt(R * R - o * o) + 0.0004 + 0.00006 * i; pts = [u * o + (v * math.cos(a) + w * math.sin(a)) * q for a in [2 * math.pi * j / 18 for j in range(18)]]; bw = r.choice((0.0018, 0.0032, 0.0052)); s = hl.sweep("band", [tuple(p) for p in pts], [(-bw / 2, -0.0005), (bw / 2, -0.0005), (bw / 2, 0.0004), (0, 0.0006), (-bw / 2, 0.0004)], closed=True, up=tuple(v)); P.append(paint(ctx, s, r.choice(("rubber_tan", "rubber_tan", "rubber_blue", "p_red", "p_green", "p_yellow")), seed=i))
    o = join(P, "ball"); rest(o); o.parent = root; b = hl.sphere("col_ball", R + 0.001, (0, 0, R + 0.001), None, root, 12); ctx.hs(b, {"collider": "sphere"}); b.hide_render = True; return prop(ctx, root, 0.034, "rubber", "rubber band ball", restitution=0.8, rolls=True)

ONE = {"clip": clip, "binder": binder, "pin": pin, "tack": tack, "band": band, "band_ball": band_ball}
SCATTER = [[("clip", 0), ("clip", 0), ("clip", 2), ("band", 0), ("pin", 0), ("binder", 1), ("clip", 5), ("tack", 0)], [("binder", 0), ("clip", 0), ("band", 1), ("clip", 1), ("pin", 1), ("pin", 2), ("clip", 0)], [("band", 2), ("clip", 0), ("clip", 3), ("tack", 0), ("clip", 0), ("binder", 1), ("clip", 4), ("pin", 4), ("clip", 0)]]

def build(ctx, seed=0, kind="clip", n=0):
    root = ctx.root("clips"); r = random.Random(seed * 17 + n)
    if kind in ONE: return ONE[kind](ctx, root, n, seed)
    if kind == "scatter":
        at = []
        for i, (k, q) in enumerate(SCATTER[n % 3]):
            rad = {"band": 0.034, "binder": 0.021, "clip": 0.0175}.get(k, 0.011)
            for t in range(400):
                a, d = r.uniform(0, 6.28), (r.random() ** 0.7) * (0.035 + 0.0002 * t); x, y = d * math.cos(a) * 1.5, d * math.sin(a)
                if all(math.hypot(x - X, y - Y) > rad + S for X, Y, S in at): break
            at.append((x, y, rad)); ONE[k](ctx, child(ctx, root, f"thing_{i}", (x, y, 0), (0, 0, r.uniform(0, 360))), q, seed + i)
        return root
    c = child(ctx, root, "dish"); d = hl.lathe("dish", [(0, 0.0014), (0.018, 0.0014), (0.020, 0.0002), (0.0235, 0.0004), (0.0300, 0.0045), (0.0385, 0.0150), (0.0400, 0.0205), (0.0392, 0.0215), (0.0378, 0.0205), (0.0362, 0.0155), (0.0285, 0.0075), (0.0220, 0.0048), (0, 0.0042)], mat=ctx.mat("ceramic_speckled"), n=36); d.parent = c; ctx.col(c, (0.044, 0.044, 0.0044), (0, 0, 0.0022))
    for i in range(10): a = 36 * i; q = math.radians(a); ctx.col(c, (0.017, 0.021, 0.0022), (0.0315 * math.cos(q), 0.0315 * math.sin(q), 0.0118), (0, -50, a))
    prop(ctx, c, 0.075, "ceramic", "small dish", breakable=True); z = 0.0049
    for i, (k, q) in enumerate([("clip", 0), ("clip", 2), ("pin", 0), ("clip", 0), ("pin", 3), ("clip", 1), ("tack", 0)]): a = r.uniform(0, 6.28); d = [0, 0.004, 0.013, 0.004, 0.012, 0.005, 0.006][i]; ONE[k](ctx, child(ctx, root, f"thing_{i}", (d * math.cos(a), d * math.sin(a), z), (0, 0, r.uniform(0, 360))), q, seed + i); z += 0.0016 if k == "clip" else 0.0008
    return root
