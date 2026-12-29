"""Butter. kind: open (rest of a stick on its unfolded paper, long side along X, cut end to -X), stick (wrapped, 121 mm along X), pat (one tablespoon)."""
from produce_common import single
META = {"id": "butter", "size": [0.121, 0.093, 0.034], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="open", left=0.066): return single(ctx, "butter_" + kind, "butter", seed, kind=kind, **({"L": left} if kind == "open" else {}))
