"""One hardcover book, a prop. n = 0..31 picks the title (atlas liv_books_a/_b: 4 x 4 cells of 512 px; spine x 0-64, joint 66-73, front 74-432).
pose "stand": origin at the bottom centre, spine towards -Y. pose "flat": origin at the bottom centre of the lying book, front cover up, readable from -Y.
size(n) gives (width of the cover, height, thickness) for the layout."""
import random
from mathutils import Matrix
import hl
from living_common import np_mesh
import lean
META = {"id": "book", "size": [0.03, 0.16, 0.24], "room": "f1_living"}
BIG = {5, 9, 10, 11, 21, 23, 24, 29}                       # picture books

def size(n):
    r = random.Random(n * 7 + 1)
    return (round(r.uniform(0.215, 0.250), 3), round(r.uniform(0.265, 0.305), 3), round(r.uniform(0.024, 0.036), 3)) if n in BIG else (round(r.uniform(0.140, 0.165), 3), round(r.uniform(0.205, 0.240), 3), round(r.uniform(0.018, 0.036), 3))

@lean.on
def build(ctx, seed=0, n=0, pose="stand"):
    root = ctx.root("book"); n = n % 32; w, h, t = size(n); mat = ctx.mat("liv_books_a" if n < 16 else "liv_books_b"); c = n % 16; col, row = c % 4, c // 4; b = 0.0024
    px = lambda x, y: ((col * 512 + x) / 2048, 1 - (row * 512 + y) / 2048)
    # cover: one strip bent round the block, with thickness. Section in plan (x across the thickness, y depth from the spine), swept over the height
    r = t * 0.10; sp = [(-t / 2, w), (-t / 2, 0.0095), (-t / 2 + 0.0011, 0.0062), (-t / 2 + 0.0004, 0.0030), (-t * 0.40, -r * 0.45), (-t * 0.2, -r * 0.90), (0, -r), (t * 0.2, -r * 0.90), (t * 0.40, -r * 0.45), (t / 2 - 0.0004, 0.0030), (t / 2 - 0.0011, 0.0062), (t / 2, 0.0095), (t / 2, w)]
    sx = [98, 76, 73, 3, 8, 20, 32, 44, 56, 61, 70, 76, 430]                           # atlas column of every point: back, spine (read top down), front
    inner = [(max(-t / 2 + b, min(t / 2 - b, x * (1 - 2 * b / t))), max(y + (b if abs(x) < t * 0.45 else 0), 0.0)) for x, y in sp]; V, F, UV = [], [], []; m = len(sp); g = 0.0005
    for z in (0, h): V += [(x, y, z) for x, y in sp]; V += [(x, y, z) for x, y in inner]
    o0, i0, o1, i1 = 0, m, 2 * m, 3 * m
    for k in range(m - 1):
        a, d = (sx[k], sx[k + 1]) if k != 2 else (73, 67)
        F.append([o0 + k, o0 + k + 1, o1 + k + 1, o1 + k]); UV += [px(a, 510), px(d, 510), px(d, 2), px(a, 2)]; F.append([i0 + k + 1, i0 + k, i1 + k, i1 + k + 1]); UV += [px(78, 508), px(80, 508), px(80, 4), px(78, 4)]
        F.append([o0 + k + 1, o0 + k, i0 + k, i0 + k + 1]); UV += [px(76, 505), px(78, 505), px(78, 509), px(76, 509)]; F.append([o1 + k, o1 + k + 1, i1 + k + 1, i1 + k]); UV += [px(76, 3), px(78, 3), px(78, 7), px(76, 7)]
    for k, s in ((0, 1), (m - 1, -1)): f = [o0 + k, i0 + k, i1 + k, o1 + k][::-s]; F.append(f); UV += [px(76, 508), px(78, 508), px(78, 4), px(76, 4)][::-s]
    cover = np_mesh("cover", V, F, UV, mat, None, angle=38)
    pt, pd, ph = t - 2 * b - g, w - 0.0065, h - 0.0065; pages = hl.box("pages", (pt, pd, ph), (0, 0.0024 + pd / 2, h / 2), ctx.mat("liv_pages"), None, 0.0004, 1, grain="z")
    uv = pages.data.uv_layers["UVMap"].data                                               # sheet lines run parallel to the covers on all three edges
    for p in pages.data.polygons:
        for l in p.loop_indices: v = pages.data.vertices[pages.data.loops[l].vertex_index].co; uv[l].uv = (v.x, v.z if abs(p.normal.y) > 0.5 else v.y)
    o = hl.join([cover, pages], "book_body"); M = Matrix.Identity(4) if pose == "stand" else Matrix.Translation((0, 0, t / 2)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((0, 0, -h / 2))
    M = M @ Matrix.Translation((0, -w / 2, 0)) if pose != "stand" else Matrix.Translation((0, -w / 2, 0)); o.data.transform(M); o.data.update(); o.parent = root
    ctx.hs(root, {"prop": True, "mass": round(w * h * t * 720, 2), "mat": "paper", "collider": "compound", "name": "book"}); e = 0.0006
    ctx.col(root, (t - e, w, h) if pose == "stand" else (w, h, t - e), (0, 0, h / 2) if pose == "stand" else (0, 0, t / 2))
    return root
