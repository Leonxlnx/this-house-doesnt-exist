"""The hanging tote bag and leash of the small_home pack, with the "hang" they need to stay on a hook (app/src/behaviors/tumble.js; without it they fall down when the room settles; the nail sits over the middle of the mass, so they do not swing into the wall). Origin = where the loop rests on the hook, front -Y.
kind: tote (art 0..1), leash. When bags.py and dog_things.py write "hang" themselves this file does nothing any more."""
import json
import hl
META = {"id": "on_hook", "size": [0.37, 0.09, 0.69], "room": "f1_mudhall"}
WHAT = {"tote": ("small/bags", {"kind": "tote_hang"}), "leash": ("small/dog_things", {"kind": "leash", "hang": True})}

def build(ctx, kind="tote", **p):
    asset, q = WHAT[kind]; r = hl.load_asset(asset).build(ctx, **{**q, **p}); h = json.loads(r["hs"]); h.setdefault("hang", [0, {"tote": -0.050, "leash": -0.0185}[kind], 0]); return ctx.hs(r, h) or r
