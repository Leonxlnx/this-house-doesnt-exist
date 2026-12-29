"""House shell, Lane A: mesh builder and the hardware of doors, windows and the garage door.

MB collects many parts into ONE mesh with exact corner normals (a one-segment bevel whose corners carry the normals of the
big faces shades like a perfectly round edge), UVs in metres (grain along V) and material names. It needs no modifiers and no
depsgraph, so the whole house builds in seconds. All hardware functions draw into an MB, or return one that is instanced.

Axes used here: a door or window looks along -Y (outside, or the push side), +Y is the inside or the pull side, Z is up.
"""
import bpy, json, math, random, zlib
from mathutils import Matrix, Vector
import hl

RAD = math.radians
AXV = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1)), "-x": Vector((-1, 0, 0)), "-y": Vector((0, -1, 0)), "-z": Vector((0, 0, -1))}
MIRROR_X = Matrix.Diagonal((-1, 1, 1, 1))


def seed_of(text):
    """Stable seed from a string (Python's own hash() changes per process)."""
    return zlib.crc32(str(text).encode()) % 9973


def move(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def turn(deg, axis="z"):
    return Matrix.Rotation(RAD(deg), 4, AXV[axis])


# ------------------------------------------------------------------ 2D profiles
def prof(points, segs=1, closed=True, hint=None, tw=0.05):
    """Profile of a swept part. points: (t, u, y, r, mat); t = share of the member's width, u = metres added to it, r = corner radius.
    Returns segments (A, B, nA, nB, mat, lenA, lenB) with A = (t, u, y) and 2D normals (nu, ny). closed profiles point outwards,
    open ones towards `hint`."""
    n = len(points)
    q = [Vector((p[0] * tw + p[1], p[2])) for p in points]
    area = sum(q[i].x * q[(i + 1) % n].y - q[(i + 1) % n].x * q[i].y for i in range(n))
    sg = 1 if area > 0 else -1
    count = n if closed else n - 1

    def direction(i):
        d = q[(i + 1) % n] - q[i]
        return d.normalized() if d.length > 1e-9 else Vector((1, 0))
    dirs = [direction(i) for i in range(count)]
    if hint is not None and sum((d.y * hint[0] - d.x * hint[1]) for d in dirs) * sg < 0:
        sg = -sg
    normal = [Vector((d.y, -d.x)) * sg for d in dirs]
    starts, ends, arcs = {}, {}, {}
    for i, p in enumerate(points):
        a = (p[0], p[1], p[2])
        i0, i1 = (i - 1) % n if closed else i - 1, i if i < count else None
        r = p[3] if len(p) > 3 else 0
        if r <= 0 or i0 < 0 or i1 is None:
            if i1 is not None: starts[i1] = a
            if i0 >= 0: ends[i0] = a
            continue
        d0, d1 = dirs[i0], dirs[i1]
        s, e = (a[0], a[1] - d0.x * r, a[2] - d0.y * r), (a[0], a[1] + d1.x * r, a[2] + d1.y * r)
        ends[i0], starts[i1] = s, e
        ring, last = [], (s, normal[i0])
        for k in range(1, segs + 1):
            f = k / segs
            pt = tuple((1 - f) ** 2 * s[j] + 2 * f * (1 - f) * a[j] + f * f * e[j] for j in range(3))
            nn = (normal[i0] * (1 - f) + normal[i1] * f)
            nn = nn.normalized() if nn.length > 1e-6 else normal[i1]
            ring.append((last[0], pt, last[1], nn)); last = (pt, nn)
        arcs[i1] = ring
    out, L = [], 0.0

    def push(A, B, nA, nB, mat):
        nonlocal L
        l = math.hypot((B[0] - A[0]) * tw + B[1] - A[1], B[2] - A[2])
        if l > 1e-7:
            out.append((A, B, nA, nB, mat, L, L + l)); L += l
    for i in range(count):
        mat = points[i][4] if len(points[i]) > 4 else None
        for A, B, nA, nB in arcs.get(i, ()):
            push(A, B, nA, nB, mat)
        push(starts[i], ends[i], normal[i], normal[i], mat)
    return out


def rounded(pts, r):
    """[(a, b), ...] with one radius for all corners, as prism() wants them."""
    return [(p[0], p[1], p[2] if len(p) > 2 else r) for p in pts]


def rect2(a0, b0, a1, b1, r=0.0):
    return [(a0, b0, r), (a1, b0, r), (a1, b1, r), (a0, b1, r)]


# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(self, seed=0):
        self.V, self.F, self.N, self.U, self.M = [], [], [], [], []
        self.mats = []
        self.k = seed_of(seed) * 101
        self.T = None
        self._w = {}

    # -- plumbing
    def at(self, matrix):
        """Context: everything drawn inside `with mb.at(M):` is transformed by M."""
        mb = self

        class _At:
            def __enter__(s): s.old = mb.T; mb.T = matrix if s.old is None else s.old @ matrix; return mb
            def __exit__(s, *a): mb.T = s.old
        return _At()

    def _mat(self, name):
        if name not in self.mats: self.mats.append(name)
        return self.mats.index(name)

    def _off(self, key=None):
        if key is None: self.k += 1; r = random.Random(self.k)
        else: r = random.Random(seed_of(key))
        return r.uniform(0, 7), r.uniform(0, 7)

    def _new(self): self._w = {}

    def face(self, pts, nrm, uv, mat):
        """One polygon. Winding follows the normals."""
        T = self.T
        P = [Vector(p) for p in pts]; N = [Vector(n) for n in nrm]
        if T is not None:
            R = T.to_3x3(); P = [T @ p for p in P]; N = [R @ n for n in N]
        idx, keep = [], []
        for i, p in enumerate(P):
            key = (round(p.x, 6), round(p.y, 6), round(p.z, 6)); v = self._w.get(key)
            if v is None: v = len(self.V); self._w[key] = v; self.V.append((p.x, p.y, p.z))
            if v not in idx: idx.append(v); keep.append(i)
        if len(idx) < 3: return
        g = Vector((0, 0, 0)); m = len(keep)
        for j in range(m):
            a, b = P[keep[j]], P[keep[(j + 1) % m]]
            g += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if g.length < 1e-13: return
        s = sum((N[i] for i in keep), Vector((0, 0, 0)))
        if g.dot(s) < 0: idx.reverse(); keep.reverse()
        self.F.append(idx); self.N.append([tuple(N[i].normalized()) for i in keep]); self.U.append([uv[i] for i in keep]); self.M.append(self._mat(mat))

    def add(self, other, matrix=None):
        """Merge another builder's parts."""
        T = matrix if self.T is None else (self.T if matrix is None else self.T @ matrix)
        base = len(self.V); R = T.to_3x3() if T is not None else None; flip = T is not None and T.determinant() < 0
        self.V += [tuple(T @ Vector(v)) for v in other.V] if T is not None else other.V
        remap = [self._mat(m) for m in other.mats]
        for f, n, u, m in zip(other.F, other.N, other.U, other.M):
            f = [i + base for i in f]; n = [tuple(R @ Vector(x)) for x in n] if R is not None else list(n); u = list(u)
            if flip: f.reverse(); n.reverse(); u.reverse()
            self.F.append(f); self.N.append(n); self.U.append(u); self.M.append(remap[m])
        self._new(); return self

    # -- solids
    def box(self, lo, hi, mat, b=0.0012, grain=None, skip=(), key=None):
        """Box from corner to corner with eased edges. skip: main faces left out, for example ('-z',)."""
        self._new()
        a = [min(lo[i], hi[i]) for i in range(3)]; c = [max(lo[i], hi[i]) for i in range(3)]; d = [c[i] - a[i] for i in range(3)]
        b = min(b, min(d) * 0.45); g = "xyz".index(grain) if grain else max(range(3), key=lambda i: d[i]); ou, ov = self._off(key)
        E = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]

        def P(s, ax): return tuple((c[i] if s[i] else a[i]) if i == ax else ((c[i] - b) if s[i] else (a[i] + b)) for i in range(3))

        def uv(p, ax, sgn):
            o = [i for i in range(3) if i != ax]; v = g if g in o else o[1]; u = o[0] if v == o[1] else o[1]
            return (p[u] * sgn + ou + ax * 0.37, p[v] + ov + ax * 0.53)
        for ax in range(3):
            o = [i for i in range(3) if i != ax]
            for s in (0, 1):
                if ("-+"[s] + "xyz"[ax]) in skip: continue
                cs = []
                for q in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]; k[ax] = s; k[o[0]] = q[0]; k[o[1]] = q[1]; cs.append(P(k, ax))
                n = E[ax] * (1 if s else -1)
                self.face(cs, [n] * 4, [uv(p, ax, 1 if s else -1) for p in cs], mat)
        if b <= 0: return self
        for ax in range(3):
            o = [i for i in range(3) if i != ax]
            for s1 in (0, 1):
                for s2 in (0, 1):
                    k0 = [0, 0, 0]; k0[o[0]] = s1; k0[o[1]] = s2; k1 = list(k0); k1[ax] = 1
                    n1 = E[o[0]] * (1 if s1 else -1); n2 = E[o[1]] * (1 if s2 else -1); ps = [P(k0, o[0]), P(k1, o[0]), P(k1, o[1]), P(k0, o[1])]
                    self.face(ps, [n1, n1, n2, n2], [uv(p, o[0], 1 if s1 else -1) for p in ps], mat)
        for i in range(8):
            s = [(i >> j) & 1 for j in range(3)]; ps = [P(s, 0), P(s, 1), P(s, 2)]
            self.face(ps, [E[j] * (1 if s[j] else -1) for j in range(3)], [uv(p, 0, 1) for p in ps], mat)
        return self

    def quad(self, pts, n, mat, key=None):
        self._new(); ou, ov = self._off(key); a = max(range(3), key=lambda i: abs(n[i])); o = [i for i in range(3) if i != a]
        self.face(pts, [n] * len(pts), [(p[o[0]] + ou, p[o[1]] + ov) for p in pts], mat); return self

    def pane(self, x0, z0, x1, z1, y0, y1, mat):
        """Glass pane: only its two visible faces."""
        self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mat)
        return self.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), mat)

    def ring(self, rect, w, segs, sides="lrbt", cx=(), cz=(), key=None):
        """Rectangular frame in the XZ plane with mitred corners. rect = outer (x0, z0, x1, z1); w = member widths (l, r, b, t);
        segs from prof(): u goes from the outer edge inwards. Sides left out end square on the rectangle."""
        self._new(); x0, z0, x1, z1 = rect; W = dict(zip("lrbt", w if isinstance(w, (tuple, list)) else (w,) * 4))

        def off(s, p): return p[0] * W[s] + p[1] if s in sides else 0.0
        for s in sides:
            ou, ov = self._off(None if key is None else f"{key}{s}"); vert = s in "lr"
            for A, B, nA, nB, mat, la, lb in segs:
                row = []
                for p, n, l in ((A, nA, la), (B, nB, lb)):
                    o = off(s, p)
                    if vert:
                        c = x0 + o if s == "l" else x1 - o; run = [z0 + off("b", p), *[z for z in cz], z1 - off("t", p)]
                        pts = [(c, p[2], z) for z in run]; nn = (n[0] if s == "l" else -n[0], n[1], 0)
                    else:
                        c = z0 + o if s == "b" else z1 - o; run = [x0 + off("l", p), *[x for x in cx], x1 - off("r", p)]
                        pts = [(x, p[2], c) for x in run]; nn = (0, n[1], n[0] if s == "b" else -n[0])
                    row.append((pts, nn, [(l + ou, r + ov) for r in run]))
                (pa, na, ua), (pb, nb, ub) = row
                for k in range(len(pa) - 1):
                    self.face([pa[k], pa[k + 1], pb[k + 1], pb[k]], [na, na, nb, nb], [ua[k], ua[k + 1], ub[k + 1], ub[k]], mat)
        return self

    def prism(self, pts, axis, a, b, mat, segs=1, caps=True, cb=0.0, key=None):
        """Extrude the outline [(p, q, radius), ...] from a to b along an axis. Planes: x: (y, z), y: (x, z), z: (x, y). cb eases the ends."""
        self._new(); ou, ov = self._off(key); ax = "xyz".index(axis); o = [i for i in range(3) if i != ax]
        S = prof([(0, p[0], p[1], p[2] if len(p) > 2 else 0, mat) for p in pts], segs)

        def P(q, h): v = [0, 0, 0]; v[ax] = h; v[o[0]] = q[0]; v[o[1]] = q[1]; return tuple(v)
        lo, hi = min(a, b), max(a, b); cb = min(cb, (hi - lo) * 0.45) if caps else 0
        for A, B, nA, nB, m, la, lb in S:
            pa, pb = A[1:], B[1:]
            self.face([P(pa, lo + cb), P(pb, lo + cb), P(pb, hi - cb), P(pa, hi - cb)], [P(nA, 0), P(nB, 0), P(nB, 0), P(nA, 0)],
                      [(la + ou, lo + ov), (lb + ou, lo + ov), (lb + ou, hi + ov), (la + ou, hi + ov)], mat)
        if caps:
            n = len(S); ring, inset = [s[0][1:] for s in S], []
            for i in range(n):
                m = (Vector(S[i - 1][3]) + Vector(S[i][2])); m = m.normalized() if m.length > 1e-6 else Vector(S[i][2])
                k = cb / max(m.dot(Vector(S[i][2])), 0.4); inset.append((ring[i][0] - m.x * k, ring[i][1] - m.y * k))
            for h, s in ((lo, -1), (hi, 1)):
                N = [0, 0, 0]; N[ax] = s; N = tuple(N)
                if cb:
                    for i in range(n):
                        j = (i + 1) % n
                        self.face([P(ring[i], h - s * cb), P(ring[j], h - s * cb), P(inset[j], h), P(inset[i], h)], [P(S[i][2], 0), P(S[i][3], 0), N, N],
                                  [(ring[i][0] + ou, ring[i][1] + ov), (ring[j][0] + ou, ring[j][1] + ov), (inset[j][0] + ou, inset[j][1] + ov), (inset[i][0] + ou, inset[i][1] + ov)], mat)
                self.face([P(q, h) for q in inset], [N] * n, [(q[0] + ou, q[1] + ov) for q in inset], mat)
        return self

    def lathe(self, profile, mat, at=(0, 0, 0), axis="z", n=24, sharp=40):
        """Revolve [(radius, height), ...] about an axis through `at`. List the profile from the base axis over the outside to the top."""
        self._new(); ou, ov = self._off(); p = [q for i, q in enumerate(profile) if i == 0 or math.dist(q, profile[i - 1]) > 1e-8]
        M = move(*at) @ Vector((0, 0, 1)).rotation_difference(AXV[axis]).to_matrix().to_4x4()
        sn = []
        for (r0, z0), (r1, z1) in zip(p, p[1:]):
            sn.append(Vector((z1 - z0, r0 - r1)).normalized())
        rm = max(r for r, _ in p); acc = [0]
        for i in range(1, len(p)): acc.append(acc[-1] + math.dist(p[i], p[i - 1]))

        def vn(i, k):   # normal of profile point k seen from segment i
            j = k - 1 if k == i else k
            if 0 <= j < len(sn) and sn[i].dot(sn[j]) > math.cos(RAD(sharp)): return (sn[i] + sn[j]).normalized()
            return sn[i]
        cs = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        with self.at(M):
            for i in range(len(p) - 1):
                (r0, z0), (r1, z1) = p[i], p[i + 1]; na, nb = vn(i, i), vn(i, i + 1)
                for k in range(n):
                    (c0, s0), (c1, s1) = cs[k], cs[k + 1]; u0, u1 = k / n * 2 * math.pi * rm + ou, (k + 1) / n * 2 * math.pi * rm + ou; va, vb = acc[i] + ov, acc[i + 1] + ov
                    pts = [(r0 * c0, r0 * s0, z0), (r0 * c1, r0 * s1, z0), (r1 * c1, r1 * s1, z1), (r1 * c0, r1 * s0, z1)]
                    self.face(pts, [(na.x * c0, na.x * s0, na.y), (na.x * c1, na.x * s1, na.y), (nb.x * c1, nb.x * s1, nb.y), (nb.x * c0, nb.x * s0, nb.y)], [(u0, va), (u1, va), (u1, vb), (u0, vb)], mat)
        return self

    def cyl(self, r, h, mat, at=(0, 0, 0), axis="z", n=20, b=0.0006, r2=None):
        r2 = r if r2 is None else r2; b = min(b, h * 0.4, r * 0.4, max(r2, 1e-4) * 0.4)
        return self.lathe([(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)], mat, at, axis, n, sharp=50)

    def tube(self, path, shape, mat, n=16, e=2.0, up=(0, 0, 1), dome=0.0, closed=False, caps=True):
        """Sweep a (super)ellipse. shape: (a, b) or one per path point, a = half size along `up`, b = sideways; e = 2 round, 4 square-ish."""
        self._new(); ou, ov = self._off(); P = [Vector(p) for p in path]; m = len(P)
        S = [shape] * m if not isinstance(shape[0], (tuple, list)) else list(shape); up = Vector(up)
        T = [(P[(i + 1) % m] - P[i - 1] if closed else P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized() for i in range(m)]
        ang = [2 * math.pi * k / n for k in range(n)]; pw = lambda v, q: math.copysign(abs(v) ** q, v)
        rings = []
        dist = 0.0

        def ring(p, t, a, b, tilt):
            side = t.cross(up); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0)); u2 = side.cross(t).normalized(); out = []
            for w in ang:
                x, y = pw(math.cos(w), 2 / e), pw(math.sin(w), 2 / e)
                nn = (u2 * pw(x, e - 1) / max(a, 1e-6) + side * pw(y, e - 1) / max(b, 1e-6)); nn = nn.normalized() if nn.length > 1e-9 else t
                out.append((p + u2 * (x * a) + side * (y * b), (nn * math.cos(tilt) + t * math.sin(tilt)) if tilt >= 0 else (nn * math.cos(tilt) - t * math.sin(-tilt))))
            return out
        if dome and not closed:
            for k in (3, 2, 1):
                f = k * RAD(30); q = dome * (1 - math.cos(f)); rings.append((ring(P[0] - T[0] * dome * math.sin(f), T[0], S[0][0] - q, S[0][1] - q, -f), -dome * math.sin(f)))
        for i in range(m):
            if i: dist += (P[i] - P[i - 1]).length
            rings.append((ring(P[i], T[i], S[i][0], S[i][1], 0.0), dist))
        if dome and not closed:
            for k in (1, 2, 3):
                f = k * RAD(30); q = dome * (1 - math.cos(f)); rings.append((ring(P[-1] + T[-1] * dome * math.sin(f), T[-1], S[-1][0] - q, S[-1][1] - q, f), dist + dome * math.sin(f)))
        if closed: rings.append((rings[0][0], dist + (P[0] - P[-1]).length))
        per = math.pi * (S[0][0] + S[0][1])
        for (ra, da), (rb, db) in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n; u0, u1 = ou + per * k / n, ou + per * (k + 1) / n
                self.face([ra[k][0], ra[j][0], rb[j][0], rb[k][0]], [ra[k][1], ra[j][1], rb[j][1], rb[k][1]], [(u0, da + ov), (u1, da + ov), (u1, db + ov), (u0, db + ov)], mat)
        if caps and not closed:
            for r, t in ((rings[0][0], -T[0]), (rings[-1][0], T[-1])):
                self.face([q[0] for q in r], [t] * n, [(q[0].x + ou, q[0].z + ov) for q in r], mat)
        return self

    def sweep(self, path, outline, mat, up=(1, 0, 0), caps=True):
        """Sweep a closed outline [(a, b, radius)] with flat sides along a path: a runs along `up`, b along tangent x up."""
        self._new(); ou, ov = self._off(); P = [Vector(p) for p in path]; m = len(P); up = Vector(up)
        S = prof([(0, q[0], q[1], q[2] if len(q) > 2 else 0, mat) for q in outline]); fr, d = [], 0.0
        for i in range(m):
            t = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized(); side = t.cross(up).normalized(); u2 = side.cross(t).normalized()
            if i: d += (P[i] - P[i - 1]).length
            fr.append((P[i], u2, side, t, d))
        for i in range(m - 1):
            (p0, u0, s0, _, d0), (p1, u1, s1, _, d1) = fr[i], fr[i + 1]
            for A, B, nA, nB, _, la, lb in S:
                self.face([p0 + u0 * A[1] + s0 * A[2], p0 + u0 * B[1] + s0 * B[2], p1 + u1 * B[1] + s1 * B[2], p1 + u1 * A[1] + s1 * A[2]],
                          [u0 * nA[0] + s0 * nA[1], u0 * nB[0] + s0 * nB[1], u1 * nB[0] + s1 * nB[1], u1 * nA[0] + s1 * nA[1]], [(la + ou, d0 + ov), (lb + ou, d0 + ov), (lb + ou, d1 + ov), (la + ou, d1 + ov)], mat)
        if caps:
            for (p, u, s, t, _), k in ((fr[0], -1), (fr[-1], 1)):
                self.face([p + u * q[0][1] + s * q[0][2] for q in S], [t * k] * len(S), [(q[0][1] + ou, q[0][2] + ov) for q in S], mat)
        return self

    # -- finish
    def tris(self): return sum(len(f) - 2 for f in self.F)

    def mesh(self, ctx, name):
        me = bpy.data.meshes.new(name); me.from_pydata(self.V, [], self.F); me.update()
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for f in self.U for q in f for c in q])
        me.polygons.foreach_set("material_index", self.M); me.polygons.foreach_set("use_smooth", [True] * len(self.F))
        for m in self.mats: me.materials.append(ctx.mat(m))
        me.normals_split_custom_set([n for f in self.N for n in f]); me.update()
        return me

    def obj(self, ctx, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), room=None, hs=None):
        return place_mesh(ctx, self.mesh(ctx, name), name, parent, at, rot, room, hs)


