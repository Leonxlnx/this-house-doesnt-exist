"""House library: helpers every asset module uses. Blender 5.2, background mode.
All lengths in metres. Everything returns bpy objects with applied geometry (no modifiers left).
Conventions: UVs in metres, grain of wood along V. Materials by name via ctx.mat().
Everything is deterministic: never use Python's hash() of strings (it changes per process), use hl.stable(...).
Tests: node tools/bl.mjs blender/scene/test_hl.py
"""
import bpy, bmesh, json, math, os, random, sys, importlib.util, importlib, warnings, zlib
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion, noise

warnings.filterwarnings("ignore", category=DeprecationWarning)     # use_nodes is noisy in 5.2
ROOT = os.environ.get("HOUSE_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))).replace("\\", "/")
RAD = math.radians
SHARP_ANGLE = RAD(50)      # above 45: the middle edge of a 2-segment bevel is 45 degrees and must stay smooth

def stable(*key, mod=999):
    """Deterministic small number from any key (same in every process)."""
    return zlib.crc32(repr(key).encode("utf-8")) % mod

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def link(obj, parent=None, col=None):
    (col or bpy.context.scene.collection).objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)   # location is relative to the parent
    return obj

def empty(name, at=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.05
    o.location = at
    o.rotation_euler = [RAD(r) for r in rot]
    return link(o, parent)

def update():
    bpy.context.view_layer.update()

def world(obj):
    """World matrix from the parent chain, valid without a depsgraph update (fast, never stale)."""
    m = obj.matrix_basis.copy()
    while obj.parent is not None:
        m = obj.parent.matrix_basis @ obj.matrix_parent_inverse @ m
        obj = obj.parent
    return m

# ------------------------------------------------------------------ mesh core
def _uv_box(bm, grain="long", seed=None, rot=0.0):
    """Box projection in metres. grain: local axis ('x','y','z') that V follows, or 'long'. Never mirrored."""
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    if not bm.verts:
        return
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    dims = [hi[i] - lo[i] for i in range(3)]
    g = "xyz".index(grain) if grain in ("x", "y", "z") else max(range(3), key=lambda i: dims[i])
    r = random.Random(seed if seed is not None else 0)
    ou, ov = (r.uniform(0, 7), r.uniform(0, 7)) if seed is not None else (0, 0)
    ca, sa = math.cos(RAD(rot)), math.sin(RAD(rot))
    for f in bm.faces:
        n = f.normal
        d = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != d]
        vax, uax = (g, a if g == b else b) if g in (a, b) else (b, a)
        s = (1 if n[d] >= 0 else -1) * (1 if (uax + 1) % 3 == vax else -1)      # keeps u, v, normal right-handed
        for l in f.loops:
            u, v = l.vert.co[uax] * s, l.vert.co[vax]
            if rot: u, v = u * ca - v * sa, u * sa + v * ca
            l[uv].uv = (u + ou + d * 0.37, v + ov + d * 0.53)

def mesh_obj(name, bm, mat=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), smooth=True, uv="box", grain="long", seed=None, angle=None):
    """Turn a bmesh into a finished object. uv: 'box' | 'keep' | None."""
    bm.normal_update()
    if uv == "box":
        _uv_box(bm, grain, seed)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=angle if angle is not None else SHARP_ANGLE)
    o = bpy.data.objects.new(name, me)
    o.location = at
    o.rotation_euler = [RAD(r) for r in (rot if isinstance(rot, (tuple, list)) else (0, 0, rot))]
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    return link(o, parent)

def apply_mods(obj):
    """Apply all modifiers (works in background, any object type to mesh)."""
    update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    if obj.type == "MESH":
        old = obj.data
        obj.modifiers.clear()
        obj.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
        return obj
    o = bpy.data.objects.new(obj.name, me)
    o.matrix_local = obj.matrix_local
    link(o, obj.parent)
    for c in list(obj.children):
        c.parent = o
    bpy.data.objects.remove(obj)
    return o

def _own_mesh(obj):
    """Give the object its own mesh before editing it in place."""
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    return obj.data

