"""Shoes and socks as people leave them. Toes to -Y. kind: sneakers (size 1 = 29.5 cm, 0.62 = child; color 0..2), boots (laced leather boots), slippers (color 0..1), socks (color 0..3, balled).
A pair is two props; seed changes how they lie: turned, apart, one tipped over (seed % 3 == 2). single=True gives one shoe."""
from small_home_common import *
from mathutils.bvhtree import BVHTree
META = {"id": "shoes", "size": [0.28, 0.34, 0.11], "room": "f1_mudhall"}
LAST = [(0.0, 0.0), (0.075, 0.012), (0.112, 0.07), (0.118, 0.18), (0.112, 0.34), (0.136, 0.52), (0.160, 0.68), (0.146, 0.82), (0.088, 0.945), (0.0, 0.998), (-0.075, 0.985), (-0.140, 0.89), (-0.168, 0.74), (-0.148, 0.58), (-0.103, 0.40), (-0.100, 0.24), (-0.108, 0.10), (-0.074, 0.014)]

class Last:
    """A foot shape: B = edge of the sole, C = collar line, S(i, s) = the upper between them (s 0..1), BVH for things that lie on it. Toe at +y while building."""
    def __init__(self, L, N=44, high=0.0, k=None):
        f = L / 0.295; q = np.array(hl.catmull([(a * L, b * L, 0) for a, b in LAST], 10, closed=True))[:, :2]; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1))]); w = np.linspace(0, d[-1], N + 1)[:-1]; qq = np.vstack([q, q[:1]]); O = np.stack([np.interp(w, d, qq[:, j]) for j in (0, 1)], 1)
        self.L, self.N, self.f, self.O, t = L, N, f, O, O[:, 1] / L; self.t = t; self.toe = int(np.argmax(t)); step = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
        self.spring = f * (0.012 * np.clip((t - 0.70) / 0.30, 0, 1) ** 2 + 0.003 * np.clip((0.12 - t) / 0.12, 0, 1) ** 2); self.sole = f * ((0.031 - 0.010 * step(0.25, 0.75)) if not high else (0.030 - 0.010 * step(0.28, 0.36)))
        c0 = np.array([0.0, 0.5 * L]); self.B = np.column_stack([c0 + (O - c0) * [0.955, 0.985], self.sole + self.spring * 0.9]); tc = np.where(t < 0.26, t, 0.26 + 0.20 * step(0.26, 0.80)) * 0.93 + 0.022; hw = 0.098 * L * np.sqrt(np.clip(1 - ((tc - 0.235) / 0.228) ** 2, 0, 1)) ** 0.9; sx = np.sign(O[:, 0]) * np.minimum(1, np.abs(O[:, 0]) / (0.035 * L))
        z = f * np.interp(tc, [0.02, 0.08, 0.22, 0.36, 0.48], [0.092, 0.086, 0.069, 0.078, 0.094]); self.C = np.column_stack([sx * hw, tc * L, z]); toe = step(0.40, 0.95); H = (self.B - self.C) * [1, 1, 0]
        self.P1 = self.B + np.column_stack([H[:, 0] * 0.03, 0 * t, f * (0.030 - 0.004 * toe)]); self.P2 = self.C + H * (0.10 + 0.42 * toe)[:, None] + np.column_stack([0 * t, 0 * t, -f * (0.018 + 0.012 * toe)])
    def S(self, i, s, off=0.0):
        """i, s arrays of the same shape -> points, moved out by `off`."""
        i, s = np.broadcast_arrays(np.asarray(i, float), np.asarray(s, float)); at = lambda A: A[np.floor(i).astype(int) % self.N] + (A[(np.floor(i).astype(int) + 1) % self.N] - A[np.floor(i).astype(int) % self.N]) * (i - np.floor(i))[..., None]
        pt = lambda s: ((1 - s) ** 3)[..., None] * at(self.B) + (3 * s * (1 - s) ** 2)[..., None] * at(self.P1) + (3 * s * s * (1 - s))[..., None] * at(self.P2) + (s ** 3)[..., None] * at(self.C)
        p = pt(s); y = p[..., 1] / self.L; top = np.clip((p[..., 2] - 0.030 * self.f) / 0.02, 0, 1); p[..., 2] -= self.f * top * (0.0013 * np.exp(-((y - 0.70 + 0.3 * p[..., 0]) / 0.014) ** 2) + 0.0010 * np.exp(-((y - 0.635 - 0.2 * p[..., 0]) / 0.012) ** 2))      # where the foot bends
        if not np.isscalar(off):
            e = 0.01; a = pt(np.clip(s + e, 0, 1)) - pt(np.clip(s - e, 0, 1)); q = i + 0.25; j = i - 0.25; i0 = i; ats = []
            for w in (q, j): fl = np.floor(w).astype(int); g = (w - fl)[..., None]; g2 = lambda A: A[fl % self.N] * (1 - g) + A[(fl + 1) % self.N] * g; ats.append(((1 - s) ** 3)[..., None] * g2(self.B) + (3 * s * (1 - s) ** 2)[..., None] * g2(self.P1) + (3 * s * s * (1 - s))[..., None] * g2(self.P2) + (s ** 3)[..., None] * g2(self.C))
            n = np.cross(ats[0] - ats[1], a); p = p + n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9) * np.asarray(off)[..., None]
        return p

