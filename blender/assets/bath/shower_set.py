"""Shower trims on a tiled wall. kind 'tub' (chrome): lever valve on a screwed round plate with its hot and cold arc, tub spout with the outlet under its nose and a diverter pin, arm and head. kind 'thermostat' (brass): temperature (above, 158 mm plate with a mark ring
and stop button) and flow (below, 117 mm plate), rain head on a wall arm, hand shower on a slide bar with its hose. Origin: tile face on the floor of the room, below the valve, front -Y; rim = height the numbers refer to (tub rim or shower floor).
Behaviour: shower (beh_house). Parts: lever or handle_temp + handle_flow, diverter, head, hand_shower, slider, hose, outlet (spout), shower_outlet, hand_outlet."""
import os, sys, math, hl
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import escutcheon, skin, sc
META = {"id": "shower_set", "size": [0.30, 0.42, 2.12], "room": "f2_hallbath"}
PI, RAD = math.pi, math.radians

def rose(ctx, name, R, m, rings, depth, root, neck=0.0125, rim=0.0050, fine=True):
    """Shower head, looks along -Z, origin at the ball joint: neck, bell, a metal rim `rim` wide round a light grey face 0.8 mm further in, soft nipples."""
    d = depth; h = hl.lathe(name, [(0, 0.006), (neck * 0.7, 0.006), (neck, 0.002), (neck * 1.10, -0.004), (neck * 1.10, -0.016), (neck, -0.020), (neck * 1.02, -d * 0.40), (R * 0.42, -d * 0.62), (R * 0.80, -d * 0.76), (R * 0.95, -d * 0.83), (R * 0.985, -d * 0.86), (R, -d * 0.90), (R, -d * 0.960), (R - 0.0006, -d * 0.985), (R - 0.0016, -d), (R - rim + 0.0006, -d), (R - rim, -d + 0.0004), (R - rim, -d + 0.0016)], mat=m, parent=root, n=72)
    return hl.join([h] + bc.spray_face(ctx, name, R - rim, rings, (0, 0, -d + 0.0010), (180, 0, 0), h, fine), name)

def tub_spout(ctx, root, m, zs, L=0.1400):
    """Cast spout: round over the top, flat below, its nose turned down round a 26 mm outlet; front edge 9 mm radius."""
    def sec(w, zt, zb, rb, y, inset=0.0):
        w -= inset; zt -= inset; zb += inset; rb = max(0.0030, rb - inset * 0.7); mid = zb + rb + (zt - zb - rb) * 0.36; P = [(0.0, zb), ((w - rb) * 0.5, zb), (w - rb, zb)]
        P += [(w - rb + rb * math.sin(a), zb + rb - rb * math.cos(a)) for a in [PI / 2 * i / 5 for i in range(1, 6)]] + [(w * math.cos(a) ** 0.90, mid + (zt - mid) * math.sin(a) ** 0.90) for a in [PI / 2 * i / 9 for i in range(0, 9)]] + [(0.0, zt)]
        return [(x, y, z) for x, z in P + [(-x, z) for x, z in P[-2:0:-1]]]
    ss = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t); fr = 0.0090; n = 18; R = []
    shape = lambda t: (0.0290 - 0.0045 * t - 0.0010 * ss((t - 0.8) / 0.2), 0.0290 - 0.0050 * t - 0.0055 * t ** 3, -0.0280 + 0.0060 * ss(t / 0.55) - 0.0100 * ss((t - 0.50) / 0.28), 0.0120 - 0.0040 * t)
    for i in range(n + 1): t = i / n * (1 - fr / L); R.append(sec(*shape(t), -L * t))
    e = shape(1 - fr / L * 0.5)
    for a in (18, 36, 54, 72, 90): R.append(sec(*shape(1 - fr / L), -(L - fr) - fr * math.sin(RAD(a)), fr * (1 - math.cos(RAD(a)))))
    s = skin("spout", R, m, root, cap1=True, at=(0, -0.0004, zs)); yo = -0.1140; zu = shape(0.1140 / L)[2]
    o = hl.lathe("spout", [(0.0142, 0.0012), (0.0142, -0.0006), (0.0138, -0.0014), (0.0130, -0.0016), (0.0121, -0.0014), (0.0118, -0.0006), (0.0118, 0.0002)], (0, yo, zu), m, s, 48); k = hl.cyl("spout", 0.0119, 0.0004, (0, yo, zu - 0.0004), ctx.mat("bath_fixtures_shadow"), s, 0, 40)
    f = hl.lathe("spout", [(0.0335, 0.0), (0.0335, 0.0030), (0.0325, 0.0042), (0.0300, 0.0046), (0.0270, 0.0046)], (0, 0.0002, 0), m, s, 56, axis="y"); hl.join([s, o, k, f], "spout"); ctx.hs(s, {"part": "spout"})
    ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0105}, (0, yo - 0.0004, zs + zu - 0.0020), root); ctx.col(root, (0.056, L, 0.056), (0, -L / 2, zs)); bc.wall_bead(ctx, 0.0335, (0, 0, zs), root, seed=5)
    yd = 0.1080; zt = zs + shape(yd / L)[1]; g = hl.lathe("spout_collar", [(0.0070, -0.0010), (0.0070, 0.0006), (0.0062, 0.0011), (0.0046, 0.0012)], (0, -yd - 0.0004, zt), m, root, 32)
    d = hl.lathe("diverter", [(0.0040, -0.0170), (0.0040, 0.0085), (0.0046, 0.0092), (0.0062, 0.0098), (0.0068, 0.0108), (0.0069, 0.0140), (0.0062, 0.0158), (0.0040, 0.0168), (0, 0.0170)], (0, -yd - 0.0004, zt), m, root, 36); ctx.hs(d, {"part": "diverter", "joint": "slide", "axis": "z", "min": 0, "max": 0.0130, "name": "tub or shower", "feel": "lid"}); ctx.col(d, (0.016, 0.016, 0.018), (0, 0, 0.009))

