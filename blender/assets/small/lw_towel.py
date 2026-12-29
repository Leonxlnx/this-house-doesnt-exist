"""Damp terry that somebody used this morning. kind:
over: a towel over an edge (glass of a shower, rim of a tub). Origin = middle of the top of the edge, the edge runs along X. gap = thickness of the edge, front / back = how far it hangs down on -Y / +Y, w = width, askew = metres that one side hangs lower.
end: a small towel thrown over the end of a counter: `top` metres lie on the stone, `hang` metres hang down. Origin = middle of the upper edge, the edge runs along X, the counter is at +Y, the air at -Y. Place it square to the edge, the crookedness is askew.
heap: dropped on the floor or in the tub (size 1 = bath towel, 0.72 x 0.46; 0.5 = hand towel), fall 0 or 1 = two simulated falls. Origin on the floor under the middle.
mat: bath mat 0.80 x 0.50, a foot has pushed it: one ridge across it, ridge = its height. Origin on the floor under the middle.
robe: white waffle robe on a hook, origin = where its loop rests, front -Y, the wall is 5 cm behind it; slim < 1: folded closer together (0.46 m wide at 1).
cell: "@fam_terry_sand", "@fam_terry_blue", "@lw_terry_teal", "@k_terry". Props; the towel over the edge is a saddle of three boxes, it stays by itself and comes off when it is pulled."""
import math
import numpy as np
import hl
from lw_bottles import Kit, assembler
from garment_small_home_common import cloth, shape
META = {"id": "lw_towel", "size": [0.70, 0.12, 0.62], "room": "f2_primary_bath"}
S = lambda q: q * q * (3 - 2 * q)                                # soft step for 0..1

def over(k, cell="@fam_terry_sand", gap=0.012, front=0.60, back=0.46, w=0.66, askew=0.05, t=0.0060, **_):
    r = k.r; ph = [r.uniform(0, 6.28) for _ in range(6)]; lam = r.uniform(0.15, 0.19); rc = min(gap / 2, 0.014); c = t / 2 + 0.0012; NX, ND, NA = 24, 9, 5; sec = []
    for i in range(NX + 1):
        u = 2 * i / NX - 1; x = u * w / 2; thin = 1.0 if 0 < i < NX else 0.0; path = []                      # middle line of the cloth: (y, z, normal y, normal z, depth below the edge)
        F, B = front + askew * u + 0.008 * math.sin(3.1 * u + ph[0]), back - askew * 0.7 * u + 0.008 * math.sin(2.7 * u + ph[1])
        for j in range(ND): e = F - (F - rc) * j / ND; path.append((-(gap / 2 + c), -e, -1.0, 0.0, e))
        for j in range(NA + 1): a = math.pi / 2 * j / NA; path.append((-(gap / 2 - rc) - (rc + c) * math.cos(a), -rc + (rc + c) * math.sin(a), -math.cos(a), math.sin(a), 0.0))
        for j in range(NA + 1): a = math.pi / 2 * (1 - j / NA); path.append(((gap / 2 - rc) + (rc + c) * math.cos(a), -rc + (rc + c) * math.sin(a), math.cos(a), math.sin(a), 0.0))
        for j in range(ND): e = rc + (B - rc) * (j + 1) / ND; path.append((gap / 2 + c, -e, 1.0, 0.0, e))
        out, ins = [], []
        for n, (y, z, ny, nz, e) in enumerate(path):
            q = S(min(1.0, e / 0.30)); f = q * (0.017 * (0.5 + 0.5 * math.sin(2 * math.pi * x / lam + ph[2] + 0.7 * math.sin(9 * u + ph[3]))) + 0.007 * (0.5 + 0.5 * math.sin(2 * math.pi * x / (lam * 0.43) + ph[4] + (1.9 if ny > 0 else 0)))); hem = 1.35 if n in (0, len(path) - 1) else 1.0          # folds only grow away from the edge, never into it
            X = x * (0.93 + 0.07 * S(min(1.0, e / 0.45))) + 0.004 * math.sin(e * 14 + ph[5]) * q; h = t / 2 * hem * thin; yy = y + ny * f; out.append((X, yy + ny * h, z + nz * h)); ins.append((X, yy - ny * h, z - nz * h))
        sec.append(out + ins[::-1])
    k.loft(cell, sec, caps=False, angle=80, dens=0.4); k.col((w * 0.92, gap + 2 * t + 0.016, 0.0070), (0, 0, 0.0035 + 0.0002)); d = 0.0080
    for s, L in ((-1, front), (1, back)): k.col((w * 0.92, d, L - 0.035), (0, s * (gap / 2 + 0.0070 + d / 2), -(L - 0.035) / 2 - 0.0005))
    k.join(rest=None, com=(0, 0, -0.45 * min(front, back))); k.ctx.hs(k.root, {"prop": True, "mass": round(1.9 * w * (front + back) * 0.5, 2), "mat": "fabric", "collider": "compound", "friction": 1.2, "name": "damp towel", "com": [0, 0, round(-0.45 * min(front, back), 4)]})

