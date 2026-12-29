"""Tools and hardware of the step and the swing (Torvik, Ridgeway). kind:
driver (Torvik impact driver, works like the drill; stands on its battery, LIE lays it down; in the chuck sits a spade bit, the wrong one: these screws want a star bit), bit (the right star bit, 50 mm), bits (small bit case, open, one place empty),
saw (Torvik circular saw 7 1/4, stands on its shoe with the guard closed), square (aluminium speed square 7 in), mount (swing mount: plate with four holes, bracket, eye; lies on its plate), lag (lag screw 90 mm), card (the opened card box of the mounts, empty, bent), spring (comfort spring of the swing).
Pictures come from the garage sheet (garage_common)."""
import math, sys
import hl
_G = f"{hl.ROOT}/blender/assets/garage"
if _G not in sys.path: sys.path.append(_G)
from garage_common import RAD, Matrix, assembler, ring_xy          # noqa: E402
META = {"id": "lg_tools", "size": [0.078, 0.268, 0.207], "room": "ext_house"}

def _battery(k, at=(0, 0, 0)):
    """The same 20 volt pack as in garage/bench_things: 116 long, 76 wide, 58 high."""
    i0 = len(k.parts); k.soft("#graphite", (0.076, 0.116, 0.044), (0, 0, 0.022), r=0.008, step=0.05, segs=2, dens=1.6); k.box("#torvik", (0.0775, 0.090, 0.012), (0, 0, 0.034), bev=0.003, dens=1.2); k.box("black", (0.054, 0.086, 0.016), (0, 0.006, 0.050), bev=0.003, dens=1.2); k.picture("#battery_badge", 0.050, 0.0192, (0, -0.0585, 0.019)); k.box("black", (0.022, 0.006, 0.014), (0, -0.0585, 0.040), bev=0.002); k.turn(Matrix.Translation(at), i0)

LIE = (0.0416, 93.3)                                       # height and tilt about Y of the driver on its right side: battery (38.75 mm at z 0.040) and motor (radius 30.8 mm at z 0.176, badge 0.5) touch at once
def driver(k, **_):
    """Stands on its battery like the drill of garage/bench_things, chuck to -Y, axis 176 mm high; the layout lays it on its side with LIE. Works: drill_trigger, drill_chuck with the bit, empty bit."""
    _battery(k, (0, 0.012, 0)); g, o, za = "#graphite", "#torvik", 0.176; i0 = len(k.parts)
    k.lathe(g, [(0, -0.052), (0.0270, -0.052), (0.0295, -0.044), (0.0300, 0.012), (0.0280, 0.020), (0, 0.020)], (0, 0, za), axis="y", n=28, dens=2.4); k.lathe("steel_dark", [(0, 0.019), (0.0265, 0.019), (0.0265, 0.036), (0.0210, 0.056), (0.0165, 0.060), (0, 0.060)], (0, 0, za), axis="y", n=26, dens=3.0); k.col_of(*k.parts[i0:])          # motor, hammer case
    k.lathe(o, [(0.0296, -0.030), (0.0308, -0.028), (0.0308, 0.004), (0.0296, 0.006)], (0, 0, za), axis="y", n=28)
    k.loft(g, [[(x, y + cy, z) for x, y, _z in ring_xy(w, d, 0, None, 5)] for z, w, d, cy in ((0.056, 0.060, 0.086, 0.010), (0.066, 0.050, 0.068, 0.008), (0.080, 0.035, 0.050, 0.004), (0.110, 0.033, 0.048, 0.002), (0.138, 0.037, 0.054, 0.000), (0.156, 0.042, 0.062, 0.000))], angle=70)
    for s in (-1, 1): k.picture("#drill_badge", 0.050, 0.0147, (s * 0.0313, 0.010, za + 0.002), (0, 0, 90 * s))
    k.box("black", (0.0405, 0.012, 0.008), (0, -0.006, 0.151), bev=0.002)          # direction key
    t = k.child("drill_trigger", (0, -0.026, 0.137)); t.box(o, (0.016, 0.014, 0.030), (0, 0, 0), (8, 0, 0), bev=0.004); t.joint(joint="press", axis="y", depth=0.005, name="trigger", feel="button", part="drill_trigger")
    c = k.child("drill_chuck", (0, -0.058, za)); c.lathe("steel_brushed", [(0, 0), (0.0098, 0), (0.0104, 0.004), (0.0104, 0.016), (0.0092, 0.019), (0, 0.019)], axis="y", n=20); i1 = len(c.parts)          # quick chuck, in it a spade bit 3/4 in, turned as it stopped
    c.rod("steel", (0, -0.016, 0), (0, -0.108, 0), 0.0032, 6); c.extrude("steel", [(-0.0095, 0.0), (0.0095, 0.0), (0.0095, -0.021), (0.0088, -0.021), (0.0014, -0.024), (0.0, -0.034), (-0.0014, -0.024), (-0.0088, -0.021), (-0.0095, -0.021)][::-1], 0.0017, (0, -0.106, -0.00085), bev=0.0003, segs=1); c.turn(Matrix.Rotation(RAD(38), 4, "Y"), i1)
    c.joint(joint="rotary", axis="-y", min=-3600000, max=3600000, name="chuck", feel="generic", mass=0.05, friction=0.02, damping=0.05, part="drill_chuck")
    k.fx("bit", {"fx": "bit"}, (0, -0.198, za)); k.col((0.076, 0.116, 0.058), (0, 0.012, 0.029)); k.col((0.034, 0.050, 0.100), (0, 0.002, 0.106)); k.col((0.012, 0.112, 0.012), (0, -0.136, za)); k.done(1.62, "plastic", "impact driver", rest=None, com=(0, -0.004, 0.110), behavior="drill", grip={"rot": [0, 0, 0], "dist": 0.42, "right": 0.12, "up": -0.22, "upright": True})

