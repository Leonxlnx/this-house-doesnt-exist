"""Lamps of the decor pack. kind: jug (table lamp on an ochre or teal glazed body, white linen shade, 0.50 high; scarf=True: Nora has knotted a thin scarf round the neck of the jug, its point hangs over the belly) | mushroom (small lamp for the hall console: teal enamel dome on a brass stem, 0.31 high).
One prop, behaviour `lamp` (app/src/behaviors/lamp.js), rotary key `switch`; group = its light group. Origin: base, middle, front -Y; the cord leaves at the back (+Y) and ends 60 mm behind the foot."""
from decor_common import *
from lamp_common import bulb, fitter, lights, shade
META = {"id": "lamp", "size": [0.30, 0.30, 0.50], "room": "f2_guest"}
BODY = {"jug": [(0, 0.0012), (0.046, 0.0012), (0.0490, 0.0040), (0.0600, 0.0260), (0.0760, 0.0620), (0.0820, 0.1000), (0.0760, 0.1380), (0.0560, 0.1720), (0.0340, 0.1950), (0.0250, 0.2100), (0.0245, 0.2220), (0.0275, 0.2300), (0.0240, 0.2340), (0, 0.2345)]}

def _key(ctx, k, root, at, out):
    t = join_at([bake(hl.cyl("k1", 0.0020, 0.014, (0, 0, 0), k.m("liv_brass"), None, 0.0003, 10, axis="y")), bake(hl.box("k2", (0.0120, 0.0080, 0.0042), (0, out, 0), k.m("liv_plastic_black"), None, 0.0015, 3))], "lamp_switch", root, at); ctx.hs(t, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(t, (0.016, 0.022, 0.012), (0, -0.010, 0))

def _scarf(k):
    """Thin cotton square, folded over once and knotted round the neck of the jug like a kerchief: a rolled band, the point hangs a little beside the front, the knot and its two ends at the back right.
    JUG = the outline of the pot plus 3 mm; from the belly (z 0.100) downwards the cloth hangs free, its point ends about 0.04 over the table."""
    JUG = np.array([(0.0300, 0.2070), (0.0372, 0.1955), (0.0592, 0.1722), (0.0790, 0.1385), (0.0852, 0.1000), (0.0862, 0.0150)]); way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(JUG, axis=0).T))]); at = lambda l: (np.interp(l, way, JUG[:, 0]), np.interp(l, way, JUG[:, 1])); f0, fk = RAD(-76), RAD(66); P = []
    def dress(o, U, V, H):
        """Coral with an orange hem and small pale dots. U, V: place on the cloth, H: distance to the hem, per point of one side."""
        k.chip(o, "coral"); lv, lf, lt, _ = loops(o); Q = np.tile(np.stack([U.ravel(), V.ravel(), H.ravel()], 1), (2, 1)); u, v, h = (np.bincount(lf, Q[lv, i]) / lt for i in range(3)); row = np.floor(v / 0.026); dot = (np.abs((u / 0.030 + 0.5 * (row % 2)) % 1 - 0.5) < 0.11) & (np.abs((v / 0.026) % 1 - 0.5) < 0.24); k.chip(o, "ivory", lambda n_, c_: dot & (h > 0.016)); k.chip(o, "orange", lambda n_, c_: h < 0.010); P.append(o)
    f = np.linspace(-RAD(112), RAD(112), 53); q = 1 - np.abs(f) / RAD(112); L = 0.020 + 0.160 * q ** 0.85 + 0.0035 * np.sin(5.3 * f + 1); S = np.linspace(0, 1, 18)[:, None] * L[None]; r, z = at(S); fold = (0.5 + 0.5 * np.cos(13 * f + 1.4 * np.sin(2.1 * f + 0.6) + 0.9 * np.sin(4.7 * f))) ** 1.3
    r = r + (0.0012 + 0.0078 * np.clip((S - 0.015) / 0.15, 0, 1) ** 1.4) * fold; dress(sheet("scarf", np.stack([r * np.cos(f0 + f), r * np.sin(f0 + f), z], 2), None, t=0.0009, angle=120), 0.085 * np.tile(f, (18, 1)), S, L - S)
    a = np.linspace(0, 2 * math.pi, 27)[:-1]; P.append(k.chip(hl.tube("roll", [((0.0314 + 0.0008 * math.sin(3 * i)) * math.cos(i), (0.0314 + 0.0008 * math.sin(3 * i)) * math.sin(i), 0.2088 + 0.0011 * math.sin(2 * i + 1)) for i in a], 0.0046, n=8, closed=True), "coral")); P.append(k.chip(blob("knot", 0.0082, (0.0372 * math.cos(fk), 0.0372 * math.sin(fk), 0.2070), 12, (1.0, 1.0, 0.86)), "orange"))
    for turn, long, wide, w in ((-0.20, 0.112, 0.017, 0.4), (0.27, 0.083, 0.014, 2.1)):                      # two ends, not the same length, cut slantwise
        g = np.linspace(-1, 1, 7); t = np.linspace(0, 1, 11)[:, None]; S = t * long * (1 - 0.10 * (g[None] + 1)); r, z = at(S); r = r + 0.0038 + 0.0040 * t * (0.5 + 0.5 * np.cos(3.6 * g[None] + w)); h = fk + turn * t ** 0.8 + g[None] * (0.0032 + wide * t) / r; dress(sheet("scarf_end", np.stack([r * np.cos(h), r * np.sin(h), z], 2), None, t=0.0009, angle=120), g[None] * wide * t, S, S[-1:] - S)
    return P

