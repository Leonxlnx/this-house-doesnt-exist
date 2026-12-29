"""Full-size crew cab pickup with a 1.75 m bed (invented: Brenner Hauler of a later year, not the one of the family), 5.75 x 2.03 x 1.88 m, wheelbase 3.65. Two bodies: the cab with everything in front of
it (Shell, rear="cab") and the bed, 2.5 cm behind it. Parameters: paint, plate, lod, load ("" | "ladder" | "mulch": what lies in the bed), seed."""
import math, os, sys, hl
_d = os.path.join(hl.ROOT, "blender/assets/cars"); _d in sys.path or sys.path.append(_d)
from types import SimpleNamespace                                         # noqa: E402
from parked_common import *                                               # noqa: E402,F401,F403
from parked_common import PAINTS, wheels, carry, line_, Body, Part, Shell, np, line, panel, rail, loft, box, tube, cyl, ball, cap, sticker, smooth, rounded, prism, GAP      # noqa: E402
import carfit_common as fit                                               # noqa: E402

META = {"id": "pickup", "size": [2.41, 5.78, 1.89], "room": "ext_street"}
HUB, ARCH, AXLES = 0.392, 0.448, (-1.930, 1.720)
SIDE = dict(low=[(0.28, 0.935), (0.40, 0.968), (0.56, 0.986), (0.75, 0.998), (0.92, 1.007), (1.07, 1.012), (1.25, 1.014)], crease=(1.055, 1.010, 0.004), lean=(0.15, 0.12), scoop=(0.009, 0.66, 0.080, 0.010), flare=0.012, arch=ARCH, axles=AXLES, hub=HUB, taper=(-1.00, 0.045, 3.00, 0.0, 0.0), floor=0.325)
CAB = dict(SIDE, hood=[(-2.95, 1.030), (-2.72, 1.125), (-2.40, 1.180), (-1.95, 1.216), (-1.45, 1.242), (-1.15, 1.252)], hood_crown=0.050, dome=0.014, glass=(-1.452, 1.235, 0.70, 0.05, 0.22), roof=[(-0.85, 1.735), (-0.45, 1.820), (0.00, 1.858), (0.40, 1.864), (0.80, 1.852), (1.20, 1.830)], roof_crown=0.055,
    nose=[(0.28, -2.70), (0.42, -2.790), (0.60, -2.822), (0.85, -2.818), (1.02, -2.800), (1.12, -2.765), (1.28, -2.68)], nose_bow=(0.14, 2.6), tail=[(0.30, 0.965), (1.00, 0.965), (1.40, 0.960), (1.70, 0.935), (1.90, 0.912)], tail_bow=(0.045, 2.4), kr=0.16, wf=(0.56, 2.28, 0.52), wr=(0.55, 0.52, 0.40))
BED = dict(SIDE, hood=[(0.90, 1.250), (1.50, 1.253), (2.90, 1.262)], hood_crown=0.015, dome=0.0, glass=(0.0, 0.30, 0.0, 0.0, 0.0), roof=[(0.0, 0.30), (3.0, 0.30)], roof_crown=0.0, nose=[(0.30, 0.990), (1.30, 0.990)], nose_bow=(0.0, 2.0), tail=[(0.40, 2.790), (0.80, 2.800), (1.10, 2.800), (1.28, 2.790)], tail_bow=(0.05, 2.6), kf=0.05, kr=0.10, kt=(0.06, 0.06), wr=(0.62, 2.46, 0.33))
FY, FZ = line_(-2.41, 0.205, -2.820, -0.170), line_(0.375, 1.68, 0.500, 1.870)
LINES = carry(FY, FZ, 1.07, rear="cab", clad=0.0, lc_arc=None, lc=[(0.800, 0.500), (0.800, 1.00), (0.790, 1.22)], lc_top=0.755, win_r=(-0.092, 0.690), win_q=None, roof_end=(0.895, 0.845), seam=0.825, gs=[(45, 1.66)], header=(-0.610, 0.10), wind=(-1.426, 0.20), hood_rear=(-1.475, 0.19))
WINDOW = [(0.0, 1.665), (0.600, 1.655), (0.675, 1.600), (0.690, 1.375), (0.640, 1.325), (0.0, 1.325)]
X_IN, FLOOR, Y0, Y1 = 0.800, 0.800, 1.030, 2.742                          # inside of the bed: half width, floor, front wall, tailgate

