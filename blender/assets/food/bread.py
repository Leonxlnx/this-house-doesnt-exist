"""Bread and cake. kind: whole, cut, slice, heel = country sourdough (24 x 15 x 10 cm); cake_whole, cake_cut, cake_slice, cake_end = lemon blueberry loaf from the pan (21 x 11 x 8 cm); croissant, bun (Poly Haven scans, CC0).
x = place of the cut along the loaf in metres from its middle (cut face looks to +x), t = thickness of a slice. Slices lie flat."""
from produce_common import single
META = {"id": "bread", "size": [0.236, 0.147, 0.107], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="whole", x=None, t=None):
    p = {k: v for k, v in (("x", x), ("t", t)) if v is not None}
    if kind in ("croissant", "bun"): return single(ctx, kind, kind, seed)
    return single(ctx, "cake" if kind.startswith("cake_") else "bread", "cake" if kind.startswith("cake_") else "bread", seed, kind=kind.replace("cake_", ""), **p)
