"""Fences, gates and paving of the pack "homes" as numbers (no Blender needed). A fence starts at the origin and runs along +X.
Cedar: the pickets show their good side to +Y, posts and rails stand on the -Y side (that is the side of the owner).
profile: [[x, z], ...] ground heights along the fence relative to the origin (straight between the points)."""
import json, math, os, random
from homes_common import *            # noqa: F401,F403
from homes_common import Mesh, X, Y, Z, ID, add, norm, cross, sub_frame, at, turn, lerp

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "homes_cedar.json"), encoding="utf-8") as _f: _C = json.load(_f)
NAILS, LIGHT = _C["nails"], _C["light"]                      # written together with the cedar picture: where its rust is, and how bright each board is
CEDAR = "homes_cedar"; T, RD, PD = 0.016, 0.038, 0.089       # picket, rail and post thickness (5/8 in, 2x4, 4x4)
def ground(profile):
    P = sorted(profile or [[0, 0]])
    def z(x):
        if x <= P[0][0]: return P[0][1]
        for (a, p), (b, q) in zip(P, P[1:]):
            if x <= b: return p + (q - p) * (x - a) / (b - a)
        return P[-1][1]
    return z

def wood(m, fr, lo, hi, grain, r, bev=0.0, skip=""):
    """Rail, post or frame piece from the plain boards 10..13 of the cedar picture."""
    m.box(fr, lo, hi, CEDAR, bev=bev, skip=skip, grain=grain, uv0=(1.40 + 0.14 * r.randrange(4) + r.uniform(0.004, 0.040), r.uniform(0, 1.9)))

def next_board(m, r):
    """One of the ten pickets of the picture: none of the last three, at least 6 % lighter or darker than its neighbour. Board 1 is a replaced one, about every fortieth."""
    old = getattr(m, "pickets", []); K = [k for k in range(10) if k not in old[-3:] and (k != 1 or r.random() < 0.12)]; F = [k for k in K if not old or abs(LIGHT[k] / LIGHT[old[-1]] - 1) >= 0.06] or K; m.pickets = old[-3:] + [r.choice(F)]; return m.pickets[-1]

