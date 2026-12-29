"""Saucer of the espresso cup, 12 cm, with a shallow ring for the foot."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "saucer", "size": [0.122, 0.121, 0.018], "room": "f1_kitchen"}
def build(ctx, seed=0, glaze="white"): return make(ctx, "saucer", S.saucer(glaze, seed))
