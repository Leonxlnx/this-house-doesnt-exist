"""Plants of the lot: garden trees, hedge, beds along the house, the patio and the fence. World metres.
Views that count: dining patio door and living windows look to +Y, the kitchen sink window to -X, study and front door to -Y (street trees: ext_street_parts/green.py).
The middle of the lawn (x 9 to 18, y 17.5 to 24) stays free for toys. Nothing hides the house from S01, S02 and S04."""
import math

def ground(x, y):
    """Height of the lawn. Topic site should model the same: house front -0.45 falling to the sidewalk -0.75, west side -0.45 rising to the back lawn -0.30."""
    if y < 0: return -0.45 - 0.30 * min(1, max(0, (-y - 3.0) / 8.0))
    if y < 13 and (x < 0 or x > 16): t = min(1, max(0, (y - 5) / 8)); return -0.45 + 0.15 * t * t * (3 - 2 * t)
    return -0.30

NEAR = True          # real stalks and flowers wherever one can stand beside them; False = card plants
# Few models, many sizes: every plant is one of these heights, scaled by 0.8 to 1.25. That saves memory, and leaves keep their true size.
PROTO = {"hydrangea": (0.70, 1.0), "boxwood": (0.50, 0.68, 0.90), "fountain": (0.80,), "maiden": (1.50,), "lavender": (0.48,), "salvia": (0.48,), "daisy": (0.48,), "fescue": (0.28,)}
# Plants whose leaves went through walls, porch, paving or the fence (measured by cook/tools/clash.mjs, 26 Dec): [dx, dy, turn, size]
OUT = {"pw0": (0, 0.05, 0, 1), "pw3": (0, 0.085, 0, 1), "pw4": (0.02, 0.30, 30, 1), "pw5": (-0.12, 0, 0, 1), "pe0": (0.02, 0.03, -15, 1), "pe1": (0.13, 0, 0, 1), "yew": (0, -0.02, 0, 1), "dogwood": (0.16, 0, 0, 1),
       "porch0": (0, -0.15, 180, 1), "porch1": (0, -0.06, -30, 1), "porch2": (0, -0.03, 0, 1), "porch4": (0, -0.33, 90, 1), "porch5": (0, -0.20, -75, 1), "porch6": (0, -0.11, 105, 1), "porch8": (0, -0.16, 0, 1),
       "study0": (0, -0.02, 0, 1), "study2": (0, -0.14, 180, 1), "study3": (-0.25, -0.27, 105, 0.89), "study19": (-0.08, 0, 0, 1),
       "fb3": (0, -0.49, 90, 0.80), "fb4": (0, -0.45, 60, 0.88), "fb5": (0, -0.45, -45, 0.84), "fb9": (0, -0.23, 150, 1), "fb10": (0, -0.145, -90, 1), "fb11": (0, -0.21, -30, 1), "fb12": (0, -0.26, 0, 1), "fb13": (0, -0.155, -105, 1), "fb14": (0, -0.31, 120, 1),
       "fb15": (0, -0.02, 0, 1), "fb16": (0, -0.42, 0, 0.90), "fb17": (0, -0.49, -135, 0.76), "fb18": (0, -0.44, -150, 0.92), "fb22": (0, -0.33, 105, 1), "fb23": (0, -0.05, -30, 1)}
def put(ctx, asset, x, y, id, rot=None, dz=0.0, seed=0, **p):
    r = rot if rot is not None else (hash_(id) % 360); k = p.get("kind"); s = {}; mx, my, mr, ms = OUT.get(id, (0, 0, 0, 1)); x, y, r = x + mx, y + my, r + mr
    if p.get("size"): p["size"] = round(p["size"] * ms, 3)
    if not NEAR: p.pop("near", None)
    if asset == "shrub" and k in PROTO and p.get("size"): h = min(PROTO[k], key=lambda q: abs(math.log(p["size"] / q))); s = {"scale": round(p["size"] / h, 3)}; p["size"] = h
    ctx.place("green/" + asset, at=(round(x, 4), round(y, 4), ground(x, y) + dz), rot=r, id="g_" + id, params=p, seed=seed, **s)
