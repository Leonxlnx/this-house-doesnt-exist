"""Gift wrap. kind: box (an old carton with five rolls standing in it, one has come loose), roll (n 0..3, lies along X), bags (gift bags folded flat, tissue between them), ribbon (spool with a loose end, look red gold white), bow (stick-on bow). Origin: base, middle; front -Y."""
import math
import numpy as np
import hl
from hall_kit import assembler
META = {"id": "hall_wrap", "size": [0.24, 0.24, 0.90], "room": "f1_foyer"}
PAPER = ("%wrap_a", "%wrap_b", "%wrap_c", "%wrap_d")

def _roll(k, n, L, r, a, d, band=True, loose=0.0, cut=0.0):
    """Paper roll from the point a in direction d (unit vector): paper, white core, a dark hole, the band of the shop, a loose edge."""
    a, d = np.array(a, float), np.array(d, float); d /= np.linalg.norm(d); b = a + d * L; c = PAPER[n % 4]; m = math.ceil(L / 0.050)          # pieces of 5 cm: the print repeats every 5 to 10 cm, a longer face would not fit into its cell
    k.tube(c, [tuple(a + d * L * i / m) for i in range(m + 1)], r, 16, dens=0.30)
    u = np.cross(d, [0.0, 0.0, 1.0] if abs(d[2]) < 0.9 else [0.0, -1.0, 0.0]); u /= np.linalg.norm(u); v = np.cross(u, d)
    for p, s in ((a, -1), (b, 1)): k.tube("%fibre", [tuple(p + d * s * 0.0002), tuple(p + d * s * 0.0006)], r * 0.86, 12, dens=0); k.tube("dark_grey", [tuple(p + d * s * 0.0007), tuple(p + d * s * 0.0010)], r * 0.60, 10, dens=0)
    G = []                                             # the outer edge of the paper stands off a little, more where it is loose
    for j in range(m + 1):
        row = []
        for i in range(5): t = i / 4; q = 2.4 + t * (0.9 + loose * 2.2); e = r + 0.0004 + (0.0015 + loose * 0.034) * t ** 2 * (0.6 + 0.4 * j / m); row.append(tuple(a + d * L * (0.004 + 0.992 * j / m) + (u * math.cos(q) + v * math.sin(q)) * e))
        G.append(row[::-1])                            # against the angle: the print looks outwards
    k.grid(c, G, 0.0004, dens=0, back="%fibre")
    if band:
        p = a + d * L * (0.55 + cut); G = [[tuple(p + d * 0.0396 * (j - 0.5) + (u * math.cos(t) + v * math.sin(t)) * (r + 0.0012)) for t in np.linspace(3.9 + 0.088 / r, 3.9, 13)] for j in (0, 1)]          # 88 x 40 mm, also against the angle; it stops before the loose edge of the paper
        k.grid("%wrap_band", G, 0.0003, "cover", dens=0)
    return b

def box(k, **_):
    """Carton 23 x 23 x 48 cm, flaps pushed down outside, rolls 76 cm long lean every way, a tube of tissue."""
    w, d, h, t = 0.230, 0.230, 0.480, 0.0040; c = "@cardboard"; r = k.r
    for s in (-1, 1): k.box(c, (t, d, h), (s * (w - t) / 2, 0, h / 2), bev=0.0006, segs=1); k.box(c, (w - 2 * t, t, h), (0, s * (d - t) / 2, h / 2), bev=0.0006, segs=1)
    k.box(c, (w - 2 * t, d - 2 * t, t), (0, 0, t / 2), bev=0, segs=1)
    for yaw, a in ((0, 9), (90, 14), (180, 6), (270, 11)):          # flaps hang outside
        L = 0.112; q = len(k.parts); k.box(c, (w - 0.010, 0.0036, L), (0, -L / 2 * math.sin(math.radians(a)), -L / 2 * math.cos(math.radians(a))), (-a, 0, r.uniform(-1, 1)), bev=0.0006, segs=1); M = hl.Matrix.Rotation(math.radians(yaw), 4, "Z") @ hl.Matrix.Translation((0, -d / 2 - 0.0016, h - 0.0010)); k.turn(M, q)
    z = t + 0.0006; T = [(0, 0.0200, 0.760, (-0.062, -0.058), (-0.020, -0.072), 0.2), (2, 0.0230, 0.760, (0.055, -0.050), (0.072, -0.040), 0.0), (1, 0.0270, 0.610, (0.058, 0.055), (0.030, 0.066), 0.0), (3, 0.0160, 0.760, (-0.070, 0.064), (-0.078, 0.020), 0.0), (0, 0.0170, 0.700, (0.0, 0.010), (0.004, 0.030), 1.0)]
    for i, (n, q, L, p0, p1, lo) in enumerate(T):      # p0 = foot, p1 = where it passes the rim at height h
        a = np.array([*p0, z + q * 0.10]); e = np.array([*p1, h]); D = (e - a) / np.linalg.norm(e - a); _roll(k, n, L, q, a + D * 0.002, D, i % 2 == 1, lo, 0.18)
    k.tub(w, d, h, 0.006, 0.006); k.col((0.170, 0.170, 0.250), (0, 0.004, 0.600)); k.done(1.20, "cardboard", "wrapping paper", friction=0.8)

