"""The box of cables that Mark must not throw away: open carton 0.40 x 0.30 x 0.25 m, tape label "CABLES, DO NOT TOSS, even the old ones", five cables in one knot, the yellow, red and white plugs of a video cable hang over the front edge.
Loose in it: two power bricks, one coil with a twist tie. kind: box, brick (n = 0 or 1), coil, loose (one lead on the floor, as somebody tried it and it was the wrong one).
Origin: middle of the box on the floor, front -Y. The front flap is pushed in, the left one droops, the right one and the one at the wall stand."""
import math
import numpy as np
import hl
from lk_kit import Kit, LIFT, Matrix, Vector, assembler
META = {"id": "lk_cables", "size": [0.56, 0.32, 0.33], "room": "f3_loft"}
W, D, H, T = 0.400, 0.300, 0.250, 0.0040; FILL = 0.150                          # the knot reaches up to here
BRICK = [(0.052, 0.040, 0.076), (0.046, 0.034, 0.094)]

def _flap(k, hinge, out, wide, L, up, cell="#kraft"):
    """Flap of the lid: hinge = middle of the edge, out = (x, y) direction away from the box, up = degrees above the horizontal."""
    a = math.radians(up); o = Vector((out[0], out[1], 0)); u = o * math.cos(a) + Vector((0, 0, math.sin(a))); c = Vector(hinge) + u * (L / 2 + 0.002); yaw = math.degrees(math.atan2(out[1], out[0])); n = len(k.parts); k.box(cell, (L, wide - 0.004, T * 0.9), (0, 0, 0), bev=0.0008, segs=1, dens=0.06)
    k.turn(Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(-a, 4, "Y"), n)

def _knot(k, cell, r, seed, turns, x=0.165, y=0.115, z0=0.016, z1=FILL, n=5):
    """One cable: a curve that never leaves the box. Slow sines with unlike periods, so its loops cross those of the others."""
    q = np.random.default_rng(seed); f = q.uniform(0, 6.28, 6); w = q.uniform(0.86, 1.18, 3); t = np.linspace(0, turns * 6.28, int(turns * 15)); e = z0 + r; P = np.stack([x * (0.72 * np.sin(w[0] * t + f[0]) + 0.28 * np.sin(2.3 * t + f[1])), y * (0.72 * np.cos(w[1] * t * 1.27 + f[2]) + 0.28 * np.sin(1.7 * t + f[3])), e + (z1 - e - r) * (0.5 + 0.5 * np.sin(0.61 * w[2] * t + f[4]) * (0.8 + 0.2 * np.sin(2.9 * t + f[5])))], 1)
    k.tube(cell, [tuple(p) for p in P], r, n, smooth=2, dens=0.0); return P

def _rca(k, p, d, col):
    """Phono plug: coloured sleeve, collar, pin. p = where the cable ends, d = its direction."""
    i = len(k.parts); k.lathe(col, [(0.0017, -0.006), (0.0034, -0.002), (0.0050, 0.006), (0.0052, 0.024), (0.0046, 0.0250), (0, 0.0250)], n=12, dens=0.0); k.lathe("brass", [(0.0041, 0.0250), (0.0041, 0.0320), (0.0034, 0.0320), (0.0034, 0.0262), (0, 0.0262)], n=12, dens=0.0); k.cyl("brass", 0.0014, 0.0165, (0, 0, 0.0255), n=8, bev=0.0005, dens=0.0)
    k.turn(Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4(), i)

