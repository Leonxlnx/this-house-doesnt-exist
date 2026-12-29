"""Long handled things. They stand upright on their head (origin under the head); lean them with rot=(-9, 0, z) and the handle comes to rest at the wall behind (+Y).
kind: broom (angled plastic broom), push_broom (wooden garage broom), dustpan (with its hand brush lying in it, brush=False without), hand_brush, mop (cotton string mop, strings spread on the floor),
flat_mop (microfibre pad), all four with hung=True for a place in the rack: handle at the grip, 1.24 / 1.32 / 1.32 / 1.18 m above the origin (broom, push_broom, mop, flat_mop), rack (wall rail with grips; origin on the wall, fixed; the grips are 9 cm apart)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise
META = {"id": "brooms", "size": [0.30, 0.06, 1.38], "room": "f1_laundry"}

def _bristles(k, cell, at, w, d, h, n, spread=0.12, slant=0.0, thick=0.0016, bend=0.0, core=True):
    """Bristle head hanging down from z = 0: a dark core and many single tufts round it. slant: the tips run lower on one side; bend: they sweep to +X."""
    r = k.r; i0 = len(k.parts); f = lambda x: h + slant * (x / w)
    if core:
        S = []
        for t in (0.0, 0.35, 0.75, 0.97): S.append([(x * (1 + spread * t) + bend * t * t, y * (1 + 2.4 * spread * t), -f(x) * t) for x, y in hl.rounded_rect(w * 0.95, d * 0.86, d * 0.3, 4)])
        k.loft(cell, S, turn=False, angle=70)
    V, F, UV = [], [], []
    for i in range(n):
        e = r.random(); x = (r.random() - 0.5) * w; y = (0.5 if r.random() < 0.5 else -0.5) * d * (0.80 + 0.22 * e) if r.random() < 0.8 else (r.random() - 0.5) * d; L = f(x) * r.uniform(0.95, 1.06); a = r.uniform(0, 2.1); fx = x * spread + r.gauss(0, 0.004) + bend; fy = y * 2.4 * spread + r.gauss(0, 0.004); b = len(V)
        for t, q in ((0, 1.0), (0.55, 0.95), (1.0, 0.45)):
            for j in range(3): c = a + j * 2.094; V.append((x + fx * t ** 1.4 + thick * q * math.cos(c), y + fy * t ** 1.4 + thick * q * math.sin(c), -L * t))
        for s in range(2):
            for j in range(3): m = (j + 1) % 3; F.append((b + s * 3 + j, b + (s + 1) * 3 + j, b + (s + 1) * 3 + m, b + s * 3 + m)); UV += [(i * 0.007 + j * 0.002, s * h / 2), (i * 0.007 + j * 0.002, (s + 1) * h / 2), (i * 0.007 + j * 0.002 + 0.002, (s + 1) * h / 2), (i * 0.007 + j * 0.002 + 0.002, s * h / 2)]
    from living_common import np_mesh
    k.keep(np_mesh("p", V, F, UV, None, angle=100, normals=False), cell, dens=0.4); k.turn(Matrix.Translation(at), i0)

def _handle(k, z0, z1, cell="sky", r=0.0110, cap="black", tilt=0.0, hole=True, at=(0, 0)):
    i0 = len(k.parts); L = z1 - z0; k.lathe(cell, [(0, 0), (r, 0), (r * 1.0, L * 0.33), (r, L * 0.66), (r, L - 0.02), (0, L - 0.02)], n=14)
    k.lathe(cap, [(r * 1.0, L - 0.095), (r * 1.10, L - 0.093), (r * 1.16, L - 0.05), (r * 1.14, L - 0.012), (r * 0.80, L), (0, L + 0.001)], n=14)
    if hole: k.tube(cap, [(0.0072 * math.cos(a), 0, L + 0.0075 + 0.0095 * math.sin(a)) for a in [2 * math.pi * q / 12 for q in range(12)]], 0.0026, 6, closed=True)
    k.turn(Matrix.Translation((at[0], at[1], z0)) @ Matrix.Rotation(math.radians(tilt), 4, "X"), i0)

def _hang(hung, x, z):
    """Clamped in a grip of the rack: a loose thing on one pivot (app/src/behaviors/tumble.js), taken off by hand."""
    return {"hang": [x, 0, z]} if hung else {}

def broom(k, colour="mint", handle="grey", hung=False, **_):
    h = 0.115; z = h + 0.012; _bristles(k, "bristle_green" if colour == "mint" else "bristle_dark", (0, 0, z), 0.245, 0.034, h, 190, 0.16, 0.030, 0.0011, 0.010)
    S = []
    for t, w, d in ((0, 0.262, 0.044), (0.15, 0.266, 0.047), (0.45, 0.225, 0.045), (0.75, 0.110, 0.040), (1.0, 0.046, 0.036), (1.35, 0.036, 0.034)): S.append(hl_ring(w, d, z - 0.006 + 0.052 * t, 0.012, 0.024 * t))
    k.loft(colour, S, angle=60); _handle(k, z + 0.050, 1.36, handle, at=(0.034, 0)); k.col((0.265, 0.046, 0.060), (0, 0, z + 0.020)); k.col((0.270, 0.050, h), (0.004, 0, h / 2 + 0.002)); k.col((0.022, 0.022, 1.20), (0.034, 0, 0.77)); k.done(0.62, "plastic", "broom", com=(0.018, 0, 0.42), friction=0.6, **_hang(hung, 0.034, 1.24))

def hl_ring(w, d, z, r, cx=0.0): return [(x + cx, y, z) for x, y in hl.rounded_rect(w, d, min(r, d * 0.48), 4)]

def push_broom(k, hung=False, **_):
    h = 0.075; _bristles(k, "bristle_tan", (0, 0, h + 0.006), 0.445, 0.055, h, 300, 0.05, 0, 0.0015); k.box("pine_bare", (0.458, 0.066, 0.036), (0, 0, h + 0.022), bev=0.009, segs=3, grain="x", mode="fit"); k.lathe("zinc_screw", [(0.0125, 0), (0.0185, 0), (0.0175, 0.030), (0.0140, 0.032), (0.0125, 0)], (0, 0.004, h + 0.034), (-24, 0, 0), n=14); _handle(k, h + 0.030, 1.42, "ash", 0.0125, "red_wood", 0, False)
    k.col((0.458, 0.066, 0.036), (0, 0, h + 0.022)); k.col((0.460, 0.064, h), (0, 0, h / 2 + 0.002)); k.col((0.025, 0.025, 1.32), (0, 0, 0.78)); k.done(1.05, "wood", "push broom", com=(0, 0, 0.45), friction=0.6, **_hang(hung, 0, 1.32))

def _hand_brush(k, colour):
    k.box(colour, (0.150, 0.036, 0.018), (-0.075, 0, 0.052), bev=0.006, segs=3); S = [[(0.0 + 0.135 * t, 0.5 * w * math.cos(a), 0.054 + 0.006 * t + 0.5 * h * math.sin(a)) for a in [2 * math.pi * j / 12 for j in range(12)]] for t, w, h in ((-0.10, 0.032, 0.015), (0.10, 0.024, 0.014), (0.40, 0.028, 0.018), (0.80, 0.027, 0.018), (0.97, 0.020, 0.013), (1.0, 0.010, 0.006))]; k.loft(colour, S, angle=70); _bristles(k, "bristle_dark", (-0.075, 0, 0.046), 0.140, 0.026, 0.046, 90, 0.10, 0, 0.0011)

def hand_brush(k, colour="mint", **_): _hand_brush(k, colour); a = k.parts[0]; k.col_of(a); k.col((0.150, 0.036, 0.045), (-0.075, 0, 0.024)); k.col((0.130, 0.026, 0.017), (0.070, 0, 0.058)); k.done(0.11, "plastic", "hand brush", friction=0.6)

def dustpan(k, colour="mint", brush=True, **_):
    W, D, H = 0.290, 0.225, 0.062; t = 0.0022; V = []; nx, ny = 12, 6
    # floor rises a little to the back, side walls grow from nothing at the lip
    S = []
    for j, v in enumerate((0.0, 0.02, 0.25, 0.55, 0.85, 1.0)):
        y = (v - 0.5) * D; hh = 0.0008 + (H - 0.004) * min(1, v * 1.35) ** 0.8; z = 0.0012 + 0.010 * v; w = W * (1 - 0.10 * v); c = 0.012 * min(1, v * 6)
        o = [(-w / 2, y, z + hh), (-w / 2, y, z + c), (-w / 2 + c, y, z), (w / 2 - c, y, z), (w / 2, y, z + c), (w / 2, y, z + hh)]; i = [(w / 2 - t, y, z + hh), (w / 2 - t, y, z + c + t * 0.4), (w / 2 - c - t * 0.3, y, z + t), (-w / 2 + c + t * 0.3, y, z + t), (-w / 2 + t, y, z + c + t * 0.4), (-w / 2 + t, y, z + hh)]; S.append(o + i)
    k.loft(colour, S, angle=40); k.box(colour, (W * 0.90, t * 1.3, H), (0, D / 2, 0.010 + H / 2), (-9, 0, 0), bev=0.0008); k.box("rubber", (W * 0.985, 0.013, 0.0024), (0, -D / 2 - 0.0035, 0.0014), (3, 0, 0), bev=0.0008, segs=1)
    H1 = [[((x), D / 2 + 0.135 * tt, 0.060 + 0.010 * math.sin(tt * 3) + zz) for x, zz in hl.rounded_rect(w, h, min(w, h) * 0.45, 3)] for tt, w, h in ((-0.05, 0.090, 0.016), (0.10, 0.050, 0.017), (0.35, 0.034, 0.018), (0.80, 0.032, 0.018), (0.97, 0.026, 0.014), (1.0, 0.014, 0.008))]; k.loft(colour, H1, angle=70)
    k.col((W * 0.96, D, 0.006), (0, 0, 0.0040)); k.col((W * 0.90, 0.005, H), (0, D / 2, 0.010 + H / 2)); [k.col((0.005, D * 0.70, H * 0.85), (s * W * 0.462, D * 0.13, 0.036), (0, 0, s * 5.8)) for s in (-1, 1)]; k.col((0.036, 0.135, 0.018), (0, D / 2 + 0.068, 0.066)); k.done(0.19, "plastic", "dustpan")
    if brush: c = k.child("hand_brush", (0.030, -0.010, 0.0085), (0, 0, 168 + 10 * k.r.random()), seed=0); hand_brush(c, colour)

def mop(k, n=62, hung=False, **_):
    r = k.r; zc = 0.215
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-0.05, 0.05); sx = math.cos(a); sy = math.sin(a); R = r.uniform(0.085, 0.175); w = r.uniform(-0.5, 0.5); x0, y0 = 0.052 * sx * r.uniform(0.3, 1), 0.012 * sy; L = [(x0, y0, zc), (x0 + 0.020 * sx, y0 + 0.024 * sy, zc - 0.055), (0.62 * R * sx + 0.01 * w, 0.52 * R * sy, 0.070), (0.92 * R * sx, 0.82 * R * sy - 0.012 * w, 0.0145 + 0.014 * r.random())]; f = r.uniform(0.02, 0.075); L += [((R + f * 0.6) * sx - 0.02 * w * sy, (R + f * 0.55) * sy + 0.02 * w * sx, 0.0060), ((R + f) * sx - 0.055 * w * sy, (R + f * 0.95) * sy + 0.055 * w * sx, 0.0058)]
        k.tube("yarn", L, 0.0054, 4, smooth=2, dens=0.4)
    k.box("zinc", (0.118, 0.030, 0.034), (0, 0, zc + 0.006), bev=0.005, segs=2); k.box("zinc", (0.040, 0.034, 0.050), (0, 0, zc + 0.036), bev=0.004); k.tube("zinc_screw", [(-0.056, -0.018, zc - 0.004), (0.056, -0.018, zc - 0.004)], 0.0024, 6); k.lathe("zinc", [(0.0130, 0), (0.0165, 0), (0.0155, 0.045), (0.0130, 0.046), (0.0130, 0)], (0, 0, zc + 0.052), n=14); _handle(k, zc + 0.050, 1.42, "ash", 0.0122, "ash", 0, False)
    k.col((0.26, 0.22, 0.045), (0, 0, 0.0225)); k.col((0.14, 0.09, 0.17), (0, 0, 0.13)); k.col((0.025, 0.025, 1.20), (0, 0, 0.82)); k.done(1.15, "fabric", "mop", com=(0, 0, 0.36), friction=0.75, **_hang(hung, 0, 1.32))

def flat_mop(k, colour="grey", hung=False, lean=0.0, **_):
    """lean: degrees the handle tips to +Y in its joint while the plate stays flat on the floor; its upper end is then 1.24 * sin(lean) + 0.012 m behind the origin."""
    k.box("terry_blue", (0.300, 0.115, 0.012), (0, 0, 0.0064), bev=0.005, segs=2); k.bend(lambda P: P + np.stack([0 * P[:, 0], 0.004 * np.sin(P[:, 0] * 60) * (np.abs(P[:, 1]) > 0.045), 0 * P[:, 0]], 1)); k.box("dark_grey", (0.262, 0.092, 0.012), (0, 0, 0.0175), bev=0.004); k.box("grey", (0.075, 0.045, 0.012), (0, 0, 0.027), bev=0.004)
    k.cyl("dark_grey", 0.0105, 0.032, (0, 0, 0.040), axis="x", n=14, origin="center"); i0 = len(k.parts); a = math.radians(lean); k.box("dark_grey", (0.020, 0.018, 0.050), (0, 0, 0.066), bev=0.004); _handle(k, 0.085, 1.28, "chrome", 0.0105, "sky")
    for z in (0.48, 0.86): k.lathe("dark_grey", [(0.0105, z), (0.0128, z + 0.001), (0.0128, z + 0.030), (0.0105, z + 0.031)], n=14)
    if lean: k.turn(Matrix.Translation((0, 0, 0.040)) @ Matrix.Rotation(-a, 4, "X") @ Matrix.Translation((0, 0, -0.040)), i0)
    k.col((0.300, 0.115, 0.024), (0, 0, 0.0125)); k.col((0.022, 0.022, 1.26), (0, 0.62 * math.sin(a), 0.04 + 0.62 * math.cos(a)), (-lean, 0, 0)); k.done(0.72, "fabric", "floor mop", com=(0, 0.36 * math.sin(a), 0.04 + 0.36 * math.cos(a)), friction=0.7, **_hang(hung, 0, 1.18))

def rack(k, n=4, **_):
    w = 0.09 * n + 0.05; k.box("aged_white", (w, 0.014, 0.062), (0, -0.0071, 0), bev=0.004, segs=2)
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.09; [k.lathe("rubber", [(0, -0.013), (0.0125, -0.013), (0.0142, -0.010), (0.0142, 0.010), (0.0125, 0.013), (0, 0.013)], (x + s * 0.0215, -0.036, -0.002), (14, 0, 0), n=14) for s in (-1, 1)]; k.box("dark_grey", (0.066, 0.030, 0.010), (x, -0.026, 0.017), bev=0.003); k.ctx.fx(f"grip_{i}", {"socket": "grip"}, (x, -0.040, 0), k.root)
        if i < n - 1: k.tube("dark_grey", [(x + 0.045, -0.012, -0.020), (x + 0.045, -0.034, -0.026), (x + 0.045, -0.046, -0.014)], 0.0030, 7, smooth=3)
    k.col((w, 0.040, 0.050), (0, -0.020, 0)); k.fixed("broom rack")

build = assembler({"broom": broom, "push_broom": push_broom, "dustpan": dustpan, "hand_brush": hand_brush, "mop": mop, "flat_mop": flat_mop, "rack": rack})
