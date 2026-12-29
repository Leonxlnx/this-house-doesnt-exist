"""Power strip with six outlets and a lit rocker, lies on the floor, long side along X, the cord leaves at +X. n = 0 white, 1 black. plugs = 0..3: chargers and plugs that sit in it.
cord = [[x, y, z], ...] path of the cord behind the end (default: a lazy metre along the floor); loose=True: a prop with the cord wound up (cupboard, garage). Otherwise it is fixed to the floor, like one that hangs on its plugs."""
import math
import hl
from desk_common import cable, join, lay, move, paint, prop
from desk_device import edge, outlet, patch, shell
META = {"id": "power_strip", "size": [0.285, 0.052, 0.040], "room": "f2_office"}

def build(ctx, seed=0, n=0, plugs=2, cord=None, loose=False):
    root = ctx.root("power_strip"); n %= 2; sw, co, dark = [("p_offwhite", "cord_white", "p_black"), ("p_black", "cord_black", "p_soft")][n]; W, D, H = 0.285, 0.050, 0.0300; b = shell(ctx, "body", W, D, 0.0110, edge(0.0010, H, 0.0020, 0.0050), sw, None, 5); P = [b]; xs = [-0.118 + i * 0.0385 for i in range(6)]
    P += [outlet(ctx, (x, 0, H), "z", dark if n == 0 else "p_grey") for x in xs]; P += [patch(ctx, "face", 0.0325, 0.0340, 0.0060, (x, 0, H - 0.00002), "p_white" if n == 0 else "p_soft", 0.00004) for x in xs]; lab = patch(ctx, "label", 0.060, 0.024, 0.001, (-0.05, 0, 0.0010), "p_offwhite", 0.00005, 3, "-z"); P.append(lay(ctx, lab, "strap_label", "-z"))
    P += [patch(ctx, "foot", 0.012, 0.012, 0.005, (sx * 0.125, sy * 0.016, 0.0012), "rubber_black", 0.0012, 3, "-z") for sx in (-1, 1) for sy in (-1, 1)]; nip = hl.lathe("nipple", [(0.0085, 0), (0.0080, 0.004)] + [(0.0062 - 0.0004 * i + 0.0006 * (j % 2), 0.007 + 0.006 * i + 0.003 * j) for i in range(3) for j in (0, 1)] + [(0.0042, 0.026), (0, 0.026)], n=14, axis="x"); move(nip, (W / 2 - 0.001, 0, 0.0145)); P.append(paint(ctx, nip, co))
    r = [(W / 2 + 0.022, 0, 0.0145)]; r += [tuple(p) for p in cord] if cord else [(W / 2 + 0.060, 0.004, 0.0065), (W / 2 + 0.150, 0.030, 0.0040), (W / 2 + 0.240, 0.100, 0.0040), (W / 2 + 0.210, 0.190, 0.0040), (W / 2 + 0.090, 0.200, 0.0040), (W / 2 + 0.040, 0.280, 0.0040), (W / 2 + 0.120, 0.360, 0.0040)] if not loose else [(W / 2 + 0.040, -0.004, 0.0100), (W / 2 + 0.052, -0.030, 0.0060), (W / 2 + 0.030, -0.052, 0.0050), (0.060, -0.056, 0.0050), (-0.060, -0.058, 0.0050), (-0.110, -0.048, 0.0060), (-0.112, -0.040, 0.0130), (-0.050, -0.042, 0.0140), (0.070, -0.040, 0.0130), (0.135, -0.048, 0.0120), (0.120, -0.060, 0.0130), (0.020, -0.062, 0.0130), (-0.070, -0.064, 0.0060)]
    P.append(cable(ctx, "cord", r, 0.0038, co, 8, 5, floor=True))
    if loose: tie = hl.box("tie", (0.006, 0.030, 0.018), (0.010, -0.051, 0.0095), None, None, 0.003, 1); P.append(paint(ctx, tie, "p_black"))
    for i in range(plugs):
        x = xs[[1, 4, 2][i]]
        if i == 0: q = hl.extrude("brick", hl.rounded_rect(0.031, 0.040, 0.005, 3), 0.030, (x, -0.004, H), None, None, 0.0025, 2); P.append(paint(ctx, q, "p_white")); P.append(cable(ctx, "usb", [(x, -0.004, H + 0.030), (x, -0.004, H + 0.042), (x + 0.006, -0.018, H + 0.052), (x + 0.012, -0.050, H + 0.020), (x + 0.020, -0.080, 0.0040), (x + 0.060, -0.120, 0.0022), (x + 0.140, -0.130, 0.0022), (x + 0.200, -0.170, 0.0022)], 0.0018, "cord_white", 7, 4, floor=True)); P.append(paint(ctx, hl.box("tip", (0.0110, 0.0060, 0.014), (x, -0.004, H + 0.036), None, None, 0.0018, 1), "p_white"))
        else: q = hl.extrude("plug", hl.rounded_rect(0.026, 0.028, 0.008, 3), 0.019, (x, -0.001, H), None, None, 0.0030, 2); c = "p_soft" if i == 1 else "p_offwhite"; P.append(paint(ctx, q, c)); P.append(cable(ctx, "lead", [(x, -0.010, H + 0.010), (x, -0.024, H + 0.012), (x + 0.004, -0.044, H - 0.004), (x + 0.010, -0.062, 0.0070), (x - 0.010 - 0.03 * i, -0.110, 0.0032), (x - 0.080, -0.150, 0.0032), (x - 0.190, -0.160, 0.0032)], 0.0030, "cord_black" if i == 1 else "cord_white", 8, 4, floor=True))
    join(P, "strip", root); k = patch(ctx, "rocker", 0.013, 0.021, 0.0015, (0, 0, 0), "p_red", 0.0040, 3, "z", 0.0010); k = join([k], "rocker", root, (0.1235, 0, H - 0.0010), (7, 0, 0)); ctx.hs(k, {"joint": "press", "axis": "-z", "depth": 0.0012, "name": "power strip", "feel": "switch", "part": "rocker"}); ctx.col(k, (0.013, 0.021, 0.004), (0, 0, 0.002))
    ctx.col(root, (W, D, H), (0, 0, H / 2 + 0.0005)); [ctx.col(root, (0.030, 0.036, 0.028), (xs[[1, 4, 2][i]], -0.002, H + 0.014)) for i in range(plugs)]
    if loose: ctx.col(root, (0.26, 0.030, 0.018), (0.01, -0.051, 0.0095)); return prop(ctx, root, 0.42, "plastic", "power strip")
    return ctx.hs(root, {"mat": "plastic", "name": "power strip"})
