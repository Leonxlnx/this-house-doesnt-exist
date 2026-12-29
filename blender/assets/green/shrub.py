"""Garden shrubs and perennials. build(ctx, kind, size, seed, lod, color)
kind: dandelion (weed in the lawn), boxwood (clipped ball), fescue (low blue grey tuft, 25 to 35 cm, for the front row), column (clipped upright yew or holly, 1.8 to 2.4 m, for a house corner), hydrangea (mophead, color blue or white), lavender, salvia, daisy, fountain (pennisetum with plumes), maiden (tall miscanthus), hosta-like foliage is not included.
size: height in metres. Origin: ground, middle of the plant. All of them are soft: no collider except boxwood and hydrangea."""
import math
import numpy as np
import hl
import green_flowers_common as fl
from green_common import PIECE, UP, Mesh, agree, cards, florets, rng, sheets, tube, unit
META = {"id": "shrub", "size": [0.7, 0.7, 0.65], "room": "ext_yard"}

def dome(G, n, low=-0.25):
    """Even points on a sphere from the top down to z = low."""
    k = np.arange(n) + 0.5; z = 1 - (1 - low) * k / n; th = math.pi * (1 + 5 ** 0.5) * k; q = np.sqrt(np.maximum(1 - z * z, 0)); return unit(np.stack([np.cos(th) * q, np.sin(th) * q, z], 1) + G.normal(0, 0.10, (n, 3)))

