"""Theo's room (8 years, orange and green), Saturday July 11 2026, afternoon. List "f2_kid" in cook/FAMILY.md: bed with the blanket cave, nightstand with the pay of the tooth fairy, desk under the window with the bridge drawing in work,
bookcase, toy shelf, toy chest, dresser; on the floor the train ring with a gap (the missing curve lies in the living room), the bricks, the clothes of the day. World metres, F2 floor z = 3.40, inside x 8.46-12.14, y 6.46-11.70.
Second reader, 25 Dec: a village in the ring, dominoes, the parcel box castle, kite, pennant and awards on the walls, a snack on the rug, collections, and what rolls into corners (assets/kids/extras_kid.py).
Things that stand on furniture are given in the frame of that furniture (Spot, front to -Y). The path from the door (x 9.2-9.9) stays free: a foot has pushed everything aside.
Things on walls and doors, on the window sill and the dust come from the other parts of the room."""
import math, random
import hl
F2 = 3.40; W_WALL, E_WALL, S_WALL, N_WALL = 8.46, 12.14, 6.46, 11.70; BASE = 0.030                      # what stands at a wall keeps clear of the baseboard and its shoe
KID, SM = "kids/", "small/"; EX = KID + "extras_kid"

class Spot:
    """A piece of furniture in the room: p(x, y, z) turns its own coordinates into world metres."""
    def __init__(self, ctx, x, y, rot=0, z=F2): self.ctx, self.o, self.r, self.a = ctx, (x, y, z), rot, math.radians(rot)
    def p(self, x, y, z): c, s = math.cos(self.a), math.sin(self.a); return (self.o[0] + x * c - y * s, self.o[1] + x * s + y * c, self.o[2] + z)
    def put(self, asset, x, y, z, rot=0, id=None, **k):
        """rot: degrees about z, or (rx, ry, rz) for something that leans."""
        r = (rot[0], rot[1], rot[2] + self.r) if isinstance(rot, tuple) else rot + self.r; return self.ctx.place(asset, at=self.p(x, y, z), rot=r, id=id, **k)
    def body(self, asset, id, **k): return self.ctx.place(asset, at=self.o, rot=self.r, id=id, **k)

def bed(ctx):
    """The wall side is 3 cm from the west wall; the headboard stands 45 mm off the window wall because the window stool reaches over it."""
    M, N = hl.load_asset(KID + "bed_twin"), hl.load_asset(KID + "bedding_made"); B = Spot(ctx, 9.000, 10.580); T = M.TOP; D = KID + "bedding_twin"
    B.body(KID + "bed_twin", "bed"); B.body(KID + "bedding_made", "duvet")          # made, STYLE.md. The blanket cave with its provisions: cook/snapshots/dress_up/f2_kid.py
    B.put(D, -0.110, 0.662, T, 0, "pillow", params={"kind": "pillow"}); B.put(SM + "toys", 0.352, 0.735, T, -14, "bear", params={"kind": "bear", "color": 0}, seed=2); B.put(KID + "plush", 0.300, 0.264, N.ZF, 16, "rex", params={"kind": "rex"})
    # three books on the headboard
    h = M.HEAD_Z + 0.0005; y = 0.975; B.put(KID + "book_kid", -0.290, y, h, 87, "book_pelican", params={"title": "pelican", "pose": "flat"}); B.put(KID + "book_kid", 0.262, y - 0.004, h, 95, "book_sticky", params={"title": "sticky", "pose": "flat"}); B.put(KID + "book_kid", 0.250, y + 0.004, h + 0.0126, 79, "book_plain5", params={"title": "plain5", "pose": "flat"})
    # niche of the headboard, in reach of the cave
    (x0, x1, z), (x2, x3, _) = M.NICHE; yn = M.HEAD_Y + 0.075; B.put(KID + "figures", x0 + 0.105, yn, z, 34, "dino_niche", params={"kind": "tricer"}); B.put(KID + "toybits", x0 + 0.265, yn + 0.018, z, 71, "top", params={"kind": "top"}); B.put(SM + "balls", x1 - 0.090, yn - 0.020, z, 0, "bouncy_niche", params={"kind": "bouncy", "color": 2}); B.put(SM + "games", x2 + 0.120, yn + 0.010, z, 22, "cards_niche", params={"kind": "cards"}); B.put(KID + "toybits", x3 - 0.110, yn + 0.006, z, -24, "feather", params={"kind": "feather"})
    # under it: the big atlas, a sock from June, a brick, the paper plane that did not make it
    U = Spot(ctx, 9.000, 10.580); U.put(KID + "book_kid", 0.180, -0.260, 0, 17, "book_atlas", params={"title": "atlas", "pose": "flat"}); U.put(SM + "inside_clothes", -0.250, 0.180, 0, 133, "sock_under_bed", params={"kind": "sock_one", "n": 4}); U.put(SM + "toys", 0.290, 0.310, 0, 201, "plane_under_bed", params={"kind": "paper_plane", "art": 2}); 
    U.put(EX, 0.398, 0.050, 0, 24, "wrapper_bed", params={"kind": "wrapper"}, seed=5); U.put(EX, -0.330, -0.800, 0, 0, "marble_bed", params={"kind": "marble", "n": 1}); U.put(EX, 0.060, 0.560, 0, 141, "bit_bed", params={"kind": "bit", "n": 1})
    for i, (x, y, a) in enumerate(((-0.392, 0.795, 20), (0.150, 0.812, 205), (-0.418, 0.700, 100))): U.put(SM + "rest_bits", x, y, 0, a, f"lint_bed_{i}", params={"kind": "lint"}, seed=1 + i)          # where no vacuum cleaner gets

