"""Helpers of the topic fridge: lofts, clear bins, the curved steel door skin, paper and magnets on it.
Everything is built in the coordinates of the fridge ROOT (front = -Y, floor z 0, centre of the footprint), then handed to a moving part with pivoted().
"""
import sys, math, random
import bpy, bmesh
from mathutils import Vector, Matrix, noise
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
RAD = math.radians
# ------------------------------------------------------------------ numbers of the refrigerator
YB, YF = 0.350, -0.265                      # case back and front
DB = -0.277                                 # back of the doors
DZ0, DZ1 = 0.706, 1.765                     # upper doors
FZ0, FZ1 = 0.098, 0.697                     # freezer front
CZ0, CZ1 = 0.735, 1.715                     # fresh food compartment
GZ0, GZ1 = 0.150, 0.662                     # freezer compartment
LW = 0.392                                  # half width of both compartments
CBACK, GBACK = 0.280, 0.235                 # back walls
SF, SB = -0.120, 0.258                      # shelf front and back edge
DRY = -0.098                                # back of the drawer fronts, their lips end at -0.1355
PIV_Y = -0.305
DX, DW, DOZ0, DOZ1 = -0.250, 0.206, 1.012, 1.424     # dispenser: centre x, width, bottom, top
SHELVES_R, SHELF_L = (1.215, 1.355, 1.495), 1.215    # glass tops
CHUTE = (-0.290, -0.150)                    # where the ice goes from the maker into the door
HW, SAG, DF = 0.454, 0.0095, -0.345         # half width, belly of the whole front, front plane at the outer edges
CROWN = 0.0025                              # every door is crowned a little more by itself, most of it near its edges
EDGE, HEM = 0.0065, 0.0025                  # radius of the upright folds and of the hems on top and below
_front = ["doors"]

def ctx_mat(name):
    import mats
    return mats.get(name)

def front_is(kind):
    """'doors' (two crowned leaves) or 'drawer' (one): which front the next parts are built against."""
    _front[0] = kind

def front_y(x):
    y = DF - SAG * (1 - (x / HW) ** 2)
    if _front[0] == "drawer": return y - CROWN * (1 - min(1.0, abs(x) / HW) ** 4)
    t = max(0.0, min(1.0, (abs(x) - 0.0028) / 0.4502)); return y - CROWN * (1 - (2 * t - 1) ** 4)

def front_turn(x):
    """Angle of the front about Z at x."""
    a, b = max(-0.45, x - 0.004), min(0.45, x + 0.004); return math.atan2(front_y(b) - front_y(a), b - a)

# ------------------------------------------------------------------ handling objects
def bake(o):
    """Put the object's transform into the mesh. Returns o at the origin without a parent."""
    M = hl.world(o); me = hl._own_mesh(o); me.transform(M); o.parent = None; o.matrix_basis = Matrix.Identity(4)
    return o

def bend(*objs):
    """Parts built against a flat front (y = 0 is the steel surface) follow the arc of the door."""
    for o in objs:
        bake(o)
        for v in o.data.vertices: v.co.y += front_y(v.co.x)
        o.data.update()
    return list(objs)

def pivoted(name, parts, pivot, parent):
    """Join parts (root coordinates) into one object whose origin is the pivot."""
    parts = [bake(p) for p in parts if p is not None]; o = hl.join(parts, name) if len(parts) > 1 else parts[0]; o.name = name
    o.data.transform(Matrix.Translation(-Vector(pivot))); o.matrix_basis = Matrix.Translation(pivot); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4)
    return o

def child(o, parent, pivot):
    """Hang an object built in root coordinates under a moving part that sits at `pivot`."""
    o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = Vector(o.location) - Vector(pivot)
    return o

# ------------------------------------------------------------------ outlines and lofts
def rr_xz(w, h, r, cx, cz, y, segs=5): return [(cx + a, y, cz + b) for a, b in hl.rounded_rect(w, h, r, segs)]
def rr_xy(w, d, r, cx, cy, z, segs=4): return [(cx + a, cy + b, z) for a, b in hl.rounded_rect(w, d, r, segs)]

