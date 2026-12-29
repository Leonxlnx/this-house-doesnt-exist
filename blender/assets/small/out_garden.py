"""Garden things that stand about on a Saturday. Everything rests on z 0; things in the soil have their soil at z 0.
kind: soil_bag (Fernhill, one cubic foot, cut open at the top end = -Y, 60 % left), soil_heap (what ran out of it: static, back edge at y 0, runs to -Y), pot_broken (clay pot with a piece out of its wall), shard (n 0..2 = the pieces of it), root_ball (the plant that was in it, dried),
pail (five gallon bucket of Tuttle Hardware full of pulled weeds), weed (one that fell beside it, n 0..1), secateurs, solar_light (lean = degrees), bath_foot and bath_basin (concrete bird bath: put the basin at BATH_H over the foot), feeder_pole, feeder (origin = its hanger, front -Y), candle (citronella, No Thanks),
chime (origin = its ring), chime_hook (wall hook, origin on the wall), tomato_cage (lean), can (small galvanized bin without lid), can_lid (its bent lid)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from out_kit import RAD, assembler, noise, np_mesh, turned
META = {"id": "out_garden", "size": [0.35, 0.50, 0.14], "room": "ext_yard"}
BATH_H = 0.5125                                              # basin over the soil when it sits on the foot
POT_R, POT_H = 0.090, 0.165

def _sheet(k, P, nu, nv, cell, uv, flip=False, **kw):
    """Height field given as points (nv + 1) x (nu + 1)."""
    F, UV = [], []
    for j in range(nv):
        for i in range(nu): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if flip else q; F.append([b * (nu + 1) + a for a, b in q]); UV += [uv(a / nu, b / nv, P[b * (nu + 1) + a]) for a, b in q]
    return k.keep(np_mesh("p", P, F, UV, None, angle=70), cell, **kw)

def soil_bag(k, **_):
    # flat bag 30 x 44 cm; lying and two thirds full it is 28 wide, 41 long, 9 cm high. v runs from the welded end (+Y) to the mouth (-Y)
    nu, nv = 22, 26; u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))); s = k.seed; prof = np.interp(v, [0, 0.05, 0.18, 0.40, 0.62, 0.80, 0.92, 1.0], [0.0, 0.020, 0.062, 0.090, 0.080, 0.056, 0.046, 0.043]); W = np.interp(v, [0, 0.1, 0.4, 0.75, 1.0], [0.298, 0.288, 0.268, 0.276, 0.286]); e = 2 * u - 1
    x = e * W / 2 + 0.006 * np.sin(5 * v + s); y = 0.205 - 0.41 * v; y = y - 0.014 * np.sin(3.1 * u + 0.4) * np.clip((v - 0.8) / 0.2, 0, 1) - 0.030 * np.clip((v - 0.86) / 0.14, 0, 1) * np.clip((e - 0.3) / 0.7, 0, 1)          # cut a little crooked, longer on the right
    dome = np.clip(1 - np.abs(e) ** 2.6, 0, 1) ** 0.75; Q = np.stack([x, y, 0 * x], 1); fold = 0.0040 * np.sin(38 * x + 24 * y + 9 * noise(Q, 6, s)) * dome * np.clip(prof / 0.05, 0, 1) + 0.010 * noise(Q, 9, s + 3) * dome * np.clip(prof / 0.06, 0, 1); z = 0.0035 + prof * dome + fold * 0.8 + 0.006 * np.sin(9 * u + s) * np.clip((v - 0.88) / 0.12, 0, 1) * dome
    top = np.stack([x, y, np.maximum(z, 0.0030)], 1); low = np.stack([x, y, np.full(len(x), 0.0010) + 0.0018 * np.abs(e) ** 8], 1); inner = top + np.stack([0 * x, 0 * x, -0.0012 * np.ones(len(x))], 1); floor = low + np.array([0, 0, 0.0010]); keep = v >= 0.80 - 1e-6; n = int(keep.sum()) // (nu + 1) - 1
    _sheet(k, top, nu, nv, "#soil_front", lambda a, b, p: (1 - a, b), True, mode="cover", dens=0); _sheet(k, low, nu, nv, "#soil_back", lambda a, b, p: (a, b), False, mode="cover", dens=0)          # the head of the print is at the mouth: seen from the mouth it stands upside down
    _sheet(k, inner[keep], nu, n, "cream", lambda a, b, p: (p[0], p[1]), False, dens=0); _sheet(k, floor[keep], nu, n, "cream", lambda a, b, p: (p[0], p[1]), True, dens=0)
    # both seams at the sides are pressed flat: they close the gap between the two sheets
    for i in (0, nu): idx = [j * (nu + 1) + i for j in range(nv + 1)]; E = np.concatenate([low[idx], top[idx]]); m = nv + 1; F = [[j, j + 1, m + j + 1, m + j] for j in range(nv)]; F = [f[::-1] for f in F] if i == 0 else F; k.keep(np_mesh("p", E, F, [(0.0, 0.0)] * (4 * nv), None), "cream", dens=0)
    # soil inside, seen through the mouth: fills it up to 5 mm under the film and ends 1 cm inside the edge
    mu, mv = 18, 9; a, b = (q.ravel() for q in np.meshgrid(np.linspace(0.05, 0.95, mu + 1), np.linspace(0.62, 0.985, mv + 1))); f = 2 * a - 1; h = np.interp(b, [0.62, 0.80, 0.92, 0.985], [0.066, 0.046, 0.030, 0.006]) * np.clip(1 - np.abs(f) ** 3, 0, 1) ** 0.7; sx = f * 0.129; sy = 0.205 - 0.41 * b; S = np.stack([sx, sy, 0 * sx], 1); S[:, 2] = 0.0032 + h * (0.90 + 0.10 * noise(S, 60, s + 5)) + 0.0010 * noise(S, 190, s); _sheet(k, S, mu, mv, "@liv_soil", lambda p, q, c: (c[0], c[1]), True, dens=0)
    k.col((0.262, 0.30, 0.070), (0, 0.030, 0.0355)); k.col((0.270, 0.09, 0.036), (0, -0.160, 0.0185)); k.done(7.4, "food_soft", "bag of potting soil", friction=0.8, restitution=0.0)          # 28 l weigh 12 kg when full

def soil_heap(k, w=0.34, d=0.24, h=0.045, **_):
    """Run out of the mouth and spread by a hand: highest at the bag, crumbs around."""
    nu, nv = 26, 18; u, v = (a.ravel() for a in np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(0, 1, nv + 1))); s = k.seed; edge = 1 - 0.16 * noise(np.stack([u * 1.3, v * 0.6, 0 * u], 1), 2.2, s); q = np.sqrt(u ** 2 + v ** 2) / edge; z = h * np.clip(1 - q, 0, 1) ** 0.85; P = np.stack([u * w / 2, -v * d, z], 1); P[:, 2] += (0.0045 * noise(P, 45, s + 1) + 0.0026 * noise(P, 130, s + 2)) * np.clip((1.02 - q) / 0.2, 0, 1); P[:, 2] = np.where(q > 1.0, -0.004, np.maximum(P[:, 2], 0.0004)); _sheet(k, P, nu, nv, "@liv_soil", lambda a, b, c: (c[0], c[1]), True, dens=0); r = k.r
    for _i in range(26): a = r.uniform(-0.2, math.pi + 0.2); f = r.uniform(0.95, 1.5); q = r.uniform(0.0025, 0.0085); k.lump("@liv_soil", (q * 2, q * 1.7, q * 1.3), (f * w / 2 * math.cos(a), -abs(f * d * math.sin(a)), q * 0.55), (0, 0, r.uniform(0, 360)), n=6)
    for _i in range(9): a = r.uniform(0, math.pi); f = r.uniform(0.3, 1.2); k.lump("white", (0.004, 0.0035, 0.003), (f * w / 2 * math.cos(a), -f * d * math.sin(a), h * max(1 - f, 0) ** 0.85 + 0.0015), n=6)          # perlite
    k.static()

def _wall(k, a0, a1, lo, hi, na, nz=6, closed=False):
    """Piece of the wall of the pot between the angles a0 and a1 (radians) and the heights lo(a), hi(a): outside, inside and the broken edges."""
    t = 0.0085; rad = lambda z: 0.0600 + (POT_R - 0.0065 - 0.0600) * z / POT_H + np.where(z > POT_H - 0.034, 0.0065, 0.0); A = a0 + (a1 - a0) * np.arange(na + (0 if closed else 1)) / na; n = len(A); f = np.linspace(0, 1, nz + 1); O_, I_ = [], []
    for j in f:
        z = lo(A) + (hi(A) - lo(A)) * j; z = np.where((np.abs(z - (POT_H - 0.034)) < 0.012) & (hi(A) > POT_H - 0.001) & (abs(j - round((nz - 1.5) / nz, 3)) < 0.01), POT_H - 0.034, z); r = rad(z); O_.append(np.stack([r * np.cos(A), r * np.sin(A), z], 1)); q = np.minimum(r, 0.0600 + (POT_R - 0.0065 - 0.0600) * z / POT_H + 0.004) - t; I_.append(np.stack([q * np.cos(A), q * np.sin(A), z], 1))
    P = np.concatenate(O_ + I_); b = n * (nz + 1); F, UV = [], []; m = n if closed else n - 1; uv = lambda v: ((math.atan2(P[v][1], P[v][0]) / (2 * math.pi)) % 1.0, float(P[v][2]) / POT_H)
    G, UG = [], []
    for j in range(nz):
        for i in range(m):
            i1 = (i + 1) % n; q = [j * n + i, j * n + i1, (j + 1) * n + i1, (j + 1) * n + i]; w = [uv(v) for v in q]; w = [(x + (1 if x < 0.5 and max(c[0] for c in w) > 0.75 else 0), y) for x, y in w]; F.append(q); UV += [(min(x, 1.0), y) for x, y in w]; G.append([v + b for v in q[::-1]]); UG += [(P[v][2], 0.1 * (i + (v % n != i))) for v in q[::-1]]
    k.keep(np_mesh("p", P[:b], F, UV, None, angle=60), "#clay_old", "cover", dens=1.9)
    for j, up in ((0, False), (nz, True)):          # upper and lower edge, then both sides
        for i in range(m): i1 = (i + 1) % n; q = [j * n + i, j * n + i1, b + j * n + i1, b + j * n + i]; q = q if up else q[::-1]; G.append(q); UG += [(0.006 * c, 0.0085 * (c in (2, 3))) for c in range(4)]
    if not closed:
        for i, s in ((0, 1), (n - 1, -1)):
            for j in range(nz): q = [j * n + i, (j + 1) * n + i, b + (j + 1) * n + i, b + j * n + i]; q = q if s > 0 else q[::-1]; G.append(q); UG += [(0.01 * c, 0.0085 * (c in (2, 3))) for c in range(4)]
    k.keep(np_mesh("p", P, G, UG, None, angle=40), "terracotta_plain", dens=0.0); return rad

CRACK = (0.62, 2.55)                                          # the missing piece, radians
def _low(a, s):
    """Height of the broken edge: down to 45 mm in the middle of the hole, jagged."""
    x = (np.asarray(a) - CRACK[0]) / (CRACK[1] - CRACK[0]); return np.where((x > 0) & (x < 1), POT_H - (POT_H - 0.045) * np.clip(np.sin(np.clip(x, 0, 1) * math.pi) * 1.25, 0, 1) ** 0.6 + 0.007 * np.sin(17 * x + s) * np.sin(np.clip(x, 0, 1) * math.pi) + 0.004 * np.sin(41 * x), POT_H)

def pot_broken(k, **_):
    _wall(k, 0.0, 2 * math.pi, lambda a: 0 * a, lambda a: _low(a, 1.0), 64, 7, True); k.lathe("terracotta_plain", [(0.0100, 0.0), (0.0590, 0.0), (0.0520, 0.0105), (0.0100, 0.0100), (0.0100, 0.0)], n=36, dens=1.9); w = 2 * 0.072 * math.tan(math.pi / 10)
    k.col((0.100, 0.100, 0.0100), (0, 0, 0.0050))
    for i in range(10): a = 2 * math.pi * i / 10; h = float(_low(np.array([a % (2 * math.pi)]), 1.0)[0]); q = 0.0675 + (0.018 if h > 0.1 else 0.006) * 0.5; k.col((0.0095, w * (1.08 if h > 0.1 else 0.92), h), (q * math.cos(a), q * math.sin(a), h / 2), (0, 0, math.degrees(a)))
    k.done(0.58, "ceramic", "broken flower pot", breakable=True)

def shard(k, n=0, **_):
    a, b, lo, hi, m = ((0.95, 1.75, 0.062, 0.165, 0.115), (1.80, 2.30, 0.060, 0.131, 0.062), (0.72, 1.00, 0.092, 0.165, 0.045))[int(n) % 3]; c = (a + b) / 2; J = lambda x, q: 0.006 * np.sin(23 * x + q) + 0.003 * np.sin(51 * x)
    _wall(k, a, b, lambda x: lo + J(x, 1.0) + 0.30 * np.abs(x - c) ** 1.4 * 0.05, (lambda x: hi + 0 * x) if hi > 0.16 else (lambda x: hi + J(x, 2.0) - 0.05 * np.abs(x - c)), 12, 6)
    k.pose(turned(0, 0, -math.degrees(c))); k.pose(Matrix.Translation((-0.080, 0, -(lo + hi) / 2))); k.pose(turned(0, 82, 0)); k.centre(); k.done(m, "ceramic", "piece of a flower pot", rest="lie", collider="hull", breakable=True)          # hollow side up or down, as it comes to rest

def root_ball(k, **_):
    k.lathe("@liv_soil", [(0, 0), (0.045, 0.0), (0.0525, 0.006), (0.0660, 0.085), (0.0690, 0.108), (0.060, 0.115), (0, 0.117)], n=26); k.bend(lambda q: q * (1 + 0.060 * noise(q, 28, k.seed)[:, None] + 0.024 * noise(q, 85, 2)[:, None]), 1, 80); k.cards("^weed_a", [(0.004, 0.0, 0.036, 0.215, 20, 14), (-0.006, 0.004, 0.036, 0.200, 105, -20)]); k.pose(turned(74, 0, 30)); k.centre(); k.done(0.52, "food_soft", "root ball", rest="lie", collider="hull", friction=0.9, restitution=0.0)

def pail(k, **_):
    # five gallon pail: 30.2 cm at the rim, 26.5 at the foot, 36.8 high
    H = 0.368; k.lathe("aged_white", [(0, 0.0045), (0.1265, 0.0045), (0.1300, 0.0), (0.1325, 0.0020), (0.1395, 0.2900), (0.1465, 0.2920), (0.1465, 0.2955), (0.1400, 0.2960), (0.1408, 0.3200), (0.1475, 0.3220), (0.1475, 0.3255), (0.1412, 0.3265), (0.1425, 0.3560), (0.1505, 0.3580), (0.1510, H), (0.1470, H + 0.0005), (0.1395, 0.3580), (0.1365, 0.2900), (0.1295, 0.0080), (0, 0.0080)], n=44, dens=0.95)
    slope = (0.1395 - 0.1325) / 0.288; k.wrap("#pail", 0.1356, 0.150, (0, 0, 0.085), -74, 74, 30, 2, fn=lambda P: np.stack([P[:, 0] * (0.1332 + slope * (P[:, 2] + 0.085)) / 0.1356, P[:, 1] * (0.1332 + slope * (P[:, 2] + 0.085)) / 0.1356, P[:, 2]], 1))          # drawn round the cone, 0.7 mm outside of it
    for s in (-1, 1): k.box("aged_white", (0.010, 0.034, 0.026), (s * 0.1475, 0, 0.309), bev=0.002)
    b = 0.1535; k.tube("zinc_screw", [(b, 0, 0.309)] + [(b * math.cos(a), -b * 1.02 * math.sin(a), 0.309 - 0.030 * math.sin(a)) for a in (math.pi * i / 14 for i in range(1, 14))] + [(-b, 0, 0.309)], 0.0023, 6); k.cyl("#dull_black", 0.0095, 0.090, (0, -b * 1.02, 0.279), axis="x", n=12, origin="center", bev=0.002)          # handle hangs down in front
    r = k.r; n, m = 22, 5; V = [(0, 0, 0)] + [(0.132 * i / m * math.cos(2 * math.pi * j / n), 0.132 * i / m * math.sin(2 * math.pi * j / n), 0) for i in range(1, m + 1) for j in range(n)]; V = np.array(V); d = np.hypot(V[:, 0], V[:, 1]) / 0.132; V[:, 2] = 0.272 + 0.030 * (1 - d ** 2) + 0.012 * noise(V, 26, 3); F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
    k.keep(np_mesh("p", V, F, [(V[i][0], V[i][1]) for f in F for i in f], None, angle=80), "@liv_soil", dens=0.0)          # earth from the roots between the weeds
    for i in range(3): k.lay("^crab" if i < 2 else "^spurge", (r.uniform(-0.04, 0.04), r.uniform(-0.04, 0.04), 0.315 + 0.006 * i), r.uniform(0, 360), w=0.20, nx=4, ny=4, up=lambda x, y: 0.014 - 1.6 * (x * x + y * y))
    k.cards("^weed_a", [(0.05 * math.cos(a), 0.05 * math.sin(a), 0.262, r.uniform(0.20, 0.26), math.degrees(a) + 90 + r.uniform(-25, 25), r.uniform(8, 38)) for a in (r.uniform(0, 6.28) for _i in range(8))]); k.cards("^weed_b", [(0.06 * math.cos(a), 0.06 * math.sin(a), 0.268, r.uniform(0.18, 0.24), math.degrees(a) - 90 + r.uniform(-25, 25), r.uniform(-52, -20)) for a in (r.uniform(0, 6.28) for _i in range(8))])
    k.cards("^dandelion", [(0.11 * math.cos(a), 0.11 * math.sin(a), 0.300, 0.13, math.degrees(a) - 90 + r.uniform(-15, 15), r.uniform(-74, -48)) for a in (0.4, 1.1, 2.6, 4.4, 5.3)]); k.cup(0.1455, H, 0.008, 10, 0, 0.008); k.col((0.19, 0.19, 0.285), (0, 0, 0.1475)); k.done(2.3, "plastic", "bucket of weeds", heavy=True, com=(0, 0, 0.13))

def weed(k, n=0, **_):
    """Pulled out, thrown at the bucket, missed. Two crossed leaves of it, flat on the ground."""
    c = "^weed_a" if n == 0 else "^weed_b"; k.lay(c, (0, 0, 0.004), 0, nx=3, ny=8, up=lambda x, y: 0.010 * np.clip((y - 0.02) / 0.09, 0, 1) ** 2 + 0.006 * np.sin(x * 40)); k.lay(c, (0.006, -0.004, 0.009), 14, k=0.86, nx=3, ny=8, up=lambda x, y: 0.020 * np.clip((y - 0.01) / 0.09, 0, 1) ** 2); k.lump("@liv_soil", (0.026, 0.020, 0.013), (0, -0.038, 0.0065), n=8); k.done(0.03, "fabric", "pulled weed", collider="box")

def secateurs(k, **_):
    # bypass pruner 21 cm, open 12 degrees, spring between the handles; built flat, pivot at the origin, blade to +Y
    def half(s, i0): k.turn(turned(0, 0, s * 7.0), i0)
    i0 = len(k.parts); k.extrude("steel", [(-0.0085, -0.012), (0.0075, -0.012), (0.0120, 0.004), (0.0125, 0.024), (0.0060, 0.047), (-0.0015, 0.058), (-0.0035, 0.050), (-0.0065, 0.026), (-0.0090, 0.006)], 0.0030, (0, 0, 0.0095), bev=0.0006, segs=1); k.sweep("red", hl.catmull([(-0.0010, -0.008, 0.0105), (0.0065, -0.034, 0.0105), (0.0145, -0.070, 0.0105), (0.0150, -0.108, 0.0105), (0.0085, -0.146, 0.0105)], 5), hl.circle(0.0072, 10, 0.0090), scale=[0.62 + 0.38 * min(1, i / 6) for i in range(21)]); half(1, i0)
    i0 = len(k.parts); k.extrude("steel_dark", [(0.0085, -0.012), (-0.0075, -0.012), (-0.0125, 0.006), (-0.0130, 0.024), (-0.0060, 0.041), (0.0010, 0.050), (0.0030, 0.043), (-0.0010, 0.024), (0.0060, 0.006)][::-1], 0.0042, (0, 0, 0.0052), bev=0.0006, segs=1); k.sweep("red", hl.catmull([(0.0010, -0.008, 0.0095), (-0.0065, -0.034, 0.0095), (-0.0150, -0.070, 0.0095), (-0.0165, -0.108, 0.0095), (-0.0105, -0.142, 0.0095)], 5), hl.circle(0.0072, 10, 0.0090), scale=[0.62 + 0.38 * min(1, i / 6) for i in range(21)]); half(-1, i0)
    k.cyl("zinc_screw", 0.0070, 0.0125, (0, 0, 0.0035), n=6, bev=0.0006); k.cyl("steel", 0.0040, 0.0030, (0, 0, 0.0140), n=12); k.tube("steel", [(0.0045 * math.cos(a), -0.040 + 0.0045 * math.sin(a) * 0.9 + 0.0006 * i, 0.0100 + 0.0010 * math.sin(a * 0.5)) for i, a in enumerate(0.55 * i for i in range(34))], 0.0008, 5); k.box("black", (0.016, 0.0050, 0.0060), (0.0010, -0.0245, 0.0135), (0, 0, 20), bev=0.0015); k.centre(); k.done(0.24, "metal", "secateurs", collider="box")

def solar_light(k, lean=(0, 0), **_):
    # 38 cm over the soil, stake 9 cm below it
    st = "steel_brushed"; k.cyl("black", 0.0020, 0.090, (0, 0, -0.092), n=8, r2=0.0085, bev=0.0003); k.cyl("black", 0.0125, 0.014, (0, 0, -0.004), n=16); k.cyl(st, 0.0080, 0.245, (0, 0, 0.008), n=16); k.cyl("black", 0.0230, 0.010, (0, 0, 0.250), n=24, bev=0.002)
    k.lathe("@dt_clear", [(0.0250, 0.259), (0.0330, 0.262), (0.0345, 0.268), (0.0345, 0.330), (0.0335, 0.330), (0.0335, 0.269), (0.0250, 0.2605)], n=28, dens=0.4)
    for i in range(14): a = 2 * math.pi * i / 14; k.box("@dt_clear", (0.0012, 0.0030, 0.056), (0.0352 * math.cos(a), 0.0352 * math.sin(a), 0.300), (0, 0, math.degrees(a)), bev=0) if i % 2 == 0 else None
    k.lathe(st, [(0, 0.3295), (0.0560, 0.3295), (0.0590, 0.3310), (0.0595, 0.3340), (0.0560, 0.3375), (0.0420, 0.3470), (0.0400, 0.3480), (0, 0.3480)], n=36); k.stick("#solar", (0, 0, 0.3485), (-90, 0, 12), w=0.050)
    led = hl.cyl("solar_led", 0.0040, 0.007, (0, 0, 0.3225), k.ctx.mat("out_solar_led"), None, 0.001, 12)
    k.sunk(0.13, "metal_thin", "solar light", 0.045, lean, [((0.030, 0.030, 0.250), (0, 0, 0.133)), ((0.112, 0.112, 0.090), (0, 0, 0.303))]); led.data.transform(turned(lean[0], lean[1]) @ hl.world(led)); led.matrix_basis = Matrix.Identity(4); led.parent = k.root; led.matrix_parent_inverse = Matrix.Identity(4); led["group"] = "ext_solar"

def bath_foot(k, **_):
    # cast concrete, 52 cm, eight soft flutes on the shaft
    k.lathe("@out_cast", [(0, 0.0), (0.150, 0.0), (0.1540, 0.004), (0.1540, 0.030), (0.1490, 0.037), (0.1320, 0.041), (0.1270, 0.052), (0.1060, 0.070), (0.0880, 0.100), (0.0760, 0.160), (0.0700, 0.240), (0.0690, 0.320), (0.0720, 0.390), (0.0800, 0.436), (0.0960, 0.466), (0.1080, 0.478), (0.1100, 0.486), (0.1100, 0.506), (0.1060, 0.512), (0.0600, 0.512), (0.0580, 0.5200), (0, 0.5200)], n=64)
    def flute(P): a = np.arctan2(P[:, 1], P[:, 0]); w = np.clip((P[:, 2] - 0.085) / 0.05, 0, 1) * np.clip((0.440 - P[:, 2]) / 0.05, 0, 1); f = (1 - 0.070 * w * np.abs(np.cos(4 * a)) ** 3) * (1 + 0.004 * noise(P, 18, 4)); return P * np.stack([f, f, np.ones(len(P))], 1)
    k.bend(flute, 1, 40); k.col((0.300, 0.300, 0.042), (0, 0, 0.021)); k.col((0.140, 0.140, 0.44), (0, 0, 0.262)); k.wheel_col((0, 0, 0.495), 0.108, 0.034, "z"); k.done(17.5, "stone", "bird bath foot", heavy=True)

def bath_basin(k, water=0.030, **_):
    # 47 cm across, 5.5 cm deep, a socket below sits over the pin of the foot. A lump of rain water, algae, a feather
    k.lathe("@out_cast", [(0.0620, 0.0), (0.1040, 0.0), (0.1120, 0.0040), (0.1700, 0.0200), (0.2150, 0.0480), (0.2320, 0.0720), (0.2360, 0.0790), (0.2350, 0.0880), (0.2290, 0.0920), (0.2200, 0.0900), (0.2140, 0.0820), (0.2000, 0.0600), (0.1600, 0.0420), (0.0900, 0.0330), (0, 0.0310), (0, 0.0120), (0.0610, 0.0120), (0.0620, 0.0)], n=72); k.bend(lambda P: P * (1 + 0.0035 * noise(P, 22, 6))[:, None], 1, 40)
    prof = lambda r: np.interp(r, [0, 0.090, 0.160, 0.200, 0.214, 0.220], [0.0310, 0.0330, 0.0420, 0.0600, 0.0820, 0.0900]); k.disc("%algae", 0.212, (0, 0, 0.0012), up=lambda r, a: prof(r), n=48, rings=9, span=0.424); zw = 0.031 + water; rw = float(np.interp(zw, [0.031, 0.033, 0.042, 0.060, 0.082], [0.02, 0.090, 0.160, 0.200, 0.214]))
    k.lathe("@out_water", [(rw - 0.0008, zw), (0, zw)], n=48, dens=0.0); k.lay("^feather", (0.085, -0.060, zw + 0.0006), 34, nx=5, ny=1, up=lambda x, y: 0.010 * np.clip(np.abs(x) / 0.06, 0, 1) ** 2); k.lay("^maple_key", (-0.110, 0.055, zw + 0.0007), 200)
    for i in range(12): a = 2 * math.pi * (i + 0.5) / 12; k.col((0.024, 0.126, 0.052), (0.2130 * math.cos(a), 0.2130 * math.sin(a), 0.066), (0, 0, math.degrees(a)))
    k.wheel_col((0, 0, 0.0150), 0.108, 0.030, "z"); k.wheel_col((0, 0, 0.0340), 0.165, 0.020, "z"); k.done(13.0, "stone", "bird bath", heavy=True, com=(0, 0, 0.040))

def feeder_pole(k, h=1.98, **_):
    """Shepherd's hook of round steel 11 mm, black, with a step at the soil. The feeder hangs at (0.262, 0, h - 0.113), turned by 90 degrees: its ring goes round the wire of the hook."""
    e = "black_enamel"; k.tube(e, [(0, 0, -0.10), (0, 0, h * 0.4), (0.003, 0, h * 0.82), (0.0, 0, h - 0.14), (0.030, 0, h - 0.045), (0.105, 0, h), (0.190, 0, h - 0.020), (0.236, 0, h - 0.080), (0.262, 0, h - 0.1185), (0.290, 0, h - 0.095), (0.294, 0, h - 0.068)], 0.0055, 10, smooth=7); k.tube(e, [(-0.095, 0, -0.085), (-0.095, 0, 0.012), (0, 0, 0.016), (0.0, 0.0, 0.016)], 0.0055, 8, fillet=0.02); k.col((0.020, 0.020, h), (0, 0, h / 2)); k.static("feeder pole")

