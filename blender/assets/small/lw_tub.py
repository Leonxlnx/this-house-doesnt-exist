"""Toys that live in the tub. kind: tug (red hull, white cabin, yellow funnel), fisher (blue hull, mast), rowboat (yellow, open, two benches), pirate (78 mm, hook instead of a hand; lying=True on his back).
Origin: middle of the footprint, bow to -Y, all loose, plastic."""
import math
import numpy as np
import hl
from lw_bottles import Kit, assembler
META = {"id": "lw_tub", "size": [0.072, 0.150, 0.095], "room": "f2_hallbath"}

def hull(k, cell, L, B, H, sheer=0.010, keel=0.35):
    """Closed hull along Y, bow at -Y, flat enough underneath to stand. Returns deck(y) -> half width, height."""
    n = 15; T = [0.0, 0.03, 0.12, 0.28, 0.45, 0.62, 0.76, 0.88, 0.96, 1.0]; hw = lambda t: B / 2 * (0.80 + 0.20 * math.sin(min(1, t / 0.35) * math.pi / 2)) * math.sqrt(max(0.0, 1 - max(0.0, (t - 0.45) / 0.555) ** 2.4)); top = lambda t: H + sheer * max(0.0, t - 0.45) ** 1.5 * 2.4; S = []
    for t in T:
        y = L / 2 - L * t; w, h = max(hw(t), 0.0012), top(t); b = 0.0 if t < 0.8 else H * 0.55 * ((t - 0.8) / 0.2) ** 2; ring = []
        for j in range(n): a = math.pi * j / (n - 1); c, s = math.cos(a), math.sin(a); ring.append((w * math.copysign(abs(c) ** 0.55, c), y - (0.012 * (1 - s) * t ** 6), h - (h - b) * s ** 0.62))
        S.append(ring)
    k.loft(cell, S, angle=50, dens=0.35); return lambda y: (hw((L / 2 - y) / L), top((L / 2 - y) / L))

def rail(k, cell, deck, L, r=0.0022, lift=0.0010, y1=0.97):
    q = [(L / 2 - L * t) for t in np.linspace(0.02, y1, 11)]; P = [(deck(y)[0] - 0.0004, y, deck(y)[1] + lift) for y in q]; k.tube(cell, P + [(-x, y, z) for x, y, z in P[::-1]], r, 6, closed=True)

def finish(k, mass, name, L, B, H, extra=()):
    k.col((B * 0.62, L * 0.70, H), (0, L * 0.03, H / 2)); k.col((B * 0.94, L * 0.62, H * 0.45), (0, L * 0.08, H * 0.78)); k.col((B * 0.50, L * 0.22, H * 0.45), (0, -L * 0.34, H * 0.80))
    for s, p in extra: k.col(s, p)
    k.done(mass, "plastic", name)

def tug(k, **_):
    L, B, H = 0.150, 0.070, 0.036; d = hull(k, "red", L, B, H); rail(k, "black", d, L, 0.0034, -0.0010); k.box("white", (0.0420, 0.0560, 0.0260), (0, 0.0080, H + 0.0128), bev=0.0040, segs=2); k.box("white", (0.0320, 0.0300, 0.0200), (0, -0.0020, H + 0.0350), bev=0.0034, segs=2); k.box("red", (0.0370, 0.0350, 0.0036), (0, -0.0020, H + 0.0464), bev=0.0016, segs=2)
    for x in (-1, 1):
        for y in (-0.008, 0.012, 0.028): k.cyl("sky", 0.0048, 0.0012, (x * 0.0206, y, H + 0.0150), axis="x" if x > 0 else "-x", n=14, bev=0.0003)
    k.box("sky", (0.0220, 0.0012, 0.0100), (0, -0.0174, H + 0.0360), bev=0.0004, segs=1); k.lathe("yellow", [(0.0085, 0.0), (0.0080, 0.0280), (0.0066, 0.0290), (0.0064, 0.0180), (0, 0.0178)], (0, 0.0250, H + 0.0240), n=20); k.lathe("black", [(0.0083, 0.0200), (0.0084, 0.0200), (0.0083, 0.0262), (0.0082, 0.0262)], (0, 0.0250, H + 0.0240), n=20)
    finish(k, 0.078, "toy tug", L, B, H, (((0.042, 0.056, 0.026), (0, 0.008, H + 0.013)), ((0.034, 0.046, 0.026), (0, 0.004, H + 0.037))))

def fisher(k, **_):
    L, B, H = 0.138, 0.058, 0.032; d = hull(k, "blue", L, B, H, 0.012); rail(k, "white", d, L); k.box("white", (0.0320, 0.0340, 0.0260), (0, -0.0040, H + 0.0125), bev=0.0036, segs=2); k.box("orange", (0.0370, 0.0390, 0.0030), (0, -0.0040, H + 0.0268), bev=0.0012, segs=1); k.box("sky", (0.0220, 0.0012, 0.0090), (0, -0.0214, H + 0.0150), bev=0.0003, segs=1)
    k.cyl("white", 0.0019, 0.0520, (0, 0.0230, H - 0.0010), n=8, bev=0.0006); k.cyl("white", 0.0014, 0.0440, (0, 0.0230, H + 0.0320), (52, 0, 0), n=6, bev=0.0004); k.box("orange", (0.0240, 0.0200, 0.0100), (0, 0.0440, H + 0.0046), bev=0.0014, segs=1)
    finish(k, 0.056, "toy fishing boat", L, B, H, (((0.034, 0.036, 0.028), (0, -0.004, H + 0.014)), ((0.024, 0.020, 0.010), (0, 0.044, H + 0.005)), ((0.006, 0.006, 0.050), (0, 0.023, H + 0.025))))

