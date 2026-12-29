"""Underwear and socks as they lie in a drawer after a few weeks: rolled, folded once, slid together. Few triangles (100 to 500). kind:
sock_roll (n colour: a pair turned over itself), sock_flat (pair folded once), sock_one (a single one, lost), brief (n), boxer (n), bra (n: cups nested), tights (ball), camisole (n), pyjama (n), swim (n), tee (n: folded T-shirt), shorts (n).
s: the same thing smaller, for a child (0.74 = Theo, size 8)."""
import math
import hl
from mathutils import Matrix
from inside_linen import stack
from inside_parts import assembler
META = {"id": "inside_clothes", "size": [0.09, 0.07, 0.056], "room": "f2_primary"}
SOCK = ["@bed_jersey_black", "@shm_knit_grey", "$cotton", "@shm_knit_navy", "$stripe_fine", "@bed_jersey_olive", "$dots", "@bed_jersey_grey"]
SOFT = ["@bed_jersey_black", "$cotton", "$dots", "$stripe_fine", "@bed_jersey_grey", "$nude", "@shm_jersey_blue"]

def sock_roll(k, n=0, **_):
    c = SOCK[n % 8]; a0, b, h = 0.0430, 0.0335, 0.0260; r = k.r; S = []
    for i in range(9):          # a bean: the cuff turned over the rest, a mouth on one end
        t = i / 8; x = (t * 2 - 1) * a0; q = max(0.0, 1 - (t * 2 - 1) ** 2) ** 0.42; q = max(q, 0.20) * (1 + 0.05 * math.sin(i * 1.9 + n)); S.append([(x, b * q * math.cos(a) * (1 + 0.04 * math.sin(2 * a + n)) + 0.004 * math.sin(t * 5), h + h * q * math.sin(a) * (0.94 if math.sin(a) > 0 else 1.0)) for a in [2 * math.pi * j / 12 for j in range(12)]])
    k.loft(c, S, angle=80, dens=0.25); k.sweep(c, [(a0 * 0.30 + 0.002 * math.sin(3 * a), b * 1.01 * math.cos(a), h + h * 1.00 * math.sin(a)) for a in [2 * math.pi * j / 14 for j in range(14)]], hl.circle(0.0028, 5), closed=True, up=(1, 0, 0)); k.done(0.052, "fabric", "socks", collider="hull")

def sock_flat(k, n=0, **_): stack(k, SOCK[n % 8], 0.086, 0.140, (0.0062, 0.0056, 0.0060), 3.5, 0.005, 4); k.done(0.050, "fabric", "socks", collider="box", friction=1.0)

def sock_one(k, n=0, **_):
    c = SOCK[n % 8]; p = [(-0.034, -0.090), (-0.030, -0.020), (-0.026, 0.030), (-0.010, 0.058), (0.020, 0.066), (0.044, 0.060)]; S = []; m = len(p)
    for i, (x, y) in enumerate(p):
        a, b = p[max(i - 1, 0)], p[min(i + 1, m - 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]); nx, ny = (b[1] - a[1]) / l, -(b[0] - a[0]) / l; w = [0.076, 0.078, 0.082, 0.088, 0.078, 0.046][i]; t = [0.0060, 0.0075, 0.0090, 0.0130, 0.0100, 0.0060][i]; S.append([(x + nx * u, y + ny * u, 0.0002 + t / 2 + v) for u, v in hl.rounded_rect(w, t, t * 0.46, 1)])
    k.loft(c, S, angle=75, dens=0.25); k.middle(); k.done(0.024, "fabric", "sock", collider="hull")

def brief(k, n=0, **_):
    c = SOFT[n % 7]; stack(k, c, 0.100, 0.080, (0.0078, 0.0070, 0.0078), 5, 0.004, 4); k.box("white" if n % 2 else "black", (0.090, 0.0060, 0.0014), (0.002, -0.036, 0.0222), (12, 0, 3), bev=0, segs=1); k.done(0.030, "fabric", "briefs", collider="box", friction=1.0)

def boxer(k, n=0, **_):
    c = ["$boxer_plaid", "@bed_jersey_grey", "$stripe_fine", "@shm_twill_navy"][n % 4]; z = stack(k, c, 0.156, 0.194, (0.0078, 0.0070, 0.0066), 2.4, 0.005, 5); k.box(["$navy", "black", "white", "dark_grey"][n % 4], (0.148, 0.026, 0.0012), (0.0, -0.078, z + 0.0002), (0, 0, 1.2), bev=0, segs=1); k.done(0.070, "fabric", "boxer shorts", collider="box", friction=1.0)

def bra(k, n=0, **_):
    c = ["$nude", "@bed_jersey_black", "$cotton"][n % 3]
    for i, (x, y, z, e) in enumerate(((-0.030, 0.004, 0.0, 1.0), (0.030, -0.004, 0.0060, 0.97))): k.lathe(c, [(0.0600 * e, 0.0), (0.0600 * e, 0.0030), (0.0540 * e, 0.0250), (0.0380 * e, 0.0460), (0.0160 * e, 0.0570), (0, 0.0590), (0, 0.0560), (0.0150 * e, 0.0540), (0.0360 * e, 0.0435), (0.0510 * e, 0.0235), (0.0560 * e, 0.0015), (0.0600 * e, 0.0)], (x, y, z), n=18, dens=0.2)
    for s in (-1, 1): k.sweep(c, [(s * 0.030, 0.050, 0.030), (s * 0.055, 0.060, 0.012), (s * 0.080, 0.030, 0.0030), (s * 0.084, -0.020, 0.0030), (s * 0.050, -0.058, 0.0036)], [(-0.006, 0), (0.006, 0), (0.006, 0.0014), (-0.006, 0.0014)], smooth=3)
    k.middle(); k.done(0.065, "fabric", "bra", collider="hull")

