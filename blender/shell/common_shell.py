"""Shared kit of the interior shell: house facts, a fast mesh buffer, drywall, mouldings, boards, tiles, wall devices.
Used by interior.py and stairs.py. Other shell modules may import the constants (`import common_shell as cs`).

Everything is built in WORLD coordinates (metres, Blender axes); mesh objects sit at the origin and carry obj["room"].
UVs are in metres, wood grain along V. All geometry is deterministic (own seeds, no hash()).

Pictures and checks: cook/lanes/A_tools/shell_shots.py (named views of every room, light tightness, coplanar faces, colliders).
"""
import json, math, os, random, sys

import bpy
from mathutils import Matrix, Vector, noise
from mathutils.geometry import tessellate_polygon

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (_here, os.path.join(os.path.dirname(_here), "lib")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import hl  # noqa: E402

RAD = math.radians

# ------------------------------------------------------------------ facts shared by the shell modules
CASING_W = 0.089          # door and window casings (3 1/2 in), built by the openings module
CASING_REVEAL = 0.005     # the casing starts this far outside the opening edge
CASING = CASING_W + CASING_REVEAL
BASE_H, BASE_T = 0.140, 0.015          # baseboard 5 1/2 in
SHOE_H, SHOE_T = 0.019, 0.012
WALL_SKIN_EXT = 0.16      # how deep the interior reveals reach into an exterior wall (0.20 thick)
SHARED = {"door_garage_int"}   # openings in an exterior wall with a room on both sides: each room builds half of the reveal
BOARD_W = 0.19

F1, F2, F3 = 0.0, 3.40, 6.49           # finished floors
C1, C2, C3 = 3.05, 6.14, 9.09          # ceilings

# loft ceiling, underside: z = SLOPE_Z + SLOPE_K * y, mirrored about y = RIDGE_Y
SLOPE_Z, SLOPE_K, RIDGE_Y = 6.05, 0.8333, 5.9
FLAT_Y0 = (C3 - SLOPE_Z) / SLOPE_K     # 3.648, the flat part runs from here to its mirror
def slope_z(y):
    y = min(y, 2 * RIDGE_Y - y)
    return min(C3, SLOPE_Z + SLOPE_K * y)

# stairwell: floor edges and holes (see stairs.py for the flights)
VOID_X = (4.66, 7.00)     # double-height part of the foyer
F2_EDGE = [(4.66, 7.00, 4.60), (7.00, 8.13, 4.40), (8.13, 9.34, 4.136)]     # (x0, x1, y): the F2 floor starts at this y
F3_HOLE = (7.06, 9.34, 2.06, 3.87)     # x0, x1, y0, y1 of the opening in the loft floor (knee wall is open here)
EDGE_BACK = 0.085         # open floor edges carry a nosing board (stairs.py): the floor boards stop this far behind the edge
# dormer (outside and window: roof.py): inner faces of the two cheeks (the east one is flush with the loft's end wall),
# inner face of the front wall, sill board, lid, and the opening of the window unit (x0, x1, z0, z1)
DORMER = {"x": (11.26, 12.94), "y0": 1.35, "sill": 7.35, "ceil": 8.62, "window": (11.35, 12.85, 7.385, 8.55)}

def load_house(path=None):
    with open(path or f"{hl.ROOT}/spec/house.json", encoding="utf-8") as f:
        return json.load(f)

def mat_or(ctx, name, fallback):
    """A material name that other builders may not have written yet."""
    return name if name in ctx.mats.defs() else fallback

# ------------------------------------------------------------------ mesh buffer
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _norm(a):
    l = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)
def _comb(*terms):
    """Sum of (scalar, vector) pairs."""
    return tuple(sum(s * v[i] for s, v in terms) for i in range(3))

def _mix(e, o, sharp):
    """2D normal at the joint of two outline edges (nx, ny, length): weighted by length, so a small chamfer between
    two flats is shaded round and the flats stay flat. Kept separate when the joint is sharper than `sharp` degrees."""
    if e[0] * o[0] + e[1] * o[1] < math.cos(RAD(sharp)): return (e[0], e[1])
    x, y = e[0] * e[2] + o[0] * o[2], e[1] * e[2] + o[1] * o[2]; l = math.hypot(x, y) or 1
    return (x / l, y / l)

def chamfered(a0, a1, b0, b1, c=0.002):
    """Rectangle outline with cut corners, counter-clockwise, for Buf.sweep."""
    return [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]

def frame(origin, ex, ey, ez):
    """Matrix from an origin and three unit axes."""
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = ex[i], ey[i], ez[i], origin[i]
    return m

def wall_frame(p, n):
    """Local frame of a wall device: local -Y looks along the wall normal n (into the room), Z is up."""
    y = (-n[0], -n[1], 0.0)
    return frame(p, _cross(y, (0, 0, 1)), y, (0, 0, 1))

def ceil_frame(p, ang=0.0):
    """Local +Z points DOWN from a ceiling."""
    c, s = math.cos(ang), math.sin(ang)
    return frame(p, (c, s, 0), (s, -c, 0), (0, 0, -1))

