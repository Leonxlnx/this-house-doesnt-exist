"""Things for a sport nobody played this year. kind: racket (Bellfield, n 0 blue frame, 1 old wood; state lie, or hang: head up on a hook, origin = inside of the frame's top where the hook carries it, front -Y), can (tube of three balls), shuttle (one shuttlecock), kite (rolled up with its tail, lies). Origin otherwise: base, middle."""
import math
import numpy as np
import hl
from hall_kit import Matrix, assembler
META = {"id": "hall_sport", "size": [0.26, 0.69, 0.03], "room": "f1_foyer"}
# drawn in the X-Y plane, grip at -Y, face up (+Z)  ->  standing upright, head up, face to -Y
UP = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
A, B, CY = 0.1215, 0.1620, 0.180                       # half axes of the head on the middle line of the frame, its centre; the whole racket is 27 in = 686 mm

def racket(k, n=0, state="lie", **_):
    """Head 26 x 34 cm, 16 x 18 strings (round wire with three sides is enough), open throat, grip wound with tape that comes off at the top."""
    fr = ("blue", "%wood_old")[n % 2]; M = 40; r = k.r; z = 0.0125; k.tube(fr, [(A * math.cos(2 * math.pi * i / M), CY + B * math.sin(2 * math.pi * i / M), z) for i in range(M)], 0.0108 if n % 2 == 0 else 0.0095, 8, closed=True, dens=0.55)
    e = lambda x: B * math.sqrt(max(0.0, 1 - (x / A) ** 2)); g = lambda y: A * math.sqrt(max(0.0, 1 - ((y - CY) / B) ** 2)); s = "%string"
    for i in range(16):
        x = (i - 7.5) * 0.0142
        if abs(x) < A - 0.010: q = e(x) - 0.006; k.tube(s, [(x, CY - q, z + 0.0004 * (-1) ** i), (x + r.uniform(-0.001, 0.001), CY, z), (x, CY + q, z + 0.0004 * (-1) ** i)], 0.00072, 3, dens=0)
    for i in range(18):
        y = CY + (i - 8.5) * 0.0168
        if abs(y - CY) < B - 0.010: q = g(y) - 0.006; k.tube(s, [(-q, y, z), (q, y, z)], 0.00072, 3, dens=0)
    for q in (-1, 1): k.tube(fr, [(q * 0.086, CY - 0.1145, z), (q * 0.050, CY - 0.182, z), (q * 0.0105, CY - 0.252, z), (q * 0.0085, CY - 0.300, z)], 0.0100, 8, smooth=2, dens=0.6)
    k.tube(fr, [(-0.060, CY - 0.150, z), (0, CY - 0.160, z), (0.060, CY - 0.150, z)], 0.0075, 7, dens=0.6)          # bridge under the strings
    y0 = CY + B + 0.0108 - 0.686; k.loft("black", [[(x * m, y, z + v * m * 0.90) for x, v in hl.circle(0.0162, 8)] for y, m in ((y0, 0.98), (y0 + 0.004, 1.09), (y0 + 0.016, 1.06), (y0 + 0.022, 0.96), (y0 + 0.170, 0.92), (y0 + 0.204, 0.88))], angle=60, dens=0.9)
    k.tube("aged_white", [(0.0158 * math.cos(t), y0 + 0.196 + 0.0022 * t / 6.28 * 2, z + 0.0142 * math.sin(t)) for t in np.linspace(0, 6.6, 12)] + [(0.024, y0 + 0.200, z + 0.005), (0.036, y0 + 0.190, z - 0.004)], 0.0016, 4, dens=0)          # end of the tape
    k.col((2 * A, 0.150, 0.022), (0, CY, z)); k.col((0.150, 2 * B, 0.022), (0, CY, z)); k.col((0.034, 0.330, 0.028), (0, y0 + 0.165, z))
    if state == "hang":
        k.pose(UP); k.pose(Matrix.Translation((0, 0.0125 - 0.0110, -(CY + B - 0.0108)))); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.31, "mat": "plastic" if n % 2 == 0 else "wood", "collider": "compound", "name": "tennis racket", "hang": [0, 0, 0]})
    else: k.done(0.31, "plastic" if n % 2 == 0 else "wood", "tennis racket", heavy=True)