def split_normals(me):
    """Area-weighted corner normals inside every smooth fan (big flat faces stay flat, bevels carry the gradient).
    Same idea as the Weighted Normal modifier, without a depsgraph evaluation."""
    nl, nf, ne = len(me.loops), len(me.polygons), len(me.edges)
    if not nf:
        return me
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    le = np.empty(nl, np.int32); me.loops.foreach_get("edge_index", le)
    ls = np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(nf, np.int32); me.polygons.foreach_get("loop_total", lt)
    fn = np.empty(nf * 3, np.float32); me.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
    fa = np.empty(nf, np.float32); me.polygons.foreach_get("area", fa)
    sharp = np.zeros(ne, bool); me.edges.foreach_get("use_edge_sharp", sharp)
    lf = np.empty(nl, np.int32); nxt = np.arange(nl, dtype=np.int32) + 1
    lf[np.concatenate([np.arange(s, s + t) for s, t in zip(ls, lt)])] = np.repeat(np.arange(nf), lt)
    nxt[ls + lt - 1] = ls
    order = np.argsort(le, kind="stable"); cnt = np.bincount(le, minlength=ne); start = np.concatenate(([0], np.cumsum(cnt)[:-1]))
    e2 = np.nonzero((cnt == 2) & ~sharp)[0]
    A, B = order[start[e2]], order[start[e2] + 1]
    same = lv[A] == lv[B]                      # inconsistent winding
    pa = np.concatenate([A, nxt[A]]); pb = np.concatenate([np.where(same, B, nxt[B]), np.where(same, nxt[B], B)])
    lab = np.arange(nl)
    while True:
        m = np.minimum(lab[pa], lab[pb]); old = lab.copy()
        np.minimum.at(lab, pa, m); np.minimum.at(lab, pb, m); lab = lab[lab]
        if np.array_equal(old, lab): break
    w = np.maximum(fa[lf], 1e-12)
    acc = np.stack([np.bincount(lab, weights=fn[lf, k] * w, minlength=nl) for k in range(3)], 1)[lab]
    ln = np.linalg.norm(acc, axis=1, keepdims=True)
    nrm = np.where(ln > 1e-14, acc / np.maximum(ln, 1e-14), fn[lf])
    me.normals_split_custom_set(nrm.tolist())
    return me

def weighted(obj):
    if len(obj.modifiers): apply_mods(obj)
    _own_mesh(obj); split_normals(obj.data)
    return obj

def smooth(obj, angle=None):
    """Smooth shading with sharp edges above `angle` degrees (default 50) and weighted normals."""
    _own_mesh(obj); obj.data.shade_smooth(); obj.data.set_sharp_from_angle(angle=SHARP_ANGLE if angle is None else RAD(angle))
    return weighted(obj)

def bevel(obj, w=0.001, segs=2, angle=30, clamp=True):
    """Bevel every edge sharper than `angle` degrees."""
    if len(obj.modifiers): apply_mods(obj)
    me = _own_mesh(obj); bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > RAD(angle)]
    if es:
        bmesh.ops.bevel(bm, geom=es, offset=w, offset_type="OFFSET", segments=segs, profile=0.5, affect="EDGES", clamp_overlap=clamp, loop_slide=True, material=-1)
    bm.to_mesh(me); bm.free(); me.update()
    return smooth(obj)

def subsurf(obj, levels=2, simple=False):
    m = obj.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = levels
    if simple: m.subdivision_type = "SIMPLE"
    apply_mods(obj); obj.data.shade_smooth()
    return obj

def solidify(obj, t, offset=-1):
    m = obj.modifiers.new("sol", "SOLIDIFY"); m.thickness = t; m.offset = offset; m.use_even_offset = True
    return apply_mods(obj)

def boolean(obj, cutter, op="DIFFERENCE", keep=False, bevel_w=0, uv_grain="long"):
    """Exact boolean. The cutter is deleted unless keep=True. UVs are re-projected, shading is rebuilt."""
    m = obj.modifiers.new("bool", "BOOLEAN"); m.object = cutter; m.operation = op; m.solver = "EXACT"
    m.material_mode = "TRANSFER" if any(cutter.data.materials) else "INDEX"      # cut faces: the cutter's material, or the object's first
    apply_mods(obj); me = obj.data; slots = me.materials[:]
    if any(slots) and None in slots:
        idx = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", idx)
        used = [i for i, x in enumerate(slots) if x is not None]; remap = np.zeros(max(len(slots), int(idx.max()) + 1), np.int32)
        for k, i in enumerate(used): remap[i] = k
        me.materials.clear()
        for i in used: me.materials.append(slots[i])
        me.polygons.foreach_set("material_index", remap[idx])
    if not keep:
        delete(cutter)
    if bevel_w: bevel(obj, bevel_w)
    else: smooth(obj)
    uv_box(obj, uv_grain)
    return obj

def delete(obj):
    for c in list(obj.children):
        delete(c)
    d = obj.data
    bpy.data.objects.remove(obj)
    if d is not None and d.users == 0 and isinstance(d, bpy.types.Mesh):
        bpy.data.meshes.remove(d)

def uv_box(obj, grain="long", seed=None):
    me = _own_mesh(obj); bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    _uv_box(bm, grain, seed); bm.to_mesh(me); bm.free()
    return obj

