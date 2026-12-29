"""What stands on the shelf of a laundry, all Clearbrook, all opened. Origin: middle of the footprint, front -Y.
kind: jug (2.7 l detergent, blue drip below the cap) | softener (1.9 l, light blue) | stain (trigger spray) | pods (tub with a lid that lifts) | sheets (box of dryer sheets, torn open, one sheet looks out)."""
import sys, math, random, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Matrix
META = {"id": "detergent", "size": [0.175, 0.105, 0.285], "room": "f1_laundry"}

# seventeen pods as they fell into the tub: node cook/tools_b/laundry_mud_settle.mjs pods 4
PODS = ((0.02557, -0.00097, 0.01389, -0.9866, 0.0105, -0.0054, 0.1627), (-0.01902, -0.00991, 0.0135, 0.6667, -0.009, 0.0111, 0.7452), (-0.00675, 0.01689, 0.02235, 0.069, 0.0203, 0.3908, 0.9176), (0.03424, -0.00009, 0.03015, -0.3771, 0.0108, 0.0071, 0.9261), (0.01524, -0.0273, 0.02916, 0.3888, 0.1519, -0.5955, 0.6864), (-0.02036, 0.03716, 0.02636, -0.3269, 0.1074, 0.3835, 0.857), (0.02382, 0.04214, 0.02375, 0.6458, 0.3379, -0.5646, 0.3874), (0.01411, -0.04222, 0.04242, -0.4067, -0.4751, -0.4354, 0.6476), (0.00341, 0.04182, 0.05307, -0.3975, -0.2593, -0.3841, 0.792), (-0.02837, -0.00162, 0.03747, 0.1022, -0.044, -0.3414, 0.9333), (-0.02551, -0.0296, 0.03463, 0.5961, 0.1971, -0.3755, 0.6818), (-0.02258, 0.01411, 0.05902, 0.9835, -0.1611, 0.0425, 0.0699), (0.02103, 0.00961, 0.04758, 0.9177, -0.0944, 0.0316, 0.3846), (0.03766, -0.01436, 0.05467, 0.8864, 0.3236, 0.2536, 0.2127), (-0.0231, -0.03551, 0.054, -0.3421, -0.2472, -0.3443, 0.8386), (0.03479, 0.02169, 0.06265, -0.8239, 0.2544, 0.0457, 0.5044), (-0.02909, 0.02531, 0.07297, -0.867, 0.1587, 0.051, 0.4696))

def sides(ctx, front, back, sec, z0, k, parent, kb=1.0):
    """Front and back label around a body whose section stays the same between z0 and the top of the label."""
    at, L = lm.outline(sec); lift = 0.00035
    for cell, off, q in ((front, 0.0, k), (back, L / 2, k * kb)):
        w, h = (v * q for v in lm.ATLAS[cell]["size"])
        def fn(x, z, off=off): X, Y, nx, ny = at(x + off); return X + nx * lift, Y + ny * lift, z0 + z
        lm.bent(ctx, "label", cell, w, h, fn, parent, nx=22, ny=1)

