"""What cooking leaves behind. kind: onion_skin, garlic_skin (dry skins, loose), orange_peel (loose), crumbs (n crumbs over `spread` metres, lie flat, no physics; big = size factor)."""
from produce_common import single
META = {"id": "scraps", "size": [0.067, 0.065, 0.010], "room": "f1_kitchen"}
KIND = {"onion_skin": ("flake", {"kind": "onion"}), "garlic_skin": ("flake", {"kind": "garlic"}), "orange_peel": ("peel", {}), "crumbs": ("crumbs", {})}
def build(ctx, seed=0, kind="onion_skin", n=36, spread=0.09, big=1.0): f, p = KIND[kind]; return single(ctx, kind, f, seed, **p, **({"n": n, "spread": spread, "big": big} if kind == "crumbs" else {}))
