"""Front porch: bluestone deck on a ledgestone base, steps, square columns, beams, cedar ceiling, standing-seam roof, gutter with a
rain chain, entry lantern and downlights, house number, doormat, two planters, porch swing on chains.

build(ctx, house) returns [root] with obj["room"] = "ext_house". exterior.py uses wall_lantern() for the lights beside the garage door.
Light groups: ext_house_main (porch), ext_house_accent (lanterns at the garage and at the back). Their switch is in the foyer beside the front door.
"""
import math, os, random, sys
from mathutils import Matrix, Vector, noise

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import ext_common as X  # noqa: E402
import common_shell as cs  # noqa: E402
from ext_common import DECK_Z, GRADE, BURY, Buf, Face, Plane, add, frame, light  # noqa: E402
import hl  # noqa: E402

T, BLACK = "ext_trim", "ext_metal_black"
MAIN, ACCENT = "ext_house_main", "ext_house_accent"
COLS, CY = (4.66, 8.43, 12.19, 15.96), -2.225     # column centres. The first beam has to clear the casing of the front door (x 4.757)
SHAFT, BEAM = 0.105, 0.095                        # half widths
BEAM_Z, CEIL = 2.56, 2.90
DX0, DX1, DY = 4.46, 16.14, -2.42                 # outer edges of the deck stones
STONE = 0.05                                      # thickness of the bluestone at edges and steps
FACE_Y, FACE_W, FACE_E = DY + 0.035, DX0 + 0.035, DX1 - 0.035       # mean face of the ledgestone below them
REACH = 0.105                                     # mean distance of that face from the line of an ext_common.Face
SX0, SX1, RUN, RISE = 4.95, 6.65, 0.30, (DECK_Z - GRADE) / 3
BLUE = ("ext_bluestone", "ext_bluestone_b", "ext_bluestone_c")
DROP, PC = 0.15, 1 / math.sqrt(1 + X.PK ** 2)     # roof top to soffit (vertical), cosine of the roof pitch
NUMBER = "418"
SWING = (14.08, -1.25)                            # below the ceiling hooks


def build(ctx, house):
    r = X.root(ctx, "ext_porch")
    _deck(ctx, r); _columns(ctx, r); _ceiling(ctx, r); _roof(ctx, r); _rain(ctx, r); _lights(ctx, r); _entry(ctx, r)
    for i, x in enumerate((4.985, 6.625)): _planter(ctx, r, x, -0.46, i)
    _step_lights(ctx, r); _swing(ctx, r); _colliders(ctx, r)
    return [r]


# ------------------------------------------------------------------ small tools
def square(b, cx, cy, prof, mat, half=SHAFT, seed=None):
    """Moulding around a square post. prof: closed outline of (outwards from the shaft, z)."""
    h = half; b.sweep([(cx - h, cy - h, 0), (cx + h, cy - h, 0), (cx + h, cy + h, 0), (cx - h, cy + h, 0)], [(-o, z) for o, z in prof], mat, closed=True, seed=seed, sharp=40)


def loft(b, rings, mat, sharp=40):
    """Skin over rings of equal length: [(points, outward plan normals)]. Shaded round where neighbouring bands meet flatter than `sharp`."""
    K = len(rings); n = len(rings[0][0])
    def band(k, i):
        """Normal of band k at column i."""
        (P, N), (Q, _) = rings[k], rings[k + 1]; up = Vector(Q[i]) - Vector(P[i]); o = Vector(N[i]); m = o - up * (o.dot(up) / (up.length_squared or 1))
        if m.length < 1e-6: m = Vector((0, 0, 1 if (Vector(P[i]) - Vector(Q[i])).dot(o) > 0 else -1))
        return m.normalized()
    for k in range(K - 1):
        for i in range(n):
            j = (i + 1) % n; N = []
            for kk, ii in ((k, i), (k, j), (k + 1, j), (k + 1, i)):
                m = band(k, ii); q = kk - 1 if kk == k else k + 1
                if 0 <= q < K - 1:
                    o = band(q, ii)
                    if m.dot(o) > math.cos(math.radians(sharp)): m = (m + o).normalized()
                N.append(tuple(m))
            P = [rings[k][0][i], rings[k][0][j], rings[k + 1][0][j], rings[k + 1][0][i]]; w = max(range(3), key=lambda a: abs(N[0][a]))
            b.face(P, N, [((p[1] if w == 0 else p[0]), (p[1] if w == 2 else p[2])) for p in P], mat)


def squircle(cx, cy, half, r, z, k=4):
    """Rounded square ring with its outward normals, for loft()."""
    P, N = [], []
    for q in range(4):
        a0 = q * math.pi / 2; ox, oy = (half - r) * (1 if q in (0, 3) else -1), (half - r) * (1 if q < 2 else -1)
        for i in range(k + 1):
            a = a0 + math.pi / 2 * i / k; n = (math.cos(a), math.sin(a), 0.0); P.append((cx + ox + r * n[0], cy + oy + r * n[1], z)); N.append(n)
    return P, N


def chain(b, p, q, pitch, wire, mat, width=0.55, n=8, m=5):
    """Oval links from p to q, every second one turned by 90 degrees."""
    p, q = Vector(p), Vector(q); L = (q - p).length; d = (q - p) / L; k = max(1, round(L / pitch)); g = L / k; s = d.cross(Vector((1, 0, 0))); s = (s if s.length > 0.1 else d.cross(Vector((0, 1, 0)))).normalized(); t = d.cross(s)
    a, c = (g + 2.2 * wire) / 2, (g + 2.2 * wire) / 2 * width
    for i in range(k):
        o = p + d * (g * (i + 0.5)); e, f = (s, t) if i % 2 else (t, s)
        def at(v):
            ca, sa = math.cos(v), math.sin(v); w = math.copysign(abs(ca) ** 0.8, ca); return tuple(o + d * (a * w) + e * (c * sa))
        b.tube([at(2 * math.pi * (j + 0.5) / n) for j in range(n)], wire, mat, m, closed=True, up=tuple(f))


# ------------------------------------------------------------------ deck and steps
def _slab_uv(r):
    ou, ov, fl = r.uniform(0, 1.8), r.uniform(0, 1.8), r.random() < 0.5
    return (lambda p: (p[1] + ou, p[0] + ov)) if fl else (lambda p: (p[0] + ou, p[1] + ov))


