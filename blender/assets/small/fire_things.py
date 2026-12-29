"""Candle in a glass (level 1 new .. 0.2 burned down; a click lights it, behaviour `candle`), tealight (level), matches (box, open 0..1), match (burnt), lighter (color 0..3)."""
from small_home_common import *
META = {"id": "fire_things", "size": [0.08, 0.08, 0.09], "room": "f1_living"}

def jar_candle(ctx, k, root, level=None, **_):
    level = [0.55, 0.8, 0.35][k.seed % 3] if level is None else level; r, h, t = 0.0400, 0.0900, 0.0032; g = k.m("glass_drink")
    P = [hl.lathe("glass", [(0, GAP), (r - 0.004, GAP), (r - 0.0012, GAP + 0.0010), (r, GAP + 0.0042), (r, h - 0.0010), (r - 0.0006, h - 0.0001), (r - t + 0.0006, h - 0.0001), (r - t, h - 0.0010), (r - t, 0.0125), (r - t - 0.003, 0.0098), (0, 0.0092)], mat=g, n=40)]
    z = 0.0110 + level * 0.058; ri = r - t - 0.00015; w = hl.lathe("wax", [(0, 0.0100), (ri - 0.003, 0.0102), (ri, 0.0132), (ri, z + 0.0016 + 0.010 * (1 - level) * 0.4), (ri - 0.0010, z + 0.0009), (ri - 0.0045, z), (ri * 0.45, z - 0.0009), (0.004, z - 0.0006), (0, z - 0.0004)], n=40)
    k.c(w, "ivory"); k.pic(w, "wax", "z", rect=(-ri, ri, -ri, ri), faces=lambda n, c: n[:, 2] > 0.4); P.append(w); a = k.r.uniform(0, 6.28); P.append(k.c(hl.tube("wick", [(0, 0, z - 0.001), (0.0003, 0, z + 0.004), (0.0022 * math.cos(a), 0.0022 * math.sin(a), z + 0.0085)], 0.0009, n=6), "burnt"))
    lab = sheet("label", [[((r + 0.00035) * math.sin(q), -(r + 0.00035) * math.cos(q), y) for q in np.linspace(-0.62, 0.62, 13)] for y in np.linspace(0.026, 0.068, 3)]); k.wrap(lab, "candle", 0.026, 0.068, arc=math.degrees(1.24)); P.append(lab)
    join_at(P, "jar_candle", root); ctx.fx("wick_tip", {"fx": "flame", "part": "wick"}, (0.0022 * math.cos(a), 0.0022 * math.sin(a), z + 0.0085), root)
    k.cols(root, ((r * 1.42, r * 1.42, z), (0, 0, GAP + z / 2)), *[((0.004, 0.0315, h), ((r - 0.002) * math.cos(q), (r - 0.002) * math.sin(q), GAP + h / 2), (0, 0, math.degrees(q))) for q in np.arange(8) / 8 * 2 * math.pi])
    return k.prop(root, 0.22 + 0.19 * level, "glass", "candle", "compound", behavior=["use_blow", "candle"], breakable=True)

def tealight(ctx, k, root, level=None, **_):
    """Tea light in its aluminium cup, half burned: a flat pool of wax, the cup is dented a little."""
    level = [0.7, 0.45, 0.9][k.seed % 3] if level is None else level; R, h = 0.0190, 0.0155; cup = hl.lathe("cup", [(0, 0), (R - 0.0015, 0), (R, 0.0015), (R + 0.0002, h - 0.0006), (R + 0.0011, h), (R + 0.0002, h + 0.0001), (R - 0.0004, h - 0.0008), (R - 0.0004, 0.0012), (0, 0.0012)], n=30); c = coords(cup); a = np.arctan2(c[:, 1], c[:, 0]); q = k.r.uniform(0, 6.28); c[:, :2] *= (1 - 0.055 * np.exp(-((np.cos(a - q) - 1) / 0.05) ** 2) * np.clip(c[:, 2] / h, 0, 1) + 0.004 * np.sin(18 * a) * (c[:, 2] > 0.002))[:, None]; set_coords(cup, c); k.c(cup, "silver")
    z = 0.0022 + level * 0.0098; ri = R - 0.0007; w = hl.lathe("wax", [(0, 0.0014), (ri - 0.0016, 0.0014), (ri - 0.0012, z + 0.0004), (ri - 0.0035, z - 0.0003), (0.0030, z - 0.0004), (0, z - 0.0002)], n=30); k.c(w, "ivory"); a = k.r.uniform(0, 6.28); tip = (0.0016 * math.cos(a), 0.0016 * math.sin(a), z + 0.0062); wick = k.c(hl.tube("wick", [(0, 0, z - 0.001), (0.0003, 0, z + 0.003), tip], 0.0008, n=5), "burnt")
    o = hl.join([cup, w, wick], "tealight"); pose(o); join_at([o], "tealight", root); ctx.fx("wick_tip", {"fx": "flame", "part": "wick"}, (tip[0], tip[1], tip[2] + GAP), root); return k.prop(root, 0.004 + 0.012 * level, "metal_thin", "tea light", "cylinder", behavior=["use_blow", "candle"], low=True)

def _match(k, burnt=False, at=(0, 0, 0), L=0.0435):
    s = hl.box("stick", (0.0021, L, 0.0021), (0, 0, 0), None, None, 0.0002, 1); P = [k.c(s, "matchwood")]
    if burnt: k.c(s, "burnt", faces=lambda n, c: c[:, 1] > L * 0.2)
    P.append(k.c(hl.sphere("head", 1, (0, L / 2, 0), None, None, 8, (0.0017, 0.0030, 0.0017)), "burnt" if burnt else "matchred")); o = hl.join(P, "match"); pose(o, at=at); return o

