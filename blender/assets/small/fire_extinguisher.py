"""5 lb dry chemical extinguisher. bracket=True: hangs on its wall hook, origin = wall plane at the height of the FLOOR of the bottle (put it at z 0.75); it hangs on it as a loose thing ("hang", app/src/behaviors/tumble.js) and can be taken off. bracket=False: stands."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, noise
META = {"id": "fire_extinguisher", "size": [0.13, 0.17, 0.42], "room": "garage"}

def _bottle(k):
    R = 0.057; k.lathe("red_enamel", [(0, 0.008), (R - 0.010, 0.006), (R - 0.004, 0.0), (R - 0.001, 0.0005), (R, 0.006), (R, 0.255), (R - 0.003, 0.276), (R - 0.013, 0.297), (R - 0.028, 0.312), (0.0190, 0.319), (0.0190, 0.330), (0, 0.330)], n=40, dens=0.9); k.wrap("extinguisher", R + 0.0004, 0.152, (0, 0, 0.072), -58, 58, 16)
    k.lathe("chrome", [(0, 0.326), (0.0205, 0.326), (0.0205, 0.340), (0.0165, 0.342), (0.0165, 0.366), (0, 0.366)], n=20); k.box("steel_brushed", (0.024, 0.040, 0.030), (0, 0, 0.352), bev=0.004)
    # carrying handle and lever run to -X
    k.sweep("black_enamel", [(0.016, 0, 0.362), (-0.010, 0, 0.364), (-0.050, 0, 0.356), (-0.092, 0, 0.350), (-0.104, 0, 0.344)], [(-0.011, 0), (-0.011, -0.007), (-0.0094, -0.007), (-0.0094, -0.0014), (0.0094, -0.0014), (0.0094, -0.007), (0.011, -0.007), (0.011, 0)], up=(0, 0, 1), smooth=4); k.sweep("black_enamel", [(0.020, 0, 0.374), (-0.012, 0, 0.384), (-0.056, 0, 0.402), (-0.100, 0, 0.412), (-0.112, 0, 0.408)], [(-0.0115, 0), (-0.0115, -0.009), (-0.0100, -0.009), (-0.0100, -0.0014), (0.0100, -0.0014), (0.0100, -0.009), (0.0115, -0.009), (0.0115, 0)], up=(0, 0, 1), smooth=4); [k.cyl("zinc_screw", 0.0028, 0.026, (x, 0, z), axis="y", n=8, origin="center", bev=0.0004) for x, z in ((0.013, 0.368), (0.004, 0.374))]
    k.tube("zinc_screw", [(-0.008, -0.017, 0.374), (-0.008, 0.016, 0.374)], 0.0014, 6); k.tube("zinc_screw", [(-0.008 + 0.0115 * math.cos(a), -0.017 - 0.0115 + 0.0115 * math.sin(a), 0.374) for a in [2 * math.pi * i / 16 for i in range(16)]], 0.0014, 6, closed=True); k.tube("yellow", [(-0.004, -0.012, 0.366), (0.004, -0.015, 0.380), (-0.010, -0.014, 0.388), (-0.016, -0.012, 0.374), (-0.004, -0.012, 0.366)], 0.0009, 4)          # pin and seal
    k.lathe("chrome", [(0, 0), (0.0155, 0), (0.0165, 0.002), (0.0165, 0.010), (0.0150, 0.011), (0.0150, 0.009), (0, 0.009)], (0, -0.018, 0.350), (90, 0, 0), n=24); k.picture("gauge", 0.0296, 0.0296, (0, -0.0272, 0.350)); o = k.parts[-1]
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data)          # round dial from the square print
    for i in range(12): a = 2 * math.pi * i / 12; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0146 * math.cos(a), 0, 0.350 + 0.0146 * math.sin(a)), plane_no=(math.cos(a), 0, math.sin(a)), clear_outer=True)
    bm.to_mesh(o.data); bm.free(); k.tube("rubber", [(0.018, 0, 0.352), (0.044, 0, 0.352), (0.070, 0, 0.325), (0.073, 0, 0.270), (0.071, 0, 0.200), (0.069, 0, 0.150)], 0.0068, 10, smooth=5); k.lathe("black", [(0, 0), (0.0100, 0), (0.0105, 0.004), (0.0078, 0.045), (0.0085, 0.060), (0, 0.060)], (0.069, 0, 0.096), n=14); k.sweep("rubber", [(0.050, 0.012, 0.165), (0.066, 0.011, 0.165), (0.079, 0.004, 0.165), (0.079, -0.004, 0.165), (0.066, -0.011, 0.165), (0.050, -0.012, 0.165)], hl.rounded_rect(0.012, 0.0022, 0.0008, 1), up=(0, 0, 1), smooth=3)
    a = -0.35; i0 = len(k.parts); k.picture("inspection", 0.050, 0.080, (0, 0, -0.040), nx=2, ny=6, fn=lambda P: P + np.stack([0 * P[:, 0], -0.006 * (P[:, 2] / 0.04) ** 2, 0 * P[:, 0]], 1)); k.picture("inspection", 0.050, 0.080, (0, 0.0006, -0.040), (0, 0, 180), nx=2, ny=6, fn=lambda P: P * [1, 1, 1] + np.stack([0 * P[:, 0], 0.006 * (P[:, 2] / 0.04) ** 2, 0 * P[:, 0]], 1)); k.tube("aged_white", [(0, 0, -0.004), (0.004, 0.004, 0.018), (0.014, 0.016, 0.034)], 0.0006, 4); k.turn(Matrix.Translation((-0.030, -0.0480, 0.328)) @ Matrix.Rotation(math.radians(-32), 4, "Z") @ Matrix.Rotation(math.radians(-13), 4, "X") @ Matrix.Rotation(math.radians(7), 4, "Y"), i0)

def build(ctx, bracket=True, seed=0, **_):
    root = ctx.root("fire_extinguisher"); k = Kit(ctx, root, seed); y = -0.072
    if bracket:
        k.box("steel_dark", (0.034, 0.0030, 0.120), (0, -0.0015, 0.335), bev=0.0006, segs=1); k.box("steel_dark", (0.016, 0.044, 0.0030), (0, -0.024, 0.344), bev=0.0006, segs=1); k.box("steel_dark", (0.016, 0.0030, 0.018), (0, -0.045, 0.352), bev=0.0006, segs=1); [k.lathe("zinc_screw", [(0, -0.0022), (0.0035, -0.0016), (0.0045, 0), (0, 0)], (0, -0.0031, z), (-90, 0, 0), n=10) for z in (0.290, 0.384)]; k.fixed("extinguisher bracket")
        b = k.child("bottle", (0, y, 0)); _bottle(b); extra = {"hang": [0, 0.027, 0.345]}
    else: b, extra = k, {}; _bottle(b)
    b.fx("nozzle", {"fx": "nozzle"}, (0.069, 0, 0.094), (90, 0, 0))
    b.col((0.110, 0.110, 0.300), (0, 0, 0.150), kind="cylinder"); b.col((0.140, 0.026, 0.080), (-0.040, 0, 0.372)); b.col((0.018, 0.018, 0.180), (0.070, 0, 0.190)); b.done(4.2, "metal", "fire extinguisher", com=(0, 0, 0.145), behavior="sprayer", jet="powder", **extra); return root
