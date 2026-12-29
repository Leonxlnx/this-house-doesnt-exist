"""Clothes. kind: cap (color 0..2), sweater_folded (color 0..3), cardigan (thrown on a flat place), cardigan_over (hangs over an edge along x: origin = middle of its top, edge = its width; 0.05 = the bent back of living/dining_chair),
tee (dropped), tees (n folded). Colors: knit 0 grey, 1 rust, 2 navy, 3 cream; tee 0 white, 1 blue, 2 grey knit, 3 plaid shirt."""
from garment_small_home_common import *
META = {"id": "clothes", "size": [0.7, 0.55, 0.14], "room": "f2_primary"}
KNIT = ["shm_knit_grey", "shm_knit_rust", "shm_knit_navy", "liv_knit"]; TEE = ["shm_jersey", "shm_jersey_blue", "shm_knit_grey", "shm_plaid"]

def cap(ctx, k, root, color=None, **_):
    c = (k.seed if color is None else color) % 3; m = k.m(["shm_twill_navy", "shm_twill_olive", "canvas"][c]); A, B, H = 0.086, 0.098, 0.112; ny, na = 13, 48; P = []; s = k.seed
    def crown(off): 
        g = []
        for j in range(ny):
            t = j / (ny - 1); q = t * math.pi / 2; row = []
            for i in range(na + 1):
                a = 2 * math.pi * i / na; rr = math.cos(q) ** 0.72; fr = max(0, -math.sin(a)); z = H * math.sin(q) ** 0.92 * (1 + 0.05 * fr); seam = 0.0011 * math.exp(-(((a * 6 / math.pi / 2) % 1 - 0.5) ** 2) / 0.0016) if j < ny - 1 else 0; row.append(((A - off - seam) * rr * math.cos(a), (B - off - seam) * rr * math.sin(a), z - off * (t > 0.5)))
            g.append(row)
        return np.array(g)
    def crush(P): q = P.copy(); u = np.clip(q[..., 2] / H, 0, 1); d = np.exp(-((q[..., 0] - 0.018 * math.cos(s)) / 0.040) ** 2 - ((q[..., 1] - 0.022) / 0.046) ** 2); q[..., 2] -= 0.022 * d * u ** 2; n = noise(q.reshape(-1, 3), 24, s + 3).reshape(u.shape); q[..., 0] += 0.0028 * n * u; q[..., 1] += 0.0028 * np.roll(n, 7) * u; return q
    o = sheet("crown", crush(crown(0)), m, angle=60); i_ = sheet("lining", crush(crown(0.0016))[:, ::-1], m, angle=60); P += [o, i_]; e = crush(crown(0))[0]; band = hl.tube("edge", [tuple(p + [0, 0, 0.0008]) for p in e[:-1]], 0.0014, mat=m, n=6, closed=True); P.append(band)
    P.append(k.c(blob("button", 0.0068, tuple(crush(crown(0))[-1][0] + [0, 0, 0.0006]), 12, (1, 1, 0.45)), ["navy", "forest", "tan"][c])); g = []; W = 0.082
    for j in range(8):
        t = j / 7; row = []
        for i in range(17): a = math.pi * (1 + (i / 16) * 1.0); u = -math.cos(math.pi * i / 16); x = u * W * (1 - 0.06 * t); y0 = -B * math.sqrt(max(0, 1 - (min(abs(x), A * 0.999) / A) ** 2)) + 0.003; y1 = -B - 0.068 * math.sqrt(max(0, 1 - (x / (W * 1.02)) ** 2)) ** 0.9 - 0.004; row.append((x, y0 + (y1 - y0) * t, 0.0085 - 0.019 * (x / W) ** 2 * (0.35 + 0.65 * t) + 0.0035 * math.sin(math.pi * t) - 0.004 * t))
        g.append(row)
    P.append(sheet("brim", [q[::-1] for q in g], m, t=0.0026, angle=60)); 
    for q in (0.35, 0.6, 0.85): r_ = [np.array(g[int(q * 7)][i]) * 1 for i in range(1, 16)]; P.append(hl.tube("stitch", [tuple(p + [0, 0, 0.0012]) for p in r_], 0.0004, mat=m, n=4))
    G = crush(crown(-0.0010)); f = lambda x, z: _front(G, x, z); b = [[f(x, z) for x in np.linspace(-0.030, 0.030, 9)] for z in np.linspace(0.034, 0.072, 6)]; P.append(k.pic(k.c(sheet("badge", b, t=0.0010, angle=60), "offwhite"), f"badge{0 if c == 0 else 1}", "-y", rect=(-0.030, 0.030, 0.034, 0.072), limit=-0.2))
    for a in np.radians([35, 145, 215, 325, 270 - 38, 270 + 38]): p = crush(np.array([[[(A + 0.0004) * math.cos(0.92) ** 0.72 * math.cos(a), (B + 0.0004) * math.cos(0.92) ** 0.72 * math.sin(a), H * math.sin(0.92) ** 0.92]]]))[0, 0]; P.append(hl.sphere("eyelet", 0.0030, tuple(p), m, None, 8, (1, 1, 0.8)))
    o = bake(hl.join(P, "cap")); rest(o); center(o); join_at([o], "cap", root); k.cols(root, ((0.150, 0.165, 0.09), (0, 0.030, 0.050)), ((0.150, 0.075, 0.012), (0, -0.095, 0.010))); return k.prop(root, 0.085, "fabric", "cap", "compound")

