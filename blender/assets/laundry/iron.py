"""Steam iron, Halvorn, blue and white, cold, standing on its heel with the cord wound around it, the plug beside it on the table. Origin: middle of the footprint, sole towards -Y when it stands (stand=True), tip up.
stand=False: lies on its sole, tip to -Y (for the board). Modelled lying: sole at z 0, tip at y -0.140, heel at y +0.140."""
import sys, math, random, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Matrix, Vector
META = {"id": "iron", "size": [0.180, 0.200, 0.290], "room": "f1_laundry"}
RAD = math.radians

def tear(w, y0, y1, z, n=22, heel=0.93, r=0.014, lift=0.0):
    """Outline of a sole at height z, tip at y0, heel at y1, counter-clockwise from the tip. lift raises the heel end."""
    L = y1 - y0; R = []
    for i in range(1, n + 1):
        t = (i / n) ** 1.35; k = 1 - (1 - min(t / 0.66, 1)) ** 2.05; k *= 1 - (1 - heel) * max(0, (t - 0.66) / 0.34) ** 1.6; R.append((w / 2 * k, y0 + (L - r) * t))
    x, y = R[-1]; R += [(x - r * (1 - math.cos(RAD(a))), y + r * math.sin(RAD(a))) for a in (22, 45, 68, 90)]; P = [(0.0, y0)] + R + [(0.0, y1)] + [(-a, b) for a, b in R[::-1]]
    return [(a, b, z + lift * max(0, (b - y0) / L - 0.35)) for a, b in P]

RC, HEEL = 0.0032, 0.14255                        # radius of the cord; the table when the iron stands (modelled lying, so "down" is +y)
# what the cord is wound around, seen from the heel: sole, its rounded edges, then straight over to the handle (x, z), counter-clockwise from the top of the handle
RIM = [(0.0, 0.1515), (-0.0190, 0.1490), (-0.0262, 0.1400), (-0.0420, 0.0940), (-0.0585, 0.0440), (-0.0630, 0.0220), (-0.0615, 0.0030), (-0.0540, -0.0036), (0.0, -0.0040), (0.0540, -0.0036), (0.0615, 0.0030), (0.0630, 0.0220), (0.0585, 0.0440), (0.0420, 0.0940), (0.0262, 0.1400), (0.0190, 0.1490)]

def cable():
    """The cord as somebody wound it in a hurry: three turns and a quarter, tight over the sole, each at another slant so that they cross on the sides, hanging a little between sole and handle; the end falls to the table and lies there in a bow."""
    n = len(RIM); L = [0.0]
    for k in range(n): L.append(L[-1] + math.dist(RIM[k], RIM[(k + 1) % n]))
    def rim(t):
        q = (t % 1.0) * L[-1]; k = next(i for i in range(n) if L[i + 1] >= q - 1e-12); f = (q - L[k]) / (L[k + 1] - L[k]); a, b = RIM[k], RIM[(k + 1) % n]; return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
    #        middle height, slant towards the sole, slant sideways, sag of the free sides, how far this turn stands off (it lies on the ones below)
    T = [(0.0960, 0.0100, 0.0040, 0.0040, 0.0), (0.0800, -0.0130, -0.0080, 0.0070, 0.0012), (0.0900, 0.0060, 0.0110, 0.0050, 0.0062), (0.0660, 0.0080, -0.0060, 0.0050, 0.0010)]; Q = [(0.0140, 0.1220, 0.1500), (0.0110, 0.1240, 0.1545)]; m = 32; turns = 3.27
    for i in range(2, int(turns * m) + 1):
        t = i / m; k = int(t); f = t - k; g = 0.0 if f < 0.72 else (f - 0.72) / 0.28; g = g * g * (3 - 2 * g); A, B = T[k], T[min(k + 1, 3)]; y0, sl, sd, sag, off = (u + (v - u) * g for u, v in zip(A, B)); x, z = rim(f); a = 2 * math.pi * f; free = math.sin(math.pi * min(1, max(0, (z - 0.030) / 0.110))) if abs(x) > 0.022 else 0.0
        r = math.hypot(x, z - 0.066); x, z = x * (1 + off / r), 0.066 + (z - 0.066) * (1 + off / r); Q.append((x, y0 - sl * math.cos(a) + sd * math.sin(a) + sag * free, z))
    P = [q for q in hl.catmull(Q, 3)]; out = [0.0] * len(P)               # where a turn meets one below it, it goes over it
    for _ in range(4):
        for i in range(40, len(P)):
            for k in range(0, i - 36):
                d = math.dist(P[i], P[k])
                if d < 2 * RC + 0.0002: x, y, z = P[i]; r = math.hypot(x, z - 0.066); e = (2 * RC + 0.0003 - d) * 1.2; out[i] += e; P[i] = (x * (1 + e / r), y, 0.066 + (z - 0.066) * (1 + e / r))
    for i, (x, y, z) in enumerate(P):
        w = [max(0.0, 1 - abs(j) / 7) * out[i + j] for j in range(-6, 7) if 0 <= i + j < len(P)]; e = max(w) - out[i]; r = math.hypot(x, z - 0.066); P[i] = (x * (1 + e / r), y, 0.066 + (z - 0.066) * (1 + e / r))
    Q = P[::2]; x, y, z = Q[-1]; f = HEEL - RC - 0.0002                             # leaves the side of the sole, falls, lies on the table
    Q += [(-0.0690, y + 0.018, 0.0300), (-0.0810, 0.1200, 0.0170), (-0.0950, f - 0.0010, 0.0010), (-0.1060, f, -0.0180), (-0.0980, f, -0.0420), (-0.0760, f, -0.0560), (-0.0480, f, -0.0600), (-0.0260, f, -0.0560)]
    return hl.catmull(Q, 2)

