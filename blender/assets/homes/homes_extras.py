"""Signs of life at the neighbour houses: planters, flag, basketball hoop, satellite dish, window air conditioner, porch swing, hose, toys. All as numbers like homes_parts.py, nothing at lod 2."""
import math
from homes_common import *            # noqa: F401,F403
from homes_common import Mesh, ID, X, Y, Z, add, norm, cross, neg, sub_frame, rotz, at, turn

def pot(H, x, y, z, s=1.0, col="p:terracotta", bloom="p:door_red", kind="flowers"):
    """Planter with a small bush, trailing leaves over the rim and some flowers."""
    if H.lod == 2: return
    m, r = H.m, H.r; q = ((x, y, z), X, Y, Z); n = 20 if H.lod == 0 else 10; m.lathe(q, [(0.0, 0.0), (0.105 * s, 0.0), (0.150 * s, 0.25 * s), (0.172 * s, 0.25 * s), (0.176 * s, 0.30 * s), (0.155 * s, 0.30 * s), (0.150 * s, 0.265 * s)], col, n); m.lathe(q, [(0.152 * s, 0.268 * s), (0.0, 0.278 * s)], "p:room_floor", n)
    k = (90 if kind == "flowers" else 60) if H.lod == 0 else 26; g = 1.0 if H.lod == 0 else 1.7
    for i in range(k):
        a = i * 2.39996 + r.uniform(-0.3, 0.3); t = math.sqrt((i + 0.5) / k); e = math.radians(82 - 95 * t + r.uniform(-9, 9)); R = (0.20 if kind == "flowers" else 0.24) * s * r.uniform(0.75, 1.1); d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); c = add((1, (x, y, z + 0.30 * s)), (R, d)); u = norm(cross(d, (0.3, 0.2, 1.0))); v = norm(add((0.55, d), (0.45, cross(d, u)), (-0.25, Z))); l = r.uniform(0.028, 0.050) * s * g; w = l * 0.42
        if kind == "grass": l *= 4.0; w *= 0.35; v = norm(add((1, d), (0.8, Z)))
        fl = kind == "flowers" and i % 4 == 1 and t < 0.9; m.face([c, add((1, c), (l * 0.5, v), (w, u)), add((1, c), (l, v)), add((1, c), (l * 0.5, v), (-w, u))], norm(add((1, d), (0.4, Z))), bloom if fl else "p:leaf_wreath", None, r.uniform(-1, 1))

def flag(H, x, y, z, side="S", length=1.5):
    """House flag on a pole at 45 degrees, hanging still: 13 stripes and a blue corner."""
    if H.lod == 2: return
    F = Face(side, 0.0); m = H.m; o = (x, y, z); d = norm(add((1, F.n), (1, Z))); right = F.tv; m.box((o, F.tv, F.n, Z), (-0.035, 0, -0.05), (0.035, 0.012, 0.05), "p:metal_black"); m.lathe((o, right, cross(d, right), d), [(0.0, 0.0), (0.019, 0.0), (0.019, 0.10), (0.012, 0.11), (0.012, length), (0.0, length + 0.004)], "p:white", 8); m.lathe((add((1, o), (length + 0.015, d)), right, cross(d, right), d), [(0.0, -0.022), (0.018, -0.012), (0.022, 0.0), (0.016, 0.016), (0.0, 0.022)], "p:brass", 8)
    W, L, n = 0.80, 1.30, 8 if H.lod == 0 else 4                      # hoist along the pole, fly hangs down in folds
    def P(i, j):
        t = i / 13; f = j / n; p = add((1, o), (length - 0.05 - W * t, d)); a = 0.050 * f ** 0.6 * math.sin(t * 9.0 + f * 1.3) + 0.02 * math.sin(f * 5 + t * 3); k = 0.62 + 0.38 * (1 - f) ** 0.7; c = add((1, o), (length - 0.05 - W * 0.42, d)); h = add((k, p), (1 - k, (c[0], c[1], p[2]))); return add((1, h), (a, right), (-L * f * (1 - 0.06 * t), Z))
    for i in range(13):
        for j in range(n):
            blue = i < 7 and j < n * 0.4; A, B, C, D = P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1); g = norm(cross(tuple(b - a for a, b in zip(A, B)), tuple(b - a for a, b in zip(A, D)))); mat = "p:door_navy" if blue else ("p:ribbon", "p:white")[i % 2]
            for s in (1, -1): e = tuple(0.0008 * s * k for k in g); m.face([add((1, q), (1, e)) for q in (A, B, C, D)], g if s > 0 else neg(g), mat, None, 0.4 * math.sin(i * 0.7 + j))
            if blue and H.lod == 0 and j < 3:
                c = tuple(sum(k) / 4 for k in zip(A, B, C, D)); u = tuple(b - a for a, b in zip(A, B)); u = norm(u); v = cross(g, u)
                for s in (1, -1): m.face([add((1, c), (0.013 * math.cos(q * 1.2566 + 0.3), u), (0.013 * math.sin(q * 1.2566 + 0.3), v), (0.0016 * s, g)) for q in range(5)], g if s > 0 else neg(g), "p:white", None, 0.5)

