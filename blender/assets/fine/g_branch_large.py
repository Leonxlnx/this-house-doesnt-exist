"""Stoneware vase with ONE large olive branch, the single big green thing of a table (STYLE.md: fewer, bigger). Vase 0.24 wide and 0.30 high, everything together about 0.95 high and 0.80 wide.
Origin on the table, middle of the foot. Params: glaze (material of the vase), size (scale of the branch), turn (degrees, where the branch leans to), seed: another branch."""
import math, random, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import np_mesh
META = {"id": "g_branch_large", "size": [0.80, 0.55, 0.95], "room": "f1_dining"}
# outer profile (r, z) of a thrown bottle vase: foot, full belly, shoulder, short neck, rolled lip
PROF = [(0.066, 0.0), (0.070, 0.004), (0.094, 0.040), (0.114, 0.095), (0.120, 0.145), (0.112, 0.195), (0.086, 0.236), (0.058, 0.258), (0.0470, 0.274), (0.0475, 0.288), (0.0535, 0.297)]
WALL = 0.0065

def _leaf(V, F, UV, p, d, up, L, w, curl):
    """Narrow leaf, folded along its midrib, upper side and silver underside: 20 triangles. Left half of the picture is the upper side, the right half the underside."""
    d = d / np.linalg.norm(d); s = np.cross(d, up); s /= max(np.linalg.norm(s), 1e-6); n = np.cross(s, d); b = len(V); st = ((0.0, 0.10), (0.30, 0.94), (0.66, 0.84)); m = 3; tip = b + 9
    for t, k in st: c = p + d * L * t - n * (curl * L * t * t); V.extend([c - s * w * k + n * w * 0.28 * k, c, c + s * w * k + n * w * 0.28 * k])
    V.append(p + d * L - n * curl * L)
    for under in (0, 1):
        at = lambda a, c: (0.5 * under + 0.02 + 0.46 * (0.5 + (a - 1) * 0.5 * st[c][1]), st[c][0]); end = (0.5 * under + 0.25, 1.0)
        for j in (0, 1):
            for i in range(m - 1): c = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)][::-1 if under else 1]; F.append([b + r * 3 + a for a, r in c]); UV.extend(at(*q) for q in c)
            f, uv = [tip - 3 + j, tip - 2 + j, tip], [at(j, m - 1), at(j + 1, m - 1), end]; F.append(f[::-1] if under else f); UV.extend(uv[::-1] if under else uv)

def _unit(v): return v / max(np.linalg.norm(v), 1e-9)

