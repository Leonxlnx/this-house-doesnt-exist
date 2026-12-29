"""Shared helper of the small_tools modules (cook/lanes/D/small_tools.md): one picture atlas for everything, so one material and one draw call.

k = Kit(ctx, root, seed); every k.<shape>(cell, ...) makes a part, puts it on a cell of the atlas (or on a normal material: "@cardboard") and keeps it.
k.done(...) joins the parts, lets the thing lie or stand on its lowest point (0.5 mm above the origin) and writes the prop data.
Cells: assets-src/generated/d_small_tools/atlas.json, made by make.mjs there. Plain cells (plastics, metals, wood) take the metre UVs of hl and fold them into the cell; prints are used whole.
"""
import json, math, os, random, sys
import bmesh, bpy
import numpy as np
import hl
from mathutils import Matrix, Vector, noise as mnoise
_L = f"{hl.ROOT}/blender/assets/living"
if _L not in sys.path: sys.path.append(_L)
from living_common import noise, np_mesh, softbox          # noqa: E402  (arrays of points)

RAD = math.radians
GEN = f"{hl.ROOT}/assets-src/generated/d_small_tools"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data_st")
LIFT = 0.0005
# kg per litre, for the centre of mass
DENSE = {"steel": 7.8, "steel_brushed": 7.8, "steel_dark": 7.8, "chrome": 7.8, "brass": 8.4, "zinc": 7.1, "zinc_screw": 7.8, "phosphate": 7.8, "red_enamel": 7.8, "red_chipped": 7.8, "white_enamel": 7.8, "black_enamel": 7.8, "ash": 0.68, "pine_bare": 0.5, "red_wood": 0.68, "terracotta": 1.9, "terracotta_plain": 1.9, "sponge_yellow": 0.1, "sponge_blue": 0.1, "@cardboard": 0.2, "@liv_soil": 1.2}
_cells = {}

def cells(name="atlas"):
    if name not in _cells: _cells[name] = json.load(open(f"{GEN}/{name}.json", encoding="utf-8"))
    return _cells[name]

# ------------------------------------------------------------------ arrays in and out of a mesh
def get_uv(o):
    u = o.data.uv_layers["UVMap"].data; a = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", a); return a.reshape(-1, 2).astype(float)

def set_uv(o, a): o.data.uv_layers["UVMap"].data.foreach_set("uv", np.asarray(a, np.float32).ravel())

def get_co(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)

def set_co(o, P, angle=50):
    """New positions, then shading from scratch."""
    me = o.data; me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=RAD(angle)); hl.split_normals(me); return o

def bake(o):
    """Applies place and rotation to the mesh: every part lives in the frame of the thing."""
    o.data.transform(hl.world(o)); o.parent = None; o.matrix_basis = Matrix.Identity(4); return o

def to_cell(o, name, mode="fold", seed=0, turn=False, scale=1.0, ink=False):
    """fold: metre UVs mirrored into a plain cell; fit: the part once along the whole cell (wood, long things); cover: UVs 0-1 = the whole picture."""
    A = cells("ink" if ink else "atlas"); c = A["cells"][name]; S = A["size"]; uv = get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; uv = uv * scale; lo, hi = uv.min(0), uv.max(0); e = np.maximum(hi - lo, 1e-6)
        if mode == "fit":
            k = np.minimum(1.0, np.array([W, H]) / e); q = (uv - lo) * k; q += np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * k, 0); uv = q / [W, H]
        else:
            q = (uv / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
    uv = 0.003 + np.clip(uv, 0, 1) * 0.994
    set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1)); return o

def volume_of(o):
    """Signed volume and its centre."""
    me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); P = get_co(o)[t.reshape(-1, 3)]
    v = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6; V = v.sum(); return (abs(V), (P.sum(1) * v[:, None]).sum(0) / 4 / V) if abs(V) > 1e-12 else (1e-9, P.mean((0, 1)))

def lying(P, com):
    """Rotation that brings a thing from its modelled pose to the nearest stable one on a flat support."""
    bm = bmesh.new()
    for p in P[np.unique(np.round(P, 4), axis=0, return_index=True)[1]]: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False); bm.normal_update(); com = Vector(com); best = None; F = [(f.normal.copy(), [v.co.copy() for v in f.verts]) for f in bm.faces if f.calc_area() > 1e-9]; bm.free()
    for n, q in F:
        g = [t for m, t in F if m.dot(n) > 0.99995 and abs((t[0] - q[0]).dot(n)) < 2e-4]; p = com - n * (com - q[0]).dot(n)
        inside = any(all((t[(i + 1) % 3] - t[i]).cross(p - t[i]).dot(n) > -1e-9 for i in range(3)) for t in g)
        if inside and (best is None or n.z < best.z): best = n
    return best.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4() if best is not None else Matrix.Identity(4)

