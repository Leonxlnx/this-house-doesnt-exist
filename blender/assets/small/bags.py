"""Bags. kind: tote (cotton, stands slumped around a few things, art 0..1), tote_hang (origin = hook), backpack (color 0 navy, 1 olive; lying), shopper (woven reusable bag, stands open, art 0..1), shopper_flat."""
from garment_small_home_common import *
META = {"id": "bags", "size": [0.40, 0.18, 0.40], "room": "f1_mudroom"}

def printed(k, o, name, lo, hi, tags=(1,)):
    """The picture goes on the faces with these material numbers; their UVs are metres (lo..hi = the printed field)."""
    lv, lf, lt, n = loops(o); mi = np.empty(len(lt), np.int32); o.data.polygons.foreach_get("material_index", mi); w = np.isin(mi, tags)[lf]; uv = uv_get(o); u0, v0, u1, v1 = RECT[name]; q = np.clip((uv - lo) / (np.array(hi) - lo), 0, 1); uv[w] = (np.array([u0, v0]) + q * [u1 - u0, v1 - v0])[w]; return uv_set(o, uv)

def _crease(o, a, f, seed):
    """Folds of a bag that was carried and stuffed away many times."""
    c = coords(o); z = np.clip(c[:, 2] / 0.05, 0, 1); q = c + 0.02 * noise(c, 7, seed)[:, None]; c[:, 1] += z * a * (creases(q, f, seed, 0.22) - 0.4); c[:, 0] += z * a * (creases(q * [0.6, 1.4, 1], f * 1.1, seed + 1, 0.22) - 0.4); return set_coords(o, c)

def _bag(kind):
    d = shape("bag_" + kind); nw, nd, nh, N = d["rim"]; return d, {"tote": (0.38, 0.11, 0.37), "shopper": (0.34, 0.205, 0.345)}[kind], nw, nd, d["co"][nh * N:(nh + 1) * N]

def tote(ctx, k, root, art=None, **_):
    art = (k.seed if art is None else art) % 2; d, (W, D, H), nw, nd, rim = _bag("tote"); cv = k.m("canvas"); o = cloth(d, "bag", [cv, k.sheet, cv], 2100, 0.0016, angle=75); _crease(o, 0.0030, 9, k.seed); printed(k, o, f"tote{art}", (0.075, 0.060), (W - 0.075, W - 0.090)); P = [o]; r = k.r
    for s, i0, i1 in ((-1, 0.24, 0.76), (1, 0.24, 0.76)):
        a, b = (rim[round(nw * i0)], rim[round(nw * i1)]) if s < 0 else (rim[nw + nd + round(nw * (1 - i0))], rim[nw + nd + round(nw * (1 - i1))]); m = (a + b) / 2; e = np.array([0, s, 0.0]); low = 0.045 if s < 0 else -0.02; j = [r.uniform(-0.012, 0.012) for _ in range(6)]
        q = [a + e * 0.004 - [0, 0, 0.045], a + e * 0.005, a + e * 0.010 + [0.004, 0, 0.026], a * 0.86 + m * 0.14 + e * 0.034 + [j[0], 0, 0.030], a * 0.70 + m * 0.30 + e * 0.047 + [j[1], 0, -0.030], a * 0.42 + m * 0.58 + e * 0.043 + [j[2], 0, -0.105 - low], m + e * 0.040 + [j[3], 0, -0.135 - low], b * 0.42 + m * 0.58 + e * 0.045 + [j[4], 0, -0.095 - low], b * 0.72 + m * 0.28 + e * 0.047 + [j[5], 0, -0.020], b * 0.88 + m * 0.12 + e * 0.032 + [0, 0, 0.032], b + e * 0.010 + [-0.004, 0, 0.024], b + e * 0.005, b + e * 0.004 - [0, 0, 0.045]]
        n = [e, e, e * 0.9 + [0, 0, 0.3], e * 0.5 + [0, 0, 0.9], e + [0, 0, 0.35]] + [e] * 3 + [e + [0, 0, 0.35], e * 0.5 + [0, 0, 0.9], e * 0.9 + [0, 0, 0.3], e, e]; P.append(web("strap", q, n, 0.026, 0.0022, cv, 3))
    b = bake(hl.join(P, "tote")); pose(b); join_at([b], "tote", root); c = coords(b); k.cols(root, ((0.33, 0.10, 0.21), (0, 0, 0.106)), ((0.30, 0.055, 0.12), (0, 0, 0.27))); return k.prop(root, 0.62, "fabric", "tote bag", "compound")

