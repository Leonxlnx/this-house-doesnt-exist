"""Cheese. kind: cheddar (half eaten block in its printed film, cut end to +X), slice, cube, parmesan (wedge, rind to +X, label of the market on the -Y side)."""
from produce_common import single
META = {"id": "cheese", "size": [0.080, 0.059, 0.037], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="cheddar"): return single(ctx, "cheese_" + kind, "cheese", seed, kind=kind)
