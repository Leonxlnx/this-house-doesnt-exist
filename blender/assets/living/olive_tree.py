"""Potted olive tree, about 2.05 m: twisted multi-stem trunk, airy crown with some 2400 single leaves of every size, no two shoots alike, tapered concrete-look pot with soil and saucer.
Static (45 kg). Origin at the floor, centre of the pot."""
import math, random
import numpy as np
import hl
from living_common import join_at, noise, np_mesh, thin
from vessel import _slim
import lean
META = {"id": "olive_tree", "size": [1.15, 1.15, 2.05], "room": "f1_living"}

@lean.on
def build(ctx, seed=0, height=2.05):
    root = ctx.root("olive_tree"); R = random.Random(seed + 77); bark, up = ctx.mat("liv_olive_bark"), np.array([0, 0, 1.0]); r1, ph = 0.205, 0.40; P = []; LV, LF, LU = [], [], []
    pot = hl.lathe("pot", [(0, 0.012), (0.125, 0.012), (0.130, 0.008), (0.138, 0.012), (0.150, 0.060), (0.178, 0.200), (r1 - 0.004, ph - 0.040), (r1, ph - 0.036), (r1 + 0.006, ph - 0.030), (r1 + 0.007, ph - 0.006), (r1 + 0.003, ph), (r1 - 0.014, ph), (r1 - 0.018, ph - 0.004), (r1 - 0.022, ph - 0.060), (0.150, 0.250), (0, 0.250)], mat=ctx.mat("liv_concrete_pot"), n=96)
    saucer = hl.lathe("saucer", [(0, 0.0015), (0.170, 0.0015), (0.176, 0.0040), (0.186, 0.020), (0.184, 0.0225), (0.180, 0.0215), (0.170, 0.0085), (0, 0.0085)], mat=ctx.mat("liv_concrete_pot"), n=80)
    soil = hl.lathe("soil", [(0, ph - 0.040)] + [(r, ph - 0.040) for r in np.linspace(0.02, r1 - 0.0195, 12)], mat=ctx.mat("liv_soil"), n=48)
    for v in soil.data.vertices: p = np.array([[*v.co]]); v.co.z += 0.010 * noise(p, 18, 3)[0] + 0.005 * noise(p, 60, 4)[0] + 0.016 * math.exp(-(v.co.x ** 2 + v.co.y ** 2) / 0.004)
    thin(join_at([pot, saucer, soil], "olive_pot", root), 0.45)
    def limb(p, d, L, r, depth, gnarl):
        n = max(5, int(L / 0.055)); pts = [p]; d = d / np.linalg.norm(d); w = R.uniform(0, 6)
        for i in range(n):
            d = d + np.array([math.sin(i * 0.9 + w), math.cos(i * 0.75 + w * 1.3), 0]) * gnarl + np.array([R.gauss(0, 0.05), R.gauss(0, 0.05), 0.05 if depth < 2 else -0.015]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
        e = 0.62 if depth < 2 else 0.35; m = [14, 10, 7, 5, 4][min(depth, 4)]; P.append(hl.tube("limb", [tuple(q) for q in pts], r, mat=bark, n=m, scale=[(1 - (1 - e) * i / n) * (1 + (0.10 * math.sin(i * 2.3 + w) if depth < 2 else 0)) for i in range(n + 1)], ))
        return pts, d, r * e
    def frame(t): e = np.cross(t, up); e = e / np.linalg.norm(e) if np.linalg.norm(e) > 1e-3 else np.array([1.0, 0, 0]); return e, np.cross(e, t)
    def twig(p, d, L):
        """Thin shoot with leaves in pairs, slightly drooping."""
        n = 4; pts = [p]; d = d / np.linalg.norm(d); own, side = R.uniform(0.74, 1.16), R.gauss(0, 0.22)          # every shoot has leaves of its own size and hangs a little to one side
        for i in range(n): d = d + np.array([R.gauss(0, 0.11), R.gauss(0, 0.11), R.gauss(0, 0.08) - 0.07]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
        P.append(hl.tube("twig", [tuple(q) for q in pts], 0.0017, mat=bark, n=3, scale=[1 - 0.6 * i / n for i in range(n + 1)]))
        k = int(L / 0.0118)
        for i in range(k):
            s = (i + 1) / k * n; a = min(int(s), n - 1); q = pts[a] + (pts[a + 1] - pts[a]) * (s - a); t = pts[a + 1] - pts[a]; t /= np.linalg.norm(t); e, g = frame(t); ph_ = (i // 2) * 1.57 + (i % 2) * math.pi + R.uniform(-0.35, 0.35); o = e * math.cos(ph_) + g * math.sin(ph_); LL = own * R.uniform(0.044, 0.072) * (0.62 + 0.38 * min(1.0, 2.2 * i / k)) * (1 - 0.30 * max(0.0, i / k - 0.6) / 0.4)
            _slim(LV, LF, LU, q, t * R.uniform(0.45, 1.05) + o * R.uniform(0.6, 1.05) - up * R.uniform(0, 0.25), up + o * 0.25 + e * side + np.array([R.gauss(0, 0.28), R.gauss(0, 0.28), 0]), LL, LL * R.uniform(0.088, 0.140), R.uniform(-0.06, 0.34), i % 3 == 0)
        for i in range(3): o = e * math.cos(2.1 * i + own) + g * math.sin(2.1 * i + own); LL = own * R.uniform(0.026, 0.044); _slim(LV, LF, LU, pts[-1], t * 1.1 + o * R.uniform(0.15, 0.6), up + o * 0.3, LL, LL * 0.115, 0.1)          # the young leaves at the tip
    base = np.array([0, 0, ph - 0.05]); tops = []
    for i in range(3):                                          # three stems grown together at the foot
        a = 2.1 * i + 0.4; o = np.array([math.cos(a), math.sin(a), 0]); pts, d, r = limb(base + o * 0.020, up + o * 0.10, 0.58 + 0.07 * i, 0.0215 - 0.003 * i, 0, 0.085); tops.append((pts, d, r))
    for pts, d, r in tops:
        for b in range(4):
            a = R.uniform(0, 6.28); o = np.array([math.cos(a), math.sin(a), 0]); p = pts[-1] if b < 2 else pts[-1 - b]
            go = b == 0; q, d2, r2 = limb(p - d * 0.004 * go, d * (1.6 if go else 0.8) + o * R.uniform(0.55, 0.95) * (0.35 if go else 1) + up * 0.35, R.uniform(0.30, 0.46), r * (1.0 if go else R.uniform(0.62, 0.85)), 1, 0.07)          # the first one carries the stem on, so that no stump is left
            for c in range(4):
                a = R.uniform(0, 6.28); o = np.array([math.cos(a), math.sin(a), 0]); j = len(q) - 1 - (c % 3); s, d3, r3 = limb(q[j], d2 * 0.8 + o * 0.8 + up * 0.15, R.uniform(0.15, 0.27), r2 * 0.6, 2, 0.06)
                for t in range(5): a = R.uniform(0, 6.28); o = np.array([math.cos(a), math.sin(a), R.uniform(-0.3, 0.6)]); twig(s[len(s) - 1 - t % 4], d3 * 0.8 + o * 0.7, R.uniform(0.11, 0.21))
    wood = hl.join(P, "olive_wood"); V = np.array(LV); lo = max(q[2] for q in V); k = (height - ph) / max(lo - ph, 0.1)
    if abs(k - 1) > 0.002:                                      # exact height, leaves keep their size closely enough
        V[:, 2] = ph + (V[:, 2] - ph) * k
        for v in wood.data.vertices: v.co.z = ph + (v.co.z - ph) * k if v.co.z > ph else v.co.z
    np_mesh("olive_leaves", V, LF, LU, ctx.mat("liv_olive_leaf"), root, angle=60); wood.parent = root; thin(wood, 0.45)
    ctx.col(root, (0.30, 0.30, ph), (0, 0, ph / 2)); ctx.col(root, (0.27, 0.27, ph * 0.6), (0, 0, ph * 0.70), (0, 0, 45)); ctx.col(root, (0.10, 0.10, 0.62), (0, 0, ph + 0.30))
    return root
