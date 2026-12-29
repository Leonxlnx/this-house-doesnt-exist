"""Bin bags. kind: full (tied kitchen bag, leans where it is put; slumped by seed), roll (new roll, first bag pulled out), box (carton with a slot, a bag corner looks out)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise, scan, get_co
META = {"id": "bin_bags", "size": [0.50, 0.48, 0.55], "room": "garage"}

def full(k, size=0.50, **_):
    o = scan("trashbag", tris=3600); P = get_co(o); e = np.ptp(P, axis=0); c = (P.min(0) + P.max(0)) / 2; s = size / max(e[0], e[1]); o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-c[0], -c[1], -P[:, 2].min()))); k.keep(o, "trashbag", "cover", dens=0.1); P = get_co(o); h = P[:, 2].max()
    if k.seed: k.bend(lambda P: P * [1, 1, 1 - 0.05 * (k.seed % 3)] + np.stack([0.016 * noise(P, 5, k.seed), 0.016 * noise(P, 5, k.seed + 3), 0 * P[:, 0]], 1) * np.clip(P[:, 2:3] / 0.1, 0, 1), angle=75)
    k.done(2.8, "foam", "bin bag", com=(0, 0, h * 0.30), friction=0.8, restitution=0.02)

def roll(k, colour="black", **_):
    w, n = 0.215, 46; P = []; T = 7.0
    prof = [(x, z) for x, z in hl.rounded_rect(0.0019, w, 0.0007, 1)]; path = [((0.0120 + 0.0024 * t + 0.0004 * math.sin(9 * t)) * math.cos(2 * math.pi * t), (0.0120 + 0.0024 * t + 0.0004 * math.sin(9 * t)) * math.sin(2 * math.pi * t), 0.0010 * math.sin(7 * t)) for t in [T * i / 126 for i in range(127)]]; R = 0.0120 + 0.0024 * T
    path += [(R + 0.0005, 0.010, 0), (R + 0.0025, 0.020, 0), (R + 0.008, 0.029, 0), (R + 0.017, 0.034, 0), (R + 0.027, 0.036, 0)]; k.sweep(colour, path, prof, up=(0, 0, 1), smooth_angle=None) if False else k.sweep(colour, path, prof, up=(0, 0, 1)); k.turn(Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(-62), 4, "Z")); k.box("orange", (0.0008, 0.030, 0.052), (R + 0.0004, 0, 0), bev=0) if False else None
    k.wrap("orange", R + 0.0012, 0.045, (0, 0, -0.030), -170, 120, 26, dens=0) if False else None; k.done(0.24, "plastic", "roll of bin bags", rest="lie", friction=0.6)

def box(k, **_):
    w, d, h, t = 0.232, 0.072, 0.096, 0.0006; k.box("@cardboard", (w, d, h), (0, 0, h / 2), bev=0.0010, segs=1); k.bend(lambda P: P + 0.0016 * noise(P, 12, k.seed)[:, None] * [0, 1, 0]); k.picture("bag_box", w - 0.002, h - 0.002, (0, -d / 2 - 0.0012, h / 2), nx=6, ny=2, fn=lambda P: P + np.stack([0 * P[:, 0], 0.0010 * noise(P, 12, k.seed), 0 * P[:, 0]], 1)); k.picture("bag_box", w - 0.002, d - 0.002, (0, 0, h + 0.0006), (-90, 0, 0))
    k.box("rubber", (0.150, 0.016, 0.0006), (0, 0.004, h + 0.0010), bev=0); V = [[(x * (0.055 - 0.018 * t_) + 0.010 * math.sin(9 * t_ + x * 3), 0.004 + 0.0035 * math.sin(x * 7 + 4 * t_) + 0.020 * t_ * t_ + s, h + 0.052 * t_ - 0.006) for x, s in [(-1, 0), (-0.6, 0), (-0.2, 0), (0.2, 0), (0.6, 0), (1, 0), (0.6, 0.0018), (0.2, 0.0018), (-0.2, 0.0018), (-0.6, 0.0018)]] for t_ in (0, 0.25, 0.5, 0.75, 1.0)]; k.loft("black", V, angle=70); k.col((w, d, h), (0, 0, h / 2)); k.done(0.42, "cardboard", "box of bin bags")

build = assembler({"full": full, "roll": roll, "box": box})
