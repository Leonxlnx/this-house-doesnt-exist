"""Soundbar under the television: anodised black body with rounded ends, front and top in dark cloth, touch keys, rubber feet, its cable runs into the white channel on the wall (living/tv makes that). 0.90 x 0.085 x 0.062 m. Origin: base, middle; front -Y."""
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_soundbar", "size": [0.90, 0.085, 0.062], "room": "f1_living"}

@lean.on
def build(ctx, seed=0, w=0.90, d=0.084, h=0.058):
    root = ctx.root("soundbar"); m = ctx.mat; metal, cloth, rub = m("liv_metal_black"), m("liv_wool_charcoal"), m("liv_rubber"); z0 = 0.0035; P = []
    P.append(hl.extrude("cloth", hl.rounded_rect(w - 0.016, d, 0.016, 6), h - 0.010, (0, 0, z0 + 0.003), cloth, None, 0.0040, 2)); P.append(hl.extrude("base", hl.rounded_rect(w, d + 0.0010, 0.017, 6), 0.0050, (0, 0, z0), metal, None, 0.0010, 1))
    for s in (-1, 1): P.append(hl.extrude("end", hl.rounded_rect(0.034, d + 0.0012, 0.0165, 6), h - 0.0042, (s * (w / 2 - 0.0170), 0, z0 + 0.0022), metal, None, 0.0022, 2)); P += [hl.cyl("foot", 0.0075, 0.0040, (s * (w / 2 - 0.060), y, 0), rub, None, 0.0006, 12) for y in (-0.022, 0.022)]
    P.append(hl.extrude("panel", hl.rounded_rect(0.110, 0.026, 0.0060, 4), 0.0016, (0, 0.012, z0 + h - 0.0080), m("liv_plastic_black"), None, 0.0005, 1)); zt = z0 + h - 0.0064; W = m("liv_plastic_grey")
    for i, x in enumerate((-0.036, -0.012, 0.012, 0.036)):
        P.append(hl.box("mark", (0.0070, 0.0009, 0.00012), (x, 0.012, zt), W, None, 0)); (P.append(hl.box("mark", (0.0009, 0.0070, 0.00012), (x, 0.012, zt), W, None, 0)) if i == 2 else None)
    P.append(hl.box("badge", (0.026, 0.0008, 0.0046), (0.36, -d / 2 - 0.0002, z0 + 0.012), m("liv_steel"), None, 0)); P.append(hl.box("socket", (0.070, 0.0020, 0.018), (0.02, d / 2 + 0.0002, z0 + 0.024), m("liv_plastic_black"), None, 0.0005, 1))
    P += [hl.tube("cable", hl.catmull([(x, d / 2, z0 + 0.024), (x, d / 2 + 0.018, z0 + 0.024), (x + 0.010, d / 2 + 0.026, z0 + 0.045), (x + 0.016, d / 2 + 0.027, z0 + 0.075)], 4), 0.0022, mat=rub, n=7) for x in (0.0, 0.030)]
    join_at(P, "soundbar", root); ctx.col(root, (w, d, h), (0, 0, z0 + h / 2)); return root
