"""House exterior walls: lap siding, board-and-batten bay, ledgestone skirt, foundation, trim, side equipment, window shades, garage extras.

build(ctx, house) returns root objects with obj["room"] ("ext_house", "garage" for the inside extras, the room behind the window for every shade).
roof.py (all shingle roofs, soffits, gutters, dormer) and porch.py have their own build(ctx, house); this module does not call them.
The black window and door trim belongs to openings.py, the inside faces to interior.py.
"""
import math, os, random, sys
import bpy
from mathutils import Matrix, Vector

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import ext_common as X  # noqa: E402
import common_shell as cs  # noqa: E402
from ext_common import DECK_Z, FRIEZE_Z, GRADE, BURY, SHEATH, SIDING, TRIM, Buf, Face, add, col, frame, light  # noqa: E402

T = "ext_trim"
IN = 0.085                     # sheathing face, plan distance from the wall lines
WT0, WT1, CAP = 0.450, 0.515, 0.162     # water table: top of the ledgestone, top of its limestone sill and how far the sill reaches out
WTS = WT0 + 0.02               # the wall skin starts inside the sill: behind the ledgestone it would show between the stones
SID0 = -0.08                   # siding starts here on the north and east walls (foundation below)
GSID0 = -0.25                  # and here at the garage
BAY1 = 4.60                    # the board-and-batten bay ends here
PORCH_TOP = X.PZ + 0.05        # siding above the porch roof starts here
DOWN = (22.86 - 0.044, 22.86 + 0.044)     # the garage downspout of roof.py


def build(ctx, house):
    r = X.root(ctx, "ext_walls"); g = X.root(ctx, "ext_garage_inside", X.GARAGE)
    Fs = Face("S", 0, house, ("f1_s", "f2_s")); Fw = Face("W", 0, house, ("f1_w", "f2_w", "f3_w")); Fn = Face("N", 11.8, house, ("f1_n", "f2_n")); Fe = Face("E", 16, house, ("f1_e", "f2_e"))
    Gs = Face("S", 1.2, house, ("gar_s",)); Gn = Face("N", 8.4, house, ("gar_n",)); Ge = Face("E", 23, house, ("gar_e",))
    _front(ctx, r, Fs); _west(ctx, r, Fw); _north(ctx, r, Fn); _east(ctx, r, Fe); _garage(ctx, r, Gs, Gn, Ge)
    _stone(ctx, r, Fs, Fw, Gs, Ge); _corners(ctx, r)
    _utilities(ctx, r, Fw, Fn, Fe, Ge); _carriage_lights(ctx, r, Gs); _barn_lights(ctx, r, Gs); _gable_truss(ctx, r, Fs); _window_box(ctx, r, Fs)
    _garage_inside(ctx, g, house); s = _shades(ctx, house)
    X.wall_cols(ctx, r, Fs, -0.1, 16.1, GRADE - BURY, 6.0); X.wall_cols(ctx, r, Fw, -11.9, 0.1, GRADE - BURY, 6.0); X.wall_cols(ctx, r, Fn, -16.1, 0.1, GRADE - BURY, 6.0); X.wall_cols(ctx, r, Fe, -0.1, 11.9, GRADE - BURY, 6.0)
    X.wall_cols(ctx, r, Gs, 16.1, 23.1, GRADE - BURY, 2.8); X.wall_cols(ctx, r, Gn, -23.1, -16.1, GRADE - BURY, 2.8); X.wall_cols(ctx, r, Ge, 1.1, 8.5, GRADE - BURY, 2.8)
    for F in (Fw, Fe):                                        # gables as three steps
        for z0, z1 in ((6.0, 7.6), (7.6, 9.2), (9.2, 10.8)):
            h = (X.RZ - X.DROP - z1) / X.K; X.wall_cols(ctx, r, F, *sorted((F.u(X.RY - h), F.u(X.RY + h))), z0, z1)
    return [r, g, s]


def grown(F, k=0.016): return F.holes(k)


# ------------------------------------------------------------------ main walls
def _front(ctx, r, F):
    zt = X.main_z(-X.OUT) - X.DROP; h = X.valley_half(-X.OUT); top = X.CZ - X.DROP; zb = GRADE - BURY
    b = Buf("ext_front_bay", X.EXT); H = grown(F)
    X.sheath(b, F, [(-IN, WTS), (BAY1, WTS), (BAY1, zt), (X.CX + h, zt), (X.CX, top), (X.CX - h, zt), (-IN, zt)], H, "ext_batten")
    cuts = [X.casing(b, F, o, seed=10 + 7 * i) for i, o in enumerate(F.ops) if o[1] < BAY1]
    band = (3.10, 3.29)                                       # belt at the upper floor
    F.box(b, -0.03, BAY1 - 0.05, *band, SHEATH, TRIM - 0.004, T, seed=31); F.box(b, -0.03, BAY1 - 0.05, band[1], band[1] + 0.018, SHEATH, TRIM + 0.018, T, 0.004, seed=32)
    b.quad([F.p(-0.03, SHEATH + 0.002, band[1] + 0.018), F.p(BAY1 - 0.05, SHEATH + 0.002, band[1] + 0.018), F.p(BAY1 - 0.05, SHEATH + 0.002, band[1] + 0.03), F.p(-0.03, SHEATH + 0.002, band[1] + 0.03)], F.n, T)
    vent = (X.CX - 0.23, X.CX + 0.23, 6.78, 7.48); X.louver(b, F, *vent); cuts.append((vent[0] - 0.075, vent[1] + 0.075, vent[2] - 0.105, vent[3] + 0.075))
    w = 0.0635; slope = lambda u: min(top - abs(u - X.CX), 9e9) if abs(u - X.CX) < h else zt
    for i in range(-5, 6):                                    # battens 16 inches on centre
        u = X.CX + i * 0.4064; zc = min(slope(u - w / 2), slope(u + w / 2)) - 0.03
        for z0, z1 in ((WT1 + 0.004, band[0]), (band[1] + 0.018, zc)):
            seg = [(z0, z1)]
            for a, c, d, e in cuts:
                if a < u + w / 2 and c > u - w / 2: seg = [q for p in seg for q in ((p[0], min(p[1], d)), (max(p[0], e), p[1])) if q[1] - q[0] > 0.02]
            for k, (p, q) in enumerate(seg): F.box(b, u - w / 2, u + w / 2, p, q, SHEATH, SHEATH + 0.019, "ext_batten", 0.0025, seed=40 + i * 5 + k)
    d = 0.20; lo = lambda u: top - d - abs(u - X.CX)          # rake frieze under the soffit
    for s in (-1, 1):
        ue = -IN if s < 0 else 2 * X.CX + IN
        X.plank(b, F, [(ue, lo(ue)), (X.CX, lo(X.CX)), (X.CX, top), (X.CX + s * h, zt), (ue, zt)], SHEATH, TRIM - 0.003, seed=60 + s)
    F.box(b, BAY1 - 0.055, BAY1 + 0.085, DECK_Z, lo(BAY1) + 0.10, SHEATH, TRIM, T, seed=63)
    b.obj(ctx, r)

    b = Buf("ext_front_wall", X.EXT); U0, U1 = BAY1, 16 + IN; x0 = BAY1 + 0.07
    X.sheath(b, F, [(U0, zb), (U1, zb), (U1, zt), (U0, zt)], H)
    cuts = []
    for i, o in enumerate(F.ops):
        if o[0] < BAY1: continue
        up = o[2] > 3.6; cuts.append(X.casing(b, F, o, seed=100 + 7 * i, top=FRIEZE_Z if o[3] > 5 else None, sill=o[2] > 0.1, z0=None if o[2] > 0.1 else DECK_Z))
    door = [c for c in cuts if c[2] < 0]                      # the front door reaches the deck
    sk = DECK_Z + 0.19
    for a, c in split(x0 - 0.02, 16 + 0.03, door): F.box(b, a, c, DECK_Z + 0.004, sk, SHEATH, TRIM - 0.003, T, seed=int(a * 9)); F.box(b, a, c, sk, sk + 0.016, SHEATH, TRIM + 0.014, T, 0.004, seed=int(a * 9) + 1)
    X.lap(b, F, sk + 0.014, 2.93, F.rect(x0, 16.05), cuts, seed=71); X.lap(b, F, PORCH_TOP, 5.80, F.rect(x0, 16.05), cuts, seed=72)
    b.quad([F.p(x0, SHEATH + 0.004, 3.40), F.p(16.05, SHEATH + 0.004, 3.40), F.p(16.05, SHEATH + 0.004, PORCH_TOP + 0.03), F.p(x0, SHEATH + 0.004, PORCH_TOP + 0.03)], F.n, "ext_metal_black")
    frieze(b, F, x0 - 0.02, 16 + 0.03, zt, 73)
    b.obj(ctx, r)


