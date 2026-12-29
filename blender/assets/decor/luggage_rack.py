"""Folding luggage rack for guests: two crossed beech frames, three straps of cotton web that hang a little. 0.60 x 0.44 x 0.50 m. Origin: floor, middle; the long bars run along X. TOP = height on which a suitcase lies. One prop, 2.1 kg."""
from decor_common import *
META = {"id": "luggage_rack", "size": [0.60, 0.44, 0.50], "room": "f2_guest"}
YB, ZB, TS = 0.196, 0.486, 0.0018; TOP = ZB + 0.012 + TS + 0.0004; LEGS = (0.2835, 0.2590)          # y and z of the bars, strap; x of the legs of both frames (4.5 mm between them)

def build(ctx, seed=0, straps=("navy", "navy", "navy")):
    k = K(ctx, seed); root = ctx.root("luggage_rack"); w, br = k.m("liv_oak"), k.m("liv_brass"); P = []; q = lambda x, y, z: [(x - 0.009, y - 0.0180, z), (x + 0.009, y - 0.0180, z), (x + 0.009, y + 0.0180, z), (x - 0.009, y + 0.0180, z)]; at = lambda z: YB * (1 - 2 * z / ZB)                      # y of a leg at height z (the one that starts at +YB)
    for f, (s, x) in enumerate(zip((1, -1), LEGS)):
        for sx in (-1, 1): P.append(block("leg", q(sx * x, s * YB, 0.0010), q(sx * x, -s * YB, ZB + 0.004), w, None, bev=0.0022, seed=seed + 4 * f + sx))
        P.append(wood_sweep("bar", [(-0.300, -s * YB, ZB), (0, -s * YB, ZB), (0.300, -s * YB, ZB)], 0.040, 0.024, w, None, 0.0100, seed=seed + 11 + f)); P.append(turned("rung", 0, [(0, 0.0070), (x * 0.5, 0.0085), (x * 1.5, 0.0085), (2 * x, 0.0070)], w, None, (-x, s * at(0.085), 0.085), 12, seed + 15 + f, (0, 90, 0)))
    for sx in (-1, 1): P.append(hl.cyl("bolt", 0.0042, 0.0560, (sx * 0.2430 if sx > 0 else -0.2990, 0, ZB / 2), br, None, 0.0010, 14, axis="x")); P.append(hl.cyl("washer", 0.0085, 0.0014, (sx * 0.2925 if sx > 0 else -0.2939, 0, ZB / 2), br, None, 0.0004, 18, axis="x"))
    for i, (x, col) in enumerate(zip((-0.170, 0.004, 0.168), straps)):
        a, g = 0.012 + TS / 2 + 0.0002, 0.020 + TS / 2 + 0.0002; sag = 0.013 + 0.004 * i; L = [((-YB + 0.014, ZB - a), (0, -1)), ((-YB - 0.011, ZB - a), (0, -1)), ((-YB - g, ZB - 0.003), (-1, 0)), ((-YB - 0.011, ZB + a), (0, 1)), ((-YB + 0.012, ZB + a), (0, 1)), ((-YB * 0.45, ZB + a - sag * 0.80), (0, 1)), ((0, ZB + a - sag), (0, 1))]
        full = L + [((-y, z), (-n, m)) for (y, z), (n, m) in L[-2::-1]]; o = web("strap", [(x, y, z) for (y, z), _ in full], [(0, n, m) for _, (n, m) in full], 0.050, TS, None, steps=3); k.c(o, col); P.append(o)
    join_at([bake(p) for p in P], "rack", root); ang = math.degrees(math.atan2(2 * YB, ZB)); k.cols(root, ((0.60, 2 * YB + 0.04, 0.020), (0, 0, TOP - 0.010)), *[((0.018, 0.026, ZB / math.cos(RAD(ang)) - 0.03), (sx * x, 0, ZB / 2), (s * ang, 0, 0)) for s, x in zip((1, -1), LEGS) for sx in (-1, 1)]); return k.prop(root, 2.1, "wood", "luggage rack", "compound")
