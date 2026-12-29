"""Small things of the bedroom, one prop each. kind: carafe (with its tumbler as lid), dish (brass dish with rings), perfume (n 0..2), jewel_box (lid on a hinge, velvet inside),
glasses, alarm_clock (hands show the time, behaviour alarm_clock), tissues, cream, watch, hairbrush, pouch. Origin: base, middle."""
import math, random
import numpy as np
import hl
from bed_common import join_at, noise, np_mesh, recut, softbox
META = {"id": "small", "size": [0.12, 0.12, 0.2], "room": "f2_primary"}

def _prop(ctx, root, mass, mat, name, **k): ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "collider": "compound", "name": name, **k}); return root

def _planar(o, turn=0.0, size=1.0):
    """Lays the picture straight over the part from above (turned metal and glass get polar UVs from the lathe, which draw rays)."""
    lay = getattr(o.data, "uv_layers", None); c, s = math.cos(turn) * size, math.sin(turn) * size
    if lay and len(lay.active.data):
        uv = lay.active.data; V = o.data.vertices
        for l in o.data.loops: p = V[l.vertex_index].co; uv[l.index].uv = (p.x * c - p.y * s + 0.3, p.x * s + p.y * c + 0.3)
    return o

def carafe(ctx, root, n):
    """Water carafe: wall 2.4 mm, thick clear bottom, water with a raised rim at the wall, the tumbler turned over the neck so that its rim stands on the shoulder."""
    g = ctx.mat("bed_glass"); t = 0.0024; base = 0.0092; p = hl.catmull([(0.030, 0.0015), (0.040, 0.0040), (0.0455, 0.016), (0.0465, 0.050), (0.0455, 0.095), (0.0400, 0.120), (0.0300, 0.138), (0.0260, 0.150), (0.0258, 0.170), (0.0285, 0.184)], 2)
    inner = [(r - t, z) for r, z in p if z > base + 0.009]; low = [(0, base), (0.024, base + 0.0002), (0.034, base + 0.0014), (0.0395, base + 0.0042)]; lip = [(0.0282, 0.1850), (0.0268, 0.1850)]; c = [(0, 0.0026), (0.022, 0.0024), (0.027, 0.0006), (0.030, 0.0006), *p[1:], *lip, *inner[::-1], *low[::-1]]
    hl.lathe("carafe", c, mat=g, n=40).parent = root; top = 0.0975; wet = [(r + 0.0001, z) for r, z in low + inner if z < top - 0.004]; rt = wet[-1][0]
    hl.lathe("water", [(0, base - 0.0001), *wet[1:], (rt, top + 0.0014), (rt - 0.0004, top + 0.0012), (rt - 0.0011, top + 0.0005), (rt - 0.0024, top), (0, top)], mat=ctx.mat("bed_water"), n=40).parent = root
    zs = next(a[1] + (b[1] - a[1]) * (a[0] - 0.0338) / (a[0] - b[0]) for a, b in zip(p, p[1:]) if a[1] > 0.10 and a[0] >= 0.0338 > b[0]) + 0.0004; h = 0.0650
    hl.lathe("tumbler", [(0, zs + h), (0.0262, zs + h), (0.0296, zs + h - 0.0010), (0.0318, zs + h - 0.0034), (0.0326, zs + h - 0.0080), (0.0352, zs + 0.0008), (0.0347, zs), (0.0338, zs), (0.0334, zs + 0.0008), (0.0310, zs + h - 0.0100), (0.0290, zs + h - 0.0078), (0.0250, zs + h - 0.0068), (0, zs + h - 0.0066)], mat=g, n=40).parent = root
    ctx.col(root, (0.072, 0.072, 0.13), (0, 0, 0.066)); ctx.col(root, (0.060, 0.060, h), (0, 0, zs + h / 2)); return _prop(ctx, root, 0.95, "glass", "water carafe", breakable=True)

def dish(ctx, root, n):
    br, go = ctx.mat("bed_brass_worn"), ctx.mat("metal_brass_polished"); r = 0.062; o = join_at([hl.lathe("dish", [(0, 0.0022), (r * 0.72, 0.0022), (r * 0.90, 0.0060), (r, 0.0142), (r * 1.004, 0.0148), (r * 1.012, 0.0146), (r * 1.013, 0.0139), (r * 1.004, 0.0118), (r * 0.93, 0.0030), (r * 0.78, 0.0004), (0, 0.0004)], mat=br, n=64)], "dish", root); _planar(o, 0.7); P = []
    def ring(x, y, R, t, tilt, mat, z=0.0024): return hl.tube("ring", [(x + R * math.cos(a), y + R * math.sin(a) * math.cos(tilt), z + t + R * math.sin(tilt) * (1 + math.sin(a))) for a in [2 * math.pi * i / 28 for i in range(28)]], t, mat=mat, n=8, closed=True)
    P += [ring(-0.018, 0.010, 0.0092, 0.0011, 0.0, go), ring(-0.004, 0.017, 0.0088, 0.0013, 0.16, ctx.mat("chrome")), ring(0.022, -0.012, 0.0080, 0.0007, 0.0, go), ring(0.026, -0.004, 0.0080, 0.0007, 0.10, go)]
    P.append(hl.sphere("stone", 0.0028, (-0.004 + 0.0088, 0.017, 0.0078), ctx.mat("bed_stone"), None, 10)); rr = random.Random(3); pts = [(0.012 + 0.024 * math.cos(a) * (1 + 0.25 * math.sin(3 * a)), 0.026 + 0.011 * math.sin(a) * (1 + 0.3 * math.cos(2 * a)), 0.0034) for a in [2 * math.pi * i / 70 for i in range(70)]]; P.append(hl.tube("chain", pts, 0.0007, mat=go, n=5, closed=True))
    join_at(P, "rings", root); ctx.col(root, (0.095, 0.095, 0.005), (0, 0, 0.0027)); return _prop(ctx, root, 0.14, "metal_thin", "ring dish")

