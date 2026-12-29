"""Folding steel step stool, two steps with rubber treads and a hand bar. folded=True: flat, stands on its feet, lean it against a wall with rot=(-7, 0, z). Can be climbed (box colliders)."""
import math
import hl
from mathutils import Matrix
from st_common import Kit, assembler
META = {"id": "step_stool", "size": [0.46, 0.52, 0.82], "room": "garage"}

def _tread(k, w, d, c, a=0.0):
    """Moulded step, centre of its top at c, tilted by a degrees about X."""
    i0 = len(k.parts); k.box("black", (w, d, 0.020), (0, 0, -0.010), bev=0.006, segs=3); k.box("grey" if False else "white_enamel", (w - 0.012, d - 0.012, 0.012), (0, 0, -0.024), bev=0.002)
    for i in range(9): k.box("rubber", (w - 0.040, 0.0095, 0.0024), (0, (i - 4) * d / 10.2, 0.0004), bev=0.0009, segs=1)
    k.turn(Matrix.Translation(c) @ Matrix.Rotation(math.radians(a), 4, "X"), i0)

def stool(k, folded=False, colour="white_enamel", **_):
    r = 0.0110; w1, w2 = 0.205, 0.178; n = 10
    if not folded:
        for s in (-1, 1):
            k.tube(colour, [(s * w1, -0.232, 0.012), (s * w1, 0.062, 0.470), (s * w1, 0.140, 0.600), (s * w1 * 0.96, 0.186, 0.775)], r, n, fillet=0.05); k.tube(colour, [(s * w2, 0.232, 0.012), (s * w2, -0.052, 0.455)], r * 0.92, n)
            for x, y, a in ((w1, -0.236, -33), (w2, 0.236, 33)): k.box("rubber", (0.031, 0.040, 0.026), (s * x, y, 0.0132), bev=0.005)
            k.box("steel", (0.0035, 0.018, 0.250), (s * (w2 + 0.0135), 0.055, 0.345), (-62, 0, 0), bev=0.0006, segs=1); [k.cyl("steel", 0.0052, 0.007, (s * (w1 - 0.0140 + 0.0), y, z), axis="x", n=10, origin="center", bev=0.0014) for y, z in ((0.052, 0.440), (-0.090, 0.238), (0.150, 0.288))]
        k.tube(colour, [(-w1 * 0.96, 0.186, 0.775), (-w1 * 0.93, 0.192, 0.797), (-w1 * 0.80, 0.194, 0.806), (w1 * 0.80, 0.194, 0.806), (w1 * 0.93, 0.192, 0.797), (w1 * 0.96, 0.186, 0.775)], r, n); k.cyl("black", 0.0160, 0.215, (0, 0.194, 0.806), axis="x", n=16, origin="center", bev=0.004)
        k.tube(colour, [(-w2, 0.205, 0.054), (w2, 0.205, 0.054)], 0.0085, 8); k.tube(colour, [(-w1, -0.204, 0.056), (w1, -0.204, 0.056)], 0.0085, 8); _tread(k, 0.375, 0.245, (0, 0.008, 0.482)); _tread(k, 0.375, 0.170, (0, -0.158, 0.245))
        k.box("yellow", (0.070, 0.0004, 0.030), (0.10, -0.1172, 0.458), bev=0); k.col((0.385, 0.250, 0.030), (0, 0.008, 0.467)); k.col((0.385, 0.175, 0.030), (0, -0.158, 0.230))
        for s in (-1, 1): k.col((0.024, 0.544, 0.024), (s * w1, -0.085, 0.241), (57.3, 0, 0)); k.col((0.022, 0.53, 0.022), (s * w2, 0.090, 0.233), (-57.3, 0, 0)); k.col((0.024, 0.024, 0.34), (s * w1, 0.130, 0.635), (-15, 0, 0)); k.col((0.031, 0.045, 0.026), (s * w1, -0.236, 0.0135)); k.col((0.031, 0.045, 0.026), (s * w2, 0.236, 0.0135))
        k.col((0.39, 0.030, 0.030), (0, 0.193, 0.806))
    else:
        for s in (-1, 1): k.tube(colour, [(s * w1, 0, 0.012), (s * w1, 0, 0.545), (s * w1, 0.012, 0.700), (s * w1 * 0.96, 0.012, 0.880)], r, n, fillet=0.05); k.tube(colour, [(s * w2, 0.026, 0.030), (s * w2, 0.026, 0.560)], r * 0.92, n); k.box("rubber", (0.031, 0.036, 0.026), (s * w1, 0, 0.0132), bev=0.005); k.box("rubber", (0.031, 0.036, 0.026), (s * w2, 0.026, 0.030), bev=0.005)
        k.tube(colour, [(-w1 * 0.96, 0.012, 0.880), (-w1 * 0.80, 0.014, 0.910), (w1 * 0.80, 0.014, 0.910), (w1 * 0.96, 0.012, 0.880)], r, n, fillet=0.02); k.cyl("black", 0.0160, 0.215, (0, 0.014, 0.910), axis="x", n=16, origin="center", bev=0.004); _tread(k, 0.375, 0.245, (0, -0.030, 0.480), 90); _tread(k, 0.375, 0.170, (0, -0.030, 0.235), 90)
        k.col((0.44, 0.070, 0.62), (0, -0.004, 0.310)); k.col((0.42, 0.034, 0.30), (0, 0.010, 0.775))
    k.done(5.2, "metal", "step stool", friction=0.75, com=(0, 0.004, 0.36 if not folded else 0.42))

build = assembler({"stool": stool})
