"""Primary bedroom: king bed with its head on the east wall between two nightstands, bench at the foot on a plain wool rug, dresser with a round mirror on the south wall,
reading chair in the bright north-west corner, linen drapes on both windows. All `at` are absolute world metres (F2 floor z = 3.40); assets face -Y at rot 0.
Things that stand on furniture are given in the frame of that furniture and turned into world coordinates by Spot."""
import math
import hl
F2 = 3.40; W_WALL, E_WALL, S_WALL, N_WALL = 0.10, 5.54, 6.46, 11.70
BED = (4.415, 9.45); RUG = 0.0075; N_SHELF = 0.1155                         # height of the feet on the rug (they sink 2 mm into the pile)

class Spot:
    """A piece of furniture in the room: p(x, y, z) turns its own coordinates into world metres."""
    def __init__(self, ctx, x, y, rot, z=F2): self.ctx, self.o, self.r, self.a = ctx, (x, y, z), rot, math.radians(rot)
    def p(self, x, y, z): c, s = math.cos(self.a), math.sin(self.a); return (self.o[0] + x * c - y * s, self.o[1] + x * s + y * c, self.o[2] + z)
    def put(self, asset, x, y, z, rot=0, id=None, **k):
        """rot: degrees about z, or (rx, ry, rz) for something that leans."""
        r = (rot[0], rot[1], rot[2] + self.r) if isinstance(rot, tuple) else rot + self.r; return self.ctx.place(asset, at=self.p(x, y, z), rot=r, id=id, **k)
    def body(self, asset, id, **k): return self.ctx.place(asset, at=self.o, rot=self.r, id=id, **k)

def bed(ctx):
    B = Spot(ctx, *BED, -90); B.body("bedroom/bed_king", "bed"); B.body("bedroom/bed_made", "bedding", params={"size": "king"}); P = hl.load_asset("bedroom/bed_pillow")
    for k in P.PIECES["king"]: x, y, z = map(float, P.pose("king", k)); B.put("fine/u_euro_pillow" if k.startswith("euro") else "bedroom/bed_pillow", 0.0 if k == "lumbar" else x, y, z, -4.9 if k == "lumbar" else 0, id=f"bed_{k}", params={"size": "king", "piece": k})          # the long one was simulated 4.9 degrees askew: straight and in the middle (STYLE.md). Heights of all five: f2_primary_parts/fit.json
    ctx.place("living/rug", at=(3.22, 9.45, F2), id="rug_primary", params={"kind": "dining", "size": [2.74, 3.66]})
    for s, x, r in ((1, 4.47, 1.5), (-1, 4.35, -1.0)): ctx.place("closet/shoe", at=(x, 8.07, F2 + 0.0078), rot=r, id=f"slipper_{'l' if s > 0 else 'r'}", params={"kind": "slipper", "side": s})
    Q = Spot(ctx, 2.945, 9.45, -90, F2 + RUG); Q.body("bedroom/bench_bed", "bench_bed"); Q.put("living/throw", -0.40, 0.0, 0.4668, 90, "throw_bench", params={"pose": "folded", "color": "cream"})

