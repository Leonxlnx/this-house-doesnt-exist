"""Garden tools at the outside wall of the garage. kind:
spade, fork, hoe      they lean: origin = foot of the wall, wall = plane y = 0 behind the tool (the tool stands in front of it, -Y). lean = degrees from upright, roll = degrees to the side. Lowest point z = 0, the upper end touches the wall, both computed from the mesh.
wheelbarrow           stands on wheel and legs, wheel at -Y, mulch of the spring still in it (fill 0..1)
loppers, kneeler      lie on the ground
leaf_bag              paper sack for the yard waste, clippings of Thursday in it (fill = height share)
All props."""
from yard_kit import *
META = {"id": "yard_garden", "size": [0.66, 1.52, 0.66], "room": "ext_yard", "prop": True}

def leaning(ctx, root, M, bars, lean, roll, name):
    """Turns the upright tool to the wall. bars: [(a, b, w, h), ...] colliders along the upright tool."""
    T = move(rx=-lean, ry=roll); V = np.concatenate([p[0] for p in M.parts]) @ T[:3, :3].T; T = move((0, -V[:, 1].max() - 0.0015, -V[:, 2].min())) @ T
    M.parts = [(v @ T[:3, :3].T + T[:3, 3], f, u, n @ T[:3, :3].T, i) for v, f, u, n, i in M.parts]
    M.done(ctx, "yard_" + name, root); f = lambda p: (T @ np.array([*p, 1.0]))[:3]
    for a, b, w, h in bars: rail_col(ctx, root, f(a), f(b), w, h, up=T[:3, 1])
    return T

def shaft(M, z0, z1, r=0.0165, mat="#ashwood"): return M.tube([(0, 0, z) for z in np.linspace(z0, z1, 5)], [r * k for k in (1.0, 0.99, 0.97, 0.98, 1.0)], mat, 12)
def dgrip(M, z, yoke, bar):
    """D handle, 12 cm high, its bar 9 cm wide."""
    M.lathe([(0.0185, z - 0.055), (0.0195, z - 0.05), (0.0195, z), (0.010, z + 0.012), (0, z + 0.012)], yoke, 14); [M.pipe([(s * 0.004, 0, z), (s * 0.048, 0, z + 0.040), (s * 0.050, 0, z + 0.105)], 0.0085, yoke, 8, 0.02, flat=0.8) for s in (-1, 1)]; M.rod((-0.055, 0, z + 0.100), (0.055, 0, z + 0.100), 0.0140, bar, 12)
def socket(M, z0, z1, mat): M.lathe([(0.012, z0), (0.0165, z0 + 0.03), (0.0195, z0 + 0.09), (0.0195, z1 - 0.002), (0.0172, z1)], mat, 14); M.screw((0, -0.0190, z1 - 0.022), (0, -1, 0), 0.0045)

def spade(ctx, seed=0, lean=13.0, roll=3.0):
    root = ctx.root("yard_spade"); M = Y(); u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 7), indexing="ij"); w = 0.095 * (1 - 0.07 * (1 - v)); X = u * w; Z = v * 0.290 - 0.022 * (1 - v) ** 3 * (1 - u ** 2); Yy = 0.016 * (1 - u ** 2) - 0.010 * v * (1 - v) * 4 - 0.008 * np.exp(-((u / 0.16) ** 2)) * v; P = np.stack([X, Yy, Z], 2)
    M.skin(P, "#blade", X + 0.1, Z, back="#blade", gap=0.0020, sharp=50); [M.box((0.068, 0.018, 0.0030), (s * 0.057, 0.007, 0.2905), "#blade", 0.001) for s in (-1, 1)]
    socket(M, 0.225, 0.400, "#blade"); shaft(M, 0.385, 0.890); dgrip(M, 0.885, "#black", "#black"); T = leaning(ctx, root, M, [((0, 0.008, -0.015), (0, 0.004, 0.29), 0.185, 0.020), ((0, 0, 0.29), (0, 0, 0.89), 0.036, 0.036), ((0, 0, 0.89), (0, 0, 0.995), 0.110, 0.028)], lean, roll, "spade")
    return prop(ctx, root, "spade", 1.9, "metal", tuple(float(q) for q in (T @ np.array([0, 0, 0.36, 1]))[:3]), friction=0.75)

