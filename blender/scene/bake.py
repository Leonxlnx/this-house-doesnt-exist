"""Bakes the light of rooms: one map "sky" (sky light + bounced sun) and one per light group, plus the probe grid of every room.

node tools/again.mjs blender/scene/bake.py -- --rooms f1_foyer,f1_kitchen [--spp 128] [--step 32] [--groups auto|sky|main|evening|rest|doors|a,b] [--probe-step 0.8] [--force] [--clean] [--alone]

Bakes add up: every pass has --step samples and a seed of its own and is added to build/lm/raw/<room>_<group>_noisy.npz at once, so a power cut costs
one pass, and a room gets better with every run that asks for more --spp. After 2, 4, 8, 16 ... passes the map is cleaned (clean.py), written to
build/lm/ and packed for the app. --clean does only that, for every map that has samples, for example after a change in clean.py.

How: a white copy of all lightmapped surfaces (build/scene/<room>.bake.npz) floats 0.2 mm above the real ones, invisible to every ray, and is
the only thing that is baked. So the result is irradiance / pi, without tricks for metal or varnish, while the real materials do the bouncing.
Rooms get their daylight from glowing sheets in the windows and from the patches the sun makes on floors and counters (daylight.py), not from the sky
itself: that takes about twenty times fewer samples. Outdoors sky and sun shine, and the sun does not light the copy directly (light linking), because
the app draws direct sunlight itself.
Surfaces behind doors and drawer fronts ("inner") are baked in a second shot without those moving parts, otherwise every cupboard would be black inside.

Rooms that see each other (daylight.SIGHT, OPEN) are one picture. They are baked in one fixed order (ORDER), all of them to 2 passes, then to 4, 8 ... passes. A room
whose neighbours still have the light of another garden, or old light on a changed room, takes them along by itself (--alone: it does not). The app gets the
new light when all rooms that see each other have it. What is not final is listed at the end and in build/bake_state.txt.
"""
import argparse, json, math, os, struct, subprocess, sys, time, traceback, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelib as sl
import bpy
import numpy as np
import hl, borders, calm, carry, clean, daylight, inside, probes
import level as seams
from scenelib import BUILD, SCENE, log

VERSION = 8                       # of the baking itself: raising it throws all samples away
FINISH = f"9-{round(carry.DIM * 100)}-{round(carry.ASIDE * 100)}"          # of the clean-up: raising the 8, or changing DIM or ASIDE in carry.py, only cleans again. The app sees it in the names of the files
LIFT = 0.0002
INNER = 0.8                       # an open door or drawer still takes some of the light away
OPEN = {"f1_kitchen": ["f1_dining", "f1_living"], "f1_dining": ["f1_kitchen", "f1_living"], "f1_living": ["f1_dining", "f1_kitchen"], "f1_foyer": ["f2_hall", "f1_dining", "f1_kitchen"], "f2_hall": ["f1_foyer"], "f3_loft": ["f1_foyer"]}
MOST_GROUPS = 12                  # maps of lamps per room, the same number as MAX_GROUPS in app/src/world/shader.js
ORDER = ("f1_living", "f1_dining", "f1_kitchen", "f1_foyer", "f2_hall", "f1_study", "f1_mudhall", "f3_loft", "f2_office", "f1_powder", "f1_laundry", "f2_primary", "f2_primary_bath", "f2_closet", "f2_kid", "f2_guest", "f2_hallbath", "garage")          # the great room first: the pictures are judged there; outdoors last
ENOUGH, NOISE = 128, 0.03         # samples of a final map, and the most noise it may have left: the same numbers as in pack.mjs (FINAL, NOISE)
def pairs():
    """Rooms that see each other: {(a, b)}."""
    return {tuple(sorted(p)) for p in [*daylight.SIGHT, *((a, b) for a, bs in OPEN.items() for b in bs)]}

def together(rooms):
    """The rooms and all that can be seen from them, over any number of doors."""
    out, n = set(rooms), 0
    while n != len(out): n = len(out); out |= {x for p in pairs() if set(p) & out for x in p}
    return out
