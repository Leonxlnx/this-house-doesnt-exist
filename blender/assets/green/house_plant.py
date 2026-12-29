"""Plants for the rooms. build(ctx, kind, size, seed, pot_color, pot_kind, hang, glass)
kind: fiddle (fiddle leaf fig, 1.7 m, floor), monstera (0.95 m, floor), snake (0.85 m, floor or low table), pothos (small, trailing, shelf; hang = height of the hook above the foot of the pot: three cords and a ring), rubber (1.2 m), olive (1.45 m, floor, round loose crown on a bare stem), herb pots: basil, mint, rosemary, parsley (kitchen, props to pick up).
Origin: under the pot, in its middle. Leaves are real curved sheets: outline and veins come from the painted atlases green/house.png and house2.png (cook/lanes/C_tools/green_house_tex.mjs), herbs from green/bits.png and herbs.png."""
import math
import numpy as np
import hl
from green_common import PIECE, UP, Mesh, rng, small_leaves, tube, unit
META = {"id": "house_plant", "size": [0.9, 0.9, 1.7], "room": "f1_living"}
OUTLINE = {"fiddle": [[0, 0.05], [0.02, 0.24], [0.08, 0.42], [0.18, 0.50], [0.34, 0.47], [0.48, 0.60], [0.64, 0.86], [0.78, 0.98], [0.89, 0.88], [0.96, 0.58], [1, 0.06]], "monstera": [[0, 0.30], [0.02, 0.50], [0.07, 0.72], [0.15, 0.90], [0.30, 1.0], [0.48, 0.96], [0.66, 0.78], [0.82, 0.50], [0.94, 0.20], [1, 0.01]],
           "snake": [[0, 0.55], [0.15, 0.80], [0.45, 1.0], [0.72, 0.90], [0.88, 0.58], [0.96, 0.26], [1, 0.02]], "pothos": [[0, 0.26], [0.015, 0.45], [0.05, 0.72], [0.14, 0.94], [0.28, 1.0], [0.46, 0.90], [0.66, 0.66], [0.84, 0.36], [0.95, 0.12], [1, 0.01]], "elastica": [[0, 0.10], [0.035, 0.40], [0.12, 0.74], [0.28, 0.95], [0.46, 1.0], [0.64, 0.94], [0.80, 0.72], [0.90, 0.43], [0.955, 0.17], [1, 0.02]]}
FOOT = {"monstera": 0.135, "pothos": 0.07}                   # where the stalk meets the leaf, share of the length
HOUSE = ("green_house_leaf", "green_house_leaf2")             # cells 0 to 7 lie in house.png, 8 to 15 in house2.png

