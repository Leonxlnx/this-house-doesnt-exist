"""House roof: main gable, front cross-gable, dormer, skylights, garage roof, with every shingle, soffits, fascia, gutters and vents.

build(ctx, house) returns [root] with obj["room"] = "ext_house". The porch roof is in porch.py, wall cladding in exterior.py.
Openings kept free for the loft: the dormer (json x range, z 7.35 to about 8.62, reaching back to y 3.10) and both skylight wells.
"""
import math, os, random, sys
import bpy
from mathutils import Matrix, Vector

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import ext_common as X  # noqa: E402
from ext_common import Buf, Face, Plane, add, col, frame  # noqa: E402

C = 1 / math.sqrt(1 + X.K ** 2); GC = 1 / math.sqrt(1 + X.GK ** 2); C1 = 1 / math.sqrt(2)
EDGE = 0.030                  # shingles stick out this far over the rake boards
GAP = 0.060                   # exposed valley metal on each side, measured level
RB = 0.0202                   # thickness of a rake board and a hair

# dormer, from the clear opening in house.json
DWALL, DOVER, DFRONT, DDROP = 0.12, 0.18, 0.20, 0.14
DY = X.cs.DORMER["y0"] - 0.20  # outside of the dormer's front wall; the loft side is common_shell.DORMER
DWIN = (X.cs.DORMER["x"][0] + 0.10, X.cs.DORMER["x"][1] - 0.10)     # window opening, as interior.loft() leaves it


def gable_planes(y_s, y_n, k):
    """South and north slope of a gable roof along X. South: u = x. North: u = -x. s = 0 at the eaves."""
    c = 1 / math.sqrt(1 + k * k)
    return lambda zf: (Plane((0, y_s, zf(y_s)), (1, 0, 0), (0, c, c * k)), Plane((0, y_n, zf(y_n)), (-1, 0, 0), (0, -c, c * k)))


class Dormer:
    def __init__(self, house):
        o = next(q for q in house["roofOpenings"] if q["type"] == "dormer")
        self.x0, self.x1, self.sill, self.head = *o["x"], o["sill"], o["head"]
        self.cx = (self.x0 + self.x1) / 2; self.hw = (self.x1 - self.x0) / 2 + DWALL           # half width to the outside face
        self.half = self.hw + DOVER; self.zr = self.head + 0.11 + DDROP + self.hw * X.K         # half width at the eave, ridge height
        self.ye = X.RY - (X.RZ - self.z(self.half)) / X.K; self.yr = X.RY - (X.RZ - self.zr) / X.K   # where eave and ridge meet the main roof
        self.yf = DY - DFRONT
    def z(self, dx): return self.zr - X.K * abs(dx)
    def valley(self, y): return (self.zr - X.main_z(y)) / X.K
    def hole(self, y):
        """Level range without main-roof shingles at y."""
        if y < DY - 0.02 or y > self.yr: return None
        h = self.hw + 0.012 if y < self.ye else self.valley(y) + GAP
        return (self.cx - h, self.cx + h) if h > 0 else None


def minus(spans, hole):
    if not hole: return spans
    return [q for a, b in spans for q in ((a, min(b, hole[0])), (max(a, hole[1]), b)) if q[1] - q[0] > 1e-3]


def build(ctx, house):
    r = X.root(ctx, "ext_roof"); D = Dormer(house); sky = [o for o in house["roofOpenings"] if o["type"] == "skylight"]
    S, N = gable_planes(X.Y_S, X.Y_N, X.K)(X.main_z); GS, GN = gable_planes(X.GY_S, X.GY_N, X.GK)(X.garage_z)
    CW = Plane((X.X_W, 0, X.CZ - X.CHW), (0, -1, 0), (C1, 0, C1)); CE = Plane((X.CX + X.CHW, 0, X.CZ - X.CHW), (0, 1, 0), (-C1, 0, C1))
    _shingles(ctx, r, D, sky, S, N, CW, CE, GS, GN)
    _decks(ctx, r, D, sky, S, N, CW, CE, GS, GN)
    _edges(ctx, r, S, N, CW, CE, GS, GN)
    _gutters(ctx, r)
    _dormer(ctx, r, D, S, house)
    for i, o in enumerate(sky): _skylight(ctx, r, N, o, i)
    _vents(ctx, r, S, N, GN)
    _colliders(ctx, r, D)
    return [r]


