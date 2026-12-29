"""Shared helpers of the small_home things (cook/lanes/D/small_home.md). Units metres, everything rests at z = GAP.

Kit(ctx, seed) paints parts with the one picture sheet shm_print: k.c(o, "red") = a plain colour, k.pic(...) = a picture laid flat on faces,
k.wrap(...) = a label around a bottle, k.scrap(...) = leather, felt, mesh cut out of a patch. Cloth keeps UVs in metres and uses its own material.
Cloth shapes come from garment_small_home_common."""
import math, os, random, sys
import bpy, bmesh
import numpy as np
import hl
from mathutils import Matrix, Vector
_l = f"{hl.ROOT}/blender/assets/living"
if _l not in sys.path: sys.path.append(_l)
from living_common import creases, join_at, noise, np_mesh, softbox, thin  # noqa: E402,F401
from atlas_small_home_common import R as RECT  # noqa: E402

RAD, GAP = math.radians, 0.0005
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")

# ------------------------------------------------------------------ arrays of a mesh
def coords(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)

def set_coords(o, co, normals=True):
    o.data.vertices.foreach_set("co", np.asarray(co, np.float32).ravel()); o.data.update()
    if normals: hl.split_normals(o.data)
    return o

def bend(o, fn, normals=True):
    """fn(points (n, 3)) -> points."""
    return set_coords(o, fn(coords(o)), normals)

def bake(o):
    """Location and rotation go into the mesh."""
    hl.update(); M = hl.world(o); o.data.transform(M); o.data.update(); o.parent = None; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4); return o

def pose(o, rot=(0, 0, 0), at=(0, 0, None), scale=None):
    """Turns the mesh (degrees, x then y then z) and sets it down: with at z None the lowest point comes to GAP."""
    bake(o); M = Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X")
    if scale: M = M @ Matrix.Scale(scale, 4)
    o.data.transform(M); z = GAP - coords(o)[:, 2].min() if at[2] is None else at[2]; o.data.transform(Matrix.Translation((at[0], at[1], z))); o.data.update(); return o

def rest(o, com=None):
    """Lets a stiff thing find its lie: it is turned until the line (then the plane) it stands on runs below its centre of mass. Without it a brush or a cap hovers on one point. com = its centre of mass, else the middle of its skin."""
    bake(o); c = coords(o); lv, lf, lt, n = loops(o); a = np.array([p.area for p in o.data.polygons]); m = np.array(com, float) if com is not None else (np.stack([np.bincount(lf, c[lv, i]) for i in range(3)], 1) / lt[:, None] * a[:, None]).sum(0) / a.sum(); R = np.eye(3)
    for _ in range(40):
        big = 0
        for ax in (1, 0):
            h = []
            for x, z in sorted(zip(c[:, ax].tolist(), c[:, 2].tolist())):                                   # lower hull seen from the side
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (z - h[-2][1]) - (h[-1][1] - h[-2][1]) * (x - h[-2][0]) <= 0: h.pop()
                h.append((x, z))
            s = next(((p, q) for p, q in zip(h, h[1:]) if p[0] <= m[ax] <= q[0] and q[0] - p[0] > 1e-6), None)
            if s is None: continue
            t = math.atan2(s[1][1] - s[0][1], s[1][0] - s[0][0]); t = max(-0.5, min(0.5, t)); big = max(big, abs(t)); M = np.array(Matrix.Rotation(-t if ax == 1 else t, 3, "X" if ax == 1 else "Y")); c, m, R = c @ M.T, M @ m, M @ R
        if big < 2e-4: break
    o.data.transform(Matrix(R.tolist()).to_4x4()); o.data.transform(Matrix.Translation((0, 0, GAP - coords(o)[:, 2].min()))); o.data.update(); return o

def press(o, d):
    """Soft things lie flat: their lowest d metres are pressed together by the weight above."""
    c = coords(o); s = d * 0.3; c[:, 2] = s * np.logaddexp(0, (c[:, 2] - c[:, 2].min() - d) / s); c[:, 2] += GAP - c[:, 2].min(); return set_coords(o, c)

