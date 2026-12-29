"""Shared helpers of the living pack: upholstery (softbox, welt), board tops, wood parts, simulated cloth with a disk cache.

Units metres, UVs in metres, grain of wood along V. Everything is deterministic. Simulated shapes (seat cushions, throws) are
computed once and kept in blender/assets/living/_data/<name>.npz; delete the file to simulate again.
"""
import bmesh, bpy, math, os, random, zlib
import numpy as np
import hl
from mathutils import Matrix, Vector

RAD = math.radians
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")

# ------------------------------------------------------------------ noise on arrays
def _hash(i, j, k, s):
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 1440662683 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF * 2 - 1

def noise(p, f=1.0, seed=0):
    """Smooth value noise -1..1 for points (n, 3). f = one frequency or (fx, fy, fz) in 1/m."""
    q = np.asarray(p, float) * np.asarray(f, float) + 57.3; i = np.floor(q); t = q - i; t = t * t * t * (t * (t * 6 - 15) + 10); i = i.astype(np.int64); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                out = out + w * _hash(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)
    return out

def creases(p, f, seed=0, sharp=0.35):
    """Soft folds: 0 in most places, up to 1 along wandering lines."""
    return np.clip(1 - np.abs(noise(p, f, seed)) / sharp, 0, 1) ** 1.5

