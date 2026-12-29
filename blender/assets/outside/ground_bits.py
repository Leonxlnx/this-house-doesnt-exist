"""What an ordinary Saturday leaves on concrete. kind:
clippings   grass that the mower threw over the edge yesterday: runs = [[x0, y0, x1, y1, nx, ny, n], ...] along an edge of lawn (nx, ny: from the edge onto the concrete), clods = [[x, y], ...] where it fell out of the deck in one piece
ants        small hills of sand over a joint: hills = [[x, y, radius], ...]
damp        (walk: use damp of site_walk.py, which follows the tilted squares) water that a sprinkler or a dripping hose left: spots = [[x, y, length, width, degrees], ...] (damp.png by cook/lanes/C_tools/site_damp.mjs)
on = "walk" | "drive" | "patio" | "path": the surface that carries it. World metres, place at (0, 0, 0). build(ctx, kind, on, ..., seed)"""
import math
import numpy as np
import site_common as S
META = {"id": "ground_bits", "size": [1, 1, 0.02], "room": "ext_yard"}
# no square lies quite level: what must not sink in lies this much over the plan
SINK = {"walk": 0.0034, "drive": 0.0020, "patio": 0.0026, "path": 0.0030}
def top(on):
    return {"walk": lambda x, y: S.walk_z(np.abs(np.asarray(y, float) - S.MID)) + 0 * np.asarray(x, float), "drive": S.drive_z, "patio": lambda x, y: np.full(np.shape(x), S.PATIO_Z), "path": S.path_z}[on]

def scraps(M, P, G, lay):
    """Cut blades of 9 to 42 mm that lie flat, two triangles each: two of three are straw by now."""
    n = len(P); a = G.uniform(0, S.TAU, n); L = 0.009 + 0.033 * G.random(n) ** 1.5; w = G.uniform(0.0020, 0.0040, n); d = np.stack([np.cos(a), np.sin(a), G.normal(0, 0.08, n)], 1); s = np.stack([-np.sin(a), np.cos(a), G.normal(0, 0.22, n)], 1) * w[:, None] / 2; c = P + S.UP * lay[:, None]
    e0, e1 = c - d * L[:, None] / 2, c + d * L[:, None] / 2; low = np.minimum(np.minimum(e0[:, 2], e1[:, 2]) - np.abs(s[:, 2]) - P[:, 2], 0)[:, None] * S.UP; e0, e1 = e0 - low, e1 - low; V = np.stack([e0 - s, e0 + s, e1 + s * 0.45, e1 - s * 0.45], 1)
    k = G.integers(0, 8, n); u0, u1 = (k + 0.12) / 8, (k + 0.88) / 8; v = G.uniform(0, 0.4, n); Q = np.stack([np.stack([u0, v + 0.4], 1), np.stack([u1, v + 0.4], 1), np.stack([u1, v], 1), np.stack([u0, v], 1)], 1); N = np.repeat(S.unit(S.UP + G.normal(0, 0.18, (n, 3)))[:, None], 4, 1); dry = G.random(n) < 0.62
    for mat, ok in (("site_clip", dry), ("site_blade", ~dry)):
        j = np.flatnonzero(ok); m = np.arange(len(j)) * 4
        if len(j): M.add(V[j].reshape(-1, 3), [np.stack([m, m + 1, m + 2, m + 3], 1)[:, ::-1]], [Q[j]], mat, N=[N[j]])

