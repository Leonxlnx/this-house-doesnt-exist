"""Make-up of a drawer in daily use: lids open, powder worn, no two alike. kind: shadows (palette, lid folded right back), blush (compact, open=False), mascara (n), lipstick (n), brush (n: small brushes with coloured grips), powder_brush, polish (n: nail polish, stands),
foundation, concealer, mirror (hand mirror, glass up), sponge, pouch (zip bag, half full)."""
import math
import hl
import st_common as st
from inside_parts import assembler
META = {"id": "inside_makeup", "size": [0.134, 0.126, 0.016], "room": "f2_primary_bath"}
Y = "y"

def shadows(k, **_):
    w, d = 0.130, 0.057; k.box("black", (w, d, 0.0110), (0, -0.0310, 0.0055), bev=0.0014, segs=1); k.picture("$shadows", w - 0.005, d - 0.005, (0, -0.0310, 0.0112), (-90, 0, 0)); k.box("black", (w, d, 0.0060), (0, 0.0310, 0.0032), (0.8, 0, 0), bev=0.0014, segs=1); k.box("chrome", (w - 0.010, d - 0.010, 0.0004), (0, 0.0310, 0.0065), (0.8, 0, 0), bev=0, segs=1); k.cyl("dark_grey", 0.0022, w * 0.7, (-w * 0.35, 0.0006, 0.0060), axis="x", n=8, bev=0)
    k.col((w, d, 0.0110), (0, -0.0310, 0.0055)); k.col((w, d, 0.0062), (0, 0.0310, 0.0033)); k.done(0.085, "plastic", "eye shadow")