def split(a, b, holes):
    """a..b without the u ranges of the holes."""
    out = [(a, b)]
    for h in holes: out = [q for p in out for q in ((p[0], min(p[1], h[0])), (max(p[0], h[1]), p[1])) if q[1] - q[0] > 0.02]
    return out


def frieze(b, F, u0, u1, zt, seed, z0=FRIEZE_Z):
    n = max(1, math.ceil((u1 - u0) / 4.9)); g = (u1 - u0) / n
    for i in range(n): F.box(b, u0 + i * g + 0.0004, u0 + (i + 1) * g - 0.0004, z0, zt + 0.01, SHEATH, TRIM, T, seed=seed + i)


def gable_spans(F):
    """Outside width of the main gable wall at height z."""
    lo, hi = -IN, 11.8 + IN
    def spans(z):
        h = (X.RZ - X.DROP - z) / X.K; a, b = max(lo, X.RY - h), min(hi, X.RY + h); return [tuple(sorted((F.u(a), F.u(b))))] if b > a else []
    return spans


def gable_outline(F, zb):
    zt = X.main_z(-X.OUT) - X.DROP; return [(F.u(-IN), zb), (F.u(11.8 + IN), zb), (F.u(11.8 + IN), zt), (F.u(X.RY), X.RZ - X.DROP), (F.u(-IN), zt)]


def rake_frieze(b, F, zf, y0, y1, d, seed, end0=None):
    """Trim under the raked soffit, from the wall end y0 to the ridge y1. zf: soffit height."""
    X.plank(b, F, [(F.u(y0), zf(y0) - d), (F.u(y1), zf(y1) - d), (F.u(y1), zf(y1) + 0.01), (F.u(y0), zf(y0) + 0.01)], SHEATH, TRIM - 0.003, seed=seed)


def _west(ctx, r, F):
    b = Buf("ext_west_wall", X.EXT); X.sheath(b, F, gable_outline(F, WTS), grown(F)); cuts = [X.casing(b, F, o, seed=200 + 7 * i) for i, o in enumerate(F.ops)]
    X.lap(b, F, WT1 + 0.004, X.RZ - X.DROP, gable_spans(F), cuts, seed=74); soff = lambda y: X.main_z(y) - X.DROP
    rake_frieze(b, F, soff, -IN, X.RY, 0.19, 75); rake_frieze(b, F, soff, 11.8 + IN, X.RY, 0.19, 76); b.obj(ctx, r)


def _north(ctx, r, F):
    b = Buf("ext_north_wall", X.EXT); zt = X.main_z(-X.OUT) - X.DROP; a, c = -16 - IN, IN; X.sheath(b, F, [(a, SID0 - 0.02), (c, SID0 - 0.02), (c, zt), (a, zt)], grown(F))
    cuts = [X.casing(b, F, o, seed=300 + 7 * i, top=FRIEZE_Z if o[3] > 5 else None, sill=o[2] > 0.1, z0=None if o[2] > 0.1 else SID0) for i, o in enumerate(F.ops)]
    X.lap(b, F, SID0, 5.80, F.rect(-16.05, 0.05), cuts, seed=77); frieze(b, F, -16.03, 0.03, zt, 78); foundation(b, F, a + 0.02, c - 0.02, SID0 - 0.004, 1); b.obj(ctx, r)


def foundation(b, F, u0, u1, z1, seed, d=0.066):
    """Parged concrete, a little behind the siding, in pours of about 3 m with tie marks."""
    for a, c, z in sorted((o[0] - 0.014, o[1] + 0.014, o[2] - 0.014) for o in F.ops if o[2] < z1 - 0.02 and o[0] > u0 and o[1] < u1):      # a door that starts lower (side door of the garage): only up to its sill
        F.box(b, u0, a, GRADE - BURY, z1, 0.0, d, "ext_foundation", 0.003, seed=seed); F.box(b, a, c, GRADE - BURY, z, 0.0, d, "ext_foundation", 0.003, seed=seed); u0 = c
    F.box(b, u0, u1, GRADE - BURY, z1, 0.0, d, "ext_foundation", 0.003, seed=seed)


def _east(ctx, r, F):
    """Main gable end; the garage and its roof cover the middle of the lower part."""
    b = Buf("ext_east_wall", X.EXT); full = gable_spans(F); g0, g1 = 1.2 - SIDING, 8.4 + SIDING
    zl = X.garage_z(X.GY_S)
    def spans(z):
        if z < zl - X.GDROP - 0.02: a, c = g0, g1
        elif z < zl: a, c = X.GY_S - 0.02, X.GY_N + 0.02
        elif z < X.GZ + 0.05: h = (X.GZ + 0.05 - z) / X.GK; a, c = X.GY - h, X.GY + h
        else: return full(z)
        return [q for p in full(z) for q in ((p[0], a), (c, p[1]))]
    X.sheath(b, F, gable_outline(F, SID0 - 0.02), grown(F))      # with the door to the garage: without its hole the skin stood in that doorway
    cuts = [X.casing(b, F, o, seed=400 + 7 * i) for i, o in enumerate(F.ops) if o[4]["id"] != "door_garage_int"]
    v = (X.RY - 0.28, X.RY + 0.28, 9.15, 9.85); X.louver(b, F, *v); cuts.append((v[0] - 0.06, v[1] + 0.06, v[2] - 0.09, v[3] + 0.06))
    X.lap(b, F, SID0, X.RZ - X.DROP, spans, cuts, seed=79); soff = lambda y: X.main_z(y) - X.DROP
    rake_frieze(b, F, soff, -IN, X.RY, 0.19, 80); rake_frieze(b, F, soff, 11.8 + IN, X.RY, 0.19, 81)
    foundation(b, F, -IN + 0.02, 1.2 - 0.04, SID0 - 0.004, 2); foundation(b, F, 8.4 + 0.04, 11.8 + IN - 0.02, SID0 - 0.004, 3); b.obj(ctx, r)


