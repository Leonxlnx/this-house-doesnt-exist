"""Shared code of the cookware pack (cook/lanes/B/cookware.md). Metres, Z up, front = -Y, long handles point to +X, everything rests at z = GAP.

Kit(ctx, seed): k.c(o, "red") plain colour, k.pic, k.wrap, k.scrap = pictures of the cookware_sheet on faces (the kit of small_home, bound to this sheet);
k.wood(o, "olive"), k.steel(), k.vessel(...), k.body(...) = things made of an outline from cookware_sizes_common; k.cols_round(...) = colliders of a round vessel with a handle.
bar(...) = handle with changing width and thickness, fall(...) / drape(...) = cloth, towel_shape(...) = simulated cloth from the cache or None."""
import importlib.util, json, math, os, random, sys
import bpy, bmesh, hl, lighter
import numpy as np
from mathutils import Matrix, Vector
_S = f"{hl.ROOT}/blender/assets/small"
if _S not in sys.path: sys.path.append(_S)
_sp = importlib.util.spec_from_file_location("cookware_kit_base", f"{_S}/small_home_common.py"); sh = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(sh)   # a copy of its own, so that its atlas can be another one
import cookware_atlas_common as _atlas  # noqa: E402
import cookware_sizes_common as S  # noqa: E402
sh.RECT = _atlas.R; SPICES = _atlas.SPICES
from cookware_sizes_common import GAP  # noqa: E402,F401
coords, set_coords, bend, bake, pose, loops, uv_get, uv_set, loft, sheet, web = sh.coords, sh.set_coords, sh.bend, sh.bake, sh.pose, sh.loops, sh.uv_get, sh.uv_set, sh.loft, sh.sheet, sh.web
np_mesh, noise, join_at = sh.np_mesh, sh.noise, sh.join_at
RAD = math.radians
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")

# ------------------------------------------------------------------ forms
def _frame(P, up):
    T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); U = np.broadcast_to(np.asarray(up, float), P.shape); X = np.cross(T, U); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9); return T, X, np.cross(X, T)

def bar(name, path, w, t, mat=None, up=(0, 0, 1), n=14, p=2.6, round_ends=(1, 1), steps=0, angle=50):
    """Handle along a path. w = width sideways, t = thickness towards `up`; one number or one per path point. p: 2 = oval, 5 = nearly square section. round_ends: 0..1 how round the two ends are."""
    if steps: k = len(path); path = hl.catmull([tuple(q) for q in path], steps); x = np.linspace(0, k - 1, len(path)); w = np.interp(x, range(k), w) if np.ndim(w) else w; t = np.interp(x, range(k), t) if np.ndim(t) else t
    P = np.array(path, float); W = np.broadcast_to(np.asarray(w, float), len(P)).copy(); H = np.broadcast_to(np.asarray(t, float), len(P)).copy(); T, X, Y = _frame(P, up); a = np.arange(n) / n * 2 * math.pi; c, s = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / p), np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / p)
    R = [P[i] + X[i] * (c * W[i] / 2)[:, None] + Y[i] * (s * H[i] / 2)[:, None] for i in range(len(P))]
    def tip(i, d, k):              # three smaller sections beyond the end: a rounded end
        r = min(W[i], H[i]) / 2 * k; return [P[i] + T[i] * d * r * math.sin(RAD(q)) + X[i] * (c * (W[i] / 2 - r * (1 - math.cos(RAD(q)))))[:, None] + Y[i] * (s * (H[i] / 2 - r * (1 - math.cos(RAD(q)))))[:, None] for q in (35, 65, 84)]
    if round_ends[0]: R = tip(0, -1, round_ends[0])[::-1] + R
    if round_ends[1]: R = R + tip(len(P) - 1, 1, round_ends[1])
    return loft(name, R, mat, angle=angle)

