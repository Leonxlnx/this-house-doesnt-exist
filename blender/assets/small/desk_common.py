"""Shared helpers of the desk things (key small_desk). One material "dsk_atlas" carries nearly everything: prints are cells of one picture, plain parts are swatches in it.

  lay(o, "sheet_1")            the picture on the faces that look along an axis (raised keys take their label from the same picture)
  wrap(o, "glue", "z")         the picture around a round thing
  paint(ctx, o, "p_black")     a plain surface (names in _gen_desk_art.mjs, list SW)
  slab(...)                    everything flat: paper, cards, envelopes, magazines. Two printed sides and a rim, bent by a function
  bend(...)                    the curve of paper: folds and rolls that keep its length
Units metres, x right, y up the page, z out of the table. Underside at z = 0."""
import bmesh, bpy, json, math, os, random
import numpy as np
import hl
from mathutils import Matrix, Vector

RAD = math.radians
ATLAS = json.load(open(f"{hl.ROOT}/assets-src/generated/d_small_desk/atlas.json", encoding="utf-8")); PX = 1 / 4096
MAT = "dsk_atlas"

# ------------------------------------------------------------------ places in the atlas
def cell(name, u, v, inset=1.0):
    """u, v 0..1 (v up) inside a cell -> atlas UV. Works on arrays."""
    c = ATLAS[name]; i = inset * PX; u = np.clip(u, 0, 1); v = np.clip(v, 0, 1)
    return c["x"] + i + u * (c["w"] - 2 * i), 1 - c["y"] - c["h"] + i + v * (c["h"] - 2 * i)

def size_of(name): return [q / 1000 for q in ATLAS[name]["mm"]]

def _arrays(me):
    nl, nf = len(me.loops), len(me.polygons); lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lt = np.empty(nf, np.int32); me.polygons.foreach_get("loop_total", lt); n = np.empty(nf * 3, np.float32); me.polygons.foreach_get("normal", n); fl = np.repeat(np.arange(nf), lt)
    return co[lv], n.reshape(-1, 3), fl

def _uv(me): return me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
def _get(me): l = _uv(me); a = np.empty(len(me.loops) * 2, np.float32); l.data.foreach_get("uv", a); return a.reshape(-1, 2)
def _set(me, uv): _uv(me).data.foreach_set("uv", np.asarray(uv, np.float32).ravel())

def use(ctx, o, mat=MAT):
    o.data.materials.clear(); o.data.materials.append(ctx.mat(mat)); return o

def paint(ctx, o, name, mask=None, seed=0):
    """A plain surface. Long things stretch the patch, so no repeat ever shows. mask: only these loops (array of bool)."""
    me = o.data; p, n, fl = _arrays(me); d = np.argmax(np.abs(n), axis=1)[fl]; a = np.where(d == 0, 1, 0); b = np.where(d == 2, 1, 2); k = np.arange(len(p)); q = np.stack([p[k, a], p[k, b]], 1)
    side, r = 0.032, random.Random(seed + hl.stable(o.name)); lo = q.min(0); ext = np.maximum(q.max(0) - lo, 1e-6); s = np.minimum(1.0, 0.94 * side / ext); free = 1 - s * ext / side
    u, v = cell(name, (q[:, 0] - lo[0]) * s[0] / side + free[0] * r.uniform(0.05, 0.95), (q[:, 1] - lo[1]) * s[1] / side + free[1] * r.uniform(0.05, 0.95)); uv = _get(me) if mask is not None else np.zeros((len(p), 2))
    if mask is None: uv = np.stack([u, v], 1)
    else: uv[mask, 0] = u[mask]; uv[mask, 1] = v[mask]
    _set(me, uv); return use(ctx, o)

def facing(o, axis, dot=0.5):
    """Loops of the faces that look along axis ('z', '-y', ...)."""
    _, n, fl = _arrays(o.data); a = np.array(hl.AX[axis]); return ((n @ a) > dot)[fl]

