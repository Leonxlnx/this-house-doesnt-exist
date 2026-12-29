"""Accents of the decor pack, one prop each. Origin: base, middle, front -Y. kind:
candle_jar (n 0 "Porch Rain" | 1: labels of Harrow Lane; clear glass, burned down by half, behaviour candle), pillar (thick candle with drips on a small plate, behaviour candle), bowl (footed teal bowl with five felt balls from a garland, every ball its own prop),
bird (small wooden bird, n 0 oak looking up | 1 walnut looking down), house (ceramic row house, n 0..2: three widths), tray (round brass tray, 32 cm; things stand on TRAY), doorstop (brick sewn into plaid cloth, with a loop), felt (one felt ball that got away from the bowl, n = its colour 0..4),
needles (a pair of steel knitting needles, 29 cm and 3.5 mm thick, a rubber band round them; they lie along X).
Coffee-table books: living/book. Umbrella stand, garland of beads, knot and arch: living/small."""
from decor_common import *
META = {"id": "accent", "size": [0.08, 0.08, 0.09], "room": "f2_hall"}
TRAY = 0.0037

def _flame(ctx, root, x, y, z): ctx.fx("flame", {"fx": "flame", "part": "wick"}, (x, y, z), root)

def candle_jar(ctx, k, root, n):
    r, h, t = 0.0390, 0.0880, 0.0030; wax = 0.050 if n == 0 else 0.066; g = k.m("glass_drink"); P = [hl.lathe("jar", [(0, 0.0014), (r - 0.008, 0.0014), (r - 0.006, 0), (r - 0.0025, 0.0004), (r, 0.0034), (r, h - 0.0015), (r - 0.0008, h - 0.0002), (r - t + 0.0008, h - 0.0002), (r - t, h - 0.0015), (r - t, 0.0110), (r - t - 0.004, 0.0072), (0, 0.0070)], mat=g, n=40)]
    w = r - t - 0.0002; P.append(hl.lathe("wax", [(0, 0.0074), (w - 0.0042, 0.0074), (w, 0.0114), (w, wax + 0.0040), (w - 0.0016, wax + 0.0016), (w - 0.006, wax), (0.009, wax - 0.0010), (0, wax - 0.0008)], mat=k.m("liv_wax"), n=32)); P.append(hl.tube("wick", [(0, 0, wax - 0.003), (0.0003, 0, wax + 0.004), (0.0019, 0.0006, wax + 0.0082)], 0.0011, mat=k.m("liv_wick"), n=7))
    a = np.radians(np.linspace(-37, 37, 13)); lab = sheet("label", np.stack([np.stack([(r + 0.0002) * np.sin(a), -(r + 0.0002) * np.cos(a), np.full(13, z)], 1) for z in (0.022, 0.062)]), None, t=0.0002, side=1); k.round(lab, f"candle{n % 2 + 1}", 0.022, 0.062, arc=74); P.append(lab)
    join_at(P, "candle_body", root); _flame(ctx, root, 0.0019, 0.0006, wax + 0.0082); k.cols(root, ((r * 1.75, r * 1.75, h), (0, 0, h / 2))); return k.prop(root, 0.40, "glass", "candle", "compound", behavior="candle", breakable=True)

