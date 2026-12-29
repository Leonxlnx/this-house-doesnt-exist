"""Lavender, salvia and shasta daisy for places where one can stand beside them: every stalk, flower and leaf is a real sheet or tube. The card versions in shrub.py stay for everything that is further away than about 3 m.
Used by shrub.py: build(..., near=True)."""
import math
import numpy as np
from green_common import UP, small_leaves, tube, unit

def stalks(G, n, R, h, lean, segs=3, low=0.78, wave=0.05):
    """n thin stalks out of a clump of radius R, the outer ones lean out and straighten a little. Returns points (n, segs+1, 3) and the direction at the top."""
    k = np.arange(n) + 0.5; q = np.sqrt(k / n); th = k * 2.39996 + G.uniform(0, 6.28) + G.normal(0, 0.25, n); o = np.stack([np.cos(th), np.sin(th), 0 * th], 1); a0 = q * lean * G.uniform(0.75, 1.3, n) + G.normal(0, 0.05, n); L = h * G.uniform(low, 1.06, n) / np.maximum(np.cos(a0 * 0.8), 0.6) * (1 - 0.10 * q); P = [o * (R * q)[:, None] + UP * -0.012]
    side = np.stack([-o[:, 1], o[:, 0], 0 * th], 1) * G.normal(0, wave, n)[:, None]; T = []
    for i in range(segs): a = a0 * (1.15 - 0.45 * i / max(1, segs - 1)); T.append(unit(o * np.sin(a)[:, None] + UP * np.cos(a)[:, None] + side * (i - 0.5))); P.append(P[-1] + T[-1] * (L / segs)[:, None])
    return np.stack(P, 1), T[-1], o

def buds(M, p, d, n, L, W, mat, cell, G):
    """Small pointed buds: a rhombus each, folded a little, painted with a spot of the flower atlas. p foot, d direction, n side that is seen."""
    k = len(p); d = unit(d); n = unit(n - d * (n * d).sum(1, keepdims=True)); s = np.cross(d, n); L, W = L[:, None], W[:, None]; V = np.stack([p, p + d * L * 0.48 + s * W / 2, p + d * L, p + d * L * 0.48 - s * W / 2], 1); c, r = cell % 4, cell // 4
    cu, cv = c + 0.5 + G.uniform(-0.20, 0.20, k), r + 0.5 + G.uniform(-0.20, 0.20, k); e = 0.05; uv = np.stack([np.stack([cu + x, cv + y], 1) for x, y in ((0, e), (e, 0), (0, -e), (-e, 0))], 1) / 4; uv[..., 1] = 1 - uv[..., 1]
    N = np.stack([unit(n - d * 0.35), unit(n + s * 0.7), unit(n + d * 0.45), unit(n - s * 0.7)], 1); M.add(V.reshape(-1, 3), np.arange(k * 4).reshape(-1, 4), uv, N, mat)

def spike(p, t, G, length, rings, per, r, gap, taper):
    """Places of the buds of one flower spike: rings round the axis t, one ring sits apart below the others. Returns foot, direction, outward, size factor."""
    a = unit(np.cross(t, [0.31, 0.83, 0.21])); b = np.cross(t, a); z = np.linspace(0, 1, rings); z = np.concatenate([[-gap], z]) if gap else z; F, D, O, S = [], [], [], []
    for i, x in enumerate(z):
        m = per if x < 0.85 else max(3, per - 2); th = np.arange(m) * 2 * math.pi / m + i * 0.9 + G.normal(0, 0.15, m); o = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; f = 1 - taper * max(x, 0) ** 1.6; F.append(p + t * (x * length) + o * r * 0.35 * f); D.append(t * (0.70 + 0.7 * max(x, 0)) + o * 0.72); O.append(o + t * 0.1); S.append(np.full(m, f) * G.uniform(0.82, 1.15, m))
    return [np.concatenate(x) for x in (F, D, O, S)]

def spikes(ctx, M, G, P, T, mats, cell, old, spec, bend=0.03):
    """Flower spikes on the stalks P (n,k,3). old: share of faded ones. spec: length, rings, buds in a ring, radius, bud length, bud width, gap, taper."""
    ln, rg, per, r, bl, bw, gap, taper = spec; new, dry = [], []
    for i in range(len(P)):
        t = unit(T[i] + G.normal(0, bend, 3)); f = G.uniform(0.70, 1.12); x = spike(P[i, -1], t, G, ln * f, max(3, int(round(rg * f))), per, r, gap if G.random() < 0.75 else 0, taper); (dry if G.random() < old else new).append(x); tube(M, [P[i, -1], P[i, -1] + t * ln * f * 0.96], [r * 0.22, r * 0.12], ctx.mat("green_stem"), 3)
    for L, m, s in ((new, mats[0], 1.0), (dry, mats[1], 0.80)):
        if L: F, D, O, S = [np.concatenate(x) for x in zip(*L)]; buds(M, F, D, O, bl * S * s, bw * S * s, ctx.mat(m), cell, G)

