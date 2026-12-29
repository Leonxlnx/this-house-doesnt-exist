"""Ball net of the kids: nylon net with a cord, three balls in it. kind: net (hangs on a hook: origin on the wall at the height where the hook carries the cord, the net hangs in front of the wall, front -Y; out = distance of the cord from the wall).
Balls: red playground ball 8 1/2 in, volleyball 8 1/4 in, small green ball of Theo 6 in. The net is the taut hull of the balls and of the knot, drawn as diamonds.
On another hook: rope (jump rope, Nora's, thrown over the hook)."""
import math
import numpy as np
import hl
from out_kit import RAD, assembler
META = {"id": "lg_net", "size": [0.36, 0.27, 0.72], "room": "garage"}
# (x, distance of the middle from the wall, height below the hook, radius, colour): each one touches the next, none is inside another, all are clear of the wall
BALLS = [(0.012, 0.124, -0.600, 0.108, "red"), (-0.0800, 0.112, -0.4094, 0.1035, "cream"), (0.0970, 0.130, -0.4364, 0.076, "bristle_green")]
KNOT = (0.0, 0.060, -0.165)

def _hull(z, n, turn):
    """Distance from the axis to the taut net at height z for n directions. The hull of balls = all balls between them."""
    B = np.array([(x, -y, h, r) for x, y, h, r, _c in BALLS] + [(KNOT[0], -KNOT[1], KNOT[2], 0.006)]); S = 12; w = np.array([(a, b, c, S - a - b - c) for a in range(S + 1) for b in range(S + 1 - a) for c in range(S + 1 - a - b)]) / S; Q = w @ B; h = Q[:, 3] ** 2 - (z - Q[:, 2]) ** 2; Q, h = Q[h > 1e-9], np.sqrt(h[h > 1e-9]); c = np.array([Q[:, 0].mean(), Q[:, 1].mean()]) if len(Q) else np.array([KNOT[0], -KNOT[1]]); out = []
    for i in range(n):
        a = 2 * math.pi * i / n + turn; d = np.array([math.cos(a), math.sin(a)]); m = Q[:, :2] - c; b = m @ d; e = h ** 2 - ((m ** 2).sum(1) - b ** 2); ok = e > 0; R = float((b[ok] + np.sqrt(e[ok])).max()) if ok.any() else 0.004; out.append((c[0] + d[0] * (R + 0.0016), min(c[1] + d[1] * (R + 0.0016), -0.0030), z))
    return out

def net(k, **_):
    r = k.r
    for i, (x, y, z, q, c) in enumerate(BALLS):
        k.sphere(c, q, (x, -y, z), n=26, dens=0.02); tilt = hl.Matrix.Translation((x, -y, z)) @ hl.Matrix.Rotation(0.7 + i * 1.3, 4, "Z") @ hl.Matrix.Rotation(0.5 + i, 4, "X")
        lines = {0: [(0, 1.0)], 1: [(0, 1.0), (0.42, 0.907), (-0.42, 0.907)], 2: [(0, 1.0)]}[i]          # moulded seams
        for h, f in lines: k.tube("grey" if i == 1 else c, [tuple(tilt @ hl.Vector((q * f * math.cos(t), q * f * math.sin(t), q * h))) for t in [2 * math.pi * j / 40 for j in range(40)]], 0.0011, 4, closed=True, dens=0)
    n, z0, z1 = 13, BALLS[0][2] - BALLS[0][3] + 0.0085, KNOT[2] - 0.002; m = 24; Z = [z0 + (z1 - z0) * (j / m) ** 0.94 for j in range(m + 1)]; G = [_hull(z, n, math.pi * j / n) for j, z in enumerate(Z)]          # every level is turned by half a mesh: the knots of the diamonds
    for i in range(n):
        for s in (0, 1):
            # one strand goes left, one goes right: at level j the point i - ceil or floor of j / 2
            k.tube("dark_grey", [G[j][(i - (j + 1) // 2 if s else i + j // 2) % n] for j in range(m + 1)], 0.0013, 3, dens=0.5)
    b = G[0]; k.tube("dark_grey", [tuple(p) for p in b], 0.0016, 4, closed=True, dens=0); k.sphere("dark_grey", 0.0095, (KNOT[0], -KNOT[1], KNOT[2]), 10, scale=(1, 1, 1.3))
    k.tube("dark_grey", [(KNOT[0], -KNOT[1], KNOT[2]), (0.014, -KNOT[1] + 0.012, -0.085), (0.0105, -0.030, -0.006), (0.0, -0.028, 0.0026), (-0.0105, -0.030, -0.006), (-0.013, -KNOT[1] + 0.014, -0.080), (KNOT[0], -KNOT[1], KNOT[2])], 0.0023, 6, smooth=4); k.tube("dark_grey", [(0.004, -KNOT[1] - 0.004, KNOT[2]), (0.030, -KNOT[1] - 0.020, KNOT[2] - 0.040), (0.036, -KNOT[1] - 0.030, KNOT[2] - 0.100)], 0.0020, 5, smooth=4)          # the loop over the hook, the loose end
    for x, y, z, q, _c in BALLS: k.col((2 * q, 2 * q, 2 * q), (x, -y, z), kind="sphere")
    k.done(1.05, "rubber", "net with balls", rest=None, com=(0.0, -0.110, -0.47), hang=[0, -0.028, 0.0])

def rope(k, **_):
    """Jump rope, 2.4 m, purple handles with a grey grip, doubled over the hook; the handles hang at two heights."""
    for s, L in ((-1, 0.760), (1, 0.690)):
        k.tube("pink", [(0.0, -0.026, 0.0042), (s * 0.012, -0.030, -0.030), (s * 0.026, -0.027, -L * 0.45), (s * 0.034, -0.024, -L * 0.8), (s * 0.030, -0.023, -L)], 0.0034, 7, smooth=5); k.lathe("blue", [(0, 0), (0.0080, 0), (0.0115, -0.006), (0.0125, -0.050), (0.0150, -0.118), (0.0140, -0.126), (0, -0.127)][::-1], (s * 0.030, -0.023, -L + 0.004), n=16); k.lathe("grey", [(0.0128, -0.054), (0.0141, -0.058), (0.0152, -0.100), (0.0147, -0.104)][::-1], (s * 0.030, -0.023, -L + 0.004), n=16)
    k.tube("pink", [(0.004, -0.031, 0.0035), (0.020, -0.040, -0.050), (0.052, -0.036, -0.300), (0.016, -0.034, -0.470), (-0.040, -0.036, -0.330), (-0.018, -0.040, -0.060), (-0.004, -0.031, 0.0035)], 0.0034, 7, smooth=6); k.col((0.090, 0.040, 0.820), (0, -0.026, -0.410)); k.done(0.16, "plastic", "jump rope", rest=None, com=(0, -0.026, -0.5), hang=[0, -0.026, 0.0])

build = assembler({"net": net, "rope": rope})
