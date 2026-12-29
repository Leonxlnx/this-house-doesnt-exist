"""Picture frame moulding: slim mitred strips nailed on the plaster as large quiet fields, the way a new classic house dresses a tall bare wall. Origin: face of the wall at the floor; front -Y, x runs along the wall.
Params: boxes = [[x0, x1, z0, z1], ...] outer edges of the fields, mat, scale of the profile (1 = 31 mm wide, 14 mm deep). Eighty triangles a field, nothing to bump into."""
import hl, sys
import numpy as np
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import np_mesh
META = {"id": "g_panel_mould", "size": [1.5, 0.014, 2.5], "room": "f1_foyer"}
# (from the outer edge towards the middle of the field, off the wall): fillet, ogee up to the round nose, bead, foot
PROFILE = [(0.0, -0.0010), (0.0, 0.0062), (0.0035, 0.0082), (0.0085, 0.0088), (0.0125, 0.0128), (0.0170, 0.0140), (0.0212, 0.0126), (0.0240, 0.0084), (0.0268, 0.0062), (0.0310, 0.0050), (0.0310, -0.0010)]

def build(ctx, seed=0, boxes=((-0.6, 0.6, 0.30, 2.80),), mat="paint_trim_white", scale=1.0):
    root = ctx.root("panel_mould"); V, F, UV = [], [], []; k = [(a * scale, h * scale if h > 0 else h) for a, h in PROFILE]; run = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(k, k[1:])])])
    for q, (x0, x1, z0, z1) in enumerate(boxes):
        C = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(1, 1), (-1, 1), (-1, -1), (1, -1)]          # corners and the way to the middle of the field
        for s in range(4):
            a, b, ia, ib = C[s], C[(s + 1) % 4], I[s], I[(s + 1) % 4]; along = 0 if s % 2 == 0 else 1; n = len(V); shift = 0.37 * s + 1.13 * q
            for d, h in k: V += [(a[0] + ia[0] * d, -h, a[1] + ia[1] * d), (b[0] + ib[0] * d, -h, b[1] + ib[1] * d)]
            for i in range(len(k) - 1): f = [n + 2 * i, n + 2 * i + 1, n + 2 * i + 3, n + 2 * i + 2]; F.append(f); UV += [(V[v][0 if along == 0 else 2] + shift, run[(v - n) // 2] + 0.05 * s) for v in f]
    np_mesh("panel_mould", np.array(V), F, UV, ctx.mat(mat), root, angle=48); return root
