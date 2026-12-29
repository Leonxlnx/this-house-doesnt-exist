"""Counter stool in solid white oak: glued seat carved like a tractor seat with a low wrap-around back lip, four splayed turned legs, turned stretchers.
The seat is cut out of one solid: its picture (cook/tools_b/cabinetry_seat.py + .mjs) is worked out in 3D per stave, so long grain turns into end grain
around the corners. Four stools (seed 0..3) use four pictures. Seat height 0.645, back 0.735. Loose physics object. Front faces -Y, origin on the floor
under the middle of the seat.
"""
import sys, math, random
import numpy as np
import bpy, hl, lighter
from mathutils import Matrix, Vector
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "counter_stool", "size": [0.45, 0.39, 0.735], "room": "f1_kitchen"}
A, B, RB, RF = 0.225, 0.190, 0.135, 0.080                     # half width, half depth, corner radii back and front
LIP = np.array([0.086, 0.083, 0.062, 0.032, 0.016, 0.014, 0.013, 0.004, -0.004, -0.007]); LIP_A = np.array([0, 30, 52, 72, 92, 112, 130, 148, 165, 180])
NP, ZU, SHEET = 96, 0.597, 0.66                               # points of the outline, underside, side of the picture in metres
TOP_AT, BOT_AT, STRIP, BAR_AT = (0.004, 0.256), (0.470, 0.300), 0.0835, (0.520, 0.004)
BAR = [(0, 0.0100), (0.03, 0.0116), (0.16, 0.0139), (0.34, 0.0153), (0.5, 0.0158), (0.66, 0.0153), (0.84, 0.0139), (0.97, 0.0116), (1, 0.0100)]      # front stretcher
BAR_K = 0.60                                                  # its scale in the picture

def outline():
    """NP points at equal distances, counter-clockwise from the middle of the front, with outward normals."""
    P = [(x, -(B - RF + math.sqrt(max(RF * RF - max(abs(x) - (A - RF), 0) ** 2, 0)) + 0.004 * (1 - (x / A) ** 2))) for x in np.linspace(0, A, 200)]
    P += [(A, y) for y in np.linspace(-(B - RF), B - RB, 60)[1:]] + [(x, B - RB + math.sqrt(max(RB * RB - max(abs(x) - (A - RB), 0) ** 2, 0)) + 0.006 * (1 - (x / A) ** 2)) for x in np.linspace(A, 0, 260)[1:]]
    # corners by angle, so that the steep part of the arc keeps its points
    P = [(x, y) for x, y in P if not ((x > A - RF and y < -(B - RF) + 1e-9) or (x > A - RB and y > B - RB - 1e-9))]
    P += [(A - RF + RF * math.cos(a), -(B - RF) + RF * math.sin(a) - 0.004 * (1 - ((A - RF + RF * math.cos(a)) / A) ** 2)) for a in np.linspace(-math.pi / 2, 0, 60)] + [(A - RB + RB * math.cos(a), B - RB + RB * math.sin(a) + 0.006 * (1 - ((A - RB + RB * math.cos(a)) / A) ** 2)) for a in np.linspace(0, math.pi / 2, 80)]
    P.sort(key=lambda p: math.atan2(p[0], -p[1])); P = [p for p in P if p[0] > 1e-6]; f, b = (0.0, -(B + 0.004)), (0.0, B + 0.006); Q = [f] + P + [b] + [(-x, y) for x, y in P[::-1]]
    Q = np.array(cc.even(Q, NP)); t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); N = np.stack([t[:, 1], -t[:, 0]], 1); return Q, N / np.linalg.norm(N, axis=1)[:, None]