def rod(name, a, b, r, mat=None, n=10, cap=0.0004):
    """Round bar from point to point."""
    a, b = Vector(a), Vector(b); o = hl.cyl(name, r, (b - a).length, (0, 0, 0), mat, None, min(cap, r * 0.4), n); o.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); return o

def plate(name, pts, t, z=0.0, mat=None, bev=0.0004, holes=(), segs=1):
    """Flat part with an outline in x, y, from z up."""
    return hl.extrude(name, pts, t, (0, 0, z), mat, None, bev, segs, holes=holes)

def outline(half, n=0):
    """Closed outline (x, y) from half widths along x: [(x, half width), ...]."""
    return [(x, -w) for x, w in half] + [(x, w) for x, w in half[::-1]]

def rot(o, x=0, y=0, z=0, at=(0, 0, 0)):
    """Turns the mesh around the origin (x, then y, then z), then moves it."""
    bake(o); o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(RAD(z), 4, "Z") @ Matrix.Rotation(RAD(y), 4, "Y") @ Matrix.Rotation(RAD(x), 4, "X")); o.data.update(); return o

def low(objs): return min(coords(o)[:, 2].min() for o in objs)

def settle(o, com, base=GAP):
    """Lets a stiff mesh roll until it lies safely on z = base, with the middle of its mass above the origin. Returns that middle in the new pose."""
    P = coords(o); R = S.rest(P, com); Q = P @ R.T; c = R @ np.asarray(com, float); d = np.array([-c[0], -c[1], base - Q[:, 2].min()]); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = d; o.data.transform(Matrix(M.tolist())); o.data.update(); return c + d

