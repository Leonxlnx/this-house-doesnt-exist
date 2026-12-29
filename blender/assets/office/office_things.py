"""Loose things of a bridge engineer. kind:
bolt    M24 x 80 with its nut, galvanised, lying (paper weight). Axis along X, head at -X
sample  piece cut out of a steel girder with one bolt hole, paint on three faces, saw marks on the fresh one, tag on a wire. Lies on its largest face
badge   ID card of the county in a holder on a cord that lies in two loops
hat     white hard hat, sticker of the county on its front (-Y), chin strap hangs inside, dull from sun. Stands on its brim
mat     felt pad for keyboard and mouse, 70 x 36 cm, one corner has rolled up a little
ties    three cable ties and a wound cable that fits nothing any more (the knot of cables on the desk)"""
import numpy as np
import hl
from office_common import Kit, lay, limp, math, noise, np_mesh, prop, random, sheet_mesh
META = {"id": "office_things", "size": [0.10, 0.044, 0.042], "room": "f2_office"}

def bolt(ctx, seed):
    root = ctx.root("bolt"); k = Kit(ctx, seed); c = 0.0180; m = "zinc"                 # 36 mm across flats: lies on a flat of the head and on one of the nut
    x = -0.0480; hexa = lambda x, h, b: k.ext([(0.0180 / math.cos(math.pi / 6) * math.cos(math.pi / 3 * i), 0.0180 / math.cos(math.pi / 6) * math.sin(math.pi / 3 * i)) for i in range(6)], h, (x, 0, c), m, "yz", b); hexa(x, 0.0150, 0.0012); x += 0.0150; k.cyl(0.0120, 0.0320, (x - 0.0004, 0, c), m, "x", 0.0003, 20); x += 0.0310
    p, q = [(0.0103, 0)], 0.0; n = 16
    for i in range(n): p += [(0.0120, 0.0015 + i * 0.0030), (0.0103, 0.0030 + i * 0.0030)]
    k.lathe([(0, 0)] + p + [(0, n * 0.0030)], (x, 0, c), m, "x", 16); hexa(x + 0.0210, 0.0190, 0.0010); k.cyl(0.0140, 0.0004, (x + 0.0398, 0, c), "steel_dark", "x", 0, 20)
    o = k.done("bolt", root); lo = min(v.co.z for v in o.data.vertices); o.data.transform(hl.Matrix.Translation((0, 0, -lo))); o.data.update(); h = -lo + c
    ctx.col(root, (0.0150, 0.0360, 2 * h), (-0.0405, 0, h)); ctx.col(root, (0.0800, 0.0220, 0.0220), (0.0070, 0, h)); ctx.col(root, (0.0190, 0.0360, 2 * h), (0.0285, 0, h)); return prop(ctx, root, 0.49, "metal", "bolt")

def sample(ctx, seed):
    root = ctx.root("steel_sample"); k = Kit(ctx, seed); w, d, t = 0.124, 0.078, 0.019; hole = [(0.030 + 0.0130 * math.cos(a), 0.004 + 0.0130 * math.sin(a)) for a in [2 * math.pi * i / 28 for i in range(28)]][::-1]
    o = k.ext([(-w / 2, -d / 2 + 0.002), (w / 2 - 0.003, -d / 2), (w / 2, d / 2 - 0.001), (-w / 2 + 0.004, d / 2)], t, (0, 0, 0), "p_green", "xy", 0.0008, 1, holes=(hole,))
    lay(ctx, o, "rust", "-x"); lay(ctx, o, "steel", "x"); lay(ctx, o, "rust", "z", rect=(-0.03, -0.09, 0.10, 0.04), dot=0.98) if seed % 2 else None
    a = [(0.030, 0.0165, t + 0.0010), (0.030, 0.0300, t + 0.0024), (0.030, d / 2 + 0.0016, t + 0.0006), (0.031, d / 2 + 0.0022, 0.0100), (0.034, d / 2 + 0.010, 0.0030), (0.040, d / 2 + 0.022, 0.0016)]; k.tube(hl.catmull(a, 5), 0.0005, "steel", 6); k.print("steel_tag", 0.0700, 0.0260, (0.070, d / 2 + 0.031, 0.0006), "z", 0.0004, 0.003, "p_cream")
    k.done("sample", root); ctx.col(root, (w - 0.004, d - 0.002, t), (0, 0, t / 2)); return prop(ctx, root, 1.32, "metal", "steel sample")