def tote_hang(ctx, k, root, art=None, **_):
    art = (k.seed if art is None else art) % 2; cv = k.m("canvas"); W, H = 0.365, 0.375; nx, nz = 18, 20; r = k.r; top = -0.300; X = np.linspace(-1, 1, nx + 1); rows = []; ax = 0.42
    for s in (-1, 1):
        g = np.zeros((nz + 1, nx + 1, 3)); T = np.linspace(0, 1, nz + 1)
        for j, t in enumerate(T):
            belly = 0.031 * math.sin(math.pi * min(1, (t + 0.05) * 0.93)) ** 0.7 + 0.012 * t ** 3 * 1.4; edge = np.clip(1 - np.abs(X) ** 5, 0, 1) ** 0.6; droop = 0.030 * (np.minimum(np.abs(np.abs(X) - ax) / 0.55, 1) ** 1.2) * (1 - t) ** 1.5; pull = np.sin((X * 9 + 0.7 * s) + 4 * t) * 0.004 * (1 - t) ** 0.6; narrow = 1 - 0.075 * (1 - t) ** 2 - 0.02 * math.sin(math.pi * t)
            g[j, :, 0] = X * W / 2 * narrow + 0.006 * math.sin(3 * t + k.seed); g[j, :, 2] = top - droop - t * H + 0.004 * np.cos(X * 3); g[j, :, 1] = -0.046 + s * (belly * edge + pull * edge) + 0.004 * noise(np.stack([X * 0.2, 0 * X + s, 0 * X + t * 0.35], 1), 9, k.seed + s) * edge + (-0.010 * (1 - t))
        o = sheet("side", g if s > 0 else g[:, ::-1], cv, t=0.0016, angle=75, uv=np.array([[(x * W / 2 * -s + 0.4 * (s > 0), -t * H) for x in (X if s > 0 else X[::-1])] for t in T])); rows.append(o)
    f = rows[0]; lv, lf, lt, n = loops(f); uv = uv_get(f); fc = np.stack([np.bincount(lf, uv[:, q]) for q in range(2)], 1) / lt[:, None]; sl = k.slot(f)      # the print is a rectangle of the CLOTH (metres from the middle of its upper hem), it hangs and folds with it
    on = (n[:, 1] < -0.2) & (np.abs(fc[:, 0]) < 0.125) & (fc[:, 1] < -0.072) & (fc[:, 1] > -0.322); f.data.polygons.foreach_set("material_index", np.where(on, sl, 0).astype(np.int32)); w = on[lf]; lo, hi = uv[w].min(0), uv[w].max(0); u0, v0, u1, v1 = RECT[f"tote{art}"]; q = np.clip((uv - lo) / (hi - lo), 0, 1); uv[w] = (np.array([u0, v0]) + q * [u1 - u0, v1 - v0])[w]; uv_set(f, uv); P = rows
    for s in (-1, 1):
        x = ax * W / 2; y = -0.056 + s * 0.012; hk = np.array([0.002 * s, -0.016, 0.004]); a, b = np.array([-x, y, top + 0.002]), np.array([x, y, top + 0.002]); e = np.array([0, s, 0]); path = [a - [0, 0, 0.045], a, a * 0.62 + hk * 0.38 + [0.004, 0, 0], a * 0.22 + hk * 0.78 + [0.002, 0, 0], hk + [-0.013, 0, -0.010], hk, hk + [0.013, 0, -0.010], b * 0.22 + hk * 0.78 - [0.002, 0, 0], b * 0.62 + hk * 0.38 - [0.004, 0, 0], b, b - [0, 0, 0.045]]; P.append(web("strap", path, [e, e, e, e + [0, 0, 0.2], [0.0, s * 0.35, 1], [0, 0.05 * s, 1], [0, s * 0.35, 1], e + [0, 0, 0.2], e, e, e], 0.026, 0.0022, cv, 3))
    o = bake(hl.join(P, "tote")); c = coords(o); c[:, 1] = np.minimum(c[:, 1], -0.004); set_coords(o, c); join_at([o], "tote", root); k.cols(root, ((0.33, 0.055, 0.34), (0, -0.050, top - 0.19)), ((0.05, 0.02, 0.30), (0, -0.036, top / 2))); return k.prop(root, 0.42, "fabric", "tote bag", "compound", hang=[0, -0.050, 0])

