"""Upright piano, 122 cm, walnut satin with brass hardware: 88 keys (52 white, 36 black) that are separate press joints, folding fallboard with a music desk,
folding top lid, iron plate with tuning pins and strings, 88 hammers, three pedals, switch of the self-playing system under the key bed.
Origin: floor, centre of the footprint (1.48 x 0.61); front faces -Y, back at y = +0.305. Behaviour: app/src/behaviors/piano.js
Params: fall = how far the fallboard is open in the file (0 closed, 1 fully open; the joint limits move along), finish = "walnut" | "ebony".
Keys carry hs.note (MIDI) and hs.lever (metres from the front edge to the balance pin): the joint moves the front edge down, the behaviour adds the turn about the balance pin.
Hammers: part "hammer", note, stroke (degrees to the string). Fixed numbers: white key tops z 0.726, key fronts y -0.262, lid top z 1.207."""
import math, random
from mathutils import Matrix, Vector
import hl
from study_common import B, RAD, arc, bead, block, join_at, knuckles, lettering, merged, np_mesh, rod, side_panel, slotted
import lean
META = {"id": "piano", "size": [1.50, 0.61, 1.21], "room": "f1_study"}
HW, T_END, T_ARM = 0.740, 0.032, 0.036
Z_KEY, Y_KEY, DIP, LEVER = 0.726, -0.262, 0.0098, 0.215
WP = 0.0235; KEYS_W = 52 * WP
SHARP = {1: (0, -0.00235), 3: (1, 0.00235), 6: (3, -0.00336), 8: (4, 0.0), 10: (5, 0.00336)}      # pitch class: white key on its left (within the octave), offset of its middle from the gap
WHITE = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
NAMES = ["C", "C sharp", "D", "D sharp", "E", "F", "F sharp", "G", "G sharp", "A", "A sharp", "B"]
HALF = 0.0066                                                                                     # half a black key plus the gap
FALL = 102.0; LID = 98.0
KEY_END = 0.192                                                                                   # the tops of the keys run on under the name rail; nobody sees bare key wood

def woods(ctx, finish):
    """Every part has its own cut: (posts and ends, rails and slips a shade darker, lid and arms a shade lighter, figured leaf for the panels)."""
    return [ctx.mat(m) for m in (("study_walnut", "study_walnut_dark", "study_walnut_light", "study_veneer") if finish == "walnut" else ("study_ebony",) * 4)]

def _panel(P, nm, x0, x1, z0, z1, yf, m, W, leaves=4, seed=0, trim=None):
    """Framed panel: two stiles with upright grain, two rails with level grain, and between them, 3 mm deeper, a book-matched field of figured veneer: every leaf is the mirror image of its neighbour."""
    st, ra, _, ve = W; t = 0.018
    for k, (a, b) in enumerate(((x0, x0 + m), (x1 - m, x1))): B(P, nm + "_stile", (a, yf, z0), (b, yf + t, z1), st, 0.0016, 2, "z", seed + k)
    for k, (a, b) in enumerate(((z0, z0 + m), (z1 - m, z1))): B(P, nm + "_rail", (x0 + m + 0.0002, yf + 0.0002, a), (x1 - m - 0.0002, yf + t, b), ra, 0.0014, 2, "x", seed + 3 + k)
    a, b, c, d = x0 + m - 0.004, x1 - m + 0.004, z0 + m - 0.004, z1 - m + 0.004; V, F, U = [], [], []; w = (b - a) / leaves; h = min(1.0, (d - c) / 0.46); v0 = (1 - h) * (0.3 if seed % 2 else 0.8); e = min(0.5, w / 0.36 / 2)
    for i in range(leaves):
        for y, back in ((yf + 0.0030, 0), (yf + 0.0110, 1)):
            o = len(V); V += [(a + i * w, y, c), (a + (i + 1) * w, y, c), (a + (i + 1) * w, y, d), (a + i * w, y, d)]; q = [(0.5 - e, v0), (0.5 + e, v0), (0.5 + e, v0 + h), (0.5 - e, v0 + h)]; q = q if i % 2 else [(1 - u, v) for u, v in q]; o4 = (0, 1, 2, 3) if not back else (3, 2, 1, 0); F.append(tuple(o + k for k in o4)); U += [q[k] for k in o4]
    P.append(np_mesh(nm, V, F, U, ve, None, angle=20)); bead(P, nm + "_bead", x0 + m, x1 - m, z0 + m, z1 - m, yf + 0.0026, trim or ra, [(-0.0104, 0), (-0.0098, 0.0014), (-0.0074, 0.0020), (-0.0058, 0.0040), (-0.0036, 0.0050), (-0.0012, 0.0046), (0.0004, 0.0034), (0.0004, 0)])

