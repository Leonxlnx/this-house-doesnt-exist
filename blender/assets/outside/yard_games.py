"""Bean bag toss (Dave built the boards for the fourth and lent them) and Theo's tee. kind: board (look = a | b: 24 x 48 inches, hole of 6 inches 9 inches from the top, 12 inches high behind), beanbag (look = blue | rust | teal), tee (batting tee, softball on it is a prop of the layout).
Origin: ground, middle; the board falls towards -Y (from there one throws at it). TILT = its angle."""
from yard_kit import *
META = {"id": "yard_games", "size": [0.61, 1.20, 0.33], "room": "ext_yard", "prop": True}
L, W = 1.219, 0.610; TILT = math.degrees(math.asin((0.305 - 0.089) / L)); HOLE, RH = L / 2 - 0.229, 0.0762

def on_board(s):
    """(y, z) of the point s metres up the slope on the top of a board (s = 0 is its middle), in the frame of the board."""
    a = math.radians(TILT); return s * math.cos(a) - 0.057 * math.sin(a), 0.0445 + (L / 2 + s) * math.sin(a) + 0.057 * math.cos(a)

def board(ctx, seed=0, look="a"):
    """Half inch plywood on a frame of two by fours, the legs fold out behind. Scuffed where the bags slide."""
    root = ctx.root("yard_cornhole"); M = Y(); t = 0.0125; a = math.radians(TILT); T = move((0, 0, 0.0890 / 2 + (L / 2) * math.sin(a)), rx=TILT)          # frame of the board: y up the slope, z out of it; z = 0 is the middle of the frame timbers
    zt = 0.0445 + t; n = 40; ang = np.arange(n) / n * TAU; rc = np.array([(RH * math.cos(q), HOLE + RH * math.sin(q)) for q in ang]); M4 = lambda P: np.column_stack([P, np.full(len(P), zt)])
    # the top with its hole: ring of quads out to a square round the hole, then rectangles
    s = 0.140; sq = []
    for q in ang: c, d = math.cos(q), math.sin(q); k = s / max(abs(c), abs(d)); sq.append((c * k, HOLE + d * k))
    sq = np.array(sq); V = np.concatenate([M4(rc), M4(sq)]); i = np.arange(n); j = (i + 1) % n; F = np.stack([i, n + i, n + j, j], 1); uv = lambda V: np.stack([V[:, 0] / W + 0.5, V[:, 1] / L + 0.5], 1); cell = f"#board_{look}!"; M.add(V, F, uv(V)[F], cell, M=T)
    for x0, x1, y0, y1 in ((-W / 2, -s, HOLE - s, HOLE + s), (s, W / 2, HOLE - s, HOLE + s), (-W / 2, W / 2, HOLE + s, L / 2), (-W / 2, W / 2, -L / 2, HOLE - s)): V = np.array([(x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt)]); F = np.array([[0, 1, 2, 3]]); M.add(V, F, uv(V)[F], cell, M=T)
    M.loft(np.array([np.column_stack([rc, np.full(n, zt)]), np.column_stack([rc, np.full(n, zt - t)])]), "#ashwood", closed=True, M=T, sharp=60); e = np.array([(-W / 2, -L / 2), (W / 2, -L / 2), (W / 2, L / 2), (-W / 2, L / 2)]); M.loft(np.array([np.column_stack([e, np.full(4, zt - t)]), np.column_stack([e, np.full(4, zt)])]), "#ashwood", closed=True, M=T, sharp=30); M.add(np.column_stack([e, np.full(4, zt - t)]), np.array([[3, 2, 1, 0]]), e[[3, 2, 1, 0]][None], "#ashwood", M=T)
    lum = "garage_lumber"
    for sx in (-1, 1): M.plank((sx * (W / 2 - 0.019), -L / 2, 0), (sx * (W / 2 - 0.019), L / 2, 0), 0.038, 0.089, lum, bev=0.003, seed=seed + 3 + sx, M=T)
    for y in (-L / 2 + 0.019, L / 2 - 0.019): M.plank((-W / 2 + 0.038, y, 0), (W / 2 - 0.038, y, 0), 0.038, 0.089, lum, bev=0.003, seed=seed + 9, M=T)
    top = (T @ np.array([0, L / 2 - 0.075, 0, 1]))[:3]
    for sx in (-1, 1): x = sx * (W / 2 - 0.058); M.plank((x, top[1] + 0.012, 0.0), (x, top[1], top[2] + 0.030), 0.089, 0.038, lum, up=(1, 0, 0), bev=0.003, seed=seed + 20 + sx); M.rod((sx * (W / 2 + 0.004), top[1], top[2]), (sx * (W / 2 - 0.084), top[1], top[2]), 0.0050, "#steel", 8); M.nut((sx * (W / 2), top[1], top[2]), 0.0105, 0.007, "#steel", 6, axis=(0, 90 * sx, 0))
    zz = min(float((p[0][:, 2]).min()) for p in M.parts); M.done(ctx, "yard_cornhole", root, at=(0, 0, -zz)); up = -zz; o = lambda x, y, z: tuple((T @ np.array([x, y, z, 1]))[:3] + [0, 0, up]); C = lambda sz, x, y, z: S.col(ctx, root, sz, o(x, y, z), (TILT, 0, 0), mat="wood"); zc = zt - t / 2
    C((W, HOLE - RH + L / 2, t), 0, (HOLE - RH - L / 2) / 2, zc); C((W, L / 2 - HOLE - RH, t), 0, (L / 2 + HOLE + RH) / 2, zc)
    for sx in (-1, 1): C((W / 2 - RH, 2 * RH, t), sx * (W / 2 + RH) / 2, HOLE, zc); C((0.038, L, 0.089), sx * (W / 2 - 0.019), 0, 0); S.col(ctx, root, (0.038, 0.089, 0.300), (sx * (W / 2 - 0.058), top[1] + 0.006, 0.150), mat="wood")
    return prop(ctx, root, "bean bag board", 11.5, "wood", (0, 0.05, 0.14), friction=0.45)