def ball(M, mat, R, H, seg=14, rings=8, at=(0, 0, 0), low=-0.6):
    """Closed dark core, an ellipsoid."""
    th = np.linspace(0, 2 * math.pi, seg + 1); ph = np.linspace(math.asin(low), math.pi / 2, rings + 1); D = np.stack([np.cos(ph)[:, None] * np.cos(th), np.cos(ph)[:, None] * np.sin(th), np.repeat(np.sin(ph)[:, None], seg + 1, 1)], 2); V = D * np.array([R, R, H]) + np.array(at); i, j = [x.ravel() for x in np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij")]; f = lambda a, b: a * (seg + 1) + b; F = np.stack([f(i, j), f(i, j + 1), f(i + 1, j + 1), f(i + 1, j)], 1); uv = np.stack([np.repeat((th / 6.283)[None], rings + 1, 0), np.repeat((ph)[:, None], seg + 1, 1)], 2).reshape(-1, 2); DD = D.reshape(-1, 3); M.add(V.reshape(-1, 3), F, uv[F], DD[F], mat)

def boxwood(ctx, M, G, h, lod, poor=0.0, slim=1.0, leaf="green_boxwood_leaf"):
    """Clipped ball: a dark inside, short shoots with pairs of small oval leaves, the light young tips only on top. slim < 1: a column."""
    R = h * 0.53 * slim; c = np.array([0, 0, h * 0.50]); s = (0.105, 0.150)[lod]; n = int(4 * math.pi * R * R * (1 if slim > 0.9 else 0.62 / slim) * (760, 330)[lod] * (1 - 0.35 * poor)); D = dome(G, n, -0.80 if slim > 0.9 else -0.94); E = np.array([R, R, h * 0.50])
    if slim < 0.9: z = np.clip(D[:, 2], -0.97, 0.985); q = np.sqrt(1 - np.abs(z) ** np.where(z > 0, 2.6, 5.0)) * (0.94 - 0.10 * z); D[:, :2] = unit(D[:, :2]) * q[:, None]          # upright flanks, widest low down, a round top
    a1, a2 = G.uniform(0, 6.28, 2); lump = 1 + 0.050 * np.sin(D[:, 0] * 4.6 + a1) * np.sin(D[:, 1] * 5.4 + a2) + 0.030 * np.sin(D[:, 2] * 9 + D[:, 0] * 7 + a1) + 0.022 * np.sin(D[:, 1] * 13 + a2) * np.sin(D[:, 2] * 11); off = G.uniform(-0.060, 0.014, n); P = c + D * E * lump[:, None] + unit(D) * off[:, None]; ball(M, ctx.mat("green_core"), R - 0.070, h * 0.5 - 0.070, at=c, low=-0.9)
    U = unit(D); t = unit(U * 0.9 + UP * 0.35 + G.normal(0, 0.50, (n, 3))); nn = unit(U * 0.6 + UP * 0.5 + G.normal(0, 0.6, (n, 3))); q = (-off).argsort().argsort() / n + 0.25 * np.clip(-U[:, 2], 0, 1); r = G.random(n); a = s * G.uniform(0.78, 1.2, n); tip = (q < 0.42) & (U[:, 2] + G.normal(0, 0.18, n) > 0.30); ce = np.where(tip, (r * 8).astype(int), np.where(q < 0.72, 8 + (r * 2).astype(int), 10 + (r * 2).astype(int)))
    p = P - t * a[:, None] * 0.95; p[:, 2] = np.maximum(p[:, 2], 0); f1, f2 = G.uniform(0.10, 0.30, n), G.uniform(0, 0.14, n); w = unit(np.array([0.8, -0.5, 0.35])); sick = U @ w + G.normal(0, 0.22, n) > 1 - 1.1 * poor if poor else np.zeros(n, bool)          # one side has suffered in winter
    for m_, k_ in ((leaf, ~sick), ("green_boxwood_dry", sick & (G.random(n) < 0.75))): cards(M, p[k_], t[k_], nn[k_], a[k_], ce[k_], ctx.mat(m_), f1[k_], f2[k_], (U + UP * 0.2)[k_], 0.40, (r < 0.5)[k_])
    if lod == 0:          # new shoots that no shears have touched yet
        Q = rng("box-grown", int(h * 1000)); k = 22; E2 = dome(Q, k, 0.05); s2 = Q.uniform(0.045, 0.085, k); t2 = unit(E2 + UP * 0.5 + Q.normal(0, 0.2, (k, 3))); cards(M, c + E2 * E - t2 * (s2 * 0.5)[:, None], t2, unit(E2 * 0.4 + UP * 0.4 + Q.normal(0, 0.5, (k, 3))), s2, Q.integers(0, 8, k), ctx.mat(leaf), 0.12, 0.05, E2 + UP * 0.2, 0.5, Q.random(k) < 0.5)
    for i in range(5): b = i * 1.26; tube(M, [[0.03 * math.cos(b), 0.03 * math.sin(b), -0.05], [0.07 * math.cos(b), 0.07 * math.sin(b), 0.10]], [0.010, 0.008], ctx.mat("green_twig_maple"), 5)

def hydrangea(ctx, M, G, h, lod, color, poor=0.0):
    """Mophead hydrangea: many stems out of one stool, large toothed leaves in pairs, each pair turned by a quarter against the one below, heads of single four-petalled florets. No two heads alike, some still green; only on a poor plant some are browning (somebody cuts the faded ones off)."""
    R = h * 0.64; c = np.array([0, 0, h * 0.30]); E = np.array([R, R, h * 0.56]); ball(M, ctx.mat("green_core"), R * 0.46, h * 0.29, at=c - UP * h * 0.05, low=-0.8); leaf, wood = ctx.mat("green_piece_hydrangea"), ctx.mat("green_stem"); ns = int((52, 28)[lod] * (h / 1.0) ** 1.1 * (1 - 0.3 * poor)) + 4; D = dome(G, ns, -0.24); lump = 1 + 0.10 * np.sin(D[:, 0] * 4 + D[:, 1] * 3 + 2) + 0.07 * np.sin(D[:, 1] * 7) + G.normal(0, 0.05, ns); top = c + D * E * lump[:, None]; F, T, N, L = [], [], [], []; ends = []
    for i in range(ns):
        o = unit(D[i] * [1, 1, 0] + 1e-6); a = np.array([o[0] * 0.10 * h, o[1] * 0.10 * h, -0.02]) * G.uniform(0.3, 1.2); b = (a + top[i]) / 2 + UP * h * 0.10 - o * 0.05; q = np.linspace(0, 1, 6)[:, None]; X = (1 - q) ** 2 * a + 2 * q * (1 - q) * b + q * q * top[i]; tube(M, X[(0, 2, 4, 5), :] if lod == 0 else X[(0, 3, 5), :], np.linspace(0.0050, 0.0030, 4 if lod == 0 else 3), wood, 4 if lod == 0 else 3); d = unit(X[-1] - X[-2]); ends.append((X[-1], d)); s1 = unit(np.cross(d, [0.3, 0.2, 1.0])); s2 = np.cross(d, s1); turn = G.uniform(0, 3.14)
        for k, z in enumerate((0.96, 0.84, 0.70, 0.55, 0.40) if lod == 0 else (0.94, 0.78, 0.58)):
            p = (1 - z) ** 2 * a + 2 * z * (1 - z) * b + z * z * top[i]; g = turn + k * 1.571 + G.normal(0, 0.12); v = s1 * math.cos(g) + s2 * math.sin(g)
            for sg in (-1, 1):
                if G.random() < 0.06 + 0.35 * poor: continue
                l = (0.095, 0.135, 0.155, 0.150, 0.130)[k] * G.uniform(0.80, 1.18) * (1.0, 1.12)[lod]; t = unit(v * sg + d * (0.62 - 0.12 * k) + UP * 0.10 + G.normal(0, 0.10, 3)); F.append(p + t * 0.012); T.append(t); N.append(unit(UP * 0.8 + d * 0.55 + G.normal(0, 0.16, 3))); L.append(l)
    F, T, N, L = map(np.array, (F, T, N, L)); ok = F[:, 2] > 0.035; F, T, N, L = F[ok], T[ok], N[ok], L[ok]; T[:, 2] = np.maximum(T[:, 2], (0.012 - F[:, 2]) / L + 0.18); T = unit(T); m = len(F); sheets(M, F, T, N, L, np.array(PIECE["hydrangea"])[G.integers(0, 2, m)], leaf, G.uniform(0.02, 0.10, m), G.uniform(0.10, 0.34, m), 0.96, None)
    k = int((110, 48)[lod] * h); D2 = dome(G, k, -0.45); p = c + D2 * E * G.uniform(0.56, 0.78, (k, 1)); t = unit(D2 + G.normal(0, 0.5, (k, 3))); cards(M, p, t, unit(D2 * 0.5 + UP + G.normal(0, 0.4, (k, 3))), 0.32 * G.uniform(0.8, 1.1, k), G.integers(6, 12, k), ctx.mat("green_hydrangea_leaf"), G.uniform(0.1, 0.25, k), G.uniform(0.05, 0.25, k), D2, 0.3)          # what one sees between the leaves
    z = D[:, 2] + G.normal(0, 0.10, ns); order = np.argsort(-z)[:int(ns * 0.62)]; order = order[G.random(len(order)) < 0.72 - 0.4 * poor]; petal = ctx.mat("green_piece_petal"); violet = G.uniform(0.05, 0.40)
    for j, i in enumerate(order):
        p, d = ends[i]; u = G.random(); state = "bud" if u < 0.16 else "brown" if poor and u > 0.90 - 0.4 * poor else "open"; rr = G.uniform(0.060, 0.098) if state != "bud" else G.uniform(0.028, 0.045); w = unit(d * 0.8 + unit(D[i]) * 0.5 + UP * 0.15 + G.normal(0, 0.16, 3)); q = p + w * (rr * 0.62 + 0.012); b = unit(np.cross(w, [0.31, 0.83, 0.21])); e = np.cross(w, b); seg, rg = (10, 4) if lod == 0 else (7, 3); th = np.linspace(0, 2 * math.pi, seg + 1); ph = np.linspace(0, 1.95, rg + 1); X = np.sin(ph)[:, None, None] * (np.cos(th)[:, None] * b + np.sin(th)[:, None] * e)[None] + np.cos(ph)[:, None, None] * w * 0.80
        ii, jj = [x.ravel() for x in np.meshgrid(np.arange(rg), np.arange(seg), indexing="ij")]; g = lambda a_, b_: a_ * (seg + 1) + b_; FF = np.stack([g(ii + 1, jj), g(ii + 1, jj + 1), g(ii, jj + 1), g(ii, jj)], 1); XN = X.reshape(-1, 3); uv = np.zeros((len(XN), 2)); M.add((q + X * rr * 0.80).reshape(-1, 3), FF, uv[FF], XN[FF], ctx.mat("green_hydrangea_core"))
        nf = int((92, 40)[lod] * (rr / 0.085) ** 1.6); y = np.arange(nf) + 0.5; cz = 1 - 1.42 * y / nf; ta = y * 2.39996 + G.uniform(0, 6.28); sz = np.sqrt(np.maximum(1 - cz * cz, 0)); Y = (np.cos(ta) * sz)[:, None] * b + (np.sin(ta) * sz)[:, None] * e + (cz * 0.80)[:, None] * w; Y = Y * (1 + G.normal(0, 0.055, nf))[:, None]
        base = PIECE["white" if color != "blue" else "blue"][0]; other = PIECE["greenish" if color != "blue" else "violet"][0]; v = G.random(nf); ce = np.where(v < (violet * G.uniform(0.3, 1.8) if color == "blue" else 0.10), other, base); ce = np.where((cz < -0.05) & (G.random(nf) < 0.35) | (state == "bud"), PIECE["greenish"][0], ce)
        if state == "brown": ce = np.where(G.random(nf) < 0.72, PIECE["brown"][0], ce)
        if state == "bud" and rr < 0.036: florets(M, q + Y[:26] * rr, unit(Y[:26]), 0.012, PIECE["bud"][0], petal, G); continue
        florets(M, q + Y * rr, unit(Y + G.normal(0, 0.26, (nf, 3))), (0.0145, 0.0215)[lod] * G.uniform(0.82, 1.2, nf) * (0.7 if state == "bud" else 1.0), ce, petal, G)

def flat(M, p, n, a, cell, mat, G):
    """Square cards lying across n, picture centred."""
    m = len(p); a = np.broadcast_to(a, m)[:, None]; b = unit(np.cross(n, unit(G.normal(0, 1, (m, 3))))); e = np.cross(n, b); V = np.stack([p - b * a - e * a, p + b * a - e * a, p + b * a + e * a, p - b * a + e * a], 1); c, r = cell % 4, cell // 4; i = 0.02; L, R, B, T = (c + i) / 4, (c + 1 - i) / 4, 1 - (r + 1 - i) / 4, 1 - (r + i) / 4; uv = np.stack([np.stack([L, B], 1), np.stack([R, B], 1), np.stack([R, T], 1), np.stack([L, T], 1)], 1); M.add(V.reshape(-1, 3), np.arange(m * 4).reshape(-1, 4), uv, np.repeat(n[:, None], 4, 1), mat)

def upright(M, p, t, face, w, h, cell, mat, bend=0.0):
    """Standing cards: foot in the middle of the lower edge, two pieces high so that they can lean over. A lower quad and an upper quad."""
    m = len(p); t = unit(t); n = unit(face - t * (face * t).sum(1, keepdims=True)); s = np.cross(t, n); w = np.broadcast_to(w, m)[:, None] / 2; h = np.broadcast_to(h, m)[:, None]; bend = np.broadcast_to(bend, m)[:, None]; mid = p + t * h * 0.5; top = p + t * h + n * bend * h; V = np.stack([p - s * w, p + s * w, mid + s * w, mid - s * w, top + s * w, top - s * w], 1); c, r = cell % 4, cell // 4; i = 0.01; L, R, B, T = (c + i) / 4, (c + 1 - i) / 4, 1 - (r + 1 - 0.002) / 4, 1 - (r + i) / 4; q = (B + T) / 2
    uv = np.stack([np.stack([L, B], 1), np.stack([R, B], 1), np.stack([R, q], 1), np.stack([L, q], 1), np.stack([R, T], 1), np.stack([L, T], 1)], 1); k = np.arange(m) * 6; F = np.concatenate([np.stack([k, k + 1, k + 2, k + 3], 1), np.stack([k + 3, k + 2, k + 4, k + 5], 1)]); UV = np.concatenate([uv[:, [0, 1, 2, 3]], uv[:, [3, 2, 4, 5]]]); N = unit(n * 0.45 + UP * 0.75); NN = np.repeat(np.concatenate([N, N])[:, None], 4, 1); M.add(V.reshape(-1, 3), F, UV, NN, mat)

def clump(ctx, M, G, h, cells, R, n, cell_size, mat="green_flowers", lean=0.55):
    k = np.arange(n) + 0.5; r = R * np.sqrt(k / n); th = k * 2.39996 + G.uniform(0, 6.28); o = np.stack([np.cos(th), np.sin(th), np.zeros(n)], 1); p = o * r[:, None] * 0.55 + np.array([0, 0, -0.01]); t = unit(UP + o * (r / R * lean)[:, None] + G.normal(0, 0.08, (n, 3))); f = unit(G.normal(0, 1, (n, 3)) * [1, 1, 0.1]); s = h / 0.90 * G.uniform(0.82, 1.08, n); upright(M, p, t, f, s, s, np.array(cells)[G.integers(0, len(cells), n)], ctx.mat(mat), G.uniform(-0.05, 0.12, n))

def grass(ctx, M, G, h, k, n, arch, width, segs, lean, plumes):
    """Clump grass out of a foot 25 to 35 cm wide: living blades, a tenth or so of straw from last year, some of it lying on the ground."""
    R = 0.115 + 0.035 * h; live = (0, 1, 2, 3, 4, 5, 6); blades(ctx, M, G, int(n * k), h, R, arch, width, segs=segs, lean=lean, strips=live); blades(ctx, M, G, int(n * k * 0.16), h * 0.80, R * 1.05, arch * 1.25, width, segs=segs, lean=(lean[0] + 0.15, lean[1] + 0.45), strips=(7, 7, 5)); blades(ctx, M, G, int(16 * k) + 3, h * 0.42, R * 1.5, 0.35, width, segs=3, lean=(2.25, 2.75), strips=(7,))
    if plumes:
        P, T, o = fl.stalks(G, int(plumes * k) + 4, R * 0.9, h * 1.02, 0.62, segs=4, low=0.72, wave=0.10); st = ctx.mat("green_straw"); mat = ctx.mat("green_piece_petal")
        for i in range(len(P)): tube(M, P[i], np.linspace(0.0014, 0.0009, P.shape[1]), st, 3)
        m = len(P); ln = G.uniform(0.085, 0.140, m); t = unit(T + o * 0.25 - UP * 0.10); ax = unit(np.cross(t, UP + o * 0.1)); ay = np.cross(t, ax); z = 3 if k > 0.6 else 2
        for q in range(z): g = math.pi * q / z + 0.3; cards(M, P[:, -1] - t * (ln * 0.10)[:, None], t, ax * math.cos(g) + ay * math.sin(g), ln / 1.34, PIECE["plume"][0], mat, 0.02, 0.10, UP * np.ones((m, 1)), 0.35, None, sag=UP)

def blades(ctx, M, G, n, h, R, arch, width, mat="green_blade", segs=4, lean=(0.05, 0.75), strips=(0, 1, 2, 3, 4, 5, 6)):
    """Arching blades: strips of quads that taper to a point. h height of the longest, arch how far they bow over."""
    th = G.uniform(0, 2 * math.pi, n); o = np.stack([np.cos(th), np.sin(th), np.zeros(n)], 1); p0 = o * (R * np.sqrt(G.random(n)))[:, None] + np.array([0, 0, -0.01]); L = h * G.uniform(0.55, 1.12, n) * 1.12; a0 = G.uniform(*lean, n) * 0.6; a1 = a0 + arch * G.uniform(0.45, 1.25, n); sw = G.normal(0, 0.22, n); s = np.linspace(0, 1, segs + 1); P = [p0]; T = []
    for i in range(segs): x = (s[i] + s[i + 1]) / 2; ang = a0 + (a1 - a0) * x ** 1.5; az = th + sw * x; d = np.stack([np.cos(az) * np.sin(ang), np.sin(az) * np.sin(ang), np.cos(ang)], 1); T.append(d); P.append(P[-1] + d * (L / segs)[:, None])
    T.append(T[-1]); P, T = np.stack(P, 1), np.stack(T, 1); side = unit(np.cross(T, np.stack([np.cos(th), np.sin(th), 0.3 + 0 * th], 1)[:, None] + G.normal(0, 0.35, (n, 1, 3)))); w = width * G.uniform(0.7, 1.2, n)[:, None] * np.array([0.75 + 0.5 * x if x < 0.35 else (1 - x) ** 0.7 * 1.22 for x in s])[None]; w[:, -1] = 0
    A, B = P - side * w[..., None] / 2, P + side * w[..., None] / 2; V = np.stack([A, B], 2); N = unit(np.cross(side, T)); N = np.where(N[..., 2:3] < 0, -N, N); N = unit(N + UP * 0.35); k = np.array(strips)[G.integers(0, len(strips), n)]; u0, u1 = (k + 0.06) / 8, (k + 0.94) / 8; idx = lambda i, j, e: i * (segs + 1) * 2 + j * 2 + e; i = np.arange(n); VV = V.reshape(-1, 3)
    for j in range(segs):
        v0, v1 = s[j] * 0.99 + 0.005, s[j + 1] * 0.99 + 0.005; um = (u0 + u1) / 2
        if j < segs - 1: F = np.stack([idx(i, j, 0), idx(i, j, 1), idx(i, j + 1, 1), idx(i, j + 1, 0)], 1); UV = np.stack([np.stack([u0, 0 * u0 + v0], 1), np.stack([u1, 0 * u0 + v0], 1), np.stack([u1, 0 * u0 + v1], 1), np.stack([u0, 0 * u0 + v1], 1)], 1); NN = N[:, [j, j, j + 1, j + 1]]
        else: F = np.stack([idx(i, j, 0), idx(i, j, 1), idx(i, j + 1, 0)], 1); UV = np.stack([np.stack([u0, 0 * u0 + v0], 1), np.stack([u1, 0 * u0 + v0], 1), np.stack([um, 0 * u0 + v1], 1)], 1); NN = N[:, [j, j, j + 1]]
        F, UV, NN = agree(VV, F, UV, NN); keep = j == 0; M.add(VV if keep else np.zeros((0, 3)), F if keep else F - (len(VV)), UV, NN, ctx.mat(mat))

def dandelion(ctx, M, G, h):
    """Weed of every lawn: a flat rosette, some yellow heads on hollow stalks, one of them gone to seed."""
    blades(ctx, M, G, 15, 0.095, 0.010, 1.1, 0.0150, segs=3, lean=(1.6, 2.4), strips=(1, 2, 3)); k = int(G.integers(2, 5))
    for i in range(k):
        a = G.uniform(0, 6.28); d = unit(np.array([math.cos(a) * 0.22, math.sin(a) * 0.22, 1.0])); q = d * h * G.uniform(0.55, 1.0); seed = i == 1; tube(M, [[0, 0, -0.01], q * 0.5 + np.array([0.004, 0, 0]), q], [0.0018, 0.0016, 0.0015], ctx.mat("green_stem"), 5)
        if seed: N = np.array([[1.0, 0, 0], [0, 1.0, 0], [0.1, 0.1, 1.0]]); flat(M, np.repeat(q[None], 3, 0) + UP * 0.008, unit(N), 0.017, np.array([10, 11, 13]), ctx.mat("green_flowers"), G)
        else: flat(M, np.stack([q, q + UP * 0.004]), unit(np.stack([d, d + 0.12])), np.array([0.0165, 0.0115]), np.array([13, 13]), ctx.mat("green_flowers_yellow"), G)

def build(ctx, kind="boxwood", size=None, seed=0, lod=0, color="blue", poor=0.0, near=False):
    """near: lavender, salvia and daisy with real stalks, flowers and leaves (2000 to 4000 triangles) for beds beside a path. poor: 0 = healthy, 1 = the plant that does worse than its neighbours (brown side, few and faded flowers)."""
    G = rng("shrub", kind, seed); root = ctx.root("shrub_" + kind); M = Mesh(); h = size or {"boxwood": 0.62, "hydrangea": 1.0, "lavender": 0.55, "salvia": 0.60, "daisy": 0.62, "fountain": 0.85, "maiden": 1.55, "dandelion": 0.12, "column": 2.1}[kind]; k = 1 if lod == 0 else 0.45
    if kind == "boxwood": boxwood(ctx, M, G, h, lod, poor); ctx.col(root, (h * 0.75, h * 0.75, h * 0.9), (0, 0, h * 0.45))
    elif kind == "hydrangea": hydrangea(ctx, M, G, h, lod, color, poor); ctx.col(root, (h * 0.7, h * 0.7, h * 0.8), (0, 0, h * 0.4))
    elif near and kind == "lavender": fl.lavender(ctx, M, G, h, blades, poor)
    elif near and kind == "salvia": fl.salvia(ctx, M, G, h, poor)
    elif near and kind == "daisy": fl.daisy(ctx, M, G, h, poor)
    elif kind == "lavender": clump(ctx, M, G, h, [0, 1, 2, 3], h * 0.42, int(26 * k * (1 - 0.5 * poor)), 0.46, "green_flowers_old" if poor > 0.4 else "green_flowers")
    elif kind == "salvia": clump(ctx, M, G, h, [6, 7], h * 0.38, int(17 * k), 0.50, lean=0.46)
    elif kind == "daisy": clump(ctx, M, G, h, [14, 15], h * 0.45, int(17 * k), 0.60, lean=0.50)
    elif kind == "fountain": grass(ctx, M, G, h * 0.95, k, 520, 1.65, 0.0050, 4, (0.05, 0.80), 24)
    elif kind == "fescue": grass(ctx, M, G, h, k, 190, 1.30, 0.0030, 3, (0.05, 1.05), 0)
    elif kind == "maiden": grass(ctx, M, G, h, k, 430, 1.25, 0.0090, 5, (0.02, 0.55), 0)
    elif kind == "column": boxwood(ctx, M, G, h, lod, poor, 0.44, "green_yew_leaf"); ctx.col(root, (h * 0.32, h * 0.32, h * 0.9), (0, 0, h * 0.45))
    elif kind == "dandelion": dandelion(ctx, M, G, h)
    M.obj(kind, root); print(f"shrub {kind} {h}: {M.tris()} triangles"); return root
