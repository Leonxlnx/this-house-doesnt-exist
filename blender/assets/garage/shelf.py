"""Garage shelf made of 2x4 studs and boards, screwed to the wall: 1.25 m wide (two bins side by side), 0.45 deep, 1.88 high, four levels. Origin: middle of the footprint on the floor, front -Y.
LEVELS = top of the boards above the floor. seed changes the slips of the saw: one stud is longer, one board stands out a little."""
from garage_common import *
META = {"id": "shelf", "size": [1.25, 0.45, 1.88], "room": ROOM}
W, D, H = 1.25, 0.45, 1.88
LEVELS = (0.150, 0.640, 1.105, 1.545)

def shelf(k, **_):
    S2, S4, b = 0.038, 0.089, 0.015; r = k.r; m = "@garage_lumber"
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = H + (0.032 if (sx, sy) == ((-1, 1), (1, 1))[k.seed % 2] else r.uniform(-0.004, 0.004)); x, y = sx * (W / 2 - S2 / 2), sy * (D / 2 - S4 / 2); k.box(m, (S2, S4, h - 0.001), (x, y, 0.001 + (h - 0.001) / 2), bev=0.0025, grain="z"); k.col((S2, S4, h), (x, y, h / 2))
    for i, z in enumerate(LEVELS):
        for sx in (-1, 1): k.board(D - 0.004, S4, S2, (sx * (W / 2 - S2 * 1.5), 0, z - b - S4 / 2), "y", m, face="edge")                  # bearer inside the studs
        for sy in (-1, 1): k.board(W - S2 * 4 - 0.002, S4, S2, (0, sy * (D / 2 - S2 / 2 - 0.002), z - b - S4 / 2), "x", m, face="edge")
        e = r.uniform(0.002, 0.012); k.box("@garage_board", (W - S2 * 2 - 0.004, D + 0.004, b), (r.uniform(-0.001, 0.001), -e, z - b / 2), bev=0.0006, segs=1, grain="x"); k.col((W - S2 * 2, D, b + S4), (0, 0, z - (b + S4) / 2))
        for sx in (-1, 1):                                                                                                                  # two screws per joint, never in line
            for q in (-1, 1): k.lathe("zinc_screw", [(0, 0.0010), (0.0036, 0.0007), (0.0042, 0), (0, 0)], (sx * (W / 2 + 0.0002), -D / 2 + S4 / 2 + r.uniform(-0.012, 0.012), z - b - S4 / 2 + q * 0.021 + r.uniform(-0.005, 0.005)), (0, 90 * sx, 0), n=10)
    for sx in (-1, 1): k.board(W - 0.030, S4 * 0.7, 0.018, (0.0, D / 2 + 0.009, (0.42, 1.34)[sx > 0]), "x", m, face="edge")                 # cleats to the wall
    k.lay("%dust", (0.22, 0.02, LEVELS[0] + 0.0005), 4, w=0.42); k.lay("%dust", (-0.20, 0.03, LEVELS[3] + 0.0005), -3, w=0.40); k.static()

build = one(shelf, "shelf")
