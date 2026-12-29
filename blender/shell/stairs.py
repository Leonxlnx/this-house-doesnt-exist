"""Staircase of the house: two U-shaped stairs above each other, landings, balustrades, panelling, the cupboard below,
and every open floor edge of F2 and the loft (nosing, fascia, guard rail).

build(ctx, house) returns a list of root Empties, one per room (f1_foyer, f2_hall, f3_loft). World coordinates.

Naming of the parts (z rises, d = direction of travel in y):
  A1  F1 -> landing 1, south, x 7.0 to 8.15     A2  landing 1 -> F2, north, x 8.25 to 9.34
  A3  F2 -> landing 2, south, above A1          A4  landing 2 -> loft, north, above A2
Construction: housed (closed) stringers with a cap that carries the balusters, bullnosed oak treads, white risers,
post-to-post oak rails with easings, box newels. All sloped parts are offsets of the nosing line and are cut plumb.
"""
import math, os, sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import hl
import common_shell as cs
from common_shell import Buf, chamfered, frame

OAK, TRIM, WALL = "oak_stair", "paint_trim_white", "paint_wall_white"
NOSE = 0.028                 # tread overhang
TREAD = 0.032                # tread thickness
UP, DOWN, SOFFIT = 0.046, 0.237, 0.220     # string top, string bottom, soffit: distances from the nosing line, square to it
CAP = 0.018                  # cap on top of the string
STR = 0.045                  # string thickness
RAIL = 0.89                  # rail centre above the nosing line (plumb): top of the rail at 0.93
GUARD = 0.925                # rail centre above a level floor
SPACING = 0.100              # baluster centres
BAL = 0.032                  # square baluster
NEWEL = 0.120

XW = 7.0225                  # centre line of the outer (west) string and guard
XE = 9.34                    # east wall face
X_IN_LOW = 8.1525            # centre line of the inner string of the lower flights
X_IN_UP = 8.2475             # and of the upper flights
XN = 8.20                    # shared newels in the well
WALL_S = 0.10                # south wall face

PEG_Z, PEG_TOP, PEG_SHELF, PEGS = 1.700, 1.960, (2.500, 3.735), (2.800, 3.440)       # cupboard: axis of the pegs, upper side of the high shelf, from where to where (y), the two pegs (closets.py hangs the coats)

class Flight:
    def __init__(self, y0, y1, z0, n, rise, d):
        self.y0, self.y1, self.z0, self.n, self.rise, self.d = y0, y1, z0, n, rise, d
        self.run = abs(y1 - y0) / (n - 1); self.k = rise / self.run; self.cos = 1 / math.sqrt(1 + self.k * self.k); self.z1 = z0 + n * rise
    def s(self, y): return (y - self.y0) * self.d
    def nose(self, y): return self.z0 + self.rise + (self.s(y) + NOSE) * self.k          # nosing line
    def y_at(self, z): return self.y0 + self.d * ((z - self.z0 - self.rise) / self.k - NOSE)

R1, R2 = 3.40 / 19, (6.49 - 3.40) / 17
L1, L2 = 10 * R1, 3.40 + 9 * R2
A1 = Flight(4.40, 2.00, 0.0, 10, R1, -1)
A2 = Flight(2.00, 4.136, L1, 9, R1, 1)
A3 = Flight(4.40, 2.264, 3.40, 9, R2, -1)
A4 = Flight(2.00, 3.87, L2, 8, R2, 1)

# ------------------------------------------------------------------ parts
def x_bar(b, pts, x0, x1, mat, caps=(False, False), seed=None):
    """Outline in the (y, z) plane pulled along x."""
    b.sweep([(x0, 0, 0), (x1, 0, 0)], pts, mat, caps=caps, seed=seed)

def bullnose(tip, back, top, t, d):
    """Board outline in (y, z) with a half-round front edge. tip: y of the front, back: y of the rear, d: direction into the board."""
    r = t / 2; return [(back, top - t), (tip + d * r, top - t)] + [(tip + d * (r - r * math.cos(a)), top - r + r * math.sin(a)) for a in (math.radians(-67.5 + 22.5 * i) for i in range(7))] + [(tip + d * r, top), (back, top)]

def steps(b, f, x0, x1, seed):
    """Treads, risers and the small cove below each nosing."""
    for k in range(f.n):
        y, z = f.y0 + f.d * k * f.run, f.z0 + k * f.rise; top = z + f.rise; e = y + f.d * 0.018
        b.box((x0, min(y, e), z), (x1, max(y, e), top - 0.022 if k == f.n - 1 else top - TREAD), TRIM, 0.0004, "x", skip="-z+z" + ("+y" if f.d > 0 else "-y") + "-x+x")
        zt = top - (TREAD if k < f.n - 1 else 0.022); c = 0.013
        cove = [(y, zt), (y, zt - c)] + \
               [(y - f.d * (0.002 + (c - 0.002) * (1 - math.cos(a))), zt - c + (c - 0.002) * math.sin(a)) for a in (math.radians(22.5 * i) for i in range(5))] + [(y - f.d * c, zt)]
        x_bar(b, cove, x0, x1, TRIM)
        if k < f.n - 1:
            x_bar(b, bullnose(y - f.d * NOSE, y + f.d * (f.run + 0.018), top, TREAD, f.d), x0 - 0.004, x1 + 0.004, OAK, seed=seed + k)

def edge_board(b, path, z_bottom, fascia=True, seed=0, wrap=None):
    """Nosing board and white fascia along an open floor edge. path at floor height, the floor is on the LEFT."""
    t = 0.022; r = t / 2; p = [(cs.EDGE_BACK, -t), (-NOSE + r, -t)] + [(-NOSE + r - r * math.cos(a), -r + r * math.sin(a)) for a in (math.radians(-67.5 + 22.5 * i) for i in range(7))] + [(-NOSE + r, 0), (cs.EDGE_BACK, 0)]
    b.sweep(path, p, OAK, seed=seed, skip=(len(p) - 1,))
    if fascia:
        z = path[0][2]; h = z_bottom - z; b.sweep(path, chamfered(-0.016, 0.0, h, -t, 0.002), TRIM, skip=(2, 3, 4))
        b.sweep(path, [(-0.0155, h - 0.004), (-0.022, h - 0.004), (-0.024, h), (-0.024, h + 0.018), (-0.021, h + 0.024), (-0.017, h + 0.027), (-0.0155, h + 0.027)], TRIM, skip=(6,))