# ------------------------------------------------------------------ garage
def _garage(ctx, r, S, N, E):
    soff = lambda y: X.garage_z(y) - X.GDROP; zt = soff(1.2 - X.OUT); fz = zt - 0.14
    b = Buf("ext_garage_walls", X.EXT)
    X.sheath(b, S, [(16 + SIDING, WTS), (23 + IN, WTS), (23 + IN, zt), (16 + SIDING, zt)], grown(S)); X.sheath(b, N, [(-23 - IN, GSID0 - 0.02), (-16 - SIDING, GSID0 - 0.02), (-16 - SIDING, zt), (-23 - IN, zt)], grown(N))
    X.sheath(b, E, [(1.2 - IN, WTS), (8.4 + IN, WTS), (8.4 + IN, soff(8.4 + X.OUT)), (X.GY, X.GZ - X.GDROP), (1.2 - IN, zt)], grown(E))
    cs_ = [X.casing(b, S, o, seed=500, top=fz, sill=False, z0=-0.415, w=0.10) for o in S.ops]; X.lap(b, S, WT1 + 0.004, fz + 0.03, S.rect(16.15, 23.05), cs_, seed=82); frieze(b, S, 16 + SIDING, 23.03, zt, 83, fz)
    cn = [X.casing(b, N, o, seed=510, top=fz, sill=False, z0=GSID0) for o in N.ops]; X.lap(b, N, GSID0, fz + 0.03, N.rect(-23.05, -16.11), cn, seed=84); frieze(b, N, -23.03, -16 - SIDING, zt, 85, fz)
    ce = [X.casing(b, E, o, seed=520) for o in E.ops]
    def spans(z):
        h = (X.GZ - X.GDROP - z) / X.GK; a, c = max(1.2 - IN, X.GY - h), min(8.4 + IN, X.GY + h); return [(a, c)] if c > a else []
    X.lap(b, E, WT1 + 0.004, X.GZ - X.GDROP, spans, ce, seed=86); rake_frieze(b, E, soff, 1.2 - IN, X.GY, 0.15, 87); rake_frieze(b, E, soff, 8.4 + IN, X.GY, 0.15, 88)
    foundation(b, N, -23 - IN + 0.02, -16 - SIDING, GSID0 - 0.004, 4); b.obj(ctx, r)


def _carriage_lights(ctx, r, F):
    """Wall lanterns beside the garage door, the patio door and the back door of the garage (group ext_house_accent), and one on the porch."""
    import porch
    N, Ng = Face("N", 11.8), Face("N", 8.4)
    for face, x, z, group, name, scale in ((F, 16.475, 1.52, "ext_house_accent", "garage_lantern_1", 1.12), (F, 22.625, 1.52, "ext_house_accent", "garage_lantern_2", 1.12), (N, -5.70, 1.86, "ext_house_accent", "patio_lantern_1", 1.0), (N, -9.70, 1.86, "ext_house_accent", "patio_lantern_2", 1.0),
                                         (Ng, -21.15, 1.40, "ext_house_accent", "garage_back_lantern", 0.9), (Face("S", 0), 7.22, 1.82, "ext_house_main", "porch_wall_lantern", 1.0)): porch.wall_lantern(ctx, r, face, x, z, group, name, scale=scale)


def _barn_lights(ctx, r, F):
    """Three gooseneck barn lights over the garage door: round wall plate, bent pipe, spun steel shade, black outside and white inside. They burn with the lanterns beside the door (group ext_house_accent)."""
    b, w, e = Buf("garage_barn_lights", X.EXT), Buf("garage_barn_lights_in", X.EXT), Buf("garage_barn_lights_bulbs", X.EXT); k = "ext_metal_black"; z = 2.425; q = SIDING + 0.285
    for i, x in enumerate((17.90, 19.60, 21.30)):
        F.box(b, x - 0.072, x + 0.072, z - 0.072, z + 0.072, SHEATH, SIDING + 0.013, T, 0.003, seed=90 + i); d = SIDING + 0.013
        b.lathe([(0.056, 0), (0.056, 0.010), (0.050, 0.016), (0.022, 0.020), (0.018, 0.030), (0.0, 0.030)], k, frame(F.p(x, d, z), F.tv, X.Z, F.n), 28)
        for s in (-0.040, 0.040): b.lathe([(0.0055, 0.0145), (0.0050, 0.0185), (0, 0.0195)], k, frame(F.p(x + s, d, z), F.tv, X.Z, F.n), 8)
        P = [(d + 0.026, z), (d + 0.070, z + 0.006), (d + 0.115, z + 0.046), (d + 0.165, z + 0.092), (d + 0.215, z + 0.103), (d + 0.255, z + 0.085), (q, z + 0.046), (q, z + 0.020)]; b.tube([F.p(x, y, zz) for y, zz in P], 0.0095, k, 10, up=F.tv)
        M = Matrix.Translation(F.p(x, q, z)); b.lathe([(0.020, 0.030), (0.034, 0.024), (0.038, 0.012), (0.040, -0.028), (0.062, -0.040), (0.104, -0.070), (0.133, -0.112), (0.139, -0.114), (0.139, -0.118), (0.132, -0.118)][::-1], k, M, 36)
        w.lathe([(0.0, -0.036), (0.036, -0.036), (0.060, -0.043), (0.102, -0.074), (0.132, -0.1175)], "plastic_white", M, 36)
        e.lathe([(0.0, -0.102), (0.012, -0.100), (0.024, -0.090), (0.029, -0.074), (0.025, -0.058), (0.014, -0.046), (0.013, -0.036)], "ext_lens", M, 20)
        light(ctx, r, f"garage_barn_{i + 1}", F.p(x, q, z - 0.122), X.EXT, "ext_house_accent", 7, "rect", (0.17, 0.17), 2700)
    b.obj(ctx, r); w.obj(ctx, r); e.obj(ctx, r, group="ext_house_accent")


