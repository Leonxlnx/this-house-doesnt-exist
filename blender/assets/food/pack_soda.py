"""Drink cans: lemonade, rootbeer, rill_lime, rill_orange, rill_lemon (slim). opened, level. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_soda", "size": [0.066, 0.066, 0.122], "room": "f1_kitchen"}

def build(ctx, kind="lemonade", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
