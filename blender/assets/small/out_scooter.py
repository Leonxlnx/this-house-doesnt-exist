"""Kick scooter of the children (Pellow, teal, orange wheels), dropped on its side with the bars turned. Numbers of a real one: deck 48 x 10.5 cm, wheels 125 mm, bars 84 cm high and 36 wide, 2.8 kg.
side = "left" | "right" (on which side it lies) or None (standing, only to look at it), steer = degrees of the bars. Built standing with the front to -Y, then laid down on the nearest stable pose; the middle of the footprint is the origin."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from out_kit import RAD, assembler, turned
META = {"id": "out_scooter", "size": [0.86, 0.76, 0.36], "room": "ext_yard"}
R, FRONT, REAR = 0.0625, -0.335, 0.300                       # wheel radius, axles
RAKE = 12.0                                                  # degrees the stem leans back

def _wheel(k, y, ph):
    k.lathe("orange", [(0.0455, -0.0115), (0.0560, -0.0120), (0.0608, -0.0080), (R, -0.0030), (R, 0.0030), (0.0608, 0.0080), (0.0560, 0.0120), (0.0455, 0.0115), (0.0455, -0.0115)], (0, y, R), axis="x", n=36)          # polyurethane tyre
    k.lathe("dark_grey", [(0.0420, -0.0095), (0.0460, -0.0100), (0.0460, 0.0100), (0.0420, 0.0095), (0.0420, -0.0095)], (0, y, R), axis="x", n=32); k.cyl("dark_grey", 0.0145, 0.022, (0, y, R), axis="x", n=20, origin="center")
    for i in range(5): a = ph + 2 * math.pi * i / 5; k.box("dark_grey", (0.0120, 0.030, 0.0100), (0, y + 0.0285 * math.cos(a), R + 0.0285 * math.sin(a)), (math.degrees(a), 0, 0), bev=0.0015, segs=1)
    k.wheel_col((0, y, R), R, 0.024)

def scooter(k, side="right", steer=34.0, **_):
    # rear: deck of aluminium with grip tape, fork plates, wheel, brake
    k.box("#teal_faded", (0.105, 0.425, 0.0230), (0, 0.0275, 0.0665), bev=0.0050, segs=2); k.lay("#deck", (0, 0.0275, 0.0784), 90, w=0.405); k.col((0.105, 0.425, 0.023), (0, 0.0275, 0.0665))          # top of the deck 78 mm; the word reads along the deck
    for s in (-1, 1): k.extrude("steel_brushed", [(0.215, 0.056), (0.215, 0.078), (0.262, 0.080), (0.312, 0.071), (0.312, 0.053), (0.262, 0.056)], 0.0035, (s * 0.0205 - 0.00175, 0, 0), plane="yz", bev=0.0006, segs=1); k.stick("#pellow_teal", (s * 0.0529, 0.015, 0.0665), (0, 0, 90 * s), w=0.072)
    _wheel(k, REAR, 0.3); k.cyl("zinc_screw", 0.0040, 0.052, (0, REAR, R), axis="x", n=10, origin="center"); [k.bolt((s * 0.0255, REAR, R), 0.0065, "x", rot=(0, 0, 0 if s > 0 else 180)) for s in (-1, 1)]
    arc = [(0, REAR + (R + 0.0085) * math.cos(a), R + (R + 0.0085) * math.sin(a)) for a in (RAD(x) for x in (152, 135, 118, 100, 82, 64, 48))]; k.sweep("#dull_black", arc, [(-0.0170, -0.0022), (0.0170, -0.0022), (0.0170, 0.0022), (-0.0170, 0.0022)], up=(0, 0, 1)); k.box("steel_brushed", (0.030, 0.026, 0.0030), (0, 0.222, 0.0960), (24, 0, 0), bev=0.0008)          # foot brake over the wheel and its hinge
    k.box("steel_brushed", (0.026, 0.020, 0.026), (0, 0.218, 0.0850), bev=0.002)
    # neck between deck and head tube
    t = math.tan(RAD(RAKE)); ax = lambda z: FRONT + 0.012 + (z - R) * t          # middle line of the stem: 12 mm behind the axle
    k.tube("#teal_faded", [(0, -0.140, 0.0680), (0, -0.212, 0.0760), (0, ax(0.200) + 0.075, 0.125), (0, ax(0.200) + 0.006, 0.200)], 0.0165, 14, smooth=5); k.box("#teal_faded", (0.072, 0.050, 0.0200), (0, -0.196, 0.0670), bev=0.004)
    ntop = 0.235; axis = Vector((0, t, 1)).normalized(); rot = (-RAKE, 0, 0); tube = lambda z0, z1, r, c, n=18, bev=0.001: k.cyl(c, r, (z1 - z0) / math.cos(RAD(RAKE)), (0, ax(z0), z0), rot, n=n, bev=bev); tube(0.160, ntop, 0.0205, "#teal_faded")
    # everything that turns with the bars
    i0, c0 = len(k.parts), len(k.cols); _wheel(k, FRONT, 0.9); k.cyl("zinc_screw", 0.0040, 0.056, (0, FRONT, R), axis="x", n=10, origin="center"); [k.bolt((s * 0.0275, FRONT, R), 0.0065, "x", rot=(0, 0, 0 if s > 0 else 180)) for s in (-1, 1)]
    for s in (-1, 1): k.extrude("steel_brushed", [(FRONT - 0.011, R - 0.012), (FRONT + 0.011, R - 0.012), (ax(0.140) + 0.014, 0.146), (ax(0.140) - 0.014, 0.146)], 0.0040, (s * 0.0225 - 0.0020, 0, 0), plane="yz", bev=0.0006, segs=1)
    k.box("steel_brushed", (0.049, 0.034, 0.0100), (0, ax(0.150), 0.150), rot, bev=0.002); tube(0.154, 0.162, 0.0190, "black"); tube(ntop - 0.001, ntop + 0.012, 0.0215, "black"); tube(ntop + 0.010, 0.520, 0.0170, "steel_brushed"); tube(0.500, 0.552, 0.0205, "#dull_black"); tube(0.545, 0.815, 0.0140, "steel_brushed")          # crown, bearings, lower tube, clamp, upper tube
    k.box("black", (0.046, 0.010, 0.016), (0.026, ax(0.526) - 0.008, 0.526), (0, -14, 20), bev=0.003); k.sphere("steel_dark", 0.0048, (0, ax(0.640) - 0.0135, 0.640), n=10)          # quick release, push button of the height
    top = Vector((0, ax(0.822), 0.822)); k.tube("steel_brushed", [tuple(top + Vector((s, abs(s) * 0.10, 0.02 * abs(s)))) for s in (-0.176, -0.09, 0.0, 0.09, 0.176)], 0.0110, 14, smooth=3); k.cyl("steel_brushed", 0.0150, 0.034, tuple(top), axis="x", n=16, origin="center")
    for s in (-1, 1):
        a, b = Vector((s * 0.078, 0.0078, 0.0016)), Vector((s * 0.183, 0.0183, 0.0037)); L = (b - a).length; g = [(0.0112, 0.0), (0.0165, 0.0005)] + [(0.0152 + 0.0011 * (i % 2), 0.004 + (L - 0.012) * i / 13) for i in range(14)] + [(0.0178, L - 0.006), (0.0178, L), (0.0, L)]
        i1 = len(k.parts); k.lathe("black", g, axis="z", n=16); k.turn(Matrix.Translation(top + a) @ Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4(), i1)
    k.col((0.040, 0.040, 0.520), (0, ax(0.545), 0.545), rot); k.col((0.366, 0.034, 0.034), (0, float(top.y) + 0.009, 0.824)); k.col((0.050, 0.040, 0.150), (0, ax(0.200), 0.200), rot)
    p = Vector((0, ax(0.200), 0.200)); M = Matrix.Translation(p) @ Matrix.Rotation(RAD(steer), 4, axis) @ Matrix.Translation(-p); k.turn(M, i0)
    for o in k.cols[c0:]: o.matrix_basis = M @ o.matrix_basis
    if side: k.pose(turned(0, 80 if side == "right" else -80, 0)); k.centre()
    k.done(2.8, "metal", "kick scooter", rest="lie" if side else "drop", heavy=True, friction=0.55)

build = assembler({"scooter": scooter})
