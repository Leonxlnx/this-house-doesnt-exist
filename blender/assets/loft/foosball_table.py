"""Foosball table, 1.42 x 0.74 m, field 0.80 high: walnut laminate cabinet on four black legs, printed field, eight steel rods with 26 moulded men, rubber grips, bearings, bumpers, goals, ball cups, five counting beads for each side.
Long side along X. Red stands at -Y and plays to +X, yellow at +Y. ROD: the numbers of the game, written into hs.foos for app/src/behaviors/foosball.js. Parts rod_0..7 (origin = middle of the rod), bead_red_0..4, bead_yel_0..4, cup_l, cup_r."""
import math
import hl
from loft_common import *
META = {"id": "foosball_table", "size": [1.42, 1.42, 0.965], "room": "f3_loft"}
FX, FY, FZ = 0.600, 0.342, 0.800; WALL, TOP, RZ, OX = 0.028, 0.925, 0.884, 0.710; GOAL, GH = 0.100, 0.085            # half field, height of the field, side wall, top of the rail, height of the rods, half length outside; half goal, its height
MEN = {3: ([-0.200, 0, 0.200], 0.105), 2: ([-0.120, 0.120], 0.185), 5: ([-0.240, -0.120, 0, 0.120, 0.240], 0.065), 33: ([-0.185, 0, 0.185], 0.120)}
ROD = [(-0.525, 3, 1), (-0.375, 2, 1), (-0.225, 33, -1), (-0.075, 5, 1), (0.075, 5, -1), (0.225, 33, 1), (0.375, 2, -1), (0.525, 3, -1)]                          # x, kind, +1 red / -1 yellow
FOOT = 0.0780

def stack(name, secs, mat, n=10, top=True, low=True):
    """Moulded body from flat sections: (z, cx, half x, half y, power). power 2 = ellipse, 4 = nearly a box."""
    V, F, U = [], [], []
    for z, cx, a, b, p in secs:
        for i in range(n): t = 2 * math.pi * (i + 0.5) / n; c, s = math.cos(t), math.sin(t); V.append((cx + a * math.copysign(abs(c) ** (2 / p), c), b * math.copysign(abs(s) ** (2 / p), s), z))
    for k in range(len(secs) - 1):
        for i in range(n): j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)); U += [(0, 0)] * 4
    if low: F.append(tuple(range(n))[::-1]); U += [(0, 0)] * n
    if top: q = (len(secs) - 1) * n; F.append(tuple(q + i for i in range(n))); U += [(0, 0)] * n
    return np_mesh(name, V, F, U, mat, None, angle=50)

def man(m, shirt, shorts, side):
    """One player round the rod: origin = middle of the rod, faces +X (side 1) or -X."""
    skin, hair, boot = m("loft_skin"), m("loft_hair"), m("loft_plastic_black"); s = side; P = []
    P.append(stack("boot", [(-FOOT, 0.0012 * s, 0.0078, 0.0100, 5), (-FOOT + 0.0012, 0.0012 * s, 0.0092, 0.0114, 5), (-0.0690, 0.0010 * s, 0.0092, 0.0114, 4.5), (-0.0655, 0.0004 * s, 0.0074, 0.0104, 4), (-0.0610, 0, 0.0056, 0.0092, 3)], boot))
    P.append(stack("legs", [(-0.0615, 0, 0.0054, 0.0090, 3), (-0.0500, -0.0004 * s, 0.0058, 0.0094, 3), (-0.0400, 0.0004 * s, 0.0052, 0.0090, 3), (-0.0290, 0.0002 * s, 0.0062, 0.0102, 3)], skin, top=False, low=False))
    P.append(stack("shorts", [(-0.0300, 0, 0.0066, 0.0110, 3), (-0.0306, 0, 0.0082, 0.0126, 3.4), (-0.0220, 0, 0.0088, 0.0128, 3.2), (-0.0120, 0, 0.0100, 0.0126, 3)], shorts, top=False))
    P.append(stack("shirt", [(-0.0125, 0, 0.0100, 0.0128, 3), (-0.0128, 0, 0.0112, 0.0136, 3), (-0.0060, 0, 0.0124, 0.0136, 2.8), (0.0050, 0, 0.0122, 0.0140, 2.8), (0.0130, 0, 0.0100, 0.0150, 2.6), (0.0190, 0, 0.0080, 0.0150, 2.4), (0.0225, 0, 0.0062, 0.0110, 2.2), (0.0238, 0, 0.0044, 0.0060, 2)], shirt, low=False))
    for q in (-1, 1):
        a = hl.tube("arm", [(0.0010 * s, q * 0.0146, 0.0180), (0.0008 * s, q * 0.0172, 0.0090), (0.0020 * s, q * 0.0164, -0.0010), (0.0044 * s, q * 0.0140, -0.0080)], 0.0036, mat=shirt, n=5); P.append(a); P.append(hl.sphere("hand", 0.0036, (0.0050 * s, q * 0.0136, -0.0100), skin, None, 6))
    P.append(hl.cyl("neck", 0.0042, 0.0060, (0, 0, 0.0220), skin, None, 0, 7)); P.append(hl.sphere("head", 0.0084, (0.0004 * s, 0, 0.0350), skin, None, 10, (0.95, 0.92, 1.12))); h = hl.sphere("hair", 0.0089, (-0.0010 * s, 0, 0.0368), hair, None, 10, (0.97, 0.98, 1.03)); P.append(h)
    P.append(hl.sphere("nose", 0.0014, (0.0086 * s, 0, 0.0340), skin, None, 6)); return hl.apply_mods(thin(hl.join(P, "man"), 0.58))

