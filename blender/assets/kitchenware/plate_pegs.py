"""Peg board of a plate drawer, 14 x 9 holes 48 mm apart, pegs 23 mm thick, two of them left over at the back. stacks = ((x, y, holes away in x, in y), ...): the pegs go into the nearest holes. tall = height of the pegs."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "plate_pegs", "size": [0.688, 0.462, 0.1177], "room": "f1_kitchen"}
def build(ctx, seed=0, stacks=S.PEG_STACKS, tall=0.105): return make(ctx, "plate_pegs", S.plate_pegs(seed, stacks, tall))
