"""Christmas in July. kind: wreath (door wreath 46 cm with a red bow; state lie or hang: origin = its wire loop, front -Y), ornaments (flat carton with glass balls, two are missing), star (tree topper), stocking (knitted stocking, folded once; tone red or green), nail (wire nail in the wall: its upper side at the origin, 37 mm out; the wreath hangs on it), lights (string of lights wound round a piece of cardboard, two bulbs hang out). Origin otherwise: base, middle."""
import math
import numpy as np
import hl
from hall_kit import Matrix, np_mesh, assembler
META = {"id": "hall_xmas", "size": [0.46, 0.46, 0.12], "room": "f1_foyer"}
STAND = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))          # lying with the front up -> front to -Y, up = +Y of the drawing

def wreath(k, state="lie", **_):
    """Wire ring with tufts of artificial fir: 78 twigs, each two crossed strips; squashed on one side by the box it lay in."""
    r = k.r; R = 0.168; k.tube("%tree_green", [(R * math.cos(2 * math.pi * i / 28), R * math.sin(2 * math.pi * i / 28), 0.050) for i in range(28)], 0.026, 8, closed=True, dens=0.25)
    P, F, UV = [], [], []
    for i in range(312):
        a = 2 * math.pi * (i + r.random()) / 312; t = r.uniform(-0.35, math.pi + 0.35); c = np.array([R * math.cos(a), R * math.sin(a), 0.050]); out = np.array([math.cos(a), math.sin(a), 0.0]); n = out * math.cos(t) + np.array([0, 0, 1.0]) * math.sin(t); al = np.array([-math.sin(a), math.cos(a), 0.0]); d = n + al * r.uniform(-0.9, 0.9) + np.array([r.uniform(-0.25, 0.25) for _ in range(3)]); d /= np.linalg.norm(d)
        L = r.uniform(0.034, 0.062) * (0.62 if math.cos(a - 2.2) > 0.86 else 1.0); w = np.cross(d, [0.3, 0.2, 1.0]); w /= max(np.linalg.norm(w), 1e-6); p0 = c + n * 0.018; b = len(P)
        for q, ww in ((0.0, 0.0042), (0.55, 0.0050), (1.0, 0.0008)): m = p0 + d * L * q - np.array([0, 0, 0.006 * q * q]); P += [m - w * ww, m + w * ww]
        P += P[b:b + 6]
        for j in (0, 2): v = [b + j, b + j + 1, b + j + 3, b + j + 2]; F.append(v); UV += [(0, 0.02 * j), (0.008, 0.02 * j), (0.008, 0.02 * j + 0.02), (0, 0.02 * j + 0.02)]; F.append([q + 6 for q in v[::-1]]); UV += [(0, 0.02 * j + 0.02), (0.008, 0.02 * j + 0.02), (0.008, 0.02 * j), (0, 0.02 * j)]
    P = np.array(P); P[:, 2] = np.maximum(P[:, 2], 0.0004); k.keep(np_mesh("p", P, F, UV, None, angle=100), "%needle", dens=0.0)
    for i in range(9): a = 0.7 * i + r.uniform(-0.2, 0.2); t = r.uniform(0.5, 2.4); q = R + 0.040 * math.cos(t); k.sphere("%rubber_red", 0.0075, (q * math.cos(a), q * math.sin(a), 0.050 + 0.040 * math.sin(t)), 8, dens=0)
    y = -R; z = 0.098                                   # bow below, two loops, two tails
    for s in (-1, 1):
        k.grid("%ribbon_red", [[(s * (0.004 + 0.066 * math.sin(q * math.pi)) , y + (v - 0.5) * 0.040 + 0.010 * q, z + 0.014 * math.sin(q * 2 * math.pi)) for q in np.linspace(0, 1, 9)] for v in (0, 0.5, 1)], 0.0008, dens=0); k.grid("%ribbon_red", [[(s * (0.006 + 0.052 * q) + s * (v - 0.5) * 0.030, y - 0.006 - 0.125 * q + (v - 0.5) * 0.012, z - 0.010 + 0.010 * math.sin(q * 7 + s) - 0.034 * q) for v in (0, 0.5, 1)] for q in np.linspace(0, 1, 6)], 0.0008, dens=0)
    k.box("%ribbon_red", (0.022, 0.034, 0.018), (0, y + 0.004, z), bev=0.006, segs=2, dens=0); k.tube("zinc", [(-0.012, R + 0.022, 0.050), (-0.008, R + 0.056, 0.050), (0.008, R + 0.056, 0.050), (0.012, R + 0.022, 0.050)], 0.0010, 4, dens=0)
    for a in range(4): t = math.pi / 4 + a * math.pi / 2; k.col((0.250, 0.085, 0.085), (R * math.cos(t), R * math.sin(t), 0.050), (0, 0, math.degrees(t) + 90))
    if state == "hang": k.pose(STAND); k.pose(Matrix.Translation((0, 0.0205, -(R + 0.055)))); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.55, "mat": "plastic", "collider": "compound", "name": "wreath", "hang": [0, -0.0295, 0], "friction": 0.9})          # the twigs begin 21 mm behind the drawing plane: moved back until they touch the wall; the loop is over the middle of the mass, so it does not swing into the wall
    else: k.done(0.55, "plastic", "wreath", friction=0.9)

