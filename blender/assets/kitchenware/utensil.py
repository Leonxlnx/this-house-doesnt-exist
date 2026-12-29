"""Kitchen tools as single loose things, lying the way they come to rest. Long ones (kinds of cookware_tools_common.KINDS) lie along X, handle to -X, origin below the middle of their mass; flip=True lays them on their face.
Others stand or lie on their own base: grater, measuring_cup (n = 0 to 3: 1, 1/2, 1/3, 1/4 cup, handle to +X), measuring_spoons (on a ring), rolling_pin (along X), spoon_rest (long side along X), trivet (cork), timer (the top turns)."""
import hl
import cookware_common as cw, cookware_sizes_common as S, cookware_tools_common as ct
META = {"id": "utensil", "size": [0.32, 0.06, 0.02], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math

def middle(cols):
    """Middle of the mass from the boxes of a tool."""
    v = np.array([a[0] * a[1] * a[2] for a, *_ in cols]); c = np.array([b for _, b, *_ in cols], float); return (v[:, None] * c).sum(0) / v.sum()

def tool(ctx, k, root, kind, flip):
    P, d = ct.make(k, kind); o = k.body(root, P, kind); M = [[0, 0, 1, 0], [-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 0, 1]] if not flip else [[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]
    M = cw.Matrix(M); o.data.transform(M); o.data.update(); com = np.array(M.to_3x3()) @ middle(d["cols"]); com = cw.settle(o, com); return k.done(root, d["mass"], d["mat"], d["name"], "hull", com=[round(float(c), 4) for c in com])

def grater(ctx, k, root):
    R = []; h = 0.205; f = lambda z: 1 - 0.27 * z / h
    def ring(z, i): R.append([(x, y, z) for x, y in hl.rounded_rect(0.104 * f(z) - 2 * i, 0.078 * f(z) - 2 * i, 0.010, 4)])
    for z in (0.0, 0.050, 0.100, 0.150, h): ring(z, 0.0)
    ring(h, 0.0009); ring(0.1, 0.0009); ring(0.0, 0.0009); R.append(R[0]); st = k.steel(); o = cw.loft("grater", R, None, caps=False, angle=40); P = [k.scrap(o, "mesh", 0.044)]
    P.append(k.c(cw.loft("foot", [[(x, y, z) for x, y in hl.rounded_rect(0.104 + a, 0.078 + a, 0.011, 4)] for z, a in ((0.0, -0.004), (0.0, 0.0030), (0.0012, 0.0040), (0.0120, 0.0030), (0.0128, 0.0010))], None, caps=False), "black")); x = 0.104 * f(h) / 2
    P.append(hl.box("lid", (2 * x - 0.004, 0.078 * f(h) - 0.004, 0.0010), (0, 0, h - 0.0007), st, None, 0.0003)); P.append(cw.bar("arch", [(-x + 0.004, 0, h - 0.006), (-x + 0.005, 0, h + 0.010), (-x + 0.016, 0, h + 0.029), (0, 0, h + 0.034), (x - 0.016, 0, h + 0.029), (x - 0.005, 0, h + 0.010), (x - 0.004, 0, h - 0.006)], 0.0026, 0.0160, st, up=(0, 1, 0), steps=4, n=10, p=4, round_ends=(0, 0)))
    P.append(k.c(cw.bar("grip", [(-0.024, 0, h + 0.0330), (0, 0, h + 0.0350), (0.024, 0, h + 0.0330)], 0.0100, 0.0210, None, up=(0, 1, 0), steps=3, n=14, p=2.6, round_ends=(0.8, 0.8)), "black"))
    o = k.body(root, P, "grater"); o.location = (0, 0, G); k.hull(root, pts=[(x, y, z + G) for z in (0.0, h) for x, y in hl.rounded_rect(0.108 * f(z), 0.082 * f(z), 0.012, 3)]); ctx.col(root, (0.070, 0.020, 0.012), (0, 0, h + 0.033 + G)); return k.done(root, 0.265, "metal_thin", "box grater", "compound")

CUPS = ((0.0412, 0.0480, 0.057), (0.0340, 0.0355, 0.041), (0.0300, 0.0305, 0.034), (0.0268, 0.0275, 0.028))          # radius, height, mass: 1, 1/2, 1/3, 1/4 cup
def measuring_cup(ctx, k, root, n=0):
    r, h, m = CUPS[n]; sh = S.shell(S.side(r - 0.0012, r, h, 0.0050), 0.0008, 0.0009, "roll", 0.0012); o = k.vessel("cup", sh, k.steel(), k.satin(), 40); L = 0.078 - n * 0.004
    b = cw.bar("handle", [(r - 0.0004, 0, h - 0.0018), (r + 0.010, 0, h - 0.0016), (r + L, 0, h - 0.0016)], [0.0200, 0.0125, 0.0155], 0.0016, k.steel(), n=12, p=5, round_ends=(0, 1)); q = hl.box("mark", (0.030, 0.0100, 0.0003), (r + L - 0.026, 0, h - 0.00072), k.sheet, None, 0); k.pic(q, f"mark_{n}", "z")
    e = k.body(root, [o, b, q], "cup"); e.location = (0, 0, G); k.cols_round(root, sh, 10, 0.0030, [((L, 0.0150, 0.0024), (r + L / 2, 0, h - 0.0016 + G))]); return k.done(root, m * 1.35, "metal_thin", ("one cup measure", "half cup measure", "third cup measure", "quarter cup measure")[n], "compound", com=[round(r * 0.45, 4), 0, round(h * 0.42, 4)] if n < 3 else [round(r * 0.75, 4), 0, round(h * 0.42, 4)])

def measuring_spoons(ctx, k, root):
    P = []; T = ((-38, 0.0190, 0.0100), (-8, 0.0155, 0.0088), (18, 0.0112, 0.0070), (40, 0.0090, 0.0060))
    for i, (a, r, h) in enumerate(T):
        n = 5; out = [(r * math.sin(cw.RAD(90 * j / n)), h * (1 - math.cos(cw.RAD(90 * j / n)))) for j in range(n + 1)]; ins = [(x * 0.95, h - (h - z) * 0.93) for x, z in out[::-1]]; ins[-1] = (0, h - h * 0.93); o = hl.lathe("bowl", out + ins, mat=k.steel(), n=18); cw.rot(o, z=a, at=(0.084 * math.cos(cw.RAD(a)), 0.084 * math.sin(cw.RAD(a)), 0)); P.append(o)
        z = 0.0034 + 0.0015 * i; b = cw.bar("handle", [(-0.006, 0, z), (0.012, 0, z), (0.055, 0, max(z, h * 0.75)), (0.084 - r + 0.0010, 0, h - 0.0008)], [0.0105, 0.0110, 0.0085, 0.0100], 0.0012, k.steel(), steps=3, n=10, p=5, round_ends=(1, 0)); cw.rot(b, z=a); P.append(b)
    P.append(cw.rot(hl.tube("ring", [(0.0105 * a, 0.0105 * b, 0) for a, b in hl.circle(1.0, 24)], 0.0010, mat=k.steel(), n=6, closed=True), x=16, at=(-0.0085, 0, 0.0040))); o = k.body(root, P, "spoons"); o.location = (0, 0, G); return k.done(root, 0.058, "metal_thin", "measuring spoons")

def rolling_pin(ctx, k, root):
    r = 0.0262; p = hl.lathe("pin", [(0, -0.2300), (0.0060, -0.2300), (0.0105, -0.2255), (0.0138, -0.2050), (0.0118, -0.1650), (0.0095, -0.1420), (0.0100, -0.1400), (0.0105, -0.1385), (r - 0.0030, -0.1370), (r, -0.1340), (r, 0.1340), (r - 0.0030, 0.1370), (0.0105, 0.1385), (0.0100, 0.1400), (0.0095, 0.1420), (0.0118, 0.1650), (0.0138, 0.2050), (0.0105, 0.2255), (0.0060, 0.2300), (0, 0.2300)], n=40); cw.rot(p, y=90, at=(0, 0, r + G)); o = k.body(root, [k.wood(p, "maple", "x")], "pin")
    c = hl.cyl("col_barrel", r, 0.268, (-0.134, 0, r + G), None, root, 0, 20, axis="x"); c.display_type = "WIRE"; c.hide_render = True; ctx.hs(c, {"collider": "cylinder"})
    for s in (-1, 1): ctx.col(root, (0.088, 0.019, 0.019), (s * 0.183, 0, r + G))
    return k.done(root, 0.52, "wood", "rolling pin", "compound", rolls=True)

def spoon_rest(ctx, k, root, glaze="k_stoneware"):
    """Shallow oval saucer with a dent in the rim where the handle lies (at -X)."""
    R = []; n = 40
    for w, l, z in ((0.068, 0.176, 0.0), (0.078, 0.188, 0.0008), (0.092, 0.206, 0.0085), (0.0985, 0.2145, 0.0160), (0.0978, 0.2140, 0.0178), (0.0950, 0.2110, 0.0182), (0.0920, 0.2080, 0.0168), (0.080, 0.192, 0.0095), (0.066, 0.174, 0.0055), (0.030, 0.090, 0.0050)): R.append([(l / 2 * a, w / 2 * b, z) for a, b in hl.circle(1.0, n)])
    o = cw.loft("rest", R, ctx.mat(glaze), angle=60); cw.bend(o, lambda P: P - np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0062 * np.clip((P[:, 2] - 0.006) / 0.012, 0, 1) * np.exp(-(P[:, 1] / 0.014) ** 2) * (P[:, 0] < 0)], 1)); b = k.body(root, [o], "rest"); b.location = (0, 0, G); ctx.col(root, (0.170, 0.066, 0.0050), (0, 0, 0.0025 + G))
    for a in range(12):
        t = cw.RAD(30 * a); x, y = 0.0985 * math.cos(t), 0.0440 * math.sin(t); d = math.degrees(math.atan2(0.0440 * math.cos(t), -0.0985 * math.sin(t))); L = 0.058 * abs(math.sin(t)) + 0.027 * abs(math.cos(t)); h = 0.0110 if a == 6 else 0.0170; ctx.col(root, (L, 0.0050, h), (x, y, h / 2 + G), (0, 0, d))
    return k.done(root, 0.235, "ceramic", "spoon rest", "compound", breakable=True)

