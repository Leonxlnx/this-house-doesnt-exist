"""The whole outside of the house as one preview asset (walls, roof, porch, windows and doors). The app gets it from blender/shell/*, not from here.
Pictures with ground, sun and sky: node tools/bl.mjs --timeout 900 cook/lanes/A_tools/ext_shots.py -- --view street,porch
"""
import importlib

from shell import common_shell as cs
import hl

META = {"id": "house_exterior", "size": [24.0, 15.6, 11.7], "room": "ext_house"}
MODULES = ("openings", "exterior", "roof", "porch")


def build(ctx, seed=0, modules=MODULES):
    """modules: names from blender/shell to build, in this order. Returns one Empty that holds all of them."""
    root = ctx.root("house_exterior"); root["room"] = "ext_house"; house = cs.load_house()
    for name in modules:
        made = importlib.import_module(name).build(ctx, house)
        for o in made if isinstance(made, (list, tuple)) else [made]: hl.link(o, root)
    return root