def nightstands(ctx):
    N = hl.load_asset("bedroom/nightstand"); S, V, H = "bedroom/small", "living/vessel", N.H + 0.0005; B = hl.load_asset("living/book").size
    for k, y in (("l", 10.87), ("r", 8.03)):
        T = Spot(ctx, 5.283, y, -90); T.body("bedroom/nightstand", f"nightstand_{k}", seed=1 if k == "l" else 2); out = -1 if k == "l" else 1          # out: the side away from the bed
        T.put("bedroom/lamp_bed", out * 0.105, 0.035, H, 15 * out, f"lamp_bed_{k}", params={"group": f"f2_primary_bed_{k}"}); z0, z1 = N.drawer_floor(0) + 0.0005, N.drawer_floor(1) + 0.0005
        if k == "l":                                     # her side: water, ring dish, a book on the shelf
            T.put(S, 0.215, 0.115, H, 20, "carafe", params={"kind": "carafe"}); T.put(S, 0.185, -0.105, H, 35, "ring_dish", params={"kind": "dish"}); T.put(S, -0.150, -0.150, H, 10, "alarm_clock_bed", params={"kind": "alarm_clock"})
            z = 0.0; ns = (9, 23, 13)
            for i, n in enumerate(ns): T.put("living/book", 0.09 + 0.010 * i, -0.020 + 0.006 * i, N_SHELF + z, 92 - 7 * i, f"book_shelf_l{i}", params={"n": n, "pose": "flat"}); z += B(n)[2] + 0.0006
            T.put(S, -0.13, 0.01, z1, 14, "hand_cream", params={"kind": "cream"}); T.put("living/book", 0.09, 0.0, z1, 84, "book_drawer_l", params={"n": 14, "pose": "flat"})
        else:                                            # his side: the book he reads with his glasses on it, tissues
            T.put("living/book", -0.150, -0.055, H, 8, "book_night_a", params={"n": 21, "pose": "flat"}); z = B(21)[2] + 0.0006; T.put("living/book", -0.146, -0.050, H + z, -5, "book_night_b", params={"n": 6, "pose": "flat"}); z += B(6)[2] + 0.0006
            T.put(S, -0.140, -0.030, H + z, -28, "glasses_bed", params={"kind": "glasses"});
            T.put("small/phone", 0.030, -0.146, H, 80, "phone_bed", params={"n": 0}); T.body("small/charger", "charger_bed", params={"kind": "cord", "points": [[0.110, -0.160, H + 0.0042], [0.165, -0.150, H + 0.0019], [0.226, -0.080, H + 0.0019], [0.236, 0.050, H + 0.0019], [0.222, 0.165, H + 0.0019], [0.216, 0.216, H + 0.0010], [0.215, 0.2235, H - 0.0200], [0.213, 0.2260, H - 0.2000], [0.205, 0.2280, H - 0.4300]]})
            T.put("living/book", -0.02, -0.015, N_SHELF, 87, "book_shelf_r0", params={"n": 24, "pose": "flat"}); T.put("living/book", -0.03, -0.010, N_SHELF + B(24)[2] + 0.0006, 95, "book_shelf_r1", params={"n": 29, "pose": "flat"}); T.put(S, 0.12, 0.0, z1, 20, "watch_drawer", params={"kind": "watch"}); T.put("living/book", -0.08, 0.0, z1, 90, "book_drawer_r", params={"n": 17, "pose": "flat"})

