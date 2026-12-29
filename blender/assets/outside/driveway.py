"""Our driveway: broomed concrete in 2 x 4 squares with tooled edges, sealed joint at the garage, framed by a row of granite setts, two pairs of tyre tracks that run out over the sidewalk to the street, oil of the old car, one hairline crack. World metres: place at (0, 0, 0). build(ctx, seed)."""
import math
import numpy as np
import site_common as S
from stone_band import stones
META = {"id": "driveway", "size": [5.6, 12.2, 0.4], "room": "ext_yard"}

def build(ctx, seed=0):
    root = ctx.root("driveway"); M = S.Mesh(); G = S.rng("drive", seed); x0, x1 = S.DRIVE; xs = [x0, 19.6, x1]; ys = [-11.1, -8.05, -5.0, -1.95, S.DRIVE_Y]; g = 0.004; T = {}; ctx.hs(root, {"write": True})          # chalk draws on it (use_write.js)
    for i in range(2):
        for j in range(4):
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]; T[i, j] = t = (G.normal(0, 0.0007), G.normal(0, 0.0004), G.normal(0, 0.0004)); M.slab(a + g * (i > 0), b - g * (i < 1), c + g, d - g * (j < 3), S.drive_z, ("site_conc", "site_conc_c", "site_conc_d", "site_conc_b")[(i * 2 + j * 3 + 1) % 4], "site_conc_edge", "site_conc_side", nx=2, ny=3, across=False, skirt=0.09, seed=(i, j), ylines=(-2.4, -3.4), worn=(17.46, 20.18)[i], tilt=t)
    M.sheet([19.6 - 0.010, 19.6 + 0.010], S.lines(-11.1, S.DRIVE_Y, 3.0, -2.4, -3.4), lambda x, y: S.drive_z(x, y) - 0.0045, "site_joint")
    for y in ys[1:4]: M.sheet(S.lines(x0, x1, 1.4), [y - 0.010, y + 0.010], lambda x, y: S.drive_z(x, y) - 0.0045, "site_joint")
    M.sheet(S.lines(x0, x1, 1.4), [-11.112, -11.088], lambda x, y: np.full(np.shape(x), -0.7415), "site_felt")
    M.sheet(S.lines(17.0, 22.2, 1.3), [S.DRIVE_Y - 0.004, 1.1005], lambda x, y: np.where(y < 1.095, S.drive_z(x, y) - 0.003, -0.4004), "site_tar")
    S.obj(ctx, M, "driveway", root, planar=True)
    D = S.Mesh()
    d = lambda y: np.abs(np.asarray(y, float) - S.MID)
    def own(x, y):                          # top of the squares as they really lie
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); i = (x > 19.6).astype(int); j = np.clip(np.searchsorted(ys, y) - 1, 0, 3); t = np.array([[T[a, b] for b in range(4)] for a in range(2)])[i, j]; mx, my = (np.array(xs)[i] + np.array(xs)[i + 1]) / 2, (np.array(ys)[j] + np.array(ys)[j + 1]) / 2; return S.drive_z(x, y) + t[..., 0] + t[..., 1] * (x - mx) + t[..., 2] * (y - my)
    top = lambda x, y: np.where(np.asarray(y) > -11.1, own(x, y), np.where(np.asarray(y) > -12.6, S.walk_z(d(y)) + 0.0018, -0.862 + 0.097 * (d(y) - S.D_CURB) / (S.D_WALK0 - S.D_CURB)))          # driveway, sidewalk, apron
    for k, (c, bow, out, c0, c1, end) in enumerate(((18.22, 0.05, 1.15, 0, 1, 1.02), (20.94, -0.07, 0.85, 1, 0, 1.02), (18.40, -0.12, -0.50, 1, 1, 1.02))):     # two cars in their own tracks, the van once a little beside them. Most turn out to the east
        for w in (-0.79, 0.79):
            y = np.array([-14.45, -13.3, -12.1, -10.6, -8.6, -6.2, -3.8, -1.4, 1.02]); s = np.clip((-y - 10.2) / 4.3, 0, 1); x = c + w + bow * np.sin((y + 1.0) * 0.52) + out * s ** 2 * (1.0 - 0.06 * w); q = S.catmull(np.stack([x, y], 1), 6); D.track(q[(q[:, 1] > -14.5) & (q[:, 1] < end + 0.01)], c0 if w < 0 else c1, top, lift=0.0012 + 0.0002 * k, v0=0.37 * k + 0.21 * (w > 0), flip=w > 0)
    p = np.array([(20.15, -10.9), (20.16, -9.8), (20.13, -8.7), (20.08, -7.6)]); D.track(S.catmull(p, 4), 2, top, lift=0.0020, whole=True); D.track(S.catmull(p + (-1.57, 0.12), 4), 2, top, lift=0.0020, whole=True, flip=True)          # drove through the water of the sprinkler this morning
    D.track([(21.02, -13.2), (21.14, -12.5), (21.36, -11.7)], 3, top, lift=0.0021, whole=True)
    D.stain(1, (18.31, -2.62), (0.62, 0.62), own, rot=20, lift=0.0026, nx=3, ny=3); D.stain(0, (20.86, -2.2), (0.55, 0.55), own, rot=140, lift=0.0026, nx=3, ny=3); D.stain(5, (18.22, -4.05), (0.70, 0.70), own, rot=75, lift=0.0024, nx=3, ny=3)          # everything lies under the 3.8 mm at which outside_small draws its chalk
    for x, y, s, c, r in ((17.34, -6.2, 0.8, 2, 30), (21.95, -4.1, 0.8, 6, 200), (22.0, -9.3, 0.8, 2, 115), (19.9, -9.2, 1.2, 3, 0), (17.9, 0.2, 1.3, 3, 180), (22.0, -7.4, 0.7, 5, 80)): D.stain(c, (x, y), (s, s), own, rot=r, lift=0.0023, nx=3, ny=3)
    for y in (-10.2, -8.3, -6.1, -3.6, -0.9):        # soil that the rain carries from the lawn over the edges
        D.stain(7, (x0 + 0.115, y), (0.22, 1.9), own, lift=0.0010, nx=1, ny=3, flip=bool(int(y * 10) % 2)); D.stain(7, (x1 - 0.115, y - 0.3), (0.22, 1.7), own, rot=180, lift=0.0010, nx=1, ny=3)
    S.obj(ctx, D, "driveway_stains", root, shadow=False)
    C = S.Mesh(); p = np.array([(20.45, -4.96), (20.52, -4.60), (20.44, -4.22), (20.57, -3.83), (20.61, -3.42), (20.53, -3.05), (20.63, -2.70), (20.60, -2.35), (20.69, -1.99)]); p = S.catmull(p, 5); t = S.unit(np.gradient(p, axis=0)); n = np.stack([-t[:, 1], t[:, 0]], 1) * (0.0009 + 0.0006 * np.sin(np.arange(len(p))))[:, None]; A = np.stack([p - n, p + n], 1); C.loft(np.concatenate([A, (S.drive_z(A[..., 0], A[..., 1]) + 0.0010)[..., None]], 2), "site_crack", flip=True); S.obj(ctx, C, "driveway_crack", root, shadow=False)
    # a course of granite setts round the whole drive, laid across, like the edge of the beds: 20 cm wide, over the edge of the concrete and what the rain left on it
    B = S.Mesh(); w = 0.20; y0, y1 = -11.088, S.DRIVE_Y - 0.012; Y = S.lines(y0, y1, 1.0, -2.4, -3.4)
    for a, b in ((x0, x0 + w), (x1 - w, x1)): B.sheet([a + 0.004, b], Y, lambda x, y: S.drive_z(x, y) + 0.0030, "site_joint")
    for a, b in ((y0, y0 + w), (y1 - w, y1)): B.sheet(S.lines(x0 + w, x1 - w, 1.3), [a, b], lambda x, y: S.drive_z(x, y) + 0.0030, "site_joint")
    k = lambda l: int(round(l / 0.112)); C2 = ("ext_ledge_grey", "ext_ledge_dark"); stones(B, G, [(x0 - 0.004, y0, x0 + w, y1, k(y1 - y0)), (x1 - w, y0, x1 + 0.004, y1, k(y1 - y0)), (x0 + w + 0.008, y0, x1 - w - 0.008, y0 + w, k(x1 - x0 - 2 * w)), (x0 + w + 0.008, y1 - w, x1 - w - 0.008, y1, k(x1 - x0 - 2 * w))], S.drive_z, C2, (3, 1), lift=0.0062, bev=0.006, joint=0.009, wild=0.0025, tilt=0.0011); S.obj(ctx, B, "driveway_setts", root)
    for a, b in ((-11.1, -3.4), (-3.4, -2.4), (-2.4, S.DRIVE_Y)):
        for u, v in ((x0, 19.6), (19.6, x1)): S.col_slab(ctx, root, u, v, a, b, S.drive_z, 0.12, "stone", "concrete_driveway")          # sheds 6 mm to both sides, like the concrete
    return root
