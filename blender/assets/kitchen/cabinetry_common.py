"""Parts of topic cabinetry on top of kitchen_common: painted shaker fronts cut from one solid, doors that swing like on concealed hinges, dovetailed
drawers and trays, tall carcases, strip lights, panelling, mouldings, boards with end grain, lofted buckets. Local frame as everywhere: front faces -Y."""
import sys, math, random
import bpy, bmesh, hl
from mathutils import Matrix, Vector, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
RAD = math.radians
T, G, S, KICK = kc.FRONT_T, kc.GAP, kc.STUD, kc.KICK_H
WHITE, GREEN, WOOD, BRASS, OAK, OAK_END = "cabinetry_white", "cabinetry_green", "cabinetry_maple", "k_brass", "oak_cabinet", "cabinetry_oak_end"
VENEER, WOOD_END, NICKEL, CAULK = "cabinetry_veneer", "cabinetry_maple_end", "cabinetry_nickel", "cabinetry_caulk"
ALIAS = {"k_cab_white": WHITE, "cabinet_white": WHITE, "k_cab_green": GREEN, "cabinet_green": GREEN, "k_maple": WOOD}
ACCENT = "f1_kitchen_accent"
TALL_TOP, TALL_LINE, TALL_D = 2.52, 1.84, 0.66      # south run: top, joint between lower and upper fronts, depth with fronts
TF = -TALL_D / 2 + T                                # y of the carcase front edge of a tall unit (origin = centre of the footprint)
RAIL = 0.0575                                       # width of stiles and rails
LIGHT_RAIL = 0.052                                  # height of the rail under the wall cabinets: hides the top tile course from standing eyes

INNER = {WHITE: "cabinetry_white_in", GREEN: "cabinetry_green_in"}          # the same paint one tone deeper: the shadow in the corner of a routed field (materials/e_shapes.json)
def deep(mat):
    """Paint for the corners of a field, or None where the material has none. mat: a Blender material."""
    import mats
    n = mat.name.split(".")[0] if mat is not None else ""; n = n[:-2] if n[-2:] in ("_b", "_c") else n; n = INNER.get(n); return mats.get(n) if n and n in mats.defs() else None

def paint(ctx, mat, *key):
    """Paint of one front. With a key every front gets one of three tones that lie 1 to 2 percent apart, as sprayed parts do."""
    m = ALIAS.get(mat, mat); return ctx.mat(m + ("", "_b", "_c")[hl.stable(*key) % 3] if key and m in (WHITE, GREEN) else m)

def shared(key, make):
    """Object on a mesh that is built once per file. make() returns a finished object at the origin without parent."""
    me = bpy.data.meshes.get(key)
    if me is None: o = make(); hl.update(); o.data.transform(hl.world(o)); o.matrix_basis = Matrix.Identity(4); o.data.name = key; o.name = key; return o
    return hl.link(bpy.data.objects.new(key, me))

def put(o, at, parent, rot=(0, 0, 0)):
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at; o.rotation_euler = [RAD(r) for r in rot]; return o

# ------------------------------------------------------------------ fronts: one closed solid with routed fields, rounded arrises and exact normals
_K = 1 - math.sqrt(0.5); _S = ((1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (-1, 0), (0, -1), (0, -1))
class _Solid:
    """Builds in (x, z, depth) with depth 0 at the back and t at the front; every vertex carries its own normal, faces are turned to fit them."""
    def __init__(s): s.bm = bmesh.new(); s.N = {}; s.dark = []
    def ring(s, r, inset, c, d, side, face):
        """Rectangle r = (x0, x1, z0, z1) drawn in by inset, corners cut by c, at depth d. side/face: parts of the normal along the wall (+ = away from the middle) and along the depth."""
        x0, x1, y0, y1 = r[0] + inset, r[1] - inset, r[2] + inset, r[3] - inset; P = ((x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c), (x0 + c, y0), (x1 - c, y0)); R = []
        for (x, y), (a, b) in zip(P, _S): v = s.bm.verts.new((x, y, d)); s.N[v] = Vector((a * side, b * side, face)).normalized(); R.append(v)
        return R
    def circle(s, x, y, r, d, side, face, n=20):
        R = []
        for i in range(n): a = 2 * math.pi * i / n; v = s.bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), d)); s.N[v] = Vector((math.cos(a) * side, math.sin(a) * side, face)).normalized(); R.append(v)
        return R
    def skin(s, rings):
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)): j = (i + 1) % len(a); s.bm.faces.new((a[i], a[j], b[j], b[i]))
    def cap(s, r): s.bm.faces.new(r)
    def flat(s, loops):
        """Plane face with holes."""
        if len(loops) == 1: return s.cap(loops[0])
        E = []
        for L in loops:
            for i in range(len(L)): a, b = L[i], L[(i + 1) % len(L)]; E.append(s.bm.edges.get((a, b)) or s.bm.edges.new((a, b)))
        bmesh.ops.triangle_fill(s.bm, use_beauty=True, use_dissolve=False, edges=E, normal=(0, 0, 1))
    def finish(s, name, mat, parent, at, rot, seed):
        bm = s.bm; bm.verts.index_update(); N = [s.N[v] for v in bm.verts]; bm.normal_update()
        for f in bm.faces:
            q = Vector((0, 0, 0))
            for v in f.verts: q += N[v.index]
            if f.normal.dot(q) < 0: f.normal_flip()
        low = deep(mat) if s.dark else None
        if low:
            for f in s.dark: f.material_index = 1
        M = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:]); bm.normal_update(); hl._uv_box(bm, "z", seed); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.normals_split_custom_set_from_vertices([(M.to_3x3() @ n) for n in N]); me.materials.append(mat); me.materials.append(low) if low else None; o = bpy.data.objects.new(name, me); hl.link(o); return put(o, at, parent, rot)