def hoop(H, x, y, z, rot=0.0):
    """Basketball hoop beside the driveway: pole, arms, board with its red square, rim at 3.05 m, net. Looks to the local -Y."""
    if H.lod == 2: return
    m = H.m; q = rotz((x, y, z), rot); k = "p:metal_black"; m.box(q, (-0.05, 0.55, -0.3), (0.05, 0.65, 2.75), k, skip="-z"); f = sub_frame(q, (0, 0.60, 2.55), X, norm((0, -0.75, 0.66)), norm((0, 0.66, 0.75))); m.box(f, (-0.045, 0, -0.03), (0.045, 0.72, 0.03), k); m.box(sub_frame(f, (0, 0, 0.32)), (-0.03, 0.15, -0.02), (0.03, 0.62, 0.02), k)
    m.box(q, (-0.685, 0.0, 2.90), (0.685, 0.035, 3.80), "p:white", bev=0.01); b = sub_frame(q, (0, 0, 0), neg(X), neg(Y), Z); m.ring(b, -0.685, 0.685, 2.90, 3.80, 0.045, 0.0, 0.004, k, inner=False, outer=False); m.ring(b, -0.30, 0.30, 3.07, 3.52, 0.045, 0.0, 0.004, "p:ribbon", inner=False, outer=False)
    n = 20 if H.lod == 0 else 10; c = (0.0, -0.38, 3.05); m.sweep([at(q, (c[0] + 0.23 * math.cos(i * 2 * math.pi / n), c[1] + 0.23 * math.sin(i * 2 * math.pi / n), c[2])) for i in range(n)], [(0.009 * math.cos(i * math.pi / 3), 0.009 * math.sin(i * math.pi / 3)) for i in range(6)], "p:ribbon", closed=True, soft=True); m.box(q, (-0.09, -0.16, 3.02), (0.09, 0.0, 3.05), "p:ribbon")
    R = [(0.23, 0.0), (0.185, -0.12), (0.150, -0.24), (0.135, -0.36), (0.140, -0.43)]; s = 12 if H.lod == 0 else 6
    for i in range(s):                                       # two families of cords that cross
        for w in (1, -1):
            for j in range(4): a0, a1 = [(i + w * 0.5 * t) * 2 * math.pi / s for t in (j, j + 1)]; A = (c[0] + R[j][0] * math.cos(a0), c[1] + R[j][0] * math.sin(a0), c[2] + R[j][1]); B = (c[0] + R[j + 1][0] * math.cos(a1), c[1] + R[j + 1][0] * math.sin(a1), c[2] + R[j + 1][1]); m.sweep([at(q, A), at(q, B)], [(-0.0025, -0.0025), (0.0025, -0.0025), (0.0025, 0.0025), (-0.0025, 0.0025)], "p:white", up=turn(q, (math.cos(a0), math.sin(a0), 0.2)), caps=False, tone=0.3)
    H.cols.append(((x - 0.12, y - 0.7, z), (x + 0.12, y + 0.7, z + 2.8)) if abs(math.cos(math.radians(rot))) > 0.7 else ((x - 0.7, y - 0.12, z), (x + 0.7, y + 0.12, z + 2.8)))

