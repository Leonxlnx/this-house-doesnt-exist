"""Bathroom drawer and vanity things, used ones. kind: toothpaste (pressed tube), toothpaste_box, toothbrush (n colour), razor (n), shave (foam can), deodorant, floss, hairspray, swabs (open box), pads (bag of cotton rounds, lies), pads_stand, soap_box,
toilet_roll, comb (n), pins (bobby pins, a spread of 7 as one thing), elastics (hair elastics, 5), clipper (nails), tweezers, dryer (hair dryer with its cord wound round), lens_case, lotion (pump bottle, n), razor_heads."""
import math
import numpy as np
import hl
from inside_parts import assembler
META = {"id": "inside_bath", "size": [0.18, 0.05, 0.036], "room": "f2_primary_bath"}
COL = ["blue", "$coral", "green", "$lilac", "white", "mint"]

def toothpaste(k, n=0, **_):
    L = 0.152; S = []; T = [i / 10 for i in range(11)]; hb = lambda t: (0.0170 * (1 - t) ** 0.6 + 0.0008) * (1 - 0.45 * np.exp(-((t - 0.62) / 0.24) ** 2)); ha = lambda t: 0.0175 + 0.0065 * t; lift = lambda t: 0.0050 * t ** 3
    for t in T: S.append([(-0.056 + L * t, float(ha(t)) * math.cos(q), float(hb(t)) * math.sin(q) + float(lift(t))) for q in [2 * math.pi * j / 14 for j in range(14)]])
    k.loft("white", S, angle=60)
    def fn(P): P = P.copy(); t = np.clip((P[:, 0] + 0.014 + 0.056) / L, 0, 1); P[:, 1] = -(hb(t) * np.sqrt(np.clip(1 - (P[:, 2] / ha(t)) ** 2, 0, 1)) + lift(t) + 0.0004); return P
    k.picture("$toothpaste", 0.128, 0.0330, (0.014, 0, 0), (-90, 0, 0), 14, 6, fn); k.lathe("white", [(0, 0.0), (0.0105, 0.0), (0.0125, 0.003), (0.0145, 0.018), (0.0150, 0.0215), (0, 0.0215)], (-0.0780, 0, 0), axis="x", n=16); k.middle(); k.done(0.090, "plastic", "toothpaste", rest="lie")

def toothpaste_box(k, **_):
    w, d, h = 0.178, 0.050, 0.036; k.box("$paper", (w, d, h), (0, 0, h / 2), bev=0.0007, segs=1); k.picture("$toothpaste", w - 0.0016, d - 0.0016, (0, 0, h + 0.00025), (-90, 0, 0)); k.picture("$toothpaste", w - 0.0016, h - 0.0016, (0, -d / 2 - 0.00025, h / 2)); k.col((w, d, h), (0, 0, h / 2)); k.done(0.150, "cardboard", "toothpaste")

def toothbrush(k, n=0, **_):
    c = COL[n % 6]; r = 0.0062; P = [(-0.095, 0.0060, 0.0060), (-0.090, 0.0105, 0.0095), (-0.030, 0.0125, 0.0115), (0.005, 0.0110, 0.0090), (0.035, 0.0060, 0.0056), (0.062, 0.0056, 0.0050), (0.069, 0.0115, 0.0050), (0.090, 0.0125, 0.0050), (0.095, 0.0070, 0.0040)]
    k.loft(c, [[(x, y, r + z) for x, z in hl.rounded_rect(w, t, t * 0.45, 1)] for y, w, t in P]); k.box("white", (0.0100, 0.0250, 0.0100), (0, 0.0800, r + 0.0070), bev=0.0014, segs=1); k.box(COL[(n + 1) % 6], (0.0102, 0.0060, 0.0102), (0, 0.0885, r + 0.0071), bev=0.0010, segs=1); k.box("rubber", (0.0060, 0.0500, 0.0010), (0, -0.045, r + 0.0056), bev=0.0004, segs=1); k.done(0.016, "plastic", "toothbrush", collider="hull")

