"""Fewer triangles without another shape: how many sides something round needs, and which points, rows and columns of a finished curve or lattice may be left out.
Pure numbers (numpy only), no Blender: the count is the same on the stand-ins of layoutcheck.py, and the error is known before anything is built.
Numbers behind the limits: at 40 cm from the eye a pixel of a picture 1080 lines high is 0.5 mm (opening 70 degrees); ERR = 0.3 mm is what an outline may be off there.
  sides(0.041)                       -> 26     a mug: middle of an edge 0.299 mm inside the circle
  loft(G, err, closed)               -> rows, cols: numbers of the rows and columns of a lattice (rows, columns, 3) that have to stay;  G[np.ix_(rows, cols)] is the lighter one
  path(points, err)                  -> the points of a cord, a lace, a wire that have to stay (3d), the first and the last always
  profile([(r, z), ...], err)        -> the same for the outline of a lathe
  bevel(0.0015)                      -> 1      segments of a rounded edge
hl.py makes an edge hard where two faces meet at more than 50 degrees (smooth(angle=...) of the piece may say otherwise): nothing here leaves two neighbours that turn more than TURN, so what was
smooth stays smooth. Used by the closet, small, kitchenware and office packs; made by the part "diet" (cook/lanes/D/diet.md)."""
import math
import numpy as np

ERR = 0.0003                      # metres
TURN = 34.0                       # degrees a curve may turn between two points that stay (a tube of 8 sides turns 45, hl smooths up to 50)

def sides(r, err=ERR, least=8, most=64):
    """Sides of a circle of radius r (metres) whose edges are at most err inside it. Even, at least 8 so that hl.py keeps it smooth."""
    if r <= err: return least
    n = math.pi / math.acos(1 - err / r); return int(min(most, max(least, 2 * math.ceil(n / 2 - 1e-9))))

def bevel(w):
    """Segments of a rounded edge of width w: a flat over a quarter circle of radius w is at most 0.29 w off, two flats 0.08 w, three 0.03 w. Below 3 mm one flat with smooth normals looks round."""
    return 1 if w < 0.003 else 2 if w < 0.008 else 3

def _off(C, i, j):
    """Largest distance of the points between i and j from the straight line i-j, over all curves. C: (curves, points, 3)."""
    a, b, p = C[:, i], C[:, j], C[:, i + 1:j]; d = b - a; q = np.maximum((d * d).sum(1), 1e-18)[:, None]; t = np.clip(((p - a[:, None]) * d[:, None]).sum(2) / q, 0, 1); return float(np.linalg.norm(p - a[:, None] - t[:, :, None] * d[:, None], axis=2).max())

def pick(C, err=ERR, closed=False, must=(), turn=TURN, reach=None):
    """Numbers of the points that stay so that no curve moves by more than err. C: (curves, points, 3) or (points, 3), all curves have to be cut at the same places. must: points that stay in any case
    (a seam, the border of a material). reach: longest edge in metres. closed: the curves are rings (the first point is not repeated)."""
    C = np.asarray(C, float); C = C[None] if C.ndim == 2 else C; C = np.concatenate([C, np.zeros((*C.shape[:2], 3 - C.shape[2]))], 2) if C.shape[2] < 3 else C; n = C.shape[1]
    if n < 4: return list(range(n))
    if closed:                                               # starts where the curves bend most, or at a point that has to stay
        e = np.roll(C, -1, 1) - C; f = np.roll(e, 1, 1); s = min(must) % n if len(must) else int(np.argmax(np.linalg.norm(e - f, axis=2).sum(0))); k = [(i + s) % n for i in pick(np.concatenate([np.roll(C, -s, 1), C[:, s:s + 1]], 1), err, False, [(m - s) % n for m in must], turn, reach)[:-1]]; k = sorted(set(k)); return k if len(k) >= 3 else list(range(n))
    e = np.diff(C, axis=1); l = np.linalg.norm(e, axis=2); live = l > 1e-7; u = e / np.maximum(l, 1e-12)[:, :, None]; stop = sorted({m for m in must if 0 < m < n - 1} | {n - 1}); k = [0]; cos = math.cos(math.radians(turn))
    while k[-1] < n - 1:
        i = k[-1]; far = next(s for s in stop if s > i); j = i + 1
        while j < far:
            v = u[:, i:j + 1]; w = live[:, i:j + 1]; bent = ((v @ np.swapaxes(v, 1, 2) < cos) & w[:, :, None] & w[:, None, :]).any()
            if bent or _off(C, i, j + 1) > err or (reach and np.linalg.norm(C[:, j + 1] - C[:, i], axis=1).max() > reach): break
            j += 1
        k.append(j)
    return k

