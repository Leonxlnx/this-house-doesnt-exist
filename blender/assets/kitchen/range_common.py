"""Shared parts of topic range: lofted sheet metal, printed legends, oven cavity, racks, oven door, handle, knob, burner, cast grate.
Used by range_36, wall_oven, microwave. All sizes in metres, fronts face -Y.
"""
import sys, json, math
import bpy, bmesh
import hl
from mathutils import Vector, Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
RAD = math.radians
GEN = hl.ROOT + "/assets-src/generated/b_range/"
ATLAS = json.load(open(GEN + "atlas.json", encoding="utf-8"))
FACE = {"up": Matrix.Identity(4), "front": Matrix.Rotation(RAD(90), 4, "X"), "back": Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))}

# ------------------------------------------------------------------ sheet metal
def tidy(*names):
    """hl.boolean can leave its cutters in the scene: remove the ones made here."""
    for o in [o for o in bpy.data.objects if o.parent is None and o.name.split(".")[0] in names]: hl.delete(o)

def screw(ctx, name, r, at, mat, parent, axis="-y"):
    s = hl.screw(ctx, name, r, at, mat, parent, axis); tidy(name + "a", name + "b"); return s

def small_screw(ctx, name, r, at, mat, parent, axis="-y"):
    """Pan-head screw with a dark cross recess and the dark line of its dimple around the head, for places seen from further away (inside the oven). axis -y or y."""
    v = ctx.mat("range_void"); o = hl.lathe(name, [(r, 0), (r, r * 0.14), (r * 0.93, r * 0.38), (r * 0.70, r * 0.54), (r * 0.34, r * 0.62), (0, r * 0.64)], mat=mat, n=12)
    P = [o, hl.lathe(name, [(r * 1.24, 0), (r * 1.24, 0.00012), (r * 0.90, 0.00016)], mat=v, n=12)] + [hl.box("x", q, (0, 0, r * 0.60), v, None, 0) for q in ((r * 1.05, r * 0.2, r * 0.10), (r * 0.2, r * 1.05, r * 0.10))]
    o = hl.join(P, name); o.data.transform(Matrix.Rotation(RAD(90 if axis == "-y" else -90), 4, "X")); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at; return o

def one_sided(o, way):
    """Drop the faces that look along `way` (local): the back of a sheet nobody can see."""
    w = Vector(way); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(w) > 0.98], context="FACES"); bm.to_mesh(o.data); bm.free(); return hl.weighted(o)

def fil(pts, radii, n=4):
    """Closed 2D polygon with a radius per corner."""
    out = []; m = len(pts)
    for i, p in enumerate(pts):
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        if r <= 0: out.append(p); continue
        P = Vector(p); a = Vector(pts[i - 1]) - P; b = Vector(pts[(i + 1) % m]) - P; la, lb = a.length, b.length; a.normalize(); b.normalize(); ang = a.angle(b)
        d = min(r / math.tan(ang / 2), la * 0.48, lb * 0.48); w = math.sin(ang / 2)
        for k in range(n + 1):
            t = k / n; u0, u1, u2 = (1 - t) ** 2, 2 * w * t * (1 - t), t * t; q = ((P + a * d) * u0 + P * u1 + (P + b * d) * u2) / (u0 + u1 + u2); out.append((q.x, q.y))
    return out

def rounded(rings, b, n=3):
    """Round the corners of a ring profile. b: one radius for all inner rings, or {index: radius}. Rings: (w, h, r, z[, cx, cy])."""
    R = [list(q) + ([0, 0] if len(q) == 4 else []) for q in rings]; out = [R[0]]
    dist = lambda p, q: math.hypot(p[3] - q[3], max(abs(p[0] - q[0]), abs(p[1] - q[1])) / 2)
    for i in range(1, len(R) - 1):
        rad = b.get(i, 0) if isinstance(b, dict) else b; A, P, C = R[i - 1], R[i], R[i + 1]; da, dc = dist(A, P), dist(P, C)
        if rad <= 0 or da < 1e-7 or dc < 1e-7: out.append(P); continue
        ka, kc_ = min(rad, da * 0.48) / da, min(rad, dc * 0.48) / dc
        s = [p + (a - p) * ka for a, p in zip(A, P)]; e = [p + (c - p) * kc_ for c, p in zip(C, P)]
        for k in range(n + 1):
            t = k / n; u0, u1, u2 = (1 - t) ** 2, 1.4142 * t * (1 - t), t * t; q = u0 + u1 + u2; out.append([(x * u0 + p * u1 + y * u2) / q for x, p, y in zip(s, P, e)])
    out.append(R[-1]); return out