def rd_xy(w, d, r, cx, y0, z, segs=6):
    """Plan of something that stands on a wall at y0: square corners at the wall, round ones in front. Edge 0 lies on the wall."""
    r = min(r, w / 2 - 1e-4, d - 1e-4); arc = lambda x, y, a0: [(x + r * math.cos(RAD(a0 + 90 * k / segs)), y + r * math.sin(RAD(a0 + 90 * k / segs)), z) for k in range(segs + 1)]
    return [(cx - w / 2, y0, z), (cx + w / 2, y0, z)] + arc(cx + w / 2 - r, y0 + d - r, 0) + arc(cx - w / 2 + r, y0 + d - r, 90)

def loft(name, rings, mat, cap0=False, cap1=True, flip=False, angle=None, skip=None):
    """Skin over rings with equal point counts. Rings counter-clockwise seen from the side they advance to: outside faces out, last cap faces forward.
    A hollow seen from its mouth (rings go away from the viewer, counter-clockwise for the viewer) works the same way. flip turns everything round."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); R = [[bm.verts.new(p) for p in r] for r in rings]; n = len(rings[0])
    P = [Vector(p) for p in max(rings, key=lambda r: sum((Vector(r[i]) - Vector(r[i - 1])).length for i in range(n)))]
    per = [0.0]
    for i in range(n): per.append(per[-1] + (P[(i + 1) % n] - P[i]).length)
    adv = [0.0]
    for k in range(1, len(rings)): adv.append(adv[-1] + sum((Vector(a) - Vector(b)).length for a, b in zip(rings[k], rings[k - 1])) / n)
    for k in range(len(R) - 1):
        a, b = R[k], R[k + 1]
        for i in range(n):
            if skip and skip(k, i): continue
            j = (i + 1) % n; f = bm.faces.new((a[i], a[j], b[j], b[i]))
            for l, uv in zip(f.loops, ((per[i], adv[k]), (per[i + 1], adv[k]), (per[i + 1], adv[k + 1]), (per[i], adv[k + 1]))): l[uvl].uv = uv
    for on, ring in ((cap0, R[0][::-1]), (cap1, R[-1])):
        if on:
            f = bm.faces.new(ring); f.normal_update(); d = max(range(3), key=lambda i: abs(f.normal[i])); u, v = [i for i in range(3) if i != d]
            for l in f.loops: l[uvl].uv = (l.vert.co[u], l.vert.co[v])
    if flip:
        for f in bm.faces: f.normal_flip()
    return hl.weighted(hl.mesh_obj(name, bm, mat, None, uv="keep", angle=angle))

def poly_inset(pts, t):
    """Offset a convex counter-clockwise polygon inwards (negative t = outwards)."""
    n = len(pts); L = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]; d = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / d, (x1 - x0) / d; L.append((nx, ny, nx * x0 + ny * y0 + t))
    out = []
    for i in range(n):
        a, b = L[i - 1], L[i]; D = a[0] * b[1] - a[1] * b[0]; out.append(((a[2] * b[1] - a[1] * b[2]) / D, (a[0] * b[2] - a[2] * b[0]) / D))
    return out

def poly_round(pts, r, segs=3):
    """r: one radius or one per corner; 0 keeps the point."""
    n = len(pts); out = []; R = r if isinstance(r, (list, tuple)) else [r] * n
    for i in range(n):
        if R[i] <= 0: out.append(tuple(pts[i][:2])); continue
        p = Vector(pts[i]); a = Vector(pts[i - 1]) - p; b = Vector(pts[(i + 1) % n]) - p; la, lb = a.length, b.length; a.normalize(); b.normalize(); ang = a.angle(b); d = min(R[i] / math.tan(ang / 2), la * 0.48, lb * 0.48); rr = d * math.tan(ang / 2)
        c = p + (a + b).normalized() * (rr / math.sin(ang / 2)); s, e = p + a * d - c, p + b * d - c; a0 = math.atan2(s.y, s.x); da = (math.atan2(e.y, e.x) - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c.x + rr * math.cos(a0 + da * k / segs), c.y + rr * math.sin(a0 + da * k / segs)) for k in range(segs + 1)]
    return out

def bowed(x0, x1, y0, y1, bow, n=6):
    """Plan of a box whose front (y0) swells forward by bow. Returns points and a radius list pattern (corners True, front points False)."""
    F = [(x0 + (x1 - x0) * i / n, y0 - bow * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]
    return F + [(x1, y1), (x0, y1)], [True] + [False] * (n - 1) + [True] * 3

def radii(pattern, r): return [r if p else 0 for p in pattern]

def shell(name, pts, h, t, z, mat, r=0.012, foot=0.006, draft=0.0, segs=3, lip=0.0009):
    """Moulded open container: wall thickness, draft, round foot inside and out, round rim. r as in poly_round."""
    def ring(ins, zz):
        q = poly_inset(pts, ins); rr = [0 if v <= 0 else max(v - ins, 0.0016) for v in r] if isinstance(r, (list, tuple)) else max(r - ins, 0.0016); return [(x, y, z + zz) for x, y in poly_round(q, rr, segs)]
    k = 0.293; fi = max(foot - t * 0.4, 0.002); R = [(draft + foot, 0), (draft + foot * k, foot * k), (draft, foot), (0, h - lip), (lip, h), (t - lip, h), (t, h - lip), (draft + t, t + fi), (draft + t + fi, t)]
    return loft(name, [ring(*q) for q in R], mat, True, True)

def tub(name, pts, h, t, z, mat, r=0.012, foot=0.004, draft=0.0, segs=3):
    """Open container with a wall thickness. pts: convex plan outline of the rim, counter-clockwise."""
    ring = lambda ins, zz, rad: [(x, y, z + zz) for x, y in poly_round(poly_inset(pts, ins), max(rad, 0.0015), segs)]
    return loft(name, [ring(draft + foot, 0, r - foot), ring(draft, foot, r), ring(0, h - 0.0006, r), ring(0.0006, h, r), ring(t - 0.0006, h, r - t), ring(t, h - 0.0006, r - t), ring(draft + t, t + foot, r - t), ring(draft + t + foot, t, r - t - foot)], mat, True, True)

def band(name, pts, z0, z1, t, mat, r=0.012, segs=3, soft=0.0015):
    """Closed strip around an outline: inside on the outline, t thick outwards."""
    grow = lambda q: [0 if v <= 0 else v + q for v in r] if isinstance(r, (list, tuple)) else r + q
    ring = lambda ins, z, rad: [(x, y, z) for x, y in poly_round(poly_inset(pts, ins), grow(rad), segs)]
    R = [ring(0, z0, 0), ring(-t + soft, z0, t), ring(-t, z0 + soft, t), ring(-t, z1 - soft, t), ring(-t + soft, z1, t), ring(0, z1, 0)]
    return loft(name, R + [R[0]], mat, False, False)

def hoop(name, pts, z0, z1, t, lip, mat, r, segs=4):
    """White hoop around the rim of a clear bin, with a 3 mm lip below where it holds the clear part."""
    ring = lambda out, z: [(x, y, z) for x, y in poly_round(poly_inset(pts, -out), [max(v + out, 0.002) for v in r], segs)]
    R = [ring(-0.0002, z0), ring(lip, z0 + 0.0004), ring(lip, z0 + 0.0026), ring(t, z0 + 0.0034), ring(t, z1 - 0.0014), ring(t - 0.0014, z1), ring(-0.0002, z1)]; return loft(name, R + [R[0]], mat, False, False)          # closed: seen from inside through the clear wall

def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def quads(name, L, mat, face="-y"):
    """Many small flat rectangles in one mesh. L: (x, y, z, w, h). face '-y' (upright), 'z' (lying, h along y), '-x', 'x' (upright, w along y)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for x, y, z, w, h in L:
        if face == "-y": P = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
        elif face == "y": P = [(x + w / 2, y, z - h / 2), (x - w / 2, y, z - h / 2), (x - w / 2, y, z + h / 2), (x + w / 2, y, z + h / 2)]
        elif face == "z": P = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
        elif face == "-z": P = [(x - w / 2, y + h / 2, z), (x + w / 2, y + h / 2, z), (x + w / 2, y - h / 2, z), (x - w / 2, y - h / 2, z)]
        elif face == "-x": P = [(x, y + w / 2, z - h / 2), (x, y - w / 2, z - h / 2), (x, y - w / 2, z + h / 2), (x, y + w / 2, z + h / 2)]
        else: P = [(x, y - w / 2, z - h / 2), (x, y + w / 2, z - h / 2), (x, y + w / 2, z + h / 2), (x, y - w / 2, z + h / 2)]
        f = bm.faces.new([bm.verts.new(p) for p in P])
        for l, uv in zip(f.loops, ((0, 0), (w, 0), (w, h), (0, h))): l[uvl].uv = uv
    return hl.mesh_obj(name, bm, mat, None, smooth=False, uv="keep")