def seat_data():
    """Vertices, triangles and picture coordinates (metres in the sheet) of the seat. Rings from the middle of the top over the rim to the middle of the underside."""
    Q, N = outline(); fine = np.array(cc.even([tuple(q) for q in Q], 960)); th = np.arange(361) / 2.0; L = np.interp(th, LIP_A, LIP); k = np.exp(-0.5 * (np.arange(-40, 41) / 14.0) ** 2); L = np.convolve(np.pad(L, 40, "reflect"), k / k.sum(), "valid")
    def height(x, y, d):
        a = math.degrees(abs(math.atan2(x, y + 0.02))); lip = float(np.interp(a, th, L)); W = 0.100 if lip > 0.02 else 0.070 + 0.030 * max(0, lip / 0.02); s = max(0.0, 1 - d / W); s = s * s * (3 - 2 * s); g = lambda u, v, w: math.exp(-(u / v) ** 2 - w ** 2)
        return 0.648 + lip * s - 0.0085 * (g(x - 0.088, 0.062, (y + 0.01) / 0.105) + g(x + 0.088, 0.062, (y + 0.01) / 0.105)) - 0.0035 * g(x, 0.13, (y - 0.06) / 0.07), lip
    dist = lambda x, y: float(np.min(np.hypot(fine[:, 0] - x, fine[:, 1] - y))); V, F, UV = [], [], []; top, side = [], []; r = [0.005 + 0.0009 * math.sin(3 * 2 * math.pi * i / NP + 1.1) + 0.0004 * math.sin(7 * 2 * math.pi * i / NP) for i in range(NP)]
    prof = lambda i: (Q[i], N[i], r[i], height(*Q[i], 0.0))
    for s in (0.0, 0.035, 0.08, 0.14, 0.21, 0.30, 0.41, 0.55, 0.70, 0.86):
        R = []
        for i in range(NP):
            p = (Q[i] - N[i] * r[i]) * (1 - s); z, _ = height(p[0], p[1], dist(*p)); R.append(len(V)); V.append((p[0], p[1], z))
        top.append(R)
    V.append((0, 0, height(0, 0, 0.2)[0])); mid_t = len(V) - 1; side.append(top[0])                   # the rim starts on the outermost ring of the top
    def ring(fn): side.append([len(V) + i for i in range(NP)]); V.extend(fn(*prof(i)) for i in range(NP))
    for a in (22.5, 45, 67.5, 90): ring(lambda q, n, r, h, a=math.radians(a): (*(q - n * r * (1 - math.sin(a))), h[0] - r * (1 - math.cos(a))))
    low = lambda h: h[0] - 0.0265 - 0.11 * max(h[1], 0)       # lower end of the upright edge
    ring(lambda q, n, r, h: (*q, h[0] - r - (h[0] - r - low(h)) * 0.55))
    for t in (0.0, 0.10, 0.24, 0.42, 0.64, 1.0):              # hull: from there in a flat curve to the underside
        def hull(q, n, r, h, t=t):
            zs = low(h); u = (1 - t) ** 2 * 0 + 2 * t * (1 - t) * (0.003 + 0.09 * (zs - ZU)) + t * t * 0.054; return (*(q - n * u), (1 - t) ** 2 * zs + 2 * t * (1 - t) * (zs - 0.62 * (zs - ZU)) + t * t * ZU)
        ring(hull)
    bot = [side[-1]]
    for s in (0.35, 0.70): bot.append([len(V) + i for i in range(NP)]); V.extend((V[j][0] * (1 - s), V[j][1] * (1 - s), ZU) for j in side[-1])
    V.append((0, 0, ZU)); mid_b = len(V) - 1
    plan = lambda j: (V[j][0] + A + TOP_AT[0], V[j][1] + B + 0.006 + TOP_AT[1]); under = lambda j: ((V[j][0] + 0.18) * 0.5 + BOT_AT[0], (V[j][1] + 0.15) * 0.5 + BOT_AT[1])
    def quad(a, b, c, d, uv): F.extend([(a, b, c), (a, c, d)]); UV.extend([(uv[0], uv[1], uv[2]), (uv[0], uv[2], uv[3])])
    for S, f in ((top, plan), (bot, under)):
        for a, b in zip(S, S[1:]):
            for i in range(NP):
                j = (i + 1) % NP; q = (a[i], a[j], b[j], b[i]); q = q if f is plan else q[::-1]; quad(*q, [f(w) for w in q])
    for i in range(NP): j = (i + 1) % NP; q = (top[-1][i], top[-1][j], mid_t); F.append(q); UV.append(tuple(plan(w) for w in q)); q = (bot[-1][j], bot[-1][i], mid_b); F.append(q); UV.append(tuple(under(w) for w in q))
    vs = [0, 0.0020, 0.0040, 0.0060, 0.0080, 0.0230, 0.0400, 0.0480, 0.0560, 0.0640, 0.0720, 0.0800]; per = NP // 3; step = 0.500 / per
    for k in range(len(side) - 1):
        for i in range(NP): j = (i + 1) % NP; s, c = divmod(i, per); u = 0.004 + c * step; v = 0.0018 + s * STRIP; quad(side[k][i], side[k + 1][i], side[k + 1][j], side[k][j], [(u, v + 0.08 - vs[k]), (u, v + 0.08 - vs[k + 1]), (u + step, v + 0.08 - vs[k + 1]), (u + step, v + 0.08 - vs[k])])
    return V, F, UV

def bar_data(L, n=16):
    """Front stretcher along +X from 0 to L, picture lying upright beside the strips; angle 0 looks up, grows towards the front."""
    V, F, UV = [], [], []; R = []
    for t, r in BAR: R.append([len(V) + i for i in range(n)]); V.extend((t * L, -r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n)) for i in range(n))
    uv = lambda k, i: (BAR_AT[0] + 0.130 * i / n, BAR_AT[1] + BAR[k][0] * L * BAR_K)
    for k in range(len(R) - 1):
        for i in range(n): j = (i + 1) % n; q = (R[k][i], R[k + 1][i], R[k + 1][j], R[k][j]); w = (uv(k, i), uv(k + 1, i), uv(k + 1, i + 1), uv(k, i + 1)); F.extend([(q[0], q[2], q[1]), (q[0], q[3], q[2])]); UV.extend([(w[0], w[2], w[1]), (w[0], w[3], w[2])])
    return V, F, UV

