"""Nothing to see: an empty that tells the behaviour `lawn` (app/src/behaviors/lawn.js) where standing blades of grass may grow. World metres, Blender axes.
build(ctx, regions=[[x0, x1, y0, y1, lanes, offset u, offset v], ...] pieces of lawn as lawn.py laid them out, cuts=[[s0, s1], ...] lowered curbs, rects=[[x0, x1, y0, y1], ...] no grass, polys=[[[x, y], ...], ...] beds, discs=[[x, y, r], ...] bare soil and trunks, pressed=[[x, y, r], ...] things that lie or stand on the grass, area=[x0, x1, y0, y1], clouds=[[x, y, size, degrees, shape, +1 dry | -1 lush], ...] from site_common.lawn_clouds)"""
import json, os
TONE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets-src", "generated", "site", "tone.json"))
META = {"id": "lawn_field", "size": [0.01, 0.01, 0.01], "room": "ext_yard"}
def build(ctx, rects=(), polys=(), discs=(), pressed=(), regions=(), cuts=(), area=(-12.0, 34.0, -14.6, 26.6), clouds=(), seed=0):
    shapes = json.load(open(TONE, encoding="utf-8"))["cells"] if clouds else []
    root = ctx.root("lawn_field"); ctx.hs(root, {"behavior": "lawn", "area": list(area), "rects": [list(r) for r in rects], "polys": [[list(p) for p in q] for q in polys], "discs": [list(d) for d in discs], "pressed": [list(d) for d in pressed], "regions": [list(r) for r in regions], "cuts": [list(c) for c in cuts], "clouds": [list(c) for c in clouds], "shapes": shapes}); return root
