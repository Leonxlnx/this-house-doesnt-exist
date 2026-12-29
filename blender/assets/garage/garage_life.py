"""What gathers in a garage in twelve years and stands on no list: second round of the topic. Everything on the two atlases of the pack, so resting things cost no draw call of their own.
Walls: tyre_rack (static, two bars; SEAT = place of a tyre on it), tyre (winter tyre on a steel rim, note = w_lf w_rf w_lr w_rr in yellow crayon, spin = where the crayon is), nail (spots: all nails and screw hooks of one wall), calendar (Dunmore Auto, July 2026, on a nail),
thermometer (Tuttle Hardware), rod_rack and rod (n 0..1), bottle_opener.
Hung on a nail (origin on the wall at the height where the nail carries, loose): camp_chair (in its sleeve, cell), wreath (since January), cord_coil (orange), scraper (for ice, in July), vest (life jacket of a child), bungees (three on one hook).
Floor: shop_vac (hose round its casters), tackle_box (lid opens), bat, jug (washer fluid), stick (L, w, t, cell: board, leans), pipe (L), leaves (n: static, blown in under the door), pop_stick.
Bench: safety_glasses, sand_block, sand_sheet, shavings (static), slip (lumber yard), ear_plug, washer, towel_roll (Mopsy, new), bug_spray.
lean(L, t, a): angle, distance of the origin from the wall and lift of something straight that leans on a wall behind it with rot=(-a, 0, yaw)."""
from garage_common import *
from st_common import tray_mesh
META = {"id": "garage_life", "size": [0.22, 0.69, 0.69], "room": ROOM}

def lean(L, t, a): s, c = math.sin(RAD(a)), math.cos(RAD(a)); return a, L * s + t / 2 * c + 0.0015, t / 2 * s          # its upper back edge touches the wall, it stands on its lower back edge

# ------------------------------------------------------------------ winter tyres
TR, TW = 0.343, 0.213                                    # 215/65 R16: 686 mm high
HALF = [(0.205, 0.088), (0.214, 0.0945), (0.236, 0.1015), (0.264, 0.1065), (0.292, 0.1055), (0.314, 0.0995), (0.330, 0.0905), (0.3385, 0.0800), (0.3415, 0.0520), (0.3355, 0.0500), (0.3355, 0.0410), (0.3425, 0.0390), (0.3430, 0.0200), (0.3365, 0.0180), (0.3365, 0.0100), (0.3430, 0.0080)]          # (radius, x) from the bead to the middle of the tread, two grooves on each side
BAR, REAR, FRONT_, UP_ = 0.0125, 0.240, 0.540, 0.030     # rack: radius of the bars, their distance from the wall, the front one is 30 mm higher

def _seat():
    """A wheel of radius TR in the trough of the two bars: middle of the wheel (distance from the wall, height above the rear bar)."""
    d = TR + BAR + 0.0003; dx, dz = FRONT_ - REAR, UP_; s = math.hypot(dx, dz); h = math.sqrt(d * d - s * s / 4); return (REAR + FRONT_) / 2 - dz / s * h, dz / 2 + dx / s * h
SEAT = (-_seat()[0], _seat()[1] - TR - LIFT)             # origin of a tyre on the rack (y, z); it stays 15 mm off the wall
SPOTS = (-0.336, -0.112, 0.117, 0.341)                   # x of the four: 224 to 229 mm apart, 213 wide

def tyre(k, note="w_lf", spin=0.0, flip=False, **_):
    ring = HALF + [(r, -x) for r, x in HALF[::-1]]; k.lathe("#tyre", ring + ring[:1], axis="x", n=36, dens=0.75)
    rim = [(0.2130, 0.0970), (0.2050, 0.0900), (0.1985, 0.0780), (0.1985, -0.0780), (0.2050, -0.0900), (0.2130, -0.0970), (0.2100, -0.0990), (0.1950, -0.0800), (0.1950, 0.0100), (0.1600, 0.0240), (0.1280, 0.0480), (0.0720, 0.0300), (0.0320, 0.0300), (0.0320, 0.0365), (0.0740, 0.0365), (0.0900, 0.0500), (0.1300, 0.0540), (0.1620, 0.0300), (0.1950, 0.0240), (0.1950, 0.0800), (0.2100, 0.0990)]
    k.lathe("black_enamel", rim + rim[:1], axis="x", n=30, dens=0.6)
    for i in range(5): a = 2 * math.pi * i / 5; k.cyl("dark_grey", 0.0075, 0.0010, (0.0362, 0.055 * math.cos(a), 0.055 * math.sin(a)), axis="x", n=8, bev=0)          # holes of the wheel bolts
    for i in range(8): a = 2 * math.pi * (i + 0.5) / 8; k.cyl("rubber", 0.0130, 0.0010, (0.0528, 0.112 * math.cos(a), 0.112 * math.sin(a)), axis="x", n=8, bev=0)          # holes of the disc
    # yellow crayon across the tread, it follows the grooves
    xs = [-0.0370, -0.0200, -0.0180, -0.0100, -0.0080, 0.0080, 0.0100, 0.0180, 0.0200, 0.0370]; rr, xx = [r for r, _x in HALF[::-1]], [x for _r, x in HALF[::-1]]; h, m = 0.046, 4; P, F, UV = [], [], []
    for j in range(m + 1):
        b = (j / m - 0.5) * h / TR
        for x in xs: r = float(np.interp(abs(x), xx, rr)) + 0.0006; P.append((x, -r * math.cos(b), r * math.sin(b)))
    n = len(xs)
    for j in range(m):
        for i in range(n - 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * n + a for a, b in q]); UV += [((xs[a] + 0.037) / 0.074, b / m) for a, b in q]
    k.keep(np_mesh("p", P, F, UV, None), "%" + note, "cover", dens=0.0)
    k.turn(Matrix.Rotation(RAD(spin), 4, "X") @ (Matrix.Rotation(math.pi, 4, "Y") if flip else Matrix.Identity(4)))
    k.disc((0, 0, 0), TR, TW - 0.004); k.done(18.5, "rubber", "winter tire", com=(0, 0, 0), rolls=True, restitution=0.45)