def dish(H, x, y, z, turn_=200.0):
    """Small satellite dish on a mast at the roof."""
    if H.lod == 2: return
    m = H.m; q = rotz((x, y, z), turn_); m.box(q, (-0.09, -0.09, -0.06), (0.09, 0.09, 0.012), "p:meter"); m.lathe(q, [(0.0, 0.0), (0.021, 0.0), (0.021, 0.42), (0.0, 0.424)], "p:meter", 10); s = math.sqrt(0.5); f = sub_frame(q, (0, -0.05, 0.46), X, (0, s, s), (0, -s, s)); n = 24 if H.lod == 0 else 12; e = (f[0], tuple(0.88 * k for k in f[1]), f[2], f[3]); m.lathe(e, [(0.0, 0.0), (0.10, 0.008), (0.19, 0.030), (0.26, 0.060)], "p:meter", n, tone=0.3); m.lathe(e, [(0.264, 0.060), (0.19, 0.024), (0.10, 0.002), (0.0, -0.006)], "p:ac", n, tone=-0.5); m.lathe(e, [(0.26, 0.060), (0.264, 0.060)], "p:meter", n)
    m.sweep([at(f, (0, -0.22, 0.02)), at(f, (0, -0.24, 0.10)), at(f, (0, -0.06, 0.36))], [(-0.008, -0.008), (0.008, -0.008), (0.008, 0.008), (-0.008, 0.008)], "p:meter", up=turn(f, X)); m.box(sub_frame(f, (0, -0.06, 0.36)), (-0.03, -0.03, -0.05), (0.03, 0.03, 0.05), "p:ac", bev=0.006)

def window_ac(H, F, u, z, w=0.52):
    """Air conditioner in a window that somebody forgot to take out in autumn."""
    if H.lod == 2: return
    m, fr = H.m, F.fr; a, c = u - w / 2, u + w / 2; m.box(fr, (a, -0.06, z + 0.01), (c, 0.34, z + 0.36), "p:ac", skip="-y", bev=0.008, tone=-0.2); n = 11 if H.lod == 0 else 6; m.quad(fr, [(a + 0.03, 0.341, z + 0.04), (c - 0.03, 0.341, z + 0.04), (c - 0.03, 0.341, z + 0.33), (a + 0.03, 0.341, z + 0.33)], (0, 1, 0), "p:seam")
    for i in range(n): e = z + 0.04 + 0.29 * i / n; m.quad(fr, [(a + 0.03, 0.352, e), (c - 0.03, 0.352, e), (c - 0.03, 0.343, e + 0.29 / n * 0.6), (a + 0.03, 0.343, e + 0.29 / n * 0.6)], norm((0, 1, 0.4)), "p:ac", None, 0.1)
    for s in (a + 0.05, c - 0.05): m.sweep([F.p(s, 0.0, z - 0.24), F.p(s, 0.28, z + 0.01)], [(-0.012, -0.004), (0.012, -0.004), (0.012, 0.004), (-0.012, 0.004)], "p:metal_black", up=F.n)

def swing(H, x, y, z, top, rot=0.0, w=1.35, col="p:white"):
    """Porch swing on four chains. z: porch floor, top: height of the ceiling."""
    if H.lod == 2: return
    m = H.m; q = rotz((x, y, z + 0.44), rot); n = 7 if H.lod == 0 else 4; t = math.radians(9); b = sub_frame(q, (0, 0.24, 0.02), X, (0, math.cos(t), -math.sin(t)), (0, math.sin(t), math.cos(t)))
    for i in range(n): d = -0.24 + i * 0.48 / n; m.box(q, (-w / 2, d, 0.0), (w / 2, d + 0.48 / n - 0.012, 0.018), col); zz = 0.05 + i * 0.44 / n; m.box(b, (-w / 2, 0.0, zz), (w / 2, 0.016, zz + 0.44 / n - 0.014), col)
    for s in (-1, 1):
        m.box(q, (s * (w / 2 - 0.09) - 0.02, -0.25, -0.05), (s * (w / 2 - 0.09) + 0.02, 0.27, 0.0), col); m.box(q, (s * (w / 2 - 0.02) - 0.035, -0.24, 0.24), (s * (w / 2 - 0.02) + 0.035, 0.26, 0.262), col); m.box(q, (s * (w / 2 - 0.02) - 0.018, -0.23, 0.0), (s * (w / 2 - 0.02) + 0.018, -0.19, 0.24), col); T = at(q, (s * (w / 2 - 0.02), 0.02, top - z - 0.44))
        for d in (-0.21, 0.24): m.sweep([at(q, (s * (w / 2 - 0.02), d, 0.262)), T], [(-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)], "p:metal_black", up=turn(q, X), caps=False)
    if H.r.random() < 0.8: [m.box(sub_frame(b, (s * 0.38, -0.05, 0.05), norm((1, 0, 0.12 * s)), Y, norm((-0.12 * s, 0, 1))), (-0.19, -0.10, 0.0), (0.19, 0.0, 0.36), c, bev=0.04) for s, c in ((-1, "p:cushion"), (1, "p:drape_blue"))]

