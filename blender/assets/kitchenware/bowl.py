"""Bowls. kind: cereal 15.6, small 11.6, serving 29, salad 31 cm (turned walnut). glaze as in plate. dip: "dip_a" rim dipped into blue glaze, "dip_run" the one on which the blue ran."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "bowl", "size": [0.156, 0.156, 0.069], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="cereal", glaze="white", dip=None): return make(ctx, "bowl_" + kind, S.bowl(kind, glaze, seed, dip))