def brick(k, n=0, loose=False, **_):
    """Power brick for the wall: shell of two halves, two prongs, a stub of cord with a knot of itself round it."""
    w, d, h = BRICK[n % 2]; c = ("black", "dark_grey")[n % 2]; k.box(c, (w, d, h), (0, 0, h / 2), bev=0.0045, segs=2, dens=1.0); k.tube("rubber", [(x, 0.004, z + h / 2) for x, z in hl.rounded_rect(w + 0.0004, h + 0.0004, 0.0045, 2)], 0.0005, 4, closed=True, dens=0.0)
    for s in (-1, 1): k.box("brass", (0.0015, 0.0170, 0.0063), (s * 0.00635, d / 2 + 0.0080, h * 0.70), bev=0.0004, segs=1)
    k.box("aged_white" if n % 2 else "grey", (w * 0.72, 0.0004, h * 0.44), (0, -d / 2 - 0.0001, h * 0.46), bev=0, segs=1, dens=0.0)
    r = 0.0019; k.lathe(c, [(0.0019, -0.016), (0.0036, -0.004), (0.0044, 0.002), (0, 0.002)], (w * 0.22, 0, 0.0), n=10, dens=0.0); P = [(w * 0.22, 0, -0.014)]
    for i in range(29): a = 0.7 + i * 2 * math.pi / 12; P.append(((w / 2 + 0.0035) * math.cos(a) * (1.10 if abs(math.cos(a)) < 0.8 else 1.0), (d / 2 + 0.0045) * math.sin(a) * 1.10, 0.012 + 0.0042 * i / 12 * 1.0 + 0.003 * math.sin(a * 2)))
    P += [(w * 0.62, -d * 0.55, 0.030), (w * 0.70, -d * 0.62, 0.046)]; k.tube(c, P, r, 5, smooth=2, dens=0.0); k.cyl(c, 0.0050, 0.020, (w * 0.70, -d * 0.62, 0.046), (-14, 6, 0), n=10, bev=0.001, dens=0.0); k.cyl("chrome", 0.0027, 0.0095, (w * 0.716, -d * 0.505, 0.0655), (-14, 6, 0), n=8, bev=0.0003, dens=0.0)
    k.turn(Matrix.Rotation(math.radians(90), 4, "X")); k.middle(); k.done((0.145, 0.110)[n % 2], "plastic", "power supply", rest="lie")

def coil(k, cell="aged_white", **_):
    """A lead wound up by the one who does it right, once, and tied."""
    k.coil(cell, (0, 0, 0), 0.052, 0.040, 4.5, 0.0024, 5, 18, 0.8, [(0.062, -0.012, 0.0026), (0.080, -0.030, 0.0026)]); k.tube("green", [(0.0, 0.040 + 0.010 * math.cos(a), 0.0085 + 0.0092 * math.sin(a)) for a in np.linspace(0, 6.28, 13)[:-1]], 0.0011, 4, closed=True, dens=0.0); k.tube("green", [(0.0, 0.051, 0.012), (0.004, 0.058, 0.017), (0.011, 0.062, 0.016)], 0.0009, 4, smooth=3, dens=0.0)
    k.box("aged_white", (0.024, 0.0120, 0.0072), (0.0905, -0.0405, 0.0040), (0, 0, -45), bev=0.002, dens=1.0); k.box("chrome", (0.0120, 0.0116, 0.0044), (0.1030, -0.0530, 0.0040), (0, 0, -45), bev=0.0004, segs=1, dens=1.0)
    k.col((0.104, 0.082, 0.016), (0, 0, 0.008)); k.col((0.030, 0.012, 0.0075), (0.094, -0.044, 0.0040), (0, 0, -45)); k.done(0.045, "rubber", "cable", com=(0.004, -0.002, 0.006))

LEAD = [(-0.210, 0.050), (-0.150, 0.075), (-0.070, 0.040), (-0.020, -0.030), (0.040, -0.060), (0.095, -0.020), (0.075, 0.035), (0.020, 0.030), (0.030, -0.025), (0.120, -0.060), (0.190, -0.020)]
def loose(k, cell="black", **_):
    """One lead dropped on the floor: a slack bend with one loop (points 8 and 9 lie on the first pass), plugs at both ends."""
    r = 0.0026; C = [(x, y, r + (2 * r + 0.0004 if i in (8, 9) else 0.0)) for i, (x, y) in enumerate(LEAD)]; k.tube(cell, C, r, 6, smooth=6, dens=1.0)
    for p, q, m in ((C[0], C[1], "aged_white"), (C[-1], C[-2], "chrome")): d = Vector((p[0] - q[0], p[1] - q[1], 0)).normalized(); a = math.degrees(math.atan2(d.y, d.x)); k.box(cell, (0.030, 0.0125, 0.0085), (p[0] + d.x * 0.012, p[1] + d.y * 0.012, 0.0043), (0, 0, a), bev=0.002, dens=1.0); k.box(m, (0.0130, 0.0110, 0.0045), (p[0] + d.x * 0.033, p[1] + d.y * 0.033, 0.0043), (0, 0, a), bev=0.0004, segs=1, dens=1.0)
    for i in range(0, len(C) - 1, 2): A, B = Vector(C[i]), Vector(C[i + 2]); k.col(((B - A).length, 0.018, 0.0055), ((A.x + B.x) / 2, (A.y + B.y) / 2, 0.00275), (0, 0, math.degrees(math.atan2(B.y - A.y, B.x - A.x))))
    k.done(0.060, "rubber", "cable", com=(0, 0, 0.003), friction=0.9)