def nightstand(ctx):
    M, B = hl.load_asset(KID + "storage"), hl.load_asset(KID + "book_kid"); T = Spot(ctx, 9.735, 11.478); H = M.TOP["nightstand"]; T.body(KID + "storage", "nightstand", params={"kind": "nightstand"})
    T.put(KID + "lights_kid", 0.118, 0.058, H, 25, "night_light", params={"kind": "night"}); T.put(SM + "drink_bottles", -0.142, 0.134, H, 140, "water_bottle", params={"kind": "steel", "color": 1})
    z = H + B.size("moon")[2] + 0.0005; T.put(KID + "book_kid", -0.052, -0.060, H, 12, "book_moon", params={"title": "moon", "pose": "flat"}); T.put(KID + "paper_kid", -0.058, -0.052, z, -9, "tooth_letter", params={"kind": "sheet", "cell": "tooth", "curl": 0.005, "corner": 2, "fold": ["y", 0.5, 0.0022]})
    z += 0.0014; T.put(SM + "coins", -0.030, -0.118, z, 40, "coin_a", params={"kind": "quarter"}); T.put(SM + "coins", 0.004, -0.099, z, 155, "coin_b", params={"kind": "quarter"})                                                                     # two dollar coins: the size of a quarter does for them
    T.put(KID + "toybits", 0.152, -0.108, H, 65, "stone_a", params={"kind": "stone", "n": 0}); T.put(KID + "toybits", 0.121, -0.070, H, 170, "stone_b", params={"kind": "stone", "n": 1})
    # niche and drawer
    z = M.NICHE_Z; T.put(KID + "book_kid", -0.040, 0.020, z, 88, "book_niche_a", params={"title": "plain0", "pose": "flat"}); T.put(KID + "book_kid", -0.030, 0.012, z + B.size("plain0")[2] + 0.0005, 97, "book_niche_b", params={"title": "plain12", "pose": "flat"}); T.put(KID + "toybits", 0.128, -0.070, z, 210, "yoyo", params={"kind": "yoyo"})
    d = M.drawer_floor(*M.N_DRAWER); T.put(SM + "games", -0.085, -0.050, d, 12, "cards_drawer", params={"kind": "card", "face": 3}); T.put(SM + "stationery", 0.060, -0.080, d, 24, "eraser_drawer", params={"kind": "eraser"}); T.put(SM + "balls", 0.060, 0.050, d, 0, "marbles_drawer", params={"kind": "bouncy", "color": 0}); T.put(SM + "pen", -0.060, 0.045, d, 171, "crayon_drawer", params={"kind": "crayon_pencil", "n": 3})
    T.put(SM + "inside_misc", 0.118, -0.020, d, 31, "whistle", params={"kind": "whistle"}); T.put(EX, 0.000, 0.090, d, 0, "marble_drawer", params={"kind": "marble", "n": 4}); T.put(EX, -0.005, -0.012, d, 50, "cap_drawer", params={"kind": "cap", "n": 1, "up": True}); T.put(SM + "inside_medicine", 0.010, -0.122, d, 158, "strip_drawer", params={"kind": "strip"})

def lamp_cord(ctx):
    """From the foot of the desk lamp over the back edge of the desk (y 11.640), down in the gap to the wall, in slack curves behind the back legs to the receptacle at x 11.272 between desk and bookcase. Points: x, y world, z over the floor; the last one is the end of the sleeve of the plug."""
    C, X = hl.load_asset("kitchen/appliance_cord"), hl.load_asset(KID + "lights_kid").EXIT; a = math.radians(34); lx, ly = 10.220, 11.365 + 0.275 + 0.0030 - 0.2164 * math.cos(a) - 0.0120 * math.sin(a); H = hl.load_asset(KID + "desk_kid").H
    o = (11.272, N_WALL - 0.0058, 0.40 + 0.0178 + 0.0040); lo = 0.0034; Q = [(lx - X[1] * math.sin(a), ly + X[1] * math.cos(a), H + X[2]), (10.167, 11.535, H + lo), (10.160, 11.560, H + lo), (10.172, 11.600, H + lo), (10.186, 11.630, H + lo + 0.0010), (10.190, 11.6500, H), (10.191, 11.6565, 0.530), (10.195, 11.657, 0.300), (10.205, 11.655, 0.080), (10.235, 11.650, 0.012), (10.330, 11.635, lo), (10.550, 11.600, lo), (10.800, 11.628, lo), (11.020, 11.640, lo), (11.170, 11.610, lo), (11.255, 11.645, lo), (11.272, 11.662, 0.030), (11.273, 11.664, 0.120), (11.2725, 11.672, 0.240), (11.272, 11.677, 0.345), tuple(o[i] + C.TAIL[i] for i in range(3))]
    ctx.place("kitchen/appliance_cord", at=(o[0], o[1], round(F2 + o[2], 5)), rot=0, id="cord_desk_lamp", params={"path": [[round(x - o[0], 4), round(y - o[1], 4), round(z - o[2], 4)] for x, y, z in reversed(Q)], "of": "desk_lamp", "exit": [round(v, 4) for v in X], "earth": False, "floor": round(lo - o[2], 4)})

