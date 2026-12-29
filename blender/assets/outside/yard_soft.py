"""Cloth things of the garden. kind: pad (seat cushion of a dining chair, look = oat | old, ties), pillow (43 cm, thrown somewhere), towel_chair (beach towel folded lengthwise, thrown over the back of yard_chair sling),
towel_heap (dropped, wet), towel_lounger (spread over the lounger, one end slipped off), swimsuit (over the back of yard_chair sling, still wet), shorts (Theo's trunks, flat on the slabs).
Origin: pad, pillow, heap, shorts: lowest point, middle. towel_chair and swimsuit: the origin of the chair they hang on (place them with its at and rot). towel_lounger: origin of the lounger.
Shapes made by hand; the simulated ones (blender/assets/outside/_data/yard_<name>.npz, cook/lanes/C_tools/yard_sim.py) take their place as soon as they exist."""
from yard_kit import *
META = {"id": "yard_soft", "size": [0.48, 0.48, 0.07], "room": "ext_yard", "prop": True}
E, F = np.array([0.2754, 0.9613]), np.array([-0.9613, 0.2754])          # back of the sling chair: up along it, out of its front (y, z)
BACK = lambda t, h: np.array([0.178, 0.412]) + E * t + F * h            # point of the back, t metres up, h in front of the axis of the tubes. The top tube lies at t = 0.533
LINK = {"oat": "yard_cushion", "old": "yard_cushion_old"}

def pad(ctx, seed=0, look="oat", stain=False):
    """18.5 x 18 x 2.4 inches. Two ties at the back, one torn off on some."""
    root = ctx.root("yard_pad"); M = Y(); m = LINK[look]; g = rng("pad", seed); w, d, h = 0.470, 0.455, 0.062; M.pad(w, d, h, m, seed=seed, n=16, dent=0.30, welt=m, r=0.045)
    for s in (-1, 1):
        if (seed + s) % 5 == 0: continue
        a = np.array([s * 0.200, d / 2 - 0.004, h / 2]); e = g.uniform(-1, 1); M.strap(S.catmull(np.array([a, a + [s * 0.012, 0.030, -0.006], a + [s * 0.030 + 0.01 * e, 0.075, -0.024], a + [s * 0.020 + 0.03 * e, 0.125, -0.0295]]), 4), 0.013, 0.0016, m, side=(1, 0, 0))
    if stain: M.mark("waterline", 0.150, 0.130, (0.075, 0.055, h * 0.93), 30, 0.0035)
    M.done(ctx, "yard_pad", root); S.col(ctx, root, (w - 0.03, d - 0.03, h - 0.014), (0, 0, h / 2 - 0.003)); return prop(ctx, root, "seat cushion", 0.55, "foam", (0, 0, h / 2), soft="pillow", friction=0.9)

def pillow(ctx, seed=0, look="old"):
    root = ctx.root("yard_pillow"); M = Y(); m = LINK[look]; M.pad(0.430, 0.430, 0.135, m, seed=seed + 50, n=18, dent=0.22, edge=2.6, welt=m, r=0.03, wrinkle=0.004); M.done(ctx, "yard_pillow", root); S.col(ctx, root, (0.36, 0.36, 0.115), (0, 0, 0.0625)); S.col(ctx, root, (0.41, 0.41, 0.035), (0, 0, 0.0675)); return prop(ctx, root, "outdoor pillow", 0.45, "foam", (0, 0, 0.066), soft="pillow", friction=0.9)

def over_back(front, back, h0=0.022):
    """Path (y, z) of a cloth over the back of the chair: `front` metres down along the back (the rest lies on the seat), `back` metres straight down behind it."""
    q = [BACK(0.533 - front, h0)] if front < 0.44 else [np.array([0.150 - (front - 0.47), 0.4185]), np.array([0.150, 0.4165]), BACK(0.045, h0 + 0.004)]
    top = BACK(0.533, 0); q += [BACK(t, h0) for t in np.linspace(max(0.10, 0.533 - front + 0.04), 0.50, 6)] + [top + 0.0175 * np.array([math.cos(a), math.sin(a)]) for a in np.radians([150, 115, 80, 40, 5])] + [np.array([top[0] + 0.0245, top[1] - 0.05]), np.array([top[0] + 0.0265, top[1] - back])]; return q

def towel_chair(ctx, seed=0, cell="towel_a"):
    """0.76 x 1.52 m, doubled: 38 cm wide. The hem behind the chair hangs 6 to 9 cm above the slabs."""
    root = ctx.root("yard_towel_chair"); nx, ny = 11, 46; P = cloth("towel_chair", lambda: drape(over_back(0.56, 0.86), 0.385, nx, ny, seed, amp=0.022, waves=1.6, skew=0.055, slide=0.030, free=(False, True))); P[..., 0] += 0.035; u, v = np.meshgrid(np.linspace(0, 0.5, nx), np.linspace(1, 0, ny), indexing="ij"); M = Y(); M.skin(P, f"${cell}!", u, v, back=f"${cell}!", gap=0.0075); M.done(ctx, "yard_towel_chair", root)
    a = BACK(0.27, 0.016); S.col(ctx, root, (0.37, 0.012, 0.50), (0.035, *a), (-16.0, 0, 0)); S.col(ctx, root, (0.37, 0.014, 0.84), (0.045, 0.352, 0.505)); S.col(ctx, root, (0.37, 0.045, 0.012), (0.04, 0.330, 0.9475)); return prop(ctx, root, "beach towel", 0.62, "fabric", (0.04, 0.32, 0.62), friction=1.0)

