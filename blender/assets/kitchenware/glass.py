"""Glasses. kind: tumbler, highball, juice, wine_red, wine_white, straw (Theo's orange plastic cup with a straw). content and level fill it, used = "milk" leaves a dried ring."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "glass", "size": [0.081, 0.081, 0.098], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="tumbler", content=None, level=0, used=None): return make(ctx, "glass_" + kind, S.glass(kind, seed, content, level, used))
