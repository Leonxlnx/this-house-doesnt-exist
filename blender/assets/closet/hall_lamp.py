"""The old table lamp that nobody throws away: green ginger jar on a wooden foot, brass neck, harp, a linen shade that sits crooked and has a dent, the flex wound round the neck, Mark's tag on it. No bulb, not plugged in (so no behaviour "lamp").
shade False: only the base. Origin: base, middle."""
import math
import numpy as np
from hall_kit import Matrix, assembler
META = {"id": "hall_lamp", "size": [0.36, 0.36, 0.56], "room": "f1_foyer"}

def lamp(k, shade=True, **_):
    k.lathe("%wood_old", [(0, 0), (0.070, 0), (0.073, 0.004), (0.070, 0.010), (0.060, 0.016), (0.058, 0.022), (0, 0.022)], n=28, dens=0.7)
    k.lathe("%cer_green", [(0, 0.022), (0.050, 0.022), (0.056, 0.026), (0.070, 0.060), (0.083, 0.105), (0.088, 0.145), (0.082, 0.185), (0.062, 0.214), (0.040, 0.226), (0.034, 0.236), (0.037, 0.246), (0, 0.246)], n=32, smooth=2, dens=0.9)
    k.lathe("brass", [(0, 0.246), (0.040, 0.246), (0.041, 0.250), (0.020, 0.256), (0.0075, 0.262), (0.0075, 0.296), (0.0165, 0.300), (0.0165, 0.322), (0.0190, 0.326), (0.0190, 0.352), (0.0170, 0.354), (0.0150, 0.352), (0.0150, 0.332), (0, 0.332)], n=20, dens=2.0)          # neck, socket without a bulb
    k.cyl("black", 0.0032, 0.016, (0.0180, 0, 0.312), axis="x", n=8, dens=0)
    harp = [(math.sin(t) * 0.054, 0, 0.404 - math.cos(t) * 0.100) for t in np.linspace(0.32, 2 * math.pi - 0.32, 17)]; k.tube("brass", harp, 0.0018, 5, dens=0); k.lathe("brass", [(0, 0.502), (0.0060, 0.502), (0.0045, 0.508), (0.0085, 0.516), (0.0060, 0.526), (0, 0.529)], n=12, dens=0)
    if shade:
        q = len(k.parts); z0, z1, r0, r1 = 0.270, 0.500, 0.178, 0.112; prof = [(r0, z0), (r0 + 0.0008, z0 + 0.010), (r0, z0 + 0.0102), (r1 + 0.0006, z1 - 0.0102), (r1 + 0.0014, z1 - 0.010), (r1 + 0.0008, z1), (r1 - 0.0006, z1), (r1 - 0.0010, z1 - 0.004), (r0 - 0.0014, z0 + 0.004), (r0 - 0.0010, z0), (r0, z0)]; k.lathe("%shade_linen", prof, n=36, dens=0.3)
        k.tube("brass", [(-r1, 0, z1 - 0.008), (-0.030, 0, z1 - 0.004), (0.030, 0, z1 - 0.004), (r1, 0, z1 - 0.008)], 0.0014, 5, dens=0); k.tube("brass", [(0, -r1, z1 - 0.008), (0, r1, z1 - 0.008)], 0.0014, 5, dens=0)
        def dent(P): d = np.exp(-(((P[:, 0] - 0.120) / 0.050) ** 2 + ((P[:, 1] + 0.105) / 0.050) ** 2 + ((P[:, 2] - 0.330) / 0.045) ** 2)); Q = P.copy(); Q[:, 0] -= 0.016 * d; Q[:, 1] += 0.014 * d; return Q
        k.bend(dent, len(k.parts) - q, 40); k.turn(Matrix.Translation((0, 0, 0.385)) @ Matrix.Rotation(math.radians(4.5), 4, "X") @ Matrix.Rotation(math.radians(-3.0), 4, "Y") @ Matrix.Translation((0, 0, -0.385)), q)
    # flex: four turns round the neck below the shade, the plug hangs in front of the jar
    P = [(0.0, 0.0145, 0.262)] + [((0.034 + 0.0016 * (i % 3)) * math.cos(t), (0.034 + 0.0016 * (i % 3)) * math.sin(t), 0.2548 + 0.0036 * (i / 12) + 0.0012 * math.sin(i)) for i, t in enumerate(np.linspace(1.6, 1.6 + 2 * math.pi * 3.7, 45))]; e = P[-1]; P += [(e[0] * 1.5, e[1] * 1.5, 0.258), (e[0] * 2.4, e[1] * 2.4, 0.225), (e[0] * 2.75, e[1] * 2.75, 0.180), (e[0] * 2.70, e[1] * 2.70, 0.140)]; k.tube("aged_white", P, 0.0025, 5, dens=0)
    a = math.degrees(math.atan2(e[1], e[0])); x, y = e[0] * 2.70, e[1] * 2.70; k.box("aged_white", (0.012, 0.024, 0.030), (x, y, 0.127), (0, 0, a), bev=0.003, segs=1, dens=0); [k.box("brass", (0.0014, 0.0062, 0.016), (x - s * 0.0062 * math.sin(math.radians(a)), y + s * 0.0062 * math.cos(math.radians(a)), 0.104), (0, 0, a), bev=0, segs=1, dens=0) for s in (-1, 1)]
    # tag on a string, lies on the belly of the jar: radius 88 mm at z 0.154, 75 mm at 0.198, so the tag leans back by 12 degrees and touches with its lower left edge; the string ends in its hole on the left
    k.cord("%string", [(0.006, -0.036, 0.256), (0.008, -0.050, 0.236), (0.001, -0.0765, 0.2005), (-0.0022, -0.0842, 0.1817)], 0.0009, 4, 3); k.picture("%tag_lamp", 0.086, 0.0435, (0.034, -0.0826, 0.176), (-12, 9, 2)); k.box("%tape_mask", (0.086, 0.0006, 0.0435), (0.034, -0.0820, 0.176), (-12, 9, 2), bev=0, segs=1, dens=0)
    k.col((0.140, 0.140, 0.022), (0, 0, 0.011)); k.col((0.150, 0.150, 0.180), (0, 0, 0.120)); k.col((0.060, 0.060, 0.080), (0, 0, 0.250))
    if shade: k.col((0.250, 0.250, 0.215), (0, 0, 0.385))
    k.done(1.65 if shade else 1.35, "ceramic", "old lamp", heavy=True)

build = assembler({"lamp": lamp})
TRY = [{"kind": "lamp"}]
