"""Yogurt: yog_straw, yog_rasp, yog_lemon, yogtub. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_tub", "size": [0.076, 0.088, 0.068], "room": "f1_kitchen"}

def build(ctx, kind="yog_straw", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