def fork(ctx, seed=0, lean=16.0, roll=-5.0):
    root = ctx.root("yard_fork"); M = Y(); t = np.linspace(0, 1, 7)
    for i, x in enumerate((-0.082, -0.0275, 0.0275, 0.082)): M.tube([(x * (0.94 + 0.06 * k), -0.030 * math.sin(k * 2.6) * 0.8 + (0.006 if i == 2 else 0) * (1 - k), 0.300 * k) for k in t], [0.0018, *(0.0042 + 0.0018 * t[1:])], "#blade", 6)          # one tine is bent a little
    M.pipe([(-0.082, 0.0 - 0.030 * math.sin(2.6) * 0.8, 0.298), (-0.030, -0.010, 0.318), (0.030, -0.010, 0.318), (0.082, -0.030 * math.sin(2.6) * 0.8, 0.298)], 0.0068, "#blade", 8, 0.02); socket(M, 0.312, 0.470, "#green"); shaft(M, 0.455, 0.905); dgrip(M, 0.900, "#green", "#ashwood")
    T = leaning(ctx, root, M, [((0, -0.012, 0.0), (0, -0.010, 0.31), 0.175, 0.024), ((0, 0, 0.31), (0, 0, 0.90), 0.036, 0.036), ((0, 0, 0.90), (0, 0, 1.01), 0.110, 0.028)], lean, roll, "fork"); return prop(ctx, root, "garden fork", 1.7, "metal", tuple(float(q) for q in (T @ np.array([0, 0, 0.40, 1]))[:3]), friction=0.75)

def hoe(ctx, seed=0, lean=11.0, roll=6.0):
    root = ctx.root("yard_hoe"); M = Y(); M.pipe([(0, 0, 0.215), (0, 0, 0.120), (0, -0.022, 0.066), (0, -0.040, 0.060)], 0.0060, "#blade", 8, 0.03); A = move((0, -0.0700, 0.034), rx=38); M.box((0.158, 0.100, 0.0024), (0, 0, 0), "#blade", 0.0008, M=A)          # blade: cutting edge down and to the front
    M.lathe([(0.008, 0.170), (0.0150, 0.176), (0.0150, 0.262), (0.0138, 0.264)], "yard_rust", 12); M.tube([(0.004 * math.sin(3 * q), 0, 0.250 + 1.170 * q) for q in np.linspace(0, 1, 8)], [0.0138, 0.0135, 0.0132, 0.0130, 0.0130, 0.0132, 0.0140, 0.0120], "#ashwood", 10)
    T = leaning(ctx, root, M, [((0, -0.110, 0.004), (0, -0.032, 0.064), 0.155, 0.012), ((0, 0, 0.09), (0, 0, 1.42), 0.028, 0.028)], lean, roll, "hoe"); return prop(ctx, root, "hoe", 1.1, "wood", tuple(float(q) for q in (T @ np.array([0, 0, 0.62, 1]))[:3]), friction=0.75)

