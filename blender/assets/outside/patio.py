"""Bluestone patio: random ashlar of four sizes on a 20 cm module, soldier course as a border that stands 15 mm over a riser of small blocks, sand joints. World metres: place at (0, 0, 0). build(ctx, seed)."""
import numpy as np
import site_common as S
META = {"id": "patio", "size": [10.2, 4.65, 0.2], "room": "ext_yard"}
SIZES = ((3, 2), (2, 3), (2, 2), (3, 3), (4, 3), (3, 4), (2, 4), (4, 2), (1, 2), (2, 1), (1, 1))

def fill(w, h, seed):
    """Random ashlar on w x h modules. Of 40 tries the one with the fewest small pieces, long joints and crosses wins."""
    best = None
    for t in range(40):
        G = S.rng("ashlar", seed, t); A = np.full((w, h), -1); P = []
        for j in range(h):
            for i in range(w):
                if A[i, j] >= 0: continue
                ok = [s for s in SIZES if i + s[0] <= w and j + s[1] <= h and (A[i:i + s[0], j:j + s[1]] < 0).all()]; big = [s for s in ok if min(s) > 1 and all(r != 1 for r in (h - j - s[1],)) and _free(A, i + s[0], j) != 1 and s != (P[-1][2:] if P else None)]; s = big[int(G.integers(len(big)))] if big else ok[0]; A[i:i + s[0], j:j + s[1]] = len(P); P.append((i, j, *s))
        X = A; cross = int(((X[1:, 1:] != X[:-1, 1:]) & (X[1:, :-1] != X[:-1, :-1]) & (X[1:, 1:] != X[1:, :-1]) & (X[:-1, 1:] != X[:-1, :-1])).sum()); score = cross + 3 * sum(min(p[2:]) == 1 for p in P)
        if best is None or score < best[0]: best = (score, P)
    return best[1]
def _free(A, i, j):
    n = 0
    while i + n < A.shape[0] and A[i + n, j] < 0: n += 1
    return n

def build(ctx, seed=0):
    root = ctx.root("patio"); M = S.Mesh(); G = S.rng("patio", seed); x0, x1, _, y1 = S.PATIO; y0 = y1 - 4.6; m = 0.2; g = 0.0022; flat = lambda x, y: np.full(np.shape(x), S.PATIO_Z); T = "abcacbadcab"
    def stone(a, b, c, d, r=0.004, skirt=0.022, ga=(1, 1, 1, 1)): M.slab(a + g * ga[0], b - g * ga[1], c + g * ga[2], d - g * ga[3], flat, "site_paver_" + T[int(G.integers(len(T)))], r=r, skirt=skirt, seed=int(G.integers(9999)), tilt=(G.normal(-0.0004, 0.0005), G.normal(0, 0.0014), G.normal(0, 0.0014)), across=bool(G.integers(2)))
    for i, j, w, h in fill(49, 22, seed): stone(x0 + m + i * m, x0 + m + (i + w) * m, y0 + j * m, y0 + (j + h) * m)
    rows = lambda a, b: np.concatenate([[a], a + np.cumsum(_course(G, b - a))])
    for a, b in (lambda r: zip(r[:-1], r[1:]))(rows(x0, x1)): stone(a, b, y1 - m, y1, 0.007, 0.05, (a > x0, b < x1 - 0.01, 1, 0))
    for X, k in ((x0, 0), (x1 - m, 1)):
        for a, b in (lambda r: zip(r[:-1], r[1:]))(rows(y0, y1 - m)): stone(X, X + m, a, b, 0.007, 0.05, (k, 1 - k, 1, 1))
    M.sheet(S.lines(x0 + 0.03, x1 - 0.03, 1.7), S.lines(y0 - 0.03, y1 - 0.03, 1.55), lambda x, y: np.full(np.shape(x), S.PATIO_Z - 0.0062), "site_sand"); S.obj(ctx, M, "patio", root, planar=True)
    R = S.Mesh(); q = 0.016; top, bot = S.PATIO_Z - 0.048, -0.365          # riser
    def course(a, b, f):
        for u, v in (lambda r: zip(r[:-1], r[1:]))(np.concatenate([[a], a + np.cumsum(_course(G, b - a, (0.22, 0.29, 0.35, 0.41)))])): c, s = f((u + v) / 2, v - u - 0.004); R.box((*s, top - bot), (*c, (top + bot) / 2), "site_paver_" + T[int(G.integers(len(T)))], 0.006, seed=int(G.integers(9999)))
    course(x0 + q, x1 - q, lambda c, w: ((c, y1 - q - 0.05), (w, 0.10 + G.uniform(-0.004, 0.004)))); course(y0, y1 - q - 0.10, lambda c, w: ((x0 + q + 0.05, c), (0.10, w))); course(y0, y1 - q - 0.10, lambda c, w: ((x1 - q - 0.05, c), (0.10, w))); d = lambda x, y: np.full(np.shape(x), -0.346); R.sheet(S.lines(x0 - 0.01, x1 + 0.01, 1.7), [y1 - 0.03, y1 + 0.006], d, "site_soil"); [R.sheet(sorted((X, X + s * 0.036)), S.lines(y0, y1 - 0.03, 1.5), d, "site_soil") for X, s in ((x0 - 0.006, 1), (x1 + 0.006, -1))]          # soil between the riser and the trench of the lawn
    S.obj(ctx, R, "patio_riser", root)
    D = S.Mesh()
    for k in range(13): c = (3, 2, 6, 3, 5)[k % 5]; s = {2: 0.8, 6: 0.8, 3: 1.7, 5: 0.7}[c]; D.stain(c, (G.uniform(x0 + 0.9, x1 - 0.9), G.uniform(y0 + 0.7, y1 - 0.8)), (s, s), flat, rot=G.uniform(0, 360) if c != 3 else 0, lift=0.0032, nx=1, ny=1)
    S.obj(ctx, D, "patio_stains", root, shadow=False)
    B = S.Mesh(); P = []
    for k in range(30):                     # a little grass in the joints near the lawn
        i = int(G.integers(1, 48)); n = int(G.integers(3, 15)); al = G.random() < 0.5; a = x0 + 0.2 + 0.2 * i; P.append(np.stack([a + G.normal(0, 0.028, n), np.full(n, y1 - m) + G.normal(0, 0.0015, n), np.full(n, S.PATIO_Z - 0.007)], 1) if al else np.stack([G.choice([x0 + m, x1 - m]) + G.normal(0, 0.0015, n), y0 + 0.3 + (y1 - y0 - 0.6) * G.random() + G.normal(0, 0.028, n), np.full(n, S.PATIO_Z - 0.007)], 1))
    B.blades(np.concatenate(P), G, h=0.026, w=0.0025, lean=(0.3, 1.0)); S.obj(ctx, B, "patio_grass", root, shadow=False)
    S.col(ctx, root, (x1 - x0, y1 - y0 + 0.02, 0.22), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.01, S.PATIO_Z - 0.11), mat="stone", name="concrete_patio"); return root
def _course(G, L, sizes=(0.3, 0.4, 0.5, 0.6)):
    """Lengths of the stones of one course that add up to L."""
    w = []
    while sum(w) < L - 1e-6: w.append(float(G.choice(sizes)))
    w = np.array(w); return w * L / w.sum()
