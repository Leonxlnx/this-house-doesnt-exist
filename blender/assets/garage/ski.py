"""Winter things. kind: pair (who = mark | kid: two skis base to base with two straps, 1.60 or 1.20 long), poles (two, tied), boot (side = -1 right | 1 left, who = mark | jess), rack (board with pegs on the wall).
pair and poles stand on the floor and lean against the wall between the pegs: origin at the tail on the floor, place rot=(-LEAN[0], 0, yaw) with the origin LEAN[1][who] in front of the wall.
rack: origin on the wall, middle of the board. GAPS = middle of the three gaps between the pegs; its height above the floor: RACK_Z."""
from garage_common import *
META = {"id": "ski", "size": [0.12, 0.15, 1.60], "room": ROOM}
LEAN = (5.0, {"mark": 0.201, "kid": 0.166, "poles": 0.120})          # tip (0.0595 behind the middle) on the wall: L sin 5 + 0.0595 cos 5, 2 mm air
RACK_Z, GAPS = 1.020, (-0.235, 0.020, 0.265)
LEN = {"mark": 1.60, "kid": 1.20}; TOP = {"mark": "#ski_a", "kid": "#ski_b"}

def _ski(k, who):
    """One ski: base on y = 0, top to -Y, tail at z = 0."""
    L = LEN[who]; f = 1.0 if who == "mark" else 0.88; sw, st, sb = 0.46 * L, L - 0.110, 0.07 * L
    def w(s):
        if s > st: return max(0.118 * f * (1 - min(1, (s - st) / (L - st)) ** 2.3) ** 0.5, 0.018)
        if s >= sw: return f * (0.074 + 0.044 * ((s - sw) / (st - sw)) ** 2)
        return f * (0.074 + 0.026 * min(1, (sw - s) / (sw - sb)) ** 2) * (0.80 if s < 0.004 else 0.95 if s < 0.02 else 1)
    c = lambda s: 0.0006 + (0.052 * ((s - L + 0.24) / 0.24) ** 2 if s > L - 0.24 else 0) + (0.010 * ((0.10 - s) / 0.10) ** 2 if s < 0.10 else 0); th = lambda s: 0.0070 + 0.0070 * math.exp(-((s - 0.47 * L) / (0.28 * L)) ** 2)
    S = [0, 0.008, 0.03, 0.06, 0.10] + [0.10 + (L - 0.35) * i / 12 for i in range(1, 13)] + [L - q for q in (0.21, 0.17, 0.135, 0.105, 0.075, 0.048, 0.026, 0.011, 0.003, 0.0)]
    k.loft("#ptex", [[(-w(s) / 2, -c(s), s), (w(s) / 2, -c(s), s), (w(s) / 2, -c(s) - 0.6 * th(s), s), (w(s) / 2 - 0.002, -c(s) - th(s), s), (-w(s) / 2 + 0.002, -c(s) - th(s), s), (-w(s) / 2, -c(s) - 0.6 * th(s), s)] for s in S], angle=40)
    P, F, UV = [], [], []
    for s in S: q = max(w(s) / 2 - 0.0024, 0.004); P += [(-q, -c(s) - th(s) - 0.0004, s), (q, -c(s) - th(s) - 0.0004, s)]
    for i in range(len(S) - 1):
        v = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]; F.append(v); UV += [(0.5 + P[j][0] / 0.122, P[j][2] / L) for j in v]
    k.keep(np_mesh("p", P, F, UV, None), TOP[who], "cover", dens=0.0)
    y = -c(sw) - th(sw); m = 0.47 * L; g, a = ("#graphite", "#orange") if who == "mark" else ("aged_white", "#teal"); h = 0.5 * (0.315 if who == "mark" else 0.250)
    k.box("black", (0.060, 0.014, 2 * h + 0.10), (0, y - 0.007, m), bev=0.003); k.box(g, (0.062, 0.044, 0.078), (0, y - 0.034, m + h + 0.028), bev=0.010, segs=3); k.box(a, (0.030, 0.006, 0.046), (0, y - 0.0575, m + h + 0.030), bev=0.002); k.box(g, (0.066, 0.018, 0.020), (0, y - 0.040, m + h - 0.016), bev=0.005)
    k.box(g, (0.054, 0.046, 0.095), (0, y - 0.034, m - h - 0.036), bev=0.010, segs=3); k.box(a, (0.036, 0.010, 0.070), (0, y - 0.0595, m - h - 0.052), (-14, 0, 0), bev=0.003); k.box("steel", (0.044, 0.030, 0.006), (0, y - 0.044, m - h + 0.016), bev=0.001, segs=1)
    for s in (-1, 1): k.bars("steel", [(s * 0.030, y - 0.006, m - 0.040), (s * 0.0445, y - 0.006, m - 0.055), (s * 0.0445, y - 0.003, m + 0.055)], 0.0021, 6, 0.006); k.box("black", (0.009, 0.010, 0.036), (s * 0.0450, y - 0.002, m + 0.068), bev=0.002)          # brake
    return y

