"""Pint box of blueberries from the market, SET: the box and `n` berries on its floor, each one a loose thing."""
import numpy as np
import produce_build as pb
from produce_common import child
META = {"id": "berry_box", "size": [0.114, 0.114, 0.074], "room": "f1_kitchen"}
def spots(n, seed=0):
    """Places on the floor of the box, most of them in one corner, 14.6 mm or more apart."""
    g = np.random.default_rng([9, seed]); P = []; k = 0
    while len(P) < n and k < 4000:
        k += 1; p = np.array([0.016, 0.014]) + g.normal(0, 0.016 + 0.006 * (len(P) % 3), 2)
        if np.abs(p).max() < 0.0370 and all(np.linalg.norm(p - q) > 0.0155 for q in P): P.append(p)
    return P
def build(ctx, seed=0, n=9):
    root = ctx.root("berry_box"); child(ctx, root, "box", pb.make("berry_box", seed))
    for i, (x, y) in enumerate(spots(n, seed)): child(ctx, root, f"berry_{i + 1}", pb.make("blueberry", seed * 20 + i), (float(x), float(y), 0.0024))
    return root
