"""Stand mixer with a tilting head (Ansley, soft aqua enamel) and its steel bowl. piece "mixer" | "bowl": two loose things, the bowl stands on the pad at SEAT.
Mixer: origin middle of the foot, head to -Y, 0.205 x 0.365 x 0.322; head up 36 degrees: 0.442 high, so it just clears the light rail under the wall cabinets (0.448).
Parts for behaviors/stand_mixer.js: head (hinge), knob_speed (slide 0 to 0.045 = off to 10), hook_mount and beater (rotary, driven), bowl = the loose thing with "mixer_bowl".
"""
import sys, math
import bpy, bmesh
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "stand_mixer", "size": [0.205, 0.365, 0.322], "room": "f1_kitchen"}
SEAT = (0.0, -0.070, 0.0285)                              # foot of the bowl on the pad
PIVOT = (0.0, 0.120, 0.205)
CORD = (0.030, 0.1820, 0.034)                             # behind the sleeve at the back
E = 2.4                                                   # superellipse of the head
HEAD = hl.catmull([(0.066, 0.030, 0.030, 0.0520), (0.062, 0.062, 0.064, 0.0530), (0.050, 0.088, 0.092, 0.0540), (0.025, 0.106, 0.112, 0.0550), (-0.020, 0.113, 0.119, 0.0560), (-0.100, 0.114, 0.120, 0.0560), (-0.180, 0.112, 0.119, 0.0560), (-0.230, 0.106, 0.113, 0.0560), (-0.262, 0.094, 0.100, 0.0565), (-0.284, 0.074, 0.080, 0.0570), (-0.294, 0.052, 0.056, 0.0570), (-0.298, 0.030, 0.034, 0.0570)], 3)      # y, width, height, middle; in the frame of the hinge
BOWL = [(0.0560, 0.0), (0.0570, 0.0060), (0.0660, 0.0100), (0.0800, 0.0200), (0.0935, 0.0380), (0.1045, 0.0720), (0.1090, 0.1100), (0.1105, 0.1460)]

def side(y, z):
    """Half width of the head at a place on its flank."""
    for a, b in zip(HEAD, HEAD[1:]):
        if b[0] <= y <= a[0]:
            t = (a[0] - y) / max(a[0] - b[0], 1e-9); w, h, c = (a[k] + (b[k] - a[k]) * t for k in (1, 2, 3)); return w / 2 * max(1 - (abs(z - c) / (h / 2)) ** E, 0) ** (1 / E)
    return 0.0