def loft(ctx, name, rings, mat, parent=None, at=(0, 0, 0), face="up", cap0=False, cap1=True, segs=4, grain="long", rot=(0, 0, 0), seed=None):
    """Skin through rounded rectangles (w, h, r, z[, cx, cy]). Going up the outside, inwards over the top and down a hole keeps the normals outside.
    face 'front': z grows towards -Y and h is the world height. 'back': z grows towards +Y (x is mirrored)."""
    bm = bmesh.new(); R = []
    for q in rings:
        w, h, r, z, cx, cy = list(q) + ([0, 0] if len(q) == 4 else []); R.append([bm.verts.new((x + cx, y + cy, z)) for x, y in hl.rounded_rect(w, h, max(r, 0.0003), segs)])
    n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap0: bm.faces.new(R[0][::-1])
    if cap1: bm.faces.new(R[-1])
    bmesh.ops.transform(bm, matrix=FACE[face], verts=bm.verts[:])
    return hl.weighted(hl.mesh_obj(name, bm, ctx.mat(mat) if isinstance(mat, str) else mat, parent, at, rot, grain=grain, seed=seed))

def rods(ctx, name, lines, mat, parent=None, at=(0, 0, 0), n=8, caps=True):
    """Many straight wires in one mesh: (p0, p1, r). caps=False where the ends are buried in something."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for p0, p1, r in lines:
        a, b = Vector(p0), Vector(p1); t = (b - a).normalized(); u = t.orthogonal().normalized(); v = t.cross(u); L = (b - a).length
        ring = [[bm.verts.new(c + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r) for i in range(n)] for c in (a, b)]
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((ring[0][i], ring[0][j], ring[1][j], ring[1][i]))
            for l, w in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, L), (i, L))): l[uvl].uv = (w[0] * 2 * math.pi * r / n, w[1])
        for cap in (ring[0][::-1], ring[1]) if caps else ():
            f = bm.faces.new(cap)
            for l in f.loops: l[uvl].uv = (0, 0)
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, at, uv="keep", angle=RAD(60))

def wall(ctx, name, pts, z0, z1, mat):
    """Upright skin around a closed outline (counter-clockwise), without the covers that something else hides."""
    bm = bmesh.new(); lo, hi = ([bm.verts.new((x, y, z)) for x, y in pts] for z in (z0, z1)); n = len(pts)
    for i in range(n): j = (i + 1) % n; bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return hl.mesh_obj(name, bm, ctx.mat(mat), None)

def kick_plate(ctx, root, w, z0, z1, y, t=0.0010, r=0.0014, side=0.20, slot_n=22, baffle=0.0125):
    """Folded steel kick plate in front of the levelling legs: louvred front, tight folds, short returns along both sides, two screws, a matt black baffle behind the louvres. y = front face."""
    h = z1 - z0; hw = w / 2; pitch = 0.0345; slot_n = min(slot_n, int((w - 0.10) / pitch)); M = ctx.mat("range_steel"); rows = [[(u + (i - (slot_n - 1) / 2) * pitch, v + h * 0.60) for u, v in fil([(-0.0125, -0.0026), (0.0125, -0.0026), (0.0125, 0.0026), (-0.0125, 0.0026)], 0.0025, 2)] for i in range(slot_n)]
    P = [hl.extrude("kick", [(-hw + r, 0), (hw - r, 0), (hw - r, h), (-hw + r, h)], t, (0, y + t, z0), M, None, 0, plane="xz", holes=rows, grain="x", seed=6)]; one_sided(P[0], (0, 1, 0))
    for s in (-1, 1):
        a = [(hw - r + r * math.sin(RAD(k * 15)), y + r - r * math.cos(RAD(k * 15))) for k in range(7)]; b = [(hw - r + (r - t) * math.sin(RAD(k * 15)), y + r - (r - t) * math.cos(RAD(k * 15))) for k in range(7)]
        p = a + [(hw, y + side), (hw - t, y + side)] + b[::-1]; p = [(s * u, v) for u, v in p]
        P.append(hl.extrude("kick", p if s > 0 else p[::-1], h, (0, 0, z0), M, None, 0, plane="xy", grain="x", seed=6))
    o = hl.join(P, "kick"); o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0); hl.uv_box(o, "x", 6); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    if baffle: hl.box("kick_baffle", (w - 0.012, 0.0010, h - 0.012), (0, y + baffle, (z0 + z1) / 2), ctx.mat("range_void"), root, 0)
    q = screw(ctx, "kick_screw", 0.0036, (-hw + 0.030, y + 0.0002, z1 - 0.026), ctx.mat("range_screw"), root); hl.copy(q, (hw - 0.030, y + 0.0002, z1 - 0.026)); return o

def slots(ctx, name, rects, parent, mat="range_void", at=(0, 0, 0), t=0.0002):
    """Dark openings that are too small to look into: flat dark plates lying on a surface. rects: (x, y, z, w, d, h)."""
    bm = bmesh.new()
    for x, y, z, w, d, h in rects:
        r = bmesh.ops.create_cube(bm, size=1)["verts"]; bmesh.ops.scale(bm, vec=(w, d, h), verts=r); bmesh.ops.translate(bm, vec=(x, y, z), verts=r)
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, at, smooth=False)

# ------------------------------------------------------------------ print
def prints(ctx, name, items, parent, at=(0, 0, 0), rot=(0, 0, 0), mat="range_print"):
    """Printed legends as one mesh of thin quads facing -Y. items: (cell, x, y, z, scale)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for key, x, y, z, s in items:
        c = ATLAS[key]; u0, v0, u1, v1 = c["uv"]; w, h = c["size"][0] * s / 2, c["size"][1] * s / 2
        f = bm.faces.new([bm.verts.new(p) for p in ((x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h))])
        for l, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, at, rot, smooth=False, uv="keep")