def shoe(k, L=0.295, style="mesh0", trim="leather", sole="solewhite", lining="grey", lace="white", accent="navy", high=0.0, leather=None, untied=False, seed=0):
    A = Last(L, 44, high); N, f, r = A.N, A.f, random.Random(seed + 31); P = []; ix = np.arange(N)
    # sole: bottom, side with a soft belly, rim that hides the edge of the upper
    O, c0 = A.O, np.array([0.0, 0.5 * L]); ring = lambda q, z: np.column_stack([c0 + (O - c0) * q, z]); sp, h = A.spring, A.sole; zz = 0.0035 * f
    R = [ring(0.90, sp + 0.0004), ring(0.975, sp), ring(1.0, sp + zz * 0.7), ring(1.0, sp + zz * 1.5), ring(1.022 if not high else 1.02, sp + zz + (h - zz) * 0.45), ring(1.012, sp + (h + 0.0022 * f) * 0.93), ring(0.975, sp + h + 0.0030 * f), ring(0.93, sp + h + 0.0010 * f)]; o = loft("sole", R, angle=50); k.c(o, sole); cut = sp.min() + 0
    k.c(o, "solegrey" if not high else "blackmatte", faces=lambda n, c: (n[:, 2] < -0.35) | (c[:, 2] < np.interp(c[:, 1], np.sort(O[:, 1]), sp[np.argsort(O[:, 1])]) + zz * 1.2)); P.append(o)
    if high: P.append(k.c(loft("welt", [ring(1.03, sp + h - 0.002), ring(1.06, sp + h - 0.0015), ring(1.06, sp + h + 0.0025), ring(1.0, sp + h + 0.003)], angle=40), "gum"))
    # upper with its lining and the inside
    s = np.array([-0.0, 0.09, 0.19, 0.30, 0.41, 0.52, 0.63, 0.74, 0.84, 0.93, 1.0]); G = [A.S(ix, np.full(N, q)) for q in s]; top = G[-1]
    if high:                                     # shaft
        cy, zt = 0.225 * L, high
        for q in np.linspace(0.12, 1, 8): e = superellipse(0.047 * f * (0.92 + 0.12 * q), 0.060 * f * (0.96 + 0.10 * q), N, 2.2); an = np.arctan2(top[:, 1] - cy, top[:, 0]); rad = np.stack([0.046 * f * (0.92 + 0.16 * q) * np.cos(an), 0.058 * f * (0.98 + 0.10 * q) * np.sin(an) + cy - 0.006 * f * q], 1); m = min(1, q * 2.2); z = top[:, 2] + (zt + 0.010 * f * np.cos(an + math.pi / 2) - top[:, 2]) * q; p = np.column_stack([top[:, :2] * (1 - m) + rad * m, z]); p[:, :2] += 0.0016 * noise(np.column_stack([p * [30, 30, 60]]), 1, seed + 4)[:, None]; G.append(p)
        top = G[-1]
    c1 = top.mean(0) * [1, 1, 0]; inn = lambda q, dz, dy=0: np.column_stack([c1[:2] + (top[:, :2] - c1[:2]) * q + np.stack([0 * ix, dy * (top[:, 1] > c1[1])], 1), top[:, 2] + dz]); m = len(G); G += [inn(0.965, 0.0014 * f), inn(0.915, 0.0002 * f), inn(0.87, -0.010 * f)]
    fz = h.max() * 0.82; ank = A.C; lo = np.column_stack([ank[:, 0] * 1.12, np.where(ank[:, 1] > 0.30 * L, ank[:, 1] + 0.18 * L * np.clip((ank[:, 1] / L - 0.30) / 0.14, 0, 1), ank[:, 1] * 0.98 + 0.006), np.full(N, fz + 0.004 * f)])
    if high: G.append(np.column_stack([ank[:, 0] * 0.98, ank[:, 1] * 0.98 + 0.004, ank[:, 2]]))
    G.append(lo); u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(G[2], -1, 0) - G[2], axis=1))]); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(G), axis=0), axis=2).mean(1))]); U = np.append(np.arange(N), N); mat = k.m(leather) if leather else None
    body = loft("upper", G, mat, caps=False, uv=lambda i, j: (u[i], v[j]), angle=70); nf = N * (m - 1)
    if leather: sl = k.slot(body); idx = np.arange(len(body.data.polygons)); body.data.polygons.foreach_set("material_index", np.where(idx >= nf + N, sl, 0).astype(np.int32)); outer = body; _patch(k, body, idx >= nf + N, lining)
    else: k.scrap(body, style, 0.055, keep=True); _patch(k, body, np.arange(len(body.data.polygons)) >= nf + N // 2, lining)
    P.append(body); q = O[(O[:, 1] < 0.72 * L)]; bed = np_mesh("insole", [(x * 0.90, y * 0.97 + 0.004, fz + 0.0045 * f) for x, y in O], [list(range(N))], [(0, 0)] * N); k.pic(bed, "insole", "z"); P.append(bed)
    # panels sewn on
    T = A.toe; skin = trim if not leather else None
    def panel(i0, i1, lowf, topf, ni, ns, off=0.0013, look=None):
        ii = np.linspace(i0, i1, ni); x = np.linspace(0, 1, ni); g = [[None] * ni for _ in range(ns)]; SS = np.array([lowf(x) + (topf(x) - lowf(x)) * q for q in np.linspace(0, 1, ns)]); pts = A.S(np.broadcast_to(ii, SS.shape), SS, np.full(SS.shape, off * f)); o = sheet("panel", pts, mat if (leather and look is None) else None, t=0.0014 * f, angle=45, side=0)
        if not (leather and look is None):
            if look in RECT: k.scrap(o, look, 0.05, keep=True)
            else: k.c(o, look or trim)
        return o
    bow = lambda a, b, p=1.0: (lambda x: a + (b - a) * np.sin(np.pi * np.clip(x, 0, 1)) ** p); flat = lambda a: (lambda x: np.full_like(x, a))
    P.append(panel(T - 9.5, T + 9.5, flat(0.0), bow(0.13, 0.36, 0.8), 17, 4, look=skin)); P.append(panel(-5.5, 5.5, flat(0.0), bow(0.50, 0.93, 0.7), 11, 6, look=skin))
    for a in (1, -1): P.append(panel(a * 6.5, a * 13.8, lambda x: 0.10 + 0.10 * x, lambda x: 0.42 + 0.34 * x - 0.10 * np.sin(math.pi * x), 9, 3, 0.0012, accent if not leather else None)) if not leather else None
    if not leather: P.append(k.pic(k.c(hl.box("tab", (0.024 * f, 0.0022, 0.030 * f), (0, -0.0010, 0.080 * f), None, None, 0.0006, 1, rot=(-6, 0, 0)), accent), "shoelabel", "-y", faces=lambda n, c: n[:, 1] < -0.5))
    # tongue, eye stays, laces: laid on the shoe from above, or against the shaft from the front
    bvh = BVHTree.FromPolygons([tuple(p) for p in coords(body)], [tuple(p.vertices) for p in body.data.polygons if p.index < nf])
    def on(x, y, up=0.0):
        """Point on the front line: y > 0.40 L from above. For the shaft y counts on as height."""
        yb = 0.435 * L
        if not high or y > yb: h_ = bvh.ray_cast(Vector((x, y, 0.4)), Vector((0, 0, -1))); p = h_[0] or Vector((x, y, 0.09 * f)); n = h_[1] or Vector((0, 0, 1)); n = Vector((n.x * 0.6, n.y, n.z)).normalized(); return p + n * up
        z = 0.105 * f + (yb - y); h_ = bvh.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0))); p = h_[0] or Vector((x, 0.44 * L, z)); return p + Vector((0, up, 0))
    y0, y1 = 0.715 * L, (0.452 * L if not high else 0.435 * L - (high - 0.120 * f)); ys = lambda a: y0 + (y1 - y0) * a
    for a in (1, -1): g = [[on(a * f * (0.0125 + 0.017 * w + 0.004 * q), ys(q * 1.0), 0.0016 * f) for w in np.linspace(0, 1, 4)] for q in np.linspace(0.02, 1.0, 10 if not high else 15)]; g = g if a < 0 else [row[::-1] for row in g]; o = sheet("stay", g, mat if leather else None, t=0.0016 * f, angle=45); P.append(o if leather else k.scrap(o, trim, 0.05, keep=True) if trim in RECT else k.c(o, trim))
    if not high: tg = [[Vector((w * f * 0.030, y * L, z * f + 0.004 * f * (1 - w * w))) for w in np.linspace(-1, 1, 6)] for y, z in ((0.60, 0.078), (0.53, 0.090), (0.47, 0.1005), (0.42, 0.112), (0.385, 0.1235), (0.372, 0.1265))]
    else: tg = [[Vector((w * f * 0.032, 0.415 * L + 0.006 * f - 0.010 * f * w * w + 0.004 * f * q, 0.105 * f + (high + 0.016 * f - 0.105 * f) * q)) for w in np.linspace(-1, 1, 6)] for q in np.linspace(0, 1, 7)]
    o = sheet("tongue", tg if not high else [row[::-1] for row in tg], mat if leather else None, t=0.0055 * f, angle=70); P.append(o if leather else k.scrap(o, style, 0.055, keep=True)); n = 6 if not high else 8; LW, LT = 0.0068 * f, 0.0017 * f; e = lambda a, i: on(a * f * (0.0185 + 0.003 * i / n), ys(0.06 + 0.90 * i / (n - 1)), 0.0022 * f)
    lc = []
    if high: LW = LT = 0.0034
    for i in range(n - 1):
        for a in (1, -1):
            p, q = e(a, i), e(-a, i + 1); md = [p.lerp(q, w) for w in (0.25, 0.5, 0.75)]; md = [on(m_.x, ys(0.06 + 0.90 * (i + w) / (n - 1)), (0.0042 + 0.0016 * (a > 0)) * f) for m_, w in zip(md, (0.25, 0.5, 0.75))]; lc.append(ribbon("lace", [p - Vector((0, 0, 0.0016 * f)), p + Vector((0, 0, 0.0008 * f)), *md, q, q - Vector((0, 0, 0.0016 * f))], LW, LT, r=1e-9, up=(0, 1, 1) if not high else (0, 1, 0.3)))
    p0 = on(0, ys(0.99), 0.0065 * f); fl = lambda x, y, z: p0 + Vector((x * f, y * f, z * f))
    if not untied:
        lc.append(blob("knot", 0.0058 * f, p0, 8, (1.1, 0.8, 0.8)))
        for a in (1, -1): j = r.uniform(0.8, 1.15); lc.append(ribbon("loop", [fl(0, 0, 0.001), fl(a * 0.018 * j, 0.004, 0.012), fl(a * 0.040 * j, 0.010, 0.006), fl(a * 0.052 * j, 0.016, -0.010), fl(a * 0.044 * j, 0.018, -0.014), fl(a * 0.024 * j, 0.012, 0.000), fl(0, 0, 0.001)], LW, LT, r=1e-9, up=(0, 1, 0.4), steps=3)); lc.append(ribbon("end", [fl(0, 0, 0), fl(a * 0.014, 0.014, 0.004), fl(a * 0.030, 0.034, -0.012), fl(a * 0.040, 0.050 * j, -0.030)], LW, LT, r=1e-9, up=(0, 1, 1), steps=3))
    else:
        for a in (1, -1): p = e(a, n - 1); j = r.uniform(0.7, 1.2); lc.append(web("end", [p, p + Vector((a * 0.010, -0.006, 0.006)) * f, p + Vector((a * 0.030, 0.006 * j, -0.010)) * f, Vector((a * 0.060 * f, p.y + 0.02 * f * j, 0.045 * f)), Vector((a * 0.068 * f, p.y + 0.05 * f * j, 0.012 * f)), Vector((a * (0.072 + 0.02 * r.random()) * f, p.y + 0.10 * f * j, 0.0016)), Vector((a * (0.066 + 0.05 * r.random()) * f, p.y + 0.150 * f * j, 0.0014))], [(a, 0, 0.4), (a * 0.7, 0, 0.8), (a * 0.6, 0, 0.8), (a, 0, 0.35), (a * 0.5, 0, 0.8), (0, 0, 1), (0, 0, 1)], LW, LT, None, 3))
    P.append(k.c(hl.join(lc, "laces"), lace)); o = hl.join(P, "shoe"); return bake(o)

