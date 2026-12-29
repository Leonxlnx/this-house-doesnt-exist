"""Desk drawer things. kind = glue (stick, lies), ruler (12 in wood), eraser (white in a sleeve, worn round), sharpener (metal wedge), correction (tape mouse)."""
import math, random
import hl
from desk_common import join, lay, move, paint, prop, rest, thin, wrap
from pen import rod
META = {"id": "stationery", "size": [0.31, 0.032, 0.003], "room": "f2_office"}

def build(ctx, seed=0, kind="ruler", n=0):
    root = ctx.root(kind); r = random.Random(seed)
    if kind == "ruler":
        o = hl.extrude("ruler", [(-0.016, 0), (0.016, 0), (0.016, 0.0012), (0.0115, 0.0034), (-0.016, 0.0034)][::1], 0.310, (-0.155, 0, 0), None, None, 0.0004, 1, plane="yz"); paint(ctx, o, "cedar"); lay(ctx, o, "ruler", "z", rect=(-0.155, -0.016, 0.155, 0.016)); rest(o); o.parent = root; ctx.col(root, (0.310, 0.032, 0.0030), (0, 0, 0.0015)); return prop(ctx, root, 0.020, "wood", "ruler")
    if kind == "glue":
        R = 0.0125; P = [wrap(ctx, rod(ctx, "tube", [(0.0265, R - 0.0004), (0.027, R), (0.0890, R), (0.0893, R - 0.0003)], "p_white", 28), "glue", "x", 0.0275, 0.0885, along=False, start=0.2), rod(ctx, "cap", [(0, 0), (0, R - 0.002), (0.0006, R - 0.0006), (0.0020, R + 0.0002), (0.0255, R + 0.0006), (0.0262, R)], "p_purple", 28), rod(ctx, "wheel", [(0.0893, R - 0.0030), (0.0905, R - 0.0004)] + [(0.0915 + i * 0.0010, R - 0.0004 * (i % 2)) for i in range(6)] + [(0.0975, R - 0.002), (0.0975, 0)], "p_purple", 28)]; o = join(P, "glue"); move(o, (-0.049, 0, 0)); move(o, (0, 0, 0), (r.uniform(-60, 40), 0, 0)); rest(o); o.parent = root; q = hl.cyl("col_g", R, 0.096, (0, 0, R), None, root, 0, 14, axis="x", origin="center"); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, 0.036, "plastic", "glue stick", rolls=True)
    if kind == "eraser":
        b = hl.box("rubber", (0.055, 0.0215, 0.0115), (0, 0, 0.00575), None, None, 0.0032, 3); w = r.uniform(0.002, 0.006)
        for v in b.data.vertices:
            if v.co.x > 0.012: k = (v.co.x - 0.012) / 0.0155; v.co.z -= w * k * k * (0.5 + v.co.y / 0.043) * (v.co.z / 0.0115); v.co.x -= w * 0.6 * k
        paint(ctx, b, "eraser_white"); s = hl.extrude("sleeve", hl.rounded_rect(0.0225, 0.0125, 0.0026, 3), 0.036, (-0.0262, 0, 0.00585), None, None, 0, plane="yz"); s = lay(ctx, s, "eraser", "z", rest="p_blue"); lay(ctx, s, "eraser", "-z"); o = join([b, s], "eraser"); rest(o); o.parent = root; ctx.col(root, (0.054, 0.022, 0.0120), (0, 0, 0.0062)); return prop(ctx, root, 0.019, "rubber", "eraser", behavior="use_eraser")
    if kind == "sharpener":
        b = hl.extrude("body", [(-0.0125, -0.0062), (0.0125, -0.0074), (0.0125, 0.0074), (-0.0125, 0.0062)], 0.0105, (0, 0, 0), None, None, 0.0006, 1); paint(ctx, b, "m_alu"); hole = hl.cyl("hole", 0.0041, 0.0003, (0.01246, 0, 0.0048), None, None, 0, 18, axis="x"); paint(ctx, hole, "p_black"); bl = hl.box("blade", (0.0225, 0.0078, 0.0006), (0.000, 0.0008, 0.0108), None, None, 0.0002, 1, rot=(0, 0, 5)); paint(ctx, bl, "m_steel_dark"); sc = hl.cyl("screw", 0.0025, 0.0011, (0.001, 0.0008, 0.0110), None, None, 0.0004, 14); paint(ctx, sc, "m_brass"); sl = hl.box("slot", (0.0036, 0.0005, 0.0002), (0.001, 0.0008, 0.01212), None, None, 0); paint(ctx, sl, "p_black"); g = [paint(ctx, hl.box("groove", (0.0012, 0.0004, 0.0085), (-0.009 + i * 0.0022, s * (0.0065 + 0.00011 * i), 0.0052), None, None, 0, rot=(0, 0, 0)), "m_steel_dark") for i in range(4) for s in (-1, 1)]; o = join([b, hole, bl, sc, sl, *g], "sharpener"); rest(o); o.parent = root; ctx.col(root, (0.025, 0.014, 0.0116), (0, 0, 0.0058)); return prop(ctx, root, 0.0075, "metal", "pencil sharpener")
    b = hl.extrude("body", hl.catmull([(-0.039, 0.000), (-0.030, 0.0125), (-0.008, 0.0165), (0.018, 0.0140), (0.036, 0.0060), (0.039, -0.004), (0.028, -0.0120), (0.000, -0.0150), (-0.028, -0.0110)], 3, closed=True)[::-1], 0.0140, (0, 0, 0.0004), None, None, 0.0030, 3); lay(ctx, b, "correction", "z", rest="p_white"); w = hl.cyl("wheel", 0.0038, 0.0065, (0.0400, -0.0020, 0.0040), None, None, 0.0004, 14); paint(ctx, w, "p_blue"); o = join([b, w], "correction"); rest(o); o.parent = root; ctx.col(root, (0.070, 0.027, 0.0142), (0, 0, 0.0074)); return prop(ctx, root, 0.017, "plastic", "correction tape")
