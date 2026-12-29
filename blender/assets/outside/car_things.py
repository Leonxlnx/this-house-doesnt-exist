"""What lies in the family car. Every one is a prop at rest on z 0. kind:
booster (high back seat of Theo, 45 x 43 x 68 cm, front -Y, its back leans 24 degrees like the seat behind it), shade (sun shade for the windshield, twisted into its ring, lying),
cup (Cardinal Coffee, 16 oz, cold brew, "Mark", a third left; stands), hair_band (Nora's, lying), stickers (sheet with half of the stars gone), wipes (soft pack with a lid)."""
import math, os, sys, hl
_d = os.path.join(hl.ROOT, "blender/assets/cars"); _d in sys.path or sys.path.append(_d)
import numpy as np                                                       # noqa: E402
from cars_common import Part, box, lathe, cyl, tube, loft, prism, picture, smooth, rounded, cap, rotm      # noqa: E402
from carfit_common import cushion_                                       # noqa: E402

META = {"id": "car_things", "size": [0.46, 0.60, 0.70], "room": "garage"}
GAP = 0.0005                                                             # everything floats half a millimetre, then the physics lets it down

def booster(p):
    """Shell of grey plastic, two arm rests with a cup tray, cover of blue cloth, back with head wings."""
    box(p, (0.400, 0.380, 0.105), (0, -0.005, GAP + 0.0525), "k:booster_grey", 0.030, seg=3, taper=(0.94, 0.95)); cushion_(p, 0.370, 0.370, 0.052, (0, -0.012, GAP + 0.105), (-4, 0, 0), "k:booster", 0.010, 0, 24)
    for s in (1, -1):
        box(p, (0.052, 0.255, 0.105), (0.196 * s, 0.030, GAP + 0.130), "k:booster_grey", 0.022, seg=3); box(p, (0.044, 0.205, 0.016), (0.196 * s, 0.030, GAP + 0.186), "k:booster", 0.007, seg=2)
    lathe(p, [(0.040, 0.0), (0.040, 0.050), (0.0375, 0.052), (0.0355, 0.050), (0.0345, 0.006), (0.0, 0.006)], (0.238, -0.110, GAP + 0.060), "k:booster_grey", "z", 26); box(p, (0.040, 0.050, 0.020), (0.206, -0.090, GAP + 0.075), "k:booster_grey", 0.006)          # cup tray, worn by raisins
    with p.fr((0, 0.170, GAP + 0.080), (-24, 0, 0)):                       # back: local z runs up along it, local -y to the child
        box(p, (0.360, 0.040, 0.430), (0, 0.022, 0.215), "k:booster_grey", 0.018, seg=3); box(p, (0.300, 0.036, 0.215), (0, 0.020, 0.500), "k:booster_grey", 0.018, seg=3); B = lambda w, d, h, at, rot: cushion_(p, w, d, h, at, rot, "k:booster", 0.016, 0, 24)
        B(0.340, 0.400, 0.036, (0, -0.002, 0.225), (90, 0, 0)); B(0.250, 0.180, 0.034, (0, 0.000, 0.510), (90, 0, 0))
        for s in (1, -1): box(p, (0.034, 0.125, 0.200), (0.158 * s, -0.030, 0.345), "k:booster", 0.015, (0, 0, -14 * s), seg=3); box(p, (0.032, 0.135, 0.185), (0.134 * s, -0.040, 0.510), "k:booster", 0.015, (0, 0, -12 * s), seg=3); box(p, (0.010, 0.030, 0.052), (0.177 * s, -0.030, 0.420), "k:red_cap", 0.003)          # wings, guides for the belt
def booster_cols(ctx, r):
    ctx.col(r, (0.400, 0.380, 0.140), (0, -0.005, GAP + 0.070)); R = rotm((-24, 0, 0)); O = np.array([0, 0.170, GAP + 0.080])
    for s in (1, -1): ctx.col(r, (0.052, 0.255, 0.050), (0.196 * s, 0.030, GAP + 0.168)); ctx.col(r, (0.034, 0.130, 0.360), tuple(O + R @ np.array([0.148 * s, -0.035, 0.430])), (-24, 0, 0))
    ctx.col(r, (0.360, 0.065, 0.600), tuple(O + R @ np.array([0, 0.010, 0.310])), (-24, 0, 0))

def shade(p):
    """Three turns of sprung wire with silver cloth between them; the turns never lie exactly on each other."""
    t = np.linspace(0, 2 * math.pi, 37)[:-1]; g = np.random.default_rng(4)
    for k, (dx, dy, r) in enumerate(((0.0, 0.0, 0.138), (0.006, -0.004, 0.141), (-0.005, 0.007, 0.137))):
        z = GAP + 0.0045 + 0.0100 * k; a, b = g.uniform(0, 6.28, 2); wave = lambda q: 0.0022 * (1 + np.sin(2 * q + a)) * (k > 0); P = np.stack([dx + r * np.cos(t), dy + r * 1.03 * np.sin(t), z + wave(t)], 1); tube(p, P, 0.0045, "k:trim_dark", 7, closed=True)
        for s in (1, -1):
            R = [np.stack([dx + q * np.cos(t), dy + q * 1.03 * np.sin(t), z + s * 0.0012 + (wave(t) + 0.0016 * np.sin(5 * t + b) * (q < 0.12)) * (q / r) + 0.0012 * np.sin(q * 90 + b)], 1) for q in (r - 0.002, 0.105, 0.070, 0.035)]; loft(p, np.array(R), "k:shade_silver", toward=(0, 0, s), crease=80); cap(p, R[-1], (0, 0, s), "k:shade_silver")
    tube(p, smooth([(-0.150, 0.030, GAP + 0.004), (-0.146, 0.034, GAP + 0.034), (0.0, 0.050, GAP + 0.0365), (0.142, 0.052, GAP + 0.034), (0.147, 0.050, GAP + 0.005)], 5), 0.0024, "k:button", 6)          # elastic band