def panel(name, w, h, mat, parent=None, at=(0, 0, 0), rot=(0, 0, 0), front=(), back=(), through=(), cups=(), t=T, rec=0.0070, rec_back=0.0055, arris=0.0018, inner=0.0009, dx=0.0, dz=0.0, seed=0):
    """Board in the XZ plane, back at y=0, face at y=-t. front/back: routed fields (x0, x1, z0, z1) on each side, through: openings, cups: 35 mm bores in the back.
    Arrises rounded with `arris`, the inner edge of a field with `inner`, a thin line of paint fills the inside corner."""
    s = _Solid(); R = (dx - w / 2, dx + w / 2, dz - h / 2, dz + h / 2); a, e, f = arris, inner, 0.0006; k = _K
    b2, b1, b0 = s.ring(R, a, 0.0004, 0, 0, -1), s.ring(R, a * k, 0.0008, a * k, 1, -1), s.ring(R, 0, 0.0011, a, 1, 0)
    f0, f1, f2 = s.ring(R, 0, 0.0011, t - a, 1, 0), s.ring(R, a * k, 0.0008, t - a * k, 1, 1), s.ring(R, a, 0.0004, t, 0, 1); s.skin([b2, b1, b0, f0, f1, f2])
    def field(r, d, sg, deep):                            # d: depth of the face, sg: +1 front, -1 back
        q = [s.ring(r, -e, 0.0006, d, 0, sg), s.ring(r, -e * k, 0.0005, d - sg * e * k, -1, sg), s.ring(r, 0, 0.0004, d - sg * e, -1, 0), s.ring(r, 0, 0.0004, d - sg * (deep - f), -1, 0), s.ring(r, f, 0.0004, d - sg * deep, 0, sg)]; s.skin(q); z = d - sg * deep; L = min(r[1] - r[0], r[3] - r[2])
        if sg > 0 and L > 0.06:                           # what the light map cannot hold: 3 mm of shadow along the stiles, 6 mm under the upper rail, 2 mm on the lower one
            e2 = s.ring((r[0] + 0.0036, r[1] - 0.0036, r[2] + 0.0026, r[3] - 0.0066), 0, 0.0006, z, 0, sg); n0 = set(s.bm.faces); s.skin([q[-1], e2]); s.dark += [k for k in s.bm.faces if k not in n0]; s.cap(e2)
        else: s.cap(q[-1])
        return q[0]
    F = [field(r, t, 1, rec) for r in front]; B = [field(r, 0, -1, rec_back) for r in back]
    for r in through:
        q = [s.ring(r, -e, 0.0006, t, 0, 1), s.ring(r, -e * k, 0.0005, t - e * k, -1, 1), s.ring(r, 0, 0.0004, t - e, -1, 0), s.ring(r, 0, 0.0004, e, -1, 0), s.ring(r, -e * k, 0.0005, e * k, -1, -1), s.ring(r, -e, 0.0006, 0, 0, -1)]; s.skin(q); F.append(q[0]); B.append(q[-1])
    for x, z in cups: B.append(s.circle(x, z, 0.0172, 0, 0, -1)); w0, w1 = s.circle(x, z, 0.0172, 0, -1, 0), s.circle(x, z, 0.0172, 0.0122, -1, 0); s.skin([w0, w1]); s.cap(s.circle(x, z, 0.0172, 0.0122, 0, -1))
    s.flat([f2] + F); s.flat([b2] + B); return s.finish(name, mat, parent, at, rot, seed)

def front(ctx, name, w, h, mat, at=(0, 0, 0), parent=None, origin="center", rail=RAIL, cups=(), key=None):
    """Shaker door or drawer front with a stepped back, pivot as hl.shaker_front: back at y=0, mid height, x=0 at the centre or at the hinge edge."""
    dx = {"center": 0, "left": w / 2, "right": -w / 2}[origin]; r = min(rail, w * 0.3, h * 0.3); q = (dx - w / 2 + r, dx + w / 2 - r, -h / 2 + r, h / 2 - r); key = key if key is not None else (name, round(w * 1e4), round(h * 1e4))
    return panel(name, w, h, paint(ctx, mat, *key), parent, at, front=(q,), back=(q,), cups=cups, dx=dx, seed=hl.stable(*key))

def screw(ctx, r=0.004, mat=NICKEL):
    """Pan head with a cross recess, looks along +Z from the origin."""
    def make():
        h = r * 0.52; o = hl.lathe("screw", [(0, h), (r * 0.66, h * 0.86), (r, 0)], mat=ctx.mat(mat), n=8); d = ctx.mat("cabinetry_slot"); e = h * 0.985
        return hl.join([o, patches("screw", [[(-a, -b, e), (a, -b, e), (a, b, e), (-a, b, e)] for a, b in ((r * 0.52, r * 0.10), (r * 0.10, r * 0.52))], d, None)], "screw")
    return shared(f"cab_screw_{r * 1e4:.0f}_{mat}", make)