def _patch(k, o, mask, name):
    """Plain colour on the faces of a mask."""
    lv, lf, lt, n = loops(o); u0, v0, u1, v1 = RECT["c_" + name]; w = mask[lf]; co = coords(o)[lv]; q = (co[:, :2] - co[:, :2].min(0)) / max(np.ptp(co[:, :2], axis=0).max(), 1e-6) * 0.6 + 0.2; uv = uv_get(o); uv[w] = (np.array([u0, v0]) + q * [u1 - u0, v1 - v0])[w]; uv_set(o, uv)

def mirror(o): c = coords(o); set_coords(o, c * [-1, 1, 1], False); o.data.flip_normals(); return o

def one(objs):
    """single=True: the other shoe goes, or it stays in the house as a fixed one."""
    for o in objs[1:]: bpy.data.objects.remove(o, do_unlink=True)
    return objs[:1]

def place_pair(k, root, objs, mass, mat, name, W, apart=0.012, tip=None):
    """Two shoes side by side, not parallel, one a little behind."""
    r = k.r; mode = k.seed % 3
    for i, o in enumerate(objs):
        a = 1 if i else -1; tipped = tip and mode == 2 and i == 1; pose(o, (0, 0, 180)); center(o)
        if tipped: pose(o, (0, a * tip, 0)); rest(o); center(o)
        rot = a * r.uniform(-4, 11) + r.uniform(-6, 6) + (a * 24 if tipped else 0); wx = a * (W / 2 + apart * r.uniform(0.3, 2.2) + (0.035 if tipped else 0)); k.child(root, o, f"{name}_{i}", mass, mat, (wx, r.uniform(-0.032, 0.032), 0), (0, 0, rot), name)
    return root

