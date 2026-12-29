"""What stands on garage shelves and floors. kind:
bin (Stackwell tote 0.56 x 0.41 x 0.31; clear or grey; label = tape text cell, fill = lights | cloth | cables | gear | None), bin_lid (blue lid, laid on the rim or somewhere else),
moving_box (box from Brookhaven with Carol's writing: note = c_kitchen c_jess c_photos c_slides c_clock, size s m l), paint_can (gallon, note = p_hall p_trim p_kitchen, drip = colour of the paint),
cooler (60 quarts, lid with hinge), camp_stove (folded), tent_bag, dog_food (30 lb, a third gone, top rolled), charcoal, ice_melt (half a bag, in July), fuel_can, oil_bottle, recycling (blue bin, content comes from the layout), sled, helmet, flat_boxes (cartons folded and leaned), bike_pump, patch_kit.
Origin: middle of the footprint on the support, front -Y. All loose. BIN = numbers for stacking."""
from garage_common import *
from st_common import tray_mesh, softbox
META = {"id": "storage", "size": [0.61, 0.42, 0.33], "room": ROOM}
BIN = {"w": 0.560, "d": 0.410, "h": 0.310, "lid_at": 0.2785, "stack": 0.3185}          # lid_at: height of the origin of a lid that lies on its bin (underside of its plate 31.8 mm higher, on the rim); stack: height of what lies on that lid (ribs 39.5 mm above its origin)
AJAR = (4.58, 0.2937, 0.016)                   # a lid that does not close: pushed back by 16 mm it stands with its front skirt ON the rim (31.8 mm high) and lies with its plate on the far rim, 0.397 m away. Turn about X (negative), height of the origin, shift

def _rim(k, cell, w, d, z, r, prof, **kw): k.sweep(cell, [(x, y, z) for x, y in hl.rounded_rect(w, d, r, 5)], prof, closed=True, **kw)

def _wire(k, cell, n, box, r, seed, knots=None):
    """A cable thrown into a box: soft loops that stay inside x0 x1 y0 y1 z0 z1."""
    q = random.Random(seed); x0, x1, y0, y1, z0, z1 = box; P = []; a = q.uniform(0, 6)
    for i in range(n): a += q.uniform(0.7, 1.5); e = q.uniform(0.45, 0.98); P.append(((x0 + x1) / 2 + math.cos(a) * e * (x1 - x0) / 2, (y0 + y1) / 2 + math.sin(a) * e * (y1 - y0) / 2, z0 + (z1 - z0) * (i / n) ** 0.8 * q.uniform(0.85, 1.0)))
    k.tube(cell, P, r, 5, smooth=4); return P

