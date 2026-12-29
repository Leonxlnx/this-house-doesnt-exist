"""Garage, what hangs on walls and ceiling (cook/lanes/E/detail_small.md). All fixed; origin on the wall (front -Y) or on the ceiling. kind:
panel      electrical panel 0.36 x 0.70, door with the written list of circuits, main switch, two steel pipes up to the ceiling (up = from the middle of the panel to the ceiling)
shelf      board on flat iron brackets, z 0 = its upper side (L, D, metal, n brackets, drop = length of the leg on the wall)
drawers    cabinet for small parts, twelve clear drawers with labels, all of them open. 0.24 x 0.15 x 0.33
straps     two steel straps that hold the water heater, origin = middle of the tank on the floor of the garage/water_heater (wall 0.354 behind it)
reel       retracting extension cord on the ceiling, its end 0.75 m below the drum
rack       storage rack below the ceiling, L x W, deck DECK below it
ladder     extension ladder lying on two hooks, z 0 = underside of the lower rail"""
import hl, sys
if hl.ROOT + "/blender/assets/garage" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/garage")
from gd_common import *
META = {"id": "gd_wall", "size": [0.40, 0.12, 0.80], "room": "garage"}
STEEL, IRON, OAK = "@garage_heater", "@metal_black", "@oak_furniture"
DECK = 0.740

def panel(k, up=1.18, **_):
    w, h, d = 0.356, 0.700, 0.098
    k.extrude(STEEL, hl.rounded_rect(w, h, 0.003, 2), d, (0, 0, 0), plane="xz", bev=0, segs=1, holes=[hl.rounded_rect(w - 0.012, h - 0.012, 0.002, 2)]); k.plate(STEEL, w + 0.008, h + 0.008, 0.0024, (0, -d - 0.0002, 0), 0.004, (0.262, 0.512, 0.003)); k.box("dark_grey", (w - 0.013, 0.002, h - 0.013), (0, -0.0600, 0), bev=0)
    for s in (-1, 1):
        for i in range(10): z = 0.120 - i * 0.0345; k.box("black", (0.078, 0.030, 0.0325), (s * 0.0410, -0.0760, z), bev=0); k.box("black", (0.020, 0.010, 0.0110), (s * 0.0190, -0.0925, z), (0, 0, -s * 14), bev=0)
        for z in (-0.325, 0.325): k.lathe("zinc_screw", [(0, 0.0014), (0.0044, 0.0010), (0.0050, 0), (0, 0)], (s * 0.155, -d - 0.0026, z), (90, 0, 0), n=8)
    k.box("black", (0.120, 0.034, 0.066), (0, -0.0650, 0.198), bev=0.001, segs=1)
    m = k.child("main_switch", (0, -0.0820, 0.198)); m.box("black", (0.030, 0.0180, 0.0140), (0, -0.0080, 0), bev=0.001, segs=1); m.col((0.034, 0.018, 0.020), (0, -0.008, 0)); m.joint(joint="toggle", axis="x", min=-16, max=16, name="main switch", feel="switch", part="main_switch")
    q = k.child("panel_door", (0.1290, -d - 0.0046, 0)); q.plate(STEEL, 0.257, 0.507, 0.0018, (-0.1290, 0, 0), 0.003); q.plate(STEEL, 0.225, 0.475, 0.0014, (-0.1290, -0.0016, 0), 0.004, bev=0.0010); q.stick("&circuits", (-0.1290, 0.0004, -0.020), (0, 0, 180)); q.box("dark_grey", (0.020, 0.0050, 0.046), (-0.2400, -0.0040, 0), bev=0.0012, segs=1)
    for z in (-0.17, 0.17): q.cyl(STEEL, 0.0032, 0.050, (0.0010, -0.0004, z - 0.025), n=8, bev=0)
    q.col((0.257, 0.0040, 0.507), (-0.1290, -0.0010, 0)); q.joint(joint="hinge", axis="z", min=0, max=118, name="panel door", feel="cabinet_soft", part="panel_door")
    for x, r in ((-0.095, 0.0118), (0.060, 0.0118), (0.115, 0.0089)):
        k.cyl("zinc", r + 0.0050, 0.026, (x, -0.0480, h / 2), n=6, bev=0.0010); k.rod("#galv", (x, -0.0480, h / 2 + 0.020), (x, -0.0480, up - 0.0005), r, 10); k.lathe("#galv", [(r, up - 0.0006), (r + 0.024, up - 0.0006), (r + 0.024, up - 0.0024), (r + 0.004, up - 0.008), (r, up - 0.008)], (x, -0.0480, 0), n=16)
        z = (h / 2 + up) / 2 + 0.05; k.box("#galv", (2 * r + 0.004, 0.0440 - r, 0.018), (x, -(0.0480 - r) / 2, z), bev=0); k.box("#galv", (0.052 + 2 * r - 0.022, 0.0016, 0.018), (x, -0.0010, z), bev=0); k.lathe("#galv", [(r + 0.0002, z - 0.009), (r + 0.0018, z - 0.009), (r + 0.0018, z + 0.009), (r + 0.0002, z + 0.009)], (x, -0.0480, 0), n=12)
    k.col((w, d, h), (0, -d / 2, 0)); k.static(name="electrical panel")

