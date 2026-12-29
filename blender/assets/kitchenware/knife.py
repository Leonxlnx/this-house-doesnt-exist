"""Kitchen knives, lying on their side: tip to +Y, edge to -X. kind: chef, santoku, bread, utility, paring. Place and turn in the block: tableware_shapes_common.in_block(kind), plus BLOCK_Z in height."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "knife", "size": [0.048, 0.327, 0.020], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="chef"): return make(ctx, "knife_" + kind, S.knife(kind, seed))