def cup(p):
    """Paper cup with a flat plastic lid and a straw that somebody chewed on. Print: once round."""
    H, r0, r1 = 0.1180, 0.0295, 0.0440; r = lambda z: r0 + (r1 - r0) * z / H; n = 40; t = np.linspace(0, 2 * math.pi, n + 1); z0, z1 = 0.0100, 0.1137; ring = lambda q, z: np.stack([q * np.cos(t), q * np.sin(t), np.full(n + 1, GAP + z)], 1)
    loft(p, np.array([ring(r(z0), z0), ring(r(0.06), 0.060), ring(r(z1), z1)]), "#cup", closed=False, toward=lambda m: m * [1, 1, 0], crease=60, uv=(np.tile(t / (2 * math.pi), (3, 1)), np.repeat([[0.0], [(0.06 - z0) / (z1 - z0)], [1.0]], n + 1, 1))); lathe(p, [(0.0, 0.0050), (r0 - 0.0015, 0.0050), (r0 - 0.0010, 0.0), (r0, 0.0002), (r(z0), z0)], (0, 0, GAP), "k:paper", "z", 40)
    lathe(p, [(r(z1), z1), (0.0452, z1), (0.0468, z1 + 0.0010), (0.0466, H + 0.0030), (0.0445, H + 0.0052), (0.0425, H + 0.0042), (0.0400, H + 0.0012), (0.0060, H + 0.0014), (0.0040, H + 0.0026)], (0, 0, GAP), "k:milky", "z", 40, crease=45)
    tube(p, smooth([(0.0, -0.001, GAP + 0.070), (0.002, -0.004, GAP + H + 0.002), (0.006, -0.012, GAP + 0.175), (0.010, -0.020, GAP + 0.208)], 4), 0.0029, "k:red_cap", 8)
def hair_band(p):
    t = np.linspace(0, 2 * math.pi, 29)[:-1]; tube(p, np.stack([0.0265 * np.cos(t), 0.0215 * np.sin(t) + 0.003 * np.cos(2 * t), GAP + 0.0026 + 0.0008 * (1 + np.sin(3 * t))], 1), 0.0026, "k:teal", 8, closed=True); cyl(p, 0.0031, 0.009, (0.0265, -0.0045, GAP + 0.0034), "k:satin", "y", 10)
def stickers(p):
    q = rounded([(-0.050, -0.075), (0.050, -0.075), (0.050, 0.075), (-0.050, 0.075)], 0.004, 3); prism(p, q, 0.0006, (0, 0, GAP), "k:paper", r=0.0002); g = np.random.default_rng(8)
    star = lambda r, a: [(r * (1 if k % 2 == 0 else 0.45) * math.cos(a + k * math.pi / 5), r * (1 if k % 2 == 0 else 0.45) * math.sin(a + k * math.pi / 5)) for k in range(10)]
    for i in range(4):
        for j in range(6):
            if g.uniform() < 0.45: cap(p, np.array([(x - 0.036 + 0.024 * i, y - 0.060 + 0.024 * j, GAP + 0.0008) for x, y in star(0.0095, g.uniform(0, 1.2))]), (0, 0, 1), ("k:yellow", "k:teal", "k:orange", "k:purple")[(i + 2 * j) % 4])
def wipes(p):
    cushion_(p, 0.190, 0.105, 0.030, (0, 0, GAP + 0.0110), (0, 0, 6), "k:blue", 0.0, 0, 24)
    with p.fr((0.004, 0.0, GAP + 0.0400), (0, 0, 6)): box(p, (0.088, 0.060, 0.007), (0, 0, 0), "k:white", 0.003, seg=2)

KIND = {"booster": (booster, 4.2, "plastic", "booster seat", None), "shade": (shade, 0.38, "fabric", "sun shade", (0.292, 0.298, 0.036)), "cup": (cup, 0.165, "paper", "cold brew", None), "hair_band": (hair_band, 0.004, "fabric", "hair band", (0.058, 0.050, 0.0066)), "stickers": (stickers, 0.004, "paper", "stickers", (0.100, 0.150, 0.0012)), "wipes": (wipes, 0.21, "plastic", "wipes", (0.186, 0.110, 0.040))}

def build(ctx, seed=0, kind="booster"):
    f, mass, mat, name, size = KIND[kind]; r = ctx.root(kind); p = Part(kind + "_mesh", seed=seed); f(p); p.obj(ctx, r); ctx.hs(r, {"prop": True, "mass": mass, "mat": mat, "collider": "compound", "name": name})
    if kind == "booster": booster_cols(ctx, r)
    elif kind == "cup": ctx.col(r, (0.050, 0.050, 0.060), (0, 0, GAP + 0.030)); ctx.col(r, (0.064, 0.064, 0.064), (0, 0, GAP + 0.090)); ctx.col(r, (0.006, 0.010, 0.085), (0.006, -0.012, GAP + 0.166))
    else: ctx.col(r, size, (0, 0, GAP + size[2] / 2))
    return r