def picture(name, w, h, mat, at, uv=(0, 0, 1, 1), face="-y"):
    """One flat picture, uv = part of the image (u0, v0, u1, v1)."""
    o = quads(name, [(*at, w, h)], mat, face); u0, v0, u1, v1 = uv
    for l, c in zip(o.data.uv_layers["UVMap"].data, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l.uv = c
    return o

def label(name, mat, px, w, at, face="-y", W=2048, H=1024):
    """A piece of the label atlas: px = (x, y, width, height) in pixels from the top left, w = width in metres."""
    x, y, pw, ph = px
    return picture(name, w, w * ph / pw, mat, at, (x / W, 1 - (y + ph) / H, (x + pw) / W, 1 - y / H), face)

# ------------------------------------------------------------------ the steel skin
def plan(x0, x1, yb, r=EDGE, nx=26, extra=(), inset=0.0, arc=8):
    """Outline of a door seen from above: back left, round the front, back right. Returns [(x, y, nx, ny)]."""
    a, b = x0 + inset, x1 - inset; rr = max(r - inset, 0.0012); f = lambda x: front_y(x) + inset; P = [(a, yb, -1, 0), (a, f(a + rr) + rr, -1, 0)]
    for k in range(1, arc): t = RAD(90 * k / arc); P.append((a + rr - rr * math.cos(t), f(a + rr) + rr - rr * math.sin(t), -math.cos(t), -math.sin(t)))
    X = sorted(set([round(a + rr + (b - a - 2 * rr) * i / nx, 6) for i in range(nx + 1)] + [round(e, 6) for e in extra])); keep = [X[0]]
    for x in X[1:]:
        if x - keep[-1] > 0.0012 or x in extra: keep.append(x)
    P += [(x, f(x), 0, -1) for x in keep]
    for k in range(arc - 1, 0, -1): t = RAD(90 * k / arc); P.append((b - rr + rr * math.cos(t), f(b - rr) + rr - rr * math.sin(t), math.cos(t), -math.sin(t)))
    return P + [(b, f(b - rr) + rr, 1, 0), (b, yb, 1, 0)]

def skin(name, x0, x1, z0, z1, yb, mat, hole=None, wave=0.0, seed=0, nz=12, hem=HEM):
    """Folded stainless sheet: front arc, rounded side folds, hemmed top and bottom edge, optional rectangular opening (x0, x1, z0, z1).
    Brush lines run level. wave: the very slight unevenness of real sheet, it makes reflections alive."""
    ex = (round(hole[0], 6), round(hole[1], 6)) if hole else (); P = plan(x0, x1, yb, extra=ex); s = [0.0]
    for a, b in zip(P, P[1:]): s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    c = lambda k: (hem * (1 - math.cos(RAD(90 * k / 4))), hem * (1 - math.sin(RAD(90 * k / 4)))); Z = [(z0 + c(k)[0], c(k)[1]) for k in range(5)] + [(z0 + (z1 - z0) * k / nz, 0) for k in range(1, nz)] + [(z1 - c(k)[0], c(k)[1]) for k in range(4, -1, -1)]
    if hole: Z = [q for q in Z if min(abs(q[0] - hole[2]), abs(q[0] - hole[3])) > 0.004] + [(hole[2], 0), (hole[3], 0)]
    Z.sort(); Z = [(z0 + 0.003, hem + 0.0003)] + Z + [(z1 - 0.003, hem + 0.0003)]          # the hem turns inwards and ends in the gap to the plastic cap
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = []
    for z, ins in Z:
        row = []
        for x, y, nx, ny in P:
            e = min(x - x0, x1 - x, z - z0, z1 - z); w = max(0.0, min(1.0, (e - 0.008) / 0.05)); d = noise.noise(Vector((x * 4.0 + seed * 3.7, z * 3.1, seed))) * wave * w if ny == -1 else 0
            row.append(bm.verts.new((x - nx * ins, y - ny * ins + d, z)))
        V.append(row)
    ou = seed * 0.217
    for k in range(len(Z) - 1):
        for i in range(len(P) - 1):
            if hole and P[i][0] >= hole[0] - 1e-6 and P[i + 1][0] <= hole[1] + 1e-6 and P[i][3] == P[i + 1][3] == -1 and Z[k][0] >= hole[2] - 1e-6 and Z[k + 1][0] <= hole[3] + 1e-6: continue
            f = bm.faces.new((V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]))
            for l, uv in zip(f.loops, ((Z[k][0] + ou, s[i]), (Z[k][0] + ou, s[i + 1]), (Z[k + 1][0] + ou, s[i + 1]), (Z[k + 1][0] + ou, s[i]))): l[uvl].uv = uv
    return hl.weighted(hl.mesh_obj(name, bm, mat, None, uv="keep"))

