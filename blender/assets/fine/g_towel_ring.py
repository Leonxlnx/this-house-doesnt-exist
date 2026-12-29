"""Brass towel ring with a linen hand towel drawn through it once: narrow and pleated in the ring, wider and calmer towards the hem, the front a little longer than the back.
Origin: wall plane, middle of the rosette; front -Y. Ring 0.17 across, towel hangs 0.44 below the ring."""
import math, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import np_mesh, join_at, noise
META = {"id": "g_towel_ring", "size": [0.26, 0.085, 0.60], "room": "f1_powder"}
R, r = 0.082, 0.0045; Y = -0.046                         # ring, its wire, its distance from the wall

def _towel(seed, cloth):
    """One closed strip: up the back, over the wire, down the front. Width and depth of the pleats change with the distance from the ring."""
    zr = -2 * R + 0.004; front, rear = 0.440, 0.385; g = r + 0.0030; S = [(-rear * t, -1) for t in np.linspace(1, 0.04, 8)] + [(None, a) for a in np.linspace(math.pi, 0, 5)] + [(-front * t, 1) for t in np.linspace(0.04, 1, 10)]; nu = 32; V, UV = [], []; arc = 0.0; last = None
    U = np.linspace(0, 1, nu + 1)
    for k, (h, s) in enumerate(S):
        d = 0.0 if h is None else -h; f = min(1.0, d / 0.34); wide = 0.118 + 0.112 * f ** 0.72; A = 0.0105 * (1 - 0.62 * f); x = (U - 0.5) * wide + 0.004 * np.sin(U * 9 + seed) * f
        fold = A * np.sin(2 * math.pi * 4.5 * U + 0.5 * math.sin(d * 7 + seed)) * (1 + 0.35 * np.sin(U * 7.3 + seed)) + 0.0035 * np.sin(U * 5.1 + d * 9 + seed) * f
        if h is None: y = Y - g * math.cos(s) * -1 * -1; z = zr + g * math.sin(s); y = np.full(nu + 1, Y + g * math.cos(s)); y = y + fold * 0.35 * np.sign(math.cos(s)) * abs(math.cos(s)); zz = np.full(nu + 1, z) + 0.0012 * np.sin(U * 28)
        else: side = -1 if s == 1 else 1; y = Y + side * (g + 0.0015 + 0.0035 * f) + fold * (1.0 if s == 1 else 0.55); y = np.minimum(y, -0.0025); y = np.minimum(y, Y - g * 0.4) if s == 1 else np.maximum(y, Y + g * 0.4); zz = zr - d + 0.004 * np.sin(U * 6 + seed) * f
        P = np.column_stack([x, y, zz]); arc += 0 if last is None else float(np.linalg.norm(P[nu // 2] - last[nu // 2])); last = P; V.append(P); UV.append(np.column_stack([U * 0.36, np.full(nu + 1, arc)]))
    V = np.concatenate(V); UV = np.concatenate(UV); n = nu + 1; F, FU = [], []
    for k in range(len(S) - 1):
        for i in range(nu): f = [k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i]; F.append(f); FU += [tuple(UV[q]) for q in f]
    return V, F, FU

def build(ctx, seed=0, cloth="liv_linen_white", metal="k_brass"):
    root = ctx.root("g_towel_ring"); br = ctx.mat(metal); P = [hl.lathe("rosette", [(0.0240, 0), (0.0240, 0.0040), (0.0232, 0.0054), (0.0215, 0.0060), (0.0105, 0.0066), (0.0082, 0.0085), (0.0076, 0.0120), (0.0076, -Y - 0.004), (0.0066, -Y + 0.0045), (0, -Y + 0.0050)], mat=br, n=40, axis="y")]
    P.append(hl.tube("ring", [(R * math.sin(a), Y, -R + R * math.cos(a)) for a in [2 * math.pi * i / 44 for i in range(44)]], r, mat=br, n=10, closed=True)); join_at(P, "g_towel_ring_body", root)
    V, F, FU = _towel(seed, cloth); t = np_mesh("towel", V, F, FU, ctx.mat(cloth), None, angle=80); hl.solidify(t, 0.0018, 0); hl.apply_mods(t); e = hl.empty("towel_hang", (0, 0, 0), root); t.parent = e
    ctx.col(root, (0.050, 0.050, 0.050), (0, -0.025, 0)); return root