def leaf(M, ctx, shape, cell, foot, d, up, L, W, G, nu=6, nv=9, droop=0.5, cup=0.10, wave=0.02, twist=0.0, strip=None, curl=0.0, vfold=0.0, roll=0.0, thick=0.0, mat=None):
    """One leaf: foot point, direction d at the foot, side that looks up, length L, full width W. It bends over by `droop` radians, folds up along the midrib by `cup` (round) and `vfold` (straight, tangent of the angle), its rim waves and rolls down by `roll`. thick: a second sheet below, for fleshy leaves."""
    T = np.array(OUTLINE[shape], float); f0 = FOOT.get(shape, 0.0); v = np.linspace(0, 1, nv + 1); v = v + 0.03 * np.sin(v * 2 * math.pi); w = np.interp(v, T[:, 0], T[:, 1]) * 1.06 + 0.012; u = np.linspace(-1, 1, nu + 1); d, n = unit(np.asarray(d, float)), np.asarray(up, float); n = unit(n - d * d.dot(n)); s0 = np.cross(d, n)
    ang = droop * (np.maximum(v - f0, 0)) ** 1.15 + curl * v ** 3; dir_ = d[None] * np.cos(ang)[:, None] - n[None] * np.sin(ang)[:, None]; nor = n[None] * np.cos(ang)[:, None] + d[None] * np.sin(ang)[:, None]; dv = np.diff(v, prepend=v[0]); C = np.cumsum(dir_ * (dv * L)[:, None], 0); k0 = np.array([np.interp(f0, v, C[:, k]) for k in range(3)]); C = C - k0 + np.asarray(foot, float); tw = twist * v; S = s0[None] * np.cos(tw)[:, None] + nor * np.sin(tw)[:, None]; nor = np.cross(S, dir_)
    ph, fq = G.uniform(0, 6.28), G.uniform(7, 11); X = (u[None] * w[:, None]) * W / 2; lift = (cup * W * u[None] ** 2 + vfold * W / 2 * np.abs(u[None])) * w[:, None] + wave * W * np.abs(u[None]) ** 2 * (np.sin(v[:, None] * fq + ph + (u[None] > 0) * 1.9) + 0.45 * np.sin(v[:, None] * fq * 2.3 + 2 * ph)) - roll * W * (np.maximum(np.abs(u[None]) - 0.6, 0) / 0.4) ** 2; P = C[:, None] + S[:, None] * X[..., None] + nor[:, None] * lift[..., None]
    c, r = cell % 4, (cell % 8) // 4; m = -1 if G.random() < 0.5 and strip is None else 1; g_ = u[None] * w[:, None] * 0.47 * m; U = (c + 0.5 + g_) / 4 if strip is None else (c + strip * 0.25 + 0.125 + g_ * 0.25) / 4
    Vv = 1 - (r + 1) / 2 + np.minimum(v, 1.0)[:, None] * 0.94 / 2 + 0 * U; du, dvv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = unit(np.cross(du, dvv)); N = np.where((N * nor[:, None]).sum(2, keepdims=True) < 0, -N, N); i, j = [x.ravel() for x in np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij")]; g = lambda a, b: a * (nu + 1) + b; F = np.stack([g(i, j), g(i, j + 1), g(i + 1, j + 1), g(i + 1, j)], 1); UV = np.stack([U, Vv], 2).reshape(-1, 2); mat = mat or ctx.mat(HOUSE[cell // 8]); M.add(P.reshape(-1, 3), F, UV[F], N.reshape(-1, 3)[F], mat)
    if thick: B = F[:, ::-1]; M.add((P - nor[:, None] * (thick * (1 - np.abs(u[None]) ** 3))[..., None] - 0).reshape(-1, 3), B, UV[B], -N.reshape(-1, 3)[B], mat)

def piece(M, mat, cell, foot, d, up, L, G, half=0.7, nu=4, nv=5, droop=0.4, dome=0.10, rim=0.0, ruffle=0.0, twist=0.0):
    """One leaf or spray out of an atlas whose pictures lie along the diagonal of the cell (bits.png, herbs.png) as a curved grid. half: how far the grid reaches to the sides (1 = whole square), dome: how high the blade bulges between midrib and rim, rim: how far the rim is curled down, ruffle: waves of the rim (all shares of the width)."""
    a = np.linspace(0, 1, nv + 1); hw = np.minimum(half * np.sqrt(np.sin(math.pi * np.clip(a, 0.004, 0.996))), 2 * np.minimum(a, 1 - a) + 0.004); t = np.linspace(-1, 1, nu + 1); h = L / 1.89; d, n = unit(np.asarray(d, float)), np.asarray(up, float); n = unit(n - d * d.dot(n)); s = np.cross(n, d); an = droop * a ** 1.3; di = d[None] * np.cos(an)[:, None] - n[None] * np.sin(an)[:, None]; no = n[None] * np.cos(an)[:, None] + d[None] * np.sin(an)[:, None]; C = np.asarray(foot, float) + np.cumsum(di * (np.diff(a, prepend=0.0) * 2 * h)[:, None], 0)
    S = s[None] * np.cos(twist * a)[:, None] + no * np.sin(twist * a)[:, None]; W = half * h * 2; b = hw[:, None] * t[None]; q = np.abs(t)[None]; ph = G.uniform(0, 6.28); z = W * (dome * (1 - (2 * q - 1) ** 2) * np.sin(math.pi * a)[:, None] - rim * np.maximum(q - 0.55, 0) ** 1.5 * 3.3 + ruffle * q ** 2 * np.sin(a[:, None] * 15 + ph + (t[None] > 0) * 2.2)); P = C[:, None] - S[:, None] * (b * h)[..., None] + no[:, None] * z[..., None]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N[0] = N[1]; N[-1] = N[-2]; N = unit(N); N = np.where((N * no[:, None]).sum(2, keepdims=True) < 0, -N, N); c, r = cell % 4, cell // 4; e = 0.003; k = (1 - 2 * e * 4) / 4; UV = np.stack([c / 4 + e + k * (a[:, None] + b / 2), 1 - (r + 1) / 4 + e + k * (a[:, None] - b / 2)], 2).reshape(-1, 2)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij")]; g = lambda x, y: x * (nu + 1) + y; F = np.stack([g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)], 1); V = P.reshape(-1, 3); fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); nn = N.reshape(-1, 3); F = np.where((fn * nn[F].mean(1)).sum(1, keepdims=True) < 0, F[:, ::-1], F); M.add(V, F, UV[F], nn[F], mat)

# ------------------------------------------------------------------ pots
def turned(M, prof, mat, n, uv, chip=None):
    """Turned body from a profile [(r, z), ...] that runs from the middle of the foot outside up and inside down. uv(angle 0..1, r, z) -> (u, v). chip: [(angle 0..1, depth, width)] broken places of the upper rim."""
    p = np.array(prof, float); d = np.diff(p, axis=0); sn = unit(np.stack([d[:, 1], -d[:, 0]], 1)); a = np.arange(n + 1) / n; th = a * 2 * math.pi; top = p[:, 1].max(); Z = np.repeat(p[:, 1][:, None], n + 1, 1)
    for c, dep, wid in chip or (): q = np.abs((a - c + 0.5) % 1 - 0.5); Z = Z - np.where(p[:, 1][:, None] > top - 0.0045, dep * np.maximum(0, 1 - q / wid)[None], 0)
    V = np.stack([p[:, 0][:, None] * np.cos(th), p[:, 0][:, None] * np.sin(th), Z], 2); g = lambda k, i: k * (n + 1) + i
    for k in range(len(d)):
        n0 = sn[k] if k == 0 or sn[k - 1].dot(sn[k]) < 0.5 else unit(sn[k - 1] + sn[k]); n1 = sn[k] if k == len(d) - 1 or sn[k + 1].dot(sn[k]) < 0.5 else unit(sn[k + 1] + sn[k]); i = np.arange(n); NN = [np.stack([m[0] * np.cos(th), m[0] * np.sin(th), np.full(n + 1, m[1])], 1) for m in (n0, n1)]; Q = np.concatenate([V[k], V[k + 1]]); t = np.concatenate([np.stack(np.broadcast_arrays(*uv(a, p[k + e, 0], p[k + e, 1])), 1) for e in (0, 1)]); F = np.stack([i, i + 1, n + 1 + i + 1, n + 1 + i], 1); A = np.concatenate(NN)
        if p[k, 0] < 1e-6: F = F[:, [0, 2, 3]]
        elif p[k + 1, 0] < 1e-6: F = F[:, [0, 1, 2]]
        M.add(Q, F, t[F], A[F], mat)

def crumbs(M, G, mat, P, r):
    """Small lumps: soil on a saucer, on the sill."""
    O = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -0.6]], float); F = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]])
    for p, q in zip(P, r): V = O * G.uniform(0.6, 1.2, (6, 3)) * q; M.add(V + p + np.array([0, 0, q * 0.5]), F, (V[F][:, :, :2] + p[:2]) * 1.0, unit(V[F]), mat)

def clay_pot(ctx, root, r, h, G, soil=None, chips=2, saucer=True):
    """Used terracotta: lime bloom, damp foot, worn and chipped rim, a saucer with water rings, crumbs and a dropped leaf. soil: how far the soil lies below the rim."""
    M = Mesh(); t = max(0.005, r * 0.075); b = r * 0.70; rim = h * 0.24; z0 = 0.0045 if saucer else 0.0; soil = soil or max(0.018, h * 0.10); turn = G.uniform(0, 1); f1 = lambda a, r_, z_: (a + turn, np.full(len(a), np.clip((z_ - z0) / h, 0.004, 0.996)))
    p = [(0, 0.004), (b * 0.9, 0.004), (b * 0.94, 0), (b, 0.004), (r * 0.90, h - rim), (r * 0.975, h - rim + 0.0015), (r * 0.992, h - rim + 0.005), (r, h - 0.006), (r - 0.0015, h - 0.0015), (r - 0.0035, h), (r - t + 0.002, h), (r - t, h - 0.003), (r * 0.86 - t, h * 0.4)]; turned(M, [(a, z + z0) for a, z in p], ctx.mat("green_pot_clay"), 72 if r > 0.1 else 48, f1, [(G.random(), G.uniform(0.0018, 0.0040), G.uniform(0.010, 0.020)) for _ in range(chips)])
    if saucer:
        rs = b * 1.30; hs = max(0.012, h * 0.10); q = lambda a, r_, z_: (0.5 + 0.5 * min(r_ / rs, 1.0) * np.cos(a * 2 * math.pi) * 0.98, 0.5 + 0.5 * min(r_ / rs, 1.0) * np.sin(a * 2 * math.pi) * 0.98); turned(M, [(0, 0), (rs * 0.84, 0), (rs * 0.88, 0.0015), (rs, hs - 0.002), (rs - 0.0008, hs), (rs - 0.004, hs), (rs - 0.0055, hs - 0.0015), (rs * 0.83, 0.0044), (0, 0.0044)], ctx.mat("green_pot_saucer"), 64 if r > 0.1 else 44, q)
        a = G.uniform(0, 6.28, 7); R = G.uniform(b * 1.01, rs * 0.85, 7); crumbs(M, G, ctx.mat("liv_soil"), np.stack([R * np.cos(a), R * np.sin(a), 0 * a + 0.0048], 1), G.uniform(0.0007, 0.0017, 7)); a = G.uniform(0, 6.28); small_leaves(M, np.array([[b * 1.06 * math.cos(a), b * 1.06 * math.sin(a), 0.0075]]), np.array([[-math.sin(a), math.cos(a), 0.12]]), np.array([[0.1, 0, 1.0]]), np.array([0.019]), np.array([0.010]), G, ctx.mat("green_house_leaf_old"), None, cup=0.35)
    M.obj("pot", root); return z0 + h - soil, r - t - 0.0015

