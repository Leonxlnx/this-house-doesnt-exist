"""Trailing plant for the front of a shelf: like green/house_plant "pothos" (its leaves and materials), but the long runners all go over the front edge, so that none of them passes through the board.
Origin: under the pot; -Y is the front. edge = distance from the middle of the pot to the front edge of the shelf, drop = how far the runners hang below the shelf (metres), back = free depth behind the middle."""
import math
import numpy as np
import hl
from study_common import RAD                                                # noqa: F401  (makes the helpers of the pack importable first)
import lean
META = {"id": "shelf_plant", "size": [0.3, 0.3, 0.3], "room": "f1_study"}

@lean.on
def build(ctx, seed=0, edge=0.095, drop=0.34, back=0.12, color="white"):
    hp = hl.load_asset("green/house_plant"); from green_common import UP, Mesh, rng, tube, unit
    G = rng("shelf_plant", seed); root = ctx.root("shelf_plant"); M = Mesh(); r, ph = 0.068, 0.112; z, _ = hp.pot(ctx, root, "bowl", r, ph, color); st = ctx.mat("green_stem"); over = edge + 0.014
    for i in range(13):
        hang = i < 5; b = RAD((-90 + (i - 2) * 24 + G.uniform(-8, 8)) if hang else (i - 5) * 45 + G.uniform(-15, 15)); o = np.array([math.cos(b), math.sin(b), 0]); X = [o * 0.02 + np.array([0, 0, z - 0.01])]; d = unit(o * 0.55 + UP); step = 0.032
        n = 60 if hang else 4 + i % 3; end = -drop * (1.0, 0.62, 0.85, 0.45, 0.72)[i] if hang else 0
        for k in range(n):
            p = X[-1]; out = math.hypot(p[0], p[1]); past = p[1] < -over; g = 0.10 if out < r * 0.7 else 0.42; d = unit(d - UP * g + o * (0.24 if out < r + 0.02 else 0.0) + (np.array([0, -0.30, 0]) if hang and not past else 0) + G.normal(0, 0.10, 3)); q = p + d * step
            if out > r * 0.5 and q[2] < z + 0.035 and math.hypot(q[0], q[1]) < r + 0.020: w = max(math.hypot(q[0], q[1]), 1e-3); q[2] = max(q[2], z + 0.018) if w < r * 0.9 else q[2]; q[:2] *= (r + 0.020) / w if q[2] < z + 0.010 else 1.0          # over the rim, not through it
            if q[1] > -over: q[2] = max(q[2], 0.014)                                       # still above the board
            elif q[2] < 0.02: q[1] = min(q[1], -over + 0.002)
            q[1] = min(q[1], back - 0.045); X.append(q)
            if hang and q[2] < end: break
        X = np.array(X); tube(M, X, np.linspace(0.0021, 0.0013, len(X)), st, 6)
        for k in range(1, len(X), 1):
            sd = 1 if k % 2 else -1; t = unit(X[k] - X[k - 1]); low = X[k][2] < 0.03 and X[k][1] < -edge; o2 = np.array([0, -1.0, 0]) if low else unit(np.array([X[k][0], X[k][1], 0]) + 1e-6); c = unit(np.cross(t, o2) * sd * 0.9 + o2 * 0.75 + UP * (0.15 if low else 0.55) + G.normal(0, 0.22, 3)); pt = X[k] + c * G.uniform(0.020, 0.044); L = G.uniform(0.058, 0.092) * (1 - 0.40 * k / len(X))
            if pt[1] > back - L * 0.6 or (pt[2] < 0.03 and pt[1] > -edge): continue
            tube(M, [X[k], (X[k] + pt) / 2 + UP * 0.004, pt], [0.0012, 0.0011, 0.0011], st, 5); hp.leaf(M, ctx, "pothos", 5 + int(G.random() < 0.45), pt, unit(o2 * 0.65 - UP * (0.9 if low else 0.35) + c * 0.4 + G.normal(0, 0.15, 3)), UP * 0.8 + o2 * 0.9, L, L * G.uniform(0.76, 0.88), G, 4, 7, G.uniform(0.2, 0.8), 0.03, 0.022, G.normal(0, 0.14), vfold=G.uniform(0.27, 0.55), curl=G.uniform(-0.2, 0.5), mat=ctx.mat("green_house_leaf_old") if (i * 5 + k * 3) % 29 == 4 else None)
    ctx.hs(root, {"prop": True, "mass": 1.0, "mat": "ceramic", "collider": "compound", "name": "trailing plant"}); ctx.col(root, (r * 1.7, r * 1.7, ph), (0, 0, ph / 2)); M.obj("leaves", root); return root