def pillar(ctx, k, root, n):
    r, z0, h = 0.0360, 0.0066, 0.112 if n == 0 else 0.078; m = k.m("liv_wax_rust" if n % 2 else "liv_wax"); P = [hl.lathe("plate", [(0, 0.0010), (0.030, 0.0010), (0.032, 0), (0.040, 0.0008), (0.056, 0.0070), (0.0585, 0.0118), (0.0575, 0.0128), (0.0545, 0.0092), (0.040, 0.0062), (0, 0.0062)], mat=k.m("liv_ceramic_black"), n=44)]
    c = hl.lathe("pillar", [(0, z0), (r - 0.0015, z0), (r, z0 + 0.0020), (r, z0 + h * 0.5), (r, z0 + h - 0.0050), (r - 0.0016, z0 + h), (r - 0.0055, z0 + h - 0.0040), (r - 0.0110, z0 + h - 0.0130), (0.010, z0 + h - 0.0165), (0, z0 + h - 0.0160)], mat=m, n=40); top = z0 + h
    bend(c, lambda q: q + np.stack([0 * q[:, 0], 0 * q[:, 0], np.clip((q[:, 2] - top + 0.006) / 0.006, 0, 1) * (np.hypot(q[:, 0], q[:, 1]) > r - 0.012) * (0.0042 * np.sin(np.arctan2(q[:, 1], q[:, 0]) + 0.6) + 0.0016 * np.sin(3 * np.arctan2(q[:, 1], q[:, 0])))], 1)); P.append(c)
    for a, L in ((250, 0.052), (268, 0.031), (20, 0.040)): x, y = math.cos(RAD(a)), math.sin(RAD(a)); q = [(x * rr, y * rr, z) for rr, z in ((r - 0.0030, top - 0.0070), (r + 0.0002, top - 0.0085), (r + 0.0006, top - 0.018), (r + 0.0006, top - L * 0.7), (r + 0.0004, top - L))]; P.append(hl.tube("drip", q, 0.0024, mat=m, n=7, scale=[0.7, 1.0, 0.85, 1.05, 1.25]))
    P.append(hl.tube("wick", [(0, 0, top - 0.018), (0.0004, 0, top - 0.010), (0.0022, -0.0010, top - 0.0050)], 0.0012, mat=k.m("liv_wick"), n=7)); join_at(P, "candle_body", root); _flame(ctx, root, 0.0022, -0.0010, top - 0.0050); k.cols(root, ((0.090, 0.090, 0.010), (0, 0, 0.005)), ((r * 1.75, r * 1.75, h), (0, 0, z0 + h / 2))); return k.prop(root, 0.52 if n == 0 else 0.40, "ceramic", "candle", "compound", behavior="candle")

def bowl(ctx, k, root, n):
    RB = 0.118; z0 = 0.0160; rim = 0.1080; zc = z0 + RB; zr = zc - math.sqrt(RB ** 2 - rim ** 2); t = 0.0045; ins = [(rim * q, zc - math.sqrt(RB ** 2 - (rim * q) ** 2)) for q in (1, 0.95, 0.86, 0.72, 0.55, 0.36, 0.18, 0)]          # the inside is part of a ball: spheres rest where one can compute it
    outp = [(r + t * r / RB, z - t * (zc - z) / RB) for r, z in ins[::-1] if r > 0.040]; prof = [(0, 0.0040), (0.026, 0.0040), (0.0290, 0.0004), (0.0310, 0), (0.0335, 0.0010), (0.0345, 0.0060), (0.0350, outp[0][1] - 0.0005)] + outp + [(rim + t * 0.7, zr + 0.0012), (rim + t * 0.25, zr + 0.0016)] + ins; join_at([hl.lathe("bowl", prof, mat=k.m("decor_glaze_teal"), n=56)], "bowl_body", root)
    k.cols(root, ((0.060, 0.060, 0.012), (0, 0, 0.006)), ((0.100, 0.100, 0.006), (0, 0, z0 - 0.0035)), *[((b, 0.012, m), ((RB + 0.006) * math.sin(q) * math.cos(a), (RB + 0.006) * math.sin(q) * math.sin(a), zc - (RB + 0.006) * math.cos(q)), (90 - math.degrees(q), 0, math.degrees(a) + 90)) for q, b, m, c in ((RAD(44), 0.056, 0.062, 10), (RAD(20), 0.040, 0.044, 7)) for a in [2 * math.pi * i / c for i in range(c)]])
    a = 0.0215; ro = 1.4142 * a + 0.0006; th = math.asin(ro / (RB - a - 0.0004)); z = zc - (RB - a - 0.0004) * math.cos(th); cols = ("crimson", "offwhite", "navy", "kraft", "orange"); f = 0.3
    for i in range(5):
        r = a * (1 - 0.012 * (i % 3)); p = (ro * math.cos(f + math.pi / 2 * i), ro * math.sin(f + math.pi / 2 * i), z) if i < 4 else (0, 0, z + 1.4142 * a + 0.0010); b = hl.sphere("ball", r, (0, 0, 0), None, None, 14); bend(b, lambda c, s=i: c * (1 + 0.035 * noise(c * 1.0 + s * 3.1, 70, s))[:, None]); k.c(b, cols[i]); k.child(root, b, f"felt_{i}", 0.006, "fabric", p, (40 * i, 25 * i, 10), "felt ball", "sphere")
    return k.prop(root, 0.68, "ceramic", "bowl", "compound", breakable=True)

