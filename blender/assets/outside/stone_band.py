"""Bands of stone let into concrete: bluestone borders of the front walk, granite setts along the driveway (used by front_walk.py and driveway.py). A module of helpers and an asset: build(ctx, L=length, kind) shows one metre of both.
Every stone lies 3 to 5 mm over the concrete, its outer face is the outer face of the concrete; the joints are a dark sheet 1 mm over the concrete."""
import numpy as np
import site_common as S
META = {"id": "stone_band", "size": [1.0, 0.25, 0.05], "room": "ext_yard"}

def stones(M, G, runs, zf, mats, share, lift=0.004, joint=0.008, bev=0.004, skirt=0.055, wild=0.0, tilt=0.0008):
    """runs: [(x0, y0, x1, y1, n)] rectangles cut into n stones along their longer side. mats and share: materials and how often. wild: how far the corners of a stone leave the square (metres)."""
    pick = lambda: mats[int(G.choice(len(mats), p=np.array(share, float) / sum(share)))]
    for x0, y0, x1, y1, n in runs:
        long_x = x1 - x0 > y1 - y0; a, b = (x0, x1) if long_x else (y0, y1); cut = np.linspace(a, b, n + 1); cut[1:-1] += G.uniform(-0.12, 0.12, n - 1) * (b - a) / n
        for u0, u1 in zip(cut[:-1], cut[1:]):
            u0, u1 = u0 + joint / 2, u1 - joint / 2; q = (u0, y0, u1, y1) if long_x else (x0, u0, x1, u1); P = np.array([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])]) + G.uniform(-wild, wild, (4, 2)); cx, cy = P.mean(0); tx, ty, dz = G.normal(0, tilt, 3); w = max(q[2] - q[0], q[3] - q[1])
            M.prism(P, -skirt, lift, pick(), bev=bev, seed=int(G.integers(1 << 30)), z=lambda x, y: zf(x, y) + dz + tx * (x - cx) / w + ty * (y - cy) / w)

def build(ctx, L=1.0, seed=0):
    root = ctx.root("stone_band"); M = S.Mesh(); G = S.rng("band", seed); flat = lambda x, y: 0 * np.asarray(x, float); M.sheet([0, L], [0, 0.30], lambda x, y: 0 * x + 0.001, "site_joint")
    stones(M, G, [(0, 0, L, 0.11, int(L / 0.2))], flat, ("ext_ledge_grey", "ext_ledge_dark"), (3, 1), wild=0.004, bev=0.007); stones(M, G, [(0, 0.13, L, 0.30, 2)], flat, ("ext_bluestone", "ext_bluestone_b", "ext_bluestone_c"), (5, 3, 3)); S.obj(ctx, M, "band", root); return root