def picket(m, fr, x0, x1, z0, z1, r, y0=0.0, t=T, ear=0.032, nails=()):
    """Dog-eared board. The picture has 14 boards side by side: 0..9 with a grey foot and head, stretched over the whole height. nails: heights of the rails, the heads sit where the picture has their stains."""
    k = next_board(m, r); flip = r.random() < 0.5; W = x1 - x0; w = min(W, 0.139); U = lambda x: 0.14 * k + 0.0005 + (w * (1 - (x - x0) / W) if flip else w * (x - x0) / W); V = lambda z: 0.004 + 1.952 * (z - z0) / (z1 - z0)
    O = [(x0, z0), (x1, z0), (x1, z1 - ear), (x1 - ear, z1), (x0 + ear, z1), (x0, z1 - ear)] if ear else [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; b = 0.0018 if m.lod == 0 else 0.0; c = ((x0 + x1) / 2, (z0 + z1) / 2); I = [(c[0] + (x - c[0]) * (1 - 2 * b / W), c[1] + (z - c[1]) * (1 - 2 * b / (z1 - z0))) for x, z in O]; n = len(O)
    for y, s in ((y0 + t, 1.0), (y0, -1.0)): m.quad(fr, [(x, y, z) for x, z in I], (0, s, 0), CEDAR, [(U(x), V(z)) for x, z in I])
    for i in range(n):
        j = (i + 1) % n; (ax, az), (bx, bz) = O[i], O[j]; q = norm((bz - az, 0.0, ax - bx)); e = 0.012 if q[0] > 0.5 else -0.012 if q[0] < -0.5 else 0.0; f = lambda x, z, d: (min(max(U(x) + (d if not flip else -d) * (-1 if e > 0 else 1), 0.14 * k + 0.0003), 0.14 * k + 0.1397), V(z) if abs(q[2]) < 0.5 else V(z) - d * q[2])
        if b:
            (px, pz), (qx, qz) = I[i], I[j]
            for y, yy, s in ((y0 + t, y0 + t - b, 1.0), (y0, y0 + b, -1.0)): h = (q[0] * 0.7, s * 0.7, q[2] * 0.7); m.quad(fr, [(px, y, pz), (qx, y, qz), (bx, yy, bz), (ax, yy, az)], h, CEDAR, [f(px, pz, 0.0), f(qx, qz, 0.0), f(bx, bz, 0.001), f(ax, az, 0.001)])
        m.quad(fr, [(ax, y0 + b, az), (bx, y0 + b, bz), (bx, y0 + t - b, bz), (ax, y0 + t - b, az)], q, CEDAR, [f(ax, az, 0.0), f(bx, bz, 0.0), f(bx, bz, 0.015), f(ax, az, 0.015)])
    for u, h, rust in NAILS[k]:                               # nail heads of 6.6 mm, two per rail, never quite in line. Some have begun to rust, a few stand out or were driven too deep
        if not any(abs(h - z) < 0.05 for z in nails): continue
        x = (0.0005 + w - u) * W / w if flip else (u - 0.0005) * W / w; e = r.choice((0.0, 0.0, 0.0, 0.0006, -0.0006, 0.0016)); q = sub_frame(fr, (x0 + x, y0 + t + e, z0 + (h - 0.045) / 1.784 * (z1 - z0)), norm((1, 0, r.uniform(-0.1, 0.1))), (0, 0, -1), Y); m.lathe(q, [(0.0034, -0.0006), (0.0030, 0.0009), (0.0, 0.0012)], "p:bronze" if rust else "p:galv", 6, tone=r.uniform(-1, 0.1))

WP = 0.127                                                   # 5x5 vinyl post
RAILS = (0.20, 0.93, 1.60)
def cedar(length=10.0, height=1.829, profile=None, seed=0, lod=0, nails=False, bay=2.44, end0=True, end1=True):
    """6 ft privacy fence: pickets with small uneven gaps, three rails, 4x4 posts about 8 ft apart. end0 / end1: post at that end."""
    m = Mesh("homes_fence_cedar", lod, seed); r = random.Random(f"cedar{seed}"); g = ground(profile); cols = []; n = max(1, round(length / bay)); B = length / n; S = [z * height / 1.829 for z in RAILS]; posts = [i * B + (r.uniform(-0.03, 0.03) if 0 < i < n else (0.045 if i == 0 else -0.045)) for i in range(n + 1)]
    for i, x in enumerate(posts):
        if (i == 0 and not end0) or (i == n and not end1): continue
        lean = r.uniform(-0.004, 0.004); q = sub_frame(ID, (x, 0, g(x)), norm((1, 0, -lean)), Y, norm((lean, 0, 1))); wood(m, q, (-PD / 2, -RD - PD, -0.30), (PD / 2, -RD, height - 0.07 + r.uniform(-0.012, 0.012)), "z", r, 0.003 if lod == 0 else 0, "-z"); cols.append(((x - 0.05, -RD - PD, g(x) - 0.2), (x + 0.05, 0.02, g(x) + height)))
    for i, (a, c) in enumerate(zip([0.0] + posts[1:-1], posts[1:-1] + [length])):
        for k, z in enumerate(S):
            za, zb = g(a) + z + r.uniform(-0.008, 0.008), g(c) + z + r.uniform(-0.008, 0.008); d = norm((c - a, 0, zb - za)); L = math.dist((a, za), (c, zb)); q = sub_frame(ID, (a, 0, za), d, Y, (-d[2], 0, d[0])); wood(m, q, (0.0015, -RD, -0.0445), (L - 0.0015, 0.0, 0.0445), "x", r, 0.004 if lod == 0 else 0, )
        mid = (a + c) / 2; zz = sorted((g(a), g(c))); cols.append(((a, -RD, zz[0] - 0.1), (c, T, zz[1] + height)))
    x = 0.0
    while x < length - 0.03:
        w = min(0.140 + r.uniform(-0.0015, 0.0015), length - x); z = g(x + w / 2); lean = r.uniform(-0.0035, 0.0035); q = sub_frame(ID, (x, 0, z), norm((1, 0, -lean)), Y, norm((lean, 0, 1))); foot = 0.045 + r.uniform(-0.012, 0.012); picket(m, q, 0.0, w, foot, height + r.uniform(-0.005, 0.005), r, 0.0005 + r.uniform(0, 0.0012), ear=0.032 if w > 0.12 else 0.0, nails=S if nails else ()); x += w + r.choice((0.002, 0.003, 0.004, 0.004, 0.005, 0.007))
    return m, cols

def cap(m, fr, w, z, mat, lod):
    """New England post cap: lip, small step, pyramid."""
    a = w / 2; b = 0.004 if lod == 0 else 0; m.box(fr, (-a - 0.012, -a - 0.012, z - 0.012), (a + 0.012, a + 0.012, z + 0.022), mat, bev=b, tone=0); m.box(fr, (-a - 0.002, -a - 0.002, z + 0.022), (a + 0.002, a + 0.002, z + 0.034), mat, skip="-z", tone=0); C = [(-a - 0.002, -a - 0.002), (a + 0.002, -a - 0.002), (a + 0.002, a + 0.002), (-a - 0.002, a + 0.002)]
    for i, n in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): p, q = C[i], C[(i + 1) % 4]; m.quad(fr, [(*p, z + 0.034), (*q, z + 0.034), (0, 0, z + 0.034 + a * 0.62)], norm((n[0] * 0.62, n[1] * 0.62, 1)), mat, None, 0)

