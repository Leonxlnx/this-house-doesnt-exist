"""One book of the study, a prop. n = 0..39 picks the title (study_books.json; atlases study_books_a..d, 3 x 4 cells of 682 x 512 px: back 0-306, spine 306-374, front 374-680).
Hardcovers have boards that stand over the block, a round back (every third one a flat back), a pressed joint and head bands; thin or "guide"/"score" titles are paperbacks, cut flush.
pose "stand": origin at the bottom centre, spine towards -Y, front cover towards +X. pose "flat": lying, front cover up, readable from -Y. pose "open": lying open in the middle, readable from -Y.
size(n) gives (width of the cover, height, thickness) for the layout. Behaviour: app/src/behaviors/book.js"""
import json, math, os, random
from mathutils import Matrix
import hl
from study_common import np_mesh
import lean
META = {"id": "book", "size": [0.03, 0.16, 0.24], "room": "f1_study"}
BOOKS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "study_books.json"), encoding="utf8"))["books"]
CW, CH, N = 682, 512, 2048

def size(n):
    w, h, t = BOOKS[n % 40]["size"]; return (w / 1000, h / 1000, t / 1000)
def soft(n): b = BOOKS[n % 40]; return b["kind"] in ("score", "guide") or b["size"][2] <= 20

def _px(cell):
    col, row = cell % 3, cell // 3; return lambda x, y: ((col * CW + x) / N, 1 - (row * CH + y) / N)

COLS = (2, 304, 306, 374, 376, 678)                                          # atlas columns: back cover (fore edge, joint), spine (left, right), front cover (joint, fore edge)

def _paper(ctx, n): return ctx.mat("study_pages_old" if n is not None and BOOKS[n % 40].get("old") else "study_pages")

def _pages(mat, sec, z0, z1, shelf=False):
    """Block of paper (shelf: only its upper face, the rest is hidden in a row): section sec [(x, y)] counter-clockwise from above, x across the sheets. The sheet lines run along the edges."""
    m = len(sec); V = [(x, y, z) for z in (z0, z1) for x, y in sec]; F, U = [], []; s = random.Random(m * 7 + int(z1 * 1e4)).random() * 3
    for k in range(0 if shelf else m):
        j = (k + 1) % m; F.append((k, j, m + j, m + k)); a, b = sec[k], sec[j]; U += [(a[0] + s, z0), (b[0] + s, z0), (b[0] + s, z1), (a[0] + s, z1)]
    F.append(tuple(range(m, 2 * m))); U += [(x + s, y) for x, y in sec]
    if not shelf: F.append(tuple(range(m))[::-1]); U += [(x + s, y) for x, y in sec[::-1]]
    return np_mesh("pages", V, F, U, mat, None, angle=30)

def _shell(mat, px, h, sp, sx, inn, shelf=False, edge=0.0):
    """Cover strip: sp = outline in plan (x across, y from the spine), sx = atlas column of every point, inn = inner outline. edge = rounding of the upper and lower rim."""
    V, F, UV = [], [], []; m = len(sp); mid = lambda f: [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in zip(sp, inn)]
    L = [(0, mid(0.35), 510), (edge, sp, 509), (h - edge, sp, 3), (h, mid(0.35), 2)] if edge else [(0, sp, 510), (h, sp, 2)]; q = len(L)
    for z, ring, _ in L: V += [(x, y, z) for x, y in ring]
    for z in (0, h): V += [(x, y, z) for x, y in inn]
    i0, i1, o1 = q * m, (q + 1) * m, (q - 1) * m
    for k in range(m - 1):
        a, d = sx[k], sx[k + 1]
        for t in range(q - 1): F.append((t * m + k, t * m + k + 1, (t + 1) * m + k + 1, (t + 1) * m + k)); UV += [px(a, L[t][2]), px(d, L[t][2]), px(d, L[t + 1][2]), px(a, L[t + 1][2])]
        if not shelf: F.append((i0 + k + 1, i0 + k, i1 + k, i1 + k + 1)); UV += [px(4, 508), px(8, 508), px(8, 4), px(4, 4)]; F.append((k + 1, k, i0 + k, i0 + k + 1)); UV += [px(d, 510), px(a, 510), px(a, 508), px(d, 508)]
        F.append((o1 + k, o1 + k + 1, i1 + k + 1, i1 + k)); UV += [px(a, 2), px(d, 2), px(d, 4), px(a, 4)]
    for k, s in () if shelf else ((0, 1), (m - 1, -1)):
        e = sx[k]; ring = [i0 + k, i1 + k] + [t * m + k for t in range(q)][::-1]; F.append(tuple(ring[::-s])); UV += [px(e, 508) if V[r][2] < h / 2 else px(e, 4) for r in ring[::-s]]
    return np_mesh("cover", V, F, UV, mat, None, angle=38)

