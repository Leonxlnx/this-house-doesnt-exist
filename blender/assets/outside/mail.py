"""What the carrier brought: gas bill with a window, card from Vermont, a magazine folded lengthwise, the flyer of the market, a small padded parcel. Props. Origin: bottom centre, length along Y, print up.
Paper is not a board: in the mailbox every piece hangs over the one below it. PILE is the order in which they were pushed in, pile() lets each of them sag like a thin plate on what lies there already (its own stiffness, its own curl, 0.6 mm of air) and gives the places for the layout. The card came last and leans on the wall of the box.
Prints: cook/lanes/C_tools/site_mail.mjs. build(ctx, kind="bill" | "card" | "magazine" | "flyer" | "parcel", seed, pile=number in PILE: the shape it has in the box, None: the shape on a table)"""
import json, math, os, zlib
import numpy as np
import site_common as S
META = {"id": "mail", "size": [0.11, 0.24, 0.002], "room": "ext_street", "prop": True}
# regions of mail_a.png (site_mail, site_mail_window, site_mail_label) and mail_b.png (site_mail_gloss, site_mail_news), pixels of 2048
PX = {"bill": (0, 0, 1424, 620), "card": (0, 632, 1087, 786), "label": (1436, 0, 602, 903), "window": (0, 1430, 640, 240), "bill_back": (1099, 915, 949, 413), "card_back": (1099, 1336, 787, 569), "magazine": (0, 0, 1200, 1612), "flyer": (1210, 0, 827, 1275), "flyer_back": (1210, 1285, 495, 763)}
KIND = {"bill": (0.105, 0.241, 0.0010, 0.011, "gas and electric bill"), "card": (0.133, 0.184, 0.0016, 0.019, "letter from Vermont"), "magazine": (0.102, 0.273, 0.0042, 0.125, "Porchlight, July issue"), "flyer": (0.140, 0.216, 0.0006, 0.009, "market flyer"), "parcel": (0.148, 0.225, 0.036, 0.260, "padded mailer")}
FACE = {"bill": "site_mail", "card": "site_mail", "magazine": "site_mail_gloss", "flyer": "site_mail_news", "parcel": "site_carton"}
WINDOW = (0.091, 0.541, 0.114, 0.500)          # of the bill, in parts of its print: left, right, bottom, top

PILE_FLOOR = 0.9875                            # tops of the ribs of the mailbox floor over the ground (mailbox.FLOOR)
# in the box: kind, x, y (metres of the mailbox), degrees, stiffness, own curl over the length, lift of its free corner (metres), lean on the right wall (degrees)
PILE = (("magazine", -0.0205, -0.158, -3.4, 900, 0.006, 0.0, 0), ("flyer", 0.0060, -0.146, 5.2, 14, -0.004, 0.016, 0), ("bill", -0.0105, -0.168, 10.5, 420, -0.013, 0.003, 0), ("card", 0.0272, -0.128, 1.6, 0, 0.004, 0.0, 23))
HALF = 0.0862                                  # inside of the box, sideways
def body(kind, seed=0):
    """Thickness of a piece over its underside, function of x, y. The cover of the magazine has a corner that will not lie down any more."""
    w, l, t = KIND[kind][:3]
    if kind == "magazine": return lambda x, y: pages(x) + 0.0002 + 0.0058 * np.clip(1 - np.hypot(w / 2 - np.asarray(x), (np.asarray(y) + l / 2) * 0.85) / 0.036, 0, 1) ** 1.6
    return lambda x, y: np.full(np.shape(x), t)
def pages(x): w, t = KIND["magazine"][0], KIND["magazine"][2]; return t * (0.80 + 0.20 * np.sqrt(np.clip((np.asarray(x) + w / 2) / w * 4, 0, 1)) - 0.16 * (np.asarray(x) / w + 0.5) ** 3)          # thick beside the fold, thinner at the open side
def bilinear(u, v, us, vs):
    """Matrix that takes heights on the grid us x vs to the points (u, v)."""
    n, m = len(us), len(vs); a, b = np.clip((u - us[0]) / (us[1] - us[0]), 0, n - 1 - 1e-9), np.clip((v - vs[0]) / (vs[1] - vs[0]), 0, m - 1 - 1e-9); i, j = a.astype(int), b.astype(int); f, g = a - i, b - j; A = np.zeros((len(u), n * m)); k = np.arange(len(u))
    for di, dj, q in ((0, 0, (1 - f) * (1 - g)), (1, 0, f * (1 - g)), (0, 1, (1 - f) * g), (1, 1, f * g)): A[k, (i + di) * m + j + dj] += q
    return A
