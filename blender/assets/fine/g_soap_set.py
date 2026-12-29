"""Soap and hand lotion: two equal stoneware bottles with brass pumps on one low tray, no print on them (STYLE.md: never cheap plastic at a basin). One thing: whoever takes it takes the tray.
Tray 0.24 x 0.11, bottles 0.068 across, 0.205 high with the tray. Origin: middle of the tray on the counter; spouts look to -Y. Params: glaze (bottles and tray), metal (pumps)."""
import math, random, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import np_mesh, join_at
META = {"id": "g_soap_set", "size": [0.240, 0.110, 0.205], "room": "f1_kitchen"}
W, D, R, FLOOR = 0.240, 0.110, 0.020, 0.0060; PITCH = 0.0520          # tray, radius of its corners, height of its inside; bottles left and right of the middle

def _tray(mat):
    """(distance from the outer edge, height) from the foot over the soft lip to the flat inside."""
    S = [(0.0070, 0.0), (0.0040, 0.0006), (0.0012, 0.0060), (0.0000, 0.0128), (0.0006, 0.0144), (0.0022, 0.0150), (0.0040, 0.0144), (0.0052, 0.0126), (0.0076, 0.0076), (0.0104, FLOOR)]; V, F, UV = [], [], []; n = None
    for o, z in S:
        q = hl.rounded_rect(W - 2 * o, D - 2 * o, max(R - o, 0.004), 6); n = len(q); V += [(x, y, z) for x, y in q]
    arc = [0.0]
    for (a, b), (c, d) in zip(S, S[1:]): arc.append(arc[-1] + math.hypot(c - a, d - b))
    per = [0.0]
    for i in range(n): a, b = V[4 * n + i], V[4 * n + (i + 1) % n]; per.append(per[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    for j in range(len(S) - 1):
        for i in range(n): k = (i + 1) % n; F.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i)); UV += [(per[i], arc[j]), (per[i + 1], arc[j]), (per[i + 1], arc[j + 1]), (per[i], arc[j + 1])]
    top = (len(S) - 1) * n; F.append(tuple(top + i for i in range(n))); UV += [(V[top + i][0], V[top + i][1]) for i in range(n)]; F.append(tuple(range(n - 1, -1, -1))); UV += [(V[i][0], V[i][1]) for i in range(n - 1, -1, -1)]
    return np_mesh("tray", V, F, UV, mat, None, angle=50)

def _bottle(x, turn, clay, brass):
    """Straight wall with soft shoulders, a little throwing line at the foot; the pump: collar, stem, flat head and a spout that dips at its end."""
    z = FLOOR + 0.0004; P = [hl.lathe("bottle", [(0, 0.0012), (0.0290, 0.0012), (0.0306, 0.0), (0.0326, 0.0016), (0.0338, 0.0060), (0.0340, 0.0140), (0.0340, 0.0980), (0.0334, 0.1060), (0.0310, 0.1140), (0.0262, 0.1204), (0.0196, 0.1240), (0.0150, 0.1256), (0.0142, 0.1276), (0.0142, 0.1300), (0.0120, 0.1308), (0, 0.1308)], (x, 0, z), clay, None, 40)]
    P.append(hl.lathe("collar", [(0.0150, 0.1296), (0.0168, 0.1296), (0.0172, 0.1302), (0.0172, 0.1420), (0.0166, 0.1430), (0.0098, 0.1436), (0.0090, 0.1444), (0.0060, 0.1446), (0.0048, 0.1450), (0.0048, 0.1620), (0.0092, 0.1626), (0.0104, 0.1634), (0.0108, 0.1650), (0.0108, 0.1732), (0.0100, 0.1744), (0.0080, 0.1748), (0, 0.1749)], (x, 0, z), brass, None, 28))
    a = math.radians(turn); d = lambda r, h: (x + r * math.sin(a), -r * math.cos(a), z + h); P.append(hl.tube("spout", hl.catmull([d(0.004, 0.1690), d(0.018, 0.1696), d(0.032, 0.1690), d(0.0410, 0.1660), d(0.0445, 0.1615)], 4), 0.0040, mat=brass, n=12, scale=None)); return P

def build(ctx, seed=0, glaze="liv_ceramic_plain", metal="k_brass"):
    root = ctx.root("g_soap_set"); clay, brass = ctx.mat(glaze), ctx.mat(metal); r = random.Random(seed); P = [_tray(clay)]
    for s in (-1, 1): P += _bottle(s * PITCH, r.uniform(-7, 7), clay, brass)
    join_at(P, "g_soap_set_body", root); ctx.hs(root, {"prop": True, "mass": 1.15, "mat": "ceramic", "collider": "compound", "name": "soap and lotion"})
    ctx.col(root, (W, D, 0.014), (0, 0, 0.007))
    for s in (-1, 1): ctx.col(root, (0.062, 0.062, 0.128), (s * PITCH, 0, FLOOR + 0.0655)); ctx.col(root, (0.024, 0.036, 0.044), (s * PITCH, -0.006, FLOOR + 0.153))
    return root
