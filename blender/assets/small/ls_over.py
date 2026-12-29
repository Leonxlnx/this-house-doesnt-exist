"""Things that hang over furniture. cardigan: over the leaning back of the pupils' chair (decor/desk_chair), see there. Novel and throw: over the rolled arm of the leather armchair
(blender/assets/study/armchair.py: roll of 70 mm radius, its top collider ends at z = 0.6365 of the chair).
Origin of both: on the ridge of the arm, z = 0 is the top of the arm. The arm runs along Y for the book and along X for the throw.

novel   "Kindling" (book 19 of study/book), open in the middle and put down on its face, so that the page is not lost: a saddle. The front cover hangs down at +X, the title reads from -Y.
        The planes of the two inner pages touch the roll at 30 and 35 degrees; with R = 73.5 mm (3.5 mm of room for the uneven leather) they meet 17 mm above the ridge.
throw   wool blanket, folded once to 42 cm and laid over the arm: 31 cm down on the outside (-Y), just over the edge on the inside (+Y), both layers and their fringe show"""
from ls_common import PACKS, RAD, Vector, _own, hl, join, math, np, prop, random, sys
import office_common as oc
if PACKS + "/study" not in sys.path: sys.path.append(PACKS + "/study")
import study_common as sc  # noqa: E402
sb = _own("ls_study_book", "study/book")                                      # by its path: the living pack has a book.py too
META = {"id": "ls_over", "size": [0.236, 0.211, 0.090], "room": "f1_study"}
ROLL = 0.070

class Net:
    """Faces with UVs; every face is turned so that it looks along `out`."""
    def __init__(k): k.V, k.F, k.U = [], [], []
    def face(k, pts, uvs, out):
        n = Vector((0, 0, 0)); c = [Vector(p) for p in pts]
        for i in range(1, len(c) - 1): n += (c[i] - c[0]).cross(c[i + 1] - c[0])
        if n.dot(Vector(out)) < 0: pts, uvs = pts[::-1], uvs[::-1]
        i = len(k.V); k.V += [tuple(p) for p in pts]; k.F.append(tuple(range(i, i + len(pts)))); k.U += list(uvs)
    def done(k, name, mat, angle):
        o = sc.np_mesh(name, k.V, k.F, k.U, mat, None, angle=angle); return o