def feeder(k, seed_level=0.45, **_):
    # hopper of weathered cedar, 25 wide, 20 deep, 24 high under the roof ridge; hangs on a wire, origin = the wire on the hook
    g = "#grey_wood"; z0 = -0.420; k.board(0.260, 0.205, 0.016, (0, 0, z0 + 0.008), "x", g)
    for s in (-1, 1): k.board(0.260, 0.026, 0.012, (0, s * 0.0965, z0 + 0.029), "x", g, face="edge"); k.board(0.181, 0.026, 0.012, (s * 0.1240, 0, z0 + 0.029), "y", g, face="edge")          # rim of the tray
    for s in (-1, 1): k.extrude(g, [(-0.055, 0.0), (0.055, 0.0), (0.080, 0.130), (0.0, 0.184), (-0.080, 0.130)], 0.014, (s * 0.098 - 0.007, 0, z0 + 0.016), plane="yz", bev=0.0012, mode="fit", turn=True)          # gables
    for s in (-1, 1): k.box("@dt_clear", (0.181, 0.0022, 0.126), (0, s * 0.0680, z0 + 0.0950), (-s * 11.2, 0, 0), bev=0)          # panes lean outwards, 12 mm slot below
    lv = 0.020 + 0.120 * seed_level; k.loft("#seedmix", [[(x, y, z0 + 0.0165 + z) for x, y in ((-0.090, -d), (0.090, -d), (0.090, d), (-0.090, d))] for z, d in ((0.0, 0.084), (0.007, 0.072), (0.012, 0.052), (lv, 0.052 + 0.18 * lv))], mode="fold", dens=0.5)
    for s, dy in ((-1, 0.0), (1, 0.003)): k.board(0.300, 0.150, 0.013, (0, s * 0.0600, z0 + 0.1735 + dy), "x", g, (-s * 34.0, 0, 0))          # roof, one board a little lifted
    k.board(0.300, 0.030, 0.010, (0, 0, z0 + 0.2205), "x", g); [k.tube("steel", [(s * 0.105, 0, z0 + 0.150), (s * 0.110, 0, z0 + 0.235), (s * 0.030, 0, -0.060), (0, 0, -0.0010)], 0.0011, 6, fillet=0.01) for s in (-1, 1)]; k.tube("steel", [(0, 0.0, 0.0012), (0.0075, 0, -0.008), (0, 0, -0.018), (-0.0075, 0, -0.008)], 0.0012, 6, smooth=3, closed=True)
    k.col((0.262, 0.206, 0.042), (0, 0, z0 + 0.021)); k.col((0.300, 0.236, 0.110), (0, 0, z0 + 0.165)); k.done(1.55, "wood", "bird feeder", rest=None, hang=[0, 0, 0])

