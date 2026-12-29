"""Apron-front fireclay sink, 0.84 x 0.508, under the stone, with a disposal flange, rubber splash guard and solid stopper. Below it: disposal on its three-bolt mount, trap, stop valves, hoses, outlet.
Origin: wall plane at the middle of the sink on the floor (world 0.10, 8.00, 0), rot 90. Apron front at y=-0.646, rim top z 0.8795."""
import sys, math, bmesh, hl
from mathutils import Vector, Matrix, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, surfaces_common as sc, surfaces_plate as sp
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "sink_apron", "size": [0.84, 0.51, 0.26], "room": "f1_kitchen"}
X, YF, YB, ZB, ZT = 0.42, -0.646, -0.138, 0.6225, 0.8795          # outer body
IX, IF, IB, ZF = 0.398, -0.615, -0.160, 0.6565                      # basin: half width, front, back, floor at its edge
DRAIN = (0.0, -0.385); RAD = math.pi / 180; WALL = -0.0074         # face of the cabinet's back panel
DISH = ((0.0790, 0.0040), (0.0740, 0.0044), (0.0695, 0.0051), (0.0655, 0.0061), (0.0620, 0.0072), (0.0590, 0.0081), (0.0555, 0.0086), (0.0470, 0.0088))   # the dish around the drain: radius, depth below ZF
ZD = ZF - 0.0088                                                      # its floor, the flange lies on it

