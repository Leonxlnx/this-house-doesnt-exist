"""Kitchen cloth. kind:
bar = towel hung double over an oven handle: origin in the middle of the round bar (r 13.8 mm, along X), front to -Y, longer in front and a little askew. Place it at the centre of the bar.
edge = damp dish cloth lying half on a counter: origin on the arris, counter to +Y, z = 0 is the stone. heap = towel pushed together on a counter, origin below its middle.
mitt = quilted oven mitt, lying, opening to -Y, thumb to +X. holder = quilted pot holder with a loop, one corner up. Folded towels are small/inside_linen (topic drawers).
bar, edge and heap come from the cloth simulation as soon as _data/towel_<kind>.npz exists (cook/tools_b/cookware_sim.py), until then from cookware_cloth_common."""
import hl
import cookware_common as cw, cookware_cloth_common as C
META = {"id": "kitchen_towel", "size": [0.27, 0.06, 0.39], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
CLOTH = {"stripe": "cookware_stripe", "waffle": "cookware_waffle", "check": "cookware_check"}
DEFAULT = {"bar": "stripe", "edge": "waffle", "heap": "check"}

def cloth(ctx, root, kind, look, seed):
    m = ctx.mat(CLOTH[look or DEFAULT[kind]]); d = cw.towel_shape(kind) if seed == 0 else None
    if d: o = cw.from_cache("towel", d, m)
    else: P, U = C.SHAPES[kind](seed=seed); o = cw.sheet("towel", cw.hem(P, U, up=0.0006), m, C.T, U, angle=100)
    if kind == "heap": z = cw.low([o]); o.data.transform(cw.Matrix.Translation((0, 0, G - z))); o.data.update()
    return o

def mitt(ctx, k):
    """Two padded tubes, hand and thumb, flattened where they lie on the counter; the cuff is open and shows its lining."""
    q = ctx.mat("cookware_quilt"); hand = cw.bar("hand", [(0.001, -0.092, 0), (0.000, -0.040, 0), (-0.002, 0.030, 0), (-0.006, 0.090, 0), (-0.010, 0.128, 0)], [0.150, 0.144, 0.146, 0.128, 0.086], [0.0345, 0.0300, 0.0320, 0.0290, 0.0230], q, steps=4, n=28, p=2.3, round_ends=(0, 1))
    thumb = cw.bar("thumb", [(0.030, -0.030, 0.0005), (0.066, 0.000, 0.0010), (0.090, 0.030, 0.0010), (0.103, 0.058, 0.0010)], [0.074, 0.062, 0.054, 0.042], [0.0240, 0.0270, 0.0265, 0.0215], q, steps=3, n=20, p=2.2, round_ends=(0, 1))
    def ring(y, w, h): t = np.arange(28) / 28 * 2 * math.pi; c, d = np.cos(t), np.sin(t); return [(float(np.sign(u) * abs(u) ** 0.87 * w), y, float(np.sign(v) * abs(v) ** 0.87 * h)) for u, v in zip(c, d)]
    cuff = cw.loft("cuff", [ring(*r) for r in ((-0.0780, 0.0752, 0.0172), (-0.0920, 0.0758, 0.0181), (-0.1100, 0.0752, 0.0190), (-0.1360, 0.0744, 0.0203))], q, caps=False, angle=70)
    band = k.c(cw.loft("band", [ring(*r) for r in ((-0.1180, 0.0744, 0.0190), (-0.1190, 0.0758, 0.0213), (-0.1280, 0.0762, 0.0219), (-0.1365, 0.0758, 0.0217), (-0.1375, 0.0735, 0.0197), (-0.1360, 0.0712, 0.0170), (-0.1150, 0.0695, 0.0135), (-0.0960, 0.0600, 0.0060), (-0.0940, 0.0400, 0.0010))], None, caps=False, angle=70), "offwhite")
    loop = k.c(hl.tube("loop", [(0.066, -0.133, 0.002), (0.080, -0.140, 0.001), (0.094, -0.143, -0.004), (0.090, -0.133, -0.005), (0.074, -0.126, 0.000)], 0.0018, n=6, fillet=0.004), "offwhite"); P = [hand, thumb, cuff, band, loop]
    def lie(p): r = p.copy(); r[:, 2] = np.where(p[:, 2] < 0, p[:, 2] * 0.42, p[:, 2] * (1 + 0.10 * np.sin(p[:, 1] * 41 + 1.0) * np.cos(p[:, 0] * 30))); return r
    for o in P: cw.bake(o); cw.bend(o, lie)
    return P

def holder(ctx, k, w=0.172):
    n = 13; g = np.linspace(-w / 2, w / 2, n); Y, X = np.meshgrid(g, g, indexing="ij"); s = 0.92 + 0.08 * (1 - (np.abs(X * Y) / (w * w / 4)) ** 2); X, Y = X * s, Y * s; Z = 0.0052 + 0.0012 * np.sin(X * 34 + 1) * np.sin(Y * 27) + 0.0170 * np.clip((X / w + Y / w - 0.38) / 0.62, 0, 1) ** 1.4; Q = np.stack([X, Y, Z], 2)
    pad = cw.sheet("pad", Q, ctx.mat("cookware_quilt"), 0.0068, angle=80); rim = np.concatenate([Q[0, :-1], Q[:-1, -1], Q[-1, :0:-1], Q[:0:-1, 0]]); b = k.c(hl.tube("binding", [tuple(map(float, p)) for p in rim], 0.0041, n=8, closed=True), "offwhite"); c = Q[-1, 0]
    loop = k.c(hl.tube("loop", [tuple(c + d) for d in ((0.002, -0.004, 0), (-0.012, 0.008, 0), (-0.024, 0.026, -0.0028), (-0.013, 0.029, -0.0030), (0.004, 0.012, 0), (0.005, 0.000, 0))], 0.0017, n=6, fillet=0.005), "offwhite"); return [pad, b, loop]

def build(ctx, seed=0, kind="bar", look=None):
    k = cw.Kit(ctx, seed); root = ctx.root("towel_" + kind)
    if kind in ("mitt", "holder"):
        P = mitt(ctx, k) if kind == "mitt" else holder(ctx, k); z = cw.low(P); o = k.body(root, P, kind); o.location = (0, 0, G - z)
        if kind == "holder": ctx.col(root, (0.168, 0.168, 0.0085), (0, 0, 0.0043 + G)); return k.done(root, 0.038, "fabric", "pot holder", "compound", friction=0.9)
        return k.done(root, 0.088, "fabric", "oven mitt", "hull", friction=0.9)
    o = k.body(root, [cloth(ctx, root, kind, look, seed)], "towel")
    if kind == "heap": return k.done(root, 0.105, "fabric", "dish towel", "hull", friction=0.9, behavior="use_wipe")
    if kind == "bar":                                                # the bar has a 30 x 30 mm box as its collider (range_common): a slab on top, one in front, one behind
        a, w, h = 3.0, 0.232, 0.0155; ctx.col(root, (w, 0.044, 0.005), (0, 0, h + 0.0025))
        for sg, L in ((1, 0.372), (-1, 0.286)): r = cw.RAD(a); c = L / 2 + 0.006; ctx.col(root, (w, 0.007, L), (sg * c * math.sin(r), -sg * (h + 0.0045), -c * math.cos(r) + 0.012), (0, -sg * a, 0))
        return k.done(root, 0.092, "fabric", "dish towel", "compound", friction=0.95, behavior="use_wipe", com=[0.002, -0.001, -0.165])
    ctx.col(root, (0.280, 0.220, 0.0050), (-0.009, 0.1155, 0.0025 + G)); ctx.col(root, (0.280, 0.0050, 0.064), (0.003, -0.0045, -0.034)); return k.done(root, 0.042, "fabric", "dish cloth", "compound", friction=0.95, behavior="use_wipe")
