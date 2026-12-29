"""A row of books as one static mesh, for shelves out of reach: spines towards -Y at y = 0, from x = 0 to the right, standing on z = 0. The titles come from the 40 books of the study (0..39)
and the 32 of the living room (100..131). ns = list: a number stands, a list of numbers is a pile that lies flat with its spines to the front, None leaves a hand's width free.
lean = degrees: the last book leans to the left against the row (or to the right against the next thing when negative and first).
width(ns, lean) gives the length for the layout, fit(ns, w, lean) the part of the list that goes into w metres. Loose books that can be taken are study/book and living/book."""
import math, random
from mathutils import Matrix
import hl
from study_common import join_at
import lean
META = {"id": "book_row", "size": [0.8, 0.2, 0.25], "room": "f1_study"}
LIV = (98, 73, 3, 61, 66, 430)                                               # atlas columns of living/book, order like COLS in book.py
GAP, AIR = 0.0011, 0.090

_M = []
def _mods():
    if not _M: _M.extend((hl.load_asset("study/book"), hl.load_asset("living/book")))
    return _M
def size(n, m=None):
    a, b = m or _mods(); return a.size(n) if n < 100 else b.size(n - 100)
def _wide(n, m): return AIR if n is None else max(size(q, m)[1] for q in n) + 0.004 if isinstance(n, (list, tuple)) else size(n, m)[2] + GAP
def _foot(n, prev, lean, m):
    """Leaning book: how far its foot stands from the row, and the ground it takes."""
    if not lean or n is None or isinstance(n, (list, tuple)) or prev is None or isinstance(prev, (list, tuple)): return 0.0, 0.0
    a = math.radians(lean); h, t = size(n, m)[1:]; r = min(h * math.cos(a), size(prev, m)[1]) * math.tan(a); return r, r + t * math.cos(a) - t
def width(ns, lean=0.0): m = _mods(); return sum(_wide(n, m) for n in ns) + (max(0.0, _foot(ns[-1], ns[-2], lean, m)[1]) if len(ns) > 1 else 0.0)
def fit(ns, w, lean=0.0):
    ns = list(ns)
    while ns and (ns[-1] is None or width(ns, lean) > w): ns.pop()
    return ns

@lean.on
def build(ctx, seed=0, ns=(0, 1, 2), lean=0.0):
    root = ctx.root("book_row"); r = random.Random(seed * 13 + 5); m = _mods(); a, _ = m; x = 0.0; P = []; C = []; last = len(ns) - 1
    def one(n, shelf=True):
        w, h, t = size(n, m)
        if n < 100: return a._closed(ctx, n, ctx.mat("study_books_" + "abcd"[n // 10]), a._px(n % 10), w, h, t, shelf=shelf)
        c = (n - 100) % 16; px = lambda u, v, c=c: ((c % 4 * 512 + u) / 2048, 1 - (c // 4 * 512 + v) / 2048); return a._closed(ctx, 0, ctx.mat("liv_books_a" if n < 116 else "liv_books_b"), px, w, h, t, LIV, False, shelf)
    def put(n, M, shelf=True):
        for o in one(n, shelf): o.data.transform(M); P.append(o)
    def solid(x0, x1, d, h): C.append((x0, x1, d, h))
    x0 = 0.0; top = dep = 0.0
    for i, n in enumerate(ns):
        if isinstance(n, (list, tuple)) or n is None:
            if x > x0: solid(x0, x, dep, top)
            if n is not None:
                z = 0.0; W = _wide(n, m)
                for q in n: w, h, t = size(q, m); put(q, Matrix.Translation((x + h + r.uniform(0, W - h), r.uniform(-0.002, 0.012), z + t / 2)) @ Matrix.Rotation(r.gauss(0, 0.022), 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "Y"), False); z += t + 0.0004
                solid(x, x + W, max(size(q, m)[0] for q in n), z)
            x += _wide(n, m); x0, top, dep = x, 0.0, 0.0; continue
        w, h, t = size(n, m); f, extra = _foot(n, ns[i - 1] if i else None, lean if i == last else 0.0, m); b = math.radians(lean) if f else 0.0
        turn = Matrix.Rotation(0 if f else r.gauss(0, 0.012), 4, "Z"); put(n, Matrix.Translation((x + f, r.uniform(-0.003, 0.006), 0)) @ Matrix.Rotation(-b, 4, "Y") @ Matrix.Translation((t / 2, 0, 0)) @ turn)      # turned by b about its lower left edge
        x += t + GAP + max(0.0, extra); top = max(top, h); dep = max(dep, w)
    if x > x0: solid(x0, x, dep, top)
    join_at(P, "books", root)
    for q0, q1, d, h in C: ctx.col(root, (q1 - q0, d, h), ((q0 + q1) / 2, d / 2 + 0.002, h / 2))
    return root
