"""Cycles reference picture of the assembled house: the ground truth for the realtime picture.

node tools/bl.mjs --timeout 1800 blender/scene/still.py -- --shot S01[,S02] | --pos x,y,z --target x,y,z [--fov 69.4] [--res 960x540] [--samples 96]
     [--rooms all | a,b] [--lights none|all|group,group] [--time afternoon|night] [--exposure 0 | auto] [--out build/stills/S01.png] [--clay]

Camera in Blender coordinates, fov = degrees along the longer side, as in tools/shot.mjs. Presets: cook/shots.json {"S01": {"pos","target","fov","room","time","lights"}} or a list with ids.
The exposure is a plain factor (stops); "auto" brings the log average to 0.30 like the app (app/src/render/config.js LOOK.key). Writes <out>.exr too.
"""
import argparse, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelib as sl
import bpy
import numpy as np
from mathutils import Vector
import daylight, hl
from scenelib import ROOT, SCENE, log

def shots():
    d = sl.read_json(f"{ROOT}/cook/shots.json", {}); d = d.get("shots", d) if isinstance(d, dict) else d
    return {s["id"]: s for s in d} if isinstance(d, list) else {k: v for k, v in d.items() if isinstance(v, dict)}

def auto_exposure(path, key=0.30):
    im = bpy.data.images.load(path); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); L = a.reshape(-1, 4)[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return math.log2(key / math.exp(float(np.log(np.clip(L, 1e-5, 8.0)).mean())))

def main():
    ap = argparse.ArgumentParser(); add = ap.add_argument
    add("--shot"); add("--pos"); add("--target"); add("--fov", type=float); add("--res", default="960x540"); add("--samples", type=int, default=96); add("--rooms", default="all"); add("--lights"); add("--time"); add("--exposure", default="auto"); add("--out"); add("--clay", action="store_true")
    a = ap.parse_args(sl.args_after_dashes()); H = sl.house(); P = shots(); jobs = []
    vec = lambda s: tuple(float(x) for x in s.split(","))
    if a.shot:
        for s in a.shot.split(","):
            if s not in P: print("unknown shot", s, "known:", sorted(P)); continue
            jobs.append((s, dict(P[s])))
    if a.pos: jobs.append(("still", {"pos": vec(a.pos), "target": vec(a.target or "0,0,0")}))
    if not jobs: raise SystemExit("nothing to render: --shot or --pos")
    hl.reset(); sc = bpy.context.scene; have = sorted(f[:-6] for f in os.listdir(SCENE) if f.endswith(".blend")); want = have if a.rooms == "all" else a.rooms.split(","); t = time.time()
    sl.load_rooms(want, sc); docs = [sl.read_json(f"{SCENE}/{r}.json", {}) for r in want]; n = sl.realize_materials(dark_lamps=False); sl.far_ground(sc); log(f"loaded {len(want)} rooms, {len(sc.objects)} objects, {n} materials in {time.time() - t:.0f} s")
    sun = sl.setup_sky(sc); bg = next(x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND"); sl.cycles(sc, a.samples, bounces=10); sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    if a.clay: m = bpy.data.materials.new("_clay"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.6, 0.6, 0.6, 1); sc.view_layers[0].material_override = m
    w, h = map(int, a.res.split("x")); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = 0.02; cam.clip_end = 2000; cam.sensor_fit = "AUTO"
    try: sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError as e: print("view transform:", e)
    emit = [(m, b.inputs["Emission Strength"]) for m in bpy.data.materials if m.get("_real") and m.node_tree for b in m.node_tree.nodes if b.type == "BSDF_PRINCIPLED" and sl.material_type(m.name) == "emissive"]; full = {m.name: s.default_value for m, s in emit}
    for name, s in jobs:
        for o in [o for o in sc.objects if o.name.startswith("portal")]: bpy.data.objects.remove(o)
        sl.portals(sc, daylight.reach(s["room"]) if s.get("room") in sl.INDOOR else set(sl.INDOOR), H)          # Cycles aims at every portal equally often: only those that matter
        night = (a.time or s.get("time", "afternoon")) != "afternoon"; lights = a.lights or [g for g, l in s.get("groups", {}).items() if l] or ("all" if night else "none"); lights = lights if isinstance(lights, str) else ",".join(lights); on = None if lights == "all" else set() if lights == "none" else set(lights.split(","))
        bg.inputs[1].default_value = 0.004 if night else 1.0; sun.hide_render = night
        lamps = [sl.lamp(sc, l) for d in docs for l in d.get("lights", []) if on is None or l["group"] in on]
        for m, k in emit: k.default_value = full[m.name] if lamps else 0.0
        co.location = s["pos"]; co.rotation_euler = (Vector(s["target"]) - Vector(s["pos"])).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(a.fov or s.get("fov", 69.4)); out = a.out if a.out and len(jobs) == 1 else f"{ROOT}/build/stills/{name}.png"; out = out if os.path.isabs(out) else f"{ROOT}/{out}"; os.makedirs(os.path.dirname(out), exist_ok=True); t = time.time()
        bpy.ops.render.render(); r = bpy.data.images["Render Result"]; st = sc.render.image_settings; exr = os.path.splitext(out)[0] + ".exr"; st.file_format = "OPEN_EXR"; st.color_depth = "16"; r.save_render(exr, scene=sc)
        ev = auto_exposure(exr) if a.exposure == "auto" else float(a.exposure); sc.view_settings.exposure = ev; st.file_format = "PNG"; st.color_depth = "8"; r.save_render(out, scene=sc); log(f"WROTE {out} in {time.time() - t:.0f} s, exposure {ev:+.2f} stops")
        for o in lamps: bpy.data.objects.remove(o)

main()