def tyre_rack(k, **_):
    """Two bars on three arms. Origin on the wall at the height of the rear bar."""
    b = "black_enamel"; W = 0.944
    for y, z in ((-REAR, 0.0), (-FRONT_, UP_)): k.rod(b, (-W / 2, y, z), (W / 2, y, z), BAR, 14); k.disc((0, y, z), BAR, W)
    for x in (-0.464, 0.004, 0.464):
        a = (x, -0.560, UP_ - 0.026); k.box(b, (0.040, 0.004, 0.330), (x, -0.002, -0.110), bev=0.001, segs=1); k.rod(b, (x, -0.004, -0.0265), a, BAR, 10); k.rod(b, (x, -0.004, -0.230), (x, -0.330, -0.018), 0.0090, 8)          # arm under the bars, brace
        for z in (0.030, -0.250): k.bolt((x, -0.004, z), 0.0065, axis="y")
        k.col((0.012, 0.560, 0.024), (x, -0.280, -0.0145), (-3.1, 0, 0))
    k.static()

# ------------------------------------------------------------------ nails and hooks
NAIL = 0.0021
def nail(k, spots=((0, 0, 0.034, False),), **_):
    """Nails and screw hooks of one wall in one mesh: spots = (x, z, length, screw hook). Origin on the wall. What hangs on one carries its loop NAIL above that height."""
    for x, z, L, hook in spots:
        if hook: k.bars("zinc_screw", [(x, 0.002, z), (x, -L, z), (x, -L - 0.010, z + 0.020)], NAIL, 7, 0.008); k.lathe("zinc_screw", [(0, 0), (0.0062, 0), (0.0055, 0.0020), (0, 0.0024)], (x, 0, z), axis="y", n=10)
        else: k.rod("steel", (x, 0.002, z), (x, -L, z), NAIL, 7); k.lathe("steel", [(0, 0), (0.0046, 0), (0.0046, 0.0012), (0, 0.0014)], (x, -L, z), axis="y", n=9)
    k.static()


def camp_chair(k, cell="#teal", length=0.86, **_):
    """Folding chair in its sleeve, hangs on the cord that closes the sleeve."""
    s, L = k.seed, length; S = []
    for i in range(11):
        t = i / 10; R = (0.030 if t == 0 else 0.046 if t == 0.1 else 0.066 + 0.006 * math.sin(5 * t + s)) * (0.86 if t == 1 else 1); z = -0.105 - L * t
        S.append([(R * (1 + 0.07 * math.sin(3 * a + 4 * t + s) + 0.04 * math.sin(5 * a - 9 * t)) * math.cos(a), R * 0.94 * (1 + 0.05 * math.sin(2 * a + 7 * t + s)) * math.sin(a), z + (0.012 * math.sin(2 * a + s) if t == 0 else 0)) for a in [2 * math.pi * j / 16 for j in range(16)]])
    k.loft(cell, S, angle=80, dens=0.35); k.bars("black", [(-0.018, 0, -0.112), (-0.009, 0, -0.030), (0, 0, 0), (0.009, 0, -0.030), (0.018, 0, -0.112)], 0.0024, 6, 0.004)
    k.box("black", (0.020, 0.014, 0.026), (0, 0, -0.080), bev=0.004); k.tube("black", [(0.030, -0.054, -0.170), (0.075, -0.066, -0.300), (0.092, -0.060, -0.520), (0.070, -0.066, -0.740), (0.028, -0.052, -0.880)], 0.0095, 6, smooth=4)          # strap for the shoulder
    k.box("aged_white", (0.050, 0.0010, 0.030), (0.0, -0.0705, -0.36), (0, 4, 0), bev=0); k.col((0.120, 0.116, L), (0, 0, -0.105 - L / 2)); k.hung(3.1, "fabric", "folding chair", (0, -0.0024), settle=False)

def wreath(k, **_):
    """Christmas wreath, 0.42 across. It was to go up to the attic in January."""
    R, r, q = 0.155, 0.027, k.r; k.tube("bristle_green", [(R * math.cos(a), 0, R * math.sin(a)) for a in [2 * math.pi * i / 26 for i in range(26)]], r, 8, closed=True); P, F, UV = [], [], []
    for i in range(230):
        a, b = q.uniform(0, 6.283), q.uniform(-2.2, 2.2); ra, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a))); n = ra * math.cos(b) - Vector((0, 1, 0)) * abs(math.sin(b)); c = ra * R + n * r * 0.92; e = c + (n + t * q.uniform(0.3, 1.3)).normalized() * q.uniform(0.022, 0.046); w = n.cross(e - c).normalized() * 0.0016; j = len(P)
        for _o in (0, 1): P += [tuple(c - w), tuple(c + w), tuple(e + w * 0.3), tuple(e - w * 0.3)]          # needles: both sides have their own points
        F += [[j, j + 1, j + 2, j + 3], [j + 7, j + 6, j + 5, j + 4]]; UV += [(0, 0), (0.003, 0), (0.003, 0.03), (0, 0.03)] * 2
    k.keep(np_mesh("p", P, F, UV, None, angle=100), "bristle_green", dens=0.0); f = hl.rounded_rect(0.0016, 0.030, 0.0007, 1); y = -r - 0.012; z = -R + 0.004
    for s in (-1, 1):
        k.sweep("red", [(0, y, z), (s * 0.034, y - 0.020, z + 0.008), (s * 0.074, y - 0.016, z + 0.013 - 0.004 * s), (s * 0.078, y - 0.001, z + 0.010), (s * 0.036, y + 0.003, z + 0.003), (0, y, z)], f, up=(0, 0, 1), smooth=3)          # loops of the bow, 30 mm ribbon standing on edge
        k.sweep("red", [(0, y, z), (s * 0.022, y - 0.004, z - 0.040), (s * 0.034, y - 0.001, z - 0.092)], hl.rounded_rect(0.026, 0.0016, 0.0007, 1), up=(0, -1, 0), smooth=3)          # its ends hang down
    k.sphere("red", 0.0130, (0, y - 0.004, z), 10, scale=(1.1, 0.8, 1.0))
    for a in (25, 62, 118, 160, 205, 338): k.sphere("red", 0.0065, (R * math.cos(RAD(a)), -r - 0.002, R * math.sin(RAD(a))), 8)
    k.col((0.36, 0.050, 0.070), (0, 0, R)); k.col((0.36, 0.050, 0.070), (0, 0, -R)); k.col((0.070, 0.050, 0.25), (R, 0, 0)); k.col((0.070, 0.050, 0.25), (-R, 0, 0)); k.hung(0.42, "plastic", "Christmas wreath", (0, R - r), settle=False)