def _gable_truss(ctx, r, F):
    """Open timber truss in the peak of the front gable, 30 cm in front of the wall under the raked soffit, in the stained cedar of the porch ceiling and the front door: collar beam, king post with a chamfered foot, two struts, iron bolts."""
    b = Buf("ext_gable_truss", X.EXT); top = X.CZ - X.DROP - 0.004; c = X.CX; m = "ext_cedar"; d0, d1 = 0.30, 0.385; zb, h = 7.565, 0.110; w = 0.050; e = lambda z: top - z
    X.plank(b, F, [(c - e(zb), zb), (c + e(zb), zb), (c + e(zb + h), zb + h), (c - e(zb + h), zb + h)], d0, d1, m, 0.004, seed=1, back=True)
    X.plank(b, F, [(c - w, zb - 0.075), (c - w + 0.022, zb - 0.10), (c + w - 0.022, zb - 0.10), (c + w, zb - 0.075), (c + w, top - w), (c, top), (c - w, top - w)], d0 - 0.012, d1 + 0.012, m, 0.004, seed=2, back=True)
    for s in (-1, 1):                                         # struts from the foot of the post to the rafters
        a = 0.034; u0, u1 = w - 0.004, 0.300; z0 = zb + h + 0.030; k = 0.7071; pts = [(c + s * u0, z0), (c + s * (u0 + 0.0), z0 + 2 * a / k * 0.70), (c + s * (u1 - 0.055), z0 + (u1 - u0) - 0.055 + 2 * a / k * 0.70), (c + s * (u1), z0 + (u1 - u0))]
        pts = [(u, min(z, top - abs(u - c))) for u, z in pts]; X.plank(b, F, pts, d0 + 0.010, d1 - 0.010, m, 0.003, seed=4 + s, back=True)
    for u, z in ((c, zb + h / 2), (c, zb + 0.30), (c - 0.42, zb + h / 2), (c + 0.42, zb + h / 2)):
        dd = d1 + (0.012 if u == c else 0.0); b.lathe([(0.017, 0), (0.017, 0.003), (0.0105, 0.0035), (0.0100, 0.0095), (0, 0.0100)], "ext_metal_black", frame(F.p(u, dd, z), F.tv, X.Z, F.n), 12)
    b.obj(ctx, r)


def _window_box(ctx, r, F):
    """Window box under the upper window of the bay: black metal on two brackets, white flowers and trailing green, about 3,000 triangles."""
    import porch
    from mathutils import noise
    o = next(q for q in F.ops if q[4]["id"] == "win_closet_s"); u0, u1 = o[0] - 0.075, o[1] + 0.075; z1 = o[2] - 0.086; z0 = z1 - 0.185; da, db = SHEATH + 0.0205, SHEATH + 0.225; k = "ext_planter"; b = Buf("ext_window_box", X.EXT)
    F.box(b, u0, u1, z0, z1 - 0.022, db - 0.014, db, k, 0.004, seed=1); F.box(b, u0, u1, z0, z1, da, da + 0.012, k, 0.002); F.box(b, u0 + 0.004, u1 - 0.004, z0 + 0.004, z0 + 0.016, da + 0.010, db - 0.012, k, 0.001)
    for a, c in ((u0, u0 + 0.014), (u1 - 0.014, u1)): F.box(b, a, c, z0, z1 - 0.022, da + 0.011, db - 0.013, k, 0.002)
    F.box(b, u0 - 0.010, u1 + 0.010, z1 - 0.022, z1, db - 0.018, db + 0.012, k, 0.004)
    for a, c in ((u0 - 0.010, u0 + 0.018), (u1 - 0.018, u1 + 0.010)): F.box(b, a, c, z1 - 0.022, z1, da + 0.011, db - 0.0175, k, 0.004)
    b.quad([F.p(u0 + 0.012, da + 0.010, z1 - 0.035), F.p(u1 - 0.012, da + 0.010, z1 - 0.035), F.p(u1 - 0.012, db - 0.010, z1 - 0.035), F.p(u0 + 0.012, db - 0.010, z1 - 0.035)], X.Z, "ext_soil")
    for u in (u0 + 0.20, u1 - 0.20):                          # brackets: an upright on the wall, an arm under the box, a round brace
        F.box(b, u - 0.016, u + 0.016, z0 - 0.150, z0 - 0.0005, da - 0.0015, da + 0.006, "ext_metal_black", 0.001); F.box(b, u - 0.016, u + 0.016, z0 - 0.0075, z0 - 0.0005, da + 0.006, db - 0.020, "ext_metal_black", 0.001)
        b.tube([F.p(u, da + 0.006, z0 - 0.135), F.p(u, da + 0.050, z0 - 0.120), F.p(u, da + 0.105, z0 - 0.075), F.p(u, da + 0.150, z0 - 0.008)], 0.0055, "ext_metal_black", 8, up=F.tv)
    b.obj(ctx, r)
    f = Buf("ext_window_box_plants", X.EXT); rnd = random.Random(41); out = Vector(F.n); up = Vector((0, 0, 1)); t = Vector(F.tv); dark, mid, fresh = (6, 9, 8, 10), (4, 5, 1, 13, 10, 6), (0, 3, 7, 12, 14); L = u1 - u0
    def put(p, d, l, deep): porch.leaf(f, p, d.normalized(), (up + out * 0.5).normalized(), l, l * rnd.uniform(0.50, 0.70), rnd.choice(dark if deep else mid if rnd.random() < 0.7 else fresh))
    for i in range(150):                                      # low mound over the soil
        q = rnd.random(); u = u0 + 0.03 + (L - 0.06) * (i + rnd.random()) / 150; y = da + 0.030 + 0.165 * rnd.random(); h = (0.045 + 0.075 * noise.noise(Vector((u * 5, 0, 3))) + 0.075) * (1 - ((y - da - 0.11) / 0.14) ** 2 * 0.6); p = Vector(F.p(u, y, z1 - 0.03 + h * q)); d = up * rnd.uniform(0.2, 1.0) + out * rnd.uniform(-0.2, 1.0) + t * rnd.uniform(-0.9, 0.9); put(p, d, rnd.uniform(0.030, 0.050), q < 0.35)
    for i in range(17):                                       # trailing shoots over the front
        u = u0 + 0.05 + (L - 0.10) * (i + rnd.uniform(0.2, 0.8)) / 17; n = rnd.randint(4, 9); p = Vector(F.p(u, db + 0.004, z1 + 0.010)); P = [tuple(p)]
        for j in range(n):
            p = p + (out * (0.022 if j < 2 else 0.002) - up * (0.010 if j < 1 else 0.030) + t * rnd.uniform(-0.010, 0.010)); P.append(tuple(p))
            for s in (-1, 1): put(p, t * s * 0.9 + out * 0.5 - up * rnd.uniform(0.1, 0.7), rnd.uniform(0.022, 0.034), False)
        f.tube(P, 0.0013, "ext_leaf", 3)
    for i in range(52):                                       # white flowers
        u = u0 + 0.04 + (L - 0.08) * (i + rnd.random()) / 52; y = da + 0.06 + 0.17 * rnd.random(); h = 0.075 + 0.075 * noise.noise(Vector((u * 5, 0, 3))) + 0.050 - max(0, y - db + 0.03) * 0.9; porch.flower(f, Vector(F.p(u, y, z1 - 0.01 + h)), (up * rnd.uniform(0.3, 1.0) + out * rnd.uniform(0.4, 1.2) + t * rnd.uniform(-0.5, 0.5)).normalized(), rnd.uniform(0.020, 0.027), rnd)
    f.obj(ctx, r)


