"""Paper sacks: flour, sugar. opened: the top is rolled down. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_sack", "size": [0.140, 0.106, 0.209], "room": "f1_kitchen"}

def build(ctx, kind="flour", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
