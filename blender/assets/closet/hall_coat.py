"""What hangs in the coat closet besides the wool coats (closet/garment). kind: puffer (quilted winter jacket, look orange black teal green, size 1 adult, 0.78 child, mittens="purple": a pair on a string through its sleeves), vest (the same without sleeves), rain (child's yellow raincoat with a hood), bag (garment bag with the concert dress in it),
wire (empty wire hanger; paper=True: still with the paper cape of the cleaners on it, lie=True: fallen on the floor), plastic (empty tubular hanger).
Origin like closet/garment: middle of the rod (rod along Y, radius 15.5 mm), wide along X, faces -Y, "hang" on the rod. PACK[kind] = room it needs on the rod, BACK[kind] = how much further it reaches behind the rod than in front of it (the hood)."""
import math
import numpy as np
import hl
from hall_kit import st, ROD_R, assembler
META = {"id": "hall_coat", "size": [0.60, 0.13, 0.80], "room": "f1_foyer"}
PACK = {"puffer": 0.128, "vest": 0.118, "rain": 0.126, "bag": 0.085, "wire": 0.020, "plastic": 0.026}
BACK = {"rain": 0.038}
LOOK = {"orange": "%nylon_orange", "black": "%nylon_black", "teal": "%abs_teal", "green": "%nylon_green"}

def hook(k, cell="chrome", r=0.0019, neck=-0.088):
    """The hook lies on the rod and goes down into the collar (same curve as garment.hanger)."""
    rh = 0.0215; zc = ROD_R - rh + r; a = [math.radians(q) for q in np.linspace(205, -90, 16)]
    k.tube(cell, [(rh * math.cos(q), 0, zc + rh * math.sin(q)) for q in a] + [(0, 0, zc - rh - 0.012), (0, 0, neck)], r, 6)

