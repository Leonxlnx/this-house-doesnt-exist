"""Paddling pool and water toys. kind: pool (three rings, 1.52 m, water 16 cm deep since noon; behaviour yard_pool: things swim, splash, the hose fills it), duck, boat (tug), ring (swim ring, 56 cm, a little soft), beachball (36 cm, six colours, has lost air),
goggles (child, blue), cup (yellow stacking cup), pump (foot pump beside the pool).
Origin: ground, middle, lowest point 0. Swimming things get their place from the layout: POOL_WATER over the origin of the pool. Density of the props is right, so they float by themselves."""
from yard_kit import *
META = {"id": "yard_water", "size": [1.52, 1.52, 0.42], "room": "ext_yard", "prop": True}
POOL_R, TUBE, POOL_WATER = 0.675, 0.078, 0.170          # middle of the rings, their thickness, surface

def pool(ctx, seed=0):
    root = ctx.root("yard_pool"); M = Y(); g = rng("pool", seed); ph = g.uniform(0, 6, 3); R, r = POOL_R, TUBE; q = r * 0.86; n, m = 64, 14
    # three rings that press each other flat; the top one is soft and sags where the children sat
    for k in range(3):
        z = q + k * 2 * q * 0.98; t = np.arange(n + 1) / n * TAU; b = np.arange(m + 1) / m * TAU; sag = (0.022 * np.exp(-((np.mod(t - 4.2 + math.pi, TAU) - math.pi) / 0.32) ** 2) + 0.006 * np.sin(3 * t + ph[0])) * (k == 2); pk = 0.0016 * np.sin(26 * t + k) ; A, B = np.meshgrid(t, b, indexing="ij"); rr = r * (1 + 0.05 * (k == 0)); c = R + rr * np.cos(B) + pk[:, None] * np.cos(B); zz = z + q * np.sign(np.sin(B)) * np.abs(np.sin(B)) ** 0.86 - sag[:, None] * (0.5 + 0.5 * np.sin(B)); P = np.stack([c * np.cos(A), c * np.sin(A), zz], 2); cell = ("#poolring!", "#poolring!", "#blue")[k]
        if k < 2:                        # print runs round five times: five strips, so that no triangle crosses the end of the picture
            for p in range(4): i = slice(p * 16, p * 16 + 17); u, v = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, m + 1), indexing="ij"); M.skin(P[i], "#poolring!", u, np.abs(2 * v - 1) * 0.98 + 0.01)
        else: M.skin(P, cell, A * R, B * r)
    for k in range(1, 3): t = np.arange(48) / 48 * TAU; z = q * 0.98 * 2 * k; M.tube([(R * math.cos(a) , R * math.sin(a), z) for a in t], 0.030, "#blue", 4, closed=True, flat=1.0)          # what is left between two rings
    Rb = R - r * 0.55; rs = np.linspace(1, 0.02, 7); T = np.arange(32) / 32 * TAU; w = lambda s, a: 0.0035 + 0.0022 * math.sin(7 * a + 5 * s + ph[1]) * s; P = np.array([[(s * Rb * math.cos(a), s * Rb * math.sin(a), w(s, a)) for a in np.append(T, TAU)] for s in rs]); u = 0.5 + P[..., 0] / (2 * Rb); v = 0.5 + P[..., 1] / (2 * Rb); M.skin(np.swapaxes(P, 0, 1), "#poolfloor!", u.T, v.T)
    v0 = move((R * math.cos(1.1), R * math.sin(1.1), q * 0.98 * 5 + q * 0.93)); M.lathe([(0.012, -0.002), (0.012, 0.003), (0.005, 0.004), (0.005, 0.011), (0, 0.011)], "#white", 12, M=v0)
    M.done(ctx, "yard_pool_vinyl", root); W = Y(); t = np.arange(40) / 40 * TAU; W.lathe([(R - r * 0.98, POOL_WATER), (0.0, POOL_WATER)], "out_water", 40); ctx.hs(W.done(ctx, "yard_pool_water", root), {"part": "water"})
    ctx.fx("basin", {"part": "basin", "basin": {"type": "ellipse", "size": [2 * (R - r * 0.90), 2 * (R - r * 0.90)], "depth": 0.38, "taper": 1.0}, "level": POOL_WATER}, (0, 0, 0.006), root)
    for i in range(16): a = (i + 0.5) / 16 * TAU; S.col(ctx, root, (0.150, 0.300, 0.375), (R * math.cos(a), R * math.sin(a), 0.1875), (0, 0, math.degrees(a)), mat="rubber")
    S.col(ctx, root, (1.10, 1.10, 0.008), (0, 0, 0.004), mat="plastic"); ctx.hs(root, {"behavior": "yard_pool", "name": "paddling pool"}); return root