def shelf(k, L=2.20, D=0.32, metal=IRON, n=4, drop=0.135, wood=OAK, edge=0.16, **_):
    t = 0.028; k.box(wood, (L, D, t), (0, -D / 2 - 0.0005, -t / 2), bev=0.0022, segs=2, grain="x"); k.col((L, D, t), (0, -D / 2, -t / 2)); a = D - 0.045; zt = -t - 0.0003
    for i in range(n):
        x = -L / 2 + edge + (L - 2 * edge) * i / (n - 1); k.box(metal, (0.030, 0.0050, drop), (x, -0.0026, zt - drop / 2), bev=0.0008, segs=1); k.box(metal, (0.030, a, 0.0050), (x, -a / 2, zt - 0.0026), bev=0.0008, segs=1)
        k.rod(metal, (x, -0.0050, zt - drop + 0.022), (x, -a + 0.030, zt - 0.0070), 0.0055, 8)
        for z in (zt - 0.026, zt - drop + 0.012): k.lathe(metal, [(0, 0.0024), (0.0036, 0.0018), (0.0048, 0), (0, 0)], (x, -0.0051, z), (90, 0, 0), n=8)
        for y in (0.030, a - 0.014): k.lathe(metal, [(0, -0.0022), (0.0034, -0.0016), (0.0046, 0), (0, 0)], (x, -y, zt - 0.0051), n=8)
    k.static()

def drawers(k, **_):
    W, D, H, t = 0.240, 0.150, 0.330, 0.0030; px, pz = (W - t) / 3, (H - t) / 4; m = "@metal_black"; k.box(m, (W, 0.0014, H), (0, -0.0008, 0), bev=0)
    for i in range(4): k.box(m, (t, D, H), (-W / 2 + t / 2 + i * px, -D / 2 - 0.0015, 0), bev=0)
    for j in range(5): k.box(m, (W - 0.0002, D - 0.0004, t), (0, -D / 2 - 0.0015, -H / 2 + t / 2 + j * pz), bev=0)
    stuff = ("zinc", "zinc_screw", "steel_dark", "brass", "zinc", "zinc_screw", "steel", "blue", "zinc", "brass", "brass", "steel_dark")
    for n in range(12):
        i, j = n % 3, 3 - n // 3; w, h, L, s = px - t - 0.0016, pz - t - 0.0016, D - 0.012, 0.0014; q = k.child(f"part_drawer_{n + 1}", (-W / 2 + t + i * px + 0.0008 + w / 2, -D - 0.0010, -H / 2 + t + j * pz + 0.0008), seed=n); c = "@garage_bin"
        q.box(c, (w, 0.0020, h - 0.004), (0, -0.0004, h / 2), bev=0); q.box(c, (w - 0.004, s, h * 0.72), (0, L - 0.002, h * 0.36), bev=0); q.box(c, (w - 0.004, L, s), (0, L / 2, s / 2 + 0.0004), bev=0)
        for e in (-1, 1): q.box(c, (s, L - 0.004, h * 0.72), (e * (w / 2 - 0.0028), L / 2, h * 0.36), bev=0)
        q.box(c, (0.034, 0.0120, 0.0030), (0, -0.0072, h * 0.70), bev=0); q.stick(f"&part_{n}", (0, -0.0017, h * 0.34), w=0.050)
        q.soft(stuff[n], (w - 0.0076, L * 0.80, h * 0.34), (0, L * 0.48, 0.0024 + h * 0.17), r=0.004, step=0.030, segs=1, deform=lambda P, a=n: P + np.stack([0 * P[:, 0], 0 * P[:, 0], (P[:, 2] > 0) * 0.0075 * noise(P, 95, a)], 1))
        q.col((w, D - 0.010, h - 0.004), (0, D / 2 - 0.006, h / 2)); q.joint(joint="slide", axis="-y", min=0, max=0.095, name="parts drawer", feel="drawer_soft", part=f"part_drawer_{n + 1}")
    k.static(name="parts cabinet")