# ------------------------------------------------------------------ shingles
def _shingles(ctx, r, D, sky, S, N, CW, CE, GS, GN):
    top = (X.RY - X.Y_S) / C; ys = lambda s: X.Y_S + s * C; lo, hi = X.X_W - EDGE, X.X_E + EDGE
    def south(s):
        y = ys(s); h = X.valley_half(y)
        sp = [(lo, hi)] if h <= 0 else [q for q in ((lo, X.CX - h - GAP), (X.CX + h + GAP, hi)) if q[1] - q[0] > 1e-3]
        return minus(sp, D.hole(y))
    b = Buf("roof_main_south", X.EXT); X.shingles(b, S, -0.016, top - 0.012, south, seed=101); _done(b, ctx, r)
    sn = lambda y: (X.Y_N - y) / C
    H = [(-o["x"][1] - 0.075, -o["x"][0] + 0.075, sn(o["yRange"][1]) - 0.075, sn(o["yRange"][0]) + 0.075) for o in sky]
    b = Buf("roof_main_north", X.EXT); X.shingles(b, N, -0.016, top - 0.012, lambda s: [(-hi, -lo)], H, seed=102); _done(b, ctx, r)

    b = Buf("roof_front_gable", X.EXT); front = X.Y_S - EDGE
    yv = lambda s: X.RY - (X.RZ - (X.CZ - X.CHW + s * C1)) / X.K          # valley: y at slope distance s
    X.shingles(b, CW, 0.02, X.CHW / C1 - 0.008, lambda s: [(-(yv(s) - GAP), -front)] if yv(s) - GAP > front else [], seed=103)
    X.shingles(b, CE, 0.02, X.CHW / C1 - 0.008, lambda s: [(front, yv(s) - GAP)] if yv(s) - GAP > front else [], seed=104)
    X.ridge(b, (X.CX, front, X.CZ), (X.CX, X.Y_CROSS + 0.10, X.CZ), 1.0, seed=111)
    w = 0.16; dx, dy = X.CHW, X.Y_CROSS - X.Y_S; m = "ext_metal_black"      # open valleys in coated steel, a strip on both roofs that ends at their edges
    for sx, n in ((1, CW.n), (-1, CE.n)):
        x = lambda q: X.CX - sx * (X.CHW - q); on_main = lambda q, y: (x(q), y, X.main_z(y) + 0.004); on_cross = lambda q, y: (x(q), y, X.cross_z(x(q)) + 0.004)      # q: level distance from the eave corner
        a = [on_main(0, X.Y_S), on_main(0, X.Y_S + w * dy / dx)] if sx > 0 else [on_main(0, X.Y_S), on_main(-w, X.Y_S)]                                                    # the west valley starts at the rake
        b.quad([*a, on_main(dx - w, X.Y_CROSS), on_main(dx, X.Y_CROSS)], S.n, m); b.quad([on_cross(0, X.Y_S), on_cross(w * dx / dy, X.Y_S), on_cross(dx, X.Y_CROSS - w), on_cross(dx, X.Y_CROSS)], n, m)
    _done(b, ctx, r)

    b = Buf("roof_ridge", X.EXT); X.ridge(b, (hi, X.RY, X.RZ), (lo, X.RY, X.RZ), X.K, lift=0.026, seed=112); _done(b, ctx, r)

    gt = (X.GY - X.GY_S) / GC; x0, x1 = 16 + X.SIDING, X.GX_E + EDGE; b = Buf("roof_garage", X.EXT)
    X.shingles(b, GS, -0.016, gt - 0.010, lambda s: [(x0, x1)], seed=105); X.shingles(b, GN, -0.016, gt - 0.010, lambda s: [(-x1, -x0)], seed=106)
    X.ridge(b, (x1, X.GY, X.GZ), (x0, X.GY, X.GZ), X.GK, seed=113)
    rr = random.Random(9)                                                  # stepped wall flashing against the house
    for y0, y1, sg in ((X.GY_S, X.GY, 1), (X.GY_N, X.GY, -1)):
        n = round(abs(y1 - y0) / (X.SH * GC)); d = (y1 - y0) / n
        for i in range(n):
            ya, yb = y0 + i * d, y0 + (i + 1.12) * d; za = X.garage_z(ya); zt = X.garage_z(ya + d) + 0.105 + rr.uniform(-0.003, 0.003); k = 0.0009 * (i % 2)
            b.quad([(16 + X.SIDING + 0.002 + k, ya, za), (16 + X.SIDING + 0.002 + k, yb, X.garage_z(yb) if (yb - X.GY) * sg < 0 else X.GZ), (16 + X.SIDING + 0.002 + k, yb, zt), (16 + X.SIDING + 0.002 + k, ya, zt)], (1, 0, 0), "ext_metal_black")
    _done(b, ctx, r)


def _done(b, ctx, r):
    o = b.obj(ctx, r)
    if o: o["lm_planar"] = 1          # hint for the lightmap pass: thousands of tiny steps, project them as one sheet
    return o


