"""Soft things of this family (lane D, dress_living). kind:
towel (fabric blue or sand, w, d): terry towel folded twice, so one long side (front, -Y) shows a thick round fold with a smaller one inside, the other side the loose hems; a flat woven band crosses the top.
cushion (cover, dent): throw pillow somebody lay on, flat below, a hollow above, folds that run to it. Its lowest point is z = 0.
sock: one sock of a child, on its side the way it came off a foot: heel, toe, striped cuff that stands open, the ankle in folds."""
from small_home_common import *
from living_common import plump, welt
META = {"id": "family_soft", "size": [0.34, 0.24, 0.036], "room": "f1_foyer"}
TERRY = {"blue": ("fam_terry_blue", "liv_linen_blue"), "sand": ("fam_terry_sand", "liv_linen_oat")}
COVER = {"rust": "liv_linen_rust", "blue": "liv_linen_blue", "cream": "liv_linen_white", "green": "liv_linen_green", "ochre": "liv_velvet_ochre"}

def _mark(o, mat, of):
    """The faces whose number passes of(array of numbers) -> bool get a second material."""
    if mat.name not in [m.name for m in o.data.materials]: o.data.materials.append(mat)
    n = [m.name for m in o.data.materials].index(mat.name); on = of(np.arange(len(o.data.polygons)))
    for p, q in zip(o.data.polygons, on):
        if q: p.material_index = n
    return o

