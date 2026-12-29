"""Horizontal blind, white faux wood slats of 2 in, mounted inside the window opening. Origin: middle of the opening, on the sill (stool), in the plane of the wall face; front -Y, the blind hangs behind it (y 0 to 0.065).
W, H: clear width and height between the jambs. lift: how far it is pulled up (m), tilt: angle of the slats (0 = open, 72 = closed), skew: how much higher the right end of the rail hangs (it caught on one cord),
slip: [slat, metres] one slat has come out of its ladder on the left. Behaviour `blinds` (same formula in blind_decor_common.py): drag the bottom rail, turn the wand, click the slats."""
from decor_common import *
import blind_decor_common as bd
META = {"id": "blind", "size": [1.196, 0.065, 1.703], "room": "f2_guest"}

def build(ctx, seed=0, W=1.196, H=1.703, lift=0.0, tilt=18.0, skew=0.0, slip=(-1, 0.0)):
    k = K(ctx, seed); b = bd.spec(W, H, lift, tilt, skew, slip); w, yc = b["w"], b["yc"]; white, slats, cord, clear = k.m("liv_painted_white"), k.m("decor_slat"), k.m("cotton_white"), k.m("liv_glass"); root = ctx.root("blind")
    # head: steel box under the head jamb, a wooden valance in front of it that is a hair short and has slipped down a little at one end
    P = [hl.box("headrail", (W - 0.012, 0.048, 0.044), (0, yc + 0.001, H - 0.0225), white, None, 0.0012, 1)]; v = hl.extrude("valance", [(-0.0045, 0), (-0.0060, 0.010), (-0.0040, 0.020), (-0.0055, 0.050), (-0.0030, 0.062), (-0.0050, 0.070), (0.0030, 0.070), (0.0030, 0)], W - 0.008, (-(W - 0.008) / 2, 0, H - 0.0715), slats, None, 0.0006, 1, plane="yz", grain="x"); P.append(v)
    P += [hl.box("clip", (0.014, 0.004, 0.012), (s * (W / 2 - 0.13), 0.0045, H - 0.0068), clear, None, 0.0006, 1) for s in (-1, 1)]; spin(v, (0, 0.10, 0), (0, 0, -0.0008), (0, 0, H - 0.036)); join_at([bake(p) for p in P], "head", root); ctx.col(root, (W - 0.012, 0.058, 0.066), (0, 0.028, H - 0.034))
    V, F, UV = bd.mesh(b, lift, tilt, skew); s = np_mesh("slats", V, F, UV, slats, None, angle=30); S = [s]
    # ladders and lift cords: two ends each, the behaviour stretches everything that is no slat between the rail and the head
    for x in (-w / 2 + 0.150, 0.03, w / 2 - 0.150):
        z0, z1 = bd.rail_z(b, x, lift, skew) + b["rail"] - 0.004, H - 0.047
        for y, r in ((yc - 0.0266, 0.0007), (yc + 0.0266, 0.0007), (yc + 0.0100, 0.0009)): S.append(hl.tube("ladder", [(x, y, z0), (x, y, z1)], r, mat=cord, n=4))
    o = join_at([bake(p) for p in S], "slats", root); ctx.hs(o, {"part": "slats"}); lo = b["zr"] + lift + b["rail"] + 0.004; hi = H - 0.068; ctx.col(o, (w, 0.050, hi - lo), (0, yc, (lo + hi) / 2))          # one box from the rail to the head; the behaviour makes it shorter and longer
    # bottom rail: the joint moves an empty, the bar in it leans by itself
    e = hl.empty("rail", (0, yc, b["zr"] + lift), root); ctx.hs(e, {"joint": "slide", "axis": "z", "min": round(-lift, 4), "max": round(b["max"] - lift, 4), "part": "rail", "name": "blind", "feel": "window_sash", "mass": 1.6, "friction": 9.0, "damping": 14.0, "stop": 0.02, "hand": 60})
    g = hl.empty("bar", (0, 0, 0), e, (0, -math.degrees(math.atan2(skew, w)), 0)); ctx.hs(g, {"part": "bar"}); B = [hl.box("bar", (w, 0.0500, b["rail"] - 0.0006), (0, 0, b["rail"] / 2), slats, None, 0.0022, 2, grain="x", seed=3)]
    B += [hl.cyl("plug", 0.0062, 0.0014, (x, -0.0245, b["rail"] / 2), clear, None, 0.0004, 14, axis="y") for x in (-w / 2 + 0.150, 0.03, w / 2 - 0.150)]; join_at([bake(p) for p in B], "bar_body", g); ctx.col(e, (w, 0.050, b["rail"]), (0, 0, b["rail"] / 2))
    # wand: clear hexagonal rod on a hook, left; it is turned to tilt the slats
    x, L = -w / 2 + 0.062, 0.62; q = hl.empty("wand", (x, 0.0015, H - 0.060), root); W_ = [hl.lathe("rod", [(0, -L), (0.0040, -L), (0.0058, -L + 0.003), (0.0058, -L + 0.040), (0.0042, -L + 0.052), (0.0042, -0.026), (0.0030, -0.018), (0, -0.018)], mat=clear, n=6), hl.tube("hook", [(0, 0, -0.022), (0, 0, -0.006), (0.0030, 0, 0.0005), (0, 0, 0.0055)], 0.0011, mat=k.m("nickel_brushed"), n=6)]
    join_at([bake(p) for p in W_], "wand", q); ctx.col(q, (0.013, 0.013, L - 0.02), (0, 0, -L / 2 - 0.008)); ctx.hs(q, {"joint": "rotary", "axis": "z", "min": -360, "max": 360, "rest": round(tilt * 5, 1), "part": "wand", "name": "wand", "feel": "knob"})
    # two lift cords with a wooden acorn, right. They grow longer outside by what is lifted, the acorn stops above the stool
    x = w / 2 - 0.075; drop = min(0.40 + lift, H - 0.115); c = hl.empty("cord", (x, 0.0010, H - 0.055), root); ctx.hs(c, {"part": "cord"}); ctx.col(c, (0.020, 0.008, 0.33), (0, 0, -0.195)); ln = hl.empty("line", (0, 0, 0), c); ctx.hs(ln, {"part": "line"}); join_at([bake(hl.tube("cord", [(dx, 0, 0.004), (dx * 0.4, 0, -drop + 0.030)], 0.0010, mat=cord, n=5)) for dx in (-0.006, 0.006)], "cords", ln)
    t = hl.empty("tassel", (0, 0, -drop), c); ctx.hs(t, {"part": "tassel"}); hl.lathe("acorn", [(0, 0), (0.0055, 0.001), (0.0082, 0.010), (0.0074, 0.022), (0.0040, 0.032), (0.0022, 0.034), (0, 0.034)], (0, 0, 0), k.m("liv_oak"), t, 16)
    ctx.hs(root, {"behavior": "blinds", "name": "blind", "blind": b, "h": round(H, 4), "drop": round(drop, 4)}); return root
