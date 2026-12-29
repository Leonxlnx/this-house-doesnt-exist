"""Bottles: beer, wine_red, wine_white, olio, balsamic, maple, soda2l, orange, jug (gallon of milk). level; beer also opened. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_bottle", "size": [0.065, 0.065, 0.264], "room": "f1_kitchen"}

def build(ctx, kind="olio", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)