def wall_hose(H, F, u, z=0.75):
    """Green hose on a hanger at the tap, one loop hangs lower, the end lies on the ground."""
    if H.lod == 2: return
    m, fr = H.m, F.fr; r = H.r; o = [(0.009 * math.cos(i * math.pi / 3), 0.009 * math.sin(i * math.pi / 3)) for i in range(6)]; n = 22 if H.lod == 0 else 10; m.box(fr, (u - 0.13, 0, z - 0.02), (u + 0.13, 0.11, z + 0.02), "p:metal_black", skip="-y"); m.lathe(sub_frame(fr, (u + 0.30, 0.0, z + 0.05), X, (0, 0, -1), Y), [(0.022, 0.0), (0.014, 0.02), (0.014, 0.07), (0.020, 0.075), (0.0, 0.085)], "p:brass", 10)
    for k in range(5): R = 0.17 + 0.010 * k + r.uniform(-0.006, 0.006); h = 0.24 + 0.02 * k + (0.07 if k == 3 else 0); m.sweep([F.p(u + R * math.sin(i * 2 * math.pi / n), 0.045 + 0.016 * (k % 3) + 0.006 * math.sin(i), z + 0.03 - h + h * math.cos(i * 2 * math.pi / n)) for i in range(n)], o, "p:plastic_green", up=F.n, closed=True, soft=True, tone=0)
    m.sweep([F.p(u + 0.30, 0.075, z + 0.05), F.p(u + 0.30, 0.10, z - 0.06), F.p(u + 0.24, 0.09, z - 0.22), F.p(u + 0.17, 0.07, z - 0.20)], o, "p:plastic_green", up=F.n, soft=True, tone=0)

