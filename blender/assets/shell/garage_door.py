"""Preview of the sectional garage door with tracks, springs and opener. node tools/bl.mjs blender/preview.py -- --asset shell/garage_door --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "garage_door", "size": [6.3, 3.9, 3.2], "room": "shell"}


def build(ctx, seed=0, side="out", id="door_garage_big", **kw):
    return openings.demo(ctx, id, side, **kw)