def _closed(ctx, n, mat, px, w, h, t, sx=None, paper=None, shelf=False):
    """sx: atlas columns like COLS for a book with an atlas of its own (living/book), paper: force paperback or not, shelf: leave out what nobody sees in a merged row (inside, underside, fore edge)."""
    own = sx is None; pm = _paper(ctx, n if own else None); b0, b1, s0, s1, f0, f1 = sx or COLS
    if soft(n) if paper is None else paper:
        b = 0.00045; e = 0.0007; sp = [(-t / 2, w), (-t / 2, 0.007), (-t / 2, e), (-t / 2 + e, 0), (0, 0), (t / 2 - e, 0), (t / 2, e), (t / 2, 0.007), (t / 2, w)]; cx = [2, 297, 304, 307, 340, 373, 376, 384, 678]
        inn = [(-t / 2 + b, w), (-t / 2 + b, 0.007), (-t / 2 + b, e + b), (-t / 2 + e, b), (0, b), (t / 2 - e, b), (t / 2 - b, e + b), (t / 2 - b, 0.007), (t / 2 - b, w)]; q = t / 2 - b
        return [_shell(mat, px, h, sp, cx, inn, shelf), _pages(pm, [(-q, b), (q, b), (q, w - 0.0002), (-q, w - 0.0002)], 0.0001, h - 0.0001, shelf)]
    # hardcover. Round back: one curve that stands out 15 percent of the thickness; flat back: straight with small corners. Both have a pressed joint 7 mm wide and 1.5 mm deep along the boards
    b = 0.0026; flat = own and bool(BOOKS[n % 40].get("flat")); hi = t / 2; ys = 0.0012 if flat else 0.0012 + t * 0.045; J = ys + 0.0088; N = 4 if shelf else 10; X = hi - 0.0007
    if flat: arc_ = [(-X, ys), (-X + 0.0002, 0.0004), (-X + 0.0010, 0.0), (-X * 0.4, -0.0002), (X * 0.4, -0.0002), (X - 0.0010, 0.0), (X - 0.0002, 0.0004), (X, ys)]
    else: arc_ = [(-X * math.cos(math.pi * i / N), ys - (ys + t * 0.105) * math.sin(math.pi * i / N) ** 0.85) for i in range(N + 1)]
    side = [(0.0011, ys + 0.0022), (0.0015, ys + 0.0044), (0.0009, J - 0.0016), (0.0, J)] if not shelf else [(0.0014, ys + 0.0036), (0.0, J)]; far = [(0.0, w - 0.0009), (0.0006, w)] if not shelf else [(0.0, w)]
    R = [(hi - d, y) for d, y in side + far]; sp = [(-x, y) for x, y in R[::-1]] + arc_ + R; na = len(arc_); nr = len(R)
    c = lambda a, z, y: a + (z - a) * max(0.0, min(1.0, (y - ys) / (w - ys))); L = [0.0]
    for p, q in zip(arc_, arc_[1:]): L.append(L[-1] + math.dist(p, q))
    cx = [c(b1, b0, y) for _, y in R[::-1]] + [s0 + (s1 - s0) * v / L[-1] for v in L] + [c(f0, f1, y) for _, y in R]
    cl = 0.0009; board = lambda y: b if y >= J - 1e-6 else cl + 0.0004; back = [(p[0] * (1 - cl / hi * 1.2), p[1] + cl) for p in arc_]; inn = [(-(hi - board(y)), y) for _, y in R[::-1]] + back + [(hi - board(y), y) for _, y in R]
    P = [_shell(mat, px, h, sp, cx, inn, shelf, 0.0 if shelf else 0.0007)]
    # block, 3 mm inside the boards: its round back follows the spine with a small hollow between them, the fore edge is hollow in the same measure
    q = hi - b - 0.0003; o = 0.0033; yb = ys + 0.0010; rb = 0.0 if flat else t * 0.085; hol = 0.0002 if flat else min(0.0045, t * 0.10); M = 2 if shelf else 6; K = 2 if shelf else 6
    spine = [(-q * math.cos(math.pi * i / M), yb + rb * 0.55 + 0.0016 - (rb + 0.0002) * math.sin(math.pi * i / M)) for i in range(M + 1)]; fore = [(q * (1 - 2 * i / K), w - o - hol * (1 - (1 - 2 * i / K) ** 2)) for i in range(K + 1)]; P.append(_pages(pm, spine + fore, o, h - o, shelf))
    if not shelf:
        # head bands: striped cord of 2 mm on the back edge of the block, at the head and at the foot
        ca, cb = ctx.mat("study_felt_red" if n % 3 else "study_felt_green"), ctx.mat("study_felt_white"); K = 5; T = [(-q * 0.97 * math.cos(math.pi * i / 16), yb + rb * 0.55 + 0.0011 - rb * math.sin(math.pi * i / 16)) for i in range(17)]
        for z in (o - 0.0001, h - o + 0.0001):
            V = [(x, y + 0.0010 * math.cos(6.2832 * k / K + 0.6), z + 0.0010 * math.sin(6.2832 * k / K + 0.6)) for x, y in T for k in range(K)]; F = [(i * K + k, i * K + (k + 1) % K, (i + 1) * K + (k + 1) % K, (i + 1) * K + k) for i in range(16) for k in range(K)]
            P.append(np_mesh("headband", V, F, [(V[v][0], V[v][2]) for f in F for v in f], [ca, cb], None, angle=70, mat_index=[(i // 1) % 2 for i in range(16) for _ in range(K)]))
    return P

def _slab(name, x0, x1, H, z0, z1, r, uv, mat, rc=0.0015):
    """Board with round corners and edges. uv(x, y, up) -> atlas."""
    xs, xe = min(x0, x1), max(x0, x1); C = [(xe - rc, H - rc, 0), (xs + rc, H - rc, 90), (xs + rc, -H + rc, 180), (xe - rc, -H + rc, 270)]; ring = lambda d: [(cx + (rc - d) * math.cos(math.radians(a + e)), cy + (rc - d) * math.sin(math.radians(a + e))) for cx, cy, a in C for e in (0, 30, 60, 90)]
    k = 0.29 * r; L = [(z0, r), (z0 + k, k), (z0 + r, 0.0), (z1 - r, 0.0), (z1 - k, k), (z1, r)]; V = [(x, y, z) for z, d in L for x, y in ring(min(d, rc * 0.9))]; m = 16; F = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(5) for i in range(m)]; F += [tuple(range(m))[::-1], tuple(range(5 * m, 6 * m))]
    U = [uv(V[v][0], V[v][1], t >= 3 * m) for t, f in enumerate(F[:-2]) for v in f] + [uv(V[v][0], V[v][1], False) for v in F[-2]] + [uv(V[v][0], V[v][1], True) for v in F[-1]]; return np_mesh(name, V, F, U, mat, None, angle=50)

def _open(ctx, n, mat, px, w, h, t):
    """Lying open in the middle: two boards with their turned-in edges and end papers, two fanned halves of paper, and on them five single leaves that stand up a little. The printed pages come from cell 10 or 11 of the same atlas."""
    sf = soft(n); b = 0.0028 if not sf else 0.0005; g = t * 0.5; P = []; page = _px(10 + n % 2); mat2 = _paper(ctx, n); J = 0.0035; H0 = h / 2; rnd = random.Random(n * 3 + 1); inside = lambda y: px(5, 256 - y / H0 * 250)
    for s, c0, c1 in ((-1, 376, 678), (1, 304, 2)):       # seen from below: front cover on the left, back cover on the right
        uv = lambda x, y, up, s=s, c0=c0, c1=c1: inside(y) if up else px(c0 + (c1 - c0) * max(0.0, min(1.0, (abs(x) - g) / w)), 256 - y / H0 * 254)
        P.append(_slab("cover", s * (g + J), s * (g + w), H0, 0.0, b, 0.0010 if not sf else 0.0002, uv, mat, 0.0015 if not sf else 0.0008))
        if not sf: e = 0.0042; V = [(s * (g + J + 0.0002), -H0 + e, b + 0.00012), (s * (g + w - e), -H0 + e, b + 0.00012), (s * (g + w - e), H0 - e, b + 0.00012), (s * (g + J + 0.0002), H0 - e, b + 0.00012)]; P.append(np_mesh("endpaper", V, [(0, 1, 2, 3)[::s]], [page(341 + s * (322 + 8 * v[1] / H0), 256 - v[1] / H0 * 240) for v in V[::s]], mat, None))
    # back of the cover: thin cloth from joint to joint, a little hollow under the gutter
    sp = [(-(g + J + 0.0010), 0.0004), (-(g + 0.0006), 0.0002), (-g * 0.8, 0.0010), (0, 0.0016), (g * 0.8, 0.0010), (g + 0.0006, 0.0002), (g + J + 0.0010, 0.0004)]; sx = [374, 373, 368, 340, 312, 307, 306]; th = min(0.0009, b); V, F, U = [], [], []; m = len(sp)
    for y in (-H0 + 0.0004, H0 - 0.0004): V += [(x, y, z) for x, z in sp]; V += [(x, y, z + th) for x, z in sp]
    for k in range(m - 1): F += [(k, 2 * m + k, 2 * m + k + 1, k + 1), (m + k, m + k + 1, 3 * m + k + 1, 3 * m + k), (k, k + 1, m + k + 1, m + k), (2 * m + k + 1, 2 * m + k, 3 * m + k, 3 * m + k + 1)]; U += [px(sx[k], 508), px(sx[k], 4), px(sx[k + 1], 4), px(sx[k + 1], 508)] + [px(5, 508), px(8, 508), px(8, 4), px(5, 4)] + [px(5, 508), px(8, 508), px(8, 505), px(5, 505)] * 2
    P.append(np_mesh("cover_back", V, F, U, mat, None, angle=40)); o = 0.0033 if not sf else 0.0003; H = H0 - o; tk = (t - 2 * b) / 2; foot = g + w - (0.0036 if not sf else 0.0006)
    for s in (-1, 1):
        kk = tk * (0.93 if s < 0 else 1.0); pw = foot - kk * math.tan(math.radians(33)); zb = b + 0.0003; nx = 13; us = [(i / nx) ** 1.55 for i in range(nx + 1)]; cor = 0.0022; vs = [-1, -1 + 0.0007 / H, -1 + cor / H, -0.36, 0.36, 1 - cor / H, 1 - 0.0007 / H, 1]
        zt = lambda x: zb + kk * (1 - 0.74 * math.exp(-x / 0.0080)) + 0.0016 * math.sin(math.pi * min(1.0, (x / pw) ** 0.6)) - 0.0024 * (x / pw) ** 3
        end = lambda v: cor * (1 - math.sqrt(max(0.0, 1 - max(0.0, 1 - (1 - abs(v)) * H / cor) ** 2)))                         # round corners of the leaves
        prn = lambda x, y: page(341 + s * (3 + min(1.0, x / pw) * 334), 509 - (y + H) / (2 * H) * 506); blank = lambda x, y: page(341 + s * (318 + 14 * min(1.0, x / pw)), 490 - (y + H) / (2 * H) * 470)
        def grid(name, z, uv, mt, up=True, dx=0.0):
            V = []; nv = len(vs)
            for u in us:
                for v in vs: x = u * (pw - end(v) * u + dx * u); V.append((s * x, v * H, z(x, v)))
            F = []; U = []
            for i in range(nx):
                for j in range(nv - 1): f = (i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1); f = f if (s > 0) == up else f[::-1]; F.append(f); U += [uv(abs(V[q][0]), V[q][1]) for q in f]
            P.append(np_mesh(name, V, F, U, mt, None, angle=80))
        grid("block", lambda x, v: zt(x), blank, mat)
        # head, foot and fore edge: the sheets lie parallel, so their lines follow the bend of the page; at the fore edge every bundle stands a little back from the one below
        LY = 6; rows = [(l / LY, foot + (pw - foot) * l / LY + (rnd.uniform(-0.0004, 0.0004) if 0 < l < LY else 0.0)) for l in range(LY + 1)]; V, F, U = [], [], []
        for sy in (-1, 1):
            o0 = len(V)
            for f, xe in rows: V += [(s * u * (xe - (cor if f == 1 else 0) * u), sy * H, zb + (zt(u * pw) - zb) * f) for u in us]
            for l in range(LY):
                for i in range(nx): q = [(l, i), (l, i + 1), (l + 1, i + 1), (l + 1, i)]; f = [o0 + a * (nx + 1) + c for a, c in q]; r = 1 if (s > 0) == (sy < 0) else -1; F.append(tuple(f[::r])); U += [(rows[a][0] * kk, us[c] * pw) for a, c in q][::r]
        o0 = len(V)
        for f, xe in rows: V += [(s * xe, y, zb + (zt(pw) - zb) * f) for y in (-H + 0.0002, H - 0.0002)]
        for l in range(LY): q = [o0 + 2 * l, o0 + 2 * l + 1, o0 + 2 * l + 3, o0 + 2 * l + 2]; F.append(tuple(q[::s])); U += [(rows[a][0] * kk, y) for a, y in ((l, -H), (l, H), (l + 1, H), (l + 1, -H))][::s]
        P.append(np_mesh("pages", V, F, U, mat2, None, angle=30))
        # single leaves on top: each leaves the block at another place, rises 1 to 6 mm and has its own curl, more at one corner than at the other
        LV = ((0.0012, 0.55, 0.3, 1.7), (0.0026, 0.40, -0.5, 1.5), (0.0056, 0.25, 0.6, 1.25)) if s > 0 else ((0.0014, 0.50, -0.4, 1.8), (0.0040, 0.30, 0.45, 1.35))
        for q, (lift, st, tw, ex) in enumerate(LV):
            top = q == len(LV) - 1; z = lambda x, v, q=q, lift=lift, st=st, tw=tw, ex=ex: zt(x) + 0.00012 * (q + 1) + lift * max(0.0, (x / pw - st) / (1 - st)) ** ex * (1 + tw * v * 0.55) + 0.0006 * math.sin(3.0 * v + q) * (x / pw) ** 2
            grid("leaf", z, prn if top else blank, mat, True, -0.0006 * (q + 1) - lift * 0.18)
            if top: grid("leaf_back", lambda x, v: z(x, v) - 0.00008, blank, mat, False, -0.0006 * (q + 1) - lift * 0.18)
    return P

@lean.on
def build(ctx, seed=0, n=0, pose="stand"):
    root = ctx.root("book"); n = n % 40; w, h, t = size(n); at = "abcd"[n // 10]; mat = ctx.mat("study_books_" + at); px = _px(n % 10); info = BOOKS[n]
    P = _open(ctx, n, mat, px, w, h, t) if pose == "open" else _closed(ctx, n, mat, px, w, h, t); o = hl.join(P, "book_body")
    M = Matrix.Translation((0, -w / 2, 0)) if pose == "stand" else Matrix.Identity(4) if pose == "open" else Matrix.Translation((0, 0, t / 2)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((0, -w / 2, -h / 2))
    o.data.transform(M); o.data.update(); o.parent = root; e = 0.0006
    ctx.hs(root, {"prop": True, "mass": round(w * h * t * 720, 2), "mat": "paper", "collider": "compound", "name": info["title"], "behavior": "book", "pose": pose, "w": w, "h": h, "t": t, "cell": n % 10, "soft": soft(n)})
    if pose == "open": ctx.col(root, (2 * w + t, h, t / 2 + 0.002), (0, 0, t / 4 + 0.001))
    else: ctx.col(root, (t - e, w, h) if pose == "stand" else (w, h, t - e), (0, 0, h / 2) if pose == "stand" else (0, 0, t / 2))
    return root
