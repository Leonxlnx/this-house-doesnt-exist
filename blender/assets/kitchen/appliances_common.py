"""Shared code of topic appliances (lane B): dishwasher, coffee machine, toaster, kettle, mixers, blender, sharpener, cords. Metres, fronts face -Y.
Prints and stains sit in ONE decal atlas: cook/tools_b/appliances_tex.mjs -> assets-src/generated/b_appliances (print.png, atlas.json).
"""
import sys, json, math, random
import bpy, bmesh
import hl
from mathutils import Matrix, Vector
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc
RAD = math.radians
ATLAS = json.load(open(hl.ROOT + "/assets-src/generated/b_appliances/atlas.json", encoding="utf-8"))
PRINT = "appliances_print"

# ------------------------------------------------------------------ cross sections
def rr(w, d, r, z, cx=0.0, cy=0.0, segs=4):
    """Rounded rectangle at height z, points (x, y, z)."""
    return [(x + cx, y + cy, z) for x, y in hl.rounded_rect(w, d, max(r, 0.0004), segs)]

def egg(w, d, z, cx=0.0, cy=0.0, n=32, e=2.0):
    """Superellipse at height z: e = 2 ellipse, 4 nearly a box."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); out.append((cx + w / 2 * math.copysign(abs(c) ** (2 / e), c), cy + d / 2 * math.copysign(abs(s) ** (2 / e), s), z))
    return out

def along_y(sec, y=None):
    """Turns a section made with rr or egg (x, y at a height) into one that stands across the Y axis: its y becomes z, its height becomes the place on Y."""
    return [(p[0], p[2] if y is None else y, p[1]) for p in sec]

def along_x(sec, x=None):
    """The same across the X axis: x of the section becomes y, y becomes z."""
    return [(p[2] if x is None else x, p[0], p[1]) for p in sec]

# ------------------------------------------------------------------ meshes
def put(o, parent, at=None, rot=None):
    """Hangs a finished object below `parent` and keeps its numbers as local place."""
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    if at is not None: o.location = at
    if rot is not None: o.rotation_euler = [RAD(r) for r in rot]
    return o

def flat(o):
    """Moves the place of an object into its mesh, so its origin is that of its parent."""
    o.data.transform(o.matrix_basis.copy()); o.matrix_basis = Matrix.Identity(4); return o

def one(objs, name, parent=None):
    """Joins parts that were made without a parent into one mesh whose origin is the frame they were made in."""
    first = flat(objs[0]); o = hl.join([first] + list(objs[1:]), name); return put(o, parent)

def skin(ctx, name, sections, mat, parent=None, at=(0, 0, 0), rot=(0, 0, 0), cap0=True, cap1=True, closed=False, angle=50):
    """Skin over closed cross sections with the same number of points. UV: around, along, in metres. The normals end up outside."""
    n, m = len(sections), len(sections[0]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(p) for p in s] for s in sections]
    dist = lambda a, b: math.sqrt(sum((a[k] - b[k]) ** 2 for k in range(3))); mid = sections[n // 2]; ar = [0.0]; al = [0.0]
    for j in range(m): ar.append(ar[-1] + dist(mid[j], mid[(j + 1) % m]))
    for i in range(n if closed else n - 1): al.append(al[-1] + sum(dist(sections[i][j], sections[(i + 1) % n][j]) for j in range(m)) / m)
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(m):
            q = (j + 1) % m; f = bm.faces.new((V[i][j], V[i][q], V[k][q], V[k][j]))
            for l, w in zip(f.loops, ((ar[j], al[i]), (ar[j + 1], al[i]), (ar[j + 1], al[i + 1]), (ar[j], al[i + 1]))): l[uvl].uv = w
    if not closed:
        for on, ring in ((cap0, V[0][::-1]), (cap1, V[-1])):
            if not on: continue
            c = sum((v.co for v in ring), Vector()) / m
            if max((v.co - c).length for v in ring) < 1e-5: continue
            f = bm.faces.new(ring); f.normal_update(); a = max((v.co - c for v in ring), key=lambda q: q.length).normalized(); b = f.normal.cross(a)
            for l in f.loops: d = l.vert.co - c; l[uvl].uv = (d.dot(a), d.dot(b))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return hl.weighted(hl.mesh_obj(name, bm, ctx.mat(mat), parent, at, rot, uv="keep", angle=RAD(angle)))

def soft_box(ctx, name, w, d, h, r, e, mat, parent=None, at=(0, 0, 0), top=None, segs=4, taper=0.0, grain="long"):
    """Standing block with rounded upright edges (r) and rounded upper and lower rim (e). taper: how much narrower it is at the top. at = middle of the underside."""
    top = e if top is None else top; w2, d2 = w - taper, d - taper; R = [(w - 2 * e, d - 2 * e, max(r - e, 0.0005), 0), (w, d, r, 0), (w2, d2, r, h), (w2 - 2 * top, d2 - 2 * top, max(r - top, 0.0005), h)]
    return rc.loft(ctx, name, rc.rounded(R, {1: e, 2: top}, 3), mat, parent, at, "up", cap0=True, cap1=True, segs=segs, grain=grain)

def feet(ctx, pts, r, h, parent, mat="k_rubber_black", z=0.0):
    """Rubber feet, underside at z, in one mesh."""
    return one([hl.lathe("feet", [(0, 0), (r * 0.82, 0), (r, h * 0.35), (r, h), (0, h)], (x, y, z), ctx.mat(mat), None, 16) for x, y in pts], "feet", parent)

def lamp(ctx, name, r, at, parent, group, mat="appliances_led_red", axis="y", part=None):
    """Small signal lamp. Its light group is what the behaviour switches (sys.lights.group)."""
    o = hl.lathe(name, [(r, 0), (r * 0.92, r * 0.30), (r * 0.5, r * 0.46), (0, r * 0.5)], at, ctx.mat(mat), parent, 14, axis=axis)
    return ctx.hs(o, {"part": part or name, "group": group})

# ------------------------------------------------------------------ prints and stains
def prints(ctx, name, items, parent, at=(0, 0, 0), rot=(0, 0, 0)):
    """Prints as one mesh of quads that face -Y, upright. items: (cell, x, y, z, scale[, degrees clockwise]). rot (-90, 0, 0) lays them on their back, readable from the front."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for it in items:
        key, x, y, z, s = it[:5]; a = RAD(-(it[5] if len(it) > 5 else 0)); ca, sa = math.cos(a), math.sin(a); c = ATLAS[key]; u0, v0, u1, v1 = c["uv"]; w, h = c["size"][0] * s / 2, c["size"][1] * s / 2
        f = bm.faces.new([bm.verts.new((x + p * ca - q * sa, y, z + p * sa + q * ca)) for p, q in ((-w, -h), (w, -h), (w, h), (-w, h))])
        for l, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, ctx.mat(PRINT), parent, at, rot, smooth=False, uv="keep")

