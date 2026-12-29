"""The forms of the packages, part 2: everything that is folded or sealed: boxes with their inner bag, milk cartons, paper sacks, film bags, the clothes peg. numpy only, see packaged_geo_common.py."""
from packaged_forms_common import *
FILM = {"m": "packaged_filmback", "c": (0.5, 0.5)}; LINER = {"m": "packaged_liner", "r": (0.0, 0.0, 1.0, 1.0)}; WOOD = tile("packaged_wood", 0.36)

# ------------------------------------------------------------------ boxes
def walls(w, d, c, nw, nd):
    """Outline of a box with folded edges of radius c: for each of front, right, back, left the points along the wall (x, y), the outside direction and the share 0..1. Neighbours meet in the middle of the fold."""
    out = {}; hw, hd = w / 2, d / 2
    for side, (ax, ay), (ox, oy), L, n in (("front", (1, 0), (0, -1), w, nw), ("right", (0, 1), (1, 0), d, nd), ("back", (-1, 0), (0, 1), w, nw), ("left", (0, -1), (-1, 0), d, nd)):
        f = np.array([0, 0.5, 1.0]) * c; t = np.concatenate([f, np.linspace(c, L - c, n + 1)[1:-1], L - f[::-1]]); P, N = [], []
        for s in t:
            e = min(s, L - s); a = (1 - min(e / c, 1)) * PI / 4; k = -1 if s < L / 2 else 1; al = (c - c * math.sin(a) if e < c else e); al = al if s < L / 2 else L - al; off = -(c - c * math.cos(a)); P.append(((al - L / 2) * ax + ox * ((hd if ay == 0 else hw) + off), (al - L / 2) * ay + oy * ((hd if ay == 0 else hw) + off))); N.append((ox * math.cos(a) + ax * k * math.sin(a), oy * math.cos(a) + ay * k * math.sin(a)))
        out[side] = (np.array(P), np.array(N), t / L)
    return out
def strip_pos(w, d, strips):
    """Where the four walls lie in the printed strip, as shares: (start, width)."""
    if strips == 4: T = 2 * w + 2 * d; return {"left": (0, d / T), "front": (d / T, w / T), "right": ((d + w) / T, d / T), "back": ((2 * d + w) / T, w / T)}
    if strips == 3: T = w + 2 * d; return {"left": (0, d / T), "front": (d / T, w / T), "right": ((d + w) / T, d / T), "back": (d / T, w / T)}
    T = w + d; return {"front": (0, w / T), "back": (0, w / T), "right": (w / T, d / T), "left": (w / T, d / T)}
