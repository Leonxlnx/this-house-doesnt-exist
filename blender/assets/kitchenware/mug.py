"""Mugs, handle to +X. kind: classic (straight), studio (thrown by Ellie), diner (thick), espresso, kid. print: mug_county, mug_school, mug_beetle. content and level fill it, used leaves the dried line of the last coffee."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "mug", "size": [0.118, 0.083, 0.096], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="classic", glaze="white", print=None, content=None, level=0, used=False): return make(ctx, "mug_" + kind, S.mug(kind, glaze, seed, print, content, level, used))