def candle(k, **_):
    # tin pail 10.5 cm wide, 8.6 high, 4 cm of wax left, burnt last week
    R, r0, H = 0.0525, 0.0470, 0.086; k.lathe("zinc", [(0, 0.0022), (r0 - 0.003, 0.0022), (r0 - 0.001, 0.0), (r0 + 0.0008, 0.0020), (R, H - 0.004), (R + 0.0022, H - 0.0020), (R + 0.0010, H), (R - 0.0012, H - 0.0016), (R - 0.0016, H - 0.006), (r0 - 0.0002, 0.0032), (0, 0.0032)], n=44)
    q = (R - r0 - 0.0008) / (H - 0.006); k.wrap("#candle", 0.0500, 0.064, (0, 0, 0.010), -180, 180, 44, 1, fn=lambda P: np.stack([P[:, 0] * (r0 + 0.0013 + q * (P[:, 2] + 0.008)) / 0.0500, P[:, 1] * (r0 + 0.0013 + q * (P[:, 2] + 0.008)) / 0.0500, P[:, 2]], 1)); ri = r0 - 0.0012 + 0.043 * q
    k.lathe("@liv_wax", [(ri + 0.0006, 0.0450), (ri - 0.004, 0.0415), (ri * 0.62, 0.0395), (ri * 0.30, 0.0378), (0.004, 0.0372), (0, 0.0372)], n=36); k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0012 * noise(P, 60, 2)], 1), 1, 70); k.tube("@liv_wick", [(0, 0, 0.0360), (0.0006, 0, 0.0425), (0.0032, 0.001, 0.0475)], 0.0011, 6); k.sphere("#dull_black", 0.0016, (0.0034, 0.001, 0.0482), n=8); k.lathe("steel", [(0.0085, 0.0374), (0.0088, 0.0382), (0, 0.0383)], (0.0, 0, 0), n=14)
    for s in (-1, 1): k.box("zinc", (0.004, 0.012, 0.010), (s * (R + 0.0010), 0, H - 0.0130), bev=0.001)
    k.tube("steel", [((R + 0.0030) * math.cos(a), (R + 0.0040) * math.sin(a), H - 0.0130 - 0.006 * math.sin(a)) for a in (math.pi * i / 12 for i in range(13))], 0.0011, 6)          # wire handle, down at the back
    k.fx("flame", {"fx": "flame"}, (0.0034, 0.001, 0.0490)); k.cup(R, H, 0.0022, 10, 0, 0.0400); k.done(0.31, "metal_thin", "citronella candle", heavy=True, com=(0, 0, 0.026), behavior=["use_blow", "candle"])

