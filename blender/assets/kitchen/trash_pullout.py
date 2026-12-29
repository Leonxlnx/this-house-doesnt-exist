"""Waste pull-out, 0.45 wide base cabinet: one tall front on full-extension slides, dovetailed maple frame with two 35 quart bins.
Front bin: thin white bag that hangs in long folds, its cuff over the rim, and a hinged lid (trash). Back bin: open, muted blue (recycling).
Behaviour trash_pullout, parts drawer and lid. Same footprint as base_cabinet: depth 0.62, origin centre of the footprint, top z 0.88.
"""
import sys, math, random, hl
from mathutils import Vector, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "trash_pullout", "size": [0.45, 0.62, 0.88], "room": "f1_kitchen"}
BW, BD, BH = 0.330, 0.245, 0.520            # bin: width, depth, height
SKIRT = 0.872                               # the rim skirt starts at this part of the height and rests on the frame

def bin_(ctx, name, at, parent, mat):
    """Injection-moulded bin: tapered, 65 mm skirt around the rim, inner wall 2.2 mm."""
    w, d, h = BW, BD, BH; k = 0.86; q = SKIRT; W = lambda t: (w * (k + (1 - k) * t), d * (k + (1 - k) * t))
    s = [(W(0)[0] - 0.012, W(0)[1] - 0.012, 0.026, 0.0), (*W(0.004), 0.032, 0.006), (*W(q - 0.008), 0.034, h * (q - 0.008)), (*W(q - 0.006), 0.034, h * (q - 0.003))]
    s += [(w + 0.002, d + 0.002, 0.036, h * q), (w + 0.004, d + 0.004, 0.037, h * (q + 0.012)), (w + 0.006, d + 0.006, 0.037, h - 0.004), (w + 0.003, d + 0.003, 0.036, h), (w - 0.004, d - 0.004, 0.033, h), (w - 0.007, d - 0.007, 0.032, h - 0.003)]
    s += [(W(0.90)[0] - 0.005, W(0.90)[1] - 0.005, 0.031, h * 0.90), (W(0)[0] - 0.005, W(0)[1] - 0.005, 0.029, 0.008), (W(0)[0] - 0.016, W(0)[1] - 0.016, 0.022, 0.003)]
    o = cc.loft(name, s, ctx.mat(mat), parent, at, seg=6)
    ctx.col(parent, (w * k, d * k, 0.006), (at[0], at[1], at[2] + 0.003))
    for a in (-1, 1): ctx.col(parent, (0.006, d, h), (at[0] + a * (w * 0.93 / 2), at[1], at[2] + h / 2)); ctx.col(parent, (w, 0.006, h), (at[0], at[1] + a * (d * 0.93 / 2), at[2] + h / 2))
    return o

def liner(ctx, at, parent, seed=0):
    """Trash bag: wavy cuff of 55 mm over the rim, a dozen long folds that die out towards the bottom, corners bridged by the film, slack floor."""
    h, w, d, n = BH, BW, BD, 168; q = random.Random(41 + seed); F = []
    for i in range(13): F.append((2 * math.pi * (i + q.uniform(-0.3, 0.3)) / 13, q.uniform(0.045, 0.11), q.uniform(0.35, 1.0), q.uniform(-0.45, 0.45), q.uniform(0.55, 1.0)))      # angle, width, strength, drift, length
    out = [(0.0150, 0.057, 0.0080), (0.0145, 0.054, 0.0075), (0.0135, 0.040, 0.0062), (0.0118, 0.022, 0.0044), (0.0105, 0.008, 0.0020)]
    S = [(w + 2 * a, d + 2 * a, 0.044, h - t) for a, t, _ in out] + [(w + 0.0075, d + 0.0075, 0.039, h + 0.0022), (w - 0.003, d - 0.003, 0.036, h + 0.0028), (w - 0.013, d - 0.013, 0.036, h - 0.006)]; first = len(S)
    T = (0.03, 0.07, 0.12, 0.18, 0.25, 0.32, 0.39, 0.45, 0.485); S += [(w * (0.955 - 0.115 * t / h) - 0.012, d * (0.955 - 0.115 * t / h) - 0.012, 0.040 + 0.045 * min(1, t / 0.10), h - t) for t in T]; S += [(w * 0.66, d * 0.64, 0.060, 0.0285), (w * 0.34, d * 0.30, 0.030, 0.0250)]
    def fn(k, i, co):
        a = math.atan2(co.y / d, co.x / w); r = Vector((co.x / w, co.y / d, 0)); r = Vector((r.x * d, r.y * w, 0)).normalized() if r.length > 1e-6 else r; t = max(0.0, h - co.z); f = 0.0
        for a0, wd, st, dr, ln in F:
            u = (a - a0 - dr * t + math.pi) % (2 * math.pi) - math.pi; f += st * math.exp(-(u / (wd * (1 + 1.6 * t))) ** 2) * max(0.0, 1 - t / (0.52 * ln)) ** 0.7
        ripple = noise.noise(Vector((math.cos(a) * 7, math.sin(a) * 7, t * 2.2 + seed)))
        if k < len(out):                                 # cuff: the same folds run on outside, the hem waves
            amp = out[k][2]; co = co + r * (amp * (0.25 * f + 0.45 * ripple + 0.35 * noise.noise(Vector((math.cos(a) * 2.3 + 9, math.sin(a) * 2.3, 0)))))
            if k < 2: co.z += 0.0060 * noise.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, 3 + seed))) + 0.0022 * ripple
        elif k < first: co = co - r * (0.0012 * f)
        else: co = co - r * (0.0165 * f * min(1, t / 0.05) + 0.0045 * (0.5 + 0.5 * ripple) * min(1, t / 0.04))
        if k >= len(S) - 3: co.z += 0.010 * noise.noise(Vector((co.x * 14, co.y * 14, 5))) + (0.006 if k == len(S) - 3 else 0)
        return co
    return cc.loft("liner", S, ctx.mat("cabinetry_bag"), parent, at, seg=14, cap0=False, cap1=True, fn=fn, closed=False, n=n)

