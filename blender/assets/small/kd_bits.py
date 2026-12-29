"""Small things of the kitchen and the dining table that no other list has. Origin = middle of the footprint on the support, everything floats 0.5 mm.
kind: bug_jar (Theo's jar, nail holes in the lid, one leaf, no bug; breaks), magnifier, paper_flag (from the bridge, stick along X), flip_flop (one, grass on it), muffin_bag (Cardinal Coffee, empty, lying, mouth +X), moons (n loose cereal moons, SET),
crushed (one that somebody stepped on, fixed), crumbs (n, r, cell="kd_toast" or "kd_rub", fixed), placemat (woven, 45 x 32 cm, n=0 or 1), ring_dish (SET: dish, two rings), broken_crayon (SET: two halves), jar_lid (upside down), drops (n, r: water on a floor, fixed),
hair_tie_on (around a round post of radius r, fixed)."""
import math
import numpy as np
import hl
import desk_common as dc
from kd_kit import assembler
META = {"id": "kd_bits", "size": [0.08, 0.08, 0.108], "room": "f1_kitchen"}
ring = lambda r, z=0.0, n=28, q=0.0: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z + q * math.cos(2 * math.pi * i / n + 0.7)) for i in range(n)]

def bug_jar(k, **_):
    R, H = 0.0385, 0.104; r = k.r
    a = k.lathe("@glass_thin", [(0, 0.0022), (0.0240, 0.0022), (0.0300, 0.0004), (0.0345, 0), (R - 0.0008, 0.0030), (R, 0.0075), (R, H - 0.026), (R - 0.0018, H - 0.0195), (0.0338, H - 0.0135), (0.0335, H - 0.0110), (0.0335, H)], n=40, dens=0.9)
    k.lathe("@glass_thin", [(0, 0.0060), (0.0290, 0.0064), (R - 0.0030, 0.0105), (R - 0.0024, 0.0150), (R - 0.0024, H - 0.027), (0.0318, H - 0.0140), (0.0318, H)], n=40, dens=0.0)
    lid = k.lathe("white_enamel", [(0, H + 0.0030), (0.0270, H + 0.0030), (0.0300, H + 0.0044), (0.0350, H + 0.0042), (0.0366, H + 0.0028), (0.0369, H - 0.0094), (0.0360, H - 0.0102), (0.0352, H - 0.0094), (0.0349, H + 0.0008), (0, H + 0.0010)], n=40, dens=1.2)
    for i in range(8):                                                       # holes, made with a nail: no two alike
        q, w = 0.004 if i == 0 else 0.010 + 0.011 * r.random(), i * 0.92 + r.uniform(-0.25, 0.25); x, y, d = q * math.cos(w), q * math.sin(w), r.uniform(0.0010, 0.0016)
        k.cyl("black", d, 0.0003, (x, y, H + 0.0029), n=8, bev=0, dens=0.0); k.lathe("steel", [(d, 0.0001), (d + 0.0004, 0.0006), (d + 0.0011, 0.0)], (x, y, H + 0.0030), n=8, dens=0.0)
    def blade(x, y): s = np.clip(y / 0.056 + 0.5, 0, 1); q = np.sin(np.pi * s ** 0.75) ** 0.9 * (1 - 0.25 * s) + 0.03; return x * q, y, 0.0035 * np.abs(x / 0.018) * q + 0.010 * s * s + 0.0012 * np.sin(y * 260) * np.abs(x / 0.018)
    k.put(k.page(0.036, 0.056, "kd_leaf", "kd_leaf", t=0.0003, fn=blade, nx=6, ny=9, angle=60), (0.004, 0.006, 0.0330), (62, 8, 24))
    k.tube("kd_twig", [(-0.022, 0.012, 0.0085), (-0.010, 0.004, 0.030), (0.004, -0.004, 0.052), (0.021, -0.016, 0.0790)], 0.0016, 7, smooth=3, scale=[1.1 - 0.05 * i for i in range(10)])
    k.tube("kd_twig", [(-0.004, 0.0, 0.040), (-0.012, -0.010, 0.052), (-0.018, -0.018, 0.060)], 0.0009, 6, smooth=2)
    for i in range(3): w = 2.2 + i * 1.4; k.tube("kd_leaf", [(0.010 * math.cos(w), 0.010 * math.sin(w), 0.0075), (0.020 * math.cos(w + 0.5), 0.020 * math.sin(w + 0.5), 0.016 + 0.004 * i), (0.031 * math.cos(w + 0.9), 0.031 * math.sin(w + 0.9), 0.030 + 0.008 * i)], 0.0008, 5, smooth=3)
    k.col_of(a, lid); k.done(0.31, "glass", "jar for bugs", breakable=True)