class Buf:
    """Collects faces with a normal and a UV per corner, then writes one mesh object (several materials allowed).
    Winding is fixed automatically from the given normals; equal positions are welded, so islands stay connected."""

    def __init__(self, name, room):
        self.name, self.room = name, room
        self.V, self.F, self.N, self.UV, self.MI, self.mats, self._ix, self._seen = [], [], [], [], [], [], {}, set()

    def __bool__(self): return bool(self.F)

    def _mi(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)

    def _vid(self, p):
        k = (round(p[0] * 2e5), round(p[1] * 2e5), round(p[2] * 2e5))     # weld within 5 micrometres
        i = self._ix.get(k)
        if i is None:
            i = self._ix[k] = len(self.V); self.V.append(p)
        return i

    def face(self, P, N, UV, mat):
        """P: corner positions, N: one normal or one per corner, UV per corner."""
        if not isinstance(N[0], (tuple, list, Vector)): N = [N] * len(P)
        o = P[0]; Q = [_sub(p, o) for p in P]; g = (0.0, 0.0, 0.0)
        for i in range(1, len(Q) - 1):
            c = _cross(Q[i], Q[i + 1]); g = (g[0] + c[0], g[1] + c[1], g[2] + c[2])
        if _dot(g, g) < 1e-20: return
        if sum(_dot(g, n) for n in N) < 0: P, N, UV = P[::-1], N[::-1], UV[::-1]
        ids, keep = [], []
        for i, p in enumerate(P):
            v = self._vid(p)
            if v not in ids: ids.append(v); keep.append(i)
        key = frozenset(ids)
        if len(ids) < 3 or key in self._seen: return      # two bodies that touch: the shared face is needed once at most
        self._seen.add(key)
        self.F.append(ids); self.N += [N[i] for i in keep]; self.UV += [UV[i] for i in keep]; self.MI.append(self._mi(mat))

    # ---- primitives
    def quad(self, P, n, mat, uv=None):
        """Flat polygon (3 or more corners in order). uv: function(point)->(u,v), default: box projection."""
        if uv is None:
            d = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != d]
            uv = lambda p: (p[a], p[b])
        self.face([tuple(p) for p in P], n, [uv(p) for p in P], mat)

    def poly(self, O, eu, ev, n, outline, holes, mat, uv0=(0, 0)):
        """Planar polygon with holes. 2D points (u, v) in the frame O + u*eu + v*ev."""
        loops = [list(outline)] + [list(h) for h in holes]; pts = [p for l in loops for p in l]
        for tri in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in loops]):
            self.face([_comb((1, O), (pts[i][0], eu), (pts[i][1], ev)) for i in tri], n, [(pts[i][0] + uv0[0], pts[i][1] + uv0[1]) for i in tri], mat)

    def box(self, lo, hi, mat, bev=0.0015, grain=None, seed=None, M=None, skip=""):
        """Chamfered box; the chamfer is shaded round (its corners take the normals of the flat faces).
        skip: hidden sides, e.g. '-z+x'. grain: axis that V follows (default: the longest)."""
        d = [hi[i] - lo[i] for i in range(3)]
        g = "xyz".index(grain) if grain else max(range(3), key=lambda i: d[i])
        b = max(0.0, min(bev, min(d) * 0.45)); ou = ov = 0.0
        if seed is not None:
            r = random.Random(seed); ou, ov = r.uniform(0, 5), r.uniform(0, 5)
        gone = {(("xyz").index(skip[i + 1]), 1 if skip[i] == "+" else 0) for i in range(0, len(skip), 2)}
        def T(p): return p
        if M is not None:
            m = [[M[i][j] for j in range(4)] for i in range(3)]
            def T(p): return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3))
            def R(p): return tuple(m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] for i in range(3))
        else: R = T
        def corner(ax, s):
            """Vertex on the face (ax, s[ax]) next to the box corner s, pulled in by the chamfer on the other axes."""
            return tuple((hi[i] if s[i] else lo[i]) if i == ax or (i, s[i]) in gone else ((hi[i] - b) if s[i] else (lo[i] + b)) for i in range(3))      # up to a side that is left out without a chamfer: it was an open slit, a black line along the wall
        def uvs(ax, pts):
            a, c = [i for i in range(3) if i != ax]
            u, v = (c, a) if g == a else (a, c)
            return [(p[u] + ou + ax * 0.37, p[v] + ov + ax * 0.53) for p in pts]
        def nrm(ax, s): return R(tuple((1.0 if s else -1.0) if i == ax else 0.0 for i in range(3)))
        for ax in range(3):
            a, c = [i for i in range(3) if i != ax]
            for s in (0, 1):
                if (ax, s) in gone: continue
                cs = []
                for sa, sc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]; k[ax], k[a], k[c] = s, sa, sc; cs.append(corner(ax, k))
                self.face([T(p) for p in cs], nrm(ax, s), uvs(ax, cs), mat)
        if b <= 0: return
        for ax in range(3):                               # 12 edges, running along ax
            a, c = [i for i in range(3) if i != ax]
            for sa in (0, 1):
                for sc in (0, 1):
                    if (a, sa) in gone or (c, sc) in gone: continue
                    P = []; N = []
                    for sx, f in ((0, a), (1, a), (1, c), (0, c)):
                        k = [0, 0, 0]; k[ax], k[a], k[c] = sx, sa, sc
                        P.append(corner(f, k)); N.append(nrm(f, k[f]))
                    self.face([T(p) for p in P], N, uvs(a, P), mat)
        for s in ((x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)):     # 8 corners
            if any((i, s[i]) in gone for i in range(3)): continue
            P = [corner(i, s) for i in range(3)]
            self.face([T(p) for p in P], [nrm(i, s[i]) for i in range(3)], uvs(0, P), mat)

    def sweep(self, path, prof, mat, closed=False, skip=(), caps=(True, True), up=(0, 0, 1), sharp=50, seed=None, bend=25, ends=(None, None)):
        """Sweep a closed 2D outline along a 3D polyline with exact mitres.
        Outline points (a, b): a = to the LEFT of the direction of travel, b = up. skip: hidden outline edges (index of the first point).
        Path corners flatter than `bend` degrees are shaded smooth (bent rails), others are crisp mitres.
        ends: normals of the cutting planes at both ends, e.g. (0, 1, 0) for the plumb cut of a sloped rail."""
        P = [tuple(map(float, p)) for p in path]; n = len(P); m = len(prof); ns = n if closed else n - 1
        area = sum(prof[i][0] * prof[(i + 1) % m][1] - prof[(i + 1) % m][0] * prof[i][1] for i in range(m)); sg = 1 if area > 0 else -1
        e2 = []
        for i in range(m):
            dx, dy = prof[(i + 1) % m][0] - prof[i][0], prof[(i + 1) % m][1] - prof[i][1]; l = math.hypot(dx, dy) or 1
            e2.append((sg * dy / l, -sg * dx / l, l))
        pn = [(_mix(e2[i], e2[i - 1], sharp), _mix(e2[i], e2[(i + 1) % m], sharp)) for i in range(m)]     # normals at both ends of every outline edge
        per = [0.0]
        for i in range(m): per.append(per[-1] + math.dist(prof[i], prof[(i + 1) % m]))
        T = [_norm(_sub(P[(i + 1) % n], P[i])) for i in range(ns)]
        L = [_norm(_cross(up, t)) for t in T]; U = [_cross(T[i], L[i]) for i in range(ns)]
        D = [0.0]
        for i in range(ns): D.append(D[-1] + math.dist(P[i], P[(i + 1) % n]))
        ou = ov = 0.0
        if seed is not None:
            r = random.Random(seed); ou, ov = r.uniform(0, 5), r.uniform(0, 5)
        def ring(i, end):
            """Ring of segment i at its start (0) or end (1): points, along-shift, smooth frame."""
            j = (i + 1) if end else (i - 1); t = T[i]; k = (i + 1) % n if end else i
            has = closed or 0 <= j < ns; o = T[j % ns] if has else t
            nb = _norm(_comb((1, t), (1, o))); pts = []; sh = []
            if not has and ends[1 if end else 0]: nb = _norm(ends[1 if end else 0])
            for a, b in prof:
                off = _comb((a, L[i]), (b, U[i])); s = -_dot(off, nb) / _dot(t, nb)
                pts.append(_comb((1, P[k]), (1, off), (s, t))); sh.append(s)
            fl, fu = L[i], U[i]
            if has and _dot(t, o) > math.cos(RAD(bend)):
                fl = _norm(_comb((1, L[i]), (1, L[j % ns]))); fu = _norm(_comb((1, U[i]), (1, U[j % ns])))
            return pts, sh, fl, fu
        for i in range(ns):
            (A, sa, la, ua), (B, sb, lb, ub) = ring(i, 0), ring(i, 1)
            for k in range(m):
                if k in skip: continue
                q = (k + 1) % m; n0, n1 = pn[k]
                N = [_comb((n0[0], la), (n0[1], ua)), _comb((n1[0], la), (n1[1], ua)), _comb((n1[0], lb), (n1[1], ub)), _comb((n0[0], lb), (n0[1], ub))]
                self.face([A[k], A[q], B[q], B[k]], N, [(per[k] + ou, D[i] + sa[k] + ov), (per[k + 1] + ou, D[i] + sa[q] + ov), (per[k + 1] + ou, D[i + 1] + sb[q] + ov), (per[k] + ou, D[i + 1] + sb[k] + ov)], mat)
        if not closed:
            for on, i, e, sgn in ((caps[0], 0, 0, -1), (caps[1], ns - 1, 1, 1)):
                if on:
                    nb = ends[e] and _norm(ends[e])
                    if nb and _dot(nb, T[i]) * sgn < 0: nb = tuple(-x for x in nb)
                    pts = ring(i, e)[0]; nn = nb or tuple(sgn * x for x in T[i])
                    for tri in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in prof]]):
                        self.face([pts[k] for k in tri], nn, [(prof[k][0] + ou, prof[k][1] + ov) for k in tri], mat)

    def lathe(self, prof, mat, M=None, n=24, sharp=50):
        """Revolve an open outline [(r, z), ...] about local Z. The outside is to the right of the direction of travel (go up on the outside)."""
        M = M or Matrix.Identity(4); m = [[M[i][j] for j in range(4)] for i in range(3)]
        e = []
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            l = math.hypot(r1 - r0, z1 - z0) or 1; e.append(((z1 - z0) / l, -(r1 - r0) / l, l))
        acc = 0.0; rm = max(r for r, _ in prof)
        def pt(r, z, i): c, s = C[i % n]; x, y = r * c, r * s; return tuple(m[k][0] * x + m[k][1] * y + m[k][2] * z + m[k][3] for k in range(3))
        def nr(a, i): c, s = C[i % n]; x, y = a[0] * c, a[0] * s; return tuple(m[k][0] * x + m[k][1] * y + m[k][2] * a[1] for k in range(3))
        C = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        for k, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])):
            l = math.hypot(r1 - r0, z1 - z0)
            if l < 1e-9: continue
            a = _mix(e[k], e[k - 1], sharp) if k else e[k]; b = _mix(e[k], e[k + 1], sharp) if k + 1 < len(e) else e[k]
            for i in range(n):
                u0, u1 = i / n * 2 * math.pi * rm, (i + 1) / n * 2 * math.pi * rm
                if r0 < 1e-7: P, N, UV = [pt(0, z0, 0), pt(r1, z1, i), pt(r1, z1, i + 1)], [nr(a, i), nr(b, i), nr(b, i + 1)], [(u0, acc), (u0, acc + l), (u1, acc + l)]
                elif r1 < 1e-7: P, N, UV = [pt(r0, z0, i), pt(r0, z0, i + 1), pt(0, z1, 0)], [nr(a, i), nr(a, i + 1), nr(b, i)], [(u0, acc), (u1, acc), (u0, acc + l)]
                else: P, N, UV = [pt(r0, z0, i), pt(r0, z0, i + 1), pt(r1, z1, i + 1), pt(r1, z1, i)], [nr(a, i), nr(a, i + 1), nr(b, i + 1), nr(b, i)], [(u0, acc), (u1, acc), (u1, acc + l), (u0, acc + l)]
                self.face(P, N, UV, mat)
            acc += l

    def tube(self, path, r, mat, n=8, closed=False, up=(0, 0, 1), caps=(True, True)):
        self.sweep(path, [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], mat, closed, caps=caps, up=up, sharp=62, bend=50)

    # ---- result
    def obj(self, ctx, parent=None, hs=None, group=None):
        """Create the object. group: light group of an emissive mesh."""
        if not self.F: return None
        me = bpy.data.meshes.new(self.name); me.from_pydata(self.V, [], self.F)
        me.polygons.foreach_set("use_smooth", [True] * len(self.F)); me.polygons.foreach_set("material_index", self.MI)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for p in self.UV for c in p])
        for m in self.mats: me.materials.append(ctx.mat(m))
        me.update(); me.normals_split_custom_set([_norm(n) for n in self.N])
        o = bpy.data.objects.new(self.name, me); hl.link(o, parent); o["room"] = self.room
        if group: o["group"] = group; hs = {**(hs or {}), "group": group}
        if hs: ctx.hs(o, hs)
        return o

