"""Drink cartons: milk, halfhalf, broth. level. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_carton", "size": [0.100, 0.101, 0.269], "room": "f1_kitchen"}

def build(ctx, kind="milk", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