def boards(m, fr, x0, x1, z0, z1, t, mat, lod, w=0.152, v=0.004):
    """Tongue and groove boards of a white fence: one wall with a V groove at every joint, seen from both sides."""
    n = max(1, round((x1 - x0) / w)); g = (x1 - x0) / n
    for i in range(n):
        a, c = x0 + i * g, x0 + (i + 1) * g; tone = m.r.uniform(-0.35, 0.35)
        for s in (1.0, -1.0):
            y = s * t / 2; m.quad(fr, [(a + v, y, z0), (c - v, y, z0), (c - v, y, z1), (a + v, y, z1)], (0, s, 0), mat, None, tone)
            if lod < 2: m.quad(fr, [(a, y - s * v, z0), (a + v, y, z0), (a + v, y, z1), (a, y - s * v, z1)], norm((-1, s, 0)), mat, None, tone - 0.5); m.quad(fr, [(c - v, y, z0), (c, y - s * v, z0), (c, y - s * v, z1), (c - v, y, z1)], norm((1, s, 0)), mat, None, tone - 0.5)

def white(length=10.0, height=1.83, profile=None, seed=0, lod=0, style="privacy", bay=2.39, end0=True, end1=True):
    """White vinyl fence. privacy: closed panels between 5x5 posts, stepped where the ground rises. picket: 1.07 m high with pointed pickets and gaps."""
    m = Mesh("homes_fence_white", lod, seed); r = random.Random(f"white{seed}"); g = ground(profile); cols = []; V = "p:vinyl"; n = max(1, round(length / bay)); B = length / n; b = 0.004 if lod == 0 else 0
    if style == "picket": height = min(height, 1.07)
    base = [(g(i * B) + g((i + 1) * B)) / 2 for i in range(n)]
    for i in range(n + 1):
        x = i * B + (WP / 2 if i == 0 else -WP / 2 if i == n else 0.0); top = max(base[max(i - 1, 0)], base[min(i, n - 1)]) + height + 0.055
        if (i == 0 and not end0) or (i == n and not end1): continue
        lean = r.uniform(-0.0025, 0.0025); q = sub_frame(ID, (x, 0, g(x)), norm((1, 0, -lean)), Y, norm((lean, 0, 1))); m.box(q, (-WP / 2, -WP / 2, -0.30), (WP / 2, WP / 2, top - g(x)), V, bev=b, skip="-z", tone=0); cap(m, q, WP, top - g(x), V, lod); cols.append(((x - WP / 2, -WP / 2, g(x) - 0.2), (x + WP / 2, WP / 2, top)))
    for i in range(n):
        a, c = i * B + WP / 2 * (2 if i == 0 else 1), (i + 1) * B - WP / 2 * (2 if i == n - 1 else 1); q = (0.0, 0.0, base[i]); fr = (q, X, Y, Z); cols.append(((a, -0.03, base[i] - 0.05), (c, 0.03, base[i] + height)))
        if style == "privacy":
            for z0, z1 in ((0.05, 0.228), (height - 0.178, height)): m.box(fr, (a, -0.0286, z0), (c, 0.0286, z1), V, bev=b, skip="-x+x", tone=r.uniform(-0.2, 0.2))
            boards(m, fr, a, c, 0.228, height - 0.178, 0.022, V, lod)
        else:
            for z0 in (0.13, height - 0.30): m.box(fr, (a, -0.019, z0), (c, 0.019, z0 + 0.089), V, bev=b, skip="-x+x", tone=0)
            k = max(1, round((c - a) / 0.137)); s = (c - a) / k; w = 0.076
            for j in range(k):
                u = a + (j + 0.5) * s; tone = r.uniform(-0.3, 0.3); zt = height - 0.02; O = [(u - w / 2, 0.06), (u + w / 2, 0.06), (u + w / 2, zt - 0.05), (u, zt), (u - w / 2, zt - 0.05)]
                for y, sg in ((-0.0195 - 0.022, -1.0), (-0.0195, 1.0)): m.quad(fr, [(x, y, z) for x, z in O], (0, sg, 0), V, None, tone)
                for e in range(5): (px, pz), (qx, qz) = O[e], O[(e + 1) % 5]; m.quad(fr, [(px, -0.0195 - 0.022, pz), (qx, -0.0195 - 0.022, qz), (qx, -0.0195, qz), (px, -0.0195, pz)], norm((qz - pz, 0, px - qx)), V, None, tone - 0.3)
    return m, cols