def chime(k, **_):
    # five tubes of aluminium 19 mm round a beech ring, the longest 41 cm; clapper and sail in the middle; the ring at the origin
    w = "#beech_dry"; k.tube("steel", [(0.011 * math.cos(a), 0, -0.011 + 0.011 * math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))], 0.0013, 6, closed=True); zt = -0.150; k.cyl(w, 0.052, 0.014, (0, 0, zt - 0.014), n=32, bev=0.003)
    for i in range(3): a = 2 * math.pi * i / 3 + 0.3; k.tube("black", [(0, 0, -0.0215), (0.036 * math.cos(a), 0.036 * math.sin(a), zt + 0.002)], 0.0007, 5)
    for i, L in enumerate((0.410, 0.352, 0.386, 0.300, 0.326)):
        a = 2 * math.pi * i / 5 + 0.5; x, y = 0.039 * math.cos(a), 0.039 * math.sin(a); z = zt - 0.034; k.lathe("steel_brushed", [(0.0081, z), (0.0095, z), (0.0095, z - L), (0.0081, z - L), (0.0081, z)], (x, y, 0), n=16, dens=2.7); k.tube("black", [(x - 0.0088 * math.sin(a), y + 0.0088 * math.cos(a), z - 0.024), (x, y, zt - 0.013), (x + 0.0088 * math.sin(a), y - 0.0088 * math.cos(a), z - 0.024)], 0.0006, 5)
    k.tube("black", [(0, 0, zt - 0.013), (0.001, 0, -0.355), (0, 0, -0.640)], 0.0007, 5); k.cyl(w, 0.0215, 0.012, (0, 0, -0.361), n=24, bev=0.003); k.extrude(w, hl.rounded_rect(0.052, 0.086, 0.012, 4), 0.005, (0, 0.0025, -0.682), (0, 0, 24), plane="xz", bev=0.001)
    k.col((0.100, 0.100, 0.016), (0, 0, zt - 0.007)); k.col((0.090, 0.090, 0.36), (0, 0, zt - 0.214)); k.col((0.050, 0.030, 0.086), (0, 0, -0.682)); k.done(0.74, "metal", "wind chime", rest=None, hang=[0, 0, 0])

