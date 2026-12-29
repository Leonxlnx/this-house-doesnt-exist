"""Fallen leaves, twigs and acorns, petals or bracts on lawn, beds, patio and walks. Nobody rakes every day.
build(ctx, kind, n, r, area, hole, seed, slope)  kind: oak, maple, oval (shrubs), petals (crape myrtle), bracts (dogwood), mixed.
r: they lie within this radius, denser towards the middle, or area=[w, d]: evenly in a rectangle. hole: free radius for the trunk. Origin: ground. slope: [dz/dx, dz/dy].
foot: share of the leaves that collected close to the trunk (within 25 cm of the hole). twigs, acorns: how many."""
import math
import numpy as np
import hl
from green_common import UP, Mesh, rng, sheets, tube, unit
META = {"id": "leaf_litter", "size": [4, 4, 0.03], "room": "ext_yard"}
KIND = {"oak": ((0, 1, 1, 1, 2, 2, 2, 3, 3), (0.085, 0.145)), "maple": ((4, 5, 6, 7, 7, 7, 6, 7), (0.065, 0.115)), "oval": ((8, 9, 10, 11), (0.045, 0.075)), "petals": ((12, 13), (0.016, 0.026)), "bracts": ((14, 14, 15), (0.034, 0.046)), "mixed": ((1, 2, 3, 3, 6, 7, 7, 9, 11), (0.055, 0.115))}

def build(ctx, kind="oak", n=30, r=4.0, area=None, hole=0.35, seed=0, slope=(0, 0), foot=0.0, twigs=0, acorns=0):
    G = rng("litter", kind, seed); root = ctx.root("leaf_litter"); M = Mesh(); cells, size = KIND[kind]; flat = kind in ("petals", "bracts")
    def spots(n, foot):
        if area: return np.stack([G.uniform(-0.5, 0.5, n) * area[0], G.uniform(-0.5, 0.5, n) * area[1]], 1)
        a = G.uniform(0, 6.28, n); q = hole + (r - hole) * G.random(n) ** 1.5; near = G.random(n) < foot; q = np.where(near, hole + np.abs(G.normal(0, 0.13, n)), q); a = np.where(near, a + 0.9 * np.sin(a * 2 + seed), a); p = np.stack([np.cos(a), np.sin(a)], 1) * q[:, None]; k = (G.random(n) < 0.30) & ~near; c = p[G.integers(0, n, n)]; p = np.where(k[:, None], c + G.normal(0, 0.16, (n, 2)), p)      # wind pushes some together
        d = np.linalg.norm(p, axis=1); return np.where((d < hole)[:, None], p / np.maximum(d, 1e-3)[:, None] * hole * 1.08, p)
    z = lambda p: p @ np.array(slope, float)
    p = spots(n, foot); b = G.uniform(0, 6.28, n); up = (G.random(n) < 0.12) & (not flat); t = unit(np.stack([np.cos(b), np.sin(b), np.where(up, G.uniform(0.5, 1.3, n), G.normal(0.03, 0.07, n))], 1)); nn = unit(UP + G.normal(0, 0.10 if flat else 0.24, (n, 3))); over = (G.random(n) < 0.22) & (not flat); nn = np.where(over[:, None], -nn, nn); L = G.uniform(*size, n); sg = np.where(over, -1.0, 1.0); fold = -sg * G.uniform(0.01, 0.16, n) * (0.4 if flat else 1.0); droop = sg * G.normal(-0.02, 0.10, n); hi = np.maximum(0.004, np.abs(droop) * L * 0.5 + 0.004)
    sheets(M, np.concatenate([p, (z(p) + hi)[:, None]], 1) - t * (L / 2)[:, None] * [1, 1, 0], t, nn, L, np.array(cells)[G.integers(0, len(cells), n)], ctx.mat("green_litter"), fold, droop, 1.0)
    for q in spots(twigs, 0.3) if twigs else ():
        a = G.uniform(0, 6.28); l = G.uniform(0.05, 0.20); X = [np.array([q[0], q[1], z(q) + 0.005])]; d = np.array([math.cos(a), math.sin(a), 0.03])
        for _ in range(4): d = unit(d + np.append(G.normal(0, 0.20, 2), G.normal(0, 0.06))); d[2] = max(d[2], -0.02); X.append(X[-1] + d * l / 4)
        k = G.uniform(0.0018, 0.0038); tube(M, X, np.linspace(k, k * 0.55, 5), ctx.mat("green_twig_oak"), 5, cap=True)
        if G.random() < 0.5: e = unit(d + np.append(G.normal(0, 0.9, 2), 0.1)); tube(M, [X[2], X[2] + e * l * 0.3], [k * 0.6, k * 0.35], ctx.mat("green_twig_oak"), 4)
    for q in spots(acorns, 0.5) if acorns else ():
        a = G.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), G.uniform(-0.12, 0.12)]); o = np.array([q[0], q[1], z(q) + 0.0085]); s = G.uniform(0.85, 1.15); f = np.array([0.0, 0.30, 0.62, 0.86, 1.0]); tube(M, o + d * (f * 0.021 * s)[:, None], np.array([0.0070, 0.0076, 0.0068, 0.0040, 0.0004]) * s, ctx.mat("green_acorn"), 9)
        if G.random() < 0.7: tube(M, o - d * (np.array([0.005, 0.003, -0.001, -0.005]) * s)[:, None], np.array([0.0015, 0.0066, 0.0088, 0.0086]) * s, ctx.mat("green_twig_oak"), 9)
    M.obj("litter", root); print(f"leaf litter {kind}: {M.tris()} triangles"); return root