def aim(o, d):
    """Open skins (a dial, soil, the inside of a bell): Blender guesses their front, here it looks along d."""
    lv, lf, lt, n = loops(o); a = np.array([p.area for p in o.data.polygons])
    if (n @ np.array(d, float)) @ a < 0: o.data.flip_normals(); o.data.update(); hl.split_normals(o.data)
    return o

def center(o):
    c = coords(o); m = (c.max(0) + c.min(0)) / 2; o.data.transform(Matrix.Translation((-m[0], -m[1], 0))); o.data.update(); return o

def loops(o):
    me = o.data; lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
    n = np.empty(len(lt) * 3, np.float32); me.polygons.foreach_get("normal", n); return lv, np.repeat(np.arange(len(lt)), lt), lt, n.reshape(-1, 3).astype(float)

def uv_get(o):
    l = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap"); a = np.zeros(len(o.data.loops) * 2, np.float32); l.data.foreach_get("uv", a); return a.reshape(-1, 2).astype(float)

def uv_set(o, uv):
    l = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel()); return o

LOOK = {"z": (0, 1, 1, 1), "-z": (0, 1, -1, 1), "-y": (0, 2, 1, 1), "y": (0, 2, -1, 1), "x": (1, 2, 1, 1), "-x": (1, 2, -1, 1)}       # axis a, axis b, sign a, sign b
DIR = {"x": (1, 0, 0), "-x": (-1, 0, 0), "y": (0, 1, 0), "-y": (0, -1, 0), "z": (0, 0, 1), "-z": (0, 0, -1)}