def bin(k, clear=True, label="t_lights", fill="lights", **_):
    w, d, h, t = BIN["w"], BIN["d"], BIN["h"], 0.0024; c = "@garage_bin" if clear else "grey"
    k.keep(tray_mesh("p", [(w - 0.110, d - 0.100, 0.0, 0.030), (w - 0.098, d - 0.088, 0.006, 0.034), (w - 0.046, d - 0.046, h - 0.030, 0.040), (w - 0.040, d - 0.040, h - 0.026, 0.040), (w - 0.028, d - 0.028, h - 0.004, 0.042), (w - 0.026, d - 0.026, h, 0.042)], t), c, dens=0.9)
    _rim(k, c, w - 0.018, d - 0.018, h - 0.006, 0.045, [(0.006, 0.006), (-0.006, 0.006), (-0.006, 0.003), (0.004, 0.003), (0.004, -0.012), (0.006, -0.012)], dens=0.9)
    for s in (-1, 1):
        for y in (-0.10, 0.0, 0.10): k.box(c, (0.003, 0.006, 0.210), (s * (w / 2 - 0.0345), y, 0.150), (0, s * 5.2, 0), bev=0.001, segs=1, dens=0.9)          # ribs on the short sides
        k.box("sky" if not clear else "blue", (0.014, 0.110, 0.030), (s * (w / 2 - 0.006), 0, h - 0.022), bev=0.005)                                                 # snap handles
    y = lambda z: -(d - 0.088) / 2 - (z - 0.006) * 0.0210 / (h - 0.036)                                              # the long wall leans out
    k.text(c if clear else "dark_grey", "Stackwell", 0.030, (0.0, y(0.070) - 0.0006, 0.070), (94.4, 0, 0), 0.0012)
    if label: k.stick("#" + label, (k.r.uniform(-0.05, 0.05), y(0.185) - 0.0007, 0.185), (4.4, k.r.uniform(-2.5, 2.5), 0))
    q, (ix, iy) = k.r, (w / 2 - 0.070, d / 2 - 0.062)
    if fill == "lights":
        for i, col in enumerate(("green", "bristle_green")):
            P = _wire(k, col, 46, (-ix, ix, -iy, iy, 0.012, 0.215 + 0.02 * i), 0.0019, k.seed * 7 + i)
            for j in range(2, len(P) - 1, 2): p = P[j]; k.sphere(("red", "yellow", "blue", "orange", "green")[j // 2 % 5], 0.0052, (p[0], p[1], p[2] + 0.007), 6, scale=(1, 1, 1.7))
    elif fill == "cloth":
        z = 0.006
        for i, (cell, tt) in enumerate((("terry_blue", 0.070), ("pink", 0.055), ("cream", 0.060), ("terry_yellow", 0.052))): k.soft(cell, (2 * ix - q.uniform(0, 0.05), 2 * iy - q.uniform(0, 0.03), tt), (q.uniform(-0.01, 0.01), q.uniform(-0.01, 0.01), z + tt / 2), (0, 0, q.uniform(-3, 3)), 0.022, 0.05, deform=lambda P, s=i: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.010 * noise(P, 9, s + k.seed) * (P[:, 2] > 0)], 1)); z += tt * 0.93
    elif fill == "cables":
        for i, (col, rr) in enumerate((("black", 0.0030), ("aged_white", 0.0026), ("dark_grey", 0.0034), ("sky", 0.0024), ("black", 0.0022))): _wire(k, col, 26, (-ix, ix, -iy, iy, 0.010, 0.120 + 0.028 * i), rr, k.seed * 11 + i)
        k.box("black", (0.075, 0.050, 0.034), (-0.09, 0.04, 0.200), (12, 24, 30), bev=0.005); k.box("aged_white", (0.050, 0.046, 0.030), (0.12, -0.05, 0.196), (-18, 10, 62), bev=0.005)
    elif fill == "gear":
        for i, (col, sz, at, rot) in enumerate((("#charcoal_cloth", (0.33, 0.20, 0.09), (-0.05, 0.02, 0.055), (0, 0, 14)), ("#mower_red", (0.26, 0.18, 0.07), (0.09, -0.03, 0.115), (6, -8, -20)), ("#teal", (0.24, 0.17, 0.07), (-0.10, 0.03, 0.160), (-5, 9, 32)), ("@k_plastic_clear", (0.17, 0.09, 0.07), (0.08, 0.02, 0.200), (8, 4, 10)))): k.soft(col, sz, at, rot, 0.028, 0.04, deform=lambda P, s=i: P * (1 + 0.10 * noise(P, 14, s))[:, None])
    k.col((w - 0.10, d - 0.09, 0.008), (0, 0, 0.004))
    for s in (-1, 1): k.col((0.006, d - 0.060, h - 0.012), (s * (w / 2 - 0.0365), 0, h / 2), (0, s * 5.0, 0)); k.col((w - 0.060, 0.006, h - 0.012), (0, s * (d / 2 - 0.0335), h / 2), (-s * 4.0, 0, 0)); k.col((0.012, d - 0.02, 0.012), (s * (w / 2 - 0.007), 0, h - 0.006)); k.col((w - 0.02, 0.012, 0.012), (0, s * (d / 2 - 0.007), h - 0.006))
    if fill: top = {"lights": 0.200, "cloth": 0.215, "cables": 0.206, "gear": 0.200}[fill]; k.col((2 * ix, 2 * iy, top - 0.008), (0, 0, 0.008 + (top - 0.008) / 2))          # what lies on the filling rests at `top`
    k.done({"lights": 4.2, "cloth": 5.6, "cables": 6.5, "gear": 5.2, None: 1.6}[fill], "plastic", "storage bin", com=(0, 0, 0.12))

def bin_lid(k, **_):
    """Lies with its skirt over the rim of a bin: put its origin at bin z + BIN["lid_at"] (the skirt reaches 32 mm below the rim)."""
    w, d = BIN["w"], BIN["d"]; o = tray_mesh("p", [(w + 0.004, d + 0.004, 0.0, 0.048), (w + 0.006, d + 0.006, 0.002, 0.049), (w + 0.008, d + 0.008, 0.022, 0.050), (w + 0.012, d + 0.012, 0.034, 0.051)], 0.0022); o.data.transform(Matrix.Translation((0, 0, 0.034)) @ Matrix.Rotation(math.pi, 4, "X")); k.keep(o, "blue", dens=0.9)          # a tray upside down
    _rim(k, "blue", w - 0.060, d - 0.060, 0.0355, 0.040, [(0.006, 0.0), (0.004, 0.004), (-0.004, 0.004), (-0.006, 0.0)], dens=0.9); k.text("sky", "Stackwell", 0.036, (0, 0, 0.0346), (0, 0, 0), 0.0008); k.lay("%dust", (0, 0, 0.0350), 0, w=0.33)
    k.col((w, d, 0.0042), (0, 0, 0.0339))
    for s in (-1, 1): k.col((0.004, d, 0.030), (s * (w + 0.008) / 2, 0, 0.017)); k.col((w, 0.004, 0.030), (0, s * (d + 0.008) / 2, 0.017))
    k.done(0.62, "plastic", "bin lid", rest=None)