def shopper(ctx, k, root, art=None, **_):
    art = (k.seed if art is None else art) % 2; col = ["sage", "blue"][art]; d, (W, D, H), nw, nd, rim = _bag("shopper"); o = cloth(d, "bag", [k.sheet, k.m("shm_jersey"), k.m("shm_twill_navy")], 2300, 0.0012, angle=70); _crease(o, 0.0045, 11, k.seed + 4); lv, lf, lt, n = loops(o); mi = np.empty(len(lt), np.int32); o.data.polygons.foreach_get("material_index", mi); uv = uv_get(o)
    mid = uv[:, 0]; off = np.where(np.bincount(lf, mid)[lf] / lt[lf] > W, W + D, 0.0); q = np.stack([(mid - off) / W, uv[:, 1] / H], 1); u0, v0, u1, v1 = RECT[f"shopper{art}"]; w = (mi == 1)[lf]; new = uv.copy(); new[w] = (np.array([u0, v0]) + np.clip(q, 0, 1) * [u1 - u0, v1 - v0])[w]; w2 = (mi != 1)[lf]; c0 = RECT[f"c_{col}"]; new[w2] = (np.array(c0[:2]) + (0.25 + 0.5 * np.clip(q % 1, 0, 1)) * [c0[2] - c0[0], c0[3] - c0[1]])[w2]; uv_set(o, new); mi[:] = 0; o.data.polygons.foreach_set("material_index", mi); o.data.materials.clear(); o.data.materials.append(k.sheet); P = [o]; r = k.r
    for s in (-1, 1):
        a, b = (rim[round(nw * 0.26)], rim[round(nw * 0.74)]) if s < 0 else (rim[nw + nd + round(nw * 0.74)], rim[nw + nd + round(nw * 0.26)]); m_ = (a + b) / 2; e = np.array([0, s, 0.0]); ln = -s * r.uniform(0.010, 0.030); up = 0.128 + r.uniform(-0.02, 0.008); off = e * 0.0022
        path = [a + off - [0, 0, 0.060], a + off, a * 0.96 + m_ * 0.04 + [0, ln * 0.4, up * 0.45], a * 0.62 + m_ * 0.38 + [0, ln * 0.9, up * 0.92], m_ + [r.uniform(-0.008, 0.008), ln, up], b * 0.62 + m_ * 0.38 + [0, ln * 0.9, up * 0.90], b * 0.96 + m_ * 0.04 + [0, ln * 0.4, up * 0.42], b + off, b + off - [0, 0, 0.060]]; P.append(k.c(web("handle", path, [e] * 9, 0.024, 0.0022, None, 4), "offwhite"))
    b = bake(hl.join(P, "shopper")); pose(b); join_at([b], "shopper", root); t = 0.012; k.cols(root, ((W, D, 0.008), (0, 0, 0.005)), ((W, t, H * 0.92), (0, -D / 2, H * 0.47)), ((W, t, H * 0.92), (0, D / 2, H * 0.47)), ((t, D, H * 0.92), (-W / 2, 0, H * 0.47)), ((t, D, H * 0.92), (W / 2, 0, H * 0.47))); return k.prop(root, 0.12, "fabric", "shopping bag", "compound")

