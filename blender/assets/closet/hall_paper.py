"""Paper goods. kind: pack (Billow, 12 rolls, the film torn open on top: a tub with the lower six rolls in it, the upper ones are kind "roll" and stand at PACK_Z on SPOTS), roll (n: how much is gone), mopsy (paper towels: n 0 new in its film, 1 half used without),
bagstack (folded paper bags from the market, kept for no reason), vacbags (box of vacuum bags, open), heatbox lives in hall_care. Origin: base, middle; front -Y."""
import math
import numpy as np
import hl
from hall_kit import st, assembler
META = {"id": "hall_paper", "size": [0.334, 0.224, 0.20], "room": "f2_hall"}
R, H = 0.0530, 0.1000                                  # 176 sheets, 106 mm across, 100 mm high
PACK = (0.334, 0.224); PACK_Z = 0.1025                 # upper side of the lower layer
SPOTS = [(x, y) for y in (-0.0545, 0.0545) for x in (-0.109, 0.0, 0.109)]

def _roll(k, r, h, at, end, side="%fibre", tail=0.0085):
    """Standing roll: layers at both ends as pictures, a dark cardboard core, the last sheet hangs a finger wide."""
    x, y, z = at; k.cyl(side, r, h, at, n=22, bev=0.0016, dens=0.10)
    k.disc(end, 0.5, 0.5, 0.490, 0.490, r * 0.965, (x, y, z + h + 0.0003), (-90, 0, k.r.uniform(0, 360)), 22)          # cut out round: the corners of the square picture would stick out of the roll
    t = k.r.uniform(0, 6.28); G = []                       # tail: follows the roll, then stands off
    for j in range(3):
        row = []
        for i in range(5): u = i / 4; a = t + u * 0.62; q = r + 0.0008 + tail * u ** 2.2; row.append((x + q * math.cos(a), y + q * math.sin(a), z + 0.0012 + (h - 0.0024) * j / 2))
        G.append(row)
    k.grid(side, G, 0.0005, dens=0)

def roll(k, n=0, packed=False, **_):
    """n 0 full, 1 and 2 begun. packed: fresh out of the film, its last sheet still glued down, pressed a little by its neighbours (they stand 109 mm apart, a roll that sticks out would push them out of the pack)."""
    r = (R, 0.0440, 0.0355)[n % 3] * (0.975 if packed else 1); _roll(k, r, H, (0, 0, 0), "%tp_end", tail=0.0002 if packed else 0.0085); k.done((0.105, 0.070, 0.045)[n % 3], "paper", "toilet paper", collider="hull", friction=0.9)

def pack(k, **_):
    w, d = PACK; h = 0.158; t = 0.0009; r = k.r; k.keep(st.tray_mesh("p", [(w - 0.014, d - 0.014, 0.0, 0.020), (w, d, 0.010, 0.026), (w, d, h * 0.5, 0.026), (w - 0.002, d - 0.002, h, 0.026)], t), "%film_blue", dens=0.05)
    k.picture("%tp_front", w - 0.056, 0.128, (0, -d / 2 - 0.0008, 0.080), nx=8, ny=3, fn=lambda P: P + np.stack([0 * P[:, 0], -0.0010 * (1 + np.sin(P[:, 0] * 70) * np.cos(P[:, 2] * 60)), 0 * P[:, 0]], 1))
    k.picture("%tp_side", d - 0.056, 0.128, (w / 2 + 0.0008, 0, 0.080), (0, 0, 90)); k.picture("%tp_side", d - 0.056, 0.128, (-w / 2 - 0.0008, 0, 0.080), (0, 0, -90))
    k.box("%fibre", (w - 0.012, d - 0.012, 0.095), (0, 0, 0.0525), bev=0.018, segs=2, dens=0.10)          # the lower six, only their upper ends show
    for x, y in SPOTS: k.disc("%tp_end", 0.5, 0.5, 0.490, 0.490, R * 0.98, (x, y, PACK_Z - 0.0016), (-90, 0, r.uniform(0, 360)), 22)
    # torn film: five tongues of different length bent outwards over the edge, one long strip in front
    for i, (px, py, yaw, bw, L, drop) in enumerate(((-0.085, -d / 2, 0, 0.110, 0.070, 0.8), (0.055, -d / 2, 0, 0.120, 0.034, 0.5), (w / 2, 0.010, 90, 0.130, 0.050, 0.6), (-w / 2, -0.012, -90, 0.110, 0.028, 0.3), (0.020, d / 2, 180, 0.190, 0.040, 0.2))):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); G = []
        for j in range(4):
            v = j / 3; a = drop * 2.6 * v; row = []
            for m in range(5): u = m / 4 * 2 - 1; x = u * bw / 2 * (1 - 0.55 * v ** 1.5) + 0.006 * math.sin(3 * v + i); o = L * (0.35 * v + 0.35 * math.sin(a) * v) + 0.003 * math.sin(u * 5 + i) * v + 0.0004; z = h - 0.001 + L * (math.sin(min(a, 1.4)) * 0.45 - 0.75 * drop * v * v) * (1 if j else 0) + 0.003 * math.sin(u * 7 + 2 * i) * v; row.append((px + x * c + o * s, py + x * s - o * c, z))
            G.append(row)
        k.grid("%film_blue", G, 0.0005, dens=0)
    k.col((w - 0.012, d - 0.012, 0.1017), (0, 0, 0.05135))
    for s in (-1, 1): k.col((0.004, d - 0.030, h), (s * (w / 2 - 0.002), 0, h / 2)); k.col((w - 0.030, 0.004, h), (0, s * (d / 2 - 0.002), h / 2))
    k.done(0.66, "paper", "toilet paper", friction=0.7)