def _deck(ctx, r):
    b = Buf("porch_deck", X.EXT); rnd = random.Random(31); W, J, y1 = 0.36, 0.009, -0.092
    pick = lambda: rnd.choices(BLUE, (5, 3, 3))[0]
    b.quad([(DX0 + 0.02, DY + 0.02, DECK_Z - 0.0055), (DX1 - 0.02, DY + 0.02, DECK_Z - 0.0055), (DX1 - 0.02, y1, DECK_Z - 0.0055), (DX0 + 0.02, y1, DECK_Z - 0.0055)], X.Z, "ext_mortar")
    def edge(x0, x1, ya, yb): b.box((x0, ya, DECK_Z - STONE), (x1, yb, DECK_Z + rnd.uniform(-0.0006, 0.0002)), pick(), 0.0055, seed=rnd.randrange(9999))
    def run(a, c, lo, hi, f):
        """Pieces of lo..hi between a and c with a joint between them."""
        n = max(1, round((c - a) / ((lo + hi) / 2))); cut = [a] + [a + (c - a) * (i + rnd.uniform(-0.16, 0.16)) / n for i in range(1, n)] + [c]
        for p, q in zip(cut, cut[1:]): f(p + (J / 2 if p > a else 0), q - (J / 2 if q < c else 0))
    run(DX0, DX1, 0.85, 1.25, lambda p, q: edge(p, q, DY, DY + W))
    for xa, xb in ((DX0, DX0 + W), (DX1 - W, DX1)): run(DY + W + J, y1, 0.8, 1.1, lambda p, q: edge(xa, xb, p, q))
    x0, x1, y = DX0 + W + J, DX1 - W - J, DY + W + J; rows = (0.455, 0.605, 0.455); rows = [*rows, y1 - y - sum(rows) - 3 * J]
    def flag(xa, xb, ya, yb): cs.slab(b, [(xa, ya), (xb, ya), (xb, yb), (xa, yb)], [True] * 4, DECK_Z + rnd.uniform(-0.0010, 0.0002), 0.0035, 0.0055, (rnd.gauss(0, 0.0012), rnd.gauss(0, 0.0012)), _slab_uv(rnd), pick())
    for h in rows:                                            # pattern-cut field: full, split and paired stones
        x = x0
        while x < x1 - 1e-6:
            w = rnd.choice((0.455, 0.605, 0.605, 0.760, 0.910)) ; w = x1 - x if x1 - x - w < 0.32 else w; xb = x + w; q = rnd.random(); e = xb - (J if xb < x1 - 1e-6 else 0)
            if q < 0.22: flag(x, e, y, y + h * 0.5 - J / 2); flag(x, e, y + h * 0.5 + J / 2, y + h)
            elif q < 0.40 and w > 0.7: m = x + w * rnd.choice((0.4, 0.6)); flag(x, m - J, y, y + h); flag(m, e, y, y + h)
            else: flag(x, e, y, y + h)
            x = xb
        y += h + J
    b.obj(ctx, r)

    b = Buf("porch_base", X.EXT); z0, z1 = GRADE - 0.10, DECK_Z - STONE; t1 = DECK_Z - RISE
    S, W_, E = Face("S", FACE_Y + REACH), Face("W", FACE_W + REACH), Face("E", FACE_E - REACH)
    X.ledgestone(b, S, W_.line - 0.075, E.line + 0.075, z0, z1, seed=51, ends=(True, True), holes=[(SX0 + 0.04, SX1 - 0.04, -9, t1 - 0.03)])
    X.ledgestone(b, W_, 0.10, 0.075 - S.line, z0, z1, seed=52, ends=(False, True)); X.ledgestone(b, E, S.line - 0.075, -0.10, z0, z1, seed=53, ends=(True, False))
    for i in range(2):                                        # treads with a small nosing over stone risers
        zt = DECK_Z - (i + 1) * RISE; yf = FACE_Y - (i + 1) * RUN; F = Face("S", yf + REACH); m = SX0 + (SX1 - SX0) * (0.44, 0.60)[i]
        X.ledgestone(b, F, SX0 + 0.02, SX1 - 0.02, z0 if i else zt - RISE - 0.01, zt - STONE, seed=54 + i)
        for side, xs in (("W", SX0 + 0.02 + REACH), ("E", SX1 - 0.02 - REACH)):
            G = Face(side, xs); ya, yb = yf + 0.10, yf + RUN + 0.02; X.ledgestone(b, G, *sorted((G.u(ya), G.u(yb))), z0, zt - STONE, seed=57 + i)
        for xa, xb in ((SX0 - 0.012, m - 0.004), (m + 0.004, SX1 + 0.012)): b.box((xa, yf - 0.030, zt - STONE), (xb, yf + RUN + 0.012, zt), BLUE[i], 0.0055, seed=60 + i * 3 + int(xa * 7))
    b.obj(ctx, r)


# ------------------------------------------------------------------ columns, beams, ceiling
def _columns(ctx, r):
    b = Buf("porch_columns", X.EXT); s = SHAFT
    for i, x in enumerate(COLS):
        b.box((x - s, CY - s, DECK_Z + 0.02), (x + s, CY + s, BEAM_Z), T, 0.0035, "z", seed=300 + i, skip="-z+z")
        square(b, x, CY, [(-0.01, DECK_Z + 0.006), (0.030, DECK_Z + 0.006), (0.030, DECK_Z + 0.180), (0.0275, DECK_Z + 0.1825), (0.0215, DECK_Z + 0.186), (0.0215, DECK_Z + 0.194), (0.0150, DECK_Z + 0.200), (0.0100, DECK_Z + 0.210), (0.0085, DECK_Z + 0.222), (-0.01, DECK_Z + 0.224)], T, seed=310 + i)     # plinth and base cap
        z = BEAM_Z; square(b, x, CY, [(-0.01, z - 0.270), (0.010, z - 0.268), (0.0125, z - 0.263), (0.0125, z - 0.252), (0.010, z - 0.247), (-0.01, z - 0.245)], T, seed=320 + i)       # neck band
        square(b, x, CY, [(-0.01, z - 0.088), (0.0060, z - 0.087), (0.0085, z - 0.076), (0.0170, z - 0.060), (0.0265, z - 0.051), (0.0265, z - 0.044), (0.0420, z - 0.040), (0.0440, z - 0.037), (0.0440, z - 0.0005), (-0.01, z - 0.0005)], T, seed=330 + i)     # capital
    w = BEAM; e = [COLS[0] - w, COLS[1], COLS[2], COLS[3] + w]
    for i in range(3): b.box((e[i] + 0.0003, CY - w, BEAM_Z), (e[i + 1] - 0.0003, CY + w, CEIL + 0.05), T, 0.003, "x", seed=340 + i, skip="+z")
    for i, x in enumerate((COLS[0], COLS[3])): b.box((x - w, CY + w, BEAM_Z), (x + w, -0.10, CEIL + 0.02), T, 0.003, "y", seed=344 + i, skip="+z")
    F = Face("S", 0)                                          # flat pilasters where the side beams meet the wall
    for i, (u0, u1) in enumerate(((COLS[0] - w - 0.004, COLS[0] + w - 0.002), (COLS[3] - w, 16 + X.TRIM + 0.001))):
        F.box(b, u0, u1, DECK_Z + 0.004, BEAM_Z, X.SHEATH, X.TRIM + 0.032, T, 0.003, seed=350 + i); F.box(b, u0 - 0.008, u1 + 0.008, DECK_Z + 0.004, DECK_Z + 0.19, X.SHEATH, X.TRIM + 0.046, T, 0.004, seed=352 + i)
        F.box(b, u0 - 0.014, u1 + 0.014, BEAM_Z - 0.040, BEAM_Z - 0.0005, X.SHEATH, X.TRIM + 0.052, T, 0.004, seed=354 + i)
    b.obj(ctx, r)


