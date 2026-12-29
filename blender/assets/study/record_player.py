"""Belt-driven record player: walnut plinth, aluminium platter with a felt mat, motor pulley and rubber belt, straight tonearm with headshell, cartridge and counterweight, cueing lever, hinged acrylic cover.
0.440 x 0.355 x 0.155 m closed. Origin: centre of the footprint, underside of the feet; front faces -Y. Behaviour: app/src/behaviors/record_player.js
Parts: "platter" (turned by the behaviour, clockwise from above), child "disc" (record on the platter, shown or hidden, label cell of record n), "tonearm" (rotary, 0 rest ... 30.3 lead-in ... 53.4 run-out),
child "arm" (tilt about x by the behaviour: 0 = level on the rest, +2.05 degrees = stylus on the record), "cue" lever, "knob" (0 off, 45 = 33, 90 = 45 rpm), "cover". fx "speaker" none: the layout places the loudspeakers."""
import math
from mathutils import Matrix, Vector
import hl
from study_common import B, RAD, block, disc, join_at, lettering, np_mesh, ringed, rod, slotted
import lean
META = {"id": "record_player", "size": [0.44, 0.40, 0.40], "room": "f1_study"}
W, D, Z0, Z1 = 0.440, 0.355, 0.018, 0.076
PX, PY = -0.052, 0.006                                                    # spindle
AX, AY, LEN = PX + 0.200, PY + 0.0789, 0.230                              # pivot of the arm, effective length
ZM = 0.1045                                                                # upper face of the mat; the record lies here

def _cover(ctx, cw, cd, ch, th, R=0.0045, n=5):
    """Shell open at the bottom, back edge at y = 0, z = 0 .. ch."""
    out = lambda d: [(x, y - cd / 2) for x, y in hl.rounded_rect(cw - 2 * d, cd - 2 * d, max(0.0012, R - d), n)]; V, F = [], []; k = len(out(0)); r = 0.0040
    rings = [(0.0, 0.0), (0.0, ch - r)] + [(r * (1 - math.cos(math.pi / 2 * i / 4)), ch - r + r * math.sin(math.pi / 2 * i / 4)) for i in range(1, 5)]
    for d, z in rings: V += [(x, y, z) for x, y in out(d)]
    o1 = len(V); r2 = r - th; inner = [(th, 0.0), (th, ch - th - r2)] + [(th + r2 * (1 - math.cos(math.pi / 4 * i)), ch - th - r2 + r2 * math.sin(math.pi / 4 * i)) for i in (1, 2)]
    for d, z in inner: V += [(x, y, z) for x, y in out(d)]
    for j in range(len(rings) - 1): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    F.append(tuple((len(rings) - 1) * k + i for i in range(k)))
    for j in range(len(inner) - 1): F += [(o1 + (j + 1) * k + i, o1 + (j + 1) * k + (i + 1) % k, o1 + j * k + (i + 1) % k, o1 + j * k + i) for i in range(k)]
    F.append(tuple(o1 + (len(inner) - 1) * k + i for i in range(k))[::-1]); uv = lambda f: [(V[i][0] + V[i][2], V[i][1] + V[i][2]) for i in f]
    P = [np_mesh("cover_shell", V, F, [c for f in F for c in uv(f)], ctx.mat("study_acrylic"), None, angle=40)]
    a, b = out(0.0), out(th); V2 = [(x, y, 0.0) for x, y in a] + [(x, y, 0.0) for x, y in b] + [(x, y, 0.0010) for x, y in a] + [(x, y, 0.0010) for x, y in b]; F2 = [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)]
    P.append(np_mesh("cover_edge", V2[:2 * k], F2, [c for f in F2 for c in [(V2[i][0], V2[i][1]) for i in f]], ctx.mat("study_acrylic_edge"), None, angle=40))
    e = 0.012; c = [(-cw / 2 + e, -cd + e), (cw / 2 - e, -cd + e), (cw / 2 - e, -e), (-cw / 2 + e, -e)]; P.append(np_mesh("cover_dust", [(x, y, ch + 0.00015) for x, y in c], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], ctx.mat("study_acrylic_dust"))); return P

