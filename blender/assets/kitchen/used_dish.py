"""One piece of crockery, glass or cutlery that comes out of the cupboard of this house and was used today: for the racks of the dishwasher, the nook, the sink.
Same shapes as the clean stacks in cabinetry_stock. kind picks it, glaze 0 white, 1 speckled, 2 blue, 3 green stoneware (Ellie's), 4 blue enamel; plastic cup and straw: 0 teal, 1 orange.
dirt: name of a stain in the appliances atlas ("sauce", "crumbs", "syrup", "oats", "milk", "coffee", "drip") or None; spoons: "coffee" or "milk" (a dried puddle), knife: "butter". The stain is a part of its own: behaviour used_dish takes it away when the dishwasher is done.
Origin: middle of the underside, handle to +X, cutlery lies along Y with its head at +Y. SIZE: radius (or half width, half length) and height, for the layout.
"""
import sys, math, random
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, appliances_common as ac, range_common as rc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "used_dish", "size": [0.272, 0.272, 0.0236], "room": "f1_kitchen"}
SIZE = {"kid": (0.034, 0.092), "prep": (0.029, 0.033), "straw": (0.0140, 0.008), "plate": (0.136, 0.0236), "side": (0.104, 0.0194), "bowl": (0.079, 0.0628), "mug": (0.0425, 0.094), "tumbler": (0.038, 0.112), "tall": (0.0345, 0.148), "wine": (0.041, 0.206), "mixing": (0.112, 0.098), "box": (0.083, 0.052), "lid": (0.086, 0.009), "fork": (0.0125, 0.020), "knife": (0.0100, 0.010), "spoon": (0.0210, 0.018), "tea": (0.0160, 0.014), "spatula": (0.0270, 0.013)}
GLAZE = ("porcelain_white", "ceramic_speckled", "ceramic_glaze_blue", "k_stoneware_green", "k_enamel_cobalt")
NAME = {"kid": "kid's cup", "prep": "small glass bowl", "straw": "straw", "plate": "dinner plate", "side": "small plate", "bowl": "cereal bowl", "mug": "mug", "tumbler": "glass", "tall": "tall glass", "wine": "wine glass", "mixing": "mixing bowl", "box": "food box", "lid": "lid of a food box", "fork": "fork", "knife": "table knife", "spoon": "spoon", "tea": "teaspoon", "spatula": "spatula"}
MASS = {"kid": 0.045, "prep": 0.085, "straw": 0.010, "plate": 0.62, "side": 0.33, "bowl": 0.36, "mug": 0.34, "tumbler": 0.24, "tall": 0.27, "wine": 0.17, "mixing": 1.05, "box": 0.11, "lid": 0.045, "fork": 0.052, "knife": 0.078, "spoon": 0.054, "tea": 0.027, "spatula": 0.070}

