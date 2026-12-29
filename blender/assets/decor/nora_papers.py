"""Paper, a clipboard and a cracker sleeve: what lies round Nora while she knots. One prop each. kind:
sheet (n = games | plan | phonead | swatch | pattern | stickers, see SIZE). hung=False: lies, one corner up, origin = middle of the paper on the support, upper edge to +Y. hung=True: stuck on a wall with washi or masking tape,
    origin = middle of its upper edge on the wall, front -Y, comes off by hand (behaviour gadget_stuck, as small/pinned) |
clipboard (hardboard 165 x 245 with a steel clip; her pattern under it and a bracelet half done, the six loose strings run over the lower edge; origin: base, middle, clip to +Y) |
crackers (a sleeve of Larkfield Butter Rounds, open at +X, five left in it, one lies in front of it and one is bitten; both can be taken; n="alone": without those two, for a support that is not even; origin: base, middle of the sleeve, it lies along X) |
cracker (one cracker, 47 mm across and 5 thick, n = whole | bitten; origin: base, middle)."""
from decor_common import *
META = {"id": "nora_papers", "size": [0.127, 0.10, 0.011], "room": "f2_guest"}
SIZE = {"games": (0.140, 0.110), "plan": (0.127, 0.100), "phonead": (0.060, 0.0805), "swatch": (0.070, 0.101), "pattern": (0.165, 0.1106), "stickers": (0.095, 0.095)}          # metres, sides as in the picture
NAME = {"games": "team schedule", "plan": "list", "phonead": "ad", "swatch": "paint card", "pattern": "bracelet pattern", "stickers": "sticker sheet"}
TAPE = {"games": ((-1, "wa_teal", 0.046), (1, "wa_stripe", 0.040)), "plan": ((0, "wa_grid", 0.052),), "phonead": ((0, "wa_leaf", 0.034),), "swatch": ((0, "wa_stripe", 0.044),), "pattern": ((-1, "wa_grid", 0.038), (1, "wa_grid", 0.047)), "stickers": ((0, "wa_teal", 0.040),)}
ALL = lambda n, c: np.ones(len(n), bool)

def _paper(k, art, w, h, hung):
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 9), np.linspace(0, 1, 9)); r = k.r; side = 1 if r.random() < 0.5 else -1
    if hung: low = np.clip((0.62 - v) / 0.62, 0, 1); y = 0.0011 + 0.0016 * np.sin(math.pi * v) * (0.7 + 0.3 * np.cos(5 * u)) + r.uniform(0.006, 0.012) * low ** 2.1 * (0.75 + 0.5 * side * u); P = np.stack([u * w, -y, (v - 1) * h], 2)
    else: d = np.clip(1 - np.hypot((u - 0.5 * side) * w, (v - (0 if r.random() < 0.6 else 1)) * h) / (0.42 * min(w, h)), 0, 1); P = np.stack([u * w - side * 0.004 * d ** 2, (v - 0.5) * h, 0.0008 + 0.0007 * np.sin(math.pi * v) * np.cos(4 * u + r.uniform(0, 3)) ** 2 + r.uniform(0.006, 0.011) * d ** 1.8], 2)
    o = sheet("paper", P, None, t=0.0003, angle=180); k.chip(o, "white"); return k.art(o, art, "-y" if hung else "z")

def sheet_(ctx, k, root, n, hung):
    w, h = SIZE[n]; P = [_paper(k, n, w, h, hung)]
    if hung:
        for i, (s, wa, L) in enumerate(TAPE[n]):
            L *= k.r.uniform(0.92, 1.10); t = hl.box("tape", (L, 0.0002, 0.0130), (0, 0, 0), None, None, 0); a = 0.13 * i + 0.05 * k.r.random(); k.art(t, wa, sub=(a, 0, a + L / 0.112, 1), faces=ALL); spin(t, (0, s * k.r.uniform(30, 48) + k.r.uniform(-7, 7), 0), (s * (w / 2 - 0.005) + (0 if s else k.r.uniform(-0.008, 0.008)), -0.00165, -0.002 - 0.004 * abs(s))); P.append(t)
        join_at(P, "paper", root); k.cols(root, ((w - 0.004, 0.0014, h - 0.004), (0, -0.0011, -h / 2))); return ctx.hs(root, {"prop": True, "mass": round(max(0.0012, w * h * 0.16), 4), "mat": "paper", "collider": "compound", "name": NAME[n], "behavior": ["gadget_stuck", "use_target"], "hang": [0, 0, 0], "grip": {"rot": [-14, 0, 0], "dist": 0.32, "right": 0.03, "up": -0.04, "upright": True}})
    join_at(P, "paper", root); k.cols(root, ((w - 0.004, h - 0.004, 0.0014), (0, 0, 0.0007))); return k.prop(root, max(0.0012, w * h * 0.16), "paper", NAME[n], "compound")

