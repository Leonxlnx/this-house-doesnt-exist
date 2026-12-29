"""What Nora (10, eleven in August; 14 is the number on her back) makes and keeps on her desk, one prop each. Origin: base, middle, front -Y. kind:
bracelets (kraft card with her price list and five knotted bracelets under slits) | bracelet (one alone, n 0..3, half closed loop) | string_box (box with 12 fields, lid open, embroidery floss; three skeins can be taken out) | jar ("for a PHONE", bills and coins) |
order_book (spiral pad, orders) | sketch_pad (big pad, a page of hands) | mirror (small standing mirror with stickers) | map (folder "Three Days in Penn Hollow", folded) |
book (n 0 "The Lost Key of Marlow Pier", spine cracked, a bookmark; 1 "Cabins of the North", large; 2 "Raising Humans"; 3 "The Ghost on Platform Two", a bookmark; 4 "Second Base"; 5 "How to Draw Hands"; 6 "The Horse Nobody Rode"; 7 "Knots, Braids and Bands", ring bound; 8 "Me and My Loud Brain"),
    lies, front cover up, crumbs = number of cracker crumbs on it; stand=True: upright, spine to -Y, front cover to +X (as living/book). BOOK[n] = width, height, thickness."""
from decor_common import *
META = {"id": "nora_things", "size": [0.20, 0.14, 0.01], "room": "f2_guest"}
SETS = (("teal", "ivory", "coral"), ("purple", "sun", "ivory"), ("navy", "orange", "sky"), ("pink", "brick", "cream"), ("forest", "sage", "sun")); ALL = lambda n, c: np.ones(len(n), bool)
def _pad(k, name, w, d, t, art, turn=0, kraft=True): o = softbox(name, (w, d, t), 0.0009, 0.05, 1); lift(o, 0, 0, t / 2); k.chip(o, "white"); k.chip(o, "kraft", lambda n, c: n[:, 2] < -0.5); k.art(o, art, "z", turn=turn); return o
def _spiral(k, w, y, z, r, n, mat): return [hl.tube("spiral", [(-w / 2 + w * (i + 0.5) / n + 0.0011 * math.sin(a), y + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.0006, mat=k.m(mat), n=4, closed=True) for i in range(n)]

def _band(k, pts, nrm, cols, w=0.0095, t=0.0018, pitch=0.0072):
    """Knotted band: slanted stripes of three colours, that is one row of faces per half knot row."""
    p = np.array(hl.catmull([tuple(q) for q in pts], 6), float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s = np.arange(0, L[-1], pitch / 2); q = np.stack([np.interp(s, L, p[:, i]) for i in range(3)], 1); m = np.array(hl.catmull([tuple(x) for x in nrm], 6), float); m = np.stack([np.interp(s, L, m[:, i]) for i in range(3)], 1); o = web("band", q, m, w, t, None, steps=0); lv, lf, lt, _ = loops(o); I = 2; row = np.bincount(lf, (lv % (len(q) * I)) // I) / lt; k.chip(o, cols[0])
    for i in (1, 2): k.chip(o, cols[i], lambda n, c, i=i: (np.floor(row) // 2 % 3) == i)
    return o

def bracelets(ctx, k, root, n):
    w, d, t = 0.200, 0.1333, 0.0014; o = _pad(k, "card", w, d, t, "bracard"); o.data.update(); P = [o]
    for i, x in enumerate((-0.062, -0.031, 0.0, 0.031, 0.062)):
        z = t + 0.0013; q = 0.002 * math.sin(3 * i); P.append(_band(k, [(x + q, -0.0605, t + 0.0010), (x, -0.030, z + 0.0008), (x - q, 0.0, z), (x, 0.022, z + 0.0006), (x + q, 0.0330, t + 0.0010)], [(0, 0, 1)] * 5, SETS[i]))
        for s in (-1, 1): P.append(k.chip(hl.tube("tail", [(x + q + s * 0.0014, -0.0600, t + 0.0012), (x + s * 0.004 + q, -0.0720, t + 0.0010), (x + s * 0.0070, -0.0830 - 0.003 * (i % 3), 0.0011)], 0.0009, n=4), SETS[i][0]))
    join_at(P, "bracelet_card", root); k.cols(root, ((w, d, 0.0032), (0, 0, 0.0016))); return k.prop(root, 0.022, "paper", "bracelets", "compound")

def bracelet(ctx, k, root, n):
    a = np.radians(np.linspace(-205, 25, 13)); r = 0.030; pts = [(r * 1.12 * math.cos(q), r * 0.88 * math.sin(q), 0.0052) for q in a]; P = [_band(k, pts, [(math.cos(q), math.sin(q), 0) for q in a], SETS[n % 5])]
    for e, s in ((0, -1), (-1, 1)): x, y, _ = pts[e]; P.append(k.chip(hl.tube("tail", [(x, y, 0.005), (x * 0.80, y + 0.014, 0.0026), (x * 0.30 + s * 0.004, y + 0.021, 0.0012), (-x * 0.25, y + 0.017 + 0.006 * s, 0.0012)], 0.0011, n=5, fillet=0.004), SETS[n % 5][0]))
    join_at(P, "bracelet_body", root); return k.prop(root, 0.004, "fabric", "friendship bracelet")

def string_box(ctx, k, root, n, open=76):
    W, D, H, t = 0.270, 0.180, 0.0420, 0.0018; wh = k.m("plastic_white"); fr = k.m("glass_frosted"); P = [hl.box("floor", (W, D, t), (0, 0, t / 2 + 0.0004), wh, None, 0.0006, 1)]; b = lambda s, a: hl.box("wall", s, a, wh, None, 0.0005, 1); z = H / 2 + 0.0004
    for s in (-1, 1): P += [b((W, t, H), (0, s * (D - t) / 2, z)), b((t, D - 2 * t + 0.0004, H), (s * (W - t) / 2, 0, z))]
    cw, cd = (W - t) / 4, (D - t) / 3
    for i in (1, 2, 3): P.append(b((t * 0.8, D - 2 * t + 0.0004, H - 0.006), (-W / 2 + t / 2 + i * cw, 0, z - 0.003)))
    for j in (1, 2): P.append(b((W - 2 * t + 0.0004, t * 0.8, H - 0.0064), (0, -D / 2 + t / 2 + j * cd, z - 0.0032)))
    join_at([bake(p) for p in P], "box", root); lid = [bake(hl.box("lid", (W, D + 0.003, t), (0, (D + 0.003) / 2, 0), fr, None, 0.0008, 2)), *[bake(hl.box("lip", (W - e_, t, q), (0, y, q / 2 + t / 2 - 0.0004), fr, None, 0.0004, 1)) for y, q, e_ in ((t / 2 + 0.0032, 0.005, 0.006), (D + 0.0021, 0.008, 0))]]          # shut, the front lip stands 0.4 mm before the box and the back one 0.6 mm inside it, over the dividers
    # lies flat behind the box at first, then stands up by `open` degrees: it leans on the wall behind the desk, 0.049 m behind the hinge (acos(0.049 / 0.18) = 74); that is joint 0
    lid = [spin(q, (open, 0, 0)) for q in lid]; a = RAD(open); e = hl.empty("string_lid", (0, D / 2 + 0.0008, H + 0.0014), root); join_at(lid, "lid_body", e); ctx.hs(e, {"joint": "hinge", "axis": "x", "min": 0, "max": 180 - open, "name": "box lid", "feel": "lid", "part": "lid", "gravity": True, "mass": 0.05}); ctx.col(e, (W, D + 0.003, 0.003), (0, (D + 0.003) / 2 * math.cos(a), (D + 0.003) / 2 * math.sin(a)), (open, 0, 0)); cols = ("teal", "coral", "ivory", "purple", "sun", "navy", "sage", "pink", "orange", "sky", None, "brick"); S = []
    for i, c in enumerate(cols):
        if c is None: continue
        x, y = -W / 2 + t / 2 + (i % 4 + 0.5) * cw, -D / 2 + t / 2 + (i // 4 + 0.5) * cd; m = 1 + (i % 3 == 0); a = (i * 37) % 23 - 11
        for q in range(m):
            o = softbox("skein", (0.0145, 0.044, 0.0115), 0.0050, 0.008, 2, lambda v: v * np.stack([1 + 0.16 * np.cos(v[:, 1] * 150), np.ones(len(v)), 1 + 0.10 * np.cos(v[:, 1] * 150)], 1) + np.stack([0.0006 * np.sin(v[:, 1] * 420 + v[:, 0] * 900), 0 * v[:, 0], 0 * v[:, 0]], 1)); k.chip(o, c); tag = softbox("tag", (0.0168, 0.0070, 0.0135), 0.0045, 0.006, 1); k.chip(tag, "charcoal"); lift(tag, 0, -0.013, 0); at = (x + (q - (m - 1) / 2) * 0.021, y, 0.0022 + 0.0074 + 0.0005)
            if i in (1, 4, 9) and q == 0: k.child(root, [o, tag], f"skein_{i}", 0.008, "fabric", at, (0, 0, a), "embroidery floss", "hull")
            else: spin(o, (0, 0, a * 0.5), at); spin(tag, (0, 0, a * 0.5), at); S += [o, tag]
    join_at(S, "skeins", root); k.cols(root, ((W, D, 0.0022), (0, 0, 0.0011)), *[((W, t, H), (0, s * (D - t) / 2, z)) for s in (-1, 1)], *[((t, D, H), (s * (W - t) / 2, 0, z)) for s in (-1, 1)], *[((t, D, H - 0.006), (-W / 2 + t / 2 + i * cw, 0, z - 0.003)) for i in (1, 2, 3)], *[((W, t, H - 0.006), (0, -D / 2 + t / 2 + j * cd, z - 0.003)) for j in (1, 2)]); return k.prop(root, 0.31, "plastic", "string box", "compound")

def jar(ctx, k, root, n):
    r, h, t = 0.0430, 0.118, 0.0026; P = [hl.lathe("jar", [(0, 0.0014), (r - 0.010, 0.0014), (r - 0.007, 0), (r - 0.003, 0.0006), (r, 0.0050), (r, h - 0.022), (r - 0.004, h - 0.013), (r - 0.0065, h - 0.010), (r - 0.0065, h), (r - 0.0065 - t, h), (r - 0.0065 - t, h - 0.011), (r - 0.004 - t, h - 0.015), (r - t, h - 0.023), (r - t, 0.0080), (r - 0.010, 0.0060), (0, 0.0060)], mat=k.m("glass_drink"), n=40)]
    P.append(hl.lathe("lid", [(0, h + 0.0020), (r - 0.0068, h + 0.0020), (r - 0.0056, h + 0.0012), (r - 0.0052, h - 0.0080), (r - 0.0044, h - 0.0088), (r - 0.0040, h - 0.0080), (r - 0.0042, h + 0.0014), (r - 0.0058, h + 0.0032), (0, h + 0.0032)], mat=k.m("liv_steel"), n=40)); P.append(k.chip(bake(hl.box("slot", (0.030, 0.0030, 0.0003), (0.001, 0, h + 0.0033), None, None, 0, 1, rot=(0, 0, 14))), "black"))
    a = np.radians(np.linspace(-42, 42, 13)); lab = sheet("label", np.stack([np.stack([(r + 0.0002) * np.sin(a), -(r + 0.0002) * np.cos(a), z + 0.0010 * np.sin(a * 2)], 1) for z in (0.036, 0.077)]), None, t=0.0002, side=1); k.round(lab, "jarlabel", 0.036, 0.077, arc=84); P.append(lab)
    z = 0.0064; g = k.r; ri = r - t - 0.0010
    for i in range(26):                                            # coins lie on each other, every one tipped a little
        q = g.uniform(0, ri - 0.0125); b = g.uniform(0, 6.3); c = hl.cyl("coin", 0.0121 if i % 3 else 0.0095, 0.0017, (0, 0, -0.00085), None, None, 0, 14); spin(c, (g.uniform(-13, 13), g.uniform(-13, 13), g.uniform(0, 360)), (q * math.cos(b), q * math.sin(b), z + 0.0026 + 0.0021 * (i // 3) + 0.0004 * (i % 3))); P.append(k.chip(c, "copper" if i % 4 == 0 else "silver"))
    zc = z + 0.0230
    for i, (rr, L, tx, ty, x, y) in enumerate(((0.0085, 0.058, 14, 8, -0.012, 0.010), (0.0070, 0.060, -10, 13, 0.014, 0.012), (0.0095, 0.052, 6, -16, 0.008, -0.013), (0.0060, 0.056, -7, -14, -0.016, -0.010))):          # rolled up bills
        s = np.linspace(0, 5.2 * math.pi, 34); ro = rr * (1 - 0.48 * s / s[-1]); G = np.stack([np.stack([ro * np.cos(s), ro * np.sin(s), np.full(len(s), zz)], 1) for zz in np.linspace(0, L, 3)]); o = sheet("bill", G, None, t=0.0002); spin(o, (tx, ty, 90 * i), (x, y, zc)); P.append(k.chip(o, "bill" if i % 2 else "green"))
    join_at(P, "jar_body", root); k.cols(root, ((r * 1.72, r * 1.72, h), (0, 0, h / 2))); return k.prop(root, 0.46, "glass", "jar for a phone", "compound", breakable=True)

def order_book(ctx, k, root, n):
    w, d, t = 0.104, 0.144, 0.0085; o = _pad(k, "pad", w, d, t, "orders"); c = coords(o); edge = np.clip((-c[:, 1] - 0.030) / 0.042, 0, 1) * np.clip((c[:, 0]) / 0.052, 0, 1); c[:, 2] += 0.0060 * edge ** 2 * (c[:, 2] > t * 0.6); set_coords(o, c); join_at([o] + _spiral(k, w * 0.86, d / 2 - 0.004, t * 0.55, 0.0046, 13, "liv_steel"), "order_pad", root); k.cols(root, ((w, d, t), (0, 0, t / 2))); return k.prop(root, 0.085, "paper", "order book", "compound")

def sketch_pad(ctx, k, root, n):
    w, d, t = 0.230, 0.294, 0.0110; o = _pad(k, "pad", w, d, t, "sketch"); join_at([o] + _spiral(k, w * 0.92, d / 2 - 0.005, t * 0.55, 0.0059, 19, "liv_metal_black"), "sketch_body", root); k.cols(root, ((w, d, t), (0, 0, t / 2))); return k.prop(root, 0.42, "paper", "sketch pad", "compound")

def mirror(ctx, k, root, n):
    w, h, t = 0.150, 0.200, 0.0095; lean = 13; wh = k.m("plastic_white"); P = [hl.extrude("frame", hl.rounded_rect(w, h, 0.022, 6), t, (0, t / 2, 0), wh, None, 0.0022, 3, plane="xz", holes=(hl.rounded_rect(w - 0.026, h - 0.026, 0.013, 6),)), hl.extrude("glass", hl.rounded_rect(w - 0.0250, h - 0.0250, 0.013, 6), 0.0030, (0, 0.0012, 0), k.m("liv_mirror"), None, 0, 1, plane="xz"), hl.extrude("back", hl.rounded_rect(w - 0.0250, h - 0.0250, 0.013, 6), 0.0014, (0, t / 2 - 0.0008, 0), wh, None, 0, 1, plane="xz")]
    for name, x, z, r, s in (("st_star", -0.067, 0.062, 12, 0.0240), ("st_heart", 0.0655, -0.030, -18, 0.0210), ("st_n14", 0.048, 0.0925, 8, 0.0220), ("st_moon", -0.066, -0.078, -30, 0.0200), ("st_flower", 0.040, -0.082, 21, 0.0260)): q = hl.cyl("sticker", s / 2, 0.0003, (0, 0, 0), None, None, 0, 16, axis="-y"); bake(q); spin(q, (0, r, 0), (x, -t / 2 + 0.0001, z)); k.art(q, name, faces=ALL); P.append(q)
    P = [spin(p, (0, 0, 0), (0, 0, h / 2)) for p in P]; P = [spin(p, (-lean, 0, 0), (0, -0.018, 0.0022)) for p in P]; zt = h * 0.62; s_, c_ = math.sin(RAD(lean)), math.cos(RAD(lean)); hy, hz = -0.018 + zt * s_ + t / 2, zt * c_          # it leans back on a bent wire
    P.append(hl.tube("stand", [(-0.032, hy + 0.0020, hz), (-0.040, 0.066, 0.0020), (0.040, 0.066, 0.0020), (0.032, hy + 0.0020, hz)], 0.0017, mat=k.m("liv_steel"), n=8, fillet=0.012)); join_at([bake(p) for p in P], "mirror_body", root); k.cols(root, ((w, t, h), (0, -0.018 + h / 2 * s_, h / 2 * c_), (-lean, 0, 0)), ((0.080, 0.012, 0.004), (0, 0.062, 0.002))); return k.prop(root, 0.28, "glass", "small mirror", "compound", breakable=True)

BOOK = ((0.142, 0.206, 0.0270), (0.212, 0.262, 0.0230), (0.150, 0.217, 0.0250), (0.142, 0.206, 0.0240), (0.131, 0.190, 0.0190), (0.200, 0.290, 0.0140), (0.140, 0.203, 0.0220), (0.170, 0.246, 0.0120), (0.135, 0.196, 0.0170))
LOOKS = (("bk_marlow", "teal", "teal"), ("bk_cabins", "silver", "charcoal"), ("bk_raising", "ivory", "coral"), ("bk_ghost", "purple", "purple"), ("bk_second", "sky", "red"), ("bk_hands", "white", "black"), ("bk_horse", "walnut", "walnut"), ("bk_knots", "pink", None), ("bk_loud", "sun", "navy")); GRAMS = (0.24, 0.98, 0.31, 0.22, 0.17, 0.52, 0.23, 0.33, 0.19)
def book(ctx, k, root, n, stand=False, crumbs=0):
    n %= len(BOOK); w, d, t = BOOK[n]; art, back, spine = LOOKS[n]; c = 0.0024; e = 0.0032; full = lambda o, a: k.chip(o, a)
    bl = softbox("pages", (w - 0.007, d - 2 * e, t - 2 * c - 0.0002), 0.0006, 0.03, 1, lambda q: q + np.stack([0.0022 * np.clip(1 - (2 * q[:, 2] / t) ** 2, 0, 1) * (q[:, 0] < 0) + 0.0 * q[:, 0], 0 * q[:, 0], 0 * q[:, 0]], 1)); lift(bl, 0.0005, 0, t / 2); full(bl, "milk" if n == 1 else "ivory"); P = [bl]          # the block of pages; its back is hollow at the spine side
    lo = full(softbox("back", (w, d, c), 0.0008, 0.05, 1), back); lift(lo, 0, 0, c / 2); hi = softbox("front", (w, d, c), 0.0008, 0.035, 1); lift(hi, 0, 0, t - c / 2); full(hi, back); k.art(hi, art, "z")
    s_ = [(-w / 2 + 0.0016 - 0.0042 * math.sin(a), t / 2 - (t / 2 - 0.0008) * math.cos(a)) for a in np.linspace(0, math.pi, 9)]; sp = sheet("spine", np.stack([np.stack([np.full(9, y), np.array(s_)[:, 0], np.array(s_)[:, 1]], 1)[:, [1, 0, 2]] for y in (-d / 2, d / 2)]), None, t=0.0016); P += [lo, hi]
    if spine: P.append(full(sp, spine))
    else:                                                          # wire rings along the left edge instead of a spine; they stay between the outer faces of the covers
        hl.delete(sp); P += [spin(q, (0, 0, 90), (-w / 2 + 0.0034, 0, t / 2)) for q in _spiral(k, d * 0.92, 0, 0, t / 2 - 0.0008, 17, "liv_steel")]
    if n == 3: m = sheet("mark", [[(-0.010 + u, -d / 2 + 0.060 - y * 0.090, t * 0.40 - 0.0030 * max(0, y - 0.72) / 0.28) for u in (0.0, 0.020)] for y in (0, 0.6, 0.8, 1.0)], None, t=0.0002); P.append(full(m, "sun"))
    if n == 0:                                                     # read three times: pale cracks along the spine, a strip of washi tape as a bookmark
        for j, a in enumerate((1.15, 1.62, 2.05)): x, z = -w / 2 + 0.0016 - 0.0052 * math.sin(a), t / 2 - (t / 2 + 0.0002) * math.cos(a); P.append(full(bake(hl.box("crack", (0.0004, d * (0.94 - 0.12 * j), 0.0007), (x, 0.004 * j, z), None, None, 0, 1, rot=(0, math.degrees(a) - 90, 0))), "sky"))
        m = sheet("mark", [[(0.012 + u, -d / 2 + 0.05 - y * 0.075, t * 0.56 - 0.0025 * max(0, y - 0.72) / 0.28) for u in (0.0, 0.015)] for y in (0, 0.6, 0.8, 1.0)], None, t=0.0002); full(m, "coral"); P.append(m)
    for i in range(crumbs):                                        # cracker crumbs, 0.5 to 2.4 mm, thick in the middle and few at the rim; they are part of the book and go with it when it is picked up (loose ones of a gram would only cost bodies)
        s = 0.0005 + 0.0019 * k.r.random() ** 2.2; P.append(k.chip(bake(hl.box("crumb", (s, s * k.r.uniform(0.5, 0.9), s * k.r.uniform(0.4, 0.7)), (max(-0.060, min(0.060, k.r.gauss(-0.016, 0.017))), max(-0.095, min(-0.020, k.r.gauss(-0.054, 0.015))), t + s * 0.22), None, None, 0, 1, rot=(k.r.uniform(-25, 25), k.r.uniform(-25, 25), k.r.uniform(0, 360)))), "kraft" if i % 3 else "sand"))
    if stand: P = [spin(q, (90, 0, 90), (-t / 2, 0, d / 2)) for q in P]
    join_at(P, "book_body", root); k.cols(root, ((t, w, d), (0, 0, d / 2)) if stand else ((w, d, t), (0, 0, t / 2))); return k.prop(root, GRAMS[n], "paper", "book", "compound")

def map_(ctx, k, root, n):
    w, d, t = 0.104, 0.142, 0.0046; o = softbox("map", (w, d, t), 0.0008, 0.03, 1, lambda q: q + np.stack([0 * q[:, 0], 0 * q[:, 0], 0.0030 * np.clip((q[:, 0] + 0.01) / 0.06, 0, 1) ** 2 * (q[:, 2] > 0)], 1)); lift(o, 0, 0, t / 2); k.chip(o, "white"); k.chip(o, "sage", lambda n, c: n[:, 2] < -0.5); k.art(o, "map", "z", turn=1); join_at([o], "map_body", root); k.cols(root, ((w, d, t), (0, 0, t / 2))); return k.prop(root, 0.060, "paper", "map folder", "compound")

KINDS = {"bracelets": bracelets, "bracelet": bracelet, "string_box": string_box, "jar": jar, "order_book": order_book, "sketch_pad": sketch_pad, "mirror": mirror, "map": map_, "book": book}
def build(ctx, seed=0, kind="bracelets", n=0, **p): return KINDS[kind](ctx, K(ctx, seed), ctx.root("nora_" + kind), n, **p)
