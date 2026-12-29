"""Wall plates shared by outlet_plate, switch_plate and the outlet under the sink: crowned plate with two domed slotted screws, back at y=0, front -Y. (Not an asset.)"""
import sys, math, hl
from mathutils import Matrix, Vector
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
WHITE = "surfaces_device"; GANG = 0.0460; T = 0.0056; DARK = "k_plastic_black"

def screw(ctx, root, x, z, turn, m):
    """Domed head of 6.6 mm with a real slot, 1 mm wide and 0.8 mm deep, painted like the plate."""
    n = 10; r, y0 = 0.0033, -(T - 0.0003); s = 0.0005; H = lambda q: 0.0013 * math.sqrt(max(0.0, 1 - (q / 0.0040) ** 2)); P = []
    for side in (-1, 1):          # two halves of the dome and the slot between them
        A = [math.asin(s / r) + (math.pi - 2 * math.asin(s / r)) * i / n for i in range(n + 1)]; rings = []
        for k, dy in ((1.0, -0.0004), (1.0, 0.0), (0.86, None), (0.55, None), (0.0, None)): rings.append([(k * r * math.cos(a), -(H(k * r) if dy is None else H(r) * 0.6 + dy), side * (s + (r * math.sin(a) - s) * k)) for a in A])
        P.append(sc.skin("plate", rings, m, root, closed=False, at=(x, y0, z), rot=(0, turn, 0), flip=side < 0, angle=math.radians(40)))
        P.append(sc.skin("plate", [[(q, -H(abs(q)), side * s) for q in (-r, -r / 2, 0, r / 2, r)], [(q, 0.0006, side * s) for q in (-r, -r / 2, 0, r / 2, r)]], m, root, closed=False, at=(x, y0, z), rot=(0, turn, 0), flip=side > 0))
    P.append(hl.box("plate", (2 * r - 0.0002, 0.0004, 2 * s), (x, y0 - 0.0002, z), ctx.mat("k_plastic_grey"), root, 0, rot=(0, turn, 0))); return P

def plate(ctx, root, gangs=1, h=0.1190, slot=0.0072):
    """Plate with decorator windows (33.8 x 67.4 mm)."""
    w = 0.0750 + (gangs - 1) * GANG; m = ctx.mat(WHITE); xs = [(i - (gangs - 1) / 2) * GANG for i in range(gangs)]; R = []
    for d, y in ((0.0000, 0.0000), (0.0000, 0.0016), (0.0008, 0.0030), (0.0026, 0.0043), (0.0060, 0.0051), (0.0100, 0.0054)): R.append([(x, -y, z) for x, z in hl.rounded_rect(w - 2 * d, h - 2 * d, max(0.0036 - d * 0.2, 0.0012), 3)])
    rim = sc.skin("plate", R, m, root)
    ox, oz = w / 2 - 0.0100, h / 2 - 0.0100; holes = [[(x - 0.0169, -0.0337), (x + 0.0169, -0.0337), (x + 0.0169, 0.0337), (x - 0.0169, 0.0337)] for x in xs]
    face = hl.extrude("plate", hl.rounded_rect(2 * ox, 2 * oz, 0.0016, 3), 0.0040, (0, -0.0014, 0), m, root, 0.0, plane="xz", holes=holes); P = [rim, face]
    for i, x in enumerate(xs):
        for s in (-1, 1): P += screw(ctx, root, x, s * 0.0484, (17, -31, 8, 42)[(2 * i + (s > 0)) % 4], m)
        hl.box("well", (0.0350, 0.0005, 0.0686), (x, -0.00035, 0), ctx.mat(DARK), root, 0)          # the box behind: makes the gap around the insert a dark line on all four sides
    hl.join(P, "plate"); ctx.col(root, (w, T, h), (0, -T / 2, 0)); return xs