def duck(ctx, seed=0):
    """Bath duck, 9 cm, its beak bitten."""
    root = ctx.root("yard_duck"); M = Y(); s_ = lambda *a, **k: move(*a, **k); ov = [(r, z) for r, z in ((0.0, 0.0), (0.020, 0.0), (0.033, 0.009), (0.0385, 0.022), (0.035, 0.036), (0.022, 0.045), (0, 0.048))]; T = np.diag([0.86, 1.22, 1, 1]).astype(float); M.lathe(ov, "#yellow", 18, M=T, sharp=80); M.lathe([(0, 0), (0.014, 0.003), (0.0220, 0.014), (0.0225, 0.024), (0.0160, 0.037), (0, 0.043)], "#yellow", 16, M=s_((0, -0.020, 0.040)), sharp=80)
    M.loft(np.array([[(0.0085 * k * math.cos(a), -0.040 - y, 0.0610 + 0.0050 * k * math.sin(a) + dz) for a in np.arange(10) / 10 * TAU] for y, k, dz in ((0, 1.0, 0), (0.009, 1.15, -0.001), (0.0150, 0.7, 0.001))]), "#orange_pl", closed=True, caps=True, sharp=60); M.loft(np.array([[(0.012 * k * math.cos(a), 0.032 + y, 0.030 + 0.007 * k * math.sin(a) + dz) for a in np.arange(8) / 8 * TAU] for y, k, dz in ((0, 1.0, 0), (0.012, 0.8, 0.007), (0.021, 0.2, 0.015))]), "#yellow", closed=True, caps=True, flip=True, sharp=60)
    for s in (-1, 1): M.lathe([(0.0042, 0), (0.0036, 0.0015), (0, 0.0020)], "#black", 10, M=frame((s * 0.0125, -0.0385, 0.0700), (s * 0.55, -0.82, 0.15))); M.loft(np.array([[(s * (0.030 + 0.004 * math.sin(math.pi * k)) , -0.012 + 0.040 * k, 0.026 + 0.012 * h * math.sin(math.pi * (0.15 + 0.75 * k))) for h in (-1, 0, 1)] for k in np.linspace(0, 1, 5)]), "#yellow", flip=s < 0, sharp=80)
    M.done(ctx, "yard_duck", root); S.col(ctx, root, (0.060, 0.085, 0.045), (0, 0, 0.0235)); S.col(ctx, root, (0.040, 0.052, 0.040), (0, -0.026, 0.062)); return prop(ctx, root, "rubber duck", 0.040, "rubber", (0, 0, 0.018))
def boat(ctx, seed=0):
    """Plastic tug, 19 cm: red hull, white cabin, blue funnel. Sun has bleached one side."""
    root = ctx.root("yard_boat"); M = Y(); hull = lambda z, k: np.array([(k * 0.038 * w, y, z) for w, y in ((1, 0.085), (1.02, 0.02), (0.95, -0.035), (0.62, -0.075), (0.0, -0.098), (-0.62, -0.075), (-0.95, -0.035), (-1.02, 0.02), (-1, 0.085))][::-1]); M.loft(np.array([hull(0, 0.72) * [1, 0.90, 1], hull(0.006, 0.84) * [1, 0.94, 1], hull(0.034, 1.0), hull(0.050, 1.04), hull(0.050, 0.94) * [1, 0.97, 1], hull(0.040, 0.93) * [1, 0.97, 1]]), "#red", closed=True, sharp=50)
    for z, k, up in ((0.0, 0.72, False), (0.040, 0.93, True)): P = hull(z, k) * [1, 0.90 if not up else 0.97, 1]; T3 = S.ears(P[:, :2]); M.add(P, T3 if up else T3[:, ::-1], P[(T3 if up else T3[:, ::-1])][..., :2], "#red" if not up else "#yellow")
    M.box((0.046, 0.062, 0.034), (0, 0.020, 0.0565), "#white", 0.006, round_=True); M.box((0.034, 0.034, 0.028), (0, 0.008, 0.0865), "#white", 0.005, round_=True); M.box((0.044, 0.044, 0.005), (0, 0.007, 0.1025), "#red", 0.002, round_=True); M.lathe([(0.0095, 0), (0.0090, 0.036), (0.0065, 0.036), (0.0065, 0.030), (0, 0.030)], "#blue", 14, M=move((0, 0.042, 0.070))); [M.box((0.0012, 0.013, 0.011), (s * 0.0172, 0.008, 0.0890), "#navy", 0.0003) for s in (-1, 1)]; M.box((0.022, 0.0012, 0.011), (0, -0.0092, 0.0890), "#navy", 0.0003)
    M.done(ctx, "yard_boat", root); S.col(ctx, root, (0.074, 0.170, 0.050), (0, 0, 0.025)); S.col(ctx, root, (0.046, 0.066, 0.055), (0, 0.020, 0.077)); return prop(ctx, root, "tug boat", 0.115, "plastic", (0, 0.005, 0.016))
