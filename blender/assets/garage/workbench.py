"""Workbench Mark built from 2x4s: 2.20 m wide, 0.61 deep, top at 0.915 m (36 inches). Three planks on top, one drawer, a shelf of plywood below.
Origin: middle of the footprint on the floor, front -Y. Parts: bench_drawer (slide). The drawer box is 0.485 x 0.420 inside, floor at z 0.8065, see DRAWER.
Marks on the top: a burn from a soldering iron, two paint can rings, sawdust at the back."""
from garage_common import *
META = {"id": "workbench", "size": [2.2, 0.61, 0.915], "room": ROOM}
W, D, H = 2.20, 0.61, 0.915
T, S2, S4 = 0.038, 0.038, 0.089                         # planks, 2x4 = 38 x 89 mm
APRON_Z = H - T - S4 / 2                                # aprons sit right under the top
X0, X1 = 0.350, 0.905                                   # opening of the drawer in the front apron
DRAWER = {"x": ((X0 + X1) / 2 - 0.2425, (X0 + X1) / 2 + 0.2425), "y": (-0.252, 0.133), "z": 0.8065, "h": 0.052}      # inside of the closed drawer, for the layout

def workbench(k, **_):
    old, yf, yb = "@garage_lumber_old", -(D / 2 - 0.020), D / 2 - 0.020
    for i in range(3):                                  # three planks 2x8, planed once, 2 mm apart
        w = (D - 0.004) / 3; k.board(W, w, T, (0.004 * (i - 1), -D / 2 + w / 2 + i * (w + 0.002), H - T / 2), "x", old, bev=0.0035)
    for x in (-1.061, -0.50, 0.327, 0.928, 1.061):      # screws of the planks, one row per cross piece, filled with dirt
        for i in range(3):
            for s in (-1, 1): k.cyl("steel_dark", 0.0045, 0.0006, (x + 0.004 * s, -D / 2 + 0.101 + i * 0.2033 + s * 0.062, H - 0.0002), n=10, bev=0.0001)
    # aprons: front in two pieces with the drawer between them, back in one, sides between them
    lx = W / 2 - 0.020; a = X0 - 0.004; k.board(lx + a, S4, S2, ((a - lx) / 2, yf + S2 / 2, APRON_Z), "x", old, face="edge"); b = X1 + 0.004; k.board(lx - b, S4, S2, ((lx + b) / 2, yf + S2 / 2, APRON_Z), "x", old, face="edge")
    k.board(2 * lx, S4, S2, (0, yb - S2 / 2, APRON_Z), "x", old, face="edge")
    for s in (-1, 1): k.board(D - 0.040 - 2 * S2, S4, S2, (s * (lx - S2 / 2), 0, APRON_Z), "y", old, face="edge")
    for x in (-0.50, X0 - 0.004 - S2 / 2, X1 + 0.004 + S2 / 2): k.board(D - 0.040 - 2 * S2, S4, S2, (x, 0, APRON_Z), "y", old, face="edge")
    for x in (X0 + 0.0225, X1 - 0.0225): k.board(0.440, 0.045, 0.014, (x, yf + S2 + 0.220, H - T - S4 + 0.007), "y", "@garage_lumber")          # runners of the drawer: top at z 0.802
    # legs 4x4, inside the aprons
    ly, lxx = D / 2 - 0.020 - S2 - S4 / 2, lx - S2 - S4 / 2; L = H - T - 0.001
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.board(L, S4, S4, (sx * lxx, sy * ly, 0.001 + L / 2), "z", old, bev=0.004); k.col((S4, S4, L), (sx * lxx, sy * ly, 0.001 + L / 2))
            for z in (APRON_Z - 0.020, APRON_Z + 0.022): k.cyl("zinc_screw", 0.0095, 0.0035, (sx * (lxx + (0.018 if z > APRON_Z else -0.018)), sy * (D / 2 - 0.020), z), (0, 0, 0 if sy < 0 else 180), axis="y", n=16, bev=0.0015)       # carriage bolts
    # shelf: rails outside the legs, plywood on them
    zs = 0.180
    for y in (yf + S2 / 2, yb - S2 / 2): k.board(2 * lx, S4, S2, (0, y, zs), "x", old, face="edge")
    for x in (-0.55, 0.0, 0.55): k.board(D - 0.040 - 2 * S2, S4, S2, (x, 0, zs), "y", old, face="edge")
    k.box("@k_plywood", (2 * lx - 0.012, D - 0.046, 0.012), (0.003, 0.0, zs + S4 / 2 + 0.006), bev=0.0008, segs=1)
    # marks, 0.4 mm above the wood
    z = H + 0.0004; k.lay("%burn", (0.62, -0.115, z), 40); k.lay("%ring", (-0.31, 0.065, z), 15); k.lay("%ring", (-0.225, 0.120, z + 0.0002), 200, k=0.96); k.lay("%sawdust", (-0.70, 0.060, z), 8, k=1.05)
    k.lay("%dust", (0.1, 0.0, zs + S4 / 2 + 0.0126), 3, w=0.545)
    k.col((W, D, T), (0, 0, H - T / 2)); k.col((lx + a, S2, S4), ((a - lx) / 2, yf + S2 / 2, APRON_Z)); k.col((lx - b, S2, S4), ((lx + b) / 2, yf + S2 / 2, APRON_Z)); k.col((2 * lx, S2, S4), (0, yb - S2 / 2, APRON_Z)); k.col((2 * lx, D - 0.040, S4 + 0.012), (0, 0, zs + 0.006))
    for x in (X0 + 0.0225, X1 - 0.0225): k.col((0.045, 0.440, 0.014), (x, yf + S2 + 0.220, H - T - S4 + 0.007))
    for s in (-1, 1): k.col((S2, D - 0.12, S4), (s * (lx - S2 / 2), 0, APRON_Z))
    # drawer: a plain box, front flush with the apron, wooden knob
    d = k.child("bench_drawer", ((X0 + X1) / 2, yf, APRON_Z)); fw, fh, bh, dep = X1 - X0 - 0.006, S4 - 0.008, 0.064, 0.432; bw = 0.509; z0 = 0.8025 - APRON_Z      # underside of the box 0.5 mm above the runners
    d.box(old, (fw, 0.019, fh), (0, 0.0095, 0), bev=0.0025, grain="x"); t = 0.012
    for s in (-1, 1): d.box("@garage_lumber", (t, dep - 0.019, bh), (s * (bw - t) / 2, 0.019 + (dep - 0.019) / 2, z0 + bh / 2), bev=0.001, segs=1, grain="y")
    for y in (0.019 + t / 2, dep - t / 2): d.box("@garage_lumber", (bw - 2 * t, t, bh - 0.004), (0, y, z0 + bh / 2 - 0.002), bev=0.001, segs=1, grain="x")
    d.box("@k_plywood", (bw - 0.004, dep - 0.023, 0.004), (0, 0.019 + (dep - 0.019) / 2, z0 + 0.002), bev=0, segs=1)
    d.lathe("@garage_lumber", [(0, 0), (0.0085, 0), (0.0080, 0.010), (0.0125, 0.018), (0.0165, 0.024), (0.0160, 0.031), (0.0100, 0.0345), (0, 0.035)], (0.004, 0, 0.002), axis="y", n=24)
    d.col((fw, 0.019, fh), (0, 0.0095, 0)); d.col((bw, dep, 0.004), (0, dep / 2, z0 + 0.002)); d.col((bw, t, bh), (0, dep - t / 2, z0 + bh / 2)); d.col((bw, t, bh), (0, 0.019 + t / 2, z0 + bh / 2))
    for s in (-1, 1): d.col((t, dep, bh), (s * (bw - t) / 2, dep / 2, z0 + bh / 2))
    d.col((0.032, 0.034, 0.032), (0.004, -0.018, 0.002))
    d.joint(joint="slide", axis="-y", min=0, max=0.34, name="bench drawer", feel="drawer_old", mass=2.6)
    k.static()

build = one(workbench, "workbench")
