"""Triangles where the outline needs them. `@lean.on` in front of an asset's build() makes the primitives of hl.py lighter while that asset is being built, and only then:
round things get as many sides as their size needs, small rounded edges one flat instead of two (with the area-weighted normals of hl it shades like a quarter circle), curves and outlines lose the
points that lie on the line anyway. The rules and their errors are those of blender/lib/lighter.py: an outline moves by 0.2 mm at most, what was smooth stays smooth.
fit(object) does the same for a finished mesh: it takes away edges as long as no point moves by more than err, no material and no texture shifts.
How it is used (three packs share this file, it lies in living/):
    import lean                      # study, living: the folder is on the path already; kitchen: sys.path.append(hl.ROOT + "/blender/assets/living") first
    @lean.on
    def build(ctx, ...): ...
HOUSE_LEAN=0 in the environment switches it off (to compare)."""
import functools, inspect, math, os
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import hl, lighter

OFF = os.environ.get("HOUSE_LEAN") == "0"
ERR = 0.0002                                    # metres an outline may be off: half a pixel at 40 cm
HARD = 46.0                                     # degrees between two flats that hl still draws smooth (its limit is 50)
_depth = [0]

def sides(r, n):
    """Never more than asked for; the fewest that keep the circle within ERR (a big lamp shade: 0.35 mm)."""
    return n if n <= 8 else min(n, lighter.sides(r, max(ERR, min(0.00035, r * 0.0025)), 8, 72))

def outline(pts, closed=True, err=0.00012):
    P = [tuple(p) for p in pts]
    if len(P) < 6: return P
    return [P[i] for i in lighter.pick(np.array(P, float), err, closed, (), HARD)]

def _named(f):
    """Arguments of a call by name, with the defaults of the original."""
    s = inspect.signature(f)
    def take(a, k): b = s.bind(*a, **k); b.apply_defaults(); return b.arguments
    return take

_box, _ext, _cyl, _lathe, _tube, _sweep, _bevel = (_named(f) for f in (hl.box, hl.extrude, hl.cyl, hl.lathe, hl.tube, hl.sweep, hl.bevel))
_was = {k: getattr(hl, k) for k in ("box", "extrude", "cyl", "lathe", "tube", "sweep", "bevel", "text")}

def _edge(w, segs):
    """Width and flats of a rounded edge: below 0.45 mm nobody sees it, below 3 mm one flat."""
    return (0.0, 1) if w < 0.00045 else (w, min(segs, lighter.bevel(w)))

def box(*a, **k):
    d = _box(a, k); d["bev"], d["segs"] = _edge(min(d["bev"], min(d["size"]) * 0.45), d["segs"]); return _was["box"](**d)
def extrude(*a, **k):
    d = _ext(a, k); w = min(d["bev"], abs(d["depth"]) * 0.45) if d["bev"] > 0 else 0.0; d["bev"], d["segs"] = _edge(w, d["segs"]); d["pts"] = outline(d["pts"]); d["holes"] = [outline(h) for h in d["holes"]]; return _was["extrude"](**d)
def cyl(*a, **k):
    d = _cyl(a, k); d["n"] = sides(max(d["r"], d["r2"] or 0.0), d["n"]); return _was["cyl"](**d)
def lathe(*a, **k):
    d = _lathe(a, k); p = d["profile"]
    if d["smooth_profile"]: p = hl.catmull([(*q, 0.0) for q in p], d["steps"] if d["steps"] > 1 else 6) if len(p[0]) == 2 else hl.catmull(p, d["steps"] if d["steps"] > 1 else 6); p = [(q[0], q[1]) for q in p]; d["smooth_profile"] = False
    d["n"] = sides(max(q[0] for q in p), d["n"]); d["profile"] = lighter.profile(p, 0.00015, HARD) if len(p) > 5 else p; return _was["lathe"](**d)
def tube(*a, **k):
    d = _tube(a, k); r = d["r"] * (max(d["scale"]) if d["scale"] else 1.0); d["n"] = sides(r, d["n"]); return _was["tube"](**d)
def sweep(*a, **k):
    d = _sweep(a, k); P = [tuple(float(v) for v in p) for p in d["path"]]; prof = outline(d["profile"], True, 0.0001) if len(d["profile"]) > 8 else d["profile"]; R = max(math.hypot(*q[:2]) for q in d["profile"]); s, t, c = d["scale"], d["twist"], d["closed"]
    if len(P) > 4 and math.dist(P[0], P[-1]) > (1e-7 if c else -1):
        A = np.array(P); C = [A]
        if s: C.append(A + np.array([[0, 0, R * q] for q in s])); C.append(A + np.array([[R * q, 0, 0] for q in s]))
        if t: C.append(A + np.array([[0, 0, R * math.radians(q)] for q in t]))
        i = lighter.pick(np.stack(C), 0.00015 if R < 0.02 else 0.0002, c, (), 30.0); d["path"] = [P[q] for q in i]; d["scale"] = [s[q] for q in i] if s else s; d["twist"] = [t[q] for q in i] if t else t
    d["profile"] = prof; return _was["sweep"](**d)
def bevel(*a, **k):
    d = _bevel(a, k); w, n = _edge(d["w"], d["segs"]); d["segs"] = n; d["w"] = w or d["w"]; return _was["bevel"](**d)

