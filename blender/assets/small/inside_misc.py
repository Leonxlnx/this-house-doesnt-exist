"""Odds and ends of a junk drawer, a console, a film cupboard. kind: stamps (sheet, some gone), waste_bags (roll in its holder), birthday (candle box), tealight (n: burnt), taper (n), super_glue, felt_pads, padlock (key in it), ticket, manual (n), mint_tin,
carabiner, magnet (n), adapter, remote_old (n, back cover missing on odd n), film (n 0..3, lies, spine to the front), disc (paper sleeve), album (n), camera, console (old games console), binder (n), whistle, string (ball of kitchen string), timer (egg timer), tag_ring (dog tag), shoe_polish."""
import math
import hl
import st_common as st
from inside_parts import assembler
META = {"id": "inside_misc", "size": [0.10, 0.06, 0.02], "room": "f1_kitchen"}

def stamps(k, **_): k.print_flat("$stamps", 0.090, 0.0620, h=0.0008, curl=0.0020); k.slim(0.090, 0.062, 0.0022); k.done(0.002, "paper", "stamps")
def ticket(k, n=0, **_): k.print_flat("$ticket", 0.0900, 0.0400, h=0.0010, curl=0.0016); k.picture("$ticket", 0.0900, 0.0400, (0.004, 0.0020, 0.0005), (-90, 0, 0)); k.slim(0.090, 0.042, 0.0022); k.done(0.002, "paper", "cinema tickets")

def waste_bags(k, n=0, **_):
    c = ["green", "$coral", "$navy"][n % 3]; r = 0.0165; k.lathe(c, [(0, 0), (r - 0.002, 0), (r, 0.002), (r, 0.0600), (r - 0.002, 0.0620), (0, 0.0620)], (-0.031, 0, r), axis="x", n=16); k.box("dark_grey", (0.0440, 0.0040, 0.0020), (0, -r + 0.0010, r * 0.9), (70, 0, 0), bev=0, segs=1); k.film(0.040, 0.020, (0, -r - 0.004, 0.0060), 4, 2, 0.004, "@dt_film"); k.done(0.042, "plastic", "dog waste bags", collider="hull")

def birthday(k, **_):
    w, d, h = 0.080, 0.0510, 0.0160; k.box("$paper", (w, d, h), (0, 0, h / 2), bev=0.0006, segs=1); k.picture("$birthday", w - 0.0016, d - 0.0016, (0, 0, h + 0.00025), (-90, 0, 0)); cs = ["sky", "yellow", "red"]
    for i in range(3): k.cyl(cs[i], 0.0026, 0.0220, (w / 2 - 0.0195 + 0.001 * i, -0.012 + 0.0095 * i, 0.0040 + 0.003 * (i % 2)), axis="x", n=8, bev=0.0003)
    k.col((w, d, h), (0, 0, h / 2)); k.done(0.022, "cardboard", "birthday candles")

def tealight(k, n=0, **_):
    k.lathe("$foil_plain", [(0, 0.0), (0.0180, 0.0), (0.0188, 0.0010), (0.0190, 0.0158), (0.0194, 0.0162), (0.0186, 0.0164), (0.0182, 0.0040), (0, 0.0040)], n=20); z = [0.0135, 0.0060, 0.0140][n % 3]; k.lathe("$cotton", [(0, 0.0042), (0.0179, 0.0042), (0.0181, z + 0.0010), (0.0150, z), (0.0030, z - (0.0010 if n % 3 == 1 else 0)), (0, z)], n=18, dens=0.9); k.cyl("$paper" if n % 3 != 1 else "black", 0.0008, 0.0060, (0, 0, z - 0.001), (8, 0, 0), n=5, bev=0); k.col((0.0380, 0.0380, 0.0160), (0, 0, 0.0080), kind="cylinder"); k.done(0.014, "metal_thin", "tea light")

