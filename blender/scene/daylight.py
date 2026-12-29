"""Daylight in rooms as lamps that Cycles can aim at.

A room gets its light through a few windows. With sky, sun and garden outside, almost no ray of a bake finds them: one sample has a standard
deviation of nine times the light itself. So everything outside is measured once and then replaced:
  * Every opening is cut into cells of about one metre. A small panorama from the middle of a cell shows what stands outside (sky, sunlit lawn, porch,
    the shadow of the house). A sheet just outside the glass glows with it, in every direction exactly as bright as the view it covers.
  * The sun falls through the glass onto floors and counters. Those patches are found with rays and glow with the light they throw back. The sun
    itself is not in the light map (the app draws it), so the patches are all there is to know about it.
Same light, about twenty times fewer samples. For rooms only: outdoors sky and sun are lamps enough.
"""
import math, os, time
import bpy
import numpy as np
from mathutils import Vector
import scenelib as sl
import seen, thin
from scenelib import BUILD, log

VERSION = 3                       # of the light in the rooms, part of the key of every daylight map (3: sun falls between the leaves and through cloth)
VIEW = 3                          # of the panoramas (2: light shines through leaves, 3: crowns do not end in black any more)
PLANE = 0.16                      # the sheets stand this far outside of the wall line, just outside the cladding
CELL = 1.1                        # metres, largest edge of a cell
RAY = 0.045                       # distance of the sun rays
PATCH = 0.95                      # share of the sunlight on a surface that comes back as spread light, the rest is mirrored
PANO, SPP = (128, 64), 96
CHANGED = 0.05                    # steradians: a view is measured again when that much of it is new, gone or has another colour
SIGHT = [("f1_kitchen", "f1_dining"), ("f1_dining", "f1_living"), ("f1_kitchen", "f1_living"), ("f1_kitchen", "f1_foyer"), ("f1_dining", "f1_foyer"), ("f1_living", "f1_mudhall"), ("f1_foyer", "f2_hall"), ("f1_foyer", "f1_study"),
         ("f2_hall", "f2_office"), ("f2_hall", "f3_loft")]          # open to each other, or a glass door between them

def reach(room, hops=1):
    """Rooms whose windows can matter for a room."""
    out = {room}
    for _ in range(hops): out |= {b for p in SIGHT for a, b in (p, p[::-1]) if a in out}
    return out

# ------------------------------------------------------------------ openings
def openings(H):
    """Everything that opens to the outside: {id, room, c (middle), u, v (half edges), n (into the room)}. All openings, also doors without glass: active() sorts them out."""
    W = {w["id"]: w for w in H["walls"]}; out = []
    def room_at(p, level): return next((r["id"] for r in H["rooms"] if r["x"][0] < p[0] < r["x"][1] and r["y"][0] < p[1] < r["y"][1] and (r["level"] == level or (r["id"] == "f1_foyer" and level == "f2" and p[1] < 4.8))), None)
    for o in H["openings"]:
        w = W[o["wall"]]; ax = 0 if w["a"][1] == w["b"][1] else 1; line = w["a"][1 - ax]; mid, z = (o["from"] + o["to"]) / 2, (o["sill"] + o["head"]) / 2; sides = []
        for s in (-1, 1): p = [0, 0]; p[ax] = mid; p[1 - ax] = line + s * 0.3; sides.append(next((r for l in dict.fromkeys((w["level"], "garage", "f1")) for r in [room_at(p, l)] if r and (l == w["level"] or r == "garage" or w["level"] == "garage")), None))
        if (sides[0] is None) == (sides[1] is None): continue
        s = -1 if sides[0] else 1; c, u, n = [0, 0, z], [0, 0, 0], [0, 0, 0]; c[ax] = mid; c[1 - ax] = line - s * PLANE; u[ax] = (o["to"] - o["from"]) / 2; n[1 - ax] = s; out.append({"id": o["id"], "room": sides[0] or sides[1], "c": c, "u": u, "v": [0, 0, (o["head"] - o["sill"]) / 2], "n": n, "roof": False})
    for o in H.get("roofOpenings", []):
        x0, x1 = o["x"]
        if o["type"] == "skylight": y0, y1 = o["yRange"]; y = (y0 + y1) / 2; k = -0.8333 if y > 5.9 else 0.8333; c, t = [(x0 + x1) / 2, y, 6.05 + 0.8333 * (y if y < 5.9 else 11.8 - y) + 0.45], (y1 - y0) / 2; v = [0, t, t * k]; n = Vector((0, k, -1)).normalized()
        else: c, v, n = [(x0 + x1) / 2, 1.2, (o["sill"] + o["head"]) / 2], [0, 0, (o["head"] - o["sill"]) / 2], Vector((0, 1, 0))
        out.append({"id": o["id"], "room": "f3_loft", "c": c, "u": [(x1 - x0) / 2, 0, 0], "v": v, "n": list(n), "roof": True})
    return out

