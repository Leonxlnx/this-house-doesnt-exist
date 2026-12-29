"""For the block party on the 18th. kind:
folded (plastic folding table 6 ft, folded in half: 915 x 760, 90 mm thick, stands on its long side; tape = the name on it: H Hendersons, C ours; wear 0..1 rings and paint), roll (red table cover on a roll, 1.02 m, one end loose), cups (stack of red cups, upside down, n of them), plates (paper plates, n of them, slid a little).
folded leans with its back (+Y): d, h = lean(a) -> the wall is d behind the origin, the origin h above the floor, rot (-a, 0, yaw)."""
import math, sys
import hl
_G = f"{hl.ROOT}/blender/assets/garage"
if _G not in sys.path: sys.path.append(_G)
from garage_common import RAD, assembler, np, np_mesh          # noqa: E402
META = {"id": "lg_table", "size": [0.915, 0.092, 0.785], "room": "garage"}
L, H, D = 0.915, 0.760, 0.090

def lean(a):
    """Tilted back by a degrees: the lower back edge is the lowest point, the upper back edge touches the wall."""
    a = RAD(a); return D / 2 * math.cos(a) + H * math.sin(a), D / 2 * math.sin(a)

def folded(k, tape="C", wear=1.0, **_):
    t, m = 0.042, "aged_white"; pts = [(x, z + H / 2) for x, z in hl.rounded_rect(L, H, 0.045, 5)]; r = k.r
    for y in (-0.003, D / 2): k.extrude(m, pts, t, (0, y, 0), plane="xz", bev=0.0070, segs=3, dens=0.45)          # the two halves of the top, blow moulded
    for s in (-1, 1):                                                                                        # what one sees of the legs in the gap, hinge below, latch above
        k.rod("grey", (s * 0.36, 0.0, 0.070), (s * 0.36, 0.0, 0.700), 0.0095, 8, dens=1.6); k.cyl("zinc", 0.0085, 0.060, (s * 0.300, 0, 0.0088), axis="x", n=12, origin="center", bev=0.001); k.box("zinc", (0.040, 0.030, 0.0022), (s * 0.385, 0, H + 0.0004), bev=0.0006, segs=1)
    k.tube("black", [(-0.075, -0.016, H - 0.001), (-0.066, -0.018, H + 0.014), (0.0, -0.020, H + 0.021), (0.066, -0.018, H + 0.013), (0.075, -0.016, H - 0.001)], 0.0075, 8, smooth=4)          # carrying handle
    y = -0.0452; k.box("aged_white" if tape == "H" else "#tan", (0.190 if tape == "H" else 0.145, 0.0003, 0.047), (-0.205 if tape == "H" else 0.230, y - 0.0001, 0.655), (0, 2.5 if tape == "H" else -3.0, 0), bev=0); k.text("dark_grey", "HENDERSON" if tape == "H" else "CALLOWAY", 0.0230, (-0.205 if tape == "H" else 0.230, y - 0.0003, 0.655), (90, 0, 0), 0.0002)
    if wear > 0:
        k.stick("%ring", (0.120, y, 0.350), (0, 33, 0), k=0.52)                                                 # a coffee can stood here
        for i in range(int(18 * wear)): q = 0.0010 + 0.0040 * r.random() ** 4; k.lathe(("sage", "paint_white", "blue", "sage")[i % 4], [(0, q * 0.12), (q * 0.7, q * 0.09), (q, 0)], (r.gauss(-0.18, 0.13), y + 0.0002, r.gauss(0.25, 0.09)), axis="y", n=8, dens=0)
        for i in range(5): a = r.uniform(-25, 25); k.box("grey", (r.uniform(0.05, 0.16), 0.0002, 0.0007), (r.uniform(-0.30, 0.30), y, r.uniform(0.08, 0.68)), (0, a, 0), bev=0)          # scratches
    k.col((L, D, H), (0, 0, H / 2)); k.done(13.4, "plastic", "folding table", com=(0, 0, H / 2), friction=0.5)

