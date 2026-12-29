"""What nobody put there on purpose. All static on z 0 unless it says prop.
kind: weeds (in a joint: length along X, n clumps, wide = how far they creep, tall = height), ants (hill in a joint with a trail along X), grit (n small stones in w x d), stone (prop, size in metres), seed (hulls and seed under the feeder, radius r), web (orb web standing in the X-Z plane, middle at the origin, w = width; put its left side on something),
branch (prop: limb broken in the storm, dry leaves), hole (heap round the hole of the dog), paper_flag (prop), sleeve (prop: newspaper in its plastic bag), sawdust, spill (earth on a hard floor), wet, rust_ring, dropping (flat pictures), feather (prop), pad (carries a thing that lies in a mulch bed: collider w x d with its top at z 0, a few chips)."""
import math
import numpy as np
import hl
from out_kit import RAD, assembler, noise, np_mesh, turned
META = {"id": "out_bits", "size": [1.0, 0.14, 0.07], "room": "ext_yard"}

def weeds(k, length=1.0, n=7, wide=0.05, tall=0.06, **_):
    r = k.r; tufts, low = {"^grass_a": [], "^grass_b": [], "^dandelion": [], "^plantain": []}, []; x = -length / 2
    groups = sorted(r.uniform(-length / 2, length / 2) for _i in range(max(2, int(n) // 3)))          # they stand in groups with bare joint between
    for i in range(int(n)):
        c = groups[int(r.random() ** 1.6 * len(groups))]; x = max(-length / 2, min(length / 2, c + r.gauss(0, 0.07))); h = tall * r.uniform(0.45, 1.15); t = r.random(); y = r.uniform(-0.003, 0.003)
        if t < 0.46: a = r.uniform(0, 180); tufts["^grass_a" if r.random() < 0.5 else "^grass_b"] += [(x, y, -0.003, h, a, r.uniform(-14, 14)), (x + 0.003, y, -0.003, h * r.uniform(0.7, 1.0), a + r.uniform(50, 110), r.uniform(-18, 18))]
        elif t < 0.80: low.append(("^spurge" if r.random() < 0.6 else "^crab", x, y, r.uniform(1.2, 2.3) * wide))
        else:
            c = "^dandelion" if r.random() < 0.6 else "^plantain"; m = r.randint(5, 8); a0 = r.uniform(0, 360); tufts[c] += [(x, y, -0.002, tall * r.uniform(0.8, 1.35), a0 + 360 * j / m + r.uniform(-16, 16), -r.uniform(52, 80)) for j in range(m)]
    for i, (c, x, y, w) in enumerate(low): k.lay(c, (x, y, 0.0028 + 0.0004 * (i % 5)), r.uniform(0, 360), w=w, nx=4, ny=4, up=lambda X, Y, w=w: 0.10 * w * np.clip(1 - (X * X + Y * Y) / (0.25 * w * w), 0, 1) * 0.35)
    for c, s in tufts.items():
        if s: k.cards(c, s)
    k.static()

def ants(k, length=0.9, **_):
    r = k.r; A = [(0.0, 0.0, 0.046, 0.013), (0.062, 0.012, 0.028, 0.008), (-0.051, -0.006, 0.019, 0.005)]
    for x, y, R, h in A:          # crater of loose grains: rim at a third of the radius, hole in the middle
        n, m = 26, 8; q = np.linspace(0, 1, m + 1); a = np.arange(n) / n * 2 * math.pi; g, t = (v.ravel() for v in np.meshgrid(q, a, indexing="ij")); P = np.stack([x + R * g * np.cos(t) * (1 + 0.10 * np.sin(3 * t)), y + R * g * np.sin(t) * (1 + 0.08 * np.cos(2 * t)), np.interp(g, [0, 0.10, 0.30, 0.55, 1], [0.15, 0.30, 1.0, 0.55, 0.0]) * h], 1); P[:, 2] += 0.0010 * noise(P, 420, 5) * (g < 0.96); F = [[j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n] for j in range(m) for i in range(n)]; k.keep(np_mesh("p", P, F, [(P[v][0], P[v][1]) for f in F for v in f], None, angle=80), "#ant_sand", dens=0.0); k.cyl("#dull_black", R * 0.085, 0.0006, (x, y, h * 0.24), n=8, bev=0)
    for _i in range(70): a = r.uniform(0, 6.28); d = 0.030 + abs(r.gauss(0, 0.045)); q = r.uniform(0.0007, 0.0016); k.box("#ant_sand", (q * 2, q * 1.6, q * 1.4), (d * math.cos(a) * 1.5, d * math.sin(a), q * 0.7), (0, 0, r.uniform(0, 90)), bev=0)
    for i in range(16):          # pavement ants 3.5 mm: three beads, most of them on the trail along the joint, both ways
        x = r.uniform(0.05, length) if i < 11 else r.uniform(-0.06, 0.07); y = 0.006 * math.sin(x * 14) + r.gauss(0, 0.004 if i < 11 else 0.03); a = (0 if r.random() < 0.55 else 180) + r.gauss(0, 24); z = 0.0011 + (0.010 * max(0, 1 - math.hypot(x, y) / 0.046)); M = turned(0, 0, a, (x, y, z)); i0 = len(k.parts)
        for u, s in ((-0.0011, 0.00068), (0.0, 0.00042), (0.0011, 0.00052)): k.sphere("#dull_black", s, (u, 0, 0), n=6, scale=(1.35, 1, 0.9))
        k.turn(M, i0)
    k.static()

def grit(k, w=1.0, d=0.12, n=26, big=0.012, **_):
    """Gravel that rolled out of a bed or lies at the edge of the drive."""
    r = k.r
    for i in range(int(n)): s = big * (0.30 + 0.75 * r.random() ** 2.2); x, y = (r.random() - 0.5) * w, (abs(r.gauss(0, 0.33)) - 0.5) * d; k.lump(("#dull_grey", "#beech_dry", "ash", "#ant_sand")[i % 4] if i % 5 else "aged_white", (s, s * r.uniform(0.6, 0.95), s * r.uniform(0.45, 0.7)), (x, max(min(y, d / 2), -d / 2), s * 0.24), (0, 0, r.uniform(0, 360)), n=6, rough=0.30)
    k.static()

def stone(k, size=0.045, tone=0, **_):
    k.lump(("#dull_grey", "#beech_dry", "@out_cast")[int(tone) % 3], (size, size * k.r.uniform(0.68, 0.90), size * k.r.uniform(0.45, 0.62)), n=14, rough=0.20, freq=1.4); k.done(round(max(0.004, 2500 * 0.30 * size ** 3), 4), "stone", "stone", rest="lie", collider="hull")

def seed(k, r=0.42, n=150, **_):
    q = k.r; k.lay("%under_feeder", (0, 0, 0.0), 40, w=2.1 * r); P, F, UV = [], [], []
    for i in range(int(n)):          # sunflower hulls 11 mm and millet, thin flat bits; drawn from both sides
        a = q.uniform(0, 6.283); d = r * (0.12 + 0.88 * q.random() ** 0.8) * (1 + 0.25 * math.cos(a - 0.4)); big = q.random() < 0.6; L = q.uniform(0.0085, 0.0125) if big else q.uniform(0.0022, 0.0032); w = L * (0.42 if big else 0.8); t = q.uniform(0, 3.14); c, s = math.cos(t), math.sin(t); x, y, z = d * math.cos(a), d * math.sin(a), 0.0016 + q.random() * 0.004; b = len(P); lift = q.uniform(0.0004, 0.0024)
        for u, v, e in ((-L / 2, 0, 0), (0, -w / 2, lift), (L / 2, 0, 0.0002), (0, w / 2, lift * 0.6)): P.append((x + u * c - v * s, y + u * s + v * c, z + e))
        P += P[b:b + 4]; F += [[b, b + 1, b + 2, b + 3], [b + 7, b + 6, b + 5, b + 4]]; o = 0.10 * q.random(), 0.10 * q.random(); Q = [(o[0], o[1]), (o[0] + 0.0012, o[1]), (o[0] + 0.0012, o[1] + 0.0012), (o[0], o[1] + 0.0012)]; UV += Q + Q
    k.keep(np_mesh("p", P, F, UV, None, angle=20), "#seedmix", dens=0.0); k.static()

def web(k, w=0.30, sag=0.006, spider=True, **_):
    k.stick("&web", (0, 0, 0), w=w, nx=6, ny=6, fn=lambda P: P + np.stack([0 * P[:, 0], sag * np.clip(1 - (P[:, 0] ** 2 + P[:, 2] ** 2) / (0.25 * w * w), 0, 1), 0 * P[:, 0]], 1))
    if not spider: return k.static()
    s = w / 0.30; i0 = len(k.parts); k.sphere("#beech_dry", 0.0032, (0, 0.0030, 0), n=8, scale=(0.8, 0.8, 1.2)); k.sphere("#dull_black", 0.0019, (0, 0.0028, -0.0050), n=8); [k.tube("#dull_black", [(0, 0.0030, -0.0035), (sx * 0.006, 0.0062, -0.0035 + dz), (sx * 0.0115, 0.0008, -0.0035 + 2.1 * dz)], 0.00028, 4) for sx in (-1, 1) for dz in (0.0040, 0.0014, -0.0016, -0.0046)]          # the spider sits in the middle, head down
    k.turn(turned(0, 8, 0, (0.008 * s, 0.0, 0.024 * s)), i0); k.static()

def branch(k, length=1.15, **_):
    m = "@green_twig_oak"; r = k.r; P = [(0, 0, 0)]; a = 0.0
    for i in range(9): a += r.gauss(0, 0.13); P.append((P[-1][0] + length / 9 * math.cos(a), P[-1][1] + length / 9 * math.sin(a), 0.012 * math.sin(i * 1.3)))
    rad = lambda t: 0.017 * (1 - 0.72 * t); k.tube(m, P, 1.0, 9, scale=[rad(i / 9) for i in range(10)], dens=0.7); k.lathe("#beech_dry", [(0, 0.0), (0.016, 0.0), (0.012, 0.012), (0.0085, 0.030), (0.004, 0.047), (0, 0.052)], (0, 0, 0), (0, -90, 0), n=7); leaf = []          # torn, pale wood at the break
    for i, s in ((2, 1), (3, -1), (5, 1), (6, -1), (7, 1), (8, -1)):
        b = math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]) + s * r.uniform(0.6, 1.0); L = length * r.uniform(0.16, 0.36) * (1 - 0.05 * i); up = r.uniform(-0.05, 0.45); Q = [P[i]]
        for j in range(4): b += r.gauss(0, 0.16); Q.append((Q[-1][0] + L / 4 * math.cos(b), Q[-1][1] + L / 4 * math.sin(b), Q[-1][2] + L / 4 * up)); up *= 0.7
        q = rad(i / 9) * 0.55; k.tube(m, Q, 1.0, 6, scale=[q * (1 - 0.17 * j) for j in range(5)], dens=0.7); leaf += [(Q[-1], b), (Q[3], b + 0.7), (Q[2], b - 0.8)]
    k.cards("^plantain", [(p[0], p[1], p[2], r.uniform(0.07, 0.12), math.degrees(b) - 90 + r.uniform(-30, 30), -r.uniform(62, 110)) for p, b in leaf]); k.col((length, 0.030, 0.030), (length / 2, float(np.mean([p[1] for p in P])), 0.0)); k.centre(); k.done(0.85, "wood", "fallen branch", rest="lie", collider="hull")

def hole(k, r=0.24, **_):
    """Biscuit dug here: dark bottom level with the soil, the earth thrown out behind (+Y) and a low rim in front."""
    n, m = 40, 12; q = np.linspace(0, 1.75, m + 1); a = np.arange(n) / n * 2 * math.pi; g, t = (v.ravel() for v in np.meshgrid(q, a, indexing="ij")); back = 0.5 + 0.5 * np.sin(t); h = np.interp(g, [0, 0.55, 0.86, 1.05, 1.30, 1.75], [0.0015, 0.002, 0.40, 1.0, 0.55, 0.0]) * (0.016 + 0.058 * back ** 2); P = np.stack([r * g * np.cos(t) * (1 + 0.05 * np.sin(3 * t)), r * g * np.sin(t) * (0.86 + 0.34 * back * (g > 1)), h], 1); P[:, 2] = np.where(g > 1.7, -0.012, np.maximum(P[:, 2] + (0.0065 * noise(P, 34, 7) + 0.003 * noise(P, 95, 8)) * np.clip(g - 0.4, 0, 1), 0.0012)); F = [[j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n] for j in range(m) for i in range(n)]
    k.keep(np_mesh("p", P, F, [(P[v][0], P[v][1]) for f in F for v in f], None, angle=80), "@liv_soil", dens=0.0); s = k.r
    for _i in range(30): b = s.uniform(-0.3, 3.4); d = r * s.uniform(1.2, 2.3); w = s.uniform(0.008, 0.026); k.lump("@liv_soil", (w, w * 0.8, w * 0.65), (d * math.cos(b), d * math.sin(b), w * 0.26), (0, 0, s.uniform(0, 360)), n=6)
    k.static()

def paper_flag(k, **_):
    # paper 15 x 10 cm on a stick of 27 cm, run over once, a corner turned up
    k.rod("ash", (0, -0.150, 0.0022), (0, 0.120, 0.0022), 0.0021, 7, mode="fit", turn=True); up = lambda x, y: 0.0030 + 0.0035 * np.sin(x * 52 + 1) * np.clip((x + 0.075) / 0.05, 0, 1) + 0.030 * np.clip((x - 0.030) / 0.045, 0, 1) ** 2 * np.clip((y + 0.010) / 0.06, 0, 1) + 0.0018 * np.sin(y * 70)
    k.lay("#paper_flag", (0.0752, 0.064, 0.0009), nx=14, ny=8, up=up); k.back(); k.done(0.006, "paper", "paper flag", collider="box")

def sleeve(k, **_):
    """The Ashby Falls Courier rolled to 33 cm, in a clear bag that is longer than the paper: its empty end lies flat and twisted."""
    R = 0.030; n = 30; L = 0.330; flat = 0.86; ring = lambda r, x, sq=flat, sh=0.0: [(x, r * (1.08 if sq < 1 else 1) * math.cos(a) + sh, r * sq * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n))]
    k.wrap("newspaper", R, L, (0, 0, -L / 2), -180, 180, 30, 1)
    for s in (-1, 1): k.lathe("newspaper", [(R, s * L / 2), (R * 0.80, s * (L / 2 - 0.0015)), (R * 0.62, s * L / 2), (R * 0.42, s * (L / 2 - 0.002)), (R * 0.22, s * (L / 2 - 0.0005)), (0, s * (L / 2 - 0.004))], n=24, dens=0.4)
    k.cyl("newspaper", R * 0.98, L - 0.012, (0, 0, 0), n=18, origin="center", dens=0.45); k.turn(turned(0, 90, 0)); k.bend(lambda P: P * [1, 1.08, flat], len(k.parts), 60)
    T = [(-L / 2 - 0.004, R * 0.35, flat, 0), (-L / 2 - 0.001, R * 1.03, flat, 0), (-0.05, R * 1.045, flat, 0), (0.07, R * 1.04, flat, 0), (L / 2 + 0.002, R * 1.05, flat, 0)]; S = [ring(r, x, q, sh) for x, r, q, sh in T]; low = -R * flat * 1.045
    for i, (x, w, h, sh) in enumerate(((L / 2 + 0.022, 0.036, 0.013, 0.004), (L / 2 + 0.050, 0.046, 0.0060, 0.012), (L / 2 + 0.085, 0.054, 0.0035, 0.024), (L / 2 + 0.118, 0.050, 0.0045, 0.033))): S.append([(x + 0.006 * math.sin(3 * a), w * math.cos(a) + sh, low + h + 0.0005 + h * math.sin(a) + 0.0016 * math.sin(4 * a + i) * (h < 0.01)) for a in (2 * math.pi * j / n for j in range(n))])
    k.loft("@dt_film", S, caps=False, angle=70, dens=0.0); k.done(0.30, "paper", "newspaper in a bag", rest="drop", collider="hull", friction=0.5)

