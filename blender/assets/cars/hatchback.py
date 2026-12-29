"""Small five door hatchback (invented: Brenner Pim), 4.12 x 1.75 x 1.49 m, wheelbase 2.55. Parameters: paint, plate, lod, trim ("plain" covers, "alloy"), seed."""
import os, sys, hl
_d = os.path.join(hl.ROOT, "blender/assets/cars"); _d in sys.path or sys.path.append(_d)
from parked_common import *                                               # noqa: E402,F401,F403
from parked_common import car, colliders, carry, line_, sticker           # noqa: E402

META = {"id": "hatchback", "size": [1.98, 4.14, 1.50], "room": "ext_street"}
FY, FZ = line_(-2.41, 2.41, -2.06, 2.06), line_(0.375, 1.68, 0.315, 1.480)
BODY = dict(low=[(0.18, 0.795), (0.28, 0.828), (0.42, 0.842), (0.56, 0.852), (0.70, 0.865), (0.82, 0.872), (1.00, 0.875)], crease=(0.800, 0.871, 0.040), lean=(0.26, 0.15), scoop=(0.010, 0.44, 0.065, 0.040), flare=0.012, arch=0.348, axles=(-1.265, 1.275), hub=0.307,
    taper=(-0.45, 0.060, 0.85, 0.055, 0.070), hood=[(-2.15, 0.740), (-1.95, 0.845), (-1.70, 0.905), (-1.35, 0.958), (-0.95, 1.005), (-0.70, 1.030)], hood_crown=0.055, glass=(-0.925, 1.000, 0.62, 0.05, 0.27),
    roof=[(-0.35, 1.392), (-0.10, 1.440), (0.25, 1.475), (0.60, 1.482), (1.00, 1.468), (1.45, 1.432), (1.80, 1.390), (2.10, 1.34)], roof_crown=0.060,
    nose=[(0.16, -1.95), (0.27, -2.030), (0.44, -2.062), (0.62, -2.050), (0.76, -2.010), (0.88, -1.955), (1.05, -1.84)], nose_bow=(0.20, 2.4), tail=[(0.18, 1.99), (0.32, 2.050), (0.48, 2.065), (0.66, 2.055), (0.80, 2.030), (0.95, 1.985), (1.10, 1.920), (1.30, 1.815), (1.50, 1.690)], tail_bow=(0.12, 2.4), floor=0.175, wf=(0.46, 1.52, 0.54), wr=(0.44, 1.50, 0.50))
LINES = carry(FY, FZ, 0.925, clad=0.0, lc_arc=(0.425, 178, 120), lc=[(1.015, 0.82), (1.045, 0.93)], lc_top=1.015, win_r=(0.238, 0.950), win_q=[(1.105, 0.0), (1.42, 0.014), (1.35, None), (1.085, None)], roof_end=(1.660, 1.640), seam=1.50, split_f=[(-1.70, 0.63)], header=(-0.200, 0.10))
VAR = {"plain": (0.311, 0.185, 0.1905, "cover", "k:steel"), "alloy": (0.311, 0.195, 0.2032, "six", "k:alloy")}

def build(ctx, seed=0, paint="red", plate="plate_n2", lod=1, trim="plain", turn=0.0, bare=False):
    b = Body(**BODY)
    root, sh, p = car(ctx, "hatchback", b, LINES, paint, plate, lod, VAR[trim], -0.03, 0.70, tint="cars_glass", trim={"skirt": "k:plastic", "strip": "k:plastic"}, inside="k:grey_int", grille={"bars": 3, "chrome": 0}, plate_z=0.700, plate_rot=-0.5, handles=((-0.02, 0.14), (0.70, 0.86)), mirror_y=-0.60, mirror_mat="k:plastic" if trim == "plain" else None, handle_mat="k:plastic" if trim == "plain" else None, seed=seed, turn=turn)
    colliders(ctx, root, b, 0.18, 0.98, 1.46, -2.05, 2.05, w=0.86, ya=-0.70, yb=1.75); return root