def desk(ctx):
    M = hl.load_asset(KID + "desk_kid"); T = Spot(ctx, 10.520, 11.365); H = M.H; P = KID + "paper_kid"; T.body(KID + "desk_kid", "desk", params={"kind": "desk"}); C = Spot(ctx, 10.420, 10.830, 163); C.body(KID + "desk_kid", "desk_chair", params={"kind": "chair"}); C.put(KID + "book_kid", 0.012, 0.014, M.SEAT, 74, "book_plain13", params={"title": "plain13", "pose": "flat"})
    # lamp turned 34 degrees so that its light falls on the paper; its foot keeps clear of the frame of the window, the cord goes over the back edge of the top
    a = math.radians(34); T.put(KID + "lights_kid", -0.300, 0.275 + 0.0030 - 0.2164 * math.cos(a) - 0.0120 * math.sin(a), H, 34, "desk_lamp", params={"kind": "lamp"}); lamp_cord(ctx)
    T.put(P, -0.160, -0.128, H, 6.5, "drawing_bridge", params={"kind": "sheet", "cell": "bridge", "curl": 0.005, "corner": 0}); T.put(KID + "globe_kid", 0.392, 0.084, H, -12, "globe", params={"turn": 70.0}); T.put(SM + "pen_cup", -0.478, 0.172, H, 40, "pen_cup", params={"kind": "tin", "n": 1})
    T.put(P, -0.075, 0.172, H, 9, "birthday_card", params={"kind": "card"}); T.put(KID + "toybits", 0.090, 0.092, H, -16, "magnifier_box", params={"kind": "magbox"}); T.put(KID + "toybits", -0.462, 0.034, H, 118, "snail_shell", params={"kind": "snail"})
    # felt pens: one on the drawing, two without their caps and dry since June, one rolled to the edge
    Z = H + 0.0026; T.put(SM + "pen", -0.108, -0.148, Z, 38, "marker_a", params={"kind": "marker", "n": 2, "cap": False}); T.put(SM + "pen", 0.066, -0.052, H, 109, "marker_b", params={"kind": "marker", "n": 0, "cap": False}); T.put(SM + "pen", 0.112, -0.090, H, 86, "marker_c", params={"kind": "marker", "n": 4, "cap": False}); T.put(SM + "pen", -0.440, -0.178, H, 12, "marker_d", params={"kind": "marker", "n": 5}); T.put(SM + "pen", -0.402, -0.130, H, 163, "pencil_desk", params={"kind": "pencil", "n": 2})
    T.put(SM + "stationery", 0.202, -0.176, H, 28, "glue_open", params={"kind": "glue"}); T.put(SM + "scissors", 0.330, -0.140, H, 152, "scissors_kid", params={"n": 0, "open": 21}); T.put(SM + "stationery", -0.455, -0.062, H, 66, "sharpener", params={"kind": "sharpener"}); r = random.Random(4)
    for i, (x, y) in enumerate(((0.030, -0.200), (0.052, -0.226), (0.010, -0.236), (0.078, -0.182), (0.118, -0.214), (0.150, -0.240), (0.036, -0.152), (0.255, -0.236), (0.140, -0.150))): T.put(P, x, y, H, r.uniform(0, 360), f"snip_{i}", params={"kind": "snip"}, seed=20 + i)
    # magnet with the crown caps it is meant for, a crayon that broke, the crumbs of the eraser
    T.put(EX, 0.478, -0.098, H, -28, "magnet", params={"kind": "magnet"}); T.put(SM + "kd_bits", -0.425, -0.236, H, 6, "crayon_broken", params={"kind": "broken_crayon"}); T.put(SM + "kd_bits", -0.352, -0.048, H, 130, "eraser_crumbs", params={"kind": "crumbs", "n": 14, "r": 0.045, "cell": "kd_rub"}, seed=6)
    for i, (x, y, up, a) in enumerate(((0.462, -0.194, False, 10), (0.500, -0.166, True, 80), (0.494, -0.236, False, 47))): T.put(EX, x, y, H, a, f"cap_{i}", params={"kind": "cap", "n": i, "up": up})
    ctx.place(EX, at=(10.335, 10.862, F2), rot=64, id="bit_chair", params={"kind": "bit", "n": 0}); ctx.place(EX, at=(10.868, 11.318, F2), rot=0, id="marble_desk", params={"kind": "marble", "n": 2}); ctx.place(EX, at=(10.735, 11.095, F2), rot=20, id="cap_floor", params={"kind": "cap", "n": 3})
    ctx.place(P, at=(10.300, 10.985, F2), rot=77, id="snip_floor_a", params={"kind": "snip"}, seed=22); ctx.place(P, at=(10.640, 11.010, F2), rot=12, id="snip_floor_b", params={"kind": "snip"}, seed=25)
    x, y, z, w, d = M.DRAWER; T.put(P, x - 0.092, y + 0.215, z, 97, "stickers", params={"kind": "sheet", "cell": "stickers", "curl": 0.004, "corner": 2}); T.put(SM + "toys", x + 0.092, y + 0.195, z, 4, "crayons_drawer", params={"kind": "crayons", "n": 5}, seed=3); T.put(SM + "stationery", x + 0.010, y + 0.052, z, -3, "ruler", params={"kind": "ruler"}); T.put(SM + "stationery", x - 0.120, y + 0.075, z, 40, "eraser_desk", params={"kind": "eraser"})

def row(T, z, x, books, front=-0.122, lean=0.0, seed=0):
    """Books stand side by side from x to the right, spines to the front, never quite in line. lean > 0: this row has slipped, every book leans to the left on its neighbour. Returns the x behind the last book."""
    B = hl.load_asset(KID + "book_kid"); r = random.Random(seed); a = math.radians(lean); first = True
    for t in books:
        w, h, d = B.size(t)
        if lean and first: x += h * math.sin(a) + 0.0006; first = False                 # its upper corner touches what stands to the left of it
        T.put(KID + "book_kid", x + d / 2 * math.cos(a), front + w / 2 + r.uniform(-0.003, 0.010), z + d / 2 * math.sin(a) + 0.0002, (0, -lean, 0) if lean else r.uniform(-0.9, 0.9), f"book_{t}", params={"title": t, "pose": "stand"}); x += d / math.cos(a) + (0.0007 if lean else r.uniform(0.0022, 0.0046))
    return x

