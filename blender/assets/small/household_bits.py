"""Bits that hang and stand about in a house. kind: fly_swatter (hung=True: origin = the hook under its loop), plug_freshener (sits in an outlet: origin = middle of its back on the wall), reed_diffuser, door_wedge."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise
META = {"id": "household_bits", "size": [0.56, 0.11, 0.02], "room": "f1_laundry"}

def fly_swatter(k, colour="mint", hung=False, **_):
    W, H, t = 0.102, 0.118, 0.0014; s = k.seed; i0 = len(k.parts)
    for i in range(13): x = (i / 12 - 0.5) * (W - 0.004); k.box(colour, (H - 0.004, 0.0016, t), (0.245 + H / 2, x, 0), bev=0)
    for i in range(15): y = (i / 14 - 0.5) * (H - 0.004); k.box(colour, (0.0016, W - 0.004, t * 0.9), (0.245 + H / 2 + y, 0, 0), bev=0)
    k.sweep(colour, [(0.245 + H / 2 + x, y, 0) for x, y in hl.rounded_rect(H, W, 0.014, 4)], hl.rounded_rect(0.0040, 0.0026, 0.0008, 1), closed=True); k.loft(colour, [[(x, y, z) for y, z in hl.rounded_rect(w, h, h * 0.45, 2)] for x, w, h in ((0.196, 0.008, 0.007), (0.226, 0.012, 0.007), (0.246, 0.050, 0.0034), (0.262, 0.056, 0.0022))])
    k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.090 * np.clip(P[:, 0] - 0.262, 0, 1) * P[:, 1] * 10 * (1 if s % 2 else -1) * 0.5 + 1.0 * np.clip(P[:, 0] - 0.250, 0, 1) ** 2], 1), last=len(k.parts) - i0)
    w = [(0.215, 0.0022, 0), (0.05, 0.0030, 0.0015), (-0.10, 0.0026, 0.004), (-0.150, 0.0040, 0.004), (-0.168, 0, 0.004), (-0.150, -0.0040, 0.004), (-0.10, -0.0026, 0.004), (0.05, -0.0030, 0.0015), (0.215, -0.0022, 0)]; k.tube("zinc_screw", w, 0.0012, 6, smooth=3); k.loft(colour, [[(x, y, 0.004 + z) for y, z in hl.rounded_rect(a, b, b * 0.45, 3)] for x, a, b in ((-0.176, 0.012, 0.006), (-0.170, 0.017, 0.010), (-0.120, 0.019, 0.011), (-0.066, 0.016, 0.010), (-0.056, 0.010, 0.006))])
    k.tube("zinc_screw", [(-0.168, 0.0036, 0.004), (-0.186, 0.0062, 0.004), (-0.198, 0, 0.004), (-0.186, -0.0062, 0.004), (-0.168, -0.0036, 0.004)], 0.0012, 6, smooth=3)          # eye to hang it up
    k.col((H, W, 0.008), (0.245 + H / 2, 0, 0.004)); k.col((0.420, 0.012, 0.010), (0.030, 0, 0.003))
    if hung: k.pose(Matrix.Translation((0, 0, -0.194)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "X")); k.done(0.045, "plastic", "fly swatter", rest=None, hang=[0, 0, 0])
    else: k.done(0.045, "plastic", "fly swatter")

def plug_freshener(k, level=0.5, **_):
    S = [[(x, -y, z) for x, z in [(a * w / 2 * abs(math.cos(t)) ** 0.7 * (1 if math.cos(t) >= 0 else -1) / a if a else 0, h / 2 * abs(math.sin(t)) ** 0.7 * (1 if math.sin(t) >= 0 else -1)) for a in (1,) for t in [2 * math.pi * j / 28 for j in range(28)]]] for y, w, h in ((0.0002, 0.050, 0.070), (0.004, 0.054, 0.074), (0.022, 0.052, 0.072), (0.034, 0.040, 0.058), (0.037, 0.024, 0.040))]
    k.loft("white", S, angle=60); k.lathe("@dt_clear", [(0, -0.052), (0.0120, -0.052), (0.0160, -0.047), (0.0165, -0.022), (0.0100, -0.013), (0.0100, -0.006)], (0, -0.024, -0.010), n=20); k.lathe("@dt_liquid_blue", [(0, -0.0508), (0.0110, -0.0508), (0.0148, -0.0465), (0.0150, -0.0508 + 0.030 * level), (0, -0.0508 + 0.030 * level)], (0, -0.024, -0.010), n=20); k.cyl("pine_bare", 0.0022, 0.038, (0, -0.024, -0.056), n=8, bev=0)
    for i in range(4): k.box("rubber", (0.022, 0.0012, 0.0018), (0, -0.0362 + 0.0010 * i * i * 0.4, 0.004 + i * 0.0052), bev=0)
    k.cyl("grey", 0.0060, 0.003, (0.0, -0.030, 0.030), axis="y", n=14, origin="center"); k.col((0.050, 0.036, 0.074), (0, -0.018, 0)); k.fixed("plug-in air freshener")

def reed_diffuser(k, level=0.45, **_):
    w, h = 0.062, 0.078; sec = lambda z, a, r: [(x, y, z) for x, y in hl.rounded_rect(a, a, r, 4)]; k.loft("@dt_clear", [sec(0, w * 0.94, 0.010), sec(0.002, w, 0.012), sec(h - 0.014, w, 0.012), sec(h - 0.004, w * 0.72, 0.016), sec(h, 0.028, 0.0135), sec(h + 0.012, 0.027, 0.0134)], angle=50, dens=0.9); q = 0.008 + (h - 0.026) * level; k.loft("@dt_liquid_amber", [sec(0.0065, w - 0.012, 0.007), sec(q, w - 0.010, 0.008)], angle=50); k.lathe("aged_white", [(0.0060, h + 0.0125), (0.0150, h + 0.0125), (0.0155, h + 0.0060), (0.0150, h - 0.0005), (0.0142, h - 0.0005)], n=22)
    r = k.r
    for i in range(7): a = 2 * math.pi * (i + r.random() * 0.6) / 7; o = r.uniform(0.030, 0.062); k.tube("pine_bare", [(-0.012 * math.cos(a), -0.012 * math.sin(a), 0.010), (0.004 * math.cos(a), 0.004 * math.sin(a), h + 0.012), (o * math.cos(a), o * math.sin(a), h + 0.012 + r.uniform(0.118, 0.140))], 0.00155, 5)
    k.box("cream", (0.036, 0.0003, 0.030), (0, -w / 2 - 0.0002, 0.034), bev=0); k.text("rubber", "fig & cedar", 0.0056, (0, -w / 2 - 0.0005, 0.034), (90, 0, 0), 0.0001)
    k.col((w, w, h), (0, 0, h / 2)); k.col((0.028, 0.028, 0.014), (0, 0, h + 0.006)); k.col((0.050, 0.050, 0.120), (0, 0, h + 0.075)); k.done(0.26, "glass", "reed diffuser", com=(0, 0, 0.028), breakable=True)

def door_wedge(k, colour="rubber", **_):
    L, w, h = 0.120, 0.044, 0.032; k.extrude(colour, [(-L / 2, 0), (L / 2, 0), (L / 2, h), (L / 2 - 0.018, h), (-L / 2, 0.004)], w, (0, w / 2, 0), (90, 0, 0), bev=0.0016, segs=2)
    for i in range(7): x = -L / 2 + 0.018 + i * 0.012; k.box(colour, (0.0030, w * 0.90, 0.0016), (x, 0, 0.0046 + (x + L / 2) * (h - 0.004) / (L - 0.018)), (0, -15.4, 0), bev=0.0005, segs=1)
    k.done(0.11, "rubber" if colour == "rubber" else "wood", "door wedge", friction=1.1)

build = assembler({"fly_swatter": fly_swatter, "plug_freshener": plug_freshener, "reed_diffuser": reed_diffuser, "door_wedge": door_wedge})
