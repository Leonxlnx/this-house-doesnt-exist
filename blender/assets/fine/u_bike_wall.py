"""A bike parked upright on the wall of the garage: its front wheel hangs over a black steel hook, the rear wheel rests in a small tray. kind: theo | nora | jess (garage/bike, stand folded).
Origin: on the wall, at the height of the middle between the axles, front -Y (the wall is y = 0). It hangs fast (no loose thing: nothing can fall off or float), wheels, pedals and brakes still turn. low(kind) = from the origin down to the lowest point of the rear tyre."""
import math, sys
import hl
if hl.ROOT + "/blender/assets/garage" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/garage")
import bike_geo as bg
META = {"id": "u_bike_wall", "size": [0.60, 1.05, 1.80], "room": "garage"}
OUT = 0.100                                              # so far from the wall the rim lies in the hook

def low(kind): k = bg.K[kind]; return k["wb"] / 2 + k["R"]

def build(ctx, seed=0, kind="nora"):
    root = ctx.root("u_bike_wall"); k = bg.K[kind]; R, wb = k["R"], k["wb"]; blk = ctx.mat("k_black_metal"); air = 0.003
    b = hl.load_asset("garage/bike").build(ctx, kind=kind, seed=seed, stand="up"); b.parent = root; b.location = (0, -air, 0); b.rotation_euler = (-math.pi / 2, 0, math.pi); b.name = "bike"; b["hs"] = "{}"          # forward = up, its wheels to the wall; not loose any more
    ri = R - 0.050; z = wb / 2 + math.sqrt(max(0.0, ri ** 2 - (R - OUT) ** 2)) - 0.007; x = 0.050; r = 0.0055          # under the rim, between two spokes
    P = [hl.box("plate", (0.040, 0.005, 0.150), (x, -0.0025, z - 0.020), blk, None, 0.0012, 2), hl.tube("hook", hl.catmull([(x, -0.004, z), (x, -OUT * 0.55, z), (x, -OUT * 0.94, z), (x - 0.012, -OUT - 0.004, z), (0.0, -OUT - 0.004, z - 0.001), (-0.034, -OUT - 0.004, z), (-0.043, -OUT - 0.004, z + 0.012), (-0.044, -OUT - 0.004, z + 0.034)], 6), r, mat=blk, n=10)]
    zr = -wb / 2; P += [hl.box("tray", (0.062, 0.004, 0.240), (0, -0.002 + 0.0, zr), blk, None, 0.001, 2)] + [hl.box("lip", (0.004, 0.028, 0.240), (s * 0.033, -0.014, zr), blk, None, 0.001, 2) for s in (-1, 1)]
    for sz in (-0.050, 0.050): P.append(hl.cyl("screw", 0.0048, 0.003, (x, -0.0062, z - 0.020 + sz), ctx.mat("nickel_brushed"), None, 0.0004, 12, axis="y"))
    o = hl.join(P, "bike_hook"); o.parent = root; ctx.col(root, (0.10, OUT + 0.01, 0.02), (0, -OUT / 2, z)); ctx.hs(root, {"name": "bike"}); return root
