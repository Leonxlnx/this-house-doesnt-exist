"""Linear chandelier over the dining table: slim aged-brass bar with five linen shades, two rods, long canopy. Origin: ceiling plane, centre; hangs down.
Params: drop (ceiling to the lower edge of the bar), length. Runs along X."""
import hl
from living_common import join_at, thin
from lamp_common import bulb, fitter, lights, shade
import lean
META = {"id": "linear_pendant", "size": [1.52, 0.15, 1.42], "room": "f1_dining"}

@lean.on
def build(ctx, seed=0, drop=1.42, length=1.36, group="f1_dining_accent", watts=22, count=5):
    root = ctx.root("linear_pendant"); br = ctx.mat("liv_brass"); z = -drop + 0.011; P = []; hs, r0, r1 = 0.135, 0.074, 0.050
    P.append(hl.box("canopy", (0.72, 0.115, 0.022), (0, 0, -0.0112), br, None, 0.0025, 3, grain="x"))
    for s in (-1, 1):
        x = s * 0.27; P.append(hl.tube("rod", [(x, 0, -0.020), (x, 0, z)], 0.0048, mat=br, n=16)); P.append(hl.lathe("collar", [(0, -0.0205), (0.0125, -0.0205), (0.0130, -0.024), (0.0110, -0.034), (0.0062, -0.041), (0.0048, -0.0415), (0, -0.0415)], (x, 0, 0), br, None, 24)); P.append(hl.sphere("nut", 0.0050, (s * 0.12, 0, -0.0245), br, None, 14))
        for q in (0.34, 0.68): P.append(hl.cyl("coupling", 0.0066, 0.022, (x, 0, -drop * q), br, None, 0.0012, 18))
        P.append(hl.cyl("socket_ring", 0.0100, 0.026, (x, 0, z - 0.013), br, None, 0.002, 20)); P.append(hl.sphere("end", 0.0135, (s * (length / 2 + 0.004), 0, z), br, None, 20))
    P.append(hl.tube("bar", [(-length / 2, 0, z), (0, 0, z), (length / 2, 0, z)], 0.0085, mat=br, n=20))
    for i in range(count):
        x = (i / (count - 1) - 0.5) * (length - 0.10); zs = z + 0.058
        P.append(hl.lathe("arm", [(0, z + 0.004), (0.0105, z + 0.004), (0.0110, z + 0.010), (0.0060, z + 0.015), (0.0055, z + 0.030), (0.0190, z + 0.034), (0.0200, z + 0.037), (0.0135, z + 0.040), (0.0130, z + 0.066), (0, z + 0.066)], (x, 0, 0), br, None, 24))
        s = shade(ctx, r0, r1, hs, zs, group, n=48); f = fitter(ctx, r0 - 0.002, zs + 0.012, br); f = join_at(f, "fitter"); f.location = (x, 0, 0); P.append(f); s.location = (x, 0, 0); s.parent = root; s.name = f"shade{i}"
        bulb(ctx, z + 0.064, group, root, 0.72, (x, 0)); lights(ctx, root, z + 0.108, r0, group, watts / count, (x, 0), f"light{i}")
    join_at(P, "metalwork", root); ctx.col(root, (length, 0.15, 0.20), (0, 0, z + 0.09))
    return thin(root, 0.42, **{f"shade{i}": 1 for i in range(9)})          # shades: two skins 2 mm apart, a collapse would push one through the other
