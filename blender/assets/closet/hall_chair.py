"""Seats that wait for guests. kind: folding (steel folding chair, folded, stands upright; n 0 beige with the stencil of the school, 1 the same without, a dent), camp (camp chair in its sleeve, stands). Origin: base, middle; front -Y = the side one sits on. TOUCH = (y, z) of the point that meets the wall when the folding chair leans against it with its back: the middle of the upper edge of the back rest, not the frame."""
import math
import numpy as np
import hl
from hall_kit import assembler
META = {"id": "hall_chair", "size": [0.47, 0.062, 0.98], "room": "f1_foyer"}
DEPTH = {"folding": 0.062, "camp": 0.145}; HIGH = {"folding": 0.980, "camp": 0.900}; TOUCH = (0.0115, 0.945)

def folding(k, n=0, **_):
    """22 mm steel tube. Front frame: legs that go up and carry the back. Rear frame inside it, folded into the same plane, the seat pan folded up between them."""
    c = "%chair_beige"; R = 0.0111; W, H = 0.458, 0.980; ya, yb = -0.016, 0.0165; r = k.r
    k.tube(c, [(-W / 2 + R, ya, 0.018), (-W / 2 + R, ya, 0.55), (-W / 2 + R + 0.004, ya, H - R), (W / 2 - R - 0.004, ya, H - R), (W / 2 - R, ya, 0.55), (W / 2 - R, ya, 0.018)], R, 10, fillet=0.055, dens=1.2)
    w2 = W / 2 - 0.030; k.tube(c, [(-w2, yb, 0.030), (-w2, yb, 0.640), (w2, yb, 0.640), (w2, yb, 0.030)], R, 10, fillet=0.040, dens=1.2)
    for z, y, w in ((0.150, ya, W / 2 - R), (0.110, yb, w2)): k.tube(c, [(-w, y, z), (w, y, z)], 0.0075, 8, dens=1.2)          # stretchers
    for s in (-1, 1):
        for x, y, z in ((s * (W / 2 - R), ya, 0.0), (s * w2, yb, 0.012)): k.lathe("%chair_rubber", [(0, 0), (0.0135, 0), (0.0145, 0.002), (0.0135, 0.034), (0.0113, 0.036)], (x, y, z), n=12, dens=0)
        k.box("zinc", (0.0030, 0.030, 0.090), (s * (W / 2 - 0.0245), 0.0005, 0.560), bev=0.001, segs=1, dens=1.2); k.cyl("zinc_screw", 0.0070, 0.0050, (s * (W / 2 - 0.0225), ya - 0.004, 0.560 + 0.030), axis="y", n=10, bev=0.001, dens=0)
    # back rest: pressed sheet, bent round the sitter; seat pan with a rolled edge
    X, Z = np.linspace(-1, 1, 9), np.linspace(0, 1, 5); k.grid(c, [[(x * (W / 2 - 0.018), ya + 0.004 + 0.018 * (1 - x * x) - 0.004 * math.cos(math.pi * z), 0.760 + 0.185 * z) for x in X] for z in Z], 0.0030, dens=0.5)
    sx, z0, z1 = W / 2 - 0.047, 0.215, 0.605; k.grid(c, [[(x * sx * (1 - 0.06 * z), -0.0025 + 0.005 * (1 - x * x) * math.sin(math.pi * z), z0 + (z1 - z0) * z) for x in X] for z in Z], 0.0024, dens=0.5); k.tube(c, [(x * (1 - 0.06 * (z - z0) / (z1 - z0)), 0.0010, z) for x, z in [(a, b + (z0 + z1) / 2) for a, b in hl.rounded_rect(2 * sx, z1 - z0, 0.040, 3)]], 0.0048, 6, closed=True, dens=0.8)
    if n % 2 == 0: k.stick("%stencil", (0, ya + 0.0250, 0.8475), (0, 0, 180), w=0.215, nx=8, fn=lambda P: P + np.stack([0 * P[:, 0], 0.018 * (P[:, 0] / (W / 2 - 0.018)) ** 2, 0 * P[:, 0]], 1))          # on the back, where the janitor sprayed it
    k.col((W, 0.0285, 0.620), (0, ya, 0.310)); k.col((W - 0.060, 0.0240, 0.620), (0, 0.0175, 0.340)); k.col((0.200, 0.0385, 0.330), (0, -0.00775, 0.780)); k.col((W, 0.0220, 0.040), (0, ya, 0.960))          # front frame, rear frame, back rest, top bar
    k.done(3.40, "metal_thin", "folding chair")

def camp(k, look="green", **_):
    """Sleeve of 90 cm, 14 cm thick, the cord at the mouth is not pulled tight: two rubber feet and a cup holder rim look out."""
    c = "%nylon_" + look; H = 0.840; r = 0.066; S = []; ph = k.seed * 2.1
    for i in range(12):
        v = i / 11; q = r * (0.90 + 0.12 * math.sin(math.pi * v) + (0.05 if v < 0.1 else 0)) * (1 if i < 10 else (0.97, 0.80)[i - 10]); S.append([(q * math.cos(a) * 1.06 + 0.004 * math.sin(6 * v + ph), q * math.sin(a) * 0.96 * (1 + 0.05 * math.sin(3 * a + 7 * v + ph)), H * v) for a in [2 * math.pi * j / 16 for j in range(16)]])
    k.loft(c, S, angle=68, dens=0.5)
    for x, y, z in ((0.022, -0.012, 0.890), (-0.020, 0.014, 0.874), (0.002, 0.030, 0.860), (-0.026, -0.022, 0.852)): k.tube("%chair_rubber", [(x, y, H - 0.02), (x, y, z)], 0.0105, 8, dens=0.5)
    k.cord("%string", [(0.050, -0.020, H - 0.012), (0.072, -0.030, H - 0.060), (0.075, -0.034, H - 0.150), (0.072, -0.030, H - 0.200)], 0.0018, 4, 3); k.cyl("black", 0.0075, 0.020, (0.072, -0.030, H - 0.215), n=8, dens=0)
    k.sweep("black", hl.catmull([(-0.064, -0.006, 0.130), (-0.082, -0.010, 0.260), (-0.090, -0.008, 0.440), (-0.080, -0.004, 0.620), (-0.064, 0.0, 0.720)], 4), hl.rounded_rect(0.0030, 0.030, 0.001, 1), up=(1, 0, 0), dens=0); k.col((0.128, 0.120, H), (0, 0, H / 2)); k.col((0.070, 0.070, 0.050), (0, 0, H + 0.020)); k.done(3.10, "fabric", "camp chair", friction=0.8)

build = assembler({"folding": folding, "camp": camp})
TRY = [{"kind": "folding"}, {"kind": "folding", "n": 1}, {"kind": "camp"}]