CANS = [(8.05, -1.16), (10.31, -1.16), (12.35, -1.16), (15.25, -1.16)]


def _ceiling(ctx, r):
    b = Buf("porch_ceiling", X.EXT); xa, xb, ya, yb = COLS[0] + BEAM, COLS[3] - BEAM, CY + BEAM, -0.10; h = 0.055
    P = Plane((0, yb, CEIL), (1, 0, 0), (0, -1, 0)); H = [(x - h, x + h, yb - y - h, yb - y + h) for x, y in CANS]
    X.boards(b, P, 0.0, yb - ya, lambda s: [(xa, xb)], w=0.1333, mat="ext_cedar", seed=90, groove=0.0055, length=4.27, holes=H)
    cove = [(0, 0), (0, -0.058), (0.012, -0.058), (0.014, -0.050), (0.021, -0.038), (0.033, -0.024), (0.046, -0.015), (0.052, -0.013), (0.052, 0)]      # room on the left
    b.sweep([(xa, yb, CEIL), (xa, ya, CEIL), (xb, ya, CEIL), (xb, yb, CEIL)], cove, T, skip=(0, len(cove) - 1), seed=91)
    F = Face("S", 0); a0, a1 = 4.747, 6.853                   # frieze under the ceiling, in line with the head of the front door casing
    for i, (u0, u1) in enumerate(((a1, 11.4), (11.4, COLS[3] - BEAM + 0.01))): F.box(b, u0 + 0.0003, u1 - 0.0003, 2.79, CEIL + 0.004, X.SHEATH, X.TRIM + 0.002, T, seed=92 + i)
    b.sweep([(xb, -X.TRIM - 0.005, CEIL), (xa, -X.TRIM - 0.005, CEIL)], cove, T, skip=(0, len(cove) - 1), seed=95)
    for x, y in CANS:                                         # recessed downlights
        M = cs.ceil_frame((x, y, CEIL)); b.lathe([(0.0905, 0.0), (0.0895, 0.0035), (0.0840, 0.0050), (0.0620, 0.0040), (0.0590, 0.0010), (0.0560, -0.030)], "plastic_white", M, 32); b.lathe([(0.0560, -0.030), (0.0560, -0.0305), (0, -0.0305)], "ext_dark", M, 32)
    b.obj(ctx, r)
    e = Buf("porch_can_lenses", X.EXT)
    for x, y in CANS: e.lathe([(0.0555, -0.024), (0.030, -0.0225), (0, -0.0220)], "ext_lens", cs.ceil_frame((x, y, CEIL)), 28)
    e.obj(ctx, r, group=MAIN)


# ------------------------------------------------------------------ roof
def _roof(ctx, r):
    """Standing-seam metal roof on a closed deck, with fascia, rake boards, raked soffits and the lap siding in the two open ends."""
    y0, x0, x1, metal = X.PY, X.PX0, X.PX1, "ext_metal_roof"; P = Plane((0, y0, X.porch_z(y0)), (1, 0, 0), (0, PC, PC * X.PK)); L = (-0.086 - y0) / PC; rnd = random.Random(8)
    b = Buf("porch_roof", X.EXT); n = round((x1 - x0) / 0.406); g = (x1 - x0) / n
    for i in range(n):                                        # pans, very slightly hollow between the ribs
        a = x0 + i * g; ou, ov = rnd.uniform(0, 0.8), rnd.uniform(0, 3); K = [(0.0, 0.0), (0.012, 0.0), (g / 2, -0.0012), (g - 0.012, 0.0), (g, 0.0)]; tl = rnd.gauss(0, 0.0016)
        for (p, h), (q, k) in zip(K, K[1:]):
            nn = X.norm(add((1, P.n), (tl, P.eu))); b.face([P.p(a + p, -0.012, h), P.p(a + q, -0.012, k), P.p(a + q, L, k), P.p(a + p, L, h)], nn, [(p + ou, ov), (q + ou, ov), (q + ou, L + ov), (p + ou, L + ov)], metal)
    rib = [(-0.0065, -0.002), (-0.0065, 0.034), (-0.0095, 0.0345), (-0.0095, 0.0405), (-0.0080, 0.0420), (0.0055, 0.0420), (0.0065, 0.0410), (0.0065, -0.002)]
    for i in range(1, n): u = x0 + i * g; b.sweep([P.p(u, -0.013), P.p(u, L)], rib, metal, skip=(len(rib) - 1,), sharp=30, seed=400 + i)
    for u, s in ((x0, -1), (x1, 1)):                          # rake trim: folded metal over the edge
        b.sweep([P.p(u, -0.014), P.p(u, L)], [(-s * 0.018, 0.001), (-s * 0.018, 0.030), (0.0, 0.036), (s * 0.006, 0.036), (s * 0.006, -0.050), (s * 0.003, -0.050), (s * 0.003, 0.001)][::s], BLACK, sharp=30)
    b.box((x0, y0 - 0.0135, X.porch_z(y0) - 0.020), (x1, y0 - 0.0105, X.porch_z(y0) - 0.0015), metal, 0.0008)       # hem at the eave
    k = L - 0.115; b.quad([P.p(x0, k, 0.0435), P.p(x1, k, 0.0435), P.p(x1, L, 0.0435), P.p(x0, L, 0.0435)], P.n, BLACK); b.quad([P.p(x0, k, 0.0435), P.p(x1, k, 0.0435), P.p(x1, k, 0.0), P.p(x0, k, 0.0)], X.neg(P.es), BLACK)       # closure and apron at the wall
    b.quad([(x0, -0.1035, X.porch_z(-0.1) + 0.035), (x1, -0.1035, X.porch_z(-0.1) + 0.035), (x1, -0.1035, X.PZ + 0.095), (x0, -0.1035, X.PZ + 0.095)], (0, -1, 0), BLACK)
    b.quad([P.p(x0 + 0.01, 0.01, -0.018), P.p(x1 - 0.01, 0.01, -0.018), P.p(x1 - 0.01, L, -0.018), P.p(x0 + 0.01, L, -0.018)], X.neg(P.n), "ext_dark")
    b.obj(ctx, r)

    b = Buf("porch_roof_trim", X.EXT); z = X.porch_z(y0); f = y0 + 0.012; m = 3; w = (x1 - x0) / m
    for i in range(m): b.box((x0 + i * w + 0.0004, f, z - DROP - 0.012), (x0 + (i + 1) * w - 0.0004, f + 0.020, z - 0.006), T, 0.002, "x", seed=420 + i)
    b.box((x0, f - 0.004, z - 0.040), (x1, f, z - 0.003), BLACK, 0.0008)
    W, E = Face("W", 0), Face("E", 0); zf = X.porch_z
    for F, d, s in ((W, -x0 - 0.004, 430), (E, x1 - 0.004, 434)):
        q = lambda y, dz: (F.u(y), zf(y) + dz)
        g = f + 0.0204; X.plank(b, F, [q(g, -DROP - 0.012), q(-0.10, -DROP - 0.012), q(-0.10, -0.004), q(g, -0.004)], d - 0.020, d, T, seed=s, back=True)      # starts behind the fascia board
        g = f + 0.0004; X.plank(b, F, [q(g, -0.072), q(-0.10, -0.072), q(-0.10, -0.004), q(g, -0.004)], d, d + 0.0095, T, seed=s + 1)
    h = DROP * PC; Q = P.flipped(h); dy = h * PC * X.PK; s0, s1 = (0.030 - dy) / PC, (CY - BEAM - y0 - dy) / PC          # the underside is shifted by dy
    X.boards(b, Q, s0, s1, lambda s: [(x0 + 0.02, x1 - 0.02)], mat=T, seed=96, vent=((s0 + s1) / 2,))
    bw = BEAM; yb = CY - BEAM; dn = X.neg(P.n)
    for xa, xb in ((x0 + 0.02, COLS[0] - bw), (COLS[3] + bw, x1 - 0.02)): b.quad([(xa, yb, zf(yb) - DROP), (xb, yb, zf(yb) - DROP), (xb, -0.1, zf(-0.1) - DROP), (xa, -0.1, zf(-0.1) - DROP)], dn, T)
    lo = CEIL + 0.02; ys = -X.OUT + (lo + DROP - X.PZ) / X.PK                          # gable ends above the side beams
    for F, s in ((Face("W", COLS[0] - bw + X.TRIM - 0.013), 440), (Face("E", COLS[3] + bw - X.TRIM + 0.013), 442)):
        span = lambda z: [tuple(sorted((F.u(max(ys, -X.OUT + (z + DROP - X.PZ) / X.PK)), F.u(-0.10))))]
        X.sheath(b, F, [(F.u(ys), lo - 0.02), (F.u(-0.10), lo - 0.02), (F.u(-0.10), zf(-0.10) - DROP)], []); X.lap(b, F, lo - 0.004, zf(-0.10) - DROP - 0.004, span, seed=s)
    b.obj(ctx, r)


