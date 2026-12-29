"""Eight foot pool table with leather net pockets: playing field 88 x 44 inches between the noses, bed 74.6 cm high. Walnut stained dark, turned legs, green worsted, mother of pearl sights.
The table stands with its long side along X. behaviors/pool.js moves the balls on it; the balls, cues and the triangle are assets of their own. Numbers: POOL in loft_common.py."""
import math
import hl
from loft_common import *
META = {"id": "pool_table", "size": [2.555, 1.438, 0.79], "room": "f3_loft"}
P0 = POOL; Z, HX, HY = P0["bed"], P0["L"] / 2, P0["W"] / 2; DW, OUT = P0["depth"], 0.160          # Z: cloth, DW: where the rubber ends and the wood begins, OUT: outer edge of the rail, both from the nose
TOP = Z + P0["rail"]

def bed_outline(grow, bite=0.0):
    """Outline of the slate with its six bites, counter-clockwise."""
    a, b = HX + grow, HY + grow; out = []; p = pockets(); R = P0["cornerR"] + bite; S = P0["sideR"] + bite; c = P0["cornerIn"]; k = math.degrees(math.asin(min(1, (grow - c) / R)))
    for i, (x, y, r, w) in enumerate(p):
        if i in (1, 4):
            s = 1 if i == 4 else -1; h = math.degrees(math.asin(max(-1.0, min(1.0, (P0["sideIn"] - grow) / S)))); out += [(x + S * math.cos(RAD(t)), y + S * math.sin(RAD(t))) for t in [(180 + h) + (-180 - 2 * h) * q / 22 if s < 0 else (0 - h) + (-180 + 2 * h) * q / 22 for q in range(23)]] if s < 0 else [(x + S * math.cos(RAD(t)), y + S * math.sin(RAD(t))) for t in [h * 1 + (-180 - 2 * h) * q / 22 for q in range(23)]]
        else:
            base = {0: 90, 2: 180, 3: 270, 5: 0}[i]; a0, a1 = base + k, base - 90 - k; out += [(x + R * math.cos(RAD(t)), y + R * math.sin(RAD(t))) for t in [a0 + (a1 - a0) * q / 16 for q in range(17)]]
    return out

def rubber(P, a, b, n, cuts, mat):
    """One cushion from tip a to tip b (points of its nose), n = direction away from the table, cuts = angles of the two ends. Cloth over rubber, its edges rounded."""
    a, b, n = Vector((*a, 0)), Vector((*b, 0)), Vector((*n, 0)); d = (b - a).normalized(); L = (b - a).length; ka, kb = [1 / math.tan(RAD(c)) for c in cuts]; h, r = P0["nose"], P0["rail"]
    sec = [(DW + 0.002, r - 0.0002), (0.036, r + 0.0004), (0.022, r - 0.0004), (0.0120, h + 0.0028), (0.0062, h + 0.0026), (0.0030, h + 0.0019), (0.0009, h + 0.0004), (0.0, h - 0.0018), (0.0008, h - 0.0042), (0.0030, h - 0.0064), (0.0066, h - 0.0098), (0.014, h - 0.0166), (0.024, h - 0.0250), (0.034, 0.0052), (0.046, 0.0014), (DW + 0.002, 0.0012)]
    c = (0.034, 0.022); m = len(sec); ends = [(0.0, 0.0042), (0.0008, 0.0022), (0.0024, 0.0007), (0.0050, 0.0)]; st = [(0, s, i) for s, i in ends] + [(None, q / 5, 0) for q in range(1, 5)] + [(1, s, i) for s, i in ends[::-1]]; V, F, U = [], [], []; per = [0.0]
    for p, q in zip(sec, sec[1:]): per.append(per[-1] + math.dist(p, q))
    for kind, s, ins in st:
        for o, z in sec:
            e = math.dist((o, z), c); o2, z2 = o + (c[0] - o) * ins / e * (o < DW), z + (c[1] - z) * ins / e * (0.004 < z); x0, x1 = -ka * o, L + kb * o
            x = x0 + s if kind == 0 else x1 - s if kind == 1 else x0 + (x1 - x0) * s; q = a + d * x + n * o2; V.append((q.x, q.y, Z + z2)); U.append((x, 0))
    k = len(st); FU = []; flip = d.cross(n).z < 0
    for i in range(k - 1):
        for j in range(m - 1): f = (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j); f = f[::-1] if flip else f; F.append(f); FU += [(U[t][0], per[t % m] + 0.013) for t in f]
    for o, s in ((0, 1), ((k - 1) * m, -1)): f = [o + j for j in range(m)][::(s if flip else -s)]; F.append(tuple(f)); FU += [(sec[t % m][0], sec[t % m][1]) for t in f]
    P.append(np_mesh("cushion", V, F, FU, mat, None, angle=55))

