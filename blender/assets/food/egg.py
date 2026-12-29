"""One egg (large, 57 x 44 mm). kind: brown, white, cream. standing=True: thin end down as in the carton, otherwise it lies."""
from produce_common import single
META = {"id": "egg", "size": [0.044, 0.056, 0.044], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="brown", standing=False): return single(ctx, "egg", "egg", seed, kind=kind, standing=standing)