def build(ctx, seed=0, stand=True, cord=True):
    r = random.Random(seed); P = []; sk = lambda secs, mat, c0=True, c1=True, ang=50: P.append(ac.skin(ctx, "iron", secs, mat, cap0=c0, cap1=c1, angle=ang))
    # sole plate with its bevel, dark gap, white skirt, blue body that narrows, clear tank in the nose
    sk([tear(0.112, -0.1360, 0.1310, 0.0), tear(0.1150, -0.1390, 0.1330, 0.0022), tear(0.1150, -0.1390, 0.1330, 0.0060)], "laundry_mud_sole")
    sk([tear(0.1080, -0.1310, 0.1290, 0.0058), tear(0.1080, -0.1310, 0.1290, 0.0100)], "laundry_mud_void", False, False)
    sk([tear(0.1130, -0.1350, 0.1370, 0.0092), tear(0.1165, -0.1365, 0.1400, 0.0120), tear(0.1165, -0.1345, 0.1400, 0.0200), tear(0.1130, -0.1290, 0.1395, 0.0290), tear(0.1040, -0.1180, 0.1385, 0.0370), tear(0.1000, -0.1130, 0.1380, 0.0390)], "laundry_mud_hdpe")
    sk([tear(0.0990, -0.1120, 0.1370, 0.0386), tear(0.0960, -0.1070, 0.1370, 0.0430), tear(0.0860, -0.0960, 0.1365, 0.0540, lift=0.006), tear(0.0720, -0.0820, 0.1355, 0.0630, lift=0.012), tear(0.0540, -0.0640, 0.1300, 0.0690, lift=0.014), tear(0.0360, -0.0440, 0.1200, 0.0710, lift=0.014)], "laundry_mud_iron_blue")
    # steam holes: a row along both edges, a second one in the front half, five in the tip
    half = lambda y: 0.0575 * (1 - (1 - min((y + 0.139) / 0.272 / 0.66, 1)) ** 2.05); H = [(s_ * (half(y) - 0.0125), y) for y in (-0.098 + 0.0155 * k for k in range(12)) for s_ in (-1, 1)] + [(s_ * (half(y) - 0.0235), y + 0.0078) for y in (-0.082 + 0.0155 * k for k in range(6)) for s_ in (-1, 1)] + [(0, -0.121), (0, -0.108), (0, -0.094), (0, -0.079), (0, -0.063)]
    for x, y in H: P.append(hl.lathe("iron", [(0, 0), (0.0019, 0), (0.0019, 0.0003), (0, 0.0003)], (x, y, -0.00012), ctx.mat("laundry_mud_void"), None, 8))
    # handle: front post leans forward, back runs into the heel
    path = hl.fillet_path([(0, -0.0480, 0.0600), (0, -0.0620, 0.1160), (0, 0.0300, 0.1330), (0, 0.1120, 0.1240), (0, 0.1190, 0.0660)], 0.030, 8); n = len(path) - 1
    P.append(hl.sweep("iron", path, hl.rounded_rect(0.0360, 0.0250, 0.0115, 5), (0, 0, 0), ctx.mat("laundry_mud_hdpe"), None, up=(0, 0, 1), scale=[1.0 + 0.22 * abs(i / n - 0.5) ** 1.4 * 2 for i in range(n + 1)]))
    grip = [p for p in path if -0.045 < p[1] < 0.100 and p[2] > 0.10]
    P.append(hl.sweep("iron", grip, hl.rounded_rect(0.0385, 0.0275, 0.0125, 5), (0, 0, 0), ctx.mat("k_plastic_grey"), None, up=(0, 0, 1)))
    # steam keys and slider in front on the handle, spray nose with the filler cap, dial under the handle
    for x, m in ((-0.0085, "laundry_mud_iron_blue"), (0.0085, "laundry_mud_iron_blue")): P.append(hl.box("iron", (0.0140, 0.0200, 0.0080), (x, -0.0520, 0.1350), ctx.mat(m), None, 0.0030, 3, rot=(10, 0, 0)))
    P.append(ac.skin(ctx, "iron", [ac.along_y(ac.egg(w, h, y, 0, z, 20, 2.4)) for y, w, h, z in ((-0.1080, 0.0120, 0.0120, 0.0560), (-0.1050, 0.0180, 0.0170, 0.0570), (-0.0820, 0.0300, 0.0260, 0.0640), (-0.0560, 0.0340, 0.0300, 0.0700))], "laundry_mud_hdpe", cap1=False)); P.append(hl.cyl("iron", 0.0032, 0.0012, (0, -0.1078, 0.0560), ctx.mat("laundry_mud_void"), None, 0, 14, axis="y"))
    # white collar that carries the words, sunk into the blue body (its top is at 0.0727 here), the dial in the middle points to min
    P.append(hl.lathe("iron", [(0.0222, 0), (0.0222, 0.0088), (0.0214, 0.0096), (0, 0.0096)], (0, 0.0330, 0.0662), ctx.mat("k_plastic_white"), None, 44)); P.append(lm.prints(ctx, "iron", [("iron_ring", 0, 0, 0, 0.98)], None, (0, 0.0330, 0.07595), (-90, 0, 0)))
    P.append(hl.lathe("iron", [(0.0118, 0), (0.0120, 0.0010), (0.0116, 0.0066), (0.0108, 0.0080), (0.0090, 0.0084), (0, 0.0084)], (0, 0.0330, 0.0758), ctx.mat("laundry_mud_iron_blue"), None, 40)); a = RAD(-130); P.append(hl.box("iron", (0.0014, 0.0062, 0.0004), (0.0070 * math.sin(a), 0.0330 + 0.0070 * math.cos(a), 0.0843), ctx.mat("k_plastic_white"), None, 0, rot=(0, 0, 130)))
    P.append(hl.cyl("iron", 0.0045, 0.0016, (0, 0.0640, 0.0748), ctx.mat("k_silicone_red"), None, 0.0005, 16)); P.append(hl.box("iron", (0.0900, 0.0060, 0.0700), (0, 0.1370, 0.0480), ctx.mat("k_plastic_grey"), None, 0.0026, 3))
    for x in (-0.034, 0.034): P.append(hl.box("iron", (0.0140, 0.0030, 0.0560), (x, 0.1410, 0.0500), ctx.mat("k_rubber_black"), None, 0.0012))
    for s in (-1, 1):                        # name on both flanks, following them
        P.append(lm.prints(ctx, "iron", [("iron_name", 0, 0, 0, 1.05)], None, (s * 0.0420, 0.0620, 0.0560), (-34, 0, 90 * s)))
    if cord:
        c = "k_plastic_grey"; P.append(hl.tube("iron", [(0.0100, 0.1080, 0.1240), (0.0120, 0.1180, 0.1380), (0.0140, 0.1220, 0.1500)], 0.0052, mat=ctx.mat("k_rubber_black"), n=12, scale=[1.25, 1.0, 0.8])); q = cable(); P.append(hl.tube("iron", q, RC, mat=ctx.mat(c), n=8))
        # plug: lies on the table in front of the sole
        a = Vector(q[-1]); d = (a - Vector(q[-2])); d.y = 0; d.normalize(); w = math.degrees(math.atan2(d.x, d.z)); at = lambda u, v=0.0: (a.x + d.x * u + d.z * v, HEEL - 0.0070, a.z + d.z * u - d.x * v); P.append(hl.box("iron", (0.0190, 0.0140, 0.0300), at(0.0130), ctx.mat(c), None, 0.0035, 3, rot=(0, w, 0)))
        for v in (-0.0063, 0.0063): P.append(hl.box("iron", (0.0014, 0.0062, 0.0170), at(0.0360, v), ctx.mat("k_brass"), None, 0.0004, rot=(0, w, 0)))
    o = ac.one(P, "iron")
    if stand: o.data.transform(Matrix.Translation((0, -0.0680, 0.14255)) @ Matrix.Rotation(RAD(-90), 4, "X"))
    ctx.col(o, *(((0.116, 0.144, 0.180), (0, 0.0040, 0.090)) if stand else ((0.116, 0.180, 0.144), (0, 0.050, 0.072))))
    ctx.col(o, *(((0.060, 0.070, 0.090), (0, -0.032, 0.225)) if stand else ((0.060, 0.090, 0.070), (0, -0.085, 0.036)))); ctx.fx("nozzle", {"fx": "nozzle"}, (0, -0.0120, 0.2510) if stand else (0, -0.1085, 0.0560), o, (-90, 0, 0) if stand else (0, 0, 0)); kc.prop(ctx, o, 1.25, "metal", "iron", "compound", part="iron", behavior="sprayer", jet="trigger", grip={"rot": [90, 0, 180] if stand else [0, 0, 180]}); return o          # the spray key is a small pump: it works cold, too