# ------------------------------------------------------------------ painting and putting together
class Kit(sh.Kit):
    def __init__(self, ctx, seed=0): self.ctx, self.seed, self.r, self.sheet = ctx, seed, random.Random(seed * 7919 + 29), ctx.mat("cookware_sheet")
    def steel(self): return self.m("k_steel")
    def satin(self): return self.m("k_steel_brushed")
    def wood(self, o, kind="beech", axis="x", at=None):
        """Wood grain along one axis of the part. The strip shows 0.34 x 0.053 m; wider parts are pressed into it."""
        c = coords(o); a = "xyz".index(axis); b = [i for i in range(3) if i != a]; lo, hi = c.min(0), c.max(0); L, W = max(hi[a] - lo[a], 1e-6), max(max(hi[i] - lo[i] for i in b), 1e-6); u0 = self.r.uniform(0, max(0.0, 1 - L / 0.34)) if at is None else at; u1 = min(1.0, u0 + L / 0.34); k = min(0.98, W / 0.053); v0 = self.r.uniform(0, 1 - k)
        self._sheet(o); lv, lf, lt, n = loops(o); q = c[lv]; side = np.abs(n[lf][:, b[0]]) > np.abs(n[lf][:, b[1]]); B = np.where(side, q[:, b[1]] - lo[b[1]], q[:, b[0]] - lo[b[0]]) / W
        A = (q[:, a] - lo[a]) / L; end = np.abs(n[lf][:, a]) > 0.8; A = np.where(end, 0.002 + 0.012 * (q[:, b[1]] - lo[b[1]]) / W, A); u, v = u0 + A * (u1 - u0), v0 + np.clip(B, 0, 1) * k; r = sh.RECT[kind]; return uv_set(o, np.stack([r[0] + np.clip(u, 0, 1) * (r[2] - r[0]), r[1] + np.clip(v, 0, 1) * (r[3] - r[1])], 1))
    def fill(self, name, what, r, z0, z1, n=28, r0=None, heap=0.0, tilt=0.0, seed=0):
        """Dry goods in a round jar: a solid cylinder with an uneven top, skin cut out of the picture of the goods (tiles of 62 mm).
        r0 = radius on the floor of the jar: from there the goods follow the rounded corner of the glass and touch its wall 7 mm higher, over their whole height."""
        q = r0 or r; zc = min(z0 + 0.0068, z1 - 0.0030) if q < r - 1e-6 else z0 + 0.0015; R = [(0.0, z0), (q - 0.0015, z0), (q, z0 + 0.0015)] + ([(r, zc)] if q < r - 1e-6 else []); m = max(1, int(math.ceil((z1 - zc) / 0.031))); R += [(r, zc + (z1 - zc) * i / m) for i in range(1, m + 1)]; R += [(r * k, z1) for k in (0.72, 0.42, 0.16)] + [(0.0, z1)]
        o = hl.lathe(name, R, n=n); c = coords(o); top = c[:, 2] > z1 - 1e-6; q = c[top]; d = np.hypot(q[:, 0], q[:, 1]) / r; c[top, 2] += heap * (1 - d ** 2) + tilt * q[:, 0] / r + 0.12 * min(0.012, z1 - z0) * noise(q, 34, seed + 3) * (1 - 0.5 * d); set_coords(o, c); lv, lf, lt, nn = loops(o)
        flat = (np.abs(nn[:, 2]) > 0.7)[lf]; a = np.arctan2(c[lv][:, 1], c[lv][:, 0]); fc = np.stack([np.bincount(lf, c[lv, i]) / lt for i in range(3)], 1); fa = np.arctan2(fc[:, 1], fc[:, 0])[lf]; a = fa + (a - fa + math.pi) % (2 * math.pi) - math.pi; uv = np.where(flat[:, None], c[lv][:, :2], np.stack([a * r, c[lv][:, 2]], 1)); uv_set(o, uv); return self.scrap(o, what, 0.062, keep=True)
    # ---- round vessels
    def vessel(self, name, shell, mout, minn=None, n=56, split=None, rim=None):
        """Turned body from an (outside, inside) outline. minn = second material inside; split = number of outline segments that still belong to the outside (default: up to the rim). rim = third material on the last four segments before that (bare edge of enamelled iron)."""
        a, b = shell; n = min(n, lighter.sides(max(p[0] for p in a), 0.00029))          # 0.29 mm from the true circle at 40 cm is half a pixel
        if split is None and rim is None: a, b = lighter.profile(a, 0.00015), lighter.profile(b, 0.00015)          # points of the outline that carry the shape: 0.15 mm
        prof = list(a) + list(b[1:]); o = hl.lathe(name, prof, mat=mout, n=n)
        if minn is not None and minn != mout:
            o.data.materials.append(minn); s = len(a) - 1 if split is None else split; idx = np.arange(len(o.data.polygons)) // n >= s; o.data.polygons.foreach_set("material_index", idx.astype(np.int32)); o.data.update()
            if rim is not None: o.data.materials.append(rim); q = np.arange(len(o.data.polygons)) // n; m = np.where(q >= s, 1, np.where(q >= s - 4, 2, 0)); o.data.polygons.foreach_set("material_index", m.astype(np.int32)); o.data.update()
        return o
    def cols_round(self, root, shell, n=12, t=None, handles=(), top=None, tiers=None):
        """Colliders of a round open vessel: a disc for the floor and one or two rings of n flat walls that stand around the true circle, so round things inside never touch a corner. handles: boxes (size, at, rot)."""
        out = shell[0]; h = max(p[1] for p in out); foot = max(p[0] for p in out if p[1] < 1e-6); floor = max(shell[1][-1][1], 0.0035); t = t or 0.004; rr = [S.r_at(out, z) for z in (0.02 * h, h)]
        o = hl.cyl("col_floor", foot * 0.995, floor, (0, 0, GAP), None, root, 0, n); o.display_type = "WIRE"; o.hide_render = True; self.ctx.hs(o, {"collider": "hull"}); wide = max(p[0] for p in out) / foot; lv = tiers or ((0.05, 1.0) if wide < 1.14 else (0.03, 0.38, 1.0))          # tiers: heights 0..1, or pairs (from, to) when the rings do not touch
        for z0, z1 in (lv if isinstance(lv[0], (tuple, list)) else zip(lv, lv[1:])):
            z0, z1 = z0 * h, z1 * h; r0, r1 = S.r_at(out, min(z0, h * 0.90)), S.r_at(out, min(z1, h * 0.90)) if z1 < h else S.r_at(out, h * 0.90); a = math.atan2(r1 - r0, z1 - z0); L = math.hypot(r1 - r0, z1 - z0); w = 2 * max(r0, r1) * math.tan(math.pi / n) * 1.005; x, z = (r0 + r1) / 2 - math.cos(a) * t / 2, (z0 + z1) / 2 + math.sin(a) * t / 2
            for i in range(n): b = 2 * math.pi * (i + 0.5) / n; self.ctx.col(root, (t, w, L), (x * math.cos(b), x * math.sin(b), z + GAP), (0, math.degrees(a), math.degrees(b)))
        for size, at, *r in handles: self.ctx.col(root, size, at, r[0] if r else (0, 0, 0))
    def hull(self, root, src=None, pts=None, max_verts=48):
        """Convex collider from a part or from points."""
        if pts is not None:
            bm = bmesh.new(); [bm.verts.new(p) for p in pts]; bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False); [bm.verts.remove(v) for v in [v for v in bm.verts if not v.link_faces]]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = hl.mesh_obj("col_pts", bm, None, root, smooth=False, uv=None); o.display_type = "WIRE"; o.hide_render = True; return self.ctx.hs(o, {"collider": "hull"})
        return self.ctx.col_hull(src, root, max_verts)
    def body(self, root, parts, name): return join_at(parts, name, root)
    def done(self, root, mass, mat, name, collider="hull", **more):
        """Marks a loose thing. Nothing is moved here: every part was put at its height."""
        self.ctx.hs(root, {"prop": True, "mass": round(mass, 4), "mat": mat, "collider": collider, "name": name, **more}); return root

