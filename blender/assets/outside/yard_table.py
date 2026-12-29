"""Tables of the patio. kind: dining (72 x 38 inches, 28.75 high, teak slats in a bronze aluminium frame, hole for the umbrella), side (small square teak table between the loungers), stool (plastic step stool the children carried out).
Origin: ground, middle. TOP = height of the top; the umbrella pole (yard_umbrella) goes through the hole in the middle, its colliders leave 9 cm free there."""
from yard_kit import *
META = {"id": "yard_table", "size": [1.83, 0.97, 0.73], "room": "ext_yard", "prop": True}
TOP = {"dining": 0.730, "side": 0.440, "stool": 0.232}
REST = {**TOP, "dining": 0.7276, "stool": 0.2338}          # where things really stand: the slats lie 2 to 4 mm below the frame, the stool has studs

def dining(ctx, seed=0):
    root = ctx.root("yard_table"); M = Y(); L, W, H = 1.83, 0.97, TOP["dining"]; fr = "#bronze"; g = rng("table", seed)
    for s in (-1, 1): M.box((L, 0.050, 0.045), (0, s * (W / 2 - 0.025), H - 0.0225), fr, 0.005, round_=True, seed=s + 2); M.box((0.050, W - 0.100, 0.045), (s * (L / 2 - 0.025), 0, H - 0.0225), fr, 0.004, seed=s + 5); M.box((L - 0.104, 0.030, 0.020), (0, s * 0.220, H - 0.0310), fr, 0.002, seed=s + 8)
    # 19 slats, 85 mm with 6 mm between them, 2 mm below the frame. Each has moved a little; two were oiled this spring and then nobody went on
    for i in range(19):
        x = -0.8199 + i * 0.0911; y = 0.4338 + g.uniform(-0.0010, 0.0003); z = H - 0.0120 + g.uniform(-0.0008, 0.0006); mt = "yard_teak_new" if i in (15, 16) else "yard_teak"
        for a, b in (((-y, -0.048), (0.048, y)) if i == 9 else ((-y, y),)): M.plank((x, a, z), (x + g.uniform(-0.0008, 0.0008), b, z), 0.085, 0.018, mt, bev=0.0035, seed=seed * 40 + i + (30 if a > 0 else 0))
    M.lathe([(0.0265, H - 0.030), (0.0320, H - 0.030), (0.0320, H - 0.004), (0.0560, H - 0.0030), (0.0565, H - 0.0010), (0.0550, H + 0.0012), (0.0290, H + 0.0016), (0.0265, H - 0.0002)], "#black", 32, sharp=40)                                  # plastic sleeve of the umbrella hole
    M.lathe([(0.0265, H - 0.0002), (0.0265, H - 0.030)], "#black", 32)
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * (L / 2 - 0.075), sy * (W / 2 - 0.055); M.box((0.048, 0.048, H - 0.053), (x, y, (H - 0.045 + 0.010) / 2 + 0.0015), fr, 0.006, round_=True, seed=sx + 3 * sy + 11); M.lathe([(0, 0), (0.018, 0), (0.021, 0.003), (0.021, 0.013), (0, 0.013)], "#black", 14, M=move((x, y, 0))); M.plank((x - sx * 0.02, y - sy * 0.024, H - 0.062), (x - sx * 0.19, y - sy * 0.024, H - 0.062), 0.004, 0.028, fr, bev=0.001)
    M.done(ctx, "yard_table_frame", root); t = 0.030; K = REST["dining"] - t / 2; C = lambda *a: S.col(ctx, root, *a)
    for s in (-1, 1): C((L / 2 - 0.045, W, t), (s * (L / 4 + 0.0225), 0, K), (0, 0, 0), "wood"); C((0.09, W / 2 - 0.045, t), (0, s * (W / 4 + 0.0225), K), (0, 0, 0), "wood")
    for sx in (-1, 1):
        for sy in (-1, 1): C((0.048, 0.048, H - 0.03), (sx * (L / 2 - 0.075), sy * (W / 2 - 0.055), (H - 0.03) / 2))
    return prop(ctx, root, "patio table", 34, "wood", (0, 0, 0.60), friction=0.8)

