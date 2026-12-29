"""Cutting boards, lying. kind: maple (46 x 30.5, juice groove), walnut (38 x 25, hole at +X), endgrain (40 x 30 x 3.8), plastic (36 x 25, grip slot at +X). crumb = number of bread crumbs, used = marks of the knife."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "cutting_board", "size": [0.460, 0.305, 0.022], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="maple", crumb=0, used=True): return make(ctx, "board_" + kind, S.cutting_board(kind, seed, crumb, used))
