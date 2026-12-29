"""Things screwed to walls, ceilings and doors, all fixed. Origin = middle of the back on the wall plane, front to -Y (smoke_detector: on the ceiling, hangs down).
kind: thermostat, smoke_detector, co_detector (in an outlet), hook (n 0 brass double, 1 black single, 2 white adhesive), key_hook (oak rail, 4 hooks), door_stop_spring (on the baseboard), door_stop_floor (origin on the floor), night_light (in an outlet), chime."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise
META = {"id": "wall_things", "size": [0.12, 0.03, 0.09], "room": "f1_foyer"}

def _slab(k, cell, w, h, y0, y1, r=0.006, soft=0.002, at=(0, 0), **kw):
    """Moulded cover on the wall from depth y0 to y1."""
    sec = lambda a, b, y, q: [(x + at[0], -y, z + at[1]) for x, z in hl.rounded_rect(a, b, max(q, 0.0008), 4)]; return k.loft(cell, [sec(w, h, y0, r), sec(w, h, y1 - soft, r), sec(w - soft * 0.6, h - soft * 0.6, y1 - soft * 0.35, r - soft * 0.3), sec(w - soft * 2, h - soft * 2, y1, r - soft)], angle=40, **kw)

def _screw(k, x, z, y, r=0.0034, a=20): k.lathe("zinc_screw", [(0, -0.0006), (r * 0.7, -0.0010), (r, 0), (r, 0.001), (0, 0.001)], (x, -y, z), (-90, 0, 0), n=12); k.box("rubber", (r * 1.4, 0.0004, r * 0.26), (x, -y - 0.0009, z), (0, a, 0), bev=0); k.box("rubber", (r * 1.4, 0.0004, r * 0.26), (x, -y - 0.0009, z), (0, a + 90, 0), bev=0)

def thermostat(k, **_):
    _slab(k, "aged_white", 0.150, 0.114, 0, 0.0035, 0.008, 0.0012); _slab(k, "white", 0.116, 0.088, 0.003, 0.0250, 0.009, 0.0035); _slab(k, "black", 0.073, 0.052, 0.0245, 0.0256, 0.004, 0.0004, (-0.012, 0.006)); k.picture("thermostat", 0.066, 0.046, (-0.012, -0.02585, 0.006))
    for z, a in ((0.018, 1), (-0.006, -1)): _slab(k, "grey", 0.017, 0.017, 0.0245, 0.0266, 0.005, 0.0010, (0.042, z)); k.extrude("white", [(-0.0036, -0.002 * a), (0.0036, -0.002 * a), (0, 0.003 * a)][::a], 0.0003, (0.042, -0.0266, z), (90, 0, 0), bev=0)
    for i in range(9): k.box("rubber", (0.0022, 0.0006, 0.012), (-0.024 + 0.006 * i, -0.0246, -0.0345), bev=0)
    k.col((0.116, 0.025, 0.088), (0, -0.0125, 0)); k.fixed("thermostat")

def smoke_detector(k, **_):
    i0 = len(k.parts); k.lathe("aged_white", [(0, 0), (0.0655, 0), (0.0660, 0.002), (0.0660, 0.009), (0.0645, 0.010), (0.0645, 0.012), (0.0690, 0.0130), (0.0700, 0.0150), (0.0690, 0.0230), (0.0600, 0.0270)], n=48); k.lathe("rubber", [(0.0600, 0.0265), (0.0565, 0.0268), (0.0565, 0.0345), (0, 0.0345)], n=40); k.lathe("aged_white", [(0.0600, 0.0340), (0.0590, 0.0375), (0.0520, 0.0430), (0.0380, 0.0462), (0.0180, 0.0470), (0.0172, 0.0462), (0.0168, 0.0462), (0.0160, 0.0478), (0, 0.0482)], n=48); k.lathe("aged_white", [(0.0600, 0.0341), (0.0560, 0.0343), (0, 0.0345)], n=40)
    for i in range(28): a = 2 * math.pi * i / 28; k.box("aged_white", (0.0050, 0.0016, 0.0085), (0.0582 * math.cos(a), 0.0582 * math.sin(a), 0.0305), (0, 0, math.degrees(a)), bev=0)
    k.turn(Matrix.Rotation(math.pi, 4, "X"), i0); k.picture("detector_text", 0.052, 0.0157, (0, 0.0300, -0.04665), (-90 + 180, 0, 0)); k.bend(lambda P: P - np.stack([0 * P[:, 0], 0 * P[:, 0], -0.0016 * ((np.hypot(P[:, 0], P[:, 1]) / 0.035) ** 4)], 1)) if False else None; k.cyl("@dt_led_green", 0.0016, 0.0010, (0.026, 0, -0.0470), axis="z", n=8, bev=0)
    k.col((0.120, 0.120, 0.046), (0, 0, -0.023)); k.ctx.fx("led", {"led": "green"}, (0.026, 0, -0.0485), k.root); k.fixed("smoke detector", behavior="smoke_alarm")

def co_detector(k, **_):
    _slab(k, "white", 0.082, 0.120, 0.001, 0.034, 0.014, 0.006); _slab(k, "black", 0.044, 0.018, 0.0335, 0.0345, 0.002, 0.0003, (0, 0.030)); k.text("green", "0", 0.013, (0.012, -0.0348, 0.030), (90, 0, 0), 0.0001); k.cyl("grey", 0.0085, 0.002, (0, -0.0335, -0.004), axis="y", n=20, origin="center", bev=0.0006); k.cyl("@dt_led_green", 0.0014, 0.001, (-0.030, -0.0342, 0.046), axis="y", n=8, bev=0, origin="center")
    for i in range(5): k.box("rubber", (0.030, 0.0005, 0.0016), (0, -0.0341, -0.024 - 0.0050 * i), bev=0)
    k.text("dark_grey", "carbon monoxide alarm", 0.0040, (0, -0.0342, 0.013), (90, 0, 0), 0.0001); k.col((0.082, 0.034, 0.120), (0, -0.017, 0)); k.fixed("carbon monoxide alarm", behavior="smoke_alarm", freq=2950)

def hook(k, n=0, **_):
    if n == 2:
        _slab(k, "white", 0.026, 0.062, 0, 0.0045, 0.011, 0.0018); k.sweep("white", [(0, -0.004, 0.010), (0, -0.008, -0.010), (0, -0.013, -0.024), (0, -0.022, -0.024), (0, -0.026, -0.012)], hl.rounded_rect(0.015, 0.0036, 0.0015, 2), up=(1, 0, 0), smooth=4)
    else:
        c = "brass" if n == 0 else "black_enamel"; S = [(0.020, 0.058), (0.0, 0.066)]; k.extrude(c, [(x * s, z) for s in (1,) for x, z in [(0.0105 * math.cos(a) + 0.003 * math.cos(2 * a) * 0, 0.031 * math.sin(a)) for a in [2 * math.pi * i / 28 for i in range(28)]]], 0.0034, (0, 0, 0), (90, 0, 0), bev=0.0012); [_screw(k, 0, z, 0.0034, 0.0030, 25 + 30 * (z > 0)) for z in (0.0225, -0.0225)]
        lo = [(0, -0.002, -0.006), (0, -0.018, -0.014), (0, -0.034, -0.020), (0, -0.041, -0.010), (0, -0.040, 0.004)]; hi = [(0, -0.002, 0.006), (0, -0.030, 0.012), (0, -0.055, 0.026), (0, -0.062, 0.044)]
        for p in ((lo, hi) if n == 0 else (hi,)): m = (len(p) - 1) * 5 + 1; k.tube(c, p, 0.0042, 10, smooth=5, scale=[1.15 - 0.35 * i / m for i in range(m)]); k.sphere(c, 0.0062, p[-1], 12)
    k.ctx.fx("hang", {"socket": "hook"}, (0, -0.050 if n != 2 else -0.020, 0.030 if n != 2 else -0.018), k.root); k.col((0.024, 0.050, 0.060), (0, -0.025, 0)); k.fixed("hook")

def key_hook(k, n=4, **_):
    w = 0.060 * n + 0.030; k.box("ash", (w, 0.016, 0.062), (0, -0.0081, 0), bev=0.0030, segs=2, grain="x", mode="fit"); [_screw(k, s * (w / 2 - 0.014), 0.018, 0.0162, 0.0032, 40 * s) for s in (-1, 1)]
    for i in range(n): x = (i - (n - 1) / 2) * 0.060; k.lathe("black_enamel", [(0, 0), (0.0070, 0), (0.0070, 0.0015), (0.0030, 0.0030), (0, 0.0030)], (x, -0.0160, -0.004), (90, 0, 0), n=14); k.tube("black_enamel", [(x, -0.016, -0.004), (x, -0.026, -0.005), (x, -0.034, -0.014), (x, -0.038, -0.022), (x, -0.045, -0.018), (x, -0.046, -0.010)], 0.0019, 8, smooth=3); k.ctx.fx(f"hang_{i}", {"socket": "key"}, (x, -0.040, -0.0205), k.root)
    k.col((w, 0.030, 0.062), (0, -0.015, 0)); k.fixed("key rack")

def door_stop_spring(k, **_):
    k.lathe("white_enamel", [(0, 0), (0.0110, 0), (0.0110, 0.0015), (0.0085, 0.0055), (0.0060, 0.0070), (0, 0.0070)], (0, 0, 0), (90, 0, 0), n=18); N = 21; L = 0.056; H = [((0.0066 - 0.0008 * i / (N * 10)) * math.cos(2 * math.pi * i / 10), -0.0065 - L * i / (N * 10), (0.0066 - 0.0008 * i / (N * 10)) * math.sin(2 * math.pi * i / 10) - 0.0045 * (i / (N * 10)) ** 2 * (k.seed % 3)) for i in range(N * 10 + 1)]; k.tube("zinc_screw", H, 0.00118, 5); dz = -0.0045 * (k.seed % 3); k.lathe("aged_white", [(0.0062, 0), (0.0088, 0.0010), (0.0092, 0.012), (0.0075, 0.0165), (0, 0.0175)], (0, -0.0065 - L + 0.004, dz), (90, 0, 0), n=16); k.col((0.018, 0.076, 0.018), (0, -0.038, dz * 0.5)); k.fixed("door stop")

def door_stop_floor(k, **_): k.lathe("steel_brushed", [(0, 0), (0.0215, 0), (0.0220, 0.0020), (0.0205, 0.0140), (0.0150, 0.0215), (0.0070, 0.0245), (0, 0.0250)], n=32); k.lathe("rubber", [(0.0208, 0.0080), (0.0236, 0.0085), (0.0238, 0.0140), (0.0195, 0.0160)], n=32); k.col((0.044, 0.044, 0.024), (0, 0, 0.012)); k.fixed("door stop")

def night_light(k, **_):
    _slab(k, "white", 0.046, 0.066, 0.001, 0.024, 0.010, 0.004); S = [[(x, -y0 - q, 0.012 + z) for x, q in [(0.030 * math.sin(a), 0.030 * math.cos(a) * 0.72) for a in [math.radians(-90 + 180 * i / 14) for i in range(15)]] + [(0.030 * 0.97, 0), (-0.030 * 0.97, 0)][:1] + [(-0.029, 0)]] for z, y0 in ((-0.010, 0.022), (0.052, 0.022))]; k.loft("paint_white", S, angle=60); k.cyl("rubber", 0.0032, 0.0012, (0, -0.0245, -0.022), axis="y", n=12, origin="center", bev=0); k.col((0.058, 0.044, 0.080), (0, -0.022, 0.008)); k.fixed("night light")

def chime(k, **_):
    _slab(k, "aged_white", 0.205, 0.130, 0.0, 0.052, 0.010, 0.006)
    for i in range(12): k.box("rubber", (0.110, 0.0006, 0.0024), (0, -0.0523, -0.033 + 0.0060 * i), bev=0)
    k.col((0.205, 0.052, 0.130), (0, -0.026, 0)); k.fixed("door chime")

build = assembler({"thermostat": thermostat, "smoke_detector": smoke_detector, "co_detector": co_detector, "hook": hook, "key_hook": key_hook, "door_stop_spring": door_stop_spring, "door_stop_floor": door_stop_floor, "night_light": night_light, "chime": chime})