SZ = {"s": (0.410, 0.310, 0.300), "m": (0.460, 0.390, 0.330), "l": (0.510, 0.410, 0.450)}
def moving_box(k, size="s", note="c_kitchen", topnote=True, dust=False, **_):
    w, d, h = SZ[size]; b = lambda P: P + np.stack([0.0024 * np.sign(P[:, 0]) * (np.abs(P[:, 0]) > w * 0.49) * np.cos(P[:, 2] / h * 3) * np.cos(P[:, 1] / d * 3), 0.0024 * np.sign(P[:, 1]) * (np.abs(P[:, 1]) > d * 0.49) * np.cos(P[:, 2] / h * 3) * np.cos(P[:, 0] / w * 3), 0.0010 * noise(P, 7, k.seed) * (P[:, 2] > h * 0.4)], 1)
    k.soft("@k_cardboard", (w, d, h), (0, 0, h / 2), r=0.004, step=0.05, segs=1, deform=b); k.box("@k_cardboard", (w - 0.004, 0.0016, 0.0010), (0, 0.001, h + 0.0008), bev=0, segs=1); tape = lambda x0, x1: np_mesh("p", [(x0, -0.026, h + 0.0020), (x1, -0.026, h + 0.0020), (x1, 0.026, h + 0.0020), (x0, 0.026, h + 0.0020)], [(0, 1, 2, 3)], [(0, 0), (x1 - x0, 0), (x1 - x0, 0.052), (0, 0.052)], None)
    k.keep(tape(-w / 2 - 0.001, w / 2 + 0.001), "brown_tape", dens=0)
    for s in (-1, 1): k.box("brown_tape", (0.0006, 0.052, 0.070), (s * (w / 2 + 0.0008), 0, h - 0.030), bev=0)
    y = -d / 2 - 0.0030; k.stick("%" + note, (k.r.uniform(-0.03, 0.03), y, h * 0.60), (0, k.r.uniform(-3, 3), 0), k=0.95 if size != "l" else 1.15); k.picture("!arrows", 0.075, 0.050, (w * 0.33, y, h * 0.20))
    if topnote: k.lay("%" + note, (-0.02, -d * 0.27, h + 0.0018), k.r.uniform(-4, 4), k=0.85)
    if dust: k.lay("%dust", (0.03, 0.02, h + 0.0026), k.r.uniform(-9, 9), w=min(w, d) * 0.88)          # stands on the top board since March 2025
    k.col((w, d, h), (0, 0, h / 2)); k.done({"s": 6.5, "m": 8.0, "l": 9.5}[size], "cardboard", "moving box", com=(0.01, 0, h * 0.42))

def paint_can(k, note="p_hall", drip="sage", lid=True, level=0.5, **_):
    """One gallon: 168 mm wide, 190 mm high, wire handle down, label of small/paint_things, note on tape, drips over the rim."""
    R, H = 0.0815, 0.190; k.lathe("steel", [(0, 0.004), (R - 0.004, 0.004), (R - 0.001, 0.0), (R + 0.0015, 0.0025), (R, 0.005), (R, H - 0.006), (R + 0.0020, H - 0.003), (R, H), (R - 0.007, H), (R - 0.008, H - 0.004), (R - 0.011, H - 0.004), (R - 0.011, H - 0.020), (0, H - 0.020)], n=40)
    k.wrap("paint_wrap", R + 0.0004, 0.150, (0, 0, 0.018), -180, 180, 36); r = k.r
    if lid: k.lathe("steel", [(0, H - 0.007), (R - 0.022, H - 0.007), (R - 0.019, H - 0.003), (R - 0.009, H - 0.0025), (R - 0.0075, H - 0.0010), (R - 0.0085, H + 0.0004), (R - 0.012, H + 0.0002), (R - 0.020, H - 0.0010), (R - 0.024, H - 0.0055), (0, H - 0.0055)], n=36)
    n, m = 40, 5; P, F, a0 = [], [], r.uniform(-1.2, 1.2)                                                                                                                   # a tongue of dried paint
    for g in range(3):
        c, wd, L, b = a0 + r.uniform(-0.5, 0.5), r.uniform(0.05, 0.11), r.uniform(0.03, 0.12), len(P)
        for j in range(m + 1):
            t = j / m; ww = wd * (1 - 0.45 * t) * (1 if j < m else 0.35)
            for i in (-1, 0, 1): a = c + i * ww; q = R + 0.0008 + (0.0012 if i == 0 else 0) * (1 + t); P.append((q * math.sin(a), -q * math.cos(a), H - 0.002 - L * t))
        for j in range(m):
            for i in range(2): F.append((b + j * 3 + i, b + (j + 1) * 3 + i, b + (j + 1) * 3 + i + 1, b + j * 3 + i + 1))
    k.keep(np_mesh("p", P, F, [(0, 0)] * (4 * len(F)), None), drip, dens=0); k.lathe(drip, [(R - 0.0110, H - 0.0030), (R - 0.0050, H + 0.0010), (R + 0.0005, H + 0.0006), (R + 0.0024, H - 0.0032)], n=30, dens=0)
    a = k.r.uniform(-14, 14); w, h = k.size_of("#" + note); s = math.degrees(w / 2 / R); k.wrap("#" + note, R + 0.0010, h, (0, 0, 0.128), a - s, a + s, 12)
    for s in (-1, 1): k.lathe("steel", [(0, 0), (0.010, 0), (0.009, 0.004), (0.005, 0.0055), (0, 0.0055)], (s * R, 0, H - 0.040), (0, 90 * s, 0), n=14)
    A = [math.pi * i / 14 for i in range(15)]; k.tube("steel", [((R + 0.0050) * math.cos(a), -(R + 0.006) * math.sin(a) * 1.02, H - 0.040 - 0.085 * math.sin(a)) for a in A], 0.0014, 6)          # handle hangs down in front
    k.col((0.168, 0.168, H), (0, 0, H / 2), kind="cylinder"); k.done(0.4 + 4.8 * level, "metal", "paint can", com=(0, 0, 0.02 + 0.09 * level))