def _rain(ctx, r):
    """Gutter along the eave, falling to the east end, where a rain chain leads the water into a cast iron bowl."""
    b = Buf("porch_gutter", X.EXT); z = X.porch_z(X.PY) - 0.014; X.gutter(b, (X.PX0 + 0.004, X.PY - 0.012, z), (X.PX1 - 0.004, X.PY - 0.012, z), (0, -1, 0)); b.obj(ctx, r)
    b = Buf("porch_rain_chain", X.EXT); rnd = random.Random(12); y = X.PY - 0.050
    for x in (16.14,):
        b.lathe([(0.0, z - 0.112), (0.020, z - 0.112), (0.024, z - 0.108), (0.030, z - 0.086), (0.046, z - 0.082)], BLACK, Matrix.Translation((x, y, 0)), 20); chain(b, (x, y, z - 0.108), (x, y, GRADE + 0.075), 0.074, 0.0036, BLACK, 0.40, 10, 5)
        g = GRADE - 0.03; b.lathe([(0.105, g), (0.150, g + 0.035), (0.176, g + 0.085), (0.182, g + 0.118), (0.180, g + 0.124), (0.172, g + 0.124), (0.168, g + 0.116), (0.158, g + 0.085), (0.0, g + 0.080)], BLACK, Matrix.Translation((x, y, 0)), 32)
        for i in range(34):                                   # river pebbles
            a, q = rnd.uniform(0, 6.283), 0.142 * math.sqrt(rnd.random()); pebble(b, (x + q * math.cos(a), y + q * math.sin(a), g + 0.092 + (0.0 if i < 26 else 0.016)), rnd.uniform(0.014, 0.024), rnd)
    b.obj(ctx, r)


def pebble(b, c, rad, rnd):
    """Smooth river stone of about 90 triangles."""
    S = (rnd.uniform(0.9, 1.3), rnd.uniform(0.75, 1.0), rnd.uniform(0.5, 0.7)); R = Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rnd.uniform(-0.3, 0.3), 3, "X"); mat = rnd.choice(("ext_ledge_grey", "ext_ledge_tan", "ext_ledge_dark")); c = Vector(c); ou = rnd.uniform(0, 2); m, k = 9, 6
    def v(i, j): a, e = 2 * math.pi * (i % m) / m, math.pi * (j / k - 0.5); n = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); return c + R @ Vector([n[q] * S[q] * rad for q in range(3)]), (R @ Vector([n[q] / S[q] for q in range(3)])).normalized()
    for j in range(k):
        for i in range(m):
            q = [v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)]; b.face([tuple(p) for p, _ in q], [tuple(n) for _, n in q], [(p.x + ou, p.y + p.z) for p, _ in q], mat)


# ------------------------------------------------------------------ lights
def _lantern(b, e, M, w, h, bulbs=1):
    """Four-sided lantern of black metal and clear glass. M: frame with the origin in the middle of its bottom, z up. Height with the roof: 1.34 h."""
    s = 0.0055 + w * 0.012; q = w / 2; bx = lambda lo, hi, bev=0.0012: b.box(lo, hi, BLACK, bev, M=M)
    bx((-q - 0.006, -q - 0.006, 0), (q + 0.006, q + 0.006, 0.010)); bx((-q * 0.55, -q * 0.55, -0.012), (q * 0.55, q * 0.55, 0.0)); bx((-q - 0.004, -q - 0.004, h - 0.012), (q + 0.004, q + 0.004, h))
    for sx in (-1, 1):
        for sy in (-1, 1): bx((sx * q - s if sx > 0 else sx * q, sy * q - s if sy > 0 else sy * q, 0.008), (sx * q if sx > 0 else sx * q + s, sy * q if sy > 0 else sy * q + s, h - 0.010), 0.001)
    I = q - s * 0.55; R = M.to_3x3()
    for ang in range(4):                                      # panes and one cross bar
        A = Matrix.Rotation(ang * math.pi / 2, 4, "Z"); W = lambda x, y, z: tuple(M @ (A @ Vector((x, y, z)))); n = tuple((R @ (A.to_3x3() @ Vector((0, -1, 0)))).normalized()); P = lambda y: [W(-I, y, 0.010), W(I, y, 0.010), W(I, y, h - 0.012), W(-I, y, h - 0.012)]
        uv = [(0, 0), (w, 0), (w, h), (0, h)]; b.face(P(-I), n, uv, "glass_thin"); b.face(P(-I + 0.0025), X.neg(n), uv, "glass_thin")
        b.box((-q + s, -q + 0.0005, h * 0.70), (q - s, -q + s - 0.0005, h * 0.70 + s * 0.8), BLACK, 0.0008, M=M @ A)
    t, o, k = h * 0.22, q + 0.016, q * 0.42; V = lambda a, z: [tuple(M @ Vector(p)) for p in ((-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z))]; B0, B1, B2 = V(o, h), V(o, h + 0.005), V(k, h + t); Rn = lambda v: tuple((R @ Vector(v)).normalized())
    for i, d in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        j = (i + 1) % 4; b.quad([B0[i], B0[j], B1[j], B1[i]], Rn((*d, 0)), BLACK); b.quad([B1[i], B1[j], B2[j], B2[i]], Rn((d[0] * t, d[1] * t, o - k)), BLACK)
    b.quad(B0, Rn((0, 0, -1)), BLACK); bx((-k, -k, h + t - 0.001), (k, k, h + t + h * 0.055)); bx((-k - 0.008, -k - 0.008, h + t + h * 0.055), (k + 0.008, k + 0.008, h + t + h * 0.055 + 0.007))
    for i in range(bulbs):                                    # candle sleeves with filament bulbs
        a = 2 * math.pi * i / bulbs + 0.5; d = 0.0 if bulbs == 1 else q * 0.40; C = M @ Matrix.Translation((d * math.cos(a), d * math.sin(a), 0.010)); c = h * 0.30
        b.lathe([(0.019, 0), (0.019, 0.004), (0.012, 0.006), (0.0115, c), (0.0105, c + 0.001), (0, c + 0.001)], "plastic_white", C, 18); b.lathe([(0.0075, c), (0.0075, c + 0.012)], "metal_brass_aged", C, 14)
        e.lathe([(0.0070, c + 0.011), (0.0130, c + 0.024), (0.0165, c + 0.040), (0.0150, c + 0.056), (0.0090, c + 0.074), (0.0030, c + 0.088), (0, c + 0.092)], "ext_lens", C, 16)