def uv_unit(obj, axis="y", flip=False):
    """Fit the faces that look along `axis` to 0-1 UVs, for unique images (labels, screens, art, book covers)."""
    me = _own_mesh(obj); d = "xyz".index(axis.strip("-")); a, b = [i for i in range(3) if i != d]
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]; hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for l in me.loops:
        c = me.vertices[l.vertex_index].co
        u = (c[a] - lo[a]) / max(hi[a] - lo[a], 1e-6); v = (c[b] - lo[b]) / max(hi[b] - lo[b], 1e-6)
        uv.data[l.index].uv = (1 - u if flip else u, v)
    return obj

def _corner_normals(me):
    a = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", a); return a.reshape(-1, 3)

def join(objs, name=None):
    """Join meshes, keeping materials, UVs, custom normals and the first object's pivot. Children move to the first object."""
    objs = [o for o in objs if o is not None]
    base = objs[0]; bm = bmesh.new(); mats = []; nrm = []
    uvl = bm.loops.layers.uv.new("UVMap"); inv = world(base).inverted()
    for o in objs:
        tmp = o.data.copy(); M = inv @ world(o); flip = M.determinant() < 0
        tmp.transform(M)
        if flip: tmp.flip_normals()
        nrm.append(_corner_normals(tmp))
        if tmp.uv_layers and "UVMap" not in tmp.uv_layers: tmp.uv_layers[0].name = "UVMap"
        remap = []
        for m in (o.data.materials[:] or [None]):
            if m not in mats: mats.append(m)
            remap.append(mats.index(m))
        n0 = len(bm.faces); bm.from_mesh(tmp); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = remap[min(f.material_index, len(remap) - 1)]
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name or base.name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    me.normals_split_custom_set(np.concatenate(nrm).tolist())
    base.data = me
    if name: base.name = name
    for o in objs[1:]:
        for c in list(o.children):
            mw = world(c); c.parent = base; c.matrix_parent_inverse = Matrix.Identity(4); c.matrix_basis = world(base).inverted() @ mw
        bpy.data.objects.remove(o)
    return base

def copy(obj, at=None, rot=None, parent="same", linked=True):
    """Duplicate with children. linked=True shares the mesh (instancing)."""
    n = obj.copy()
    if obj.data is not None and not linked: n.data = obj.data.copy()
    link(n, obj.parent if parent == "same" else parent)
    n.matrix_parent_inverse = Matrix.Identity(4)
    if at is not None: n.location = at
    if rot is not None: n.rotation_euler = [RAD(r) for r in rot]
    for c in obj.children:
        copy(c, parent=n, linked=linked)
    return n

# ------------------------------------------------------------------ primitives (all beveled)
def box(name, size, at=(0, 0, 0), mat=None, parent=None, bev=0.0015, segs=2, rot=(0, 0, 0), origin="center", grain="long", seed=None):
    """origin: 'center' | 'bottom' | (ox,oy,oz) offset of the box centre from the object origin."""
    off = {"center": (0, 0, 0), "bottom": (0, 0, size[2] / 2)}.get(origin, origin) if isinstance(origin, str) else origin
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=off, verts=bm.verts)
    b = min(bev, min(size) * 0.45)
    if b > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
    o = mesh_obj(name, bm, mat, parent, at, rot, grain=grain, seed=seed)
    return weighted(o) if b > 0 else o