def sneakers(ctx, k, root, size=1.0, color=None, single=False, **_):
    c = (k.seed if color is None else color) % 3; st = [dict(style="mesh0", trim="leather", accent="navy", lining="grey", lace="white"), dict(style="mesh1", trim="suede1", accent="silver", lining="charcoal", lace="lightgrey", sole="offwhite"), dict(style="mesh2", trim="leather", accent="teal", lining="charcoal", lace="white")][c]; L = 0.295 * size; un = k.seed % 4 == 1 and k.seed % 3 != 2          # not on the shoe that lies on its side: its laces would stand in the air
    a = shoe(k, L, seed=k.seed, untied=un, **st); objs = [mirror(shoe(k, L, seed=k.seed + 7, untied=un and k.r.random() < 0.5, **st)), a]
    return place_pair(k, root, one(objs) if single else objs, 0.31 * size ** 2.4, "rubber", "sneaker", 0.100 * size, tip=82)

def boots(ctx, k, root, single=False, **_):
    st = dict(leather="leather_cognac", trim="gum", sole="darkbrown", lining="tan", lace="darkbrown", high=0.205); a = shoe(k, 0.300, seed=k.seed, **st); objs = [mirror(shoe(k, 0.300, seed=k.seed + 7, **st)), a]
    for i, o in enumerate(objs): lean = k.r.uniform(-0.09, 0.09); bend(o, lambda c: c + np.column_stack([lean * np.clip(c[:, 2] - 0.09, 0, 1) ** 1.2 * 1.6, -0.10 * np.clip(c[:, 2] - 0.10, 0, 1), 0 * c[:, 2]]))
    return place_pair(k, root, one(objs) if single else objs, 0.74, "leather", "boot", 0.108, tip=84)

