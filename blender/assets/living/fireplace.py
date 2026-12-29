"""Chimney breast with a direct-vent gas fireplace: hand-trowelled plaster, honed limestone surround and hearth, solid oak mantel, glass front,
charred logs over an ember bed, wall switch. Origin: wall plane at the floor, centre; front faces -Y. Ceiling at z 3.05.
Behaviour `fireplace` on the root: finds the toggle "fireplace switch", the flame points {"fx":"fire"} and the light group."""
import math, os, random, sys
import numpy as np
import hl
from living_common import block, join_at, noise, np_mesh
import lean
META = {"id": "fireplace", "size": [1.84, 0.86, 3.05], "room": "f1_living"}
BW, BD, CEIL = 1.80, 0.42, 3.05                     # chimney breast
OW, OZ0, OZ1 = 1.00, 0.16, 0.78                     # opening of the stone
GROUP = "f1_living_fire"

def _crown_profile():
    p = os.path.join(hl.ROOT, "blender", "shell")
    if p not in sys.path: sys.path.insert(0, p)
    try: return __import__("common_shell").CROWN_PROF
    except Exception as e: print("fireplace: own crown profile,", e); return [(0, 0), (0, -0.11), (0.012, -0.107), (0.030, -0.075), (0.060, -0.045), (0.087, -0.019), (0.087, -0.011), (0.096, -0.009), (0.096, 0)]

def _log(name, L, r, seed, mats, at, rot, split=False):
    """Charred log: bark with ridges, optional split face, cut ends."""
    n, m = 18, 22; R = random.Random(seed); V, F, UV, MI = [], [], [], []; bend = R.uniform(-0.012, 0.012); flat = R.uniform(0, 6.28)
    ph = np.array([2 * math.pi * i / n for i in range(n)])
    for j in range(m + 1):
        x = (j / m - 0.5) * L; P = np.stack([np.full(n, x), np.cos(ph) * r, np.sin(ph) * r], 1); k = 1 + noise(P, (9, 26, 26), seed) * 0.13 + noise(P, (24, 90, 90), seed + 1) * 0.055 - 0.10 * abs(2 * j / m - 1) ** 6
        q = r * k * (1 + 0.12 * math.sin(3 * j / m + seed))
        if split: d = np.cos(ph - flat); q = np.where(d > 0.35, np.minimum(q, r * 0.35 / np.maximum(d, 0.35) * (1 + 0.05 * noise(P, 60, seed + 2))), q)
        for i in range(n): V.append((x, math.cos(ph[i]) * q[i] + bend * math.sin(math.pi * j / m), math.sin(ph[i]) * q[i]))
    for j in range(m):
        for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; F.append([a, b, b + n, a + n]); UV += [(i / n * 2 * math.pi * r, j / m * L), ((i + 1) / n * 2 * math.pi * r, j / m * L), ((i + 1) / n * 2 * math.pi * r, (j + 1) / m * L), (i / n * 2 * math.pi * r, (j + 1) / m * L)]; MI.append(0)
    for j, order in ((0, -1), (m, 1)):
        f = [j * n + i for i in range(n)][::order]; F.append(f); UV += [(0.5 + V[a][1] / r * 0.44, 0.5 + V[a][2] / r * 0.44) for a in f]; MI.append(1)
    return np_mesh(name, np.array(V), F, UV, mats, None, at, rot, angle=55, mat_index=MI)