def place_mesh(ctx, me, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), room=None, hs=None):
    o = bpy.data.objects.new(name, me); o.location = at; o.rotation_euler = [RAD(r) for r in rot]; hl.link(o, parent); o["id"] = name
    if room: o["room"] = room
    if hs: ctx.hs(o, hs)
    return o


def shared(ctx, key, draw):
    """One mesh datablock per key and scene: repeated hardware is instanced."""
    me = bpy.data.meshes.get("hw_" + key)
    return me if me is not None else draw().mesh(ctx, "hw_" + key)


# ------------------------------------------------------------------ small parts
def screw(mb, at, axis, mat, r=0.0042, slot="op_dark", spin=0.0):
    """Countersunk screw head, flush, with a cross recess."""
    mb.lathe([(r, 0), (r * 0.86, r * 0.10), (r * 0.4, r * 0.15), (0, r * 0.16)], mat, at, axis, 14)
    M = move(*at) @ Vector((0, 0, 1)).rotation_difference(AXV[axis]).to_matrix().to_4x4() @ turn(spin)
    a, b, z = r * 0.62, r * 0.13, r * 0.175
    with mb.at(M):
        mb.quad([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)], (0, 0, 1), slot); mb.quad([(-b, -a, z + 1e-5), (b, -a, z + 1e-5), (b, a, z + 1e-5), (-b, a, z + 1e-5)], (0, 0, 1), slot)