def rounded_rect(w, h, r, segs=6):
    """2D points, counter-clockwise, centred."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); pts = []
    if r < 1e-6: return [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(segs + 1):
            a = RAD(a0 + 90 * i / segs); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def circle(r, n=32, r2=None):
    return [(r * math.cos(2 * math.pi * i / n), (r2 or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]

def extrude(name, pts, depth, at=(0, 0, 0), mat=None, parent=None, bev=0.001, segs=2, rot=(0, 0, 0), plane="xy", holes=(), grain="long", seed=None):
    """Extrude a 2D outline. plane 'xy' goes up +Z, 'xz' goes towards -Y (a front panel), 'yz' goes +X. holes: outlines cut out."""
    bm = bmesh.new()
    def loop(p): return [bm.verts.new((x, y, 0)) for x, y in p]
    edges = []
    for p in (pts, *holes):
        vs = loop(p); edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    if holes:
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges, normal=(0, 0, 1))
    else:
        bm.faces.new(bm.verts[:])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    top = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if bev > 0:
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > RAD(50)]
        bmesh.ops.bevel(bm, geom=es, offset=min(bev, abs(depth) * 0.45), segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
    M = {"xy": Matrix.Identity(4), "xz": Matrix.Rotation(RAD(90), 4, "X"), "yz": Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))}[plane]
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    o = mesh_obj(name, bm, mat, parent, at, rot, grain=grain, seed=seed)
    return weighted(o)

def cyl(name, r, h, at=(0, 0, 0), mat=None, parent=None, bev=0.001, n=40, rot=(0, 0, 0), axis="z", r2=None, origin="bottom"):
    """Cylinder or cone, base at origin (origin='center' centres it). axis 'z' grows +Z, 'x' grows +X, 'y' grows towards -Y (out of a front)."""
    r2 = r if r2 is None else r2; z0 = -h / 2 if origin == "center" else 0
    def rim(rr, z, s):       # from the cap edge to the side, s = +1 at the bottom, -1 at the top
        b = min(bev, h * 0.4, rr * 0.4)
        if rr < 1e-6: return [(0, z)]
        if b <= 1e-6: return [(rr, z)]
        k = b * (1 - math.sqrt(0.5))
        return [(rr - b, z)] + ([(rr - k, z + s * k)] if b >= 0.0008 else []) + [(rr, z + s * b)]
    prof = ([(0, z0)] if r >= 1e-6 else []) + rim(r, z0, 1) + rim(r2, z0 + h, -1)[::-1] + ([(0, z0 + h)] if r2 >= 1e-6 else [])
    return lathe(name, prof, at, mat, parent, n, rot, axis, steps=1)

def lathe(name, profile, at=(0, 0, 0), mat=None, parent=None, n=48, rot=(0, 0, 0), axis="z", steps=1, smooth_profile=False, uv_m=True):
    """Revolve [(radius, z), ...] about Z (or X/Y, see cyl). smooth_profile=True runs a Catmull-Rom through the points (steps per segment).
    A profile whose last point equals the first makes a closed ring. Flat zones get planar UVs, the rest runs around (U) and along (V), in metres."""
    p = catmull(profile, steps if steps > 1 else 6) if smooth_profile else profile
    p = [(max(q[0], 0.0), q[1]) for q in p]; p = [q for i, q in enumerate(p) if i == 0 or math.dist(q, p[i - 1]) > 1e-8]
    ring = len(p) > 3 and p[0][0] > 1e-6 and math.dist(p[0], p[-1]) < 1e-7
    acc = [0]
    for i in range(1, len(p)): acc.append(acc[-1] + math.dist(p[i], p[i - 1]))
    P = p[:-1] if ring else p
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); rings = []; rm = max(r for r, _ in P)
    for r, z in P:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    ku = 2 * math.pi * rm / n
    for k in range(len(p) - 1):
        a, b = rings[k], rings[(k + 1) % len(rings)]; va, vb = acc[k], acc[k + 1]
        if len(a) == 1 and len(b) == 1: continue
        flat = abs(p[k + 1][1] - p[k][1]) < 0.12 * abs(p[k + 1][0] - p[k][0])
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1: q = ((a[0], i + 0.5, va), (b[j], i + 1, vb), (b[i], i, vb))
            elif len(b) == 1: q = ((a[i], i, va), (a[j], i + 1, va), (b[0], i + 0.5, vb))
            else: q = ((a[i], i, va), (a[j], i + 1, va), (b[j], i + 1, vb), (b[i], i, vb))
            f = bm.faces.new([w[0] for w in q])
            for l, (vt, iu, v) in zip(f.loops, q):
                l[uvl].uv = (vt.co.x, vt.co.y) if flat else (iu * ku, v)
    bm.verts.ensure_lookup_table()
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if axis != "z":
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(RAD(90), 4, "Y") if axis == "x" else Matrix.Rotation(RAD(90), 4, "X"), verts=bm.verts[:])
    return weighted(mesh_obj(name, bm, mat, parent, at, rot, uv="keep"))

def sphere(name, r, at=(0, 0, 0), mat=None, parent=None, n=32, scale=(1, 1, 1)):
    p = [(r * math.sin(math.pi * i / (n // 2)), -r * math.cos(math.pi * i / (n // 2))) for i in range(n // 2 + 1)]
    p[0] = (0, -r); p[-1] = (0, r)
    o = lathe(name, p, at, mat, parent, n)
    if scale != (1, 1, 1): o.data.transform(Matrix.Diagonal((*scale, 1))); o.data.update()
    return o

def catmull(pts, steps=6, closed=False):
    P = [Vector(p) for p in pts]; out = []; n = len(P)
    for i in range(n if closed else n - 1):
        p0 = P[(i - 1) % n] if closed or i > 0 else P[0]; p1 = P[i]; p2 = P[(i + 1) % n]; p3 = P[(i + 2) % n] if closed or i + 2 < n else P[-1]
        for s in range(steps):
            t = s / steps; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (3 * p1 - p0 - 3 * p2 + p3) * t3)))
    if not closed: out.append(tuple(P[-1]))
    return out

def fillet_path(pts, r, segs=6):
    """Round the corners of a 3D polyline (pipes, handles, rails)."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a = (P[i - 1] - P[i]); b = (P[i + 1] - P[i]); la, lb = a.length, b.length; a.normalize(); b.normalize()
        ang = a.angle(b, math.pi)
        if ang > math.pi - 1e-3 or ang < 1e-3 or la < 1e-9 or lb < 1e-9: out.append(P[i]); continue
        d = min(r / math.tan(ang / 2), la * 0.49, lb * 0.49); rr = d * math.tan(ang / 2)
        s, e = P[i] + a * d, P[i] + b * d; c = P[i] + (a + b).normalized() * (rr / math.sin(ang / 2))
        v0, v1 = s - c, e - c
        for k in range(segs + 1):
            out.append(c + v0.normalized().slerp(v1.normalized(), k / segs) * rr)   # slerp returns unit vectors
    out.append(P[-1])
    return [tuple(p) for p in out]