def ring(a, b, z, n=24, p=2.6, x=0.0, y=0.0, wave=None):
    """Super ellipse, half axes a and b, seen from above."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); w = 1 + (wave(t) if wave else 0); out.append((x + a * w * math.copysign(abs(c) ** (2 / p), c), y + b * w * math.copysign(abs(s) ** (2 / p), s), z))
    return out

def jacket(k, cell, s=1.0, L=0.66, amp=0.0, trim="black", hood=False, zip_=True, sleeves=True):
    """Body, two sleeves, collar. amp: how far the quilting swells between its seams: 11 bands on the body, 10 on a sleeve, four sections each so that every seam gets its own section. k.front = the points down the middle of the front."""
    r = k.r; ph = r.uniform(0, 6); top, lean = -0.088, r.uniform(-0.012, 0.012); N = 44 if amp else 16; A = np.interp; prof = ([0, 0.05, 0.11, 0.24, 0.6, 0.93, 1.0], [0.062, 0.120, 0.196, 0.226, 0.236, 0.236, 0.216], [0.044, 0.050, 0.054, 0.052, 0.050, 0.052, 0.044]); S = []
    puff = lambda v, n: amp * abs(math.sin(math.pi * v * n)) ** 0.6
    for i in range(N + 1):
        v = i / N; z = v * L; a, b = A(v, prof[0], prof[1]) * s, A(v, prof[0], prof[2]) * s
        S.append([(x + lean * v, y + 0.010 * v * math.sin(ph), top - z - (0.10 * s * (abs(x) / (0.21 * s)) ** 1.5 * max(0.0, 1 - v / 0.12) if v < 0.12 else 0)) for x, y, _ in ring(a, b + puff(v, 11) * min(1, v * 8), 0, 24, 2.5, wave=lambda t, v=v: 0.035 * (v ** 0.7) * math.sin(4 * t + ph + 2 * v) * (0.35 if amp else 1.0))])
    k.loft(cell, S, angle=72, dens=0.05)
    for q in (-1, 1) if sleeves else ():               # sleeves hang from the shoulder, elbows a little forward, the head is round
        P = []; m = 40 if amp else 14; Ls = L * 0.92; bend = r.uniform(0.7, 1.3)
        for i in range(m + 1): v = i / m; z = top - 0.070 * s - v * Ls; cx = q * s * A(v, [0, 0.12, 0.5, 1], [0.176, 0.222, 0.244, 0.236]) + lean * v; cy = -0.022 * s * bend * math.sin(v * 2.4) * v; ra = s * A(v, [0, 0.03, 0.10, 0.5, 0.93, 0.95, 1], [0.010, 0.036, 0.050, 0.046, 0.040, 0.031, 0.031]) + puff(v, 10) * 0.5 * (0.02 < v < 0.93); P.append(ring(ra * 0.80, ra * 1.02, z, 12, 2.1, cx, cy))
        k.loft(cell, P, angle=72, dens=0.05); e = np.array(P[-1]).mean(0); k.cuff = {**getattr(k, "cuff", {}), q: (float(e[0]), float(e[1]), float(e[2]) - 0.0245)}; k.lathe(trim, [(0.0225 * s, 0.024), (0.0225 * s, 0.002), (0.0255 * s, 0), (0.0285 * s, 0.001), (0.0285 * s, 0.024), (0.0265 * s, 0.025)], (e[0], e[1], e[2] - 0.0245), n=12, dens=0)
    k.keep(st.tray_mesh("p", [(0.128 * s, 0.092 * s, 0, 0.040 * s), (0.146 * s, 0.108 * s, 0.026, 0.048 * s), (0.140 * s, 0.104 * s, 0.058 * s, 0.046 * s)], 0.0065 if amp else 0.0030), cell, dens=0.05); k.turn(st.Matrix.Translation((0, 0.004, top - 0.022)), len(k.parts) - 1)
    for q in (-1, 1) if not sleeves else ():           # armholes: a dark oval that follows the side of the body, with a binding round it
        def hole(t, u): z = (0.155 + 0.085 * t * math.sin(u)) * s; y = 0.036 * s * t * math.cos(u); v = z / L; aa, bb = A(v, prof[0], prof[1]) * s, A(v, prof[0], prof[2]) * s + puff(v, 11); return (q * (aa * (1 - abs(y / bb) ** 2.5) ** 0.4 + 0.0016) + lean * v, y + 0.010 * v * math.sin(ph), top - z)
        U = [2 * math.pi * i / 14 for i in range(15)]; k.grid("black", [[hole(t, u) for u in U] for t in (0.02, 0.55, 0.96)], 0.0008, dens=0); k.tube(trim, [hole(1.0, u) for u in U[:-1]], 0.0046, 5, closed=True, dens=0)
    k.front = front = [min((p for p in q), key=lambda p: p[1] + 4 * abs(p[0] - lean * i / N)) for i, q in enumerate(S)]
    if zip_: k.tube(trim, [(p[0], p[1] - 0.0008, p[2]) for p in front[2:]], 0.0036, 4, dens=0); p = front[3]; k.box("steel", (0.006, 0.0025, 0.024), (p[0], p[1] - 0.0052, p[2] - 0.010), (0, 6, 0), bev=0.0008, segs=1)
    for q in (-1, 1): p = S[int(N * 0.70)][{-1: 15, 1: 21}[q]]; k.tube(trim, [(p[0], p[1] - 0.001, p[2] + 0.050), (p[0] + q * 0.020, p[1] - 0.0005 + 0.002, p[2] - 0.050)], 0.0026, 4, dens=0)          # pocket slits
    if hood: k.soft(cell, (0.215 * s, 0.036, 0.200 * s), (0, 0.050 * s + 0.017, top - 0.075 * s), (5, 0, 0), r=0.016, step=0.05, segs=2, deform=lambda P: P + np.stack([0 * P[:, 0], 0.005 * np.sin(P[:, 0] * 28 + 1) * (P[:, 2] < 0.02), -0.02 * (np.abs(P[:, 0]) / 0.1) ** 2], 1), dens=0.05)
    return L

def _hang(k, w, d, L, mass, name): k.col((w, d, L), (0, 0, -0.105 - L / 2)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": mass, "mat": "fabric", "collider": "compound", "name": name, "hang": [0, 0, ROD_R], "friction": 0.9})

def _strung(k, size, q, tone):
    """Mittens on a string that runs through the sleeves, so that they come home again: one hangs from each cuff, the left one lower."""
    for i, (s, drop) in enumerate(((-1, 0.030), (1, 0.052))):
        x, y, z = k.cuff[s]; z1 = z - drop * size; k.cord("%string", [(x, y, z + 0.020), (x + s * 0.004, y - 0.004, z - 0.006), (x + s * 0.003, y - 0.004, z1 + 0.004)], 0.0016, 4, 3); a = k.mitten("%knit_" + tone, "%knit_grey", q, s)
        k.turn(st.Matrix.Translation((x + s * 0.003, y - 0.004, z1)) @ st.Matrix.Rotation(math.radians(12 * s + 4), 4, "Z") @ st.Matrix.Rotation(math.radians(90 + 5 * s), 4, "X") @ st.Matrix.Translation((0, -0.082 * q, -0.009)), a)

def puffer(k, look="orange", size=1.0, mittens=None, **_):
    hook(k); L = jacket(k, LOOK[look], size, 0.66 * size, 0.017 * size)
    if mittens: _strung(k, size, 0.88, mittens)
    _hang(k, 0.52 * size, 0.105 * size, L, 0.85 * size, "winter jacket")
def vest(k, look="green", size=1.0, **_): hook(k); L = jacket(k, LOOK[look], size, 0.62 * size, 0.014 * size, sleeves=False); _hang(k, 0.42 * size, 0.100 * size, L, 0.55 * size, "quilted vest")

def rain(k, **_):
    hook(k, "blue", 0.0028); L = jacket(k, "yellow", 0.80, 0.56, 0.0, "aged_white", True, False)
    for i in range(5): p = k.front[3 + 3 * i]; k.cyl("steel", 0.0062, 0.0034, (p[0], p[1] - 0.0008, p[2]), axis="y", n=10, dens=0, origin="center")          # snaps, on the skin of the coat
    k.col((0.150, 0.030, 0.150), (0, 0.060, -0.150)); _hang(k, 0.42, 0.075, L, 0.32, "raincoat")

def bag(k, note=True, **_):
    """Garment bag 58 x 105 cm, zip in the middle, the dress makes it bulge below. note: Jess's reminder on a safety pin."""
    hook(k); r = k.r; ph = r.uniform(0, 6); S = []; L = 1.04
    for i in range(17):
        v = i / 16; a = 0.285 * (0.16 + 0.84 * min(1, v / 0.10) ** 0.75); b = 0.012 + 0.016 * min(1, v / 0.12) + 0.014 * math.sin(math.pi * v ** 1.6); b = b if i < 16 else 0.010
        S.append([(x, y + 0.006 * math.sin(3 * v + ph) * v, -0.086 - (0.0 if i == 0 else 0.012) - v * L - 0.055 * (abs(x) / 0.285) ** 1.6 * max(0.0, 1 - v * 6)) for x, y, _ in ring(a, b, 0, 24, 3.2, wave=lambda t, v=v: 0.05 * v * math.sin(5 * t + ph + 3 * v))])
    k.loft("%nylon_black", S, angle=72, dens=0.05); f = [q[18] for q in S]; k.tube("dark_grey", [(x, y - 0.0010, z) for x, y, z in f[1:]], 0.0036, 4, dens=0); k.box("steel", (0.007, 0.003, 0.026), (f[2][0], f[2][1] - 0.006, f[2][2] - 0.010), (0, -5, 0), bev=0.0008, segs=1)
    if note:
        x, y, z = S[4][16]; y -= 0.0035; k.grid("%tag_dress", [[(x - 0.010 + 0.045 * u, y - 0.0012 - 0.006 * u * u - 0.002 * (1 - v), z - 0.0550 + 0.0550 * v - 0.003 * u) for u in (-1, -0.5, 0, 0.5, 1)] for v in (0, 0.5, 1)], 0.0003, "cover", dens=0, back="$paper"); k.tube("steel", [(x - 0.022, y - 0.0030, z - 0.006), (x - 0.010, y - 0.0036, z - 0.0045), (x + 0.004, y - 0.0030, z - 0.007)], 0.0006, 4, dens=0); k.sphere("steel", 0.0026, (x + 0.005, y - 0.0030, z - 0.007), 8, (1.2, 0.6, 1), dens=0)
    _hang(k, 0.53, 0.070, L, 1.10, "garment bag")

