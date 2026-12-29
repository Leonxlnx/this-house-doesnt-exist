"""Mark's guitar: small steel string body (0.50 x 0.38 x 0.10 m), scale 645 mm, spruce top gone yellow, dark pickguard with scratches below it, 14 frets to the body, a camp sticker. The thin E string has snapped and curls away from the bridge; a rest of it is still on its peg.
kind: guitar (hangs: origin = where the neck lies in the fork, at the nut; its back is 0.093 m behind that; front -Y, neck up), hook (wall block with a padded fork: origin ON the wall at the same height; the guitar goes to GAP in front of the wall), lean=True: the same frame, but it leans somewhere and hangs on nothing (cook/lanes/D/life_kid_loft/lean.py computes the place), lying=True: the guitar on its back on the floor, head to +Y, origin under its middle."""
import math
import numpy as np
import hl
from lk_kit import Kit, LIFT, Matrix, Vector, assembler, get_co, np_mesh
META = {"id": "lk_guitar", "size": [0.383, 0.12, 1.05], "room": "f3_loft"}
SCALE, JOIN = 0.645, 0.645 * (1 - 2 ** (-14 / 12)); YT = -0.008                # nut to saddle; nut to the edge of the body (0.3577); plane of the top. z = 0 at the nut
GAP = 0.112                                            # from the wall to the middle of the neck
HALF = [(0, 0.0), (0.060, 0.0012), (0.110, 0.018), (0.138, 0.058), (0.1445, 0.105), (0.133, 0.155), (0.1205, 0.200), (0.1245, 0.242), (0.152, 0.287), (0.180, 0.332), (0.190, 0.378), (0.180, 0.430), (0.145, 0.473), (0.085, 0.494)]          # half width, distance from the upper edge
fret = lambda n: SCALE * (1 - 2 ** (-n / 12)); board = lambda z: 0.0215 + (0.0075 if z < 0 else 0) * min(1, -z / 0.4418)          # half width of the fretboard at height z
depth = lambda t: 0.086 + 0.015 * t / 0.5              # the box is deeper at the lower end

def outline(steps=3):
    """Counter-clockwise seen from the front (-Y, x to the right): (x, t)."""
    right = HALF + [(0, 0.500)]; left = [(-x, t) for x, t in HALF[:0:-1]]; loop = [(x, t, 0) for x, t in right + left][::-1]; return np.array([(p[0], p[1]) for p in hl.catmull(loop, steps, True)])

def _rings(k, cell, A, B, m, y, uv, flip=False, mode="cover", dens=0.0):
    """Skin between two closed rows of points (n, 2) in m steps. y(x, t, q) = its depth. The front looks to -Y, flip: to +Y."""
    n = len(A); V, F, UV = [], [], []
    for j in range(m + 1): q = j / m; P = A + (B - A) * q; V += [(x, y(x, t, q), -JOIN - t) for x, t in P]
    U = [uv(v[0], -JOIN - v[2]) for v in V]
    for j in range(m):
        for i in range(n): e = (i + 1) % n; f = (j * n + i, j * n + e, (j + 1) * n + e, (j + 1) * n + i); f = f[::-1] if flip else f; F.append(f); UV += [U[a] for a in f]
    return k.keep(np_mesh("p", V, F, UV, None, angle=40), cell, mode, dens=dens)

def body(k):
    O = outline(); n = len(O); c = np.array([0.0, 0.160]); a = np.arctan2(O[:, 1] - c[1], O[:, 0]); hole = np.stack([0.050 * np.cos(a), c[1] + 0.050 * np.sin(a)], 1); w, h = k.size_of("=spruce")
    _rings(k, "=spruce", O, hole, 3, lambda x, t, q: YT - 0.0016 * math.sin(math.pi * q * 0.9), lambda x, t: (x / w + 0.5, 1 - t / h), dens=0.0)
    mid = np.array([0.0, 0.270]); D = mid + (O - mid) * 0.001; _rings(k, "=mahogany", O, D, 4, lambda x, t, q: YT + depth(t) + 0.0075 * (1 - (1 - q) ** 2), lambda x, t: (x, t), True, "fold", 0.12)
    V, F, UV = [], [], []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(O, -1, 0) - O, axis=1))])          # sides
    for x, t in O: V += [(x, YT, -JOIN - t), (x, YT + depth(t), -JOIN - t)]
    for i in range(n): e = (i + 1) % n; F.append((2 * i, 2 * i + 1, 2 * e + 1, 2 * e)); UV += [(0, L[i]), (0.1, L[i]), (0.1, L[i + 1]), (0, L[i + 1])]
    k.keep(np_mesh("p", V, F, UV, None, angle=50), "=mahogany", dens=0.14)
    for y in (0.0006, None): k.tube("cream" if y else "black", [(x, YT + (y if y else depth(t) - 0.0006), -JOIN - t) for x, t in O], 0.0013, 4, closed=True, dens=0.0)          # binding
    k.lathe("black", [(0.0500, 0.0002), (0.0500, 0.0030), (0.0790, 0.0032), (0.0790, 0.0700), (0, 0.0700)], (0, YT, -JOIN - c[1]), (-90, 0, 0), n=28, dens=0.0)          # what one sees through the hole: a dark room (axis into the body)
    o = k.parts[-1]; e = [(p.normal.x * p.center.x + p.normal.z * (p.center.z + JOIN + c[1])) for p in o.data.polygons]          # its walls have to be seen from inside
    if sum(e) > 0: o.data.flip_normals()
    # bridge, saddle, pins
    z = -SCALE; k.box("=ebony", (0.150, 0.0085, 0.029), (0, YT - 0.0040, z - 0.008), bev=0.003, segs=2, dens=0.8); k.box("aged_white", (0.074, 0.0036, 0.0028), (0, YT - 0.0098, z), bev=0.0008, segs=1, dens=0.0)
    for i in range(6): k.sphere("cream", 0.0033, ((i - 2.5) * 0.0107, YT - 0.0092, z - 0.0145), 8, dens=0.0)
    k.sphere("black", 0.0065, (0, YT + depth(0.5) / 2, -JOIN - 0.5025), 10, dens=0.0); k.stick("#st_river", (-0.128, YT - 0.0006, -JOIN - 0.392), (0, -17, 0), w=0.046)