def profile(kind):
    """Closed line from the middle of the underside round the rim to the middle of the inside."""
    r, h = SIZE[kind]
    if kind == "plate": return [(0, 0.0040), (r * 0.52, 0.0040), (r * 0.56, 0.0002), (r * 0.60, 0), (r * 0.64, 0.0030), (r * 0.74, 0.0085), (r * 0.98, 0.0205), (r, 0.0222), (r * 0.988, 0.0236), (r * 0.74, 0.0135), (r * 0.62, 0.0080), (0, 0.0078)]
    if kind == "side": return [(0, 0.0035), (r * 0.52, 0.0035), (r * 0.57, 0.0002), (r * 0.61, 0), (r * 0.66, 0.0030), (r * 0.98, 0.0165), (r, 0.0180), (r * 0.986, 0.0194), (r * 0.70, 0.0090), (r * 0.60, 0.0070), (0, 0.0068)]
    if kind == "bowl": return [(0, 0.0045), (r * 0.42, 0.0045), (r * 0.45, 0.0002), (r * 0.50, 0), (r * 0.53, 0.0040), (r * 0.74, 0.0160), (r * 0.92, 0.0380), (r * 0.985, 0.0600), (r * 0.985, 0.0625), (r * 0.962, 0.0628), (r * 0.945, 0.0600), (r * 0.88, 0.0390), (r * 0.70, 0.0200), (r * 0.40, 0.0095), (0, 0.0090)]
    if kind == "mug": return [(0, 0.0030), (r * 0.66, 0.0030), (r * 0.72, 0.0004), (r * 0.80, 0), (r * 0.90, 0.0040), (r * 0.985, 0.0140), (r, 0.0300), (r, h - 0.0025), (r - 0.0010, h - 0.0004), (r - 0.0024, h), (r - 0.0038, h - 0.0010), (r - 0.0042, h - 0.0040), (r - 0.0042, 0.0180), (r * 0.70, 0.0075), (0, 0.0070)]
    if kind in ("tumbler", "tall"): return [(0, 0.0030), (r * 0.62, 0.0030), (r * 0.70, 0), (r * 0.80, 0.0008), (r * 0.84, 0.0045), (r - 0.0008, h - 0.0010), (r - 0.0014, h), (r - 0.0022, h - 0.0010), (r * 0.80, 0.0140), (r * 0.70, 0.0105), (0, 0.0100)]
    if kind == "kid": return [(0, 0.0022), (r * 0.70, 0.0022), (r * 0.74, 0), (r * 0.80, 0), (r * 0.84, 0.0030), (r - 0.0005, h - 0.0024), (r - 0.0008, h - 0.0004), (r - 0.0014, h), (r - 0.0022, h - 0.0006), (r - 0.0024, h - 0.0030), (r * 0.79, 0.0062), (r * 0.70, 0.0044), (0, 0.0042)]
    if kind == "prep": return [(0, 0.0020), (r * 0.55, 0.0020), (r * 0.62, 0), (r * 0.70, 0.0004), (r * 0.90, 0.0100), (r - 0.0008, h - 0.0010), (r - 0.0013, h), (r - 0.0021, h - 0.0009), (r * 0.84, 0.0115), (r * 0.60, 0.0046), (0, 0.0040)]
    if kind == "wine": return [(0, 0.0010), (0.0300, 0), (0.0335, 0.0006), (0.0338, 0.0016), (0.0300, 0.0026), (0.0120, 0.0062), (0.0050, 0.0120), (0.0036, 0.0240), (0.0036, 0.0780), (0.0060, 0.0880), (0.0180, 0.0960), (0.0320, 0.1120), (0.0405, 0.1370), (0.0395, 0.1620), (0.0330, 0.2050), (0.0324, 0.2060), (0.0317, 0.2050), (0.0384, 0.1620), (0.0393, 0.1370), (0.0310, 0.1132), (0.0170, 0.0980), (0, 0.0935)]
    # mixing bowl: thick stoneware with a rolled collar
    return [(0, 0.0050), (r * 0.44, 0.0050), (r * 0.48, 0.0003), (r * 0.54, 0), (r * 0.58, 0.0035), (r * 0.80, 0.0240), (r * 0.93, 0.0560), (r * 0.955, 0.0800), (r * 0.995, 0.0815), (r, 0.0860), (r, 0.0940), (r * 0.985, 0.0972), (r * 0.955, 0.0980), (r * 0.925, 0.0960), (r * 0.895, 0.0560), (r * 0.765, 0.0275), (r * 0.52, 0.0110), (0, 0.0090)]

def inner(kind, zs):
    """Points (r, z) on the inside wall at the heights zs, read from the profile."""
    p = profile(kind); top = max(range(len(p)), key=lambda i: p[i][1]); q = sorted(p[top:], key=lambda c: c[1]); out = []
    for z in zs:
        for (r0, z0), (r1, z1) in zip(q, q[1:]):
            if z0 <= z <= z1 and z1 - z0 > 1e-6: out.append((r0 + (r1 - r0) * (z - z0) / (z1 - z0), z)); break
    return out

def bowl_of_spoon(ctx, a, b, depth, mat, at):
    """Hollow oval of a spoon, half width a, half length b. A square grid is pulled over the ellipse, so no pole and no slivers."""
    def fn(u, v):
        x, y = 2 * u - 1, 2 * v - 1; p, q = x * math.sqrt(1 - y * y / 2), y * math.sqrt(1 - x * x / 2); k = min(p * p + q * q, 1.0); egg = 1 - 0.13 * q; return (a * p * egg, b * q, -depth * (1 - k) ** 0.9 * (1 + 0.12 * q))
    return hl.grid("bowl", 2 * a, 2 * b, 12, 16, fn, at, ctx.mat(mat), None, thickness=0.0013)