def chime_hook(k, reach=0.24, **_):
    """Forged hook on the wall: plate at y 0, arm to -Y, the ring of the chime hangs at (0, -reach, 0.0028)."""
    e = "black_enamel"; k.box(e, (0.034, 0.006, 0.170), (0, -0.003, 0.030), bev=0.0015); [k.sphere("steel_dark", 0.0055, (0, -0.0058, z), n=10, scale=(1, 0.5, 1)) for z in (-0.036, 0.096)]; k.tube(e, [(0, -0.004, 0.070), (0, -reach * 0.45, 0.082), (0, -reach * 0.84, 0.050), (0, -reach * 0.98, 0.006), (0, -reach - 0.002, -0.0030), (0, -reach - 0.020, 0.008), (0, -reach - 0.026, 0.024)], 0.0045, 8, smooth=5); k.tube(e, [(0, -0.004, -0.020), (0, -reach * 0.35, 0.020), (0, -reach * 0.62, 0.066)], 0.0040, 8, smooth=5); k.static()

def tomato_cage(k, lean=(0, 0), **_):
    # three rings of galvanized wire on four legs, 84 cm over the soil; the legs run together below
    z = lambda t: -0.10 + 0.94 * t; r = lambda t: 0.055 + 0.105 * t; s = "zinc_screw"
    for q in (0.36, 0.66, 0.985): k.tube(s, [(r(q) * math.cos(a) * 1.02, r(q) * math.sin(a) * 0.98, z(q) + 0.004 * math.sin(2 * a + q)) for a in (2 * math.pi * i / 26 for i in range(26))], 0.0018, 5, closed=True)
    for i in range(4): a = math.pi / 2 * i + 0.3; k.tube(s, [((r(t) + 0.0030) * math.cos(a), (r(t) + 0.0030) * math.sin(a), z(t)) for t in (0, 0.4, 0.8, 1.0)], 0.0021, 5)
    k.sunk(0.42, "metal_thin", "tomato cage", 0.09, lean, [((0.22, 0.22, 0.74), (0, 0, 0.45))])

