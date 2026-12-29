"""Preview of the 3-panel patio door with its screen. node tools/bl.mjs blender/preview.py -- --asset shell/door_slider --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "door_slider", "size": [4.1, 0.3, 2.8], "room": "shell"}


def build(ctx, seed=0, side="in", id="door_patio", **kw):
    return openings.demo(ctx, id, side, **kw)