# ------------------------------------------------------------------ corner boards and stone
def _corners(ctx, r):
    b = Buf("ext_corner_boards", X.EXT); w = 0.140; zt = X.main_z(-X.OUT) - X.DROP + 0.015; k = 0
    def corner(FA, ua, za, FB, ub, zb, top, w=w):
        """FA ends at u = ua on its right side, FB starts at ub on its left side; the board on FA laps over the one on FB."""
        nonlocal k; k += 2
        FA.box(b, ua - w + TRIM, ua + TRIM, za, top, SHEATH, TRIM, T, seed=600 + k); FB.box(b, ub - SHEATH, ub - TRIM + w, zb, top, SHEATH, TRIM, T, seed=601 + k)
    S, E, N, W = Face("S", 0), Face("E", 16), Face("N", 11.8), Face("W", 0); gs, ge, gn = Face("S", 1.2), Face("E", 23), Face("N", 8.4)
    corner(W, 0, WT1, S, 0, WT1, zt); corner(S, 16, DECK_Z, E, 0, SID0, zt); corner(E, 11.8, SID0, N, -16, SID0, zt); corner(N, 0, SID0, W, -11.8, WT1, zt)
    gt = X.garage_z(1.2 - X.OUT) - X.GDROP + 0.012; corner(gs, 23, WT1, ge, 1.2, WT1, gt, 0.13); corner(ge, 8.4, WT1, gn, -23, GSID0, gt, 0.13)
    gs.box(b, 16 + SHEATH + 0.001, 16 + TRIM + 0.075, WT1, gt, SHEATH, TRIM, T, seed=640); gn.box(b, -16 - TRIM - 0.075, -16 - SHEATH - 0.001, GSID0, gt, SHEATH, TRIM, T, seed=641)      # inner corners at the house
    b.obj(ctx, r)


def cap(b, F, u0, u1, seed, z0=WT0, z1=WT1, d1=CAP):
    """Limestone sill on top of the ledgestone, 35 mm proud of it: sloped slabs with thin joints and a drip groove below."""
    rnd = random.Random(seed); u = u0
    while u < u1 - 1e-6:
        w = rnd.uniform(0.60, 0.95); w = u1 - u if u1 - u - w < 0.35 else w
        X.prism(b, F.p(u + 0.0015, 0, 0), F.n, X.Z, X.neg(F.tv), [(0.05, z0), (d1 - 0.018, z0), (d1 - 0.018, z0 + 0.006), (d1 - 0.012, z0 + 0.006), (d1 - 0.012, z0), (d1, z0), (d1, z1 - 0.016), (0.05, z1 + 0.002)], -(w - 0.003), 0.0, "ext_sill", 0.003, along=(1, 0), seed=rnd.randrange(9999), back=True); u += w


def _stone(ctx, r, S, W, gs, ge):
    b = Buf("ext_stone_front", X.EXT); z0 = GRADE - 0.10
    X.ledgestone(b, S, -0.075, BAY1, z0, WT0, seed=11, ends=(True, False)); cap(b, S, -CAP, BAY1 - 0.056, 21)
    a, c = gs.ops[0][0] - X.MOULD - 0.10, gs.ops[0][1] + X.MOULD + 0.10      # up to the casing of the garage door
    X.ledgestone(b, gs, 16.11, a, z0, WT0, seed=12); cap(b, gs, 16.115, a, 22); X.ledgestone(b, gs, c, 23.075, z0, WT0, seed=13, ends=(False, True))
    for u0, u1 in split(c, 23 + CAP, [DOWN]): cap(b, gs, u0, u1, 23)      # notched around the downspout
    b.obj(ctx, r)
    b = Buf("ext_stone_sides", X.EXT)
    X.ledgestone(b, W, -11.875, 0.075, z0, WT0, seed=14, ends=(False, True), cell=0.072); cap(b, W, -11.90, CAP, 24); X.ledgestone(b, ge, 1.125, 8.475, z0, WT0, seed=15, ends=(True, False), cell=0.072); cap(b, ge, 1.2 - CAP, 8.50, 25); b.obj(ctx, r)