# ---- wheelbarrow, 6 cubic feet
AX, RW, G0, G1 = (-0.560, 0.200), 0.200, (-0.640, 0.262), (0.780, 0.575)          # axle (y, z), wheel, ends of the handles (y, z)
SL = math.degrees(math.atan2(G1[1] - G0[1], G1[0] - G0[0]))
def hz(y): return G0[1] + (y - G0[0]) / (G1[0] - G0[0]) * (G1[1] - G0[1])
def hx(y): return 0.082 + (y - G0[0]) / (G1[0] - G0[0]) * 0.200
def wheelbarrow(ctx, seed=0, fill=0.35):
    root = ctx.root("yard_wheelbarrow"); M = Y(); g = rng("barrow", seed); H = 0.019
    M.lathe([(0.045, -0.036), (0.128, -0.022), (0.132, -0.030), (0.146, -0.044), (0.172, -0.049), (0.190, -0.040), (RW, -0.016), (RW, 0.016), (0.190, 0.040), (0.172, 0.049), (0.146, 0.044), (0.132, 0.030), (0.128, 0.022), (0.045, 0.036)], "#black", 28, M=move((0, AX[0], AX[1]), ry=90), sharp=55); M.lathe([(0.0, -0.0375), (0.046, -0.0370), (0.127, -0.0230), (0.127, 0.0230), (0.046, 0.0370), (0, 0.0375)], "#yellow", 24, M=move((0, AX[0], AX[1]), ry=90), sharp=30); M.rod((-0.105, *AX), (0.105, *AX), 0.0080, "yard_rust", 8)
    for s in (-1, 1):
        M.plank((s * hx(G0[0]), *G0), (s * hx(G1[0]), *G1), 0.038, 0.038, "garage_lumber_old", bev=0.006, seed=seed + 5 + s); M.beam((s * 0.096, AX[0], AX[1] - 0.012), (s * hx(AX[0]), AX[0], hz(AX[0]) - 0.015), 0.030, 0.004, "yard_rust", up=(s, 0, 0), bev=0.0008)
        a = np.array([hx(G1[0] - 0.13), G1[0] - 0.13, hz(G1[0] - 0.13)]); b = np.array([hx(G1[0]), *G1]); d = unit(b - a); M.rod((s * a[0], a[1], a[2]), (s * (b + d * 0.012)[0], *(b + d * 0.012)[1:]), 0.0245, "#black", 12)          # rubber grips over the square ends
        y0, y1 = 0.120, 0.470; M.pipe([(s * (hx(y0) + 0.004), y0, hz(y0) - H), (s * 0.235, 0.225, 0.0085), (s * 0.235, 0.345, 0.0085), (s * (hx(y1) + 0.004), y1, hz(y1) - H)], 0.0085, "#black", 8, 0.045); M.beam((s * hx(0.02), 0.02, hz(0.02) - H - 0.002), (s * 0.234, 0.300, 0.030), 0.020, 0.003, "#black", up=(1, 0, 0), bev=0.0006)
    M.beam((-0.232, 0.285, 0.115), (0.232, 0.285, 0.115), 0.022, 0.003, "#black", up=(0, 1, 0), bev=0.0006); M.beam((-hx(0.40), 0.40, hz(0.40) - H - 0.002), (hx(0.40), 0.40, hz(0.40) - H - 0.002), 0.030, 0.003, "#black", bev=0.0006)
    # tray: its floor lies on the handles, parallel to them; rim higher in front
    T = move((0, 0, hz(0.0) + H / math.cos(math.radians(SL)) + 0.0012), rx=SL); zr = lambda y: 0.235 - 0.155 * y          # height of the rim over the floor: 0.31 in front, 0.165 behind
    def ring(w, y0, y1, z, r=0.055): p = S.rounded(w, y1 - y0, r, 5) + [0, (y0 + y1) / 2]; return np.column_stack([p, z(p[:, 1]) if callable(z) else np.full(len(p), z)])
    e = 0.0014; rings = [ring(0.400, -0.285, 0.165, 0.0), ring(0.440, -0.312, 0.185, 0.012), ring(0.545, -0.425, 0.300, lambda y: 0.52 * zr(y)), ring(0.655, -0.545, 0.420, zr), ring(0.655 - 2 * e, -0.545 + e, 0.420 - e, lambda y: zr(y) + 0.0002), ring(0.545 - 2 * e, -0.425 + e, 0.300 - e, lambda y: 0.52 * zr(y) + e), ring(0.440 - 2 * e, -0.312 + e, 0.185 - e, 0.012 + e), ring(0.400 - 2 * e, -0.285 + e, 0.165 - e, e)]
    M.loft(np.array(rings[:4]), "#green", closed=True, M=T, sharp=50); M.loft(np.array(rings[3:6]), "#green", closed=True, M=T, sharp=50); M.loft(np.array(rings[5:]), "yard_rust", closed=True, M=T, sharp=50); lo, hi = rings[0], rings[-1]; q = S.ears(lo[:, :2]); M.add(lo, q[:, ::-1], lo[q[:, ::-1]][..., :2], "#green", M=T); M.add(hi, q, hi[q][..., :2], "yard_rust", M=T)
    R = rings[3].copy(); R[:, 2] += 0.002; M.tube(R, 0.0055, "#green", 6, closed=True, M=T); [M.lathe([(0.009, 0), (0.007, 0.0025), (0, 0.0030)], "#steel", 8, M=T @ move((sx * hx(y) * 0.98, y, e))) for sx in (-1, 1) for y in (-0.200, 0.080)]; c, sn = math.cos(math.radians(25.1)), math.sin(math.radians(25.1)); M.card("#sled!", 0.180, 0.180 * cell_size("#sled")[1] / cell_size("#sled")[0], T @ frame((0.300 + 0.002 * c, -0.060, 0.1857 - 0.002 * sn), (c, 0, -sn), (0, 1, 0)))          # the name in paint pen on the side: it is lent out a lot
    M.done(ctx, "yard_wheelbarrow", root)
    if fill > 0:          # a heap of old mulch, slid to the front, with a dip where somebody took a shovel of it
        n = 13; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); s = 1 - 0.29 * np.clip(U ** 2 + V ** 2 - 1, 0, 1); k = 0.035 + 0.55 * 0.235 * fill * 1.6; g2 = np.clip(k / (0.52 * 0.235), 0, 1); hw = 0.215 + 0.052 * g2 - 0.012; y0, y1 = -0.300 - 0.110 * g2 + 0.012, 0.175 + 0.105 * g2 - 0.016; X, Yy = U * hw * s, (y0 + y1) / 2 + V * (y1 - y0) / 2 * s; e2 = np.clip(1 - np.maximum(np.abs(U), np.abs(V)) ** 4, 0, 1)
        Z = k * (1 + 0.35 * e2) - 0.16 * Yy * e2 - 0.045 * np.exp(-((X - 0.06) / 0.075) ** 2 - ((Yy - 0.05) / 0.07) ** 2) * e2 + 0.007 * g.uniform(-1, 1, X.shape) * e2; q = Y(); q.skin(np.stack([X, Yy, Z], 2), "green_mulch", X, Yy, M=T); q.done(ctx, "yard_barrow_mulch", root); S.col(ctx, root, (2 * hw * 0.86, (y1 - y0) * 0.86, k), tuple((T @ np.array([0, (y0 + y1) / 2, k / 2, 1]))[:3]), (SL, 0, 0), mat="food_soft")
    C = lambda sz, p, rx=0.0, ry=0.0, rz=0.0: S.col(ctx, root, sz, tuple((T @ np.array([*p, 1.0]))[:3]), euler(T @ move(rz=rz, ry=ry, rx=rx)))
    C((0.41, 0.46, 0.010), (0, -0.060, 0.004)); [C((0.010, 0.80, 0.262), (sx * 0.268, -0.055, 0.125), ry=sx * 25.5) for sx in (-1, 1)]; C((0.52, 0.010, 0.386), (0, -0.4285, 0.166), rx=37.2); C((0.52, 0.010, 0.283), (0, 0.3025, 0.091), rx=-56.0)
    [S.col(ctx, root, (0.090, 0.366, 0.150), (0, AX[0], AX[1]), (r, 0, 0), mat="rubber") for r in (0, 45, 90, 135)]
    for s in (-1, 1): rail_col(ctx, root, (s * hx(G0[0]), *G0), (s * hx(G1[0]), *G1), 0.040, mat="wood"); rail_col(ctx, root, (s * 0.235, 0.215, 0.010), (s * 0.235, 0.355, 0.010), 0.020); rail_col(ctx, root, (s * 0.235, 0.225, 0.02), (s * hx(0.14), 0.13, hz(0.13)), 0.018); rail_col(ctx, root, (s * 0.235, 0.345, 0.02), (s * hx(0.46), 0.46, hz(0.46)), 0.018)
    return prop(ctx, root, "wheelbarrow", 19.0 + 14.0 * fill, "metal", (0, -0.06, 0.36), friction=0.7)