def sees(r): return sorted({q for p in pairs() if r in p for q in p} - {r})
def rank(r): return ORDER.index(r) if r in ORDER else len(ORDER) + sl.is_outdoor(r)

# ------------------------------------------------------------------ pictures (only for looking, the app gets BC6H from pack.mjs)
def png(path, a):
    """8-bit RGB picture, first row on top."""
    h, w = a.shape[:2]; d = np.zeros((h, w * 3 + 1), np.uint8); chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    d[:, 0] = 2; rows = a.reshape(h, -1).astype(np.int16); d[1:, 1:] = (rows[1:] - rows[:-1]) & 255; d[0, 1:] = rows[0]        # "up" filter
    sl.write_atomic(path, b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(d.tobytes(), 6)) + chunk(b"IEND", b""))

def encode(a, ok):
    """linear = rgb^2 * scale. a has its first row at the bottom (Blender)."""
    v = a[ok]; top = float(np.quantile(v.max(1), 0.9995)) if len(v) else 1.0; scale = max(top * 1.08, 1e-5); return np.clip(np.rint(np.sqrt(np.clip(a / scale, 0, 1)) * 255), 0, 255).astype(np.uint8)[::-1], scale

# ------------------------------------------------------------------ samples on disk
class Samples:
    """Two independent halves of all passes of one map. Every pass goes to the half that has less.
    view: what the windows showed (daylight.Daylight.name), None for lamps and outdoors. n: samples since the room was assembled the last time. ca, cb: samples of every texel, more than n where older ones still hold (carry.py)."""
    def __init__(self, path, key, layout, fresh=False):
        self.path, self.key, self.layout, self.view = path, key, layout, None; self.empty()
        try:
            with np.load(path) as f: self.stored = not fresh and "layout" in f.files and (str(f["key"]), str(f["layout"])) == (key, layout); self.n = [int(x) for x in f["n"]] if self.stored else [0, 0]; self.view = str(f["view"]) if "view" in f.files else None
        except (OSError, ValueError, KeyError): self.empty()
    def empty(self): self.n, self.z, self.stored = [0, 0], None, False
    @property
    def spp(self): return sum(self.n)
    def load(self):
        if self.z is None and self.stored:
            with np.load(self.path) as f: self.z = {k: f[k].astype(np.float32) for k in ("a", "b", "pa", "pb")}; self.z.update({k: f[k] for k in ("ca", "cb", "pn", "mask")})
        return self.z
    def add(self, pic, mask, sh, spp):
        self.load(); z = self.z; h = "ab"[0 if self.n[0] <= self.n[1] else 1]; i = "ab".index(h)
        if z is None: z = self.z = {"a": np.zeros_like(pic), "b": np.zeros_like(pic), "ca": np.zeros(mask.shape, np.uint16), "cb": np.zeros(mask.shape, np.uint16), "pa": np.zeros_like(sh), "pb": np.zeros_like(sh), "pn": np.zeros(2), "mask": mask}
        if z["pa"].shape != sh.shape: z.update(pa=np.zeros_like(sh), pb=np.zeros_like(sh), pn=np.zeros(2))
        z[h] += (pic - z[h]) * (spp / (z["c" + h].astype(np.float32) + spp))[..., None]; z["c" + h] += np.uint16(spp); z["p" + h] += (sh - z["p" + h]) * np.float32(spp / (z["pn"][i] + spp)); z["pn"][i] += spp; z["mask"] = z["mask"] | mask; self.n[i] += spp
        t = f"{self.path}.tmp.npz"; np.savez(t, **{**z, "a": z["a"].astype(np.float16), "b": z["b"].astype(np.float16)}, key=self.key, layout=self.layout, view=self.view or "", n=np.array(self.n)); os.replace(t, self.path); self.stored = True
    def probes(self): z = self.load(); return ((z["pa"] * z["pn"][0] + z["pb"] * z["pn"][1]) / z["pn"].sum()).astype(np.float32)

