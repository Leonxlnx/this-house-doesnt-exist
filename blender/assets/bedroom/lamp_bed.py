"""Bedside lamp: stoneware body with 20 deep flutes on a brass foot, tall linen drum shade, turn switch below the shade, cable with a rocker switch that runs over the rear edge of the table.
Prop, behaviour `lamp`. Origin at the base."""
import math
import numpy as np
import hl
from bed_common import join_at, np_mesh, thin
from lamp_common import bulb, fitter, lights
META = {"id": "lamp_bed", "size": [0.36, 0.40, 0.62], "room": "f2_primary"}

RIBS = 20; F0, F1 = 0.0165, 0.2440                                  # the flutes run from F0 to F1 (body 0.012 to 0.262, then the neck)

def _pot(mat):
    """Body with flutes 3.8 mm deep between crisp ribs; both ends of a flute are round. U = ribs / 4, V = height / 0.30 (texture glaze)."""
    prof = hl.catmull([(0.058, 0.012), (0.066, 0.015), (0.078, 0.030), (0.0905, 0.062), (0.096, 0.100), (0.0945, 0.140), (0.086, 0.180), (0.070, 0.214), (0.0575, 0.232), (0.0470, 0.246), (0.034, 0.262), (0.0265, 0.275), (0.0255, 0.287), (0.0290, 0.296), (0.0265, 0.300)], 2)
    ph = np.array([0, 0.055, 0.15, 0.31, 0.5, 0.69, 0.85, 0.945]); u = (np.arange(RIBS)[:, None] + ph).ravel(); c = np.tile(1 - np.abs(2 * ph - 1) ** 2.2, RIBS); n = len(u); V = []
    for r, z in prof:
        end = max(0.0, (F0 + 0.010 - z) / 0.010, (z - F1 + 0.013) / 0.013); g = math.sqrt(max(0.0, 1 - min(end, 1) ** 2)); R = r - 0.0038 * g * c; t = u / RIBS * 2 * math.pi; V.append(np.stack([R * np.cos(t), R * np.sin(t), np.full(n, z)], 1))
    F, U = [], []; uu = np.append(u, RIBS) / 4
    for j in range(len(prof) - 1):
        for i in range(n): k = (i + 1) % n; F.append([j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i]); U += [(uu[i], prof[j][1] / 0.30), (uu[i + 1], prof[j][1] / 0.30), (uu[i + 1], prof[j + 1][1] / 0.30), (uu[i], prof[j + 1][1] / 0.30)]
    return np_mesh("pot", np.concatenate(V), F, U, mat, angle=70)

def _shade(ctx, r0, r1, h, z0, group, n=64):
    """Drum of linen on two wires: outside bed_shade (V = height above the lower rim, so the light of the bulb sits where the bulb is), white inside, a 10 mm overlap at the back, bias tape 6.5 mm wide round both rims."""
    k = 6; V, F, U, MI = [], [], [], []; rad = lambda t, a: r0 + (r1 - r0) * t - 0.0010 * math.sin(math.pi * t) + 0.0005 * math.sin(3 * a + 1.3) * math.sin(math.pi * t)
    for side in (0, 1):
        o = len(V)
        for j in range(k + 1):
            t = j / k; V += [((rad(t, a) - side * 0.0012) * math.cos(a), (rad(t, a) - side * 0.0012) * math.sin(a), z0 + h * t) for a in [2 * math.pi * i / n for i in range(n)]]
        for j in range(k):
            for i in range(n):
                q = (i + 1) % n; c = [(j, i, i), (j, q, i + 1), (j + 1, q, i + 1), (j + 1, i, i)]; c = c[::-1] if side else c; F.append([o + a * n + b for a, b, _ in c]); U += [(w * 2 * math.pi * r0 / n, h * a / k) for a, _, w in c]; MI.append(side)
    tape = ctx.mat("bed_shade_trim"); P = [np_mesh("shade", np.array(V), F, U, [ctx.mat("bed_shade"), ctx.mat("liv_shade_in")], mat_index=MI, angle=60)]
    S = [(-0.0056, 0.0001), (-0.0050, 0.0008), (0.0050, 0.0008), (0.0056, 0.0001)]; sv = [((rad(j / k, math.pi / 2) + d) * math.cos(math.pi / 2 - x / r0), (rad(j / k, math.pi / 2) + d) * math.sin(math.pi / 2 - x / r0), z0 + h * j / k) for j in range(k + 1) for x, d in S]
    P.append(np_mesh("overlap", np.array(sv), [[j * 4 + i, (j + 1) * 4 + i, (j + 1) * 4 + i + 1, j * 4 + i + 1] for j in range(k) for i in range(3)], [(S[c][0], h * d / k) for j in range(k) for i in range(3) for d, c in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))], tape, angle=30))
    for r, z, up in ((r0, z0, 1), (r1, z0 + h, -1)): c = [(r - 0.0024, z + 0.0065 * up), (r - 0.0026, z - 0.0002 * up), (r - 0.0016, z - 0.0016 * up), (r + 0.0012, z - 0.0016 * up), (r + 0.0022, z - 0.0002 * up), (r + 0.0019, z + 0.0056 * up), (r + 0.0006, z + 0.0066 * up)]; P.append(hl.lathe("tape", [*c, c[0]], mat=tape, n=n))
    o = join_at(P, "shade"); o["group"] = group; return o