def bottle(ctx, name, k, body, cap, front, back, drip, seed):
    """Blow-moulded jug with a grip on the right: one skin through rounded sections, the grip is a loop of the same plastic."""
    S = [(0.150, 0.080, 0.026, 0.0008, 0), (0.164, 0.094, 0.032, 0.0025, 0), (0.172, 0.102, 0.036, 0.0090, 0), (0.172, 0.102, 0.036, 0.1560, 0), (0.169, 0.101, 0.038, 0.1700, -0.001), (0.156, 0.097, 0.042, 0.1860, -0.006), (0.122, 0.086, 0.040, 0.2040, -0.018), (0.086, 0.070, 0.034, 0.2190, -0.030), (0.060, 0.056, 0.027, 0.2310, -0.037), (0.050, 0.050, 0.0245, 0.2400, -0.040), (0.046, 0.046, 0.0225, 0.2440, -0.040), (0.046, 0.046, 0.0225, 0.2560, -0.040)]
    o = rc.loft(ctx, name, [(w * k, d * k, r * k, z * k, cx * k, 0) for w, d, r, z, cx in S], body, None, cap0=True, cap1=True, segs=8)
    grip = hl.sweep(name, hl.fillet_path([(-0.012 * k, 0, 0.2120 * k), (0.030 * k, 0, 0.2340 * k), (0.074 * k, 0, 0.2130 * k), (0.068 * k, 0, 0.1500 * k)], 0.028 * k, 8), [(x * k, y * k) for x, y in hl.rounded_rect(0.030, 0.021, 0.0095, 4)], (0, 0, 0), ctx.mat(body), None, up=(0, 1, 0)); grip.name = name; o = ac.one([o, grip], name)
    cx = -0.040 * k; z = 0.2430 * k; n = 44; R = 0.0285 * k; h = 0.0470 * k
    c = hl.lathe("cap", [(R * 0.99, 0.0004), (R, 0.0014), (R * 0.985, h - 0.0060), (R * 0.95, h - 0.0016), (R * 0.90, h), (R * 0.80, h - 0.0008), (R * 0.72, h - 0.0050), (0, h - 0.0052)], (cx, 0, z), ctx.mat(cap), o, n)
    rib = [hl.box("cap_rib", (0.0012, 0.0012, h * 0.66), (cx + (R * 0.992) * math.cos(a), (R * 0.992) * math.sin(a), z + h * 0.42), ctx.mat(cap), None, 0, rot=(0, 0, math.degrees(a))) for a in (2 * math.pi * i / 30 for i in range(30))]; hl.join([c] + rib, "cap")
    hl.lathe("collar", [(0.0275 * k, 0), (0.0290 * k, 0.0012), (0.0288 * k, 0.0046 * k), (0.0240 * k, 0.0052 * k)], (cx, 0, z - 0.0052 * k), ctx.mat(body), o, 32)
    sides(ctx, front, back, [(x, y) for x, y in hl.rounded_rect(0.172 * k, 0.102 * k, 0.036 * k, 8)], 0.0150 * k, 0.88 if k > 0.95 else 0.92, o)
    if drip:                                # one drop that ran down from the cap
        rows = [(-0.0250, 0.2400), (-0.0280, 0.2310), (-0.0360, 0.2190), (-0.0440, 0.2040), (-0.0486, 0.1860), (-0.0509, 0.1740)]; L = [0]
        for a, b in zip(rows, rows[1:]): L.append(L[-1] + math.dist(a, b))
        def fn(x, z):
            s = L[-1] * (1 - z / 0.034); i = next(j for j in range(len(rows) - 1) if L[j + 1] >= s - 1e-9); q = (s - L[i]) / (L[i + 1] - L[i]); y, zz = (rows[i][j] + (rows[i + 1][j] - rows[i][j]) * q for j in (0, 1)); return ((-0.033 + 0.0 * z + x) * k, (y - 0.0007) * k, zz * k)
        lm.bent(ctx, "drip", "drip_blue", 0.009, 0.034, fn, o, nx=2, ny=10)
    return o

def trigger(ctx, o, z):
    w, g = "k_plastic_white", "laundry_mud_hdpe_teal"
    P = [hl.lathe("head", [(0.0150, 0), (0.0156, 0.0010), (0.0156, 0.0170), (0.0140, 0.0190), (0.0100, 0.0200), (0.0095, 0.0300)], (0, 0, z), ctx.mat(w), None, 28)]
    P += [hl.box("head", (0.0010, 0.0010, 0.0150), (0.0156 * math.cos(a), 0.0156 * math.sin(a), z + 0.0090), ctx.mat(w), None, 0, rot=(0, 0, math.degrees(a))) for a in (2 * math.pi * i / 24 for i in range(24))]
    P.append(ac.skin(ctx, "head", [ac.along_y(ac.rr(b, h, r, y, 0, zc)) for y, b, h, r, zc in ((-0.0520, 0.0170, 0.0180, 0.004, z + 0.0480), (-0.0500, 0.0195, 0.0205, 0.005, z + 0.0480), (-0.0200, 0.0200, 0.0230, 0.006, z + 0.0470), (0.0120, 0.0210, 0.0310, 0.008, z + 0.0440), (0.0300, 0.0200, 0.0260, 0.009, z + 0.0450), (0.0360, 0.0120, 0.0140, 0.006, z + 0.0470))], w))
    P.append(hl.cyl("head", 0.0080, 0.0080, (0, -0.0515, z + 0.0480), ctx.mat(g), None, 0.001, 8, axis="y")); P.append(hl.cyl("head", 0.0012, 0.0004, (0, -0.0594, z + 0.0480), ctx.mat("laundry_mud_void"), None, 0, 10, axis="y")); ac.one(P, "head", o)
    t = hl.sweep("trigger", hl.fillet_path([(0, -0.0180, z + 0.0370), (0, -0.0330, z + 0.0220), (0, -0.0290, z - 0.0040), (0, -0.0400, z - 0.0180)], 0.018, 6), hl.rounded_rect(0.0150, 0.0050, 0.0020, 2), (0, 0, 0), ctx.mat(g), o, up=(0, -1, 0)); return t