def cord_coil(k, cell="orange", **_):
    """Extension cord, wound over hand and elbow, six turns."""
    q, r = k.r, 0.0042; P = []; m = 14
    for i in range(6 * m + 1): t = 2 * math.pi * i / m; e = 1 + 0.05 * math.sin(i * 0.37); P.append(((0.088 + 0.010 * math.sin(i * 0.21)) * e * math.sin(t), -0.005 * (i / m - 3) + 0.003 * math.sin(i * 1.3), -r - 0.205 + (0.205 if math.cos(t) > 0.9 else 0.205 * (1 + 0.09 * math.sin(i * 0.5))) * math.cos(t)))
    P += [(0.060, -0.022, -0.110), (0.058, -0.026, -0.300), (0.050, -0.024, -0.455)]; k.tube(cell, P, r, 6, smooth=2)
    k.box("black", (0.026, 0.024, 0.034), (0.050, -0.024, -0.468), bev=0.004); [k.box("brass", (0.0062, 0.0015, 0.016), (0.050, -0.024 + s * 0.0063, -0.492), bev=0, segs=1) for s in (-1, 1)]          # plug, blades down
    k.box("blue", (0.200, 0.046, 0.024), (0, -0.001, -0.150), (0, 4, 0), bev=0.004)          # hook and loop strap round all of it
    k.col((0.200, 0.044, 0.420), (0, 0, -0.215)); k.hung(1.7, "rubber", "extension cord", (0, -2 * r), settle=False)

def scraper(k, **_):
    """Ice scraper with a brush, 0.56 long, hangs on the hole in its handle."""
    k.sweep("sky", [(0.0115 * math.cos(a), 0, 0.0115 * math.sin(a) - 0.0115) for a in [2 * math.pi * i / 16 for i in range(16)]], hl.rounded_rect(0.006, 0.010, 0.002, 1), closed=True, up=(0, 1, 0)); k.rod("sky", (0, 0, -0.024), (0, 0, -0.480), 0.0095, 10)
    k.lathe("black", [(0, -0.030), (0.0140, -0.032), (0.0160, -0.060), (0.0148, -0.110), (0.0160, -0.150), (0.0140, -0.166), (0, -0.168)], n=14); k.box("sky", (0.024, 0.026, 0.215), (0, 0, -0.330), bev=0.005)
    for i in range(9): z = -0.236 - i * 0.0235; k.loft("bristle_dark", [ring_xy(0.009, 0.018, 0.0, 0.003, 1), ring_xy(0.011, 0.022, 0.045, 0.003, 1), ring_xy(0.015, 0.026, 0.062, 0.003, 1, 0.003 * math.sin(i * 2.1))], dens=0.3); k.turn(Matrix.Translation((0.011, 0, z)) @ Matrix.Rotation(RAD(90), 4, "Y"), len(k.parts) - 1)          # tufts to the side, bent by use
    k.extrude("sky", [(-0.018, -0.470), (0.018, -0.470), (0.052, -0.505), (0.055, -0.556), (-0.055, -0.556), (-0.052, -0.505)], 0.0055, (0, 0.00275, 0), plane="xz", bev=0.0012); k.box("brass", (0.108, 0.0020, 0.007), (0, 0, -0.5580), bev=0, segs=1)
    k.col((0.030, 0.026, 0.450), (0, 0, -0.250)); k.col((0.060, 0.026, 0.205), (0.045, 0, -0.330)); k.col((0.108, 0.006, 0.085), (0, 0, -0.515)); k.hung(0.31, "plastic", "ice scraper", (0, -0.0030), settle=True)

def vest(k, **_):
    """Life jacket of a child, still a little sandy from last year's ferry. Hangs on its collar loop."""
    s = k.seed; d = lambda P, q=0: P * (1 + 0.05 * noise(P, 9, s + q))[:, None]
    k.soft("#orange", (0.270, 0.038, 0.330), (0, 0.0, -0.235), (0, 0, 0), 0.016, 0.075, 1, lambda P: d(P, 1), dens=0.05); k.soft("#orange", (0.170, 0.036, 0.120), (0, 0.004, -0.055), (0, 0, 0), 0.016, 0.075, 1, lambda P: d(P, 2), dens=0.05)          # back, collar
    for x in (-1, 1):
        k.soft("#orange", (0.128, 0.036, 0.300), (x * 0.069, -0.047, -0.262), (0, 0, x * 5), 0.016, 0.075, 1, lambda P, x=x: d(P, 5 + x), dens=0.05); k.soft("#teal", (0.050, 0.050, 0.070), (x * 0.092, -0.024, -0.095), (0, x * 10, 0), 0.014, 0.05, 1, dens=0.05)          # front, shoulders
        for z in (-0.195, -0.310): k.box("black", (0.120, 0.0020, 0.025), (x * 0.076, -0.0670, z), (0, 0, x * 5), bev=0, segs=1)
    for z in (-0.195, -0.310): k.box("black", (0.040, 0.010, 0.030), (0.004, -0.0705, z), bev=0.003)          # buckles, closed
    k.tube("black", [(-0.022, 0.004, -0.004), (-0.016, 0.004, 0.022), (0, 0.004, 0.030), (0.016, 0.004, 0.022), (0.022, 0.004, -0.004)], 0.0030, 6, smooth=4)
    k.col((0.270, 0.076, 0.330), (0, -0.020, -0.240)); k.hung(0.48, "foam", "life jacket", (0, 0.0270), settle=False)

