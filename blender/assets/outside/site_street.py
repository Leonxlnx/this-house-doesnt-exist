"""Asphalt of the street between the gutters: crown, faint wheel ruts, two paving lanes with their seam, sealed cracks, open hairline cracks, trench patches, a cast manhole collar.
At the gutters the asphalt laps over the concrete along a ragged line with dirt in it.
build(ctx, s0, s1, far, patches=[[s0, s1, y0, y1], ...], hole=[s, y] or None, cracks=[s, ...], stains, oil=[[s, y, size], ...], drains=[[station, side], ...] no lip there, seed)  World metres: place it at (0, 0, 0). Stations bend with the street (site_common.bend)."""
import math
import numpy as np
import site_common as S
META = {"id": "site_street", "size": [16, 7.8, 0.1], "room": "ext_street"}
HOLE = 0.52            # half side of the square that is left out round a manhole
z_ = lambda s, y: S.road_z(np.asarray(y) - S.MID)
wave = lambda x, y: z_(x, y) + 0.0025 * np.sin(0.8 * np.asarray(x) + 0.5) * np.sin(1.1 * np.asarray(y))          # what the sheet really does: everything that lies on the road uses this one

def ribbon(M, P, w, lift, mat, G=None, uvl=1.0):
    """Flat band along P (n, 2) in stations, its edges a little ragged; it swells in the middle like poured tar."""
    P = np.asarray(P, float); t = S.unit(np.gradient(P, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1); W = w * (1 if G is None else G.uniform(0.72, 1.2, (len(P), 2))) / 2 * np.ones((len(P), 2)); A = np.stack([P - n * W[:, :1], P, P + n * W[:, 1:]], 1)
    for i in range(len(P) - 1):              # in a tight kink the inner edge would run backwards
        d = P[i + 1] - P[i]
        for k in (0, 2):
            if (A[i + 1, k] - A[i, k]) @ d < 0.12 * (d @ d): A[i + 1, k] = A[i, k] + 0.12 * d
    x, y = S.bend(A[..., 0], A[..., 1]); Z = wave(A[..., 0], A[..., 1]) + np.array([0.0006, lift, 0.0006]); M.loft(np.stack([x, y, Z], 2), mat, flip=True, sharp=60)

def crack(G, a, b, amp, step=0.11):
    """A crack from a to b: long bends and short kinks."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); n = max(4, int(L / step)); t = np.linspace(0, 1, n + 1); d = (b - a) / L; q = np.array([-d[1], d[0]]); ph = G.uniform(0, 6.28, 4); w = amp * (np.sin(t * L * 1.1 + ph[0]) + 0.5 * np.sin(t * L * 2.7 + ph[1]) + 0.22 * np.sin(t * L * 7.3 + ph[2])) + np.cumsum(G.normal(0, 0.012, n + 1)) * 0.6; w -= w[0] * (1 - t) + 0 * t; return a + d * (t * L)[:, None] + q * w[:, None]

def lane_uv(k):
    """Lane 0 as scanned; lane 1 turned by a quarter and 8 % smaller, so that no stone meets its twin. A slow drift keeps the rows of the tile from lining up."""
    def f(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); u, v = x + 0.24 * np.sin(0.61 * y + 0.23 * x), y + 0.26 * np.sin(0.52 * x + 1.0) + 0.04 * np.sin(1.31 * x); return (u + 0.37, v) if not k else (1.085 * v + 0.98, -1.085 * u + 0.83)
    return f

def lip(M, G, s0, s1, side, drains):
    """The edge of the last paving: up to 2 cm of asphalt over the gutter pan, dirt and sand 5 to 15 mm wide along it, wider where the water stands."""
    s = np.arange(s0, s1 + 1e-6, 0.055); s[-1] = s1; n = len(s); w = lambda a, b, c: np.convolve(G.normal(0, 1, n + c - 1), np.hanning(c + 2)[1:-1] / math.sqrt((np.hanning(c + 2)[1:-1] ** 2).sum()), "valid") * a + b; r = np.clip(w(0.0045, 0.0085, 5) + w(0.0045, 0, 23), 0.001, 0.021); d = np.clip(w(0.0030, 0.0085, 4) + w(0.0030, 0, 31), 0.0045, 0.019); keep = np.ones(n, bool)
    for a, b in drains: keep &= (np.abs(s - a) > 0.66) | (b != side)
    e = S.D_ASPH; pan = lambda q: np.interp(q, [3.9, 4.12, 4.32], [-0.879, -0.888, -0.896]); road = float(S.road_z(e)); uv = lane_uv(int(side > 0))
    for run in np.split(np.arange(n), np.nonzero(~keep)[0]):
        run = run[keep[run]]
        if len(run) < 3: continue
        t, R, W = s[run], r[run], d[run]; one = np.ones(len(run)); D = np.stack([one * (e - 0.012), e + R * 0.45, e + R], 1); Z = np.stack([wave(t, S.MID + side * (e - 0.012)) + 0.0010, one * road - 0.0003, pan(e + R) + 0.0002], 1); X = np.repeat(t[:, None], 3, 1); x, y = S.bend(X, S.MID + side * D); u, v = uv(X, S.MID + side * (D + (Z[:, :1] - Z))); M.loft(np.stack([x, y, Z], 2), "site_asphalt" + "_b" * (side > 0), uv=np.stack([u, v], 2), flip=side > 0, sharp=75)
        D = np.stack([e + R - 0.004, e + R + W * 0.45, e + R + W], 1); Z = np.stack([pan(e + R) + 0.0004, pan(e + R + W * 0.45) + 0.0016, pan(e + R + W) + 0.0002], 1); x, y = S.bend(X, S.MID + side * D); M.loft(np.stack([x, y, Z], 2), "site_grit", uv=np.stack([X, D], 2), flip=side > 0, sharp=75)

def build(ctx, s0=-8.0, s1=8.0, far=False, patches=(), hole=None, cracks=(), stains=0, oil=(), drains=(), seed=0):
    root = ctx.root("site_street"); M = S.Mesh(); G = S.rng("street", s0, seed); e = S.D_ASPH; Y0, Y1, C = S.MID - e, S.MID + e, S.MID
    if far:
        X = S.lines(s0, s1, 4.0 if s0 < S.S0 or s1 > S.S1 else 12.0); q = C - 0.06          # the same two lanes as near the house, else tone and seam stop in a line across the road
        for k, (ys, mt) in enumerate((([Y0, C - 2.6, C - 1.2, q - 0.004], "site_asphalt_far"), ([q + 0.004, C + 1.2, C + 2.6, Y1], "site_asphalt_far_b"))): M.sheet(X, ys, z_, mt, uv=lane_uv(k), place=S.bend)
        J = S.Mesh(); J.sheet(X, [q - 0.005, q + 0.005], lambda x, y: z_(x, y) - 0.0030, "site_crack", place=S.bend); S.obj(ctx, J, "street_far_seam", root, shadow=False); S.obj(ctx, M, "street_far", root, planar=True)
        return root
    hx = [] if hole is None else [hole[0] - HOLE, hole[0] + HOLE]; hy = [] if hole is None else [hole[1] - HOLE, hole[1] + HOLE]; seam = C - 0.06
    X = S.lines(s0, s1, 1.0, *hx, *[v for p in patches for v in p[:2]]); ruts = [C + k * v for k in (-1, 1) for v in (0.45, 0.87, 1.15, 1.43, 2.0, 2.47, 2.75, 3.03, 3.45)]; cutp = lambda x, y: np.any([(x > p[0]) & (x < p[1]) & (y > p[2]) & (y < p[3]) for p in patches], axis=0) if len(patches) else np.zeros(np.shape(x), bool); cuth = lambda x, y: (np.abs(x - hole[0]) < HOLE) & (np.abs(y - hole[1]) < HOLE) if hole is not None else np.zeros(np.shape(x), bool)
    for k, (a, b, mt) in enumerate(((Y0, seam - 0.004, "site_asphalt"), (seam + 0.004, Y1, "site_asphalt_b"))):
        ys = S.lines(a, b, 0.8, *ruts, *hy, *[v for p in patches for v in p[2:]]); M.sheet(X, ys, wave, mt, uv=lane_uv(k), skip=lambda x, y: cutp(x, y) | cuth(x, y))
    for side in (-1, 1): lip(M, G, s0, s1, side, drains)
    M.sheet(X, [seam - 0.004, seam - 0.0012, seam + 0.0012, seam + 0.004], lambda x, y: wave(x, y) - 0.0050 * (np.abs(y - seam) < 0.003), "site_crack", skip=lambda x, y: cutp(x, y) | cuth(x, y))
    for q, p in enumerate(patches):         # trench of a new water or gas line: younger, darker asphalt, a hand breadth of sag, sealed all round
        px, py = S.lines(p[0], p[1], 0.7), S.lines(p[2], p[3], 0.5, *[r for r in ruts if p[2] < r < p[3]]); cx, cy, wx, wy = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2, (p[1] - p[0]) / 2, (p[3] - p[2]) / 2; M.sheet(px, py, lambda x, y: wave(x, y) + 0.003 - 0.008 * np.clip(1 - ((x - cx) / wx) ** 2, 0, 1) * np.clip(1 - ((y - cy) / wy) ** 2, 0, 1), "site_asphalt_patch", uv=lambda x, y, q=q: (y + 0.4 + q, x))
        c = [(p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3])]
        for i in range(4):
            a, b = np.array(c[i], float), np.array(c[(i + 1) % 4], float)
            if abs(a[1] - b[1]) < 1e-6 and (abs(a[1] - Y0) < 0.02 or abs(a[1] - Y1) < 0.02): continue
            n = max(3, int(np.linalg.norm(b - a) / 0.16)); t = np.linspace(-0.02, 1.02, n)[:, None]; r = a + (b - a) * t + G.normal(0, 0.004, (n, 2)); r[:, 1] = np.clip(r[:, 1], Y0 + 0.01, Y1 - 0.01); ribbon(M, r, 0.062, 0.0042, "site_tar", G)
    if hole is not None:                    # asphalt closes round the iron ring of the manhole
        n = 48; t = np.arange(n) / n * S.TAU; d = np.stack([np.cos(t), np.sin(t)], 1); sq = d / np.max(np.abs(d), 1, keepdims=True) * HOLE; P = []
        for k in (0.0, 0.5, 1.0): q = np.array(hole) + sq * (1 - k) + d * 0.352 * k; P.append(np.column_stack([q, wave(q[:, 0], q[:, 1]) + 0.002 * k]))
        P = np.array(P); uv = np.concatenate([P, P[:, :1]], 1)[..., :2]; M.loft(P, "site_asphalt_patch", closed=True, uv=uv)
        r = d * (0.357 + 0.004 * np.sin(t * 5 + 1) + G.uniform(-0.003, 0.003, n))[:, None]; ribbon(M, np.array(hole) + np.concatenate([r, r[:1]]), 0.026, 0.0034, "site_tar", G)
        for i in range(4):                  # the saw cut of the collar: two sides poured, two sides only a dirty line
            s = np.linspace(-1.02, 1.02, 15)[:, None]; e, g = ((1, 0), (0, 1), (-1, 0), (0, -1))[i], ((0, -1), (1, 0), (0, 1), (-1, 0))[i]; ribbon(M, np.array(hole) + HOLE * (np.array(g) + s * np.array(e)) + G.normal(0, 0.003, (15, 2)), 0.040 if i % 3 == 0 else 0.010, 0.0032 if i % 3 == 0 else 0.0012, "site_tar" if i % 3 == 0 else "site_crack", G)
    for k, c in enumerate(cracks):          # shrinkage cracks run across the road every 9 to 14 m; most are sealed with a poured band, the youngest is still open
        gap = G.uniform(-0.3, 0.3); full = k % 3 != 1; a, b = (c, Y0 + 0.03), (c + gap, Y1 - 0.03 if full else C + G.uniform(0.2, 1.2)); P = crack(G, a, b, 0.07); P[:, 1] = np.clip(P[:, 1], Y0 + 0.02, Y1 - 0.02); keep = ~(cutp(P[:, 0], P[:, 1]) | cuth(P[:, 0], P[:, 1])); run = np.split(np.arange(len(P)), np.nonzero(~keep)[0])
        for r in run:
            r = [i for i in r if keep[i]]
            if len(r) > 3: ribbon(M, P[r], 0.0065 if k % 4 == 3 else 0.052, 0.0011 if k % 4 == 3 else 0.0030, "site_crack" if k % 4 == 3 else "site_tar", G)
    if len(cracks):                         # one along the wheel track, and its hairline branches
        y = C + 2.75 + G.uniform(-0.2, 0.2); a = G.uniform(s0 + 1, s1 - 6); P = crack(G, (a, y), (a + G.uniform(3.5, 5.5), y + G.uniform(-0.3, 0.3)), 0.035); keep = ~(cutp(P[:, 0], P[:, 1]) | cuth(P[:, 0], P[:, 1])); r = np.nonzero(keep)[0]; r = r[:np.argmin(np.diff(r, append=r[-1] + 2) == 1) + 1]
        if len(r) > 3: ribbon(M, P[r], 0.045, 0.0028, "site_tar", G)
        for i in r[3::9]: q = P[i] + G.uniform(-1, 1, 2) * (0.5, 0.7); ribbon(M, crack(G, P[i], q, 0.02, 0.08), 0.005, 0.0010, "site_crack", G)
    S.obj(ctx, M, "street", root, planar=True)
    D = S.Mesh()
    for k in range(stains):                 # drips of parked and passing cars, always in the middle of a lane
        y = C + (1.95 if k % 2 else -1.95) + G.uniform(-0.2, 0.2); s = s0 + (k + 0.5) / stains * (s1 - s0) + G.uniform(-0.6, 0.6); D.stain((3, 0, 3, 5)[k % 4], (s, y), ((3.4, 1.9), (0.62, 0.62), (4.2, 2.2), (0.7, 0.7))[k % 4], wave, rot=G.uniform(-6, 6) + (90 if k % 4 == 1 else 0), lift=0.0045, nx=4, ny=4)
    for k, (x, y, s) in enumerate(oil):     # where a car stands every night: one fat spot, two small ones, drips
        D.stain(1, (x, y), (s, s), wave, rot=30 + 77 * k, lift=0.0052, nx=3, ny=3); D.stain(0, (x - 0.42 * s, y + 0.45 * s), (0.62, 0.62), wave, rot=200 - 40 * k, lift=0.0048, nx=2, ny=2); D.stain(5, (x + 0.6 * s, y - 0.2 * s), (0.7, 0.7), wave, rot=15, lift=0.0044, nx=2, ny=2)
    for k in range(stains):                 # big faint clouds: traffic polishes, water leaves its dust. They also hide the size of the picture
        D.stain(3, (s0 + G.uniform(2.2, s1 - s0 - 2.2), C + G.choice([-1, 1]) * G.uniform(1.5, 1.9)), (G.uniform(3.2, 4.2), G.uniform(2.6, 3.4)), wave, rot=G.uniform(-14, 14) + 180 * G.integers(2), lift=0.0038, nx=6, ny=5, flip=bool(G.integers(2)))
    if stains or len(oil): S.obj(ctx, D, "street_stains", root, shadow=False)
    for a in np.arange(s0, s1 - 0.1, 8.0):                    # what you walk on
        b = min(a + 8.0, s1)
        for y0, y1 in ((Y0, C - 1.95), (C - 1.95, C), (C, C + 1.95), (C + 1.95, Y1)): S.col_slab(ctx, root, a, b, y0, y1, z_, 0.10, "stone", "asphalt")
    return root