def pad(k, w=0.40, d=0.40, n=9, **_):
    """Mulch pressed down under a thing that lies in a bed. The beds have no collider of their own, the plane of the lawn lies 45 mm lower: this one carries. A few loose chips show where it is, the box is not seen. Origin = top of the mulch."""
    r = k.r
    for i in range(int(n)): L = r.uniform(0.022, 0.048); k.box(("#beech_dry", "#clay_old", "#grey_wood")[i % 3], (L, L * r.uniform(0.28, 0.45), 0.0045), (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), 0.0024), (r.uniform(-4, 4), 0, r.uniform(0, 180)), bev=0.0008)
    k.col((w, d, 0.045), (0, 0, -0.0225)); k.static()

def flat(what, sheet="%"):
    def fn(k, w=None, **_): k.lay(sheet + what, w=w, nx=4, ny=4); k.static()
    return fn

def feather(k, **_):
    """Of a mourning dove: 12 cm, the quill touches the ground, the tip stands off."""
    up = lambda x, y: 0.0016 + 0.013 * np.clip((x + 0.02) / 0.08, 0, 1) ** 2; k.lay("^feather", nx=8, ny=2, up=up); k.done(0.001, "paper", "feather", collider="box")

build = assembler({"weeds": weeds, "ants": ants, "grit": grit, "stone": stone, "seed": seed, "web": web, "branch": branch, "hole": hole, "paper_flag": paper_flag, "sleeve": sleeve, "sawdust": flat("sawdust"), "spill": flat("soil_spill"), "wet": flat("wet"), "rust_ring": flat("rust_ring"), "dropping": flat("dropping"), "feather": feather, "pad": pad})