def wall_lantern(ctx, r, F, u, z, group, name, scale=1.0):
    """Outdoor wall lantern on face F: rectangular back plate, bent arm, lantern hanging from it. z: middle of the back plate."""
    b, e = Buf(name, X.EXT), Buf(name + "_bulb", X.EXT); k = scale; d = X.SIDING
    F.box(b, u - 0.075 * k, u + 0.075 * k, z - 0.155 * k, z + 0.155 * k, X.SHEATH, d + 0.014, T, 0.003, seed=9); d += 0.014                          # mounting block, flat on the siding
    F.box(b, u - 0.056 * k, u + 0.056 * k, z - 0.130 * k, z + 0.130 * k, d, d + 0.016, BLACK, 0.004); q = d + 0.128 * k; w, h = 0.165 * k, 0.262 * k; top = z + 0.128 * k; zb = top - h * 1.335
    arm = [(d + 0.012, z + 0.060 * k), (d + 0.040 * k, z + 0.066 * k), (d + 0.064 * k, z + 0.092 * k), (d + 0.076 * k, z + 0.130 * k), (d + 0.092 * k, z + 0.158 * k), (q - 0.012 * k, z + 0.168 * k), (q, z + 0.160 * k), (q, top - 0.012)]
    b.tube([F.p(u, y, zz) for y, zz in arm], 0.0062 * k, BLACK, 8, up=F.tv); M = frame(F.p(u, q, zb), F.tv, F.n, X.Z)
    if M.to_3x3().determinant() < 0: M = frame(F.p(u, q, zb), F.tv, X.neg(F.n), X.Z)
    _lantern(b, e, M, w, h); b.obj(ctx, r); e.obj(ctx, r, group=group)
    light(ctx, r, name + "_light", F.p(u, q, zb + h * 0.46), X.EXT, group, 9, "point", (0.03,), 2700)