def perfume(ctx, root, n):
    """Heavy glass bottle: the scent fills 95 % of its width over a clear bottom of 10 mm, bright lines where the inner edges catch the light, a spray tube down to the bottom, air above the scent."""
    g, line, liq = ctx.mat("bed_glass"), ctx.mat("bed_glass_line"), ctx.mat(("bed_scent_amber", "bed_scent_rose", "bed_scent_green")[n % 3]); br = ctx.mat("metal_brass_polished"); P = []; b = 0.0100; L = []
    if n % 3 == 1:
        w, h = 0.030, 0.062; top = h * 0.64; i = w * 0.955; hl.lathe("bottle", [(0, 0.0012), (w * 0.80, 0.0010), (w * 0.94, 0.0014), (w, 0.0042), (w, h - 0.0105), (w * 0.95, h - 0.0060), (w * 0.80, h - 0.0022), (0.0105, h), (0, h)], mat=g, n=48).parent = root
        hl.lathe("scent", [(0, b), (i - 0.0035, b), (i - 0.0010, b + 0.0010), (i, b + 0.0035), (i, top + 0.0008), (i - 0.0010, top), (0, top)], mat=liq, n=48).parent = root; a = hl.lathe("air", [(0, top + 0.0009), (i, top + 0.0009), (i, h - 0.0108), (i * 0.94, h - 0.0074), (i * 0.78, h - 0.0044), (0.0070, h - 0.0026), (0, h - 0.0026)], mat=g, n=40); L.append(hl.tube("line", [(i * 1.004 * math.cos(q), i * 1.004 * math.sin(q), b + 0.0030) for q in [2 * math.pi * k / 48 for k in range(48)]], 0.00028, mat=line, n=5, closed=True))
        P.append(hl.lathe("cap", [(0.0075, h), (0.0085, h + 0.001), (0.0085, h + 0.008), (0.0150, h + 0.010), (0.0165, h + 0.013), (0.0165, h + 0.031), (0.0150, h + 0.034), (0, h + 0.034)], mat=ctx.mat("bed_walnut"), n=36)); col = (2 * w, 2 * w)
    else:
        w, d, h = ((0.052, 0.030, 0.078), None, (0.040, 0.040, 0.094))[n % 3]; top = h * 0.70; iw, idd = w * 0.950, d * (0.925 if d < 0.035 else 0.950); hl.box("bottle", (w, d, h), (0, 0, h / 2 + 0.0005), g, root, 0.0036, 4); hl.box("scent", (iw, idd, top - b), (0, 0, (top + b) / 2), liq, root, 0.0022, 3); a = hl.box("air", (iw, idd, h - 0.0065 - top), (0, 0, (h - 0.0063 + top) / 2), g, None, 0.0022, 3)
        for z in (b + 0.0006, h - 0.0072): L.append(hl.tube("line", [(x, y, z) for x, y in hl.rounded_rect(iw * 1.006, idd * 1.008, 0.0024, 3)], 0.00026, mat=line, n=5, closed=True))
        L += [hl.tube("line", [(sx * (iw / 2 - 0.0005), sy * (idd / 2 - 0.0005), b + 0.0015), (sx * (iw / 2 - 0.0005), sy * (idd / 2 - 0.0005), h - 0.0080)], 0.00030, mat=line, n=5) for sx in (-1, 1) for sy in (-1, 1)]
        P.append(hl.lathe("neck", [(0, h - 0.0005), (0.0088, h - 0.0005), (0.0092, h + 0.0004), (0.0090, h + 0.0012), (0.0078, h + 0.0016), (0.0078, h + 0.0070), (0.0070, h + 0.0078), (0, h + 0.0078)], mat=br, n=32)); P.append(hl.box("cap", (0.024, 0.024, 0.026), (0, 0, h + 0.020), ctx.mat("liv_metal_black"), None, 0.0015, 3) if n % 3 == 0 else hl.cyl("cap", 0.0125, 0.027, (0, 0, h + 0.006), br, None, 0.0015, 36)); lb = hl.box("label", (w * 0.56, 0.0003, h * 0.30), (0, -d / 2 - 0.0002, h * 0.46), ctx.mat("bed_label_scent"), root, 0); hl.uv_unit(lb); col = (w, d)
    a.data.flip_normals(); a.parent = root          # the air in the bottle: its faces look into the hollow
    L.append(hl.tube("tube", hl.catmull([(0, 0, h - 0.002), (0.0006, 0.0004, h * 0.62), (0.0030, 0.0010, h * 0.32), (0.0075, 0.0016, b + 0.0022)], 5), 0.0009, mat=ctx.mat("bed_silicone"), n=8)); join_at(L, "glass_lines", root)
    join_at(P, "cap", root); ctx.col(root, (*col, h), (0, 0, h / 2)); ctx.col(root, (0.024, 0.024, 0.036), (0, 0, h + 0.017)); return _prop(ctx, root, 0.24, "glass", "perfume bottle", breakable=True)