def matches(ctx, k, root, open=None, **_):
    open = k.r.uniform(0.25, 0.6) if open is None else open; W, D, H, t = 0.0360, 0.0540, 0.0145, 0.0006; P = []            # long side = Y, the tray slides out at +Y
    sl = hl.sweep("sleeve", [(0, -D / 2, H / 2 + GAP), (0, D / 2, H / 2 + GAP)], hl.rounded_rect(W, H, 0.0008, 1), caps=False); sl2 = hl.sweep("inside", [(0, -D / 2, H / 2 + GAP), (0, D / 2, H / 2 + GAP)], hl.rounded_rect(W - 2 * t, H - 2 * t, 0.0005, 1), caps=False); sl2.data.flip_normals(); k.c(sl2, "board"); k.c(sl, "kraft")
    k.pic(sl, "matchtop", "z", turn=1); k.pic(sl, "matchtop", "-z", turn=1); k.pic(sl, "striker", "x", rect=(-D / 2, D / 2, GAP, H + GAP)); k.pic(sl, "striker", "-x", rect=(-D / 2, D / 2, GAP, H + GAP)); P += [sl, sl2]
    for s in (-1, 1): q = [[(x, s * D / 2, z + H / 2 + GAP) for x, z in hl.rounded_rect(W - 2 * e, H - 2 * e, r_, 1)] for e, r_ in ((0, 0.0008), (t, 0.0005))]; n = len(q[0]); P.append(k.c(aim(np_mesh("rim", q[0] + q[1], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [(0, 0)] * (4 * n)), (0, s, 0)), "board"))          # the cut edge of the card
    dy = open * D * 0.8; w, d, h = W - 0.0022, D - 0.001, H - 0.0032; z = GAP + 0.0009; tray = [hl.box("b", (w, d, t), (0, dy, z + t / 2), bev=0)] + [hl.box("s", (t, d, h), (s * (w - t) / 2, dy, z + h / 2), bev=0) for s in (-1, 1)] + [hl.box("e", (w, t, h), (0, dy + s * (d - t) / 2, z + h / 2), bev=0) for s in (-1, 1)]; P.append(k.c(hl.join(tray, "tray"), "white"))
    many = k.r.randint(13, 24)
    for i in range(many): o = _match(k); j = i // 12; pose(o, (0, 0, k.r.uniform(-3, 3)), (-0.0140 + (i % 12) * 0.00255 + k.r.uniform(-0.0004, 0.0004), dy + k.r.uniform(-0.002, 0.003), z + t + 0.0003 + j * 0.0024)); P.append(o)
    my = (max(D / 2, dy + d / 2) - D / 2) / 2; o = bake(hl.join(P, "matches")); o.data.transform(Matrix.Rotation(RAD(-90), 4, "Z") @ Matrix.Translation((0, -my, 0))); o.data.update()                    # long side = X
    join_at([o], "matches", root); k.cols(root, ((D, W, H), (-my, 0, GAP + H / 2)), ((d, w, h), (dy - my, 0, z + h / 2))); return k.prop(root, 0.011, "cardboard", "matches", "compound", behavior="use_matchbox", count=many)

def match(ctx, k, root, burnt=True, **_):
    o = _match(k, burnt); c = coords(o)
    if burnt: c[:, 0] += 0.0040 * np.clip(c[:, 1] / 0.02, 0, 1) ** 2; c[:, 2] += 0.0016 * np.clip(c[:, 1] / 0.02, 0, 1) ** 2
    set_coords(o, c); pose(o); join_at([o], "match", root); return k.prop(root, 0.0004, "wood", "match", behavior="use_match", **({"burnt": True} if burnt else {}))

def lighter(ctx, k, root, color=None, **_):
    c = ["carred", "teal", "caryellow", "blackgloss"][(k.seed if color is None else color) % 4]; n = 28; ring = lambda a, b, z, dx=0: np.column_stack([superellipse(a, b, n, 2.5) + [dx, 0], np.full(n, z)])
    body = loft("body", [ring(0.0112, 0.0051, 0), ring(0.0122, 0.0060, 0.0008), ring(0.0123, 0.0061, 0.040), ring(0.0122, 0.0060, 0.0590), ring(0.0117, 0.0055, 0.0598)]); k.c(body, c); st = k.m("chrome")
    hood = loft("hood", [ring(0.0068, 0.0058, 0.0596, -0.0046), ring(0.0068, 0.0058, 0.0745, -0.0046), ring(0.0060, 0.0050, 0.0750, -0.0046), ring(0.0058, 0.0048, 0.0700, -0.0046)], st, angle=40, caps=False)
    wheel = hl.cyl("wheel", 0.0044, 0.0052, (0.0040, 0, 0.0688), st, None, 0.0003, 22, axis="y", origin="center"); thumb = k.c(hl.box("thumb", (0.0100, 0.0070, 0.0034), (0.0086, 0, 0.0626), None, None, 0.0012, rot=(0, 14, 0)), "blackgloss" if c != "blackgloss" else "red")
    o = hl.join([body, hood, wheel, thumb], "lighter"); pose(o, (-90, 0, 0)); center(o); join_at([o], "lighter", root); return k.prop(root, 0.019, "plastic", "lighter", behavior="use_lighter")

KINDS = {f.__name__: f for f in (jar_candle, tealight, matches, match, lighter)}
def build(ctx, seed=0, kind="jar_candle", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("fire_" + kind), **p)