def touch_glass(ctx, name, w, h, r, parent, y, x=0.0, z=0.0, t=0.004, gap=0.0004):
    """One unbroken pane with black print behind it. Its face lies at y, nothing on it is raised. Returns the y where a display belongs: between pane and print."""
    p = hl.extrude(name, hl.rounded_rect(w, h, r, 3), t, (x, y + t, z), ctx.mat("range_glass_inner"), parent, min(0.0005, t * 0.3), 2, plane="xz"); ctx.hs(p, {"pane": "none"})
    b = y + t + 2 * gap; hl.box(name + "_print", (w + 0.0012, gap, h + 0.0012), (x, b + gap / 2, z), ctx.mat("range_frit"), parent, 0); return y + t + gap

def touch_key(ctx, name, cell, label, part, parent, at, size, scale=1.0, depth=0.0003):
    """A key of a touch panel: only ink on the glass, plus a collider as large as the area for the finger. at = middle of the key on the face of the pane."""
    x, y, z = at; b = prints(ctx, name, [(cell, 0, 0, 0, scale)], parent, (x, y - 0.0005, z)); ctx.col(b, (size[0], 0.004, size[1]), (0, 0.0024, 0))
    ctx.hs(b, {"joint": "press", "axis": "y", "depth": depth, "name": label, "feel": "button", "part": part}); return b

# ------------------------------------------------------------------ oven inside
def rack(ctx, root, name, w, d, at, travel, label="oven rack", part=None):
    """Chromed wire rack. Origin: centre, height of the frame rod."""
    r = 0.0032; z = 0.0048; y0, y1 = -d / 2, d / 2
    o = hl.tube(name, [(x, y, 0) for x, y in hl.rounded_rect(w - 2 * r, d - 2 * r, 0.014, 4)], r, mat=ctx.mat("range_rack"), n=8, closed=True)
    n = round(w / 0.0265); xs = [(i - (n - 1) / 2) * (w - 0.042) / (n - 1) for i in range(n)]
    L = [((x, y0 + 0.002, z), (x, y1 - 0.003, z), 0.0017) for x in xs]             # the thin wires need six sides only
    L += [((-w / 2 + 0.004, y, 0.0002), (w / 2 - 0.004, y, 0.0002), 0.0026) for y in (-d * 0.17, d * 0.17)]
    grip = [(-w * 0.36, y0 + 0.004, 0), (-w * 0.33, y0 - 0.0005, -0.0135), (w * 0.33, y0 - 0.0005, -0.0135), (w * 0.36, y0 + 0.004, 0)]
    stop = [(-w / 2 + 0.02, y1 - 0.004, 0), (-w / 2 + 0.024, y1 - 0.002, 0.021), (w / 2 - 0.024, y1 - 0.002, 0.021), (w / 2 - 0.02, y1 - 0.004, 0)]
    hl.join([o, rods(ctx, name, L, "range_rack", n=6), hl.tube(name, grip, 0.0028, mat=ctx.mat("range_rack"), n=8, fillet=0.010), hl.tube(name, stop, 0.0024, mat=ctx.mat("range_rack"), n=6, fillet=0.010)], name)
    o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at
    ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label, "feel": "generic", "part": part or name})
    ctx.col(o, (w, d, 0.009), (0, 0, 0.002)); ctx.col(o, (w, 0.005, 0.024), (0, y1 - 0.002, 0.012))
    return o

def ladders(ctx, root, cw, y0, d, zs, zlo, zhi):
    """Wire rack guides on both side walls. The upper edge of a rung is at z + 0.0024."""
    L = []
    for s in (-1, 1):
        x = s * (cw / 2 - 0.0085); xr = s * (cw / 2 - 0.0142)
        for y in (y0 + 0.05, y0 + d / 2, y0 + d - 0.05): L.append(((x, y, zlo), (x, y, zhi), 0.0026))
        for z in zs: L.append(((xr, y0 + 0.022, z), (xr, y0 + d - 0.02, z), 0.0024)); L.append(((xr, y0 + 0.03, z + 0.0155), (xr, y0 + d - 0.02, z + 0.0155), 0.0019))
        for z in (zlo, zhi):
            for y in (y0 + 0.05, y0 + d - 0.05): L.append(((x, y, z), (s * cw / 2, y, z), 0.0026))
    return rods(ctx, "rack_guides", L, "range_rack", root, n=6)

def lamp(ctx, root, name, at, r=0.030, face="front"):
    """Halogen lamp behind a frosted, pressed glass cover in a satin ring."""
    ax = {"front": "y", "right": "x", "left": "x"}[face]
    a = hl.lathe(name, [(r + 0.0065, 0), (r + 0.0065, 0.0028), (r + 0.0045, 0.0050), (r + 0.0010, 0.0050), (r, 0.0036), (r, 0), (r + 0.0065, 0)], at, ctx.mat("range_rack"), root, 26, axis=ax)
    b = hl.lathe(name + "_glass", [(0, 0.0112), (r * 0.35, 0.0106), (r * 0.65, 0.0088), (r * 0.88, 0.0060), (r, 0.0030)], at, ctx.mat("range_lamp"), root, 26, axis=ax)
    if face == "left":
        for o in (a, b): o.rotation_euler = (0, 0, math.pi)
    return b

