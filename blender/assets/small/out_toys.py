"""Toys that stayed outside. kind: football (junior size, Bellfield), frisbee, squirt (pump water gun, lies on its side), bubbles (bottle without its lid), bubble_lid, bubble_wand, squeaky (spiky dog ball), chewed (tennis ball with a hole bitten into it),
helmet (child's bike helmet, straps on the ground, colour teal_faded or red_faded), boot (one rubber boot of Theo, side 1 or -1, fallen=True), sharpener. Every one is a prop at rest on z 0."""
import math
import numpy as np
import hl
from out_kit import RAD, assembler, get_co, noise, np_mesh, set_co, turned
META = {"id": "out_toys", "size": [0.27, 0.16, 0.16], "room": "ext_yard"}

def football(k, **_):
    # 10.6 inches long, 19 inches round the middle: an arc of a circle turned about X
    H, R = 0.135, 0.0766; rho = (R * R + H * H) / (2 * R); rad = lambda x: np.sqrt(np.maximum(rho * rho - np.asarray(x, float) ** 2, 0)) - (rho - R); m = 22
    k.lathe("#pigskin", [(0, -H)] + [(max(float(rad(x)), 0.0032), x) for x in (-H * 0.992 * math.cos(math.pi * i / m) for i in range(m + 1))] + [(0, H)], axis="x", n=40)
    xs = [-H * 0.96 + 2 * H * 0.96 * i / 18 for i in range(19)]
    for q in range(4): a = math.pi / 2 * q + math.pi / 2; k.tube("#dull_black", [(x, float(rad(x)) * math.cos(a), float(rad(x)) * math.sin(a)) for x in xs], 0.0009, 5)          # seams, half sunk; the first one is on top and carries the laces
    top = lambda x, d=0.0: float(rad(x)) + d
    for s in (-1, 1): k.tube("aged_white", [(x, s * 0.0042, top(x, 0.0010)) for x in (-0.046, -0.023, 0, 0.023, 0.046)], 0.0011, 5)
    for i in range(8): x = -0.0385 + 0.011 * i; k.tube("aged_white", [(x, -0.0135, top(x) * math.cos(0.176) - 0.0006), (x + 0.0006 * (i % 3 - 1), -0.006, top(x, 0.0018)), (x, 0.006, top(x, 0.0019)), (x, 0.0135, top(x) * math.cos(0.176) - 0.0006)], 0.0020, 6)
    for s in (-1, 1): x0, x1 = s * 0.077, s * 0.094; k.lathe("aged_white", [(float(rad(x)) + 0.0004, x) for x in (sorted((x0, x1))[0], sorted((x0, x1))[0] + 0.0085, sorted((x0, x1))[1])], axis="x", n=40)          # stripes near both ends
    a0 = -0.82                                                                                                                   # the stamp sits on the panel in front of the laces
    def on(P): x, a = P[:, 0], a0 + P[:, 2] / 0.076; r = rad(x) + 0.0004; return np.stack([x, r * np.sin(a), r * np.cos(a)], 1)
    k.stick("#pigskin_stamp", (0, 0, 0), nx=10, ny=5, fn=on); k.pose(turned(k.r.uniform(40, 150))); k.done(0.31, "leather", "football", collider="hull", com=None)

def frisbee(k, **_):
    o = hl.lathe("p", [(0, 0.0262), (0.060, 0.0260), (0.098, 0.0252), (0.1085, 0.0225), (0.1142, 0.0165), (0.1165, 0.0085), (0.1168, 0.0022), (0.1156, 0.0), (0.1125, 0.0005)], n=48); k.planar(o, "#frisbee", 0.240, 0.240, dens=0.95)
    k.lathe("yellow", [(0.1125, 0.0005), (0.1112, 0.0022), (0.1100, 0.0085), (0.1078, 0.0155), (0.1035, 0.0205), (0.096, 0.0232), (0.060, 0.0240), (0, 0.0242)], n=48); [k.lathe("yellow", [(r, 0.02515 + (0.108 - r) * 0.014), (r + 0.0008, 0.0263), (r + 0.0016, 0.02510 + (0.108 - r) * 0.014)], n=40) for r in (0.084, 0.089, 0.094)]          # flight rings
    k.done(0.14, "plastic", "frisbee", collider="hull")

