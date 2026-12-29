"""Modelled tile walls and mosaic floors for the showers: every tile is a plate of its own with rounded edges, its own hair of tilt, one of up to three glazes and its own cut out of the stone; grout lies 1 mm back.
mats = one to three tile materials, the last name is the grout."""
import math, random
import bpy, hl
from mathutils import Vector, Matrix

class Mesh:
    """Collects polygons with exact corner normals; one mesh, several materials."""
    def __init__(self): self.v, self.n, self.uv, self.f, self.m = [], [], [], [], []
    def poly(self, pts, nor, uv, mat):
        k = len(self.v); self.v += pts; self.n += nor; self.uv += uv; self.f.append(tuple(range(k, k + len(pts)))); self.m.append(mat)
    def make(self, name, mats, parent, M=None):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in self.v], [], self.f); u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", [c for q in self.uv for c in q]); me.polygons.foreach_set("material_index", self.m)
        for m in mats: me.materials.append(m)
        me.shade_smooth(); me.normals_split_custom_set_from_vertices([Vector(n).normalized() for n in self.n])
        if M is not None: me.transform(M)
        return hl.link(bpy.data.objects.new(name, me), parent)

def inset(P, d):
    """Convex outline (counter-clockwise) moved in by d."""
    n = len(P); L = []
    for i in range(n):
        a, b = Vector(P[i]), Vector(P[(i + 1) % n]); t = (b - a).normalized(); L.append((a + Vector((-t.y, t.x)) * d, t))
    out = []
    for i in range(n):
        (p, t), (q, s) = L[i - 1], L[i]; c = t.x * s.y - t.y * s.x; w = q - p; out.append(tuple(q) if abs(c) < 1e-6 else tuple(p + t * ((w.x * s.y - w.y * s.x) / c)))
    return out

def clip(P, a, b, c):
    """Part of a convex outline where a*x + b*y <= c."""
    out = []; n = len(P)
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]; dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 0: out.append(p)
        if (dp < 0) != (dq < 0) and abs(dp - dq) > 1e-12: t = dp / (dp - dq); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    R = [p for i, p in enumerate(out) if math.dist(p, out[i - 1]) > 2e-4]; return R if len(R) > 2 else []

def area(P): return abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) / 2

def tile(S, P, rnd, t=0.0080, ch=0.0008, deep=0.0026, tilt=0.0006, lift=0.00015, fn=None, mat=0, cell=None, soft=0.9):
    """One plate: face, chamfer, side down into the joint. fn(x, y) = height of the ground (falls to a drain)."""
    n = len(P); cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n; ax, ay, dh = rnd.gauss(0, tilt), rnd.gauss(0, tilt), rnd.uniform(-lift, lift); ou, ov = (rnd.uniform(0, 40), rnd.uniform(0, 40)) if cell is None else cell; fl = rnd.choice((-1, 1))
    z = lambda x, y, d: (fn(x, y) if fn else 0.0) + t + dh + ax * (x - cx) + ay * (y - cy) - d; q = inset(P, ch); N = (-ax, -ay, 1.0); E = []
    for i in range(n): a, b = P[i], P[(i + 1) % n]; l = max(1e-9, math.dist(a, b)); E.append(((b[1] - a[1]) / l, -(b[0] - a[0]) / l))
    UV = lambda p, e=0: (ou + fl * (p[0] - cx) + e, ov + fl * (p[1] - cy)); S.poly([(x, y, z(x, y, 0)) for x, y in q], [N] * n, [UV(p) for p in q], mat)
    for i in range(n):
        j = (i + 1) % n; e = E[i]; m = (e[0] * soft, e[1] * soft, 0.55); a, b, c, d = q[i], q[j], P[j], P[i]
        S.poly([(d[0], d[1], z(*d, ch)), (c[0], c[1], z(*c, ch)), (b[0], b[1], z(*b, 0)), (a[0], a[1], z(*a, 0))], [m, m, N, N], [UV(d), UV(c), UV(b), UV(a)], mat)
        o = (e[0], e[1], 0.08); S.poly([(d[0], d[1], z(*d, deep)), (c[0], c[1], z(*c, deep)), (c[0], c[1], z(*c, ch)), (d[0], d[1], z(*d, ch))], [o] * 4, [UV(d), UV(c), UV(c), UV(d)], mat)