def build(ctx, seed=0, group="f2_primary_bed_l", glaze="bed_glaze", watts=8):
    root = ctx.root("lamp_bed"); br = ctx.mat("bed_brass"); h, r0, r1, sh = 0.300, 0.178, 0.160, 0.225; z0 = h + 0.062; P = [_pot(ctx.mat(glaze))]; rb = 0.058
    P.append(hl.lathe("foot", [(0, 0.0015), (rb + 0.006, 0.0015), (rb + 0.008, 0.0035), (rb + 0.008, 0.0100), (rb + 0.006, 0.0122), (0, 0.0122)], mat=br, n=56)); P.append(hl.cyl("felt", rb, 0.0016, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0003, 36))
    P.append(hl.lathe("cap", [(0, h - 0.003), (0.027, h - 0.003), (0.0280, h), (0.0140, h + 0.004), (0.0065, h + 0.007), (0.0060, h + 0.016), (0.0150, h + 0.018), (0.0185, h + 0.022), (0.0190, h + 0.026), (0.0190, h + 0.056), (0.0172, h + 0.060), (0.0172, h + 0.078), (0, h + 0.080)], mat=br, n=36))
    for s in (-1, 1): P.append(hl.tube("harp", [(s * 0.012, 0, h + 0.020), (s * 0.048, 0, h + 0.055), (s * 0.055, 0, h + 0.140), (s * 0.030, 0, z0 + sh - 0.045), (0, 0, z0 + sh - 0.017)], 0.0015, mat=br, n=8, fillet=0.03))
    zt = z0 + sh; P += fitter(ctx, r1 - 0.0015, zt - 0.015, br, 0.011); P.append(hl.lathe("finial", [(0, zt - 0.016), (0.0060, zt - 0.015), (0.0048, zt - 0.008), (0.0080, zt), (0.0084, zt + 0.006), (0.0052, zt + 0.011), (0, zt + 0.0122)], mat=br, n=24))
    cord = [(0.0, rb - 0.002, 0.0062), (-0.006, 0.078, 0.0032), (-0.035, 0.0965, 0.0029), (-0.072, 0.0925, 0.0029), (-0.098, 0.108, 0.0029), (-0.092, 0.140, 0.0029), (-0.060, 0.166, 0.0029), (-0.030, 0.187, 0.0031), (-0.022, 0.205, 0.0012), (-0.021, 0.2140, -0.012), (-0.021, 0.2165, -0.10), (-0.018, 0.2165, -0.32)]
    P.append(hl.tube("cord", hl.catmull(cord, 5), 0.0027, mat=ctx.mat("liv_yarn_ivory"), n=8)); w = ctx.mat("liv_plastic_white"); a = math.degrees(math.atan2(0.004, 0.037))
    P.append(hl.box("rocker_case", (0.046, 0.0175, 0.0115), (-0.0535, 0.0950, 0.0061), w, None, 0.0044, 3, rot=(0, 0, a))); P.append(hl.box("rocker", (0.0145, 0.0092, 0.0030), (-0.0535, 0.0950, 0.0124), w, None, 0.0009, 2, rot=(0, 7, a)))
    join_at(P, "lamp_body", root); s = _shade(ctx, r0, r1, sh, z0, group); s.parent = root; bulb(ctx, h + 0.076, group, root, 0.95); lights(ctx, root, h + 0.135, r0, group, watts)
    t = join_at([hl.cyl("k1", 0.0022, 0.016, (0, 0, 0), br, None, 0.0003, 10, axis="y"), hl.box("k2", (0.0125, 0.0085, 0.0045), (0, -0.0190, 0), ctx.mat("liv_plastic_black"), None, 0.0016, 3)], "lamp_switch", root, (0, -0.0180, h + 0.040))
    ctx.hs(t, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(t, (0.016, 0.022, 0.012), (0, -0.013, 0))
    ctx.hs(root, {"prop": True, "mass": 2.9, "mat": "ceramic", "collider": "compound", "behavior": "lamp", "group": group, "name": "bedside lamp"})
    ctx.col(root, (rb * 2, rb * 2, 0.012), (0, 0, 0.006)); ctx.col(root, (0.15, 0.15, 0.20), (0, 0, 0.115)); ctx.col(root, (r0 * 1.55, r0 * 1.55, sh), (0, 0, z0 + sh / 2)); return thin(root, 0.5, bulb=0.6, lamp_switch=1, shade=1)