def cooler(k, **_):
    """The big cooler: 60 quarts, red body, white lid on a hinge, drain, two handles. Half a finger of water is long dry."""
    w, d, h, t = 0.640, 0.380, 0.330, 0.028; k.keep(tray_mesh("p", [(w - 0.050, d - 0.046, 0.0, 0.030), (w - 0.040, d - 0.036, 0.010, 0.034), (w - 0.010, d - 0.010, h - 0.050, 0.040), (w, d, h - 0.046, 0.042), (w, d, h, 0.042)], t), "red", dens=0.35); k.keep(tray_mesh("p", [(w - 0.110, d - 0.106, 0.0275, 0.020), (w - 0.060, d - 0.060, h - 0.004, 0.022), (w - 0.054, d - 0.054, h + 0.0004, 0.024)], 0.0020), "aged_white", dens=0)
    for s in (-1, 1): k.box("aged_white", (0.020, 0.120, 0.034), (s * (w / 2 + 0.004), 0, h - 0.070), bev=0.006); k.bars("aged_white", [(s * (w / 2 + 0.010), -0.070, h - 0.060), (s * (w / 2 + 0.020), -0.066, h - 0.120), (s * (w / 2 + 0.020), 0.066, h - 0.120), (s * (w / 2 + 0.010), 0.070, h - 0.060)], 0.0085, 10, 0.02)
    k.lathe("aged_white", [(0, 0), (0.018, 0), (0.018, 0.006), (0.012, 0.010), (0.012, 0.020), (0, 0.020)], (w / 2 - 0.0135, 0.06, 0.045), (0, 90, 0), n=18); k.picture("#cooler_badge", 0.110, 0.0306, (0.0, -0.1808, h - 0.150), (2.75, 0, 0))
    k.col((w - 0.04, d - 0.04, 0.030), (0, 0, 0.015))
    for s in (-1, 1): k.col((t, d, h), (s * (w - t) / 2, 0, h / 2)); k.col((w, t, h), (0, s * (d - t) / 2, h / 2)); k.col((0.024, 0.150, 0.080), (s * (w / 2 + 0.014), 0, h - 0.095))
    l = k.child("cooler_lid", (0, d / 2 - 0.004, h + 0.002)); q = -d / 2 + 0.004; l.soft("aged_white", (w + 0.006, d + 0.006, 0.040), (0, q, 0.021), r=0.012, step=0.09, segs=2); l.box("white", (w - 0.130, d - 0.130, 0.008), (0, q, -0.003), bev=0.004); l.box("aged_white", (0.110, 0.014, 0.022), (0, q - d / 2 - 0.007, 0.018), bev=0.005)
    for x in (-0.15, 0.15): l.lathe("aged_white", [(0.030, 0.0405), (0.034, 0.0412), (0.036, 0.0435), (0.040, 0.0435), (0.042, 0.0405)], (x, q, 0), n=28)          # rings for cups
    for x in (-0.22, 0.22): l.box("aged_white", (0.060, 0.016, 0.026), (x, 0.010, 0.010), bev=0.004)
    l.col((w, d, 0.038), (0, q, 0.021)); l.col((0.110, 0.014, 0.022), (0, q - d / 2 - 0.007, 0.018)); l.joint(joint="hinge", axis="-x", min=0, max=112, name="cooler lid", feel="lid", mass=0.9, mat="plastic", part="cooler_lid")
    k.done(5.2, "plastic", "cooler", rest=None, com=(0, 0, 0.17))