def white_x(note):
    """Middle of a white key."""
    o, p = divmod(note, 12); i = o * 7 + WHITE[p] - (21 // 12 * 7 + 5); return -KEYS_W / 2 + WP * (i + 0.5)

def black_x(note):
    o, p = divmod(note, 12); w, d = SHARP[p]; i = o * 7 + w - (21 // 12 * 7 + 5); return -KEYS_W / 2 + WP * (i + 1) + d

def _white(ctx, cl, cr, tint=0):
    """White key, origin at the middle of its front upper edge. cl, cr: x of the cut edges of the narrow part (None = no black key on that side)."""
    w = WP - 0.0011; m = ctx.mat(("study_key_white", "study_key_white_b", "study_key_white_c")[tint]); h = w / 2; l = -h if cl is None else cl; r = h if cr is None else cr; f = 0.0505; e = KEY_END
    out = [(-h, 0), (h, 0), (h, f)] + ([(r, f)] if r < h - 1e-4 else []) + [(r, e), (l, e)] + ([(l, f)] if l > -h + 1e-4 else []) + [(-h, f)]; P = []
    top = hl.extrude("key_top", out, 0.0024, (0, 0, -0.0024), m, None, 0.0007, 2); P.append(top)
    P.append(hl.box("key_front", (w - 0.0010, 0.0018, 0.0195), (0, 0.0021, -0.0120), m, None, 0.0004, 1)); wood = ctx.mat("study_spruce"); c = (l + r) / 2
    P.append(hl.box("key_head", (w - 0.0014, f - 0.004, 0.0205), (0, 0.003 + (f - 0.004) / 2, -0.01265), wood, None, 0.0004, 1, grain="y", seed=5)); P.append(hl.box("key_stick", (min(r - l, 0.0135) - 0.0010, 0.310, 0.0205), (c, 0.050 + 0.155, -0.01265), wood, None, 0.0004, 1, grain="y", seed=7))
    return join_at(P, "key")

def _black(ctx):
    """Black key, origin at the middle of its front edge at the height of the white tops."""
    b, t = 0.0054, 0.00465; q = lambda w, y0, y1, z: [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]
    k = block("key", q(b, 0, KEY_END - 0.050, -0.0045), q(t, 0.0064, KEY_END - 0.0505, 0.0118), ctx.mat("study_key_black"), bev=0.0015, segs=3, grain="y")
    return join_at([k, hl.box("stick", (0.0100, 0.300, 0.017), (0, 0.155, -0.0140), ctx.mat("study_spruce"), None, 0.0004, 1, grain="y", seed=9)], "key")

def _keys(ctx, root):
    protos = {}; n = 0; rnd = random.Random(88)
    for note in range(21, 109):
        p = note % 12; black = p in SHARP
        if black: key = "black"; x, y = black_x(note), Y_KEY + 0.0500; lever = LEVER - 0.050; dip = 0.0096
        else:
            x, y = white_x(note), Y_KEY; lever, dip = LEVER, DIP; left = SHARP.get((p - 1) % 12) if note > 21 else None; right = SHARP.get((p + 1) % 12) if note < 108 else None
            cl = None if left is None else round(-WP / 2 + left[1] + HALF, 5); cr = None if right is None else round(WP / 2 + right[1] - HALF, 5); key = (cl, cr, rnd.choice((0, 0, 1, 2)))
        if key not in protos: k = protos[key] = _black(ctx) if black else _white(ctx, *key); k.parent = root; new = True
        else: k = hl.copy(protos[key], parent=root); [hl.delete(c) for c in list(k.children)]; new = False
        k.name = f"key_{note}"; k.location = (x + rnd.uniform(-0.0001, 0.0001), y + rnd.uniform(-0.0002, 0.0002), Z_KEY + rnd.uniform(-0.0002, 0.0002)); n += 1; name = f"{NAMES[p]} {note // 12 - 1}"
        ctx.hs(k, {"joint": "press", "axis": "-z", "depth": dip, "name": name, "part": "key", "feel": "generic", "note": note, "lever": round(lever, 4)})
        if black: ctx.col(k, (0.0100, 0.094, 0.0200), (0, 0.047, 0.0010))
        else:
            ctx.col(k, (WP - 0.0011, 0.0505, 0.022), (0, 0.02525, -0.011)); a, b = (-WP / 2 if key[0] is None else key[0]), (WP / 2 if key[1] is None else key[1]); ctx.col(k, (b - a, 0.100, 0.022), ((a + b) / 2, 0.1005, -0.011))
        del new
    return n

def _case(ctx, root, W, trim):
    P = []; wood, dk, lt, ve = W; br = ctx.mat("study_brass"); dull = ctx.mat("study_brass_dull"); sat = ctx.mat("study_brass_satin"); rnd = random.Random(4); hi = HW - T_END; ai = HW - T_ARM; s1 = 11
    # ends, one board each, with the grain upright; the back edge is flush with the posts
    for s in (-1, 1):
        x0 = s * HW - (T_END if s > 0 else 0); side_panel(P, "end", [(-0.060, 0.0385), (0.300, 0.0385), (0.300, 1.185), (-0.060, 1.185)], x0, T_END, wood, 0.0022, 3, "z", s1 + s)
        # arm: straight front, soft upper corner, hollow curve up to the case
        a0 = s * HW - (T_ARM if s > 0 else 0); pts = [(-0.290, 0.6555), (-0.0585, 0.6555), (-0.0585, 0.862)] + [(y, z) for y, z in arc(-0.142, 0.862, 0.0835, 0, -90, 9)][1:] + [(y, z) for y, z in arc(-0.268, 0.7565, 0.022, 90, 180, 6)]
        side_panel(P, "arm", pts, a0, T_ARM, lt, 0.0035, 3, "y", s1 + 4 + s)
        # key block between arm and the last key
        k0, k1 = (KEYS_W / 2 + 0.0016, ai - 0.0008) if s > 0 else (-ai + 0.0008, -KEYS_W / 2 - 0.0016); B(P, "key_block", (k0, Y_KEY - 0.003, 0.656), (k1, -0.0970, 0.7425), dk, 0.0030, 3, "x", s1 + 9 + s)
        # toe block, tapered leg with a bracket, front castor
        lx = s * (HW - 0.034); B(P, "toe", (lx - 0.034, -0.288, 0.0385), (lx + 0.034, -0.0585, 0.142), wood, 0.0035, 3, "y", s1 + 13 + s)
        q = lambda w, y, z: [(lx - w, y - w, z), (lx + w, y - w, z), (lx + w, y + w, z), (lx - w, y + w, z)]; P.append(block("leg", q(0.0215, -0.236, 0.1415), q(0.0300, -0.236, 0.560), wood, bev=0.0030, segs=3, seed=s1 + 17 + s, grain="z"))
        P.append(block("leg_foot", q(0.0265, -0.236, 0.1415), q(0.0240, -0.236, 0.158), wood, bev=0.0020, segs=2, seed=s1 + 18 + s)); P.append(block("leg_neck", q(0.0325, -0.236, 0.548), q(0.0325, -0.236, 0.562), wood, bev=0.0035, segs=3, seed=s1 + 19 + s))
        side_panel(P, "bracket", [(-0.278, 0.6060), (-0.278, 0.590)] + [(y, z) for y, z in arc(-0.278, 0.560, 0.030, 90, 12, 5)] + [(-0.236, 0.5615), (-0.2205, 0.5615)] + [(y, z) for y, z in arc(-0.144, 0.5455, 0.0765, 168, 90, 7)] + [(-0.060, 0.622), (-0.060, 0.6060 + 0.0165)], lx - 0.024, 0.048, wood, 0.0025, 2, "y", s1 + 21 + s)
        # double castors, half hidden by the blocks: screwed plate, horn, axle, two dull brass wheels
        for cx, cy in ((lx, -0.250), (lx, 0.235)):
            z = 0.0175; B(P, "castor_plate", (cx - 0.019, cy - 0.017, 0.0368), (cx + 0.019, cy + 0.021, 0.0390), dull, 0.0006, 1); P.append(block("horn", [(cx - 0.0024, cy - 0.0050, 0.0120), (cx + 0.0024, cy - 0.0050, 0.0120), (cx + 0.0024, cy + 0.0060, 0.0120), (cx - 0.0024, cy + 0.0060, 0.0120)], [(cx - 0.0062, cy - 0.0090, 0.0372), (cx + 0.0062, cy - 0.0090, 0.0372), (cx + 0.0062, cy + 0.0150, 0.0372), (cx - 0.0062, cy + 0.0150, 0.0372)], dull, bev=0.0010, segs=2))
            for q2 in (-1, 1): P.append(hl.lathe("castor", [(0.0, -0.0040), (0.0085, -0.0042), (0.0150, -0.0060), (0.0175, -0.0034), (0.0175, 0.0034), (0.0150, 0.0060), (0.0085, 0.0042), (0, 0.0040)], (cx + q2 * 0.0092, cy, z), dull, None, 18, rot=(0, 90, 0)))
            rod(P, (cx - 0.0165, cy, z), (cx + 0.0165, cy, z), 0.0030, sat, 10); P.append(slotted("castor_screws", [((cx + a, cy + b, 0.0369), (0, 0, -1), rnd.uniform(0, 180)) for a in (-0.0135, 0.0135) for b in (-0.0125, 0.0165)], 0.0027, 0.0009, sat))
    # key bed with a rounded nose, key slip with the lock, kick rail, bottom board
    nose = [(0.092, 0.6555), (-0.2790, 0.6555)] + [(y, z) for y, z in arc(-0.2790, 0.6435, 0.012, 90, 180, 4)][1:] + [(y, z) for y, z in arc(-0.2760, 0.6210, 0.015, 180, 270, 4)] + [(0.092, 0.6060)]
    P.append(hl.extrude("key_bed", nose[::-1], 2 * hi - 0.0004, (-hi + 0.0002, 0, 0), dk, None, 0.0006, 1, plane="yz", grain="x", seed=31)); B(P, "nose_l", (-HW, -0.2895, 0.6065), (-hi - 0.001, -0.0585, 0.6552), wood, 0.0030, 3, "y", 32); B(P, "nose_r", (hi + 0.001, -0.2895, 0.6065), (HW, -0.0585, 0.6552), wood, 0.0030, 3, "y", 33)
    B(P, "key_slip", (-ai + 0.0006, -0.2865, 0.6562), (ai - 0.0006, -0.2680, 0.7060), dk, 0.0022, 3, "x", 34)
    P.append(hl.extrude("lock_plate", hl.rounded_rect(0.0110, 0.0240, 0.0054, 5), 0.0012, (0, -0.2864, 0.6810), br, None, 0.0003, 1, plane="xz")); dark = ctx.mat("study_felt_black"); P.append(hl.cyl("keyhole", 0.0021, 0.0002, (0, -0.28755, 0.6830), dark, None, 0, 14, axis="y")); B(P, "keyhole2", (-0.0009, -0.28770, 0.6752), (0.0009, -0.28740, 0.6830), dark, 0)
    kz = 0.0892; hole = lambda w, h, r, x: [(a + x, b + kz) for a, b in hl.rounded_rect(w, h, r, 4)]; kx = hi - 0.0004; P.append(hl.extrude("kick", [(-kx, 0.0660), (kx, 0.0660), (kx, 0.1560), (-kx, 0.1560)], 0.0190, (0, -0.0330, 0), dk, None, 0.0014, 2, plane="xz", holes=[hole(0.0325, 0.0360, 0.0090, i * 0.082) for i in (-1, 0, 1)], grain="x", seed=35)); B(P, "bottom", (-hi, -0.050, 0.0500), (hi, 0.296, 0.0680), wood, 0.0010, 1, "x", 36)
    # the slots of the pedals: real holes lined with 2.5 mm of red felt; black cloth behind them
    for i in (-1, 0, 1): x = i * 0.082; P.append(hl.extrude("slot_felt", hole(0.0327, 0.0362, 0.0091, x), 0.0180, (0, -0.0336, 0), ctx.mat("study_felt_red"), None, 0.0006, 1, plane="xz", holes=[hole(0.0275, 0.0310, 0.0070, x)]))
    B(P, "slot_back", (-0.130, 0.0160, 0.0684), (0.130, 0.0180, 0.1560), dark, 0)
    # lower and upper panel: veneered boards in the frame, each with a fine bead
    for nm, z0, z1, sd in (("lower_panel", 0.1585, 0.6045, 41), ("upper_panel", 0.8040, 1.1830, 52)): _panel(P, nm, -hi + 0.0012, hi - 0.0012, z0, z1, -0.0440 if nm == "lower_panel" else -0.0480, 0.054, W, 4, sd, dk)
    B(P, "name_rail", (-hi + 0.0010, -0.0960, 0.7412), (hi - 0.0010, -0.0780, 0.8030), dk, 0.0012, 1, "x", 44); B(P, "rail_cap", (-hi + 0.0010, -0.0800, 0.7950), (hi - 0.0010, -0.0310, 0.8032), dk, 0.0010, 1, "x", 45)
    # name felt: a thin red line above the keys, 2 mm of it show, with the frayed lower edge of cut cloth
    V, F, U = [], [], []; n = 52; x0, x1 = -KEYS_W / 2 - 0.004, KEYS_W / 2 + 0.004
    for i in range(n + 1): x = x0 + (x1 - x0) * i / n; e = 0.7394 + 0.00028 * math.sin(i * 0.21) * math.sin(i * 0.037) + rnd.uniform(-0.00022, 0.00026); o = -0.09685 + rnd.uniform(-0.00012, 0.00012); V += [(x, o + 0.0003, 0.7416), (x, o, 0.7407), (x, o + rnd.uniform(-0.0001, 0.0002), e), (x, -0.0800, e + 0.0002)]
    for i in range(n):
        for t in range(3): f = (i * 4 + t + 1, i * 4 + t + 5, i * 4 + t + 4, i * 4 + t); F.append(f); U += [(V[j][0], (0, 0.0009, 0.0021, 0.019)[j % 4]) for j in f]
    P.append(np_mesh("name_felt", V, F, U, ctx.mat("study_felt_red"), None, angle=60))
    # fixed rear half of the lid, back: soundboard and posts
    B(P, "lid_back", (-0.756, 0.1312, 1.1852), (0.756, 0.3050, 1.2070), lt, 0.0030, 3, "x", 46); B(P, "lid_hinge_b", (-0.748, 0.1306, 1.1872), (0.748, 0.1318, 1.2066), sat, 0.0002, 1); P.append(slotted("lid_screws_b", [((-0.72 + 1.44 * i / 11, 0.1306, 1.1950), (0, -1, 0), rnd.uniform(0, 180)) for i in range(12)], 0.0036, 0.0003, ctx.mat("study_steel"))); sp = ctx.mat("study_spruce"); B(P, "soundboard", (-hi, 0.200, 0.080), (hi, 0.208, 1.150), sp, 0.0005, 1, "z", 47)
    for x in (-0.66, -0.33, 0.0, 0.33, 0.66): B(P, "post", (x - 0.032, 0.209, 0.070), (x + 0.032, 0.290, 1.120), sp, 0.003, 1, "z", 48)
    B(P, "back_top", (-hi, 0.205, 1.080), (hi, 0.292, 1.1848), sp, 0.002, 1, "x", 49); B(P, "back_low", (-hi, 0.205, 0.068), (hi, 0.292, 0.150), sp, 0.002, 1, "x", 50)
    join_at(P, "case", root)
    W = [((2 * HW, 0.360, 1.135), (0, 0.120, 0.617)), ((2 * HW, 0.230, 0.050), (0, -0.175, 0.631)), ((2 * HW, 0.019, 0.050), (0, -0.2775, 0.681)), ((1.512, 0.175, 0.022), (0, 0.2175, 1.196))]
    for s in (-1, 1): W += [((T_ARM, 0.230, 0.120), (s * (HW - T_ARM / 2), -0.175, 0.7175)), ((0.088, 0.165, 0.088), (s * 0.6585, -0.182, 0.699)), ((0.068, 0.230, 0.095), (s * (HW - 0.034), -0.173, 0.0945)), ((0.058, 0.060, 0.46), (s * (HW - 0.034), -0.236, 0.372)), ((0.040, 0.12, 0.045), (s * (HW - 0.034), -0.20, 0.0225))]
    for size, at in W: ctx.col(root, size, at)

def _fallboard(ctx, root, W, fall):
    """Pivot: the hinge behind the keys. Modelled closed (local -Y = towards the player), then opened."""
    P = []; wood, dk, lt, _ = W; br = ctx.mat("study_brass"); sat = ctx.mat("study_brass_satin"); gi = ctx.mat("study_gilt"); w = HW - T_ARM - 0.0015; rnd = random.Random(17); dark = ctx.mat("study_felt_black")
    prof = [(-0.0040, -0.0140), (0.0045, -0.0140), (0.0045, 0.0030), (0.0020, 0.0055), (-0.1760, 0.0040)] + [(y, z) for y, z in arc(-0.1790, -0.0075, 0.0115, 90, 172, 6)][1:] + [(-0.1905, -0.0560)] + [(y, z) for y, z in arc(-0.1855, -0.0560, 0.0050, 180, 360, 4)][1:] + [(-0.1770, -0.0260)] + [(y, z) for y, z in arc(-0.1690, -0.0220, 0.0080, 180, 90, 4)][1:]
    prof += [(-0.0186, -0.0140), (-0.0186, -0.0100), (-0.0150, -0.0100), (-0.0150, -0.0140)]          # the joint of the two boards, under the barrel of the hinge
    P.append(hl.extrude("leaf", prof[::-1], 2 * w, (-w, 0, 0), wood, None, 0.0007, 2, plane="yz", grain="x", seed=61))
    # continuous hinge along the rear edge: two leaves let into the wood, a barrel of 50 knuckles between them, flush steel screws turned as they came
    for a, b in ((-0.0148, -0.0022), (-0.0314, -0.0188)): B(P, "hinge_leaf", (-w + 0.004, a, -0.0143), (w - 0.004, b, -0.0135), sat, 0.0002, 1, "x")
    knuckles(P, "hinge_barrel", -w + 0.004, w - 0.004, -0.0168, -0.0144, 0.0028, sat, dark)
    P.append(slotted("hinge_screws", [((-w + 0.030 + (i + 0.5 * k) * (2 * w - 0.06) / 17.5, (-0.0084, -0.0252)[k] + rnd.uniform(-0.0003, 0.0003), -0.0143), (0, 0, -1), rnd.uniform(0, 180)) for i in range(18) for k in (0, 1)], 0.0032, 0.00025, ctx.mat("study_steel"), 0.15))
    P.append(hl.extrude("strike", hl.rounded_rect(0.034, 0.0085, 0.004, 4), 0.0010, (0, -0.1815, -0.0621), sat, None, 0.0003, 1))
    for s in (-1, 1): x = s * 0.22; B(P, "dh_b", (x - 0.018, -0.1050, -0.0142), (x + 0.018, -0.0918, -0.0127), sat, 0.0003, 1); P.append(slotted("dh_screws_b", [((x + a, -0.0992, -0.0142), (0, 0, -1), rnd.uniform(0, 180)) for a in (-0.0105, 0.0105)], 0.0027, 0.00025, ctx.mat("study_steel"), 0.15))
    n = lettering("name", "Hale & Linden", 0.0205, gi, (0, 0, 0), "palatino", 0.0004, (0, 0, 0)); m = lettering("place", "Boston", 0.0085, gi, (0, -0.0175, 0), "palatino_i", 0.0004, (0, 0, 0)); L = join_at([n, m], "gilt"); hl.update()
    # letters read upright when the board stands open: up = away from the hinge
    L.data.transform(Matrix.Translation((0, -0.0640, -0.01405)) @ Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1)))); L.data.update(); P.append(L)
    f = join_at(P, "fallboard", root, (0, -0.1000, 0.7720)); ang = FALL * fall; f.rotation_euler = (RAD(-ang), 0, 0)
    ctx.hs(f, {"joint": "hinge", "axis": "-x", "min": round(-ang, 3), "max": round(FALL - ang, 3), "name": "fallboard", "part": "fallboard", "feel": "cabinet_soft", "mass": 5.5})
    ctx.col(f, (2 * w, 0.190, 0.018), (0, -0.093, -0.005)); ctx.col(f, (2 * w, 0.013, 0.050), (0, -0.184, -0.036))
    # music desk: a long flap on the inside, folds flat when the board closes
    q = []; dw = 0.330; out = [(-dw, 0.0), (dw, 0.0), (dw, -0.042), (dw - 0.045, -0.075), (-dw + 0.045, -0.075), (-dw, -0.042)]
    q.append(hl.extrude("desk", out[::-1], 0.0095, (0, 0, -0.0095), lt, None, 0.0022, 3, grain="x", seed=63)); q.append(hl.box("lip", (2 * dw - 0.100, 0.0055, 0.0060), (0, -0.0705, 0.0022), wood, None, 0.0018, 2, grain="x", seed=64))
    # its two hinges: a leaf of 1.5 mm let into the desk, one let into the board, a barrel of 5 mm in three knuckles, two screws in each leaf
    for s in (-1, 1):
        x = s * 0.22; B(q, "dh", (x - 0.018, -0.0150, -0.0013), (x + 0.018, -0.0018, 0.0002), sat, 0.0003, 1); knuckles(q, "dh_barrel", x - 0.018, x + 0.018, 0.0, 0.0, 0.0025, sat, dark, 0.012, 0.0003, 12); q.append(slotted("dh_screws", [((x + a, -0.0092, 0.0002), (0, 0, 1), rnd.uniform(0, 180)) for a in (-0.0105, 0.0105)], 0.0027, 0.00025, ctx.mat("study_steel"), 0.15))
    up = 90.0 * fall; d = join_at(q, "music_desk", f, (0, -0.0900, -0.0140)); d.rotation_euler = (RAD(up), 0, 0)
    ctx.hs(d, {"joint": "hinge", "axis": "x", "min": round(-up, 3), "max": round(90 - up, 3), "name": "music desk", "part": "desk", "feel": "cabinet_soft", "mass": 0.35, "soft": False}); ctx.col(d, (2 * dw - 0.03, 0.072, 0.0095), (0, -0.0375, -0.0048)); ctx.col(d, (2 * dw - 0.10, 0.0055, 0.0070), (0, -0.0705, 0.0020))

