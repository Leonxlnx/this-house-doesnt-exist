"""Luggage. kind: shell (Wayline hard case on four wheels: size s m l, look teal or sand), old (brown vinyl case of the seventies with stickers, stands on its hinges), duffel (nylon bag, half empty, lies), sleep (sleeping bag in its sack). Origin: base, middle; front -Y (the wide side of a case). DIM[size] = w, d, h without the wheels."""
import math
import numpy as np
import hl
from hall_kit import st, assembler
META = {"id": "hall_case", "size": [0.40, 0.25, 0.63], "room": "f1_foyer"}
DIM = {"s": (0.355, 0.215, 0.480), "m": (0.400, 0.250, 0.575), "l": (0.440, 0.285, 0.680)}; Z0 = 0.046          # 20, 24 and 28 inch cases

def ribbed(w, d, h, r, z0, pitch=0.056, deep=0.0030):
    """Cross sections of a shell with vertical ribs on its two wide sides, edges rounded with radius r."""
    out = []; n = int((w / 2 - r - 0.012) / pitch * 2); xs = [(i - (n - 1) / 2) * pitch for i in range(n)]          # middles of the ribs
    for t in (0, 30, 60, 90, 91, 92, 120, 150, 180):
        a = math.radians(min(t, 90) if t <= 90 else (90 if t < 93 else t)); e = r * (1 - math.sin(a)); z = r * (1 - math.cos(a)) if t <= 90 else (h - r * (1 + math.cos(a)) if t > 92 else 0); g = 0.0
        if t in (91, 92): z = r + 0.016 if t == 91 else h - r - 0.016; g = deep
        side = [p for x in xs for p in ((x - pitch * 0.27, 0.0), (x - pitch * 0.18, g), (x + pitch * 0.18, g), (x + pitch * 0.27, 0.0))]; q = hl.rounded_rect(w - 2 * e, d - 2 * e, max(r - e, 0.0012), 3); ring = []
        for c in range(4):
            ring += q[4 * c:4 * c + 4]; y = d / 2 - e
            if c == 0: ring += [(x, y + b) for x, b in side[::-1]]
            if c == 2: ring += [(x, -y - b) for x, b in side]
        out.append([(x, y, z0 + z) for x, y in ring])
    return out

def shell(k, size="m", look="teal", tag="name", **_):
    """Ribbed ABS shell in two halves, zip in the middle, 4 double wheels, telescopic grip pushed in, a side handle, corners scuffed white by three airports."""
    w, d, h = DIM[size]; c = "%abs_" + look; zc = Z0 + h / 2; r = k.r
    k.loft(c, ribbed(w, d, h, 0.036, Z0), angle=40, dens=0.10); k.tube("black", [(x, 0, z + zc) for x, z in hl.rounded_rect(w + 0.0012, h + 0.0012, 0.036, 4)], 0.0044, 5, closed=True, dens=0)
    for sx in (-1, 1):                                 # wheels
        for sy in (-1, 1):
            x, y, yaw = sx * (w / 2 - 0.048), sy * (d / 2 - 0.044), r.uniform(0, 180); q = len(k.parts); k.cyl("black", 0.0175, 0.022, (0, 0, Z0 - 0.018), n=14, bev=0.004)
            for e in (-0.0125, 0.0030): k.cyl("dark_grey", 0.0220, 0.0095, (e, 0.004, 0.0222), axis="x", n=16, bev=0.002)
            k.turn(st.Matrix.Translation((x, y, 0)) @ st.Matrix.Rotation(math.radians(yaw), 4, "Z"), q)
    zt = Z0 + h
    for sx in (-1, 1): k.cyl("chrome", 0.0055, 0.014, (sx * 0.075, d / 2 - 0.052, zt - 0.003), n=10, bev=0.0005)
    k.box("black", (0.186, 0.026, 0.020), (0, d / 2 - 0.052, zt + 0.0195), bev=0.006, segs=2); k.tube("black", [(-0.074, -0.012, zt - 0.003), (-0.064, -0.012, zt + 0.013), (0, -0.012, zt + 0.018), (0.064, -0.012, zt + 0.013), (0.074, -0.012, zt - 0.003)], 0.0080, 8, smooth=3); s = -1
    k.tube("black", [(s * (w / 2 - 0.002), 0.024, zc - 0.090), (s * (w / 2 + 0.013), 0.024, zc - 0.078), (s * (w / 2 + 0.017), 0.024, zc), (s * (w / 2 + 0.013), 0.024, zc + 0.078), (s * (w / 2 - 0.002), 0.024, zc + 0.090)], 0.0080, 8, smooth=3)
    k.stick("%wayline", (0.0, -d / 2 - 0.0036, zt - 0.075), w=0.052); k.box("steel", (0.052, 0.0024, 0.0138), (0, -d / 2 - 0.0020, zt - 0.075), bev=0.0006, segs=1)
    for sx, z in ((1, Z0 + 0.012), (-1, Z0 + 0.014), (1, zt - 0.013)): k.sphere("aged_white", 0.012, (sx * (w / 2 - 0.0125), -d / 2 + 0.0125, z), 8, (1.0, 1.0, 0.8), dens=0)          # rubbed corners
    if tag:                                            # leather loop round the handle, the tag lies on the top of the shell and hangs over the front
        cell, tw, L = ("%tag_case", 0.086, 0.050) if tag == "name" else ("%tag_air", 0.050, 0.190)
        if tag == "name": k.picture(cell, tw, L, (0.050, -d / 2 - 0.0062, zt - 0.052), (4, 7, 0)); k.box("$tan", (tw + 0.006, 0.0022, L + 0.006), (0.050, -d / 2 - 0.0048, zt - 0.052), (4, 7, 0), bev=0.0008, segs=1); k.cord("$tan", [(0.050 - 0.002, -d / 2 - 0.0040, zt - 0.030), (0.040, -d / 2 + 0.006, zt + 0.004), (0.030, -0.020, zt + 0.022), (0.026, -0.006, zt + 0.018)], 0.0018, 4, 3)
        else: k.picture(cell, tw, L, (-0.040, -d / 2 - 0.0052, zt - 0.100), (1.5, -5, 0)); k.box("$paper", (tw, 0.0006, L), (-0.040, -d / 2 - 0.0044, zt - 0.100), (1.5, -5, 0), bev=0, segs=1); k.cord("$paper", [(-0.044, -d / 2 - 0.0042, zt - 0.006), (-0.044, -d / 2 + 0.008, zt + 0.004), (-0.036, -0.022, zt + 0.021), (-0.034, -0.006, zt + 0.019)], 0.0026, 4, 3)
    k.col((w, d, h), (0, 0, zc)); k.col((w * 0.86, d * 0.84, Z0), (0, 0, Z0 / 2)); k.done({"s": 2.6, "m": 3.3, "l": 4.1}[size], "plastic", "suitcase")