def mopsy(k, n=0, **_):
    """2 ply, 11 in high. New: r 66 mm in printed film, gathered at both ends. Used: r 46, the quilted paper, the last sheet hangs."""
    h = 0.280
    if n % 2 == 0:
        r = 0.0660; k.lathe("%film_white", [(0, 0.004), (0.020, 0.004), (r - 0.007, 0.0004), (r, 0.006), (r, h - 0.006), (r - 0.007, h), (0.022, h - 0.004), (0.016, h - 0.006), (0.010, h - 0.001), (0, h - 0.001)], n=26, dens=0.14); k.wrap("%mop_wrap", r + 0.0005, h - 0.024, (0, 0, 0.012), n=26); m = 0.31
    else: r = 0.0460; _roll(k, r, h, (0, 0, 0), "%mop_end", "%mop_paper"); m = 0.15
    k.done(m, "paper", "paper towels", collider="hull", friction=0.8)

def bagstack(k, n=9, **_):
    """Paper bags folded flat, standing on their long side between two other things: 30 x 7 (fanned) x 34 cm. The one in front shows its print."""
    r = k.r; y = -0.020
    for i in range(n):
        w, h = 0.300 + r.uniform(-0.012, 0.004), 0.335 + r.uniform(-0.030, 0.006); a = r.uniform(-1.6, 1.6); x = r.uniform(-0.010, 0.010); ph = r.uniform(0, 6)
        def fn(P, ph=ph): return P + np.stack([0 * P[:, 0], 0.0016 * np.sin(P[:, 0] * 24 + ph) * np.clip(P[:, 2] + 0.02, 0, 1) * 6, 0 * P[:, 0]], 1)
        k.picture("%bag_kraft" if i == 0 else "kraft_paper", w, h, (x, y, h / 2 + abs(math.sin(math.radians(a))) * w / 2), (0, a, 0), 4, 3, fn); k.soft("kraft_paper", (w - 0.001, 0.0030, h - 0.001), (x, y + 0.0020, h / 2 + abs(math.sin(math.radians(a))) * w / 2), (0, a, 0), r=0.0012, step=0.12, segs=1, deform=fn, dens=0.7); y += 0.0046
    k.col((0.290, y + 0.022, 0.320), (0, (y - 0.022) / 2, 0.160)); k.done(0.055 * n, "paper", "paper bags", friction=0.8)

def vacbags(k, **_):
    """Six bags of type C for the vacuum, one is out: the lid stands open."""
    w, d, h = 0.155, 0.062, 0.183; k.carton("%vac_bags", w, d, h, "%felt_red", None, None, dent=0.004); k.grid("%felt_red", [[(x, d / 2 - 0.0006 + 0.030 * v, h - 0.001 + 0.045 * v - 0.012 * v * v) for x in (-w / 2, -w / 6, w / 6, w / 2)] for v in (0, 0.5, 1)], 0.0006, dens=0)
    k.soft("$paper", (w - 0.016, d - 0.014, 0.012), (0, 0, h + 0.0040), (0, 1.5, 0), r=0.004, step=0.05, dens=0.1); k.col((w, d, h), (0, 0, h / 2)); k.done(0.21, "cardboard", "vacuum bags")

build = assembler({"pack": pack, "roll": roll, "mopsy": mopsy, "bagstack": bagstack, "vacbags": vacbags})
TRY = [{"kind": "pack"}, {"kind": "roll"}, {"kind": "roll", "n": 1}, {"kind": "mopsy"}, {"kind": "mopsy", "n": 1}, {"kind": "bagstack"}, {"kind": "vacbags"}]
