"""Things to write with, lying along X, the point towards -X. kind = click (ball pen, n = 0 black, 1 from the bank), stick (cheap pen with a cap, n = 0 blue, 1 black, 2 red), gel, marker (kid's felt pen, n = 0..5),
permanent (black, fine), highlighter, pencil (n = 0 nearly new, 1 half, 2 short, 3 chewed), crayon_pencil (coloured pencil, n = 0..7). cap=False: the cap sits on the back end (stick, gel, marker, permanent, highlighter)."""
import math, random
import numpy as np
import hl
from desk_common import cell, join, move, np_mesh, paint, pick, prop, rest, wrap
META = {"id": "pen", "size": [0.145, 0.011, 0.011], "room": "f1_kitchen"}
N = 14

def rod(ctx, name, prof, sw, n=N):
    """Lathe along X: prof = [(x, r)]."""
    o = hl.lathe(name, [(r, x) for x, r in prof], n=n, axis="x"); me = o.data                                   # an open cone comes out inside out (recalc_face_normals guesses): everything here is seen from outside
    if sum((q.normal.y * q.center.y + q.normal.z * q.center.z) * q.area for q in me.polygons) < 0: me.flip_normals(); me.update(); hl.split_normals(me)
    return paint(ctx, o, sw)

def ferrule(ctx, x, r, sw="m_alu"):
    p = [(x, r * 0.9), (x + 0.0004, r * 1.04)]
    for i in range(3): a = x + 0.002 + i * 0.0036; p += [(a, r * 1.04), (a + 0.0005, r * 0.96), (a + 0.0011, r * 0.96), (a + 0.0016, r * 1.04)]
    return rod(ctx, "ferrule", p + [(x + 0.0132, r * 1.04), (x + 0.0136, r * 0.9)], sw)

def pencil(ctx, L, coat, lead, tip, seed, rubber=True, hexa=True, chew=False):
    """Sharpened with a hand sharpener: the paint ends in scallops where the cone cuts the hexagon."""
    n = 24; a = np.arange(n) * 2 * math.pi / n; R = 0.0037; rh = R * math.cos(math.pi / 6) / np.cos((a % (math.pi / 3)) - math.pi / 6) if hexa else np.full(n, R * 0.97); rh = np.minimum(rh, R * 0.965); k = math.tan(math.radians(9.5)); r = random.Random(seed); blunt = r.uniform(0.00035, 0.0009); rl = 0.0011
    xt = blunt / k; rings = [(np.zeros(n), np.full(n, blunt * 0.55)), (np.full(n, 0.0004), np.full(n, blunt)), (np.full(n, rl / k - xt), np.full(n, rl)), (rh / k - xt, rh)]; xs = [L] if not chew else [L * 0.70] + [L * (0.72 + 0.02 * i) for i in range(14)] + [L]
    for x in xs: q = rh.copy(); q = q * (1 - 0.13 * np.clip(np.random.default_rng(int(x * 1e5)).uniform(-0.6, 1, n), 0, 1)) if chew and L * 0.71 < x < L * 0.985 else q; rings.append((np.full(n, x), q))
    V, F, UV = [], [], []; sw = [tip, tip, "cedar"]
    for x, q in rings: V += [(x[i], q[i] * math.cos(a[i]), q[i] * math.sin(a[i])) for i in range(n)]
    for s in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n; F.append([s * n + i, s * n + j, (s + 1) * n + j, (s + 1) * n + i][::-1]); c = [(i, s), (i + 1, s), (i + 1, s + 1), (i, s + 1)][::-1]
            if s < 3: UV += [cell(sw[s], (p % n) / n * 0.6 + 0.2, 0.3 + 0.4 * (q - s)) for p, q in c]
            elif coat == "pencil": k0 = math.floor((i + 0.5) / n * 3 + 0.08); UV += [cell("pencil", np.clip(1 - (L - V[q * n + p % n][0]) / 0.185, 0, 1), 1 - np.clip(p / n * 3 + 0.08 - k0, 0, 1)) for p, q in c]
            else: UV += [cell(coat, 0.2 + 0.6 * (p % n) / n, 0.1 + 0.8 * V[q * n + p % n][0] / 0.19) for p, q in c]
    F += [list(range(n)), [(len(rings) - 1) * n + i for i in range(n)][::-1]]; UV += [cell(tip, 0.5, 0.5)] * n + [cell(lead if not rubber else coat, 0.5, 0.5) if not rubber else cell("cedar", 0.5, 0.5)] * n
    P = [np_mesh("wood", V, F, UV, ctx.mat("dsk_atlas"), None, 32)]
    if rubber: w = r.uniform(0.35, 1.0); P += [ferrule(ctx, L - 0.0010, R * 0.98), rod(ctx, "rubber", [(L + 0.0124, 0), (L + 0.0124, 0.0033), (L + 0.0128 + 0.0046 * w, 0.0033), (L + 0.0136 + 0.0052 * w, 0.0026), (L + 0.0138 + 0.0052 * w, 0)], "rubber_pink", 14)]
    return P

