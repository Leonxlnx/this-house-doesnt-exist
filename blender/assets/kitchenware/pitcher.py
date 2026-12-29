"""Water pitchers, handle to +X, lip to -X. kind: ceramic (Ellie's, glaze as in plate), glass. content and level fill it."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "pitcher", "size": [0.163, 0.123, 0.221], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="ceramic", glaze="white", content=None, level=0): return make(ctx, "pitcher_" + kind, S.pitcher(kind, glaze, seed, content, level))
