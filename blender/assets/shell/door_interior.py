"""Preview of a 2-panel shaker interior door (params: id, side, rest). node tools/bl.mjs blender/preview.py -- --asset shell/door_interior --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "door_interior", "size": [1.3, 0.2, 2.4], "room": "shell"}


def build(ctx, seed=0, side="in", id="door_kid", **kw):
    return openings.demo(ctx, id, side, **kw)