def magnifier(k, **_):
    k.lathe("dark_grey", [(0.0366, -0.0036), (0.0400, -0.0036), (0.0409, -0.0026), (0.0409, 0.0026), (0.0400, 0.0036), (0.0366, 0.0036), (0.0360, 0.0028), (0.0360, -0.0028), (0.0366, -0.0036)], n=44); k.lathe("@study_lens", [(0, -0.0032), (0.0180, -0.0026), (0.0364, 0), (0.0180, 0.0026), (0, 0.0032)], n=36, dens=2.4)
    k.lathe("chrome", [(0.0046, 0), (0.0054, 0.0004), (0.0054, 0.0100), (0.0046, 0.0106)], (0, -0.0395, 0), axis="y", n=18); k.lathe("black", [(0, 0.0004), (0.0040, 0.0004), (0.0056, 0.0014), (0.0070, 0.0100), (0.0080, 0.0460), (0.0083, 0.0800), (0.0074, 0.0960), (0.0050, 0.1010), (0, 0.1020)], (0, -0.0495, 0), axis="y", n=20)
    k.col((0.076, 0.076, 0.0070)); k.col((0.0150, 0.100, 0.0150), (0, -0.1000, 0)); k.done(0.092, "plastic", "magnifying glass", rest="lie")

def paper_flag(k, **_):
    r = k.r; ph = r.uniform(0, 6)
    k.tube("pine_bare", [(-0.150, 0, 0), (0.150, 0, 0)], 0.0016, 8, mode="fit", dens=0.5)
    def fn(x, y): u = x / 0.100 + 0.5; return x, y, -0.0010 * u + 0.0034 * u * np.sin(u * 5.2 + ph + y * 14) + 0.0009 * u * np.sin(y * 70 + ph)
    k.put(k.page(0.100, 0.066, "kd_flag", "kd_flag", "kd_paper", t=0.0002, fn=fn, nx=14, ny=6, bcrop=(1, 0, 0, 1)), (0.113, -0.050, 0.0014), (0, 0, -90))      # the pole edge is glued around the stick, the canton at its tip
    k.lathe("kd_paper", [(0.0018, 0), (0.0019, 0.0002), (0.0019, 0.0658), (0.0018, 0.0660)], (0.0800, 0, 0), axis="x", n=10)
    k.col((0.300, 0.0032, 0.0032)); k.col((0.064, 0.096, 0.0014), (0.113, -0.050, -0.0004)); k.done(0.0046, "wood", "paper flag")

FOOT = [(0.000, 0.1075), (0.020, 0.1040), (0.036, 0.0880), (0.0425, 0.0620), (0.0400, 0.0300), (0.0335, -0.0050), (0.0300, -0.0400), (0.0310, -0.0720), (0.0240, -0.0980), (0.0060, -0.1075), (-0.0130, -0.1050), (-0.0260, -0.0880), (-0.0290, -0.0600), (-0.0280, -0.0250), (-0.0330, 0.0120), (-0.0400, 0.0450), (-0.0400, 0.0760), (-0.0270, 0.1000)]
def flip_flop(k, **_):
    r = k.r; o = [(x, y) for x, y, _z in hl.catmull([(x, y, 0) for x, y in FOOT], 3, True)]; k.extrude("kd_foam", o[::-1], 0.0110, bev=0.0022, dens=0.2); k.extrude("kd_foam_top", [(x * 0.985, y * 0.992) for x, y in o][::-1], 0.0034, (0, 0, 0.0104), bev=0.0014, dens=0.2)
    k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0060 * np.clip((P[:, 1] - 0.045) / 0.06, 0, 1) ** 2 + 0.0020 * np.clip((-0.07 - P[:, 1]) / 0.04, 0, 1) ** 2], 1), 2, 40)       # toe and heel come up, as an old one does
    e = [(x, y * 0.42) for x, y in hl.circle(0.0062, 10)]
    for x1, y1 in ((-0.0330, -0.0060), (0.0360, 0.0020)): k.sweep("rubber", [(0.0030, 0.0620, 0.0120), (0.0030, 0.0590, 0.0250), (x1 * 0.42, 0.0440, 0.0330), (x1 * 0.86, 0.0200, 0.0300), (x1 * 0.99, y1, 0.0128)], e, smooth=5, scale=[0.60 + 0.40 * min(1, i / 8) for i in range(21)], dens=1.1)
    for i in range(9):                                                       # cut grass from the lawn
        a, x, y = r.uniform(0, 6.28), r.uniform(-0.024, 0.026), r.uniform(-0.085, 0.080); l = r.uniform(0.007, 0.016); z = 0.0142 + 0.006 * max(0, (y - 0.045) / 0.06) ** 2; k.tube("kd_leaf", [(x - l * math.cos(a), y - l * math.sin(a), z), (x, y, z + r.uniform(0.0005, 0.0025)), (x + l * math.cos(a), y + l * math.sin(a), z)], 0.0008, 4, dens=0.0)
    k.col((0.070, 0.205, 0.0125), (0, 0, 0.0063)); k.col((0.052, 0.050, 0.0180), (0.002, 0.030, 0.0225)); k.done(0.078, "rubber", "flip flop")

