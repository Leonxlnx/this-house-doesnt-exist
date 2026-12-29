"""Lounge chair: solid oak frame with paddle arms and a slatted back, loose piped seat and back cushion in waxed cognac leather (or wool). 0.72 x 0.80 x 0.80 m.
Params: cover = "leather" | "wool" | "teddy". The whole chair is one heavy prop, so it can be pushed; seat empty for sitting. seed changes nothing: chairs of a pair share their mesh."""
import math
import numpy as np
import hl
from living_common import block, join_at, thin, wood_sweep
from sofa_common import box_inflated
META = {"id": "lounge_chair", "size": [0.72, 0.82, 0.80], "room": "f1_living"}
COVER = {"leather": ("liv_leather", 0.0016), "wool": ("liv_wool_herringbone", 0.0026), "teddy": ("liv_teddy", 0.0030)}
W, T = 0.72, 0.034

def _side(ctx, s, seed):
    """Side frame: raked front and back leg, arm, lower and seat rail. x is the outer side."""
    oak = ctx.mat("liv_oak"); x = s * (W / 2 - T / 2); q = lambda y, z, w: [(x - T / 2, y - w / 2, z), (x + T / 2, y - w / 2, z), (x + T / 2, y + w / 2, z), (x - T / 2, y + w / 2, z)]; P = []
    P.append(block("front_leg", q(-0.330, 0.003, 0.036), q(-0.300, 0.520, 0.052), oak, None, bev=0.0045, segs=3, seed=seed)); P.append(block("back_leg", q(0.400, 0.003, 0.036), q(0.300, 0.512, 0.052), oak, None, bev=0.0045, segs=3, seed=seed + 1))
    # arm: a shaped board, wider in front, falling a little to the back
    ys = [-0.375, -0.340, -0.20, 0.0, 0.18, 0.345, 0.375]; k = [0.80, 1.0, 1.04, 0.96, 0.84, 0.74, 0.60]
    P.append(wood_sweep("arm", [(x - s * 0.004, y, 0.531 - 0.030 * ((y + 0.375) / 0.75) ** 1.3 + (0.002 if i == 0 else 0)) for i, y in enumerate(ys)], 0.074, 0.024, oak, None, 0.0085, scale=None, seed=seed + 2, steps=6))
    a = P[-1]                                                                         # plan shape of the arm: taper without changing the thickness
    for v in a.data.vertices: v.co.x = (x - s * 0.004) + (v.co.x - (x - s * 0.004)) * float(np.interp(v.co.y, ys, k))
    hl.smooth(a)
    P.append(block("seat_rail", [(x - 0.011, -0.300, 0.262), (x + 0.011, -0.300, 0.262), (x + 0.011, 0.338, 0.212), (x - 0.011, 0.338, 0.212)], [(x - 0.011, -0.300, 0.318), (x + 0.011, -0.300, 0.318), (x + 0.011, 0.338, 0.268), (x - 0.011, 0.338, 0.268)], oak, None, bev=0.003, seed=seed + 3, grain="y"))
    return P

