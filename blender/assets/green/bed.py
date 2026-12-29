"""Planting bed: a low mound of dark shredded bark mulch, chips and splinters with real thickness in three sizes, a wavy edge with chips that lie on the lawn, a fringe of grass.
build(ctx, outline=[[x, y], ...], rise, seed, edge="grass"|None, border=True (a row of granite setts along the lawn, 10 cm wide and 6 cm high, no mulch beyond it), slope=[dz/dx, dz/dy], chips=pieces per square metre (300 where one stands beside it, 30 far away), spill=pieces per metre of edge)  outline counter-clockwise, metres, relative to the origin; closed. Origin: ground."""
import math
import numpy as np
import hl
from mathutils import noise
from mathutils.geometry import delaunay_2d_cdt
from green_common import UP, Mesh, rng, unit
from shrub import blades
META = {"id": "bed", "size": [3.0, 1.4, 0.07], "room": "ext_yard"}

def resample(P, step):
    P = np.asarray(P, float); out = []
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; k = max(1, int(round(np.linalg.norm(b - a) / step))); out += [a + (b - a) * j / k for j in range(k)]
    return np.array(out)
def smooth_ring(P, n):
    for _ in range(n): P = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    return P
def edge_distance(p, R):
    a, b = R, np.roll(R, -1, 0); ab = b - a; t = np.clip(((p[:, None] - a) * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1); return np.linalg.norm(p[:, None] - (a + ab * t[..., None]), axis=2).min(1)
def inside(p, R):
    a, b = R, np.roll(R, -1, 0); y = p[:, 1:2]; c = (a[:, 1] > y) != (b[:, 1] > y); x = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0]; return (c & (p[:, 0:1] < x)).sum(1) % 2 == 1

TONES = np.array([0, 1, 1, 1, 2, 2, 3, 3, 5, 5, 6, 7, 7, 4])          # columns of chips.jpg, the pale splinter (4) is rare
def pieces(K, G, p, mat, lie=0.12):
    """Bark chips at the points p: 60 % 1 to 3 cm, 30 % 3 to 6 cm, 10 % 6 to 10 cm, a few long fibres. Each is a splinter with a ridge, 3 to 9 mm thick, 6 triangles."""
    m = len(p); u = G.random(m); L = np.where(u < 0.60, G.uniform(0.010, 0.030, m), np.where(u < 0.90, G.uniform(0.030, 0.060, m), G.uniform(0.060, 0.100, m))); fib = G.random(m) < 0.06; L = np.where(fib, G.uniform(0.05, 0.11, m), L); W = np.where(fib, G.uniform(0.0025, 0.004, m), np.minimum(L * G.uniform(0.25, 0.60, m), G.uniform(0.010, 0.024, m))); H = np.where(fib, 0.0022, np.clip(W * G.uniform(0.25, 0.5, m), 0.003, 0.009))
    a = G.uniform(0, 6.28, m); d = unit(np.stack([np.cos(a), np.sin(a), G.normal(0, lie, m)], 1)); e = unit(np.cross(UP + G.normal(0, 0.18, (m, 3)), d)); n = np.cross(d, e); L, W, H = L[:, None], W[:, None], H[:, None]; c = p + UP * 0.35 * H; k1, k2, k3 = [G.uniform(0.55, 1.0, (m, 1)) for _ in range(3)]
    V = np.stack([c - d * L / 2 - e * W / 2 * k1, c + d * L / 2 * k3 - e * W / 2, c + d * L / 2 + e * W / 2 * k2, c - d * L / 2 * k3 + e * W / 2, c - d * L * 0.40 + n * H, c + d * L * 0.36 + n * H * k1 + e * W * 0.15], 1); q = np.arange(m) * 6; col = TONES[G.integers(0, len(TONES), m)] / 8.0; v = G.random(m); lv = L[:, 0] / 0.12
    uv = np.stack([np.stack([col + x / 8, v + y * lv], 1) for x, y in ((0.10, 0), (0.12, 1), (0.90, 1), (0.88, 0), (0.48, 0.1), (0.52, 0.86))], 1); N1, N2, N3, N4 = unit(-e * 0.8 + n), unit(e * 0.8 + n), unit(-d + n * 0.5), unit(d + n * 0.5)
    K.add(V.reshape(-1, 3), np.concatenate([np.stack([q, q + 1, q + 5, q + 4], 1), np.stack([q + 2, q + 3, q + 4, q + 5], 1)]), np.concatenate([uv[:, [0, 1, 5, 4]], uv[:, [2, 3, 4, 5]]]), np.concatenate([np.repeat(N1[:, None], 4, 1), np.repeat(N2[:, None], 4, 1)]), mat)
    K.add(np.zeros((0, 3)), np.concatenate([np.stack([q + 3, q, q + 4], 1), np.stack([q + 1, q + 2, q + 5], 1)]) - m * 6, np.concatenate([uv[:, [3, 0, 4]], uv[:, [1, 2, 5]]]), np.concatenate([np.repeat(N3[:, None], 3, 1), np.repeat(N4[:, None], 3, 1)]), mat)