def lay(ctx, o, name, axis="z", rect=None, rest=None, dot=0.5, turn=0):
    """The picture flat on the faces that look along `axis`; rect = (x0, y0, x1, y1) of the picture in the plane, default = the outline of those faces.
    rest: swatch for all other faces. turn: quarter turns of the picture."""
    if rest: paint(ctx, o, rest)
    me = o.data; p, n, fl = _arrays(me); m = facing(o, axis, dot); s, k = (-1 if axis[0] == "-" else 1), axis[-1]
    a, b = {"x": (p[:, 1] * s, p[:, 2]), "y": (-p[:, 0] * s, p[:, 2]), "z": (p[:, 0] * s, p[:, 1])}[k]
    x0, y0, x1, y1 = rect or (a[m].min(), b[m].min(), a[m].max(), b[m].max()); u, v = (a - x0) / (x1 - x0), (b - y0) / (y1 - y0)
    for _ in range(turn % 4): u, v = v, 1 - u
    U, V = cell(name, u, v); uv = _get(me); uv[m, 0] = U[m]; uv[m, 1] = V[m]; _set(me, uv); return use(ctx, o)

def wrap(ctx, o, name, axis="z", lo=None, hi=None, rest=None, start=0.0, turns=1.0, along=False, dot=0.6):
    """The picture around the axis. along=True: the picture's width runs along the axis (pens), otherwise around it (labels). start: where the picture begins, 0..1 of a turn."""
    if rest: paint(ctx, o, rest)
    me = o.data; p, n, fl = _arrays(me); k = "xyz".index(axis); a, b = [(1, 2), (2, 0), (0, 1)][k]; h = p[:, k]; m = (np.abs(n[:, k]) < dot)[fl]; ang = np.arctan2(p[:, b], p[:, a]) / (2 * math.pi)
    first = np.zeros(fl.max() + 1); first[fl[::-1]] = ang[::-1]; ang = ang - np.round(ang - first[fl]); mean = np.bincount(fl, ang) / np.maximum(np.bincount(fl), 1); t = (ang - start - np.floor(mean - start)[fl]) * turns
    lo = h[m].min() if lo is None else lo; hi = h[m].max() if hi is None else hi; z = (h - lo) / (hi - lo); m &= (np.bincount(fl, z) / np.bincount(fl))[fl] > -0.001; m &= (np.bincount(fl, z) / np.bincount(fl))[fl] < 1.001
    U, V = cell(name, z if along else t, 1 - t if along else z); uv = _get(me); uv[m, 0] = U[m]; uv[m, 1] = V[m]; _set(me, uv); return use(ctx, o)

# ------------------------------------------------------------------ meshes
def np_mesh(name, verts, faces, uvs, mat=None, parent=None, angle=40):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if mat is not None: me.materials.append(mat)
    me.shade_smooth(); me.set_sharp_from_angle(angle=RAD(angle)); me.update(); o = bpy.data.objects.new(name, me); hl.link(o, parent); hl.split_normals(me); return o

def _axis(L, n, r):
    f = L / 2 - r; core = np.linspace(-f, f, n + 1)
    if r <= 0: return core
    e = r * np.array([1.0, 0.72, 0.38]); return np.concatenate([-f - e, core, f + e[::-1]])

