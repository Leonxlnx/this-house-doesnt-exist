"""Walk behind mower, 21 inch class, red steel deck, black engine, grass bag. "Haldane", used last Saturday: dry grass on the deck, round the wheels and under the bag.
Origin: on the ground in the middle between the axles, front -Y (its left side is +X). 0.57 wide, 1.45 long, bar at 1.02. Loose thing on four wheels (cylinder colliders on the root).
Parts: mower_wheel_fl fr rl rr (rotary), mower_bail (hinge, 0 = open, 26 = held against the bar), mower_starter (slide, the pull rope, 0.55 m), mower_primer (press). app/src/behaviors/mower.js rolls it and starts the engine."""
from garage_common import *
META = {"id": "mower", "size": [0.57, 1.45, 1.03], "room": ROOM}
FY, RY, FR, RR, WX = -0.320, 0.345, 0.1015, 0.1140, 0.262          # axles, radii (8 and 9 inch), wheel centre from the middle
# half outline of the deck, nose to tail: narrow beside the wheels, full width between them
HALF = [(0.110, -0.372), (0.190, -0.335), (0.224, -0.262), (0.262, -0.170), (0.272, -0.020), (0.262, 0.130), (0.226, 0.215), (0.216, 0.330)]
TOP = 0.172                                                        # top of the deck; the skirt ends at 0.063 (cut at 2.5 inches)

def _wheel(k, name, at, R):
    w = k.child(name, at); s = 1 if at[0] > 0 else -1; t = 0.021
    w.lathe("#tyre", [(R * 0.74, -t), (R - 0.006, -t), (R - 0.001, -t + 0.005), (R, -0.010), (R - 0.0025, -0.0065), (R - 0.0025, 0.0065), (R, 0.010), (R - 0.001, t - 0.005), (R - 0.006, t), (R * 0.74, t), (R * 0.74, -t)], axis="x", n=36)
    w.lathe("#ivory", [(0, s * 0.012), (0.017, s * 0.012), (0.024, s * 0.006), (R * 0.52, s * 0.002), (R * 0.66, s * 0.010), (R * 0.75, s * 0.019), (R * 0.75, -s * 0.019), (0.022, -s * 0.014), (0, -s * 0.014)], axis="x", n=30)
    for i in range(5): a = 72 * i; w.box("#ivory", (0.008, 0.014, R * 0.36), (0, 0, 0), bev=0.002); w.turn(Matrix.Rotation(RAD(a), 4, "X") @ Matrix.Translation((s * 0.009, 0, R * 0.43)), len(w.parts) - 1)
    w.lathe("#graphite", [(0, s * 0.0205), (0.010, s * 0.0195), (0.0125, s * 0.012), (0, s * 0.012)], axis="x", n=16)
    i0 = len(w.parts); w.blades([(0.0, 0.0, 0.0, 0.012, 7)], size=(0.010, 0.026)); w.turn(Matrix.Rotation(k.r.uniform(0, 6), 4, "X") @ Matrix.Translation((0, 0, R - 0.001)), i0)          # cut grass sticks to the tyre
    w.col((0.036, R * 1.4, R * 1.4)); w.joint(joint="rotary", axis="x", min=-180, max=180, endless=True, name="mower wheel", feel="generic", mass=0.7, friction=0.03, damping=0.03, part=name); w.root.rotation_euler = (RAD(k.r.uniform(0, 360)), 0, 0)
    k.disc(at, R, 0.036)

