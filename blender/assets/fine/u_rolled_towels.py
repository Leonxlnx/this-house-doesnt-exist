"""White bath towels, rolled. kind: tray (oiled oak tray 0.36 x 0.24 with a low rim), roll (one towel, 0.11 across, 0.29 long, lies along X, the spiral shows at both ends), stack (tray with three rolls, two and one, as one fixed group is NOT made: place tray and rolls, REST = where the rolls lie on the tray)."""
import math, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/bedroom" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/bedroom")
from bed_common import join_at, noise, np_mesh
META = {"id": "u_rolled_towels", "size": [0.36, 0.24, 0.035], "room": "f2_primary_bath", "prop": True}
R, L = 0.054, 0.290; TW, TD, TH = 0.36, 0.24, 0.035; FLOOR = 0.010
REST = ((0.004, -0.0550, FLOOR), (-0.003, 0.0545, FLOOR), (0.002, -0.0002, FLOOR + 0.0847))          # x, y, z of the three rolls: the upper one lies in the valley of the two

def tray(ctx, root, seed):
    oak = ctx.mat("oak_furniture"); P = [hl.box("board", (TW - 0.016, TD - 0.016, 0.008), (0, 0, 0.006), oak, None, 0.0012, 2, grain="x", seed=seed + 1)]
    for s in (-1, 1): P += [hl.box("long", (TW, 0.009, TH), (0, s * (TD / 2 - 0.0045), TH / 2), oak, None, 0.0022, 2, grain="x", seed=seed + 3 + s), hl.box("short", (0.009, TD - 0.0178, TH), (s * (TW / 2 - 0.0045), 0, TH / 2), oak, None, 0.0022, 2, grain="y", seed=seed + 7 + s)]
    join_at(P, "tray", root); ctx.col(root, (TW, TD, FLOOR), (0, 0, FLOOR / 2))
    for s in (-1, 1): ctx.col(root, (TW, 0.009, TH - FLOOR), (0, s * (TD / 2 - 0.0045), (TH + FLOOR) / 2)); ctx.col(root, (0.009, TD - 0.018, TH - FLOOR), (s * (TW / 2 - 0.0045), 0, (TH + FLOOR) / 2))
    ctx.hs(root, {"prop": True, "mass": 0.7, "mat": "wood", "collider": "compound", "name": "tray"})

def roll(ctx, root, seed, mat):
    """Origin: under the middle, on the table. The cloth ends in a soft edge low on the side one sees."""
    na = 28; A = np.linspace(0, 2 * math.pi, na + 1); xs = np.array([-1, -0.985, -0.93, -0.5, 0, 0.5, 0.93, 0.985, 1]) * L / 2; V, F, UV = [], [], []; e0 = -0.9 + 0.2 * (seed % 3)
    def rad(a, x):
        t = (a - e0) % (2 * math.pi) / (2 * math.pi); step = 0.0072 * t; q = np.stack([np.cos(a) * 2, np.sin(a) * 2, x * 9 + seed], 1); fl = np.where(np.sin(a) < -0.86, -0.0035 * (np.abs(np.sin(a)) - 0.86) / 0.14, 0); return R - 0.0072 + step + fl + 0.0011 * noise(q, 1.0, 3 + seed)          # one thickness more just before the edge
    for x in xs: r = rad(A, np.full(na + 1, x)) - 0.0042 * np.clip((abs(x) - 0.93 * L / 2) / (0.07 * L / 2), 0, 1) ** 2; V.append(np.stack([np.full(na + 1, x), r * np.cos(A), r * np.sin(A)], 1))
    n = na + 1
    for i in range(len(xs) - 1):
        for j in range(na): F.append([i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1][::-1]); UV += [(xs[i if a in (0, 3) else i + 1], A[j if a < 2 else j + 1] * R) for a in (0, 1, 2, 3)][::-1]
    base = len(xs) * n; rows = np.linspace(1, 0.06, 17)                     # ends: the spiral as ridges and grooves
    for s, row in ((-1, 0), (1, len(xs) - 1)):
        rim = V[row]
        for k, f in enumerate(rows): t = f * R / 0.0095 + A / (2 * math.pi); g = np.abs(np.sin(math.pi * t)); y = s * (L / 2 + (0.0052 * g - 0.0030) * (1 if k else 0) + 0.0035 * (1 - f) ** 2 * (1 if k else 0)); V.append(np.stack([np.full(n, 1.0) * y, rim[:, 1] * f, rim[:, 2] * f], 1))
        for k in range(len(rows) - 1):
            for j in range(na): a = base + k * n + j; q = [a, a + 1, a + n + 1, a + n]; q = q if s > 0 else q[::-1]; F.append(q); UV += [(math.cos(A[(i - base) % n]) * rows[(i - base) // n] * R + 0.3, math.sin(A[(i - base) % n]) * rows[(i - base) // n] * R) for i in q]
        q = [base + (len(rows) - 1) * n + j for j in range(na)]; q = q if s > 0 else q[::-1]; F.append(q); UV += [(0.3, 0)] * na; base += len(rows) * n
    V = np.concatenate(V); V[:, 2] -= V[:, 2].min() - 0.0004; o = np_mesh("towel_roll", V, F, UV, ctx.mat(mat), angle=100); join_at([o], "towel_roll", root); ctx.col(root, (L - 0.004, R * 1.44, R * 1.44), (0, 0, R * 0.965)); ctx.col(root, (L - 0.004, R * 1.86, R * 0.80), (0, 0, R * 0.965)); ctx.col(root, (L - 0.004, R * 0.80, R * 1.88), (0, 0, R * 0.965)); ctx.hs(root, {"prop": True, "mass": 0.55, "mat": "fabric", "collider": "compound", "friction": 1.1, "name": "towel"})

def build(ctx, seed=0, kind="roll", mat="k_terry"):
    root = ctx.root("u_rolled_towels_" + kind)
    if kind == "tray": tray(ctx, root, seed)
    else: roll(ctx, root, seed, mat)
    return root