def bungees(k, gap=0.040, **_):
    """Three elastic cords laid over one hook (small/wall_things hook carries 40 to 55 mm in front of the wall), wire hooks at both ends."""
    for i, (cell, L0, L1, x, y) in enumerate((("red", 0.330, 0.365, -0.010, -0.006), ("bristle_green", 0.255, 0.240, 0.004, 0.003), ("blue", 0.420, 0.385, 0.014, 0.000))):
        r = 0.0040; w = 0.010 + 0.004 * i; P = [(x - w * 1.4, y, -L0), (x - w, y + 0.002, -L0 * 0.5), (x * 0.4 - 0.007, y, -0.012), (x * 0.4, y, 0.0040 + 0.0004 * i), (x * 0.4 + 0.007, y, -0.012), (x + w, y - 0.002, -L1 * 0.5), (x + w * 1.6, y, -L1)]; k.tube(cell, P, r, 6, smooth=4)
        for px, z in ((P[0][0], -L0), (P[-1][0], -L1)): k.tube("zinc_screw", [(px, y, z + 0.006), (px, y, z - 0.014), (px + 0.004, y, z - 0.030), (px + 0.014, y, z - 0.034), (px + 0.019, y, z - 0.022)], 0.0016, 5, smooth=3); k.cyl("black", 0.0058, 0.016, (px, y, z - 0.006), n=8, bev=0.001)
    k.col((0.050, 0.020, 0.380), (0, 0, -0.200)); k.hung(0.21, "rubber", "bungee cords", (0, 0), settle=False, gap=gap)

def calendar(k, **_):
    """From the garage in Dunmore: one sheet of twelve on a cardboard back, a hole for the nail. The oil change is on the 16th."""
    w, h = k.size_of("#calendar"); c = lambda P: P - np.stack([0 * P[:, 0], 0.0018 + 0.020 * np.clip((-P[:, 2] - 0.10) / 0.115, 0, 1) ** 2 * np.clip((0.06 - P[:, 0]) / 0.20, 0, 1) ** 1.4, 0 * P[:, 0]], 1)          # lower left corner curls
    k.box("@k_cardboard", (w - 0.002, 0.0014, h - 0.002), (0, 0, 0), bev=0, segs=1); k.picture("#calendar", w, h, (0, 0, 0), (0, 0, 0), 10, 14, c); k.back("aged_white", w, h, (0, 0.0003, 0), (0, 0, 0), 10, 14, c)
    k.box("steel", (w - 0.004, 0.0040, 0.0100), (0, -0.0010, h / 2 - 0.004), bev=0.001, segs=1); k.lathe("steel", [(0.0042, 0), (0.0068, 0), (0.0068, 0.0010), (0.0042, 0.0010), (0.0042, 0)], (0, -0.0028, h / 2 - 0.0120), axis="y", n=14)          # metal rail with an eye
    k.col((w, 0.004, h), (0, -0.001, 0)); k.hung(0.095, "cardboard", "wall calendar", (0, h / 2 - 0.0078), settle=False)