def taper(k, n=0, **_):
    c = ["$paper", "$burgundy", "sage"][n % 3]; L = [0.196, 0.196, 0.120][n % 3]; b = 0.0030 if n % 3 != 2 else 0.0; S = [(0, 0.0), (0.0108, 0.0004), (0.0110, 0.004), (0.0102, 0.6 * L), (0.0088, 0.92 * L), (0.0050, 0.985 * L), (0, L)]; k.lathe(c, S, (0, L / 2, 0.0110), axis="y", n=12); k.bend(lambda P: P + [b, 0, 0] * (1 - (P[:, 1:2] / (L / 2)) ** 2)); k.cyl("$paper", 0.0009, 0.0070, (0, -L / 2 + 0.001, 0.0112), (0, 0, 6), axis="y", n=5, bev=0); k.done(0.060 * L / 0.196, "plastic", "candle", collider="hull", restitution=0.18)

def super_glue(k, **_):
    k.loft("$paper", [[(a * math.cos(q), y, 0.0080 + b * math.sin(q)) for q in [2 * math.pi * i / 12 for i in range(12)]] for y, a, b in ((-0.040, 0.0095, 0.0006), (-0.036, 0.0095, 0.0010), (-0.010, 0.0082, 0.0052), (0.014, 0.0074, 0.0074), (0.020, 0.0030, 0.0030))], angle=60); k.box("$coral", (0.0120, 0.0240, 0.0004), (0, -0.0060, 0.0142), (9, 0, 0), bev=0, segs=1); k.cyl("red", 0.0052, 0.0300, (0, 0.0470, 0.0080), axis="y", r2=0.0064, n=10, bev=0.0004); k.done(0.007, "plastic", "super glue", collider="hull")

