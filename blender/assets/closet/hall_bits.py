"""Odds and ends of a cupboard. kind: buttons (jar of buttons, the lid is from another jar), candles (box of dinner candles, end flap open), woollies (a heap of hats and mittens for a bin of 30 x 22 cm, 12 cm high), sewing (sewing basket with a lid that hinges, spools, pin cushion). Origin: base, middle; front -Y."""
import math
import numpy as np
import hl
from hall_kit import st, Matrix, assembler
META = {"id": "hall_bits", "size": [0.094, 0.094, 0.15], "room": "f1_mudhall"}

def buttons(k, **_):
    """Pint jar, two thirds full: the buttons are a print round a solid core, a few real ones on top."""
    r, h = 0.0435, 0.128; k.cyl("@dt_clear", r, h, (0, 0, 0), n=26, bev=0.0040, dens=0); k.cyl("$paper", r - 0.0042, 0.082, (0, 0, 0.0035), n=24, bev=0.002, dens=0.7); k.wrap("%buttons", r - 0.0034, 0.0800, (0, 0, 0.0045), n=24); k.lay("%buttons", (0, 0, 0.0862), 20, w=0.064); q = k.r
    for i, c in enumerate(("red", "%ribbon_white", "blue", "yellow", "%book_tan", "black", "%ribbon_white", "green")): a = i * 2.4; s = 0.010 + 0.0028 * i; k.cyl(c, q.uniform(0.0055, 0.0095), 0.0022, (s * math.cos(a), s * math.sin(a), 0.0866 + 0.0016 * (i % 3)), (q.uniform(-16, 16), q.uniform(-16, 16), 0), n=10, bev=0.0006, dens=0)
    k.cyl("%felt_red", r - 0.0025, 0.0125, (0, 0, h - 0.0015), n=26, bev=0.0015, dens=0.5); k.cyl("brass", r - 0.0010, 0.0060, (0, 0, h - 0.0065), n=26, bev=0.001, dens=0.5); k.done(0.62, "glass", "jar of buttons", collider="hull", heavy=True)

def candles(k, **_):
    """Six white dinner candles 25 cm in a flat box, two are gone."""
    w, d, h = 0.258, 0.092, 0.026; c = "%book_green"; t = 0.0010; k.box(c, (w, d, t), (0, 0, t / 2), bev=0, segs=1)
    for s in (-1, 1): k.box(c, (w, t, h), (0, s * (d - t) / 2, h / 2), bev=0.0003, segs=1); k.box(c, (t, d, h), (s * (w - t) / 2, 0, h / 2), bev=0.0003, segs=1)
    for i, y in enumerate((-0.033, -0.011, 0.012, 0.034)): k.cyl("aged_white", 0.0108, 0.238, (-0.119 + 0.002 * (i % 2), y, t + 0.0110), axis="x", n=12, r2=0.0095, bev=0.002, dens=0.9); k.tube("%fibre", [(0.119, y, t + 0.0110), (0.124, y + 0.002, t + 0.0135)], 0.0007, 3, dens=0)
    k.box(c, (w * 0.64, d + 0.0010, t), (-0.052, 0, h + 0.0008), (0, 0, -2.2), bev=0, segs=1); k.col((w, d, h), (0, 0, h / 2)); k.done(0.36, "cardboard", "candles")

def woollies(k, **_):
    """Two beanies, one with a bobble, a scarf end, three mittens (of two pairs)."""
    k.crumple("%knit_rib", (0.190, 0.165, 0.075), (-0.055, 0.022, 0.040), (0, 6, 25), 0.16, 0.026, 12, 1, 0.7); k.crumple("%felt_red", (0.180, 0.160, 0.070), (0.060, -0.020, 0.062), (0, -14, -30), 0.16, 0.026, 12, 2); k.crumple("%fibre", (0.052, 0.050, 0.046), (0.088, 0.030, 0.105), (0, 0, 0), 0.22, 0.012, 60, 3); k.crumple("%tree_green", (0.140, 0.110, 0.050), (0.020, 0.062, 0.050), (10, 0, 60), 0.18, 0.024, 14, 4)
    for x, y, z, yaw, c, tl in ((-0.040, -0.050, 0.083, 25, "%book_red", 10), (-0.086, 0.018, 0.088, 110, "$navy", -8), (0.052, 0.060, 0.092, 200, "$navy", 6)):
        q = len(k.parts); k.loft(c, [[(px * e, py * e, z0) for px, py in ((-0.034, -0.060), (0.034, -0.060), (0.038, -0.010), (0.056, 0.012), (0.052, 0.030), (0.036, 0.026), (0.034, 0.052), (0.018, 0.070), (-0.016, 0.070), (-0.034, 0.050), (-0.038, 0.0))] for z0, e in ((0, 0.90), (0.005, 1.0), (0.012, 0.98), (0.016, 0.84))], angle=66, dens=0.2); k.turn(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(tl), 4, "X"), q)
    k.turn(Matrix.Diagonal((0.84, 0.84, 0.94, 1))); k.col((0.250, 0.180, 0.085), (0, 0, 0.0430)); k.done(0.42, "fabric", "hats and mittens", friction=1.0)