def bed(ctx, p, paint, lod):
    b = Body(**BED); S, R, T, A = b.S, b.R, b.T, b.A; st = [(0.10, 0.07), (0.14, 0.10), (0.22, 0.16)][lod]; kw = dict(step=st, lip=(0.0025, 0.0015, 0.001)[lod], flange=(0.014, 0.007, 0.005)[lod], back=lod < 2); mid = R.mid; ln = Shell.ln; me = SimpleNamespace(sag=(0.055, 0.08, 0.12)[lod], b=b, lod=lod); go = lambda ch, q, r=0.0: ln(me, ch, q, r)
    ang = lambda z: float(np.degrees(np.arcsin((z - HUB) / ARCH))); zb = 0.575; ring = S.pos(arc((AXLES[1], HUB), ARCH, ang(zb), 180 - ang(0.500), 14 if lod < 2 else 8)); ph = lambda a, z: (R.cy + R.r * np.radians(a), z)
    y = np.linspace(1.002, 2.640, 12 if lod < 2 else 7); top = A.pos(np.stack([y, A.edge(y, 0.0)], 1)); side = R.pos(R.x(np.array([(0.790, 1.222), (0.790, 1.00), (0.785, zb)]))); front = S.pos(np.array([(1.002, 0.500), (1.002, 0.9), S.inv(top[0])]))
    q = [("g", front), ("g", top), ("g", go(R, [R.inv(top[-1]), ph(40, 1.228), R.inv(side[0])])), ("g", side), ("g", go(R, [R.inv(side[-1]), ph(40, zb), R.inv(ring[0])])), ("g", ring), ("g", np.array([ring[-1], front[0]]))]; L = line(*[(t, R.inv(P)) for t, P in q], step=1.0)
    u0, u1 = ph(8, 0)[0], float(R.inv(R.pos(R.x(np.array([(0.822, 1.0)]))))[0, 0]); lamp = rounded([(u0, 0.880), (u1, 0.880), (u1, 1.175), (u0, 1.175)], 0.028, 4); H = line(("g", lamp), hole=True, step=0.1)
    g0 = R.pos(R.x(np.array([(0.0, 1.236), (0.40, 1.234), (0.790, 1.222)]))); g0[0] = R.pos(np.array([[mid, 1.236]]))[0]; low = R.pos(R.x(np.array([(0.786, 0.700), (0.40, 0.700), (0.0, 0.700)]))); low[-1] = R.pos(np.array([[mid, 0.700]]))[0]; G = line(("g", R.inv(g0)), ("g", R.inv(np.array([g0[-1], low[0]]))), ("g", R.inv(low)), ("c", R.inv(np.array([low[-1], g0[0]]))), step=1.0)
    with p.both():
        panel(p, R, L, paint, [H], skew=b.crease[2], gv=[b.crease[0] - 0.014, b.crease[0] + 0.016], **kw); panel(p, R, G, paint, **kw)
        lens = lambda z0, z1, mat, d: rail(p, R, np.array([((u0 + u1) / 2, z0), ((u0 + u1) / 2, (z0 + z1) / 2), ((u0 + u1) / 2, z1)]), (u1 - u0) - 0.008, d, mat, foot=0.012, r=0.004, taper=False)
        lens(0.886, 0.975, "k:red", 0.0020); lens(0.977, 1.035, "k:lens_grey", 0.0015); lens(1.037, 1.169, "k:red", 0.0020)
        # inside: liner of black plastic, wheel boxes, caps on the rails
        X, F, Z = X_IN, FLOOR, 1.232
        for P, n in (([(0, Y0, F), (X, Y0, F), (X, Y1, F), (0, Y1, F)], (0, 0, 1)), ([(X, Y0, F), (X, Y1, F), (X, Y1, Z), (X, Y0, Z)], (-1, 0, 0)), ([(0, Y0, F), (X, Y0, F), (X, Y0, Z), (0, Y0, Z)], (0, 1, 0)), ([(0, 0.996, 0.50), (0.95, 0.996, 0.50), (0.95, 0.996, 1.20), (0, 0.996, 1.20)], (0, -1, 0)), ([(0, Y0, F - 0.03), (0.60, Y0, F - 0.03), (0.60, 2.76, F - 0.03), (0, 2.76, F - 0.03)], (0, 0, -1))): p.add(P, np.array([[0, 1, 2, 3]]), [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], "k:bedliner" if n != (0, 0, -1) else "k:under")
        p.add([(0, Y1, F), (0.785, Y1, F), (0.785, Y1, Z), (0, Y1, Z)], np.array([[0, 1, 2, 3]]), [(0, -1, 0)] * 4, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], paint); box(p, (0.215, 0.92, 0.200), (X - 0.1075, AXLES[1], F + 0.100), "k:bedliner", 0.040, seg=1)
        yy = np.linspace(1.002, 2.700, 9); z = np.array([T.pos(np.array([[0.900, v]]))[0, 2] for v in yy]); loft(p, np.array([[(0.968, v, h - 0.022), (0.952, v, h - 0.004), (0.900, v, h + 0.007), (0.812, v, h + 0.026), (0.797, v, h + 0.018), (0.797, v, Z - 0.03)] for v, h in zip(yy, z)]), "k:plastic", closed=False, toward=(0.1, 0, 1)); X2 = np.linspace(0, 0.780, 5); loft(p, np.array([[(v, 2.772, 1.243), (v, 2.762, 1.250), (v, 2.746, 1.250), (v, 2.740, 1.236)] for v in X2]), "k:plastic", closed=False, toward=(0, 0, 1)); loft(p, np.array([[(v, Y0 + 0.004, 1.228), (v, Y0 - 0.002, 1.262), (v, 0.998, 1.258), (v, 0.994, 1.220)] for v in np.linspace(0, 0.93, 4)]), "k:plastic", closed=False, toward=(0, 0, 1))
        for k in range(5): box(p, (0.045, Y1 - Y0 - 0.02, 0.008), (0.08 + 0.155 * k, (Y0 + Y1) / 2, F + 0.003), "k:bedliner", 0.003, seg=1) if lod < 2 else None          # ribs
        fit.well(me, p, 1, 0.62)
    y = float(b.tail_(1.15)); box(p, (0.185, 0.010, 0.075), (0, y - 0.001, 1.130), "k:gloss", 0.006); box(p, (0.145, 0.012, 0.030), (0, y + 0.003, 1.142), "k:plastic", 0.005); sticker(p, R, (mid - 0.0, 0.960), 0.42, 0.075, "%hauler", 0, 0.0014) if lod < 2 else None
    # step bumper, a shallow bow
    x = np.linspace(-0.975, 0.975, 13); loft(p, np.array([[(v, 2.812 - 0.050 * abs(v / 0.975) ** 3, 0.700), (v, 2.900 - 0.075 * abs(v / 0.975) ** 3, 0.700), (v, 2.918 - 0.078 * abs(v / 0.975) ** 3, 0.682), (v, 2.918 - 0.078 * abs(v / 0.975) ** 3, 0.545), (v, 2.895 - 0.075 * abs(v / 0.975) ** 3, 0.520), (v, 2.812 - 0.050 * abs(v / 0.975) ** 3, 0.520)] for v in x]), "k:chrome", caps=(True, True), crease=35); box(p, (1.10, 0.080, 0.006), (0, 2.858, 0.7035), "k:plastic", 0.002, seg=1); box(p, (0.052, 0.10, 0.052), (0, 2.880, 0.485), "k:iron", 0.006); return b

