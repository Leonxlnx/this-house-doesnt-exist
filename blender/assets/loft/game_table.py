"""Games corner. kind table: round pedestal table, 1.10 m across, 0.750 high: walnut with an inlaid leather field, brass bead, four brass drink rings sunk into the rim, turned column on a cross foot. PLAY = height of the field, TOP = height of the wooden rim.
kind chair: low backed club chair for four hours at cards: round shell in cognac leather, piped seat, brass nails along the lower edge, four tapered walnut legs with brass shoes; seat 0.465 high, faces -Y. Prop (9 kg), one sits on it."""
import math
import numpy as np
import hl
from loft_common import *
META = {"id": "game_table", "size": [1.10, 1.10, 0.75], "room": "f3_loft"}
R, TOP, PLAY, FIELD = 0.550, 0.7500, 0.7485, 0.392

def table(ctx, root):
    m = ctx.mat; wood, hide, brass, felt = m("walnut"), m("loft_leather_dark"), m("metal_brass_aged"), m("liv_felt"); P = []; n = 72
    # rim: twelve segments with their grain along the edge, so every joint shows; the field lies 1.5 mm lower
    prof = [(FIELD, TOP - 0.0300), (FIELD, TOP - 0.0006), (FIELD + 0.0010, TOP), (R - 0.0100, TOP), (R - 0.0030, TOP - 0.0030), (R, TOP - 0.0100), (R - 0.0010, TOP - 0.0180), (R - 0.0070, TOP - 0.0240), (R - 0.0160, TOP - 0.0270), (R - 0.0200, TOP - 0.0360), (FIELD, TOP - 0.0360)]; k = len(prof); V, F, U = [], [], []
    for i in range(n):
        a = 2 * math.pi * i / n; V += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    acc = [0.0]
    for p, q in zip(prof, prof[1:]): acc.append(acc[-1] + math.dist(p, q))
    for i in range(n):
        j = (i + 1) % n; g = i // 6; u0 = 0.21 * (g * 5 % 12); a0, a1 = (i % 6) * 2 * math.pi / n, (i % 6 + 1) * 2 * math.pi / n
        for q in range(k - 1): F.append((i * k + q, j * k + q, j * k + q + 1, i * k + q + 1)); r = (prof[q][0] + prof[q + 1][0]) / 2; U += [(acc[q] + u0, a0 * r + g * 0.37), (acc[q] + u0, a1 * r + g * 0.37), (acc[q + 1] + u0, a1 * r + g * 0.37), (acc[q + 1] + u0, a0 * r + g * 0.37)]
    o = np_mesh("rim", V, F, U, wood, None, angle=40)
    if o.data.polygons[1].normal.z < 0: o.data.flip_normals(); hl.split_normals(o.data)
    P.append(o); P.append(hl.lathe("field", [(0, PLAY), (FIELD + 0.0006, PLAY)], mat=hide, n=48)); P.append(hl.lathe("tool", [(FIELD - 0.0200, PLAY + 0.0002), (FIELD - 0.0185, PLAY + 0.0005), (FIELD - 0.0170, PLAY + 0.0002)], mat=brass, n=48)); P.append(hl.lathe("bead", [(FIELD - 0.0022, PLAY), (FIELD - 0.0016, TOP + 0.0006), (FIELD + 0.0004, TOP + 0.0009), (FIELD + 0.0016, TOP)], mat=brass, n=48))
    for i in range(4):          # rings for the glasses: brass edge, dark leather ground
        a = math.radians(45 + 90 * i); x, y = 0.472 * math.cos(a), 0.472 * math.sin(a); P.append(hl.lathe("ring", [(0.0440, TOP), (0.0436, TOP + 0.0012), (0.0415, TOP + 0.0016), (0.0400, TOP + 0.0004)], (x, y, 0), brass, None, 28)); P.append(hl.lathe("ground", [(0, TOP + 0.0004), (0.0402, TOP + 0.0004)], (x, y, 0), hide, None, 20))
    P.append(hl.lathe("under", [(0, TOP - 0.0360), (FIELD + 0.01, TOP - 0.0360)], mat=wood, n=24)); P[-1].data.flip_normals() if P[-1].data.polygons[0].normal.z > 0 else None
    P.append(hl.lathe("apron", [(0.300, TOP - 0.0362), (0.300, TOP - 0.0860), (0.294, TOP - 0.0900), (0.150, TOP - 0.0900)], mat=wood, n=40))
    P.append(hl.lathe("column", [(0.150, TOP - 0.0900), (0.120, 0.6300), (0.0760, 0.6000), (0.0560, 0.5700), (0.0520, 0.5500), (0.0600, 0.5380), (0.0620, 0.5280), (0.0560, 0.5180), (0.0480, 0.5000), (0.0520, 0.4300), (0.0700, 0.3300), (0.0800, 0.2700), (0.0780, 0.2300), (0.0640, 0.1980), (0.0600, 0.1900), (0.0700, 0.1820), (0.0700, 0.1000), (0, 0.1000)], mat=wood, n=28))
    for i in range(4):
        a = 45 + 90 * i; pts = [(0.050, 0.176), (0.120, 0.170), (0.220, 0.126), (0.320, 0.070), (0.392, 0.046), (0.420, 0.040), (0.420, 0.0060), (0.350, 0.0060), (0.300, 0.0220), (0.200, 0.0700), (0.120, 0.0980), (0.050, 0.1000)]
        f = hl.extrude("foot", pts, 0.052, (0, 0, 0), wood, None, 0.004, 2, plane="xz", grain="x", seed=5 + i); P.append(at_rot(f, (-0.026 * math.sin(math.radians(a)) * 1, 0.026 * math.cos(math.radians(a)) * 1, 0), (0, 0, a))); x, y = 0.385 * math.cos(math.radians(a)), 0.385 * math.sin(math.radians(a)); P.append(hl.cyl("glide", 0.014, 0.0064, (x, y, 0), felt, None, 0.001, 10))
    one(P, "table_body", root); ctx.col(root, (0.78, 0.78, 0.036), (0, 0, TOP - 0.0180)); ctx.col(root, (0.44, 1.02, 0.036), (0, 0, TOP - 0.0180)); ctx.col(root, (1.02, 0.44, 0.036), (0, 0, TOP - 0.0180)); ctx.col(root, (0.14, 0.14, 0.62), (0, 0, 0.40)); [ctx.col(root, (0.84, 0.050, 0.12), (0, 0, 0.066), (0, 0, a)) for a in (45, -45)]; ctx.hs(root, {"name": "games table", "mat": "wood"}); return root

