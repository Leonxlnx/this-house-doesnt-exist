"""Deep undermount laundry sink, brushed steel, 0.70 x 0.42 inside, 0.27 deep, with a basket strainer (lifts to let the water out), trap, two stop valves and hoses in the cabinet below.
Origin as laundry/counter: wall plane at the middle of the sink on the floor, front -Y. Rim at z 0.8798, under the stone."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Matrix
META = {"id": "sink_utility", "size": [0.76, 0.48, 0.60], "room": "f1_laundry"}
SX, SY, CY, ZT, ZF = 0.700, 0.420, -0.345, 0.8798, 0.6100      # inner size at the rim, middle, rim, floor at its edge
DZ = 0.0100                                                    # fall of the floor towards the drain
T = 0.0012

def rings(d, zlow):
    """Wall from the rim down, rounded into the floor; d = offset outwards (0 inside, T outside)."""
    R = [(SX + 2 * d, SY + 2 * d, 0.020 + d, ZT), (SX - 0.004 + 2 * d, SY - 0.004 + 2 * d, 0.020 + d, ZF + 0.034)]
    for k in range(1, 6): a = math.radians(18 * k); q = 0.030; R.append((SX - 0.006 - 2 * q * (1 - math.cos(a)) + 2 * d, SY - 0.006 - 2 * q * (1 - math.cos(a)) + 2 * d, 0.020 + q * (1 - math.cos(a)) * 0.6 + d, ZF + 0.034 - 0.034 * math.sin(a) - d * math.sin(a)))
    for f, z in ((0.66, 0.45), (0.36, 0.85)): R.append((SX * f, SY * f, min(SX, SY) * f * (0.18 if f > 0.5 else 0.42), ZF - DZ * z - d))
    R.append((0.112, 0.112, 0.056, ZF - DZ - d)); return [(w, h, r, z, 0, CY) for w, h, r, z in R]

def build(ctx, seed=0):
    root = ctx.root("sink_utility"); st = "laundry_mud_drum_plain"
    lm.flip(rc.loft(ctx, "bowl", rings(0, 0)[::-1], st, root, face="up", cap0=False, cap1=False, segs=6, grain="x"))
    rc.loft(ctx, "bowl_out", rings(T, 0)[::-1], "k_zinc", root, face="up", cap0=False, cap1=False, segs=6)
    rc.loft(ctx, "flange", [(SX, SY, 0.020, ZT - 0.0004, 0, CY), (SX + 0.052, SY + 0.052, 0.034, ZT - 0.0004, 0, CY), (SX + 0.052, SY + 0.052, 0.034, ZT - 0.0018, 0, CY), (SX + 2 * T, SY + 2 * T, 0.021, ZT - 0.0018, 0, CY)][::-1], st, root, cap0=False, cap1=False, segs=6)
    z = ZF - DZ; ch = ctx.mat("k_steel")
    # strainer body: flange on the floor, cup below it
    d = hl.lathe("drain", [(0.0575, 0.0002), (0.0570, 0.0016), (0.0545, 0.0024), (0.0480, 0.0018), (0.0430, -0.0030), (0.0420, -0.0120), (0.0405, -0.0400), (0.0200, -0.0440), (0.0195, -0.0600), (0.0225, -0.0600), (0.0235, -0.0470), (0.0450, -0.0440), (0.0470, -0.0090), (0.0560, -0.0040), (0.0575, 0.0002)], (0, CY, z), ch, root, 48); ctx.hs(d, {"part": "drain"})
    # basket that is also the stopper
    b = [hl.lathe("stopper", [(0.0405, 0.0010), (0.0412, 0.0018), (0.0398, 0.0024), (0.0385, 0.0010), (0.0370, -0.0180), (0.0340, -0.0215), (0.0120, -0.0225), (0.0090, -0.0190), (0, -0.0190), (0, -0.0200), (0.0085, -0.0200), (0.0110, -0.0237), (0.0345, -0.0227), (0.0380, -0.0188), (0.0395, 0.0004), (0.0405, 0.0010)], (0, 0, 0), ch, None, 40),
         hl.lathe("stopper", [(0.0016, -0.0190), (0.0016, 0.0020), (0.0060, 0.0040), (0.0105, 0.0065), (0.0110, 0.0085), (0.0095, 0.0100), (0, 0.0105)], (0, 0, 0), ch, None, 24)]
    b.append(rc.slots(ctx, "stopper", [(0.0235 * math.cos(k * math.pi / 5) * f, 0.0235 * math.sin(k * math.pi / 5) * f, -0.02195, 0.0042, 0.0042, 0.0004) for k in range(10) for f in (0.70, 1.15)], None))
    s = ac.one(b, "stopper", root); s.location = (0, CY, z - 0.0010); ctx.hs(s, {"part": "stopper", "joint": "slide", "axis": "z", "min": 0, "max": 0.014, "name": "sink strainer", "feel": "lid"}); ctx.col(s, (0.078, 0.078, 0.006), (0, 0, 0)); ctx.col(s, (0.020, 0.020, 0.010), (0, 0, 0.007))
    ctx.fx("basin", {"part": "basin", "fx": "basin", "shape": [SX - 0.012, SY - 0.012], "max": 0.20, "offset": [0, 0], "basin": {"type": "rect", "size": [SX - 0.005, SY - 0.005], "depth": round(ZT - z - 0.003, 3), "corner": 0.030, "taper": 0.985, "center": [0, 0]}}, (0, CY, z + 0.0020), root)
    # cream rubber pad under the bowl, trap in white plastic, valves
    pv, w = ctx.mat("laundry_mud_hdpe"), ctx.mat("k_plastic_white"); hl.box("pad", (0.24, 0.16, 0.006), (0.19, CY, ZF - DZ - 0.0050), ctx.mat("k_gasket"), root, 0.002)
    P = [hl.tube("trap", [(0, CY, z - 0.055), (0, CY, z - 0.185), (0, CY + 0.085, z - 0.185), (0, CY + 0.085, z - 0.115), (0, -0.030, z - 0.110)], 0.0200, mat=pv, n=20, fillet=0.036)]
    for y, zz, ax in ((CY, z - 0.062, 0), (CY, z - 0.135, 0), (CY + 0.085, z - 0.130, 0)): P.append(hl.lathe("trap", [(0.0205, 0), (0.0285, 0.0010), (0.0290, 0.0040), (0.0290, 0.0190), (0.0275, 0.0220), (0.0205, 0.0230)], (0, y, zz - 0.0115), pv, None, 12))
    P.append(hl.lathe("trap", [(0.0205, 0.0000), (0.0480, 0.0010), (0.0490, 0.0040), (0.0400, 0.0090), (0.0205, 0.0110)], (0, -0.0236, z - 0.110), ch, None, 28, axis="y")); ac.one(P, "trap", root)
    for s_, c in ((-1, "k_silicone_red"), (1, "ceramic_glaze_blue")):
        x = s_ * 0.1016; zz = 0.430; V = [hl.lathe("valve", [(0.0270, 0), (0.0270, 0.0020), (0.0100, 0.0060), (0.0095, 0.0300), (0, 0.0300)], (x, -0.0236, zz), ch, None, 20, axis="y"), hl.cyl("valve", 0.0110, 0.034, (x, -0.058, zz - 0.014), ch, None, 0.0014, 18), hl.lathe("valve", [(0.0050, 0), (0.0050, 0.010), (0.0160, 0.0110), (0.0170, 0.0160), (0.0150, 0.0190), (0, 0.0190)], (x, -0.066, zz - 0.002), ctx.mat(c), None, 16, axis="y"),
             hl.tube("valve", [(x, -0.058, zz + 0.018), (x, -0.058, zz + 0.10), (x + s_ * 0.030, -0.085, zz + 0.23), (x, -0.072, zz + 0.36), (x, -0.072, 0.905)], 0.0055, mat=ctx.mat("range_steel_soft"), n=10, fillet=0.05)]
        ac.one(V, "valve", root)
    # colliders: floor, four walls
    h = ZT - z; zc = (ZT + z) / 2; ctx.col(root, (SX, SY, 0.012), (0, CY, z - 0.006))
    for s_ in (-1, 1): ctx.col(root, (0.012, SY + 0.024, h), (s_ * (SX / 2 + 0.004), CY, zc)); ctx.col(root, (SX, 0.012, h), (0, CY + s_ * (SY / 2 + 0.004), zc))
    ctx.hs(root, {"behavior": "sink_basin", "id": "laundry_sink", "name": "sink", "mat": "metal"}); return root
