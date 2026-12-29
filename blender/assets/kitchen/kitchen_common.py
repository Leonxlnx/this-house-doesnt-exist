"""Shared helpers for every Lane B pack (kitchen, kitchenware, food, bath, utility).

In any asset file:
    import sys, hl
    sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
    import kitchen_common as kc

"""
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix
import hl
RAD = math.radians

# ------------------------------------------------------------------ kitchen numbers (single source for cabinets, counters, layout)
KICK_H, KICK_IN = 0.105, 0.075      # toe kick
BASE_H = 0.88                       # top of the base cabinets, stone sits on it
STONE_T = 0.04; COUNTER_Z = 0.92
BASE_D = 0.60                       # carcase depth, front panel 0.02 in front of it, counter depth 0.64
FRONT_T = 0.02; GAP = 0.003         # reveal between fronts
STUD = 0.018                        # plywood thickness

# ------------------------------------------------------------------ cabinets
def pull(ctx, name, length, at, parent, vertical=False, mat="k_brass"):
    """Slim aged-brass bar pull, on a surface facing -Y."""
    return hl.bar_pull(ctx, name, length, ctx.mat(mat), at, parent, vertical, r=0.0052, standoff=0.034)

def knob(ctx, name, at, parent, mat="k_brass", r=0.0155):
    k = hl.lathe(name, [(0, 0), (0.0095, 0), (0.0095, 0.0018), (0.006, 0.004), (0.0052, 0.012), (0.0075, 0.0165), (r * 0.93, 0.0185), (r, 0.0215), (r * 0.985, 0.025), (r * 0.8, 0.0275), (0, 0.0285)], mat=ctx.mat(mat), parent=parent, n=36)
    k.data.transform(Matrix.Rotation(RAD(90), 4, "X")); k.location = at
    return k

def hinge_cup(ctx, name, at, parent, side=1, mat="k_steel"):
    """Concealed European hinge as seen on the inside of a door (inside faces +Y)."""
    m = ctx.mat(mat)
    return hl.join([hl.lathe(name, [(0, 0.0004), (0.0145, 0.0004), (0.0165, 0.0012), (0.0175, 0)], at, m, parent, 28, rot=(-90, 0, 0)),
                    hl.box(name, (0.052, 0.0022, 0.013), (at[0], at[1] + 0.0008, at[2]), m, parent, 0.0005),
                    hl.box(name, (0.040, 0.010, 0.012), (at[0] - side * 0.022, at[1] + 0.006, at[2]), m, parent, 0.0012)], name)

def drawer(ctx, name, w, h, front_mat, at, parent, depth=0.50, travel=0.46, box_h=None, pull_len=None, front_w=None, label="drawer", flat=False, wood="k_maple", shift=0.0):
    """Drawer: front (origin = centre of the back of its front panel) + dovetail-style wood box with 5 colliders, on soft-close slides.
    w is the front width, the box is 0.05 narrower. Returns the moving part; put loose things in its `inside` (z of the floor relative to origin)."""
    W = front_w or w; t = 0.015; bh = box_h or max(0.06, h - 0.055); bw = w - 0.056; z0 = -h / 2 + 0.022
    f = hl.box(name, (W, FRONT_T, h), at, ctx.mat(front_mat), parent, 0.0015, origin=(0, -FRONT_T / 2, 0), grain="x") if flat else hl.shaker_front(ctx, name, W, h, ctx.mat(front_mat), at, parent)
    m = ctx.mat(wood); parts = []
    for s in (-1, 1): parts.append(hl.box(name + "_side", (t, depth, bh), (s * (bw / 2 - t / 2), depth / 2 + 0.001, z0 + bh / 2), m, f, 0.0012, grain="y", seed=3 + s))
    parts.append(hl.box(name + "_fr", (bw - 2 * t, t, bh), (0, t / 2 + 0.001, z0 + bh / 2), m, f, 0.0012, grain="x", seed=8))
    parts.append(hl.box(name + "_bk", (bw - 2 * t, t, bh - 0.012), (0, depth - t / 2, z0 + bh / 2 - 0.006), m, f, 0.0012, grain="x", seed=9))
    parts.append(hl.box(name + "_bt", (bw - 2 * t, depth - 2 * t, 0.008), (0, depth / 2, z0 + 0.012), m, f, 0, grain="y", seed=5))
    # dovetail lines: thin darker end grain at the front corners
    for s in (-1, 1):
        k = max(2, int(bh / 0.03))
        for i in range(k): parts.append(hl.box(name + "_dt", (0.0006, 0.0125, 0.013), (s * (bw / 2 + 0.0001), 0.0085, z0 + bh * (i + 0.5) / k), ctx.mat("k_maple_end"), f, 0))
    hl.join(parts, name + "_box")
    for s in (-1, 1): hl.box(name + "_slide", (0.010, depth - 0.03, 0.026), (s * (bw / 2 + 0.0065), depth / 2 + 0.02, z0 + 0.012), ctx.mat("k_zinc"), f, 0.001)
    ctx.col(f, (bw, depth, 0.008), (0, depth / 2, z0 + 0.012))
    for s in (-1, 1): ctx.col(f, (t, depth, bh), (s * (bw / 2 - t / 2), depth / 2, z0 + bh / 2))
    ctx.col(f, (bw, t, bh), (0, depth - t / 2, z0 + bh / 2)); ctx.col(f, (W, FRONT_T, h), (0, -FRONT_T / 2, 0))
    ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label, "feel": "drawer_soft"})
    L = pull_len or (0.16 if W < 0.5 else 0.22 if W < 0.75 else 0.32)
    pull(ctx, name + "_pull", L, (0, -FRONT_T, h * 0.5 - 0.0285) if h > 0.2 else (0, -FRONT_T if flat else -0.0090, 0), f)          # low fronts: the pull stands on the recessed panel (hl.shaker_front: 9 mm in front of the back)
    f["inside"] = z0 + 0.0165
    return f