def squirt(k, **_):
    # 40 cm long, barrel to -Y; built standing, then laid on its side
    side = [(-0.075, 0.060), (-0.070, 0.092), (-0.020, 0.100), (0.060, 0.098), (0.105, 0.088), (0.118, 0.066), (0.112, 0.052), (0.088, 0.044), (0.098, -0.018), (0.094, -0.030), (0.060, -0.032), (0.052, -0.022), (0.052, 0.030), (0.034, 0.042), (-0.030, 0.046)]; k.extrude("#teal_faded", side, 0.042, (-0.021, 0, 0), plane="yz", bev=0.006, segs=3)
    for s in (-1, 1): k.stick("#squirt", (s * 0.0214, 0.028, 0.075), (0, 0, 90 * s), w=0.092)          # +X side looks to +X
    k.tube("orange", [(0, -0.070, 0.074), (0, -0.232, 0.074)], 0.0150, 16); k.lathe("yellow", [(0.0150, 0), (0.0185, 0.003), (0.0185, 0.020), (0.0125, 0.030), (0.0065, 0.034), (0.0040, 0.034), (0.0036, 0.022), (0, 0.022)], (0, -0.226, 0.074), axis="y", n=18)          # nozzle ring
    k.lathe("orange", [(0.0170, 0), (0.0205, 0.003), (0.0195, 0.012), (0.0215, 0.020), (0.0195, 0.030), (0.0215, 0.040), (0.0195, 0.050), (0.0215, 0.060), (0.0195, 0.070), (0.0205, 0.077), (0.0170, 0.080)], (0, -0.112, 0.074), axis="y", n=18)          # pump, half pulled
    k.lathe("yellow", [(0, 0), (0.018, 0.001), (0.029, 0.010), (0.033, 0.024), (0.034, 0.080), (0.033, 0.108), (0.027, 0.124), (0.016, 0.131), (0, 0.132)], (0, 0.086, 0.126), axis="y", n=24); k.cyl("orange", 0.0145, 0.014, (0, 0.099, 0.126), axis="y", n=14, bev=0.002); k.cyl("yellow", 0.011, 0.030, (0, 0.028, 0.092), n=12)          # tank with cap and neck
    k.extrude("orange", [(0.030, 0.034), (0.040, 0.040), (0.043, 0.012), (0.036, 0.004), (0.031, 0.008), (0.035, 0.018)], 0.010, (-0.005, 0, 0), plane="yz", bev=0.002); k.tube("#teal_faded", [(0, 0.052, 0.002), (0, 0.030, -0.008), (0, 0.012, 0.004), (0, 0.004, 0.030), (0, 0.004, 0.046)], 0.0055, 8, smooth=3)          # trigger and its guard
    k.fx("nozzle", {"fx": "nozzle"}, (0, -0.262, 0.074)); k.col((0.044, 0.180, 0.056), (0, 0.020, 0.073)); k.col((0.036, 0.040, 0.076), (0, 0.075, 0.008)); k.col((0.034, 0.190, 0.034), (0, -0.166, 0.074)); k.col((0.060, 0.124, 0.060), (0, 0.021, 0.126))
    k.pose(turned(ry=84)); k.centre(); k.done(0.46, "plastic", "water gun", rest="lie", behavior="sprayer", jet="trigger")          # 0.33 kg and a third of the tank

def bubbles(k, **_):
    k.lathe("sky", [(0, 0.0035), (0.024, 0.0035), (0.0272, 0), (0.0288, 0.0016), (0.0296, 0.006), (0.0296, 0.100), (0.0285, 0.107), (0.0235, 0.114), (0.0185, 0.117), (0.0178, 0.119), (0.0178, 0.121), (0.0170, 0.1212), (0.0166, 0.128), (0.0150, 0.128), (0.0148, 0.116), (0.0200, 0.110), (0.0262, 0.103), (0.0272, 0.098), (0.0272, 0.012), (0.0240, 0.0052), (0, 0.0052)], n=36); k.wrap("#bubbles", 0.0299, 0.092, (0, 0, 0.007), n=36)
    for i in range(3): k.lathe("sky", [(0.0166, 0.1222 + i * 0.0019), (0.0174, 0.1228 + i * 0.0019), (0.0166, 0.1234 + i * 0.0019)], n=24)          # thread
    k.lathe("@dt_liquid_blue", [(0.0268, 0.062), (0.0230, 0.0616), (0, 0.0615)], n=28); k.done(0.215, "liquid_full", "bubble bottle", collider="cylinder", heavy=True, com=(0, 0, 0.038))          # half of the 236 ml is left

def bubble_lid(k, **_): k.lathe("#chalk_pink", [(0, 0.0), (0.0188, 0.0), (0.0204, 0.0016), (0.0206, 0.0130), (0.0200, 0.0136), (0.0186, 0.0132), (0.0184, 0.0022), (0, 0.0020)], n=28); [k.box("pink", (0.0009, 0.0012, 0.010), (0.0209 * math.cos(a), 0.0209 * math.sin(a), 0.0070), (0, 0, math.degrees(a)), bev=0) for a in (2 * math.pi * i / 22 for i in range(22))]; k.done(0.006, "plastic", "bubble lid", collider="cylinder")

