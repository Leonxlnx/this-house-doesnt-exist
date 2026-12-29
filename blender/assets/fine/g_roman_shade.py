"""Relaxed Roman shade in oatmeal linen, half drawn up: a flat field below the head board and soft horizontal folds that hang a little deeper in the middle. Fixed, it stays where the designer left it; the
roller behind it does the darkening. Origin: face of the window casing, middle of the window, upper edge of the shade; front -Y, it hangs down from there. Params: w (width), drop (to the lowest fold), folds."""
import math, sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import np_mesh, noise
META = {"id": "g_roman_shade", "size": [1.60, 0.085, 0.45], "room": "f1_study"}
BASE = 0.034                       # depth of the head board

def _profile(drop, folds):
    """(distance from the wall, height) down the front of the cloth, and how much every point follows the sag (0 at the board, 1 at the lowest fold). Each fold swells out, turns under and goes up behind before the next one begins."""
    lip = 0.060; flat = drop - folds * lip; P = [(BASE - 0.012, 0.0, 0), (BASE - 0.002, 0.0005, 0), (BASE, -0.004, 0)] + [(BASE + 0.0030 * math.sin(math.pi * t), -flat * t, 0.45 * t ** 2) for t in (0.2, 0.4, 0.6, 0.8, 0.95)]
    for i in range(folds):
        z0 = -flat - i * lip; k = 0.45 + 0.55 * (i + 1) / folds; out = 0.020 + 0.0045 * i
        for t in (0.10, 0.28, 0.48, 0.68, 0.86, 0.97): P.append((BASE + 0.002 + out * math.sin(math.pi * min(1, 0.06 + 0.86 * t)) ** 0.80, z0 - (lip + 0.014) * t, k))
        P += [(BASE + 0.0015 + out * 0.10, z0 - lip - 0.0125, k), (BASE - 0.006, z0 - lip - 0.003, k), (BASE - 0.008, z0 - lip + 0.010, k)] if i < folds - 1 else [(BASE + 0.002, z0 - lip - 0.0135, k), (BASE - 0.010, z0 - lip - 0.006, k), (0.012, z0 - lip + 0.020, k)]
    return np.array(P)

def build(ctx, seed=0, w=1.60, drop=0.45, folds=4, cloth="liv_linen_curtain", sag=0.016):
    root = ctx.root("g_roman_shade"); m = ctx.mat(cloth); P = _profile(drop, folds); n = len(P); nx = max(14, int(w / 0.07)); X = np.linspace(-w / 2, w / 2, nx + 1); arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])))]); V, UV, F, FU = [], [], [], []
    for x in X:
        u = 2 * x / w; low = (1 - u * u) * sag; q = np.column_stack([np.full(n, x), P[:, 0], P[:, 1]]); wob = noise(q * (1, 1, 1.6), 5.0, seed + 3) * 0.0032 * P[:, 2]; full = 1 + 0.16 * noise(np.column_stack([np.full(n, x * 2.3), P[:, 2] * 4, 0 * q[:, 0]]), 1.7, seed + 8)
        y = BASE + (P[:, 0] - BASE) * np.where(P[:, 0] > BASE, full, 1.0); edge = max(0.0, abs(u) - 0.985) / 0.015; y = y - 0.004 * edge * (P[:, 2] > 0.4)
        V.append(np.column_stack([np.full(n, x), -(y + np.maximum(0, wob)), P[:, 1] - low * P[:, 2] + wob * 0.5]))
        UV.append(np.column_stack([np.full(n, x + w / 2), arc[-1] - arc]))
    V = np.concatenate(V); UV = np.concatenate(UV)
    for i in range(nx):
        for j in range(n - 1): f = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]; F.append(f); FU += [tuple(UV[k]) for k in f]
    b = len(V); back = []                                      # the two sides return to the wall, the lining closes the back
    for s, i in ((-1, 0), (1, nx)):
        for j in range(n): v = V[i * n + j].copy(); v[1] = -0.0006; back.append(v)
        for j in range(n - 1): f = [i * n + j, b + (0 if s < 0 else n) + j, b + (0 if s < 0 else n) + j + 1, i * n + j + 1]; F.append(f if s < 0 else f[::-1]); q = [(abs(V[i * n + j][1]), 0), (0, 0), (0, 0), (abs(V[i * n + j + 1][1]), 0)]; z = [arc[-1] - arc[j], arc[-1] - arc[j], arc[-1] - arc[j + 1], arc[-1] - arc[j + 1]]; u = [(q[k][0], z[k]) for k in range(4)]; FU += u if s < 0 else u[::-1]
    A = np.concatenate([V, np.array(back)]); lo = A[b:, 2].min(); c = len(A); A = np.concatenate([A, np.array([[-w / 2, -0.0006, 0], [w / 2, -0.0006, 0], [w / 2, -0.0006, lo], [-w / 2, -0.0006, lo], [-w / 2, -BASE + 0.012, 0], [w / 2, -BASE + 0.012, 0]])])
    F.append([c, c + 1, c + 2, c + 3]); FU += [(0, -lo), (w, -lo), (w, 0), (0, 0)]; F.append([c, c + 4, c + 5, c + 1]); FU += [(0, 0), (0, 0.02), (w, 0.02), (w, 0)]
    np_mesh("shade", A, F, FU, m, root, angle=75); hl.box("board", (w - 0.004, BASE - 0.004, 0.018), (0, -BASE / 2, -0.011), ctx.mat("liv_painted_white"), root, 0.001, 1); ctx.col(root, (w, 0.060, drop), (0, -0.032, -drop / 2)); return root
