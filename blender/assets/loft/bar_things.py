"""Things of the loft bar. kind:
back (marble splash between counter and slope, w x h, walnut ledge with a brass gallery at LEDGE; origin wall plane, lower edge, front -Y),
bottle (n 0 square amber, 1 tall clear, 2 green with shoulders, 3 dark with wax: plain labels without a word; the cap comes off, one pours out of it), ice (steel ice bucket with lid as a part that lifts, knob, ring handles; TONGS lie on the lid), rocks (heavy tumbler), stem (wine glass), shaker (three part cocktail shaker), opener board is in bar_cabinet.
All but back are props; origin underneath, middle."""
import math
import hl
from loft_common import *
META = {"id": "bar_things", "size": [1.90, 0.12, 0.34], "room": "f3_loft"}
LEDGE, LD = 0.196, 0.100

def back(ctx, root, w=1.900, h=0.262, **_):
    m = ctx.mat; stone, wood, brass = m("marble_white"), m("walnut"), m("metal_brass_aged"); P = []; B(P, "slab", (-w / 2, -0.0120, 0.0006), (w / 2, -0.0008, h), stone, 0.0012, 1, grain="x", seed=3); B(P, "scribe", (-w / 2, -0.0296, -0.0340), (w / 2, -0.0008, 0.0002), wood, 0.0006, 1, grain="x", seed=9); z = LEDGE
    B(P, "ledge", (-w / 2 + 0.060, -0.0120 - LD, z - 0.020), (w / 2 - 0.060, -0.0118, z), wood, 0.0020, 2, grain="x", seed=5); L = w - 0.120
    for i in range(4): x = -L / 2 + 0.10 + (L - 0.20) * i / 3; P.append(hl.extrude("bracket", [(0, 0), (-0.070, 0), (-0.066, -0.006), (-0.014, -0.030), (-0.006, -0.062), (0, -0.066)], 0.0080, (x - 0.004, -0.0121, z - 0.0202), brass, None, 0.0010, 1, plane="yz"))
    y = -0.0120 - LD + 0.0075; P.append(hl.cyl("gallery", 0.0030, L - 0.012, (-L / 2 + 0.006, y, z + 0.030), brass, None, 0, 10, axis="x")); P += [hl.lathe("post", [(0.0056, 0), (0.0056, 0.0016), (0.0026, 0.0034), (0.0024, 0.0262), (0.0046, 0.0280), (0.0050, 0.0310), (0.0036, 0.0340), (0, 0.0350)], (-L / 2 + 0.008 + (L - 0.016) * i / 6, y, z), brass, None, 10) for i in range(7)]
    one(P, "bar_back", root); ctx.col(root, (w, 0.0112, h), (0, -0.0064, h / 2)); ctx.col(root, (L, LD, 0.020), (0, -0.012 - LD / 2, z - 0.010)); ctx.col(root, (L, 0.006, 0.006), (0, y, z + 0.030)); ctx.hs(root, {"name": "bar shelf", "mat": "wood"}); return root