def razor(k, n=0, **_):
    c = ["$navy", "$coral", "$paper"][n % 3]; P = [(-0.068, 0.0080, 0.0070, 0.0040), (-0.064, 0.0120, 0.0105, 0.0056), (-0.020, 0.0130, 0.0120, 0.0068), (0.020, 0.0100, 0.0090, 0.0100), (0.048, 0.0080, 0.0060, 0.0170), (0.056, 0.0140, 0.0040, 0.0190)]
    k.loft(c, [[(x, y, m + z) for x, z in hl.rounded_rect(w, t, t * 0.42, 1)] for y, w, t, m in P]); k.box("dark_grey", (0.0420, 0.0110, 0.0060), (0, 0.0600, 0.0160), (38, 0, 0), bev=0.0010, segs=1)
    for i in range(3): k.box("chrome", (0.0360, 0.0008, 0.0008), (0, 0.0610 + i * 0.0024, 0.0125 + i * 0.0019), (38, 0, 0), bev=0, segs=1)
    k.box("mint", (0.0400, 0.0024, 0.0010), (0, 0.0672, 0.0184), (38, 0, 0), bev=0, segs=1); k.box("rubber", (0.0076, 0.0480, 0.0010), (0, -0.036, 0.0128), (1, 0, 0), bev=0.0003, segs=1); k.done(0.021, "plastic", "razor", collider="hull", rest="lie", com=(0, 0.005, 0.0110))

def can(k, cell, r, h, cap, ch, mass, name, a0=-120):
    """Spray can: rolled bottom, printed body, shoulder, cap."""
    k.lathe("steel", [(0, 0.0035), (r - 0.004, 0.0030), (r - 0.0020, 0.0), (r + 0.0006, 0.0010), (r + 0.0006, 0.0034), (r, 0.0044), (r, h - 0.010), (r + 0.0005, h - 0.0086), (r - 0.0030, h - 0.0030), (r - 0.0080, h), (0, h)], n=22, dens=1.0); k.wrap(cell, r + 0.0002, h - 0.0152, (0, 0, 0.0048), a0, a0 + 360, 22)
    k.lathe(cap, [(r - 0.0046, h - 0.0036), (r - 0.0034, h - 0.0026), (r - 0.0040, h + ch - 0.0020), (r - 0.0060, h + ch), (0, h + ch)], n=22); k.col((2 * r, 2 * r, h + ch), (0, 0, (h + ch) / 2), kind="cylinder"); k.done(mass, "metal_thin", name, heavy=True, com=(0, 0, h * 0.40))
def shave(k, **_): can(k, "$shave", 0.0262, 0.120, "black", 0.034, 0.235, "shaving foam")
def hairspray(k, **_): can(k, "$hairspray", 0.0255, 0.158, "$gold", 0.042, 0.210, "hairspray")

def deodorant(k, **_):
    e = lambda q, z: [(0.0305 * q * math.cos(a), 0.0165 * q * math.sin(a), z) for a in [2 * math.pi * i / 22 for i in range(22)]]; k.loft("white", [e(0.96, 0), e(1, 0.002), e(1, 0.090), e(0.97, 0.0905)]); k.loft("green", [e(1.0, 0.0915), e(1.0, 0.126), e(0.93, 0.134), e(0.70, 0.139)]); k.cyl("green", 0.0100, 0.0050, (0, 0, -0.0045), n=12)
    P, F, UV = [], [], []; m = 22
    for j in (0, 1):
        for i in range(m + 1): a = math.radians(-120 + 360 * i / m); P.append((0.0307 * math.sin(a), -0.0167 * math.cos(a), 0.004 + 0.082 * j))
    for i in range(m): F.append([i, i + 1, i + m + 2, i + m + 1]); UV += [(i / m, 0), ((i + 1) / m, 0), ((i + 1) / m, 1), (i / m, 1)]
    from living_common import np_mesh
    k.keep(np_mesh("p", np.array(P), F, UV, None), "$deodorant", "cover", dens=0.0); k.col((0.058, 0.031, 0.143), (0, 0, 0.0670)); k.done(0.098, "plastic", "deodorant")

def floss(k, n=0, **_):
    k.box(["white", "mint"][n % 2], (0.0440, 0.0490, 0.0165), (0, 0, 0.00825), bev=0.0042, segs=2); k.box(["mint", "white"][n % 2], (0.0300, 0.0200, 0.0006), (0, -0.006, 0.0167), bev=0, segs=1); k.box("chrome", (0.0080, 0.0050, 0.0010), (0, 0.0170, 0.0168), bev=0.0002, segs=1); k.tube("white", [(0, 0.0190, 0.0172), (0.004, 0.0215, 0.0160), (0.007, 0.0250, 0.0100)], 0.0005, n=4); k.done(0.020, "plastic", "dental floss", collider="hull")

