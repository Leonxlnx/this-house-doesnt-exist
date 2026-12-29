"""kind: leaf_rake, bow_rake, shovel (all three hang head up on the rail), rail (board with pairs of prongs on the wall), snow_shovel (stands on the floor and leans).
Hanging tools: origin = point on the face of the board behind the prongs, at the height where the prongs carry (FACE in front of the wall, WIRE above the middle of the prong). RAIL = (x on the board, kind).
snow_shovel: blade on the floor, front -Y (the hollow side); LEAN = (angle, origin in front of the wall, height of the origin above the floor)."""
from garage_common import *
META = {"id": "yard_tools", "size": [0.56, 0.12, 1.6], "room": ROOM}
FACE, WIRE, GAP = 0.019, 0.0060, 0.0450          # thickness of the board, half a prong, free width between two prongs
RAIL = ((-0.300, "leaf_rake"), (0.100, "shovel"), (0.425, "bow_rake"))
LEAN = (8.0, 0.243, -0.0076)                     # grip (y 0.045, z 1.40) on the wall: 1.40 sin 8 + 0.045 cos 8 = 0.2394; the lip (y -0.060) would hang 8.3 mm above the floor

def leaf_rake(k, **_):
    k.rod("ash", (0, 0, 0.055), (0, 0, -1.180), 0.0125, 14); k.rod("black", (0, 0, -1.182), (0, 0, -1.090), 0.0140, 14)
    k.lathe("bristle_green", [(0, 0.075), (0.016, 0.075), (0.020, 0.060), (0.0265, 0.020), (0.0265, 0.006), (0.0175, -0.050), (0.0160, -0.055), (0, -0.055)], n=20); k.extrude("bristle_green", [(-0.030, 0.050), (0.030, 0.050), (0.082, 0.150), (0.045, 0.165), (0, 0.170), (-0.045, 0.165), (-0.082, 0.150)], 0.0050, (0, 0.0025, 0), plane="xz", bev=0.0015)
    bent = {4: 9, 17: -6}                        # two tines that somebody stepped on
    for i in range(22):
        a = RAD(-39 + 78 * i / 21 + bent.get(i, 0) * 0.35); d = lambda r_, y=0.0: (r_ * math.sin(a), y, 0.020 + r_ * math.cos(a)); R = 0.425 - 0.018 * abs(i - 10.5) / 10.5; k.tube("bristle_green", [d(0.120), d(R - 0.045), d(R - 0.010, 0.008), d(R, 0.034)], 0.0030, 4, scale=[1.1, 1.0, 0.9, 0.7])
    for r_ in (0.200, 0.300): k.sweep("bristle_green", [(r_ * math.sin(RAD(q)), -0.0030, 0.020 + r_ * math.cos(RAD(q))) for q in range(-38, 39, 4)], hl.rounded_rect(0.0040, 0.0110, 0.0015, 1), up=(0, -1, 0))
    k.col((0.054, 0.054, 0.075), (0, 0, 0.040)); k.col((0.020, 0.020, 1.17), (0, 0, -0.590)); k.col((0.300, 0.020, 0.160), (0, 0, 0.220)); k.col((0.500, 0.040, 0.110), (0, 0.010, 0.370))
    k.hung(0.85, "plastic", "leaf rake", (0, -0.019), settle=False, high=0.0)

def shovel(k, **_):
    k.rod("ash", (0, 0, 0.0), (0, 0, -1.100), 0.0165, 16); k.lathe("steel_dark", [(0, 0.100), (0.006, 0.098), (0.013, 0.070), (0.0190, 0.020), (0.0195, -0.170), (0.0175, -0.176), (0, -0.176)], n=20); k.rod("steel", (-0.021, 0, -0.120), (0.021, 0, -0.120), 0.0035, 8)
    prof = [(0.000, 0.196), (0.004, 0.208), (0.060, 0.214), (0.120, 0.212), (0.180, 0.194), (0.225, 0.160), (0.260, 0.112), (0.283, 0.060), (0.294, 0.016)]; S = []
    for z, w in prof:
        u = np.linspace(-1, 1, 11); bend = lambda v: -0.026 * v ** 2 * (w / 0.21) + 0.010 - 0.030 * (z / 0.294) ** 2; S.append([(v * w / 2, bend(v), z) for v in u] + [(v * w / 2, bend(v) + 0.0020, z) for v in u[::-1]])
    k.loft("steel_dark", S, angle=60)
    for s in (-1, 1): k.box("steel_dark", (0.074, 0.0200, 0.0024), (s * 0.063, -0.004, 0.0010), (0, 0, s * 9), bev=0.0008, segs=1)          # treads
    k.col((0.036, 0.036, 1.16), (0, 0, -0.520)); k.col((0.200, 0.030, 0.200), (0, 0.0, 0.100)); k.col((0.120, 0.026, 0.080), (0, -0.012, 0.240))
    k.hung(1.9, "metal", "shovel", (0, 0.0), settle=False, high=0.0)