def tights(k, n=0, **_):
    c = ["@bed_jersey_black", "$nude"][n % 2]; P = [(0.036 * math.cos(i * 0.92) * (1 - 0.012 * i), 0.029 * math.sin(i * 0.92 + 0.2) * (1 - 0.010 * i), 0.0135 + 0.0105 * (i // 5) + 0.003 * math.sin(i * 1.7)) for i in range(19)]; k.tube(c, P, 0.0125, n=6, smooth=2, scale=[1.0 + 0.16 * math.sin(i * 0.9) for i in range(len(hl.catmull(P, 2)))]); k.middle(); k.done(0.055, "fabric", "tights", collider="hull")

def camisole(k, n=0, **_):
    c = ["@bed_jersey_white", "$dots", "@bed_jersey_navy"][n % 3]; z = stack(k, c, 0.176, 0.146, (0.0062, 0.0058), 3, 0.006, 5)
    for s in (-1, 1): k.sweep(c, [(s * 0.030, 0.050, z + 0.0004), (s * 0.045, 0.010, z + 0.0008), (s * 0.028, -0.040, z + 0.0004)], [(-0.0035, 0), (0.0035, 0), (0.0035, 0.0009), (-0.0035, 0.0009)], smooth=3)
    k.done(0.080, "fabric", "camisole", collider="box", friction=1.0)

def pyjama(k, n=0, **_): stack(k, ["$stripe_fine", "@shm_plaid", "$boxer_plaid"][n % 3], 0.244, 0.204, (0.0120, 0.0105, 0.0110, 0.0085), 1.8, 0.006, 6); k.done(0.320, "fabric", "pyjamas", collider="box", friction=1.0)

def swim(k, n=0, **_):
    c = ["$coral", "@bed_jersey_navy", "$dots"][n % 3]; z = stack(k, c, 0.136, 0.104, (0.0070, 0.0078, 0.0060), 6, 0.007, 4); k.tube("white", [(-0.012, -0.030, z + 0.0008), (0.004, -0.052, z - 0.002), (0.016, -0.034, z + 0.0010), (0.030, -0.046, z + 0.0008)], 0.0014, n=4, smooth=3); k.done(0.090, "fabric", "swimwear", collider="box", friction=1.0)

def tee(k, n=0, **_):
    """Folded in thirds and once over, the neck band on top. Sizes of a grown up: 27 x 31 cm folded."""
    c = ["@bed_jersey_olive", "$stripe_fine", "@shm_jersey_blue", "$coral", "@bed_jersey_grey", "terry_yellow"][n % 6]; z = stack(k, c, 0.262, 0.304, (0.0088, 0.0080, 0.0076), 2.2, 0.006, 6)
    k.sweep(c, [(-0.070, -0.146, z - 0.0006), (-0.045, -0.118, z + 0.0004), (0.002, -0.106, z + 0.0006), (0.048, -0.119, z + 0.0004), (0.071, -0.146, z - 0.0006)], [(-0.008, 0), (0.008, 0), (0.008, 0.0012), (-0.008, 0.0012)], smooth=3); k.done(0.145, "fabric", "T-shirt", collider="box", friction=1.0)

def shorts(k, n=0, **_):
    c = ["@bed_jersey_olive", "@shm_twill_navy", "$tan"][n % 3]; z = stack(k, c, 0.230, 0.262, (0.0112, 0.0104, 0.0096), 2.2, 0.006, 6)
    k.box(c, (0.214, 0.034, 0.0014), (0.002, -0.108, z + 0.0008), (0, 0, 1.2), bev=0, segs=1); k.tube("white", [(-0.016, -0.108, z + 0.0026), (-0.022, -0.070, z + 0.0022), (-0.006, -0.046, z + 0.0020), (0.012, -0.064, z + 0.0022), (0.015, -0.108, z + 0.0026)], 0.0014, n=4, smooth=3); k.done(0.210, "fabric", "shorts", collider="box", friction=1.0)

def sized(f):
    """Parameter s for every kind: everything is made in the size of a grown up and shrunk before it is joined."""
    def g(k, s=1.0, **p):
        if s != 1.0:
            done = k.done
            def small(mass, *a, **q): k.turn(Matrix.Scale(s, 4)); return done(round(mass * s * s, 4), *a, **q)
            k.done = small
        return f(k, **p)
    return g

build = assembler({k: sized(f) for k, f in {"sock_roll": sock_roll, "sock_flat": sock_flat, "sock_one": sock_one, "brief": brief, "boxer": boxer, "bra": bra, "tights": tights, "camisole": camisole, "pyjama": pyjama, "swim": swim, "tee": tee, "shorts": shorts}.items()})
