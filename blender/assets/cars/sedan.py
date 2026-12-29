"""Mid-size sedan, about ten years old (invented: Brenner Corda), 4.72 x 1.82 x 1.45 m, wheelbase 2.76. For the street and the driveways. Parameters: paint, plate, lod, trim ("plain" = steel wheels with covers, "sport" = dark ten-spoke wheels), seed."""
import os, sys, hl
_d = os.path.join(hl.ROOT, "blender/assets/cars"); _d in sys.path or sys.path.append(_d)
from parked_common import *                                               # noqa: E402,F401,F403
from parked_common import car, colliders, carry, line_, box, sticker      # noqa: E402

META = {"id": "sedan", "size": [2.06, 4.74, 1.46], "room": "ext_street"}
FY, FZ = line_(-2.41, 2.41, -2.37, 2.37), line_(0.375, 1.68, 0.300, 1.435)          # Vale -> this car: door sill 0.375 -> 0.300, roof 1.68 -> 1.435
BODY = dict(low=[(0.17, 0.830), (0.27, 0.862), (0.42, 0.878), (0.56, 0.890), (0.70, 0.902), (0.80, 0.908), (1.00, 0.912)], crease=(0.785, 0.908, 0.034), lean=(0.24, 0.16), scoop=(0.010, 0.44, 0.065, 0.030), flare=0.010, arch=0.372, axles=(-1.415, 1.345), hub=0.328,
    taper=(-0.50, 0.050, 0.90, 0.055, 0.050), hood=[(-2.45, 0.700), (-2.25, 0.790), (-1.95, 0.848), (-1.55, 0.895), (-1.10, 0.940), (-0.80, 0.965)], hood_crown=0.050, glass=(-1.06, 0.938, 0.50, 0.03, 0.24),
    roof=[(-0.40, 1.320), (-0.10, 1.382), (0.25, 1.425), (0.60, 1.436), (1.00, 1.418), (1.40, 1.370), (1.80, 1.300), (2.40, 1.180)], roof_crown=0.055, back=(1.800, 0.985, 0.46, 0.02, 0.12), deck=[(1.20, 1.010), (1.75, 1.010), (2.05, 1.004), (2.40, 0.975)], deck_crown=0.040,
    nose=[(0.15, -2.25), (0.26, -2.340), (0.42, -2.368), (0.58, -2.360), (0.72, -2.325), (0.84, -2.270), (1.00, -2.150)], nose_bow=(0.18, 2.5), tail=[(0.17, 2.27), (0.30, 2.335), (0.48, 2.365), (0.66, 2.360), (0.80, 2.342), (0.94, 2.318), (1.10, 2.250)], tail_bow=(0.13, 2.4), floor=0.165, kr=0.16, wr=(0.48, 1.76, 0.52))
LINES = carry(FY, FZ, 0.96, rear="trunk", lid=(1.835, 1.745, 2.02), roof_end=(1.045, 1.000), gs=[(40, 0.905), (56, 0.875), (62, 0.850), (66, 0.755), (66, 0.690)], gs_lamp=(2, 3), gate=[(0.52, 0.655), (0.0, 0.655)], clad=0.0, lc_arc=(0.455, 178, 122), lc=[(1.105, 0.79), (1.13, 0.90)], lc_top=1.08, win_r=(0.275, 1.035), win_q=None,
    win_f=(-0.645, 0.165), tail_top=[(48, 0.862), (22, 0.858)], tail_tip=(6, 0.838), tail_bot=[(9, 0.790), (28, 0.757), (50, 0.750)], split_r=[(40, 0.665), (16.5, 0.628)], arch_r=33, header=(-0.215, 0.10), seam=1.60)
VAR = {"plain": (0.333, 0.215, 0.2032, "cover", "k:steel"), "alloy": (0.333, 0.215, 0.2159, "ten", "k:alloy"), "sport": (0.333, 0.225, 0.2286, "ten", "k:alloy_dark")}

def build(ctx, seed=0, paint="champagne", plate="plate_n1", lod=1, trim="alloy", turn=0.0, sticker_=None, bare=False):
    b = Body(**BODY); ex = (lambda sh, p: [sticker(p, b.R, (b.R.mid + 0.40, 0.72), *sticker_[1:3], sticker_[0], -2, 0.0012)]) if sticker_ else None
    root, sh, p = car(ctx, "sedan", b, LINES, paint, plate, lod, VAR[trim], -0.08, 0.60, tint="cars_glass", trim={"skirt": "k:plastic", "strip": "k:chrome"}, kind="trunk", inside="k:tan_int" if seed % 2 == 0 else "k:grey_int", grille={"bars": 4, "chrome": 0.640}, plate_z=0.800, plate_rot=0.7, handles=((-0.01, 0.17), (0.80, 0.97)), seed=seed, turn=turn, extra=ex)
    colliders(ctx, root, b, 0.17, 0.95, 1.42, -2.36, 2.36, ya=-0.80, yb=1.45); return root
