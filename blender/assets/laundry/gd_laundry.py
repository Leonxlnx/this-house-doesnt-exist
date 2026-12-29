"""Laundry (cook/lanes/E/detail_small.md). Origin: wall plane, front -Y. kind:
rack    drying rack of oak that folds down from the wall, 0.86 wide, 0.60 deep when it is open; z 0 = axis of its hinges. A magnet above the upper rail holds it
valves  white box with the two shut-off valves of the washer, the drain, and the hoses that go down behind the machine. z 0 = middle of the box (down = length of the hoses)"""
import hl, sys
if hl.ROOT + "/blender/assets/garage" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/garage")
from gd_common import *
META = {"id": "gd_laundry", "size": [0.86, 0.05, 0.62], "room": "f1_laundry"}
OAK, BRASS = "@oak_furniture", "@metal_brass_aged"

def rack(k, W=0.860, D=0.580, **_):
    t = 0.020; k.box(OAK, (W, 0.0180, 0.080), (0, -0.0094, -0.0450), bev=0.0020, segs=2, grain="x"); k.box(OAK, (W, 0.0180, 0.070), (0, -0.0094, D + 0.0420), bev=0.0020, segs=2, grain="x"); k.col((W, 0.018, 0.080), (0, -0.009, -0.045)); k.col((W, 0.018, 0.070), (0, -0.009, D + 0.042))
    for x in (-0.36, 0.36):
        k.box(BRASS, (0.050, 0.0016, 0.034), (x, -0.0193, -0.0240), bev=0.0004, segs=1); k.cyl(BRASS, 0.0042, 0.050, (x - 0.025, -0.0222, 0), axis="x", n=10, bev=0)
        for z in (-0.045, D + 0.042): k.lathe(BRASS, [(0, 0.0014), (0.0034, 0.0010), (0.0040, 0), (0, 0)], (x * 1.10, -0.0186, z), (90, 0, 0), n=8)
    f = k.child("drying_rack", (0, -0.0222, 0)); y = -0.0080
    for s in (-1, 1): f.box(OAK, (0.030, t, D), (s * (W / 2 - 0.015), y, D / 2 + 0.0030), bev=0.0020, segs=2, grain="z")
    for z in (0.0180, D - 0.0120): f.box(OAK, (W - 0.0604, t - 0.0004, 0.030), (0, y, z), bev=0.0016, segs=1, grain="x")
    for i in range(6): f.rod(OAK, (-W / 2 + 0.028, y, 0.105 + i * 0.076), (W / 2 - 0.028, y, 0.105 + i * 0.076), 0.0060, 8)
    f.lathe(BRASS, [(0, 0.0180), (0.0080, 0.0170), (0.0105, 0.0130), (0.0070, 0.0075), (0.0050, 0.0040), (0.0080, 0.0), (0, 0)], (0, y - t / 2, D - 0.0120), (90, 0, 0), n=14)
    for x in (-0.36, 0.36): f.box(BRASS, (0.050, 0.0016, 0.026), (x, y - t / 2 - 0.0009, 0.0190), bev=0.0004, segs=1)
    f.box("steel_dark", (0.0300, 0.0100, 0.0006), (0, y, D + 0.0033), bev=0); f.col((W, t, D), (0, y, D / 2 + 0.003)); f.joint(joint="hinge", axis="x", min=0, max=88, name="drying rack", feel="cabinet_soft", part="drying_rack")
    k.box(BRASS, (0.0440, 0.0190, 0.0032), (0, -0.0285, D + 0.0054), bev=0.0008, segs=1); k.box(BRASS, (0.0440, 0.0016, 0.0200), (0, -0.0193, D + 0.0168), bev=0.0004, segs=1);          # magnet over the upper rail and its small iron: nothing to turn that the rack could go through
    k.static()

def valves(k, down=0.300, **_):
    w, h = 0.236, 0.160; k.plate("aged_white", w + 0.030, h + 0.030, 0.0050, (0, 0, 0), 0.006, (w - 0.030, h - 0.030, 0.004), 0.0012); k.box("white", (w - 0.028, 0.0010, h - 0.028), (0, -0.0007, 0), bev=0); k.box("aged_white", (w - 0.030, 0.0350, 0.0040), (0, -0.0180, -h / 2 + 0.0170), bev=0)
    k.cyl("white", 0.0240, 0.0300, (0.070, -0.0290, -h / 2 + 0.0190), n=18, bev=0.001); k.bars("dark_grey", [(0.070, -0.0290, -0.036), (0.070, -0.0290, 0.066), (0.096, -0.034, 0.086), (0.128, -0.042, 0.060), (0.134, -0.044, -0.060), (0.134, -0.046, -down)], 0.0120, 10, 0.026)
    for x, c, cell in ((-0.070, "red", "hot"), (-0.005, "blue", "cold")):
        k.cyl("brass", 0.0100, 0.0300, (x, -0.0005, 0.018), axis="y", n=12, bev=0); k.box("brass", (0.022, 0.024, 0.030), (x, -0.0330, 0.018), bev=0.003, segs=1); k.cyl("brass", 0.0130, 0.0160, (x, -0.0330, -0.014), n=6, bev=0.001); k.box(c, (0.0100, 0.0060, 0.046), (x, -0.0490, 0.030), (0, 18, 0), bev=0.002, segs=1); k.cyl("steel", 0.0040, 0.0060, (x, -0.0480, 0.018), axis="y", n=6, bev=0)
        k.bars("#galv", [(x, -0.0330, -0.012), (x, -0.0330, -0.050), (x, -0.0440, -0.090), (x - 0.010, -0.0440, -down)], 0.0088, 9, 0.030); k.cyl(c, 0.0120, 0.0120, (x, -0.0330, -0.028), n=12, bev=0.001)
    k.static(name="washer valves")

build = table({"rack": rack, "valves": valves})
