"""Woven willow baskets: every row goes in front of one upright and behind the next one, as the real thing. kind: market (oval, hoop handle, 0.36 x 0.27, rim at 0.17) | round (low, two grips, 0.32 across, 0.15 high) | tall (umbrella or yarn basket, 0.26 across, 0.34 high).
FLOOR[kind] = height of the inside, IN[kind] = free half axes there. cloth: a tea towel laid over the rim at one side. One prop with a compound collider, open at the top."""
from decor_common import *
META = {"id": "basket", "size": [0.37, 0.28, 0.34], "room": "f2_hall"}
# half axes at the foot, at the rim, height, uprights (odd: the weave closes itself), rows, bulge
FORM = {"market": (0.140, 0.095, 0.178, 0.130, 0.170, 25, 15, 0.010), "round": (0.120, 0.120, 0.156, 0.156, 0.150, 23, 13, 0.012), "tall": (0.105, 0.105, 0.126, 0.126, 0.340, 19, 27, 0.012)}
FLOOR = {k: 0.0125 for k in FORM}; IN = {k: (v[0] - 0.012, v[1] - 0.012) for k, v in FORM.items()}; WR = 0.0043          # radius of a rod

def build(ctx, seed=0, kind="market"):
    k = K(ctx, seed); root = ctx.root("basket_" + kind); a0, b0, a1, b1, h, U, rows, bulge = FORM[kind]; m, dark = k.m("wicker"), k.m("bed_straw"); z0 = 0.0060; P = []; r = k.r
    def rad(z): t = min(max((z - z0) / (h - z0), 0), 1); e = math.sin(math.pi * t) * bulge; q = t ** 0.85; return a0 + (a1 - a0) * q + e, b0 + (b1 - b0) * q + e
    dz = (h - 0.016 - z0 - WR) / (rows - 1)
    for j in range(rows):                                          # two points per upright: the row swings out and in, next row the other way round
        z = z0 + WR + j * dz; A, B = rad(z); pts = []; n = 2 * U
        for i in range(n): f = 2 * math.pi * i / n; s = 0.0040 * math.cos(math.pi * (i / 2 + j)) if i % 2 == 0 else 0.0; pts.append(((A + s) * math.cos(f), (B + s) * math.sin(f), z + 0.0007 * math.sin(5 * f + j)))
        o = hl.tube("row", pts, dz * 0.54, mat=dark if j in (rows - 4, rows - 5) else m, n=5, closed=True); P.append(o)
    for i in range(U):
        f = 2 * math.pi * i / U; c, s = math.cos(f), math.sin(f); L = []
        for z in (z0, h * 0.33, h * 0.66, h - 0.008): A, B = rad(z); L.append((A * c, B * s, z))
        P.append(hl.tube("upright", L, 0.0028, mat=m, n=4))
    A, B = rad(h)
    for q, zz, rr in ((0.0050, h - 0.010, 0.0058), (-0.0050, h - 0.0095, 0.0058), (0.0, h - 0.0040, 0.0050)): P.append(hl.tube("rim", [((A + q + 0.0010 * math.sin(U * f)) * math.cos(f), (B + q + 0.0010 * math.sin(U * f)) * math.sin(f), zz + 0.0012 * math.sin(9 * f + q * 900)) for f in [2 * math.pi * i / 54 for i in range(54)]], rr, mat=m, n=6, closed=True))
    P.append(hl.tube("foot", [((a0 - 0.004) * math.cos(f), (b0 - 0.004) * math.sin(f), 0.0050) for f in [2 * math.pi * i / 40 for i in range(40)]], 0.0050, mat=m, n=6, closed=True)); fl = hl.cyl("floor", 1.0, 0.0050, (0, 0, 0), m, None, 0, 36); bake(fl); bend(fl, lambda c: c * [a0 - 0.002, b0 - 0.002, 1] + [0, 0, 0.0072]); P.append(fl)
    if kind == "market":
        L = [(0.0, s * (B - 0.001) * math.cos(t), h - 0.030 + 0.170 * math.sin(t)) for s, t in [(1, x) for x in np.radians([0, 12, 28, 48, 68])] + [(1, math.pi / 2)] + [(-1, x) for x in np.radians([68, 48, 28, 12, 0])]]
        for q in (-0.0055, 0.0055): P.append(hl.tube("hoop", [(q * math.cos(i * 0.9) + q * 0.3, y, z) for i, (_, y, z) in enumerate(hl.catmull(L, 3))], 0.0056, mat=m, n=7))
        for s in (-1, 1): P.append(hl.tube("wrap", [(0.011 * math.cos(t), s * (B - 0.001 + 0.0105 * math.sin(t)), h - 0.020 + 0.0011 * i) for i, t in enumerate(np.linspace(0, 6 * math.pi, 37))], 0.0022, mat=dark, n=4))
    if kind == "round":
        for s in (-1, 1): P.append(hl.tube("grip", hl.catmull([(s * (A - 0.002), -0.052, h - 0.012), (s * (A + 0.003), -0.046, h + 0.018), (s * (A + 0.006), 0, h + 0.034), (s * (A + 0.003), 0.046, h + 0.018), (s * (A - 0.002), 0.052, h - 0.012)], 4), 0.0062, mat=m, n=7))
    join_at([bake(p) for p in P], "basket_body", root); n = 12; k.cols(root, ((2 * a0 * 0.86, 2 * b0 * 0.86, 0.0122), (0, 0, 0.0061)))
    for i in range(n):
        f = 2 * math.pi * (i + 0.5) / n; Am, Bm = rad(h / 2); x, y = Am * math.cos(f), Bm * math.sin(f); tx, ty = -Am * math.sin(f), Bm * math.cos(f); L = 2 * math.pi / n * math.hypot(tx, ty) * 1.04; tilt = math.degrees(math.atan2((a1 - a0 + b1 - b0) / 2, h)); k.cols(root, ((L, 0.010, h - 0.010), (x, y, h / 2 + 0.003), (tilt, 0, math.degrees(math.atan2(ty, tx)))))
    if kind == "market": k.cols(root, ((0.024, 2 * B * 0.72, 0.014), (0, 0, h + 0.136)), *[((0.024, 0.014, 0.105), (0, s * B * 0.88, h + 0.060), (s * 22, 0, 0)) for s in (-1, 1)])
    return k.prop(root, {"market": 0.62, "round": 0.55, "tall": 0.80}[kind], "fabric", "basket", "compound")
