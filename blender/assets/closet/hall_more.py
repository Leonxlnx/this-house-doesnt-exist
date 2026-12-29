"""What else collects in the cupboards of a family. Everything lies or stands on z 0, origin under the middle, front -Y, unless it says otherwise.
kind: boot (child's snow boot, side 1 or -1, look red or grey, fallen=True lies on its side), beanie (tone purple orange grey, pompom, lies flat), mitten (tone, side; one alone), dogcoat (Biscuit's winter coat, "hang", origin = its loop on the hook),
spray (No Thanks, bug spray), sunscreen (Shoreline, stands on its cap, half used up), plates (paper plates, n left), cups (n picnic cups in each other, lie), jumprope (wooden handles, thrown down in a coil), porchcandle (citronella in a tin bucket),
soap (Quill & Fern, still in its paper, put between the sheets), sachet (lavender sewn into a rest of flowered cotton), tube (cardboard tube with Mark's old drawings, 76 cm, stands; it needs something to lean on), knob (the brass knob the linen press lost), sock (one, tone green or grey).
Everything is drawn from the sheets of hall_kit, no new material."""
import math
import numpy as np
import hl
from hall_kit import st, Matrix, np_mesh, assembler
META = {"id": "hall_more", "size": [0.11, 0.24, 0.21], "room": "f1_foyer"}
KNIT = {"purple": "%knit_purple", "orange": "%knit_orange", "grey": "%knit_grey"}; R3 = lambda a, x: Matrix.Rotation(math.radians(a), 4, x)

def boot(k, side=1, look="red", fallen=False, size=1.0, **_):
    """US 1, 23 cm long, 21 cm high: rubber shell, nylon shaft, felt liner folded over the edge, a cord with a stopper. Horizontal sections: (z, front, back, half width)."""
    c = "%rubber_red" if look == "red" else "%heater_grey"; s = size; q0 = len(k.parts)
    def part(cell, rows, caps=True):
        S = []
        for z, f, b, w in rows:
            m, h, q = (f + b) / 2, (b - f) / 2, []
            for i in range(20): a = 2 * math.pi * i / 20; y = math.sin(a); x = w * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)) * (1 - 0.10 * max(0.0, y) + 0.05 * max(0.0, -y)); q.append(((x + side * 0.006 * max(0.0, -y) ** 2 * (h / 0.11)) * s, (m + h * math.copysign(abs(y) ** 0.88, y)) * s, z * s))
            S.append(q)
        k.loft(cell, S, caps=caps, angle=48, dens=0.35)
    part("%chair_rubber", [(0.0, -0.106, 0.107, 0.0360), (0.003, -0.112, 0.112, 0.0395), (0.011, -0.1125, 0.112, 0.0400), (0.013, -0.110, 0.110, 0.0385), (0.023, -0.112, 0.112, 0.0400), (0.026, -0.109, 0.109, 0.0385)])
    part(c, [(0.025, -0.107, 0.107, 0.0370), (0.044, -0.106, 0.107, 0.0385), (0.060, -0.098, 0.106, 0.0380), (0.073, -0.078, 0.105, 0.0372), (0.084, -0.050, 0.104, 0.0375), (0.095, -0.029, 0.104, 0.0385), (0.102, -0.020, 0.104, 0.0395), (0.104, -0.014, 0.100, 0.0370)])
    part("%nylon_black", [(0.096, -0.014, 0.100, 0.0375), (0.118, -0.013, 0.103, 0.0415), (0.150, -0.015, 0.106, 0.0435), (0.180, -0.014, 0.107, 0.0430), (0.196, -0.015, 0.108, 0.0440)])
    part("%fibre", [(0.190, -0.017, 0.110, 0.0455), (0.200, -0.021, 0.114, 0.0490), (0.211, -0.018, 0.111, 0.0470), (0.213, -0.011, 0.104, 0.0400), (0.200, -0.008, 0.101, 0.0370), (0.150, -0.005, 0.097, 0.0340)])          # the liner goes down inside, one looks 6 cm into it
    k.tube("black", [((0.0445 * math.cos(a)) * s, (0.0460 + 0.0625 * math.sin(a)) * s, 0.184 * s) for a in [2 * math.pi * i / 18 for i in range(18)]], 0.0021, 4, closed=True, dens=0); k.cyl("black", 0.0062 * s, 0.016 * s, (side * 0.047 * s, 0.020 * s, 0.173 * s), n=8, bev=0.001, dens=0); k.cord("black", [(side * 0.044 * s, 0.020 * s, 0.186 * s), (side * 0.050 * s, 0.012 * s, 0.165 * s), (side * 0.047 * s, 0.022 * s, 0.150 * s)], 0.0016, 4, 3)
    if fallen: k.turn(R3(-side * 87, "Y"), q0)          # on its side: the edge of the sole and the collar carry it
    k.done(0.34 * s, "rubber", "snow boot", collider="hull", friction=1.0)