def end(k, cell="@fam_terry_blue", top=0.160, hang=0.270, w=0.205, askew=0.018, t=0.0085, name="hand towel", **_):
    """Folded once along its length (two layers, 8.5 mm). The cloth keeps 0.8 mm off the stone, its folds only rise away from it. Lies by itself: its middle of mass is 2 to 3 cm behind the edge."""
    r = k.r; ph = [r.uniform(0, 6.28) for _ in range(6)]; c = t / 2 + 0.0008; re = 0.0040; NX, NH, NA, NT = 16, 9, 4, 8; lam = w * r.uniform(0.40, 0.52); sec = []
    for i in range(NX + 1):
        u = 2 * i / NX - 1; x = u * w / 2; thin = 1.0 if 0 < i < NX else 0.0; H, T = hang + askew * u + 0.005 * math.sin(2.9 * u + ph[0]), top - 0.8 * askew * u + 0.007 * math.sin(3.3 * u + ph[1]); path = []          # (y, z, normal y, normal z, way from the edge, on the stone?)
        for j in range(NH): e = H - (H - re) * j / NH; path.append((-c, -e, -1.0, 0.0, e, 0))
        for j in range(NA + 1): a = math.pi / 2 * j / NA; path.append((re - (re + c) * math.cos(a), -re + (re + c) * math.sin(a), -math.cos(a), math.sin(a), 0.0, 0))
        for j in range(NT): e = re + (T - re) * (j + 1) / NT; path.append((e, c, 0.0, 1.0, e, 1))
        out, ins = [], []
        for n, (y, z, ny, nz, e, on) in enumerate(path):
            q = S(min(1.0, e / 0.16)); f = q * (0.010 * (0.5 + 0.5 * math.sin(2 * math.pi * x / lam + ph[2 + on] + 5 * e * on)) + 0.004 * (0.5 + 0.5 * math.sin(2 * math.pi * x / (lam * 0.45) + ph[4 + on]))) * (0.7 if on else 1.0); h = t / 2 * (1.15 if n in (0, len(path) - 1) else 1.0) * thin; f = f + (h - t / 2 if h > t / 2 else 0.0)
            X = x * (0.94 + 0.06 * S(min(1.0, e / 0.20))) + 0.003 * math.sin(e * 17 + ph[5]) * q; yy, zz = y + ny * f, z + nz * f; out.append((X, yy + ny * h, zz + nz * h)); ins.append((X, yy - ny * h, zz - nz * h))
        sec.append(out + ins[::-1])
    k.loft(cell, sec, caps=False, angle=80, dens=0.4); d = 0.0085; k.col((w * 0.92, top - 0.002, d), (0, (top - 0.012) / 2 - 0.0050, 0.0003 + d / 2)); L = hang - 0.012; k.col((w * 0.92, d, L + 0.0088), (0, -0.0015 - d / 2, (0.0088 - L) / 2)); m = (0, round((top * top / 2 - hang * 0.007) / (top + hang), 4), round(-hang * hang / 2 / (top + hang), 4))
    k.join(rest=None, com=m); k.ctx.hs(k.root, {"prop": True, "mass": round(1.15 * w * (top + hang) * 1.6, 3), "mat": "fabric", "collider": "compound", "friction": 1.2, "name": name, "com": list(m)})

