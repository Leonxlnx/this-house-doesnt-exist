"""Market umbrella of 9 feet over the patio table, faded brick red, with crank; it opens, closes and gives in the wind (app/src/behaviors/patio_umbrella.js).
Origin: ground, middle of the base. The pole stands in the hole of yard_table. Built OPEN (open=0..1 of the picture that is baked).
Parts for the behaviour ({"part": ...}): canopy, ribs, struts, runner, finial, crank (rotary joint, tick for tick a rib moves), all under "top", whose origin is the hub at the height HUB: local z = along the pole.
Geometry that the behaviour repeats: N ribs of the length RIB leave the hub at the radius R0; angle of a rib to the pole axis a = lerp(CLOSED, OPEN, o); a strut of the length STRUT from the runner to the point ON (share) of the rib."""
from yard_kit import *
META = {"id": "yard_umbrella", "size": [2.64, 2.64, 2.55], "room": "ext_yard"}
# Rim 1.95 m and skirt 1.85 m above the slabs when open, so grown people stand under it. ON and STRUT are chosen so that the runner stops ABOVE the collar of the pole (1.27 to 1.30 of the mast) when it is shut:
# shut: runner at sqrt(0.520^2 - 0.024^2) + 0.508 = 1.028 below the hub, its underside 1.308 of the mast. Open: the strut has to reach 0.482 sideways, shorter than its 0.520.
N, RIB, R0, ON, STRUT, HUB = 8, 1.340, 0.030, 0.38, 0.520, 2.440
OPEN_DEG, CLOSED_DEG = 75.0, 3.2; OPEN, CLOSED = math.radians(OPEN_DEG), math.radians(CLOSED_DEG)          # rib against the pole, pointing down
VALANCE, NA, NR = 0.105, 6, 9                                  # skirt below the rim, steps across and along one panel

def rib_at(t, o):
    """Radius and height below the hub of the point t (0 to 1) of a rib. Open ribs bend down a little under the cloth."""
    a = CLOSED + (OPEN - CLOSED) * o; b = a - 0.11 * o * t; return R0 + RIB * t * math.sin(b), -RIB * t * math.cos(b)
def runner_at(o):
    r, z = rib_at(ON, o); return z - math.sqrt(max(STRUT ** 2 - (r - 0.034) ** 2, 0))
def canopy(o):
    """Eight panels, (N, NA + 1, NR + 1, 3), and the skirt. Between two ribs the cloth is straight across when it is tight, and hangs in a fold when it is not."""
    rb = np.array([rib_at(t, o) for t in np.linspace(0, 1.0, NR + 1)]); P = np.zeros((N, NA + 1, NR + 2, 3)); fl = math.cos(math.pi / N)
    for p in range(N):
        for i in range(NA + 1):
            u = i / NA; a = (p + u) / N * TAU; tight = fl / math.cos((u - 0.5) * TAU / N); belly = math.sin(math.pi * u)
            for j in range(NR + 2):
                k = min(j, NR); t = k / NR; r, z = rb[k]; hang = (1 - o) * belly * t; q = r * (tight * o + (1 - o)) * (1 - 0.018 * belly * t * o) + 0.105 * hang * (0.6 + 0.4 * math.sin(p * 2.4 + 0.7)) + 0.012; aa = a + 0.55 * hang * math.sin(p * 1.7 + 0.3); zz = z + 0.014 + 0.012 * belly * t * o * (1 - t)
                if j > NR: q += 0.012 * o + 0.004 * math.sin(p * 3 + u * 7); zz -= VALANCE * (1 - 0.10 * belly) 
                P[p, i, j] = (q * math.cos(aa), q * math.sin(aa), zz)
    return P