def clipboard(ctx, k, root, n, hung):
    N = hl.load_asset("decor/nora_things"); w, d, t = 0.165, 0.245, 0.0030; st = k.m("liv_steel"); P = [k.chip(hl.extrude("board", hl.rounded_rect(w, d, 0.009, 4), t, (0, 0, 0), None, None, 0.0006, 1), "copper")]
    P.append(k.chip(hl.box("block", (0.148, 0.206, 0.0010), (0.001, -0.012, t + 0.00055), None, None, 0.0002, 1, rot=(0, 0, -0.6)), "white")); top = t + 0.00105; pic = hl.box("pattern", (0.146, 0.098, 0.0003), (0, 0.026, top + 0.0002), None, None, 0, 1, rot=(0, 0, 1.8)); k.chip(pic, "white"); P.append(k.art(bake(pic), "pattern", "z")); top += 0.0004
    # clip: jaw on the paper, roller of the spring behind it, a lip to press on
    P += [hl.box("jaw", (0.074, 0.018, 0.0014), (0, 0.1000, top + 0.0009), st, None, 0.0005, 1), hl.cyl("roll", 0.0046, 0.074, (-0.037, 0.1110, t + 0.0050), st, None, 0.0006, 14, axis="x"), hl.box("lip", (0.036, 0.020, 0.0012), (0, 0.1235, t + 0.0112), st, None, 0.0005, 1, rot=(24, 0, 0)), hl.box("foot", (0.060, 0.012, 0.0010), (0, 0.1165, t + 0.0006), st, None, 0.0003, 1)]
    cols = N.SETS[0]; z = top + 0.0010; P.append(k.chip(blob("knot", 0.0036, (0.0045, 0.0860, z + 0.0012), 10, (1, 1.2, 0.8)), cols[0])); P.append(N._band(k, [(0.0045, 0.0840, z), (0.0040, 0.0620, z + 0.0004), (0.0010, 0.0310, z)], [(0, 0, 1)] * 3, cols))
    edge = -d / 2
    for i, x in enumerate((-0.061, -0.037, -0.013, 0.012, 0.043, 0.066)):                      # six strings: three colours, two each; they lie on the paper, bend over the edge of the board and end on the table
        q = k.r.uniform(-0.008, 0.008); L = [(0.0010 + (i - 2.5) * 0.0015, 0.0325, z), (x * 0.30, -0.010, top + 0.0007), (x * 0.66 + q, -0.066, top + 0.0007), (x, edge + 0.004, t + 0.0010), (x + 0.3 * q, edge - 0.0040, t * 0.6), (x + q, edge - 0.0120, 0.0009), (x + 2 * q, edge - 0.0220 - 0.0035 * ((i * 2) % 5), 0.0009)]; P.append(k.chip(hl.tube("string", hl.catmull(L, 3), 0.0007, n=4), cols[i % 3]))
    join_at([bake(p) for p in P], "clipboard_body", root); k.cols(root, ((w, d, 0.0046), (0, 0, 0.0023)), ((0.074, 0.030, 0.013), (0, 0.1130, 0.0065))); return k.prop(root, 0.21, "wood", "clipboard", "compound")

def _cracker(k, z=0.0, bite=False):
    """Butter cracker, 47 mm across, scalloped edge, seven holes. Flat on z = 0."""
    n = 40; R = 0.0236; f = [2 * math.pi * i / n for i in range(n)]; p = [((R + 0.0006 * math.cos(20 * a)) * math.cos(a), (R + 0.0006 * math.cos(20 * a)) * math.sin(a)) for a in f]
    if bite: p = _hollow((0.021, 0.008), 0.0165, R)
    o = bake(hl.extrude("cracker", p, 0.0052, (0, 0, z), None, None, 0.0010, 1)); k.chip(o, "sand"); k.chip(o, "kraft", lambda m, c: np.abs(m[:, 2]) < 0.75); H = [(0.0, 0.0)] + [(0.0125 * math.cos(1.0472 * i + 0.3), 0.0125 * math.sin(1.0472 * i + 0.3)) for i in range(6)]
    return [o] + [k.chip(bake(hl.cyl("hole", 0.0010, 0.0002, (x, y, z + 0.0051), None, None, 0, 6)), "walnut") for x, y in H if not bite or math.dist((x, y), (0.021, 0.008)) > 0.0185]