_done = {}
def pile(floor):
    """solve(), remembered in _data/mail_pile.json: three plates take half a minute on a full machine and three programs ask for them. Another PILE, KIND or floor is solved anew."""
    if floor in _done: return _done[floor]
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data", "mail_pile.json"); key = zlib.crc32(repr((1, floor, PILE, [KIND[p[0]][:3] for p in PILE])).encode())
    try:
        d = json.load(open(f, encoding="utf-8"))
        if d["key"] == key: _done[floor] = [(*o[:5], *(np.array(v, float) for v in o[5:8]), o[8]) for o in d["pile"]]; return _done[floor]
    except (OSError, ValueError, KeyError): pass
    out = solve(floor)
    try: json.dump({"key": key, "pile": [[*(q if isinstance(q, str) else float(q) for q in o[:5]), *(np.round(v, 7).tolist() for v in o[5:8]), float(o[8])] for o in out]}, open(f, "w", encoding="utf-8"))
    except OSError as e: print("mail: pile not kept:", e)
    return out

def solve(floor):
    """[(kind, x, y, z, degrees, grid u, grid v, heights over z, lean), ...] in the coordinates of the mailbox. Every piece is a thin plate on obstacles: bending energy of the shape against its own curl, weight, and no way through what lies below."""
    if floor in _done: return _done[floor]
    q = 0.0015; gx, gy = np.arange(-0.090, 0.0901, q), np.arange(-0.360, 0.1601, q); H = np.full((len(gx), len(gy)), float(floor)); out = []
    under = lambda X, Y: H[np.clip(np.round((X - gx[0]) / q).astype(int), 0, len(gx) - 1), np.clip(np.round((Y - gy[0]) / q).astype(int), 0, len(gy) - 1)]
    for kind, x0, y0, deg, stiff, curl, corner, lean in PILE:
        w, l, t = KIND[kind][:3]; c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); us, vs = np.linspace(-w / 2, w / 2, 10), np.linspace(-l / 2, l / 2, 19); n, m = 10, 19; U, V = np.meshgrid(us, vs, indexing="ij"); fu, fv = (v.ravel() for v in np.meshgrid(np.linspace(-w / 2, w / 2, 37), np.linspace(-l / 2, l / 2, 73), indexing="ij")); hi = body(kind)
        if lean:                                 # stiff card: lower long edge on the pile, upper one at the wall
            a = math.radians(lean); e = -w / 2; fx = e + (fu - e) * math.cos(a); X, Y = x0 + fx * c - fv * s, y0 + fx * s + fv * c; z = float((under(X, Y) - (fu - e) * math.sin(a)).max()) + 0.0004; out.append((kind, x0, y0, z, deg, us, vs, curl * (1 - (2 * V / l) ** 2) * (0.5 + U / w) * 0.6 - 0.0016 * (1 - (2 * U / w) ** 2), lean)); continue
        rest = curl * (1 - (2 * V / l) ** 2) + corner * np.clip((U / w + V / l * -1 - 0.45) / 0.55, 0, 1) ** 1.7          # the corner at the open door side
        ix = np.arange(n * m).reshape(n, m); rows = []; du, dv = us[1] - us[0], vs[1] - vs[0]
        def add(*cells): r = np.zeros((cells[0][0].size, n * m)); [np.add.at(r, (np.arange(i.size), i.ravel()), k) for i, k in cells]; rows.append(r)
        add((ix[:-2], 1), (ix[1:-1], -2), (ix[2:], 1)); r = dv / du; rows[-1] *= r * r; add((ix[:, :-2], 1), (ix[:, 1:-1], -2), (ix[:, 2:], 1)); add((ix[:-1, :-1], 1), (ix[1:, :-1], -1), (ix[:-1, 1:], -1), (ix[1:, 1:], 1)); rows[-1] *= math.sqrt(2) * r
        L = np.concatenate(rows); K = stiff * L.T @ L; A = bilinear(fu, fv, us, vs); X, Y = x0 + fu * c - fv * s, y0 + fu * s + fv * c; sup = (under(X, Y) + 0.0006) * 1000; z = np.full(n * m, sup.max()) + rest.ravel() * 1000; weight = np.ones(n * m); pen = 400.0; b0 = K @ (rest.ravel() * 1000) - weight
        for _ in range(60):
            hit = sup - A @ z > 0; Ah = A[hit]; new = np.linalg.solve(K + pen * Ah.T @ Ah + 1e-6 * np.eye(n * m), b0 + pen * Ah.T @ sup[hit]) if hit.any() else z - 2.0; step = np.abs(new - z).max(); z = z + (new - z) * (1.0 if _ > 8 else 0.6)
            if step < 1e-3 and _ > 8: break
        z = z / 1000 + max(0.0, float((sup - A @ z).max())) / 1000; h = z.reshape(n, m); z0 = float(h.min()); out.append((kind, x0, y0, z0, deg, us, vs, h - z0, 0)); top = A @ z + hi(fu, fv)
        i, j = np.round((X - gx[0]) / q).astype(int), np.round((Y - gy[0]) / q).astype(int); ok = (i >= 0) & (j >= 0) & (i < len(gx)) & (j < len(gy)); np.maximum.at(H, (i[ok], j[ok]), top[ok])
        for di, dj in ((1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)): k = ok & (i + di >= 0) & (i + di < len(gx)) & (j + dj >= 0) & (j + dj < len(gy)); np.maximum.at(H, (i[k] + di, j[k] + dj), top[k])
    _done[floor] = out; return out

