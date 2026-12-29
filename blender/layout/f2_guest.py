"""Guest room, since March Nora's "Studio" (cook/FAMILY.md): the queen bed with its head on the west wall, slept in and made by half, one nightstand, a folding luggage rack that has not seen a suitcase since Christmas,
her desk on the south wall below the string of photos, a short shelf over its corner, the old chest of drawers on the east wall with the guest towels on it, a ceiling fan, a blind that caught on one cord. World metres (floor of the second storey z = 3.40); assets face -Y at rot 0.
What stands on furniture is given in the frame of that furniture (Spot). The small things on the floor, the sills and the barn picture come from the part "small" of this room (dress_rest); it runs after this file. (Do not write the name of the parts folder in here: layout_parts.py would take that as "this file runs them itself".)"""
import math
import hl
F2 = 3.40; W, E, S, N = 12.26, 15.90, 6.46, 11.70; G = 0.0005          # inner faces of the walls
BED = (W + 1.125, 10.15)                                               # as the king in f2_primary: 1.125 m from the wall to the middle of the mattress

class Spot:
    """A piece of furniture in the room: p(x, y, z) turns its own coordinates into world metres."""
    def __init__(self, ctx, x, y, rot, z=F2): self.ctx, self.o, self.r, self.a = ctx, (x, y, z), rot, math.radians(rot)
    def p(self, x, y, z): c, s = math.cos(self.a), math.sin(self.a); return (self.o[0] + x * c - y * s, self.o[1] + x * s + y * c, self.o[2] + z)
    def put(self, asset, x, y, z, rot=0, id=None, **k): r = (rot[0], rot[1], rot[2] + self.r) if isinstance(rot, tuple) else rot + self.r; return self.ctx.place(asset, at=self.p(x, y, z), rot=r, id=id, **k)
    def body(self, asset, id, **k): return self.ctx.place(asset, at=self.o, rot=self.r, id=id, **k)

def bed(ctx):
    B = Spot(ctx, *BED, 90); B.body("bedroom/bed_queen", "bed_guest"); B.body("bedroom/bed_made", "bedding_guest", params={"size": "queen", "mat": "bed_percale_white", "lining": "bed_linen_blue", "throw_mat": "bed_linen_blue"}, seed=3); P = hl.load_asset("bedroom/bed_pillow"); H = hl.load_asset("bedroom/bed_made").heights("queen"); BK = hl.load_asset("decor/nora_things").BOOK
    top = lambda y: next(z for a, b, z in H if a <= y < b) + G          # what lies on the bed rests on the collider of the duvet
    for k in P.PIECES["queen"]: B.put("bedroom/bed_pillow", *map(float, P.pose("queen", k)), id=f"bed_guest_{k}", params={"size": "queen", "piece": k, **({"mat": "bed_linen_blue"} if k == "square" else {})})          # what lay on it (rabbit, novel, hoodie, crackers) is gone: cook/snapshots/dress_up

def nightstand(ctx):
    # a pair: the one north of the bed has the same lamp, mirrored, and the water of the guest
    M = hl.load_asset("bedroom/nightstand"); T = Spot(ctx, W + 0.257, 2 * BED[1] - 9.00, 90); T.body("bedroom/nightstand", "nightstand_guest_n", seed=3, params={"wood": "oak"}); T.put("decor/lamp", 0.112, 0.040, M.H + G, -18, "lamp_guest_n", params={"kind": "jug", "scarf": False, "group": "f2_guest_bed"}); T.put("bedroom/small", -0.165, -0.030, M.H + G, 200, "carafe_guest", params={"kind": "carafe"})
    M = hl.load_asset("bedroom/nightstand"); BK = hl.load_asset("decor/nora_things").BOOK; T = Spot(ctx, W + 0.257, 9.00, 90); T.body("bedroom/nightstand", "nightstand_guest", seed=3, params={"wood": "oak"}); H = M.H + G; D = "decor/nora_things"
    T.put("decor/lamp", -0.112, 0.040, H, 18, "lamp_guest", params={"kind": "jug", "scarf": False, "group": "f2_guest_bed"}); T.put("small/alarm_clock", 0.190, 0.128, H, -21, "alarm_guest", seed=1)
    T.put(D, 0.138, -0.070, H, 83, "book_cabins", params={"kind": "book", "n": 1})
    z = 0.1155; T.put(D, 0.120, -0.015, z, 84, "book_raising", params={"kind": "book", "n": 2}); T.put("living/book", 0.112, -0.020, z + BK[2][2] + 0.0010, 97, "book_guest_b", params={"n": 26, "pose": "flat"})
    z0, z1 = M.drawer_floor(0) + G, M.drawer_floor(1) + G; T.put(D, -0.110, 0.005, z1, 78, "map_penn", params={"kind": "map"}); T.put("small/toiletries", 0.105, 0.030, z1, 25, "clip_drawer", params={"kind": "claw_clip"}); T.put("small/notebook", 0.020, 0.0, z0, 88, "journal_old", params={"kind": "journal", "n": 1})