def bow_rake(k, **_):
    k.rod("yellow", (0, 0, 0.0), (0, 0, -1.340), 0.0145, 14); k.rod("black", (0, 0, -1.342), (0, 0, -1.180), 0.0162, 14); k.lathe("steel_dark", [(0, 0.030), (0.010, 0.028), (0.0165, 0.010), (0.0175, -0.110), (0, -0.112)], n=16)
    for s in (-1, 1): k.tube("steel_dark", [(s * 0.004, 0, 0.012), (s * 0.075, 0, 0.022), (s * 0.150, 0, 0.055), (s * 0.196, 0, 0.128)], 0.0055, 8, smooth=4)
    k.box("steel_dark", (0.412, 0.0100, 0.0240), (0, 0, 0.134), bev=0.002)
    for i in range(14): x = -0.198 + 0.396 * i / 13; k.cyl("steel_dark", 0.0050, 0.066, (x, 0.003, 0.134), (0, 0, 180 + (3 if i == 9 else 0)), axis="y", n=6, r2=0.0024, bev=0.0004)          # teeth to the wall
    k.col((0.034, 0.034, 1.37), (0, 0, -0.655)); k.col((0.412, 0.070, 0.026), (0, 0.030, 0.134)); k.col((0.160, 0.012, 0.030), (0, 0, 0.030))
    k.hung(1.6, "metal", "garden rake", (0, 0.009), settle=False, high=0.0)

def rail(k, **_):
    W = 1.18; k.board(W, 0.089, FACE, (0.045, -FACE / 2, -0.030), "x", "@garage_lumber_old", face="edge"); k.col((W, FACE, 0.089), (0.045, -FACE / 2, -0.030))
    for x, _kind in RAIL:
        for s in (-1, 1):
            u = x + s * (GAP / 2 + WIRE); k.bars("zinc", [(u, -FACE + 0.001, 0), (u, -FACE - 0.118, 0), (u, -FACE - 0.128, 0.020)], WIRE, 10, 0.012); k.col((2 * WIRE, 0.125, 2 * WIRE), (u, -FACE - 0.0625, 0))
        k.box("zinc", (0.078, 0.0030, 0.046), (x, -FACE - 0.0015, 0), bev=0.0010, segs=1); k.bolt((x, -FACE - 0.0030, 0.0), 0.0050, axis="y")
    for x in (-0.480, 0.250): k.lathe("zinc_screw", [(0, 0.0010), (0.0036, 0.0007), (0.0042, 0), (0, 0)], (x, -FACE, -0.028), (90, 0, 0), n=10)
    k.static()

def snow_shovel(k, **_):
    c = "#snow_blue"; W = 0.455; S = []
    for z, y in ((0.000, -0.060), (0.030, -0.030), (0.080, 0.002), (0.150, 0.024), (0.230, 0.030), (0.310, 0.022), (0.350, 0.008), (0.360, 0.000)):          # a hollow blade, its sides stand forward
        g = 1 - 0.10 * (z / 0.36); X = [(-W / 2 * g, -0.026), (-W / 2 * g * 0.97, -0.004), (-W / 2 * g * 0.90, 0.0), (-W * 0.2, 0.0), (W * 0.2, 0.0), (W / 2 * g * 0.90, 0.0), (W / 2 * g * 0.97, -0.004), (W / 2 * g, -0.026)]; S.append([(x, y + e, z) for x, e in X] + [(x, y + e + 0.0040, z) for x, e in X[::-1]])
    k.loft(c, S, angle=40); k.box("#alu", (W * 0.94, 0.0022, 0.026), (0, -0.0462, 0.0162), (-45, 0, 0), bev=0.0006, segs=1)
    for x in (-0.150, -0.075, 0.075, 0.150): k.box(c, (0.008, 0.012, 0.240), (x, 0.031, 0.200), (4, 0, 0), bev=0.003)          # ribs on the back
    k.bars("#alu", [(0, 0.033, 0.200), (0, 0.048, 0.560), (0, 0.014, 0.960), (0, 0.036, 1.310)], 0.0135, 14, 0.25); k.box(c, (0.060, 0.030, 0.120), (0, 0.0400, 0.300), (2, 0, 0), bev=0.008, segs=3)
    k.cyl("black", 0.0165, 0.050, (0, 0.036, 1.285), n=16); k.bars("black", [(0, 0.036, 1.330), (-0.062, 0.036, 1.345), (-0.058, 0.036, 1.395), (0.058, 0.036, 1.395), (0.062, 0.036, 1.345), (0, 0.036, 1.330)], 0.0095, 10, 0.014)
    k.col((W * 0.92, 0.030, 0.150), (0, -0.012, 0.075), (-24, 0, 0)); k.col((W * 0.92, 0.030, 0.210), (0, 0.026, 0.250)); k.col((0.027, 0.034, 0.98), (0, 0.030, 0.830)); k.col((0.140, 0.020, 0.070), (0, 0.036, 1.370)); k.done(1.5, "plastic", "snow shovel", heavy=True, friction=0.9)

KINDS = {"leaf_rake": leaf_rake, "shovel": shovel, "bow_rake": bow_rake, "rail": rail, "snow_shovel": snow_shovel}
build = assembler(KINDS)
