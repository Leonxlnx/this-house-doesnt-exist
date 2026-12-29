"""Wool throw. kind: folded (color 0 plaid, 1 cream wool, 2 rust linen), heap (slid to the floor; seed picks one of two falls)."""
from garment_small_home_common import *
META = {"id": "blanket", "size": [0.48, 0.38, 0.11], "room": "f1_living"}
MATS = ["shm_plaid", "liv_wool_cream", "liv_linen_rust"]

def folded(ctx, k, root, m, **_):
    """One long strip that goes back and forth: the front shows the round folds, the sides the open layers."""
    r = k.r; W, D, n = 0.460, 0.360, 5; t = 0.0165; seg = []; z = GAP + t / 2 + 0.001; nx = 15; P = []; path = []
    for i in range(n):
        d0, d1 = -D / 2 + r.uniform(-0.007, 0.007), D / 2 + r.uniform(-0.009, 0.009); ys = np.linspace(d0, d1, 9); ys = ys if i % 2 == 0 else ys[::-1]; path += [(y, z) for y in ys]
        if i < n - 1: s = 1 if i % 2 == 0 else -1; ye = ys[-1]; path += [(ye + s * t * 0.62 * math.cos(a), z + t / 2 + t / 2 * math.sin(a)) for a in np.linspace(-1.1, 1.1, 5)]
        z += t * (1 - 0.02 * i)
    path = np.array(path); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); rows = []; us = np.linspace(-1, 1, nx)
    g = np.array([[(u * W / 2, y, zz) for u in us] for y, zz in path]); h = np.clip(g[..., 2] / z, 0, 1); a = g.reshape(-1, 3); wob = noise(a * [1, 1, 0] + k.seed, 8, k.seed).reshape(h.shape); g[..., 2] += 0.0085 * wob * h - 0.0065 * np.abs(g[..., 0] / (W / 2)) ** 5 * h; lay = (acc / D).astype(int); g[..., 0] *= 1 + 0.012 * np.array([math.sin(l * 2.7 + k.seed) for l in lay])[:, None]; g[..., 1] += 0.005 * noise(a * [1, 0.1, 3] + 4, 9, k.seed + 1).reshape(h.shape)
    uv = np.array([[(u * W / 2, q) for u in us] for q in acc]); o = sheet("wool", g, m, t=t * 0.86, uv=uv, angle=100); P.append(o)
    if m.name == "shm_plaid" or m.name == "liv_wool_cream":                         # fringe at the open end on top
        for e, s in ((len(path) - 1, 1 if n % 2 else -1),):
            fr = [hl.tube("f", [tuple(np.array([g[e][0][0] + (g[e][-1][0] - g[e][0][0]) * i / 45, g[e][7][1], g[e][min(nx - 1, i * nx // 46)][2]])), tuple(np.array([g[e][0][0] + (g[e][-1][0] - g[e][0][0]) * i / 45 + r.gauss(0, 0.003), g[e][7][1] + s * 0.018, g[e][min(nx - 1, i * nx // 46)][2] - 0.007])), tuple(np.array([g[e][0][0] + (g[e][-1][0] - g[e][0][0]) * i / 45 + r.gauss(0, 0.007), g[e][7][1] + s * 0.030, g[e][min(nx - 1, i * nx // 46)][2] - 0.026 - r.uniform(0, 0.012)]))], 0.0013, mat=m, n=4) for i in range(46)]; P += fr
    o = bake(hl.join(P, "blanket")); pose(o); center(o); join_at([o], "blanket", root); return k.prop(root, 1.05, "fabric", "blanket", "hull")

def heap(ctx, k, root, m, variant=None, **_):
    o = cloth(shape(f"throw_{(k.seed if variant is None else variant) % 2}"), "blanket", m, 2900, 0.0050, squash=0.85); pose(o); center(o); join_at([o], "blanket", root); return k.prop(root, 1.05, "fabric", "blanket", "hull")

def build(ctx, seed=0, kind="folded", color=None, **p): k = Kit(ctx, seed); return {"folded": folded, "heap": heap}[kind](ctx, k, ctx.root("blanket_" + kind), ctx.mat(MATS[(seed if color is None else color) % 3]), **p)