def jewel_box(ctx, root, n):
    wd, vel, br = ctx.mat("bed_walnut"), ctx.mat("bed_velvet_box"), ctx.mat("bed_brass"); w, d, h, t = 0.220, 0.150, 0.062, 0.009; P = []
    for s in (-1, 1): P.append(hl.box("end", (t, d, h), (s * (w - t) / 2, 0, h / 2 + 0.002), wd, None, 0.001, 2, grain="y", seed=3 + s)); P.append(hl.box("side", (w - 2 * t + 0.001, t, h), (0, s * (d - t) / 2, h / 2 + 0.002), wd, None, 0.001, 2, grain="x", seed=6 + s))
    P += [hl.cyl("foot", 0.0055, 0.0024, (sx * 0.098, sy * 0.063, 0), vel, None, 0.0003, 10) for sx in (-1, 1) for sy in (-1, 1)]          # four felt dots, the box stands 2 mm high
    P.append(hl.box("floor", (w - 2 * t, d - 2 * t, 0.006), (0, 0, 0.006), vel, None, 0)); iw, idd = w - 2 * t, d - 2 * t
    for s in (-1, 1): P.append(hl.box("pad", (iw, 0.0018, h - 0.012), (0, s * (idd / 2 - 0.001), h / 2 + 0.003), vel, None, 0)); P.append(hl.box("pad", (0.0018, idd, h - 0.012), (s * (iw / 2 - 0.001), 0, h / 2 + 0.003), vel, None, 0))
    for i in range(9): P.append(hl.cyl("roll", 0.0058, iw * 0.44, (-iw / 2 + 0.003, -idd / 2 + 0.009 + i * 0.0116, 0.0145), vel, None, 0.002, 12, axis="x"))
    P.append(hl.box("wall", (0.003, idd, h - 0.022), (0, 0, h / 2 - 0.003), vel, None, 0.0008, 1)); go = ctx.mat("metal_brass_polished")
    P.append(hl.tube("chain", [(0.055 + 0.030 * math.cos(a) * (1 + 0.2 * math.sin(3 * a)), 0.010 + 0.030 * math.sin(a), 0.0105) for a in [2 * math.pi * i / 80 for i in range(80)]], 0.0009, mat=go, n=5, closed=True))
    for x, y in ((0.045, -0.040), (0.070, -0.046)): P.append(hl.sphere("pearl", 0.0042, (x, y, 0.0132), ctx.mat("bed_pearl"), None, 16))
    zl = h + 0.0025; yh = d / 2 + 0.002; SF, SZ, PF, PZ = 0.022, 0.0010, 0.060, -0.0150; xs = iw / 2 - 0.0042          # stay: pivot on the lid and pin on the wall, forwards / up from the hinge
    for sx in (-1, 1): P.append(hl.box("leaf", (0.024, 0.0011, 0.0110), (sx * 0.062, d / 2 + 0.0006, h - 0.0045), br, None, 0.0003, 1)); P += [hl.lathe("screw", [(0, 0.0007), (0.0011, 0.0005), (0.0015, 0)], (sx * 0.062 + q * 0.0075, d / 2 + 0.0011, h - 0.0060), br, None, 8, rot=(180, 0, 0), axis="y") for q in (-1, 1)]; P += [hl.cyl("knuckle", 0.0023, 0.0080, (sx * 0.062 + q * 0.0082 - 0.0040, yh, zl), br, None, 0.0003, 12, axis="x") for q in (-1, 1)]
    P.append(hl.cyl("pin", 0.0011, 0.0060, (xs - 0.0014, yh - PF, zl + PZ), br, None, 0.0003, 10, axis="x")); P.append(hl.cyl("pin_head", 0.0021, 0.0009, (xs - 0.0020, yh - PF, zl + PZ), br, None, 0.0003, 12, axis="x"))
    recut(join_at(P, "box_body", root), 3); lw, ld, lt = w + 0.004, d + 0.004, 0.018; L = [hl.box("lid", (lw, ld, 0.0075), (0, 0, lt - 0.00375), wd, None, 0.0022, 3, grain="x", seed=11)]          # lid: top board on a frame, 10 mm deep inside
    for sy in (-1, 1): L.append(hl.box("frame", (lw - 0.0004, t, 0.0110), (0, sy * (ld - t) / 2, 0.0055), wd, None, 0.0010, 2, grain="x", seed=12 + sy))
    for sx in (-1, 1): L.append(hl.box("frame", (t, ld - 2 * t + 0.0004, 0.0110), (sx * (lw - t) / 2, 0, 0.0055), wd, None, 0.0008, 1, grain="y", seed=15 + sx))
    lx, ly = lw - 2 * t, ld - 2 * t
    def puff(q):                                             # quilted: three by two fields, drawn in between them
        u, v = q[:, 0] / lx + 0.5, q[:, 1] / ly + 0.5; e = np.minimum(np.minimum(u, 1 - u) * lx, np.minimum(v, 1 - v) * ly); f = np.abs(np.sin(np.pi * 3 * u)) ** 0.45 * np.abs(np.sin(np.pi * 2 * v)) ** 0.45; r = q.copy(); r[:, 2] -= np.where(q[:, 2] < 0, 0.0042 * f * np.clip(e / 0.004, 0, 1), 0); return r
    L.append(softbox("lid_pad", (lx - 0.0008, ly - 0.0008, 0.0030), 0.0010, 0.0098, 1, puff, vel, None, (0, 0, 0.0086), skip="+z", seed=4)); k = 14; V = []
    for j in range(3): V += [(-lx / 2 + 0.0005 + (lx - 0.001) * i / k, -ly / 2 + 0.0010 + 0.017 * j + 0.0012 * (j == 2) * math.sin(i * 0.9), 0.0040 - 0.0022 * math.sin(math.pi * i / k) * j / 2 - 0.0004 * (j == 2) * math.sin(i * 2.3)) for i in range(k + 1)]          # ribbon pocket along the front
    pocket = np_mesh("pocket", np.array(V), [[j * (k + 1) + i, (j + 1) * (k + 1) + i, (j + 1) * (k + 1) + i + 1, j * (k + 1) + i + 1] for j in range(2) for i in range(k)], [(V[q][0], V[q][1]) for j in range(2) for i in range(k) for q in (j * (k + 1) + i, (j + 1) * (k + 1) + i, (j + 1) * (k + 1) + i + 1, j * (k + 1) + i + 1)], vel); L.append(hl.solidify(pocket, 0.0005, 0)); L.append(hl.tube("ribbon", [(V[2 * (k + 1) + i][0], V[2 * (k + 1) + i][1], V[2 * (k + 1) + i][2]) for i in range(k + 1)], 0.0009, mat=ctx.mat("bed_ribbon"), n=6))
    for sx in (-1, 1): L.append(hl.cyl("knuckle", 0.0023, 0.0080, (sx * 0.062 - 0.0040, d / 2 + 0.0022, 0.0), br, None, 0.0003, 12, axis="x")); L.append(hl.box("leaf", (0.024, 0.0011, 0.0100), (sx * 0.062, ld / 2 + 0.0006, 0.0060), br, None, 0.0003, 1))
    L.append(hl.box("tab", (0.016, 0.0022, 0.0130), (0, -ld / 2 - 0.0010, 0.0035), br, None, 0.0008, 2)); L.append(hl.sphere("tab_knob", 0.0021, (0, -ld / 2 - 0.0036, 0.0000), br, None, 12))
    o = recut(join_at(L, "box_lid", root, (0, yh, zl), pivot=(0, yh, 0)), 8); ctx.hs(o, {"joint": "hinge", "axis": "-x", "min": 0, "max": 98, "name": "jewelry box", "feel": "lid"}); ctx.col(o, (lw, ld, lt), (0, -yh, lt / 2))
    bar = [(-0.0030, -0.0024), (0.0775, -0.0024), (0.0800, 0.0), (0.0775, 0.0024), (-0.0030, 0.0024), (-0.0050, 0.0)]; slot = [(0.0150, -0.0012), (0.0750, -0.0012), (0.0762, 0.0), (0.0750, 0.0012), (0.0150, 0.0012), (0.0138, 0.0)]          # slotted stay, points forwards (-Y)
    st = join_at([hl.extrude("stay", [(-y, z) for y, z in bar], 0.0009, (0, 0, 0), br, None, 0.0002, 1, plane="yz", holes=[[(-y, z) for y, z in slot]]), hl.cyl("rivet", 0.0020, 0.0016, (-0.0004, 0, 0), br, None, 0.0003, 10, axis="x")], "lid_stay", o, (xs, -SF, SZ), rot=(-math.degrees(math.atan2(PZ - SZ, PF - SF)), 0, 0)); ctx.hs(st, {"part": "stay", "behavior": "lid_stay", "at": [SF, SZ], "pin": [PF, PZ]})
    ctx.col(root, (w, d, 0.008), (0, 0, 0.004))
    for s in (-1, 1): ctx.col(root, (t, d, h), (s * (w - t) / 2, 0, h / 2)); ctx.col(root, (w, t, h), (0, s * (d - t) / 2, h / 2))
    return _prop(ctx, root, 0.9, "wood", "jewelry box")