def lid(ctx, at, parent, mat):
    """Moulded lid: 2.5 mm shell with a turned-down lip that grips the rim on three sides, raised field, ribs below, rounded finger tab.
    at = middle of the hinge line: two knuckles with pins on the back rim."""
    m = ctx.mat(mat); back, lip = -0.0065, 0.0135; w, d = BW + 0.030, BD + 0.0220; cy = back - d / 2; zu, zt = -0.0045, -0.0020      # underside and top of the sheet
    def fn(k, i, co):                                    # no lip along the hinge
        if co.y > cy + d / 2 - 0.030 and co.z < zu: co.z = zu + 0.0002 * k - 0.0010
        return co
    s = [(w - 0.075, d - 0.075, 0.024, zu + 0.0013), (w - 0.060, d - 0.060, 0.030, zu), (w - 0.0075, d - 0.0075, 0.040, zu), (w - 0.0050, d - 0.0050, 0.041, zu - 0.0025), (w - 0.0048, d - 0.0048, 0.041, zu - lip), (w - 0.0016, d - 0.0016, 0.043, zu - lip - 0.0002), (w - 0.0002, d - 0.0002, 0.044, zu - lip + 0.0012),
         (w, d, 0.044, zt - 0.0038), (w - 0.0010, d - 0.0010, 0.0435, zt - 0.0018), (w - 0.0034, d - 0.0034, 0.042, zt - 0.0004), (w - 0.0075, d - 0.0075, 0.040, zt), (w - 0.046, d - 0.046, 0.034, zt), (w - 0.0495, d - 0.0495, 0.0335, zt + 0.0006), (w - 0.054, d - 0.054, 0.032, zt + 0.0022), (w - 0.058, d - 0.058, 0.031, zt + 0.0028)]
    o = cc.loft("lid", [(a, b, r, z) for a, b, r, z in s], m, parent, at, seg=7, fn=lambda k, i, co: fn(k, i, co + Vector((0, cy, 0))))
    for x in (-0.095, 0, 0.095): hl.box("rib", (0.0022, d - 0.085, 0.0060), (x, cy, zu - 0.0022), m, o, 0.0008)
    hl.extrude("tab", [(x, y - 0.004) for x, y in ([(-0.036, 0.010), (-0.036, 0)] + [(-0.029 - 0.007 * math.cos(math.radians(a)), -0.009 - 0.007 * math.sin(math.radians(a))) for a in range(0, 91, 15)] + [(0.029 + 0.007 * math.sin(math.radians(a)), -0.009 - 0.007 * math.cos(math.radians(a))) for a in range(0, 91, 15)] + [(0.036, 0), (0.036, 0.010)])], 0.0030, (0, cy - d / 2, zt - 0.0062), m, o, 0.0010, 2)
    for a in (-1, 1):                                    # knuckles: the middle one belongs to the lid, the outer two and their foot to the rim
        x = a * 0.098; hl.cyl("knuckle", 0.0046, 0.0250, (x, 0, 0), m, o, 0.0008, 16, axis="x", origin="center"); hl.box("knuckle", (0.0250, 0.0100, 0.0030), (x, -0.0048, zt - 0.0010), m, o, 0.0008)
        for b in (-1, 1): hl.cyl("knuckle", 0.0046, 0.0095, (at[0] + x + b * 0.0178, at[1], at[2]), m, parent, 0.0008, 16, axis="x", origin="center"); hl.box("knuckle", (0.0095, 0.0060, 0.0100), (at[0] + x + b * 0.0178, at[1] - 0.0010, at[2] - 0.0068), m, parent, 0.0008)
        hl.cyl("pin", 0.0014, 0.0480, (at[0] + x, at[1], at[2]), ctx.mat("k_steel"), parent, 0.0003, 10, axis="x", origin="center")
    ctx.col(o, (w, d, 0.010), (0, cy, -0.003))
    return ctx.hs(o, {"joint": "hinge", "axis": "-x", "min": 0, "max": 100, "name": "trash lid", "feel": "lid", "part": "lid"})