def pair(k, who="mark", **_):
    L = LEN[who]; i0 = len(k.parts); _ski(k, who); k.turn(Matrix.Rotation(math.pi, 4, "Z"), i0); y = _ski(k, who)
    for q in (0.20, 0.755): t = 0.0170; wd = (0.088 if q < 0.5 else 0.094) * (1 if who == "mark" else 0.90); k.box("black", (wd + 0.006, 2 * t + 0.006, 0.030), (0, 0, q * L), bev=0.004, segs=2); k.box("grey", (0.030, 0.010, 0.034), (0.012, -t - 0.006, q * L), bev=0.002)          # straps with a clip
    k.col((0.104, 0.034, L - 0.10), (0, 0, (L - 0.10) / 2)); k.col((0.066, 0.146, 0.46 if who == "mark" else 0.38), (0, 0, 0.47 * L - 0.01)); k.col((0.080, 0.118, 0.070), (0, 0, L - 0.036))
    k.done(*((5.6, "wood", "skis") if who == "mark" else (3.1, "wood", "kid's skis")), heavy=True, friction=0.8)

def poles(k, L=1.15, **_):
    for s in (-1, 1):
        a, b = Vector((s * 0.0330, 0, 0.0)), Vector((s * 0.0190, 0.004 * s, L)); q = lambda t: tuple(a + (b - a) * t); k.rod("steel", q(0.0), q(0.045), 0.0030, 8); k.tube("#snow_blue", [q(0.040), q(0.5), q(0.92)], 0.0075, 12, scale=[0.66, 0.95, 1.05])
        k.lathe("black", [(0.0070, 0.0), (0.0310, 0.003), (0.0320, 0.005), (0.0300, 0.007), (0.0110, 0.010), (0.0090, 0.026), (0.0070, 0.026), (0.0070, 0.0)], q(0.055), n=20)
        k.lathe("black", [(0, 0), (0.0110, 0), (0.0125, 0.010), (0.0145, 0.035), (0.0130, 0.060), (0.0145, 0.090), (0.0170, 0.105), (0.0160, 0.118), (0, 0.121)], q(1 - 0.121 / L), n=16)
        g = Vector(q(1.0)) + Vector((0, 0, -0.022)); k.sweep("black", [tuple(g + Vector(v)) for v in ((0, -0.014, 0.0), (s * 0.010, -0.032, -0.030), (s * 0.026, -0.036, -0.110), (s * 0.014, -0.030, -0.175), (s * 0.002, -0.028, -0.110), (s * 0.002, -0.026, -0.030))], [(-0.0080, -0.0008), (0.0080, -0.0008), (0.0080, 0.0008), (-0.0080, 0.0008)], smooth=4, closed=True, up=(1, 0, 0))          # wrist strap
    k.box("black", (0.066, 0.022, 0.022), (0, 0, L * 0.60), bev=0.004); k.col((0.080, 0.022, L), (0, 0, L / 2)); k.col((0.120, 0.060, 0.012), (0, 0, 0.0665)); k.done(0.55, "metal", "ski poles", heavy=True, friction=0.8)

