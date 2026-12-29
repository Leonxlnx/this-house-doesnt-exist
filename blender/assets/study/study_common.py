"""Shared helpers of the study pack: panels with mouldings, brass hardware, instancing. Upholstery, wood blocks and meshes from arrays come from the living pack."""
import math, os, random, sys
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector
import hl
_liv = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "living")
if _liv not in sys.path: sys.path.append(_liv)
from living_common import block, box_cushion, creases, edge_loop, join_at, leg, noise, np_mesh, simulated, softbox, thin, turned, welt, wood_sweep  # noqa: E402,F401
RAD = math.radians

def B(P, name, a, b, mat, bev=0.0015, segs=2, grain="long", seed=None):
    """Box between two corners, appended to the list P."""
    a, b = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]
    o = hl.box(name, [b[i] - a[i] for i in range(3)], [(a[i] + b[i]) / 2 for i in range(3)], mat, None, bev, segs, grain=grain, seed=seed); P.append(o); return o

def side_panel(P, name, pts, x0, t, mat, bev=0.002, segs=2, grain="z", seed=None):
    """Board with the outline pts [(y, z), ...] in the side view, from x0 to x0 + t."""
    o = hl.extrude(name, pts, t, (x0, 0, 0), mat, None, bev, segs, plane="yz", grain=grain, seed=seed); P.append(o); return o

def bead(P, name, x0, x1, z0, z1, y, mat, prof=None, seed=None):
    """Moulding that runs around a panel in the XZ plane; it stands out towards -Y. Mitred corners."""
    prof = prof or [(0, 0), (0.0015, 0.0035), (0.0045, 0.0052), (0.0080, 0.0040), (0.0095, 0.0018), (0.0120, 0.0014), (0.0120, 0)]
    path = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    o = hl.sweep(name, path, [(p[0], p[1]) for p in prof], mat=mat, closed=True, up=(0, -1, 0)); P.append(o); return o