def _lights(ctx, r):
    x, y = 5.80, -1.25; b, e = Buf("porch_lantern", X.EXT), Buf("porch_lantern_bulbs", X.EXT); w, h = 0.290, 0.430; top = CEIL - 0.105; zb = top - h * 1.335
    b.lathe([(0.0, CEIL - 0.034), (0.010, CEIL - 0.034), (0.013, CEIL - 0.026), (0.052, CEIL - 0.022), (0.062, CEIL - 0.014), (0.064, CEIL)], BLACK, Matrix.Translation((x, y, 0)), 32)
    chain(b, (x, y, CEIL - 0.030), (x, y, top + 0.024), 0.021, 0.0021, BLACK, 0.62, 10, 6)
    b.tube([(x + 0.017 * math.cos(a), y, top + 0.012 + 0.017 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], 0.0026, BLACK, 6, closed=True, up=(0, 1, 0))
    _lantern(b, e, Matrix.Translation((x, y, zb)), w, h, 3); b.obj(ctx, r); e.obj(ctx, r, group=MAIN); light(ctx, r, "porch_lantern_light", (x, y, zb + h * 0.42), X.EXT, MAIN, 15, "point", (0.06,), 2700)
    for i, (cx, cy) in enumerate(CANS): light(ctx, r, f"porch_can_{i + 1}", (cx, cy, CEIL - 0.004), X.EXT, MAIN, 9, "rect", (0.10, 0.10), 2900)
    s = Buf("porch_switch", "f1_foyer")                       # inside, beside the foyer switch of interior.py
    for o, name in zip(cs.switch(ctx, s, r, (4.66, 0.395, 1.20), (1, 0), (MAIN, ACCENT)), ("porch light", "outside lights")): ctx.hs(o, {**hl.hs_of(o), "name": name})
    s.obj(ctx, r)


def _step_lights(ctx, r):
    """Low louvred lights in the three risers of the steps, two in each: black castings 13 x 5.5 cm, the lamp sits behind a hood and shines on the tread below. They burn with the porch."""
    b, e = Buf("porch_step_lights", X.EXT), Buf("porch_step_lenses", X.EXT)
    for i in range(3):
        y = FACE_Y - i * RUN; F = Face("S", y + REACH); zt = DECK_Z - i * RISE - STONE; zm = zt - 0.046
        for k, x in enumerate((SX0 + 0.36, SX1 - 0.36)):
            d = REACH + 0.004; F.box(b, x - 0.065, x + 0.065, zm - 0.028, zm + 0.028, REACH - 0.03, d + 0.014, BLACK, 0.003, seed=3); F.box(b, x - 0.056, x + 0.056, zm + 0.004, zm + 0.019, d + 0.012, d + 0.031, BLACK, 0.002)
            e.quad([F.p(x - 0.050, d + 0.0148, zm - 0.019), F.p(x + 0.050, d + 0.0148, zm - 0.019), F.p(x + 0.050, d + 0.0148, zm + 0.003), F.p(x - 0.050, d + 0.0148, zm + 0.003)], F.n, "ext_lens")
            for sx in (-0.0595, 0.0595): b.lathe([(0.0032, 0), (0.0030, 0.0012), (0, 0.0016)], BLACK, frame(F.p(x + sx, d + 0.014, zm), F.tv, X.Z, F.n), 8)
            light(ctx, r, f"porch_step_{i + 1}_{k + 1}", F.p(x, d + 0.045, zm - 0.012), X.EXT, MAIN, 1.2, "point", (0.02,), 2700)
    b.obj(ctx, r); e.obj(ctx, r, group=MAIN)


# ------------------------------------------------------------------ number, mat, planters
def _entry(ctx, r):
    o = hl.text("house_number", NUMBER, 0.215, 0.009, (5.80, CY - BEAM - 0.0125, 2.692), ctx.mat(BLACK), r); o["room"] = X.EXT
    b = Buf("porch_doormat", X.EXT); x, y, w, d, z = 5.80, -0.475, 0.455, 0.285, DECK_Z; b.box((x - w, y - d, z + 0.0005), (x + w, y + d, z + 0.017), "ext_coir", 0.005, seed=3)
    for a, c, e, g in ((-w + 0.035, w - 0.035, -d + 0.035, -d + 0.053), (-w + 0.035, w - 0.035, d - 0.053, d - 0.035), (-w + 0.035, -w + 0.053, -d + 0.053, d - 0.053), (w - 0.053, w - 0.035, -d + 0.053, d - 0.053)): b.quad([(x + a, y + e, z + 0.0174), (x + c, y + e, z + 0.0174), (x + c, y + g, z + 0.0174), (x + a, y + g, z + 0.0174)], X.Z, "ext_coir_dark")
    rnd = random.Random(5)                                    # loose fibres along the edge and on top
    for i in range(520):
        s = rnd.random() * 4; f = s % 1 * 2 - 1; px, py, n = ((f * w, -d, (0, -1)), (w, f * d, (1, 0)), (f * w, d, (0, 1)), (-w, f * d, (-1, 0)))[int(s) % 4]; zz = z + rnd.uniform(0.003, 0.016); l = rnd.uniform(0.004, 0.010); j = rnd.uniform(-0.006, 0.006)
        p = Vector((x + px, y + py, zz)); t = Vector((n[1], n[0], 0)); q = p + Vector((n[0], n[1], rnd.uniform(-0.3, 0.6))) * l + t * j; b.face([tuple(p - t * 0.0006), tuple(p + t * 0.0006), tuple(q)], X.norm((n[0], n[1], 0.7)), [(px, py), (px + 0.002, py), (px, py + 0.01)], "ext_coir")
    b.obj(ctx, r); o = hl.text("porch_doormat_word", "hello", 0.205, 0.0008, (x, y + 0.004, z + 0.0174), ctx.mat("ext_coir_dark"), r, rot=(0, 0, 0)); o["room"] = X.EXT


def leaf(b, p, d, n, l, w, cell, mat="ext_leaf"):
    """One folded leaf from its stem point p along d (unit), upper side towards n. cell: tile of the 4 x 4 leaf atlas."""
    s = d.cross(n).normalized(); n = s.cross(d).normalized(); cu, cv = cell % 4, cell // 4; P = lambda t, o, h: p + d * (l * t) + s * (w * o) + n * (l * h)
    A, B, C, D = P(0, 0, 0), P(0.34, 0, 0.02), P(0.72, 0, 0.0), P(1, 0, -0.07); uv = lambda t, o: ((cu + 0.5 + o * 0.44) / 4, (cv + 0.03 + t * 0.94) / 4)
    for sg in (-1, 1):
        q = [(A, 0, 0), (P(0.30, sg * 0.46, 0.10), 0.30, sg * 0.46), (P(0.72, sg * 0.40, 0.07), 0.72, sg * 0.40), (D, 1, 0), (C, 0.72, 0), (B, 0.34, 0)]; m = tuple((n - s * (sg * 0.35)).normalized())
        for i in ((0, 1, 5), (1, 2, 4, 5), (2, 3, 4)): b.face([tuple(q[j][0]) for j in i], m, [uv(q[j][1], q[j][2]) for j in i], mat)


def _planter(ctx, r, x, y, k):
    """Tapered square planter, 38 x 38 x 46 cm, with a clipped boxwood ball and white flowers around its foot."""
    b = Buf(f"porch_planter_{k + 1}", X.EXT); z, H, m = DECK_Z, 0.460, "ext_planter"; rot = Matrix.Rotation((0.045, -0.06)[k], 4, "Z"); half = lambda t: 0.140 + 0.050 * t
    def ring(h, rr, zz): P, N = squircle(0, 0, h, rr, zz); return [tuple(Matrix.Translation((x, y, 0)) @ (rot @ Vector(p))) for p in P], [tuple(rot.to_3x3() @ Vector(n)) for n in N]
    zt = z + 0.012 + H; o = lambda t: ring(half(t), 0.016, z + 0.012 + H * t)
    loft(b, [ring(half(0) - 0.004, 0.014, z + 0.012), ring(half(0), 0.016, z + 0.016), o(0.865), ring(half(0.865) + 0.010, 0.020, z + 0.012 + H * 0.872), ring(half(1) + 0.012, 0.022, zt - 0.003), ring(half(1) + 0.009, 0.020, zt), ring(half(1) - 0.012, 0.012, zt), ring(half(1) - 0.015, 0.010, zt - 0.003), ring(half(1) - 0.017, 0.010, zt - 0.07)], m, 34)
    b.poly((0, 0, z + 0.012), X.X, X.Y, (0, 0, -1), [p[:2] for p in ring(half(0) - 0.004, 0.014, 0)[0]], [], m)
    for sx in (-1, 1):
        for sy in (-1, 1): p = Vector((x, y, 0)) + rot @ Vector((sx * 0.105, sy * 0.105, 0)); b.box((p.x - 0.02, p.y - 0.02, z + 0.0005), (p.x + 0.02, p.y + 0.02, z + 0.0125), "rubber_black", 0.001)
    rnd = random.Random(70 + k); g = half(1) - 0.016; n = 12; G = {}
    for i in range(n + 1):                                    # soil with crumbs
        for j in range(n + 1): u, v = (i / n * 2 - 1) * g, (j / n * 2 - 1) * g; p = Vector((x, y, 0)) + rot @ Vector((u, v, 0)); G[i, j] = (p.x, p.y, zt - 0.034 + 0.012 * noise.noise(Vector((u * 40, v * 40, k))) + 0.010 * (1 - (u * u + v * v) / g / g))
    for i in range(n):
        for j in range(n): q = [G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]]; m_ = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[3]) - Vector(q[0])).normalized(); b.face(q, tuple(m_), [(p[0], p[1]) for p in q], "ext_soil")
    b.obj(ctx, r)
    f = Buf(f"porch_plant_{k + 1}", X.EXT); c = Vector((x, y, zt + 0.190)); R = 0.222; dark = (6, 9, 8, 10); mid = (4, 5, 1, 13, 10, 6); fresh = (0, 3, 7, 12, 14)
    b2 = lambda v: 1 + 0.055 * noise.noise(v * 2.1 + Vector((k * 5, 0, 0))) + 0.035 * noise.noise(v * 6.3)
    nu, nv = 18, 12                                           # dark inside, so nobody looks through the ball
    core = lambda i, j: (Vector((math.cos(2 * math.pi * i / nu) * math.cos(math.pi * (j / nv - 0.5)), math.sin(2 * math.pi * i / nu) * math.cos(math.pi * (j / nv - 0.5)), math.sin(math.pi * (j / nv - 0.5)))))
    for j in range(nv):
        for i in range(nu): V = [core(i, j), core(i + 1, j), core(i + 1, j + 1), core(i, j + 1)]; f.face([tuple(c + v * (R * 0.85 * b2(v))) for v in V], [tuple(v) for v in V], [(0.53 + 0.12 * (a % 2), 0.53 + 0.12 * (a // 2)) for a in range(4)], "ext_leaf")
    N = 2300
    for i in range(N):
        v = Vector(X.norm((lambda zc, a: (math.sqrt(1 - zc * zc) * math.cos(a), math.sqrt(1 - zc * zc) * math.sin(a), zc))(1 - 2 * (i + 0.5) / N, i * 2.399963)));
        if v.z < -0.86: continue
        dep = rnd.random(); rr = R * b2(v) * (0.87 + 0.13 * dep); t = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0.35, 1))); t = (t - v * t.dot(v)).normalized(); d = (t + v * rnd.uniform(0.25, 1.05)).normalized(); l = rnd.uniform(0.019, 0.031)
        leaf(f, c + v * (rr - l * 0.35), d, (v + t * -0.3).normalized(), l, l * rnd.uniform(0.62, 0.78), rnd.choice(dark if dep < 0.35 else mid if dep < 0.86 or v.z < 0 else fresh))
    f.tube([(x, y, zt - 0.03), (x + 0.004, y, zt + 0.05)], 0.011, "ext_soil", 7)
    for i in range(46):                                       # low white flowers with small leaves, a few hang over the rim
        a = 2 * math.pi * i / 46 + rnd.uniform(-0.05, 0.05); e = g / max(abs(math.cos(a)), abs(math.sin(a))) * rnd.uniform(0.80, 1.13); p = Vector((x, y, 0)) + rot @ Vector((e * math.cos(a), e * math.sin(a), 0)); over = e > g * 1.0; p.z = zt + (rnd.uniform(-0.030, 0.012) if over else rnd.uniform(0.004, 0.034)); out = (rot @ Vector((math.cos(a), math.sin(a), 0))).normalized()
        if over: p += out * 0.022
        for _ in range(7):
            d = (out * rnd.uniform(-0.3, 1) + Vector((rnd.gauss(0, 0.7), rnd.gauss(0, 0.7), rnd.uniform(-0.3, 0.5)))).normalized(); l = rnd.uniform(0.018, 0.030); leaf(f, p + Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), rnd.uniform(-0.026, 0.0))), d, (Vector((0, 0, 1)) + out * 0.5).normalized(), l, l * 0.5, rnd.choice(mid + fresh))
        if rnd.random() < 0.78: flower(f, p + out * 0.006 + Vector((0, 0, 0.012)), (Vector((0, 0, 1)) + out * rnd.uniform(0.3, 1.2) + Vector((rnd.gauss(0, 0.25), rnd.gauss(0, 0.25), 0))).normalized(), rnd.uniform(0.013, 0.018), rnd)
    f.obj(ctx, r)