def loppers(ctx, seed=0, open=24.0):
    """Loppers, 72 cm, left half open in the grass. Lying: pivot at the origin of the arms, blades to -Y."""
    root = ctx.root("yard_loppers"); M = Y(); z = 0.0165; a = open / 2
    for s, zb in ((-1, 0.0035), (1, -0.0035)):
        T = move((0, -0.22, z), rz=-s * a); M.pipe([(0, -0.02, zb), (s * 0.004, 0.06, zb), (s * 0.030, 0.13, 0), (s * 0.022, 0.40, 0)], 0.0095, "#grey", 10, 0.05, M=T, flat=0.9); M.rod((s * 0.0235, 0.345, 0), (s * 0.018, 0.545, 0), 0.0155, "#orange_pl", 12, M=T)
        P = np.array([(0.012, 0.0), (0.017, -0.030), (0.010, -0.062), (-0.012, -0.095), (-0.016, -0.088), (-0.012, -0.050), (-0.016, 0.0), (0, 0.012)]) * [s, 1]; P = P if s < 0 else P[::-1]; P = P if (np.roll(P[:, 0], -1) - P[:, 0]).dot(np.roll(P[:, 1], -1) + P[:, 1]) < 0 else P[::-1]; M.prism(P, zb - 0.0022, zb + 0.0022, "#blade", bev=0.0008, M=T, bottom=True)
    M.nut((0, -0.22, z + 0.0090), 0.0085, 0.006, "#steel", 6); M.lathe([(0.013, 0), (0.013, 0.0145), (0, 0.0145)], "#blade", 14, M=move((0, -0.22, z - 0.0075))); lo = min(float(p[0][:, 2].min()) for p in M.parts); M.done(ctx, "yard_loppers", root, at=(0, 0, -lo))
    for s in (-1, 1): d = math.radians(-s * a); f = lambda x, y: (x * math.cos(d) - y * math.sin(d), -0.22 + x * math.sin(d) + y * math.cos(d), z - lo); rail_col(ctx, root, f(s * 0.028, 0.10), f(s * 0.019, 0.545), 0.026)
    S.col(ctx, root, (0.050, 0.11, 0.016), (0, -0.265, z - lo)); return prop(ctx, root, "loppers", 1.1, "metal", (0, 0.02, 0.014))