# ------------------------------------------------------------------ equipment on the walls and beside them
def _utilities(ctx, r, W, N, E, G):
    b = Buf("ext_equipment", X.EXT); m = "ext_meter"
    # electric meter on the garage side: mounting board, socket box, glass meter, conduit into the ground
    y, z, d = 2.55, 1.42, SIDING + 0.004; G.box(b, y - 0.16, y + 0.16, z - 0.36, z + 0.30, SHEATH, d + 0.012, T, seed=700); d += 0.012
    G.box(b, y - 0.105, y + 0.105, z - 0.27, z + 0.17, d, d + 0.108, m, 0.006); G.box(b, y - 0.112, y + 0.112, z + 0.165, z + 0.176, d, d + 0.122, m, 0.003); G.box(b, y - 0.098, y + 0.098, z - 0.262, z - 0.085, d + 0.106, d + 0.1115, m, 0.002)
    Q = lambda u, dd, zz: G.p(u, dd, zz); M = frame(Q(y, d + 0.108, z + 0.045), G.tv, X.Z, G.n)
    b.lathe([(0.088, 0.0), (0.088, 0.010), (0.082, 0.014), (0.080, 0.018)], "ext_flashing", M, 36); b.lathe([(0.076, 0.012), (0.076, 0.070), (0.070, 0.084), (0.050, 0.090), (0, 0.091)], "glass_thin", M, 36); b.lathe([(0.070, 0.010), (0.070, 0.046), (0, 0.046)], "plastic_white", M, 32)
    b.box((-0.042, 0.004, 0.0465), (0.042, 0.032, 0.0475), "screen_black", 0, M=M); b.box((-0.034, -0.040, 0.0465), (0.034, -0.014, 0.0475), "ext_meter", 0, M=M); b.lathe([(0.007, 0), (0.007, 0.004), (0, 0.005)], "metal_brass_aged", frame(Q(y + 0.06, d + 0.1115, z - 0.24), G.tv, X.Z, G.n), 12)
    b.lathe([(0.030, 0), (0.030, z - 0.27 - GRADE + 0.15)], m, Matrix.Translation(Q(y - 0.03, d + 0.055, GRADE - 0.15)), 20)
    for zz in (0.10, 0.80): G.box(b, y - 0.085, y + 0.025, zz, zz + 0.022, SHEATH, d + 0.090, "ext_galv", 0.001)
    # telecom box and disconnect of the condenser
    G.box(b, y + 0.52, y + 0.80, 0.86, 1.22, SIDING, SIDING + 0.085, m, 0.010); G.box(b, y + 0.525, y + 0.795, 0.865, 1.215, SIDING + 0.085, SIDING + 0.097, m, 0.006); G.box(b, 6.62, 6.75, 0.86, 1.10, SIDING, SIDING + 0.095, m, 0.004); G.box(b, 6.612, 6.758, 1.092, 1.104, SIDING, SIDING + 0.108, m, 0.002)
    b.tube([Q(6.685, SIDING + 0.05, 0.86), Q(6.685, SIDING + 0.05, 0.62), Q(6.72, SIDING + 0.16, 0.36), Q(6.86, SIDING + 0.33, 0.30)], 0.0115, "ext_pipe", 10, up=(0.3, 0.9, 0.1))
    _condenser(ctx, r, b, (23.76, 7.20, GRADE + 0.055))
    G.box(b, 7.42, 7.50, GRADE + 0.30, 0.44, 0.085, 0.215, "ext_ac", 0.008)                                                             # line set cover up to the stone cap
    for dz, rr, q in ((0.0, 0.021, "ext_pipe"), (0.06, 0.0055, "copper")): b.tube([Q(7.46, 0.16, -0.10 + dz), Q(7.46, 0.30, -0.12 + dz), Q(7.40, 0.40, -0.16 + dz)], rr, q, 12, up=(0, 1, 0.2))
    # dryer vent between porch and garage, fireplace vent high on the living room wall (behind the garage line)
    y, z = 0.52, 0.62; E.box(b, y - 0.10, y + 0.10, z - 0.10, z + 0.10, SHEATH, SIDING + 0.012, T, 0.003); X.prism(b, E.p(y - 0.078, 0, 0), E.n, X.Z, X.neg(E.tv), [(SIDING + 0.012, z - 0.070), (SIDING + 0.075, z - 0.070), (SIDING + 0.075, z - 0.010), (SIDING + 0.020, z + 0.078), (SIDING + 0.012, z + 0.078)], -0.156, 0, "plastic_white", 0.004, back=True)
    for i in range(3): E.box(b, y - 0.066, y + 0.066, z - 0.062 + i * 0.020, z - 0.0445 + i * 0.020, SIDING + 0.075, SIDING + 0.079, "plastic_white", 0.001)
    y, z = 9.36, 2.95; E.box(b, y - 0.19, y + 0.19, z - 0.19, z + 0.19, SHEATH, SIDING + 0.012, T, 0.003); E.box(b, y - 0.165, y + 0.165, z - 0.165, z + 0.165, SIDING + 0.012, SIDING + 0.018, "ext_metal_black", 0.002); E.box(b, y - 0.135, y + 0.135, z - 0.135, z + 0.135, SIDING + 0.075, SIDING + 0.175, "ext_metal_black", 0.004); E.box(b, y - 0.115, y + 0.115, z - 0.115, z + 0.115, SIDING + 0.018, SIDING + 0.075, "ext_dark", 0)
    for i in range(6): E.box(b, y - 0.150, y + 0.150, z - 0.125 + i * 0.048, z - 0.118 + i * 0.048, SIDING + 0.02, SIDING + 0.19, "ext_metal_black", 0.001)
    b.obj(ctx, r); ctx.fx("fireplace_vent_outlet", {"fx": "vent_outlet"}, E.p(y, SIDING + 0.20, z), r)["room"] = X.EXT
    # exterior receptacles with bubble covers
    b = Buf("ext_outlets", X.EXT)
    for F, u, z in ((N, -9.72, 0.42), (N, -15.35, 0.42)): F.box(b, u - 0.052, u + 0.052, z - 0.075, z + 0.075, SHEATH, SIDING + 0.010, T, 0.003); F.box(b, u - 0.037, u + 0.037, z - 0.058, z + 0.058, SIDING + 0.010, SIDING + 0.062, "plastic_grey", 0.010); F.box(b, u - 0.012, u + 0.012, z - 0.062, z - 0.052, SIDING + 0.04, SIDING + 0.066, "plastic_grey", 0.002)
    b.obj(ctx, r)
    hose_bib(ctx, r, W, -0.62, 0.16, "hose_bib_front", 0.125, stone=True); hose_bib(ctx, r, N, -5.42, 0.24, "hose_bib_back", SIDING)


def hose_bib(ctx, r, F, u, z, name, d, stone=False):
    """Brass sill cock with a red wheel. The wheel is a rotary joint, the outlet Empty is where the water leaves (behaviour hose_bib)."""
    b = Buf(name, X.EXT); br = "metal_brass_aged"
    if stone: F.box(b, u - 0.075, u + 0.075, z - 0.075, z + 0.075, 0.06, d + 0.006, "ext_bluestone", 0.004, seed=5)
    else: F.box(b, u - 0.07, u + 0.07, z - 0.07, z + 0.07, SHEATH, d + 0.010, T, 0.003, seed=6)
    d += 0.006 if stone else 0.010; A = frame(F.p(u, d, z), F.tv, X.Z, F.n)                          # local Z = out of the wall
    b.lathe([(0.030, 0), (0.030, 0.003), (0.027, 0.005), (0.0145, 0.006), (0.0135, 0.052)], br, A, 24); b.lathe([(0.019, 0.050), (0.021, 0.056), (0.021, 0.086), (0.018, 0.092), (0, 0.093)], br, A, 24)
    dn = X.norm(add((0.55, F.n), (-0.84, X.Z))); up = X.norm(add((0.55, F.n), (0.84, X.Z))); c = F.p(u, d + 0.070, z)
    def ax(p, a): t = F.tv; q = (a[1] * t[2] - a[2] * t[1], a[2] * t[0] - a[0] * t[2], a[0] * t[1] - a[1] * t[0]); return frame(p, t, q, a)
    b.lathe([(0.0125, 0.0), (0.0125, 0.034), (0.0150, 0.036), (0.0150, 0.054), (0.0135, 0.055), (0.0110, 0.055), (0.0105, 0.040), (0, 0.040)], br, ax(c, dn), 24); b.lathe([(0.0125, 0.010), (0.0125, 0.026), (0.0105, 0.030), (0.0045, 0.031), (0.0045, 0.052)], br, ax(c, up), 20); b.obj(ctx, r)
    w = Buf(name + "_wheel", X.EXT); o6 = []
    for i in range(48): a = 2 * math.pi * i / 48; rr = 0.0275 + 0.0022 * math.cos(6 * a); o6.append((rr * math.cos(a), rr * math.sin(a), 0.0))
    w.tube(o6, 0.0042, "ext_wheel_red", 8, closed=True); w.lathe([(0.008, -0.004), (0.008, 0.004), (0.005, 0.0055), (0, 0.006)], "ext_wheel_red", None, 16)
    for i in range(6): a = math.pi * i / 3; w.tube([(0.006 * math.cos(a), 0.006 * math.sin(a), 0), (0.027 * math.cos(a), 0.027 * math.sin(a), 0)], 0.0028, "ext_wheel_red", 6)
    o = w.obj(ctx, r); o.matrix_local = ax(add((1, c), (0.050, up)), up); o["id"] = name
    ctx.hs(o, {"joint": "rotary", "axis": "z", "min": 0, "max": 540, "name": "hose tap", "feel": "knob", "behavior": "hose_bib"}); ctx.col(o, (0.062, 0.062, 0.012))["room"] = X.EXT
    e = ctx.fx(name + "_outlet", {"fx": "water_outlet"}, (0, 0, 0), r); e.matrix_local = ax(add((1, c), (0.055, dn)), dn); e["id"] = name + "_outlet"; e["room"] = X.EXT