def sweep(name, path, profile, at=(0, 0, 0), mat=None, parent=None, closed=False, up=(0, 0, 1), caps=True, scale=None, twist=None, smooth_angle=None):
    """Sweep a closed 2D profile [(x,y)] along a 3D path. Profile x points to the RIGHT of travel (T x up), y points up.
    Corners are mitred (keeps the section constant), so it also does trim, mouldings and frames. UVs in metres: V along the path.
    scale / twist: one number per path point (twist in degrees)."""
    n0 = len(path); keep = [i for i in range(n0) if i == 0 or (Vector(path[i]) - Vector(path[i - 1])).length > 1e-7]
    if closed and len(keep) > 3 and (Vector(path[keep[-1]]) - Vector(path[keep[0]])).length < 1e-7: keep.pop()
    P = [Vector(path[i]) for i in keep]; scale = [scale[i] for i in keep] if scale else None; twist = [twist[i] for i in keep] if twist else None
    n = len(P); m = len(profile); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); T = []; bend = []
    for i in range(n):
        d0 = (P[i] - P[i - 1]).normalized() if closed or i > 0 else None
        d1 = (P[(i + 1) % n] - P[i]).normalized() if closed or i < n - 1 else None
        d0 = d0 if d0 is not None else d1; d1 = d1 if d1 is not None else d0
        t = d0 + d1; t = t.normalized() if t.length > 1e-6 else d1; T.append(t)
        b = d1 - d0; b -= t * b.dot(t); c = max(t.dot(d1), 0.25)
        bend.append((b.normalized(), 1 / c - 1) if b.length > 1e-6 else (None, 0))
    u = Vector(up)
    if abs(u.normalized().dot(T[0])) > 0.98: u = Vector((1, 0, 0)) if abs(T[0].x) < 0.9 else Vector((0, 1, 0))
    nrm = (u - T[0] * u.dot(T[0])).normalized(); N = [nrm]; dist = [0]
    for i in range(1, n):
        nrm = T[i - 1].rotation_difference(T[i]) @ nrm; nrm = (nrm - T[i] * nrm.dot(T[i])).normalized(); N.append(nrm)
        dist.append(dist[-1] + (P[i] - P[i - 1]).length)
    L = dist[-1] + ((P[0] - P[-1]).length if closed else 0); fix = 0.0
    if closed:        # spread the holonomy of a non-planar loop over its length so the section closes on itself
        e = T[-1].rotation_difference(T[0]) @ N[-1]; e = (e - T[0] * e.dot(T[0])).normalized()
        fix = math.atan2(T[0].dot(e.cross(N[0])), max(-1, min(1, e.dot(N[0]))))
    rings = []
    for i in range(n):
        nr = N[i] if not fix else Quaternion(T[i], fix * dist[i] / L) @ N[i]
        bi = T[i].cross(nr); s = scale[i] if scale else 1; a = RAD(twist[i]) if twist else 0; ca, sa = math.cos(a), math.sin(a); bd, k = bend[i]; ring = []
        for x, y in profile:
            o = bi * ((x * ca - y * sa) * s) + nr * ((x * sa + y * ca) * s)
            if bd is not None: o = o + bd * (o.dot(bd) * k)
            ring.append(bm.verts.new(P[i] + o))
        rings.append(ring)
    pl = [0]
    for i in range(m): pl.append(pl[-1] + math.dist(profile[i], profile[(i + 1) % m]))
    for i in range(n if closed else n - 1):
        k = (i + 1) % n; v0 = dist[i]; v1 = dist[k] if k else L
        for j in range(m):
            f = bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[k][(j + 1) % m], rings[k][j]))
            for l, w in zip(f.loops, ((pl[j], v0), (pl[j + 1], v0), (pl[j + 1], v1), (pl[j], v1))): l[uvl].uv = w
    if caps and not closed:
        for r in (rings[0][::-1], rings[-1]):
            f = bm.faces.new(r); idx = {v: j for j, v in enumerate(rings[0] if r[0] in rings[0] else rings[-1])}
            for l in f.loops: l[uvl].uv = profile[idx[l.vert]]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return weighted(mesh_obj(name, bm, mat, parent, at, uv="keep", angle=smooth_angle))

def tube(name, path, r, at=(0, 0, 0), mat=None, parent=None, n=16, closed=False, fillet=0, scale=None):
    p = fillet_path(path, fillet) if fillet else path
    return sweep(name, p, circle(r, n), at, mat, parent, closed, scale=scale)