def kneeler(ctx, seed=0):
    """Foam pad to kneel on, 42 x 20 x 3 cm, two hollows of knees and a grip hole that is only printed."""
    root = ctx.root("yard_kneeler"); M = Y(); w, d, h = 0.420, 0.200, 0.030; n, m = 15, 9; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij"); s = np.maximum(np.abs(U), np.abs(V)) / np.maximum(np.hypot(U ** 4, V ** 4) ** 0.25, 1e-6); X, Yy = U * s * w / 2, V * s * d / 2; X, Yy = np.clip(X, -w / 2, w / 2), np.clip(Yy, -d / 2, d / 2)
    Z = h - 0.0075 * (np.exp(-((X - 0.085) / 0.055) ** 2 - (Yy / 0.05) ** 2) + np.exp(-((X + 0.090) / 0.055) ** 2 - ((Yy - 0.008) / 0.05) ** 2)); M.skin(np.stack([X, Yy, Z], 2), "#green", X, Yy); e = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]; R = np.array([(X[i, j], Yy[i, j], Z[i, j]) for i, j in e]); L = R.copy(); L[:, 2] = 0
    M.loft(np.array([L, R]), "#green", closed=True, sharp=40); M.done(ctx, "yard_kneeler", root); S.col(ctx, root, (w - 0.01, d - 0.01, 0.026), (0, 0, 0.013)); return prop(ctx, root, "kneeling pad", 0.09, "foam", friction=0.9)