def can(k, **_):
    """Clear tube, 74 mm across, 20 cm: the print goes all round, white lid, not quite on."""
    r, h = 0.0370, 0.196; k.lathe("chrome", [(0, 0.002), (r - 0.003, 0.002), (r - 0.001, 0), (r, 0.003), (r, 0.008)], n=22, dens=0.4); k.cyl("%film_white", r - 0.0004, h - 0.006, (0, 0, 0.004), n=22, bev=0.0004, dens=0.35); k.wrap("%ball_can", r + 0.0002, h - 0.012, (0, 0, 0.007), n=22)
    q = len(k.parts); k.cyl("%film_white", r + 0.0012, 0.013, (0, 0, 0), n=22, bev=0.0020, dens=0.3); k.turn(Matrix.Translation((0, 0, h - 0.008)) @ Matrix.Rotation(math.radians(2.2), 4, "X"), q); k.done(0.21, "plastic", "tennis balls", collider="hull")

def shuttle(k, **_):
    """Plastic shuttlecock, 85 mm, lies on its side."""
    k.sphere("%fibre", 0.0130, (0, 0, 0.010), 12, dens=0.4); k.lathe("white", [(0.0128, 0.012), (0.0145, 0.020), (0.0220, 0.050), (0.0325, 0.082), (0.0317, 0.082), (0.0212, 0.050), (0.0136, 0.020), (0.0120, 0.012), (0.0128, 0.012)], n=16, dens=0.2); k.tube("%rubber_red", [(0.0133 * math.cos(t), 0.0133 * math.sin(t), 0.0125) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], 0.0014, 4, closed=True, dens=0); k.done(0.0052, "plastic", "shuttlecock", collider="hull", rest="lie", heavy=True)

def kite(k, **_):
    """Diamond kite rolled round its two sticks, 74 cm, the tail wound round it and its bows, winder with string beside it in the roll."""
    L = 0.740; S = []
    for i in range(9): u = i / 8; q = 0.011 + 0.017 * math.sin(math.pi * min(1, u * 1.15 + 0.02)) ** 0.7; S.append([(u * L - L / 2, q * math.cos(a) * 1.15, 0.026 + q * math.sin(a) * 0.92 + 0.0022 * math.sin(3 * a + 5 * u)) for a in [2 * math.pi * j / 12 for j in range(12)]])
    k.loft("%nylon_orange", S, angle=66, dens=0.2)
    for y in (-0.004, 0.005): k.tube("%wood_old", [(-L / 2 - 0.030, y, 0.026), (L / 2 + 0.024, y, 0.0265)], 0.0032, 6, dens=0.6)
    k.tube("%ribbon_white", [(-0.24 + 0.0105 * i, 0.036 * math.cos(i * 0.62), 0.026 + 0.0285 * math.sin(i * 0.62)) for i in range(48)], 0.0026, 4, dens=0)
    for i in (6, 17, 29, 41):
        x, y, z = -0.24 + 0.0105 * i, 0.036 * math.cos(i * 0.62), 0.026 + 0.0285 * math.sin(i * 0.62)
        if z > 0.022: [k.box(("sky", "yellow", "%ribbon_red")[i % 3], (0.024, 0.014, 0.0012), (x + s * 0.012, y * 1.06, z + 0.0045), (12 * s, 18 * s, 30), bev=0, segs=1, dens=0) for s in (-1, 1)]
    k.col((L, 0.052, 0.050), (0, 0, 0.0255)); k.done(0.22, "fabric", "kite", friction=0.8)

build = assembler({"racket": racket, "can": can, "shuttle": shuttle, "kite": kite})
TRY = [{"kind": "racket"}, {"kind": "racket", "n": 1, "state": "hang"}, {"kind": "can"}, {"kind": "shuttle"}, {"kind": "kite"}]