def grid(name, w, d, nx, ny, fn=None, at=(0, 0, 0), mat=None, parent=None, thickness=0):
    """Height field / cloth sheet: fn(u,v)->(x,y,z) or z offset."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny; x, y, z = (u - 0.5) * w, (v - 0.5) * d, 0
            if fn:
                r = fn(u, v); (x, y, z) = r if isinstance(r, (tuple, list, Vector)) else (x, y, r)
            V.append(bm.verts.new((x, y, z)))
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new([V[j * (nx + 1) + i], V[j * (nx + 1) + i + 1], V[(j + 1) * (nx + 1) + i + 1], V[(j + 1) * (nx + 1) + i]])
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a / nx * w, b / ny * d)
    o = mesh_obj(name, bm, mat, parent, at, uv="keep", angle=RAD(80))
    return solidify(o, thickness) if thickness else o

def cushion(name, size, at=(0, 0, 0), mat=None, parent=None, puff=0.35, seam=0.0035, res=22, wrinkle=0.004, seed=0, rot=(0, 0, 0), sag=0.0):
    """Upholstery cushion or pillow with a crown, soft corners, a piped seam and light wrinkles. size=(w,d,h).
    puff: 0.2 boxy seat cushion, 0.35 firm, 0.6 soft pillow with thin edges. sag presses the top centre down (metres)."""
    w, d, h = size; r = random.Random(seed); s = r.uniform(0, 100); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); L = {}; UV = {}
    def par(i):              # grid lines gather at the rim, where the surface turns
        t = i / res * 2 - 1; return 0.35 * t + 0.65 * math.sin(t * math.pi / 2)
    def rim(u, v):           # soft corners and a slightly drawn-in edge
        k = 1 - 0.035 * (abs(u * v) ** 3)
        return u * w / 2 * k * (1 - 0.03 * (1 - v * v) * abs(u) ** 8), v * d / 2 * k * (1 - 0.03 * (1 - u * u) * abs(v) ** 8)
    for side in (1, -1):
        for j in range(res + 1):
            for i in range(res + 1):
                u, v = par(i), par(j); on = i in (0, res) or j in (0, res); key = (i, j, 0 if on else side)
                if key in L: continue
                e = max((1 - abs(u) ** 6) * (1 - abs(v) ** 6), 0); z = 0.0
                if not on:
                    nz = noise.noise(Vector((u * 2.3 + s, v * 2.3, side * 3.1))) * wrinkle * 1.6 + noise.noise(Vector((u * 7 + s, v * 7, side))) * wrinkle * 0.6
                    z = side * h / 2 * e ** puff + nz * min(1, (1 - max(abs(u), abs(v))) * 5) - (sag * max(0, 1 - (u * u + v * v)) if side > 0 else 0)
                x, y = rim(u, v); L[key] = bm.verts.new((x, y, z))
        G = [[L[(i, j, 0 if (i in (0, res) or j in (0, res)) else side)] for i in range(res + 1)] for j in range(res + 1)]; c = res // 2
        for j in range(res + 1):          # UVs follow the arc length, so a weave does not stretch over the rim
            for i in range(res + 1):
                row = sum((G[j][k + 1].co - G[j][k].co).length for k in range(min(i, c), max(i, c))) * (1 if i > c else -1)
                col = sum((G[k + 1][i].co - G[k][i].co).length for k in range(min(j, c), max(j, c))) * (1 if j > c else -1)
                UV[(i, j)] = (row * side, col)
        for j in range(res):
            for i in range(res):
                q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); q = q if side > 0 else q[::-1]
                f = bm.faces.new([G[b][a] for a, b in q])
                for l, k in zip(f.loops, q): l[uvl].uv = UV[k]
    o = mesh_obj(name, bm, mat, parent, at, rot, uv="keep", angle=RAD(100))
    if seam:
        ring = [(i, 0) for i in range(res)] + [(res, j) for j in range(res)] + [(i, res) for i in range(res, 0, -1)] + [(0, j) for j in range(res, 0, -1)]
        p = tube(name + "_piping", [(*rim(par(i), par(j)), 0) for i, j in ring], seam, mat=mat, parent=o, n=8, closed=True)
        o = join([o, p])
    return o

def cloth(obj, colliders=(), pins=None, frames=60, quality=8, mass=0.3, stiffness=15, bending=0.5, self_col=True, pressure=0, shrink=0, thickness=0.004):
    """Run a cloth simulation and freeze the result. pins: function(world co)->weight 0..1. Colliders need real thickness and about 1 cm grid."""
    sc = bpy.context.scene; mods = []; sc.frame_set(1); update()
    for c in colliders:
        mods.append((c, c.modifiers.new("cloth_col", "COLLISION"))); c.collision.thickness_outer = thickness; c.collision.cloth_friction = 12
    m = obj.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = quality; s.mass = mass
    s.tension_stiffness = s.compression_stiffness = stiffness; s.shear_stiffness = stiffness / 2; s.bending_stiffness = bending; s.shrink_min = shrink
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    if pins:
        vg = obj.vertex_groups.new(name="pin"); M = world(obj)
        for v in obj.data.vertices:
            w = pins(M @ v.co)
            if w > 0: vg.add([v.index], w, "REPLACE")
        s.vertex_group_mass = "pin"
    c = m.collision_settings; c.use_self_collision = self_col; c.distance_min = thickness; c.self_distance_min = thickness; c.collision_quality = 4
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc.frame_start = 1; sc.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    apply_mods(obj)
    for c, cm in mods: c.modifiers.remove(cm)
    obj.vertex_groups.clear(); sc.frame_set(1)
    obj.data.shade_smooth()
    return obj

FONTS = {}
def _font(path=None):
    """Label font. Default: Inter (SIL Open Font License), shipped with Blender."""
    p = path or os.path.join(bpy.utils.system_resource("DATAFILES", path="fonts"), "Inter.woff2")
    if p not in FONTS or FONTS[p] not in bpy.data.fonts[:]:
        try: FONTS[p] = bpy.data.fonts.load(p, check_existing=True)
        except Exception as e: print("FONT", p, e); FONTS[p] = None
    return FONTS[p]

def text(name, body, size, depth=0.0004, at=(0, 0, 0), mat=None, parent=None, rot=(90, 0, 0), align="CENTER", font=None):
    """Raised lettering as a mesh. The default rot reads from the front (-Y)."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = depth / 2; cu.align_x = align; cu.align_y = "CENTER"; cu.resolution_u = 4
    f = _font(font)
    if f: cu.font = f
    o = bpy.data.objects.new(name, cu); o.location = at; o.rotation_euler = [RAD(r) for r in rot]; link(o, parent)
    o = apply_mods(o); o.data.materials.clear()
    if mat: o.data.materials.append(mat)
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=RAD(30))
    return uv_box(o)