def _arm(ctx, root):
    al, st, bk = ctx.mat("study_alu"), ctx.mat("study_steel"), ctx.mat("study_black_metal"); zt = 0.0370                                    # tube above the deck
    # base: collar on the deck, turning column, yoke with the bearing screws
    base = [ringed(hl.lathe("collar", [(0.0, 0.0), (0.0270, 0.0), (0.0270, 0.0040), (0.0262, 0.0050), (0.0170, 0.0052), (0.0160, 0.0060), (0.0160, 0.0165), (0.0152, 0.0175), (0, 0.0175)], (AX, AY, Z1), al, None, 40))]
    base += [hl.lathe("screw", [(0, 0.0012), (0.0020, 0.0010), (0.0028, 0)], (AX + 0.0215 * math.cos(a), AY + 0.0215 * math.sin(a), Z1 + 0.0050), st, None, 12) for a in (0.5, 2.6, 4.7)]
    # arm rest with clip
    base.append(hl.cyl("rest", 0.0028, 0.0310, (AX, AY - 0.118, Z1), al, None, 0.0006, 16)); base.append(hl.cyl("rest_foot", 0.0060, 0.0025, (AX, AY - 0.118, Z1), al, None, 0.0006, 20))
    base.append(hl.sweep("clip", [(AX - 0.0068, AY - 0.118, Z1 + 0.0375), (AX - 0.0062, AY - 0.118, Z1 + 0.0325), (AX, AY - 0.118, Z1 + 0.0305), (AX + 0.0062, AY - 0.118, Z1 + 0.0325), (AX + 0.0068, AY - 0.118, Z1 + 0.0420)], hl.rounded_rect(0.0060, 0.0014, 0.0005, 2), mat=bk, up=(0, 1, 0)))
    # lift: column with the bar under the tube
    base.append(hl.cyl("lift_col", 0.0042, 0.0290, (AX - 0.0165, AY - 0.0330, Z1), al, None, 0.0006, 18)); base.append(hl.sweep("lift_bar", [(AX - 0.047, AY - 0.026, Z1 + 0.0320), (AX - 0.030, AY - 0.036, Z1 + 0.0320), (AX - 0.010, AY - 0.041, Z1 + 0.0320), (AX + 0.012, AY - 0.040, Z1 + 0.0320)], hl.rounded_rect(0.0052, 0.0022, 0.0009, 2), mat=bk))
    yaw = hl.empty("tonearm", (AX, AY, Z1), root); P = [hl.cyl("column", 0.0112, 0.0150, (0, 0, 0.0176), al, None, 0.0010, 28), hl.box("yoke", (0.0390, 0.0190, 0.0048), (0, 0, 0.0265), bk, None, 0.0014, 2)]
    for s in (-1, 1): P.append(hl.box("cheek", (0.0050, 0.0170, 0.0205), (s * 0.0165, 0, 0.0365), bk, None, 0.0014, 2)); P.append(hl.cyl("bearing", 0.0040, 0.0022, (s * 0.0190, 0, zt), st, None, 0.0005, 18, axis="x", rot=(0, 0, 0)))
    # anti-skating dial
    P.append(hl.cyl("dial", 0.0085, 0.0070, (0.0270, 0.0, 0.0225), al, None, 0.0009, 26)); P.append(hl.box("dial_arm", (0.012, 0.006, 0.003), (0.0215, 0, 0.0262), bk, None, 0.0006, 1)); y = join_at(P, "tonearm_yoke", yaw); del y
    # tilting part: gimbal block, tube, headshell, cartridge, rear stub, counterweight; origin in the bearing axis
    Q = [hl.box("gimbal", (0.0235, 0.0210, 0.0165), (0, 0, 0), bk, None, 0.0022, 3), hl.tube("tube", [(0, -0.008, 0), (0, -0.196, 0)], 0.0046, mat=al, n=18), hl.lathe("ferrule", [(0.0046, 0), (0.0064, 0.0005), (0.0064, 0.0125), (0.0046, 0.0130)], (0, -0.0220, 0), al, None, 24, axis="y"), hl.tube("stub", [(0, 0.008, 0), (0, 0.0555, 0)], 0.0036, mat=st, n=14)]
    Q.append(ringed(hl.lathe("weight", [(0.0036, 0.0), (0.0140, 0.0), (0.0152, 0.0012), (0.0152, 0.0205), (0.0140, 0.0217), (0.0118, 0.0220), (0.0112, 0.0290), (0.0036, 0.0292)], (0, 0.0500, 0), al, None, 40, axis="y"))); Q.append(hl.lathe("ring", [(0.0118, 0), (0.0136, 0.0004), (0.0136, 0.0052), (0.0118, 0.0056)], (0, 0.0206, 0), bk, None, 36, axis="y"))
    h = [hl.extrude("shell", [(-0.0070, 0.0), (0.0070, 0.0), (0.0098, -0.010), (0.0098, -0.040), (0.0070, -0.0445), (-0.0070, -0.0445), (-0.0098, -0.040), (-0.0098, -0.010)][::-1], 0.0021, (0, 0, -0.0035), al, None, 0.0006, 2), hl.lathe("collet", [(0.0046, 0), (0.0066, 0.0006), (0.0066, 0.0110), (0.0050, 0.0116)], (0, 0.0005, 0), al, None, 24, axis="y")]
    h.append(slotted("cart_screw", [((sx * 0.00635, -0.0250, -0.0014), (0, 0, 1), 20 + 70 * sx) for sx in (-1, 1)], 0.0018, 0.0012, st, 0.18, 10)); h.append(hl.sweep("finger", [(0.0090, -0.0360, -0.0026), (0.0150, -0.0370, -0.0026), (0.0220, -0.0385, -0.0010), (0.0270, -0.0392, 0.0030)], hl.rounded_rect(0.0034, 0.0011, 0.0004, 2), mat=al))
    # cartridge 17 x 28 x 17 mm: black mounting block with the four gold pins, red body with its mark, cream stylus carrier, wire guard swung up, thin aluminium cantilever whose tip stands in the groove
    cb, cr, cw = ctx.mat("study_cart_black"), ctx.mat("study_cart_red"), ctx.mat("study_maple"); q = lambda x, y0, y1, z: [(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)]; h.append(block("cart_mount", q(0.0085, -0.0405, -0.0135, -0.0078), q(0.0085, -0.0405, -0.0135, -0.0036), cb, bev=0.0007, segs=2))
    h.append(block("cart_body", q(0.0070, -0.0398, -0.0155, -0.0166), q(0.0080, -0.0415, -0.0145, -0.0079), cr, bev=0.0009, segs=3)); h.append(block("cart_sole", q(0.0050, -0.0365, -0.0190, -0.0192), q(0.0060, -0.0385, -0.0170, -0.0165), cb, bev=0.0005, segs=2)); h.append(block("stylus_carrier", q(0.0024, -0.0345, -0.0230, -0.0206), q(0.0032, -0.0360, -0.0215, -0.0190), cw, bev=0.0004, segs=2))
    lg = lettering("logo", "HARROW", 0.0031, ctx.mat("study_print"), (0, 0, 0), "sans", 0.00008, (0, 0, 0)); lg.data.transform(Matrix.Translation((0, -0.0406, -0.0131)) @ Matrix.Rotation(RAD(101.0), 4, "X")); lg.data.update(); h.append(lg); B(h, "logo_bar", (-0.0052, -0.0406, -0.0149), (0.0052, -0.0398, -0.0145), ctx.mat("study_print"), 0)
    rod(h, (0, -0.0325, -0.0202), (0, -0.0385, -0.0237), 0.00026, al, 6); h.append(hl.lathe("tip", [(0, -0.0010), (0.00022, 0.0), (0, 0.0002)], (0, -0.0385, -0.0241), st, None, 6)); h.append(hl.tube("guard", hl.catmull([(-0.0064, -0.0375, -0.0172), (-0.0064, -0.0445, -0.0165), (-0.0045, -0.0478, -0.0150), (0.0045, -0.0478, -0.0150), (0.0064, -0.0445, -0.0165), (0.0064, -0.0375, -0.0172)], 3), 0.0005, mat=al, n=6))
    # four wires of 0.9 mm in a loose loop behind the shell, each with its clip on a gold pin
    for i, w in enumerate(("study_wire_red", "study_wire_green", "study_wire_white", "study_wire_blue")):
        px, pz = (-0.0048, 0.0048, -0.0048, 0.0048)[i], (-0.0095, -0.0095, -0.0140, -0.0140)[i]; x = (-0.0062, 0.0062, -0.0036, 0.0036)[i]; rod(h, (px, -0.0150, pz), (px, -0.0105, pz), 0.00055, ctx.mat("study_brass"), 6)
        h.append(hl.tube("wire", hl.catmull([(x * 0.35, 0.0030, -0.0036), (x * 0.9, -0.0008, -0.0068 - 0.0010 * i), (x * 1.15, -0.0052, pz - 0.0012), (px, -0.0092, pz - 0.0002), (px, -0.0116, pz)], 4), 0.00045, mat=ctx.mat(w), n=6))
    H = join_at(h, "head"); H.data.transform(Matrix.Translation((0, -0.1925, 0)) @ Matrix.Rotation(RAD(-22.0), 4, "Z")); H.data.update(); Q.append(H)
    a = join_at(Q, "tonearm_tilt", yaw, (0, 0, zt)); ctx.hs(a, {"part": "arm"})
    ctx.hs(yaw, {"joint": "rotary", "axis": "-z", "min": 0, "max": 56, "name": "tonearm", "part": "tonearm", "feel": "knob", "friction": 0.25, "damping": 0.5, "mass": 0.25}); ctx.col(yaw, (0.034, 0.090, 0.030), (0, 0.016, zt)); ctx.col(yaw, (0.014, 0.175, 0.014), (0, -0.105, zt)); ctx.col(yaw, (0.046, 0.060, 0.030), (-0.006, -0.212, zt - 0.008)); return base

