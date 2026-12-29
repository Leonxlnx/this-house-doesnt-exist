"""Screws, hooks, ties. kind:
screw_box (printed cardboard box, open, `fill` 0..1), screws (n loose screws, each its own thing, scattered over r metres), nail_jar (jam jar of mixed screws and plugs),
picture_hooks (card with hooks), picture_hook (one brass hook nailed to the wall, origin on the wall), cable_ties (bundle under its header card), cable_tie (one, used and cut), wall_plugs (a few plugs in a heap)."""
import math
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler
META = {"id": "fasteners", "size": [0.096, 0.072, 0.05], "room": "garage"}

def _screw(k, cell="phosphate", L=0.041, at=(0, 0, 0), rot=(0, 0, 0), n=6, coarse=8):
    """Drywall screw along +X, head at the origin."""
    p = [(0, 0), (0.0041, 0), (0.0040, 0.0008), (0.0024, 0.0030), (0.0015, 0.0052)]
    for i in range(coarse): x = 0.0085 + (L - 0.013) * i / coarse; p += [(0.0014, x), (0.0021, x + 0.0012)]
    p += [(0.0014, L - 0.0040), (0, L)]; return k.lathe(cell, p, at, rot, axis="x", n=n)

def screw_box(k, fill=0.5, **_):
    w, d, h, t = 0.095, 0.070, 0.046, 0.0008; r = k.r; k.box("@cardboard", (w, d, t), (0, 0, t / 2), bev=0)
    for s in (-1, 1):
        k.box("@cardboard", (w, t, h), (0, s * (d - t) / 2, h / 2), bev=0); k.box("@cardboard", (t, d, h), (s * (w - t) / 2, 0, h / 2), bev=0); k.picture("screws_side", w, h * 0.985, (0, s * (d / 2 + 0.00025), h / 2), (0, 0, 0 if s < 0 else 180)); k.picture("screws_side", d, h * 0.985, (s * (w / 2 + 0.00025), 0, h / 2), (0, 0, 90 * s))
    a = 112 + 14 * r.random(); M = Matrix.Translation((0, d / 2, h)) @ Matrix.Rotation(math.radians(a), 4, "X"); i0 = len(k.parts); k.picture("screws_top", w, d * 0.995, (0, -d / 2, 0.0005), (-90, 0, 0)); k.box("@cardboard", (w, d, t), (0, -d / 2, 0), bev=0); k.box("@cardboard", (w - 0.002, 0.014, t), (0, -d - 0.0060, -0.0040), (38, 0, 0), bev=0); k.turn(Matrix.Translation((0, d / 2, h)) @ Matrix.Rotation(-math.radians(a), 4, "X") @ Matrix.Identity(4), i0); del M
    z = 0.004 + 0.022 * fill; k.box("phosphate", (w - 0.004, d - 0.004, z), (0, 0, z / 2), bev=0)
    for i in range(26):
        x, y = r.uniform(-w / 2 + 0.024, w / 2 - 0.024), r.uniform(-d / 2 + 0.022, d / 2 - 0.022); g = r.uniform(-28, 28) + (180 if r.random() < 0.5 else 0) + (90 if r.random() < 0.12 else 0); c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); _screw(k, at=(x - 0.0205 * c, y - 0.0205 * s, z + r.uniform(-0.0005, 0.0060)), rot=(0, r.uniform(-9, 9), g), coarse=5, n=5)
    k.tub(w, d, h, 0.0012, z); k.done(0.12 + 0.35 * fill, "cardboard", "box of screws")

def screws(k, n=5, r=0.06, cell="phosphate", **_):
    placed = []
    for i in range(n):
        for _t in range(40):
            a, q = k.r.uniform(0, 6.283), r * math.sqrt(k.r.random()); p = (q * math.cos(a), q * math.sin(a))
            if all(math.dist(p, o) > 0.034 for o in placed): break
        placed.append(p); c = k.child(f"screw_{i}", (*p, 0), (0, 0, k.r.uniform(0, 360)), seed=0); _screw(c, cell, coarse=9, n=8); c.done(0.0021, "metal", "screw", rest="lie", heavy=True)