def beanbag(ctx, seed=0, look="blue"):
    """6 x 6 inches, a pound of corn in it: it lies flat and slumps to one side."""
    root = ctx.root("yard_beanbag"); M = Y(); cell = {"blue": "$bag_blue", "rust": "$bag_rust", "teal": "$swim_teal"}[look]; g = rng("beanbag", seed); a = g.uniform(0, TAU); dx, dy = 0.10 * math.cos(a), 0.10 * math.sin(a)
    def bend(P): q = P.copy(); u = (P[..., 0] * math.cos(a) + P[..., 1] * math.sin(a)) / 0.076; q[..., 2] = P[..., 2] * (1 + 0.38 * u); q[..., 0] += 0.004 * np.sin(38 * P[..., 1] + a); return q
    M.pad(0.150, 0.150, 0.036, cell, seed=seed + 200, n=10, dent=-0.10, edge=4.0, r=0.012, wrinkle=0.0020, bend=bend); M.done(ctx, "yard_beanbag", root); S.col(ctx, root, (0.128, 0.128, 0.030), (0, 0, 0.0155)); return prop(ctx, root, "bean bag", 0.44, "fabric", (dx * 0.1, dy * 0.1, 0.014), friction=0.85, restitution=0.02)

def tee(ctx, seed=0):
    """Rubber home plate with a telescope tube, 62 cm high now; its top is worn by the bat."""
    root = ctx.root("yard_tee"); M = Y(); P = np.array([(-0.215, 0.215), (-0.215, 0.0), (0.0, -0.215), (0.215, 0.0), (0.215, 0.215)]); M.prism(P, 0.0, 0.020, "#black", bev=0.006, bottom=True); M.lathe([(0.040, 0.019), (0.034, 0.030), (0.0205, 0.040), (0.0205, 0.360), (0.0225, 0.362), (0.0225, 0.385), (0.0175, 0.388)], "#black", 20, sharp=45, M=move((0, 0.06, 0))); M.rod((0, 0.06, 0.380), (0, 0.06, 0.560), 0.0165, "#grey", 16); M.lathe([(0.0170, 0.545), (0.0195, 0.548), (0.0200, 0.600), (0.0260, 0.618), (0.0275, 0.624), (0.0245, 0.625), (0.0140, 0.606)], "#orange_pl", 20, sharp=50, M=move((0, 0.06, 0)))
    M.done(ctx, "yard_tee", root); S.col(ctx, root, (0.42, 0.26, 0.020), (0, 0.085, 0.010)); S.col(ctx, root, (0.22, 0.17, 0.020), (0, -0.090, 0.010)); S.col(ctx, root, (0.040, 0.040, 0.590), (0, 0.06, 0.310)); [S.col(ctx, root, (0.008, 0.046, 0.020), (0.0215 * math.cos(q), 0.06 + 0.0215 * math.sin(q), 0.612), (0, 0, math.degrees(q))) for q in (0.0, TAU / 4, TAU / 2, 3 * TAU / 4)]; return prop(ctx, root, "batting tee", 2.4, "rubber", (0, 0.05, 0.10))

build = assembler({"board": board, "beanbag": beanbag, "tee": tee})
