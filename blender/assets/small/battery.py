"""Batteries lying along X. kind = aa, aaa (n = brand 0..1), nine (9 volt, stands), coin; pair: SET of two that rolled apart; pack: SET, opened blister with 5 of 8 left."""
import math, random
import hl
from desk_common import child, join, lay, move, paint, prop, rest, slab, wrap
from pen import rod
META = {"id": "battery", "size": [0.0505, 0.0145, 0.0145], "room": "f1_kitchen"}

def cell_(ctx, root, kind="aa", n=0, turn=0.0):
    L, R = (0.0505, 0.00725) if kind == "aa" else (0.0445, 0.00525); x = L / 2; nub = 0.0014 if kind == "aa" else 0.0011
    s = wrap(ctx, rod(ctx, "sleeve", [(-x + 0.0004, R - 0.0011), (-x + 0.0003, R - 0.0003), (-x + 0.0008, R), (x - nub - 0.0008, R), (x - nub - 0.0003, R - 0.0003), (x - nub - 0.0004, R - 0.0011)], "p_black", 24), f"aa_{n % 2}", "x", -x + 0.0004, x - nub - 0.0004, along=False, start=0.0)
    # the drawn wrap stands upright: up = towards the nub
    P = [s, rod(ctx, "minus", [(-x, 0), (-x, R - 0.0026), (-x + 0.0004, R - 0.0018), (-x + 0.0004, R - 0.0010)], "m_steel", 24), rod(ctx, "plus", [(x - nub - 0.0004, R - 0.0010), (x - nub - 0.0002, R * 0.42), (x - 0.0003, R * 0.38), (x, R * 0.30), (x, 0)], "m_steel", 24)]
    o = join(P, "cell"); move(o, (0, 0, 0), (turn, 0, 0)); rest(o); o.parent = root; q = hl.cyl("col_b", R, L, (0, 0, R), None, root, 0, 14, axis="x", origin="center"); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, 0.0235 if kind == "aa" else 0.0115, "metal", "AA battery" if kind == "aa" else "AAA battery", rolls=True)

def build(ctx, seed=0, kind="aa", n=0):
    root = ctx.root("battery"); r = random.Random(seed * 7 + n)
    if kind in ("aa", "aaa"): return cell_(ctx, root, kind, n, r.uniform(0, 360))
    if kind == "coin":
        o = hl.lathe("coin_cell", [(0, 0), (0.0086, 0), (0.0090, 0.0004), (0.0092, 0.0010), (0.0099, 0.0011), (0.0100, 0.0016), (0.0100, 0.0030), (0.0098, 0.0032), (0, 0.0032)], n=32); paint(ctx, o, "m_steel"); lay(ctx, o, "coin_cell", "z", dot=0.9); o.parent = root; q = hl.cyl("col_b", 0.010, 0.0032, (0, 0, 0), None, root, 0, 16); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, 0.0030, "metal", "coin cell")
    if kind == "nine":
        W, D, H = 0.0265, 0.0175, 0.0460; o = hl.box("nine", (W, D, H), (0, 0, H / 2), None, None, 0.0012, 2); move(o); paint(ctx, o, "p_black"); a = 0
        for ax, w in (("-y", W), ("x", D), ("y", W), ("-x", D)): lay(ctx, o, "nine", ax, (-w / 2 - a, 0.0006, -w / 2 - a + 0.0885, H - 0.0006), dot=0.8); a += w
        top = hl.box("lid", (W - 0.002, D - 0.002, 0.0004), (0, 0, H + 0.0002), None, None, 0, 1); paint(ctx, top, "p_black"); a = hl.lathe("snap", [(0.0029, H + 0.0003), (0.0029, H + 0.0024), (0.0026, H + 0.0027), (0, H + 0.0027)], (-0.0062, 0, 0), n=16); b = hl.lathe("socket", [(0.0042, H + 0.0003), (0.0042, H + 0.0022), (0.0046, H + 0.0026), (0.0036, H + 0.0026), (0.0033, H + 0.0006), (0, H + 0.0006)], (0.0062, 0, 0), n=6); P = [o, top, paint(ctx, a, "m_steel"), paint(ctx, b, "m_steel")]; o = join(P, "nine"); o.parent = root; ctx.col(root, (W, D, H + 0.0027), (0, 0, (H + 0.0027) / 2)); return prop(ctx, root, 0.046, "metal", "9 volt battery")
    if kind == "pair":
        for i, (x, y, a) in enumerate(((0, -0.008, 4), (0.010, 0.013, -11))): cell_(ctx, child(ctx, root, f"cell_{i}", (x, y, 0), (0, 0, a)), "aa", n, r.uniform(0, 360))
        return root
    c = child(ctx, root, "card"); W, H = 0.092, 0.122; o = slab(ctx, "card", W, H, "blister", "board_grey", "board_grey", 0.0006, lambda x, y: (x, y, 0.004 * (y / 0.06) ** 2 * (y > 0) + 0.0008 * (x / 0.046) ** 2), nx=4, ny=8, r=0.004); f = hl.box("shelf", (W - 0.010, 0.0010, 0.0100), (0, -0.0500, 0.0055), None, None, 0); paint(ctx, f, "p_offwhite"); P = [o, f]
    for s in (-1, 1): w = hl.box("wall", (0.0008, 0.0560, 0.0070), (s * (W / 2 - 0.0060), -0.0220, 0.0042), None, None, 0); P.append(paint(ctx, w, "p_offwhite"))
    o = join(P, "card"); rest(o); o.parent = c; ctx.col(c, (W, H, 0.0012), (0, 0, 0.0008)); prop(ctx, c, 0.018, "cardboard", "battery pack")                 # card and blister; lighter, five cells press it into the table
    for i in range(5): cell_(ctx, child(ctx, root, f"cell_{i}", (-0.0325 + [0, 1, 2, 3.2, 4.3][i] * 0.0151, -0.0215 + r.uniform(-0.001, 0.001), 0.0015), (0, 0, 90 + ([0, 0, 0, -3, -7][i]))), "aa", 0, r.uniform(0, 360))
    return root