def badge(ctx, seed):
    root = ctx.root("badge"); k = Kit(ctx, seed); r = k.rng; k.box((-0.0300, -0.0465, 0), (0.0300, 0.0465, 0.0022), "p_mid", 0.0010); k.print("badge", 0.054, 0.086, (0, -0.0015, 0.00215), "z", 0.0002, 0.002); k.box((-0.0085, 0.0385, 0.0010), (0.0085, 0.0480, 0.0030), "p_dark", 0.0010)
    # cord: 90 cm double strap, 14 mm wide, lies on its flat side and crosses itself twice (there it is lifted over the strap below)
    P = [(0.000, 0.050, 0.0016), (0.006, 0.075, 0.0010), (0.040, 0.118, 0.0008), (0.098, 0.128, 0.0008), (0.142, 0.092, 0.0008), (0.138, 0.040, 0.0008), (0.096, 0.012, 0.0008), (0.064, 0.036, 0.0008), (0.066, 0.086, 0.0008), (0.070, 0.128, 0.0032), (0.078, 0.166, 0.0010), (0.040, 0.196, 0.0008), (-0.020, 0.186, 0.0008), (-0.062, 0.146, 0.0008), (-0.060, 0.098, 0.0008), (-0.030, 0.072, 0.0010), (-0.004, 0.0560, 0.0032)]
    P = [(x + r.uniform(-0.004, 0.004), y + r.uniform(-0.004, 0.004), z) for x, y, z in P]; k.sweep(hl.catmull(P, 4), hl.rounded_rect(0.0140, 0.0010, 0.0004, 1), "p_blue", (0, 0, 1)); k.box((-0.0055, 0.0440, 0.0012), (0.0055, 0.0600, 0.0048), "steel", 0.0012)
    k.done("badge", root); ctx.col(root, (0.060, 0.093, 0.0030), (0, 0, 0.0015)); ctx.col(root, (0.150, 0.130, 0.0020), (0.045, 0.110, 0.0010)); return prop(ctx, root, 0.062, "plastic", "ID badge", **{"grip": {"rot": [62, 0, 0], "dist": 0.30, "right": 0.03, "up": -0.08, "upright": True}})