def nail_jar(k, **_):
    r, h, t = 0.0325, 0.088, 0.0022; k.lathe("@dt_clear", [(0, 0.0006), (r - 0.004, 0.0006), (r, 0.004), (r, h - 0.022), (r - 0.0045, h - 0.012), (r - 0.0045, h), (r - 0.0065, h), (r - 0.0068, h - 0.013), (r - t, h - 0.024), (r - t, 0.006), (r - 0.006, 0.0040), (0, 0.0040)], n=30)
    k.lathe("red_chipped", [(0, h + 0.0040), (r - 0.004, h + 0.0040), (r - 0.0022, h + 0.0028), (r - 0.0020, h - 0.0085), (r - 0.0032, h - 0.0090), (r - 0.0036, h + 0.0022), (0, h + 0.0024)], n=30); k.lathe("zinc_screw", [(0, 0.0046), (r - t - 0.001, 0.0070), (r - t - 0.001, 0.030), (r - 0.010, 0.040), (0, 0.044)], n=18, dens=2.4); q = k.r
    for i in range(28):
        a, z, f = q.uniform(0, 6.283), q.uniform(0.030, 0.050), q.uniform(0.012, 0.0235); cell = q.choice(["zinc_screw", "zinc_screw", "brass", "phosphate", "red", "grey"]); at = (f * math.cos(a), f * math.sin(a), z)
        if cell in ("red", "grey"): k.cyl(cell, 0.0030, 0.026, at, (q.uniform(0, 360), q.uniform(-60, 60), 0), n=6, origin="center", bev=0.0002)
        else: _screw(k, cell, 0.030, tuple(Vector(at) - Vector((0.012 * math.cos(a + 1.57), 0.012 * math.sin(a + 1.57), 0))), (0, q.uniform(-50, 50), math.degrees(a) + 90), 5, 4)
    k.done(0.31, "glass", "jar of screws", collider="cylinder", breakable=True)

def _hook(k, at=(0, 0, 0), rot=(0, 0, 0), s=1.0, nail=True):
    """Classic brass picture hook, back plane at y = 0, looking to -Y, nail through the top."""
    i0 = len(k.parts); w = 0.0088 * s; k.sweep("brass", [(0, -0.0060 * s, 0.0150 * s), (0, -0.0072 * s, 0.0135 * s), (0, -0.0008, 0.0060 * s), (0, -0.0006, -0.0080 * s), (0, -0.0012, -0.0125 * s), (0, -0.0058 * s, -0.0142 * s), (0, -0.0094 * s, -0.0110 * s), (0, -0.0100 * s, -0.0060 * s)], hl.rounded_rect(w, 0.0009, 0.0002, 1), up=(0, 1, 0), smooth=3)
    if nail: k.cyl("steel", 0.0006 * s, 0.022 * s, (0, 0.0060 * s, 0.0058 * s), (42, 0, 0), axis="y", n=6, bev=0)
    k.cyl("brass", 0.0021 * s, 0.0040 * s, (0, -0.0085 * s, 0.0190 * s), (42, 0, 0), axis="y", n=10, bev=0.0004); k.turn(Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X"), i0)

def picture_hook(k, **_): _hook(k, s=1.0, rot=(0, k.r.uniform(-4, 4), 0)); k.ctx.fx("hook", {"socket": "hook"}, (0, -0.0075, -0.0115), k.root); k.fixed("picture hook")

def picture_hooks(k, left=6, **_):
    w, h = 0.078, 0.125; k.picture("hook_card", w, h, (0, 0, 0.0011), (-90, 0, 0), 6, 8, lambda P: P + [[0, -0.0035 * max(0, z / h * 2 - 0.2) ** 2, 0] for x, _, z in P]); f = lambda y: 0.0035 * max(0, y / h * 2 - 0.2) ** 2
    k.bend(lambda P: P); k.box("@cardboard", (w - 0.001, h * 0.58, 0.0009), (0, -h * 0.205, 0.00045), bev=0)
    for i in range(left): x, y = (i % 3 - 1) * 0.021, 0.004 - (i // 3) * 0.032; _hook(k, (x + k.r.uniform(-0.001, 0.001), y, 0.0014 + f(y)), (-90, 0, k.r.uniform(-7, 7)), 0.92, False)
    k.box("@dt_clear", (0.066, 0.068, 0.0128), (0, -0.0125, 0.0080), bev=0.004, segs=2); k.col((w, h, 0.0125), (0, 0, 0.0063)); k.done(0.045, "paper", "picture hooks", collider="box")

def _tie(k, L, at, rot, sag, cell="black"):
    i0 = len(k.parts); k.box(cell, (0.0062, 0.0082, 0.0046), (0, 0, 0.0024), bev=0.0008, segs=1); k.sweep(cell, [(0, 0, 0.0024), (L * 0.33, sag * 0.6, 0.0022), (L * 0.66, sag, 0.0024 + 0.002 * abs(sag) * 40), (L - 0.010, sag * 0.4, 0.0020), (L, sag * 0.2, 0.0020)], hl.rounded_rect(0.0046, 0.0012, 0.0003, 1), smooth=2); k.turn(Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot), 4, "Z"), i0)