def glasses(ctx, root, n):
    """Reading glasses: bevelled acetate front, clear bulged lenses, silicone pads on wire arms, metal hinges, temples open."""
    f, g, me = ctx.mat("bed_tortoise"), ctx.mat("bed_lens"), ctx.mat("chrome"); P = []; zc = 0.021; R = 0.105
    for s in (-1, 1):
        cx = s * 0.0335; O = [(cx + s * 0.0245 * math.copysign(abs(math.cos(a)) ** 0.82, math.cos(a)), zc + 0.0195 * math.copysign(abs(math.sin(a)) ** 0.86, math.sin(a)) * (1.04 if math.sin(a) > 0 else 0.98)) for a in [2 * math.pi * i / 44 for i in range(44)]]; P.append(hl.sweep("rim", [(x, -0.070, z) for x, z in O], hl.rounded_rect(0.0040, 0.0036, 0.0013, 2), mat=f, closed=True, up=(0, 1, 0)))
        V, F, m = [], [], 44; C = O[::s]                                   # lens: a piece of a ball, 1.6 mm thick, front to -Y; C runs counter-clockwise seen from the front
        for y0 in (0, 0.0016):
            V.append((cx, -0.0700 - 0.0016 + y0, zc))
            for q in (0.35, 0.70, 1.0): V += [(cx + (x - cx) * q, -0.0700 - 0.0016 + y0 + R - math.sqrt(R * R - ((x - cx) ** 2 + (z - zc) ** 2) * q * q), zc + (z - zc) * q) for x, z in C]
        N = 1 + 3 * m
        for back in (0, 1):
            o = back * N
            for i in range(m):
                j = (i + 1) % m; T = [[o, o + 1 + i, o + 1 + j]] + [[o + 1 + k * m + i, o + 1 + (k + 1) * m + i, o + 1 + (k + 1) * m + j, o + 1 + k * m + j] for k in (0, 1)]; F += [t[::-1] if back else t for t in T]
        F += [[1 + 2 * m + i, N + 1 + 2 * m + i, N + 1 + 2 * m + (i + 1) % m, 1 + 2 * m + (i + 1) % m] for i in range(m)]; np_mesh("lens", np.array(V), F, [(V[q][0], V[q][2]) for t in F for q in t], g, root, angle=40)
        P.append(hl.sweep("temple", hl.catmull([(s * 0.0612, -0.0652, zc + 0.008), (s * 0.0668, -0.0640, zc + 0.008), (s * 0.0685, -0.050, zc + 0.007), (s * 0.0670, 0.020, zc + 0.003), (s * 0.0640, 0.050, zc - 0.002), (s * 0.0620, 0.072, zc - 0.0185)], 5), hl.rounded_rect(0.0026, 0.0052, 0.0011, 2), mat=f)); P.append(hl.box("end", (0.0090, 0.0036, 0.0074), (s * 0.0610, -0.0700, zc + 0.008), f, None, 0.0010, 2))
        P += [hl.cyl("hinge", 0.0011, 0.0015, (s * 0.0632, -0.0660, zc + 0.008 - 0.0024 + 0.0016 * i), me, None, 0.0002, 10) for i in range(3)] + [hl.box("leaf", (0.0052, 0.0006, 0.0042), (s * 0.0600, -0.0679, zc + 0.008), me, None, 0.0002, 1)] + [hl.cyl("rivet", 0.0007, 0.0004, (s * 0.0605 + q, -0.0722, zc + 0.008), me, None, 0.0001, 8, axis="y") for q in (-0.0014, 0.0014)]
        P.append(hl.tube("pad_arm", hl.catmull([(s * 0.0102, -0.0692, zc + 0.0045), (s * 0.0100, -0.0655, zc + 0.0048), (s * 0.0082, -0.0634, zc + 0.0015)], 4), 0.00045, mat=me, n=6)); P.append(hl.sphere("pad", 0.0064, (s * 0.0078, -0.0630, zc - 0.0005), ctx.mat("bed_silicone"), None, 14, (0.22, 0.52, 1.0)))
    P.append(hl.sweep("bridge", hl.catmull([(-0.0105, -0.070, zc + 0.006), (-0.005, -0.0705, zc + 0.0095), (0.005, -0.0705, zc + 0.0095), (0.0105, -0.070, zc + 0.006)], 4), hl.rounded_rect(0.0040, 0.0042, 0.0014, 2), mat=f)); join_at(P, "glasses_frame", root); ctx.col(root, (0.136, 0.008, 0.040), (0, -0.069, 0.0205))
    for s in (-1, 1): ctx.col(root, (0.005, 0.135, 0.022), (s * 0.066, 0.0, 0.0115))
    return _prop(ctx, root, 0.028, "plastic", "glasses")