def hash_(s): return sum((i + 7) * ord(c) * 31 for i, c in enumerate(s))
def bed(ctx, id, pts, wall=(), seed=0, dz=0.0, **p):
    cx = sum(a for a, _ in pts) / len(pts); cy = sum(b for _, b in pts) / len(pts); h = 0.05; sl = [(ground(cx + h, cy) - ground(cx - h, cy)) / (2 * h), (ground(cx, cy + h) - ground(cx, cy - h)) / (2 * h)]
    ctx.place("green/bed", at=(round(cx, 4), round(cy, 4), ground(cx, cy) + dz), rot=0, id="g_bed_" + id, params={"outline": [[round(a - cx, 4), round(b - cy, 4)] for a, b in pts], "wall": list(wall), "slope": [round(x, 5) for x in sl], **p}, seed=seed)
def group(ctx, n, L, dz):
    """L: (x, y, kind, height, more parameters). Every plant gets its own turn and one of three seeds."""
    for i, (x, y, k, h, p) in enumerate(L): put(ctx, "shrub", x, y, f"{n}{i}", None, dz, i % 3 if k != "hydrangea" else i % 2, kind=k, size=h, **p)
PATIO = -0.15        # top of the patio slab
M = 0.045           # plants in a bed stand on the mulch
W, B, O, N = {"color": "white"}, {"color": "blue"}, {}, {"near": True}
FAR = lambda p: {**p, "lod": 1}

