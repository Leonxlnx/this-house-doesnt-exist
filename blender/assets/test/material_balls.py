"""Shows materials on a bevelled board and a sphere, to judge them next to photos.
Several pictures in one Blender run, light from spec/sky.json (real sky and sun units, Khronos PBR Neutral):
  node tools/bl.mjs blender/assets/test/material_balls.py -- --set heroes1,heroes2,room [--names a,b,c] [--res 960x720] [--samples 48] [--sun 0|1]
  -> build/preview/mat/balls_<set>.png       sets: see SETS, "room" = a small daylit room with a real plank floor, "hall" = 15.8 m of floor, "names" = the list of --names
As an asset for preview.py: --asset test/material_balls --params '{"names":"floor_oak,walnut"}'
"""
import json, math, os, sys
import bpy
import hl
from mathutils import Vector

META = {"id": "material_balls", "size": [1.36, 0.5, 0.75], "room": "test"}
SETS = {
    "heroes1": "floor_oak floor_oak_b walnut cabinet_white cabinet_green quartz_white tile_backsplash marble_white",
    "heroes2": "stainless_brushed metal_brass_aged linen_natural leather_cognac wool_rug concrete brick_fire plaster",
    "metals": "chrome stainless_polished nickel_brushed metal_brass_polished metal_black cast_iron copper aluminium",
    "cloth": "linen_white linen_blue linen_rust cotton_white wool_cream velvet_green denim canvas",
    "stone": "soapstone butcher_block tile_bath_floor tile_bath_wall tile_mud_floor tile_shower grout_light tile_glaze_white",
    "wares": "enamel_white porcelain_white ceramic_glaze_white ceramic_glaze_blue ceramic_speckled stoneware plastic_white plastic_black",
    "rest": "leather_black rubber_black wicker cork paper_white cardboard oak_furniture oak_cabinet",
    "glass": "glass_thin glass_drink glass_frosted glass_amber mirror light_lens screen_black plastic_grey",
    "paint": "paint_wall_white paint_wall_green paint_wall_blue paint_trim_white paint_ceiling_white paint_door_white wood_painted_white drywall_garage",
}
PITCH, COLS = 0.34, 4


def build(ctx, names="floor_oak,walnut,cabinet_white,quartz_white,stainless_brushed,linen_natural,leather_cognac,plaster", labels=True):
    """Rows of four: board (300 x 300 x 20 mm, leaning back a little) with a sphere of 120 mm in front of it."""
    root = ctx.root("material_balls")
    names = names.replace(" ", ",").split(",") if isinstance(names, str) else list(names)
    ink = ctx.mat("plastic_black")
    for i, name in enumerate(n for n in names if n):
        x, row = (i % COLS - (COLS - 1) / 2) * PITCH, i // COLS
        y, z = row * 0.42, row * 0.20
        m = ctx.mat(name)
        if row and i % COLS == 0: hl.box("step", (PITCH * COLS + 0.1, 0.42, 0.20), (0, y + 0.02, z - 0.1001), ctx.mat("paint_wall_white"), root, 0.002)
        hl.box("board", (0.30, 0.020, 0.30), (x, y + 0.11, z + 0.1525), m, root, 0.003, 3, rot=(-8, 0, 0), grain="z")
        hl.sphere("ball", 0.06, (x + 0.05, y - 0.02, z + 0.06), m, root, 64)
        hl.box("chip", (0.09, 0.06, 0.016), (x - 0.095, y - 0.05, z + 0.0085), m, root, 0.002, 3)
        if labels: hl.text("label", name, 0.024, 0.0004, (x - 0.02, y - 0.12, z + 0.015), ink, root)
    return root


def daylight(sun=True):
    """World and sun exactly as the bake and the app see them."""
    sky = json.load(open(f"{hl.ROOT}/spec/sky.json", encoding="utf-8")); sc = bpy.context.scene
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs[1].default_value = sky["skyIntensity"]
    tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = bpy.data.images.load(f"{hl.ROOT}/{sky['hdr']}"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(sky["rotation"])); tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], tex.inputs[0]); nt.links.new(tex.outputs[0], bg.inputs[0])
    if sun:
        L = bpy.data.lights.new("sun", "SUN"); L.energy = sky["sunIntensity"]; L.color = sky["sunColor"]; L.angle = math.radians(sky["sunAngle"]); o = bpy.data.objects.new("sun", L); o.rotation_euler = Vector(sky["toSun"]).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o)
    return sky


def camera(at, to, lens):
    sc = bpy.context.scene; c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); sc.camera = o; c.lens = lens; c.clip_start = 0.01
    o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def render(out, res, samples, exposure):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.exposure = math.log2(exposure); r.filepath = out
    os.makedirs(os.path.dirname(out), exist_ok=True); bpy.ops.render.render(write_still=True); print("WROTE", out, flush=True)


