"""Big cooler of the party. kind: cooler (48 quarts, red with a white lid, 60 x 36 x 40 cm; ice up to ICE, melt water below, lid = joint, open = degrees it was left at), cube (one loose ice cube, a prop, n = shape), scoop (metal ice scoop).
Origin: ground, middle, the opening side looks to -Y (hinge at the back). Cans of the layout stand and lie on the ice: its collider has the height ICE."""
from yard_kit import *
META = {"id": "yard_cooler", "size": [0.64, 0.38, 0.42], "room": "ext_yard", "prop": True}
W, D, H, T, ICE = 0.585, 0.345, 0.355, 0.030, 0.205

def cube_mesh(M, s, T4, mat, G, bev=0.26):
    """Ice cube of a tray: walls lean, corners melted round. 44 triangles."""
    q = S.Mesh(); q.box((s, s * 0.88, s * 0.80), (0, 0, 0), "x", s * bev); V, Fs, Us, _, _ = q.parts[0]; V = V * (1 - 0.13 * (V[:, 2:3] / s + 0.4)) * G.uniform(0.94, 1.05, V.shape); M.add(V, Fs, Us, mat, M=T4, sharp=75)

def cooler(ctx, seed=0, open=74):
    root = ctx.root("yard_cooler"); M = Y(); g = rng("cooler", seed); rg = lambda w, d, z, r=0.040: np.column_stack([S.rounded(w, d, r, 5), np.full(24, z)])
    M.loft(np.array([rg(W - 0.050, D - 0.045, 0.004), rg(W - 0.030, D - 0.026, 0.008), rg(W - 0.022, D - 0.020, 0.030), rg(W - 0.012, D - 0.010, 0.150), rg(W - 0.004, D - 0.004, H - 0.030), rg(W + 0.006, D + 0.006, H - 0.024), rg(W + 0.006, D + 0.006, H - 0.004), rg(W, D, H)]), "#red", closed=True, sharp=50); P = S.rounded(W - 0.050, D - 0.045, 0.040, 5); T3 = S.ears(P); M.add(np.column_stack([P, np.full(24, 0.004)]), T3[:, ::-1], P[T3[:, ::-1]], "#red")
    iw, idp = W - 2 * T, D - 2 * T; M.loft(np.array([rg(W, D, H), rg(iw + 0.008, idp + 0.008, H - 0.001, 0.028), rg(iw, idp, H - 0.006, 0.026), rg(iw - 0.024, idp - 0.020, 0.046, 0.024), rg(iw - 0.050, idp - 0.046, 0.036, 0.020)]), "#white", closed=True, sharp=45); P = S.rounded(iw - 0.050, idp - 0.046, 0.020, 5); T3 = S.ears(P); M.add(np.column_stack([P, np.full(24, 0.036)]), T3, P[T3], "#white")
    for sx in (-1, 1):
        for sy in (-1, 1): M.box((0.060, 0.040, 0.008), (sx * 0.225, sy * 0.120, 0.004), "#black", 0.002)
        M.box((0.016, 0.130, 0.040), (sx * (W / 2 + 0.002), 0, 0.262), "#red", 0.006, round_=True); M.pipe([(sx * (W / 2 + 0.004), -0.100, 0.262), (sx * (W / 2 + 0.016), -0.100, 0.215), (sx * (W / 2 + 0.016), 0.100, 0.215), (sx * (W / 2 + 0.004), 0.100, 0.262)], 0.0075, "#white", 8, 0.03)          # handles hang down
    M.card("#coolertag!", 0.150, 0.047, move((0.0, -(D / 2 - 0.0030), 0.240), rx=88.6)); M.lathe([(0.017, 0), (0.017, 0.010), (0.013, 0.013), (0, 0.013)], "#white", 16, M=move((-(W / 2 - 0.012), 0.085, 0.052), ry=-90)); M.done(ctx, "yard_cooler_box", root)
    # ice of a bag, two hours old: a heap of cubes over a lump that has frozen together, water below it
    I = Y(); n, m = 15, 11; X, Yy = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij"); hx, hy = (iw - 0.018) / 2, (idp - 0.016) / 2; Z = ICE - 0.022 + 0.010 * g.uniform(-1, 1, X.shape) + 0.012 * X; Z[0] = Z[-1] = ICE - 0.050; Z[:, 0] = Z[:, -1] = ICE - 0.048; I.skin(np.stack([X * hx, Yy * hy, Z], 2), "yard_ice", X * hx, Yy * hy)
    for i in range(58): x, y = g.uniform(-hx + 0.022, hx - 0.022), g.uniform(-hy + 0.022, hy - 0.022); cube_mesh(I, g.uniform(0.023, 0.034), move((x, y, ICE - 0.018 + 0.012 * x / hx + 0.012 * g.random()), rz=g.uniform(0, 360), ry=g.uniform(-50, 50), rx=g.uniform(-50, 50)), "yard_ice", g)
    I.done(ctx, "yard_cooler_ice", root); W_ = Y(); P = S.rounded(iw - 0.012, idp - 0.012, 0.022, 5); T3 = S.ears(P); W_.add(np.column_stack([P, np.full(24, ICE - 0.034)]), T3, P[T3], "out_water"); W_.done(ctx, "yard_cooler_water", root)
    # lid with a hollow for cups, foam inside
    L = Y(); y0 = -D / 2 - 0.006; rl = lambda w, d, z, r=0.040: np.column_stack([S.rounded(w, d, r, 5) + [0, y0], np.full(24, z)]); L.loft(np.array([rl(iw - 0.010, idp - 0.010, -0.014, 0.024), rl(iw - 0.006, idp - 0.006, 0.001, 0.024), rl(W + 0.010, D + 0.010, 0.001), rl(W + 0.018, D + 0.018, 0.005), rl(W + 0.018, D + 0.018, 0.030), rl(W + 0.004, D + 0.004, 0.043), rl(W - 0.050, D - 0.050, 0.045), rl(W - 0.062, D - 0.062, 0.040), rl(W - 0.090, D - 0.090, 0.039)]), "#white", closed=True, sharp=45)
    for z, w, d, r, up in ((-0.014, iw - 0.010, idp - 0.010, 0.024, False), (0.039, W - 0.090, D - 0.090, 0.040, True)): P = S.rounded(w, d, r, 5) + [0, y0]; T3 = S.ears(P); q = T3 if up else T3[:, ::-1]; L.add(np.column_stack([P, np.full(24, z)]), q, P[q], "#white")
    L.box((0.120, 0.020, 0.012), (0, y0 - D / 2 - 0.014, 0.012), "#white", 0.004, round_=True); [L.rod((sx * 0.170, 0.004, 0.004), (sx * 0.230, 0.004, 0.004), 0.0065, "#white", 10) for sx in (-1, 1)]
    ld = L.done(ctx, "yard_cooler_lid", root, at=(0, D / 2 + 0.006, H + 0.003), rot=(-open, 0, 0)); ctx.hs(ld, {"joint": "hinge", "axis": "-x", "min": 0, "max": 104, "rest": open, "name": "cooler lid", "feel": "lid", "mass": 1.5, "friction": 0.5, "part": "lid"}); S.col(ctx, ld, (W + 0.016, D + 0.016, 0.040), (0, y0, 0.022), mat="plastic")
    C = lambda *a: S.col(ctx, root, *a); C((W - 0.03, D - 0.03, ICE - 0.018), (0, 0, (ICE - 0.018) / 2 + 0.003))
    for s in (-1, 1): C((T, D, H - 0.01), (s * (W / 2 - T / 2), 0, H / 2 + 0.002)); C((W - 2 * T, T, H - 0.01), (0, s * (D / 2 - T / 2), H / 2 + 0.002))
    return prop(ctx, root, "cooler", 12.5, "plastic", (0, 0, 0.14), friction=0.7)

