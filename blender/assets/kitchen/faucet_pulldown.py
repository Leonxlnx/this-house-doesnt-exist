"""Pull-down gooseneck kitchen faucet in satin brass: turning spout, side lever (lift = flow, turn = temperature), spray head with two pads for stream and spray.
Origin: on the deck, middle of the base, spout towards -Y, lever on the right (+X). Height 0.426, reach 0.225, outlet 0.177 above the deck."""
import sys, math, hl
from mathutils import Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "faucet_pulldown", "size": [0.09, 0.27, 0.426], "room": "f1_kitchen"}
REACH, TOP, DOCK, VZ = 0.225, 0.300, 0.2860, 0.0760; TUBE, BODY = 0.0133, 0.0200

@lean.on
def build(ctx, seed=0, mat="k_brass"):
    root = ctx.root("faucet_pulldown"); ctx.hs(root, {"behavior": "faucet", "kind": "kitchen", "id": "kitchen_faucet", "name": "faucet"}); m, blk = ctx.mat(mat), ctx.mat("k_rubber_black")
    # fixed body: gasket, thin flange, straight column of 40 mm with a flat top, valve branch
    hl.lathe("gasket", [(0, 0), (0.0252, 0), (0.0252, 0.0008), (0.0240, 0.0010)], (0, 0, 0), blk, root, 48)
    b = hl.lathe("body", [(0.0240, 0.0009), (0.0256, 0.0011), (0.0260, 0.0016), (0.0260, 0.0036), (0.0256, 0.0043), (0.0246, 0.0046), (0.0206, 0.0047), (BODY + 0.0001, 0.0051), (BODY, 0.0058), (BODY, 0.0600), (BODY, 0.1174), (BODY - 0.0004, 0.1184), (BODY - 0.0014, 0.1188), (TUBE + 0.0006, 0.1188), (TUBE + 0.0004, 0.1185), (TUBE + 0.0004, 0.1130)], mat=m, parent=root, n=64)
    v = hl.lathe("branch", [(0.0186, 0.0060), (0.0168, 0.0178), (0.0166, 0.0200), (0.0166, 0.0352), (0.0163, 0.0359), (0.0154, 0.0362), (0.0148, 0.0362), (0.0148, 0.0374)], (0, 0, VZ), m, root, 56, axis="x"); hl.join([b, v], "body")
    # the cartridge cap turns for the temperature, the lever on it lifts for the flow
    t = hl.lathe("lever_temp", [(0.0148, 0.0001), (0.0158, 0.0002), (0.0165, 0.0006), (0.0166, 0.0014), (0.0166, 0.0186), (0.0162, 0.0200), (0.0152, 0.0208), (0.0120, 0.0212), (0, 0.0214)], (0.0370, 0, VZ), m, root, 56, axis="x")
    ctx.hs(t, {"part": "lever_temp", "joint": "rotary", "axis": "x", "min": -45, "max": 45, "name": "water temperature", "feel": "faucet_lever"}); ctx.col(t, (0.022, 0.032, 0.032), (0.011, 0, 0))
    hl.join([hl.cyl("set_screw", 0.0015, 0.0006, (0.0110, 0, -0.0169), blk, t, 0, 14), hl.lathe("set_screw", [(0.0015, 0.0), (0.0021, 0.0), (0.0023, 0.0004)], (0.0110, 0, -0.0168), m, t, 14)], "set_screw")          # 3 mm socket under the hub
    for s, c in ((-1, "surfaces_hot"), (1, "surfaces_cold")): hl.cyl("mark", 0.0008, 0.0003, (0.0262, -0.0166 * math.cos(0.17 * s + 0.35), VZ + 0.0166 * math.sin(0.17 * s + 0.35)), ctx.mat(c), root, 0, 12, rot=(math.degrees(0.17 * s + 0.35) * -1 + 0, 0, 0), axis="y")
    r = hl.lathe("lever", [(0.0066, 0.0148), (0.0066, 0.0172), (0.0061, 0.0180), (0.0049, 0.0184), (0.0043, 0.0192), (0.0041, 0.0300), (0.0047, 0.0920), (0.0049, 0.0990), (0.0047, 0.1010), (0.0038, 0.1024), (0.0022, 0.1031), (0, 0.1033)], (0.0110, 0, 0), m, t, 28)
    ctx.hs(r, {"part": "lever", "joint": "rotary", "axis": "y", "min": 0, "max": 28, "name": "faucet", "feel": "faucet_lever"}); ctx.col(r, (0.014, 0.014, 0.085), (0, 0, 0.061))
    # turning spout: one straight tube of 26.6 mm that goes into the body, a dark hairline around it
    z0 = 0.1190; R = REACH / 2; hl.lathe("seam", [(TUBE - 0.0002, 0.1180), (TUBE + 0.0005, 0.1181)], (0, 0, 0), blk, root, 40)
    P = [(0, 0, -0.0080), (0, 0, 0.0040), (0, 0, 0.090), (0, 0, TOP - z0 - 0.02)] + [(0, -R + R * math.cos(a), TOP - z0 + R * math.sin(a)) for a in [math.pi * i / 32 for i in range(33)]]
    s = hl.tube("spout", P, TUBE, (0, 0, z0), m, root, n=40)
    d = hl.lathe("spout", [(0.0118, 0.0012), (0.0141, 0.0013), (0.0146, 0.0019), (0.0147, 0.0030), (0.0147, 0.0168), (0.0144, 0.0180), (0.0136, 0.0184), (TUBE, 0.0186)], (0, -REACH, DOCK - z0 - 0.0002), m, s, 48)
    sc.aged(ctx, hl.join([s, d], "spout")); ctx.hs(s, {"part": "spout", "joint": "rotary", "axis": "z", "min": -70, "max": 70, "name": "spout", "feel": "knob"})
    # spray head, docks in the end of the spout with a 1 mm seam (pulled out it hangs on a braided hose)
    h = hl.lathe("spray_head", [(0.0160, -0.1052), (0.0164, -0.1080), (0.0170, -0.1088), (0.0180, -0.1084), (0.0186, -0.1066), (0.0187, -0.0980), (0.0184, -0.0780), (0.0171, -0.0480), (0.0156, -0.0220), (0.0150, -0.0060), (0.0148, -0.0010), (0.0140, 0.0000), (0.0118, 0.0002)], (0, -REACH, DOCK - z0), m, s, 64)
    ctx.hs(h, {"part": "spray_head", "name": "spray head", "pull": 0.38, "hose": {"r": 0.0065, "mat": "surfaces_braid"}}); hl.lathe("dock", [(0.0118, -0.0004), (0.0118, 0.0020)], (0, -REACH, DOCK - z0), blk, s, 28)
    # spray face: grey disc 2.4 mm inside the rim, 38 rubber nozzles in two rings, the aerator in the middle
    nz = ctx.mat("surfaces_nozzle"); N = [hl.lathe("nozzles", [(0, -0.1062), (0.0162, -0.1062), (0.0162, -0.1050)], mat=ctx.mat("surfaces_sprayface"), parent=h, n=48)]
    for n, q, o in ((23, 0.0141, 0.0), (15, 0.0112, 0.2)):
        for i in range(n): a = 2 * math.pi * (i + o) / n; N.append(hl.cyl("nozzles", 0.00080, 0.0016, (q * math.cos(a), q * math.sin(a), -0.1077), nz, h, 0, 8, r2=0.00125))
    N.append(hl.lathe("nozzles", [(0, -0.1064), (0.0076, -0.1064), (0.0078, -0.1078), (0.0084, -0.1082), (0.0091, -0.1078), (0.0091, -0.1060)], mat=ctx.mat("k_steel"), parent=h, n=36)); hl.join(N, "nozzles")
    # two raised pads that follow the head: stream above, spray below, both on one rocker
    def pad(z1, z2):
        rad = lambda z: 0.0156 + (0.0187 - 0.0156) * min(1, max(0, (-z - 0.022) / 0.072)); w = 0.0063; e = 0.0011; K = 8; rows = []
        for z, i in ((z1, 0.0), (z1, 0.55), (z1 + e, 1.0), ((z1 + z2) / 2, 1.0), (z2 - e, 1.0), (z2, 0.55), (z2, 0.0)):
            row = []
            for j in range(-K - 2, K + 3):
                f = max(-1.0, min(1.0, j / K)); x = f * (w - (0 if i == 0 else 0.0007 * (i > 0.6))); lift = 0.0014 * i * (1.0 if abs(j) <= K - 1 else 0.62 if abs(j) == K else 0.0) - 0.0006 * (i == 0 or abs(j) == K + 2); row.append((x, -math.sqrt(max(1e-9, rad(z) ** 2 - x * x)) - lift, z))
            rows.append(row)
        return sc.skin("btn_spray", rows, blk, h, closed=False, angle=math.radians(60))
    p1, p2 = pad(-0.0530, -0.0375), pad(-0.0690, -0.0535); pr = ctx.mat("k_print_white"); I = []; yp = lambda z: -(0.0156 + 0.0031 * min(1, max(0, (-z - 0.022) / 0.072)) + 0.00142)
    I.append(hl.box("print", (0.0007, 0.0002, 0.0046), (0, yp(-0.0455), -0.0455), pr, h, 0, rot=(-2.5, 0, 0)))
    for a in (-26, 0, 26): I.append(hl.box("print", (0.0006, 0.0002, 0.0044), (0.0022 * math.sin(math.radians(a)), yp(-0.0612) - 0.00004, -0.0612 - 0.0004 * (1 - math.cos(math.radians(a)))), pr, h, 0, rot=(-2.5, -a, 0)))
    b = hl.join([p1, p2] + I, "btn_spray"); b.data.transform(Matrix.Translation((0, 0.0172, 0.0532))); b.location = (0, -0.0172, -0.0532)
    ctx.hs(b, {"part": "btn_spray", "joint": "press", "axis": "y", "depth": 0.0010, "name": "spray", "feel": "button"})
    ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0078}, (0, 0, -0.1088), h)
    ctx.col(h, (0.034, 0.034, 0.106), (0, 0, -0.053)); ctx.col(root, (0.042, 0.042, 0.118), (0, 0, 0.059)); ctx.col(s, (0.030, 0.030, 0.20), (0, 0, 0.10)); ctx.col(s, (0.027, REACH, 0.030), (0, -REACH / 2, TOP - z0 + R - 0.002))
    return root