def _lid(ctx, root, W):
    P = []; sat = ctx.mat("study_brass_satin"); y0, y1, zt = -0.0760, 0.1296, 1.2070; rnd = random.Random(23); B(P, "leaf", (-0.756, y0 - y1, -0.0218), (0.756, -0.0004, 0.0), W[2], 0.0030, 3, "x", 46)
    # one hinge over the whole length: leaves on the two edges, the barrel on top of the joint
    B(P, "lid_hinge", (-0.748, -0.0012, -0.0198), (0.748, 0.0002, -0.0004), sat, 0.0002, 1, "x"); knuckles(P, "lid_barrel", -0.748, 0.748, 0.0004, 0.0006, 0.0027, sat, ctx.mat("study_felt_black"), 0.0302, 0.0004, 10); P.append(slotted("lid_screws", [((-0.72 + 1.44 * i / 11, 0.0002, -0.0120), (0, 1, 0), rnd.uniform(0, 180)) for i in range(12)], 0.0036, 0.0003, ctx.mat("study_steel")))
    l = join_at(P, "top_lid", root, (0, y1, zt)); ctx.hs(l, {"joint": "hinge", "axis": "-x", "min": 0, "max": LID, "name": "piano lid", "part": "lid", "feel": "lid", "mass": 4.2}); ctx.col(l, (1.512, y1 - y0, 0.0218), (0, (y0 - y1) / 2, -0.0109))