def heap(k, cell="@lw_terry_teal", size=1.0, fall=0, **_):
    d = shape(f"throw_{fall % 2}"); s = (0.61 if fall % 2 == 0 else 0.62) * size; o = cloth({**d, "co": d["co"] * s, "uv": d["uv"] * s}, "towel", k.ctx.mat(cell[1:]), int(2600 * max(0.6, size)), 0.0048, squash=0.92); k.keep(o, cell, dens=0.4); k.middle(); k.done(round(0.85 * size ** 2, 2), "fabric", "damp towel", collider="hull", friction=1.0)

def mat(k, cell="@k_terry", w=0.80, d=0.50, ridge=0.040, **_):
    """Tufted cotton, 13 mm. The ridge runs across the mat a little out of the square, where the heel pushed; that end is shorter by the cloth in the ridge."""
    r = k.r; t = 0.0130; x0, sk = r.uniform(0.10, 0.18), r.uniform(0.10, 0.26); ph = r.uniform(0, 6.28); X = sorted(set([round(-w / 2 + w * i / 14, 4) for i in range(15)] + [round(x0 + 0.018 * i, 4) for i in range(-5, 6)])); sec = []; bump = lambda x, y: ridge * (1 - 0.45 * (y / d + 0.5)) * math.exp(-((x - x0 - sk * y) / 0.034) ** 2)
    for i, x in enumerate(X):
        e = min(1.0, (w / 2 - abs(x)) / 0.020); D = d - 0.030 * (1 - math.sqrt(max(0.0, 1 - (1 - e) ** 2))); ring = []; Y = [-0.5 + j / 10 for j in range(11)]; h = t * (0.45 + 0.55 * math.sqrt(max(0.0, 1 - (1 - e) ** 2)))
        push = -0.55 * ridge * (0.5 + 0.5 * math.tanh((x - x0) / 0.03)); edge = 0.004 * math.sin(x * 9 + ph)
        for y in Y: yy = y * D + edge; ring.append((x + push, yy, bump(x, yy) + (0.0006 if abs(y) < 0.5 else h * 0.35)))
        for y in Y[::-1]: yy = y * D + edge; ring.append((x + push, yy, bump(x, yy) + (h + 0.0008 * math.sin(x * 60 + yy * 47) if abs(y) < 0.5 else h * 0.75)))
        sec.append(ring)
    k.loft(cell, sec, angle=65, dens=0.35); k.col((w * 0.96, d * 0.96, 0.0100), (-0.2 * ridge, 0, 0.0052)); k.done(0.95, "fabric", "bath mat", friction=1.1)