def can(k, **_):
    # galvanized can 34 cm wide, 40 high, for ash and bird seed; ribs, two handles
    R, r0, H = 0.170, 0.150, 0.400; rr = lambda z: r0 + (R - r0) * z / H; prof = [(0, 0.012), (r0 - 0.010, 0.012), (r0 - 0.002, 0.0), (r0 + 0.002, 0.003)]
    for z in (0.09, 0.20, 0.31): prof += [(rr(z - 0.012), z - 0.012), (rr(z) + 0.0045, z - 0.004), (rr(z) + 0.0045, z + 0.004), (rr(z + 0.012), z + 0.012)]
    k.lathe("zinc", prof + [(R, H - 0.006), (R + 0.0045, H - 0.003), (R + 0.0020, H + 0.001), (R - 0.0010, H - 0.004), (r0 + 0.0005, 0.0145), (0, 0.0135)], n=48, scale=0.5); k.bend(lambda P: P * np.stack([1 + 0.010 * noise(P, 7, 3), 1 + 0.010 * noise(P, 7, 9), np.ones(len(P))], 1) - np.stack([0.012 * np.exp(-((np.arctan2(P[:, 1], P[:, 0]) + 1.9) / 0.35) ** 2 - ((P[:, 2] - 0.26) / 0.07) ** 2) * np.cos(np.arctan2(P[:, 1], P[:, 0])), 0.012 * np.exp(-((np.arctan2(P[:, 1], P[:, 0]) + 1.9) / 0.35) ** 2 - ((P[:, 2] - 0.26) / 0.07) ** 2) * np.sin(np.arctan2(P[:, 1], P[:, 0])), 0 * P[:, 0]], 1), 1, 45)          # a dent in front
    for s in (-1, 1): x = s * (rr(0.335) + 0.006); k.box("zinc", (0.007, 0.060, 0.022), (x - s * 0.001, 0, 0.335), bev=0.001); k.tube("steel", [(x + s * 0.002, -0.044, 0.334), (x + s * 0.006, -0.046, 0.290), (x + s * 0.008, 0, 0.276), (x + s * 0.006, 0.046, 0.290), (x + s * 0.002, 0.044, 0.334)], 0.0032, 7, smooth=3)
    k.cup(R - 0.003, H, 0.006, 10, 0, 0.012); k.done(2.6, "metal_thin", "galvanized can", heavy=True)