def muffin_bag(k, **_):
    A, L = 0.058, 0.176; s0 = k.seed; b = lambda u: 0.0030 + 0.0205 * math.sin(math.pi * min(1, u * 1.02) ** 0.8) ** 0.8 + 0.009 * u ** 3
    def crease(P):                                                           # the same bending for paper and print, so the print stays on the paper
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; n1, n2 = dc.noise2(x + z * 0.3, y, 34, s0 + 1), dc.noise2(x, y + z * 0.4, 62, s0 + 2); d = 0.0062 * (0.5 - np.abs(n1)) + 0.0030 * (0.5 - np.abs(n2)); w = np.clip(z / 0.020, 0, 1); return np.stack([x + 0.004 * n2, y * (1 + 0.05 * n1) + 0.0030 * n2, np.maximum(z + d * w, 0.0)], 1)
    m, S, T = 44, 15, 0.0009; ang = [2 * math.pi * (i + 0.5) / m for i in range(m)]; pw = lambda c, e: math.copysign(abs(c) ** e, c)
    def sec(u, i): h = b(u) - i * T; a = A * (0.97 + 0.03 * u) - i * T; return [((u - 0.5) * L, a * pw(math.cos(t), 0.5), b(u) + h * pw(math.sin(t), 0.5)) for t in ang]
    k.loft("kd_kraft", [sec(j / S, 0) for j in range(S + 1)] + [sec(j / S, 1) for j in range(S, 0, -1)], angle=24, dens=0.6); k.bend(crease, 1, 24)
    def onto(P): X, Y = P[:, 2] - 0.004, -P[:, 0]; u = np.clip(X / L + 0.5, 0, 1); q = np.array([b(float(t)) for t in u]); return crease(np.stack([X, Y, q + q * np.clip(1 - (Y / A) ** 4, 0, 1) ** 0.25 + 0.0005], 1))
    k.picture("kd_bag_print", 0.086, 0.094, nx=16, ny=16, fn=onto); k.col_of(k.parts[0]); k.done(0.011, "paper", "muffin bag", restitution=0.05)

def moon(q, s=1.0): arc = [(0.0056 * s * math.cos(a), 0.0056 * s * math.sin(a), 0.0024 * s) for a in [math.radians(-105 + 210 * i / 9) for i in range(10)]]; q.tube("kd_cereal", arc, 0.0025 * s, 7, scale=[0.30 + 0.70 * math.sin(math.pi * (0.10 + 0.80 * i / 9)) for i in range(10)]); q.col((0.0100 * s, 0.0110 * s, 0.0044 * s), (0.001, 0, 0.0024 * s)); q.done(0.0003, "cardboard", "cereal")
def moons(k, n=3, spread=0.05, **_):
    for i in range(n): a = k.r.uniform(0, 6.28) + i * 2.4; d = spread * (0.35 + 0.65 * k.r.random()) * (i > 0); moon(k.child(f"moon_{i}", (d * math.cos(a), d * math.sin(a), 0), (0, 0, k.r.uniform(0, 360)), k.seed + i), k.r.uniform(0.9, 1.1))

def grit(k, cell, n, spread, s0, s1):
    for i in range(n): r = k.r; s = s0 + (s1 - s0) * r.random() ** 2.2; k.box(cell, (s, s * r.uniform(0.5, 0.9), s * r.uniform(0.35, 0.7)), (r.gauss(0, spread / 2), r.gauss(0, spread / 2), s * 0.22), (r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), bev=0)
def crushed(k, **_): grit(k, "kd_cereal", 22, 0.013, 0.0009, 0.0052); k.fixed()
def crumbs(k, n=24, r=0.06, cell="kd_toast", **_): s = 0.0013 if cell == "kd_rub" else 0.0030; grit(k, cell, n, r, s * 0.35, s); k.fixed()

def placemat(k, n=0, **_):
    k.shape(f"placemat_{int(n) % 2}"); k.done(0.12, "fabric", "placemat")                    # two mats of a set, each lies in its own way (shapes.mjs)

