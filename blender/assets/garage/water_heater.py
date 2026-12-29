"""Gas water heater "Tarrow 50" on a stand of timber: 50 gallons, pan, burner door, gas valve with a dial, relief valve with its pipe, copper pipes with a shut-off and an expansion tank, vent pipe up to the ceiling.
Origin: middle of the stand on the floor, front -Y. Stand 0.62 x 0.62, all together 3.15 high (up = height of the ceiling above the floor). The gas riser needs a wall 0.40 to its left (x = -0.40).
Parts: heater_dial (rotary, 0 to 270, four clicks), heater_shutoff (rotary, 0 open, 90 closed), heater_gas (rotary, 0 open, 90 closed). app/src/behaviors/water_heater.js: the burner comes on now and then."""
from garage_common import *
META = {"id": "water_heater", "size": [0.74, 0.66, 3.15], "room": ROOM}
R, Z0, Z1 = 0.270, 0.535, 1.900          # jacket, its lower and upper edge

def water_heater(k, up=3.148, **_):
    lum, w = "@garage_lumber", "@garage_heater"
    # stand: four posts, rails, a plywood top (the code asks for 18 inches above a garage floor)
    for sx in (-1, 1):
        for sy in (-1, 1): k.box(lum, (0.089, 0.038, 0.436), (sx * 0.2655, sy * 0.291, 0.2185), bev=0.0025, grain="z")
        k.board(0.544, 0.089, 0.038, (sx * 0.291, 0, 0.392), "y", lum, face="edge")
    for sy in (-1, 1): k.board(0.442, 0.089, 0.038, (0, sy * 0.291, 0.392), "x", lum, face="edge")
    k.box("@k_plywood", (0.624, 0.624, 0.019), (0, 0, 0.4465), bev=0.001, segs=1, grain="x")
    k.lathe("#galv", [(0, 0.4565), (0.296, 0.4565), (0.300, 0.460), (0.305, 0.505), (0.308, 0.507), (0.3085, 0.505), (0.303, 0.4590), (0.297, 0.4550), (0, 0.4550)], n=44)          # pan; no drop in it
    for a in (30, 150, 270): k.cyl("steel_dark", 0.020, Z0 - 0.456, (0.215 * math.cos(RAD(a)), 0.215 * math.sin(RAD(a)), 0.4565), n=12, r2=0.028)
    # tank
    k.lathe(w, [(0, Z0), (R - 0.008, Z0), (R, Z0 + 0.007), (R, Z1 - 0.010), (R - 0.004, Z1 - 0.003), (R - 0.011, Z1), (0, Z1 + 0.002)], n=56)
    for z in (0.700, 1.852): k.lathe("steel_dark", [(R - 0.001, z - 0.0016), (R + 0.0003, z - 0.0016), (R + 0.0003, z + 0.0016), (R - 0.001, z + 0.0016), (R - 0.001, z - 0.0016)], n=56)          # seams of the jacket
    k.wrap("#energy", R + 0.0005, 0.175, (0, 0, 1.150), 20.0, 48.1, 8); k.wrap("#warning", R + 0.0005, 0.136, (0, 0, 1.190), -51.0, -19.2, 8); k.wrap("#heater_badge", R + 0.0006, 0.039, (0, 0, 1.560), -13.8, 13.8, 8); k.lay("%dust", (-0.120, 0.120, Z1 + 0.0024), 20, w=0.170)
    # burner door, gas valve with the dial, thermopile lines
    k.box("steel_dark", (0.230, 0.034, 0.120), (0, -0.2560, 0.620), bev=0.003); k.box("@garage_heater", (0.244, 0.006, 0.136), (0, -0.2755, 0.622), bev=0.003); [k.bolt((s * 0.108, -0.2785, 0.622), 0.0055, axis="y") for s in (-1, 1)]
    k.box("aged_white", (0.112, 0.078, 0.120), (0, -0.3060, 0.790), bev=0.010, segs=3); k.box("grey", (0.080, 0.006, 0.034), (0, -0.3465, 0.826), bev=0.002); k.cyl("green", 0.0030, 0.0030, (0.028, -0.3490, 0.826), axis="y", n=10); k.rod("steel_dark", (0.020, -0.300, 0.732), (0.020, -0.275, 0.660), 0.0030, 7); k.rod("#copper", (-0.022, -0.306, 0.732), (-0.022, -0.276, 0.655), 0.0040, 8)
    d = k.child("heater_dial", (0, -0.3455, 0.774)); d.cyl("red", 0.0290, 0.016, axis="y", n=24, bev=0.003); d.box("aged_white", (0.0040, 0.0010, 0.022), (0, -0.0163, 0.014), bev=0); [d.box("red", (0.0050, 0.010, 0.0050), (0.0285 * math.cos(a), -0.006, 0.0285 * math.sin(a)), (0, -DEG(a), 0), bev=0.0012, segs=1) for a in [2 * math.pi * i / 12 for i in range(12)]]
    d.col((0.060, 0.016, 0.060), (0, -0.008, 0)); d.joint(joint="rotary", axis="y", min=0, max=270, start=135, detents=[0, 90, 135, 180, 270], name="heater dial", feel="knob_click", part="heater_dial")
    # gas: from the valve to the left, drip leg, shut-off, yellow connector, up along the wall
    k.rod("steel_dark", (-0.050, -0.306, 0.790), (-0.150, -0.306, 0.790), 0.0110, 12); k.tube("yellow", [(-0.150, -0.306, 0.790), (-0.215, -0.312, 0.780), (-0.285, -0.300, 0.840), (-0.345, -0.270, 0.930), (-0.368, -0.250, 1.040)], 0.0095, 12, smooth=5)
    for at, ax in (((-0.150, -0.306, 0.790), "x"), ((-0.368, -0.250, 1.052), "z")): k.cyl("brass", 0.0145, 0.024, at, axis=ax, n=6, bev=0.0012, origin="center")
    k.rod("steel_dark", (-0.368, -0.250, 1.055), (-0.368, -0.250, up), 0.0107, 12); k.cyl("brass", 0.0170, 0.040, (-0.368, -0.250, 1.090), n=16, bev=0.003)
    for z in (1.60, 2.55): k.box("zinc", (0.0040, 0.040, 0.018), (-0.3975, -0.250, z), bev=0.0008, segs=1); k.box("zinc", (0.032, 0.0300, 0.014), (-0.3830, -0.250, z), bev=0.004)
    g = k.child("heater_gas", (-0.350, -0.250, 1.110)); g.box("yellow", (0.0040, 0.012, 0.075), (0.006, 0, 0.030), bev=0.0015); g.cyl("brass", 0.0060, 0.0090, (0, 0, 0), axis="x", n=8); g.col((0.012, 0.018, 0.080), (0.005, 0, 0.030)); g.joint(joint="rotary", axis="x", min=0, max=90, detents=[0, 90], name="gas valve", feel="generic", friction=1.6, mass=0.2, part="heater_gas")
    # relief valve on the right side, its pipe ends above the floor
    k.cyl("brass", 0.0140, 0.050, (R - 0.006, 0, 1.740), axis="x", n=12); k.box("brass", (0.030, 0.030, 0.034), (0.325, 0, 1.740), bev=0.006); k.box("steel", (0.0030, 0.012, 0.050), (0.342, 0, 1.770), (0, 24, 0), bev=0.001, segs=1); k.bars("#copper", [(0.325, 0, 1.730), (0.325, 0, 0.150)], 0.0110, 14); k.cyl("#copper", 0.0130, 0.026, (0.325, 0, 1.692), n=14)
    # water: hot on the left, cold on the right with shut-off and expansion tank
    for s in (-1, 1): k.cyl("brass", 0.0150, 0.044, (s * 0.102, 0.030, Z1 - 0.004), n=6, bev=0.0012); k.rod("#copper", (s * 0.102, 0.030, Z1 + 0.030), (s * 0.102, 0.030, up), 0.0111, 14); k.lathe("#copper", [(0.0110, 0.0), (0.0130, 0.0006), (0.0130, 0.027), (0.0110, 0.0276)], (s * 0.102, 0.030, (2.32, 2.41)[s > 0]), n=14)
    k.rod("black", (-0.102, 0.030, 1.965), (-0.102, 0.030, 2.300), 0.0205, 16); k.rod("black", (-0.102, 0.030, 2.350), (-0.102, 0.030, up - 0.03), 0.0205, 16)          # foam sleeve on the hot pipe, a gap at the coupling
    k.cyl("brass", 0.0190, 0.052, (0.102, 0.030, 2.070), n=16, bev=0.004); q = k.child("heater_shutoff", (0.102, 0.009, 2.096)); q.box("blue", (0.0150, 0.0040, 0.095), (0, -0.007, 0.040), bev=0.0015); q.cyl("steel", 0.0060, 0.0100, (0, 0, 0), axis="y", n=8); q.col((0.020, 0.014, 0.100), (0, -0.005, 0.040)); q.joint(joint="rotary", axis="y", min=0, max=90, detents=[0, 90], name="water valve", feel="generic", friction=1.6, mass=0.2, part="heater_shutoff")
    k.rod("#copper", (0.102, 0.030, 2.640), (0.268, 0.030, 2.640), 0.0111, 14); k.cyl("#copper", 0.0135, 0.040, (0.102, 0.030, 2.620), n=14); k.rod("#copper", (0.268, 0.030, 2.651), (0.268, 0.030, 2.560), 0.0111, 14); k.lathe("#ivory", [(0, 2.250), (0.050, 2.254), (0.088, 2.285), (0.101, 2.330), (0.102, 2.470), (0.088, 2.515), (0.050, 2.545), (0.016, 2.552), (0.016, 2.566), (0, 2.566)], (0.268, 0.030, 0), n=32); k.lathe("steel_dark", [(0.1015, 2.396), (0.1035, 2.398), (0.1035, 2.406), (0.1015, 2.408)], (0.268, 0.030, 0), n=32)
    # vent: draft hood on three feet, pipe in two pieces, collar at the ceiling
    for a in (90, 210, 330): k.box("#galv", (0.014, 0.0016, 0.070), (0.072 * math.cos(RAD(a)), 0.072 * math.sin(RAD(a)), Z1 + 0.034), (0, 0, a + 90), bev=0)
    k.lathe("#galv", [(0.092, 1.962), (0.094, 1.962), (0.0540, 2.036), (0.0520, 2.085), (0.0505, 2.085), (0.0520, 2.034), (0.092, 1.962)], n=36); k.lathe("#galv", [(0.0510, 2.060), (0.0515, 2.060), (0.0515, up), (0.0500, up), (0.0500, 2.060), (0.0510, 2.060)], n=36)
    for z in (2.070, 2.640): k.lathe("#galv", [(0.0510, z), (0.0535, z + 0.002), (0.0535, z + 0.010), (0.0510, z + 0.012)], n=36)
    k.lathe("#galv", [(0.0520, up - 0.001), (0.0980, up - 0.001), (0.0980, up - 0.003), (0.0560, up - 0.010), (0.0520, up - 0.016), (0.0520, up - 0.001)], n=36)
    # colliders
    k.col((0.624, 0.624, 0.456), (0, 0, 0.228))
    for i in range(3): k.col((2 * R * 0.966, 2 * R * 0.5, 1.440), (0, 0, 1.180), (0, 0, 60 * i))          # three crossed boxes = a cylinder with twelve corners
    k.col((0.112, 0.078, 0.120), (0, -0.306, 0.790)); k.col((0.026, 0.026, 1.6), (0.325, 0, 0.950)); k.col((0.024, 0.024, 2.0), (-0.368, -0.250, 2.05)); k.col((0.110, 0.110, up - 2.0), (0, 0, (up + 2.0) / 2)); k.col((0.190, 0.190, 0.300), (0.268, 0.030, 2.405))
    k.static(name="water heater", behavior="water_heater")

build = one(water_heater, "water_heater")
