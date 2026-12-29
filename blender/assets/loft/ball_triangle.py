"""Wooden triangle for fifteen balls, 56 mm high, rounded corners, a groove outside for the fingers. Lies flat; origin: middle of the triangle, underside. The first ball points to +X."""
import math
import hl
from loft_common import *
META = {"id": "ball_triangle", "size": [0.318, 0.360, 0.052], "room": "f3_loft"}

def build(ctx, seed=0):
    root = ctx.root("ball_triangle"); wood = ctx.mat("loft_wood"); R, t, h = BALL_R + 0.0006, 0.0125, 0.052; a = 4 * 2 * R; q = a / math.sqrt(3); C = [(q * math.cos(RAD(w)), q * math.sin(RAD(w))) for w in (0, 120, 240)]; path = []
    for (x, y), w in zip(C, (0, 120, 240)): path += [(x + (R + t / 2) * math.cos(RAD(w - 60 + 120 * i / 8)), y + (R + t / 2) * math.sin(RAD(w - 60 + 120 * i / 8)), h / 2) for i in range(9)]
    e, g = t / 2, 0.0035; sec = [(-e + 0.0018, -h / 2), (e - 0.0030, -h / 2), (e, -h / 2 + 0.0030), (e, -0.0085), (e - g, -0.0050), (e - g, 0.0050), (e, 0.0085), (e, h / 2 - 0.0030), (e - 0.0030, h / 2), (-e + 0.0018, h / 2), (-e, h / 2 - 0.0018), (-e, -h / 2 + 0.0018)]
    P = [hl.sweep("frame", path, sec, mat=wood, closed=True)]
    for (x, y), w in zip(C, (0, 120, 240)): P.append(at_rot(hl.box("spline", (0.0030, t + 0.0006, 0.0060), (0, 0, 0), ctx.mat("loft_maple"), None, 0.0004, 1), (x + (R + t / 2) * math.cos(RAD(w)), y + (R + t / 2) * math.sin(RAD(w)), h * 0.80), (0, 0, w + 90)))
    one(P, "triangle_body", root)
    for i in range(3): (x0, y0), (x1, y1) = C[i], C[(i + 1) % 3]; w = 60 + 120 * i; ctx.col(root, (t, a + 2 * R, h), ((x0 + x1) / 2 + (R + t / 2) * math.cos(RAD(w)), (y0 + y1) / 2 + (R + t / 2) * math.sin(RAD(w)), h / 2), (0, 0, w))
    ctx.hs(root, {"prop": True, "mass": 0.42, "mat": "wood", "collider": "compound", "behavior": "pool_rack", "name": "triangle"}); return root