def solid(ctx, root, R, top, slope):
    """What balls, pots and feet stand on: strips of 0.5 m across the long side of the bed, 0.15 m inside its edge, level with the mulch between the chips. Named soil: steps sound like it."""
    k = 0 if np.ptp(R[:, 0]) >= np.ptp(R[:, 1]) else 1; q = 1 - k; lo, hi = R[:, k].min() + 0.15, R[:, k].max() - 0.15; m = max(1, int(round((hi - lo) / 0.5))); st = (hi - lo) / m; A, B = R, np.roll(R, -1, 0); sx, sy = slope; T = 0.20
    def cuts(u):
        c = (A[:, k] > u) != (B[:, k] > u); return np.sort(A[c, q] + (B[c, q] - A[c, q]) * (u - A[c, k]) / (B[c, k] - A[c, k]))
    for i in range(m):
        u = lo + (i + 0.5) * st; C = [cuts(u + d) for d in (-st * 0.45, 0, st * 0.45)]
        if len({len(c) for c in C}) > 1: C = [C[1]]                     # a corner of the outline passes through this strip
        for j in range(0, len(C[0]) - 1, 2):
            a, b = max(c[j] for c in C) + 0.15, min(c[j + 1] for c in C) - 0.15
            if b - a < 0.12: continue
            v = (a + b) / 2; x, y = (u, v) if k == 0 else (v, u); n = np.array([-sx, -sy, 1.0]); n /= np.linalg.norm(n); p = np.array([x, y, x * sx + y * sy + top]) - n * T / 2
            o = ctx.col(root, (st + 0.002, b - a, T) if k == 0 else (b - a, st + 0.002, T), tuple(float(w) for w in p), (math.degrees(math.atan(sy)), -math.degrees(math.atan(sx)), 0)); o.name = "col_soil_bed"; ctx.hs(o, {"mat": "food_soft"})

def setts(M, G, ctx, A, B, up, slope, w=0.105, h=0.058, joint=0.007):
    """Granite setts in a row: A, B the two ends of the middle line of every stone (n, 2). Hand-split: no two alike, a rounded upper edge, 34 triangles each, no bottom. up: height of the soil under them is the plane `slope`."""
    n = len(A); d = B - A; L = np.linalg.norm(d, axis=1); d = d / L[:, None]; o = np.stack([d[:, 1], -d[:, 0]], 1); c = (A + B) / 2 + o * G.normal(0, 0.003, n)[:, None]; l = L / 2 - joint / 2; hw = w / 2 * G.uniform(0.93, 1.05, n); top = h * G.uniform(0.92, 1.08, n); z0 = c @ np.array(slope, float) + up; tl, tw = G.normal(0, 0.010, n), G.normal(0, 0.022, n)
    S = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float); J = 1 + G.uniform(-0.045, 0.02, (n, 4, 2)); R = []
    for lev, (ins, zz) in enumerate(((0.0, -0.07), (0.0, None), (0.0045, None), (0.013, None))):
        q = S[None] * np.stack([l, hw], 1)[:, None] * J - S[None] * ins; zt = np.full((n, 4), -0.07) if zz is not None else top[:, None] - (0.012, 0.0045, 0.0)[lev - 1] + q[..., 0] * tl[:, None] + q[..., 1] * tw[:, None]
        xy = c[:, None] + d[:, None] * q[..., :1] + o[:, None] * q[..., 1:]; R.append(np.concatenate([xy, (zt + z0[:, None])[..., None]], 2))
    V = np.stack(R, 1).reshape(-1, 3); k = np.arange(n)[:, None] * 16; F, N, U = [], [], []; off = G.uniform(0, 5, (n, 2))
    # the frame of a stone is right-handed with o to the right of d, so the corners run clockwise seen from above: faces are turned
    D3, O3 = np.concatenate([d, 0 * d[:, :1]], 1), np.concatenate([o, 0 * o[:, :1]], 1); side = np.stack([-O3, D3, O3, -D3], 1); up3 = np.array([0, 0, 1.0]); W = [(1.0, 0.0), (1.0, 0.0), (0.85, 0.5), (0.35, 0.94)]
    for a in range(3):
        for i in range(4):
            j = (i + 1) % 4; f = np.concatenate([k + a * 4 + j, k + a * 4 + i, k + a * 4 + 4 + i, k + a * 4 + 4 + j], 1); F.append(f); n0, n1 = [side[:, i] * W[a + e][0] + up3 * W[a + e][1] for e in (0, 1)]; N.append(np.stack([n0, n0, n1, n1], 1)); ln = L if i % 2 == 0 else np.full(n, w)
            U.append(np.stack([np.stack([ln, V[f[:, 0], 2]], 1), np.stack([0 * ln, V[f[:, 1], 2]], 1), np.stack([0 * ln, V[f[:, 2], 2]], 1), np.stack([ln, V[f[:, 3], 2]], 1)], 1) + off[:, None])
    f = np.concatenate([k + 15, k + 14, k + 13, k + 12], 1); F.append(f); N.append(np.repeat(np.repeat(up3[None, None], n, 0), 4, 1)); U.append((S[::-1][None] * np.stack([l, hw], 1)[:, None]) + off[:, None])
    F, N, U = np.concatenate(F), np.concatenate(N), np.concatenate(U); P = V[F]; bad = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N.mean(1)).sum(1) < 0; F[bad], N[bad], U[bad] = F[bad][:, ::-1], N[bad][:, ::-1], U[bad][:, ::-1]
    dark = np.tile(G.random(n) < 0.28, len(F) // n)
    for m, q in (("ext_ledge_grey", ~dark), ("ext_ledge_dark", dark)): M.add(V, F[q], U[q], unit(N[q]), ctx.mat(m))

def row(R, keep, step=0.205):
    """The outline cut into stones of about `step`, only where keep is true (one run or several). R (n, 2) closed."""
    n = len(R); A, B = [], []
    if keep.all(): runs = [np.concatenate([R, R[:1]])]
    else:
        s = next(i for i in range(n) if keep[i] and not keep[i - 1]); runs, cur = [], []
        for q in range(n):
            i = (s + q) % n
            if keep[i]: cur.append(R[i])
            elif cur: runs.append(np.array(cur)); cur = []
        if cur: runs.append(np.array(cur))
    for P in runs:
        if len(P) < 2: continue
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); k = max(1, int(round(L[-1] / step))); t = np.linspace(0, L[-1], k + 1); Q = np.stack([np.interp(t, L, P[:, a]) for a in (0, 1)], 1); A.append(Q[:-1]); B.append(Q[1:])
    return np.concatenate(A), np.concatenate(B)