def swabs(k, **_):
    w, d, h = 0.084, 0.042, 0.068
    for s in (-1, 1): k.box("$paper", (0.0008, d, h), (s * w / 2, 0, h / 2), bev=0, segs=1); k.box("$paper", (w, 0.0008, h), (0, s * d / 2, h / 2), bev=0, segs=1); k.picture("$swabs", w - 0.001, h - 0.001, (0, s * (d / 2 + 0.0007), h / 2), (0, 0, 0 if s < 0 else 180))
    k.box("$paper", (w, d, 0.0010), (0, 0, 0.0005), bev=0, segs=1); k.box("$cotton", (w - 0.004, d - 0.006, 0.0500), (0, 0, 0.0262), bev=0.003, segs=1)
    for i in range(12): x, y = -0.034 + 0.0062 * i, (0.010 if i % 3 == 0 else -0.004 if i % 3 == 1 else -0.013) + k.r.uniform(-1, 1) * 0.002; z = 0.0560 + k.r.random() * 0.006; k.cyl("$cotton", 0.0026, 0.0100, (x, y, z - 0.005), (k.r.uniform(-9, 9), k.r.uniform(-9, 9), 0), n=6, bev=0.0010)
    k.col((w, d, h), (0, 0, h / 2)); k.done(0.055, "cardboard", "cotton swabs")

def pads(k, stand=False, **_):
    r = 0.0285; m = 9; L = 0.0150 * m
    for i in range(m): k.cyl("$cotton", r * (1 - 0.02 * k.r.random()), 0.0142, (k.r.uniform(-1, 1) * 0.0012, k.r.uniform(-1, 1) * 0.0012, 0.0010 + 0.0150 * i), n=18, bev=0.0030)
    k.lathe("@dt_film", [(0.0, 0.0002), (r, 0.0004), (r + 0.0012, 0.004), (r + 0.0012, L), (r - 0.004, L + 0.006), (0.0100, L + 0.012), (0.0170, L + 0.024), (0.0164, L + 0.0241), (0.0094, L + 0.0122), (0.0, L + 0.0110)], n=20, dens=0.0); k.wrap("$pads", r + 0.0016, 0.112, (0, 0, 0.012), -90, 90, 12)
    if not stand: k.lay_down(90); k.turn(hl.Matrix.Rotation(math.radians(k.r.uniform(-20, 20)), 4, "Y"))
    k.middle(); k.done(0.045, "paper", "cotton rounds", collider="hull")

def soap_box(k, n=0, **_): w, d, h = 0.095, 0.060, 0.060; k.carton("$soap", w, d, h, "$paper", top="$soap", dent=0.002); k.col((w, d, h), (0, 0, h / 2)); k.done(0.235, "cardboard", "bar soap")

def toilet_roll(k, **_):
    r, q, h = 0.0560, 0.0205, 0.100; k.lathe("$cotton", [(q + 0.0008, 0.0006), (r - 0.003, 0.0), (r, 0.0018), (r + 0.0004, h / 2), (r, h - 0.0018), (r - 0.003, h), (q + 0.0008, h - 0.0006)], n=28, dens=0.12); k.lathe("$tan", [(q, 0.0004), (q + 0.0009, 0.0004), (q + 0.0009, h - 0.0004), (q, h - 0.0004), (q, 0.0004)], n=18, dens=0.3)
    a0 = math.radians(k.r.uniform(-50, 50)); k.box("$cotton", (0.0010, 0.030, h - 0.002), ((r + 0.0016) * math.sin(a0), -(r + 0.0016) * math.cos(a0), h / 2), (0, 0, math.degrees(a0) + 84), bev=0, segs=1)
    for i in range(8): a = math.radians(45 * i); t = r - q; k.col((t, 2 * r * math.tan(math.pi / 8) * 0.98, h), ((q + t / 2) * math.cos(a), (q + t / 2) * math.sin(a), h / 2), (0, 0, 45 * i))
    k.done(0.115, "paper", "toilet paper")

def comb(k, n=0, **_):
    c = ["black", "$tan", "sky"][n % 3]; L = 0.178; k.box(c, (0.0110, L, 0.0042), (-0.0145, 0, 0.0021), bev=0.0012, segs=1); m = 34
    for i in range(m): y = -L / 2 + 0.0055 + i * (L - 0.011) / (m - 1); e = 0.0016 if i < m * 0.55 else 0.0030; k.box(c, (0.0290, e, 0.0024), (0.0050, y, 0.0021), bev=0, segs=1) if i % 2 == 0 or e < 0.002 else None
    for s in (-1, 1): k.box(c, (0.0400, 0.0055, 0.0040), (0, s * (L / 2 - 0.0027), 0.0021), bev=0.0010, segs=1)
    k.col((0.040, L, 0.0042), (0, 0, 0.0021)); k.done(0.014, "plastic", "comb")

