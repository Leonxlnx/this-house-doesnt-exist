"""What lies in kitchen drawers. Everything lies along Y, the handle towards the front (-Y), middle of the outline over the origin. kind:
tray (plan, w, d: bamboo insert, cells from inside_kit.TRAYS), bin (w, d, h, colour: loose plastic box), fork, knife, spoon, teaspoon (n 0 plain, 1 older set), turner, spoon_wood (n 0..1), whisk, tongs, peeler, can_opener,
corkscrew, measuring_spoons, pizza_wheel, grater, bottle_opener, scoop, pastry_brush (colour), chopsticks, rolling_pin (along X), masher, ladle."""
import math
import numpy as np
import hl
import st_common as st
from inside_kit import TRAY, tray_cells
from inside_parts import assembler
META = {"id": "inside_utensils", "size": [0.08, 0.32, 0.034], "room": "f1_kitchen"}
SI = math.sin

def blade(k, cell, S, cross=2, x=0.0, tilt=0.0, mode="fold", dens=None, angle=50):
    """Long thin thing along Y from sections (y, width, thickness, height of the middle, dish): a flat bar whose middle may hang by `dish` (spoon). tilt = degrees about Z round the origin."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); R = []
    for y, w, t, z, *q in S:
        q = q[0] if q else 0.0; e = min(t * 0.5, w * 0.25); U = [i / cross * 2 - 1 for i in range(cross + 1)]; f = lambda u: q * (1 - u * u)
        p = [(u * (w / 2 - e * 0.5), z + t / 2 - f(u)) for u in U[::-1]] + [(-w / 2, z)] + [(u * (w / 2 - e * 0.5), z - t / 2 - f(u)) for u in U] + [(w / 2, z)]
        R.append([((x + a) * c - y * s, (x + a) * s + y * c, b) for a, b in p])
    return k.loft(cell, R, angle=angle, mode=mode, dens=dens)

def rod(k, cell, S, n=8, x=0.0, mode="fold"):
    """Round or oval grip along Y: sections (y, width, height, z of the middle)."""
    return k.loft(cell, [[(x + a, y, z + b) for a, b in hl.circle(w / 2, n, h / 2)] for y, w, h, z in S], angle=60, mode=mode)

def tray(k, plan="cutlery", w=0.658, d=0.460, **_):
    h, f = TRAY["h"], TRAY["floor"]; k.box("$bamboo", (w, d, f), (0, 0, f / 2), bev=0.0006, segs=1, mode="fit", turn=True); k.col((w, d, f), (0, 0, f / 2))
    for sx, sy, x, y in tray_cells(plan, w, d)[1]:
        k.box("$bamboo", (sx, sy, h - f), (x, y, f + (h - f) / 2), bev=0.0012, segs=1, mode="fit", turn=sx > sy); k.col((sx, sy, h), (x, y, h / 2))
    k.done(0.4 + 2.4 * w * d, "wood", "drawer insert")

def bin(k, w=0.075, d=0.150, h=0.045, colour="white", **_):
    r = 0.008; k.keep(st.tray_mesh("p", [(w - 0.006, d - 0.006, 0.0005, r), (w - 0.001, d - 0.001, 0.004, r), (w, d, h, r)], 0.0016), colour); k.tub(w, d, h, 0.003, 0.0025); k.done(0.035 + 1.2 * w * d, "plastic", "small box")

H = lambda L, w=0.017: [(-L / 2, w * 0.86, 0.0018, 0.0022), (-L / 2 + 0.010, w, 0.0024, 0.0030), (-L / 2 + 0.050, w * 0.72, 0.0026, 0.0068)]      # flat end of a handle, rising towards the neck
def fork(k, n=0, **_):
    L = 0.198; c = ["steel", "steel_brushed"][n % 2]; blade(k, c, H(L, 0.018 - 0.002 * n) + [(0.010, 0.0066, 0.0034, 0.0140), (0.034, 0.0070, 0.0034, 0.0130), (0.046, 0.0200, 0.0022, 0.0085), (0.055, 0.0245, 0.0018, 0.0052)])
    for i in range(4): blade(k, c, [(0.053, 0.0040, 0.0018, 0.0052), (0.070, 0.0036, 0.0018, 0.0028), (0.088, 0.0030, 0.0017, 0.0052), (L / 2, 0.0014, 0.0012, 0.0100)], 1, (i - 1.5) * 0.0067)
    k.done(0.048, "metal", "fork")

def spoon(k, n=0, L=0.195, w=0.041, **_):
    e = L / 0.195; c = ["steel", "steel_brushed"][n % 2]; S = [(y * e, a * (e * 0.4 + 0.6), t, z * e) for y, a, t, z in H(0.195, 0.018 - 0.002 * n) + [(0.008, 0.0066, 0.0034, 0.0140), (0.030, 0.0072, 0.0034, 0.0140)]]
    S += [(y * e, a * w, 0.0016, z * e, q * e) for y, a, z, q in ((0.040, 0.42, 0.0120, 0.0028), (0.052, 0.86, 0.0106, 0.0072), (0.066, 1.0, 0.0100, 0.0086), (0.082, 0.84, 0.0102, 0.0068), (0.092, 0.50, 0.0106, 0.0030), (0.0975, 0.10, 0.0108, 0.0002))]
    blade(k, c, S, 4); k.done(0.052 * e, "metal", "spoon" if e > 0.9 else "teaspoon")

def knife(k, n=0, **_):
    c = ["steel", "steel_brushed"][n % 2]; k.loft(c, [[(a, y, 0.0034 + b) for a, b in hl.rounded_rect(w, t, t * 0.48, 1)] for y, w, t in ((-0.116, 0.014, 0.0040), (-0.112, 0.0185, 0.0066), (-0.060, 0.0170, 0.0066), (-0.012, 0.0125, 0.0054), (-0.004, 0.0130, 0.0030))])
    k.loft(c, [[(a + o, y, 0.0034 + b) for a, b in hl.rounded_rect(w, 0.0014, 0.0003, 1)] for y, w, o in ((-0.006, 0.0125, 0.0), (0.012, 0.0190, 0.001), (0.070, 0.0195, 0.001), (0.100, 0.0170, 0.0), (0.112, 0.0100, -0.002), (0.1165, 0.0030, -0.004))]); k.done(0.078, "metal", "knife")

def grip(k, cell, y0, y1, w, z0, z1, hole=True):
    """Moulded handle with a hanging hole: y0 = free end, on the table (z0 = its middle)."""
    m = lambda t: z0 + (z1 - z0) * t; q = y1 - y0; rod(k, cell, [(y0, w * 0.55, w * 0.42, z0), (y0 + 0.004, w * 0.92, w * 0.72, m(0.03)), (y0 + q * 0.35, w * 1.04, w * 0.84, m(0.35)), (y0 + q * 0.75, w * 0.84, w * 0.70, m(0.75)), (y1, w * 0.56, w * 0.52, m(1))], 10)
    if hole: k.cyl("dark_grey", w * 0.17, w * 0.735, (0, y0 + 0.014, m(0.08) - w * 0.3675), n=10, bev=0)

def turner(k, **_):
    grip(k, "black", -0.160, -0.020, 0.024, 0.0090, 0.0215); blade(k, "steel", [(-0.024, 0.0120, 0.0022, 0.0213), (0.030, 0.0125, 0.0022, 0.0262), (0.062, 0.0140, 0.0020, 0.0100), (0.078, 0.0300, 0.0014, 0.0016)])
    k.extrude("steel", [(-0.034, 0.074), (0.034, 0.074), (0.040, 0.150), (0.037, 0.158), (-0.037, 0.160), (-0.040, 0.150)], 0.0013, (0, 0, 0.0006), bev=0.0003, segs=1, holes=[[(x + a, 0.115 + b) for a, b in hl.rounded_rect(0.0070, 0.052, 0.0034, 2)] for x in (-0.019, 0.0, 0.019)])
    k.col((0.078, 0.086, 0.0022), (0, 0.117, 0.0012)); k.col((0.0125, 0.100, 0.0050), (0, 0.024, 0.0230)); k.col((0.024, 0.140, 0.018), (0, -0.090, 0.0150), (4.9, 0, 0)); k.done(0.115, "metal", "turner")

def spoon_wood(k, n=0, **_):
    c = "ash" if n % 2 == 0 else "$bamboo"; L = [0.300, 0.265][n % 2]; e = L / 0.300; w = [0.058, 0.050][n % 2]; S = [(-0.150, 0.0110, 0.0100, 0.0052), (-0.146, 0.0135, 0.0122, 0.0062), (0.0, 0.0125, 0.0112, 0.0072), (0.060, 0.0130, 0.0108, 0.0084), (0.080, 0.0300, 0.0090, 0.0092, 0.0008)]
    S += [(0.100, w * 0.93, 0.0068, 0.0110, 0.0050), (0.118, w, 0.0062, 0.0118, 0.0070), (0.136, w * 0.80, 0.0058, 0.0118, 0.0044), (0.1465, w * 0.42, 0.0050, 0.0114, 0.0012), (0.150, w * 0.12, 0.0036, 0.0112, 0.0)]
    blade(k, c, [(a * e, *q) for a, *q in S], 4, mode="fit"); k.done(0.038 * e, "wood", "wooden spoon")

def whisk(k, **_):
    grip(k, "steel_brushed", -0.140, -0.026, 0.0200, 0.0, 0.0, False); k.cyl("steel_dark", 0.0070, 0.010, (0, -0.018, 0), axis="y", n=10, bev=0.0004)
    for i in range(5):
        a = math.pi * i / 5 + 0.2; c, s = math.cos(a), math.sin(a); r = 0.0270 - 0.0008 * i; q = [(0.0045, -0.022), (r * 0.72, 0.040), (r, 0.082), (r * 0.80, 0.120), (0.0, 0.140 - 0.001 * i)]; q = q + [(-x, y) for x, y in q[-2::-1]]; k.tube("steel", [(x * c, y, x * s) for x, y in q], 0.0008, n=4, smooth=2)
    k.done(0.095, "metal_thin", "whisk", rest="lie", com=(0, -0.040, 0))

def tongs(k, **_):
    for s in (-1, 1):
        k.loft("steel", [[(s * x + a, y, 0.0100 + b) for a, b in hl.rounded_rect(0.0014, h, 0.0004, 1)] for y, x, h in ((-0.120, 0.0035, 0.0180), (-0.108, 0.0060, 0.0190), (-0.040, 0.0120, 0.0190), (0.060, 0.0175, 0.0180), (0.098, 0.0170, 0.0180))]); k.box("black", (0.0050, 0.036, 0.0200), (s * 0.0168, 0.104, 0.0102), (0, 0, s * 5), bev=0.0014, segs=1); k.box("black", (0.0030, 0.090, 0.0160), (s * 0.0128, -0.005, 0.0100), (0, 0, -s * 3.4), bev=0.0008, segs=1); k.col((0.0060, 0.232, 0.0200), (s * 0.0105, 0.002, 0.0100), (0, 0, -s * 3.4))
    k.cyl("steel_dark", 0.0030, 0.0190, (0, -0.1170, 0.0005), n=8, bev=0.0003); k.done(0.130, "metal_thin", "tongs")

def peeler(k, **_):
    grip(k, "green", -0.062, 0.016, 0.0230, 0.0100, 0.0100, False)
    for s in (-1, 1): k.tube("green", [(s * 0.004, 0.012, 0.0100), (s * 0.018, 0.024, 0.0095), (s * 0.0255, 0.042, 0.0090), (s * 0.0265, 0.060, 0.0090)], 0.0040, n=6)
    k.box("steel", (0.0540, 0.0130, 0.0012), (0, 0.0520, 0.0094), (14, 0, 0), bev=0.0003, segs=1); k.col((0.024, 0.082, 0.018), (0, -0.022, 0.0100)); k.col((0.060, 0.050, 0.009), (0, 0.038, 0.0092)); k.done(0.032, "plastic", "peeler")

def can_opener(k, **_):
    for s in (-1, 1): rod(k, "red", [(-0.094, 0.0100, 0.0090, 0.0072), (-0.090, 0.0150, 0.0135, 0.0072), (-0.020, 0.0135, 0.0130, 0.0072), (0.022, 0.0090, 0.0080, 0.0072)], 8, 0.0); k.turn(hl.Matrix.Translation((s * 0.0105, 0, 0)) @ hl.Matrix.Rotation(math.radians(-s * 3.5), 4, "Z"), len(k.parts) - 1)
    k.box("steel", (0.0200, 0.0620, 0.0026), (0.0060, 0.050, 0.0085), (0, 0, 5), bev=0.0005, segs=1); k.box("steel_dark", (0.0190, 0.0560, 0.0026), (-0.0060, 0.045, 0.0058), (0, 0, -6), bev=0.0005, segs=1); k.cyl("steel", 0.0105, 0.0016, (0.0065, 0.068, 0.0100), n=14, bev=0.0002); k.cyl("steel_dark", 0.0046, 0.0200, (0.0, 0.046, 0.0062), n=10, bev=0.0004)
    k.box("black", (0.0500, 0.0150, 0.0070), (0.0, 0.046, 0.0290), (0, 0, 62), bev=0.0022, segs=1); k.box("black", (0.0150, 0.0120, 0.0080), (0.0, 0.046, 0.0230), bev=0.0014, segs=1); k.col((0.036, 0.120, 0.0140), (0, -0.034, 0.0070)); k.col((0.030, 0.062, 0.010), (0, 0.050, 0.0070)); k.col((0.050, 0.015, 0.0170), (0, 0.046, 0.0240), (0, 0, 62)); k.done(0.210, "metal", "can opener")

def corkscrew(k, **_):
    rod(k, "$burgundy", [(-0.056, 0.0080, 0.0070, 0.0065), (-0.052, 0.0125, 0.0115, 0.0065), (0.0, 0.0140, 0.0122, 0.0065), (0.050, 0.0125, 0.0112, 0.0065), (0.056, 0.0080, 0.0070, 0.0065)], 8); k.box("steel", (0.0060, 0.0780, 0.0050), (0.0100, 0.012, 0.0065), bev=0.0008, segs=1); k.box("steel", (0.0100, 0.0060, 0.0050), (0.0085, 0.054, 0.0065), bev=0.0006, segs=1)
    k.tube("steel_dark", [(-0.0115 + 0.0036 * math.cos(i * 1.257), 0.034 - i * 0.0021, 0.0062 + 0.0036 * SI(i * 1.257)) for i in range(26)], 0.0011, n=4); k.cyl("steel", 0.0028, 0.0130, (0, 0.044, 0.0), n=8, bev=0.0004); k.done(0.062, "metal", "corkscrew")

def measuring_spoons(k, **_):
    c = ["steel", "$coral", "sky"][k.seed % 3]
    for i, (a, w, L) in enumerate(((-34, 0.041, 0.112), (-9, 0.034, 0.106), (13, 0.027, 0.100), (32, 0.022, 0.096))):
        z = 0.0010 + 0.0015 * i; blade(k, c, [(0.000, 0.0090, 0.0012, z), (0.006, 0.0120, 0.0012, z), (0.030, 0.0110, 0.0012, z + 0.002), (L - w * 1.02, 0.0110, 0.0012, z + w * 0.24), (L - w * 0.90, w * 0.62, 0.0011, z + w * 0.27, w * 0.10), (L - w * 0.52, w, 0.0011, z + w * 0.27, w * 0.27), (L - w * 0.14, w * 0.66, 0.0011, z + w * 0.27, w * 0.14), (L, w * 0.14, 0.0011, z + w * 0.27)], 4, tilt=a)
    k.tube("steel_dark", [(0.0080 * math.cos(t), 0.004 + 0.0080 * SI(t), 0.0034 + 0.0016 * SI(2 * t)) for t in [i * math.pi / 5 for i in range(10)]], 0.0007, n=4, closed=True); k.middle(); k.done(0.052, "metal_thin", "measuring spoons")

def pizza_wheel(k, **_):
    grip(k, "black", -0.100, 0.010, 0.0240, 0.0105, 0.0110); blade(k, "steel", [(0.006, 0.0120, 0.0060, 0.0110), (0.030, 0.0140, 0.0040, 0.0125), (0.064, 0.0120, 0.0030, 0.0125)]); k.cyl("steel", 0.0330, 0.0010, (0, 0.062, 0.0085), n=26, bev=0.0002); k.cyl("steel_dark", 0.0052, 0.0080, (0, 0.062, 0.0068), n=10, bev=0.0005); k.done(0.120, "metal", "pizza wheel")

def grater(k, **_):
    grip(k, "black", -0.152, -0.038, 0.0250, 0.0100, 0.0110); blade(k, "steel", [(-0.042, 0.0200, 0.0014, 0.0110), (-0.034, 0.0270, 0.0010, 0.0110), (0.146, 0.0270, 0.0010, 0.0110), (0.152, 0.0200, 0.0010, 0.0112)])
    for s in (-1, 1): k.box("steel", (0.0012, 0.184, 0.0056), (s * 0.0135, 0.056, 0.0090), bev=0.0003, segs=1)
    for i in range(18): k.box("steel_dark", (0.0190, 0.0011, 0.0009), (0, -0.026 + i * 0.0094, 0.0119), (-24, 0, 6 if i % 2 else -6), bev=0, segs=1)
    k.done(0.098, "metal_thin", "zester")

def bottle_opener(k, **_):
    k.extrude("steel_dark", [(-0.0070, -0.070), (0.0070, -0.070), (0.0075, 0.020), (0.0180, 0.036), (0.0190, 0.056), (0.0120, 0.070), (-0.0120, 0.070), (-0.0190, 0.056), (-0.0180, 0.036), (-0.0075, 0.020)], 0.0028, (0, 0, 0), bev=0.0006, segs=1, holes=[[(a, 0.049 + b) for a, b in hl.rounded_rect(0.0220, 0.0220, 0.0070, 2)], [(a, -0.060 + b) for a, b in hl.circle(0.0030, 8)]]); k.done(0.050, "metal", "bottle opener")

def scoop(k, **_):
    grip(k, "steel_brushed", -0.095, 0.015, 0.0220, 0.0, 0.0); k.lathe("steel", [(0.0230, 0.0), (0.0215, -0.0100), (0.0140, -0.0190), (0, -0.0225), (0, -0.0208), (0.0130, -0.0175), (0.0200, -0.0092), (0.0214, 0.0), (0.0230, 0.0)], (0, 0.044, 0.004), (24, 0, 0), n=16); blade(k, "steel", [(0.010, 0.0120, 0.0060, 0.0), (0.027, 0.0140, 0.0040, 0.0)]); k.done(0.180, "metal", "ice cream scoop", rest="lie")

def pastry_brush(k, colour="red", **_):
    grip(k, "ash", -0.105, 0.040, 0.0190, 0.0085, 0.0085); k.box("steel", (0.0330, 0.0200, 0.0120), (0, 0.048, 0.0085), bev=0.0020, segs=1); k.loft(colour, [[(a, y, 0.0085 + b) for a, b in hl.rounded_rect(w, t, t * 0.4, 1)] for y, w, t in ((0.054, 0.0320, 0.0110), (0.080, 0.0370, 0.0120), (0.102, 0.0390, 0.0070), (0.104, 0.0360, 0.0030))]); k.done(0.052, "wood", "pastry brush")

def chopsticks(k, **_):
    for s in (-1, 1): k.box("pine_bare", (0.0055, 0.220, 0.0045), (s * 0.0032, 0, 0.0028), (0, 0, s * 0.5), bev=0.0008, segs=1, mode="fit")
    k.box("$paper", (0.0235, 0.150, 0.0058), (0, -0.036, 0.0032), bev=0.0010, segs=1); k.box("red", (0.0060, 0.100, 0.0002), (-0.004, -0.030, 0.0062), bev=0, segs=1); k.done(0.009, "wood", "chopsticks")

def rolling_pin(k, **_):
    k.lathe("ash", [(0, -0.128), (0.0220, -0.128), (0.0250, -0.124), (0.0255, 0.0), (0.0250, 0.124), (0.0220, 0.128), (0, 0.128)], (0, 0, 0.0255), axis="x", n=20, mode="fit")
    for s in (-1, 1): k.lathe("red_wood", [(0, 0.0), (0.0075, 0.0), (0.0120, 0.010), (0.0140, 0.035), (0.0110, 0.066), (0.0050, 0.077), (0, 0.078)][::1], (s * 0.130, 0, 0.0255), (0, 0, 0 if s > 0 else 180), axis="x", n=12, mode="fit")
    k.done(0.560, "wood", "rolling pin", collider="hull")

def masher(k, **_):
    grip(k, "black", -0.135, -0.030, 0.0250, 0.0, 0.0); blade(k, "steel", [(-0.034, 0.0120, 0.0060, 0.0), (0.060, 0.0110, 0.0050, 0.0), (0.072, 0.0300, 0.0040, 0.0)]); q = [(-0.038 + 0.0095 * i, 0.076, (0.022 if i % 4 in (1, 2) else -0.022)) for i in range(9)]; k.tube("steel", q, 0.0024, n=6); k.tube("steel", [(-0.038, 0.076, 0.0), (0.038, 0.076, 0.0)], 0.0024, n=6); k.done(0.150, "metal", "potato masher", rest="lie")

def ladle(k, **_):
    blade(k, "steel", [(-0.150, 0.0130, 0.0022, 0.0030), (-0.140, 0.0200, 0.0024, 0.0035), (0.0, 0.0130, 0.0026, 0.0200), (0.070, 0.0120, 0.0028, 0.0330), (0.088, 0.0160, 0.0026, 0.0330)]); k.lathe("steel", [(0.0400, 0.0330), (0.0385, 0.0180), (0.0290, 0.0060), (0.0130, 0.0006), (0, 0.0), (0, 0.0014), (0.0125, 0.0020), (0.0278, 0.0072), (0.0370, 0.0186), (0.0386, 0.0330), (0.0400, 0.0330)], (0, 0.124, 0.0), n=20); k.done(0.140, "metal", "ladle")

build = assembler({"tray": tray, "bin": bin, "fork": fork, "knife": knife, "spoon": spoon, "teaspoon": lambda k, **p: spoon(k, L=0.142, w=0.031, **p), "turner": turner, "spoon_wood": spoon_wood, "whisk": whisk, "tongs": tongs, "peeler": peeler, "can_opener": can_opener, "corkscrew": corkscrew,
                   "measuring_spoons": measuring_spoons, "pizza_wheel": pizza_wheel, "grater": grater, "bottle_opener": bottle_opener, "scoop": scoop, "pastry_brush": pastry_brush, "chopsticks": chopsticks, "rolling_pin": rolling_pin, "masher": masher, "ladle": ladle})