def handle(ctx, L0, L1, w_end, w_neck, mat, t=0.0024, rise=0.012):
    """Flat steel handle from y = L0 (end) to L1 (neck): wide and thin at the end, narrow and thicker at the neck, a long low arch."""
    S = []; n = 12
    for i in range(n + 1):
        k = i / n; y = L0 + (L1 - L0) * k; w = w_neck + (w_end - w_neck) * max(0.0, 1 - k * 1.25) ** 1.5; w *= 1 - 0.55 * max(0.0, (0.08 - k) / 0.08) ** 2; tt = t * (0.78 + 0.5 * k); z = rise * math.sin(math.pi * (0.04 + 0.72 * k)) ** 1.2
        S.append(ac.along_y([(x, q + z, y) for x, q, _z in ac.egg(w, tt, 0, n=12, e=2.8)]))
    return ac.skin(ctx, "handle", S, mat)

def cutlery(ctx, root, kind, glaze=0):
    """Returns how far the piece was moved up to lie on z 0: stains need it."""
    st = "k_steel"
    if kind in ("spoon", "tea"):
        k = 1.0 if kind == "spoon" else 0.74; a, b = 0.0205 * k, 0.0305 * k; L = 0.190 * k; y1 = L / 2 - 2 * b
        P = [handle(ctx, -L / 2, y1 + 0.006 * k, 0.0200 * k, 0.0062 * k, st, 0.0025 * k, 0.012 * k), bowl_of_spoon(ctx, a, b, 0.0078 * k, st, (0, y1 + b, 0.0068 * k))]
        o = ac.one(P, kind, root); hull = 0.018 * k; ctx.col(root, (0.012 * k, L * 0.62, 0.008), (0, -L * 0.17, hull * 0.55)); ctx.col(root, (1.7 * a, 1.8 * b, 0.0075), (0, y1 + b, 0.0042)); ctx.col(root, (0.010, 0.012, 0.004), (0, -L / 2 + 0.010, 0.0024))
    elif kind == "fork":
        L = 0.196; P = [handle(ctx, -L / 2, 0.034, 0.0205, 0.0064, st)]; S = []
        for y, w, t, z in ((0.030, 0.0066, 0.0030, 0.0080), (0.040, 0.0100, 0.0026, 0.0068), (0.048, 0.0200, 0.0022, 0.0052), (0.056, 0.0246, 0.0020, 0.0040)): S.append(ac.along_y([(x, q + z, y) for x, q, _z in ac.egg(w, t, 0, n=16, e=3.2)]))
        P.append(ac.skin(ctx, "root", S, st))
        for i in range(4):
            x = (i - 1.5) * 0.0067; S = []
            for y, w, t, z in ((0.0555, 0.0045, 0.0019, 0.0040), (0.066, 0.0036, 0.0019, 0.0030), (0.080, 0.0032, 0.0018, 0.0042), (0.092, 0.0026, 0.0016, 0.0082), (0.098, 0.0014, 0.0011, 0.0110)): S.append(ac.along_y([(x + p, q + z, y) for p, q, _z in ac.egg(w, t, 0, n=8, e=3.0)]))
            P.append(ac.skin(ctx, "tine", S, st))
        o = ac.one(P, kind, root); ctx.col(root, (0.012, 0.120, 0.008), (0, -0.030, 0.0096)); ctx.col(root, (0.0245, 0.046, 0.0070), (0, 0.075, 0.0045)); ctx.col(root, (0.010, 0.012, 0.004), (0, -L / 2 + 0.010, 0.0024))
    elif kind == "knife":
        L = 0.226; S = []
        for y, w, t in ((-L / 2, 0.0110, 0.0040), (-L / 2 + 0.004, 0.0165, 0.0062), (-0.070, 0.0158, 0.0070), (-0.030, 0.0128, 0.0074), (-0.006, 0.0120, 0.0066), (0.002, 0.0140, 0.0040)): S.append(ac.along_y(ac.egg(w, t, y, n=14, e=2.6)))
        blade = [(-0.0060, 0.000), (0.0070, 0.000), (0.0085, 0.020), (0.0100, 0.070), (0.0092, 0.098), (0.0050, 0.1100), (0.0000, L / 2), (-0.0050, 0.1105), (-0.0068, 0.100), (-0.0066, 0.050)]
        P = [ac.skin(ctx, "grip", S, st), hl.extrude("blade", blade, 0.0015, (0, 0, -0.00075), ctx.mat(st), None, 0.0005, 1)]; o = ac.one(P, kind, root); ctx.col(root, (0.0155, L * 0.49, 0.0068), (0, -L * 0.25, 0.0036)); ctx.col(root, (0.0150, L * 0.48, 0.0020), (0, L * 0.25, 0.0036))
    elif kind == "straw":                                    # hard plastic, 21 cm; the orange one has its bend
        r = 0.0040; Y = [(-0.105, 0), (0.045, 0), (0.083, 0.0125), (0.105, 0.0190)] if glaze % 2 else [(-0.105, 0), (0.105, 0)]; x0 = 0.0095 if glaze % 2 else 0.0; path = [(x - x0, y, r) for y, x in Y]
        P = [hl.tube("straw", path, r, mat=ctx.mat("tableware_orange" if glaze % 2 else "tableware_teal"), n=12, fillet=0.02 if glaze % 2 else 0)] + [hl.cyl("hole", 0.0030, 0.0002, p, ctx.mat("range_void"), None, 0, 12, axis="y", origin="center") for p in (path[0], path[-1])]
        o = ac.one(P, kind, root); ctx.col(root, (0.008, 0.150, 0.008), (-x0, -0.030, 0.004)); ctx.col(root, (0.008, 0.062, 0.008), ((Y[-1][1] + Y[-2][1]) / 2 - x0 if glaze % 2 else 0, 0.074, 0.004), (0, 0, -17 if glaze % 2 else 0))
    else:                                                    # spatula: grey nylon handle, red silicone head, straight edge on one side
        P = [ac.skin(ctx, "grip", [ac.along_y(ac.egg(w, t, y, n=14, e=2.4)) for y, w, t in ((-0.130, 0.0120, 0.0060), (-0.126, 0.0190, 0.0100), (-0.090, 0.0200, 0.0110), (-0.020, 0.0130, 0.0090), (0.060, 0.0120, 0.0080), (0.075, 0.0110, 0.0060))], "k_plastic_grey")]
        S = [[(x, y, 0) for x, y in rc.fil([(-0.016, 0.052), (0.016, 0.052), (0.027, 0.066), (0.027, 0.134), (-0.024, 0.140), (-0.027, 0.066)], [0.004, 0.004, 0.008, 0.016, 0.005, 0.008], 4)]]
        c = (0.0, 0.096); body = [(0.0000, 0.90, ), (0.0016, 0.985), (0.0045, 1.0), (0.0074, 0.985), (0.0090, 0.90)]; P.append(ac.skin(ctx, "head", [[(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k, z - 0.0045) for x, y, _z in S[0]] for z, k in body], "k_silicone_red"))
        o = ac.one(P, kind, root); ctx.col(root, (0.017, 0.190, 0.0100), (0, -0.034, 0.0055)); ctx.col(root, (0.050, 0.082, 0.0085), (0, 0.096, 0.0055))
    dz = -ac.low(o); ac.rest(o); return dz

