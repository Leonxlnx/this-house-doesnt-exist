"""Squeeze bottles: ketchup, mustard, ranch, honey. level. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_squeeze", "size": [0.088, 0.056, 0.196], "room": "f1_kitchen"}

def build(ctx, kind="ketchup", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