def neck(k):
    S = []                                             # D section from the head to the heel: flat side in front (plane of the top), round behind
    for z, dep in ((0.014, 0.0165), (0.0, 0.0175), (-0.030, 0.0180), (-0.18, 0.0195), (-0.300, 0.0215), (-0.330, 0.030), (-0.345, 0.055), (-JOIN + 0.0004, 0.078)): b = board(z); S.append([(b * math.cos(a), YT + dep * math.sin(a) ** 0.9 if a not in (0, math.pi) else YT, z) for a in np.linspace(0, math.pi, 13)] + [(b * x, YT - 0.0002, z) for x in (-0.5, 0.0, 0.5)])
    k.loft("=mahogany", S, dens=0.6)
    P = [(-board(0), 0.0), (-board(-0.4418), -0.4460), (board(-0.4418), -0.4460), (board(0), 0.0)]; k.extrude("=ebony", P, 0.0060, (0, YT - 0.0002, 0), plane="xz", bev=0.0006, segs=1, dens=0.9); lo = min(st_y(o) for o in k.parts[-1:]); k.turn(Matrix.Translation((0, YT - 0.0062 - lo, 0)), len(k.parts) - 1)
    yb = YT - 0.0062; k.box("aged_white", (0.0435, 0.0085, 0.0050), (0, yb + 0.0025, 0.0024), bev=0.0006, segs=1, dens=0.0)
    for n in range(1, 21): z = -fret(n); k.box("chrome", (2 * board(z) - 0.0012, 0.0011, 0.0018), (0, yb - 0.0004, z), bev=0, segs=1, dens=0.0)
    for n in (3, 5, 7, 9, 12, 15):
        z = -(fret(n) + fret(n - 1)) / 2
        for x in ((-0.0115, 0.0115) if n == 12 else (0.0,)): k.cyl("cream", 0.0031, 0.0004, (x, yb - 0.0002, z), axis="y", n=12, bev=0, origin="center", dens=0.0)
    # head: leans 12 degrees back, dark veneer in front, three pegs on each side
    i = len(k.parts); H = [(-0.0215, 0.0), (0.0215, 0.0), (0.0240, 0.010), (0.0330, 0.024), (0.0345, 0.040), (0.0360, 0.150), (0.0370, 0.176), (0.0290, 0.184), (0.0100, 0.181), (0.0, 0.1845), (-0.0100, 0.181), (-0.0290, 0.184), (-0.0370, 0.176), (-0.0360, 0.150), (-0.0345, 0.040), (-0.0330, 0.024), (-0.0240, 0.010)]
    for cell, d, y in (("=mahogany", 0.0135, -0.0054), ("=ebony", 0.0014, -0.0068)): k.extrude(cell, H, d, (0, 0, 0), plane="xz", bev=0.0006, segs=1, dens=0.6); lo = st_y(k.parts[-1]); k.turn(Matrix.Translation((0, y - lo, 0)), len(k.parts) - 1)
    for s in (-1, 1):
        for j in range(3):
            z = 0.050 + 0.043 * j; x = s * 0.0225; k.cyl("chrome", 0.0030, 0.0125, (x, -0.0125, z), axis="y", n=10, bev=0.0006, origin="center", dens=0.0); k.cyl("chrome", 0.0047, 0.0010, (x, -0.0073, z), axis="y", n=12, bev=0, origin="center", dens=0.0); k.box("steel", (0.018, 0.0085, 0.022), (s * 0.0245, 0.0123, z), bev=0.0015, segs=1, dens=0.0)
            k.cyl("chrome", 0.0019, 0.020, (s * 0.0420, 0.0123, z), axis="x", n=8, bev=0, origin="center", dens=0.0); k.sphere("aged_white", 0.0095, (s * 0.0565, 0.0123, z), 10, (0.95, 0.52, 0.82), dens=0.0)
    T = Matrix.Translation((0, YT + 0.0010, 0.0050)) @ Matrix.Rotation(math.radians(-12), 4, "X"); k.turn(T, i); return T