def uv(region, a, b):
    """a to the right, b up, 0..1 of the print."""
    x, y, w, h = PX[region]; return np.stack([(x + 2 + (w - 4) * a) / 2048, 1 - (y + 2 + (h - 4) * (1 - b)) / 2048], -1)
def quads(n, m, keep=None):
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")); k = np.ones(len(i), bool) if keep is None else keep(i, j); i, j = i[k], j[k]; return np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1)

def build(ctx, kind="bill", seed=0, pile=None):
    root = ctx.root("mail"); M = S.Mesh(); G = S.rng("mail", kind, seed); w, l, t, mass, name = KIND[kind]; face = FACE[kind]; side = kind in ("bill", "card"); xs, ys = np.linspace(-w / 2, w / 2, 9 if kind == "flyer" else 7), np.linspace(-l / 2, l / 2, 13)
    if kind == "bill": W = WINDOW; wy = [-l / 2 + l * W[0], -l / 2 + l * W[1]]; wx = [w / 2 - w * W[3], w / 2 - w * W[2]]; near = lambda L, V: np.array(sorted([v for v in L if min(abs(v - q) for q in V) > 0.006] + V)); xs, ys = near(xs, wx), near(ys, wy)
    x, y = np.meshgrid(xs, ys, indexing="ij"); n, m = x.shape; ph = G.uniform(0, 3)
    prnt = (lambda x, y: ((y + l / 2) / l, (w / 2 - x) / w)) if side else (lambda x, y: ((x + w / 2) / w * (0.5 if kind == "magazine" else 1) + (0.5 if kind == "magazine" else 0), (y + l / 2) / l))          # letters lie sideways and read from +X, the rest reads from the street
    bow = {"bill": 0.0012, "card": 0.0007, "magazine": 0.0030, "flyer": 0.0022, "parcel": 0.0}[kind]; lift = lambda x, y: bow * (np.sin((y / l + 0.5) * math.pi) * 0.8 + 0.35 * np.sin(x / w * 5 + ph) ** 2) + (0.0016 * np.exp(-np.abs(y) / 0.010) + 0.0030 * S.smooth((x / w + y / l - 0.62) / 0.38) if kind == "flyer" else 0.0)
    lying = None if pile is None else globals()["pile"](PILE_FLOOR)[int(pile)]
    if lying is not None: _, _, _, _, _, us, vs, hz, lean = lying; xs, ys = (np.array(sorted({*np.round(q, 6), *np.round(e, 6)})) for q, e in ((xs, np.linspace(-w / 2, w / 2, 10)), (ys, np.linspace(-l / 2, l / 2, 19)))) if kind != "bill" else (xs, near(np.linspace(-l / 2, l / 2, 19), wy)); x, y = np.meshgrid(xs, ys, indexing="ij"); n, m = x.shape; lift = lambda x, y: (bilinear(np.ravel(np.asarray(x, float)), np.ravel(np.asarray(y, float)), us, vs) @ hz.ravel()).reshape(np.shape(x))
    pad = lambda x, y: np.clip((1 - np.abs(2 * x / w) ** 5) * (1 - np.abs(2 * y / l) ** 7), 0, 1) ** 0.6
    if kind == "parcel": hi = lambda x, y: 0.006 + (t - 0.006) * pad(x, y) + 0.0012 * np.sin(x * 90 + ph) * np.sin(y * 60) * pad(x, y)
    else: hi = body(kind)
    top, bot = np.stack([x, y, lift(x, y) + hi(x, y)], 2), np.stack([x, y, lift(x, y)], 2); hole = (lambda i, j: ~((xs[i] > wx[0] - 1e-6) & (xs[i + 1] < wx[1] + 1e-6) & (ys[j] > wy[0] - 1e-6) & (ys[j + 1] < wy[1] + 1e-6))) if kind == "bill" else None
    back = [0, 3, 2, 1]; F, K = quads(n, m, hole), quads(n, m)[:, back]; a, b = prnt(x, y); flat = np.stack([x, y], 2).reshape(-1, 2); M.add(top.reshape(-1, 3), F, (flat if kind == "parcel" else uv(kind, a, b).reshape(-1, 2))[F], face)
    under = flat if kind == "parcel" else (uv("magazine", 1 - a, b) if kind == "magazine" else uv(kind + "_back", 1 - a, b)).reshape(-1, 2); M.add(bot.reshape(-1, 3), K, under[K], face)
    if kind == "magazine": P_ = np.stack([x, y, lift(x, y) + pages(x)], 2).reshape(-1, 3); g_ = quads(n, m); M.add(P_, g_, np.stack([x, y], 2).reshape(-1, 2)[g_], "site_paper"); C_ = top.reshape(-1, 3) - (0, 0, 0.00012); M.add(C_, g_[:, back], uv("magazine", 1 - a, b).reshape(-1, 2)[g_[:, back]], face); [M.box((0.0005, 0.0125, 0.0004), (w / 2 - 0.0012, v, float(lift(w / 2 - 0.0012, v) + hi(w / 2 - 0.0012, v)) + 0.0001), "site_steel", 0.0001) for v in (-0.066, 0.069)]          # first page, inside of the cover, staples
    r = np.array([(k, 0) for k in range(n)] + [(n - 1, k) for k in range(1, m)] + [(k, m - 1) for k in range(n - 2, -1, -1)] + [(0, k) for k in range(m - 2, 0, -1)]); rim = np.stack([x, y, lift(x, y) + pages(x)], 2) if kind == "magazine" else top; lo_, up_ = bot[r[:, 0], r[:, 1]], rim[r[:, 0], r[:, 1]]; o_ = np.column_stack([np.sign(lo_[:, 0]) * (np.abs(lo_[:, 0]) > w / 2 - 1e-6), np.sign(lo_[:, 1]) * (np.abs(lo_[:, 1]) > l / 2 - 1e-6), 0 * lo_[:, 0]]); E = np.stack([lo_, (lo_ + up_) / 2 + o_ * min(t * 0.35, 0.0004), up_]); M.loft(E, {"parcel": "site_carton", "magazine": "site_pages"}.get(kind, "site_paper"), closed=True, sharp=80)          # envelopes are folded round at the edge, not cut
    if kind == "bill":                       # address window: the envelope is cut out 0.3 mm deep, film on the letter that has slipped a little
        q = [(wx[0], wy[0]), (wx[1], wy[0]), (wx[1], wy[1]), (wx[0], wy[1])]; g = lambda x, y, d: np.stack([x, y, lift(x, y) + t - d], -1); X, Y = np.meshgrid(xs[(xs > wx[0] - 1e-6) & (xs < wx[1] + 1e-6)], ys[(ys > wy[0] - 1e-6) & (ys < wy[1] + 1e-6)], indexing="ij"); f = quads(*X.shape); a, b = (Y - wy[0]) / (wy[1] - wy[0]), (wx[1] - X) / (wx[1] - wx[0]); M.add(g(X, Y, 0.0003).reshape(-1, 3), f, uv("window", a, b).reshape(-1, 2)[f], "site_mail_window")
        c = np.array(q); e = np.array([g(c[:, 0], c[:, 1], d) for d in (0.0, 0.0003)]); M.loft(e, "site_paper", closed=True, sharp=30)
        for (cx, cy), (dx, dy) in zip(q, ((1, 1), (-1, 1), (-1, -1), (1, -1))):          # round corners of the cut
            k = 0.0042; P = np.array([(cx, cy), (cx + dx * k, cy), (cx + dx * k * 0.30, cy + dy * k * 0.30), (cx, cy + dy * k)]); P = P if dx * dy > 0 else P[::-1]; V = np.column_stack([P, lift(P[:, 0], P[:, 1]) + t - 0.00004]); a, b = prnt(P[:, 0], P[:, 1]); f = np.array([(0, 1, 2), (0, 2, 3)] if dx * dy > 0 else [(3, 0, 1), (3, 1, 2)]); M.add(V, f, uv("bill", a, b)[f], face)
    if kind == "magazine":                   # the cover runs round the fold; pages at the open side, a few of them a little out of line
        T, B_ = top[0], bot[0]; q = lambda k: T * (1 - k) + B_ * k + np.array([-0.0030 * math.sin(k * math.pi), 0, 0]); P = np.stack([q(k) for k in (0, 0.25, 0.5, 0.75, 1.0)]); M.loft(P, face, uv=np.stack([uv("magazine", np.full(m, 0.5 - 0.004 * k), (ys + l / 2) / l) for k in range(5)]), sharp=80, flip=True)
        for k in range(3): e = 0.0014 - 0.0006 * k + G.uniform(-0.0003, 0.0003); u_ = np.array([w / 2 - 0.002, w / 2 + e]); L_ = [np.stack([np.full(m, v), ys * (1 - 0.004 * (k + 1)), lift(np.full(m, w / 2), ys) + float(pages(w / 2)) * (0.25 + 0.25 * k) + h_], 1) for v, h_ in ((u_[0], 0.0003), (u_[1], 0.0002), (u_[1], -0.0002), (u_[0], -0.0003))]; M.loft(np.stack(L_), "site_pages", sharp=30, flip=True)          # the inner sheets creep out a little
    if kind == "parcel":                     # label 4 x 6 inch, a bit crooked, follows the padding, one corner has come loose
        gx, gy = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 13), indexing="ij"); c, s = math.cos(0.035), math.sin(0.035); px, py = (gx - 0.5) * 0.1016, (gy - 0.5) * 0.1524; q, p = px * c - py * s + 0.004, px * s + py * c - 0.008; z = hi(q, p) + 0.0005 + 0.0020 * S.smooth((gx + gy - 1.72) / 0.28) + 0.0005 * np.exp(-((gy - 0.45 + 0.06 * gx) / 0.012) ** 2); f = quads(9, 13); M.add(np.stack([q, p, z], 2).reshape(-1, 3), f, uv("label", gx, gy).reshape(-1, 2)[f], "site_mail_label"); M.add(np.stack([q, p, z - 0.0001], 2).reshape(-1, 3), f[:, back], np.stack([q, p], 2).reshape(-1, 2)[f[:, back]], "site_paper")
    if lying is not None and lean:           # turned round its lower long edge until the other one touches the wall
        a_ = math.radians(lean); Q_ = np.array([(math.cos(a_), 0, -math.sin(a_)), (0, 1, 0), (math.sin(a_), 0, math.cos(a_))]); e_ = np.array([-w / 2, 0, 0]); M.parts = [((V - e_) @ Q_.T + e_, Fs, Us, N @ Q_.T, mi) for V, Fs, Us, N, mi in M.parts]
    S.obj(ctx, M, "mail_" + kind, root); ctx.hs(root, {"prop": True, "mass": mass, "mat": "cardboard" if kind == "parcel" else "paper", "collider": "compound", "name": name}); 
    if lying is None: h = max(float(top[..., 2].max()), 0.004); ctx.col(root, (w, l, h), (0, 0, h / 2)); return root
    if lean: ctx.col(root, (w, l, t), (-w / 2 + w / 2 * math.cos(a_) - t / 2 * math.sin(a_), 0, w / 2 * math.sin(a_) + t / 2 * math.cos(a_)), (0, -lean, 0)); return root
    for k in range(4):                       # thin plates that follow the bend, so that the pile lies still when the physics starts
        ya, yb = -l / 2 + l * k / 4, -l / 2 + l * (k + 1) / 4; u, v = (q.ravel() for q in np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(ya, yb, 7), indexing="ij")); A = np.column_stack([u, v - (ya + yb) / 2, np.ones(len(u))]); sx, sy, z0 = np.linalg.lstsq(A, lift(u, v), rcond=None)[0]; th = max(t * 0.9, 0.0006); ctx.col(root, (w * 0.98, l / 4 * 0.99, th), (0, (ya + yb) / 2, float(z0) + t / 2), (math.degrees(math.atan(sy)), -math.degrees(math.atan(sx)), 0))
    return root