def fan_cover(ctx, root, at, r=0.095):
    """Round slotted cover of the convection fan on the back wall."""
    c = hl.circle(r - 0.004, 48); holes = []
    for k, (ra, rb, m, wd) in enumerate(((0.020, 0.052, 12, 0.0065), (0.060, 0.092, 24, 0.0065))):
        for i in range(m):
            a = 2 * math.pi * (i + 0.5 * k) / m; ca, sa = math.cos(a), math.sin(a); ra_, rb_ = ra * r / 0.105, rb * r / 0.105
            holes.append([(ca * u - sa * v, sa * u + ca * v) for u, v in fil([(ra_, -wd / 2), (rb_, -wd / 2), (rb_, wd / 2), (ra_, wd / 2)], wd * 0.45, 1)])
    x, y, z = at; m = ctx.mat("range_porcelain")
    hl.lathe("fan_rim", [(r + 0.004, 0), (r + 0.002, 0.008), (r - 0.0008, 0.0125), (r - 0.0045, 0.014), (r - 0.0045, 0), (r + 0.004, 0)], at, m, root, 48, axis="y")
    one_sided(hl.extrude("fan_cover", c, 0.0014, (x, y - 0.0122, z), m, root, 0, plane="xz", holes=holes), (0, 1, 0))
    hl.cyl("fan_dark", r - 0.005, 0.002, (x, y - 0.001, z), ctx.mat("range_void"), root, 0, 32, axis="y")
    s = small_screw(ctx, "fan_screw", 0.0036, (x, y - 0.0136, z), ctx.mat("range_screw"), root)
    for i in range(3): a = 2 * math.pi * (i / 3 + 0.25); hl.copy(s, (x + math.cos(a) * r * 0.55, y - 0.0136, z + math.sin(a) * r * 0.55))

def cavity(ctx, root, cw, ch, cd, cz, y0, frame, r=0.024, fan_r=0.095):
    """Porcelain oven liner with its front frame. frame: (w, h, centre z) of the front face at y0. Colliders for all five walls."""
    fw, fh, fz = frame
    R = rounded([(fw, fh, 0.002, -0.012, 0, fz), (fw, fh, 0.002, 0, 0, fz), (cw, ch, r, 0, 0, cz), (cw, ch, r, -cd, 0, cz), (cw - 0.12, ch - 0.12, r * 0.5, -cd, 0, cz)], {1: 0.0015, 2: 0.004, 3: 0.022}, 4)
    loft(ctx, "oven_liner", R, "range_porcelain", root, (0, y0, 0), "front", segs=5)
    hl.tube("oven_gasket", [(x, y0 - 0.0028, z + cz) for x, z in hl.rounded_rect(cw + 0.03, ch + 0.03, r + 0.012, 6)], 0.0046, mat=ctx.mat("range_gasket"), parent=root, n=8, closed=True)
    if fan_r: fan_cover(ctx, root, (0, y0 + cd, cz + 0.01), fan_r)
    t = 0.03; yc = y0 + cd / 2
    for s in (-1, 1): ctx.col(root, (t, cd, ch), (s * (cw + t) / 2, yc, cz)); ctx.col(root, (cw, cd, t), (0, yc, cz + s * (ch + t) / 2))
    ctx.col(root, (cw, t, ch), (0, y0 + cd + t / 2, cz))

# ------------------------------------------------------------------ handle and door
def post(ctx, name, so, rc_, pw=0.021, ph=0.024, f=0.0028, mat="range_steel_soft"):
    """Solid handle post from a hairline above the door up to the end cap (a cylinder of radius rc_ along x, axis so in front of the door), with a soft fillet that follows the cap."""
    O = hl.rounded_rect(pw, ph, 0.0052, 4); L = [math.hypot(x, z) for x, z in O]; bm = bmesh.new(); rows = []
    D = lambda z: so - math.sqrt(max(rc_ * rc_ - min(abs(z), rc_ * 0.96) ** 2, 0))
    for out, dep in ((-0.0008, 0.0003), (-0.0002, 0.0005), (0, 0.0011), (0, -f), (f * 0.13, -f * 0.48), (f * 0.45, -f * 0.14), (f, 0.0004)):       # negative depth: measured back from the skin of the cap
        ring = []
        for (x, z), l in zip(O, L): k = 1 + out / l; ring.append(bm.verts.new((x * k, z * k, dep if len(rows) < 3 else D(z * k) + dep)))
        rows.append(ring)
    n = len(O)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.transform(bm, matrix=FACE["front"], verts=bm.verts[:]); return hl.weighted(hl.mesh_obj(name, bm, ctx.mat(mat), None, grain="y"))