def alarm_clock(ctx, root, n):
    bl, br = ctx.mat("bed_clock_green"), ctx.mat("bed_brass"); r, d, zc = 0.043, 0.036, 0.0555; P = [hl.lathe("case", [(0, 0), (r * 0.92, 0), (r, 0.003), (r, d - 0.004), (r + 0.0016, d - 0.002), (r + 0.0016, d + 0.001), (r - 0.0008, d + 0.0026), (r - 0.0030, d + 0.0012), (r - 0.0036, d - 0.005), (0, d - 0.005)], (0, d / 2, zc), bl, None, 64, axis="y")]
    for s in (-1, 1): P.append(hl.tube("foot", [(s * 0.022, 0.0, zc - 0.036), (s * 0.031, 0.0, 0.0035)], 0.0032, mat=br, n=12, scale=[1, 0.8])); P.append(hl.sphere("ball", 0.0040, (s * 0.031, 0, 0.0040), br, None, 14))
    P.append(hl.cyl("stem", 0.0040, 0.010, (0, 0, zc + r - 0.002), br, None, 0.0005, 18)); join_at(P, "clock_case", root); f = hl.cyl("face", r - 0.0034, 0.0006, (0, 0.0002 - d / 2 + 0.0052, zc), ctx.mat("bed_clock_face"), root, 0, 64, axis="y"); hl.uv_unit(f); y = -d / 2 + 0.0040
    for nm, L, w, dy in (("hour", 0.0195, 0.0030, 0.0), ("minute", 0.0300, 0.0022, 0.0009), ("second", 0.0310, 0.0008, 0.0016)):
        h = hl.extrude("hand_" + nm, [(-w / 2, -0.006), (w / 2, -0.006), (w * 0.36, L), (-w * 0.36, L)], 0.0005, (0, y - dy, zc), ctx.mat("liv_metal_black") if nm != "second" else ctx.mat("bed_red"), root, 0, plane="xz"); ctx.hs(h, {"part": nm}); h.rotation_euler = (0, math.radians({"hour": 305, "minute": 50, "second": 200}[nm]), 0)
    hl.cyl("hub", 0.0022, 0.0030, (0, y, zc), ctx.mat("liv_metal_black"), root, 0.0004, 16, axis="y"); hl.lathe("crystal", [(0, 0.0046), (r * 0.25, 0.0044), (r * 0.48, 0.0036), (r * 0.70, 0.0023), (r * 0.86, 0.0006), (r - 0.0033, -0.0012), (r - 0.0046, -0.0012), (r * 0.82, -0.0002), (r * 0.66, 0.0013), (r * 0.44, 0.0025), (r * 0.22, 0.0032), (0, 0.0034)], (0, -d / 2 + 0.0004, zc), ctx.mat("bed_lens"), root, 56, axis="y")
    b = hl.lathe("snooze", [(0, 0.0065), (0.011, 0.0058), (0.0135, 0.0030), (0.0130, 0), (0, 0)], (0, 0, zc + r + 0.0070), br, root, 32); ctx.hs(b, {"joint": "press", "axis": "-z", "depth": 0.003, "name": "alarm button", "feel": "button", "part": "snooze"}); ctx.col(b, (0.022, 0.022, 0.007), (0, 0, 0.0035))
    ctx.col(root, (2 * r * 0.86, d, 2 * r * 0.86), (0, 0, zc)); ctx.col(root, (0.070, 0.012, 0.02), (0, 0, 0.0100)); return _prop(ctx, root, 0.22, "metal_thin", "alarm clock", behavior="alarm_clock")

