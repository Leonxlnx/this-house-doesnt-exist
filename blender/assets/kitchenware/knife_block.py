"""Knife block of oak staves glued side by side: six slots, one of them spare, a round hole for a honing steel (empty, the family owns a sharpener), a small steel plate of the maker in front. Handles lean to the front (-Y)."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "knife_block", "size": [0.110, 0.254, 0.215], "room": "f1_kitchen"}
def build(ctx, seed=0): return make(ctx, "knife_block", S.knife_block(seed))