def handle(ctx, name, L, parent, at, so=0.052, r=0.0138):
    """Tubular appliance handle: brushed bar, satin end caps on plain solid posts. `at` = point on the door face behind the middle of the bar."""
    P = [hl.cyl(name, r, L - 0.02, (-(L - 0.02) / 2, -so, 0), ctx.mat("range_steel"), None, 0.001, 36, axis="x")]; R = r + 0.0021
    for s in (-1, 1):
        x = s * (L / 2 - 0.0215); e = hl.lathe(name, [(r - 0.001, 0), (r + 0.0012, 0.0004), (R, 0.0015), (R, 0.0402), (R - 0.0006, 0.0419), (R - 0.0021, 0.0433), (R - 0.0050, 0.0440), (0, 0.0443)], (s * (L / 2 - 0.043), -so, 0), ctx.mat("range_steel_turned"), None, 36, axis="x")
        if s < 0: e.rotation_euler = (0, 0, math.pi)
        q = post(ctx, name, so, R); q.location = (x, 0, 0); P += [e, q, hl.extrude(name, hl.rounded_rect(0.0206, 0.0236, 0.0050, 3), 0.0003, (x, -0.00001, 0), ctx.mat("range_void"), None, 0, plane="xz")]          # the dark line where the post meets the door
    o = hl.join(P, name); o.data.transform(Matrix.Translation(o.location)); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at
    ctx.col(parent, (L, 0.030, 0.030), (at[0], at[1] - so, at[2]))
    for s in (-1, 1): ctx.col(parent, (0.03, so, 0.026), (at[0] + s * (L / 2 - 0.0215), at[1] - so / 2, at[2]))
    return o

def oven_door(ctx, root, W, H, pivot, T, win, inner, plug, hz, hl_len, z0=0.0, step=None, border=0.0, label="oven door", max_deg=88, sticker=None):
    """Drop-down oven door, origin = hinge line at the back of the door. Local z runs up from z0, the front face is at y = -T.
    win: (w, h, centre z) of the opening in the steel skin. step: (w, h, lip) of an inner recessed steel frame. border: width of the black print behind the glass.
    inner: (w, h, centre z) of the window in the liner. plug: (w, h, centre z, depth) raised middle of the liner that reaches into the oven."""
    d = hl.empty("oven_door", pivot, root); zc = z0 + H / 2; ww, wh, wz = win; iw, ih, iz = inner; pw, ph, pz, pd = plug; back = -0.0062
    if step:
        sw, sh, lip = step
        R = [(W - 0.016, H - 0.016, 0.003, 0.020, 0, zc), (W, H, 0.003, 0.020, 0, zc), (W, H, 0.003, T, 0, zc), (ww, wh, 0.010, T, 0, wz), (ww - 0.010, wh - 0.010, 0.007, T - lip, 0, wz), (ww - 0.014, wh - 0.014, 0.006, T - lip, 0, wz)]
        skin = loft(ctx, "oven_door_skin", rounded(R, {1: 0.001, 2: 0.0036, 3: 0.0025, 4: 0.0022}, 4), "range_steel", d, face="front", cap1=False, grain="x", segs=5)
        R = [(ww - 0.013, wh - 0.013, 0.006, T - lip - 0.0002, 0, wz), (sw, sh, 0.006, T - lip - 0.0002, 0, wz), (sw - 0.003, sh - 0.003, 0.005, T - lip - 0.0045, 0, wz)]
        loft(ctx, "oven_door_frame", rounded(R, {1: 0.0014}, 3), "range_steel", d, face="front", cap1=False, grain="x", segs=5); gw, gh, gy = sw - 0.001, sh - 0.001, T - lip - 0.0075
    else:
        R = [(W - 0.016, H - 0.016, 0.003, 0.014, 0, zc), (W, H, 0.003, 0.014, 0, zc), (W, H, 0.003, T, 0, zc), (ww, wh, 0.006, T, 0, wz), (ww, wh, 0.006, T - 0.005, 0, wz)]
        skin = loft(ctx, "oven_door_skin", rounded(R, {1: 0.001, 2: 0.0036, 3: 0.001}, 4), "range_steel", d, face="front", cap1=False, grain="x", segs=5); gw, gh, gy = ww - 0.0012, wh - 0.0012, T - 0.0045
    hl.extrude("oven_door_glass", hl.rounded_rect(gw, gh, 0.005, 4), 0.004, (0, -gy + 0.004 - 0.0002, wz), ctx.mat("range_glass_oven"), d, 0.0007, 2, plane="xz")
    bw, bh = gw - 2 * border, gh - 2 * border
    hl.extrude("oven_door_print", [(x, z) for x, z in hl.rounded_rect(gw + 0.012, gh + 0.012, 0.005, 4)], 0.0008, (0, -gy + 0.0056, wz), ctx.mat("range_frit"), d, 0, plane="xz", holes=[hl.rounded_rect(bw, bh, 0.012, 5)])
    depth = gy - 0.006; loft(ctx, "oven_door_tunnel", [(bw + 0.004, bh + 0.004, 0.012, depth, 0, wz), (iw - 0.006, ih - 0.006, 0.008, 0.007 - pd, 0, iz)], "range_void", d, face="front", cap1=False)
    R = [(W - 0.012, H - 0.012, 0.004, -0.024, 0, zc), (W - 0.012, H - 0.012, 0.004, back, 0, zc), (pw, ph, 0.026, back, 0, pz), (pw - 0.016, ph - 0.016, 0.022, pd, 0, pz), (iw, ih, 0.010, pd, 0, iz), (iw - 0.006, ih - 0.006, 0.008, pd - 0.007, 0, iz)]
    loft(ctx, "oven_door_liner", rounded(R, {1: 0.003, 2: 0.004, 3: 0.005, 4: 0.0015}, 3), "range_porcelain", d, face="back", cap1=False, segs=5)
    hl.extrude("oven_door_pane", hl.rounded_rect(iw - 0.004, ih - 0.004, 0.008, 4), 0.004, (0, pd - 0.0035, iz), ctx.mat("range_glass_inner"), d, 0.0006, 2, plane="xz")
    s = small_screw(ctx, "door_screw", 0.0038, (0, pd + 0.0002, 0), ctx.mat("range_screw"), d, "y"); k = 0
    for x in (-iw / 2 - 0.022, 0, iw / 2 + 0.022):
        for z in (iz - ih / 2 - 0.016, iz + ih / 2 + 0.016):
            p = (x, pd - 0.0001, z)
            if k == 0: s.location = p
            else: hl.copy(s, p)
            k += 1
    slots(ctx, "door_vent", [((i - 8.5) * W * 0.05, -T * 0.52, z0 + H, W * 0.032, 0.0042, 0.0003) for i in range(18)], d)
    for sx in (-1, 1): hinge_arm(ctx, d, sx * hinge_x(W, pw))
    handle(ctx, "oven_door_handle", hl_len, d, (0, -T, hz)); ctx.col(d, (W, T - 0.004, H), (0, -T / 2 - 0.002, zc))
    ctx.hs(d, {"joint": "hinge", "axis": "x", "min": 0, "max": max_deg, "name": label, "feel": "oven_door", "part": "oven_door"})
    return d