def beanie(k, tone="purple", pom=True, n=0, **_):
    """Knitted hat, 21 cm wide, pressed flat by what lay on it, the cuff turned up, never round again."""
    c = KNIT[tone]; k.flat(c, [(0.004 * math.sin(i), y) for i, y in enumerate((-0.070, -0.045, -0.020, 0.005, 0.030, 0.055, 0.075, 0.090, 0.099))], [0.097, 0.100, 0.101, 0.099, 0.094, 0.082, 0.062, 0.036, 0.012], [0.020, 0.026, 0.029, 0.031, 0.031, 0.029, 0.025, 0.018, 0.010], n=18, wave=0.0022, dens=0.10)
    k.flat(c if n % 2 else "%knit_grey", [(0, y) for y in (-0.0955, -0.092, -0.068, -0.044, -0.0405)], [0.0980, 0.1035, 0.1045, 0.1040, 0.0990], [0.0220, 0.0285, 0.0310, 0.0330, 0.0270], n=18, wave=0.0012, dens=0.10)
    if pom: k.crumple("%knit_grey" if tone == "purple" else c, (0.058, 0.056, 0.050), (0.006, 0.117, 0.025), amp=0.10, step=0.009, f=60, seed=n, flat=0.5, dens=0.05, r=0.48)
    k.done(0.085, "fabric", "knitted hat", collider="hull", friction=1.0)

def mitten(k, tone="orange", side=1, **_): k.mitten(KNIT[tone], "%knit_grey", 1.0, side); k.done(0.028, "fabric", "mitten", collider="hull", friction=1.0)

def dogcoat(k, **_):
    """A quilted blanket for a dog of 28 kg, 56 cm from collar to tail, hung up by the loop at the collar: gathered above, wide below, the plaid lining turns out at one edge; two straps with buckles hang down."""
    hb, ht, ph = 0.135, 0.045, 1.3; L = 0.50; X = np.linspace(-1, 1, 13); V = np.linspace(0, 1, 11)
    def at(x, v, off=0.0):
        w = ht + (hb - ht) * min(1.0, v / 0.42) ** 0.6; f = 0.016 * math.sin(7.5 * x + ph) * (0.35 + 0.65 * v) * min(1.0, (1 - abs(x)) * 5 + 0.3); return (x * w + 0.010 * v * math.sin(5 * v + ph), 0.008 + f + off - 0.012 * (1 - v) * (1 - x * x), -0.030 - v * L - 0.030 * abs(x) ** 2.2 * v)
    k.grid("%nylon_green", [[at(x, v) for x in X] for v in V[::-1]], 0.0040, back="%flannel", dens=0.35)
    k.grid("%flannel", [[at(x, v, -0.0032 - 0.004 * j) for j, x in ((1.0, 0.66), (0.6, 0.80), (0.0, 0.995))] for v in V[3:][::-1]], 0.0010, dens=0.1)          # corner of the lining, turned out
    edge = [at(x, 1.0) for x in X] + [at(1.0, v) for v in V[::-1][1:]]; k.tube("black", [(x, y - 0.0005, z) for x, y, z in edge], 0.0032, 5, dens=0); k.tube("black", [at(-1.0, v) for v in V], 0.0032, 5, dens=0)
    k.sweep("black", hl.catmull([(-0.030, 0.004, -0.040), (-0.012, 0.0, -0.016), (0.0, 0.0, 0.0006), (0.012, 0.0, -0.016), (0.030, 0.004, -0.040)], 4), hl.rounded_rect(0.012, 0.0020, 0.0008, 1), up=(0, 1, 0), dens=0)          # loop
    for x, l in ((-0.085, 0.165), (0.098, 0.120)): p = at(x / hb, 0.55); k.sweep("black", hl.catmull([(p[0], p[1] - 0.006, p[2]), (p[0] + 0.004, p[1] - 0.016, p[2] - l * 0.5), (p[0] - 0.003, p[1] - 0.012, p[2] - l)], 4), hl.rounded_rect(0.025, 0.0024, 0.0008, 1), up=(1, 0, 0), dens=0); k.box("black", (0.034, 0.0080, 0.026), (p[0] - 0.003, p[1] - 0.0125, p[2] - l - 0.006), bev=0.002, segs=1, dens=0)
    k.col((0.220, 0.030, L * 0.86), (0, 0.006, -0.050 - L * 0.5)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.38, "mat": "fabric", "collider": "compound", "name": "dog coat", "hang": [0, 0, 0], "friction": 0.9})