def body(ctx, root, x, name="body", holes=(), w=0.0330, h=0.0666, y=T + 0.0009, bev=0.0006):
    """The insert that fills one window: 0.4 mm gap all around, 0.9 mm proud, grey tamper shutters 2 mm inside its blade slots."""
    b = hl.extrude(name, hl.rounded_rect(w, h, 0.0012, 2), 0.0058, (x, -(y - 0.0058), 0), ctx.mat(WHITE), root, bev if not holes else 0.0004, 1, plane="xz", holes=holes)
    if holes: hl.box("shutters", (w - 0.004, 0.0006, h - 0.004), (x, -(y - 0.0024), 0), ctx.mat("surfaces_shutter"), root, 0)
    return b

STROKES = {"T": ((0, 2, 2, 2), (1, -0.17, 1, 1.8)), "E": ((0, 2, 2, 2), (0, 1, 1.7, 1), (0, 0, 2, 0), (0, 1.2, 0, 1.8), (0, 0.2, 0, 0.8)), "S": ((0, 2, 2, 2), (0, 1, 2, 1), (0, 0, 2, 0), (0, 1.2, 0, 1.8), (2, 0.2, 2, 0.8)),
           "R": ((0, 2, 2, 2), (0, 1, 2, 1), (0, 1.2, 0, 1.8), (2, 1.2, 2, 1.8), (0, -0.17, 0, 0.8), (1.1, 0.8, 2, -0.1))}
def letters(word, h, depth, mat, root):
    """Raised capitals of a few flat bars, middle of the word at the origin, reading from -Y. For print under 3 mm: a real font has 130 triangles per letter there, these have 45."""
    s, w, step = h * 0.16, h * 0.62, h * 0.86; P = []
    for i, c in enumerate(word):
        x0 = (i - (len(word) - 1) / 2) * step - (w - s) / 2; at = lambda u, v: (x0 + u * (w - s) / 2, (v - 1) * (h - s) / 2)
        for a, b, c2, d in STROKES[c]:
            (x1, z1), (x2, z2) = at(a, b), at(c2, d); flat = z1 == z2; L = math.hypot(x2 - x1, z2 - z1) + (s if flat else s * 0.2); P.append(hl.box("print", (L, depth, s), ((x1 + x2) / 2, 0, (z1 + z2) / 2), mat, root, 0, rot=(0, -math.degrees(math.atan2(z2 - z1, x2 - x1)), 0)))
    return hl.join(P, "print")

def slots(cz, turn=1):
    """Openings of one grounded receptacle around height cz: long neutral, short hot, round earth. turn=-1 puts the earth on top."""
    f = lambda pts: [(x * turn, cz + z * turn) for x, z in pts]; R = lambda x, z, w, h: [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]
    g = [(0.0025 * math.cos(math.radians(a)), -0.0079 + 0.0025 * math.sin(math.radians(a))) for a in range(0, 181, 30)] + [(-0.0025, -0.0098), (0.0025, -0.0098)]
    return [f(R(-0.0063, 0.0040, 0.0020, 0.0090)), f(R(0.0063, 0.0040, 0.0020, 0.0072)), f(g)]

def device(ctx, root, kind="duplex"):
    """Receptacle insert with its openings. The earth hole goes through to the dark."""
    c = 0.0205 if kind == "gfci" else 0.0178; y = T + 0.0009; well = [[(-0.0140, -0.0037), (0.0140, -0.0037), (0.0140, 0.0037), (-0.0140, 0.0037)]] if kind == "gfci" else []; b = body(ctx, root, 0, holes=[*slots(c), *slots(-c), *well])          # well: a dark hairline stays around the two buttons
    for s in (-1, 1): hl.box("earth", (0.0062, 0.0004, 0.0056), (0, -(y - 0.0029), s * c - 0.0083), ctx.mat(DARK), root, 0)
    return b, c, y

def duplex(ctx, root):
    """Complete duplex outlet without its interactive sockets, for places nobody plugs into."""
    plate(ctx, root); device(ctx, root)