def rack(ctx):
    R = hl.load_asset("decor/luggage_rack"); T = Spot(ctx, W + 0.240, 8.10, 90); T.body("decor/luggage_rack", "luggage_rack"); z = R.TOP + G
    T.put("small/blanket", -0.030, 0.004, z, 3, "blanket_guest", params={"kind": "folded", "color": 2}); T.put("decor/pillow", -0.010, -0.012, z + 0.0855 + 0.0745, 11, "pillow_plum", params={"kind": "lumbar"})

def desk(ctx):
    # her journal lies on the floor (dress_rest), so the left front of the top is where her elbow goes
    M = hl.load_asset("decor/writing_desk"); BK = hl.load_asset("decor/nora_things").BOOK; T = Spot(ctx, 15.05, S + 0.015 + M.D / 2, 180); T.body("decor/writing_desk", "desk_nora", params={"drops": [[-0.170, -0.032, 0.0055], [-0.181, -0.047, 0.0022]]}); H = M.TOP + G; D = "decor/nora_things"; PP = "decor/nora_papers"          # in this frame she sits at -Y, +x is at her right
    T.put(D, -0.020, -0.068, H, 6, "sketch_pad", params={"kind": "sketch_pad"}); T.put("small/pen", 0.020, -0.120, H + 0.0110 + G, -32, "pencil_pad", params={"kind": "pencil", "n": 1})
    T.put(D, 0.268, -0.118, H, -13, "bracelets", params={"kind": "bracelets"}); T.put(D, 0.468, -0.060, H, 9, "order_book", params={"kind": "order_book"}); T.put(PP, 0.215, 0.046, H, -5, "pattern_desk", params={"n": "pattern"}, seed=2); T.put(D, 0.190, 0.056, H + 0.0014 + G, 130, "bracelet_new", params={"kind": "bracelet", "n": 1})
    T.put(D, -0.362, 0.125, H, 0, "string_box", params={"kind": "string_box"}); T.put(D, 0.432, 0.158, H, 16, "phone_jar", params={"kind": "jar"}); T.put(D, -0.106, 0.160, H, -9, "sticker_mirror", params={"kind": "mirror"})
    T.put("small/pen_cup", 0.290, 0.172, H, 40, "pens_nora", params={"kind": "jar", "n": 2}); T.put("small/tape", 0.092, 0.182, H, 12, "washi_a", params={"kind": "washi", "n": 0}); T.put("small/tape", 0.096, 0.178, H + 0.0152, 70, "washi_b", params={"kind": "washi", "n": 2}); T.put("small/tape", 0.040, 0.128, H, 0, "washi_c", params={"kind": "washi", "n": 1})
    T.put("small/inside_makeup", -0.196, -0.020, H, 30, "polish_teal", params={"kind": "polish", "n": 1}); T.put(D, -0.395, -0.118, H, 84, "book_hands", params={"kind": "book", "n": 5}); T.put("small/card", 0.470, -0.172, H, -6, "library_card", params={"kind": "id"}); T.put("small/family_things", 0.345, 0.052, H, 50, "string_end_desk", params={"kind": "thread"}, seed=3)
    T.put("small/pen", -0.360, -0.108, H + BK[5][2] + G, 63, "gel_pen_desk", params={"kind": "gel", "n": 2, "cap": False})
    z = M.drawer_floor() + G; T.put("small/notebook", M.X + 0.02, 0.015, z, 86, "notebook_nora", params={"kind": "spiral", "n": 1}); T.put("small/tape", M.X - 0.150, -0.110, z, 0, "washi_drawer", params={"kind": "washi", "n": 3})
    for i, (x, y, r) in enumerate(((-0.030, -0.070, 12), (0.020, -0.035, -8), (-0.050, 0.060, 95))): T.put("small/pen", -M.X + x, y, z, r, f"marker_drawer_{i}", params={"kind": "marker", "n": 2 * i})
    C = hl.load_asset("decor/desk_chair"); Q = Spot(ctx, 14.930, S + 0.900, 15); Q.body("decor/desk_chair", "desk_chair"); Q.put("decor/pillow", 0.004, -0.012, C.SEAT + 0.0605, 25, "pillow_chair", params={"kind": "round", "color": "ochre"})

