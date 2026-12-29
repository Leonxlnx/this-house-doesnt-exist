"""Plates. kind: dinner 27, salad 21, bread 16.5, pasta 23.5 cm (deep). glaze: white (porcelain), speckled, blue, green (Ellie's stoneware). used = marks of knife and fork, chip = a flake is gone from the rim at +X."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "plate", "size": [0.271, 0.271, 0.027], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="dinner", glaze="white", used=False, chip=False): return make(ctx, "plate_" + kind, S.plate(kind, glaze, seed, used, chip))