ARM = (Vector((-0.004, 0.085)), Vector((0.0848, 0.006)), 0.009)      # hinge arm in the closed pose: from the door (y, z from the hinge line) to its hidden end in the body, half height

def hinge_x(W, pw):
    """Middle of a hinge arm, between the raised part of the liner (width pw) and the edge of the door (width W)."""
    return pw / 2 + (W - pw) / 4

def hinge_arm(ctx, door, x, t=0.0064):
    """Steel hinge arm, 18 mm high, folded like a U from 2 mm sheet (dark groove along its upper edge). It is fixed to the door and runs across the quarter circle around the hinge line, so it slides through its slot in the frame when the door closes; open, it stands as a strut between frame and door."""
    a, b, hh = ARM; d = (b - a).normalized(); n = Vector((-d.y, d.x)); a = a - d * 0.010; m = ctx.mat("range_screw")
    p = [a - n * hh, b - n * hh * 0.62, b + n * hh, a + n * hh]; o = hl.extrude("hinge_arm", fil([tuple(q) for q in p], [0, 0.004, 0.005, 0], 2), t, (x - t / 2, 0, 0), m, door, 0.0005, 1, plane="yz")
    c = a + d * 0.047 + n * (hh - 0.0034); hl.box("hinge_lock", (0.0092, 0.0100, 0.0018), (x, c.x, c.y), m, door, 0.0004, 1, rot=(math.degrees(math.atan2(d.y, d.x)), 0, 0))
    g = a + d * 0.030 + n * (hh + 0.0001); L = (b - a).length - 0.040; g = g + d * (L / 2); hl.box("hinge_groove", (0.0026, L, 0.0004), (x, g.x, g.y), ctx.mat("range_void"), door, 0, rot=(math.degrees(math.atan2(d.y, d.x)), 0, 0))
    hl.box("hinge_pocket", (0.0110, 0.0004, 0.0300), (x, -0.0062, 0.0870), ctx.mat("range_void"), door, 0); return o

def hinge_slots(ctx, root, W, pw, y, z):
    """The two slots in the front frame. W, pw as for the door, y = face of the frame, z = hinge line."""
    for s in (-1, 1): hl.box("hinge_slot", (0.0100, 0.0006, 0.0460), (s * hinge_x(W, pw), y - 0.0002, z + 0.0715), ctx.mat("range_void"), root, 0)

# ------------------------------------------------------------------ knobs and burners
def _skin(bm, rows, cap0=False, cap1=False, closed=False):
    """Quads through rows of points (x, y, z). The rows run counter-clockwise as seen from the last one, so the faces look outwards."""
    R = [[bm.verts.new(p) for p in r] for r in rows]; n = len(R[0])
    for a, b in zip(R, R[1:] + (R[:1] if closed else [])):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap0: bm.faces.new(R[0][::-1])
    if cap1: bm.faces.new(R[-1])
    return bm

