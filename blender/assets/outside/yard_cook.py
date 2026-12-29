"""What lies round the grill. kind: tongs (on their side, opened 7 cm), brush (wire brush with scraper, rests on bristles and the end of its handle), spatula (lies on its blade), chips (Ironbark hickory chunks, top folded over),
corn (one ear; state = husked | half | full), husk_bag (grocery bag with husks and silk, written on by Mark), husks (a few leaves and silk that missed the bag), wasp (drowned in the tea).
Origin: middle on the ground. Long things lie along X, handle to -X."""
from yard_kit import *
META = {"id": "yard_cook", "size": [0.42, 0.08, 0.04], "room": "ext_yard", "prop": True}

def tongs(ctx, seed=0, gap=0.070):
    root = ctx.root("yard_tongs"); M = Y(); st = "stainless_brushed"; L = 0.405; zc = 0.0185
    for s in (-1, 1):
        x = np.linspace(-L / 2 + 0.006, L / 2, 22); k = (x - x[0]) / (x[-1] - x[0]); yc = s * (0.0050 + (gap / 2 - 0.005) * k ** 0.9 + 0.004 * np.sin(np.pi * k)); tip = np.clip((k - 0.86) / 0.14, 0, 1); yc = yc - s * 0.010 * tip ** 2; h = 0.0105 + 0.0075 * np.sin(np.pi * np.clip((k - 0.80) / 0.20, 0, 1) * 0.55) * (k > 0.80); t = 0.0008
        P = np.stack([np.stack([x, yc + a, zc + b * h], 1) for a, b in ((-t, -1), (t, -1), (t, 1), (-t, 1))], 1); M.loft(P, st, closed=True, caps=True, sharp=40)
        q = slice(2, 11); P = np.stack([np.stack([x[q], yc[q] + a * 0.0028, 0 * x[q] + zc + b * 0.0118], 1) for a, b in ((-1, -0.7), (-0.6, -1), (0.6, -1), (1, -0.7), (1, 0.7), (0.6, 1), (-0.6, 1), (-1, 0.7))], 1); M.loft(P, "#black", closed=True, caps=True, sharp=40)
    M.rod((-L / 2 + 0.010, 0, zc - 0.011), (-L / 2 + 0.010, 0, zc + 0.011), 0.0034, "#steel", 10); M.pipe([(-L / 2 + 0.008, -0.006, zc), (-L / 2 - 0.012, -0.008, zc - 0.003), (-L / 2 - 0.012, 0.008, zc - 0.006), (-L / 2 + 0.008, 0.006, zc)], 0.0016, "#steel", 6, 0.006); M.done(ctx, "yard_tongs", root)
    for s in (-1, 1): S.col(ctx, root, (L, 0.008, 0.024), (0, s * (gap / 4 + 0.004), zc - 0.001), (0, 0, s * math.degrees(math.atan2(gap / 2 - 0.005, L)))); S.col(ctx, root, (0.060, 0.012, 0.036), (L / 2 - 0.034, s * (gap / 2 - 0.002), zc))
    return prop(ctx, root, "grill tongs", 0.21, "metal_thin", (0, 0, zc))