def strap(m, fr, L, k="p:metal_black", s=1):
    """Heavy strap hinge: tapered leaf with a spade end, three bolts, knuckle at the origin."""
    m.quad(fr, [(0, 0.0045, -0.024), (s * L, 0.0045, -0.011), (s * L, 0.0045, 0.011), (0, 0.0045, 0.024)], Y, k, None, 0.2); m.quad(fr, [(s * L, 0.0045, -0.011), (s * (L + 0.035), 0.0045, -0.020), (s * (L + 0.062), 0.0045, 0.0), (s * (L + 0.035), 0.0045, 0.020), (s * L, 0.0045, 0.011)], Y, k, None, 0.2)
    for z0, z1, zz in ((-0.024, -0.011, -1), (0.024, 0.011, 1)): m.quad(fr, [(0, 0, z0), (s * L, 0, z1), (s * L, 0.0045, z1), (0, 0.0045, z0)], (0, 0, zz), k, None, -0.4)
    m.lathe(fr, [(0.0, -0.030), (0.009, -0.029), (0.009, 0.029), (0.0, 0.030)], k, 12, tone=0)
    for u in (0.12, 0.45, 0.80): m.lathe(sub_frame(fr, (s * L * u, 0.0045, 0), X, (0, 0, -1), Y), [(0.0095, 0), (0.0085, 0.0035), (0.004, 0.0055), (0, 0.006)], k, 10, tone=-0.3)