def bit(k, **_):
    k.rod("steel_dark", (0, -0.025, 0), (0, 0.012, 0), 0.0033, 6); k.rod("yellow", (0, 0.004, 0), (0, 0.009, 0), 0.00352, 6); k.lathe("steel_dark", [(0, -0.018), (0.0033, -0.012), (0.0024, -0.004), (0.0024, 0.013), (0.0020, 0.016), (0, 0.016)][1:], (0, 0.009, 0), (0, 0, 180), axis="y", n=12); k.done(0.009, "metal", "star bit", collider="hull")

def bits(k, **_):
    """Case 118 x 62, two halves of 13 mm, opened flat to 118 x 126. Nine bits in rubber strips, one place empty."""
    L, w, h = 0.118, 0.062, 0.013; r = k.r
    for s, c in ((-1, "#graphite"), (1, "#graphite")):
        y = s * (w / 2 + 0.0015); k.box(c, (L, w, 0.0022), (0, y, 0.0011), bev=0.0008, segs=1)
        for q in (-1, 1): k.box(c, (L, 0.0022, h), (0, y + q * (w - 0.0022) / 2, h / 2), bev=0.0006, segs=1); k.box(c, (0.0022, w - 0.004, h), (q * (L - 0.0022) / 2, y, h / 2), bev=0.0006, segs=1)
    k.rod("black", (-0.034, 0, 0.0052), (0.034, 0, 0.0052), 0.0024, 8); k.box("#torvik", (0.024, 0.0045, 0.010), (0, -w - 0.0028, 0.0068), bev=0.0012)
    k.box("rubber", (L - 0.012, 0.016, 0.0070), (0, -w / 2 - 0.0015, 0.0057), bev=0.001, segs=1); k.box("rubber", (L - 0.012, 0.010, 0.0060), (0, w / 2 + 0.010, 0.0052), bev=0.001, segs=1)
    for i in range(10):
        if i == 6: continue                                                                                                                                    # its bit lies on the deck
        x = -0.045 + 0.010 * i; y = -w / 2 - 0.0015; a = r.uniform(-1.2, 1.2); e = (0.0, 0.004, 0.002, 0.0, 0.007, 0, 0.0, 0.001, 0.004, 0.0)[i]; k.rod("steel_dark", (x, y - 0.013 + e, 0.0098), (x + 0.012 * RAD(a), y + 0.012 + e, 0.0098), 0.0031, 6); k.rod("steel_dark", (x + 0.012 * RAD(a), y + 0.012 + e, 0.0098), (x, y + 0.018 + e, 0.0098), 0.0018, 8)
    for x, d in ((-0.040, 0.0052), (-0.020, 0.0040), (0.004, 0.0030)): k.rod("steel", (x, w / 2 - 0.018, 0.0104), (x, w / 2 + 0.026, 0.0104), d / 2 + 0.0008, 10)
    k.cyl("steel", 0.0055, 0.034, (0.034, w / 2 + 0.024, 0.0110), axis="y", n=14, bev=0.0006)
    k.col((L, 2 * w + 0.003, 0.0022), (0, 0, 0.0011)); k.col((L, w, h - 0.0022), (0, -w / 2 - 0.0015, 0.0022 + (h - 0.0022) / 2)); k.col((L, w, h - 0.0022), (0, w / 2 + 0.0015, 0.0022 + (h - 0.0022) / 2)); k.done(0.23, "plastic", "bit case")