def slippers(ctx, k, root, color=None, single=False, **_):
    c = (k.seed if color is None else color) % 2; out = ["suede0", "suede1"][c]; objs = []; fur = k.m("liv_teddy")
    for w in (0, 1):
        A = Last(0.280, 40); O, L, N = A.O, A.L, A.N; c0 = np.array([0, L / 2]); ring = lambda q, z: np.column_stack([c0 + (O - c0) * q, np.full(N, z) + A.spring * 0.5]); P = [k.c(loft("sole", [ring(0.94, 0.0), ring(1.0, 0.0015), ring(1.01, 0.010), ring(0.99, 0.0155), ring(0.94, 0.0165)], angle=50), "gum")]
        bed = loft("bed", [ring(0.965, 0.013), ring(0.975, 0.019), ring(0.93, 0.0235), ring(0.72, 0.0215), ring(0.35, 0.0195), ring(0.02, 0.019)], fur, uv=lambda i, j: (O[i % N, 0] * [1, 1, 0.93, 0.72, 0.35, 0.02][j], O[i % N, 1] * [1, 1, 0.93, 0.72, 0.35, 0.02][j]), angle=80, caps=False); P.append(bed); g = []; gi = []
        ys = np.concatenate([np.linspace(0.455, 0.90, 9), [0.945, 0.975, 0.992]]) * L; sq = k.r.uniform(0.80, 1.0)
        for y in ys:
            i = np.argsort(np.abs(O[:, 1] - y)); hi = max(O[j, 0] for j in range(N) if abs(O[j, 1] - y) < 0.02) if y < 0.9 * L else np.interp(y, [0.88 * L, 0.945 * L, L], [0.118 * L, 0.085 * L, 0.012 * L]); lo = min(O[j, 0] for j in range(N) if abs(O[j, 1] - y) < 0.02) if y < 0.9 * L else np.interp(y, [0.88 * L, 0.945 * L, L], [-0.142 * L, -0.105 * L, -0.020 * L])
            H = np.interp(y / L, [0.45, 0.6, 0.8, 0.93, 1.0], [0.066, 0.063, 0.050, 0.036, 0.016]) * (sq if y < 0.6 * L else 1); th = np.linspace(math.pi, 0, 15); x = (hi + lo) / 2 + (hi - lo) / 2 * 1.01 * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.72; z = 0.012 + H * np.sin(th) ** 0.80 + 0.5 * np.interp(y, np.sort(O[:, 1]), A.spring[np.argsort(O[:, 1])]); g.append(np.column_stack([x, y + 0 * x, z]))
        g = np.array(g); g[:, :, 2] += 0.0016 * noise(g.reshape(-1, 3), 45, k.seed + w).reshape(g.shape[:2]) * (g[:, :, 2] > 0.02); up = sheet("upper", g[:, ::-1], t=0.0, angle=80); k.scrap(up, out, 0.09, keep=True); P.append(up); inside = sheet("inner", g * [0.955, 1, 0.955] + [0, 0, 0.0002], fur, angle=80); P.append(inside); e = g[0]; t = np.linspace(0, 1, len(e)); trim = hl.tube("trim", [tuple(p + [0, -0.003 + 0.003 * math.sin(9 * q), 0.0]) for p, q in zip(e, t)], 0.0085, mat=fur, n=9); bend(trim, lambda q: q + 0.0022 * noise(q, 190, 3)[:, None] * [0.4, 1, 1]); P.append(trim); seam = hl.tube("seam", [tuple(p + [0, 0.0, 0.0005]) for p in g[4]], 0.0008, n=4); P.append(k.c(seam, "tan" if c else "brown")); o = bake(hl.join(P, "slipper")); objs.append(o if w else mirror(o))
    return place_pair(k, root, one(objs) if single else objs, 0.14, "fabric", "slipper", 0.098, tip=None)