def brush(ctx, seed=0):
    """17.5 inches. The bristles in front are bent and full of black grease."""
    root = ctx.root("yard_brush"); M = Y(); g = rng("brush", seed); T = move((-0.235, 0, 0.0136), ry=-0.45); w = "#ashwood"
    P = S.catmull(np.array([(0, 0, 0.0), (0.08, 0, 0.002), (0.17, 0, 0.0), (0.26, 0, 0.004), (0.33, 0, 0.012), (0.43, 0, 0.017)]), 5); a = np.interp(P[:, 0], [0, 0.02, 0.10, 0.24, 0.30, 0.33, 0.42, 0.43], [0.010, 0.0145, 0.0155, 0.0130, 0.0170, 0.0270, 0.0280, 0.0240]); b = np.interp(P[:, 0], [0, 0.02, 0.10, 0.24, 0.33, 0.43], [0.0085, 0.0115, 0.0120, 0.0110, 0.0090, 0.0085]); t = np.arange(12) / 12 * TAU
    M.loft(np.array([[(p[0], ai * math.copysign(abs(math.cos(q)) ** 0.75, math.cos(q)), p[2] + bi * math.copysign(abs(math.sin(q)) ** 0.75, math.sin(q))) for q in t] for p, ai, bi in zip(P, a, b)]), w, closed=True, caps=True, M=T, sharp=60, seed=seed)
    for i in range(8):
        for j in range(4):
            x, y = 0.338 + i * 0.0115, (j - 1.5) * 0.0118; e = g.uniform(-0.0035, 0.0035, 2) + ([0.006, 0] if i > 5 else [0, 0]); z0 = np.interp(x, P[:, 0], P[:, 2]) - 0.0085; M.loft(np.array([[(x + r * math.cos(q), y + r * math.sin(q), z0) for q in np.arange(4) / 4 * TAU] if k == 0 else [(x + e[0] + r * 1.5 * math.cos(q), y + e[1] + r * 1.5 * math.sin(q), zz) for q in np.arange(4) / 4 * TAU] for k, (r, zz) in enumerate(((0.0030, z0), (0.0030, -0.0140 + 0.0008 * g.uniform(-1, 1) + (x - 0.38) * 0.05)))][::-1]), "#brass" if (i + j) % 3 else "#soot", closed=True, caps=True, M=T, sharp=30)
    M.box((0.030, 0.050, 0.0016), (0.445, 0, 0.0150), "#blade", 0.0004, M=T); M.pipe([(0.012, -0.004, 0.008), (-0.016, -0.004, 0.012), (-0.020, 0.004, 0.006), (0.012, 0.004, 0.008)], 0.0012, "#black", 5, 0.008, M=T)
    M.done(ctx, "yard_brush", root); S.col(ctx, root, (0.33, 0.026, 0.022), (-0.075, 0, 0.0145), (0, -0.45, 0)); S.col(ctx, root, (0.125, 0.052, 0.036), (0.160, 0, 0.018)); return prop(ctx, root, "grill brush", 0.17, "wood", (0.02, 0, 0.022))

def spatula(ctx, seed=0):
    """Long turner, 16 inches: slotted blade, bent neck, wooden scales with three rivets, a leather loop."""
    root = ctx.root("yard_spatula"); M = Y(); st = "stainless_brushed"; H = lambda x: 0.0011 + 0.034 * S.smooth((0.075 - x) / 0.050) - 0.022 * np.clip((0.02 - x) / 0.22, 0, 1.0)
    for y0, y1, x0, x1 in ((-0.046, -0.0315, 0.085, 0.190), (-0.0235, -0.008, 0.085, 0.190), (0.0, 0.0155, 0.085, 0.190), (0.0235, 0.046, 0.085, 0.190), (-0.046, 0.046, 0.075, 0.085), (-0.046, 0.046, 0.190, 0.202)): M.box((x1 - x0, y1 - y0, 0.0014), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0008), st, 0.0004)
    x = np.linspace(0.077, -0.205, 26); w = np.interp(x, [-0.205, 0.0, 0.050, 0.077], [0.0085, 0.0080, 0.012, 0.042]); z = H(x); M.loft(np.stack([np.stack([x, w * a, z + b * 0.0009], 1) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))], 1), st, closed=True, caps=True, sharp=40)
    q = x < -0.055; n = int(q.sum())
    for s in (-1, 1): e = np.sin(np.linspace(0.12, np.pi - 0.12, n)) ** 0.25; M.loft(np.stack([np.stack([x[q], 0.0105 * e * a, z[q] + s * (0.0009 + b * 0.0068 * e)], 1) for a, b in (((-1, 0), (-0.86, 0.75), (-0.4, 1), (0.4, 1), (0.86, 0.75), (1, 0)) if s > 0 else ((1, 0), (0.86, 0.75), (0.4, 1), (-0.4, 1), (-0.86, 0.75), (-1, 0)))], 1), "#ashwood", closed=True, caps=True, sharp=50, seed=s)
    for xx in (-0.085, -0.130, -0.175): M.lathe([(0.0030, 0), (0.0026, 0.0006), (0, 0.0008)], "#brass", 10, M=move((xx, 0, float(H(xx)) + 0.0075)))
    low = float(min((z[q] - 0.0077).min(), 0)); M.done(ctx, "yard_spatula", root, at=(0, 0, -low)); S.col(ctx, root, (0.128, 0.092, 0.004), (0.138, 0, 0.002)); rail_col(ctx, root, (0.055, 0, 0.024), (-0.205, 0, 0.016 - low * 0), 0.020, 0.014); return prop(ctx, root, "spatula", 0.23, "metal_thin", (0, 0, 0.016))

