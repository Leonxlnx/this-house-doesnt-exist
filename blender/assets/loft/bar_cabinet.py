"""Bar under the slope: walnut top 1.90 x 0.62 m on a green shaker cabinet, open bay on the left for the drinks fridge (clear 0.620 x 0.880), open shelves in the middle, two doors on the right with brass pulls, and a bottle opener on a string at a brass hook.
Front -Y, origin on the floor, back at y = +0.31. TOP = height of the counter; SHELVES = heights of the open shelves, SHELF_X their range. Joints "left door", "right door"; shelves inside have colliders."""
import math
import hl
from loft_common import *
META = {"id": "bar_cabinet", "size": [1.900, 0.640, 0.930], "room": "f3_loft"}
W, D, TOP, TT = 1.900, 0.620, 0.930, 0.040; X0, X1, X2, X3 = -0.930, -0.290, 0.240, 0.930; T = 0.019; SHELVES = (0.1090, 0.3790, 0.6390); SHELF_X = (X1 + 0.030, X2 - 0.012); Y0 = -0.275; DOOR_SHELVES = (0.1090, 0.4990)

def build(ctx, seed=0):
    m = ctx.mat; root = ctx.root("bar_cabinet"); green, wood, brass, dark, ply = m("cabinet_green"), m("walnut"), m("metal_brass_aged"), m("loft_dark"), m("cabinet_white"); P = []; yb = D / 2 - 0.004; zt = TOP - TT
    # counter: three glued boards with an eased edge
    ws = (0.196, 0.222, 0.202); y = -D / 2; [(B(P, "board", (-W / 2, y + sum(ws[:i]), zt), (W / 2, y + sum(ws[:i + 1]), TOP), wood, 0.0004 if i == 1 else 0.0012, 2, grain="x", seed=31 + i)) for i in range(3)]; P.append(hl.cyl("nose", 0.0030, W - 0.002, (-W / 2 + 0.001, y + 0.0014, TOP - 0.0032), wood, None, 0, 12, axis="x"))
    # sides and partitions
    for x, g in ((X0 - T, 1), (X1, 2), (X3, 4)): B(P, "side", (x, Y0, 0.0005), (x + T, yb, zt), green, 0.0014, 2, grain="z", seed=g)
    B(P, "part", (X2, Y0 + 0.004, 0.09), (X2 + T, yb, zt), green, 0.0012, 2, grain="z", seed=3); B(P, "back", (X1 + T, yb - 0.008, 0.09), (X3, yb, zt), green, 0.0004, grain="x", seed=6); B(P, "rail", (X0, Y0 + 0.012, zt - 0.022), (X1, Y0 + 0.032, zt), green, 0.0010, grain="x", seed=7)
    a, b = X1 + T, X3; B(P, "kick", (a, Y0 + 0.060, 0.0005), (b, Y0 + 0.076, 0.090), green, 0.0008, grain="x", seed=8)
    # open shelves with a face edge, floor and shelf behind the doors
    for i, z in enumerate(SHELVES): B(P, "shelf", (a, Y0 + (0.002 if i == 0 else 0.010), z - T), (X2, yb - 0.008, z), wood if i else green, 0.0012, 2, grain="x", seed=11 + i)
    for i, z in enumerate(DOOR_SHELVES): B(P, "shelf_in", (X2 + T, Y0 + (0.002 if i == 0 else 0.030), z - T), (X3, yb - 0.008, z), green if i == 0 else ply, 0.0010, 2, grain="x", seed=21 + i)
    B(P, "header", (X2 + T, Y0 + 0.002, zt - 0.020), (X3, Y0 + 0.022, zt), green, 0.0008, grain="x", seed=25)
    # hook, string and opener on the partition on the right of the open shelves, where a hand finds it
    hx, hy, hz = X2 - 0.0010, Y0 + 0.030, 0.846; P.append(hl.lathe("rose", [(0.0090, 0), (0.0090, 0.0012), (0.0070, 0.0022), (0.0, 0.0024)], (hx, hy, hz), brass, None, 20, rot=(0, -90, 0))); P.append(hl.tube("hook", hl.catmull([(hx, hy, hz), (hx - 0.012, hy, hz + 0.001), (hx - 0.020, hy, hz - 0.006), (hx - 0.020, hy, hz - 0.015), (hx - 0.013, hy, hz - 0.020), (hx - 0.0075, hy, hz - 0.0145)], 5), 0.0016, mat=brass, n=10))
    sx = hx - 0.0165; str_ = [(sx, hy - 0.0030, hz - 0.0200)] + [(sx + 0.0012 * math.sin(i * 1.3), hy - 0.0030 - 0.0045 * i / 9, hz - 0.030 - 0.0052 * i) for i in range(10)]; P.append(hl.tube("string", hl.catmull(str_, 3), 0.0011, mat=m("canvas"), n=6)); P.append(hl.tube("string2", hl.catmull([(p[0], p[1] + 0.0060 - 0.0045 * i / 10, p[2]) for i, p in enumerate(str_)], 3), 0.0011, mat=m("canvas"), n=6)); zo = str_[-1][2]
    w = hl.rounded_rect(0.0290, 0.1050, 0.0140, 8); hole = [(x, z + 0.028) for x, z in hl.rounded_rect(0.0190, 0.0230, 0.0070, 6)]; small = [(0.0030 * math.cos(2 * math.pi * i / 14), -0.0450 + 0.0030 * math.sin(2 * math.pi * i / 14)) for i in range(14)]
    o = hl.extrude("opener", w, 0.0024, (0, 0, 0), m("stainless_brushed"), None, 0.0006, 2, plane="xz", holes=[hole, small]); P.append(at_rot(flat(o), (sx, hy - 0.0062, zo - 0.0440), (180, 0, 86)))
    # hinge arms on the inner faces beside the two doors, each with two screws; the cups sit in the doors
    steel = m("stainless_brushed"); HZ = (0.185, zt - 0.092)
    for face, k in ((X2 + T, 1), (X3, -1)):
        for z in HZ:
            lo, hi = sorted((face, face + k * 0.0105)); B(P, "hinge_arm", (lo, Y0 + 0.004, z - 0.0065), (hi, Y0 + 0.072, z + 0.0065), steel, 0.0016, 2, seed=41); lo, hi = sorted((face, face + k * 0.0016)); B(P, "hinge_plate", (lo, Y0 + 0.030, z - 0.0240), (hi, Y0 + 0.056, z + 0.0240), steel, 0.0005, seed=42)
            for g in (-0.0165, 0.0165): P.append(hl.lathe("hinge_screw", [(0.0036, 0), (0.0034, 0.0010), (0.0014, 0.0013), (0.0012, 0.0007), (0, 0.0007)], (face + k * 0.0016, Y0 + 0.043, z + g), steel, None, 14, rot=(0, 90 * k, 0)))
    one(P, "bar_body", root); c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    c((-W / 2, -D / 2, zt), (W / 2, D / 2, TOP)); [c((x, Y0, 0), (x + T, yb, zt)) for x in (X0 - T, X1, X2, X3)]; c((X1, yb - 0.010, 0.0), (X3, yb, zt)); [c((a, Y0 + 0.005, z - T), (X2, yb, z)) for z in SHELVES]; [c((X2 + T, Y0 + 0.02, z - T), (X3, yb, z)) for z in DOOR_SHELVES]; c((a, Y0 + 0.060, 0), (b, Y0 + 0.076, 0.09))
    # doors
    x0, x1 = X2 + 0.0015, X3 + T - 0.0015; dw = (x1 - x0 - 0.0030) / 2; z0, z1 = 0.0925, zt - 0.0035; h = z1 - z0
    for s, name in ((-1, "left door"), (1, "right door")):
        d = hl.shaker_front(ctx, "door_l" if s < 0 else "door_r", dw, h, green, (x0 if s < 0 else x1, Y0 - 0.0015, (z0 + z1) / 2), None, 0.020, 0.057, 0.009, "left" if s < 0 else "right"); px = -s * (dw - 0.0285)
        pull = [hl.cyl("pull", 0.0055, 0.128, (px, -0.020 - 0.0290, h / 2 - 0.080 - 0.128), brass, None, 0.0012, 20)] + [hl.lathe("post", [(0.0075, 0), (0.0075, 0.0020), (0.0045, 0.0040), (0.0040, 0.0290), (0, 0.0290)], (px, -0.0200, h / 2 - 0.080 - 0.128 + q), brass, None, 18, rot=(90, 0, 0)) for q in (0.016, 0.112)]
        pull += [hl.lathe("hinge_cup", [(0.0195, 0), (0.0195, 0.0008), (0.0175, 0.0012), (0.0170, 0.0004), (0, 0.0004)], (-s * 0.0235, 0, z - (z0 + z1) / 2), steel, None, 28, rot=(-90, 0, 0)) for z in HZ]
        at = tuple(d.location); d.location = (0, 0, 0); hl.update(); o = join_at([d] + pull, "bar_door_l" if s < 0 else "bar_door_r", root, at); ctx.hs(o, {"joint": "hinge", "axis": "-z" if s < 0 else "z", "min": 0, "max": 94 if s < 0 else 112, "feel": "cabinet_soft", "name": name, "part": "door_l" if s < 0 else "door_r"}); ctx.col(o, (dw, 0.020, h), (-s * dw / 2, -0.010, 0)); ctx.col(o, (0.014, 0.014, 0.128), (px, -0.0490, h / 2 - 0.080 - 0.064))
    ctx.hs(root, {"name": "bar", "mat": "wood"}); return root
