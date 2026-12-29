"""Ceiling fan, 1.32 m (52 in), five oak blades, aged bronze, pull chain. Origin: ceiling plane, middle; everything hangs below it (z < 0), the blades 0.265 m under the ceiling.
speed: 0..3 at the start. Nora has lengthened the chain with a teal string and a bead (string = its length, 0 = none) and stuck a star under one blade. The front edges carry a line of dust, as they do in July.
It turns counter-clockwise seen from below, as it should in summer (axis -z), so the front edge of a blade is its -y side and stands 12 degrees up: the air goes down.
Behaviour `ceiling_fan`: rotor (rotary, endless), chain (press joint), beads (swings)."""
from decor_common import *
META = {"id": "ceiling_fan", "size": [1.32, 1.32, 0.70], "room": "f2_guest"}
ZB = -0.265                                                          # height of the blades
R0, R1 = 0.170, 0.660                                                # a blade reaches from here to here

def _blade(k, i, wood):
    x = np.linspace(0, 1, 9); half = 0.052 + 0.016 * x ** 0.8; pts = [(R0 + (R1 - R0 - 0.034) * t, -h) for t, h in zip(x, half)]; c = R1 - 0.034; h = half[-1]
    pts += [(c + 0.034 * math.sin(a), -h + 0.034 * (1 - math.cos(a))) for a in (0.4, 0.8, 1.2, 1.5708)] + [(c + 0.034 * math.sin(a), h - 0.034 * (1 - math.cos(a))) for a in (1.5708, 1.2, 0.8, 0.4)] + [(R0 + (R1 - R0 - 0.034) * t, h_) for t, h_ in zip(x[::-1], half[::-1])]
    b = hl.extrude("blade", pts, 0.0062, (0, 0, -0.0031), wood, None, 0.0012, 2, grain="x", seed=i * 5 + 2); P = [b]
    # bracket below the blade: a flat tongue with three screws, bent up to the motor
    iron = k.m("liv_bronze"); P.append(hl.extrude("iron", [(0.108, -0.013), (0.150, -0.013), (0.176, -0.034), (0.224, -0.036), (0.252, -0.012), (0.256, 0), (0.252, 0.012), (0.224, 0.036), (0.176, 0.034), (0.150, 0.013), (0.108, 0.013)], 0.0032, (0, 0, -0.0063), iron, None, 0.0008, 1)); P += [hl.screw(k.ctx, "screw", 0.0042, (a, y, -0.0064), iron, axis="-z") for a, y in ((0.200, -0.024), (0.200, 0.024), (0.238, 0))]
    # dust: a strip of 4 to 10 mm along the front edge, never as wide twice, wiped off for a hand's width where somebody has stopped the blade
    edge = lambda q: 0.052 + 0.016 * max(0.0, min(1.0, (q - R0) / (R1 - R0 - 0.034))) ** 0.8; cut = (0.0, 0.0, 0.47, 0.0, 0.36)[i]
    for a, b_ in (((0.225 + 0.012 * i, cut - 0.030), (cut + 0.052, 0.618)) if cut else ((0.215 + 0.010 * i, 0.612 - 0.007 * i),)):
        q = np.linspace(a, b_, 9); wide = [0.0040 + 0.0060 * abs(math.sin(j * 1.9 + i * 2.3)) * (0 < j < 8) for j in range(9)]; P.append(k.c(hl.extrude("dust", [(float(u), -edge(u) + 0.0011) for u in q] + [(float(u), -edge(u) + 0.0011 + v) for u, v in zip(q[::-1], wide[::-1])], 0.0007, (0, 0, 0.0029), None, None, 0, 1), "grey"))
    if i == 3: s = hl.cyl("star", 0.0130, 0.0003, (0.470, -0.010, -0.0034), None, None, 0, 20); bake(s); k.art(s, "st_star", "-z", faces=lambda n, c: np.ones(len(n), bool)); P.append(s)
    P = [bake(p) for p in P]; o = hl.join(P, "blade"); droop = [0.0, 0.10, -0.12, 0.38, 0.05][i]                                  # one bracket has given a little
    return spin(o, (-12, 0, 0)), droop