@lean.tight(0.0002, 0.3, over=1500)
def build(ctx, seed=0, n=0, record=True, cable=0.408):
    root = ctx.root("record_player"); wood, al, bk, st = ctx.mat("study_walnut_oil"), ctx.mat("study_alu"), ctx.mat("study_black_metal"), ctx.mat("study_steel"); P = []
    # plinth: mitred walnut frame round a black deck that lies 1 mm deeper
    t = 0.022
    for s in (-1, 1): P.append(block("rail", [(-W / 2, s * D / 2, Z0), (-W / 2 + t, s * (D / 2 - t), Z0), (W / 2 - t, s * (D / 2 - t), Z0), (W / 2, s * D / 2, Z0)][::-s], [(-W / 2, s * D / 2, Z1), (-W / 2 + t, s * (D / 2 - t), Z1), (W / 2 - t, s * (D / 2 - t), Z1), (W / 2, s * D / 2, Z1)][::-s], wood, bev=0.0016, segs=3, seed=3 + s, grain="x")); P.append(block("cheek", [(s * W / 2, -D / 2, Z0), (s * W / 2, D / 2, Z0), (s * (W / 2 - t), D / 2 - t, Z0), (s * (W / 2 - t), -D / 2 + t, Z0)][::s], [(s * W / 2, -D / 2, Z1), (s * W / 2, D / 2, Z1), (s * (W / 2 - t), D / 2 - t, Z1), (s * (W / 2 - t), -D / 2 + t, Z1)][::s], wood, bev=0.0016, segs=3, seed=6 + s, grain="y"))
    B(P, "deck", (-W / 2 + t - 0.001, -D / 2 + t - 0.001, Z0 + 0.004), (W / 2 - t + 0.001, D / 2 - t + 0.001, Z1 - 0.0010), bk, 0.0004, 1)
    for x in (-1, 1):
        for y in (-1, 1): P.append(hl.lathe("foot", [(0, 0.0045), (0.0200, 0.0045), (0.0212, 0.0060), (0.0212, 0.0165), (0.0200, 0.0180), (0, 0.0180)], (x * 0.180, y * 0.138, 0), al, None, 32)); P.append(hl.cyl("foot_pad", 0.0185, 0.0046, (x * 0.180, y * 0.138, 0), ctx.mat("study_rubber"), None, 0.0010, 24))
    # bearing, motor pulley, belt
    mx, my = -0.1790, 0.1330; P.append(hl.cyl("bearing", 0.022, 0.006, (PX, PY, Z1 - 0.001), al, None, 0.0008, 32)); P.append(hl.cyl("motor_plate", 0.0190, 0.0016, (mx, my, Z1 - 0.001), st, None, 0.0005, 32)); P.append(hl.lathe("pulley", [(0, 0.0), (0.0090, 0), (0.0100, 0.0008), (0.0088, 0.0020), (0.0088, 0.0070), (0.0100, 0.0082), (0.0100, 0.0096), (0.0066, 0.0100), (0.0062, 0.0108), (0.0062, 0.0160), (0.0074, 0.0170), (0.0074, 0.0186), (0, 0.0190)], (mx, my, Z1 + 0.0008), al, None, 32))
    d = Vector((mx - PX, my - PY)); L = d.length; R1, R2 = 0.1515, 0.0091; b = math.atan2(d.y, d.x); g = math.acos((R1 - R2) / L); path = [(PX + R1 * math.cos(b + g + (2 * math.pi - 2 * g) * i / 56), PY + R1 * math.sin(b + g + (2 * math.pi - 2 * g) * i / 56), 0) for i in range(57)] + [(mx + R2 * math.cos(b - g + 2 * g * i / 8), my + R2 * math.sin(b - g + 2 * g * i / 8), 0) for i in range(9)]
    z = Z1 + 0.0053; P.append(hl.sweep("belt", [(x, y, z) for x, y, _ in path], [(-0.0003, -0.0021), (0.0003, -0.0021), (0.0003, 0.0021), (-0.0003, 0.0021)], mat=ctx.mat("study_rubber"), closed=True))
    # cover hinges at the back, sockets, small print on the deck
    for x in (-0.140, 0.140): B(P, "hinge_block", (x - 0.018, D / 2 - 0.0005, Z1 - 0.036), (x + 0.018, D / 2 + 0.0120, Z1 - 0.004), bk, 0.0014, 2)
    B(P, "sockets", (-0.050, D / 2 - 0.0004, Z0 + 0.014), (0.050, D / 2 + 0.0012, Z0 + 0.040), bk, 0.0004, 1)
    for i, m in enumerate(("study_wire_red", "study_wire_white")): P.append(hl.cyl("rca", 0.0045, 0.0085, (-0.030 + i * 0.016, D / 2, Z0 + 0.027), al, None, 0.0005, 16, axis="y", rot=(0, 0, 180))); P.append(hl.cyl("rca_plug", 0.0052, 0.020, (-0.030 + i * 0.016, D / 2 + 0.006, Z0 + 0.027), ctx.mat(m), None, 0.0010, 16, axis="y", rot=(0, 0, 180)))
    # signal cables run along the wall to the right, the mains cord to the left; cable = how far from the middle (the sides of the niche), 0 = none
    if cable:
        for i in range(2): x = -0.030 + i * 0.016; e = 0.0052 * i; P.append(hl.tube("cable", hl.catmull([(x, D / 2 + 0.024, Z0 + 0.027), (x, D / 2 + 0.036, Z0 + 0.024), (x + 0.012, D / 2 + 0.047 + e * 0.5, 0.0140), (x + 0.060, D / 2 + 0.050 + e, 0.0030), (0.16, D / 2 + 0.055 + e, 0.0024), (0.29, D / 2 + 0.048 + e, 0.0024), (cable, D / 2 + 0.052 + e, 0.0024)], 5), 0.0019, mat=ctx.mat("study_rubber"), n=8))
        P.append(hl.tube("mains", hl.catmull([(-0.110, D / 2 - 0.002, Z0 + 0.024), (-0.112, D / 2 + 0.020, Z0 + 0.022), (-0.126, D / 2 + 0.040, 0.0100), (-0.180, D / 2 + 0.050, 0.0032), (-0.300, D / 2 + 0.046, 0.0030), (-cable, D / 2 + 0.054, 0.0030)], 5), 0.0028, mat=ctx.mat("study_rubber"), n=8)); P.append(hl.cyl("relief", 0.0050, 0.0100, (-0.110, D / 2, Z0 + 0.024), ctx.mat("study_rubber"), None, 0.0010, 14, axis="y", rot=(0, 0, 180)))
    kx, ky = -0.1640, -0.1210; prt = ctx.mat("study_print"); zz = Z1 - 0.00095
    for tx, a in (("Off", 0), ("33", 45), ("45", 90)): q = RAD(180 - a); P.append(lettering("mark", tx, 0.0062, prt, (kx + 0.0205 * math.cos(q) - (0.002 if a == 0 else 0), ky + 0.0205 * math.sin(q) - 0.0020, zz), "sans", 0.00008, (0, 0, 0)))
    P.append(lettering("name", "Harrow", 0.0120, prt, (0.1380, -0.1470, zz), "palatino", 0.00008, (0, 0, 0))); P += _arm(ctx, root); join_at(P, "player_body", root)
    # platter with mat and spindle
    pf = [(0.0, 0.0), (0.1380, 0.0), (0.1400, -0.0030), (0.1507, -0.0030), (0.1512, -0.0025), (0.1512, 0.0200), (0.1507, 0.0205), (0.0, 0.0205)]; zp = Z1 + 0.0050; pl = [ringed(hl.lathe("platter", pf, (0, 0, 0), ctx.mat("study_alu_rim"), None, 128)), hl.lathe("mat", [(0.0, 0.0), (0.1470, 0.0), (0.1478, 0.0006), (0.1474, 0.0027), (0.1464, 0.0030), (0.0520, 0.0030), (0.0510, 0.0026), (0.0036, 0.0026)], (0, 0, 0.0204), ctx.mat("study_felt_grey"), None, 72)]
    pl.append(hl.lathe("spindle", [(0, 0.0195), (0.0020, 0.0190), (0.0034, 0.0160), (0.0035, 0.0)], (0, 0, 0.0200), st, None, 20)); pl.append(hl.cyl("strobe", 0.0016, 0.0008, (0.1435, 0, 0.0203), prt, None, 0.0002, 10)); p = join_at(pl, "platter", root, (PX, PY, zp)); ctx.hs(p, {"part": "platter"}); ctx.col(p, (0.260, 0.260, 0.022), (0, 0, 0.0115))
    dk = disc(ctx, n, p, (0, 0, ZM - zp)); ctx.hs(dk, {"part": "disc", "n": n, "shown": bool(record)})
    # knob, cueing lever
    k = join_at([ringed(hl.lathe("knob", [(0, 0), (0.0120, 0), (0.0125, 0.0008), (0.0120, 0.0118), (0.0112, 0.0126), (0, 0.0128)], (0, 0, 0), al, None, 40)), hl.box("pointer", (0.0070, 0.0011, 0.0003), (-0.0072, 0, 0.0128), bk, None, 0, 1)], "knob", root, (kx, ky, Z1 - 0.0008)); ctx.hs(k, {"joint": "rotary", "axis": "-z", "min": 0, "max": 90, "detents": [0, 45, 90], "name": "record player", "part": "knob", "feel": "knob_click"}); ctx.col(k, (0.030, 0.030, 0.016), (0, 0, 0.0075))
    c = []; rod(c, (0, 0, 0), (0.012, -0.004, 0), 0.0022, st, 10); rod(c, (0.012, -0.004, 0), (0.020, -0.046, 0.004), 0.0017, st, 10); c.append(hl.sphere("tip", 0.0040, (0.020, -0.046, 0.004), bk, None, 14, scale=(1, 1.4, 1))); c = join_at(c, "cue_lever", root, (AX + 0.026, AY - 0.030, Z1 + 0.0145)); ctx.hs(c, {"joint": "toggle", "axis": "x", "min": -14, "max": 14, "name": "arm lift", "part": "cue", "feel": "switch"}); ctx.col(c, (0.020, 0.052, 0.016), (0.016, -0.026, 0.002))
    # acrylic cover, blown in one piece: 3 mm wall with an outer and an inner skin, round corners, a polished edge that glows all the way round, fine scratches and dust on top
    cw, cd, ch, th = W - 0.006, D - 0.004, 0.068, 0.0030; q = _cover(ctx, cw, cd, ch, th)
    for x in (-0.140, 0.140): B(q, "clamp", (x - 0.014, -0.0095, 0.0010), (x + 0.014, 0.0062, 0.0140), bk, 0.0012, 2)
    c = join_at(q, "dust_cover", root, (0, D / 2 - 0.0005, Z1 + 0.0012)); ctx.hs(c, {"joint": "hinge", "axis": "-x", "min": 0, "max": 62, "name": "dust cover", "part": "cover", "feel": "lid", "mass": 0.7, "friction": 3.3, "damping": 3.0})
    ctx.col(c, (cw, cd, th), (0, -cd / 2, ch - th / 2)); ctx.col(c, (cw, th, ch), (0, -cd + th / 2, ch / 2))
    for s in (-1, 1): ctx.col(c, (th, cd, ch), (s * (cw / 2 - th / 2), -cd / 2, ch / 2))
    ctx.col(root, (W, D, Z1), (0, 0, Z1 / 2)); ctx.hs(root, {"behavior": "record_player", "name": "record player", "prop": False}); return root