def robe(k, cell="@bed_waffle", trim="@bed_waffle", slim=1.0, **_):
    r = k.r; ph = [r.uniform(0, 6.28) for _ in range(5)]; H = 1.06; YB = 0.044                                 # the back stays in front of the wall
    lev = [(-0.030, 0.030, 0.026), (-0.055, 0.062, 0.036), (-0.100, 0.100, 0.044), (-0.170, 0.128, 0.050), (-0.280, 0.136, 0.056), (-0.420, 0.132, 0.056), (-0.500, 0.118, 0.050), (-0.600, 0.134, 0.056), (-0.760, 0.152, 0.062), (-0.920, 0.166, 0.066), (-H, 0.172, 0.068), (-H - 0.002, 0.164, 0.061), (-0.96, 0.150, 0.054)]          # height, half width, half depth; the last two go up inside: the hem is open
    def at(z, a, lift=0.0):
        """Point of the skin at height z, angle a (0 = front, towards +X positive)."""
        q = next((i for i in range(10) if lev[i + 1][0] <= z), 9); (z0, a0, b0), (z1, a1, b1) = lev[q], lev[q + 1]; u = min(1.0, max(0.0, (z - z0) / (z1 - z0))); A, B = a0 + (a1 - a0) * u, b0 + (b1 - b0) * u; g = min(1.0, -z / 0.5); w = 1 + g * (0.13 * math.sin(4 * a + ph[0] + 0.8 * z) + 0.09 * math.sin(7 * a + ph[1] - 1.4 * z)) + 0.05 * math.sin(9 * a + ph[2])
        return (math.sin(a) * (A * w + lift) + 0.012 * math.sin(3 * z + ph[3]), min(YB, YB - B - math.cos(a) * (B * w + lift)), z)
    n = 40; R = [[at(z, 2 * math.pi * i / n) for i in range(n)] for z, _a, _b in lev[:11]]; R += [[(p[0] * f, YB - 0.068 + (p[1] - YB + 0.068) * f, z) for p in R[10]] for f, z in ((0.965, -H - 0.001), (0.93, -H + 0.10))]; k.loft(cell, R, angle=70, dens=0.3)
    k.tube(cell, [(-0.010, 0.020, -0.034), (-0.006, 0.002, -0.004), (0, 0, 0.0022), (0.006, 0.002, -0.004), (0.010, 0.020, -0.034)], 0.0024, 6, smooth=2)                                                   # the loop
    for s in (-1, 1):                                             # sleeves hang down beside the body, cuffs turned back
        x, y = s * 0.112, -0.018; L = [(0.05, 0.030, 0.022, -0.110), (0.040, 0.050, 0.030, -0.165), (0.066, 0.056, 0.033, -0.260), (0.074, 0.055, 0.031, -0.400), (0.078, 0.057, 0.030, -0.560 - 0.02 * s), (0.078, 0.060, 0.034, -0.565 - 0.02 * s), (0.080, 0.062, 0.035, -0.660 - 0.02 * s), (0.080, 0.050, 0.024, -0.659 - 0.02 * s), (0.078, 0.046, 0.021, -0.560 - 0.02 * s)]
        k.loft(cell, [[(s * (0.092 + dx) + a * math.cos(q) * (1 + 0.08 * math.sin(3 * q + ph[4] + z * 9)), min(YB - 0.002, y - 0.004 * math.sin(z * 11 + s) + b * math.sin(q)), z + 0.012 * math.cos(q) * s) for q in [2 * math.pi * j / 18 for j in range(18)]] for dx, a, b, z in L], angle=70, dens=0.3)
        band = [at(z, s * (0.55 - 0.62 * ((-z - 0.035) / 0.47) ** 0.8), 0.0035) for z in np.linspace(-0.035, -0.505, 12)]; k.sweep(trim, band, hl.rounded_rect(0.052, 0.0060, 0.0026, 1), up=(0, -1, 0), dens=0.3)          # shawl collar
    f = [at(z, -0.06 + 0.05 * math.sin(z * 5), 0.0030) for z in np.linspace(-0.505, -H + 0.004, 9)]; k.sweep(trim, f, hl.rounded_rect(0.030, 0.0050, 0.0022, 1), up=(0, -1, 0), dens=0.3)                                                # edge of the front
    for s, L in ((-1, 0.52), (1, 0.31)): a = s * 1.12; p = at(-0.500, a, 0.004); k.tube(cell, [at(-0.485, a, 0.003), (p[0], p[1] - 0.006, -0.520), (p[0] + s * 0.004, p[1] - 0.012, -0.520 - L * 0.5), (p[0] - s * 0.006, p[1] - 0.010, -0.520 - L)], 0.0100, 8, smooth=3, scale=None)          # the belt, pulled out on one side
    k.turn(hl.Matrix.Diagonal((slim, 1.0, 1.0, 1.0))) if slim != 1 else None; k.col((0.24 * slim, 0.085, 0.94), (0, -0.012, -0.590)); k.col((0.12, 0.060, 0.090), (0, 0.004, -0.075)); k.join(rest=None, com=(0, 0, -0.56)); k.ctx.hs(k.root, {"prop": True, "mass": 1.05, "mat": "fabric", "collider": "compound", "name": "bath robe", "hang": [0, 0, 0]})

build = assembler({"over": over, "end": end, "heap": heap, "mat": mat, "robe": robe})