HINGE_H, HINGE_R = 0.089, 0.0058


def hinge(jamb, leaf, z, gap, mat="op_hw_black", h=HINGE_H, stop=0, face=0.0137):
    """3.5 inch butt hinge with a 1/4 inch corner radius. Pin axis = Z through the origin, leaf towards +X, knuckle on the +Y side.
    stop: angle at which a pin stop holds the leaf (0 = none); face: how far the casing stands out from the pin."""
    r = HINGE_R; out = [(-0.0385, z - h / 2, 0.0065), (-0.0385, z + h / 2, 0.0065), (-0.0005, z + h / 2, 0), (-0.0005, z - h / 2, 0)]
    jamb.prism(out, "x", -gap / 2 - 0.0021, -gap / 2 + 0.00025, mat, 3, cb=0.0002); leaf.prism(out, "x", gap / 2 - 0.00025, gap / 2 + 0.0021, mat, 3, cb=0.0002)
    for i, (y, dz) in enumerate(((-0.0155, 0.0325), (-0.0285, 0.0), (-0.0155, -0.0325))):
        screw(jamb, (-gap / 2 + 0.00025, y, z + dz), "x", mat, spin=17 + 31 * i); screw(leaf, (gap / 2 - 0.00025, y, z + dz), "-x", mat, spin=5 + 47 * i)
    k = h / 5
    for i in range(5):
        (jamb if i % 2 == 0 else leaf).cyl(r, k - 0.0005, mat, (0, 0, z - h / 2 + i * k + 0.00025), n=18, b=0.0004)
    for s, a in ((1, "z"), (-1, "-z")):
        jamb.lathe([(0.0042, 0), (0.0052, 0.0006), (0.0054, 0.0022), (0.0044, 0.0036), (0.0022, 0.0042), (0, 0.0044)], mat, (0, 0, z + s * h / 2), a, 16)
    if stop:   # hinge pin door stop: a collar on the pin, a pad against the casing, a threaded arm whose pad meets the open leaf
        z1 = z + h / 2 + 0.0046; zc = z1 + 0.0021; pad = 0.0058; jamb.cyl(0.0085, 0.0042, mat, (0, 0, z1), n=18)
        jamb.tube([(0, 0, zc), (-0.0035, 0.0115, zc), (-0.0100, face + 0.0065, zc), (-0.0310, face + 0.0072, zc)], (0.0021, 0.0032), mat, 10, 3, dome=0.0015)
        jamb.tube([(-0.0290, face + 0.0066, zc), (-0.0290, face + 0.0016, zc)], (pad, pad), "op_seal", 14, dome=0.0015)
        with jamb.at(turn(stop)):
            jamb.tube([(0, 0, zc), (0.0110, 0.0030, zc), (0.0360, 0.0030, zc)], (0.0021, 0.0032), mat, 10, 3, dome=0.0015)
            jamb.cyl(0.0022, 0.013, mat, (0.0330, 0.0080, zc), "-y", 10, b=0.0004); jamb.tube([(0.0330, -0.0008, zc), (0.0330, 0.0016 - r, zc)], (pad, pad), "op_seal", 14, dome=0.0015)