def wrap(ctx, name, cell, prof, a0, a1, parent, at=(0, 0, 0), n=16, inside=False, lift=0.00025):
    """Print on a body of revolution. prof [(r, z), ...] bottom to top; degrees a0 to a1: 0 looks to -Y, positive to +X. inside: seen from the axis (a stain in a bowl)."""
    u0, v0, u1, v1 = ATLAS[cell]["uv"]; L = [0.0]
    for p, q in zip(prof, prof[1:]): L.append(L[-1] + math.dist(p, q))
    s = -1 if inside else 1; bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = []
    for r, z in prof: V.append([bm.verts.new(((r + s * lift) * math.sin(RAD(a0 + (a1 - a0) * i / n)), -(r + s * lift) * math.cos(RAD(a0 + (a1 - a0) * i / n)), z + (lift if inside else 0))) for i in range(n + 1)])
    for k in range(len(prof) - 1):
        for i in range(n):
            q = [(k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i)]; q = q[::-1] if inside else q; f = bm.faces.new([V[a][b] for a, b in q])
            for l, (a, b) in zip(f.loops, q): l[uvl].uv = (u0 + (u1 - u0) * b / n, v0 + (v1 - v0) * L[a] / L[-1])
    return hl.mesh_obj(name, bm, ctx.mat(PRINT), parent, at, uv="keep", angle=RAD(80))

