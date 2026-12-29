"""Fruit, one loose thing per call, lying as it comes to rest. kind: apple, apple_green, apple_bitten, lemon, lime, orange, avocado, kiwi, pomegranate, banana (seed picks one of three), banana_a, banana_b, banana_c, banana_bunch (five), blueberry.
tag = the sticker of the shop (apple, orange, avocado). Scans: Poly Haven, CC0. Whole fruit can be cut with a knife (behaviors/cuttable.js)."""
from produce_common import single
META = {"id": "fruit", "size": [0.082, 0.080, 0.068], "room": "f1_kitchen"}
KIND = {"apple": ("apple", {}), "apple_green": ("apple", {"kind": "green"}), "apple_bitten": ("bitten_apple", {}), "lemon": ("citrus", {"kind": "lemon"}), "lime": ("citrus", {"kind": "lime"}), "orange": ("citrus", {"kind": "orange"}), "avocado": ("avocado", {}), "kiwi": ("kiwi", {}), "pomegranate": ("pomegranate", {}),
        "banana": ("banana", {}), "banana_a": ("banana", {"kind": "a"}), "banana_b": ("banana", {"kind": "b"}), "banana_c": ("banana", {"kind": "c"}), "banana_bunch": ("banana", {"kind": "bunch"}), "blueberry": ("blueberry", {})}
def build(ctx, seed=0, kind="apple", tag=False): f, p = KIND[kind]; return single(ctx, kind, f, seed, **p, **({"tag": True} if tag and f in ("apple", "avocado", "citrus") else {}))