def body(ctx, root):
    R = []; B, T, I = 0.010, 0.0100, 0.0085; cx, cy = DRAIN
    def outer(d, z): R.append([(x, y, z) for x, y in sc.rrect(-X + d, X - d, YF + d, YB - d, 0.016 - min(d, 0.010) * 0.5, 6, 14, 7)])
    def inner(d, z, r=0.034): R.append([(x, y, z) for x, y in sc.rrect(-IX + d, IX - d, IF + d, IB - d, r, 6, 14, 7)])
    def ring(P, r, z): R.append([(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in (math.atan2(p[1] - cy, p[0] - cx) for p in P)])
    outer(0.016, ZB); q = R.pop(); ring(q, 0.0470, ZB)                                      # the hole for the drain goes through the whole floor
    R.append([(x + (cx - x) * k, y + (cy - y) * k, z) for (x, y, z), k in ((p, 0.030 + 0.055 * max(0.0, noise.noise(Vector((p[0] * 23, p[1] * 23, 1.3))) + 0.12)) for p in q)])   # here the glaze ends, in runs
    raw = len(R) - 1; R.append(q)
    for d, z in sc.fillet(B, ZB + B, B, -90, -180, 4): outer(d, z)
    for z in (0.70, 0.78): outer(0, z)
    for d, z in sc.fillet(T, ZT - T, T, 180, 90, 6): outer(d, z)
    for d, z in sc.fillet(-I, ZT - I, I, 90, 0, 6): inner(d, z, 0.034 - d)
    for z in (0.80, 0.74): inner((ZT - z) * 0.020, z)
    F = 0.026; d0 = 0.0042
    for d, z in sc.fillet(F, ZF + F, F, 180, 270, 7): inner(d0 + d, z, 0.034 - 0.008 * (d / F))
    base = R[-1]; m = len(base); a0 = math.atan2(base[0][1] - cy, base[0][0] - cx); even = [a0 + 2 * math.pi * i / m for i in range(m)]; r0, dz = DISH[0]                                                       # 1.5 to 3.5 % fall from every side to the dish
    for t in (0.30, 0.60, 0.84, 1.0):
        row = []
        for (x, y, z), a in zip(base, even): c = Vector((cx + r0 * math.cos(a), cy + r0 * math.sin(a))); p = Vector((x, y)).lerp(c, t); row.append((p.x, p.y, ZF - dz * t))
        R.append(row)
    for r, z in DISH[1:]: ring(R[-1], r, ZF - z)
    ring(R[-1], 0.0470, ZB); n = len(R[0])
    def fired(p):             # fireclay is never quite flat, its rim wanders by about a millimetre
        q = p * 5.5; w = p * 13; k = min(1.0, max(0.0, (math.hypot(p.x - cx, p.y - cy) - 0.060) / 0.04)); return p + (Vector((noise.noise(q), noise.noise(q + Vector((31, 0, 0))), 0.4 * noise.noise(q + Vector((0, 57, 0))))) * 0.0009 + Vector((noise.noise(w), noise.noise(w + Vector((9, 0, 0))), 0.0)) * 0.0005) * k
    s = sc.skin("sink", R, [ctx.mat("surfaces_fireclay"), ctx.mat("surfaces_bisque")], root, fn=fired)
    for i, f in enumerate(s.data.polygons): f.material_index = 1 if i < raw * n or i >= (len(R) - 2) * n else 0          # underside and bore are bare clay
    return s

def drain(ctx, root):
    """What a disposal shows from above: a wide steel flange, the rubber splash guard 20 mm below it, the solid stopper with its knob."""
    st, rb = ctx.mat("k_steel"), ctx.mat("surfaces_baffle"); x, y = DRAIN; z = ZD
    d = hl.lathe("drain", [(0.0574, -0.0006), (0.0574, 0.0004), (0.0570, 0.0011), (0.0560, 0.0015), (0.0530, 0.0014), (0.0490, 0.0004), (0.0462, -0.0014), (0.0448, -0.0042), (0.0442, -0.0090), (0.0440, -0.0180), (0.0440, -0.0480), (0.0425, -0.0480)], (x, y, z), st, root, 56)
    ctx.hs(d, {"part": "drain"}); hl.lathe("ring", [(0.0560, -0.0004), (0.0560, 0.0010), (0.0572, 0.0011), (0.0582, 0.0007), (0.0590, -0.0004)], (x, y, z), ctx.mat("surfaces_putty"), root, 48)
    # splash guard: a rim against the wall and eight flaps that sag a little towards the middle
    bm = bmesh.new(); N, m, g = 8, 5, 0.00065; prof = ((0.0415, -0.0190), (0.0330, -0.0196), (0.0210, -0.0214), (0.0100, -0.0240), (0.0032, -0.0262)); t = 0.0022
    for k in range(N):
        a0, a1 = 2 * math.pi * k / N, 2 * math.pi * (k + 1) / N; top, low = [], []
        for r, h in prof:
            e = min(g / r, (a1 - a0) * 0.42); A = [a0 + e + (a1 - a0 - 2 * e) * i / m for i in range(m + 1)]; sag = 0.0010 * math.sin(k * 2.4); top.append([bm.verts.new((r * math.cos(a), r * math.sin(a), h + sag * (0.042 - r) / 0.04 - 0.0012 * abs(2 * i / m - 1) ** 2 * (0.045 - r) / 0.04)) for i, a in enumerate(A)]); low.append([bm.verts.new(v.co - Vector((0, 0, t))) for v in top[-1]])
        for S, flip in ((top, False), (low, True)):
            for u, v in zip(S, S[1:]):
                for i in range(m): q = (u[i], v[i], v[i + 1], u[i + 1]); bm.faces.new(q if flip else q[::-1])
        for i in (0, m):
            for j in range(len(prof) - 1): q = (top[j][i], low[j][i], low[j + 1][i], top[j + 1][i]); bm.faces.new(q[::-1] if i == 0 else q)
        for i in range(m): bm.faces.new((top[-1][i + 1], low[-1][i + 1], low[-1][i], top[-1][i]))
    f = hl.weighted(hl.mesh_obj("baffle", bm, rb, root, (x, y, z), angle=40 * RAD))
    hl.join([f, hl.lathe("baffle", [(0.0438, -0.0130), (0.0420, -0.0124), (0.0408, -0.0140), (0.0406, -0.0186), (0.0418, -0.0194), (0.0438, -0.0194)], (x, y, z), rb, root, 40)], "baffle")
    # stopper: steel plate with a rubber edge, a rubber body that sits in the splash guard and a steel knob
    s = hl.lathe("stopper", [(0.0405, 0.0004), (0.0412, 0.0010), (0.0411, 0.0018), (0.0400, 0.0025), (0.0372, 0.0027), (0.0340, 0.0021), (0.0200, 0.0015), (0.0095, 0.0016), (0.0072, 0.0024), (0.0058, 0.0050), (0.0055, 0.0085), (0.0068, 0.0108), (0.0098, 0.0124), (0.0112, 0.0146), (0.0110, 0.0172), (0.0092, 0.0192), (0.0050, 0.0202), (0, 0.0204)], (x, y, z + 0.0002), st, root, 40)
    h = hl.lathe("stopper", [(0.0405, 0.0006), (0.0432, 0.0004), (0.0436, -0.0006), (0.0430, -0.0018), (0.0385, -0.0030), (0.0365, -0.0060), (0.0355, -0.0120), (0.0330, -0.0130), (0, -0.0130)], (0, 0, 0), rb, s, 36); hl.join([s, h], "stopper"); ctx.col(s, (0.080, 0.080, 0.004), (0, 0, 0)); ctx.col(s, (0.020, 0.020, 0.018), (0, 0, 0.011))
    ctx.hs(s, {"part": "stopper", "joint": "slide", "axis": "z", "min": 0, "max": 0.014, "name": "sink stopper", "feel": "lid"})
    hl.cyl("pit", 0.0432, 0.0010, (x, y, z - 0.0470), ctx.mat("k_rubber_black"), root, 0, 32)
    ctx.fx("basin", {"part": "basin", "fx": "basin", "shape": [round(2 * IX - 0.012, 3), round(IB - IF - 0.012, 3)], "max": 0.19, "offset": [0, round((IB + IF) / 2 - y, 4)],
        "basin": {"type": "rect", "size": [round(2 * IX - 0.001, 3), round(IB - IF - 0.001, 3)], "depth": round(ZT - z - 0.0025, 3), "corner": 0.034, "taper": 0.985, "center": [0, round((IB + IF) / 2 - y, 4)]}}, (x, y, z + 0.0018), root)

# ------------------------------------------------------------------ below the sink
def gear(name, R, n, amp, zs, at, mat, root, rot=(0, 0, 0), steps=4, sharp=2.0):
    """Turned part with n moulded ribs: zs = [(radius, z, share of the rib height), ...]."""
    m = n * steps; rings = [[((r + amp * k * max(0.0, math.cos(2 * math.pi * i / steps)) ** (1 / sharp)) * math.cos(2 * math.pi * i / m), (r + amp * k * max(0.0, math.cos(2 * math.pi * i / steps)) ** (1 / sharp)) * math.sin(2 * math.pi * i / m), z) for i in range(m)] for r, z, k in zs]
    return sc.skin(name, rings, mat, root, at=at, rot=rot, cap0=False, cap1=False, angle=38 * RAD, flip=zs[0][1] > zs[-1][1])

def slipnut(root, at, mat, rot=(0, 0, 0), threads=True):
    """Slip nut of white PVC, 54 mm with ten ribs, the washer edge and two turns of thread beside it. Threads on the +z side."""
    P = [gear("trap", 0, 10, 0.0021, [(0.0198, -0.0120, 0), (0.0236, -0.0120, 0), (0.0246, -0.0110, 0.6), (0.0249, -0.0095, 1), (0.0249, 0.0080, 1), (0.0246, 0.0095, 0.6), (0.0236, 0.0104, 0), (0.0205, 0.0104, 0)], at, mat, root, rot)]
    P.append(hl.lathe("trap", [(0.0196, -0.0150), (0.0212, -0.0148), (0.0214, -0.0120), (0.0196, -0.0120)], at, mat, root, 24, rot=rot))
    if threads: P.append(hl.lathe("trap", [(0.0196, 0.0100)] + [(0.0207 + (0.0009 if i % 2 else 0), 0.0104 + 0.0016 * i) for i in range(7)] + [(0.0218, 0.0210), (0.0218, 0.0240), (0.0196, 0.0246)], at, mat, root, 24, rot=rot))
    return P

def hexnut(name, af, h, at, mat, root, rot=(0, 0, 0), r_in=0.0):
    """Hexagon nut with turned-down corners. af: width across flats."""
    r = af / math.sqrt(3); c = r * 0.09
    return hl.lathe(name, [(r_in, 0), (r - c, 0), (r, c * 0.6), (r, h - c * 0.6), (r - c, h), (r_in, h)], at, mat, root, 6, rot=rot)

def plumbing(ctx, root):
    """What you see when the doors below are open."""
    pvc, blk, st, zn, hose, rb = ctx.mat("surfaces_pvc"), ctx.mat("surfaces_shell"), ctx.mat("k_steel"), ctx.mat("k_zinc"), ctx.mat("surfaces_braid_fine"), ctx.mat("k_rubber_black"); x, y = DRAIN; S = ZB; P = []; L = lambda name, prof, mat, n=32, at=(x, y, S), rot=(0, 0, 0): P.append(hl.lathe(name, prof, at, mat, root, n, rot=rot))
    # mount: rubber gasket and backup ring against the clay, the three-lobed ring with its bolts, snap ring, turning ring, cushion
    L("disposal", [(0.0445, 0.0), (0.0595, 0.0), (0.0600, -0.0020), (0.0595, -0.0040), (0.0445, -0.0040)], rb); L("disposal", [(0.0445, -0.0040), (0.0580, -0.0040), (0.0585, -0.0050), (0.0585, -0.0068), (0.0578, -0.0076), (0.0445, -0.0076)], zn)
    L("disposal", [(0.0440, -0.0060), (0.0440, -0.0400)], st, 32)
    lobe = []; n = 54
    for i in range(n): a = 2 * math.pi * i / n; k = max(0.0, math.cos(1.5 * (((a - 30 * RAD + math.pi / 3) % (2 * math.pi / 3)) - math.pi / 3))) ** 14; lobe.append(((0.0535 + 0.0150 * k) * math.cos(a), (0.0535 + 0.0150 * k) * math.sin(a)))
    P.append(hl.extrude("disposal", lobe, 0.0042, (x, y, S - 0.0205), zn, root, 0.0010, 1, holes=[hl.circle(0.0442, 32)]))
    for a in (30, 150, 270):
        bx, by = x + 0.0610 * math.cos(a * RAD), y + 0.0610 * math.sin(a * RAD); P.append(hl.cyl("disposal", 0.0030, 0.0290, (bx, by, S - 0.0345), st, root, 0.0004, 12)); P.append(hexnut("disposal", 0.0100, 0.0042, (bx, by, S - 0.0247), st, root)); P.append(hl.lathe("disposal", [(0, -0.0372), (0.0040, -0.0370), (0.0052, -0.0358), (0.0054, -0.0342), (0.0030, -0.0340)], (bx, by, S), st, root, 16)); P.append(hl.box("disposal", (0.0085, 0.0011, 0.0006), (bx, by, S - 0.0372), rb, root, 0, rot=(0, 0, a * 1.7)))
    P.append(hl.tube("disposal", [((0.0452) * math.cos(t * RAD) + x, 0.0452 * math.sin(t * RAD) + y, S - 0.0260) for t in range(12, 349, 16)], 0.0014, mat=st, parent=root, n=8))
    L("disposal", [(0.0440, -0.0400), (0.0560, -0.0400), (0.0578, -0.0408), (0.0584, -0.0424), (0.0584, -0.0520), (0.0576, -0.0534), (0.0556, -0.0538), (0.0440, -0.0538)], zn, 36)
    for a in (75, 195, 315):          # rolled ears for the wrench
        P.append(hl.tube("disposal", [(x + r * math.cos((a + o) * RAD), y + r * math.sin((a + o) * RAD), S - 0.0470) for r, o in ((0.0570, -9), (0.0660, -8), (0.0690, 0), (0.0660, 8), (0.0570, 9))], 0.0026, mat=zn, parent=root, n=8, fillet=0.005))
    L("disposal", [(0.0440, -0.0538), (0.0520, -0.0538), (0.0535, -0.0550), (0.0535, -0.0600), (0.0520, -0.0612), (0.0470, -0.0612)], rb)
    # housing: neck, shoulder, ribbed upper half, 1 mm seam, lower can with the rating plate, reset button underneath. Neck 56 % of the body
    B = 0.0860; L("disposal", [(0.0440, -0.0606), (0.0482, -0.0608), (0.0484, -0.0640), (0.0484, -0.0700), (0.0500, -0.0740), (0.0560, -0.0785), (0.0680, -0.0840), (0.0770, -0.0910), (0.0815, -0.0990), (0.0828, -0.1060)], blk, 40)
    P.append(gear("disposal", 0, 30, 0.0021, [(0.0828, -0.1060, 0), (0.0828, -0.1090, 0.2), (0.0830, -0.1120, 1), (0.0836, -0.1560, 1), (0.0838, -0.1590, 0.2), (0.0840, -0.1620, 0)], (x, y, S), blk, root, steps=4))
    L("disposal", [(0.0840, -0.1620), (0.0858, -0.1630), (0.0864, -0.1650), (0.0864, -0.1716), (0.0858, -0.1724), (0.0842, -0.1726), (0.0842, -0.1736), (0.0858, -0.1738), (0.0862, -0.1748), (B, -0.1800), (B, -0.2960), (0.0852, -0.3040), (0.0820, -0.3110), (0.0750, -0.3160), (0.0640, -0.3176), (0.0200, -0.3180), (0.0180, -0.3166), (0, -0.3166)], blk, 40)
    for i in range(6): a = (60 * i + 12) * RAD; P.append(hl.lathe("disposal", [(0.0034, 0), (0.0034, 0.0022), (0.0026, 0.0030), (0, 0.0031)], (x + 0.0862 * math.cos(a), y + 0.0862 * math.sin(a), S - 0.1683), st, root, 10, rot=(90, 0, 60 * i + 12 + 90)))
    L("disposal", [(0.0085, -0.3164), (0.0085, -0.3200), (0.0075, -0.3212), (0, -0.3214)], ctx.mat("surfaces_red"), 16)
    m, rl, hw, z0 = 14, B + 0.0003, 0.042 / B, S - 0.2770; bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new((x + rl * math.sin(hw * (2 * i / m - 1) + 0.12), y - rl * math.cos(hw * (2 * i / m - 1) + 0.12), z)) for i in range(m + 1)] for z in (z0, z0 + 0.074)]
    for i in range(m):
        for l, uv in zip(bm.faces.new((V[0][i], V[0][i + 1], V[1][i + 1], V[1][i])).loops, ((i / m, 0), ((i + 1) / m, 0), ((i + 1) / m, 1), (i / m, 1))): l[uvl].uv = uv
    hl.mesh_obj("label", bm, ctx.mat("surfaces_label"), root, uv="keep")
    # discharge: elbow on a two-bolt flange, 100 mm of straight pipe, slip nut, the U, union, trap arm into the wall
    zo = S - 0.1345; px = x + 0.150; pr = 0.0195; sec = [(pr * math.cos(a) * (1.018 if i % 10 == 5 else 1), pr * math.sin(a) * (1.018 if i % 10 == 5 else 1)) for i, a in enumerate(2 * math.pi * k / 20 for k in range(20))]          # with the parting line of the mould
    Q = lambda path, fil: P.append(hl.sweep("trap", hl.fillet_path(path, fil, 7), sec, mat=pvc, parent=root))
    P.append(hl.extrude("disposal", [(0.0440 * math.cos(t), (0.0275 + 0.004 * abs(math.sin(t))) * math.sin(t)) for t in [2 * math.pi * i / 28 for i in range(28)]], 0.0040, (x + 0.0830, y, zo), zn, root, 0.0009, 1, plane="yz"))
    for s in (-1, 1): P.append(hexnut("disposal", 0.0100, 0.0050, (x + 0.0870, y + s * 0.0350, zo), st, root, (0, 90, 0)))
    zt = S - 0.2900; zb = zt - 0.0700; y2 = y + 0.1000; za = zt + 0.0180
    Q([(x + 0.0800, y, zo), (px, y, zo), (px, y, zt - 0.010)], 0.034); Q([(px, y, zt + 0.004), (px, y, zb), (px, y2, zb), (px, y2, zt - 0.002)], 0.0495); Q([(px, y2, zt - 0.010), (px, y2, za + 0.036), (px, WALL + 0.004, za + 0.030)], 0.030)
    P += slipnut(root, (px, y, zt), pvc, (180, 0, 0)); P += slipnut(root, (px, y2, zt - 0.006), pvc, (180, 0, 0)); L("trap", [(0.0197, 0), (0.0225, 0.0005), (0.0230, 0.0020), (0.0230, 0.0180), (0.0225, 0.0195), (0.0197, 0.0200)], pvc, 24, (px, y2 + 0.052, za + 0.0349), (90, 0, 0))
    L("trap", [(0.0197, 0.0095), (0.0206, 0.0090), (0.0230, 0.0068), (0.0400, 0.0040), (0.0445, 0.0022), (0.0450, 0)], st, 32, (px, WALL, za + 0.0301), (90, 0, 0))
    kc.label_wrap("print", pr + 0.0001, 0.090, ctx.mat("surfaces_pvc_print"), root, (px, y, zt + 0.020), -58, 0, 8)
    # dishwasher drain: ribbed hose with a high loop, pushed on the inlet of the housing and clamped
    a = 215 * RAD; ux, uy = math.cos(a), math.sin(a); zi = S - 0.0935; I = lambda r: (x + r * ux, y + r * uy)
    P.append(hl.tube("disposal", [(*I(0.070), zi - 0.004), (*I(0.104), zi + 0.002)], 0.0100, mat=blk, parent=root, n=14)); path = [(*I(0.090), zi), (*I(0.122), zi + 0.007), (x - 0.140, y - 0.050, zi + 0.030), (x - 0.215, y + 0.020, S - 0.030), (x - 0.300, y + 0.080, S - 0.034), (x - 0.365, y + 0.120, S - 0.120), (x - 0.384, y + 0.130, S - 0.240), (x - 0.400, y + 0.132, S - 0.310), (x - 0.436, y + 0.134, S - 0.352)]
    c = hl.catmull(path, 26); P.append(hl.tube("disposal", c, 0.0108, mat=ctx.mat("k_plastic_grey"), parent=root, n=10, scale=[1.0 if i < 14 else 1 + 0.07 * (i % 2) for i in range(len(c))]))
    d = (Vector(c[6]) - Vector(c[4])).normalized(); q = d.to_track_quat("Z", "Y").to_euler(); e = [math.degrees(v) for v in q]; P.append(hl.lathe("disposal", [(0.0110, -0.0045), (0.0120, -0.0045), (0.0122, -0.0035), (0.0122, 0.0035), (0.0120, 0.0045), (0.0110, 0.0045)], c[5], st, root, 20, rot=e)); u = q.to_matrix() @ Vector((0, -0.0150, 0)); P.append(hl.box("disposal", (0.0130, 0.0070, 0.0085), Vector(c[5]) + u, st, root, 0.0008, rot=e))
    # angle stops: flat escutcheon, stub, compression nut, body, oval handle; braided hoses with crimped ends to the faucet
    for s in (-1, 1):
        vx, vz = s * 0.055 - 0.105, 0.4300; W = lambda prof, mat=st, n=20: P.append(hl.lathe("valve", prof, (vx, WALL, vz), mat, root, n, rot=(90, 0, 0)))
        W([(0.0080, 0.0042), (0.0110, 0.0040), (0.0255, 0.0030), (0.0284, 0.0018), (0.0290, 0.0)], st, 28); W([(0.0079, 0.002), (0.0079, 0.030)], st, 14); P.append(hexnut("valve", 0.0205, 0.0120, (vx, WALL - 0.0250, vz), st, root, (90, 0, 0), 0.0079))
        W([(0, 0.0370), (0.0096, 0.0370), (0.0104, 0.0385), (0.0108, 0.0430), (0.0108, 0.0590), (0.0100, 0.0610), (0.0070, 0.0620), (0.0070, 0.0660), (0.0042, 0.0670), (0.0042, 0.0720), (0, 0.0720)])
        ov = [((0.0143 - 0.0011 * math.cos(6 * t)) * math.cos(t), (0.0090 - 0.0007 * math.cos(6 * t)) * math.sin(t)) for t in [2 * math.pi * i / 36 for i in range(36)]]; P.append(hl.extrude("valve", ov, 0.0085, (vx, WALL - 0.0705, vz), st, root, 0.0022, 2, plane="xz", rot=(0, 24 * s + 9, 0))); P.append(hl.lathe("valve", [(0, 0.0004), (0.0028, 0), (0.0034, -0.0008)], (vx, WALL - 0.0792, vz), st, root, 14, rot=(90, 0, 0)))
        cy2 = WALL - 0.0510; U = lambda prof, mat=st, n=14: P.append(hl.lathe("valve", prof, (vx, cy2, vz), mat, root, n)); U([(0.0070, 0.006), (0.0070, 0.0200)]); P.append(hexnut("valve", 0.0165, 0.0120, (vx, cy2, vz + 0.0175), st, root, (0, 0, 13 * s))); U([(0.0062, 0.0290), (0.0064, 0.0300), (0.0064, 0.0340), (0.0058, 0.0346), (0.0058, 0.0362), (0.0064, 0.0368), (0.0064, 0.0410), (0.0058, 0.0416), (0.0058, 0.0432), (0.0064, 0.0438), (0.0064, 0.0470), (0.0048, 0.0476)])
        P.append(hl.tube("hose", hl.catmull([(vx, cy2, vz + 0.046), (vx, cy2 - 0.001, vz + 0.110), (vx * 0.62 + s * 0.012, -0.082, 0.655), (s * 0.0125, -0.077, 0.770), (s * 0.0092, -0.075, 0.862)], 8), 0.0047746, mat=hose, parent=root, n=10))
    P.append(hl.tube("hose", hl.catmull([(0, -0.075, 0.862), (0.004, -0.077, 0.700), (0.010, -0.086, 0.500), (0.034, -0.094, 0.390), (0.072, -0.097, 0.392), (0.084, -0.097, 0.480), (0.050, -0.088, 0.640), (0.012, -0.079, 0.800), (0.004, -0.075, 0.862)], 7), 0.0057296, mat=hose, parent=root, n=10))
    P.append(hl.lathe("shank", [(0.0058, 0), (0.0150, 0.0002), (0.0165, 0.0018), (0.0168, 0.0060), (0.0168, 0.0330), (0.0160, 0.0372), (0.0140, 0.0388), (0.0058, 0.0390)], (0.0835, -0.0965, 0.452), ctx.mat("k_plastic_grey"), root, 24, rot=(3, 5, 0)))          # the weight that pulls the spray hose back
    P.append(hl.lathe("shank", [(0.0165, 0.838), (0.0165, 0.866), (0.0270, 0.8665), (0.0275, 0.8790), (0.0165, 0.8795)], (0, -0.075, 0), st, root, 24))
    # power: outlet on the back panel, plug, cord to the bottom of the disposal
    o = hl.empty("outlet", (-0.268, WALL, 0.455), root); sp.duplex(ctx, o); px2, pz = -0.268, 0.455 + 0.0168; y0 = WALL - sp.T
    P.append(hl.extrude("cord", hl.rounded_rect(0.0260, 0.0290, 0.0085, 4), 0.0200, (px2, y0 - 0.0014, pz), rb, root, 0.0028, 2, plane="xz")); P.append(hl.lathe("cord", [(0.0060, 0), (0.0060, 0.0020), (0.0052, 0.0030), (0.0058, 0.0050), (0.0050, 0.0062), (0.0055, 0.0082), (0.0047, 0.0095), (0.0050, 0.0115), (0.0040, 0.0130)], (px2, y0 - 0.0170, pz - 0.0140), rb, root, 12, rot=(148, 0, 0)))
    P.append(hl.tube("cord", hl.catmull([(px2, y0 - 0.0130, pz - 0.0080), (px2 + 0.002, y0 - 0.0270, pz - 0.0320), (px2 + 0.012, y0 - 0.045, 0.330), (px2 + 0.060, -0.110, 0.200), (px2 + 0.120, -0.200, 0.172), (x - 0.090, y + 0.075, 0.205), (x - 0.074, y + 0.040, 0.290), (x - 0.066, y + 0.030, S - 0.300)], 8), 0.0041, mat=rb, parent=root, n=8))
    hl.join(P, "plumbing"); ctx.col(root, (0.17, 0.17, 0.32), (x, y, S - 0.160)); ctx.col(root, (0.05, 0.14, 0.24), (px, y + 0.05, S - 0.26)); ctx.col(root, (0.05, 0.27, 0.05), (px, y + 0.24, za + 0.034)); ctx.col(root, (0.20, 0.10, 0.10), (-0.10, -0.05, 0.44))