def flower(b, p, n, R, rnd):
    """Five round petals, slightly cupped, and a yellow eye."""
    t = n.cross(Vector((0.3, 0.9, 0.1))).normalized(); s = n.cross(t); a0 = rnd.uniform(0, 6.28); at = lambda a, q, h: tuple(p + (t * math.cos(a) + s * math.sin(a)) * (R * q) + n * (R * h))
    for i in range(5):
        a = a0 + 2 * math.pi * i / 5; w = 0.60; h = rnd.uniform(0.05, 0.22); b.face([at(a, 0.08, 0), at(a - w * 0.72, 0.62, h * 0.5), at(a - w * 0.55, 0.96, h), at(a, 1.06, h * 0.8), at(a + w * 0.55, 0.96, h), at(a + w * 0.72, 0.62, h * 0.5)], tuple((n + (t * math.cos(a) + s * math.sin(a)) * -0.2).normalized()), [(0, 0)] * 6, "ext_flower")
    b.face([at(2 * math.pi * i / 6, 0.17, 0.07) for i in range(6)], tuple(n), [(0, 0)] * 6, "ext_flower_eye")


# ------------------------------------------------------------------ swing
def _swing(ctx, r):
    """Slatted swing seat for two on four chains. The whole swing turns about the axis through its two ceiling hooks (hinge with gravity)."""
    cx, cy = SWING; hz = CEIL - 0.062; W = 0.70; m = "ext_swing_paint"; b = Buf("porch_hooks", X.EXT)
    for s in (-1, 1):                                         # screwed plate with an eye
        x = cx + s * W; b.box((x - 0.045, cy - 0.028, CEIL - 0.006), (x + 0.045, cy + 0.028, CEIL + 0.001), BLACK, 0.002); b.tube([(x, cy + 0.017 * math.sin(a), CEIL - 0.030 + 0.026 * -math.cos(a)) for a in (2 * math.pi * i / 14 for i in range(14))], 0.0048, BLACK, 7, closed=True, up=(1, 0, 0))
        for q in (-0.032, 0.032): b.lathe([(0.0, CEIL - 0.0105), (0.003, CEIL - 0.0105), (0.0075, CEIL - 0.0095), (0.0085, CEIL - 0.006)], "ext_galv", Matrix.Translation((x + q, cy, 0)), 10)
    b.obj(ctx, r)
    w = Buf("porch_swing", X.EXT); S = DECK_Z + 0.435 - hz; A = math.radians(5); B = math.radians(17); seat = Matrix.Translation((0, 0.157, S)) @ Matrix.Rotation(A, 4, "X"); back = Matrix.Translation((0, 0.152, S + 0.022)) @ Matrix.Rotation(-B, 4, "X"); hw = 0.68
    box = lambda M, lo, hi, g, bev=0.003, sd=0: w.box(lo, hi, m, bev, g, sd, M)
    for i, x in enumerate((-hw + 0.03, 0.0, hw - 0.03)): box(seat, (x - 0.019, -0.50, -0.080), (x + 0.019, 0.02, -0.021), "y", sd=i)                                # seat: y runs from -0.5 (front) to 0, tilted back
    for i in range(6): y = -0.505 + i * 0.0855; box(seat, (-hw, y, -0.020), (hw, y + 0.075, 0.0), "x", 0.004, 10 + i)
    box(seat, (-hw, -0.522, -0.078), (hw, -0.5055, -0.004), "x", 0.004, 18)
    for i, x in enumerate((-hw + 0.03, 0.0, hw - 0.03)): box(back, (x - 0.019, 0.022, -0.10), (x + 0.019, 0.060, 0.55), "z", sd=20 + i)                                  # back
    box(back, (-hw, -0.004, 0.485), (hw, 0.021, 0.570), "x", 0.005, 24); box(back, (-hw, -0.004, 0.035), (hw, 0.021, 0.095), "x", 0.004, 25); n = 15; p = (2 * hw - 0.02) / n
    for i in range(n): x = -hw + 0.01 + (i + 0.5) * p; box(back, (x - 0.026, 0.002, 0.096), (x + 0.026, 0.018, 0.484), "z", 0.003, 30 + i)
    zf = seat @ Vector((0, -0.485, 0)); za = S + 0.235                                                                    # arms
    for s in (-1, 1):
        x = s * (hw - 0.012); box(Matrix.Translation((x, zf.y, 0)), (-0.019, -0.022, zf.z - 0.070), (0.019, 0.022, za - 0.012), "z", 0.003, 50 + s); box(Matrix.Translation((x, 0, za)) @ Matrix.Rotation(math.radians(2), 4, "X"), (-0.046, zf.y - 0.050, -0.012), (0.046, 0.232, 0.012), "y", 0.005, 53 + s)
        fr, bk = Vector((s * W, zf.y + 0.005, za + 0.024)), Vector((s * W, 0.262, za + 0.030))                            # chains to eye bolts in front of and behind the arm
        for q, yb in ((fr, zf.y + 0.005), (bk, 0.262)):
            chain(w, (s * W, 0, -0.004), tuple(q), 0.0405, 0.0027, BLACK, 0.56, 8, 5)
            w.tube([(q.x, q.y, q.z + 0.006), (q.x, q.y, zf.z - 0.095 if yb < 0 else S - 0.02)], 0.0042, BLACK, 6, up=(1, 0, 0)); w.tube([(q.x, q.y + 0.013 * math.sin(a), q.z + 0.013 * math.cos(a)) for a in (2 * math.pi * i / 10 for i in range(10))], 0.0034, BLACK, 5, closed=True, up=(1, 0, 0))
        w.box((min(s * (hw - 0.02), s * (W + 0.012)), 0.251, S - 0.030), (max(s * (hw - 0.02), s * (W + 0.012)), 0.273, S - 0.008), BLACK, 0.002)      # rear cross strap
        w.box((min(s * (hw - 0.02), s * (W + 0.012)), zf.y - 0.010, zf.z - 0.098), (max(s * (hw - 0.02), s * (W + 0.012)), zf.y + 0.020, zf.z - 0.088), BLACK, 0.002)
    off = (min(p[1] for p in w.V) + max(p[1] for p in w.V)) / 2; w.V = [(p[0], p[1] - off, p[2]) for p in w.V]      # physics takes the middle of the mesh as its centre of mass: straight below the hooks it hangs at rest
    o = w.obj(ctx, r); o.location = (cx, cy, hz); o["id"] = "porch_swing"
    ctx.hs(o, {"joint": "hinge", "axis": "x", "min": -13, "max": 13, "name": "porch swing", "feel": "generic", "mass": 31, "gravity": True, "friction": 0.25, "damping": 1.1, "stop": 0.05, "latch": False, "soft": False, "behavior": "porch_swing"})
    for M, lo, hi in ((seat, (-hw, -0.52, -0.075), (hw, 0.02, 0.0)), (back, (-hw, -0.005, 0.0), (hw, 0.060, 0.570)), (Matrix.Identity(4), (-hw - 0.05, zf.y - 0.05, za - 0.02), (-hw + 0.04, 0.237, za + 0.012)), (Matrix.Identity(4), (hw - 0.04, zf.y - 0.05, za - 0.02), (hw + 0.05, 0.237, za + 0.012))):
        c = M @ Vector([(lo[i] + hi[i]) / 2 for i in range(3)]); ctx.col(o, [hi[i] - lo[i] for i in range(3)], c, [math.degrees(a) for a in M.to_euler()])["room"] = X.EXT
    for i, s in enumerate((-1, 1)): e = ctx.fx(f"porch_swing_seat_{i + 1}", {"seat": True, "eye": 0.74, "name": "porch swing"}, (s * 0.33, -0.063, S + 0.045), o); e["room"] = X.EXT
    for i, sx in enumerate((-1, 1)):                          # an equal pair of ink blue pillows leaning in the corners of the back
        c = hl.cushion(f"porch_swing_pillow_{i + 1}", (0.42, 0.42, 0.135), tuple(back @ Vector((sx * 0.405, -0.078, 0.268))), ctx.mat("liv_linen_blue"), o, puff=0.60, res=16, wrinkle=0.004, seed=11 + i, rot=(90 - math.degrees(B) - 3, 0, sx * -4)); c["room"] = X.EXT
    for i, (sx, name, size, at, rot, puff) in enumerate(((0, "cushion", (1.28, 0.49, 0.062), (0, -0.265, 0.031), (0, 0, 0), 0.22),)):
        c = hl.cushion("porch_swing_" + name, size, tuple(seat @ Vector(at)), ctx.mat("ext_canvas"), o, puff=puff, res=20, wrinkle=0.003, seed=4, rot=(math.degrees(A), 0, 0)); c["room"] = X.EXT