def chips(ctx, seed=0, fill=0.55):
    """11 inches wide. More than half is used, so the top is rolled over twice and sinks in on one side."""
    root = ctx.root("yard_chips"); M = Y(); g = rng("chips", seed); n, m = 21, 22; W, H = 0.138, 0.150 + 0.14 * fill; u = np.linspace(-1, 1, n); v = np.linspace(0, 1, m); U, V = np.meshgrid(u, v, indexing="ij"); ph = g.uniform(0, 6, 5)
    b = np.interp(V, [0, 0.05, 0.35, 0.65, 0.88, 1.0], [0.046, 0.055, 0.060, 0.046, 0.017, 0.006]); a = np.interp(V, [0, 0.1, 0.7, 1.0], [0.126, 0.131, 0.135, 0.138]); th = np.clip(1 - np.abs(U) ** 3.2, 0, 1) ** 0.55; cr = 0.0032 * (np.abs(np.sin(4.2 * U + 7 * V + ph[0])) + np.abs(np.sin(9 * V - 3.1 * U + ph[1])) - 1) * np.sin(np.pi * np.clip(V, 0.02, 1)) * th; Z = V * H * (1 - 0.035 * U * V); lean = 0.020 * V ** 2
    front = np.stack([U * a, -b * th + cr + lean, Z], 2); back = np.stack([-U * a, b * th + cr[::-1] + lean, Z], 2); M.skin(front, "#chips!", (U + 1) / 2, 0.02 + 0.72 * V); M.skin(back, "#soot", U * 0.13, V * 0.3); e = np.concatenate([front[:, 0], back[1:-1, 0]]); T3 = S.ears(e[:, :2]); M.add(e, T3[:, ::-1], e[T3[:, ::-1]][..., :2], "#soot")
    r = 0.011; pt = [(0.020, H - 0.012), (0.019, H + 0.004), (0.010, H + r), (0.0, H + 0.007), (-0.0155, H - 0.004), (-0.024, H - 0.022), (-0.029, H - 0.050)]; P, L = along(S.catmull(np.array(pt), 4), 16); Q = np.zeros((n, 16, 3)); Q[..., 0] = u[:, None] * 0.1385; Q[..., 1] = P[None, :, 0] + 0.0025 * np.sin(6 * u[:, None] + ph[2]) * (np.arange(16) / 15); Q[..., 2] = P[None, :, 1] - 0.035 * H * u[:, None] + 0.003 * np.sin(5 * u[:, None] + ph[3]); M.skin(Q, "#soot", np.broadcast_to(u[:, None] * 0.14, (n, 16)), np.broadcast_to(np.linspace(0, L, 16)[None], (n, 16)), back="#soot", gap=0.004)
    M.done(ctx, "yard_chips", root); S.col(ctx, root, (0.250, 0.100, H * 0.62), (0, 0.004, H * 0.31)); S.col(ctx, root, (0.265, 0.050, H * 0.42), (0, 0.010, H * 0.80)); return prop(ctx, root, "hickory chunks", 1.35, "paper", (0, 0.004, H * 0.32), friction=0.8)