# ------------------------------------------------------------------ shapes that hl does not have
def loft(name, sections, caps=True, closed=False, angle=50):
    """Skin over closed cross sections, all with the same number of points: [(m,3), ...]. UV: around, along, in metres."""
    S = np.asarray(sections, float); n, m = S.shape[:2]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(p) for p in s] for s in S]
    ar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(S, -1, 1) - S, axis=2).mean(0))]); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(S, -1, 0) - S, axis=2).mean(1))])
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(m):
            q = (V[i][j], V[i][(j + 1) % m], V[k][(j + 1) % m], V[k][j])
            if len({tuple(round(x, 7) for x in v.co) for v in q}) < 3: continue
            f = bm.faces.new(q)
            for l, w in zip(f.loops, ((ar[j], al[i]), (ar[j + 1], al[i]), (ar[j + 1], al[i + 1]), (ar[j], al[i + 1]))): l[uv].uv = w
    if caps and not closed:
        for ring in (V[0][::-1], V[-1]):
            c = sum((v.co for v in ring), Vector()) / m
            if max((v.co - c).length for v in ring) < 1e-5: continue
            f = bm.faces.new(ring); a = (ring[1].co - ring[0].co).normalized(); f.normal_update(); b = f.normal.cross(a)
            for l in f.loops: d = l.vert.co - c; l[uv].uv = (d.dot(a), d.dot(b))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return hl.weighted(hl.mesh_obj(name, bm, None, uv="keep", angle=RAD(angle)))

def ring_xy(w, d, z, r=None, segs=4, cx=0.0, cy=0.0):
    """Rounded rectangle (r) or ellipse (r None, 8*segs points) at height z."""
    p = hl.rounded_rect(w, d, r, segs) if r is not None else hl.circle(w / 2, 4 * (segs + 1), d / 2); return [(x + cx, y + cy, z) for x, y in p]

def tray_mesh(name, sections, t=0.002, angle=50):
    """Open vessel: outer sections from the bottom to the rim, the inside follows at distance t. sections: [(w, d, z, r), ...]"""
    out = [ring_xy(w, d, z, r) for w, d, z, r in sections]; w, d, z, r = sections[-1]; ins = [ring_xy(w - 2 * t, d - 2 * t, z, max(r - t, 0.0008)) ] + [ring_xy(w - 2 * t, d - 2 * t, max(z, sections[0][2] + t), max(r - t, 0.0008)) for w, d, z, r in sections[-2::-1]]
    return loft(name, out + ins, angle=angle)