# ------------------------------------------------------------------ colliders
def _colliders(ctx, r):
    c = lambda lo, hi, rot=None: ctx.hs(X.col(ctx, r, lo, hi, X.EXT, rot), {"mat": "stone"})
    c((DX0, DY, GRADE - BURY), (DX1, -0.10, DECK_Z))
    for i in range(2): c((SX0 - 0.012, FACE_Y - (i + 1) * RUN - 0.03, GRADE - BURY), (SX1 + 0.012, FACE_Y - i * RUN, DECK_Z - (i + 1) * RISE))
    w = lambda lo, hi, rot=None: ctx.hs(X.col(ctx, r, lo, hi, X.EXT, rot), {"mat": "wood"})
    for x in COLS: w((x - SHAFT - 0.01, CY - SHAFT - 0.01, DECK_Z), (x + SHAFT + 0.01, CY + SHAFT + 0.01, BEAM_Z))
    w((COLS[0] - BEAM, CY - BEAM, BEAM_Z), (COLS[3] + BEAM, CY + BEAM, CEIL)); w((COLS[0] - BEAM, CY, CEIL), (COLS[3] + BEAM, -0.10, CEIL + 0.05))
    for x in (COLS[0], COLS[3]): w((x - BEAM, CY, BEAM_Z), (x + BEAM, -0.10, CEIL))
    a = math.degrees(math.atan(X.PK)); ym = (X.PY - 0.1) / 2; L = (-0.1 - X.PY) / PC; z = X.porch_z(ym) - 0.05 / PC
    ctx.hs(X.col(ctx, r, (X.PX0, ym - L / 2, z - 0.05), (X.PX1, ym + L / 2, z + 0.05), X.EXT, (a, 0, 0)), {"mat": "metal"})
    for x in (4.985, 6.625): c((x - 0.19, -0.65, DECK_Z), (x + 0.19, -0.27, DECK_Z + 0.47))