def arc(cx, cy, r, a0, a1, n):
    """Points of an arc in degrees, both ends included."""
    return [(cx + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), cy + r * math.sin(RAD(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def merged(name, items, mat, parent=None, uv=0.0):
    """Many copies of one small mesh in one object. items: matrices. The mesh comes from the object `items[0]`."""
    src, mats = items; me = src.data; nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    F = [tuple(p.vertices) for p in me.polygons]; u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", u); u = u.reshape(-1, 2); V, FF, U = [], [], []
    for i, M in enumerate(mats): m = np.array(M); V.append(co @ m[:3, :3].T + m[:3, 3]); FF += [tuple(k + i * nv for k in f) for f in F]; U.append(u + [uv * i * 0.37, uv * i * 0.61])
    o = np_mesh(name, np.concatenate(V), FF, np.concatenate(U), mat, parent, angle=42); hl.delete(src); return o

def rod(P, a, b, r, mat, n=8, name="rod"):
    """Straight round bar between two points."""
    a, b = Vector(a), Vector(b); d = b - a; o = hl.cyl(name, r, d.length, (0, 0, 0), mat, None, min(0.0005, r * 0.3), n); o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); P.append(o); return o

def lettering(name, body, size, mat, at, font="georgia", depth=0.0003, rot=(90, 0, 0), parent=None, align="CENTER"):
    """Inlaid or raised letters. Printed words are drawn with fonts of this machine; only the outlines become geometry."""
    f = {"georgia": "georgia.ttf", "palatino": "pala.ttf", "palatino_i": "palai.ttf", "sans": "segoeui.ttf", "gabriola": "Gabriola.ttf"}[font]; f = "C:/Windows/Fonts/" + f
    return hl.text(name, body, size, depth, at, mat, parent, rot, align, f if os.path.exists(f) else None)

def decimate(o, k):
    if k < 1 and len(o.data.polygons) > 40: o.modifiers.new("thin", "DECIMATE").ratio = k; hl.weighted(o)
    return o

def disc(ctx, n=0, parent=None, at=(0, 0, 0), name="disc", r=0.151):
    """Vinyl: thin plate with a raised rim, label on both sides. Origin: centre, underside. UV: u round, v along the radius (relief); label from the back atlas, cell n."""
    m, lb = ctx.mat("study_vinyl"), ctx.mat("study_sleeves_back"); N = 96; prof = [(0.0036, 0.0021), (0.0500, 0.0021), (0.0504, 0.0017), (0.1466, 0.0016), (0.1480, 0.0021), (0.1494, 0.0023), (r - 0.0005, 0.0020), (r, 0.0012), (r - 0.0005, 0.0004), (0.1494, 0.0000), (0.1466, 0.0006), (0.0504, 0.0005), (0.0500, 0.0000), (0.0036, 0.0000), (0.0036, 0.0021)]
    V, F, U, M = [], [], [], []; k = len(prof) - 1; col, row = n % 4, 2 + n // 4; cu = lambda x, y: ((col + 0.5 + x / 0.1052) / 4, 1 - (row + 0.5 - y / 0.1052) / 4)
    for i in range(N): a = 2 * math.pi * i / N; c, s = math.cos(a), math.sin(a); V += [(q[0] * c, q[0] * s, q[1]) for q in prof[:k]]
    for i in range(N):
        j = (i + 1) % N; a, b = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        for t in range(k):
            f = (i * k + t, i * k + (t + 1) % k, j * k + (t + 1) % k, j * k + t); p, q = prof[t], prof[t + 1]; lab = t in (0, 12); F.append(f); M.append(1 if lab else 0); s = 1 if t == 0 else -1
            if lab: U += [cu(s * p[0] * math.cos(a), p[0] * math.sin(a)), cu(s * q[0] * math.cos(a), q[0] * math.sin(a)), cu(s * q[0] * math.cos(b), q[0] * math.sin(b)), cu(s * p[0] * math.cos(b), p[0] * math.sin(b))]
            else: v = lambda z: max(0.0, min(1.0, (z - 0.050) / 0.101)); U += [(i / N * 8, v(p[0])), (i / N * 8, v(q[0])), ((i + 1) / N * 8, v(q[0])), ((i + 1) / N * 8, v(p[0]))]
    return np_mesh(name, V, F, U, [m, lb], parent, at, angle=30, mat_index=M)

def path_pts(pts, steps=6, closed=True):
    """Smooth 2D line through pts: hl.catmull in the plane."""
    return [(p[0], p[1]) for p in hl.catmull([(a, b, 0) for a, b in pts], steps, closed)]

def even(pts, step, closed=True):
    """Points of a polyline at nearly even spacing; corners sharper than 35 degrees stay."""
    n = len(pts); P = [Vector(p) for p in pts]; keep = []
    for i in range(n):
        if not closed and i in (0, n - 1): keep.append(i); continue
        a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]
        if a.length > 1e-6 and b.length > 1e-6 and a.angle(b) > RAD(35): keep.append(i)
    if not keep: keep = [0]
    out = []; m = len(keep)
    for k in range(m if closed else m - 1):
        i, j = keep[k], keep[(k + 1) % m]; j = j + n if j <= i else j; seg = [P[q % n] for q in range(i, j + 1)]; L = [0.0]
        for a, b in zip(seg, seg[1:]): L.append(L[-1] + (b - a).length)
        c = max(1, round(L[-1] / step)); t = 0
        for q in range(c):
            d = L[-1] * q / c
            while L[t + 1] < d: t += 1
            f = (d - L[t]) / max(1e-9, L[t + 1] - L[t]); out.append(tuple(seg[t].lerp(seg[t + 1], f)))
    if not closed: out.append(tuple(P[-1]))
    return out

def normals2(pts, closed=True):
    """Outward normals of a counter-clockwise line."""
    n = len(pts); out = []
    for i in range(n):
        a = pts[i - 1] if closed or i else pts[0]; b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]; d = Vector((b[0] - a[0], b[1] - a[1])); d = d.normalized() if d.length > 1e-9 else Vector((1, 0)); out.append((d.y, -d.x))
    return out

