"""Serving trays. kind: oak (46 x 32, grips at both ends), black (round, 35 cm, sheet steel)."""
from tableware_common import make
import tableware_shapes_common as S
META = {"id": "tray", "size": [0.460, 0.320, 0.0575], "room": "f1_kitchen"}
def build(ctx, seed=0, kind="oak"): return make(ctx, "tray_" + kind, S.tray(kind, seed))
