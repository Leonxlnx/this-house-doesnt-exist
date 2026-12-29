"""Plastic tub for the toy shelf: 0.300 wide, 0.310 deep, h high (0.19 fits both rows of kids/storage toy_shelf), walls 2.4 mm lean out by 9 mm, rolled rim, two grips, card with a drawn label on the front (tag_cars, tag_dinos, tag_legs, tag_stuff or None).
A prop, open at the top. IN = clear width, depth at the floor; FLOOR = height of its floor: things in it start there. color: one of kid_atlas. fill: "bricks" | "blocks" = full of them (kids/tub_fill), one thing with the tub."""
from kid_common import *
META = {"id": "tub_kid", "size": [0.30, 0.31, 0.19], "room": "f2_kid"}
W, D, T, SL, FLOOR = 0.300, 0.310, 0.0024, 0.009, 0.0032; IN = (W - 2 * SL - 2 * T - 0.012, D - 2 * SL - 2 * T - 0.012)

def build(ctx, seed=0, h=0.19, color="kgreen", tag="tag_cars", fill=None, fill_seed=3):
    k = K(ctx, seed); root = ctx.root("tub_kid"); ring = lambda w, d, r, z: [(x, y, z) for x, y in hl.rounded_rect(w, d, r, 4)]; w0, d0 = W - 2 * SL - 0.012, D - 2 * SL - 0.012; at = lambda q, e=0.0: (w0 + 2 * SL * q + 2 * e, d0 + 2 * SL * q + 2 * e)          # q = 0 at the foot, 1 under the rim; the rim itself stands 6 mm out
    R = [ring(w0 - 0.008, d0 - 0.008, 0.018, 0.0), ring(*at(0, -0.001), 0.022, 0.0012), ring(*at(0.03), 0.024, 0.0050), ring(*at(0.5), 0.026, h * 0.5), ring(*at(0.94), 0.028, h - 0.014), ring(*at(0.95, 0.0052), 0.032, h - 0.0135), ring(*at(0.98, 0.0060), 0.032, h - 0.0060), ring(*at(1, 0.0052), 0.032, h - 0.0010), ring(*at(1, 0.0030), 0.030, h), ring(*at(1, -T), 0.027, h - 0.0012), ring(*at(0.5, -T), 0.024, h * 0.5), ring(*at(0.04, -T), 0.021, FLOOR + 0.0050), ring(*at(0, -T - 0.004), 0.018, FLOOR)]
    P = [k.c(loft("tub", R, angle=38), color)]
    for s in (-1, 1): P.append(k.c(hl.box("grip", (0.0040, 0.090, 0.0160), (s * (at(1)[0] / 2 + 0.0068), 0, h - 0.0140), None, None, 0.0016, 2), color))          # a lip to pull it by
    if tag:
        tw, th = mm(tag); lean = math.degrees(math.atan2(SL, h)); zc = h * 0.53; yf = -(d0 / 2 + SL * zc / h); a = k.r.uniform(-3.5, 3.5); c = k.pic(k.c(hl.box("tag", (tw, 0.0006, th), (0, 0, 0), None, None, 0, 1), "kpaper"), tag, "-y"); bake(c); c.data.transform(Matrix.Translation((k.r.uniform(-0.012, 0.012), yf - 0.0006, zc)) @ Matrix.Rotation(RAD(lean), 4, "X") @ Matrix.Rotation(RAD(a), 4, "Y")); c.data.update(); P.append(c)
    inside = []
    if fill:
        import tub_fill
        o, z1 = tub_fill.content(ctx, fill_seed, fill); o.data.transform(Matrix.Translation((0, 0, FLOOR + 0.0005))); o.data.update(); P.append(o); inside = [((IN[0] - 0.012, IN[1] - 0.012, z1), (0, 0, FLOOR + GAP + z1 / 2))]
    k.one(root, P, "tub", 1.20 if fill else 0.36, "plastic", {"bricks": "tub of bricks", "blocks": "tub of blocks"}.get(fill, "toy tub"), cols=[((w0, d0, FLOOR), (0, 0, FLOOR / 2 + GAP))] + inside); a = math.degrees(math.atan2(SL, h)); c = 0.006
    for s in (-1, 1): k.cols(root, ((c, d0 + SL, h - 0.002), (s * (w0 / 2 + SL / 2 - c / 2 + 0.0008), 0, h / 2 + GAP), (0, s * a, 0)), ((w0 + SL, c, h - 0.002), (0, s * (d0 / 2 + SL / 2 - c / 2 + 0.0008), h / 2 + GAP), (-s * a, 0, 0)))
    return root