def st_y(o):
    """Smallest y of a part (its front)."""
    return float(get_co(o)[:, 1].min())

def strings(k, T):
    """Six strings, low E on the left as one looks at it. From the peg over the nut and the saddle to the pin. The sixth has snapped."""
    yn, ys = YT - 0.0062 - 0.0021, YT - 0.0116; R = [0.00068, 0.00054, 0.00042, 0.00033, 0.00022, 0.00016]
    for i in range(6):
        s = -1 if i < 3 else 1; x0, x1 = (i - 2.5) * 0.0072, (i - 2.5) * 0.0107; peg = T @ Vector((s * 0.0225 - s * 0.0034, -0.0125, 0.050 + 0.043 * (i if i < 3 else 5 - i))); r = max(R[i], 0.00024); c = "brass" if i < 4 else "steel"
        if i < 5: k.tube(c, [tuple(peg), (x0, yn, 0.0030), (x1, ys, -SCALE), (x1, YT - 0.0085, -SCALE - 0.0125)], r, 4, dens=0.0); continue
        C = [(x1, YT - 0.0085, -SCALE - 0.0125), (x1, ys, -SCALE), (x1 + 0.002, ys - 0.006, -SCALE + 0.070), (x1 + 0.012, ys - 0.022, -SCALE + 0.135)]          # springs away from the top and rolls up in the way it lay in its paper bag
        for q in range(1, 26): a = q * 0.52; w = 0.016 * (1 - 0.018 * q); C.append((x1 + 0.024 + 0.0016 * q + w * math.sin(a), ys - 0.030 - 0.0007 * q, -SCALE + 0.150 + 0.0012 * q + w * (1 - math.cos(a))))
        k.tube(c, C, 0.00026, 4, smooth=2, dens=0.0); p = peg; k.tube(c, [tuple(p)] + [(p.x - 0.004 - 0.0045 * math.sin(a), p.y - 0.004 - 0.0012 * a, p.z - 0.006 - 0.0050 * a + 0.004 * math.cos(a)) for a in np.linspace(0, 7.5, 16)], 0.00026, 4, smooth=2, dens=0.0)

def guitar(k, lying=False, lean=False, **_):
    body(k); T = neck(k); strings(k, T); c = lambda size, at, rot=(0, 0, 0): k.col(size, at, rot); y = YT + 0.047; c((0.330, 0.100, 0.200), (0, 0.0447, -JOIN - 0.375)); c((0.250, 0.100, 0.050), (0, 0.0447, -JOIN - 0.4725)); c((0.236, 0.088, 0.090), (0, y, -JOIN - 0.232)); c((0.272, 0.086, 0.150), (0, y - 0.001, -JOIN - 0.115)); c((0.180, 0.084, 0.040), (0, y - 0.002, -JOIN - 0.022)); c((0.050, 0.024, JOIN), (0, YT + 0.005, -JOIN / 2)); c((0.070, 0.018, 0.176), (0, YT + 0.022, 0.092), (-12, 0, 0))
    com = (0, 0.026, -0.560); m = {"friction": 0.55}
    if lying: M = Matrix.Rotation(math.radians(-90), 4, "X"); k.pose(Matrix.Translation((0, 0.34, 0)) @ M); q = M @ Vector(com); k.done(1.85, "wood", "guitar", com=(q.x, q.y + 0.34, q.z), **m)
    else: k.done(1.85, "wood", "guitar", rest=None, com=com, **({} if lean else {"hang": [0, 0.026, 0.0]}), **m)

def hook(k, **_):
    """Block of beech, two screws, two arms with rubber foam, their ends turned up. The arms pass under the slanted wings of the head and carry it."""
    k.extrude("ash", hl.rounded_rect(0.064, 0.090, 0.010, 4), 0.018, (0, 0, 0), plane="xz", bev=0.002, segs=2); lo = st_y(k.parts[-1]); k.turn(Matrix.Translation((0, -0.018 - lo, 0.012)))
    for z in (-0.026, 0.026): k.cyl("steel", 0.0036, 0.0016, (0, -0.0186, 0.012 + z), axis="y", n=12, bev=0.0004, origin="center")
    X, Z = 0.0325, 0.0152                              # here an arm of 7 mm radius touches the slanted wing of the head
    for s in (-1, 1): k.tube("steel", [(s * 0.012, -0.016, Z), (s * 0.013, -0.034, Z), (s * X, -0.062, Z), (s * X, -GAP - 0.018, Z), (s * X, -GAP - 0.028, Z + 0.018)], 0.0033, 8, fillet=0.014); k.tube("rubber", [(s * X, -0.070, Z), (s * X, -GAP - 0.016, Z), (s * X, -GAP - 0.0275, Z + 0.020)], 0.0070, 10, fillet=0.012)
    k.col((0.064, 0.018, 0.090), (0, -0.009, 0.012)); k.fixed("guitar hook", mat="wood")

build = assembler({"guitar": guitar, "hook": hook})