def text(name, body, size, depth=0.0004, at=(0, 0, 0), mat=None, parent=None, rot=(90, 0, 0), align="CENTER", font=None):
    """Printed, engraved or gilt words are one flat layer at the height of the old front face (a quarter of the triangles); cast letters keep their sides."""
    flat = depth <= 0.0006; cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = 0 if flat else depth / 2; cu.align_x = align; cu.align_y = "CENTER"; cu.resolution_u = 2 if size < 0.05 else 3
    f = hl._font(font)
    if f: cu.font = f
    o = bpy.data.objects.new(name, cu); o.location = at; o.rotation_euler = [math.radians(r) for r in rot]; hl.link(o, parent); o = hl.apply_mods(o); o.data.materials.clear()
    if flat:
        for v in o.data.vertices: v.co.z = depth / 2
    if mat: o.data.materials.append(mat)
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(30)); return hl.uv_box(o)

def on(build):
    """Decorator for build(ctx, ...)."""
    @functools.wraps(build)
    def run(*a, **k):
        if OFF: return build(*a, **k)
        _depth[0] += 1
        try:
            if _depth[0] == 1:
                for n in _was: setattr(hl, n, globals()[n])
            return build(*a, **k)
        finally:
            _depth[0] -= 1
            if _depth[0] == 0:
                for n, f in _was.items(): setattr(hl, n, f)
    return run

def tight(err=0.0003, least=0.2, skip=(), only=None, over=300):
    """Like on(), and every finished mesh of more than `over` triangles goes through fit() at the end. skip / only: beginnings of object names. For machines: castings, wire racks, pipes, moulded shells."""
    def deco(build):
        run = on(build)
        @functools.wraps(build)
        def both(*a, **k): return fit_all(run(*a, **k), err, least, skip, only, over)
        return both
    return deco

def _facts(me):
    """Per material: area, and area in the texture."""
    me.calc_loop_triangles(); T = me.loop_triangles; n = len(T); A = np.empty(n, np.float32); T.foreach_get("area", A); m = np.empty(n, np.int32); T.foreach_get("material_index", m); k = max(1, len(me.materials)); m = np.clip(m, 0, k - 1); q = np.zeros(k)
    if me.uv_layers:
        L = np.empty(n * 3, np.int32); T.foreach_get("loops", L); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); t = u.reshape(-1, 2)[L].reshape(-1, 3, 2); a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; q = np.bincount(m, np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2, k)
    return n, np.bincount(m, A, k), q

def _tree(me): return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
def _far(me, tree, step=1): vs = me.vertices; return max((tree.find_nearest(vs[i].co)[3] or 0.0) for i in range(0, len(vs), step))   # Blender collections know no slice with a step

def fit(o, err=0.0003, least=0.2, angle=None, tries=5):
    """Fewest triangles so that no point of the old surface is farther than err from the new one, and none of the new from the old. Materials keep their area (1.5 %) and textures their scale (3 %)."""
    if OFF or o.type != "MESH" or len(o.data.polygons) < 60: return o
    if len(o.modifiers): hl.apply_mods(o)
    old = o.data; n0, a0, u0 = _facts(old); T0 = _tree(old); step = max(1, len(old.vertices) // 6000); lo, hi, best = least, 1.0, None
    for i in range(tries):
        k = lo if i == 0 else (lo + hi) / 2; t = bpy.data.objects.new("_fit", old.copy()); hl.link(t); t.modifiers.new("d", "DECIMATE").ratio = k; hl.apply_mods(t); me = t.data; n, a, u = _facts(me)
        ok = n >= 4 and len(a) == len(a0) and np.all(np.abs(a - a0) <= 0.015 * a0.sum() / len(a0) + 0.015 * a0) and abs(u.sum() - u0.sum()) <= 0.03 * max(u0.sum(), 1e-9) and _far(me, T0) <= err and _far(old, _tree(me), step) <= err
        bpy.data.objects.remove(t)
        if ok:
            if best is not None: bpy.data.meshes.remove(best)
            best, hi = me, k
            if i == 0: break
        else: bpy.data.meshes.remove(me); lo = k
        if hi - lo < 0.04: break
    if best is None: return o
    name = old.name; o.data = best
    if old.users == 0: bpy.data.meshes.remove(old)
    best.name = name; best.shade_smooth(); best.set_sharp_from_angle(angle=hl.SHARP_ANGLE if angle is None else math.radians(angle)); hl.split_normals(best); return o

def fit_all(root, err=0.0003, least=0.2, skip=(), only=None, over=300):
    """fit() for every mesh below root with more than `over` triangles. Meshes that several objects share are done once."""
    done = {}
    for o in list(hl.walk(root)):
        if OFF or o.type != "MESH" or o.name.startswith("col_") or not o.data.polygons: continue
        nm = o.name.split(".")[0]
        if any(nm.startswith(s) for s in skip) or (only and not any(nm.startswith(s) for s in only)): continue
        if o.data in done: continue
        if sum(p.loop_total - 2 for p in o.data.polygons) < over: continue
        old = o.data; sh = [q for q in hl.walk(root) if q.type == "MESH" and q.data == old and q != o]; fit(o, err, least)
        for q in sh: q.data = o.data
        done[o.data] = 1
    return root
