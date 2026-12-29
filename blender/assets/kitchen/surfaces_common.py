"""Parts of topic surfaces: eased stone slabs, skins, handmade tiles, the outline of the plaster hood. Local frame as everywhere: front faces -Y.
Stone top z 0.92, tile field starts on it. Assets that belong together share one origin: west things (0.10, 8.00) rot 90, north things (2.90, 11.70) rot 0."""
import sys, math, random
import bpy, bmesh, hl
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
RAD = math.radians
Z0, Z1 = kc.BASE_H, kc.COUNTER_Z
STONE = "surfaces_quartz"
CUTS = {"west_a": (0.30, 1.52), "west_b": (0.30, 1.52), "north_l": (0.95, 2.30), "north_r": (0.55, 0.40), "nook": (1.10, 1.20), "island": (0.70, 1.52)}          # which part of the slab each top is cut from (u, v in metres); the two west pieces continue each other at their seam

# ------------------------------------------------------------------ stone
def outline(spec, seg=5):
    """spec: [(x, y, radius, eased, tag), ...] counter-clockwise. eased belongs to the edge that starts here. radius rounds the corner in plan.
    tag 'L': the eased edge ends here in an inside corner of an L, the next edge goes straight on as a seam."""
    n = len(spec); P, E, tag = [], [], []
    for i, s in enumerate(spec):
        x, y, r, e = s[:4]; t = s[4] if len(s) > 4 else ""
        if r <= 0: P.append(Vector((x, y))); E.append(bool(e)); tag.append(t); continue
        p = Vector((x, y)); a = (Vector(spec[i - 1][:2]) - p).normalized(); b = (Vector(spec[(i + 1) % n][:2]) - p).normalized(); A, B = p + a * r, p + b * r; c = A + b * r
        for k in range(seg + 1):
            th = k / seg * math.pi / 2; P.append(c - b * r * math.cos(th) - a * r * math.sin(th)); E.append(True if k < seg else bool(e)); tag.append("")
    return P, E, tag

def inset(P, E, tag, d):
    n = len(P); out = []
    for i in range(n):
        t0, t1 = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized(); n0, n1 = Vector((t0.y, -t0.x)), Vector((t1.y, -t1.x)); d0, d1 = d if E[i - 1] else 0.0, d if E[i] else 0.0
        if tag[i] == "L": out += [P[i] + t1 * d - n0 * d, P[i] + t1 * d]; continue
        det = n0.x * n1.y - n0.y * n1.x
        if abs(det) < 1e-6: out.append(P[i] - n0 * d0); continue
        a, b = -d0, -d1; out.append(P[i] + Vector(((a * n1.y - b * n0.y) / det, (n0.x * b - n1.x * a) / det)))
    return out

def slab(ctx, name, spec, parent, z0=Z0, z1=Z1, r=0.0018, off=(0, 0), along="x", mat=STONE, mitre=True):
    """Stone with eased edges. The pattern runs over the edge and down the front without a break, as on a mitred slab: the 40 mm edge is built up, a hairline 1 mm below the arris shows it. along: long direction of the raw slab."""
    P, E, tag = outline(spec); k = 1 - math.sqrt(0.5); prof = [(0.0010, z0), (0, z0 + 0.0010)] + ([(0, z1 - r - 0.00130), (0, z1 - r - 0.00100)] if mitre else []) + [(0, z1 - r), (r * k, z1 - r * k), (r, z1)]; line = 2 if mitre else -1
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); base = inset(P, E, tag, 0.0); R = []; info = {}
    for d, z in prof:
        ring = []
        for i, q in enumerate(inset(P, E, tag, d)): v = bm.verts.new((q.x, q.y, z)); info[v] = (base[i], d); ring.append(v)
        R.append(ring)
    EE = [x for i, e in enumerate(E) for x in ((False, bool(e)) if tag[i] == "L" else (bool(e),))]; n = len(R[0]); uv = (lambda x, y: (-y + off[0], x + off[1])) if along == "x" else (lambda x, y: (x + off[0], y + off[1]))
    for ri, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(n):
            j = (i + 1) % n; q = [v for m, v in enumerate((a[i], a[j], b[j], b[i])) if all((v.co - w.co).length > 1e-7 for w in (a[i], a[j], b[j], b[i])[:m])]
            if len(q) < 3: continue
            f = bm.faces.new(q); f.material_index = 1 if ri == line and EE[i] else 0; t = base[j] - base[i]; t = t.normalized() if t.length > 1e-7 else (P[1] - P[0]).normalized(); nn = Vector((t.y, -t.x))
            for l in f.loops: b0, d = info[l.vert]; s = (z1 - l.vert.co.z) - d; l[uvl].uv = uv(b0.x + nn.x * s, b0.y + nn.y * s)
    def cap(ring):
        q = [v for i, v in enumerate(ring) if (v.co - ring[i - 1].co).length > 1e-7]; f = bm.faces.new(q)
        for l in f.loops: l[uvl].uv = uv(l.vert.co.x, l.vert.co.y)
    cap(R[-1]); cap(R[0][::-1]); bm.normal_update()          # without normals a concave outline is triangulated across its cut-out
    flat = [f for f in bm.faces if len(f.verts) > 4]; want = sum(abs(sum(p.co.x * q.co.y - q.co.x * p.co.y for p, q in zip(f.verts, list(f.verts)[1:] + [f.verts[0]]))) / 2 for f in flat)
    got = sum(f.calc_area() for f in bmesh.ops.triangulate(bm, faces=flat)["faces"])
    if abs(got - want) > 1e-4: raise ValueError(f"{name}: triangles cover {got:.4f} m2, the outline {want:.4f} m2")
    return hl.weighted(hl.mesh_obj(name, bm, [ctx.mat(mat), ctx.mat("surfaces_mitre")] if mitre else ctx.mat(mat), parent, uv="keep"))