def glaze(rnd, n): return min(n - 1, (0, 0, 0, 1, 1, 2)[rnd.randrange(6)])

def ground(S, W0, W1, H0, H1, holes, z, mat, step=0.6, fn=None):
    """The bed of grout behind the plates, with openings."""
    U = sorted({W0, W1, *[h[0] for h in holes], *[h[1] for h in holes], *[W0 + (W1 - W0) * i / max(1, round((W1 - W0) / step)) for i in range(1, max(1, round((W1 - W0) / step)))]}); V = sorted({H0, H1, *[h[2] for h in holes], *[h[3] for h in holes]}); U = [u for u in U if W0 - 1e-6 <= u <= W1 + 1e-6]; V = [v for v in V if H0 - 1e-6 <= v <= H1 + 1e-6]
    for a, b in zip(U, U[1:]):
        for c, d in zip(V, V[1:]):
            if any(h[0] - 1e-6 <= a and b <= h[1] + 1e-6 and h[2] - 1e-6 <= c and d <= h[3] + 1e-6 for h in holes): continue
            Q = [(a, c), (b, c), (b, d), (a, d)]; S.poly([(x, y, (fn(x, y) if fn else 0) + z) for x, y in Q], [(0, 0, 1)] * 4, Q, mat)

def wall(ctx, name, M, W, H, tw, th, mats, parent, j=0.0020, shift=0.5, t=0.0080, holes=(), seed=1, phase=0.0, z0=0.0, ch=0.0008, tilt=0.0006, lift=0.00015, gd=0.0010):
    """Tiled rectangle 0..W, z0..H. M: (u, v, out) -> local. holes (u0, u1, v0, v1) lie on joints or cut plates in straight pieces. phase: u of one joint of the first course."""
    S = Mesh(); rnd = random.Random(seed); r = 0; pu, pv = tw + j, th + j; v = z0; nm = len(mats) - 1
    while v < H - 0.004:
        a = phase + (shift * pu if r % 2 else 0); a -= math.ceil((a) / pu) * pu
        while a < W - 0.004:
            R = [(max(a + j / 2, j / 2), min(a + pu - j / 2, W), max(v + j / 2, z0), min(v + pv - j / 2, H))]
            for h in holes:
                Q = []
                for u0, u1, v0, v1 in R:
                    h0, h1, h2, h3 = h[0] - j / 2, h[1] + j / 2, h[2] - j / 2, h[3] + j / 2
                    if u1 <= h0 or u0 >= h1 or v1 <= h2 or v0 >= h3: Q.append((u0, u1, v0, v1)); continue
                    if v0 < h2: Q.append((u0, u1, v0, h2))
                    if v1 > h3: Q.append((u0, u1, h3, v1))
                    w0, w1 = max(v0, h2), min(v1, h3)
                    if u0 < h0: Q.append((u0, h0, w0, w1))
                    if u1 > h1: Q.append((h1, u1, w0, w1))
                R = Q
            for u0, u1, v0, v1 in R:
                if u1 - u0 > 0.006 and v1 - v0 > 0.006: tile(S, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], rnd, t, ch, tilt=tilt, lift=lift, mat=glaze(rnd, nm))
            a += pu
        v += pv; r += 1
    ground(S, 0.0, W, z0, H, list(holes), t - gd, nm); return S.make(name, [ctx.mat(m) for m in mats], parent, M)