def camp_stove(k, **_):
    """Two burner gas stove, folded like a small suitcase."""
    w, d, h = 0.540, 0.320, 0.108; g = "#stove"; k.soft(g, (w, d, h * 0.62), (0, 0, h * 0.31 + 0.003), r=0.012, step=0.10, segs=2); k.soft(g, (w + 0.004, d + 0.004, h * 0.40), (0, 0, h * 0.80 + 0.001), r=0.014, step=0.10, segs=2); k.box("steel_dark", (w - 0.010, d - 0.010, 0.004), (0, 0, h * 0.618), bev=0)
    for x in (-0.16, 0.16): k.box("chrome", (0.026, 0.006, 0.030), (x, -d / 2 - 0.004, h * 0.62), bev=0.0015); k.box("chrome", (0.050, 0.010, 0.012), (x, d / 2 + 0.003, h * 0.62), bev=0.003)
    k.bars("steel", [(-0.055, -d / 2 - 0.002, h * 0.46), (-0.055, -d / 2 - 0.026, h * 0.43), (0.055, -d / 2 - 0.026, h * 0.43), (0.055, -d / 2 - 0.002, h * 0.46)], 0.0035, 8, 0.010); k.picture("#stove_badge", 0.110, 0.033, (0.0, -d / 2 - 0.0026, h * 0.80))
    for x in (-0.23, 0.23):
        for y in (-0.12, 0.12): k.cyl("rubber", 0.010, 0.0035, (x, y, 0.0), n=12)
    k.col((w, d, h), (0, 0, h / 2)); k.done(4.6, "metal_thin", "camp stove")

def tent_bag(k, **_):
    L, R = 0.640, 0.092; S = []
    for i in range(15):
        t = i / 14; q = min(1, 0.35 + 6 * t, 0.35 + 6 * (1 - t)); S.append([(-L / 2 + L * t, (R + 0.007 * math.sin(3 * a + 5 * t + k.seed) + 0.005 * math.sin(7 * t * 3 + 2 * a)) * q * math.cos(a), (R * 0.90 + 0.006 * math.sin(2 * a + 4 * t)) * q * max(-0.80, math.sin(a))) for a in [2 * math.pi * j / 26 for j in range(26)]])
    k.loft("#tent", S, angle=80); k.picture("#tent_badge", 0.115, 0.075, (0.04, -R - 0.0115, 0.006), (0, 3, 0), 6, 4, lambda P: P + np.stack([0 * P[:, 0], P[:, 2] ** 2 * 5.5, 0 * P[:, 0]], 1))
    for x in (-0.13, 0.15): k.tube("black", [(x + 0.004 * math.sin(3 * a), (R + 0.010) * math.cos(a), (R * 0.90 + 0.009) * max(-0.80, math.sin(a))) for a in [2 * math.pi * j / 22 for j in range(22)]], 0.0040, 6, closed=True, scale=None)
    k.tube("black", [(-0.13, -0.03, R + 0.002), (-0.08, -0.05, R + 0.040), (0.06, -0.06, R + 0.055), (0.12, -0.04, R + 0.030), (0.15, -0.02, R + 0.002)], 0.0055, 7, smooth=4); k.tube("aged_white", [(L / 2 - 0.01, 0, 0.01), (L / 2 + 0.03, 0.02, -0.02), (L / 2 + 0.05, 0.03, -0.066), (L / 2 + 0.10, 0.01, -0.0725)], 0.0022, 6, smooth=4)
    k.col((L - 0.02, 2 * R - 0.02, 1.62 * R), (0, 0, 0.09 * R)); k.done(3.6, "fabric", "tent bag")