def roll(k, colour="red", **_):
    w, R = 1.020, 0.036
    k.cyl(colour, R, w, (0, 0, R), axis="x", n=28, origin="center", bev=0.0010, dens=0.8)
    for s in (-1, 1): k.lathe("kraft_paper", [(0.0165, 0), (0.0195, 0), (0.0195, 0.0008), (0.0165, 0.0008), (0.0165, 0)], (s * (w / 2 + 0.0001), 0, R), (0, 0, 0 if s > 0 else 180), axis="x", n=20, dens=0); k.lathe("black", [(0.0165, 0.0002), (0, 0.0002)], (s * (w / 2 + 0.0001), 0, R), (0, 0, 0 if s > 0 else 180), axis="x", n=20, dens=0)
    X = np.linspace(-w / 2 + 0.001, w / 2 - 0.001, 15); P = [[(x, y + 0.004 * math.sin(3 * x), z) for x in X] for y, z in ((0.0, 2 * R + 0.0006), (-0.020, 2 * R - 0.0050), (-0.0345, R + 0.014), (-0.0405, R - 0.010), (-0.0560, 0.0032), (-0.0840, 0.0012 + 0.0), (-0.1180, 0.0016))]
    n = len(X); V = [p for row in P for p in row]; F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(P) - 1) for i in range(n - 1)]; UV = [(V[v][0], v // n * 0.022) for f in F for v in f]; k.sheet(np_mesh("p", V, F, UV, None, angle=80), colour, t=0.0006)          # the end lies on the floor
    k.col((w, 0.050, 2 * R), (0, 0, R)); k.col((w, 2 * R, 0.040), (0, 0, R)); k.done(0.92, "plastic", "table cover on a roll")

def cups(k, n=14, **_):
    """16 oz cups, 120 high, 95 at the rim, 61 at the foot, 12 mm of each looks out of the next; rims down."""
    p, R, rf, h = 0.012, 0.0465, 0.0305, 0.120; top = h + (n - 1) * p; k.lathe("cream", [(0, 0.004), (R - 0.004, 0.0004), (R - 0.0010, 0.0)], n=26, dens=0); f = lambda z: R - (R - rf) * z / h; P = [(R - 0.001, 0.0)]
    for i in range(n): z = i * p; P += [(R + 0.0016, z + 0.0004), (R + 0.0020, z + 0.0022), (R + 0.0004, z + 0.0040), (f(0.004) - 0.0004, z + 0.0046), (f(p) + 0.0006, z + p - 0.0002)] if i < n - 1 else [(R + 0.0016, z + 0.0004), (R + 0.0020, z + 0.0022), (R + 0.0004, z + 0.0040), (f(0.030), z + 0.030), (f(0.031) + 0.0009, z + 0.031), (f(0.060), z + 0.060), (f(0.061) + 0.0009, z + 0.061), (f(0.112), z + 0.112), (rf, z + h - 0.002), (rf - 0.002, z + h), (rf - 0.006, z + h), (rf - 0.007, z + h - 0.004), (0, z + h - 0.004)]
    k.lathe("red", P, n=26, dens=0.12); k.bend(lambda Q: Q + np.stack([0.010 * (Q[:, 2] / top) ** 2, 0 * Q[:, 0], 0 * Q[:, 0]], 1)); k.col((2 * R, 2 * R, top), (0.002, 0, top / 2), kind="cylinder"); k.done(round(0.0085 * n, 3), "plastic", "party cups", com=(0.002, 0, top * 0.42))

def plates(k, n=22, **_):
    """9 inch paper plates, 1.7 mm each in the pile, in three lots that slid."""
    z = 0.0; r = k.r; R = 0.1145
    for i, q in enumerate((n // 2, n // 3, n - n // 2 - n // 3)):
        h = 0.0017 * q; x, y = (0, 0) if i == 0 else (r.uniform(-0.007, 0.007), r.uniform(-0.007, 0.007)); k.lathe("cream" if i != 1 else "aged_white", [(0, 0.0004), (0.082, 0.0), (0.088, 0.0022), (0.108, 0.0135), (R, 0.0145)] + [(R + (0.0004 if j % 2 else -0.0005), 0.0145 + h * (j + 1) / 12) for j in range(12)] + [(0.108, 0.0140 + h), (0.088, 0.0030 + h), (0.082, 0.0006 + h), (0, 0.0006 + h)], (x, y, z), n=40, dens=0.35); z += h + 0.0002
    k.col((0.170, 0.170, z), (0, 0, z / 2), kind="cylinder"); k.col((2 * R, 2 * R, z), (0, 0, 0.0142 + z / 2), kind="cylinder"); k.done(round(0.0088 * n, 3), "paper", "paper plates")

build = assembler({"folded": folded, "roll": roll, "cups": cups, "plates": plates})
