"""Club chair in waxed cognac leather with roll arms and low wings, 0.84 x 0.88 x 0.87 m, seat 0.46 high: pleated scrolls, welts, antique nails, a closed outside back from the top roll down to the rail,
square tapered legs, the rear ones raked. One heavy prop with an empty for sitting.
Params: ottoman = True builds the matching footstool (0.62 x 0.46 x 0.42) instead. Front faces -Y.
The leather is even and well kept: CALM is the share of the old folds and waves that is left (1 = the worn chair of before)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from study_common import along, arc, block, box_cushion, creases, decimate, even, folds, join_at, lay_uv, loft, noise, normals2, np_mesh, path_pts, rounded_run, softbox, thin
META = {"id": "armchair", "size": [0.84, 0.88, 0.87], "room": "f1_study"}
R, ZR, CX = 0.070, 0.560, 0.347                                            # roll of the arm: radius, height and distance of its middle
ZB, YF, YB = 0.124, -0.415, 0.402                                          # lower edge of the body, front of the arms, nominal back
WING = 0.3515                                                              # half width of the back above the arms
CALM = 0.42
PITCH = 0.0162                                                             # nails
_RZ, _RY = (0.10, 0.26, 0.44, 0.62, 0.735, 0.80), (0.381, 0.390, 0.400, 0.412, 0.4245, 0.440)
rear = lambda z: float(np.interp(z, _RZ, _RY))                             # line of the outside back, leaning
rise = lambda y: 0.018 * max(0.0, (y - YF) / (YB - YF)) ** 1.5             # the arms climb a little towards the back
_ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, (x - a) / (b - a))))

def nails(name, items, mat, r=0.0056, n=6):
    """Upholstery nails: items [(point, normal)]. Domed heads of twelve triangles, one mesh; u of the UV = way from the crown (0) to the rim (0.76), see study_nail."""
    V, F, U = [], [], []; cs = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]; g = (math.sqrt(5) - 1) / 2
    for k, (p, m) in enumerate(items):
        q = Vector(m).to_track_quat("Z", "Y"); p = Vector(p); o = len(V); V.append(tuple(p + q @ Vector((0, 0, r * 0.52)))); v0 = k * g % 1.0
        for f, h in ((0.62, 0.38), (1.02, 0.0)): V += [tuple(p + q @ Vector((r * f * c, r * f * s, r * h))) for c, s in cs]
        for i in range(n): j = (i + 1) % n; a, b = v0 + i / n, v0 + (i + 1) / n; F += [(o, o + 1 + i, o + 1 + j), (o + 1 + i, o + 1 + n + i, o + 1 + n + j, o + 1 + j)]; U += [(0.0, (a + b) / 2), (0.42, a), (0.42, b), (0.42, a), (0.76, a), (0.76, b), (0.42, b)]
    return np_mesh(name, V, F, U, mat, None, angle=80)

def _skin(seed, amp=1.0, deep=1.0):
    """Leather over padding: slow waves, a few long folds, fine pull lines."""
    def f(q, n, a, s):
        P = np.stack([q[:, 0], q[:, 1], s], 1) + seed * 1.37; return CALM * amp * (noise(P, (5, 5, 4), seed) * 0.0028 + noise(P, 15, seed + 1) * 0.0009 - deep * (creases(P, (7, 7, 2.2), seed + 2, 0.20) * 0.0022 + creases(P, (16, 16, 5), seed + 3, 0.14) * 0.0010))
    return f

def _facing(P, name, line, y, mat, brass, put, n, seed, pad=0.006, inset=0.0125, skip=lambda p: False, cord=0.0030, rub=None):
    """Padded panel on the end of a rolled part: board, piping round the edge, a row of nails inside it. put(a, b, y) -> xyz, n = its outward normal, y the depth of the plane."""
    N = normals2(line); shr = lambda k: [(p[0] - q[0] * k, p[1] - q[1] * k) for p, q in zip(line, N)]; n = Vector(n)
    rings = [(0.0010, 0.0), (0.0022, pad * 0.55), (0.0060, pad * 0.92), (0.0105, pad)]          # not deeper: 24 mm inside, the points beside the square lower corners pass each other and the panel gets a hole there
    V, F, U = [], [], []; m = len(line)
    for k, z in rings: V += [tuple(Vector(put(a, b, y)) + n * z) for a, b in shr(k)]
    for j in range(len(rings) - 1): F += [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for i in range(m)]
    F.append(tuple(range((len(rings) - 1) * m, len(rings) * m))); a = Vector(put(1, 0, 0)) - Vector(put(0, 0, 0)); b = Vector(put(0, 1, 0)) - Vector(put(0, 0, 0)); flip = a.cross(b).dot(n) < 0; F = [f[::-1] for f in F] if flip else F
    co = [p for k, _ in rings for p in shr(k)]; dv = seed * 0.11 if rub is None else 0.45 - rub; U = [(co[i][0] + seed * 0.37, co[i][1] + dv) for f in F for i in f]
    P.append(np_mesh(name, V, F, U, mat, None, angle=50)); P.append(hl.tube(name + "_cord", [tuple(Vector(put(*p, y)) + n * 0.0008) for p in even(shr(0.0004), 0.030)], cord, mat=mat, n=5, closed=True))
    pts = [tuple(Vector(put(*p, y)) + n * (pad * 0.99)) for p in shr(inset)]; brass.extend((p, n) for p, _ in along(pts, PITCH, True) if not skip(p))

def _legs(P, ctx, spots, h, rake=()):
    """Square tapered legs, 48 mm at the rail, 32 mm at the floor, dark stain, a glide below. rake = numbers of the legs that lean back by 9 degrees."""
    wood = ctx.mat("study_leg")
    for i, (x, y) in enumerate(spots):
        d = 0.158 * (h - 0.004) if i in rake else 0.0; q = lambda w, dy, z: [(x - w, y - w + dy, z), (x + w, y - w + dy, z), (x + w, y + w + dy, z), (x - w, y + w + dy, z)]
        P.append(block("leg", q(0.0160, d, 0.0040), q(0.0240, 0.0, h + 0.006), wood, bev=0.0026, segs=3, seed=i + 5, grain="z")); P.append(hl.lathe("glide", [(0, 0.0), (0.0098, 0.0), (0.0112, 0.0010), (0.0112, 0.0030), (0.0095, 0.0044), (0, 0.0044)], (x, y + d, 0), ctx.mat("study_felt_black"), None, 16))

def _arm(P, s, line, lea, seed):
    """One arm: loft along y; pleats where the leather is drawn into the scroll, an uneven roll, folds in the corner at the back and where the elbow lies."""
    ln = line if s > 0 else [(-a, b) for a, b in line[::-1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(ln), axis=0), axis=1))]; A = np.array(ln); at = lambda x, z: float(d[int(np.argmin((A[:, 0] - s * x) ** 2 + (A[:, 1] - z) ** 2))])
    top = at(CX - 0.012, ZR + R)
    def put(a, b, y): t = (y - YF) / (YB - YF); return (a, YF + t * (rear(b) - YF), b + rise(y) * _ss(0.40, 0.50, b))
    inn = lambda t: (CX + R * math.cos(math.radians(t)), ZR + R * math.sin(math.radians(t)))                    # point on the roll, 180 = towards the seat
    C = [([(0.255, at(0.2770, 0.500)), (0.205, at(*inn(178))), (0.150, at(*inn(160)))], 0.0026, 0.0052), ([(0.262, at(0.2768, 0.460)), (0.215, at(0.2768, 0.470)), (0.180, at(0.2768, 0.492))], 0.0020, 0.0046),
         ([(-0.060, at(*inn(170))), (-0.048, at(*inn(128))), (-0.056, at(*inn(92)))], 0.0018, 0.0050), ([(-0.105, at(*inn(150))), (-0.088, at(*inn(112)))], 0.0013, 0.0042)] if s > 0 else \
        [([(0.250, at(0.2770, 0.505)), (0.190, at(*inn(172))), (0.120, at(*inn(150)))], 0.0029, 0.0055), ([(0.258, at(0.2768, 0.450)), (0.200, at(0.2768, 0.476))], 0.0017, 0.0044),
         ([(-0.010, at(*inn(165))), (-0.020, at(*inn(120))), (0.002, at(*inn(84)))], 0.0020, 0.0052), ([(-0.150, at(*inn(140))), (-0.140, at(*inn(98)))], 0.0012, 0.0040)]
    fold = folds(C); sk = _skin(11 + s); K, ph = (10.6, 0.4) if s > 0 else (12.2, 1.9)
    def full(q, n, a, t):
        x, z = s * q[:, 0] - CX, q[:, 1] - ZR; roll = np.clip((z + 0.052) / 0.02, 0, 1) * np.clip((np.hypot(x, z) - 0.055) / 0.01, 0, 1); th = np.arctan2(z, x); f = np.clip(t - YF, 0, 1); e = np.clip((t - YF) / (YB - YF), 0, 1)
        out = sk(q, n, a, t) * np.clip(np.sin(e * np.pi) * 3 + 0.25, 0, 1) + 0.0042 * np.clip(np.sin(e * np.pi), 0, 1) ** 0.5
        out = out + roll * (0.05 * R * np.sin(t * (6.8 if s > 0 else 5.6) + ph) + CALM * 0.0024 * np.exp(-((t + (0.07 if s > 0 else 0.02)) / 0.09) ** 2) * -1.6 * np.clip(np.cos(th - 1.75), 0, 1))                  # thicker and thinner, a hollow under the forearm
        out = out + roll * np.exp(-f / 0.017) * (0.0019 * np.cos(th * K + ph + 6 * f) ** 3 - 0.0030)                                                                                       # pleats, drawn in at the scroll
        return out + CALM * fold(t, a)
    st = [(y, i) for y, i in rounded_run(YF, YB, 0.0085, 0.006)]; o = loft("arm", ln, st, put, lea, full, seed=seed, flip=True, rub=top); P.append(decimate(o, 0.080)); return ln

def _outback(P, lea, brass):
    """Outside back in one piece: from the rail up behind the arm rolls and the wings, under the top roll. Welt all round, nails inside it."""
    zr = ZR + rise(YB); top = 0.742
    def half(z):
        w = float(np.interp(z, (ZB, 0.24, 0.47, 0.52), (0.3845, 0.3910, 0.3935, 0.3925))); d = z - zr
        if d > R - 1e-6: return WING
        if d > -R * 0.75: w = max(w if d < -0.03 else 0, CX + math.sqrt(R * R - d * d))
        return max(w, WING)
    zs = [ZB + (0.50 - ZB) * i / 12 for i in range(13)] + [0.50 + (zr + R - 0.50) * (1 - math.cos(math.pi / 2 * i / 9)) for i in range(1, 9)][::1] + [zr + R * math.sin(math.radians(a)) for a in (62, 72, 80, 86, 90)] + [zr + R + (top - zr - R) * i / 4 for i in range(1, 5)]; zs = sorted(set(round(z, 5) for z in zs)); U_ = [-1, -0.990, -0.970, -0.93] + [-0.80 + 1.6 * i / 13 for i in range(14)] + [0.93, 0.970, 0.990, 1]; sk = _skin(91, 1.0, 0.8); V, F, UV = [], [], []
    for z in zs:
        w = half(z)
        for u in U_:
            e = min((1 - abs(u)) * w, z - ZB, top - z); pad = 0.0078 * (1 - math.exp(-max(e, 0) / 0.0045)) + 0.0060 * (1 - abs(u) ** 3) * math.sin(math.pi * (z - ZB) / (top - ZB)) ** 0.7; x = u * w; V.append((x, rear(z) - 0.0010 + pad, z))
    q = np.array(V); wob = sk(q[:, [0, 2]], None, None, q[:, 0] * 0); q[:, 1] += wob * np.clip((1 - np.abs(q[:, 0]) / 0.40) * 9, 0, 1) * np.clip((top - q[:, 2]) / 0.05, 0, 1); V = q; m = len(U_)
    for j in range(len(zs) - 1):
        for i in range(m - 1): f = (j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1); F.append(f); UV += [(-V[k][0] + 1.31, V[k][2] - 0.300) for k in f]
    P.append(np_mesh("outback", V, F, UV, lea, None, angle=70))
    rim = [(half(z), z) for z in zs] + [(-half(z), z) for z in zs[::-1]]; path = even(rim, 0.034); P.append(hl.tube("outback_cord", [(x, rear(z) + 0.0004, z) for x, z in path], 0.0030, mat=lea, n=5, closed=True))          # no nails behind: it stands in the corner

def chair(ctx, root):
    lea = ctx.mat("study_leather"); P, brass = [], []
    # arm section, right side, outside = +x; counter-clockwise seen from the front with x to the right and z up
    prof = [(0.279, ZB), (0.384, ZB), (0.390, 0.24), (0.393, 0.38), (0.392, 0.470), (0.388, 0.492)] + arc(CX, ZR, R, -42, 188, 30) + [(0.2780, 0.500), (0.2765, 0.40), (0.2775, 0.26)]; line = even(prof, 0.0085); coarse = even(prof, 0.0150)
    for s in (-1, 1):
        _arm(P, s, line, lea, 5 + s); fl = coarse if s > 0 else [(-a, b) for a, b in coarse[::-1]]
        _facing(P, "arm_face", fl, YF, lea, brass, lambda a, b, y: (a, y, b), (0, -1, 0), 3 + s, pad=0.0065 if s > 0 else 0.0074, rub=ZR + 0.02)
        P.append(hl.tube("roll_cord", [(s * 0.3925, y, 0.4860 + rise(y)) for y in [YF + 0.004 + (rear(0.49) - YF - 0.006) * i / 6 for i in range(7)]], 0.0028, mat=lea, n=5))          # piping under the roll, on the outside
    # back: section seen from the right side, (y, z); between the arms it is narrow, from the rolls upwards it has the width of the wings, which stand 65 mm deep in the arms
    inner = [(0.205, 0.330), (0.222, 0.44), (0.246, 0.56), (0.274, 0.67), (0.300, 0.755), (0.322, 0.812), (0.352, 0.848), (0.392, 0.860), (0.430, 0.846), (0.450, 0.812), (0.440, 0.778), (0.4220, 0.735), (0.4095, 0.62), (0.3975, 0.44), (0.3875, 0.26), (0.379, ZB), (0.30, ZB), (0.225, ZB + 0.02)]
    bl = even(path_pts(inner, 5), 0.0110)[::-1]; half = lambda z: 0.2785 + (WING - 0.2785) * _ss(0.500, 0.572, z)
    def bput(a, b, t): k = _ss(0.60, 0.82, b); return (t * half(b), a + 0.010 * abs(t) ** 2.5 * k, b - 0.026 * abs(t) ** 4 * k)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(bl), axis=0), axis=1))]; crown = float(d[int(np.argmax(np.array(bl)[:, 1]))]); sk = _skin(31)
    bf = folds([([(-0.265, 0.505), (-0.205, 0.530), (-0.140, 0.522)], 0.0030, 0.0060), ([(-0.268, 0.560), (-0.225, 0.590), (-0.190, 0.640)], 0.0022, 0.0050), ([(0.266, 0.490), (0.190, 0.525), (0.105, 0.528)], 0.0027, 0.0062), ([(0.262, 0.575), (0.215, 0.612)], 0.0018, 0.0046), ([(0.30, 0.800), (0.262, 0.760), (0.250, 0.715)], 0.0015, 0.0050), ([(-0.31, 0.790), (-0.275, 0.745)], 0.0013, 0.0046)])
    def bfull(q, n, a, t):
        front = np.clip(-n[:, 0], 0, 1); k = np.clip(1 - np.abs(t) ** 3.0, 0, 1); v = np.clip((q[:, 1] - 0.36) / 0.44, 0, 1); lum = np.exp(-((q[:, 1] - 0.56) / 0.10) ** 2)
        pull = creases(np.stack([t * 0.30, q[:, 1], t * 0], 1) + 3.1, (26, 2.4, 1), 77, 0.30) * np.exp(-((q[:, 1] - 0.585) / 0.085) ** 2) * k          # upright folds where the back is leaned on
        lean = 0.0060 * np.exp(-((t - 0.10) / 0.45) ** 2 - ((q[:, 1] - 0.70) / 0.075) ** 2)                                                    # hollow of the shoulders, not in the middle
        return sk(q, n, a, t * 0.3) + front * (k * (0.026 * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.7 + 0.006 * lum - 0.7 * lean) - CALM * (pull * 0.0036 - bf(t * 0.32, q[:, 1]))) + (1 - front) * k * 0.0016
    st = [(-1 + 0.022 * i / 3, 0.006 * (1 - math.sin(math.pi / 2 * i / 3))) for i in range(3)]; st = st + [(-0.978 + 1.956 * i / 64, 0.0) for i in range(65)] + [(-a, b) for a, b in st[::-1]]; P.append(decimate(loft("back", bl, st, bput, lea, bfull, seed=9, rub=crown, su=0.35), 0.13))
    zt = lambda y, x=0.356: ZR + rise(y) + math.sqrt(max(0.0, R * R - (x - CX) ** 2)); ear = even(path_pts(inner, 5), 0.0165)[::-1]; k = next(i for i, p in enumerate(ear) if p[1] < 0.580); ear = [p for p in ear[k:] + ear[:k] if p[1] >= 0.580]          # only what stands above the middle of the roll, so that the panel is flat
    for s in (-1, 1):
        _facing(P, "wing", ear, s, lea, brass, bput, (s, 0, 0), 7 + s, pad=0.005, skip=lambda p: p[2] < zt(p[1]) + 0.012)
        w = WING + 0.0048; joint = [(s * w, y, zt(y, w) + 0.0020) for y in [0.4135 - (0.4135 - 0.276) * i / 7 for i in range(8)]] + [(s * x, 0.2655 + 0.004 * i, zt(0.268, x) + 0.0020) for i, x in enumerate((0.340, 0.320, 0.302, 0.288, 0.2795))]
        P.append(hl.tube("wing_cord", hl.fillet_path(joint, 0.010, 2), 0.0028, mat=lea, n=5))                          # welt in the joint between wing and arm, round the front corner into the seat
    _outback(P, lea, brass)
    # front rail with a row of nails along the bottom, dark lining below
    sk2 = _skin(51, 0.9, 0.6)
    def rail(q): d = np.exp(-((q[:, 0] / 0.26) ** 8)); f = np.clip(-q[:, 1] / 0.32, 0, 1) ** 8; q[:, 1] -= f * d * (0.010 * (1 - (np.minimum(np.abs(q[:, 2]) / 0.097, 1)) ** 4) + sk2(q[:, [0, 2]], None, None, q[:, 1] * 0)); return q
    P.append(decimate(softbox("rail", (0.556, 0.660, 0.194), 0.008, 0.032, 2, rail, lea, None, (0, -0.072, ZB + 0.097), seed=13, skip="+y-z"), 0.35)); P.append(hl.tube("rail_cord", [(-0.276 + 0.552 * i / 6, -0.4030, ZB + 0.004) for i in range(7)], 0.0028, mat=lea, n=5)); k = round(0.532 / PITCH); brass += [((-0.266 + 0.532 * i / k, -0.4085, ZB + 0.0150), Vector((0, -1, 0.05))) for i in range(k + 1)]
    P.append(hl.box("lining", (0.70, 0.74, 0.004), (0, -0.02, ZB + 0.001), ctx.mat("study_felt_black"), None, 0, 1)); _legs(P, ctx, [(-0.350, -0.376), (0.350, -0.376), (-0.336, 0.318), (0.336, 0.318)], ZB, (2, 3))
    P.append(nails("nails", brass, ctx.mat("study_nail"))); join_at(P, "chair_body", root)
    # seat: crowned, a hollow a hand's width off the middle, folds that run in from the corners
    sf = folds([([(-0.262, -0.296), (-0.205, -0.245), (-0.150, -0.226)], 0.0026, 0.0062), ([(-0.266, -0.225), (-0.225, -0.196), (-0.190, -0.190)], 0.0018, 0.0050), ([(0.260, -0.300), (0.215, -0.236), (0.180, -0.165)], 0.0030, 0.0066), ([(0.255, -0.200), (0.205, -0.150)], 0.0016, 0.0048),
                ([(-0.260, 0.285), (-0.200, 0.232), (-0.160, 0.170)], 0.0028, 0.0064), ([(0.262, 0.280), (0.190, 0.236), (0.120, 0.230)], 0.0025, 0.0060), ([(0.265, 0.180), (0.215, 0.150)], 0.0015, 0.0046), ([(-0.105, 0.120), (-0.020, 0.136), (0.070, 0.122)], 0.0020, 0.0070), ([(-0.070, -0.100), (0.010, -0.118), (0.075, -0.104)], 0.0013, 0.0066)])
    def worn(q):
        up = np.clip(q[:, 2] / 0.05, 0, 1); x, y = q[:, 0], q[:, 1]; r2 = ((x - 0.038) / 0.150) ** 2 + ((y - 0.018) / 0.155) ** 2
        e = np.exp(-((y + 0.225) / 0.060) ** 2) + 0.7 * np.exp(-((y - 0.20) / 0.050) ** 2); q[:, 2] += up * (CALM * (sf(x, y) - e * creases(q + 4.0, (3.2, 30, 6), 71, 0.30) * 0.0022) - 0.0085 * np.exp(-r2) + 0.0026 * np.exp(-((np.sqrt(r2) - 1.55) / 0.35) ** 2)); return q
    c = box_cushion("seat", (0.546, 0.626, 0.140), lea, root, (0, -0.099, 0.394), (2.0, 0, 0), crown=0.031, crown_low=0.002, bulge=0.0135, wrinkle=0.0020, sag=0.0, seed=23, step=0.0100, cord=0.0028, plan=0.030, soft=0.35, deform=worn); c.name = "seat_cushion"; lay_uv(c, 2, 1, 1, -0.306); lay_uv(c, 1, -1, 2, 0.052)
    ctx.fx("seat", {"seat": True, "eye": 0.74, "name": "armchair"}, (0, -0.08, 0.475), root); ctx.hs(root, {"prop": True, "mass": 26, "mat": "fabric", "collider": "compound", "soft": "chair", "name": "leather armchair"})
    for s in (-1, 1): ctx.col(root, (0.118, 0.805, 0.44), (s * 0.336, -0.012, 0.344)); ctx.col(root, (0.140, 0.805, 0.085), (s * 0.346, -0.012, 0.594)); ctx.col(root, (0.05, 0.05, 0.124), (s * 0.350, -0.376, 0.062)); ctx.col(root, (0.05, 0.06, 0.124), (s * 0.336, 0.327, 0.062))
    ctx.col(root, (0.55, 0.64, 0.345), (0, -0.100, 0.2965)); ctx.col(root, (0.70, 0.150, 0.30), (0, 0.352, 0.70), (-9, 0, 0)); ctx.col(root, (0.55, 0.170, 0.44), (0, 0.310, 0.344)); return thin(root, 1.0, seat_cushion=0.12)

def stool(ctx, root):
    lea = ctx.mat("study_leather"); P, brass = [], []; w, d, zb, zt = 0.62, 0.46, 0.124, 0.306; sk = _skin(61, 0.9, 0.7); hh = (zt - zb) / 2
    def swell(o, z): return 0.0085 * (1 - min(abs(z) / hh, 1) ** 2.4) * (1 - min(abs(o), 1) ** 6)
    def skirt(q):
        for a, h in ((0, w / 2), (1, d / 2)): o = q[:, [1 - a, 2]]; g = (d if a == 0 else w) / 2; f = np.sign(q[:, a]) * np.clip(np.abs(q[:, a]) / h, 0, 1) ** 12; q[:, a] += f * (sk(o, None, None, q[:, a]) + 0.0085 * (1 - np.minimum(np.abs(q[:, 2]) / hh, 1) ** 2.4) * (1 - np.minimum(np.abs(o[:, 0]) / g, 1) ** 6))
        return q
    P.append(decimate(softbox("box", (w, d, zt - zb), 0.012, 0.030, 3, skirt, lea, None, (0, 0, (zt + zb) / 2), seed=3, skip="-z"), 0.40)); rr = hl.rounded_rect(w + 0.001, d + 0.001, 0.012, 3); P.append(hl.tube("cord", [(x, y, zb + 0.003) for x, y in rr], 0.0028, mat=lea, n=6, closed=True))
    zn = zb + 0.0150
    for p, t in along([(x, y, zn) for x, y in hl.rounded_rect(w, d, 0.012, 3)], PITCH, True): n = Vector((t.y, -t.x, 0)); ax = abs(n.x) > abs(n.y); k = swell(p.y / (d / 2) if ax else p.x / (w / 2), zn - (zt + zb) / 2); brass.append((p + n * (k + 0.0004), n + Vector((0, 0, -0.10))))
    P.append(hl.box("lining", (w - 0.03, d - 0.03, 0.004), (0, 0, zb + 0.001), ctx.mat("study_felt_black"), None, 0, 1)); _legs(P, ctx, [(x * 0.272, y * 0.192) for x in (-1, 1) for y in (-1, 1)], zb); P.append(nails("nails", brass, ctx.mat("study_nail"))); join_at(P, "stool_body", root)
    sf = folds([([(-0.300, -0.215), (-0.235, -0.160), (-0.175, -0.140)], 0.0026, 0.0062), ([(0.298, -0.205), (0.245, -0.140), (0.225, -0.080)], 0.0022, 0.0058), ([(0.300, 0.212), (0.225, 0.165), (0.150, 0.158)], 0.0027, 0.0064), ([(-0.296, 0.200), (-0.250, 0.150)], 0.0017, 0.0050), ([(-0.300, 0.040), (-0.240, 0.020), (-0.190, 0.030)], 0.0016, 0.0052), ([(-0.060, -0.030), (0.030, -0.044), (0.110, -0.020)], 0.0018, 0.0072)])
    def feet(q): up = np.clip(q[:, 2] / 0.035, 0, 1); q[:, 2] += up * (CALM * sf(q[:, 0], q[:, 1]) - 0.0060 * np.exp(-((q[:, 0] + 0.075) / 0.11) ** 2 - ((q[:, 1] - 0.02) / 0.10) ** 2) - 0.0040 * np.exp(-((q[:, 0] - 0.115) / 0.09) ** 2 - ((q[:, 1] + 0.01) / 0.09) ** 2)); return q        # where the heels lie
    c = box_cushion("seat", (w + 0.004, d + 0.004, 0.100), lea, root, (0, 0, zt + 0.049), crown=0.030, crown_low=0.001, bulge=0.0105, wrinkle=0.0020, sag=0.0, seed=29, step=0.0105, cord=0.0028, plan=0.026, soft=0.25, deform=feet); c.name = "seat_cushion"; lay_uv(c, 2, 1, 1, -0.215)
    ctx.col(root, (w, d, zt - zb + 0.10), (0, 0, (zt + zb + 0.10) / 2)); ctx.col_hull(c, root); [ctx.col(root, (0.05, 0.05, zb), (x * 0.272, y * 0.192, zb / 2)) for x in (-1, 1) for y in (-1, 1)]
    ctx.fx("seat", {"seat": True, "eye": 0.72, "name": "footstool"}, (0, 0, 0.42), root); ctx.hs(root, {"prop": True, "mass": 9, "mat": "fabric", "collider": "compound", "name": "footstool"}); return thin(root, 1.0, seat_cushion=0.12)

def build(ctx, seed=0, ottoman=False):
    root = ctx.root("footstool" if ottoman else "armchair"); return stool(ctx, root) if ottoman else chair(ctx, root)