def build(ctx, seed=0, cover="leather"):
    seed = 1; root = ctx.root("lounge_chair"); oak = ctx.mat("liv_oak"); P = _side(ctx, -1, seed + 1) + _side(ctx, 1, seed + 11); iw = W - 2 * T; tilt = math.atan2(0.050, 0.638)
    for y, z, h, sd in ((-0.300, 0.290, 0.062, 21), (0.330, 0.242, 0.050, 22)): P.append(hl.box("cross_rail", (iw + 0.002, 0.026, h), (0, y, z), oak, None, 0.004, 3, grain="x", seed=seed + sd))
    for i in range(6): y = -0.225 + i * 0.098; P.append(hl.box("seat_slat", (iw + 0.002, 0.052, 0.012), (0, y, 0.300 - (y + 0.30) * 0.0784), oak, None, 0.003, 2, rot=(-4.5, 0, 0), grain="x", seed=seed + 31 + i))
    # back: two raked posts and four gently curved slats
    rake = RAKE = math.radians(21); c, s = math.cos(rake), math.sin(rake); at = lambda u, n=0.0: (0.245 + u * s + n * c, 0.250 + u * c - n * s); del RAKE
    for sx in (-1, 1):
        x = sx * (iw / 2 - 0.020); a, b = at(-0.02), at(0.570); w = 0.019; t = 0.028
        P.append(block("post", [(x - w / 2, a[0] - t / 2, a[1]), (x + w / 2, a[0] - t / 2, a[1]), (x + w / 2, a[0] + t / 2, a[1]), (x - w / 2, a[0] + t / 2, a[1])], [(x - w / 2, b[0] - t / 2, b[1]), (x + w / 2, b[0] - t / 2, b[1]), (x + w / 2, b[0] + t / 2, b[1]), (x - w / 2, b[0] + t / 2, b[1])], oak, None, bev=0.004, segs=3, seed=seed + 41 + sx))
    for i, u in enumerate((0.13, 0.255, 0.380, 0.525)):
        y, z = at(u); h = 0.044 if i < 3 else 0.066; L = iw / 2 - 0.012
        P.append(wood_sweep("back_slat", [(-L, y, z), (-L * 0.5, y + 0.014, z), (0, y + 0.019, z), (L * 0.5, y + 0.014, z), (L, y, z)], 0.013, h, oak, None, 0.005, up=(0, s, c), seed=seed + 51 + i, steps=5))
    P += [hl.cyl("peg", 0.005, 0.0016, (sx * (W / 2 - 0.0004), y, z), ctx.mat("liv_walnut"), None, 0.0004, 14, axis="x" if sx > 0 else "x", rot=(0, 0, 0 if sx > 0 else 180)) for sx in (-1, 1) for y, z in ((-0.302, 0.292), (0.330, 0.245))]
    P += [hl.cyl("pad", 0.011, 0.003, (sx * (W / 2 - T / 2), y, 0.0), ctx.mat("liv_felt"), None, 0.0006, 14) for sx in (-1, 1) for y in (-0.330, 0.400)]
    join_at(P, "chair_frame", root)
    fab = ctx.mat(COVER[cover][0]); lea = cover == "leather"; w = iw - 0.016; seam = ctx.mat("liv_leather_seam") if lea else None
    def sat(P, P0): up = P0[:, 2] > 0; P[up, 2] -= 0.0085 * np.exp(-(P[up, 0] / 0.17) ** 2 - ((P[up, 1] - 0.02) / 0.16) ** 2); return P
    def leaned(P, P0): up = P0[:, 2] > 0; P[up, 2] -= 0.0070 * np.exp(-(P[up, 0] / 0.17) ** 2 - ((P[up, 1] - 0.06) / 0.11) ** 2); return P
    k = dict(slack=0.012, bend=1.2, step=0.022, round_=0.030, r=0.0021 if lea else 0.0028, cord_mat=seam, calm=(9, 0.32, 24, 0.12) if lea else (7, 0.30, 24, 0.10))
    seat = box_inflated("lounge_seat", (w, 0.560, 0.092), fab, 1000, 0.027, 0.002, 0.008, bow=(0, 0, 0.006, 0), seed=3, after=sat, **k); seat.parent = root; seat.location = (0, -0.040, 0.3485); seat.rotation_euler = (math.radians(-4.5), 0, 0)
    y, z = at(0.335, -0.0605); back = box_inflated("lounge_back", (w, 0.455, 0.086), fab, 900, 0.034, 0.005, 0.008, bow=(0, 0, 0, 0.005), seed=9, after=leaned, **k); back.parent = root; back.location = (0, y, z); back.rotation_euler = (math.radians(90 - 21), 0, 0); hl.update()
    hl.join([seat, back], "cushions")
    ctx.hs(root, {"prop": True, "mass": 14, "mat": "wood", "collider": "compound", "name": "lounge chair"}); ctx.fx("seat", {"seat": True, "eye": 0.72, "name": "lounge chair"}, (0, -0.06, 0.415), root)
    for sx in (-1, 1):
        x = sx * (W / 2 - T / 2); ctx.col(root, (T, 0.045, 0.52), (x, -0.315, 0.26), (-3.3, 0, 0)); ctx.col(root, (T, 0.045, 0.52), (x, 0.350, 0.26), (11, 0, 0)); ctx.col(root, (0.074, 0.75, 0.024), (x, 0, 0.515), (-2.3, 0, 0))
    ctx.col(root, (iw, 0.62, 0.150), (0, -0.01, 0.335), (-4.5, 0, 0)); y, z = at(0.31, -0.055); ctx.col(root, (iw, 0.56, 0.155), (0, y, z), (69, 0, 0))          # as thick as the crown of the leather: with a flatter box a cushion sank 32 mm into the seat
    del tilt
    return thin(root, 1.0, chair_frame=0.40)
