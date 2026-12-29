"""Cut food, one loose thing per call, lying as it comes to rest. shape: half, wedge, wheel (slice across), coin (piece of a carrot or potato, t thick, at = -0.5 to 0.5 along it), pepper_half, avocado_half (stone=True keeps the stone).
of: lemon, lime, orange, apple, onion, onion_red, tomato, kiwi, pomegranate, carrot, potato; pepper_half: red, yellow, green. half: way = across or along the poles, face = up or down."""
from produce_common import single
META = {"id": "cut", "size": [0.062, 0.062, 0.050], "room": "f1_kitchen"}
def build(ctx, seed=0, shape="half", of="lemon", **p): return single(ctx, f"{of}_{shape}", shape, seed, **({"kind": of} if shape != "avocado_half" else {}), **p)