def bookcase(ctx):
    M, B = hl.load_asset(KID + "storage"), hl.load_asset(KID + "book_kid"); T = Spot(ctx, 11.700, N_WALL - BASE - 0.142); T.body(KID + "storage", "bookcase", params={"kind": "bookcase"}); S0, S1, S2, S3 = M.SHELF_Z; L = -0.382 + 0.004; S = B.size
    # 9 mm to the baseboard of the east wall: so the receptacle at x 11.272 with the plug of the desk lamp stays free
    # lower shelf: big ones upright, the rest has slipped to the side; a pile that never got sorted in
    x = row(T, S0, L, ["trains", "plain7", "machines"], seed=1); x = row(T, S0, x, ["plain3", "plain11", "plain8"], lean=14, seed=2); z = S0; T.put(KID + "book_row", x + 0.0015, -0.128, S0, 0, "books_low", params={"length": 0.240}, seed=5)          # a shelf of a child who reads: the rest of the row is one piece
    for i, (t, r) in enumerate((("plain4", 4), ("plain9", -11))): T.put(KID + "book_kid", 0.262, -0.012, z, 90 + r, f"book_{t}", params={"title": t, "pose": "flat"}); z += S(t)[2] + 0.0006
    T.put(KID + "toybits", 0.250, -0.030, z, 200, "stick", params={"kind": "stick", "L": 0.17})
    # middle shelf: school things and the old rabbit
    x = row(T, S1, L, ["plain2", "plain1", "plain10"], lean=9, seed=3); T.put(KID + "book_row", x + 0.0015, -0.128, S1, 0, "books_mid", params={"length": 0.225}, seed=3); T.put(KID + "plush", 0.045, 0.012, S1, -14, "rabbit", params={"kind": "rabbit"}); T.put(SM + "photo_frame", 0.262, 0.010, S1, -19, "photo_kid", params={"kind": "stand", "size": 0, "art": 0, "frame": 1}); T.put(KID + "figures", 0.180, -0.082, S1, 63, "dino_shelf", params={"kind": "stego", "skin": 1})
    # upper shelf: games, half of them opened
    T.put(SM + "games", -0.190, 0.003, S2, 2, "board_game", params={"kind": "board_game", "art": 1}); T.put(SM + "games", -0.196, 0.000, S2 + 0.0560, -3, "puzzle_box_b", params={"kind": "puzzle_box", "art": 0}); T.put(SM + "toys", 0.205, 0.004, S2, -8, "car_van", params={"kind": "car", "model": 2, "color": 2}); T.put(KID + "blocks", 0.318, 0.048, S2, 14, "block_spare", params={"kind": "arch", "paint": "pblue"}); T.put(SM + "games", 0.120, -0.070, S2, 33, "cards_deck", params={"kind": "dice", "n": 2})
    # on top: the trophy, the crawler, dinosaurs on patrol, one has fallen
    T.put(KID + "toybits", 0.232, 0.030, S3, -11, "trophy", params={"kind": "trophy"}); T.put(KID + "brickset", -0.020, 0.010, S3, 27, "crawler", params={"kind": "crawler"})
    for i, (k, x, y, r, side, skin) in enumerate((("sauro", -0.300, 0.034, 76, False, 2), ("trex", -0.175, -0.020, 101, False, 0), ("trex", 0.105, -0.072, 48, True, 1))): T.put(KID + "figures", x, y, S3, r, f"dino_top_{i}", params={"kind": k, "skin": skin, "side": side})

def heap(T, x, y, z, what, places, name, seed):
    """Loose things in a tub: places = (dx, dy, layer height, turn)."""
    r = random.Random(seed)
    for i, ((asset, params), (dx, dy, dz, a)) in enumerate(zip(what, places)): T.put(asset, x + dx, y + dy, z + dz, a + r.uniform(-7, 7), f"{name}_{i}", params=params, seed=seed + i)

