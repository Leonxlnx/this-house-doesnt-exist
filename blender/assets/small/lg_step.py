"""The new wooden side step of the porch, half put together (Mark, Saturday). kind:
unit (three stringers sawn out of 2x12, both risers and the UPPER tread screwed on; the lower tread is missing: its two boards lie loose on the notch NOTCH), old (grey board of the old step with two bent nails; n = 0..2), wedge (triangle out of the notch of a stringer, flat; n = pencil marks), bracket (steel angle for the porch side).
Numbers of a real step: 31 1/2 in wide (0.80 m), three rises of 143 mm from the drive (-0.45) to the deck (-0.02), treads of two 5/4 x 6 boards (139.7 x 25.4 mm) with 5 mm between them, nosing 27 mm.
Loose boards: small/out_horse kind board, length 0.80 (its length runs along Y). In the frame of unit: they lie at z NOTCH[2], middle y NOTCH[1] (back board) and NOTCH[1] - 0.145 (front board)."""
import math
import hl
from out_kit import RAD, O, assembler, turned          # noqa: F401
META = {"id": "lg_step", "size": [0.80, 0.548, 0.287], "room": "ext_house"}
W, T, B, GAP, RISE, RUN = 0.800, 0.0254, 0.1397, 0.005, 0.1433, 0.260
CUT1, CUT2 = RISE - T, 2 * RISE - T                      # heights of the two notches, the board lies on them
Y0, Y1, Y2 = -RUN, 0.0, RUN - T                         # front, corner and back of a stringer
MID = ((Y0 - T - 0.0274) + Y2) / 2                       # middle of the footprint
NOTCH = (0.0, -T - 0.003 - B / 2 - MID, CUT1)

def _tread(k, back):
    """Two boards; back = y of the rear edge."""
    return [k.box("@ext_step_wood", (W, B, T), (0, back - B / 2 - i * (B + GAP), CUT2 + T / 2), (0, 0, (0.0, 0.25)[i]), bev=0.0045, segs=3) for i in range(2)]

def unit(k, **_):
    out = [(Y0, 0.0), (0.118, 0.0), (Y2, 0.078), (Y2, CUT2), (Y1, CUT2), (Y1, CUT1), (Y0, CUT1)]; m = "@garage_lumber"
    for i, x in enumerate((-0.369, 0.006, 0.369)):       # 5/4 boards need support every 16 inches: a third stringer in the middle, a little off
        k.extrude(m, out, 0.038, (x - 0.019, 0, 0), plane="yz", bev=0.0016, segs=1)
        k.col((0.038, RUN, CUT1), (x, Y0 / 2, CUT1 / 2)); k.col((0.038, 0.118, CUT2), (x, 0.059, CUT2 / 2)); k.col((0.038, Y2 - 0.118, CUT2 - 0.078), (x, (Y2 + 0.118) / 2, (CUT2 + 0.078) / 2))
        k.box("dark_grey", (0.0003, 0.150, 0.0009), (x - 0.0191, -0.10, 0.062), (24, 0, 0), bev=0)          # pencil line of the layout
    # risers stand in front of the notches; the lower one is ripped to height, the upper one has the full 139.7
    k.box("@ext_step_wood", (W, T, CUT1 - 0.001), (0, Y0 - T / 2, CUT1 / 2 + 0.0005), bev=0.0030, segs=2); k.box("@ext_step_wood", (W, T, B), (0, Y1 - T / 2, CUT1 + B / 2), bev=0.0045, segs=3)
    k.col((W, T, CUT1), (0, Y0 - T / 2, CUT1 / 2)); k.col((W, T, B), (0, Y1 - T / 2, CUT1 + B / 2)); _tread(k, Y2 - 0.003); k.col((W, 2 * B + GAP, T), (0, Y2 - 0.003 - B - GAP / 2, CUT2 + T / 2))
    r, zt = k.r, CUT2 + T
    for i, x in enumerate((-0.369, 0.006, 0.369)):
        for y in (Y2 - 0.003 - 0.026, Y2 - 0.003 - B + 0.026, Y2 - 0.003 - B - GAP - 0.026, Y2 - 0.003 - 2 * B - GAP + 0.026):          # two deck screws per board and stringer, one is only half in: the bit slipped
            half = i == 2 and y == Y2 - 0.003 - 2 * B - GAP + 0.026; px, py = x + r.uniform(-0.004, 0.004), y + r.uniform(-0.004, 0.004)
            if half: k.rod("phosphate", (px, py, zt - 0.002), (px + 0.003, py - 0.002, zt + 0.021), 0.0021, 8); k.cyl("phosphate", 0.0042, 0.0022, (px + 0.0031, py - 0.0021, zt + 0.0205), (-5, 8, 0), n=12, bev=0.0004)
            else: k.cyl("phosphate", 0.0042, 0.0007, (px, py, zt - 0.0002), n=10, bev=0)
        for y, z in ((Y0 - T, 0.030), (Y0 - T, 0.088), (Y1 - T, CUT1 + 0.052), (Y1 - T, CUT1 + 0.112)): k.cyl("phosphate", 0.0042, 0.0007, (x + r.uniform(-0.004, 0.004), y + 0.0002, z + r.uniform(-0.004, 0.004)), axis="y", n=10, bev=0)
    k.box("dark_grey", (0.0009, 2 * B, 0.0002), (0.369, Y2 - 0.003 - B, zt + 0.0001), (0, 0, 0.3), bev=0)          # pencil line over the middle of the stringer
    k.turn(turned(at=(0, -MID, 0)))
    for o in k.cols: o.matrix_basis = turned(at=(0, -MID, 0)) @ o.matrix_basis
    k.done(12.0, "wood", "half built porch step", com=(0, 0.045, 0.125), friction=0.7)

