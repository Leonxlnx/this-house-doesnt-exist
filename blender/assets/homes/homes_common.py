"""Kit of the pack "homes": neighbour houses, fences, gates. Everything here is plain Python (tuples, no bpy) except Mesh.obj, so that
cook/lanes/C_tools/homes_test.py can build every house without Blender and check it by numbers.

Conventions: metres, z = 0 is the ground at the house, front looks to -Y, x to the right when you stand in front.
Materials: "p:<name>" is a colour of homes_palette.json (all painted and plain things share ONE material homes_paint, so a house costs few draw calls);
every other string is a material of materials/c_homes.json. Textured faces have UVs in metres, u level and v up on walls, v up the slope on roofs.
lod 0: walked past (within 25 m). lod 1: across the street or behind trees. lod 2: end of the street, silhouettes over the fence."""
import json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
with open(os.path.join(HERE, "homes_palette.json"), encoding="utf-8") as _f: PALETTE = {k: i for i, k in enumerate(k for k in json.load(_f) if k[0] != "_")}

def add(*t): return (sum(s * v[0] for s, v in t), sum(s * v[1] for s, v in t), sum(s * v[2] for s, v in t))
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): l = math.sqrt(dot(a, a)) or 1.0; return (a[0] / l, a[1] / l, a[2] / l)
def neg(a): return (-a[0], -a[1], -a[2])
def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
ID = ((0.0, 0.0, 0.0), X, Y, Z)                         # a frame: origin and three axes
def at(fr, p): O, a, b, c = fr; return tuple(O[i] + a[i] * p[0] + b[i] * p[1] + c[i] * p[2] for i in range(3))
def turn(fr, v): _, a, b, c = fr; return tuple(a[i] * v[0] + b[i] * v[1] + c[i] * v[2] for i in range(3))
def rotz(O, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return (O, (c, s, 0.0), (-s, c, 0.0), Z)
def sub_frame(fr, O, a=X, b=Y, c=Z): return (at(fr, O), turn(fr, a), turn(fr, b), turn(fr, c))

# ------------------------------------------------------------------ mesh
class Mesh:
    """Faces with one normal and one UV per corner. The winding follows the normals. mirror=True builds the house left to right."""
    def __init__(self, name="homes", lod=0, seed=0, mirror=False):
        self.name, self.lod, self.mirror = name, lod, mirror; self.F = []; self.r = random.Random(f"{name}{seed}"); self.tone = 0.0; self.clean = False

    def puv(self, name, p, tone):
        """Place in the paint box: every part keeps its own tone, the foot of the house is a little dusty."""
        n = PALETTE[name]; h = (abs(tone) * 7.317 + 0.137) % 1.0; d = 0.05 if self.clean else 0.03 + 0.20 * h * h + (0.16 + 0.44 * ((h * 5.21) % 1.0)) * max(0.0, 1 - max(p[2], 0) / 0.55) ** 2      # h: another share for every part, from its tone
        return ((n % 16 + 0.5 + 0.38 * max(-1.0, min(1.0, tone))) / 16, 1 - (n // 16 + 0.06 + 0.86 * min(d, 1.0)) / 16)

    def face(self, P, N, mat, UV=None, tone=None):
        """P: corners in order. N: one normal or one per corner. UV: per corner in metres (default: level and up)."""
        if len(P) < 3: return
        if N is None: N = norm(cross(sub(P[1], P[0]), sub(P[2], P[0])))
        if not isinstance(N[0], (tuple, list)): N = [N] * len(P)
        g = (0.0, 0.0, 0.0); o = P[0]
        for i in range(1, len(P) - 1): g = add((1, g), (1, cross(sub(P[i], o), sub(P[i + 1], o))))
        if dot(g, g) < 1e-16: return
        if sum(dot(g, n) for n in N) < 0: P = P[::-1]; N = N[::-1]; UV = UV[::-1] if UV else None
        if mat[:2] == "p:":
            t = self.tone if tone is None else tone; UV = [self.puv(mat[2:], p, t) for p in P]; mat = "homes_paint"
        elif UV is None:
            n = norm(g); a = max(range(3), key=lambda i: abs(n[i]))
            UV = [(p[1] * (1 if n[0] > 0 else -1), p[2]) if a == 0 else (p[0] * (1 if n[1] < 0 else -1), p[2]) if a == 1 else (p[0], p[1]) for p in P]
        if self.mirror: P = [(-p[0], p[1], p[2]) for p in P][::-1]; N = [(-n[0], n[1], n[2]) for n in N][::-1]; UV = UV[::-1]
        self.F.append((P, N, UV, mat))

    def quad(self, fr, P, n, mat, UV=None, tone=None): self.face([at(fr, p) for p in P], turn(fr, n), mat, UV, tone)

    def box(self, fr, lo, hi, mat, bev=0.0, skip="", tone=None, grain=None, uv0=None, clip=0.0):
        """Box in a frame. skip: hidden sides like '-z+y'. bev: chamfer shaded round. grain: axis that V follows on textured boxes (default the longest), uv0: UV offset.
        clip: cuts the two upper corners seen along y (dog-eared fence board)."""
        d = [hi[i] - lo[i] for i in range(3)]
        if min(d) < 1e-5: return
        tone = (self.r.uniform(-0.5, 0.5) if tone is None else tone); gone = {("xyz".index(skip[i + 1]), skip[i] == "+") for i in range(0, len(skip), 2)}; g = "xyz".index(grain) if grain else max(range(3), key=lambda i: d[i]); b = min(bev, min(d) * 0.4)
        ou, ov = uv0 or ((self.r.randrange(24) * BRICK, self.r.randrange(9) * 2 * COURSE) if mat[:11] == "homes_brick" else (0.0, 0.0)); wood = mat[:2] != "p:"
        def uv(ax, p):
            a, c = [i for i in range(3) if i != ax]; u, v = (c, a) if g == a else (a, c); return (p[u] - lo[u] + ou, p[v] - lo[v] + ov)
        def corner(ax, s): return tuple((hi[i] if s[i] else lo[i]) if i == ax else ((hi[i] - b) if s[i] else (lo[i] + b)) for i in range(3))
        def nr(ax, s): return tuple((1.0 if s else -1.0) if i == ax else 0.0 for i in range(3))
        def put(P, N, ax): self.face([at(fr, p) for p in P], [turn(fr, n) for n in N], mat, [uv(ax, p) for p in P] if wood else None, tone)
        if clip:                                             # outline in x, z with cut corners, no chamfer
            (x0, y0, z0), (x1, y1, z1) = lo, hi; O = [(x0, z0), (x1, z0), (x1, z1 - clip), (x1 - clip, z1), (x0 + clip, z1), (x0, z1 - clip)]
            for y, s in ((y0, -1.0), (y1, 1.0)): put([(x, y, z) for x, z in O], [(0, s, 0)] * 6, 1)
            for i in range(6):
                (ax_, az), (bx, bz) = O[i], O[(i + 1) % 6]; n = norm((bz - az, 0.0, -(bx - ax_))); ax = 0 if abs(n[0]) > 0.9 else 2
                put([(ax_, y0, az), (bx, y0, bz), (bx, y1, bz), (ax_, y1, az)], [n] * 4, ax)
            return
        for ax in range(3):
            a, c = [i for i in range(3) if i != ax]
            for s in (0, 1):
                if (ax, bool(s)) in gone: continue
                P = []
                for sa, sc in ((0, 0), (1, 0), (1, 1), (0, 1)): k = [0, 0, 0]; k[ax], k[a], k[c] = s, sa, sc; P.append(corner(ax, k))
                put(P, [nr(ax, s)] * 4, ax)
        if b <= 0: return
        for ax in range(3):
            a, c = [i for i in range(3) if i != ax]
            for sa in (0, 1):
                for sc in (0, 1):
                    if (a, bool(sa)) in gone or (c, bool(sc)) in gone: continue
                    P, N = [], []
                    for sx, f in ((0, a), (1, a), (1, c), (0, c)): k = [0, 0, 0]; k[ax], k[a], k[c] = sx, sa, sc; P.append(corner(f, k)); N.append(nr(f, k[f]))
                    put(P, N, a)
        for s in ((i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)):
            if not any((i, bool(s[i])) in gone for i in range(3)): put([corner(i, s) for i in range(3)], [nr(i, s[i]) for i in range(3)], 0)

    def ring(self, fr, u0, u1, z0, z1, w, d0, d1, mat, inner=True, outer=True, tone=None, foot=None):
        """Picture frame in the x-z plane of a wall frame: outside u0..u1, z0..z1, width w (foot: other width at the bottom), front at depth d1, back at d0."""
        tone = self.r.uniform(-0.3, 0.3) if tone is None else tone; f = w if foot is None else foot
        O = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]; I = [(u0 + w, z0 + f), (u1 - w, z0 + f), (u1 - w, z1 - w), (u0 + w, z1 - w)]; S = [(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)]
        for i in range(4):
            j = (i + 1) % 4; self.quad(fr, [(O[i][0], d1, O[i][1]), (O[j][0], d1, O[j][1]), (I[j][0], d1, I[j][1]), (I[i][0], d1, I[i][1])], (0, 1, 0), mat, None, tone)
            if inner: self.quad(fr, [(I[i][0], d1, I[i][1]), (I[j][0], d1, I[j][1]), (I[j][0], d0, I[j][1]), (I[i][0], d0, I[i][1])], neg(S[i]), mat, None, tone)
            if outer: self.quad(fr, [(O[i][0], d1, O[i][1]), (O[j][0], d1, O[j][1]), (O[j][0], d0, O[j][1]), (O[i][0], d0, O[i][1])], S[i], mat, None, tone)

    def lathe(self, fr, prof, mat, n=16, a0=0.0, a1=360.0, tone=None):
        """Revolve [(radius, z)] about the frame's z axis, going up on the outside. Edges flatter than 40 degrees are shaded round."""
        tone = self.r.uniform(-0.4, 0.4) if tone is None else tone; e = [norm((q[1] - p[1], 0, -(q[0] - p[0]))) for p, q in zip(prof, prof[1:])]
        C = [(math.cos(math.radians(a0 + (a1 - a0) * i / n)), math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]; acc = 0.0
        for k, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])):
            na = norm(add((1, e[k]), (1, e[k - 1]))) if k and dot(e[k], e[k - 1]) > 0.77 else e[k]; nb = norm(add((1, e[k]), (1, e[k + 1]))) if k + 1 < len(e) and dot(e[k], e[k + 1]) > 0.77 else e[k]; l = math.hypot(r1 - r0, z1 - z0)
            for i in range(n):
                P, N, UV = [], [], []
                for (c, s), r, z, q, u, v in ((C[i], r0, z0, na, i, acc), (C[i + 1], r0, z0, na, i + 1, acc), (C[i + 1], r1, z1, nb, i + 1, acc + l), (C[i], r1, z1, nb, i, acc + l)):
                    P.append(at(fr, (r * c, r * s, z))); N.append(turn(fr, (q[0] * c, q[0] * s, q[2]))); UV.append((u * math.radians(a1 - a0) / n * max(r0, r1), v))
                if r0 < 1e-7: P, N, UV = P[1:], N[1:], UV[1:]
                elif r1 < 1e-7: P, N, UV = P[:3], N[:3], UV[:3]
                self.face(P, N, mat, UV, tone)
            acc += l

    def sweep(self, path, prof, mat, up=Z, caps=True, closed=False, soft=False, tone=None):
        """Sweep a closed outline [(right, up)] along a 3D polyline with mitred corners. soft: shade the outline round (pipes)."""
        tone = self.r.uniform(-0.4, 0.4) if tone is None else tone; n, m = len(path), len(prof); ns = n if closed else n - 1; T = [norm(sub(path[(i + 1) % n], path[i])) for i in range(ns)]; rings = []
        area = sum(prof[i][0] * prof[(i + 1) % m][1] - prof[(i + 1) % m][0] * prof[i][1] for i in range(m)); sg = 1.0 if area > 0 else -1.0; R = [norm(cross(t, up)) for t in T]; U = [cross(R[i], T[i]) for i in range(ns)]
        def cut(i, end):         # outline of piece i at its start or end, cut by the plane that halves the corner
            t = T[i]; j = i + (1 if end else -1); o = T[j % ns] if closed or 0 <= j < ns else t; q = norm(add((1, t), (1, o))); p = path[(i + 1) % n if end else i]; out = []
            for a, b in prof: off = add((a, R[i]), (b, U[i])); out.append(add((1, p), (1, off), (-dot(off, q) / max(dot(t, q), 0.2), t)))
            return out
        en = []
        for k in range(m): dx, dy = prof[(k + 1) % m][0] - prof[k][0], prof[(k + 1) % m][1] - prof[k][1]; l = math.hypot(dx, dy) or 1; en.append((sg * dy / l, -sg * dx / l))
        acc = 0.0
        for i in range(ns):
            A, B = cut(i, 0), cut(i, 1); L = math.dist(path[i], path[(i + 1) % n]); per = 0.0
            for k in range(m):
                q = (k + 1) % m; w = math.dist(prof[k], prof[q]); a = b = en[k]
                if soft: a = (en[k][0] + en[k - 1][0], en[k][1] + en[k - 1][1]); b = (en[k][0] + en[q][0], en[k][1] + en[q][1])
                na, nb = norm(add((a[0], R[i]), (a[1], U[i]))), norm(add((b[0], R[i]), (b[1], U[i])))
                self.face([A[k], A[q], B[q], B[k]], [na, nb, nb, na], mat, [(per, acc), (per + w, acc), (per + w, acc + L), (per, acc + L)], tone); per += w
            acc += L
            if caps and not closed:
                if i == 0: self.poly(A, neg(T[i]), mat, tone)
                if i == ns - 1: self.poly(B, T[i], mat, tone)

    def poly(self, P, n, mat, tone=None):
        """Flat polygon that may be concave: cut into triangles by ears."""
        if len(P) == 3 or (len(P) == 4 and self._convex(P, n)): self.face(list(P), n, mat, None, tone); return
        a = max(range(3), key=lambda i: abs(n[i])); u, v = [i for i in range(3) if i != a]; I = list(range(len(P))); p2 = [(p[u], p[v]) for p in P]
        area = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        s = 1 if sum(p2[i - 1][0] * p2[i][1] - p2[i][0] * p2[i - 1][1] for i in range(len(p2))) > 0 else -1; guard = 0
        while len(I) > 3 and guard < 400:
            guard += 1; done = False
            for k in range(len(I)):
                i, j, l = I[k - 1], I[k], I[(k + 1) % len(I)]
                if s * area(p2[i], p2[j], p2[l]) <= 1e-12: continue
                if any(q not in (i, j, l) and all(s * area(x, y, p2[q]) > -1e-12 for x, y in ((p2[i], p2[j]), (p2[j], p2[l]), (p2[l], p2[i]))) for q in I): continue
                self.face([P[i], P[j], P[l]], n, mat, None, tone); I.pop(k); done = True; break
            if not done: I.pop(0)
        if len(I) == 3: self.face([P[i] for i in I], n, mat, None, tone)

    @staticmethod
    def _convex(P, n):
        s = [dot(cross(sub(P[(i + 1) % 4], P[i]), sub(P[(i + 2) % 4], P[(i + 1) % 4])), n) for i in range(4)]; return min(s) > 0 or max(s) < 0

    def tris(self): return sum(len(f[0]) - 2 for f in self.F)

    def obj(self, ctx, parent=None, only=None, group=None, name=None, rename=None):
        """The mesh as a Blender object (the only place that needs bpy). only: function(material name) -> bool."""
        import bpy, hl
        F = [f for f in self.F if only is None or only(f[3])]
        if not F: return None
        ix, V, L, N, UV, MI, mats = {}, [], [], [], [], [], []
        for P, Nn, U, m in F:
            ids, keep = [], []
            for i, p in enumerate(P):
                k = (round(p[0] * 1e5), round(p[1] * 1e5), round(p[2] * 1e5)); v = ix.get(k)
                if v is None: v = ix[k] = len(V); V.append(p)
                if v not in ids: ids.append(v); keep.append(i)
            if len(ids) < 3: continue
            if m not in mats: mats.append(m)
            L.append(ids); N += [Nn[i] for i in keep]; UV += [U[i] for i in keep]; MI.append(mats.index(m))
        me = bpy.data.meshes.new(name or self.name); me.from_pydata(V, [], L); me.polygons.foreach_set("use_smooth", [True] * len(L)); me.polygons.foreach_set("material_index", MI)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for p in UV for c in p])
        for m in mats: me.materials.append(ctx.mat(rename(m) if rename else m))
        me.update(); me.normals_split_custom_set([norm(n) for n in N]); o = bpy.data.objects.new(name or self.name, me); hl.link(o, parent)
        if group: o["group"] = group; ctx.hs(o, {"group": group})
        return o

