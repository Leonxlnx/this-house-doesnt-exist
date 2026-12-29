"""Bottles and cans of the cleaning cupboard, all opened and partly used. kind: glass_cleaner (clear trigger bottle, blue, level 0..1), all_purpose (cream trigger bottle), bleach (white jug with a handle),
wood_polish, oil_spray, room_spray (spray cans; cap=False: cap lost)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise, ring_xy
META = {"id": "bottles", "size": [0.10, 0.065, 0.28], "room": "f1_laundry"}

def _body(z, w, d, r, z0=0.0): return [(x, y, z + z0) for x, y in hl.rounded_rect(w, d, min(r, min(w, d) * 0.495), 5)]

def _trigger(k, z, head="white", trig="blue", turn=0.0):
    """Trigger sprayer on a 28 mm neck, nozzle to -X."""
    i0 = len(k.parts); k.lathe(head, [(0, 0), (0.0150, 0)] + [(0.0150 + (0.0006 if i % 2 else 0), 0.001 + i * 0.0022) for i in range(8)] + [(0.0140, 0.0185), (0, 0.0185)], n=24)
    S = []
    for x, zc, w, h in ((0.022, 0.036, 0.013, 0.010), (0.019, 0.037, 0.019, 0.024), (0.004, 0.038, 0.021, 0.030), (-0.014, 0.043, 0.021, 0.022), (-0.034, 0.047, 0.0185, 0.0165), (-0.0445, 0.048, 0.0165, 0.0150)): S.append([(x, y, zc + q) for y, q in hl.rounded_rect(w, h, 0.0045, 3)])
    k.loft(head, S, angle=50); k.box(trig, (0.0100, 0.0170, 0.0170), (-0.0490, 0, 0.048), bev=0.0022); k.cyl("dark_grey", 0.0022, 0.002, (-0.0535, 0, 0.048), (0, 0, 180), axis="x", n=8, bev=0); a = math.radians(turn); k.fx("nozzle", {"fx": "nozzle"}, (-0.057 * math.cos(a), -0.057 * math.sin(a), z + 0.048), (0, 0, turn - 90))
    k.sweep(trig, [(-0.020, 0, 0.036), (-0.026, 0, 0.024), (-0.030, 0, 0.010), (-0.034, 0, -0.004), (-0.041, 0, -0.014)], hl.rounded_rect(0.0135, 0.0042, 0.0016, 2), up=(1, 0, 0.3), smooth=2); k.turn(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z"), i0)

def glass_cleaner(k, level=0.6, **_):
    secs = [(0.0, 0.080, 0.046), (0.003, 0.092, 0.058), (0.010, 0.096, 0.062), (0.060, 0.096, 0.062), (0.120, 0.095, 0.061), (0.150, 0.090, 0.058), (0.170, 0.072, 0.050), (0.190, 0.046, 0.040), (0.205, 0.031, 0.030), (0.215, 0.0275, 0.0275), (0.222, 0.0275, 0.0275)]
    k.loft("@dt_clear", [_body(z, w, d, 0.022) for z, w, d in secs], angle=60, dens=0.1); top = 0.004 + 0.165 * level; L = [s for s in secs if s[0] < top - 0.002]; a = np.array(secs); w = np.interp(top, a[:, 0], a[:, 1]); d = np.interp(top, a[:, 0], a[:, 2])
    k.loft("@dt_liquid_blue", [_body(max(z, 0.0025), w_ - 0.0028, d_ - 0.0028, 0.020) for z, w_, d_ in L + [(top, w, d)]], angle=60, dens=1.0); k.cyl("white", 0.0020, 0.200, (0.004, 0, 0.012), (0, 2, 0), n=6, bev=0)
    k.picture("glass_cleaner", 0.066, 0.097, (0, -0.0314, 0.066), nx=4, ny=4, fn=lambda P: P + 0.00025 * noise(P, 90, 3)[:, None] * [0, 1, 0] - [0, 0.0001, 0]); k.picture("back_label", 0.066, 0.080, (0, 0.0314, 0.066), (0, 0, 180)); _trigger(k, 0.221, "white", "blue", k.r.uniform(-14, 14))
    k.col((0.094, 0.060, 0.155), (0, 0, 0.078)); k.col((0.062, 0.044, 0.045), (0, 0, 0.176)); k.col((0.075, 0.021, 0.055), (-0.016, 0, 0.250)); k.done(0.09 + 0.72 * level, "liquid_full", "glass cleaner", heavy=True, behavior="sprayer", jet="trigger", grip={"rot": [0, 0, -90], "upright": True})

def all_purpose(k, level=0.5, colour="cream", **_):
    secs = [(0.0, 0.066, 0.046), (0.003, 0.080, 0.056), (0.012, 0.085, 0.060), (0.110, 0.084, 0.060), (0.140, 0.078, 0.057), (0.160, 0.060, 0.048), (0.178, 0.040, 0.036), (0.190, 0.029, 0.028), (0.205, 0.0275, 0.0275)]
    k.loft(colour, [_body(z, w, d, 0.026) for z, w, d in secs], angle=60, dens=0.2 + 0.8 * level); k.bend(lambda P: P + 0.0006 * noise(P, 40, k.seed)[:, None] * [1, 1, 0]); k.picture("all_purpose", 0.060, 0.088, (0, -0.0312, 0.066)); k.picture("back_label", 0.060, 0.072, (0, 0.0312, 0.066), (0, 0, 180)); _trigger(k, 0.204, "green", "white", k.r.uniform(-14, 14))
    k.col((0.083, 0.058, 0.145), (0, 0, 0.073)); k.col((0.054, 0.042, 0.045), (0, 0, 0.165)); k.col((0.075, 0.021, 0.055), (-0.016, 0, 0.233)); k.done(0.07 + 0.50 * level, "liquid_full", "all-purpose cleaner", com=(0, 0, 0.03 + 0.05 * level), behavior="sprayer", jet="trigger", grip={"rot": [0, 0, -90], "upright": True})

def bleach(k, level=0.6, **_):
    secs = [(0.0, 0.118, 0.090), (0.004, 0.132, 0.104), (0.012, 0.138, 0.110), (0.130, 0.138, 0.110), (0.165, 0.130, 0.106), (0.200, 0.100, 0.090), (0.225, 0.062, 0.062), (0.240, 0.040, 0.040), (0.252, 0.038, 0.038)]
    k.loft("white", [_body(z, w, d, 0.030) for z, w, d in secs], angle=60, dens=0.2 + 0.8 * level); k.bend(lambda P: P + np.stack([0.0010 * noise(P, 22, k.seed), 0.0010 * noise(P, 22, k.seed + 5), 0 * P[:, 0]], 1)); k.picture("bleach", 0.088, 0.129, (0, -0.0560, 0.076)); k.picture("back_label", 0.080, 0.096, (0, 0.0560, 0.076), (0, 0, 180))
    k.sweep("white", [(0.034, 0, 0.226), (0.062, 0, 0.222), (0.082, 0, 0.196), (0.083, 0, 0.150), (0.070, 0, 0.118), (0.058, 0, 0.110)], hl.circle(0.0125, 10, 0.0095), up=(0, 1, 0), smooth=4); k.lathe("blue", [(0, 0.274), (0.0205, 0.274), (0.0225, 0.272)] + [(0.0228 + (0.0006 if i % 2 else 0), 0.270 - i * 0.0022) for i in range(9)] + [(0.0228, 0.248), (0, 0.248)], n=28)
    k.col((0.136, 0.108, 0.170), (0, 0, 0.086)); k.col((0.090, 0.070, 0.050), (0, 0, 0.195)); k.col((0.045, 0.045, 0.055), (0, 0, 0.246)); k.col((0.024, 0.020, 0.110), (0.078, 0, 0.170)); k.done(0.13 + 2.6 * level, "liquid_full", "bleach", com=(0, 0, 0.02 + 0.07 * level))

def _can(k, print_, cap, h=0.150, r=0.0262, name="spray can", mass=0.24, straw=False, lost=False, **_):
    k.lathe("steel_brushed", [(0, 0.0030), (r * 0.55, 0.0040), (r - 0.0040, 0.0008), (r - 0.0020, 0.0), (r + 0.0006, 0.0010), (r + 0.0006, 0.0030), (r, 0.0045), (r, h), (r + 0.0006, h + 0.0012), (r + 0.0004, h + 0.0032), (r - 0.0020, h + 0.0036), (r - 0.0050, h + 0.0080), (0.0170, h + 0.0135), (0.0150, h + 0.0150), (0.0120, h + 0.0155), (0.0115, h + 0.0120), (0, h + 0.0120)], n=36, dens=2.2); k.wrap(print_, r + 0.0003, h - 0.010, (0, 0, 0.0055), -180, 180, 36)
    k.cyl("white", 0.0055, 0.0130, (0, 0, h + 0.0115), n=12, bev=0.0016); k.cyl("dark_grey", 0.0010, 0.0008, (0, -0.0053, h + 0.0195), axis="y", n=6, bev=0)
    if not lost: k.lathe(cap, [(r - 0.0010, h + 0.0036), (r + 0.0002, h + 0.0040), (r - 0.0002, h + 0.0200), (r - 0.0014, h + 0.0330), (r - 0.0040, h + 0.0355), (0, h + 0.0362), (0, h + 0.0342), (r - 0.0050, h + 0.0335), (r - 0.0022, h + 0.0200), (r - 0.0020, h + 0.0040), (r - 0.0010, h + 0.0036)], n=32)
    if straw: k.tube("red", [(0.012, -r - 0.0016, h - 0.105), (0.014, -r - 0.0010, h + 0.018)], 0.0011, 6); k.box("duct" if False else "brown_tape", (0.016, 0.0004, 0.011), (0.013, -r - 0.0028, h - 0.040), bev=0)
    if lost: k.fx("nozzle", {"fx": "nozzle"}, (0, -0.0066, h + 0.0195))
    k.done(mass, "metal_thin", name, collider="cylinder", **({"behavior": "sprayer", "jet": "can", "grip": {"rot": [0, 0, 180], "upright": True}} if lost else {}))

build = assembler({"glass_cleaner": glass_cleaner, "all_purpose": all_purpose, "bleach": bleach, "wood_polish": lambda k, cap=True, **p: _can(k, "polish_can", "brass" if False else "orange", 0.185, 0.0262, "furniture polish", 0.27, lost=not cap),
                   "oil_spray": lambda k, cap=True, **p: _can(k, "oil_can", "red", 0.150, 0.0262, "penetrating oil", 0.24, True, lost=not cap), "room_spray": lambda k, cap=True, **p: _can(k, "fresh_can", "white", 0.165, 0.0262, "room spray", 0.22, lost=not cap)})