def door(ctx, name, w, h, front_mat, at, parent, hinge="left", pull_at="top", label="cabinet door", max_deg=108, pull_len=0.16, handle=True, glass=None, hinges=True):
    """Shaker door hinged at `at` (x of the hinge edge, y of the back of the panel, z of the centre). Opens towards -Y.
    pull_at: 'top' (base cabinets) | 'bottom' (uppers) | 'mid' (tall). glass: material name for a glazed door."""
    m = ctx.mat(front_mat); s = 1 if hinge == "left" else -1; r = 0.057
    if glass:
        parts = [hl.box(name, (r, FRONT_T, h), (s * w / 2 + sx * (w - r) / 2, -FRONT_T / 2, 0), m, None, 0.0012, grain="z", seed=4 + sx) for sx in (-1, 1)]
        parts += [hl.box(name, (w - 2 * r, FRONT_T, r), (s * w / 2, -FRONT_T / 2, sz * (h - r) / 2), m, None, 0.0012, grain="x", seed=7 + sz) for sz in (-1, 1)]
        d = hl.empty(name + "_t"); d = hl.join(parts, name); d.data.transform(Matrix.Translation(d.location)); d.location = at; d.parent = parent; d.matrix_parent_inverse = Matrix.Identity(4)
        hl.box(name + "_glass", (w - 2 * r + 0.012, 0.004, h - 2 * r + 0.012), (s * w / 2, -FRONT_T / 2 + 0.002, 0), ctx.mat(glass), d, 0)
    else: d = hl.shaker_front(ctx, name, w, h, m, at, parent, origin=hinge)
    ctx.hs(d, {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": max_deg, "name": label, "feel": "cabinet_soft"})
    ctx.col(d, (w, FRONT_T, h), (s * w / 2, -FRONT_T / 2, 0))
    if handle:
        z = {"top": h / 2 - 0.045 - pull_len / 2, "bottom": -h / 2 + 0.045 + pull_len / 2, "mid": 0}[pull_at] if isinstance(pull_at, str) else pull_at
        pull(ctx, name + "_pull", pull_len, (s * (w - 0.0285), -FRONT_T, z), d, vertical=True)
    if hinges:
        for z in ((-h / 2 + 0.09, h / 2 - 0.09) if h < 1.2 else (-h / 2 + 0.1, 0, h / 2 - 0.1)): hinge_cup(ctx, name + "_h", (s * 0.024, 0, z), d, s)
    return d

def carcase(ctx, w, h, d, z, parent, wood="k_maple", shelves=(), left_end=None, right_end=None, back=True, top=True, bottom=True, name="carcase"):
    """Plywood box with its front edge at y=-d/2 .. back at +d/2 (centre of the footprint at x=0,y=0), with box colliders.
    shelves: z heights (absolute). left_end/right_end: painted finished end panel material."""
    m = ctx.mat(wood); T = STUD; P = []
    for s, end in ((-1, left_end), (1, right_end)):
        P.append(hl.box(name, (T, d, h), (s * (w / 2 - T / 2), 0, z + h / 2), m, parent, 0.0006, grain="z", seed=11 + s))
        ctx.col(parent, (T, d, h), (s * (w / 2 - T / 2), 0, z + h / 2))
        if end: hl.box(name + "_end", (0.019, d + FRONT_T, h), (s * (w / 2 + 0.0095), -FRONT_T / 2, z + h / 2), ctx.mat(end), parent, 0.0015, grain="z")
    iw = w - 2 * T
    if bottom: P.append(hl.box(name, (iw, d, T), (0, 0, z + T / 2), m, parent, 0.0006, grain="x", seed=2)); ctx.col(parent, (iw, d, T), (0, 0, z + T / 2))
    if top: P.append(hl.box(name, (iw, d, T), (0, 0, z + h - T / 2), m, parent, 0.0006, grain="x", seed=3)); ctx.col(parent, (iw, d, T), (0, 0, z + h - T / 2))
    if back: P.append(hl.box(name, (iw, 0.006, h - 2 * T), (0, d / 2 - 0.004, z + h / 2), m, parent, 0, grain="z", seed=4)); ctx.col(parent, (w, 0.012, h), (0, d / 2 - 0.006, z + h / 2))
    hl.join(P, name)
    for i, sz in enumerate(shelves):
        hl.box(f"{name}_shelf{i}", (iw - 0.002, d - 0.03, T), (0, 0.012, sz + T / 2), m, parent, 0.0012, grain="x", seed=20 + i); ctx.col(parent, (iw, d - 0.03, T), (0, 0.012, sz + T / 2))
        for sx in (-1, 1):
            for sy in (-1, 1): hl.cyl(f"{name}_pin", 0.0025, 0.012, (sx * (iw / 2 - 0.006), sy * (d / 2 - 0.05), sz - 0.0026), ctx.mat("k_zinc"), parent, 0.0004, 10, axis="x", origin="center")

# ------------------------------------------------------------------ colliders, labels, imports
def col_vessel(ctx, parent, r, h, t=0.004, z=0.0, n=10, r2=None):
    """Compound collider for anything round and open (mug, glass, bowl, pot): a floor plus n wall boxes. r at the base, r2 at the rim."""
    r2 = r if r2 is None else r2; tilt = math.degrees(math.atan2(r2 - r, h)); L = math.hypot(r2 - r, h); rm = (r + r2) / 2
    ctx.col(parent, (r * 1.75, r * 1.75, t), (0, 0, z + t / 2))
    for i in range(n):
        a = 2 * math.pi * i / n
        ctx.col(parent, (t, 2 * rm * math.tan(math.pi / n) * 1.02, L), ((rm - t / 2) * math.cos(a), (rm - t / 2) * math.sin(a), z + h / 2), rot=(0, tilt, math.degrees(a)))

def label_wrap(name, r, h, mat, parent, at=(0, 0, 0), a0=-180, a1=180, n=48, lift=0.00025, r2=None):
    """Curved label on a cylinder/cone: unique 0-1 UV, u runs left to right as seen from the front (-Y), a0..a1 degrees around it (0 = front centre)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); r2 = r if r2 is None else r2; V = []
    for i in range(n + 1):
        a = RAD(a0 + (a1 - a0) * i / n - 90)
        V.append([bm.verts.new(((R + lift) * math.cos(a), (R + lift) * math.sin(a), z)) for R, z in ((r, 0), (r2, h))])
    for i in range(n):
        f = bm.faces.new((V[i][0], V[i + 1][0], V[i + 1][1], V[i][1]))
        for l, uv in zip(f.loops, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, mat, parent, at, uv="keep", angle=RAD(60))

def quad(name, w, h, mat, parent, at=(0, 0, 0), rot=(0, 0, 0)):
    """Flat unique-image quad facing -Y (labels, screens, stickers), UV 0-1, upright."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new(p) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))])
    for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, mat, parent, at, rot, smooth=False, uv="keep")

def scan(ctx, asset, mat, parent=None, tris=6000, size=None, pick=None, name=None):
    """Import a CC0 Poly Haven model from assets-src/polyhaven_models/<asset>, one joined mesh, origin bottom centre, decimated to `tris`.
    mat: a material from the pack JSON whose maps point at that model's textures with "size":[1,1]. size: longest side in metres. pick: substring of the object to keep."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{hl.ROOT}/assets-src/polyhaven_models/{asset}/{asset}.gltf")
    new = [o for o in bpy.data.objects if o not in before]; hl.update(); me = [o for o in new if o.type == "MESH" and (pick is None or pick in o.name)]
    bm = bmesh.new()
    for o in me: t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    for o in new: bpy.data.objects.remove(o)
    lay = bm.loops.layers.uv.active
    for l in list(bm.loops.layers.uv):
        if l.name != lay.name: bm.loops.layers.uv.remove(l); lay = bm.loops.layers.uv.active
    d = bpy.data.meshes.new(name or asset); bm.to_mesh(d); bm.free(); d.uv_layers[0].name = "UVMap"
    co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3); lo, hi = co.min(0), co.max(0)
    s = size / float((hi - lo).max()) if size else 1.0; d.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    d.materials.clear(); d.materials.append(ctx.mat(mat)); o = bpy.data.objects.new(name or asset, d); hl.link(o, parent)
    for p in d.polygons: p.material_index = 0
    n = sum(len(p.vertices) - 2 for p in d.polygons)
    if n > tris: m = o.modifiers.new("dec", "DECIMATE"); m.ratio = tris / n; hl.apply_mods(o)
    o.data.shade_smooth(); return o

def prop(ctx, obj, mass, mat, name, collider="hull", **kw):
    """Mark a loose physics object."""
    return ctx.hs(obj, {"prop": True, "mass": mass, "mat": mat, "collider": collider, "name": name, **kw})