def clippings(ctx, on="walk", runs=((0.6, -11.1, 2.4, -11.1, 0, -1, 80),), clods=(), seed=0):
    root = ctx.root("ground_clippings"); M = S.Mesh(); G = S.rng("clippings", on, seed); z = top(on); P, lay = [], []
    for x0, y0, x1, y1, nx, ny, n in runs:          # thrown in bursts, dense at the edge, thin after 20 cm
        n = int(n); m = max(3, int(math.hypot(x1 - x0, y1 - y0) / 0.75)); mid, w = G.random(m), G.gamma(0.7, 1.0, m); k = G.choice(m, n, p=w / w.sum()); L = math.hypot(x1 - x0, y1 - y0); far = G.uniform(0.02, 0.10, m)[k]; t = np.where(G.random(n) < 0.18, G.random(n), mid[k] + G.normal(0, 0.13, n) / L); o = 0.008 + G.gamma(1.05, 1.0, n) * far; ok = (t > 0) & (t < 1) & (o < 0.42); t, o = t[ok], o[ok]; x, y = x0 + (x1 - x0) * t + nx * o, y0 + (y1 - y0) * t + ny * o; P.append(np.stack([x, y, z(x, y) + SINK[on]], 1)); lay.append(np.zeros(len(x)))
    for x, y in clods:                       # 4 cm, matted, dry on top
        n = 120; r, a = 0.036 * G.random(n) ** 0.7, G.uniform(0, S.TAU, n); X, Y = x + r * np.cos(a) * 1.35, y + r * np.sin(a); P.append(np.stack([X, Y, z(X, Y) + SINK[on]], 1)); lay.append(np.clip(1 - (r / 0.034) ** 2, 0, 1) * 0.016 * G.random(n))
    scraps(M, np.concatenate(P), G, np.concatenate(lay)); S.obj(ctx, M, "clippings", root, shadow=False); return root

def ants(ctx, on="walk", hills=((1.5, -11.7, 0.02),), seed=0):
    root = ctx.root("ground_ants"); M = S.Mesh(); G = S.rng("ants", on, seed); z = top(on)
    for x, y, r in hills:
        p = G.uniform(0, 6.28, 3); h = r * 0.27; wob = lambda t: 1 + 0.10 * np.sin(t * 2 + p[0]) + 0.07 * np.sin(t * 3 + p[1]) + 0.05 * np.sin(t * 7 + p[2])
        M.lathe([(r * 1.35, -0.0006), (r * 1.12, 0.0011), (r * 0.80, h * 0.42), (r * 0.46, h * 0.86), (r * 0.27, h), (r * 0.15, h * 0.88), (0.0018, h * 0.35), (0.0, h * 0.30)], "site_sand", 26, M=S.move((x, y, float(z(x, y)) + SINK[on] * 0.55), rz=G.uniform(0, 360)), sharp=80, wobble=wob)
        n = 34; a, d = G.uniform(0, S.TAU, n), r * (1.2 + G.gamma(1.4, 0.33, n))
        for q, e in zip(a, d): s = G.uniform(0.0007, 0.0016); gx, gy = x + e * math.cos(q), y + e * math.sin(q); M.lathe([(s, -s * 0.5), (s * 0.8, s * 0.5), (0.0, s * 0.8)], "site_sand", 5, M=S.move((gx, gy, float(z(gx, gy)) + SINK[on] * 0.6), rz=G.uniform(0, 360)), sharp=80)          # grains that rolled away
    S.obj(ctx, M, "ants", root, shadow=False); return root

def damp(ctx, on="walk", spots=((1.5, -11.8, 2.6, 1.4, 0),), seed=0):
    root = ctx.root("ground_damp"); D = S.Mesh(); z = top(on); lift = {"walk": 0.0031, "drive": 0.0022, "patio": 0.0030, "path": 0.0028}[on]
    for x, y, l, w, r in spots:
        n, m = max(1, int(l / 0.4)), max(1, int(w / 0.4)); u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1), indexing="ij"); c, s = math.cos(math.radians(r)), math.sin(math.radians(r)); a, b = (u - 0.5) * l, (v - 0.5) * w; X, Y = x + a * c - b * s, y + a * s + b * c; D.patch(np.stack([X, Y, z(X, Y) + lift], 2), 0, "site_damp", grid=(1, 1))
    S.obj(ctx, D, "damp", root, shadow=False); return root

def build(ctx, kind="clippings", seed=0, **p): return {"clippings": clippings, "ants": ants, "damp": damp}[kind](ctx, seed=seed, **p)
