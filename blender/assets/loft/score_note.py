"""High scores of Meteor Mile on a page of a lined pad, written by Nora: 0.105 x 0.140 m, in a small oak frame with a white board. Hangs on a wall at +Y (y = 0 is the wall). Origin: middle of the upper edge."""
import math
import numpy as np
import hl
from loft_common import *
META = {"id": "score_note", "size": [0.105, 0.012, 0.140], "room": "f3_loft"}

def build(ctx, seed=0):
    root = ctx.root("score_note"); w, h, nx, nz = 0.105, 0.1411, 4, 5; V, F, U = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1): u, v = i / nx, j / nz; c = 0.0003 * (1 + math.sin(3 * u + 5 * v)); V.append((w * (u - 0.5), -0.0036 - c, h * (v - 1)))
    at = lambda i, j: j * (nx + 1) + i
    for j in range(nz):
        for i in range(nx): f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append(tuple(at(*p) for p in f)); U += [(0.6299 + 0.3633 * p[0] / nx, 0.0576 + 0.4883 * p[1] / nz) for p in f]
    a = np_mesh("page", V, F, U, ctx.mat("loft_score_paper"), None, angle=60); b = np_mesh("page_back", [(x, y + 0.0002, z) for x, y, z in V], [f[::-1] for f in F], [q for k in range(len(F)) for q in [(V[p][0], V[p][2]) for p in F[k][::-1]]], ctx.mat("loft_white_plastic"), None, angle=60)
    from loft_fittings import frame; frame(ctx, root, w, h, 0.035); [setattr(o, "location", (0, 0, -h / 2)) for o in root.children]; one([a, b], "page", root); ctx.hs(root, {"name": "high scores", "mat": "paper"}); ctx.col(root, (w + 0.10, 0.020, h + 0.10), (0, -0.0105, -h / 2)); return root