def _round(k, cell, R, at):
    """A square picture as a disc that looks to -Y."""
    n = 36; P = [at] + [(at[0] + R * math.cos(2 * math.pi * i / n), at[1], at[2] + R * math.sin(2 * math.pi * i / n)) for i in range(n)]; U = [(0.5, 0.5)] + [(0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]; return k.keep(np_mesh("p", P, F, [U[v] for f in F for v in f], None), cell, "cover", dens=0.0)

def thermometer(k, **_):
    """Enamelled dial of Tuttle Hardware, 22 cm. It shows 84."""
    k.lathe("red_chipped", [(0, 0), (0.108, 0), (0.111, 0.004), (0.111, 0.013), (0.107, 0.016), (0.1035, 0.0145), (0.1035, 0.0100), (0, 0.0100)], axis="y", n=36); _round(k, "#thermo", 0.1035, (0, -0.0106, 0)); k.bolt((0, -0.0100, 0.090), 0.0036, axis="y"); k.col((0.200, 0.016, 0.200), (0, -0.008, 0)); k.static()

def bottle_opener(k, **_):
    """Cast iron, screwed to the front of the bench. The caps go into the tin, mostly."""
    c = "steel_dark"; k.extrude(c, smooth2([(-0.024, -0.034), (0, -0.040), (0.024, -0.034), (0.028, 0.0), (0.022, 0.034), (0, 0.040), (-0.022, 0.034), (-0.028, 0.0)], 2), 0.0050, (0, 0, 0), plane="xz", bev=0.0012, segs=1); k.sweep(c, [(0.017 * math.cos(RAD(a)), -0.0050 - 0.021 * math.sin(RAD(a)), 0.006) for a in range(0, 181, 18)], hl.rounded_rect(0.0050, 0.0170, 0.0016, 1), smooth=0); k.box(c, (0.014, 0.012, 0.004), (0, -0.0100, -0.004), (18, 0, 0), bev=0.001)
    for z in (0.027, -0.027): k.lathe("zinc_screw", [(0, 0.0022), (0.0036, 0.0016), (0.0044, 0), (0, 0)], (0, -0.0050, z), axis="y", n=10)
    k.static()

# ------------------------------------------------------------------ fishing
PEG = 0.55                                               # half distance of the two pegs of a rod
def rod_rack(k, **_):
    """Two short boards with two pegs each, origin on the wall in the middle, height of the upper pegs' upper side. The second pair is 0.115 lower."""
    for s in (-1, 1):
        k.board(0.230, 0.064, 0.018, (s * PEG, -0.009, -0.060), "z", "@garage_lumber_old")
        for z in (0.0, -0.115): k.bars("ash", [(s * PEG, -0.018, z - 0.006), (s * PEG, -0.066, z - 0.006), (s * PEG, -0.082, z + 0.014)], 0.0060, 8, 0.010); k.col((0.012, 0.050, 0.012), (s * PEG, -0.043, z - 0.006)); k.col((0.012, 0.012, 0.030), (s * PEG, -0.080, z + 0.006))
        for z in (0.030, -0.150): k.lathe("zinc_screw", [(0, 0.0012), (0.0040, 0.0008), (0.0046, 0), (0, 0)], (s * PEG, -0.018, z), axis="y", n=8)
    k.static()

def rod(k, n=0, flip=False, **_):
    """Spinning rod, five feet, on two pegs PEG left and right of the origin: the cork lies on one, the thin end on the other, so it slopes a little. The reel hangs below."""
    a, b = ("#mower_red", "dark_grey") if n % 2 == 0 else ("#snow_blue", "aged_white"); RC, RT = 0.0125, 0.0024; X_ = lambda x: 0.0052 - 0.0030 * (x + 0.46) / 1.21
    k.tube(a, [(-0.470, 0, 0), (-0.10, 0, 0), (0.30, 0, 0), (0.75, 0, 0)], 0.0052, 7, scale=[1.0, 0.82, 0.60, 0.26])
    k.lathe("#gumwall", [(0, -0.752), (0.0110, -0.752), (RC, -0.745), (RC, -0.480), (0.0085, -0.462), (0, -0.462)], axis="x", n=12, dens=0.25); k.cyl("black", 0.0132, 0.012, (-0.757, 0, 0), axis="x", n=12, bev=0.003); k.cyl("chrome", 0.0136, 0.100, (-0.690, 0, 0), axis="x", n=12, bev=0.002)
    for i, x in enumerate((-0.250, -0.030, 0.170, 0.350, 0.510, 0.650, 0.746)): q = 0.0125 - 0.0014 * i; k.tube("chrome", [(x, q * math.sin(t), -X_(x) - q * 1.05 - q * math.cos(t)) for t in [2 * math.pi * j / 10 for j in range(10)]], 0.0007, 4, closed=True)          # guides, below like the reel
    # reel: foot, body, spool, crank
    k.box(b, (0.052, 0.012, 0.004), (-0.640, 0, -0.0146), bev=0.001, segs=1); k.box(b, (0.012, 0.010, 0.040), (-0.640, 0, -0.034), (0, 8, 0), bev=0.003); k.lathe(b, [(0, -0.030), (0.016, -0.030), (0.022, -0.014), (0.022, 0.010), (0.018, 0.020), (0, 0.020)], (-0.640, 0, -0.070), axis="x", n=16); k.lathe("chrome", [(0, 0.020), (0.021, 0.020), (0.021, 0.024), (0.0165, 0.026), (0.0165, 0.044), (0.021, 0.046), (0.021, 0.050), (0, 0.052)], (-0.640, 0, -0.070), axis="x", n=16)
    s = 1 if flip else -1; k.bars("chrome", [(-0.645, s * 0.020, -0.070), (-0.645, s * 0.040, -0.070), (-0.665, s * 0.044, -0.104)], 0.0024, 6, 0.006); k.cyl("black", 0.0075, 0.018, (-0.665, s * 0.054, -0.104), axis="y", n=10, origin="center", bev=0.003)          # the crank always looks into the room
    t = math.degrees(math.atan2(RC - 0.0023, 2 * PEG)); k.col((0.280, 0.022, 2 * RC), (-0.610, 0, 0)); k.col((1.210, 0.0046, 0.0046), (0.145, 0, 0)); k.col((0.085, 0.044, 0.046), (-0.628, 0, -0.070))
    k.pose((Matrix.Rotation(math.pi, 4, "Z") if flip else Matrix.Identity(4)) @ Matrix.Translation((0, 0, (RC + 0.0023) / 2 + 0.0006)) @ Matrix.Rotation(RAD(t), 4, "Y")); k.done(0.36, "plastic", "fishing rod", rest=None, com=(-0.50 * (-1 if flip else 1), 0, -0.018))

def tackle_box(k, **_):
    """Green box, lid with a handle, a tray with three bobbers and a spool in it."""
    w, d, h = 0.380, 0.200, 0.115; g = "#spruce"; k.keep(tray_mesh("p", [(w - 0.016, d - 0.016, 0.0, 0.010), (w - 0.012, d - 0.012, 0.004, 0.012), (w, d, h, 0.014)], 0.0030), g)
    k.box("aged_white", (w - 0.030, d - 0.030, 0.003), (0, 0, h - 0.045), bev=0); [k.box("aged_white", (0.0025, d - 0.032, 0.030), (x, 0, h - 0.030), bev=0, segs=1) for x in (-0.090, 0.020, 0.105)]; k.box("aged_white", (w - 0.032, 0.0025, 0.030), (0, 0.010, h - 0.030), bev=0, segs=1)
    for x, y, r in ((-0.135, 0.045, 0.0125), (-0.112, 0.062, 0.0095), (-0.060, -0.040, 0.0125)): k.sphere("red", r, (x, y, h - 0.0435 + r), 12); k.lathe("white", [(r * 1.02, 0), (r * 0.72, r * 0.72), (0, r * 1.02)], (x, y, h - 0.0435 + r), n=12)
    k.lathe("bristle_green", [(0, 0), (0.024, 0), (0.024, 0.003), (0.019, 0.004), (0.019, 0.016), (0.024, 0.017), (0.024, 0.020), (0, 0.020)], (0.065, -0.050, h - 0.0435), n=18); k.box("#orange", (0.060, 0.012, 0.010), (-0.020, 0.055, h - 0.038), (0, 0, 24), bev=0.004)          # line, a lure
    k.col((w - 0.012, d - 0.012, 0.004), (0, 0, 0.002)); k.col((w - 0.030, d - 0.030, 0.004), (0, 0, h - 0.0450))
    for s in (-1, 1): k.col((0.005, d - 0.006, h), (s * (w / 2 - 0.004), 0, h / 2)); k.col((w - 0.006, 0.005, h), (0, s * (d / 2 - 0.004), h / 2))
    l = k.child("tackle_lid", (0, d / 2 - 0.002, h + 0.0015)); y = -d / 2 + 0.002; o = tray_mesh("p", [(w - 0.050, d - 0.050, 0.0, 0.016), (w - 0.012, d - 0.012, 0.030, 0.016), (w + 0.004, d + 0.004, 0.050, 0.014)], 0.0030); o.data.transform(Matrix.Translation((0, y, 0.050)) @ Matrix.Rotation(math.pi, 4, "X")); l.keep(o, g)
    l.bars("black", [(-0.062, y, 0.048), (-0.058, y, 0.076), (0.058, y, 0.076), (0.062, y, 0.048)], 0.0060, 8, 0.012); l.box("chrome", (0.030, 0.0030, 0.034), (0, y - d / 2 - 0.0036, 0.004), bev=0.001, segs=1); l.col((w - 0.020, d - 0.020, 0.044), (0, y, 0.028)); l.col((0.130, 0.014, 0.030), (0, y, 0.066))
    l.joint(joint="hinge", axis="-x", min=0, max=105, name="tackle box lid", feel="lid", mass=0.35, mat="plastic", part="tackle_lid"); k.done(1.9, "plastic", "tackle box", rest=None, com=(0, 0, 0.060))

# ------------------------------------------------------------------ floor
def shop_vac(k, **_):
    """Haldane shop vac, 12 gallons, hose round its casters, wand in the clip."""
    k.lathe("#graphite", [(0, 0.0550), (0.150, 0.0550), (0.164, 0.0620), (0.180, 0.3300), (0.188, 0.3340), (0.188, 0.3450), (0, 0.3450)], n=30, dens=0.25); k.lathe("#torvik", [(0, 0.3450), (0.187, 0.3450), (0.190, 0.3520), (0.188, 0.3860), (0.172, 0.4300), (0.132, 0.4620), (0, 0.4680)], n=30, dens=0.35); k.lathe("#graphite", [(0, 0.4620), (0.104, 0.4620), (0.104, 0.4740), (0.098, 0.5080), (0.080, 0.5230), (0, 0.5250)], n=26, dens=1.6)
    for i in range(12): a = 2 * math.pi * i / 12; k.box("black", (0.0030, 0.0180, 0.0220), (0.1025 * math.cos(a), 0.1025 * math.sin(a), 0.4910), (0, -8, math.degrees(a)), bev=0, segs=1)          # vents of the motor
    k.bars("black", [(-0.066, 0, 0.500), (-0.066, 0, 0.572), (0.066, 0, 0.572), (0.066, 0, 0.500)], 0.0110, 10, 0.022); k.box("red", (0.022, 0.030, 0.008), (0, -0.074, 0.5240), (8, 0, 0), bev=0.002); k.picture("#haldane", 0.110, 0.025, (0, 0, 0), (0, 0, 0), 6, 1, lambda P: np.stack([(0.1904 - 0.059 * (P[:, 2] + 0.0170)) * np.sin(P[:, 0] / 0.19), -(0.1904 - 0.059 * (P[:, 2] + 0.0170)) * np.cos(P[:, 0] / 0.19), P[:, 2] + 0.3690], 1))          # follows the cone of the head
    for s in (-1, 1): k.box("black", (0.010, 0.050, 0.070), (s * 0.1920, 0, 0.3480), bev=0.003)          # clamps
    for a in (45, 135, 225, 315):
        x, y = 0.150 * math.cos(RAD(a)), 0.150 * math.sin(RAD(a)); k.box("black", (0.060, 0.044, 0.030), (x, y, 0.0620), (0, 0, a), bev=0.006); k.cyl("rubber", 0.0240, 0.018, (x * 1.06, y * 1.06, 0.0240), (0, 0, a + (30 if a == 45 else -65)), axis="x", n=14, origin="center", bev=0.003); k.rod("zinc", (x * 1.06, y * 1.06, 0.024), (x * 1.06, y * 1.06, 0.050), 0.0050, 6)
    k.cyl("black", 0.0330, 0.050, (0, -0.160, 0.2500), axis="y", n=18, bev=0.003)          # inlet
    # the hose lies once round the casters (they reach to 0.183), so the thing needs no more floor than itself
    W = [(0, -0.205, 0.2500), (0.020, -0.238, 0.2350), (0.075, -0.236, 0.1300), (0.135, -0.180, 0.0450), (0.190, -0.100, 0.0225), (0.2145, 0.010, 0.0225), (0.180, 0.118, 0.0225), (0.085, 0.198, 0.0225), (-0.035, 0.2125, 0.0225), (-0.140, 0.163, 0.0225), (-0.207, 0.060, 0.0225)]; Q = hl.catmull(W, 7); k.tube("black", [tuple(p) for p in Q], 0.0218, 8, scale=[1.0 if i % 2 else 0.86 for i in range(len(Q))], dens=0.3); k.cyl("#graphite", 0.0235, 0.055, (-0.2080, 0.0620, 0.0238), (0, 0, -78), axis="x", n=12, origin="center", bev=0.004)
    x, y = 0.1060, 0.1836; k.rod("#graphite", (x, y, 0.082), (x, y, 0.660), 0.0165, 12, dens=0.3); k.box("black", (0.050, 0.036, 0.040), (x * 0.95, y * 0.95, 0.3500), (0, 0, 60), bev=0.004); k.loft("#graphite", [ring_xy(0.036, 0.036, 0.0, 0.015, 3), ring_xy(0.070, 0.036, 0.040, 0.010, 3), ring_xy(0.110, 0.030, 0.058, 0.006, 3)], dens=0.3); k.turn(Matrix.Translation((x, y, 0.655)) @ Matrix.Rotation(RAD(-24), 4, "Z"), len(k.parts) - 1)          # wand upright in its clip, floor mouth on top
    k.col((0.330, 0.330, 0.050), (0, 0, 0.0250)); k.col((0.376, 0.376, 0.420), (0, 0, 0.2600), kind="cylinder"); k.col((0.200, 0.200, 0.115), (0, 0, 0.5250), kind="cylinder"); k.col((0.036, 0.036, 0.200), (x, y, 0.6000)); k.done(8.2, "plastic", "shop vac", com=(0, 0, 0.27), friction=0.35)

def bat(k, **_):
    """Nora's first softball bat, 31 inches, too light for her by now (the good one is in the bat bag). Stands on its thick end; BAT = lean() for its knob."""
    k.lathe("#teal", [(0, 0), (0.0265, 0), (0.0280, 0.0030), (0.0285, 0.2600), (0.0255, 0.3600), (0.0180, 0.4700), (0.0128, 0.5300), (0, 0.5300)], n=22, dens=0.35); k.lathe("black", [(0, 0.5300), (0.0136, 0.5300), (0.0128, 0.7500), (0.0150, 0.7580), (0.0245, 0.7650), (0.0250, 0.7740), (0.0170, 0.7800), (0, 0.7810)], n=18, dens=0.6)
    k.text("cream", "BELLFIELD", 0.022, (0, -0.0285, 0.150), (90, 90, 0)); k.bend(lambda P: np.stack([0.0288 * np.sin(P[:, 0] / 0.0288), -0.0288 * np.cos(P[:, 0] / 0.0288), P[:, 2]], 1)); k.col((0.050, 0.050, 0.300), (0, 0, 0.150), kind="cylinder"); k.col((0.024, 0.024, 0.480), (0, 0, 0.540)); k.done(0.66, "metal_thin", "softball bat", com=(0, 0, 0.30))
BAT = (13.0, 0.774 * math.sin(RAD(13)) + 0.0250 * math.cos(RAD(13)) + 0.0015, 0.0265 * math.sin(RAD(13)))

def jug(k, level=0.6, **_):
    """One gallon of washer fluid."""
    B = [ring_xy(w, d, z, 0.030, 4, 0, cy) for z, w, d, cy in ((0, 0.132, 0.132, 0), (0.005, 0.146, 0.146, 0), (0.190, 0.148, 0.148, 0), (0.225, 0.128, 0.120, -0.010), (0.252, 0.076, 0.070, -0.026), (0.266, 0.044, 0.044, -0.034), (0.284, 0.040, 0.040, -0.034))]; k.loft("sky", B, angle=60, dens=0.7); k.lathe("white", [(0, 0.2720), (0.0235, 0.2720), (0.0235, 0.2920), (0.0220, 0.2940), (0, 0.2940)], (0, -0.034, 0), n=18)
    k.tube("sky", [(0, -0.006, 0.250), (0, 0.030, 0.252), (0, 0.062, 0.226), (0, 0.066, 0.180)], 0.0105, 8, smooth=3); k.stick("#washerfluid", (0, -0.0746, 0.100), (0, 1.5, 0)); k.col((0.148, 0.148, 0.205), (0, 0, 0.1025)); k.col((0.060, 0.080, 0.080), (0, -0.026, 0.245)); k.done(0.2 + 3.7 * level, "plastic", "washer fluid", com=(0, 0, 0.03 + 0.09 * level))

def stick(k, L=1.60, w=0.057, t=0.017, cell="@garage_lumber", **_):
    """Rest of a board, stands on its end: w to the side, t to the wall."""
    wood = cell[0] == "@"; k.box(cell, (w, t, L), (0, 0, L / 2), bev=0.0016, segs=1, **({"grain": "z"} if wood else {}))
    if not wood: k.box("pine_bare", (w - 0.002, t - 0.002, 0.0006), (0, 0, L + 0.0001), bev=0, segs=1)          # sawn end of a painted board
    k.col((w, t, L), (0, 0, L / 2)); k.done(round(480 * L * w * t, 3), "wood", "piece of trim" if not wood else "board", friction=0.6)

def pipe(k, L=1.85, r=0.0134, **_):
    """Plastic water pipe, 3/4 inch."""
    k.lathe("aged_white", [(r, 0), (r, L), (r - 0.0028, L), (r - 0.0028, 0), (r, 0)], n=14, dens=0.9); k.box("grey", (0.0006, 0.004, 0.40), (0, -r - 0.0001, L * 0.6), (0, 0, 90), bev=0, segs=1); k.col((2 * r, 2 * r, L), (0, 0, L / 2), kind="cylinder"); k.done(round(0.33 * L, 3), "plastic", "plastic pipe", friction=0.6)

def leaves(k, n=6, spread=0.30, **_):
    """Last year's leaves, they blow in under the big door and nobody sweeps the corners."""
    q = k.r
    for i in range(n):
        c = "%leaf_a" if q.random() < 0.55 else "%leaf_b"; w, h = k.size_of(c); s = q.uniform(0.62, 1.02); a, b = q.uniform(0.006, 0.022), q.uniform(-0.12, 0.12); d = spread * q.random() ** 0.7; t = q.uniform(0, 6.283)
        k.picture(c, w * s, h * s, (d * math.cos(t), 0.45 * d * math.sin(t), 0.0014 + 0.0007 * i), (-90, 0, q.uniform(0, 360)), 4, 4, lambda P, a=a, b=b, w=w: P - np.stack([0 * P[:, 0], a * np.abs(P[:, 0] / (w / 2)) ** 1.6 + np.maximum(0, b * P[:, 2]), 0 * P[:, 0]], 1))
    k.static()

def pop_stick(k, **_): k.box("pine_bare", (0.114, 0.0098, 0.0019), (0, 0, 0.00095), bev=0.0008, segs=1); k.box("terracotta_plain", (0.052, 0.0094, 0.0002), (0.026, 0, 0.00195), bev=0, segs=1); k.done(0.0014, "wood", "popsicle stick", "box")

# ------------------------------------------------------------------ bench
def safety_glasses(k, **_):
    """Open, lenses to the front, they stand on the lower edge of the lens and on the ends of the temples."""
    n = 14; A = [RAD(-64 + 128 * i / n) for i in range(n + 1)]; x = lambda a: 0.0800 * math.sin(a); y = lambda a: -0.030 - 0.050 * math.cos(a) + 0.030; low = lambda a: 0.0012 + 0.016 * max(0.0, 1 - (abs(x(a)) / 0.016) ** 2); P = [(x(a), y(a), low(a)) for a in A] + [(x(a) * 1.01, y(a) + 0.004, 0.0420) for a in A]; m = n + 1
    F = [(i, i + 1, m + i + 1, m + i) for i in range(n)]; k.sheet(np_mesh("p", P, F, [P[v][::2] for f in F for v in f], None), "@k_plastic_clear", 0.0018); k.tube("black", [(px, py, 0.0428) for px, py, _z in P[m:]], 0.0026, 6)
    for s in (-1, 1): k.tube("black", [(s * 0.0726, -0.0180, 0.0420), (s * 0.0730, 0.0200, 0.0400), (s * 0.0715, 0.0700, 0.0300), (s * 0.0690, 0.0980, 0.0038)], 0.0030, 6, smooth=3)
    k.col((0.150, 0.062, 0.042), (0, -0.044, 0.022)); [k.col((0.006, 0.105, 0.020), (s * 0.072, 0.045, 0.026), (-14, 0, 0)) for s in (-1, 1)]; k.done(0.028, "plastic", "safety glasses", com=(0, -0.020, 0.024))

def sand_block(k, **_):
    k.soft("rubber", (0.066, 0.122, 0.030), (0, 0, 0.0165), r=0.008, step=0.05, segs=2); k.box("#grit", (0.0655, 0.1190, 0.0012), (0, 0, 0.0008), bev=0, segs=1); [k.box("#grit", (0.0650, 0.0012, 0.0150), (0, s * 0.0608, 0.0090), (s * 6, 0, 0), bev=0, segs=1) for s in (-1, 1)]; k.col((0.066, 0.122, 0.0315), (0, 0, 0.01575)); k.done(0.21, "rubber", "sanding block", friction=0.7)

def sand_sheet(k, **_):
    """Quarter sheet, 80 grit, used on one half, bent from the block."""
    w, h = 0.1150, 0.1400; lift = lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.015 * (np.abs(P[:, 1]) / (h / 2)) ** 2.2 + 0.004 * np.clip(P[:, 0] / w, 0, 1)], 1); k.soft("#grit", (w, h, 0.0009), (0, 0, 0.00045), r=0.0003, step=0.026, segs=1, deform=lift); k.box("bristle_tan", (w * 0.42, h * 0.28, 0.0002), (-0.020, 0.004, 0.0021), (0, 0, 5), bev=0, segs=1); k.col((w, h * 0.6, 0.002), (0, 0, 0.001)); k.done(0.006, "paper", "sandpaper")