def lever(T, mat="op_brass"):
    """Lever pair on one spindle. Origin: spindle in the middle of the leaf. The levers point to -X; turning about -Y presses them down."""
    mb = MB("lever")
    for s in (-1, 1):
        y0, y1 = s * (T / 2 + 0.0075), s * (T / 2 + 0.047); mb.lathe([(0.0128, 0), (0.0128, 0.0032), (0.0118, 0.0042), (0.0088, 0.0046)], mat, (0, y0, 0), "y" if s > 0 else "-y", 24)
        path = hl.fillet_path([(0, y0, 0), (0, y1, 0), (-0.114, y1, 0)], 0.017, 7); path = path[:-1] + [tuple(Vector(path[-2]).lerp(Vector(path[-1]), f)) for f in (0.2, 0.55, 1.0)]
        shape = []
        for p in path:
            f = min(1.0, max(0.0, -p[0] / 0.026)); f = f * f * (3 - 2 * f); e = -p[0] / 0.114
            shape.append(((1 - f) * 0.0086 + f * (0.0102 - 0.0010 * e), (1 - f) * 0.0086 + f * (0.0056 - 0.0008 * e)))
        mb.tube(path, shape, mat, 20, 2.6, dome=0.0036)
    return mb


def rosettes(mb, T, z, x, mat="op_hw_black", r=0.0275, privacy=0):
    """Round roses on both faces of a leaf. privacy: side (+1 or -1) that carries the turn button; the other side gets the release hole."""
    for s in (-1, 1):
        a = "y" if s > 0 else "-y"
        mb.lathe([(r, -0.0004), (r, 0.0048), (r - 0.0012, 0.0070), (r - 0.0040, 0.0080), (0.0090, 0.0080)], mat, (x, s * T / 2, z), a, 36)
        if privacy and s == -privacy: mb.cyl(0.0014, 0.0004, "op_dark", (x + 0.0195, s * (T / 2 + 0.0079), z), a, 10, b=0.0001)