def ornaments(k, **_):
    """34 x 23 x 8 cm, the lid is taped at the corners and does not close on one side."""
    w, d, h = 0.340, 0.2295, 0.080; k.box("%book_red", (w - 0.004, d - 0.004, h - 0.003), (0, 0, (h - 0.003) / 2), bev=0.0010, segs=1, dens=0.15); q = len(k.parts); k.box("%book_red", (w, d, 0.030), (0, 0, -0.015), bev=0.0010, segs=1, dens=0.1); k.lay("%orn_box", (0, 0, 0.0003), 0, w=w - 0.003)
    for x, y, a in ((-0.120, -d / 2, 0), (0.105, -d / 2, 0)): k.box("$paper", (0.044, 0.0004, 0.034), (x, y - 0.0003, -0.020), bev=0, segs=1, dens=0)
    k.turn(Matrix.Translation((0, 0, h - 0.001)) @ Matrix.Rotation(math.radians(0.8), 4, "Y"), q); k.col((w, d, h), (0, 0, h / 2)); k.done(0.62, "cardboard", "glass ornaments")

def star(k, **_):
    """Folded tin star 18 cm with a spiral foot, lies on its back."""
    pts = [((0.090 if i % 2 == 0 else 0.038) * math.sin(math.pi * i / 5), (0.090 if i % 2 == 0 else 0.038) * math.cos(math.pi * i / 5)) for i in range(10)]; P = [(0, 0, 0.022)] + [(x, y, 0.010) for x, y in pts] + [(0, 0, 0.0)] + [(x, y, 0.010) for x, y in pts]; F, UV = [], []
    for i in range(10): j = (i + 1) % 10; F += [[0, 1 + j, 1 + i], [11, 12 + i, 12 + j]]; UV += [(0.03, 0.03), (0, 0.06), (0.06, 0.06)] * 2
    k.keep(np_mesh("p", P, F, UV, None, angle=20), "%ribbon_gold", dens=1.0); k.tube("%ribbon_gold", [(0.011 * math.cos(t), -0.050 - 0.0075 * t, 0.012 + 0.011 * math.sin(t)) for t in np.linspace(0, 12.5, 44)], 0.0011, 4, dens=0.5); k.done(0.06, "metal_thin", "tree star", collider="hull")

def stocking(k, tone="red", **_):
    """Flat, foot folded back over the leg: 18 x 30 cm."""
    c = "%felt_red" if tone == "red" else "%tree_green"; k.fold(c, 0.170, 0.290, 0.030, 1, soft=1.0, ragged=0.020); k.fold("%fibre", 0.178, 0.085, 0.034, 1, (0.002, 0.108, 0), 0, soft=1.0, ragged=0.004); k.cord("%fibre", [(0.080, 0.146, 0.018), (0.098, 0.170, 0.012), (0.086, 0.186, 0.006), (0.074, 0.166, 0.010), (0.080, 0.146, 0.020)], 0.0026, 4, 3); k.col((0.165, 0.285, 0.030), (0, 0, 0.015)); k.done(0.12, "fabric", "stocking", friction=1.0)