def ring(ctx, seed=0):
    """Swim ring lying flat, one third of the air is out: a fold at the inner seam."""
    root = ctx.root("yard_swim_ring"); M = Y(); R, r = 0.200, 0.074; g = rng("ring", seed); ph = g.uniform(0, 6); n, m = 48, 14; t = np.arange(n + 1) / n * TAU; b = np.arange(m + 1) / m * TAU; A, B = np.meshgrid(t, b, indexing="ij"); sq = 0.80 - 0.10 * np.sin(A + ph); fold = 0.006 * np.sin(17 * A) * np.clip(-np.cos(B), 0, 1) ** 2; c = R + (r + fold) * np.cos(B); P = np.stack([c * np.cos(A), c * np.sin(A), (r + fold) * sq * np.sin(B)], 2); P[..., 2] = np.maximum(P[..., 2], -r * 0.70); P[..., 2] += r * 0.70
    for k in range(8): i = slice(k * 6, k * 6 + 7); M.skin(P[i], ("#pink", "#white")[k % 2], (A * R)[i], (B * r)[i])
    M.lathe([(0.010, -0.002), (0.010, 0.002), (0.0045, 0.003), (0.0045, 0.010), (0, 0.010)], "#white", 10, M=move((R * math.cos(0.5), R * math.sin(0.5), r * 1.49))); M.done(ctx, "yard_swim_ring", root); h = float(P[..., 2].max())
    for i in range(8): a = (i + 0.5) / 8 * TAU; S.col(ctx, root, (0.135, 0.185, h * 0.92), (R * math.cos(a), R * math.sin(a), h * 0.47), (0, 0, math.degrees(a)))
    return prop(ctx, root, "swim ring", 0.19, "rubber", (0, 0, h / 2))
def beachball(ctx, seed=0):
    """36 cm, two days without air pump: flat below, dimples between the panels."""
    root = ctx.root("yard_beach_ball"); M = Y(); R = 0.178; n, m = 36, 18; a = np.linspace(0, TAU, n + 1); b = np.linspace(-math.pi / 2, math.pi / 2, m + 1); A, B = np.meshgrid(a, b, indexing="ij"); rr = R * (1 - 0.022 * np.abs(np.cos(3 * A)) ** 12 * np.cos(B)); P = np.stack([rr * np.cos(B) * np.cos(A), rr * np.cos(B) * np.sin(A), rr * np.sin(B)], 2) @ move(rz=20 + 47 * seed, rx=58 + 20 * seed, ry=25)[:3, :3].T; P[..., 2] = np.where(P[..., 2] < -R * 0.90, -R * 0.90 + 0.10 * (P[..., 2] + R * 0.90), P[..., 2]); z0 = P[..., 2].min(); P[..., 2] -= z0
    for k in range(6): i = slice(k * 6, k * 6 + 7); M.skin(P[i], ("#red", "#white", "#blue", "#white", "#yellow", "#white")[k], (A * R)[i], (B * R)[i])
    M.done(ctx, "yard_beach_ball", root); return prop(ctx, root, "beach ball", 0.105, "rubber", collider="sphere", restitution=0.70, friction=0.5, rolls=0.06)