def toy_shelf(ctx):
    M, U = hl.load_asset(KID + "storage"), hl.load_asset(KID + "tub_kid"); T = Spot(ctx, E_WALL - BASE - 0.184, 9.300, -90); T.body(KID + "storage", "toy_shelf", params={"kind": "toy_shelf"}); tub = KID + "tub_kid"; car = lambda m, c: (SM + "toys", {"kind": "car", "model": m, "color": c}); F = U.FLOOR + 0.0005
    def box(col, up, id, dy, rot, **p): x, z = M.cell(col, up); T.put(tub, x + 0.002, dy, z, rot, id, params=p); return x + 0.002, dy, z + F
    x, y, z = box(0, 0, "tub_cars", -0.012, 1.2, color="kgreen", tag="tag_cars"); G = [(-0.085, -0.080, 0, 12), (-0.030, -0.075, 0, -8), (0.028, -0.086, 0, 21), (0.088, -0.070, 0, 3), (-0.078, 0.040, 0, 160), (-0.012, 0.050, 0, 192), (0.062, 0.046, 0, 100), (-0.060, -0.020, 0.0310, 62), (0.052, -0.022, 0.0310, 118)]; heap(T, x, y, z, [car(i % 4, (i * 3 + 1) % 4) for i in range(9)], G, "tub_car", 31)
    x, y, z = box(1, 0, "tub_dinos", 0.004, -1.6, color="korange", tag="tag_dinos"); D = [("stego", -0.080, -0.060, 0, 20, True, 0), ("tricer", 0.012, -0.062, 0, 64, False, 1), ("trex", 0.090, 0.004, 0, 172, True, 0), ("tricer", -0.060, 0.062, 0, 110, False, 2), ("sauro", 0.030, 0.076, 0, 84, True, 1)]
    for i, (k, dx, dy, dz, a, side, skin) in enumerate(D): T.put(KID + "figures", x + dx, y + dy, z + dz, a, f"tub_dino_{i}", params={"kind": k, "side": side, "skin": skin})
    box(2, 0, "tub_bricks", -0.028, 2.4, color="kwhite", tag="tag_legs", fill="bricks")          # full: it was sixteen bricks on the floor of the tub
    x, z = M.cell(3, 0); T.put(SM + "balls", x - 0.020, 0.010, z, 0, "ball_shelf", params={"kind": "play", "color": 1})
    # upper row: the parking place of the excavator is empty, his sign waits
    x, z = M.cell(0, 1); T.put(KID + "paper_kid", x - 0.012, -0.118, z, -3, "parking_sign", params={"kind": "sheet", "cell": "parking", "curl": 0.002}); x, z = M.cell(1, 1); T.put(KID + "toybits", x + 0.004, -0.030, z, 178, "xylophone", params={"kind": "xylophone"}); T.put(KID + "toybits", x + 0.020, -0.142, z, 7, "mallet", params={"kind": "mallet"})
    x, z = M.cell(0, 1); L = 0.300; w = hl.load_asset(KID + "book_row").width(L, 5, 0.27); T.put(KID + "book_row", x - w / 2, -0.088, z, 0, "books_toys", params={"length": L, "h": 0.27}, seed=5)          # picture books behind the parking place: the cell was empty
    box(2, 1, "tub_stuff", 0.000, -0.8, color="kyellow", tag="tag_stuff", fill="blocks")          # was: a ball, a car, glue, dominoes ... one of each, on the floor of the tub
    x, z = M.cell(3, 1); T.put(SM + "games", x - 0.004, 0.012, z, 92, "game_shelf", params={"kind": "puzzle_box", "art": 1}); T.put(KID + "book_kid", x + 0.004, 0.006, z + 0.0536, 83, "book_plain6", params={"title": "plain6", "pose": "flat"})
    # on top: seven letter blocks high, it stands since Tuesday and nobody may walk hard past it
    H = M.TOP["toy_shelf"]; r = random.Random(12); q = [0.0, 0.0]
    for i, ch in enumerate("BOEHTSA"):
        T.put(KID + "blocks", -0.470 + q[0], 0.028 + q[1], H + 0.0455 * i, r.uniform(-9, 9) + 90 * (i % 2 == 3), f"tower_{i}", params={"kind": "cube", "first": ch}, seed=40 + i); q = [q[0] + r.uniform(-0.0042, 0.0042), q[1] + r.uniform(-0.0036, 0.0036)]
    for i, (k, p, x, y, a) in enumerate((("plank", None, -0.330, 0.070, 14), ("brick", "pred", -0.345, -0.062, 62), ("pillar", None, -0.235, -0.020, 0), ("roof", "pyellow", -0.200, 0.092, -31), ("half", None, -0.160, -0.095, 22), ("brick", None, -0.085, 0.060, 171), ("cube", None, -0.090, -0.040, 38), ("plank", "pgreen", 0.020, 0.105, -7))): T.put(KID + "blocks", x, y, H, a, f"block_{i}", params={"kind": k, **({"paint": p} if p else {})}, seed=60 + i)
    T.put(KID + "blocks", -0.310, -0.118, H, 74, "block_rolled", params={"kind": "pillar", "side": True, "paint": "pblue"}); T.put(EX, 0.205, 0.014, H, 23, "crown", params={"kind": "crown"})
    # egg carton with the best stones of the lake, an acorn and one marble; one cup is still free. Only what is under 30 mm goes into a cup
    M2 = hl.load_asset(EX); x, y, z = T.p(0.394, -0.100, H); E = Spot(ctx, x, y, -96, z); E.body(EX, "egg_carton", params={"kind": "egg"}); c = M2.EGG_AT; e = M2.EGG_Z
    for i, (a, q, up) in enumerate(((40, {"kind": "stone", "n": 1}, 0), (155, {"kind": "stone", "n": 4}, 0.003), (10, {"kind": "stone", "n": 2}, 0))): E.put(KID + "toybits", c[(0, 1, 4)[i]][0], c[(0, 1, 4)[i]][1], e + up, a, f"egg_stone_{i}", params=q, seed=9 + i)
    E.put(EX, *c[2], e, 118, "egg_acorn", params={"kind": "acorn"}); E.put(EX, *c[3], e, 0, "egg_marble", params={"kind": "marble", "n": 3})
    T.put(SM + "tape_rolls", 0.545, 0.052, H, 0, "tape_masking", params={"kind": "masking", "left": 0.4}); T.put(KID + "toybits", 0.420, 0.040, H, 24, "stick_good", params={"kind": "stick"})
    # traffic jam in front of the shelf, six cars, nobody moves; one looks for another way, one lies on its roof
    for i, (y, x, a, m, c) in enumerate(((9.010, 11.690, 3, 0, 0), (9.094, 11.687, -4, 1, 1), (9.176, 11.692, 1, 3, 2), (9.263, 11.688, 6, 2, 3), (9.352, 11.694, -2, 0, 2))): ctx.place(SM + "toys", at=(x, y, F2), rot=a, id=f"jam_{i}", params={"kind": "car", "model": m, "color": c})
    ctx.place(SM + "toys", at=(11.668, 9.462, F2), rot=48, id="jam_5", params={"kind": "car", "model": 1, "color": 3})

def chest(ctx):
    M = hl.load_asset(KID + "storage"); T = Spot(ctx, E_WALL - BASE - 0.232, 7.980, -90); T.body(KID + "storage", "toy_chest", params={"kind": "chest"}); w, d, z = M.CHEST_IN
    # inside: everything that rolls or has no place
    T.put(SM + "balls", -0.290, 0.060, z, 0, "chest_ball", params={"kind": "play", "color": 0}); T.put(SM + "balls", 0.090, 0.140, z, 0, "chest_tennis", params={"kind": "tennis"}); T.put(SM + "games", 0.270, -0.020, z, 88, "chest_game", params={"kind": "board_game", "art": 2}); T.put(KID + "blocks", -0.100, 0.150, z, 30, "chest_block_a", params={"kind": "arch"}); T.put(KID + "blocks", -0.060, 0.030, z, 118, "chest_block_b", params={"kind": "cube", "first": "K"}, seed=77); T.put(KID + "blocks", -0.150, -0.135, z, 9, "chest_plank", params={"kind": "plank", "paint": "pred"}); T.put(KID + "figures", 0.030, -0.120, z, 70, "chest_dino", params={"kind": "sauro", "side": True}); T.put(KID + "toybits", 0.095, 0.020, z, 0, "chest_top", params={"kind": "yoyo"})
    # on the lid: what had to go off the floor
    H = M.TOP["chest"]; T.put(KID + "brickset", -0.215, 0.016, H, 11, "base_dino", params={"kind": "base", "build": "dino"}); T.put(SM + "toys", 0.150, 0.020, H, 8, "drawing_chest", params={"kind": "drawing", "art": 1}); T.put(KID + "toybits", 0.215, 0.005, H + 0.0024, 96, "stone_paper", params={"kind": "stone", "n": 0}, seed=3)

