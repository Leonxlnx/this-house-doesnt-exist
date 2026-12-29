"""Second round of small things outside (cook/lanes/D/outside_small.md): what a Saturday leaves lying when nobody tidies up. Origin: middle of the footprint on z 0, front -Y; things in the soil have their soil at z 0. No new material, pictures in the sheets of out_kit.
Children: chalk_box (Scribbler, torn open, six sticks left in it), rope (jump rope, two crossings), balloon (water balloon that did not burst, colour), bits (scraps of the others, n in w x d, fixed), plane (paper), magnifier, rock (painted, look = ladybug | bee | sky), stick (length, r), hair_tie (colour), flipflop (side 1 | -1, over = upside down, colour), pouch (squeeze yogurt).
Garden: tomato (in a black pot with its cage, fruit = how many trusses are ripe), nursery_pot (r, fallen, soil), kneeler, gauge (rain gauge on a stake), leaf_bag (paper bag for yard waste, full), snail, husk (shell of a cicada: origin on an upright surface behind it, head up).
Street and ground: sign (what = otter | gutter, wire stake), crown (bottle cap, up = the open side is above), cup (paper cup, crushed), tin (soda can that a car drove over), steps (wet feet or muddy paws: what, P = [[x, y, turn, strength, side], ...]), prints (stains of leaves, n in w x d), gum (n old spots in w x d), skid, trail (of the snail)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from out_kit import RAD, assembler, get_co, noise, np_mesh, set_co, turned
META = {"id": "out_more", "size": [0.212, 0.056, 0.112], "room": "ext_yard"}

# ------------------------------------------------------------------ children
def chalk_box(k, **_):
    # 16 sticks of 25 x 100 mm stand in two rows: 212 x 56 x 112 mm. Card 0.8 mm, the lid torn back
    W, D, H, t = 0.212, 0.056, 0.112, 0.0008; y = "yellow"; R = 0.0125; q = (W - 2 * t) / 8
    for s in (-1, 1): k.box(y, (W, t, H), (0, s * (D - t) / 2, H / 2), bev=0, dens=0.7); k.box(y, (t, D - 2 * t, H), (s * (W - t) / 2, 0, H / 2), bev=0, dens=0.7)
    k.box("kraft_paper", (W - 2 * t, D - 2 * t, t), (0, 0, t / 2), bev=0, dens=0.7); k.stick("#chalk_box", (0, -D / 2 - 0.0003, H / 2)); k.stick("#chalk_box", (0, D / 2 + 0.0003, H / 2), (0, 0, 180)); a = RAD(58); h = 0.050
    k.box("kraft_paper", (W - 0.004, t, h), (0, D / 2 - t / 2 + h / 2 * math.sin(a), H - 0.0004 + h / 2 * math.cos(a)), (-58, 0, 0), bev=0, dens=0.7)          # lid, turned about the upper edge of the back
    for i, row, c, L, lean in ((0, 0, "pink", 0.092, 0.0), (1, 0, "blue", 0.100, 3.5), (3, 1, "yellow", 0.061, -4.0), (4, 0, "green", 0.100, 5.0), (6, 1, "pink", 0.047, 2.0), (7, 1, "blue", 0.083, 0.0)):
        k.lathe("#chalk_" + c, [(0, 0), (R - 0.0012, 0), (R, 0.0012), (R * 0.985, L * 0.6), (R * 0.94, L - 0.002), (R * 0.85, L), (0, L - 0.0006)], ((i - 3.5) * q, (-1 if row == 0 else 1) * 0.0133, t + R * abs(math.sin(RAD(lean))) + 0.0002), (0, lean, 0), n=14, dens=1.75)
    k.tub(W, D, H, 0.003, 0.003); k.done(0.41, "cardboard", "box of sidewalk chalk", heavy=True, com=(0, 0, 0.040))

def rope(k, **_):
    # cotton rope 7 mm, 2.1 m, dropped: one loop, the second pass lies on the first
    g, up = 0.0035, 0.0112; P = [(-0.46, -0.10, 0.012), (-0.34, 0.02, 0.0045), (-0.16, 0.13, g), (0.06, 0.15, g), (0.24, 0.05, g), (0.27, -0.12, g), (0.12, -0.20, g), (-0.02, -0.12, g), (0.00, 0.04, g), (0.075, 0.146, up), (0.20, 0.27, g), (0.38, 0.30, 0.0045), (0.50, 0.20, 0.012)]
    k.tube("aged_white", P, 0.0035, 7, smooth=5, dens=0.5); prof = [(0, 0), (0.0095, 0), (0.0110, 0.003), (0.0100, 0.040), (0.0118, 0.092), (0.0120, 0.118), (0.0100, 0.1245), (0, 0.125)]
    for (x, y, z), b in ((P[0], P[1]), (P[-1], P[-2])): a = math.atan2(y - b[1], x - b[0]); c, s = math.cos(a), math.sin(a); k.lathe("#red_faded", prof, (x - 0.004 * c, y - 0.004 * s, z), (0, 0, math.degrees(a)), axis="x", n=16, dens=0.6); k.col((0.121, 0.021, 0.0235), (x + 0.058 * c, y + 0.058 * s, z), (0, 0, math.degrees(a)))
    k.col((0.300, 0.330, 0.0075), (0.125, -0.010, 0.0040)); k.done(0.15, "fabric", "jump rope", friction=0.7)

def balloon(k, colour="blue", **_):
    # 0.2 l of water: 75 mm thick, 90 long, flat where it lies
    k.lathe(colour, [(0, 0), (0.0120, 0.0012), (0.0245, 0.0080), (0.0340, 0.0200), (0.0378, 0.0370), (0.0360, 0.0530), (0.0285, 0.0680), (0.0165, 0.0790), (0.0072, 0.0860), (0.0040, 0.0905), (0, 0.0910)], n=30, dens=1.0); k.sphere(colour, 0.0052, (0, 0, 0.0930), n=10, scale=(1, 0.8, 0.8)); k.lathe(colour, [(0.0020, 0.0955), (0.0070, 0.1010), (0.0080, 0.1030), (0.0066, 0.1018), (0.0018, 0.0962)], n=14)
    k.pose(turned(83, 0, 24)); low = min(float(v.co.z) for o in k.parts for v in o.data.vertices); k.bend(lambda P: np.stack([P[:, 0], P[:, 1], np.where(P[:, 2] < low + 0.014, low + 0.006 + (P[:, 2] - low) * 0.57, P[:, 2])], 1), len(k.parts), 80); k.centre(); k.done(0.21, "rubber", "water balloon", collider="hull", restitution=0.12, friction=0.8)

def bits(k, n=11, w=0.9, d=0.7, **_):
    """Scraps of burst balloons: bowls of thin rubber 1 to 4 cm, seen from both sides, and the knotted necks."""
    r = k.r; col = ("red", "blue", "orange", "green", "pink", "yellow")
    for i in range(int(n)):
        x, y = r.gauss(0, 0.26) * w, r.gauss(0, 0.26) * d; c = col[int(r.random() * 6)]; q = r.uniform(0.006, 0.018); a = r.uniform(0, 6.283); m = 8; lift = r.uniform(0.10, 0.34)
        if i % 4 == 3: k.tube(c, [(x + 0.0050 * math.cos(b), y + 0.0050 * math.sin(b), 0.0016 + 0.0006 * math.sin(2 * b)) for b in (2 * math.pi * j / 9 for j in range(9))], 0.0014, 5, closed=True, dens=0); q *= 0.55; x += 0.006 * math.cos(a); y += 0.006 * math.sin(a)
        ring = [(q * r.uniform(0.62, 1.15) * math.cos(b) * 1.5, q * r.uniform(0.62, 1.15) * math.sin(b)) for b in (2 * math.pi * j / m for j in range(m))]; V = [(0.0, 0.0)] + [(u * 0.55, v * 0.55) for u, v in ring] + ring; z = lambda u, v: 0.0006 + lift * (u * u + v * v) / q; ca, sa = math.cos(a), math.sin(a); P = [(x + u * ca - v * sa, y + u * sa + v * ca, z(u, v)) for u, v in V]
        F = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)] + [(1 + j, 1 + m + j, 1 + m + (j + 1) % m, 1 + (j + 1) % m) for j in range(m)]; b = len(P); P += [(u, v, h - 0.0004) for u, v, h in P]; F += [tuple(e + b for e in f[::-1]) for f in F]; k.keep(np_mesh("p", P, F, [(P[e][0], P[e][1]) for f in F for e in f], None, angle=70), c, dens=0.0)
    k.static()

def plane(k, **_):
    # half a letter sheet: 215 mm long, 110 wide, keel 27 deep. One wing stands higher than the other
    N, K, L, R, A, B = (0, -0.1075, 0.0260), (0, 0.1075, 0.0), (-0.0016, 0.1075, 0.0275), (0.0016, 0.1075, 0.0275), (-0.0560, 0.1075, 0.0350), (0.0540, 0.1040, 0.0430); T = [(N, L, A), (N, B, R), (N, K, L), (N, R, K)]; P, F, UV = [], [], []
    for t in T:          # every sheet has two sides, 0.3 mm apart
        n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); n = n / np.linalg.norm(n) * 0.00015
        for s in (1, -1): b = len(P); P += [tuple(np.add(v, n * s)) for v in t]; f = [b, b + 1, b + 2]; F.append(f if s > 0 else f[::-1]); q = [(v[0] + v[2], v[1]) for v in t]; UV += q if s > 0 else q[::-1]
    k.keep(np_mesh("p", P, F, UV, None, angle=20), "aged_white", dens=1.0); k.done(0.004, "paper", "paper airplane", rest="lie", collider="hull")

def magnifier(k, **_):
    # reading glass from the study: lens 75 mm, black rim, handle 105 mm
    k.lathe("black", [(0.0375, 0.0010), (0.0390, 0.0), (0.0412, 0.0004), (0.0420, 0.0020), (0.0420, 0.0090), (0.0405, 0.0108), (0.0385, 0.0110), (0.0375, 0.0098), (0.0375, 0.0010)], n=44); k.lathe("@dt_clear", [(0, 0.0014), (0.0200, 0.0022), (0.0378, 0.0046), (0.0378, 0.0062), (0.0200, 0.0086), (0, 0.0094)], n=40, dens=2.5)
    k.cyl("steel_brushed", 0.0052, 0.016, (0, 0.0560, 0.0082), axis="y", n=16); k.lathe("black", [(0, 0), (0.0050, 0.0006), (0.0078, 0.0040), (0.0082, 0.0150), (0.0070, 0.0600), (0.0072, 0.0900), (0.0060, 0.0975), (0, 0.0980)], (0, 0.1500, 0.0082), axis="y", n=20)
    k.col((0.075, 0.075, 0.0105), (0, 0, 0.0056)); k.col((0.014, 0.110, 0.0150), (0, 0.096, 0.0082)); k.centre(); k.done(0.085, "glass", "magnifying glass", breakable=True)

def rock(k, look="ladybug", **_):
    """River stones the children painted. The paint is thick: dots stand 1 mm out."""
    a, b, c = {"ladybug": (0.0360, 0.0285, 0.0165), "bee": (0.0310, 0.0225, 0.0140), "sky": (0.0410, 0.0330, 0.0150)}[look]; base = {"ladybug": "red", "bee": "yellow", "sky": "sky"}[look]; k.sphere(base, 1.0, (0, 0, c), n=22, scale=(a, b, c), dens=2.6)
    P = lambda th, ph, d=0.0: ((a - d) * math.cos(ph) * math.cos(th), (b - d) * math.cos(ph) * math.sin(th), c + (c - d) * math.sin(ph)); dot = lambda cell, th, ph, r: k.sphere(cell, r, P(RAD(th), RAD(ph), r * 0.76), n=10)          # a ball whose middle lies three quarters of its radius inside: a round cap comes out
    arc = lambda cell, pts, r=0.0016: k.tube(cell, [P(RAD(t), RAD(p), r * 0.35) for t, p in pts], r, 5, smooth=2)
    if look == "ladybug": [dot("black", t, p, q) for t, p, q in ((48, 44, 0.0052), (-44, 40, 0.0050), (105, 40, 0.0046), (-112, 46, 0.0054), (20, 72, 0.0044), (152, 38, 0.0040), (-150, 30, 0.0042))]; arc("black", [(0, 12), (0, 50), (0, 88), (180, 50), (180, 10)]); k.sphere("black", 1.0, (-a * 0.80, 0, c * 0.98), n=14, scale=(a * 0.30, b * 0.56, c * 0.66)); [dot("white", 180 + s * 15, 16, 0.0026) for s in (-1, 1)]
    elif look == "bee": [arc("black", [(90 + s, 6), (90 + s, 40), (90 + s * 1.6, 72), (-90 - s, 40), (-90 - s, 6)], 0.0023) for s in (-30, 4, 38)]; [dot("black", 180 + s * 22, 20, 0.0024) for s in (-1, 1)]
    else: [dot("white", t, p, q) for t, p, q in ((30, 58, 0.0062), (58, 60, 0.0070), (88, 58, 0.0058), (-60, 48, 0.0052), (-84, 46, 0.0066), (-108, 42, 0.0050))]; [dot("yellow", 168, 46, 0.0080)]; arc("orange", [(200, 40), (196, 62), (160, 70), (138, 50)], 0.0013)
    k.done(round(4.19 * a * b * c * 2600, 3), "stone", "painted rock", rest="drop", collider="hull")

def stick(k, length=0.50, r=0.0085, **_):
    q = k.r; n = 6; P = [(0.0, 0.0, 0.0)]; a = 0.0
    for i in range(n): a += q.gauss(0, 0.11); P.append((P[-1][0] + length / n * math.cos(a), P[-1][1] + length / n * math.sin(a), q.uniform(-0.3, 0.3) * r))
    k.tube("@green_twig_oak", P, 1.0, 8, scale=[r * (1.0 - 0.42 * i / n) * q.uniform(0.92, 1.08) for i in range(n + 1)], dens=0.65); i = 3; b = a + q.choice((-1, 1)) * 0.8; k.tube("@green_twig_oak", [P[i], (P[i][0] + 0.022 * math.cos(b), P[i][1] + 0.022 * math.sin(b), P[i][2] + 0.004)], 1.0, 6, scale=[r * 0.62, r * 0.45], dens=0.65); k.cyl("#beech_dry", r * 0.93, 0.0012, (-0.0011, 0, 0), axis="x", n=8, bev=0)          # pale where it broke
    k.centre(); k.done(round(3.14 * r * r * 0.68 * length * 650, 4), "wood", "stick", rest="lie", collider="hull")

def hair_tie(k, colour="mint", **_):
    k.tube(colour, [(0.0215 * math.cos(a) * (1 + 0.12 * math.sin(2 * a)), 0.0165 * math.sin(a), 0.0022 + 0.0009 * math.sin(3 * a + 1)) for a in (2 * math.pi * i / 26 for i in range(26))], 0.0021, 7, closed=True); k.cyl("steel_brushed", 0.0024, 0.006, (0.0030, -0.0165, 0.0026), axis="x", n=8, origin="center", bev=0.0003); k.done(0.002, "fabric", "hair tie", collider="box")

SOLE = [(0, -0.1025), (0.0240, -0.0965), (0.0385, -0.0720), (0.0405, -0.0360), (0.0345, 0.0050), (0.0305, 0.0450), (0.0310, 0.0750), (0.0215, 0.0975), (0, 0.1035), (-0.0215, 0.0975), (-0.0290, 0.0750), (-0.0265, 0.0400), (-0.0300, 0.0000), (-0.0365, -0.0400), (-0.0335, -0.0750), (-0.0195, -0.0965)]
def flipflop(k, side=1, over=False, colour="orange", **_):
    # Theo's, 20.5 cm, foam 16 mm, heel worn thinner
    S = [(x * side, y) for x, y in SOLE]; S = S if side > 0 else S[::-1]; k.extrude(colour, S, 0.0150, (0, 0, 0.0), bev=0.0030, segs=2, dens=0.2); k.extrude("black", [(x * 0.985, y * 0.99) for x, y in S], 0.0022, (0, 0, -0.0016), bev=0.0006, segs=1, dens=0.3); toe = (0.0075 * -side, -0.0600)
    for s in (-1, 1): k.tube("black", [(toe[0], toe[1], 0.0140), (toe[0], toe[1] + 0.004, 0.0290), (toe[0] + s * 0.0130, toe[1] + 0.024, 0.0400), (s * 0.0315, -0.006, 0.0330), (s * 0.0315, 0.0220, 0.0150), (s * 0.0290, 0.0260, 0.0090)], 0.0036, 7, smooth=4, dens=0.4)
    k.col((0.072, 0.200, 0.0175), (0, 0, 0.0070)); k.col((0.050, 0.060, 0.024), (0, -0.018, 0.0280))
    if over: k.pose(turned(176, 9, 0)); k.centre()
    k.done(0.085, "foam", "flip flop", rest="lie" if over else "drop")

def pouch(k, **_):
    # 95 x 140 mm of film, sucked empty: two hollows, the spout stands off
    up = lambda x, y: 0.0014 + 0.0060 * np.clip(1 - (x / 0.047) ** 2, 0, 1) * np.clip(1 - (np.abs(y) / 0.066) ** 3, 0, 1) + 0.0022 * np.sin(x * 130 + y * 40) * np.clip(1 - (x / 0.047) ** 2, 0, 1) + 0.0045 * np.exp(-(x / 0.010) ** 2) * np.clip((y - 0.045) / 0.024, 0, 1); k.lay("#pouch", (0, 0, 0.0006), nx=12, ny=14, up=up); k.back(0.0009)
    k.cyl("white", 0.0046, 0.017, (0, 0.0850, 0.0062), axis="y", n=16, bev=0.0004); k.lathe("white", [(0.0046, 0), (0.0062, 0.0004), (0.0062, 0.0016), (0.0046, 0.0020)], (0, 0.0760, 0.0062), axis="y", n=16); k.cyl("#dull_black", 0.0032, 0.0004, (0, 0.0853, 0.0062), axis="y", n=12, bev=0); k.done(0.008, "plastic", "yogurt pouch", collider="box")

# ------------------------------------------------------------------ garden
def _fronds(k, cell, L):
    """Compound leaves that hang in a bow: L = [(base, yaw, length, elevation, droop per third), ...], degrees. Three pieces each, both sides are drawn by the material."""
    P, F, UV = [], [], []
    for (x, y, z), yaw, l, e, d in L:
        c, s = math.cos(RAD(yaw)), math.sin(RAD(yaw)); w = l * 0.333; b = len(P); u, v = 0.0, z
        for i in range(4):
            P += [(x + u * c + w * s, y + u * s - w * c, v), (x + u * c - w * s, y + u * s + w * c, v)]
            if i < 3: a = RAD(e - d * i); F.append([b + 2 * i, b + 2 * i + 2, b + 2 * i + 3, b + 2 * i + 1]); UV += [(0, i / 3), (0, (i + 1) / 3), (1, (i + 1) / 3), (1, i / 3)]; u += l / 3 * math.cos(a); v += l / 3 * math.sin(a)
    return k.keep(np_mesh("p", P, F, UV, None, angle=100), cell, "cover", dens=0.0)

def tomato(k, fruit=1, **_):
    # five gallon nursery pot (30 cm wide, 27 high) with a cage 80 cm over the soil, plant of seven weeks
    r = k.r; b = "#dull_black"; k.lathe(b, [(0, 0.006), (0.1110, 0.006), (0.1150, 0.0), (0.1185, 0.003), (0.1450, 0.248), (0.1520, 0.250), (0.1530, 0.252), (0.1530, 0.268), (0.1510, 0.270), (0.1475, 0.270), (0.1430, 0.248), (0.1155, 0.012), (0, 0.012)], n=40); k.lathe("@liv_soil", [(0.1425, 0.230), (0.1150, 0.2365), (0.0600, 0.2400), (0.0200, 0.2425), (0, 0.2430)], n=30, dens=0.0); k.bend(lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0030 * noise(P, 55, k.seed)], 1), 1, 70)
    z, q = lambda t: 0.10 + 0.92 * t, lambda t: 0.062 + 0.095 * t; m = "zinc_screw"
    for t in (0.40, 0.68, 0.985): k.tube(m, [(q(t) * math.cos(a) * 1.02, q(t) * math.sin(a) * 0.98, z(t) + 0.004 * math.sin(2 * a + t)) for a in (2 * math.pi * i / 24 for i in range(24))], 0.0018, 5, closed=True)
    for i in range(4): a = math.pi / 2 * i + 0.4; k.tube(m, [((q(t) + 0.0030) * math.cos(a), (q(t) + 0.0030) * math.sin(a), z(t)) for t in (0, 0.5, 1.0)], 0.0021, 5)
    g = "#boot_green"; S = [(0.004, 0.002, 0.236)]; a = r.uniform(0, 6.28)
    for i in range(1, 9): S.append((0.018 * math.sin(i * 1.1 + a) * min(1, i / 3), 0.016 * math.cos(i * 0.9 + a) * min(1, i / 3), 0.236 + 0.106 * i))
    k.tube(g, S, 1.0, 8, scale=[0.0066 - 0.00050 * i for i in range(9)]); at = lambda t: tuple(S[int(t)][j] + (S[min(int(t) + 1, 8)][j] - S[int(t)][j]) * (t % 1) for j in range(3)); L = []; yaw = r.uniform(0, 360)
    for i in range(19): t = 0.9 + 7.0 * i / 18; yaw += 137.5 + r.gauss(0, 14); L.append((at(t), yaw, (0.235 - 0.013 * t) * r.uniform(0.86, 1.12), r.uniform(12, 40) + 3 * t, r.uniform(24, 42)))
    for t, l, yw in ((2.6, 0.30, 40), (4.2, 0.27, 200), (5.4, 0.20, 310)):          # side shoots that nobody pinched out
        yw += r.uniform(-20, 20); c, s = math.cos(RAD(yw)), math.sin(RAD(yw)); p = at(t); Q = [p, (p[0] + 0.045 * c, p[1] + 0.045 * s, p[2] + 0.055), (p[0] + 0.085 * c, p[1] + 0.085 * s, p[2] + 0.055 + l * 0.42), (p[0] + 0.100 * c, p[1] + 0.100 * s, p[2] + 0.055 + l * 0.80)]; k.tube(g, Q, 1.0, 6, scale=[0.0042, 0.0038, 0.0030, 0.0020])
        for j in range(5): e = Q[1 + j // 2]; L.append((e, yw + 72 * j + r.uniform(-20, 20), r.uniform(0.13, 0.19), r.uniform(10, 48), r.uniform(20, 38)))
    _fronds(k, "^tomato", L); _fronds(k, "^tomato_old", [(at(0.55), 80 + a * 40, 0.165, -6, 26), (at(0.80), 215 + a * 40, 0.180, 2, 30), (at(0.35), 330 + a * 40, 0.140, -10, 22)])
    for i, (t, yw) in enumerate(((1.9, 15), (3.3, 160), (4.9, 265))):          # trusses, the lowest one ripens first
        yw += a * 57; c, s = math.cos(RAD(yw)), math.sin(RAD(yw)); p = at(t); T = [p, (p[0] + 0.040 * c, p[1] + 0.040 * s, p[2] + 0.004), (p[0] + 0.068 * c, p[1] + 0.068 * s, p[2] - 0.022), (p[0] + 0.074 * c, p[1] + 0.074 * s, p[2] - 0.060)]; k.tube(g, T, 0.0019, 5, smooth=3)
        for j, (f, h, off) in enumerate(((0.030, -0.036, 0.020), (0.026, -0.064, -0.018), (0.021, -0.090, 0.008))):
            f *= 1.0 - 0.10 * i; o = (T[2][0] - s * off * 1.3, T[2][1] + c * off * 1.3, p[2] + h); cell = "red" if i < int(fruit) and j < 2 else "orange" if i <= int(fruit) and j == 0 else g; k.sphere(cell, f, o, n=14, scale=(1, 1, 0.84)); k.lathe(g, [(0.0100, 0.0), (0.0040, 0.0016), (0.0014, 0.0060), (0, 0.0100)], (o[0], o[1], o[2] + f * 0.80), n=5)
    k.wheel_col((0, 0, 0.135), 0.150, 0.270, "z"); k.col((0.22, 0.22, 0.74), (0, 0, 0.64)); k.done(10.8, "plastic", "tomato plant", heavy=True, com=(0, 0, 0.15))

def nursery_pot(k, r=0.055, fallen=False, soil=False, **_):
    """Thin black pots plants are sold in; one side pressed in."""
    H = r * 1.72; k.lathe("#dull_black", [(0, 0.0030), (r * 0.68, 0.0030), (r * 0.71, 0.0), (r * 0.74, 0.0010), (r * 0.94, H - 0.0100), (r, H - 0.0090), (r, H - 0.0006), (r - 0.0016, H), (r * 0.94 - 0.0014, H - 0.0100), (r * 0.72, 0.0045), (0, 0.0042)], n=30); k.bend(lambda P: P * np.stack([1 - 0.07 * np.clip(P[:, 2] / H, 0, 1), 1 + 0.05 * np.clip(P[:, 2] / H, 0, 1), np.ones(len(P))], 1), 1, 45)
    if soil: k.lathe("@liv_soil", [(r * 0.88, H * 0.80), (r * 0.40, H * 0.84), (0, H * 0.83)], n=20, dens=0.6); k.bend(lambda P: P * [0.95, 1.02, 1] + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0022 * noise(P, 70, 3)], 1), 1, 70)
    if fallen: k.pose(turned(85, 0, 0)); k.centre()
    k.done(round((0.035 if not soil else 0.42) * (r / 0.055) ** (2 if not soil else 3), 3), "plastic", "nursery pot", rest="lie" if fallen else "drop", collider="hull")

def kneeler(k, **_):
    # foam 42 x 20 x 2.8 cm with a hole to carry it, earth where the knees were
    k.extrude("green", hl.rounded_rect(0.420, 0.200, 0.035, 5), 0.028, (0, 0, 0), bev=0.004, segs=2, holes=[[(x, y + 0.070) for x, y in hl.rounded_rect(0.105, 0.026, 0.0125, 4)]], dens=0.1)
    for x, a, w in ((-0.095, 20, 0.115), (0.085, 160, 0.095)): k.lay("%soil_spill", (x, -0.022, 0.0284), a, w=w)
    k.done(0.11, "foam", "kneeling pad", collider="box")

def gauge(k, lean=(0, 0), **_):
    # rain gauge: clear tube 35 mm on a stake, half an inch in it since the storm of Tuesday
    z0, H = 0.400, 0.165; k.box("white", (0.020, 0.0060, 0.660), (0, 0.0220, 0.190), bev=0.001); k.box("white", (0.046, 0.0400, 0.0040), (0, 0.0030, z0 - 0.0020), bev=0.0012)
    k.lathe("@dt_clear", [(0, z0), (0.0160, z0), (0.0172, z0 + 0.0012), (0.0188, z0 + H), (0.0174, z0 + H), (0.0158, z0 + 0.0024), (0, z0 + 0.0024)], n=28); k.lathe("@out_water", [(0.0157, z0 + 0.0150), (0, z0 + 0.0150)], n=24, dens=0.0)
    for i in range(10): k.box("red", (0.0085 if i % 2 == 0 else 0.0050, 0.0003, 0.0007), (-0.0020, -0.0172 - 0.0016 * (0.018 + 0.0145 * i) / H - 0.0003, z0 + 0.018 + 0.0145 * i), bev=0)
    k.lathe("white", [(0.0196, 0), (0.0212, 0), (0.0212, 0.0090), (0.0196, 0.0090), (0.0196, 0)], (0, 0, z0 + 0.118), n=28); k.sunk(0.11, "plastic", "rain gauge", 0.045, lean, [((0.024, 0.010, z0), (0, 0.0220, z0 / 2)), ((0.042, 0.050, H), (0, 0, z0 + H / 2))])

BZ, BA, BB = (0.0, 0.02, 0.25, 0.50, 0.66, 0.76, 0.80), (0.185, 0.195, 0.205, 0.200, 0.190, 0.194, 0.200), (0.135, 0.145, 0.158, 0.150, 0.130, 0.116, 0.112)
def leaf_bag(k, **_):
    # 30 gallon bag of two layers of kraft paper, 40 x 30 cm and 80 high, full to three quarters
    n = 64; T = 2 * math.pi * np.arange(n) / n; ct, st = np.cos(T), np.sin(T); sup = (np.abs(ct) ** 4 + np.abs(st) ** 4) ** -0.25; ex, ey = ct * sup, st * sup          # rounded rectangle: |x/a|^4 + |y/b|^4 = 1
    def ring(z, t=0.0):
        a, b = np.interp(z, BZ, BA) - t, np.interp(z, BZ, BB) - t; P = np.stack([a * ex, b * ey, np.full(n, z)], 1); free = 1 - np.clip((0.200 - np.abs(P[:, 0])) / 0.030, 0, 1) * (P[:, 1] < 0) * np.clip((z - 0.15) / 0.06, 0, 1) * np.clip((0.56 - z) / 0.06, 0, 1); d = (0.0065 * noise(P, 9, k.seed) + 0.0035 * noise(P, 26, 5)) * free * min(1.0, z / 0.05 + 0.1); return P * np.stack([1 + d / a, 1 + d / b, np.ones(n)], 1) + np.stack([0 * ct, 0 * ct, (0.012 * np.sin(2 * T + 0.7) + 0.006 * np.sin(5 * T)) * (z > 0.78)], 1)
    out = [ring(z) for z in (0.0, 0.02, 0.08, 0.16, 0.25, 0.33, 0.42, 0.50, 0.58, 0.66, 0.71, 0.76, 0.80)]; k.loft("kraft_paper", out + [ring(z, 0.0030) for z in (0.80, 0.76, 0.66, 0.58)], caps=True, angle=40, dens=0.3)
    face = lambda P: np.stack([P[:, 0], -np.interp(P[:, 2] + 0.365, BZ, BB) * np.clip(1 - np.abs(P[:, 0] / np.interp(P[:, 2] + 0.365, BZ, BA)) ** 4, 0, 1) ** 0.25 - 0.0020, P[:, 2]], 1); k.stick("#yard_waste", (0, 0, 0.365), w=0.300, nx=16, ny=8, fn=face)          # z 0.255 to 0.475 lies between two knots of the outline, so the print follows the paper
    r = k.r; V = [(0.0, 0.0, 0.0)] + [(0.188 * i / 4 * float(ex[j]), 0.128 * i / 4 * float(ey[j]), 0.0) for i in range(1, 5) for j in range(0, n, 2)]; V = np.array(V); m = n // 2; V[:, 2] = 0.640 + 0.045 * (1 - (V[:, 0] / 0.19) ** 2) + 0.022 * noise(V, 20, 4); F = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)] + [(1 + i * m + j, 1 + (i + 1) * m + j, 1 + (i + 1) * m + (j + 1) % m, 1 + i * m + (j + 1) % m) for i in range(3) for j in range(m)]; k.keep(np_mesh("p", V, F, [(V[e][0], V[e][1]) for f in F for e in f], None, angle=70), "#boot_green", dens=0.2)          # clippings
    for c, h0 in (("^weed_a", 0.17), ("^grass_a", 0.12), ("^weed_b", 0.15), ("^grass_b", 0.11), ("^tomato_old", 0.16)): k.cards(c, [(r.uniform(-0.13, 0.13), r.uniform(-0.07, 0.07), 0.655, h0 * r.uniform(0.8, 1.2), r.uniform(0, 360), r.uniform(-48, 48)) for _i in range(4)])
    for x, y, a, e, l, w in ((-0.06, 0.02, 200, 62, 0.48, 0.0070), (0.05, -0.01, 20, 70, 0.55, 0.0085), (0.09, 0.03, 60, 55, 0.40, 0.0055)):          # prunings of the crape myrtle stick out
        c, s, ce, se = math.cos(RAD(a)), math.sin(RAD(a)), math.cos(RAD(e)), math.sin(RAD(e)); P = [(x + u * l * ce * c, y + u * l * ce * s, 0.60 + u * l * se + 0.010 * math.sin(u * 7)) for u in (0, 0.33, 0.66, 1.0)]; k.tube("@green_twig_oak", P, 1.0, 7, scale=[w, w * 0.9, w * 0.75, w * 0.55], dens=0.5); k.cards("^plantain", [(*P[j], r.uniform(0.05, 0.08), r.uniform(0, 360), r.uniform(20, 80)) for j in (2, 3, 3)])
    k.col((0.375, 0.285, 0.760), (0, 0, 0.3805)); k.done(5.6, "paper", "bag of yard waste", heavy=True, com=(0, 0, 0.30))

def snail(k, **_):
    # shell 19 mm, body 33 mm, on its way to -Y
    b = "#beech_dry"; k.tube(b, [(0, 0.017, 0.0010), (0, 0.008, 0.0024), (0.0004, -0.004, 0.0030), (0, -0.012, 0.0030), (0, -0.016, 0.0036)], 1.0, 9, scale=[0.0008, 0.0033, 0.0038, 0.0028, 0.0018]); k.bend(lambda P: np.stack([P[:, 0], P[:, 1], np.maximum(P[:, 2], 0.0)], 1), 1, 70)
    for s in (-1, 1): k.tube(b, [(s * 0.0010, -0.0160, 0.0046), (s * 0.0030, -0.0200, 0.0098)], 0.00045, 5); k.sphere("#dull_black", 0.0007, (s * 0.0030, -0.0201, 0.0100), n=6)
    n = 34; R = lambda f: 0.0010 + 0.0060 * f ** 1.15; k.tube("#clay_old", [(0.0030 * (1 - f), 0.0030 + R(f) * math.cos(-0.45 * i + 1.9), 0.0112 + R(f) * math.sin(-0.45 * i + 1.9)) for i, f in ((i, i / n) for i in range(n + 1))], 1.0, 8, scale=[0.0008 + 0.0036 * i / n for i in range(n + 1)]); k.bend(lambda P: np.stack([P[:, 0], P[:, 1], np.maximum(P[:, 2], 0.0012)], 1), 1, 60); k.done(0.005, "food_soft", "snail", collider="box", restitution=0.0)

def husk(k, **_):
    """Shell of a cicada, 27 mm, amber, still holding on. y 0 = the wood."""
    c = "brown_tape"; k.sphere(c, 1.0, (0, -0.0085, -0.0040), n=12, scale=(0.0054, 0.0050, 0.0105)); k.sphere(c, 1.0, (0, -0.0095, 0.0060), n=12, scale=(0.0062, 0.0056, 0.0060)); k.sphere(c, 1.0, (0, -0.0082, 0.0118), n=10, scale=(0.0055, 0.0040, 0.0030)); [k.sphere(c, 0.0016, (s * 0.0050, -0.0086, 0.0124), n=8) for s in (-1, 1)]; k.box("#dull_black", (0.0011, 0.0006, 0.0100), (0, -0.0150, 0.0062), bev=0)          # split along the back
    for s in (-1, 1):
        for z0, z1, w, r in ((0.0085, 0.0150, 0.0105, 0.0009), (0.0050, 0.0050, 0.0120, 0.0006), (0.0010, -0.0060, 0.0115, 0.0006)): k.tube(c, [(s * 0.0040, -0.0070, z0), (s * w, -0.0075, (z0 + z1) / 2 + 0.002), (s * w * 0.92, -0.0002, z1)], r, 5)
    k.static()

# ------------------------------------------------------------------ street, ground
def sign(k, what="otter", lean=(0, 0), **_):
    # corrugated plastic 24 x 18 inch, 4 mm, on an H of wire. The wind has bent it a little
    W, H, z0, t = 0.610, 0.457, 0.290, 0.004; bow = lambda x: 0.016 * (x / 0.305) ** 2; X = np.linspace(-W / 2, W / 2, 11); k.loft("white", [[(x, bow(x) - t / 2, z0), (x, bow(x) + t / 2, z0), (x, bow(x) + t / 2, z0 + H), (x, bow(x) - t / 2, z0 + H)] for x in X], angle=30, dens=0.2)
    for s, rot in ((1, 0), (-1, 180)): k.stick("#sign_" + what, (0, 0, z0 + H / 2), (0, 0, rot), w=W - 0.0004, nx=10, ny=1, fn=lambda P, s=s: np.stack([P[:, 0], s * bow(P[:, 0]) - t / 2 - 0.0004, P[:, 2]], 1))
    m = "zinc_screw"; y = bow(0.125)
    for s in (-1, 1): k.tube(m, [(s * 0.125, y, -0.15), (s * 0.125, y, z0 + 0.20)], 0.0017, 6)
    for z in (0.110, 0.262): k.tube(m, [(-0.125, y, z), (0.125, y, z)], 0.0017, 6)
    k.sunk(0.42, "plastic", "yard sign", 0.075, lean, [((W, 0.022, H), (0, 0.007, z0 + H / 2)), ((0.256, 0.006, z0), (0, y, z0 / 2))])

def crown(k, up=False, **_):
    # 32 mm, 21 teeth, bent by the opener
    k.lathe("#red_faded", [(0, 0.0060), (0.0112, 0.0060), (0.0128, 0.0053), (0.0143, 0.0022), (0.0158, 0.0004), (0.0154, 0.0), (0.0138, 0.0020), (0.0123, 0.0046), (0.0108, 0.0053), (0, 0.0053)], n=42); k.bend(lambda P: np.stack([P[:, 0], P[:, 1], P[:, 2] + 0.0016 * np.clip(P[:, 0] / 0.016, 0, 1) ** 2], 1) * (1 + 0.040 * np.cos(21 * np.arctan2(P[:, 1], P[:, 0])) * np.clip((0.0040 - P[:, 2]) / 0.004, 0, 1))[:, None] ** np.array([1, 1, 0]), 1, 50)
    if up: k.pose(turned(180, 0, 0))
    k.done(0.0022, "metal_thin", "bottle cap", collider="hull")

def cup(k, crushed=False, stand=False, **_):
    # paper cup 9 oz with a yellow band: 73 mm at the rim, 92 high
    k.lathe("aged_white", [(0, 0.0045), (0.0250, 0.0045), (0.0258, 0.0), (0.0270, 0.0004), (0.0360, 0.0890), (0.0378, 0.0900), (0.0382, 0.0912), (0.0370, 0.0920), (0.0354, 0.0905), (0.0262, 0.0056), (0, 0.0056)], n=32, dens=0.7); k.lathe("yellow", [(0.0304, 0.0320), (0.0330, 0.0580)], n=32, dens=0.0)          # 0.3 mm over the wall
    if crushed: k.bend(lambda P: np.stack([P[:, 0] * (1 - 0.52 * np.clip(P[:, 2] / 0.05, 0, 1)), P[:, 1] * (1 + 0.24 * np.clip(P[:, 2] / 0.05, 0, 1)) + 0.0040 * np.sin(P[:, 2] * 90), P[:, 2]], 1), 2, 50)
    if not stand: k.pose(turned(0, 86, 0)); k.centre()
    k.done(0.0065, "paper", "paper cup", rest="drop" if stand else "lie", collider="hull")

def tin(k, **_):
    # soda can (66 x 122 mm) that a car drove over: the wall folded to 12 mm, 94 mm wide, both ends flipped up onto it. The sun took the print, nothing to read on it any more
    k.lathe("#red_faded", [(0.0262, 0.0), (0.0331, 0.0090), (0.0331, 0.1080), (0.0270, 0.1200)], n=36, dens=0.8)
    def flat(P):          # the tube lies along X: width from the angle, thickness 10 mm in the folds and 7 in the middle, three soft creases across
        t = np.arctan2(P[:, 1], P[:, 0]); q = np.hypot(P[:, 0], P[:, 1]) / 0.0331; c, s = np.cos(t), np.sin(t); x = P[:, 2] - 0.060; y = 0.047 * np.sign(c) * np.abs(c) ** 0.75 * (0.55 + 0.45 * q) + 0.0030 * np.sin(x * 47 + 0.6)
        return np.stack([x * 0.94, y, 0.0060 + s * (0.0035 + 0.0015 * np.abs(c)) + 0.0011 * np.sin(x * 118 + y * 40)], 1)
    k.bend(flat, 1, 40); m = "zinc_screw"
    for e, tilt in ((-1, 9), (1, -13)):          # 54 mm ends: seam ring and sunken plate, their outer edge on the wall, the inner one 4 to 6 mm up
        i = len(k.parts); k.lathe(m, [(0, 0.0004), (0.0228, 0.0004), (0.0238, 0.0026), (0.0262, 0.0030), (0.0271, 0.0018), (0.0262, 0.0), (0, 0.0)], n=32, dens=0.4)
        M = np.array(turned(0, tilt, 20 * e, (e * 0.0400, 0.0030 * e, 0.0130 + 0.0250 * math.sin(RAD(abs(tilt))) - 0.0035))); q = k.parts[i]; P = get_co(q); set_co(q, P @ M[:3, :3].T + M[:3, 3], 40)
    k.centre(); k.done(0.013, "metal_thin", "crushed can", rest="lie", collider="hull")

def steps(k, what="foot", P=((0, 0, 0, 0, "r"),), scale=1.0, **_):
    """Prints on a hard floor. x, y, turn = where the toes look (degrees from +Y), strength 0 = strong, side r | l for feet."""
    for i, (x, y, a, s, m) in enumerate(P): k.lay(f"%foot_{m}{int(s)}" if what == "foot" else f"%paw_{int(s)}", (x, y, 0.00005 * (i % 3)), a, k=scale)
    k.static()

def prints(k, n=6, w=1.2, d=0.8, **_):
    r = k.r
    for i in range(int(n)): k.lay("%leaf_a" if r.random() < 0.62 else "%leaf_b", (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), 0.0001 * (i % 4)), r.uniform(0, 360), k=r.uniform(0.52, 1.0))
    k.static()

def gum(k, n=12, w=2.4, d=1.0, **_):
    """Trodden flat years ago, grey as the concrete, two still darker."""
    r = k.r
    for i in range(int(n)): q = r.uniform(0.007, 0.015); o = k.lathe("#dull_black" if i % 5 == 0 else "#dull_grey", [(1.0, 0.0), (0.82, 0.0007 / q), (0, 0.0009 / q)], n=11, dens=0.0); f, a = r.uniform(0.65, 1.0), r.uniform(0, 180); k.turn(turned(0, 0, a, (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), 0)) @ Matrix.Diagonal((q, q * f, q, 1)), len(k.parts) - 1)
    k.static()

def flat(what):
    def fn(k, scale=1.0, **_): k.lay("%" + what, k=scale, nx=4, ny=1); k.static()
    return fn

build = assembler({"chalk_box": chalk_box, "rope": rope, "balloon": balloon, "bits": bits, "plane": plane, "magnifier": magnifier, "rock": rock, "stick": stick, "hair_tie": hair_tie, "flipflop": flipflop, "pouch": pouch, "tomato": tomato, "nursery_pot": nursery_pot, "kneeler": kneeler, "gauge": gauge,
                   "leaf_bag": leaf_bag, "snail": snail, "husk": husk, "sign": sign, "crown": crown, "cup": cup, "tin": tin, "steps": steps, "prints": prints, "gum": gum, "skid": flat("skid"), "trail": flat("trail")})