def _condenser(ctx, r, b, at):
    """Air conditioning condenser 74 x 74 x 86 cm on a pad: louvred sheet metal sides over the dark coil, corner posts, wire top grille, fan."""
    x, y, z = at; a, h, k = 0.37, 0.86, "ext_ac"; M = Matrix.Translation(at); B = lambda lo, hi, m=k, bev=0.003: b.box(lo, hi, m, bev, M=M)
    B((-0.46, -0.46, -0.12), (0.46, 0.46, 0.0), "ext_foundation", 0.008); B((-a + 0.03, -a + 0.03, 0.06), (a - 0.03, a - 0.03, h - 0.09), "ext_dark", 0)
    B((-a, -a, 0.02), (a, a, 0.075), k, 0.006); B((-a, -a, h - 0.105), (a, a, h - 0.03), k, 0.008)
    for sx in (-1, 1):
        for sy in (-1, 1): B((min(sx * a, sx * (a - 0.055)), min(sy * a, sy * (a - 0.055)), 0.07), (max(sx * a, sx * (a - 0.055)), max(sy * a, sy * (a - 0.055)), h - 0.10), k, 0.012)
    n = 25; g = (h - 0.18) / n
    for q in range(4):                                        # louvres
        R = M @ Matrix.Rotation(q * math.pi / 2, 4, "Z")
        for i in range(n):
            zz = 0.078 + i * g; pts = [(-a + 0.050, -a + 0.004, zz), (a - 0.050, -a + 0.004, zz), (a - 0.050, -a + 0.020, zz + g * 0.62), (-a + 0.050, -a + 0.020, zz + g * 0.62)]
            b.quad([tuple(R @ Vector(p)) for p in pts], tuple(R.to_3x3() @ Vector((0, -0.80, 0.6))), k, lambda p: (p[0] + p[1], p[2]))
        for u in (-0.105, 0.105): b.box((u - 0.004, -a + 0.001, 0.075), (u + 0.004, -a + 0.005, h - 0.105), k, 0.001, M=R)
    top = h - 0.028; O = lambda rr, zz, n=40: [(x + rr * math.cos(2 * math.pi * i / n), y + rr * math.sin(2 * math.pi * i / n), z + zz) for i in range(n)]
    ring = [(0.300, -0.030), (0.300, 0.004), (0.306, 0.010), (0.340, 0.010)]; b.lathe(ring[::-1], k, Matrix.Translation((x, y, z + top)), 40); b.poly((x, y, z + top), X.X, X.Y, X.Z, [(-a, -a), (a, -a), (a, a), (-a, a)], [[(0.32 * math.cos(2 * math.pi * i / 40), 0.32 * math.sin(2 * math.pi * i / 40)) for i in range(40)]], k)
    for i in range(1, 15): b.tube(O(0.020 * i + 0.014, top + 0.028 - 0.000225 * i * i, 36), 0.0019, "ext_metal_black", 5, closed=True)
    for i in range(8): t = math.pi * i / 4; b.tube([(x + rr * math.cos(t), y + rr * math.sin(t), z + zz) for rr, zz in ((0.03, top + 0.028), (0.16, top + 0.018), (0.315, top - 0.006))], 0.0026, "ext_metal_black", 6)
    b.quad([(x - 0.31, y - 0.31, z + h - 0.14), (x + 0.31, y - 0.31, z + h - 0.14), (x + 0.31, y + 0.31, z + h - 0.14), (x - 0.31, y + 0.31, z + h - 0.14)], X.Z, "ext_dark"); B((0.20, -a - 0.002, 0.60), (0.31, -a + 0.004, 0.68), "ext_flashing", 0.001)
    f = Buf("ac_fan", X.EXT); f.lathe([(0.055, -0.035), (0.055, 0.020), (0.045, 0.030), (0, 0.032)], "ext_metal_black", None, 20)
    for i in range(3):
        t = 2 * math.pi * i / 3; P = [(0.05, -0.05, -0.012), (0.27, -0.10, -0.030), (0.285, 0.06, 0.022), (0.05, 0.045, 0.012)]; c, s = math.cos(t), math.sin(t); P = [(p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]) for p in P]
        f.quad(P, (0, -0.2, 1), "ext_metal_black"); f.quad([(p[0], p[1], p[2] - 0.002) for p in P], (0, 0.2, -1), "ext_metal_black")
    o = f.obj(ctx, r); o.location = (x, y, z + h - 0.085); o["id"] = "ac_fan"
    col(ctx, r, (x - 0.46, y - 0.46, GRADE - 0.1), (x + 0.46, y + 0.46, z), X.EXT); col(ctx, r, (x - a, y - a, z), (x + a, y + a, z + h), X.EXT)


# ------------------------------------------------------------------ roller shades inside the window reveals
SHADES = {"win_study_s": (0.12, 0.12), "win_study_w": (0.16,), "win_powder": (0.46,), "win_laundry": (0.24,), "win_closet_s": (0.40,), "win_office_s1": (0.22,), "win_office_s2": (0.31,),
          "win_pbath_w": (0.34,), "win_hallbath_n": (0.44,), "win_kid_n": (0.34, 0.22), "win_loft_w": (0.14, 0.14, 0.17), "win_dormer": (0.26, 0.26)}       # how far each unit is drawn at rest (share of the height)
MULL, JAMB = 0.070, 0.002      # openings.py: width of the mullion between two units, inside face of the jambs

def _shades(ctx, house):
    """Cordless linen roller shades mounted inside the reveal, one per window unit, close to the glass, so curtains fit in front of them.
    The hem bar is a slide joint; the cloth belongs to it and app/src/behaviors/roller_shade.js keeps its upper edge at the roll."""
    r = X.root(ctx, "ext_shades"); x0, x1, _, z1 = cs.DORMER["window"]; walls = {w["id"]: w for w in house["walls"]}; side = {"s": "S", "n": "N", "w": "W", "e": "E"}
    ops = [o for o in house["openings"] if o["id"] in SHADES] + [{"id": "win_dormer", "wall": None, "from": x0, "to": x1, "sill": cs.DORMER["sill"], "head": z1, "units": 2}]
    for o in ops:
        w = walls.get(o["wall"]); F = Face(side[o["wall"][-1]], w["a"][1 if w["a"][1] == w["b"][1] else 0]) if w else Face("S", cs.DORMER["y0"] - 0.10)      # the dormer's front wall, as in roof.py
        a, b = sorted((F.u(o["from"]), F.u(o["to"]))); n = o.get("units", 1); g = (b - a - (n - 1) * MULL) / n; c = F.p((a + b) / 2, -0.5, 0); lv = w["level"] if w else "f3"
        room = next(q["id"] for q in house["rooms"] if q["level"] == lv and q["x"][0] < c[0] < q["x"][1] and (q["y"][0] < c[1] < q["y"][1] or not w))
        for i, share in enumerate(SHADES[o["id"]]): _shade(ctx, r, F, a + i * (g + MULL) + JAMB, a + i * (g + MULL) + g - JAMB, o["sill"] + 0.045, o["head"] - JAMB, share, room, f"shade_{o['id'][4:]}" + (f"_{i + 1}" if n > 1 else ""))
    return r