def dresser(ctx):
    M, F = hl.load_asset(KID + "storage"), hl.load_asset("closet/folded"); T = Spot(ctx, W_WALL + BASE + 0.227, 7.800, 90); T.body(KID + "storage", "dresser", params={"kind": "dresser"}, open={"middle drawer": 0.0}); H = M.TOP["dresser"]
    T.put(SM + "clothes", 0.250, 0.030, H, 4, "tees_waiting", params={"kind": "tees", "n": 3}); T.put(SM + "photo_frame", -0.300, 0.110, H, 22, "photo_dresser_kid", params={"kind": "stand", "size": 1, "art": 1, "frame": 2}); T.put(SM + "clothes", -0.060, -0.010, H, 128, "cap_kid", params={"kind": "cap", "color": 1}); T.put(SM + "toiletries", -0.330, -0.120, H, 63, "sunscreen", params={"kind": "hand_cream", "art": 1}); T.put(KID + "figures", -0.215, -0.088, H, -38, "dino_dresser", params={"kind": "trex", "skin": 2}); T.put(SM + "coins", -0.400, 0.010, H, 15, "coins_kid", params={"kind": "few", "n": 1})
    T.put(SM + "inside_medicine", 0.030, -0.182, H, -14, "strip_dresser", params={"kind": "strip"}); ctx.place(SM + "rest_bits", at=(8.532, 8.322, F2), rot=66, id="lint_dresser", params={"kind": "lint"}, seed=4); ctx.place(EX, at=(8.590, 7.292, F2), rot=205, id="bit_dresser", params={"kind": "bit", "n": 0})
    # drawers: folded by Jess, stirred by Theo
    G = {"bottom drawer": (("jeans", "bed_denim_mid", -0.270, 0.004, 2, 2), ("sweat", "bed_jersey_grey", -0.018, -0.006, -3, 1), ("knit", "bed_knit_oat", 0.262, 0.004, 1.5, 1)), "middle drawer": (("tee", "kid_camp", -0.280, -0.004, 4, 2), ("tee", "bed_jersey_navy", -0.010, 0.006, -3, 3), ("tee", "bed_jersey_white", 0.262, 0.000, 4, 2))}
    for name, stacks in G.items():
        x, z, w, d = M.DRAWERS[name]
        for j, (kind, mat, dx, dy, a, n) in enumerate(stacks):
            zz = z + 0.0005
            for i in range(n): T.put("closet/folded", x + dx + 0.004 * (i % 2), dy - 0.003 * i, zz, a + 3 * i, f"{name.split()[0]}_{kind}_{j}{i}", params={"kind": kind, "mat": mat, "n": i}); zz += F.size(kind, i)[2] + 0.0006
    x, z, w, d = M.DRAWERS["top left drawer"]; r = random.Random(5)
    for i, (dx, dy) in enumerate(((-0.130, -0.110), (-0.045, -0.095), (0.050, -0.120), (0.128, -0.070), (-0.110, 0.030), (-0.010, 0.040), (0.095, 0.060))): T.put(SM + "inside_clothes", x + dx, dy, z, r.uniform(0, 360), f"socks_{i}", params={"kind": "sock_roll", "n": (i * 3 + 1) % 8}, seed=i)
    x, z, w, d = M.DRAWERS["top right drawer"]; T.put(SM + "inside_clothes", x - 0.080, -0.040, z, 7, "briefs", params={"kind": "brief", "n": 1}); T.put(SM + "inside_clothes", x + 0.090, 0.010, z, -14, "briefs_b", params={"kind": "brief", "n": 2}); T.put(SM + "inside_clothes", x + 0.080, -0.150, z, 80, "sock_flat_kid", params={"kind": "sock_flat", "n": 5})