def saw(k, **_):
    """Shoe 285 x 140 x 3 (x to the right, front -Y). Blade side is left (x < 0), the motor lies across to the right. Blade 184 mm, set to its shallowest: the guard ends at the shoe."""
    g, o = "#graphite", "#torvik"; zb, R = 0.0935, 0.092; yb = -0.020; xb = -0.030
    k.box("steel", (0.140, 0.285, 0.0030), (0, 0, 0.0015), bev=0.0009, segs=1); k.box("steel", (0.0030, 0.285, 0.010), (-0.0685, 0, 0.006), bev=0.0009, segs=1)
    ring = [(R * 1.055 * math.cos(RAD(a)) , R * 1.055 * math.sin(RAD(a))) for a in range(0, 181, 12)]; up = [(-(y), z) for y, z in ring] ; P = [(yb + y, zb + z) for y, z in up] + [(yb + 0.097, 0.0032), (yb - 0.097, 0.0032)]; P = P if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) > 0 else P[::-1]
    k.extrude(o, P, 0.030, (xb - 0.015, 0, 0), plane="yz", bev=0.0040, segs=2, dens=1.4); k.picture("#drill_badge", 0.084, 0.0247, (xb - 0.0154, yb, zb + 0.046), (0, 0, -90)); k.cyl("steel", 0.024, 0.006, (xb - 0.015, yb, zb), (0, 180, 0), axis="x", n=26); k.cyl("steel_dark", 0.0085, 0.006, (xb - 0.021, yb, zb), (0, 180, 0), axis="x", n=6, bev=0.0006)          # upper guard with its badge, clamp of the blade
    k.lathe(g, [(0, 0), (0.0480, 0), (0.0500, 0.004), (0.0480, 0.060), (0.0420, 0.092), (0.0360, 0.098), (0, 0.098)], (xb + 0.015, yb + 0.004, zb + 0.006), axis="x", n=30, dens=3.0)          # motor
    for i in range(5): k.box("black", (0.0030, 0.030, 0.0030), (xb + 0.1125, yb + 0.004, zb - 0.010 + 0.0080 * i), bev=0)
    k.tube(g, [(0.004, yb + 0.030, zb + 0.080), (0.004, yb + 0.088, zb + 0.092), (0.004, yb + 0.150, zb + 0.050), (0.004, yb + 0.158, zb + 0.002), (0.004, yb + 0.120, zb - 0.030), (0.004, yb + 0.070, zb - 0.030)], 0.0170, 12, smooth=4, scale=None)          # D handle
    k.box(o, (0.014, 0.012, 0.030), (0.004, yb + 0.123, zb + 0.040), (-24, 0, 0), bev=0.004); k.tube("rubber", [(-0.014, yb - 0.058, zb + 0.066), (0.002, yb - 0.090, zb + 0.108), (0.004, yb - 0.062, zb + 0.130)], 0.0145, 12, smooth=4)          # trigger, front grip
    i0 = len(k.parts); _battery(k); k.turn(Matrix.Translation((0.062, yb + 0.112, 0.082)) @ Matrix.Rotation(RAD(-90), 4, "Y"), i0)          # pack on the right of the handle
    k.box(g, (0.060, 0.070, 0.050), (0.022, yb + 0.086, 0.082), bev=0.008); k.box("steel", (0.030, 0.004, 0.060), (0.020, 0.120, 0.032), (0, 0, 0), bev=0.0006, segs=1); k.cyl("black", 0.011, 0.016, (0.020, 0.120, 0.046), axis="y", n=8, bev=0.002)          # block of the pack, depth bracket with its knob
    k.col((0.140, 0.285, 0.0100), (0, 0, 0.0050)); k.col((0.036, 0.196, 0.180), (xb - 0.003, yb, 0.100)); k.col((0.098, 0.096, 0.096), (xb + 0.064, yb + 0.004, zb + 0.006)); k.col((0.058, 0.090, 0.130), (0.010, yb + 0.125, 0.105)); k.done(3.90, "metal", "circular saw", com=(-0.004, 0.012, 0.085), friction=0.5)