def bungee(m, q, lod, L=0.52):
    """Elastic cord that hangs from the lower end of the pull handle, ready to hold the gate. q: frame of the handle (x along the leaf, y away from it, z up)."""
    c = (0.0, 0.022, -0.056); wire = [(0.0019 * math.cos(i * math.pi / 3), 0.0019 * math.sin(i * math.pi / 3)) for i in range(6)]; R = 0.0105; bend = lambda s, o: [(o[0] + R * math.cos(math.radians(a)), o[1], o[2] + s * R * math.sin(math.radians(a))) for a in range(0, 181, 30)]
    H = [(c[0] + R, c[1], c[2] - 0.045), *bend(1, c), (c[0] - R - 0.001, c[1], c[2] - 0.010), (c[0] - R - 0.005, c[1], c[2] - 0.018)]; m.sweep([at(q, p) for p in H], wire, "p:galv", up=turn(q, Y), soft=True, tone=0.2)
    top = (c[0] + R, c[1], c[2] - 0.040); P = lambda t: (top[0] + 0.020 * math.sin(math.pi * t) + 0.012 * t * t, top[1] + 0.006 * math.sin(math.pi * t), top[2] - L * t); n = 16 if lod == 0 else 6; e = 0.0042; m.sweep([at(q, P(i / n)) for i in range(n + 1)], [(e * math.cos(i * math.pi / 4), e * math.sin(i * math.pi / 4)) for i in range(8)], "p:plastic_blue", up=turn(q, Y), soft=True, tone=-0.6)
    if lod == 0:                                             # white thread that winds around the cord
        for ph in (0.0, math.pi): k = 11 * 7; m.sweep([at(q, tuple(a + b for a, b in zip(P(i / k), ((e + 0.0003) * math.cos(i * 2 * math.pi / 7 + ph), (e + 0.0003) * math.sin(i * 2 * math.pi / 7 + ph), 0.0)))) for i in range(k + 1)], [(-0.0007, -0.0004), (0.0007, -0.0004), (0.0007, 0.0006), (-0.0007, 0.0006)], "p:white", up=turn(q, Y), caps=False, tone=0)
    for t, s in ((0.0, 1), (1.0, -1)): p = P(t); m.lathe((at(q, (p[0], p[1], p[2] - (0.030 if s > 0 else 0.0))), *q[1:]), [(0.0, 0.0), (0.0058, 0.0004), (0.0062, 0.005), (0.0056, 0.010), (0.0062, 0.015), (0.0056, 0.020), (0.0062, 0.025), (0.0056, 0.030), (0.0, 0.0305)], "p:galv", 10, tone=-0.5)
    p = P(1.0); o = (p[0] - R, p[1], p[2] - 0.045); m.sweep([at(q, v) for v in ((p[0], p[1], p[2] + 0.004), *bend(-1, o), (o[0] - R - 0.001, o[1], o[2] + 0.010), (o[0] - R - 0.005, o[1], o[2] + 0.018))], wire, "p:galv", up=turn(q, Y), soft=True, tone=0.2)
    for v in ((c[0] - R - 0.005, c[1], c[2] - 0.018), (o[0] - R - 0.005, o[1], o[2] + 0.018)): m.lathe((at(q, v), *q[1:]), [(0.0, -0.007), (0.0028, -0.006), (0.0032, 0.0), (0.0028, 0.007), (0.0, 0.008)], "p:rubber", 8, tone=0)