PAD = 0.0147                                                       # wood begins this far behind the pocket circle: leather roll of 14 mm and half a millimetre of air
def wood_ends():
    """Plan of the wooden rails: for the first quarter (x, y > 0) the half of the long rail and the short rail, as outlines. The wood follows the circle of the pocket until 30 (corner) or 35 degrees (side) from its middle,
    then a cut runs outwards beside the leather. Returns also where the outer edge of the long rail begins at the side pocket and ends at the corner."""
    cx, cy, e = HX + P0["cornerIn"], HY + P0["cornerIn"], OUT - 0.018; r = P0["cornerR"] + PAD; a0 = 180 - math.degrees(math.asin((DW - P0["cornerIn"]) / r)); bend = [(cx + r * math.cos(RAD(t)), cy + r * math.sin(RAD(t))) for t in [a0 + (75 - a0) * i / 11 for i in range(12)]]; xe = bend[-1][0] + (HY + e - bend[-1][1])
    q, sy = P0["sideR"] + PAD, HY + P0["sideIn"]; t0 = math.degrees(math.acos((DW - P0["sideIn"]) / q)); side = [(q * math.sin(RAD(t)), sy + q * math.cos(RAD(t))) for t in [35 + (t0 - 35) * i / 9 for i in range(10)]]; xs = side[0][0]
    long_ = bend + [(xe, HY + e), (xs, HY + e)] + side; M = [(HX + (y - HY), HY + (x - HX)) for x, y in bend + [(xe, HY + e)]]; short = [(x, -y) for x, y in M[::-1]] + M; return long_, short, xs, xe

EDGE = [(0.0, -0.0004), (0.0060, -0.0008), (0.0120, -0.0034), (0.0160, -0.0085), (0.0180, -0.0160), (0.0180, -0.0290), (0.0155, -0.0330), (0.0155, -0.0365), (0.0125, -0.0440), (0.0060, -0.0520), (0.0030, -0.0600), (0.0030, -0.0660), (0.0065, -0.0680), (0.0075, -0.0720), (0.0060, -0.0760), (0.0, -0.0780), (-0.010, -0.0780), (-0.010, -0.0004)]     # outer edge of a rail: nose, cove, small bead below

SAG = (0.004, 0.0, 0.009, 0.002, 0.006, 0.013)                      # how far each net hangs lower than the shallowest one: leather that has been filled for years. Colliders and the balls of f3_loft.py use it too
def nose_line(kind):
    """Plan of the outer edge of the leather in the frame of a pocket (a = way out, b = across): points and outward directions for u = -1..1. Corner: along both rails, round the corner of the table on 70 mm; side: straight, a little fuller in the middle."""
    if kind == "side":
        d = OUT - P0["sideIn"]; return lambda u: ((d + 0.0055 * math.cos(min(1, abs(u) * 1.55) * math.pi / 2) ** 2, 0.077 * u), (1.0, 0.0))
    d, R, w = OUT - P0["cornerIn"], 0.070, 0.026; a0 = (d - R) / math.cos(RAD(45)); arc_ = R * math.pi / 2; L = arc_ / 2 + w
    def at(u):
        s = abs(u) * L; g = 1 if u >= 0 else -1; t = min(s / R, math.pi / 4); a, b = a0 + R * math.cos(t), R * math.sin(t); k = max(0.0, s - arc_ / 2); return (a - k * math.sin(math.pi / 4), g * (b + k * math.cos(math.pi / 4))), (math.cos(t), g * math.sin(t))
    return at

