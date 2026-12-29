"""Pegboard over the workbench with its wire hooks, the felt tip outlines of hammer, level and speed square (all three are on the porch today) and the hooks for the tools.
Where everything hangs stands in peg_plan.py; the tools are garage/peg_tools, loose, placed by the layout. Origin: middle of the board on the wall plane, front -Y."""
import peg_plan as pp
from garage_common import *
META = {"id": "pegboard", "size": [pp.W, 0.08, pp.H], "room": ROOM}

def hook(k, x, z, L, two=False, ring=False):
    """Wire hook out of a hole: straight, then a short tip. A pair has a bridge on the board, a ring hook two arms and a cross wire for handles."""
    f, r = -pp.FACE, pp.WIRE
    if ring:                                             # two arms round the shaft, closed in front: the handle of a screwdriver rests on them
        a = 0.0088; k.bars("zinc_screw", [(x - a, f + 0.004, z), (x - a, f - L - 0.006, z), (x + a, f - L - 0.006, z), (x + a, f + 0.004, z)], r * 0.9, 6, 0.006); k.box("zinc_screw", (0.030, 0.0015, 0.012), (x, f - 0.0010, z), bev=0.0004, segs=1); return
    for s in ((-1, 1) if two else (0,)): k.bars("zinc_screw", [(x + s * pp.P, f + 0.012, z), (x + s * pp.P, f - L, z), (x + s * pp.P, f - L - 0.005, z + 0.013)], r, 6, 0.006)
    if two: k.rod("zinc_screw", (x - pp.P, f - r, z - 0.004), (x + pp.P, f - r, z - 0.004), r, 6)
    else: k.bars("zinc_screw", [(x, f - r, z), (x, f - r, z + pp.P * 0.9)], r, 6)                                                                                   # back leg of the hook, lies on the board

def pegboard(k, **_):
    W, H, f = pp.W, pp.H, pp.FACE
    # the front carries the hole picture: UV in metres from the lower left corner, so every picture hole is a real place for a hook
    P = [(-W / 2, -f, -H / 2), (W / 2, -f, -H / 2), (W / 2, -f, H / 2), (-W / 2, -f, H / 2)]; k.keep(np_mesh("p", P, [(0, 1, 2, 3)], [(0, 0), (W, 0), (W, H), (0, H)], None), "@garage_pegboard", dens=0)
    k.box("@garage_board", (W, 0.0046, H), (0, -f + 0.0025, 0), bev=0, segs=1)
    for z in (-H / 2 + 0.030, 0.0, H / 2 - 0.030): k.board(W - 0.006, 0.064, 0.0185, (0, -0.0095, z), "x", face="edge")
    for x in (-W / 2 + 0.030, -0.38, 0.36, W / 2 - 0.030):
        for z in (-H / 2 + 0.028, 0.006, H / 2 - 0.028): k.lathe("zinc_screw", [(0, 0.0012), (0.0066, 0.0010), (0.0074, 0), (0, 0)], (x, -f, z), axis="y", n=12)               # screws with washers
    for cell, x, z, turn, _room in pp.OUTLINES: k.stick("%" + cell, (x, -f - 0.0004, z), (0, turn, 0))
    for _id, _kind, _p, x, z, h, L, _room in pp.PLAN: hook(k, *pp.hole(x, z), L, h == "two", h == "ring")
    for h, x, z, L in pp.EMPTY: hook(k, *pp.hole(x, z), L, h == "two", h == "ring")
    k.col((W, f, H), (0, -f / 2, 0)); k.static()

build = one(pegboard, "pegboard")