def _sack(k, front, side, w, d, h, roll, mass, name, fill=0.8):
    """Paper sack: stands on its bottom, bulges where it is full, the top is rolled down. Front print from the bottom up to the roll."""
    n, m = 40, 22; r = k.seed; P, UV, F, cellof = [], [], [], []
    def ring(t):
        z = h * t; f = min(1, 0.90 + 0.8 * t) if t < fill else max(0.16, 1 - (t - fill) / (1 - fill) * 0.84); dd = d * f * (1 + 0.10 * math.sin(math.pi * min(1, t / fill))); ww = w * (1 + 0.02 * math.sin(math.pi * min(1, t / fill))) * (1 + 0.05 * (1 - f)); pts = hl.rounded_rect(ww, dd, min(dd * 0.44, 0.030 + 0.03 * t), n // 4 - 1); return [(x, y, z) for x, y in pts]
    S = [ring(j / m) for j in range(m + 1)]; S = [[(x + 0.004 * math.sin(9 * z + 7 * x + r), y + 0.006 * math.sin(11 * x + 14 * z + r) + 0.004 * math.sin(31 * x + 23 * z), z) for x, y, z in s] for s in S]
    o = loft("p", S, angle=80); k.keep(o, side, "cover"); me = o.data; uv = get_uv(o); A = sheet("atlas"); fc, sc, SS = A["cells"][front[1:]], A["cells"][side[1:]], A["size"]; i = 0
    for p in me.polygons:                               # the print sits on the front, plain kraft on the sides and behind
        f = p.normal.y < -0.55; c = fc if f else sc
        for v in p.vertices: x, _y, z = me.vertices[v].co; a = (x / (w * 1.06) + 0.5) if f else (0.5 + 0.45 * math.sin(x * 9 + _y * 9)); q = min(max(z / h, 0.004), 0.996); a = min(max(a, 0.004), 0.996); uv[i] = ((c["x"] + a * c["w"]) / SS, 1 - (c["y"] + (1 - q) * c["h"]) / SS); i += 1
    set_uv(o, uv); k.cyl(side, roll, w * 1.03, (0, 0.004, h - roll * 0.4), axis="x", n=18, origin="center", mode="fold", bev=0.003); k.box("white", (0.030, 0.0022, 0.075), (w * 0.31, -roll - 0.0010, h - 0.004), (4, 7, 0), bev=0.0006)        # a clothes peg holds the roll
    k.col((w * 0.98, d * 0.98, h * fill), (0, 0, h * fill / 2)); k.col((w * 0.98, 0.060, h * (1 - fill)), (0, 0, h * (1 + fill) / 2)); k.done(mass, "paper", name, com=(0, 0, h * fill * 0.45), friction=0.7)

def dog_food(k, **_): _sack(k, "#dogfood", "#dogside", 0.400, 0.165, 0.500, 0.020, 9.2, "dog food", 0.66)
def charcoal(k, **_): _sack(k, "#charcoal", "#graphite", 0.300, 0.130, 0.400, 0.017, 4.4, "charcoal", 0.60)
def ice_melt(k, **_): _sack(k, "#icemelt", "#ivory", 0.250, 0.115, 0.350, 0.016, 5.2, "ice melt", 0.62)

def fuel_can(k, **_):
    w, d, h = 0.255, 0.170, 0.235; k.soft("red", (w, d, h), (0, 0, h / 2), r=0.026, step=0.05, segs=3); k.sweep("red", [(-0.085, 0, h - 0.012), (-0.080, 0, h + 0.030), (0.030, 0, h + 0.036), (0.052, 0, h - 0.010)], hl.rounded_rect(0.024, 0.020, 0.008, 3), up=(0, 1, 0), smooth=3); k.lathe("yellow", [(0, 0), (0.026, 0), (0.026, 0.020), (0.018, 0.023), (0.012, 0.050), (0.0095, 0.110), (0.0070, 0.110), (0.0070, 0.050), (0, 0.048)], (0.086, 0, h - 0.003), (0, 24, 0), n=20)
    k.picture("#fuel", 0.128, 0.096, (-0.018, -d / 2 - 0.0008, 0.120), (0, -1.5, 0)); k.box("red", (0.180, 0.004, 0.010), (0, -d / 2 - 0.001, 0.040), bev=0.002); k.col((w, d, h), (0, 0, h / 2)); k.col((0.150, 0.026, 0.050), (-0.010, 0, h + 0.022)); k.done(2.3, "plastic", "gasoline can", com=(0, 0, 0.075))

def oil_bottle(k, open=False, **_):
    w, d, h = 0.108, 0.066, 0.190; k.loft("blue", [ring_xy(w * a, d * b, z, 0.012 * c, 4, cx) for z, a, b, c, cx in ((0, 0.92, 0.88, 1, 0), (0.004, 1, 1, 1, 0), (h * 0.66, 1, 1, 1, 0), (h * 0.80, 0.80, 0.92, 1.2, 0.006), (h * 0.92, 0.36, 0.56, 1.4, 0.016), (h * 0.95, 0.30, 0.49, 1.3, 0.017), (h, 0.30, 0.49, 1.3, 0.017))]); k.picture("#oil", 0.086, 0.111, (-0.001, -d / 2 - 0.0006, 0.066)); k.lathe("yellow", [(0, h - 0.002), (0.0175, h - 0.002), (0.0175, h + 0.018), (0.0160, h + 0.020), (0, h + 0.020)], (0.017, 0, 0), n=22); k.tube("blue", [(0.040, 0, h * 0.86), (0.060, 0, h * 0.78), (0.0595, 0, h * 0.50), (0.052, 0, h * 0.44)], 0.0070, 8, smooth=3)
    k.col((w, d, h * 0.78), (0, 0, h * 0.39)); k.col((0.035, 0.035, h * 0.30), (0.017, 0, h * 0.92)); k.done(0.52, "plastic", "motor oil", com=(0, 0, 0.055))

def recycling(k, **_):
    """Curbside bin, open, blue; the cartons in and beside it are props of the layout. Inside 0.42 x 0.33 at the floor (z 0.006), 0.36 deep."""
    w, d, h = 0.520, 0.420, 0.370; k.keep(tray_mesh("p", [(w - 0.090, d - 0.080, 0.0, 0.040), (w - 0.080, d - 0.070, 0.006, 0.044), (w - 0.020, d - 0.020, h - 0.030, 0.052), (w - 0.006, d - 0.006, h - 0.026, 0.056), (w, d, h, 0.058)], 0.0035), "blue", dens=0.95); _rim(k, "blue", w - 0.003, d - 0.003, h, 0.056, hl.rounded_rect(0.010, 0.008, 0.003, 2), dens=0.95)
    a = math.degrees(math.atan2(0.025, h - 0.036)); k.stick("%recycle", (0, -(d - 0.070) / 2 - 0.0138 - 0.0008, 0.190), (a, 0, 0)); k.col((w - 0.08, d - 0.07, 0.006), (0, 0, 0.003))
    for s in (-1, 1): k.col((0.006, d - 0.05, h), (s * (w / 2 - 0.0235), 0, h / 2), (0, s * 4.8, 0)); k.col((w - 0.05, 0.006, h), (0, s * (d / 2 - 0.0225), h / 2), (-s * 4.0, 0, 0))
    k.done(1.9, "plastic", "recycling bin", com=(0, 0, 0.14))

def flat_boxes(k, n=5, **_):
    """Cartons folded flat, standing on edge; the pile leans, put it with rot=(-12, 0, z) against a wall. Not folded well: one gapes."""
    y = 0.0; q = k.r
    for i in range(n): w, h, t = q.uniform(0.62, 0.86), q.uniform(0.42, 0.58), 0.009; k.soft("@k_cardboard", (w, t, h), (q.uniform(-0.03, 0.03), y + t / 2, h / 2), (0, 0, 0), 0.0035, 0.07, 1, lambda P, i=i: P + np.stack([0 * P[:, 0], (0.004 + 0.018 * (i == n - 1)) * np.maximum(0, P[:, 2] / 0.25) ** 2 * (1 if i < n - 1 else -1), 0 * P[:, 0]], 1)); y -= t + 0.0045
    k.picture("!arrows", 0.12, 0.08, (0.20, y + 0.0038, 0.13)); k.col((0.72, 0.066, 0.50), (0, y / 2 + 0.004, 0.25)); k.done(1.9, "cardboard", "flat cartons", com=(0, y / 2, 0.24), friction=0.7)

def sled(k, **_):
    """Plastic toboggan, lies on its bottom; leaned on a wall by the layout."""
    L, w = 1.10, 0.44; nx, ny = 22, 10; u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(-1, 1, ny + 1)); X_ = (u.ravel() - 0.5) * L; V = v.ravel(); tip = np.clip((u.ravel() - 0.78) / 0.22, 0, 1); wid = w / 2 * (1 - 0.18 * tip ** 2); Zz = 0.055 * np.abs(V) ** 5 + 0.20 * tip ** 2 + 0.030 * np.clip((0.06 - u.ravel()) / 0.06, 0, 1) + 0.006 * (np.abs(np.abs(V) - 0.45) < 0.12)
    P = np.stack([X_, V * wid, Zz], 1); F, UV = [], []
    for j in range(ny):
        for i in range(nx): c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a for a, b in c]); UV += [(a / nx * L, b / ny * w) for a, b in c]
    k.sheet(np_mesh("p", P, F, UV, None), "#orange", 0.0045); k.tube("yellow", [(L / 2 - 0.03, -0.13, 0.19), (L / 2 + 0.05, -0.07, 0.08), (L / 2 + 0.02, 0.05, 0.02), (L / 2 + 0.07, 0.10, 0.06), (L / 2 - 0.03, 0.13, 0.19)], 0.0045, 7, smooth=4); k.col((L * 0.76, w - 0.04, 0.012), (-0.13, 0, 0.006)); k.col((0.26, w - 0.08, 0.012), (0.41, 0, 0.095), (0, -38, 0))
    for s in (-1, 1): k.col((L * 0.8, 0.010, 0.050), (-0.10, s * (w / 2 - 0.006), 0.028))
    k.done(1.3, "plastic", "sled")

