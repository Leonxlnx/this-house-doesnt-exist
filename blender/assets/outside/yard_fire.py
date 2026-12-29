"""Fire pit and what belongs to it. kind: pit (steel bowl of 36 inches on a ring with four feet, rust and old black paint, ash and burnt ends of Tuesday's logs; behaviour fire_pit), screen (spark screen: dome of wire with a ring to lift it),
log (split firewood, n = 0 to 3 different ones; they burn when they lie in the pit), stick (telescope fork for marshmallows, mallow = None | white | done), poker (hook of 80 cm), mallow (one marshmallow).
Origin: middle on the ground; long things along X. BED = height of the ash in the pit, RIM = height of the flange, RB = inner radius there."""
from yard_kit import *
META = {"id": "yard_fire", "size": [0.92, 0.92, 0.36], "room": "ext_yard"}
RIM, RB, BED = 0.345, 0.385, 0.185
BOWL = [(0.0, 0.112), (0.120, 0.116), (0.225, 0.136), (0.310, 0.178), (0.360, 0.240), (0.381, 0.300), (0.385, 0.340)]

def wood(M, a, b, r, cell, end, seed, n=9, squash=0.86, split=None, wob=0.10, M_=None):
    """A log from a to b with bark, its ends cut. split: angle in degrees where it is split flat."""
    g = rng("wood", seed); a, b = np.asarray(a, float), np.asarray(b, float); k = np.linspace(0, 1, 6); T = frame(a, b - a); L = np.linalg.norm(b - a); t = np.arange(n) / n * TAU; w = 1 + wob * np.array([math.sin(2 * q + seed) + 0.6 * math.sin(3 * q + 2.1 * seed) for q in t]); R = []
    for i, z in enumerate(k):
        q = r * w * (1 + 0.05 * np.sin(5 * z + seed + 2 * t)); x, y = q * np.cos(t), q * np.sin(t) * squash
        if split is not None: s = math.radians(split); e = x * math.cos(s) + y * math.sin(s); cut = np.minimum(e, r * 0.18) - e; x, y = x + cut * math.cos(s), y + cut * math.sin(s)
        R.append(np.stack([x + 0.004 * math.sin(4 * z + seed), y, np.full(n, z * L) + (0.004 * np.sin(2 * t + seed) if i in (0, 5) else 0)], 1))
    M.loft(np.array(R), cell, closed=True, M=T if M_ is None else M_ @ T, sharp=50, seed=seed)
    for i, up in ((0, False), (5, True)): c = R[i].mean(0); V = np.concatenate([R[i], [c]]); F = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); F = F if up else F[:, ::-1]; uv = 0.5 + V[:, :2] / (2.4 * r); M.add(V, F, uv[F], end, M=T if M_ is None else M_ @ T, sharp=30)