def mesh(name, data, mat):
    V, F, UV = data; me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); u = me.uv_layers.new(name="UVMap").data
    for k, t in enumerate(UV):
        for c in range(3): u[k * 3 + c].uv = (t[c][0] / SHEET, t[c][1] / SHEET)
    me.shade_smooth(); me.materials.append(mat); me.validate(); return hl.link(bpy.data.objects.new(name, me))

def turned(name, p, q, prof, mat, seed):
    """Turned stick from p to q. prof: [(t, r)] along the length."""
    p, q = Vector(p), Vector(q); L = (q - p).length; o = hl.lathe(name, [(0, 0)] + [(r, t * L) for t, r in prof] + [(0, L)], mat=mat, n=lighter.sides(max(r for _, r in prof)))
    r = random.Random(seed); du, dv = r.uniform(0, 4), r.uniform(0, 4)
    for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] + du, l.uv[1] + dv)
    o.data.transform(Matrix.Translation(p) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()); return o

LEG = lambda sx, sy: (Vector((sx * 0.140, sy * 0.108 + 0.004, 0.606)), Vector((sx * 0.198, sy * 0.168, 0.0035)))      # from inside the seat to the floor
def leg_at(sx, sy, z): a, b = LEG(sx, sy); return a.lerp(b, (a.z - z) / (a.z - b.z))
BAR_L = (leg_at(1, -1, 0.205) - leg_at(-1, -1, 0.205)).length

@lean.tight(0.0004, 0.3)
def build(ctx, seed=0):
    root = ctx.root("counter_stool"); oak = ctx.mat("cabinetry_oak_leg"); wood = ctx.mat("cabinetry_seat_" + "abcd"[seed % 4]); P = []
    s = mesh("seat", seat_data(), wood); s.parent = root
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        a, b = LEG(sx, sy); P.append(turned("leg", b, a, [(0, 0.0125), (0.0018, 0.0143), (0.006, 0.0152), (0.30, 0.0180), (0.62, 0.0203), (0.88, 0.0202), (1, 0.0195)], oak, 300 + seed * 7 + i))
        P.append(hl.cyl("glide", 0.0118, 0.0040, (b.x, b.y, 0), ctx.mat("k_plastic_white"), root, 0, 14))          # under the leg, on the floor: no rounded edge
        q = b.lerp(a, 0.022); c = (a + q) / 2; e = (a - b).to_track_quat("Z", "Y").to_euler(); ctx.col(root, (0.030, 0.030, (a - q).length), c, rot=[math.degrees(v) for v in e])
        ctx.col(root, (0.024, 0.024, 0.016), (b.x, b.y, 0.008))      # flat foot: the tilted leg box alone let the stool sink 1.5 mm into the floor
    bar = [(0, 0.0085), (0.03, 0.0098), (0.16, 0.0118), (0.5, 0.0134), (0.84, 0.0118), (0.97, 0.0098), (1, 0.0085)]
    f = mesh("bar", bar_data(BAR_L), wood); f.data.transform(Matrix.Translation(leg_at(-1, -1, 0.205))); P.append(f)
    for i, (u, v, z) in enumerate((((-1, 1), (1, 1), 0.285), ((-1, -1), (-1, 1), 0.245), ((1, -1), (1, 1), 0.245))): P.append(turned("bar", leg_at(*u, z), leg_at(*v, z), bar, oak, 341 + seed * 7 + i))
    for u, v, z in (((-1, -1), (1, -1), 0.205), ((-1, 1), (1, 1), 0.285), ((-1, -1), (-1, 1), 0.245), ((1, -1), (1, 1), 0.245)):
        a, b = leg_at(*u, z), leg_at(*v, z); ctx.col(root, (abs(b.x - a.x) + 0.02, abs(b.y - a.y) + 0.02, 0.022), (a + b) / 2)
    hl.join(P, "frame").parent = root
    ctx.col(root, (0.43, 0.35, 0.034), (0, 0, 0.627)); ctx.col(root, (0.34, 0.030, 0.085), (0, 0.166, 0.686))
    for a in (-1, 1): ctx.col(root, (0.030, 0.12, 0.055), (a * 0.196, 0.075, 0.665))
    ctx.fx("seat_point", {"seat": True}, (0, 0, 0.645), root)
    return kc.prop(ctx, root, 6.4, "wood", "counter stool", "compound")