def pins(k, **_):
    r = k.r; G = [(-0.030, -0.020), (0.004, -0.026), (0.030, -0.012), (-0.022, 0.006), (0.010, 0.004), (-0.004, 0.026), (0.030, 0.022)]
    for i, (x, y) in enumerate(G):
        a = r.uniform(0, 6.28); c, s = math.cos(a), math.sin(a); z = 0.0008; o = r.uniform(0.0016, 0.0042); q = [(-0.024, 0.0), (0.018, 0.0), (0.024, 0.0012), (0.018, 0.0024 + o * 0.2), (-0.004, 0.0016 + o * 0.3), (-0.018, 0.0024 + o)]; k.tube(["black", "black", "$gold"][i % 3 if i % 2 else 0], [(x + u * c - v * s, y + u * s + v * c, z + (0.0009 if j > 2 else 0)) for j, (u, v) in enumerate(q)], 0.0007, n=4)
    k.middle(); k.slim(0.080, 0.070, 0.0024); k.done(0.005, "metal_thin", "hair pins")

def elastics(k, **_):
    r = k.r; C = ["black", "$coral", "$navy", "$lilac", "black"]
    for i, (x, y) in enumerate(((-0.024, -0.018), (0.020, -0.022), (-0.004, 0.022), (0.028, 0.018), (-0.030, 0.020))): R = 0.0135 + 0.004 * r.random(); e = r.uniform(0.7, 1.0); w = r.uniform(0, 3); k.tube(C[i], [(x + R * math.cos(t) * math.cos(w) - R * e * math.sin(t) * math.sin(w), y + R * math.cos(t) * math.sin(w) + R * e * math.sin(t) * math.cos(w), 0.0018 + (0.0012 if i == 4 else 0) + 0.0003 * math.sin(3 * t)) for t in [2 * math.pi * j / 14 for j in range(14)]], 0.0014, n=5, closed=True)
    k.middle(); k.slim(0.084, 0.080, 0.0032); k.done(0.005, "fabric", "hair elastics")

def clipper(k, **_):
    for z, t in ((0.0030, -1.5), (0.0062, 1.5)): k.box("chrome", (0.0130, 0.0560, 0.0016), (0, 0, z), (t, 0, 0), bev=0.0004, segs=1)
    k.box("chrome", (0.0105, 0.0520, 0.0014), (0, -0.002, 0.0112), (-5, 0, 0), bev=0.0005, segs=1); k.cyl("steel_dark", 0.0018, 0.0120, (0, 0.0190, 0.0010), n=8, bev=0.0003); k.done(0.034, "metal", "nail clippers", collider="hull")

def tweezers(k, n=0, **_):
    c = ["chrome", "$coral"][n % 2]
    for s in (-1, 1): k.loft(c, [[(s * x + a, y, 0.0042 + b) for a, b in hl.rounded_rect(0.0010, w, 0.0003, 1)] for y, x, w in ((-0.046, 0.0006, 0.0070), (-0.034, 0.0034, 0.0078), (0.0, 0.0050, 0.0080), (0.030, 0.0038, 0.0060), (0.0455, 0.0018, 0.0026))])
    k.done(0.016, "metal", "tweezers", collider="hull")

