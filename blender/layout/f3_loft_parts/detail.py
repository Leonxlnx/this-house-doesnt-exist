"""Loft, the fine layer (detail_loft, 28 Dec): built in cupboards along the knee walls, bench beside the pool table, round games table in the corner with the dormer, console with two lamps behind the sofa, fitted bar, popcorn cart, cap rails, skylight casings with shades, loudspeakers in the walls, switch, light over the darts.
World metres, floor 6.49. Status and list: cook/lanes/E/detail_loft.md."""
import math
import hl
Z, W, E, S, N, CEIL = 6.49, 0.10, 12.94, 2.06, 9.74, 9.09
KNEE = 1.277; G = 0.0005; ACC = "f3_loft_accent"; F, B = "loft/loft_fittings", "loft/bar_things"
slope = lambda y: 6.05 + 0.8333 * min(y, 11.8 - y)          # height of the sloping ceiling at y

def fixed(ctx):
    P = ctx.place
    P(F, at=(6.520, N, Z + KNEE), rot=0, id="rail_n", params={"kind": "rail", "w": 12.836}); P(F, at=(3.580, S, Z + KNEE), rot=180, id="rail_sw", params={"kind": "rail", "w": 6.956}); P(F, at=(10.300, S, Z + KNEE), rot=180, id="rail_se", params={"kind": "rail", "w": 1.916})
    for i, x in enumerate((3.800, 8.000)): P(F, at=(x, 8.750, slope(8.750)), rot=(50.2, 0, 0), id=f"skylight_trim_{i + 1}", params={"kind": "skylight", "w": 0.80, "h": 1.432})
    for i, y in enumerate((4.260, 7.440)): P(F, at=(E, y, Z + 1.30), rot=-90, id=f"speaker_wall_{i + 1}", params={"kind": "speaker"})
    for i, y in enumerate((4.700, 7.000)): P(F, at=(8.950, y, CEIL), rot=0, id=f"speaker_ceiling_{i + 1}", params={"kind": "ceiling"})
    P(F, at=(12.720, 7.440, Z), rot=-90, id="subwoofer", params={"kind": "sub"})
    P(F, on="media_bench", at=(0.0, 0.140, 0.4200 + G), rot=0, id="soundbar_loft", params={"kind": "soundbar"})
    P("kitchen/switch_plate", at=(9.620, S, Z + 1.10), rot=180, id="switch_loft", params={"lights": ["f3_loft_main", ACC]})
    P("fine/g_library_light", at=(W, 3.690, Z + 2.160), rot=90, id="dart_light", params={"w": 0.44, "reach": 0.24, "group": ACC, "watts": 4.0})

def cupboards(ctx):
    P = ctx.place; K, R = hl.load_asset("loft/knee_unit"), hl.load_asset("study/book_row"); V = "living/vessel"
    P("loft/knee_unit", at=(3.131, N, Z), rot=0, id="knee_n", params={"w": 3.060, "bays": "DEOODE"}); X = K.inside(3.060, "DEOODE"); z0, z1 = K.shelf_z(0.900, "O"); mid = lambda b: (b[0] + b[1]) / 2
    for i, (k, a, b, z) in enumerate((("board_game", 1, 2, z0), ("board_game", 2, 2, z0 + 0.0556), ("board_game", 0, 3, z0), ("puzzle_box", 0, 3, z0 + 0.0718))): P("small/games", on="knee_n", at=(mid(X[b]), -0.200, z + G + (0.0004 if z > z0 else 0)), rot=(1.0, -1.5, 0.5, -1.0)[i], id=f"loft_game_{i + 1}", params={"kind": k, "art": a}, seed=i)
    P("study/book_row", on="knee_n", at=(X[2][0] + 0.006, -0.300, z1 + G), rot=0, id="knee_books", params={"ns": R.fit([102, 105, 109, 111, 113, 116, 118, 121, 124, 126, 128, 130], X[2][1] - X[2][0] - 0.020)}, seed=4)
    P(V, on="knee_n", at=(mid(X[3]), -0.190, z1 + 0.0014), rot=20, id="knee_jar", params={"kind": "jar", "glaze": "liv_ceramic_white"}); P(V, on="knee_n", at=(0.0, -0.200, 0.900 + G), rot=0, id="knee_bowl", params={"kind": "bowl", "glaze": "liv_ceramic_white"})
    for i, (x, a) in enumerate(((-1.250, 1), (-0.960, 3))): P("small/photo_frame", on="knee_n", at=(x, -0.170, 0.900 + G), rot=0, id=f"knee_photo_{i + 1}", params={"kind": "stand", "art": a, "size": 1, "frame": 0}, seed=20 + i)
    P(V, on="knee_n", at=(1.180, -0.200, 0.900 + 0.0012), rot=0, id="knee_vase", params={"kind": "bottle"})
    P("loft/knee_unit", at=(12.130, N, Z), rot=0, id="knee_ne", params={"w": 1.540, "bays": "DOE", "wide": 92}); Y = K.inside(1.540, "DOE"); P(V, on="knee_ne", at=(mid(Y[1]), -0.195, z1 + G), rot=0, id="knee_bowl_2", params={"kind": "bowl_wood", "scale": 0.8}); P(V, on="knee_ne", at=(0.0, -0.200, 0.900 + G), rot=0, id="knee_moon", params={"kind": "moon", "glaze": "liv_ceramic_white"})
    P("study/book_row", on="knee_ne", at=(Y[1][0] + 0.010, -0.300, z0 + G), rot=0, id="knee_books_2", params={"ns": R.fit([101, 104, 107, 110, 112, 115, 119, 122, 125, 127], Y[1][1] - Y[1][0] - 0.020)}, seed=6)