# ------------------------------------------------------------------ the kit
class Kit:
    def __init__(self, ctx, root, seed=0):
        self.ctx, self.root, self.seed, self.r, self.parts, self.weights, self.cols, self.fxs, self._n = ctx, root, seed, random.Random(seed * 7919 + 13), [], [], [], [], 0
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None):
        """Another loose thing inside the same asset."""
        return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        """Any finished object -> part of the thing. cell "@name" = a normal material with metre UVs, "!name" = black print (ink) with alpha."""
        bake(o); self._n += 1; o.data.materials.clear()
        if cell[0] == "@": o.data.materials.append(self.ctx.mat(cell[1:]))
        elif cell[0] == "!": o.data.materials.append(self.ctx.mat("dt_ink")); to_cell(o, cell[1:], "cover", ink=True)
        else: o.data.materials.append(self.ctx.mat("dt_atlas")); to_cell(o, cell, mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((DENSE.get(cell, 1.0) if dens is None else dens) * 1000); return o
    # -- shapes of hl
    def box(self, cell, size, at=(0, 0, 0), rot=(0, 0, 0), bev=0.0015, segs=2, origin="center", grain="long", **kw): return self.keep(hl.box("p", size, at, None, None, bev, segs, rot, origin, grain, seed=self._n + self.seed), cell, **kw)
    def cyl(self, cell, r, h, at=(0, 0, 0), rot=(0, 0, 0), axis="z", n=24, r2=None, bev=0.001, origin="bottom", **kw): return self.keep(hl.cyl("p", r, h, at, None, None, bev, n, rot, axis, r2, origin), cell, **kw)
    def lathe(self, cell, prof, at=(0, 0, 0), rot=(0, 0, 0), axis="z", n=32, smooth=0, **kw): return self.keep(hl.lathe("p", prof, at, None, None, n, rot, axis, smooth or 1, bool(smooth)), cell, **kw)
    def tube(self, cell, path, r, n=10, at=(0, 0, 0), fillet=0, smooth=0, closed=False, scale=None, **kw): return self.keep(hl.tube("p", hl.catmull(path, smooth, closed) if smooth else path, r, at, None, None, n, closed, fillet, scale), cell, **kw)
    def sweep(self, cell, path, prof, up=(0, 0, 1), smooth=0, closed=False, scale=None, twist=None, **kw): return self.keep(hl.sweep("p", hl.catmull(path, smooth, closed) if smooth else path, prof, up=up, closed=closed, scale=scale, twist=twist), cell, **kw)
    def extrude(self, cell, pts, depth, at=(0, 0, 0), rot=(0, 0, 0), plane="xy", bev=0.001, segs=2, holes=(), **kw): return self.keep(hl.extrude("p", pts, depth, at, None, None, bev, segs, rot, plane, holes), cell, **kw)
    def sphere(self, cell, r, at=(0, 0, 0), n=16, scale=(1, 1, 1), **kw): return self.keep(hl.sphere("p", r, at, None, None, n, scale), cell, **kw)
    def loft(self, cell, sections, caps=True, closed=False, angle=50, **kw): return self.keep(loft("p", sections, caps, closed, angle), cell, **kw)
    def soft(self, cell, size, at=(0, 0, 0), rot=(0, 0, 0), r=0.006, step=0.02, segs=2, deform=None, **kw): return self.keep(softbox("p", size, r, step, segs, deform, None, None, at, rot, seed=self.seed), cell, **kw)
    # -- pictures
    def picture(self, cell, w, h, at=(0, 0, 0), rot=(0, 0, 0), nx=1, ny=1, fn=None, t=0.0):
        """Flat print w x h, facing -Y, upright. fn(P)->P bends it (needs nx, ny). t > 0: a real sheet with a back."""
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); P = np.stack([(u.ravel() - 0.5) * w, np.zeros(u.size), (v.ravel() - 0.5) * h], 1); F, UV = [], []
        if fn: P = fn(P)
        for j in range(ny):
            for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a for a, b in q]); UV += [(a / nx, b / ny) for a, b in q]
        return self.keep(np_mesh("p", P, F, UV, None, None, at, rot), cell, "cover", dens=0.0)
    def wrap(self, cell, r, h, at=(0, 0, 0), a0=-180.0, a1=180.0, n=32, ny=1, fn=None):
        """Print round a standing cylinder: angle 0 looks to -Y, positive to +X, z from at up to at + h."""
        P, F, UV = [], [], []
        for j in range(ny + 1):
            for i in range(n + 1): a = RAD(a0 + (a1 - a0) * i / n); P.append((r * math.sin(a), -r * math.cos(a), h * j / ny))
        for j in range(ny):
            for i in range(n): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (n + 1) + a for a, b in q]); UV += [(a / n, b / ny) for a, b in q]
        P = np.array(P); P = fn(P) if fn else P
        return self.keep(np_mesh("p", P, F, UV, None, None, at), cell, "cover", dens=0.0)
    def text(self, cell, body, size, at, rot=(90, 0, 0), depth=0.0004):
        """Small print as flat letters: only the front, few corners."""
        o = hl.text("p", body, size, depth, at, None, None, rot); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < 0.9], context="FACES"); bmesh.ops.dissolve_limit(bm, angle_limit=RAD(24), use_dissolve_boundaries=False, verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); return self.keep(o, cell, dens=0)
    # -- changing parts
    def bend(self, fn, last=1, angle=50):
        for o in self.parts[-last:]: set_co(o, fn(get_co(o)), angle)
    def thin(self, keep=0.5, last=1):
        for o in self.parts[-last:]:
            if len(o.data.polygons) > 48: o.modifiers.new("thin", "DECIMATE").ratio = keep; hl.weighted(o)
    def turn(self, M, first=0):
        for o in self.parts[first:]: o.data.transform(M); o.data.update()
    def pose(self, M):
        """Everything so far, with colliders and empties, into another pose (hanging instead of lying)."""
        self.turn(M)
        for o in self.cols + self.fxs: o.matrix_basis = M @ o.matrix_basis
    def fx(self, name, data, at=(0, 0, 0), rot=(0, 0, 0)):
        """Empty that moves with the thing when it is laid down. Behaviours use its front (-Y)."""
        o = self.ctx.fx(name, data, at, self.root, rot); self.fxs.append(o); return o
    # -- colliders
    def col(self, size, at=(0, 0, 0), rot=(0, 0, 0), kind=None):
        o = self.ctx.col(self.root, size, at, rot); self.cols.append(o)
        if kind: self.ctx.hs(o, {"collider": kind})
        return o
    def col_of(self, *parts, n=40):
        """Hull collider round some parts (before done)."""
        P = np.concatenate([get_co(o) for o in parts]); bm = bmesh.new()
        if len(P) > n: k = np.arange(n) + 0.5; ph = np.arccos(1 - 2 * k / n); th = np.pi * (1 + 5 ** 0.5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); P = P[np.unique(np.argmax((P / np.maximum(np.ptp(P, axis=0), 1e-6)) @ D.T, axis=0))]
        vs = [bm.verts.new(p) for p in P]; bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); self._n += 1; o = hl.mesh_obj(f"col_h{self._n}_{self.root.name}", bm, None, self.root, smooth=False, uv=None); o.display_type = "WIRE"; o.hide_render = True; self.ctx.hs(o, {"collider": "hull"}); self.cols.append(o); return o
    def cup(self, r, h, t=0.004, n=8, z=0.0, floor=0.004):
        """Colliders of a round vessel: a floor and n walls."""
        self.col((r * 1.72, r * 1.72, floor), (0, 0, z + floor / 2)); w = 2 * r * math.tan(math.pi / n)
        for i in range(n): a = 2 * math.pi * i / n; self.col((t, w, h), ((r - t / 2) * math.cos(a), (r - t / 2) * math.sin(a), z + h / 2), (0, 0, math.degrees(a)))
    def tub(self, w, d, h, t=0.004, floor=0.004):
        """Colliders of an open box, origin in the middle of its underside."""
        self.col((w, d, floor), (0, 0, floor / 2))
        for s in (-1, 1): self.col((t, d, h), (s * (w - t) / 2, 0, h / 2)); self.col((w, t, h), (0, s * (d - t) / 2, h / 2))
    def sheet(self, o, cell, t=0.0016, mode="fold", **kw):
        """Thin cloth from a single surface: a front and a back, no rim. Never spikes in sharp folds."""
        P = get_co(o); me = o.data; F = [tuple(p.vertices) for p in me.polygons]; uv = get_uv(o); N = np.zeros_like(P)
        for f in F: a = np.cross(P[f[1]] - P[f[0]], P[f[-1]] - P[f[0]]); N[list(f)] += a
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; m = len(P); L = [i for f in F for i in f]; u2 = []; k = 0
        for f in F: u2 += list(uv[k:k + len(f)][::-1]); k += len(f)
        q = np_mesh("p", np.concatenate([P + N * t / 2, P - N * t / 2]), F + [tuple(i + m for i in f[::-1]) for f in F], np.concatenate([uv, np.array(u2)]), None, angle=100); hl.delete(o); return self.keep(q, cell, mode, dens=0.3, **kw)
    # -- the end
    def com(self):
        m, c = 0.0, np.zeros(3)
        for o, w in zip(self.parts, self.weights):
            if w > 0: v, p = volume_of(o); m += v * w; c += np.asarray(p) * v * w
        return c / max(m, 1e-12)
    def join(self, name=None, rest="drop", com=None):
        """rest: 'drop' = lowest point on the support, 'lie' = nearest stable pose, None = leave."""
        c = self.com() if com is None else np.array(com); M = Matrix.Identity(4)
        if rest == "lie": M = lying(np.concatenate([get_co(o) for o in self.parts]), c)
        if rest:
            z = min((np.array(M)[2, :3] @ get_co(o).T).min() for o in self.parts); M = Matrix.Translation((0, 0, LIFT - z)) @ M
            for o in self.parts: o.data.transform(M); o.data.update()
            for o in self.cols + self.fxs: o.matrix_basis = M @ o.matrix_basis
            c = np.array(M @ Vector(c)); self.ground()
        o = hl.join(self.parts, name or self.root.name + "_body"); o.parent = self.root; o.matrix_parent_inverse = Matrix.Identity(4); self.body, self.c = o, c; self.parts, self.weights = [o], [1000]; return o
    def ground(self):
        """The lowest upright box colliders end exactly at the lowest point of the thing, so nothing sinks in or floats when the physics starts."""
        low = [(min((o.matrix_basis @ v.co).z for v in o.data.vertices), o) for o in self.cols]
        if not low: return
        z0 = min(z for z, _o in low); d = z0 - LIFT
        if abs(d) < 0.0002 or abs(d) > 0.016: return
        for z, o in low:
            if z - z0 > 0.0015 or o.matrix_basis.to_3x3().col[2].z < 0.9999: continue
            m = min(v.co.z for v in o.data.vertices); top = max(v.co.z for v in o.data.vertices)
            if top - m - (-d) < 0.001: continue
            for v in o.data.vertices:
                if v.co.z - m < 1e-5: v.co.z -= d
            o.data.update()
    def done(self, mass, mat, name, collider=None, rest="drop", heavy=False, com=None, **more):
        """Loose thing. heavy=True writes the centre of mass (hammer head, half empty bottle)."""
        self.join(rest=rest, com=com); h = {"prop": True, "mass": mass, "mat": mat, "collider": collider or ("compound" if self.cols else "hull"), "name": name}
        if heavy or com is not None: h["com"] = [round(float(x), 4) for x in self.c]
        self.ctx.hs(self.root, {**h, **more}); return self.root
    def fixed(self, name=None, **more):
        """Mounted thing: no body, colliders only."""
        self.join(rest=None)
        if more: self.ctx.hs(self.root, {"name": name, **more})
        return self.root