# ------------------------------------------------------------------ deck slabs (light-tight, with the loft openings)
def _decks(ctx, r, D, sky, S, N, CW, CE, GS, GN):
    b = Buf("roof_deck", X.EXT); top = (X.RY - X.Y_S) / C
    def slab(P, outline, holes):
        b.poly(P.p(0, 0, -0.0005), P.eu, P.es, P.n, outline, holes, "ext_shingle"); b.poly(P.p(0, 0, -0.013), P.eu, P.es, tuple(-c for c in P.n), outline, holes, "ext_dark")
        for h in holes:
            for (u0, s0), (u1, s1) in zip(h, h[1:] + h[:1]):
                m = add((sum(q[0] for q in h) / len(h) - (u0 + u1) / 2, P.eu), (sum(q[1] for q in h) / len(h) - (s0 + s1) / 2, P.es))
                b.quad([P.p(u0, s0), P.p(u1, s1), P.p(u1, s1, -0.013), P.p(u0, s0, -0.013)], X.norm(m), "ext_dark")
    ss = lambda y: (y - X.Y_S) / C; sn = lambda y: (X.Y_N - y) / C; box = lambda a, b_, c, d: [(a, c), (b_, c), (b_, d), (a, d)]
    slab(S, box(X.X_W, X.X_E, 0, top), [box(D.x0, D.x1, ss(DY + 0.10), ss(3.10))])
    q = 0.013; slab(N, box(-X.X_E, -X.X_W, 0, top), [box(-o["x"][1] - q, -o["x"][0] + q, sn(o["yRange"][1]) - q, sn(o["yRange"][0]) + q) for o in sky])
    L = X.CHW / C1; slab(CW, [(-X.Y_S, 0), (-X.Y_S, L), (-X.Y_CROSS, L)], []); slab(CE, [(X.Y_S, 0), (X.Y_CROSS, L), (X.Y_S, L)], [])
    gt = (X.GY - X.GY_S) / GC; slab(GS, box(16.02, X.GX_E, 0, gt), []); slab(GN, box(-X.GX_E, -16.02, 0, gt), [])
    b.obj(ctx, r)


# ------------------------------------------------------------------ fascia, rake boards, soffits, drip edge
def _rake(b, F, d1, ya, yb, zf, drop, seed=0, corner=0):
    """Rake board, shadow board and drip edge on the plane d = d1 of face F, between the coordinates ya < yb of the slope zf.
    corner: at ya it meets another rake (1: runs past it, 2: butts against it)."""
    q = lambda a, dz: (F.u(a), zf(a) + dz)
    y0, y1, y2 = ((ya, ya, ya), (ya, ya - 0.018, ya - 0.022), (ya + 0.0205, ya + 0.0003, ya - 0.0177))[corner]
    X.plank(b, F, [q(y0, -drop - 0.012), q(yb, -drop - 0.012), q(yb, -0.003), q(y0, -0.003)], d1 - 0.020, d1, seed=seed, back=True)
    X.plank(b, F, [q(y1, -0.082), q(yb, -0.082), q(yb, -0.002), q(y1, -0.002)], d1, d1 + 0.018, seed=seed + 1)
    X.plank(b, F, [q(y2, -0.034), q(yb, -0.034), q(yb, 0.004), q(y2, 0.004)], d1 + 0.018, d1 + 0.022, "ext_metal_black", 0.0008)