def rivets(k, pts, out, r=0.0032, h=0.0014, mat=None):
    """Flat rivet heads at points, looking along `out`."""
    P = []; q = Vector(out).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for p in pts: o = hl.lathe("rivet", [(0, -0.0008), (r, -0.0008), (r * 0.92, h * 0.55), (r * 0.55, h), (0, h * 1.08)], mat=mat or k.steel(), n=12); o.data.transform(Matrix.Translation(p) @ q); o.data.update(); P.append(o)
    return P

# ------------------------------------------------------------------ cloth
def towel_shape(name, version=1):
    """Arrays of a simulated towel (cook/tools_b/cookware_sim.py wrote them into _data) or None: then the shape drawn by hand is used."""
    f = os.path.join(DATA, f"towel_{name}.npz")
    if not os.path.exists(f): return None
    with np.load(f) as d: return {k: d[k] for k in d.files} if int(d["version"]) == version else None

def from_cache(name, d, mat):
    e = np.cumsum(d["lt"]); return np_mesh(name, d["co"], [d["lv"][b - n:b] for n, b in zip(d["lt"], e)], d["uv"], mat, None, angle=100)

def hem(P, U, w=0.011, up=0.0009):
    """Hem lines: the cloth is a little thicker along all four edges and pulls in between the stitches. P (ny, nx, 3), U metres from the corner."""
    e = np.minimum.reduce([U[..., 0], U[-1, -1, 0] - U[..., 0], U[..., 1], U[-1, -1, 1] - U[..., 1]]); gx, gy = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(gx, gy); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12); return P + n * (up * (e < w))[..., None]

def cells(w, d, step, hemw=0.011):
    """Lattice of a towel: even cells of about `step`, with an extra line at every hem. Returns x, y positions (metres from the corner)."""
    def one(L): m = max(2, int(round((L - 2 * hemw) / step))); return np.concatenate([[0], np.linspace(hemw, L - hemw, m + 1), [L]])
    return one(w), one(d)