def sewing(k, **_):
    """Woven basket 27 x 19 x 13 cm with a padded lid: spools, a tomato for the pins, scissors, a tape measure."""
    w, d, h = 0.270, 0.190, 0.105; S = [(w * 0.93, d * 0.92, 0, 0.030), (w * 0.97, d * 0.965, 0.030, 0.034), (w, d, h, 0.036)]; k.keep(st.tray_mesh("p", S, 0.0050), "@wicker", dens=0.4); f = 0.0056
    for i, (x, y, c) in enumerate(((-0.085, 0.045, "red"), (-0.050, 0.055, "$navy"), (-0.015, 0.048, "%ribbon_white"), (0.022, 0.058, "yellow"), (-0.090, 0.004, "sage"))): k.cyl(c, 0.0125, 0.030, (x, y, f + 0.004), n=12, bev=0.001, dens=0.6); k.cyl("%fibre", 0.0150, 0.004, (x, y, f), n=12, bev=0.0006, dens=0.6); k.cyl("%fibre", 0.0150, 0.004, (x, y, f + 0.034), n=12, bev=0.0006, dens=0.6)
    k.sphere("%rubber_red", 0.032, (0.080, 0.030, f + 0.023), 14, (1, 1, 0.72), dens=0.3); [k.tube("steel", [(0.080 + 0.018 * math.cos(a), 0.030 + 0.018 * math.sin(a), f + 0.042), (0.080 + 0.032 * math.cos(a), 0.030 + 0.032 * math.sin(a), f + 0.062)], 0.0006, 3, dens=0) for a in (0.3, 1.5, 2.6, 4.0, 5.2)]; k.crumple("%perc_floral", (0.130, 0.080, 0.026), (0.010, -0.040, f + 0.014), (0, 0, 8), 0.16, 0.022, 20, 1, 0.8, 0.2); k.coil("yellow", (-0.085, -0.045, f), 0.016, 0.016, 2.0, 0.0022, step=10)
    k.tub(w, d, h, 0.006, 0.006); k.join(rest="drop"); L = k.child("lid", (0, d / 2 - 0.002, h + 0.0014)); o = -d / 2 + 0.002
    L.soft("%perc_floral", (w + 0.006, d + 0.004, 0.026), (0, o, 0.014), r=0.012, step=0.045, segs=2, deform=lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.007 * (1 - (2 * P[:, 0] / w) ** 2) * (1 - (2 * P[:, 1] / d) ** 2) * (P[:, 2] > 0)], 1)); L.tube("%wood_old", [(-0.040, o - d / 2 - 0.003, 0.010), (-0.030, o - d / 2 - 0.013, 0.012), (0.030, o - d / 2 - 0.013, 0.012), (0.040, o - d / 2 - 0.003, 0.010)], 0.0035, 6, smooth=2)
    L.col((w, d, 0.026), (0, o, 0.014)); L.joint(joint="hinge", axis="-x", min=0, max=104, name="sewing basket", feel="lid"); k.ctx.hs(k.root, {"prop": True, "mass": 0.95, "mat": "wood", "collider": "compound", "name": "sewing basket"})

build = assembler({"buttons": buttons, "candles": candles, "woollies": woollies, "sewing": sewing})
TRY = [{"kind": q} for q in ("buttons", "candles", "woollies", "sewing")]