def soil_top(ctx, root, z, ri, r):
    s = hl.lathe("soil", [(0, z)] + [(x, z) for x in np.linspace(ri * 0.12, ri, 9)], mat=ctx.mat("liv_soil"), n=36)
    for v in s.data.vertices: q = math.hypot(v.co.x, v.co.y) / ri; v.co.z += (0.05 * hl.noise.noise(hl.Vector((v.co.x * 40, v.co.y * 40, 2))) + 0.035 * hl.noise.noise(hl.Vector((v.co.x * 110, v.co.y * 110, 5)))) * r * (1 - 0.5 * q) + 0.05 * r * (1 - q * q)
    return s

def pot(ctx, root, kind, r, h, color=None, G=None):
    """Round pot with a real wall, soil 1.5 to 4 cm below the rim. r at the rim. Returns the height of the soil and the inner radius."""
    if color in (None, "clay") and kind in ("clay", "taper"): z, ri = clay_pot(ctx, root, r, h, G or rng("pot", int(r * 1e4))); j = soil_top(ctx, root, z, ri, r); j.parent = root; j.matrix_parent_inverse = hl.Matrix.Identity(4); return z, ri
    K = {"concrete": "liv_concrete_pot", "white": "liv_ceramic_white", "black": "liv_ceramic_black", "clay": "liv_ceramic_clay", "raw": "liv_ceramic_raw", "blue": "liv_ceramic_blue", "green": "liv_ceramic_green"}; m = ctx.mat(K.get(color, K["white"])); t = max(0.005, r * 0.055); b = r * {"cylinder": 0.94, "taper": 0.74, "bowl": 0.62, "clay": 0.70}[kind]; z = h - max(0.018, h * 0.10); n = 72 if r > 0.1 else 48
    if kind == "clay": rim = h * 0.24; p = [(0, 0.004), (b * 0.9, 0.004), (b * 0.94, 0), (b, 0.004), (r * 0.90, h - rim), (r * 0.985, h - rim + 0.002), (r, h - rim + 0.006), (r, h - 0.003), (r - 0.002, h), (r - t + 0.001, h), (r - t, h - 0.003), (r * 0.86 - t, h * 0.4), (0, h * 0.4)]
    elif kind == "bowl": p = [(0, 0.003), (b * 0.8, 0.003), (b * 0.85, 0), (b * 0.95, 0.004), (r * 0.86, h * 0.28), (r * 0.98, h * 0.60), (r, h * 0.82), (r * 0.985, h - 0.003), (r * 0.98 - 0.003, h), (r * 0.98 - t, h - 0.001), (r * 0.97 - t, h * 0.6), (0, h * 0.5)]
    else: p = [(0, 0.003), (b - 0.012, 0.003), (b - 0.008, 0), (b - 0.002, 0.002), (b, 0.008), (r, h - 0.004), (r - 0.0015, h - 0.001), (r - 0.004, h), (r - t, h), (r - t - 0.001, h - 0.003), (r - t - (r - b) * 0.3, h * 0.45), (0, h * 0.45)]
    ri = r - t - 0.0015; o = [hl.lathe("pot", p, mat=m, n=n), soil_top(ctx, root, z, ri, r)]
    if kind in ("clay", "taper"): rs = b * 1.28; o.append(hl.lathe("saucer", [(0, -0.0), (rs * 0.86, -0.0), (rs, h * 0.05 + 0.006), (rs - 0.003, h * 0.05 + 0.0075), (rs * 0.84, 0.0035), (0, 0.0035)], mat=m, n=n)); [q.data.transform(hl.Matrix.Translation((0, 0, 0.004))) for q in o[:2]]; z += 0.004
    j = hl.join(o, "pot"); j.parent = root; j.matrix_parent_inverse = hl.Matrix.Identity(4); return z, ri

def G2(k): return rng("house-extra", k)               # own numbers for additions, so that the plants keep their looks
def ring(G, i, a0=0.0): return a0 + i * 2.39996 + G.uniform(-0.25, 0.25)
def on(X, q, s): return np.array([np.interp(s, q, X[:, c]) for c in range(3)])
def out(b): return np.array([math.cos(b), math.sin(b), 0.0])

