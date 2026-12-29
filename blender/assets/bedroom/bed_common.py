"""Shared helpers of the packs bedroom and closet: cloth simulations with a disk cache, sheets of cloth from grids, inflated pillows.
Units metres, UVs in metres. Finished shapes are kept in blender/assets/bedroom/_data/<name>.npz (delete a file, or change `version`, to simulate again)."""
import bmesh, bpy, math, os, random, sys
import numpy as np
import hl
for _d in ("living", "bedroom", "closet"):
    _p = f"{hl.ROOT}/blender/assets/{_d}"
    if _p not in sys.path: sys.path.append(_p)
from living_common import creases, join_at, leg, noise, np_mesh, softbox, thin, welt, box_cushion, edge_loop, board_top, block  # noqa: F401 (used by the assets)
from mathutils import Matrix, Vector
RAD = math.radians
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")

def smooth01(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def cached(name, make, version=1):
    """make() -> dict of arrays. Runs once, then comes from disk."""
    f = os.path.join(DATA, name + ".npz")
    if os.path.exists(f):
        with np.load(f) as d:
            if int(d["version"]) == version: return {k: d[k] for k in d.files}
    import time; t = time.time(); r = make(); os.makedirs(DATA, exist_ok=True); tmp = f + ".tmp.npz"; np.savez_compressed(tmp, version=version, **{k: np.asarray(v, np.float32) if np.asarray(v).dtype.kind == "f" else np.asarray(v) for k, v in r.items()}); os.replace(tmp, f)
    print(f"  simulated {name} in {time.time() - t:.0f} s"); return {k: np.asarray(v) for k, v in r.items()}

_SIM = {}
def simdata(name):
    """Result of a cloth simulation in _sim/*.mjs (node): dict of arrays plus "meta". Read once per Blender run and file date."""
    f = os.path.join(DATA, name); t = os.path.getmtime(f + ".json")
    if _SIM.get(name, (0,))[0] != t:
        import json
        with open(f + ".json") as h: j = json.load(h)
        a = np.fromfile(f + ".f32", np.float32).astype(float); d = {k: a[v["at"]:v["at"] + int(np.prod(v["shape"]))].reshape(v["shape"]) for k, v in j["arrays"].items()}; d["meta"] = j; _SIM[name] = (t, d)
    return _SIM[name][1]

def bag_index(m, n):
    """Vertex numbers of the two layers of a bag whose rim is shared: vertices = front grid, then the inner part of the back grid."""
    front = np.arange((m + 1) * (n + 1)).reshape(m + 1, n + 1); back = front.copy(); back[1:-1, 1:-1] = front.size + np.arange((m - 1) * (n - 1)).reshape(m - 1, n - 1); return front, back

# ------------------------------------------------------------------ grids
def grid_faces(m, n, off=0, flip=False, keep=None):
    """Quads of a lattice with m rows and n columns of cells (vertex j * (n + 1) + i). keep(j, i) -> bool drops cells."""
    F = []
    for j in range(m):
        for i in range(n):
            if keep is not None and not keep[j, i]: continue
            a = off + j * (n + 1) + i; f = [a, a + 1, a + n + 2, a + n + 1]; F.append(f[::-1] if flip else f)
    return F

def grid_normals(P):
    """Vertex normals of a grid (m+1, n+1, 3), pointing along d(col) x d(row)."""
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(du, dv); return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)

def upsample(P, m, n):
    """Cubic resampling of a grid to m rows and n columns of cells."""
    def one(A, k):                                           # Catmull-Rom along axis 0
        q = np.linspace(0, A.shape[0] - 1, k + 1); i = np.minimum(q.astype(int), A.shape[0] - 2); t = (q - i).reshape(-1, *[1] * (A.ndim - 1)); g = lambda d: A[np.clip(i + d, 0, A.shape[0] - 1)]
        a, b, c, d = g(-1), g(0), g(1), g(2); return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
    return one(one(P, m).swapaxes(0, 1), n).swapaxes(0, 1)

