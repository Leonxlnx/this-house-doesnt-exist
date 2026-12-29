"""Bubble wrap: air in a clear film, 10 mm bubbles, some already popped. kind: sheet (torn piece, thrown down), roll (what is left of a roll, lies; upright=True stands)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise, np_mesh
META = {"id": "bubble_wrap", "size": [0.45, 0.40, 0.06], "room": "garage"}

def _film(k, fn, nu, nv, p=0.0140, pop=0.12, side=1, first=0):
    """Hexagonal field of bubbles on a surface fn(u, v) -> (n, 3) points, u and v in metres. Every bubble is a six-sided cap on the shared flat film."""
    r = np.random.default_rng(k.seed + 5); V, F, UV = [], [], []; U = np.arange(nu) * p; W = np.arange(nv) * p * 0.866; uu, vv = np.meshgrid(U, W); uu = uu + (np.arange(nv)[:, None] % 2) * p / 2; c = np.stack([uu.ravel(), vv.ravel()], 1); c = c[c[:, 0] >= first * p]; eps = 1e-4
    P = fn(c[:, 0], c[:, 1]); a = fn(c[:, 0] + eps, c[:, 1]) - P; b = fn(c[:, 0], c[:, 1] + eps) - P; N = np.cross(a, b); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; N *= side
    H = np.where(r.random(len(c)) < pop, 0.0004, 0.0036) * r.uniform(0.85, 1.05, len(c)); R = 0.0054; n = 6; rings = []
    for q, z in ((1.0, 0.0),):
        for j in range(n): t = 2 * math.pi * j / n; rings.append(fn(c[:, 0] + R * q * math.cos(t), c[:, 1] + R * q * math.sin(t)) + N * (H * z)[:, None])
    rings.append(P + N * H[:, None]); M = len(c); V = np.concatenate(rings); ix = lambda s, j, i: (s * n + j % n) * M + i
    for i in range(M):
        for j in range(n): F.append((ix(0, j, i), ix(0, j + 1, i), n * M + i))
    UV = [(0.01 * (v % 7), 0.01 * (v % 5)) for f in F for v in f]; k.keep(np_mesh("p", V, F, UV, None, angle=170, normals=False), "@dt_film", dens=0)
    gu, gv = max(4, nu // 2), max(4, nv // 2); u, v = np.meshgrid(np.linspace(-0.006, U[-1] + 0.010, gu + 1), np.linspace(-0.006, W[-1] + 0.006, gv + 1)); G = fn(u.ravel(), v.ravel()); F = [(j * (gu + 1) + i, j * (gu + 1) + i + 1, (j + 1) * (gu + 1) + i + 1, (j + 1) * (gu + 1) + i) for j in range(gv) for i in range(gu)]; k.keep(np_mesh("p", G, F, [(G[i][0], G[i][1]) for f in F for i in f], None, angle=170), "@dt_film", dens=0.4)

def sheet(k, w=0.36, d=0.30, **_):
    p = 0.0140; nu, nv = int(w / p), int(d / p / 0.866); s = k.seed
    def f(u, v):
        x, y = u - w / 2, v - d / 2; q = np.stack([x, y, 0 * x], 1); e = np.maximum(np.abs(x) / (w / 2), np.abs(y) / (d / 2)); z = 0.0035 + 0.022 * np.clip(noise(q, 7, s) + 0.15, 0, 1) + 0.006 * np.abs(noise(q, 17, s + 1)); c = np.clip((x * 0.8 + y * 0.6 - 0.150) / 0.06, 0, 1.6); z = z + 0.050 * (1 - np.cos(c * 1.2)) ; return np.stack([x - 0.020 * c ** 2, y - 0.015 * c ** 2, z], 1)
    _film(k, f, nu, nv); k.col((w * 0.92, d * 0.92, 0.020), (0, 0, 0.011)); k.done(0.020, "plastic", "bubble wrap", friction=0.5)

def roll(k, w=0.30, turns=3.0, upright=False, **_):
    p = 0.0140; r0, pitch = 0.034, 0.0062; L = 2 * math.pi * turns * (r0 + pitch * turns / 2); nu, nv = int(L / p), int(w / p / 0.866)
    def f(u, v): t = u / L * turns; r = r0 + pitch * t + 0.0010 * np.sin(5 * t); a = 2 * math.pi * t; tail = np.clip(t - (turns - 0.14), 0, 1) * 0.14; r = r + tail; return np.stack([r * np.cos(a), v - w / 2 + 0.0018 * np.sin(9 * t), r * np.sin(a)], 1)
    k.lathe("@cardboard", [(0.0310, 0), (0.0335, 0), (0.0335, w - 0.006), (0.0310, w - 0.006), (0.0310, 0)], (0, -w / 2 + 0.003, 0), (-90, 0, 0), n=28); _film(k, f, nu, nv, pop=0.05, first=int(nu * (1 - 1.15 / turns))); R = r0 + pitch * turns
    if upright: k.turn(Matrix.Rotation(math.radians(90), 4, "X"))
    k.done(0.16, "plastic", "roll of bubble wrap", collider="cylinder" if upright else "hull", rest="drop" if upright else "lie", friction=0.6)

build = assembler({"sheet": sheet, "roll": roll})