def felt_pads(k, **_):
    k.box("$paper", (0.100, 0.060, 0.0008), (0, 0, 0.0005), bev=0, segs=1)
    for i in range(12):
        if i in (1, 2, 7): continue
        k.cyl("bristle_tan", 0.0085, 0.0028, (-0.0360 + 0.0240 * (i % 4), 0.0195 - 0.0195 * (i // 4), 0.0008), n=12, bev=0)
    k.slim(0.100, 0.060, 0.0034); k.done(0.008, "fabric", "felt pads")

def padlock(k, **_):
    k.box("brass", (0.0400, 0.0340, 0.0150), (0, -0.0180, 0.0080), bev=0.0022, segs=2); k.tube("chrome", [(-0.0130, -0.004, 0.0080), (-0.0130, 0.0170, 0.0080), (-0.0070, 0.0280, 0.0080), (0.0070, 0.0280, 0.0080), (0.0130, 0.0170, 0.0080), (0.0130, -0.004, 0.0080)], 0.0032, n=8, fillet=0.006); k.cyl("steel_dark", 0.0050, 0.0010, (0, -0.0350, 0.0080), axis="y", n=12, bev=0); k.box("chrome", (0.0070, 0.0110, 0.0016), (0, -0.0400, 0.0080), (0, 34, 0), bev=0.0002, segs=1); k.done(0.145, "metal", "padlock", collider="hull")

def manual(k, n=0, **_):
    w, d, h = 0.138, 0.198, 0.0052; k.box("$paper", (w, d, h), (0, 0, h / 2), bev=0.0006, segs=1); k.picture("$manual", w, d, (0, 0, h + 0.0012), (-90, 0, 0), 4, 3, lambda P: P - [0, 1, 0] * (0.0034 * (max(P[:, 0]) and (P[:, 0:1] / (w / 2)).clip(0, 1) ** 3) * (P[:, 2:3] < 0))); k.col((w, d, 0.0060), (0, 0, 0.0030)); k.done(0.085, "paper", "user manual")

def mint_tin(k, n=0, **_):
    c = ["red_enamel", "white_enamel"][n % 2]; R = lambda e, z: [(x * e, y * e, z) for x, y in hl.rounded_rect(0.0940, 0.0590, 0.0100, 3)]; k.loft(c, [R(0.985, 0), R(1.0, 0.0010), R(1.0, 0.0150)], caps=True); k.loft(c, [R(1.012, 0.0110), R(1.012, 0.0195), R(0.985, 0.0212)]); k.box("$paper", (0.0560, 0.0260, 0.0003), (0, 0, 0.0213), (0, 0, 0), bev=0, segs=1); k.col((0.094, 0.059, 0.0210), (0, 0, 0.0105)); k.done(0.052, "metal_thin", "mint tin")

def carabiner(k, n=0, **_):
    c = ["$coral", "sky", "steel"][n % 3]; k.tube(c, [(-0.012, -0.028, 0.0045), (-0.0165, 0.010, 0.0045), (-0.010, 0.032, 0.0045), (0.008, 0.033, 0.0045), (0.0165, 0.018, 0.0045)], 0.0040, n=7, smooth=3); k.tube(c, [(-0.012, -0.028, 0.0045), (0.000, -0.034, 0.0045), (0.011, -0.026, 0.0045), (0.0125, -0.014, 0.0045)], 0.0040, n=7, smooth=3); k.tube("steel", [(0.0125, -0.014, 0.0045), (0.0165, 0.018, 0.0045)], 0.0030, n=7); k.done(0.022, "metal", "carabiner", collider="hull")

def magnet(k, n=0, **_):
    c = ["black", "red", "$gold", "sky"][n % 4]; r = [0.0120, 0.0100, 0.0090, 0.0120][n % 4]; k.lathe(c, [(0, 0), (r - 0.0008, 0), (r, 0.0008), (r, 0.0052), (r - 0.0014, 0.0070), (0, 0.0076)], n=16); k.col((2 * r, 2 * r, 0.0074), (0, 0, 0.0037), kind="cylinder"); k.done(0.008, "plastic", "magnet")

def adapter(k, **_):
    k.box("white", (0.0420, 0.0300, 0.0360), (0, 0.0040, 0.0180), bev=0.0030, segs=1); k.box("dark_grey", (0.0022, 0.0004, 0.0080), (-0.0063, -0.0112, 0.0200), bev=0, segs=1); k.box("dark_grey", (0.0022, 0.0004, 0.0070), (0.0063, -0.0112, 0.0200), bev=0, segs=1); [k.box("brass", (0.0015, 0.0160, 0.0063), (s * 0.0063, 0.0260, 0.0180), (0, 0, 0), bev=0, segs=1) for s in (-1, 1)]; k.done(0.038, "plastic", "plug adapter", collider="hull")

def remote_old(k, n=0, **_):
    """Bigger and older than living/remote: rounded back, many rubber buttons, some rubbed blank; odd n lies face down and has lost its battery cover."""
    c = ["dark_grey", "black", "aged_white"][n % 3]; w, L, h = [(0.046, 0.176, 0.019), (0.050, 0.158, 0.021), (0.042, 0.140, 0.017)][n % 3]; k.loft(c, [[(x, y, z) for x, y in hl.rounded_rect(w * e, L * (1 - (1 - e) * w / L), 0.010, 3)] for z, e in ((0.0, 0.62), (0.0035, 0.90), (h * 0.45, 1.0), (h - 0.0015, 0.97), (h, 0.93))]); q = 5 if n % 3 != 2 else 3; cols = 3
    if n % 2 == 0:
        k.cyl("red", 0.0034, 0.0016, (-w * 0.28, L / 2 - 0.013, h), n=8, bev=0.0004); k.lathe("rubber", [(0.0050, 0.0), (0.0052, 0.0014), (0.0110, 0.0016), (0.0114, 0.0)], (0, 0.018, h), n=16, dens=0)
        for i in range(q):
            for j in range(cols): k.box(["rubber", "grey", "rubber"][(i + j) % 3 if i == 0 else 0], (w * 0.17, 0.0056, 0.0018), ((j - 1) * w * 0.27, -0.012 - i * 0.0115, h + 0.0006), bev=0.0005, segs=1)
        for j in (-1, 1): k.box("grey", (w * 0.16, 0.0130, 0.0020), (j * w * 0.30, 0.044, h + 0.0007), bev=0.0006, segs=1)
    else:
        i0 = 0; k.turn(st.Matrix.Rotation(math.pi, 4, "Y"), i0); k.turn(st.Matrix.Translation((0, 0, h)), i0); z = h; k.box("black", (w * 0.52, 0.0560, 0.0030), (0, -L * 0.18, z - 0.0012), bev=0, segs=1); k.cyl("$gold", 0.0062, 0.0480, (0, -L * 0.18 + 0.024, z - 0.0040), axis="y", n=10, bev=0.0005); k.box("steel", (0.0080, 0.0010, 0.0060), (0, -L * 0.18 + 0.0275, z - 0.0010), bev=0, segs=1)
    k.done(0.098, "plastic", "old remote control", collider="hull")

def film(k, n=0, **_):
    """Film case lying on its back: the picture (273 x 184 mm: back, spine, front) is wrapped round it; spine towards -Y, title up."""
    w, d, t = 0.190, 0.135, 0.0145; k.box("black", (w, d, t), (0, 0, t / 2), bev=0.0016, segs=1); name = "$film_" + "abcd"[n % 4]
    def part(u0, u1, size, at, rot):
        k.picture(name, *size, at, rot); o = k.parts[-1]; uv = st.get_uv(o); from_x = uv[:, 0].min(); span = uv[:, 0].max() - from_x; uv[:, 0] = from_x + (uv[:, 0] - from_x) / span * span * (u1 - u0) + span * u0; st.set_uv(o, uv)
    e = 0.0003; part(0.530, 0.996, (0.1270, 0.1840), (0, 0.0020, t + e), (-90, 0, -90)); part(0.478, 0.524, (0.0135, 0.1840), (0, -d / 2 - e, t / 2), (0, 90, 0)); part(0.004, 0.470, (0.1270, 0.1840), (0, 0.0020, -e * 0.5), (90, 0, 90))
    k.col((w, d, t), (0, 0, t / 2)); k.done(0.098, "plastic", ["Cold Creek Station", "Captain Pelican 2: Low Tide", "The Longest Penalty", "The Lighthouse Thief"][n % 4])

def disc(k, n=0, **_):
    k.box("$paper", (0.1250, 0.1250, 0.0010), (0, 0, 0.0008), bev=0, segs=1); k.cyl("@dt_film", 0.0500, 0.0002, (0, 0, 0.0014), n=24, bev=0); k.cyl("chrome", 0.0490, 0.0002, (0, 0, 0.0012), n=24, bev=0); k.cyl(["$coral", "sky"][n % 2], 0.0170, 0.0002, (0, 0, 0.00145), n=14, bev=0); k.slim(0.125, 0.125, 0.0022); k.done(0.020, "paper", "disc")

def album(k, n=0, **_):
    c = ["$burgundy", "@liv_linen_green", "@liv_leather_dark"][n % 3]; w, d, h = 0.260, 0.300, 0.0500
    for z in (0.0015, h - 0.0015): k.box(c, (w, d, 0.0030), (0, 0, z), (0, 0, 0 if z < 0.01 else 0.5), bev=0.0008, segs=1)
    k.box(c, (0.0030, d, h), (-w / 2 + 0.0015, 0, h / 2), bev=0.0008, segs=1); m = 7
    for i in range(m): k.box("$paper" if i % 3 else "grey", (w - 0.010 - 0.002 * (i % 2), d - 0.010 - 0.0015 * (i % 3), 0.0052), (0.0010 + 0.001 * (i % 3), 0, 0.0062 + i * 0.0062), (0, 0, k.r.uniform(-0.5, 0.5)), bev=0.0004, segs=1)
    k.box("$gold", (0.090, 0.0300, 0.0002), (0.010, 0.060, h + 0.0002), (0, 0, 0.5), bev=0, segs=1); k.col((w, d, h), (0, 0, h / 2)); k.done(1.60, "cardboard", "photo album")

def camera(k, **_):
    w, d, h = 0.1040, 0.0260, 0.0600; k.box("steel_brushed", (w, d, h), (0, 0.0050, h / 2), bev=0.0045, segs=2); k.box("black", (w - 0.004, d + 0.0010, 0.0300), (0, 0.0048, h * 0.46), bev=0.002, segs=1); k.lathe("dark_grey", [(0, 0.0), (0.0270, 0.0), (0.0270, 0.0060), (0.0230, 0.0064), (0.0230, 0.0110), (0.0200, 0.0114), (0.0180, 0.0070), (0, 0.0064)], (0.0060, -0.0080, 0.0290), axis="y", n=24); k.cyl("@dt_clear", 0.0170, 0.0008, (0.0060, -0.0160, 0.0290), axis="y", n=20, bev=0); k.box("white", (0.0170, 0.0010, 0.0080), (0.0340, -0.0084, 0.0520), bev=0.0002, segs=1); k.cyl("chrome", 0.0060, 0.0030, (-0.0300, 0.0050, h - 0.0004), n=12, bev=0.0006)
    k.tube("black", [(-0.0530, 0.0050, 0.0480), (-0.0560, -0.0010, 0.0300), (-0.0540, 0.0060, 0.0080), (-0.0500, 0.0190, 0.0024), (-0.0200, 0.0205, 0.0020)], 0.0014, n=5, smooth=3); k.col((w, d, h), (0, 0.0050, h / 2)); k.col((0.050, 0.012, 0.050), (0.0060, -0.013, 0.0290)); k.done(0.190, "plastic", "camera")

def console(k, **_):
    w, d, h = 0.260, 0.200, 0.0560; R = lambda e, z: [(x * e, y * e, z) for x, y in hl.rounded_rect(w, d, 0.014, 3)]; k.loft("dark_grey", [R(0.96, 0.0), R(1.0, 0.0040), R(1.0, 0.0260)]); k.loft("grey", [R(0.992, 0.0270), R(1.0, 0.0285), R(0.985, 0.0500), R(0.94, 0.0560)]); k.cyl("dark_grey", 0.0600, 0.0020, (0.020, 0.020, h - 0.0008), n=32, bev=0.0006); k.box("black", (0.200, 0.0010, 0.0160), (0, -d / 2 - 0.0002, 0.0140), bev=0, segs=1)
    for i in range(2): k.cyl("sky" if i else "red", 0.0070, 0.0024, (-0.095, -0.060 + 0.028 * i, h - 0.0012), n=14, bev=0.0006); k.box("rubber", (0.0340, 0.0012, 0.0090), (-0.055 + 0.075 * i, -d / 2 - 0.0008, 0.0140), bev=0, segs=1)
    k.tube("black", [(-0.110, d / 2, 0.012), (-0.120, d / 2 + 0.0006, 0.030), (-0.060, 0.070, h + 0.0040), (0.030, 0.060, h + 0.0030), (0.090, 0.010, h + 0.0026), (0.060, -0.050, h + 0.0026), (-0.010, -0.060, h + 0.0030)], 0.0022, n=5, smooth=3); k.col((w, d, h), (0, 0, h / 2)); k.done(1.35, "plastic", "old games console")

def binder(k, n=0, **_):
    c = ["$navy", "red", "white", "green"][n % 4]; w, d, h = 0.285, 0.315, 0.0560
    for z, a in ((0.0014, 0), (h - 0.0010, 1.2)): k.box(c, (w, d, 0.0028), (0, 0, z + (0.0030 if a else 0)), (0, -a, 0), bev=0.0006, segs=1)
    k.box(c, (0.0028, d, h), (-w / 2 + 0.0014, 0, h / 2), bev=0.0006, segs=1); k.box("$paper", (0.216, 0.279, 0.0360), (0.004, 0, 0.0210), (0, 0, 0.8), bev=0.0010, segs=1); k.box("$paper", (0.0004, 0.110, 0.0300), (-w / 2 - 0.0003, 0.030, h / 2), bev=0, segs=1)
    for y in (-0.108, 0, 0.108): k.tube("steel", [(-w / 2 + 0.018 + 0.020 * math.cos(a), y, 0.0260 + 0.0190 * math.sin(a)) for a in [2 * math.pi * i / 12 for i in range(12)]], 0.0016, n=5, closed=True)
    k.done(1.45, "cardboard", "binder", collider="hull")

def whistle(k, **_):
    k.lathe("chrome", [(0, -0.0090), (0.0100, -0.0090), (0.0110, -0.0080), (0.0110, 0.0080), (0.0100, 0.0090), (0, 0.0090)], (0, 0.0140, 0.0110), axis="x", n=16); k.box("chrome", (0.0170, 0.0340, 0.0085), (0, -0.0060, 0.0172), bev=0.0014, segs=1); k.box("black", (0.0130, 0.0030, 0.0004), (0, 0.0040, 0.0216), bev=0, segs=1); k.done(0.021, "metal_thin", "whistle", collider="hull", rest="lie")

def string(k, **_):
    r = 0.0270; P = []
    for i in range(110): a = i * 0.62; t = i / 109; f = math.sin(i * 0.11) * 0.80; P.append((r * math.cos(f) * math.cos(a), r * math.cos(f) * math.sin(a), 0.0310 + 0.0300 * math.sin(f)))
    k.lathe("$tan", [(0, 0.003), (0.0160, 0.004), (0.0240, 0.015), (0.0265, 0.031), (0.0240, 0.047), (0.0160, 0.058), (0, 0.0595)], n=16); k.tube("bristle_tan", P, 0.0014, n=4); k.tube("bristle_tan", [P[-1], (P[-1][0] * 1.08, P[-1][1] * 1.08, 0.030), (0.0285, 0.0040, 0.0100)], 0.0010, n=4, smooth=3); k.done(0.070, "fabric", "kitchen string", collider="hull")

def timer(k, **_):
    k.cyl("white", 0.0290, 0.0140, n=26, bev=0.0015); k.cyl("red", 0.0285, 0.0120, (0, 0, 0.0146), n=26, bev=0.0030); k.box("red", (0.0070, 0.0420, 0.0080), (0, 0, 0.0300), (0, 0, 38), bev=0.0022, segs=1)
    for i in range(12): a = 2 * math.pi * i / 12; k.box("black", (0.0010, 0.0004, 0.0050 if i % 3 == 0 else 0.0030), (0.0292 * math.sin(a), -0.0292 * math.cos(a), 0.0105), (0, 0, math.degrees(a)), bev=0, segs=1)
    k.col((0.058, 0.058, 0.0266), (0, 0, 0.0133), kind="cylinder"); k.col((0.007, 0.042, 0.012), (0, 0, 0.0290), (0, 0, 38)); k.done(0.078, "plastic", "kitchen timer")

def tag_ring(k, **_):
    k.extrude("$gold", [(x, y - 0.010) for x, y in hl.circle(0.0150, 20)], 0.0014, (0, 0, 0.0004), bev=0.0003, segs=1, holes=[[(a, 0.0018 + b) for a, b in hl.circle(0.0018, 8)]]); k.tube("steel", [(0.0085 * math.cos(a), 0.0110 + 0.0085 * math.sin(a), 0.0024 + 0.0010 * math.sin(a + 0.4)) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.0009, n=5, closed=True); k.middle(); k.slim(0.030, 0.046, 0.0034); k.done(0.008, "metal", "dog tag")

def shoe_polish(k, n=0, **_):
    r = 0.0340; k.lathe(["black", "$burgundy"][n % 2], [(0, 0), (r - 0.001, 0), (r, 0.001), (r, 0.0120), (r - 0.001, 0.0126)], n=26, dens=2); k.lathe("$gold", [(r + 0.0006, 0.0090), (r + 0.0008, 0.0205), (r - 0.0012, 0.0220), (r - 0.0060, 0.0214), (0, 0.0214)], n=26, dens=2); k.box("steel", (0.0120, 0.0030, 0.0060), (r + 0.0006, 0, 0.0130), (0, 0, 90), bev=0.0005, segs=1); k.col((2 * r, 2 * r, 0.0216), (0, 0, 0.0108), kind="cylinder"); k.done(0.072, "metal_thin", "shoe polish")

build = assembler({"stamps": stamps, "waste_bags": waste_bags, "birthday": birthday, "tealight": tealight, "taper": taper, "super_glue": super_glue, "felt_pads": felt_pads, "padlock": padlock, "ticket": ticket, "manual": manual, "mint_tin": mint_tin, "carabiner": carabiner, "magnet": magnet, "adapter": adapter,
                   "remote_old": remote_old, "film": film, "disc": disc, "album": album, "camera": camera, "console": console, "binder": binder, "whistle": whistle, "string": string, "timer": timer, "tag_ring": tag_ring, "shoe_polish": shoe_polish})
