"""Clipped cherry laurel hedge, one straight piece. build(ctx, length, height, depth, lod, seed, leaf)
Origin: ground, middle of the footprint, runs along X. Pieces of one hedge overlap by 5 cm. A dark twig core keeps it opaque, sprays of real leaves stand all round it.
The long side at local +Y is the back: at lod 0 it gets no single leaves (turn it to the fence).
lod 0: within 8 m (single glossy leaves along clipped shoots, about 3500 triangles per metre), 1: further away (400 per metre)."""
import math
import numpy as np
import hl
from green_common import PIECE, UP, Mesh, bark, cards, rng, sheets, tube, unit
META = {"id": "hedge", "size": [2.4, 0.8, 1.7], "room": "ext_yard"}

def skin(G, n, L, D, H, r, e=(1, 1)):
    """Points on a box with round upper edges, open below: position and outward normal."""
    a = np.array([L * H, L * H, D * H * e[0], D * H * e[1], L * D]); f = G.choice(5, n, p=a / a.sum()); u, v = G.uniform(-0.5, 0.5, n), G.random(n); P, N = np.zeros((n, 3)), np.zeros((n, 3))
    for k, (ax, s) in enumerate(((1, -1), (1, 1), (0, -1), (0, 1))):
        m = f == k; P[m, ax] = s * (D if ax else L) / 2; P[m, 1 - ax] = u[m] * (L if ax else D); P[m, 2] = v[m] * H; N[m, ax] = s
    m = f == 4; P[m] = np.stack([u[m] * L, (v[m] - 0.5) * D, np.full(m.sum(), H)], 1); N[m, 2] = 1; lim = np.array([L / 2 - r * e[1], D / 2 - r, H - r]); low = np.array([r * e[0] - L / 2, r - D / 2, r - H]); q = np.clip(P, low, lim); q[:, 2] = np.minimum(P[:, 2], H - r); d = P - q; k = np.linalg.norm(d, axis=1) > 1e-6; N[k] = unit(d[k]); return np.where(k[:, None], q + unit(d) * r, P), N