@lean.tight(0.0003, 0.2, skip=("sink", "print", "label", "plumbing"))
@lean.tight(0.0010, 0.2, only=("plumbing",))          # stands behind two doors
def build(ctx, seed=0):
    root = ctx.root("sink_apron"); ctx.hs(root, {"behavior": "sink_basin", "id": "kitchen_sink", "name": "sink"}); body(ctx, root); drain(ctx, root); plumbing(ctx, root)
    for s in (-1, 1):          # painted fillers between the apron and the neighbouring fronts
        hl.box("filler", (0.0272, 0.020, 0.2588), (s * 0.43490, -0.610, 0.7500), ctx.mat("k_cab_white"), root, 0.0012, grain="z", seed=5 + s); hl.box("filler", (0.0100, 0.080, 0.2588), (s * 0.4262, -0.560, 0.7500), ctx.mat("k_cab_white"), root, 0.0006, grain="z")
    e = 0.0042; P = [(-0.404 - e, -0.632, 0.8800), (-0.404 - e, -0.154 + e, 0.8800), (0.404 + e, -0.154 + e, 0.8800), (0.404 + e, -0.632, 0.8800)]
    hl.sweep("bead", hl.fillet_path(P, 0.014, 5), [(-0.004, -0.0009), (0.0036, -0.0009), (0.0024, 0.0003), (0.0012, 0.0012), (-0.004, 0.0012)], mat=ctx.mat("surfaces_silicone"), parent=root)
    # floor: things stand on what is drawn (0.6525 around the dish, 0.6565 at the edge), so four boxes up to 0.652 around a square of 14 cm, in which the dish with its stopper lies deeper; then four walls
    zc, h = (ZT + ZB) / 2, ZT - ZB; zf, zd, (dx, dy), d = ZF - 0.0045, ZD - 0.002, DRAIN, 0.070
    ctx.col(root, (2 * d, 2 * d, zd - ZB), (dx, dy, (zd + ZB) / 2))
    for s in (-1, 1): ctx.col(root, (X - d, YB - YF, zf - ZB), (dx + s * (X + d) / 2, (YF + YB) / 2, (zf + ZB) / 2))
    ctx.col(root, (2 * d, dy - d - YF, zf - ZB), (dx, (YF + dy - d) / 2, (zf + ZB) / 2)); ctx.col(root, (2 * d, YB - dy - d, zf - ZB), (dx, (YB + dy + d) / 2, (zf + ZB) / 2))
    for s in (-1, 1): ctx.col(root, (X - IX + 0.003, YB - YF, h), (s * (X + IX - 0.003) / 2, (YF + YB) / 2, zc))
    ctx.col(root, (2 * X, IF - YF + 0.003, h), (0, (YF + IF + 0.003) / 2, zc)); ctx.col(root, (2 * X, YB - IB + 0.003, h), (0, (YB + IB - 0.003) / 2, zc))
    return root
