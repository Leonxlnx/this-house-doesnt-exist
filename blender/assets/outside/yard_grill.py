"""Gas grill with three burners, 52 inches wide, 36 high at the grate: enamelled firebox, lid with thermometer, two iron grates that can be taken out, side shelves, cart with two doors, LP cylinder behind them.
kind: grill, grate (one of the two cooking grates, a prop: the layout lays them at GRATES). Origin: ground, middle of the cart, front -Y.
Behaviour `grill` (app/src/behaviors/grill.js). Parts: knob_l, knob_c, knob_r (rotary, off at 0, gas from 24 degrees, high 90, low 270), igniter (press), lid (hinge, 0 shut to LID_MAX open), needle (thermometer), valve (rotary on the cylinder),
burner_l/c/r (Empties at the middle of a burner, {"ring", "half": half length}), hot (Empty in the middle of the firebox, {"box": inner size})."""
from yard_kit import *
META = {"id": "yard_grill", "size": [1.32, 0.62, 1.16], "room": "ext_yard"}
GZ = 0.930                       # top of the grates
GRATES = ((-0.1435, 0.0, GZ - 0.0125), (0.1435, 0.0, GZ - 0.0125))          # origins of the two grates (their underside), in the frame of the grill
HINGE, LID_MAX = (0, 0.236, 0.950), 96
SHELF = 0.905                    # top of the side shelves
BURN = {"l": -0.180, "c": 0.0, "r": 0.180}

def grate(ctx, seed=0):
    """11.1 x 17.3 inches, porcelain on iron, 4.6 kg the pair. Origin: middle of its underside. Fat has burnt to it, more in the middle."""
    root = ctx.root("yard_grate"); M = Y(); W, D, h = 0.281, 0.440, 0.0125; m = "cast_iron"
    for i in range(12): x = -W / 2 + 0.006 + i * (W - 0.012) / 11; M.box((0.0085 if 0 < i < 11 else 0.012, D - 0.016, h), (x, 0, h / 2), m, 0.0022, seed=i)
    for y in (-D / 2 + 0.006, -0.10, 0.10, D / 2 - 0.006): M.box((W - 0.004, 0.0105, h - 0.003), (0, y, (h - 0.003) / 2), m, 0.002, seed=20)
    M.done(ctx, "yard_grate", root); S.col(ctx, root, (W, D, h), (0, 0, h / 2)); return prop(ctx, root, "cooking grate", 2.3, "metal", (0, 0, h / 2))

def lid_shape(e, n=16):
    """Side view of the lid (y, z) seen from the hinge, shut, from the back edge over the top to the front edge; e = distance inwards."""
    P = S.catmull(np.array([(-0.004, -0.004), (-0.006, 0.060), (-0.060, 0.142), (-0.170, 0.178), (-0.300, 0.160), (-0.420, 0.082), (-0.462, 0.010), (-0.468, -0.014)]), 4); d = unit(np.gradient(P, axis=0)); return P + np.stack([-d[:, 1], d[:, 0]], 1) * e

