"""Coir doormat with a dark border, trodden down in the middle, one corner no longer lies flat (seed decides which). w, d in m. stripe=False: plain."""
import math
import numpy as np
import hl
from st_common import Kit, noise, np_mesh
META = {"id": "doormat", "size": [0.75, 0.45, 0.018], "room": "f1_foyer"}

def build(ctx, w=0.75, d=0.45, stripe=True, seed=0, **_):
    root = ctx.root("doormat"); k = Kit(ctx, root, seed); r = np.random.default_rng(seed + 3); cx, cy = [(1, -1), (-1, -1), (1, 1), (-1, 1)][seed % 4]; st = [0.0, 0.034, 0.058] if stripe else [0.0]
    def cuts(L): a = [(-L / 2 + s) for s in st]; n = max(3, int((L - 2 * a[-1] - L) / -0.055 + 0.5)) if False else max(4, int((L - 2 * st[-1]) / 0.050)); return np.array(a[:-1] + list(np.linspace(-L / 2 + st[-1], L / 2 - st[-1], n + 1)) + [-q for q in a[:-1]][::-1])
    X, Y = cuts(w), cuts(d); nx, ny = len(X) - 1, len(Y) - 1
    def lift(P): q = np.clip((P[:, 0] * cx / w + P[:, 1] * cy / d - 0.62) / 0.38, 0, 1); return 0.016 * q ** 1.7
    def top(P): m = np.clip(1.15 - (P[:, 0] / (w * 0.33)) ** 2 - (P[:, 1] / (d * 0.36)) ** 2, 0, 1); return 0.0175 - 0.0042 * m + 0.0013 * noise(P, 16, seed) + 0.0008 * noise(P, 70, seed + 1) + lift(P)
    u, v = np.meshgrid(X, Y); G = np.stack([u.ravel(), v.ravel(), 0 * u.ravel()], 1); E = G.copy(); e = (np.abs(np.abs(G[:, 0]) - w / 2) < 1e-6) | (np.abs(np.abs(G[:, 1]) - d / 2) < 1e-6); E[e, :2] += 0.0022 * np.stack([noise(G[e], 40, 5), noise(G[e], 40, 6)], 1); T = E.copy(); T[:, 2] = top(G); T[e, 2] -= 0.0030; idx = lambda i, j: j * (nx + 1) + i
    for dark in ((0, 1) if stripe else (0,)):
        F = [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)) for j in range(ny) for i in range(nx) if (stripe and ((min(i, nx - 1 - i) == 1 and min(j, ny - 1 - j) >= 1) or (min(j, ny - 1 - j) == 1 and min(i, nx - 1 - i) >= 1))) == bool(dark)]
        used = sorted({q for f in F for q in f}); re = {q: n for n, q in enumerate(used)}; k.keep(np_mesh("p", T[used], [tuple(re[q] for q in f) for f in F], [(T[q][0], T[q][1]) for f in F for q in f], None, angle=60), "@ext_coir_dark" if dark else "@ext_coir", dens=0.3)
    rim = [idx(i, 0) for i in range(nx)] + [idx(nx, j) for j in range(ny)] + [idx(i, ny) for i in range(nx, 0, -1)] + [idx(0, j) for j in range(ny, 0, -1)]; V, F, UV = [], [], []; L = 0.0          # side: coir over a thin rubber back
    for n, q in enumerate(rim + rim[:1]): p = T[q]; L += np.linalg.norm(T[q] - T[rim[n - 1]]) if n else 0; V += [(p[0] * 1.002, p[1] * 1.002, lift(G[[q]])[0] + 0.0022), tuple(p)]; UV += [(L, 0), (L, 0.014)]
    m = len(rim); F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m)]; k.keep(np_mesh("p", V, F, [UV[q] for f in F for q in f], None, angle=60), "@ext_coir", dens=0)
    B = G.copy(); B[:, 2] = lift(G); bv = [tuple(B[q] * [1.003, 1.003, 1]) for q in rim]; bt = [(x, y, z + 0.0024) for x, y, z in bv]; M = len(bv); F = [(i, (i + 1) % M, (i + 1) % M + M, i + M) for i in range(M)]; k.keep(np_mesh("p", bv + bt, F, [((bv + bt)[q][0], (bv + bt)[q][1]) for f in F for q in f], None, angle=60), "rubber", dens=0); F = [tuple(idx(i, j) for i, j in ((a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b))) for b in range(ny) for a in range(nx)]; k.keep(np_mesh("p", B, F, [(B[q][0], B[q][1]) for f in F for q in f], None), "rubber", dens=0)
    V, F, UV = [], [], []          # stray fibres at the rim and on the pile
    for i in range(340):
        a = r.random(); q = rim[int(a * M)]; q2 = rim[(int(a * M) + 1) % M]; p = T[q] + (T[q2] - T[q]) * r.random(); o = np.array([np.sign(p[0]) if abs(abs(p[0]) - w / 2) < 0.006 else 0, np.sign(p[1]) if abs(abs(p[1]) - d / 2) < 0.006 else 0, 0.0]); l = r.uniform(0.004, 0.012); t = np.array([-o[1], o[0], 0]); e2 = p + o * l + t * r.uniform(-0.006, 0.006) + [0, 0, r.uniform(-0.006, 0.003)]
        if i % 3 == 0: p = np.array([r.uniform(-0.48, 0.48) * w, r.uniform(-0.48, 0.48) * d, 0]); p[2] = top(p[None])[0] - 0.001; t = np.array([1, 0, 0]); e2 = p + [r.uniform(-0.007, 0.007), r.uniform(-0.007, 0.007), r.uniform(0.002, 0.006)]
        b = len(V); V += [tuple(p - t * 0.0005), tuple(p + t * 0.0005), tuple(e2)]; F += [(b, b + 1, b + 2), (b + 1, b, b + 2)]; UV += [(0.1 * a, 0), (0.1 * a + 0.004, 0), (0.1 * a, l)] * 2
    k.keep(np_mesh("p", V, F, UV, None, angle=180, normals=False), "@ext_coir", dens=0); k.col((w, d, 0.0135), (0, 0, 0.0072)); k.done(round(6.4 * w * d, 2), "fabric", "doormat", friction=1.1, restitution=0.0); return root