def turn_button(mat="op_brass"):
    """Privacy button. Origin on the rose, axis +Y outwards from the leaf."""
    mb = MB("turn"); mb.cyl(0.0042, 0.0050, mat, axis="y", n=16); return _paddle(mb, 0.0125, 0.0030, 0.0040, 0.0100, mat)


def _paddle(mb, w, t, y0, y1, mat):
    """Flat grip standing on +Y, wide along Z."""
    return mb.prism([(y0, -w * 0.36, 0.0008), (y1, -w / 2, 0.0022), (y1, w / 2, 0.0022), (y0, w * 0.36, 0.0008)], "x", -t / 2, t / 2, mat, 3, cb=min(0.0008, t * 0.3))


def edge_plate(mb, x, yc, z, mat, w=0.0255, h=0.057, nx=1):
    """Latch or bolt face plate, let into the edge of a leaf at x (faces +X)."""
    out = [(yc - w / 2, z - h / 2, 0.0063), (yc + w / 2, z - h / 2, 0.0063), (yc + w / 2, z + h / 2, 0.0063), (yc - w / 2, z + h / 2, 0.0063)]
    mb.prism(out, "x", x - 0.002 * nx, x + 0.00025 * nx, mat, 3, cb=0.0002)
    for s in (-1, 1): screw(mb, (x + 0.00025 * nx, yc, z + s * (h / 2 - 0.0085)), "x" if nx > 0 else "-x", mat, 0.0038, spin=20 * s)


def latch_bolt(mat="op_stainless"):
    """Spring latch, 1/2 inch throw. Origin in the leaf edge, sticks out along +X, its slope leads when the door closes (towards -Y)."""
    mb = MB("latch"); mb.prism([(-0.014, 0.0062, 0), (-0.014, -0.0062, 0), (0.0012, -0.0062, 0.0008), (0.0116, 0.0028, 0.0012), (0.0116, 0.0062, 0.0006)], "z", -0.0112, 0.0112, mat, 2, cb=0.0006)
    return mb


def dead_bolt(mat="op_stainless"):
    """Deadbolt, 1 inch throw. Origin in the leaf edge, drawn back: slide it along +X by 0.0255."""
    mb = MB("bolt"); return mb.box((-0.040, -0.0073, -0.0125), (0.0006, 0.0073, 0.0125), mat, 0.0016)