def _firebox(ctx, root):
    black, brick, iron = ctx.mat("liv_metal_black"), ctx.mat("liv_firebrick"), ctx.mat("liv_cast_iron"); y0 = -BD - 0.012; w, wb, d, z0, z1 = 0.95, 0.70, 0.36, OZ0 + 0.03, OZ1 - 0.03; yb = y0 + d
    # brick liner: floor, splayed cheeks, back, roof, all facing the room
    A = [(-w / 2, y0, 0), (-wb / 2, yb, 0), (wb / 2, yb, 0), (w / 2, y0, 0)]; V, F, UV = [], [], []
    for a, b in ((A[0], A[1]), (A[1], A[2]), (A[2], A[3])):
        i = len(V); L = math.dist(a, b); V += [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]; F.append([i, i + 1, i + 2, i + 3]); u = 0.23 * len(F); UV += [(u, 0), (u + L, 0), (u + L, z1 - z0), (u, z1 - z0)]
    for z, o in ((z0, 1), (z1, -1)): i = len(V); V += [(a[0], a[1], z) for a in A]; F.append([i, i + 3, i + 2, i + 1][::o]); UV += [(V[k][0], V[k][1]) for k in F[-1]]
    parts = [np_mesh("firebox", np.array(V), F, UV, brick, None, angle=20)]
    # black steel frame around the glass, with a fine inner lip
    pw, ph_ = OW + 0.004, OZ1 - OZ0 + 0.004; zc = (OZ0 + OZ1) / 2
    parts.append(hl.extrude("bezel", hl.rounded_rect(pw, ph_, 0.002, 1), 0.010, (0, y0 - 0.002, zc), black, None, 0.0012, plane="xz", holes=[hl.rounded_rect(pw - 0.075, ph_ - 0.075, 0.003, 2)]))
    parts.append(hl.extrude("lip", hl.rounded_rect(pw - 0.074, ph_ - 0.074, 0.003, 2), 0.012, (0, y0 + 0.008, zc), black, None, 0.0008, plane="xz", holes=[hl.rounded_rect(pw - 0.094, ph_ - 0.094, 0.003, 2)]))
    # burner tray, grate bars, embers
    zt = z0 + 0.045; parts.append(hl.extrude("tray", [(-0.36, -0.105), (0.36, -0.105), (0.30, 0.095), (-0.30, 0.095)], 0.045, (0, y0 + 0.175, z0), iron, None, 0.004))
    for i in range(7): x = -0.27 + i * 0.09; parts.append(hl.tube("grate", [(x, y0 + 0.075, zt + 0.012), (x, y0 + 0.095, zt + 0.022), (x, y0 + 0.235, zt + 0.026), (x, y0 + 0.262, zt + 0.050)], 0.0065, mat=iron, n=8, fillet=0.012))
    parts.append(hl.box("grate_bar", (0.62, 0.014, 0.012), (0, y0 + 0.155, zt + 0.014), iron, None, 0.002))
    o = join_at(parts, "firebox", root)
    def bump(u, v): x, y = (u - 0.5) * 0.66, (v - 0.5) * 0.185; p = np.array([[x, y, 0]]); e = min(1, 6 * min(u, 1 - u), 5 * min(v, 1 - v)); return (x * (1 - 0.13 * v), y, e * (0.012 + 0.016 * abs(noise(p, 38, 3)[0]) + 0.007 * abs(noise(p, 95, 4)[0])))
    e = hl.grid("embers", 0.66, 0.185, 60, 18, bump, (0, y0 + 0.170, zt - 0.004), ctx.mat("liv_ember"), root); ctx.hs(e, {"group": GROUP, "part": "embers"})
    M = [ctx.mat("liv_log"), ctx.mat("liv_log_cut")]; zl = zt + 0.030; q = lambda x, y, z: (x, y0 + y, z)
    logs = [_log("log1", 0.60, 0.044, 3, M, q(-0.01, 0.205, zl + 0.040), (0, 0, 4)), _log("log2", 0.52, 0.036, 8, M, q(0.02, 0.105, zl + 0.028), (20, 0, -5), True), _log("log3", 0.40, 0.031, 13, M, q(-0.09, 0.150, zl + 0.098), (70, -7, 24), True),
            _log("log4", 0.37, 0.027, 21, M, q(0.115, 0.155, zl + 0.094), (130, 9, -31)), _log("log5", 0.24, 0.021, 34, M, q(0.03, 0.160, zl + 0.140), (200, -5, 12), True)]
    o = join_at(logs, "logs", root); ctx.hs(o, {"part": "logs"})
    g = hl.box("glass", (OW - 0.080, 0.004, OZ1 - OZ0 - 0.080), (0, y0 + 0.014, zc), ctx.mat("liv_glass_pane"), root, 0.0005); ctx.hs(g, {"part": "glass"}); g.visible_shadow = False
    for i, (x, y, s) in enumerate([(-0.24, 0.140, 0.8), (-0.13, 0.165, 1.0), (0.0, 0.150, 1.15), (0.12, 0.165, 1.0), (0.23, 0.140, 0.78)]): ctx.fx(f"flame{i}", {"fx": "fire", "i": i, "scale": s, "width": 0.17}, q(x, y, zt + 0.018), root)
    ctx.fx("fire_light", {"light": {"group": GROUP, "type": "point", "watts": 6, "kelvin": 1900, "size": [0.10, 0.10], "range": 5}}, q(0, 0.07, zc + 0.02), root)
    ctx.col(root, (OW, 0.02, OZ1 - OZ0), (0, y0 + 0.01, zc))