def hat(ctx, seed):
    """Shell 22 x 28 cm and 15 cm high with a brim 14 mm wide, 46 mm at the front."""
    root = ctx.root("hard_hat"); k = Kit(ctx, seed); N = 44; T = np.linspace(0, 2 * math.pi, N, endpoint=False); c, s = np.cos(T), np.sin(T); front = np.clip(-s, 0, 1) ** 3.0
    def ring(q, z, grow=0.0, lift=0.0): e = 2 / 2.35; return np.stack([(0.106 * q + grow) * np.sign(c) * np.abs(c) ** e, (0.134 * q + grow) * np.sign(s) * np.abs(s) ** e, np.full(N, z) + lift], 1)
    dome = [(1.0, 0.012), (0.995, 0.030), (0.982, 0.055), (0.950, 0.080), (0.890, 0.103), (0.790, 0.123), (0.640, 0.138), (0.440, 0.147), (0.220, 0.1510), (0.06, 0.1520)]
    ridge = lambda P, z: P + np.stack([0 * c, 0 * c, 0.0046 * np.exp(-(P[:, 0] / 0.0075) ** 2) * np.clip((z - 0.085) / 0.03, 0, 1) + 0.0032 * (np.exp(-((P[:, 0] - 0.036) / 0.006) ** 2) + np.exp(-((P[:, 0] + 0.036) / 0.006) ** 2)) * np.clip((z - 0.10) / 0.03, 0, 1)], 1)
    brim = lambda g, z: ring(1.0, z, 0) + np.stack([(0.014 * g) * c, (0.014 * g + 0.032 * g * front) * s, 0.006 * front * g], 1)
    R = [ring(0.955, 0.0040), brim(0.4, 0.0012), brim(0.95, 0.0), brim(1.0, 0.0016), brim(0.95, 0.0034), brim(0.35, 0.0062)] + [ridge(ring(q, z), z) for q, z in dome]
    V = np.concatenate(R); F = [[a * N + i, a * N + (i + 1) % N, (a + 1) * N + (i + 1) % N, (a + 1) * N + i] for a in range(len(R) - 1) for i in range(N)]; F.append([(len(R) - 1) * N + i for i in range(N)]); k.add(np_mesh("shell", V, F, [(0, 0)] * sum(len(f) for f in F), None, None, 50), "k_light")
    q = [(0.955, 0.0040)] + [(a - 0.028, z - 0.0035) for a, z in dome[1:]]; R = [ring(a, z) for a, z in q]; V = np.concatenate(R); F = [[a * N + i, (a + 1) * N + i, (a + 1) * N + (i + 1) % N, a * N + (i + 1) % N] for a in range(len(R) - 1) for i in range(N)]; F.append([(len(R) - 1) * N + i for i in range(N)][::-1]); k.add(np_mesh("inside", V, F, [(0, 0)] * sum(len(f) for f in F), None, None, 60), "k_grey")
    # sticker on the forehead, bent to the shell: patch of the same surface, 0.5 mm outside
    A, B = np.meshgrid(np.linspace(-0.030, 0.030, 9), np.linspace(0.045, 0.105, 9)); zq = np.array([z for _, z in dome]); qq = np.array([a for a, _ in dome]); Q = np.interp(B, zq, qq); e = 2.35; y = -0.134 * Q * np.clip(1 - np.abs(A / (0.106 * Q)) ** e, 0, 1) ** (1 / e) - 0.0007
    o = sheet_mesh("sticker", np.stack([A, y, B], 2), 1.0, None); o.data.materials.clear(); lay(ctx, k.add(o), "county", "-y", dot=-1)
    # band, crown straps and the knob at the back
    band = lambda z: [(0.088 * math.cos(a), 0.112 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]; k.sweep(band(0.030), hl.rounded_rect(0.0022, 0.026, 0.0008, 1), "p_black", (0, 0, 1), True)
    for a in (35, 145): u, v = math.cos(math.radians(a)), math.sin(math.radians(a)); k.sweep(hl.catmull([(0.086 * u, 0.110 * v, 0.040), (0.074 * u, 0.096 * v, 0.090), (0.040 * u, 0.050 * v, 0.118), (0, 0, 0.124 + 0.002 * (a > 90)), (-0.040 * u, -0.050 * v, 0.118), (-0.074 * u, -0.096 * v, 0.090), (-0.086 * u, -0.110 * v, 0.040)], 4), hl.rounded_rect(0.018, 0.0012, 0.0004, 1), "p_mid", (0, 0, 1))
    for a in (38, 142, 218, 322): u, v = math.cos(math.radians(a)), math.sin(math.radians(a)); k.bar((0.0870 * u, 0.1110 * v, 0.036), (0.1075 * u, 0.1390 * v, 0.036), 0.016, 0.0030, "p_mid", (0, 0, 1), 0.0006)          # tabs from the band into the shell
    k.cyl(0.0150, 0.0130, (0, 0.1115, 0.030), "p_black", "y", 0.002, 18); k.done("hat", root)
    for z, a, b in ((0.004, 0.232, 0.300), (0.055, 0.196, 0.250), (0.115, 0.140, 0.180)): ctx.col(root, (a * 0.90, b * 0.90, {0.004: 0.008, 0.055: 0.094, 0.115: 0.030}[z]), (0, -0.008 if z < 0.01 else 0, {0.004: 0.004, 0.055: 0.055, 0.115: 0.127}[z]))
    return prop(ctx, root, 0.39, "plastic", "hard hat")

def mat(ctx, seed):
    root = ctx.root("desk_mat"); W, D = 0.700, 0.360; X, Y = np.meshgrid(np.linspace(-W / 2, W / 2, 21), np.linspace(-D / 2, D / 2, 12)); L = limp(seed, 0.0002, 9); d = np.clip((X + Y * 0.9 - 0.462) / 0.060, 0, 1); Z = 0.0030 + L(X, Y) + 0.0070 * d ** 1.6
    o = sheet_mesh("mat", np.stack([X - 0.004 * d, Y - 0.004 * d, Z], 2), 1.0, ctx.mat("study_felt_grey"), root); hl.solidify(o, 0.0028, -1); hl.smooth(o, 50); ctx.col(root, (W - 0.004, D - 0.004, 0.0030), (0, 0, 0.0016)); return prop(ctx, root, 0.24, "fabric", "desk mat")

def ties(ctx, seed):
    root = ctx.root("cable_knot"); k = Kit(ctx, seed); r = k.rng; n = 5; P = []
    for i in range(n * 12):                                     # five loose turns around two fingers, each a little beside the last one, tied in the middle
        a = 2 * math.pi * i / 12; w = 0.052 + 0.007 * math.sin(i * 0.37 + seed); q = 0.24 + 0.76 * abs(math.cos(a)); P.append((w * math.cos(a), (0.020 + 0.004 * math.sin(i * 0.9)) * math.sin(a) * q + 0.0016 * math.sin(i * 0.52), 0.0050 + 0.0068 * (0.5 + 0.5 * math.sin(i * 0.61 + 0.4 * seed)) * (1.0 - 0.35 * abs(math.cos(a)))))
    P += [(0.070, 0.006, 0.0030), (0.092, -0.010, 0.0019), (0.108, -0.034, 0.0019)]; k.tube(hl.catmull(P, 2), 0.0018, "p_black", 6)
    k.tube([(0.004, 0.0125 * math.cos(a), 0.0085 + 0.0082 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]], 0.0012, "p_soft", 6, closed=True); k.box((0.103, -0.054, 0), (0.1155, -0.032, 0.0062), "p_black", 0.0016, rot=(0, 0, 24)); k.box((0.1112, -0.0640, 0.0010), (0.1192, -0.0530, 0.0052), "steel", 0.0006, 1, rot=(0, 0, 24))
    o = k.done("knot", root); lo = min(v.co.z for v in o.data.vertices); o.data.transform(hl.Matrix.Translation((0, 0, -lo))); o.data.update(); ctx.col(root, (0.110, 0.044, 0.014), (0, 0, 0.007)); ctx.col(root, (0.016, 0.034, 0.006), (0.110, -0.045, 0.003)); return prop(ctx, root, 0.045, "plastic", "old cable")

def build(ctx, seed=0, kind="bolt"): return {"bolt": bolt, "sample": sample, "badge": badge, "hat": hat, "mat": mat, "ties": ties}[kind](ctx, seed)