def lavender(ctx, M, G, h, blades, poor=0.0):
    """English lavender: a grey mound of needle leaves, thin bare stalks far above it, short spikes of 5 to 7 whorls."""
    blades(ctx, M, G, int(300 * (1 - 0.45 * poor)), h * 0.50, h * 0.30, 0.55, 0.0036, mat="green_lavender_leaf", segs=2, lean=(0.05, 1.45)); P, T, o = stalks(G, int(44 * (h / 0.5) * (1 - 0.6 * poor)), h * 0.24, h * 0.90, 0.62, low=0.72)
    for i in range(len(P)): tube(M, P[i], np.linspace(0.0010, 0.0007, P.shape[1]), ctx.mat("green_lavender_stem"), 3)
    spikes(ctx, M, G, P, T, ("green_lavender_bud", "green_flowers_old"), 12, 0.14 + 0.6 * poor, (0.040, 6, 5, 0.0046, 0.0092, 0.0062, 0.40, 0.30))
    k = int(14 + 22 * poor); q, a = h * 0.24 * np.sqrt(G.random(k)), G.uniform(0, 6.28, k)
    for i in range(k): d = unit(np.array([math.cos(a[i]) * 0.7, math.sin(a[i]) * 0.7, 1.0])); p = np.array([math.cos(a[i]) * q[i], math.sin(a[i]) * q[i], -0.01]); tube(M, [p, p + d * h * G.uniform(0.12, 0.26)], [0.0028, 0.0016], ctx.mat("green_twig_maple"), 3)          # woody foot

def salvia(ctx, M, G, h, poor=0.0):
    """Meadow sage: leafy clump of wrinkled narrow leaves, upright dark spikes a hand long."""
    n = int(18 * (h / 0.55) * (1 - 0.5 * poor)); P, T, o = stalks(G, n, h * 0.15, h * 0.72, 0.42, low=0.70)
    for i in range(n): tube(M, P[i], np.linspace(0.0022, 0.0015, P.shape[1]), ctx.mat("green_salvia_stem_dark"), 3)
    spikes(ctx, M, G, P, T, ("green_salvia_bud", "green_flowers_old"), 12, 0.16 + 0.5 * poor, (0.29 * h, 11, 7, 0.0058, 0.0094, 0.0064, 0.10, 0.50), bend=0.06); leafy(ctx, M, G, P, o, h, "green_salvia_leaf", int(84 * (1 - 0.4 * poor)), (0.055, 0.085), 0.30, h * 0.20, 0.42)

def leafy(ctx, M, G, P, o, h, mat, n, L, wide, R, top):
    """Leaves at the foot of the clump and, smaller, in pairs up the stalks."""
    a = G.uniform(0, 6.28, n); c = np.stack([np.cos(a), np.sin(a), 0 * a], 1); q = np.sqrt(G.random(n)); z = h * top * G.random(n) ** 1.2 * (1 - 0.55 * q); d = unit(c * (0.55 + 0.6 * q)[:, None] + UP * (0.95 - 0.55 * q)[:, None] + G.normal(0, 0.18, (n, 3))); l = G.uniform(*L, n); foot = c * (R * q)[:, None] + UP * (z + 0.006)[:, None]; F, D, U, S = [foot], [d], [UP - c * 0.35 + G.normal(0, 0.15, (n, 3))], [l]
    for s, f in ((0.30, 0.62), (0.55, 0.42)):
        k = np.arange(len(P)); x = s * (P.shape[1] - 1); j = int(x); p = P[k, j] * (1 - x + j) + P[k, min(j + 1, P.shape[1] - 1)] * (x - j); b = G.uniform(0, 6.28, len(P)); w = np.stack([np.cos(b), np.sin(b), 0 * b], 1)
        for sg in (-1, 1): F.append(p); D.append(unit(w * sg + UP * 0.75)); U.append(UP - w * sg * 0.3); S.append(np.full(len(P), L[0] * f) * G.uniform(0.8, 1.2, len(P)))
    F, D, U, S = [np.concatenate(x) for x in (F, D, U, S)]; small_leaves(M, F, D, U, S, S * wide * G.uniform(0.85, 1.15, len(S)), G, ctx.mat(mat), droop=(0.3, 1.1), cup=0.12, v=(0.0, 0.24, 0.66, 1.0))