COL = ["p_blue", "p_red", "p_green", "p_yellow", "p_orange", "p_purple", "p_teal", "p_pink"]

def parts(ctx, kind, n=0, seed=0, cap=True):
    """(list of parts along X starting near x = 0, length, radius of the thickest place)."""
    if kind == "click":
        bank = n % 2; b = "p_offwhite" if bank else "p_black"; barrel = wrap(ctx, rod(ctx, "barrel", [(0.044, 0.0049), (0.0445, 0.0052), (0.080, 0.0054), (0.128, 0.0050), (0.1285, 0.0046)], b), "pen_bank" if bank else "pen_click", "x", 0.046, 0.127, along=True, turns=3.25, start=0.25 - 0.5 / 3.25)
        P = [rod(ctx, "point", [(0, 0), (0.0002, 0.00035), (0.0024, 0.0011), (0.0026, 0.0016), (0.0110, 0.0040), (0.0114, 0.0043)], "m_chrome"), rod(ctx, "grip", [(0.0114, 0.0046), (0.012, 0.0051)] + [(0.016 + i * 0.0035 + q, 0.0053 - 0.0003 * (q > 0.001)) for i in (0, 2, 4, 6) for q in (0, 0.0016)] + [(0.0440, 0.0052), (0.0442, 0.0048)], "rubber_blue" if bank else "rubber_black"), barrel, rod(ctx, "top", [(0.1284, 0.0050), (0.129, 0.0052), (0.1325, 0.0050), (0.133, 0.0027), (0.1405, 0.0026), (0.1412, 0.0020), (0.1413, 0)], "m_chrome")]
        c = hl.sweep("clip", hl.fillet_path([(0.1305, 0, 0.0048), (0.1300, 0, 0.0082), (0.1000, 0, 0.0070), (0.0960, 0, 0.0059), (0.0935, 0, 0.0066)], 0.0012, 3), hl.rounded_rect(0.0040, 0.0008, 0.0003, 1), up=(0, 0, 1)); P.append(paint(ctx, c, "m_chrome")); return P, 0.141, 0.0054
    if kind in ("stick", "gel"):
        c = pick(["p_blue", "p_black", "p_red"], n); gel = kind == "gel"; L = 0.148 if not gel else 0.142; b = "p_clearblue" if not gel else "p_grey"
        P = [rod(ctx, "point", [(0, 0), (0.0002, 0.0004), (0.0022, 0.0010), (0.0024, 0.0013), (0.0100, 0.0021)], "m_brass" if not gel else "m_chrome"), rod(ctx, "nose", [(0.0100, 0.0022), (0.0108, 0.0032), (0.0180, 0.0040)], "p_offwhite" if not gel else c), paint(ctx, hl.sweep("barrel", [(0.018, 0, 0), (L - 0.004, 0, 0)], hl.circle(0.0042, 6 if not gel else 16)), b), rod(ctx, "plug", [(L - 0.004, 0.0036), (L, 0.0036), (L + 0.0002, 0)], c)]
        x0, s = (0.0005, 1) if cap else (L + 0.0215, -1); hood = rod(ctx, "cap", [(0, 0), (0.0002, 0.0026), (0.0020, 0.0046), (0.0560 if gel else 0.0400, 0.0051), (0.0565 if gel else 0.0405, 0.0048)], c); clip = hl.box("clip", (0.034, 0.0024, 0.0013), (0.0205, 0, 0.0064), None, None, 0.0005, 1); paint(ctx, clip, c); hood = join([hood, clip], "cap"); hood.data.transform(hl.Matrix.Translation((-0.0015, 0, 0))); move(hood, (x0 - 0.001 if cap else x0, 0, 0), (0, 0, 0 if cap else 180)); P.append(hood); return P, L if cap else L + 0.021, 0.0052
    if kind == "marker":
        c = pick(COL, n); P = [rod(ctx, "tip", [(0, 0), (0.0005, 0.0012), (0.0060, 0.0024), (0.0062, 0.0031)], c), rod(ctx, "nose", [(0.0062, 0.0032), (0.0130, 0.0052), (0.0190, 0.0060)], "p_white"), rod(ctx, "body", [(0.019, 0.0066), (0.0196, 0.0070), (0.116, 0.0070), (0.1165, 0.0066)], "p_white"), rod(ctx, "band", [(0.030, 0.00706), (0.0302, 0.00708), (0.098, 0.00708), (0.0982, 0.00706)], c), rod(ctx, "end", [(0.1160, 0.0062), (0.1215, 0.0058), (0.1225, 0.0050), (0.1226, 0)], c)]
        hood = rod(ctx, "cap", [(0, 0), (0.0004, 0.0044), (0.0020, 0.0062), (0.0370, 0.0077), (0.0374, 0.0073)], c); move(hood, (-0.013 if cap else 0.1475, 0, 0), (0, 0, 0 if cap else 180)); P.append(hood); return P, 0.123 if cap else 0.148, 0.0077
    if kind == "permanent":
        P = [rod(ctx, "tip", [(0, 0), (0.0002, 0.0005), (0.0040, 0.0011), (0.0044, 0.0017)], "p_black"), rod(ctx, "nose", [(0.0044, 0.0018), (0.0125, 0.0042), (0.020, 0.0046)], "p_grey"), wrap(ctx, rod(ctx, "body", [(0.020, 0.0055), (0.0204, 0.0059), (0.100, 0.0062), (0.118, 0.0056), (0.1185, 0.0052), (0.1186, 0)], "p_offwhite"), "pen_marker", "x", 0.022, 0.117, along=True, turns=3.8, start=0.25 - 0.5 / 3.8)]
        hood = rod(ctx, "cap", [(0, 0), (0.0002, 0.0034), (0.0010, 0.0042), (0.0420, 0.0066), (0.0424, 0.0062)], "p_black"); clip = hl.box("clip", (0.030, 0.0036, 0.0011), (0.0170, 0, 0.0072), None, None, 0.0004, 1); paint(ctx, clip, "p_black"); hood = join([hood, clip], "cap"); move(hood, (-0.0185 if cap else 0.1400, 0, 0), (0, 0, 0 if cap else 180)); P.append(hood); return P, 0.119 if cap else 0.140, 0.0066
    if kind == "highlighter":
        o = rod(ctx, "body", [(0.018, 0.0066), (0.0186, 0.0072), (0.098, 0.0076), (0.106, 0.0066), (0.1066, 0.0058), (0.1067, 0)], "p_yellow"); wrap(ctx, o, "pen_high", "x", 0.022, 0.100, along=True, turns=4.6, start=0.25 - 0.5 / 4.6); P = [o, rod(ctx, "nose", [(0.0050, 0.0026), (0.012, 0.0040), (0.018, 0.0055)], "p_black"), paint(ctx, hl.extrude("tip", [(0, -0.0021), (0.0060, -0.0021), (0.0060, 0.0021), (0.0034, 0.0021)], 0.0034, (0, 0, -0.0017), None, None, 0.0003, 1), "p_yellow")]
        hood = rod(ctx, "cap", [(0, 0), (0.0003, 0.0052), (0.0016, 0.0064), (0.0330, 0.0080), (0.0334, 0.0076)], "p_black"); clip = hl.box("clip", (0.026, 0.0044, 0.0014), (0.0160, 0, 0.0088), None, None, 0.0005, 1); paint(ctx, clip, "p_black"); hood = join([hood, clip], "cap"); move(hood, (-0.0125 if cap else 0.1280, 0, 0), (0, 0, 0 if cap else 180)); P.append(hood)
        for q in P: q.data.transform(hl.Matrix.Diagonal((1, 1.18, 0.88, 1)))
        return P, 0.107 if cap else 0.128, 0.0080
    if kind == "crayon_pencil": L = [0.168, 0.141, 0.176, 0.118, 0.155, 0.132, 0.172, 0.096][n % 8]; c = pick(COL, n); return pencil(ctx, L, c, c, c, seed + n, False, False), L, 0.0037
    L = [0.158, 0.118, 0.076, 0.132][n % 4]; return pencil(ctx, L, "pencil", "graphite", "graphite", seed + n, True, True, n % 4 == 3), L + 0.0185, 0.0038