def assembler(table):
    """build() of a module: kind picks the function, every function gets (kit, **params)."""
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build

# ------------------------------------------------------------------ Poly Haven scans, cloth
def scan(name, pick=None, tris=3000):
    """Mesh of assets-src/polyhaven_models/<name> with its own UVs, Z up, read straight from the file. pick(P)->bool per loose piece."""
    d = f"{hl.ROOT}/assets-src/polyhaven_models/{name}/"; g = json.load(open(d + name + ".gltf", encoding="utf-8")); b = open(d + g["buffers"][0]["uri"], "rb").read(); V, F, U, base = [], [], [], 0
    def acc(i): a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]; return np.frombuffer(b, t, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    for m in g["meshes"]:
        for p in m["primitives"]: P = acc(p["attributes"]["POSITION"]).astype(float); V.append(np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)); U.append(acc(p["attributes"]["TEXCOORD_0"]).astype(float)); F.append(acc(p["indices"]).reshape(-1, 3).astype(int) + base); base += len(P)
    V, U, F = np.concatenate(V), np.concatenate(U), np.concatenate(F); U = np.stack([U[:, 0], 1 - U[:, 1]], 1); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); vs = [bm.verts.new(p) for p in V]
    for t in F:
        try: f = bm.faces.new([vs[i] for i in t])
        except ValueError: continue
        for l, i in zip(f.loops, t): l[uv].uv = U[i]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    if pick:
        bm.verts.ensure_lookup_table(); seen, out = set(), []
        for v in bm.verts:
            if v in seen: continue
            st, isle = [v], []; seen.add(v)
            while st:
                a = st.pop(); isle.append(a)
                for e in a.link_edges:
                    b2 = e.other_vert(a)
                    if b2 not in seen: seen.add(b2); st.append(b2)
            out.append(isle)
        for isle in out:
            if not pick(np.array([v.co[:] for v in isle])): bmesh.ops.delete(bm, geom=isle, context="VERTS")
    o = hl.mesh_obj(name, bm, None, uv="keep", angle=RAD(70)); n = len(o.data.polygons)
    if n > tris: o.modifiers.new("dec", "DECIMATE").ratio = tris / n; hl.apply_mods(o); o.data.shade_smooth()
    return o

def cached(name, version, make):
    """make() -> object (simulated cloth). Runs once, later the shape comes from _data_st/<name>.npz."""
    f = os.path.join(DATA, name + ".npz"); d = np.load(f) if os.path.exists(f) else None
    if d is None or int(d["version"]) != version:
        o = make(); bake(o); me = o.data; lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        os.makedirs(DATA, exist_ok=True); np.savez_compressed(f, version=version, co=get_co(o).astype(np.float32), lt=lt, lv=lv, uv=get_uv(o).astype(np.float32)); hl.delete(o); d = np.load(f)
    e = np.cumsum(d["lt"]); return np_mesh(name, d["co"], [d["lv"][b - n:b] for n, b in zip(d["lt"], e)], d["uv"])
