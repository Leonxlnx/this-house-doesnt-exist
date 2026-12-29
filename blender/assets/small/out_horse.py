"""Dave's two sawhorses with the boards of the new porch step. kind: horse (two by fours, 92 cm long along X, 68 high, HORSE_H = top), board (deck board 5/4 x 6: 14 cm wide, 25 mm thick, length along Y; cut = pencil line and a saw cut started), offcut (short end of it), rule (folding rule, opened to a Z),
saw (hand saw 62 cm, blade along X, handle to -X, teeth to -Y, laid down flat)."""
import math
import hl
from out_kit import RAD, assembler
META = {"id": "out_horse", "size": [0.92, 0.45, 0.68], "room": "ext_yard"}
HORSE_H = 0.680

def horse(k, tone=0, **_):
    m = "@garage_lumber_old" if tone else "@garage_lumber"; k.board(0.920, 0.089, 0.038, (0, 0, HORSE_H - 0.0445), "x", m, face="edge"); t = math.tan(RAD(14.0)); th = 0.038 / math.cos(RAD(14.0)); zt = HORSE_H - 0.014
    for sx in (-1, 1):
        for sy in (-1, 1):          # legs cut flat at the floor and under the top edge of the beam
            a = 0.0190 + 0.0002; P = [(sy * (a + zt * t), 0.0), (sy * (a + zt * t + th), 0.0), (sy * (a + th), zt), (sy * a, zt)]; k.extrude(m, P, 0.089, (sx * 0.355 - 0.0445, 0, 0), plane="yz", bev=0.0025); k.col((0.089, 0.040, zt * 0.97), (sx * 0.355, sy * (a + zt * t / 2 + th / 2), zt / 2), (sy * 14.0, 0, 0))
            for i in range(2): z = zt - 0.026 - 0.034 * i; k.cyl("phosphate", 0.0042, 0.0012, (sx * 0.355 + 0.018 * (-1) ** i, sy * (a + (zt - z) * t + th - 0.0004), z), (0, 0, 0 if sy < 0 else 180), axis="y", n=10, bev=0)          # screw heads
        z = 0.245; w = 2 * (0.0192 + (zt - z) * t + th) - 0.020; k.board(w, 0.089, 0.019, (sx * (0.355 + 0.0445 + 0.0095), 0, z), "y", m, face="edge")
    k.col((0.920, 0.040, 0.089), (0, 0, HORSE_H - 0.0445)); k.done(6.2, "wood", "sawhorse", heavy=True, com=(0, 0, 0.42), friction=0.7)

def board(k, length=1.42, cut=False, **_):
    k.box("@ext_step_wood", (0.140, length, 0.0254), (0, 0, 0), bev=0.0045, segs=3)
    if cut: y = length / 2 - 0.236; k.box("black", (0.138, 0.0008, 0.00025), (0, y, 0.0128), (0, 0, 0.4), bev=0); k.box("black", (0.0007, 0.012, 0.00025), (0.044, y - 0.004, 0.0128), (0, 0, 20), bev=0)          # pencil line across, a short tick
    k.done(round(560 * 0.140 * length * 0.0254, 2), "wood", "deck board", collider="box", friction=0.6)

def offcut(k, length=0.19, **_): k.box("@ext_step_wood", (0.140, length, 0.0254), (0, 0, 0), bev=0.0030, segs=2); k.done(round(560 * 0.140 * length * 0.0254, 2), "wood", "offcut", collider="box", friction=0.6)

def rule(k, **_):
    # five of its ten segments are open; 24 cm each, 16 x 3.2 mm, lying on edge would be wrong: they lie flat, stacked at the joints
    y = 0.0; L = 0.232; x0 = -0.02; a = [4, 171, 22, 158]; p = [(x0, 0.0)]
    for i, q in enumerate(a):
        x, yy = p[-1]; e = (x + L * math.cos(RAD(q)), yy + L * math.sin(RAD(q))); z = 0.0018 + 0.0034 * i; k.box("yellow", (L + 0.014, 0.0160, 0.0032), ((x + e[0]) / 2, (yy + e[1]) / 2, z), (0, 0, q), bev=0.0006, segs=1); k.cyl("brass", 0.0045, 0.0036, (*e, z - 0.0002), n=12, bev=0.0004)
        for j in range(1, 12): f = j / 12; k.box("black", (0.0006, 0.0050 if j % 4 else 0.0090, 0.0002), (x + (e[0] - x) * f - 0.0046 * math.sin(RAD(q)), yy + (e[1] - yy) * f + 0.0046 * math.cos(RAD(q)), z + 0.00168), (0, 0, q), bev=0)
        p.append(e)
    k.centre(); k.done(0.11, "wood", "folding rule", collider="hull")

def saw(k, **_):
    # blade 50 cm, 11.6 high at the heel, 4.2 at the toe, 1 mm of steel; a tooth every 5 mm; handle of ash 23 mm thick with a hole for the hand
    L, n = 0.500, 100; teeth = [(L * i / (2 * n), 0.0 if i % 2 else 0.0018) for i in range(2 * n + 1)]; k.extrude("steel_brushed", teeth + [(L, 0.036), (L - 0.007, 0.042), (0.0, 0.116)], 0.0010, (0, 0, 0.0110), bev=0)
    w = "ash"; k.extrude(w, [(-0.022, 0.004), (0.030, 0.012), (0.046, 0.036), (0.040, 0.082), (0.022, 0.112), (-0.014, 0.124), (-0.026, 0.118), (-0.020, 0.080), (-0.024, 0.040)], 0.0230, (0, 0, 0), bev=0.005, mode="fit", turn=False)          # cheek, slotted for the blade
    k.tube(w, [(-0.012, 0.112, 0.0115), (-0.060, 0.120, 0.0115), (-0.094, 0.108, 0.0115), (-0.092, 0.070, 0.0115), (-0.082, 0.034, 0.0115), (-0.058, 0.014, 0.0115), (-0.012, 0.016, 0.0115)], 0.0112, 12, smooth=4)          # grip
    for x, y in ((0.026, 0.030), (0.020, 0.062), (0.010, 0.096)): k.cyl("brass", 0.0055, 0.0244, (x, y, -0.0007), n=14, bev=0.0004)
    k.centre(); k.done(0.52, "metal", "hand saw", rest="lie", collider="hull", friction=0.5)

build = assembler({"horse": horse, "board": board, "offcut": offcut, "rule": rule, "saw": saw})