def bird(ctx, k, root, n):
    m = k.m(["liv_oak", "liv_walnut"][n % 2]); body = hl.sphere("body", 0.031, (0, 0, 0), None, None, 28, (1.0, 1.62, 1.05)); up = 16 if n % 2 == 0 else -4; bend(body, lambda c: c * np.stack([1 - 0.42 * np.clip(c[:, 1] / 0.050, 0, 1) ** 1.5, np.ones(len(c)), 1 - 0.50 * np.clip(c[:, 1] / 0.050, 0, 1) ** 1.4], 1)); spin(body, (-10, 0, 0)); c = coords(body); c[:, 2] -= c[:, 2].min() + 0.0035; c[:, 2] = np.maximum(c[:, 2], 0.0); set_coords(body, c)          # turned body, tail narrower, a flat ground off below
    hz = float(c[:, 2].max()) + 0.0075; hy = -0.026; head = hl.sphere("head", 0.0185, (0, hy, hz), None, None, 24); beak = hl.cyl("beak", 0.0042, 0.0150, (0, 0, 0), k.m("liv_black_wood"), None, 0.0002, 12, r2=0.0007); spin(beak, (90 - up, 0, 0), (0, hy - 0.0172 * math.cos(RAD(up)), hz + 0.0172 * math.sin(RAD(up)))); eyes = [hl.sphere("eye", 0.0017, (s * 0.0128, hy - 0.0118, hz + 0.0052), k.m("liv_black_wood"), None, 8) for s in (-1, 1)]
    for o in (body, head): bake(o); o.data.materials.clear(); o.data.materials.append(m)
    join_at([body, head, beak, *[bake(e) for e in eyes]], "bird_body", root); return k.prop(root, 0.11, "wood", "wooden bird", "hull")

def house(ctx, k, root, n):
    w, h, g, d, col, tile = ((0.058, 0.108, 0.030, 0.042, "liv_ceramic_white", 2), (0.074, 0.092, 0.041, 0.046, "liv_ceramic_plain", 3), (0.050, 0.138, 0.026, 0.040, "liv_ceramic_white", 2))[n % 3]; o = hl.extrude("walls", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + g), (-w / 2, h)], d, (0, d / 2, 0), k.m(col), None, 0.0016, 2, plane="xz", grain="z"); P = [bake(o)]; f = -d / 2 - 0.0002
    rows = 2 if n % 3 == 1 else 3; z = 0.034
    for r in range(rows):
        for c in range(tile): P.append(k.c(bake(hl.box("window", (0.0095, 0.0006, 0.0135), ((c - (tile - 1) / 2) * w / tile * 0.86, f, z + r * 0.0275 + 0.006), None, None, 0, 1)), "navy" if (r + c + n) % 4 else "crimson"))
    P.append(k.c(bake(hl.box("door", (0.0115, 0.0006, 0.0200), (-w * 0.20, f, 0.0106), None, None, 0, 1)), "charcoal")); P.append(bake(hl.box("chimney", (0.0090, 0.0100, 0.0200), (w * 0.24, 0.004, h + g * 0.52 + 0.004), k.m(col), None, 0.0010, 1))); join_at(P, "house_body", root); k.cols(root, ((w, d, h), (0, 0, h / 2)), ((w * 0.45, d, g * 0.8), (0, 0, h + g * 0.4))); return k.prop(root, 0.26 + 0.05 * n, "ceramic", "ceramic house", "compound", breakable=True)

def tray(ctx, k, root, n):
    r, h = 0.160, 0.0225; m = k.m("decor_gilt"); join_at([hl.lathe("tray", [(0, 0.0016), (r - 0.020, 0.0016), (r - 0.016, 0.0002), (r - 0.007, 0.0006), (r - 0.002, 0.0060), (r, h - 0.0030), (r + 0.0015, h - 0.0008), (r + 0.0006, h), (r - 0.0014, h - 0.0010), (r - 0.0030, h - 0.0040), (r - 0.0052, 0.0072), (r - 0.0110, TRAY - 0.0002), (0, TRAY - 0.0004)], mat=m, n=72)], "tray_body", root)
    k.cols(root, ((0.226, 0.226, TRAY - 0.0004), (0, 0, TRAY / 2)), ((0.300, 0.120, TRAY - 0.0004), (0, 0, TRAY / 2)), ((0.120, 0.300, TRAY - 0.0004), (0, 0, TRAY / 2)), *[((0.088, 0.0045, h), ((r - 0.0020) * math.cos(a), (r - 0.0020) * math.sin(a), h / 2), (0, 0, math.degrees(a) + 90)) for a in [2 * math.pi * (i + 0.5) / 12 for i in range(12)]]); return k.prop(root, 0.74, "metal", "brass tray", "compound")

