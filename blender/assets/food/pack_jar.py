"""Jars: marinara, basilsauce, peanut, mayo, jam_rasp, jam_straw, pickles, salsa, grainmustard. level. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_jar", "size": [0.084, 0.084, 0.172], "room": "f1_kitchen"}

def build(ctx, kind="marinara", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