def strike(mb, x, yc, yedge, z, mat, hole=(0.0165, 0.029), h=0.057, lip=True):
    """Strike plate in a jamb face at x (faces -X). yc = middle of the hole, yedge = jamb edge on the +Y side, over which the lip curls."""
    w = 0.030; a, b = yc - w / 2, yc + w / 2; t0, t1 = x + 0.0018, x - 0.0004
    hy, hz = hole[0] / 2, hole[1] / 2
    mb.box((t0, a, z - h / 2), (t1, b, z - hz), mat, 0.0003); mb.box((t0, a, z + hz), (t1, b, z + h / 2), mat, 0.0003)
    mb.box((t0, a, z - hz), (t1, yc - hy, z + hz), mat, 0.0003); mb.box((t0, yc + hy, z - hz), (t1, b, z + hz), mat, 0.0003)
    d = 0.012   # the mortise behind the hole
    mb.quad([(x - 0.0001, yc - hy, z - hz), (x - 0.0001, yc + hy, z - hz), (x - 0.0001, yc + hy, z + hz), (x - 0.0001, yc - hy, z + hz)], (-1, 0, 0), "op_dark")
    if lip and yedge > b:
        mb.prism([(t0, b - 0.0004, 0), (t1, b - 0.0004, 0), (t1, yedge - 0.0012, 0.002), (t1 + 0.0044, yedge + 0.0036, 0.0008), (t1 + 0.0060, yedge + 0.0030, 0.0004), (t0, yedge - 0.0014, 0.0016)], "z", z - hz * 0.95, z + hz * 0.95, mat, 2, cb=0.0003)
    for s in (-1, 1): screw(mb, (t1, yc, z + s * (h / 2 - 0.0085)), "-x", mat, 0.0038, spin=33 * s)


def deadbolt_trim(mb, T, z, x, mat, inside=1):
    """Fixed parts of a deadbolt on a leaf: cylinder with keyway on the outside (-inside), rose on the inside."""
    a = "-y" if inside > 0 else "y"; s = -inside; y = s * T / 2
    mb.lathe([(0.0325, -0.0004), (0.0325, 0.0022), (0.0318, 0.0034), (0.0285, 0.0170), (0.0270, 0.0186), (0.0145, 0.0190), (0.0138, 0.0182), (0.0105, 0.0182)], mat, (x, y, z), a, 44)
    mb.lathe([(0.0310, -0.0004), (0.0310, 0.0042), (0.0298, 0.0066), (0.0268, 0.0076), (0.0065, 0.0076)], mat, (x, inside * T / 2, z), "y" if inside > 0 else "-y", 40)


def key_plug():
    """Turning core of the lock with its keyway. Origin on the outside face of the leaf, looks along -Y, turns about Y."""
    mb = MB("plug"); mb.lathe([(0.0105, 0.0178), (0.0105, 0.0194), (0.0098, 0.0200), (0, 0.0202)], "op_stainless", axis="-y", n=28)
    return mb.prism([(-0.0009, -0.0044, 0.0004), (0.0009, -0.0044, 0.0004), (0.0009, 0.0004), (0.0021, 0.0014, 0.0004), (0.0021, 0.0042, 0.0008), (-0.0009, 0.0046, 0.0006)], "y", -0.0204, -0.0200, "op_dark")


KEYWAY_Y = -0.0203     # mouth of the keyway, measured from the leaf


def thumb_turn(mat="op_brass"):
    """Origin on the rose, axis +Y. Upright = open, lying = locked."""
    mb = MB("thumb"); mb.cyl(0.0068, 0.0085, mat, axis="y", n=20); return _paddle(mb, 0.036, 0.0068, 0.0060, 0.0235, mat)


def peephole(mb, x, z, T, mat):
    mb.lathe([(0.0085, 0), (0.0085, 0.0016), (0.0074, 0.0026), (0.0058, 0.0026), (0.0050, 0.0012)], mat, (x, -T / 2, z), "-y", 24); mb.lathe([(0.0054, 0.0008), (0.0040, 0.0019), (0, 0.0024)], "op_lens_black", (x, -T / 2, z), "-y", 18)
    mb.lathe([(0.0110, 0), (0.0110, 0.0024), (0.0098, 0.0038), (0.0050, 0.0038), (0.0046, 0.0010)], mat, (x, T / 2, z), "y", 26); mb.lathe([(0.0050, 0.0008), (0, 0.0014)], "op_lens_black", (x, T / 2, z), "y", 16)


# ------------------------------------------------------------------ window hardware
def sash_lock_base(mb, x, y, z, mat="op_hw_black"):
    """Cam lock body on the top edge of the lower sash, and the keeper on the upper sash (towards -Y)."""
    mb.prism([(x - 0.031, y - 0.0115, 0.004), (x + 0.031, y - 0.0115, 0.004), (x + 0.031, y + 0.0115, 0.004), (x - 0.031, y + 0.0115, 0.004)], "z", z - 0.0002, z + 0.0055, mat, 3, cb=0.0010)
    mb.cyl(0.0098, 0.0045, mat, (x, y - 0.0012, z + 0.0050), n=24, b=0.0008)
    for s in (-1, 1): screw(mb, (x + s * 0.0235, y, z + 0.0055), "z", mat, 0.0034, spin=20 * s)


def sash_keeper(mb, x, y, z, mat="op_hw_black"):
    mb.prism([(x - 0.027, y - 0.0085, 0.003), (x + 0.027, y - 0.0085, 0.003), (x + 0.027, y + 0.0060, 0.0015), (x - 0.027, y + 0.0060, 0.0015)], "z", z - 0.0002, z + 0.0035, mat, 2, cb=0.0008)
    mb.tube([(x - 0.017, y + 0.0035, z + 0.0065), (x, y + 0.0048, z + 0.0065), (x + 0.017, y + 0.0035, z + 0.0065)], (0.0042, 0.0022), mat, 12, 3.4, dome=0.0012)


def sash_lock_lever(mat="op_hw_black"):
    """Turns about Z on the lock body. Closed it points to -X, along the rail."""
    mb = MB("cam"); mb.cyl(0.0088, 0.0050, mat, (0, 0, 0), n=22, b=0.0010)
    mb.tube([(0, 0, 0.0026), (-0.013, 0.0010, 0.0028), (-0.024, 0.0022, 0.0042), (-0.036, 0.0030, 0.0062)], ((0.0022, 0.0062), (0.0022, 0.0052), (0.0021, 0.0050), (0.0020, 0.0064)), mat, 14, 3, dome=0.0012)
    mb.box((-0.0095, -0.0135, -0.0028), (0.0095, -0.0060, 0.0004), mat, 0.0008); return mb


