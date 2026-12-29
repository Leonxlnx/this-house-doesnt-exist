"""Vegetables and herbs, one loose thing per call, lying as they come to rest. kind: tomato, tomato_vine (five on the stalk), onion, onion_red, garlic, clove, potato (russet), potato_gold, sweet_potato, ginger, carrot, pepper_red, pepper_yellow, pepper_green,
broccoli, lettuce (romaine), parsley, basil, rosemary, mint (bunches with a rubber band)."""
from produce_common import single
META = {"id": "vegetable", "size": [0.064, 0.062, 0.054], "room": "f1_kitchen"}
KIND = {**{k: (k, {}) for k in ("tomato", "tomato_vine", "onion", "garlic", "clove", "potato", "sweet_potato", "ginger", "carrot", "broccoli", "lettuce")}, "onion_red": ("onion", {"kind": "red"}), "potato_gold": ("potato", {"kind": "gold"}), **{"pepper_" + c: ("pepper", {"kind": c}) for c in ("red", "yellow", "green")}, **{h: ("herbs", {"kind": h}) for h in ("parsley", "basil", "rosemary", "mint")}}
def build(ctx, seed=0, kind="tomato"): f, p = KIND[kind]; return single(ctx, kind, f, seed, **p)
