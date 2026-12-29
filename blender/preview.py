"""Preview one asset in a neutral daylight room set (Cycles CPU).
node tools/bl.mjs blender/preview.py -- --asset kitchen/fridge_french [--view three|front|back|left|right|top|close] [--open 0..1] [--seed 0] [--res 960x720] [--samples 48] [--target x,y,z --dist 0.4 --az 30 --el 20] [--params '{"k":1}'] [--out path.png] [--lens 26]
Several views at once: --view three,close,back
"""
import bpy, sys, os, math, json, time, argparse
import hl, lint
from mathutils import Vector
ap = argparse.ArgumentParser()
ap.add_argument("--asset", required=True); ap.add_argument("--view", default="three"); ap.add_argument("--open", type=float, default=0); ap.add_argument("--seed", type=int, default=None)
ap.add_argument("--res", default="960x720"); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--target"); ap.add_argument("--dist", type=float); ap.add_argument("--az", type=float); ap.add_argument("--el", type=float)
ap.add_argument("--params", default="{}"); ap.add_argument("--out"); ap.add_argument("--lens", type=float, default=35); ap.add_argument("--nowall", action="store_true"); ap.add_argument("--wire", action="store_true")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
hl.reset(); sc = bpy.context.scene; ctx = hl.Ctx(); t0 = time.time()
mod = hl.load_asset(a.asset); p = json.loads(a.params)
if a.seed is not None: p["seed"] = a.seed
root = mod.build(ctx, **p); hl.update()
if a.open: hl.set_open(root, a.open)
lo = Vector((1e9,) * 3); hi = -lo; n = 0
for o in hl.walk(root):
    if o.type == "MESH" and not o.name.startswith("col_"):
        n += 1
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    if o.name.startswith("col_"): o.hide_render = True
size = hi - lo; cen = (lo + hi) / 2; R = max(size.length / 2, 0.03)
print(f"ASSET {a.asset}: bbox {tuple(round(v,3) for v in lo)} to {tuple(round(v,3) for v in hi)}, size {tuple(round(v,3) for v in size)}, objects {n}, tris {hl.tris(root)}, build {time.time()-t0:.1f} s")
for line in lint.check(root, ctx.mats.defs()): print("  CHECK", line)
# room set
def m(name, c, r):
    k = bpy.data.materials.new(name); k.use_nodes = True; b = k.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return k
F = max(4, R * 9); fz = min(lo.z, 0)
fl = hl.box("_floor", (F * 2, F * 2, 0.02), (cen.x, cen.y, fz - 0.0101), m("_f", (0.36, 0.345, 0.325), 0.45), bev=0)
if not a.nowall: hl.box("_wall", (F * 2, 0.02, F * 2), (cen.x, hi.y + max(0.012, 0.0), cen.z), m("_w", (0.66, 0.655, 0.64), 0.8), bev=0)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.88, 0.94, 1.0, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.95
def area(loc, tgt, size, e, col):
    L = bpy.data.lights.new("a", "AREA"); L.shape = "RECTANGLE"; L.size = size[0]; L.size_y = size[1]; L.energy = e; L.color = col; o = bpy.data.objects.new("a", L); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
D = R * 3.2
area(cen + Vector((-D * 0.9, -D * 0.75, D * 0.8)), cen, (D * 0.8, D * 1.0), 17 * D * D, (1.0, 0.965, 0.91))
area(cen + Vector((D * 1.1, -D * 0.9, D * 0.5)), cen, (D * 0.5, D * 1.2), 4.5 * D * D, (0.92, 0.96, 1.0))
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = a.lens; cam.clip_start = 0.005
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 8; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
rw, rh = map(int, a.res.split("x")); sc.render.resolution_x = rw; sc.render.resolution_y = rh; sc.render.resolution_percentage = 100
try: sc.view_settings.view_transform = "Khronos PBR Neutral"   # keeps material colours true, like the app
except Exception as e: print("view", e)
V = {"three": (-32, 18), "front": (0, 6), "back": (180, 15), "left": (-90, 8), "right": (90, 8), "top": (0, 80), "close": (-24, 22), "low": (-28, -5)}
for v in a.view.split(","):
    az, el = V.get(v, V["three"]); az = a.az if a.az is not None else az; el = a.el if a.el is not None else el
    tgt = Vector(map(float, a.target.split(","))) if a.target else cen.copy()
    fov = 2 * math.atan(18 / a.lens * min(1, rh / rw * 1.0)); d = a.dist or R / math.sin(fov / 2) * 0.92
    if v == "close" and not a.dist: d = max(0.18, min(0.45, d * 0.4))
    if v == "back" and not a.nowall:
        for o in list(sc.objects):
            if o.name.startswith("_wall"): o.hide_render = True
    A, E = math.radians(az), math.radians(el); dirv = Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E)))
    co.location = tgt + dirv * d; co.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
    out = a.out or f"{hl.ROOT}/build/preview/{a.asset.replace('/', '__')}_{v}{'_open' if a.open else ''}.png"
    os.makedirs(os.path.dirname(out), exist_ok=True); sc.render.filepath = out
    t = time.time(); bpy.ops.render.render(write_still=True); print(f"WROTE {out} ({time.time()-t:.0f} s)")