def heap(ctx, seed=0, cell="towel_b", called="wet towel"):
    """Dropped by a child on the way in: crumpled ridges, one corner lies flat."""
    root = ctx.root("yard_towel_heap"); g = rng("heap", seed); n, m = 28, 34
    def hand():
        u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij"); r = np.sqrt(u ** 2 + v ** 2); ph = g.uniform(0, 6, 8); wav = np.zeros_like(u)
        for k in range(8): a = ph[k]; f = 3.0 + 1.1 * k; wav += np.abs(np.sin(f * (u * math.cos(a) + v * math.sin(a)) + ph[-k])) ** 1.6 / (1 + 0.35 * k)
        env = np.clip(1.15 - r, 0, 1) ** 0.6; z = 0.004 + 0.050 * env * wav / 2.2; tw = 0.7 * (1 - r); x = 0.255 * (u * np.cos(tw) - v * np.sin(tw)) + 0.020 * np.sin(5 * v + ph[1]) + 0.018 * np.sin(9 * u + ph[2]); y = 0.300 * (v * np.cos(tw) + u * np.sin(tw)) + 0.022 * np.sin(4.4 * u + ph[3]); return np.stack([x, y, z], 2)
    P = cloth("towel_heap", hand); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); M = Y(); M.skin(P, f"${cell}!", u, v, back=f"${cell}!", gap=0.0035); h = float(P[..., 2].max()); M.done(ctx, "yard_towel_heap", root); S.col(ctx, root, (0.46, 0.52, 0.022), (0, 0, 0.011)); S.col(ctx, root, (0.26, 0.30, max(h - 0.022, 0.01)), (0, 0, 0.018 + max(h - 0.022, 0.01) / 2)); return prop(ctx, root, called, 0.95, "fabric", (0, 0, 0.02), friction=1.0)

def towel_lounger(ctx, seed=0, cell="towel_b", back=38):
    """0.70 x 1.40 m on the seat of the lounger and up its back; at the foot end one corner hangs over the tube. back = angle of the back of the lounger under it."""
    root = ctx.root("yard_towel_lounger"); a = math.radians(back); hy, hz = 0.180, 0.318; nx, ny = 15, 40
    def hand():
        ln = 1.40; y0 = -0.78; k = np.linspace(0, 1, ny) * ln; L1 = hy - y0; pr = np.where(k[:, None] < L1, np.stack([y0 + k, 0 * k + 0.3255], 1), np.stack([hy + (k - L1) * math.cos(a) - 0.0175 * math.sin(a), hz + (k - L1) * math.sin(a) + 0.0175 * math.cos(a)], 1)); u = np.linspace(-0.5, 0.5, nx); P = np.zeros((nx, ny, 3)); g = rng("tl", seed); ph = g.uniform(0, 6, 3)
        for i in range(nx):
            x = u[i] * 0.66 + 0.050; e = max(0.0, abs(x) - 0.290); hang = np.clip(e * 1.0, 0, 0.09); P[i, :, 0] = np.sign(x) * min(abs(x), 0.306 + 0.012 * math.sin(hang * 30)) + 0.05 * (np.linspace(0, 1, ny) - 0.5); sag = 0.018 * np.clip(1 - (x / 0.29) ** 2, 0, 1); P[i, :, 1] = pr[:, 0]; P[i, :, 2] = pr[:, 1] - sag * 0.8 - hang + 0.006 * np.abs(np.sin(7 * u[i] + 5 * np.linspace(0, 1, ny) + ph[0])) * np.abs(np.sin(9 * np.linspace(0, 1, ny) + 3 * u[i] + ph[1]))
        return P
    P = cloth(f"towel_lounger_{back}", hand); u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing="ij"); M = Y(); M.skin(P, f"${cell}!", u, v, back=f"${cell}!", gap=0.003); M.done(ctx, "yard_towel_lounger", root)
    S.col(ctx, root, (0.60, 0.94, 0.008), (0.03, -0.30, 0.323)); c = 0.21; S.col(ctx, root, (0.50, 0.42, 0.008), (0.03, hy + c * math.cos(a) - 0.0185 * math.sin(a), hz + c * math.sin(a) + 0.0185 * math.cos(a)), (back, 0, 0)); return prop(ctx, root, "beach towel", 0.60, "fabric", (0.03, -0.15, 0.33), friction=1.0)