def seam(ctx, name, a, b, parent, w=0.0006, front=False, r=0.0018):
    """Colour-matched epoxy between two slabs, filled flush: from a to b (x, y) on the top. front: a lies on the front edge, the filling follows its eased arris."""
    A, B = Vector(a), Vector(b); L = (B - A).length; t = (B - A) / L; k = 1 - math.sqrt(0.5); e = 0.00004; z0, z1 = Z0 + 0.0010, Z1 - e
    P = [(0, z0), (L, z0), (L, z1)] + ([(r, z1), (r * k, z1 - r * k), (e, z1 - r)] if front else [(0, z1)])
    o = hl.extrude(name, [(x + (e if front and x == 0 else 0), z) for x, z in P], w, (0, 0, 0), ctx.mat("surfaces_seam"), None, 0, plane="xz"); o.data.transform(Matrix.Translation((A.x, A.y, 0)) @ Matrix.Rotation(math.atan2(t.y, t.x), 4, "Z") @ Matrix.Translation((0, w / 2, 0))); o.parent = parent; return o

# ------------------------------------------------------------------ skins
def rrect(x0, x1, y0, y1, r, seg=6, nx=8, ny=4):
    """Rounded rectangle with subdivided straight sides, counter-clockwise, same number of points for every size."""
    P = []; C = [(x1 - r, y0 + r, -90, (x0 + r, y0), (x1 - r, y0), nx), (x1 - r, y1 - r, 0, (x1, y0 + r), (x1, y1 - r), ny), (x0 + r, y1 - r, 90, (x1 - r, y1), (x0 + r, y1), nx), (x0 + r, y0 + r, 180, (x0, y1 - r), (x0, y0 + r), ny)]
    for cx, cy, a0, A, B, m in C:
        for i in range(1, m): t = i / m; P.append((A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t))
        for i in range(seg + 1): a = RAD(a0 + 90 * i / seg); P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return P

def skin(name, rings, mat, parent=None, cap0=False, cap1=False, closed=True, fn=None, angle=None, uv="box", at=(0, 0, 0), rot=(0, 0, 0), flip=False):
    """Faces between rings of 3D points. closed: every ring is a loop. uv 'box' or a list of (u, v) per ring point."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); R = []; U = {}
    for k, ring in enumerate(rings):
        row = []
        for i, p in enumerate(ring):
            v = bm.verts.new(fn(Vector(p)) if fn else p); row.append(v)
            if uv != "box": U[v] = uv[k][i]
        R.append(row)
    n = len(R[0]); F = []
    for a, b in zip(R, R[1:]):
        for i in range(n if closed else n - 1): j = (i + 1) % n; q = (a[i], a[j], b[j], b[i]); F.append(bm.faces.new(q[::-1] if flip else q))
    if cap0: F.append(bm.faces.new(R[0] if flip else R[0][::-1]))
    if cap1: F.append(bm.faces.new(R[-1][::-1] if flip else R[-1]))
    if uv != "box":
        for f in F:
            for l in f.loops: l[uvl].uv = U[l.vert]
    return hl.weighted(hl.mesh_obj(name, bm, mat, parent, at, rot, uv="box" if uv == "box" else "keep", angle=angle))

def fillet(cx, cz, r, a0, a1, n=5):
    return [(cx + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), cz + r * math.sin(RAD(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def aged(ctx, o, mat="surfaces_brass_dark", h=0.0006, deg=16):
    """Satin brass stays bright, only a line of 0.3 to 0.5 mm along inside corners is darker, where no cloth gets to."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); bm.faces.ensure_lookup_table(); hit = set()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle_signed(0) < -RAD(deg) and e.calc_length() > 1e-6:
            hit.update(f.index for f in e.link_faces if f.calc_area() / e.calc_length() < h)
    bm.free()
    if not hit: return o
    base = [m.name for m in me.materials]; m = ctx.mat(mat); k = base.index(m.name) if m.name in base else len(base)
    if k == len(base): me.materials.append(m)
    for i in hit: me.polygons[i].material_index = k
    return o