class Kit:
    def __init__(self, ctx, seed=0):
        self.ctx, self.seed, self.r, self.sheet = ctx, seed, random.Random(seed * 7919 + 13), ctx.mat("shm_print")
    def m(self, name): return self.ctx.mat(name)
    def _sheet(self, o):
        if len(o.data.materials) != 1 or o.data.materials[0] != self.sheet: o.data.materials.clear(); o.data.materials.append(self.sheet)
        return o
    def slot(self, o):
        """Index of the sheet among the materials of a part that also has a cloth material."""
        if self.sheet.name not in [m.name for m in o.data.materials]: o.data.materials.append(self.sheet)
        return [m.name for m in o.data.materials].index(self.sheet.name)
    def _faces(self, o, faces):
        lv, lf, lt, n = loops(o); co = coords(o); fc = np.stack([np.bincount(lf, co[lv, i]) for i in range(3)], 1) / lt[:, None]; on = np.ones(len(lt), bool) if faces is None else np.asarray(faces(n, fc), bool); return lv, lf, n, co, fc, on
    def c(self, o, name, faces=None):
        """A plain colour. faces(normals, centres) -> bool picks some faces."""
        self._sheet(o); lv, lf, n, co, fc, on = self._faces(o, faces); u0, v0, u1, v1 = RECT["c_" + name]; p = np.stack([co[:, 0] + 0.37 * co[:, 2], co[:, 1] + 0.61 * co[:, 2]], 1); s = max(np.ptp(p, axis=0).max(), 1e-6); q = (p - p.min(0)) / s * 0.62 + [self.r.uniform(0.17, 0.21), self.r.uniform(0.17, 0.21)]
        uv = uv_get(o); w = on[lf]; uv[w] = np.array([u0, v0]) + q[lv][w] * [u1 - u0, v1 - v0]; return uv_set(o, uv)
    def pic(self, o, name, look="-y", rect=None, faces=None, sub=(0, 0, 1, 1), turn=0, limit=0.5):
        """Lays a picture on the faces that look along `look` (within 60 degrees), or on faces(normals, centres). rect = (a0, a1, b0, b1) metres that the picture covers, default = the extent of those faces. turn = quarter turns."""
        self._sheet(o); a, b, sa, sb = LOOK[look]; d = np.array(DIR[look], float); lv, lf, n, co, fc, on = self._faces(o, faces or (lambda n, c: n @ d > limit)); w = on[lf]
        if not w.any(): return o
        A, B = co[lv][w][:, a] * sa, co[lv][w][:, b] * sb
        if rect is None: rect = (A.min(), A.max(), B.min(), B.max())
        elif sa < 0: rect = (-rect[1], -rect[0], rect[2], rect[3])
        u, v = (A - rect[0]) / max(rect[1] - rect[0], 1e-9), (B - rect[2]) / max(rect[3] - rect[2], 1e-9)
        for _ in range(turn % 4): u, v = v, 1 - u
        u0, v0, u1, v1 = RECT[name]; u, v = sub[0] + np.clip(u, 0, 1) * (sub[2] - sub[0]), sub[1] + np.clip(v, 0, 1) * (sub[3] - sub[1])
        uv = uv_get(o); uv[w] = np.stack([u0 + u * (u1 - u0), v0 + v * (v1 - v0)], 1); return uv_set(o, uv)
    def wrap(self, o, name, z0, z1, arc=360, mid=0, faces=None, sub=(0, 0, 1, 1)):
        """A label around the z axis, its middle looks to -Y (mid = degrees to the right). arc = how far it goes round."""
        self._sheet(o); lv, lf, n, co, fc, on = self._faces(o, faces); w = on[lf]; ang = np.degrees(np.arctan2(co[:, 0], -co[:, 1]))[lv] - mid; fa = np.degrees(np.arctan2(fc[:, 0], -fc[:, 1]))[lf] - mid
        fa = (fa + 180) % 360 - 180; ang = fa + (ang - fa + 180) % 360 - 180; u, v = ang / arc + 0.5, (co[lv][:, 2] - z0) / (z1 - z0); u0, v0, u1, v1 = RECT[name]; u, v = sub[0] + np.clip(u, 0, 1) * (sub[2] - sub[0]), sub[1] + np.clip(v, 0, 1) * (sub[3] - sub[1])
        uv = uv_get(o); uv[w] = np.stack([u0 + u * (u1 - u0), v0 + v * (v1 - v0)], 1)[w]; return uv_set(o, uv)
    def scrap(self, o, name, size=0.05, faces=None, keep=False):
        """Surface patch (leather, felt, mesh ...): the picture covers `size` metres. keep = the UVs of the part are metres already, else the part is projected from its sides."""
        self._sheet(o); lv, lf, n, co, fc, on = self._faces(o, faces); w = on[lf]
        if keep: p = uv_get(o)
        else:
            d = np.abs(n).argmax(1); a, b = np.array([1, 0, 0])[d], np.array([2, 2, 1])[d]; s = np.sign(n[np.arange(len(n)), d]) * np.array([1, -1, 1])[d]; p = np.stack([co[lv, a[lf]] * s[lf], co[lv, b[lf]]], 1)
        cnt = np.bincount(lf); c = np.stack([np.bincount(lf, p[:, i]) for i in (0, 1)], 1) / cnt[:, None]; t = np.floor(c / size); q = p / size - t[lf]; far = np.abs(q - 0.5).max(1); over = np.maximum(np.maximum.reduceat(far, np.concatenate(([0], np.cumsum(cnt)[:-1])))[lf] - 0.5, 0)
        m = min(0.35, over[w].max() if w.any() else 0); q = 0.5 + (q - 0.5) * (0.49 / (0.5 + m)); u0, v0, u1, v1 = RECT[name]; uv = uv_get(o); uv[w] = (np.array([u0, v0]) + np.clip(q, 0.004, 0.996) * [u1 - u0, v1 - v0])[w]; return uv_set(o, uv)
    # ---- props
    def prop(self, root, mass, mat, name, collider="hull", **more):
        self.settle(root); self.ctx.hs(root, {"prop": True, "mass": round(mass, 5), "mat": mat, "collider": collider, "name": name, **more}); return root
    def settle(self, root):
        """What stands on z = 0 ends exactly GAP above it (things that hang from their origin are left alone)."""
        hl.update(); inv = hl.world(root).inverted(); z = [min((inv @ hl.world(o) @ Vector(c)).z for c in o.bound_box) for o in hl.walk(root) if o.type == "MESH" and not o.name.startswith("col_")]; d = GAP - min(z, default=GAP)
        if 2e-5 < abs(d) < 0.003:
            for o in root.children: o.location.z += d
        if abs(d) < 0.003:                                          # the lowest boxes reach down to the support too, else the thing sinks in by the difference when it is touched
            hl.update(); b = [(min((inv @ hl.world(o) @ Vector(c)).z for c in o.bound_box), o) for o in root.children if o.name.startswith("col_")]; low = min((q[0] for q in b), default=GAP)
            for q, o in b:
                if abs(low - GAP) > 5e-5 and q < low + 0.0015: o.location.z -= low - GAP
    def child(self, root, parts, name, mass, mat, at=(0, 0, 0), rot=(0, 0, 0), label=None, collider="hull", **more):
        """A piece that can be picked up on its own: parts are joined below a new empty."""
        e = hl.empty(name, at, root, rot); join_at(parts if isinstance(parts, list) else [parts], name + "_body", e); self.prop(e, mass, mat, label or name, collider, **more); return e
    def cols(self, root, *boxes):
        for size, at, *rot in boxes: self.ctx.col(root, size, at, rot[0] if rot else (0, 0, 0))

