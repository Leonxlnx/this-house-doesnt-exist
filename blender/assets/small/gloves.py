"""Pair of gloves, thrown down one over the other. kind: work (tan leather palm, canvas back), garden (green knit, dark rubber palm), rubber (yellow household gloves).
single=True: only the lower one. Shape: CC0 scan garden_gloves_01 (Poly Haven)."""
import numpy as np
import math
from st_common import Kit, assembler, noise, scan
from mathutils import Matrix
META = {"id": "gloves", "size": [0.23, 0.30, 0.076], "room": "garage"}

def pair(k, cell, mass, name, mat="fabric", single=False, mode="cover", turn=False, **_):
    low = lambda P: P[:, 2].max() < 0.05
    if single: k.keep(scan("garden_gloves_01", low, 1300), cell, mode)
    else: k.keep(scan("garden_gloves_01", None, 2600), cell, mode)
    s = k.seed
    if s: k.bend(lambda P: P + np.stack([0.010 * noise(P, 9, s), 0.010 * noise(P, 9, s + 1), 0.006 * noise(P, 11, s + 2) * np.clip(P[:, 2] / 0.02, 0, 1)], 1), angle=70)
    if s % 2: k.turn(Matrix.Diagonal((-1, 1, 1, 1))); [o.data.flip_normals() for o in k.parts]
    P = np.array([v.co[:] for v in k.parts[0].data.vertices]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; k.turn(Matrix.Translation((-c[0], -c[1], 0))); w = hi - lo
    if single: k.col((w[0] * 0.62, w[1] * 0.86, w[2] * 0.6), (0, 0, w[2] * 0.3 + 0.0005), (0, 0, 0))
    else: k.col((w[0] * 0.66, w[1] * 0.84, 0.026), (0, 0, 0.0135)); k.col((w[0] * 0.45, w[1] * 0.62, 0.022), (0.01, 0, 0.036))
    k.done(mass * (0.5 if single else 1), mat, name)

build = assembler({"work": lambda k, **p: pair(k, "glove_work", 0.16, "work gloves", "leather", **p), "garden": lambda k, **p: pair(k, "glove_garden", 0.09, "garden gloves", **p), "rubber": lambda k, **p: pair(k, "yellow", 0.10, "rubber gloves", "rubber", mode="fold", **p)})