def chest(ctx):
    M = hl.load_asset("decor/chest_drawers"); F = hl.load_asset("closet/folded"); T = Spot(ctx, E - 0.015 - M.D / 2, 7.95, -90); T.body("decor/chest_drawers", "chest_guest"); H = M.TOP + G          # +x of this frame is south, towards the desk
    T.put("decor/guest_towels", -0.236, 0.018, H, -4, "guest_towels"); T.put("decor/vase", 0.066, 0.078, H, 200, "vase_guest", params={"kind": "jug", "stems": "euca", "count": 5, "length": 0.23}, seed=2); T.put("decor/accent", 0.196, -0.030, H, 24, "candle_guest", params={"kind": "candle_jar", "n": 1})
    T.put("small/note", 0.050, -0.118, H, 9, "note_wifi", params={"kind": "sticky", "n": 3}); T.put("small/toys", 0.345, -0.100, H, 61, "car_lost", params={"kind": "car", "model": 3, "color": 1}); T.put("small/toiletries", 0.330, 0.070, H, 0, "hair_tie_chest", params={"kind": "hair_tie", "n": 1}); T.put("decor/nora_papers", 0.205, 0.102, H, 13, "stickers", params={"n": "stickers"}, seed=1)          # Theo's racer: he is not allowed in here
    for row, x, kind, mat, n in ((1, -0.250, "tee", "bed_jersey_white", 3), (1, 0.010, "tee", "bed_jersey_navy", 2), (1, 0.262, "sweat", "bed_jersey_grey", 1), (2, -0.236, "jeans", "bed_denim_mid", 2), (2, 0.060, "knit", "bed_knit_moss", 2)):
        z = M.floor_z(row) + G
        for i in range(n): T.put("closet/folded", x + 0.003 * (i % 2), 0.004 - 0.003 * i, z, 1.7 * (i % 3 - 1), f"guest_{row}_{kind}_{'abc'[i]}{int(x > 0)}", params={"kind": kind, "mat": mat, "n": i}); z += F.size(kind, i)[2] + 0.0006
    z = M.floor_z(0) + G; T.put("decor/nora_things", M.X - 0.050, -0.030, z, 20, "bracelet_drawer", params={"kind": "bracelet", "n": 3}); T.put("small/toiletries", -M.X + 0.030, 0.020, z, 140, "clip_chest", params={"kind": "claw_clip"}); T.put("small/toiletries", -M.X - 0.070, -0.040, z, 20, "brush_drawer", params={"kind": "bobby_pin", "n": 1})

def shelf(ctx):
    """Nora's shelf on the east wall over the corner of the desk: three of her books in a pile; the travelling clock from Carol; what came back from the coast. Over it her list and the ad with the price in a ring."""
    D = "decor/nora_things"; PP = "decor/nora_papers"; T = Spot(ctx, E, 7.00, -90, F2 + 1.32); T.body("decor/wall_shelf", "shelf_nora"); BK = hl.load_asset(D).BOOK; z = G          # +x of this frame is south, y < 0 into the room
    # lying in a pile, spines to the room: they stood at the open end of the board, and with one of them taken the two others fell 1.3 m down
    for n, id, r in ((6, "book_horse", 90), (8, "book_loud", 88.5), (4, "book_second_base", 92)): T.put(D, -0.158, -0.0745, z, r, id, params={"kind": "book", "n": n}); z += BK[n][2] + 0.0006
    T.put("decor/clock", 0.010, -0.062, G, -17, "clock_travel", params={"kind": "carriage"}); T.put("decor/accent", 0.110, -0.078, G, 152, "bird_nora", params={"kind": "bird", "n": 0}); T.put("kids/toybits", 0.166, -0.040, G, 35, "stone_coast_a", params={"kind": "stone", "n": 0}); T.put("kids/toybits", 0.192, -0.072, G, 110, "stone_coast_b", params={"kind": "stone", "n": 1}, seed=1); T.put("small/coins", 0.232, -0.050, G, 0, "coins_shelf", params={"kind": "few", "n": 1})
    ctx.place(PP, at=(E, 7.115, F2 + 1.665), rot=(0, 1.9, -90), id="plan_july", params={"n": "plan", "hung": True}, seed=3); ctx.place(PP, at=(E, 6.965, F2 + 1.640), rot=(0, -4.2, -90), id="phone_ad", params={"n": "phonead", "hung": True}, seed=5)