def grid(o, step):
    """Middles of the cells of an opening and the half edges of one cell."""
    c, u, v = [np.array(o[k], float) for k in "cuv"]; nu, nv = [max(1, math.ceil(2 * np.linalg.norm(x) / step - 1e-6)) for x in (u, v)]; a, b = (np.arange(nu) + 0.5) / nu * 2 - 1, (np.arange(nv) + 0.5) / nv * 2 - 1
    return (c + a[:, None, None] * u + b[None, :, None] * v).reshape(-1, 3), u / nu, v / nv

class Rays:
    """Rays through all visible meshes of the scene as it is now (scene.ray_cast asks every object and takes milliseconds per ray)."""
    def __init__(self, sc):
        P, M, self.names = [], [], []; number = {}; LP, LU, leaf = [], [], []; self.pictures = {}; defs = sl.mats.defs(); cards = lambda n: sl.material_type(n) == "foliage" and bool((defs.get(n, {}).get("maps") or {}).get("col"))
        for o in sc.objects:
            if o.type != "MESH" or o.hide_render or o.name.startswith("_"): continue
            g = sl.geometry(o.data); T, _, turn = sl.transform(g[0], g[1], o.matrix_world); names = [sl.base(m.name) if m else "default" for m in o.data.materials] or ["default"]; ids = np.array([number.setdefault(n, len(number)) for n in names]); T = T[:, turn].astype(np.float32); P.append(T); M.append(ids[np.minimum(g[4], len(ids) - 1)]); cut = np.isin(M[-1], [i for n, i in zip(names, ids) if cards(n)]); leaf.append(cut)
            if cut.any(): LP.append(T[cut]); LU.append(g[2][cut][:, turn].astype(np.float32))                    # only leaves need their picture: the garden alone has two million triangles
        self.names = list(number); self.kind = [sl.material_type(n) for n in self.names]; self.mat = np.concatenate(M); P = np.concatenate(P); self.tree = seen.tree(P)
        leafy = np.concatenate(leaf); self.leaf = np.where(leafy, np.cumsum(leafy) - 1, -1).astype(np.int32); self.P, self.uv = [np.concatenate(x) if x else np.zeros((0, 3, n), np.float32) for x, n in ((LP, 3), (LU, 2))]
    def picture(self, m):
        """What is cut out of a leaf card: (coverage (h,w), first row at the bottom, size in metres, threshold), or None for a picture without holes."""
        if m not in self.pictures:
            d = sl.mats.defs()[self.names[m]]; self.pictures[m] = None
            try:
                im = bpy.data.images.load(f"{sl.ROOT}/{d['maps']['col']}"); w, h = im.size
                if im.channels == 4:
                    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., 3]; f = max(1, max(w, h) // 512); a = a[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f).mean((1, 3)); s = d.get("size", [1, 1]); self.pictures[m] = (a, s if isinstance(s, list) else [s, s], d.get("alphaTest", 0.45)) if a.min() < 0.5 else None
                bpy.data.images.remove(im)
            except Exception as e: log(f"the picture of {self.names[m]} cannot be read, its leaves count as solid: {e!r}")
        return self.pictures[m]
    def hole(self, h):
        """Is this hit a place where the leaf is cut out?"""
        i = self.leaf[h[3]]
        if i < 0: return False
        pic = self.picture(h[2])
        if pic is None: return False
        a, size, least = pic; u, v = thin.on_triangle(self.P[i].astype(np.float64), self.uv[i], np.array(tuple(h[0]))) / size; H, W = a.shape; return a[int(v % 1 * H) % H, int(u % 1 * W) % W] < least
    def cast(self, p, d, far=1e3):
        """(place, normal, material number, triangle) of the first surface, or None."""
        at, n, i, _ = self.tree.ray_cast(p, d, far); return None if at is None else (at, n, int(self.mat[i]), i)
    def through(self, p, d, far=1e3):
        """The first surface that is not glass (or the hole in a leaf card) as (place, normal, material name), and the share of light that the glass before it lets through (rgb)."""
        p, left, T = Vector(p), far, np.ones(3)
        for _ in range(200):                                                                    # a crown of leaf cards has dozens of holes one behind the other
            h = self.cast(p, d, left)
            if h is None: return None, T
            if self.kind[h[2]] not in ("glass", "decal", "water") and not self.hole(h): return (h[0], h[1], self.names[h[2]]), T
            if self.kind[h[2]] == "glass": q = sl.mats.defs().get(self.names[h[2]], {}); c = abs(h[1].dot(d)); g = math.sqrt(1.45 ** 2 - 1 + c * c); F = 0.5 * ((g - c) / (g + c)) ** 2 * (1 + ((c * (g + c) - 1) / (c * (g - c) + 1)) ** 2); T = T * (1 - F) * np.array(sl.mats.lin(q.get("color", [1, 1, 1]))[:3])
            left -= (h[0] - p).length + 2e-4; p = h[0] + d * 2e-4
            if left <= 0: return None, T
        return None, T * 0

def active(rays, o, p, u, v):
    """Does light get through this cell at all? Doors and the lower part of the garage door have no glass."""
    if o["roof"]: return True
    n = Vector(o["n"]); hits = sum(rays.through(p + a * u + b * v, n, 0.235)[0] is None for a in np.linspace(-0.9, 0.9, 9) for b in np.linspace(-0.9, 0.9, 9)); return hits >= 4

# ------------------------------------------------------------------ what stands outside
def outdoors(sc):
    """What stands outside, in short: (boxes of 1 m, [m2, m2 times colour (3)] of the surfaces in each)."""
    known, at, much = {}, [np.zeros((0, 3), np.int64)], [np.zeros((0, 4))]
    for o in sc.objects:
        if o.type != "MESH" or o.hide_render or o.get("room") in sl.INDOOR or not len(o.data.polygons): continue
        me = o.data
        if me.name not in known:
            me.calc_loop_triangles(); n = len(me.loop_triangles); v, i, m = np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
            me.vertices.foreach_get("co", v); me.loop_triangles.foreach_get("vertices", i); me.loop_triangles.foreach_get("material_index", m)
            through = lambda n: 1 + float(sl.mats.defs().get(n, {}).get("translucency", 0.35)) if sl.material_type(n) == "foliage" else 1          # leaves that let more light through look different from the window
            c = np.array([[q * through(sl.base(x.name)) for q in sl.mean_colour(sl.base(x.name))[:3]] if x else (0.6, 0.6, 0.6) for x in me.materials] or [(0.6, 0.6, 0.6)], float)[:, :3]; known[me.name] = v.reshape(-1, 3)[i].reshape(-1, 3, 3), c[np.minimum(m, len(c) - 1)]
        P, c = known[me.name]; M = np.array(o.matrix_world); P = P @ M[:3, :3].T + M[:3, 3]; a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        k, inv = np.unique(np.floor(P.mean(1)).astype(np.int64), axis=0, return_inverse=True); at.append(k); much.append(sums(inv, np.concatenate((a[:, None], a[:, None] * c), 1), len(k)))
    k, inv = np.unique(np.concatenate(at), axis=0, return_inverse=True); return k, sums(inv, np.concatenate(much), len(k))

def sums(inv, v, n): return np.stack([np.bincount(inv.reshape(-1), weights=v[:, i], minlength=n) for i in range(v.shape[1])], 1)

class Outside:
    """The present state of everything outdoors, and how much of the view from a window has changed since another state (build/lm/raw/outside_<name>.npz)."""
    def __init__(self, sc):
        self.at, self.much = outdoors(sc); self.name = sl.sha(self.at.tolist(), np.rint(self.much * 100).tolist()); self.old = {self.name: (np.zeros((0, 3)), np.zeros(0))}; f = f"{BUILD}/lm/raw/outside_{self.name}.npz"
        if not os.path.exists(f): np.savez_compressed(f + ".tmp.npz", at=self.at, much=self.much); os.replace(f + ".tmp.npz", f)
    def moved(self, name, p):
        """Rough solid angle (sr) of what is new, gone or has another colour, seen from p."""
        if name not in self.old:
            try:
                with np.load(f"{BUILD}/lm/raw/outside_{name}.npz") as z: at, much = z["at"], z["much"]
            except (OSError, ValueError, KeyError): return math.inf
            k, inv = np.unique(np.concatenate((self.at, at)), axis=0, return_inverse=True); d = np.abs(sums(inv, np.concatenate((self.much, -much)), len(k))); self.old[name] = k + 0.5, 0.25 * d[:, 0] + 0.5 * d[:, 1:].mean(1)
        k, w = self.old[name]; return float((w / np.maximum(((k - np.asarray(p)) ** 2).sum(1), 0.25)).sum())

def panoramas(sc, places, key):
    """Radiance around every place (h, w, 3), first row at the bottom, laid out like Blender's environment textures. Kept in build/lm/raw/ until enough of what
    the window sees has changed."""
    os.makedirs(f"{BUILD}/lm/raw", exist_ok=True); out, todo, now = {}, [], Outside(sc); worst = 0.0
    def write(f, p, a): np.savez(f + ".tmp.npz", key=sl.sha(key, spot(p)), outside=now.name, a=a.astype(np.float16)); os.replace(f + ".tmp.npz", f)
    spot = lambda p: [round(float(x), 3) for x in p]
    for name, p in places:
        f = f"{BUILD}/lm/raw/view_{name}.npz"
        try:
            with np.load(f) as z: d = now.moved(str(z["outside"]), p) if str(z["key"]) == sl.sha(key, spot(p)) else math.inf; a = z["a"].astype(np.float32)
            if d < math.inf: worst = max(worst, d)
            if d < CHANGED: out[name] = a; continue
        except (OSError, ValueError, KeyError): pass
        todo.append((name, p, f))
    if worst: log(f"outside has changed: up to {worst:.2f} sr of a window's view, {len(todo)} views to measure again")
    if not todo: return out
    t = time.time(); R = sc.render; old = sc.camera, R.resolution_x, R.resolution_y, R.use_persistent_data, sc.cycles.samples; cam = bpy.data.cameras.new("_view"); co = bpy.data.objects.new("_view", cam); sc.collection.objects.link(co); cam.type = "PANO"; cam.clip_start = 0.01; cam.clip_end = 2000
    for x in (cam, getattr(cam, "cycles", None)):
        if hasattr(x, "panorama_type"): x.panorama_type = "EQUIRECTANGULAR"
    co.rotation_euler = Vector((1, 0, 0)).to_track_quat("-Z", "Y").to_euler(); sc.camera = co; R.resolution_x, R.resolution_y = PANO; R.resolution_percentage = 100; R.use_persistent_data = True; sc.cycles.samples = SPP; R.image_settings.file_format = "OPEN_EXR"; R.image_settings.color_depth = "32"
    rooms = [o for o in sc.objects if o.get("room") in sl.INDOOR and not o.hide_render]          # only what stands outside matters, and Cycles reads the scene again for every picture
    for o in rooms: o.hide_render = True
    def look(name, p, f):
        co.location = p; bpy.ops.render.render(); exr = f"{BUILD}/lm/raw/_view.exr"; bpy.data.images["Render Result"].save_render(exr, scene=sc); im = bpy.data.images.load(exr); a = np.empty(PANO[0] * PANO[1] * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = np.nan_to_num(a.reshape(PANO[1], PANO[0], 4)[..., :3])
        write(f, p, a); out[name] = a
    try:
        for i, (name, p, f) in enumerate(todo):                                                 # every view is on the disk at once: a run that ends here goes on with the next one
            look(name, p, f)
            if i in (4, 19) or i % 50 == 49: log(f"{i + 1} of {len(todo)} views, {(time.time() - t) / (i + 1):.1f} s each")
    finally:
        for o in rooms: o.hide_render = False
        sc.camera, R.resolution_x, R.resolution_y, R.use_persistent_data, sc.cycles.samples = old; bpy.data.objects.remove(co); bpy.data.cameras.remove(cam)
    log(f"looked out of {len(todo)} window cells in {time.time() - t:.0f} s"); return out

def facts(a, n):
    """What a view brings through its window: (light on the pane / pi, mean brightness above and below the horizon, share of the upper half that is nearly black). n: into the room."""
    h, w = a.shape[:2]; el = ((np.arange(h) + 0.5) / h - 0.5) * np.pi; az = -(((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi); d = np.stack([np.cos(el)[:, None] * np.cos(az)[None], np.cos(el)[:, None] * np.sin(az)[None], np.repeat(np.sin(el)[:, None], w, 1)], 2)
    c = np.maximum(-(d @ np.asarray(n, float)), 0); dw = np.repeat(np.cos(el)[:, None], w, 1) * (np.pi / h) * (2 * np.pi / w); L = a @ [0.2126, 0.7152, 0.0722]; up, low = (c > 0) & (d[..., 2] > 0), (c > 0) & (d[..., 2] <= 0); mean = lambda m: float((L * dw)[m].sum() / max(dw[m].sum(), 1e-9))
    return float((L * c * dw).sum() / np.pi), mean(up), mean(low), float(dw[up & (L < 0.01)].sum() / max(dw[up].sum(), 1e-9))

def glowing(name, color, front_only=True, clear=False):
    """Material that shines with the colour a node gives. clear: what lies behind stays visible (for light patches on real surfaces)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); out, e, g = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"), N.new("ShaderNodeNewGeometry"); L.new(color(N, L, g), e.inputs[0])
    k = N.new("ShaderNodeMath"); k.operation = "SUBTRACT"; k.inputs[0].default_value = 1; L.new(g.outputs["Backfacing"], k.inputs[1]); L.new(k.outputs[0], e.inputs[1]); last = e
    if clear: t, last = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeAddShader"); L.new(t.outputs[0], last.inputs[0]); L.new(e.outputs[0], last.inputs[1])
    L.new(last.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "FRONT"; return m

def quads(sc, name, corners, material, colors=None):
    """Mesh of separate quads (n,4,3)."""
    n = len(corners); me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(corners).reshape(-1, 3).tolist(), [], np.arange(n * 4).reshape(-1, 4).tolist()); me.materials.append(material)
    if colors is not None: me.color_attributes.new("light", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.repeat(np.concatenate([colors, np.ones((n, 1))], 1), 4, 0).astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def sheet(sc, name, p, u, v, n, pano):
    """One window cell that glows like the view from its middle."""
    im = bpy.data.images.new(name, pano.shape[1], pano.shape[0], alpha=False, float_buffer=True, is_data=True); a = np.ones((*pano.shape[:2], 4), np.float32); a[..., :3] = pano; im.pixels.foreach_set(a.ravel()); im.update()
    def color(N, L, g): f = N.new("ShaderNodeVectorMath"); f.operation = "SCALE"; f.inputs[3].default_value = -1; L.new(g.outputs["Incoming"], f.inputs[0]); t = N.new("ShaderNodeTexEnvironment"); t.image = im; L.new(f.outputs[0], t.inputs[0]); return t.outputs[0]
    if np.dot(np.cross(u, v), n) < 0: v = -v
    return quads(sc, name, [[p - u - v, p + u - v, p + u + v, p - u + v]], glowing(name, color))

# ------------------------------------------------------------------ patches of sun
def sun_patches(sc, rays, opens, sky):
    """Mesh of small quads on everything the sun hits through the openings. Returns (object or None, sunlit m2)."""
    s = Vector(sky["toSun"]).normalized(); E = np.array(sky["sun"], float); C, col, area = [], [], 0.0
    for o in opens:
        n = Vector(o["n"])
        if -s.dot(n) < 0.05: continue
        P, u, v = grid(o, RAY)
        for p in P:
            p = Vector(p)
            if rays.through(p + s * 0.002, s)[0] is not None: continue                     # in the shade of the house
            h, T = rays.through(p, -s, 25.0)
            if h is None: continue
            at, m, name = h; m = m if m.dot(s) > 0 else -m; c = m.dot(s)
            if c < 0.06 or T.max() <= 0: continue
            q = [p + Vector(a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; q = [x - s * ((x - at).dot(m) / c) + m * 0.0015 for x in q]                    # the cell, thrown along the light onto the surface
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(m) < 0: q.reverse()
            colour = np.array(sl.mean_colour(name)[:3]); k = sl.mats.cloth_share(name, sl.mats.defs().get(name, {})); C.append([tuple(x) for x in q]); col.append(colour * (1 - k) * E * T * c / math.pi * PATCH); area += (q[1] - q[0]).cross(q[3] - q[0]).length
            if k > 0:                                                                          # a curtain in the sun glows on its other side too
                end, away = at, -m; b = rays.cast(at - s * 2e-4, -s, sl.mats.THICK)
                while b is not None and rays.names[b[2]] == name and (at - b[0]).length < sl.mats.THICK: end, away = b[0], b[1] if b[1].dot(s) < 0 else -b[1]; b = rays.cast(end - s * 2e-4, -s, max(sl.mats.THICK - (at - end).length, 1e-3))
                q = [p + Vector(a * u + b * v) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; z = min(away.dot(s), -0.2); q = [x - s * ((x - end).dot(away) / z) + away * 0.0015 for x in q]
                if (q[1] - q[0]).cross(q[2] - q[0]).dot(away) < 0: q.reverse()
                C.append([tuple(x) for x in q]); col.append(np.array(sl.mats.dyed(colour.tolist())) * k * E * T * c / math.pi)
    if not C: return None, 0.0
    def color(N, L, g): a = N.new("ShaderNodeAttribute"); a.attribute_name = "light"; return a.outputs["Color"]
    return quads(sc, "_sun_patches", C, glowing("_sun_patches", color, clear=True), np.array(col)), area

# ------------------------------------------------------------------ all together
class Daylight:
    """Sheets and patches for the windows of some rooms. use(room) shows the ones that matter for a room, use(None) none."""
    def __init__(self, sc, H, rooms, sky):
        """The scene has to be lit by sky and sun while this runs."""
        t = time.time(); rays = Rays(sc); self.things = []; opens = [o for o in openings(H) if o["room"] in rooms]; places, cells = [], []
        for o in opens:
            P, u, v = grid(o, CELL); on = [i for i, p in enumerate(P) if active(rays, o, p, u, v)]; o["open"] = bool(on)
            for i in on: name = f"{o['id']}_{i}"; places.append((name, P[i] - np.array(o["n"]) * 0.01)); cells.append((name, o, P[i], u, v))
        suns = [(r, *sun_patches(sc, rays, [o for o in opens if o["room"] == r and o["open"]], sky)) for r in sorted({o["room"] for o in opens})]; rayed = time.time() - t
        for _, o, _ in suns:
            if o: o.hide_render = True
        view = panoramas(sc, places, sl.sha(VIEW, sky["key"], PANO, SPP)); self.views = [(o["room"], name, sl.sha(view[name].astype(np.float16).tobytes())) for name, o, *_ in cells]
        for i in dict.fromkeys(o["id"] for _, o, *_ in cells): f = np.mean([facts(view[n], o["n"]) for n, o, *_ in cells if o["id"] == i], 0); log(f"  {i}: light on the pane {f[0]:.3f}, sky side {f[1]:.3f} ({f[3]:.0%} of it black), ground side {f[2]:.3f}" + ("   LOOK: a black sky side means leaves without light" if f[3] > 0.25 else ""))
        for name, o, p, u, v in cells: self.things.append((o["room"], sheet(sc, name, p, u, v, np.array(o["n"], float), view[name])))
        self.things += [(r, o) for r, o, _ in suns if o]
        for _, o in self.things: o.hide_render = True
        log(f"daylight: {len(cells)} window cells, sun on {', '.join(f'{r} {a:.1f} m2' for r, _, a in suns if a) or 'nothing'}, rays {rayed:.0f} s, all {time.time() - t:.0f} s")
    def name(self, room):
        """Identity of the views a room gets its light from. Samples with different ones must not be mixed."""
        near = reach(room); return sl.sha(sorted([n, h] for r, n, h in self.views if r in near))
    def use(self, room):
        near = reach(room) if room else (); n = 0
        for r, o in self.things: o.hide_render = r not in near; n += r in near
        return n
