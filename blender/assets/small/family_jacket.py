"""Light jacket that hangs from the loop in its collar on a wall hook: back towards the room, one sleeve still pulled half in. Origin = where the loop lies on the hook, room side -Y, the wall is 40 mm behind.
cloth = outside, inner = lining. over = (x0, x1, y): between x0 and x1 something hangs on the next hook already (its front at y), the jacket falls in front of it. Hangs on its hook ("hang"), swings, comes off."""
from small_home_common import *
META = {"id": "family_jacket", "size": [0.40, 0.14, 0.72], "room": "f1_foyer"}
HEM, WALL = -0.690, 0.0385

def build(ctx, seed=0, cloth="shm_twill_olive", inner="shm_jersey", over=(-0.35, 0.0, -0.050)):
    k = Kit(ctx, seed); root = ctx.root("jacket"); out, lin = ctx.mat(cloth), ctx.mat(inner); P = []; N, J = 60, 34; th = np.arange(N) / N * 2 * math.pi; c, s = np.cos(th), np.sin(th); q = np.linspace(0, 1, J) ** 0.86
    def aside(p):
        """In front of the neighbour, never into the wall."""
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; lim = np.full(x.shape, WALL)
        if over: a, b, f = over; w = np.clip((x - a + 0.03) / 0.03, 0, 1) * np.clip((b + 0.035 - x) / 0.045, 0, 1) * np.clip((-0.235 - z) / 0.05, 0, 1); w = w * w * (3 - 2 * w); lim = WALL + (f - 0.004 - WALL) * w
        d = y - lim; p[..., 1] = np.where(d > -0.012, lim - 0.012 * np.exp(-(np.maximum(d, -0.012) + 0.012) / 0.012), y); return p
    # body: narrow at the collar, then the shoulders fall; the back bulges into the room, folds run down from the loop and open towards the hem
    G = np.zeros((J, N, 3))
    for j, t in enumerate(q):
        z = -0.052 + t * (HEM + 0.052); w = 0.052 + 0.100 * (1 - math.exp(-((t / 0.20) ** 1.25))) + 0.016 * t; d = 0.034 + 0.022 * (1 - math.exp(-t / 0.10)) + 0.010 * math.sin(math.pi * t); lean = -0.012 * t - 0.010 * t * t
        fold = 0.0095 * min(1, 0.35 + t * 1.5) * (np.cos(5 * th + 0.9 + 1.5 * t) * 0.55 + np.cos(8 * th - 1.1 - 2.2 * t) * 0.32 + np.cos(13 * th + 2.0 + t) * 0.16) + 0.0030 * np.cos(23 * th + 5 * t) * t; r = 1 + fold / np.hypot(w * c, d * s)
        G[j, :, 0] = lean + w * np.sign(c) * np.abs(c) ** 0.86 * r; G[j, :, 1] = -0.012 - 0.018 * min(1, t * 2.2) - d * s * r; G[j, :, 2] = z - 0.018 * np.abs(c) ** 2 * math.exp(-t / 0.10) + 0.010 * t ** 6 * np.cos(3 * th + 1)
    G = aside(G); G += 0.0022 * noise(G.reshape(-1, 3) * [1, 1, 0.45], 24, seed)[:, None].reshape(J, N, 1) * [1, 1, 0]
    b = loft("body", G, out, True, False, angle=100); hl.solidify(b, 0.0022, -1); P.append(b); li = loft("lining", G[J // 2:] * [0.965, 1, 1] + [0, 0, 0.004] - (G[J // 2:] - G[J // 2:].mean(1, keepdims=True)) * [0.02, 0.06, 0], lin, True, False, angle=100); li.data.flip_normals(); li.data.update(); hl.split_normals(li.data); P.append(li)
    # hem band and the zip, open: its two edges look out behind the left side
    H = G[-1]; ctr = H.mean(0); P.append(loft("hem", [H + (H - ctr) * [0.012, 0.05, 0] + [0, 0, 0.030], H + (H - ctr) * [0.020, 0.075, 0] + [0, 0, 0.016], H + (H - ctr) * [0.014, 0.055, 0] + [0, 0, -0.001], H - (H - ctr) * [0.02, 0.06, 0] + [0, 0, 0.001]], out, True, False, angle=70))
    # sleeves: a drooping tube from the shoulder. The right one is pulled in to the elbow, its lining looks out
    def sleeve(side, z1, x1, y1, open_, sd):
        n, m = 18, 26; T = np.linspace(0, 1, m); g = 0.84 if side > 0 else 1.0; key = (0, 0.09, 0.20, 0.45, 1); f_ = lambda *v: np.interp(T, key, v); a = np.arange(n) / n * 2 * math.pi; R = []
        path = np.stack([side * g * f_(0.052, 0.098, 0.124, 0.140, x1) - 0.014 * T, f_(-0.034, -0.035, -0.038, -0.048, y1), f_(-0.088, -0.122, -0.190, -0.330, z1)], 1); path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4; d = np.gradient(path[:, [0, 2]], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); W = f_(0.026, 0.045, 0.053, 0.050, 0.043)
        for i, t in enumerate(T):
            fl = 1 + 0.09 * np.cos(3 * a + sd + 5 * t) + 0.055 * math.sin(t * 31 + sd) * np.cos(a - 1.2 + sd) * (0.4 + t); u = W[i] * np.cos(a) * fl; R.append(np.stack([path[i, 0] - d[i, 1] * u, path[i, 1] + W[i] * np.sin(a) * fl * 0.66, path[i, 2] + d[i, 0] * u + 0.006 * np.sin(a * 2 + t * 9 + sd) * t], 1))
        R = aside(np.array(R)); o = loft("sleeve", R, out, True, False, angle=100); P.append(o); E = R[-1]; m0 = E.mean(0)
        if open_:                                                    # the mouth: rolled edge, lining goes up inside, a bit of the cuff looks out
            P.append(loft("fold", [E, E + (E - m0) * 0.05 + [0, 0, -0.008], E * 1.0 - (E - m0) * 0.10 + [0, 0, -0.012], E - (E - m0) * 0.22 + [0, 0, 0.000], E - (E - m0) * 0.34 + [0, 0, 0.055], E - (E - m0) * 0.62 + [0, 0, 0.120]], lin, True, False, angle=100)); V = [m0 + [0.006 + 0.016 * math.cos(x), 0.010 * math.sin(x), 0] for x in a]; V = np.array(V); P.append(loft("cuff_in", [V + [0, 0, 0.060], V * 1.0 + [0.002, 0, 0.012], V + [0.004, -0.002, -0.020], V - (V - V.mean(0)) * 0.25 + [0.004, -0.002, -0.021], V - (V - V.mean(0)) * 0.3 + [0, 0, 0.03]], lin, True, False, angle=80))
        else: P.append(loft("cuff", [E - (E - m0) * 0.02 + [0, 0, 0.004], E - (E - m0) * 0.20 + [0, 0, -0.006], E - (E - m0) * 0.23 + [0, 0, -0.034], E - (E - m0) * 0.22 + [0, 0, -0.052], E - (E - m0) * 0.32 + [0, 0, -0.054], E - (E - m0) * 0.36 + [0, 0, -0.020]], out, True, False, angle=80))
    sleeve(-1, -0.560, 0.150, -0.062, False, 0.4); sleeve(1, -0.400, 0.152, -0.046, True, 2.1)
    # stand-up collar, folded together by the loop, and the loop itself
    C = []
    for z, w, d, y in ((-0.074, 0.050, 0.034, -0.014), (-0.040, 0.056, 0.034, -0.012), (-0.012, 0.052, 0.028, -0.010), (0.004, 0.050, 0.026, -0.010), (0.0055, 0.047, 0.0235, -0.010), (-0.004, 0.045, 0.0215, -0.010), (-0.034, 0.048, 0.025, -0.011)): C.append(np.stack([w * np.sign(c) * np.abs(c) ** 0.8 + 0.004 * np.cos(3 * th), y - d * s + 0.0045 * np.cos(4 * th + 1), z + 0.010 * np.cos(th * 2 + 0.6) - 0.012 * np.clip(-s, 0, 1)], 1))
    P.append(loft("collar", aside(np.array(C)), out, True, False, angle=100)); P.append(web("loop", [(-0.024, -0.014, -0.030), (-0.016, -0.004, -0.010), (-0.006, 0.000, 0.0005), (0.006, 0.000, 0.0005), (0.016, -0.004, -0.010), (0.024, -0.014, -0.030)], [(0, 0.4, 1), (-0.8, 0, 0.6), (0, 0, 1), (0, 0, 1), (0.8, 0, 0.6), (0, 0.4, 1)], 0.0080, 0.0014, lin, 4))
    join_at(P, "jacket", root); x = -0.02; front = (over[2] if over else 0.0) - 0.004; k.cols(root, ((0.27, 0.050, 0.42), (x, front - 0.026, -0.455)), ((0.17, 0.045, 0.16), (0, -0.036, -0.160)))
    return ctx.hs(root, {"prop": True, "mass": 0.46, "mat": "fabric", "collider": "compound", "name": "light jacket", "hang": [0, 0, 0], "com": [0, 0, -0.36], "friction": 0.9})