def can_lid(k, **_):
    # the lid is bent over one edge since somebody stood on it: a fold across, the rim opened there
    R = 0.176
    def bent(P): t = (P[:, 0] * 0.92 + P[:, 1] * 0.39) - 0.070; up = np.clip(t, 0, 1); d = np.array([0.92, 0.39, 0]); a = 0.62; return P - d * (up * (1 - math.cos(a)))[:, None] + np.stack([0 * t, 0 * t, up * math.sin(a) - 0.004 * np.exp(-(t / 0.012) ** 2)], 1) + np.stack([0 * t, 0 * t, 0.0030 * noise(P, 9, 5)], 1)
    k.lathe("zinc", [(0, 0.034), (0.030, 0.0335), (0.060, 0.032), (0.090, 0.0285), (0.120, 0.024), (0.140, 0.0185), (0.155, 0.013), (0.166, 0.011), (R, 0.0095), (R + 0.0020, -0.012), (R + 0.0032, -0.0135), (R + 0.0014, -0.0140), (R - 0.0006, 0.0080), (0.166, 0.0098), (0.155, 0.0118), (0.120, 0.0228), (0.060, 0.0308), (0, 0.0328)], n=52, scale=0.5); k.tube("steel", [(-0.046, 0, 0.0325), (-0.044, 0, 0.0520), (-0.020, 0, 0.0610), (0.020, 0, 0.0610), (0.044, 0, 0.0520), (0.046, 0, 0.0325)], 0.0033, 8, fillet=0.010); k.bend(bent, 2, 45)
    k.pose(turned(0, 6, 40)); k.centre(); k.done(0.62, "metal_thin", "bent can lid", rest="lie", collider="hull")

build = assembler({"soil_bag": soil_bag, "soil_heap": soil_heap, "pot_broken": pot_broken, "shard": shard, "root_ball": root_ball, "pail": pail, "weed": weed, "secateurs": secateurs, "solar_light": solar_light, "bath_foot": bath_foot, "bath_basin": bath_basin, "feeder_pole": feeder_pole, "feeder": feeder, "candle": candle, "chime": chime, "chime_hook": chime_hook, "tomato_cage": tomato_cage, "can": can, "can_lid": can_lid})