def nail(k, long=0.037, **_):
    """Common nail 2.8 mm driven in by eye. Fixed. Things with a loop hang in the last centimetre before the head."""
    k.cyl("zinc", 0.0014, long, (0, 0, -0.0015), (1.5, 0, 0), axis="y", n=8, bev=0.0002); k.cyl("zinc", 0.0034, 0.0012, (0, -long, -0.0015 + long * 0.026), (1.5, 0, 0), axis="y", n=10, bev=0.0004); k.col((0.004, long, 0.004), (0, -long / 2, -0.0022)); k.fixed("nail")

def lights(k, **_):
    """C7 lights on green flex, wound round a flap of cardboard 24 x 12 cm. Mark's note says half of them work. Lies flat."""
    r = k.r; w, d, t = 0.240, 0.120, 0.004; z0 = 0.012; k.box("@cardboard", (w, d, t), (0, 0, z0), (0, 0, 0), bev=0.0006, segs=1, dens=0.4); P = []
    n = 17
    for i in range(n):                                 # one turn: over the top to the far edge, round it, back below
        x = -w * 0.38 + w * 0.76 * i / (n - 1) + r.uniform(-0.004, 0.004); e = 0.0042 + 0.0016 * (i % 3)
        P += [(x, -d / 2 - 0.004, z0), (x + 0.002, -d * 0.30, z0 + e), (x + 0.004, d * 0.30, z0 + e), (x + 0.005, d / 2 + 0.004, z0), (x + 0.007, d * 0.30, z0 - e), (x + 0.009, -d * 0.30, z0 - e)]
    e = P[-1]; P += [(e[0] + 0.030, -d / 2 - 0.006, 0.006), (e[0] + 0.052, -d / 2 - 0.040, 0.0030), (e[0] + 0.020, -d / 2 - 0.062, 0.0026), (e[0] - 0.030, -d / 2 - 0.050, 0.0026)]; k.tube("%tree_green", hl.catmull(P, 2), 0.0021, 5, dens=0.4)
    for i in range(15):
        c = ("%rubber_red", "yellow", "blue", "%tree_green", "orange")[(i * 3 + i // 5) % 5]; x = -w * 0.40 + w * 0.80 * ((i * 0.382) % 1.0); y = r.uniform(-0.42, 0.42) * d; a = r.uniform(0, 360)
        if i >= 13: x, y = e[0] + (0.046, -0.026)[i - 13], -d / 2 - (0.052, 0.058)[i - 13]
        z = z0 + 0.0150 if i < 13 else 0.0088; q = len(k.parts); k.lathe("%tree_green", [(0, -0.018), (0.0062, -0.018), (0.0070, -0.010), (0.0068, 0.0), (0, 0.0)], (0, 0, 0), axis="y", n=8, dens=0.4); k.lathe(c, [(0.0050, 0.0), (0.0080, 0.007), (0.0074, 0.015), (0.0036, 0.025), (0, 0.029)], (0, 0, 0), axis="y", n=10, dens=0.4); k.turn(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Rotation(math.radians(r.uniform(-6, 6)), 4, "X"), q)
    k.col((w * 0.94, d, 0.030), (0, 0, 0.016)); k.done(0.38, "plastic", "string of lights", friction=0.8)

build = assembler({"wreath": wreath, "ornaments": ornaments, "star": star, "stocking": stocking, "nail": nail, "lights": lights})
TRY = [{"kind": "wreath"}, {"kind": "wreath", "state": "hang"}, {"kind": "ornaments"}, {"kind": "star"}, {"kind": "stocking"}, {"kind": "nail"}, {"kind": "lights"}]