def chair(ctx, root):
    m = ctx.mat; hide, seam, wood, brass, nail, under = m("liv_leather"), m("liv_leather_seam"), m("walnut"), m("metal_brass_aged"), m("study_nail"), m("loft_dark"); P = []; SEAT, W2 = 0.465, 0.300
    # shell: section through the padded back swept round three sides; it falls towards the front like an arm
    na = 26; A = [math.radians(-28 + 236 * i / na) for i in range(na + 1)]; V, F, U = [], [], []; run = 0.0; last = None
    def sec(t):          # t 0..1 over the round: height of the edge at this angle
        s = math.sin(math.pi * t); top = 0.640 + 0.150 * s ** 1.6; return [(-0.004, 0.250), (-0.004, 0.330), (0.002, 0.440), (0.010, top - 0.060), (0.014, top - 0.022), (0.008, top - 0.006), (-0.014, top), (-0.036, top - 0.008), (-0.046, top - 0.030), (-0.050, top - 0.090), (-0.056, 0.480), (-0.052, 0.400), (-0.050, 0.250)]
    k = len(sec(0))
    for i, a in enumerate(A):
        t = i / na; rx, ry = W2 + 0.004, 0.292; c, s = math.cos(a), math.sin(a); p = (rx * c, ry * s); run += math.dist(p, last) if last else 0; last = p; L = 0.0; prev = None
        for o, z in sec(t):
            L += math.dist((o, z), prev) if prev else 0; prev = (o, z); V.append((p[0] + c * o, p[1] + s * o, z)); U.append((run, L))
    UV = []
    for i in range(na):
        for j in range(k - 1): f = (i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1); F.append(f); UV += [U[q] for q in f]
    for e, s in ((0, 1), (na * k, -1)): f = [e + j for j in range(k)][::s]; F.append(tuple(f)); UV += [(U[q][1], 0.05) for q in f]
    sh = np_mesh("shell", V, F, UV, hide, None, angle=60); mid = sh.data.polygons[(na // 2) * (k - 1) + 1]
    if mid.normal.y < 0: sh.data.flip_normals(); hl.split_normals(sh.data)
    P.append(sh); edge = lambda j, off=0.0: [tuple(np.array(V[i * k + j]) + np.array([math.cos(a) * off, math.sin(a) * off, 0])) for i, a in enumerate(A)]
    P.append(hl.tube("pipe", [(x, y, z + 0.0010) for x, y, z in edge(6)], 0.0030, mat=seam, n=5)); P.append(merged("nails", (hl.lathe("n", [(0.0042, 0), (0.0036, 0.0014), (0, 0.0022)], mat=nail, n=6), [Matrix.Translation((x, y, 0.268)) @ Vector((math.cos(a), math.sin(a), 0)).to_track_quat("Z", "Y").to_matrix().to_4x4() for a in [math.radians(-26 + 232 * i / 44) for i in range(45)] for x, y in [((W2 + 0.0002) * math.cos(a), 0.2882 * math.sin(a))]]), nail))
    # seat: frame and loose looking cushion with its welt
    fr = hl.extrude("frame", [(x * 0.262, y * 0.262 - 0.028) for x, y in [(math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)), math.copysign(abs(math.sin(a)) ** 0.62, math.sin(a))) for a in [2 * math.pi * i / 28 for i in range(28)]]], 0.090, (0, 0, 0.250), hide, None, 0.006, 1); P.append(fr)
    def dome(Q): q = Q.copy(); u, v = q[:, 0] / 0.245, q[:, 1] / 0.250; r = np.clip(1 - np.maximum(np.abs(u), np.abs(v)) ** 3, 0, 1); q[:, 2] += (Q[:, 2] > 0) * (0.018 * r - 0.010 * np.exp(-(u ** 2 + (v + 0.1) ** 2) * 3)); back = np.clip((v - 0.1) / 0.9, 0, 1); q[:, 0] *= 1 - 0.36 * back ** 2.2; return q
    s = (0.490, 0.500, 0.112); at = (0, -0.030, 0.340 + s[2] / 2); P.append(softbox("cushion", s, 0.026, 0.080, 3, dome, hide, None, at)); P.append(welt("welt", edge_loop(s, s[2] / 2 - 0.0085, 0.06), 0.0034, dome, seam, None, at, n=5))
    for x in (-1, 1):
        for y in (-1, 1): P.append(block("leg", [(x * 0.232 + a * 0.012, y * 0.205 - 0.030 + b * 0.012, 0.0010) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x * 0.196 + a * 0.020, y * 0.176 - 0.026 + b * 0.020, 0.252) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], wood, None, (0, 0, 0), 0.0025, 1, seed=x + 3 * y)); P.append(block("shoe", [(x * 0.2325 + a * 0.0132, y * 0.2052 - 0.030 + b * 0.0132, 0.0002) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x * 0.2280 + a * 0.0146, y * 0.2016 - 0.0295 + b * 0.0146, 0.034) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], brass, None, (0, 0, 0), 0.0010, 1))
    one(P, "chair_body", root); ctx.col(root, (0.50, 0.50, 0.20), (0, -0.030, 0.360)); ctx.col(root, (0.50, 0.075, 0.42), (0, 0.262, 0.560)); [ctx.col(root, (0.060, 0.330, 0.36), (q * 0.290, 0.060, 0.470)) for q in (-1, 1)]; [ctx.col(root, (0.030, 0.030, 0.25), (q * 0.218, w * 0.192 - 0.028, 0.125)) for q in (-1, 1) for w in (-1, 1)]
    ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "club chair"}, (0, -0.050, SEAT + 0.006), root); ctx.hs(root, {"prop": True, "mass": 9.0, "mat": "leather", "collider": "compound", "name": "club chair"}); return root

def build(ctx, seed=0, kind="table"):
    root = ctx.root("game_" + kind); return {"table": table, "chair": chair}[kind](ctx, root)