def slab(ctx, name, w, h, top, bottom="paper", edge="paper", t=0.00022, fn=None, th=None, nx=8, ny=8, r=0.0, crop=(0, 0, 1, 1), bcrop=(0, 0, 1, 1), parent=None, angle=35, lines=False, mat=MAT):
    """A bent flat thing. Its lower side is the sheet x, y (metres, centred) moved by fn(X, Y) -> (x, y, z); thickness t or th(X, Y). r: corner radius.
    top, bottom: picture cells (the lower one reads right when the thing is turned over sideways). crop: part of the picture (u0, v0, u1, v1). lines: the rim shows leaves of paper."""
    ax, ay = _axis(w, nx, r), _axis(h, ny, r); X, Y = np.meshgrid(ax, ay); X0, Y0 = X.copy(), Y.copy()
    if r > 0:
        dx, dy = np.abs(X) - (w / 2 - r), np.abs(Y) - (h / 2 - r); c = (dx > 0) & (dy > 0); d = np.hypot(dx, dy); m = np.maximum(dx, dy); X = np.where(c, np.sign(X) * (w / 2 - r + dx / np.maximum(d, 1e-9) * m), X); Y = np.where(c, np.sign(Y) * (h / 2 - r + dy / np.maximum(d, 1e-9) * m), Y)
    f = fn or (lambda x, y: (x, y, np.zeros_like(x))); e = 2e-5; P = np.stack(f(X, Y), -1); du = np.stack(f(X + e, Y), -1) - np.stack(f(X - e, Y), -1); dv = np.stack(f(X, Y + e), -1) - np.stack(f(X, Y - e), -1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    T = np.broadcast_to(np.asarray(th(X, Y) if th else t, float), X.shape)[..., None]; J, I = X.shape; A = P + N * T; V = np.concatenate([A.reshape(-1, 3), P.reshape(-1, 3)]); u, v = X / w + 0.5, Y / h + 0.5; F, UV = [], []
    tu, tv = cell(top, crop[0] + u * (crop[2] - crop[0]), crop[1] + v * (crop[3] - crop[1])); bu, bv = cell(bottom, bcrop[0] + (1 - u) * (bcrop[2] - bcrop[0]), bcrop[1] + v * (bcrop[3] - bcrop[1]))
    for j in range(J - 1):
        for i in range(I - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * I + b for a, b in q]); UV += [(tu[a, b], tv[a, b]) for a, b in q]; q = q[::-1]; F.append([J * I + a * I + b for a, b in q]); UV += [(bu[a, b], bv[a, b]) for a, b in q]
    ring = [(0, i) for i in range(I - 1)] + [(j, I - 1) for j in range(J - 1)] + [(J - 1, i) for i in range(I - 1, 0, -1)] + [(j, 0) for j in range(J - 1, 0, -1)]; n = len(ring); s = np.cumsum([0] + [math.dist(P[ring[k]], P[ring[(k + 1) % n]]) for k in range(n)])
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]; F.append([J * I + a[0] * I + a[1], J * I + b[0] * I + b[1], b[0] * I + b[1], a[0] * I + a[1]]); q0, q1 = (s[k] / s[-1], s[k + 1] / s[-1]); UV += [cell(edge, q0, 0.02), cell(edge, q1, 0.02), cell(edge, q1, 0.98 if lines else 0.06), cell(edge, q0, 0.98 if lines else 0.06)]
    return np_mesh(name, V, F, UV, ctx.mat(mat), parent, angle)

def rest(o, z=0.0):
    """Lowest point to z (keeps x and y)."""
    lo = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, z - lo))); return o

def bend(folds=(), roll=None, L=0.4, anchor=0.0, n=900):
    """Curve of a strip that keeps its length. folds: [(s, degrees, radius)] turns the direction around s. roll(s) -> curvature 1/m. Returns f(s) -> (along, up); at `anchor` it is flat."""
    s = np.linspace(-L / 2, L / 2, n); th = np.zeros(n)
    for a, deg, r in folds: x = np.clip((s - a) / max(r, 1e-5) * 0.5 + 0.5, 0, 1); th += RAD(deg) * x * x * (3 - 2 * x)
    if roll is not None: k = roll(s); th += np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(s))])
    th -= np.interp(anchor, s, th); c, q = np.cos(th), np.sin(th); d = np.diff(s); a = np.concatenate([[0], np.cumsum((c[1:] + c[:-1]) / 2 * d)]); z = np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2 * d)]); a -= np.interp(anchor, s, a) - anchor; z -= np.interp(anchor, s, z)
    def f(x):
        x = np.asarray(x, float); o = np.clip(x, -L / 2, L / 2); return np.interp(o, s, a) + (x - o), np.interp(o, s, z)
    return f

def _hash(i, j, s):
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF * 2 - 1

def noise2(x, y, f=10.0, seed=0):
    """Smooth noise -1..1 on arrays, f in 1/m."""
    x, y = np.asarray(x, float) * f + 91.7, np.asarray(y, float) * f + 53.1; i, j = np.floor(x), np.floor(y); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i, j = i.astype(np.int64), j.astype(np.int64)
    return (_hash(i, j, seed) * (1 - a) + _hash(i + 1, j, seed) * a) * (1 - b) + (_hash(i, j + 1, seed) * (1 - a) + _hash(i + 1, j + 1, seed) * a) * b