def pull(ctx, name, length, at, parent, vertical=False, mat=BRASS):
    """Aged-brass bar pull: domed ends, two posts on 13.5 mm feet."""
    r, so, m, L = 0.0052, 0.034, ctx.mat(mat), length
    def make():
        P = [hl.lathe(name, [(0, 0), (r * 0.78, 0.0003), (r, 0.0018), (r, L - 0.0018), (r * 0.78, L - 0.0003), (0, L)], (-L / 2, -so, 0), m, None, 16, axis="x")]
        for s in (-1, 1): P.append(hl.lathe(name, [(0.00675, 0), (0.00675, 0.0011), (0.0046, 0.0021), (0.0042, 0.0034), (0.0042, so - 0.0010)], (s * (L / 2 - min(0.018, L * 0.2)), 0, 0), m, None, 12, axis="y"))
        o = hl.join(P, name); o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0)
        if vertical: o.data.transform(Matrix.Rotation(RAD(90), 4, "Y"))
        return o
    o = put(shared(f"cab_pull_{L * 1e4:.0f}{'v' if vertical else 'h'}_{mat}", make), at, parent); o.name = name; return o

# ------------------------------------------------------------------ small tools
def shift(o, v):
    """Move geometry and children of `o` relative to its pivot."""
    if o.data.users > 1: o.data = o.data.copy()
    o.data.transform(Matrix.Translation(v))
    for c in o.children: c.location = Vector(c.location) + Vector(v)

def settle(o, at, parent, rot=(0, 0, 0)):
    """After hl.join of loose parts: bake the first part's offset, then hang the object under parent."""
    o.data.transform(Matrix.Translation(o.location)); return put(o, at, parent, rot)

def even(P, n):
    """n points at equal distances along a closed outline (so that straight sides can fold)."""
    L = [0.0]
    for a, b in zip(P, P[1:] + P[:1]): L.append(L[-1] + math.dist(a, b))
    out = []; k = 0; Q = P + P[:1]
    for i in range(n):
        s = L[-1] * i / n
        while L[k + 1] < s: k += 1
        t = (s - L[k]) / max(L[k + 1] - L[k], 1e-9); out.append((Q[k][0] + (Q[k + 1][0] - Q[k][0]) * t, Q[k][1] + (Q[k + 1][1] - Q[k][1]) * t))
    return out

def loft(name, secs, mat, parent, at=(0, 0, 0), seg=5, cap0=True, cap1=True, fn=None, closed=True, rot=(0, 0, 0), n=0):
    """Rounded-rectangle sections [(w, d, r, z), ...] skinned in order (up outside, over the rim, down inside). fn(k, i, co) -> co deforms."""
    bm = bmesh.new(); R = []
    for k, (w, d, r, z) in enumerate(secs):
        R.append([bm.verts.new(fn(k, i, Vector((x, y, z))) if fn else (x, y, z)) for i, (x, y) in enumerate(even(hl.rounded_rect(w, d, r, seg), n) if n else hl.rounded_rect(w, d, r, seg))])
    n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap0: bm.faces.new(R[0][::-1])
    if cap1: bm.faces.new(R[-1])
    if closed and cap0 and cap1: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return hl.weighted(hl.mesh_obj(name, bm, mat, parent, at, rot))

def rods(name, segs, r, mat, parent, n=6):
    """Many straight wires in one mesh, open ends (they end in other wires). segs: [(p, q)]."""
    bm = bmesh.new(); N = []
    for p, q in segs:
        p, q = Vector(p), Vector(q); t = (q - p).normalized(); u = t.orthogonal().normalized(); v = t.cross(u); A, B = [], []
        for i in range(n):
            a = 2 * math.pi * i / n; d = u * math.cos(a) + v * math.sin(a); N += [d, d]; A.append(bm.verts.new(p + d * r)); B.append(bm.verts.new(q + d * r))
        for i in range(n): j = (i + 1) % n; bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.normal_update(); hl._uv_box(bm, "z"); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); return hl.link(o, parent)

def patches(name, quads, mat, parent, at=(0, 0, 0)):
    """Flat inlays (end grain, joints): each quad as four points, seen from the side its winding shows."""
    bm = bmesh.new()
    for q in quads: bm.faces.new([bm.verts.new(p) for p in q])
    return hl.mesh_obj(name, bm, mat, parent, at, smooth=False)

def dovetails(name, x, sx, y0, t, z0, h, mat, parent, face=None):
    """Dovetail joint at the front corner of a box: end grain of the pins on the outer side (x, looking to sx), and with face = y of the front
    the ends of the tails on the front board. y0..y0+t: thickness of the front board, z0..z0+h: height."""
    n = max(2, round(h / 0.027)); p = h / n; e = 0.00016; Q = []; k = t * 0.16; a = 0.0052
    for i in range(n + 1):                                 # pins: slim at the end of the board, wider inside, half ones at the edges
        zc = z0 + i * p; lo0, hi0, lo1, hi1 = [min(max(zc + d, z0 + 0.0008), z0 + h - 0.0008) for d in (-a / 2, a / 2, -a / 2 - k, a / 2 + k)]; X = x + sx * e
        q = [(X, y0, lo0), (X, y0 + t, lo1), (X, y0 + t, hi1), (X, y0, hi0)]; Q.append(q if sx > 0 else q[::-1])
        if face is not None and i < n:
            zl, zh = z0 + i * p + a / 2 + (0.0008 if i == 0 else 0), z0 + (i + 1) * p - a / 2; xa, xb = sorted((x - sx * 0.0006, x - sx * t)); Q.append([(xa, face - e, zl), (xb, face - e, zl), (xb, face - e, zh), (xa, face - e, zh)])
    return patches(name, Q, mat, parent)