def doorstop(ctx, k, root, n):
    w, d, h = 0.205, 0.102, 0.078; o = softbox("brick", (w, d, h), 0.010, 0.022, 2, lambda q: q + np.stack([0 * q[:, 0], 0 * q[:, 0], 0.0022 * noise(q, 26, 3) * (q[:, 2] > -h / 2 + 0.004)], 1) + q * 0.018 * noise(q, 14, 5)[:, None], k.m("shm_plaid"), seed=2); c = coords(o); c[:, 2] = np.maximum(c[:, 2] - c[:, 2].min() - 0.0010, 0); set_coords(o, c); top = float(np.percentile(c[:, 2], 98))
    P = [o, k.c(web("loop", [(-0.052, 0, top - 0.004), (-0.046, 0, top + 0.012), (-0.018, 0.004, top + 0.027), (0.018, 0.004, top + 0.028), (0.046, 0, top + 0.012), (0.052, 0, top - 0.004)], [(-1, 0, 0.1), (-1, 0, 0.5), (-0.3, 0, 1), (0.3, 0, 1), (1, 0, 0.5), (1, 0, 0.1)], 0.022, 0.0022), "crimson")]; join_at(P, "doorstop_body", root); k.cols(root, ((w * 0.95, d * 0.94, top), (0, 0, top / 2))); return k.prop(root, 2.3, "fabric", "doorstop", "compound")

def felt(ctx, k, root, n):
    r = 0.0212; b = hl.sphere("ball", r, (0, 0, 0), None, None, 14); bend(b, lambda c: c * (1 + 0.035 * noise(c * 1.0 + n * 3.1 + 7.0, 70, n + 5))[:, None]); k.c(b, ("crimson", "offwhite", "navy", "kraft", "orange")[n % 5]); join_at([b], "felt_body", root, (0, 0, r)); return k.prop(root, 0.006, "fabric", "felt ball", "sphere")

def needles(ctx, k, root, n):
    L, r, R = 0.285, 0.00175, 0.0045; z = lambda x: r + (R - r) * x / L; up = -math.degrees(math.atan((R - r) / L)); st = k.m("liv_steel"); P = []          # each one lies on its tip and on its knob, so it climbs by 2.8 mm
    for s, dx in ((-1, 0.0), (1, -0.013)): P += [spin(hl.lathe("needle", [(0, 0), (0.0008, 0.0022), (r, 0.0130), (r, L)], mat=st, n=10, axis="x"), (0, up, 0), (dx - L / 2, s * 0.0048, r)), spin(k.c(hl.lathe("knob", [(0, L - 0.0010), (R - 0.0008, L - 0.0010), (R, L), (R, L + 0.0050), (R - 0.0016, L + 0.0075), (0, L + 0.0080)], n=14, axis="x"), "crimson"), (0, up, 0), (dx - L / 2, s * 0.0048, r))]
    x = 0.052; P.append(k.c(hl.tube("band", [(x + 0.0012 * math.sin(a), 0.0072 * math.cos(a), z(x + L / 2) + 0.0024 * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.0006, n=5, closed=True), "kraft")); join_at([bake(p) for p in P], "needles_body", root); k.cols(root, ((L + 0.012, 0.0186, 0.0084), (0, 0, 0.0043))); return k.prop(root, 0.022, "metal_thin", "knitting needles", "compound")

KINDS = {f.__name__: f for f in (candle_jar, pillar, bowl, bird, house, tray, doorstop, felt, needles)}
def build(ctx, seed=0, kind="candle_jar", n=0): return KINDS[kind](ctx, K(ctx, seed), ctx.root("accent_" + kind), n)