def _switch(ctx, root, x, z):
    w = ctx.mat("liv_plastic_white"); y = -BD
    parts = [hl.box("plate", (0.0715, 0.0055, 0.1165), (x, y - 0.00275, z), w, None, 0.0022, 3), hl.box("collar", (0.013, 0.002, 0.027), (x, y - 0.0063, z), w, None, 0.0006)]
    for s in (-1, 1): parts.append(hl.screw(ctx, "screw", 0.0030, (x, y - 0.0056, z + s * 0.0302), w))
    join_at(parts, "switch_plate", root)
    t = block("fireplace_switch", [(-0.0043, -0.0165, -0.0045), (0.0043, -0.0165, -0.0045), (0.0048, 0.002, -0.0062), (-0.0048, 0.002, -0.0062)], [(-0.0043, -0.0165, 0.0045), (0.0043, -0.0165, 0.0045), (0.0048, 0.002, 0.0062), (-0.0048, 0.002, 0.0062)], w, root, (x, y - 0.0062, z), 0.0012)
    t.rotation_euler = (math.radians(14), 0, 0); ctx.hs(t, {"joint": "toggle", "axis": "-x", "min": 0, "max": 28,"name": "fireplace switch", "feel": "switch", "part": "switch"})
    ctx.col(t, (0.014, 0.018, 0.016), (0, -0.008, 0))