def novel(ctx, root, seed, n=19, inner=30, outer=35, **_):
    w, h, t = sb.size(n); H = h / 2; mat = ctx.mat("study_books_" + "abcd"[n // 10]); px = sb._px(n % 10); page = sb._px(10 + n % 2); paper = ctx.mat("study_pages"); b, p, R = 0.0026, t / 2 - 0.0026, ROLL + 0.0035
    a1, a2 = RAD(outer), RAD(inner); s12 = math.sin(a1 + a2); x0, z0 = R * (math.cos(a2) - math.cos(a1)) / s12, R * (math.sin(a1) + math.sin(a2)) / s12 - ROLL; zs = z0 + 0.0028               # where the two pages meet; under side of the back
    sides = []
    for s, a in ((1, a1), (-1, a2)):                                # d = down along the page, m = out of the cover
        d, m = np.array([s * math.cos(a), -math.sin(a)]), np.array([s * math.sin(a), math.cos(a)]); P0 = np.array([x0, z0]); at = lambda l, q, d=d, m=m, P0=P0: P0 + d * l + m * q
        l0 = (z0 + p * math.cos(a) - zs) / math.sin(a)              # here the inner side of the board line reaches the height of the back
        sides.append((s, d, m, at, l0))
    pg, cv = Net(), Net(); L = w - 0.0033 + 0.0012; y3 = lambda q, y: (float(q[0]), y, float(q[1]))
    row = lambda y, k=506: 509 - (y + H) / (2 * H) * k
    for s, d, m, at, l0 in sides:                                   # paper: the printed page below, head, foot and fore edge
        Q = [at(0, 0), at(L, 0), at(L - 0.0008, p), at(l0 + 0.0004, p)]; C = np.array([x0, zs - 0.0002]); Hp = H - 0.0033; out = (float(-m[0]), 0, float(-m[1]))
        for i in range(6):                                          # 6 strips so that the print does not swim
            l = [L * i / 6, L * (i + 1) / 6]; c = [341 - s * (3 + q / L * 334) for q in l]; mid = 0.0010 * np.sin(np.array([i, i + 1]) / 6 * math.pi)                                                         # the page bellies 1 mm towards the leather
            A, B = at(l[0], -float(mid[0])), at(l[1], -float(mid[1])); pg_ = [y3(A, -Hp), y3(B, -Hp), y3(B, Hp), y3(A, Hp)]; cv.face(pg_, [page(c[0], row(-H)), page(c[1], row(-H)), page(c[1], row(H)), page(c[0], row(H))], out)
        for sy in (-1, 1):
            poly = [Q[0], Q[1], Q[2], Q[3], C]; pg.face([y3(q, sy * Hp) for q in poly], [(float((q - Q[0]) @ m), float((q - Q[0]) @ d)) for q in poly], (0, sy, 0))
        pg.face([y3(Q[1], -Hp), y3(Q[1], Hp), y3(Q[2], Hp), y3(Q[2], -Hp)], [(0, 0), (0, h), (p, h), (p, 0)], y3(d, 0))
    # cover: outline from the fore edge of the back cover (left) over the back to the fore edge of the front cover; atlas columns like in book.py
    def half(s, d, m, at, l0, c0, c1, cs):
        bend_ = at(l0, p); e = 0.0007; O = [(at(w, p + b * 0.35), c1), (at(w - e, p + b), c1 + (2 if c1 < c0 else -2)), (at(l0 + 0.0100, p + b), c0 + (c1 - c0) * 0.045), (at(l0 + 0.0070, p + b * 0.45), c0 + (c1 - c0) * 0.026), (at(l0 + 0.0030, p + b * 0.45), c0 + (c1 - c0) * 0.008), (bend_ + [0.0002 * s, 0.0024], cs), (bend_ + [-0.0012 * s, 0.0032], cs)]
        I = [at(w, p + b * 0.30), at(w - e, p + 0.0001), at(l0 + 0.0100, p + 0.0001), at(l0 + 0.0070, p + 0.0001), at(l0 + 0.0030, p + 0.0001), bend_ + [-0.0004 * s, 0.0002], bend_ + [-0.0012 * s, 0.0003]]; return O, I
    r, l = half(*sides[0], 376, 678, 372), half(*sides[1], 304, 2, 308); out = l[0] + r[0][::-1]; inn = l[1] + r[1][::-1]; y0, y1 = -H, H
    for i in range(len(out) - 1):
        (A, ca), (B, cb) = out[i], out[i + 1]; D, E = inn[i], inn[i + 1]; nrm = np.array([-(B - A)[1], (B - A)[0]]); nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
        cv.face([y3(A, y0), y3(B, y0), y3(B, y1), y3(A, y1)], [px(ca, 510), px(cb, 510), px(cb, 2), px(ca, 2)], (nrm[0], 0, nrm[1])); cv.face([y3(D, y0), y3(E, y0), y3(E, y1), y3(D, y1)], [px(4, 508), px(8, 508), px(8, 4), px(4, 4)], (-nrm[0], 0, -nrm[1]))
        for y, rr in ((y0, 508), (y1, 4)): cv.face([y3(A, y), y3(B, y), y3(E, y), y3(D, y)], [px(ca, rr), px(cb, rr), px(cb, rr + 1), px(ca, rr + 1)], (0, y, 0))
    for (A, ca), D, s, d in ((out[0], inn[0], -1, sides[1][1]), (out[-1], inn[-1], 1, sides[0][1])): cv.face([y3(A, y0), y3(D, y0), y3(D, y1), y3(A, y1)], [px(ca, 508), px(ca, 506), px(ca, 4), px(ca, 6)], y3(d, 0))
    join([cv.done("cover", mat, 38), pg.done("pages", paper, 30)], "book_body", root); T = p + b
    top = zs + 0.0030; ctx.col(root, (0.116, h, top), (x0, 0, top / 2))                                                  # rests on the flat top of the arm collider
    for s, d, m, at, l0 in sides:
        c = at((0.094 + w) / 2, T / 2); ctx.col(root, (w - 0.094, h, T), y3(c, 0), (0, s * (outer if s > 0 else inner), 0))        # the parts that hang down beside it: from 78 mm outwards, the collider of the arm ends at 71
    return prop(ctx, root, round(w * h * t * 720, 2), "paper", sb.BOOKS[n]["title"], behavior="book", pose="open", w=w, h=h, t=t, cell=n % 10, soft=False)

def _on_arm(P, th):
    """The leather is thicker than its collider: measured on the left arm of the chair it is 79 mm from the middle of the roll at the sides and 78 (front) to 86 mm (back) on top. Pushes the middle of
    the cloth out to 1 mm of air, softly, so that folds stay where the wool does not lie on the leather. Local x runs to the front of the chair, the throw lies at y = -0.020 of it."""
    y, z = P[:, 1], P[:, 2] + 0.0765 + 0.0020; up = z > 0; r = np.where(up, np.hypot(y, z), np.abs(y)); top = np.interp(-0.020 - P[:, 0], [-0.23, -0.10, 0.015, 0.05, 0.12, 0.19], [0.0790, 0.0818, 0.0815, 0.0835, 0.0858, 0.0862])
    need = 0.0795 + (top - 0.0795) * (np.clip(z, 0, None) / np.maximum(r, 1e-6)) ** 0.8 + 0.001 + th / 2; new = 0.5 * (r + need + np.sqrt((r - need) ** 2 + 0.002 ** 2)); q = new / np.maximum(r, 1e-6)
    Q = P.copy(); Q[:, 1] = y * q; Q[up, 2] = (z * q)[up] - 0.0785; return Q

def throw(ctx, root, seed, color="liv_wool_cream", yarn="liv_yarn_ivory", **_):
    """Wool blanket folded once along its length, two layers of 4.4 mm: the fold is at -X, at +X (front of the chair) one sees both edges, the upper one 16 mm back and shorter at both hems.
    Laid over a bar of 72.5 mm radius, then fitted to the leather (_on_arm)."""
    W, front, back, th, r0, nv = 0.42, 0.310, 0.146, 0.0044, 0.0025, 22; r = random.Random(seed + 5); rr = ROLL + 0.0025 + th / 2 - 0.0035                                      # over_rail draws the middle of the cloth at r + 3.5 mm
    t = np.radians([45, 90, 135]); lower, upper = np.linspace(W / 2, -W / 2 + r0, 11), np.linspace(-W / 2 + r0, W / 2 - 0.016, 16); x = np.concatenate([lower, -W / 2 + r0 - r0 * np.sin(t), upper]); k = len(lower) + len(t)
    off = np.concatenate([lower * 0, r0 * (1 - np.cos(t)), 2 * r0 + 0.0030 * np.exp(-((upper + W / 2) / 0.035) ** 2) * (upper > upper[0]) + 0.0012 * np.sin(upper * 21 + seed)])          # way out of the arm: the soft roll beside the fold, a little air between the layers
    # the hem is not square: it was thrown there. x drifts by 25 mm from the inner to the outer hem
    o = oc.over_rail("throw", lambda s: x + 0.055 * (-s) * (s < 0) + 0.006 * np.sin(s * 14), front, back, rr, 0.011, seed + 3, 1.0, nv, 0.05); n = len(x); P = np.array([v.co for v in o.data.vertices], float).reshape(-1, n, 3)
    half = (rr + 0.0035) * math.pi / 2; S = np.concatenate([np.linspace(-front, -half, nv // 2), np.linspace(-half, half, 7)[1:-1], np.linspace(half, back, nv // 2)])                      # the rows of over_rail: way from the ridge
    for i in range(len(lower), n):                                                              # upper layer: 14 to 22 mm shorter outside, 8 to 14 mm inside
        e = min(1.0, (i - len(lower) + 1) / 5); u = np.where(S < 0, S * (1 - e * (0.045 + 0.026 * (i - k) / 15)), S * (1 - e * 0.075)); P[:, i] = np.stack([np.interp(u, S, P[:, i, c]) for c in range(3)], 1)
    P = _on_arm(P.reshape(-1, 3), th); z = P[:, 2] + 0.0785; q = np.where(z > 0, np.hypot(P[:, 1], z), np.abs(P[:, 1])); d = np.tile(off, len(S)); P[:, 1] += P[:, 1] / q * d; P[:, 2] += np.where(z > 0, z / q, 0.0) * d; P = P.reshape(-1, n, 3)
    o.data.vertices.foreach_set("co", P.reshape(-1)); o.data.update()
    o.data.materials.append(ctx.mat(color)); m = o.modifiers.new("sol", "SOLIDIFY"); m.thickness = th; m.offset = 0; m.use_even_offset = False; hl.apply_mods(o); hl.smooth(o, 100); parts = [o]
    for hem, next_ in ((P[0], P[1]), (P[-1], P[-2])):
        for c0, c1 in ((0, len(lower) - 1), (k, n - 1)):                                        # knotted fringe of both layers
            for i in range(26):
                u = c0 + min(max((i + 0.5 + r.uniform(-0.3, 0.3)) / 26, 0), 1) * (c1 - c0); j = min(int(u), c1 - 1); f = u - j; a = hem[j] * (1 - f) + hem[j + 1] * f; b = next_[j] * (1 - f) + next_[j + 1] * f; e = (a - b) / np.linalg.norm(a - b); q = np.array([r.gauss(0, 0.14), r.gauss(0, 0.05), 0]); g = 0.034 * r.uniform(0.75, 1.15)
                parts.append(hl.tube("tassel", [tuple(a - e * 0.004), tuple(a + (e + q * 0.4) * g * 0.45), tuple(a + (e + q) * g)], 0.0016, mat=ctx.mat(yarn), n=3))
    join(parts, "throw_body", root, (0, 0, 0.0020))
    ctx.col(root, (W, 0.140, 0.0120), (0, 0, 0.0060)); ctx.col(root, (W, 0.0120, 0.200), (0.010, -0.0840, -0.050 - 0.100)); ctx.col(root, (W, 0.0100, 0.050), (0, 0.0830, -0.066))
    return prop(ctx, root, 0.62, "fabric", "wool throw")

def cardigan(ctx, root, seed, color="shm_cardi_sage", edge=0.050, lean=0.18, **_):
    """The cardigan of small/clothes (hung over a bar that stands plumb), for a chair back that leans: body sheared by `lean` (y per metre of height, 0.18 follows the posts of decor/desk_chair), the sleeves
    follow it softly and hang nearly plumb beside the posts. The body ends 36 cm below the ridge, above a seat at 0.445. Origin = middle of the ridge, edge along X, the seat is at -Y."""
    from garment_small_home_common import cloth, shape, slid
    from small_home_common import coords, set_coords
    o = cloth(slid(shape("cardigan_over"), 0.026, -0.080), "cardigan", ctx.mat(color), 5200, 0.0032); c = coords(o); w = np.clip((0.290 - np.abs(c[:, 0])) / 0.095, 0, 1); w = w * w * (3 - 2 * w); c[:, 1] += np.clip(c[:, 1] / 0.02, -1, 1) * (edge - 0.04) / 2 + lean * np.maximum(c[:, 2], -0.36) * w; c[:, 2] += 0.0012
    set_coords(o, c); join([o], "cardigan_body", root); h, tilt = 0.300, 0.134; ctx.col(root, (0.40, edge + 0.020, 0.012), (0, 0, 0.0065))
    # the colliders of the posts lean 7.6 degrees, their faces are 22.7 mm before and 10.6 mm behind the ridge: 4 and 5 mm of play, or it swings on the post tops for ever
    for y in (-0.0365, 0.0256): ctx.col(root, (0.36, 0.020, h), (0, y - tilt * (h / 2 + 0.010), -h / 2 - 0.010), (-math.degrees(math.atan(tilt)), 0, 0))
    return prop(ctx, root, 0.48, "fabric", "cardigan")

KIND = {"novel": novel, "throw": throw, "cardigan": cardigan}
def build(ctx, seed=0, kind="novel", **p): return KIND[kind](ctx, ctx.root("ls_" + kind), seed, **p)