def pocket(P, x, y, r, way, kind, leather, dark, iron, seed):
    """Leather drop pocket. The iron is covered: a roll on the circle of the pocket and a flap that lies flush on the ends of both rails, goes over their edge and hangs down as a shield with a tooled line and a seam.
    Below it a net cut from one thick piece, wide round the three balls and gathered with a lace underneath."""
    k = random.Random(seed); cw, sw = math.cos(RAD(way)), math.sin(RAD(way)); W3 = lambda a, b, z: (x + a * cw - b * sw, y + a * sw + b * cw, z); c = lambda t, q, z: W3(q * math.cos(RAD(t)), q * math.sin(RAD(t)), z); half = 100 if kind == "side" else 104
    # the roll: 14 mm wide, its crest 1.7 mm above the wood; a leather wall below it down to the slate
    n = 18; sc = [0.45, 0.80] + [1.0] * (n - 3) + [0.80, 0.45]; P.append(hl.sweep("roll", [c(-half + 2 * half * i / n, r + 0.0072, TOP - 0.0045) for i in range(n + 1)], [(-0.0070 * math.cos(2 * math.pi * i / 7), 0.0062 * math.sin(2 * math.pi * i / 7)) for i in range(7)][::-1], mat=leather, scale=sc))
    P.append(ring("facing", r + 0.0022, 0.0030, TOP - Z + 0.012, (x, y, (TOP + Z) / 2 - 0.014), leather, way - half + 3, way + half - 3, n=26))
    # the flap: columns u across, rows from the crest of the roll over the edge of the rail down to the hem
    line = nose_line(kind); ea = 80 if kind == "side" else 72; low = lambda u: 0.102 - 0.046 * abs(u) ** 2.4; e0 = 0.018
    def surf(u, w, off=0.0):
        """Point of the outer face: w 0..1 top, 1..2 round the edge of the rail, 2..3 the shield. off = outwards."""
        (a, b), (na, nb) = line(u); t = RAD(ea * u)
        if w <= 1: ia, ib = (r + 0.0072) * math.cos(t), (r + 0.0072) * math.sin(t); oa, ob = a - na * e0, b - nb * e0; f = w; return W3(ia + (oa - ia) * f, ib + (ob - ib) * f, TOP + 0.0017 + 0.0004 * math.sin(math.pi * f) + off)
        if w <= 2:
            q = (w - 1) * 5; R = [(0, 0.0017), (0.0068, 0.0009), (0.0132, -0.0018), (0.0180, -0.0074), (0.0200, -0.0155), (0.0201, -0.0290)]; i = min(4, int(q)); f = q - i; h, z = (R[i][0] + (R[i + 1][0] - R[i][0]) * f, R[i][1] + (R[i + 1][1] - R[i][1]) * f); g = (w - 1); h += off * g; z += off * (1 - g)
        else: q = w - 2; z = -0.0290 - (low(u) - 0.0290) * q; h = 0.0201 + 0.0052 * math.sin(math.pi * min(1, q * 1.1)) * (1 - 0.5 * u * u) - 0.0030 * q * q + 0.0014 * math.sin(3.1 * u + seed) * q + off
        return W3(a + na * (h - e0), b + nb * (h - e0), TOP + z)
    N = 16; rows = [0, 0.4, 0.8] + [1 + i / 5 for i in range(5)] + [2 + i / 6 for i in range(7)]; M = len(rows); V, F, U, MI = [], [], [], []; cols = [-1 + 2 * i / N for i in range(N + 1)]
    for lay in (0, 1):
        for u in cols:
            d = 0.0
            for j, w in enumerate(rows): thick = 0.0015 + 0.0015 * min(1, max(0, w - 1)); q = surf(u, w, -thick * lay); d += math.dist(q, last) if j else 0; last = q; V.append(q); U.append((u * 0.081 + seed * 0.17, d + seed * 0.11))
    g = lambda s, i, j: s * (N + 1) * M + i * M + j; FU = []
    def quad(f, m): F.append(f); MI.append(m); FU.extend(U[t] for t in f)
    for s in (0, 1):
        for i in range(N):
            for j in range(M - 1): f = (g(s, i, j), g(s, i, j + 1), g(s, i + 1, j + 1), g(s, i + 1, j)); quad(f if s == 0 else f[::-1], s)
    rim = [(i, M - 1) for i in range(N + 1)]; rim = [(0, j) for j in range(M)] + rim[1:] + [(N, j) for j in range(M - 2, -1, -1)]
    for (i, j), (i2, j2) in zip(rim, rim[1:]): quad((g(0, i, j), g(1, i, j), g(1, i2, j2), g(0, i2, j2)), 1)
    P.append(np_mesh("flap", V, F, FU, [leather, dark], None, angle=60, mat_index=MI))
    # seam 6 mm from the edge, stitches of 4.6 mm; a tooled line inside it, a stamped lozenge in the middle
    def hem(d):
        u1 = 1 - d / 0.081; w_ = lambda u: 2 + max(0.0, (low(u) - d - 0.0290) / (low(u) - 0.0290)); side = [(-u1, 0.25 + (w_(-u1) - 0.25) * i / 12) for i in range(12)]; mid = [(-u1 + 2 * u1 * i / 30, w_(-u1 + 2 * u1 * i / 30)) for i in range(31)]; return side + mid + [(-u, w) for u, w in side[::-1]]
    path = [Vector(surf(u, w, 0.0003)) for u, w in hem(0.0060)]; out = [(Vector(surf(u, w, 0.0100)) - Vector(surf(u, w, 0.0))).normalized() for u, w in hem(0.0060)]; L = [0.0]; st = []
    for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
    i = 0
    for q in range(int(L[-1] / 0.0058)):
        d = (q + 0.5) * 0.0058
        while L[i + 1] < d: i += 1
        f = (d - L[i]) / max(1e-9, L[i + 1] - L[i]); X = (path[i + 1] - path[i]).normalized(); Zn = (out[i] - X * out[i].dot(X)).normalized(); Y = Zn.cross(X); o = path[i].lerp(path[i + 1], f); st.append(Matrix(((X.x, Y.x, Zn.x, o.x), (X.y, Y.y, Zn.y, o.y), (X.z, Y.z, Zn.z, o.z), (0, 0, 0, 1))))
    P.append(merged("stitches", (np_mesh("st", [(-0.0023, -0.0005, 0), (0.0023, -0.0005, 0), (0.0023, 0.0005, 0), (-0.0023, 0.0005, 0), (-0.0016, -0.00035, 0.0006), (0.0016, -0.00035, 0.0006), (0.0016, 0.00035, 0.0006), (-0.0016, 0.00035, 0.0006)], [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)], [(0, 0), (0.003, 0), (0.003, 0.001), (0, 0.001)] * 3, iron), st), iron))
    P.append(hl.tube("tooled", [surf(u, w, -0.0001) for u, w in hem(0.0115)][::2], 0.0008, mat=dark, n=4)); loz = lambda a, b, q: [surf(a * math.cos(t) * abs(math.cos(t)) ** 0.35 / 0.081, 2.36 + b * math.sin(t) * abs(math.sin(t)) ** 0.35, q) for t in [2 * math.pi * i / 20 for i in range(20)]]
    P.append(hl.tube("stamp", loz(0.026, 0.30, -0.0001), 0.0009, mat=dark, n=3, closed=True)); P.append(hl.tube("stamp", loz(0.017, 0.19, -0.0001), 0.0007, mat=dark, n=3, closed=True)); P.append(nails("boss", [(surf(0, 2.36, 0.0002), (cw, sw, 0))], leather, 0.0062, seed, 14))
    net(P, x, y, r, way, leather, dark, iron, seed, k)

