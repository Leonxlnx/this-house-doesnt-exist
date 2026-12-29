"""The minivan of the Hendersons (invented: Brenner Arbor), 5.14 x 1.98 x 1.76 m, wheelbase 3.02, sliding rear doors with a rail under the quarter window. Parameters: paint, plate, lod, seed."""
import os, sys, hl
_d = os.path.join(hl.ROOT, "blender/assets/cars"); _d in sys.path or sys.path.append(_d)
from parked_common import *                                               # noqa: E402,F401,F403
from parked_common import car, colliders, carry, line_, rail, sticker, np      # noqa: E402

META = {"id": "minivan", "size": [2.24, 5.16, 1.80], "room": "ext_street"}
FY, FZ = line_(-2.41, 2.41, -2.55, 2.58), line_(0.375, 1.68, 0.335, 1.735)
BODY = dict(low=[(0.17, 0.890), (0.28, 0.930), (0.44, 0.950), (0.60, 0.965), (0.78, 0.978), (0.92, 0.986), (1.10, 0.988)], crease=(0.900, 0.984, 0.030), lean=(0.17, 0.12), scoop=(0.010, 0.47, 0.070, 0.030), flare=0.008, arch=0.388, axles=(-1.545, 1.475), hub=0.341,
    taper=(-0.60, 0.060, 1.20, 0.040, 0.050), hood=[(-2.65, 0.800), (-2.45, 0.885), (-2.15, 0.955), (-1.75, 1.020), (-1.35, 1.080), (-1.05, 1.120)], hood_crown=0.065, glass=(-1.270, 1.085, 0.60, 0.05, 0.28),
    roof=[(-0.55, 1.590), (-0.20, 1.668), (0.25, 1.722), (0.80, 1.742), (1.40, 1.738), (2.00, 1.712), (2.40, 1.680), (2.70, 1.65)], roof_crown=0.055,
    nose=[(0.16, -2.43), (0.28, -2.520), (0.46, -2.555), (0.64, -2.540), (0.80, -2.490), (0.94, -2.420), (1.10, -2.30)], nose_bow=(0.22, 2.4), tail=[(0.17, 2.50), (0.32, 2.565), (0.50, 2.585), (0.70, 2.580), (0.90, 2.560), (1.05, 2.535), (1.30, 2.455), (1.55, 2.360), (1.75, 2.27)], tail_bow=(0.09, 2.4), floor=0.160, wf=(0.52, 1.98, 0.57), wr=(0.52, 2.04, 0.50))
LINES = carry(FY, FZ, 1.045, clad=0.0, lc_arc=(0.475, 178, 126), lc=[(1.215, 0.86), (1.240, 1.05)], lc_top=1.235, win_r=(0.292, 1.165), win_q=[(1.335, 0.0), (2.10, 0.006), (2.02, None), (1.325, None)], foot=-0.985, la=[(-1.000, 0.335), (-1.010, 0.58), (-1.005, 0.82), (-0.985, 0.985)], win_f=(-0.780, 0.172), wind=(-1.235, 0.25), hood_rear=(-1.290, 0.23), hs=[(0.822, -1.140), (0.822, -1.40), (0.826, -1.65), (0.835, -1.90)], header=(-0.330, 0.10), roof_end=(2.215, 2.200), seam=2.05, split_f=[(-2.06, 0.70)], belt=(1.045, 0.014))

def build(ctx, seed=0, paint="silver", plate="plate_van", lod=1, turn=0.0, bare=False):
    b = Body(**BODY)
    def extra(sh, p):
        with p.both(): y = np.linspace(1.27, 2.18, 8); rail(p, b.S, np.stack([y, sh.sill(y) - 0.060], 1), 0.016, 0.002, "k:gap", r=0.0006)          # rail of the sliding door
        sticker(p, b.R, (b.R.mid - 0.42, 0.735), 0.13, 0.090, "%otters", 4, 0.0012)          # their girl plays in the same team
    root, sh, p = car(ctx, "minivan", b, LINES, paint, plate, lod, (0.348, 0.235, 0.2159, "ten", "k:alloy"), -0.13, 0.82, tint="cars_glass_dark", trim={"skirt": "k:plastic", "strip": "k:chrome"}, inside="k:grey_int", grille={"bars": 5, "chrome": 0.765}, plate_z=0.790, handles=((-0.06, 0.13), (0.34, 0.53)), mirror_y=-0.83, roof_rails=(-0.05, 1.95, 0.62), seed=seed, turn=turn, extra=extra)
    colliders(ctx, root, b, 0.19, 1.05, 1.73, -2.54, 2.57, w=0.98, ya=-1.0, yb=2.30); return root