# ------------------------------------------------------------------ colliders and lights
def col(ctx, parent, lo, hi, room, rot=None, name=None):
    """Static box collider in world coordinates (rot: degrees about its centre)."""
    s = [hi[i] - lo[i] for i in range(3)]
    if min(s) < 1e-3: return None
    o = ctx.col(parent, s, [(hi[i] + lo[i]) / 2 for i in range(3)], rot or (0, 0, 0)); o["room"] = room
    return o

_hull_n = [0]
def col_hull(ctx, parent, pts, x0, x1, room, axis="x"):
    """Convex collider: an outline in the (y, z) plane (axis 'x') or the (x, z) plane (axis 'y'), pulled from x0 to x1."""
    _hull_n[0] += 1; n = len(pts); f = (lambda t, p: (t, p[0], p[1])) if axis == "x" else (lambda t, p: (p[0], t, p[1]))
    me = bpy.data.meshes.new(f"col_h{_hull_n[0]}"); me.from_pydata([f(x0, p) for p in pts] + [f(x1, p) for p in pts], [], [list(range(n)), list(range(n, 2 * n))[::-1]] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)])
    o = bpy.data.objects.new(f"col_h{_hull_n[0]}", me); hl.link(o, parent); o.hide_render = True; o.display_type = "WIRE"; o["room"] = room
    return ctx.hs(o, {"collider": "hull"})

def light(ctx, parent, name, at, room, group, watts, kind="rect", size=(0.12, 0.12), kelvin=3000, rot=(0, 0, 0)):
    """Light source for the bake. watts = electrical watts of an LED (about 100 lm per watt, also given as lumens). Rect lights shine along local -Z."""
    o = ctx.fx(name, {"light": {"group": group, "type": kind, "size": list(size), "watts": watts, "lumens": round(watts * 100), "kelvin": kelvin}}, at, parent, rot)
    o["room"] = room
    return o

# ------------------------------------------------------------------ light tightness
# Wall, ceiling and floor surfaces are single sheets that only touch in the corners: a shadow map lets the sun through there and
# through every recessed light. Closed slabs inside the construction, longer than the sheets, keep each room dark on its own.
BLOCK, B0, B1, LAP = "shell_blocker", 0.008, 0.055, 0.050      # material, front and back of a slab behind the sheet, overlap past a corner

def plate(buf, P, n, d0=B0, d1=B1):
    """Closed slab behind the flat polygon P (corners in order, room side normal n)."""
    F, G = [[_comb((1, p), (-d, n)) for p in P] for d in (d0, d1)]; c = tuple(sum(p[i] for p in P) / len(P) for i in range(3)); z = (0, 0)
    buf.face(F, n, [z] * len(P), BLOCK); buf.face(G, tuple(-x for x in n), [z] * len(P), BLOCK)
    for i in range(len(P)):
        j = (i + 1) % len(P); e = _sub(P[j], P[i]); m = _norm(_cross(e, n))
        if _dot(m, _sub(P[i], c)) < 0: m = tuple(-x for x in m)
        buf.face([F[i], F[j], G[j], G[i]], m, [z] * 4, BLOCK)

