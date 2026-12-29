"""Shared parts of the mud hall (topic laundry_mud): stave tops, V-groove panels, face frames, brass double hooks, card holders. Metres, fronts face -Y, wall plane y = 0.
    import sys, hl
    sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
    import laundry_mud_kit as mk"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, range_common as rc, appliances_common as ac
PAINT = "laundry_mud_blue"; OAK = "oak_furniture"; BRASS = "metal_brass_aged"
BASE = [(-0.0275, 0.0), (-0.0275, 0.0200), (-0.0158, 0.0200), (-0.0158, 0.1408), (-0.0004, 0.1408)]      # what a panel leaves free for baseboard and shoe moulding, (y, z) from the floor up
WC = 1.400; STILE = 0.038; OPEN = (WC - 5 * STILE) / 4; PITCH = OPEN + STILE                               # bench and wall cubbies share one division
BAY = tuple((i - 1.5) * PITCH for i in range(4)); POST = tuple((i - 2) * PITCH for i in range(5))
# the double hook: how far the lowest point of its prongs is from the plate it sits on, and how high above the middle of the plate a loop comes to rest
UP = (-0.0420, 0.0080); LOW = (-0.0300, -0.0302)

def staves(ctx, name, w, d, t, at, parent, n=4, mat=OAK, nose=0.0040, seed=0):
    """Solid wood top from n boards glued edge to edge, front edge rounded over. at: middle of the back edge, upper side."""
    x, y, z = at; b = d / n; P = []
    for i in range(n):
        front = i == n - 1; P.append(hl.box(name, (w, b - 0.0001, t), (x, y - b * (i + 0.5), z - t / 2), ctx.mat(mat), None, nose if front else 0.0004, 4 if front else 1, grain="x", seed=seed * 7 + i * 3 + 1))
    return ac.one(P, name, parent)

def vgroove(ctx, name, w, h, t, at, parent, pitch=0.0850, mat=PAINT, v=0.0024):
    """Tongue-and-groove boards as one sheet: at = middle of the back, lower edge."""
    n = max(1, round(w / pitch)); p = w / n; pts = [(-w / 2, -t)]
    for i in range(1, n): x = -w / 2 + i * p; pts += [(x - v, -t), (x, -t + v), (x + v, -t)]
    pts += [(w / 2, -t), (w / 2, 0), (-w / 2, 0)]; return hl.extrude(name, pts, h, at, ctx.mat(mat), parent, 0, 1, plane="xy", grain="z", seed=5)

def frame(ctx, name, z0, z1, top, bottom, y, parent, mat=PAINT, t=0.0190, legs=0.0):
    """Face frame of four bays: five stiles, a rail above, one below (0 = none). y: its back. legs: how far the stiles run below z0."""
    P = []; m = ctx.mat(mat); yy = y - t / 2
    for i, x in enumerate(POST): P.append(hl.box(name, (STILE, t, z1 - z0 + legs), (x, yy, (z0 - legs + z1) / 2), m, None, 0.0012, 2, grain="z", seed=11 + i))
    for i, x in enumerate(BAY):
        if top: P.append(hl.box(name, (OPEN + 0.0002, t - 0.0004, top), (x, yy, z1 - top / 2), m, None, 0.0010, 2, grain="x", seed=21 + i))
        if bottom: P.append(hl.box(name, (OPEN + 0.0002, t - 0.0004, bottom), (x, yy, z0 + bottom / 2), m, None, 0.0010, 2, grain="x", seed=31 + i))
    return ac.one(P, name, parent)

def double_hook(ctx, parent, at, mat=BRASS, turn=0.0):
    """Cast coat-and-hat hook: plate 24 x 72 mm with round ends, long prong above, short one below, round tips. at: middle of the back of the plate."""
    m = ctx.mat(mat); P = [hl.extrude("hook", [(x, z) for x, z in hl.rounded_rect(0.0240, 0.0720, 0.0119, 7)], 0.0034, (0, 0, 0), m, None, 0.0011, 2, plane="xz")]
    hi = [(0, -0.0020, 0.0125), (0, -0.0160, 0.0070), (0, -0.0300, 0.0040), (0, -0.0420, 0.0036), (0, -0.0560, 0.0080), (0, -0.0660, 0.0190), (0, -0.0705, 0.0340)]
    lo = [(0, -0.0020, -0.0110), (0, -0.0110, -0.0230), (0, -0.0200, -0.0315), (0, -0.0300, -0.0344), (0, -0.0390, -0.0300), (0, -0.0430, -0.0185)]
    for p, r, b in ((hi, 0.0044, 0.0074), (lo, 0.0042, 0.0066)):
        q = hl.catmull(p, 5); k = len(q) - 1; P.append(hl.tube("hook", q, r, mat=m, n=14, scale=[1.45 - 0.45 * min(1, i / (k * 0.22)) - 0.10 * i / k for i in range(k + 1)])); P.append(hl.sphere("hook", b, q[-1], m, None, 20, (1, 0.92, 1)))
    o = ac.one(P, "hook", parent); o.location = at; o.rotation_euler = (0, hl.RAD(turn), 0)
    for z, a in ((0.0255, 25), (-0.0262, -40)): s = rc.small_screw(ctx, "hook_screw", 0.0034, (0, 0, 0), m, None); s.parent = parent; s.location = (at[0] + z * math.sin(hl.RAD(turn)), at[1] - 0.0034, at[2] + z * math.cos(hl.RAD(turn))); s.rotation_euler = (0, hl.RAD(a), 0)
    ctx.col(parent, (0.024, 0.0040, 0.072), (at[0], at[1] - 0.0020, at[2])); ctx.col(parent, (0.0090, 0.066, 0.0085), (at[0], at[1] - 0.0370, at[2] + 0.0040)); ctx.col(parent, (0.0120, 0.0090, 0.030), (at[0], at[1] - 0.0690, at[2] + 0.0250)); return o

def card(ctx, parent, cell, at):
    """Brass frame with a handwritten card, two pins. at: middle, on the front of the rail."""
    m = ctx.mat(BRASS); w, h = lm.ATLAS[cell]["size"]; x, y, z = at; o = hl.extrude("card_frame", hl.rounded_rect(w + 0.0085, h + 0.0085, 0.0022, 3), 0.0016, (x, y - 0.0001, z), m, parent, 0.0005, 2, plane="xz", holes=[hl.rounded_rect(w - 0.0030, h - 0.0030, 0.0006, 2)])
    for s in (-1, 1): hl.lathe("card_pin", [(0.0022, 0), (0.0022, 0.0022), (0.0014, 0.0032), (0, 0.0034)], (x + s * (w / 2 + 0.0002), y, z), m, parent, 12, axis="y")
    lm.prints(ctx, "card", [(cell, x, y - 0.0004, z)], parent); return o