# ------------------------------------------------------------------ meshes from arrays
def np_mesh(name, verts, faces, uvs=None, mat=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), angle=100, mat_index=None, normals=True):
    """verts (n,3), faces = list of index tuples, uvs = one (u,v) per face corner in face order. mat may be a list with mat_index per face."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    if uvs is not None:
        l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
        if mat_index is not None: me.polygons.foreach_set("material_index", np.asarray(mat_index, np.int32))
    me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=RAD(angle)); me.update()
    o = bpy.data.objects.new(name, me); o.location = at; o.rotation_euler = [RAD(r) for r in rot]; hl.link(o, parent)
    if normals: hl.split_normals(me)
    return o

def _axis_cells(h, r, step, segs):
    """Lattice of one axis: positions before rounding and the arc length from the middle. Finer next to the edge."""
    f = h - r; n = max(2, int(round(2 * f / step))); t = np.linspace(-1, 1, n + 1); t = 0.72 * t + 0.28 * np.sin(t * math.pi / 2)
    a = np.linspace(0, math.pi / 4, segs + 1)[1:]
    pos = np.concatenate([-(f + r * np.tan(a[::-1])), t * f, f + r * np.tan(a)]); arc = np.concatenate([-(f + r * a[::-1]), t * f, f + r * a])
    return pos, arc

def softbox(name, size, r=0.012, step=0.03, segs=2, deform=None, mat=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), skip="", seed=0, grain=None):
    """Rounded box from a lattice, centred on the origin: the raw form of upholstery. deform(P)->P bends the points (n,3).
    skip: faces left out, e.g. '-z' for an underside nobody sees. UVs unroll every side in metres, V is up (grain='x' turns the big faces)."""
    h = [s / 2 for s in size]; r = min(r, min(h) * 0.98); ax = [_axis_cells(h[i], r, step, segs) for i in range(3)]; n = [len(a[0]) for a in ax]
    idx = {}; P = []; F = []; UV = []; off = random.Random(seed + 11); ou, ov = off.uniform(0, 3), off.uniform(0, 3)
    def vert(i, j, k):
        key = (i, j, k)
        if key not in idx:
            p = np.array([ax[0][0][i], ax[1][0][j], ax[2][0][k]]); q = np.clip(p, [-(a - r) for a in h], [a - r for a in h]); d = p - q; idx[key] = len(P); P.append(q + d / max(np.linalg.norm(d), 1e-9) * r)
        return idx[key]
    names = {"-x": (0, 0), "+x": (0, 1), "-y": (1, 0), "+y": (1, 1), "-z": (2, 0), "+z": (2, 1)}
    for nm, (d, s) in names.items():
        if nm in skip: continue
        a, b = [(1, 2), (0, 2), (0, 1)][d]; e = n[d] - 1 if s else 0; right = (s == 1) == (d != 1)       # u grows to the right when seen from outside
        for q in range(n[b] - 1):
            for p in range(n[a] - 1):
                c = [(p, q), (p + 1, q), (p + 1, q + 1), (p, q + 1)]; c = c if right else c[::-1]; f = []
                for u, v in c:
                    t = [0, 0, 0]; t[d] = e; t[a] = u; t[b] = v; f.append(vert(*t)); uu, vv = (ax[a][1][u] if right else -ax[a][1][u]), ax[b][1][v]
                    if grain == "x" and d == 2: uu, vv = vv, -uu
                    UV.append((uu + ou + d * 0.31, vv + ov + d * 0.17))
                F.append(f)
    P = np.array(P); P = deform(P) if deform else P
    return np_mesh(name, P, F, UV, mat, parent, at, rot)

def welt(name, pts, r=0.0026, deform=None, mat=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), closed=True, n=6):
    """Piping along a seam. pts are points on the undeformed form, so the cord follows the cushion exactly."""
    p = np.asarray(pts, float); p = deform(p) if deform else p
    o = hl.tube(name, [tuple(q) for q in p], r, mat=mat, n=n, closed=closed); o.parent = parent; o.location = at; o.rotation_euler = [RAD(a) for a in rot]
    return o

def edge_loop(size, z, step=0.022, r=0.0, inset=0.0):
    """Closed plan path around a softbox at height z, on the outer corner of the seam."""
    w, d = size[0] - 2 * inset, size[1] - 2 * inset; pts = hl.rounded_rect(w, d, max(r, 0.004), 4); out = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]; L = math.dist(a, b); k = max(1, int(L / step))
        out += [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k, z) for t in range(k)]
    return out

def box_cushion(name, size, mat, parent=None, at=(0, 0, 0), rot=(0, 0, 0), crown=0.03, bulge=0.012, wrinkle=0.0035, sag=0.0, seed=0, step=0.027, cord=0.0026, plan=0.03, soft=0.0, deform=None, welt_mat=None, crown_low=None, segs=2, slack=0.0):
    """Boxed cushion: crowned top and bottom panel, a bulging band, a welt on both seams, puckers along the seams and a few creases.
    crown_low: crown of the lower panel (default = crown). soft: 0 firm seat, 1 loose down back cushion (corners droop, more folds). sag: hollow in the middle of the top.
    slack > 0: the cover is that share larger than its foam and falls into real wrinkles (cloth simulation between the seams, cached as _data/<name>)."""
    w, d, h = size; hw, hd, hh = w / 2, d / 2, h / 2; low = crown if crown_low is None else crown_low; rs = 0.009
    def form(P):
        u, v, z = P[:, 0] / hw, P[:, 1] / hd, P[:, 2] / hh; q = P.copy(); s = np.zeros((len(P), 3)) + [seed * 1.7, seed * 0.9, 0]
        au, av = np.minimum(np.abs(u), 1), np.minimum(np.abs(v), 1); top = np.clip(z, 0, 1) ** 3; bot = np.clip(-z, 0, 1) ** 3
        k = 1 - plan * (au * av) ** 5; q[:, 0] *= k; q[:, 1] *= k          # corners are pulled in
        dome = (1 - au ** 3.2) * (1 - av ** 3.2)
        q[:, 2] += (top * crown - bot * low) * dome ** 0.75 - top * sag * np.exp(-((u * 1.15) ** 2 + (v * 1.15) ** 2) * 2.2)
        band = 1 - np.clip(np.abs(z), 0, 1) ** 2.4; out = bulge * band * (1 + 0.35 * noise(P + s, 7, seed + 3)); ex, ey = au ** 14, av ** 14
        q[:, 0] += np.sign(u) * ex * out; q[:, 1] += np.sign(v) * ey * out
        edge = np.minimum((1 - au) * hw, (1 - av) * hd); near = np.exp(-edge / 0.035); on = np.maximum(top, bot)
        along = np.where((1 - au) * hw < (1 - av) * hd, P[:, 1], P[:, 0])
        pucker = np.sin(along * 95 + 3.5 * noise(P + s, 6, seed + 5)) * (0.5 + 0.5 * noise(P + s, 9, seed + 6)) * near * np.clip(edge / 0.012, 0, 1)
        folds = creases(P + s, (5.0 + 2 * soft, 3.2, 3.2), seed + 8, 0.30) * np.clip(edge / 0.05, 0, 1); wav = noise(P + s, 8, seed + 9) * 0.6 + noise(P + s, 17, seed + 10) * 0.25
        q[:, 2] += np.sign(z) * on * wrinkle * (pucker * 0.55 + wav * np.clip(edge / 0.03, 0, 1) - folds * (0.9 + 0.8 * soft))
        q[:, 2] += -soft * 0.022 * (au * av) ** 3 * np.sign(z) * on
        if deform is not None: q = deform(q)
        return q
    if slack:
        def make():
            flat = []
            def keep(P): flat.append(P.copy()); return form(P)
            cover = softbox(name, size, rs, step, segs, keep, seed=seed); foam = softbox("foam", [s - 0.009 for s in size], rs, step * 1.5, segs, form)
            P = np.abs(flat[0]); seam = (hh - P[:, 2] < 0.4 * rs) & (np.minimum(hw - P[:, 0], hd - P[:, 1]) < 0.4 * rs); it = iter(seam.astype(float))
            hl.cloth(cover, (foam,), pins=lambda co: next(it), frames=34, quality=6, mass=0.35, stiffness=30, bending=0.8, self_col=False, shrink=-slack, thickness=0.0035); hl.delete(foam); return cover
        o = simulated(name, make, mat, version=zlib.crc32(repr((size, crown, bulge, wrinkle, sag, seed, step, plan, soft, low, segs, slack)).encode()))          # other numbers, new simulation
    else: o = softbox(name, size, rs, step, segs, form, mat, None, seed=seed)
    parts = [o]
    if cord:
        i = 0.0012
        for z in (hh - i, -(hh - i)): parts.append(welt(name + "_w", edge_loop(size, z, step, 0.004, i), cord, form, welt_mat or mat))
    o = hl.join(parts, name); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at; o.rotation_euler = [RAD(a) for a in rot]
    return o

def thin(obj, keep=0.5, **per):
    """Fewer triangles, same shape: collapses the edges that carry the least curvature. obj = a part, or the root of an asset (then every mesh below it).
    keep = share of the triangles that stays, per = other shares by object name. Not for parts with raised lettering: it goes first."""
    for o in hl.walk(obj):
        k = per.get(o.name.split(".")[0], keep) if o.type == "MESH" and not o.name.startswith("col_") else 1
        if k < 1 and len(o.data.polygons) > 48: o.modifiers.new("thin", "DECIMATE").ratio = k; hl.weighted(o)
    return obj

# ------------------------------------------------------------------ wood
def densify(pts, step):
    out = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]; k = max(1, int(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k) for t in range(k)]
    return out

def board_top(name, outline, t, boards, mat, end_mat=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), edge=0.004, under=None, seed=0, grain="y", segs=3, wave=0.00025, by_board=False):
    """Solid wood top glued from boards. outline: convex, counter-clockwise. The boards run along `grain`; each has its own piece of the texture.
    by_board: round tops, where every board shows either end grain or long grain at the rim, so the change falls on a glue joint.
    edge = radius of the eased edges, under = chamfer (dx, dz) of the lower edge. Top face lies at z=0, the body below it. End grain gets end_mat."""
    sw = grain == "x"; P = [(-y, x) for x, y in outline] if sw else list(outline)           # work with boards along y
    lo, hi = min(p[0] for p in P), max(p[0] for p in P); r = random.Random(seed); w = [1 + r.uniform(-0.18, 0.18) for _ in range(boards)]; s = sum(w); cuts = [lo]
    for q in w: cuts.append(cuts[-1] + (hi - lo) * q / s)
    Q = []
    for i, a in enumerate(P):          # insert the points where a joint meets the outline
        b = P[(i + 1) % len(P)]; Q.append(a); hit = [((c - a[0]) / (b[0] - a[0]), c) for c in cuts[1:-1] if (a[0] - c) * (b[0] - c) < -1e-14]
        Q += [(c, a[1] + (b[1] - a[1]) * k) for k, c in sorted(hit)]
    n = len(Q); N = []
    for i in range(n):
        a, b, c = Vector(Q[i - 1]), Vector(Q[i]), Vector(Q[(i + 1) % n]); u, v = (b - a).normalized(), (c - b).normalized(); m = Vector((u.y + v.y, -u.x - v.x)); m = m.normalized() if m.length > 1e-6 else Vector((u.y, -u.x)); N.append(m / max(m.dot(Vector((u.y, -u.x))), 0.5))
    prof = [(edge * (1 - math.sin(math.pi / 2 * k / segs)), -edge * (1 - math.cos(math.pi / 2 * k / segs))) for k in range(segs + 1)]
    ux, uz = under if under else (edge, edge)
    prof += [(ux * k / segs if under else edge * (1 - math.cos(math.pi / 2 * k / segs)), -t + (uz * (1 - k / segs) if under else edge * (1 - math.sin(math.pi / 2 * k / segs)))) for k in range(segs + 1)]
    V, F, UV, MI = [], [], [], []
    for k in range(boards):
        a, b = cuts[k], cuts[k + 1]; ii = [i for i in range(n) if a - 1e-7 <= Q[i][0] <= b + 1e-7]; m = len(ii)
        if m < 3: continue
        ou, ov, fl = r.uniform(0, 5), r.uniform(0, 5), r.choice((-1, 1)); dz = r.uniform(-wave, wave); base = len(V)
        for ins, z in prof:
            for i in ii: V.append((Q[i][0] - N[i].x * ins, Q[i][1] - N[i].y * ins, z + dz))
        F.append([base + j for j in range(m)]); UV += [((V[base + j][0] - a) * fl + ou, V[base + j][1] + ov) for j in range(m)]; MI.append(0)
        L = base + (len(prof) - 1) * m; F.append([L + j for j in range(m)][::-1]); UV += [((V[L + j][0] - a) * fl + ou + 0.41, V[L + j][1] + ov) for j in range(m)][::-1]; MI.append(0)
        rim = [Vector(Q[ii[(j + 1) % m]]) - Vector(Q[ii[j]]) for j in range(m) if (ii[j] + 1) % n == ii[(j + 1) % m]]; ends = sum(abs(e.x) for e in rim) > sum(abs(e.y) for e in rim)
        for j in range(m):
            i0, i1 = ii[j], ii[(j + 1) % m]
            if (i0 + 1) % n != i1: continue                                         # glue joint
            nx, ny = N[i0].x + N[i1].x, N[i0].y + N[i1].y; endg = end_mat is not None and (ends if by_board else abs(ny) > 2.2 * abs(nx)); s0 = 0.0
            for q in range(len(prof) - 1):
                A, B = base + q * m + j, base + q * m + (j + 1) % m; f = [A, A + m, B + m, B]; s1 = s0 + math.dist(prof[q], prof[q + 1]); F.append(f)
                if endg: uv = [(V[A][0] + ou, -s0), (V[A][0] + ou, -s1), (V[B][0] + ou, -s1), (V[B][0] + ou, -s0)]
                else: uv = [(ou - s0, V[A][1] + ov), (ou - s1, V[A][1] + ov), (ou - s1, V[B][1] + ov), (ou - s0, V[B][1] + ov)]
                UV += uv; MI.append(1 if endg else 0); s0 = s1
    V = np.array(V)
    if sw: V = np.stack([V[:, 1], -V[:, 0], V[:, 2]], 1)
    return np_mesh(name, V, F, UV, [mat, end_mat] if end_mat else mat, parent, at, rot, angle=40, mat_index=MI)

def block(name, bottom, top, mat, parent=None, at=(0, 0, 0), bev=0.003, segs=2, seed=0, grain="z", end_mat=None):
    """Solid wood part between two quads of 3D points (counter-clockwise from above): tapered and raked legs, wedges, stretchers."""
    bm = bmesh.new(); v = [bm.verts.new(p) for p in (*bottom, *top)]; n = len(bottom)
    bm.faces.new(v[:n][::-1]); bm.faces.new(v[n:])
    for i in range(n): bm.faces.new((v[i], v[(i + 1) % n], v[n + (i + 1) % n], v[n + i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
    return hl.weighted(hl.mesh_obj(name, bm, mat, parent, at, grain=grain, seed=seed))

def leg(name, h, top, bot, mat, parent=None, at=(0, 0, 0), lean=(0, 0), bev=0.003, seed=0):
    """Tapered square leg standing on z=0. top/bot: (w, d). lean: offset of the foot against the top."""
    q = lambda s, c, z: [(c[0] + x * s[0] / 2, c[1] + y * s[1] / 2, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return block(name, q(bot, lean, 0), q(top, (0, 0), h), mat, parent, at, bev, seed=seed)

def wood_sweep(name, path, w, t, mat, parent=None, r=0.006, scale=None, up=(0, 0, 1), closed=False, seed=0, segs=3, twist=None, steps=0):
    """Bent or shaped wood member with a rounded rectangular section (w across, t along up). Grain follows the path."""
    p = hl.catmull(path, steps) if steps else path
    o = hl.sweep(name, p, hl.rounded_rect(w, t, r, segs), mat=mat, parent=parent, up=up, closed=closed, scale=scale, twist=twist); u = random.Random(seed); a, b = u.uniform(0, 5), u.uniform(0, 5)
    uv = o.data.uv_layers["UVMap"].data; q = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", q); q = q.reshape(-1, 2) + [a, b]; uv.foreach_set("uv", q.astype(np.float32).ravel())
    return o

def turned(name, path_or_h, radii, mat, parent=None, at=(0, 0, 0), n=20, seed=0, rot=(0, 0, 0), bev=0.0025):
    """Round tapered wood part along +Z: radii = [(z, r), ...]. UV: V along the grain."""
    pts = [(0, radii[0][0]), (radii[0][1] - bev, radii[0][0]), (radii[0][1], radii[0][0] + bev)] + [(r, z) for z, r in radii[1:-1]] + [(radii[-1][1], radii[-1][0] - bev), (radii[-1][1] - bev, radii[-1][0]), (0, radii[-1][0])]
    o = hl.lathe(name, pts, at, mat, parent, n, rot); u = random.Random(seed); a, b = u.uniform(0, 5), u.uniform(0, 5)
    for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] + a, l.uv[1] + b)
    return o

def join_at(objs, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), pivot=(0, 0, 0)):
    """Join parts into one object whose origin is `pivot` (coordinates of the parts), then place it."""
    o = hl.join(objs, name); hl.update(); M = hl.world(o); o.data.transform(Matrix.Translation(-Vector(pivot)) @ M); o.data.update()
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4); o.location = at; o.rotation_euler = [RAD(a) for a in rot]
    return o

# ------------------------------------------------------------------ simulated cloth, cached on disk; pillows
def simulated(name, make, mat, parent=None, at=(0, 0, 0), rot=(0, 0, 0), version=1):
    """make() -> object with the finished shape. Runs once; afterwards the shape comes from _data/<name>.npz."""
    f = os.path.join(DATA, f"{name}.npz"); d = None
    if os.path.exists(f):
        d = np.load(f)
        if int(d["version"]) != version: d = None
    if d is None:
        o = make(); me = o.data; hl.update(); M = np.array(hl.world(o)); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv)
        os.makedirs(DATA, exist_ok=True); np.savez_compressed(f, version=version, co=co.astype(np.float32), lt=lt, lv=lv, uv=uv.reshape(-1, 2)); hl.delete(o); d = np.load(f)
    e = np.cumsum(d["lt"]); faces = [d["lv"][b - n:b] for n, b in zip(d["lt"], e)]
    return np_mesh(name, d["co"], faces, d["uv"], mat, parent, at, rot)

def plump(w, d, loft, n=34, seed=0, full=0.54, pull=0.050, chop=0.0, slump=0.0, folds=1.0, lumps=1.0):
    """Knife-edge pillow with a down filling, lying flat, centre at the origin, y = up when it stands. loft = largest thickness.
    full: 0.45 tight, 0.65 pointed towards the seams. pull: how far the filling draws the edges in, the corners stay out. chop: dent in the upper edge (m).
    slump: share of the filling that sank to the lower half. folds, lumps: strength of the folds that run off the seams and of the uneven down.
    Returns V, F, UV (metres, arc length) and the vertex numbers of the seam."""
    m = max(10, int(round(n * d / w))); par = lambda k: (lambda t: 0.30 * t + 0.70 * np.sin(t * math.pi / 2))(np.linspace(-1, 1, k + 1)); u, v = np.meshgrid(par(n), par(m)); au, av = np.abs(u), np.abs(v); k = seed * 3.7
    dome = np.clip((1 - au ** 2.0) * (1 - av ** 2.0), 0, 1) ** full; ex, ey = (1 - au) * w / 2, (1 - av) * d / 2; edge = np.minimum(ex, ey); inside = np.clip(edge / 0.010, 0, 1)
    x = u * w / 2 * (1 - pull * (1 - v ** 2) ** 1.2 * au ** 1.5); y = v * d / 2 * (1 - pull * (1 - u ** 2) ** 1.2 * av ** 1.5)
    y -= chop * np.exp(-((u - 0.10 * math.sin(k)) / 0.36) ** 2) * np.clip(v, 0, 1) ** 1.6 + slump * 0.10 * d * np.clip(v, 0, 1) ** 2 * au ** 2
    along = np.where(ex < ey, y + 7.1, x); flat = lambda a, b, c=0.0: noise(np.stack([a.ravel(), b.ravel(), np.full(a.size, c + k)], 1), 1.0, seed + 41).reshape(a.shape)
    diag = (au * w - av * d) / 2; corner = np.exp(-((ex + ey) / 0.17) ** 2); Z = []
    for s in (1, -1):
        c = 5.3 * s; z = loft / 2 * dome * (1 - slump * 0.55 * v + 0.10 * slump)
        z += lumps * dome * (0.0140 * flat(x * 6.5, y * 6.5, c) + 0.0060 * flat(x * 15, y * 15, c + 1))
        fold = flat(along * 24, edge * 5, c + 2) * np.exp(-edge / 0.065) + 0.55 * flat(along * 52, edge * 12, c + 3) * np.exp(-edge / 0.022); z += folds * 0.0115 * fold * inside
        z += folds * 0.0075 * corner * inside * np.sin(diag * 62 + 2.2 * flat(x * 5, y * 5, c + 4)); z -= folds * 0.0075 * dome * creases(np.stack([(x * 0.8 + y * s).ravel(), (y * 0.8 - x * s).ravel(), np.full(x.size, c + k)], 1), (7, 2.2, 1), seed + 43, 0.16).reshape(x.shape)
        Z.append(z)
    rimz = 0.0045 * flat(along * 7, edge * 0, 9.0) + 0.0020 * flat(along * 26, edge * 0, 10.0); on = np.zeros(u.shape, bool); on[0] = on[-1] = True; on[:, 0] = on[:, -1] = True
    V, F, UV, ids = [], [], [], {}
    for q, s in enumerate((1, -1)):
        G = np.stack([x, y, np.where(on, rimz, rimz * (1 - inside) + s * Z[q])], 2); du = np.concatenate([np.zeros((m + 1, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); dv = np.concatenate([np.zeros((1, n + 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)], 0); du -= du[:, n // 2:n // 2 + 1]; dv -= dv[m // 2:m // 2 + 1]
        for j in range(m + 1):
            for i in range(n + 1):
                key = (i, j, 0 if on[j, i] else s)
                if key not in ids: ids[key] = len(V); V.append(tuple(G[j, i]))
        at = lambda i, j: ids[(i, j, 0 if on[j, i] else s)]
        for j in range(m):
            for i in range(n): c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)][::s]; F.append([at(*p) for p in c]); UV += [(du[b, a] * s + (s < 0) * 0.77 + k * 0.13, dv[b, a] + k * 0.09) for a, b in c]
    rim = [ids[(i, 0, 0)] for i in range(n)] + [ids[(n, j, 0)] for j in range(m)] + [ids[(i, m, 0)] for i in range(n, 0, -1)] + [ids[(0, j, 0)] for j in range(m, 0, -1)]
    return np.array(V), F, UV, rim