def cable_ties(k, n=22, **_):
    r = k.r; L = 0.200
    for i in range(n): a = i / n; q = math.sqrt(r.random()); t = r.uniform(0, 6.283); _tie(k, L, (-0.100 + r.uniform(-0.004, 0.004), 0.0125 * q * math.cos(t), max(0, 0.0065 + 0.0075 * q * math.sin(t))), r.uniform(-2.5, 2.5), r.uniform(-0.004, 0.004))
    k.box("ties_card" if False else "white", (0.012, 0.031, 0.020), (0.012, 0, 0.0100), bev=0.004); k.picture("ties_card", 0.070, 0.031, (-0.062, 0, 0.0208), (-90, 0, r.uniform(-3, 3)), 4, 4, lambda P: P + [[0, 45 * z * z, 0] for x, _, z in P]); k.done(0.07, "plastic", "cable ties", collider="box")

def cable_tie(k, **_):
    r = 0.021; P = [(r * math.cos(a) * (1 + 0.18 * math.cos(a)), r * math.sin(a) * 0.86, 0.0024 + 0.0024 * (a / 6.283)) for a in [2 * math.pi * i / 18 for i in range(19)]]; k.sweep("black", P, hl.rounded_rect(0.0012, 0.0046, 0.0003, 1)); k.box("black", (0.0062, 0.0082, 0.0056), (r * 1.18, 0, 0.0034), (0, 0, 8), bev=0.0008, segs=1); k.sweep("black", [(r * 1.18, 0.0, 0.0050), (r * 1.24, 0.009, 0.0048)], hl.rounded_rect(0.0012, 0.0046, 0.0003, 1)); k.done(0.0015, "plastic", "cable tie", collider="hull")

def wall_plugs(k, n=6, **_):
    placed = []
    for i in range(n):
        for _t in range(40):
            p = (k.r.uniform(-0.03, 0.03), k.r.uniform(-0.03, 0.03))
            if all(math.dist(p, o) > 0.026 for o in placed): break
        placed.append(p); c = k.child(f"plug_{i}", (*p, 0), (0, 0, k.r.uniform(0, 360)), seed=i % 2); cell = ["red", "grey"][i % 2]
        c.lathe(cell, [(0.0021, 0), (0.0044, 0), (0.0044, 0.0010), (0.0031, 0.0016)] + [(0.0031 if j % 2 else 0.0036, 0.004 + 0.0028 * j) for j in range(8)] + [(0.0026, 0.029), (0.0021, 0.029), (0.0021, 0)], axis="x", n=8); c.done(0.0008, "plastic", "wall plug", rest="lie")

build = assembler({"screw_box": screw_box, "screws": screws, "nail_jar": nail_jar, "picture_hooks": picture_hooks, "picture_hook": picture_hook, "cable_ties": cable_ties, "cable_tie": cable_tie, "wall_plugs": wall_plugs})