def ring_dish(k, **_):
    d = k.child("dish"); d.lathe("kd_glaze", [(0, 0), (0.0180, 0), (0.0195, 0.0008), (0.0330, 0.0080), (0.0378, 0.0136), (0.0376, 0.0146), (0.0358, 0.0138), (0.0310, 0.0098), (0.0190, 0.0040), (0, 0.0032)], n=36, dens=2.3); d.lathe("kd_glaze_rim", [(0.0376, 0.0139), (0.0379, 0.0144), (0.0374, 0.0149), (0.0366, 0.0146)], n=36, dens=0.0); d.cup(0.034, 0.0130, 0.004, 8, 0.0, 0.0034); d.done(0.046, "ceramic", "small dish", breakable=True)
    a = k.child("ring_0", (-0.0085, 0.0050, 0.0034)); a.tube("kd_gold", ring(0.0090, 0.0011), 0.0011, 7, closed=True, dens=14); a.lathe("kd_gold", [(0.0022, 0), (0.0030, 0.0012), (0.0026, 0.0020)], (0.0102, 0, 0.0004), n=10, dens=0.0); a.sphere("kd_stone", 0.0025, (0.0104, 0, 0.0026), 8, (1, 1, 0.8), dens=0.0); a.col((0.0190, 0.0190, 0.0022), (0, 0, 0.0011)); a.done(0.0038, "metal", "ring")
    c = k.child("ring_1", (0.0120, -0.0060, 0.0034)); c.lathe("kd_gold", [(0.0086, 0), (0.0098, 0.0002), (0.0101, 0.0010), (0.0098, 0.0018), (0.0086, 0.0020), (0.0086, 0)], n=28, dens=14); c.col((0.0180, 0.0180, 0.0020), (0, 0, 0.0010)); c.done(0.0044, "metal", "wedding ring")

def broken_crayon(k, **_):
    for i, (l, at, rot) in enumerate(((0.047, (-0.030, 0.0040, 0), 9), (0.036, (0.026, -0.0060, 0), -31))):
        q = k.child(f"half_{i}", at, (0, 0, rot)); R = 0.0040; q.cyl("kd_wax_red", R, l - 0.007 * (1 - i), (-l / 2, 0, R), axis="x", n=12, bev=0.0003)
        q.cyl("red", R + 0.0002, l * 0.66, (-l * 0.36, 0, R), axis="x", n=12, bev=0)
        if i == 0: q.lathe("kd_wax_red", [(R * 0.72, 0), (0.0016, 0.0062), (0.0010, 0.0070), (0, 0.0070)], (l / 2 - 0.007, 0, R), axis="x", n=12)
        q.col((l, 0.0066, 0.0080), (0, 0, 0.0040)); q.done(0.0022, "plastic", "broken crayon")

def jar_lid(k, **_):
    o = k.lathe("kd_lid_green", [(0, 0), (0.0290, 0), (0.0330, 0.0006), (0.0356, 0.0024), (0.0360, 0.0110), (0.0352, 0.0118), (0.0345, 0.0110), (0.0342, 0.0030), (0.0290, 0.0012), (0, 0.0011)], n=40, dens=2); k.lathe("aged_white", [(0, 0.0013), (0.0300, 0.0014), (0.0338, 0.0030)], n=40, dens=0.0); k.cup(0.0355, 0.0115, 0.003, 10, 0.0, 0.0014); k.done(0.0125, "metal", "jar lid")

def drops(k, n=7, r=0.07, **_):
    for i in range(n): a = k.r.uniform(0, 6.28); d = r * k.r.random() ** 0.6; q = 0.0025 + 0.0070 * k.r.random() ** 2; k.lathe("@bath_fixtures_drop", [(0, 0.0009), (q * 0.55, 0.0008), (q * 0.88, 0.00045), (q, 0.0001)], (d * math.cos(a), d * math.sin(a), 0), n=14, dens=0.0); k.bend(lambda P, c=(d * math.cos(a), d * math.sin(a)), w=k.r.uniform(0, 3): np.stack([c[0] + (P[:, 0] - c[0]) * (1 + 0.14 * math.sin(w)), c[1] + (P[:, 1] - c[1]) * (1 + 0.10 * np.sin(3 * np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) + w)), P[:, 2]], 1), 1, 70)
    k.fixed()

def hair_tie_on(k, r=0.0200, **_): k.tube("black", ring(r + 0.0020, 0.0022, 26, 0.0012), 0.0020, 8, closed=True); k.fixed()

build = assembler({"bug_jar": bug_jar, "magnifier": magnifier, "paper_flag": paper_flag, "flip_flop": flip_flop, "muffin_bag": muffin_bag, "moons": moons, "crushed": crushed, "crumbs": crumbs, "placemat": placemat, "ring_dish": ring_dish, "broken_crayon": broken_crayon, "jar_lid": jar_lid, "drops": drops, "hair_tie_on": hair_tie_on})
