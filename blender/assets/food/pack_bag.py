"""Bags: chips_salt, chips_bbq (opened: rolled, with a clothes peg), pretzels, popcorn, lentils, granola, coffee. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_bag", "size": [0.230, 0.083, 0.301], "room": "f1_kitchen"}

def build(ctx, kind="chips_salt", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