def end_cap(name, x0, x1, yb, z, h, mat, top=True):
    """Moulded cap that closes the folded sheet, 0.5 mm inside the hem, with a fine joint around it and a shallow groove on top."""
    i0 = HEM + 0.0007; P = lambda ins, zz: [(p[0], p[1], zz) for p in plan(x0, x1, yb, r=max(EDGE, ins + 0.0015), inset=ins, nx=14, arc=4)]
    if not top: return hl.extrude(name, [(a, b) for a, b, _ in P(i0, 0)], h, (0, 0, z), mat, None, 0.0006, 1)
    t = z + h; R = [P(i0, z), P(i0, t - 0.0009), P(i0 + 0.0003, t - 0.0003), P(i0 + 0.0009, t), P(i0 + 0.0085, t), P(i0 + 0.0089, t - 0.0008), P(i0 + 0.0101, t - 0.0008), P(i0 + 0.0105, t)]
    return loft(name, R, mat, False, True)

GASKET = [(0, 0), (0.0080, 0), (0.0082, 0.0016), (0.0058, 0.0030), (0.0083, 0.0046), (0.0058, 0.0062), (0.0080, 0.0078), (0.0078, 0.0096), (0.0064, 0.0109), (0, 0.0113), (-0.0064, 0.0109), (-0.0078, 0.0096), (-0.0080, 0.0078), (-0.0058, 0.0062), (-0.0083, 0.0046), (-0.0058, 0.0030), (-0.0082, 0.0016), (-0.0080, 0)]
def gasket(name, x0, x1, z0, z1, y0, y1, mat, seed=1, n=5):
    """Magnetic door seal: bellows with two folds, rounded magnet face, welded at 45 degrees in the corners, never quite straight."""
    k = (y1 - y0) / 0.0109; prof = [(a, b * k) for a, b in GASKET]; C = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; r = random.Random(seed); P = []
    for (a, b), (c, d) in zip(C, C[1:] + C[:1]):
        for i in range(n): u = i / n; j = 0 if not i else r.uniform(-0.0006, 0.0006); q = abs(c - a) > abs(d - b); P.append((a + (c - a) * u + (0 if q else j), y0, b + (d - b) * u + (j if q else 0)))
    return bake(hl.sweep(name, P, prof, mat=mat, closed=True, up=(0, 1, 0)))