def spray(k, **_):
    k.lathe("zinc", [(0, 0.0030), (0.0200, 0.0024), (0.0245, 0), (0.0262, 0.0014), (0.0265, 0.0060), (0.0265, 0.1260), (0.0255, 0.1300), (0.0205, 0.1360), (0.0180, 0.1370), (0, 0.1370)], n=28, dens=0.35); k.wrap("%bugspray", 0.0267, 0.1180, (0, 0, 0.0070), n=28)
    k.lathe("yellow", [(0.0215, 0.1310), (0.0225, 0.1320), (0.0222, 0.1600), (0.0205, 0.1655), (0.0120, 0.1680), (0, 0.1682)], n=24, dens=0.3); k.col((0.047, 0.047, 0.168), (0, 0, 0.084)); k.done(0.165, "metal_thin", "bug spray")

def sunscreen(k, **_):
    """89 ml tube on its flip cap, flat and bent above where thumbs pressed it. Cap 48 x 27 mm."""
    k.loft("aged_white", [[(x * q, y * q, z) for x, y in hl.circle(0.0240, 20, 0.0135)] for z, q in ((0.0, 0.96), (0.0012, 1.0), (0.0180, 1.0), (0.0192, 0.97))], dens=0.6); S = []
    for i in range(9): v = i / 8; a = 0.0225 + 0.0055 * v; b = 0.0128 * (1 - v) ** 0.75 * (1 - 0.34 * math.exp(-((v - 0.55) / 0.2) ** 2)) + 0.0010; y = -0.004 * math.sin(v * 2.6); S.append((a, b, 0.0185 + 0.1130 * v, y))
    sec = lambda a, b, z, y, e=0.0: [(p * (1 + e / a), q * (1 + e / b) + y, z) for p, q in hl.circle(a, 24, b)]
    k.loft("orange", [sec(*q) for q in S] + [sec(S[-1][0], 0.0010, S[-1][2] + 0.0070, S[-1][3])], angle=60, dens=0.5)
    G = [[(a * 0.86 * u, y - b * math.sqrt(max(0.0, 1 - (0.86 * u) ** 2)) - 0.0005, z) for u in np.linspace(-1, 1, 7)] for a, b, z, y in S]; k.grid("%sunscreen", G, 0.0002, "cover", dens=0, back="orange")
    k.col((0.046, 0.026, 0.019), (0, 0, 0.0095)); k.col((0.048, 0.018, 0.120), (0, -0.002, 0.079)); k.done(0.062, "plastic", "sunscreen")