def straps(k, wall=0.354, R=0.270, **_):
    for z in (1.020, 1.655):
        k.lathe("#galv", [(R + 0.0008, z - 0.019), (R + 0.0024, z - 0.019), (R + 0.0024, z + 0.019), (R + 0.0008, z + 0.019), (R + 0.0008, z - 0.019)], n=48)
        for s in (-1, 1):
            a, b = (s * (R + 0.0030), 0.030), (s * 0.312, wall - 0.0040); L = math.hypot(b[0] - a[0], b[1] - a[1]); k.box("#galv", (0.0018, L, 0.038), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (0, 0, -math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))), bev=0)
            k.box("#galv", (0.060, 0.0030, 0.050), (s * 0.336, wall - 0.0020, z), bev=0.0006, segs=1); k.bolt((s * 0.346, wall - 0.0034, z), 0.0065, axis="y"); k.box("#galv", (0.0034, 0.024, 0.038), (s * 0.0090, -R - 0.0135, z), bev=0.0006, segs=1)
        k.rod("zinc", (-0.026, -R - 0.016, z), (0.026, -R - 0.016, z), 0.0040, 8); k.cyl("zinc", 0.0072, 0.0060, (0.0110, -R - 0.016, z), axis="x", n=6, bev=0); k.cyl("zinc", 0.0072, 0.0060, (-0.0170, -R - 0.016, z), axis="x", n=6, bev=0)
    k.static()

def reel(k, down=0.75, **_):
    b = "#graphite"; zc = -0.205; R = 0.128; k.box(IRON, (0.150, 0.100, 0.0040), (0, 0, -0.0021), bev=0.001, segs=1)
    for s in (-1, 1):
        k.box(IRON, (0.0040, 0.044, 0.215), (s * 0.0720, 0, -0.1100), bev=0.001, segs=1); k.lathe(IRON, [(0, 0.0065), (0.0100, 0.0060), (0.0130, 0.0020), (0.0130, 0), (0, 0)], (s * 0.0742, 0, zc), (0, 90 * s, 0), n=14)
        for y in (-0.032, 0.032): k.bolt((s * 0.050, y, -0.0042), 0.0058, rot=(180, 0, 0))
    k.at(Matrix.Translation((0, 0, zc)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), k.lathe, b, [(0, -0.0640), (0.040, -0.0640), (0.046, -0.0600), (R - 0.022, -0.0600), (R - 0.006, -0.0540), (R, -0.0440), (R, 0.0440), (R - 0.006, 0.0540), (R - 0.022, 0.0600), (0.046, 0.0600), (0.040, 0.0640), (0, 0.0640)], n=36)
    k.box(b, (0.052, 0.050, 0.030), (0, -R + 0.014, zc - 0.052), (28, 0, 0), bev=0.004, segs=1); k.at(Matrix.Translation((-0.0612, 0, zc)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), k.picture, "&reel", 0.090, 0.0415, (0, 0, 0.060))
    y = -R + 0.004; z0 = zc - 0.066; z1 = z0 - down; k.rod("black", (0, y, z0), (0, y, z1), 0.0042, 8); k.sphere("black", 0.0200, (0, y, z1 + 0.110), 12); k.box("dark_grey", (0.042, 0.034, 0.078), (0, y, z1 - 0.036), bev=0.006, segs=2); k.cyl("black", 0.0100, 0.030, (0, y, z1), n=10, r2=0.0050)
    for x in (-0.0070, 0.0070): k.box("black", (0.0024, 0.0008, 0.0075), (x, y - 0.0172, z1 - 0.030), bev=0)
    k.box("black", (0.0050, 0.0008, 0.0050), (0, y - 0.0172, z1 - 0.044), bev=0); k.col((0.128, 2 * R, 2 * R), (0, 0, zc)); k.static(name="extension cord reel")

