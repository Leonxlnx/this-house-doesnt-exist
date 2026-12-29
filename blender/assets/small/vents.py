"""Vent covers. kind: floor (register 10 x 30, long side X, lies 4 mm proud on the floor; colour bronze / nickel / white), wall (35 x 15 stamped register, origin = middle on the wall), return (60 x 40 grille). Fixed. No hole in floor or wall is needed: the dark is part of it."""
import math
import hl
from st_common import Kit, assembler
from wall_things import _screw
META = {"id": "vents", "size": [0.35, 0.02, 0.15], "room": "f1_foyer"}

def _frame(k, cell, W, H, w, h, t, r=0.004):
    """Pressed frame in the XZ plane, front -Y."""
    A = [[(x, -y, z) for x, z in hl.rounded_rect(a, b, q, 3)] for a, b, y, q in ((W, H, 0.0, r), (W - 0.001, H - 0.001, t * 0.55, r), (W - 0.010, H - 0.010, t, r), (w + 0.004, h + 0.004, t, 0.003), (w, h, t * 0.6, 0.002), (w, h, 0.0004, 0.002))]; k.loft(cell, A, caps=False, angle=35); k.box("rubber", (w + 0.002, 0.0004, h + 0.002), (0, -0.0004, 0), bev=0)

def floor(k, colour="bronze", **_):
    W, H, w, h, t = 0.352, 0.140, 0.300, 0.098, 0.0042; c = {"bronze": "steel_dark", "nickel": "steel_brushed"}.get(colour, "white_enamel"); from mathutils import Matrix; _frame(k, c, W, H, w, h, t)
    for j in range(3): z = (j - 1) * h / 3; [k.box(c, (0.0036, 0.0010, h / 3 - 0.004), (-w / 2 + 0.0098 * (i + 0.5) + 0.002, -t * 0.78, z), (0, 0, 24), bev=0) for i in range(30)]
    for z in (-h / 6, h / 6): k.box(c, (w, 0.0016, 0.0044), (0, -t * 0.80, z), bev=0.0004, segs=1)
    k.box(c, (0.010, 0.005, 0.022), (w / 2 - 0.040, -t * 0.9, 0.0), bev=0.0012, segs=1); k.turn(Matrix.Rotation(math.radians(-90), 4, "X")); k.col((W, H, t), (0, 0, t / 2)); k.fixed("floor register")

def wall(k, **_):
    W, H, w, h, t = 0.352, 0.152, 0.298, 0.098, 0.0065; c = "white_enamel"; _frame(k, c, W, H, w, h, t); n = 6
    for i in range(n): z = -h / 2 + h * (i + 0.5) / n; k.sweep(c, [(-w / 2, 0, 0), (w / 2, 0, 0)], [(q, 0.0004 + 0.0062 * math.sin((q / 0.0082 + 1) * 0.8)) for q in (-0.0082, -0.004, 0.0, 0.004, 0.0082)] + [(q, 0.0012 + 0.0062 * math.sin((q / 0.0082 + 1) * 0.8)) for q in (0.0082, 0.004, 0.0, -0.004, -0.0082)], up=(0, -1, 0)); k.bend(lambda P, z=z: P + [0, -0.0010, z], angle=40)
    k.box(c, (0.003, 0.0030, h), (0, -0.0072, 0), bev=0.0008, segs=1); k.box(c, (0.0050, 0.013, 0.020), (w / 2 + 0.010, -0.010, 0.010), (-14, 0, 0), bev=0.0014, segs=1); [_screw(k, s * (W / 2 - 0.013), 0, t, 0.0036, 33 + 40 * s) for s in (-1, 1)]; k.col((W, 0.010, H), (0, -0.005, 0)); k.fixed("vent cover")

def ret(k, w=0.55, h=0.35, **_):
    W, H, t = w + 0.058, h + 0.058, 0.0070; c = "white_enamel"; _frame(k, c, W, H, w, h, t); n = int(h / 0.0125)
    for i in range(n + 1): k.box(c, (w, 0.0010, 0.0125), (0, -0.0052, -h / 2 + 0.0125 * i * (h / 0.0125 / n)), (-36, 0, 0), bev=0)
    for x in (-w / 6, w / 6): k.box(c, (0.0032, 0.0012, h), (x, -0.0100, 0), bev=0)
    [_screw(k, sx * (W / 2 - 0.013), sz * (H / 2 - 0.034), t, 0.0036, 21 * sx + 50 * sz) for sx in (-1, 1) for sz in (-1, 1)]; k.col((W, 0.010, H), (0, -0.005, 0)); k.fixed("return air grille")

build = assembler({"wall": wall, "floor": floor, "return": ret})