def sash_lift(mb, x, y, z, mat="op_hw_black", w=0.088):
    """Hook lift on the inside face (+Y) of a bottom rail."""
    mb.prism([(y - 0.0002, z - 0.015, 0), (y + 0.0024, z - 0.015, 0.0010), (y + 0.0026, z - 0.0035, 0.0030), (y + 0.0165, z + 0.0005, 0.0060), (y + 0.0180, z + 0.0115, 0.0010), (y + 0.0158, z + 0.0117, 0.0010), (y + 0.0130, z + 0.0040, 0.0040), (y + 0.0026, z + 0.0025, 0.0030), (y + 0.0024, z + 0.0150, 0.0010), (y - 0.0002, z + 0.0150, 0)],
             "x", x - w / 2, x + w / 2, mat, 3, cb=0.0008)
    for s in (-1, 1): screw(mb, (x + s * w * 0.36, y + 0.0024, z + 0.0092), "y", mat, 0.0032, spin=28 * s)


def tilt_latch(mb, x, y, z, s, mat="op_jamb_liner"):
    """Flush tilt latch at the end of the lower sash's top rail; s = side it points to."""
    mb.box((x, y - 0.0085, z - 0.0002), (x - s * 0.052, y + 0.0085, z + 0.0014), mat, 0.0006); mb.box((x - s * 0.016, y - 0.0050, z + 0.0010), (x - s * 0.036, y + 0.0050, z + 0.0034), mat, 0.0008)


def crank_base(mb, x, y, z, mat="op_hw_black"):
    """Casement operator cover on the sill; the crank sits on its sloped front."""
    mb.prism([(y - 0.016, z, 0), (y + 0.020, z, 0.001), (y + 0.022, z + 0.010, 0.003), (y + 0.004, z + 0.029, 0.005), (y - 0.010, z + 0.030, 0.004), (y - 0.016, z + 0.026, 0.002)], "x", x - 0.064, x + 0.064, mat, 3, cb=0.0025)


CRANK_TILT = 20.0   # degrees between the crank spindle and the vertical


def crank(mat="op_hw_black"):
    """Folding crank. Origin on the spindle, turns about its own Z (the object itself is tilted). At rest it lies along the cover, to -X."""
    mb = MB("crank"); mb.T = turn(-90); mb.cyl(0.0105, 0.0115, mat, (0, 0, -0.002), n=26, b=0.0014)
    mb.tube([(0, 0, 0.0062), (0, -0.020, 0.0070), (0, -0.052, 0.0052), (0, -0.074, 0.0066)], ((0.0036, 0.0082), (0.0032, 0.0066), (0.0030, 0.0060), (0.0036, 0.0076)), mat, 16, 3, dome=0.0016)
    mb.cyl(0.0034, 0.010, mat, (0, -0.072, 0.008), n=14); mb.lathe([(0.0042, 0.0125), (0.0070, 0.0135), (0.0082, 0.0200), (0.0076, 0.0290), (0.0056, 0.0335), (0, 0.0345)], mat, (0, -0.072, 0), "z", 22); return mb


def casement_lock_base(mb, x, y, z, s, mat="op_hw_black"):
    """Escutcheon of the side lock on a jamb stop; the lever comes out towards the room (+Y)."""
    mb.prism(rect2(x - 0.0095, z - 0.052, x + 0.0095, z + 0.052, 0.004), "y", y - 0.0002, y + 0.0055, mat, 3, cb=0.0012)
    for k in (-1, 1): screw(mb, (x, y + 0.0055, z + k * 0.043), "y", mat, 0.0032, spin=25 * k)


def casement_lock_lever(mat="op_hw_black"):
    """Turns about X at its root; down = locked."""
    mb = MB("cl"); mb.tube([(0, 0, 0), (0, 0.0125, -0.006), (0, 0.0155, -0.030), (0, 0.0150, -0.058)], ((0.0036, 0.0054), (0.0036, 0.0054), (0.0032, 0.0056), (0.0032, 0.0070)), mat, 14, 3, up=(0, 1, 0.4), dome=0.0014); return mb


def pull_handle(mb, x, y, z, s, L, mat, off=0.047, w=0.026):
    """D pull with its back plate on a face looking to s*Y (patio door)."""
    mb.prism(rect2(x - w / 2, z - L / 2 - 0.012, x + w / 2, z + L / 2 + 0.012, 0.006), "y", y - s * 0.0002, y + s * 0.0065, mat, 3, cb=0.0014)
    path = hl.fillet_path([(x, y + s * 0.005, z - L / 2 + 0.016), (x, y + s * off, z - L / 2 + 0.016), (x, y + s * off, z + L / 2 - 0.016), (x, y + s * 0.005, z + L / 2 - 0.016)], 0.020, 6)
    mb.tube(path, (0.0066, 0.0092), mat, 18, 3, up=(1, 0, 0), dome=0)


def thumb_latch(mat="op_hw_black"):
    """Small lever of the patio door lock. Turns about Y, points up when open."""
    mb = MB("tl"); mb.cyl(0.0085, 0.0060, mat, axis="y", n=20, b=0.0010); mb.tube([(0, 0.0050, 0), (0, 0.0085, 0.012), (0, 0.0120, 0.030)], ((0.0060, 0.0030), (0.0052, 0.0028), (0.0060, 0.0026)), mat, 12, 3, up=(1, 0, 0), dome=0.0012); return mb


# ------------------------------------------------------------------ doorbell, keypad, wall button
def doorbell_body(mb):
    """Smart doorbell without its button. Origin: mounting plane, middle of the unit, looks to -Y."""
    mb.box((-0.0290, 0, -0.0700), (0.0290, -0.0140, 0.0700), "op_clad_black", 0.0022); mb.prism(rect2(-0.0235, -0.0640, 0.0235, 0.0640, 0.0100), "y", -0.0138, -0.0370, "op_hw_black", 5, cb=0.0022)
    mb.prism(rect2(-0.0195, 0.0130, 0.0195, 0.0590, 0.0070), "y", -0.0368, -0.0376, "op_lens_black", 4, cb=0.0003)
    mb.lathe([(0.0125, 0), (0.0125, 0.0018), (0.0110, 0.0028), (0.0085, 0.0028), (0.0078, 0.0014)], "op_hw_black", (0, -0.0374, 0.0375), "-y", 32); mb.lathe([(0.0080, 0.0012), (0.0062, 0.0036), (0.0034, 0.0050), (0, 0.0055)], "op_lens_black", (0, -0.0374, 0.0375), "-y", 24)
    for i in (-1, 0, 1): mb.box((i * 0.0045 - 0.0010, -0.0366, -0.0560), (i * 0.0045 + 0.0010, -0.0372, -0.0545), "op_dark", 0)