def floor(ctx):
    """Door brick and basket in the corners, a library book beside the bed, her knotting beside the cushion, ends of string wherever she sat."""
    T = "small/family_things"; b = hl.load_asset("decor/basket").FLOOR["tall"]; ctx.place("decor/accent", at=(12.612, 6.590, F2), rot=82, id="doorstop_guest", params={"kind": "doorstop"}); ctx.place("decor/nora_things", at=(13.020, 8.975, F2), rot=118, id="book_ghost", params={"kind": "book", "n": 3})
    BK = hl.load_asset("decor/nora_things").BOOK; Spot(ctx, 13.020, 8.975, 118).put("small/toiletries", 0.030, 0.062, BK[3][2] + G, 0, "hair_tie_ghost", params={"kind": "hair_tie", "n": 2})
    # she was in the middle of two things: beside the cushion the book with the knots and a gel pen, at the end of the circle the clipboard with a bracelet half done
    Q = Spot(ctx, 15.295, 8.170, 7); Q.body("decor/nora_things", "book_knots", params={"kind": "book", "n": 7}); Q.put("small/pen", -0.030, -0.030, BK[7][2] + G, 68, "gel_pen_book", params={"kind": "gel", "n": 1, "cap": False})
    C = Spot(ctx, 15.370, 9.355, -24); C.body("decor/nora_papers", "clipboard", params={"kind": "clipboard"}); C.put("small/pen", 0.062, -0.020, 0.0046 + G, 86, "pencil_clipboard", params={"kind": "crayon_pencil", "n": 4})
    ctx.place("decor/basket", at=(15.743, 6.640, F2), rot=20, id="basket_guest", params={"kind": "tall"}); ctx.place("small/yarn", at=(15.710, 6.620, F2 + b + G), rot=70, id="yarn_basket_a", params={"kind": "ball", "color": 2}, seed=7); ctx.place("small/yarn", at=(15.760, 6.690, F2 + b + 0.0800), rot=210, id="yarn_basket_b", params={"kind": "ball", "color": 0}, seed=9)
    for i, (x, y, r, z) in enumerate(((13.295, 8.035, 20, 0.0056), (14.700, 7.560, 130, 0), (12.985, 7.560, 75, 0), (14.905, 7.050, 10, 0))): ctx.place(T, at=(x, y, F2 + z), rot=r, id=f"string_end_{i}", params={"kind": "thread"}, seed=i + 1)

def walls(ctx):
    A = "decor/frame_art"; ctx.place("decor/ceiling_fan", at=(14.08, 9.05, 6.14), id="fan_guest", params={"speed": 1}); ctx.place("decor/blind", at=(E, 9.40, 4.045), rot=-90, id="blind_guest", params={"lift": 0.42, "tilt": 24})
    ctx.place("bedroom/curtain_panel", at=(14.10, N, F2), rot=0, id="curtain_guest", params={"span": 2.10, "height": 2.57, "stack": 0.46, "fullness": 2.0}); ctx.place("decor/photo_string", at=(14.98, S, F2 + 1.93), rot=180, id="photo_string")
    ctx.place(A, at=(E, 10.80, F2 + 1.52), rot=-90, id="poster_otters", params={"art": "poster", "w": 0.42, "kind": "poster"}); ctx.place(A, at=(W, BED[1], F2 + 2.030), rot=90, id="art_guest_bed", params={"art": "starlings", "w": 0.84, "mat": 0.070, "kind": "wide", "tilt": 0}); ctx.place(A, at=(12.61, N, F2 + 1.53), rot=0, id="art_guest_n", params={"art": "moons", "w": 0.30, "mat": 0.05, "kind": "box", "tilt": 0}, seed=2)
    ctx.place("decor/nora_papers", at=(E, 11.170, F2 + 1.555), rot=(0, 1.4, -90), id="games_july", params={"n": "games", "hung": True}, seed=2); ctx.place("decor/nora_papers", at=(E, 7.480, F2 + 1.480), rot=(0, -2.6, -90), id="paint_card", params={"n": "swatch", "hung": True}, seed=6)          # the shade with the star is the one she wants
    for i, (art, x) in enumerate((("fern", 14.818), ("poppy", 15.282))): ctx.place(A, at=(x, S, F2 + 1.560), rot=180, id=f"art_guest_desk_{i}", params={"art": art, "w": 0.27, "mat": 0.05, "kind": "box", "tilt": 0}, seed=i + 4)          # a pair over the desk, that wall was bare
    ctx.place("living/rug", at=(14.05, 10.15, F2), rot=0, id="rug_guest", params={"kind": "dining", "size": [2.10, 2.68]})          # under the bed, parallel to it, 0.60 m of it on every free side

def layout(ctx): bed(ctx); nightstand(ctx); rack(ctx); desk(ctx); chest(ctx); shelf(ctx); walls(ctx); floor(ctx)