def bow_handle(name, a, b, off, bow, mat, feet, w=0.026, t=0.0135, ext=0.021, side=1):
    """Solid bar handle, slightly bowed, on two posts. a, b: where the posts stand (x, z) on the door front. side: where the set screw looks, away from the eye."""
    A, B = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1])); L = (B - A).length; u = (B - A) / L; tall = abs(u.z) > 0.5; up = (1, 0, 0) if tall else (0, 0, 1)
    D = [(-ext, 0.60), (-ext + 0.0009, 0.80), (-ext + 0.0030, 0.94), (-ext + 0.0070, 1.0)] + [(L * i / 10, 1.0) for i in range(11)] + [(L + ext - 0.0070, 1.0), (L + ext - 0.0030, 0.94), (L + ext - 0.0009, 0.80), (L + ext, 0.60)]
    P = [tuple(A + u * d + Vector((0, -off - bow * math.sin(math.pi * max(0, min(1, d / L))) ** 1.5, 0))) for d, _ in D]
    parts = [hl.sweep(name, P, hl.rounded_rect(t, w, 0.0055, 3), mat=mat, up=up, caps=True, scale=[s for _, s in D])]
    pw, ph = (0.0155, 0.0210) if tall else (0.0210, 0.0155); y1 = -(off - t / 2 + 0.0008)
    for q in (A, B):          # post with a 1 mm shoulder, 0.5 mm above the steel on a dark seat
        R = [(0.0020, 0.0040, -0.0005), (0.0020, 0.0040, -0.0026), (0.0013, 0.0038, -0.0031), (0, 0.0032, -0.0033), (0, 0.0032, y1 + 0.0065), (0.0010, 0.0036, y1 + 0.0032), (0.0034, 0.0046, y1 + 0.0010), (0.0070, 0.0060, y1)]
        parts.append(loft(name + "_post", [rr_xz(pw + g, ph + g, r, q.x, q.z, y, 4) for g, r, y in R], mat, False, False)); parts.append(hl.box(name + "_seat", (pw - 0.001, 0.0016, ph - 0.001), (q.x, -0.0002, q.z), feet, None, 0))
        h = -off * 0.42; parts.append(hl.cyl(name + "_set", 0.0015, 0.0003, (q.x + side * (pw / 2 - 0.0001), h, q.z), feet, None, 0, 12, axis="x") if tall else hl.cyl(name + "_set", 0.0015, 0.0003, (q.x, h, q.z - ph / 2 - 0.0002), feet, None, 0, 12))
    return parts