def helmet(k, kid=True, cell="#teal", **_):
    a, b, c = (0.088, 0.118, 0.123) if kid else (0.098, 0.134, 0.133); E = [(math.cos(RAD(10 * i)), math.sin(RAD(10 * i))) for i in range(10)]
    o = k.lathe(cell, [(p * 0.86, q * 0.86) for p, q in E[::-1]] + [(0.93, -0.03)] + E, n=36); set_co(o, get_co(o) * [a, b, c], 60)          # shell and lining in one closed surface, half an egg
    for s in (-1, 0, 1):
        for y0, y1 in ((-0.62, -0.18), (0.02, 0.52)): P = [(s * 0.036 * (1 - 0.35 * abs(t)), b * t, c * math.sqrt(max(0.05, 1 - (t * 0.98) ** 2 - (s * 0.036 / a) ** 2)) * 1.008 + 0.0005) for t in np.linspace(y0, y1, 7)]; k.tube("black", P, 0.0105, 6, smooth=2, scale=[0.25] + [1.0] * 11 + [0.25], dens=0)              # vents
    for s in (-1, 1): k.tube("black", [(s * a * 0.90, -0.03, 0.02), (s * a * 0.55, -0.02, 0.012), (s * 0.018, -0.015, 0.006)], 0.0035, 6, smooth=3)
    k.box("black", (0.040, 0.020, 0.008), (0, -0.015, 0.006), bev=0.002); k.box(cell, (0.120, 0.045, 0.006), (0, -b - 0.006, 0.030), (18, 0, 0), bev=0.003)
    k.col_of(o); k.done(0.28, "plastic", "bike helmet")