def gate(style="cedar", width=1.07, height=1.829, seed=0, hand=1, lod=0, cord=False):
    """Posts and what does not move (origin: middle of the opening on the ground), and the leaf with its origin on the hinge pin.
    hand 1: pin at the left (-X), -1: at the right. Opens to -Y. Returns posts, their colliders, leaf, its colliders, place of the pin."""
    P = Mesh("homes_gate_posts", lod, seed); L = Mesh("homes_gate_leaf", lod, seed); r = random.Random(f"gate{seed}"); s = 1 if hand > 0 else -1; bv = 0.004 if lod == 0 else 0; c0, c1 = [], []; a = width / 2; gap = 0.012; pin = (-s * (a - 0.004), -RD - 0.014 if style == "cedar" else -WP / 2 - 0.014, 0.0); W = width - 2 * gap; x = lambda u: s * u + s * (gap - 0.004); foot = 0.05
    B = lambda m, fr, u0, u1, y0, y1, z0, z1, *k: wood(m, fr, (min(u0, u1), y0, z0), (max(u0, u1), y1, z1), *k)
    y = 0.014 + (RD if style == "cedar" else 0.025)          # back of the pickets (white: middle of the leaf) in the frame of the leaf. The yard sides of leaf and posts lie in one plane, 14 mm behind it runs the pin
    if style == "cedar":
        for sx in (-1, 1): B(P, ID, sx * a, sx * (a + PD), -RD, PD - RD, -0.30, height + 0.03, "z", r, bv, "-z"); c0.append(((min(sx * a, sx * (a + PD)), -RD, -0.2), (max(sx * a, sx * (a + PD)), PD - RD, height)))
        fr = (ID[0], X, Y, Z); R = (0.155, height - 0.274)
        for z in R: B(L, fr, x(0.0), x(W), y - RD, y, z, z + PD, "x", r, bv)
        for u in (0.0, W - PD): B(L, fr, x(u), x(u + PD), y - RD, y, R[0] + PD, R[1], "z", r, bv, "-z+z")
        p, q = (x(PD), R[0] + PD + 0.02), (x(W - PD), R[1] - 0.02); d = norm((q[0] - p[0], 0, q[1] - p[1])); D = math.dist(p, q); up = (-d[2] * s, 0, d[0] * s); f = sub_frame(fr, (p[0], y - RD / 2 - 0.0005, p[1]), d, Y, up if up[2] > 0 else tuple(-k for k in up)); wood(L, f, (0.02, -RD / 2, -0.0445), (D - 0.02, RD / 2, 0.0445), "x", r, bv)      # brace runs from the lower hinge corner up to the latch
        n = max(1, round(W / 0.143)); w = W / n
        for i in range(n): u0, u1 = sorted((x(i * w + 0.0015), x((i + 1) * w - 0.0015))); picket(L, fr, u0, u1, foot + r.uniform(-0.004, 0.004), height + r.uniform(-0.004, 0.004), r, y, nails=(0.20, 1.60))
        k = "p:metal_black"; hz = (R[0] + 0.045, R[1] + 0.045); back = y - RD
    else:
        V = "p:vinyl"
        for sx in (-1, 1): f = ((sx * (a + WP / 2), 0, 0), X, Y, Z); P.box(f, (-WP / 2, -WP / 2, -0.30), (WP / 2, WP / 2, height + 0.055), V, bev=bv, skip="-z", tone=0); cap(P, f, WP, height + 0.055, V, lod); c0.append(((sx * (a + WP / 2) - WP / 2, -WP / 2, -0.2), (sx * (a + WP / 2) + WP / 2, WP / 2, height + 0.1)))
        fr = (ID[0], X, Y, Z); t = 0.025; bx = lambda u0, u1, z0, z1, d=t, sk="": L.box(fr, (min(x(u0), x(u1)), y - d, z0), (max(x(u0), x(u1)), y + d, z1), V, bev=bv, skip=sk, tone=0)
        for u in (0.0, W - 0.09): bx(u, u + 0.09, foot, height)
        for z0, z1 in ((foot + 0.02, foot + 0.16), (height - 0.16, height - 0.02)): bx(0.09, W - 0.09, z0, z1, t - 0.002, "-x+x")
        f0, f1 = sorted((x(0.09), x(W - 0.09))); boards(L, (at(fr, (0, y, 0)), X, Y, Z), f0, f1, foot + 0.16, height - 0.16, 0.022, V, lod); k = "p:metal_black"; hz = (foot + 0.24, height - 0.30); back = y - t
    for z in hz:                                             # hinges on the yard side, their pins are the axis
        q = ((0.0, back, z), X, (0.0, -1.0, 0.0), Z); strap(L, q, min(0.32, W * 0.34), k, s); e = P; b0, b1 = sorted((pin[0], pin[0] - s * 0.075)); e.box(ID, (b0, pin[1] + back - 0.005, z - 0.045), (b1, pin[1] + back, z + 0.045), k, bev=0.001 if lod == 0 else 0, tone=0.1)
        for dz in (-0.028, 0.028): e.lathe(((pin[0] - s * 0.045, pin[1] + back - 0.005, z + dz), X, Z, (0.0, -1.0, 0.0)), [(0.0085, 0), (0.0075, 0.0035), (0, 0.005)], k, 10, tone=-0.3)
    zl = 1.02; u = x(W); q = ((u - s * 0.045, back, zl), X, (0.0, -1.0, 0.0), Z); L.box(q, (-0.026, 0, -0.085), (0.026, 0.004, 0.085), k, bev=0.001, tone=0.2); L.sweep([at(q, p) for p in ((0, 0.004, -0.060), (0, 0.040, -0.052), (0, 0.046, 0.0), (0, 0.040, 0.052), (0, 0.004, 0.060))], [(0.007 * math.cos(i * math.pi / 4), 0.007 * math.sin(i * math.pi / 4)) for i in range(8)], k, up=X, soft=True, tone=0)
    if cord: bungee(L, q, lod)
    L.box(q, (min(-s * 0.02, s * 0.085), 0.005, 0.072), (max(-s * 0.02, s * 0.085), 0.011, 0.086), k, bev=0.001, tone=0.3); L.box(((u - s * 0.045, y + (T if style == "cedar" else 0.025), zl), X, Y, Z), (-0.022, 0, -0.07), (0.022, 0.005, 0.07), k, bev=0.001, tone=0.2); L.lathe(((u - s * 0.045, y + (T if style == "cedar" else 0.025) + 0.005, zl + 0.02), X, (0, 0, -1), Y), [(0.012, 0), (0.012, 0.012), (0.019, 0.016), (0.019, 0.020), (0, 0.023)], k, 14, tone=0)
    P.box(((s * a, pin[1] + back, zl + 0.079), X, (0.0, -1.0, 0.0), Z), (min(0, s * 0.05), 0, -0.03), (max(0, s * 0.05), 0.004, 0.03), k, bev=0.001, tone=0.1); P.box(((s * a, pin[1] + back, zl + 0.079), X, (0.0, -1.0, 0.0), Z), (min(s * 0.012, s * 0.02), 0.004, -0.02), (max(s * 0.012, s * 0.02), 0.022, 0.016), k, tone=0)      # catch
    lo, hi = sorted((x(0), x(W))); c1.append(((lo, y - 0.04, foot), (hi, y + 0.025, height))); return P, c0, L, c1, pin

