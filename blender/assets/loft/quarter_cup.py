"""Plastic tumbler with a heap of quarters, stands beside the arcade machine. Prop, behaviour quarter_cup."""
import math, random
import hl
from loft_common import *
META = {"id": "quarter_cup", "size": [0.078, 0.078, 0.088], "room": "f3_loft"}

def build(ctx, seed=0, count=38):
    root = ctx.root("quarter_cup"); m, coin = ctx.mat("walnut"), ctx.mat("nickel_brushed"); r = random.Random(seed * 7 + 3); H = 0.086
    P = [hl.lathe("cup", [(0, 0.0016), (0.0245, 0.0016), (0.0262, 0.0004), (0.0275, 0.0006), (0.0285, 0.0030), (0.0352, 0.060), (0.0378, H - 0.003), (0.0390, H - 0.0016), (0.0386, H), (0.0372, H - 0.0006), (0.0364, H - 0.004), (0.0338, 0.060), (0.0270, 0.0046), (0, 0.0046)], (0, 0, 0), m, None, 32)]
    for i in range(3): z = 0.020 + 0.012 * i; P.append(hl.lathe("rib", [(0.0285 + 0.0067 * (z - 0.003) / 0.057 - 0.0002, z - 0.0010), (0.0285 + 0.0067 * (z - 0.003) / 0.057 + 0.0005, z), (0.0285 + 0.0067 * (z - 0.003) / 0.057 - 0.0001, z + 0.0010)], (0, 0, 0), m, None, 32))
    src = hl.lathe("q", [(0, -0.0008), (0.0121, -0.0008), (0.0121, 0.0008), (0.0106, 0.0008), (0.0102, 0.0004), (0, 0.0004)], (0, 0, 0), coin, None, 16); M = []; dark = hl.lathe("fill", [(0.0325, 0.050), (0.0200, 0.0535), (0, 0.0550)], (0, 0, 0), ctx.mat("loft_dark"), None, 24); P.append(dark)
    for i in range(24):
        a, d = r.uniform(0, 6.28), 0.0215 * math.sqrt(r.random()); z = 0.0560 + 0.0110 * (1 - d / 0.0215) * r.random() + 0.00012 * i; M.append(Matrix.Translation((d * math.cos(a), d * math.sin(a), z)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(RAD(r.uniform(4, 26 if d < 0.014 else 16)), 4, "X"))
    P.append(merged("coins", (src, M), coin)); one(P, "cup_mesh", root); ctx.hs(root, {"prop": True, "mass": 0.24, "mat": "plastic", "collider": "compound", "name": "cup of quarters", "behavior": "quarter_cup", "count": count}); ctx.col(root, (0.062, 0.062, 0.080), (0, 0, 0.0404)); return root
