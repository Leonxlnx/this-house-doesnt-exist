"""Umbrellas, rolled up in a hurry. kind: long (88 cm, straight handle), folded (pocket umbrella, 28 cm). color 0 navy, 1 olive, stand=True: long one upright on its tip (needs something to lean on)."""
from small_home_common import *
META = {"id": "umbrella", "size": [0.09, 0.88, 0.09], "room": "f1_foyer"}

def pleats(m, L0, L1, R, folds, seed, loose=1.0, nz=20, na=48):
    """The cloth between the ribs, wrapped around: overlapping tongues that open a little towards the free end (low z)."""
    r = random.Random(seed); am = [r.uniform(0.75, 1.25) for _ in range(folds)]; g = []
    for j in range(nz + 1):
        t = j / nz; row = []
        for i in range(na):
            a = i / na * folds; f = int(a) % folds; u = a - int(a); body = R * (0.50 + 0.42 * math.sin(math.pi * min(1, 0.16 + t * 0.72)) ** 0.9) * (1 + 0.06 * noise([[f * 3.1, t * 4, seed]], 1, 3)[0]); lift = (0.10 + 0.42 * u ** 1.6) * am[f] * (1 + loose * 0.55 * (1 - t) ** 2); q = body * (0.80 + lift * 0.75) * (1 if t > 0.03 else 0.90); an = (f + u * 1.32) / folds * 2 * math.pi + t * 1.5 + 0.10 * math.sin(7 * t + f); row.append((q * math.cos(an), q * math.sin(an), L0 + (L1 - L0) * t + (0.012 * am[f] * (u - 0.5) if j == 0 else 0)))
        g.append(row)
    G = np.array(g); return loft("canopy", G, m, caps=True, uv=lambda i, j: (i / na * 0.30, j / nz * (L1 - L0)), angle=52)

def build(ctx, seed=0, kind="long", color=None, stand=False):
    root = ctx.root("umbrella_" + kind); k = Kit(ctx, seed); c = (seed if color is None else color) % 2; m = k.m(["shm_twill_navy", "shm_twill_olive"][c]); st = k.m("chrome"); P = []
    if kind == "long":
        P.append(pleats(m, 0.075, 0.655, 0.030, 8, seed + 2)); P += [hl.lathe("tip", [(0, 0), (0.0032, 0.0008), (0.0042, 0.006), (0.0044, 0.055), (0.0075, 0.066), (0.0080, 0.082), (0, 0.083)], n=14), hl.cyl("shaft", 0.0048, 0.125, (0, 0, 0.64), st, None, 0.0003, 14)]; k.c(P[1], "black"); h = hl.lathe("handle", hl.catmull([(0, 0.7550), (0.0085, 0.7560), (0.0125, 0.7700), (0.0135, 0.8000), (0.0130, 0.8400), (0.0140, 0.8700), (0.0100, 0.8800), (0, 0.8805)], 4), n=18); P.append(k.c(h, "darkbrown")); P.append(hl.lathe("collar", [(0.0048, 0.744), (0.0100, 0.745), (0.0104, 0.757), (0.0048, 0.758)], mat=st, n=18))
        band = hl.sweep("strap", [(0.0265 * math.cos(a), 0.0265 * math.sin(a), 0.33 + 0.004 * math.sin(a)) for a in np.arange(28) / 28 * 6.283], hl.rounded_rect(0.0016, 0.0190, 0.0005, 1), mat=m, closed=True); P.append(band); P.append(k.c(blob("snap", 0.0050, (0.0278, 0.0010, 0.330), 10, (0.45, 1, 1)), "silver")); o = bake(hl.join(P, "umbrella"))
        pose(o, (0, 0, 0) if stand else (91.6, 0, 0)); None if stand else rest(o); center(o); join_at([o], "umbrella", root)
        if stand: k.cols(root, ((0.042, 0.042, 0.60), (0, 0, 0.365)), ((0.012, 0.012, 0.86), (0, 0, 0.44)))
        else: k.cols(root, ((0.040, 0.58, 0.040), (0, 0.065, 0.024)), ((0.024, 0.86, 0.024), (0, 0, 0.022)))
        return k.prop(root, 0.46, "fabric", "umbrella", "compound")
    P.append(pleats(m, 0.012, 0.210, 0.029, 8, seed + 5, 0.7, 14)); P.append(k.c(hl.lathe("cap", [(0, 0), (0.010, 0.0005), (0.0125, 0.004), (0.0120, 0.016), (0, 0.017)], n=16), "black")); h = hl.lathe("handle", hl.catmull([(0, 0.2050), (0.0150, 0.2055), (0.0165, 0.2150), (0.0160, 0.2450), (0.0172, 0.2700), (0.0140, 0.2780), (0, 0.2790)], 4), n=20); P.append(k.c(h, "blackmatte")); P.append(k.c(hl.cyl("button", 0.0045, 0.0030, (0, -0.0155, 0.2380), None, None, 0.0008, 12, axis="y"), "silver")); P.append(hl.sweep("strap", [(0.0250 * math.cos(a), 0.0250 * math.sin(a), 0.128) for a in np.arange(24) / 24 * 6.283], hl.rounded_rect(0.0016, 0.0180, 0.0005, 1), mat=m, closed=True))
    P.append(k.c(hl.sweep("cord", hl.catmull([(0.004, 0, 0.278), (0.014, -0.006, 0.292), (0.030, -0.012, 0.330), (0.022, -0.014, 0.372), (0.000, -0.014, 0.382), (-0.018, -0.014, 0.362), (-0.012, -0.010, 0.318), (-0.004, 0, 0.278)], 4), hl.circle(0.0014, 5)), "black")); o = bake(hl.join(P, "umbrella")); c_ = coords(o); pose(o, (90, 0, 0)); c_ = coords(o); lp = c_[:, 1] < -0.2795; c_[lp, 2] = GAP + 0.0014 + (c_[lp, 2] - c_[lp, 2].min()) * 0.12 + 0.012 * np.clip(1 - (-0.2795 - c_[lp, 1]) / 0.03, 0, 1); set_coords(o, c_); rest(o); center(o); join_at([o], "umbrella", root); k.cols(root, ((0.040, 0.27, 0.040), (0, 0.05, 0.022))); return k.prop(root, 0.31, "fabric", "umbrella", "compound")
