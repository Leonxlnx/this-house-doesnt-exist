"""Cutlery, lying as on a table, handle end to -Y. kind: fork, fork_salad, knife, spoon, teaspoon, fork_serving, spoon_serving, fork_kid, spoon_kid, chopstick, opener."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "cutlery", "size": [0.025, 0.204, 0.015], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="fork"): return make(ctx, "cutlery_" + kind, S.cutlery(kind, seed))
