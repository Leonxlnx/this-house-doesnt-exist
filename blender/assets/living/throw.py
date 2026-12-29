"""Wool throw with a fringe. pose "arm": folded in thirds over the right arm of the sofa, straight and flat (origin = origin of sofa_linen, place it with on="sofa").
pose "folded": folded in thirds, lies flat (origin bottom centre), prop. pose "basket": rolled up loosely, stands in the basket, prop."""
import bmesh, math, random
import numpy as np
import hl
from living_common import noise, np_mesh, softbox, thin
META = {"id": "throw", "size": [0.5, 0.4, 0.09], "room": "f1_living"}
COLOR = {"blue": "liv_wool_herringbone", "cream": "liv_knit", "sand": "liv_knit_sand", "waffle": "liv_waffle_sand", "charcoal": "liv_wool_charcoal", "rust": "liv_linen_rust"}

def _fringe(P, D, mat, r, length=0.055, rad=0.0017):
    """Twisted tassels hanging from points P in direction D (n,3), bent by gravity."""
    parts = []
    for p, d in zip(P, D):
        d = np.asarray(d, float); d /= np.linalg.norm(d); L = length * r.uniform(0.8, 1.15); s = np.array([r.gauss(0, 0.16), r.gauss(0, 0.16), 0]); q = [p, p + (d + s * 0.4) * L * 0.4 + [0, 0, -0.15 * L * 0.4], p + (d + s) * L * 0.9 + [0, 0, -0.35 * L]]
        parts.append(hl.tube("tassel", [tuple(a) for a in q], rad, mat=mat, n=3, scale=[1.25, 1.1, 0.8]))
    return parts

# where the throw lies, side view (x, z) in the frame of the sofa: down the inner side of the arm, over its padded top, down the outside. The arm is 0.150 wide, its top 0.626 high (sofa_linen.py)
IN, OUT, TOP = 1.0675, 1.2230, 0.6262

def _thirds(y0=-0.255, w=0.365, t=0.0046, low_in=0.478, low_out=0.300):
    """Three layers of knit as one body: the section shows the folds at both edges, the hems lie one centimetre apart. Hangs a little freer towards the hem."""
    g, R = 0.0016, 0.024; H = 3 * t; line = [(IN - g, low_in)] + [(IN - g, low_in + (TOP - R - low_in) * i / 4) for i in range(1, 5)] + [(IN - g + R * (1 - math.cos(a)), TOP + g - R * (1 - math.sin(a))) for a in np.radians((22, 45, 68, 90))]
    line += [(IN + (OUT - IN) * i / 4, TOP + g) for i in range(1, 4) if IN + (OUT - IN) * i / 4 < OUT - R] + [(OUT + g - R * (1 - math.sin(a)), TOP + g - R * (1 - math.cos(a))) for a in np.radians((0, 22, 45, 68, 90))] + [(OUT + g, TOP - R - (TOP - R - low_out) * i / 7) for i in range(1, 8)]
    P = np.array(line); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = len(P)
    # section: (across, height, layer), counter-clockwise; every fold is a half round, the free edge of the middle layer ends 6 mm further in
    h = w / 2; S = [(-h + 0.004, 0.0002), (-h * 0.6, 0), (-h * 0.2, 0), (h * 0.2, 0), (h * 0.6, 0), (h - 0.004, 0.0002), (h, t * 0.5), (h - 0.001, t * 0.92), (h - 0.0070, t), (h - 0.0015, t * 1.12), (h + 0.0015, t * 2.0), (h - 0.0005, t * 2.75), (h - 0.006, H), (h * 0.62, H + 0.0006), (h * 0.21, H + 0.0004), (-h * 0.21, H + 0.0006), (-h * 0.62, H + 0.0003), (-h + 0.006, H), (-h, t * 2.75), (-h - 0.001, t * 2.15), (-h + 0.0070, t * 2), (-h - 0.0005, t * 1.8), (-h - 0.0025, t), (-h - 0.0010, t * 0.35)]
    S = np.array(S); m = len(S); around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([S, S[:1]]), axis=0), axis=1))]); V, F, UV = [], [], []; top = way[np.argmax(P[:, 1] > TOP)]
    for i in range(n):
        out = np.clip((way[i] - top - 0.16) / 0.34, 0, 1); ins = np.clip((top - way[i]) / 0.14, 0, 1); wide = 1 + 0.020 * out + 0.012 * ins
        for a, b in S:
            y = y0 + a * wide + 0.0035 * out * math.sin(i * 0.7 + 1); wave = (0.0045 * out * (1 + math.sin(a * 26 + 0.8)) + 0.0010 * ins * (1 + math.sin(a * 30))) + 0.0008 * math.sin(a * 21 + way[i] * 17) * (b > t); o = P[i] + N[i] * (b * (1 + 0.10 * out) + wave); V.append((o[0], y, o[1]))
    for i in range(n - 1):
        for k in range(m): q = (k + 1) % m; F.append((i * m + k, i * m + q, (i + 1) * m + q, (i + 1) * m + k)[::-1]); UV += [(around[k], way[i]), (around[k + 1], way[i]), (around[k + 1], way[i + 1]), (around[k], way[i + 1])][::-1]
    for i, rev in ((0, False), (n - 1, True)): f = [i * m + k for k in range(m)]; f = f[::-1] if rev else f; F.append(f); UV += [(S[k % m][0], S[k % m][1]) for k in f]
    return np.array(V), F, UV

