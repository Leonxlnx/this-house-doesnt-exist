"""Preview of a double-hung window (params: id = any window). node tools/bl.mjs blender/preview.py -- --asset shell/window_dh --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "window_dh", "size": [2.6, 0.3, 3.0], "room": "shell"}


def build(ctx, seed=0, side="in", id="win_study_w", **kw):
    return openings.demo(ctx, id, side, **kw)