def _edges(ctx, r, S, N, CW, CE, GS, GN):
    t, W, E, Fs = "ext_trim", Face("W", 0), Face("E", 0), Face("S", 0); b = Buf("roof_trim", X.EXT); zS = X.main_z(X.Y_S)
    # level fascias with the drip edge behind the gutters
    def fascia(x0, x1, y, out, z, drop, seed, west=0.0):
        """Boards butt against the inner side of the rake boards: always at the east end, with west=RB at the west end too."""
        xa, xb = x0 + west, x1 - RB; n = max(1, math.ceil((xb - xa) / 4.9)); g = (xb - xa) / n; y2 = y - out * 0.020
        for i in range(n): b.box((xa + i * g + 0.0005, min(y, y2), z - drop - 0.012), (xa + (i + 1) * g - 0.0005, max(y, y2), z - 0.004), t, 0.002, seed=seed + i)
        b.box((x0, min(y, y + out * 0.003), z - 0.042), (x1, max(y, y + out * 0.003), z + 0.001), "ext_metal_black", 0.0008)
        b.box((x0, min(y, y + out * 0.014), z - 0.001), (x1, max(y, y + out * 0.014), z + 0.0008), "ext_metal_black", 0)
    fascia(X.CX + X.CHW, X.X_E, X.Y_S, -1, zS, X.DROP, 20); fascia(X.X_W, X.X_E, X.Y_N, 1, zS, X.DROP, 30, RB)
    fascia(16 + X.SIDING, X.GX_E, X.GY_S, -1, X.garage_z(X.GY_S), X.GDROP, 40); fascia(16 + X.SIDING, X.GX_E, X.GY_N, 1, X.garage_z(X.GY_N), X.GDROP, 50)
    # rakes
    for F, d in ((W, -X.X_W), (E, X.X_E)): _rake(b, F, d, X.Y_S, X.RY, X.main_z, X.DROP, seed=60, corner=F is W); _rake(b, F, d, X.RY, X.Y_N, X.main_z, X.DROP, seed=62)
    _rake(b, Fs, -X.Y_S, X.X_W, X.CX, X.cross_z, X.DROP, seed=64, corner=2); _rake(b, Fs, -X.Y_S, X.CX, X.CX + X.CHW, X.cross_z, X.DROP, seed=66)
    _rake(b, E, X.GX_E, X.GY_S, X.GY, X.garage_z, X.GDROP, seed=68); _rake(b, E, X.GX_E, X.GY, X.GY_N, X.garage_z, X.GDROP, seed=70)
    # soffits: boarded eaves with a vent strip, plain panels along the rakes
    iw = 0.086; h = X.DROP * C; y_in = -iw; dy = h * C * X.K; s0, s1 = (0.02 - dy) / C, (y_in - X.Y_S - dy) / C; ys = lambda s: X.Y_S + dy + s * C       # the underside is shifted by dy
    xv = lambda s: max(X.valley_half(ys(s)), 0)
    X.boards(b, S.flipped(h), s0, s1, lambda s: [(X.CX + xv(s), X.X_E - 0.02)], mat=t, seed=80, vent=((s0 + s1) / 2,))
    X.boards(b, S.flipped(h), s0, s1, lambda s: [(-iw, X.CX - xv(s))] if X.CX - xv(s) > -iw + 1e-3 else [], mat=t, seed=81)
    X.boards(b, N.flipped(h), s0, s1, lambda s: [(-X.X_E + 0.02, -X.X_W - 0.02)], mat=t, seed=82, vent=((s0 + s1) / 2,))
    dn = lambda P: tuple(-c for c in P.n)
    for x0, x1 in ((X.X_W + 0.02, -iw), (16 + iw, X.X_E - 0.02)):
        for P, ya in ((S, X.Y_S if x0 < 0 else y_in), (N, 11.8 - y_in)):
            b.quad([(x0, ya, X.main_z(ya) - X.DROP), (x1, ya, X.main_z(ya) - X.DROP), (x1, X.RY, X.RZ - X.DROP), (x0, X.RY, X.RZ - X.DROP)], dn(P), t)
    ya, yb = X.Y_S + 0.02, y_in; z = lambda x: X.cross_z(x) - X.DROP
    for P, sg in ((CW, -1), (CE, 1)):
        xa, xb = X.CX + sg * X.valley_half(ya), X.CX + sg * X.valley_half(yb)
        b.quad([(xa, ya, z(xa)), (X.CX, ya, z(X.CX)), (X.CX, yb, z(X.CX)), (xb, yb, z(xb))], dn(P), t)
    gh = X.GDROP * GC; dy = gh * GC * X.GK; g0, g1 = (0.02 - dy) / GC, (1.2 - iw - X.GY_S - dy) / GC
    X.boards(b, GS.flipped(gh), g0, g1, lambda s: [(16 + iw, X.GX_E - 0.02)], mat=t, seed=83, vent=((g0 + g1) / 2,)); X.boards(b, GN.flipped(gh), g0, g1, lambda s: [(-X.GX_E + 0.02, -16 - iw)], mat=t, seed=84, vent=((g0 + g1) / 2,))
    for P, ya in ((GS, 1.2 - iw), (GN, 8.4 + iw)):
        b.quad([(23 + iw, ya, X.garage_z(ya) - X.GDROP), (X.GX_E - 0.02, ya, X.garage_z(ya) - X.GDROP), (X.GX_E - 0.02, X.GY, X.GZ - X.GDROP), (23 + iw, X.GY, X.GZ - X.GDROP)], dn(P), t)
    b.obj(ctx, r)