def bearing(P, x, y, s, m):
    """Flange with three screws where a rod goes through the wall. s = side it looks to."""
    P.append(hl.lathe("bearing", [(0.0240, 0), (0.0236, 0.0028), (0.0150, 0.0044), (0.0132, 0.0088), (0.0088, 0.0088)], (x, y, RZ), m("loft_plastic_black"), None, 12, rot=(-90 * s, 0, 0)))
    P.append(nails("bs", [((x + 0.0188 * math.cos(t), y + 0.0034 * s, RZ + 0.0188 * math.sin(t)), (0, s, 0)) for t in (0.6, 2.7, 4.8)], m("stainless_brushed"), 0.0027, 1, 6))

def build(ctx, seed=0):
    m = ctx.mat; root = ctx.root("foosball_table"); wood, blk, dark, steel, chrome, grip = m("loft_wood"), m("loft_arc_black"), m("loft_dark"), m("stainless_brushed"), m("chrome"), m("loft_grip"); P = []; LOW = 0.560; WY = FY + WALL
    f = np_mesh("field", [(-FX, -FY, FZ), (FX, -FY, FZ), (FX, FY, FZ), (-FX, FY, FZ)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], m("loft_field"), None, angle=30); one([f], "field", root)
    # cabinet: long walls, end walls with the goal, end boxes, black rail on top
    for s in (-1, 1): y0, y1 = sorted((s * FY, s * WY)); B(P, "wall", (-OX, y0, LOW), (OX, y1, TOP - 0.010), wood, 0.002, grain="x", seed=11 + s); B(P, "rail", (-OX - 0.003, min(y0, y1) - 0.003, TOP - 0.010), (OX + 0.003, max(y0, y1) + 0.003, TOP), blk, 0.0035, 3, grain="x")
    for s in (-1, 1):
        a, b = sorted((s * FX, s * (FX + 0.018))); W3 = [(-FY, -GOAL), (GOAL, FY)]
        for y0, y1 in W3: B(P, "end", (a, y0, FZ - 0.010), (b, y1, TOP - 0.010), wood, 0.0015, grain="y", seed=5)
        B(P, "lintel", (a, -GOAL, FZ + GH), (b, GOAL, TOP - 0.010), wood, 0.0015, grain="y", seed=7); P.append(hl.sweep("goal_trim", [(s * (FX - 0.0008), -GOAL, FZ), (s * (FX - 0.0008), -GOAL, FZ + GH), (s * (FX - 0.0008), GOAL, FZ + GH), (s * (FX - 0.0008), GOAL, FZ)], [(-0.0045, -0.0012), (0.0045, -0.0012), (0.0045, 0.0012), (-0.0045, 0.0012)], mat=chrome, up=(1, 0, 0)))
        a, b = sorted((s * (OX - 0.020), s * OX)); B(P, "head", (a, -WY + 0.002, LOW), (b, WY - 0.002, TOP - 0.010), wood, 0.002, grain="y", seed=9); a, b = sorted((s * FX, s * (OX + 0.003))); B(P, "deck", (a, -FY, TOP - 0.010), (b, FY, TOP), blk, 0.0025, 2, grain="y"); B(P, "goal_box", sorted_box((s * (FX + 0.018), -GOAL - 0.010, FZ - 0.060), (s * (OX - 0.020), GOAL + 0.010, FZ - 0.050))[0], sorted_box((s * (FX + 0.018), -GOAL - 0.010, FZ - 0.060), (s * (OX - 0.020), GOAL + 0.010, FZ - 0.050))[1], dark, 0)
        # ball cup at the end: a round frame with a dish the ball comes to lie in
        c = [hl.lathe("cup_ring", [(0.0300, 0), (0.0400, 0), (0.0405, 0.0020), (0.0385, 0.0050), (0.0320, 0.0055), (0.0305, 0.0040), (0.0300, -0.012)], (s * OX, 0.0, 0.690), blk, None, 40, rot=(0, 90 * s, 0)), hl.lathe("cup_dark", [(0, 0.0004), (0.0304, 0.0004)], (s * OX, 0, 0.690), dark, None, 32, rot=(0, 90 * s, 0))]; c += [hl.lathe("dish", [(0, 0.0030), (0.0200, 0.0044), (0.0310, 0.0130), (0.0322, 0.0190), (0.0340, 0.0190), (0.0330, 0.0110), (0.0220, 0.0010), (0, 0)], (s * (OX + 0.0270), 0, 0.655), blk, None, 36)]; o = one(c, "cup_l" if s < 0 else "cup_r", root, (s * (OX + 0.027), 0, 0.660)); ctx.hs(o, {"part": "cup_l" if s < 0 else "cup_r", "name": "ball cup"}); ctx.col(o, (0.070, 0.070, 0.006), (0, 0, -0.0020)); [ctx.col(o, (0.070 if k else 0.006, 0.006 if k else 0.070, 0.018), (0 if k else q * 0.033, q * 0.033 if k else 0, 0.006)) for k in (0, 1) for q in (-1, 1)]
    B(P, "bottom", (-OX + 0.020, -FY, LOW + 0.010), (OX - 0.020, FY, LOW + 0.022), blk, 0.001)
    # serving hole in the wall at the red side with a chrome ring
    for s in (-1, 1): P.append(hl.lathe("serve", [(0.0200, 0), (0.0260, 0), (0.0255, 0.0016), (0.0215, 0.0030), (0.0200, 0.0018)], (0.0, s * WY, 0.868), chrome, None, 36, rot=(-90 * s, 0, 0))); P.append(hl.lathe("serve_dark", [(0, 0.0002), (0.0202, 0.0002)], (0.0, s * WY, 0.868), dark, None, 24, rot=(-90 * s, 0, 0)))
    # legs: tapered, bolted into the corners, with levelers
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (OX - 0.062), sy * (WY - 0.060); q = lambda a, z, dx, dy: [(x + dx - a, y + dy - a, z), (x + dx + a, y + dy - a, z), (x + dx + a, y + dy + a, z), (x + dx - a, y + dy + a, z)]
            P.append(block("leg", q(0.029, 0.034, sx * 0.016, sy * 0.012), q(0.047, LOW + 0.050, 0, 0), blk, None, (0, 0, 0), 0.006, 3, seed=3)); P.append(hl.lathe("leveler", [(0, 0), (0.0230, 0), (0.0245, 0.0025), (0.0225, 0.0075), (0.0080, 0.0110), (0.0070, 0.0350)], (x + sx * 0.016, y + sy * 0.012, 0), chrome, None, 28)); ctx.col(root, (0.090, 0.090, LOW), (x + sx * 0.008, y + sy * 0.006, LOW / 2))
            P.append(slotted("leg_bolts", [((sx * (OX - 0.045), sy * (WY + 0.0002), z), (0, sy, 0), 40) for z in (LOW + 0.045, LOW + 0.105)], 0.0085, 0.0040, chrome))
    H = []; [bearing(H, x, s * FY, -s, m) or bearing(H, x, s * WY, s, m) for x, _, _ in ROD for s in (-1, 1)]; one(H, "bearings", root); one(P, "cabinet", root)
    # counting beads: a rod on two posts on each end deck, five beads
    for s, tag, mt in ((-1, "red", m("loft_shirt_red")), (1, "yel", m("loft_shirt_yellow"))):
        x = s * (FX + 0.056); K = [hl.tube("brod", [(x, -0.150, TOP + 0.024), (x, 0.150, TOP + 0.024)], 0.0028, mat=chrome, n=10)]
        for q in (-1, 1): K.append(hl.lathe("post", [(0.0110, 0), (0.0110, 0.0020), (0.0060, 0.0050), (0.0052, 0.0210), (0.0065, 0.0240), (0.0060, 0.0290), (0, 0.0305)], (x, q * 0.150, TOP), blk, None, 18))
        one(K, f"counter_{tag}", root)
        for i in range(5): o = one([hl.lathe("bead", [(0.0034, -0.0092), (0.0080, -0.0092), (0.0104, -0.0066), (0.0110, 0), (0.0104, 0.0066), (0.0080, 0.0092), (0.0034, 0.0092)], (x, -0.1340 + 0.0188 * i, TOP + 0.024), mt, None, 14, axis="y")], f"bead_{tag}_{i}", root, (x, -0.1340 + 0.0188 * i, TOP + 0.024)); ctx.hs(o, {"part": f"bead_{tag}_{i}", "name": "counter"}); ctx.col(o, (0.022, 0.019, 0.022))
    # rods with their men
    kit = {1: man(m, m("loft_shirt_red"), m("loft_shorts_white"), 1), -1: man(m, m("loft_shirt_yellow"), m("loft_shorts_blue"), -1)}; info = []; r = random.Random(seed + 4)
    for i, (x, kind, side) in enumerate(ROD):
        off, stroke = MEN[kind]; g = -side; near, far = WY + stroke + 0.016, WY + stroke + 0.034; Q = [hl.tube("steel", [(0, -g * far, 0), (0, 0, 0), (0, g * (near + 0.020), 0)], 0.0079, mat=chrome, n=12), hl.sphere("tip", 0.0092, (0, -g * far, 0), m("loft_plastic_black"), None, 12)]
        Q.append(hl.lathe("grip", [(0.0082, 0), (0.0150, 0), (0.0172, 0.0030), (0.0160, 0.0140), (0.0150, 0.0400), (0.0156, 0.0700), (0.0168, 0.1000), (0.0172, 0.1160), (0.0150, 0.1240), (0, 0.1255)], (0, g * near, 0), grip, None, 8, rot=(-90 * g, 0, 0)))
        for k in range(5): Q.append(hl.lathe("grip_line", [(0.0162, 0), (0.0174, 0.0014), (0.0162, 0.0028)], (0, g * (near + 0.022 + 0.018 * k), 0), grip, None, 10, rot=(-90 * g, 0, 0)))
        for y in off: c = hl.copy(kit[side], at=(0, y, 0)); Q.append(c)
        for q in (-1, 1): Q.append(hl.lathe("bumper", [(0.0082, 0), (0.0150, 0), (0.0162, 0.0020), (0.0162, 0.0110), (0.0150, 0.0130), (0.0082, 0.0130)], (0, off[-1] * q + (0.0165 if q > 0 else -0.0295), 0), grip, None, 12, axis="y"))
        for y in off: Q.append(hl.lathe("pin", [(0, 0.0128), (0.0020, 0.0126), (0.0022, 0.0110)], (0, y, 0.0040), chrome, None, 6, rot=(0, -90 * side, 0)))
        o = one(Q, f"rod_{i}", root); o.location = (x, 0, RZ); ctx.hs(o, {"part": f"rod_{i}", "name": "red rod" if side > 0 else "yellow rod"}); ctx.col(o, (0.034, 0.150, 0.034), (0, g * (near + 0.060), 0)); info.append([x, off, stroke, side])
    for k in kit.values(): hl.delete(k)
    c = lambda s, at: ctx.col(root, s, at); c((2 * OX, 2 * WY, FZ - LOW), (0, 0, (FZ + LOW) / 2)); [c((2 * OX, WALL, TOP - FZ), (0, s * (FY + WALL / 2), (TOP + FZ) / 2)) for s in (-1, 1)]
    for s in (-1, 1): [c((OX - FX, FY - GOAL, TOP - FZ), (s * (OX + FX) / 2, q * (FY + GOAL) / 2, (TOP + FZ) / 2)) for q in (-1, 1)]; c((OX - FX, 2 * GOAL, TOP - FZ - GH), (s * (OX + FX) / 2, 0, (TOP + FZ + GH) / 2))
    ctx.hs(root, {"behavior": "foosball", "name": "foosball table", "mat": "wood", "foos": {"FX": FX, "FY": FY, "FZ": FZ, "goal": GOAL, "high": RZ - FZ, "foot": FOOT, "R": 0.0172, "rods": info, "cup": [OX + 0.027, 0.6725]}}); return root

def sorted_box(a, b): return tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b))