def loft(name, prof, stations, put, mat, push=None, seed=0, closed=True, uvs=(0.0, 0.0), flip=False, rub=None, su=1.0):
    """Upholstered body: the section `prof` (counter-clockwise 2D points) runs through stations [(s, inset), ...]. put(a, b, s) -> (x, y, z).
    push(P, N, arc, s) -> metres outwards per point (arrays): fullness, wrinkles, tufts. UV: u along the run (times su, when s is not in metres), v round the section, in metres.
    rub = arc length on the section that is rubbed by hands: it lies on the pale zone of study_leather (v = 0.45)."""
    p = np.array(prof, float); n = np.array(normals2(prof, closed)); m = len(p); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1))]; V, F, U = [], [], []; r = random.Random(seed); ou, ov = r.uniform(0, 3) + uvs[0], (r.uniform(0, 3) if rub is None else 0.45 - rub) + uvs[1]; S = np.array([s for s, _ in stations]); L = np.r_[0, np.cumsum(np.hypot(np.diff(S) * su, np.diff([i for _, i in stations])))]
    for s, inset in stations:
        q = p - n * inset
        if push is not None: q = q + n * push(q, n, d[:m], np.full(m, float(s)))[:, None]
        V += [put(a, b, s) for a, b in q]
    for j in range(len(stations) - 1):
        for i in range(m if closed else m - 1):
            k = (i + 1) % m; f = (j * m + i, j * m + k, (j + 1) * m + k, (j + 1) * m + i); u = [(L[j] + ou, d[i] + ov), (L[j] + ou, d[i + 1] + ov), (L[j + 1] + ou, d[i + 1] + ov), (L[j + 1] + ou, d[i] + ov)]; F.append(f[::-1] if flip else f); U += u[::-1] if flip else u
    return np_mesh(name, V, F, U, mat, None, angle=70)

def rounded_run(a, b, step, r=0.010, n=3):
    """Stations from a to b with rounded ends for loft()."""
    e = [(r * (1 - math.sin(math.pi / 2 * i / n)), r * (1 - math.cos(math.pi / 2 * i / n))) for i in range(n + 1)]; k = max(2, round((b - a - 2 * r) / step)); s = 1 if b > a else -1; del s
    return [(a + x2, r - math.sqrt(max(0.0, r * r - (r - x2) ** 2))) for x2 in [r * (1 - math.cos(math.pi / 2 * i / n)) for i in range(n)]] + [(a + r + (b - a - 2 * r) * i / k, 0.0) for i in range(k + 1)] + [(b - x2, r - math.sqrt(max(0.0, r * r - (r - x2) ** 2))) for x2 in [r * (1 - math.cos(math.pi / 2 * i / n)) for i in range(n)]][::-1]

def along(pts, step, closed=False):
    """3D points at an even distance on a 3D line, with the direction of the line."""
    P = [Vector(p) for p in pts] + ([Vector(pts[0])] if closed else []); L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    n = max(1, round(L[-1] / step)); out = []; t = 0
    for q in range(n if closed else n + 1):
        d = L[-1] * q / n
        while t < len(P) - 2 and L[t + 1] < d: t += 1
        f = (d - L[t]) / max(1e-9, L[t + 1] - L[t]); out.append((P[t].lerp(P[t + 1], f), (P[t + 1] - P[t]).normalized()))
    return out

