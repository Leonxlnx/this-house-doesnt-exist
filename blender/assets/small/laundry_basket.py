"""Plastic laundry basket with today's washing in it. fill 0 empty .. 1 full (five pieces), color 0 white, 1 grey green. Sides with slots, grips at the short ends."""
from garment_small_home_common import *
META = {"id": "laundry_basket", "size": [0.60, 0.43, 0.40], "room": "f2_laundry"}

def build(ctx, seed=0, fill=0.8, color=None):
    root = ctx.root("laundry_basket"); k = Kit(ctx, seed); col = ["offwhite", "sage"][(seed if color is None else color) % 2]; N, H, T = 72, 0.280, 0.0026; e = superellipse(1, 1, N, 5.5); th = np.arctan2(e[:, 1], e[:, 0]); bow = 0.004 * np.sin(3 * th + seed)
    def ring(z, out=0.0): t = z / H; a, b = 0.262 + 0.032 * t + out, 0.180 + 0.029 * t + out; return np.column_stack([e[:, 0] * a, e[:, 1] * (b + bow * t * (np.abs(e[:, 1]) > 0.9)), np.full(N, z + GAP)])
    def band(z0, z1, ids=None):
        R = [ring(z0), ring(z1)] + [ring(z1, -T), ring(z0, -T), ring(z0)]
        return loft("band", R if ids is None else [r[ids] for r in R], None, closed=ids is None, caps=False, angle=50)
    P = [band(0.0, 0.036), band(0.118, 0.128), band(0.206, 0.222)]; end = np.abs(e[:, 0]) > 0.97; end &= np.abs(np.column_stack([e[:, 1] * 0.205])[:, 0]) < 0.058; idx = np.arange(N)
    for s in (0, N // 2):                                                # the two long sides between the grips, above the slots
        a = [i % N for i in range(s, s + N // 2 + 1)]; a = [i for i in a if not end[i]]; P.append(band(0.221, 0.254, ids=a))
    lip = [ring(0.253), ring(0.276, 0.001), ring(H, 0.006), ring(H + 0.001, 0.013), ring(H - 0.004, 0.0165), ring(H - 0.0045, 0.0145), ring(H - 0.0025, 0.0070), ring(0.274, 0.0010 - T), ring(0.253, -T), ring(0.253)]; P.append(loft("rim", lip, None, caps=False, angle=50))
    V, F = [], []
    for i in range(0, N):                                                # slats
        if i % 2 == 0: continue
        for z0, z1 in ((0.035, 0.1185), (0.1275, 0.2065)):
            a0, a1 = ring(z0), ring(z1); b0, b1 = ring(z0, -T), ring(z1, -T); j = (i + 1) % N; m = lambda A: (A[i], A[j]); n = len(V); V += [*m(a0), *m(a1)[::-1], *m(b0), *m(b1)[::-1]]; F += [(n, n + 1, n + 2, n + 3), (n + 5, n + 4, n + 7, n + 6), (n + 1, n + 5, n + 6, n + 2), (n + 4, n, n + 3, n + 7)]
    P.append(np_mesh("slats", np.array(V), F, None, None, None, angle=30)); fl = loft("floor", np.array([ring(0.0, -0.004), ring(0.0035, -0.001)]), None, angle=40); P.append(fl); b = bake(hl.join(P, "basket")); k.c(b, col); join_at([b], "basket", root); n = int(round(min(max(fill, 0), 1) * 5)); mass = 1.05
    if n:
        d = pieces(shape("washing"), n)
        mats = [k.m(q) for q in ("shm_jersey", "shm_twill_navy", "shm_jersey_blue", "shm_plaid", "shm_jersey")][:n]; o = cloth(d, "washing", mats, 520 * n, 0.0026); c = coords(o); c[:, 2] = (c[:, 2] - c[:, 2].min()) * [1.2, 1.28, 1.36, 1.5, 1.72][n - 1] + 0.034 * np.clip(1 - (c[:, 0] / 0.24) ** 2, 0, 1) * np.clip(1 - (c[:, 1] / 0.17) ** 2, 0, 1) * np.clip(c[:, 2] / 0.12, 0, 1)        # the pile was simulated flatter than people press it in
        lim = lambda z: (0.254 + 0.032 * np.clip(z / H, 0, 1.0), 0.172 + 0.029 * np.clip(z / H, 0, 1.0)); c[:, 2] += 0.0055 + GAP - c[:, 2].min(); a, b_ = lim(c[:, 2]); low = c[:, 2] < H; q = ((np.abs(c[:, 0]) / a) ** 5.5 + (np.abs(c[:, 1]) / b_) ** 5.5) ** (1 / 5.5); s = np.where(low & (q > 1), 1 / np.maximum(q, 1e-6), 1); c[:, :2] *= s[:, None]; set_coords(o, c); join_at([o], "washing", root); mass += 0.48 * n; top = float(np.percentile(c[:, 2], 90)); k.cols(root, ((0.46, 0.29, max(top - 0.01, 0.02)), (0, 0, max(top - 0.01, 0.02) / 2 + 0.006)))
    k.cols(root, ((0.52, 0.355, 0.006), (0, 0, 0.0036)), *[((0.012, 0.36, H), (s * 0.281, 0, H / 2 + 0.001), (0, s * 6.5, 0)) for s in (-1, 1)], *[((0.54, 0.012, H), (0, s * 0.198, H / 2 + 0.001), (-s * 6, 0, 0)) for s in (-1, 1)]); return k.prop(root, mass, "plastic", "laundry basket", "compound")