def knob_mesh(ctx, r=0.0235, h=0.0345, name="knob"):
    """Solid steel knob: turned skirt, 22 mm deep bar grip brushed lengthwise with a polished arris all around its face, dark pointer line. Origin on the panel, axis -Y, pointer up."""
    z0, c, b, rr = 0.0125, 0.0013, r * 0.335, r - 0.0016; steel, void = ctx.mat("range_steel_knob"), ctx.mat("range_void")
    def ring(w, q, z, k=6):          # a circle of radius q cut off at x = -w and x = w
        a = math.asin(min(w / q, 1)); return [(q * math.cos(m + a * (2 * i / k - 1)), q * math.sin(m + a * (2 * i / k - 1)), z) for m in (math.pi / 2, math.pi * 1.5) for i in range(k + 1)]
    w1, q1 = b - 0.0004, rr - 0.0002
    P = [hl.lathe(name, [(r - 0.0012, 0.0012), (r, 0.0022), (r, z0 - 0.0014), (r - 0.0014, z0), (0, z0)], mat=ctx.mat("range_steel_turned"), n=40),
         hl.mesh_obj(name, _skin(bmesh.new(), [ring(b + 0.0034, rr, z0 - 0.0002), ring(b + 0.0014, rr, z0 + 0.0007), ring(b + 0.0004, rr, z0 + 0.0022), ring(b, rr, z0 + 0.0045), ring(w1, q1, h - c)]), steel, None, grain="y", seed=5),
         hl.mesh_obj(name, _skin(bmesh.new(), [ring(w1, q1, h - c), ring(w1 - c * 0.3, q1 - c * 0.3, h - c * 0.3), ring(w1 - c, q1 - c, h)]), ctx.mat("stainless_polished"), None)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ring(w1 - c, q1 - c, h)]); P.append(hl.mesh_obj(name, bm, steel, None, grain="y", seed=5))
    P.append(hl.box("line", (0.0020, r * 0.50, 0.0003), (0, r * 0.60, h + 0.00005), void, None, 0)); P.append(hl.box("line2", (0.0020, 0.0003, (h - z0) * 0.62), (0, rr - 0.00005, z0 + (h - z0) * 0.55), void, None, 0))
    o = hl.join(P, name); o.data.transform(FACE["front"]); return o

def bezel(ctx, name, r, parent, at):
    """Polished collar around a knob, with 1.8 mm of dark between the two."""
    a = hl.lathe(name, [(r + 0.0058, 0), (r + 0.0058, 0.0020), (r + 0.0050, 0.0036), (r + 0.0034, 0.0041), (r + 0.0022, 0.0034), (r + 0.0018, 0.0022), (r + 0.0018, 0.0002)], at, ctx.mat("stainless_polished"), parent, 24, axis="y")          # 24 sides: 0.25 mm inside the circle
    return hl.join([a, hl.lathe(name, [(r + 0.0021, 0), (r + 0.0021, 0.0003), (0, 0.0003)], at, ctx.mat("range_void"), parent, 24, axis="y")], name)

def ports_of(R):
    """Number of flame slots of a burner ring, one every 8.5 mm."""
    return 2 * round(R * 2 * math.pi / 0.0085 / 2)

def burner(ctx, name, R):
    """Sealed burner on z = 0: aluminium cup, closed brass band with 1.4 mm flame slots, enamelled cap, igniter and flame sensor. Middle of the slots at z 0.0142."""
    n = ports_of(R); w = 2 * math.pi / n; k = 0.0007 / R; ring = []
    for i in range(n):
        for t, q in ((-k, R - 0.0036), (k, R - 0.0036), (k, R), (w / 2, R), (w - k, R)): ring.append((q * math.cos(i * w + t), q * math.sin(i * w + t)))
    brass = ctx.mat("range_brass")
    P = [hl.lathe(name, [(R + 0.0170, 0), (R + 0.0166, 0.0022), (R + 0.0110, 0.0042), (R + 0.0066, 0.0050), (R + 0.0053, 0.0096), (R - 0.0020, 0.0103)], mat=ctx.mat("range_alu"), n=40),
         hl.lathe(name, [(R + 0.0004, 0.0099), (R + 0.0005, 0.0110), (R, 0.0117), (R - 0.0044, 0.0118)], mat=brass, n=40), wall(ctx, name, ring, 0.0117, 0.0166, "range_brass_hot"),
         hl.lathe(name, [(R + 0.0002, 0.0164), (R + 0.0010, 0.0172), (R + 0.0011, 0.0186), (R + 0.0002, 0.0200), (R - 0.0030, 0.0208)], mat=brass, n=40),
         hl.lathe(name, [(R - 0.0034, 0.0204), (R - 0.0012, 0.0214), (R - 0.0008, 0.0232), (R - 0.0022, 0.0252), (R - 0.0075, 0.0268), (R * 0.60, 0.0274), (R * 0.56, 0.0269), (0, 0.0277)], mat=ctx.mat("range_cap"), n=32)]
    for a, tip in ((205, True), (155, False)):
        x, y = (R + 0.0098) * math.cos(RAD(a)), (R + 0.0098) * math.sin(RAD(a))
        if tip:
            P.append(hl.lathe(name, [(0.0042, 0.003), (0.0042, 0.006), (0.0030, 0.0068), (0.0030, 0.0158), (0.0024, 0.0168), (0, 0.0168)], (x, y, 0), ctx.mat("range_insulator"), None, 12))
            P.append(hl.cyl(name, 0.0009, 0.0036, (x, y, 0.0166), ctx.mat("range_screw"), None, 0.0002, 8))
        else: P.append(hl.lathe(name, [(0.0036, 0.003), (0.0036, 0.0085), (0.0021, 0.0092), (0.0021, 0.0168), (0.0013, 0.0182), (0, 0.0184)], (x, y, 0), brass, None, 10))
    return hl.join(P, name)