# ------------------------------------------------------------------ plaster hood outline (the tiles leave its place free)
HOOD_Z, HOOD_TOP, HOOD_W, HOOD_D, BAND = 1.72, 3.05, 0.600, 0.580, 0.090
def hood_section(z):
    """Half width and depth of the plaster at height z above the floor."""
    s = max(0.0, min(1.0, (z - HOOD_Z - BAND) / 0.74)); q = (1 - s) ** 2.3
    return 0.395 + (HOOD_W - 0.009 - 0.395) * q, 0.300 + (HOOD_D - 0.009 - 0.300) * q

# ------------------------------------------------------------------ handmade tiles
PU, PZ, FACE = 0.2048, 0.07136, 0.0097      # pitch along the wall (one cell of the tile picture), course height, tile face in front of the wall
ATLAS = (4, 12)                              # different tiles in the picture surfaces_tile

def pieces(rects, z0, phase=0.0, hidden=None, pu=PU):
    """Running bond over disjoint rectangles (u0, u1, z0, z1) whose lower edges lie on the courses from z0. Returns the cut pieces and whether their left and right edges are glazed."""
    out = []; lo, hi = min(r[2] for r in rects), max(r[3] for r in rects)
    for k in range(math.floor((lo - z0) / PZ + 0.01), math.ceil((hi - z0) / PZ - 0.01)):
        c0, c1 = z0 + k * PZ, z0 + (k + 1) * PZ; row = []
        for r in rects:
            a, b = max(c0, r[2]), min(c1, r[3])
            if b - a < 0.004: continue
            s = phase + (0.0 if k % 2 else pu / 2); i = math.floor((r[0] - s) / pu); cuts = [r[0]]
            while s + (i + 1) * pu < r[1] - 1e-6: i += 1; cuts.append(s + i * pu) if s + i * pu > r[0] + 1e-6 else None
            cuts.append(r[1]); row += [[p, q, a, b, p > r[0] + 1e-6, q < r[1] - 1e-6] for p, q in zip(cuts, cuts[1:])]
        row.sort(); m = []
        for p in row:            # one uncut tile across two rectangles stays one tile; a rest of some millimetres joins its neighbour
            if m and abs(m[-1][1] - p[0]) < 1e-6 and abs(m[-1][2] - p[2]) + abs(m[-1][3] - p[3]) < 1e-6 and ((not p[4] and not m[-1][5]) or min(p[1] - p[0], m[-1][1] - m[-1][0]) < 0.006): m[-1][1] = p[1]; m[-1][5] = p[5]
            else: m.append(list(p))
        out += [tuple(p) for p in m if not (hidden and hidden(*p[:4]))]
    return out

def grout_y(u, z):
    """Recess of the joint behind the tile face: 0.5 to 1.7 mm, wandering along the wall."""
    return -(FACE - 0.0011 - 0.0006 * max(-1.0, min(1.0, 1.7 * noise.noise(Vector((u * 11, z * 11, 3.7))) + 0.7 * noise.noise(Vector((u * 41, z * 41, 9.1))))))