def bike_pump(k, **_):
    k.box("black", (0.235, 0.060, 0.022), (0, 0, 0.011), bev=0.008); k.cyl("#torvik", 0.0195, 0.480, (0, 0, 0.020), n=24, bev=0.002); k.lathe("black", [(0, 0.498), (0.024, 0.498), (0.024, 0.520), (0.012, 0.526), (0, 0.526)], n=20); k.rod("steel", (0, 0, 0.52), (0, 0, 0.585), 0.0055, 10); k.cyl("black", 0.0135, 0.225, (0, 0, 0.596), axis="x", n=14, origin="center", bev=0.004)
    k.lathe("black", [(0, 0), (0.030, 0), (0.031, 0.004), (0.031, 0.022), (0.027, 0.026), (0, 0.026)], (0, -0.030, 0.062), axis="y", n=24); k.lathe("white", [(0, 0), (0.025, 0), (0, 0.0006)], (0, -0.0564, 0.062), axis="y", n=20); k.box("red", (0.0016, 0.0008, 0.018), (0.004, -0.0574, 0.068), (0, 30, 0), bev=0)
    k.tube("rubber", [(0.020, 0, 0.040), (0.060, -0.004, 0.060), (0.075, -0.006, 0.26), (0.055, -0.004, 0.50), (0.020, -0.026, 0.60), (-0.050, -0.026, 0.52), (-0.056, -0.022, 0.38)], 0.0060, 8, smooth=5); k.cyl("black", 0.0095, 0.050, (-0.056, -0.022, 0.330), n=12, bev=0.002); k.col((0.235, 0.060, 0.022), (0, 0, 0.011)); k.col((0.050, 0.060, 0.58), (0, -0.006, 0.31)); k.col((0.225, 0.027, 0.027), (0, 0, 0.596)); k.done(1.25, "metal", "bike pump", com=(0, 0, 0.19), friction=0.8)

def patch_kit(k, **_):
    """Still in its blister, never opened."""
    k.box("@k_cardboard", (0.105, 0.150, 0.0010), (0, 0, 0.0008), bev=0, segs=1); k.box("green", (0.105, 0.040, 0.0004), (0, 0.054, 0.0015), bev=0); k.text("white", "PATCH KIT", 0.017, (0, 0.056, 0.0018), (0, 0, 0)); k.soft("@k_plastic_clear", (0.084, 0.078, 0.022), (0, -0.018, 0.0125), r=0.008, step=0.03, segs=2); k.box("#orange", (0.058, 0.036, 0.010), (0.004, -0.016, 0.0070), (0, 0, 6), bev=0.003)
    for i in range(3): k.cyl("rubber", 0.0125, 0.0014, (-0.020 + 0.020 * i, -0.045, 0.0030 + 0.0010 * i), (0, 4, 0), n=16, bev=0)
    k.col((0.105, 0.150, 0.003), (0, 0, 0.0016)); k.col((0.080, 0.074, 0.022), (0, -0.018, 0.012)); k.done(0.045, "plastic", "patch kit")

KINDS = {f.__name__: f for f in (bin, bin_lid, moving_box, paint_can, cooler, camp_stove, tent_bag, dog_food, charcoal, ice_melt, fuel_can, oil_bottle, recycling, flat_boxes, sled, helmet, bike_pump, patch_kit)}
build = assembler(KINDS)
