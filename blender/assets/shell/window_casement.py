"""Preview of the kitchen casement triple. node tools/bl.mjs blender/preview.py -- --asset shell/window_casement --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "window_casement", "size": [3.5, 0.3, 3.0], "room": "shell"}


def build(ctx, seed=0, side="in", id="win_kitchen_sink", **kw):
    return openings.demo(ctx, id, side, **kw)