# ------------------------------------------------------------------ bake target
def trim(npz, useless):
    """Drops what would cost time for nothing: triangles that own no texel, or only useless ones. Large ones (a wall behind cabinets) are cut up for that.
    Returns (P, N, uv, chart), still back to front per chart."""
    P, N, uv, c, S = npz["P"], npz["N"], npz["uv"], npz["chart"], int(npz["size"])
    for last in (False, False, False, False, True):
        tid = inside.raster({"size": S, "P": P, "uv": uv})[0]; on = tid >= 0; total = np.bincount(tid[on], minlength=len(P)); live = np.bincount(tid[on & ~useless], minlength=len(P)); keep = live > 0; cut = keep & (total > 150) & (live < 0.9 * total) & (not last)
        i = np.repeat(np.arange(len(P)), np.where(cut, 4, 1) * keep); first = np.concatenate(([True], i[1:] != i[:-1])) if len(i) else np.zeros(0, bool); start = np.maximum.accumulate(np.where(first, np.arange(len(i)), 0)); sub = np.where(cut[i], np.arange(len(i)) - start, -1)
        def split(v):
            v = v[i].copy(); m = [(v[:, a] + v[:, b]) / 2 for a, b in ((0, 1), (1, 2), (2, 0))]; o = v.copy()
            for k, tri in enumerate(((v[:, 0], m[0], m[2]), (m[0], v[:, 1], m[1]), (m[2], m[1], v[:, 2]), (m[0], m[1], m[2]))):
                q = sub == k
                for j in range(3): o[q, j] = tri[j][q]
            return o
        P, N, uv, c = split(P), split(N), split(uv), c[i]
        if not cut.any(): break
    return P, N, uv, c