def bubble_wand(k, **_):
    ring = lambda y, r, c: [k.tube(c, [(r * math.cos(a), y + r * math.sin(a), 0.0028) for a in (2 * math.pi * i / 18 for i in range(18))], 0.0021, 6, closed=True)]
    ring(0.050, 0.0105, "yellow"); ring(-0.052, 0.0075, "yellow"); k.tube("yellow", [(0, 0.0400, 0.0028), (0.0006, 0.0, 0.0030), (0, -0.0450, 0.0028)], 0.0022, 6); [k.box("yellow", (0.0010, 0.0020, 0.0036), (0.0105 * math.cos(a) * 0.86, 0.050 + 0.0105 * math.sin(a) * 0.86, 0.0028), (0, 0, math.degrees(a)), bev=0) for a in (2 * math.pi * i / 12 for i in range(12))]; k.done(0.003, "plastic", "bubble wand", collider="box")

def squeaky(k, colour="purple", **_):
    R = 0.031; k.sphere("pink", R, (0, 0, 0), n=20); n = 34
    for i in range(n): z = 1 - 2 * (i + 0.5) / n; a = i * 2.39996; h = math.sqrt(1 - z * z); d = np.array([h * math.cos(a), h * math.sin(a), z]); i0 = len(k.parts); k.lathe("pink", [(0.0062, 0), (0.0040, 0.0050), (0.0026, 0.0078), (0, 0.0088)], (0, 0, 0), n=7); az, el = math.degrees(math.atan2(d[1], d[0])), math.degrees(math.acos(d[2])); k.turn(turned(0, el, az, tuple(d * (R - 0.0008))), i0)
    k.cyl("#dull_black", 0.0028, 0.0012, (0, 0, -R - 0.0004), n=8, bev=0); k.pose(turned(37, 22)); k.done(0.055, "rubber", "squeaky ball", rest="lie", collider="sphere", restitution=0.5)

def chewed(k, **_):
    # hollow ball; the edge of the hole follows the teeth. Axis of the hole = +Z while building
    R, t, n, m = 0.0325, 0.0040, 44, 15; a = np.arange(n) / n * 2 * math.pi; s = k.seed; edge = 0.62 + 0.10 * np.sin(3 * a + s) + 0.075 * np.sin(7 * a + 2 * s) + 0.05 * np.sin(13 * a); f = np.linspace(0, 1, m + 1) ** 0.85
    def shell(r, out):
        P, F, UV = [], [], []
        for j in range(m + 1): th = edge + (math.pi - edge) * f[j]; P += [(r * math.sin(b) * math.cos(c), r * math.sin(b) * math.sin(c), r * math.cos(b)) for b, c in zip(th, a)]
        for j in range(m):
            for i in range(n): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if out else q; F.append([v * n + u % n for u, v in q]); UV += [(u / n * 0.204, v / m * 0.085) for u, v in q]
        P = np.array(P); return P + (0.0009 * noise(P, 160, s)[:, None] * P / r if out else 0), F, UV
    P, F, UV = shell(R, True); k.keep(np_mesh("p", P, F, UV, None), "#felt_dirty"); Q, G, UV2 = shell(R - t, False); rim = []; ruv = []
    for i in range(n): j = (i + 1) % n; b = len(Q); rim.append([i, j, b + j, b + i]); ruv += [(i * 0.004, 0), (i * 0.004 + 0.004, 0), (i * 0.004 + 0.004, t), (i * 0.004, t)]
    k.keep(np_mesh("p", np.concatenate([Q, P[:n]]), G + rim, UV2 + ruv, None), "#dull_grey", dens=1.1)
    k.pose(turned(58, 0, 25)); k.done(0.041, "rubber", "dog ball", rest="lie", collider="sphere", restitution=0.35)