def rack(k, L=2.40, W=1.10, **_):
    """Steel, black: four legs from plates on the ceiling joists, frame of angle iron, deck of wire."""
    z = -DECK; t = 0.032; m = IRON
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (L / 2 - 0.30), sy * (W / 2 - 0.0135); k.box(m, (0.150, 0.050, 0.0040), (x, y - sy * 0.012, -0.0021), bev=0.001, segs=1); k.box(m, (0.027, 0.027, DECK + t - 0.006), (x, y, -(DECK + t) / 2 - 0.001), bev=0.0016, segs=1); [k.bolt((x + q, y - sy * 0.012, -0.0042), 0.0070, rot=(180, 0, 0)) for q in (-0.055, 0.055)]
    for sy in (-1, 1): k.box(m, (L, 0.0030, t), (0, sy * (W / 2 + 0.0018), z - t / 2), bev=0.0005, segs=1); k.box(m, (L, 0.028, 0.0028), (0, sy * (W / 2 - 0.0140), z - t + 0.0014), bev=0)
    for sx in (-1, 1): k.box(m, (0.0030, W, t), (sx * (L / 2 - 0.0018), 0, z - t / 2), bev=0.0005, segs=1)
    for x in (-L / 2 + 0.30, 0, L / 2 - 0.30): k.box(m, (0.025, W - 0.004, 0.022), (x, 0, z - 0.0210), bev=0)
    for i in range(9): y = -W / 2 + 0.05 + (W - 0.10) * i / 8; k.rod(m, (-L / 2 + 0.003, y, z - 0.0072), (L / 2 - 0.003, y, z - 0.0072), 0.0024, 4)
    for i in range(23): x = -L / 2 + 0.05 + (L - 0.10) * i / 22; k.rod(m, (x, -W / 2 + 0.003, z - 0.0026), (x, W / 2 - 0.003, z - 0.0026), 0.0024, 4)
    k.col((L, W, t), (0, 0, z - t / 2)); k.static(name="ceiling rack")

def ladder(k, L=2.40, **_):
    a = "#alu"; U = lambda y0, y1, z0, s: [(y0, z0), (y1, z0), (y1, z0 + s * 0.0250), (y1 + 0.0050, z0 + s * 0.0250), (y1 + 0.0050, z0 + s * 0.0040), (y0 - 0.0050, z0 + s * 0.0040), (y0 - 0.0050, z0 + s * 0.0250), (y0, z0 + s * 0.0250)]
    for y0, y1, z0, z1, dx in ((-0.0080, -0.0680, 0.0, 0.410, 0.0), (-0.0710, -0.1280, 0.026, 0.384, 0.070)):
        for z, s in ((z0, 1), (z1, -1)): P = U(y0, y1, z, s); k.extrude(a, P if s > 0 else P[::-1], L - 0.06, (-L / 2 + 0.03 + dx, 0, 0), plane="yz", bev=0)
        for i in range(8): x = -L / 2 + 0.16 + dx + i * 0.292; k.rod(a, (x, (y0 + y1) / 2, z0 + 0.002), (x, (y0 + y1) / 2, z1 - 0.002), 0.0150, 10)
    for z in (0.012, 0.398): k.box("black", (0.045, 0.072, 0.034), (-L / 2 + 0.012, -0.0380, z + (0.006 if z < 0.2 else -0.006)), bev=0.004, segs=1); k.box("red", (0.028, 0.0592, 0.029), (L / 2 + 0.0500, -0.0995, 0.0385 if z < 0.2 else 0.3715), bev=0.003, segs=1)
    k.rod("cream", (-L / 2 + 0.10, -0.1000, 0.190), (L / 2 - 0.20, -0.1000, 0.215), 0.0045, 6); k.col((L + 0.08, 0.122, 0.410), (0.02, -0.068, 0.205)); k.static(name="extension ladder")

build = table({"panel": panel, "shelf": shelf, "drawers": drawers, "straps": straps, "reel": reel, "rack": rack, "ladder": ladder})