# ------------------------------------------------------------------ big plants
def fiddle(ctx, M, G, h, z, r):
    wood, old, st = ctx.mat("green_twig_maple"), ctx.mat("green_house_leaf_old"), ctx.mat("green_stem"); n = 2
    leaf(M, ctx, "fiddle", 0, np.array([-0.045, 0.02, z + 0.012]), np.array([0.8, 0.55, 0.05]), UP + 0, 0.125, 0.075, G2(0), 6, 8, 0.25, 0.22, 0.05, mat=old)          # a shrivelled leaf lies on the soil
    for t in range(n):
        H = h * (1.0, 0.74)[t] - z; k = 14; a = t * 2.9 + 0.6; q = np.linspace(0, 1, k); off = 0.035 * t + 0.012; X = np.stack([math.cos(a) * (off + 0.10 * q ** 1.4) + 0.018 * np.sin(q * 6 + a), math.sin(a) * (off + 0.10 * q ** 1.4) + 0.018 * np.cos(q * 5 + a), z - 0.03 + q * (H + 0.03) * 0.90], 1); tube(M, X, 0.0135 * (1 - 0.55 * q) * (1.0, 0.85)[t], wood, 10, (1, 1), wobble=lambda zz, th, rr: 1 + 0.05 * np.sin(th * 2 + zz * 23) + 0.05 * np.sin(zz * 190)); m = int((24, 17)[t] * h / 1.7)
        for i in range(m):
            s = 0.30 + 0.70 * (i / (m - 1)) ** 0.85; p = on(X, q, s); o = out(ring(G, i, a)); el = 0.25 + 1.0 * s ** 3 + G.uniform(-0.15, 0.2); d = o * math.cos(el) + UP * math.sin(el); L = (0.345 - 0.05 * abs(s - 0.6) - (0.14 if s > 0.96 else 0)) * G.uniform(0.78, 1.12) * (h / 1.7) ** 0.4; e = p + d * 0.038; tube(M, [p, p + d * 0.02, e], [0.0040, 0.0032, 0.0029], st, 6)
            leaf(M, ctx, "fiddle", (0, 1, 13)[int(G.integers(0, 3))], e, d, UP + o * 0.15 + G.normal(0, 0.12, 3), L, L * 0.66, G, 8, 12, G.uniform(0.45, 1.05) * (1 - 0.4 * s), 0.06, 0.042, G.normal(0, 0.15), mat=old if t == 0 and i == 1 else None)
        tip = on(X, q, 1.0); tube(M, [tip - UP * 0.004, tip + UP * 0.02, tip + UP * 0.045 + out(a) * 0.004], [0.0055, 0.0042, 0.0006], ctx.mat("green_sheath_brown"), 7)          # brown bud scale