def staves(o, axis, cuts, seed=0, end_axis=None, end_mat=None, end_cos=0.72, alt=None):
    """Turn a one-piece wooden thing into a glue-up: cut the faces at `cuts` along `axis` and give every stave its own piece of the texture.
    end_axis/end_mat: faces that look along the grain get the end-grain material, every stave another log (four fields of 0.24 m in the sheet).
    alt: other woods (one or a list) mixed in, never the same twice in a row."""
    k = "xyz".index(axis); bm = bmesh.new(); bm.from_mesh(o.data); n = Vector([1.0 if i == k else 0.0 for i in range(3)])
    for c in cuts: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=n * c, plane_no=n)
    uv = bm.loops.layers.uv["UVMap"]; r = random.Random(seed); off = [(r.uniform(0, 5), r.uniform(0, 5)) for _ in range(len(cuts) + 1)]; bm.normal_update(); alt = [] if alt is None else alt if isinstance(alt, (list, tuple)) else [alt]
    pick = lambda n, last: r.choice([q for q in range(n) if q != last or n == 1]); wood, log = [pick(len(alt) + 1, -1)], [pick(4, -1)]
    for _ in cuts: wood.append(pick(len(alt) + 1, wood[-1])); log.append(pick(4, log[-1]))
    e = "xyz".index(end_axis) if end_axis else None
    if end_mat is not None: o.data.materials.append(end_mat)
    n0 = len(o.data.materials) - 1
    for q in alt: o.data.materials.append(q)
    side = lambda f: sum(1 for c in cuts if f.calc_center_median()[k] > c); ends = {}; is_end = lambda f: abs(f.normal[e]) > (end_cos if end_cos else max(abs(f.normal[j]) for j in range(3) if j != e))
    if e is not None:
        a = [j for j in range(3) if j != e]
        for f in bm.faces:
            if is_end(f): ends.setdefault(side(f), []).extend([(l.vert.co[a[0]], l.vert.co[a[1]]) for l in f.loops])
        for i, P in ends.items():                     # middle of the stave's end -> middle of its field, moved a little as far as there is room
            lo, hi = [min(p[j] for p in P) for j in (0, 1)], [max(p[j] for p in P) for j in (0, 1)]; g = [max(0.0, 0.112 - (hi[j] - lo[j]) / 2) for j in (0, 1)]
            ends[i] = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.12 + 0.24 * (log[i] % 2) + r.uniform(-g[0], g[0]) * 0.6, 0.12 + 0.24 * (log[i] // 2) + r.uniform(-g[1], g[1]) * 0.6, r.choice((-1, 1)))
    for f in bm.faces:
        i = side(f)
        if e is not None and is_end(f):
            f.material_index = 1; cx, cz, u, v, m = ends[i]
            for l in f.loops: l[uv].uv = ((l.vert.co[a[0]] - cx) * m + u, l.vert.co[a[1]] - cz + v)
        else:
            if wood[i]: f.material_index = n0 + wood[i]
            for l in f.loops: l[uv].uv = (l[uv].uv[0] + off[i][0], l[uv].uv[1] + off[i][1])
    me = bpy.data.meshes.new(o.data.name); bm.to_mesh(me); bm.free()
    for m in o.data.materials: me.materials.append(m)
    o.data = me; return hl.smooth(o)

def board(ctx, name, size, at, parent, grain="x", mat=OAK, cuts=(), seed=0, bev=0.002, segs=3):
    """Solid oak board: glued from staves along the cross axis, end grain on both ends."""
    o = hl.box(name, size, at, ctx.mat(mat), parent, bev, segs, grain=grain, seed=seed); cross = "y" if grain == "x" else "x"
    return staves(o, cross, cuts, seed + 5, grain, ctx.mat(OAK_END))

# ------------------------------------------------------------------ hinges, doors
CUP_X = 0.0235                                      # middle of the 35 mm cup from the hinge edge of the door
def hinge_heights(h): return (-h / 2 + 0.09, h / 2 - 0.09) if h < 1.2 else (-h / 2 + 0.1, 0, h / 2 - 0.1)

def _cup(ctx, s, short):
    """Door half of a concealed hinge: pressed cup with its flange and two screws, and the link that comes out of it. Origin: middle of the cup on
    the inside of the door, +Y = into the room, the hinge edge lies towards -s."""
    m = ctx.mat(NICKEL)
    def make():
        n = 16; O = []
        for i in range(n):                                # outline: ring around the cup, joined with the plate that carries the screws
            a = 2 * math.pi * i / n; c, z = math.cos(a), math.sin(a); q = 0.0194
            for w0, w1, hh, r in ((-0.0045, 0.0165, 0.0305, 0.0),):      # plate, x from w0 to w1, half height hh
                tx = (w1 if c > 0 else w0) / c if abs(c) > 1e-6 else 1e9; tz = hh / abs(z) if abs(z) > 1e-6 else 1e9; tx = tx if tx > 0 else 1e9; p = min(tx, tz); q = max(q, min(p, 0.0315))
            O.append((c * q, z * q))
        P = [hl.extrude("cup", O, 0.0012, (0, 0, 0), m, None, 0, holes=(hl.circle(0.0158, 12),)),          # sheet of 1.2 mm behind a door: plain edges; the outer skin of the cup sits in its bore
             hl.lathe("cup", [(0, -0.0110), (0.0148, -0.0110), (0.0157, 0.0002), (0.0168, 0.0002)], (0, 0, 0), m, None, 12)]
        for z in (-1, 1): q = screw(ctx, 0.0040); q.location = (0.0085, z * 0.0232, 0.0012); P.append(q)
        end = -0.0225 if short else -0.0415                # the link ends inside the wall of the cabinet while the door is closed
        for z in (-0.0052, 0.0052): P.append(hl.extrude("cup", [(0.0030, -0.0070), (0.0062, -0.0070), (0.0062, 0.0040), (0.0040, 0.0078), (end, 0.0092), (end, 0.0058), (0.0010, 0.0046), (0.0030, 0.0020)], 0.0024, (0, z + 0.0012, 0), m, None, 0, plane="xz"))
        P.append(hl.cyl("cup", 0.0024, 0.0126, (0.0044, 0, -0.0040), m, None, 0, 5, axis="y", origin="center"))
        o = hl.join(P, "cup"); o.data.transform(Matrix.Rotation(RAD(-90), 4, "X"))      # drawn lying down: its z becomes +Y, its y becomes the height
        if s < 0: o.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); o.data.flip_normals()
        return o
    return shared(f"cab_hinge_cup_{'l' if s > 0 else 'r'}{'s' if short else ''}", make)