def blush(k, open=False, **_):
    r = 0.0290; q = 0.0268; T = [math.radians(360 * i / 28) for i in range(28)]
    if open: k.cyl("black", r, 0.0090, n=28, bev=0.0012); k.keep(st.np_mesh("p", [(q * math.cos(t), q * math.sin(t), 0.0092) for t in T], [list(range(28))], [(0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in T], None, None), "$blush", "cover", dens=0.0)          # round: a square print would stand over the rim
    else: k.lathe("$gold", [(0, 0), (r - 0.001, 0), (r, 0.001), (r, 0.0070), (r - 0.0006, 0.0074), (r - 0.0006, 0.0080), (r, 0.0084), (r, 0.0135), (r - 0.0016, 0.0150), (0, 0.0156)], n=28); k.box("$gold", (0.0100, 0.0030, 0.0040), (0, -r - 0.0003, 0.0076), bev=0.0010, segs=1)
    k.col((2 * r, 2 * r, 0.0150 if not open else 0.0092), (0, 0, 0.0075 if not open else 0.0046), kind="cylinder"); k.done(0.032, "plastic", "blush")

def stick(k, parts, mass, name):
    """Round thing along Y from (cell, profile) with the profile measured from the front end."""
    L = max(z for _c, p in parts for _r, z in p); r = max(q for _c, p in parts for q, _z in p)
    for c, p in parts: k.lathe(c, p, (0, L / 2, r), axis=Y, n=14)
    k.done(mass, "plastic", name, collider="hull")
def mascara(k, n=0, **_): c = ["$gold", "$coral", "black"][n % 3]; stick(k, [("black", [(0, 0), (0.0074, 0.0003), (0.0080, 0.0014), (0.0080, 0.0700), (0.0074, 0.0706)]), (c, [(0.0076, 0.0706), (0.0082, 0.0714), (0.0082, 0.1200), (0.0070, 0.1225), (0, 0.1228)])], 0.022, "mascara")
def concealer(k, n=0, **_): stick(k, [("$nude", [(0, 0), (0.0070, 0.0002), (0.0074, 0.0012), (0.0074, 0.0550), (0.0068, 0.0556)]), ("black" if n % 2 else "$gold", [(0.0072, 0.0556), (0.0076, 0.0562), (0.0076, 0.1040), (0.0066, 0.1056), (0, 0.1058)])], 0.018, "concealer")
def lipstick(k, n=0, **_):
    c = ["black", "$gold", "$burgundy"][n % 3]; b = ["$gold", "black", "$gold"][n % 3]; stick(k, [(c, [(0, 0), (0.0090, 0.0002), (0.0094, 0.0010), (0.0094, 0.0230), (0.0084, 0.0234)]), (b, [(0.0084, 0.0232), (0.0084, 0.0280)]), (c, [(0.0084, 0.0280), (0.0094, 0.0284), (0.0094, 0.0690), (0.0084, 0.0704), (0, 0.0706)])], 0.024, "lipstick")

def brush(k, n=0, **_):
    """n 0 fan, 1 pointed, 2 flat, 3 angled: grip, ferrule, hair."""
    n %= 4; c = ["black", "$coral", "$lilac", "ash"][n]; w = [0.024, 0.008, 0.013, 0.010][n]; t = [0.0050, 0.0080, 0.0050, 0.0050][n]; L = [0.030, 0.018, 0.015, 0.012][n]; z = 0.0050; e = -0.086; R = lambda y, a, b: [(a / 2 * math.cos(q), y, z + b / 2 * math.sin(q)) for q in [2 * math.pi * i / 10 for i in range(10)]]
    k.loft(c, [R(e, 0.0030, 0.0030), R(e + 0.004, 0.0056, 0.0056), R(e + 0.060, 0.0074, 0.0074), R(e + 0.100, 0.0092, 0.0092), R(e + 0.122, 0.0064, 0.0064)], angle=60); k.loft("steel", [R(e + 0.121, 0.0070, 0.0070), R(e + 0.136, 0.0074, 0.0068), R(e + 0.146, max(w * 0.46, 0.0074), 0.0056)]); k.loft("bristle_dark" if n % 2 == 0 else "bristle_tan", [R(e + 0.145, max(w * 0.44, 0.0068), 0.0050), R(e + 0.145 + L * 0.6, w, t), R(e + 0.145 + L * 0.92, w * (0.96 if n != 1 else 0.40), t * 0.6), R(e + 0.145 + L, w * (0.80 if n != 1 else 0.06), t * 0.2)], angle=60); k.done(0.009, "wood", "make-up brush", collider="hull")

def powder_brush(k, **_):
    z = 0.0175; R = lambda y, a: [(a * math.cos(q), y, z + a * math.sin(q)) for q in [2 * math.pi * i / 16 for i in range(16)]]; k.loft("black", [R(-0.072, 0.0060), R(-0.068, 0.0100), R(-0.030, 0.0120), R(-0.008, 0.0095)], angle=60); k.loft("$gold", [R(-0.009, 0.0100), R(0.010, 0.0125)]); k.loft("bristle_dark", [R(0.009, 0.0118), R(0.034, 0.0172), R(0.054, 0.0150), R(0.066, 0.0080), R(0.070, 0.0015)], angle=70); k.done(0.026, "wood", "powder brush", rest="lie")

def polish(k, n=0, **_):
    c = ["$burgundy", "$coral", "$nude", "$lilac", "mint"][n % 5]; k.loft(c, [[(x, y, z) for x, y in hl.rounded_rect(q, q, q * 0.32, 2)] for z, q in ((0.0, 0.0240), (0.0014, 0.0270), (0.0230, 0.0270), (0.0300, 0.0200), (0.0320, 0.0130))], dens=1.6); k.lathe("black" if n % 2 == 0 else "white", [(0.0062, 0.0318), (0.0074, 0.0324), (0.0066, 0.0700), (0.0054, 0.0716), (0, 0.0718)], n=14); k.col((0.0270, 0.0270, 0.0300), (0, 0, 0.0150)); k.col((0.0140, 0.0140, 0.0420), (0, 0, 0.0508)); k.done(0.041, "glass", "nail polish", heavy=True, com=(0, 0, 0.0170))

def foundation(k, **_):
    k.loft("$nude", [[(x, y, z) for x, y in hl.rounded_rect(a, b, 0.006, 2)] for z, a, b in ((0.0, 0.0300, 0.0230), (0.0020, 0.0340, 0.0260), (0.0600, 0.0340, 0.0260), (0.0660, 0.0260, 0.0220))], dens=1.6); k.box("black", (0.0220, 0.0200, 0.0350), (0, 0, 0.0838), bev=0.0014, segs=1); k.text("$gold", "PLUM", 0.0070, (0, -0.0133, 0.0420)); k.col((0.034, 0.026, 0.066), (0, 0, 0.033)); k.col((0.022, 0.020, 0.036), (0, 0, 0.0835)); k.done(0.105, "glass", "foundation", heavy=True, com=(0, 0, 0.032))

def mirror(k, **_):
    c = "$lilac"; k.cyl(c, 0.0550, 0.0095, (0, 0.0640, 0), n=32, bev=0.0022); k.cyl("chrome", 0.0480, 0.0003, (0, 0.0640, 0.0096), n=32, bev=0); k.loft(c, [[(x, y, 0.0050 + z) for x, z in hl.rounded_rect(w, t, t * 0.45, 1)] for y, w, t in ((-0.119, 0.0110, 0.0070), (-0.112, 0.0200, 0.0095), (-0.040, 0.0170, 0.0095), (0.012, 0.0220, 0.0090))]); k.col((0.100, 0.100, 0.0095), (0, 0.0640, 0.00475), kind="cylinder"); k.col((0.0190, 0.125, 0.0095), (0, -0.056, 0.00475)); k.done(0.145, "plastic", "hand mirror")

def sponge(k, **_):
    k.lathe(["$coral", "$nude"][k.seed % 2], [(0, -0.029), (0.0110, -0.0262), (0.0185, -0.0185), (0.0206, -0.0080), (0.0190, 0.0050), (0.0130, 0.0165), (0.0060, 0.0255), (0, 0.0292)], axis=Y, n=16, dens=0.2); k.done(0.006, "foam", "make-up sponge", collider="hull", rest="lie")

def pouch(k, n=0, **_):
    c = ["$dots", "$stripe_fine", "@liv_linen_rust"][n % 3]; r = k.r; S = []
    for x, d, h in ((-0.105, 0.030, 0.052), (-0.098, 0.088, 0.062), (-0.050, 0.112, 0.074), (0.010, 0.116, 0.079), (0.060, 0.108, 0.071), (0.098, 0.084, 0.060), (0.105, 0.028, 0.050)): S.append([(x + 0.002 * math.sin(a * 3), d / 2 * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), h * (0.42 + 0.42 * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) + (0.16 * max(0, math.sin(a)) ** 8))) for a in [2 * math.pi * i / 16 for i in range(16)]])
    k.loft(c, S, angle=60, dens=0.3); k.tube("$gold", [(-0.096, 0, 0.0630), (-0.050, 0, 0.0752), (0.010, 0, 0.0802), (0.060, 0, 0.0722), (0.096, 0, 0.0612)], 0.0020, n=5, smooth=2); k.box("$gold", (0.0200, 0.0050, 0.0012), (0.070, -0.010, 0.0720), (30, 10, 20), bev=0.0004, segs=1); k.done(0.190, "fabric", "make-up bag", collider="hull")

build = assembler({"shadows": shadows, "blush": blush, "mascara": mascara, "lipstick": lipstick, "brush": brush, "powder_brush": powder_brush, "polish": polish, "foundation": foundation, "concealer": concealer, "mirror": mirror, "sponge": sponge, "pouch": pouch})