def goggles(ctx, seed=0):
    root = ctx.root("yard_goggles"); M = Y()
    for s in (-1, 1): T = move((s * 0.031, 0, 0.020), rx=78, rz=s * 8); M.lathe([(0.0165, -0.012), (0.0215, -0.012), (0.0225, -0.004), (0.0205, 0.004), (0.0175, 0.005)], "#navy", 20, M=T @ np.diag([1.18, 0.90, 1, 1]), sharp=50); M.lathe([(0.0185, 0.0042), (0, 0.0046)], "#blue", 20, M=T @ np.diag([1.18, 0.90, 1, 1]))
    M.rod((-0.010, -0.002, 0.021), (0.010, -0.002, 0.021), 0.0032, "#navy", 8); M.tube(S.catmull(np.array([(0.054, 0.006, 0.014), (0.075, 0.030, 0.0065), (0.055, 0.075, 0.0030), (0.0, 0.090, 0.0030), (-0.050, 0.070, 0.0030), (-0.078, 0.034, 0.0060), (-0.054, 0.006, 0.014)]), 5), 0.0028, "#black", 6)
    z = min(p[0][:, 2].min() for p in M.parts); M.done(ctx, "yard_goggles", root, at=(0, 0, -z)); S.col(ctx, root, (0.115, 0.024, 0.040), (0, 0, 0.020)); S.col(ctx, root, (0.140, 0.080, 0.006), (0, 0.050, 0.003)); return prop(ctx, root, "swim goggles", 0.055, "rubber", (0, 0.01, 0.014))
def cup(ctx, seed=0):
    root = ctx.root("yard_cup"); M = Y(); M.lathe([(0, 0), (0.030, 0), (0.0325, 0.002), (0.0390, 0.078), (0.0405, 0.079), (0.0405, 0.082), (0.0372, 0.082), (0.0305, 0.004), (0, 0.0035)], "#lime" if seed % 2 else "#yellow", 26, sharp=45); M.done(ctx, "yard_cup", root); S.col(ctx, root, (0.052, 0.052, 0.004), (0, 0, 0.002)); [S.col(ctx, root, (0.003, 0.032, 0.080), (0.0355 * math.cos(i * TAU / 8), 0.0355 * math.sin(i * TAU / 8), 0.041), (0, 5, math.degrees(i * TAU / 8))) for i in range(8)]; return prop(ctx, root, "plastic cup", 0.024, "plastic", (0, 0, 0.034))
def pump(ctx, seed=0):
    """Foot pump: two boards, blue bellows between them, 60 cm of ribbed hose."""
    root = ctx.root("yard_pump"); M = Y(); 
    M.box((0.170, 0.240, 0.012), (0, 0, 0.006), "#grey", 0.004); M.box((0.160, 0.232, 0.012), (0, -0.116, 0.006), "#grey", 0.004, M=move((0, 0.112, 0.014), rx=-19)); R = []
    for k in range(9): f = k / 8; a = -19 * f; r = 0.066 + 0.007 * (k % 2); t = np.arange(20) / 20 * TAU; q = np.stack([r * np.cos(t), -0.130 + r * np.sin(t), 0 * t, 0 * t + 1], 1); R.append((q @ move((0, 0.112, 0.0125), rx=a).T)[:, :3])
    M.loft(np.array(R), "#blue", closed=True, sharp=40); p = S.catmull(np.array([(0.080, 0.070, 0.0085), (0.150, 0.090, 0.0065), (0.230, 0.020, 0.0065), (0.180, -0.120, 0.0065), (0.260, -0.200, 0.0065), (0.340, -0.180, 0.0065)]), 14); M.tube(p, 0.0065 + 0 * np.arange(len(p)) - 0.0012 * (np.arange(len(p)) % 2), "#white", 8); M.done(ctx, "yard_pump", root); S.col(ctx, root, (0.170, 0.240, 0.040), (0, 0, 0.020)); S.col(ctx, root, (0.160, 0.110, 0.050), (0, -0.055, 0.055)); return prop(ctx, root, "foot pump", 0.62, "plastic", (0, 0, 0.03))

build = assembler({"pool": pool, "duck": duck, "boat": boat, "ring": ring, "beachball": beachball, "goggles": goggles, "cup": cup, "pump": pump})