def _arm(ctx, s):
    """Cabinet half: winged mounting plate with two system screws, stepped clip-on arm with its adjusting screws, nose that meets the link.
    Origin: inner face of the wall, front edge of the carcase, +x into the cabinet for s=+1."""
    m = ctx.mat(NICKEL)
    def make():
        E = lambda pts, d, x, b=0.0006: hl.extrude("arm", pts, d, (x, 0, 0), m, None, b, 1, plane="yz")
        sym = lambda half: [(y, z) for y, z in half] + [(y, -z) for y, z in half[::-1]]
        P = [E(sym([(0.0135, 0.0088), (0.0290, 0.0092), (0.0300, 0.0245), (0.0325, 0.0265), (0.0430, 0.0265), (0.0455, 0.0245), (0.0465, 0.0092), (0.0640, 0.0088)]), 0.0022, 0, 0),
             E(sym([(0.0030, 0.0062), (0.0230, 0.0062), (0.0275, 0.0082), (0.0655, 0.0082), (0.0675, 0.0066)]), 0.0078, 0.0021, 0),
             E(sym([(0.0310, 0.0066), (0.0640, 0.0066), (0.0655, 0.0052)]), 0.0014, 0.0098, 0),
             E(sym([(-0.0078, 0.0036), (0.0060, 0.0036)]), 0.0046, 0.0056, 0)]
        for y, z, r, x in ((0.0378, 0.0178, 0.0042, 0.0022), (0.0378, -0.0178, 0.0042, 0.0022), (0.0560, 0, 0.0038, 0.0112), (0.0165, 0, 0.0033, 0.0099)):
            q = screw(ctx, r); q.rotation_euler = (0, RAD(90), 0); q.location = (x, y, z); P.append(q)
        o = hl.join(P, "arm")
        if s < 0: o.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); o.data.flip_normals()
        return o
    return shared(f"cab_hinge_arm_{'l' if s > 0 else 'r'}", make)