# ------------------------------------------------------------------ moulded drawer fronts
def dense_rr(w, h, r, cx, cz, segs=4, nx=12):
    """Rounded rectangle whose long edges carry points, so that it can be bowed."""
    P = hl.rounded_rect(w, h, r, segs); n = segs + 1; out = P[:n]; a, b = P[n - 1], P[n]; out += [(a[0] + (b[0] - a[0]) * i / nx, a[1]) for i in range(1, nx)] + P[n:3 * n]; a, b = P[3 * n - 1], P[3 * n]; out += [(a[0] + (b[0] - a[0]) * i / nx, a[1]) for i in range(1, nx)] + P[3 * n:]
    return [(cx + x, cz + z) for x, z in out]

def window_front(name, w, h, t, x, y, z, frame, bow, mat):
    """Drawer front with a big window: frame = (sides, top, bottom), all edges rounded, swells forward by bow. (x, y, z): middle of its back."""
    s, tp, bt = frame; iw, ih = w - 2 * s, h - tp - bt; zc = (bt - tp) / 2; e = 0.0025; k = 0.293
    R = [(w, h, 0.0085, 0, 0), (w, h, 0.0085, 0, -(t - e)), (w - 2 * e * k, h - 2 * e * k, 0.008, 0, -(t - e * k)), (w - 2 * e, h - 2 * e, 0.007, 0, -t), (iw + 2 * e, ih + 2 * e, 0.0125, zc, -t), (iw + 2 * e * k, ih + 2 * e * k, 0.011, zc, -(t - e * k)), (iw, ih, 0.010, zc, -(t - e)), (iw, ih, 0.010, zc, 0)]
    f = lambda px: -bow * (1 - (2 * px / w) ** 2); return loft(name, [[(x + a, y + d + f(a), z + b) for a, b in dense_rr(q, p, r, 0, c)] for q, p, r, c, d in R + R[:1]], mat, False, False)          # closed behind: seen through the clear box

