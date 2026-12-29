"""Boxes: moons, raisin, crackers, spaghetti, shells, mac, tea, rounds, rillpack (12 cans). opened: degrees of the big flap. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_box", "size": [0.196, 0.068, 0.286], "room": "f1_kitchen"}

def build(ctx, kind="moons", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