def old(k, **_):
    """46 x 16 x 33 cm, cardboard under brown vinyl, brass locks, a plastic grip. Jess took it to piano camp; three stickers."""
    w, d, h = 0.460, 0.160, 0.330; k.soft("%vinyl_brown", (w, d, h), (0, 0, h / 2), r=0.016, step=0.075, segs=3, dens=0.12)
    k.tube("%hide_dark", [(x, y, z + h / 2) for y in (-0.018,) for x, z in hl.rounded_rect(w + 0.0010, h + 0.0010, 0.016, 3)], 0.0030, 5, closed=True, dens=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0.0, h): k.sphere("%hide_dark", 0.024, (sx * (w / 2 - 0.0215), sy * (d / 2 - 0.0215), 0.0215 if z == 0 else h - 0.0215), 10, (1, 1, 1), dens=0)
        x = sx * 0.125; k.box("brass", (0.034, 0.030, 0.0050), (x, -0.030, h + 0.0022), bev=0.0014, segs=1); k.box("brass", (0.017, 0.014, 0.0040), (x + 0.002, -0.032, h + 0.0062), bev=0.0014, segs=1); k.box("brass", (0.020, 0.012, 0.010), (sx * 0.066, -0.010, h + 0.0045), bev=0.002, segs=1)
    k.tube("%hide_dark", [(-0.066, -0.010, h + 0.006), (-0.058, -0.010, h + 0.026), (0, -0.010, h + 0.034), (0.058, -0.010, h + 0.026), (0.066, -0.010, h + 0.006)], 0.0085, 8, smooth=3); 
    for i, (x, z, r, a) in enumerate(((-0.130, 0.205, 0.040, -8), (-0.052, 0.118, 0.034, 14), (0.118, 0.236, 0.036, 4))): k.disc("%stickers", (i * 110 + 55) / 330, 0.5, 50 / 330, 50 / 110, r, (x, -d / 2 - 0.0005, z), (0, a, 0))          # round stickers of three holidays, none straight
    k.box("$tan", (0.092, 0.0022, 0.049), (0.052, -0.052, h + 0.0013), (90, 0, 4), bev=0.0006, segs=1); k.picture("%tag_camp", 0.086, 0.043, (0.052, -0.052, h + 0.0027), (-90, 0, 4)); k.cord("$tan", [(0.009, -0.050, h + 0.0036), (-0.012, -0.040, h + 0.010), (-0.030, -0.020, h + 0.026), (-0.034, -0.010, h + 0.030)], 0.0015, 4, 3)          # her tag from piano camp lies on the lid, tied to the grip
    k.col((w, d, h), (0, 0, h / 2)); k.done(2.40, "cardboard", "old suitcase")