def build(ctx, seed=0, speed=1, string=0.19):
    k = K(ctx, seed); root = ctx.root("ceiling_fan"); br, wood = k.m("liv_bronze"), k.m("oak_furniture"); P = [hl.lathe("canopy", [(0, -0.056), (0.022, -0.056), (0.034, -0.052), (0.052, -0.036), (0.066, -0.016), (0.0705, -0.004), (0.0710, 0)], mat=br, n=56), hl.cyl("rod", 0.0095, 0.115, (0, 0, -0.168), br, None, 0.0005, 24), hl.lathe("collar", [(0.0096, -0.156), (0.021, -0.156), (0.023, -0.166), (0.026, -0.174), (0.0096, -0.174)], mat=br, n=28)]
    P += [hl.screw(ctx, "screw", 0.0030, (0.0715 * math.cos(a), 0.0715 * math.sin(a), -0.0100), br, axis="x") for a in (0.0,)]
    # switch housing under the motor stands still, with a cap and a nut
    P.append(hl.lathe("hub", [(0.030, ZB - 0.030), (0.050, ZB - 0.030), (0.053, ZB - 0.036), (0.053, ZB - 0.068), (0.050, ZB - 0.076), (0.034, ZB - 0.088), (0.012, ZB - 0.0935), (0.0070, ZB - 0.0980), (0.0060, ZB - 0.1060), (0, ZB - 0.1085)], mat=br, n=48)); join_at([bake(p) for p in P], "hanger", root); ctx.col(root, (0.13, 0.13, 0.055), (0, 0, -0.0275)); ctx.col(root, (0.022, 0.022, 0.12), (0, 0, -0.115)); ctx.col(root, (0.094, 0.094, 0.080), (0, 0, ZB - 0.068))
    e = hl.empty("rotor", (0, 0, ZB), root, (0, 0, 23)); ctx.hs(e, {"joint": "rotary", "axis": "-z", "min": 0, "max": 360, "endless": True, "part": "rotor", "name": "fan", "feel": "generic", "mass": 5.2, "friction": 0.25, "damping": 0.22})
    Q = [hl.lathe("motor", [(0.0240, 0.090), (0.060, 0.090), (0.096, 0.082), (0.1130, 0.066), (0.1180, 0.046), (0.1180, 0.010), (0.1150, 0.002), (0.1080, -0.005), (0.108, -0.0165), (0.098, -0.024), (0.0560, -0.0275), (0.0310, -0.0275)], mat=br, n=72), hl.lathe("band", [(0.1180, 0.034), (0.1192, 0.0345), (0.1192, 0.0385), (0.1180, 0.039)], mat=k.m("liv_brass"), n=72)]
    for i in range(5):
        b, droop = _blade(k, i, wood); spin(b, (0, droop, 72 * i), (0, 0, 0.0)); Q.append(b); a = RAD(72 * i); c = math.cos(a), math.sin(a); L = R1 - R0; m = (R0 + R1) / 2; ctx.col(e, (L, 0.128, 0.014), (m * c[0], m * c[1], 0), (-12, 0, 72 * i))
    join_at([bake(q) for q in Q], "rotor", e); [ctx.col(e, (0.200, 0.200, 0.100), (0, 0, 0.035), (0, 0, r)) for r in (0, 45)]
    # chain out of the side of the switch housing; its beads hang in an empty that swings
    ang = RAD(-62); x, y, z = 0.0535 * math.cos(ang), 0.0535 * math.sin(ang), ZB - 0.060; c = hl.empty("chain", (x, y, z), root); ctx.hs(c, {"joint": "press", "axis": "-z", "depth": 0.018, "part": "chain", "name": "fan chain", "feel": "button"}); s = hl.empty("beads", (0, 0, 0), c); ctx.hs(s, {"part": "beads"})
    B = [hl.sphere("bead", 0.00135, (0, 0, -0.0036 * i), br, None, 6) for i in range(38)]; low_ = -0.0036 * 38; B.append(hl.lathe("bell", [(0, low_ - 0.010), (0.0032, low_ - 0.010), (0.0036, low_ - 0.004), (0.0016, low_ + 0.0010), (0, low_ + 0.0010)], mat=br, n=12))
    if string:
        t = low_ - 0.0095; r = k.r; pts = [(0.0010 * math.sin(i * 1.3) * (i < 8), 0.0010 * math.cos(i * 1.7) * (i < 8), t - string * i / 8) for i in range(9)]; st = hl.tube("string", hl.catmull(pts, 3), 0.0010, n=6); w = hl.lathe("wood", [(0.0012, 0), (0.0062, 0.0014), (0.0088, 0.0060), (0.0088, 0.0090), (0.0062, 0.0136), (0.0012, 0.0150)], (0, 0, t - string - 0.0150), n=18); fr = [hl.tube("end", [(0, 0, t - string - 0.0145), (0.0022 * q, 0.0010, t - string - 0.030), (0.0034 * q, 0.0018 * q, t - string - 0.043)], 0.0007, n=5) for q in (-1, 1)]; B += [k.chip(bake(o), "teal") for o in (st, *fr)] + [k.chip(bake(w), "sun")]; low_ = t - string - 0.045
    join_at([bake(b) for b in B], "beads", s); ctx.col(c, (0.012, 0.012, -low_), (0, 0, low_ / 2)); return ctx.hs(root, {"behavior": "ceiling_fan", "name": "ceiling fan", "speed": speed})