def receiver(P, N, uv, size, name, grid=None):
    """The white copy, with the probe quads as a second material. Returns (object, lightmap image, probe image)."""
    PP, PN, PU, PS = grid.quads() if grid else (np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3, 2)), 4)
    T = len(P); P2 = np.concatenate([P + N * LIFT, PP]).reshape(-1, 3); N2 = np.concatenate([N, PN]).reshape(-1, 3); U2 = np.concatenate([uv, PU]).reshape(-1, 2); n = len(P2)
    me = bpy.data.meshes.new("_receiver"); me.vertices.add(n); me.vertices.foreach_set("co", P2.astype(np.float32).ravel()); me.loops.add(n); me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32)); me.polygons.add(n // 3); me.polygons.foreach_set("loop_start", np.arange(0, n, 3, dtype=np.int32))
    mi = np.zeros(n // 3, np.int32); mi[T:] = 1; me.polygons.foreach_set("material_index", mi); layer = me.uv_layers.new(name="LM"); layer.uv.foreach_set("vector", U2.astype(np.float32).ravel()); images = []
    for kind, s in (("lm", size), ("probe", PS)):
        im = bpy.data.images.new(f"_{name}_{kind}", s, s, alpha=True, float_buffer=True, is_data=True); m = bpy.data.materials.new(f"_{kind}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
        nt.links.new(d.outputs[0], out.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; me.materials.append(m); images.append(im)
    me.update(calc_edges=True); me.shade_smooth(); me.normals_split_custom_set(np.asarray(N2, np.float32).tolist()); o = bpy.data.objects.new("_receiver", me); bpy.context.scene.collection.objects.link(o)
    for v in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(o, f"visible_{v}", False)      # camera stays on: Cycles drops objects that nothing can see, and a bake has no camera rays
    return o, images[0], images[1]

def shoot(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True, target="IMAGE_TEXTURES", uv_layer="LM")

def pixels(im):
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); return np.where(np.isfinite(a[..., :3]), a[..., :3], 0), a[..., 3] > 0.5

# ------------------------------------------------------------------ one room
class Target:
    """Everything about a room that its maps share. The white copies exist only while it is baked."""
    def __init__(self, r, doc, npz, solid, load, probe_step):
        t = time.time(); self.id, self.doc, self.npz = r, doc, npz; self.atlas = A = clean.Atlas(npz); self.store = f"{BUILD}/lm/raw/{r}"; os.makedirs(os.path.dirname(self.store), exist_ok=True); self.white = []
        self.covered, note = self.hidden(solid, sl.sha(doc["bake"], sl.file_sig(inside.__file__), load)); self.grid = probes.Grid(*probes.region(r, doc["aabb"], probe_step)); self.inner = npz["inner"][A.at] & A.on
        log(f"{r}: {len(npz['P'])} triangles, atlas {A.size}, {A.on.mean():.0%} in charts, {(self.covered & A.on).sum() / A.on.sum():.0%} of that covered, {self.inner.mean():.0%} behind doors, {self.grid.total} probes, {note}, {time.time() - t:.0f} s")
    def hidden(self, solid, key):
        """Texels inside of something or without a surface. Kept on disk: finding them takes minutes in a room full of things."""
        f = f"{self.store}_inside.npz"
        try:
            with np.load(f) as z:
                if str(z["key"]) == key: return z["useless"], str(z["note"]) + " (from the last run)"
        except (OSError, ValueError, KeyError): pass
        inner, slot, surface, note = inside.texels(self.npz, solid, self.atlas.on); useless = inner | slot | ~surface; np.savez_compressed(f + ".tmp.npz", key=key, useless=useless, note=note); os.replace(f + ".tmp.npz", f); return useless, note
    def aim(self, link):
        if self.white: return
        P, N, uv, c = trim(self.npz, self.covered); back = self.npz["inner"][c]; S = self.atlas.size; self.white = [receiver(P[~back], N[~back], uv[~back], S, self.id, self.grid)] + ([receiver(P[back], N[back], uv[back], S, self.id + "_inner")] if back.any() else [])
        for o, *_ in self.white: link.objects.link(o)
        for c in link.collection_objects: c.light_linking.link_state = "EXCLUDE"
    def drop(self):
        for o, *images in self.white:
            me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); [bpy.data.images.remove(i) for i in images]
        self.white = []
    def shot(self, moves):
        """One pass: (picture, mask, probe coefficients)."""
        shoot(self.white[0][0]); pic, mask = pixels(self.white[0][1]); sh = self.grid.fit(*pixels(self.white[0][2])).astype(np.float32)
        if len(self.white) > 1:
            for o in moves: o.hide_render = True
            try: shoot(self.white[1][0])
            finally:
                for o in moves: o.hide_render = False
            p2, m2 = pixels(self.white[1][1]); pic[m2] = p2[m2] * INNER; mask |= m2
        return pic, mask, sh

# ------------------------------------------------------------------ main
def shades(sc, group, lamps):
    """Meshes of the lamps of a group that count as loose and would be missing: shade, body. Without them a table lamp is a bare bulb. The bulb is left out: its light is the lamp itself. matrix_basis: the world matrix of something hidden is not kept up to date."""
    at = [(l["M"][3], l["M"][7], l["M"][11]) for l in lamps]; return [o for o in sc.objects if o.type == "MESH" and o.get("loose") and (o.get("group") == group or o.name.split(".")[0] in ("lamp_body", "table_lamp", "lamp_jug", "lamp_bed")) and not all(sl.material_type(sl.base(m.name)) == "emissive" for m in o.data.materials if m) and any(math.dist(o.matrix_basis.translation, p) < 0.65 for p in at)]

def lamp_groups(r, docs, want):
    """Light groups with a map of their own: lamp_groups.json says which lamps shine into which room, in three stages: evening (what is on between 7 and 11 pm), rest (the
    other switches of the room and of the great room), doors (a lamp next door nobody has on). A room without a line there: its own _main and _accent and those of the rooms open to it. Lamps in appliances are small real lights in the app."""
    table = (sl.read_json(f"{os.path.dirname(os.path.abspath(__file__))}/lamp_groups.json", {}) or {}).get(r)
    if table:
        there = {l["group"] for d in docs.values() for l in d.get("lights", [])}; stage = {k: [g for g in table.get(k, []) if g in there] for k in ("evening", "rest", "doors")}; order = [g for gs in stage.values() for g in gs][:MOST_GROUPS]
        if want in stage: return [g for g in stage[want] if g in order]
        return {"auto": ["sky", *order], "sky": ["sky"], "main": ["sky", *(g for g in order if g == f"{r}_main")]}.get(want) or [g for g in want.split(",") if g == "sky" or g in order]
    watts = {}
    for q in [r, *OPEN.get(r, [])]:
        for l in (docs.get(q) or {}).get("lights", []):
            if l["group"].endswith(("_main", "_accent")): watts.setdefault(l["group"], [0, 0]); watts[l["group"]][q != r] += l["watts"]
    order = sorted(watts, key=lambda g: (-watts[g][0], -watts[g][1])); usual = order[:MOST_GROUPS]
    if want == "auto":
        if len(order) > MOST_GROUPS: log(f"{r}: more than {MOST_GROUPS} light groups, no map for {order[MOST_GROUPS:]}")
        return ["sky", *usual]
    return {"sky": ["sky"], "main": ["sky", *(g for g in order if g == f"{r}_main")]}.get(want) or [g for g in want.split(",") if g == "sky" or g in order]

def packer():
    """Hands finished maps to the app in the background (pack.mjs), one run at a time."""
    state = {"p": None}
    def go():
        if state["p"] and state["p"].wait(): log("pack.mjs failed, see build/lm/pack.log")
        state["p"] = subprocess.Popen(["node", f"{sl.ROOT}/blender/scene/pack.mjs", "--rooms", "none"], cwd=sl.ROOT, stdout=open(f"{BUILD}/lm/pack.log", "w"), stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return go, lambda: state["p"] and state["p"].wait()

def light_key(r, lamps, sky, probe_step=0.8, bounces=6): return sl.sha(VERSION, probe_step, bounces, sl.LAMP, lamps or [sky["key"], 0 if sl.is_outdoor(r) else daylight.VERSION])

def main():
    ap = argparse.ArgumentParser(); add = ap.add_argument; add("--rooms", required=True); add("--spp", type=int, default=128, help="samples a map should have in the end"); add("--step", type=int, default=32, help="samples per pass"); add("--groups", default="auto"); add("--probe-step", type=float, default=0.8); add("--bounces", type=int, default=6)
    add("--force", action="store_true", help="throw the samples away"); add("--clean", action="store_true", help="no new samples, only clean what is there"); add("--only-near", action="store_true", help="load only the rooms next to the baked ones"); add("--alone", action="store_true", help="do not take along the rooms next door whose light is older"); a = ap.parse_args(sl.args_after_dashes())
    H = sl.house(); hl.reset(); sc = bpy.context.scene; have = sorted(f[:-6] for f in os.listdir(SCENE) if f.endswith(".blend")); docs = {r: d for r in have for d in [sl.read_json(f"{SCENE}/{r}.json")] if d}; sky = sl.sky_facts(); work = []; wrong = []
    def maps(r, layout=None): s = sl.read_json(f"{BUILD}/lm/{r}.json", {}); return s.get("maps", {}) if s.get("layout") == (layout or docs[r]["bake"]) else {}
    outside = sl.sha([docs[r]["hash"] for r in sorted(docs) if sl.is_outdoor(r)]); daylit = lambda r, g: g == "sky" and not sl.is_outdoor(r) and not a.clean
    def garden(r, g): return daylit(r, g) and maps(r).get(g, {}).get("outside") != outside                      # something outdoors was assembled again: does it matter for the windows?
    asked = [r for r in dict.fromkeys(a.rooms.split(",")) if r]; old = [q for q in sorted(together(r for r in asked if not sl.is_outdoor(r)) - set(asked), key=rank) if q in docs and docs[q].get("bake") and "sky" in maps(q) and (garden(q, "sky") or maps(q)["sky"].get("moved"))] if (a.groups in ("auto", "main") or "sky" in a.groups.split(",")) and not a.clean else []
    if old and a.alone: log(f"these rooms can be seen from there and have older light: {', '.join(old)}")
    elif old: log(f"taken along, because they can be seen from there and have older light: {', '.join(old)}"); asked += old
    for r in sorted(asked, key=rank):
        d = docs.get(r)
        if not d or not d.get("bake"): log(f"{r}: nothing to bake (run assemble.py first)"); continue
        for g in lamp_groups(r, docs, a.groups):
            lamps = [l for q in docs.values() for l in q["lights"] if l["group"] == g] if g != "sky" else []; work.append((r, g, lamps, Samples(f"{BUILD}/lm/raw/{r}_{g}_noisy.npz", light_key(r, lamps, sky, a.probe_step, a.bounces), d["bake"], a.force)))
    def stale(r, g, s): m = maps(r).get(g); return s.spp > 0 and (not m or m.get("key") != s.key or m.get("spp") != s.spp or m.get("finish") != FINISH or not os.path.exists(f"{BUILD}/{m['file']}"))
    def mixed(): return [(x, y) for x, y in sorted(pairs()) for u, v in [(maps(x).get("sky") if x in docs else None, maps(y).get("sky") if y in docs else None)] if u and v and (u.get("outside") != v.get("outside") or bool(u.get("moved")) != bool(v.get("moved")))]
    for r, g, _, s in work: log(f"{r} {g}: {s.spp} samples of {a.spp}{', to clean' if stale(r, g, s) else ''}")
    levels = sorted({min(a.step * 2 ** k, a.spp) for k in range(1, 16)}) if not a.clean else [0]; work = [w for w in work if stale(w[0], w[1], w[3]) or garden(w[0], w[1]) or (w[3].spp > 0 if a.clean else w[3].spp < a.spp)]
    if not work: summary(docs, outside, mixed(), wrong); return
    near = {q for r, *_ in work for q in [r, *OPEN.get(r, [])]}; load = [r for r in have if r in near or r.startswith("ext_") or not a.only_near]; t = time.time(); sl.load_rooms(load, sc); n = sl.realize_materials(flat=True); sl.far_ground(sc); bpy.context.view_layer.update(); log(f"loaded {len(load)} rooms, {len(sc.objects)} objects, {n} materials in {time.time() - t:.0f} s")
    for o in sc.objects:
        if o.get("loose"): o.hide_render = o.hide_viewport = True; continue                 # light props get carried around: no shadow of them may stay behind
        if o.type == "MESH" and o.data.materials and all(sl.material_type(sl.base(m.name)) == "emissive" for m in o.data.materials if m): o.visible_shadow = False; o.visible_diffuse = False
    solid = [o for o in sc.objects if o.type == "MESH" and not o.get("loose") and (not o.get("moves") or o.get("shell")) and not o.name.startswith("_")]
    sun = sl.setup_sky(sc); sl.cycles(sc, a.step, bounces=a.bounces); sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; link = bpy.data.collections.new("_not_lit_by_sun"); bg = next(x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND")
    gone, tries, targets, denoise, (pack, packed) = set(), {}, {}, clean.Denoiser(os.path.dirname(bpy.app.binary_path)), packer(); current = None; indoor = {r for r, g, *_ in work if daylit(r, g)}
    day = daylight.Daylight(sc, H, set().union(*(daylight.reach(r) for r in indoor)), sky) if indoor else None
    sun.light_linking.receiver_collection = link                                               # only now: the views from the windows need the sun on everything
    for r, g, _, s in work:
        if not daylit(r, g): continue
        view = day.name(r)
        if s.view != view:
            if s.stored: log(f"{r}: its windows show something else now, {s.spp} samples and those from before the last assembly are thrown away"); s.empty()
            s.view = view
        elif garden(r, g) and g in maps(r): state = sl.read_json(f"{BUILD}/lm/{r}.json"); state["maps"][g]["outside"] = outside; sl.write_atomic(f"{BUILD}/lm/{r}.json", json.dumps(state, indent=1))
    def enter(r, g):
        """Makes a room the one that is baked, and switches the light on that belongs to the map."""
        nonlocal current
        if current is not targets[r]:
            if current: current.drop()
            current = targets[r]
        current.aim(link); out = sl.is_outdoor(r) and g == "sky"; bg.inputs[1].default_value = 1.0 if out else 0.0; sun.hide_render = not out
        if day: day.use(r if g == "sky" and not out else None)
    busy = {r for r, *_ in work}
    def publish(last=False):
        """Hands the maps to the app, but never one room with the new garden next to one with the old."""
        apart = [] if a.alone else [p for p in mixed() if set(p) & busy]
        if not apart: pack()
        elif last: log(f"not given to the app yet: {', '.join(f'{x} and {y}' for x, y in apart)} have light of different days. Start the same command again")
    def end(): publish(True); packed(); summary(docs, outside, mixed(), wrong)
    for level in levels:
        for r, g, lamps, s in work:
            if sl.asked_to_stop(): log("asked to stop"); end(); return
            try:
                if r in gone or tries.get(r, 0) > 1 or (s.spp >= level and not stale(r, g, s) and not a.clean): continue
                if r not in targets: targets[r] = Target(r, docs[r], dict(np.load(f"{SCENE}/{r}.bake.npz")), solid, load, a.probe_step)
                T = targets[r]; t = time.time(); shots = 0; had = s.spp
                if s.spp < level:
                    enter(r, g); moves = [o for o in sc.objects if o.get("moves") and not o.get("loose") and o.get("room") == r]
                    on = [sl.lamp(sc, l) for l in lamps]; own = shades(sc, g, lamps)
                    if own: log(f"  {g} with {sorted({sl.base(o.name) for o in own})}")
                    for o in own: o.hide_render = o.hide_viewport = False
                    try:
                        while s.spp < level and not (shots and sl.asked_to_stop()): sc.cycles.samples = min(a.step, level - s.spp); sc.cycles.seed = (int(s.key[:6], 16) + s.spp) % 2147483647; s.add(*T.shot(moves), sc.cycles.samples); shots += 1
                    finally:
                        for o in on: bpy.data.objects.remove(o)
                        for o in own: o.hide_render = o.hide_viewport = True
                baked = time.time() - t; t = time.time(); z = s.load()
                pic, rep, ok = clean.finish(z["a"], z["b"], z["ca"], z["cb"], z["mask"] & ~T.covered, T.atlas, denoise); spot = pic[:clean.NOWHERE, :clean.NOWHERE].copy(); around = carry.blind(pic, ok, T.npz)
                if around: pic = clean.spread(pic, T.atlas.on, 3); pic[:clean.NOWHERE, :clean.NOWHERE] = spot          # the rim grows over the dark spot, and everything hidden would shine like the chart next to it
                if not sl.is_outdoor(r): pic, rep["calm"] = calm.finish(pic, ok, T.npz, T.atlas, carry.texels, clean)          # stains on frames, mouldings and walls
                if not sl.is_outdoor(r) and level >= levels[-1]:          # steps between the many small charts of curtains, blankets and plaster; only once, at the end: half a minute to three minutes a room
                    try: pic, rep["seams"] = seams.finish(pic, T.npz, T.atlas, clean)
                    except Exception as e: log(f"{r} {g}: seams left as they are, {e!r}")
                rep["around"] = around; walls = clean.blotches(pic, ok, T.atlas); shown, scale = encode(pic, ok); file = f"lm/{r}_{g}.png"; png(f"{BUILD}/{file}", shown); layout, npz = docs[r]["bake"], T.npz; now = sl.read_json(f"{SCENE}/{r}.json", {}).get("bake", layout); entry = {"file": file, "scale": round(scale, 6), "key": s.key, "finish": FINISH, "spp": s.spp, "mean": round(float(clean.lum(pic[ok]).mean()), 5), "noise": rep["noise"], "older": round(float((z["ca"].astype(int) + z["cb"] > s.spp)[ok].mean()), 3), "blotches": [w[4] for w in walls], "outside": outside if daylit(r, g) else maps(r).get(g, {}).get("outside")}
                if now != layout:                                    # somebody changed the room while it was baked
                    npz = dict(np.load(f"{SCENE}/{r}.bake.npz")); apply, same = carry.plan(T.npz, npz); pic, layout = carry.finished(apply(pic)), now; entry.update(key=f"carried-{now[:6]}-{s.key[:6]}", spp=0, moved=True, carried=round(same, 3)); gone.add(r); kept = carry.move([s.path], T.npz, npz, s.layout, now); log(f"{r} was assembled again meanwhile: {same:.0%} of its texels are still the same, {kept:.0%} of the samples stay. Start the bake again for the rest")
                np.save(f"{T.store}_{g}.tmp.npy", pic.astype(np.float16)); os.replace(f"{T.store}_{g}.tmp.npy", f"{T.store}_{g}_clean.npy"); np.save(f"{T.store}_{g}_probes.npy", s.probes()); m = maps(r, layout); m[g] = entry
                names = ["sky", *(x for x in m if x != "sky")]; done = dict([(k, m[k]) for k in names if k in m][:MOST_GROUPS + 1]); pf = T.grid.write(r, {k: f"{T.store}_{k}_probes.npy" for k in done}); sl.write_atomic(f"{BUILD}/lm/{r}.json", json.dumps({"layout": layout, "size": int(npz["size"]), "maps": done, "probes": pf, "sees": sees(r)}, indent=1)); carry.keep(r, npz, layout); borders.meet(r, g); publish(); s.z = None
                log(f"{r} {g}: {had} -> {s.spp} spp, {shots} passes in {baked:.0f} s, cleaned in {time.time() - t:.0f} s, mean {m[g]['mean']}, {rep}, dark probes {T.grid.dark}, walls {walls}")
            except Exception as e: log(f"{r} {g}: FAILED {e!r}"); traceback.print_exc(); s.z = None; tries[r] = tries.get(r, 0) + 1; wrong.append(f"{r} {g} with {level} samples: {e!r}"[:300])          # twice, then the others go on without it
    end()

def summary(docs, outside, apart, wrong):
    """What light the house has now, room by room. Final is only what was baked for this room as it is, for this garden, with enough samples."""
    rows = []; good = 0; other = {}
    for x, y in apart: other.setdefault(x, []).append(y); other.setdefault(y, []).append(x)
    for r in sorted(docs, key=lambda r: (rank(r), r)):
        d = docs[r] = sl.read_json(f"{SCENE}/{r}.json", docs[r]); s = sl.read_json(f"{BUILD}/lm/{r}.json", {}); m = s.get("maps", {})
        if not d.get("bake"): rows.append((r, "-", "no light map (nothing to bake, or its assembly could not make one)")); continue
        if s.get("layout") != d["bake"]: rows.append((r, "-", "NO LIGHT: never baked" if not m else "NO LIGHT: the maps belong to an older version of the room")); continue
        for g, e in m.items():
            bad = [t for t, on in (("MOVED, old light on a changed room", e.get("moved")), ("another garden", g == "sky" and not sl.is_outdoor(r) and e.get("outside") != outside), (f"only {e.get('spp', 0)} samples", not e.get("moved") and e.get("spp", 0) < ENOUGH), (f"noise {e.get('noise', 0):.1%}", e.get("noise", 0) > NOISE), (f"other light than {', '.join(other.get(r, []))}", g == "sky" and r in other)) if on]; good += not bad; rows.append((r, g, "final" if not bad else "NOT FINAL: " + ", ".join(bad)))
    text = [f"{r:<16} {g:<18} {t}" for r, g, t in rows] + [f"next to each other with different light: {x} | {y}" for x, y in apart] + [f"FAILED {x}" for x in wrong]
    sl.write_atomic(f"{BUILD}/bake_state.txt", f"{time.strftime('%d %b %H:%M')}  {good} of {len(rows)} maps are final\n" + "\n".join(text) + "\n"); print(f"\n===== LIGHT OF THE HOUSE: {good} of {len(rows)} maps are final (build/bake_state.txt) =====\n" + "\n".join(text), flush=True)

if __name__ == "__main__": main()