@lean.on
def build(ctx, seed=0, w=0.45, color=cc.WHITE, label="trash"):
    root = ctx.root("trash_pullout"); ctx.hs(root, {"behavior": "trash_pullout"}); H, z0 = kc.BASE_H, cc.KICK; yf = -0.29; m, m2 = ctx.mat(cc.WOOD), ctx.mat("cabinetry_maple_b"); zn = ctx.mat("k_zinc")
    hl.box("kick", (w, 0.016, z0 - 0.002), (0, yf + kc.KICK_IN, (z0 - 0.002) / 2), cc.paint(ctx, color), root, 0.001, grain="x"); ctx.col(root, (w, 0.5, z0), (0, 0.05, z0 / 2))
    b = hl.empty("body", (0, 0.01, 0), root); kc.carcase(ctx, w, H - z0, 0.60, z0, b, cc.WOOD)
    h = H - z0 - cc.G; zc = (H + z0) / 2; f = cc.front(ctx, "drawer", w - cc.G, h, color, (0, yf, zc), root, key=("trash", 1))
    cc.pull(ctx, "drawer_pull", 0.22, (0, -cc.T, h / 2 - 0.0285), f); ctx.col(f, (w - cc.G, cc.T, h), (0, -cc.T / 2, 0))
    ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.52, "name": "trash pull-out", "feel": "drawer_soft", "part": "drawer"})
    # frame: maple box with a cross bar that the skirts of the bins rest on, 2.5 mm behind the front, held by a steel angle on each side
    fw, fd, t = 0.372, 0.543, 0.0165; zr = 0.700 - zc; y0 = 0.0025; P = []; zb = zr + 0.0095 - BH * SKIRT; zf, fh = zr - 0.141, 0.150
    for s in (-1, 1): P.append(hl.box("frame", (t, fd, fh), (s * (fw - t) / 2, y0 + fd / 2, zf + fh / 2), m, f, 0.0020, 3, grain="y", seed=3 + s))
    for y, tt in ((t / 2, t), (0.0085 + 0.2645, 0.012), (fd - t / 2, t)): bar = tt < 0.015; P.append(hl.box("frame", (fw - 2 * t + 0.001, tt, 0.060 if bar else fh - 0.0006), (0, y0 + y, zr - 0.021 if bar else zf + fh / 2), m2, f, 0.0020, 3, grain="x", seed=int(y * 100)))
    for s in (-1, 1): P.append(cc.dovetails("frame", s * fw / 2, s, y0, t, zf, fh, ctx.mat(cc.WOOD_END), f))
    hl.join(P, "frame"); A = []
    for s in (-1, 1):
        hl.box("slide", (0.0100, fd, 0.045), (s * (fw / 2 + 0.0055), y0 + fd / 2, zr - 0.100), zn, f, 0.001)
        hl.box("rail", (0.0100, 0.520, 0.046), (s * (w / 2 - cc.S - 0.0050), 0.0, zr + zc - 0.100), zn, root, 0.001)
        z = zr - 0.0320; A += [hl.box("bracket", (0.0020, 0.085, 0.074), (s * (fw / 2 + 0.0012), 0.0435, z), zn, f, 0.0007), hl.box("bracket", (0.0175, 0.0020, 0.074), (s * (fw / 2 + 0.0090), 0.0011, z), zn, f, 0.0007)]
        for y, dz in ((0.026, 0.022), (0.026, -0.022), (0.066, 0.0)): q = cc.screw(ctx, 0.0042); cc.put(q, (s * (fw / 2 + 0.0022), y, z + dz), f, (0, 90 * s, 0)); A.append(q)
        for dz in (-0.022, 0.022): q = cc.screw(ctx, 0.0040); cc.put(q, (s * (fw / 2 + 0.0110), 0.0021, z + dz), f, (-90, 0, 0)); A.append(q)
    hl.join(A, "brackets")
    ya, yb = y0 + 0.1430, y0 + 0.4060
    bin_(ctx, "bin_trash", (0, ya, zb), f, "cabinetry_bin"); liner(ctx, (0, ya, zb), f, seed); lid(ctx, (0, ya + BD / 2 + 0.0040, zb + BH + 0.0105), f, "cabinetry_bin")
    bin_(ctx, "bin_recycling", (0, yb, zb), f, "cabinetry_bin_blue")
    return root