# ------------------------------------------------------------------ gutters and downspouts
def _gutters(ctx, r):
    b = Buf("roof_gutters", X.EXT); m = "ext_metal_black"; zS = X.main_z(X.Y_S) - 0.012; zG = X.garage_z(X.GY_S) - 0.012; off = X.SIDING + 0.030
    X.gutter(b, (X.CX + X.CHW + 0.03, X.Y_S - 0.003, zS), (X.X_E - 0.005, X.Y_S - 0.003, zS), (0, -1, 0)); X.gutter(b, (X.X_W + 0.005, X.Y_N + 0.003, zS), (X.X_E - 0.005, X.Y_N + 0.003, zS), (0, 1, 0))
    X.gutter(b, (16 + X.TRIM + 0.004, X.GY_S - 0.003, zG), (X.GX_E - 0.005, X.GY_S - 0.003, zG), (0, -1, 0)); X.gutter(b, (16 + X.TRIM + 0.004, X.GY_N + 0.003, zG), (X.GX_E - 0.005, X.GY_N + 0.003, zG), (0, 1, 0))
    def leader(x, eave, wall, out, z_top, z_wall, z_end, straps, block=True):
        """Gutter outlet, two elbows to the wall, straight run, kick-out at the foot."""
        y0 = eave + out * 0.036; y1 = wall + out * off; zb = z_top - 0.083
        b.box((x - 0.045, y0 - 0.031, zb - 0.012), (x + 0.045, y0 + 0.031, zb + 0.002), m, 0.001)
        X.downspout(b, [(x, y0, zb), (x, y0, zb - 0.055), (x, y1, z_wall), (x, y1, z_end + 0.10), (x, y1 + out * 0.13, z_end)], (1, 0, 0), (0, out, 0), ())
        for z in straps:
            M = frame((x, y1, z), (1, 0, 0), (0, out, 0), X.Z); b.box((-0.041, 0.0240, -0.013), (0.041, 0.0268, 0.013), m, 0.0006, M=M)
            for s in (-1, 1): b.box((min(s * 0.0382, s * 0.0408), -0.029, -0.013), (max(s * 0.0382, s * 0.0408), 0.0266, 0.013), m, 0.0006, M=M); b.box((min(s * 0.040, s * 0.066), -0.0295, -0.013), (max(s * 0.040, s * 0.066), -0.0272, 0.013), m, 0.0006, M=M)
        if block:                                             # concrete splash block, open to the lawn
            M = frame((x, y1 + out * 0.09, z_end - 0.055), (1, 0, 0), (0, out, 0), X.Z) @ Matrix.Rotation(math.radians(-3), 4, "X")
            b.box((-0.14, 0, -0.03), (0.14, 0.56, 0.012), "ext_foundation", 0.006, M=M, seed=int(x * 7))
            for s in (-1, 1): b.box((min(s * 0.105, s * 0.14), 0, 0.010), (max(s * 0.105, s * 0.14), 0.56, 0.048), "ext_foundation", 0.006, M=M, seed=3)
            b.box((-0.106, 0, 0.010), (0.106, 0.03, 0.048), "ext_foundation", 0.006, M=M, seed=4)
    # front: drops onto the porch roof beside the corner board. Back: both corners. Garage: outer corners
    leader(15.89, X.Y_S, 0, -1, zS, 5.34, X.porch_z(-0.30) + 0.075, (5.10, 3.95), False)
    for x in (0.22, 15.80): leader(x, X.Y_N, 11.8, 1, zS, 5.34, -0.20, (5.10, 3.10, 0.75))
    leader(22.86, X.GY_S, 1.2, -1, zG, 2.32, -0.38, (2.15, 0.45)); leader(22.86, X.GY_N, 8.4, 1, zG, 2.32, -0.38, (2.15, 0.45))
    b.obj(ctx, r)


