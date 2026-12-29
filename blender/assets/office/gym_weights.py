"""Weights and the bench. kind:
dumbbell    n = 0..4: hexagon rubber heads, 10, 15, 20, 25, 30 lb. Axis along Y, lies on a flat side. size(n) = (length, across flats)
rack        steel rack for them, 90 x 36 x 62 cm, two trays with a lip, back to +Y. TRAYS = heights of the trays, usable depth 31 cm
kettlebell  35 lb, stands on its flat foot, number to -Y
bench       flat bench with a back that comes up (hinge with notches), 122 x 48 x 44 cm, the end of the seat to -Y"""
import numpy as np
import hl
from office_common import Kit, lay, math, prop, sheet_mesh, softbox
META = {"id": "gym_weights", "size": [0.90, 0.36, 0.62], "room": "f2_office"}
DB = ((0.212, 0.078, 0.057, 4.54), (0.240, 0.090, 0.068, 6.80), (0.258, 0.100, 0.076, 9.07), (0.280, 0.108, 0.084, 11.34), (0.296, 0.115, 0.091, 13.61))         # length, across flats, length of a head, kg
TRAYS = (0.1430, 0.4530)
def size(n): return DB[n][:2]

def dumbbell(ctx, seed, n=0):
    root = ctx.root("dumbbell"); k = Kit(ctx, seed); L, f, h, kg = DB[n]; R = f / 2 / math.cos(math.pi / 6); z = f / 2
    for s in (-1, 1):
        o = k.ext([(R * math.cos(math.pi / 3 * i), z + R * math.sin(math.pi / 3 * i)) for i in range(6)], h, (0, s * L / 2 if s > 0 else -L / 2 + h, 0), "p_black", "xz", 0.0055, 3)                  # flats up and down
        k.cyl(R * 0.60, 0.0012, (0, s * (L / 2 + 0.0002) + (0.0006 if s > 0 else 0.0006), z), "p_soft", "y", 0.0003, 26)
        q = f * 0.40; r = k.print("db_nums", q, q, (0, s * (L / 2 + (0.0010 if s > 0 else 0.0008)), z), "y" if s > 0 else "-y", 0.0003, 0.003); lay(ctx, r, "db_nums", "y" if s > 0 else "-y", rect=(-q / 2 - n * q, z - q / 2, -q / 2 + (5 - n) * q, z + q / 2))
    b = L / 2 - h; k.lathe([(0.0128, -b - 0.004), (0.0128, -b * 0.92), (0.0145, -b * 0.80), (0.0166, -b * 0.35), (0.0170, 0), (0.0166, b * 0.35), (0.0145, b * 0.80), (0.0128, b * 0.92), (0.0128, b + 0.004)], (0, 0, z), "steel", "y", 20)
    for i in range(7): t = (i - 3) / 3.0 * b * 0.72; k.lathe([(0.0160, -0.0022), (0.0172 - 0.0010 * abs(i - 3) / 3, 0), (0.0160, 0.0022)], (0, t, z), "steel_dark", "y", 12)                      # knurled bands
    k.done("dumbbell", root); ctx.col(root, (0.030, 2 * b, 0.030), (0, 0, z))
    for s in (-1, 1): ctx.col(root, (f * 0.80, h, f), (0, s * (L / 2 - h / 2), z)); ctx.col(root, (2 * R - 0.004, h, f * 0.30), (0, s * (L / 2 - h / 2), z))
    return prop(ctx, root, kg, "rubber", "dumbbell")