def monstera(ctx, M, G, h, z, r):
    """A short green stem that leans, stalks at several heights with a sheath at the foot and a knee below the blade, old leaves with slits and holes, two young ones without, three brown aerial roots."""
    st, wood, old = ctx.mat("green_stem"), ctx.mat("green_twig_maple"), ctx.mat("green_house_leaf_old"); m = 14; q = np.linspace(0, 1, 9); S = np.stack([0.055 * q ** 1.5 + 0.006 * np.sin(q * 9), -0.030 * q + 0.008 * np.sin(q * 7), z - 0.02 + q * 0.26 * h], 1); tube(M, S, 0.0165 * (1 - 0.25 * q) * (1 + 0.10 * np.sin(q * 40)), ctx.mat("green_monstera_stem"), 11, (1, 1))
    young = {m - 1: 0.55, 7: 0.66}
    for i in range(m):
        s = i / (m - 1); b = ring(G, i, 0.4); o = out(b); p0 = on(S, q, 0.10 + 0.88 * s) - o * 0.004; reach = h * (0.47 - 0.24 * s) * G.uniform(0.82, 1.15); top = z + (h - z) * (0.40 + 0.54 * s) * G.uniform(0.92, 1.06); p3 = o * reach * 0.86 + UP * top; p1 = p0 + UP * (top - p0[2]) * 0.50 + o * 0.05; p2 = p3 - o * reach * 0.34 + UP * 0.05; t = np.linspace(0, 1, 13)[:, None]; X = (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3
        size = young.get(i); L = h * G.choice([0.28, 0.33, 0.39]) * G.uniform(0.94, 1.06) * (size or 1.0); d = unit(o * 0.95 + UP * (-0.60 + 0.65 * s) + G.normal(0, 0.10, 3)); e = X[-1] + unit(X[-1] - X[-2]) * 0.006 + d * 0.012; X = np.concatenate([X, [X[-1] + unit(X[-1] - X[-2] + d * 0.02) * 0.008, e]]); f = np.linspace(0, 1, len(X)); k = math.sqrt(size or 1.0); R = (0.0066 - 0.0036 * f ** 0.8) * k * (1 + 0.40 * np.exp(-((f / 0.22) ** 4))); R[-4:-1] *= (1.10, 1.32, 1.22)
        tube(M, X, R, st, 9, wobble=lambda zz, th, rr: 1 - 0.16 * np.exp(-((np.angle(np.exp(1j * (th - 1.5))) / 0.5) ** 2))); leaf(M, ctx, "monstera", 10 if size else (2, 3, 15)[int(G.integers(0, 3))], e, d, UP + o * 0.45, L, L * G.uniform(0.84, 0.95), G, 8, 12, G.uniform(0.35, 0.85), 0.045, 0.022, G.normal(0, 0.12), vfold=0.10, mat=old if i == 0 else None)
    g = G2(3)
    for i in range(3): b = 0.9 + i * 2.2; o = out(b); p = on(S, q, 0.35 + 0.22 * i); e = o * r * (0.45 + 0.2 * i); e[2] = z + 0.004; c = p + o * (0.05 + 0.02 * i) + UP * 0.012; t = np.linspace(0, 1, 9)[:, None]; X = (1 - t) ** 2 * p + 2 * t * (1 - t) * c + t * t * e + g.normal(0, 0.0022, (9, 3)) * (t * (1 - t) * 4); X = np.concatenate([X, [e - UP * 0.02]]); tube(M, X, np.linspace(0.0030, 0.0020, 10), wood, 6)

def snake(ctx, M, G, h, z, r):
    """Stiff fleshy blades, each turned round itself, every one with its own bands; one leans far out, one has a dry tip."""
    B = [(4, k) for k in range(4)] + [(11, k) for k in (1, 2, 3)] + [(14, k) for k in range(4)]; G_ = G.permutation(len(B))
    for i in range(15):
        q = math.sqrt((i + 0.3) / 15); o = out(ring(G, i)); L = (h - z) * (1.04 - 0.50 * q ** 2) * G.uniform(0.80, 1.05); far = i == 11; d = unit(UP + o * (0.36 if far else 0.05 + 0.16 * q) + G.normal(0, 0.025, 3)); f = unit(o + np.array([-o[1], o[0], 0]) * G.normal(0, 0.9)); c, k = (11, 0) if i == 8 else B[G_[i % len(B)]]
        leaf(M, ctx, "snake", c, o * r * 0.62 * q + np.array([0, 0, z - 0.012]), d, -f, L, G.uniform(0.052, 0.070), G, 4, 14, G.uniform(-0.10, 0.12), 0.24, 0.030, G.choice([-1, 1]) * G.uniform(0.35, 1.5), strip=k, thick=0.0042)

def pothos(ctx, M, G, h, z, r, hang=None):
    st = ctx.mat("green_stem")
    for i in range(12):
        o = out(ring(G, i)); low = i % 3 == 0; X = [o * 0.02 + np.array([0, 0, z - 0.01])]; d = unit(o * 0.55 + UP); n = 16 if low else 5 + i % 3; step = 0.034; like = G.choice([5, 6, 8, 9], p=[0.35, 0.30, 0.15, 0.20])          # a vine keeps its pattern, more or less
        for k in range(n):
            p = X[-1]; far = math.hypot(p[0], p[1]); g = 0.10 if far < r * 0.7 else 0.42; d = unit(d - UP * g + o * (0.22 if far < r + 0.02 else 0.0) + G.normal(0, 0.10, 3)); q = p + d * step; w = math.hypot(q[0], q[1])
            if q[2] < z + 0.03 and w < r + 0.022: q[:2] *= (r + 0.022) / max(w, 1e-3) if w > r * 0.75 else 1.0; q[2] = max(q[2], z + 0.016) if w <= r * 0.75 else q[2]
            q[2] = max(q[2], z - (0.52 if low else 0.2)); X.append(q)
        X = np.array(X); tube(M, X, np.linspace(0.0024, 0.0015, len(X)), st, 6)
        for k in range(1, len(X), 1 if not low else 2):
            sd = 1 if k % 2 else -1; t = unit(X[k] - X[k - 1]); o2 = unit(np.array([X[k][0], X[k][1], 0]) + 1e-6); c = unit(np.cross(t, o2) * sd * 0.9 + o2 * 0.75 + UP * (0.55 if not low or k < 4 else 0.15) + G.normal(0, 0.25, 3)); pt = X[k] + c * G.uniform(0.032, 0.070) * (1 - 0.3 * k / len(X)); e = unit(o2 * 0.65 - UP * (0.35 if not low else 0.9) + c * 0.4 + G.normal(0, 0.15, 3)); tube(M, [X[k], X[k] + (pt - X[k]) * 0.5 + UP * 0.005, pt, pt + e * 0.003], [0.0015, 0.0013, 0.0012, 0.0010], st, 5); L = G.uniform(0.060, 0.108) * (1 - 0.35 * k / len(X)); cell = int(like if G.random() < 0.55 else G.choice([5, 6, 8, 9]))
            leaf(M, ctx, "pothos", cell, pt, e, UP * 0.8 + o2 * 0.9, L, L * G.uniform(0.76, 0.88), G, 6, 8, G.uniform(0.2, 0.8), 0.03, 0.022, G.normal(0, 0.14), vfold=G.uniform(0.27, 0.55), curl=G.uniform(-0.2, 0.5), mat=ctx.mat("green_house_leaf_old") if (i * 5 + k * 3) % 29 == 4 else None)
    if hang:          # three cords from a ring below the belly of the pot to a small ring on the hook
        co = ctx.mat("green_cord"); a = np.linspace(0, 2 * math.pi, 41); zr = z - 0.055; tube(M, np.stack([np.cos(a) * r * 0.93, np.sin(a) * r * 0.93, 0 * a + zr], 1), np.full(41, 0.0019), co, 7); top = hang - 0.045
        for k in range(3):
            o = out(0.5 + k * 2.0944); t = np.linspace(0, 1, 9)[:, None]; X = np.concatenate([[o * r * 0.93 + UP * zr], [o * (r + 0.0025) + UP * (z - 0.02)], (o * (r + 0.003) + UP * (z + 0.018)) * (1 - t) + (o * 0.006 + UP * top) * t]); tube(M, X, np.full(len(X), 0.00175), co, 7); K = o * r * 0.93 + UP * zr; tube(M, [K + UP * 0.006, K, K - UP * 0.006, K - UP * 0.03 + o * 0.003], [0.0022, 0.0040, 0.0036, 0.0008], co, 7)
        b = np.linspace(0, 2 * math.pi, 25); tube(M, np.stack([0.011 * np.cos(b), 0 * b, top + 0.010 + 0.011 * np.sin(b)], 1), np.full(25, 0.0014), ctx.mat("metal_brass_aged"), 7); c = np.linspace(-1.35, math.pi, 16); X = np.stack([0 * c, 0.010 * np.cos(c), top + 0.0315 + 0.010 * np.sin(c)], 1); tube(M, np.concatenate([X, [[0, -0.010, hang - 0.008], [0, -0.004, hang], [0, -0.004, hang + 0.012]]]), np.full(19, 0.0017), ctx.mat("metal_brass_aged"), 7)          # ring and hook

def rubber(ctx, M, G, h, z, r):
    """Thick broad leaves, twice as long as wide, with a pale midrib and a rim that rolls down; a red brown rolled new leaf at every tip; leaf scars on the stems."""
    wood, st, red = ctx.mat("green_rubber_stem"), ctx.mat("green_stem"), ctx.mat("green_sheath_red")
    for t in range(3):
        H = (h - z) * (1, 0.8, 0.62)[t]; a = t * 2.1; q = np.linspace(0, 1, 22); X = np.stack([math.cos(a) * (0.02 + 0.08 * q ** 1.3) + 0.008 * np.sin(q * 7 + a), math.sin(a) * (0.02 + 0.08 * q ** 1.3) + 0.008 * np.cos(q * 6 + a), z - 0.02 + q * H * 0.92], 1); tube(M, X, 0.0118 * (1 - 0.52 * q) * (1 + 0.07 * np.cos(np.arange(22) * math.pi)), wood, 9, (1, 1)); m = int(11 * H / (h - z)) + 2
        for i in range(m): s = 0.20 + 0.78 * i / (m - 1); p = on(X, q, s); o = out(ring(G, i, a)); el = 0.50 + 0.65 * s ** 3 + G.normal(0, 0.12); d = o * math.cos(el) + UP * math.sin(el); L = G.uniform(0.185, 0.275) * (1 - 0.30 * s ** 6); e = p + d * G.uniform(0.035, 0.055); tube(M, [p, (p + e) / 2 + UP * 0.002, e], [0.0042, 0.0034, 0.0031], st, 7); leaf(M, ctx, "elastica", 12, e, d, UP + o * 0.1 + G.normal(0, 0.10, 3), L, L * G.uniform(0.46, 0.54), G, 8, 9, G.uniform(0.35, 0.95), 0.07, 0.008, G.normal(0, 0.10), roll=0.028, thick=0.0012)
        p = X[-1]; g = G.uniform(0.055, 0.115); d = unit(UP + out(a) * 0.35); v = np.linspace(0, 1, 8); tube(M, p + d * (v * g)[:, None] + out(a + 1.5) * (0.004 * np.sin(v * 3))[:, None], np.array([0.0035, 0.0052, 0.0056, 0.0052, 0.0044, 0.0032, 0.0018, 0.0004]) * (g / 0.09) ** 0.5, red, 8)

def olive(ctx, M, G, h, z, r):
    """Young olive as sold for the living room: thin grey stem with a slight bend, four to six limbs from one head, thin arching twigs, narrow leaves in opposite pairs, grey green above and silver below."""
    wood, st = ctx.mat("green_olive_wood"), ctx.mat("green_stem"); top, low, old = ctx.mat("green_olive_leaf"), ctx.mat("green_olive_under"), ctx.mat("green_house_leaf_old"); H = h - z; zf = z + H * 0.50; bend = G.uniform(0, 6.28); FT, D, U, L, W = [], [], [], [], []
    q = np.linspace(0, 1, 12); e = np.array([math.cos(bend), math.sin(bend), 0]); f = np.array([-e[1], e[0], 0]); X = e * (0.035 * np.sin(q * 3.4))[:, None] + f * (0.018 * np.sin(q * 5.2 + 1) - 0.018 * math.sin(1))[:, None] + UP * (z - 0.03 + q * (zf - z + 0.03))[:, None]
    tube(M, X, 0.0125 * (1 - 0.32 * q) + 0.005 * np.exp(-q * 14), wood, 12, (0.5, 0.5), wobble=lambda zz, th, rr: 1 + 0.06 * np.sin(th * 2 + zz * 21) + 0.04 * np.sin(th * 3 - zz * 34)); head = X[-1]
    for b_, zz in ((bend + 2.0, 0.62), (bend + 4.4, 0.80)): p = np.array([np.interp(zz, q, X[:, c]) for c in range(3)]); o = np.array([math.cos(b_), math.sin(b_), 0]); tube(M, [p, p + o * 0.013 + UP * 0.003], [0.0052, 0.0046], wood, 8, (0.5, 0.5), cap=True)          # stubs of cut side shoots
    def twig(p, d, n, thin):
        pts = [p]; d = unit(d); a0 = G.uniform(0, 3.14); step = G.uniform(0.015, 0.021)
        for k in range(n): d = unit(d + UP * (0.035 - 0.085 * (k / n) * (1 - abs(d[2]) * 0.4)) + G.normal(0, 0.045, 3)); pts.append(pts[-1] + d * step)
        pts = np.array(pts); tube(M, pts, np.linspace(thin, 0.0008, len(pts)), st if thin < 0.0019 else wood, 5, (0.5, 0.5))
        for k in range(2, len(pts)):
            t = unit(pts[k] - pts[k - 1]); s1 = unit(np.cross(t, UP + np.array([0.01, 0.02, 0]))); s2 = np.cross(s1, t); a = a0 + (k % 2) * 1.4 + G.normal(0, 0.18); s = s1 * math.cos(a) + s2 * math.sin(a); last = (k + 1) / len(pts)
            for sg in (-1, 1):
                if G.random() < 0.08 + 0.20 * (k < 5): continue          # some leaves are gone, more of them on the old wood
                c = unit(t * G.uniform(0.55, 1.0) + s * sg + UP * 0.12 + G.normal(0, 0.10, 3)); ln = G.uniform(0.042, 0.064) * (1 - 0.55 * max(0, last - 0.75) / 0.25); FT.append(pts[k] + c * 0.0025); D.append(c); U.append(t * 0.55 + UP * 0.55 + G.normal(0, 0.22, 3)); L.append(ln); W.append(ln * G.uniform(0.19, 0.25))
        t = unit(pts[-1] - pts[-2]); FT.append(pts[-1]); D.append(t); U.append(UP + t * 0.1 + G.normal(0, 0.2, 3)); L.append(0.024); W.append(0.005)
    m = 5 if h < 1.7 else 6
    for i in range(m):
        b = i * 2 * math.pi / m + G.uniform(-0.35, 0.35); o = np.array([math.cos(b), math.sin(b), 0]); el = G.uniform(0.75, 1.15) if i else 1.35; d = unit(o * math.cos(el) + UP * math.sin(el)); ln = H * 0.50 * (G.uniform(0.50, 0.78) if i else 0.80); k = 9; Y = [head - UP * 0.012 * (i % 3)]
        for j in range(k): d = unit(d + UP * 0.05 + G.normal(0, 0.07, 3)); Y.append(Y[-1] + d * ln / k)
        Y = np.array(Y); s = np.linspace(0, 1, k + 1); tube(M, Y, 0.0066 * (1 - 0.72 * s), wood, 7, (0.5, 0.5)); nt = 8
        for j in range(nt):
            a = 0.22 + 0.74 * j / (nt - 1) + G.uniform(-0.04, 0.04); p = np.array([np.interp(a, s, Y[:, c]) for c in range(3)]); g = ring(G, j, b); c = np.array([math.cos(g), math.sin(g), 0]); twig(p, c * 0.85 + o * 0.25 + d * 0.45 + UP * G.uniform(0.0, 0.5), int(G.integers(8, 15) * (1.0 - 0.25 * a) * (h / 1.45) ** 0.5), 0.0021)
        twig(Y[-1], d, int(G.integers(8, 12)), 0.0018)
    FT, D, U, L, W = [np.array(x) for x in (FT, D, U, L, W)]; small_leaves(M, FT, D, U, L, W, G, top, low, v=(0.0, 0.22, 0.62, 1.0))
    k = 7; a, e_ = G.uniform(0, 6.28, k), G.uniform(0, 6.28, k); q = r * G.uniform(0.25, 0.80, k); small_leaves(M, np.stack([q * np.cos(a), q * np.sin(a), z + 0.05 * r * (1 - (q / r) ** 2) + 0.005 + 0 * a], 1), np.stack([np.cos(e_), np.sin(e_), 0 * e_], 1), np.tile(UP, (k, 1)) + G.normal(0, 0.15, (k, 3)), G.uniform(0.04, 0.055, k), G.uniform(0.008, 0.011, k), G, old, None, droop=(-0.3, 0.3), cup=0.3)          # dropped leaves on the soil

# ------------------------------------------------------------------ herbs
def basil(ctx, M, G, H, z, r):
    """Few stems with gaps, crossed pairs of big bulging leaves, a rosette of small ones on top."""
    mat, st, old = ctx.mat("green_piece_herb"), ctx.mat("green_stem"), ctx.mat("green_herb_yellow"); c = PIECE["basil"][0]
    for i in range(11):
        f = math.sqrt((i + 0.4) / 11); o = out(ring(G, i)); h = H * (1.0 - 0.32 * f * f) * G.uniform(0.78, 1.04); q = np.linspace(0, 1, 6); X = o * r * (0.10 + 0.52 * f) + o * (0.045 * f * q ** 1.6)[:, None] + UP * (z - 0.012 + q * (h - 0.012))[:, None] + G.normal(0, 0.0016, (6, 3)); tube(M, X, np.linspace(0.0025, 0.0016, 6), st, 6); a = G.uniform(0, 3.14); s = G.uniform(0.26, 0.40); k = 0
        while s < 0.93:
            for sg in (0, math.pi):
                if s < 0.45 and G.random() < 0.35: continue          # low leaves have been picked
                e = out(a + sg + G.normal(0, 0.15)); p = on(X, q, s); L = (0.088 - 0.036 * (s - 0.5) ** 2 * 4) * G.uniform(0.78, 1.08); el = G.uniform(0.15, 0.55) + 0.4 * s; piece(M, old if s < 0.34 and G.random() < 0.3 else mat, c, p, e * math.cos(el) + UP * math.sin(el), UP + e * 0.25 + G.normal(0, 0.12, 3), L, G, 0.70, 4, 6, G.uniform(0.5, 1.15), G.uniform(0.09, 0.15), 0.05, 0.012, G.normal(0, 0.12))
            a += math.pi / 2 + G.normal(0, 0.12); s += G.uniform(0.15, 0.20) * 0.20 / H; k += 1
        for j in range(6): e = out(a + j * 1.5708 + (0.78 if j > 3 else 0)); el = 0.65 if j < 4 else 1.15; piece(M, mat, c, X[-1] - UP * 0.002 * (j < 4), e * math.cos(el) + UP * math.sin(el), UP + e * 0.1, (0.046 if j < 4 else 0.030) * G.uniform(0.85, 1.1), G, 0.70, 4, 5, 0.75, 0.14, 0.03, 0.0)

def mint(ctx, M, G, H, z, r):
    """Square stems, toothed and wrinkled leaves in crossed pairs, longer runners at the side."""
    mat, st = ctx.mat("green_herb_mint"), ctx.mat("green_mint_stem"); c = PIECE["mint"][0]
    for i in range(15):
        f = math.sqrt((i + 0.4) / 15); o = out(ring(G, i)); run = i in (9, 13); h = H * (1.0 - 0.25 * f * f) * G.uniform(0.72, 1.05); q = np.linspace(0, 1, 7); lean = 0.115 if run else 0.05 * f; X = o * r * (0.10 + 0.60 * f) + o * (lean * q ** 1.4)[:, None] + UP * (z - 0.012 + q * h - (0.10 * q ** 2.2 if run else 0))[:, None] + G.normal(0, 0.0022, (7, 3)); tube(M, X, np.linspace(0.0017, 0.0011, 7), st, 4); a = G.uniform(0, 3.14); s = G.uniform(0.18, 0.30)
        while s < 0.97:
            for sg in (0, math.pi): e = out(a + sg + G.normal(0, 0.15)); L = (0.054 - 0.024 * max(0, s - 0.6) / 0.4) * G.uniform(0.8, 1.12); el = G.uniform(0.0, 0.5) + 0.35 * s; piece(M, mat, c, on(X, q, s), e * math.cos(el) + UP * math.sin(el), UP + e * 0.2 + G.normal(0, 0.15, 3), L, G, 0.62, 4, 5, G.uniform(0.3, 0.8), 0.05, 0.02, 0.020, G.normal(0, 0.15))
            a += math.pi / 2 + G.normal(0, 0.12); s += G.uniform(0.085, 0.12) * 0.2 / H
        for j in range(4): e = out(a + j * 1.5708); piece(M, mat, c, X[-1], e * 0.6 + UP * 0.8, UP + e * 0.1, 0.022 * G.uniform(0.8, 1.2), G, 0.62, 2, 4, 0.5, 0.05)

def needles(M, G, p, d, up, L, W, mats, share):
    """Rosemary leaves: narrow, rims rolled down, four triangles each."""
    k = len(p); d = unit(d); n = unit(up - d * (up * d).sum(1, keepdims=True)); s = np.cross(d, n); L, W = L[:, None], W[:, None]; C = p + d * L * 0.5 + n * L * 0.05; V = np.stack([p, C + s * W / 2 - n * W * 0.4, C, C - s * W / 2 - n * W * 0.4, p + d * L + n * L * 0.02], 1); T = np.array([[0, 1, 2], [0, 2, 3], [1, 4, 2], [2, 4, 3]]); N = np.stack([n, unit(n + s * 0.9), n, unit(n - s * 0.9), n], 1); w = G.choice(len(mats), k, p=share)
    for i, m in enumerate(mats): b = np.nonzero(w == i)[0]; F = (np.arange(len(b))[:, None, None] * 5 + T[None]).reshape(-1, 3); nn = N[b].reshape(-1, 3); v = V[b].reshape(-1, 3); a = v[F]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); F = np.where((fn * nn[F].mean(1)).sum(1, keepdims=True) < 0, F[:, ::-1], F); M.add(v, F, np.zeros((len(F), 3, 2)), nn[F], m)

