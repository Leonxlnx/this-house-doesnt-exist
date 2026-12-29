"""The long hose of the vacuum, taken off for the stairs, and its crevice tool. kind: hose (38 mm outside, 1.6 m, lies in an S on the floor, 0.79 x 0.31 m, cuffs at both ends; mirror=True turns the S over), crevice (flat nozzle 235 mm, lint in its mouth), brush (round dusting brush).
Dark grey ribbed plastic with a strip of tape where it had a crack."""
import math
import hl
from out_kit import RAD, assembler, np
META = {"id": "lg_vachose", "size": [0.79, 0.31, 0.05], "room": "f2_hall"}
R = 0.0190; KX, KY = 0.84, 0.80          # so much of the strip along the wall may it take
PATH = [(-0.395, 0.135), (-0.250, 0.158), (-0.060, 0.140), (0.130, 0.146), (0.300, 0.118), (0.405, 0.020), (0.350, -0.098), (0.195, -0.118), (0.030, -0.052), (-0.130, -0.036), (-0.270, -0.080), (-0.385, -0.140)]

def hose(k, mirror=False, **_):
    s = -1 if mirror else 1; Q = np.array(hl.catmull([(x * KX, s * y * KY, 0) for x, y in PATH], 14))[:, :2]; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); n = int(d[-1] / 0.0052); u = np.linspace(0, d[-1], n); X = np.stack([np.interp(u, d, Q[:, j]) for j in (0, 1)], 1)
    k.tube("dark_grey", [(x, y, R) for x, y in X], R, 9, scale=[1.0 if i % 2 else 0.90 for i in range(n)], dens=0.35)
    for i, j in ((0, 6), (-1, -7)):          # cuffs: stiff, a little thicker, they carry the end 2 mm above the floor
        p, q = X[i], X[j]; t = (p - q) / np.linalg.norm(p - q); a = p - t * 0.012; b = p + t * 0.072; k.rod("black", (*a, R + 0.0030), (*b, R + 0.0030), R + 0.0028, 18); k.rod("grey", (*(b - t * 0.004), R + 0.0030), (*(b + t * 0.0030), R + 0.0030), R - 0.0010, 18)
    m = int(n * 0.36); k.tube("duct", [(x, y, R) for x, y in X[m:m + 11]], R + 0.0009, 14, dens=0.5)          # tape
    N = 12; W = [X[int(i * (n - 1) / N)] for i in range(N + 1)]
    for a, b in zip(W[:-1], W[1:]): L = float(np.linalg.norm(b - a)); k.col((L * 0.98, 2 * R * 0.94, 2 * R), (*((a + b) / 2), R), (0, 0, math.degrees(math.atan2(*(b - a)[::-1]))))
    k.done(0.62, "plastic", "vacuum hose", friction=0.7)

def crevice(k, **_):
    S = []
    for y, w, h in ((0.1175, 0.0375, 0.0375), (0.0800, 0.0365, 0.0365), (0.0550, 0.0390, 0.0270), (0.0200, 0.0400, 0.0180), (-0.0800, 0.0360, 0.0135), (-0.1175, 0.0350, 0.0125)): S.append([(x, y, z) for x, z in hl.rounded_rect(w, h, h * 0.49, 5)])
    k.loft("dark_grey", S, dens=0.35); k.lathe("black", [(0.0155, 0.0003), (0, 0.0003)], (0, 0.1175, 0), (0, 0, 180), axis="y", n=18, dens=0); k.box("black", (0.027, 0.0006, 0.0070), (0, -0.1177, 0), bev=0); k.lump("#dull_grey", (0.018, 0.016, 0.010), (0.004, -0.120, 0.0), rough=0.35, n=8, dens=0.05); k.done(0.052, "plastic", "crevice tool", collider="hull", rest="lie")

def brush(k, **_):
    k.lathe("dark_grey", [(0.0150, 0.0), (0.0178, 0.0), (0.0184, 0.030), (0.0200, 0.036), (0.0310, 0.052), (0.0330, 0.058), (0.0330, 0.066), (0.0290, 0.066), (0.0170, 0.036), (0.0150, 0.0)], n=26, dens=0.9); k.lathe("bristle_dark", [(0.0310, 0.064), (0.0325, 0.066), (0.0350, 0.088), (0.0330, 0.0885), (0.0285, 0.0660), (0.0310, 0.064)], n=40, dens=0.4); k.turn(hl.Matrix.Rotation(RAD(90), 4, "X")); k.done(0.060, "plastic", "dusting brush", collider="hull", rest="lie")

build = assembler({"hose": hose, "crevice": crevice, "brush": brush})