def trivet(ctx, k, root):
    o = hl.cyl("cork", 0.0950, 0.0095, (0, 0, G), k.sheet, None, 0.0014, 48); k.body(root, [k.scrap(o, "cork", 0.060)], "trivet"); return k.done(root, 0.062, "foam", "cork trivet", "cylinder")

def timer(ctx, k, root):
    b = k.c(hl.lathe("base", [(0, 0), (0.0290, 0), (0.0305, 0.0015), (0.0310, 0.0180), (0.0300, 0.0192), (0, 0.0192)], n=40), "red"); k.body(root, [b, k.c(hl.box("mark", (0.0016, 0.0012, 0.0080), (0, -0.0310, 0.0130), k.sheet, None, 0), "white")], "base").location = (0, 0, G); t = hl.empty("dial", (0, 0, 0.0196 + G), root); a = k.c(hl.lathe("top", [(0, 0), (0.0296, 0), (0.0300, 0.0010), (0.0270, 0.0100), (0.0245, 0.0112), (0, 0.0112)], n=40), "red"); q = hl.cyl("face", 0.0240, 0.0003, (0, 0, 0.0112), k.sheet, None, 0, 40); k.pic(q, "dial_t", "z"); r = cw.bar("wing", [(0, -0.0190, 0.0150), (0, 0.0190, 0.0150)], 0.0062, 0.0090, None, n=12, p=3, round_ends=(1, 1)); k.body(t, [a, q, k.c(r, "red")], "dial")
    ctx.hs(t, {"joint": "rotary", "axis": "z", "min": 0, "max": 330, "name": "kitchen timer", "feel": "knob_click", "part": "dial"}); ctx.col(t, (0.050, 0.050, 0.019), (0, 0, 0.0096)); ctx.col(root, (0.0560, 0.0560, 0.0190), (0, 0, 0.0095 + G)); return k.done(root, 0.092, "plastic", "kitchen timer", "compound")

OWN = {"grater": grater, "measuring_cup": measuring_cup, "measuring_spoons": measuring_spoons, "rolling_pin": rolling_pin, "spoon_rest": spoon_rest, "trivet": trivet, "timer": timer}
def build(ctx, seed=0, kind="wooden_spoon", flip=False, n=0):
    kind = {"zester": "microplane", "spatula": "silicone_spatula", "brush": "pastry_brush"}.get(kind, kind); k = cw.Kit(ctx, seed); root = ctx.root(kind)          # other names other builders use
    if kind == "measuring_cup": return measuring_cup(ctx, k, root, n)
    return OWN[kind](ctx, k, root) if kind in OWN else tool(ctx, k, root, kind, flip)