# ------------------------------------------------------------------ wall faces
class Face:
    """Outside of a wall. u runs to the RIGHT when you stand outside and look at it, d = metres outwards from the wall line c."""
    T = {"S": (1.0, 0.0), "N": (-1.0, 0.0), "E": (0.0, 1.0), "W": (0.0, -1.0)}
    def __init__(self, side, c):
        self.side, self.c = side, c; self.t = self.T[side]; self.ax = 0 if side in "SN" else 1; self.sg = self.t[self.ax]; self.n = (self.t[1], -self.t[0], 0.0); self.tv = (self.t[0], self.t[1], 0.0)
        self.fr = (self.p(0, 0, 0), self.tv, self.n, Z)       # local x = u, y = outwards, z = up
    def u(self, w): return w * self.sg                       # world x or y -> u
    def p(self, u, d, z): o = self.c + d * self.n[1 - self.ax]; return (u * self.sg, o, z) if self.ax == 0 else (o, u * self.sg, z)

def cut_spans(S, a, b):
    """Take a..b out of a sorted list of spans."""
    out = []
    for p, q in S:
        if b <= p or a >= q: out.append((p, q)); continue
        if a > p + 1e-6: out.append((p, a))
        if b < q - 1e-6: out.append((b, q))
    return out

class Body:
    """A box with a roof. x0..x1, y0..y1: wall lines. lo: where its walls begin (0 = on the ground, dormers start inside of the roof below). plate: top of the walls.
    roof: gable | hip | gambrel | shed | flat | none. axis: direction of the ridge ('x' or 'y'). k: rise over run. oh / rake: overhang at the eaves / at the gable ends.
    heel: roof surface above the plate at the wall line. low: the low side of a shed roof. shut: gable ends that run into another body ('SNEW' letters, no rake there).
    solid: hides the walls and eaves of other bodies inside of it. walls: sides that get cladding."""
    def __init__(self, x0, x1, y0, y1, plate, roof="gable", axis="x", k=0.5, oh=0.36, rake=0.26, heel=0.17, low="S", shut="", solid=True, walls="SNEW", lo=0.0, k1=2.3, r1=1.25, base=None, clad=None, open_eave=False, gutters=True, corner=None, mat=None, fh=0.17, soffit="p:white", metal=False):
        self.__dict__.update(locals()); del self.__dict__["self"]
        self.half = {"gable": (y1 - y0) / 2 if axis == "x" else (x1 - x0) / 2, "gambrel": (y1 - y0) / 2 if axis == "x" else (x1 - x0) / 2, "hip": min(x1 - x0, y1 - y0) / 2, "shed": (y1 - y0) if low in "SN" else (x1 - x0)}.get(roof, 0.0)
        self.prof = [(0.0, 0.0), (r1, k1 * r1), (self.half, k1 * r1 + k * (self.half - r1))] if roof == "gambrel" else [(0.0, 0.0), (self.half, k * self.half)] if self.half else [(0.0, 0.0)]
        self.z0 = plate + (heel if roof not in ("flat", "none") else 0.0); self.top = self.z0 + self.prof[-1][1]; self.holes = {s: [] for s in "SNEW"}
        self.eaves = {"gable": "SN" if axis == "x" else "EW", "gambrel": "SN" if axis == "x" else "EW", "hip": "SNEW", "shed": low}.get(roof, ""); self.crit = [plate, self.z0, *(self.z0 + h for _, h in self.prof)]
    def rise(self, d):
        """Height of the roof above z0 at the distance d inside of the wall line (negative: overhang)."""
        P = self.prof
        if d <= 0 or len(P) < 2: return d * (0.62 if self.roof == "gambrel" else self.k)
        for (a, p), (b, q) in zip(P, P[1:]):
            if d <= b: return p + (q - p) * (d - a) / (b - a)
        return P[-1][1]
    def inset(self, h):
        """Distance inside of the wall line where the roof is h above z0, None above the ridge."""
        if h <= 0: return 0.0
        for (a, p), (b, q) in zip(self.prof, self.prof[1:]):
            if h <= q: return a + (b - a) * (h - p) / (q - p) if q > p else a
        return None
    def section(self, z):
        """Rectangle of the solid at a height, or None."""
        if z < self.lo - 1e-6 and self.lo > 0.05: return None
        i = self.inset(z - self.z0)
        if i is None or (i >= self.half - 1e-6 and z > self.z0): return None
        c = {"S": 0.0, "N": 0.0, "E": 0.0, "W": 0.0}
        for s in self.eaves: c[s] = i
        r = (self.x0 + c["W"], self.x1 - c["E"], self.y0 + c["S"], self.y1 - c["N"]); return r if r[1] > r[0] + 1e-6 and r[3] > r[2] + 1e-6 else None
    def face(self, side): return Face(side, {"S": self.y0, "N": self.y1, "E": self.x1, "W": self.x0}[side])
    def ends(self, side): F = self.face(side); a, b = (self.x0, self.x1) if F.ax == 0 else (self.y0, self.y1); return tuple(sorted((F.u(a), F.u(b))))

