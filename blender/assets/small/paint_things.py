"""Left over from painting the living room (sage green). kind:
can (one gallon; open=True: lid off and lying beside it, level 0..1), can_small (quart), brush (used=True: stiff with old paint), roller (used), tray, stir_stick (dipped end)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise, np_mesh, loft, ring_xy
META = {"id": "paint_things", "size": [0.17, 0.17, 0.195], "room": "garage"}

def _drip(k, r, a, z1, z0, w=0.007, cell="sage"):
    """A run of paint down the side of a can: thin above, a thick bead at the lower end."""
    S = []; n = 7
    for i in range(n):
        t = i / (n - 1); z = z1 + (z0 - z1) * t; b = 0.75 + 0.25 * math.cos(t * 3.0) + (0.45 * max(0, t - 0.72) / 0.28 if t > 0.72 else 0); e = w * b * (0.25 if i == n - 1 else 1) / 2; h = (0.0005 + 0.0011 * max(0, (t - 0.55) / 0.45) ** 1.5) * (0.2 if i == n - 1 else 1); da = a + 0.02 * math.sin(t * 4 + a * 7)
        S.append([((r + q * h - 0.0002) * math.sin(da + p * e / r), -(r + q * h - 0.0002) * math.cos(da + p * e / r), z) for p, q in ((-1, 0), (-0.7, 0.75), (0, 1.0), (0.7, 0.75), (1, 0), (0, -0.2))])
    k.loft(cell, S, dens=0)

def _lid(k, r, z=0.0, cell="steel", below="sage"):
    k.lathe(cell, [(0, z + 0.0002), (r - 0.013, z + 0.0002), (r - 0.0110, z + 0.0008), (r - 0.0100, z + 0.0058), (r - 0.0050, z + 0.0058), (r - 0.0035, z + 0.0040), (r - 0.0022, z + 0.0050), (r - 0.0030, z + 0.0068), (r - 0.0105, z + 0.0070), (r - 0.0125, z + 0.0018), (r - 0.016, z + 0.0012), (0, z + 0.0012)], n=40)
    if below: k.cyl(below, r - 0.0135, 0.0003, (0, 0, z - 0.0002), n=28, bev=0)

def _can(k, r, h, scale=1.0, open=False, level=0.55, label=True, drips=6):
    n = 40; t = 0.0005; rim = 0.0095
    k.lathe("steel", [(0, 0.0035), (r - 0.006, 0.0030), (r - 0.0035, 0.0), (r - 0.0010, 0.0), (r + 0.0006, 0.0014), (r + 0.0004, 0.0036), (r, 0.0050), (r, h - 0.0060), (r + 0.0010, h - 0.0045), (r + 0.0014, h - 0.0020), (r + 0.0008, h), (r - 0.0008, h + 0.0002), (r - 0.0016, h - 0.0010), (r - 0.0020, h - 0.0052), (r - rim + 0.0010, h - 0.0056), (r - rim, h - 0.0045), (r - rim - 0.0006, h - 0.0070), (r - rim + 0.0060, h - 0.0090), (r - 0.0010, h - 0.0105), (r - 0.0010, 0.0045), (0, 0.0045)], n=n)
    if label: k.wrap("paint_wrap", r + 0.00035, h - 0.024, (0, 0, 0.0115), -200, 160, 48, 1)
    z = 0.0045 + (h - 0.030) * level
    if open:
        k.lathe("sage", [(0, z), (r - 0.012, z), (r - 0.0030, z + 0.0010), (r - 0.00115, z + 0.0040), (r - 0.0012, h - 0.030 + 0.0), (r - 0.0014, h - 0.030)], n=n, dens=0); k.wrap("sage", r - rim + 0.0003, 0.004, (0, 0, h - 0.0085), 20, 150, 14)
        k.bend(lambda P: P)
    else: _lid(k, r - 0.0000, h - 0.0062, below=None)
    R = k.r
    for i in range(drips): a = math.radians(R.uniform(-34, 40) if i else 4.0); _drip(k, r + 0.0006, a, h - 0.0005, h - (R.uniform(0.018, 0.060) if i else 0.098) * scale, R.uniform(0.0045, 0.0085))
    k.sweep("sage", [((r - 0.0022) * math.sin(a), -(r - 0.0022) * math.cos(a), h - 0.0006) for a in [math.radians(-38 + i * 7) for i in range(12)]], hl.circle(0.0030, 6, 0.0012), scale=[0.3] + [1.0 + 0.3 * math.sin(i * 2.1) for i in range(10)] + [0.3], dens=0)
    b = r + 0.0040; zb = h * 0.80                                                                      # ears and wire handle, hanging down at the back or lying on the rim
    for s in (-1, 1): k.cyl("steel", 0.0085, 0.0050, (s * (r - 0.0006), 0, zb), (0, 0, 0 if s > 0 else 180), axis="x", n=14, bev=0.0015)
    lean = -58 - 10 * R.random(); W = []
    for i in range(17): a = math.pi * i / 16; W.append((b * math.cos(a), 0, (h * 0.42 + 0.030) * math.sin(a) ** 0.8))
    M = Matrix.Translation((0, 0, zb)) @ Matrix.Rotation(math.radians(lean), 4, "X"); i0 = len(k.parts); k.tube("steel", W, 0.0017, 6); top = max(p[2] for p in W); k.cyl("white" if False else "black", 0.0056, 0.075, (0, 0, top), axis="x", n=10, origin="center", bev=0.0012); k.turn(M, i0); return z

def can(k, open=False, level=0.55, r=0.0825, h=0.190, m=(0.42, 4.6), name="paint can", drips=6, **_):
    _can(k, r, h, r / 0.0825, open, level, drips=drips)
    if not open: k.col((r * 1.72, r * 1.72, h), (0, 0, h / 2)); k.col((r * 1.72, r * 1.72, h), (0, 0, h / 2), (0, 0, 45)); return k.done(m[0] + m[1] * level, "metal_thin", name)
    k.cup(r, h, 0.004, 8, 0, 0.004 + (h - 0.030) * level); k.done(m[0] + m[1] * level, "metal_thin", name)
    c = k.child("lid", (r * 1.95, -r * 0.75, 0), (0, 0, 40)); _lid(c, r - 0.0, 0.0); c.turn(Matrix.Rotation(math.pi, 4, "X")); c.done(0.07, "metal_thin", "paint can lid", collider="cylinder")

def brush(k, used=True, w=0.063, **_):
    S = []; hl_ = 0.150
    for i in range(15): t = i / 14; x = 0.058 + hl_ * t; ww = w * 0.92 * (1 - t * 3.2) + 0.030 if t < 0.14 else 0.030 - 0.010 * math.sin(min(1, (t - 0.14) / 0.45) * math.pi / 2) + 0.012 * max(0, t - 0.55) / 0.45 * (1 if i < 14 else 0.55); th = 0.0135 + 0.003 * math.sin(t * 5) - (0.006 if i == 14 else 0); S.append([(x, y, z) for y, z in hl.rounded_rect(max(ww, 0.016), th, th * 0.42, 3)])
    k.loft("ash", S, mode="fit", angle=60); k.sweep("steel", [(0.012, 0, 0), (0.066, 0, 0)], [(-z, y) for y, z in hl.rounded_rect(w, 0.0165, 0.0045, 4)], up=(0, 1, 0)); [k.cyl("brass", 0.0013, 0.0174, (0.044, s * w * 0.32, -0.0087), n=8, bev=0.0003) for s in (-1, 0, 1)]
    q = k.seed; tip = []
    for i, x in enumerate((0.016, 0.0, -0.022, -0.042, -0.054)):
        f = [1.0, 1.02, 1.05 if not used else 1.10, 1.05 if not used else 1.13, 1.02 if not used else 1.08][i]; h = [0.0155, 0.0155, 0.0150, 0.0110, 0.0035][i] * (1.25 if used and i > 1 else 1); tip.append([(x - 0.010 * (y / w) * (i / 4), y * f, z) for y, z in hl.rounded_rect(w * 0.955, h, min(h * 0.45, 0.004), 3)])
    k.loft("bristle_tan", tip, turn=True, angle=60); r = k.r
    for i in range(18 if used else 14): y = r.uniform(-0.48, 0.48) * w; k.tube("bristle_tan" if i % 2 else "sage", [(-0.036, y, r.uniform(-0.002, 0.002)), (-0.053 - 0.010 * (y / w), y * 1.08, r.uniform(-0.0015, 0.0015)), (-0.058 - r.uniform(0, 0.007) - 0.010 * (y / w), y * (1.12 + r.uniform(-0.05, 0.08)), r.uniform(-0.003, 0.003))], 0.00055, 3, dens=0)
    if used:          # dried paint on the bristles and up to the ferrule
        co = [[(x, y * 1.012, z * 1.05) for x, y, z in s] for s in tip[1:4]]; k.loft("sage", co, caps=False, angle=60, dens=0); k.bend(lambda P: P + 0.0007 * noise(P, 130, q)[:, None] * [1, 0.4, 1]); [_blob(k, (r.uniform(0.012, 0.080), r.uniform(-0.4, 0.4) * w, 0.0082), r.uniform(0.002, 0.006)) for _i in range(5)]
    k.col((0.075, w * 0.98, 0.016), (-0.020, 0, 0)); k.col((0.055, w, 0.0165), (0.039, 0, 0)); k.col((0.135, 0.026, 0.015), (0.140, 0, 0)); k.done(0.105, "wood", "paint brush", rest="lie", heavy=True)

def _blob(k, at, r, cell="sage"): k.lathe(cell, [(0, 0.0005 + r * 0.10), (r * 0.6, 0.0004 + r * 0.08), (r, -0.0004), (0, -0.0004)], at, (0, 0, 57 * k._n), n=9, dens=0); k.bend(lambda P: np.array(at) + (P - np.array(at)) * [1.25, 0.85, 1])

def roller(k, used=True, w=0.230, **_):
    R = 0.0235; k.cyl("sage" if used else "cream", R, w, (0, -w / 2, 0), (180, 0, 0), axis="y", n=26, bev=0.003); k.bend(lambda P: P * (1 + 0.035 * noise(P, 180, k.seed)[:, None] * [1, 0, 1]))
    for s in (-1, 1): k.lathe("white", [(0, s * (w / 2 + 0.0012)), (R - 0.006, s * (w / 2 + 0.0012)), (R - 0.005, s * (w / 2 - 0.002)), (0, s * (w / 2 - 0.002))], (0, 0, 0), axis="y", n=18)
    k.tube("steel", [(0, -w / 2 + 0.01, 0), (0, w / 2 + 0.020, 0), (0.055, w / 2 + 0.020, 0), (0.095, 0.0, 0), (0.150, 0, 0)], 0.0033, 8, fillet=0.018); L = 0.115; S = [[(0.146 + L * t, 0.0135 * q * math.cos(a), 0.0115 * q * math.sin(a)) for a in [2 * math.pi * j / 14 for j in range(14)]] for t, q in ((0, 0.55), (0.03, 0.80), (0.15, 0.95), (0.35, 1.0), (0.55, 0.92), (0.75, 1.02), (0.95, 1.08), (1.0, 0.85))]; k.loft("green" if False else "blue", S, angle=60)
    k.col_of(k.parts[0]); k.col_of(k.parts[-1]); k.col((0.10, 0.008, 0.008), (0.05, w / 2 + 0.02 - 0.055, 0), (0, 0, -40)); k.done(0.42, "foam", "paint roller", rest="lie", heavy=True, friction=0.6)

def tray(k, used=True, **_):
    W, D, H = 0.285, 0.390, 0.072; t = 0.0010; nx, ny = 10, 14; P = []
    f = lambda v: 0.004 + (0 if v < 0.36 else (v - 0.36) / 0.64) ** 0.9 * 0.044                        # well in front, ramp behind
    prof = [(-W / 2 - 0.008, H - 0.002), (-W / 2 - 0.006, H), (-W / 2, H), (-W / 2 + 0.012, None), (0, None), (W / 2 - 0.012, None), (W / 2, H), (W / 2 + 0.006, H), (W / 2 + 0.008, H - 0.002)]; V, F, UV = [], [], []; m = len(prof)
    vs = [0.0, 0.004, 0.04, 0.10, 0.20, 0.30, 0.36, 0.42, 0.52, 0.64, 0.76, 0.88, 0.96, 0.996, 1.0]
    for v in vs:
        for x, z in prof: e = v in (0.0, 1.0); V.append((x * (1.0), (v - 0.5) * D, H if e or z is not None else f(v) if 0.004 < v < 0.996 else f(v) + 0.004))
    for j in range(len(vs) - 1):
        for i in range(m - 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * m + a for a, b in q]); UV += [(V[b * m + a][0] + V[b * m + a][2] * (1 if a > 4 else -1), V[b * m + a][1]) for a, b in q]
    o = np_mesh("p", V, F, UV, None, angle=40); o = hl.solidify(o, t); hl.smooth(o, 40); k.keep(o, "steel")
    for i in range(9): v = 0.48 + i * 0.052; k.box("steel", (W * 0.66, 0.0040, 0.0022), (0, (v - 0.5) * D, f(v) + 0.0009), (0, 0, 0), bev=0.0009, segs=1)
    if used:
        N = 12; G = []; Fa = []; U = []
        for j in range(N + 1):
            for i in range(N + 1): v = 0.02 + 0.66 * j / N; x = (i / N - 0.5) * (W - 0.030); G.append((x, (v - 0.5) * D + 0.030 * (j == N) * math.sin(i * 1.3 + k.seed) * 0.6, f(v) + 0.0006 + 0.0016 * (v < 0.36) + 0.0016 * (0.6 if j == N else 1) * abs(math.sin(i * 0.9 + j * 0.7))))
        for j in range(N):
            for i in range(N): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; Fa.append([b * (N + 1) + a for a, b in q]); U += [(G[b * (N + 1) + a][0], G[b * (N + 1) + a][1]) for a, b in q]
        k.keep(np_mesh("p", G, Fa, U, None), "sage", dens=0)
    for s in (-1, 1): k.box("steel", (0.022, 0.0030, 0.046), (s * 0.105, D / 2 - 0.022, 0.023), bev=0.001)
    k.box("steel", (0.23, 0.0030, 0.008), (0, D / 2 - 0.022, 0.004), bev=0.001); k.tub(W, D, H * 0.95, 0.004, 0.006); k.col((W * 0.95, D * 0.66, 0.006), (0, D * 0.17, 0.026), (9.8, 0, 0)); k.done(0.38, "metal_thin", "paint tray")

def stir_stick(k, used=True, **_):
    L, w, t = 0.300, 0.026, 0.0048; o = hl.rounded_rect(L, w, 0.009, 4); o = [(x, y * (0.80 if x > 0.06 and x < 0.13 else 1)) for x, y in o]; k.extrude("pine_bare", hl.rounded_rect(L, w, 0.010, 5), t, bev=0.0006, mode="fit", turn=True)
    if used: k.extrude("sage", [(x * 1.004 - (0.0 if x < -0.05 else 0), y * 1.02) for x, y in hl.rounded_rect(L * 0.42, w, 0.010, 5)], t + 0.0008, (-L * 0.291, 0, -0.0004), bev=0.0006, dens=0); k.bend(lambda P: np.where((P[:, :1] > -0.08), P + np.stack([0.012 * np.sin(P[:, 1] * 330 + k.seed), 0 * P[:, 0], 0 * P[:, 0]], 1), P))
    k.done(0.022, "wood", "stir stick", collider="box")

build = assembler({"can": can, "can_small": lambda k, **p: can(k, **{"r": 0.054, "h": 0.123, "m": (0.13, 1.3), "name": "small paint can", "drips": 4, **p}), "brush": brush, "roller": roller, "tray": tray, "stir_stick": stir_stick})