def shopper_flat(ctx, k, root, art=None, **_):
    art = (k.seed if art is None else art) % 2; col = ["sage", "blue"][art]; W, H = 0.342, 0.352; nx, ny = 13, 13; X, Y = np.meshgrid(np.linspace(-0.5, 0.5, nx), np.linspace(-0.5, 0.5, ny)); P = []; p2 = np.stack([X.ravel() * W, Y.ravel() * H, 0 * X.ravel()], 1); wob = noise(p2, 7, k.seed).reshape(X.shape); lift = 0.010 * np.maximum(0, wob) + 0.012 * np.maximum(0, X * 2 - 0.55) ** 2 * (Y > 0)
    for i, (dx, z0, pic) in enumerate(((0.004, 0.0014, None), (-0.003, 0.0052, None), (0.0, 0.0090, f"shopper{art}"))): g = np.stack([X * W * (1 if i != 1 else 0.96) + dx, Y * H * (1 - 0.003 * i) + 0.002 * i, z0 + lift * (0.25 + 0.35 * i) + 0.0012 * np.sin(Y * 9 + i)], 2); o = sheet("layer", g, t=0.0012, angle=70); k.c(o, col if i < 2 else col); P.append(k.pic(o, pic, "z", limit=0.3) if pic else o)
    e = np.array([0, 0, 1.0]); y0 = H / 2; r = k.r
    for s, z in ((-1, 0.0016), (1, 0.0130)): x = 0.082; a = r.uniform(-0.02, 0.02); q = [(-x, y0 - 0.05, z + 0.008), (-x, y0 - 0.004, z + 0.007), (-x - 0.004, y0 + 0.020, z * 0.4 + 0.004), (-x * 0.7 + a, y0 + 0.052, 0.003 + z * 0.2), (a, y0 + 0.064, 0.003 + z * 0.2), (x * 0.7 + a, y0 + 0.050, 0.003 + z * 0.2), (x + 0.004, y0 + 0.018, z * 0.4 + 0.004), (x, y0 - 0.004, z + 0.007), (x, y0 - 0.05, z + 0.008)]; P.append(k.c(web("handle", q, [e] * 9, 0.024, 0.0020, None, 4), "offwhite"))
    o = bake(hl.join(P, "shopper")); pose(o, (0, 0, 0)); center(o); join_at([o], "shopper", root); return k.prop(root, 0.12, "fabric", "folded shopping bag", "hull")

