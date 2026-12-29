"""Rebounder: small round trampoline of 40 inches, 9 inches high, bought for the exercise in January; the children have carried it out. Behaviour `trampoline` (things bounce on it, the cords creak), the mat gives under feet (behaviour `seat`).
Origin: ground, middle. For the body of the player it is as soft as a bed (deep 0.26 m); the mat itself is drawn as a cone."""
from yard_kit import *
META = {"id": "yard_rebounder", "size": [1.03, 1.03, 0.25], "room": "ext_yard", "prop": True}
R, RM, H = 0.500, 0.372, 0.226

def build(ctx, seed=0):
    root = ctx.root("yard_rebounder"); M = Y(); g = rng("rebounder", seed); t = np.arange(48) / 48 * TAU; M.tube(np.stack([R * np.cos(t), R * np.sin(t), 0 * t + H - 0.012], 1), 0.0125, "#grey", 10, closed=True)
    for i in range(6): a = (i + 0.5) / 6 * TAU; c, s = math.cos(a), math.sin(a); M.rod((R * c, R * s, H - 0.012), (0.478 * c, 0.478 * s, 0.018), 0.0115, "#grey", 10); M.lathe([(0, 0), (0.017, 0), (0.0185, 0.004), (0.0165, 0.034), (0.0118, 0.036)], "#black", 12, M=move((0.4775 * c, 0.4775 * s, 0))); S.col(ctx, root, (0.026, 0.026, H - 0.03), (0.488 * c, 0.488 * s, (H - 0.03) / 2), mat="metal")
    for i in range(36):                  # elastic cords in V, one is missing since June
        if i == 23: continue
        a = i / 36 * TAU; b0, b1 = a - 0.030, a + 0.030; m = lambda q, r, z: (r * math.cos(q), r * math.sin(q), z); M.tube([m(a, RM - 0.004, H - 0.002), m((a + b0) / 2, (R + RM) / 2, H - 0.005), m(b0, R - 0.013, H - 0.006)], 0.0024, "#black", 4, caps=False); M.tube([m(a, RM - 0.004, H - 0.002), m((a + b1) / 2, (R + RM) / 2, H - 0.005), m(b1, R - 0.013, H - 0.006)], 0.0024, "#black", 4, caps=False)
    # skirt over the cords: sewn cloth with a hem, it has slipped and shows the cords on one side
    n = 60; T = np.arange(n) / n * TAU; w = 0.0035 * np.sin(18 * T) + 0.002 * np.sin(7 * T + 1); off = np.array([0.016, -0.010]); ring = lambda r, z, k=0.0: np.stack([r * np.cos(T) + off[0], r * np.sin(T) + off[1], z + k * w], 1); M.loft(np.array([ring(R + 0.0165, H - 0.052, 1.0), ring(R + 0.0185, H - 0.020, 0.6), ring(R + 0.0120, H + 0.0035), ring(R - 0.020, H + 0.0080, 0.5), ring(0.440, H + 0.0060, 1.0), ring(0.392, H + 0.0050, 1.0)]), "$strap", closed=True, sharp=70); M.loft(np.array([ring(R + 0.0150, H - 0.050, 1.0), ring(R + 0.0170, H - 0.020, 0.6), ring(R + 0.0105, H + 0.0020)]), "$strap", closed=True, flip=True, sharp=70); M.done(ctx, "yard_rebounder_frame", root)
    # mat: rings of 3 cm, so that it can hang down as a cone
    K = Y(); rr = [RM * k for k in (1, 0.92, 0.84, 0.76, 0.68, 0.60, 0.52, 0.44, 0.36, 0.28, 0.20, 0.12, 0.04)]; T = np.arange(40) / 40 * TAU; K.loft(np.array([np.stack([r * np.cos(T), r * np.sin(T), 0 * T], 1) for r in rr]), "$strap", closed=True, sharp=80); K.loft(np.array([np.stack([r * np.cos(T), r * np.sin(T), 0 * T - 0.0012], 1) for r in rr[::4]]), "$strap", closed=True, flip=True, sharp=80); K.card("#trampseal!", 0.20, 0.046, move((0.03, -0.215, 0.0008), rz=-14)); K.mark("feet", 0.26, 0.26, (0.05, 0.06, 0.0), 40, 0.0011)
    mat = K.done(ctx, "yard_rebounder_mat", root, at=(0, 0, H)); ctx.hs(mat, {"behavior": "seat", "soft": "trampoline", "part": "mat", "r": RM})
    for i in range(8): a = (i + 0.5) / 8 * TAU; S.col(ctx, root, (0.115, 0.400, 0.022), (0.455 * math.cos(a), 0.455 * math.sin(a), H - 0.010), (0, 0, math.degrees(a)), mat="metal_thin")
    S.col(ctx, root, (0.60, 0.60, 0.010), (0, 0, H - 0.006), mat="fabric"); prop(ctx, root, "rebounder", 8.4, "metal_thin", (0, 0, 0.17), soft="bed", behavior="trampoline", friction=0.8); return root