def build(ctx, seed=0, open=1.0, tilt=(1.6, 0.7)):
    root = ctx.root("yard_umbrella"); M = Y(); o = float(open); g = rng("umbrella", seed)
    # base: cast iron plate of 50 cm on the slabs, tube with two hand screws, rust where the paint has gone
    M.lathe([(0, 0), (0.245, 0), (0.250, 0.004), (0.250, 0.020), (0.243, 0.027), (0.190, 0.032), (0.120, 0.041), (0.052, 0.050), (0.036, 0.058), (0.033, 0.075)], "#black", 48, sharp=35); M.lathe([(0.0290, 0.060), (0.0290, 0.400), (0.0270, 0.404), (0.0205, 0.404)], "#black", 24)
    for z, a in ((0.150, 20), (0.330, 200)): T = move((0, 0, z), rz=a); M.rod((0.027, 0, 0), (0.052, 0, 0), 0.005, "#steel", 8, M=T); M.lathe([(0.008, 0), (0.019, 0.004), (0.021, 0.012), (0.015, 0.018), (0, 0.019)], "#black", 12, M=T @ move((0.050, 0, 0), ry=90), wobble=lambda t: 1 + 0.10 * np.cos(5 * t))
    for a in (0.4, 2.7, 4.1): M.mark("rustrun", 0.045, 0.070, (0.215 * math.cos(a), 0.215 * math.sin(a), 0.0302), math.degrees(a) + 90, 0.0012)
    M.done(ctx, "yard_umbrella_base", root);
    mast = S.hl.empty("yard_umbrella_mast", (0, 0, 0.062), root, (tilt[0], tilt[1], 0))          # the pole stands a little crooked in its base, as they all do
    P = Y(); P.rod((0, 0, 0), (0, 0, HUB - 0.062 - 0.03), 0.0190, "#bronze", 20); P.lathe([(0.0192, 0), (0.0230, 0.002), (0.0230, 0.032), (0.0192, 0.034)], "#black", 20, M=move((0, 0, 1.27)))
    P.box((0.070, 0.074, 0.105), (0, -0.040, 0.868), "#black", 0.012, round_=True); P.lathe([(0.020, 0), (0.020, 0.012), (0.016, 0.015), (0, 0.015)], "#black", 16, M=move((0, -0.077, 0.868), rx=90)); P.done(ctx, "yard_umbrella_pole", mast)          # housing of the crank, under the hem of the shut canopy; the handle turns 10 cm over the table
    crank = S.hl.empty("yard_umbrella_crank", (0, -0.092, 0.868), mast); K = Y(); K.lathe([(0.011, 0), (0.013, 0.002), (0.013, 0.014), (0.010, 0.017), (0, 0.017)], "#grey", 14, M=move(rx=90)); K.beam((0, -0.012, 0), (0.092, -0.016, 0.0), 0.007, 0.016, "#grey", up=(0, 0, 1), bev=0.002); K.lathe([(0.004, 0), (0.0095, 0.002), (0.0115, 0.020), (0.0095, 0.042), (0, 0.044)], "#black", 14, M=move((0.086, -0.018, 0), rx=90)); ck = K.done(ctx, "yard_umbrella_handle", crank)
    ctx.hs(crank, {"joint": "rotary", "axis": "-y", "min": 0, "max": 2880, "rest": 2880 * o, "name": "crank of the umbrella", "feel": "knob", "mass": 0.2, "friction": 0.12, "damping": 0.4, "part": "crank"}); S.col(ctx, crank, (0.115, 0.050, 0.032), (0.045, -0.036, 0))
    top = S.hl.empty("yard_umbrella_top", (0, 0, HUB - 0.062), mast); ctx.hs(top, {"part": "top", "n": N, "rib": RIB, "r0": R0, "on": ON, "strut": STRUT, "open": o, "closed_deg": CLOSED_DEG, "open_deg": OPEN_DEG, "valance": VALANCE, "na": NA, "nr": NR})
    F = Y(); F.lathe([(0.0195, -0.040), (0.036, -0.036), (0.040, -0.020), (0.040, -0.006), (0.030, 0.004), (0.019, 0.010), (0.013, 0.030), (0.020, 0.050), (0.022, 0.066), (0.014, 0.084), (0, 0.092)], "#bronze", 24, sharp=40); ctx.hs(F.done(ctx, "yard_umbrella_finial", top), {"part": "finial"})
    RR = Y(); ST = Y()
    for p in range(N):
        a = p / N * TAU; c, s_ = math.cos(a), math.sin(a); Q = [(r * c, r * s_, z) for r, z in (rib_at(t, o) for t in np.linspace(0, 1, 7))]; RR.tube(Q, [0.0075, 0.0075, 0.0070, 0.0068, 0.0062, 0.0058, 0.0052], "#bronze", 6); RR.lathe([(0.0066, -0.012), (0.0080, 0.0), (0.0066, 0.012), (0, 0.014)], "#black", 8, M=frame(Q[-1], np.array(Q[-1]) - Q[-2]))
        r, z = rib_at(ON, o); e = runner_at(o); ST.rod((0.034 * c, 0.034 * s_, e), (r * c, r * s_, z - 0.006), 0.0058, "#bronze", 6)
    ctx.hs(RR.done(ctx, "yard_umbrella_ribs", top), {"part": "ribs"}); ctx.hs(ST.done(ctx, "yard_umbrella_struts", top), {"part": "struts"})
    U = Y(); U.lathe([(0.0200, -0.042), (0.0290, -0.040), (0.0300, -0.014), (0.0400, -0.010), (0.0400, 0.008), (0.0290, 0.012), (0.0200, 0.012)], "#black", 24, sharp=40); ctx.hs(U.done(ctx, "yard_umbrella_runner", top, at=(0, 0, runner_at(o))), {"part": "runner"})
    C = Y(); Q = canopy(o)
    for p in range(N):
        u, v = np.meshgrid(np.linspace(0, 1, NA + 1), np.linspace(0, 1, NR + 2), indexing="ij"); C.skin(Q[p][:, ::-1], "yard_canopy", (p + 0.004 + 0.992 * u) / N, (1 - v)[:, ::-1], sharp=80)
    ctx.hs(C.done(ctx, "yard_umbrella_canopy", top), {"part": "canopy"})
    S.col(ctx, root, (0.44, 0.44, 0.036), (0, 0, 0.018), mat="metal"); S.col(ctx, root, (0.060, 0.060, 0.360), (0, 0, 0.220), mat="metal"); S.col(ctx, mast, (0.034, 0.034, HUB - 0.10), (0, 0, (HUB - 0.10) / 2), mat="metal"); S.col(ctx, mast, (0.070, 0.080, 0.105), (0, -0.040, 0.930), mat="plastic")
    ctx.hs(root, {"behavior": "patio_umbrella", "name": "umbrella"}); return root
