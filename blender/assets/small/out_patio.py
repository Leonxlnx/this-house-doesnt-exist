"""Things for sitting outside. kind: chair (aluminium lawn chair with webbing, opened, one strap torn; folded=True: flat, to lean somewhere, origin at its feet, back to +Y), cooler (small personal one, teal with a white lid that turns; CALLOWAY on masking tape),
ice (n cubes that melt beside it), string (wire with bulbs between points: pts = [[x, y, z], ...], sag per span in metres, step = distance of the bulbs, dead = index of the broken one, plug = True ends with a plug), post (wooden pole for it, origin at the soil), lemon_table (card table of the lemonade stand with its sign, empty)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from out_kit import assembler, turned
META = {"id": "out_patio", "size": [0.60, 0.66, 0.80], "room": "ext_yard"}

def _web(k, cell, a, b, t=0.0012, w=0.055, sag=0.0, up=(0, 0, 1)):
    """One strap of webbing from a to b, 55 mm wide, hanging through a little."""
    a, b = Vector(a), Vector(b); n = 7; P = [a.lerp(b, i / n) - Vector(up) * (sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]; k.sweep(cell, [tuple(p) for p in P], [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], up=up, mode="fit", turn=False, dens=0.2)

def chair(k, folded=False, **_):
    # tubes 25 mm; seat 43 cm high in front, 39 behind, 50 wide; back 80 cm; arms 62
    al = "steel_brushed"; r = 0.0125; W = 0.268
    if folded:          # everything in one plane: 76 high, 60 wide, 9 deep
        for s in (-1, 1):
            k.tube(al, [(s * W, -0.020, 0.020), (s * W, -0.018, 0.760)], r, 12); k.tube(al, [(s * (W + 0.027), 0.012, 0.012), (s * (W + 0.027), 0.012, 0.660)], r, 12); k.box("white", (0.046, 0.020, 0.40), (s * (W + 0.027), -0.026, 0.420), bev=0.006); k.cyl("black", 0.0145, 0.024, (s * (W + 0.027), 0.012, 0.0), n=14, bev=0.002); k.cyl("black", 0.0145, 0.020, (s * W, -0.020, 0.0), n=14, bev=0.002)
        for z in (0.045, 0.750): k.tube(al, [(-W, -0.019, z), (W, -0.019, z)], r, 12)
        for z in (0.100, 0.640): k.tube(al, [(-W - 0.027, 0.012, z), (W + 0.027, 0.012, z)], r, 12)
        for i in range(5): _web(k, "#webbing", (-0.205 + 0.102 * i, -0.036, 0.050), (-0.205 + 0.102 * i, -0.036, 0.745), up=(0, 1, 0), sag=0.004 + 0.002 * (i % 2))
        for i in range(6): _web(k, "#webbing_pale", (-W, -0.0375, 0.130 + 0.105 * i), (W, -0.0375, 0.128 + 0.105 * i), up=(0, 1, 0))
        k.col((0.60, 0.085, 0.76), (0, -0.010, 0.381)); k.done(2.4, "metal_thin", "folding chair"); return
    # opened. Side frames: front leg runs up to the arm, back leg from the arm down; seat frame between, back frame leaning 20 degrees
    f = lambda s: [(s * 0.284, -0.250, 0.0125), (s * 0.284, -0.215, 0.600)]
    for s in (-1, 1):
        k.tube(al, f(s), r, 12); k.tube(al, [(s * 0.284, 0.300, 0.0125), (s * 0.284, 0.045, 0.600)], r, 12); k.tube(al, [(s * 0.284, -0.215, 0.600), (s * 0.284, 0.045, 0.600)], r, 12); k.box("white", (0.050, 0.370, 0.020), (s * 0.284, -0.075, 0.6200), (-1.2, 0, 0), bev=0.008, segs=3)
        for y in (-0.250, 0.300): k.lathe("black", [(0, 0), (0.0150, 0), (0.0165, 0.003), (0.0160, 0.026), (0.0130, 0.026)], (s * 0.284, y, 0.0), n=14)
        k.tube(al, [(s * 0.254, -0.240, 0.428), (s * 0.254, 0.205, 0.392)], r, 12); k.tube(al, [(s * 0.254, 0.175, 0.375), (s * 0.254, 0.330, 0.800)], r, 12)          # seat rail, back rail
        for p in ((0.2690, -0.2255, 0.4265), (0.2690, 0.1355, 0.3975), (0.2690, 0.262, 0.610)): k.cyl("zinc_screw", 0.0050, 0.036, (s * p[0], p[1], p[2]), axis="x", n=8, origin="center", bev=0.001)          # rivets
    k.tube(al, [(-0.254, -0.240, 0.428), (0.254, -0.240, 0.428)], r, 12); k.tube(al, [(-0.254, 0.205, 0.392), (0.254, 0.205, 0.392)], r, 12); k.tube(al, [(-0.254, 0.330, 0.800), (0.254, 0.330, 0.800)], r, 12); k.tube(al, [(-0.254, 0.190, 0.416), (0.254, 0.190, 0.416)], r * 0.9, 12); k.tube(al, [(-0.284, 0.262, 0.100), (0.284, 0.262, 0.100)], r, 12); k.tube(al, [(-0.284, -0.2447, 0.100), (0.284, -0.2447, 0.100)], r, 12)
    nS, nB = Vector((0, 0.081, 0.9967)), Vector((0, -0.940, 0.342))          # out of the seat, out of the back
    p = lambda t, d: tuple(Vector((0, -0.240, 0.428)).lerp(Vector((0, 0.205, 0.392)), t) + nS * d); q = lambda t, d: tuple(Vector((0, 0.190, 0.416)).lerp(Vector((0, 0.330, 0.800)), t) + nB * d)
    for i in range(5):
        x = -0.196 + 0.098 * i; a, b = p(0, 0.0135), p(1, 0.0135); _web(k, "#webbing", (x, *a[1:]), (x, *b[1:]), up=tuple(nS), sag=0.012 + 0.003 * (i % 3)); a, b = q(0.03, 0.0125), q(1, 0.0135); _web(k, "#webbing", (x, *a[1:]), (x, *b[1:]), up=tuple(nB), sag=0.010 + 0.003 * ((i + 1) % 3))
    for i in range(4):
        t = 0.14 + 0.24 * i; a = p(t, 0.0150); _web(k, "#webbing_pale", (-0.254, *a[1:]), (0.254, *a[1:]), up=tuple(nS), sag=0.011) if i != 1 else None; a = q(t, 0.0150); _web(k, "#webbing_pale", (-0.254, *a[1:]), (0.254, *a[1:]), up=tuple(nB), sag=0.009)
    a = p(0.38, 0.0150); k.sweep("#webbing_pale", [(-0.254, a[1], a[2]), (-0.12, a[1], a[2] - 0.010), (0.03, a[1] + 0.004, a[2] - 0.011), (0.086, a[1] + 0.010, a[2] - 0.004), (0.104, a[1] + 0.012, a[2] + 0.012), (0.098, a[1] + 0.014, a[2] + 0.026)], [(-0.0275, -0.0006), (0.0275, -0.0006), (0.0275, 0.0006), (-0.0275, 0.0006)], up=(0, 0, 1), smooth=4, mode="fit", dens=0.2)          # the torn one curls up over the others
    k.col((0.520, 0.450, 0.030), (0, -0.018, 0.412), (-4.6, 0, 0)); k.col((0.520, 0.028, 0.420), (0, 0.258, 0.600), (-20, 0, 0))
    for s in (-1, 1): k.col((0.030, 0.026, 0.615), (s * 0.284, -0.232, 0.308), (-3.4, 0, 0)); k.col((0.030, 0.026, 0.640), (s * 0.284, 0.172, 0.306), (23.5, 0, 0)); k.col((0.050, 0.370, 0.024), (s * 0.284, -0.075, 0.620))
    k.done(2.4, "metal_thin", "folding chair", heavy=True, com=(0, 0.02, 0.38))

def cooler(k, **_):
    # 8 quarts: 33 x 23 x 29 cm. Walls 2 cm; a hand of melt water and one can can lie in it
    w, d, h, t = 0.315, 0.215, 0.215, 0.020; o = [(0.285, 0.185, 0.0, 0.020), (0.293, 0.193, 0.006, 0.024), (0.300, 0.200, 0.020, 0.026), (w, d, h - 0.012, 0.028), (w + 0.004, d + 0.004, h - 0.010, 0.030), (w + 0.004, d + 0.004, h, 0.030)]
    rr = lambda w, d, z, r: [(x, y, z) for x, y in hl.rounded_rect(w, d, r, 5)]; ins = [(w - 2 * t, d - 2 * t, h, 0.016), (w - 2 * t - 0.012, d - 2 * t - 0.012, 0.028, 0.016)]; k.loft("#teal_faded", [rr(*q) for q in o] + [rr(*ins[0])], caps=False, angle=45); k.loft("white", [rr(*q) for q in ins], caps=False, angle=45); k.extrude("white", hl.rounded_rect(ins[1][0], ins[1][1], 0.016, 5), 0.002, (0, 0, 0.0262), bev=0); k.extrude("#teal_faded", hl.rounded_rect(0.285, 0.185, 0.020, 5), 0.004, (0, 0, 0.0), bev=0)
    k.extrude("@out_water", hl.rounded_rect(w - 2 * t - 0.012, d - 2 * t - 0.012, 0.015, 5), 0.0004, (0, 0, 0.047), bev=0, dens=0.0)          # what the ice left
    k.stick("#name_tape", (0.012, -0.1051, 0.128), (2.3, 3.0, 0), k=1.0)          # the front leans out by 7 mm over 19 cm = 2.2 degrees
    for s in (-1, 1): k.cyl("white", 0.017, 0.010, (s * (w / 2 - 0.002), 0, h - 0.040), axis="x", rot=(0, 0, 0 if s > 0 else 180), n=20, bev=0.003)
    k.tub(w - 0.004, d - 0.004, h - 0.002, 0.020, 0.028)
    lid = k.child("cooler_lid", (0, d / 2 - 0.006, h + 0.004)); y = -(d / 2 - 0.006); L = [(w + 0.012, d + 0.012, 0.0, 0.032), (w + 0.012, d + 0.012, 0.016, 0.032), (w - 0.002, d - 0.002, 0.030, 0.034), (w - 0.040, d - 0.040, 0.034, 0.030), (w - 0.070, d - 0.070, 0.028, 0.024), (0.03, 0.02, 0.026, 0.008)]
    rl = lambda w, d, z, r: [(a, b + y, z) for a, b in hl.rounded_rect(w, d, r, 5)]; lid.loft("white", [rl(*q) for q in L], angle=45); lid.extrude("aged_white", hl.rounded_rect(w - 2 * t - 0.006, d - 2 * t - 0.006, 0.014, 4), 0.012, (0, y, -0.012), bev=0.003); lid.col((w + 0.008, d + 0.008, 0.032), (0, y, 0.016))
    lid.joint(joint="hinge", axis="-x", min=0, max=112, name="cooler lid", feel="lid", mass=0.35)
    k.tube("white", [(-(w / 2 + 0.013), 0, h - 0.040), (-(w / 2 + 0.014), 0.040, h - 0.034), (-(w / 2 + 0.013), d / 2 + 0.004, h - 0.052), (-(w / 2 - 0.02), d / 2 + 0.013, h - 0.060), (0, d / 2 + 0.014, h - 0.062), (w / 2 - 0.02, d / 2 + 0.013, h - 0.060), (w / 2 + 0.013, d / 2 + 0.004, h - 0.052), (w / 2 + 0.014, 0.040, h - 0.034), (w / 2 + 0.013, 0, h - 0.040)], 0.0062, 8, smooth=4)          # handle turned down to the back
    k.done(1.9, "plastic", "small cooler", heavy=True, com=(0, 0, 0.085))

def ice(k, n=3, **_):
    for i in range(int(n)): r = k.r; a = i * 2.2 + r.uniform(-0.4, 0.4); s = r.uniform(0.013, 0.021); o = k.box("@out_water", (s * 1.1, s, s * 0.7), (0.028 * math.cos(a), 0.026 * math.sin(a), s * 0.35), (0, 0, r.uniform(0, 90)), bev=s * 0.28, segs=3)
    k.static()

def string(k, pts=((0, 0, 2.4), (4.0, 0, 2.3)), sag=0.16, step=0.46, dead=4, first=0.23, plug=False, tail=(), **_):
    # sockets hang on a black cord; clear bulbs 5 cm wide, all but one glow (group of the lanterns: switch in the foyer)
    line = []; P = [Vector(p) for p in pts]; s = k.seed
    for i in range(len(P) - 1):
        m = max(6, int((P[i + 1] - P[i]).length / 0.16)); g = sag if not isinstance(sag, (list, tuple)) else sag[i]
        for j in range(m + (i == len(P) - 2)): t = j / m; v = P[i].lerp(P[i + 1], t); v.z -= g * 4 * t * (1 - t) + 0.006 * math.sin(9 * t + i + s) * math.sin(math.pi * t); line.append(v)
    k.tube("#dull_black", [tuple(v) for v in line] + [tuple(p) for p in tail], 0.0027, 6); L = [0.0]
    for a, b in zip(line, line[1:]): L.append(L[-1] + (b - a).length)
    n = int((L[-1] - first) / step) + 1; glow = []
    for i in range(n):
        d = first + step * i + 0.02 * math.sin(7.3 * i + s); d = min(d, L[-1] - 0.05); j = max(1, int(np.searchsorted(L, d))); p = line[j - 1].lerp(line[j], (d - L[j - 1]) / max(L[j] - L[j - 1], 1e-6)); tilt = turned(6 * math.sin(3.1 * i + s), 5 * math.cos(2.3 * i), 0, tuple(p)); i0 = len(k.parts)
        k.lathe("#dull_black", [(0, 0.0045), (0.0065, 0.0040), (0.0085, -0.004), (0.0150, -0.012), (0.0160, -0.046), (0.0150, -0.048), (0.0132, -0.046), (0, -0.046)], n=14); prof = [(0.0125, -0.046), (0.0130, -0.052), (0.0170, -0.062), (0.0236, -0.076), (0.0250, -0.088), (0.0225, -0.101), (0.0140, -0.110), (0, -0.113)]
        if i == dead: k.lathe("@out_bulb_dead", prof, n=16, dens=0.3)
        else: k.lathe("@dt_clear", prof, n=16, dens=0.3); b = hl.lathe("glow", [(0, -0.052), (0.0032, -0.056), (0.0056, -0.072), (0.0058, -0.084), (0.0040, -0.094), (0, -0.097)], n=8); b.data.transform(tilt); glow.append(b)
        k.turn(tilt, i0)
    if plug and line: e = Vector(tail[-1]) if tail else line[-1]; k.box("#dull_black", (0.024, 0.028, 0.030), tuple(e), bev=0.005)
    k.fixed()
    if glow: o = hl.join(glow, "string_glow"); o.data.materials.clear(); o.data.materials.append(k.ctx.mat("out_bulb")); o.parent = k.root; o.matrix_parent_inverse = Matrix.Identity(4); o["group"] = "ext_house_accent"
    # one soft light for all of them, in the middle of the longest span
    a, b = max(zip(P, P[1:]), key=lambda q: (q[1] - q[0]).length); c = (a + b) / 2; hl.empty("string_light", (c.x, c.y, c.z - 0.30), k.root); k.ctx.hs(k.root.children[-1], {"light": {"group": "ext_house_accent", "type": "point", "size": 0.5, "watts": 9, "kelvin": 2400}})

def post(k, h=2.42, **_):
    """Four by four beside the patio, a little out of plumb, with a hook."""
    k.box("#grey_wood", (0.089, 0.089, h + 0.10), (0, 0, h / 2 - 0.05), (0.5, -0.7, 0), bev=0.004, mode="fit", turn=False); k.tube("zinc_screw", [(0, -0.040, h - 0.030), (0, -0.062, h - 0.030), (0, -0.074, h - 0.040), (0, -0.068, h - 0.052), (0, -0.058, h - 0.048)], 0.0024, 6, smooth=3); k.col((0.09, 0.09, h), (0, 0, h / 2)); k.static("post")

def lemon_table(k, **_):
    # card table 86 cm, 71 high, a paper cloth would have blown away; sign of cardboard hung over the front edge with tape
    k.box("#teal_faded", (0.860, 0.860, 0.030), (0, 0, 0.695), bev=0.012, segs=3); k.box("cream", (0.820, 0.820, 0.0016), (0, 0, 0.7105), bev=0.0005, segs=1)
    for sx in (-1, 1):
        for sy in (-1, 1): k.tube("steel_brushed", [(sx * 0.385, sy * 0.385, 0.682), (sx * 0.400, sy * 0.400, 0.018)], 0.0110, 10); k.cyl("black", 0.0135, 0.022, (sx * 0.4004, sy * 0.4004, 0.0), n=12, bev=0.002); k.col((0.024, 0.024, 0.69), (sx * 0.394, sy * 0.394, 0.345))
    k.box("@cardboard", (0.560, 0.0032, 0.360), (0.030, -0.4335, 0.520), (0, 1.6, 0), bev=0.0004, segs=1); k.stick("#lemon_sign", (0.030, -0.4354, 0.520), (0, 1.6, 0)); [k.box("duct", (0.050, 0.0008, 0.090), (x, -0.4356, 0.665), (0, a, 0), bev=0) for x, a in ((-0.190, 8), (0.235, -11))]
    k.col((0.860, 0.860, 0.030), (0, 0, 0.695)); k.done(5.6, "wood", "card table", heavy=True, com=(0, 0, 0.55))

build = assembler({"chair": chair, "cooler": cooler, "ice": ice, "string": string, "post": post, "lemon_table": lemon_table})