@lean.on
def build(ctx, seed=0, kind="plate", glaze=0, dirt=None):
    root = ctx.root("used_" + kind); r, h = SIZE[kind]; q = random.Random(seed * 31 + 5); M = ctx.mat; mat = "ceramic"; col = None; kw = {}; dz = 0.0
    clear = kind in ("tumbler", "tall", "wine", "prep"); g = "cabinetry_glass" if clear else ("tableware_teal", "tableware_orange")[glaze % 2] if kind == "kid" else GLAZE[glaze % len(GLAZE)]
    if kind in ("fork", "knife", "spoon", "tea", "spatula", "straw"):
        dz = cutlery(ctx, root, kind, glaze); mat = "plastic" if kind in ("spatula", "straw") else "metal"; col = "compound"
    elif kind in ("box", "lid"):
        w, d = 2 * r, 0.112; mat = "plastic"; col = "compound" if kind == "box" else "box"
        if kind == "box":
            R = [(w - 0.030, d - 0.030, 0.014, 0), (w - 0.022, d - 0.022, 0.018, 0), (w - 0.006, d - 0.006, 0.020, h - 0.006), (w, d, 0.022, h - 0.005), (w, d, 0.022, h - 0.0005), (w - 0.0026, d - 0.0026, 0.021, h), (w - 0.0090, d - 0.0090, 0.019, h - 0.0025), (w - 0.0250, d - 0.0250, 0.016, 0.0016), (w - 0.040, d - 0.040, 0.012, 0.0014)]
            rc.loft(ctx, "box", rc.rounded(R, {1: 0.004, 7: 0.004}, 3), "k_plastic_clear", root, cap0=True, segs=5)
            ctx.col(root, (w - 0.030, d - 0.030, 0.002), (0, 0, 0.001))
            for s in (-1, 1): ctx.col(root, (0.004, d - 0.012, h - 0.001), (s * (w / 2 - 0.007), 0, h / 2)); ctx.col(root, (w - 0.012, 0.004, h - 0.001), (0, s * (d / 2 - 0.007), h / 2))
        else:
            R = [(w - 0.010, d - 0.006, 0.020, 0), (w - 0.002, d + 0.002, 0.024, 0), (w, d + 0.004, 0.025, h - 0.002), (w - 0.004, d, 0.023, h), (w - 0.020, d - 0.016, 0.016, h), (w - 0.024, d - 0.020, 0.014, h - 0.0024), (w - 0.060, d - 0.056, 0.004, h - 0.0024)]
            rc.loft(ctx, "lid", rc.rounded(R, {1: 0.0012, 3: 0.0008}, 2), "appliances_enamel" if glaze == 2 else "k_plastic_grey", root, cap0=True, segs=5)
    else:
        n = {"plate": 60, "side": 52, "mixing": 60, "bowl": 52}.get(kind, 44); P = [hl.lathe(kind, profile(kind), mat=M(g), n=n)]
        if kind == "mug": P.append(hl.tube("ear", [(r - 0.002, 0, 0.074), (r + 0.014, 0, 0.078), (r + 0.026, 0, 0.068), (r + 0.0285, 0, 0.050), (r + 0.022, 0, 0.033), (r + 0.010, 0, 0.0235), (r - 0.002, 0, 0.0215)], 0.0046, mat=M(g), n=10, fillet=0.010))
        body = ac.one(P, kind, root); mat = "glass" if clear else "plastic" if kind == "kid" else "metal_thin" if glaze == 4 else "ceramic"
        if kind in ("plate", "side"): ctx.col_hull(body, root, 72); col = "compound"            # a solid lens: thin enough for the gap between two rows of tines
        elif kind == "mixing": kc.col_vessel(ctx, root, r * 0.56, h, 0.007, 0, 12, r * 0.97); col = "compound"
        kw["strength"] = {"plate": 2.6, "side": 2.8, "bowl": 2.8, "mug": 3.4, "mixing": 3.6}.get(kind, 1.9)
        if glaze != 4 and kind != "kid": kw["breakable"] = True
    if dirt:
        kw["behavior"] = "used_dish"; cell = "st_" + dirt; a = q.uniform(0, 360)
        if kind == "plate": o = ac.prints(ctx, "dirt", [(cell, 0, 0, 0, 1.0, a)], root, (0, 0, 0.0083), (-90, 0, 0))
        elif kind == "side": o = ac.prints(ctx, "dirt", [(cell, 0, 0, 0, 0.80, a)], root, (0, 0, 0.0073), (-90, 0, 0))
        elif kind == "bowl": o = ac.wrap(ctx, "dirt", cell, inner(kind, (0.0125, 0.0200, 0.0390, 0.0575)), a, a + 340, root, n=36, inside=True, lift=0.0004)
        elif kind == "mixing": o = ac.wrap(ctx, "dirt", cell, inner(kind, (0.0120, 0.0275, 0.0560, 0.0880)), a, a + 350, root, n=36, inside=True, lift=0.0005)
        elif kind == "mug" and dirt == "drip": o = ac.wrap(ctx, "dirt", cell, [(r, 0.030), (r, 0.090)], 150, 150 + ac.label_deg(cell, r), root, n=8)
        elif kind == "mug": o = ac.prints(ctx, "dirt", [("st_coffee", 0, 0, 0, 0.94, a)], root, (0, 0, 0.0079), (-90, 0, 0))
        elif kind in ("tumbler", "tall"): o = ac.wrap(ctx, "dirt", cell, inner(kind, (0.0150, h * 0.35, h * 0.72)), a, a + 330, root, n=28, inside=True, lift=0.0004)
        elif kind in ("spoon", "tea"):                          # a flat puddle where the bowl is 28 % of its depth full: there it is 0.55 as wide as at the rim (see bowl_of_spoon)
            k = 1.0 if kind == "spoon" else 0.74; a, b = 0.0205 * k, 0.0305 * k; s = a * 0.53 / 0.0560; o = ac.prints(ctx, "dirt", [("st_burnt", 0, 0, 0, s, a * 1e4)], root, (0, 0.190 * k / 2 - b, (0.0068 - 0.0078 * 0.72) * k + dz + 0.0002), (-90, 0, 0))
        elif kind == "knife": o = ac.prints(ctx, "dirt", [("mk_batter", 0, 0, 0, 0.20, 25)], root, (0.0014, 0.078, 0.00075 + dz + 0.0002), (-90, 0, 0))
        else: o = None
        if o: ctx.hs(o, {"part": "dirt"})
    kc.prop(ctx, root, MASS[kind], mat, NAME[kind], col or "hull", **kw); return root
