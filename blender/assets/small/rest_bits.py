"""Small things that were missing for the rooms without furniture (part dress_rest). Everything uses the picture atlas of the small_tools pack, so no new material.
kind: bin_steel (open waste basket, black or white enamel), bin_bag (white plastic bin, bag pulled over the rim), bin_pedal (small steel bin with a lid), kid_stool (wooden step for children, colour), dumbbell (10 lb, hexagon), lint (grey ball out of the dryer),
tube (empty paper roll), pawn (one black chess pawn), dart (foam dart), submarine (bath toy).
bin_steel and bin_bag are hollow: paper balls fall in."""
import math
import numpy as np
import hl
from st_common import Kit, assembler, noise
META = {"id": "rest_bits", "size": [0.26, 0.26, 0.30], "room": "f2_office"}

def _cone(k, r0, r1, h, t=0.004, n=12, floor=0.006):
    """Colliders of a round vessel that opens upwards: a floor and n leaning walls."""
    k.col((r0 * 1.72, r0 * 1.72, floor), (0, 0, floor / 2)); a = math.atan2(r1 - r0, h); L = h / math.cos(a)
    for i in range(n): p = 2 * math.pi * i / n; m = (r0 + r1) / 2 - t / 2; k.col((t, 2 * r1 * math.tan(math.pi / n) * 0.985, L * 0.985), (m * math.cos(p), m * math.sin(p), h / 2 + 0.001), (0, math.degrees(a), 360 * i / n))

def bin_steel(k, colour="black_enamel", dent=1.0, **_):
    r0, r1, h, t = 0.098, 0.127, 0.298, 0.0014; f = lambda z: r0 + (r1 - r0) * z / h
    k.lathe(colour, [(0, 0.0045), (r0 - 0.006, 0.0045), (r0 - 0.004, 0.0), (r0, 0.0004), (r0 + 0.0008, 0.004)] + [(f(z) + e, z) for z, e in ((0.03, 0), (0.034, 0.0012), (0.040, 0.0012), (0.044, 0), (0.15, 0), (0.254, 0), (0.258, 0.0012), (0.264, 0.0012), (0.268, 0))] + [(r1, h - 0.006), (r1 + 0.0030, h - 0.0042), (r1 + 0.0038, h - 0.0014), (r1 + 0.0020, h), (r1 - 0.0002, h - 0.0008), (r1 - t, h - 0.004)] + [(f(z) - t, z) for z in (0.20, 0.10, 0.02)] + [(r0 - 0.006, 0.0062), (0, 0.0062)], n=48)
    a0 = k.r.uniform(0, 6.28); z0 = k.r.uniform(0.14, 0.20)
    def knock(P):                                            # a bump from the leg of the desk
        a = np.arctan2(P[:, 1], P[:, 0]); d = np.angle(np.exp(1j * (a - a0))); q = 0.0034 * dent * np.exp(-(d / 0.20) ** 2 - ((P[:, 2] - z0) / 0.045) ** 2); r = np.hypot(P[:, 0], P[:, 1]); return np.stack([P[:, 0] * (1 - q / np.maximum(r, 0.02)), P[:, 1] * (1 - q / np.maximum(r, 0.02)), P[:, 2]], 1)
    k.bend(knock); _cone(k, r0, r1, h); k.done(0.62, "metal", "waste basket", restitution=0.2)

def bin_bag(k, colour="aged_white", **_):
    r0, r1, h, t = 0.086, 0.113, 0.272, 0.0018; f = lambda z: r0 + (r1 - r0) * z / h; s = k.seed
    k.lathe(colour, [(0, 0.004), (r0 - 0.008, 0.004), (r0 - 0.006, 0.0), (r0 - 0.002, 0.0), (r0, 0.003)] + [(f(z), z) for z in (0.05, 0.12, 0.20, 0.255)] + [(r1, h - 0.006), (r1 + 0.0036, h - 0.0050), (r1 + 0.0044, h - 0.0018), (r1 + 0.0024, h), (r1 - t, h - 0.0008), (f(0.18) - t, 0.18), (f(0.02) - t, 0.02), (r0 - 0.008, 0.006), (0, 0.006)], n=40)
    k.lathe("white", [(0, 0.0095), (r0 * 0.70, 0.0085), (f(0.02) - 0.0045, 0.020), (f(0.07) - 0.0046, 0.07), (f(0.13) - 0.0046, 0.13), (f(0.20) - 0.0042, 0.20), (r1 - 0.0036, h - 0.006), (r1 + 0.0006, h + 0.0016), (r1 + 0.0062, h + 0.0004), (r1 + 0.0078, h - 0.010), (f(0.235) + 0.0068, 0.235), (f(0.215) + 0.0062, 0.217), (f(0.215) + 0.0056, 0.2168), (f(0.235) + 0.0060, 0.235)], n=64, dens=0.2)
    def folds(P):                                            # the bag is too big: soft folds, the hem is uneven
        a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); out = r > f(P[:, 2]) + 0.003; hem = np.clip((0.250 - P[:, 2]) / 0.03, 0, 1) * out; w = 0.0016 * np.sin(a * 11 + s) + 0.0012 * np.sin(a * 23 + 2 * s + P[:, 2] * 40) + 0.0008 * np.sin(a * 37 + s * 3); g = np.where(out, 0.0010 + np.abs(w) * (0.5 + 1.2 * hem), -np.abs(w) * 1.3 * np.clip(P[:, 2] / 0.03, 0, 1)); q = (r + g) / np.maximum(r, 1e-5); return np.stack([P[:, 0] * q, P[:, 1] * q, P[:, 2] - hem * (0.006 * np.sin(a * 3 + s) + 0.003 * np.sin(a * 7 + 2 * s))], 1)
    k.bend(folds, angle=70); _cone(k, r0, r1 + 0.004, h); k.done(0.36, "plastic", "waste bin", restitution=0.25)