def railway(ctx):
    """The ring of Uncle Pete's set: bridge on the long side to the door, shoe box tunnel on the other one. The curve before the tunnel is missing, so the train stops there or drives out onto the floor.
    Every piece starts where the last one ends plus 0.7 mm, the whole ring is turned by 12 degrees."""
    K = hl.load_asset(KID + "track"); fam = SM + "family_things"; S = lambda l: ("straight", {"length": l}); C = ("curve", {}); GAP = None
    line = [S(0.144), ("ramp", {"length": 0.216, "rise": 0.048}), ("ramp", {"length": 0.216, "rise": -0.048}), C, S(0.144), C, C, GAP, S(0.216), S(0.216), S(0.144), C, S(0.144), C, C, C]; x, y, h, out, ends = 0.0, 0.0, 0.0, [], []
    for q in line:
        kind, p = q or C; o, rot, x1, y1, h1 = K.place(x, y, h, kind, p.get("length", 0.144)); ends.append((x, y, h)); a = math.radians(h1)
        if q: out.append((kind, p, o, rot))
        x, y, h = x1 + 0.0007 * math.cos(a), y1 + 0.0007 * math.sin(a), h1
    xs, ys = [q[0] for q in ends], [q[1] for q in ends]; mx, my, t = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, math.radians(12); W = lambda px, py: (10.760 + (px - mx) * math.cos(t) - (py - my) * math.sin(t), 7.860 + (px - mx) * math.sin(t) + (py - my) * math.cos(t))
    for i, (kind, p, o, rot) in enumerate(out): ctx.place(KID + "track", at=(*W(*o), F2), rot=rot + 12, id=f"track_{i}", params={"kind": kind, **p}, seed=i)
    # train on the long side behind the gap: it has just come out of the tunnel, the last wagon is still in it
    sx, sy, sh = ends[8]; a = math.radians(sh); at = lambda s: W(sx + s * math.cos(a), sy + s * math.sin(a)); z = F2 + K.GROOVE + 0.0005; r = sh + 90 + 12
    ctx.place(KID + "train", at=(*at(0.190), F2), rot=r + 2.0, id="tunnel", params={"kind": "tunnel"}); ctx.place(KID + "train", at=(*at(0.4480), z), rot=r, id="engine", params={"kind": "engine"}); ctx.place(fam, at=(*at(0.4480 - 0.0846), z), rot=r, id="wagon_a", params={"kind": "wagon", "color": 1}); ctx.place(KID + "train", at=(*at(0.4480 - 0.0846 - 0.0765), z), rot=r, id="wagon_b", params={"kind": "gondola", "color": 0})
    ctx.place(KID + "track", at=(11.420, 8.330, F2), rot=62, id="track_spare_a", params={"kind": "straight", "length": 0.108})
    # (names a, t, mx, my stay as they are: at and W read them)
    # the village: u along the long side, v across, from the middle of the ring; rails run at v = +-0.234 and are 40 mm wide. Platform of two planks 10 mm beside them, people wait, the last wagon in the tunnel is taken by two more; one has been knocked over
    V = lambda u, v, z=0.0: (*W(mx + u, my + v), F2 + z); B = KID + "blocks"; TOP = 0.0175
    ctx.place(B, at=V(-0.222, 0.2815), rot=12, id="platform_a", params={"kind": "plank"}, seed=71); ctx.place(B, at=V(-0.0790, 0.2835), rot=13.5, id="platform_b", params={"kind": "plank", "paint": "pblue"}, seed=72); ctx.place(EX, at=V(-0.196, 0.330), rot=15, id="station_sign", params={"kind": "station"})
    for i, (u, v, w, n) in enumerate(((-0.262, 0.280, 24, 0), (-0.236, 0.286, -60, 3), (-0.115, 0.284, 5, 1))): ctx.place(EX, at=V(u, v, TOP), rot=w, id=f"peg_{i}", params={"kind": "peg", "n": n})
    ctx.place(EX, at=V(-0.246, 0.096), rot=131, id="peg_fallen", params={"kind": "peg", "n": 4, "side": True}); q = 0.4480 - 0.0846 - 0.0765
    for i, (d, n, w) in enumerate(((0.0150, 2, 0), (-0.0140, 5, 17))): ctx.place(EX, at=(*at(q + d), z + 0.0205), rot=r + w, id=f"passenger_{i}", params={"kind": "peg", "n": n})
    ctx.place(B, at=V(0.170, -0.040), rot=-4, id="house_wall", params={"kind": "brick", "paint": "pred"}); ctx.place(B, at=V(0.170, -0.040, 0.0355), rot=-1, id="house_roof", params={"kind": "roof", "paint": "pgreen"}); ctx.place(KID + "figures", at=(10.780, 7.800, F2), rot=70, id="dino_ring", params={"kind": "stego"})
    for i, (u, v, w, n, side) in enumerate(((0.262, -0.092, 0, 0, False), (0.311, -0.030, 40, 2, False), (0.342, -0.086, 0, 1, False), (-0.322, -0.066, 75, 0, False), (-0.198, -0.104, 200, 2, True))): ctx.place(EX, at=V(u, v), rot=w, id=f"toy_tree_{i}", params={"kind": "tree", "n": n, "side": side})