def grill(ctx, seed=0, lid=88, doors=(0, 0)):
    root = ctx.root("yard_grill"); M = Y(); st, bl, en = "stainless_brushed", "#black", "#enamel"; C = lambda *a, **k: S.col(ctx, root, *a, **k)
    # ---- cart: four posts, side walls, back, floor; two wheels on the right, two feet on the left
    for sx in (-1, 1):
        for sy in (-1, 1): M.box((0.036, 0.036, 0.72), (sx * 0.292, sy * 0.232, 0.455), bl, 0.004, seed=sx + 3 * sy)
        M.box((0.004, 0.430, 0.62), (sx * 0.302, 0, 0.480), bl, 0.001, seed=7 + sx)
    M.box((0.550, 0.004, 0.44), (0, 0.246, 0.560), bl, 0.001, seed=3); M.box((0.560, 0.470, 0.016), (0, 0, 0.118), bl, 0.003, seed=4); M.box((0.550, 0.020, 0.036), (0, 0.232, 0.150), bl, 0.003, seed=5); M.box((0.548, 0.016, 0.030), (0, -0.236, 0.791), bl, 0.003, seed=6)
    for sy in (-1, 1): M.lathe([(0, 0), (0.019, 0), (0.022, 0.004), (0.022, 0.018), (0.010, 0.024), (0.010, 0.100)], bl, 14, M=move((-0.292, sy * 0.232, 0)))
    for sy in (-1, 1):
        W = move((0.330, sy * 0.232, 0.0865), ry=90); M.lathe([(0.055, -0.0175), (0.078, -0.0180), (0.0865, -0.012), (0.0865, 0.012), (0.078, 0.0180), (0.055, 0.0175)], "rubber_black", 28, M=W, sharp=40); M.lathe([(0, 0.0205), (0.016, 0.020), (0.020, 0.010), (0.052, 0.008), (0.056, 0.0172)][::-1], "#grey", 24, M=W, sharp=35); M.lathe([(0.0, -0.016), (0.020, -0.016), (0.052, -0.010), (0.056, -0.0172)], "#grey", 24, M=W, sharp=35); M.rod((0.290, sy * 0.232, 0.0865), (0.332, sy * 0.232, 0.0865), 0.0065, "#steel", 8); M.box((0.014, 0.034, 0.050), (0.292, sy * 0.232, 0.092), bl, 0.003)
    # ---- firebox: enamelled trough, open above; ledges carry the grates. Its floor runs down to a hole for the fat, a cup hangs below
    x0, y0, z0, z1 = 0.297, 0.232, 0.790, 0.948; sec = lambda x, y, z, r=0.020: np.column_stack([S.rounded(2 * x, 2 * y, r, 3), np.full(16, z)])
    M.loft(np.array([sec(0.10, 0.08, 0.768), sec(0.270, 0.206, z0 + 0.012), sec(x0 - 0.002, y0 - 0.002, z0 + 0.055), sec(x0, y0, z1 - 0.006), sec(x0 + 0.004, y0 + 0.003, z1), sec(x0 - 0.007, y0 - 0.007, z1), sec(x0 - 0.008, y0 - 0.008, z0 + 0.055), sec(0.262, 0.198, z0 + 0.018), sec(0.050, 0.045, 0.776)]), "#soot", closed=True, sharp=50); M.loft(np.array([sec(x0 - 0.0010, y0 - 0.0010, z0 + 0.050), sec(x0 + 0.0008, y0 + 0.0008, z0 + 0.056), sec(x0 + 0.0010, y0 + 0.0010, z1 - 0.007)]), en, closed=True, sharp=60)
    for s in (-1, 1): M.box((2 * x0 - 0.018, 0.014, 0.008), (0, s * 0.2165, GZ - 0.0169), "#soot", 0.0015, seed=30 + s)
    M.lathe([(0.0, 0.0), (0.036, 0.0), (0.042, 0.052), (0.044, 0.053), (0.0445, 0.050), (0.038, -0.002), (0, -0.002)][::-1], "#alu", 24, M=move((0, 0, 0.700))); M.tube([(-0.044, 0, 0.750), (-0.046, 0, 0.768), (0.046, 0, 0.768), (0.044, 0, 0.750)], 0.0016, "#steel", 6)
    for k, x in BURN.items():
        M.rod((x, -0.205, 0.846), (x, 0.195, 0.846), 0.0125, "#steel_hot", 12); M.box((0.030, 0.020, 0.030), (x, 0.205, 0.842), "#steel_hot", 0.002)          # burner, holes left and right
        M.loft(np.array([[(x - 0.043, y, 0.8720), (x - 0.041, y, 0.8755), (x, y, 0.9005), (x + 0.041, y, 0.8755), (x + 0.043, y, 0.8720), (x, y, 0.8975)] for y in (-0.206, 0.206)]), "#soot", closed=True, caps=True, sharp=25)          # tent over the burner
        ctx.fx(f"burner_{k}", {"part": f"burner_{k}", "ring": 0.0145, "half": 0.150}, (x, -0.005, 0.8590), root)
    ctx.fx("hot", {"part": "hot", "box": [0.56, 0.42, 0.24]}, (0, 0, GZ), root)
    # ---- control panel, three knobs, igniter, badge
    T = move((0, -0.252, 0.790), rx=8); M.box((0.600, 0.022, 0.126), (0, 0, 0), st, 0.004, M=T, seed=9); F = lambda x, z, y=-0.0118: (T @ np.array([x, y, z, 1]))[:3]
    M.card("#badge!", 0.105, 0.026, T @ move((-0.232, -0.01125, 0.030), rx=90)) 
    for k, x in zip("lcr", (-0.130, 0.015, 0.160)):
        M.card("#knobring!", 0.066, 0.066, T @ move((x, -0.01128, -0.008), rx=90)); kn = S.hl.empty(f"yard_grill_knob_{k}", tuple(F(x, -0.008, -0.0115)), root, (8, 0, 0)); K = Y(); K.lathe([(0.0, 0.0), (0.0215, 0.0), (0.0225, 0.003), (0.0215, 0.008), (0.0200, 0.026), (0.0175, 0.029), (0, 0.029)], bl, 28, M=move(rx=90), sharp=40); K.box((0.0085, 0.012, 0.038), (0, -0.0310, 0), bl, 0.003, round_=True); K.box((0.0022, 0.0010, 0.013), (0, -0.0374, 0.0115), "#white", 0.0); K.done(ctx, f"yard_grill_knob_{k}_m", kn)
        ctx.hs(kn, {"joint": "rotary", "axis": "y", "min": 0, "max": 270, "name": {"l": "left", "c": "middle", "r": "right"}[k] + " burner", "feel": "knob", "detents": [0, 90, 180, 270], "part": f"knob_{k}"}); S.col(ctx, kn, (0.044, 0.040, 0.044), (0, -0.019, 0))
    ig = S.hl.empty("yard_grill_igniter", tuple(F(0.245, -0.008, -0.0115)), root, (8, 0, 0)); K = Y(); K.lathe([(0, 0), (0.0125, 0), (0.0125, 0.009), (0.0105, 0.0115), (0, 0.0120)], "#red", 20, M=move(rx=90)); K.done(ctx, "yard_grill_igniter_m", ig); M.lathe([(0.0128, 0), (0.0180, 0), (0.0180, 0.004), (0.0128, 0.005)], bl, 20, M=T @ move((0.245, -0.0112, -0.008), rx=90)); ctx.hs(ig, {"joint": "press", "axis": "y", "depth": 0.005, "name": "igniter", "feel": "button", "part": "igniter"}); S.col(ctx, ig, (0.026, 0.013, 0.026), (0, -0.006, 0))
    # ---- side shelves, a rail with hooks, towel bar
    for s in (-1, 1): M.box((0.330, 0.420, 0.022), (s * 0.478, -0.010, SHELF - 0.011), st, 0.005, seed=40 + s); M.box((0.320, 0.010, 0.030), (s * 0.478, -0.216, SHELF - 0.030), bl, 0.002, seed=44 + s); M.beam((s * 0.312, 0.150, SHELF - 0.150), (s * 0.560, 0.150, SHELF - 0.028), 0.018, 0.010, bl); M.beam((s * 0.312, -0.150, SHELF - 0.150), (s * 0.560, -0.150, SHELF - 0.028), 0.018, 0.010, bl); C((0.330, 0.420, 0.022), (s * 0.478, -0.010, SHELF - 0.011))
    for x in (0.380, 0.460, 0.540, 0.600): M.pipe([(x, -0.219, SHELF - 0.024), (x, -0.226, SHELF - 0.052), (x, -0.244, SHELF - 0.056), (x, -0.247, SHELF - 0.040)], 0.0022, "#steel", 6, 0.008)
    # ---- cylinder: 20 lb, 31 cm wide, 46 high, collar with two hand holes, valve with a hand wheel, black hose up to the burners
    tx, ty, tz = -0.030, 0.030, 0.126; R = 0.152; M.lathe([(0.100, 0), (0.104, 0.002), (0.104, 0.026), (0.098, 0.028)], "#tank", 32, M=move((tx, ty, tz))); M.lathe([(0, 0.018), (0.080, 0.020), (0.128, 0.038), (0.147, 0.066), (R, 0.100), (R, 0.176), (R + 0.0016, 0.179), (R + 0.0016, 0.191), (R, 0.194), (R, 0.262), (0.146, 0.300), (0.122, 0.330), (0.070, 0.350), (0.034, 0.355), (0, 0.356)], "#tank", 40, M=move((tx, ty, tz)), sharp=40)
    for a0, a1 in ((-60, 60), (110, 250)): a = np.radians(np.linspace(a0, a1, 14)); q = [[(tx + r * math.cos(t), ty + r * math.sin(t), tz + z) for r, z in ((0.098, 0.340), (0.100, 0.452), (0.103, 0.455), (0.104, 0.452), (0.102, 0.338))] for t in a]; M.loft(np.array(q), "#tank", closed=True, caps=True, sharp=40)
    u = np.linspace(-0.55, 0.55, 9); lb = np.array([[((R + 0.0008) * math.sin(t) + tx, ty - (R + 0.0008) * math.cos(t), tz + z) for z in (0.198, 0.258)] for t in u]); uu, vv = np.meshgrid((u + 0.55) / 1.1, [0.0, 1.0], indexing="ij"); M.skin(lb, "#tanklabel!", uu, vv)
    M.lathe([(0, 0.350), (0.016, 0.352), (0.016, 0.372), (0.011, 0.376), (0.011, 0.408), (0, 0.410)], "#brass", 16, M=move((tx, ty, tz))); M.rod((tx, ty, tz + 0.385), (tx, ty - 0.046, tz + 0.385), 0.010, "#brass", 12); M.lathe([(0, 0), (0.021, 0.001), (0.024, 0.006), (0.024, 0.030), (0.020, 0.034), (0, 0.034)], bl, 20, M=move((tx, ty - 0.040, tz + 0.385), rx=90), wobble=lambda t: 1 + 0.03 * np.cos(10 * t)); M.pipe([(tx, ty - 0.073, tz + 0.385), (tx, ty - 0.105, tz + 0.385), (tx + 0.060, ty - 0.130, tz + 0.300), (tx + 0.200, ty - 0.080, tz + 0.330), (0.215, -0.120, 0.640), (0.200, -0.215, 0.755)], 0.0068, "rubber_black", 10, 0.07, k=6)
    va = S.hl.empty("yard_grill_valve", (tx, ty, tz + 0.408), root); K = Y(); K.lathe([(0, 0), (0.024, 0), (0.0265, 0.004), (0.0265, 0.013), (0.022, 0.017), (0, 0.017)], "#red", 24, wobble=lambda t: 1 + 0.045 * np.cos(8 * t)); K.done(ctx, "yard_grill_valve_m", va); ctx.hs(va, {"joint": "rotary", "axis": "z", "min": 0, "max": 540, "rest": 540, "name": "gas valve", "feel": "knob", "friction": 0.25, "part": "valve"}); S.col(ctx, va, (0.052, 0.052, 0.018), (0, 0, 0.0085))
    M.done(ctx, "yard_grill_body", root)
    # ---- doors of the cart
    for i, s in enumerate((-1, 1)):
        D = Y(); w = 0.2745; D.box((w, 0.018, 0.588), (-s * w / 2, 0, 0), st, 0.004, seed=50 + s); D.box((w - 0.012, 0.004, 0.560), (-s * w / 2, 0.0105, 0), bl, 0.001); hx = -s * (w - 0.026); D.rod((hx, -0.034, -0.02), (hx, -0.034, 0.19), 0.0060, "#steel", 10); [D.rod((hx, -0.008, z), (hx, -0.034, z), 0.0050, "#steel", 8) for z in (0.0, 0.17)]
        if s > 0: D.card("#warn!", 0.070, 0.048, move((-0.150, -0.00935, 0.225), rx=90))
        d = D.done(ctx, f"yard_grill_door_{i}", root, at=(s * 0.2760, -0.2470, 0.4320), rot=(0, 0, s * doors[i])); ctx.hs(d, {"joint": "hinge", "axis": "z" if s > 0 else "-z", "min": 0, "max": 110, "rest": doors[i], "name": "grill door", "feel": "cabinet_soft", "mass": 2.0, "part": f"door_{i}"}); S.col(ctx, d, (w, 0.020, 0.588), (-s * w / 2, 0, 0)); S.col(ctx, d, (0.014, 0.034, 0.215), (hx, -0.024, 0.085))
    # ---- lid: two skins, cheeks at both ends, handle, thermometer. Modelled shut, turned by `lid`
    L = Y(); hw = 0.306; A, B = lid_shape(0.0), lid_shape(0.0065); k = len(A)
    for Pp, x, fl, mt in ((A, hw, True, en), (B, hw - 0.0065, False, "#lidin")): L.loft(np.array([[(sx * x, y, z) for sx in np.linspace(-1, 1, 5)] for y, z in Pp]), mt, flip=fl, sharp=60)
    for i in (0, k - 1): q = np.array([[(sx * hw, *A[i]) for sx in np.linspace(-1, 1, 5)], [(sx * (hw - 0.0065), *B[i]) for sx in np.linspace(-1, 1, 5)]]); L.loft(q, en, flip=i != 0, sharp=60)
    for s in (-1, 1):                    # cheeks: polygon of the side view, 6.5 mm thick, a round bead on the edge
        for x, Pp, up, mt in ((s * hw, A, s > 0, en), (s * (hw - 0.0065), B, s < 0, "#lidin")): T3 = S.ears(Pp); V = np.column_stack([np.full(k, x), Pp]); U = Pp; L.add(V, T3 if up else T3[:, ::-1], U[T3 if up else T3[:, ::-1]], mt)
        q = np.array([[(s * hw, *A[0]), (s * (hw - 0.0065), *B[0])], [(s * hw, *A[-1]), (s * (hw - 0.0065), *B[-1])]]); L.loft(q, en, flip=s > 0)
    for sx in (-1, 1): L.pipe([(sx * 0.225, -0.446, 0.046), (sx * 0.225, -0.486, 0.062)], 0.0085, bl, 10); L.lathe([(0.0085, 0), (0.0135, 0.002), (0.0135, 0.008), (0.0085, 0.010)], bl, 14, M=frame((sx * 0.225, -0.4455, 0.0455), (0, -0.92, 0.38)))
    L.rod((-0.262, -0.488, 0.063), (0.262, -0.488, 0.063), 0.0125, st, 18); [L.lathe([(0.0125, 0), (0.0145, 0.002), (0.0145, 0.010), (0, 0.013)], bl, 18, M=move((sx * 0.262, -0.488, 0.063), ry=90 * sx)) for sx in (-1, 1)]
    Q = lid_shape(-0.0016); i = int(np.argmin(np.abs(Q[:, 0] + 0.362))); d = unit(Q[i + 1] - Q[i - 1]); nrm = np.array([0, d[1], -d[0]]); nrm = nrm if nrm[1] < 0 else -nrm; DT = frame((0, *Q[i]), nrm); DT = DT if DT[2, 1] > 0 else DT @ move(rz=180)          # thermometer on the slope of the front, its top points up
    L.lathe([(0.0310, -0.004), (0.0360, 0.000), (0.0360, 0.010), (0.0330, 0.012), (0.0310, 0.0100)], "#steel", 32, M=DT, sharp=40); L.card("#dial!", 0.0625, 0.0625, DT @ move((0, 0, 0.0052)))
    for sx in (-1, 1): L.box((0.030, 0.030, 0.034), (sx * 0.265, 0.006, 0.006), bl, 0.004)
    ld = L.done(ctx, "yard_grill_lid", root, at=HINGE, rot=(-lid, 0, 0)); ctx.hs(ld, {"joint": "hinge", "axis": "-x", "min": 0, "max": LID_MAX, "rest": lid, "name": "grill lid", "feel": "lid", "mass": 6.5, "friction": 1.4, "damping": 1.2, "part": "lid"})
    nd = S.hl.empty("yard_grill_needle", tuple((DT @ np.array([0, 0, 0.0070, 1]))[:3]), ld, euler(DT @ move(rz=135))); N = Y(); N.hexa([(-0.0011, -0.006, 0), (0.0011, -0.006, 0), (0.0004, 0.0235, 0), (-0.0004, 0.0235, 0)], [(-0.0011, -0.006, 0.0006), (0.0011, -0.006, 0.0006), (0.0004, 0.0235, 0.0006), (-0.0004, 0.0235, 0.0006)], "#red"); N.lathe([(0.0032, 0), (0.0028, 0.0014), (0, 0.0016)], "#steel", 12); ctx.hs(N.done(ctx, "yard_grill_needle_m", nd), {"part": "needle"})          # turned back by 135 degrees: cold. The behaviour turns it about its local up
    ctx.fx("lid_seat", {"part": "lid_seat"}, (0, -0.24, 0.09), ld)
    for y, z, h, r in ((-0.175, 0.176, 0.30, 0), (-0.045, 0.110, 0.15, -55), (-0.390, 0.105, 0.17, 42)): S.col(ctx, ld, (2 * hw, h if r == 0 else h, 0.012), (0, y, z - 0.008), (r, 0, 0))
    for sx in (-1, 1): S.col(ctx, ld, (0.012, 0.400, 0.110), (sx * (hw - 0.004), -0.225, 0.062))
    S.col(ctx, ld, (0.520, 0.028, 0.028), (0, -0.488, 0.063)); S.col(ctx, ld, (0.60, 0.012, 0.060), (0, -0.002, 0.026)); S.col(ctx, ld, (0.60, 0.012, 0.060), (0, -0.458, 0.020))
    # ---- what is hard
    for sx in (-1, 1): C((0.040, 0.500, 0.720), (sx * 0.296, 0, 0.455)); C((0.012, 0.464, 0.150), (sx * 0.2925, 0, 0.873))
    C((0.560, 0.010, 0.640), (0, 0.246, 0.470)); C((0.560, 0.470, 0.016), (0, 0, 0.118)); C((0.600, 0.026, 0.126), (0, -0.252, 0.790), (8, 0, 0)); C((0.585, 0.014, 0.150), (0, 0.2275, 0.873)); C((0.585, 0.014, 0.090), (0, -0.2275, 0.902)); C((0.540, 0.420, 0.020), (0, 0, 0.798))
    for s in (-1, 1): C((0.575, 0.020, 0.010), (0, s * 0.2140, GZ - 0.0176))
    C((0.310, 0.310, 0.470), (tx, ty, 0.355)); C((0.030, 0.500, 0.170), (0.330, 0, 0.086)); ctx.hs(root, {"behavior": "grill", "name": "gas grill"}); return root

build = assembler({"grill": grill, "grate": grate})