def dot(ctx, root, kind, x, z, y, r=0.0021):
    hl.lathe("mark", [(r, 0), (r, 0.00015), (0, 0.0002)], (x, y, z), ctx.mat("bath_fixtures_mark_" + kind), root, 20, axis="y")

def tub_kind(ctx, root, m, rim):
    zv, zs, za = rim + 0.360, rim + 0.135, 2.030; T = 0.0075; yp = -T * 1.012 - 0.0002
    P = [escutcheon("valve_plate", 0.0825, T, (0, 0, zv), m, root, n=88), hl.lathe("valve_plate", [(0.0310, 0.004), (0.0310, 0.0200), (0.0300, 0.0225), (0.0245, 0.0240), (0.0245, 0.0300)], (0, 0, zv), m, root, 56, axis="y")]
    for sx in (-1, 1): P.append(bc.flat_screw(ctx, "valve_plate", (sx * 0.0560, -T * 1.017, zv), m, root, (90, 0, 0), 0.0045))
    hl.join(P, "valve_plate"); bc.wall_bead(ctx, 0.0825, (0, 0, zv), root, seed=3)
    # cold first, then hot: a line that grows from the lower right over the top, with its two dots and letters
    c = lambda a, r: (r * math.cos(RAD(a)), r * math.sin(RAD(a))); dark = ctx.mat("k_print_dark"); bc.arc_strip("print", 0.0715, -50, 78, 0.0005, 0.0024, dark, root, (0, yp, zv), (90, 0, 0))
    for k, a, l in (("blue", -56, "C"), ("red", 85, "H")): x, z = c(a, 0.0715); dot(ctx, root, k, x, zv + z, yp + 0.0001); x, z = c(a + (-9 if l == "C" else 9), 0.0715); hl.text("print", l, 0.0062, 0.0001, (x, yp, zv + z), dark, root)
    l = hl.lathe("lever", [(0.0240, 0.0), (0.0275, 0.0004), (0.0282, 0.0016), (0.0282, 0.0240), (0.0272, 0.0268), (0.0235, 0.0290), (0.0120, 0.0302), (0, 0.0304)], (0, -0.0310, zv), m, root, 64, axis="y"); hl.cyl("seam", 0.0250, 0.0012, (0, -0.0298, zv), ctx.mat("bath_fixtures_shadow"), root, 0, 48, axis="y")
    n = 18; path = [(0, -0.0165 - 0.0085 * (i / n) ** 1.5, -0.0180 - 0.0850 * i / n) for i in range(n + 1)]; rr = [0.0100 - 0.0042 * min(1.0, i / n * 1.8) ** 0.8 + 0.0004 * i / n for i in range(n + 1)]; q = path[-1]
    for d, k in ((0.0018, 0.96), (0.0034, 0.82), (0.0045, 0.60), (0.0051, 0.30)): path.append((0, q[1] - d * 0.10, q[2] - d)); rr.append(rr[n] * k)
    arm = bc.loft_tube("lever", path, rr, m, l, 24, [0.84] * len(path)); hl.join([l, arm, bc.set_screw(ctx, "lever", (0, -0.0120, -0.0281), l, (180, 0, 0), 0.0017)], "lever")
    ctx.hs(l, {"part": "lever", "joint": "rotary", "axis": "-y", "min": 0, "max": 170, "name": "shower valve", "feel": "faucet_lever"}); ctx.col(l, (0.056, 0.030, 0.056), (0, -0.015, 0)); ctx.col(l, (0.022, 0.022, 0.084), (0, -0.021, -0.064)); ctx.col(root, (0.165, 0.030, 0.165), (0, -0.015, zv))
    tub_spout(ctx, root, m, zs)
    # arm: one bent tube, plate, swivel nut
    A = hl.fillet_path([(0, 0.004, za), (0, -0.092, za), (0, -0.152, za - 0.046)], 0.048, 14); u = Vector((0, -0.060, -0.046)).normalized()
    hl.join([hl.sweep("shower_arm", A, hl.circle(0.0105, 28), (0, 0, 0), m, root), escutcheon("shower_arm", 0.0320, 0.0060, (0, 0, za), m, root, n=56), hl.lathe("shower_arm", [(0.0200, 0.0050), (0.0190, 0.0085), (0.0150, 0.0108), (0.0122, 0.0116), (0.0104, 0.0118)], (0, 0, za), m, root, 48, axis="y")], "shower_arm"); bc.wall_bead(ctx, 0.0320, (0, 0, za), root, seed=9)
    p = Vector((0, -0.152, za - 0.046)); nut = hl.lathe("shower_nut", [(0.0104, 0.0010), (0.0132, 0.0), (0.0138, -0.0010), (0.0138, -0.0125), (0.0128, -0.0140), (0.0100, -0.0142)], tuple(p - u * 0.012), m, root, 8, rot=(-math.degrees(math.atan2(0.060, 0.046)), 0, 0)); ctx.hs(nut, {"part": "nut"})
    h = rose(ctx, "head", 0.0560, m, [(0.0100, 7, 0.0), (0.0195, 14, 0.2), (0.0290, 20, 0.1), (0.0395, 27, 0.0)], 0.0580, root); h.location = p + u * 0.012; h.rotation_euler = (-RAD(38), 0, 0); ctx.hs(h, {"part": "head", "joint": "rotary", "axis": "x", "min": -12, "max": 22, "name": "shower head", "feel": "generic"}); ctx.col(h, (0.105, 0.105, 0.030), (0, 0, -0.045)); ctx.col(h, (0.030, 0.030, 0.040), (0, 0, -0.012))
    ctx.fx("shower_outlet", {"part": "shower_outlet", "fx": "shower_outlet", "radius": 0.044, "jets": 68}, (0, 0, -0.0605), h)