def build(ctx, seed=0, pose="arm", color="blue"):
    root = ctx.root("throw"); m = ctx.mat(COLOR[color]); r = random.Random(seed + 3); yarn = ctx.mat({"blue": "liv_yarn_blue", "sand": "liv_yarn_sand", "waffle": "liv_yarn_sand"}.get(color, "liv_yarn_ivory"))
    if pose == "arm":
        V, F, UV = _thirds(); o = np_mesh("throw_body", V, F, UV, m, normals=False); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); hl.weighted(o); tip = V[-24:]; low = tip[tip[:, 0] > 0]          # a short straight fringe along the outer hem
        P = [np.array([OUT + 0.0075, -0.255 - 0.174 + 0.348 * i / 23 + r.uniform(-0.001, 0.001), low[:, 2].max() + 0.002]) for i in range(24)]; q = [hl.tube("tassel", [tuple(p), tuple(p + [r.uniform(0, 0.002), r.uniform(-0.0015, 0.0015), -0.024]), tuple(p + [r.uniform(-0.001, 0.003), r.uniform(-0.003, 0.003), -r.uniform(0.045, 0.052)])], 0.0024, mat=yarn, n=3, scale=[1.2, 1.05, 0.75]) for p in P]
        o = hl.join([o, *q], "throw_body"); o.parent = root; ctx.col(root, (OUT - IN, 0.360, 0.014), ((IN + OUT) / 2, -0.255, TOP + 0.0085)); return root
    if pose == "folded":
        w, d, t = 0.46, 0.34, 0.0185; P = []; n = 4
        for k in range(n):                                     # four thick folds, soft and round at the front, none exactly on the other
            def form(p, k=k): q = p.copy(); e = np.exp(-(w / 2 - np.abs(p[:, 0])) / 0.05); q[:, 2] += noise(p + k, (5, 5, 5), 3 + k) * 0.0050 + noise(p + k, (11, 9, 5), 13 + k) * 0.0014 - e * 0.0026 * (k + 1); q[:, 0] *= 1 + 0.016 * noise(p + 3 * k, (0.1, 6, 0.1), 5); q[:, 1] += 0.010 * noise(p + 5 * k, (5, 0.1, 0.1), 6); return q
            P.append(softbox("layer", (w - 0.012 * (k % 2), d - 0.012 * ((k + 1) % 3), t), t * 0.49, 0.030, 3, form, m, None, (0.004 * math.sin(k * 2), 0.006 * math.cos(k * 1.7), 0.0105 + k * (t - 0.0022)), seed=k))
        P += _fringe([np.array([-w / 2 + 0.02 + i * (w - 0.04) / 26, -d / 2 + 0.004, 0.0095 + (n - 1) * (t - 0.0022)]) for i in range(27)], [np.array([0, -0.55, -0.85])] * 27, yarn, r, 0.050)
        o = hl.join([*(thin(q, 0.5) for q in P[:n]), *P[n:]], "throw_body"); hl.update(); o.data.transform(hl.world(o)); o.matrix_basis.identity(); o.parent = root; h = n * (t - 0.0022) + 0.006; ctx.col(root, (w - 0.01, d - 0.01, h), (0, 0, h / 2))
    else:
        turns, N, h = 3.2, 150, 0.40; V, F, UV = [], [], []; K = 12
        for j in range(K + 1):
            for i in range(N + 1):
                a = i / N * turns * 2 * math.pi; q = 0.018 + 0.0215 * a / 2.0 / math.pi * 2.0; z = 0.012 + h * j / K; p = np.array([[math.cos(a) * q, math.sin(a) * q, z]]); k = q * (1 + 0.10 * noise(p, 9, 4)[0]) + 0.006 * math.sin(4 * a + z * 8); V.append((k * math.cos(a), k * math.sin(a) * 0.92, z + 0.022 * math.sin(a * 0.8 + 1) * (j / K) + 0.012 * noise(p, 14, 6)[0]))
        for j in range(K):
            for i in range(N): f = [j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i]; F.append(f); s = lambda e: 0.0107 * (e / N * turns * 2 * math.pi) ** 2 / 3.2 + e * 0.004; UV += [(s(i), j * h / K), (s(i + 1), j * h / K), (s(i + 1), (j + 1) * h / K), (s(i), (j + 1) * h / K)]
        o = hl.solidify(np_mesh("throw_body", np.array(V), F, UV, m, None, normals=False), 0.007, 0.0); thin(o, 0.45); o.parent = root; ctx.col(root, (0.20, 0.19, h), (0, 0, h / 2 + 0.01))
    ctx.hs(root, {"prop": True, "mass": 1.1, "mat": "fabric", "collider": "compound", "name": "throw"})
    return root