def backpack(ctx, k, root, color=None, lying=False, **_):
    c = (k.seed if color is None else color) % 2; m = k.m(["shm_twill_navy", "shm_twill_olive"][c]); W, D, H = 0.295, 0.155, 0.425; P = []; sd = k.seed; dark = "blackmatte"
    def arch(p, W, H, top, sag=0.0, bow=0.0):                       # box -> dome shape: the upper corners become round, the belly hangs
        q = p.copy(); t = np.clip(p[:, 2] / H + 0.5, 0, 1); u = p[:, 0] / (W / 2); hi = np.clip((t - (1 - top)) / top, 0, 1); q[:, 0] *= np.sqrt(np.clip(1 - (hi * 0.93) ** 2.3, 0, 1)) * (1 + 0.05 * np.sin(math.pi * np.clip(t * 1.6, 0, 1))); q[:, 2] -= 0.02 * top * np.abs(u) ** 3 * hi * H; q[:, 1] += -bow * np.sin(math.pi * t) * (1 - u ** 2) * (p[:, 1] < 0) + sag * np.sin(t * 7 + u * 2) * (p[:, 1] < 0); return q
    def main(p): q = arch(p, W, H, 0.34, 0.003, 0.016); t = np.clip(p[:, 2] / H + 0.5, 0, 1); q[:, 1] *= 1 - 0.30 * t ** 2; q += 0.0045 * np.stack([noise(p, 11, sd + i) for i in range(3)], 1) + (0.0045 * creases(p * [1, 1, 1.6], 9, sd + 7, 0.25) * (p[:, 1] < 0.05))[:, None] * [0, 1, 0]; return q
    o = softbox("body", (W, D, H), 0.040, 0.029, 2, main, m, seed=sd); P.append(o); w1, d1, h1 = 0.232, 0.062, 0.215
    def pocket(p): q = arch(p, w1, h1, 0.30, 0.002, 0.012); q += 0.0035 * np.stack([noise(p + 3, 14, sd + 4 + i) for i in range(3)], 1) + (0.004 * creases(p, 12, sd + 2, 0.25) * (p[:, 1] < 0))[:, None] * [0, 1, 0]; return q
    P.append(softbox("pocket", (w1, d1, h1), 0.024, 0.027, 2, pocket, m, None, (0, -D / 2 - 0.018, -H / 2 + h1 / 2 + 0.012), seed=sd + 1)); bake(P[1]); P.append(softbox("slip", (0.205, 0.030, 0.115), 0.012, 0.036, 1, lambda p: p + 0.003 * np.stack([noise(p + 9, 13, sd + i) for i in range(3)], 1), m, None, (0, -D / 2 + 0.004, 0.090), (-7, 0, 0)))
    def zipline(path, n, pull=None): z = k.c(web("zip", path, n, 0.013, 0.0016, None, 2), dark); P.append(z); P.append(k.c(web("teeth", [np.array(a) + np.array(b) * 0.0012 for a, b in zip(path, n)], n, 0.0042, 0.0012, None, 2), "charcoal"))
    # the main zip goes over the dome, about 2 cm in front of the middle
    lv = coords(P[0]); from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([tuple(v) for v in lv], [tuple(p.vertices) for p in P[0].data.polygons]); path = []; nn = []
    for a in np.linspace(-1.42, 1.42, 15): d = Vector((math.sin(a), -0.10, math.cos(a))); hit = tree.ray_cast(Vector((0, -0.020, 0.030)) + d * 0.6, -d); path.append(tuple(hit[0] + hit[1] * 0.0006)); nn.append(tuple(hit[1]))
    zipline(path, nn); tp = coords(P[1]); tree2 = BVHTree.FromPolygons([tuple(v) for v in tp], [tuple(p.vertices) for p in P[1].data.polygons]); path2 = []; n2 = []
    for a in np.linspace(-1.35, 1.35, 11): d = Vector((math.sin(a), -0.55, math.cos(a) * 0.8)); hit = tree2.ray_cast(Vector((0, -D / 2 - 0.010, -0.100)) + d * 0.5, -d); path2.append(tuple(hit[0] + hit[1] * 0.0006)); n2.append(tuple(hit[1]))
    zipline(path2, n2)
    for q, n, tl in ((path[4], nn[4], 0.030), (path2[7], n2[7], 0.026)): q, n = np.array(q), np.array(n); s = hl.box("slider", (0.008, 0.006, 0.012), tuple(q + n * 0.003), None, None, 0.0015, 1); P.append(k.c(s, "silver")); P.append(k.c(web("pull", [q + n * 0.006, q + n * 0.009 - [0.002, 0, tl * 0.5], q + n * 0.007 - [0.004, 0, tl]], [n] * 3, 0.007, 0.0018, None, 2), dark))
    bd = hl.box("badge", (0.062, 0.0022, 0.040), (0.0, -D / 2 - 0.0585, -0.148), None, None, 0.0006, 1); k.c(bd, "tan"); k.pic(bd, f"badge{c}", "-y"); hit = tree2.ray_cast(Vector((0, -0.5, -0.148)), Vector((0, 1, 0))); bd.location.y = hit[0].y - 0.0006; P.append(bd)
    for s in (-1, 1):                                                 # side pockets of net, a bottle would fit; straps
        g = [[(s * (W / 2 * (1.0 + 0.055 * math.sin(math.pi * v)) + 0.004 + 0.006 * math.sin(math.pi * u) * (0.4 + v)), -0.052 + 0.104 * u, -H / 2 + 0.018 + 0.135 * v - 0.006 * math.sin(math.pi * u) * v) for u in np.linspace(0, 1, 6)] for v in np.linspace(0, 1, 6)]; P.append(k.scrap(sheet("net", g if s > 0 else [row[::-1] for row in g], t=0.0016), "mesh0", 0.05)); top = g[-1]; P.append(k.c(hl.tube("hem", [tuple(q) for q in top], 0.0030, n=6), dark))
        x = s * 0.062; q = [(x * 0.8, D / 2 - 0.030, H / 2 - 0.055), (x, D / 2 - 0.004, H / 2 - 0.050), (x * 1.2, D / 2 + 0.014, H / 2 - 0.105), (x * 1.45, D / 2 + 0.019, 0.030), (x * 1.55, D / 2 + 0.013, -0.075)]; st = hl.sweep("strap", hl.catmull(q, 5), hl.rounded_rect(0.060, 0.013, 0.0055, 2), mat=m, up=(0, 1, 0.3), scale=[0.80 + 0.2 * math.sin(math.pi * i / 20) for i in range(21)]); P.append(st)
        q2 = [(x * 1.55, D / 2 + 0.0125, -0.066), (x * 1.75, D / 2 + 0.012, -0.115), (s * 0.125, D / 2 - 0.004, -0.178)]; P.append(k.c(web("web", q2, [(0, 1, 0)] * 3, 0.020, 0.0016, None, 4), dark)); tail = [(x * 1.62, D / 2 + 0.0165, -0.090), (x * 1.70, D / 2 + 0.021, -0.120), (x * 1.55 + 0.01 * s, D / 2 + 0.013, -0.160)]; P.append(k.c(web("tail", tail, [(0, 1, 0)] * 3, 0.018, 0.0014, None, 3), dark)); P.append(k.c(hl.box("buckle", (0.028, 0.006, 0.022), (x * 1.58, D / 2 + 0.0155, -0.084), None, None, 0.002, 1), "black"))
    P.append(k.c(web("loop", [(-0.030, D / 2 - 0.028, H / 2 - 0.022), (-0.026, D / 2 - 0.024, H / 2 + 0.014), (0, D / 2 - 0.020, H / 2 + 0.028), (0.026, D / 2 - 0.022, H / 2 + 0.013), (0.030, D / 2 - 0.028, H / 2 - 0.022)], [(-1, 0, 0.1), (-0.8, 0, 0.6), (0, 0, 1), (0.8, 0, 0.6), (1, 0, 0.1)], 0.022, 0.0040, None, 4), dark))
    o = bake(hl.join(P, "backpack"))
    if lying: bend(o, lambda p: np.column_stack([p[:, 0], np.where(p[:, 1] > D / 2 - 0.012, D / 2 - 0.012 + (p[:, 1] - D / 2 + 0.012) * 0.35, p[:, 1]), p[:, 2]])); pose(o, (-86, 0, k.r.uniform(-4, 4))); rest(o); press(o, 0.010); center(o)         # its weight presses the straps flat
    else: pose(o, (-10, 0, 0)); press(o, 0.016); center(o)
    join_at([o], "backpack", root); q = coords(o); a, b = q.min(0), q.max(0)
    if lying: k.cols(root, ((W * 0.94, H * 0.80, D * 0.95), (0, (a[1] + b[1]) / 2 - 0.02, D * 0.475 + 0.004)), ((0.20, 0.19, 0.05), (0, a[1] + 0.15, D * 0.95 + 0.026)))
    else: foot = q[q[:, 2] < 0.012][:, 1]; f0, f1 = foot.min(), foot.max(); k.cols(root, ((W * 0.88, f1 - f0, 0.05), (0, (f0 + f1) / 2, GAP + 0.025)), ((W * 0.95, D * 0.92, H * 0.58), (0, 0, H * 0.34 + 0.012), (-10, 0, 0)), ((W * 0.70, D * 0.62, H * 0.33), (0, 0.055, H * 0.78), (-10, 0, 0)), ((0.21, 0.05, 0.19), (0, -D / 2 - 0.035, 0.115), (-10, 0, 0)))
    return k.prop(root, 1.9, "fabric", "backpack", "compound")

KINDS = {f.__name__: f for f in (tote, tote_hang, backpack, shopper, shopper_flat)}
def build(ctx, seed=0, kind="tote", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("bag_" + kind), **p)