def jug(ctx, k, root, group, watts, glaze, scarf):
    br = k.m("liv_brass"); h = 0.2340; r0, r1, sh = 0.150, 0.118, 0.185; z0 = h + 0.062; zt = z0 + sh; P = [hl.lathe("pot", BODY["jug"], mat=k.m(glaze), n=52, smooth_profile=False), hl.cyl("felt", 0.0445, 0.0014, (0, 0, 0), k.m("liv_felt"), None, 0.0003, 32)]
    P.append(hl.lathe("cap", [(0, h - 0.002), (0.0230, h - 0.002), (0.0240, h + 0.001), (0.0110, h + 0.004), (0.0064, h + 0.007), (0.0060, h + 0.016), (0.0150, h + 0.018), (0.0188, h + 0.023), (0.0188, h + 0.056), (0.0172, h + 0.060), (0.0172, h + 0.074), (0, h + 0.076)], mat=br, n=32))
    for s in (-1, 1): P.append(hl.tube("harp", [(s * 0.012, 0, h + 0.020), (s * 0.044, 0, h + 0.055), (s * 0.050, 0, h + 0.125), (s * 0.026, 0, zt - 0.045), (0, 0, zt - 0.017)], 0.0015, mat=br, n=7, fillet=0.03))
    P += fitter(ctx, r1 - 0.0015, zt - 0.015, br, 0.011); P.append(hl.lathe("finial", [(0, zt - 0.016), (0.0060, zt - 0.015), (0.0050, zt - 0.009), (0.0074, zt - 0.004), (0.0060, zt - 0.0006), (0, zt)], mat=br, n=20)); P.append(hl.tube("cord", hl.catmull([(0.0, 0.0440, 0.0060), (0.002, 0.070, 0.0032), (0.010, 0.104, 0.0030)], 6), 0.0026, mat=k.m("liv_yarn_ivory"), n=7)); join_at([bake(p) for p in P], "lamp_body", root)
    s = shade(ctx, r0, r1, sh, z0, group); s.parent = root; bulb(ctx, h + 0.072, group, root, 0.92); lights(ctx, root, h + 0.122, r0, group, watts); _key(ctx, k, root, (0, -0.0178, h + 0.040), -0.0178)
    if scarf: join_at([bake(o) for o in _scarf(k)], "scarf", root)
    k.cols(root, ((0.092, 0.092, 0.012), (0, 0, 0.006)), ((0.132, 0.132, 0.17), (0, 0, 0.100)), ((r0 * 1.55, r0 * 1.55, sh), (0, 0, z0 + sh / 2))); return 2.1