def box(k, things=True, **_):
    k.box("#kraft", (W, D, T), (0, 0, T / 2), bev=0.0008, segs=1, dens=0.06)
    for s in (-1, 1): k.box("#kraft", (T, D, H - T), (s * (W - T) / 2, 0, T + (H - T) / 2), bev=0.0008, segs=1, dens=0.06); k.box("#kraft", (W - 2 * T, T, H - T), (0, s * (D - T) / 2, T + (H - T) / 2), bev=0.0008, segs=1, dens=0.06)
    _flap(k, (-W / 2 + T / 2, 0, H - 0.001), (-1, 0), D, 0.148, -47); _flap(k, (W / 2 - T / 2, 0, H - 0.001), (1, 0), D, 0.148, 64); _flap(k, (0, D / 2 - T / 2, H - 0.001), (0, 1), W, 0.148, 84)
    k.box("#kraft", (W - 0.016, T * 0.9, 0.090), (0, -D / 2 + T * 1.75, H - 0.047), (-3, 0, 0), bev=0.0008, segs=1, dens=0.06)          # the front flap, pushed in; the knot begins below it
    k.tape("#cables", (0.012, -D / 2 - 0.0002, 0.104), (0, 1.6, 0)); k.stick("#st_rocket", (-0.158, -D / 2 - 0.0005, 0.043), (0, 14, 0), w=0.036)          # Theo was here
    k.picture("brown_tape", 0.050, 0.056, (0.0, -D / 2 - 0.0004, 0.028))
    for i, (c, r, n) in enumerate((("black", 0.0034, 3.4), ("rubber", 0.0026, 3.8), ("aged_white", 0.0024, 3.2), ("grey", 0.0030, 2.8), ("blue", 0.0027, 2.6))): _knot(k, c, r, 11 + i * 7, n)
    # the lead of the video recorder: three thin cables side by side, out of the knot, over the front edge, down
    for i, c in enumerate(("yellow", "red", "white")):
        x = 0.152 + 0.0052 * (i - 1); f = [(0, 0, 0), (0.004, -0.006, 0.004), (-0.007, 0.004, -0.002)][i]; y = -D / 2; e = (x + 0.022 * (i - 1) + 0.006, y - 0.0060, H - 0.098 + 0.013 * i)
        P = [(x - 0.060, 0.020, 0.110), (x - 0.030, -0.050, 0.150), (x - 0.006, y + 0.040, H - 0.030), (x, y + 0.010, H + 0.0055), (x + 0.001, y - 0.0070, H + 0.0010), (x + 0.004 + f[0], y - 0.0105, H - 0.045), e]; k.tube("black", P, 0.0017, 5, smooth=5, dens=0.0); _rca(k, e, (0.10 * (i - 1), -0.02, -1), c)
    k.tub(W, D, H, T, T); k.col((W - 0.020, D - 0.020, FILL - 0.020), (0, 0, T + (FILL - 0.020) / 2)); k.done(1.65, "cardboard", "box of cables", com=(0, 0, 0.085), friction=0.7)
    if things:                                         # they lie on the knot (its collider ends at FILL - 0.016)
        z = FILL - 0.016 + LIFT; c = k.child("brick_0", (-0.088, 0.036, z), (0, 0, 38), 0); brick(c, 0); c = k.child("brick_1", (0.040, 0.052, z), (0, 0, -64), 1); brick(c, 1); c = k.child("coil", (-0.040, -0.066, z), (0, 0, 12), 2); coil(c)

build = assembler({"box": box, "brick": brick, "coil": coil, "loose": loose})