def rosemary(ctx, M, G, H, z, r):
    """Woody brown feet that fork, upright shoots with needles all around, pale undersides here and there."""
    wood, st = ctx.mat("green_twig_maple"), ctx.mat("green_rosemary_stem"); mats = [ctx.mat("green_needle_" + k) for k in ("dark", "mid", "pale")]
    for i in range(6):
        o = out(ring(G, i)); f = math.sqrt((i + 0.3) / 6); foot = o * r * 0.42 * f + UP * (z - 0.012); d = unit(UP + o * 0.34 * f + G.normal(0, 0.10, 3)); X = [foot]
        for _ in range(4): d = unit(d + G.normal(0, 0.16, 3) + UP * 0.10); X.append(X[-1] + d * H * 0.075)
        tube(M, X, np.linspace(0.0036, 0.0022, 5), wood, 7, (0.4, 0.4), wobble=lambda zz, th, rr: 1 + 0.12 * np.sin(th * 2 + zz * 160))
        for j in range(3 if i < 4 else 2):
            e = unit(d + out(ring(G, j, i)) * G.uniform(0.25, 0.50) + UP * 0.35); p = X[-1 - (j % 2)]; Y = [p]; n = 8; h = (H - (p[2] - z)) * G.uniform(0.66, 1.02) * (1 - 0.15 * f)
            for _ in range(n): e = unit(e + UP * 0.10 + G.normal(0, 0.05, 3)); Y.append(Y[-1] + e * h / n)
            Y = np.array(Y); q = np.linspace(0, 1, n + 1); tube(M, Y, np.linspace(0.0019, 0.0009, n + 1), st, 5); k = int(h * 620); s = np.sort(G.uniform(0.10, 1.0, k)); P = np.stack([np.interp(s, q, Y[:, c]) for c in range(3)], 1); t = unit(np.stack([np.interp(s, q, np.gradient(Y[:, c])) for c in range(3)], 1)); a = np.arange(k) * 2.4 + G.normal(0, 0.3, k); b1 = unit(np.cross(t, np.array([0.3, 1.0, 0.1]))); b2 = np.cross(t, b1); w = b1 * np.cos(a)[:, None] + b2 * np.sin(a)[:, None]
            op = (0.95 - 0.75 * np.maximum(0, s - 0.80) / 0.20)[:, None] * G.uniform(0.75, 1.2, (k, 1)); needles(M, G, P + w * 0.0010, w * op + t * 0.62, t * 0.8 + UP * 0.35 + G.normal(0, 0.15, (k, 3)), G.uniform(0.016, 0.029, k) * (1 - 0.45 * np.maximum(0, s - 0.85) / 0.15), G.uniform(0.0016, 0.0025, k), mats, (0.52, 0.36, 0.12))