def rack(ctx, seed):
    root = ctx.root("dumbbell_rack"); k = Kit(ctx, seed); W, D = 0.900, 0.360; m = "p_dark"
    for s in (-1, 1):
        x = s * (W / 2 - 0.020); k.box((x - 0.020, -D / 2, 0.006), (x + 0.020, D / 2, 0.046), m, 0.003); k.box((x - 0.020, 0.060, 0.046), (x + 0.020, 0.100, 0.600), m, 0.003); k.box((x - 0.0205, 0.0595, 0.598), (x + 0.0205, 0.1005, 0.606), "p_black", 0.002)
        for y in (-1, 1): k.box((x - 0.0215, y * (D / 2 - 0.030) - 0.031, 0), (x + 0.0215, y * (D / 2 - 0.030) + 0.031, 0.030), "p_soft", 0.004)
        for z in TRAYS: k.ext([(-0.150, z - 0.030), (-0.150, z - 0.006), (0.070, z - 0.006), (0.070, z - 0.075), (0.050, z - 0.075)], 0.006, (x - s * 0.020 - 0.003, 0, 0), m, "yz", 0.001, 1); k.bolt((x + s * 0.020, 0.080, z - 0.045), "zinc", 0.006, "x" if s > 0 else "-x")
    k.box((-W / 2 + 0.040, 0.064, 0.012), (W / 2 - 0.040, 0.096, 0.042), m, 0.003)
    for z in TRAYS:                                             # sheet steel with a lip in front and behind; paint is worn where the heads slide in
        k.box((-W / 2 + 0.024, -0.160, z - 0.006), (W / 2 - 0.024, 0.160, z), m, 0.0010); k.box((-W / 2 + 0.024, -0.163, z - 0.012), (W / 2 - 0.024, -0.159, z + 0.020), m, 0.0012); k.box((-W / 2 + 0.024, 0.159, z - 0.012), (W / 2 - 0.024, 0.163, z + 0.026), m, 0.0012)
        r = k.rng
        for i in range(5): x = -0.32 + 0.16 * i + r.uniform(-0.05, 0.05); w = r.uniform(0.02, 0.05); k.box((x, -0.1586 + 0.002, z), (x + w, -0.1586 + r.uniform(0.02, 0.09), z + 0.0003), "steel_dark", 0, 1)
    k.done("rack", root)
    for z in TRAYS: ctx.col(root, (W - 0.048, 0.326, 0.012), (0, 0, z - 0.006)); [ctx.col(root, (W - 0.048, 0.006, 0.030), (0, y, z + 0.008)) for y in (-0.162, 0.162)]
    for s in (-1, 1): ctx.col(root, (0.040, D, 0.046), (s * (W / 2 - 0.020), 0, 0.023)); ctx.col(root, (0.040, 0.040, 0.560), (s * (W / 2 - 0.020), 0.080, 0.326))
    return ctx.hs(root, {"name": "dumbbell rack"})

def kettlebell(ctx, seed):
    root = ctx.root("kettlebell"); k = Kit(ctx, seed); r, c = 0.0960, 0.0900; k.lathe([(0, 0.0004), (0.0600, 0.0004), (0.0660, 0.0030)] + [(r * math.sin(a), c - r * math.cos(a)) for a in [math.radians(q) for q in range(48, 172, 9)]] + [(0, c + r)], (0, 0, 0), "iron", n=30)
    k.sweep(hl.catmull([(-0.052, 0, 0.150), (-0.062, 0, 0.192), (-0.058, 0, 0.238), (-0.036, 0, 0.262), (0, 0, 0.266), (0.036, 0, 0.262), (0.058, 0, 0.238), (0.062, 0, 0.192), (0.052, 0, 0.150)], 4), hl.circle(0.0165, 16), "iron", (0, 1, 0), False, [1.35 - 0.35 * min(1, i / 6) if i < 16 else 1.0 + 0.35 * max(0, (i - 26) / 6) for i in range(33)])
    P = []
    X, Z = np.meshgrid(np.linspace(-0.030, 0.030, 7), np.linspace(-0.020, 0.020, 5));
    o = sheet_mesh("number", np.stack([X, -np.sqrt((r + 0.0005) ** 2 - X ** 2 - Z ** 2), c + 0.006 + Z], 2), 1.0, None); lay(ctx, k.add(o), "kettle", "-y", dot=-1); k.done("kettlebell", root)
    ctx.col(root, (0.128, 0.128, 0.176), (0, 0, 0.088)); ctx.col(root, (0.176, 0.100, 0.100), (0, 0, 0.090)); ctx.col(root, (0.100, 0.176, 0.100), (0, 0, 0.090)); ctx.col(root, (0.120, 0.032, 0.032), (0, 0, 0.264)); [ctx.col(root, (0.032, 0.032, 0.090), (s * 0.058, 0, 0.212)) for s in (-1, 1)]
    return prop(ctx, root, 15.9, "metal", "kettlebell")