def inside(ctx):
    """What one finds behind the doors and in the drawers: a puzzle, two decks of cards, albums, chalk for the cues, corn for the cart. Few and light things."""
    P = ctx.place; K, R = hl.load_asset("loft/knee_unit"), hl.load_asset("study/book_row"); X = K.inside(3.060, "DEOODE"); z0, z1 = K.shelf_z(0.900, "D"); mid = lambda b: (b[0] + b[1]) / 2
    P("small/games", on="knee_n", at=(mid(X[0]), -0.166, z1 + G), rot=0.8, id="knee_in_puzzle", params={"kind": "puzzle_box", "art": 1}, seed=5); P("small/games", on="knee_n", at=(mid(X[1]) - 0.060, -0.180, z1 + G), rot=4, id="knee_in_cards", params={"kind": "cards"}, seed=2)
    P("study/book_row", on="knee_n", at=(X[4][0] + 0.090, -0.290, z1 + G), rot=0, id="knee_in_albums", params={"ns": R.fit([102, 105, 109, 111, 113, 116, 118, 121], 0.300)}, seed=9)
    for i, (x, y, r) in enumerate(((-0.660, -0.300, 9), (-0.560, -0.292, -3))): P("small/games", on="loft_bench", at=(x, y, 0.1130 + G), rot=r, id=f"bench_cards_{i + 1}", params={"kind": "cards"}, seed=(0, 2)[i])
    for i, (x, y, r) in enumerate(((-0.030, -0.310, 12), (0.030, -0.302, 48))): P("loft/chalk", on="loft_bench", at=(x, y, 0.1130 + G), rot=r, id=f"bench_chalk_{i + 1}")
    P("kitchenware/storage_jar", on="popcorn_cart", at=(-0.095, 0.020, 0.4620 + G), rot=20, id="popcorn_jar", params={"kind": "wood_l", "what": "popcorn", "full": 0.72})