def duffel(k, look="green", **_):
    """48 x 25 cm, a third full: flat in the middle, the ends fall in, webbing round the belly, handles flop to one side, shoulder strap on top."""
    L = 0.500; c = "%nylon_" + look; S = []; ph = k.seed * 1.7
    for i in range(11):
        u = i / 10 * 2 - 1; e = (1 - abs(u) ** 5) ** 0.5 if abs(u) < 1 else 0.0; e = max(e, 0.55); hh = (0.185 - 0.050 * math.exp(-(u * 2.2 - 0.3) ** 2)) * e; ww = 0.250 * (0.72 + 0.28 * e); row = []
        for j in range(20):
            a = 2 * math.pi * j / 20; x = ww / 2 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)); z = hh / 2 * (1 + math.copysign(abs(math.sin(a)) ** 0.70, math.sin(a))); f = 0.006 * math.sin(5 * a + 7 * u + ph) * (1 if z > 0.02 else 0) * (0.5 + abs(u)); row.append((u * L / 2 * (1 - 0.03 * math.sin(a) ** 2), x * (1 + f * 3), max(0.0, z + f)))
        S.append(row)
    k.loft(c, S, angle=68, dens=0.10); S = np.array(S)
    def round_(i, off=0.0018, a0=0, a1=20): return [tuple(S[i][j % 20] + np.array([0, 0, 0]) + (S[i][j % 20] - np.array([S[i][:, 0].mean(), 0, 0.07])) * [0, 0.02, 0.02] + [0, 0, 0]) for j in range(a0, a1 + 1)]
    for i in (3, 7): k.sweep("black", round_(i, a0=0, a1=10), [(-0.014, 0.0002), (0.014, 0.0002), (0.014, 0.0022), (-0.014, 0.0022)], up=(0, 1, 0), dens=0)
    top = [tuple(S[i][5] + np.array([0, 0.004, 0.0012])) for i in range(1, 10)]; k.tube("black", top, 0.0036, 5, dens=0)          # zip
    x0, x1 = S[3][:, 0].mean(), S[7][:, 0].mean(); z3, z7, zm = S[3][5][2], S[7][5][2], S[5][5][2]
    for s, lean in ((-1, 0.050), (1, 0.085)): k.sweep("black", hl.catmull([(x0, s * 0.040, z3 - 0.004), (x0 + 0.004, s * 0.020 - lean * 0.4, z3 + 0.026), (x0 + 0.050, -lean, zm + 0.040), ((x0 + x1) / 2, -lean * 1.12, zm + 0.036), (x1 - 0.050, -lean, zm + 0.040), (x1 - 0.004, s * 0.020 - lean * 0.4, z7 + 0.026), (x1, s * 0.040, z7 - 0.004)], 4), hl.rounded_rect(0.024, 0.0026, 0.001, 1), up=(0, 1, 0), dens=0)
    k.col((L * 0.92, 0.215, 0.110), (0, 0, 0.055)); k.col((0.150, 0.170, 0.050), (-0.160, 0, 0.130)); k.col((0.130, 0.170, 0.050), (0.170, 0, 0.130)); k.done(0.85, "fabric", "duffel bag", friction=0.9)

def sleep(k, look="orange", **_):
    """Sleeping bag in its stuff sack: 36 x 19 cm, drawstring at one end, two lacing straps."""
    L, r = 0.360, 0.095; S = []
    for i in range(10):
        u = i / 9 * 2 - 1; q = r * (1 - 0.40 * max(0.0, abs(u) - 0.72) / 0.28 * (1 if u > 0 else 0.55)); S.append([(u * L / 2, q * math.cos(a) * 1.04, r * 0.965 + q * math.sin(a) * 0.965 + 0.0035 * math.sin(4 * a + 6 * u) * (math.sin(a) > -0.5)) for a in [2 * math.pi * j / 18 for j in range(18)]])
    k.loft("%nylon_" + look, S, angle=68, dens=0.12); S = np.array(S)
    for i in (3, 6): k.tube("black", [tuple(p + (p - np.array([p[0], 0, r])) * 0.012) for p in S[i]], 0.0040, 4, closed=True, dens=0)
    k.cord("%string", [(L / 2 + 0.001, 0.010, r + 0.020), (L / 2 + 0.030, 0.026, r - 0.010), (L / 2 + 0.022, 0.030, 0.040), (L / 2 + 0.034, 0.044, 0.0030)], 0.0020, 4, 3); k.cyl("black", 0.0075, 0.018, (L / 2 + 0.004, 0.008, r + 0.010), (0, 20, 0), n=8, dens=0)
    k.col((L * 0.96, 0.150, 0.150), (0, 0, 0.0925)); k.col((L * 0.9, 0.080, 0.182), (0, 0, 0.0915)); k.done(1.10, "fabric", "sleeping bag", friction=0.9)

build = assembler({"shell": shell, "old": old, "duffel": duffel, "sleep": sleep})
TRY = [{"kind": "shell", "size": "l"}, {"kind": "shell", "size": "m", "look": "sand", "tag": "air"}, {"kind": "old"}, {"kind": "duffel"}, {"kind": "sleep"}]