VENTS = [(0, 0.045, 0.011, 0.034), (0, -0.040, 0.011, 0.030), (0.034, 0.066, 0.011, 0.027), (0.036, 0.000, 0.012, 0.032), (0.036, -0.062, 0.011, 0.024), (0.066, 0.040, 0.009, 0.026), (0.068, -0.026, 0.009, 0.026)]
def helmet(k, colour="red_faded", **_):
    # 25 cm long, 20 wide, 15 high, for a head of 52 cm; the sides (ears) hang lowest and carry it; front -Y. Shell = one height field round the crown, vents pressed in 11 mm and black, foam rim below
    A, B, H, n, m = 0.1255, 0.0985, 0.114, 84, 26; t = np.arange(n) / n * 2 * math.pi; rings = np.linspace(0, 1, m + 1); P = []; depth = []
    for q in rings:
        b = q * math.pi / 2 * 1.10; r = math.sin(min(b, math.pi / 2)) - max(b - math.pi / 2, 0) * 0.10; z = H * math.cos(b) if b < math.pi / 2 else -0.020 * (b - math.pi / 2) / (math.pi * 0.05); low = max(b - math.pi / 2, 0) / (math.pi * 0.05)
        x, y = B * r * np.cos(t), A * r * np.sin(t); y = y + 0.006 * (1 - z / H) * np.sin(t); zz = z - low * (0.010 * np.cos(2 * t) + 0.005 * np.sin(t)) + 0 * t; P.append(np.stack([x, y, zz], 1))
    P = np.concatenate(P); d = np.zeros(len(P)); top = P[:, 2] > 0.028
    for vx, vy, a, b in VENTS:
        for s in ((-1, 1) if vx else (1,)): e = np.sqrt(((P[:, 0] - s * vx) / a) ** 2 + ((P[:, 1] - vy) / b) ** 2); w = np.clip((1.18 - e) / 0.36, 0, 1); d = np.maximum(d, w * w * (3 - 2 * w) * top)
    N = P / np.array([B * B, A * A, H * H]); N /= np.linalg.norm(N, axis=1, keepdims=True); S = P - N * (0.011 * d)[:, None] + N * (0.0016 * np.cos(np.clip(np.abs(P[:, 0]) / 0.020, 0, 1) * math.pi) * (1 - d))[:, None]; F = {0: ([], []), 1: ([], [])}
    for j in range(m):
        for i in range(n):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; v = [b * n + a % n for a, b in q]; v = v[:3] if j == 0 else v; w = int(np.mean(d[v]) > 0.55); F[w][0].append(v); F[w][1].extend([(S[c][0] * 1.0, S[c][1]) for c in v])
    for w, c in ((0, "#" + colour), (1, "#dull_black")): k.keep(np_mesh("p", S, F[w][0], F[w][1], None, angle=60), c, dens=0.05)
    # inside: foam, 17 mm further in, and the rim that joins both
    rim = S[-n:]; I = [rim * [0.93, 0.93, 1] + [0, 0, -0.001]] + [np.stack([(B - 0.018) * math.sin(b) * np.cos(t), (A - 0.018) * math.sin(b) * np.sin(t), (H - 0.020) * math.cos(b) + 0 * t], 1) for b in (1.50, 1.2, 0.85, 0.45, 0.02)]; Q = np.concatenate([rim] + I); G = []; UV = []
    for j in range(len(I)):
        for i in range(n): v = [j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n]; G.append(v); UV += [(Q[c][0], Q[c][1] + Q[c][2]) for c in v]
    k.keep(np_mesh("p", Q, G, UV, None, angle=70), "#dull_black", dens=0.05)
    z0 = float(rim[:, 2].min()); k.stick("#sticker_comet", (0.0 + B * 0.905, -0.052, 0.040), (0, 0, 66), k=0.62, nx=4, ny=3, fn=lambda P: P + np.stack([0 * P[:, 0], 0.5 * P[:, 0] ** 2 / 0.09 + 0.5 * P[:, 2] ** 2 / 0.10, 0 * P[:, 0]], 1) + [0, -0.004, 0])
    # straps: from both sides of the rim down to the ground and away, one end with the buckle
    lie = z0 + 0.0016
    for s, reach in ((1, 0.072), (-1, 0.045)):
        for y in (-0.052, 0.046): k.sweep("#dull_black", hl.catmull([(s * (B - 0.012), y, z0 + 0.034), (s * (B - 0.004), y * 0.95, z0 + 0.010), (s * (B + 0.016), y * 0.70, lie), (s * (B + 0.036), y * 0.30, lie)], 4), [(-0.0070, -0.0007), (0.0070, -0.0007), (0.0070, 0.0007), (-0.0070, 0.0007)], up=(0, 0, 1))
        k.sweep("#dull_black", hl.catmull([(s * (B + 0.036), 0.004, lie + 0.0015), (s * (B + 0.036 + reach * 0.5), -0.012 * s, lie), (s * (B + 0.036 + reach), 0.010, lie)], 4), [(-0.0070, -0.0007), (0.0070, -0.0007), (0.0070, 0.0007), (-0.0070, 0.0007)], up=(0, 0, 1)); k.box("black", (0.030, 0.021, 0.0075), (s * (B + 0.036 + reach), 0.010, z0 + 0.0042), (0, 0, 12 * s), bev=0.0022)
    shell = k.parts[0]; k.col_of(shell, n=44); k.done(0.27, "plastic", "bike helmet")