def blur_grid(P, k=1):
    for _ in range(k):
        Q = P.copy(); Q[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; R = Q.copy(); R[:, 1:-1] = (Q[:, :-2] + 2 * Q[:, 1:-1] + Q[:, 2:]) / 4; P = R
    return P

def thread(name, pts, r, mat, n=3, every=0.20, gap=0.0007):
    """A seam or a cord in pieces of `every` metres with a hair of air between them: each piece is short and thin, so blender/scene/thin.py lets it read the light of the cloth it lies on instead of giving it a chart
    of its own, two texels wide (157 of them on one bed)."""
    P = np.asarray(pts, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); k = max(1, int(math.ceil(s[-1] / every))); O = []
    for i in range(k):
        a, b = s[-1] * i / k + (gap / 2 if i else 0), s[-1] * (i + 1) / k - (gap / 2 if i < k - 1 else 0); q = np.concatenate([[a], s[(s > a + 0.002) & (s < b - 0.002)], [b]]); O.append(hl.tube(name, [tuple(np.interp(v, s, P[:, c]) for c in range(3)) for v in q], r, mat=mat, n=n))
    return hl.join(O, name)

def coords(o, world=False):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); a = a.reshape(-1, 3).astype(float)
    if world: M = np.array(hl.world(o)); a = a @ M[:3, :3].T + M[:3, 3]
    return a

def set_coords(o, P): o.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); o.data.update()