def shavings(k, n=9, spread=0.075, **_):
    """Curls from Ray's plane, thin as paper."""
    q = k.r; P, F, UV = [], [], []
    for i in range(n):
        r0, r1, turns, W, m = q.uniform(0.004, 0.007), q.uniform(0.0085, 0.0150), q.uniform(0.9, 1.9), q.uniform(0.014, 0.034), 13; a, x, y = q.uniform(0, 6.283), spread * 1.5 * q.uniform(-1, 1), spread * 0.7 * q.uniform(-1, 1); ph = q.uniform(0, 6.283); C = []
        for j in range(m + 1): t = j / m; r = r0 + (r1 - r0) * t; f = ph + 2 * math.pi * turns * t; C.append((r * math.cos(f), r * math.sin(f), 0.004 * t * math.sin(f * 0.5)))
        z0 = min(c[1] for c in C); b = len(P); ca, sa = math.cos(a), math.sin(a)
        for u, z, s in C:
            for v in (-W / 2 + s, W / 2 + s): P.append((x + u * ca - v * sa, y + u * sa + v * ca, z - z0 + 0.0009))
        for j in range(m): F.append((b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2)); UV += [(0, 0.004 * j), (W, 0.004 * j), (W, 0.004 * j + 0.004), (0, 0.004 * j + 0.004)]
    k.sheet(np_mesh("p", P, F, UV, None, angle=100), "pine_bare", 0.0005); k.static()