def parsley(ctx, M, G, H, z, r):
    """Every stalk stands alone, bare for its outer 5 cm, with three curled sprays at its end; three stalks hang over the rim."""
    mat, old, st = ctx.mat("green_herb_leaf"), ctx.mat("green_herb_leaf_old"), ctx.mat("green_parsley_stem")
    for i in range(27):
        f = math.sqrt((i + 0.5) / 27); o = out(ring(G, i)); over = i in (17, 21, 25); h = H * (1 - 0.42 * f * f) * G.uniform(0.62, 1.06); t = np.linspace(0, 1, 7)[:, None]; p0 = o * r * 0.55 * f + UP * (z - 0.01); p1 = p0 + UP * h * 0.8 + o * 0.012; e = p0 + o * (0.012 + 0.075 * f) + UP * h
        if over: h = 0.055 + 0.02 * G.random(); p1 = p0 + UP * h * 2.0 + o * r * 0.7; e = o * (r + 0.050) + UP * (z - 0.018 + 0.02 * G.random())
        X = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * e; tube(M, X, np.linspace(0.0012, 0.0008, 7), st, 5); d = unit(X[-1] - X[-2]); side = unit(np.cross(d, UP + 0.01)); m = old if i in (11, 21) else mat
        for k, (w, back) in enumerate(((0, 0.0), (1, 0.014), (-1, 0.016), (1, 0.036), (-1, 0.040))): p = X[-1] - d * back; dd = unit(d * (0.75 if k else 1.0) + side * w * 1.1 + o * 0.45 + UP * 0.10 + G.normal(0, 0.12, 3)); piece(M, m, 12 + int(G.integers(0, 3)), p, dd, UP + o * 0.35 + G.normal(0, 0.22, 3), G.uniform(0.056, 0.082) * (0.85 if k < 3 and k else 0.70 if k else 1.0), G, 1.0, 4, 4, G.uniform(0.3, 1.0), G.uniform(0.02, 0.08), 0.03, 0.050, G.normal(0, 0.3))