def square(k, **_):
    """Speed square: right triangle, legs 180, 3 mm; along one leg a 22 mm fence. Lies on its face."""
    a = 0.180; c = -a / 3; P = [(c, c), (c + a, c), (c, c + a)]; q = lambda x, y: (c + x, c + y); H = [[q(0.036, 0.036), q(0.036, 0.098), q(0.098, 0.036)], [q(0.018, 0.026), q(0.018, 0.122), q(0.0205, 0.122), q(0.0205, 0.026)]]
    k.extrude("#alu", P, 0.0032, (0, 0, 0), bev=0.0006, segs=1, holes=H); k.box("#alu", (0.0045, a - 0.004, 0.022), (c + 0.00225, c + a / 2, 0.0016), bev=0.0010, segs=1)
    for i in range(1, 7): x = c + 0.0254 * i; k.box("dark_grey", (0.0005, 0.010 if i % 2 else 0.014, 0.0002), (x, c + 0.006, 0.0033), bev=0)
    for i in range(1, 7): t = i / 7; x, y = c + a * t, c + a * (1 - t); k.box("dark_grey", (0.0005, 0.011, 0.0002), (x - 0.0045, y - 0.0045, 0.0033), (0, 0, -45), bev=0)
    k.col((0.0045, a, 0.022), (c + 0.00225, c + a / 2, 0.0016)); k.col((a * 0.90, 0.034, 0.0032), (c + a * 0.45, c + 0.017, 0.0016)); k.col((0.034, a * 0.80, 0.0032), (c + 0.017, c + a * 0.40, 0.0016)); k.col((0.205, 0.022, 0.0032), (c + a / 2 - 0.012, c + a / 2 - 0.012, 0.0016), (0, 0, -45)); k.done(0.31, "metal_thin", "speed square", rest="lie")

def mount(k, **_):
    """Ceiling mount for 600 lb: plate 100 x 55 x 5, two ears, a bolt, the eye turned to one side. Lies on its plate as he took it out of the box."""
    P = hl.rounded_rect(0.100, 0.055, 0.010, 5); H = [[(x + 0.0055 * math.cos(a), y + 0.0055 * math.sin(a)) for a in [2 * math.pi * i / 12 for i in range(12)]] for x in (-0.038, 0.038) for y in (-0.016, 0.016)]; k.extrude("black_enamel", P, 0.005, (0, 0, 0), bev=0.0010, segs=1, holes=H, dens=7.8)
    for s in (-1, 1): k.extrude("black_enamel", [(-0.017, 0.0), (0.017, 0.0), (0.0125, 0.034), (0.0060, 0.041), (-0.0060, 0.041), (-0.0125, 0.034)], 0.0045, (s * 0.0135 - 0.00225, 0, 0.0045), plane="yz", bev=0.0008, segs=1, dens=7.8)
    k.cyl("zinc_screw", 0.0042, 0.046, (0, 0, 0.0325), axis="x", n=14, origin="center"); k.cyl("zinc_screw", 0.0078, 0.005, (0.0158, 0, 0.0325), axis="x", n=6, bev=0.0006); k.cyl("zinc_screw", 0.0078, 0.006, (-0.0158, 0, 0.0325), (0, 180, 0), axis="x", n=6, bev=0.0006); k.cyl("aged_white", 0.0105, 0.021, (0, 0, 0.0325), axis="x", n=20, origin="center")          # bolt, nut, nylon bush
    k.tube("zinc_screw", [(0, -0.0079 + 0.0235 * math.sin(a), 0.0338 + 0.0235 * math.cos(a)) for a in [2 * math.pi * i / 22 for i in range(22)]], 0.0050, 9, closed=True)          # the ring round the bush (inside radius 18.5 against 10.5): it stands on the plate and has fallen to the front
    k.col((0.100, 0.055, 0.005), (0, 0, 0.0025)); k.col((0.034, 0.034, 0.039), (0, 0, 0.0245)); k.done(0.41, "metal", "swing mount")