def bin_pedal(k, colour="steel_brushed", **_):
    R, h = 0.0990, 0.252; k.lathe("black", [(0, 0.0), (R + 0.0015, 0.0), (R + 0.0030, 0.002), (R + 0.0030, 0.020), (R + 0.0006, 0.0235), (0, 0.0235)], n=40); k.lathe(colour, [(R - 0.004, 0.022), (R, 0.0225), (R, h - 0.004), (R + 0.0008, h - 0.0015), (R - 0.003, h), (R - 0.006, h - 0.002)], n=44)
    k.lathe("black", [(R - 0.006, h - 0.003), (R + 0.0018, h - 0.001), (R + 0.0024, h + 0.010), (R + 0.0010, h + 0.013), (R - 0.004, h + 0.0135)], n=40); k.lathe(colour, [(R - 0.003, h + 0.0125), (R - 0.004, h + 0.0165), (R * 0.80, h + 0.0245), (R * 0.4, h + 0.0290), (0, h + 0.0302)], n=40)
    k.box("black", (0.046, 0.034, 0.0065), (0, -R - 0.013, 0.0125), (9, 0, 0), bev=0.0022); k.box("rubber", (0.036, 0.004, 0.0012), (0, -R - 0.020, 0.0150), (9, 0, 0), bev=0); k.box("rubber", (0.036, 0.004, 0.0012), (0, -R - 0.011, 0.0165), (9, 0, 0), bev=0); k.box("black", (0.060, 0.022, 0.030), (0, R + 0.0035, h - 0.001), bev=0.005)
    for j in range(4): k.col((2 * R * math.cos(math.pi / 8), 2 * R * math.sin(math.pi / 8), h + 0.022), (0, 0, (h + 0.022) / 2), (0, 0, 45 * j))
    k.col((0.046, 0.034, 0.012), (0, -R - 0.013, 0.0125)); k.done(1.25, "metal", "bin", com=(0, 0, 0.11))

def kid_stool(k, colour="mint", **_):
    W, D, H, t = 0.355, 0.215, 0.205, 0.018; arch = [(0.052 * math.cos(a), 0.046 * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]]
    for s in (-1, 1): k.extrude(colour, [(-D / 2 + 0.004, 0), (-0.052, 0)] + arch[::-1][1:-1] + [(0.052, 0), (D / 2 - 0.004, 0), (D / 2 - 0.016, H - t), (-D / 2 + 0.016, H - t)], t, (s * (W / 2 - 0.040) - t / 2, 0, 0), plane="yz", bev=0.0022)
    k.box(colour, (W - 0.080 - t, 0.016, 0.060), (0, 0.030, H - t - 0.031), bev=0.0018); k.box("ash", (W, D, t), (0, 0, H - t / 2), bev=0.0050, segs=3, mode="fit")
    for s in (-1, 1): [k.cyl("pine_bare", 0.0042, 0.0014, (s * (W / 2 - 0.040), y, H - 0.0006), n=12, bev=0.0004) for y in (-0.062, 0.060)]
    for s in (-1, 1): k.col((t, D - 0.020, H - t), (s * (W / 2 - 0.040), 0, (H - t) / 2))
    k.col((W, D, t), (0, 0, H - t / 2)); k.done(1.7, "wood", "step stool", com=(0, 0, 0.13), friction=0.7)

