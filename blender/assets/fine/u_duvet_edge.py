"""The padded edge of the folded back end of a duvet (bedroom/bedding): in the simulation its rim lies 4 to 26 mm over the bed and one looked into a dark slit under it. A soft half round strip along the
whole rim, from its upper side down to the cloth below it, like the filled edge of a real duvet. Same origin as the bed (place it at the same spot with the same turn). size "king" | "queen", mat: the lining of that duvet."""
import sys
import numpy as np
import hl
if hl.ROOT + "/blender/assets/bedroom" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/bedroom")
from bed_common import join_at, np_mesh, simdata
META = {"id": "u_duvet_edge", "size": [1.90, 0.24, 0.45], "room": "f2_primary"}

def strip(size):
    """(columns, 7, 3) points of the cross sections along the rim, and the way along it."""
    d = simdata("bed_" + size); A, s1 = d["duvet_top"], float(d["meta"]["s1"]); k = int(np.argmin(np.abs(d["ss"] - (s1 - 0.05)))); G = A[:k]; Nn = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); Nn /= np.linalg.norm(Nn, axis=2, keepdims=True) + 1e-12
    low, nor = G.reshape(-1, 3), Nn.reshape(-1, 3); R = A[-1]; out = R - A[-4]; out /= np.linalg.norm(out, axis=1, keepdims=True); C, under = [], []
    for p, o in zip(R, out):
        i = np.argsort(((low - p) ** 2).sum(1))[:4]; w = 1 / (((low[i] - p) ** 2).sum(1) + 1e-6); w /= w.sum(); n = (nor[i] * w[:, None]).sum(0); n /= np.linalg.norm(n); q = (low[i] * w[:, None]).sum(0); h = float((p - q) @ n)
        if h < 0: n, h = -n, -h
        C.append((p, n, h, o - n * float(o @ n))); row = []
        for e in (-0.030, -0.010, 0.010, 0.030, 0.050):          # the cloth below was cut away in steps that look out before the rim: a patch under it
            x = p + (o - n * float(o @ n)) * e - n * h; i = np.argsort(((low - x) ** 2).sum(1))[:4]; w = 1 / (((low[i] - x) ** 2).sum(1) + 1e-6); w /= w.sum(); k2 = (nor[i] * w[:, None]).sum(0); k2 /= np.linalg.norm(k2); k2 = k2 if k2 @ n > 0 else -k2; row.append(x - k2 * (float((x - (low[i] * w[:, None]).sum(0)) @ k2) + 0.0018))
        under.append(row)
    h = np.array([c[2] for c in C]); h = np.max([np.roll(np.pad(h, 3, "edge"), j)[3:-3] for j in range(-3, 4)], 0); h = np.convolve(np.pad(h, 2, "edge"), np.array([1, 3, 4, 3, 1]) / 12, "valid")          # deep enough for the largest gap near by: the end is tucked into the cloth below, no slit stays open
    P = []
    for (p, n, _, o), g in zip(C, h):
        g = max(g, 0.004); o = o / (np.linalg.norm(o) + 1e-9); r = 0.42 * g + 0.0015
        P.append([p - o * 0.0080 + n * 0.0011, p + n * 0.0013 + o * 0.0008, p + o * r * 0.72 - n * g * 0.16, p + o * r - n * g * 0.46, p + o * r * 0.86 - n * g * 0.80, p + o * r * 0.55 - n * (g + 0.0020), p - o * 0.0020 - n * (g + 0.0070)])
    P = np.array(P); return P, np.array(under), np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))])

def _mesh(name, P, s, mat):
    """Quads over a lattice of points (n, m, 3), front side away from its hollow side or, when flat, up."""
    n, m = P.shape[:2]; arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 2], axis=0), axis=1))]); F, UV = [], []
    for i in range(n - 1):
        for j in range(m - 1): F.append([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1]); UV += [(s[i], arc[j]), (s[i + 1], arc[j]), (s[i + 1], arc[j + 1]), (s[i], arc[j + 1])]
    a, b, c = P[n // 2, 0], P[n // 2 + 1, 0], P[n // 2, 1]
    if np.cross(b - a, c - a)[2] < 0: F = [f[::-1] for f in F]; UV = [UV[q * 4 + e] for q in range(len(F)) for e in (3, 2, 1, 0)]
    return np_mesh(name, P.reshape(-1, 3), F, UV, mat, angle=80)

def build(ctx, seed=0, size="king", mat="bed_linen_oat", below="bed_linen_white"):
    root = ctx.root("u_duvet_edge"); P, U, s = strip(size); o = join_at([_mesh("duvet_edge", P, s, ctx.mat(mat)), _mesh("duvet_below", U, s, ctx.mat(below))], "duvet_edge", root)
    ctx.hs(root, {"soft": "bed", "name": "bed"}); ctx.hs(o, {"soft": "bed", "behavior": "seat", "name": "bed"}); return root