def _front(G, x, z):
    """Point of the crown grid that lies in front at x, z."""
    P = G[:, G.shape[1] // 2:].reshape(-1, 3); d = np.hypot(P[:, 0] - x, P[:, 2] - z); i = np.argsort(d)[:6]; w = 1 / (d[i] + 1e-4); p = (P[i] * w[:, None]).sum(0) / w.sum(); return (x, p[1] - 0.0008, z)

def _slab(name, w, d, t, mat, z, k, seed, fold_x=0, soft=0.004, at=(0, 0), rot=0, uvscale=1):
    """One layer of a folded thing: soft rounded plate, thicker at the fold (fold_x = -1 / 1), sagging edges."""
    def form(P):
        q = P.copy(); u, v = P[:, 0] / (w / 2), P[:, 1] / (d / 2); q[:, 2] *= 1 + 0.35 * np.clip(u * fold_x, 0, 1) ** 3; q[:, 2] += soft * noise(P + seed, 11, seed) + soft * 0.5 * noise(P + seed, 26, seed + 1) - soft * 0.9 * (np.abs(u) ** 6 + np.abs(v) ** 6); q[:, 0] += 0.004 * noise(P * [0.2, 1, 1] + seed, 13, seed + 2); q[:, 1] += 0.004 * noise(P * [1, 0.2, 1] + seed, 13, seed + 3); return q
    return softbox(name, (w, d, t), t * 0.49, 0.042, 2, form, mat, None, (at[0], at[1], z + t / 2), (0, 0, rot), seed=seed)

def sweater_folded(ctx, k, root, color=None, **_):
    m = k.m(KNIT[(k.seed if color is None else color) % 4]); r = k.r; w, d = 0.315, 0.345; P = []; z = GAP + 0.002; ts = [0.0125, 0.0115, 0.0120, 0.0135]
    for i, t in enumerate(ts): P.append(_slab("layer", w - 0.010 * (i % 2) - r.uniform(0, 0.008), d - (0.012 if i in (1, 2) else 0) - r.uniform(0, 0.008), t, m, z, k, k.seed * 5 + i, fold_x=1 if i % 2 else -1, soft=0.0034 + 0.001 * i, at=(r.uniform(-0.004, 0.004), r.uniform(-0.004, 0.004)), rot=r.uniform(-1.4, 1.4))); z += t * 0.93
    neck = [(0.072 * math.cos(a) * 1.05, d / 2 - 0.022 + 0.050 * math.sin(a), z + 0.0010 + 0.0030 * abs(math.sin(a))) for a in np.linspace(math.pi * 1.0, math.pi * 2.0, 15)]; nb = hl.sweep("collar", neck, hl.rounded_rect(0.022, 0.0070, 0.003, 2), mat=m, up=(0, 0, 1)); uv = uv_get(nb); uv_set(nb, uv * [1.8, 1]); P.append(nb)
    for s in (-1, 1): sl = _slab("sleeve", 0.105, 0.235, 0.0085, m, z - 0.0035, k, k.seed * 5 + 20 + s, soft=0.0028, at=(s * 0.094, -0.045), rot=s * r.uniform(3, 7)); P.append(sl) if k.seed % 3 == 1 else hl.delete(sl)          # arms folded to the front, seen on one of three
    o = bake(hl.join(P, "sweater")); pose(o); press(o, 0.003); center(o); join_at([o], "sweater", root); return k.prop(root, 0.42, "fabric", "sweater", "hull")

def tees(ctx, k, root, n=3, color=None, **_):
    z = 0
    for i in range(n): m = k.m(TEE[(k.r.randrange(4) if color is None else color + i) % 4]); P = []; zz = GAP + 0.001; w, d = 0.236 + k.r.uniform(-0.009, 0.009), 0.298 + k.r.uniform(-0.011, 0.011); [P.append(_slab("layer", w - 0.006 * (j % 2), d - 0.006 * (j % 2), 0.0068, m, zz + j * 0.0062, k, k.seed * 7 + i * 5 + j, fold_x=1 if j % 2 else -1, soft=0.0022)) for j in range(3)]; o = bake(hl.join(P, "tee")); pose(o); press(o, 0.003); center(o); k.child(root, o, f"tee_{i}", 0.16, "fabric", (k.r.uniform(-0.006, 0.006), k.r.uniform(-0.006, 0.006), z), (0, 0, k.r.uniform(-4, 4)), "folded shirt", "hull"); z += float(coords(o)[:, 2].max())
    return root

def _lie(k, root, d, m, tris, t, name, squash):
    o = cloth(d, name, m, tris, t, squash=squash); pose(o, (0, 0, 0)); center(o); join_at([o], name, root); return o

def cardigan(ctx, k, root, color=None, variant=None, **_):
    m = k.m(KNIT[(k.seed if color is None else color) % 4]); _lie(k, root, shape(f"cardigan_{(k.seed if variant is None else variant) % 2}"), m, 2700, 0.0032, "cardigan", 0.80); return k.prop(root, 0.48, "fabric", "cardigan", "hull")

def _on_dining_chair(c, edge):
    """The back of living/dining_chair is bent and its posts come forward below the rail: cloth that hangs plumb had both posts and the corners of the rail in front of it. Numbers from that file, seen from the
    middle of the ridge (0.012, 0.279, 0.7815 of the chair): the rail lies at 8 mm in the middle and -32 mm at its ends, 9.5 mm thick to each side; the posts (radius 14 mm) stand at -8, -48, -71 mm in 36, 181, 326 mm depth."""
    x, y, z = c.T; bow = 0.008 - 0.040 * np.clip(x / 0.236, -1, 1) ** 2; top = np.clip(1 + z / 0.16, 0, 1); top = top * top * (3 - 2 * top); post = np.interp(z, [-0.3265, -0.1815, -0.0365, 0], [-0.071, -0.048, -0.008, 0.005]) - 0.014
    rail = np.where(z > -0.12, bow - 0.0095, 9.0); room = np.minimum(post, rail) - 0.006; q = c.copy(); q[:, 1] = y + bow * top + np.clip(-y / 0.02, 0, 1) * np.minimum(0, room + edge / 2 - bow * top); return q

HUNG = {2: (0.052, 0.045), 1: (-0.034, 0.090), 0: (0.012, -0.070)}          # how each one was pulled over (slid): the navy one well to the back, else its front hem lies on the seat of the dining chair
def cardigan_over(ctx, k, root, color=None, edge=0.04, **_):
    m = k.m(KNIT[(k.seed if color is None else color) % 4]); d = slid(shape("cardigan_over"), *HUNG.get(color, (0.0, 0.05))); o = cloth(mirrored(d) if k.seed % 2 else d, "cardigan", m, 2700, 0.0032); c = coords(o); c[:, 1] += np.clip(c[:, 1] / 0.02, -1, 1) * (edge - 0.04) / 2; c[:, 2] += 0.0012; c = _on_dining_chair(c, edge) if abs(edge - 0.05) < 1e-6 else c; set_coords(o, c); join_at([o], "cardigan", root); lo, hi = c.min(0), c.max(0)
    k.cols(root, ((0.40, edge + 0.02, 0.012), (0, 0, 0.0065)), ((0.36, 0.012, -lo[2] * 0.8), (0, hi[1] - 0.012 if hi[1] < 0.1 else edge / 2 + 0.012, lo[2] * 0.4)), ((0.36, 0.012, -lo[2] * 0.8), (0, -edge / 2 - 0.012, lo[2] * 0.4))); return k.prop(root, 0.48, "fabric", "cardigan", "compound")

def tee_(ctx, k, root, color=None, variant=None, **_):
    m = k.m(TEE[(k.seed if color is None else color) % 4]); _lie(k, root, shape(f"tee_{(k.seed if variant is None else variant) % 2}"), m, 2400, 0.0011, "tee", 0.62); return k.prop(root, 0.16, "fabric", "shirt", "hull")

KINDS = {"cap": cap, "sweater_folded": sweater_folded, "cardigan": cardigan, "cardigan_over": cardigan_over, "tee": tee_, "tees": tees}
def build(ctx, seed=0, kind="cardigan", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("clothes_" + kind), **p)