# ------------------------------------------------------------------ dormer
def _dormer(ctx, r, D, S, house):
    b = Buf("roof_dormer", X.EXT); t = "ext_trim"; F = Face("S", DY + 0.10); cx = D.cx
    ze = D.z(D.half); soff = lambda x: D.z(x - cx) - DDROP; zc = D.z(D.hw) - DDROP; low = X.main_z(DY) - 0.03
    # front: flat trim around a real window of the openings module (two double-hung units)
    a0, a1, w0, w1 = *DWIN, D.sill, D.head; i = X.MOULD - 0.015
    X.sheath(b, F, [(cx - D.hw, low), (cx + D.hw, low), (cx + D.hw, zc), (cx, soff(cx)), (cx - D.hw, zc)], [(a0 - 0.016, a1 + 0.016, w0 - 0.016, w1 + 0.016)])
    for u0, u1, z0, z1 in ((cx - D.hw - 0.028, a0 - i, low, zc), (a1 + i, cx + D.hw + 0.028, low, zc), (a0 - i, a1 + i, w1 + i, zc), (a0 - i, a1 + i, low, w0 - 0.022)): F.box(b, u0, u1, z0, z1, X.SHEATH, X.TRIM - 0.004, t, seed=int(u0 * 40 + z0 * 7))
    from shell import openings                              # a wall of its own for the dormer, so the opening knows where it stands
    hs = {**house, "walls": house["walls"] + [{"id": "dormer_s", "level": "f3", "kind": "ext", "a": [D.x0, DY + 0.10], "b": [D.x1, DY + 0.10]}], "rooms": [{**q, "y": [DY + 0.10, q["y"][1]]} if q["id"] == "f3_loft" else q for q in house["rooms"]]}
    openings.make(ctx, {"id": "win_dormer", "type": "window", "wall": "dormer_s", "from": a0, "to": a1, "sill": w0, "head": w1, "units": 2}, hs, r)
    X.plank(b, F, [(cx - D.hw - 0.028, zc), (cx + D.hw + 0.028, zc), (cx + 0.02, soff(cx) - 0.006), (cx - 0.02, soff(cx) - 0.006)], X.SHEATH, X.TRIM - 0.008, seed=204)
    F.box(b, cx - D.hw - 0.028, cx + D.hw + 0.028, zc - 0.020, zc + 0.006, X.SHEATH, X.TRIM + 0.016, t, 0.004, seed=205)
    # cheeks: lap siding running into the slope, stepped flashing at the foot
    for side, line in (("W", D.x0 - DWALL + 0.10), ("E", D.x1 + DWALL - 0.10)):
        G = Face(side, line); ymax = lambda z: X.RY - (X.RZ - z) / X.K; y1 = ymax(zc)
        rg = lambda z: [tuple(sorted((G.u(DY), G.u(max(ymax(z) - 0.03, DY + 0.002)))))]
        X.sheath(b, G, [(G.u(DY), low), (G.u(y1), zc), (G.u(DY), zc)], [])
        X.lap(b, G, X.main_z(DY) + 0.035, zc, rg, seed=210 + (side == "E"))
        G.box(b, *sorted((G.u(DY - 0.013), G.u(DY + 0.085))), low, zc, X.SHEATH, X.TRIM - 0.004, t, seed=212); G.box(b, *sorted((G.u(DY), G.u(y1))), zc - 0.10, zc, X.SHEATH, X.TRIM - 0.006, t, seed=213)
        n = round((y1 - DY) / (X.SH * C)); d = (y1 - DY) / n
        for i in range(n):
            ya = DY + i * d; za = X.main_z(ya); q = 0.002 + 0.0009 * (i % 2)
            b.quad([G.p(G.u(ya), X.SIDING + q, za), G.p(G.u(ya + 1.12 * d), X.SIDING + q, X.main_z(ya + 1.12 * d)), G.p(G.u(ya + 1.12 * d), X.SIDING + q, za + d * X.K + 0.085), G.p(G.u(ya), X.SIDING + q, za + d * X.K + 0.085)], G.n, "ext_metal_black")
    b.quad([(cx - D.hw - 0.05, DY - 0.115, X.main_z(DY - 0.115) + 0.013), (cx + D.hw + 0.05, DY - 0.115, X.main_z(DY - 0.115) + 0.013), (cx + D.hw + 0.05, DY, X.main_z(DY) + 0.013), (cx - D.hw - 0.05, DY, X.main_z(DY) + 0.013)], S.n, "ext_metal_black")     # apron
    b.box((cx - D.hw - 0.05, DY - 0.0155, X.main_z(DY)), (cx + D.hw + 0.05, DY - 0.0135, X.main_z(DY) + 0.07), "ext_metal_black", 0)
    # roof of the dormer
    P = {1: Plane((cx - D.half, 0, ze), (0, -1, 0), (C, 0, C * X.K)), -1: Plane((cx + D.half, 0, ze), (0, 1, 0), (-C, 0, C * X.K))}; L = D.half / C; yv = lambda s: X.RY - (X.RZ - ze - s * C * X.K) / X.K; f = D.yf - EDGE
    X.shingles(b, P[1], -0.016, L - 0.008, lambda s: [(-(yv(s) - GAP), -f)], seed=220); X.shingles(b, P[-1], -0.016, L - 0.008, lambda s: [(f, yv(s) - GAP)], seed=221)
    X.ridge(b, (cx, f, D.zr), (cx, D.yr + 0.08, D.zr), X.K, seed=222)
    for sg, Q in P.items():
        o = [(-sg * D.yf, 0), (-sg * D.yf, L), (-sg * D.yr, L), (-sg * D.ye, 0)]; b.poly(Q.p(0, 0, -0.0005), Q.eu, Q.es, Q.n, o, [], "ext_shingle"); b.poly(Q.p(0, 0, -0.013), Q.eu, Q.es, tuple(-c for c in Q.n), o, [], "ext_dark")
        x = cx - sg * D.half; q = lambda xx, y: (xx, y, D.z(xx - cx) - DDROP); xi = cx - sg * (D.hw - 0.02)
        b.quad([q(x, D.yf + 0.02), q(xi, D.yf + 0.02), q(xi, D.ye + 0.15), q(x, D.ye + 0.04)], tuple(-c for c in Q.n), t)            # soffit of the eave
        b.quad([q(xi, D.yf + 0.02), q(cx, D.yf + 0.02), q(cx, DY + 0.02), q(xi, DY + 0.02)], tuple(-c for c in Q.n), t)
        b.box((min(x, x + sg * 0.018), D.yf + RB, ze - DDROP - 0.010), (max(x, x + sg * 0.018), D.ye + 0.05, ze - 0.004), t, 0.002, seed=230)
        b.box((min(x, x - sg * 0.004), D.yf, ze - 0.036), (max(x, x - sg * 0.004), D.ye + 0.02, ze + 0.002), "ext_metal_black", 0)
        ym = [(x, D.ye), (cx, D.yr)]; w = 0.14                                                                   # valley metal on both planes
        b.quad([(px + dx, py, X.main_z(py) + 0.004) for (px, py), dx in ((ym[0], 0), (ym[0], -sg * w), (ym[1], -sg * w), (ym[1], 0))], S.n, "ext_metal_black")
        b.quad([(px, py - dy, D.z(px - cx) + 0.004) for (px, py), dy in ((ym[0], 0), (ym[0], w), (ym[1], w), (ym[1], 0))], Q.n, "ext_metal_black")
    R = Face("S", 0); zf = lambda x: D.z(x - cx); _rake(b, R, -D.yf, cx - D.half, cx, zf, DDROP, seed=240); _rake(b, R, -D.yf, cx, cx + D.half, zf, DDROP, seed=242)
    b.obj(ctx, r)