def door(ctx, name, w, h, mat, at, parent, hinge="left", pull_at="bottom", label="cabinet door", max_deg=105, pull_len=0.16, glass=False, arms=True, bare=False, part=None):
    """Shaker door, `at` as in kc.door (hinge edge, back plane, centre height). It turns about its front hinge corner, so an open door stays
    inside the width of its own cabinet, as a real concealed hinge does it, and never cuts into the neighbour.
    The hinge link lies inside the cabinet walls while closed. bare: the outer side of the wall is seen (coffee nook), so the link stays short.
    Every door hangs a few tenths of a millimetre off, as adjusted hinges leave it."""
    s = 1 if hinge == "left" else -1; H = hinge_heights(h); key = (name, label, round(w * 1e4), round(h * 1e4)); q = random.Random(hl.stable(key, mod=99991)); cups = [(s * CUP_X, z) for z in H]
    if glass:
        r = RAIL; cx = s * w / 2; R = (cx - w / 2 + r, cx + w / 2 - r, -h / 2 + r, h / 2 - r); d = panel(name, w, h, paint(ctx, mat, *key), parent, at, through=(R,), cups=cups, dx=cx, seed=hl.stable(key)); m = ctx.mat(ALIAS.get(mat, mat))
        for sx in (-1, 1): hl.box(name + "_bead", (0.0078, 0.0075, h - 2 * r), (cx + sx * (w / 2 - r - 0.0037), -0.0042, 0), m, d, 0.0016, grain="z")
        for sz in (-1, 1): hl.box(name + "_bead", (w - 2 * r, 0.0075, 0.0078), (cx, -0.0042, sz * (h / 2 - r - 0.0037)), m, d, 0.0016, grain="x")
        hl.box(name + "_glass", (w - 2 * r - 0.0010, 0.0040, h - 2 * r - 0.0010), (cx, -0.0101, 0), ctx.mat("cabinetry_glass"), d, 0)      # 8 mm behind the face of the frame
        for sx in (-1, 1): hl.box(name + "_silicone", (0.0016, 0.0012, h - 2 * r), (cx + sx * (w / 2 - r - 0.0008), -0.0125, 0), ctx.mat("cabinetry_bumper"), d, 0.0005)
        for sz in (-1, 1): hl.box(name + "_silicone", (w - 2 * r, 0.0012, 0.0016), (cx, -0.0125, sz * (h / 2 - r - 0.0008)), ctx.mat("cabinetry_bumper"), d, 0.0005)
    else: d = front(ctx, name, w, h, mat, at, parent, hinge, cups=cups, key=key)
    ctx.hs(d, {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": max_deg, "name": label, "feel": "cabinet_soft"}); ctx.col(d, (w, T, h), (s * w / 2, -T / 2, 0))
    z = {"top": h / 2 - 0.045 - pull_len / 2, "bottom": -h / 2 + 0.045 + pull_len / 2, "mid": 0}.get(pull_at, pull_at); px = s * (w - 0.0285); pull(ctx, name + "_pull", pull_len, (px, -T, z), d, vertical=True)
    for a in (-1, 1): put(screw(ctx, 0.0042), (px, 0, z + a * (pull_len / 2 - 0.018)), d, (-90, 0, 0)).name = name + "_screw"
    shift(d, (0, T, 0)); a = 0.0007 / (h / 2); d.location = (at[0], at[1] - T - q.uniform(0, 0.0003), at[2] + q.uniform(-0.0004, 0.0004)); d.rotation_euler = (0, q.uniform(-a, a), 0)
    for z in H:
        put(_cup(ctx, s, bare), (s * CUP_X, T, z), d).name = name + "_cup"
        if arms: put(_arm(ctx, s), (at[0] + s * (S - G / 2), at[1], at[2] + z), parent).name = "hinge_arm"
    for z in (-1, 1): hl.lathe(name + "_bumper", [(0.0045, 0), (0.0045, 0.0006), (0.0036, 0.0015), (0, 0.0020)], (s * (w - 0.013), T, z * (h / 2 - 0.016)), ctx.mat("cabinetry_bumper"), d, 10, rot=(-90, 0, 0))
    if part: ctx.hs(d, {**hl.hs_of(d), "part": part})
    return d

def doors2(ctx, root, name, w, z0, z1, yf, color, pull_at, label, x=0.0, bare=(), deg=None, parts=False, **k):
    """Pair of doors in front of a cabinet of width w between the heights z0 and z1 (gaps are taken off here). deg: {"left": 95}, less than 105 where something stands next to the open door."""
    fw = w - G; h = z1 - z0 - G
    return [door(ctx, f"{name}_{s}", fw / 2 - G / 2, h, color, (x + (-1 if s == "left" else 1) * fw / 2, yf, (z0 + z1) / 2), root, s, pull_at, f"{label} {s} door", bare=s in bare, max_deg=(deg or {}).get(s, 105), part="door_" + s[0] if parts else None, **k) for s in ("left", "right")]

def drawer(ctx, name, w, h, front_mat, at, parent, depth=0.50, travel=0.46, box_h=None, pull_len=None, front_w=None, label="drawer", flat=False, wood=WOOD, shift=0.0):
    """Drawer like kc.drawer (same sizes, joint and colliders): stepped shaker front, box of 15 mm maple with dovetails and rounded top edges, bottom in a groove."""
    W = front_w or w; t = 0.015; bh = box_h or max(0.06, h - 0.055); bw = w - 0.056; z0 = -h / 2 + 0.022; key = (name, label, round(W * 1e4), round(h * 1e4)); q = random.Random(hl.stable(key, mod=99991)); wood = ALIAS.get(wood, wood)
    f = front(ctx, name, W, h, front_mat, (at[0], at[1] - q.uniform(0, 0.0003), at[2] + q.uniform(-0.0003, 0.0003)), parent, key=key) if not flat else panel(name, W, h, paint(ctx, front_mat, *key), parent, at, seed=hl.stable(key))
    f.rotation_euler = (0, q.uniform(-1, 1) * 0.0004 / (W / 2), 0); m, m2, e = ctx.mat(wood), ctx.mat("cabinetry_maple_b") if wood == WOOD else ctx.mat(wood), ctx.mat(WOOD_END); y0 = 0.0024; P = []
    for s in (-1, 1): P.append(hl.box(name + "_side", (t, depth, bh), (s * (bw / 2 - t / 2), y0 + depth / 2, z0 + bh / 2), m, f, 0.0018, grain="y", seed=hl.stable(key, s)))
    P.append(hl.box(name + "_fr", (bw - 2 * t + 0.001, t, bh - 0.0004), (0, y0 + t / 2, z0 + bh / 2), m2, f, 0.0018, grain="x", seed=hl.stable(key, 8))); P.append(hl.box(name + "_bk", (bw - 2 * t + 0.001, t, bh - 0.012), (0, y0 + depth - t / 2, z0 + bh / 2 - 0.006), m, f, 0.0018, grain="x", seed=hl.stable(key, 9)))
    P.append(hl.box(name + "_bt", (bw - 2 * t + 0.002, depth - 2 * t + 0.002, 0.008), (0, y0 + depth / 2, z0 + 0.012), m2, f, 0, grain="y", seed=hl.stable(key, 5)))
    for s in (-1, 1): P.append(dovetails(name + "_dt", s * bw / 2, s, y0, t, z0, bh, e, f))
    hl.join(P, name + "_box")
    for s in (-1, 1): hl.box(name + "_slide", (0.010, depth - 0.03, 0.026), (s * (bw / 2 + 0.0065), depth / 2 + 0.02, z0 + 0.012), ctx.mat("k_zinc"), f, 0.001)
    ctx.col(f, (bw, depth, 0.008), (0, depth / 2, z0 + 0.012))
    for s in (-1, 1): ctx.col(f, (t, depth, bh), (s * (bw / 2 - t / 2), depth / 2, z0 + bh / 2))
    ctx.col(f, (bw, t, bh), (0, depth - t / 2, z0 + bh / 2)); ctx.col(f, (W, T, h), (0, -T / 2, 0))
    ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label, "feel": "drawer_soft"})
    L = pull_len or (0.16 if W < 0.5 else 0.22 if W < 0.75 else 0.32); pull(ctx, name + "_pull", L, (0, -T, h / 2 - 0.0285) if h > 0.2 else (0, -T if flat else 0.0070 - T, 0), f); f["inside"] = z0 + 0.0165
    return f