def side(ctx, seed=0):
    """17 x 17 x 17.3 inches, all wood, silver grey, one corner darker where a flower pot leaked."""
    root = ctx.root("yard_side_table"); M = Y(); A, H = 0.440, TOP["side"]; g = rng("side", seed)
    for i in range(5): x = -0.176 + i * 0.088; M.plank((x, -A / 2 + g.uniform(0, 0.002), H - 0.009), (x, A / 2 - g.uniform(0, 0.002), H - 0.009), 0.082, 0.018, "yard_teak", seed=seed * 9 + i)
    for s in (-1, 1): M.plank((-0.185, s * 0.150, H - 0.038), (0.185, s * 0.150, H - 0.038), 0.022, 0.040, "yard_teak", seed=20 + s); M.plank((s * 0.163, -0.139, H - 0.038), (s * 0.163, 0.139, H - 0.038), 0.022, 0.036, "yard_teak", seed=26 + s); M.plank((-0.170, s * 0.163, 0.110), (0.170, s * 0.163, 0.110), 0.020, 0.034, "yard_teak", up=(0, 0, 1), seed=33 + s)
    for sx in (-1, 1):
        for sy in (-1, 1): M.plank((sx * 0.185, sy * 0.172, 0), (sx * 0.185, sy * 0.172, H - 0.018), 0.040, 0.022, "yard_teak", up=(0, 1, 0), bev=0.003, seed=50 + sx + 3 * sy); S.col(ctx, root, (0.040, 0.026, H - 0.018), (sx * 0.185, sy * 0.172, (H - 0.018) / 2))
    M.mark("waterline", 0.085, 0.085, (0.090, -0.085, H), 40, 0.0006); M.done(ctx, "yard_side_table", root); S.col(ctx, root, (A, A, 0.020), (0, 0, H - 0.010)); S.col(ctx, root, (0.37, 0.34, 0.036), (0, 0, H - 0.038)); return prop(ctx, root, "side table", 4.6, "wood", (0, 0, 0.30))

def stool(ctx, seed=0):
    """One-step stool of the bathroom kind, polypropylene, feet marks on it. 0.38 x 0.29 x 0.232."""
    root = ctx.root("yard_stool"); M = Y(); H = TOP["stool"]; ring = lambda w, d, z, r=0.045: np.column_stack([S.rounded(w, d, r, 5), np.full(24, z)])
    M.loft(np.array([ring(0.395, 0.300, 0.0), ring(0.397, 0.302, 0.006), ring(0.345, 0.252, H - 0.030), ring(0.338, 0.245, H - 0.008), ring(0.322, 0.229, H)]), "#blue", closed=True, sharp=50); P = S.rounded(0.322, 0.229, 0.045, 5); T = S.ears(P); M.add(np.column_stack([P, np.full(24, H)]), T, P[T], "#blue"); M.loft(np.array([ring(0.390, 0.295, 0.0), ring(0.340, 0.247, H - 0.030), ring(0.30, 0.21, H - 0.006)]), "#blue", closed=True, flip=True); M.loft(np.array([ring(0.395, 0.300, 0.0), ring(0.390, 0.295, 0.0)]), "#blue", closed=True, flip=True)
    for i in range(4):
        for j in range(3): M.lathe([(0.010, 0), (0.009, 0.0016), (0, 0.0018)], "#blue", 8, M=move((-0.105 + i * 0.07, -0.062 + j * 0.062, H)))
    M.mark("feet", 0.20, 0.17, (0.03, 0.01, H + 0.0019), 12, 0.0004); M.done(ctx, "yard_stool", root)
    S.col(ctx, root, (0.335, 0.243, 0.020), (0, 0, H - 0.010))
    for s in (-1, 1): S.col(ctx, root, (0.012, 0.285, H - 0.02), (s * 0.183, 0, (H - 0.02) / 2), (0, -s * 6.6, 0)); S.col(ctx, root, (0.370, 0.012, H - 0.02), (0, s * 0.136, (H - 0.02) / 2), (s * 6.6, 0, 0))
    return prop(ctx, root, "step stool", 0.75, "plastic", (0, 0, 0.13))

build = assembler({"dining": dining, "side": side, "stool": stool})