def dumbbell(k, **_):
    R, L, g = 0.0500, 0.058, 0.118
    for s in (-1, 1): k.cyl("rubber", R, L, (s * (g / 2 + L / 2), 0, 0), axis="x", n=6, origin="center", bev=0.0055); k.cyl("dark_grey", R * 0.62, 0.0012, (s * (g / 2 + L + 0.0002), 0, 0), axis="x", n=24, origin="center", bev=0.0003)
    k.tube("chrome", [(-g / 2 - 0.004, 0, 0), (-g * 0.25, 0, 0), (0, 0, 0), (g * 0.25, 0, 0), (g / 2 + 0.004, 0, 0)], 0.0138, 14, smooth=4, scale=[0.86 + 0.14 * math.cos(math.pi * (i / 16 - 0.5)) ** 2 for i in range(17)])
    v = max(p.co.y for p in k.parts[0].data.vertices); up = v > R * 0.95                          # which way the corners of the hexagon look
    for s in (-1, 1):
        for j in range(3): k.col((L, R, 2 * R * 0.866), (s * (g / 2 + L / 2), 0, 0), (60 * j + (0 if up else 30), 0, 0))
    k.col((g, 0.024, 0.024), (0, 0, 0)); k.done(4.54, "rubber", "dumbbell", rest="lie", friction=0.8)

def lint(k, **_):
    k.sphere("terry_grey", 0.021, n=16, scale=(1.25, 1.0, 0.72)); s = k.seed; k.bend(lambda P: P * (1 + 0.20 * noise(P, 95, 3 + s) + 0.12 * noise(P, 240, 9 + s))[:, None], angle=120); k.done(0.002, "fabric", "lint", friction=0.9)

def tube(k, **_):
    r, L = 0.0212, 0.101; k.lathe("kraft_paper", [(r, -L / 2), (r, L / 2), (r - 0.0009, L / 2), (r - 0.0009, -L / 2), (r, -L / 2)], n=28, rot=(0, 90, 0)); k.box("white", (0.030, 0.0007, 0.012), (0.018, -r * 0.62, r * 0.80), (52, 0, 6), bev=0); k.done(0.005, "paper", "empty roll", rolls=True)

def pawn(k, **_):
    k.lathe("black_enamel", [(0, 0), (0.0142, 0), (0.0148, 0.002), (0.0140, 0.0056), (0.0126, 0.0076), (0.0098, 0.0105), (0.0068, 0.018), (0.0056, 0.027), (0.0066, 0.0300), (0.0094, 0.0312), (0.0094, 0.0330), (0.0062, 0.0342)] + [(0.0091 * math.cos(a), 0.0415 + 0.0091 * math.sin(a)) for a in [math.radians(q) for q in range(-50, 91, 20)]], n=28); k.done(0.022, "wood", "pawn")

def dart(k, colour="blue", **_):
    k.cyl(colour, 0.0064, 0.060, (-0.034, 0, 0), axis="x", n=16, bev=0.0008); k.lathe("orange", [(0, 0), (0.0066, 0), (0.0068, 0.0012), (0.0067, 0.0060), (0.0050, 0.0100), (0, 0.0112)], (0.025, 0, 0), (0, 90, 0), n=16); k.done(0.0013, "foam", "foam dart", rolls=True, restitution=0.3)

def submarine(k, **_):
    n = 13; X = [-0.066 + 0.132 * i / (n - 1) for i in range(n)]; k.lathe("yellow", [(0, X[0])] + [(0.0265 * max(0.0, 1 - abs(x / 0.0668) ** 2.6) ** 0.5 + 0.0002, x) for x in X[1:-1]] + [(0, X[-1])], (0, 0, 0), (0, 90, 0), n=28)
    k.cyl("yellow", 0.0150, 0.024, (0.008, 0, 0.021), n=20, r2=0.0125, bev=0.003); k.tube("dark_grey", [(0.012, 0, 0.040), (0.012, 0, 0.056), (0.024, 0, 0.0565)], 0.0032, 10, fillet=0.004); [k.cyl("red", 0.0068, 0.0032, (x, s * 0.0250, 0.002), axis="y", n=18, origin="center", bev=0.0010) for x in (-0.026, 0.002, 0.030) for s in (-1, 1)]
    k.box("red", (0.018, 0.058, 0.0050), (-0.050, 0, 0), bev=0.0018); k.box("red", (0.018, 0.0050, 0.046), (-0.050, 0, 0.004), bev=0.0018); k.box("dark_grey", (0.0034, 0.034, 0.008), (-0.069, 0, 0), (28, 0, 0), bev=0.0012); k.box("dark_grey", (0.070, 0.022, 0.010), (0.004, 0, -0.0262), bev=0.003)
    k.col((0.110, 0.040, 0.040), (0, 0, 0)); k.col((0.070, 0.022, 0.012), (0.004, 0, -0.0252)); k.col((0.020, 0.060, 0.007), (-0.050, 0, 0)); k.col((0.028, 0.028, 0.036), (0.008, 0, 0.034)); k.done(0.085, "plastic", "toy submarine")

build = assembler({"bin_steel": bin_steel, "bin_bag": bin_bag, "bin_pedal": bin_pedal, "kid_stool": kid_stool, "dumbbell": dumbbell, "lint": lint, "tube": tube, "pawn": pawn, "dart": dart, "submarine": submarine})