def floor(ctx):
    P = ctx.place; Z = F2 + 0.0075                                                       # upper side of the rug
    P("fine/u_rug_kid", at=(10.620, 9.520, F2), rot=0, id="rug_kid")
    # the bucket fell over and the bricks ran out in a fan; tower plate and lid
    P(KID + "brickset", at=(11.300, 9.560, Z), rot=-52, id="brick_bucket", params={"kind": "bucket", "lying": True}); P(KID + "brickset", at=(11.330, 10.020, Z), rot=20, id="brick_lid", params={"kind": "lid", "up": True}); P(KID + "brickset", at=(10.780, 9.700, Z), rot=-14, id="base_tower", params={"kind": "base", "build": "tower"})
    P(SM + "toys", at=(11.030, 9.290, Z), rot=15, id="bricks_1", params={"kind": "bricks", "n": 15, "spread": 0.36}, seed=1); P(SM + "toys", at=(10.700, 9.080, Z), rot=80, id="bricks_2", params={"kind": "bricks", "n": 8, "spread": 0.32}, seed=2)
    # puzzle on the other end, two pieces are lost and will turn up in the vacuum cleaner; the big dinosaur watches
    P(SM + "games", at=(10.020, 9.920, Z), rot=-6, id="puzzle", params={"kind": "puzzle", "n": 22}); P(KID + "figures", at=(10.560, 9.420, Z), rot=-61, id="dino_rug", params={"kind": "sauro", "skin": 1})
    # clothes of the day: out of the shorts at the foot of the bed, the shirt in front of the nightstand, one sock
    P(KID + "clothes_kid", at=(8.930, 9.180, F2), rot=152, id="shorts", params={"kind": "shorts"}); P(KID + "clothes_kid", at=(9.785, 10.870, F2), rot=31, id="camp_shirt", params={"kind": "camp"}); P(SM + "shoes", at=(9.860, 10.440, F2), rot=205, id="sock", params={"kind": "socks", "single": True, "color": 2}, seed=1); P(SM + "balls", at=(8.690, 8.640, F2), rot=0, id="soccer_ball", params={"kind": "soccer"})
    # drums: pot lid and wooden spoon of the kitchen
    P("kitchenware/pot_lid", at=(10.080, 8.470, F2), rot=40, id="drum_lid", params={"kind": "saucepan"}); P("kitchenware/utensil", at=(10.420, 8.500, F2), rot=17, id="drum_spoon", params={"kind": "wooden_spoon"})
    # reading and drawing place between desk and bookcase
    P(KID + "book_kid", at=(11.330, 10.770, F2), rot=-21, id="book_late", params={"title": "late", "pose": "flat"}); P(SM + "toys", at=(11.690, 10.572, F2), rot=14, id="drawing_floor", params={"kind": "drawing", "art": 2}); P(SM + "toys", at=(11.545, 11.112, F2), rot=60, id="crayons", params={"kind": "crayons", "n": 5}); P(SM + "toys", at=(11.340, 11.195, F2), rot=-140, id="plane", params={"kind": "paper_plane", "art": 0})
    # the castle out of a parcel box; a dinosaur has the gate, a man with a hat stands on the drawbridge. The wooden sword waits before the toy chest
    c = Spot(ctx, 11.900, 10.985, -70); c.body(EX, "castle", params={"kind": "castle"}); c.put(KID + "figures", 0.006, -0.096, 0.0045, -4, "castle_dino", params={"kind": "trex", "skin": 1}); c.put(EX, 0.014, -0.218, 0.0045, 171, "castle_man", params={"kind": "peg", "n": 1}); P(EX, at=(11.520, 7.830, F2), rot=8, id="sword", params={"kind": "sword"})
    # dominoes out of the sock they live in: eleven stand, the rest is waiting. 28 mm from one to the next, a fallen one reaches 48
    r = random.Random(17); x, y, h = 10.058, 10.452, math.radians(24)
    for i in range(11): P(EX, at=(x, y, F2), rot=math.degrees(h) - 90 + r.uniform(-5, 5), id=f"domino_{i}", params={"kind": "domino", "n": (0, 3, 1, 4, 2, 5, 3, 0, 4, 1, 2)[i]}); h = math.radians(27 - 6.4 * i); d = 0.0285 + r.uniform(-0.0022, 0.0026); x, y = x + d * math.cos(h), y + d * math.sin(h)
    for i, (x, y, a, n) in enumerate(((10.452, 10.452, 28, 5), (10.492, 10.505, 114, 1), (10.446, 10.548, 71, 4), (10.528, 10.440, 162, 0))): P(EX, at=(x, y, F2), rot=a, id=f"domino_flat_{i}", params={"kind": "domino", "n": n, "lie": True})
    P(SM + "inside_clothes", at=(10.690, 10.480, F2), rot=68, id="domino_sock", params={"kind": "sock_one", "n": 6})
    # snack on the rug
    k = hl.load_asset(EX).BOWL_Z; bx, by = 10.470, 10.062; P(EX, at=(bx, by, Z), rot=0, id="snack_bowl", params={"kind": "bowl"})
    for i, (dx, dy, dz, a, n) in enumerate(((-0.0135, 0.0040, 0, 14, 0), (0.0138, -0.0030, 0, 3, 1), (0.0030, 0.0110, 0.0048, 40, 0), (-0.0040, -0.0130, 0.0048, 71, 2))): P(EX, at=(bx + dx, by + dy, Z + k + dz), rot=a, id=f"snack_{i}", params={"kind": "cracker", "n": n})
    for i, (x, y, a, n) in enumerate(((10.566, 10.112, 28, 0), (10.596, 10.058, 80, 2), (10.388, 9.968, 51, 1))): P(EX, at=(x, y, Z), rot=a, id=f"snack_rug_{i}", params={"kind": "cracker", "n": n})
    P(SM + "kd_bits", at=(10.572, 10.066, Z), rot=33, id="snack_crumbs", params={"kind": "crumbs", "n": 16, "r": 0.05}, seed=3); P(EX, at=(10.690, 10.160, Z), rot=-37, id="wrapper_rug", params={"kind": "wrapper"}, seed=2)
    # what rolled away: two marbles at the baseboard, the balloon of his birthday (June) in the corner by the chest
    P(EX, at=(12.099, 7.116, F2), rot=0, id="marble_corner", params={"kind": "marble", "n": 0}); P(EX, at=(8.502, 9.330, F2), rot=0, id="marble_wall", params={"kind": "marble", "n": 5}); P(EX, at=(11.925, 7.268, F2), rot=118, id="balloon", params={"kind": "balloon"}); P(EX, at=(11.052, 8.640, F2), rot=77, id="peg_lost", params={"kind": "peg", "n": 5, "side": True})
    # window sill: from the walk at the lake
    P(EX, at=(10.462, 11.708, F2 + 0.645), rot=72, id="pine_cone", params={"kind": "cone"}); P(EX, at=(10.806, 11.703, F2 + 0.645), rot=15, id="acorn_a", params={"kind": "acorn"}); P(EX, at=(10.842, 11.717, F2 + 0.645), rot=250, id="acorn_b", params={"kind": "acorn"})

def walls(ctx):
    """Drawings beside the bed at the height of a lying child, the pin board with award, reading log and drawings over the toy shelf, kite over the dresser. at = the pin at the upper edge."""
    for i, (cell, y) in enumerate((("art_train", 10.070), ("art_bug", 10.560), ("art_dig", 11.050))): ctx.place("fine/u_kid_frames", at=(W_WALL, y, F2 + 1.480), rot=90, id=cell, params={"cell": cell})          # three equal oak frames in a row over the bed, 9 cm between them
    ctx.place(KID + "pin_board", at=(E_WALL, 9.300, F2 + 1.560), rot=-90, id="pin_board")          # over the toy shelf, 0.34 above it; award and reading log hang on it (they were taped to the walls, level 3)
    ctx.place(EX, at=(W_WALL, 7.800, F2 + 2.020), rot=(0, 5.0, 90), id="kite", params={"kind": "kite"}); ctx.place(EX, at=(11.500, N_WALL, F2 + 1.640), rot=0, id="pennant", params={"kind": "pennant"}); ctx.place(EX, at=(11.985, N_WALL, F2 + 1.690), rot=0, id="medal", params={"kind": "medal"})

def layout(ctx):
    for f in (bed, nightstand, desk, bookcase, toy_shelf, chest, dresser, railway, floor, walls): f(ctx)