def daisy(ctx, M, G, h, poor=0.0):
    """Shasta daisy: single white heads of 6 to 7 cm on bare stalks, some buds, one or two that are over."""
    n = int(19 * (h / 0.55) * (1 - 0.5 * poor)); P, T, o = stalks(G, n, h * 0.17, h * 0.97, 0.48, low=0.70, wave=0.09); white, eye, old, st = ctx.mat("green_daisy_petal"), ctx.mat("green_daisy_eye"), ctx.mat("green_daisy_old"), ctx.mat("green_salvia_stem")
    for i in range(n): tube(M, P[i], np.linspace(0.0021, 0.0014, P.shape[1]), st, 3); u = G.random(); head(M, G, P[i, -1], unit(T[i] * 0.75 + UP * 0.35 + np.array([0.0, -0.45, 0.0]) + G.normal(0, 0.20, 3)), G.uniform(0.028, 0.035), 2 if u < 0.10 + 0.4 * poor else 1 if u < 0.24 else 0, white, eye, old, st)
    leafy(ctx, M, G, P, o, h, "green_daisy_leaf", int(92 * (1 - 0.4 * poor)), (0.070, 0.115), 0.17, h * 0.24, 0.40)

def head(M, G, p, w, R, state, white, eye, old, st):
    """One daisy: green cup, dome of tubular flowers, a ring of narrow petals of uneven length. state 0 open, 1 half open bud, 2 over: petals hang and are brown."""
    a = unit(np.cross(w, [0.31, 0.83, 0.21])); b = np.cross(w, a); re = R * (0.26, 0.20, 0.30)[state]; seg = 8; th = np.linspace(0, 2 * math.pi, seg + 1)
    def shell(prof, mat, up):          # rings (radius, height), from the rim to the middle
        ring = np.stack([p + w * z + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * r for r, z in prof]); nn = np.stack([unit((np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * nr + w * nz) for nr, nz in up]); i, j = [x.ravel() for x in np.meshgrid(np.arange(len(prof) - 1), np.arange(seg), indexing="ij")]; g = lambda x, y: x * (seg + 1) + y
        F = np.stack([g(i, j), g(i, j + 1), g(i + 1, j + 1), g(i + 1, j)], 1); uv = np.stack([np.repeat((th * re)[None], len(prof), 0), np.repeat(np.array([z for _, z in prof])[:, None], seg + 1, 1)], 2).reshape(-1, 2); M.add(ring.reshape(-1, 3), F, uv[F], nn.reshape(-1, 3)[F], mat)
    shell([(re, 0.001), (re * 0.86, re * 0.42), (re * 0.50, re * 0.66), (0.0001, re * 0.70)], old if state == 2 else eye, [(1, 0.25), (0.7, 0.7), (0.35, 1), (0, 1)]); shell([(0.0015, -re * 0.70), (re * 1.02, 0.001)], st, [(0.4, -1), (0.9, -0.4)])
    m = int(G.integers(20, 26)); t = np.arange(m) * 2 * math.pi / m + G.normal(0, 0.05, m); keep = G.random(m) > (0.03, 0.02, 0.35)[state]; t = t[keep]; m = len(t); c = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b; s = np.cross(w, c); tilt = (G.normal(0.10, 0.13, m), G.normal(1.10, 0.10, m), G.normal(-1.0, 0.3, m))[state]; L = (R - re) * G.uniform(0.86, 1.08, m) * (1, 0.75, 0.85)[state]; bw = 2 * math.pi * R * 0.62 / 23 * G.uniform(0.85, 1.15, m)
    if not m: return
    x = np.array([0.0, 0.62, 1.0]); wd = np.array([0.45, 1.0, 0.60]); sag = np.array([0.0, -0.02, -0.12]); d = c * np.cos(tilt)[:, None] + w * np.sin(tilt)[:, None]; n = w * np.cos(tilt)[:, None] - c * np.sin(tilt)[:, None]; C = p + c * re * 0.88 + w * 0.0015 + (np.arange(m) % 2)[:, None] * n * 0.0005
    Q = C[:, None] + d[:, None] * (x[None] * L[:, None])[..., None] + n[:, None] * (sag[None] * L[:, None])[..., None]; e = (wd[None] * bw[:, None] / 2)[..., None] * s[:, None]; V = np.stack([Q - e, Q + e], 2).reshape(-1, 3); g = lambda k, j, z: k * 6 + j * 2 + z; k, j = [y.ravel() for y in np.meshgrid(np.arange(m), np.arange(2), indexing="ij")]; F = np.stack([g(k, j, 0), g(k, j + 1, 0), g(k, j + 1, 1), g(k, j, 1)], 1)
    N = unit(np.stack([n[:, None] - s[:, None] * 0.25 + 0 * Q, n[:, None] + s[:, None] * 0.25 + 0 * Q], 2)).reshape(-1, 3); uv = np.stack([np.tile([0.0, 1.0], m * 3), np.repeat(np.tile(x, m), 2)], 1) * 0.02; M.add(V, F, uv[F], N[F], old if state == 2 else white)