def doorbell_button():
    """Origin on the front face of the body; presses along +Y."""
    mb = MB("dbb"); mb.lathe([(0.0148, 0.0004), (0.0148, 0.0016), (0.0142, 0.0022), (0.0128, 0.0022)], "op_led_white", axis="-y", n=36); mb.lathe([(0.0128, 0.0004), (0.0128, 0.0026), (0.0120, 0.0034), (0.0060, 0.0030), (0, 0.0028)], "op_hw_black", axis="-y", n=36); return mb


def wall_button():
    """Garage wall control: a plate with one wide key. Returns (body, key). Looks to -Y."""
    b = MB("wb"); b.prism(rect2(-0.035, -0.0575, 0.035, 0.0575, 0.004), "y", 0.0002, -0.0145, "plastic_white", 3, cb=0.0020); b.box((-0.0040, -0.0143, -0.0420), (0.0040, -0.0152, -0.0405), "op_led_white", 0)
    k = MB("wk"); k.prism(rect2(-0.0245, -0.0290, 0.0245, 0.0290, 0.006), "y", 0.0030, -0.0040, "plastic_white", 4, cb=0.0016); k.prism([(-0.0090, -0.0045, 0.0006), (0.0090, -0.0045, 0.0006), (0, 0.0085, 0.0006)], "y", -0.0038, -0.0042, "plastic_grey"); return b, k


def keypad():
    """Outside keypad of the opener with a sliding cover (open). Returns (body, key). Looks to -Y."""
    b = MB("kp"); b.box((-0.034, 0, -0.066), (0.034, -0.012, 0.066), "op_clad_black", 0.002); b.prism(rect2(-0.031, -0.063, 0.031, 0.063, 0.007), "y", -0.0118, -0.0290, "plastic_black", 4, cb=0.0020)
    for r in range(4):
        for c in range(3):
            if r == 3 and c == 2: continue
            b.box((-0.0235 + c * 0.0165, -0.0288, 0.0350 - r * 0.0170), (-0.0095 + c * 0.0165, -0.0306, 0.0480 - r * 0.0170), "rubber_black", 0.0010)
    k = MB("kk"); k.box((0.0095, 0.0006, -0.0160), (0.0235, -0.0022, -0.0030), "op_nylon", 0.0010); return b, k


# ------------------------------------------------------------------ garage door hardware
def track_outline(w=0.052, d=0.024, t=0.0016, lip=0.012):
    """2 inch roller track. a: across the door's width (opening at +a), b: along the thickness of the door."""
    h = w / 2
    return [(-d, -h, 0.006), (d - 0.004, -h, 0.004), (d, -h + lip, 0.0005), (d - t, -h + lip, 0.0005), (d - 0.004 - t, -h + t, 0.003), (-d + t, -h + t, 0.005),
            (-d + t, h - t, 0.005), (d - 0.004 - t, h - t, 0.003), (d - t, h - lip, 0.0005), (d, h - lip, 0.0005), (d - 0.004, h, 0.004), (-d, h, 0.006)]


def roller(mb, x, y, z, s):
    """Nylon roller, stem towards the door (-s*X)."""
    mb.lathe([(0.004, -0.0065), (0.0205, -0.0065), (0.0232, -0.0045), (0.0232, 0.0045), (0.0205, 0.0065), (0.004, 0.0065)], "op_nylon", (x, y, z), "x", 20)
    mb.cyl(0.0050, 0.095, "op_galv", (x, y, z), "-x" if s > 0 else "x", 10); mb.cyl(0.0085, 0.0010, "op_galv", (x + 0.0065, y, z), "x", 14, b=0.0002); mb.cyl(0.0085, 0.0010, "op_galv", (x - 0.0065, y, z), "-x", 14, b=0.0002)


def section_hinge(mb, x, y, z, wide=0.075, foot=0.055):
    """Galvanised hinge over a section joint: this section's flap goes up from the pivot at height z, the knuckle belongs to it too."""
    g = "op_galv"; mb.box((x - wide / 2, y - 0.0002, z + 0.010), (x + wide / 2, y + 0.0020, z + 0.010 + foot), g, 0.0006)
    mb.prism([(y, z + 0.012, 0), (y + 0.0020, z + 0.012, 0.0008), (y + 0.0115, z + 0.0055, 0.0040), (y + 0.0100, z + 0.0040, 0.0030), (y, z + 0.0095, 0)], "x", x - wide / 2 + 0.004, x + wide / 2 - 0.004, g, 2)
    mb.cyl(0.0060, wide * 0.92, g, (x - wide * 0.46, y + 0.0065, z), "x", 14)
    for i in (-1, 1): mb.lathe([(0.0062, 0), (0.0062, 0.0030), (0.0050, 0.0040), (0, 0.0042)], g, (x + i * wide * 0.3, y + 0.0020, z + 0.034), "y", 6, sharp=30)


def hinge_foot(mb, x, y, z, wide=0.075, foot=0.055):
    """Lower half of the hinge on the section below the joint at height z."""
    g = "op_galv"; mb.box((x - wide / 2, y - 0.0002, z - 0.010 - foot), (x + wide / 2, y + 0.0020, z - 0.010), g, 0.0006)
    mb.prism([(y, z - 0.012, 0), (y, z - 0.0095, 0), (y + 0.0060, z - 0.0058, 0.003), (y + 0.0085, z - 0.0070, 0.003), (y + 0.0020, z - 0.0125, 0.0008)], "x", x - wide / 2 + 0.004, x + wide / 2 - 0.004, g, 2)
    for i in (-1, 1): mb.lathe([(0.0062, 0), (0.0062, 0.0030), (0.0050, 0.0040), (0, 0.0042)], g, (x + i * wide * 0.3, y + 0.0020, z - 0.034), "y", 6, sharp=30)