# ------------------------------------------------------------------ corn
def leaf(M, base, d, up, ln, w, curl, cell="#husk", n=9, twist=0.0, back=True):
    """One husk leaf from `base` along d (unit), hollow towards -up, tip bent by `curl` (radians over its length) towards +up."""
    d, up = unit(np.asarray(d, float)), np.asarray(up, float); up = unit(up - d * up.dot(d)); s = np.cross(d, up); k = np.linspace(0, 1, n); p = np.zeros((n, 3)); q = np.array(base, float); dr = d; P = np.zeros((5, n, 3))
    for i in range(n):
        a = curl * k[i] ** 1.4; dr = d * math.cos(a) + up * math.sin(a); nn = up * math.cos(a) - d * math.sin(a); p[i] = q; wd = w * math.sin(math.pi * min(1, 0.22 + 0.80 * k[i]) ** 1.0) ** 0.8 if k[i] < 0.995 else 0.0015; ss = s * math.cos(twist * k[i]) + nn * math.sin(twist * k[i])
        for j, u in enumerate((-1, -0.5, 0, 0.5, 1)): P[j, i] = q + ss * u * wd / 2 - nn * (u * u) * wd * 0.22 * (1 - 0.6 * k[i])
        q = q + dr * ln / (n - 1)
    u, v = np.meshgrid(np.linspace(0, 0.055, 5), k * 0.1400, indexing="ij"); M.skin(P[::-1], cell, u, v, back="#husk" if back else None, gap=0.0006)

def corn(ctx, seed=0, state="husked"):
    """An ear of 19 to 21 cm; the kernels at the tip did not fill. Lies on its kernels (or on its husk), tip to +X."""
    root = ctx.root("yard_corn"); M = Y(); g = rng("corn", seed); L = g.uniform(0.186, 0.208); R = g.uniform(0.0222, 0.0245); pf = [(0.004, -L / 2 - 0.002), (R * 0.72, -L / 2), (R * 0.95, -L / 2 + 0.012), (R, -L * 0.20), (R * 0.97, L * 0.05), (R * 0.84, L * 0.28), (R * 0.58, L * 0.42), (R * 0.30, L / 2 - 0.004), (0, L / 2)]
    prof = S.catmull(np.array(pf), 3); prof[:, 0] = np.maximum(prof[:, 0], 0); lift = R + (0.0035 if state == "full" else 0.0); T = move((0, 0, lift), ry=90) @ move(rz=g.uniform(0, 360)); M.lathe(prof, "#kernels", 18, M=T, sharp=70, seed=seed, wobble=lambda t: 1 + 0.018 * np.cos(8 * t)); M.lathe([(0.0085, -L / 2 - 0.030), (0.0100, -L / 2 - 0.028), (0.0120, -L / 2 - 0.004), (0.0135, -L / 2 + 0.002)], "#husk", 10, M=T); M.lathe([(0.0, -L / 2 - 0.0300), (0.0085, -L / 2 - 0.0300)], "#husk", 10, M=T)
    c = np.array([0, 0, lift]); b = np.array([-L / 2 - 0.004, 0, lift]); ex = np.array([1.0, 0, 0])
    if state != "husked":
        n = 7 if state == "full" else 9
        for i in range(n):
            a = i / n * TAU + g.uniform(-0.2, 0.2); o = np.array([0, math.cos(a), math.sin(a)]); shut = state == "full" or i in (0, 1)
            if shut: p0 = b + o * 0.012; d = ex + o * 0.105; leaf(M, p0, d, o, L * g.uniform(0.96, 1.05), 0.040, -0.20 if state == "full" else -0.12)
            else:
                f = np.array([0, o[1], max(o[2], -0.12)]); d = ex * -0.35 + f * 0.9; leaf(M, b + f * 0.012 + [0, 0, 0.002 if o[2] < 0 else 0], d, -ex + [0, 0, -0.35 if o[2] > -0.1 else 0.25], L * g.uniform(0.62, 0.98), g.uniform(0.024, 0.035), g.uniform(0.35, 1.5), n=11, twist=g.uniform(-1.3, 1.3))
    if state != "husked" or seed % 3 == 0:
        for i in range(9 if state != "husked" else 3): a = g.uniform(0, TAU); s0 = c + ex * (L / 2 - 0.010) + np.array([0, math.cos(a), math.sin(a)]) * 0.006; e = s0 + np.array([g.uniform(0.02, 0.05), math.cos(a) * 0.022, -lift * 0.6 + 0.01 * math.sin(a)]); M.tube(S.catmull(np.array([s0, (s0 + e) / 2 + [0.006, 0, 0.006], e]), 3), 0.0007, "#silk", 3, caps=False)
    allz = min(p[0][:, 2].min() for p in M.parts); M.done(ctx, "yard_corn", root, at=(0, 0, -min(0.0, allz))); rr = R + (0.004 if state != "husked" else 0); S.col(ctx, root, (L * 0.80, 2 * rr * 0.80, 2 * rr * 0.80), (-0.012, 0, rr)); return prop(ctx, root, "ear of corn", 0.28 if state == "husked" else 0.36, "food_hard", (0, 0, rr), collider="hull" if state == "husked" else "compound")