def leaf_bag(ctx, seed=0, fill=0.55):
    """Lawn bag of brown paper, 41 x 30 x 74 cm as it stands now, top edge turned out once, sides buckled where the wet clippings push."""
    root = ctx.root("yard_leaf_bag"); M = Y(); g = rng("leafbag", seed); H, w, d = 0.74, 0.405, 0.300; ph = g.uniform(0, 6, 6); zs = np.array([0.0, 0.012, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.68, H]); P0 = S.rounded(w, d, 0.022, 4); P0 = S.even(np.vstack([P0, P0[:1]]), 0.044)[:-1]; n = len(P0); an = np.arctan2(P0[:, 1] / d, P0[:, 0] / w)
    def ring(z, off=0.0):
        k = z / H; bulge = 0.055 * math.sin(math.pi * min(1, k / max(fill, 0.2) * 0.62)) * (1 if k < fill * 1.3 else 0.35); f = 1 + bulge * (1 - 0.6 * np.abs(np.sin(2 * an)) ** 2) - (0.05 * max(0, k - fill)) ; cr = 0.0045 * np.sin(5 * an + ph[0] + 9 * k) * math.sin(math.pi * k) + 0.0035 * np.sin(11 * an + ph[1] - 21 * k) * min(1, 3 * k); u = P0 / np.linalg.norm(P0, axis=1, keepdims=True); q = P0 * (f * (0.985 if z < 0.005 else 1.0))[..., None] + u * (cr + off)[:, None]; return np.column_stack([q[:, 0] + 0.022 * k ** 2, q[:, 1] - 0.012 * k ** 2, np.full(n, z) + (0.006 * np.sin(2 * an + ph[2]) if z > 0.6 else 0)])
    out = [ring(z) for z in zs]; lip = [ring(H, 0.004) + [0, 0, 0.003], ring(H, 0.007) + [0, 0, -0.004], ring(H - 0.055, 0.010)]; M.loft(np.array(out + lip), "#kraft", closed=True, sharp=60); inn = [ring(z, -0.0014) for z in zs[::-1] if z > H * fill - 0.09]; M.loft(np.array([out[-1], *inn]), "#kraft", closed=True, sharp=60); B = out[0]; q = S.ears(B[:, :2]); M.add(B, q[:, ::-1], B[q[:, ::-1]][..., :2], "#kraft"); M.done(ctx, "yard_leaf_bag", root)
    zt = H * fill; R = ring(zt, -0.003); c = np.array([R[:, 0].mean(), R[:, 1].mean()]); m = 6; rows = np.array([np.column_stack([c + (R[:, :2] - c) * (1 - k), zt + 0.055 * (1 - (1 - k) ** 2) + 0.010 * g.uniform(-1, 1, n) * (0 < k < 1)]) for k in np.linspace(0, 0.995, m)]); K = Y(); K.loft(rows, "green_lawn", closed=True, sharp=70); K.done(ctx, "yard_leaf_bag_fill", root)
    S.col(ctx, root, (w, d, zt + 0.03), (0.006, -0.004, (zt + 0.03) / 2)); [S.col(ctx, root, (0.010, d, H - zt), (s * w / 2 + 0.014, -0.008, (H + zt) / 2)) for s in (-1, 1)]; [S.col(ctx, root, (w, 0.010, H - zt), (0.014, s * d / 2 - 0.008, (H + zt) / 2)) for s in (-1, 1)]
    return prop(ctx, root, "yard waste bag", 7.5, "paper", (0.004, 0, zt * 0.45), friction=0.8)

build = assembler({"wheelbarrow": wheelbarrow, "spade": spade, "fork": fork, "hoe": hoe, "loppers": loppers, "kneeler": kneeler, "leaf_bag": leaf_bag})