def crumbs(ctx, parent, seed, w, d, n, at=(0, 0, 0)):
    """Loose crumbs on w x d. Every crumb is a crushed octahedron lying on its lowest corner; more of them on one side, where the bread was taken out."""
    q = random.Random(seed * 31 + 7); bm = bmesh.new()
    for i in range(n):
        s = 0.0006 + 0.0022 * q.random() ** 3; x = w * (q.betavariate(1.6, 2.6) - 0.5); y = d * (q.betavariate(1.5, 1.8) - 0.5); R = Matrix.Rotation(q.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(q.uniform(-0.6, 0.6), 3, "X"); P = [R @ Vector((a * s * q.uniform(0.6, 1.4), b * s * q.uniform(0.6, 1.4), c * s * q.uniform(0.45, 0.9))) for a, b, c in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        lo = min(p.z for p in P); V = [bm.verts.new((p.x + x, p.y + y, p.z - lo + 0.0001)) for p in P]
        for a in range(4): b = (a + 1) % 4; bm.faces.new((V[a], V[b], V[4])); bm.faces.new((V[b], V[a], V[5]))
    return hl.mesh_obj("crumbs", bm, ctx.mat("appliances_crumb"), parent, at, smooth=False)

def patch(ctx, name, mat, prof, a0, a1, parent, at=(0, 0, 0), n=10, lift=0.0004):
    """Strip of a material on a body of revolution (window of a kettle, paper label), outside only, metre UVs. Angles as in wrap."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(((r + lift) * math.sin(RAD(a0 + (a1 - a0) * i / n)), -(r + lift) * math.cos(RAD(a0 + (a1 - a0) * i / n)), z)) for i in range(n + 1)] for r, z in prof]
    for k in range(len(prof) - 1):
        for i in range(n):
            f = bm.faces.new((V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]))
            for l, (a, j) in zip(f.loops, ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i))): l[uvl].uv = (prof[a][0] * RAD((a1 - a0) * j / n), prof[a][1])
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, at, uv="keep", angle=RAD(80))

def radius(prof, z):
    """Radius of an outer line [(r, z), ...] (rising z) at a height."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1 and z1 - z0 > 1e-6: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return prof[-1][0]

def lip(o, z0, z1, pull, width=0.30, drop=0.0):
    """Pulls the rim of a turned vessel out to a pouring lip at -X. z0: where it begins, z1: rim, pull: metres at the rim, width: radians."""
    for v in o.data.vertices:
        k = max(0.0, min((v.co.z - z0) / (z1 - z0), 1.15)); s = math.exp(-(math.atan2(v.co.y, -v.co.x) / width) ** 2) * k * k; v.co.x -= pull * s; v.co.z += drop * s
    o.data.update(); return hl.smooth(o, 45)

def label_deg(cell, r, scale=1.0):
    """Degrees a print takes on a cylinder of radius r."""
    return math.degrees(ATLAS[cell]["size"][0] * scale / r)

# ------------------------------------------------------------------ parts that several machines have
def dial(ctx, r, h, mat="k_plastic_black", line="k_print_white", name="dial", grip=0.0):
    """Turning knob, origin on the panel, axis -Y, pointer up. grip > 0: raised bar across it. Not joined to anything yet."""
    P = [hl.lathe(name, [(r + 0.0012, 0.0008), (r + 0.0012, 0.0022), (r, 0.0034), (r * 0.95, h - 0.0016), (r * 0.90, h - 0.0004), (r * 0.82, h), (0, h)], (0, 0, 0), ctx.mat(mat), None, 40, axis="y")]
    t = h
    if grip: P.append(hl.box(name, (r * 0.36, grip, r * 1.72), (0, -h - grip / 2 + 0.0008, 0), ctx.mat(mat), None, 0.0022, 3)); t = h + grip - 0.0008
    P.append(hl.box(name, (0.0016, 0.0003, r * 0.55), (0, -t - 0.0001, r * 0.52), ctx.mat(line), None, 0)); return one(P, name)

def push_key(ctx, name, w, h, t, at, parent, label, mat="k_plastic_black", cell=None, axis="y", depth=0.0014, r=0.0025, scale=1.0, part=None, feel="button"):
    """Key on a front: rounded cap t proud of the panel, print on it. axis "y" = pressed away from the viewer."""
    P = [rc.loft(ctx, name, rc.rounded([(w, h, r, -0.0012), (w, h, r, t), (w - 0.004, h - 0.004, max(r - 0.002, 0.0006), t)], {1: min(0.0009, t * 0.45)}, 2), mat, None, (0, 0, 0), "front", segs=3)]
    if cell: P.append(prints(ctx, name, [(cell, 0, -t - 0.00022, 0, scale)], None))
    b = one(P, name, parent); b.location = at; ctx.hs(b, {"joint": "press", "axis": axis, "depth": depth, "name": label, "feel": feel, "part": part or name}); return b

def boot(ctx, at, way, parent, r=0.0034, mat="k_rubber_black", length=0.022):
    """Ribbed rubber sleeve where the cord comes out of a machine. way: direction as (x, y, z)."""
    d = Vector(way).normalized(); p = [tuple(Vector(at) + d * (length * i / 6)) for i in range(7)]
    return hl.tube("cord_boot", p, r * 1.0, mat=ctx.mat(mat), parent=parent, n=12, scale=[2.1, 2.1, 1.75, 1.85, 1.45, 1.55, 1.18])

def wire_ring(w, d, r, z, dip=0.0, dip_w=0.5, segs=5):
    """Closed wire around a basket; the front side sinks by `dip` over the middle `dip_w` of its width."""
    out = []; pts = hl.rounded_rect(w, d, r, segs); fine = []
    for i, p in enumerate(pts):                      # the straight front side gets points of its own, otherwise nothing could dip
        q = pts[(i + 1) % len(pts)]; fine.append(p)
        if dip and p[1] < -d / 2 + 1e-6 and q[1] < -d / 2 + 1e-6: fine += [(p[0] + (q[0] - p[0]) * k / 12, p[1]) for k in range(1, 12)]
    for x, y in fine:
        k = 0.0
        if dip and y < -d / 2 + 0.002: t = min(max((abs(x) / (w / 2) - dip_w * 0.72) / (dip_w * 0.42), 0), 1); k = 1 - t * t * (3 - 2 * t)
        out.append((x, y, z - dip * k))
    return out

# ------------------------------------------------------------------ cords
def drape(a, b, z, bow=0.06, seed=0, side=0, loop=0.0, at=0.5, leave=None, r=0.0030):
    """Path of a cord: a = where it leaves the machine (with the direction it leaves in), b = back end of the plug, z = the surface it lies on.
    Falls from a, lies in a loose curve that swings `bow` to one side (side 1 = left of the way to the plug, -1 = right, 0 = by seed), climbs along the wall to the plug. a, b: (x, y, z); a may carry (dx, dy) as 4th and 5th value.
    loop: radius of one loose loop for the length that is too much, on the same side, at the share `at` of the way; where it crosses itself one strand lies on the other.
    leave: (x, y) for a straight plug, whose cord comes out of it away from the wall and then sinks; None: angled plug, the cord goes down."""
    q = random.Random(seed); ax, ay, az = a[:3]; dx, dy = (a[3], a[4]) if len(a) > 4 else (0.0, 1.0); bx, by, bz = b; k = math.hypot(dx, dy) or 1.0; dx, dy = dx / k, dy / k
    foot = Vector((ax + dx * 0.030, ay + dy * 0.030, z)); up = Vector((bx, by, z)); line = up - foot; L = max(line.length, 1e-4); s = 1 if q.random() < 0.5 else -1; s = side or s; side = Vector((-line.y, line.x, 0)) / L; u = line / L
    P = [Vector((ax, ay, az)), Vector((ax + dx * 0.013, ay + dy * 0.013, az - 0.004)), Vector((ax + dx * 0.026, ay + dy * 0.026, z + (az - z) * 0.35)), foot]
    if leave: up += Vector((leave[0], leave[1], 0)) * 0.030; line = up - foot
    if loop:                                                 # x = R sin f + d (f / 2 pi - 1/2), y = R (1 - cos f): crosses itself close to y 0, at about 45 degrees
        m = foot + line * at + side * (s * bow); d = 0.9 * loop; P.append(foot + (m - u * (d / 2 + loop * 0.55) - foot) * 0.5 + side * (s * bow * 0.2))
        for i in range(13):
            f = 2 * math.pi * i / 12; P.append(m + u * (loop * math.sin(f) * (1 + 0.10 * math.sin(f + 1)) + d * (i / 12 - 0.5)) + side * (s * loop * (1 - math.cos(f))) + Vector((0, 0, 2.7 * r * (0, 0.25, 0.9, 1, 0.6)[max(0, i - 8)])))
        P.append(m + (up - m) * 0.62 + side * (s * bow * 0.25))
    else:
        for t, w in ((0.25, 0.75), (0.50, 1.0), (0.74, 0.55)): P.append(foot + line * t + side * (s * bow * w * q.uniform(0.75, 1.25)))
    P.append(up + u * q.uniform(-0.006, 0.006))
    if leave:
        o = Vector((leave[0], leave[1], 0))
        for t, w in ((0.22, 0.036), (0.50, 0.041), (0.76, 0.034)): P.append(Vector((bx, by, z + (bz - z) * t)) + o * w + u * (q.uniform(-0.010, 0.010) * (1 - t)))
        P += [Vector((bx, by, bz - 0.0140)) + o * 0.0230, Vector((bx, by, bz - 0.0025)) + o * 0.0110, Vector((bx, by, bz))]
    else:
        for t in (0.22, 0.50, 0.78): P.append(Vector((bx, by, z + (bz - z) * t)) + u * (q.uniform(-0.010, 0.010) * (1 - t)))
        P += [Vector((bx, by, bz - 0.012)), Vector((bx, by, bz))]
    return [tuple(p) for p in P]

# ------------------------------------------------------------------ resting heights
def low(o):
    """Lowest point of a mesh in the frame of its object."""
    return min(v.co.z for v in o.data.vertices)

def rest(o, z=0.0):
    """Moves the mesh up or down until its lowest point is at z."""
    o.data.transform(Matrix.Translation((0, 0, z - low(o)))); o.data.update(); return o
