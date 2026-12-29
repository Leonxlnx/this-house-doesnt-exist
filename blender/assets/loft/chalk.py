"""Cube of billiard chalk, 22 mm: paper on four sides, a hollow worn into the top. Origin: middle of the underside. used 0..1: how deep the hollow is."""
import math
import hl
from loft_common import *
META = {"id": "chalk", "size": [0.022, 0.022, 0.0215], "room": "f3_loft"}

def build(ctx, seed=0, used=0.6):
    root = ctx.root("chalk"); m = ctx.mat("loft_chalk"); s, h = 0.011, 0.0215; P = []; r = random.Random(seed)
    N = 12; g = lambda i: -s + 2 * s * i / N; V, F, U = [], [], []; c = (r.uniform(-0.0015, 0.0015), r.uniform(-0.0015, 0.0015)); depth = 0.0052 * used
    z = lambda x, y: h - depth * max(0.0, 1 - ((x - c[0]) ** 2 + (y - c[1]) ** 2) / 0.0088 ** 2) ** 0.7 - 0.0012 * (max(abs(x), abs(y)) / s) ** 14 - 0.0004 * r.random()
    for j in range(N + 1): V += [(g(i), g(j), z(g(i), g(j))) for i in range(N + 1)]
    for j in range(N):
        for i in range(N): f = (j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i); F.append(f); U += [(0.75 + V[k][0] * 18, 0.5 + V[k][1] * 18) for k in f]
    P = [np_mesh("top", V, F, U, m, None, angle=45)]; rim = [(i, 0) for i in range(N)] + [(N, j) for j in range(N)] + [(i, N) for i in range(N, 0, -1)] + [(0, j) for j in range(N, 0, -1)]; W = []; FF, UU = [], []
    for (i, j) in rim: x, y, zz = V[j * (N + 1) + i]; W += [(x, y, zz), (x, y, 0.0188), (x * 1.004, y * 1.004, 0.0186), (x * 1.004, y * 1.004, 0.0004), (x, y, 0.0)]
    n = len(rim)
    for k in range(n):
        a, b = k * 5, ((k + 1) % n) * 5; side = k // N; u0, u1 = (k % N) / N, (k % N + 1) / N
        for q in range(4):
            FF.append((a + q, a + q + 1, b + q + 1, b + q)); pap = q == 2; v = lambda t: 1 - (side * 128 + 127 * (1 - (W[t][2] - 0.0004) / 0.0182)) / 512
            UU += [(u0 * 0.5, v(a + q)), (u0 * 0.5, v(a + q + 1)), (u1 * 0.5, v(b + q + 1)), (u1 * 0.5, v(b + q))] if pap else [(0.6 + 0.3 * u0, 0.2 + W[a + q][2] * 9), (0.6 + 0.3 * u0, 0.2 + W[a + q + 1][2] * 9), (0.6 + 0.3 * u1, 0.2 + W[b + q + 1][2] * 9), (0.6 + 0.3 * u1, 0.2 + W[b + q][2] * 9)]
    FF.append(tuple(k * 5 + 4 for k in range(n))[::-1]); UU += [(0.75, 0.75)] * n; P.append(np_mesh("sides", W, FF, UU, m, None, angle=40)); one(P, "chalk_body", root)
    ctx.col(root, (2 * s, 2 * s, h - 0.001), (0, 0, (h - 0.001) / 2)); ctx.hs(root, {"prop": True, "mass": 0.014, "mat": "stone", "collider": "box", "behavior": "pool_chalk", "half": 0.0165, "name": "chalk"}); return root