def build(ctx, length=2.4, height=1.7, depth=0.80, lod=0, seed=0, leaf="green_laurel_leaf", card=None, density=1.0, grown=1.0, ends=(1, 1), back=False):
    """ends: for the -X and the +X end, 1 = rounded and leafy, as a hedge that stops there, 0 = cut straight, the next piece goes on without a seam. back: single leaves on the +Y side too."""
    G = rng("hedge", seed, length); root = ctx.root("hedge"); M = Mesh(); size = card or (0.29, 0.36)[lod]; c = 0.20; L, D, H = length, depth, height
    # core: what one sees through the leaves is shade and twigs
    x, y, z = L / 2 - 0.15, D / 2 - c, H - c; V = np.array([[sx * (x if ends[sx > 0] else L / 2), sy * y, zz] for zz in (-0.05, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]); FN = np.array([[0, -1, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, 0, 1.0]])
    M.add(V, F, np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), (5, 1, 1)), np.repeat(FN[:, None], 4, 1), ctx.mat("green_core"))
    ph = G.uniform(0, 6.28, 3); bulge = lambda P: 0.055 * np.sin(P[:, 0] * 2.6 + ph[0]) * np.cos(P[:, 2] * 2.9 + ph[1]) + 0.030 * np.sin(P[:, 0] * 6.3 + P[:, 2] * 3.7 + ph[2]) - 0.05 * np.clip(0.35 - P[:, 2], 0, 1)          # nobody cuts a true plane; the foot is thin
    area = 2 * L * H + L * D + 2 * D * H; n = int(area * (62, 66)[lod] * density); P, N = skin(G, n, L, D, H, 0.20, ends); off = G.uniform(-0.17, 0.0 if lod == 0 else 0.02, n) - (0.035 if lod == 0 else 0); P = P + N * (bulge(P) + off)[:, None]
    side = np.cross(N, UP + G.normal(0, 0.01, 3)); t = unit(N * G.uniform(0.25, 0.95, (n, 1)) + UP * G.uniform(0.15, 0.95, (n, 1)) + side * G.normal(0, 0.55, (n, 1))); nn = unit(N * 0.75 + UP * 0.55 + G.normal(0, 0.45, (n, 3))); q = -off + 0.06 * (1 - np.clip(P[:, 2] / H, 0, 1)); r = G.random(n); s = size * G.uniform(0.75, 1.2, n)
    deep = np.argsort(np.argsort(q)) / n; lit = 0.30 if lod == 0 else 0.55; ce = np.where(deep < lit, (r * 8).astype(int), np.where(deep < 0.72, 8 + (r * 2).astype(int), 10 + (r * 2).astype(int)))
    p = P - t * (s * 0.80)[:, None]; p[:, 2] = np.maximum(p[:, 2], 0.0); cards(M, p, t, nn, s, ce, ctx.mat(leaf), G.uniform(0.10, 0.28, n), G.uniform(0, 0.18, n), N + UP * 0.35, 0.40, r < 0.5)
    if lod == 0:
        m = int(area * 27 * density); P, N = skin(G, m, L, D, H, 0.20, ends); k_ = (N[:, 1] < 0.55) | back; P, N = P[k_], N[k_]; m = len(P); P = P + N * (bulge(P) + G.uniform(-0.045, 0.012, m))[:, None]; side = np.cross(N, UP + G.normal(0, 0.01, 3)); d = unit(N * G.uniform(0.45, 1.0, (m, 1)) + UP * G.uniform(0.15, 0.80, (m, 1)) + side * G.normal(0, 0.42, (m, 1))); ln = G.uniform(0.13, 0.22, m); a = P - d * ln[:, None]
        k = 7; i = np.repeat(np.arange(m), k); j = np.tile(np.arange(k), m); f = (j + 0.6 + G.uniform(-0.2, 0.2, m * k)) / k; w1 = unit(np.cross(d, UP * 0.6 + N + 0.013)); w2 = np.cross(w1, d); g = (j % 2) * math.pi + G.normal(0, 0.38, m * k); v = w1[i] * np.cos(g)[:, None] + w2[i] * np.sin(g)[:, None] * 0.8; tip = j == k - 1; tt = unit(v * np.where(tip, 0.25, 0.95)[:, None] + d[i] * np.where(tip, 1.0, 0.72)[:, None] + G.normal(0, 0.12, (m * k, 3))); foot = a[i] + d[i] * (ln[i] * f)[:, None]; l = G.uniform(0.082, 0.132, m * k) * np.where(tip, 0.82, 1.0); up = unit(d[i] * 0.45 + N[i] * 0.45 + UP * 0.65 + G.normal(0, 0.22, (m * k, 3))); u = G.random(m * k); young = (G.random(m) < 0.10 + 0.20 * (N[:, 2] > 0.5))[i] & (f > 0.35)
        cell = np.where(young, PIECE["laurel_fresh"][0], np.where(u > 0.965, PIECE["laurel_old"][0], (u * 2).astype(int))); keep = G.random(m * k) > 0.07; short = np.where((G.random(m * k) < 0.03), 0.55, 1.0); sheets(M, foot[keep], tt[keep], up[keep], (l * short)[keep], cell[keep], ctx.mat("green_piece_laurel"), G.uniform(-0.055, 0.03, m * k)[keep], G.uniform(0.02, 0.20, m * k)[keep], 0.52)          # leaves stand to the left and right of the shoot in turn
        kt = int(L * D * 30); xt, yt = G.uniform(-0.48, 0.48, kt) * L, G.uniform(-0.40, 0.40, kt) * D
        for x0, y0 in zip(xt, yt): e = unit(np.array([G.normal(0, 0.25), G.normal(0, 0.25), 1.0])); zt = H + 0.05 * math.sin(x0 * 2.6 + ph[0]) * math.cos(H * 2.9 + ph[1]) - 0.055; tube(M, [[x0, y0, zt], [x0, y0, zt] + e * G.uniform(0.04, 0.075)], [0.0030, 0.0026], ctx.mat("green_twig_maple"), 4, cap=True)          # cut ends of twigs
    k = int(L * 7 * grown)
    if lod == 0 and k:                          # shoots since the last cut stick out at the top and here and there at the sides
        Q = rng("hedge-grown", seed, length); x_, y_ = Q.uniform(-0.48, 0.48, k) * L, Q.uniform(-0.42, 0.42, k) * D; s2 = Q.uniform(0.13, 0.25, k); t2 = unit(UP + Q.normal(0, 0.22, (k, 3))); p2 = np.stack([x_, y_, H - 0.045 - s2 * 0.55], 1); cards(M, p2, t2, unit(Q.normal(0, 1, (k, 3)) + UP * 0.2), s2, Q.integers(0, 8, k), ctx.mat(leaf), Q.uniform(0.05, 0.2, k), Q.uniform(0, 0.15, k), UP * np.ones((k, 1)), 0.5, Q.random(k) < 0.5)
    if lod == 0:                                # stems in the ground
        for i in range(max(2, int(L / 0.45))):
            x0 = -L / 2 + (i + 0.5) * L / max(2, int(L / 0.45)) + G.uniform(-0.05, 0.05)
            for k in range(3): a = G.uniform(0, 6.28); tube(M, [[x0, 0, -0.06], [x0 + 0.05 * math.cos(a), 0.05 * math.sin(a), 0.15], [x0 + 0.16 * math.cos(a), 0.20 * math.sin(a), 0.55]], [0.013, 0.011, 0.008], ctx.mat("green_twig_maple"), 5)
    M.obj("hedge", root); ctx.col(root, (L, D * 0.85, H), (0, 0, H / 2)); print(f"hedge {length} m lod {lod}: {M.tris()} triangles"); return root