LAP, SHAKE, GUT = 0.152, 0.178, 0.127
BRICK, COURSE, EXPO = 0.2032, 1.2192 / 18, 0.143            # brick and course of the brick pictures (24 x 18 on 4.877 x 1.219 m), course of the shingles (8 on 4.576 x 1.144 m)
FLUTE = [(-0.038, -0.0255), (-0.019, -0.0225), (0.0, -0.0255), (0.019, -0.0225), (0.038, -0.0255), (0.038, 0.0255), (0.019, 0.0225), (0.0, 0.0255), (-0.019, 0.0225), (-0.038, 0.0255)]
KSTYLE = [(0.0, 0.0), (0.0, -0.085), (0.068, -0.085), (0.080, -0.058), (0.108, -0.028), (0.127, -0.016), (0.127, 0.0), (0.121, 0.0), (0.121, -0.012), (0.102, -0.024), (0.074, -0.054), (0.064, -0.079), (0.004, -0.079), (0.004, 0.0)]
KFAR = [(0.0, 0.0), (0.0, -0.085), (0.070, -0.085), (0.127, -0.018), (0.127, 0.0), (0.05, -0.012)]

class House:
    """Collects bodies, openings and trim. Order: bodies, then openings (win, door, garage), then build(). col: colours by role."""
    def __init__(self, name, lod=0, seed=0, mirror=False, **col):
        self.m = Mesh(name, lod, seed, mirror); self.lod = lod; self.r = random.Random(f"{name}/{seed}/house"); self.bodies = []; self.cols = []; self.seats = []
        self.col = {"trim": "p:white", "wall": "p:grey", "roof": "homes_shingle_char", "base": "p:concrete", "gutter": "p:gutter_white", "frame": "p:vinyl", "door": "p:door_navy", "shutter": "p:shutter_black", "corner": "p:white", "caps": "p:white"}; self.col.update(col)
        self.glow = True
    # ---- bodies and what is free of them
    def body(self, *a, **k): b = Body(*a, **k); self.bodies.append(b); return b
    def near(self, name):
        """Close houses get siding with a grain, all others the plain paint of the same colour."""
        return "homes_lap_" + name[2:] if self.lod == 0 and name[:2] == "p:" and name[2:] in NEAR else name
    def spans(self, b, side, z, out=0.02, own=True):
        """Free pieces of a wall line at a height: the body's own section without all solids that stand in front of it."""
        F = b.face(side); s = b.section(z)
        if own:
            if s is None or abs({"S": s[2], "N": s[3], "E": s[1], "W": s[0]}[side] - F.c) > 1e-4: return []
            a, c = (s[0], s[1]) if F.ax == 0 else (s[2], s[3])
        else: a, c = (b.x0, b.x1) if F.ax == 0 else (b.y0, b.y1)
        S = [tuple(sorted((F.u(a), F.u(c))))]; q = F.c + out * F.n[1 - F.ax]
        for o in self.bodies:
            if o is b or not o.solid: continue
            s = o.section(z)
            if s and ((s[2] < q < s[3]) if F.ax == 0 else (s[0] < q < s[1])): S = cut_spans(S, *sorted((F.u(s[0]), F.u(s[1])) if F.ax == 0 else (F.u(s[2]), F.u(s[3]))))
        return S
    def strips(self, b, side, za, zb, holes=()):
        """Free wall between two heights as trapezoids (u0, u1 at the bottom, u0, u1 at the top, z0, z1)."""
        L = sorted({za, zb} | {z for o in self.bodies if o.solid or o is b for z in [*o.crit, o.lo] if za + 1e-4 < z < zb - 1e-4} | {z for h in holes for z in h[2:4] if za + 1e-4 < z < zb - 1e-4}); out = []
        def piece(a, c, deep):
            A, B = self.spans(b, side, a + 1e-5), self.spans(b, side, c - 1e-5)
            if len(A) != len(B) and deep < 5 and c - a > 0.012: m = (a + c) / 2; piece(a, m, deep + 1); piece(m, c, deep + 1); return
            if len(A) != len(B): A = B = self.spans(b, side, (a + c) / 2)
            T = [(p[0], p[1], q[0], q[1]) for p, q in zip(A, B)]; mid = (a + c) / 2
            for u0, u1, z0, z1 in holes:
                if z0 < mid < z1:
                    T = [q for t in T for q in (self.clip(t, -1e9, u0), self.clip(t, u1, 1e9)) if q]
            out.extend((*t, a, c) for t in T if max(t[1] - t[0], t[3] - t[2]) > 2e-3)
        for a, c in zip(L, L[1:]): piece(a, c, 0)
        return out
    @staticmethod
    def clip(t, lo, hi):
        r = []
        for a, b in ((t[0], t[1]), (t[2], t[3])):
            a, b = max(a, lo), min(b, hi)
            if b < a: a = b = min(max(a, lo), hi)
            r += [a, b]
        return tuple(r) if max(r[1] - r[0], r[3] - r[2]) > 1e-3 else None
    def line(self, b, side, z0, z1, a=None, c=None, grow=0.0):
        """Free pieces of a level board: free at its foot and at its head."""
        S = self.spans(b, side, z0 + 0.003)
        for p, q in [(x, y) for x, y in zip([None] + [e[1] for e in self.spans(b, side, z1 - 0.003)], [e[0] for e in self.spans(b, side, z1 - 0.003)] + [None])]: S = cut_spans(S, -1e9 if p is None else p, 1e9 if q is None else q)
        if a is not None: S = cut_spans(cut_spans(S, -1e9, a), c, 1e9)
        E = b.ends(side); return [(p - (grow if abs(p - E[0]) < 1e-3 else 0), q + (grow if abs(q - E[1]) < 1e-3 else 0)) for p, q in S if q - p > 0.03]
    # ---- cladding
    def wall(self, b, side):
        clad = (b.clad or {}).get(side) or (b.clad or {}).get("*") or [(-9, "lap", self.col["wall"])]; H = b.holes[side]; foot = max(b.lo, self.floor(b)); F = b.face(side); top = b.top if side not in b.eaves else b.plate + 0.02
        for i, (z, kind, mat) in enumerate(clad):
            z0 = max(z, foot); z1 = min(clad[i + 1][0] if i + 1 < len(clad) else 99.0, top)
            if z1 - z0 > 0.01: getattr(self, "c_" + kind)(b, side, F, z0, z1, mat, H)
            if i and z0 > foot + 0.05 and z1 > z0:            # drip board where the cladding changes
                for p, q in self.line(b, side, z0 - 0.09, z0 + 0.07, grow=0.022):
                    for a, c in self.beside(H, p, q, z0 - 0.09, z0 + 0.06): self.m.box(F.fr, (a, 0, z0 - 0.09), (c, 0.030, z0 + 0.05), self.col["trim"], skip="-y"); self.lod < 2 and self.m.box(F.fr, (a, 0, z0 + 0.05), (c, 0.046, z0 + 0.066), self.col["trim"], skip="-y")
    def floor(self, b): return b.base if b.base is not None else 0.0
    @staticmethod
    def beside(H, p, q, z0, z1):
        S = [(p, q)]
        for a, c, d, e in H:
            if d < z1 and e > z0: S = cut_spans(S, a, c)
        return [s for s in S if s[1] - s[0] > 0.02]
    def c_flat(self, b, side, F, z0, z1, mat, H, d=0.0):
        for a, c, e, f, p, q in self.strips(b, side, z0, z1, H): self.m.face([F.p(a, d, p), F.p(c, d, p), F.p(f, d, q), F.p(e, d, q)], F.n, mat, [(a, p), (c, p), (f, q), (e, q)] if mat[:2] != "p:" else None, 0.0)
    def c_stucco(self, *a): self.c_flat(*a)
    def c_brick(self, b, side, F, z0, z1, mat, H):
        n = (4, 6, 90)[self.lod]; g = n * COURSE; T = {}
        for a, c, e, f, p, q in self.strips(b, side, z0, z1, H):
            i = math.floor(p / g + 1e-6)
            while i * g < q - 1e-6:
                zp, zq = max(p, i * g), min(q, (i + 1) * g); ou, ov = T.setdefault(i, (self.r.randrange(24) * BRICK, self.r.randrange(9) * 2 * COURSE)); A, B = [(x0 + (x1 - x0) * (z - p) / (q - p), y0 + (y1 - y0) * (z - p) / (q - p)) for z in (zp, zq) for x0, x1, y0, y1 in ((a, e, c, f),)]; i += 1
                if zq - zp > 1e-4: self.m.face([F.p(A[0], 0.0, zp), F.p(A[1], 0.0, zp), F.p(B[1], 0.0, zq), F.p(B[0], 0.0, zq)], F.n, mat, [(A[0] + ou, zp + ov), (A[1] + ou, zp + ov), (B[1] + ou, zq + ov), (B[0] + ou, zq + ov)])
        for a, c, p, q in H:                                 # the reveal of an opening: brick turns the corner
            if p < z1 and q > z0:
                for (u, v), (s, t), n in (((a, p), (a, q), F.tv), ((c, p), (c, q), neg(F.tv)), ((a, q), (c, q), (0, 0, -1))): self.m.face([F.p(u, 0, v), F.p(s, 0, t), F.p(s, -0.10, t), F.p(u, -0.10, v)], n, mat, [(0, v), (0, t), (0.1, t), (0.1, v)] if u == s else [(u, 0), (s, 0), (s, 0.1), (u, 0.1)])
    def c_lap(self, b, side, F, z0, z1, mat, H, expo=None):
        """Lap siding: boards that lean out 12 mm at the foot. lod 0 has 3.66 m boards with butt joints, lod 2 is flat (nobody sees 15 cm lines at 70 m)."""
        if self.lod == 2: return self.c_flat(b, side, F, z0, z1, mat, H)
        m, r, near = self.m, self.r, self.near(mat); expo = expo or (LAP if self.lod < 2 else LAP * 2); lip = 0.012 if self.lod < 2 else 0.016; z = z0; nf = norm(add((1, F.n), (lip / expo, Z))); last = 0.0
        while z < z1 - 0.004:
            zt = min(z + expo, z1); shift = r.uniform(0.4, 3.66)
            if abs(shift - last) < 0.45: shift = (shift + 1.3) % 3.66
            last = shift; row = r.uniform(-0.55, 0.55); T = self.strips(b, side, z, zt, H); lo = min((min(t[0], t[2]) for t in T), default=0)
            for t in T:
                a, c, e, f, p, q = t; cuts = [(a if a < e else e, c if c > f else f)]
                if self.lod == 0 and not b.lo:
                    j = lo - shift; cuts = []
                    while j < max(c, f):
                        if j + 3.66 > min(a, e): cuts.append((j + 0.0008, j + 3.6592))
                        j += 3.66
                for i, (j0, j1) in enumerate(cuts):
                    k = self.clip((a, c, e, f), j0, j1) if self.lod == 0 else (a, c, e, f)
                    if not k: continue
                    tone = row + r.uniform(-0.25, 0.25); ou, ov = (r.randrange(8) * 0.1524, r.uniform(0, 2)) if near != mat else (0, 0); d0, d1 = lip * (1 - (p - z) / expo) + 0.001, lip * (1 - (q - z) / expo) + 0.001
                    m.face([F.p(k[0], d0, p), F.p(k[1], d0, p), F.p(k[3], d1, q), F.p(k[2], d1, q)], nf, near, [(p - z + ou, k[0] + ov), (p - z + ou, k[1] + ov), (q - z + ou, k[3] + ov), (q - z + ou, k[2] + ov)] if near != mat else None, tone)
                    if p == z and k[1] - k[0] > 0.01: m.face([F.p(k[0], d0, p), F.p(k[1], d0, p), F.p(k[1], 0, p), F.p(k[0], 0, p)], (0, 0, -1), near, [(ou + 0.004, k[0] + ov), (ou + 0.004, k[1] + ov), (ou + 0.002, k[1] + ov), (ou + 0.002, k[0] + ov)] if near != mat else None, tone - 0.3)
            z += expo
    @staticmethod
    def upright(tr, x):
        """From which to which height an upright line at x lies on the trapezoid (u0, u1 at the bottom, u0, u1 at the top, z0, z1); None: not at all."""
        a, c, e, f, p, q = tr; lo, hi = 0.0, 1.0
        for d0, d1 in ((x - a, x - e), (c - x, f - x)):          # distance to the edge, inside is positive: at the bottom, at the top
            if d0 < -1e-6 and d1 < -1e-6: return None
            if d0 < -1e-6: lo = max(lo, d0 / (d0 - d1))
            elif d1 < -1e-6: hi = min(hi, d0 / (d0 - d1))
        return (p + lo * (q - p), p + hi * (q - p)) if (hi - lo) * (q - p) > 0.01 else None
    def c_bb(self, b, side, F, z0, z1, mat, H, gap=0.406, w=0.064, t=0.019):
        """Board and batten."""
        E = b.ends(side); n = max(1, round((E[1] - E[0]) / gap)); g = (E[1] - E[0]) / n; T = self.strips(b, side, z0, z1, H); m = self.m
        for a, c, e, f, p, q in T: m.face([F.p(a, 0.002, p), F.p(c, 0.002, p), F.p(f, 0.002, q), F.p(e, 0.002, q)], F.n, mat, None, self.r.uniform(-0.1, 0.1))
        for i in range(1, n):
            u = E[0] + i * g; tone = self.r.uniform(-0.6, 0.6)
            for tr in T:          # a batten ends at the slope of the gable, each of its edges at its own height (until 26 Dec it ran on to the height of the ridge: white spikes up to 2 m over the roof)
                x0, x1 = max(u - w / 2, min(tr[0], tr[2])), min(u + w / 2, max(tr[1], tr[3])); A, B = (self.upright(tr, x) for x in (x0, x1))
                if x1 - x0 < w * 0.6 or not A or not B: continue
                m.face([F.p(x0, t, A[0]), F.p(x1, t, B[0]), F.p(x1, t, B[1]), F.p(x0, t, A[1])], F.n, mat, None, tone)
                for x, (p, q), s in () if self.lod == 2 else ((x0, A, neg(F.tv)), (x1, B, F.tv)): m.face([F.p(x, t, p), F.p(x, t, q), F.p(x, 0.002, q), F.p(x, 0.002, p)], s, mat, None, tone)
    def c_groove(self, b, side, F, z0, z1, mat, H): self.c_bb(b, side, F, z0, z1, mat, H, 0.305, 0.292, 0.010)    # grooved plywood of the sixties
    def grime(self, F, u0, u1, z0, z1, cell, d=0.016, flip=None):
        """A piece of dirt in front of a wall: cell 0 runs below a sill, 1 splash at the foot, 3 below a leaking thing. Only on houses one walks past."""
        if self.lod or u1 - u0 < 0.05: return
        flip = self.r.random() < 0.5 if flip is None else flip; a, c = (cell % 2) / 2 + 0.004, (cell % 2) / 2 + 0.496; a, c = (c, a) if flip else (a, c); q1 = 1 - (cell // 2) / 2 - 0.004; q0 = q1 - 0.492; self.m.face([F.p(u0, d, z0), F.p(u1, d, z0), F.p(u1, d, z1), F.p(u0, d, z1)], F.n, "homes_grime", [(a, q0), (c, q0), (c, q1), (a, q1)])
    def splash(self, b, side, F, z):
        """Rain throws soil up at the foot of a wall: pieces of about 1.7 m, not everywhere, not equally high."""
        for a, c in self.spans(b, side, max(z * 0.5, 0.06)):
            for p, q in self.beside([(h[0] - 0.1, h[1] + 0.1, -1, 9) for h in b.holes[side] if h[2] < 0.5], a, c, 0, 0.4):
                n = max(1, round((q - p) / 1.7)); g = (q - p) / n
                for i in range(n): self.r.random() < 0.88 and self.grime(F, max(p, p + i * g - 0.09), min(q, p + (i + 1) * g + 0.09), -0.03, self.r.uniform(0.26, 0.46), 1, (0.024 if z > 0.02 else 0.017) + 0.0012 * (i % 2))      # they fade out at both ends and lie over each other
    def c_shake(self, b, side, F, z0, z1, mat, H):
        """Shingle siding: single cedar shingles, each with its own width, tone and a butt line that is not quite straight."""
        m, r = self.m, self.r; z = z0; self.c_flat(b, side, F, z0, z1, "p:seam", H, -0.002)
        while z < z1 - 0.01:
            zt = min(z + SHAKE, z1); T = self.strips(b, side, z, zt, H)
            for t in T:
                u = min(t[0], t[2]) - r.uniform(0, 0.15); hi = max(t[1], t[3])
                while u < hi:
                    w = r.uniform(0.09, 0.23) if self.lod == 0 else r.uniform(0.30, 0.75) if self.lod == 1 else 9.0; k = self.clip(t[:4], u, u + w - (0.0035 if self.lod == 0 else 0.0)); u += w
                    if not k: continue
                    p, q = t[4:]; dz = r.uniform(-0.006, 0.004) if self.lod == 0 and p == z else 0.0; d = 0.015 + r.uniform(-0.002, 0.003); tone = r.uniform(-1, 1); dq = d * max(0.10, 1 - (q - z) / SHAKE)
                    m.face([F.p(k[0], d, p + dz), F.p(k[1], d, p + dz), F.p(k[3], dq, q), F.p(k[2], dq, q)], norm(add((1, F.n), (0.08, Z))), mat, None, tone)
                    if p == z and k[1] - k[0] > 0.01: m.face([F.p(k[0], d, p + dz), F.p(k[1], d, p + dz), F.p(k[1], 0, p + dz), F.p(k[0], 0, p + dz)], (0, 0, -1), mat, None, -1.0)
            z += SHAKE
    def c_stone(self, b, side, F, z0, z1, mat, H): self.stones(F, self.strips(b, side, z0, z1, H), z0)
    def stones(self, F, T, z0, ends=(0.0, 0.0)):
        """Ledgestone veneer: every stone is a block with its own depth. Farther away the same with bigger stones."""
        m, r = self.m, self.r; big = (1.0, 1.7, 3.2)[self.lod]
        for a, c, e, f, p, q in T:
            lo, hi = max(a, e), min(c, f); m.face([F.p(lo, 0.022, p), F.p(hi, 0.022, p), F.p(hi, 0.022, q), F.p(lo, 0.022, q)], F.n, "p:mortar", None, -0.6); z = p
            while z < q - 1e-4:
                h = r.uniform(0.075, 0.150) * big; h = q - z if q - z - h < 0.06 * big else h; u = lo
                while u < hi - 1e-4:
                    w = r.uniform(0.16, 0.44) * big; w = hi - u if hi - u - w < 0.12 * big else w; d = r.uniform(0.038, 0.062); g = 0.004 * big; j = [d + r.uniform(-0.007, 0.007) for _ in range(4)]; k = r.choices(("homes_stone_grey", "homes_stone_tan", "homes_stone_dark"), (6, 5, 2))[0] if self.lod == 0 else r.choices(("p:stone_grey", "p:stone_tan", "p:stone_dark"), (6, 5, 2))[0]
                    C = [(u + g, j[0], z + g), (u + w - g, j[1], z + g), (u + w - g, j[2], z + h - g), (u + g, j[3], z + h - g)]; o = r.uniform(0, 3); tone = r.uniform(-1, 1); W = lambda c: F.p(c[0], c[1], c[2]); UV = [(c[0] + o, c[2] + o * 1.7) for c in C]
                    for I in ((0, 1, 2), (0, 2, 3)):
                        s = norm(cross(sub(W(C[I[1]]), W(C[I[0]])), sub(W(C[I[2]]), W(C[I[0]])))); s = s if dot(s, F.n) > 0 else neg(s); m.face([W(C[i]) for i in I], norm(add((0.6, s), (0.4, F.n))), k, [UV[i] for i in I], tone)
                    if self.lod < 2:
                        for i, s in ((0, (0, 0, -1)), (1, F.tv), (2, Z), (3, neg(F.tv))): i2 = (i + 1) % 4; m.face([W(C[i]), W(C[i2]), F.p(C[i2][0], 0.018, C[i2][2]), F.p(C[i][0], 0.018, C[i][2])], s, k, [UV[i], UV[i2], (UV[i2][0], UV[i2][1] + 0.04), (UV[i][0], UV[i][1] + 0.04)], tone)
                    u += w
                z += h
    # ---- trim of a body
    def corners(self, b):
        """Corner boards where a corner of the body stands free."""
        kinds = {k for v in (b.clad or {}).values() for _, k, _ in v}; col = b.corner or self.col["corner"]
        if col == "none" or (kinds and kinds <= {"brick", "stone", "stucco"}): return
        t = 0.024
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s1, s2 = "S" if sy < 0 else "N", "W" if sx < 0 else "E"
            if s1 not in b.walls and s2 not in b.walls: continue
            x, y = b.x0 if sx < 0 else b.x1, b.y0 if sy < 0 else b.y1; z = max(b.lo, self.floor(b)); top = b.plate + 0.02; free = []; n = max(2, int((top - z) / 0.05))
            for i in range(n + 1):
                q = z + (top - z) * min(max(i / n, 1e-4), 1 - 1e-4); px, py = x + sx * 0.03, y + sy * 0.03; hit = any(o is not b and o.solid and (s := o.section(q)) and s[0] < px < s[1] and s[2] < py < s[3] for o in self.bodies)
                skin = [k for zz, k, _ in ((b.clad or {}).get(s1) or (b.clad or {}).get("*") or [(-9, "lap", "")]) if zz <= q][-1:]
                free.append(not hit and skin not in (["brick"], ["stone"], ["stucco"]))
            i = 0
            while i <= n:
                if not free[i]: i += 1; continue
                j = i
                while j < n and free[j + 1]: j += 1
                za, zb = z + (top - z) * i / n, z + (top - z) * j / n; i = j + 1
                if zb - za < 0.12: continue
                w = 0.115
                for s in (s1, s2):
                    F = b.face(s); u = F.u(x if F.ax == 0 else y); e = b.ends(s); left = abs(u - e[0]) < 1e-3; o = t if s == s1 else 0.0; self.m.box(F.fr, (u - o if left else u - w, 0, za), (u + w if left else u + o, t, zb), col, skip="-y", tone=0.1)
    def foundation(self, b, mat=None):
        z = self.floor(b)
        if b.lo < 0.05 and self.lod == 0: [self.splash(b, s, b.face(s), z) for s in b.walls]
        if z <= 0.02 or b.lo > 0.05: return
        mat = mat or self.col["base"]
        for s in b.walls:
            F = b.face(s); H = [(a, c, -1, e) for a, c, d, e in b.holes[s] if d < z]
            for a, c in self.spans(b, s, z * 0.5):
                for p, q in self.beside(H, a, c, 0, z): self.m.face([F.p(p, -0.012, -0.30), F.p(q, -0.012, -0.30), F.p(q, -0.012, z + 0.01), F.p(p, -0.012, z + 0.01)], F.n, mat, None, 0.0)
                if self.lod == 0 and b.clad is None or self.lod < 2 and any(k in ("lap", "bb", "shake") for v in (b.clad or {"*": [(0, "lap", 0)]}).values() for _, k, _ in v[:1]):
                    for p, q in self.beside(H, a, c, 0, z + 0.05): self.m.box(F.fr, (p, 0, z - 0.012), (q, 0.020, z + 0.075), self.col["trim"], skip="-y")
    # ---- roofs
    def roof(self, b):
        if b.roof in ("none", "flat"): return
        m = self.m; mat = b.mat or self.col["roof"]; edge = "p:shingle_edge" if not b.metal else mat; gab = b.roof != "hip"
        for side in b.eaves:
            F = b.face(side); e0, e1 = b.ends(side); T = Face.T[side]; left, right = [s for s in "SNEW" if Face(s, 0).n[:2] == (-T[0], -T[1])][0], [s for s in "SNEW" if Face(s, 0).n[:2] == T][0]
            r0 = 0.0 if left in b.shut else b.rake; r1 = 0.0 if right in b.shut else b.rake; ou, ov = self.r.uniform(0, 9.0), self.r.randrange(64) * EXPO; bands = {}
            def end(d, over=0.0):                             # both ends of the roof surface at the distance d from the wall line
                return (e0 + d, e1 - d) if not gab else (e0 - r0 - (over if r0 else 0), e1 + r1 + (over if r1 else 0))
            z = lambda d: b.z0 + b.rise(d)
            # overhang, cut where another body or a wall dormer comes through
            S = [(-1e9, 1e9)]; probe = F.c + 0.02 * F.n[1 - F.ax]; zs = z(-b.oh)
            for o in self.bodies:
                if o is b or not o.solid: continue
                s = o.section(zs + 0.02)
                if s and ((s[2] < probe < s[3]) if F.ax == 0 else (s[0] < probe < s[1])): S = cut_spans(S, *sorted((F.u(s[0]), F.u(s[1])) if F.ax == 0 else (F.u(s[2]), F.u(s[3]))))
            slope = [(-b.oh - 0.02, None)] + [(d, None) for d, _ in b.prof]; run = 0.0; big = 0.02 if self.lod < 2 else 0.0
            for i in range(len(slope) - 1):
                d0, d1 = slope[i][0], slope[i + 1][0]; l = math.hypot(d1 - d0, z(d1) - z(d0)); n = norm(add((z(d1) - z(d0), F.n), (d1 - d0, Z)))
                for s0, s1 in (S if i == 0 else [(-1e9, 1e9)]):
                    a, c = end(d0, big); e, f = end(d1, big); a, e, c, f = max(a, s0), max(e, s0), min(c, s1), min(f, s1)
                    if c - a < 0.02 and f - e < 0.02: continue
                    if b.metal or self.lod == 2: P = [F.p(a, -d0, z(d0)), F.p(c, -d0, z(d0)), F.p(max(f, e), -d1, z(d1)), F.p(e, -d1, z(d1))]; m.face(P, n, mat, [(a + ou, run + ov), (c + ou, run + ov), (f + ou, run + l + ov), (e + ou, run + l + ov)])
                    else: self.courses(F, mat, n, d0, d1, run, l, z, lambda d: (lambda q: (max(q[0], s0), max(min(q[1], s1), max(q[0], s0))))(end(d, big)), bands, gab)
                    if b.metal and self.lod < 2 and i: self.seams(F, a, c, d0, d1, z, n, mat, slope[0][0])
                    if gab and big:                           # cut edge of the shingles along the rakes
                        for u, v, sg in ((a, e, -1), (c, f, 1)): self.m.face([F.p(u, -d0, z(d0)), F.p(v, -d1, z(d1)), F.p(v, -d1, z(d1) - 0.022), F.p(u, -d0, z(d0) - 0.022)], tuple(sg * k for k in F.tv), edge)
                if self.lod == 0 and not b.metal and i and b.lo < 0.05 and l > 2.2:
                    for x in range(max(1, round((end(d1)[1] - end(d1)[0]) / 4.5))):
                        w = self.r.uniform(1.6, 3.4); u0, u1 = end(d1); u0 = max(u0, end(d0)[0]) + 0.2; u1 = min(u1, end(d0)[1]) - 0.2 - w
                        if u1 <= u0: continue
                        u = self.r.uniform(u0, u1); p, q = self.r.uniform(0.0, 0.25), self.r.uniform(0.80, 0.97); da, db = d0 + (d1 - d0) * p, d0 + (d1 - d0) * q; up = lambda u, d: add((1, F.p(u, -d, z(d))), (0.0085, n)); a, c = (0.004, 0.496) if self.r.random() < 0.5 else (0.496, 0.004); m.face([up(u, da), up(u + w, da), up(u + w, db), up(u, db)], n, "homes_grime", [(a, 0.004), (c, 0.004), (c, 0.496), (a, 0.496)])
                run += l
            for s0, s1 in S: self.eave(b, F, max(end(-b.oh)[0], s0), min(end(-b.oh)[1], s1), end, s0, s1, z)
        if gab:
            for side in [s for s in "SNEW" if s not in b.eaves and not (b.roof == "shed" and s == {"S": "N", "N": "S", "E": "W", "W": "E"}[b.low])]:
                if side not in b.shut: self.rake(b, side)
        if b.roof != "shed": self.ridges(b)
    def courses(self, F, mat, n, d0, d1, run, l, z, end, bands, gab):
        """Shingles between two distances from the wall line. lod 0: every course is a surface of its own, 5.5 mm thick at its lower edge. lod 1: bands of three courses.
        Groups of three to seven courses take another place of the picture (whole courses up, any way sideways), so that no pattern comes back on the roof."""
        m, r = self.m, self.r; k = 1 if self.lod == 0 else 3; g = k * EXPO; t = 0.0055 if self.lod == 0 else 0.0; dn = norm(add((d1 - d0, F.n), (-(z(d1) - z(d0)), Z))); i = math.floor(run / g + 1e-6)      # dn: down the slope
        while i * g < run + l - 1e-5:
            q0, q1 = max(run, i * g), min(run + l, (i + 1) * g); j = i * k; i += 1
            if j not in bands:                               # a new group begins here
                ou, ov = r.uniform(0, 4.576), r.randrange(8) * EXPO
                for x in range(r.choice((3, 4, 5, 6, 7)) if k == 1 else 3 * r.choice((1, 1, 2))): bands.setdefault(j + x, (ou, ov))
            ou, ov = bands[j]; da, db = d0 + (d1 - d0) * (q0 - run) / l, d0 + (d1 - d0) * (q1 - run) / l; (a, c), (e, f) = end(da), end(db); h = (0.009 if q0 < 1e-6 else t * (1 - (q0 - i * g + g) / g)) if t else 0.0      # the first course lies on a starter strip: 9 mm at the eave
            if c - a < 0.02 and f - e < 0.02 or q1 - q0 < 1e-5: continue
            L, R, S, T = F.p(a, -da, z(da)), F.p(c, -da, z(da)), F.p(max(f, e), -db, z(db)), F.p(e, -db, z(db)); L2, R2 = add((1, L), (h, n)), add((1, R), (h, n)); m.face([L2, R2, S, T], norm(add((1, n), (-h / (q1 - q0), dn))), mat, [(a + ou, q0 + ov), (c + ou, q0 + ov), (f + ou, q1 + ov), (e + ou, q1 + ov)])
            if h > 0.002:                                    # butt, and the teeth one sees along the rake
                m.face([L, R, R2, L2], dn, "p:shingle_edge", None, -0.8)
                if gab: m.face([L, L2, T], neg(F.tv), "p:shingle_edge", None, -0.4); m.face([R, R2, S], F.tv, "p:shingle_edge", None, -0.4)
    def seams(self, F, a, c, d0, d1, z, n, mat, start):
        k = max(1, round((c - a) / 0.41)); g = (c - a) / k
        for i in range(k + 1):
            u = a + i * g; P, Q = F.p(u, -d0, z(d0)), F.p(u, -d1, z(d1)); s = tuple(0.006 * q for q in F.tv); h = tuple(0.034 * q for q in n)
            for sg in (-1, 1): e = tuple(sg * q for q in s); self.m.face([add((1, P), (1, e)), add((1, Q), (1, e)), add((1, Q), (1, e), (1, h)), add((1, P), (1, e), (1, h))], tuple(sg * q for q in F.tv), mat)
            self.m.face([add((1, P), (-1, s), (1, h)), add((1, P), (1, s), (1, h)), add((1, Q), (1, s), (1, h)), add((1, Q), (-1, s), (1, h))], n, mat)
    def eave(self, b, F, a, c, end, s0, s1, z):
        """Fascia, soffit, gutter and shingle edge of one free piece of an eave."""
        if c - a < 0.05: return
        m, tr, fr = self.m, self.col["trim"], F.fr; ze = z(-b.oh); fh = b.fh; big = 0.02 if self.lod < 2 else 0
        m.quad(fr, [(a, b.oh + 0.02, z(-b.oh - 0.02)), (c, b.oh + 0.02, z(-b.oh - 0.02)), (c, b.oh + 0.02, z(-b.oh - 0.02) - 0.016), (a, b.oh + 0.02, z(-b.oh - 0.02) - 0.016)], (0, 1, 0), "p:shingle_edge" if not b.metal else b.mat)
        m.box(fr, (a, b.oh - 0.022, ze - fh), (c, b.oh, ze - 0.010), tr, skip="-y" if not b.open_eave else "", tone=0.1)
        w0, w1 = end(0.0); w0, w1 = max(w0, s0), min(w1, s1); k0, k1 = a, c
        if b.open_eave:                                      # craftsman: open eave, painted deck and rafter tails
            m.quad(fr, [(k0, b.oh, ze - 0.03), (k1, b.oh, ze - 0.03), (w1, 0, z(0) - 0.03), (w0, 0, z(0) - 0.03)], norm((0, b.k, -1)), b.soffit)
            if self.lod < 2:
                n = max(1, round((c - a - 0.2) / 0.61)); s = math.hypot(1, b.k)
                for i in range(n + 1):
                    u = a + 0.1 + (c - a - 0.2) * i / n; q = sub_frame(fr, (u, 0.0, z(0) - 0.03), X, (0, 1 / s, -b.k / s), (0, b.k / s, 1 / s)); m.box(q, (-0.022, -0.02, -0.130), (0.022, (b.oh - 0.03) * s, 0.0), tr, skip="-y+z")
        else:
            m.quad(fr, [(k0, b.oh - 0.01, ze - fh + 0.012), (k1, b.oh - 0.01, ze - fh + 0.012), (w1, 0, ze - fh + 0.012), (w0, 0, ze - fh + 0.012)], (0, 0, -1), b.soffit)
            if self.lod == 0 and b.oh > 0.2:                  # vent strip
                m.quad(fr, [(k0 + 0.05, b.oh * 0.62, ze - fh + 0.011), (k1 - 0.05, b.oh * 0.62, ze - fh + 0.011), (k1 - 0.05, b.oh * 0.44, ze - fh + 0.011), (k0 + 0.05, b.oh * 0.44, ze - fh + 0.011)], (0, 0, -1), "p:screen")
            fz = 0.19 if b.lo == 0 else 0.10                  # frieze board under the soffit
            if self.lod < 2 and b.walls and F.side in b.walls:
                for p, q in self.line(b, F.side, ze - fh - fz, ze - fh + 0.01):
                    for x, y in self.beside(b.holes[F.side], p, q, ze - fh - fz, ze - fh): m.box(fr, (x, 0, ze - fh - fz), (y, 0.027, ze - fh + 0.012), tr, skip="-y+z", tone=0.1)
        if b.gutters and self.lod < 2 and c - a > 0.5:
            m.sweep([F.p(a + 0.004, b.oh + 0.001, ze - 0.028), F.p(c - 0.004, b.oh + 0.001, ze - 0.028)], [(x, y) for x, y in (KSTYLE if self.lod == 0 else KFAR)] if dot(cross(F.tv, Z), F.n) > 0 else [(-x, y) for x, y in (KSTYLE if self.lod == 0 else KFAR)], self.col["gutter"], tone=0.0)
    def downspout(self, b, side, w, z1=0.12, out=None):
        """Downspout at the world coordinate w (x or y) of an eave: outlet, two elbows, pipe, shoe at the ground."""
        if self.lod == 2: return
        F = b.face(side); u = F.u(w); ze = b.z0 + b.rise(-b.oh) - 0.11; g = b.oh + 0.055; d = 0.045; drop = max(0.10, (g - d) * 0.75)
        path = [F.p(u, g, ze), F.p(u, g, ze - 0.06), F.p(u, d, ze - 0.06 - drop), F.p(u, d, z1 + 0.10), F.p(u, d + 0.10, z1 + 0.02), F.p(u, d + 0.26, z1 - 0.02)]
        self._pipe(path, F)
        if self.lod == 0:
            for q in (0.30, 0.62, 0.92): zz = z1 + (ze - drop - z1) * q; self.m.box(F.fr, (u - 0.062, 0.0, zz - 0.012), (u + 0.062, 0.004, zz + 0.012), self.col["gutter"], skip="-y", tone=0); self.m.box(F.fr, (u - 0.041, 0.018, zz - 0.012), (u + 0.041, 0.0735, zz + 0.012), self.col["gutter"], skip="-y", tone=0)
    def _pipe(self, path, F):
        """Rectangular pipe in the plane of the wall normal: every ring keeps its width along the wall."""
        m = self.m; prof = FLUTE if self.lod == 0 else [(-0.038, -0.0255), (0.038, -0.0255), (0.038, 0.0255), (-0.038, 0.0255)]; T = [norm(sub(b, a)) for a, b in zip(path, path[1:])]; R = []
        for i, p in enumerate(path):
            t0, t1 = T[max(i - 1, 0)], T[min(i, len(T) - 1)]; t = norm(add((1, t0), (1, t1))); w = cross(t, F.tv); w = w if dot(w, F.n) > 0 or abs(dot(w, F.n)) < 1e-6 and w[2] > 0 else neg(w); k = 1 / max(dot(t, t1), 0.5); R.append([add((1, p), (x, F.tv), (y * k, w)) for x, y in prof])
        n = len(prof)
        for i, (A, B) in enumerate(zip(R, R[1:])):
            cA = lerp(path[i], path[i + 1], 0.5)
            for k in range(n):
                q = (k + 1) % n; c = tuple(sum(v[j] for v in (A[k], A[q], B[q], B[k])) / 4 for j in range(3)); g = cross(sub(A[q], A[k]), sub(B[k], A[k])); g = norm(g) if dot(g, sub(c, cA)) > 0 else norm(neg(g)); m.face([A[k], A[q], B[q], B[k]], g, self.col["gutter"], None, 0.0)
        m.poly(R[-1], T[-1], "p:seam")
    def rake(self, b, side):
        """Gable end: rake boards with the closed end of the eave box, sloped soffit, trim under it."""
        m, tr = self.m, self.col["trim"]; F = b.face(side); e0, e1 = b.ends(side); rk, fh, oh = b.rake, b.fh, b.oh; z = lambda d: b.z0 + b.rise(d); ze = z(-oh)
        ways = [(e0, 1), (e1, -1)] if b.roof != "shed" else [(e0, 1)] if Face(b.low, 0).n[F.ax] * F.sg < 0 else [(e1, -1)]
        for e, s in ways:
            D = [-oh] + [d for d, _ in b.prof]; Q = lambda d, zz, o: F.p(e + s * d, o, zz)
            for d0, d1 in zip(D, D[1:]):
                za, zb = z(d0), z(d1); under = norm(add((-(d1 - d0), Z), ((zb - za) * s, F.tv)))
                g = 0.010 if self.lod < 2 else 0.0; m.face([Q(d0, za - g, rk), Q(d1, zb - g, rk), Q(d1, zb - fh, rk), Q(d0, za - fh, rk)], F.n, tr, None, 0.1); m.face([Q(d0, za - fh, rk), Q(d1, zb - fh, rk), Q(d1, zb - fh, rk - 0.022), Q(d0, za - fh, rk - 0.022)], under, tr, None, 0.1)
                if d1 > 0.0: m.face([Q(max(d0, 0), z(max(d0, 0)) - fh + 0.02, 0), Q(d1, zb - fh + 0.02, 0), Q(d1, zb - fh + 0.02, rk - 0.01), Q(max(d0, 0), z(max(d0, 0)) - fh + 0.02, rk - 0.01)], under, b.soffit)
                if d1 > 0 and self.lod < 2 and side in b.walls and b.roof != "shed":      # board on the wall under the soffit
                    q0 = max(d0, 0.0); w = 0.135; m.face([Q(q0, z(q0) - fh + 0.02, 0.026), Q(d1, zb - fh + 0.02, 0.026), Q(d1, zb - fh + 0.02 - w, 0.026), Q(q0, z(q0) - fh + 0.02 - w, 0.026)], F.n, tr, None, 0.1)
                    m.face([Q(d1, zb - fh + 0.02 - w, 0.026), Q(q0, z(q0) - fh + 0.02 - w, 0.026), Q(q0, z(q0) - fh + 0.02 - w, 0.0), Q(d1, zb - fh + 0.02 - w, 0.0)], under, tr, None, 0.1)
            if not b.open_eave:                               # closed end of the eave box
                zw = z(0) - fh
                if zw > ze - fh + 0.004:
                    m.face([Q(-oh, ze - fh, rk), Q(0.0, zw, rk), Q(0.0, ze - fh, rk)], F.n, tr, None, 0.1); m.face([Q(0.0, ze - fh, rk), Q(0.0, zw + 0.02, rk), Q(0.0, zw + 0.02, 0), Q(0.0, ze - fh, 0)], tuple(s * k for k in F.tv), tr, None, 0.1); m.face([Q(-oh, ze - fh, rk), Q(0.0, ze - fh, rk), Q(0.0, ze - fh, 0.0), Q(-oh, ze - fh, 0.0)], (0, 0, -1), b.soffit)
    def ridges(self, b):
        """Caps along ridges and hips."""
        m = self.m; mat = b.mat or self.col["roof"]; zt = b.top; w = 0.150; n = 0; L = []
        if b.roof in ("gable", "gambrel"):
            r = b.rake + 0.02; c = (b.y0 + b.y1) / 2 if b.axis == "x" else (b.x0 + b.x1) / 2
            A, B = ((b.x0 - (0 if "W" in b.shut else r), c, zt), (b.x1 + (0 if "E" in b.shut else r), c, zt)) if b.axis == "x" else ((c, b.y0 - (0 if "S" in b.shut else r), zt), (c, b.y1 + (0 if "N" in b.shut else r), zt)); L = [(A, B, b.k)]
        else:
            h = b.half; X0, X1, Y0, Y1 = b.x0, b.x1, b.y0, b.y1; P = [(X0 + h, (Y0 + Y1) / 2, zt), (X1 - h, (Y0 + Y1) / 2, zt)] if X1 - X0 >= Y1 - Y0 else [((X0 + X1) / 2, Y0 + h, zt), ((X0 + X1) / 2, Y1 - h, zt)]
            if math.dist(*P) > 0.1: L.append((P[0], P[1], b.k))
            for x, y, sx, sy in ((X0, Y0, -1, -1), (X1, Y0, 1, -1), (X1, Y1, 1, 1), (X0, Y1, -1, 1)): e = (x + sx * (b.oh + 0.02), y + sy * (b.oh + 0.02), b.z0 + b.rise(-b.oh - 0.02)); L.append((e, min(P, key=lambda p: math.dist(p, e)), b.k / math.sqrt(2)))
        for A, B, k in L:
            d = norm(sub(B, A)); D = math.dist(A, B); side = norm((d[1], -d[0], 0.0)); c = 1 / math.hypot(1, k); down = [add((sg * c, side), (-k * c, Z)) for sg in (-1, 1)]; nr = [norm(add((sg * k * c, side), (c, Z))) for sg in (-1, 1)]; step = 0.143 if self.lod == 0 else D; N = max(1, round(D / step)); g = D / N
            for i in range(N):
                P = []; hb, ht = (0.022, 0.009) if self.lod == 0 else (0.016, 0.016)
                for t, h in ((i * g, hb), ((i + 1) * g, ht)): o = add((1, A), (t, d)); P.append([add((1, o), (w, down[0]), (h * 0.6, nr[0])), add((1, o), (h, Z)), add((1, o), (w, down[1]), (h * 0.6, nr[1]))])
                v = self.r.randrange(8) * EXPO; u = self.r.uniform(0, 4)
                for j in (0, 1):
                    m.face([P[0][j], P[0][j + 1], P[1][j + 1], P[1][j]], nr[j], mat, [(u, v), (u + w, v), (u + w, v + min(g, 4)), (u, v + min(g, 4))] if g < 1 else [(0, u), (w, u), (w, u + D), (0, u + D)])
                    if self.lod == 0: m.face([P[0][j], P[0][j + 1], add((1, P[0][j + 1]), (-0.015, nr[j])), add((1, P[0][j]), (-0.015, nr[j]))], neg(d), "p:shingle_edge")
    # ---- everything that depends on all bodies
    def build(self):
        for b in self.bodies:
            for s in b.walls: self.wall(b, s)
            if b.walls and b.walls != "none": self.corners(b); self.foundation(b)
            self.roof(b)
            if b.solid and b.lo < 0.05: self.cols.append(((b.x0, b.y0, -0.3), (b.x1, b.y1, b.plate)))
        return self

NEAR = {"white", "white_warm", "cream", "blue_slate", "blue_light", "sage", "olive", "yellow", "greige", "taupe", "grey", "charcoal", "navy", "tan", "barn_red"}

def finish(ctx, H, name, glow_group="street_homes", baked=None):
    """Blender objects of a finished house: one mesh, the lit rooms apart (their group fades in after sunset), box colliders. baked False (always at lod 2): the *_far materials, no light map, probes only.
    The key "keep" makes both meshes nodes of their own: the assembler would cut a merged house into six cells of 9 m, six times the draw calls."""
    root = ctx.root(name); o = H.m.obj(ctx, root, lambda m: m != "homes_glow", name=name, rename=(lambda m: m if m == "homes_glass" else m + "_far") if H.lod == 2 or baked is False else None); g = H.m.obj(ctx, root, lambda m: m == "homes_glow", glow_group, name + "_rooms"); ctx.hs(o, {"keep": "house"})
    if g: ctx.hs(g, {"group": glow_group, "keep": "rooms"})
    sg = -1 if H.m.mirror else 1
    for lo, hi in H.cols:
        s = [hi[i] - lo[i] for i in range(3)]
        if min(s) > 0.01: ctx.col(root, s, (sg * (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    print(f"{name} lod {H.lod}: {H.m.tris()} triangles, {len(H.cols)} colliders"); return root