def net(P, x, y, r, way, leather, dark, iron, seed, k):
    """The net: one sheet of leather with rounded diamond openings, strands 9 mm wide and 3 mm thick. Its line goes round three balls that lie at the bottom (torus of 36 mm, the ball 28.6) and is gathered below them."""
    sg = SAG[seed - 1]; O = [(r + 0.0086, -0.020), (r + 0.0066, -0.060), (0.0660, -0.120 - sg * 0.5), (0.0662, -0.185 - sg), (0.0664, -0.2066 - sg)] + [(0.036 + 0.0304 * math.cos(RAD(t)), -0.2066 - sg - 0.0304 * math.sin(RAD(t))) for t in (20, 40, 60, 78)] + [(0.0290, -0.2378 - sg), (0.0170, -0.2402 - sg), (0.0100, -0.2452 - sg), (0.0092, -0.2510 - sg)]
    O = [q[:2] for q in hl.catmull([(a, b, 0) for a, b in O], 5)]; S = [0.0]
    for a, b in zip(O, O[1:]): S.append(S[-1] + math.dist(a, b))
    def at(s):
        s = min(max(s, 0.0), S[-1] - 1e-9); i = max(0, next(q for q, v in enumerate(S) if v > s) - 1); f = (s - S[i]) / (S[i + 1] - S[i]); a, b = O[i], O[i + 1]; t = (Vector((*b, 0)) - Vector((*a, 0))).normalized(); return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, -t.y, t.x                    # radius, height, outward normal in the plane (radius, z)
    C, K, B_, h = 6, 8, 0.0296, 0.0050; ph = k.uniform(0, 360 / C); T = math.radians(180 / C); bump = [k.uniform(0, 0.0022) for _ in range(C * 2)]; V, F, U, MI, ids = [], [], [], [], {}; J = int(S[-1] / B_) + 1
    def vert(xi, eta, off, lay):
        key = (round(xi % (2 * C), 3) % (2 * C), round(eta, 3), lay)
        if key not in ids:
            q, z, nr, nz = at(eta * B_); t = xi * T; b = bump[int(xi) % (2 * C)]; b += (bump[(int(xi) + 1) % (2 * C)] - b) * (xi % 1); q += b * math.exp(-((z + 0.13) / 0.05) ** 2); a = RAD(way + ph) + t; q2 = q + nr * off; ids[key] = len(V); V.append((x + q2 * math.cos(a), y + q2 * math.sin(a), Z + z + nz * off))
        return ids[key]
    for j in range(J):
        rho = at(j * B_)[0]; A = rho * T; hh = min(h, 0.30 * A); al = max(0.12, 1 - hh * math.hypot(1, A / B_) / A); be = max(0.12, 1 - hh * math.hypot(1, B_ / A) / B_)
        for i in range(C):
            x0 = 2 * i + (j % 2); D4 = [(1, 0), (0, 1), (-1, 0), (0, -1)]; pts = []
            for q in range(K): a, b = D4[q // 2], D4[(q // 2 + 1) % 4]; f = (q % 2) / 2; pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            rg = []
            for q, (a, b) in enumerate(pts):
                lam = (abs(a / al) ** 1.5 + abs(b / be) ** 1.5) ** (-1 / 1.5); e = lambda lay, off, m: vert(x0 + a * m, max(0.0, min(S[-1] / B_, j + b * m)), off, lay); rg.append((e(0, 0.0017, 1), e(f"o{i},{j},{q}", 0.0008, lam), e(f"i{i},{j},{q}", -0.0011, lam), e(1, -0.0015, 1), (x0 + a) * T * 0.066, (j + b) * B_, (x0 + a * lam) * T * 0.066, (j + b * lam) * B_))
            for q in range(K):
                a, b = rg[q], rg[(q + 1) % K]
                for m in range(3):
                    f = [(a[m], (a[4] if m in (0,) else a[6], a[5] if m in (0,) else a[7])), (b[m], (b[4] if m in (0,) else b[6], b[5] if m in (0,) else b[7])), (b[m + 1], (b[4] if m == 2 else b[6], b[5] if m == 2 else b[7])), (a[m + 1], (a[4] if m == 2 else a[6], a[5] if m == 2 else a[7]))]; f = [v for t, v in enumerate(f) if v[0] != f[t - 1][0]]
                    if len(f) > 2: F.append(tuple(v[0] for v in f)); U += [v[1] for v in f]; MI.append(1 if m == 1 else 0)
    P.append(np_mesh("net", V, F, U, [leather, dark], None, angle=70, mat_index=MI)); P.append(ring("band", r + 0.0080, 0.0046, 0.026, (x, y, Z - 0.020), leather, n=28)); P.append(ring("throat", r + 0.0004, 0.0030, 0.030, (x, y, Z - 0.0150), dark, n=28))
    # lace: three turns round the neck, a knot, two ends; below it the leather opens again a little
    zn = Z - 0.2495 - sg; coil = [(x + 0.0112 * math.cos(t), y + 0.0112 * math.sin(t), zn + 0.0034 - 0.0068 * t / (6 * math.pi)) for t in [6 * math.pi * i / 30 for i in range(31)]]; P.append(hl.tube("lace", coil, 0.0013, mat=dark, n=4)); P.append(hl.lathe("ruff", [(0.0090, 0.0060), (0.0092, -0.0010), (0.0125, -0.0080), (0.0165, -0.0135), (0.0150, -0.0140), (0.0110, -0.0080), (0.0070, 0.0010)], (x, y, zn), leather, None, 18))
    a = RAD(way + k.uniform(-50, 50)); d = (math.cos(a), math.sin(a)); P.append(hl.sphere("knot", 0.0030, (x + 0.0130 * d[0], y + 0.0130 * d[1], zn), dark, None, 8))
    for s in (-1, 1): l = k.uniform(0.028, 0.046); P.append(hl.tube("end", hl.catmull([(x + 0.0130 * d[0], y + 0.0130 * d[1], zn), (x + 0.0185 * d[0] - s * 0.006 * d[1], y + 0.0185 * d[1] + s * 0.006 * d[0], zn - 0.006), (x + 0.0180 * d[0] - s * 0.010 * d[1], y + 0.0180 * d[1] + s * 0.010 * d[0], zn - l * 0.6), (x + 0.0165 * d[0] - s * 0.009 * d[1], y + 0.0165 * d[1] + s * 0.009 * d[0], zn - l)], 3), 0.0013, mat=dark, n=4))

LEG = [(0, 0.022), (0.036, 0.022), (0.044, 0.026), (0.047, 0.034), (0.044, 0.042), (0.038, 0.046), (0.036, 0.052), (0.040, 0.060), (0.0415, 0.068), (0.039, 0.076), (0.041, 0.080), (0.046, 0.084), (0.050, 0.100), (0.0590, 0.150), (0.0665, 0.205), (0.0705, 0.255), (0.0700, 0.290), (0.0650, 0.318), (0.0560, 0.336), (0.0480, 0.344), (0.0455, 0.350), (0.0500, 0.354), (0.0580, 0.357), (0.0645, 0.364), (0.0670, 0.374), (0.0650, 0.384), (0.0590, 0.391), (0.0500, 0.396), (0.0470, 0.402), (0.0480, 0.410), (0.0560, 0.418), (0.0600, 0.426), (0.0605, 0.434), (0, 0.434)]

def leg(P, x, y, wood, brass, seed):
    prof = [(0, 0.022)] + [(a, b) for a, b in LEG[1:-1]] + [(0, 0.434)]; o = hl.lathe("leg", prof, mat=wood, n=33)
    d = o.data; co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3); a = np.arctan2(co[:, 1], co[:, 0]); z = co[:, 2]; r = np.hypot(co[:, 0], co[:, 1]); w = np.clip((z - 0.098) / 0.012, 0, 1) * np.clip((0.322 - z) / 0.012, 0, 1); co[:, :2] *= (1 - 0.030 * w * np.clip(np.cos(a * 11) * 2.4 - 1.35, 0, 1) * (r > 0.03))[:, None]; d.vertices.foreach_set("co", co.ravel()); d.update(); hl.weighted(o); thin(o, 0.62)
    P.append(at_rot(o, (x, y, 0), (0, 0, seed * 37))); P.append(hl.box("post", (0.130, 0.130, 0.262), (x, y, 0.434 + 0.131), wood, None, 0.004, 3, grain="z", seed=seed))
    for q in (0.446, 0.462): P.append(hl.sweep("ring", [(x + sx * 0.0650, y + sy * 0.0650, q) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0.0, -0.004), (0.0035, -0.0025), (0.0045, 0), (0.0035, 0.0025), (0, 0.004)], mat=wood, closed=True))
    P.append(at_rot(hl.lathe("foot", [(0, 0), (0.0440, 0), (0.0470, 0.0016), (0.0460, 0.0046), (0.0200, 0.0076), (0.0090, 0.0092), (0.0080, 0.0120), (0.0080, 0.0225), (0, 0.0225)], mat=brass, n=36), (x, y, 0)))