def branch(ctx, seed, size, turn):
    """One cut branch: a main stem that leaves the neck steeply, leans to one side and bends down a little at its end; side shoots all the way, long ones below, short ones above; leaves in opposite pairs, each pair a quarter turned."""
    R = random.Random(seed * 17 + 3); bark = ctx.mat("liv_twig"); P, LV, LF, LU = [], [], [], []; up = np.array([0.0, 0.0, 1.0]); a0 = math.radians(turn); side = np.array([math.cos(a0), math.sin(a0), 0.0]); lat = np.array([-side[1], side[0], 0.0])
    def leaves(pts, first, n, L0, dense):
        """Pairs along the polyline from point `first` on."""
        acc = [0.0]
        for q, w in zip(pts, pts[1:]): acc.append(acc[-1] + float(np.linalg.norm(w - q)))
        s, k, roll = acc[first], 0, R.uniform(0, 3.1); end = acc[-1]
        while s < end - 0.002:
            i = max(j for j in range(len(acc)) if acc[j] <= s); i = min(i, len(pts) - 2); f = (s - acc[i]) / max(acc[i + 1] - acc[i], 1e-9); p = pts[i] + (pts[i + 1] - pts[i]) * f; t = _unit(pts[i + 1] - pts[i]); e = _unit(np.cross(t, up) if abs(t[2]) < 0.97 else np.cross(t, side)); g = np.cross(e, t)
            grow = min(1.0, 0.62 + 1.1 * (end - s) / max(end - acc[first], 1e-6)); ph = roll + k * 1.42
            for q in (0, 1):
                if R.random() < 0.07: continue                       # one has fallen off here and there
                o = e * math.cos(ph + math.pi * q) + g * math.sin(ph + math.pi * q); L = L0 * grow * R.uniform(0.84, 1.14); d = t * R.uniform(0.62, 0.95) + o + up * R.uniform(-0.10, 0.22); _leaf(LV, LF, LU, p + o * 0.0010, d, _unit(up + o * 0.4), L, L * R.uniform(0.118, 0.150), R.uniform(0.05, 0.28))
            s += dense * R.uniform(0.86, 1.16); k += 1
        t = _unit(pts[-1] - pts[-2]); _leaf(LV, LF, LU, pts[-1], t + up * 0.1, _unit(up + side * 0.3), L0 * 0.62, L0 * 0.062, 0.05)
    def shoot(p, d, L, r, n, droop):
        pts = [p]; d = _unit(d)
        for i in range(n): d = _unit(d + np.array([R.gauss(0, 0.055), R.gauss(0, 0.055), R.gauss(0, 0.04)]) + up * (0.10 - droop * i / n)); pts.append(pts[-1] + d * L / n)
        return pts
    z0 = PROF[-1][1]; foot = np.array([0, 0, 0.020]) - side * 0.050; neck = np.array([0, 0, z0]) + side * 0.030; d = _unit(neck - foot); main = [foot, foot + (neck - foot) * 0.5, neck]; q, L, n = neck, 0.62 * size, 11
    for i in range(n): d = _unit(d + side * (0.030 + 0.055 * i / n) - up * 0.050 * i / n + lat * R.gauss(0, 0.045) + side * R.gauss(0, 0.030)); q = q + d * L / n; main.append(q)
    r0 = 0.0046; k = len(main) - 1; P.append(hl.tube("stem", [tuple(v) for v in main], r0, mat=bark, n=6, scale=[1.0 if i < 3 else 1 - 0.74 * (i - 2) / (k - 2) for i in range(k + 1)])); leaves(main, 6, 0, 0.084 * size, 0.034)
    for j, i in enumerate((3, 4, 5, 6, 7, 8, 9, 10, 11)):
        s = 1 if j % 2 else -1; t = _unit(main[i + 1] - main[i]) if i + 1 < len(main) else _unit(main[i] - main[i - 1]); out = _unit(lat * s * R.uniform(0.55, 1.0) + side * (R.uniform(-0.95, -0.35) if j in (0, 3, 6) else R.uniform(-0.45, 0.65)) + up * R.uniform(0.05, 0.45)); ln = size * (0.400 - 0.021 * j) * R.uniform(0.88, 1.12)
        S = shoot(main[i], t * 0.62 + out * 0.85, ln, 0.002, 6, 0.24); P.append(hl.tube("twig", [tuple(v) for v in S], 0.0021, mat=bark, n=4, scale=[1 - 0.62 * m / 6 for m in range(7)])); leaves(S, 1, 0, 0.082 * size, 0.0300)
        if j in (0, 1, 2, 3, 5): m = 2 + j % 2; T = shoot(S[m], _unit(S[m + 1] - S[m]) + _unit(np.cross(S[m + 1] - S[m], up)) * (0.8 if j % 4 else -0.8) + up * 0.2, ln * 0.46, 0.0014, 4, 0.2); P.append(hl.tube("twig", [tuple(v) for v in T], 0.0014, mat=bark, n=3, scale=[1 - 0.5 * w / 4 for w in range(5)])); leaves(T, 1, 0, 0.072 * size, 0.0280)
    return [hl.join(P, "stems"), np_mesh("leaves", np.array(LV), LF, LU, ctx.mat("liv_olive_leaf"), None, angle=60)]

def build(ctx, seed=0, glaze="liv_ceramic_plain", size=1.0, turn=0.0):
    root = ctx.root("g_branch_large"); m = ctx.mat(glaze); out = hl.catmull([(r, z, 0) for r, z in PROF], 3); out = [(p[0], p[1]) for p in out]; rl, zl = out[-1]
    inn = [(max(r - WALL, 0.002), max(z, 0.010)) for r, z in out if z > 0.012]; lip = [(rl - WALL * 0.15, zl + WALL * 0.36), (rl - WALL * 0.50, zl + WALL * 0.50), (rl - WALL * 0.85, zl + WALL * 0.34)]
    pot = hl.lathe("vase", [(0, 0.0014), (0.058, 0.0014), (0.061, 0)] + out + lip + inn[::-1][::3] + [(0, 0.010)], mat=m, n=40); dark = hl.cyl("water", PROF[4][0] - WALL - 0.0012, 0.0006, (0, 0, 0.150), ctx.mat("liv_black_wood"), None, 0, 20)          # nobody sees farther down the neck than this
    o = hl.join([pot, dark, *branch(ctx, seed, size, turn)], "g_branch_large_body"); o.parent = root
    ctx.hs(root, {"prop": True, "mass": 2.8, "mat": "ceramic", "collider": "compound", "breakable": True, "name": "vase"})
    ctx.col(root, (0.206, 0.206, 0.170), (0, 0, 0.125)); ctx.col(root, (0.110, 0.110, 0.012), (0, 0, 0.006)); ctx.col(root, (0.092, 0.092, 0.100), (0, 0, 0.250)); return root