def wire(k, paper=False, lie=False, **_):
    hook(k, "zinc", 0.0013, -0.066); k.tube("zinc", [(0.0014 * math.cos(i * 1.9), 0.0014 * math.sin(i * 1.9), -0.052 - 0.0022 * i) for i in range(13)], 0.0012, 4); k.tube("zinc", [(0, 0, -0.080), (0.100, 0, -0.111), (0.203, 0, -0.143), (0.210, 0, -0.151), (0.200, 0, -0.156), (0, 0, -0.1575), (-0.200, 0, -0.156), (-0.210, 0, -0.151), (-0.203, 0, -0.143), (-0.100, 0, -0.111)], 0.0013, 5, closed=True)
    if lie: k.turn(st.Matrix.Rotation(math.radians(90), 4, "X")); k.done(0.05, "metal_thin", "hanger", collider="hull"); return          # it slipped off and nobody bent down for it; origin below the middle of its hook
    if paper: _cape(k)
    _empty(k, 0.05)

def plastic(k, look="sky", **_): hook(k, look, 0.0034, -0.076); k.tube(look, [(0, 0, -0.080), (0.110, 0, -0.106), (0.190, 0, -0.136), (0.205, 0, -0.150), (0.190, 0, -0.160), (0, 0, -0.1610), (-0.190, 0, -0.160), (-0.205, 0, -0.150), (-0.190, 0, -0.136), (-0.110, 0, -0.106)], 0.0046, 7, closed=True); _empty(k, 0.06)
def _cape(k):
    """The printed paper the cleaners fold over a wire hanger: 40 cm wide, open below, longer in front, one corner bent up by the next coat."""
    X = np.linspace(-0.198, 0.198, 9); top = lambda x: -0.0785 - 0.31 * abs(x)
    for y, L, cell in ((-1, 0.118, "%cleaners"), (1, 0.104, "$paper")):
        G = [[(x * (1 + 0.012 * v), y * (0.0030 + 0.0100 * v ** 1.4 + 0.0025 * v * math.sin(9 * x + 1.7)) - (0.030 * v * max(0.0, (x - 0.12) / 0.078) ** 2 if y < 0 else 0), top(x) - v * (L - 0.06 * abs(x))) for x in X] for v in (1.0, 0.75, 0.5, 0.25, 0.0)]; k.grid(cell, G, 0.0003, "cover", dens=0.3, back="$paper")

def _empty(k, m): k.col((0.40, 0.012, 0.030), (0, 0, -0.140)); k.col((0.012, 0.008, 0.070), (0, 0, -0.060)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": m, "mat": "plastic", "collider": "compound", "name": "hanger", "hang": [0, 0, ROD_R]})

build = assembler({"puffer": puffer, "vest": vest, "rain": rain, "bag": bag, "wire": wire, "plastic": plastic})
TRY = [{"kind": "puffer"}, {"kind": "puffer", "look": "teal", "size": 0.78, "mittens": "purple"}, {"kind": "rain"}, {"kind": "bag"}, {"kind": "wire"}, {"kind": "wire", "paper": True}, {"kind": "wire", "lie": True}, {"kind": "plastic"}, {"kind": "vest"}]