def boot(k, side=1, who="mark", **_):
    c, l = ("#graphite", "#orange") if who == "mark" else ("aged_white", "#teal"); f = 1.0 if who == "mark" else 0.90; i0 = 0
    k.box("black", (0.070, 0.105, 0.020), (0, -0.103, 0.010), bev=0.004); k.box("black", (0.068, 0.095, 0.020), (0, 0.095, 0.010), bev=0.004); k.box("black", (0.056, 0.100, 0.012), (0, -0.003, 0.016), bev=0.003)
    sec = lambda y, w, z0, z1: [(x, y, (z0 + z1) / 2 + z) for x, z in hl.rounded_rect(w, z1 - z0, min(w, z1 - z0) * 0.36, 4)]
    k.loft(c, [sec(*q) for q in ((-0.153, 0.034, 0.028, 0.056), (-0.147, 0.072, 0.019, 0.074), (-0.112, 0.097, 0.017, 0.091), (-0.055, 0.102, 0.017, 0.111), (0.0, 0.093, 0.017, 0.148), (0.050, 0.086, 0.017, 0.172), (0.100, 0.082, 0.017, 0.172), (0.130, 0.066, 0.020, 0.158), (0.139, 0.036, 0.038, 0.128))], angle=70)
    cy = lambda z: 0.060 - (z - 0.135) * 0.21; ring = lambda w, d, z: ring_xy(w, d, z, None, 5, 0, cy(z))
    k.loft(c, [ring(*q) for q in ((0.088, 0.124, 0.118), (0.099, 0.142, 0.150), (0.106, 0.150, 0.220), (0.112, 0.156, 0.300), (0.111, 0.156, 0.336), (0.101, 0.146, 0.336), (0.098, 0.142, 0.290))], angle=60)
    k.loft("black", [ring(*q) for q in ((0.095, 0.139, 0.285), (0.100, 0.145, 0.350), (0.095, 0.140, 0.358), (0.082, 0.126, 0.352), (0.076, 0.116, 0.300), (0.066, 0.100, 0.215))], angle=70); k.box("black", (0.058, 0.016, 0.100), (0, cy(0.350) - 0.056, 0.350), (-12, 0, 0), bev=0.006, segs=3)          # liner with its tongue
    for z in (0.195, 0.268): y = cy(z) - (0.104 if z < 0.2 else 0.106) * 0.72; k.box(l, (0.066, 0.010, 0.018), (side * 0.010, y - 0.006, z), (-12, 0, side * 6), bev=0.003); k.box("steel", (0.020, 0.012, 0.024), (side * 0.046, y + 0.006, z), (-12, 0, side * 34), bev=0.003)
    for y, z, a in ((-0.078, 0.1040, 19), (-0.022, 0.1360, 37)): k.box(l, (0.070, 0.017, 0.010), (side * 0.006, y, z + 0.0035), (a, 0, 0), bev=0.003); k.box("steel", (0.018, 0.022, 0.012), (side * 0.043, y, z - 0.004), (a, side * 26, 0), bev=0.003)
    i0 = len(k.parts); k.sweep("black", [(x, y, 0.316) for x, y in [(0.0585 * math.sin(2 * math.pi * i / 20), cy(0.316) - 0.0805 * math.cos(2 * math.pi * i / 20)) for i in range(20)]], [(-0.0014, -0.0170), (0.0014, -0.0170), (0.0014, 0.0170), (-0.0014, 0.0170)], closed=True)          # velcro strap
    k.turn(Matrix.Diagonal((f, f, f, 1))); k.col((0.082 * f, 0.290 * f, 0.090 * f), (0, -0.005, 0.045 * f)); k.col((0.100 * f, 0.150 * f, 0.260 * f), (0, 0.030 * f, 0.215 * f)); k.done(1.9 * f, "plastic", "ski boot", heavy=True)

def rack(k, **_):
    k.board(0.800, 0.089, 0.019, (0, -0.0095, 0), "x", "@garage_lumber_old", face="edge")
    for g in GAPS:
        for s in (-1, 1): x = g + s * 0.0795; k.rod("ash", (x, -0.018, 0), (x, -0.172, 0.014), 0.0120, 14); k.col((0.024, 0.155, 0.024), (x, -0.095, 0.007), (-5, 0, 0))
    for x in (-0.365, 0.372): k.lathe("zinc_screw", [(0, 0.0010), (0.0036, 0.0007), (0.0042, 0), (0, 0)], (x, -0.0190, 0.010), (90, 0, 0), n=10)
    k.col((0.800, 0.019, 0.089), (0, -0.0095, 0)); k.static()

KINDS = {"pair": pair, "poles": poles, "boot": boot, "rack": rack}
build = assembler(KINDS)