def dryer(k, n=0, **_):
    c = ["black", "$coral"][n % 2]; k.lathe(c, [(0, 0.0), (0.0220, 0.0010), (0.0360, 0.012), (0.0400, 0.034), (0.0385, 0.070), (0.0300, 0.112), (0.0260, 0.140), (0.0255, 0.172), (0.0225, 0.172), (0.0225, 0.150), (0, 0.150)], (-0.110, 0.070, 0.0420), axis="x", n=20); k.lathe("steel_dark", [(0.0060, -0.0008), (0.0240, -0.0002), (0.0240, 0.0020), (0.0060, 0.0014)], (-0.110, 0.070, 0.0420), axis="x", n=18); k.lathe("dark_grey", [(0.0262, 0.150), (0.0290, 0.160), (0.0290, 0.178), (0.0262, 0.180)], (-0.110, 0.070, 0.0420), axis="x", n=20)
    k.loft(c, [[(-0.062 + x, y, 0.0420 + z) for x, z in hl.rounded_rect(w, t, t * 0.46, 2)] for y, w, t in ((0.045, 0.0420, 0.0380), (0.020, 0.0360, 0.0350), (-0.050, 0.0330, 0.0330), (-0.078, 0.0300, 0.0300), (-0.083, 0.0160, 0.0160))]); k.box("red", (0.0100, 0.0200, 0.0040), (-0.0450, -0.010, 0.0420), (0, 90, 0), bev=0.0010, segs=1)
    q = [(-0.062, -0.086, 0.040), (-0.030, -0.098, 0.018)] + [(0.045 + (0.052 + 0.006 * math.sin(i * 2.3)) * math.cos(a), -0.040 + (0.043 + 0.005 * math.sin(i * 1.7)) * math.sin(a), 0.0040 + 0.0036 * (i // 8)) for i, a in enumerate([2.6 + i * 0.785 for i in range(24)])] + [(0.090, 0.012, 0.0100)]
    k.tube("black", q, 0.0030, n=5, smooth=2); k.box("black", (0.0300, 0.0360, 0.0220), (0.092, 0.022, 0.0116), (0, 0, 24), bev=0.003, segs=1); [k.box("brass", (0.0015, 0.0160, 0.0063), (0.0870 + s * 0.0060, 0.047, 0.0116), (0, 0, 24), bev=0, segs=1) for s in (-1, 1)]
    k.middle(); k.done(0.480, "plastic", "hair dryer", collider="hull")

def lens_case(k, **_):
    for s, c, l in ((-1, "white", "L"), (1, "sky", "R")): k.cyl("white", 0.0155, 0.0080, (s * 0.0165, 0, 0), n=18, bev=0.0010); k.cyl(c, 0.0160, 0.0075, (s * 0.0165, 0, 0.0084), n=18, bev=0.0012)
    k.box("white", (0.0200, 0.0100, 0.0060), (0, 0, 0.0030), bev=0.0008, segs=1); k.col((0.064, 0.031, 0.0158), (0, 0, 0.0079)); k.done(0.013, "plastic", "lens case")

def lotion(k, n=0, **_):
    c = ["$paper", "$nude", "sage"][n % 3]; E = lambda w, d, z: [(w / 2 * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), d / 2 * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)), z) for a in [2 * math.pi * i / 20 for i in range(20)]]; k.loft(c, [E(0.062, 0.040, 0), E(0.066, 0.044, 0.003), E(0.066, 0.044, 0.118), E(0.050, 0.036, 0.132), E(0.026, 0.026, 0.136)], dens=0.8)
    k.text("dark_grey", "evenly", 0.0120, (0, -0.0223, 0.0760)); k.text("dark_grey", "body lotion", 0.0062, (0, -0.0223, 0.0660)); k.box("green", (0.0340, 0.0004, 0.0012), (0, -0.0222, 0.0590), bev=0, segs=1); k.cyl("white", 0.0140, 0.0160, (0, 0, 0.1360), n=16, bev=0.0008); k.cyl("white", 0.0042, 0.0260, (0, 0, 0.1510), n=10, bev=0); k.box("white", (0.0150, 0.0420, 0.0110), (0, -0.0110, 0.1810), (4, 0, 0), bev=0.0035, segs=1); k.col((0.064, 0.042, 0.128), (0, 0, 0.064)); k.col((0.028, 0.036, 0.062), (0, -0.006, 0.156)); k.done(0.265, "plastic", "body lotion", heavy=True, com=(0, 0, 0.055))

def razor_heads(k, **_):
    k.box("dark_grey", (0.1050, 0.0260, 0.0060), (0, 0, 0.0030), bev=0.0014, segs=1)
    for i in range(4):
        x = -0.0390 + 0.0260 * i
        if i != 2: k.box("sky", (0.0220, 0.0180, 0.0110), (x, 0, 0.0112), bev=0.0014, segs=1); k.box("chrome", (0.0190, 0.0100, 0.0006), (x, 0, 0.0170), bev=0, segs=1)
        else: k.box("black", (0.0220, 0.0020, 0.0080), (x, 0.0080, 0.0098), bev=0, segs=1)
    k.col((0.105, 0.026, 0.0170), (0, 0, 0.0085)); k.done(0.024, "plastic", "razor blades")

build = assembler({"toothpaste": toothpaste, "toothpaste_box": toothpaste_box, "toothbrush": toothbrush, "razor": razor, "shave": shave, "deodorant": deodorant, "floss": floss, "hairspray": hairspray, "swabs": swabs, "pads": pads, "pads_stand": lambda k, **p: pads(k, stand=True), "soap_box": soap_box, "toilet_roll": toilet_roll, "comb": comb, "pins": pins,
                   "elastics": elastics, "clipper": clipper, "tweezers": tweezers, "dryer": dryer, "lens_case": lens_case, "lotion": lotion, "razor_heads": razor_heads})