def _section(o, t, w, zt, zb, rt=0.0020, draft=0.09):
    """Cross-section of a cast bar at point o, square to its direction t: flat top w wide with rounded edges, sides leaning out downwards."""
    s = Vector((-t.y, t.x, 0)); h = w / 2; r = min(rt, h * 0.9, (zt - zb) * 0.6); e = (zt - zb) * draft; k = r * 0.293
    return [tuple(Vector((o.x, o.y, z)) + s * u) for u, z in ((-h - e, zb), (h + e, zb), (h, zt - r), (h - k, zt - k), (h - r, zt), (-h + r, zt), (-h + k, zt - k), (-h, zt - r))]

def _bar(bm, a, b, rows, **kw):
    """Cast bar from a towards b (x, y). rows: (distance from a, width of the top, z of the top, z of the underside)."""
    A, B = Vector((*a, 0)), Vector((*b, 0)); t = (B - A).normalized(); _skin(bm, [_section(A + t * q, t, w, zt, zb, **kw) for q, w, zt, zb in rows], True, True)

def grate(ctx, name, hx, hy, cells, top=0.054, bar=0.0125, high=0.017):
    """One cast-iron grate section, half sizes hx, hy, on six feet with rubber pads on z = 0. cells: y of the burner centres. Straight bars with a constant 2 mm edge, thickened roots, round finger tips.
    The fingers lie 0.4 mm lower than the frame, so no two faces share a plane where they meet."""
    bm = bmesh.new(); zb = top - high; e = bar / 2 + 0.001; X, Y = hx - e, hy - e; cols = []
    ring = [Vector((x, y, 0)) for x, y in hl.rounded_rect(2 * X, 2 * Y, 0.008, 3)]; m = len(ring); _skin(bm, [_section(p, (ring[(i + 1) % m] - ring[i - 1]).normalized(), bar, top, zb) for i, p in enumerate(ring)], closed=True)
    for s in (-1, 1): cols += [((s * X, -Y - e), (s * X, Y + e), bar), ((-X, s * Y), (X, s * Y), bar)]
    _bar(bm, (-X, 0), (X, 0), [(0, bar * 0.95, top - 0.0002, zb), (2 * X, bar * 0.95, top - 0.0002, zb)]); cols.append(((-X, 0), (X, 0), bar))
    def finger(a, b, root=0.0255, w0=0.0150, w1=0.0092):
        L = math.dist(a, b); T = top - 0.0004; u = top - 0.0118
        _bar(bm, a, b, [(0, root, T, zb), (0.0075, root * 0.90, T, zb), (0.0120, root * 0.70, T, zb), (0.0200, w0, T, zb), (L - 0.0030, w1, T, u), (L - 0.0009, w1 - 0.0018, T - 0.0007, u + 0.0004), (L, w1 - 0.0050, T - 0.0026, u + 0.0016)]); cols.append((a, b, (w0 + w1) / 2))
    for yc in cells:
        ya, yb = (0, Y) if yc > 0 else (-Y, 0); tip = 0.031
        for a, b in (((-X, yc), (-tip, yc)), ((X, yc), (tip, yc)), ((0, ya), (0, yc - tip)), ((0, yb), (0, yc + tip))): finger(a, b)
        for sx in (-1, 1):
            for yy in (ya, yb): c = Vector((sx * X, yy)); m_ = Vector((0, yc)); t = (m_ - c).normalized(); finger(tuple(c + t * 0.0062), tuple(m_ - t * 0.056), 0.0236, 0.0136, 0.0086)            # starts a little inside, so that its wide root stays within the frame
    feet = [(sx * (X - 0.0025), y) for sx in (-1, 1) for y in (-Y + 0.006, 0, Y - 0.006)]
    for x, y in feet: _bar(bm, (x, y - 0.010), (x, y + 0.010), [(0, 0.0090, zb + 0.004, 0.0024), (0.020, 0.0090, zb + 0.004, 0.0024)], rt=0.0004, draft=-0.02)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = hl.weighted(hl.mesh_obj(name, bm, ctx.mat("range_iron"), None)); o = hl.join([o, slots(ctx, name, [(x, y, 0.0014, 0.0105, 0.0185, 0.0022) for x, y in feet], None, "rubber_black")], name)
    o["cols"] = [v for a, b, w in cols for v in (*a, *b, w)]; return o

def grate_cols(ctx, g, parent, at, top=0.054):
    """Box colliders under the bars of a grate."""
    v = list(g["cols"])
    for i in range(0, len(v), 5):
        ax, ay, bx, by, w = v[i:i + 5]; L = math.hypot(bx - ax, by - ay); ctx.col(parent, (L, w, 0.018), (at[0] + (ax + bx) / 2, at[1] + (ay + by) / 2, at[2] + top - 0.009), (0, 0, math.degrees(math.atan2(by - ay, bx - ax))))