def bores(ctx, parent, w, y0, y1, zones):
    """Rows of 5 mm shelf-pin holes on both inner walls. zones: [(z_centre, n)], y0/y1: front and back row."""
    bm = bmesh.new(); xi = w / 2 - S
    for s in (-1, 1):
        for y in (y0, y1):
            for zc, n in zones:
                for i in range(n):
                    z = zc + (i - (n - 1) / 2) * 0.032; v = [bm.verts.new((s * (xi - 0.00015), y + 0.0025 * math.cos(a * math.pi / 4), z + 0.0025 * math.sin(a * math.pi / 4))) for a in range(8)]
                    f = bm.faces.new(v); f.normal_update()
                    if f.normal.x * s > 0: f.normal_flip()
    return hl.mesh_obj("bores", bm, ctx.mat("cabinetry_bore"), parent, smooth=False)

# ------------------------------------------------------------------ tall units (south run)
def tall(ctx, name, w, floors=(), shelves=(), z0=KICK, kick=True, color=WHITE):
    """Root, kick and carcase of a tall unit, 0.66 deep. floors: tops of fixed shelves over the full depth, shelves: undersides of loose shelves.
    The side panels run to the floor, notched 105 x 75 mm for the kick."""
    root = ctx.root(name); h = TALL_TOP - z0; m = ctx.mat(WOOD)
    if kick:
        hl.box("kick", (w, 0.016, z0 - 0.002), (0, TF + kc.KICK_IN, (z0 - 0.002) / 2), paint(ctx, color), root, 0.001, grain="x"); ctx.col(root, (w, TALL_D - 0.10, z0), (0, 0.05, z0 / 2))
        y0 = TF + kc.KICK_IN + 0.009
        for s in (-1, 1): hl.box("foot", (S, TALL_D / 2 - y0, z0 - 0.0005), (s * (w / 2 - S / 2), (TALL_D / 2 + y0) / 2, (z0 - 0.0005) / 2), m, root, 0.0006, grain="z", seed=11 + s)
    b = hl.empty("body", (0, T / 2, 0), root); D = TALL_D - T
    kc.carcase(ctx, w, h, D, z0, b, WOOD, shelves=shelves)
    for i, zt in enumerate(floors): hl.box(f"floor{i}", (w - 2 * S, D - 0.008, S), (0, -0.004, zt - S / 2), m, b, 0.0006, grain="x", seed=40 + i); ctx.col(b, (w - 2 * S, D - 0.008, S), (0, -0.004, zt - S / 2))
    return root

def rollout(ctx, name, w, at, parent, depth=0.53, h=0.10, travel=0.44, label="roll-out tray", part=None):
    """Maple tray behind doors: 15 mm sides with rounded top edges, through dovetails in front, a wide calm scoop, bottom in a groove. at = middle of the lower front edge."""
    t = 0.015; m, m2, e = ctx.mat(WOOD), ctx.mat("cabinetry_maple_b"), ctx.mat(WOOD_END); n = 9; W, flat, dep = 0.280, 0.140, 0.032; ease = lambda q: q * q * (3 - 2 * q)
    right = [(W / 2 - (W - flat) / 2 * i / n, h - dep * ease(i / n)) for i in range(n + 1)]; dip = right + [(-x, z) for x, z in right[::-1]]
    f = hl.extrude(name, [(-w / 2, 0), (w / 2, 0), (w / 2, h)] + dip + [(-w / 2, h)], t, at, m2, parent, 0.0024, 3, plane="xz", grain="x", seed=hl.stable(name))
    P = [hl.box(name + "_b", (t, depth, h - 0.004), (s * (w / 2 - t / 2), depth / 2, h / 2), m, f, 0.0020, 3, grain="y", seed=hl.stable(name, s)) for s in (-1, 1)]
    P += [hl.box(name + "_b", (w - 2 * t, t, h - 0.004), (0, depth - t / 2, h / 2), m, f, 0.0020, 3, grain="x", seed=9), hl.box(name + "_b", (w - 2 * t, depth - t, 0.008), (0, (depth - t) / 2, 0.0145), m2, f, 0, grain="y", seed=hl.stable(name, 5))]
    for s in (-1, 1): P.append(dovetails(name + "_b", s * w / 2, s, -t, t, 0.0016, h - 0.0032, e, f, face=-t))
    hl.join(P, name + "_box")
    for s in (-1, 1): hl.box(name + "_slide", (0.0105, depth - 0.03, 0.035), (s * (w / 2 + 0.0060), depth / 2 + 0.01, 0.030), ctx.mat("k_zinc"), f, 0.001)
    ctx.col(f, (w, depth, 0.008), (0, depth / 2, 0.0145))
    for s in (-1, 1): ctx.col(f, (t, depth, h), (s * (w / 2 - t / 2), depth / 2, h / 2))
    ctx.col(f, (w, t, h), (0, depth - t / 2, h / 2)); ctx.col(f, (w, t, h - dep), (0, -t / 2, (h - dep) / 2))
    return ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label, "feel": "drawer_soft", **({"part": part} if part else {})})