def _harp(ctx, root):
    """Iron plate, pins, strings, dampers and rails: what shows when the lid is open."""
    pl = ctx.mat("study_plate"); st = ctx.mat("study_steel"); nk = ctx.mat("study_nickel"); rnd = random.Random(230); P = []; hi = HW - T_END - 0.004; yp = 0.168
    B(P, "plate", (-hi, yp, 0.080), (hi, yp + 0.010, 1.162), pl, 0.002, 1); B(P, "plate_top", (-hi, 0.118, 1.128), (hi, yp + 0.012, 1.164), pl, 0.006, 3)
    for x in (-hi + 0.014, -0.243, 0.196, hi - 0.014): B(P, "strut", (x - 0.012, 0.108, 0.55), (x + 0.012, yp + 0.004, 1.140), pl, 0.006, 3)
    B(P, "bar", (-hi, 0.136, 1.046), (-0.240, yp + 0.002, 1.062), pl, 0.004, 2)
    # nickel pressure bar with its screws: the strings run under it on their way to the pins
    for a, b, n in ((-0.225, hi - 0.03, 14), (-0.612, -0.252, 6)):
        P.append(hl.extrude("pressure_bar", [(0.1450, 1.0300)] + [(y, z) for y, z in arc(0.1400, 1.0365, 0.0066, 262, 98, 6)] + [(0.1450, 1.0430)], b - a, (a, 0, 0), nk, None, 0.0004, 1, plane="yz", grain="x", seed=3)); P.append(slotted("bar_screws", [((a + 0.014 + (b - a - 0.028) * i / (n - 1), 0.1336, 1.0365), (0, -1, 0), rnd.uniform(0, 180)) for i in range(n)], 0.0050, 0.0022, nk, 0.14, 12, 0.0006))
    # bolts of 20 mm in the top flange, the name cast into it and the serial number in black
    P.append(slotted("plate_bolts", [((x, 0.1440, 1.1639), (0, 0, 1), rnd.uniform(0, 180)) for x in (-0.655, -0.400, -0.128, 0.128, 0.400, 0.655)], 0.0100, 0.0052, st, 0.12, 16, 0.0010)); P.append(lettering("maker", "HALE & LINDEN", 0.0210, pl, (-0.264, 0.1370, 1.1637), "georgia", 0.0016, (0, 0, 0))); P.append(lettering("maker2", "BOSTON", 0.0165, pl, (0.264, 0.1390, 1.1637), "georgia", 0.0016, (0, 0, 0))); P.append(lettering("serial", "48216", 0.0125, ctx.mat("study_print_dark"), (0.0, 0.1400, 1.1641), "sans", 0.00015, (0, 0, 0)))
    P.append(lettering("cast", "HALE & LINDEN", 0.020, pl, (-0.47, yp - 0.0002, 1.006), "sans", 0.0016)); P.append(lettering("cast2", "Boston 48 216", 0.0095, pl, (-0.47, yp - 0.0002, 0.985), "sans", 0.0012))
    B(P, "listing", (-0.216, yp - 0.0035, 1.0445), (hi - 0.03, yp + 0.001, 1.0545), ctx.mat("study_felt_red"), 0.0008, 1); B(P, "listing2", (-hi + 0.03, yp - 0.0035, 1.0325), (-0.250, yp + 0.001, 1.0440), ctx.mat("study_felt_red"), 0.0008, 1)
    join_at(P, "iron_plate", root)
    # tuning pins: 7 mm, 28 mm proud, square at the tip, three coils of wire at the foot, a maple bushing in the plate; three straight rows that all lean 6 degrees upwards
    N = 6; oct_ = [(math.cos(RAD(60 * i)), math.sin(RAD(60 * i))) for i in range(N)]; sq = lambda h: [(max(-1, min(1, c * 1.45)) * h, max(-1, min(1, s * 1.45)) * h) for c, s in oct_]
    rings = [[(0.0035 * c, 0.0035 * s, -0.001) for c, s in oct_], [(0.0035 * c, 0.0035 * s, 0.0190) for c, s in oct_], [(a, b, 0.0280) for a, b in sq(0.0021)]]; V = [p for r in rings for p in r]; F = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(2) for i in range(N)] + [tuple(2 * N + i for i in range(N))]
    pin = np_mesh("pin", V, F, [(V[i][0] * 3, V[i][2]) for f in F for i in f], None, None, angle=70); C6 = [(math.cos(RAD(60 * i)), math.sin(RAD(60 * i))) for i in range(6)]; CV = [(q * c, q * s, zz) for k in range(1) for q, zz in ((0.0040, 0.0021), (0.0047, 0.0054)) for c, s in C6]; CF = [(12 * k + i, 12 * k + (i + 1) % 6, 12 * k + 6 + (i + 1) % 6, 12 * k + 6 + i) for k in range(1) for i in range(6)]
    # the turns of wire: one small cone that shades from dark to bright (3 mm high, seen from half a metre when the lid is open)
    coil = np_mesh("coil", CV, CF, [(CV[i][0] * 3, CV[i][2]) for q in CF for i in q], None, None, angle=70); bush = hl.lathe("bush", [(0.0060, 0.0002), (0.0034, 0.0008)], n=6)
    X = hammer_x(); M, MB, cu, wire = [], [], [], []; RZ = (1.0755, 1.0945, 1.1135); foot = Matrix.Rotation(RAD(90), 4, "X")
    for i, x in enumerate(X):
        n = 1 if i < 10 else 2 if i < 26 else 3; bass = i < 26; lean = -0.055 if bass else 0.012; c0 = x + lean * 0.10
        # way of the strings: from the left side of a coil straight to the bar, each between the pins of the rows below
        for j in range(n):
            top, bar = ((0.0, 0.0) if n == 1 else ((0.0026, 0.0023), (0.0002, -0.0023))[j] if n == 2 else ((0.0030, 0.0034), (0.0016, 0.0), (0.0002, -0.0034))[j]); row = i % 2 if n == 1 else j; zp = RZ[row]; xp = c0 + top + 0.0040
            M.append(Matrix.Translation((xp, yp, zp)) @ Matrix.Rotation(RAD(rnd.uniform(-0.8, 0.8)), 4, "Z") @ Matrix.Rotation(RAD(-6 + rnd.uniform(-1.5, 1.5)), 4, "X") @ foot @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z")); MB.append(Matrix.Translation((xp, yp, zp)) @ foot)
            a = Vector((c0 + top - 0.0006, yp - 0.0040, zp + 0.0006)); b = Vector((c0 + bar, 0.1475, 1.0400)); c = Vector((x + bar * (0.72 if not bass else 1.0) - lean * 0.9, 0.1410, 0.62)); (cu if bass else wire).append((a, b, c, (0.0019 if i < 10 else 0.0014) if bass else 0.0005))
    merged("tuning_pins", (pin, M), st, root); merged("pin_coils", (coil, M), ctx.mat("study_string"), root); merged("pin_bushings", (bush, MB), ctx.mat("study_maple"), root)
    for nm, L, m in (("bass_strings", cu, "study_string_copper"), ("wire_strings", wire, "study_string")):
        V, F, U = [], [], []
        for a, b, c, r in L:
            for p, q, rr in ((a, b, 0.0005), (b, c, r)):
                o = len(V); V += [tuple(e + Vector((rr * math.cos(t), rr * math.sin(t), 0))) for e in (p, q) for t in (0.5, 2.6, 4.7)]
                for t in range(3): F.append((o + t, o + (t + 1) % 3, o + 3 + (t + 1) % 3, o + 3 + t)); U += [(0, 0), (0.01, 0), (0.01, 0.4), (0, 0.4)]
        np_mesh(nm, V, F, U, ctx.mat(m), root)
    # rails, dampers and the row of small parts under the hammers
    P = []; wd = ctx.mat("study_spruce"); B(P, "hammer_rail", (-0.615, 0.0010, 0.9160), (0.615, 0.0180, 0.9440), wd, 0.004, 2, "x", 71); B(P, "rail_felt", (-0.612, 0.0172, 0.9180), (0.612, 0.0250, 0.9420), ctx.mat("study_felt_green"), 0.003, 2, "x"); B(P, "main_rail", (-0.615, 0.082, 0.812), (0.615, 0.112, 0.838), wd, 0.002, 1, "x", 72)
    for x in (-0.625, -0.243, 0.196, 0.625): B(P, "bracket", (x - 0.0045, 0.000, 0.700), (x + 0.0045, 0.110, 0.945), pl, 0.002, 1); P.append(hl.sphere("knob", 0.0095, (x, 0.055, 0.962), ctx.mat("study_brass"), None, 14)); rod(P, (x, 0.055, 0.94), (x, 0.055, 0.958), 0.0045, st, 10)
    d = hl.box("d", (0.0095, 0.012, 0.045), (0, 0, 0), None, None, 0.0012, 1); w2 = hl.box("w", (0.0100, 0.060, 0.026), (0, 0, 0), None, None, 0); w3 = hl.box("j", (0.0085, 0.012, 0.050), (0, 0, 0), None, None, 0)
    P.append(merged("dampers", (d, [Matrix.Translation((x, 0.1335, 0.900)) for x in X[:68]]), ctx.mat("study_felt_white"))); P.append(merged("wippens", (w2, [Matrix.Translation((x, 0.050, 0.772)) for x in X]), wd, uv=1)); P.append(merged("jacks", (w3, [Matrix.Translation((x, 0.034, 0.812)) for x in X]), wd, uv=1))
    o = join_at(P, "action", root); ctx.hs(o, {"part": "action"})

def hammer_x():
    out = []; x = -0.6005
    for i in range(88):
        if i in (26, 57): x += 0.0130
        out.append(x); x += 0.01355
    return out

def _hammers(ctx, root):
    """Hammers in four sizes. Pivot in the butt; modelled at the string, then laid back by the stroke."""
    fe, wd = ctx.mat("study_felt_white"), ctx.mat("study_spruce"); X = hammer_x(); proto = {}; stroke = 21.0
    for i, x in enumerate(X):
        k = min(3, i // 22)
        if k not in proto:
            s = (1.10, 1.0, 0.88, 0.74)[k]; r = 0.0132 * s; z = 0.1300; L = 0.0440; w = 0.0098
            # felt: a drop, pointed towards the string (+Y), wrapped around the wooden head
            drop = [(L - r * 0.75 + r * 0.75 * math.cos(RAD(a)), z + r * 0.92 * math.sin(RAD(a))) for a in (-68, -40, -14, 14, 40, 68)] + [(L * 0.30, z + r * 0.86), (0.0040, z + r * 0.60), (0.0040, z + r * 0.42), (L * 0.42, z + r * 0.30), (L * 0.42, z - r * 0.30), (0.0040, z - r * 0.42), (0.0040, z - r * 0.60), (L * 0.30, z - r * 0.86)]
            P = [hl.extrude("felt", drop, w, (-w / 2, 0, 0), fe, None, 0, 1, plane="yz"), hl.extrude("head", [(-0.0120, z - r * 0.40), (L * 0.42, z - r * 0.30), (L * 0.42, z + r * 0.30), (-0.0120, z + r * 0.40)], w - 0.0008, (-(w - 0.0008) / 2, 0, 0), wd, None, 0, 1, plane="yz", grain="y", seed=k), hl.cyl("shank", 0.0027, z - 0.008, (0, 0, 0.010), wd, None, 0, 6), hl.box("butt", (0.0096, 0.020, 0.030), (0, -0.002, 0.000), wd, None, 0, 1, grain="z", seed=k)]
            h = proto[k] = join_at(P, "hammer", root)
        else: h = hl.copy(proto[k], parent=root)
        h.name = f"hammer_{21 + i}"; h.location = (x, 0.0930, 0.8450); h.rotation_euler = (RAD(stroke), 0, 0); ctx.hs(h, {"part": "hammer", "note": 21 + i, "stroke": stroke})

def _pedal(mat):
    """Cast pedal, one body: 22 x 14 mm thick where it leaves the slot, a smooth S downwards, then it swells into a round toe of 45 mm with a crowned top. Origin: axle; toe at y = -0.172. UV of study_brass_pedal: v 0 = slot, 1 = toe."""
    # y, half width, height of the crown above the edge line, thickness below it, middle line, squareness (0.4 = box, 1 = ellipse)
    T = [(0.060, 9.0, 6.0, 6.0, 0.0, 0.45), (-0.030, 9.5, 6.5, 6.5, 0.0, 0.45), (-0.060, 11.0, 7.0, 7.0, -0.0002, 0.46), (-0.076, 11.2, 7.0, 6.8, -0.0022, 0.50), (-0.090, 11.8, 6.7, 6.2, -0.0066, 0.56), (-0.104, 13.6, 6.2, 5.4, -0.0118, 0.64), (-0.118, 16.8, 5.6, 4.6, -0.0160, 0.72), (-0.132, 20.2, 5.2, 4.2, -0.0186, 0.80), (-0.145, 22.4, 5.0, 4.0, -0.0198, 0.84), (-0.156, 21.6, 4.7, 3.8, -0.0202, 0.86), (-0.1645, 17.6, 4.0, 3.4, -0.0204, 0.88), (-0.1695, 11.6, 3.0, 2.6, -0.0206, 0.90), (-0.1718, 5.0, 1.4, 1.4, -0.0208, 0.95)]
    A = hl.catmull([(y, w / 1000, 0) for y, w, *_ in T], 2); C = hl.catmull([(h / 1000, d / 1000, z) for _, _, h, d, z, _ in T], 2); E = hl.catmull([(e, 0, 0) for *_, e in T], 2); n = 20; V, F, U = [], [], []; m = len(A)
    for (y, w, _), (h, d, z), (e, _, _) in zip(A, C, E):
        for k in range(n): a = 2 * math.pi * (k + 0.5) / n; c, s = math.cos(a), math.sin(a); V.append((math.copysign(abs(c) ** e, c) * w, y, z + (abs(s) ** e * h if s > 0 else -abs(s) ** min(e, 0.62) * d)))
    for j in range(m - 1): F += [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for k in range(n)]
    F.append(tuple(range(n))[::-1]); F.append(tuple((m - 1) * n + k for k in range(n))); U = [(0.5 + V[i][0] / 0.050, max(0.0, min(1.0, (-0.058 - V[i][1]) / 0.114))) for f in F for i in f]; return np_mesh("pedal", V, F, U, mat, None, angle=60)

def _pedals(ctx, root):
    br = ctx.mat("study_brass_pedal")
    for i, nm, part in ((-1, "soft pedal", "soft"), (0, "practice pedal", "mute"), (1, "sustain pedal", "sustain")):
        o = _pedal(br); p = join_at([o], f"pedal_{part}", root, (i * 0.082, 0.0100, 0.0930))
        ctx.hs(p, {"joint": "rotary", "axis": "x", "min": 0, "max": 7.0, "name": nm, "part": part, "feel": "knob", "spring": 6, "friction": 0.4, "damping": 2.0, "mass": 2.5}); ctx.col(p, (0.044, 0.050, 0.011), (0, -0.146, -0.0195)); ctx.col(p, (0.022, 0.070, 0.013), (0, -0.085, -0.003))

def _player(ctx, root):
    """Small control box of the self-playing system under the key bed: rocker switch, lamp and a cable."""
    bl = ctx.mat("plastic_black"); P = []; x, y, z = 0.500, -0.215, 0.594; B(P, "box", (x - 0.052, y - 0.040, z - 0.0125), (x + 0.052, y + 0.040, z + 0.0125), bl, 0.0035, 3); B(P, "socket", (x + 0.012, y - 0.0408, z - 0.0075), (x + 0.038, y - 0.0395, z + 0.0075), ctx.mat("study_black_metal"), 0.0006, 1)
    P.append(hl.tube("cable", hl.catmull([(x - 0.02, y + 0.038, z), (x - 0.03, y + 0.10, z - 0.004), (x - 0.04, y + 0.150, z + 0.004), (x - 0.04, y + 0.168, z - 0.03)], 5), 0.0024, mat=bl, n=8)); P.append(lettering("label", "Self play", 0.0062, ctx.mat("study_key_white"), (x - 0.020, y - 0.0401, z), "sans", 0.0002)); join_at(P, "player_box", root)
    led = hl.sphere("player_lamp", 0.0017, (x - 0.0440, y - 0.0400, z), ctx.mat("study_led"), root, 10); ctx.hs(led, {"part": "lamp"})
    s = hl.box("player_switch", (0.0245, 0.0060, 0.0135), (0, 0, 0), bl, None, 0.0012, 2); s = join_at([s], "player_switch", root, (x + 0.025, y - 0.0405, z)); ctx.hs(s, {"joint": "toggle", "axis": "x", "min": -9, "max": 9, "name": "self play", "part": "player", "feel": "switch"}); ctx.col(s, (0.0245, 0.008, 0.0135), (0, -0.001, 0)); ctx.col(root, (0.104, 0.080, 0.025), (x, y, z))

@lean.on
def build(ctx, seed=0, fall=0.0, finish="walnut"):
    root = ctx.root("piano"); W = woods(ctx, finish)
    _case(ctx, root, W, W[1]); _fallboard(ctx, root, W, fall); _lid(ctx, root, W); _harp(ctx, root); _hammers(ctx, root); _keys(ctx, root); _pedals(ctx, root); _player(ctx, root)
    ctx.hs(root, {"behavior": "piano", "name": "piano"}); return root