def build(ctx, seed=0, kind="jug"):
    r = random.Random(seed)
    if kind in ("jug", "softener"):
        j = kind == "jug"; o = bottle(ctx, kind, 1.0 if j else 0.80, "laundry_mud_hdpe" if j else "laundry_mud_hdpe_blue", "laundry_mud_hdpe_teal" if j else "laundry_mud_iron_blue", "jug_front" if j else "soft_front", "jug_back" if j else "soft_back", j, seed)
        kc.prop(ctx, o, 2.1 if j else 1.1, "plastic", "detergent" if j else "fabric softener", part=kind)
    elif kind == "stain":
        S = [(0.058, 0.034, 0.014, 0.0006), (0.066, 0.042, 0.018, 0.0030), (0.070, 0.046, 0.021, 0.0100), (0.070, 0.046, 0.021, 0.1180), (0.066, 0.045, 0.021, 0.1320), (0.048, 0.038, 0.018, 0.1480), (0.030, 0.030, 0.0148, 0.1570), (0.027, 0.027, 0.0133, 0.1600), (0.027, 0.027, 0.0133, 0.1720)]
        o = rc.loft(ctx, "stain", S, "laundry_mud_hdpe", None, cap0=True, segs=7); sides(ctx, "stain_front", "stain_back", hl.rounded_rect(0.070, 0.046, 0.021, 7), 0.0160, 0.98, o); trigger(ctx, o, 0.1605); ctx.fx("nozzle", {"fx": "nozzle"}, (0, -0.0600, 0.2085), o); kc.prop(ctx, o, 0.45, "plastic", "stain remover", part="stain", behavior="sprayer", jet="trigger", grip={"rot": [0, 0, 180], "upright": True})          # nozzle to the front, in the hand away from it
    elif kind == "pods":
        R = 0.0637; o = ac.one([hl.lathe("pods", [(0, 0.0010), (0.0540, 0.0010), (0.0580, 0), (0.0615, 0.0012), (0.0635, 0.0050), (R, 0.0080), (R, 0.1050), (0.0625, 0.1080), (0.0625, 0.1200), (0.0605, 0.1200), (0.0605, 0.0060), (0, 0.0060)], (0, 0, 0), ctx.mat("laundry_mud_hdpe"), None, 64)], "pods")
        lm.bent(ctx, "label", "pods", 0.400, 0.092, lambda x, z: ((R + 0.0003) * math.sin(x / R * 0.9995), -(R + 0.0003) * math.cos(x / R * 0.9995), 0.0095 + z), o, nx=64, ny=1)
        for i, at in enumerate(PODS): hl.cushion("pod", (0.0370, 0.0370, 0.0200), (0, 0, 0), ctx.mat("laundry_mud_hdpe" if i % 3 else "laundry_mud_cap_blue"), o, 0.5, 0, 8, 0.0004, i).data.transform(lm.posed(*at))      # what is left in it
        l = hl.lathe("lid", [(0, 0.0165), (0.0560, 0.0165), (0.0625, 0.0155), (0.0660, 0.0125), (0.0664, 0.0010), (0.0658, 0), (0.0644, 0), (0.0644, 0.0120), (0.0600, 0.0138), (0, 0.0138)], (0, 0.0650, 0.1085), ctx.mat("laundry_mud_hdpe_teal"), o, 64); l.data.transform(Matrix.Translation((0, -0.0650, 0)))
        hl.box("lid_tab", (0.0260, 0.0070, 0.0030), (0, -0.1340, 0.0030), ctx.mat("laundry_mud_hdpe_teal"), l, 0.0012); ctx.col(l, (0.128, 0.128, 0.016), (0, -0.065, 0.008)); ctx.hs(l, {"joint": "hinge", "axis": "-x", "min": 0, "max": 105, "name": "lid", "feel": "lid"})
        kc.col_vessel(ctx, o, 0.0637, 0.118); ctx.col(o, (0.10, 0.10, 0.045), (0, 0, 0.028)); kc.prop(ctx, o, 0.75, "plastic", "detergent pods", "compound", part="pods")
    else:
        w, d, h = 0.110, 0.060, 0.160; b = "laundry_mud_label"; o = ac.one([hl.box("sheets", (w, d, h), (0, 0, h / 2), ctx.mat("paper_white"), None, 0.0008)], "sheets")
        lm.prints(ctx, "label", [("sheets_front", 0, 0, 0)], o, (0, -d / 2 - 0.0002, h / 2)); lm.prints(ctx, "label", [("sheets_front", 0, 0, 0)], o, (0, d / 2 + 0.0002, h / 2), (0, 0, 180))
        for s in (-1, 1): lm.prints(ctx, "label", [("sheets_side", 0, 0, 0)], o, (s * (w / 2 + 0.0002), 0, h / 2), (0, 0, 90 * s))
        lm.prints(ctx, "label", [("sheets_top", 0, 0, 0)], o, (0, 0, h + 0.0002), (-90, 0, 0)); rc.slots(ctx, "opening", [(0, 0, h + 0.0004, 0.070, 0.016, 0.0003)], o)
        hl.grid("sheet", 0.060, 0.050, 14, 10, lambda u, v: ((u - 0.5) * 0.062 * (1 - 0.35 * v), 0.0060 * math.sin(u * 9 + 1.3) * v + 0.012 * v * v, h - 0.004 + 0.044 * v * (1 - 0.18 * math.cos(u * 6.2))), mat=ctx.mat("cotton_white"), parent=o, thickness=0.0006); kc.prop(ctx, o, 0.22, "cardboard", "dryer sheets", "box", part="sheets")
    return o
