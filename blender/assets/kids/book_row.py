"""A row of children's books that stand side by side on a shelf, spines to the front, no two alike in size and colour, none quite in line: one fixed mesh like study/book_row (nobody lifts 24 books at once), for shelves that would look empty with the few
books that can be taken out one by one (kids/book_kid). length = how long the row may be at most; width(length, seed) = what it really takes. Origin: left end, front edge of the shelf side = -Y, standing on z 0. h = the highest that fits."""
from kid_common import *
import book_kid as K1
import tub_fill
META = {"id": "book_row", "size": [0.25, 0.23, 0.28], "room": "f2_kid"}
COLS = ["kteal", "kred", "kdark", "kgreen", "ksky", "korange", "kbrown", "kyellow", "kpurple", "kpink", "kblue", "kmint", "klime", "kcream", "kwhite"]; INK = {c: ("kdark" if c in ("ksky", "kyellow", "kmint", "klime", "kcream", "kwhite", "kpink", "korange") else "kcream") for c in COLS}

def _plan(length, seed, h):
    """(size mm, cover, ink, x of the left side, how far back) for every book. Series: two or three in one format."""
    r = random.Random(seed * 13 + 1); x, out, last = 0.0, [], None
    while True:
        fmt = r.choice([(152, 229), (152, 229), (140, 210), (203, 254), (190, 190), (178, 229), (216, 279), (130, 198), (165, 235), (210, 260)]); fmt = (fmt[0], min(fmt[1], int(h * 1000)))
        for _ in range(r.choice([1, 1, 2, 3])):
            t = r.choice([5, 6, 6, 7, 8, 8, 9, 10, 11, 14, 16]); c = r.choice([q for q in COLS if q != last]); last = c
            if x + t / 1000 > length: return out
            out.append(((*fmt, t), c, INK[c], x, r.uniform(-0.003, 0.009))); x += t / 1000 + r.uniform(0.0006, 0.0018)

def width(length, seed=0, h=0.285): p = _plan(length, seed, h); return p[-1][3] + p[-1][0][2] / 1000

def build(ctx, seed=0, length=0.25, h=0.285):
    k = K(ctx, seed); root = ctx.root("book_row"); P = []; plan = _plan(length, seed, h); n0 = len(K1.PLAIN); r = random.Random(seed); hi = 0
    try:
        for i, (s, c, ink, x, y) in enumerate(plan):
            K1.PLAIN.append((s, c, ink)); w, hh, t = (v / 1000 for v in s); Q = K1._closed(k, f"plain{n0 + i}"); hi = max(hi, hh)
            if t >= 0.007: Q.append(k.c(bake(hl.box("title", (0.0012, hh * r.uniform(0.30, 0.46), min(t * 0.34, 0.0038)), (0.0004, -hh * 0.02, t / 2), None, None, 0, 1)), ink))
            o = hl.join(Q, "book"); o.data.transform(Matrix(((0, 0, 1, x), (1, 0, 0, y), (0, 1, 0, hh / 2), (0, 0, 0, 1)))); o.data.update(); P.append(o)
    finally: del K1.PLAIN[n0:]
    W = plan[-1][3] + plan[-1][0][2] / 1000; f = tub_fill.fan((0, -1, 0.45), 26, 0.05); P = [tub_fill._seen(hl.join(P, "row"), f)]
    join_at(P, "book_row", root); ctx.col(root, (W, 0.20, hi - 0.03), (W / 2, 0.103, (hi - 0.03) / 2 + GAP)); return ctx.hs(root, {"name": "children's books"})