def tissues(ctx, root, n):
    w, d, h = 0.126, 0.126, 0.132; c = ctx.mat("bed_linen_oat"); P = [softbox("cover", (w, d, h), 0.007, 0.02, 2, None, c, None, (0, 0, h / 2 + 0.0004), seed=1)]; P.append(hl.lathe("slot", [(0.030, h + 0.0002), (0.034, h + 0.0012), (0.036, h + 0.0002)], mat=c, n=36)); P.append(hl.cyl("hole", 0.031, 0.0006, (0, 0, h + 0.0002), ctx.mat("op_dark"), None, 0, 36)); join_at(P, "tissue_box", root); k = 26; V, F, U = [], [], []
    for j in range(k + 1):
        for i in range(k + 1): u, v = i / k * 2 - 1, j / k; a = u * (0.55 + 0.6 * v); q = np.array([[u * 3, v * 3, 0]]); V.append(((0.020 + 0.050 * v) * math.sin(a * 1.9), 0.010 * math.sin(u * 7 + 1) * (0.4 + v) + 0.014 * v * noise(q, 1, 3)[0] - 0.02 * v * v, h - 0.004 + 0.072 * v * (1 - 0.35 * u * u) + 0.010 * noise(q, 1.7, 4)[0] * v)); U.append((u * 0.05, v * 0.09))
    F = [[j * (k + 1) + i, j * (k + 1) + i + 1, (j + 1) * (k + 1) + i + 1, (j + 1) * (k + 1) + i] for j in range(k) for i in range(k)]; o = np_mesh("tissue", np.array(V), F, [U[a] for f in F for a in f], ctx.mat("bed_tissue")); hl.solidify(o, 0.0004, 0).parent = root
    ctx.col(root, (w, d, h), (0, 0, h / 2)); return _prop(ctx, root, 0.32, "cardboard", "tissue box")

