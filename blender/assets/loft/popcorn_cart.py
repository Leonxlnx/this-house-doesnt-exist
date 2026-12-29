"""Popcorn cart for film nights: deep green cabinet with a door on two spoked wheels and two feet, push bar; above it a glass case in a brass frame with two doors, steel kettle on its arm (tips over), a heap of popcorn, scoop, warming lamp under the roof (switch at the side, light group of the room's accent lamps).
0.50 x 0.40 m, 1.40 high. Origin floor, middle; front -Y. Joints: "case door left", "case door right", "cupboard door", "kettle", "lamp"."""
import math, random
import numpy as np
import hl
from loft_common import *
META = {"id": "popcorn_cart", "size": [0.56, 0.44, 1.40], "room": "f3_loft"}
W, D, Z0, Z1, Z2 = 0.460, 0.360, 0.170, 0.760, 1.290

def build(ctx, seed=0, group="f3_loft_accent"):
    m = ctx.mat; root = ctx.root("popcorn_cart"); green, brass, steel, dark, wood, glass, corn = m("loft_enamel_green"), m("metal_brass_aged"), m("stainless_brushed"), m("metal_black"), m("walnut"), m("liv_glass_pane"), m("liv_wax"); P = []; hx, hy = W / 2, D / 2; T = 0.016
    c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    # cabinet, open in front behind its door
    for s in (-1, 1): a, b = sorted((s * hx, s * (hx - T))); B(P, "side", (a, -hy, Z0), (b, hy, Z1), green, 0.0030, 2)
    B(P, "back", (-hx + T, hy - T, Z0), (hx - T, hy, Z1), green, 0.001, 1); B(P, "floor", (-hx + T, -hy + 0.002, Z0), (hx - T, hy - T, Z0 + T), green, 0.001, 1); B(P, "tray", (-hx - 0.012, -hy - 0.012, Z1), (hx + 0.012, hy + 0.012, Z1 + 0.022), steel, 0.0040, 2); B(P, "shelf", (-hx + T, -hy + 0.040, 0.450), (hx - T, hy - T, 0.462), steel, 0.0010, 1)
    c((-hx, hy - T, Z0), (hx, hy, Z1)); [c((s * hx - (T if s > 0 else 0), -hy, Z0), (s * hx + (T if s < 0 else 0), hy, Z1)) for s in (-1, 1)]; c((-hx, -hy, Z0), (hx, hy, Z0 + T)); c((-hx, -hy + 0.04, 0.450), (hx, hy, 0.462)); c((-hx - 0.012, -hy - 0.012, Z1), (hx + 0.012, hy + 0.012, Z1 + 0.022))
    # wheels at the back, axle, feet in front, push bar
    for s in (-1, 1):
        x = s * (hx + 0.026); y = hy - 0.080; r = 0.140; P.append(hl.tube("tyre", [(x, y + (r - 0.007) * math.cos(t), r + (r - 0.007) * math.sin(t)) for t in [2 * math.pi * i / 24 for i in range(24)]], 0.0070, mat=m("rubber_black"), n=6, closed=True)); P.append(hl.tube("rim", [(x, y + (r - 0.0165) * math.cos(t), r + (r - 0.0165) * math.sin(t)) for t in [2 * math.pi * i / 24 for i in range(24)]], 0.0042, mat=brass, n=6, closed=True)); P.append(hl.cyl("hub", 0.0160, 0.030, (x, y, r), brass, None, 0.002, 14, axis="x", origin="center")); P[-1].location = (x, y, r)
        P += [rod([], (x, y + 0.012 * math.cos(q), r + 0.012 * math.sin(q)), (x, y + (r - 0.018) * math.cos(q), r + (r - 0.018) * math.sin(q)), 0.0024, brass, 5, "spoke") for q in [2 * math.pi * i / 12 for i in range(12)]]; P.append(hl.box("foot", (0.030, 0.030, Z0 - 0.0060), (s * (hx - 0.030), -hy + 0.030, (Z0 + 0.0060) / 2), green, None, 0.003, 1)); P.append(hl.cyl("pad", 0.018, 0.0066, (s * (hx - 0.030), -hy + 0.030, 0), m("rubber_black"), None, 0.001, 12))
        c((s * (hx + 0.026) - 0.012, y - 0.10, 0.0), (s * (hx + 0.026) + 0.012, y + 0.10, 0.27)); c((s * (hx - 0.030) - 0.015, -hy + 0.015, 0), (s * (hx - 0.030) + 0.015, -hy + 0.045, Z0)); P.append(hl.box("bear", (0.022, 0.040, 0.075), (s * (hx - 0.014), y, 0.1400), dark, None, 0.003, 1))
    P.append(hl.cyl("axle", 0.0070, W + 0.060, (-hx - 0.030, hy - 0.080, 0.140), steel, None, 0, 10, axis="x")); zb = 0.700; P.append(hl.tube("pushbar", hl.fillet_path([(hx, -hy + 0.050, zb), (hx + 0.075, -hy + 0.050, zb + 0.020), (hx + 0.075, hy - 0.050, zb + 0.020), (hx, hy - 0.050, zb)], 0.020, 3), 0.0080, mat=brass, n=8))
    # case: four posts, top, roof with a low curve
    za = Z1 + 0.022; hw, hd = hx - 0.004, hy - 0.004
    for x in (-1, 1):
        for y in (-1, 1): P.append(hl.box("post", (0.013, 0.013, Z2 - za), (x * (hw - 0.0065), y * (hd - 0.0065), (za + Z2) / 2), brass, None, 0.0014, 1))
    B(P, "head", (-hx - 0.008, -hy - 0.008, Z2), (hx + 0.008, hy + 0.008, Z2 + 0.052), green, 0.004, 2); P.append(hl.extrude("roof", [(-hy + 0.004, 0)] + [(-(hy - 0.004) * math.cos(math.pi * i / 10), 0.042 * math.sin(math.pi * i / 10)) for i in range(1, 10)] + [(hy - 0.004, 0)], W - 0.010, (-hx + 0.005, 0, Z2 + 0.0520), green, None, 0.0020, 1, plane="yz")); P += [hl.box("line", (W + 0.0080, 0.0012, 0.0022), (0, -hy - 0.0084, z), brass, None, 0, 1) for z in (Z2 + 0.010, Z2 + 0.042)]
    P.append(at_rot(flat(lettering("sign", "Popcorn", 0.027, brass, (0, 0, 0), "palatino_i", 0.0010)), (0, -hy - 0.0082, Z2 + 0.0265)))
    G = [hl.box("pane", (0.0030, 2 * hd - 0.030, Z2 - za - 0.004), (s * (hw - 0.0065), 0, (za + Z2) / 2), glass, None, 0, 1) for s in (-1, 1)] + [hl.box("pane", (2 * hw - 0.030, 0.0030, Z2 - za - 0.004), (0, hd - 0.0065, (za + Z2) / 2), glass, None, 0, 1)]
    o = one(G, "case_glass", root); o.visible_shadow = False; [c((s * hw - 0.007, -hd, za), (s * hw + 0.007, hd, Z2)) for s in (-1, 1)]; c((-hw, hd - 0.010, za), (hw, hd, Z2)); c((-hx, -hy, Z2), (hx, hy, Z2 + 0.085))
    # kettle on its arm, heap of corn, scoop, lamp
    P.append(rod([], (0, 0.030, Z2), (0, 0.030, Z2 - 0.090), 0.0070, steel, 10, "stem")); P.append(hl.tube("yoke", hl.fillet_path([(-0.098, 0.030, Z2 - 0.202), (-0.098, 0.030, Z2 - 0.092), (0.098, 0.030, Z2 - 0.092), (0.098, 0.030, Z2 - 0.202)], 0.016, 3), 0.0055, mat=steel, n=8))
    kz = Z2 - 0.196; K = [hl.lathe("kettle", [(0, -0.074), (0.050, -0.074), (0.066, -0.066), (0.078, -0.040), (0.083, 0.0), (0.083, 0.030), (0.086, 0.034), (0.083, 0.036), (0.080, 0.030), (0.074, -0.040), (0, -0.066)], mat=m("stainless_polished"), n=28), hl.lathe("klid", [(0.081, 0.034), (0.060, 0.044), (0.012, 0.052), (0.010, 0.060), (0.014, 0.066), (0, 0.070)], mat=m("stainless_polished"), n=24), hl.cyl("pin", 0.0050, 0.200, (-0.100, 0, 0), steel, None, 0, 8, axis="x"), hl.tube("grip", [(0, -0.084, 0.010), (0, -0.112, 0.004), (0, -0.140, -0.004)], 0.0070, mat=wood, n=8)]
    k = one(K, "kettle", root); k.location = (0, 0.030, kz); ctx.hs(k, {"joint": "hinge", "axis": "x", "min": 0, "max": 70, "name": "kettle", "feel": "lid", "part": "kettle"}); ctx.col(k, (0.140, 0.140, 0.110), (0, 0, -0.020))
    r = random.Random(5 + seed); nx, ny = 14, 11; V, F, U = [], [], []; ground = lambda x, y: za + 0.010 + 0.088 * max(0.0, 1 - (x / (hw - 0.012)) ** 2 * 0.75) * max(0.0, 1 - ((y - 0.02) / (hd - 0.012)) ** 2 * 0.80)
    for j in range(ny + 1):
        for i in range(nx + 1): x, y = -hw + 0.016 + (2 * hw - 0.032) * i / nx, -hd + 0.022 + (2 * hd - 0.038) * j / ny; V.append((x, y, ground(x, y) - 0.006 + r.uniform(-0.004, 0.004)))
    for j in range(ny):
        for i in range(nx): f = (j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i); F.append(f); U += [V[q][:2] for q in f]
    P.append(np_mesh("heap", V, F, U, corn, None, angle=20)); src = np_mesh("pop", *_blob(3), corn, None, angle=70); M = []
    for i in range(74): x, y = r.uniform(-hw + 0.026, hw - 0.026), r.uniform(-hd + 0.034, hd - 0.028); M.append(Matrix.Translation((x, y, ground(x, y) + 0.001)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(0, 3.1), 4, "X") @ Matrix.Scale(r.uniform(0.85, 1.25), 4))
    P.append(merged("corn", (src, M), corn)); P.append(at_rot(hl.lathe("scoop", [(0.0310, -0.055), (0.0320, 0.040), (0.0300, 0.050), (0, 0.054)], (0, 0, 0), steel, None, 14), (0.120, -0.060, ground(0.12, -0.06) + 0.030), (72, 0, 24))); P.append(rod([], (0.120 + 0.018, -0.060 + 0.050, ground(0.12, -0.06) + 0.044), (0.120 + 0.044, -0.060 + 0.125, ground(0.12, -0.06) + 0.066), 0.0080, wood, 8, "scoopgrip"))
    P.append(hl.box("lampbox", (0.200, 0.040, 0.012), (0, -0.090, Z2 - 0.0062), steel, None, 0.002, 1)); one(P, "cart_body", root); c((-hw, -hd, za), (hw, hd, za + 0.050)); b = hl.box("bulb", (0.180, 0.022, 0.0040), (0, -0.090, Z2 - 0.0142), m("liv_bulb"), root, 0.001, 1); b["group"] = group; b.visible_shadow = False; ctx.fx("light", {"light": {"group": group, "type": "rect", "size": [0.17, 0.02], "watts": 1.6, "kelvin": 2700}}, (0, -0.090, Z2 - 0.022), root)
    # doors of the case with brass frames, cupboard door, switch
    for s, nm in ((-1, "left"), (1, "right")):
        dw, dh = hw - 0.0150, Z2 - za - 0.0060; f = 0.012; Q = [hl.box("st", (f, 0.010, dh), (-s * (q * (dw - f) + f / 2), 0.0050, 0), brass, None, 0.0012, 1) for q in (0, 1)] + [hl.box("ra", (dw - 2 * f, 0.010, f), (-s * dw / 2, 0.0050, q * (dh / 2 - f / 2)), brass, None, 0.0012, 1) for q in (-1, 1)] + [hl.box("gl", (dw - 2 * f + 0.004, 0.003, dh - 2 * f + 0.004), (-s * dw / 2, 0.0050, 0), glass, None, 0, 1), hl.lathe("kn", [(0.0060, 0), (0.0040, 0.0060), (0.0080, 0.0120), (0.0070, 0.0170), (0, 0.0180)], (-s * (dw - 0.0105), 0, 0), brass, None, 10, axis="y")]
        o = join_at(Q, f"case_door_{nm}", root, (s * (hw - 0.0135), -hd - 0.0006, (za + Z2) / 2)); o.visible_shadow = False; ctx.hs(o, {"joint": "hinge", "axis": "-z" if s < 0 else "z", "min": 0, "max": 105, "name": f"case door {nm}", "feel": "cabinet_soft", "part": f"case_{nm}"}); ctx.col(o, (dw, 0.010, dh), (-s * dw / 2, 0.0050, 0))
    dw, dh = W - 2 * T - 0.004, Z1 - Z0 - T - 0.006; Q = [hl.box("door", (dw, 0.018, dh), (dw / 2, 0.009, 0), green, None, 0.0024, 2), hl.lathe("kn", [(0.0100, 0), (0.0050, 0.0040), (0.0050, 0.0120), (0.0140, 0.0200), (0.0130, 0.0270), (0, 0.0290)], (dw - 0.030, 0, 0.120), brass, None, 14, axis="y")]; Q.append(hl.sweep("mould", [(0.040, 0, -dh / 2 + 0.040), (dw - 0.040, 0, -dh / 2 + 0.040), (dw - 0.040, 0, dh / 2 - 0.040), (0.040, 0, dh / 2 - 0.040)], [(-0.0040, -0.0010), (0.0040, -0.0010), (0.0030, 0.0028), (-0.0030, 0.0028)], mat=brass, closed=True, up=(0, -1, 0)))
    o = join_at(Q, "cupboard_door", root, (-hx + T + 0.002, -hy + 0.0010, (Z0 + T + Z1) / 2)); ctx.hs(o, {"joint": "hinge", "axis": "-z", "min": 0, "max": 110, "name": "cupboard door", "feel": "cabinet_soft", "part": "cupboard"}); ctx.col(o, (dw, 0.018, dh), (dw / 2, 0.009, 0))
    sw = join_at([hl.box("rock", (0.0060, 0.012, 0.020), (0, 0, 0), dark, None, 0.0014, 1)], "lamp_switch", root, (hx + 0.0100, 0, Z2 + 0.026)); ctx.hs(sw, {"joint": "toggle", "axis": "y", "min": -8, "max": 8, "name": "lamp", "feel": "switch", "light": group}); ctx.col(sw, (0.012, 0.022, 0.030))
    ctx.hs(root, {"name": "popcorn cart", "mat": "metal"}); return root

def _blob(seed):
    """A popped kernel: rough little ball of 48 triangles."""
    r = random.Random(seed); n, k = 5, 4; V = [(0, 0, -0.0060)]; F, U = [], []
    for j in range(1, k): a = math.pi * j / k; V += [((0.0072 + r.uniform(-0.0026, 0.0026)) * math.sin(a) * math.cos(2 * math.pi * i / n), (0.0072 + r.uniform(-0.0026, 0.0026)) * math.sin(a) * math.sin(2 * math.pi * i / n), -0.0062 * math.cos(a) + r.uniform(-0.001, 0.001)) for i in range(n)]
    V.append((0, 0, 0.0060)); L = len(V) - 1
    for i in range(n):
        i2 = (i + 1) % n; F.append((0, 1 + i2, 1 + i)); [F.append((1 + j * n + i, 1 + j * n + i2, 1 + (j + 1) * n + i2, 1 + (j + 1) * n + i)) for j in range(k - 2)]; F.append((L, 1 + (k - 2) * n + i, 1 + (k - 2) * n + i2))
    for f in F: U += [(V[q][0], V[q][1]) for q in f]
    return V, F, U