def limp(seed, amp=0.0006, f=14.0):
    """The small unevenness of paper that was handled."""
    return lambda x, y: amp * (1 + noise2(x, y, f, seed))

def dogear(x, y, z, cx, cy, size, lift):
    """Lifts one corner: cx, cy = the corner, size = how far the bend reaches in."""
    d = np.clip((size - ((cx - x) * np.sign(cx) + (cy - y) * np.sign(cy))) / size, 0, 1); return z + lift * d ** 1.7

# ------------------------------------------------------------------ parts, props, sets
def join(parts, name, root=None, at=(0, 0, 0), rot=(0, 0, 0), pivot=(0, 0, 0)):
    """Parts into one mesh whose origin is `pivot` (coordinates of the parts), then placed below root."""
    o = hl.join(parts, name) if len(parts) > 1 else parts[0]; o.name = name; hl.update(); o.data.transform(Matrix.Translation(-Vector(pivot)) @ hl.world(o)); o.data.update()
    o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4); o.location = at; o.rotation_euler = [RAD(a) for a in rot]; return o

def move(o, at=(0, 0, 0), rot=(0, 0, 0)):
    """Moves the geometry itself."""
    hl.update(); m = Matrix.Translation(at) @ (Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X")) @ hl.world(o); o.data.transform(m); o.matrix_basis = Matrix.Identity(4); o.data.update(); return o

def prop(ctx, root, mass, mat, name, collider="compound", **more):
    ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "collider": collider, "name": name, **more}); return root

PAPER = ["use_paper", "use_target"]                                                   # crumple it, write on it, cut it: app/src/behaviors/use_*.js

def reading(dist=0.38, tilt=62, up=-0.10, right=0.03, turn=0):
    """How a page is held: tilted towards the eye, upright whichever way it lay. For prop(**reading(0.36)). turn = 180: its picture side lies down."""
    return {"grip": {"rot": [-tilt, 180, 0] if turn else [tilt, 0, 0], "dist": dist, "right": right, "up": up, "upright": True}}

def child(ctx, root, name, at=(0, 0, 0), rot=(0, 0, 0)):
    """Root of one loose thing inside a set."""
    return hl.empty(name, at, root, rot)

def thin(o, keep):
    if keep < 1 and len(o.data.polygons) > 48: o.modifiers.new("thin", "DECIMATE").ratio = keep; hl.weighted(o)
    return o

def cable(ctx, name, pts, r=0.0016, sw="cord_white", n=8, steps=6, parent=None, floor=False):
    """Round cable through the points, sagging naturally between them is up to the points."""
    p = hl.catmull(pts, steps); p = [(x, y, max(z, r + 0.0001)) for x, y, z in p] if floor else p; o = hl.tube(name, p, r, n=n); paint(ctx, o, sw); o.parent = parent; return o

def pick(seq, n): return seq[int(n) % len(seq)]

def tile(ctx, o, name, axis="z", nu=6, lo=0.0, step=0.04, dot=0.6):
    """Repeats a picture (mirrored at every border) around the axis: nu pictures per turn, one per `step` metres along it. The mesh needs edges at the borders."""
    me = o.data; p, n, fl = _arrays(me); k = "xyz".index(axis); a, b = [(1, 2), (2, 0), (0, 1)][k]; m = (np.abs(n[:, k]) < dot)[fl]; ang = np.arctan2(p[:, b], p[:, a]) / (2 * math.pi); first = np.zeros(fl.max() + 1); first[fl[::-1]] = ang[::-1]; ang = ang - np.round(ang - first[fl])
    tri = lambda x: 1 - np.abs(np.mod(x, 2.0) - 1); U, V = cell(name, tri(ang * nu), tri((p[:, k] - lo) / step)); uv = _get(me); uv[m, 0] = U[m]; uv[m, 1] = V[m]; _set(me, uv); return use(ctx, o)