def pull_lip(name, x0, x1, y, z, bow, mat, deep=0.020, drop=0.0095, t=0.0026):
    """Moulded grip over the whole width, open below: fingers go behind it."""
    prof = [(0, 0), (deep - 0.0022, 0), (deep - 0.0006, -0.0007), (deep, -0.0022), (deep, -drop + 0.0010), (deep - 0.0006, -drop), (deep - 0.0018, -drop), (deep - t, -drop + 0.0010), (deep - t, -t - 0.0024), (deep - t - 0.0008, -t - 0.0008), (deep - t - 0.0024, -t), (0, -t)]
    P = [(x0 + (x1 - x0) * i / 12, y - bow * (1 - (2 * i / 12 - 1) ** 2), z) for i in range(13)]; return hl.sweep(name, P, prof, mat=mat, up=(0, 0, 1), caps=True)

def film(name, mat, x, z, w, h, uv, off=0.0004, nx=6, y=None, turn=0.0):
    """Finger marks: a thin patch that follows the front (or lies flat at y). uv: part of the picture (u0, v0, u1, v1)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); c, s = math.cos(RAD(turn)), math.sin(RAD(turn)); V = {}
    for j in range(2):
        for i in range(nx + 1): a, b = (i / nx - 0.5) * w, (j - 0.5) * h; X = x + a * c - b * s; V[i, j] = bm.verts.new((X, (front_y(X) if y is None else y) - off, z + a * s + b * c))
    for i in range(nx):
        f = bm.faces.new((V[i, 0], V[i + 1, 0], V[i + 1, 1], V[i, 1]))
        for l, (p, q) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))): l[uvl].uv = (uv[0] + (uv[2] - uv[0]) * p / nx, uv[1] + (uv[3] - uv[1]) * q)
    return hl.mesh_obj(name, bm, mat, None, uv="keep")

def seam(name, pts, mat, w=0.0008, lift=0.00015):
    """Fine dark joint: a closed line of points on a surface that looks towards +Y."""
    return hl.sweep(name, pts, [(-w / 2, -0.0002), (w / 2, -0.0002), (w / 2, lift), (-w / 2, lift)], mat=mat, closed=True, up=(0, 1, 0))

def screw(name, r, at, mat, slot, axis="z", h=None):
    """Flat round screw head with a cross recess, few triangles."""
    h = h or r * 0.35; o = hl.lathe(name, [(r, 0), (r, h * 0.55), (r * 0.82, h), (0, h)], mat=mat, n=16); q = quads(name + "_x", [(0, 0, h + 0.00005, r * 1.15, r * 0.26), (0, 0, h + 0.00006, r * 0.26, r * 1.15)], slot, "z"); o = hl.join([o, q], name)
    R = {"z": Matrix.Identity(4), "-z": Matrix.Rotation(math.pi, 4, "X"), "y": Matrix.Rotation(RAD(-90), 4, "X"), "-y": Matrix.Rotation(RAD(90), 4, "X"), "x": Matrix.Rotation(RAD(90), 4, "Y"), "-x": Matrix.Rotation(RAD(-90), 4, "Y")}[axis]; o.data.transform(R); o.location = at; return o

# ------------------------------------------------------------------ paper and magnets on the door
def paper(name, mat, back, w, h, x, z, rot=0.0, lift=0.0004, curl=(0, 0, 0, 0), bow=0.0, thick=0.0002, nx=12, ny=14):
    """Sheet on the door front. curl: how far the corners stand off (bottom left, bottom right, top right, top left). bow: the lower edge stands off."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); c, s = math.cos(RAD(rot)), math.sin(RAD(rot)); C = ((0, 0), (w, 0), (w, h), (0, h)); G = {}
    for side in (0, 1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                a, b = w * i / nx, h * j / ny; d = lift + bow * (1 - j / ny) ** 2.2
                for (cx, cy), L in zip(C, curl):
                    if L: d += L * max(0.0, 1 - math.hypot(a - cx, b - cy) / 0.075) ** 2
                X = x + (a - w / 2) * c - (b - h / 2) * s; Z = z + (a - w / 2) * s + (b - h / 2) * c; G[i, j, side] = bm.verts.new((X, front_y(X) - d - thick * (1 - side), Z))
    def face(vs, uv, m):
        f = bm.faces.new(vs); f.material_index = m
        for l, q in zip(f.loops, uv): l[uvl].uv = q
    for j in range(ny):
        for i in range(nx):
            for K in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                uv = [(a / nx, b / ny) for a, b in K]; face([G[a, b, 0] for a, b in K], uv, 0); face([G[a, b, 1] for a, b in K[::-1]], [(a * 0.1, b * 0.1) for a, b in uv[::-1]], 1)
    R = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    for k in range(len(R)): p, q = R[k], R[(k + 1) % len(R)]; face([G[(*p, 1)], G[(*q, 1)], G[(*q, 0)], G[(*p, 0)]], ((0, 0), (0.01, 0), (0.01, 0.001), (0, 0.001)), 1)
    return hl.weighted(hl.mesh_obj(name, bm, [mat, back], None, uv="keep", angle=RAD(60)))

def on_front(o, x, z, y=0.0):
    """Move a small stiff thing built at the origin (its back at y = 0) onto the door front."""
    bake(o); a = front_turn(x); o.data.transform(Matrix.Translation((x, front_y(x) - y, z)) @ Matrix.Rotation(a, 4, "Z")); return o

def magnet(name, x, z, mat, r=0.0112, h=0.0066, y=0.0006):
    """Round memo magnet: a flat disc with a 1 mm edge and a hardly domed face."""
    p = [(r - 0.0005, 0), (r, 0.0005), (r, h - 0.0011), (r - 0.0003, h - 0.0004), (r - 0.0011, h), (r * 0.55, h + 0.0003), (0, h + 0.0004)]; return on_front(hl.lathe(name, p, mat=mat, n=28, axis="y"), x, z, y)

def glyphs(name, body, size, depth, bev, mat, bold=0.0, spacing=1.0, res=3):
    """Lettering with a flat face and a bevelled edge, its back at y = 0, facing -Y."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = max(depth / 2 - bev, 1e-5); cu.bevel_depth = bev; cu.bevel_resolution = 0; cu.offset = bold - bev; cu.space_character = spacing; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = res; f = hl._font()
    if f: cu.font = f
    o = bpy.data.objects.new(name, cu); hl.link(o, None); o = hl.apply_mods(o); o.data.materials.clear(); o.data.materials.append(mat); me = o.data; cx = [min(v.co[i] for v in me.vertices) + max(v.co[i] for v in me.vertices) for i in (0, 1)]
    me.transform(Matrix.Translation((-cx[0] / 2, -cx[1] / 2, depth / 2))); me.transform(Matrix.Rotation(RAD(90), 4, "X")); me.shade_smooth(); me.set_sharp_from_angle(angle=RAD(38)); return hl.uv_box(o)

def swatch(o, cell):
    """UVs into one of the 16 fields of letters.png (40 mm of scuffed plastic each)."""
    k = lambda q: max(0.04, min(0.96, q / 0.044 + 0.5)); uv = o.data.uv_layers["UVMap"].data
    for l in o.data.loops: c = o.data.vertices[l.vertex_index].co; uv[l.index].uv = ((cell % 4 + k(c.x + c.y * 0.6)) / 4, 1 - (cell // 4 + k(c.z + c.y * 0.4)) / 4)
    return o

def letter(name, ch, x, z, mat, rot=0.0, size=0.038, cell=0):
    """Plastic alphabet magnet: flat face, crisp 0.7 mm edge, 6.5 mm deep."""
    o = glyphs(name, ch, size / 0.727, 0.0065, 0.0007, mat, bold=0.0021, res=2); swatch(o, cell); o.data.transform(Matrix.Rotation(RAD(-rot), 4, "Y")); return on_front(o, x, z, 0.0004)