def _hollow(c, rb, R):
    """Outline of the round cracker without the bite: the part of the rim that is left, then three small arcs of teeth back to its start."""
    n = 60; rim = [(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n)) for i in range(n)]; out = [math.dist(q, c) > rb for q in rim]; i0 = next(i for i in range(n) if out[i] and not out[i - 1]); keep = []
    i = i0
    while out[i % n] and len(keep) < n: a = 2 * math.pi * (i % n) / n; r = R + 0.0006 * math.cos(20 * a); keep.append((r * math.cos(a), r * math.sin(a))); i += 1
    a1, a0 = (math.atan2(q[1] - c[1], q[0] - c[0]) for q in (keep[-1], keep[0])); far = math.atan2(-c[1], -c[0])          # the arc goes through the side of the bite that looks to the middle of the cracker
    turn = lambda a: (a - far + math.pi) % (2 * math.pi) - math.pi; s1, s0 = turn(a1), turn(a0); m = 13; arc = []
    for j in range(1, m): t = j / m; a = far + s1 + (s0 - s1) * t; r = rb - 0.0016 * (1 - abs(math.sin(3 * math.pi * t))); arc.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return keep + arc

def crackers(ctx, k, root, n, hung):
    R = 0.0262; x0 = -0.082; prof = [(0.0020, 0.0), (0.0170, 0.0014), (R - 0.0012, 0.0070), (R, 0.0140), (R, 0.0500), (R - 0.0004, 0.0860), (R, 0.1120), (R - 0.0016, 0.1220), (R + 0.0014, 0.1340), (R - 0.0010, 0.1480), (R + 0.0010, 0.1600)]; o = bake(hl.lathe("sleeve", prof + [(r - 0.0006, x) for r, x in prof[::-1]], (x0, 0, 0), None, None, 36, axis="x")); c = coords(o); a = np.arctan2(c[:, 2], c[:, 1]); m = np.clip((c[:, 0] - x0 - 0.100) / 0.060, 0, 1)          # waxed paper: smooth where the crackers are, crumpled at the open end
    rr = 1 + m * (0.10 * np.sin(5 * a + 1.0) + 0.07 * np.sin(9 * a + 40 * c[:, 0])) - 0.16 * m * np.clip(np.sin(a), 0, 1); c[:, 1] *= rr; c[:, 2] *= rr; flat = -R + 0.0014; c[:, 2] = np.maximum(c[:, 2], flat); c[:, 2] -= flat; set_coords(o, c); k.chip(o, "milk"); k.art(o, "crackers", "z", rect=(-0.062, 0.030, -R + 0.0014, R - 0.0014), faces=lambda nn, cc: (nn[:, 2] > 0.15) & (cc[:, 0] < 0.030) & (cc[:, 0] > -0.062)); P = [o]
    for i in range(5):                                             # they lean a little against each other
        for q in _cracker(k)[:1 if i < 4 else 9]: P.append(spin(q, (0, 90 - 3.0 * (i % 3), 0), (-0.0060 + 0.0066 * i, 0.0004 * (i % 2), R - 0.0016)))
    join_at(P, "sleeve_body", root); k.cols(root, ((0.120, 2 * R * 0.92, 2 * R * 0.72), (-0.020, 0, R * 0.72 + 0.0002)), ((0.036, 2 * R * 0.80, 0.030), (0.058, 0, 0.0152)))          # the second one: the empty end, it gives way under a finger, so it is lower
    if n != "alone": k.child(root, _cracker(k), "cracker_1", 0.0034, "food_hard", (0.114, 0.021, 0), (0, 0, 40), "cracker"); k.child(root, _cracker(k, bite=True), "cracker_bitten", 0.0025, "food_hard", (0.128, -0.039, 0), (0, 0, 205), "bitten cracker")
    return k.prop(root, 0.052, "paper", "crackers", "compound")

def cracker(ctx, k, root, n, hung):
    b = n == "bitten"; join_at(_cracker(k, bite=b), "cracker_body", root); return k.prop(root, 0.0025 if b else 0.0034, "food_hard", "bitten cracker" if b else "cracker")

KINDS = {"sheet": sheet_, "clipboard": clipboard, "crackers": crackers, "cracker": cracker}
def build(ctx, seed=0, kind="sheet", n="plan", hung=False): return KINDS[kind](ctx, K(ctx, seed), ctx.root("nora_" + kind), n, hung)
