"""Swing set of dark green steel tube (site_box_green, the paint is in the garden anyway; chain sleeves and rings black: STYLE.md, garden 8), 8 ft wide, 7 ft high: two belt swings and a trapeze with rings. Behaviour `swing` on every one of them (hinge with gravity, sit down, pump with the keys).
Origin: ground, middle; the beam runs along X, one swings along Y and looks to -Y. BEAM = height of the pivots, SEATS = x of the swings. The layout puts bare soil (yard_marks) under the seats. LEGS = where the feet stand."""
from yard_kit import *
META = {"id": "yard_swings", "size": [2.62, 1.80, 2.16], "room": "ext_yard"}
BEAM, SEATS, TRAP, HALF = 2.060, (-0.700, 0.080), 0.830, 1.235
LEGS = [(s * 1.285, t * 0.880) for s in (-1, 1) for t in (-1, 1)]
LOW = 1.630                       # pivot to the lowest point of the belt: the seat hangs 43 cm over the grass

def build(ctx, seed=0):
    root = ctx.root("yard_swings"); M = Y(); g = rng("swings", seed); f = "site_box_green"; zb = BEAM + 0.055
    M.rod((-HALF - 0.05, 0, zb), (HALF + 0.05, 0, zb), 0.0300, f, 18); C = lambda *a, **k: S.col(ctx, root, *a, **k); C((2 * HALF + 0.1, 0.056, 0.056), (0, 0, zb), mat="metal")
    for s in (-1, 1):
        for t in (-1, 1): a = (s * 1.205, t * 0.030, zb - 0.010); b = (s * 1.285, t * 0.880, -0.050); M.pipe([a, b], 0.0240, f, 14); rail_col(ctx, root, a, (s * 1.283, t * 0.865, 0.0), 0.046, mat="metal"); M.lathe([(0.0245, 0), (0.030, 0.003), (0.030, 0.010), (0.0245, 0.014)], "#soilrust", 16, M=move((s * 1.2815, t * 0.846, 0.028), rx=0))
        M.box((0.012, 0.120, 0.150), (s * 1.224, 0, zb - 0.050), f, 0.004); M.rod((s * 1.248, -0.488, 0.900), (s * 1.248, 0.488, 0.900), 0.0170, f, 12); C((0.034, 0.98, 0.034), (s * 1.248, 0, 0.900), mat="metal"); [M.lathe([(0.0172, 0), (0.021, 0.002), (0.021, 0.014), (0.0172, 0.016)], "#black", 12, M=move((s * 1.248, t * 0.474, 0.900), rx=-90 * t)) for t in (-1, 1)]
        for t in (-1, 1): M.lathe([(0.0305, 0), (0.0315, 0.003), (0.0315, 0.02), (0.0, 0.026)], "#black", 16, M=move((s * (HALF + 0.045), 0, zb), ry=90 * s)) if t > 0 else None; M.screw((s * 1.231, t * 0.035, zb - 0.070), (s, 0, 0), 0.009, "#steel")
    hook = lambda x: M.pipe([(x, -0.031, zb + 0.002), (x, -0.030, zb - 0.030), (x, 0.0, zb - 0.052), (x, 0.030, zb - 0.030), (x, 0.031, zb + 0.002)], 0.0050, "#steel", 8, 0.025)
    for x in SEATS:
        for s in (-1, 1): hook(x + s * 0.235)
    for s in (-1, 1): hook(TRAP + s * 0.215)
    M.done(ctx, "yard_swings_frame", root)
    H = {"joint": "hinge", "axis": "x", "min": -58, "max": 58, "feel": "generic", "gravity": True, "friction": 0.10, "damping": 0.16, "stop": 0.1, "latch": False, "soft": False, "behavior": "swing"}
    for k, x in enumerate(SEATS):          # chains, their lower half in a plastic sleeve, a belt of rubber
        K = Y(); col = "#black"; hw = 0.235
        for s in (-1, 1):
            q = s * (hw - 0.022); zl = -LOW + 0.115; K.chain((s * hw, 0, -0.004), (s * (hw - 0.012), 0, -0.860)); K.rod((s * (hw - 0.012), 0, -0.850), (q, 0, zl + 0.030), 0.0125, col, 10); K.lathe([(0.0125, -0.006), (0.0150, -0.004), (0.0150, 0.004), (0.0125, 0.006)], col, 10, M=move((s * (hw - 0.012), 0, -0.854))); K.chain((q, 0, zl + 0.034), (q, 0, zl - 0.004), pitch=0.022)
            K.pipe([(q, -0.028, zl - 0.026), (q, 0.0, zl + 0.004), (q, 0.028, zl - 0.026), (q, -0.028, zl - 0.026)], 0.0038, "#steel", 6, 0.008)
        u = np.linspace(-1, 1, 15); w = 0.069 + 0.006 * u ** 2; zz = -LOW + 0.092 * np.abs(u) ** 2.2; xx = u * (hw - 0.022); th = 0.0055; P = np.array([[(a, e * b, z + th * (d - 1) + 0.006 * e * e) for e, d in ((-1, 0), (-0.55, 0), (0, 0), (0.55, 0), (1, 0), (1, 1), (0.55, 1), (0, 1), (-0.55, 1), (-1, 1))] for a, b, z in zip(xx, w, zz)]); K.loft(P, "rubber_black", closed=True, caps=True, sharp=50); K.mark("feet", 0.24, 0.11, (0.02, 0, -LOW), 6, 0.0035, nx=6, ny=1, zf=lambda X, Y_: -LOW + 0.092 * np.abs(X / (hw - 0.022)) ** 2.2 + 0.006 * (Y_ / 0.07) ** 2)
        n = K.done(ctx, f"yard_swing_{k}", root, at=(x, 0, BEAM)); ctx.hs(n, {**H, "mass": 2.6, "name": "swing"}); S.col(ctx, n, (0.300, 0.140, 0.014), (0, 0, -LOW + 0.004), mat="rubber"); ctx.fx(f"swing_seat_{k}", {"seat": True, "eye": 0.72, "name": "swing"}, (0, 0.010, -LOW + 0.012), n)
        for s in (-1, 1): S.col(ctx, n, (0.100, 0.140, 0.014), (s * 0.182, 0, -LOW + 0.052), (0, -s * 40, 0), mat="rubber"); S.col(ctx, n, (0.020, 0.020, 1.40), (s * (hw - 0.010), 0, -0.78), mat="metal")
    # trapeze: wooden bar on chains with two rings hanging lower beside it
    K = Y(); hw = 0.215; zt = -0.640
    for s in (-1, 1): K.chain((s * hw, 0, -0.004), (s * hw, 0, zt + 0.018)); K.pipe([(s * hw, -0.018, zt - 0.002), (s * hw, 0, zt + 0.022), (s * hw, 0.018, zt - 0.002)], 0.0035, "#steel", 6, 0.008); K.chain((s * (hw - 0.030), 0, zt - 0.014), (s * (hw - 0.030), 0, zt - 0.180), pitch=0.028); K.tube([(s * (hw - 0.030) , 0.072 * math.sin(t), zt - 0.248 + 0.072 * math.cos(t)) for t in np.arange(24) / 24 * TAU], 0.0085, "#black", 8, closed=True)
    K.rod((-hw - 0.035, 0, zt), (hw + 0.035, 0, zt), 0.0155, "#ashwood", 14); n = K.done(ctx, "yard_trapeze", root, at=(TRAP, 0, BEAM)); ctx.hs(n, {**H, "mass": 1.6, "name": "trapeze"}); S.col(ctx, n, (0.500, 0.030, 0.030), (0, 0, zt), mat="wood"); [S.col(ctx, n, (0.018, 0.160, 0.160), (s * (hw - 0.030), 0, zt - 0.248), mat="plastic") for s in (-1, 1)]
    return root