def led(ctx, parent, w, at, watts=6, group=ACCENT):
    """LED strip in an aluminium channel, `at` = middle of its mounting face (the light goes down). 4 W per metre are about 400 lm."""
    x, y, z = at; hl.box("led_channel", (w, 0.017, 0.0080), (x, y, z - 0.0040), ctx.mat("k_aluminium"), parent, 0.0005)
    e = hl.box("led_lens", (w - 0.006, 0.0115, 0.0016), (x, y, z - 0.0080), ctx.mat("light_lens"), parent, 0.0005); e["group"] = group; e.visible_shadow = False
    return ctx.fx("led", {"light": {"group": group, "type": "rect", "size": [round(w - 0.01, 3), 0.012], "watts": watts, "kelvin": 2900}}, (x, y, z - 0.0100), parent)

# ------------------------------------------------------------------ fixed panelling and mouldings
def panelling(ctx, name, w, h, mat, at, parent, rot=0, cols=1, rails=(), stile=0.075, rail=0.075, foot=None, recess=0.0070, t=T):
    """Shaker panelling, back at y=0, front at y=-t, standing on z=0. cols panels side by side, rails: centre heights of cross rails."""
    foot = foot or rail; wi = w - 2 * stile; mull = stile * 0.9; Z = [(0, foot)] + [(z - rail / 2, z + rail / 2) for z in rails] + [(h - rail, h)]; F = []
    for i in range(cols):
        x0, x1 = -wi / 2 + wi * i / cols + (mull / 2 if i else 0), -wi / 2 + wi * (i + 1) / cols - (mull / 2 if i < cols - 1 else 0)
        for (_, a), (c, _) in zip(Z, Z[1:]): F.append((x0, x1, a, c))
    return panel(name, w, h, paint(ctx, mat), parent, at, (0, 0, rot), front=F, t=t, rec=recess, dz=h / 2, seed=hl.stable(name))

PLINTH = [(-0.004, 0), (0.0145, 0), (0.0145, 0.0860), (0.0136, 0.0890), (0.0112, 0.0908), (0.0098, 0.0930), (0.0096, 0.0965), (0.0082, 0.1005), (0.0055, 0.1035), (0.0022, 0.1050), (-0.004, 0.1050)]
def _crown():
    """Riser board, 5 mm step, cove, bead of 7 mm, top fillet: 100 mm high, 55 mm out."""
    P = [(-0.040, 0), (0.0032, 0), (0.0040, 0.0008), (0.0040, 0.0392), (0.0045, 0.0400), (0.0084, 0.0400), (0.0092, 0.0408), (0.0092, 0.0450)]
    P += [(0.0100 + 0.0290 * (1 - math.cos(a)), 0.0458 + 0.0250 * math.sin(a)) for a in [math.pi / 2 * i / 9 for i in range(10)]]
    P += [(0.0398, 0.0714), (0.0398, 0.0736), (0.0406, 0.0742)] + [(0.0412 + 0.0036 * math.sin(a), 0.0778 - 0.0036 * math.cos(a)) for a in [math.pi * i / 8 for i in range(9)]]
    return P + [(0.0414, 0.0832), (0.0492, 0.0838), (0.0500, 0.0846), (0.0500, 0.0862), (0.0542, 0.0866), (0.0550, 0.0874), (0.0550, 0.0990), (0.0541, 0.1000), (-0.040, 0.1000)]
CROWN = _crown()

def moulding(ctx, name, path, profile, mat, parent, at=(0, 0, 0)):
    """Mitred moulding. The profile's x points to the right of travel: going +X it looks towards -Y."""
    return hl.sweep(name, path, profile, at, paint(ctx, mat), parent, smooth_angle=RAD(38))

def joints(ctx, name, path, profile, parent, scarfs=(), ends=(), w=0.0006):
    """Hairlines where a painted moulding is joined: at every mitre of the path, scarf joints (segment, distance from its start), and a bead of caulk
    where an end meets the wall (0 = start, -1 = end)."""
    P = [Vector(p) for p in path]; R = lambda d: Vector((d.y, -d.x, 0)); pts = [(x, y) for x, y in profile if x > -0.02]; Q = []; D = [(b - a).normalized() for a, b in zip(P, P[1:])]
    def line(p, m, t, w):                                 # p on the path, m: sideways direction per metre of profile x, t: direction in which the line is wide
        S = [p + m * (x + 0.00018) + Vector((0, 0, y + (0.00012 if i > len(pts) / 2 else -0.00012))) for i, (x, y) in enumerate(pts)]
        for a, b in zip(S, S[1:]):
            q = [a - t * w / 2, a + t * w / 2, b + t * w / 2, b - t * w / 2]; n = (q[1] - q[0]).cross(q[2] - q[1]); Q.append(q if n.dot(m) > 0 or (abs(n.dot(m)) < 1e-9 and n.z > 0) else q[::-1])
    for i in range(1, len(P) - 1):
        r0, r1 = R(D[i - 1]), R(D[i]); m = (r0 + r1) / (1 + r0.dot(r1)); line(P[i], m, (D[i - 1] + D[i]).normalized(), w)
    for k, s in scarfs: line(P[k] + D[k] * s, R(D[k]) + D[k] * 0.9, D[k], w)
    for e in ends: line(P[e] + (D[0] if e == 0 else -D[-1]) * 0.0012, R(D[0] if e == 0 else D[-1]), D[0] if e == 0 else D[-1], 0.0020)
    return patches(name, Q, ctx.mat(CAULK), parent)