def string(b, f, x, ya, yb, level=None, w=STR, down=DOWN, cap=0.075, z_level=None, caps=(True, True)):
    """Closed string along the nosing line of f from ya to yb. level: go on level along the landing to this y (one mitred piece).
    Returns the path of the nosing line (used for the balusters)."""
    pts = [(x, ya, f.nose(ya))]
    if level is None: pts.append((x, yb, f.nose(yb)))
    else: pts += [(x, f.y_at(z_level), z_level), (x, level, z_level)]
    e = ((0, 1, 0), (0, 1, 0))
    b.sweep(pts, chamfered(-w / 2, w / 2, -down, UP, 0.0025), TRIM, skip=(4,) if cap else (), ends=e, caps=caps)
    if cap:
        c = cap / 2; b.sweep(pts, [(-c + 0.003, UP), (c - 0.003, UP), (c, UP + 0.003), (c, UP + CAP - 0.007), (c - 0.0025, UP + CAP - 0.002), (c - 0.007, UP + CAP), (-c + 0.007, UP + CAP), (-c + 0.0025, UP + CAP - 0.002), (-c, UP + CAP - 0.007), (-c, UP + 0.003)], TRIM, ends=e)
    return pts

_h = [(0.0175, -0.031), (0.0195, -0.029), (0.0195, -0.0215), (0.0212, -0.0165), (0.0255, -0.0115), (0.0290, -0.0065), (0.0302, 0.001), (0.0290, 0.0095), (0.0255, 0.0175), (0.0195, 0.0245), (0.0110, 0.0292)]
RAIL_PROF = _h + [(0.0, 0.031)] + [(-x, z) for x, z in _h[::-1]]

def z_on(path, c, ax):
    """Height and slope factor (1 / cos) of a polyline at coordinate c of axis ax."""
    for p, q in zip(path, path[1:]):
        lo, hi = sorted((p[ax], q[ax]))
        if lo - 1e-6 <= c <= hi + 1e-6 and hi - lo > 1e-6:
            t = (c - p[ax]) / (q[ax] - p[ax]); k = (q[2] - p[2]) / (q[ax] - p[ax]); return p[2] + t * (q[2] - p[2]), math.sqrt(1 + k * k)
    e = min((path[0], path[-1]), key=lambda p: abs(p[ax] - c)); return e[2], 1.0

def handrail(b, pts, seed, post=None):
    """Oak rail through the given centre points, corners eased. Returns the smooth path.
    post: x of the shared newels in the well, 47 mm beside the rail. Of the cut ends only what shows beside the newel is made: a whole one lies mostly inside it, took its light from there and was black."""
    P = hl.fillet_path(pts, 0.32, 7) if len(pts) > 2 else [tuple(p) for p in pts]
    ax = 1 if abs(pts[-1][1] - pts[0][1]) > abs(pts[-1][0] - pts[0][0]) else 0; n = (0, 1, 0) if ax else (1, 0, 0)
    b.sweep(P, RAIL_PROF, OAK, seed=seed, sharp=48, ends=(n, n), caps=(post is None,) * 2)
    if post is not None:
        s = 1 if pts[0][0] > post else -1; edge = s * (post - pts[0][0]) + NEWEL / 2; prof = [(s * x, z) for x, z in RAIL_PROF]; cut = []        # x outwards from the axis of the rail; the newel ends at edge
        for (xa, za), (xb, zb) in zip(prof, prof[1:] + prof[:1]):
            if xa > edge: cut.append((xa, za))
            if (xa > edge) != (xb > edge): cut.append((edge, za + (zb - za) * (edge - xa) / (xb - xa)))
        for q, o, f in ((P[0], P[1], -1), (P[-1], P[-2], 1)):
            k = math.sqrt(1 + ((q[2] - o[2]) / (q[1] - o[1])) ** 2); f = f if P[-1][1] > P[0][1] else -f
            b.poly((q[0], q[1], q[2]), (s, 0, 0), (0, 0, 1), (0, f, 0), [(x, z * k) for x, z in cut], [], OAK)
    return P

def balusters(b, line, rail, foot, c0, c1, ax):
    """Square balusters between two posts whose faces are at c0 and c1. line: fixed coordinate, foot(c) -> z of the surface below."""
    n = max(1, round(abs(c1 - c0) / SPACING)); h = BAL / 2
    for i in range(1, n):
        c = c0 + (c1 - c0) * i / n; z, k = z_on(rail, c, ax); lo, hi = foot(c) - 0.014, z - 0.031 * k + 0.012
        x, y = (line, c) if ax else (c, line); b.box((x - h, y - h, lo), (x + h, y + h, hi), TRIM, 0.0018, "z", skip="-z+z")

def shoe(b, p, q):
    """Low bottom rail of a level guard, standing on the floor."""
    b.sweep([p, q], [(-0.034, 0), (0.034, 0), (0.034, 0.012), (0.031, 0.0165), (0.026, 0.019), (-0.026, 0.019), (-0.031, 0.0165), (-0.034, 0.012)], TRIM, skip=(0,))

def rosette(b, p, n):
    """Oak block where a rail dies into a wall."""
    M = cs.wall_frame(p, n); b.box((-0.046, -0.016, -0.046), (0.046, 0, 0.046), OAK, 0.004, "z", 31, M, skip="+y"); b.box((-0.038, -0.021, -0.038), (0.038, -0.015, 0.038), OAK, 0.003, "z", 32, M, skip="+y")