def mower(k, **_):
    red, bk = "#mower_red", "black_enamel"
    # deck: a shell with a real inside, somebody may turn it over
    ring = smooth2(HALF + [(-x, y) for x, y in HALF[::-1]], 3); cy = -0.01
    S = [[(x * q, cy + (y - cy) * q, z) for x, y in ring] for q, z in ((0.03, TOP - 0.004), (0.88, TOP - 0.004), (0.950, TOP - 0.012), (0.980, 0.130), (0.990, 0.063), (0.999, 0.062), (1.004, 0.064), (0.996, 0.130), (0.962, TOP - 0.008), (0.935, TOP - 0.0015), (0.900, TOP), (0.03, TOP))]
    k.loft(red, S, angle=60); k.lathe(red, [(0.150, 0.0), (0.146, 0.004), (0.128, 0.005), (0.120, 0.0)], (0, -0.02, TOP - 0.0005), n=40)          # pressed ring round the engine
    k.box("steel", (0.500, 0.056, 0.004), (0, -0.02, 0.085), (0, 0, 24), bev=0.0012); k.cyl("steel_dark", 0.020, 0.080, (0, -0.02, 0.087), n=16); k.bolt((0, -0.02, 0.083), 0.0110, rot=(180, 0, 0))          # blade
    k.box(red, (0.018, 0.235, 0.070), (-0.274, -0.020, 0.118), (0, -8, 0), bev=0.005); k.rod("steel", (-0.272, -0.135, 0.156), (-0.272, 0.095, 0.156), 0.0035, 8)                                               # side flap, closed
    for y, r_ in ((FY, FR), (RY, RR)):
        k.rod("steel", (-WX + 0.014, y, r_), (WX - 0.014, y, r_), 0.0065, 10)
        for s in (-1, 1): k.box("steel_dark", (0.004, 0.052, 0.105), (s * 0.2325, y, r_ + 0.018), bev=0.0015, segs=1); k.box("steel_dark", (0.040, 0.052, 0.004), (s * 0.2140, y, TOP + 0.0015), bev=0.001, segs=1)
    # wheel height lever
    k.bars("steel", [(0.236, RY - 0.03, 0.130), (0.236, RY - 0.075, 0.222), (0.240, RY - 0.095, 0.262)], 0.0035, 8, 0.02); k.sphere("black", 0.0090, (0.240, RY - 0.097, 0.266), 10, scale=(1, 1, 1.3))
    # engine
    x0, y0 = 0.0, -0.020; k.cyl("#graphite", 0.098, 0.030, (x0, y0, TOP), n=36, bev=0.003); k.lathe("#graphite", [(0, 0.030), (0.088, 0.030), (0.092, 0.036), (0.092, 0.072), (0, 0.072)], (x0, y0, TOP), n=36)
    for a in (35, 145, 215, 325): k.bolt((x0 + 0.085 * math.cos(RAD(a)), y0 + 0.085 * math.sin(RAD(a)), TOP + 0.030), 0.0070)
    k.box("#graphite", (0.090, 0.130, 0.072), (x0, -0.145, 0.226), bev=0.004)
    for i in range(6): k.box("#alu", (0.124, 0.0030, 0.094), (x0, -0.148 - 0.0118 * i, 0.226), bev=0.001, segs=1)
    k.box("#graphite", (0.108, 0.018, 0.084), (x0, -0.2225, 0.226), bev=0.005); k.cyl("aged_white", 0.0075, 0.024, (0.018, -0.231, 0.234), axis="y", n=12); k.rod("rubber", (0.018, -0.250, 0.234), (0.018, -0.274, 0.236), 0.0100, 12)
    k.tube("black", [(0.018, -0.268, 0.236), (0.055, -0.262, 0.262), (0.078, -0.205, 0.292), (0.070, -0.150, 0.300)], 0.0035, 7, smooth=4)
    k.lathe("black", [(0, 0.146), (0.060, 0.146), (0.092, 0.144), (0.108, 0.136), (0.117, 0.120), (0.119, 0.100), (0.119, 0.074), (0.114, 0.070), (0, 0.070)], (x0, y0, TOP), n=44); k.box("black", (0.136, 0.110, 0.046), (x0, -0.170, 0.3005), bev=0.014, segs=3)          # shroud, its nose over the cylinder
    k.lathe(red, [(0, 0.0095), (0.038, 0.0090), (0.052, 0.0070), (0.060, 0.0), (0, 0.0)], (x0, y0, TOP + 0.146), n=36)
    for i in range(18): a = 2 * math.pi * i / 18; k.box("#graphite", (0.024, 0.0050, 0.0016), (0, 0, 0), bev=0.0005, segs=1); k.turn(Matrix.Translation((x0, y0, TOP + 0.1452)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0.076, 0, 0)) @ Matrix.Rotation(0.06, 4, "Y"), len(k.parts) - 1)          # air slots of the starter
    k.wrap("#mower_badge", 0.1194, 0.0365, (x0, y0, TOP + 0.0790), 8.0, 88.0, 14)                                   # "HALDANE 21 in" on the shroud, looks to the front left
    k.box("#ivory", (0.100, 0.168, 0.076), (0.184, 0.004, 0.262), bev=0.014, segs=3); k.box("steel_dark", (0.050, 0.110, 0.052), (0.165, 0.004, 0.1985), bev=0.002)                                             # tank on its bracket
    k.lathe("red", [(0, 0.017), (0.020, 0.017), (0.0235, 0.014), (0.0235, 0), (0, 0)], (0.184, -0.036, 0.300), n=20); [k.box("red", (0.0024, 0.0040, 0.012), (0.184 + 0.0240 * math.cos(a), -0.036 + 0.0240 * math.sin(a), 0.3075), (0, 0, DEG(a)), bev=0.0005, segs=1) for a in [2 * math.pi * i / 14 for i in range(14)]]
    k.box("black", (0.074, 0.098, 0.088), (-0.152, -0.010, 0.262), bev=0.010, segs=3); k.rod("#graphite", (-0.100, -0.010, 0.236), (-0.080, -0.010, 0.232), 0.018, 14); [k.box("black", (0.0020, 0.074, 0.0050), (-0.1895, -0.010, 0.238 + 0.012 * i), bev=0.0006, segs=1) for i in range(5)]          # air filter with ribs
    k.box("steel_dark", (0.088, 0.060, 0.062), (-0.128, -0.176, 0.228), bev=0.006); [k.rod("steel", (-0.178, -0.216 + 0.014 * i, 0.262), (-0.178, -0.216 + 0.014 * i, 0.196), 0.0014, 6) for i in range(6)]; k.box("steel", (0.0020, 0.088, 0.006), (-0.1780, -0.181, 0.264), bev=0); k.box("steel", (0.052, 0.006, 0.003), (-0.152, -0.176, 0.2605), bev=0)          # muffler with its guard
    k.rod("black", (0.078, 0.082, TOP + 0.006), (0.086, 0.104, 0.292), 0.0085, 12); k.cyl("yellow", 0.0140, 0.016, (0.0862, 0.1045, 0.290), n=14, bev=0.003)                                                        # oil stick
    k.lay("#warning", (0.098, -0.290, TOP + 0.0005), 2, w=0.060)                                                    # on the flat part in front of the engine
    # handle: one bent tube per half, folding knobs between them
    leg = lambda s: [(s * 0.205, 0.300, 0.188), (s * 0.225, 0.620, 0.556), (s * 0.225, 0.965, 0.958)]
    k.bars("black_enamel", leg(-1) + [(-0.200, 1.006, 1.006), (0.200, 1.006, 1.006)] + leg(1)[::-1], 0.0125, 12, 0.055); k.tube("black", [(-0.150, 1.006, 1.006), (0.150, 1.006, 1.006)], 0.0165, 14)
    for s in (-1, 1):
        k.box("steel_dark", (0.0050, 0.070, 0.080), (s * 0.190, 0.300, 0.200), bev=0.002); k.bolt((s * 0.2175, 0.300, 0.188), 0.0075, axis="x", rot=(0, 0, 0 if s > 0 else 180)); k.bolt((s * 0.2125, 0.330, 0.2235), 0.0075, axis="x", rot=(0, 0, 0 if s > 0 else 180))
        i0 = len(k.parts); k.cyl("black", 0.0110, 0.016, axis="x", n=14); [k.box("black", (0.010, 0.013, 0.040), (0.020, 0, 0), (60 * j, 0, 0), bev=0.004) for j in range(3)]; k.turn(Matrix.Translation((s * 0.2360, 0.612, 0.547)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, "Z"), i0)
        k.rod("steel", (s * 0.212, 0.945, 0.935), (s * 0.236, 0.945, 0.935), 0.0045, 8)
    k.tube("black", [(0.2380, 0.930, 0.920), (0.2400, 0.700, 0.652), (0.2320, 0.430, 0.335), (0.170, 0.190, 0.250), (0.080, 0.100, 0.246)], 0.0028, 6, smooth=5); k.box("black", (0.030, 0.008, 0.016), (0.231, 0.470, 0.383), (-49, 0, 0), bev=0.002)          # cable of the bail
    # the rope: runs from the engine through a guide on the right leg; the moving piece slides along the same line
    a = Vector((-0.080, 0.072, 0.296)); g = Vector((-0.207, 0.700, 0.662)); d = (g - a).normalized(); L = (g - a).length; k.rod("aged_white", a, g, 0.0019, 6); k.lathe("steel", [(0.0060, -0.003), (0.0100, -0.0022), (0.0110, 0), (0.0100, 0.0022), (0.0060, 0.003), (0.0050, 0), (0.0060, -0.003)], g, tuple(DEG(v) for v in Vector((0, 0, 1)).rotation_difference(d).to_euler()), n=16); k.rod("steel", g + Vector((-0.010, 0, 0)), g + Vector((-0.030, 0.004, 0)), 0.0035, 7)
    rot = (-DEG(math.acos(d.z)), 0, DEG(math.atan2(-d.x, d.y))); st_ = k.child("mower_starter", g + d * 0.004, rot); st_.rod("aged_white", (0, 0, 0.004), (0, 0, -L + 0.012), 0.00205, 6); st_.cyl("black", 0.0085, 0.022, (0, 0, 0.0), n=12, r2=0.0120); st_.lathe("black", [(0, -0.050), (0.0085, -0.050), (0.0115, -0.045), (0.0105, -0.020), (0.0125, 0), (0.0105, 0.020), (0.0115, 0.045), (0.0085, 0.050), (0, 0.050)], (0, 0, 0.031), axis="x", n=16)
    st_.col((0.104, 0.028, 0.034), (0, 0, 0.026)); st_.joint(joint="slide", axis="z", min=0, max=0.55, name="starter rope", feel="generic", mass=0.4, friction=1.0, damping=2.0, spring=22, part="mower_starter")
    e = Vector((0, 0.061, 0.071)); f = RAD(40); u = Vector((0, e.y * math.cos(f) - e.z * math.sin(f), e.y * math.sin(f) + e.z * math.cos(f)))          # open = 40 degrees in front of the bar
    b = k.child("mower_bail", (0, 0.945, 0.935)); q = lambda x, t: (x, u.y * t, u.z * t); b.bars("black_enamel", [(-0.2075, 0, 0), q(-0.2075, 0.70), q(-0.168, 1.0), q(0.168, 1.0), q(0.2075, 0.70), (0.2075, 0, 0)], 0.0045, 9, 0.022); b.col((0.36, 0.016, 0.016), q(0, 1.0))
    b.joint(joint="hinge", axis="-x", min=0, max=26, name="safety bar", feel="generic", mass=0.25, friction=0.6, damping=0.5, part="mower_bail")
    p = k.child("mower_primer", (-0.152, -0.0595, 0.250)); p.lathe("red", [(0, 0.0095), (0.006, 0.0088), (0.0100, 0.0060), (0.0115, 0.0), (0, 0.0)], axis="y", n=18); p.col((0.024, 0.010, 0.024), (0, -0.005, 0)); p.joint(joint="press", axis="y", depth=0.006, name="primer bulb", feel="button", part="mower_primer"); k.cyl("black", 0.0150, 0.0040, (-0.152, -0.0575, 0.250), axis="y", n=20)
    # bag: cloth on a wire frame, half full, so it hangs down in the middle
    def bag(y, w, z0, z1, r_): return [(x, y, (z0 + z1) / 2 + z) for x, z in hl.rounded_rect(w, z1 - z0, r_, 5)]
    B = [bag(0.386, 0.360, 0.205, 0.405, 0.030), bag(0.392, 0.396, 0.186, 0.424, 0.050), bag(0.470, 0.410, 0.158, 0.436, 0.066), bag(0.600, 0.408, 0.128, 0.432, 0.074), bag(0.720, 0.400, 0.122, 0.418, 0.072), bag(0.800, 0.384, 0.132, 0.394, 0.064), bag(0.836, 0.350, 0.158, 0.366, 0.050), bag(0.842, 0.280, 0.200, 0.330, 0.030)]
    k.loft("#charcoal_cloth", [hl.catmull(s_, 2, True) for s_ in B], angle=70); wob = lambda P: P + np.stack([0.006 * noise(P, 9, 3), 0 * P[:, 0], 0.006 * noise(P, 8, 5)], 1); k.bend(wob, 1, 70)
    k.box("black", (0.386, 0.010, 0.250), (0, 0.376, 0.298), (-4, 0, 0), bev=0.004); k.rod("steel", (-0.205, 0.372, 0.424), (0.205, 0.372, 0.424), 0.0040, 8)                                                         # rear door
    k.bars("black", [(-0.060, 0.560, 0.436), (-0.056, 0.560, 0.468), (0.056, 0.560, 0.468), (0.060, 0.560, 0.436)], 0.0070, 10, 0.02); i0 = len(k.parts); k.stick("#haldane", (0, 0, 0), k=1.15); k.turn(Matrix.Translation((0.02, 0.8505, 0.270)) @ Matrix.Rotation(math.pi, 4, "Z"), i0)
    # grass of last Saturday
    k.blades([(0.170, -0.215, TOP - 0.001, 0.045, 26), (-0.205, -0.075, TOP - 0.001, 0.036, 22), (0.045, 0.175, TOP, 0.080, 42), (-0.130, 0.205, TOP, 0.050, 26), (0.195, 0.150, TOP - 0.001, 0.045, 24), (-0.075, -0.285, TOP - 0.001, 0.035, 10)])
    k.blades([(0.10, 0.62, 0.4300, 0.050, 5), (-0.05, 0.560, 0.4320, 0.030, 4)], flat=0.12)
    # what carries and what is touched
    for nm, at, R in (("mower_wheel_fl", (WX, FY, FR), FR), ("mower_wheel_fr", (-WX, FY, FR), FR), ("mower_wheel_rl", (WX, RY, RR), RR), ("mower_wheel_rr", (-WX, RY, RR), RR)): _wheel(k, nm, at, R)
    k.col((0.500, 0.640, 0.108), (0, -0.015, 0.117)); k.col((0.235, 0.260, 0.155), (0, -0.090, 0.248)); k.col((0.100, 0.168, 0.110), (0.184, 0.004, 0.245)); k.col((0.074, 0.098, 0.115), (-0.152, -0.010, 0.248)); k.col((0.390, 0.450, 0.290), (0, 0.610, 0.280))
    n = math.degrees(math.atan2(0.770, 0.665))
    for s in (-1, 1): k.col((0.025, math.hypot(0.665, 0.770), 0.025), (s * 0.220, 0.632, 0.573), (n, 0, 0))
    k.col((0.440, 0.034, 0.034), (0, 1.006, 1.006))
    k.done(31.0, "metal", "lawn mower", rest=None, com=(0.0, 0.05, 0.200), behavior="mower", friction=0.7)

build = one(mower, "mower")