def boot(k, side=1, fallen=False, colour="boot_green", **_):
    # child size 1: sole 20.5 cm, shaft 21 cm high. Cross sections from below: [z, front, back, half width], front = -Y
    S = [(0.0125, -0.126, 0.078, 0.0375), (0.024, -0.1265, 0.079, 0.0395), (0.040, -0.122, 0.0785, 0.0395), (0.052, -0.110, 0.078, 0.0385), (0.062, -0.090, 0.0775, 0.0375), (0.073, -0.066, 0.077, 0.0370), (0.086, -0.050, 0.0765, 0.0368), (0.104, -0.043, 0.0760, 0.0375), (0.130, -0.041, 0.0770, 0.0400), (0.170, -0.042, 0.0790, 0.0425), (0.206, -0.043, 0.0805, 0.0435), (0.208, -0.0455, 0.0830, 0.0455), (0.213, -0.0455, 0.0830, 0.0455)]
    def sec(z, a, b, w, m=28):
        cy, L = (a + b) / 2, (b - a) / 2; long = min(max((L - 0.062) / 0.040, 0), 1); out = []
        for i in range(m): c = 2 * math.pi * i / m; co, si = math.cos(c), math.sin(c); e = 1 - 0.28 * long; x = w * math.copysign(abs(co) ** e, co); y = cy + L * math.copysign(abs(si) ** e, si); f = (y - cy) / L; out.append((x * (1 - 0.16 * long * max(f, 0) - 0.10 * long * max(-f - 0.55, 0)) + side * 0.010 * long * max(-f, 0) ** 1.5, y, z))
        return out
    ins = [(0.211, -0.0415, 0.0790, 0.0415), (0.170, -0.0395, 0.0765, 0.0400), (0.120, -0.0390, 0.0740, 0.0375), (0.080, -0.0500, 0.0740, 0.0340)]
    k.loft("#" + colour, [sec(*q) for q in S] + [sec(*ins[0])], caps=False, angle=60); k.loft("dark_grey", [sec(*q) for q in ins], caps=False, angle=60); o = k.parts[-1]; bottom = sec(0.0795, -0.0505, 0.0745, 0.0342); k.extrude("dark_grey", [(x, y) for x, y, _z in bottom], 0.001, (0, 0, 0.079), bev=0)
    k.loft("#dull_grey", [sec(z, a, b, w) for z, a, b, w in ((0.0, -0.1265, 0.0795, 0.0385), (0.0015, -0.1285, 0.0815, 0.0400), (0.0125, -0.1290, 0.0820, 0.0405), (0.0140, -0.1275, 0.0805, 0.0392))])
    if fallen: lean = lambda P: P + np.stack([0.020 * side * np.clip((P[:, 2] - 0.09) / 0.12, 0, 1) ** 2, 0 * P[:, 0], 0 * P[:, 0]], 1); k.bend(lean, len(k.parts))          # the shaft gives way where it lies
    if fallen: k.pose(turned(0, 86 * side, 0))
    k.done(0.33, "rubber", "rubber boot", rest="lie" if fallen else "drop", collider="hull", heavy=True)

def sharpener(k, **_):
    """Pencil sharpener of red plastic with a steel blade, 25 mm: it was in Theo's pocket when he sat in the sand."""
    k.extrude("red", [(-0.0125, -0.0065), (0.0125, -0.0078), (0.0125, 0.0078), (-0.0125, 0.0065)], 0.0110, bev=0.0012); k.extrude("steel", [(-0.0105, -0.0040), (0.0105, -0.0040), (0.0105, 0.0040), (-0.0105, 0.0040)], 0.0007, (0, 0.0008, 0.0110), bev=0.0002); k.cyl("steel_dark", 0.0021, 0.0011, (0.001, 0.0008, 0.0117), n=10, bev=0.0003); k.cyl("black", 0.0040, 0.0006, (0.0125, 0, 0.0052), axis="x", n=12, bev=0); k.done(0.004, "plastic", "pencil sharpener", collider="box")

build = assembler({"football": football, "frisbee": frisbee, "squirt": squirt, "bubbles": bubbles, "bubble_lid": bubble_lid, "bubble_wand": bubble_wand, "squeaky": squeaky, "chewed": chewed, "helmet": helmet, "boot": boot, "sharpener": sharpener})