def newel(b, x, y, z0, z1, plinth=True, hung=False):
    """Box newel, 0.12 square. z0 = bottom of the shaft, z1 = top of the cap. hung: a turned-off drop below the string."""
    h = NEWEL / 2; b.box((x - h, y - h, z0), (x + h, y + h, z1 - 0.03), TRIM, 0.0035, "z", skip="+z" if hung else "-z+z")
    def ring(z, over, t, bev): b.box((x - h - over, y - h - over, z), (x + h + over, y + h + over, z + t), TRIM, bev, "x")
    if plinth: ring(z0, 0.014, 0.165, 0.005); ring(z0 + 0.150, 0.020, 0.018, 0.006)
    if hung: b.box((x - h + 0.012, y - h + 0.012, z0 - 0.022), (x + h - 0.012, y + h - 0.012, z0), TRIM, 0.004, "x", skip="+z")
    ring(z1 - 0.150, 0.007, 0.016, 0.004); ring(z1 - 0.052, 0.009, 0.016, 0.004); ring(z1 - 0.037, 0.021, 0.022, 0.006)
    r, q = h + 0.015, 0.018; A = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]; B = [(x - q, y - q), (x + q, y - q), (x + q, y + q), (x - q, y + q)]; za, zb = z1 - 0.0155, z1
    for i in range(4):                                    # low pyramid
        j = (i + 1) % 4; nx, ny = (A[i][0] + A[j][0]) / 2 - x, (A[i][1] + A[j][1]) / 2 - y; l = math.hypot(nx, ny)
        b.quad([(*A[i], za), (*A[j], za), (*B[j], zb), (*B[i], zb)], cs._norm((nx / l * (zb - za), ny / l * (zb - za), r - q)), TRIM)
    b.quad([(*p, zb) for p in B], (0, 0, 1), TRIM)

def frames(b, M, pieces, t=0.012, mat=TRIM):
    """Flat panel frame members in a wall frame (front -Y). pieces: (x0, x1, z0, z1)."""
    for x0, x1, z0, z1 in pieces: b.box((x0, -t, z0), (x1, 0, z1), mat, 0.0015, "z" if z1 - z0 > x1 - x0 else "x", M=M, skip="+y")

def soffit(b, f, x0, x1, ya, yb):
    """Drywall below a flight, from ya (low end) to yb."""
    o = SOFFIT / f.cos; u = (0, f.d * f.cos, f.k * f.cos); n = (0, f.d * f.k * f.cos, -f.cos)
    cs.drywall(b, (0, ya, f.nose(ya) - o), (1, 0, 0), u, n, (x0, x1), (0, abs(yb - ya) / f.cos), [], WALL)

def bench(b, z, h, seed):
    """Built-in bench between the landing and the south wall, y 0.10 to 0.90."""
    x0, x1, y = XW + STR / 2, XE, 0.888
    b.quad([(x0, y, z), (x1, y, z), (x1, y, z + h - 0.03), (x0, y, z + h - 0.03)], (0, 1, 0), TRIM)
    M = cs.wall_frame((0, y, 0), (0, 1)); w = 0.075; n = 4; st = [(x1 - x0 - w) * i / n for i in range(n + 1)]          # local x runs towards -X world
    frames(b, M, [(-x1 + s, -x1 + s + w, z + 0.10, z + h - 0.03) for s in st] + [(-x1 + st[i] + w, -x1 + st[i + 1], z + h - 0.03 - w, z + h - 0.03) for i in range(n)] + [(-x1 + st[i] + w, -x1 + st[i + 1], z + 0.10, z + 0.215) for i in range(n)])
    b.box((x0, WALL_S, z + h - 0.03), (x1, 0.925, z + h), OAK, 0.005, "x", seed, skip="-x+x-y")
    return z + h

# ------------------------------------------------------------------ colliders
def step_cols(ctx, root, room, f, x0, x1):
    for k in range(f.n - 1):
        a, c = f.y0 + f.d * (k * f.run - NOSE), f.y0 + f.d * (k + 1) * f.run; z = f.z0 + (k + 1) * f.rise
        cs.col(ctx, root, (x0, min(a, c), z - f.rise - 0.05), (x1, max(a, c), z), room)

def slope_col(ctx, root, room, f, x, ya, yb, lo, hi, w=STR):
    cs.col_hull(ctx, root, [(ya, f.nose(ya) + lo), (yb, f.nose(yb) + lo), (yb, f.nose(yb) + hi), (ya, f.nose(ya) + hi)], x - w / 2, x + w / 2, room)