def room(ctx):
    """4.4 x 5 m room, window to the west, plank floor laid by the shell's own code, a few heroes at furniture size."""
    sys.path.insert(0, f"{hl.ROOT}/blender/shell"); import common_shell as cs
    root = ctx.root("room"); X, Y, H = 2.2, 2.5, 2.75; oak = ["floor_oak"] + sorted(k for k in ctx.mats.defs() if k.startswith("floor_oak_"))
    buf = cs.Buf("floor", "test"); cs.boards(lambda r: buf, [("a", -X, X, -Y, Y)], cs.board_rows(-X, X, -Y, Y, 7), 0.0, oak); buf.obj(ctx, root)
    wall, trim = ctx.mat("paint_wall_white"), ctx.mat("paint_trim_white")
    def b(size, at, m, bev=0.0, **k): return hl.box("b", size, at, m, root, bev, **k)
    b((2 * X + 0.4, 0.1, H), (0, Y + 0.05, H / 2), wall); b((2 * X + 0.4, 0.1, H), (0, -Y - 0.05, H / 2), wall); b((0.1, 2 * Y, H), (X + 0.05, 0, H / 2), wall); b((2 * X + 0.4, 2 * Y + 0.4, 0.1), (0, 0, H + 0.05), ctx.mat("paint_ceiling_white"))
    for y0, y1, z0, z1 in ((-Y, -1.0, 0, H), (1.2, Y, 0, H), (-1.0, 1.2, 0, 0.6), (-1.0, 1.2, 2.3, H)): b((0.2, y1 - y0, z1 - z0), (-X - 0.1, (y0 + y1) / 2, (z0 + z1) / 2), wall)
    for y in (-0.98, 0.1, 1.18): b((0.05, 0.05, 1.7), (-X - 0.08, y, 1.45), trim, 0.003)
    b((2 * X, 0.016, 0.14), (0, Y - 0.008, 0.07), trim, 0.003); b((0.016, 2 * Y, 0.14), (X - 0.008, 0, 0.07), trim, 0.003)
    # a run of base cabinets with a quartz top and a backsplash
    for i in range(3): hl.shaker_front(ctx, "door", 0.594, 0.76, ctx.mat("cabinet_green" if i < 2 else "cabinet_white"), at=(-0.9 + i * 0.6, Y - 0.62, 0.49), parent=root); hl.bar_pull(ctx, "pull", 0.16, ctx.mat("metal_brass_aged"), (-0.9 + i * 0.6 + 0.24, Y - 0.64, 0.78), root, vertical=True)
    b((1.8, 0.58, 0.76), (-0.3, Y - 0.31, 0.49), ctx.mat("cabinet_white"), 0.001); b((1.86, 0.65, 0.03), (-0.3, Y - 0.325, 0.885), ctx.mat("quartz_white"), 0.003, segs=3)
    b((1.86, 0.008, 0.55), (-0.3, Y - 0.005, 1.175), ctx.mat("tile_backsplash"), 0.0005, grain="z"); b((0.6, 0.6, 1.8), (1.0, Y - 0.32, 0.9), ctx.mat("stainless_brushed"), 0.004, grain="z")
    # rug, a leather pouf, linen cushion
    b((1.7, 1.2, 0.012), (0.9, -0.5, 0.007), ctx.mat("wool_rug"), 0.004); hl.cushion("pouf", (0.5, 0.5, 0.34), (1.25, -0.35, 0.18), ctx.mat("leather_cognac"), root); hl.cushion("pillow", (0.45, 0.45, 0.15), (0.7, -0.2, 0.09), ctx.mat("linen_natural"), root)
    return root


def hall(ctx):
    """Ground floor size (15.8 x 6.9 m), windows along one side: does the plank floor stay calm over a long view?"""
    sys.path.insert(0, f"{hl.ROOT}/blender/shell"); import common_shell as cs
    root = ctx.root("hall"); X, Y, H = 7.9, 3.45, 3.05; oak = ["floor_oak"] + sorted(k for k in ctx.mats.defs() if k.startswith("floor_oak_"))
    buf = cs.Buf("floor", "test"); cs.boards(lambda r: buf, [("a", -X, X, -Y, Y)], cs.board_rows(-X, X, -Y, Y, 7), 0.0, oak); buf.obj(ctx, root); wall = ctx.mat("paint_wall_white")
    def b(size, at, m=wall): hl.box("b", size, at, m, root, 0)
    b((2 * X, 2 * Y, 0.1), (0, 0, H + 0.05), ctx.mat("paint_ceiling_white")); b((0.1, 2 * Y, H), (X + 0.05, 0, H / 2)); b((0.1, 2 * Y, H), (-X - 0.05, 0, H / 2)); b((2 * X, 0.1, H), (0, Y + 0.05, H / 2)); b((2 * X, 0.16, 0.5), (0, -Y - 0.08, 0.25)); b((2 * X, 0.16, 0.5), (0, -Y - 0.08, H - 0.25))
    for i in range(6): b((0.8, 0.17, H), (-X + 0.4 + i * (2 * X - 0.8) / 5, -Y - 0.08, H / 2))
    b((2.6, 0.9, 0.75), (2.0, 0.6, 0.375), ctx.mat("cabinet_white")); return root


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="heroes1,heroes2"); ap.add_argument("--names", default=""); ap.add_argument("--res", default="960x720"); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--sun", type=int, default=1)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []); res = tuple(map(int, a.res.split("x")))
    for s in a.set.split(","):
        hl.reset(); ctx = hl.Ctx(); sky = daylight(bool(a.sun)); out = f"{hl.ROOT}/build/preview/mat/balls_{s}.png"
        if s == "room":
            room(ctx); hl.update(); camera((1.55, -2.1, 1.5), (-0.55, 1.6, 0.72), 24); render(out, res, a.samples, sky["exposureInterior"]); continue
        if s == "hall":
            hall(ctx); hl.update(); camera((-7.3, -1.2, 1.6), (0.0, 0.5, 0.75), 24); render(out, res, a.samples, sky["exposureInterior"]); continue
        build(ctx, a.names if s == "names" else SETS[s]); hl.update()
        g = bpy.data.materials.new("ground"); g.use_nodes = True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.41, 0.395, 1); g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
        hl.box("ground", (6, 6, 0.02), (0, 0, -0.0101), g, bev=0); hl.box("back", (6, 0.02, 3), (0, 1.0, 1.5), g, bev=0)
        camera((0.0, -1.5, 0.95), (0, 0.20, 0.17), 40); render(out, res, a.samples, sky["exposure"])


if __name__ == "__main__": main()