def apron(P, a, b, n, wood, seed):
    """Board between two posts, its lower edge a flat arch with a bead along it. a, b: ends in plan, n: outwards. The ends are put in the order that keeps M a turn: a mirror would show the board from inside only."""
    a, b, n = Vector((*a, 0)), Vector((*b, 0)), Vector((*n, 0)); a, b = (b, a) if (b - a).cross(n).z > 0 else (a, b); d = (b - a).normalized(); L = (b - a).length; z0, z1 = 0.468, 0.700; g = lambda u: (lambda w: w * w * (3 - 2 * w))(min(1, max(0, u))); q = [(L * i / 32, z0 + 0.098 * (0.72 * g((min(i, 32 - i) / 32 - 0.035) / 0.30) + 0.28 * math.sin(math.pi * i / 32))) for i in range(33)]
    o = hl.extrude("apron", [(x, z) for x, z in q] + [(L, z1), (0, z1)], 0.022, mat=wood, bev=0.002, plane="xz", grain="x", seed=seed); M = Matrix(((d.x, -n.x, 0, a.x), (d.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1))); P.append(tilt(o, M @ Matrix.Translation((0, 0.0, 0))))
    pt = [tuple(a + d * x + n * 0.0215 + Vector((0, 0, z + 0.010))) for x, z in q]; P.append(hl.tube("bead", pt, 0.0048, mat=wood, n=8))