# ------------------------------------------------------------------ the storeys
def _foyer(ctx, root):
    room = "f1_foyer"; b = Buf("stairs_f1", room); p = Buf("stairs_f1_walls", room); xl = XW + STR / 2
    f2 = cs.F2      # the edge of the floor above closes the foyer: it is in the picture from the first step on, and the upper hall comes later
    edge_board(b, [(4.66, 4.60, f2), (7.0, 4.60, f2), (7.0, 4.40, f2)], cs.C1, seed=301)
    xw = 8.129; p.quad([(7.0, 4.40, cs.C1), (xw, 4.40, cs.C1), (xw, 4.40, 3.38), (7.0, 4.40, 3.38)], (0, -1, 0), TRIM); p.quad([(xw, 4.136, cs.C1), (xw, 4.40, cs.C1), (xw, 4.40, 3.38), (xw, 4.136, 3.38)], (-1, 0, 0), TRIM)
    xe = 8.235; p.quad([(xw, 4.136, cs.C1), (xe, 4.136, cs.C1), (xe, 4.136, 3.38), (xw, 4.136, 3.38)], (0, -1, 0), TRIM); p.quad([(xw, 4.136, cs.C1), (xe, 4.136, cs.C1), (xe, 4.16, cs.C1), (xw, 4.16, cs.C1)], (0, 0, -1), TRIM)      # end of the floor between the top riser of A2 and the well
    # ---- flights, strings
    steps(b, A1, xl, 8.13, 100); steps(b, A2, X_IN_UP + STR / 2, XE - 0.018, 130)
    outer = string(b, A1, XW, 4.38, None, level=WALL_S, z_level=L1)
    string(b, A1, 8.1825, 4.425, 2.0, w=0.105, down=0.36, cap=0.0)          # inner string and filler up to the panelled wall
    b.sweep([(8.1825, 4.428, A1.nose(4.428)), (8.1825, 2.0, A1.nose(2.0))], chamfered(-0.0555, 0.0525, UP, UP + 0.014, 0.004), TRIM, ends=((0, 1, 0), (0, 1, 0)))
    inner = string(b, A2, X_IN_UP, 2.0, 4.137)
    string(b, A2, XE - 0.009, 2.0, 4.137, w=0.018, cap=0.0)                   # skirt on the wall
    # ---- landing 1
    edge_board(b, [(8.13, 2.0, L1), (xl, 2.0, L1)], 0, fascia=False, seed=151)
    cs.boards(lambda r: b, [(room, xl, 8.13, 0.88, 2.0 - cs.EDGE_BACK), (room, 8.13, XE, 0.88, 2.0)], cs.board_rows(6.9, 9.5, 0.80, 2.1, 77, lo=1.1, hi=2.4), L1, "floor_oak")
    top = bench(b, L1, 0.45, 161)
    cs.baseboard(b, [(xl, 0.900, L1), (XE, 0.900, L1), (XE, 2.0, L1)], caps=(True, True))
    # ---- newels, rails
    newel(b, XW, 4.42, 0.0, 1.300); newel(b, XW, 1.941, 0.0, L1 + 1.075); newel(b, XN, 2.05, L1 - 0.30, L1 + 1.350, plinth=False, hung=True)
    lo, hi = 4.36, 2.00
    r = handrail(b, [(XW, lo, A1.nose(4.29) + RAIL), (XW, 4.29, A1.nose(4.29) + RAIL), (XW, 2.10, A1.nose(2.10) + RAIL), (XW, hi, A1.nose(2.10) + RAIL)], 201)
    foot = lambda c: (lambda z, k: z + (UP + CAP) * k)(*z_on(outer, c, 1))
    balusters(b, XW, r, foot, lo, hi, 1)
    r = handrail(b, [(XW, 1.88, L1 + GUARD), (XW, WALL_S, L1 + GUARD)], 202); balusters(b, XW, r, foot, 1.88, WALL_S, 1); rosette(b, (XW, WALL_S, L1 + GUARD), (0, 1))
    z = A2.nose(4.10) + RAIL
    r = handrail(b, [(X_IN_UP, 2.11, A2.nose(2.17) + RAIL), (X_IN_UP, 2.17, A2.nose(2.17) + RAIL), (X_IN_UP, 4.10, z), (X_IN_UP, 4.40, z)], 203, post=XN)
    balusters(b, X_IN_UP, r, lambda c: 3.40 + 0.019 if c > 4.12 else (lambda z, k: z + (UP + CAP) * k)(*z_on(inner, c, 1)), 2.11, 4.40, 1)
    shoe(b, (X_IN_UP, 4.110, 3.40), (X_IN_UP, 4.40, 3.40))
    # ---- panelling below A1 and the landing (faces west)
    xp = 7.022; bot = lambda y: A1.nose(y) - DOWN / A1.cos; yf = A1.y_at(DOWN / A1.cos); zl = L1 - DOWN
    yj = A1.y_at(L1 + DOWN / A1.cos - DOWN)                 # where the sloped lower edge of the string meets the level one
    p.poly((xp, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), [(yf + 0.02, 0), (yf + 0.02, 0.01), (yj, zl + 0.02), (WALL_S, zl + 0.02), (WALL_S, 0)], [], TRIM)
    M = cs.wall_frame((xp, 0, 0), (-1, 0)); w = 0.072         # local x runs towards -Y world
    st = [(1.88 - w, 1.88), (1.30, 1.30 + w), (0.70, 0.70 + w), (WALL_S, WALL_S + w)]
    frames(p, M, [(-c, -a, 0.12, zl + 0.01) for a, c in st] + [(-st[i][0], -st[i + 1][1], zl - w, zl + 0.01) for i in range(3)] + [(-st[i][0], -st[i + 1][1], 0.12, 0.215) for i in range(3)])
    for a in (2.0, 2.53, 3.06, 3.59): frames(p, M, [(-a - w, -a, 0.12, bot(a + w) + 0.02)])
    for a, c in ((2.0 + w, 2.53), (2.53 + w, 3.06), (3.06 + w, 3.59), (3.59 + w, 4.05)): frames(p, M, [(-c, -a, 0.12, 0.215)])
    k = A1.cos; b.sweep([(xp - 0.006, 4.12, A1.nose(4.12)), (xp - 0.006, 2.0, A1.nose(2.0))], chamfered(-0.0065, 0.0065, -DOWN - w * 0.94, -DOWN + 0.01, 0.0015), TRIM, ends=((0, 1, 0), (0, 1, 0)))
    cs.baseboard(p, [(xp, WALL_S, 0), (xp, 1.88, 0)], caps=(False, False)); cs.baseboard(p, [(xp, 2.0, 0), (xp, 4.30, 0)], caps=(False, True))
    # ---- panelled wall between the flights (faces west), up to the string of A2
    xs = 8.235; t2 = lambda y: A2.nose(y) - DOWN / A2.cos; b1 = lambda y: A1.nose(y) + UP / A1.cos; yn = 4.16
    ys = 2.05                                              # here the two strings part and the panel begins
    while t2(ys) < b1(ys): ys += 0.005
    p.poly((xs, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), [(ys, b1(ys) - 0.002), (yn, b1(yn) - 0.03), (yn, 3.052), (4.137, 3.052), (4.137, t2(4.137) + 0.02), (ys, t2(ys) + 0.02)], [], TRIM)
    M = cs.wall_frame((xs, 0, 0), (-1, 0)); e = ((0, 1, 0), (0, 1, 0))
    for a in (2.62, 3.10, 3.58, yn - w): frames(p, M, [(-a - w, -a, b1(a + w) - 0.03, min(t2(a) + 0.02, 3.052))])
    y2 = min(yn, 4.02); p.sweep([(xs - 0.006, ys + 0.04, A2.nose(ys + 0.04)), (xs - 0.006, y2, A2.nose(y2))], chamfered(-0.0065, 0.0065, -DOWN - w * 0.94, -DOWN + 0.01, 0.0015), TRIM, ends=e)
    p.sweep([(xs - 0.006, yn - 0.0012, A1.nose(yn - 0.0012)), (xs - 0.006, ys + 0.046, A1.nose(ys + 0.046))], chamfered(-0.0070, 0.0070, UP, UP + w * 0.94, 0.0015), TRIM, skip=(0,), ends=e)
    # ---- cupboard under A2
    _cupboard(ctx, root, p, room, xs, yn)
    # ---- colliders
    step_cols(ctx, root, room, A1, 7.0, 8.15); step_cols(ctx, root, room, A2, 8.225, XE)
    cs.col(ctx, root, (7.0, WALL_S, L1 - 0.23), (XE, 2.0, L1), room); cs.col(ctx, root, (7.0, WALL_S, L1), (XE, 0.90, top), room)
    x0, x1 = 7.0, 7.045
    cs.col_hull(ctx, root, [(4.36, 0), (4.36, 1.16), (2.0, 2.72), (2.0, 0)], x0, x1, room); cs.col(ctx, root, (x0, WALL_S, 0), (x1, 1.94, L1 + 0.956), room)
    slope_col(ctx, root, room, A2, X_IN_UP, 2.05, 4.137, -0.28, RAIL + 0.035); cs.col(ctx, root, (8.225, 4.137, 3.40), (8.27, 4.40, 4.33), room)
    cs.col_hull(ctx, root, [(4.16, 0), (4.16, 3.05), (2.05, 1.80), (2.05, 0)], 8.15, 8.27, room)
    cs.col_hull(ctx, root, [(4.42, 0), (4.42, 0.24), (4.16, 0.42), (4.16, 0)], 8.13, 8.235, room)
    for x, y, a, c in ((XW, 4.42, 0, 1.30), (XW, 1.94, 0, L1 + 1.075), (XN, 2.05, L1 - 0.3, L1 + 1.35)): cs.col(ctx, root, (x - 0.06, y - 0.06, a), (x + 0.06, y + 0.06, c), room)
    b.obj(ctx, root); p.obj(ctx, root)
    c = hl.cushion("landing_bench_cushion", (XE - xl - 0.05, 0.74, 0.075), ((XE + xl) / 2, 0.485, top + 0.0335), ctx.mat("linen_natural"), root, puff=0.16, seam=0.0028, res=26, wrinkle=0.0022, seed=5); c["room"] = room