def thermostat(ctx, root, m, rim, side):
    old = lambda o: sc.aged(ctx, o); zf, zt, za = rim + 1.000, rim + 1.190, 2.120; xb = 0.300 * side; dark = ctx.mat("k_print_dark"); T = 0.0070; yp = -T * 1.025 - 0.0002
    for z, part, R, lo, hi, turn, name in ((zt, "handle_temp", 0.0790, -45, 225, 8, "water temperature"), (zf, "handle_flow", 0.0585, 0, 180, 35, "shower valve")):
        col = [(0.0260, 0.0050), (0.0260, 0.0080), (0.0245, 0.0100), (0.0205, 0.0120), (0.0190, 0.0150), (0.0190, 0.0360), (0.0178, 0.0374), (0.0118, 0.0380), (0.0118, 0.0402)]
        P = [escutcheon("valve_plate", R, T, (0, 0, z), m, root, n=88), hl.lathe("valve_plate", col, (0, 0, z), m, root, 56, axis="y"), bc.set_screw(ctx, "valve_plate", (0, -0.0250, z - 0.0189), root, (180, 0, 0), 0.0017)]; old(hl.join(P, "valve_plate")); bc.wall_bead(ctx, R, (0, 0, z), root, w=0.0013, h=0.0012, seed=int(R * 1e4))
        if part == "handle_temp":          # engraved ring from cold to hot with ticks, comfort mark, safety button in the neck
            r = 0.0600; bc.arc_strip("print", r, -45, 225, 0.0005, 0.0005, dark, root, (0, yp, z), (90, 0, 0), 72); c = lambda a, r: (r * math.cos(RAD(a)), z + r * math.sin(RAD(a)))
            for i in range(10): a = -45 + 30 * i; x, w = c(a, r + (0.0024 if i % 3 else 0.0034)); hl.box("print", (0.0005, 0.00012, 0.0040 if i % 3 else 0.0060), (x, yp + 0.00004, w), dark, root, 0, rot=(0, 90 - a, 0))
            for k, a in (("blue", -58), ("red", 238)): x, w = c(a, r); dot(ctx, root, k, x, w, yp + 0.0001, 0.0026)
            x, w = c(75, r + 0.0100); hl.text("print", "100", 0.0050, 0.0001, (x, yp, w), dark, root)
            b = hl.lathe("safety_stop", [(0.0036, 0), (0.0036, 0.0034), (0.0031, 0.0041), (0, 0.0043)], (0, -0.0300, z + 0.0184), m, root, 28); ctx.hs(b, {"part": "safety_stop", "name": "temperature stop"})
        else: bc.arc_strip("print", 0.0460, 35, 215, 0.0004, 0.0020, dark, root, (0, -T * 1.012 - 0.0004, z), (90, 0, 0), 60)
        h = bc.cross_handle(part, m, turn); u = RAD(turn); h.data.transform(Matrix.Rotation(PI / 2, 4, "X")); h.parent = root; h.location = (0, -0.0402, z); hl.cyl("seam", 0.0122, 0.0012, (0, -0.0390, z), ctx.mat("bath_fixtures_shadow"), root, 0, 40, axis="y")
        k = hl.box(part, (0.0050, 0.0002, 0.0006), (0.0072 * math.cos(u), -0.0222, 0.0072 * math.sin(u)), ctx.mat("bath_fixtures_shadow"), h, 0, rot=(0, -turn, 0)); old(hl.join([h, k], part))
        ctx.hs(h, {"part": part, "joint": "rotary", "axis": "-y", "min": lo, "max": hi, "name": name, "feel": "faucet_lever"}); ctx.col(h, (0.060, 0.026, 0.060), (0, -0.013, 0)); ctx.col(root, (2 * R, 0.040, 2 * R), (0, -0.020, z))
    # rain head
    A = hl.fillet_path([(0, 0.004, za), (0, -0.360, za), (0, -0.360, za - 0.062)], 0.048, 16); old(hl.join([hl.sweep("shower_arm", A, hl.circle(0.0115, 32), (0, 0, 0), m, root), escutcheon("shower_arm", 0.0340, 0.0060, (0, 0, za), m, root, n=56), hl.lathe("shower_arm", [(0.0200, 0.0050), (0.0190, 0.0090), (0.0165, 0.0125), (0.0130, 0.0145), (0.0114, 0.0150)], (0, 0, za), m, root, 48, axis="y")], "shower_arm")); bc.wall_bead(ctx, 0.0340, (0, 0, za), root, w=0.0013, h=0.0012, seed=8)
    h = rose(ctx, "head", 0.1150, m, [(0.0125 * i, 6 * i, 0.13 * i) for i in range(1, 9)], 0.0460, root, 0.0140, 0.0055, fine=False); h.location = (0, -0.360, za - 0.060); old(h); ctx.hs(h, {"part": "head", "joint": "rotary", "axis": "x", "min": -8, "max": 8, "name": "rain head", "feel": "generic"}); ctx.col(h, (0.215, 0.215, 0.020), (0, 0, -0.036)); ctx.fx("shower_outlet", {"part": "shower_outlet", "fx": "shower_outlet", "radius": 0.100, "jets": 90, "rain": True}, (0, 0, -0.0485), h)
    # slide bar, slider 150 mm below its upper bracket, hand shower 66 mm in front of the bar
    z0, z1, yb, off = rim + 1.000, rim + 1.640, -0.0580, 0.0660; P = [hl.lathe("slide_bar", [(0, z0 - 0.030), (0.0070, z0 - 0.0298), (0.0088, z0 - 0.0280), (0.0092, z0 - 0.025), (0.0092, z1 + 0.025), (0.0088, z1 + 0.0280), (0.0070, z1 + 0.0298), (0, z1 + 0.030)], (xb, yb, 0), m, root, 32)]
    for z in (z0, z1): P += [escutcheon("slide_bar", 0.0245, 0.0060, (xb, 0, z), m, root, n=48), hl.cyl("slide_bar", 0.0088, 0.050, (xb, 0, z), m, root, 0.0005, 28, axis="y"), hl.lathe("slide_bar", [(0.0092, -0.0130), (0.0128, -0.0120), (0.0132, -0.0100), (0.0132, 0.0100), (0.0128, 0.0120), (0.0092, 0.0130)], (xb, yb, z), m, root, 36), bc.set_screw(ctx, "slide_bar", (xb, -0.0300, z - 0.0087), root, (180, 0, 0), 0.0015)]
    old(hl.join(P, "slide_bar")); zc = rim + 1.490; tilt = 13.0; q = Matrix.Rotation(RAD(tilt), 4, "X")
    g = hl.lathe("slider", [(0.0094, -0.0230), (0.0150, -0.0222), (0.0158, -0.0205), (0.0158, 0.0205), (0.0150, 0.0222), (0.0094, 0.0230)], (xb, yb, zc), m, root, 40); k = hl.lathe("slider", [(0.0080, 0.010), (0.0080, 0.0220), (0.0115, 0.0232), (0.0120, 0.0245), (0.0120, 0.0345), (0.0110, 0.0360), (0, 0.0365)], (0, 0, 0), m, g, 32, axis="x")
    if side < 0: k.data.transform(Matrix.Rotation(PI, 4, "Z"))
    hold = hl.lathe("slider", [(0.0113, -0.0170), (0.0144, -0.0170), (0.0154, -0.0160), (0.0166, 0.0155), (0.0158, 0.0170), (0.0134, 0.0170), (0.0113, -0.0170)], (0, -off, 0.0), m, g, 40, rot=(tilt, 0, 0)); stem = hl.lathe("slider", [(0.0095, 0.0120), (0.0088, 0.0200), (0.0082, 0.0300), (0.0085, 0.0420), (0.0098, off - 0.0135)], (0, 0, 0), m, g, 28, axis="y"); old(hl.join([g, k, hold, stem], "slider"))
    ctx.hs(g, {"part": "slider", "joint": "slide", "axis": "z", "min": -0.420, "max": 0.100, "name": "slide bar", "feel": "generic"}); ctx.col(g, (0.060, 0.040, 0.046), (0.010 * side, -0.010, 0)); ctx.col(g, (0.034, 0.040, 0.034), (0, -0.056, 0))
    H = [hl.lathe("hand_shower", [(0.0068, -0.0900), (0.0098, -0.0890), (0.0104, -0.0870), (0.0104, -0.0760), (0.0090, -0.0745), (0.0090, -0.0720), (0.0096, -0.0700), (0.0106, -0.0200), (0.0124, 0.0200), (0.0122, 0.0600), (0.0112, 0.0900), (0.0106, 0.1040)], mat=m, n=40)]; nk = hl.catmull([(0, 0, 0.1020), (0, 0.0006, 0.1180), (0, 0.0006, 0.1340), (0, -0.0040, 0.1500)], 6); H.append(hl.sweep("hand_shower", nk, hl.circle(1.0, 28), (0, 0, 0), m, None, scale=[0.0106 + 0.0050 * (i / (len(nk) - 1)) ** 1.6 for i in range(len(nk))]))
    t2 = 98.0; B = Matrix.Rotation(RAD(t2), 3, "X"); c = Vector((0, 0.0060, 0.1560)); RF = 0.0525; H.append(hl.lathe("hand_shower", [(0, 0.0), (0.0130, 0.0004), (0.0240, 0.0040), (0.0400, 0.0105), (0.0490, 0.0150), (0.0518, 0.0180), (RF, 0.0205), (RF, 0.0235), (RF - 0.0006, 0.0247), (RF - 0.0016, 0.0252), (RF - 0.0036, 0.0252), (RF - 0.0041, 0.0248), (RF - 0.0041, 0.0236)], tuple(c), m, None, 72, rot=(t2, 0, 0))); n3 = B @ Vector((0, 0, 1)); f = c + n3 * 0.0242
    H += bc.spray_face(ctx, "hand_shower", RF - 0.0041, [(0.0085, 6, 0.0), (0.0175, 12, 0.13), (0.0265, 16, 0.0), (0.0370, 22, 0.07)], tuple(f), (t2, 0, 0))
    hl.update(); H = hl.join(H, "hand_shower"); H.parent = g; H.location = (0, -off, 0.0); H.rotation_euler = (RAD(tilt), 0, 0); old(H); ctx.hs(H, {"part": "hand_shower", "pull": 1.1, "hose": {"r": 0.0067, "mat": "bath_fixtures_hose_brass"}, "name": "hand shower"}); ctx.col(H, (0.026, 0.026, 0.190), (0, 0, 0.005)); ctx.col(H, (0.104, 0.034, 0.104), (0, -0.008, 0.156)); ctx.fx("hand_outlet", {"part": "hand_outlet", "fx": "shower_outlet", "radius": 0.039}, tuple(f + n3 * 0.002), H, (t2 - 180, 0, 0))
    # wall elbow with a hex nut, and the hose: it hangs in front of the bar, its low point nearer to the elbow
    ze = rim + 0.830; xe = xb - 0.105 * side; old(hl.join([escutcheon("elbow", 0.0275, 0.0060, (xe, 0, ze), m, root, n=56), hl.sweep("elbow", hl.fillet_path([(xe, 0, ze), (xe, -0.036, ze), (xe, -0.036, ze - 0.030)], 0.016, 10), hl.circle(0.0100, 28), (0, 0, 0), m, root), hl.lathe("elbow", [(0.0100, 0), (0.0118, -0.0010), (0.0118, -0.0110), (0.0106, -0.0122)], (xe, -0.036, ze - 0.024), m, root, 6), hl.lathe("elbow", [(0.0104, 0), (0.0104, -0.0060), (0.0080, -0.0200), (0.0070, -0.0204)], (xe, -0.036, ze - 0.034), m, root, 32)], "elbow"))
    e = Vector((xb, yb - off, zc)) + q.to_3x3() @ Vector((0, 0, -0.0880)); dn = q.to_3x3() @ Vector((0, 0, -1)); s = side; yh = yb - 0.0092 - 0.0067 - 0.0100
    path = hl.catmull([(xe, -0.036, ze - 0.0530), (xe, -0.036, ze - 0.12), (xe + 0.002 * s, -0.037, ze - 0.27), (xe + 0.016 * s, -0.041, rim + 0.395), (xe + 0.044 * s, -0.048, rim + 0.342), (xe + 0.078 * s, -0.058, rim + 0.392), (xb + 0.000 * s, -0.070, rim + 0.55), (xb + 0.012 * s, yh, rim + 0.80), (xb + 0.014 * s, yh - 0.006, rim + 1.05), (xb + 0.007 * s, yh - 0.014, rim + 1.27), tuple(e + dn * 0.045), tuple(e)], 9); u = hl.sweep("hose", path, hl.circle(0.0067, 14), (0, 0, 0), ctx.mat("bath_fixtures_hose_brass"), root, caps=False); ctx.hs(u, {"part": "hose"})
    ctx.col(root, (0.024, 0.024, z1 - z0 + 0.06), (xb, yb, (z0 + z1) / 2)); ctx.col(root, (0.024, 0.36, 0.024), (0, -0.18, za))

def build(ctx, seed=0, kind="tub", mat=None, rim=None, side=1, id=None):
    root = ctx.root("shower_set"); m = ctx.mat(mat or (bc.CHROME if kind == "tub" else bc.BRASS)); ctx.hs(root, {"behavior": "shower", "kind": kind, "name": "shower", **({"id": id} if id else {})})
    if kind == "tub": tub_kind(ctx, root, m, 0.455 if rim is None else rim)
    else: thermostat(ctx, root, m, 0.030 if rim is None else rim, side)
    return root