def old(k, n=0, **_):
    """Board of the old step: grey, one end rotten and split, two nails still in it, hammered over."""
    L = (0.790, 0.585, 0.402)[n % 3]; w, t = 0.138, 0.0235; r = k.r; e = L / 2; P = [(-e, -w / 2), (e - r.uniform(0.0, 0.03), -w / 2)]
    for q in (-0.30, -0.12, 0.05, 0.24, 0.38): P.append((e - r.uniform(0.0, 0.085), w * q))
    P += [(e - r.uniform(0.0, 0.03), w / 2), (-e, w / 2)]; k.extrude("@garage_lumber_old", P, t, (0, 0, 0), bev=0.0016, segs=1); s = (-1) ** n
    for i, (x, y) in enumerate(((-e + 0.034, s * 0.041), (-e + 0.029, -s * 0.036))[:2 if n != 2 else 1]):          # the points of the nails, bent flat: they come out of the upper side
        a = r.uniform(0, 6.28); c, q = math.cos(a), math.sin(a); k.tube("steel_dark", [(x, y, t - 0.004), (x, y, t + 0.007), (x + 0.004 * c, y + 0.004 * q, t + 0.0115), (x + 0.021 * c, y + 0.021 * q, t + 0.0098 - 0.004 * i)], 0.0017, 7); k.box("@garage_lumber_old", (0.011, 0.006, 0.0014), (x, y, t + 0.0002), (0, 9, math.degrees(a) + 90), bev=0)
    k.col((L - 0.045, w, t), (-0.0225, 0, t / 2)); k.done(round(430 * L * w * t, 2), "wood", "old step board", friction=0.7)

def wedge(k, n=0, **_):
    """The triangle that falls out of a stringer: 260 along the run, 143 along the rise, 38 thick."""
    a, b, t = RUN, RISE, 0.038; P = [(-a / 3, -b / 3), (2 * a / 3, -b / 3), (-a / 3, 2 * b / 3)]; k.extrude("@garage_lumber", P, t, (0, 0, 0), bev=0.0018, segs=1)
    if n % 2 == 0: k.box("dark_grey", (0.150, 0.0009, 0.0002), (0.02, -b / 3 + 0.030, t + 0.0001), (0, 0, 1.5), bev=0); k.text("dark_grey", ("TOP", "1", "NO", "2")[n % 4], 0.030, (-0.075, -b / 3 + 0.010, t + 0.0001), (0, 0, 4), 0.0002)          # Mark's pencil
    k.done(round(480 * a * b / 2 * t, 3), "wood", "wedge from a stringer", collider="hull", friction=0.6)

def bracket(k, **_):
    """Galvanized angle 76 x 76 x 38, 2 mm: it will hold the step to the porch."""
    a, w, t = 0.076, 0.038, 0.0020; k.box("zinc", (w, a, t), (0, 0, t / 2), bev=0.0006, segs=1); k.box("zinc", (w, t, a), (0, a / 2 - t / 2, a / 2), bev=0.0006, segs=1)
    for y in (-0.022, 0.012): k.cyl("black", 0.0032, 0.0002, (0.008 if y < 0 else -0.008, y, t), n=10, bev=0); k.cyl("black", 0.0032, 0.0002, (0.008 if y < 0 else -0.008, a / 2 - t, a / 2 + y), axis="y", n=10, bev=0)
    k.col((w, a, t), (0, 0, t / 2)); k.col((w, t, a), (0, a / 2 - t / 2, a / 2)); k.done(0.085, "metal", "angle bracket")

build = assembler({"unit": unit, "old": old, "wedge": wedge, "bracket": bracket})