def slip(k, **_):
    """Slip of Ashby Lumber for the boards of the porch step, folded once."""
    w, h = k.size_of("#lumber_slip"); f = lambda P: P - np.stack([0 * P[:, 0], 0.0010 + 0.011 * np.clip(1 - np.abs(P[:, 2] - 0.012) / 0.060, 0, 1) + 0.006 * np.clip((np.abs(P[:, 2]) - 0.065) / 0.03, 0, 1) ** 2, 0 * P[:, 0]], 1); k.picture("#lumber_slip", w, h, (0, 0, 0), (-90, 0, 0), 3, 14, f); k.back("aged_white", w, h, (0, 0, -0.0004), (-90, 0, 0), 3, 14, f)
    k.col((w, h, 0.002), (0, 0, 0.001)); k.done(0.0028, "paper", "receipt")

def ear_plug(k, cell="orange", **_): k.lathe(cell, [(0, -0.0120), (0.0062, -0.0118), (0.0066, -0.0100), (0.0060, 0.0040), (0.0044, 0.0110), (0, 0.0128)], axis="x", n=12); k.done(0.0010, "foam", "ear plug", rolls=True)
def washer(k, R=0.0095, **_): k.lathe("zinc_screw", [(R * 0.46, 0), (R, 0), (R, 0.0016), (R * 0.46, 0.0016), (R * 0.46, 0)], n=16); k.done(0.0028, "metal", "washer", "cylinder")