def block_rect(buf, rect, z, up, lap=(LAP, LAP, LAP, LAP)):
    """Slab above a ceiling (up=1, clear of the cans) or below a floor (up=-1). rect: x0, x1, y0, y1; lap: past each of these sides."""
    x0, x1, y0, y1 = rect[0] - lap[0], rect[1] + lap[1], rect[2] - lap[2], rect[3] + lap[3]; a, b = (0.055, 0.095) if up > 0 else (-0.100, -0.012)
    buf.box((x0, y0, z + a), (x1, y1, z + b), BLOCK, 0)

# ------------------------------------------------------------------ drywall
def cuts(a, b, at, step):
    """Grid lines from a to b through every value in `at`, never further apart than step."""
    P = sorted({round(a, 5), round(b, 5)} | {round(c, 5) for c in at if a + 1e-4 < c < b - 1e-4}); out = [P[0]]
    for p, q in zip(P, P[1:]):
        k = max(1, math.ceil((q - p) / step - 1e-6)); out += [p + (q - p) * i / k for i in range(1, k + 1)]
    return out

WAVE = 0.0009             # metres, peak hollow of a finished drywall surface
def _wave(p):
    q = Vector(p); return 0.5 + 0.38 * noise.noise(q * 0.62) + 0.22 * noise.noise(q * 1.55 + Vector((7.3, 1.9, 4.1)))