def plates(k, n=11, **_):
    """Paper plates 23 cm. The heap: every plate shows 2.2 mm of its rim, the upper four have slipped 3 mm."""
    pitch = 0.0022
    def heap(m, z, x, y):
        out = [(0, 0), (0.0760, 0), (0.0800, 0.0012), (0.1080, 0.0150), (0.1145, 0.0165)] + [(0.1145 + (0.0008 if i % 2 else 0), 0.0165 + pitch * i / 2) for i in range(1, 2 * m)] + [(0.1120, 0.0166 + pitch * (m - 0.5)), (0.0800, 0.0024 + pitch * (m - 0.5)), (0, 0.0012 + pitch * (m - 0.5))]; k.lathe("aged_white", out, (x, y, z), n=40, dens=0.12)
    a = max(1, n - 4); heap(a, 0.0, 0, 0); z = a * pitch + 0.0002; heap(min(4, n - 1), z, 0.003, -0.002); z += pitch * (min(4, n - 1) - 0.5)
    P, F, UV = [(0, 0, 0.0016)], [], []; Q = [(0.0400, 0.0016), (0.0795, 0.0028), (0.1118, 0.0170)]
    for r, h in Q: P += [(r * math.cos(2 * math.pi * i / 40), r * math.sin(2 * math.pi * i / 40), h) for i in range(40)]
    uv = lambda j: (0.5 + P[j][0] / 0.230, 0.5 + P[j][1] / 0.230)
    for i in range(40):
        j = (i + 1) % 40; F.append([0, 1 + i, 1 + j]); UV += [uv(0), uv(1 + i), uv(1 + j)]
        for m in (0, 1): q = [1 + 40 * m + i, 41 + 40 * m + i, 41 + 40 * m + j, 1 + 40 * m + j]; F.append(q); UV += [uv(t) for t in q]
    k.keep(np_mesh("p", np.array(P) + [0.003, -0.002, z], F, UV, None), "%plate", "cover", dens=0); k.done(0.011 * n, "paper", "paper plates", collider="hull", friction=0.7)

def cups(k, n=7, look="red", **_):
    """Picnic cups, 12 cm high, in each other: every rim stands 12 mm further out. They lie as they rolled."""
    c = "%rubber_red" if look == "red" else "blue"; H, p, L = 0.118, 0.012, 0.118 + 0.012 * (n - 1); P = [(0, 0), (0.0295, 0), (0.0310, 0.0015), (0.0470, H - 0.0040)]
    for i in range(n): z = H + p * i; P += [(0.0476, z - 0.0032), (0.0495, z - 0.0026), (0.0497, z - 0.0006), (0.0484, z)] + ([(0.0470, z + 0.0006)] if i < n - 1 else [])
    P += [(0.0466, L - 0.0012), (0.0300, L - H + 0.0040), (0, L - H + 0.0040)]; k.lathe(c, P, (0, L / 2, 0), axis="y", n=28, dens=0.10); k.done(0.0075 * n, "plastic", "picnic cups", collider="hull", rest="lie", friction=0.5)

def jumprope(k, **_):
    """2.1 m of cotton cord, 6 mm, in a loose coil; the two handles point away from each other."""
    k.coil("%string", (0, 0, 0), 0.062, 0.046, 2.6, r=0.0031, n=6, step=14, lift=1.6, tail=((-0.040, -0.052, 0.012), (-0.082, -0.050, 0.0100)))
    k.cord("%string", [(0.062, 0.0, 0.0034), (0.078, 0.020, 0.0036), (0.092, 0.050, 0.0100)], 0.0031, 6, 4)
    for x, y, a in ((-0.082, -0.050, 176), (0.092, 0.050, 62)): q = len(k.parts); k.lathe("%wood_old", [(0, 0), (0.0075, 0), (0.0095, 0.004), (0.0088, 0.030), (0.0108, 0.070), (0.0100, 0.098), (0.0070, 0.104), (0, 0.105)], (0, 0, 0), axis="x", n=14, dens=0.6); k.cyl("%rubber_red", 0.0104, 0.0100, (0.050, 0, 0), axis="x", n=14, bev=0.001, dens=0); k.turn(Matrix.Translation((x, y, 0.0110)) @ R3(a, "Z"), q)
    k.col((0.150, 0.115, 0.016), (0, 0, 0.008)); k.col((0.105, 0.019, 0.021), (-0.134, -0.0465, 0.0108), (0, 0, -4)); k.col((0.105, 0.019, 0.021), (0.117, 0.096, 0.0108), (0, 0, 62)); k.done(0.12, "wood", "jump rope", friction=0.9)