def towel_roll(k, **_):
    """New roll, the wrap torn open at the top."""
    r, h = 0.0612, 0.272; k.lathe("aged_white", [(0.0200, 0.0005), (r - 0.003, 0), (r, 0.004), (r, h - 0.004), (r - 0.003, h), (0.0200, h - 0.0005), (0.0200, 0.0005)], n=30, dens=0.12); k.lathe("kraft_paper", [(0.0188, 0.0008), (0.0198, 0.0008), (0.0198, h - 0.001), (0.0188, h - 0.001), (0.0188, 0.0008)], n=16, dens=0.3); w = k.size_of("#mopsy")[1]
    k.wrap("#mopsy", r + 0.0007, w, (0, 0, 0.0020), -180, 180, 30, 3, lambda P: P * [1, 1, 1] + np.stack([0 * P[:, 0], 0 * P[:, 0], np.where(P[:, 2] > w * 0.9, 0.007 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 7) - 0.005, 0)], 1)); k.col((2 * r, 2 * r, h), (0, 0, h / 2), kind="cylinder"); k.done(0.27, "paper", "paper towels", rolls=True)

def bug_spray(k, **_):
    r = 0.0262; k.lathe("steel", [(0, 0.003), (r - 0.004, 0.003), (r - 0.001, 0), (r + 0.0006, 0.0010), (r, 0.004), (r, 0.142), (r + 0.0006, 0.145), (r - 0.004, 0.149), (r - 0.011, 0.156), (0, 0.157)], n=24, dens=0.9); k.wrap("#bugspray", r + 0.0003, 0.132, (0, 0, 0.007), -180, 180, 26); k.lathe("yellow", [(0, 0.1480), (0.0180, 0.1480), (0.0185, 0.1500), (0.0180, 0.1840), (0.0160, 0.1860), (0, 0.1860)], n=18, dens=0.5); k.col((2 * r, 2 * r, 0.186), (0, 0, 0.093), kind="cylinder"); k.done(0.21, "metal_thin", "bug spray", com=(0, 0, 0.07), rolls=True)

KINDS = {f.__name__: f for f in (tyre, tyre_rack, nail, camp_chair, wreath, cord_coil, scraper, vest, bungees, calendar, thermometer, bottle_opener, rod_rack, rod, tackle_box, shop_vac, bat, jug, stick, pipe, leaves, pop_stick, safety_glasses, sand_block, sand_sheet, shavings, slip, ear_plug, washer, towel_roll, bug_spray)}
build = assembler(KINDS)
