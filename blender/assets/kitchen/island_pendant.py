"""Pendant over the island: spun steel cone, blackened outside, aged brass inside, rolled brass rim, brass ball cap, hung on 6 mm brass rods whose
closed eyes meet in one oval link per joint; the cloth cord is threaded through every link. Opal A19 lamp.
Origin: ceiling plane, the lamp hangs down. drop = ceiling to the rim. Light group f1_kitchen_accent.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "island_pendant", "size": [0.41, 0.41, 1.33], "room": "f1_kitchen"}
R, W, HL, HW = 0.0060, 0.0015, 0.0140, 0.0060       # eye (centre line), wire, half length and half width of a link
PITCH = 2 * (HL + R - 2 * W)                         # from eye to eye through one link, everything hangs tight
SIX = math.radians(75)                               # wires with six sides: 60 degrees from side to side would be a hard edge for hl (50), the ends (90) stay sharp

def eye(z, mat, parent):
    """Closed eye in the XZ plane."""
    return hl.sweep("eye", [(R * math.cos(a), 0, z + R * math.sin(a)) for a in [2 * math.pi * i / 10 for i in range(10)]], hl.circle(W, 6), mat=mat, parent=parent, closed=True, smooth_angle=SIX)

def link(z, mat, parent):
    """Oval link in the YZ plane, straight sides."""
    k = HL - HW; P = [(0, HW * math.cos(a), z + (k if math.sin(a) >= 0 else -k) + HW * math.sin(a)) for a in [math.pi * i / 4 for i in range(5)] + [math.pi + math.pi * i / 4 for i in range(5)]]
    return hl.sweep("link", P, hl.circle(W, 6), mat=mat, parent=parent, closed=True, smooth_angle=SIX)

def spline(P, n):
    """Smooth curve through the points (Catmull-Rom), n pieces per span."""
    out = []
    for i in range(len(P) - 1):
        p = [P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]]
        for k in range(n):
            t = k / n; out.append(tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * t + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * t * t + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * t ** 3) for c in range(len(P[0]))))
    return out + [tuple(P[-1])]

def side(o, out):
    """Which side of an open shell has the faces: recalc_face_normals guesses from the farthest face and turns a cone far below its origin inside out. The radial part of the area decides here."""
    me = o.data; s = sum((q.normal.x * q.center.x + q.normal.y * q.center.y) * q.area for q in me.polygons)
    if (s > 0) != out: me.flip_normals(); me.update(); hl.split_normals(me)
    return o

@lean.on
def build(ctx, seed=0, drop=1.33, rods=3, group=cc.ACCENT, watts=10):
    root = ctx.root("island_pendant"); br = ctx.mat("metal_brass_aged"); zb = -drop; H = 0.2035; zt = zb + H
    # shade: one spun sheet of 1.3 mm, rolled outwards over a wire at the rim; the bead and the inside are brass
    n = 6; cone = [(0.2010 + (0.0300 - 0.2010) * i / n + 0.0022 * math.sin(math.pi * i / n), zb + 0.0046 + (H - 0.0066) * i / n) for i in range(n + 1)]; bead = [(0.2024 + 0.0019 * math.cos(math.radians(a)), zb + 0.0019 + 0.0019 * math.sin(math.radians(a))) for a in [-160 + 260 * i / 6 for i in range(7)]]
    lining = ctx.mat("cabinetry_shade_lining"); black = ctx.mat("cabinetry_shade_black"); side(hl.lathe("shade", cone + [(0.0290, zt), (0.0270, zt)], mat=black, parent=root, n=64), True)
    side(hl.lathe("shade_lining", [(0.0270, zt)] + [(r - 0.0014, z - 0.0008) for r, z in cone[::-1]] + bead + [(0.2014, zb + 0.0040), (0.2010, zb + 0.0047)], mat=lining, parent=root, n=64), False)
    # cap: collar, ball, stem
    cz = zt + 0.0135; ball = [(0.0278 * math.cos(math.radians(a)), cz + 0.0278 * math.sin(math.radians(a))) for a in range(-14, 80, 13)]
    P = [hl.lathe("cap", [(0, zt - 0.0050), (0.0335, zt - 0.0050), (0.0345, zt - 0.0042), (0.0345, zt + 0.0008), (0.0335, zt + 0.0022), (0.0295, zt + 0.0032)] + ball + [(0.0052, cz + 0.0282), (0.0046, cz + 0.0310), (0.0024, cz + 0.0326), (0, cz + 0.0328)], mat=br, parent=root, n=36)]
    hi, lo = -0.0368 - R, cz + 0.0322 + R; L = (hi - lo - (rods + 1) * PITCH) / rods; links = []; z = hi; P.append(eye(z, br, root))          # canopy eye, then link, rod with two eyes, link ...
    for i in range(rods + 1):
        links.append(z - PITCH / 2); P.append(link(links[-1], br, root)); z -= PITCH; P.append(eye(z, br, root))
        if i < rods:
            a, b = z - R, z - L + R; t = 0.0030; P.append(hl.lathe("rod", [(0, b - 0.0004), (0.0019, b), (0.0024, b + 0.0014), (0.0041, b + 0.0024), (0.0045, b + 0.0040), (0.0041, b + 0.0056), (t, b + 0.0066), (t, a - 0.0066), (0.0041, a - 0.0056), (0.0045, a - 0.0040), (0.0041, a - 0.0024), (0.0024, a - 0.0014), (0.0019, a), (0, a + 0.0004)], mat=br, parent=root, n=16)); z -= L; P.append(eye(z, br, root))
    P.append(hl.lathe("canopy", [(0, -0.0380), (0.0024, -0.0378), (0.0050, -0.0355), (0.0058, -0.0300), (0.0125, -0.0270), (0.0140, -0.0235), (0.0135, -0.0215), (0.0560, -0.0205), (0.0610, -0.0185), (0.0632, -0.0150), (0.0635, -0.0020), (0.0625, -0.0002), (0, -0.0002)], mat=br, parent=root, n=44))
    for a in (90, 270): P.append(hl.sphere("nut", 0.0052, (0.040 * math.cos(math.radians(a)), 0.040 * math.sin(math.radians(a)), -0.0225), br, root, 10))
    P.append(hl.cyl("bushing", 0.0044, 0.0040, (0.0230, 0, -0.0246), br, root, 0.0012, 12)); hl.join(P, "metalwork")
    # cloth cord, 5 mm: out of the canopy, tight beside the rods, through every link to the other side, into the cap
    Q = [(0.0230, 0, -0.0200), (0.0226, 0, -0.0290), (0.0170, 0, -0.0370)]; s = 1
    for i, zl in enumerate(links):
        Q += [(s * 0.0126, 0, zl + 0.0170), (0, 0, zl), (-s * 0.0126, 0, zl - 0.0170)]; s = -s
        if i < rods: m = zl - PITCH / 2 - L / 2; Q += [(s * 0.0072, 0.0004, m + L / 2 - 0.030), (s * 0.0061, 0.0012, m + L / 5), (s * 0.0064, -0.0010, m - L / 6), (s * 0.0072, 0.0004, m - L / 2 + 0.030)]
    Q[-1] = (s * 0.0118, 0, links[-1] - 0.0190); Q += [(s * 0.0112, 0, cz + 0.0290), (s * 0.0104, 0, cz + 0.0220)]
    hl.sweep("cord", spline(Q, 3), hl.circle(0.0025, 5), mat=ctx.mat("cabinetry_cord"), parent=root, smooth_angle=SIX)
    # lamp holder: brass sleeve, then the ring of the E26 base, the opal collar and the glowing globe
    hl.lathe("socket", [(0, zt - 0.004), (0.0210, zt - 0.004), (0.0210, zt - 0.030), (0.0195, zt - 0.034), (0.0195, zt - 0.050), (0.0186, zt - 0.052), (0.0165, zt - 0.052), (0.0160, zt - 0.040), (0, zt - 0.040)], mat=br, parent=root, n=24)
    bz = zt - 0.050; hl.lathe("lamp_base", [(0.0118, bz + 0.0080), (0.0131, bz + 0.0040), (0.0136, bz - 0.0002), (0.0131, bz - 0.0022), (0.0137, bz - 0.0040), (0.0130, bz - 0.0058)], mat=ctx.mat("cabinetry_nickel"), parent=root, n=22)
    hl.lathe("lamp_collar", [(0.0128, bz - 0.0054), (0.0142, bz - 0.0060), (0.0150, bz - 0.0085), (0.0156, bz - 0.0128), (0.0150, bz - 0.0132)], mat=ctx.mat("cabinetry_opal"), parent=root, n=26)
    prof = spline([(0.0150, bz - 0.0126), (0.0168, bz - 0.0200), (0.0212, bz - 0.0310), (0.0264, bz - 0.0430), (0.0296, bz - 0.0550), (0.0300, bz - 0.0645), (0.0280, bz - 0.0760), (0.0226, bz - 0.0860), (0.0140, bz - 0.0925), (0.0060, bz - 0.0950), (0, bz - 0.0955)], 2)
    bulb = hl.lathe("bulb", prof, mat=ctx.mat("cabinetry_bulb"), parent=root, n=36)
    for l in bulb.data.loops: q = (bz - 0.0126 - bulb.data.vertices[l.vertex_index].co.z) / 0.0829; uv = bulb.data.uv_layers["UVMap"].data[l.index]; uv.uv = (uv.uv[0], 0.1375 * (q / 0.57 * 0.60 if q < 0.57 else 0.60 + (q - 0.57) * 0.40))      # glow: dim at the neck, full at the belly
    bulb["group"] = group; bulb.visible_shadow = False
    ctx.fx("light", {"light": {"group": group, "type": "point", "size": [0.05, 0.05], "watts": watts, "kelvin": 2700}}, (0, 0, bz - 0.060), root)
    ctx.col(root, (0.30, 0.30, H), (0, 0, zb + H / 2)); return root
