"""Extension cords. kind: reel (hand reel with a steel stand, cord end hanging), coil (wound by hand and tied), heap (dropped on the floor),
run (fixed cord lying along pts = [(x, y), ...] on the floor, or [(x, y, z), ...]; ends: 'plug', 'socket' or None; colour, r)."""
import math
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler
META = {"id": "extension_cord", "size": [0.32, 0.18, 0.36], "room": "garage"}

def _end(k, p, d, cell, socket=False):
    """Moulded plug or socket at the end of a cord: p = where the cord ends, d = direction out of it."""
    i0 = len(k.parts); k.lathe(cell, [(0, -0.026), (0.0046, -0.026), (0.0050, -0.012), (0.0068, 0.0), (0, 0.0)], axis="x", n=8); k.box(cell, (0.034, 0.026, 0.021), (0.0165, 0, 0), bev=0.0045, segs=2); k.box(cell, (0.006, 0.0285, 0.0235), (0.030, 0, 0), bev=0.0020)
    if socket: [k.box("rubber", (0.0006, 0.0020 if s else 0.0046, 0.0070 if s else 0.0046), (0.0332, s * 0.0063, 0.0022 if s else -0.0052), bev=0) for s in (-1, 0, 1)]
    else: [k.box("brass", (0.017, 0.0015, 0.0064), (0.0400, s * 0.0063, 0.0020), bev=0.0004, segs=1) for s in (-1, 1)]; k.cyl("brass", 0.0023, 0.019, (0.0325, 0, -0.0050), axis="x", n=8, bev=0.0008)
    k.turn(Matrix.Translation(p) @ Vector((1, 0, 0)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4(), i0)

def reel(k, colour="orange", **_):
    R, w, zc = 0.142, 0.118, 0.190; st = "black_enamel"
    prof = [(0.050, -w / 2 + 0.004)]; m = 9; rc = 0.112
    for i in range(m): x = -w / 2 + 0.012 + (w - 0.024) * i / (m - 1); dr = 0.004 * math.sin(i * 1.9 + k.seed); prof += [(rc - 0.0035 + dr, x - 0.0048), (rc + dr, x), (rc - 0.0035 + dr, x + 0.0048)]
    prof += [(0.050, w / 2 - 0.004)]; k.lathe(colour, prof, (0, 0, zc), axis="y", n=30, dens=1.6)
    for s in (-1, 1):
        k.lathe("black", [(0.020, 0), (R - 0.004, 0), (R, 0.0020), (R, 0.0060), (R - 0.004, 0.0072), (R - 0.012, 0.0040), (0.052, 0.0040), (0.046, 0.0075), (0.020, 0.0075), (0.020, 0)], (0, s * (w / 2 + (0.0036 if s > 0 else 0.0036)), zc), (0, 0, 0 if s < 0 else 180), axis="y", n=32)
        for q in range(6): a = math.radians(60 * q + 12); k.box("black", (0.075, 0.0050, 0.010), ((0.092) * math.cos(a), s * (w / 2 + 0.0055), zc + 0.092 * math.sin(a)), (0, -math.degrees(a), 0), bev=0.0015, segs=1)
    y = w / 2 + 0.018
    for s in (-1, 1): k.tube(st, [(-0.120, s * y, 0.0090), (0.120, s * y, 0.0090)], 0.0085, 10); k.tube(st, [(0.020, s * y, 0.010), (0.0, s * y, 0.190), (-0.012, s * y, 0.335)], 0.0085, 8, fillet=0.05)
    k.tube(st, [(-0.012, -y, 0.335), (-0.013, -y * 0.88, 0.352), (-0.014, 0, 0.356), (-0.013, y * 0.88, 0.352), (-0.012, y, 0.335)], 0.0085, 10); k.lathe("black", [(0.0090, -0.045), (0.0135, -0.044), (0.0145, -0.020), (0.0145, 0.020), (0.0135, 0.044), (0.0090, 0.045)], (-0.014, 0, 0.356), axis="y", n=14)
    for x in (-0.120, 0.120): k.tube(st, [(x, -y, 0.0090), (x, y, 0.0090)], 0.0085, 10); [k.cyl("rubber", 0.0108, 0.014, (x, s * y, 0.0092), axis="y", n=12, origin="center") for s in (-1, 1)]
    k.cyl("steel", 0.0065, 2 * y + 0.022, (0, 0, zc), axis="y", n=12, origin="center"); yf = -y - 0.010; k.box("grey", (0.074, 0.006, 0.016), (0.030, yf, zc - 0.002), (0, 24, 0), bev=0.002); k.cyl("red", 0.0105, 0.030, (0.060, yf - 0.003, zc - 0.0155), axis="y", n=14, bev=0.003)          # crank
    k.box("dark_grey", (0.066, 0.004, 0.066), (0, -w / 2 - 0.0125, zc), (0, 45, 0), bev=0.006) if False else None
    p = [(rc - 0.004, 0.020, zc - 0.010), (rc + 0.020, 0.012, zc - 0.060), (rc + 0.026, 0.002, zc - 0.120), (rc + 0.046, -0.014, 0.012), (rc + 0.085, -0.030, 0.0046), (rc + 0.112, -0.040, 0.0060)]; k.tube(colour, p, 0.0042, 8, smooth=5); _end(k, (rc + 0.112, -0.040, 0.0105), (0.93, -0.36, -0.02), colour)
    k.picture("cord_tag", 0.030, 0.046, (rc + 0.034, -0.006, 0.075), (8, 0, 24)); k.picture("cord_tag", 0.030, 0.046, (rc + 0.034, -0.0053, 0.075), (8, 0, 204))
    k.col((0.262, 2 * y + 0.017, 0.018), (0, 0, 0.0092)); c = k.col((0.25, w + 0.014, 0.25), (0, 0, zc)); c["hs"] = ""; del c["hs"]; k.col((0.020, 2 * y + 0.017, 0.030), (-0.013, 0, 0.350)); k.col((0.020, 2 * y + 0.017, 0.160), (0.002, 0, 0.26)); k.done(3.4, "plastic", "extension cord reel")

def coil(k, colour="orange", turns=6, tied=True, **_):
    r = k.r; N = 26; pts = []; ph = [r.uniform(0, 6.283) for _ in range(6)]
    for i in range(int(turns * N) + 1):
        a = 2 * math.pi * i / N; t = i / N; j = int(t); f = t - j; e = lambda q: math.sin(q * 2.399 + ph[0]); rad = (0.128 + 0.016 * (e(j) * (1 - f) + e(j + 1) * f)); pts.append((rad * 1.16 * math.cos(a) + 0.010 * math.sin(t * 1.7 + ph[1]), rad * math.sin(a) + 0.010 * math.sin(t * 2.3 + ph[2]), 0.0046 + 0.0078 * (t * 0.80 + 0.35 * math.sin(a * 1.0 + t * 2 + ph[3]) ** 2)))
    if tied: pts = [((x if x > -0.120 else -0.120 + (x + 0.120) * 0.35), y, z) for x, y, z in pts]
    a0 = Vector(pts[0]); s = [tuple(a0 + Vector(q)) for q in ((0.055, -0.085, 0.002), (0.020, -0.045, 0.004))]; b0 = Vector(pts[-1]); e = [tuple(b0 + Vector(q)) for q in ((0.012, 0.030, 0.0), (0.036, 0.062, -0.012), (0.060, 0.085, -b0.z + 0.0100))]
    k.tube(colour, s + pts + e, 0.0043, 6); d = Vector(e[-1]) - Vector(e[-2]); d.z = 0; _end(k, e[-1], d, colour); d = Vector(s[0]) - Vector(s[1]); d.z = 0; _end(k, (s[0][0], s[0][1], 0.0125), d, colour, True)
    if tied: k.box("black", (0.034, 0.017, 0.030), (-0.136, 0.0, 0.026), (0, 6, 5), bev=0.007, segs=2)
    for i in range(8): a = math.radians(45 * i + 22); k.col((0.050, 0.112, 0.040), (0.140 * math.cos(a), 0.122 * math.sin(a), 0.021), (0, 0, 45 * i + 22))
    k.done(1.35, "rubber", "extension cord", friction=0.7, restitution=0.05)

def _path_noise(k, n, R):
    a = k.r.uniform(0, 6.283); x = y = 0.0; P = []; w = 0
    for i in range(n):
        w = 0.82 * w + k.r.uniform(-0.55, 0.55); d = math.hypot(x, y); back = math.atan2(-y, -x); a += 0.17 + 0.22 * w + (0.40 * math.sin(back - a) if d > R else 0); x += 0.030 * math.cos(a); y += 0.030 * math.sin(a); P.append((x, y))
    return P

def heap(k, colour="green", length=7.0, R=0.17, r=0.0036, **_):
    P = _path_noise(k, int(length / 0.030), R); pts = []; grid = {}
    for i, (x, y) in enumerate(P):          # a cord that crosses itself lies on top of what is already there
        z = 0.0; q = (round(x / 0.009), round(y / 0.009))
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for j, h in grid.get((q[0] + a, q[1] + b), []):
                    if i - j > 3: z = max(z, h + 2 * r * 0.96)
        z = min(z, 0.055); pts.append([x, y, z]); grid.setdefault(q, []).append((i, z))
    for _t in range(5):
        for i in range(1, len(pts) - 1): pts[i][2] = max(pts[i][2], (pts[i - 1][2] + pts[i + 1][2]) / 2 - 0.0012)
    p = [(x, y, z + r) for x, y, z in pts]; k.tube(colour, hl.catmull(p, 2), r, 5); d = Vector(p[-1]) - Vector(p[-2]); _end(k, (p[-1][0], p[-1][1], max(p[-1][2], 0.0105)), (d.x, d.y, 0), colour); d = Vector(p[0]) - Vector(p[1]); _end(k, (p[0][0], p[0][1], max(p[0][2], 0.0105)), (d.x, d.y, 0), colour, True)
    k.col((2 * R + 0.02, 2 * R + 0.02, 0.022), (sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p), 0.0112)); k.done(0.9, "rubber", "extension cord", friction=0.7, restitution=0.05)

def run(k, pts=((0, 0), (0.6, 0.1), (1.2, 0.0)), colour="white", r=0.0032, ends=(None, "plug"), wander=0.012, **_):
    P = [Vector((*p, r)) if len(p) == 2 else Vector(p) for p in pts]; q = hl.catmull([tuple(p) for p in P], 7); L = 0.0; out = []
    for i, p in enumerate(q): out.append((p[0] + wander * math.sin(i * 0.83 + k.seed), p[1] + wander * math.sin(i * 0.61 + 1.7 * k.seed + 1), max(p[2], r)) if 0 < i < len(q) - 1 else p)
    k.tube(colour, hl.catmull(out, 2), r, 6)
    for e, a, b in ((ends[0], 0, 1), (ends[1], -1, -2)):
        if e: _end(k, (out[a][0], out[a][1], max(out[a][2], 0.0105)), Vector(out[a]) - Vector(out[b]), colour, e == "socket")
    k.fixed()

build = assembler({"reel": reel, "coil": coil, "heap": heap, "run": run})