def swimsuit(ctx, seed=0, cell="swim_a"):
    """One-piece of an eleven year old, 58 cm from the shoulder to the bottom, hung over the back at the waist. It has dripped on the slab (a mark of the layout)."""
    root = ctx.root("yard_swimsuit"); M = Y(); pr, L = along(over_back(0.27, 0.30, 0.019), 30); s = np.linspace(0, 1, 30); half = np.interp(s, [0, 0.22, 0.30, 0.42, 0.55, 0.74, 0.86, 1.0], [0.030, 0.098, 0.124, 0.112, 0.105, 0.132, 0.120, 0.034]); u = np.linspace(-1, 1, 11); P = np.zeros((11, 24, 3)); q = slice(6, 30); ph = rng("suit", seed).uniform(0, 6, 2)
    for i in range(11): P[i, :, 0] = u[i] * half[q] - 0.110 + 0.02 * (s[q] - 0.5); rip = 0.0030 * np.sin(6 * u[i] + 14 * s[q] + ph[0]); P[i, :, 1] = pr[q, 0] + rip * np.where(s[q] > 0.5, 1, -0.4); P[i, :, 2] = pr[q, 1] + 0.004 * np.sin(4 * u[i] + ph[1]) * np.abs(s[q] - 0.48)
    P = P if not os.path.exists(os.path.join(DATA, "yard_swimsuit.npz")) else cloth("swimsuit", lambda: P); uu, vv = np.meshgrid(u * 0.13 + 0.13, s[q] * L, indexing="ij"); M.skin(P, "$" + cell, uu, vv, back="$swim_teal", gap=0.0040)
    for t in (-1, 1):                    # straps: from the neckline over the seat side, both lie on the sling, one is twisted
        z = lambda k: pr[min(29, max(0, int(round(k * 29))))]; a = [(-0.110 + t * 0.070, *z(0.20)), (-0.112 + t * 0.082, *z(0.12)), (-0.105 + t * (0.055 if t > 0 else 0.075), *z(0.04)), (-0.105 + t * 0.028, *z(0.0)), (-0.108 + t * 0.022, *z(0.10)), (-0.110 + t * 0.030, *z(0.20))]; M.strap(S.catmull(np.array(a) + [0, -0.002, 0.001], 4), 0.011, 0.0016, "$swim_teal", side=(1, 0, 0))
    M.done(ctx, "yard_swimsuit", root); a = BACK(0.40, 0.020); S.col(ctx, root, (0.20, 0.010, 0.24), (-0.11, *a), (-16.0, 0, 0)); S.col(ctx, root, (0.20, 0.010, 0.28), (-0.11, 0.351, 0.790)); S.col(ctx, root, (0.20, 0.042, 0.010), (-0.11, 0.330, 0.946)); return prop(ctx, root, "wet swimsuit", 0.24, "fabric", (-0.11, 0.33, 0.85), friction=1.0)

def shorts(ctx, seed=0, cell="swim_b"):
    """Trunks of an eight year old, 30 cm at the waist, 33 long, both legs lie as they were pulled off."""
    root = ctx.root("yard_shorts"); M = Y(); g = rng("shorts", seed); ph = g.uniform(0, 6, 4)
    for s in (-1, 1):
        R = []; t = np.arange(20) / 20 * TAU
        for k, (y, cx, a, b) in enumerate(((0.155, 0.070, 0.075, 0.009), (0.140, 0.070, 0.077, 0.010), (0.060, 0.073, 0.082, 0.013), (-0.030, 0.080, 0.086, 0.012), (-0.110, 0.093 + 0.02 * (s > 0), 0.090, 0.010), (-0.172, 0.104 + 0.03 * (s > 0), 0.094, 0.0075))): z = b * np.sin(t) * (1 + 0.28 * np.sin(5 * t + ph[0] + k)) ; R.append(np.stack([s * cx + a * np.cos(t), y + 0.006 * np.sin(3 * t + ph[1]) * (k > 3) + 0 * t, np.maximum(z + b, 0.0006 + 0 * z)], 1))
        M.loft(np.array(R), "$" + cell, closed=True, sharp=80, seed=seed + s); M.loft(np.array(R), "$terry_white", closed=True, flip=True, sharp=80)
    c = S.catmull(np.array([(-0.012, 0.150, 0.0195), (-0.030, 0.115, 0.0235), (-0.052, 0.085, 0.0265), (-0.040, 0.060, 0.0265)]), 4); M.tube(c, 0.0022, "$terry_white", 5); M.tube(c * [-0.6, 1, 1] + [0.004, 0.004, 0.002], 0.0022, "$terry_white", 5); M.done(ctx, "yard_shorts", root); S.col(ctx, root, (0.30, 0.33, 0.018), (0.005, -0.01, 0.009)); return prop(ctx, root, "swim trunks", 0.21, "fabric", (0, 0, 0.009), friction=1.0)

build = assembler({"pad": pad, "pillow": pillow, "towel_chair": towel_chair, "towel_heap": heap, "towel_lounger": towel_lounger, "swimsuit": swimsuit, "shorts": shorts})