def cream(ctx, root, n):
    w = ctx.mat("bed_pearl"); P = [hl.lathe("jar", [(0, 0), (0.027, 0), (0.0290, 0.002), (0.0290, 0.028), (0.0275, 0.030), (0, 0.030)], mat=ctx.mat("glass_frosted"), n=48)]; P.append(hl.lathe("lid", [(0, 0.0445), (0.0285, 0.0445), (0.0300, 0.0430), (0.0300, 0.0305), (0.0290, 0.0295), (0, 0.0295)], mat=ctx.mat("metal_brass_aged"), n=48)); hl.lathe("content", [(0, 0.003), (0.0255, 0.003), (0.0255, 0.027), (0, 0.027)], mat=w, n=36).parent = root; join_at(P, "jar", root); ctx.col(root, (0.052, 0.052, 0.0445), (0, 0, 0.0222)); return _prop(ctx, root, 0.16, "glass", "cream jar")

def _band(name, path, width, t, mat):
    """Leather strap: path of (y, z) of its middle line, width and thickness per point; padded middle, thin edges, a rounded closed end where the width goes to nothing."""
    p = np.array(path, float); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); N *= np.sign(N[:, 1:2]); sec = [(-1, -0.30), (-0.94, -0.5), (0, -0.5), (0.94, -0.5), (1, -0.30), (1, 0.22), (0.93, 0.36), (0.62, 0.44), (0, 0.5), (-0.62, 0.44), (-0.93, 0.36), (-1, 0.22)]; m = len(sec); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    V = [(x * w / 2, q[0] + n[0] * z * t, q[1] + n[1] * z * t) for q, n, w in zip(p, N, width) for x, z in sec]; per = np.concatenate([[0], np.cumsum([math.hypot((sec[(k + 1) % m][0] - sec[k][0]) * 0.0095, (sec[(k + 1) % m][1] - sec[k][1]) * t) for k in range(m)])]); F, U = [], []; s = -1 if p[-1, 0] > p[0, 0] else 1
    for i in range(len(p) - 1):
        for k in range(m): f = [i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k]; u = [(per[k], acc[i]), (per[k + 1], acc[i]), (per[k + 1], acc[i + 1]), (per[k], acc[i + 1])]; F.append(f[::s] if s < 0 else f); U += u[::s] if s < 0 else u
    for i, e in ((0, s), (len(p) - 1, -s)): f = [i * m + k for k in range(m)]; f = f if e > 0 else f[::-1]; F.append(f); U += [(V[q][0], V[q][2]) for q in f]
    return np_mesh(name, V, F, U, mat, angle=50), lambda a: (np.interp(a, acc, p[:, 0]), np.interp(a, acc, p[:, 1]), np.interp(a, acc, N[:, 0]), np.interp(a, acc, N[:, 1])), acc[-1]