def towel(ctx, k, root, fabric="blue", w=0.345, d=0.235, t=0.0088, **_):
    r = k.r; terry, plain = (ctx.mat(m) for m in TERRY[fabric]); f, b = -d / 2, d / 2; R = 1.5 * t; path, lay = [], []
    def run(y0, y1, z, n, l):
        for y in np.linspace(y0, y1, n): path.append((y, z)); lay.append(l)
    def turn(y, z, rad, s, l, n=7, deep=1.15):                                      # half circle from z upwards (+) or downwards (-), it swells to the side s
        for a in np.linspace(-math.pi / 2, math.pi / 2, n + 2)[1:-1]: path.append((y + s * rad * deep * math.cos(a), z + math.copysign(rad, l[1]) * (1 + math.sin(a)))); lay.append(l[0])
    run(b - 0.006 - r.uniform(0, 0.012), f + R, t * 0.5, 9, 0); turn(f + R, t * 0.5, R, -1, (0.5, 1), 9); run(f + R, b - r.uniform(0, 0.006), t * 3.5, 13, 3); top0 = 9 + 9
    turn(b - 0.006, t * 3.5, t * 0.5, 1, (2.5, -1), 5); run(b - 0.010, f + R + 0.004, t * 2.5, 9, 2); turn(f + R + 0.004, t * 2.5, t * 0.5, -1, (1.5, -1), 5); run(f + R + 0.004, b - 0.010 - r.uniform(0.004, 0.016), t * 1.5, 9, 1)
    path = np.array(path); lay = np.array(lay, float); nx = 17; u = np.linspace(-1, 1, nx); J = len(path); g = np.zeros((J, nx, 3)); H = 4 * t; sd = k.seed * 1.7
    for i, q in enumerate(u): g[:, i, 0] = q * w / 2 * (1 + 0.010 * np.sin(lay * 2.6 + sd)) + 0.0035 * np.sin(lay * 4.1 + sd) + 0.020 * (path[:, 0]) * math.sin(sd + 1) * (lay / 3); g[:, i, 1] = path[:, 0]; g[:, i, 2] = path[:, 1]
    a = g.reshape(-1, 3).copy(); h = np.clip(a[:, 2] / H, 0, 1); q = np.abs(a[:, 0]) / (w / 2); y = a[:, 1] / (d / 2); n1 = noise(a * [1, 1, 0.3] + sd, 9, k.seed); n2 = noise(a * [1, 1, 2] + sd, 26, k.seed + 3)
    a[:, 2] += h * (0.0042 * n1 + 0.0016 * n2 - 0.0100 * q ** 5 - 0.0045 * np.clip(y, 0, 1) ** 4 - 0.0022 * (1 - q ** 2) * (1 - y ** 2)); a[:, 1] += 0.0052 * noise(a * [1, 0.2, 14] + sd + 5, 10, k.seed + 7) - np.sign(a[:, 1]) * 0.0050 * q ** 6; a[:, 0] += 0.0030 * noise(a * [0.2, 1, 40] + sd, 12, k.seed + 9)
    o = sheet("towel", a.reshape(g.shape), terry, t=t * 0.90, angle=110); I = nx - 1; j0 = top0 + 7; _mark(o, plain, lambda x: ((x // 2) // I >= j0) & ((x // 2) // I < j0 + 2) & (x < 2 * I * (J - 1)))
    pose(o); press(o, 0.003); center(o); join_at([o], "towel", root); q = coords(o); lo, hi = q.min(0), q.max(0)
    # flat boxes: with the rounded hull a stack slid apart
    k.cols(root, ((hi[0] - lo[0] - 0.010, hi[1] - lo[1] - 0.012, hi[2] - 0.0012 - GAP), (0, 0, (hi[2] - 0.0012 + GAP) / 2))); return k.prop(root, 0.31, "fabric", "folded towel", "compound", friction=1.0)

def cushion(ctx, k, root, cover="green", size=(0.50, 0.50), dent=(0.03, -0.02), deep=0.036, **_):
    m = ctx.mat(COVER[cover]); w, d = size; V, F, UV, rim = plump(w, d, 0.150, 34, k.seed, 0.50, 0.060, 0.030, 0.12, 1.35, 1.5); V = np.asarray(V, float); up = V[:, 2] > 0; low = V[:, 2] < 0; e = 1 - np.maximum(np.abs(V[:, 0]) / (w / 2), np.abs(V[:, 1]) / (d / 2)); r2 = ((V[:, 0] - dent[0]) / 0.150) ** 2 + ((V[:, 1] - dent[1]) / 0.120) ** 2
    ang = np.arctan2(V[:, 1] - dent[1], V[:, 0] - dent[0]); rr = np.sqrt(r2); hollow = np.exp(-r2 ** 1.3); star = 0.0042 * np.sin(ang * 7 + 1.5 * np.sin(ang * 2 + k.seed)) * np.exp(-((rr - 1.25) / 0.45) ** 2) + 0.0030 * np.sin(ang * 13 + 2) * np.exp(-((rr - 1.0) / 0.30) ** 2)
    V[:, 2] += up * np.clip(e * 9, 0, 1) * (star - deep * hollow + 0.006 * np.exp(-((rr - 1.55) / 0.40) ** 2)); V[:, 2] = np.where(low, V[:, 2] * 0.34, V[:, 2]); V[:, 2] += 0.010 * np.clip(1 - e * 3.2, 0, 1) ** 2 * (0.6 + 0.4 * np.sin(ang * 3 + k.seed))                                    # below it lies flat, the edges rise a little
    o = hl.join([np_mesh("pillow", V, F, UV, m), welt("pillow_w", V[rim], 0.0030, None, m)], "cushion"); pose(o); press(o, 0.010); join_at([o], "cushion", root); thin_(o); return k.prop(root, 0.65, "fabric", "cushion", "hull", friction=0.9)

def thin_(o):
    from living_common import thin
    thin(o, 0.6)

def sock(ctx, k, root, **_):
    knit, r, sd = ctx.mat("shm_jersey"), k.r, k.seed * 2.3; P = hl.catmull([(0.012, 0.150, 0), (0.004, 0.112, 0), (-0.004, 0.066, 0), (0.007, 0.026, 0), (0.042, 0.006, 0), (0.086, 0.004, 0), (0.128, -0.002, 0), (0.150, -0.004, 0)], 6); K = len(P) - 1; n = 34; G = []; T = np.linspace(0, 1, K + 1)
    W = np.interp(T, [0, .06, .16, .32, .46, .60, .80, .92, .97, 1], [.0315, .0300, .0290, .0300, .0370, .0315, .0290, .0255, .0190, .0080]); Z = np.interp(T, [0, .05, .16, .32, .46, .60, .85, 1], [.0125, .0085, .0060, .0072, .0088, .0066, .0062, .0040])
    for j, p in enumerate(P):
        q = Vector(P[min(j + 1, K)]) - Vector(P[max(j - 1, 0)]); q.normalize(); s = np.array([q.y, -q.x, 0]); e = superellipse(W[j], Z[j], n, 2.3); rib = 1 + 0.030 * (np.arange(n) % 2) * (T[j] < 0.20); G.append(np.array(p)[None] + s[None] * (e[:, :1] * rib[:, None]) + np.array([0, 0, 1])[None] * (e[:, 1:] * rib[:, None]))
    G = np.array(G); a = G.reshape(-1, 3); up = np.clip((a[:, 2] + 0.003) / 0.007, 0, 1); t = np.repeat(T, n); ankle = np.exp(-((t - 0.36) / 0.10) ** 2)
    a[:, 2] += up * (0.0052 * ankle * np.maximum(0, np.sin(t * 74 + 9 * a[:, 0] / 0.03 * 0.35 + sd)) + 0.0036 * np.maximum(0, noise(a, (22, 30, 1), k.seed)) + 0.0030 * creases(a, (16, 30, 1), k.seed + 2, 0.4)); a[:, 0] += 0.0030 * np.sin(t * 40 + sd) * ankle; a[:, 2] += 0.010 * np.clip(0.07 - t, 0, 1) / 0.07 * up
    G = a.reshape(G.shape); m0 = G[0].mean(0); G = np.concatenate([[G[8] * 0.72 + G[8].mean(0) * 0.28], [G[4] * 0.84 + G[4].mean(0) * 0.16], [G[0] * 0.90 + m0 * 0.10], G]); o = loft("sock", G, knit, angle=115); dark = k.sheet
    ring = lambda x: x // n - 3; col = lambda x: x % n; J = len(G) - 1; m = lambda x: x < n * J                       # number of a face = ring * n + place around it
    zone = lambda x: m(x) & ((T[np.clip(ring(x), 0, K - 1)] > 0.855) | ((ring(x) >= 0) & np.isin(ring(x), (3, 4, 7, 8))) | ((T[np.clip(ring(x), 0, K - 1)] > 0.33) & (T[np.clip(ring(x), 0, K - 1)] < 0.53) & ((col(x) > n * 0.34) & (col(x) < n * 0.66))))
    on = zone(np.arange(len(o.data.polygons))); u0, v0, u1, v1 = RECT["c_rope2"]; lf = loops(o)[1]; uv = uv_get(o); w = on[lf]; uv[w] = np.array([u0 + 0.2 * (u1 - u0), v0 + 0.2 * (v1 - v0)]) + np.mod(uv[w] * 7, 1) * 0.55 * [u1 - u0, v1 - v0]; uv_set(o, uv); _mark(o, dark, zone)
    pose(o); press(o, 0.0022); center(o); join_at([o], "sock", root); return k.prop(root, 0.017, "fabric", "sock", "hull", friction=0.9)

KINDS = {f.__name__: f for f in (towel, cushion, sock)}
def build(ctx, seed=0, kind="towel", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("soft_" + kind), **p)