def rowboat(k, **_):
    """Open boat: the outside, the same shape 3 mm smaller inside, two benches."""
    L, B, H, t = 0.128, 0.062, 0.030, 0.0030; T = [0.0, 0.04, 0.16, 0.32, 0.50, 0.66, 0.80, 0.91, 1.0]; hw = lambda u: 0.80 + 0.20 * math.sin(min(1, u / 0.35) * math.pi / 2) if u < 0.45 else math.sqrt(max(0.0, 1 - ((u - 0.45) / 0.555) ** 2.4)); top = lambda u: H + 0.022 * max(0.0, u - 0.45) ** 1.5; n = 13; rows = []
    for u in T:                                                # every section: outside from rail to rail, then back inside
        y = L / 2 - L * u; w = max(B / 2 * hw(u), 0.0016); h = top(u); b = 0.0 if u < 0.8 else H * 0.5 * ((u - 0.8) / 0.2) ** 2; g = lambda w, b: [(w * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), h - (h - b) * math.sin(a) ** 0.7) for a in [math.pi * j / (n - 1) for j in range(n)]]; yi = min(max(y, -L / 2 + 0.0055), L / 2 - t)
        rows.append([(x, y, z) for x, z in g(w, b)] + [(x, yi, z) for x, z in g(max(w - t, 0.0004), min(b + t, h - 0.001))[::-1]])
    k.loft("yellow", rows, caps=False, angle=50, dens=0.9)
    for y in (0.0250, -0.0180): k.box("orange", (B * 0.90 * (0.98 if y > 0 else 0.93), 0.0130, 0.0024), (0, y, H - 0.0090), bev=0.0008, segs=1)
    k.box("yellow", (B * 0.76, 0.0030, H - 0.0040), (0, L / 2 - 0.0016, H / 2 + 0.0005), bev=0.0008, segs=1); w = B * 0.92; k.col((B * 0.60, L * 0.80, 0.0034), (0, 0.004, 0.0017)); k.col((B * 0.60, 0.0040, H - 0.002), (0, L / 2 - 0.002, H / 2)); k.col((B * 0.36, 0.0040, H * 0.8), (0, -L / 2 + 0.012, H * 0.6))
    for s in (-1, 1): k.col((0.0040, L * 0.66, H * 0.9), (s * (w / 2 - 0.0030), 0.016, H * 0.54), (0, s * 9, 0)); k.col((0.0040, L * 0.34, H * 0.7), (s * 0.0190, -L * 0.36, H * 0.64), (0, 0, s * 26))
    k.done(0.038, "plastic", "toy rowing boat")

def pirate(k, lying=False, **_):
    for s in (-1, 1): k.box("black" if s < 0 else "&wood_oar", (0.0110 if s < 0 else 0.0056, 0.0120 if s < 0 else 0.0056, 0.0220), (s * 0.0070, 0, 0.0110), bev=0.0016 if s < 0 else 0.0010, segs=1)
    k.box("black", (0.0120, 0.0190, 0.0060), (-0.0070, -0.0030, 0.0030), bev=0.0020, segs=1); k.loft("blue", [[(x, y, z) for x, y in hl.rounded_rect(w, d, 0.004, 2)] for z, w, d in ((0.0210, 0.0250, 0.0150), (0.0280, 0.0250, 0.0150))]); k.loft("white", [[(x, y, z) for x, y in hl.rounded_rect(w, d, 0.004, 2)] for z, w, d in ((0.0281, 0.0250, 0.0152), (0.0420, 0.0270, 0.0160), (0.0460, 0.0220, 0.0130))])
    for z in (0.0310, 0.0365, 0.0420): k.box("red", (0.0266, 0.0166, 0.0026), (0, 0, z), bev=0.0006, segs=1)
    k.cyl("&skin", 0.0095, 0.0180, (0, 0, 0.0460), n=18, bev=0.0030); k.wrap("&pirate", 0.0097, 0.0150, (0, 0, 0.0474), -50, 50, 10); k.loft("black", [[(a * math.cos(q), b * math.sin(q), z + 0.0040 * math.cos(q) ** 2) for q in [2 * math.pi * i / 20 for i in range(20)]] for z, a, b in ((0.0620, 0.0100, 0.0098), (0.0626, 0.0185, 0.0110), (0.0640, 0.0190, 0.0112), (0.0720, 0.0120, 0.0070), (0.0740, 0.0060, 0.0040))], angle=50)
    for s in (-1, 1): k.tube("white" if s < 0 else "white", [(s * 0.0125, 0, 0.0420), (s * 0.0185, -0.0030, 0.0340), (s * 0.0175, -0.0095, 0.0290)], 0.0036, 8, smooth=3); k.sphere("&skin", 0.0040, (s * 0.0174, -0.0110, 0.0280), 10) if s < 0 else k.tube("steel", [(0.0174, -0.0100, 0.0285), (0.0174, -0.0160, 0.0270), (0.0174, -0.0185, 0.0305), (0.0174, -0.0160, 0.0335), (0.0174, -0.0135, 0.0325)], 0.0010, 6, smooth=3)
    if lying: k.turn(hl.Matrix.Rotation(math.radians(-90), 4, "X")); k.middle(); k.col((0.028, 0.072, 0.0140), (0, 0, 0.0070 - 0.0090)); k.done(0.016, "plastic", "pirate"); return
    k.col((0.0260, 0.0170, 0.0460), (0, -0.0010, 0.0230)); k.col((0.0210, 0.0190, 0.0260), (0, 0, 0.0600)); k.done(0.016, "plastic", "pirate")

build = assembler({"tug": tug, "fisher": fisher, "rowboat": rowboat, "pirate": pirate})