SHAPE = [dict(sq=1, r=0.036, h=0.150, neck=0.0150, top=0.214, glass="liv_glass_smoke", drink=("whisky", "apple_juice"), cap="metal_black", lab=(0.030, 0.105)), dict(sq=0, r=0.0345, h=0.196, neck=0.0145, top=0.292, glass="liv_glass", drink=("gin", "water"), cap="metal_brass_aged", lab=(0.060, 0.140)), dict(sq=0, r=0.0375, h=0.176, neck=0.0140, top=0.286, glass="packaged_glass_green", drink=("vermouth", "white_wine"), cap="loft_leather_dark", lab=(0.045, 0.120)), dict(sq=0, r=0.0400, h=0.120, neck=0.0160, top=0.228, glass="packaged_glass_amber", drink=("rum", "apple_juice"), cap="liv_wax", lab=(0.030, 0.090))]
def bottle(ctx, root, n=0, **_):
    q = SHAPE[n % 4]; r, h, k, t = q["r"], q["h"], q["neck"], q["top"]; N = 20; g = ctx.mat(q["glass"]); prof = [(r * 0.80, 0.0030), (r * 0.94, 0.0004), (r, 0.0060), (r, h), (r * 0.93, h + 0.014), (k + (r - k) * 0.42, h + 0.030), (k, h + 0.052), (k * 0.94, t - 0.030), (k * 1.12, t - 0.024), (k * 1.12, t - 0.014), (k * 0.80, t - 0.0135), (k * 0.74, t - 0.022), (k * 0.74, h + 0.060)]          # the last three: the mouth, seen when the cap is off
    if q["sq"]:
        V, F, U = [], [], []; M = len(prof); lim = [1, 1, 1, 1, 0.8, 0.35] + [0] * 7
        for (a, z), s in zip(prof, lim):
            for i in range(N): w = 2 * math.pi * (i + 0.5) / N; c, d = math.cos(w), math.sin(w); e = (abs(c) ** 6 + abs(d) ** 6) ** (-1 / 6); f = a * (1 + (e - 1) * s); V.append((f * c, f * d, z))
        for j in range(M - 1):
            for i in range(N): i2 = (i + 1) % N; F.append((j * N + i, j * N + i2, (j + 1) * N + i2, (j + 1) * N + i)); U += [(i / N * 0.2, prof[j][1]), ((i + 1) / N * 0.2, prof[j][1]), ((i + 1) / N * 0.2, prof[j + 1][1]), (i / N * 0.2, prof[j + 1][1])]
        F.append(tuple(range(N))[::-1]); U += [(0, 0)] * N; P = [np_mesh("glass", V, F, U, g, None, angle=50)]
    else: P = [hl.lathe("glass", [(0, 0.0060)] + prof, mat=g, n=N)]
    # what is in it (behaviors/pour.js draws it): the hollow from the floor to the mouth, how high it stands, name and colour
    lv = 0.010 + h * (0.86, 0.62, 0.74, 0.55)[n % 4]; I = [(r * 0.80, 0.0090), (r - 0.0034, 0.0140), (r - 0.0034, h), (r * 0.93 - 0.0034, h + 0.014), (k + (r - k) * 0.42 - 0.003, h + 0.030), (k * 0.74, min(h + 0.052, t - 0.0180)), (k * 0.74, t - 0.0140)]; low = [p for p in I if p[1] < lv]
    ctx.hs(one([hl.lathe("cap", [(k * 1.02, t - 0.022), (k * 1.24, t - 0.020), (k * 1.26, t - 0.002), (k * 1.10, t), (0, t)], mat=ctx.mat(q["cap"]), n=16)], "cap", root, (0, 0, t - 0.022)), {"part": "cap"}); ctx.fx("spout", {"part": "spout"}, (0, -k * 1.10, t - 0.0140), root); z0, z1 = q["lab"]; paper, line = ctx.mat("paper_white"), ctx.mat("liv_brass")
    if q["sq"]: P.append(hl.box("label", (1.56 * r, 0.0004, z1 - z0), (0, -r - 0.0004, (z0 + z1) / 2), paper, None, 0, 1)); P += [hl.box("rule", (1.36 * r, 0.0003, 0.0012), (0, -r - 0.0007, z), line, None, 0, 1) for z in (z0 + 0.006, z1 - 0.006, z1 - 0.024)]
    else:
        def band(a0, za, zb, rr, mt): V = [(rr * math.sin(a), -rr * math.cos(a), z) for z in (za, zb) for a in [math.radians(-a0 + 2 * a0 * i / 10) for i in range(11)]]; return np_mesh("label", V, [(i, i + 1, i + 12, i + 11) for i in range(10)], [p for i in range(10) for p in ((i / 10 * 0.08, za), ((i + 1) / 10 * 0.08, za), ((i + 1) / 10 * 0.08, zb), (i / 10 * 0.08, zb))], mt, None, angle=60)
        P.append(band(62, z0, z1, r + 0.0004, paper)); P += [band(54, z, z + 0.0012, r + 0.0006, line) for z in (z0 + 0.006, z1 - 0.007, z1 - 0.024)]
    o = one(P, "bottle", root); o.visible_shadow = True; ctx.col(root, (2 * r * 0.92, 2 * r * 0.92, h + 0.012), (0, 0, h / 2 + 0.006)); ctx.col(root, (2.2 * k, 2.2 * k, t - h - 0.012), (0, 0, (t + h + 0.012) / 2)); I = [(round(a, 5), round(b, 5)) for a, b in I]; ctx.hs(root, {"prop": True, "mass": 1.15, "mat": "glass", "collider": "compound", "name": "bottle", "breakable": True, "behavior": "pour", "container": {"capacity": _litres(I), "inner": [I[1][0], I[-1][0], round(I[-1][1] - I[0][1], 4)], "base": I[0][1], "content": q["drink"][0], "color": q["drink"][1], "level": round(_litres(low + [(r - 0.0034, lv)]) / _litres(I), 3), "profile": [list(p) for p in I], "drink": False}}); return root