def trees(ctx):
    """Daylight first: the great room looks north through x 10.7 to 15.1. Seen from the sofa (11.75, 7.60, eye 1.20) half of the upper sash has to stay sky, so nothing stands closer than 7 m to these windows,
    the lowest branches of the big trees are above 3.5 m, and behind the fence the part x 5 to 27 holds pines with bare trunks and low growth, no wall of leaves.
    Leaves have the same size in metres everywhere: lod 0 up to about 20 m from the patio and the windows, lod 1 beyond. lod 2 is only for trees more than 50 m away, there are none in this garden."""
    put(ctx, "tree", 26.6, 22.0, "oak", 0, species="oak", lod=0, seed=3, clear=3.6, open_=0.35); put(ctx, "tree", 5.4, 23.0, "maple", 0, M * 0.6, species="maple", lod=0, seed=1, clear=3.6, open_=0.25); put(ctx, "tree", 20.6, 17.8, "crepe_e", 0, M, species="crepe", lod=0, seed=2, open_=0.4)
    bed(ctx, "crepe", [(20.6 + (0.88 + 0.10 * math.sin(k * 2.1)) * math.cos(k * 0.6283), 17.8 + (0.88 + 0.10 * math.cos(k * 1.7)) * math.sin(k * 0.6283)) for k in range(10)], seed=7, chips=90, border=True)
    put(ctx, "tree", -4.05, 10.75, "dogwood", 0, M, species="dogwood", lod=0, seed=4); put(ctx, "tree", -3.2, 21.0, "maple_w", 0, species="maple", lod=0, seed=5, height=9.5)
    F = [(-18, 31, "maple", 1.08), (-13, 28.8, "oak", 1.0), (-8.6, 31.5, "pine", 1.07), (-5.2, 28.6, "maple", 1.04), (-1.4, 31.2, "oak", 1.08), (2.2, 28.6, "maple", 0.94), (5.6, 31.6, "pine", 1.10), (9.0, 33.5, "pine", 1.03), (10.4, 34.6, "maple", 0.68),
         (15.6, 32.4, "pine", 1.12), (20.4, 33.4, "pine", 1.0), (25.2, 32.6, "pine", 1.06), (33.4, 29.6, "maple", 1.06), (29.8, 31.4, "pine", 1.03), (37.2, 28.6, "oak", 1.04), (42.4, 30, "maple", 1.10)]
    for i, (x, y, k, h) in enumerate(F): ctx.place("green/tree", at=(x, y, -0.35), rot=(i * 137) % 360, scale=h, id=f"g_back_{i}", params={"species": k, "lod": 1}, seed=1 + i % 2)
    for i in range(13):          # low growth just behind the fence: clipped by nobody, laurel and young dogwoods in turn
        x = -13 + i * 4.3 + (i * 7 % 5) * 0.35; low = 5 < x < 27; y = 27.7 + (i * 5 % 4) * 0.45
        if i % 3: ctx.place("green/hedge", at=(round(x, 3), y, -0.35), rot=(i * 23) % 17 - 8, scale=round(1.0 + 0.07 * (i % 3) + (0 if low else 0.25), 3), id=f"g_under_{i}", params={"length": 3.0, "height": 2.35, "depth": 1.5, "lod": 1}, seed=i % 2)
        else: ctx.place("green/tree", at=(round(x, 3), y + 0.4, -0.35), rot=(i * 97) % 360, scale=round((0.66 + 0.05 * (i % 3)) if low else (0.98 + 0.06 * (i % 3)), 3), id=f"g_under_{i}", params={"species": "dogwood", "lod": 1}, seed=1 + i // 3 % 2)

def side(ctx):                # west side yard, seen from the kitchen sink
    for i in range(6): ctx.place("green/hedge", at=(-5.27 if i else -5.23, 1.4 + i * 2.35 if i else 2.02, ground(-5.27, 1.4 + i * 2.35)), rot=90, id=f"g_hedge_w{i}", params={"length": 1.70 if i == 0 else 2.42, "height": 1.75 + 0.03 * (i % 3), "depth": 0.85, "lod": 0 if i > 1 else 1, "ends": [int(i == 0), int(i == 5)]}, seed=i % 3)
    bed(ctx, "side", [(-4.95, 6.2), (-3.6, 5.9), (-2.6, 7.2), (-2.3, 9.4), (-2.7, 11.6), (-4.0, 12.6), (-4.95, 12.4)], seed=1, wall=(6,), chips=90)
    group(ctx, "hyd_side", [(-4.25, 7.2, "hydrangea", 1.0, B), (-3.35, 7.95, "hydrangea", 0.84, B), (-4.4, 8.5, "hydrangea", 1.08, W), (-4.35, 9.65, "hydrangea", 0.92, B)], M)
    group(ctx, "box_side", [(-3.35, 6.6, "boxwood", 0.55, O), (-2.95, 8.95, "boxwood", 0.60, O), (-3.08, 9.55, "boxwood", 0.47, O), (-2.95, 11.0, "boxwood", 0.52, {"poor": 0.35}), (-3.5, 11.95, "boxwood", 0.62, O), (-2.72, 8.35, "fescue", 0.27, O), (-2.62, 9.9, "fescue", 0.30, O), (-2.72, 10.25, "fescue", 0.24, O)], M)

def front(ctx):
    """Three layers, planted in groups some years ago: 0.9 to 1.2 m at the wall, 0.5 to 0.7 m before them, 0.25 to 0.36 m at the lawn. Plants of a group touch, groups leave gaps of different width."""
    bed(ctx, "study", [(-0.78, -0.12), (-0.80, -1.25), (-0.25, -1.86), (0.75, -2.14), (1.9, -2.00), (3.05, -2.20), (4.10, -2.05), (4.64, -1.45), (4.64, -0.12)], seed=2, wall=(8, 7), chips=190, border=True)
    put(ctx, "shrub", -0.16, -0.64, "yew", 40, M, 1, kind="column", size=2.1)          # upright yew at the corner of the house
    group(ctx, "study", [(0.98, -0.66, "boxwood", 0.94, O), (1.78, -0.60, "boxwood", 0.80, O), (2.86, -0.74, "hydrangea", 0.98, W), (3.92, -0.72, "hydrangea", 1.12, W),
                         (0.42, -1.28, "boxwood", 0.56, O), (0.90, -1.40, "boxwood", 0.49, O), (1.42, -1.27, "boxwood", 0.60, O), (2.12, -1.32, "boxwood", 0.51, {"poor": 0.55}), (3.42, -1.44, "hydrangea", 0.66, W),
                         (-0.42, -1.36, "lavender", 0.36, N), (-0.10, -1.60, "lavender", 0.33, N), (0.26, -1.76, "lavender", 0.38, N), (0.60, -1.88, "lavender", 0.30, N), (0.98, -1.86, "lavender", 0.35, {"poor": 0.8, "near": True}),
                         (2.44, -1.84, "fescue", 0.28, O), (2.72, -1.96, "fescue", 0.32, O), (3.04, -1.98, "fescue", 0.25, O), (3.94, -1.76, "salvia", 0.36, N), (4.24, -1.60, "salvia", 0.40, N), (4.36, -1.24, "salvia", 0.34, N)], M)
    bed(ctx, "porch", [(7.0, -2.52), (6.93, -3.85), (7.8, -4.48), (9.5, -4.28), (11.2, -4.66), (12.9, -4.74), (14.5, -4.36), (15.85, -4.42), (16.50, -3.75), (16.52, -2.52)], seed=3, wall=(9,), chips=170, border=True)
    group(ctx, "porch", [(7.78, -3.14, "hydrangea", 1.10, W), (8.94, -3.06, "hydrangea", 0.90, W), (9.92, -3.00, "boxwood", 0.95, O), (10.62, -3.08, "boxwood", 0.78, O), (12.00, -3.02, "maiden", 1.28, O), (13.12, -3.18, "hydrangea", 1.24, B), (14.36, -3.06, "hydrangea", 0.94, B), (15.30, -3.00, "boxwood", 0.86, O), (15.98, -3.12, "fountain", 0.88, O),
                         (8.36, -3.90, "boxwood", 0.58, O), (8.86, -3.80, "boxwood", 0.50, O), (9.62, -3.74, "hydrangea", 0.62, W), (11.16, -3.90, "salvia", 0.56, N), (11.50, -4.04, "salvia", 0.62, N), (11.86, -3.92, "salvia", 0.52, N), (14.06, -3.86, "daisy", 0.58, N), (14.46, -3.96, "daisy", 0.52, N), (14.82, -3.82, "daisy", 0.62, N), (15.66, -3.76, "boxwood", 0.52, O),
                         (7.26, -3.82, "lavender", 0.37, N), (7.62, -4.14, "lavender", 0.33, N), (7.98, -4.24, "lavender", 0.40, N), (8.34, -4.20, "lavender", 0.30, N), (8.98, -4.10, "lavender", 0.35, N), (10.06, -4.12, "fescue", 0.30, O), (10.40, -4.26, "fescue", 0.26, O), (10.74, -4.30, "fescue", 0.33, O), (12.54, -4.40, "salvia", 0.36, N), (12.88, -4.46, "salvia", 0.33, N), (13.26, -4.34, "salvia", 0.40, N), (15.26, -4.16, "lavender", 0.34, {"poor": 0.8, "near": True}), (15.60, -4.18, "lavender", 0.38, N)], M)

def mailbox(ctx):
    """A small bed round our mailbox in the planting strip (post at 7.55, -14.01 to -14.22): setts, mulch, two lavenders, three tufts of blue fescue and a low box ball. 0.55 m clear of the curb, so that one can still get out of a car."""
    x, y = 7.55, -13.86; bed(ctx, "mail", [(x + 0.82 * math.cos(a) * (1 + 0.05 * math.sin(3 * a)), y + 0.52 * math.sin(a)) for a in (k * math.pi / 8 for k in range(16))], seed=9, dz=0.008, chips=150, border=True)
    group(ctx, "mail", [(x - 0.42, y + 0.10, "lavender", 0.36, N), (x + 0.44, y + 0.12, "lavender", 0.38, N), (x + 0.02, y + 0.24, "boxwood", 0.44, O), (x - 0.30, y - 0.20, "fescue", 0.25, O), (x + 0.30, y - 0.18, "fescue", 0.27, O), (x + 0.58, y - 0.04, "fescue", 0.23, O)], M + 0.008)

def back(ctx):
    bed(ctx, "patio_e", [(15.12, 11.95), (17.0, 11.95), (17.2, 13.6), (17.0, 15.6), (16.4, 16.9), (15.12, 17.04)], seed=4, wall=(5, 0), chips=150, border=True)
    group(ctx, "pe", [(16.3, 12.60, "hydrangea", 1.04, B), (15.62, 13.45, "hydrangea", 0.84, B), (16.62, 13.90, "maiden", 1.45, O), (15.55, 15.75, "salvia", 0.55, N), (16.45, 15.95, "fountain", 0.80, O), (15.50, 16.42, "lavender", 0.48, N), (16.72, 14.85, "boxwood", 0.57, O), (16.02, 14.75, "boxwood", 0.46, O), (15.46, 14.40, "lavender", 0.44, N), (15.92, 16.30, "lavender", 0.40, N), (15.46, 14.86, "salvia", 0.42, N), (15.95, 15.35, "salvia", 0.48, N)], M)
    bed(ctx, "patio_w", [(-0.35, 11.95), (4.88, 11.95), (4.88, 14.2), (4.2, 15.2), (2.6, 14.4), (0.9, 13.7), (-0.35, 13.5)], seed=5, wall=(0, 1), chips=130, border=True)
    group(ctx, "pw", [(0.45, 12.65, "hydrangea", 0.96, W), (1.55, 12.55, "boxwood", 0.70, O), (2.16, 12.62, "boxwood", 0.58, O), (3.05, 12.70, "hydrangea", 1.04, W), (4.15, 12.75, "maiden", 1.5, O), (4.32, 13.95, "fountain", 0.80, O), (3.30, 13.62, "salvia", 0.55, N), (2.92, 13.84, "salvia", 0.48, N), (2.14, 13.42, "lavender", 0.48, N), (1.74, 13.36, "lavender", 0.42, N), (1.26, 13.22, "lavender", 0.46, N), (0.20, 13.14, "daisy", 0.54, N), (-0.04, 12.80, "daisy", 0.46, N), (4.02, 14.62, "fescue", 0.30, O), (3.66, 14.50, "fescue", 0.26, O)], M)
    # long border in front of the fence: 0.9 to 2.1 m deep, the mulch runs under the boards, at the maple it swings out into the lawn
    top = [(-5.96, 26.02), (-5.96, 24.60), (-4.2, 23.92), (-1.7, 24.30), (0.7, 24.86), (2.7, 24.10), (4.25, 23.30), (4.45, 22.30), (5.45, 21.98), (6.40, 22.40), (6.70, 23.50), (8.3, 24.30), (10.3, 25.08), (12.3, 24.16), (14.8, 23.92), (17.3, 24.62), (19.6, 25.10), (22.0, 24.42), (25.0, 23.94), (27.2, 24.40), (28.97, 24.10), (28.97, 26.02)]
    bed(ctx, "fence", top, seed=6, wall=(21, 20, 0), chips=28)
    for i, (x, a, h) in enumerate([(-4.60, 2, 1.0), (-2.75, -3, 0.95), (7.15, 3, 0.97), (9.05, -2, 1.04), (21.55, -3, 1.02), (23.55, 2, 0.95), (27.54, 1, 1.03)]): ctx.place("green/hedge", at=(x, 25.145, -0.26), rot=a, scale=h, id=f"g_f{i}", params={"length": 2.2, "height": 1.48, "depth": 0.95, "lod": 1}, seed=i % 3)
    group(ctx, "fb", [(x, y, k, h, FAR(p)) for x, y, k, h, p in [(-4.62, 24.36, "hydrangea", 0.86, B), (-3.62, 24.40, "hydrangea", 0.74, B), (-2.80, 24.56, "hydrangea", 0.80, B), (-1.02, 25.38, "maiden", 1.72, O), (-0.20, 25.46, "maiden", 1.48, O), (0.66, 25.40, "maiden", 1.60, O), (-1.50, 24.76, "boxwood", 0.66, O), (-0.88, 24.84, "boxwood", 0.54, O), (1.96, 25.52, "boxwood", 0.44, O),
                      (3.06, 25.24, "hydrangea", 1.16, W), (4.36, 25.34, "hydrangea", 0.98, W), (5.42, 25.40, "fountain", 0.84, O), (10.72, 25.52, "fountain", 0.76, O), (12.02, 25.26, "hydrangea", 1.06, B), (13.20, 25.34, "hydrangea", 1.20, B), (14.32, 25.22, "hydrangea", 0.92, B), (15.42, 25.32, "maiden", 1.60, O), (16.28, 25.44, "maiden", 1.78, O), (17.16, 25.36, "maiden", 1.46, O), (15.34, 24.46, "boxwood", 0.64, O), (15.98, 24.42, "boxwood", 0.74, O), (16.62, 24.66, "boxwood", 0.55, O),
                      (19.22, 25.56, "fountain", 0.80, O), (25.22, 25.16, "hydrangea", 1.02, W), (26.34, 25.24, "hydrangea", 0.84, W)]], M)
    group(ctx, "fl", [(2.62, 24.52, "salvia", 0.55, O), (3.00, 24.36, "salvia", 0.62, O), (3.40, 24.40, "salvia", 0.50, O), (3.76, 24.20, "salvia", 0.58, O), (6.92, 24.44, "lavender", 0.50, O), (7.36, 24.58, "lavender", 0.44, O), (7.82, 24.52, "lavender", 0.54, O), (8.30, 24.72, "lavender", 0.48, O), (12.16, 24.52, "daisy", 0.58, O), (12.66, 24.40, "daisy", 0.50, O), (13.12, 24.48, "daisy", 0.62, O), (13.66, 24.32, "daisy", 0.56, O),
                      (21.10, 24.96, "salvia", 0.58, O), (21.54, 24.82, "salvia", 0.52, O), (21.98, 24.80, "salvia", 0.62, O), (22.90, 24.66, "lavender", 0.50, O), (23.36, 24.56, "lavender", 0.44, O), (25.62, 24.36, "daisy", 0.56, O), (26.10, 24.46, "daisy", 0.50, O)], M)

def litter(ctx):              # what falls down and stays for some days, most of it where the wind leaves it: at trunks, bed edges and the joint of the terrace
    L = lambda x, y, z, id, **p: ctx.place("green/leaf_litter", at=(x, y, z), rot=0, id="g_litter_" + id, params=p, seed=len(id))
    L(26.6, 22.0, -0.30, "oak", kind="oak", n=84, r=6.0, hole=0.56, foot=0.50, twigs=9, acorns=9); L(5.4, 23.0, -0.30 + M, "maple_foot", kind="maple", n=34, r=1.0, hole=0.42, foot=0.65, twigs=3); L(5.4, 23.0, -0.30, "maple", kind="maple", n=34, r=5.6, hole=1.35, twigs=5); L(-3.2, 21.0, -0.30, "maple_w", kind="maple", n=56, r=5.0, hole=0.40, foot=0.50, twigs=6)
    L(20.1, 17.3, -0.30, "petals", kind="petals", n=60, r=2.6, hole=0.9); L(20.6, 17.8, -0.30 + 0.055, "petals2", kind="petals", n=34, r=0.7, hole=0.3)
    L(-4.05, 10.75, ground(-4.05, 10.75) + 0.055, "bracts", kind="bracts", n=30, r=1.5, hole=0.15); L(-2.0, 10.2, ground(-2.0, 10.2), "bracts2", kind="bracts", n=14, area=[1.2, 3.0])
    L(9.0, 15.6, PATIO, "patio", kind="mixed", n=9, area=[7.0, 1.6]); L(8.6, 12.02, PATIO, "patio_wall", kind="mixed", n=9, area=[2.4, 0.16]); L(14.4, 16.40, PATIO, "patio_edge", kind="mixed", n=11, area=[1.3, 0.24]); L(12.0, 19.0, -0.30, "lawn", kind="mixed", n=16, area=[14.0, 5.0], twigs=3)
    L(13.2, 23.92, -0.30, "edge_f1", kind="mixed", n=16, area=[3.4, 0.30]); L(24.6, 23.76, -0.30, "edge_f2", kind="oak", n=20, area=[4.0, 0.34], twigs=2); L(17.3, 14.4, -0.30, "edge_pe", kind="oval", n=10, area=[0.24, 2.4])
    L(2.2, -1.1, ground(2, -1.1) + 0.05, "study", kind="oval", n=16, area=[3.6, 1.2]); L(11.5, -3.45, ground(11, -3.45) + 0.05, "porch", kind="oval", n=20, area=[8.0, 1.2])

def tufts(ctx):               # longer grass where the mower does not reach: round the trunks and at the foot of the hedge
    for i, (x, y, r, n) in enumerate([(26.6, 22.0, 0.56, 26), (-3.2, 21.0, 0.38, 20)]): ctx.place("green/grass_tuft", at=(x, y, ground(x, y)), rot=70 * i, id=f"g_tuft_ring{i}", params={"ring": [r, n], "h": 0.115}, seed=i)
    for i in range(9): y = 0.6 + 0.62 * i + (0.35 if i == 0 else 0); ctx.place("green/grass_tuft", at=(round(-4.86 + 0.05 * math.sin(i * 2.3), 3), round(y + 0.12 * math.sin(i * 1.7), 3), ground(-4.86, y)), rot=(i * 83) % 360, id=f"g_tuft{i}", params={"h": 0.09 + 0.02 * (i % 3)}, seed=i % 3)

def weeds(ctx):               # dandelions, never in a row
    for i, (x, y) in enumerate([(6.9, 18.3), (7.6, 18.9), (10.4, 21.2), (13.1, 17.9), (13.35, 18.15), (15.9, 22.3), (1.4, 17.2), (-1.1, 15.6), (22.9, 15.1), (11.8, 23.0), (3.3, -5.4), (4.1, -7.9), (12.7, -6.2), (13.6, -9.3), (0.6, -9.0)]): put(ctx, "shrub", x, y, f"weed{i}", None, 0.0, i % 4, kind="dandelion", size=0.08 + 0.02 * (i % 4))

def place(ctx):
    trees(ctx); side(ctx); front(ctx); mailbox(ctx); back(ctx); litter(ctx); tufts(ctx); weeds(ctx)