@lean.on
def build(ctx, seed=0):
    root = ctx.root("fireplace"); plaster, stone, oak = ctx.mat("liv_plaster"), ctx.mat("liv_limestone"), ctx.mat("liv_oak"); zc = (OZ0 + OZ1) / 2
    hole = [(x, z + zc - CEIL / 2) for x, z in hl.rounded_rect(OW + 0.03, OZ1 - OZ0 + 0.03, 0.002, 1)]
    breast = hl.extrude("breast", hl.rounded_rect(BW, CEIL + 0.02, 0.0005, 1), BD, (0, 0, CEIL / 2), plaster, None, 0.0030, 2, plane="xz", holes=[hole])
    crown = hl.sweep("crown", [(-BW / 2, 0, CEIL), (-BW / 2, -BD, CEIL), (BW / 2, -BD, CEIL), (BW / 2, 0, CEIL)], _crown_profile()[::-1], mat=ctx.mat("paint_trim_white"), caps=False)
    # stone: two jambs, head and sill panel, 30 mm proud, hairline joints; hearth slab on the floor
    s = 0.030; y = -BD - s / 2 + 0.004; jw, hh = 0.200, 0.215; g = 0.0006; parts = [breast, crown]
    for sx in (-1, 1): parts.append(hl.box("jamb", (jw, s, OZ1 - 0.024 - g), (sx * (OW + jw) / 2, y, (OZ1 + 0.024) / 2), stone, None, 0.0022, 2, grain="z", seed=sx + 3))
    parts.append(hl.box("head", (OW + 2 * jw, s, hh), (0, y, OZ1 + hh / 2 + g), stone, None, 0.0022, 2, grain="x", seed=9)); parts.append(hl.box("sill", (OW - 2 * g, s, OZ0 - 0.024), (0, y, (OZ0 + 0.024) / 2), stone, None, 0.0022, 2, grain="x", seed=12))
    parts.append(hl.box("hearth", (BW - 0.02, 0.41, 0.024), (0, -BD - 0.205 + 0.006, 0.0121), stone, None, 0.0030, 3, grain="x", seed=17))
    # air intake of the gas insert: black grille let into the sill stone; brass cover plate of the gas valve low on the right jamb
    iron, brass = ctx.mat("liv_metal_black"), ctx.mat("liv_brass"); yf = y - s / 2; zg = (OZ0 + 0.024) / 2 + 0.002; gw, gh = 0.640, 0.062
    parts.append(hl.box("grille_dark", (gw - 0.010, 0.0012, gh - 0.010), (0, yf - 0.0004, zg), ctx.mat("liv_firebrick"), None, 0))
    for dz in (-1, 1): parts.append(hl.box("grille_rail", (gw, 0.0060, 0.0090), (0, yf - 0.0028, zg + dz * (gh - 0.009) / 2), iron, None, 0.0012, 1)); parts.append(hl.box("grille_stile", (0.0090, 0.0058, gh - 0.017), (dz * (gw - 0.009) / 2, yf - 0.0027, zg), iron, None, 0.0010, 1))
    for i in range(5): parts.append(hl.box("louvre", (gw - 0.017, 0.0016, 0.0098), (0, yf - 0.0030, zg + (i - 2) * 0.0092), iron, None, 0, rot=(-38, 0, 0)))
    parts.append(hl.box("grille_bar", (0.0050, 0.0044, gh - 0.017), (0, yf - 0.0050, zg), iron, None, 0.0006, 1)); xg = (OW + jw) / 2 + 0.010
    parts.append(hl.lathe("gas_plate", [(0, 0), (0.0235, 0), (0.0245, 0.0012), (0.0240, 0.0034), (0.0185, 0.0052), (0.0115, 0.0060), (0.0110, 0.0085), (0.0070, 0.0090), (0.0066, 0.0050), (0, 0.0048)], (xg, yf + 0.0002, 0.165), brass, None, 28, axis="y")); parts.append(hl.box("gas_square", (0.0056, 0.0030, 0.0056), (xg, yf - 0.0056, 0.165), iron, None, 0.0004, 1, (0, 20, 0)))
    join_at(parts, "chimney", root)
    # mantel: solid beam with softly worn arrises
    mz, mh, md, mw = 1.150, 0.115, 0.205, 1.62; m = hl.box("mantel", (mw, md, mh), (0, -BD - md / 2 + 0.006, mz + mh / 2), oak, root, 0.0055, 3, grain="x", seed=23)
    for v in m.data.vertices: v.co.y += 0.0012 * math.sin(v.co.x * 7) * (v.co.y < 0)
    e = [hl.box("mantel_end", (0.003, md - 0.010, mh - 0.010), (sx * (mw / 2 - 0.0009), -BD - md / 2 + 0.006, mz + mh / 2), ctx.mat("liv_oak_end"), root, 0.0012) for sx in (-1, 1)]; hl.join([m, *e], "mantel")
    _firebox(ctx, root); _switch(ctx, root, BW / 2 - 0.105, 1.02)
    ctx.hs(root, {"behavior": "fireplace", "group": GROUP, "name": "fireplace"})
    for sx in (-1, 1): ctx.col(root, ((BW - OW) / 2, BD + 0.026, 1.0), (sx * (BW + OW) / 4, -(BD + 0.026) / 2, 0.5))
    ctx.col(root, (BW, BD, CEIL - 0.99), (0, -BD / 2, (CEIL + 0.99) / 2)); ctx.col(root, (OW, BD + 0.026, OZ0), (0, -(BD + 0.026) / 2, OZ0 / 2)); ctx.col(root, (OW, BD + 0.026, 1.0 - OZ1), (0, -(BD + 0.026) / 2, (1.0 + OZ1) / 2)); ctx.col(root, (OW, 0.02, OZ1 - OZ0), (0, -0.02, zc))
    ctx.col(root, (mw, md, mh), (0, -BD - md / 2 + 0.006, mz + mh / 2)); ctx.col(root, (BW - 0.02, 0.41, 0.024), (0, -BD - 0.199, 0.012))
    return root