def _litres(prof): return round(sum(math.pi * (a * a + a * b + b * b) / 3 * (d - c) for (a, c), (b, d) in zip(prof, prof[1:])) * 970, 3)

def _vessel(ctx, root, prof, n, mass, name, inside, **q):
    """inside: [(r, z), ...] of the hollow from bottom to rim, for behaviors/pour.js."""
    o = one([hl.lathe("g", prof, mat=ctx.mat("liv_glass"), n=n)], name.replace(" ", "_"), root); o.visible_shadow = False
    ctx.hs(root, {"prop": True, "mass": mass, "mat": "glass", "collider": "hull", "name": name, "breakable": True, "behavior": "pour", "container": {"capacity": _litres(inside), "inner": [inside[1][0], inside[-1][0], round(inside[-1][1] - inside[0][1], 4)], "base": inside[0][1], "content": None, "level": 0, "profile": [list(p) for p in inside], **q}}); return root

def rocks(ctx, root, **_): return _vessel(ctx, root, [(0, 0.0010), (0.0360, 0.0010), (0.0385, 0.0002), (0.0405, 0.0024), (0.0418, 0.0400), (0.0425, 0.0880), (0.0418, 0.0890), (0.0408, 0.0880), (0.0396, 0.0400), (0.0380, 0.0170), (0.0340, 0.0140), (0, 0.0135)], 24, 0.29, "tumbler", [(0.0340, 0.0140), (0.0380, 0.0170), (0.0396, 0.0400), (0.0408, 0.0880)])
def stem(ctx, root, **_): return _vessel(ctx, root, [(0, 0.0006), (0.0330, 0.0002), (0.0340, 0.0012), (0.0200, 0.0040), (0.0060, 0.0085), (0.0036, 0.0200), (0.0034, 0.0700), (0.0060, 0.0820), (0.0240, 0.0920), (0.0370, 0.1130), (0.0400, 0.1350), (0.0340, 0.1880), (0.0332, 0.1880), (0.0392, 0.1350), (0.0360, 0.1140), (0.0230, 0.0940), (0, 0.0880)], 24, 0.15, "wine glass", [(0.0040, 0.0890), (0.0230, 0.0940), (0.0360, 0.1140), (0.0392, 0.1350), (0.0332, 0.1880)], fill=0.38)