def hexes(ctx, name, x0, x1, y0, y1, s, mats, parent, j=0.0024, t=0.0060, fn=None, hole=None, seed=1, z=0.0, holes=()):
    """Hexagon mosaic, s = across flats. fn: fall of the ground. hole (x0, x1, y0, y1): square drain. Corners at x, flats look along y."""
    S = Mesh(); rnd = random.Random(seed); nm = len(mats) - 1; p = s + j; R = s / math.sqrt(3); dx = p * math.sqrt(3) / 2; ox, oy = (hole[0] + hole[1]) / 2 if hole else x0, (hole[2] + hole[3]) / 2 if hole else y0
    for i in range(math.floor((x0 - ox) / dx) - 1, math.ceil((x1 - ox) / dx) + 2):
        for k in range(math.floor((y0 - oy) / p) - 1, math.ceil((y1 - oy) / p) + 2):
            cx, cy = ox + i * dx, oy + (k + 0.5 * (i % 2)) * p; P = [(cx + R * math.cos(math.radians(60 * q)), cy + R * math.sin(math.radians(60 * q))) for q in range(6)]
            for a, b, c in ((-1, 0, -x0), (1, 0, x1), (0, -1, -y0), (0, 1, y1)): P = clip(P, a, b, c) if P else P
            for h in ([hole] if hole else []) + list(holes):
                if P and max(q[0] for q in P) > h[0] and min(q[0] for q in P) < h[1] and max(q[1] for q in P) > h[2] and min(q[1] for q in P) < h[3]:
                    P = max((clip(P, *c) for c in ((1, 0, h[0] - j), (-1, 0, -h[1] - j), (0, 1, h[2] - j), (0, -1, -h[3] - j))), key=lambda q: area(q) if q else 0)
            if P and area(P) > 4e-5: tile(S, P, rnd, t, 0.0007, 0.0022, 0.0016, 0.00015, fn, glaze(rnd, nm))
    ground(S, x0, x1, y0, y1, [hole] if hole else [], t - 0.0011, nm, 0.12 if fn else 9, fn); return S.make(name, [ctx.mat(m) for m in mats], parent, Matrix.Translation((0, 0, z)))

def profile(ctx, name, a, b, w, d, mat, parent, face, side):
    """Metal edge of a tiled field: 10 mm visible face with 1.2 mm soft edges, from a to b on the wall line where the tile ends. face = direction out of the wall, side = direction away from the tile."""
    a, b, f, q = Vector(a), Vector(b), Vector(face), Vector(side); e = 0.0012; P = [(0.0, 0.0), (0.0, d - e)] + [(e - e * math.cos(t), d - e + e * math.sin(t)) for t in (0.52, 1.05, 1.571)] + [(w - e + e * math.sin(t), d - e + e * math.cos(t)) for t in (0.0, 0.52, 1.05, 1.571)] + [(w, 0.0)]
    import surfaces_common as sc
    n = (b - a).normalized(); R = [[tuple(p + q * x + f * y) for x, y in P] for p in (a, a.lerp(b, 0.5), b)]; o = sc.skin(name, R, mat, parent, cap0=True, cap1=True, flip=q.cross(f).dot(n) > 0); return o

def skirt(ctx, path, parent, h=0.140):
    """Baseboard with shoe moulding round a short wall, mitred in one piece; the wall lies to the left of the way."""
    m = ctx.mat("paint_trim_white"); hl.sweep("baseboard", path, [(0, 0), (0.0150, 0), (0.0150, h - 0.0060), (0.0146, h - 0.0034), (0.0132, h - 0.0012), (0.0110, h), (0, h)], mat=m, parent=parent)
    hl.sweep("baseboard", path, [(0.0148, 0), (0.0260, 0), (0.0260, 0.0070), (0.0253, 0.0112), (0.0233, 0.0148), (0.0203, 0.0172), (0.0165, 0.0180), (0.0148, 0.0180)], mat=m, parent=parent)
    hl.sweep("paint_line", path, [(0, h - 0.0004), (0.0016, h - 0.0004), (0.0010, h + 0.0005), (0, h + 0.0014)], mat=ctx.mat("bath_fixtures_caulk"), parent=parent)

def corner_bead(ctx, name, x, y, z0, z1, sx, sy, parent, r=0.0032):
    """Concave line of silicone in an inside corner that stands upright; the walls lie at -sx and -sy of it."""
    import surfaces_common as sc
    P = [(x + sx * p, y + sy * q) for p, q in sc.cove(r)]; n = max(2, round((z1 - z0) / 0.25)); sc.skin(name, [[(a, b, z0 + (z1 - z0) * i / n) for a, b in P] for i in range(n + 1)], ctx.mat("bath_fixtures_caulk"), parent, closed=False, flip=sx * sy < 0)