def drywall(buf, O, eu, ev, n, U, V, holes, mat, step=0.5, wave=WAVE, cans=()):
    """Rectangular plane O + u*eu + v*ev with exact rectangular holes [(u0,u1,v0,v1)] and round ones cans [(u,v,r)].
    The surface is very slightly hollow (never proud of the plane), flat at every edge, continuous between rooms."""
    H = [h for h in holes if h[1] > U[0] + 1e-4 and h[0] < U[1] - 1e-4 and h[3] > V[0] + 1e-4 and h[2] < V[1] - 1e-4]
    K = 1.45; sq = [(u - r * K, u + r * K, v - r * K, v + r * K) for u, v, r in cans]
    us = cuts(U[0], U[1], [x for h in H + sq for x in h[:2]], step); vs = cuts(V[0], V[1], [x for h in H + sq for x in h[2:]], step)
    def edge(u, v):
        d = min(u - U[0], U[1] - u, v - V[0], V[1] - v)
        for h in H + sq:
            d = min(d, math.hypot(max(h[0] - u, 0, u - h[1]), max(h[2] - v, 0, v - h[3])))
        t = min(max(d / 0.3, 0), 1); return t * t * (3 - 2 * t)
    def pos(u, v): return _comb((1, O), (u, eu), (v, ev))
    def dep(u, v): return wave * edge(u, v) * _wave(pos(u, v)) if wave else 0.0
    G = {}
    def vert(i, j):
        if (i, j) not in G:
            u, v = us[i], vs[j]; d = dep(u, v)
            if d:
                e = 0.08; gu = (dep(u + e, v) - dep(u - e, v)) / (2 * e); gv = (dep(u, v + e) - dep(u, v - e)) / (2 * e)
                N = _norm(_comb((1, n), (gu, eu), (gv, ev)))      # hollow: height = -d
            else: N = tuple(n)
            G[i, j] = (_comb((1, pos(u, v)), (-d, n)), N)
        return G[i, j]
    inside = lambda u, v, h: h[0] < u < h[1] and h[2] < v < h[3]
    tu, tv = (_dot(O, eu), _dot(O, ev))
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(inside(cu, cv, h) for h in H + sq): continue
            c = [vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)]
            uv = [(us[a] + tu, vs[b] + tv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            buf.face([p for p, _ in c], [q for _, q in c], uv, mat)
    for (u, v, r), h in zip(cans, sq):                    # square cell with a round hole
        k = 32; C = [(u + r * math.cos(2 * math.pi * a / k), v + r * math.sin(2 * math.pi * a / k)) for a in range(k)]
        Q = [(h[1], h[3]), (h[0], h[3]), (h[0], h[2]), (h[1], h[2])]         # corners at 45, 135, 225, 315 degrees
        for a in range(k):
            q = Q[a * 4 // k]; T = [q, C[a], C[(a + 1) % k]]
            buf.face([pos(*t) for t in T], tuple(n), [(t[0] + tu, t[1] + tv) for t in T], mat)
        for s in range(4):
            T = [Q[s], Q[(s + 1) % 4], C[((s + 1) * k // 4) % k]]
            buf.face([pos(*t) for t in T], tuple(n), [(t[0] + tu, t[1] + tv) for t in T], mat)

def reveals(buf, O, eu, ev, n, holes, depth, mat, V0=None, U=None):
    """The four returns of rectangular holes, going from the plane into the wall. The bottom one is left out at floor level (v0 <= V0).
    U = (u0, u1): the wall ends here, a hole that runs past the end continues on the next wall."""
    for u0, u1, v0, v1 in holes:
        a0, a1 = (max(u0, U[0]), min(u1, U[1])) if U else (u0, u1)
        sides = [(a0, v1, a1, v1, tuple(-x for x in ev))]
        if V0 is None or v0 > V0 + 0.02: sides.append((a0, v0, a1, v0, ev))
        if a0 == u0: sides.append((u0, v0, u0, v1, eu))
        if a1 == u1: sides.append((u1, v0, u1, v1, tuple(-x for x in eu)))
        for a, b, c, d, m in sides:
            P = [_comb((1, O), (a, eu), (b, ev)), _comb((1, O), (c, eu), (d, ev))]
            P += [_comb((1, P[1]), (-depth, n)), _comb((1, P[0]), (-depth, n))]; l = math.hypot(c - a, d - b)
            buf.face(P, m, [(0, 0), (0, l), (depth, l), (depth, 0)], mat)

class Seg:
    """One straight wall face of a room. p0 -> p1 in plan with the room on the LEFT."""

    def __init__(self, room, p0, p1, z0, z1, house=None, base=None, crown=None, mat="paint_wall_white", skip=(), lap=(LAP, LAP)):
        self.room, self.p0, self.p1, self.z0, self.z1, self.mat = room, p0, p1, z0, z1, mat
        self.base, self.crown, self.skip = base, crown, list(skip)      # base/crown: z of the moulding or None; skip: [(u0,u1)] without baseboard
        self.len = math.dist(p0, p1); self.t = ((p1[0] - p0[0]) / self.len, (p1[1] - p0[1]) / self.len)
        self.n = (-self.t[1], self.t[0]); self.ax = 0 if abs(self.t[0]) > 0.5 else 1
        self.half, self.ops, self.lap = 0.06, [], lap                   # lap: overlap of the blocker past both ends (-B0 at an outside corner)
        if house: self._openings(house)

    def u_of(self, c): return (c - self.p0[self.ax]) * self.t[self.ax]
    def at(self, u, z, off=0.0): return (self.p0[0] + self.t[0] * u + self.n[0] * off, self.p0[1] + self.t[1] * u + self.n[1] * off, z)

    def _openings(self, house):
        line = self.p0[1 - self.ax]; walls = {}
        for w in house["walls"]:
            a = 0 if w["a"][1] == w["b"][1] else 1; half = house["thickness"][w["kind"]] / 2
            if a == self.ax and abs(abs(w["a"][1 - a] - line) - half) < 1e-3: walls[w["id"]] = half; self.half = half
        for o in house["openings"]:
            if o["wall"] not in walls: continue
            u = sorted((self.u_of(o["from"]), self.u_of(o["to"])))
            if u[1] <= 0.01 or u[0] >= self.len - 0.01 or o["head"] <= self.z0 or o["sill"] >= self.z1: continue
            self.ops.append((u[0], u[1], o["sill"], o["head"], o))

    def build(self, buf, wave=WAVE):
        O = (self.p0[0], self.p0[1], 0.0); eu = (self.t[0], self.t[1], 0.0); n = (self.n[0], self.n[1], 0.0); H = [o[:4] for o in self.ops]
        drywall(buf, O, eu, (0, 0, 1), n, (0, self.len), (self.z0, self.z1), H, self.mat, wave=wave)
        for a, b, c, d, o in self.ops:
            deep = WALL_SKIN_EXT if self.half > 0.08 and o.get("id") not in SHARED else self.half
            reveals(buf, O, eu, (0, 0, 1), n, [(a, b, max(c, self.z0), min(d, self.z1))], deep, self.mat, self.z0, (0, self.len))

    def solids(self, ua, ub, za, zb, d0, d1, gap=0.0):
        """Boxes (lo, hi) of the wall between the depths d0 and d1 behind its face, around the openings (each widened by gap)."""
        H = [(o[0] - gap, o[1] + gap, o[2] - gap, o[3] + gap) for o in self.ops]; us = sorted({ua, ub} | {min(max(x, ua), ub) for o in H for x in o[:2]})
        for a, b in zip(us, us[1:]):
            if b - a < 1e-3: continue
            z = za
            for o in sorted((o for o in H if o[0] < (a + b) / 2 < o[1]), key=lambda o: o[2]) + [(0, 0, zb, zb)]:
                if o[2] - z > 1e-3:
                    p, q = self.at(a, z, -d0), self.at(b, min(o[2], zb), -d1); yield [min(p[i], q[i]) for i in range(3)], [max(p[i], q[i]) for i in range(3)]
                z = max(z, o[3])

    def colliders(self, ctx, parent):
        """Boxes from the face to the wall's centre line, so each room is closed on its own."""
        for lo, hi in self.solids(0.0, self.len, self.z0, self.z1, 0.0, self.half): col(ctx, parent, lo, hi, self.room)

    def blockers(self, buf, below=0.10, above=0.09):
        """Shadow slabs inside the wall, past the ends, the floor and the ceiling."""
        for lo, hi in self.solids(-self.lap[0], self.len + self.lap[1], self.z0 - below, self.z1 + above, B0, min(self.half - 0.004, 0.09), 0.004): buf.box(lo, hi, BLOCK, 0)

    def free(self, z, margin, skip=True):
        """Stretches of this wall without an opening at height z (openings widened by margin)."""
        bad = [(o[0] - margin, o[1] + margin) for o in self.ops if o[2] - margin < z < o[3] + margin] + (self.skip if skip else [])
        out, u = [], 0.0
        for a, b in sorted(bad):
            if a > u + 1e-4: out.append((u, min(a, self.len)))
            u = max(u, b)
        if u < self.len - 1e-4: out.append((u, self.len))
        return out

def moulding_runs(segs, kind):
    """Continuous polylines of a moulding ('base' | 'crown') around consecutive segments: [(points, z, closed, [seg])]."""
    items = []
    for s in segs:
        z = getattr(s, kind)
        if z is None: continue
        fr = s.free(z + 0.05, CASING) if kind == "base" else [(0.0, s.len)]
        for a, b in fr:
            if b - a > 0.012: items.append((s, a, b, z))
    runs = []
    for s, a, b, z in items:
        p, q = s.at(a, z), s.at(b, z)
        if runs and runs[-1][1] == z and math.dist(runs[-1][0][-1], p) < 1e-3: runs[-1][0].append(q)
        else: runs.append([[p, q], z, False])
    if len(runs) > 1 and runs[0][1] == runs[-1][1] and math.dist(runs[-1][0][-1], runs[0][0][0]) < 1e-3:
        last = runs.pop(); runs[0][0] = last[0] + runs[0][0][1:]
    for r in runs:
        P = [r[0][0]]
        for i in range(1, len(r[0]) - 1):                 # drop points on a straight line
            a, b, c = r[0][i - 1], r[0][i], r[0][i + 1]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-6: P.append(b)
        P.append(r[0][-1])
        if math.dist(P[0], P[-1]) < 1e-3: P.pop(); r[2] = True
        r[0] = P
    return runs

# outlines (a = away from the wall, b = up), closed; edge 0 is the wall side or the floor side and is hidden
def _arc(cx, cy, r, a0, a1, k): return [(cx + r * math.cos(RAD(a0 + (a1 - a0) * i / k)), cy + r * math.sin(RAD(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]
BASE_PROF = [(0, BASE_H), (0, 0), (BASE_T, 0), (BASE_T, 0.103)] + _arc(BASE_T - 0.0035, 0.1065, 0.0035, -90, 0, 3)[1:] + _arc(BASE_T - 0.0035, 0.1095, 0.0035, 0, 90, 3) + \
            [(0.0095, 0.1145), (0.0082, 0.122), (0.0072, 0.130)] + _arc(0.0042, 0.137, 0.003, 0, 90, 3)
SHOE_PROF = [(0, SHOE_H), (0, 0), (SHOE_T, 0)] + [(SHOE_T * math.cos(RAD(a)), 0.003 + (SHOE_H - 0.003) * math.sin(RAD(a))) for a in (0, 18, 36, 54, 72)] + [(0.0015, SHOE_H)]
_K = 1.2                  # crown: 110 mm high, 96 mm deep (5 1/4 in stock at its spring angle)
_cove = [(0.014 + 0.056 * (1 - math.sin(RAD(a))), -0.018 - 0.056 * (1 - math.cos(RAD(a)))) for a in range(0, 91, 9)]
CROWN_PROF = [(a * _K, b * _K) for a, b in [(0, 0), (0, -0.092), (0.007, -0.092), (0.0085, -0.0905), (0.0085, -0.082), (0.0125, -0.079)] + _cove[::-1] + [(0.0725, -0.016), (0.0725, -0.0095), (0.080, -0.008), (0.080, 0)]]

def baseboard(buf, path, closed=False, mat="paint_trim_white", shoe=True, caps=(True, True)):
    """Baseboard and shoe moulding along a plan polyline (3D points at floor height), room on the left."""
    buf.sweep(path, BASE_PROF, mat, closed, skip=(0, 1), caps=caps)
    if shoe:
        n = len(path); P = [tuple(p) for p in path]; q = []        # the shoe sits in front of the baseboard: offset the path by its thickness
        for i in range(n):
            d = []
            for a, b in ((i - 1, i), (i, i + 1)):
                if closed or (0 <= a and b < n): t = _norm(_sub(P[b % n], P[a % n])); d.append((-t[1], t[0]))
            m = d[0] if len(d) == 1 else tuple((d[0][k] + d[1][k]) / (1 + d[0][0] * d[1][0] + d[0][1] * d[1][1]) for k in (0, 1))
            q.append((P[i][0] + m[0] * BASE_T, P[i][1] + m[1] * BASE_T, P[i][2]))
        buf.sweep(q, SHOE_PROF, mat, closed, skip=(0, 1), caps=caps)

def crown(buf, path, closed=False, mat="paint_trim_white", caps=(True, True)):
    """Crown moulding along a plan polyline at ceiling height, room on the left."""
    buf.sweep(path, CROWN_PROF, mat, closed, skip=(0, len(CROWN_PROF) - 1), caps=caps)

# ------------------------------------------------------------------ boards and tiles
def clip_poly(poly, flags, x0, x1, y0, y1):
    """Clip a convex polygon to a rectangle. flags[i] marks edge i (point i to i+1) as a real edge; cut edges become False."""
    for ax, lim, s in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out, fl = [], []; m = len(poly)
        for i in range(m):
            a, b = poly[i], poly[(i + 1) % m]; da, db = s * (a[ax] - lim), s * (b[ax] - lim)
            if da >= -1e-9:
                out.append(a); fl.append(flags[i])
                if db < -1e-9:
                    t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); fl.append(False)
            elif db > 1e-9:
                t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); fl.append(flags[i])
        poly, flags = [], []
        for i, p in enumerate(out):                       # remove zero-length edges
            if math.dist(p, out[(i + 1) % len(out)]) > 1e-6: poly.append(p); flags.append(fl[i])
        if len(poly) < 3: return [], []
    return poly, flags

def slab(buf, poly, flags, z, bev, drop, tilt, uv, mat):
    """Flat top of a board or tile (counter-clockwise plan polygon) with a micro-bevel falling `drop` on its real edges."""
    m = len(poly); L = []
    for i in range(m):
        a, b = poly[i], poly[(i + 1) % m]; l = math.dist(a, b); nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l      # inward
        o = bev if flags[i] else 0.0; L.append((nx, ny, nx * a[0] + ny * a[1] + o))
    I = []
    for i in range(m):
        (a, b, c), (d, e, f) = L[i - 1], L[i]; det = a * e - b * d
        I.append(poly[i] if abs(det) < 1e-9 else ((c * e - b * f) / det, (a * f - c * d) / det))
    N = _norm((tilt[0], tilt[1], 1))                      # only the normal is tilted: boards and tiles catch the light one by one
    buf.face([(*p, z) for p in I], N, [uv(p) for p in I], mat)
    for i in range(m):
        if not flags[i]: continue
        j = (i + 1) % m; nx, ny, _ = L[i]; E = _norm((N[0] - nx * 0.9, N[1] - ny * 0.9, N[2]))
        Q = [I[i], I[j], poly[j], poly[i]]
        buf.face([(*Q[0], z), (*Q[1], z), (*Q[2], z - drop), (*Q[3], z - drop)], [N, N, E, E], [uv(p) for p in Q], mat)

def board_rows(x0, x1, y0, y1, seed, w=BOARD_W, lo=0.75, hi=2.45, stagger=0.28):
    """Board layout of a whole storey, boards along X: [(ya, yb, [(xa, xb, seed)])]. Joints keep their distance from the two rows before."""
    r = random.Random(seed); rows = []; prev = [[], []]; y = y0; k = 0
    while y < y1 - 1e-6:
        x = x0 - r.uniform(0, 1.6); row = []; J = []
        while x < x1:
            best = None
            for _ in range(24):
                e = x + r.uniform(lo, hi); d = min([abs(e - j) for j in prev[0]] + [abs(e - j) * 1.6 for j in prev[1]] + [9])
                if best is None or d > best[0]: best = (d, e)
                if d > stagger: best = (d, e); break
            row.append((x, best[1], r.randrange(1 << 30))); J.append(best[1]); x = best[1]
        rows.append((y, y + w, row)); prev = [J, prev[0]]; y += w; k += 1
    return rows

SHRUNK = 0.06                     # share of the boards that lost more width than the others in the dry months: 2 mm on their side of the joint instead of 0.8 to 1.5
def boards(buf_of, rects, rows, z, mat, bev=0.0011, drop=0.0014, fresh=None):
    """Lay boards into rectangles [(room | function(x)->room, x0, x1, y0, y1)]. buf_of(room) -> Buf. mat: name or list of names (picked per board).
    Boards that pass from one rectangle to the next keep their grain and have no false joint. Every board has a joint of its own width (from its seed, so it is the same in both
    rectangles), but all are equally deep: where two boards meet at different depths one could look under the floor. fresh: {seed: material} of boards that were put in later: tight joints,
    and they sit a little less level than the old ones (seen in the shine only)."""
    mats = mat if isinstance(mat, (list, tuple)) else [mat]
    for room, x0, x1, y0, y1 in rects:
        for ya, yb, row in rows:
            if yb <= y0 + 1e-6 or ya >= y1 - 1e-6: continue
            for xa, xb, sd in row:
                if xb <= x0 + 1e-6 or xa >= x1 - 1e-6: continue
                r = random.Random(sd); ou, ov = r.uniform(0, 9), r.uniform(0, 9); tilt = (r.gauss(0, 0.0011), r.gauss(0, 0.0016)); m = mats[r.randrange(len(mats))]; own = bev * (r.uniform(1.7, 2.0) if r.random() < SHRUNK else r.uniform(0.7, 1.4))
                if fresh and sd in fresh: m, own, tilt = fresh[sd], bev * 0.55, (tilt[0] * 1.8, tilt[1] * 1.8)
                poly, fl = clip_poly([(xa, ya), (xb, ya), (xb, yb), (xa, yb)], [True] * 4, x0, x1, y0, y1)
                if not poly: continue
                k = min(1.0, 0.4 * min(max(p[i] for p in poly) - min(p[i] for p in poly) for i in (0, 1)) / own)          # a sliver beside a cut is thinner than the bevel, which would turn it inside out
                slab(buf_of(room((xa + xb) / 2) if callable(room) else room), poly, fl, z, own * k, drop * k, tilt, lambda p: (p[1] - ya + ou, p[0] - xa + ov), m)

def tiles(buf, rects, z, pattern, size, grout, mat, grout_mat, seed=0, origin=(0, 0), along="x", edge=None):
    """Real tiles in real grout. pattern: 'bond' (running bond, one third offset, size = (long, short)) or 'hex' (size = flat to flat).
    edge = (material, (west, east, south, north)): along the walls of the first rectangle the grout is darker for so many metres, there the mop leaves what it pushes along."""
    r0 = random.Random(seed); drop = 0.0017
    for n, (x0, x1, y0, y1) in enumerate(rects):
        a, b, c, d = (x0, x1, y0, y1) if edge is None or n else (x0 + edge[1][0], x1 - edge[1][1], y0 + edge[1][2], y1 - edge[1][3])
        for p, q, u, v, m in ((a, b, c, d, grout_mat), (x0, a, y0, y1, edge and edge[0]), (b, x1, y0, y1, edge and edge[0]), (a, b, y0, c, edge and edge[0]), (a, b, d, y1, edge and edge[0])):
            if q - p > 1e-6 and v - u > 1e-6: buf.face([(p, u, z - drop), (q, u, z - drop), (q, v, z - drop), (p, v, z - drop)], (0, 0, 1), [(p, u), (q, u), (q, v), (p, v)], m)
        T = []
        if pattern == "bond":
            L, S = size; a0, a1, b0, b1 = (x0, x1, y0, y1) if along == "x" else (y0, y1, x0, x1); oa, ob = origin if along == "x" else origin[::-1]
            for j in range(math.floor((b0 - ob) / S), math.ceil((b1 - ob) / S)):
                sh = oa + (j % 3) * L / 3
                for i in range(math.floor((a0 - sh) / L), math.ceil((a1 - sh) / L)):
                    p, q, g = sh + i * L, ob + j * S, grout / 2; c = [(p + g, q + g), (p + L - g, q + g), (p + L - g, q + S - g), (p + g, q + S - g)]
                    T.append(((i, j), c if along == "x" else [(b, a) for a, b in c][::-1]))
        else:
            d = size; R = (d - grout) / math.sqrt(3); dy = d * math.sqrt(3) / 2
            for j in range(math.floor((y0 - origin[1]) / dy) - 1, math.ceil((y1 - origin[1]) / dy) + 2):
                for i in range(math.floor((x0 - origin[0]) / d) - 1, math.ceil((x1 - origin[0]) / d) + 2):
                    cx, cy = origin[0] + (i + (j % 2) / 2) * d, origin[1] + j * dy
                    T.append(((i, j), [(cx + R * math.cos(RAD(60 * k + 30)), cy + R * math.sin(RAD(60 * k + 30))) for k in range(6)]))
        for (i, j), c in T:
            poly, fl = clip_poly(c, [True] * len(c), x0, x1, y0, y1)
            if not poly: continue
            r = random.Random((i * 7919 + j * 104729 + seed) & 0xffffffff); ou, ov = r.uniform(0, 6), r.uniform(0, 6); fx = r.choice((-1, 1))
            up = (lambda p: (p[1] + ou, p[0] * fx + ov)) if along == "x" else (lambda p: (p[0] + ou, p[1] * fx + ov))
            slab(buf, poly, fl, z + r.uniform(-0.00025, 0.0001), 0.0013, drop, (r.gauss(0, 0.0009), r.gauss(0, 0.0009)), up, mat)

# ------------------------------------------------------------------ wall devices (local frame: front towards -Y, origin on the wall face)
PLATE_H, GANG = 0.1165, 0.0465
def _plate(buf, M, w, h, holes, mat, t=0.0052, bev=0.0022, well=0.0035):
    """Screwless cover plate with rectangular or free-form openings [(outline, floor material)]."""
    O = tuple(M.translation); ex, ey, ez = (tuple(M.col[i][:3]) for i in range(3)); n = tuple(-x for x in ey)
    P = lambda x, y, z: _comb((1, O), (x, ex), (y, ey), (z, ez))
    a, b = w / 2, h / 2; o = [(-a, -b), (a, -b), (a, b), (-a, b)]; i = [(x - math.copysign(bev, x), z - math.copysign(bev, z)) for x, z in o]
    buf.poly(P(0, -t, 0), ex, ez, n, i, [q for q, _ in holes], mat)
    for k in range(4):
        j = (k + 1) % 4; mx, mz = (o[k][0] + o[j][0]) / 2, (o[k][1] + o[j][1]) / 2; s = _norm(_comb((mx, ex), (mz, ez)))
        E = [P(i[k][0], -t, i[k][1]), P(i[j][0], -t, i[j][1]), P(o[j][0], -t + bev * 0.75, o[j][1]), P(o[k][0], -t + bev * 0.75, o[k][1])]
        buf.face(E, [n, n, s, s], [(0, 0), (0, 0.1), (0.002, 0.1), (0.002, 0)], mat)
        buf.face([E[3], E[2], P(o[j][0], 0, o[j][1]), P(o[k][0], 0, o[k][1])], s, [(0, 0), (0, 0.1), (0.004, 0.1), (0.004, 0)], mat)
    for q, fm in holes:
        cx, cz = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        for k in range(len(q)):
            c, d = q[k], q[(k + 1) % len(q)]; s = _norm(_comb((cx - (c[0] + d[0]) / 2, ex), (cz - (c[1] + d[1]) / 2, ez)))
            buf.face([P(c[0], -t, c[1]), P(d[0], -t, d[1]), P(d[0], -t + well, d[1]), P(c[0], -t + well, c[1])], s, [(0, 0), (0, 0.01), (0.003, 0.01), (0.003, 0)], mat)
        buf.poly(P(0, -t + well, 0), ex, ez, n, q, [], fm)

def _by_hand(p, n):
    """Frame of a cover plate, turned by up to 0.7 degrees: nobody screws them on dead level."""
    return wall_frame(p, n) @ Matrix.Rotation(RAD(max(-0.7, min(0.7, random.Random(round(p[0] * 911 + p[1] * 3571 + p[2] * 77)).gauss(0, 0.35)))), 4, "Y")

def _rect(cx, cz, w, h): return [(cx - w / 2, cz - h / 2), (cx + w / 2, cz - h / 2), (cx + w / 2, cz + h / 2), (cx - w / 2, cz + h / 2)]

def outlet(buf, p, n, mat="plastic_white"):
    """Duplex receptacle (decorator style) with real slots. p = centre on the wall face, n = wall normal in plan."""
    M = _by_hand(p, n); dark = "plastic_black"
    _plate(buf, M, 0.0745, PLATE_H, [(_rect(0, 0, 0.0338, 0.0672), mat)], mat)
    O = tuple(M.translation); y = 0.0026; F = frame(_comb((1, O), (-y, tuple(M.col[1][:3]))), *(tuple(M.col[i][:3]) for i in range(3)))
    H = []
    for s in (-1, 1):
        cz = s * 0.0178
        H += [(_rect(-0.0063, cz + 0.004, 0.0021, 0.0088), dark), (_rect(0.0063, cz + 0.004, 0.0021, 0.0072), dark),
              ([(0.0026 * math.cos(RAD(a)), cz - 0.0078 + 0.0026 * math.sin(RAD(a))) for a in range(0, 181, 30)] + [(-0.0026, cz - 0.0098), (0.0026, cz - 0.0098)], dark)]
    _plate(buf, F, 0.0330, 0.0664, H, mat, t=0.0030, bev=0.0008, well=0.0024)

_paddle = {}
def _paddle_mesh(ctx, mat):
    """Decorator rocker: slightly hollow face, pivot on local X in the middle."""
    me = _paddle.get(mat)
    try:
        if me and me.name: return me
    except ReferenceError: pass
    b = Buf("switch_paddle", "x"); w, h = 0.0322, 0.0658
    prof = [(-h / 2, 0.003), (-h / 2, -0.0034), (-h / 2 + 0.0008, -0.0042)] + [(z, -0.0037 - 0.0005 * (abs(z) / (h / 2 - 0.004)) ** 2) for z in (-h / 2 + 0.004, -0.015, 0.0, 0.015, h / 2 - 0.004)] + [(h / 2 - 0.0008, -0.0042), (h / 2, -0.0034), (h / 2, 0.003)]
    # sweep along local X: left of travel = +Y, up = +Z
    b.sweep([(-w / 2, 0, 0), (w / 2, 0, 0)], [(y, z) for z, y in prof], mat, skip=(len(prof) - 1,), sharp=30)
    o = b.obj(ctx); me = o.data; bpy.data.objects.remove(o); _paddle[mat] = me
    return me

def switch(ctx, buf, parent, p, n, groups, name="light switch", mat="plastic_white"):
    """Wall switch with one rocker per light group. The rockers are jointed objects (toggle about local X)."""
    M = _by_hand(p, n); k = len(groups); xs = [(i - (k - 1) / 2) * GANG for i in range(k)]
    _plate(buf, M, 0.0745 + (k - 1) * GANG, PLATE_H, [(_rect(x, 0, 0.0336, 0.0672), mat) for x in xs], mat)
    ex, ey, ez = (tuple(M.col[i][:3]) for i in range(3)); out = []
    for x, g in zip(xs, groups):
        o = bpy.data.objects.new(f"switch_{buf.room}_{g}", _paddle_mesh(ctx, mat)); hl.link(o, parent)
        o.matrix_local = frame(_comb((1, p), (x, ex), (-0.0040, ey)), ex, ey, ez); o["room"] = buf.room
        label = g.split("_", 1)[-1] if g[:1] == "f" and g[1:2].isdigit() else g
        ctx.hs(o, {"joint": "toggle", "axis": "x", "min": -4, "max": 4, "name": name if k == 1 else f"{label.replace('_main', '').replace('_', ' ')} light", "feel": "switch", "light": g})
        c = ctx.col(o, (0.032, 0.008, 0.066), (0, 0, 0)); c["room"] = buf.room; out.append(o)
    return out

_detector = [None]
def smoke_detector(ctx, parent, p, room, mat="plastic_white", ajar=False):
    """Smoke detector below a ceiling. A press on it is the test button (app/src/behaviors/smoke_alarm.js). ajar: the cover was not quite turned shut after the new battery (a mesh of its own)."""
    try: me = _detector[0] if _detector[0] and _detector[0].name else None
    except ReferenceError: me = None
    if ajar: me = _detector_mesh(ctx, mat, True)
    elif me is None: me = _detector[0] = _detector_mesh(ctx, mat)
    o = bpy.data.objects.new(f"smoke_detector_{room}", me); hl.link(o, parent); o.location = p; o.rotation_euler = (0, 0, random.Random(round(p[0] * 911 + p[1] * 3571)).uniform(0, 6.28)); o["room"] = room
    ctx.hs(o, {"behavior": "smoke_alarm", "name": "smoke detector"}); c = ctx.col(o, (0.13, 0.13, 0.042), (0, 0, -0.021)); c["room"] = room
    return o

def _detector_mesh(ctx, mat, ajar=False):
    M = ceil_frame((0, 0, 0)); buf = Buf("smoke_detector", "x"); base = [(0.070, 0.0), (0.070, 0.006), (0.066, 0.010), (0.063, 0.011)]
    if ajar: buf.lathe([*base, (0, 0.011)], mat, M, 40, 32); M = M @ Matrix.Translation((0, 0, 0.0022)) @ Matrix.Rotation(RAD(1.3), 4, "X"); base = [(0, 0.0114), (0.063, 0.0114)]      # 2 mm open, and 1.5 mm more on one side
    buf.lathe([*base, (0.063, 0.0165), (0.0655, 0.0175), (0.0640, 0.030), (0.0570, 0.0375), (0.030, 0.0405), (0.0195, 0.0405), (0.0190, 0.0395), (0.0185, 0.0395), (0.0175, 0.0415), (0, 0.0425)], mat, M, 40, 32)
    for a in range(0, 360, 15):                           # vent ribs in the shadow gap
        c, s = math.cos(RAD(a)), math.sin(RAD(a)); F = M @ frame((0.0645 * c, 0.0645 * s, 0.0138), (c, s, 0), (-s, c, 0), (0, 0, 1)); buf.box((-0.0015, -0.0012, -0.0028), (0.0010, 0.0012, 0.0028), mat, 0, M=F)
    if ajar: import leftover_life as life; life.on_cover(buf, "nine", M, 0.0435, 0.0390, 6.3, 74)      # sticker with the date of the battery
    o = buf.obj(ctx); me = o.data; bpy.data.objects.remove(o); return me

def register(buf, p, size, normal, mat, dark="metal_black", rot=0.0, louvre=0.0155):
    """Supply register or return grille. normal '+z' (floor), '-z' (ceiling) or a plan normal (wall). size = (long, short)."""
    if normal == "+z": M = frame(p, (math.cos(rot), math.sin(rot), 0), (-math.sin(rot), math.cos(rot), 0), (0, 0, 1))
    elif normal == "-z": M = ceil_frame(p, rot)
    else: M = wall_frame(p, normal) @ Matrix.Rotation(RAD(90), 4, "X")      # local +Z looks into the room
    L, S = size; r = 0.022 if normal != "+z" else 0.016; t = 0.0045 if normal != "+z" else 0.0048
    for a, b in (((-L / 2, -S / 2, 0), (L / 2, -S / 2 + r, t)), ((-L / 2, S / 2 - r, 0), (L / 2, S / 2, t)), ((-L / 2, -S / 2 + r, 0), (-L / 2 + r, S / 2 - r, t)), ((L / 2 - r, -S / 2 + r, 0), (L / 2, S / 2 - r, t))):
        buf.box(a, b, mat, 0.0012, M=M, skip="-z")
    il, iw = L - 2 * r, S - 2 * r; P = lambda x, y, z: tuple(M @ Vector((x, y, z)))
    buf.face([P(-il / 2, -iw / 2, 0.0004), P(il / 2, -iw / 2, 0.0004), P(il / 2, iw / 2, 0.0004), P(-il / 2, iw / 2, 0.0004)], tuple(M.col[2][:3]), [(0, 0), (il, 0), (il, iw), (0, iw)], dark)
    k = max(2, round(iw / louvre)); g = iw / k
    for i in range(k):                                    # tilted blades along the long side
        lean = 28 if normal != "+z" else 18 * ((i + 0.5 > k / 2) - (i + 0.5 < k / 2))          # floor: blades of 9 mm between 1.1 and 4.1 mm, the dark below them shows as gaps. Two-way as sold: they lean away from the
        F = M @ Matrix.Translation((0, -iw / 2 + (i + 0.5) * g, t * 0.55)) @ Matrix.Rotation(RAD(lean), 4, "X")          # middle on both sides. When all leaned one way the whole grille mirrored the window as three bright panes
        w = g * 0.62; buf.box((-il / 2, -w / 2, -0.0007), (il / 2, w / 2, 0.0007), mat, 0, M=F)
    for x in ((-il / 6, il / 6) if L < 0.45 else [il * (i / 6 - 0.5) for i in range(1, 6)]):
        buf.box((x - 0.0025, -iw / 2, 0.0006), (x + 0.0025, iw / 2, t * 0.95), mat, 0.0005, M=M)
