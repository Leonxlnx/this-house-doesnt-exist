"""Matching boxes and what lies on the floor (cook/lanes/E/detail_small.md). Origin: middle of the footprint on the support, front -Y. kind:
box   lidded box of linen, 0.340 x 0.280 x 0.220, brass or black holder with a written card (label = cell without "box_"). Loose. SIZE
tote  big box of dark plastic with a lid that snaps, 0.600 x 0.430 x 0.352, card (label = cell without "tote_"). Loose
stop  rubber wheel stop, 0.55 x 0.15 x 0.09, two bright strips. Fixed, no collider: the car may roll over it
mat   thick rubber mat to stand on, w x d. Fixed
drain square iron grate flush with the slab, 0.24. Fixed"""
import hl, sys
if hl.ROOT + "/blender/assets/garage" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/garage")
from gd_common import *
META = {"id": "gd_store", "size": [0.34, 0.28, 0.22], "room": "garage"}
SIZE = {"box": (0.340, 0.280, 0.220), "tote": (0.600, 0.430, 0.352)}

def box(k, label="paint", metal="@metal_black", cloth="@linen_natural", **_):
    w, d, h = SIZE["box"]; c = 0.050; sag = lambda P: P + np.stack([0.0022 * np.sign(P[:, 0]) * np.cos(P[:, 1] / d * 3) * (np.abs(P[:, 0]) > w * 0.4), 0.0022 * np.sign(P[:, 1]) * np.cos(P[:, 0] / w * 3) * (np.abs(P[:, 1]) > d * 0.4), 0 * P[:, 0]], 1)
    k.soft(cloth, (w - 0.010, d - 0.010, h - 0.006), (0, 0, (h - 0.006) / 2), r=0.005, step=0.09, segs=1, deform=sag); k.soft(cloth, (w, d, c), (0, 0, h - c / 2), r=0.005, step=0.09, segs=1, deform=sag); k.label("&box_" + label, (0, -d / 2 - 0.0012, 0.095), 0.070, metal)
    for s in (-1, 1): k.lathe(metal, [(0.0050, 0), (0.0095, 0), (0.0095, 0.0012), (0.0070, 0.0022), (0.0050, 0.0012)], (s * (w / 2 - 0.0035), 0, 0.110), (0, 90 * s, 0), n=12)
    k.col((w, d, h), (0, 0, h / 2)); k.done(1.6, "cardboard", "storage box", com=(0, 0, 0.09))

def tote(k, label="party", body="#graphite", lid="black", **_):
    w, d, h = SIZE["tote"]; P = lambda *a: [ring_xy(*q, 3) for q in a]
    k.loft(body, P((0.486, 0.316, 0.0, 0.030), (0.500, 0.330, 0.010, 0.036), (0.548, 0.378, 0.292, 0.044), (0.580, 0.410, 0.296, 0.050), (0.580, 0.410, 0.312, 0.050))); k.loft(lid, P((0.592, 0.422, 0.306, 0.052), (w, d, 0.309, 0.054), (w, d, 0.334, 0.054), (0.590, 0.420, 0.341, 0.050), (0.545, 0.375, 0.342, 0.040), (0.535, 0.365, 0.336, 0.036), (0.420, 0.250, 0.336, 0.030), (0.410, 0.240, 0.352, 0.026)))
    for s in (-1, 1):
        k.box("dark_grey", (0.016, 0.110, 0.058), (s * (w / 2 - 0.0020), 0, 0.298), bev=0.004, segs=1)
        for x in (-0.19, 0.19): k.box(body, (0.018, 0.0060, 0.260), (x, s * 0.1790, 0.150), (s * 4.8, 0, 0), bev=0.0015, segs=1)
    y = lambda z: -(0.165 + (z - 0.010) * 0.024 / 0.282); k.stick("&tote_" + label, (0, y(0.175) - 0.0007, 0.175), (4.8, 0, 0), k=1.15); k.col((0.560, 0.390, h), (0, 0, h / 2)); k.done(5.5, "plastic", "storage tote", com=(0, 0, 0.13))

def stop(k, **_):
    L = 0.550; k.extrude("@rubber_black", [(-0.075, 0.0004), (0.075, 0.0004), (0.070, 0.030), (0.036, 0.084), (0.026, 0.090), (-0.026, 0.090), (-0.036, 0.084), (-0.070, 0.030)], L, (-L / 2, 0, 0), plane="yz", bev=0.003, segs=1)
    for x in (-0.17, 0.17): k.box("cream", (0.050, 0.0012, 0.056), (x, -0.0536, 0.0578), (-32.2, 0, 0), bev=0); k.cyl("zinc", 0.0110, 0.0030, (x, 0, 0.0900), n=6, bev=0)
    k.static()

def mat(k, w=1.10, d=0.55, **_):
    m = "@rubber_black"; h = 0.0130; k.extrude(m, hl.rounded_rect(w, d, 0.030, 4), h, (0, 0, 0.0004), plane="xy", bev=0.008, segs=2)
    for i in range(17): y = -d / 2 + 0.045 + (d - 0.090) * i / 16; k.box(m, (w - 0.090, 0.0110, 0.0016), (0, y, h + 0.0010), bev=0)
    k.col((w - 0.01, d - 0.01, h), (0, 0, h / 2)); k.static()

def drain(k, **_):
    w = 0.240; c = "@cast_iron"; k.box("black", (w - 0.010, w - 0.010, 0.0004), (0, 0, 0.0005), bev=0); k.extrude(c, hl.rounded_rect(w, w, 0.006, 2), 0.0030, (0, 0, 0.0004), plane="xy", bev=0.0008, segs=1, holes=[hl.rounded_rect(w - 0.030, w - 0.030, 0.003, 2)])
    for i in range(9): k.box(c, (0.0125, w - 0.0296, 0.0022), (-0.092 + i * 0.023, 0, 0.0016), bev=0)
    k.box(c, (w - 0.0296, 0.012, 0.0024), (0, 0, 0.0017), bev=0); k.static()

build = table({"box": box, "tote": tote, "stop": stop, "mat": mat, "drain": drain})
