"""Wall rack for five cues: two stiles, a base with five lined cups, an upper rail with five open notches lined with felt, a small shelf with a lip for the chalk, a peg for the triangle. Dark walnut.
Hangs on a wall at +Y (back at y = 0); origin: floor level below the middle, the rack hangs at `z`. SLOTS = x of the cues; the layout stands them with cue_pose()."""
import math
import hl
from loft_common import *
META = {"id": "cue_rack", "size": [0.660, 0.125, 1.30], "room": "f3_loft"}
SLOTS = [-0.220, -0.110, 0.0, 0.110, 0.220]; DEEP = 0.066; FOOT, NOTCH = 0.262, 1.055                 # y distance of a cue from the wall, height of the cup floor, height of the notches

def cue_pose(i, lean=0.9):
    """Place and rotation of cue i in the frame of the rack, for ctx.place(on=rack): it stands in its cup, tip up, and leans back into the notch."""
    c, s = math.cos(RAD(lean)), math.sin(RAD(lean)); h, ax = 0.7365, 0.0148; return (SLOTS[i], -DEEP + h * s + ax * c, FOOT + 0.0010 + h * c - ax * s + ax * s), (0, lean - 90, 90)

def build(ctx, seed=0):
    root = ctx.root("cue_rack"); w, felt, brass = ctx.mat("loft_wood_dark"), ctx.mat("loft_felt_dark"), ctx.mat("loft_brass"); P = []; W = 0.64
    for s in (-1, 1): side_panel(P, "stile", [(0, 0.20), (-0.022, 0.20), (-0.022, 1.42), (-0.012, 1.44), (0, 1.44)], s * (W / 2 - 0.030) - 0.021, 0.042, w, 0.0025, 2, seed=5 + s)
    B(P, "back_low", (-W / 2 + 0.05, -0.016, 0.235), (W / 2 - 0.05, 0, 0.335), w, 0.002, grain="x", seed=2); B(P, "back_top", (-W / 2 + 0.05, -0.016, 1.010), (W / 2 - 0.05, 0, 1.110), w, 0.002, grain="x", seed=3)
    # base with cups: a board with five round bites is shown by dark felt discs in raised rings
    P.append(hl.extrude("base", hl.rounded_rect(W + 0.010, 0.100, 0.014, 4), 0.026, (0, -0.055, FOOT - 0.0280), w, None, 0.004, 3, grain="x", seed=9)); P.append(hl.sweep("base_edge", [(-W / 2 + 0.004, -0.100, FOOT - 0.032), (W / 2 - 0.004, -0.100, FOOT - 0.032)], [(0, 0), (0.003, 0.002), (0.004, 0.006), (0.0, 0.010), (-0.006, 0.010), (-0.006, 0)], mat=w))
    for x in SLOTS: P.append(hl.lathe("cup", [(0.0185, 0), (0.0245, 0), (0.0250, 0.003), (0.0242, 0.0105), (0.0222, 0.0125), (0.0200, 0.0120), (0.0185, 0.0100), (0.0185, 0)], (x, -DEEP, FOOT - 0.0022), w, None, 28)); P.append(hl.cyl("felt", 0.0186, 0.0020, (x, -DEEP, FOOT - 0.0022), felt, None, 0, 24))
    # upper rail: comb with round notches open to the front
    out = [(W / 2, 0), (-W / 2, 0), (-W / 2, -0.075), (-W / 2 + 0.010, -0.085)]; r = 0.0165
    for x in SLOTS: out += [(x - r - 0.006, -0.085), (x - r, -0.079)] + [(x + r * math.cos(RAD(180 - 180 * i / 10)), -DEEP + 0.008 + r * math.sin(RAD(180 * i / 10))) for i in range(11)] + [(x + r, -0.079), (x + r + 0.006, -0.085)]
    out += [(W / 2 - 0.010, -0.085), (W / 2, -0.075)]; P.append(hl.extrude("comb", out, 0.024, (0, 0, NOTCH - 0.012), w, None, 0.003, 2, grain="x", seed=12))
    for x in SLOTS: P.append(hl.sweep("lining", [(x + (r - 0.0002) * math.cos(RAD(a)), -DEEP + 0.008 + (r - 0.0002) * math.sin(RAD(a)), NOTCH) for a in range(-10, 191, 20)], [(0, -0.0095), (0.0018, -0.0095), (0.0018, 0.0095), (0, 0.0095)], mat=felt))
    # chalk shelf between the second and the third cue (it was 30 cm wide and three cues went through it) below the comb, crown on top, peg (between the same two: in the middle it went through the third cue) and screws
    B(P, "shelf", (-0.093, -0.070, 0.660), (-0.017, 0, 0.676), w, 0.003, grain="x", seed=21); B(P, "lip", (-0.093, -0.070, 0.674), (-0.017, -0.062, 0.688), w, 0.002, grain="x", seed=22); B(P, "shelf_back", (-W / 2 + 0.05, -0.016, 0.630), (W / 2 - 0.05, 0, 0.716), w, 0.002, grain="x", seed=23)
    B(P, "top", (-W / 2 + 0.05, -0.016, 1.340), (W / 2 - 0.05, 0, 1.420), w, 0.002, grain="x", seed=24); B(P, "crown", (-W / 2 - 0.008, -0.034, 1.436), (W / 2 + 0.008, 0, 1.452), w, 0.004, 3, grain="x", seed=25)
    P.append(at_rot(hl.lathe("peg", [(0.0090, 0), (0.0100, 0.003), (0.0060, 0.006), (0.0055, 0.045), (0.0095, 0.050), (0.0105, 0.056), (0.0080, 0.062), (0, 0.063)], mat=brass, n=20), (-0.055, -0.016, 1.380), (90, 0, 0)))
    P.append(slotted("screws", [((s * (W / 2 - 0.030), -0.022, z), (0, -1, 0), 20 + 40 * s + 60 * z) for s in (-1, 1) for z in (0.40, 1.24)], 0.0042, 0.0009, brass)); one(P, "rack_body", root)
    c = lambda size, at: ctx.col(root, size, at); c((W, 0.014, 1.25), (0, -0.007, 0.825)); c((W, 0.100, 0.026), (0, -0.055, FOOT - 0.0135)); c((0.076, 0.070, 0.016), (-0.055, -0.035, 0.668)); c((0.076, 0.008, 0.014), (-0.055, -0.066, 0.681)); c((0.020, 0.050, 0.020), (-0.055, -0.041, 1.380))
    for x in SLOTS:
        for s in (-1, 1): c((0.010, 0.050, 0.013), (x + s * 0.0235, -DEEP, FOOT + 0.0050)); c((0.036, 0.010, 0.013), (x, -DEEP + s * 0.0235, FOOT + 0.0050))
    edges = [-W / 2] + SLOTS + [W / 2]; c((W, 0.0433, 0.024), (0, -0.02165, NOTCH))
    for i in range(6): a = edges[i] + (r if i else 0); b = edges[i + 1] - (r if i < 5 else 0); c((b - a, 0.050, 0.024), ((a + b) / 2, -0.060, NOTCH))
    ctx.hs(root, {"name": "cue rack", "mat": "wood"}); return root