def nails(name, items, mat, r=0.0052, seed=0, n=6):
    """Upholstery nails: items [(point, normal)]. Domed heads, hammered by hand: up to 0.4 mm out of line and 4 degrees askew, pressed 0.5 mm into the leather, with a dark dent round them.
    One mesh; u of the UV = way from the crown (0) over the rim (0.76) to the edge of the dent (1), see study_nail."""
    k = random.Random(seed); prof = [(0.60, 0.40, 0.42), (1.0, 0.04, 0.76), (1.17, 0.03, 0.98)]; V, F, U = [], [], []; cs = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for p, m in items:
        q = Vector(m).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(k.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(k.uniform(-0.07, 0.07), 4, "X") @ Matrix.Rotation(k.uniform(-0.07, 0.07), 4, "Y"); M = Matrix.Translation(Vector(p)) @ q; rr = r * k.uniform(0.97, 1.03); dx, dy = k.uniform(-0.0004, 0.0004), k.uniform(-0.0004, 0.0004); o = len(V); v0 = k.random(); V.append(tuple(M @ Vector((dx, dy, rr * 0.54 - 0.0003))))
        for f, h, _ in prof: V += [tuple(M @ Vector((dx + rr * f * c, dy + rr * f * s, rr * h - (0.0003 if f < 1 else 0)))) for c, s in cs]
        for i in range(n): j = (i + 1) % n; a, b = v0 + i / n, v0 + (i + 1) / n; F.append((o, o + 1 + i, o + 1 + j)); U += [(0.0, (a + b) / 2), (0.42, a), (0.42, b)]
        for t in (0, 1):
            for i in range(n): j = (i + 1) % n; a, b = v0 + i / n, v0 + (i + 1) / n; x0, x1 = prof[t][2], prof[t + 1][2]; w = o + 1 + t * n; F.append((w + i, w + n + i, w + n + j, w + j)); U += [(x0, a), (x1, a), (x1, b), (x0, b)]
    return np_mesh(name, V, F, U, mat, None, angle=60)

def folds(lines):
    """Real creases. lines = [([(u, v), ...] on the surface in metres, depth, half width), ...] -> f(u, v) in metres: in along the line, a small lip on both sides, running out at both ends."""
    L = []
    for pts, d, w in lines:
        p = np.array([(q[0], q[1]) for q in hl.catmull([(a, b, 0.0) for a, b in pts], 4)]); e = np.linalg.norm(np.diff(p, axis=0), axis=1); L.append((p, np.r_[0, np.cumsum(e)], d, w))
    def f(u, v):
        X = np.stack([np.asarray(u, float), np.asarray(v, float)], 1); out = np.zeros(len(X))
        for p, c, d, w in L:
            near = np.all((X > p.min(0) - 6 * w) & (X < p.max(0) + 6 * w), axis=1)
            if not near.any(): continue
            Y = X[near]; best = np.full(len(Y), 9.0); at = np.zeros(len(Y))
            for i in range(len(p) - 1):
                a, b = p[i], p[i + 1]; t = np.clip(((Y - a) @ (b - a)) / max(1e-12, (b - a) @ (b - a)), 0, 1); g = np.linalg.norm(Y - a - t[:, None] * (b - a), axis=1); m = g < best; best[m] = g[m]; at[m] = (c[i] + t[m] * (c[i + 1] - c[i])) / c[-1]
            r = best / w; out[near] += d * np.clip(np.minimum(at / 0.12, (1 - at) / 0.55), 0, 1) ** 0.8 * (0.42 * np.exp(-((r - 1.9) / 0.9) ** 2) - np.exp(-r * r))
        return out
    return f

def lay_uv(o, axis, sign, along_, ref, v=0.45):
    """Moves the UVs of the faces that look along axis (0..2) * sign so that the line where coordinate along_ has the value ref gets this v. For the rubbed edge of a cushion."""
    me = o.data; nf = len(me.polygons); N = np.empty(nf * 3, np.float32); me.polygons.foreach_get("normal", N); N = N.reshape(-1, 3); ls = np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", ls); lt = np.empty(nf, np.int32); me.polygons.foreach_get("loop_total", lt); nl = len(me.loops); vi = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); d = me.uv_layers["UVMap"].data; u = np.empty(nl * 2, np.float32); d.foreach_get("uv", u); u = u.reshape(-1, 2); lf = np.repeat(np.arange(nf), lt); ok = np.zeros(nl, bool); ok[np.concatenate([np.arange(a, a + b) for a, b in zip(ls, lt)])] = N[lf, axis] * sign > 0.70
    if ok.any(): c = co[vi[ok], along_]; near = np.argsort(np.abs(c - ref))[:12]; u[ok, 1] += v - float(np.mean(u[ok][near, 1])); d.foreach_set("uv", u.ravel())
    return o

def ringed(o):
    """Turned metal: the fine lines of the brushed map run round the part instead of along it."""
    d = o.data.uv_layers["UVMap"].data; u = np.empty(len(d) * 2, np.float32); d.foreach_get("uv", u); u = u.reshape(-1, 2)[:, ::-1].copy(); d.foreach_set("uv", u.ravel()); return o

def slotted(name, items, r, h, mat, gap=0.17, n=10, sink=0.0, rub=0.0):
    """Slotted screw or bolt heads in one mesh: items [(point, normal, angle of the slot in degrees)]. Two halves with a real cut between them; the floor of the slot lies at 0.35 h.
    sink = how deep the edge goes into the surface. h below 0.4 mm = countersunk, flush head."""
    V, F, U = [], [], []; a0 = math.asin(gap); m = n // 2; A = [a0 + (math.pi - 2 * a0) * i / m for i in range(m + 1)]; q1 = 0.86 if h > 0.0008 else 0.93
    for p, nn, ang in items:
        M = Matrix.Translation(Vector(p)) @ Vector(nn).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(RAD(ang), 4, "Z"); g = r * gap
        for s in (1, -1):
            o = len(V); X = [(r * math.cos(a), r * math.sin(a)) for a in A]; T = [(q1 * x, max(g, q1 * y)) for x, y in X]; k = m + 1
            P = [(x, y, -sink) for x, y in X] + [(x, y, h * 0.62) for x, y in X] + [(x, y, h) for x, y in T] + [(X[0][0], g, h * 0.35), (X[-1][0], g, h * 0.35)]; V += [tuple(M @ Vector((s * x, s * y, z))) for x, y, z in P]; f = []
            for i in range(m): f += [(i, i + 1, k + i + 1, k + i), (k + i, k + i + 1, 2 * k + i + 1, 2 * k + i)]
            f += [tuple(range(2 * k, 3 * k)), (3 * k, k, 2 * k, 3 * k - 1, 2 * k - 1, 3 * k + 1)]
            for c in f: F.append(tuple(o + i for i in c)); U += [(P[i][0] + 0.7 * r, P[i][1] + P[i][2]) for i in c]
        o = len(V); w = r * math.cos(a0); P = [(-w, -g, h * 0.35), (w, -g, h * 0.35), (w, g, h * 0.35), (-w, g, h * 0.35)]; V += [tuple(M @ Vector(q)) for q in P]; F.append((o, o + 1, o + 2, o + 3)); U += [(q[0], q[1]) for q in P]
    return np_mesh(name, V, F, U, mat, None, angle=35)

def knuckles(P, name, x0, x1, y, z, r, mat, dark, pitch=0.028, gap=0.0003, n=10):
    """Barrel of a long hinge along X: rolled knuckles with fine dark gaps between them and the pin in the middle. Appended to P."""
    k = max(1, round((x1 - x0) / pitch)); L = (x1 - x0) / k - gap; src = hl.lathe("kn", [(r, 0), (r, L)], mat=None, n=n + 2)          # open ends: the gap of 0.3 mm only shows the dark pin
    R = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); P.append(merged(name, (src, [Matrix.Translation((x0 + gap / 2 + i * (L + gap), y, z)) @ R @ Matrix.Rotation(1.7 * i, 4, "Z") for i in range(k)]), mat, uv=1)); rod(P, (x0 + 0.0002, y, z), (x1 - 0.0002, y, z), r * 0.80, dark, 8, name + "_pin")
