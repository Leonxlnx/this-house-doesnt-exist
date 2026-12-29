"""Throw line of the dart board: a slim brass strip let into the oak, 0.61 x 0.012 m, half a millimetre proud, ends rounded, held by three small countersunk screws. Length along X, the thrower stands at -Y, the edge
at -Y is the line (y = -0.006). Until 27 Dec 2026 it was a strip of black cloth tape: from the stairs it read as a black stripe on the floor."""
import math
import hl
from loft_common import *
META = {"id": "throw_line", "size": [0.61, 0.012, 0.0008], "room": "f3_loft"}

def build(ctx, seed=0):
    root = ctx.root("throw_line"); L, W, T, r, n = 0.610, 0.012, 0.0008, 0.0060, 10; m = ctx.mat("loft_brass")
    pts = [(L / 2 - r + r * math.cos(a), r * math.sin(a)) for a in (-math.pi / 2 + math.pi * i / n for i in range(n + 1))]; pts += [(-x, -y) for x, y in pts]
    P = [hl.extrude("strip", pts, T, (0, 0, 0), m, None, 0.00025, 2)]
    P.append(slotted("screws", [((x, 0, T + 0.00005), (0, 0, 1), 25 + 700 * abs(x) + 40 * (x > 0)) for x in (-0.285, 0, 0.285)], 0.0032, 0.0002, ctx.mat("loft_brass_bright")))
    one(P, "strip", root); ctx.hs(root, {"name": "throw line", "mat": "metal"}); return root