def displace(obj, amp, scale, seed=0, along="normal"):
    """Organic noise displacement (fruit, bread, stone, soil)."""
    me = obj.data; ns = [v.normal.copy() for v in me.vertices]; off = Vector((seed * 13.7, seed * 7.1, seed * 3.3))
    for v, n in zip(me.vertices, ns):
        v.co += (n if along == "normal" else Vector((0, 0, 1))) * noise.fractal(v.co * scale + off, 1.0, 2.0, 4) * amp
    me.update(); return obj

# ------------------------------------------------------------------ common building blocks
def shaker_front(ctx, name, w, h, mat, at=(0, 0, 0), parent=None, t=0.020, rail=0.057, recess=0.009, origin="center"):
    """Shaker door or drawer front in the XZ plane, back at y=0, front face towards -Y at y=-t. origin: 'center' | 'left' | 'right' (hinge edge at x=0).
    The object's origin is `at` (relative to the parent), at mid height, so it is the pivot."""
    dx = {"center": 0, "left": w / 2, "right": -w / 2}[origin]; b = 0.0012
    r = min(rail, w * 0.3, h * 0.3); parts = []
    for sx in (-1, 1):
        parts.append(box(name, (r, t, h), (dx + sx * (w - r) / 2, -t / 2, 0), mat, None, b, grain="z", seed=stable(name, sx)))
    for sz in (-1, 1):       # rails run one bevel width into the stiles: a hairline joint instead of a groove
        parts.append(box(name, (w - 2 * r + 2 * b, t, r), (dx, -t / 2, sz * (h - r) / 2), mat, None, b, grain="x", seed=stable(name, sz, 1)))
    parts.append(box(name, (w - 2 * r + 0.004, t - recess - 0.004, h - 2 * r + 0.004), (dx, -(t - recess - 0.004) / 2 - 0.002, 0), mat, None, 0.0006, grain="z", seed=stable(name)))
    o = join(parts, name)
    o.data.transform(Matrix.Translation(o.location))
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at
    return o

def bar_pull(ctx, name, length, mat, at=(0, 0, 0), parent=None, vertical=False, r=0.005, standoff=0.032):
    """Round bar handle with two posts. Mounted on a surface facing -Y."""
    L = length; parts = [cyl(name, r, L, (-L / 2, -standoff, 0), mat, None, 0.0012, 20, axis="x")]
    for s in (-1, 1): parts.append(cyl(name, r * 0.85, standoff, (s * (L / 2 - min(0.018, L * 0.2)), 0, 0), mat, None, 0.0004, 16, axis="y"))
    o = join(parts, name); o.data.transform(Matrix.Translation(o.location))
    if vertical: o.data.transform(Matrix.Rotation(RAD(90), 4, "Y"))
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at
    return o

