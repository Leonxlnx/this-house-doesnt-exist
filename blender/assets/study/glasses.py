"""Reading glasses in a thin brass frame with dark ear pieces, folded, lying on their arms: 0.136 x 0.046 x 0.034 m. Origin: middle, underside; the lenses stand at the front (-Y) and lean back a little."""
import math
import hl
from study_common import join_at
import lean
META = {"id": "glasses", "size": [0.136, 0.05, 0.034], "room": "f1_study"}

@lean.on
def build(ctx, seed=0):
    root = ctx.root("glasses"); br, bk, gl = ctx.mat("study_brass_satin"), ctx.mat("study_black_metal"), ctx.mat("study_lens"); P = []; zc = 0.0176; rr = lambda k: [(22.5e-3 * k * math.copysign(abs(math.cos(a)) ** 0.86, math.cos(a)), 16.6e-3 * k * math.copysign(abs(math.sin(a)) ** 0.86, math.sin(a))) for a in [2 * math.pi * i / 40 for i in range(40)]]
    for s in (-1, 1):
        x = s * 0.0325; P.append(hl.tube("rim", [(x + a, -0.0002 + 0.6 * a * a * 10 * 0.1, zc + b) for a, b in rr(1.0)], 0.00085, mat=br, n=8, closed=True)); P.append(hl.extrude("lens", [(x + a, zc + b) for a, b in rr(0.985)], 0.0014, (0, 0.0007, 0), gl, None, 0.0003, 1, plane="xz")); P.append(hl.box("end", (0.0080, 0.0016, 0.0030), (s * 0.0585, 0.0004, zc + 0.0060), br, None, 0.0005, 2)); P.append(hl.cyl("hinge", 0.0013, 0.0046, (s * 0.0630, 0.0020, zc + 0.0037), br, None, 0.0003, 10))
        P.append(hl.tube("pad_arm", [(s * 0.0115, 0.0004, zc + 0.0015), (s * 0.0095, 0.0045, zc + 0.0005), (s * 0.0078, 0.0060, zc - 0.0030)], 0.00045, mat=br, n=6)); P.append(hl.sphere("pad", 1, (s * 0.0072, 0.0062, zc - 0.0042), gl, None, 12, (0.0011, 0.0024, 0.0044)))
        # folded arms, one over the other
        y = 0.0050 + (0.0032 if s > 0 else 0); z = zc + 0.0056; e = -s * 0.056; P.append(hl.sweep("temple", [(s * 0.0628, y - 0.0025, z), (s * 0.0560, y, z), (s * 0.010, y + 0.0010, z), (e * 0.45, y + 0.0010, z)], hl.rounded_rect(0.0010, 0.0030, 0.0004, 2), mat=br)); P.append(hl.tube("sleeve", hl.catmull([(e * 0.40, y + 0.0010, z), (e * 0.75, y + 0.0010, z - 0.0005), (e * 0.95, y + 0.0014, z - 0.0040), (e * 1.06, y + 0.0020, z - 0.0125), (e * 1.09, y + 0.0024, z - 0.0205)], 4), 0.0019, mat=bk, n=10))
    P.append(hl.tube("bridge", hl.catmull([(-0.0108, 0, zc + 0.0036), (-0.0050, -0.0016, zc + 0.0066), (0.0050, -0.0016, zc + 0.0066), (0.0108, 0, zc + 0.0036)], 5), 0.0009, mat=br, n=8)); o = join_at(P, "glasses_body", root); o.rotation_euler = (math.radians(-9), 0, 0)
    ctx.hs(root, {"prop": True, "mass": 0.03, "mat": "metal", "collider": "compound", "name": "reading glasses"}); ctx.col(root, (0.130, 0.012, 0.033), (0, 0.004, 0.0170)); ctx.col(root, (0.120, 0.022, 0.004), (0, 0.010, 0.0030)); return root