def raw(name, V, F):
    """Plain mesh for a simulation."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); o = bpy.data.objects.new(name, me); hl.link(o); return o

# ------------------------------------------------------------------ simulation
def simulate(o, colliders=(), frames=50, quality=6, mass=0.3, tension=15, compression=None, shear=5, bending=0.5, damping=5, pressure=0, shrink=0, gap=0.006, self_gap=0.0, pins=None, gravity=1.0, friction=5, air=1.0, move=None, col_quality=3, pressure_group=None):
    """Cloth simulation of the object; its mesh gets the final shape. colliders: objects or (object, thickness). self_gap > 0: self collision.
    move: list of (object, frame, location) keys for moving colliders. pins: weight 0..1 per vertex (array). shrink < 0: the cloth is larger than drawn."""
    sc = bpy.context.scene; mods = []; sc.frame_start = 1; sc.frame_end = frames; sc.gravity = (0, 0, -9.81 * gravity)
    for ob, f, loc in move or ():
        ob.location = loc; ob.keyframe_insert("location", frame=f)
    sc.frame_set(1); hl.update()
    for c in colliders:
        c, t = c if isinstance(c, tuple) else (c, gap); mods.append((c, c.modifiers.new("col", "COLLISION"))); c.collision.thickness_outer = t; c.collision.thickness_inner = 0.02; c.collision.cloth_friction = friction; c.collision.use_culling = False
    m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = quality; s.mass = mass; s.air_damping = air
    s.tension_stiffness = tension; s.compression_stiffness = tension if compression is None else compression; s.shear_stiffness = shear; s.bending_stiffness = bending; s.tension_damping = s.compression_damping = s.shear_damping = damping; s.bending_damping = 0.5; s.shrink_min = shrink
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    if pins is not None:
        g = o.vertex_groups.new(name="pin")
        for i, w in enumerate(pins):
            if w > 0: g.add([i], float(w), "REPLACE")
        s.vertex_group_mass = "pin"
    c = m.collision_settings; c.use_collision = bool(mods); c.distance_min = gap; c.collision_quality = col_quality; c.use_self_collision = self_gap > 0; c.self_distance_min = max(self_gap, 0.001); c.self_friction = friction
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); P = np.empty(len(o.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float)
    o.modifiers.clear(); o.vertex_groups.clear(); set_coords(o, P)
    for ob, md in mods: ob.modifiers.remove(md)
    for ob, _, _ in move or (): ob.animation_data_clear()
    sc.frame_set(1); return P

def solid_box(name, lo, hi, bev=0.02, step=0.06):
    """Collider: a box with a fine enough lattice, given by its corners."""
    s = [b - a for a, b in zip(lo, hi)]; o = softbox(name, s, bev, step, 2); set_coords(o, coords(o) + [(a + b) / 2 for a, b in zip(lo, hi)]); return o

# ------------------------------------------------------------------ pillows
def pillow_mesh(w, d, n):
    """Two flat layers with a common rim, x across, y up, front towards +z. Returns V, F, number of columns and rows and the vertex numbers of the front and back grid."""
    m = max(8, round(n * d / w)); x, y = np.meshgrid(np.linspace(-w / 2, w / 2, n + 1), np.linspace(-d / 2, d / 2, m + 1)); rim = np.zeros(x.shape, bool); rim[0] = rim[-1] = True; rim[:, 0] = rim[:, -1] = True
    e = np.minimum(w / 2 - np.abs(x), d / 2 - np.abs(y)); z = 0.004 * np.clip(e / 0.03, 0, 1); front = np.arange(x.size).reshape(x.shape); back = front.copy(); back[~rim] = x.size + np.arange((~rim).sum())
    V = np.concatenate([np.stack([x, y, z], 2).reshape(-1, 3), np.stack([x, y, -z], 2)[~rim]]); F = []
    for j in range(m):
        for i in range(n):
            for g, s in ((front, 1), (back, -1)): F.append([g[j, i], g[j, i + 1], g[j + 1, i + 1], g[j + 1, i]][::s])
    return V, F, n, m, front, back

def pillow_surface(P, n, m, front, back, mat, back_mat=None, name="pillow", welt_r=0.0022, flange=0.0, seed=0, shift=(0, 0), w=None, d=None):
    """Finished mesh of a simulated pillow. UVs run in cloth metres. flange > 0: a flat double hem outside the seam (sham), slightly wavy."""
    F, UV, MI = [], [], []; w = w or np.linalg.norm(P[front[0, 1:]] - P[front[0, :-1]], axis=1).sum(); d = d or np.linalg.norm(P[front[1:, 0]] - P[front[:-1, 0]], axis=1).sum(); uv = lambda j, i: (i / n * w + shift[0], j / m * d + shift[1])
    for j in range(m):
        for i in range(n):
            c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            for q, (g, s) in enumerate(((front, 1), (back, -1))): F.append([g[a] for a in c[::s]]); UV += [(uv(*a)[0] + 0.43 * q, uv(*a)[1] + 0.29 * q) for a in c[::s]]; MI.append(q if back_mat else 0)
    mats = [mat, back_mat] if back_mat else mat; o = np_mesh(name, P, F, UV, mats, mat_index=MI if back_mat else None); parts = [o]
    ring = [(0, i) for i in range(n)] + [(j, n) for j in range(m)] + [(m, i) for i in range(n, 0, -1)] + [(j, 0) for j in range(m, 0, -1)]; R = np.array([P[front[a]] for a in ring])
    if flange:
        ci, cj = n / 2, m / 2; inner = np.array([(P[front[min(max(j, 1), m - 1), min(max(i, 1), n - 1)]] + P[back[min(max(j, 1), m - 1), min(max(i, 1), n - 1)]]) / 2 for j, i in ring]); out = R - inner; out = (np.roll(out, 1, 0) + out * 2 + np.roll(out, -1, 0)) / 4; out /= np.linalg.norm(out, axis=1, keepdims=True)
        nr = np.cross(np.roll(R, -1, 0) - np.roll(R, 1, 0), out); nr /= np.linalg.norm(nr, axis=1, keepdims=True); k = len(R); cor = np.array([1.38 if (j in (0, m) and i in (0, n)) else 1.0 for j, i in ring]); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(R, -1, 0) - R, axis=1))]); wav = noise(np.stack([acc[:-1], acc[:-1] * 0, acc[:-1] * 0 + seed], 1), 16, seed)[:, None]
        V, FF, U = [], [], []; t = 0.0011; steps = (0.0, 0.35, 0.7, 0.97, 1.0)
        for s in (1, -1):
            for f in steps: V.append(R + out * cor[:, None] * flange * f + nr * (wav * 0.010 * f ** 1.5 + s * t * (1 if f < 0.99 else 0)))
        V = np.concatenate(V); L = len(steps)
        for q, s in enumerate((1, -1)):
            for r in range(L - 1):
                for a in range(k):
                    b = (a + 1) % k; f = [(q * L + r) * k + a, (q * L + r + 1) * k + a, (q * L + r + 1) * k + b, (q * L + r) * k + b]; u = [(acc[a], steps[r] * flange), (acc[a], steps[r + 1] * flange), (acc[a + 1], steps[r + 1] * flange), (acc[a + 1], steps[r] * flange)]; FF.append(f[::-s]); U += u[::-s]
        fl = np_mesh(name + "_fl", V, FF, U, mat); 
        parts.append(fl); parts.append(hl.tube(name + "_st", [tuple(p) for p in R], 0.0016, mat=mat, n=5, closed=True))
    elif welt_r: parts.append(hl.tube(name + "_w", [tuple(p) for p in R], welt_r, mat=mat, n=6, closed=True))
    return hl.join(parts, name)


# ------------------------------------------------------------------ boards of bed_walnut
LANE = 0.24                                   # width of one of the three boards in the picture walnut_col: 0 and 1 flat sawn with cathedrals, 2 straight and darker

def recut_uv(V, corner, start, total, nrm, uv, use, seed=0, lanes=(0, 1, 1, 0, 2), v=None, turn=None):
    """Gives every board (faces that hang together) its own piece of the picture: the middle of its width on the middle of a lane, so no joint of the picture runs through it.
    V points, corner = vertex of every face corner, start/total/nrm per face, uv per corner, use = faces to change. v: V at the middle of the board, turn: laid the other way round. Returns uv."""
    up = np.arange(len(V))
    def find(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for s, k in zip(start, total):
        a = find(corner[s])
        for c in corner[s + 1:s + k]: up[find(c)] = a
    face_of = np.repeat(np.arange(len(start)), total); at = np.concatenate([np.arange(s, s + k) for s, k in zip(start, total)]); isl = np.array([find(corner[s]) for s in start]); axis = np.abs(np.round(nrm, 4)).argmax(1); side = axis * 2 + (nrm[np.arange(len(nrm)), axis] > 0); r = random.Random(seed * 7919 + 13); uv = uv.copy(); names = sorted(set(isl[use]), key=lambda i: tuple(np.round(V[i], 4)))
    for i in names:
        lane = r.choice(lanes); flip = r.random() < 0.5 if turn is None else turn; vm = r.uniform(0, 1.2) if v is None else v; mine = (isl[face_of] == i) & use[face_of]
        if flip: uv[at[mine]] *= -1
        big = at[mine]; mid = (uv[big, 1].min() + uv[big, 1].max()) / 2
        for q in sorted(set(side[(isl == i) & use])):
            c = at[mine & (side[face_of] == q)]; lo, hi = uv[c, 0].min(), uv[c, 0].max(); slack = max(0.0, (LANE - (hi - lo)) / 2 - 0.004); uv[c, 0] += (lane + 0.5) * LANE + r.uniform(-slack, slack) * (0.35 if lane < 2 else 1.0) - (lo + hi) / 2; uv[c, 1] += vm - mid
    return uv

def recut(o, seed=0, **k):
    """recut_uv for an object; only its faces of the material bed_walnut."""
    me = o.data; lay = getattr(me, "uv_layers", None)
    if not lay or not len(me.polygons): return o
    ok = [getattr(m, "name", "").split(".")[0] == "bed_walnut" for m in me.materials]
    if not any(ok): return o
    get = lambda src, name, n, t: (lambda a: (src.foreach_get(name, a), a)[1])(np.empty(n, t)); nl, nf = len(me.loops), len(me.polygons); P = me.polygons
    mi = get(P, "material_index", nf, np.int32); uv = get(lay.active.data, "uv", nl * 2, np.float32).reshape(-1, 2).astype(float); V = get(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3)
    uv = recut_uv(V, get(me.loops, "vertex_index", nl, np.int32), get(P, "loop_start", nf, np.int32), get(P, "loop_total", nf, np.int32), get(P, "normal", nf * 3, np.float32).reshape(-1, 3), uv, np.array(ok)[np.minimum(mi, len(ok) - 1)], seed, **k)
    lay.active.data.foreach_set("uv", uv.astype(np.float32).ravel()); me.update(); return o

def rounded(pts, r, segs=3):
    """Closed 2D outline with its corners rounded. r: one radius or one per corner."""
    out = []; n = len(pts)
    for i, p in enumerate(pts):
        q = r[i] if isinstance(r, (list, tuple)) else r; p = np.array(p, float); a, b = np.array(pts[i - 1], float) - p, np.array(pts[(i + 1) % n], float) - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; ang = math.acos(max(-1, min(1, float(a @ b)))); d = min(q / max(math.tan(ang / 2), 1e-6), la * 0.49, lb * 0.49) if q > 0 else 0
        if d < 1e-6 or ang > 3.05: out.append(tuple(p)); continue
        for k in range(segs + 1): t = k / segs; out.append(tuple((p + a * d) * (1 - t) ** 2 + p * 2 * t * (1 - t) + (p + b * d) * t * t))
    return out