def build(ctx, seed=0):
    root = ctx.root("pool_table"); wood, cloth, slate, leather, dark, brass, pearl = (ctx.mat(m) for m in ("loft_wood_dark", "loft_cloth", "soapstone", "loft_leather", "loft_leather_dark", "loft_brass", "loft_pearl"))
    # bed: slate in three pieces under one cloth, which goes 12 mm down into the pockets
    bed = [hl.extrude("cloth", bed_outline(DW - 0.002), 0.0120, (0, 0, Z - 0.0120), cloth, None, 0.0040, 3, grain="x")]; one(bed, "bed", root)
    S = [hl.extrude("slate", bed_outline(DW - 0.004, 0.0015), 0.0130, (0, 0, Z - 0.0250), slate, None, 0.0012, 1, grain="x")]; h, c, s = HY, P0["corner"], P0["side"]; R = []
    for y in (-1, 1):
        for x in (-1, 1): a, b = (x * s, y * h), (x * (HX - c), y * h); rubber(R, a, b, (0, y), (P0["sideCut"], P0["cornerCut"]), cloth)
        rubber(R, (y * HX, -(h - c)), (y * HX, h - c), (y, 0), (P0["cornerCut"], P0["cornerCut"]), cloth)
    one(R, "cushions", root)
    # rails of wood: six boards with their outer moulding, sights, a frame below them
    W = []; long_, short, s0, xe = wood_ends(); t = 0.028; e = OUT - 0.018; mir = lambda pts, sx, sy: [(x * sx, y * sy) for x, y in pts][::(1 if sx * sy > 0 else -1)]
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        W.append(hl.extrude("rail", mir(long_, sx, sy), t, (0, 0, TOP - t), wood, None, 0.0022, 2, grain="x", seed=11 + i)); p = [(sx * s0, sy * (HY + e), TOP), (sx * xe, sy * (HY + e), TOP)]; p = p if sx * sy < 0 else p[::-1]; W.append(hl.sweep("edge", p, EDGE, mat=wood))
        W.append(hl.box("under", (xe - s0 - 0.004, 0.030, 0.052), (sx * (xe + s0) / 2, sy * (HY + e - 0.006), TOP - t - 0.026), wood, None, 0.002, 1, grain="x", seed=31 + i))
        W.append(hl.box("liner", (xe - s0 - 0.030, 0.090, 0.022), (sx * ((xe + s0) / 2 - 0.010), sy * (HY + 0.092), TOP - t - 0.040), wood, None, 0.002, 1, grain="x", seed=51 + i))
    ye = xe - HX + HY
    for sx in (1, -1):
        W.append(hl.extrude("rail_end", mir(short, sx, 1), t, (0, 0, TOP - t), wood, None, 0.0022, 2, grain="y", seed=21 + sx)); p = [(sx * (HX + e), -ye, TOP), (sx * (HX + e), ye, TOP)]; W.append(hl.sweep("edge", p if sx > 0 else p[::-1], EDGE, mat=wood))
        W.append(hl.box("under", (0.030, 2 * ye - 0.004, 0.052), (sx * (HX + e - 0.006), 0, TOP - t - 0.026), wood, None, 0.002, 1, grain="y", seed=41 + sx)); W.append(hl.box("liner", (0.090, 2 * ye - 0.040, 0.022), (sx * (HX + 0.092), 0, TOP - t - 0.040), wood, None, 0.002, 1, grain="y", seed=61 + sx))
    dia = [(-0.0095, 0), (0, -0.0052), (0.0095, 0), (0, 0.0052)]; far = 0.0937; sights = [(k * 0.2794, s * (HY + far), 0) for k in (-3, -2, -1, 1, 2, 3) for s in (-1, 1)] + [(s * (HX + far), k * 0.2794, 90) for k in (-1, 0, 1) for s in (-1, 1)]
    for x, y, r in sights: W.append(at_rot(hl.extrude("sight", dia, 0.0012, mat=pearl, bev=0.0002, segs=1), (x, y, TOP - 0.0010), (0, 0, r)))
    # cabinet: posts and legs, arched aprons, a frame that carries the slate
    lx, ly = 0.990, 0.478
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))): leg(W, sx * lx, sy * ly, wood, brass, 3 + i)
    fy, fx = ly + 0.047, lx + 0.047
    for s in (-1, 1): apron(W, (-lx + 0.060, s * fy), (lx - 0.060, s * fy), (0, s), wood, 71 + s); apron(W, (s * fx, -ly + 0.060), (s * fx, ly - 0.060), (s, 0), wood, 81 + s)
    for z, g, hh in ((0.7060, 0.020, 0.016), (0.7175, 0.030, 0.009)):      # steps below the slate, cut out at the side pockets
        for s in (-1, 1):
            for q in (-1, 1): W.append(hl.box("step", (lx + 0.047 - 0.082 + g, 0.050, hh), (q * (0.082 + lx + 0.047 + g) / 2, s * (fy - 0.002 + g - 0.003), z), wood, None, 0.003, 2, grain="x", seed=91 + q))
            W.append(hl.box("step", (0.050, 2 * (ly + 0.030) + 2 * g - 0.060, hh), (s * (fx - 0.002 + g - 0.003), 0, z), wood, None, 0.003, 2, grain="y", seed=95 + s))
    pine = ctx.mat("loft_wood"); W += [hl.box("beam", (0.070, 2 * fy - 0.05, 0.110), (x, 0, 0.6655), pine, None, 0.003, 1, grain="y", seed=int(x * 10) + 40) for x in (-0.60, 0, 0.60)]; W += [hl.box("rim", (2 * lx - 0.14, 0.040, 0.060), (0, s * (fy - 0.045), 0.6900), pine, None, 0.003, 1, grain="x", seed=7) for s in (-1, 1)]; W += [hl.box("rim2", (0.040, 2 * ly - 0.14, 0.060), (s * (fx - 0.045), 0, 0.6900), pine, None, 0.003, 1, grain="y", seed=8) for s in (-1, 1)]
    one(W + S, "wood", root); N = []
    for i, (x, y, r, w) in enumerate(pockets()): pocket(N, x, y, r, w, "side" if i in (1, 4) else "corner", leather, dark, dark, i + 1)
    ctx.hs(one(N, "nets", root), {"mat": "leather"})
    colliders(ctx, root); ctx.hs(root, {"behavior": "pool", "name": "pool table", "mat": "wood", "pool": P0}); return root