def tiles(ctx, name, P, parent, seed=1, joint=0.0020):
    """One mesh: every tile has its own size, tilt and place in the tile picture (glaze pool along its edges, clouds, waves), connected to its share of the grout."""
    rnd = random.Random(seed); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); sharp = []; last = []
    for a0, a1, c0, c1, gl, gr in P:
        j = lambda s: rnd.uniform(-s, s); w0, t0 = a1 - a0, c1 - c0; w, t = w0 - joint - rnd.uniform(-0.0004, 0.0005), t0 - joint - rnd.uniform(-0.0004, 0.0005); cu, cz = (a0 + a1) / 2 + j(0.0002), (c0 + c1) / 2 + j(0.0002); rc = 0.0016
        ns, nh = max(1, round(w / 0.105)), 1; X, Z = w / 2, t / 2; dc = [(j(0.00022), j(0.00022), j(0.00012)) for _ in range(4)]; dh = j(0.00022); tx = j(0.0030); tz = rnd.choice((-1, 1)) * rnd.uniform(0.0025, 0.0085); sd = Vector((rnd.uniform(0, 90), rnd.uniform(0, 90), 0))
        L = [(-X + rc, -Z, 1)] + [(-X + w * i / ns, -Z, 0) for i in range(1, ns)] + [(X - rc, -Z, 1), (X, -Z + rc, 1)] + [(X, -Z + t * i / nh, 0) for i in range(1, nh)] + [(X, Z - rc, 1), (X - rc, Z, 1)] + [(X - w * i / ns, Z, 0) for i in range(1, ns)] + [(-X + rc, Z, 1), (-X, Z - rc, 1)] + [(-X, Z - t * i / nh, 0) for i in range(1, nh)] + [(-X, -Z + rc, 1)]
        def warp(x, z, k):       # bilinear jitter of the four corners
            p, q = x / w + 0.5, z / t + 0.5; b = ((1 - p) * (1 - q), p * (1 - q), p * q, (1 - p) * q); return sum(b[i] * dc[i][k] for i in range(4))
        wob = [0 if c else j(0.00016) for _, _, c in L]; R = []
        for d, drop in ((min(0.0070, t * 0.20, w * 0.20), 0.0), (0.0, 0.00095)):
            fx, fz = 1 - d / X, 1 - d / Z; ring = []
            for (x, z, c), o in zip(L, wob):
                x2, z2 = x * fx, z * fz; x2 += o if abs(x) == X else 0; z2 += o if abs(z) == Z else 0
                y = FACE + dh + tx * x2 + tz * z2 + warp(x2, z2, 2) + 0.00012 * noise.noise(Vector((x2 * 17, z2 * 17, 0)) + sd) - drop; ring.append(bm.verts.new((cu + x2 + warp(x2, z2, 0), -y, cz + z2 + warp(x2, z2, 1))))
            R.append(ring)
        # its place in the picture: glazed edges of a cut tile stay glazed edges, its cut edge runs through the middle of the glaze
        n = len(L); cell = rnd.randrange(ATLAS[0] * ATLAS[1])
        while cell in last: cell = rnd.randrange(ATLAS[0] * ATLAS[1])
        last = (last + [cell])[-9:]; fl = rnd.choice((-1, 1)); sx = (PU - w0) / 2 * (0 if gl == gr else 1 if gr else -1); sz = -(PZ - t0) / 2; ou, ov = (cell % ATLAS[0] + 0.5) * PU, (cell // ATLAS[0] + 0.5) * PZ; F = [bm.faces.new(R[0])]
        for a, b in zip(R[1:], R): F += [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
        for f in F:
            f.material_index = 0
            for l in f.loops: l[uvl].uv = (fl * (l.vert.co.x - cu + sx) + ou, fl * (l.vert.co.z - cz + sz) + ov)
        G = []
        for x, z, c in L:
            on_z = abs(z) == Z; gx, gz = cu + x if on_z else (a1 if x > 0 else a0), (c1 if z > 0 else c0) if on_z else cz + z; G.append(bm.verts.new((gx, grout_y(gx, gz), gz)))
        FG = [bm.faces.new((G[i], G[(i + 1) % n], R[-1][(i + 1) % n], R[-1][i])) for i in range(n) if not (L[i][2] and L[(i + 1) % n][2] and abs(L[i][0]) != abs(L[(i + 1) % n][0]))]
        for i in range(n):       # the corner of the joint
            k = (i + 1) % n
            if L[i][2] and L[k][2] and abs(L[i][0]) != abs(L[k][0]):
                gx, gz = a1 if L[i][0] > 0 else a0, c1 if L[i][1] > 0 else c0; v = bm.verts.new((gx, grout_y(gx, gz), gz)); FG += [bm.faces.new((G[i], v, G[k])), bm.faces.new((G[i], G[k], R[-1][k], R[-1][i]))]
        for f in FG:
            f.material_index = 1
            for l in f.loops: l[uvl].uv = (l.vert.co.x, l.vert.co.z)
        sharp += [(R[-1][i], R[-1][(i + 1) % n]) for i in range(n)]
    bm.verts.index_update(); keys = {tuple(sorted((a.index, b.index))) for a, b in sharp}
    o = hl.mesh_obj(name, bm, [ctx.mat("surfaces_tile"), ctx.mat("surfaces_grout")], parent, uv="keep", angle=RAD(70)); me = o.data
    for e in me.edges:
        if tuple(sorted(e.vertices)) in keys: e.use_edge_sharp = True
    hl.split_normals(me); return o

def cove(r=0.0032, n=5, back=0.0016):
    """Section of a tooled silicone bead in an inside corner: (away from the wall face, away from the other face), concave."""
    return [(-back, 0.0001)] + [(r - r * math.sin(RAD(90 * i / n)), r - r * math.cos(RAD(90 * i / n)) + 0.0001) for i in range(n + 1)] + [(-back, r)]