def seats(ctx):
    P = ctx.place; C = hl.load_asset("loft/loft_bench"); T = "loft/game_table"
    P("loft/loft_bench", at=(4.830, S, Z), rot=180, id="loft_bench")
    # games corner in front of the dormer: table and four chairs, turned by 45 degrees; the chess game is in life.py
    tx, ty = 11.500, 3.220; P(T, at=(tx, ty, Z), rot=45, id="game_table")
    for i in range(4): a = 45 + 90 * i; P(T, at=(tx + 0.800 * math.sin(math.radians(a)), ty - 0.800 * math.cos(math.radians(a)), Z + G), rot=a + 180, id=f"game_chair_{i + 1}", params={"kind": "chair"})
    # console behind the sofa with a pair of lamps
    P("loft/loft_bench", at=(8.730, 6.100, Z), rot=-90, id="sofa_console", params={"kind": "console"}); h = C.TOP + G
    for i, x in enumerate((-0.880, 0.880)): P("living/table_lamp", on="sofa_console", at=(x, 0, h), rot=-30, id=f"lamp_loft_{i + 1}", params={"kind": "column", "group": ACC})
    P("study/book_row", on="sofa_console", at=(-0.420, -0.105, h), rot=0, id="console_books", params={"ns": [[103, 108, 114]]}); P("living/vessel", on="sofa_console", at=(0.300, 0, h), rot=0, id="console_bowl", params={"kind": "dish", "glaze": "liv_ceramic_black"})
    for i, x in enumerate((-0.560, 0.300)): P("study/book_row", on="sofa_console", at=(x, -0.105, C.LOW + G), rot=0, id=f"console_books_{i + 2}", params={"ns": [[[106, 117, 120, 123], [129, 131, 100]][i]]})

    # two pillows at the ends of the sofa, at rest between seat and back (build/t/detail_loft/settle.py: the lowest place that touches nothing by more than 1 mm)
    for i, (x, y, z, r, sd) in enumerate(((-0.850, 0.345, 0.6757, (66, 0, 3), 0), (0.900, 0.352, 0.6862, (70, 0, -4), 2))): P("living/pillow", on="sofa_loft", at=(x, y, z), rot=r, id=f"loft_pillow_{i + 1}", params={"kind": "green", "size": [0.48, 0.48], "chop": 0.02}, seed=sd)

def bar(ctx):
    """Bar: stone splash with a ledge for the glasses, four bottles, bucket and shaker, the tray with the decanter; glasses in the open shelves. Local places: middle of the counter, the wall at y = +0.340."""
    P = ctx.place; b = hl.load_asset(B); D = hl.load_asset("fine/g_decanter"); H = 0.9300 + G; P(B, at=(7.600, N, Z + 0.9300), rot=0, id="bar_back", params={"kind": "back"}); q = lambda x, y, z, k, id, **p: P(B, on="loft_bar", at=(x, y, z), rot=(37 * len(id)) % 90, id=id, params={"kind": k, **p})
    zl = 0.9300 + b.LEDGE + G; yl = 0.340 - 0.012 - 0.047
    for i in range(4): q(-0.760 + 0.100 * i, yl, zl, "rocks", f"bar_rocks_{i + 1}"); q(0.440 + 0.100 * i, yl, zl, "rocks", f"bar_rocks_{i + 5}")          # tumblers only: a wine glass would reach the slope
    for i, n in enumerate((0, 1, 2, 3)): P(B, on="loft_bar", at=(-0.790 + 0.100 * i, 0.165, H), rot=0, id=f"bar_bottle_{i + 1}", params={"kind": "bottle", "n": n})
    q(0.560, 0.080, H, "ice", "bar_ice"); q(0.750, 0.085, H, "shaker", "bar_shaker")
    P("fine/g_decanter", on="loft_bar", at=(-0.020, 0.080, H), rot=0, id="bar_tray", params={"kind": "tray"}); t = D.TRAY; P("fine/g_decanter", on="bar_tray", at=(0.0, 0.070, t), id="bar_decanter", params={"kind": "decanter"}); P("fine/g_decanter", on="bar_tray", at=(0.0, 0.070, t + D.NECK + 0.0008), rot=11, id="bar_stopper", params={"kind": "stopper"})
    for i, (x, y) in enumerate(((-0.075, -0.045), (0.075, -0.045))): P(B, on="bar_tray", at=(x, y, t + G), rot=30 * i, id=f"bar_tray_glass_{i + 1}", params={"kind": "rocks"})
    for r, (z, k, n) in enumerate(((0.6390, "rocks", 4), (0.3790, "stem", 4))):
        for i in range(n): P(B, on="loft_bar", at=(-0.180 + 0.105 * i, -0.030, z + G), rot=20 * i, id=f"bar_shelf_{k}_{i + 1}", params={"kind": k})
    P("study/book_row", on="loft_bar", at=(-0.150, -0.150, 0.1090 + G), rot=0, id="bar_books", params={"ns": [[102, 111, 118]]})
    P("loft/popcorn_cart", at=(9.260, 9.440, Z), rot=0, id="popcorn_cart")

def place(ctx): fixed(ctx); cupboards(ctx); seats(ctx); bar(ctx); inside(ctx)
