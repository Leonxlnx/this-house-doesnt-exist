"""Things to drink from on the go. kind: water (thin plastic bottle, level 0..1, lying; behaviour `half_full` lets the water move), steel (painted steel bottle, color 0..2), travel_mug (color 0..2)."""
from small_home_common import *
META = {"id": "drink_bottles", "size": [0.066, 0.066, 0.21], "room": "f1_kitchen"}

def water(ctx, k, root, level=None, lying=False, **_):
    level = [0.45, 0.62, 0.2, 0.8][k.seed % 4] if level is None else level; R, H = 0.0325, 0.200; rib = lambda z: R - 0.0013 * (0.5 + 0.5 * math.cos(z * 2 * math.pi / 0.0125))
    prof = [(0, 0.0052), (0.010, 0.0046), (0.022, 0.0006), (0.0270, 0.0002), (0.0305, 0.0032), (R, 0.0100)] + [(rib(z), z) for z in np.arange(0.0125, 0.0625, 0.00313)] + [(R - 0.0006, 0.0655), (R - 0.0008, 0.0680), (R - 0.0008, 0.1130), (R, 0.1160), (R, 0.1240), (0.0310, 0.1400), (0.0268, 0.1560), (0.0205, 0.1700), (0.0150, 0.1800), (0.0128, 0.1850), (0.0128, 0.1880), (0.0158, 0.1886), (0.0158, 0.1902), (0.0128, 0.1908), (0.0128, 0.1980)]
    o = hl.lathe("pet", prof, mat=k.m("glass_thin"), n=24); dent = lambda c: c - c * [1, 1, 0] / np.maximum(np.hypot(c[:, 0], c[:, 1]), 1e-6)[:, None] * (0.0055 * np.exp(-(((np.arctan2(c[:, 1], c[:, 0]) - 0.6 - k.seed) % 6.283 - 3.1) / 0.45) ** 2 - ((c[:, 2] - 0.135) / 0.016) ** 2) + 0.0022 * np.exp(-(((np.arctan2(c[:, 1], c[:, 0]) + 1.2 + k.seed) % 6.283 - 3.1) / 0.5) ** 2 - ((c[:, 2] - 0.05) / 0.02) ** 2))[:, None]; bend(o, dent)
    lab = hl.lathe("label", [(R - 0.0004, 0.0685), (R - 0.0002, 0.0688), (R - 0.0002, 0.1122), (R - 0.0004, 0.1125)], n=24); k.wrap(lab, "water", 0.0685, 0.1125, mid=k.r.uniform(-60, 60)); bend(lab, dent)
    cap = loft("cap", [np.column_stack([superellipse(q, q, 60) * (1 + 0.014 * (np.arange(60) % 2))[:, None], np.full(60, z)]) for q, z in ((0.0146, 0.1915), (0.0149, 0.1922), (0.0149, 0.2030), (0.0138, 0.2040))], angle=35); k.c(cap, "white"); z = 0.006 + level * 0.170; pr = [(max(r - 0.0007, 0), max(y, 0.0056)) for r, y in prof if y < z]; rz = np.interp(z, [p[1] for p in prof[3:]], [p[0] for p in prof[3:]]) - 0.0007
    wat = hl.lathe("water", pr + [(rz, z), (0, z)], mat=k.m("k_water"), n=24); bend(wat, dent); tip = (90, 0, 0) if lying else (0, 0, 0); body = hl.join([o, lab, cap], "bottle"); dz = R if lying else GAP; M = Matrix.Translation((0, 0.10 if lying else 0, dz + (GAP if lying else 0))) @ Matrix.Rotation(RAD(tip[0]), 4, "X")
    for q in (body, wat): q.data.transform(M); q.data.update()
    if lying: hl.delete(wat)
    else: ctx.hs(join_at([wat], "water_still", root), {"part": "water_still"})
    join_at([body], "water_bottle", root); k.cols(root, ((R * 1.42, R * 1.42, 0.125) if not lying else (R * 1.42, 0.125, R * 1.42), (0, 0.0375 if lying else 0, 0.0625 + GAP if not lying else R + GAP)), *([((R * 0.77, R * 1.85, 0.125), (0, 0, 0.0625 + GAP)), ((R * 1.85, R * 0.77, 0.125), (0, 0, 0.0625 + GAP)), ((0.026, 0.026, 0.080), (0, 0, 0.163 + GAP))] if not lying else [((R * 0.77, 0.125, R * 1.94), (0, 0.0375, R + GAP)), ((R * 1.94, 0.125, R * 0.77), (0, 0.0375, R + GAP)), ((0.026, 0.080, 0.026), (0, -0.063, R + GAP))]))
    return k.prop(root, 0.016 + 0.5 * level, "plastic", "water bottle", "compound", **({} if lying else {"behavior": "half_full", "level": round(level, 3), "profile": [[round(max(r - 0.0009, 0.0), 4), round(y + GAP + 0.0006, 4)] for r, y in prof[2:] if y < 0.186][::2], "liquid": "water"}))