def cube(ctx, seed=0):
    root = ctx.root("yard_ice_cube"); M = Y(); g = rng("cube", seed); s = g.uniform(0.024, 0.032); cube_mesh(M, s, move((0, 0, 0), rz=0), "yard_ice", g); z = M.parts[0][0][:, 2].min(); M.done(ctx, "yard_ice_cube", root, at=(0, 0, -z)); return prop(ctx, root, "ice cube", round(917 * s ** 3 * 0.6, 4), "glass", collider="hull", friction=0.06)
def scoop(ctx, seed=0):
    root = ctx.root("yard_scoop"); M = Y(); k = np.linspace(0, 1, 7); t = np.linspace(-1, 1, 9)
    for off, flip in ((0.0, False), (0.0010, True)): M.loft(np.array([[(-0.040 + 0.115 * q, (0.034 - off) * math.sin(u * 1.55) * (1 - 0.10 * q), (0.034 - (0.034 - off) * math.cos(u * 1.55)) * (1 + 0.0 * q)) for u in t] for q in k]), "#alu", flip=flip, sharp=60)
    M.lathe([(0, 0), (0.033, 0.0), (0.0335, 0.001), (0, 0.0012)], "#alu", 18, M=move((-0.040, 0, 0.034), ry=-90)); M.rod((-0.041, 0, 0.034), (-0.140, 0, 0.022), 0.0095, "#alu", 12); M.done(ctx, "yard_scoop", root); S.col(ctx, root, (0.115, 0.064, 0.030), (0.018, 0, 0.015)); rail_col(ctx, root, (-0.041, 0, 0.034), (-0.140, 0, 0.022), 0.019); return prop(ctx, root, "ice scoop", 0.13, "metal_thin", (0, 0, 0.018))

build = assembler({"cooler": cooler, "cube": cube, "scoop": scoop})