def porchcandle(k, level=0.6, **_):
    """Zinc bucket 104 mm wide, two wicks, burned down on one side, the bail lies on the rim."""
    zt = 0.0800; w = 0.012 + 0.058 * level; k.lathe("zinc", [(0, 0.0015), (0.0440, 0.0015), (0.0455, 0), (0.0470, 0.0012), (0.0518, zt - 0.003), (0.0535, zt - 0.0022), (0.0538, zt - 0.0004), (0.0522, zt), (0.0508, zt - 0.0016), (0.0480, 0.010), (0.0470, 0.010)], n=36, dens=0.10)
    k.lathe("aged_white", [(0, 0.0105), (0.0470, 0.0105), (0.0485 + 0.0028 * level, w + 0.0030), (0.0440, w + 0.0006), (0.0300, w - 0.0012), (0.0100, w), (0, w)], n=30, dens=0.0); [k.tube("black", [(x, 0.002, w - 0.002), (x + 0.0015, 0.002, w + 0.006), (x + 0.0040, 0.0035, w + 0.010)], 0.0011, 5, dens=0) for x in (-0.017, 0.016)]
    sec = lambda z: 0.0470 + (0.0518 - 0.0470) * (z - 0.0012) / (zt - 0.0042); k.wrap("%porch_label", 1.0, 1.0, (0, 0, 0), a0=-172, a1=172, n=30, fn=lambda P: np.stack([P[:, 0] * (sec(0.012 + 0.052 * P[:, 2]) + 0.0004), P[:, 1] * (sec(0.012 + 0.052 * P[:, 2]) + 0.0004), 0.012 + 0.052 * P[:, 2]], 1))
    k.tube("zinc", [(0.0545 * math.cos(a), 0.0540 * math.sin(a) - 0.0010, zt - 0.006 + 0.0085 * math.sin(a)) for a in np.linspace(0, math.pi, 15)], 0.0013, 5, dens=0); [k.cyl("zinc", 0.0045, 0.0030, (s * 0.0530 - (0.0015 if s > 0 else 0.0015), 0, zt - 0.006), axis="x", n=10, bev=0.0006, dens=0) for s in (-1, 1)]
    k.done(0.46, "metal_thin", "porch candle", collider="cylinder", com=(0, 0, 0.030))

def soap(k, **_): w, d = k.size_of("%soap"); w, d = w * 0.96, d * 0.96; k.soft("$paper", (w, d, 0.024), (0, 0, 0.012), r=0.006, step=0.02, segs=2, dens=1.1); k.lay("%soap", (0, 0, 0.0243), 0, w=w * 0.86); k.done(0.099, "paper", "soap", collider="box", friction=0.6)

def sachet(k, **_):
    """8 cm of flowered cotton with a spoon of lavender in it, sewn shut by Carol, a rest of ribbon as a loop."""
    k.keep(hl.cushion("p", (0.084, 0.078, 0.024), (0, 0, 0.012), None, None, 0.40, 0.0015, 10, 0.0030, k.seed), "%perc_floral", scale=0.7, dens=0.25)
    k.grid("%ribbon_white", [[(0.006 * u + 0.012 * math.sin(3.2 * t), 0.034 + 0.052 * math.sin(t * math.pi), 0.0125 - 0.0110 * math.sin(t * math.pi) + 0.0010 * (t > 0.5)) for u in (-0.5, 0.5)] for t in np.linspace(0, 1, 11)], 0.0004, dens=0); k.done(0.022, "fabric", "lavender sachet", collider="hull", friction=0.9)