def slab(m, x0, x1, y0, y1, z, mat, lod, off):
    """One poured slab: broom finish, tooled edges, sides 10 cm deep. z(y): height."""
    b = 0.010 if lod == 0 else 0.0; uv = lambda x, y: (x + off[0], y + off[1]); a, c, e, f = x0 + b, x1 - b, y0 + b, y1 - b; ze, zf = z(e), z(f); n = norm((0, -(zf - ze), f - e))
    m.face([(a, e, ze), (c, e, ze), (c, f, zf), (a, f, zf)], n, mat, [uv(a, e), uv(c, e), uv(c, f), uv(a, f)]); O = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; I = [(a, e), (c, e), (c, f), (a, f)]
    for i, k in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        j = (i + 1) % 4; P = [(*O[i], z(O[i][1]) - b * 0.8), (*O[j], z(O[j][1]) - b * 0.8)]
        if b: m.face([P[0], P[1], (*I[j], z(I[j][1])), (*I[i], z(I[i][1]))], [(k[0] * 0.7, k[1] * 0.7, 0.7)] * 2 + [(0, 0, 1)] * 2, mat, [uv(*O[i]), uv(*O[j]), uv(*I[j]), uv(*I[i])])
        m.face([(*O[i], P[0][2] - 0.10), (*O[j], P[1][2] - 0.10), P[1], P[0]], (*k, 0), mat, [(uv(*O[i])[0] + uv(*O[i])[1], -0.1), (uv(*O[j])[0] + uv(*O[j])[1], -0.1), (uv(*O[j])[0] + uv(*O[j])[1], 0), (uv(*O[i])[0] + uv(*O[i])[1], 0)])

def paving(width=3.0, profile=None, bay=2.4, across=1, seed=0, lod=0, kind="drive"):
    """Driveway or walk from the origin to -Y. profile: [[distance, height], ...] relative to the origin. Joints 7 mm, every slab another tone and up to 3 mm out of level."""
    m = Mesh("homes_paving", lod, seed); r = random.Random(f"paving{seed}"); g = ground(profile); L = max(p[0] for p in profile); n = max(1, round(L / bay)); cols = []; J = 0.0035
    cuts = sorted({round(i * L / n, 4) for i in range(n + 1)} | {p[0] for p in profile if 0 < p[0] < L and min(abs(p[0] - i * L / n) for i in range(n + 1)) > 0.6})
    for a, c in zip(cuts, cuts[1:]):
        for k in range(across):
            x0 = -width / 2 + k * width / across; dz = r.uniform(-0.0015, 0.0015); slab(m, x0 + J, x0 + width / across - J, -c + J, -a - J, lambda y, dz=dz: g(-y) + dz, r.choices(("homes_conc", "homes_conc_b", "homes_conc_c"), (5, 3, 2))[0], lod, (r.uniform(0, 1.2), r.uniform(0, 1.2)))
        z0, z1 = sorted((g(a), g(c))); cols.append(((-width / 2, -c, z0 - 0.15), (width / 2, -a, (z0 + z1) / 2)))
    m.face([(-width / 2 + 0.01, -L + 0.01, g(L) - 0.016), (width / 2 - 0.01, -L + 0.01, g(L) - 0.016), (width / 2 - 0.01, -0.01, g(0) - 0.016), (-width / 2 + 0.01, -0.01, g(0) - 0.016)], Z, "p:seam") if len(profile) < 3 else None
    return m, cols