CUP_Y, CUP_IN = 3.86, 3.76    # front of the cupboard below the stairs, and its inner side

def _cupboard(ctx, root, p, room, xs, yn):
    """Cupboard below the upper flight. Its front stands back by 30 cm from the end of the panelled wall (yn), so that there is room to stand before it and the door, 0.80 m clear, swings OUTWARDS
    along the east wall and out of the way (until 27 Dec it stood at yn, 0.70 m, and swung into the coats: hardly anybody got in). Inside 1.07 x 1.72 m, nowhere lower than a person except behind the shelf.
    Above the place before the door the ceiling runs on level until it meets the underside of the flight."""
    x0, x1, yb, fy, back = 8.27, XE, 2.04, CUP_Y, CUP_IN; j = 0.018; c0, c1, ch = 8.405, 9.205, 2.057; d0, d1, dh = c0 - j, c1 + j, ch + j
    top = lambda y: A2.nose(y) - SOFFIT / A2.cos; yc = A2.y_at(cs.C1 + SOFFIT / A2.cos)          # there the underside of the flight reaches the ceiling
    low = lambda y: A2.nose(y) - DOWN / A2.cos + 0.0005                                          # above that line the string of the upper flight is the wall
    cs.drywall(p, (0, fy, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (x0, x1), (0, top(fy)), [(d0, d1, 0, dh)], WALL); cs.drywall(p, (0, back, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), (x0, x1), (0, top(back)), [(d0, d1, 0, dh)], WALL, wave=0)
    p.poly((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), [(yb, 0), (back, 0), (back, low(back)), (yb, low(yb))], [], WALL)
    p.poly((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0), [(fy, 0), (yn, 0), (yn, cs.C1), (A2.y_at(cs.C1 + DOWN / A2.cos), cs.C1), (fy, low(fy))], [], WALL)
    p.quad([(x0, yb, 0), (x1, yb, 0), (x1, yb, top(yb)), (x0, yb, top(yb))], (0, 1, 0), WALL); soffit(p, A2, x0, x1, yb, back); soffit(p, A2, x0, x1, fy, yc)
    cs.drywall(p, (0, 0, cs.C1), (1, 0, 0), (0, 1, 0), (0, 0, -1), (x0, x1), (yc, yn), [], "paint_ceiling_white", wave=0)
    # the end of the panelled wall: one board around it, from the string up to the ceiling
    zs = A1.nose(4.15) + (UP + 0.014) / A1.cos - 0.012
    p.box((8.2340, 4.142, 0), (8.2850, 4.172, zs), TRIM, 0.002, "z", skip="-z+z"); p.box((8.2215, 4.142, zs), (8.2850, 4.172, cs.C1), TRIM, 0.002, "z", skip="+z")
    # jamb, stop, casing on both sides
    for a, c in (((d0, back, 0), (c0, fy, dh)), ((c1, back, 0), (d1, fy, dh))): p.box(a, c, TRIM, 0.001, "z", skip="-z")
    p.box((c0, back, ch), (c1, fy, dh), TRIM, 0.001, "x"); s0, s1 = fy - 0.070, fy - 0.038
    for a, c in (((c0, s0, 0), (c0 + 0.011, s1, ch)), ((c1 - 0.011, s0, 0), (c1, s1, ch)), ((c0 + 0.011, s0, ch - 0.011), (c1 - 0.011, s1, ch))): p.box(a, c, TRIM, 0.0015, skip="-z" if a[2] == 0 else "")
    w, g = cs.CASING_W, 0.005
    for a, c in ((c0 - g - w, c0 - g), (c1 + g, c1 + g + w)): p.box((a, fy, 0), (c, fy + 0.018, ch + g), TRIM, 0.002, "z", skip="-z-y"); p.box((a, back - 0.015, 0), (c, back, ch + g), TRIM, 0.002, "z", skip="-z+y")
    p.box((c0 - g - w - 0.012, fy, ch + g), (c1 + g + w + 0.012, fy + 0.022, ch + g + 0.115), TRIM, 0.002, "x", skip="-y"); p.box((c0 - g - w, back - 0.015, ch + g), (c1 + g + w, back, ch + g + w), TRIM, 0.002, "x", skip="+y")
    cs.baseboard(p, [(x0, back, 0), (x0, yb, 0), (x1, yb, 0), (x1, back, 0)], shoe=False)
    cs.baseboard(p, [(x0, 4.142, 0), (x0, fy, 0), (c0 - g - w, fy, 0)]); cs.baseboard(p, [(c1 + g + w, fy, 0), (x1, fy, 0), (x1, yn, 0)])
    # one shelf on cleats at the back, where the ceiling comes down; one high up along the west wall, and below it a rail with two long pegs for the coats
    p.box((x0, yb, 1.30), (x1, 2.42, 1.319), TRIM, 0.0015, "x", skip="-y-x+x")
    for a, c in (((x0, yb, 1.255), (x0 + 0.018, 2.38, 1.30)), ((x1 - 0.018, yb, 1.255), (x1, 2.38, 1.30))): p.box(a, c, TRIM, 0.0015, "y", skip="+z")
    y0, y1 = PEG_SHELF; p.box((x0, y0, PEG_TOP - 0.019), (x0 + 0.300, y1, PEG_TOP), TRIM, 0.0015, "y", skip="-x"); p.box((x0, y0, PEG_Z - 0.050), (x0 + 0.019, y1, PEG_Z + 0.050), TRIM, 0.002, "y", skip="-x")
    for y in (y0 + 0.060, (y0 + y1) / 2, y1 - 0.060):                    # brackets: a board against the wall, one below the shelf, a brace
        p.box((x0, y - 0.0095, PEG_Z + 0.050), (x0 + 0.019, y + 0.0095, PEG_TOP - 0.019), TRIM, 0.0015, "z", skip="-x+z-z")
        x_brace = [(x0 + 0.018, PEG_Z + 0.058), (x0 + 0.018, PEG_Z + 0.085), (x0 + 0.215, PEG_TOP - 0.019), (x0 + 0.242, PEG_TOP - 0.019)]
        for q in (y - 0.0085, y + 0.0085): p.quad([(x, q, z) for x, z in x_brace], (0, -1 if q < y else 1, 0), TRIM)
        for (ax, az), (bx, bz), n in ((x_brace[0], x_brace[3], 1), (x_brace[1], x_brace[2], -1)): l = math.hypot(bx - ax, bz - az); p.quad([(ax, y - 0.0085, az), (ax, y + 0.0085, az), (bx, y + 0.0085, bz), (bx, y - 0.0085, bz)], (n * (bz - az) / l, 0, -n * (bx - ax) / l), TRIM)
    for y in PEGS: p.lathe([(0, 0), (0.026, 0), (0.026, 0.004), (0.0155, 0.006), (0.0155, 0.262), (0.0205, 0.268), (0.0225, 0.278), (0.0205, 0.288), (0.0120, 0.293), (0, 0.294)], OAK, frame((x0 + 0.019, y, PEG_Z), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 20)
    # the door, pivot at the hinge line on the side of the hall; the leaf runs to -X and its front is flush with the frame
    lw, lh, t = c1 - c0 - 0.006, ch - 0.013, 0.035; q = Buf("cupboard_door", room); D = "paint_door_white"; s = 0.105; X = lambda a, c: (min(-a, -c), max(-a, -c))
    def part(a, c, z0, z1, y0=-t, y1=0.0, bev=0.0016, grain="z"): u, v = X(a, c); q.box((u, y0, z0), (v, y1, z1), D, bev, grain)
    part(0, s, 0, lh); part(lw - s, lw, 0, lh)
    for z0, z1 in ((0, 0.20), (0.86, 0.985), (lh - s, lh)): part(s, lw - s, z0, z1, grain="x")
    for z0, z1 in ((0.20, 0.86), (0.985, lh - s)): part(s - 0.003, lw - s + 0.003, z0 - 0.003, z1 + 0.003, 0.0105 - t, -0.0105, 0)
    B = "metal_black"
    for sgn, y in ((1, 0.0), (-1, -t)):                  # knobs on both sides
        F = frame((-lw + 0.060, y, 0.93), (1, 0, 0), (0, 0, -sgn), (0, sgn, 0))
        q.lathe([(0.0265, 0), (0.0265, 0.003), (0.0245, 0.005), (0.012, 0.0065), (0.0095, 0.010), (0.0090, 0.026), (0.0130, 0.031), (0.0225, 0.036), (0.0265, 0.043), (0.0255, 0.051), (0.0195, 0.0565), (0.0100, 0.0585), (0, 0.059)], B, F, 28)
    q.box((-lw - 0.0004, -0.0290, 0.900), (-lw + 0.0010, -0.0060, 0.960), B, 0.0003, skip="+x"); q.box((-lw - 0.0024, -0.0235, 0.921), (-lw + 0.0004, -0.0115, 0.939), B, 0.0006, skip="+x")          # face plate and latch in the edge
    for z in (0.20, 1.02, lh - 0.20): q.lathe([(0, z - 0.046), (0.0055, z - 0.045), (0.0055, z + 0.045), (0, z + 0.046)], B, frame((0.004, 0.004, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 12); q.box((-0.03, 0.0, z - 0.044), (0.002, 0.0016, z + 0.044), B, 0.0003)
    o = q.obj(ctx, root, {"joint": "hinge", "axis": "-z", "min": 0, "max": 95, "name": "cupboard door", "feel": "door_int", "behavior": "door_light", "lamp": "cl_push_light"}); o.location = (c1 - 0.003, fy, 0.010)
    k = ctx.col(o, (lw, t, lh), (-lw / 2, -t / 2, lh / 2)); k["room"] = room
    # colliders: the frame is as wide as one sees it
    for a, c in (((x0, back, 0), (c0, fy, cs.C1)), ((c1, back, 0), (x1, fy, cs.C1)), ((c0, back, ch), (c1, fy, cs.C1)), ((x0, 1.98, 0), (x1, yb, 1.7)), ((x0, yb, 1.30), (x1, 2.42, 1.319)), ((x0, y0, PEG_TOP - 0.019), (x0 + 0.300, y1, PEG_TOP))): cs.col(ctx, root, a, c, room)
    for y in PEGS: cs.col(ctx, root, (x0 + 0.019, y - 0.0125, PEG_Z - 0.0125), (x0 + 0.300, y + 0.0125, PEG_Z + 0.0125), room)
    # the floor of interior.py leaves out what stood here until 27 Dec: the same boards, between the old door and the walls
    oak = ["floor_oak"] + sorted(m for m in ctx.mats.defs() if m.startswith("floor_oak_")); gaps = [(room, 8.235, 8.392, 4.06, 4.16), (room, 9.128, 9.34, 4.06, 4.16)]
    cs.boards(lambda r: p, gaps, cs.board_rows(0.02, 16, 0.02, 11.8, 1101), 0.0, oak)
    for _, a, c, u, v in gaps: cs.col(ctx, root, (a, u, -0.2), (c, v, 0.0), room)

def _hall(ctx, root):
    room = "f2_hall"; b = Buf("stairs_f2", room); p = Buf("stairs_f2_soffits", room); xl = XW + STR / 2; f2 = cs.F2
    # ---- open edges of the F2 floor
    edge_board(b, [(8.13, 4.40, f2), (8.13, 4.136, f2), (XE, 4.136, f2)], cs.C1, fascia=False, seed=302)
    # ---- flights
    steps(b, A3, xl, 8.13, 310); steps(b, A4, X_IN_UP + STR / 2, XE - 0.018, 330)
    e = ((0, 1, 0), (0, 1, 0))
    outer = string(b, A3, XW, 4.40, None, level=WALL_S, z_level=L2); inner = string(b, A3, X_IN_LOW, 4.40, None, level=2.0, z_level=L2)
    upper = string(b, A4, X_IN_UP, 2.0, 3.872); string(b, A4, XE - 0.009, 2.0, 3.872, w=0.018, cap=0.0, caps=(True, False))
    zt = A4.nose(3.872) + UP / A4.cos - 0.0005; b.quad([(XE - 0.018, 3.872, cs.F3), (XE, 3.872, cs.F3), (XE, 3.872, zt), (XE - 0.018, 3.872, zt)], (0, 1, 0), TRIM)      # its end beside the newel: only what stands above the floor (the rest took the dark from below)
    # ---- soffits
    ys = A3.y_at(L2 - SOFFIT + SOFFIT / A3.cos); zs = L2 - SOFFIT
    cs.drywall(p, (0, 0, zs), (1, 0, 0), (0, 1, 0), (0, 0, -1), (xl, XE), (WALL_S, 2.0), [], WALL); p.quad([(xl, 2.0, zs), (8.13, 2.0, zs), (8.13, ys, zs), (xl, ys, zs)], (0, 0, -1), WALL)
    p.quad([(8.175, 2.0, zs), (XE, 2.0, zs), (XE, 2.0, A4.nose(2.0) - SOFFIT / A4.cos), (8.175, 2.0, A4.nose(2.0) - SOFFIT / A4.cos)], (0, 1, 0), WALL)
    soffit(p, A3, xl, 8.13, 4.40, ys); soffit(p, A4, X_IN_UP, XE, 2.0, 3.87)
    # ---- landing 2
    edge_board(b, [(8.13, 2.264, L2), (xl, 2.264, L2)], 0, fascia=False, seed=351)
    cs.boards(lambda r: b, [(room, xl, 8.13, 0.88, 2.264 - cs.EDGE_BACK), (room, 8.13, XE, 0.88, 2.0)], cs.board_rows(6.9, 9.5, 0.80, 2.4, 78, lo=1.1, hi=2.4), L2, "floor_oak")
    top = bench(b, L2, 0.40, 361); cs.baseboard(b, [(xl, 0.900, L2), (XE, 0.900, L2), (XE, 2.0, L2)])
    # ---- newels
    P = [(XW, 4.65, f2, f2 + 1.300, True, False), (XN, 4.46, f2, f2 + 1.330, True, False), (XW, 2.205, L2 - DOWN - 0.05, L2 + 1.075, False, True), (XN, 2.05, L2 - DOWN - 0.05, L2 + 1.350, False, True)]
    for q in P: newel(b, *q)
    # ---- rails
    cap = lambda path: (lambda c: (lambda z, k: z + (UP + CAP) * k)(*z_on(path, c, 1)))
    r = handrail(b, [(4.66, 4.65, f2 + GUARD), (XW - 0.06, 4.65, f2 + GUARD)], 401); balusters(b, 4.65, r, lambda c: f2 + 0.019, 4.66, XW - 0.06, 0); shoe(b, (4.66, 4.65, f2), (XW - 0.06, 4.65, f2)); rosette(b, (4.66, 4.65, f2 + GUARD), (1, 0))
    za, zb = A3.nose(4.31) + RAIL, A3.nose(2.38) + RAIL
    r = handrail(b, [(XW, 4.59, za), (XW, 4.31, za), (XW, 2.38, zb), (XW, 2.264, zb)], 402); c = cap(outer); balusters(b, XW, r, lambda y: f2 + 0.019 if y > 4.385 else c(y), 4.59, 2.264, 1); shoe(b, (XW, 4.59, f2), (XW, 4.40, f2))
    r = handrail(b, [(XW, 2.144, L2 + GUARD), (XW, WALL_S, L2 + GUARD)], 403); balusters(b, XW, r, c, 2.144, WALL_S, 1); rosette(b, (XW, WALL_S, L2 + GUARD), (0, 1))
    r = handrail(b, [(X_IN_LOW, 4.40, za), (X_IN_LOW, 4.31, za), (X_IN_LOW, 2.38, zb), (X_IN_LOW, 2.11, zb)], 404, post=XN); balusters(b, X_IN_LOW, r, cap(inner), 4.40, 2.11, 1)
    zc, zd = A4.nose(2.17) + RAIL, A4.nose(3.78) + RAIL
    r = handrail(b, [(X_IN_UP, 2.11, zc), (X_IN_UP, 2.17, zc), (X_IN_UP, 3.78, zd), (X_IN_UP, 3.88, zd)], 405, post=XN); balusters(b, X_IN_UP, r, cap(upper), 2.11, 3.88, 1)
    # ---- colliders
    step_cols(ctx, root, room, A3, 7.0, 8.175); step_cols(ctx, root, room, A4, 8.225, XE)
    cs.col(ctx, root, (7.0, WALL_S, zs), (8.175, 2.264, L2), room); cs.col(ctx, root, (8.175, WALL_S, zs), (XE, 2.0, L2), room); cs.col(ctx, root, (7.0, WALL_S, L2), (XE, 0.90, top), room)
    slope_col(ctx, root, room, A3, XW, 4.40, 2.264, -0.28, RAIL + 0.035); slope_col(ctx, root, room, A3, X_IN_LOW, 4.40, 2.264, -0.28, RAIL + 0.035); slope_col(ctx, root, room, A4, X_IN_UP, 2.05, 3.87, -0.28, RAIL + 0.035)
    for lo, hi in (((4.66, 4.617, f2), (XW, 4.683, f2 + 0.956)), ((7.0, 4.40, f2), (7.045, 4.65, za + 0.03)), ((7.0, WALL_S, L2), (7.045, 2.264, L2 + 0.956)), ((8.13, 2.05, L2), (8.175, 2.264, L2 + 0.956))): cs.col(ctx, root, lo, hi, room)
    for x, y, a, z, *_ in P: cs.col(ctx, root, (x - 0.06, y - 0.06, a), (x + 0.06, y + 0.06, z), room)
    q = cs.EDGE_BACK + 0.005                               # below the nosing boards: the floor of interior.py stops EDGE_BACK behind the edge, small things fell through
    for lo, hi in (((4.66, 4.575), (7.0 + q, 4.60 + q)), ((6.975, 4.40), (7.0 + q, 4.60 + q)), ((8.13, 4.111), (8.13 + q, 4.41)), ((8.13, 4.111), (XE, 4.136 + q))): cs.col(ctx, root, (*lo, f2 - 0.2), (*hi, f2), room)
    b.obj(ctx, root); p.obj(ctx, root)

def _loft(ctx, root):
    room = "f3_loft"; b = Buf("stairs_f3_edge", room); z = cs.F3; x0, x1, y0, y1 = cs.F3_HOLE; yk = 2.06
    edge_board(b, [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], cs.C2, seed=501)
    w, n, e = 7.0, 3.94, 9.40; g = z + GUARD
    P = [(w, n, z, z + 1.09), (XN, n, z, z + 1.09), (e, n, z, z + 1.09)]
    for q in P: newel(b, *q)
    foot = lambda c: z + 0.019
    r = handrail(b, [(w + 0.06, n, g), (XN - 0.06, n, g)], 511); balusters(b, n, r, foot, w + 0.06, XN - 0.06, 0); shoe(b, (w + 0.06, n, z), (XN - 0.06, n, z))
    for x, s in ((w, 512), (e, 513)):
        r = handrail(b, [(x, n - 0.06, g), (x, yk, g)], s); balusters(b, x, r, foot, n - 0.06, yk, 1); shoe(b, (x, n - 0.06, z), (x, yk, z)); rosette(b, (x, yk, g), (0, 1))
        cs.col(ctx, root, (x - 0.033, yk, z), (x + 0.033, n, z + 0.956), room)
    cs.col(ctx, root, (w, n - 0.033, z), (XN, n + 0.033, z + 0.956), room)
    for x, y, a, c in P: cs.col(ctx, root, (x - 0.06, y - 0.06, a), (x + 0.06, y + 0.06, c), room)
    q = cs.EDGE_BACK + 0.005                               # below the nosing boards, as in the hall; flush with the walls of the flight at the sides, so that no head catches on them
    for lo, hi in (((x0 - q, y0), (x0, y1 + q)), ((x0 - q, y1 - 0.025), (x1 + q, y1 + q)), ((x1, y0), (x1 + q, y1 + q))): cs.col(ctx, root, (*lo, z - 0.2), (*hi, z), room)
    b.obj(ctx, root)

def build(ctx, house):
    roots = []
    for room, f in (("f1_foyer", _foyer), ("f2_hall", _hall), ("f3_loft", _loft)):
        r = ctx.root(f"shell_stairs_{room}"); r["room"] = room; f(ctx, r); roots.append(r)
    return roots
