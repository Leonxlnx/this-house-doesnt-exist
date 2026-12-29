"""Floor-standing tub filler: 34 mm column on a stepped floor flange, bridge body with two cross handles, one slim 27 mm spout, hand shower in a cradle with a metal hose.
Origin: floor, middle of the flange, spout towards -Y. 0.914 high, water leaves at (0, -0.250, 0.778). Hot on the left for whoever looks at it from the tub.
Behaviour: faucet, kind tub (parts handle_hot, handle_cold, outlet); diverter (0 = spout, 90 = hand shower), hand_shower and hand_outlet for beh_house."""
import os, sys, math, hl
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc, faucet_bath as fb
from bath_fixtures_common import sc
META = {"id": "tub_filler", "size": [0.26, 0.31, 0.914], "room": "f2_primary_bath"}
PI, RAD = math.pi, math.radians

def build(ctx, seed=0, mat="k_brass", id="tub_primary_filler"):
    root = ctx.root("tub_filler"); ctx.hs(root, {"behavior": "faucet", "kind": "tub", "name": "tub filler", "id": id}); m = ctx.mat(mat); old = lambda o: sc.aged(ctx, o); hose = ctx.mat("bath_fixtures_hose_brass"); Z, rc, rs = 0.6350, 0.0170, 0.0135
    hl.lathe("gasket", [(0, 0), (0.0590, 0), (0.0600, 0.0002), (0.0600, 0.0010), (0.0585, 0.0012)], mat=ctx.mat("bath_fixtures_gasket"), parent=root, n=72)
    P = [bc.turned("column", [(0.0592, 0.0011), (0.0604, 0.0014), (0.0608, 0.0024), (0.0608, 0.0064), (0.0604, 0.0075), (0.0594, 0.0082), (0.0560, 0.0088), (0.0480, 0.0096), (0.0390, 0.0112), (0.0310, 0.0150), (0.0272, 0.0205), (0.0262, 0.0260)], mat=m, parent=root, n=80),
         hl.lathe("column", [(0.0262, 0.0260), (0.0262, 0.0400), (0.0254, 0.0414), (0.0196, 0.0424), (0.0176, 0.0440), (rc, 0.0500), (rc, 0.3000), (rc, Z - 0.0500), (0.0182, Z - 0.0460), (0.0222, Z - 0.0445), (0.0234, Z - 0.0420), (0.0234, Z - 0.0360), (0.0222, Z - 0.0335), (0.0192, Z - 0.0320), (0.0192, Z)], mat=m, parent=root, n=64)]
    for a in (62, -118): P.append(bc.set_screw(ctx, "column", (0.0261 * math.cos(RAD(a)), 0.0261 * math.sin(RAD(a)), 0.0335), root, (0, 90, a), 0.0019))
    # bridge: thick in the middle, two collars, valve seats at both ends
    prof = [(0.0, 0.0225), (0.0200, 0.0225), (0.0235, 0.0214), (0.0258, 0.0176), (0.0480, 0.0160), (0.0500, 0.0176), (0.0515, 0.0192), (0.0530, 0.0198), (0.0640, 0.0198), (0.0655, 0.0192), (0.0665, 0.0166), (0.0675, 0.0140), (0.0760, 0.0140), (0.0765, 0.0112), (0.0775, 0.0110)]
    P.append(hl.lathe("column", [(r, -x) for x, r in prof[:0:-1]] + [(r, x) for x, r in prof], (0, 0, Z), m, root, 56, axis="x")); P.append(hl.sphere("column", 0.0268, (0, 0, Z), m, root, 48, (1.0, 1.0, 1.0)))
    P.append(hl.lathe("column", [(0.0190, 0), (0.0190, 0.0300), (0.0206, 0.0315), (0.0220, 0.0330), (0.0220, 0.0400), (0.0206, 0.0425), (0.0166, 0.0440), (0.0146, 0.0465), (rs + 0.0001, 0.0520)], (0, 0, Z), m, root, 56)); hot = old(hl.join(P, "column")); ctx.hs(hot, {"part": "body"})
    # spout: up, a bend of 100 mm radius, 50 mm level, the same bend down
    L, R, top = 0.2500, 0.1000, 0.9000; A = [(0, 0, Z + 0.050), (0, 0, Z + 0.10), (0, 0, top - R)] + [(0, -R + R * math.cos(a), top - R + R * math.sin(a)) for a in [PI * 0.5 * i / 20 for i in range(1, 21)]]
    A += [(0, -(L - R) - R * math.sin(a), top - R + R * math.cos(a)) for a in [PI * 0.5 * i / 20 for i in range(0, 21)]] + [(0, -L, top - R - 0.0140)]; zt = A[-1][2]
    t = hl.sweep("spout", A, hl.circle(rs, 36), (0, 0, 0), m, root); c = hl.lathe("spout", [(rs, 0.0170), (0.0146, 0.0165), (0.0152, 0.0152), (0.0152, 0.0026), (0.0147, 0.0010), (0.0134, 0.0002), (0.0124, 0.0004)], (0, -L, zt - 0.0050), m, root, 48)
    s = old(hl.join([t, c], "spout")); ctx.hs(s, {"part": "spout"}); fb.aerator(ctx, (0, -L, zt - 0.0076), m, root, 0.0112); ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0100}, (0, -L, zt - 0.0082), root)
    for sx, part, ax, label in ((-1, "handle_hot", "x", "hot water"), (1, "handle_cold", "-x", "cold water")):
        tw = -9 if sx < 0 else 5; h = old(bc.cross_handle(part, m, tw, 0.0325, 0.0044)); h.parent = root; h.location = (sx * 0.0774, 0, Z); hl.cyl("seam", 0.0118, 0.0010, (sx * 0.0774 - (0.0010 if sx > 0 else 0), 0, Z), ctx.mat("bath_fixtures_shadow"), root, 0, 32, axis="x")
        h.data.transform(Matrix.Rotation(RAD(90 * sx), 4, "Y")); ctx.hs(h, {"part": part, "joint": "rotary", "axis": ax, "min": 0, "max": 180, "name": label, "feel": "faucet_lever"}); ctx.col(h, (0.024, 0.052, 0.052), (sx * 0.011, 0, 0), rot=(45, 0, 0))
        hl.lathe("mark", [(0.0022, 0), (0.0022, 0.00015), (0, 0.0002)], (sx * 0.0230, 0, 0), ctx.mat("bath_fixtures_mark_" + ("red" if sx < 0 else "blue")), h, 20, axis="x").data.transform(Matrix.Rotation(0 if sx > 0 else PI, 4, "Z"))
    # diverter: small lever on the front of the body
    d = hl.lathe("diverter", [(0.0100, -0.0040), (0.0115, 0.0), (0.0118, 0.0010), (0.0118, 0.0100), (0.0110, 0.0118), (0.0080, 0.0128), (0, 0.0132)], (0, -0.0250, Z), m, root, 40, axis="y"); pts = [(0, -0.0060, 0.0090 + 0.0270 * i / 8) for i in range(9)]; rr = [0.0042 - 0.0010 * math.sin(i / 8 * PI) for i in range(8)] + [0.0030]
    d = old(hl.join([d, hl.sweep("diverter", pts + [(0, -0.0060, 0.0372)], hl.circle(1.0, 18), (0, 0, 0), m, d, scale=rr + [0.0012])], "diverter")); ctx.hs(d, {"part": "diverter", "joint": "rotary", "axis": "y", "min": 0, "max": 90, "name": "spout or hand shower", "feel": "faucet_lever"}); ctx.col(d, (0.022, 0.014, 0.050), (0, -0.007, 0.014))
    # cradle on the riser, far enough out that the hose passes the cold handle, and the hand shower in it, handle down
    X, YC, ZC = 0.1160, -0.0120, 0.7700; P = [hl.lathe("cradle", [(rs + 0.0001, -0.0085), (0.0168, -0.0078), (0.0176, -0.0060), (0.0176, 0.0060), (0.0168, 0.0078), (rs + 0.0001, 0.0085)], (0, 0, ZC), m, root, 40), hl.tube("cradle", [(0.014, 0, ZC), (0.050, -0.001, ZC), (X - 0.0145, YC, ZC)], 0.0056, mat=m, parent=root, n=18, fillet=0.03), bc.set_screw(ctx, "cradle", (0, 0.0175, ZC), root, (-90, 0, 0), 0.0016)]
    ring = [(X + 0.0158 * math.cos(a), YC + 0.0158 * math.sin(a), ZC) for a in [RAD(-62 + 304 * i / 24) for i in range(25)]]; P.append(hl.sweep("cradle", ring, hl.circle(0.0042, 14, 0.0080), (0, 0, 0), m, root)); old(hl.join(P, "cradle"))
    H = [hl.lathe("hand_shower", [(0.0068, -0.0900), (0.0098, -0.0890), (0.0104, -0.0870), (0.0104, -0.0760), (0.0092, -0.0745), (0.0092, -0.0720), (0.0100, -0.0700), (0.0112, -0.0400), (0.0116, 0.0), (0.0116, 0.0350), (0.0106, 0.0560), (0.0096, 0.0680), (0.0104, 0.0692), (0.0110, 0.0705), (0.0110, 0.0745), (0.0104, 0.0760), (0.0090, 0.0770)], mat=m, parent=None, n=40)]
    neck = hl.catmull([(0, 0, 0.0740), (0, -0.0004, 0.0880), (0, -0.0030, 0.1010), (0, -0.0090, 0.1120), (0, -0.0170, 0.1190)], 5); H.append(hl.sweep("hand_shower", neck, hl.circle(1.0, 28), (0, 0, 0), m, None, scale=[0.0090 + 0.0034 * (i / (len(neck) - 1)) ** 2 for i in range(len(neck))]))
    tl = 112.0; B = Matrix.Rotation(RAD(tl), 3, "X"); d3 = B @ Vector((0, 0, 1)); c = Vector((0, -0.0120, 0.1190)); RF = 0.0360; H.append(hl.lathe("hand_shower", [(0, 0.0), (0.0095, 0.0002), (0.0140, 0.0030), (0.0255, 0.0100), (0.0335, 0.0150), (0.0354, 0.0176), (RF, 0.0200), (RF, 0.0226), (RF - 0.0006, 0.0237), (RF - 0.0016, 0.0241), (RF - 0.0034, 0.0241), (RF - 0.0039, 0.0237), (RF - 0.0039, 0.0226)], tuple(c), m, None, 64, rot=(tl, 0, 0)))
    f = c + d3 * 0.0231; H += bc.spray_face(ctx, "hand_shower", RF - 0.0039, [(0.0072, 6, 0.0), (0.0150, 13, 0.12), (0.0235, 21, 0.0)], tuple(f), (tl, 0, 0))
    hl.update(); H = hl.join(H, "hand_shower"); H.parent = root; H.location = (X, YC, ZC); H.rotation_euler = (0, 0, RAD(7)); old(H); ctx.hs(H, {"part": "hand_shower", "pull": 0.95, "hose": {"r": 0.0067, "mat": "bath_fixtures_hose_brass"}, "name": "hand shower"}); ctx.col(H, (0.026, 0.026, 0.165), (0, 0, -0.008)); ctx.col(H, (0.072, 0.034, 0.072), (0, -0.022, 0.116))
    ctx.fx("hand_outlet", {"part": "hand_outlet", "fx": "shower_outlet", "radius": 0.026}, tuple(f + d3 * 0.002), H, (tl - 180, 0, 0))
    # hose: from the elbow at the back of the body down, its low point nearer to the hand shower, and up into the handle; conical nuts at both ends
    hl.join([hl.lathe("hose_end", [(0.0106, 0), (0.0106, 0.0140), (0.0094, 0.0152), (0.0094, 0.0230), (0.0076, 0.0236)], (0, 0.0225, Z), m, root, 32, rot=(-90, 0, 0)), hl.sweep("hose_end", hl.fillet_path([(0, 0.0420, Z), (0, 0.0600, Z), (0, 0.0600, Z - 0.0260)], 0.013, 10), hl.circle(0.0080, 24), (0, 0, 0), m, root),
             hl.lathe("hose_end", [(0.0080, 0), (0.0100, -0.0008), (0.0100, -0.0090), (0.0094, -0.0100), (0.0078, -0.0210), (0.0070, -0.0214)], (0, 0.0600, Z - 0.0240), m, root, 32)], "hose_end")
    path = hl.catmull([(0, 0.0600, Z - 0.0440), (0.0005, 0.0605, Z - 0.110), (0.005, 0.0610, Z - 0.245), (0.024, 0.0590, Z - 0.395), (0.058, 0.0480, Z - 0.468), (0.092, 0.0290, Z - 0.420), (0.1100, 0.0080, Z - 0.290), (0.1180, -0.0070, Z - 0.130), (0.1165, YC, Z - 0.010), (X, YC, ZC - 0.0880)], 9); u = hl.sweep("hose", path, hl.circle(0.0067, 14), (0, 0, 0), hose, root, caps=False)
    ctx.hs(u, {"part": "hose"}); ctx.col(root, (0.12, 0.12, 0.035), (0, 0, 0.0175)); ctx.col(root, (0.040, 0.040, Z + 0.02), (0, 0, (Z + 0.02) / 2)); ctx.col(root, (0.14, 0.040, 0.040), (0, 0, Z)); ctx.col(root, (0.030, 0.030, 0.25), (0, 0, 0.77)); ctx.col(root, (0.030, 0.20, 0.030), (0, -0.13, 0.898))
    return root