def mushroom(ctx, k, root, group, watts, glaze, scarf):
    br = k.m("liv_brass"); r = 0.098; z0 = 0.200; dome = [(r, z0), (r * 0.985, z0 + 0.018), (r * 0.90, z0 + 0.046), (r * 0.72, z0 + 0.070), (r * 0.46, z0 + 0.086), (0.020, z0 + 0.0930), (0.0105, z0 + 0.0940)]; t = 0.0012; P = [hl.lathe("dome", dome + [(0.0105, z0 + 0.0940 - t)] + [(max(a - t, 0.0105), b - t * 0.6) for a, b in dome[::-1][1:]] + [(r - t, z0), (r, z0)], mat=k.m(glaze), n=56)]
    P.append(hl.lathe("foot", [(0, 0.0012), (0.060, 0.0012), (0.0625, 0.0030), (0.0630, 0.0110), (0.0600, 0.0145), (0.0200, 0.0170), (0.0085, 0.0230), (0.0064, 0.0340), (0.0064, z0 - 0.010), (0.0170, z0 - 0.006), (0.0185, z0 - 0.002), (0.0185, z0 + 0.020), (0, z0 + 0.021)], mat=br, n=44)); P.append(hl.cyl("felt", 0.058, 0.0014, (0, 0, 0), k.m("liv_felt"), None, 0.0003, 30)); P.append(hl.lathe("cap", [(0, z0 + 0.0900), (0.0140, z0 + 0.0934), (0.0140, z0 + 0.0962), (0.0060, z0 + 0.0985), (0.0050, z0 + 0.1050), (0.0075, z0 + 0.1090), (0, z0 + 0.1130)], mat=br, n=24))
    for i in range(3): a = 2 * math.pi * i / 3 + 0.5; P.append(hl.tube("spoke", [(0.017 * math.cos(a), 0.017 * math.sin(a), z0 + 0.012), (0.050 * math.cos(a), 0.050 * math.sin(a), z0 + 0.030), ((r - 0.006) * math.cos(a), (r - 0.006) * math.sin(a), z0 + 0.0220)], 0.0013, mat=br, n=6, fillet=0.01))
    P.append(hl.tube("cord", hl.catmull([(0.0, 0.0600, 0.0060), (0.002, 0.086, 0.0032), (0.010, 0.118, 0.0030)], 6), 0.0026, mat=k.m("liv_yarn_ivory"), n=7)); join_at([bake(p) for p in P], "lamp_body", root); bulb(ctx, z0 + 0.0190, group, root, 0.62); lights(ctx, root, z0 + 0.030, 0.045, group, watts); _key(ctx, k, root, (0, -0.0060, z0 - 0.034), -0.0130)
    k.cols(root, ((0.112, 0.112, 0.016), (0, 0, 0.008)), ((0.020, 0.020, z0), (0, 0, z0 / 2)), ((r * 1.62, r * 1.62, 0.085), (0, 0, z0 + 0.044))); return 1.4

def build(ctx, seed=0, kind="jug", group="f2_guest_bed", watts=7, glaze=None, scarf=False):
    k = K(ctx, seed); root = ctx.root("lamp_" + kind); mass = {"jug": jug, "mushroom": mushroom}[kind](ctx, k, root, group, watts, glaze or {"jug": "decor_glaze_ochre", "mushroom": "decor_glaze_teal"}[kind], scarf)
    ctx.hs(root, {"prop": True, "mass": mass, "mat": "ceramic" if kind == "jug" else "metal", "collider": "compound", "behavior": "lamp", "group": group, "name": "table lamp"}); return thin(root, 0.6, bulb=0.7, lamp_switch=1, scarf=1)