def build(ctx, seed=0, paint="graphite", plate="plate_truck", lod=1, load="", turn=0.0, bare=False):
    root = ctx.root("pickup"); ctx.hs(root, {"name": "truck"}); paint = PAINTS.get(paint, paint); b = Body(**CAB); sh = Shell(b, paint, lod=lod, strip="k:chrome", frame=paint, **LINES); p = Part("pickup_body", seed=seed); sill = lambda y: float(sh.sill(y))
    with p.both():
        for k in ("fender", "cant", "bumper_f", "skirt_f", "trim_side", "hood", "cowl", "roof"): getattr(sh, k)(p)
        sh.windscreen(p, "cars_glass"); sh.door(p, "f", "cars_glass"); sh.door(p, "r", "cars_glass_dark"); sh.cab_rear(p, WINDOW); fit.headlamp(sh, p, glass=lod < 2); fit.grille(sh, p, bars=4, chrome=0.900); fit.well(sh, p, 0)
        H = b.S.pos(np.array([[-1.060, sill(-1.06) + 0.055]]))[0] + [-0.006, 0, 0]; fit.mirror(p, H, "k:plastic", lod=1, size=(0.205, 0.115, 0.215), off=0.030); box(p, (0.030, 0.060, 0.050), H + [-0.010, 0, -0.022], "k:plastic", 0.010, seg=1)
        for y0, y1 in ((-0.40, -0.21), (0.54, 0.73)): fit.handle(sh, p, y0, y1, sill(y0) - 0.115, "k:chrome", 0.0)
        tube(p, smooth([(0.90, -1.30, 0.40), (0.985, -1.22, 0.375), (0.995, -0.30, 0.372), (0.985, 0.68, 0.375), (0.90, 0.76, 0.40)], 4), 0.038, "k:plastic", 8)          # step along the doors
        box(p, (0.080, 5.00, 0.150), (0.430, 0.12, 0.470), "k:under", 0.010, seg=1); box(p, (0.060, 0.90, 0.060), (0.560, AXLES[1], 0.440), "k:iron", 0.01, seg=1)
        p.add([(0, -2.62, 0.355), (0.60, -2.62, 0.355), (0.62, -1.5, 0.355), (0.90, -1.40, 0.42), (0.90, 0.94, 0.42), (0, 0.94, 0.42)], np.array([[0, 1, 2, 5], [2, 3, 4, 5]]), [(0, 0, -1)] * 6, [(0, 0)] * 6, "k:under")
    bb = bed(ctx, p, paint, lod); cyl(p, 0.045, 1.50, (-0.75, AXLES[1], HUB), "k:iron", "x", 12); ball(p, 0.135, (0, AXLES[1], HUB), "k:iron", 12, (1, 1, 1)); fit.exhaust(p, 2.80, -0.60, 0.032, 0.40); fit.plate(p, plate, (0.0, 2.9195, 0.612), (0, 1.2, 180)) if plate else None
    fit.cabin_plain(sh, p, -0.40, 0.36, 0.480, "k:grey_int")
    if lod < 2:
        T = b.T; a, c = sh.n["wind"]; f = lambda x, up: (x, a + c * x * x + up); fit.wiper(sh, p, T, f(0.60, 0.012), f(0.22, 0.10), [f(-0.04, 0.055), f(0.50, 0.135)]); fit.wiper(sh, p, T, f(-0.10, 0.012), f(-0.44, 0.09), [f(-0.68, 0.11), f(-0.20, 0.055)])
        with p.both(): sticker(p, b.S, (-0.75, 0.585), 0.90, 0.16, "%dust_low", 0, n=(5, 2)); sticker(p, bb.S, (AXLES[1] + ARCH + 0.20, 0.70), 0.30, 0.17, "%dust_arch", 0, n=(3, 3))
    if load == "ladder":                                                  # 2.9 m ladder: lower end on the floor at the front wall, lies on the edge of the tailgate and sticks out, with a red rag as the law wants it
        y0, z0 = 1.10, FLOOR + 0.012; a = float(np.degrees(np.arctan2(1.2525 - z0, 2.746 - y0)))
        with p.fr((-0.55, y0, z0), (a, 0, 0)):
            for x in (0.0, 0.40): box(p, (0.026, 2.90, 0.070), (x, 1.45, 0.035), "k:orange", 0.003, seg=1)
            for k in range(9): cyl(p, 0.014, 0.374, (0.013, 0.22 + 0.305 * k, 0.035), "k:satin", "x", 8)
            box(p, (0.004, 0.30, 0.006), (0.40, 2.75, 0.074), "k:belt", 0.001, seg=1)
        R = [[(-0.150 + 0.03 * math.sin(3 * v + 2 * u), y0 + 2.86 * math.cos(math.radians(a)) + 0.10 * u + 0.02 * math.sin(4 * v), z0 + 2.86 * math.sin(math.radians(a)) + 0.02 - 0.26 * v) for u in np.linspace(0, 1, 5)] for v in np.linspace(0, 1, 6)]
        for q in (1, -1): loft(p, np.array(R) + [0.0008 * q, 0, 0], "k:red_cap", closed=False, toward=(q, 0, 0), crease=80)
    if load == "mulch":                                                   # three bags, one on top, none parallel
        for x, y, z, a in ((-0.33, 1.40, 0.0, 4), (0.30, 1.46, 0.0, -7), (-0.02, 1.52, 0.138, 21)): box(p, (0.52, 0.76, 0.140), (x, y, FLOOR + 0.007 + z + 0.070), "k:red_cap" if z else "k:kraft", 0.058, (0, 0, a), seg=3)
    p.obj(ctx, root); wheels(ctx, root, b, 0.398, 0.265, 0.2286, "six", "k:alloy", x=0.840, lod=lod, cap="k:chrome", turn=turn, seed=seed)
    ctx.col(root, (1.94, 3.70, 0.82), (0, -0.92, 0.79)); ctx.col(root, (1.60, 2.00, 0.60), (0, -0.10, 1.53)); ctx.col(root, (1.94, 0.05, 0.62), (0, 1.01, 0.90)); ctx.col(root, (1.62, 0.05, 0.55), (0, 2.77, 0.96)); ctx.col(root, (1.62, 1.72, 0.10), (0, 1.88, 0.75))
    for s in (1, -1): ctx.col(root, (0.17, 1.80, 0.62), (0.885 * s, 1.89, 0.935))
    ctx.col(root, (1.90, 0.10, 0.18), (0, 2.86, 0.61)); return root