def socks(ctx, k, root, color=None, balled=False, single=False, **_):
    c = (k.seed if color is None else color) % 4; mat = k.m(["shm_jersey", "shm_knit_grey", "shm_knit_navy", "shm_jersey_blue"][c])
    if balled:
        o = blob("ball", 0.043, n=26, mat=mat); q = coords(o); n = q / 0.043; set_coords(o, q * (1 + 0.09 * noise(n, 1.6, k.seed) - 0.16 * creases(n, (1.0, 3.0, 1.0), k.seed + 1, 0.25))[:, None] * [1.12, 0.95, 0.80]); hl.uv_box(o); cuff = hl.sweep("cuff", [(0.030 * math.cos(a), 0.012 + 0.006 * math.sin(2 * a), 0.024 * math.sin(a)) for a in np.arange(24) / 24 * 6.283], hl.circle(0.0070, 7, 0.0125), mat=mat, closed=True, up=(0, 1, 0)); bend(cuff, lambda p: p * [1.28, 1.5, 1.22]); o = hl.join([o, cuff], "socks"); pose(o); press(o, 0.005); center(o); join_at([o], "sock_ball", root); return k.prop(root, 0.055, "fabric", "pair of socks")
    for i in range(1 if single else 2):
        r = random.Random(k.seed * 5 + i); n = 24; b = r.choice((-1, 1)); bow_ = r.uniform(0.5, 1.3); path = hl.catmull([(b * 0.052, -0.098, 0), (b * 0.020, -0.092, 0), (0, -0.060, 0), (-b * 0.004, -0.020, 0), (b * 0.010 * bow_, 0.030, 0), (b * 0.002, 0.075, 0), (b * 0.016 * bow_, 0.118, 0)], 4); K = len(path) - 1; g = []
        for j, p in enumerate(path):
            t = j / K; w = 0.040 * (0.55 + 0.45 * min(1, t * 9)) * (1 + 0.16 * math.exp(-((t - 0.36) / 0.09) ** 2)) * (1 - 0.10 * t); hz = (0.0065 + 0.0050 * math.exp(-((t - 0.36) / 0.10) ** 2) + 0.0042 * math.exp(-((t - 1.0) / 0.06) ** 2)) * min(1, 0.45 + t * 8); d = Vector(path[min(j + 1, K)]) - Vector(path[max(j - 1, 0)]); d.normalize(); s_ = Vector((d.y, -d.x, 0)); e = superellipse(w, hz, n, 2.2); rib = 1 + 0.020 * (np.arange(n) % 2) * (t > 0.80); g.append([tuple(Vector(p) + s_ * float(x * q) + Vector((0, 0, float(z * q)))) for (x, z), q in zip(e, rib)])
        g = np.array(g); a = g.reshape(-1, 3); ph = 7 * i + k.seed; lift = 0.0052 * np.maximum(0, noise(a, (16, 34, 1), ph)) + 0.0042 * creases(a, (12, 40, 1), int(ph) + 2, 0.45); up = np.clip((a[:, 2] + 0.004) / 0.008, 0.25, 1.2); a[:, 2] = a[:, 2] + lift * up; g = a.reshape(g.shape); K1 = len(g); g = np.concatenate([g, [g[-1] * 1.0 * [1, 1, 1] * 0.86 + g[-1].mean(0) * 0.14], [g[-3] * 0.80 + g[-3].mean(0) * 0.20], [g[-7] * 0.55 + g[-7].mean(0) * 0.45]]); o = loft("sock", g, mat, angle=110); pose(o); press(o, 0.0025); center(o); k.child(root, o, f"sock_{i}", 0.028, "fabric", ((i - 0.5) * 0.105 * (0 if single else 1) + r.uniform(-0.01, 0.01), r.uniform(-0.035, 0.035), 0), (0, 0, r.uniform(-50, 50) + (90 if r.random() < 0.3 else 0)), "sock")
    return root

KINDS = {f.__name__: f for f in (sneakers, boots, slippers, socks)}
def build(ctx, seed=0, kind="sneakers", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("shoes_" + kind), **p)