def husk_bag(ctx, seed=0):
    """Grocery bag, 12 x 7 x 14 inches, rolled down once. Full to the edge with husks."""
    root = ctx.root("yard_husk_bag"); M = Y(); g = rng("hbag", seed); w, d, H = 0.300, 0.176, 0.285; ph = g.uniform(0, 6, 4); th = lambda P, z: P * (1 + 0.012 * np.sin(5 * np.arctan2(P[:, 1:2], P[:, 0:1]) + ph[0] + 9 * z) + 0.010 * np.sin(9 * np.arctan2(P[:, 1:2], P[:, 0:1]) + ph[1] - 14 * z)); ring = lambda a, b, z, r=0.010: np.column_stack([th(S.rounded(a, b, r, 4), z), np.full(20, z) + 0.004 * np.sin(3 * np.arange(20) / 20 * TAU + ph[2]) * (z > 0.2)])
    M.loft(np.array([ring(w - 0.004, d - 0.004, 0.0), ring(w, d, 0.010), ring(w + 0.006, d + 0.014, 0.10), ring(w + 0.004, d + 0.018, 0.19), ring(w + 0.012, d + 0.020, H - 0.004), ring(w + 0.020, d + 0.028, H), ring(w + 0.024, d + 0.032, H - 0.006), ring(w + 0.022, d + 0.030, H - 0.034), ring(w + 0.018, d + 0.026, H - 0.036)]), "#kraft", closed=True, sharp=30); M.loft(np.array([ring(w - 0.004, d + 0.004, 0.17), ring(w + 0.008, d + 0.016, H - 0.002), ring(w + 0.012, d + 0.020, H - 0.004)]), "#kraft", closed=True, flip=True, sharp=30); P = S.rounded(w - 0.004, d - 0.004, 0.010, 4); T3 = S.ears(P); M.add(np.column_stack([P, 0 * P[:, 0]]), T3[:, ::-1], P[T3[:, ::-1]], "#kraft")
    P = S.rounded(w, d + 0.006, 0.010, 4); M.add(np.column_stack([P, np.full(20, H - 0.075)]), T3, P[T3], "#husk"); M.card("#bag_tape!", 0.090, 0.027, move((0.030, -(d / 2 + 0.0125), 0.145), rz=0, rx=91, ry=0), nx=4)
    for i in range(34):
        x, y = g.uniform(-0.115, 0.115), g.uniform(-0.060, 0.060); a = g.uniform(0, TAU); d_ = np.array([math.cos(a), math.sin(a), g.uniform(-0.15, 0.55)]); lim = min((0.145 - abs(x)) if abs(math.cos(a)) > 0.5 else 1, (0.082 - abs(y)) if abs(math.sin(a)) > 0.5 else 1); up = [0, 0, 1]; leaf(M, (x - d_[0] * 0.03, y - d_[1] * 0.03, H - 0.072 + 0.055 * g.random()), d_, up, min(0.17, max(0.075, lim + 0.055 + d_[2] * 0.10)), 0.045, g.uniform(-0.5, 0.9), n=6, twist=g.uniform(-0.8, 0.8), back=True)
    for i in range(14): x, y = g.uniform(-0.09, 0.09), g.uniform(-0.05, 0.05); z = H - 0.010 + 0.02 * g.random(); a = g.uniform(0, TAU); M.tube(S.catmull(np.array([(x, y, z), (x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z + 0.010), (x + 0.045 * math.cos(a + 0.6), y + 0.045 * math.sin(a + 0.6), z - 0.004)]), 3), 0.0008, "#silk", 3, caps=False)
    M.done(ctx, "yard_husk_bag", root); S.col(ctx, root, (w, d, H - 0.03), (0, 0, (H - 0.03) / 2)); return prop(ctx, root, "bag of husks", 0.75, "paper", (0, 0, 0.12))

