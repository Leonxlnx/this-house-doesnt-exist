"""Plastic buckets. kind: plain (11 litres, wire handle fallen on the rim), mop (oval, with a wringer basket in one half). colour: grey, blue, red, mint, orange, white. Things can be thrown in."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise, ring_xy
META = {"id": "bucket", "size": [0.31, 0.30, 0.27], "room": "f1_laundry"}

def _bail(k, b, z, h, lean, grip="white", r=0.0023):
    i0 = len(k.parts); W = [(b * math.cos(a), 0, h * math.sin(a) ** 0.85) for a in [math.pi * i / 18 for i in range(19)]]; k.tube("zinc_screw", [(b + 0.004, 0, -0.012)] + W + [(-b - 0.004, 0, -0.012)], r, 6); k.cyl(grip, 0.0098, 0.095, (0, 0, h), axis="x", n=12, origin="center", bev=0.002); k.turn(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(lean), 4, "X"), i0)

def plain(k, colour="grey", **_):
    R, r0, h, t = 0.143, 0.104, 0.262, 0.0022; f = lambda z: r0 + (R - r0) * z / h
    out = [(0, 0.004), (r0 - 0.012, 0.004), (r0 - 0.010, 0.0), (r0 - 0.002, 0.0), (r0, 0.003)] + [(f(z) + e, z) for z, e in ((0.075, 0), (0.0765, 0.0014), (0.0805, 0.0014), (0.082, 0), (0.200, 0), (0.2015, 0.0030), (0.2065, 0.0030), (0.208, 0))] + [(R, h - 0.012), (R + 0.0060, h - 0.0115), (R + 0.0072, h - 0.0060), (R + 0.0062, h - 0.0008), (R + 0.0020, h), (R - t, h - 0.0010), (f(0.008) - t, 0.0085), (r0 - 0.010, 0.0062), (0, 0.0062)]
    k.lathe(colour, out, n=48); s0 = k.seed
    def spout(P):          # pulled lip at -Y, walls that are not perfectly round any more
        a = np.arctan2(P[:, 0], -P[:, 1]); q = np.exp(-(a / 0.20) ** 2) * np.clip((P[:, 2] - 0.215) / 0.047, 0, 1) ** 1.5; r = np.hypot(P[:, 0], P[:, 1]); d = np.stack([P[:, 0], P[:, 1]], 1) / np.maximum(r, 1e-6)[:, None]; o = 0.0024 * np.cos(2 * np.arctan2(P[:, 1], P[:, 0]) + s0) * P[:, 2] / h; P = P.copy(); P[:, :2] += d * (q * 0.016 + o * (r > 0.05))[:, None]; return P
    k.bend(spout)
    for s in (-1, 1): k.box(colour, (0.014, 0.034, 0.040), (s * (f(0.232) + 0.0045), 0, 0.232), (0, s * 8, 0), bev=0.004); k.cyl("zinc_screw", 0.0050, 0.006, (s * (f(0.232) + 0.0120), 0, 0.236), axis="x", n=10, origin="center", bev=0.001)
    b = f(0.236) + 0.0150; _bail(k, b, 0.236, 0.118, -76 if k.seed % 2 == 0 else 74, "white"); k.cup(R - 0.006, h, 0.007, 10, 0, 0.007); k.done(0.62, "plastic", "bucket", restitution=0.3)

def mop(k, colour="yellow", **_):
    W, D, h, t = 0.385, 0.265, 0.250, 0.0025; f = lambda z: 0.80 + 0.20 * z / h; o = [ring_xy(W * f(0) * 0.94, D * f(0) * 0.94, 0.0, 0.08, 6)] + [ring_xy(W * f(z) + e, D * f(z) + e, z, 0.10 * f(z), 6) for z, e in ((0.004, 0), (0.11, 0), (0.112, 0.004), (0.118, 0.004), (0.120, 0), (0.238, 0), (0.239, 0.012), (0.248, 0.014), (0.250, 0.010))]; i = [ring_xy(W * f(z) - 2 * t, D * f(z) - 2 * t, z, 0.10 * f(z) - t, 6) for z in (0.250, 0.12, 0.0060)]
    k.loft(colour, o + i, angle=45); x0 = -0.085; bz = 0.165; n = 18                            # the wringer: a slotted basket sunk into the left half
    k.lathe("dark_grey", [(0.074, h + 0.004), (0.084, h + 0.006), (0.086, h + 0.002), (0.078, h - 0.004), (0.074, h + 0.004)], (x0, 0, 0), n=28); k.lathe("dark_grey", [(0, h - 0.108), (0.050, h - 0.104), (0.054, h - 0.098), (0.050, h - 0.100), (0, h - 0.104)], (x0, 0, 0), n=24)
    for q in range(n): a = 2 * math.pi * q / n; k.sweep("dark_grey", [(x0 + 0.0775 * math.cos(a), 0.0775 * math.sin(a), h - 0.001), (x0 + 0.070 * math.cos(a + 0.05), 0.070 * math.sin(a + 0.05), h - 0.050), (x0 + 0.053 * math.cos(a + 0.14), 0.053 * math.sin(a + 0.14), h - 0.103)], hl.rounded_rect(0.0110, 0.0024, 0.0008, 1), up=(math.cos(a), math.sin(a), 0))
    [k.box("dark_grey", (0.012, 0.045, 0.012), (x0, s * 0.108, h + 0.001), bev=0.003) for s in (-1, 1)]
    for s in (-1, 1): k.cyl(colour, 0.0105, 0.012, (s * (W / 2 - 0.001), 0, 0.226), axis="x", n=12, origin="center", bev=0.002)
    _bail(k, W / 2 + 0.006, 0.226, 0.128, 79, "black"); k.col((W * 0.80, D * 0.80, 0.007), (0, 0, 0.0035))
    for s in (-1, 1): k.col((0.006, D * 0.62, h), (s * W * 0.455, 0, h / 2), (0, s * 8, 0)); k.col((W * 0.62, 0.006, h), (0, s * D * 0.445, h / 2), (-s * 6, 0, 0)); [k.col((0.006, 0.105, h), (s * W * 0.385, q * D * 0.375, h / 2), (0, 0, q * s * 45)) for q in (-1, 1)]
    k.done(1.05, "plastic", "mop bucket", restitution=0.3)

build = assembler({"plain": plain, "mop": mop})