# ------------------------------------------------------------------ forms
def loft(name, rings, mat=None, closed=True, caps=True, uv=None, angle=60):
    """Skin over rings [(n, 3), ...] with equal point counts. closed: every ring is a loop. uv(i, j) -> metres."""
    G = np.array(rings, float); K, N = G.shape[:2]; F, UV = [], []; m = N if closed else N - 1
    if uv is None:
        du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(G[K // 2], -1, 0) - G[K // 2], axis=1))]); dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))]); uv = lambda i, j: (du[i], dv[j])
    for j in range(K - 1):
        for i in range(m): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([y * N + x % N for x, y in q]); UV += [uv(*p) for p in q]
    if caps and closed:
        for j, rev in ((0, True), (K - 1, False)):
            f = list(range(j * N, j * N + N)); c = G[j]; d = np.ptp(c, axis=0); a, b = [k for k in range(3) if k != int(np.argmin(d))]; f = f[::-1] if rev else f; F.append(f); UV += [(G[j][i % N][a], G[j][i % N][b]) for i in ([x - j * N for x in f])]
    o = np_mesh(name, G.reshape(-1, 3), F, UV, mat, None, angle=angle)
    if caps and closed:                                            # the skin looks outwards whichever way the rings run
        lv, lf, lt, n = loops(o); c = coords(o); q = np.stack([np.bincount(lf, c[lv, i]) for i in range(3)], 1) / lt[:, None] - c.mean(0); a = np.array([p.area for p in o.data.polygons])
        if (q * n).sum(1) @ a < 0: o.data.flip_normals(); o.data.update(); hl.split_normals(o.data)
    return o

def superellipse(a, b, n, p=2.0, start=0.0):
    t = np.arange(n) / n * 2 * math.pi + start; c, s = np.cos(t), np.sin(t); return np.stack([a * np.sign(c) * np.abs(c) ** (2 / p), b * np.sign(s) * np.abs(s) ** (2 / p)], 1)

def sheet(name, pts, mat=None, t=0.0, uv=None, angle=80, side=0.0):
    """Cloth or paper from a grid of points (ny, nx, 3). t = thickness (a closed skin), side = where the sheet lies in it (-1 below, 0 middle, 1 above). uv = grid of metres."""
    P = np.asarray(pts, float); J, I = P.shape[:2]; du = np.concatenate([np.zeros((J, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); dv = np.concatenate([np.zeros((1, I)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0); U = np.stack([du, dv], 2) if uv is None else np.asarray(uv, float)
    F, UV = [], []; q0 = [(j, i) for j in range(J - 1) for i in range(I - 1)]
    if t <= 0:
        for j, i in q0: c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * I + b for a, b in c]); UV += [U[a, b] for a, b in c]
        return np_mesh(name, P.reshape(-1, 3), F, UV, mat, None, angle=angle)
    gx, gy = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(gx, gy); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12); V = np.concatenate([(P + n * t * (0.5 + side / 2)).reshape(-1, 3), (P - n * t * (0.5 - side / 2)).reshape(-1, 3)]); B = I * J
    for j, i in q0:
        c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * I + b for a, b in c]); UV += [U[a, b] for a, b in c]; c = c[::-1]; F.append([B + a * I + b for a, b in c]); UV += [U[a, b] for a, b in c]
    rim = [(0, i) for i in range(I - 1)] + [(j, I - 1) for j in range(J - 1)] + [(J - 1, i) for i in range(I - 1, 0, -1)] + [(j, 0) for j in range(J - 1, 0, -1)]
    for k, a in enumerate(rim): b = rim[(k + 1) % len(rim)]; F.append([a[0] * I + a[1], B + a[0] * I + a[1], B + b[0] * I + b[1], b[0] * I + b[1]]); UV += [U[a], U[a] + t, U[b] + t, U[b]]
    return np_mesh(name, V, F, UV, mat, None, angle=angle)

def ribbon(name, path, w, t, mat=None, up=(0, 0, 1), steps=0, twist=None, r=None):
    """Strap or band along a path, flat side to `up`."""
    p = hl.catmull(path, steps) if steps else path; return hl.sweep(name, p, hl.rounded_rect(w, t, r or t * 0.45, 1), mat=mat, up=up, twist=twist)

def web(name, path, normal, w, t, mat=None, steps=5):
    """Strap (cotton web, nylon) along points, its flat side looks along the normal given for every point."""
    p = np.array(hl.catmull([tuple(q) for q in path], steps) if steps else path, float); q = np.array(hl.catmull([tuple(x) for x in normal], steps) if steps else normal, float); T = np.gradient(p, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); S = np.cross(T, q); S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return sheet(name, np.stack([p - S * w / 2, p + S * w / 2], 1), mat, t=t, uv=np.stack([np.stack([0 * d, d], 1), np.stack([0 * d + w, d], 1)], 1), angle=50)

def blob(name, r, at=(0, 0, 0), n=12, scale=(1, 1, 1), mat=None): return hl.sphere(name, r, at, mat, None, n, scale)

def carton(k, name, size, r=0.0010, step=0.06, bulge=0.0, dent=0.0, seed=0, skip="", at=(0, 0, 0), crush=0.0):
    """Cardboard box with a little life: sides bulge out (or sink in), corners are pushed. Bottom at at[2]."""
    w, d, h = size; R0 = random.Random(seed + 5); cr = [[R0.random() < 0.7, R0.uniform(0.3, 1)] for _ in range(8)]
    def form(P):
        q = P.copy(); u, v, s = P[:, 0] / (w / 2), P[:, 1] / (d / 2), P[:, 2] / (h / 2); f = lambda a, b: (1 - a ** 2) * (1 - b ** 2)
        q[:, 0] += np.sign(u) * (np.abs(u) > 0.98) * bulge * f(v, s); q[:, 1] += np.sign(v) * (np.abs(v) > 0.98) * bulge * f(u, s); q[:, 2] += (s > 0.98) * (bulge - dent) * f(u, v) - (s < -0.98) * 0
        if crush:
            for i in range(8):
                c = np.array([(1 if i & 1 else -1) * w / 2, (1 if i & 2 else -1) * d / 2, (1 if i & 4 else -1) * h / 2]); e = np.exp(-(np.linalg.norm(P - c, axis=1) / (crush * 3)) ** 2)[:, None] * crush * cr[i][1] * cr[i][0]; q -= np.sign(c) * e * [1, 1, 0.6 if i & 4 else 0]
        return q
    return bake(softbox(name, size, r, step, 1, form, None, None, (at[0], at[1], at[2] + h / 2), skip=skip, seed=seed))

# ------------------------------------------------------------------ cloth that was simulated once (garment_small_home_common reads it)
def from_sim(d, name, mats, keep=1.0, thick=0.0, side=-1, angle=100):
    """Simulated arrays -> object. mats: one material or one per tag."""
    e = np.cumsum(d["lt"]); faces = [d["lv"][b - n:b] for n, b in zip(d["lt"], e)]; o = np_mesh(name, d["co"], faces, d["uv"], mats, None, angle=angle, mat_index=d["tag"] if isinstance(mats, (list, tuple)) else None, normals=not thick)
    if keep < 1: m = o.modifiers.new("t", "DECIMATE"); m.ratio = keep; hl.apply_mods(o)
    if thick:                                                       # not hl.solidify: its even thickness throws corners up to 14 m away at the sharp folds of crumpled cloth (seen 26 Dec on three cardigans)
        m = o.modifiers.new("sol", "SOLIDIFY"); m.thickness = thick; m.offset = side; m.use_even_offset = False; m.thickness_clamp = 0; hl.apply_mods(o)
    return hl.smooth(o, angle)