def ice(ctx, root, **_):
    m = ctx.mat; st, dk, brass = m("stainless_polished"), m("stainless_brushed"), m("metal_brass_aged"); H = 0.168; r0, r1 = 0.074, 0.092
    P = [hl.lathe("bucket", [(0, 0.0030), (r0 - 0.004, 0.0030), (r0, 0.0004), (r0 + 0.003, 0.0040), (r1, H - 0.004), (r1 + 0.0030, H), (r1, H + 0.0010), (r1 - 0.0100, H - 0.004), (r0 - 0.0070, 0.0200), (0, 0.0160)], mat=st, n=36)]
    for q in (0.030, H - 0.026): r = r0 + 0.003 + (r1 - r0 - 0.003) * (q - 0.004) / (H - 0.008); P.append(hl.lathe("band", [(r - 0.0004, q - 0.0040), (r + 0.0016, q - 0.0028), (r + 0.0018, q + 0.0028), (r, q + 0.0040)], mat=brass, n=36))
    for s in (-1, 1): x = s * (r1 - 0.0010); P.append(hl.lathe("ear", [(0.0080, 0), (0.0074, 0.0040), (0.0040, 0.0070), (0, 0.0072)], (x, 0, H - 0.045), brass, None, 12, axis="x", rot=(0, 0, 0 if s > 0 else 180))); P.append(hl.tube("ringh", [(x + s * 0.0100, 0.0250 * math.sin(t), H - 0.0680 + 0.0250 * math.cos(t)) for t in [2 * math.pi * i / 18 for i in range(18)]], 0.0024, mat=brass, n=6, closed=True))
    one(P, "ice_bucket", root); L = [hl.lathe("lid", [(r1 - 0.0120, H - 0.0040), (r1 - 0.0110, H + 0.0014), (r1 + 0.0010, H + 0.0016), (r1 + 0.0010, H + 0.0040), (r1 - 0.012, H + 0.0100), (0.030, H + 0.0200), (0, H + 0.0215)], mat=st, n=36), hl.lathe("knob", [(0.0100, H + 0.0205), (0.0060, H + 0.0250), (0.0060, H + 0.0300), (0.0120, H + 0.0360), (0.0130, H + 0.0420), (0.0090, H + 0.0470), (0, H + 0.0480)], mat=brass, n=16)]
    o = one(L, "ice_lid", root, (0, r1, H)); ctx.hs(o, {"joint": "hinge", "axis": "-x", "min": 0, "max": 78, "feel": "lid", "name": "lid", "part": "lid"}); ctx.col(o, (0.150, 0.150, 0.016), (0, -r1, 0.010)); ctx.col(root, (0.150, 0.150, 0.016), (0, 0, 0.009))
    for i in range(8): a = i * 45; ctx.col(root, (0.010, 0.072, H - 0.010), (0.082 * math.cos(math.radians(a)), 0.082 * math.sin(math.radians(a)), H / 2 + 0.004), (0, 0, a))
    ctx.hs(root, {"prop": True, "mass": 0.95, "mat": "metal", "collider": "compound", "name": "ice bucket"}); return root

def shaker(ctx, root, **_):
    st = ctx.mat("stainless_polished"); one([hl.lathe("can", [(0, 0.0020), (0.0300, 0.0020), (0.0325, 0.0004), (0.0335, 0.0040), (0.0430, 0.1300), (0.0436, 0.1330), (0.0428, 0.1345), (0.0424, 0.1345), (0.0424, 0.1355), (0.0436, 0.1360), (0.0430, 0.1420), (0.0300, 0.1680), (0.0215, 0.1760), (0.0215, 0.1775), (0.0226, 0.1780), (0.0222, 0.2050), (0.0190, 0.2120), (0, 0.2140)], mat=st, n=32)], "shaker", root); ctx.col(root, (0.066, 0.066, 0.150), (0, 0, 0.0760)); ctx.col(root, (0.036, 0.036, 0.060), (0, 0, 0.1810)); ctx.hs(root, {"prop": True, "mass": 0.42, "mat": "metal", "collider": "compound", "name": "cocktail shaker"}); return root

KINDS = {"back": back, "bottle": bottle, "rocks": rocks, "stem": stem, "ice": ice, "shaker": shaker}
def build(ctx, seed=0, kind="back", **p): return KINDS[kind](ctx, ctx.root("bar_" + kind), **p)