def screw(ctx, name, r=0.003, at=(0, 0, 0), mat=None, parent=None, axis="-y"):
    """Small pan-head screw with a cross slot, looking along `axis`."""
    o = lathe(name, [(0, r * 0.62), (r * 0.6, r * 0.55), (r * 0.95, r * 0.2), (r, 0), (0, 0)], mat=mat, parent=parent, n=20)
    a = box(name + "a", (r * 1.1, r * 0.22, r * 0.5), (0, 0, r * 0.62), bev=0); b = box(name + "b", (r * 0.22, r * 1.1, r * 0.5), (0, 0, r * 0.62), bev=0)
    boolean(o, a); boolean(o, b)
    R = {"-y": Matrix.Rotation(RAD(90), 4, "X"), "y": Matrix.Rotation(RAD(-90), 4, "X"), "x": Matrix.Rotation(RAD(90), 4, "Y"), "-x": Matrix.Rotation(RAD(-90), 4, "Y"), "z": Matrix.Identity(4), "-z": Matrix.Rotation(math.pi, 4, "X")}[axis]
    o.data.transform(R); o.location = at
    return o

# ------------------------------------------------------------------ context handed to asset modules
class Ctx:
    def __init__(self):
        import mats
        self.mats = mats
    def mat(self, name): return self.mats.get(name)
    def root(self, name): return empty(name)
    def hs(self, obj, data): obj["hs"] = json.dumps(data, separators=(",", ":")); return obj
    def fx(self, name, data, at, parent, rot=(0, 0, 0)):
        return self.hs(empty(name, at, parent, rot), data)
    def col(self, parent, size, at=(0, 0, 0), rot=(0, 0, 0), i=[0]):
        """Invisible box collider."""
        i[0] += 1; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts[:])
        o = mesh_obj(f"col_{i[0]}", bm, None, parent, at, rot, smooth=False, uv=None); o.display_type = "WIRE"; o.hide_render = True
        return o
    def col_hull(self, src, parent=None, max_verts=64):
        """Convex hull collider from an object's mesh, simplified to about max_verts. Child of src unless `parent` is given."""
        co = np.empty(len(src.data.vertices) * 3, np.float32); src.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if parent is not None and parent != src:
            M = np.array(world(parent).inverted() @ world(src)); co = co @ M[:3, :3].T + M[:3, 3]
        if len(co) > max_verts:         # support points in evenly spread directions
            k = np.arange(max_verts) + 0.5; ph = np.arccos(1 - 2 * k / max_verts); th = np.pi * (1 + 5 ** 0.5) * k
            D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); sz = np.maximum(np.ptp(co, axis=0), 1e-6)
            co = co[np.unique(np.argmax((co / sz) @ D.T, axis=0))]
        bm = bmesh.new(); vs = [bm.verts.new(c) for c in co]; bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj("col_h_" + src.name, bm, None, parent if parent is not None else src, smooth=False, uv=None); o.display_type = "WIRE"; o.hide_render = True
        return self.hs(o, {"collider": "hull"})

def load_asset(path):
    """path like 'kitchen/fridge_french'"""
    f = f"{ROOT}/blender/assets/{path}.py"
    spec = importlib.util.spec_from_file_location("asset_" + path.replace("/", "_"), f)
    m = importlib.util.module_from_spec(spec)
    d = os.path.dirname(f)
    if d not in sys.path: sys.path.insert(0, d)       # packs may share a local helper module (name it <pack>_common.py)
    spec.loader.exec_module(m)
    return m

def walk(o):
    yield o
    for c in o.children: yield from walk(c)

def hs_of(o):
    return json.loads(o["hs"]) if "hs" in o else {}

AX = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1)), "-x": Vector((-1, 0, 0)), "-y": Vector((0, -1, 0)), "-z": Vector((0, 0, -1))}
def set_open(root, amount):
    """Pose every hinge/slide/toggle/rotary joint at amount 0..1 of its range, measured from the modelled rest pose (safe to call again)."""
    for o in walk(root):
        h = hs_of(o); j = h.get("joint")
        if j in ("hinge", "slide", "toggle", "rotary"):
            if "_rest" not in o: o["_rest"] = [x for row in o.matrix_basis for x in row]
            q = list(o["_rest"]); rest = Matrix([q[0:4], q[4:8], q[8:12], q[12:16]])
            lo, hi = h.get("min", 0), h.get("max", 0); a = AX[h.get("axis", "z")]
            v = (lo + (hi - lo) * amount) if amount else 0
            o.matrix_basis = rest @ (Matrix.Translation(a * v) if j == "slide" else Matrix.Rotation(RAD(v), 4, a))
    update()

def tris(root):
    return sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in walk(root) if o.type == "MESH" and not o.name.startswith("col_"))