def hug(ctx, name, mat, parent, y, z, w, h, uv=(0, 0, 1, 1), lift=0.0004, s=1, nx=4, nz=6):
    """Sheet that follows the flank of the head. s = 1: the +X side, readable from there."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = []
    for j in range(nz + 1):
        for i in range(nx + 1): a = y + s * w * (i / nx - 0.5); q = z + h * (j / nz - 0.5); V.append(bm.verts.new((s * (side(a, q) + lift), a, q)))
    for j in range(nz):
        for i in range(nx):
            k = j * (nx + 1) + i; f = bm.faces.new((V[k], V[k + 1], V[k + nx + 2], V[k + nx + 1]))
            for l, (p, q) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (uv[0] + (uv[2] - uv[0]) * p / nx, uv[1] + (uv[3] - uv[1]) * q / nz)
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, uv="keep", angle=math.radians(80))

def mixer(ctx, root):
    M = ctx.mat; en = "appliances_enamel"; bk = "k_plastic_black"
    R = [(0.193, 0.338, 0.079, 0.0045), (0.205, 0.350, 0.085, 0.0100), (0.205, 0.350, 0.085, 0.0170), (0.178, 0.322, 0.072, 0.0225)]; rc.loft(ctx, "foot", rc.rounded(R, {1: 0.004, 2: 0.004}, 3), en, root, cap0=True, segs=9)
    hl.lathe("pad", [(0.0880, 0.0205), (0.0840, 0.0262), (0.0800, 0.0285), (0.0600, 0.0285), (0, 0.0285)], (SEAT[0], SEAT[1], 0), M(en), root, 56); hl.lathe("pad_ring", [(0.0625, 0.0282), (0.0640, 0.0288), (0.0660, 0.0288), (0.0675, 0.0282)], (SEAT[0], SEAT[1], 0), M("k_steel"), root, 56)
    C = hl.catmull([(0.150, 0.150, 0.0180, 0.095), (0.120, 0.122, 0.0400, 0.106), (0.099, 0.102, 0.0800, 0.115), (0.094, 0.097, 0.1300, 0.118), (0.099, 0.109, 0.1700, 0.116), (0.105, 0.126, 0.2005, 0.110)], 3); ac.skin(ctx, "column", [ac.egg(w, d, z, 0, cy, 40, 2.5) for w, d, z, cy in C], en, root)
    ac.feet(ctx, [(sx * 0.072, y) for sx in (-1, 1) for y in (-0.115, 0.125)] + [(0, -0.155)], 0.0125, 0.0050, root); ac.prints(ctx, "plate", [("plate_mixer", 0, 0, 0, 1.0, 180)], root, (0, 0.040, 0.0043), (90, 0, 0)); ac.boot(ctx, (CORD[0], 0.1600, CORD[2]), (0, 1, 0), root)
    # head
    h = hl.empty("head", PIVOT, root); ac.skin(ctx, "head_shell", [ac.along_y(ac.egg(w, t, y, 0, c, 44, E)) for y, w, t, c in HEAD], en, h)
    for s in (-1, 1):
        u0, v0, u1, v1 = ac.ATLAS["ansley"]["uv"]; w, t = ac.ATLAS["ansley"]["size"]; hug(ctx, "brand", ac.PRINT, h, -0.170, 0.0640, w * 1.35, t * 1.35, (u0, v0, u1, v1), s=s, nz=3)
        hug(ctx, "trim", "k_steel", h, -0.112, 0.0420 if s < 0 else 0.0510, 0.155, 0.0034, (0, 0, 0.155, 0.0034), 0.0007, s, 8, 1)
    hl.lathe("hub", [(0.0245, 0), (0.0245, 0.0070), (0.0225, 0.0095), (0.0060, 0.0100), (0.0055, 0.0085), (0, 0.0085)], (0, -0.2900, 0.0570), M("k_steel"), h, 36, axis="y"); hl.lathe("hub_screw", [(0.0050, 0), (0.0050, 0.010), (0.0105, 0.0110), (0.0110, 0.0190), (0.0095, 0.0205), (0, 0.0205)], (0.0300, -0.2730, 0.0570), M(bk), h, 20, axis="x")
    # speed: the lever slides along the scale on the +X side
    c = -0.0550; y0 = c - 0.02295; u0, v0, u1, v1 = ac.ATLAS["mixer_speed"]["uv"]; w, t = ac.ATLAS["mixer_speed"]["size"]; hug(ctx, "speed_scale", ac.PRINT, h, c, 0.0340, w * 0.90, t * 0.90, (u0, v0, u1, v1)); hug(ctx, "speed_slit", "range_void", h, c, 0.0205, 0.0520, 0.0034, (0, 0, 1, 1), 0.0003, nz=1)
    k = hl.lathe("knob_speed", [(0.0030, -0.004), (0.0030, 0.0080), (0.0070, 0.0092), (0.0082, 0.0135), (0.0080, 0.0200), (0.0065, 0.0222), (0, 0.0226)], (side(y0, 0.0205), y0, 0.0205), M(bk), h, 24, axis="x"); ctx.hs(k, {"joint": "slide", "axis": "y", "min": 0, "max": 0.0450, "detents": [0, 0.009, 0.018, 0.027, 0.036, 0.045], "name": "mixer speed", "feel": "knob_click", "part": "knob_speed", "latch": False})
    # planet gear: the beater turns round its own axis while the axis goes round the bowl
    m = hl.empty("hook_mount", (0, -0.190, -0.0040), h); hl.lathe("planet", [(0.0320, 0.0060), (0.0320, -0.0060), (0.0300, -0.0085), (0.0120, -0.0095), (0, -0.0095)], (0, 0, 0), M("k_steel"), m, 40); ctx.hs(m, {"joint": "rotary", "axis": "z", "min": 0, "max": 360, "endless": True, "driven": True, "name": "beater", "part": "hook_mount"})
    b = hl.empty("beater", (0.0180, 0, -0.0100), m); half = [(-0.0120, -0.0300), (-0.0400, -0.0480), (-0.0480, -0.0830), (-0.0420, -0.1230), (-0.0180, -0.1525)]; hole = lambda p, r: rc.fil(p, r, 2)
    up = [(-0.0050, -0.0440), (-0.0330, -0.0570), (-0.0390, -0.0800), (-0.0050, -0.0860)]; lo = [(-0.0050, -0.0940), (-0.0390, -0.0920), (-0.0345, -0.1190), (-0.0150, -0.1425), (-0.0050, -0.1430)]; mir = lambda p: [(-x, z) for x, z in p][::-1]
    P = [hl.extrude("paddle", rc.fil(half + mir(half), 0.010, 3), 0.0070, (0, 0.0035, 0), M("k_aluminium"), None, 0.0014, 2, plane="xz", holes=[hole(up, 0.004), hole(mir(up), 0.004), hole(lo, 0.005), hole(mir(lo), 0.005)]), hl.lathe("shaft", [(0.0060, 0.0040), (0.0060, -0.0140), (0.0105, -0.0150), (0.0105, -0.0330), (0.0085, -0.0360), (0, -0.0360)], mat=M("k_aluminium"), n=20)]
    ac.one(P, "beater_mesh", b); ctx.hs(b, {"joint": "rotary", "axis": "z", "min": 0, "max": 360, "endless": True, "driven": True, "start": 28, "name": "beater", "part": "beater"})
    ctx.col(h, (0.1080, 0.3300, 0.1080), (0, -0.1160, 0.0570)); ctx.hs(h, {"joint": "hinge", "axis": "-x", "min": 0, "max": 36, "name": "mixer head", "feel": "lid", "gravity": False, "mass": 3.0, "friction": 7, "part": "head"})
    ctx.col(root, (0.2000, 0.3440, 0.0220), (0, 0, 0.0110)); ctx.col(root, (0.1500, 0.1500, 0.0085), (SEAT[0], SEAT[1], 0.02425)); ctx.col(root, (0.0980, 0.1080, 0.1800), (0, 0.1160, 0.1110))
    kc.prop(ctx, root, 10.2, "metal", "stand mixer", "compound", behavior="stand_mixer", friction=0.85)

def bowl(ctx, root):
    M = ctx.mat; t = 0.0012; fine = hl.catmull(BOWL[1:], 3); ins = [(0.0600, 0.0078)] + [(r - t, z + t * 0.6) for r, z in fine if z > 0.0090]
    hl.lathe("bowl", [(0, 0.0058), (0.0495, 0.0058), (0.0510, 0.0006), (0.0516, 0), (0.0555, 0), (0.0562, 0.0006)] + fine + [(0.1112, 0.1475), (0.1128, 0.1480), (0.1133, 0.1492), (0.1125, 0.1503), (0.1108, 0.1500)] + ins[::-1] + [(0, 0.0075)], mat=M("appliances_steel"), parent=root, n=72)
    path = hl.fillet_path([(0.1050, 0, 0.1330), (0.1480, 0, 0.1310), (0.1450, 0, 0.0620), (0.1010, 0, 0.0610)], 0.018, 5); hl.sweep("handle", path, hl.rounded_rect(0.0040, 0.0190, 0.0018, 2), mat=M("k_steel_brushed"), parent=root, up=(0, 1, 0)); ctx.fx("handle", {"part": "handle"}, (0.1470, 0, 0.0970), root)
    kc.col_vessel(ctx, root, 0.0780, 0.1500, 0.0070, 0, 12, 0.1120); ctx.col(root, (0.0060, 0.0190, 0.0700), (0.1465, 0, 0.0965))
    prof = [[0.0600, 0.0078]] + [[round(r, 5), round(z, 5)] for r, z in ins[1:] if z < 0.146][::2]
    kc.prop(ctx, root, 0.62, "metal_thin", "mixer bowl", "compound", behavior=["pour"], mixer_bowl=True, container={"capacity": 4.3, "inner": [0.0600, 0.1093, 0.1380], "base": 0.0078, "content": None, "level": 0, "profile": prof, "drink": False})

@lean.tight(0.00025, 0.3, over=500)
def build(ctx, seed=0, piece="mixer"):
    root = ctx.root("stand_mixer" if piece == "mixer" else "mixer_bowl")
    if piece == "mixer": mixer(ctx, root)
    else: bowl(ctx, root)
    return root