HERB = {"basil": (basil, 0.27, ("clay", 0.060, 0.108, "clay"), 0.020), "mint": (mint, 0.25, ("clay", 0.060, 0.110, "clay"), 0.018), "rosemary": (rosemary, 0.31, ("cylinder", 0.051, 0.112, "blue"), None), "parsley": (parsley, 0.235, ("clay", 0.051, 0.092, "clay"), 0.016)}
BIG = {"fiddle": (fiddle, 1.70, ("cylinder", 0.165, 0.30, "white")), "monstera": (monstera, 0.95, ("cylinder", 0.140, 0.25, "raw")), "snake": (snake, 0.86, ("taper", 0.120, 0.22, "black")), "pothos": (pothos, 0.30, ("bowl", 0.078, 0.125, "white")), "rubber": (rubber, 1.15, ("taper", 0.135, 0.26, "clay")), "olive": (olive, 1.45, ("clay", 0.155, 0.27, "clay"))}
def build(ctx, kind="fiddle", size=None, seed=0, pot_color=None, pot_kind=None, hang=None, glass=None):
    """glass: [direction in degrees, distance]: a pane beside the pot, the leaves bend along it."""
    G = rng("house", kind, seed); root = ctx.root("plant_" + kind); M = Mesh()
    if kind in BIG:
        f, h, (pk, r, ph, col) = BIG[kind]; h = size or h; z, ri = pot(ctx, root, pot_kind or pk, r, ph, pot_color or col, rng("pot", kind, seed)); f(ctx, M, G, h, z, r, hang) if kind == "pothos" else f(ctx, M, G, h, z, ri)
        if kind == "pothos" and not hang: ctx.hs(root, {"prop": True, "mass": 1.2, "mat": "ceramic", "collider": "compound", "name": "pothos"}); ctx.col(root, (r * 1.7, r * 1.7, ph), (0, 0, ph / 2))
        else:
            ctx.col(root, (r * 1.8, r * 1.8, ph), (0, 0, ph / 2))
            if not hang: ctx.col(root, (0.12, 0.12, h * 0.6), (0, 0, ph + h * 0.3))
    else:
        f, h, (pk, r, ph, col), deep = HERB[kind]; h = size or h; g = rng("pot", kind, seed)
        if pot_kind or pot_color or col != "clay": z, ri = pot(ctx, root, pot_kind or pk, r, ph, pot_color or col, g)
        else: z, ri = clay_pot(ctx, root, r, ph, g, deep, 3 if kind == "parsley" else 1); j = soil_top(ctx, root, z, ri, r); j.parent = root; j.matrix_parent_inverse = hl.Matrix.Identity(4)
        f(ctx, M, G, h - z, z, ri); [np.maximum(V[:, 2], 0.0015, out=V[:, 2]) for V in M.V]; ctx.hs(root, {"prop": True, "mass": 0.8, "mat": "ceramic", "collider": "compound", "name": f"{kind} in a pot"}); ctx.col(root, (r * 1.75, r * 1.75, ph), (0, 0, ph / 2 + 0.002))
    if glass:
        d = np.array([math.cos(math.radians(glass[0])), math.sin(math.radians(glass[0])), 0]); lim = glass[1]; k = lim * 0.60
        for V in M.V: q = V @ d; b = q > k; V[b] += ((k + (lim - k) * (1 - np.exp(-(q[b] - k) / (lim - k)))) - q[b])[:, None] * d
    M.obj("leaves", root); print(f"house plant {kind}: {M.tris()} triangles without the pot"); return root