def bench(ctx, seed):
    """Seat 32 cm, back 86 cm, both 27 cm wide and 6 cm thick, on a square tube frame. The back lies flat; a pin in a ladder holds it at 0, 18, 35, 52, 70 degrees."""
    root = ctx.root("bench"); k = Kit(ctx, seed); m = "p_dark"; Z = 0.440; T = 0.058; y0, y1 = -0.610, 0.610
    for y, w in ((y0 + 0.080, 0.360), (y1 - 0.080, 0.480)):     # feet with rubber ends
        k.box((-w / 2, y - 0.025, 0.004), (w / 2, y + 0.025, 0.054), m, 0.003)
        for s in (-1, 1): k.box((s * w / 2, y - 0.027, 0), (s * (w / 2 - 0.045), y + 0.027, 0.056), "p_soft", 0.004)
    k.bar((0, y0 + 0.080, 0.030), (0, y0 + 0.150, 0.330), 0.050, 0.050, m, (0, 1, 0), 0.004); k.bar((0, y1 - 0.080, 0.030), (0, y1 - 0.180, 0.330), 0.050, 0.050, m, (0, 1, 0), 0.004); k.box((-0.025, y0 + 0.120, 0.300), (0.025, y1 - 0.150, 0.350), m, 0.003)
    for s in (-1, 1): k.box((s * 0.025, -0.270, 0.290), (s * 0.031, -0.170, 0.378), m, 0.002)
    k.box((-0.090, y0 + 0.040, 0.350), (0.090, -0.310, Z - T), m, 0.002); k.cyl(0.0090, 0.0900, (-0.045, -0.220, 0.362), "steel", "x", 0.001, 14)
    for i in range(5): k.box((-0.033, 0.020 + i * 0.055, 0.350), (0.033, 0.028 + i * 0.055, 0.366), "steel", 0.002)             # ladder
    def pad(name, L, y, sag): return softbox(name, (0.268, L, T), 0.012, 0.030, 2, lambda P: np.stack([P[:, 0], P[:, 1], P[:, 2] - (P[:, 2] > 0) * (sag * np.exp(-(P[:, 0] / 0.10) ** 2 - ((P[:, 1] - 0.05) / (L * 0.36)) ** 2) - 0.002)], 1), at=(0, y, Z - T / 2 + 0.002), seed=seed)
    k.add(pad("seat", 0.300, y0 + 0.150, 0.007), "leather_black"); k.done("frame", root)
    P = (0, -0.220, 0.362); k.add(pad("back", 0.900, 0.146, 0.006), "leather_black"); k.box((-0.080, -0.200, 0.3700), (0.080, 0.500, Z - T + 0.002), m, 0.002); [k.box((s * 0.034, -0.236, 0.345), (s * 0.040, -0.160, 0.390), m, 0.002) for s in (-1, 1)]
    k.box((0.060, 0.330, Z - 0.0002), (0.092, 0.402, Z + 0.0003), "p_soft", 0.0001, 1)                                          # tape over a tear
    b = k.done("back", root, P, pivot=P); ctx.hs(b, {"joint": "hinge", "axis": "x", "min": 0, "max": 70, "detents": [0, 18, 35, 52, 70], "feel": "generic", "friction": 60, "mass": 6, "part": "back", "name": "bench back"})
    ctx.col(b, (0.264, 0.896, T - 0.002), (0, 0.366, Z - T / 2 - P[2])); ctx.col(root, (0.264, 0.296, T - 0.002), (0, y0 + 0.150, Z - T / 2)); ctx.col(root, (0.050, 0.980, 0.050), (0, 0, 0.325)); ctx.col(root, (0.360, 0.054, 0.056), (0, y0 + 0.080, 0.028)); ctx.col(root, (0.480, 0.054, 0.056), (0, y1 - 0.080, 0.028)); [ctx.col(root, (0.050, 0.060, 0.270), (0, y, 0.180)) for y in (y0 + 0.115, y1 - 0.130)]
    return prop(ctx, root, 17.5, "metal", "bench", com=[0, 0, 0.20])

def build(ctx, seed=0, kind="dumbbell", n=0): return dumbbell(ctx, seed, n) if kind == "dumbbell" else {"rack": rack, "kettlebell": kettlebell, "bench": bench}[kind](ctx, seed)
