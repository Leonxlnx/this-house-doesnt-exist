"""The garden of a well kept house (cook/lanes/E/STYLE.md): patio table under a canvas umbrella with six equal straight chairs, the grill shut, the cooler, two parallel loungers, the fire pit with three equal chairs and dry wood, swings, the hoop at the driveway. The lawn is free.
What lay about here until 26 Dec 2026 (pool, bean bag toss, croquet, towels, melon, tools): cook/snapshots/dress_up/ext_yard_parts/yard.py. World metres, heights from blender/assets/small/out_place.py. Topic yard, status: cook/lanes/C/yard.md. Neighbours in this folder: site, green, homes, small_out: their places are kept free.
DISCS = [x, y, radius] where no blade of grass may stand (bare soil, things that lie in the grass), for lawn_field in site.py, like DISCS of small_out.py.
The way from the patio door to the lawn (x 7.8 to 9.2) stays free."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACKS = [os.path.normpath(os.path.join(HERE, "..", "..", "assets", p)) for p in ("small", "outside", "kitchenware")]
for _p in PACKS:
    if _p not in sys.path: sys.path.append(_p)
import out_place as O

TABLE, GRILL = (10.90, 14.30, 1.8), (6.95, 15.95, -3.0); PIT = (4.50, 18.70); SWINGS = (14.20, 21.60, 2.5); HOOP = (23.05, -3.60, -90); COOLER = (9.95, 12.28, 180.0); STUMP = (6.08, 19.36)
T, PZ = 0.7276, -0.15                 # top of the table (REST in yard_table.py) over the slabs, slabs, lawn behind the house
def local(base, x, y): dx, dy = O.turn(base[2], x, y); return base[0] + dx, base[1] + dy

LOGS = ((6.42, 18.86, 84, 0), (6.57, 18.83, 86, 1), (6.73, 18.86, 83, 2))
_sw = [local(SWINGS, x, 0.0) for x in (-0.700, 0.080)]
DISCS = [[*PIT, 0.50], [*HOOP[:2], 0.50], *[[x, y + s * 0.22, 0.34] for x, y in _sw for s in (-1, 1)], *[[*local(SWINGS, x, y), 0.05] for x in (-1.285, 1.285) for y in (-0.88, 0.88)], *[[x, y, 0.12] for x, y, *_ in LOGS], [*STUMP, 0.19]]
DISCS = [[round(float(v), 3) for v in d] for d in DISCS]

# x, y in the frame of the table, turn: six equal chairs, pushed in by the same amount, each with its pad
CHAIRS = {"n1": (-0.46, 0.84, 0.0), "n2": (0.46, 0.84, 0.0), "s1": (-0.46, -0.84, 180.0), "s2": (0.46, -0.84, 180.0), "w": (-1.27, 0.0, 90.0), "e": (1.27, 0.0, -90.0)}

def dining(p):
    P, base = p.put, TABLE; tx, ty, tr = base; Z = PZ + T + 0.0033; P("outside/yard_table", "patio", tx, ty, tr, "table", 0, 0.0030, kind="dining"); P("fine/u_umbrella", "patio", tx, ty, 158, "umbrella", 0)
    for i, (n, (x, y, r)) in enumerate(CHAIRS.items()):
        w = (*local(base, x, y), tr + r); P("outside/yard_chair", "patio", *w, f"chair_{n}", 0, 0.0027, kind="sling"); p.at("outside/yard_soft", *local(w, 0.0, -0.053), PZ + 0.4152 - 0.0875 * -0.008, (-5.0, 0, w[2]), f"pad_{n}", 0, kind="pad", look="oat")
    def on(asset, x, y, r, id, seed=0, dz=0.0, **k): return p.at(asset, *local(base, x, y), Z + dz, tr + r, id, seed, **k)
    on("kitchenware/pitcher", 0.405, 0.015, 205, "pitcher", 0, kind="glass", content="tea", level=0.55); on("kitchenware/glass", 0.560, 0.115, 40, "glass0", 1, kind="highball", content="tea", level=0.62)          # iced tea, one glass poured

def cooler(p):
    b = COOLER; p.put("outside/yard_cooler", "patio", *b, "cooler", 0, kind="cooler", open=0); z = PZ + 0.1905
    for i, (k, x, y) in enumerate((("lemonade", -0.190, 0.050), ("rootbeer", -0.112, -0.062))): p.at("food/pack_soda", *local(b, x, y), z, 40 + 133 * i, f"can{i}", i, kind=k)
    for i, (k, x, y, a) in enumerate((("rootbeer", 0.020, 0.075, -4), ("lemonade", 0.096, -0.068, 70), ("lemonade", 0.186, 0.100, 10))): p.at("food/pack_soda", *local(b, x, y), z + 0.0337, (90, 0, b[2] + a), f"can{i + 2}", i + 2, kind=k)          # on their side in the ice

def grill(p):
    """Shut and clean, both doors closed; the grates lie in it."""
    b = GRILL; p.put("outside/yard_grill", "patio", *b, "grill", 0, kind="grill", lid=0, doors=(0, 0))
    for i, s in enumerate((-1, 1)): p.at("outside/yard_grill", *local(b, s * 0.1435, 0.0), PZ + 0.9175, b[2] + 180 * i, f"grate{i}", i, kind="grate")

def loungers(p):
    """Parallel, one angle of the back, a pillow each, the small table between them."""
    P = p.put; L = ((13.40, 14.80, 180.0), (14.72, 14.80, 180.0))          # the patio ends at x 15.1
    for i, b in enumerate(L): P("outside/yard_chair", "patio", *b, f"lounger{i}", 0, 0.0020, kind="lounger", start=38, cushion=True)
    P("outside/yard_table", "patio", 14.06, 14.42, 0, "side_table", 0, 0.0030, kind="side")

def fire(p):
    """Three equal teak chairs round the pit, the wood beside it in one row, a round of the old maple as a table."""
    P = p.put; x, y = PIT; P("outside/yard_fire", "lawn", x, y, 17, "pit", 0, kind="pit")
    for i, (n, a) in enumerate((("teak", 58), ("teal", 153), ("white", -21))): c = math.radians(a); P("outside/yard_chair", "lawn", x + 1.45 * math.cos(c), y + 1.45 * math.sin(c), a - 90, "adirondack_" + n, 0, kind="adirondack", paint="teak")          # the names stay, the paint is one
    for i, (lx, ly, r, n) in enumerate(LOGS): P("outside/yard_fire", "lawn", lx, ly, r, f"log{i}", i, kind="log", n=n)
    P("outside/yard_more", "lawn", *STUMP, 35, "stump", 0, kind="stump", r=0.172)

def play(p):
    P = p.put; P("outside/yard_swings", "turf", *SWINGS, "swings", 0, flat=True); P("outside/yard_hoop", "lawn", *HOOP, "hoop", 0)

def place(ctx):
    p = O.Out(ctx, "yd")
    for part in (dining, cooler, grill, loungers, fire, play): part(p)
