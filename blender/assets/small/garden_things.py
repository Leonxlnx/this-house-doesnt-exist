"""Garden and pot plant things from the garage shelf. kind: watering_can (n 0 zinc, 1 green plastic), trowel, hand_fork, pot (r = 0.05..0.12, soil=True, fill), pot_stack (n pots in one another), saucer (r), seed_bag (bird seed, opened and rolled down), seed_packet (n 0 zinnia, 1 basil, 2 tomato; torn=True), nozzle (hose spray gun), plant_label (stuck in soil: origin at the soil)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise, np_mesh
META = {"id": "garden_things", "size": [0.38, 0.17, 0.33], "room": "garage"}

def watering_can(k, n=0, **_):
    z = n == 0; c = "zinc" if z else "green"; R, h = (0.082, 0.185) if z else (0.090, 0.170); s = k.seed
    if z: prof = [(0, 0.006), (R - 0.004, 0.006), (R - 0.0035, 0.0), (R + 0.0005, 0.0), (R + 0.0012, 0.004), (R, 0.008), (R, 0.055), (R + 0.0022, 0.057), (R + 0.0022, 0.060), (R, 0.062), (R, h - 0.024), (R + 0.0020, h - 0.022), (R + 0.0020, h - 0.019), (R, h - 0.017), (R, h - 0.002), (R + 0.0022, h), (R - 0.0012, h + 0.0014), (R - 0.0016, h - 0.004), (R - 0.0016, 0.008), (0, 0.0078)]
    else: prof = [(0, 0.004), (R * 0.86, 0.004), (R * 0.90, 0.0), (R * 0.96, 0.003), (R, 0.012), (R * 1.0, 0.060), (R * 0.90, 0.125), (R * 0.70, 0.158), (R * 0.64, h), (R * 0.665, h + 0.003), (R * 0.62, h + 0.003), (R * 0.60, h - 0.004), (R * 0.66, 0.156), (R * 0.86, 0.123), (R * 0.965, 0.060), (R * 0.965, 0.013), (0, 0.007)]
    k.lathe(c, prof, n=44, smooth=0); k.bend(lambda P: P + (np.stack([P[:, 0], P[:, 1], 0 * P[:, 0]], 1) / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-6)[:, None]) * (0.0011 * noise(P, 18, s) - (0.0045 if z else 0) * np.exp(-((np.arctan2(P[:, 1], P[:, 0]) + 1.3) / 0.22) ** 2 - ((P[:, 2] - 0.085) / 0.022) ** 2))[:, None], angle=40)          # one old dent in front
    if z: k.extrude(c, [(R * 0.985 * math.cos(a), R * 0.985 * math.sin(a)) for a in [math.radians(-82 + 164 * i / 16) for i in range(17)]], 0.0012, (0, 0, h - 0.003), bev=0)          # half cover on the spout side
    sp = [(R - 0.012, 0, 0.038), (R + 0.040, 0, 0.062), (R + 0.110, 0, 0.165), (R + 0.150, 0, 0.232)]; k.tube(c, sp, 0.0135, 14, smooth=5, scale=[1.35 - 0.60 * i / 15 for i in range(16)]); a = Matrix.Translation(sp[-1]) @ Matrix.Rotation(math.radians(48), 4, "Y"); i0 = len(k.parts)
    k.lathe("brass" if z else c, [(0, 0.030), (0.018, 0.0315), (0.029, 0.027), (0.031, 0.023), (0.0295, 0.021), (0.013, 0.002), (0.0112, -0.008), (0.0100, -0.008)], n=24); k.turn(a, i0); holes = []
    for q, m in ((0.0, 1), (0.008, 6), (0.016, 12), (0.023, 18)): holes += [(q * math.cos(2 * math.pi * j / m + q * 40), q * math.sin(2 * math.pi * j / m + q * 40)) for j in range(m)]
    i1 = len(k.parts); V, F = [], []
    for x, y in holes: b = len(V); r2 = math.hypot(x, y); zz = 0.0318 - 0.0060 * (r2 / 0.026) ** 2.4; V += [(x + 0.0010 * math.cos(t), y + 0.0010 * math.sin(t), zz) for t in (0, 1.05, 2.09, 3.14, 4.19, 5.24)]; F.append(tuple(range(b, b + 6)))
    k.keep(np_mesh("p", V, F, [(V[i][0], V[i][1]) for f in F for i in f], None, angle=60), "rubber", dens=0); k.turn(a, i1)
    if z: k.sweep(c, [(-R + 0.002, 0, 0.040), (-R - 0.045, 0, 0.060), (-R - 0.062, 0, 0.120), (-R - 0.040, 0, 0.185), (-0.030, 0, 0.262), (0.030, 0, 0.268), (0.058, 0, 0.225), (0.064, 0, h - 0.004)], hl.rounded_rect(0.0135, 0.0052, 0.0022, 3), up=(0, 1, 0), smooth=5); k.tube(c, [(R - 0.002, 0, 0.140), (R + 0.052, 0, 0.114)], 0.0028, 7)
    else: k.sweep(c, [(-R * 0.98, 0, 0.040), (-R - 0.040, 0, 0.070), (-R - 0.046, 0, 0.140), (-R - 0.014, 0, 0.200), (-0.040, 0, 0.222), (0.000, 0, 0.206), (0.030, 0, 0.176)], hl.rounded_rect(0.022, 0.015, 0.006, 3), up=(0, 1, 0), smooth=5)
    k.cup(R, h, 0.004, 8, 0, 0.008); k.col((0.190, 0.026, 0.026), (R + 0.072, 0, 0.132), (0, -48, 0)); k.col((0.050, 0.060, 0.050), (R + 0.162, 0, 0.246), (0, 48, 0)); k.col((0.016, 0.014, 0.150), (-R - 0.048, 0, 0.115)); k.done(0.72 if z else 0.34, "metal_thin" if z else "plastic", "watering can")

def _hand(k, tool, colour="green"):
    k.lathe(colour, [(0, 0), (0.0105, 0.001), (0.0140, 0.008), (0.0145, 0.028), (0.0118, 0.060), (0.0135, 0.092), (0.0120, 0.112), (0.0080, 0.120), (0, 0.121)], n=18); k.turn(Matrix.Rotation(math.radians(90), 4, "Y")); k.lathe("steel_brushed", [(0.0082, 0.112), (0.0088, 0.113), (0.0082, 0.140), (0.0055, 0.144), (0, 0.144)], n=14); k.turn(Matrix.Rotation(math.radians(90), 4, "Y"), len(k.parts) - 1)
    k.tube("steel_brushed", [(0.138, 0, 0), (0.158, 0, 0.002), (0.176, 0, -0.012), (0.196, 0, -0.018)], 0.0045, 10, smooth=4)

def trowel(k, **_):
    _hand(k, 0); nx, ny = 14, 8; V, UV = [], []
    for i in range(nx + 1):
        t = i / nx; w = 0.036 * min(1, (t * 6 + 0.12)) ** 0.6 * (1 - max(0, (t - 0.55) / 0.45) ** 2.1) ** 0.6 + 0.0006; x = 0.186 + 0.142 * t
        for j in range(ny + 1): v = (j / ny - 0.5) * 2; V.append((x, v * w, -0.022 + 0.013 * (v * v) * (1 - 0.55 * t) + 0.004 * math.sin(t * 2.4) + (0.0012 * noise(np.array([[x, v * w, 0.0]]), 30, k.seed)[0]))); UV.append((x, v * w))
    F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]; k.keep(hl.solidify(np_mesh("p", V, F, [UV[i] for f in F for i in f], None), 0.0016, 0), "zinc", dens=7.8); b = k.parts[-1]
    k.col_of(k.parts[0]); k.col_of(b); k.done(0.21, "metal", "garden trowel", rest="lie", heavy=True)

def hand_fork(k, **_):
    _hand(k, 1); r = k.r
    k.sweep("zinc", [(0.190, -0.030, -0.018), (0.192, 0, -0.018), (0.190, 0.030, -0.018)], hl.rounded_rect(0.012, 0.0045, 0.0015, 2))
    for y in (-0.0290, 0, 0.0290): b = r.uniform(-0.003, 0.003); k.tube("zinc", [(0.190, y, -0.018), (0.225, y * 1.04, -0.022), (0.275, y * 1.0 + b, -0.022 + b * 0.5), (0.322, y * 0.94 + b * 1.6, -0.008 + b)], 0.0042, 8, smooth=3, scale=[1.0 - 0.55 * (i / 9) ** 3 for i in range(10)])
    k.col_of(k.parts[0]); k.col_of(*k.parts[-4:]); k.done(0.20, "metal", "hand fork", rest="lie", heavy=True)

def _pot(k, r, z=0.0, tilt=0.0, ang=0.0, cell="terracotta"):
    """Classic flower pot, r = rim radius. The stained picture runs once round it, rim at the top of the picture."""
    h = r * 1.86; b = r * 0.67; e = r * 0.052; i0 = len(k.parts); zr = h * 0.775; w = lambda q: b + (r - e - b) * q / zr; out = [(b * 0.94, 0.0), (b, 0.0018), (w(zr * 0.35), zr * 0.35), (w(zr * 0.7), zr * 0.7), (w(zr) - 0.0004, zr - 0.0012), (r - 0.0014, zr - 0.0004), (r, zr + 0.0022), (r + 0.0006, h - 0.0030), (r - 0.0014, h)]; n = 36; V, F, UV = [], [], []
    for x, q in out: V += [(x * math.cos(2 * math.pi * j / n), x * math.sin(2 * math.pi * j / n), q) for j in range(n)]
    for i in range(len(out) - 1):
        for j in range(n): F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)); UV += [(j / n, out[i][1] / h), ((j + 1) / n, out[i][1] / h), ((j + 1) / n, out[i + 1][1] / h), (j / n, out[i + 1][1] / h)]
    k.keep(np_mesh("p", V, F, UV, None, angle=40), cell, "cover", dens=1.0); t = r * 0.085; k.lathe("terracotta_plain", [(r - 0.0014, h), (r - t, h - 0.0012), (r - t - 0.001, zr), (b - t * 0.7, 0.010), (0.0100, 0.0090), (0.0090, 0.0), (b * 0.94, 0.0)], n=28, dens=1.0); k.turn(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X"), i0); return h, b, t

def _soil(k, r, z, bump=0.006):
    n, m = 24, 6; V = [(0, 0, 0)] + [(r * i / m * math.cos(2 * math.pi * j / n), r * i / m * math.sin(2 * math.pi * j / n), 0) for i in range(1, m + 1) for j in range(n)]; V = np.array(V, float); d = np.hypot(V[:, 0], V[:, 1]) / r; V[:, 2] = z + bump * (0.35 + 0.65 * noise(V, 60, k.seed) - 0.7 * d ** 4) + bump * 0.6 * noise(V, 150, k.seed + 1); F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
    k.keep(np_mesh("p", V, F, [(V[i][0], V[i][1]) for f in F for i in f], None, angle=70), "@liv_soil", dens=0.0)

def pot(k, r=0.075, soil=False, fill=0.82, **_):
    h, b, t = _pot(k, r, ang=57 * k.seed)
    if soil: z = h * fill; q = b + (r - b) * fill - t; _soil(k, q, z); k.col((q * 1.5, q * 1.5, z), (0, 0, z / 2)); m = 2.2 * r ** 3 * 1000 * 1.25
    else: m = 0
    k.cup(r * 0.95, h, r * 0.10, 8, 0, 0.009); k.done(round(1.75e3 * r ** 3 + m, 2) + 0.05, "ceramic", "flower pot", breakable=True)

def pot_stack(k, r=0.075, n=3, **_):
    z = 0.0; rr = k.r
    for i in range(n): h, b, t = _pot(k, r * (1 - 0.012 * (i % 2)), z, 0 if i == 0 else rr.uniform(-1.6, 1.6), rr.uniform(0, 360)); z += h * 0.255 + 0.004
    k.col_of(*k.parts); k.done(0.80 * n * (r / 0.075) ** 3, "ceramic", "stack of flower pots", breakable=True)

def saucer(k, r=0.07, **_): k.lathe("terracotta_plain", [(0, 0.0), (r * 0.80, 0.0), (r * 0.84, 0.002), (r * 0.98, 0.019), (r, 0.022), (r * 0.965, 0.0225), (r * 0.93, 0.019), (r * 0.79, 0.0066), (0, 0.0060)], n=36); k.cup(r * 0.98, 0.021, 0.006, 8, 0, 0.006); k.done(round(780 * r ** 3 + 0.05, 2), "ceramic", "saucer", breakable=True)

def seed_bag(k, full=0.55, **_):
    W, D, h = 0.255, 0.115, 0.29 * full + 0.075; s = k.seed; n = 40; zs = [0.0, 0.006, 0.030, 0.07 * 1, 0.12, 0.16, 0.20, 0.235]; zs = [z for z in zs if z < h - 0.02] + [h - 0.012, h, h + 0.022]
    def ring(z):
        t = min(1.0, z / h); d = D * (0.62 if z < 0.003 else 0.90 + 0.10 * math.sin(min(1, t * 1.6) * math.pi / 2)) * (1 - max(0, (t - 0.55) / 0.45) ** 1.7 * 0.93); w = W * (0.90 if z < 0.003 else 0.955 + 0.045 * max(0, (t - 0.5) * 2)); P = np.array([(w / 2 * np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.42, d / 2 * np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.70, z) for a in [2 * math.pi * j / n for j in range(n)]]); g = np.clip(z / 0.03, 0, 1); P[:, 1] += g * d / D * (0.0050 * noise(P, 13, s) + 0.0022 * noise(P, 34, s + 1)); P[:, 0] += 0.0030 * g * noise(P, 9, s + 2); return P
    k.loft("cream", [ring(z) for z in zs], angle=70, dens=0.6); F0 = 0.30 * (h / 0.37)
    front = lambda P: np.array([[x, 0, z] for x, _y, z in P]); lo = [ring(z) for z in np.linspace(0.004, h + 0.018, 18)]; zz = np.linspace(0.004, h + 0.018, 18)
    def lay(P):          # the print follows the front of the bag
        Q = P.copy()
        for i, (x, _y, z) in enumerate(P):
            zq = min(max(z, 0.004), h + 0.018); j = int(np.clip(np.searchsorted(zz, zq) - 1, 0, 16)); f = (zq - zz[j]) / (zz[j + 1] - zz[j]); y = 0.0
            for q, wgt in ((j, 1 - f), (j + 1, f)): R = lo[q]; m = R[:, 1] <= 1e-6; o = np.argsort(R[m, 0]); y += wgt * np.interp(x, R[m, 0][o], R[m, 1][o])
            Q[i] = (x, y - 0.0012, z)
        return Q
    H = h + 0.010; k.picture("birdseed", W * 0.93, W * 0.93 * 1.435, (0, 0, 0), (0, 0, 0), 14, 18, lambda P: P + [0, 0, W * 0.93 * 1.435 / 2 + 0.004]); o = k.parts[-1]          # full print first, then cut at the fold
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, H), plane_no=(0, 0, 1), clear_outer=True); bm.to_mesh(o.data); bm.free(); k.bend(lay, angle=70)
    k.soft("cream", (W * 0.985, 0.026, 0.030), (0, -0.004, h + 0.016), (8, 0, 0), r=0.0090, step=0.03, segs=2, deform=lambda P: P + 0.0022 * noise(P, 22, s)[:, None] * [0, 1, 1])          # rolled down top
    from laundry_bits import _peg; _peg(k, 0, Matrix.Translation((W * 0.22, -0.004, h + 0.026)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "X") if False else Matrix.Translation((W * 0.22, -0.006, h + 0.046)) @ Matrix.Rotation(math.radians(90), 4, "Y")); k.done(0.25 + 4.2 * full, "paper", "bird seed", com=(0, 0, h * 0.40), friction=0.8, restitution=0.02)

def seed_packet(k, n=0, torn=False, **_):
    w, h = 0.082, 0.123; c = ("seed_zinnia", "seed_basil", "seed_tomato")[n % 3]; s = k.seed; pil = lambda P: P + np.stack([0 * P[:, 0], -(0.0026 * np.clip(1 - (P[:, 0] / w * 2) ** 4, 0, 1) * np.clip(1 - (P[:, 2] / h * 2) ** 4, 0, 1)) - 0.0006 * noise(P, 60, s), 0 * P[:, 0]], 1); k.picture(c, w, h, nx=8, ny=10, fn=pil); f = k.parts[-1]; k.picture("back_label", w, h, (0, 0.0003, 0), (0, 0, 180), nx=8, ny=10, fn=lambda P: pil(P) * [1, 0.7, 1]); k.turn(Matrix.Rotation(math.radians(-90), 4, "X")); k.done(0.012, "paper", "seed packet", collider="box")

def nozzle(k, **_):
    k.tube("green", [(0, 0, -0.060), (0, 0, -0.010), (0.012, 0, 0.026), (0.040, 0, 0.040), (0.082, 0, 0.040)], 0.0165, 14, smooth=5, scale=[1.0 - 0.10 * math.sin(i / 20 * 3.1) for i in range(21)]); k.lathe("black", [(0, 0.030), (0.020, 0.030), (0.0255, 0.026), (0.0260, 0.004), (0.0180, 0.0), (0, 0)], n=24); k.turn(Matrix.Translation((0.078, 0, 0.040)) @ Matrix.Rotation(math.radians(90), 4, "Y"), len(k.parts) - 1); k.lathe("brass", [(0.0130, 0), (0.0165, 0), (0.0165, 0.017), (0.0140, 0.019), (0.0130, 0.019), (0.0130, 0)], (0, 0, -0.077), n=20); k.sweep("black", [(0.050, 0, 0.022), (0.036, 0, 0.004), (0.030, 0, -0.030), (0.034, 0, -0.054)], hl.rounded_rect(0.014, 0.006, 0.0025, 3), up=(0, 1, 0), smooth=4)
    k.done(0.19, "plastic", "hose nozzle", rest="lie", heavy=True)

def plant_label(k, **_): k.extrude("pine_bare", [(-0.0075, -0.040), (0, -0.052), (0.0075, -0.040), (0.0075, 0.058), (0.005, 0.062), (-0.005, 0.062), (-0.0075, 0.058)], 0.0016, (0, 0.0008, 0), (90, 0, 0), bev=0.0003, segs=1, mode="fit"); k.text("rubber", ("basil", "thyme", "mint", "sage")[k.seed % 4], 0.011, (0, -0.0010, 0.030), (90, -90, 0), 0.0001); k.turn(Matrix.Rotation(math.radians(7), 4, "Y")); k.fixed("plant label")

build = assembler({"watering_can": watering_can, "trowel": trowel, "hand_fork": hand_fork, "pot": pot, "pot_stack": pot_stack, "saucer": saucer, "seed_bag": seed_bag, "seed_packet": seed_packet, "nozzle": nozzle, "plant_label": plant_label})