def pit(ctx, seed=0):
    root = ctx.root("yard_fire_pit"); M = Y(); g = rng("pit", seed); ru = "yard_rust"
    M.lathe([(0.0, 0.1095), (0.120, 0.1135), (0.227, 0.1335), (0.3125, 0.1760), (0.3625, 0.2390), (0.3835, 0.2995), (0.3875, 0.3395), (0.4480, RIM - 0.0055), (0.4500, RIM - 0.0080), (0.4530, RIM - 0.0060), (0.4530, RIM - 0.0010), (0.4500, RIM), (0.3850, RIM)][1:], ru, 56, sharp=45); M.lathe([(r, z) for r, z in BOWL[::-1]] , ru, 48, sharp=60)          # outside of the bowl, flange; inside
    M.lathe([(0.0, 0.1095), (0.120, 0.1135)], ru, 24)
    M.tube([(0.300 * math.cos(t), 0.300 * math.sin(t), 0.158) for t in np.arange(40) / 40 * TAU], 0.0095, ru, 8, closed=True)
    for i in range(4):
        t = math.radians(45 + 90 * i); c, s = math.cos(t), math.sin(t); M.pipe([(0.292 * c, 0.292 * s, 0.158), (0.392 * c, 0.392 * s, 0.150), (0.408 * c, 0.408 * s, 0.010), (0.452 * c, 0.452 * s, 0.0085)], 0.0085, ru, 8, 0.03); S.col(ctx, root, (0.13, 0.03, 0.150), (0.39 * c, 0.39 * s, 0.075), (0, 0, 45 + 90 * i))
    for s in (-1, 1): M.pipe([(s * 0.447, -0.060, RIM - 0.004), (s * 0.497, -0.060, RIM + 0.004), (s * 0.497, 0.060, RIM + 0.004), (s * 0.447, 0.060, RIM - 0.004)], 0.0065, ru, 8, 0.025)
    # ash: low heap, lighter on top, footprints of the poker; the bowl has been wet twice, so the edge is grey mud
    rr = np.linspace(0, 1, 9); A = np.arange(28) / 28 * TAU; ph = g.uniform(0, 6, 4); Rb = 0.296; h = lambda r, t: BED - 0.018 - 0.016 * r ** 2 + 0.020 * np.exp(-((r - 0.25) / 0.3) ** 2) + 0.007 * np.sin(3 * t + ph[0]) * r + 0.006 * np.sin(5 * t + 7 * r + ph[1]) * (1 - r) ** 0.5; P = np.array([[(r * Rb * math.cos(t), r * Rb * math.sin(t), h(r, t)) for t in A] for r in rr[::-1]]); M.loft(P, "#ash", closed=True, flip=False, sharp=80)
    M.done(ctx, "yard_fire_pit_bowl", root)
    # what did not burn: three charred logs and small coals. Its own object, they glow when it burns
    K = Y(); lay = (((-0.200, -0.070, 0.216), (0.165, 0.045, 0.232), 0.040, 1), ((-0.110, 0.170, 0.214), (0.075, -0.175, 0.268), 0.036, 2), ((0.050, 0.180, 0.212), (0.215, -0.010, 0.222), 0.031, 3))
    for a, b, r, i in lay: wood(K, a, b, r, "#char_ash" if i == 2 else "#char", "#char_ash", seed * 7 + i, n=9)
    for i in range(16): t, r = g.uniform(0, TAU), 0.25 * g.random() ** 0.6; e = g.uniform(0.010, 0.024); K.box((e * 1.5, e, e * 0.8), (0, 0, 0), "#char", e * 0.22, M=move((r * math.cos(t), r * math.sin(t), float(h(r / Rb, t)) + e * 0.22), rz=g.uniform(0, 360), ry=g.uniform(-25, 25), rx=g.uniform(-25, 25)), seed=i)
    ctx.hs(K.done(ctx, "yard_fire_pit_coals", root), {"part": "coals"}); ctx.fx("fire", {"part": "fire", "r": 0.25}, (0, 0, BED + 0.015), root)
    for i in range(12): t = (i + 0.5) / 12 * TAU; S.col(ctx, root, (0.020, 0.215, 0.115), (0.383 * math.cos(t), 0.383 * math.sin(t), 0.288), (0, -10, math.degrees(t))); S.col(ctx, root, (0.115, 0.190, 0.020), (0.300 * math.cos(t), 0.300 * math.sin(t), 0.180), (0, -38, math.degrees(t)))
    S.col(ctx, root, (0.44, 0.44, 0.060), (0, 0, BED - 0.042)); ctx.hs(root, {"behavior": "fire_pit", "name": "fire pit", "bed": BED, "rim": RIM}); return root

def screen(ctx, seed=0):
    """Dome of black wire, 30 inches, dented where it was put down on a stone; a ring on top."""
    root = ctx.root("yard_spark_screen"); M = Y(); R, H = 0.395, 0.185; f = lambda r: H * (1 - (r / R) ** 2.2); w = "#soot"
    dent = lambda x, y, z: z - 0.022 * math.exp(-(((x - 0.20) / 0.09) ** 2 + ((y + 0.16) / 0.09) ** 2))
    M.tube([(R * math.cos(t), R * math.sin(t), 0.0060) for t in np.arange(48) / 48 * TAU], 0.0060, w, 8, closed=True)
    for i in range(12): t = i / 12 * math.pi; q = np.linspace(-1, 1, 19); M.tube([(R * s * math.cos(t), R * s * math.sin(t), dent(R * s * math.cos(t), R * s * math.sin(t), 0.0065 + f(R * abs(s)))) for s in q], 0.0014 if i % 3 else 0.0026, w, 4, caps=False)
    for r in (0.07, 0.13, 0.18, 0.225, 0.265, 0.300, 0.332, 0.358, 0.380): M.tube([(r * math.cos(t), r * math.sin(t), dent(r * math.cos(t), r * math.sin(t), 0.0080 + f(r))) for t in np.arange(36) / 36 * TAU], 0.0012, w, 4, closed=True)
    z = 0.0065 + H; M.lathe([(0, z - 0.004), (0.022, z - 0.002), (0.024, z + 0.002), (0.012, z + 0.006), (0, z + 0.006)], w, 16); M.tube([(0.028 * math.cos(t), 0, z + 0.030 + 0.028 * math.sin(t)) for t in np.arange(20) / 20 * TAU], 0.0030, w, 6, closed=True)
    M.done(ctx, "yard_spark_screen", root)
    for i in range(6): t = i / 6 * TAU; S.col(ctx, root, (0.020, 0.40, 0.100), (0.340 * math.cos(t), 0.340 * math.sin(t), 0.055), (0, -38, math.degrees(t)))
    S.col(ctx, root, (0.46, 0.46, 0.020), (0, 0, 0.160)); S.col(ctx, root, (0.060, 0.012, 0.060), (0, 0, z + 0.032)); return prop(ctx, root, "spark screen", 1.9, "metal_thin", (0, 0, 0.08))