def steel(ctx, k, root, color=None, **_):
    c = ["teal", "blackmatte", "blush"][(k.seed if color is None else color) % 3]; r, h = 0.0362, 0.2140; st = k.m("stainless_brushed"); f = lambda p: hl.catmull([(a, b, 0) for a, b in p], 4)
    o = hl.lathe("paint", [(r - 0.0004, 0.0060), (r, 0.0064)] + [(r, z) for z in np.linspace(0.020, 0.172, 9)] + [(a, b) for a, b, _ in f([(r, 0.174), (r - 0.0035, 0.187), (0.0250, 0.1985), (0.0225, 0.2045), (0.0223, 0.2085)])], n=26); k.c(o, c)
    a0 = k.r.uniform(-1.2, 1.2); bend(o, lambda q: q - q * [1, 1, 0] / np.maximum(np.hypot(q[:, 0], q[:, 1]), 1e-6)[:, None] * (0.0026 * np.exp(-((np.arctan2(q[:, 0], -q[:, 1]) - a0) / 0.24) ** 2 - ((q[:, 2] - 0.045) / 0.014) ** 2))[:, None])
    foot = hl.lathe("foot", [(0, 0.0022), (r - 0.010, 0.0018), (r - 0.0065, 0), (r - 0.0022, 0.0001), (r - 0.0007, 0.0022), (r - 0.0006, 0.0062)], mat=st, n=26); neck = hl.lathe("neck", [(0.0221, 0.2060), (0.0221, 0.2120), (0.0210, 0.2125)], mat=st, n=22)
    lid = hl.lathe("lid", [(0.0243, 0.2112), (0.0250, 0.2120), (0.0250, 0.2360), (0.0236, 0.2380), (0, 0.2380)], n=22); loop = hl.sweep("loop", hl.fillet_path([(-0.0212, 0, 0.234), (-0.0205, 0, 0.2590), (0.0205, 0, 0.2590), (0.0212, 0, 0.234)], 0.012, 5), hl.rounded_rect(0.0150, 0.0055, 0.0020, 2), up=(0, 1, 0)); loop.data.transform(Matrix.Identity(4)); P = [o, foot, neck, k.c(lid, "blackmatte"), k.c(loop, "blackmatte")]
    chips_ = [hl.sphere("chip", 1, ((r - 0.0001) * math.sin(a), -(r - 0.0001) * math.cos(a), z), st, None, 8, (0.0006, 0.0006, 0.0011)) for a, z in [(k.r.uniform(-1, 1), k.r.uniform(0.008, 0.03)) for _ in range(5)]]
    j = hl.join(P + chips_, "steel"); pose(j, (0, 0, k.r.uniform(0, 360))); join_at([j], "steel_bottle", root); return k.prop(root, 0.34 + 0.2 * k.r.random(), "metal_thin", "steel bottle")

def travel_mug(ctx, k, root, color=None, **_):
    c = ["charcoal", "forest", "cream"][(k.seed if color is None else color) % 3]; st = k.m("stainless_brushed"); r = lambda z: 0.0330 + 0.0080 * min(1, z / 0.15)
    P = [hl.lathe("steel", [(0, 0.002), (0.024, 0.0016), (0.0275, 0), (0.0312, 0.0002), (0.0326, 0.0022), (r(0.012), 0.012), (r(0.046), 0.046)], mat=st, n=28), hl.lathe("steel2", [(r(0.112), 0.112), (r(0.150), 0.150), (0.0405, 0.1525)], mat=st, n=28), k.c(hl.lathe("grip", [(r(0.045), 0.045), (r(0.046) + 0.0013, 0.0462)] + [(r(z) + 0.0013 - 0.0005 * (i % 2), z) for i, z in enumerate(np.linspace(0.050, 0.108, 15))] + [(r(0.112) + 0.0013, 0.1118), (r(0.113), 0.113)], n=28), c)]
    lid = hl.lathe("lid", [(0.0400, 0.1505), (0.0424, 0.1515), (0.0428, 0.1560), (0.0418, 0.1690), (0.0405, 0.1716), (0.0385, 0.1716), (0.0372, 0.1690), (0.0366, 0.1668), (0, 0.1655)], n=28); P.append(k.c(lid, "blackmatte")); P.append(k.c(hl.box("slider", (0.015, 0.024, 0.0050), (0, -0.0135, 0.1680), None, None, 0.0016), "charcoal")); P.append(k.c(hl.cyl("hole", 0.0040, 0.0004, (0, 0.027, 0.1662), None, None, 0, 14), "black"))
    P.append(k.c(hl.sphere("drip", 1, (0.0050, -0.0418, 0.1640), None, None, 8, (0.0012, 0.0004, 0.0040)), "brown")); j = hl.join(P, "mug"); pose(j, (0, 0, k.r.uniform(-60, 60))); join_at([j], "travel_mug", root); return k.prop(root, 0.29 + 0.18 * k.r.random(), "metal_thin", "travel mug")

KINDS = {f.__name__: f for f in (water, steel, travel_mug)}
def build(ctx, seed=0, kind="water", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("bottle_" + kind), **p)
