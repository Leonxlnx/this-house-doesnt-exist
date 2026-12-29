"""Clump of lawn grass that the mower missed: at the foot of posts, trunks and walls. Origin: ground.
build(ctx, r, h, n, seed)                       one clump: 40 to 80 blades out of a foot 4 to 8 cm wide, a sixth of them straw
build(ctx, ring=[radius, clumps], h, n, seed)   uneven groups round a trunk, they leave a third of the circle free"""
import math
import numpy as np
import hl
from green_common import Mesh, rng
from shrub import blades
META = {"id": "grass_tuft", "size": [0.2, 0.2, 0.12], "room": "ext_yard"}

def build(ctx, r=0.035, h=0.11, n=60, seed=0, ring=None):
    root = ctx.root("grass_tuft"); M = Mesh(); G = rng("tuft", seed)
    if not ring: blades(ctx, M, G, int(n * 0.85), h, r, 1.05, 0.0036, segs=3, lean=(0.05, 0.95)); blades(ctx, M, G, max(2, int(n * 0.15)), h * 0.85, r * 1.1, 1.3, 0.0032, segs=3, lean=(0.3, 1.5), strips=(7,))
    else:
        R, m = ring; a = G.uniform(0, 6.28); k = 0
        while k < m:                # groups of three to six, then a gap
            g = int(G.integers(3, 7)); w = 2 * math.pi / m
            for _ in range(min(g, m - k)): d = R * G.uniform(0.94, 1.12) + abs(G.normal(0, 0.03)); at = np.array([math.cos(a) * d, math.sin(a) * d, 0.0]); q = h * G.uniform(0.45, 1.1); move(ctx, M, G, at, r * G.uniform(0.7, 1.3), q, int(n * G.uniform(0.6, 1.2))); a += w * G.uniform(0.35, 0.95); k += 1
            a += w * G.uniform(0.8, 2.6)
    M.obj("tuft", root, shadow=False); print(f"grass tuft: {M.tris()} triangles"); return root

def move(ctx, M, G, at, r, h, n):
    a = len(M.V); blades(ctx, M, G, int(n * 0.85), h, r, 1.05, 0.0036, segs=3, lean=(0.05, 0.95)); blades(ctx, M, G, max(2, int(n * 0.15)), h * 0.85, r * 1.1, 1.3, 0.0032, segs=3, lean=(0.3, 1.5), strips=(7,))
    for i in range(a, len(M.V)): M.V[i] = M.V[i] + at if len(M.V[i]) else M.V[i]
