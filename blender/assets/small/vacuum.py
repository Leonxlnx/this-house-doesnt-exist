"""Upright vacuum cleaner that has been used every Saturday for years: dirt cup a third full, cable wound a little carelessly on its two hooks, a strip of tape round the hose. colour: red_enamel (dark red), blue, grey."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise
META = {"id": "vacuum", "size": [0.31, 0.34, 1.12], "room": "f1_laundry"}

def _sec(w, d, z, r, y=0.0, shear=0.0): return [(x, q + y, z + shear * q) for x, q in hl.rounded_rect(w, d, min(r, min(w, d) * 0.49), 5)]

def vacuum(k, colour="red", **_):
    r = k.r; body = "dark_grey"; tilt = Matrix.Translation((0, 0.060, 0.075)) @ Matrix.Rotation(math.radians(-6.5), 4, "X")
    # floor head: flat wedge, front bumper, brush slot, wheels
    S = []
    for y, w, h, z0 in ((-0.170, 0.262, 0.018, 0.018), (-0.166, 0.284, 0.034, 0.012), (-0.140, 0.300, 0.054, 0.010), (-0.075, 0.304, 0.074, 0.010), (0.000, 0.296, 0.090, 0.010), (0.060, 0.262, 0.094, 0.012), (0.105, 0.200, 0.084, 0.016), (0.118, 0.180, 0.060, 0.022)): S.append([(x, y, z0 + h / 2 + z) for x, z in hl.rounded_rect(w, h, min(0.022, h * 0.42), 5)])
    k.loft(colour, S, angle=55); k.sweep("rubber", [(-0.146, -0.040, 0.026), (-0.151, -0.120, 0.026), (-0.138, -0.166, 0.026), (0, -0.174, 0.026), (0.138, -0.166, 0.026), (0.151, -0.120, 0.026), (0.146, -0.040, 0.026)], hl.rounded_rect(0.007, 0.016, 0.003, 2), smooth=4)
    k.box("@dt_clear", (0.205, 0.060, 0.003), (0, -0.112, 0.0735), (16, 0, 0), bev=0.001); k.box("rubber", (0.200, 0.055, 0.002), (0, -0.112, 0.0705), (16, 0, 0), bev=0)
    k.cyl("bristle_dark", 0.018, 0.262, (0, -0.128, 0.020), axis="x", n=12, origin="center", bev=0.002)
    for s in (-1, 1): k.cyl("rubber", 0.040, 0.024, (s * 0.138, 0.070, 0.040), axis="x", n=20, origin="center", bev=0.006); k.cyl("grey", 0.022, 0.026, (s * 0.139, 0.070, 0.040), axis="x", n=16, origin="center", bev=0.002); k.cyl("rubber", 0.012, 0.020, (s * 0.09, -0.060, 0.012), axis="x", n=12, origin="center", bev=0.003)
    # body, leaning back a little
    i0 = len(k.parts); k.loft(body, [_sec(0.150, 0.120, -0.020, 0.05), _sec(0.176, 0.150, 0.030, 0.055), _sec(0.184, 0.158, 0.100, 0.055), _sec(0.180, 0.150, 0.135, 0.055), _sec(0.150, 0.080, 0.150, 0.035, 0.034)], angle=55)
    k.cyl("@dt_clear", 0.066, 0.200, (0, -0.012, 0.146), n=32, bev=0.004); k.cyl("terry_grey", 0.0615, 0.052, (0, -0.012, 0.150), n=20, bev=0.010); k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], (P[:, 2] > 0.17) * 0.014 * noise(P, 30, 5)], 1)); k.lathe("grey", [(0, 0.176), (0.030, 0.176), (0.034, 0.190), (0.030, 0.330), (0, 0.332)], (0, -0.012, 0), n=20)          # dirt cup with dust and filter
    k.lathe(colour, [(0.0660, 0.146), (0.0715, 0.147), (0.0720, 0.160), (0.0670, 0.163), (0.0660, 0.146)], (0, -0.012, 0), n=32); k.lathe(colour, [(0, 0.394), (0.030, 0.392), (0.058, 0.384), (0.0725, 0.366), (0.0730, 0.342), (0.0670, 0.339), (0, 0.339)], (0, -0.012, 0), n=32); k.sweep(body, [(0, -0.060, 0.388), (0, -0.074, 0.418), (0, -0.040, 0.436), (0, 0.004, 0.424), (0, 0.018, 0.396)], hl.rounded_rect(0.026, 0.012, 0.004, 3), up=(1, 0, 0), smooth=4)
    k.loft(body, [_sec(0.150, 0.066, 0.148, 0.026, 0.040), _sec(0.140, 0.062, 0.300, 0.026, 0.042), _sec(0.132, 0.064, 0.420, 0.028, 0.040), _sec(0.090, 0.058, 0.480, 0.026, 0.040), _sec(0.046, 0.044, 0.520, 0.020, 0.040)], angle=55)
    k.picture("vac_badge", 0.100, 0.0275, (0, -0.0772, 0.066)); k.lathe("chrome", [(0.0125, 0.515), (0.0125, 0.880), (0, 0.880)], (0, 0.040, 0), n=16)
    k.loft(body, [[(x, 0.040 + y0 + y * c - 0 * y, z0 + y * s_) for x, y in hl.rounded_rect(w, d, min(w, d) * 0.45, 4)] for y0, z0, w, d, c, s_ in ((0, 0.862, 0.032, 0.032, 1, 0), (0, 0.900, 0.034, 0.034, 1, 0), (-0.004, 0.935, 0.036, 0.036, 0.97, 0.2), (-0.022, 0.975, 0.036, 0.032, 0.9, 0.45), (-0.050, 1.010, 0.034, 0.030, 0.6, 0.8), (-0.090, 1.030, 0.033, 0.029, 0.25, 0.97), (-0.130, 1.030, 0.030, 0.026, 0, 1), (-0.142, 1.030, 0.018, 0.014, 0, 1))], angle=60); k.box(colour, (0.016, 0.030, 0.006), (0, -0.050 + 0.040, 1.029), (-24, 0, 0), bev=0.002)
    for z, d in ((0.560, 1), (0.830, -1)): k.box(body, (0.030, 0.034, 0.028), (0, 0.040, z), bev=0.005); k.box(body, (0.020, 0.040, 0.010), (0, 0.082, z), bev=0.003); k.box(body, (0.020, 0.009, 0.034), (0, 0.100, z - d * 0.013), bev=0.003)
    # cable: long loops over the two hooks, one loop hangs lower
    P = []; n = 8
    for i in range(n):
        dy = 0.068 + 0.0036 * (i % 5) + 0.002 * r.random(); w = 0.014 + 0.0020 * i + 0.004 * r.random(); lo = 0.548 - (0.045 if i == 6 else 0.004 * r.random()); hi = 0.842 + 0.004 * (i % 3); sg = 1
        P += [(-w, dy, lo + 0.035), (-w * 1.4, dy, (lo + hi) / 2), (-w, dy, hi - 0.030), (0, dy + 0.001, hi + 0.002), (w, dy, hi - 0.030), (w * 1.4, dy, (lo + hi) / 2), (w, dy, lo + 0.035), (0, dy + 0.001, lo - 0.002)]
    P += [(-0.022, 0.095, 0.62), (-0.030, 0.099, 0.70)]; k.tube("rubber", P, 0.0033, 5, smooth=2, dens=1.2); k.box("rubber", (0.026, 0.018, 0.034), (-0.031, 0.100, 0.722), (0, -10, 0), bev=0.004); [k.box("zinc_screw", (0.0016, 0.0064, 0.017), (-0.031 + 0.0032 + s * 0.0064, 0.100, 0.747), (0, -10, 0), bev=0) for s in (-1, 1)]
    # hose: up the right side, over a clip, back down
    hp = [(0.060, 0.070, 0.060), (0.112, 0.078, 0.090), (0.128, 0.060, 0.200), (0.120, 0.046, 0.340), (0.102, 0.044, 0.450), (0.070, 0.052, 0.520), (0.034, 0.072, 0.520), (0.004, 0.086, 0.440), (-0.020, 0.090, 0.330), (-0.030, 0.088, 0.180)]; H = hl.catmull(hp, 9); m = len(H); k.tube(body, H, 0.0165, 9, scale=[1.0 if i % 2 else 0.86 for i in range(m)], dens=0.25)
    j = int(m * 0.36); k.tube("duct", H[j:j + 3], 0.0177, 9, dens=0)          # somebody mended it
    k.turn(tilt, i0)
    k.fx("intake", {"fx": "intake"}, (0, -0.120, 0.004)); k.col((0.300, 0.285, 0.085), (0, -0.028, 0.054)); c = tilt @ Matrix.Identity(4); e = lambda s, at: k.col(s, tuple(tilt @ Vector(at)), (-6.5, 0, 0)); e((0.190, 0.165, 0.420), (0.004, 0.012, 0.190)); e((0.050, 0.070, 0.480), (0, 0.055, 0.700)); e((0.036, 0.170, 0.050), (0, -0.045, 1.010)); k.done(6.2, "plastic", "vacuum cleaner", com=(0, 0.040, 0.20), friction=0.7, behavior="vacuum")

build = assembler({"upright": vacuum})