def loft(G, err=ERR, closed=False, must_rows=(), must_cols=(), turn=TURN, reach=None):
    """Rows and columns of a lattice (rows, columns, 3) that stay. Both ways may be off by err / 1.4, so that a point in the middle of a cell is off by err at most (see off())."""
    G = np.asarray(G, float); e = err / 1.4142; rows = pick(np.swapaxes(G, 0, 1), e, False, must_rows, turn, reach); return rows, pick(G[rows], e, closed, must_cols, turn, reach)

def borders(M, closed=False):
    """Rows and columns where the number of the material changes. M: (rows - 1, columns or columns - 1) as used for mat_index; a cell of the lighter lattice then always lies in one material."""
    M = np.asarray(M); c = np.where((M != np.roll(M, 1, 1)).any(0))[0]; c = [int(x) for x in c if closed or x]; return [int(x) + 1 for x in np.where((M[1:] != M[:-1]).any(1))[0]], c

def off(G, rows, cols, closed=False):
    """Upper limit of what loft() has moved: every old point against the point of the new surface with the same share of the way."""
    G = np.asarray(G, float); m, n, _ = G.shape; cs = list(cols) + ([cols[0] + n] if closed else []); W = np.concatenate([G, G], 1) if closed else G
    def share(P, a, b): d = P[b] - P[a]; q = (d * d).sum(1); return np.clip(((P[a:b + 1] - P[a]) * d).sum(2) / np.maximum(q, 1e-18), 0, 1)
    A = np.empty((len(rows), W.shape[1], 3)); worst = 0.0
    for x, r in enumerate(rows):
        for a, b in zip(cs[:-1], cs[1:]): d = W[r, b] - W[r, a]; q = max(float(d @ d), 1e-18); t = np.clip((W[r, a:b + 1] - W[r, a]) @ d / q, 0, 1); A[x, a:b + 1] = W[r, a] + t[:, None] * d
    for x, (a, b) in enumerate(zip(rows[:-1], rows[1:])):
        c = slice(cs[0], cs[-1] + 1); d = A[x + 1, c] - A[x, c]; q = np.maximum((d * d).sum(1), 1e-18)
        for r in range(a, b + 1): t = np.clip(((W[r, c] - A[x, c]) * d).sum(1) / q, 0, 1)[:, None]; worst = max(worst, float(np.linalg.norm(W[r, c] - A[x, c] - t * d, axis=1).max()))
    return worst

def path(P, err=ERR, closed=False, turn=TURN):
    """Points of a cord or a wire that have to stay; the same kind of tuples as came in."""
    P = [tuple(float(v) for v in p) for p in P]; return [P[i] for i in pick(np.array(P), err, closed, (), turn)]

def profile(P, err=ERR, turn=TURN):
    """Outline of a lathe [(radius, z), ...]: points that have to stay. Points that stand there twice (hard edges) stay twice."""
    P = [tuple(p) for p in P]; A = np.array([[p[0], p[1], 0.0] for p in P]); twice = [i for i in range(1, len(P)) if np.linalg.norm(A[i] - A[i - 1]) < 1e-7]; return [P[i] for i in pick(A, err, False, sorted({*twice, *(i - 1 for i in twice)}), turn)]

if __name__ == "__main__":
    for r in (0.004, 0.012, 0.041, 0.080, 0.135): n = sides(r); print(f"r {r * 1000:5.1f} mm: {n} sides, off by {r * (1 - math.cos(math.pi / n)) * 1000:.3f} mm")
    q = np.linspace(0, 2 * math.pi, 145)[:-1]; G = np.array([[(0.05 * (1 + 0.3 * v) * math.cos(a), 0.05 * (1 + 0.3 * v) * math.sin(a), 0.1 * v + 0.004 * math.sin(3 * v)) for a in q] for v in np.linspace(0, 1, 41)]); r, c = loft(G, ERR, True); print("beaker 41 x 144 ->", len(r), "x", len(c), f"off by {off(G, r, c, True) * 1000:.3f} mm"); assert off(G, r, c, True) <= ERR and len(c) <= 48
    s = path([(0.1 * math.cos(a), 0.1 * math.sin(a), 0.02 * a) for a in np.linspace(0, 6, 300)]); print("spiral 300 ->", len(s)); assert len(profile([(0, 0), (0.03, 0), (0.03, 0), (0.03, 0.01), (0.03, 0.02), (0.03, 0.05)])) == 4