def build(ctx, outline=((-1.5, -0.7), (1.5, -0.7), (1.5, 0.7), (-1.5, 0.7)), rise=0.065, seed=0, edge="grass", slope=(0, 0), chips=120, round_=3, wall=(), spill=14, border=False):
    """wall: numbers of outline edges that touch a building (no grass there)."""
    G = rng("bed", seed); root = ctx.root("bed"); R = smooth_ring(resample(outline, 0.13), round_); O = np.asarray(outline, float)
    def walls(p):          # distance to the building or fence
        d = np.full(len(p), 9.0)
        for w in wall: a, b_ = O[w], O[(w + 1) % len(O)]; ab = b_ - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); d = np.minimum(d, np.linalg.norm(p - (a + ab * t[:, None]), axis=1))
        return d
    tn = np.roll(R, -1, 0) - np.roll(R, 1, 0); on = unit(np.stack([tn[:, 1], -tn[:, 0]], 1)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]); wob = (0.0 if border else 1.0) * (0.022 * np.sin(l * 7.3 + seed) + 0.018 * np.sin(l * 13.1 + 2 * seed) + G.normal(0, 0.010, len(R))); R = R + on * (wob * np.clip(walls(R) / 0.4, 0, 1))[:, None]; lo, hi = R.min(0), R.max(0); s = 0.23; g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], s), np.arange(lo[1], hi[1], s), indexing="ij"), 2).reshape(-1, 2); g = g + G.uniform(-0.03, 0.03, g.shape)
    g = g[inside(g, R)]; g = g[edge_distance(g, R) > 0.09]; n = len(R); P = np.concatenate([R, g]); V2, E, F, *_ = delaunay_2d_cdt([tuple(p) for p in P], [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6); V2 = np.array([tuple(v) for v in V2])
    def height(p):
        d = edge_distance(p, R); e = np.clip(d / 0.22, 0, 1); z = -0.030 + (rise + 0.030) * e * (2 - e); w = np.array([noise.noise((x * 1.3 + seed, y * 1.3, 0.3)) * 0.026 + noise.noise((x * 7, y * 7, seed)) * 0.012 for x, y in p]); return z + w * np.clip(d / 0.12, 0, 1) + p @ np.array(slope, float)
    Z = height(V2); V = np.concatenate([V2, Z[:, None]], 1); F = np.array([f for f in F if len(f) == 3]); T = V[F]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fl = N[:, 2] < 0; F[fl] = F[fl][:, ::-1]; N[fl] *= -1; VN = np.zeros_like(V); [np.add.at(VN, F[:, k], N) for k in range(3)]; VN = unit(VN); M = Mesh(); M.add(V, F, V2[F], VN[F], ctx.mat("green_mulch")); o = M.obj("bed", root); o["lm_planar"] = 1; solid(ctx, root, R, rise - 0.010, slope)
    if border:
        E2 = Mesh(); a_, b_ = row(R - on * 0.060, walls(R) > 0.10); setts(E2, G, ctx, a_, b_, 0.0, slope); E2.obj("setts", root)
    K = Mesh(); area = 0.5 * np.linalg.norm(N, axis=1).sum(); m = int(area * chips)
    if m:             # chips, heaped a little: every third lies on another one
        i = G.choice(len(F), m, p=np.linalg.norm(N, axis=1) / np.linalg.norm(N, axis=1).sum()); b = G.dirichlet((1, 1, 1), m); p = (V[F[i]] * b[..., None]).sum(1) + UP * (0.001 + 0.007 * (G.random(m) < 0.33))[:, None]; p = p[edge_distance(p[:, :2], R) > 0.150] if border else p; pieces(K, G, p, ctx.mat("green_mulch_chip"), 0.20); K.obj("chips", root)
    if edge == "grass":
        S = Mesh(); ks = int(len(R) * 0.13 * spill); i = G.integers(0, n, ks); tn = np.roll(R, -1, 0) - R; on = unit(np.stack([tn[:, 1], -tn[:, 0]], 1)); hot = 0.35 + 0.65 * (np.sin(np.arange(n) * 0.37 + seed) > 0.2); ok = G.random(ks) < hot[i]; i = i[ok]; ks = len(i); p2 = R[i] + tn[i] * G.random((ks, 1)) + on[i] * (np.abs(G.normal(0, 0.10, (ks, 1))) - 0.03)          # mulch that rain and birds carried over the edge
        p2 = p2[walls(p2) > 0.15]
        if len(p2) and not border: pieces(S, G, np.concatenate([p2, (p2 @ np.array(slope, float))[:, None] + 0.004], 1), ctx.mat("green_mulch_chip")); S.obj("spill", root)
        keep = walls(R) > 0.12
        A = R[keep]; tan = np.roll(R, -1, 0)[keep] - A; cen = R.mean(0); out = np.stack([tan[:, 1], -tan[:, 0]], 1); out = unit(out); D = Mesh(); fringe(ctx, D, G, A + out * (0.004 if border else 0.0), out, 0.13, slope); D.obj("fringe", root)
    return root

def fringe(ctx, M, G, A, out, step, slope, per=13, h=0.075):
    """Lawn grass that leans over the edge: short blades, denser than they look."""
    n = len(A) * per; i = np.repeat(np.arange(len(A)), per); t = np.stack([-out[i, 1], out[i, 0]], 1); p = A[i] + t * G.uniform(-step / 2, step / 2, (n, 1)) + out[i] * G.uniform(0.0, 0.10, (n, 1)); z = p @ np.array(slope, float) - 0.012; p = np.concatenate([p, z[:, None]], 1); a = G.uniform(0, 6.28, n); d = unit(np.stack([np.cos(a) * 0.5, np.sin(a) * 0.5, 0 * a + 1], 1) - 0.35 * np.concatenate([out[i], np.zeros((n, 1))], 1) * G.random((n, 1))); L = h * G.uniform(0.5, 1.15, n)[:, None]; w = unit(np.cross(d, G.normal(0, 1, (n, 3)))) * 0.0021; mid = p + d * L * 0.55; tip = p + d * L + np.stack([np.cos(a), np.sin(a), -0.3 + 0 * a], 1) * L * 0.35; V = np.stack([p - w, p + w, mid + w * 0.85, mid - w * 0.85, tip], 1).reshape(-1, 3); k = np.arange(n) * 5; c = G.integers(0, 7, n); u0, u1 = (c + 0.1) / 8, (c + 0.9) / 8; o = 0 * u0
    N = unit(UP * 0.8 + np.concatenate([-out[i], np.zeros((n, 1))], 1) * 0.2 + G.normal(0, 0.25, (n, 3))); M.add(V, np.stack([k, k + 1, k + 2, k + 3], 1), np.stack([np.stack([u0, o + 0.15], 1), np.stack([u1, o + 0.15], 1), np.stack([u1, o + 0.6], 1), np.stack([u0, o + 0.6], 1)], 1), np.repeat(N[:, None], 4, 1), ctx.mat("green_blade")); M.add(np.zeros((0, 3)), np.stack([k + 3, k + 2, k + 4], 1) - len(V), np.stack([np.stack([u0, o + 0.6], 1), np.stack([u1, o + 0.6], 1), np.stack([(u0 + u1) / 2, o + 0.97], 1)], 1), np.repeat(N[:, None], 3, 1), ctx.mat("green_blade"))