# ------------------------------------------------------------------ skylights
def _skylight(ctx, r, N, o, i):
    """Curb-mounted fixed skylight: flashing skirt, black frame, glass, white lining through the roof. Local frame: u, up the slope, out."""
    b = Buf(f"roof_skylight_{i + 1}", X.EXT); m = "ext_metal_black"; u0, u1 = -o["x"][1], -o["x"][0]; s0, s1 = (X.Y_N - o["yRange"][1]) / C, (X.Y_N - o["yRange"][0]) / C; M = N.M(); w = 0.055
    sides = lambda g0, g1: ((u0 - g1, u0 - g0, s0 - g1, s1 + g1), (u1 + g0, u1 + g1, s0 - g1, s1 + g1), (u0 - g0, u1 + g0, s0 - g1, s0 - g0), (u0 - g0, u1 + g0, s1 + g0, s1 + g1))
    for a, c, e, g in sides(0.0125, w): b.box((a, e, 0.0), (c, g, 0.082), m, 0.002, M=M, skip="-z")
    for a, c, e, g in sides(-0.030, w + 0.010): b.box((a, e, 0.080), (c, g, 0.106), m, 0.005, M=M)
    for a, c, e, g in sides(w, w + 0.10): b.box((a, e, 0.010), (c, g, 0.0125), m, 0.0008, M=M, skip="-z")
    b.quad([N.p(u0 - w - 0.10, s0 - w - 0.02, 0.0135), N.p(u1 + w + 0.10, s0 - w - 0.02, 0.0135), N.p(u1 + w + 0.10, s0 - w - 0.17, 0.0125), N.p(u0 - w - 0.10, s0 - w - 0.17, 0.0125)], N.n, m)      # apron over the course below
    g = 0.030; q = lambda h: [N.p(u0 + g, s0 + g, h), N.p(u1 - g, s0 + g, h), N.p(u1 - g, s1 - g, h), N.p(u0 + g, s1 - g, h)]
    b.quad(q(0.100), N.n, "glass_thin"); b.quad(q(0.086), tuple(-c for c in N.n), "glass_thin")
    for a, c, e, f in sides(0.0, 0.0120): b.box((a, e, -0.016), (c, f, 0.081), "paint_trim_white", 0, M=M)                       # flush with the drywall of the well
    b.obj(ctx, r)