NAME = {"click": "pen", "stick": "pen", "gel": "pen", "marker": "felt pen", "permanent": "marker", "highlighter": "highlighter", "pencil": "pencil", "crayon_pencil": "colored pencil"}
MASS = {"click": 0.0105, "stick": 0.0058, "gel": 0.011, "marker": 0.012, "permanent": 0.0085, "highlighter": 0.012, "pencil": 0.0050, "crayon_pencil": 0.0048}

def ink(kind, n):
    """What it writes with, where the barrel does not show it. The others take the colour of their cap or lead."""
    c = {"click": ["#1b1b20", "#213f92"], "gel": ["#213f92", "#1b1b20", "#ad2620"]}.get(kind); return {"ink": {"color": pick(c, n), "width": 0.0005}} if c else {}

def loose(ctx, root, kind, n=0, seed=0, cap=True, lying=True):
    """The finished prop below root, axis along X, centred. lying: rests on z = 0, otherwise the axis is z = 0 (for cups)."""
    P, L, R = parts(ctx, kind, n, seed, cap); o = join(P, kind, None); xs = [v.co.x for v in o.data.vertices]; a, b = min(xs), max(xs); turn = random.Random(seed * 5 + n).choice((0, 60, 120, 180, 240, 300) if kind == "pencil" else (100, 118, 242, 260)) if lying else 0; move(o, (-(a + b) / 2, 0, 0), (0, 0, 0)); move(o, (0, 0, 0), (turn, 0, 0)); z = 0.0
    if lying: lo = min(v.co.z for v in o.data.vertices); move(o, (0, 0, -lo)); z = R                          # a clip that touches the table lifts the axis a little, the collider still starts at the table
    o.parent = root; H = (b - a) / 2; q = hl.cyl("col_rod", R, 2 * H - 0.002, (0, 0, z if lying else 0), None, root, 0, 12, axis="x", origin="center"); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; prop(ctx, root, MASS[kind] * (0.6 if "pencil" in kind and L < 0.12 else 1), "wood" if "pencil" in kind else "plastic", NAME[kind], friction=0.4, behavior="use_write", **ink(kind, n)); return root, H, R

def build(ctx, seed=0, kind="click", n=0, cap=True):
    root = ctx.root("pen"); loose(ctx, root, kind, n, seed, cap); return root