def trampoline(lod=0, seed=0):
    """Family trampoline, 14 ft: galvanised ring on four W legs, black mat 86 cm above the ground, blue pad over the springs, net on eight padded poles with the door pulled open, ladder,
    two pairs of flip-flops at its foot and a ball that rolled below it. Origin: middle on the ground, the door looks to -Y. Returns mesh, colliders (box corners)."""
    m = Mesh("homes_trampoline", lod, seed); r = m.r; RF, RM, ZF = 2.13, 1.83, 0.86; n = 48 if lod == 0 else 24; tube = lambda q, k=8: [(q * math.cos(i * 2 * math.pi / k), q * math.sin(i * 2 * math.pi / k)) for i in range(k)]; pol = lambda a, R, z: (R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), z); k = 8 if lod == 0 else 5
    m.sweep([pol(i * 360 / n, RF, ZF) for i in range(n)], tube(0.021, k), "p:galv", closed=True, soft=True, tone=0.1); UP = [i * 45 - 90 + 22.5 for i in range(8)]
    for i in range(4):                                       # a leg is one bent tube: down, along the grass, up again
        a, b = UP[2 * i], UP[2 * i + 1]; A, B = pol(a, RF + 0.03, 0.0), pol(b, RF + 0.03, 0.0); d = norm(tuple(q - p for p, q in zip(A, B))); L = math.dist(A, B); P = lambda t, z: (A[0] + d[0] * t, A[1] + d[1] * t, z)
        m.sweep([pol(a, RF, ZF - 0.02), P(0, 0.17), P(0.02, 0.08), P(0.08, 0.030), P(0.17, 0.016), P(L - 0.17, 0.016), P(L - 0.08, 0.030), P(L - 0.02, 0.08), P(L, 0.17), pol(b, RF, ZF - 0.02)], tube(0.019, k), "p:galv", up=pol((a + b) / 2, 1.0, 0.0), soft=True, tone=r.uniform(-0.5, 0.2))
    sag = [(q, ZF - 0.030 * (1 - (q / RM) ** 2)) for q in (0.0, 0.5, 1.0, 1.45, RM)]; m.lathe(ID, sag[::-1], "p:rubber", n, tone=0.2); m.lathe(ID, [(q, z - 0.002) for q, z in sag], "p:rubber", n, tone=-0.3); m.lathe(ID, [(RM + 0.002, ZF - 0.004), (RM + 0.001, ZF + 0.003), (RM - 0.045, ZF + 0.002)], "p:seam", n, tone=0.6)
    if lod == 0:
        for i in range(64): a = i * 5.625 + r.uniform(-0.3, 0.3); m.sweep([pol(a, RM - 0.005, ZF - 0.004), pol(a, RF - 0.018, ZF)], tube(0.0055, 4), "p:galv", soft=True, caps=False)
    for i in range(6):                                       # pad: six pieces, each bleached a little differently, sewn end to end
        e = 0.004 * r.uniform(-1, 1); m.lathe(ID, [(2.196, 0.795 + e), (2.206, 0.868), (2.198, 0.893 + e), (2.165, 0.908 + e), (2.0, 0.902), (1.865, 0.903 + e), (1.815, 0.888), (1.805, 0.872)], "p:plastic_blue", max(2, n // 6), i * 60 + 7, i * 60 + 66.7, tone=r.uniform(0.1, 0.9)); m.lathe(ID, [(1.805, 0.872), (2.196, 0.868)], "p:seam", max(2, n // 6), i * 60 + 7, i * 60 + 67, tone=0.3)
        m.lathe(ID, [(2.197, 0.795), (2.207, 0.868), (2.199, 0.893), (2.166, 0.9085), (2.0, 0.9025), (1.864, 0.9035), (1.814, 0.888)], "p:seam", 1, i * 60 + 6.6, i * 60 + 7.1, tone=0.8)
    tops = []
    for i, a in enumerate(UP):
        tilt = (r.uniform(-0.02, 0.02), r.uniform(-0.02, 0.02)); lo, hi = pol(a, 2.243, 0.22), pol(a, 2.243, 2.66); hi = (hi[0] + tilt[0], hi[1] + tilt[1], hi[2]); at_ = lambda t: tuple(p + (q - p) * t for p, q in zip(lo, hi)); side = pol(a + 90, 1.0, 0.0); tops.append(hi)
        m.sweep([lo, hi], tube(0.0175, k), "p:galv", up=side, soft=True, tone=0); m.sweep([at_(0.30), at_(0.985)], tube(0.029, k + 2), "p:shutter_black", up=side, soft=True, tone=r.uniform(-0.4, 0.6)); m.lathe((hi, X, Y, Z), [(0.0, -0.02), (0.022, -0.018), (0.031, 0.0), (0.030, 0.018), (0.018, 0.034), (0.0, 0.039)], "p:door_yellow", 12 if lod == 0 else 6, tone=-0.3)
        fr = ((0.0, 0.0, 0.0), pol(a, 1.0, 0.0), side, Z); [m.box(fr, (RF - 0.004, -0.024, z), (2.267, 0.024, z + 0.045), "p:galv", tone=-0.5) for z in (0.34, 0.70)]
    nu, nv = (6, 4) if lod == 0 else (3, 2); Q = lambda i, t, v: (lambda A, B, C, D: tuple((1 - v) * ((1 - t) * a + t * b) + v * ((1 - t) * c + t * d) for a, b, c, d in zip(A, B, C, D)))(pol(UP[i], 1.86, 0.900), pol(UP[i] + 45, 1.86, 0.900), tuple(0.972 * q for q in tops[i][:2]) + (2.60,), tuple(0.972 * q for q in tops[(i + 1) % 8][:2]) + (2.60,))
    def N(i, t, v): p = Q(i, t, v); s = 4 * t * (1 - t); w = 0.025 * math.sin(t * 9 + i * 2.1) * v; return (p[0] * (1 - 0.03 * s * v) + w * 0.4, p[1] * (1 - 0.03 * s * v) + w * 0.4, p[2] - 0.075 * s * v * v)
    def sheet(P, u0, v0, du, dv):                            # both faces of a piece of net, 2 mm apart
        g = norm(cross(tuple(b - a for a, b in zip(P[0], P[1])), tuple(b - a for a, b in zip(P[0], P[3])))); UV = [(u0, v0), (u0 + du, v0), (u0 + du, v0 + dv), (u0, v0 + dv)]
        for s in (1, -1): m.face([add((1, p), (0.001 * s, g)) for p in P], g if s > 0 else neg(g), "homes_net", UV)
    for i in range(8):
        door_ = i == 7                                       # the bay between -112.5 and -67.5 degrees looks to -Y
        cuts = [j / nu for j in range(nu + 1)] if not door_ else [0.0, 0.14, 0.28]
        for t0, t1 in zip(cuts, cuts[1:]):
            for j in range(nv): v0, v1 = j / nv, (j + 1) / nv; sheet([N(i, t0, v0), N(i, t1, v0), N(i, t1, v1), N(i, t0, v1)], i * 1.6 + t0 * 1.6, v0 * 1.7, (t1 - t0) * 1.6, 1.7 / nv)
        m.sweep([add((1, N(i, j / nu, 1.0)), (0.004, Z)) for j in range(nu + 1)], tube(0.0055, 4), "p:seam", soft=True, caps=False, tone=0.5)
        m.sweep([add((1, N(i, 0.0, 1.0)), (0.004, Z)), add((1, tops[i]), (-0.035, Z))], tube(0.006, 4), "p:seam", soft=True, caps=False, tone=0.8)      # strap to the head of the pole
        if door_:                                            # the flap is gathered at the right pole, the zip hangs along both edges
            k2 = 6; F = lambda j, v: add((1, N(i, 0.80 + 0.03 * j + (0.03 * math.sin(v * 4 + j) if 0 < v < 1 else 0), v)), (0.045 * (1 if j % 2 else -1) * (0.4 + 0.6 * math.sin(math.pi * min(v + 0.15, 1.0))), pol(-90, 1.0, 0.0)))
            for j in range(k2):
                for q in range(nv): v0, v1 = q / nv, (q + 1) / nv; sheet([F(j, v0), F(j + 1, v0), F(j + 1, v1), F(j, v1)], j * 0.11, v0 * 1.7, 0.11, 1.7 / nv)
            for G in (lambda v: N(i, 0.28, v), lambda v: F(0, v)): m.sweep([G(j / 6) for j in range(7)], tube(0.007, 4), "p:vinyl", up=X, soft=True, caps=False, tone=-0.3)
    for s in (-1, 1): m.sweep([(s * 0.20, -2.16, 0.918), (s * 0.20, -2.225, 0.915), (s * 0.20, -2.265, 0.85), (s * 0.20, -2.52, 0.0)], tube(0.0125, k), "p:galv", up=X, soft=True, tone=0)
    for z in (0.26, 0.52): y = -2.52 + (z / 0.85) * 0.255; m.box(ID, (-0.225, y - 0.055, z - 0.012), (0.225, y + 0.045, z + 0.012), "p:metal_black", bev=0.004 if lod == 0 else 0, tone=0.3)
    if lod == 0:
        S = [(math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)) * (0.046 if math.sin(a) > 0 else 0.038), math.sin(a) * 0.118) for a in (i * math.pi / 8 for i in range(16))]
        for x, y, w, l, col in ((-0.42, -2.88, 12, 1.0, "p:door_teal"), (-0.30, -2.80, -34, 1.0, "p:door_teal"), (0.36, -2.98, 71, 0.9, "p:drape_rust"), (0.52, -2.84, 104, 0.9, "p:drape_rust")):
            q = rotz((x, y, 0.030), w); O = [(a * l, b * l) for a, b in S]; m.quad(q, [(a, b, 0.016) for a, b in O], Z, col, None, 0.2); [m.quad(q, [(*O[i], 0.0), (*O[(i + 1) % 16], 0.0), (*O[(i + 1) % 16], 0.016), (*O[i], 0.016)], norm((O[i][0] * 6, O[i][1], 0)), "p:vinyl", None, -0.5) for i in range(16)]
            for s in (-1, 1): m.sweep([at(q, p) for p in ((0.0, 0.070 * l, 0.017), (s * 0.018 * l, 0.045 * l, 0.036), (s * 0.034 * l, -0.012 * l, 0.017))], [(-0.005, -0.001), (0.005, -0.001), (0.005, 0.001), (-0.005, 0.001)], col, tone=-0.5)
        m.lathe(((0.7, 0.9, 0.122), X, Y, Z), [(0.105 * math.sin(i * math.pi / 8), -0.105 * math.cos(i * math.pi / 8)) for i in range(9)], "p:door_red", 16, tone=0.2)
    cols = [((-1.52, -1.52, 0.0), (1.52, 1.52, ZF)), ((-2.12, -0.88, 0.0), (2.12, 0.88, ZF)), ((-0.88, -2.12, 0.0), (0.88, 2.12, ZF)), ((-0.22, -2.52, 0.0), (0.22, -2.12, 0.52))]
    return m, cols + [((p[0] - 0.03, p[1] - 0.03, 0.2), (p[0] + 0.03, p[1] + 0.03, 2.66)) for p in tops]
