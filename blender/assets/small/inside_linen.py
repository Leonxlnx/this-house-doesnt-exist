"""Folded kitchen and bath cloth, few triangles: every fold is one soft flat roll. Front (the fold one sees) at -Y, lies flat, middle over the origin. kind:
towel (n 0 blue stripes, 1 red check, 2 lemons, 3 waffle, 4 plain linen), towel_roll (rolled up), napkin (n), mitt (n), potholder (n), tablecloth, hand_towel (n), washcloth (n), apron."""
import math
import hl
from inside_parts import assembler
META = {"id": "inside_linen", "size": [0.24, 0.17, 0.026], "room": "f1_kitchen"}
CLOTH = ["$towel_stripe", "$towel_check", "$towel_lemon", "@k_waffle", "@k_linen"]
TERRY = ["@k_terry", "terry_blue", "terry_grey", "terry_yellow"]

def stack(k, cell, w, d, T, turn=1.6, slip=0.004, nx=5, z=0.0):
    """Folds on top of each other from below, each a little turned and shifted; the front edges stay nearly in line, the back ones do not."""
    r = k.r
    for t in T: q = r.uniform(-1, 1); k.lobe(cell, w * (1 - 0.02 * r.random()), d * (1 - 0.05 * r.random()), t, (r.uniform(-1, 1) * slip, -abs(q) * slip * 0.4, z), r.uniform(-1, 1) * turn, nx, wave=min(0.0016, t * 0.16)); z += t * 0.94
    return z

def towel(k, n=0, **_): stack(k, CLOTH[n % 5], 0.236, 0.166, (0.0080, 0.0070, 0.0075)); k.done(0.085, "fabric", "dish towel", collider="box", friction=1.0)
def napkin(k, n=0, **_): stack(k, ["@k_linen", "@liv_linen_rust", "@liv_linen_blue"][n % 3], 0.130, 0.130, (0.0062, 0.0058), 2.5, 0.002, 4); k.done(0.032, "fabric", "napkin", collider="box", friction=1.0)
def tablecloth(k, n=0, **_): stack(k, ["@liv_linen_white", "$towel_check"][n % 2], 0.350, 0.272, (0.0115, 0.0105, 0.0120, 0.0100), 1.0, 0.005, 6); k.done(0.480, "fabric", "tablecloth", collider="box", friction=1.0)
def hand_towel(k, n=0, **_): stack(k, TERRY[n % 4], 0.276, 0.196, (0.0150, 0.0145, 0.0150), 1.4, 0.005); k.done(0.190, "fabric", "hand towel", collider="box", friction=1.0)
def washcloth(k, n=0, **_): stack(k, TERRY[(n + 1) % 4], 0.148, 0.148, (0.0105, 0.0095), 2.6, 0.003, 4); k.done(0.045, "fabric", "washcloth", collider="box", friction=1.0)
def apron(k, **_):
    z = stack(k, "@shm_twill_navy", 0.236, 0.196, (0.0090, 0.0080, 0.0070), 2.4, 0.006); k.tube("@k_linen", [(-0.060, -0.100, 0.0100), (-0.020, -0.060, z + 0.0014), (0.050, -0.030, z + 0.0012), (0.085, 0.020, z + 0.0012), (0.040, 0.050, z + 0.0014), (-0.030, 0.030, z + 0.0012)], 0.0030, n=5, smooth=3, scale=None); k.done(0.210, "fabric", "apron", collider="box", friction=1.0)

def towel_roll(k, n=0, **_):
    c = CLOTH[n % 5]; r = 0.0270; L = 0.172; S = []
    for i in range(7): u = i / 6 * 2 - 1; q = r * (1 - 0.05 * abs(u) ** 6); S.append([(u * L / 2, q * math.cos(a) * (1.10 + 0.02 * math.sin(3 * a + u)), q * 0.98 + q * math.sin(a) * 0.96) for a in [2 * math.pi * j / 12 for j in range(12)]])
    k.loft(c, S, angle=62, dens=0.25); k.lobe(c, L * 0.97, 0.036, 0.0036, (0.002, -0.020, 0.030), 1.5, 4, wave=0.0008)
    for s in (-1, 1): k.tube(c, [(s * (L / 2 + 0.0004), (r - 0.007 - 0.0016 * j) * math.cos(j * 0.9), r + (r - 0.007 - 0.0016 * j) * math.sin(j * 0.9)) for j in range(12)], 0.0013, n=4)
    k.done(0.085, "fabric", "dish towel", collider="hull")

def mitt(k, n=0, **_):
    c = ["terry_grey", "$towel_check", "red"][n % 2]; o = [(-0.066, -0.145), (0.066, -0.145), (0.070, -0.040), (0.084, 0.010), (0.083, 0.052), (0.068, 0.066), (0.056, 0.050), (0.048, 0.020), (0.052, 0.080), (0.040, 0.124), (0.010, 0.143), (-0.030, 0.138), (-0.058, 0.105), (-0.068, 0.030)]
    k.loft(c, [[((x + 0.004) * e - 0.004, y * e, z) for x, y in o] for z, e in ((0.0, 0.93), (0.006, 0.99), (0.016, 1.0), (0.027, 0.97), (0.032, 0.86))], angle=70, dens=0.2); k.box("white" if n % 2 == 0 else "$pill_red", (0.134, 0.014, 0.0330), (0, -0.139, 0.0165), bev=0.004, segs=1); k.tube("white", [(0.060, -0.146, 0.016), (0.072, -0.150, 0.018), (0.070, -0.138, 0.020)], 0.0016, n=4); k.done(0.075, "fabric", "oven mitt", collider="hull")

def potholder(k, n=0, **_):
    c = ["$towel_check", "$towel_lemon", "terry_yellow"][n % 3]; k.lobe(c, 0.182, 0.182, 0.0110, (0, 0, 0), 0, 6, wave=0.0018)
    for s in (-1, 1): k.tube("$pill_red" if n % 3 == 0 else "$paper", [(s * 0.090, -0.088, 0.0056), (s * 0.0915, 0.0, 0.0066), (s * 0.090, 0.088, 0.0056)], 0.0030, n=5)
    k.done(0.048, "fabric", "pot holder", collider="box", friction=1.0)

build = assembler({"towel": towel, "towel_roll": towel_roll, "napkin": napkin, "mitt": mitt, "potholder": potholder, "tablecloth": tablecloth, "hand_towel": hand_towel, "washcloth": washcloth, "apron": apron})