def flap(g, O, I, out, L, ang, spec, inner_, U, curl=0.0, taper=0.0, rad=0.0008, n=5, tab=None, uvl=1.0):
    """A flap that grows out of the upper edge of a wall. O, I: the edge points outside and inside, out: outside direction of the wall, ang: degrees from standing up to the outside, U(x, y, s) -> place in the outer print. tab: (width, length) of a tuck tab at its free end."""
    o, up = np.array([out[0], out[1], 0.0]), np.array([0, 0, 1.0]); a = math.radians(ang); s = [0.0] + [rad * abs(a) * k / 3 for k in (1, 2, 3)]; t = [a * k / 3 for k in range(4)]; m = (O[0] + O[-1]) / 2
    for i in range(1, n + 1): s.append(s[3] + (L - s[3]) * i / n); t.append(a + math.radians(curl) * i / n)
    c = [np.zeros(3)]
    for i in range(1, len(s)): q = (t[i] + t[i - 1]) / 2; c.append(c[-1] + (up * math.cos(q) + o * math.sin(q)) * (s[i] - s[i - 1]))
    nrm = [o * math.cos(q) - up * math.sin(q) for q in t]; k = [1 - taper * min(1, max(0, v - 0.004) / L) - (0.012 if v > 0.003 else 0) for v in s]; along = O[-1] - O[0]; al = np.linalg.norm(along); along = along / al
    A = np.array([[m + (p - m) * 1.0 - along * float((p - m) @ along) * (1 - k[i]) + c[i] for p in O] for i in range(len(s))]); th = np.linalg.norm(O[len(O) // 2] - I[len(I) // 2]); B = np.array([[A[i, j] - nrm[i] * th for j in range(len(O))] for i in range(len(s))]); B[0] = I
    UA = np.array([[U(A[0, j], v / L) for j in range(len(O))] for v in s]); UB = np.array([[(j / (len(O) - 1), min(0.999, v / L * uvl)) for j in range(len(O))] for v in s]); g.grid(A, spec, UA); g.grid(B, inner_, UB, True); e = pal("board")
    for j, f in ((0, True), (-1, False)): g.grid(np.stack([A[:, j], B[:, j]], 1), e, None, f)
    g.grid(np.array([A[-1], B[-1]]), e)
    if tab:
        W, l = tab; q = t[-1]; dr = up * math.cos(q) + o * math.sin(q); mid = A[-1, len(O) // 2]; X = np.linspace(-1, 1, 9); T = np.array([[mid + along * x * W / 2 * (1 - 0.30 * smooth((v - 0.35) / 0.65)) + dr * l * v * (1 - 0.10 * x * x * v) for x in X] for v in (0, 0.35, 0.75, 1.0)]); Q = T - nrm[-1] * th; g.grid(T, spec, np.array([[U(m, 0.97)] * 9] * 4)); g.grid(Q, inner_, np.array([[(0.40 + 0.2 * (x + 1) / 2, 0.95) for x in X]] * 4), True)
        ed = [(T[:, 0], Q[:, 0], True), (T[:, -1], Q[:, -1], False), (T[-1], Q[-1], False)]; [g.grid(np.stack([p, r], 1) if i < 2 else np.array([p, r]), e, None, f) for i, (p, r, f) in enumerate(ed)]
def box(art, w, d, h, name, mass, plain, opened=0.0, fill=None, strips=4, puff=0.0028, seed=0, top=None, board=0.00055, mat="cardboard", nx=10, nz=12, c=0.0010, tab=True):
    """Folded cardboard box: the print runs on over the folded edges, the walls belly out, the upper flap lies on the lower ones with its raw edge. opened: degrees of the big flap (0: shut). fill: 'moons', 'crackers' (inner bag and food), 'tea' (two rows of envelopes)."""
    s = Shape((w + puff, d + 2 * puff, h), mass, mat, name, "box"); g = s.geo; sp = pr(art); pos = strip_pos(w, d, strips); nf = noise(seed + 11, dim=2, lo=0.4, hi=1.2); zt = h - (board if not opened else 0); W4 = walls(w, d, c, nx, max(4, int(nx * d / w))); top = top or art + "_top"; tp = {**pr(top), "map": "flat"}
    Z = [0.0, c * 0.4, c * 1.2] + list(np.linspace(0.012, h - 0.012, nz - 1)) + ([h - c * 1.3, zt - c * 0.35, zt] if not opened else [h - 0.004, zt]); ins = lambda z: (c * 0.75 * (1 - z / (c * 1.2)) ** 2 if z < c * 1.2 else c * 0.75 * (1 - (zt - z) / (c * 1.2)) ** 2 if zt - z < c * 1.2 and not opened else 0.0)
    def rows(side, back=0.0):
        P, N, t = W4[side]; L = w if side in ("front", "back") else d; R = np.zeros((len(Z), len(t), 3)); k = 1 if L > 0.06 else 0.45
        for i, z in enumerate(Z):
            v = z / h if not opened else min(z / h, 0.60) / 1.2; e = np.sin(PI * t) ** 0.85 * max(0, math.sin(PI * v)) ** 0.85; b = puff * k * e * (1 + 0.32 * nf(np.stack([t * 1.3 + ord(side[0]), np.full(len(t), v * 1.3)], 1))); R[i, :, :2] = P + N * (b - ins(z) - back)[:, None]; R[i, :, 2] = z
        return R, t
    E = {}
    for side in ("front", "right", "back", "left"):
        R, t = rows(side); u0, uw = pos[side]; g.grid(R, sp, np.stack([np.broadcast_to(u0 + uw * t, R.shape[:2]), np.broadcast_to((np.array(Z) / h)[:, None], R.shape[:2])], 2)); E[side] = [R[-1], None]
        if opened: B, _ = rows(side, board); B[0] = R[0]; g.grid(B, pal("boardin"), None, True); E[side][1] = B[-1]
        ring = R[0] if side == "front" else np.concatenate([ring, R[0][1:]])
    cap(g, ring[:-1], pal("board"), False); hw, hd = w / 2, d / 2; UT = lambda p, s_: (p[0] / w + 0.5, 1 - s_)
    if not opened:
        rt = np.concatenate([E["front"][0], E["right"][0][1:], E["back"][0][1:], E["left"][0][1:-1]]); cap(g, rt, pal("boardin"), True); i = 0.0007; yb = E["back"][0][:, 1].max(); q = [(-hw + i, -hd + 0.0008), (hw - i, -hd + 0.0008), (hw - i, yb), (-hw + i, yb)]
        X = np.linspace(q[0][0], q[1][0], 9); Y = np.linspace(q[0][1], q[2][1], 5); bz = noise(seed + 19, dim=2, lo=0.4, hi=1.0); TT = np.array([[(x, y, h + 0.0005 * (0.5 + 0.5 * float(bz(np.array([x * 9, y * 9])))) * math.sin(PI * (x / w + 0.5)) * (0.6 if y < hd * 0.9 else 0)) for x in X] for y in Y]); g.grid(TT, tp, np.array([[(x / w + 0.5, y / d + 0.5) for x in X] for y in Y])); B = TT.copy(); B[..., 2] = zt; e = pal("board"); g.grid(np.array([B[0], TT[0]]), e); g.grid(np.array([B[:, -1], TT[:, -1]]), e); g.grid(np.array([B[::-1, 0], TT[::-1, 0]]), e); g.grid(np.array([B[-1][::-1], TT[-1][::-1]]), tp, np.array([[(x / w + 0.5, 0.999) for x in X[::-1]]] * 2))
    else:
        fi = {**pr("flap_in"), "map": "flat"}; pl = pal(plain); flap(g, E["back"][0], E["back"][1], (0, 1), d * 0.97, opened - 90 + 8, tp, fi, UT, curl=9, taper=0.02, tab=(0.045, 0.013) if tab and w > 0.12 else None); flap(g, E["front"][0], E["front"][1], (0, -1), d * 0.62 if strips != 3 else d * 0.90, min(158, opened + 14), pl, sub(fi, 0, 0.05, 1, 0.9), UT, curl=-12, taper=0.03)
        for side, o, a in (("right", (1, 0), 38), ("left", (-1, 0), 24)): flap(g, E[side][0], E[side][1], o, min(d * 0.95, w * 0.30), a + 12, pl, sub(fi, 0.02, 0.02, 0.3, 0.6), UT, curl=14, taper=0.16)
        s.size = (w * 1.3, d * 2.4, h + d * 0.9)
    if fill in ("moons", "crackers"): zf = h * 0.62; liner_bag(g, w - 0.006, d - 0.006, h * 0.50, h + 0.030, seed); heap(g, fill, w - 0.012, d - 0.012, zf, seed)
    if fill == "tea": envelopes(g, w, d, seed)
    if opened: s.hs["collider"] = "compound"; s.cols += [((w + puff, d + 2 * puff, h), (0, 0, h / 2))] + ([((w * 0.72, d * 0.30, 0.024), (0, 0, h + 0.012))] if fill in ("moons", "crackers") else [])          # the flaps give way, the box does not
    return s
def heap(g, kind, w, d, z, seed=0):
    """The food as it lies in the bag: a base with pieces on it."""
    r = np.random.default_rng(seed + 83); f = noise(seed + 84, dim=2, lo=0.6, hi=1.6); X, Y = np.linspace(-w / 2, w / 2, 10), np.linspace(-d / 2, d / 2, 6); c = pal("cerealbase" if kind == "moons" else "crackerbase"); g.grid(np.array([[(x, y, z - 0.004 + 0.005 * float(f(np.array([x * 25, y * 25])))) for x in X] for y in Y]), c)
    for i in range(44 if kind == "moons" else 16):
        x, y = r.uniform(-w / 2 + 0.010, w / 2 - 0.010), r.uniform(-d / 2 + 0.008, d / 2 - 0.008); q = Geo()
        if kind == "moons": a = np.linspace(-0.8 * PI / 2 * 1.15, 0.8 * PI / 2 * 1.15, 7); k = r.uniform(0.0050, 0.0066); tube(q, np.stack([k * np.cos(a), k * np.sin(a), 0.0006 * np.sin(a * 3 + i)], 1), 0.0030 * np.cos(a * 0.72) ** 0.7 + 0.0006, pal(["cerealbase", "honeycap", "chip"][i % 3]), 7); t = r.uniform(-32, 32, 2)
        else: k = 0.0235; loft(q, [rrect(2 * k * e, 2 * k * e, 0.005, zz, 3) for e, zz in ((0.96, -0.0022), (1.0, -0.0010), (1.0, 0.0010), (0.95, 0.0024))], pal("crackerbase"), cap0=pal("crackerbase"), cap1=pal("chip")); t = r.uniform(-28, 28, 2)
        x = max(-w / 2 + 0.024, min(w / 2 - 0.024, x)) if kind == "crackers" else x; y *= 0.45 if kind == "crackers" else 1; q.move(lambda P: turn(P, t[0], t[1], r.uniform(0, 360), (x, y, z + r.uniform(0.0005, 0.0065) + 0.004 * float(f(np.array([x * 25, y * 25])))))); g.join(q)
def liner_bag(g, w, d, z0, z1, seed=0):
    """The inner bag: thin film with a crimped seam on top, torn open over its right half; what is inside shows through (that is in the print of packaged_liner, with its folds in the normal map)."""
    n, m = 84, 22; f = noise(seed + 31, 12, 1.0, 3.0, 2); rf = ridge(f); a = np.linspace(0, 2 * PI, n + 1) - PI / 2; V = np.concatenate([np.linspace(0, 0.8, m - 5), [0.84, 0.88, 0.92, 0.96, 0.985, 1.0]]); ca, sa = np.cos(a), np.sin(a); R = np.zeros((len(V), n + 1, 3)); U = np.zeros((len(V), n + 1, 2)); jag = noise(seed + 37, 12, 3.0, 12.0, 1)
    for i, v in enumerate(V):
        k = float(smooth((v - 0.42) / 0.50)); e = 6.0 - 3.6 * k; r = (np.abs(ca) ** e + np.abs(sa) ** e) ** (-1 / e); X = r * ca * w / 2 * (1 - 0.02 * k); u = X / w + 0.5; op = 0.0005 + 0.0150 * smooth((u - 0.34) / 0.28) * smooth((1.0 - u) / 0.22); D_ = d / 2 * (1 - k) + op * k; Y = np.sign(sa) * np.minimum(np.abs(r * sa), 1) * D_
        t = np.stack([a * 1.6 / PI + 0.1 * v, np.full(n + 1, v * 1.1)], 1); q = (0.0016 + 0.0030 * k * (1 - smooth((v - 0.86) / 0.06))) * rf(t) * (0.35 + 0.65 * min(1, v * 3)) * (v < 0.97) + 0.0040 * k * f(np.stack([X * 11, 0 * X + 2.0], 1)); R[i] = np.stack([X * (1 + 0.004 * np.sign(sa) * k), Y + q * np.where(k > 0.5, 1, np.sign(sa)), z0 + (z1 - z0) * v - 0.0050 * k * (1 - np.abs(2 * u - 1) ** 3) * 0.0 + 0.0040 * k * f(np.stack([X * 7, 0 * X + 0.4], 1))], 1); U[i] = np.stack([(a + PI / 2) / (2 * PI), np.full(n + 1, v)], 1)
    j = R[-1]; u = j[:, 0] / w + 0.5; j[:, 2] -= smooth((u - 0.36) / 0.05) * (0.0070 + 0.0022 * jag(j[:, :1] / 0.02)) * (np.where(sa > 0, 1, 0.45)); R[:, -1] = R[:, 0]; g.grid(R, LINER, U); g.grid(R - np.stack([0 * R[..., 0], np.sign(R[..., 1]) * 0.00006, 0 * R[..., 0]], 2), LINER, U, True)
def envelopes(g, w, d, seed=0):
    """Two rows of paper envelopes with tea, some taken out, the others lean."""
    r = np.random.default_rng(seed + 47); T_ = pr("teabags"); e = pal("teabag"); N = 12; pitch = (d - 0.008) / N; ew, eh = w / 2 - 0.0045, 0.0600
    for row in (0, 1):
        gone = set(r.choice(np.arange(1, 6), 2 if row else 1, False).tolist()); lean = 0.0
        for i in range(N):
            if i in gone: lean = 14.0; continue
            lean = max(3.0, lean - 3.5); y = -d / 2 + 0.0045 + pitch * (i + 0.5) + 0.004 * 0; X = np.linspace(-1, 1, 5); Z = np.array([0, 0.18, 0.5, 0.82, 1.0]); th = 0.0018; q = Geo(); b = np.array([[(1 - x ** 4) * (1 - (2 * z - 1) ** 4) for x in X] for z in Z]); F = np.array([[(x * ew / 2, -0.0004 - th * b[k, j], z * eh) for j, x in enumerate(X)] for k, z in enumerate(Z)]); B = F * (1, -1, 1); U = np.array([[(x / 2 + 0.5, z) for x in X] for z in Z]); g_ = sub(T_, 0.5 * ((i + row) % 2), 0, 0.5, 1); q.grid(F, g_, U); q.grid(B, e, None, True); q.grid(np.array([F[-1], B[-1]]), e); [q.grid(np.stack([F[:, k], B[:, k]], 1), e, None, k == 0) for k in (0, -1)]
            jx, jz, ja = r.uniform(-0.0008, 0.0008), r.uniform(0, 0.0014), r.uniform(-1.2, 1.2); q.move(lambda P: turn(P, rx=lean, ry=ja, at=((-1 if row == 0 else 1) * (w / 4 - 0.0004) + jx, y - 0.003, 0.0012 + jz + 0.0008))); q.move(lambda P: np.stack([P[:, 0], np.clip(P[:, 1], -d / 2 + 0.0012, d / 2 - 0.0012), P[:, 2]], 1)); g.join(q)

# ------------------------------------------------------------------ cartons
def gable(art, a, h, gb, fin, name, mass, cap_c, liquid, level, litres, seed=0, flange="caps"):
    """Milk carton: square body that belly out a little, roof at 47 degrees with the side triangles folded in, the pressed fin 18 mm high and 1.2 mm thick, a screw cap 33 mm wide on its flange. a: side, h: height of the body."""
    H = h + gb + fin; s = Shape((a + 0.004, a + 0.004, H), mass, "cardboard", name, "box"); g = s.geo; sp = pr(art); TH = mm(art)[1] / 1000; hw = a / 2; c = 0.0012; nf = noise(seed + 3, dim=2, lo=0.4, hi=1.1); vb = h / TH; vt = 1 - fin / TH; vs = lambda t: vb + (vt - vb) * t; Z = [0, c * 0.4, c * 1.2, *np.linspace(0.012, h - 0.010, 9), h - 0.0012, h]
    pan = {"front": (0.0, 0.5), "right": (0.5, 0.5), "back": (0.0, 0.5), "left": (0.5, 0.5)}; W4 = walls(a, a, c, 9, 9); eps = 0.0008; ring = None; TOP = {}
    for side in ("front", "right", "back", "left"):
        P, N, t = W4[side]; u0, uw = pan[side]; R = np.zeros((len(Z), len(t), 3))
        for i, z in enumerate(Z): v = z / h; b = 0.0026 * np.sin(PI * t) ** 0.9 * math.sin(PI * min(1, 0.04 + 0.92 * v)) * (1 + 0.30 * nf(np.stack([t + ord(side[0]), np.full(len(t), v)], 1))) * (z < h - 0.0005) - (c * 0.7 * (1 - z / (c * 1.2)) ** 2 if z < c * 1.2 else 0); R[i, :, :2] = P + N * b[:, None]; R[i, :, 2] = z
        g.grid(R, sp, np.stack([np.broadcast_to(u0 + eps + (uw - 2 * eps) * t, R.shape[:2]), np.broadcast_to((np.array(Z) / TH)[:, None], R.shape[:2])], 2)); TOP[side] = R[-1]; ring = R[0] if ring is None else np.concatenate([ring, R[0][1:]])
    cap(g, ring[:-1], pal("white"), False); t = 0.0006; zr = h + gb; k = hw * 0.80; e = pal("board"); wz = lambda q: 0.0007 * math.sin(q * 95)
    for sy, side in ((-1, "front"), (1, "back")):          # slope and fin; the crease between them stands out
        E0 = TOP[side]; xs = E0[:, 0]; T5 = (0, 0.03, 0.30, 0.6, 0.9, 1.0); P = np.array([[(x, (E0[j, 1]) * (1 - w_) + sy * t * w_, h + gb * w_ + 0.0013 * math.sin(PI * w_) * (1 - (x / hw) ** 6)) for j, x in enumerate(xs)] for w_ in T5]); U = np.array([[(0.5 * (j / (len(xs) - 1)), vs(w_)) for j in range(len(xs))] for w_ in T5]); u = np.interp(np.arange(len(xs)), np.arange(len(xs)), W4[side][2]); U[..., 0] = 0.5 * u; g.grid(P, sp, U)
        zz = (zr, zr + 0.0012, zr + 0.0045, H - 0.0045, H); g.grid(np.array([[(x, sy * (t + (0.0004 if 0 < i < 4 else 0)) + wz(x) * (i / 4), z) for x in xs] for i, z in enumerate(zz)]), sp, np.array([[(0.5 * q, 1 - (H - z) / TH) for q in u] for z in zz]))
    for sx in (-1, 1):          # the side panels are folded in under the slopes
        side = "right" if sx > 0 else "left"; E0 = TOP[side] if sx > 0 else TOP[side]; n = len(E0); T_ = W4[side][2]; tip = np.array([sx * (hw - k), 0, h + gb * 0.60]); U0 = lambda q: 0.5 + 0.5 * q
        P = np.array([E0 + (tip - E0) * (w_) for w_ in (0, 0.33, 0.66, 1.0)]); g.grid(P[:3], sp, np.array([[(0.5 + 0.5 * (q * (1 - w_) + 0.5 * w_), vs(0.8 * w_)) for q in T_] for w_ in (0, 0.33, 0.66)])); [g.face([P[2][i], P[2][i + 1], tip], [g.tx(sp, (0.75, vs(0.55)))] * 2 + [g.tx(sp, (0.75, vs(0.8)))], sp["m"]) for i in range(n - 1)]
        for end, sy in ((0, -1 if sx > 0 else 1), (-1, 1 if sx > 0 else -1)):          # gussets between slope and tucked triangle
            A = E0[end]; D1 = np.array([sx * hw * 0.998, sy * t, zr]); tri = [A, tip, D1] if (sx > 0) == (sy < 0) else [A, D1, tip]; g.face(tri, [g.tx(sp, q) for q in ((0.52, vs(0.02)), (0.75, vs(0.8)), (0.60, vs(1)))], sp["m"])
        q = [(sx * hw, -t, zr), (sx * hw, t, zr), (sx * hw, t + wz(sx * hw), H), (sx * hw, -t + wz(sx * hw), H)]; q = q if sx > 0 else q[::-1]; g.face(q, [e["c"]] * 4, e["m"])
    xs = np.linspace(-hw, hw, 13); g.grid(np.array([[(x, -t + wz(x), H) for x in xs], [(x, t + wz(x), H) for x in xs]]), e); ang = math.degrees(math.atan2(gb, hw)); at = np.array([0, -hw * 0.54, h + gb * 0.46 + 0.0012]); r = 0.0165 if a > 0.08 else 0.0140; fr = r + 0.0036; f = Geo(); w_ = soft(flange); lathe(f, [(0, -0.0012), (fr, -0.0012), (fr, 0.0006), (fr - 0.0006, 0.0011), (r + 0.0008, 0.0013), (r - 0.0012, 0.0013), (r - 0.0012, 0.0055), (0, 0.0055)], w_, 56); f.move(lambda P: turn(P, rx=ang, at=at)); g.join(f)
    cg = s.part("cap", tuple(at), {"part": "cap"}); q = screw_cap(r, 0.0150, soft(cap_c), 2 * int(2 * PI * r / 0.0011 / 2 + 1)); q.move(lambda P: turn(P + (0, 0, 0.0016), rx=ang)); cg.join(q); d = turn([(0, 0, 0.014)], rx=ang)[0]; s.fx.append(("spout", {"part": "spout"}, tuple(at + d + (0, -r * 0.8, 0)))); s.hs.update({"behavior": "pour", "container": {"capacity": litres, "inner": [round(hw * 1.08, 4), round(hw * 1.08, 4), round(h - 0.002, 4)], "base": 0.0015, "content": liquid, "level": level}}); return s
def brick(art, w, d, h, name, mass, cap_c="red", liquid="soup"):
    """Aseptic carton: brick with a seam across the top, folded ears on the sides and a screw cap on its flange."""
    s = Shape((w + 0.004, d + 0.004, h), mass, "cardboard", name, "box"); g = s.geo; sp = pr(art); c = 0.0016; ht = h - 0.0130; fw = w / (w + d); pan = {"front": (0, fw), "right": (fw, 1 - fw), "back": (0, fw), "left": (fw, 1 - fw)}; W4 = walls(w, d, c, 9, 7); Z = [0, c * 0.4, c * 1.2, *np.linspace(0.012, ht - 0.012, 8), ht - c * 1.2, ht - c * 0.4, ht]; nf = noise(5, dim=2, lo=0.5, hi=1.2); eps = 0.0012; ring = top = None
    for side in ("front", "right", "back", "left"):
        P, N, t = W4[side]; u0, uw = pan[side]; R = np.zeros((len(Z), len(t), 3))
        for i, z in enumerate(Z): q = min(z, ht - z); b = 0.0024 * np.sin(PI * t) * max(0.0, math.sin(PI * z / ht)) ** 0.8 * (1 + 0.25 * nf(np.stack([t * 2 + ord(side[0]), np.full(len(t), z * 8)], 1))) - (c * 0.8 * (1 - q / (c * 1.2)) ** 2 if q < c * 1.2 else 0); R[i, :, :2] = P + N * b[:, None]; R[i, :, 2] = z
        g.grid(R, sp, np.stack([np.broadcast_to(u0 + eps + (uw - 2 * eps) * t, R.shape[:2]), np.broadcast_to((np.array(Z) / ht)[:, None], R.shape[:2])], 2)); ring = R[0] if ring is None else np.concatenate([ring, R[0][1:]]); top = R[-1] if top is None else np.concatenate([top, R[-1][1:]])
    k = pal("teal", "packaged_lacquer"); cap(g, ring[:-1], pal("white"), False); cap(g, top[:-1], k, True); hw, hd = w / 2, d / 2; q = Geo(); plate(q, [(-hw + 0.001, -0.0010), (hw - 0.001, -0.0010), (hw - 0.001, 0.0080), (-hw + 0.001, 0.0080)], None, ht, ht + 0.0009, k); g.join(q)
    for sx in (-1, 1): e = Geo(); plate(e, [(-hd * 0.92, ht - 0.0010), (0, ht - hd * 0.92), (hd * 0.92, ht - 0.0010)] if sx < 0 else [(-hd * 0.92, ht - 0.0010), (0, ht - hd * 0.92), (hd * 0.92, ht - 0.0010)], None, 0, 0.0008, sub(sp, fw + 0.01, 0.90, 0.02, 0.05)); e.move(lambda P: np.stack([sx * (hw + 0.0001 + P[:, 2]), sx * P[:, 0], P[:, 1]], 1)); g.join(e)
    y0 = -hd * 0.44; q = Geo(); lathe(q, [(0, 0), (0.0165, 0), (0.0165, 0.0010), (0.0158, 0.0015), (0.0128, 0.0017), (0, 0.0017)], soft(cap_c), 48, at=(0, y0, ht)); g.join(q); q = s.part("cap", (0, y0, ht + 0.0015), {"part": "cap"}); q.join(screw_cap(0.0132, 0.0115, soft(cap_c), 76)); s.size = (w + 0.004, d + 0.004, ht + 0.0130); s.hs.update({"behavior": "pour", "container": {"capacity": 0.946, "inner": [round(hd, 4), round(hd, 4), round(ht, 4)], "base": 0.001, "content": liquid, "level": 0.96}}); s.fx.append(("spout", {"part": "spout"}, (0, y0 - 0.0125, ht + 0.0115))); return s

# ------------------------------------------------------------------ peg, film bags
def clip_peg(gap_=0.0, at=(0, 0, 0), rx=0.0, rz=0.0):
    """Wooden clothes peg, 72 mm, jaws down: two halves with a round notch in the jaw, a groove for the wire, tapered grips, and a steel spring of 1.5 mm wire. gap_: what is between the jaws."""
    q = Geo(); zc = 0.0300; hx = 0.0050; b = 0.0005; op = math.degrees(math.asin(min(0.9, (gap_ / 2) / (zc - 0.004)))); notch = lambda y0, z0, r, a0, a1, n: [(y0 + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), z0 + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    out = [(0.0001, 0.0010)] + [(0.0001, 0.0080)] + notch(-0.0010, 0.0118, 0.0034, -62, 62, 5) + [(0.0002, 0.0158), (0.0003, zc - 0.0036)] + notch(0.0001, zc, 0.0036, -80, 80, 6) + [(0.0008, zc + 0.0040), (0.0052, 0.0705), (0.0056, 0.0718), (0.0078, 0.0720), (0.0084, 0.0712), (0.0080, 0.0500), (0.0078, 0.0225), (0.0074, 0.0215), (0.0064, 0.0208), (0.0064, 0.0192), (0.0074, 0.0185), (0.0076, 0.0175), (0.0072, 0.0090), (0.0054, 0.0020), (0.0044, 0.0004), (0.0010, 0.0001)]
    O = np.array(out); m = len(O); a2 = np.roll(O, -1, 0) - np.roll(O, 1, 0); nn = np.stack([-a2[:, 1], a2[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; ar = 0.5 * float(np.sum(O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1])); nn = nn if ar > 0 else -nn          # inwards
    for sy in (-1, 1):
        def ring(x, i): p = O + nn * i; P = np.stack([np.full(m, x), p[:, 0], p[:, 1] - zc], 1); P = turn(P, rx=op) if sy > 0 else turn(P, rx=op) * (1, -1, 1); return P + (0, 0, zc)
        R = [ring(-hx, b), ring(-hx + b, 0), ring(hx - b, 0), ring(hx, b)]; h = Geo(); fl = (ar > 0) == (sy > 0); R = R if fl else [r[::-1] for r in R]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]); RR = np.array([np.concatenate([r, r[:1]]) for r in R]); U = np.stack([RR[..., 2] * 1.0, RR[..., 0] + RR[..., 1] * 0.5 + 0.02 * sy], 2); h.grid(RR, WOOD, U)
        for r, up in ((R[0], False), (R[-1], True)):          # the flat sides: strips between the inner and the outer line of the profile, no fan (the outline is not convex)
            P = r if fl else r[::-1]; inn = [i for i in range(m) if i <= 19]; ou = [i for i in range(m - 1, 19, -1)]; zi = np.unique(np.round(np.concatenate([O[inn, 1], O[ou, 1]]), 5)); Yi = np.interp(zi, O[inn, 1], np.arange(len(inn))); Yo = np.interp(zi, O[ou, 1], np.arange(len(ou))); pk = lambda I, f: P[I[int(f)]] + (P[I[min(int(f) + 1, len(I) - 1)]] - P[I[int(f)]]) * (f - int(f)); S = np.array([[pk(inn, a), pk(ou, b_)] for a, b_ in zip(Yi, Yo)]); fl2 = (sy > 0) != up; h.grid(S, WOOD, np.stack([S[..., 2], S[..., 1] + 0.03], 2), fl2)
        q.join(h)
    n = 34; t = np.linspace(-PI * 0.5, 3.0 * 2 * PI + PI * 0.5, n); rc = 0.0027; g2 = gap_ / 2 * 0.35; K = [(0.0034, 0.0072 + g2, 0.0200), (-0.0042, 0.0072 + g2, 0.0200), (-0.0054, 0.0062 + g2, 0.0206), (-0.0055, 0.0045, 0.0250)] + [(-0.0050 + 0.0100 * i / (n - 1), rc * math.cos(a), zc + rc * math.sin(a)) for i, a in enumerate(t)] + [(0.0055, -0.0045, 0.0250), (0.0054, -0.0062 - g2, 0.0206), (0.0042, -0.0072 - g2, 0.0200), (-0.0034, -0.0072 - g2, 0.0200)]
    tube(q, K, 0.00075, STEEL, 6); q.move(lambda P: turn(P, rx=rx, rz=rz, at=at)); return q
def crease_set(W, H, fin, n, seed, dmax):
    """Folds that run from both seals into the bag: (x, z, direction, length, width, depth, side)."""
    r = np.random.default_rng(seed + 501); out = []
    for top in (0, 1):
        for side in (-1, 1):
            for i in range(n): x = (-0.47 + 0.94 * (i + r.uniform(0.15, 0.85)) / n) * W; ln = r.uniform(0.022, 0.050) + 0.040 * (abs(x) / (W / 2)) ** 3; th = -x / (W / 2) * r.uniform(0.35, 0.95) + r.normal(0, 0.10); out.append((x, (H - fin) if top else fin, math.sin(th), (-1 if top else 1) * math.cos(th), ln, r.uniform(0.0026, 0.0050), r.uniform(0.35, 1.0) * dmax * r.choice([1, 1, -0.6]), side))
    return np.array(out)
def pillow(art, back, W, H, T, name, mass, seed=0, opened=False, mat="plastic", nu=44, nv=48, fin=0.0125, folds=10, depth=0.0026, lean=5.0, roll=None, coarse=1.0):
    """Film bag from a vertical bagging machine: a tube of film, sealed flat at both ends. Every cross section keeps its circumference, so the bag gets narrower where it is thick. Folds run in from the seals, the upper seal has a cut zigzag edge, the lower one is folded under and the belly has settled on the shelf; a seam runs down the back.
    roll: height at which an opened bag is rolled down (fold_top)."""
    s = Shape((W * 0.94, T, H), mass, mat, name, "hull"); g = s.geo; r_ = np.random.default_rng(seed + 9); f = noise(seed + 17, 14, 0.7, 1.7, 3); rf = ridge(f); wv = noise(seed + 23, 8, 0.6, 1.8, 1); F_, B_ = {**pr(art), "map": "flat"}, {**pr(back), "map": "flat"}; C = crease_set(W, H, fin, folds, seed, depth)
    q = np.linspace(0, 1, nv - 3); body = fin + (H - 2 * fin) * (0.5 - 0.5 * np.sign(1 - 2 * q) * np.abs(1 - 2 * q) ** 0.72); Z = np.concatenate([[0, fin * 0.5], body, [H - fin * 0.5, H - 0.0018]])
    if roll: Z = np.concatenate([[0, fin * 0.5], np.linspace(0, 1, nv - 22) ** 0.9 * (roll - 0.012 - fin) + fin, np.linspace(roll - 0.010, H - 0.030, 24)])
    hw = np.linspace(0, W / 2, 400); B_tab = np.linspace(0.0, T * 0.62, 220); per = lambda a, b: PI * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b))); A_tab = np.array([W / 2 if b < 0.0004 else float(np.interp(2 * W, per(hw, b), hw)) for b in B_tab]); us = np.linspace(-1, 1, nu + 1); us = np.sign(us) * np.abs(us) ** 0.94; lay = {}
    for side in (-1, 1):
        P = np.zeros((len(Z), nu + 1, 3))
        for i, z in enumerate(Z):
            e = min(z, H - z) - fin; v = (z - fin) / (H - 2 * fin); k = 0.0 if e <= 1e-6 else (1 - abs(2 * v - 1) ** 2.4) ** 0.62 * (1.06 - 0.12 * v)
            if roll: k = 0.0 if e <= 1e-6 and v < 0.5 else (1 - max(0, 1 - 2 * v) ** 2.4) ** 0.62 * (1 - 0.985 * float(smooth((z - roll + 0.125) / 0.115)))
            b = max(0.00012, T / 2 * k); a = float(np.interp(b, B_tab, A_tab)); th = PI / 2 * us; x = a * np.sign(us) * np.abs(np.sin(th)) ** 0.94; y = side * b * np.abs(np.cos(th)) ** 0.85; y[0] = y[-1] = 0; ed = 1 - np.abs(us) ** 7; d = np.zeros(nu + 1)
            if e > 1e-6:
                on = min(1, k * 2.2); d += side * on * (0.0017 * rf(np.stack([x / 0.085, np.full(nu + 1, side * 3.0), np.full(nu + 1, z / 0.105)], 1)) + 0.0006 * f(np.stack([x / 0.035, np.full(nu + 1, side * 5.0), np.full(nu + 1, z / 0.045)], 1)))
                for cx, cz, dx, dz, ln, wd, dp, sd in C:
                    if sd != side or (roll and cz > H / 2): continue
                    u = (x - cx) * dx + (z - cz) * dz; t = np.abs((x - cx) * dz - (z - cz) * dx); w_ = wd * (0.75 + 1.1 * np.clip(u / ln, 0, 1)); d -= side * dp * np.exp(-(t / w_) ** 2) * (1 - smooth((u - ln * 0.35) / (ln * 0.65))) * smooth(u / 0.004 + 0.3) * (u > -0.004) - side * 0.45 * dp * np.exp(-((t - 2.1 * w_) / w_) ** 2) * (1 - smooth((u - ln * 0.3) / (ln * 0.7))) * (u > 0)
            y = y + d * ed; y += (0.0022 * wv(np.stack([x / 0.10], 1)) * float(smooth((z - H + fin + 0.03) / 0.03)) if not roll else 0.0012 * wv(np.stack([x / 0.07], 1)) * float(smooth((z - roll + 0.05) / 0.05))); P[i] = np.stack([x, y, np.full(nu + 1, z)], 1)
        lay[side] = P
    mid = (lay[-1][:, [0, -1]] + lay[1][:, [0, -1]]) / 2
    for side in (-1, 1): lay[side][:, [0, -1]] = mid
    UV = lambda side, P, Zv: np.stack([0.5 + 0.5 * np.broadcast_to(us if side < 0 else -us, P.shape[:2]), np.broadcast_to((Zv / H)[:, None], P.shape[:2])], 2)
    for side, S_ in ((-1, F_), (1, B_)): P = lay[side]; U = UV(side, P, Z); g.grid(P if side < 0 else P[:, ::-1], S_, U if side < 0 else U[:, ::-1])
    if not roll:          # zigzag cut, teeth of 2 mm
        for side, S_ in ((-1, F_), (1, B_)):
            R = lay[side][-1]; n = int(W / 0.0021); x = np.linspace(R[0, 0], R[-1, 0], 2 * n + 1); y = np.interp(x, R[:, 0], R[:, 1])
            for i in range(n): p = [(x[2 * i], y[2 * i], Z[-1]), (x[2 * i + 2], y[2 * i + 2], Z[-1]), (x[2 * i + 1], y[2 * i + 1], H)]; uv = [g.tx(S_, (0.5 + (q_[0] / W) * (1 if side < 0 else -1), 0.999)) for q_ in p]; g.face(p if side < 0 else p[::-1], uv if side < 0 else uv[::-1], S_["m"])
    P = lay[1]; X = np.linspace(-0.0060, 0.0060, 3); I = range(1, len(Z)); S = np.array([[(x, float(np.interp(x, P[i][:, 0], P[i][:, 1])) + (0.00035 if x < 0.005 else 0.0009), Z[i]) for x in X[::-1]] for i in I]); g.grid(S, B_, np.array([[(0.5 - x / W, Z[i] / H) for x in X[::-1]] for i in I])); g.grid(np.stack([S[:, 0] * (1, 1, 1), S[:, 0] - (0, 0.0006, 0)], 1), FILM, None, True)
    if roll: fold_top(s, roll, 0.0056, 1.25)
    z1 = 0.0170; sl = 0.0045; base = sl * math.log(1 + math.exp(-z1 / sl))
    def settle(p):
        p = p.copy(); z = p[:, 2]; ze = z - fin; up = ze >= 0; q = np.where(up, sl * np.logaddexp(0, (ze - z1) / sl) - base, 0); under = np.where(up, 0, -ze); y = p[:, 1] * np.where(up, 1, 0.3); p[:, 1] = y + under * 0.97 + math.tan(math.radians(lean)) * np.maximum(q - 0.010, 0) * (0.55 + 0.45 * np.clip(q / H, 0, 1)); p[:, 2] = q - np.where(up, 0, 0.0005 + 0.0004 * (p[:, 1] < y + under * 0.97 - 1) + 0.0003 * np.where(y > 0, 0, 1)); return p
    g.move(settle); z0 = min(p[2] for p in g.P); g.move(lambda p: p - (0, 0, z0)); A = np.array(g.P); s.size = tuple(float(v) for v in (2 * np.abs(A[:, 0]).max(), A[:, 1].max() - A[:, 1].min(), A[:, 2].max())); s.top = lambda z: sl * float(np.logaddexp(0, (z - fin - z1) / sl)) - base - z0; s.lean = lean; return s
def fold_top(s, at, r=0.007, turns=1.6, tilt=8.0):
    """Rolls everything above the height `at` to the front: an opened bag that somebody closed."""
    def f(P):
        P = P.copy(); z = P[:, 2]; m = z > at; e = z[m] - at; y = P[m, 1] * np.exp(-e / 0.03); a = np.minimum(e / r, turns * 2 * PI); rr = r * (1 + 0.16 * a / (2 * PI)) + y; P[m, 1] = -r + rr * np.cos(a); P[m, 2] = at + rr * np.sin(a); return P
    s.geo.move(f); return s
def pinch(g, x0, y0, z0, k, reach=0.030, h=0.014):
    """Something clamps the rolled film at x0: it is squeezed to the share k there and runs out over `reach` to both sides."""
    def f(P):
        P = P.copy(); u = np.abs(P[:, 0] - x0); m = np.exp(-(np.maximum(u - 0.004, 0) / (reach * 0.42)) ** 2) * (np.abs(P[:, 2] - z0) < h + 0.012) * smooth((P[:, 2] - z0 + h + 0.012) / 0.012); P[:, 1] = y0 + (P[:, 1] - y0) * (1 - (1 - k) * m); return P
    g.move(f)
def pouch(art, W, H, D_, name, mass, back=None, seed=0, mat="plastic", plain="foil", kind="doy", puff=1.0, nu=34, nv=40):
    """Stand-up bag. 'doy': round gusset at the bottom, flat seals at the sides and on top, a tear notch. 'side': coffee bag, a brick with side folds."""
    s = Shape((W, D_, H), mass, mat, name, "hull"); g = s.geo; f = noise(seed + 23, 14, 0.8, 2.2, 3); rf = ridge(f); F_ = {**pr(art), "map": "flat"}; B_ = {**pr(back), "map": "flat"} if back else F_; rows = []; C = crease_set(W, H, 0.012, 9, seed, 0.0020)
    for i in range(nv + 1):
        v = i / nv
        if kind == "doy": b = max(0.0003, D_ / 2 * (1 - smooth((v - 0.10) / 0.84) ** 0.85) * (0.86 + 0.14 * smooth(v / 0.12))); a = W / 2 * (1 - 0.055 * (b / (D_ / 2))); e = 2.3
        else: b = D_ / 2 * (1 - float(smooth((v - 0.80) / 0.20)) * 0.96); a = W / 2; e = 9.0
        rows.append((v, v * H, a, b, e))
    us = np.linspace(-1, 1, nu + 1); lay = {}
    for side in (-1, 1):
        P = np.zeros((nv + 1, nu + 1, 3))
        for i, (v, z, a, b, e) in enumerate(rows):
            th = PI / 2 * us; c, s_ = np.cos(th), np.sin(th); c[0] = c[-1] = 0; r = (np.abs(c) ** e + np.abs(s_) ** e) ** (-1 / e); x, y = a * r * s_, side * b * r * c; k = min(1, v / 0.08) * (1 - np.abs(us) ** 8) * min(1, b / 0.012 + 0.05); q = (0.0018 * rf(np.stack([x / 0.07, np.full(nu + 1, side * 2.0), np.full(nu + 1, z / 0.085)], 1)) + 0.0006 * f(np.stack([x / 0.03, np.full(nu + 1, side * 3.0), np.full(nu + 1, z / 0.035)], 1))) * k * puff
            if kind == "side": q = np.where((np.abs(us) > 0.62) & (v > 0.05), 0, q)
            for cx, cz, dx, dz, ln, wd, dp, sd in C if kind == "doy" else ():
                if sd != side: continue
                u = (x - cx) * dx + (z - cz) * dz; t = np.abs((x - cx) * dz - (z - cz) * dx); q -= dp * np.exp(-(t / (wd * 1.2)) ** 2) * (1 - smooth((u - ln * 0.35) / (ln * 0.65))) * (u > 0) * min(1, b / 0.006) * (1 - np.abs(us) ** 8)
            P[i] = np.stack([x, y + side * q, np.full(nu + 1, z)], 1)
        lay[side] = P
    if kind == "side":          # the folds in the narrow sides go inwards
        for side in (-1, 1): P = lay[side]; m = np.clip(1 - np.abs(P[..., 1]) / (D_ / 2 * 0.9), 0, 1) * (np.abs(P[..., 0]) > W / 2 * 0.9) * smooth(P[..., 2] / H * 1.6 - 0.25); P[..., 0] -= np.sign(P[..., 0]) * m * 0.0090
    for side, S_ in ((-1, F_), (1, B_)): P = lay[side]; fr = np.clip(P[..., 0] / (W / 2 * 0.985), -1, 1); fr = np.where(np.abs(us)[None] > 0.9, np.sign(us)[None] * np.maximum(np.abs(fr), 0.94), fr) if kind == "side" else fr; U = np.stack([0.5 + 0.5 * (fr if side < 0 else -fr), np.array([[r[0]] * (nu + 1) for r in rows])], -1); g.grid(P if side < 0 else P[:, ::-1], S_, U if side < 0 else U[:, ::-1])
    A = np.array([lay[-1][0], lay[1][0]]); g.grid(A[::-1], pal(plain)); g.grid(np.array([lay[-1][-1], lay[1][-1]]), FILM); return s

# ------------------------------------------------------------------ paper sacks
def sack(art, w, d, h, name, mass, front, plain, mode="folded", seed=0, puff=0.006, wr=0.0016, top_c=None, fold=0.030, mat="paper"):
    """Paper sack with a block bottom: the corners stay, the walls belly out, the paper is creased. mode: 'folded' (the top is folded down and glued), 'rolled' (opened, the top is rolled down), 'open'. front: share of the front in the print (the rest is the side)."""
    s = Shape((w + 2 * puff, d + 2 * puff, h), mass, mat, name, "box"); g = s.geo; sp = pr(art); n1, n2, nz = 12, 9, 20; f = noise(seed + 7, 14, 0.7, 2.6, 3); rf = ridge(f); body = h if mode == "folded" else h * 0.80; AH = mm(art)[1] / 1000
    per = [(-w / 2, -d / 2, w, 1, 0, n1, 0.0, front), (w / 2, -d / 2, d, 0, 1, n2, front, 1 - front), (w / 2, d / 2, w, -1, 0, n1, 0.0, front), (-w / 2, d / 2, d, 0, -1, n2, front, 1 - front)]; nrm = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    def ring(v, squash=0.0, z=None):
        out = []
        for (x, y, L, ax, ay, n, u0, uw), (ox, oy) in zip(per, nrm):
            for j in range(n):
                t = j / n; q = np.array([x + ax * L * t, y + ay * L * t]); k = math.sin(PI * t) ** 0.7 * math.sin(PI * min(1, 0.10 + 0.86 * v)) ** 0.8; edge = min(t, 1 - t) * L; p3 = np.array([q[0] / 0.05, q[1] / 0.05, v * body / 0.05]); b = puff * k + wr * float(rf(p3)) * min(1, edge / 0.012 + 0.25) * min(1, v / 0.10); q = q + np.array([ox, oy]) * b; q[1] *= 1 - squash; out.append((q[0], q[1], v * body if z is None else z))
        return out
    U = np.array([[((u0 + uw * j / n), 0) for (_, _, _, _, _, n, u0, uw) in per for j in range(n)] + [(front, 0)]])[0]
    rows = [ring(0.0)] + [ring(v) for v in np.linspace(0.02, 1, nz)]; rows[0] = [(p[0] * 0.985, p[1] * 0.985, 0.0) for p in rows[0]]
    # strip by strip, so that every wall keeps its own part of the print
    st = 0
    R_ = np.array(rows, float)
    for i, (_, _, _, _, _, n, u0, uw) in enumerate(per):
        idx = [(st + j) % R_.shape[1] for j in range(n + 1)]; P = R_[:, idx]; V = np.array([[(u0 + uw * j / n, min(1, P[k, j, 2] / AH)) for j in range(n + 1)] for k in range(len(rows))]); g.grid(P, sp, V); st += n
    cap(g, rows[0], pal(plain), False); tc = pal(top_c or plain)
    if mode == "folded":          # two layers of folded paper with their edge, the ears of the block top
        cap(g, rows[-1], tc, True); q = Geo(); m = noise(seed + 2, dim=2, lo=0.5, hi=1.5); a, b = w / 2 * 0.985, d / 2 * 0.70
        for lay, (x, y0, y1) in enumerate(((a, -b, b), (a * 0.97, -b * 0.55, b * 0.35))):
            X, Y = np.meshgrid(np.linspace(-x, x, 9), np.linspace(y0, y1, 5)); Z = h + 0.0022 + lay * 0.0011 + 0.0011 * m(np.stack([X * 18, Y * 18], -1)) * 0.6; T_ = np.stack([X, Y, Z], -1); g.grid(T_, tc); B = T_ - (0, 0, 0.0010); g.grid(B, tc, None, True)
            for e in (T_[0], T_[-1][::-1], T_[:, -1], T_[::-1, 0]): e = np.array(e); g.grid(np.array([e - (0, 0, 0.0010), e]), tc)
        s.size = (w + 2 * puff, d + 2 * puff, h + 0.0050)
    else:          # rolled: the walls run together to a flat end, that is rolled to the front three times
        r0 = np.array(rows[-1]); z = body; K = []; hc = h * 0.13
        for i in range(1, 7): t = i / 6; k = smooth(t); q = r0.copy(); q[:, 1] = q[:, 1] * (1 - k) + np.sign(q[:, 1]) * 0.0011 * k; q[:, 0] = q[:, 0] * (1 + 0.10 * k * np.clip(1 - np.abs(q[:, 1] / (d / 2)), 0, 1)); q[:, 2] = z + hc * t - 0.010 * np.sin(PI * t) * np.abs(q[:, 0]) / (w / 2) * 0.5 + 0.0016 * f(q / 0.03) * math.sin(PI * t); K.append(q)
        loft(g, [r0] + K, pal(plain)); zt = z + hc; r = 0.0062; a = np.linspace(0, 2.35 * 2 * PI, 40); sp_ = np.stack([-(r * (1 - a / a[-1] * 0.55)) * np.sin(a), zt + 0.0002 - r * (1 - a / a[-1] * 0.55) * np.cos(a) + r], 1); X = np.linspace(-w / 2 * 1.10, w / 2 * 1.10, 9); m = noise(seed + 9, dim=2, lo=0.3, hi=1.0); L = np.array([[(x, p[0] + 0.0008 * m(np.array([x * 12, i * 0.1])), p[1] + 0.0010 * m(np.array([x * 9 + 5, 0.2]))) for x in X] for i, p in enumerate(sp_)]); g.grid(L, tc); g.grid(L + (0, 0.0004, 0.0004), tc, None, True); s.size = (w * 1.12, d + 2 * puff, zt + 2 * r)
    return s
