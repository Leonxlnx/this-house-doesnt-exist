"""Two-piece elongated toilet, chair height, skirted trapway, soft-close seat and lid, chrome trip lever, works in the tank (canister valve, fill valve, float).
Origin: finished wall on the floor, middle of the toilet, front faces -Y. 0.448 wide, reaches 0.7655 from the wall, rim 0.419, top 0.772.
Joints: lid and seat (hinge), trip lever (rotary). The tank lid is a loose prop. Parts as in cook/lanes/B/INTERFACE.md.
Water 248 x 184 mm, 159 mm below the rim, over a white sump; only the mouth of the trapway at the back is dark."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import at, egg, oval, skin, table
META = {"id": "toilet", "size": [0.448, 0.766, 0.772], "room": "f1_powder"}
RIM, HZ, HY = 0.4190, 0.4475, -0.2700            # rim height, seat pivot
TANK0, TANK1, TOP = 0.4360, 0.7350, 0.7718; DY = 0.0060            # DY: the tank stands this much closer to the wall than its drawing
WATER = 0.2600

def zones(o, steps):
    """Material by height: steps = [(z, material), ...], the faces below z take the material (the last one that fits)."""
    n0 = len(o.data.materials)
    for _, m in steps: o.data.materials.append(m)
    for p in o.data.polygons:
        z = p.center[2]
        for i, (h, _) in enumerate(steps):
            if z < h: p.material_index = n0 + i
    return o

def bowl(ctx, root, seed):
    ch = ctx.mat("bath_fixtures_china"); wv = bc.wave(0.00015, 0.115, seed); fn = lambda p: (lambda k: p.lerp(wv(p), k))(max(0.0, min(1.0, (0.372 - p.z) / 0.05)))          # nothing moves at the rim, where the flat deck begins
    #        z      yf      yb      yc     hw     wb     yk     r      e: how full the front is (2 = ellipse)
    rows = [(0.0000, -0.6960, -0.0430, -0.420, 0.1270, 0.1200, -0.150, 0.030, 2.55), (0.0400, -0.6920, -0.0435, -0.422, 0.1250, 0.1180, -0.150, 0.030, 2.52), (0.1100, -0.6870, -0.0450, -0.425, 0.1228, 0.1150, -0.150, 0.030, 2.46),
            (0.1750, -0.6880, -0.0480, -0.432, 0.1245, 0.1120, -0.155, 0.030, 2.38), (0.2250, -0.6965, -0.0520, -0.446, 0.1340, 0.1095, -0.165, 0.030, 2.28), (0.2650, -0.7140, -0.0560, -0.465, 0.1490, 0.1085, -0.185, 0.030, 2.18),
            (0.3050, -0.7330, -0.0580, -0.485, 0.1645, 0.1090, -0.205, 0.030, 2.09), (0.3400, -0.7475, -0.0590, -0.500, 0.1745, 0.1110, -0.220, 0.030, 2.03), (0.3680, -0.7560, -0.0590, -0.508, 0.1795, 0.1140, -0.228, 0.030, 2.0)]
    ft = lambda d: egg(-0.6960 + d, -0.0430 - d, -0.420, 0.1270 - d, 0.1200 - d, -0.150, 0.030 - d, 2.55); R = [at(0.0014, ft(0.0056)), at(0.0016, ft(0.0036)), at(0.0026, ft(0.0014)), at(0.0042, ft(0.0003))]          # the foot is rounded and stands 1.4 mm clear of the tile
    for q in table(rows, 3): R.append(at(max(q[0], 0.0060), egg(q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8])))
    f = lambda d: egg(-0.7600 + d, -0.0590 - d, -0.510, 0.1815 - d, 0.1165 - d, -0.232, 0.030 - d * 0.5)
    R += [at(0.3790, egg(-0.7580, -0.0590, -0.509, 0.1806, 0.1153, -0.230, 0.030)), at(0.3850, f(0.0002)), at(0.3980, f(0.0)), at(0.4080, f(0.0)), at(0.4128, f(0.0010)), at(0.4164, f(0.0034)), at(0.4184, f(0.0068)), at(RIM, f(0.0110))]; outer = f(0.0110)
    o = lambda d: oval(-0.7180 - d, -0.3380 + d, -0.545, 0.1330 + d, 2.15)
    skirt = skin("bowl", R, ch, root, cap0=True, fn=fn); R = [at(RIM, o(0.0110)), at(0.4180, o(0.0060)), at(0.4155, o(0.0022)), at(0.4115, o(0.0003)), at(0.4060, o(0.0)), at(0.3900, o(-0.0004)), at(0.3860, o(0.0016)), at(0.3845, o(0.0060)), at(0.3800, o(0.0085))]          # rim with its lip
    #        z      yf      yb      yc     hw     e   : the inside, down through the sump into the trapway, whose mouth is 54 mm wide and turns to the back
    ins = [(0.3700, -0.7240, -0.3340, -0.545, 0.1390, 2.15), (0.3300, -0.7120, -0.3440, -0.545, 0.1290, 2.15), (0.2950, -0.6870, -0.3640, -0.540, 0.1130, 2.10), (WATER, -0.6480, -0.4000, -0.527, 0.0920, 2.08), (0.2300, -0.6130, -0.4030, -0.505, 0.0745, 2.05), (0.2060, -0.5760, -0.4040, -0.483, 0.0585, 2.0),
           (0.1900, -0.5370, -0.4040, -0.466, 0.0445, 2.0), (0.1815, -0.5000, -0.4035, -0.451, 0.0335, 2.0), (0.1720, -0.4740, -0.4025, -0.438, 0.0278, 2.0), (0.1560, -0.4640, -0.3995, -0.432, 0.0270, 2.0), (0.1360, -0.4560, -0.3910, -0.4235, 0.0268, 2.0), (0.1140, -0.4430, -0.3780, -0.4105, 0.0268, 2.0)]
    for q in table(ins, 4): R.append(at(q[0], oval(q[1], q[2], q[3], q[4], q[5])))
    s = zones(skin("bowl", R, ch, root, cap1=True, fn=fn), [(0.1745, ctx.mat("bath_fixtures_trap_a")), (0.1600, ctx.mat("bath_fixtures_trap_b")), (0.1420, ctx.mat("bath_fixtures_shadow"))])
    deck = hl.extrude("bowl", outer, 0.0010, (0, 0, RIM - 0.0010), ch, root, 0, holes=[o(0.0110)]); hl.join([skirt, deck, s], "bowl")          # the flat deck between them is one plane
    # fixing: two small caps low on the skirt; caulk along the front and the sides, left open at the back as a plumber does it
    for x in (-1, 1): hl.lathe("cap", [(0.0085, 0), (0.0085, 0.0010), (0.0072, 0.0024), (0.0040, 0.0033), (0, 0.0035)], (x * 0.1190, -0.255, 0.075), ch, root, 18, rot=(0, 0, 90 if x < 0 else -90), axis="y")
    P = ft(0.0); bc.bead("caulk", P[37:] + P[:24], 0.0, 0.0050, 0.0046, ctx.mat("bath_fixtures_caulk"), root, closed=False, back=0.0050, var=0.30, seed=70 + seed)
    hl.text("print", "1.28 gpf / 4.8 Lpf", 0.0075, 0.0001, (0, -0.2270, RIM + 0.0001), ctx.mat("bath_fixtures_print"), root, rot=(0, 0, 0))
    # water: one clear sheet that climbs 1.3 mm at the china
    w = lambda d: oval(-0.6480 - d, -0.4000 + d, -0.527, 0.0920 + d, 2.08); q = skin("bowl_water", [at(WATER + 0.0013, w(0.0012)), at(WATER + 0.0007, w(-0.0002)), at(WATER + 0.0002, w(-0.0016)), at(WATER, w(-0.0036))], ctx.mat("bath_fixtures_water"), root, cap1=True)
    ctx.hs(q, {"part": "bowl_water", "depth": 0.092, "area": 0.036, "swirl": True}); ctx.fx("bowl_drain", {"part": "bowl_drain", "fx": "toilet_drain"}, (0, -0.432, 0.158), root)
    # colliders: skirt, deck, rim boxes, sloping bowl
    ctx.col(root, (0.235, 0.60, 0.20), (0, -0.375, 0.10)); ctx.col(root, (0.235, 0.27, 0.205), (0, -0.195, 0.3125)); ctx.col(root, (0.30, 0.06, 0.19), (0, -0.715, 0.32))
    for s in (-1, 1): ctx.col(root, (0.040, 0.30, 0.19), (s * 0.158, -0.530, 0.322)); ctx.col(root, (0.075, 0.16, 0.16), (s * 0.125, -0.655, 0.335), rot=(0, 0, s * 38))

def tank(ctx, root, seed):
    ch = ctx.mat("bath_fixtures_china"); wv = bc.wave(0.00017, 0.120, 20 + seed); O = lambda d, z, w, y0, y1, b, r=0.040: at(z, bc.bowed(-w / 2 + d, w / 2 - d, y0 + d, y1 - d, max(r - d, 0.006), b, 7, 16, 7))
    dim = lambda z: (lambda t: (0.352 + 0.072 * t, -0.2020 - 0.0190 * t + DY, -0.0420 + 0.0150 * t + DY, 0.010 + 0.002 * t))((z - TANK0) / (TANK1 - TANK0))
    R = [O(0.016, TANK0, *dim(TANK0)), O(0.0095, TANK0 + 0.0013, *dim(TANK0)), O(0.0040, TANK0 + 0.0050, *dim(TANK0 + 0.005)), O(0.0010, TANK0 + 0.0110, *dim(TANK0 + 0.011)), O(0.0, TANK0 + 0.0180, *dim(TANK0 + 0.018))]
    R += [O(0.0, z, *dim(z)) for z in (0.480, 0.510, 0.540, 0.570, 0.600, 0.630, 0.660, 0.690, 0.712, 0.7315)] + [O(0.0014, 0.7345, *dim(TANK1)), O(0.0040, TANK1, *dim(TANK1)), O(0.0090, TANK1, *dim(TANK1)), O(0.0110, 0.7335, *dim(TANK1)), O(0.0118, 0.7300, *dim(TANK1)), O(0.0118, 0.60, *dim(0.60)), O(0.0118, 0.470, *dim(0.470)), O(0.0170, 0.4550, *dim(0.455)), O(0.0300, 0.4500, *dim(0.450))]
    skin("tank", R, ch, root, cap0=True, cap1=True, fn=wv)
    # gasket and bolts between tank and bowl
    hl.lathe("gasket", [(0.030, 0.4180), (0.046, 0.4180), (0.047, 0.4270), (0.046, 0.4370), (0.030, 0.4370)], (0, -0.122 + DY, 0), ctx.mat("k_rubber_black"), root, 40)
    for s in (-1, 1): hl.cyl("tank_bolt", 0.0135, 0.018, (s * 0.074, -0.122 + DY, 0.4185), ctx.mat("k_rubber_black"), root, 0.001, 24)
    # loose lid: 36 mm thick, its upper edge rounded with 7 mm, hardly crowned, a step under it keeps it on the tank
    zc = TANK1 + 0.0008; w, y0, y1, h = 0.448, -0.2335, -0.0230, TOP - zc; L = lambda d, z, r=0.034: at(z - zc, [(x, y + 0.128) for x, y in bc.bowed(-w / 2 + d, w / 2 - d, y0 + d, y1 - d, max(r - d, 0.008), 0.010, 7, 16, 7)])
    R = [L(0.0065, zc), L(0.0030, zc + 0.0006), L(0.0008, zc + 0.0026), L(0.0, zc + 0.0056), L(0.0, zc + 0.0130), L(0.0, zc + 0.0210)] + [L(0.0070 - 0.0070 * math.cos(a), zc + h - 0.0075 + 0.0070 * math.sin(a)) for a in [math.radians(18 * i) for i in range(6)]] + [L(0.0220, zc + h - 0.0002), L(0.0500, zc + h - 0.0001), L(0.0800, zc + h)]
    lw = bc.wave(0.00017, 0.130, 40 + seed); fl = lambda p: (lambda k: p.lerp(lw(p), k))(max(0.0, min(1.0, (p.z - 0.004) / 0.012))); t = skin("tank_lid", R, ch, root, cap0=False, cap1=True, at=(0, -0.128 + DY, zc), fn=fl)
    U = lambda d, z: at(z, [(x, y + 0.128) for x, y in bc.bowed(-0.212 + d, 0.212 - d, -0.2210 + d, -0.0270 - d, max(0.036 - d, 0.008), 0.010, 7, 16, 7)])
    u = skin("tank_lid_u", [L(0.0065, zc), U(0.0128, 0.0), U(0.0145, -0.0100), U(0.0165, -0.0118), U(0.0245, -0.0118), U(0.0265, -0.0100), U(0.0290, 0.0100), U(0.0400, 0.0160)], ch, t, cap1=True, flip=True)
    t = hl.join([t, u], "tank_lid"); ctx.hs(t, {"part": "tank_lid", "prop": True, "mass": 4.1, "mat": "ceramic", "collider": "compound", "breakable": True, "name": "tank lid"}); ctx.col(t, (w, 0.218, h), (0, 0, h / 2))
    for q, p in (((0.424, 0.012, 0.290), (0, -0.2160 + DY, 0.590)), ((0.424, 0.012, 0.290), (0, -0.0350 + DY, 0.590)), ((0.012, 0.190, 0.290), (-0.200, -0.126 + DY, 0.590)), ((0.012, 0.190, 0.290), (0.200, -0.126 + DY, 0.590)), ((0.36, 0.16, 0.014), (0, -0.122 + DY, 0.443))): ctx.col(root, q, p)

def works(ctx, root):
    """Inside of the tank, seen when the lid is lifted."""
    wh, gr, blk = ctx.mat("k_plastic_white"), ctx.mat("k_plastic_grey"), ctx.mat("k_plastic_black"); y = -0.126 + DY; z0 = 0.451
    c = hl.lathe("tank_flapper", [(0, 0), (0.0360, 0), (0.0370, 0.002), (0.0370, 0.010), (0.0345, 0.012), (0.0330, 0.014), (0.0330, 0.205), (0.0318, 0.2075), (0.0290, 0.2080), (0.0285, 0.205), (0.0285, 0.060)], (0, y, z0 + 0.010), wh, root, 40)
    ring = hl.lathe("seal", [(0.0365, 0.0), (0.0425, 0.0008), (0.0430, 0.0030), (0.0420, 0.0052), (0.0365, 0.0060)], (0, 0, -0.004), ctx.mat("bath_fixtures_seal_red"), c, 40); ear = hl.box("ear", (0.012, 0.004, 0.030), (0, -0.0345, 0.190), wh, c, 0.001)
    hl.join([c, ring, ear], "tank_flapper"); ctx.hs(c, {"part": "tank_flapper", "lift": 0.028, "axis": "z"})
    hl.lathe("valve_seat", [(0.052, 0), (0.052, 0.004), (0.046, 0.007), (0.041, 0.009), (0.041, 0.0)], (0, y, z0), gr, root, 40)
    x = 0.132; P = [hl.cyl("fill_valve", 0.0240, 0.010, (x, y, z0), gr, root, 0.001, 28), hl.cyl("fill_valve", 0.0125, 0.215, (x, y, z0 + 0.008), wh, root, 0.0006, 24), hl.lathe("fill_valve", [(0, 0), (0.0270, 0), (0.0285, 0.003), (0.0285, 0.016), (0.0260, 0.022), (0.0170, 0.026), (0.0100, 0.0275), (0, 0.028)], (x, y, z0 + 0.2230), gr, root, 32)]
    P += [hl.box("fill_valve", (0.052, 0.009, 0.006), (x - 0.028, y - 0.004, z0 + 0.232), gr, root, 0.0015), hl.cyl("fill_valve", 0.0035, 0.020, (x - 0.018, y - 0.022, z0 + 0.228), blk, root, 0.0005, 12)]
    hl.join(P, "fill_valve"); f = hl.lathe("tank_float", [(0.0140, 0), (0.0300, 0), (0.0315, 0.0015), (0.0315, 0.058), (0.0300, 0.0605), (0.0200, 0.0610), (0.0140, 0.0610)], (x, y, 0.6170), blk, root, 36); ctx.hs(f, {"part": "tank_float", "drop": 0.115, "axis": "z"})
    hl.tube("refill", hl.catmull([(x - 0.018, y - 0.022, z0 + 0.236), (x - 0.030, y - 0.036, z0 + 0.262), (x - 0.070, y - 0.036, z0 + 0.258), (0.026, y - 0.010, z0 + 0.246), (0.012, y, z0 + 0.222), (0.010, y, z0 + 0.170)], 5), 0.0036, mat=ctx.mat("bath_fixtures_nozzle"), parent=root, n=8)
    W = 0.6640; t = (W - TANK0) / (TANK1 - TANK0); hw, y0, y1 = (0.352 + 0.072 * t) / 2 - 0.0112, -0.2020 - 0.0190 * t + 0.0112 + DY, -0.0420 + 0.0150 * t - 0.0112 + DY
    w = hl.extrude("tank_water", bc.bowed(-hw, hw, y0, y1, 0.030, 0.010), 0.0004, (0, 0, W - 0.0004), ctx.mat("bath_fixtures_water"), root, 0); ctx.hs(w, {"part": "tank_water", "low": 0.500, "litres": 4.8})

def lever(ctx, root):
    """Trip lever on the left of the front: rosette, round hub, arm that points to the middle; pressed down it lifts the valve."""
    m = ctx.mat(bc.CHROME); x, z = -0.1580, 0.6950; t = (z - TANK0) / (TANK1 - TANK0); y = -0.2020 - 0.0190 * t + DY - (0.010 + 0.002 * t) * (1 - (x / (0.176 + 0.036 * t)) ** 2) + 0.0006
    hl.lathe("lever_rosette", [(0.0152, 0), (0.0155, 0.0010), (0.0152, 0.0022), (0.0142, 0.0032), (0.0118, 0.0040), (0.0090, 0.0042)], (x, y, z), m, root, 36, axis="y")
    r = 0.0100; prof = [(0, 0.0166), (0.0050, 0.0165), (r - 0.0012, 0.0158)] + [(r - 0.0012 + 0.0012 * math.sin(math.radians(a)), 0.0146 + 0.0012 * math.cos(math.radians(a))) for a in (25, 50, 75, 90)] + [(r, 0.0064), (r - 0.0003, 0.0056), (r - 0.0014, 0.0052), (0.0085, 0.0)]
    l = hl.lathe("lever", prof, (x, y - 0.0035, z), m, root, 32, axis="y")
    n = 12; path = [(0.003 + 0.081 * i / n, -0.0104 - 0.0030 * math.sin(i / n * math.pi * 0.8), -0.0045 * (i / n) ** 2) for i in range(n + 1)]; r = [0.0050 + 0.0034 * (i / n) ** 1.4 for i in range(n + 1)]; k = 18; sec = lambda p, q, f=0.62: [(p[0], p[1] + f * q * math.cos(a), p[2] + q * math.sin(a)) for a in [2 * math.pi * j / k for j in range(k)]]
    e = path[-1]; arm = skin("lever", [sec(p, q) for p, q in zip(path, r)] + [sec((e[0] + d, e[1], e[2]), r[-1] * q) for d, q in ((0.0022, 0.965), (0.0044, 0.86), (0.0060, 0.68), (0.0069, 0.42), (0.0072, 0.15))], m, l, cap0=True, cap1=True)
    hl.join([l, arm], "lever"); ctx.hs(l, {"part": "lever", "joint": "rotary", "axis": "y", "min": 0, "max": 26, "name": "flush lever", "feel": "lever_handle", "spring": True}); ctx.col(l, (0.090, 0.016, 0.020), (0.040, -0.011, -0.001))

def seat(ctx, root, seed):
    """Slow-close seat and lid. The plan runs in from 368 mm to 240 mm over 25 cm; both hang on two hinge posts 140 mm apart; the lid ends 38 mm in front of the tank and is open underneath there, so that it clears the posts."""
    m = ctx.mat("bath_fixtures_seat"); sh = lambda P: [(x, y - HY) for x, y in P]; z = lambda q: q - HZ; si = ctx.mat("bath_fixtures_silicone")
    for s in (-1, 1):
        x = s * 0.0700; P = [hl.box("hinge_post", (0.0290, 0.0250, 0.0020), (x, HY - 0.0005, RIM + 0.0013), m, root, 0.0009, 2), hl.box("hinge_post", (0.0235, 0.0160, 0.0295), (x, HY - 0.0016, RIM + 0.0172), m, root, 0.0030, 2), hl.box("hinge_post", (0.0215, 0.0140, 0.0006), (x, HY - 0.0016, RIM + 0.0320), ctx.mat("bath_fixtures_shadow"), root, 0), hl.box("hinge_post", (0.0235, 0.0160, 0.0011), (x, HY - 0.0016, RIM + 0.0326), m, root, 0.0005, 2)]
        P.append(hl.cyl("hinge_post", 0.0046, 0.0500, (x, HY, HZ), m, root, 0.0008, 24, axis="x", origin="center")); hl.join(P, "hinge_post")
    # seat ring, 2.6 mm above the rim
    eo = lambda d: sh(egg(-0.7640 + d, -0.2835 - d, -0.520, 0.1825 - d, 0.1175 - d * 0.5, -0.300, 0.014)); ei = lambda d: sh(oval(-0.6990 - d, -0.3560 + d, -0.545, 0.1075 + d, 2.1))
    R = [at(z(0.4238), ei(0.0080)), at(z(0.4221), eo(0.0100)), at(z(0.4216), eo(0.0050)), at(z(0.4226), eo(0.0015)), at(z(0.4252), eo(0.0)), at(z(0.4330), eo(0.0)), at(z(0.4376), eo(0.0014)), at(z(0.4403), eo(0.0045)), at(z(0.4416), eo(0.0095)), at(z(0.4416), eo(0.0190)),
         at(z(0.4404), ei(0.0220)), at(z(0.4378), ei(0.0110)), at(z(0.4344), ei(0.0042)), at(z(0.4304), ei(0.0008)), at(z(0.4270), ei(0.0002)), at(z(0.4246), ei(0.0022)), at(z(0.4238), ei(0.0080))]
    s = skin("seat", R, m, root, at=(0, HY, HZ)); B = [hl.box("bumper", (0.020, 0.011, 0.0034), (sx * bx, by - HY, z(0.4207)), si, s, 0.0012) for sx in (-1, 1) for bx, by in ((0.150, -0.470), (0.118, -0.660))]
    B += [hl.box("lug", (0.0110, 0.0260, 0.0110), (sx * (0.070 + q), -0.0075, z(0.4440)), m, s, 0.0035, 2) for sx in (-1, 1) for q in (-0.0182, 0.0182)]
    hl.join([s] + B, "seat"); ctx.hs(s, {"part": "seat", "joint": "hinge", "axis": "-x", "min": 0, "max": 91, "name": "toilet seat", "feel": "lid", "soft": True, "mass": 1.1})
    ctx.col(s, (0.30, 0.055, 0.019), (0, -0.735 - HY, z(0.4316))); ctx.col(s, (0.21, 0.050, 0.019), (0, -0.312 - HY, z(0.4316)))
    for q in (-1, 1): ctx.col(s, (0.070, 0.34, 0.019), (q * 0.146, -0.540 - HY, z(0.4316)))
    # lid: a thin shell, domed 5 mm, 2.6 mm above the seat
    lo = lambda d: sh(egg(-0.7655 + d, -0.2460 - d, -0.520, 0.1840 - d, 0.1200 - d * 0.6, -0.264, 0.014)); low = lambda y: 0.4400 + 0.0165 * (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (y + HY + 0.306) / 0.022)))
    up = lambda P: [(x, y, max(q, low(y) - HZ + min(0.0012, max(0.0, (q + HZ - 0.4442) * 0.5)))) for x, y, q in P]
    R = [at(z(0.4602), lo(0.0600)), at(z(0.4585), lo(0.0200)), at(z(0.4556), lo(0.0090)), at(z(0.4462), lo(0.0060)), at(z(0.4445), lo(0.0050)), at(z(0.4442), lo(0.0032)), at(z(0.4451), lo(0.0011)), at(z(0.4474), lo(0.0)), at(z(0.4560), lo(0.0001)), at(z(0.4596), lo(0.0014)), at(z(0.4621), lo(0.0044)), at(z(0.4635), lo(0.0092)), at(z(0.4646), lo(0.0200)), at(z(0.4659), lo(0.0400)), at(z(0.4669), lo(0.0640)), at(z(0.4676), lo(0.0950))]
    l = skin("lid", [up(r) for r in R[:8]] + R[8:], m, root, cap0=True, cap1=True, at=(0, HY, HZ), fn=bc.wave(0.00009, 0.14, 60 + seed)); B = [hl.box("bumper", (0.018, 0.010, 0.0100), (sx * 0.142, -0.560 - HY, z(0.4478)), si, l, 0.0015) for sx in (-1, 1)]
    hl.join([l] + B, "lid"); ctx.hs(l, {"part": "lid", "joint": "hinge", "axis": "-x", "min": 0, "max": 91, "name": "toilet lid", "feel": "lid", "soft": True, "mass": 1.3}); ctx.col(l, (0.33, 0.40, 0.018), (0, -0.530 - HY, z(0.4565))); ctx.col(l, (0.22, 0.08, 0.010), (0, -0.290 - HY, z(0.4615)))

def build(ctx, seed=0, id=None, valve=0.200):
    root = ctx.root("toilet"); ctx.hs(root, {"behavior": "toilet", "name": "toilet", "litres": 4.8}); bowl(ctx, root, seed); tank(ctx, root, seed); works(ctx, root); lever(ctx, root); seat(ctx, root, seed)
    # supply: angle stop on the wall above the baseboard, braided hose in one curve to the white coupling nut at the left foot of the tank
    x, y, wh = -0.132, -0.126 + DY, ctx.mat("k_plastic_white"); bc.stop_valve(ctx, -0.1820, valve, (x, y, 0.4130), root)
    P = [hl.lathe("tank_nut", [(0.0060, 0.4095), (0.0128, 0.4098), (0.0134, 0.4106), (0.0134, 0.4212), (0.0128, 0.4220), (0.0115, 0.4224), (0.0115, 0.4365)], (x, y, 0), wh, root, 22)] + [hl.box("tank_nut", (0.0026, 0.0036, 0.0098), (x + 0.0140 * math.cos(a), y + 0.0140 * math.sin(a), 0.4159), wh, root, 0.0009, 1, rot=(0, 0, math.degrees(a) + 90)) for a in [2 * math.pi * i / 10 for i in range(10)]]
    hl.join(P, "tank_nut"); ctx.fx("seat_1", {"seat": True, "eye": 0.76, "name": "toilet"}, (0, -0.520, 0.4680), root)          # sitting (lane D): middle of the closed lid, looking away from the tank
    return root