def dresser(ctx):
    M = hl.load_asset("bedroom/dresser"); F = hl.load_asset("closet/folded"); T = Spot(ctx, 1.02, S_WALL + 0.030 + M.D / 2, 180); T.body("bedroom/dresser", "dresser", seed=3); H = M.H + 0.0005; S, V = "bedroom/small", "living/vessel"
    ctx.place("bedroom/mirror", at=(1.02, S_WALL + 0.0005, F2 + 1.46), rot=180, id="mirror_dresser", params={"kind": "round", "w": 0.85, "h": 0.85, "metal": "bed_brass"})
    ctx.place("decor/frame_art", at=(3.680, S_WALL, F2 + 1.550), rot=180, id="art_primary_hills", params={"art": "ridge", "w": 0.42, "mat": 0.10, "kind": "walnut", "tilt": 0}, seed=15)          # misty hills between the two doors: that wall was bare over 1.9 m; the picture hangs nowhere else in the house
    T.put(V, -0.560, -0.010, H, 40, "vase_dresser", params={"kind": "moon", "stems": "olive", "count": 5, "stem_scale": 0.72, "spread": 0.70}, seed=5); T.put(S, 0.590, 0.03, H, -9, "jewel_box", params={"kind": "jewel_box"})
    T.put("living/small", 0.03, 0.02, H, 3, "tray_dresser", params={"kind": "tray"}); a = math.radians(3); c, s = math.cos(a), math.sin(a)
    for i, (x, y, r, kind, n) in enumerate(((-0.120, 0.050, 25, "perfume", 0), (-0.045, 0.065, -8, "perfume", 1), (0.075, 0.010, 12, "cream", 0))): T.put(S, 0.03 + x * c - y * s, 0.02 + x * s + y * c, H + 0.0094, r, f"tray_{kind}_{i}", params={"kind": kind, "n": n})
    T.put("living/small", 0.345, 0.085, H, 14, "photo_dresser", params={"kind": "frame", "n": 2})
    T.put("small/wallet", 0.345, -0.140, H, 24, "wallet_dresser", params={"n": 0}); T.put("small/coins", -0.345, -0.085, H, 15, "coins_dresser", params={"kind": "few", "n": 1}); T.put("small/receipt", -0.335, 0.105, H, 62, "receipt_dresser", params={"n": 2, "state": "curl"})
    # folded clothes in the drawers: (row, column, x in the drawer, kind, cloth, pieces)
    for row, col, dx, kind, mat, n in ((2, 0, -0.135, "tee", "bed_jersey_white", 3), (2, 0, 0.135, "tee", "bed_jersey_navy", 2), (2, 1, -0.135, "shirt", "bed_shirt_blue", 2), (1, 0, 0.0, "knit", "bed_knit_oat", 2), (1, 1, 0.135, "sweat", "bed_jersey_grey", 2), (0, 1, -0.135, "jeans", "bed_denim_mid", 3)):
        z = M.floor_z(row) + 0.0005
        for i in range(n): T.put("closet/folded", M.X[col] + dx + 0.003 * (i % 2), 0.004 - 0.004 * i, z, 1.6 * (i % 3 - 1), f"drawer_{row}{col}_{kind}_{'a' if dx < 0 else 'b'}{i}", params={"kind": kind, "mat": mat, "n": i}); z += F.size(kind, i)[2] + 0.0006

def reading_corner(ctx):
    C = "lounge_chair_bed"; ctx.place("living/lounge_chair", at=(0.84, 10.86, F2), rot=41, id=C, params={"cover": "teddy"}, seed=3); F = "living/furniture_small"
    T = Spot(ctx, 1.47, 11.13, 20); T.body(F, "side_table_bed", params={"kind": "side_table"}); T.put("living/vessel", -0.110, 0.085, 0.5205, 0, "vase_reading", params={"kind": "bud", "stems": "blossom", "count": 2, "stem_scale": 0.55}, seed=4); T.put("living/book", 0.045, -0.045, 0.5205, 32, "book_reading", params={"n": 13, "pose": "flat"})
    ctx.place("living/floor_lamp", at=(0.46, 11.33, F2), rot=60, id="floor_lamp_bed", params={"group": "f2_primary_read"}); ctx.place("green/house_plant", at=(0.50, 7.49, F2), rot=70, id="plant_primary", params={"kind": "rubber"}, seed=2)

DRAPE = {"height": 2.57, "stack": 0.55, "fullness": 2.0}          # rod just below the crown (its lower edge is 2.63 over the floor), twice the width in folds
def walls(ctx):
    ctx.place("bedroom/curtain_panel", at=(W_WALL, 9.10, F2), rot=90, id="curtain_primary_w", params=DRAPE); ctx.place("bedroom/curtain_panel", at=(2.80, N_WALL, F2), rot=0, id="curtain_primary_n", params=DRAPE)
    ctx.place("living/furniture_small", at=(E_WALL - 0.001, BED[1], F2 + 2.010), rot=-90, id="art_bed", params={"kind": "art", "w": 1.42, "h": 0.82, "image": "liv_art_abstract"})

def layout(ctx): bed(ctx); nightstands(ctx); dresser(ctx); reading_corner(ctx); walls(ctx)