def watch(ctx, root, n):
    """Wrist watch lying open on its back: steel case with lugs and crown, domed crystal, two-part stitched leather strap (19 to 16 mm wide, 2.4 mm thick) with holes, two loops and a buckle."""
    le, st, th = ctx.mat("bed_leather_brown"), ctx.mat("stainless_polished"), ctx.mat("bed_stitch_tan"); r = 0.0195; z0 = 0.0012; t = 0.0024; P = [hl.lathe("case", [(0, 0), (r * 0.78, 0), (r * 0.86, 0.0006), (r, 0.0026), (r, 0.0066), (r * 0.975, 0.0074), (r * 0.94, 0.0088), (r * 0.90, 0.0092), (r * 0.872, 0.0086), (r * 0.865, 0.0076), (0, 0.0074)], (0, 0, z0), st, None, 56)]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(hl.sweep("lug", hl.catmull([(sx * 0.0112, sy * 0.0150, z0 + 0.0060), (sx * 0.0112, sy * 0.0195, z0 + 0.0056), (sx * 0.0112, sy * 0.0238, z0 + 0.0030)], 3), hl.rounded_rect(0.0024, 0.0030, 0.0008, 2), mat=st))
    P += [hl.cyl("bar", 0.0007, 0.0205, (-0.01025, sy * 0.0222, z0 + 0.0036), st, None, 0, 8, axis="x") for sy in (-1, 1)]; P.append(hl.lathe("crown", [(0, 0), (0.0009, 0), (0.0009, 0.0010), (0.0015, 0.0013), (0.0016, 0.0017), (0.0016, 0.0034), (0.0013, 0.0038), (0, 0.0039)], (r - 0.0004, 0, z0 + 0.0046), st, None, 18, axis="x"))
    ends = lambda q, w: [w * v for v in q]; up = hl.catmull([(0.0215, z0 + 0.0040), (0.0300, z0 + 0.0044), (0.0420, 0.0030), (0.0580, 0.0024), (0.0760, 0.0024), (0.0940, 0.0025)], 5); a, A, LA = _band("strap_a", up, np.linspace(0.0190, 0.0160, len(up)), t, le); P.append(a)
    dn = hl.catmull([(-0.0215, z0 + 0.0040), (-0.0310, z0 + 0.0042), (-0.0450, 0.0026), (-0.0700, 0.0014), (-0.0980, 0.0018), (-0.1180, 0.0042), (-0.1270, 0.0062)], 5); wd = np.linspace(0.0190, 0.0160, len(dn)); y1 = dn[-1][0]; wd = [w * math.sqrt(max(0.02, 1 - max(0, 1 - abs(q[0] - y1) / 0.0085) ** 2.2)) for w, q in zip(wd, dn)]; b, B, LB = _band("strap_b", dn, wd, t, le); P.append(b)
    for f, L, e, sg in ((A, LA, 0.012, 1), (B, LB, 0.017, -1)):          # saddle stitch 1.6 mm inside the edges, 2.9 mm long every 4 mm
        k = int((L - 0.006 - e) / 0.0040)
        for i in range(k):
            s0 = 0.006 + 0.0040 * i; w = 0.0190 - 0.0030 * s0 / L
            for sx in (-1, 1): y, z, ny, nz = f(s0); y2, z2, ny2, nz2 = f(s0 + 0.0029); x = sx * (w / 2 - 0.0018); h = t * 0.455; P.append(hl.tube("stitch", [(x, y + ny * (h - 0.0002), z + nz * (h - 0.0002)), (x, (y + y2) / 2 + ny * (h + 0.0002), (z + z2) / 2 + nz * (h + 0.0002)), (x, y2 + ny2 * (h - 0.0002), z2 + nz2 * (h - 0.0002))], 0.00030, mat=th, n=4))
    for i in range(6): y, z, ny, nz = B(LB - 0.0560 + 0.0065 * i); P.append(hl.cyl("hole", 0.00115, 0.0004, (0, y + ny * (t / 2 - 0.0001), z + nz * (t / 2 - 0.0001)), ctx.mat("op_dark"), None, 0, 14))
    for s0, w in ((LA - 0.0245, 0.0050), (LA - 0.0110, 0.0068)):          # fixed and sliding loop, open above the strap where the tip goes through
        y, z, _, _ = A(s0); P.append(hl.sweep("loop", [(q[0], y, z + 0.0014 + q[1]) for q in hl.rounded_rect(0.0186, 0.0056, 0.0012, 2)], [(-0.0005, -w / 2), (0.0005, -w / 2), (0.0005, w / 2), (-0.0005, w / 2)], mat=le, closed=True, up=(0, 1, 0)))
    ye, ze, _, _ = A(LA); P.append(hl.tube("buckle", [(q[0], ye + 0.0042 + q[1], 0.0022 + 0.0008 * (q[1] > 0)) for q in hl.rounded_rect(0.0205, 0.0135, 0.0030, 4)], 0.0010, mat=st, n=8, closed=True)); P.append(hl.cyl("buckle_bar", 0.0009, 0.0190, (-0.0095, ye, ze), st, None, 0, 8, axis="x")); P.append(hl.tube("tongue", [(0, ye - 0.0002, ze + 0.0010), (0, ye + 0.0040, ze + 0.0018), (0, ye + 0.0112, 0.0042)], 0.0007, mat=st, n=8))
    join_at(P, "watch_body", root); f = hl.cyl("dial", r * 0.868, 0.0003, (0, 0, z0 + 0.0075), ctx.mat("bed_watch_face"), root, 0, 48); hl.uv_unit(f, "z"); c = r * 0.868; hl.lathe("crystal", [(0, 0.0026), (c * 0.45, 0.0023), (c * 0.80, 0.0015), (c * 0.97, 0.0006), (c, 0), (c * 0.94, 0), (c * 0.78, 0.0008), (c * 0.45, 0.0015), (0, 0.0018)], (0, 0, z0 + 0.0086), ctx.mat("bed_lens"), root, 40)
    ctx.col(root, (0.040, 0.046, 0.0115), (0, 0, 0.0063)); ctx.col(root, (0.019, 0.086, 0.0040), (0, 0.064, 0.0022)); ctx.col(root, (0.018, 0.104, 0.0040), (0, -0.074, 0.0022)); return _prop(ctx, root, 0.06, "metal", "wrist watch")

KINDS = {f.__name__: f for f in (carafe, dish, perfume, jewel_box, glasses, alarm_clock, tissues, cream, watch)}
def build(ctx, seed=0, kind="carafe", n=0):
    root = ctx.root("small"); KINDS[kind](ctx, root, n); return root