def log(ctx, seed=0, n=0):
    """16 inch firewood, split: bark on the round side, pale wood on the flat one."""
    root = ctx.root("yard_log"); M = Y(); g = rng("log", seed, n); L, r = ((0.405, 0.058), (0.390, 0.049), (0.410, 0.066), (0.382, 0.043))[n % 4]; wood(M, (-L / 2, 0, r * 0.90), (L / 2, 0, r * 0.90), r, "liv_log", "liv_log_cut", seed * 5 + n + 1, n=11, squash=0.88, split=None if n == 3 else 100, wob=0.05); z = min(p[0][:, 2].min() for p in M.parts); z1 = max(p[0][:, 2].max() for p in M.parts)
    M.done(ctx, "yard_log", root, at=(0, 0, -z)); S.col(ctx, root, (L * 0.98, r * 1.75, (z1 - z) * 0.94), (0, 0, (z1 - z) / 2)); return prop(ctx, root, "firewood", round(620 * L * r * r * 2.6, 2), "wood", (0, 0, (z1 - z) / 2), friction=0.8)

def one_mallow(M, T, done): M.lathe([(0, -0.0145), (0.0105, -0.0145), (0.0132, -0.012), (0.0138, 0), (0.0130, 0.012), (0.0105, 0.0140), (0, 0.0140)], "#mallow_done" if done else "#mallow", 14, M=T)
def stick(ctx, seed=0, mallow=None):          # mallow: None, white, done, fresh (it can be toasted)
    """86 cm, pulled out: wooden handle, two steel tubes, fork with two tines."""
    root = ctx.root("yard_mallow_stick"); M = Y(); z = 0.0115; M.lathe([(0, 0), (0.0095, 0.001), (0.0115, 0.010), (0.0100, 0.050), (0.0112, 0.095), (0.0075, 0.118), (0, 0.119)], "#ashwood", 14, M=frame((-0.430, 0, z), (1, 0, -0.012))); M.rod((-0.315, 0, z - 0.001), (0.060, 0, z - 0.005), 0.0032, "#steel", 8); M.rod((0.060, 0, z - 0.005), (0.335, 0, 0.0032), 0.0023, "#steel", 8)
    for s in (-1, 1): M.pipe([(0.330, 0, 0.0030), (0.345, s * 0.011, 0.0028), (0.430, s * 0.011, 0.0028)], 0.0015, "#steel_hot", 6, 0.01)
    M.rod((-0.434, 0, z), (-0.442, 0, z), 0.0030, "#steel", 6); S.col(ctx, root, (0.120, 0.022, 0.022), (-0.370, 0, z)); S.col(ctx, root, (0.74, 0.007, 0.007), (0.055, 0, 0.0055)); S.col(ctx, root, (0.100, 0.026, 0.005), (0.382, 0, 0.0030))
    T = move((0.405, 0.011, 0.0140), ry=90)
    if mallow == "fresh":          # white over a toasted one that is a little smaller: fire_pit.js takes the white one away when it is done
        for part, k in (("white", 1.0), ("done", 0.965)): K = Y(); one_mallow(K, T @ move(scale=k), part == "done"); ctx.hs(K.done(ctx, "yard_mallow_" + part, root), {"part": "mallow_" + part})
    elif mallow: one_mallow(M, T, mallow == "done")
    if mallow: S.col(ctx, root, (0.027, 0.027, 0.027), (0.405, 0.011, 0.0140))
    M.done(ctx, "yard_mallow_stick", root); return prop(ctx, root, "marshmallow stick", 0.10, "metal_thin", (-0.10, 0, 0.010))
def mallow(ctx, seed=0, done=False):
    root = ctx.root("yard_mallow"); M = Y(); one_mallow(M, move((0, 0, 0.0145)), done); M.done(ctx, "yard_mallow", root); return prop(ctx, root, "marshmallow", 0.007, "food_soft", collider="cylinder")
def poker(ctx, seed=0):
    root = ctx.root("yard_poker"); M = Y(); z = 0.0065; M.pipe([(-0.300, 0, z), (0.390, 0, 0.0052)], 0.0050, "yard_rust", 8); M.pipe([(0.385, 0, 0.0052), (0.420, 0.004, 0.0050), (0.428, 0.050, 0.0050), (0.395, 0.066, 0.0050)], 0.0046, "yard_rust", 8, 0.02); M.pipe([(-0.300, 0, z), (-0.330, 0.020, z), (-0.392, 0.020, z), (-0.392, -0.020, z), (-0.330, -0.020, z), (-0.300, 0, z)], 0.0045, "yard_rust", 8, 0.02); M.done(ctx, "yard_poker", root); S.col(ctx, root, (0.70, 0.010, 0.010), (0.045, 0, 0.0055)); S.col(ctx, root, (0.095, 0.048, 0.009), (-0.350, 0, z)); S.col(ctx, root, (0.050, 0.060, 0.009), (0.410, 0.036, 0.005)); return prop(ctx, root, "poker", 0.62, "metal", (0, 0, 0.006))

build = assembler({"pit": pit, "screen": screen, "log": log, "stick": stick, "mallow": mallow, "poker": poker})