# ------------------------------------------------------------------ vents
def _vents(ctx, r, S, N, GN):
    """Plumbing vents with boots, the gas flue that shows above the ridge, low attic and fan vents."""
    b = Buf("roof_vents", X.EXT)
    def pipe(P, x, y, rad, h, zf, c):
        base = Vector((x, y, zf(y))); u, s = x * P.eu[0], abs(P.O[1] - y) / c; M = P.M() @ Matrix.Translation((u, s, 0))
        b.box((-0.15, -0.21, 0.009), (0.15, 0.17, 0.0115), "ext_metal_black", 0.001, M=M, skip="-z")                                  # boot flange, neoprene collar, pipe
        b.lathe([(rad + 0.045, 0.0), (rad + 0.040, 0.012), (rad + 0.012, 0.050), (rad + 0.002, 0.055)], "rubber_black", Matrix.Translation(base + Vector((0, 0, 0.012))) , 24)
        b.lathe([(rad, -0.10), (rad, h), (rad - 0.004, h + 0.002), (rad - 0.007, h), (rad - 0.007, h - 0.12), (0, h - 0.12)], "ext_pipe", Matrix.Translation(base), 24)
    pipe(N, 2.35, 8.95, 0.045, 0.36, X.main_z, C); pipe(N, 6.95, 9.65, 0.045, 0.36, X.main_z, C); pipe(N, 12.95, 8.25, 0.030, 0.32, X.main_z, C); pipe(S, 14.70, 4.05, 0.045, 0.34, X.main_z, C); pipe(GN, 17.6, 6.30, 0.030, 0.32, X.garage_z, GC)
    for x, y in ((3.0, 7.55), (7.35, 7.45), (10.6, 7.5)):                                                                          # low-profile fan and attic vents
        M = N.M() @ Matrix.Translation((-x, (X.Y_N - y) / C, 0))
        b.box((-0.20, -0.22, 0.009), (0.20, 0.22, 0.012), "ext_metal_black", 0.001, M=M, skip="-z")
        X.prism(b, tuple(M @ Vector((-0.135, 0, 0))), N.es, N.n, tuple(-c for c in N.eu), [(-0.16, 0.030), (-0.15, 0.085), (0.02, 0.085), (0.17, 0.012), (-0.10, 0.012)], -0.27, 0.0, "ext_metal_black", 0.003, back=True)
    # insulated metal flue of the furnace, painted black: cone flashing, storm collar, louvred rain cap
    x, y, q = 9.70, 6.62, 0.076; z, top = X.main_z(y), X.RZ + 0.62; m = "ext_metal_black"; M = N.M() @ Matrix.Translation((-x, (X.Y_N - y) / C, 0)); at = lambda zz: Matrix.Translation((x, y, zz))
    b.box((-0.24, -0.30, 0.009), (0.24, 0.24, 0.012), m, 0.001, M=M, skip="-z"); b.lathe([(q + 0.076, -0.145), (q + 0.070, 0.02), (q + 0.018, 0.19), (q + 0.004, 0.20)], m, at(z), 32)
    b.lathe([(q, -0.05), (q, top - z)], m, at(z), 32); b.lathe([(q + 0.050, 0.205), (q + 0.052, 0.208), (q + 0.010, 0.232), (q, 0.236)], m, at(z), 32)
    for i in range(4): zz = top - 0.030 + i * 0.030; b.lathe([(q + 0.004, zz), (q + 0.030, zz - 0.016), (q + 0.032, zz - 0.014), (q + 0.006, zz + 0.004)], m, at(0), 32)
    b.lathe([(q - 0.012, top - 0.01), (q - 0.012, top + 0.095)], "ext_dark", at(0), 24); b.lathe([(0, top + 0.088), (q + 0.040, top + 0.088), (q + 0.044, top + 0.092), (q + 0.040, top + 0.104), (0.02, top + 0.128), (0, top + 0.130)], m, at(0), 32)
    b.obj(ctx, r)


# ------------------------------------------------------------------ colliders
def _colliders(ctx, r, D):
    def slab(x0, x1, ya, yb, zf, k):
        """Sloped box under the shingles between x0..x1 and ya..yb (one slope)."""
        ym, a = (ya + yb) / 2, math.degrees(math.atan(k)) * (1 if zf(yb) > zf(ya) else -1); c = math.cos(math.radians(a)); L = abs(yb - ya) / c; n = (0, -math.sin(math.radians(a)), c); t = 0.15
        p = add((1, ((x0 + x1) / 2, ym, zf(ym))), (-t / 2, n)); col(ctx, r, (p[0] - (x1 - x0) / 2, p[1] - L / 2, p[2] - t / 2), (p[0] + (x1 - x0) / 2, p[1] + L / 2, p[2] + t / 2), X.EXT, (a, 0, 0))
    a, b = D.cx - D.hw, D.cx + D.hw
    slab(X.X_W, a, X.Y_S, X.RY, X.main_z, X.K); slab(b, X.X_E, X.Y_S, X.RY, X.main_z, X.K); slab(a, b, X.Y_S, DY, X.main_z, X.K); slab(a, b, 3.10, X.RY, X.main_z, X.K); slab(X.X_W, X.X_E, X.RY, X.Y_N, X.main_z, X.K)
    slab(16.1, X.GX_E, X.GY_S, X.GY, X.garage_z, X.GK); slab(16.1, X.GX_E, X.GY, X.GY_N, X.garage_z, X.GK)
    for sg in (-1, 1):                                    # cross-gable and dormer slopes, tilted about Y
        for cx, half, zr, k, y0, y1 in ((X.CX, X.CHW, X.CZ, 1.0, X.Y_S, X.Y_CROSS - 0.9), (D.cx, D.half, D.zr, X.K, D.yf, D.ye)):
            ang = math.atan(k); L = half / math.cos(ang); t = 0.12; n = (sg * math.sin(ang), 0, math.cos(ang)); p = add((1, (cx + sg * half / 2, (y0 + y1) / 2, zr - k * half / 2)), (-t / 2, n))
            col(ctx, r, (p[0] - L / 2, y0, p[2] - t / 2), (p[0] + L / 2, y1, p[2] + t / 2), X.EXT, (0, sg * math.degrees(ang), 0))