def husks(ctx, seed=0):
    root = ctx.root("yard_husks"); M = Y(); g = rng("husks", seed)
    for i in range(6): a = g.uniform(0, TAU); r = 0.05 + 0.20 * g.random(); b = g.uniform(0, TAU); leaf(M, (r * math.cos(a), r * math.sin(a), 0.0045), (math.cos(b), math.sin(b), 0.0), (0, 0, 1), g.uniform(0.09, 0.17), 0.038, g.uniform(0.05, 0.45), n=7, twist=g.uniform(-0.2, 0.2))
    for i in range(16): x, y = g.normal(0.03, 0.06), g.normal(-0.02, 0.06); a = g.uniform(0, TAU); M.tube(S.catmull(np.array([(x, y, 0.0012), (x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), 0.0030), (x + 0.045 * math.cos(a + 0.8), y + 0.045 * math.sin(a + 0.8), 0.0012)]), 3), 0.0007, "#silk", 3, caps=False)
    for p in M.parts: p[0][:, 2] = np.maximum(p[0][:, 2], 0.0004)
    M.done(ctx, "yard_husks", root); return root

def wasp(ctx, seed=0):
    """Yellowjacket of 13 mm that found the iced tea. It lies on its side, wings together. Goes to the bottom of a glass."""
    root = ctx.root("yard_wasp"); M = Y(); T = move((0, 0, 0.0021), rx=68); ell = lambda c, a, b, mat, n=8: M.lathe([(b * math.sin(k * math.pi / 5), c - a * math.cos(k * math.pi / 5)) for k in range(6)], mat, n, M=T @ move(rx=90)); ell(0.0045, 0.0016, 0.0016, "#black"); ell(0.0018, 0.0021, 0.0019, "#black")
    for k, m in enumerate(("#yellow", "#black", "#yellow", "#black")): z0, z1 = -0.0006 - k * 0.0016, -0.0006 - (k + 1) * 0.0016; r = lambda z: 0.0021 * math.sqrt(max(0.02, 1 - ((z + 0.0036) / 0.0036) ** 2)); M.lathe([(r(z1), z1), (r(z0), z0)], m, 8, M=T @ move(rx=90))
    for s in (-1, 1): P = np.array([[(s * 0.0010 + s * 0.0014 * v, 0.0010 + 0.0095 * u, 0.0020 + 0.0003 * v) for v in (0, 1)] for u in (0, 0.5, 1)]); u, v = np.meshgrid((0, 0.5, 1), (0, 1), indexing="ij"); M.skin(P if s > 0 else P[:, ::-1], "#grey", u * 0.01, v * 0.003, M=T, back="#grey", gap=0.0001)
    z = min(float(p[0][:, 2].min()) for p in M.parts); M.done(ctx, "yard_wasp", root, at=(0, 0, -z)); return prop(ctx, root, "wasp", 0.0001, "food_soft", collider="hull")

build = assembler({"tongs": tongs, "brush": brush, "spatula": spatula, "chips": chips, "corn": corn, "husk_bag": husk_bag, "husks": husks, "wasp": wasp})