def _shade(ctx, r, F, u0, u1, z0, z1, share, room, name):
    """One shade between the jambs u0..u1, from the stool z0 to the head board z1. F: outside face of the wall, so the room lies at negative d."""
    H = z1 - z0; D = share * H; full = H - 0.034 - 0.032; R0, T = 0.0160, 0.00050; rad = math.sqrt(R0 * R0 + T * (full + 0.25 - D) / math.pi); d = -0.0705; zc = z1 - 0.034; k = "ext_shade"      # rad: roll with the cloth that is still on it
    b = Buf(name, room); M = frame(F.p(u0 + 0.012, d, zc), X.Z, F.n, F.tv); L = u1 - u0 - 0.024
    b.lathe([(0, 0), (rad - 0.0004, 0), (rad, 0.0004), (rad, L - 0.0004), (rad - 0.0004, L), (0, L)], k, M, 28)
    for u, s in ((u0, 1), (u1, -1)):                          # steel bracket with an axle, screwed to the head board
        e = sorted((u, u + s * 0.0022)); F.box(b, *e, zc - 0.022, z1, d - 0.021, d + 0.021, "plastic_white", 0.0008, skip=""); e = sorted((u, u + s * 0.024)); F.box(b, *e, z1 - 0.0022, z1, d - 0.021, d + 0.021, "plastic_white", 0.0006, skip="")
        e = sorted((u + s * 0.002, u + s * 0.0125)); F.box(b, *e, zc - 0.006, zc + 0.006, d - 0.006, d + 0.006, "plastic_grey", 0.002, skip="")
    b.obj(ctx, r)
    h = Buf(name + "_hem", room); w = (u1 - u0) / 2 - 0.0155        # local axes: x along the wall, y into the room, z up; origin in the middle of the hem's upper edge
    for y, n in ((0.0003, X.Y), (-0.0003, (0, -1, 0))): h.face([(-w, y, 0), (w, y, 0), (w, y, D), (-w, y, D)], n, [(-w, 0), (w, 0), (w, D), (-w, D)], k)
    h.box((-w, -0.0052, -0.0300), (w, 0.0052, 0.0), k, 0.0035, "x")
    for s in (-1, 1): h.box((min(s * w, s * (w + 0.0022)), -0.0058, -0.0306), (max(s * w, s * (w + 0.0022)), 0.0058, 0.0004), "plastic_white", 0.0010)
    o = h.obj(ctx, r); o.matrix_local = frame(F.p((u0 + u1) / 2, d + rad - 0.0006, zc - D), F.tv, X.neg(F.n), X.Z); o["id"] = name
    ctx.hs(o, {"joint": "slide", "axis": "-z", "min": -round(D - 0.030, 4), "max": round(full - D, 4), "name": "window shade", "feel": "generic", "mass": 0.7, "friction": 3.5, "damping": 9, "hand": 30, "latch": False, "behavior": "roller_shade", "drop": round(D, 4)})
    ctx.col(o, (2 * w, 0.012, 0.034), (0, 0, -0.015))["room"] = room


# ------------------------------------------------------------------ garage inside: what interior.py does not have
def _garage_inside(ctx, r, house):
    """Finished drywall joints (vertical and butt joints, ceiling, corner fillets), the concrete stem wall under the drywall, a rubber wheel stop.
    interior.garage() owns drywall, slab, steps, lights and devices; everything here lies 0.5 mm to 12 mm in front of its surfaces,
    except the grey sealant 5 mm down in the control joints of its slab (x 18.30 and 20.65, y 4.80)."""
    b = Buf("garage_joints", X.GARAGE); J = "ext_joint"; w = 0.24; t = 0.0006; x0, x1, y0, y1, z0, z1 = 16.10, 22.90, 1.30, 8.30, -0.40, 2.75; curb = z0 + 0.13; rnd = random.Random(4)
    G = [cs.Seg(X.GARAGE, a, c, z0, z1, house) for a, c in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
    def strip(P, n, a, c, wide):
        """Feathered joint: flat middle, both edges falling to the board. P(s, across, out) -> point."""
        k = max(1, math.ceil((c - a) / 0.6)); o = [rnd.uniform(-0.012, 0.012) for _ in range(k + 1)]
        for i in range(k):
            s0, s1 = a + (c - a) * i / k, a + (c - a) * (i + 1) / k
            for q0, q1, h0, h1 in ((-wide / 2, -wide * 0.16, 0.0002, t), (-wide * 0.16, wide * 0.16, t, t), (wide * 0.16, wide / 2, t, 0.0002)):
                b.quad([P(s0, q0 + o[i] * (abs(q0) > wide * 0.4), h0), P(s1, q0 + o[i + 1] * (abs(q0) > wide * 0.4), h0), P(s1, q1 + o[i + 1] * (abs(q1) > wide * 0.4), h1), P(s0, q1 + o[i] * (abs(q1) > wide * 0.4), h1)], n, J, lambda p: (p[0] + p[1], p[2]))
    for s in G:
        n = (*s.n, 0.0); jy = z0 + 0.13 + 1.31
        for z in (jy,):
            for a, c in s.free(z, 0.11, False): strip(lambda u, q, h: s.at(u, z + q, h), n, a, c, w)
        u = 1.22
        while u < s.len - 0.3:
            seg = [(curb, z1)]
            for a, c, lo, hi, _ in s.ops:
                if a - 0.11 - w / 2 < u < c + 0.11 + w / 2: seg = [q for p in seg for q in ((p[0], min(p[1], lo - 0.10)), (max(p[0], hi + 0.11), p[1])) if q[1] - q[0] > 0.1]
            for a, c in seg: strip(lambda v, q, h: s.at(u + q, v, h), n, a, c, w)
            u += 2.44 if rnd.random() < 0.7 else 1.22
        strip(lambda u, q, h: s.at(u, z1 - 0.06 + q, h), n, 0.0, s.len, 0.12)
        for a, c in s.free(z0 + 0.05, 0.10, False):           # stem wall, 12 mm proud
            if c - a > 0.03:
                P = lambda u, z, d: s.at(u, z, d); b.face([P(a, z0, 0.012), P(c, z0, 0.012), P(c, curb - 0.006, 0.012), P(a, curb - 0.006, 0.012)], n, [(a, 0), (c, 0), (c, 0.12), (a, 0.12)], "ext_foundation"); b.face([P(a, curb - 0.006, 0.012), P(c, curb - 0.006, 0.012), P(c, curb, 0.0), P(a, curb, 0.0)], X.Z, [(a, 0.12), (c, 0.12), (c, 0.14), (a, 0.14)], "ext_foundation")
    zs = z0 - 0.005                                       # sealant: the joint is 12 mm wide at this depth
    for x in (18.30, 20.65): b.quad([(x - 0.006, y0, zs), (x + 0.006, y0, zs), (x + 0.006, y1, zs), (x - 0.006, y1, zs)], X.Z, "ext_dark")
    b.quad([(x0, 4.794, zs), (x1, 4.794, zs), (x1, 4.806, zs), (x0, 4.806, zs)], X.Z, "ext_dark")
    down = (0, 0, -1)
    for y in (y0 + 1.22, y0 + 2.44, y0 + 3.66, y0 + 4.88, y0 + 6.10): strip(lambda u, q, h: (u, y + q, z1 - h), down, x0, x1, w)
    b.obj(ctx, r)
