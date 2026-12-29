"""Preview of the oak entrance with sidelights, transom, doorbell. node tools/bl.mjs blender/preview.py -- --asset shell/door_front --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "door_front", "size": [2.9, 0.3, 3.1], "room": "shell"}


def build(ctx, seed=0, side="out", id="door_front", **kw):
    return openings.demo(ctx, id, side, **kw)