def lag(k, **_):
    k.cyl("zinc_screw", 0.0075, 0.0055, (0, 0.045, 0), axis="y", n=6, bev=0.0006); k.cyl("zinc_screw", 0.0100, 0.0016, (0, 0.0395, 0), axis="y", n=18, bev=0.0004); k.rod("zinc_screw", (0, 0.040, 0), (0, 0.004, 0), 0.0040, 10); L = [(0.0029 + (0.0013 if i % 2 else 0), 0.0 + i * 0.0014) for i in range(33)]; k.lathe("zinc_screw", [(0, -0.0002)] + L + [(0.0004, 0.0530), (0, 0.0532)], (0, 0.005, 0), axis="y", n=9); k.done(0.052, "metal", "lag screw", collider="hull", rest="lie")

def card(k, **_):
    """Flat box 150 x 110 x 45 of the mounts, torn open on the right, lies on its back."""
    w, d, h, t = 0.150, 0.110, 0.045, 0.0008; k.box("kraft_paper", (w, d, t), (0, 0, t / 2), bev=0, segs=1)
    for s in (-1, 1): k.box("kraft_paper", (w, t, h), (0, s * (d - t) / 2, h / 2), bev=0, segs=1)
    k.box("kraft_paper", (t, d - 2 * t, h), (-(w - t) / 2, 0, h / 2), bev=0, segs=1); k.box("kraft_paper", (w, d, t), (0, 0, h - t / 2), bev=0, segs=1); k.box("red", (w * 0.999, 0.026, 0.0004), (0, 0.036, h + 0.0002), bev=0)
    k.text("cream", "RIDGEWAY", 0.0150, (0, 0.0365, h + 0.0005), (0, 0, 0), 0.0002); k.text("dark_grey", "SWING HOOKS", 0.0135, (0, 0.004, h + 0.0002), (0, 0, 0), 0.0002); k.text("dark_grey", "set of 2, holds 600 lb", 0.0080, (0, -0.014, h + 0.0002), (0, 0, 0), 0.0002); k.text("dark_grey", "into the joist, not the board", 0.0062, (0, -0.031, h + 0.0002), (0, 0, 0), 0.0002)
    k.box("kraft_paper", (0.034, d - 0.004, t), (w / 2 + 0.0145, 0, h - 0.0115), (0, 38, 0), bev=0, segs=1); k.box("kraft_paper", (0.030, 0.040, t), (w / 2 + 0.0120, -0.030, 0.0076), (0, -28, 0), bev=0, segs=1)          # flaps
    k.col((w, d, 0.0016), (0, 0, 0.0008)); k.col((w, d, 0.0016), (0, 0, h - 0.0008)); k.col((0.0016, d, h), (-(w - 0.0016) / 2, 0, h / 2)); [k.col((w, 0.0016, h), (0, s * (d - 0.0016) / 2, h / 2)) for s in (-1, 1)]; k.done(0.045, "cardboard", "box of the swing hooks")

def spring(k, **_):
    """Comfort spring, 130 mm between the hooks, wire 7 mm; lies."""
    n, R, L = 11, 0.0190, 0.088; k.tube("zinc_screw", [(R * math.cos(2 * math.pi * i / 14), -L / 2 + L * i / (14 * n), R * math.sin(2 * math.pi * i / 14)) for i in range(14 * n + 1)], 0.0034, 6, dens=4.0)
    for s in (-1, 1): k.tube("zinc_screw", [(R if s < 0 else R * math.cos(0), s * L / 2, 0), (0.010, s * (L / 2 + 0.010), 0), (0.0, s * (L / 2 + 0.012), 0), (-0.012, s * (L / 2 + 0.024), 0), (0, s * (L / 2 + 0.038), 0), (0.012, s * (L / 2 + 0.026), 0), (0.008, s * (L / 2 + 0.016), 0)], 0.0034, 7, smooth=3, dens=4.0)
    k.done(0.24, "metal", "spring of the swing", collider="hull")

build = assembler({"driver": driver, "bit": bit, "bits": bits, "saw": saw, "square": square, "mount": mount, "lag": lag, "card": card, "spring": spring})