def roll(k, n=0, **_):
    r = (0.0210, 0.0260, 0.0170, 0.0230)[n % 4]; L = 0.760 if n % 4 != 1 else 0.610; _roll(k, n, L, r, (-L / 2, 0, r), (1, 0, 0), n % 2 == 0, 0.0); k.done(0.21, "paper", "wrapping paper", collider="hull", friction=0.8)

def bags(k, **_):
    """Four gift bags flat on each other: 26 x 32 cm down to 18 x 22, cord handles, a sheet of tissue looks out."""
    r = k.r; z = 0.0
    for i, (c, w, d) in enumerate((("%wrap_c", 0.260, 0.320), ("%wrap_a", 0.250, 0.300), ("$paper", 0.230, 0.330), ("%wrap_d", 0.180, 0.225), ("%wrap_b", 0.200, 0.240))):
        q = len(k.parts); t = 0.0016 if c == "$paper" else 0.0042; ph = r.uniform(0, 6); k.soft(c, (w, d, t), (0, 0, t / 2), r=0.0015, step=0.075, segs=1, deform=lambda P, ph=ph: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0009 * np.sin(P[:, 0] * 30 + ph) * np.sin(P[:, 1] * 22 + ph) * (P[:, 2] > 0)], 1), dens=0.5)
        if t > 0.002: k.cord("%ribbon_white" if i % 2 else "%ribbon_red", [(-w * 0.20, d / 2 - 0.004, t * 0.5), (-w * 0.17, d / 2 + 0.034, t * 0.5), (0.004, d / 2 + 0.052, t * 0.4 + 0.0005), (w * 0.17, d / 2 + 0.030, t * 0.5), (w * 0.20, d / 2 - 0.004, t * 0.5)], 0.0016, 4, 3)
        k.turn(hl.Matrix.Translation((r.uniform(-0.012, 0.012), r.uniform(-0.016, 0.010), z)) @ hl.Matrix.Rotation(math.radians(r.uniform(-7, 7)), 4, "Z"), q); z += t + 0.0004
    k.col((0.250, 0.310, z), (0, 0, z / 2)); k.done(0.20, "paper", "gift bags", friction=0.8)

def ribbon(k, look="red", **_):
    """Spool lies on its side, a curl of ribbon runs off."""
    R, w = 0.0340, 0.024; c = "%ribbon_" + look; k.cyl(c, R - 0.004, w - 0.004, (0, 0, 0.002), n=22, bev=0.0004, dens=0.5)
    for z in (0.0, w - 0.0016): k.cyl("aged_white", R, 0.0016, (0, 0, z), n=22, bev=0.0004, dens=0.7)
    k.cyl("dark_grey", 0.0090, 0.0004, (0, 0, w), n=12, bev=0, dens=0); G = []
    for j in (0, 1): G.append([(math.cos(a) * q, math.sin(a) * q, 0.0020 + (w - 0.0064) * j * (1 if i < 3 else max(0.35, 1 - 0.10 * (i - 2))) + 0.0002) for i, (a, q) in enumerate([(-1.4 + 0.24 * i, R - 0.0036 + 0.0009 * i ** 1.75) for i in range(12)])])
    k.grid(c, G, 0.0005, dens=0); k.done(0.045, "plastic", "ribbon", collider="hull")

def bow(k, look="red", **_):
    """Confetti bow: 14 loops in three rows, 80 mm."""
    c = "%ribbon_" + look; r = k.r
    for m, (n, L, up) in enumerate(((6, 0.040, 0.10), (5, 0.032, 0.55), (3, 0.020, 1.05))):
        for i in range(n):
            t = 2 * math.pi * (i + 0.37 * m) / n + r.uniform(-0.1, 0.1); e = np.array([math.cos(t) * math.cos(up), math.sin(t) * math.cos(up), math.sin(up)]); s = np.array([-math.sin(t), math.cos(t), 0]) * 0.0085; f = np.cross(s, e); f /= np.linalg.norm(f)
            G = [[tuple(np.array([0, 0, 0.004]) + e * L * (0.5 - 0.5 * math.cos(q)) + f * L * 0.26 * math.sin(q) + s * w) for q in np.linspace(0, 2 * math.pi, 9)] for w in (-1, 1)]; k.grid(c, G, 0.0004, dens=0.3)
    k.cyl("$paper", 0.017, 0.0010, (0, 0, 0), n=12, bev=0); k.done(0.006, "plastic", "bow", collider="hull")

build = assembler({"box": box, "roll": roll, "bags": bags, "ribbon": ribbon, "bow": bow})
TRY = [{"kind": "box"}, {"kind": "roll"}, {"kind": "roll", "n": 1}, {"kind": "bags"}, {"kind": "ribbon"}, {"kind": "bow", "look": "gold"}]
