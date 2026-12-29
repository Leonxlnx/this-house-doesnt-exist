"""Six pack carrier of cardboard, open on top: put beer bottles in it at x -0.069, 0, 0.069 and y -0.034, 0.034. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_carrier", "size": [0.212, 0.143, 0.260], "room": "f1_kitchen"}

def build(ctx, kind="carrier", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
