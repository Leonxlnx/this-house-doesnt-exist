"""Preview of the glazed double doors of the study and the office. node tools/bl.mjs blender/preview.py -- --asset shell/door_french --view front --params '{"side":"in"}'"""
from shell import openings
META = {"id": "door_french", "size": [2.7, 0.2, 2.4], "room": "shell"}


def build(ctx, seed=0, side="in", id="door_study", **kw):
    return openings.demo(ctx, id, side, **kw)
