"""Hand tools of an ordinary garage drawer, used for years. kind:
hammer (n 0 ash handle, 1 fibreglass with black grip, 2 red painted), mallet, screwdriver (n 0 cross red, 1 flat blue, 2 stubby, 3 small precision),
pliers (n 0 combination, 1 needle nose, 2 side cutter; gap 0..1 = how far open), wrench (adjustable), tape_measure (out = metres of blade), utility_knife, level, hex_keys.
Everything lies along X in its real resting pose."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise
META = {"id": "hand_tools", "size": [0.33, 0.13, 0.035], "room": "garage"}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

def sec(c, a, b, w, h, r=None, segs=3):
    """Cross section round c: w along a, h along b. r None = ellipse."""
    p = hl.circle(w / 2, 4 * (segs + 1), h / 2) if r is None else hl.rounded_rect(w, h, r, segs); c = Vector(c); return [tuple(c + a * x + b * y) for x, y in p]

def hammer(k, n=0, **_):
    st = "steel_dark" if n != 1 else "steel"
    # striking face, neck; axis along -Y
    k.lathe(st, [(0, 0.058), (0.0115, 0.0578), (0.0132, 0.0562), (0.0134, 0.045), (0.0118, 0.0425), (0.0098, 0.034), (0.0100, 0.024), (0.0118, 0.016), (0.0118, 0.004), (0, 0.004)], axis="y", n=24)
    face = k.lathe("steel", [(0, 0.0582), (0.0080, 0.0581), (0.0113, 0.05785)], axis="y", n=24); del face
    k.box(st, (0.0235, 0.030, 0.0262), (0, 0.004, 0), bev=0.0045, segs=3)
    for s in (-1, 1):        # the claw: two tines that curve towards the handle, a V between them
        q = [((0.0005, 0.014), 0.0200, 0.0126, 0.0064), ((0.0020, 0.030), 0.0150, 0.0120, 0.0067), ((0.0080, 0.046), 0.0110, 0.0108, 0.0080), ((0.0190, 0.060), 0.0072, 0.0096, 0.0096), ((0.0330, 0.0700), 0.0040, 0.0086, 0.0112), ((0.0430, 0.0738), 0.0014, 0.0080, 0.0120)]
        S = [];
        for i, ((x, y), t, w, dz) in enumerate(q):
            a, b = q[max(i - 1, 0)][0], q[min(i + 1, len(q) - 1)][0]; d = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized(); S.append(sec((x, y, s * dz), Vector((d.y, -d.x, 0)), Z, t, w, min(t, w) * 0.28, 2))
        k.loft(st, S)
    head = list(k.parts)
    if n == 1:
        shaft = k.loft("yellow", [sec((x, 0, 0), Y, Z, w, h, 0.005, 3) for x, w, h in ((0.006, 0.0215, 0.0165), (0.05, 0.0215, 0.0165), (0.165, 0.0215, 0.0170))]); g = []
        for i in range(27):
            t = i / 26; x = 0.150 + 0.180 * t; w = 0.0285 + 0.0035 * math.sin(t * math.pi * 1.6 + 0.4) + 0.004 * max(0, t - 0.86) * 7; rb = 0.0009 * (i % 2) if 5 < i < 23 else 0; e = 0.62 if i in (0, 26) else 1; g.append(sec((x, 0, 0), Y, Z, (w - rb * 2) * e, (0.0240 - rb * 2) * e, None, 4))
        k.loft("black", g, angle=70); hd = [shaft, k.parts[-1]]
    else:
        g = []
        for i in range(17):
            t = i / 16; x = -0.0128 + 0.340 * t; w = 0.0228 + 0.0068 * math.sin(min(1, max(0, t - 0.28) / 0.55) * math.pi) + 0.0065 * max(0, (t - 0.80) / 0.2) ** 1.5 - 0.0034 * math.exp(-((t - 0.22) / 0.11) ** 2); e = 0.80 if i == 16 else 1; g.append(sec((x - (0.002 if i == 16 else 0), 0.0012 * math.sin(t * 5 + k.seed), 0), Y, Z, w * e, (0.0178 + 0.0045 * min(1, t * 2)) * e, None, 4))
        k.loft("ash" if n == 0 else "red_wood", g, mode="fit", angle=60); hd = [k.parts[-1]]; k.box("steel", (0.0014, 0.010, 0.0022), (-0.0130, 0, 0.002), bev=0.0003, segs=1)      # wedge in the eye
    k.col_of(*head); k.col_of(*hd); k.done(0.62, "metal", "hammer", rest="lie", heavy=True)

def mallet(k, **_):
    p = [(0, 0), (0.0255, 0), (0.0282, 0.0028), (0.0285, 0.030), (0.0288, 0.056), (0.0284, 0.0862), (0.0258, 0.089), (0, 0.089)]; k.lathe("rubber", p, (0, 0.0445, 0), axis="y", n=30); a = k.parts[-1]
    k.bend(lambda P: P + 0.0008 * noise(P, 60, k.seed)[:, None] * np.array([1, 0, 1])); g = [sec((x, 0, 0), Y, Z, w, w * 0.94, None, 4) for x, w in ((-0.026, 0.022), (0.03, 0.022), (0.08, 0.0225), (0.16, 0.026), (0.235, 0.0285), (0.285, 0.0275), (0.292, 0.021))]
    k.loft("ash", g, mode="fit"); k.col_of(a); k.col_of(k.parts[-1]); k.done(0.55, "rubber", "rubber mallet", rest="lie", heavy=True, restitution=0.35)

def screwdriver(k, n=0, **_):
    cell, L, lh, r, rs = [("red", 0.215, 0.100, 0.0158, 0.0032), ("blue", 0.225, 0.100, 0.0158, 0.0032), ("yellow", 0.085, 0.056, 0.0165, 0.0032), ("dark_grey", 0.155, 0.085, 0.0068, 0.0016)][n % 4]; m = 24; S = []
    prof = [(0.0, 0.30), (0.0015, 0.66), (0.005, 0.86), (0.012, 0.98), (0.030, 1.0), (0.55, 0.97), (0.70, 0.90), (0.80, 0.70), (0.90, 0.66), (0.98, 0.78), (1.0, 0.72)]
    for i, (t, q) in enumerate(prof):
        x = t * lh if i > 4 else t; fl = 0.055 if 3 <= i <= 6 else 0.0; S.append([(x, r * q * (1 + fl * math.cos(6 * a)) * math.cos(a), r * q * (1 + fl * math.cos(6 * a)) * math.sin(a)) for a in [2 * math.pi * j / m for j in range(m)]])
    k.loft(cell, S, angle=60); hd = k.parts[-1]
    if n != 3: k.loft("black", [[(x, r * q * math.cos(a), r * q * math.sin(a)) for a in [2 * math.pi * j / m for j in range(m)]] for x, q in ((0.012, 0.99), (0.013, 1.022), (0.020, 1.024), (0.021, 0.99))], caps=False)
    else: k.lathe("chrome", [(0, -0.0045), (0.0040, -0.0045), (0.0046, -0.0035), (0.0046, 0.0), (0.0030, 0.0004), (0, 0.0004)], axis="x", n=14)
    x0, x1 = lh - 0.004, L
    if n in (1,): k.loft("steel", [sec((x, 0, 0), Y, Z, w, h, min(w, h) * q, 3) for x, w, h, q in ((x0, 2 * rs, 2 * rs, 0.48), (x1 - 0.016, 2 * rs, 2 * rs, 0.48), (x1 - 0.008, 0.0070, 0.0030, 0.3), (x1 - 0.001, 0.0064, 0.0013, 0.2), (x1, 0.0062, 0.0011, 0.2))])
    else:
        k.cyl("steel", rs, x1 - x0 - 0.007, (x0, 0, 0), axis="x", n=12, bev=0.0002)
        cross = lambda x, a, b: [(x, (a if j % 2 == 0 else b) * math.cos(j * math.pi / 4), (a if j % 2 == 0 else b) * math.sin(j * math.pi / 4)) for j in range(8)]
        k.loft("steel_dark", [cross(x1 - 0.0075, rs, rs), cross(x1 - 0.0055, rs * 0.92, rs * 0.62), cross(x1 - 0.0008, rs * 0.42, rs * 0.24), cross(x1, rs * 0.2, rs * 0.14)], angle=30)
    k.col_of(hd); k.col((L - lh + 0.004, 2 * rs, 2 * rs), ((lh - 0.004 + L) / 2, 0, 0)); k.done([0.105, 0.110, 0.060, 0.028][n % 4], "plastic", "screwdriver", rest="lie", heavy=True)

def pliers(k, n=0, gap=0.25, **_):
    jaw = [0.040, 0.062, 0.024][n % 3]; grip = ["red", "blue", "yellow"][n % 3]; st = "steel_dark"; op = 4 + 17 * gap; hulls = []
    for s in (-1, 1):
        i0 = len(k.parts); J = [(0.004, 0.0130, 0.0095), (-0.010, 0.0118, 0.0092), (-0.35 * jaw - 0.006, 0.0105, 0.0088), (-0.8 * jaw, [0.0078, 0.0044, 0.0066][n % 3], 0.0078 if n != 1 else 0.0058), (-jaw, [0.0056, 0.0020, 0.0030][n % 3], 0.0066 if n != 1 else 0.0034)]
        k.loft(st, [sec((x, s * (w / 2 + 0.0002), 0), Y, Z, w, h, 0.0010, 2) for x, w, h in J])
        if n == 0:
            for q in range(7): k.box("steel", (0.0007, 0.0012, 0.0066), (-0.016 - q * 0.0031, s * 0.0004, 0), bev=0, segs=1)          # teeth
        path = hl.catmull([(0.000, s * 0.0045, 0), (0.014, -s * 0.0075, 0), (0.032, -s * 0.0140, 0), (0.060, -s * 0.0205, 0), (0.095, -s * 0.0225, 0), (0.125, -s * 0.0180, 0)], 4); k.sweep(st, path[:12], hl.rounded_rect(0.0090, 0.0074, 0.002, 2))
        m = len(path); gp = path[7:]; sc = [0.80] + [1.0 + 0.07 * math.sin(i * 0.7) for i in range(1, len(gp) - 1)] + [0.62]; k.sweep(grip, gp, hl.circle(0.0060, 12, 0.0052), scale=sc)
        k.turn(Matrix.Rotation(math.radians(-s * op / 2), 4, "Z"), i0); k.col_of(*k.parts[i0:i0 + (8 if n == 0 else 1)]); k.col_of(k.parts[-1])
    k.cyl(st, 0.0112, 0.0104, (0, 0, -0.0052), n=22, bev=0.0012); k.lathe("steel", [(0, 0.0064), (0.0036, 0.0061), (0.0050, 0.0050), (0.0050, -0.0050), (0.0036, -0.0061), (0, -0.0064)], n=14)
    k.done([0.24, 0.17, 0.19][n % 3], "metal", ["pliers", "needle nose pliers", "side cutter"][n % 3], rest="lie", heavy=True)

def wrench(k, **_):
    body = [(0.004, 0.0105), (0.020, 0.0100), (0.060, 0.0078), (0.120, 0.0078), (0.158, 0.0100), (0.171, 0.0108), (0.178, 0.0070), (0.180, 0.0), (0.178, -0.0070), (0.171, -0.0108), (0.158, -0.0100), (0.120, -0.0078), (0.060, -0.0078), (0.020, -0.0110), (0.004, -0.0200), (-0.012, -0.0240), (-0.024, -0.0215), (-0.036, -0.0100), (-0.031, -0.0040), (-0.014, -0.0065), (-0.010, 0.0010), (-0.012, 0.0110), (-0.004, 0.0145)]
    k.extrude("steel", body[::-1], 0.0098, (0, 0, -0.0049), bev=0.0014, holes=[[(0.168 + 0.0042 * math.cos(a), 0.0042 * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(14)]]]); a = k.parts[-1]
    k.extrude("steel_dark", [(0.052, -0.0040), (0.125, -0.0040), (0.125, 0.0040), (0.052, 0.0040)], 0.0002, (0, 0, 0.0049), bev=0); k.extrude("steel", [(-0.0130, 0.0120), (-0.0410, 0.0085), (-0.0430, 0.0130), (-0.0330, 0.0205), (-0.0160, 0.0235), (0.0000, 0.0200), (0.0020, 0.0150)][::-1], 0.0084, (0, 0, -0.0042), bev=0.0011); b = k.parts[-1]
    k.lathe("steel_dark", [(0, 0)] + [(0.0050 - 0.0008 * (i % 2), 0.0012 * i) for i in range(11)] + [(0, 0.012)], (0.0045, 0.0050, 0), (0, 0, 14), axis="x", n=12)
    k.col_of(a); k.col_of(b); k.done(0.27, "metal", "adjustable wrench", rest="lie", heavy=True)

def tape_measure(k, out=0.0, **_):
    w, h, d = 0.074, 0.068, 0.034; o = [(-w / 2 + 0.004, 0.0), (w / 2 - 0.003, 0.0), (w / 2, 0.003), (w / 2, h * 0.52)] + [(w / 2 - 0.028 + 0.028 * math.cos(a), h - 0.030 + 0.030 * math.sin(a)) for a in [math.radians(x) for x in range(10, 91, 16)]] + [(-w / 2 + 0.026 - 0.026 * math.sin(a), h - 0.030 + 0.030 * math.cos(a)) for a in [math.radians(x) for x in range(12, 91, 15)]] + [(-w / 2, 0.018), (-w / 2, 0.004)]
    k.extrude("yellow", o, d - 0.006, (0, d / 2 - 0.003, 0), plane="xz", bev=0.0022, segs=3); a = k.parts[-1]
    for s in (-1, 1): k.extrude("black", [(x * 0.965, 0.0014 + z * 0.955) for x, z in o], 0.0032, (0, s * (d / 2 - 0.0016) + 0.0016, 0), plane="xz", bev=0.0012, holes=[hl.circle(0.0218, 28)] and [[(x, z + h * 0.52) for x, z in hl.circle(0.0215, 28)]]); k.cyl("yellow", 0.0212, 0.0012, (0, s * (d / 2 - 0.0026) + 0.0006, h * 0.52), axis="y", n=28, bev=0.0003)
    k.picture("tape_badge", 0.034, 0.0236, (0, -d / 2 + 0.00145, h * 0.52)); k.box("black", (0.016, 0.015, 0.006), (-w / 2 + 0.016, 0, h - 0.0035), (0, -26, 0), bev=0.002)          # lock
    k.sweep("steel_brushed", [(0.010, d / 2 + 0.0004, 0.058), (0.010, d / 2 + 0.0030, 0.054), (0.010, d / 2 + 0.0024, 0.020), (0.010, d / 2 + 0.0040, 0.014)], hl.rounded_rect(0.016, 0.0010, 0.0003, 1), up=(0, 1, 0))                  # belt clip
    k.box("black", (0.004, 0.024, 0.009), (-w / 2 - 0.0005, 0, 0.0085), bev=0.001); z0 = 0.0062; bw = 0.019; L = max(out, 0.004); nx = max(2, int(L / 0.03)); u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(-1, 1, 5)); droop = lambda x: z0 - (z0 - 0.0006) * min(1, max(0, (x - 0.12) / 0.35)) ** 1.5
    P = np.stack([-w / 2 - u.ravel() * L, -v.ravel() * bw / 2, np.array([droop(q * L) for q in u.ravel()]) + 0.0017 * v.ravel() ** 2], 1); F, UV = [], []                 # the blade is a shallow gutter; its zero is at the hook
    for j in range(4):
        for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a_ for a_, b in q]); UV += [((L - a_ / nx * L) / 0.61, 1 - b / 4) for a_, b in q]
    from living_common import np_mesh
    top = np_mesh("p", P, F, UV, None); k.keep(top, "tape_blade", "cover", dens=0); k.keep(np_mesh("p", P - [0, 0, 0.0002], [f[::-1] for f in F], [(0.5, 0.5)] * (4 * len(F)), None), "yellow", dens=0)
    e = -w / 2 - L; zt = droop(L); k.box("steel", (0.0009, 0.0185, 0.0125), (e - 0.0004, 0, zt - 0.0035 + (0.0036 if zt < 0.004 else 0)), bev=0.0003, segs=1); k.box("steel", (0.011, 0.014, 0.0008), (e + 0.005, 0, zt + 0.0006), bev=0.0003, segs=1)
    k.col_of(a, *k.parts[1:4:2])          # body and both side shells: the shells carry it
    if out > 0.03: k.col((L, bw, 0.004), (-w / 2 - L / 2, 0, 0.0030))
    k.done(0.33, "plastic", "tape measure", rest="drop")

def utility_knife(k, blade=0.012, **_):
    o = [(-0.076, -0.0085), (-0.060, -0.0130), (-0.020, -0.0130), (0.020, -0.0100), (0.060, -0.0125), (0.078, -0.0095), (0.080, 0.0060), (0.070, 0.0115), (0.010, 0.0100), (-0.040, 0.0125), (-0.070, 0.0060), (-0.078, -0.0020)]
    k.extrude("grey", o, 0.0125, (0, 0, -0.00625), bev=0.0026, segs=3); a = k.parts[-1]; k.extrude("red", [(-0.018, -0.0075), (0.050, -0.0065), (0.052, 0.0055), (-0.020, 0.0065)], 0.0137, (0, 0, -0.00685), bev=0.0010); k.box("black", (0.019, 0.0050, 0.0072), (-0.032, 0.0118, 0), bev=0.0014)
    for i in range(3): k.box("black", (0.0016, 0.0024, 0.0076), (-0.038 + i * 0.006, 0.0142, 0), bev=0.0004, segs=1)
    k.lathe("steel", [(0, 0.0070), (0.0030, 0.0069), (0.0036, 0.0060), (0, 0.0060)], (0.018, 0, 0), n=12); k.extrude("steel_brushed", [(-0.074, -0.0075), (-0.074, 0.0030), (-0.076 - blade * 0.35, 0.0030), (-0.076 - blade, -0.0075)], 0.0006, (0, 0, -0.0003), bev=0.0001, segs=1)
    k.col_of(a); k.done(0.13, "metal", "utility knife", rest="lie", heavy=True)

def level(k, **_):
    L, h, d = 0.230, 0.040, 0.021; hz = [(0.0, 0.017), (-0.074, 0.013), (0.074, 0.013)]; oval = lambda x, w, hh: [(x + a, h / 2 + b) for a, b in hl.rounded_rect(w, hh, min(w, hh) * 0.48, 4)]
    k.extrude("red_chipped", [(-L / 2, 0), (L / 2, 0), (L / 2, h), (-L / 2, h)], d, (0, d / 2, 0), plane="xz", bev=0.0016, holes=[oval(0, 0.040, 0.019), [(x - 0.078, h / 2 + z) for x, z in hl.circle(0.0125, 20)], [(x + 0.078, h / 2 + z) for x, z in hl.circle(0.0125, 20)]]); a = k.parts[-1]
    k.box("steel_brushed", (L - 0.004, d - 0.004, 0.0012), (0, 0, 0.0002), bev=0.0002, segs=1); k.box("steel_brushed", (L - 0.004, d - 0.004, 0.0012), (0, 0, h - 0.0002), bev=0.0002, segs=1)
    for x, rot in ((0.0, (0, 90, 0)), (-0.078, (0, 0, 0)), (0.078, (0, 45, 0))): m = 0.034 if x == 0 else 0.022; k.cyl("bristle_green" if False else "yellow", 0.0050, m, (x, 0, h / 2), rot, n=12, origin="center"); k.cyl("white", 0.00525, 0.0009, (x + (0.006 if x == 0 else 0), 0, h / 2 + (0.0045 if x else 0)), rot, n=12, origin="center", bev=0.0001); k.cyl("white", 0.00525, 0.0009, (x - (0.006 if x == 0 else 0), 0, h / 2 - (0.0045 if x else 0)), rot, n=12, origin="center", bev=0.0001)
    k.col((L, d, h), (0, 0, h / 2)); k.done(0.26, "metal_thin", "spirit level")

def hex_keys(k, fan=1.0, **_):
    L = 0.098
    for s in (-1, 1): k.extrude("black", [(x, z) for x, z in hl.rounded_rect(L, 0.028, 0.0125, 5)], 0.0040, (0, 0, s * 0.0090 - 0.002), bev=0.0012); k.lathe("steel", [(0, 0.0014), (0.0032, 0.0010), (0.0042, 0), (0, 0)], (-L / 2 + 0.013, 0, s * 0.0110), (0 if s > 0 else 180, 0, 0), n=12); k.lathe("steel", [(0, 0.0014), (0.0032, 0.0010), (0.0042, 0), (0, 0)], (L / 2 - 0.013, 0, s * 0.0110), (0 if s > 0 else 180, 0, 0), n=12)
    zs = [-0.0058, -0.0032, -0.0008, 0.0014, 0.0034, 0.0052]; rs = [0.0028, 0.0023, 0.0019, 0.0015, 0.0012, 0.0010]; an = [152, 118, 0, 64, 0, 24]
    for z, r, a in zip(zs, rs, an):
        s = -1 if zs.index(z) % 2 else 1; c = math.radians(a * fan); px = s * (L / 2 - 0.013); d = Vector((-s * math.cos(c), math.sin(c), 0)); e = Vector((-d.y, d.x, 0)) * s; ln = 0.082 - 0.004 * zs.index(z); q = Vector((px, 0, z))
        k.tube("steel_dark", [tuple(q), tuple(q + d * (ln - 0.004)), tuple(q + d * ln + e * 0.004), tuple(q + d * ln + e * 0.016)], r, n=6)
    k.col((L, 0.028, 0.022), (0, 0, 0)); k.done(0.17, "metal", "hex key set", rest="lie")

build = assembler({"hammer": hammer, "mallet": mallet, "screwdriver": screwdriver, "pliers": pliers, "wrench": wrench, "tape_measure": tape_measure, "utility_knife": utility_knife, "level": level, "hex_keys": hex_keys})