def tube(k, **_):
    """Postal tube 76 x 760 mm, white caps, one of them pushed in crooked, his writing along it."""
    R, L = 0.0380, 0.760; k.cyl("@cardboard", R, L - 0.004, (0, 0, 0.002), n=30, bev=0.0006, dens=0.16); k.lathe("aged_white", [(0, 0), (R - 0.004, 0), (R + 0.0010, 0.0006), (R + 0.0010, 0.0040), (R + 0.0002, 0.0046)], n=30, dens=0.2)
    q = len(k.parts); k.lathe("aged_white", [(R + 0.0002, -0.0046), (R + 0.0012, -0.0040), (R + 0.0012, -0.0004), (R - 0.004, 0), (R - 0.0050, -0.0045), (0, -0.0045)], n=30, dens=0.2); k.turn(Matrix.Translation((0, 0, L + 0.0008)) @ R3(1.6, "X"), q)
    a, b = k.size_of("%tape_tube"); G = [[((R + 0.0005) * math.sin(t), -(R + 0.0005) * math.cos(t), 0.430 + a * u) for t in np.linspace(b / 2 / R, -b / 2 / R, 5)] for u in np.linspace(0, 1, 5)]
    P = np.array([p for row in G for p in row]); F, UV = [], []          # the line runs up the tube, the top of the letters to -X
    for j in range(4):
        for i in range(4): q = [(j, i + 1), (j, i), (j + 1, i), (j + 1, i + 1)]; F.append([m * 5 + n for m, n in q]); UV += [(m / 4, n / 4) for m, n in q]
    k.keep(np_mesh("p", P, F, UV, None), "%tape_tube", "cover", dens=0); k.done(0.31, "cardboard", "cardboard tube", collider="cylinder", friction=0.8)

def knob(k, **_):
    """The twin of the brass knobs of the linen press. It rolled to the back of the drawer in the move of 2025."""
    k.lathe("brass", [(0, -0.0004), (0.0062, -0.0004), (0.0056, 0.006), (0.0068, 0.011), (0.0133, 0.0155), (0.0145, 0.0205), (0.0125, 0.0255), (0.0061, 0.0280), (0, 0.0284)], axis="y", n=20, dens=8.4); k.cyl("zinc", 0.0020, 0.0140, (0, 0.0136, 0), axis="y", n=8, bev=0.0004, dens=7.0); k.done(0.052, "metal", "brass knob", collider="hull", rest="lie")

def sock(k, tone="green", **_):
    """Sport sock of a child, 19 cm, one."""
    c = "%terry_white"; e = {"green": "%terry_green", "grey": "%terry_grey", "purple": "%terry_purple"}[tone]; P = [(0.004, 0.070), (0.002, 0.045), (0.0, 0.018), (-0.004, -0.006), (-0.018, -0.026), (-0.040, -0.036), (-0.064, -0.040), (-0.086, -0.043)]
    k.flat(c, P, [0.0275, 0.0280, 0.0290, 0.0320, 0.0330, 0.0290, 0.0275, 0.0265], [0.009, 0.010, 0.011, 0.013, 0.013, 0.011, 0.010, 0.0095], wave=0.0010); k.flat(e, [(-0.084, -0.0428), (-0.096, -0.0440), (-0.106, -0.0450), (-0.111, -0.0455)], [0.0268, 0.0245, 0.0160, 0.0050], [0.0100, 0.0095, 0.0080, 0.0050]); k.flat(e, [(0.0052, 0.092), (0.0050, 0.088), (0.0043, 0.074), (0.0040, 0.070)], [0.0265, 0.0282, 0.0285, 0.0270], [0.0085, 0.0100, 0.0104, 0.0090]); k.done(0.019, "fabric", "sock", collider="hull", friction=1.0)

build = assembler({"boot": boot, "beanie": beanie, "mitten": mitten, "dogcoat": dogcoat, "spray": spray, "sunscreen": sunscreen, "plates": plates, "cups": cups, "jumprope": jumprope, "porchcandle": porchcandle, "soap": soap, "sachet": sachet, "tube": tube, "knob": knob, "sock": sock})
TRY = [{"kind": "boot"}, {"kind": "boot", "side": -1, "fallen": True}, {"kind": "beanie"}, {"kind": "beanie", "tone": "orange", "n": 1}, {"kind": "mitten"}, {"kind": "dogcoat"}, {"kind": "spray"}, {"kind": "sunscreen"}, {"kind": "plates"}, {"kind": "cups"}, {"kind": "jumprope"}, {"kind": "porchcandle"}, {"kind": "soap"}, {"kind": "sachet"}, {"kind": "tube"}, {"kind": "knob"}, {"kind": "sock"}]