def colliders(ctx, root):
    """Bed with open pockets, rails, nets as six walls and a bottom, legs. The rails begin 1.5 mm behind the nose: a ball that lies at a cushion does not touch them."""
    c = lambda size, at, rot=(0, 0, 0), mat=None: (lambda o: ctx.hs(o, {"mat": mat}) if mat else o)(ctx.col(root, size, at, rot)); g = "fabric"; t = 0.060; m = Z - t / 2
    c((2 * HX - 0.150, 2 * HY + 0.008, t), (0, 0, m), mat=g)
    for s in (-1, 1): c((0.125, 2 * HY - 0.150, t), (s * (HX - 0.0125), 0, m), mat=g)
    for x, y, r, w in (pockets()[i] for i in (0, 2, 3, 5)): d = r + 0.055; c((0.110, 0.150, t), (x - d * math.cos(RAD(w)), y - d * math.sin(RAD(w)), m), (0, 0, w), g)
    b = 0.0015; e = OUT; rail = lambda size, at: c(size, at)
    for sy in (-1, 1):
        for sx in (-1, 1): x0, x1 = P0["side"] + 0.002, HX - P0["corner"] + 0.030; c((x1 - x0, e - b, 0.118), (sx * (x0 + x1) / 2, sy * (HY + (e + b) / 2), TOP - 0.059)); c((0.045, 0.100, 0.118), (sx * (x1 + 0.0225), sy * (HY + 0.110), TOP - 0.059))
        y1 = HY - P0["corner"] + 0.030; c((e - b, 2 * y1, 0.118), (sy * (HX + (e + b) / 2), 0, TOP - 0.059))
        for sx in (-1, 1): c((0.100, 0.045, 0.118), (sy * (HX + 0.110), sx * (y1 + 0.0225), TOP - 0.059))
    for k, (x, y, r, w) in enumerate(pockets()):
        q = 0.0625; deep = SAG[k] + 0.0020          # the bottom lies where the balls touch the leather: with one height for all they hung 3 to 16 mm in the air
        for i in range(6): a = w + 60 * i; low = Z - 0.232 - deep; hi = TOP if abs((60 * i + 180) % 360 - 180) < 70 else Z - 0.004; c((0.010, 0.080, hi - low), (x + (q + 0.005) * math.cos(RAD(a)), y + (q + 0.005) * math.sin(RAD(a)), (hi + low) / 2), (0, 0, a), "leather")
        c((0.130, 0.130, 0.012), (x, y, Z - 0.241 - deep), (0, 0, w), "leather")
    for sx in (-1, 1):
        for sy in (-1, 1): c((0.130, 0.130, 0.70), (sx * 0.990, sy * 0.478, 0.35))
        c((0.030, 0.84, 0.16), (sx * 1.045, 0, 0.62)); c((1.86, 0.030, 0.16), (0, sx * 0.535, 0.62))
