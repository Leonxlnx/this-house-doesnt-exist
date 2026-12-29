"""Game room under the roof (interior x 0.10-12.94, y 2.06-9.74, floor 6.49, knee walls 1.277 high, flat ceiling 2.60 above the floor between y 3.65 and 8.15).
Pool table in the middle of the western half with a cue length of free floor all round, its lamp above it. West gable: dart cabinet (throw line at x 2.52) and cue rack south of the window, foosball table under the window, arcade machine north of it with the
high scores beside it. Eastern half: sofa with its back to the pool table, low table and rug, 100 inch screen on the east gable over a media bench, projector on the ceiling behind the sofa's front edge. Bar with the drinks fridge at the north knee wall.
World metres; rot about +Z, assets face -Y at rot 0 (90 = faces +X, -90 = faces -X). Loose things stand 0.5 mm above their support. Small things: f3_loft_parts."""
Z, W, E, S, N, CEIL = 6.49, 0.10, 12.94, 2.06, 9.74, 9.09
G = 0.0005
RUG = 0.0085                                            # thickness of the rug in front of the sofa (small.py has the same number)
POOL = (5.600, 6.300)                                   # middle of the table, long side along X
# a game of eight ball that was interrupted with six balls left, played with the solver of the app (cook/lanes/D/life_kid_loft/game.mjs, game 9), then brought to rest in the real physics (cook/lanes/C/loft.md): ball, x, y, z above the floor, turned
BALLS = [(0, 0.5047, 0.3335, 0.7749, (165.8, -69.3, 53)), (2, -1.0249, -0.0619, 0.7749, (25.1, 43.9, 63.2)), (8, -0.9707, 0.3912, 0.7749, (-9.8, 41, 23.3)), (14, -0.7791, 0.2622, 0.7749, (-78.3, 41.2, 105)), (4, -1.0857, 0.4272, 0.7749, (-50.6, 61.8, -174.7)), (15, 0.6476, -0.0372, 0.7749, (50.8, 42.5, -54)),
         (1, -1.1812, -0.5914, 0.5334, (13.6, 21.8, 72.4)), (3, 1.1084, 0.5827, 0.5364, (-102.8, 45.2, -14.2)), (5, -1.1412, -0.5498, 0.5334, (-3.1, -43.3, -122.5)), (6, -1.1271, -0.6112, 0.5335, (139.9, -4.8, 66.7)), (7, 1.1148, -0.6069, 0.5284, (120.4, -1.8, -4.2)), (9, 1.1653, 0.6126, 0.5365, (77.3, -44.6, 20.5)),
         (10, 1.1619, 0.5551, 0.5362, (-75.6, -59.6, 114.9)), (11, 1.1643, -0.5557, 0.5283, (144.6, 18.7, -56.3)), (12, -1.1697, 0.5967, 0.5245, (-60, -24, 24)), (13, 1.1689, -0.6090, 0.5485, (177.9, 13.2, -138.7))]
CUES = [(x, -0.0396, 0.9994, (0, -89.1, 90)) for x in (0.0, 0.1100, 0.2200)]          # in the frame of the rack: cue_pose() of loft/cue_rack, straight in cup and notch

def games(ctx):
    x, y = POOL; ctx.place("loft/pool_table", at=(x, y, Z), rot=0, id="pool_table"); ctx.place("loft/pool_lamp", at=(x, y, CEIL), rot=0, id="pool_lamp")
    for n, a, b, h, r in BALLS: ctx.place("loft/pool_ball", at=(x + a, y + b, Z + h), rot=r, id=f"pool_ball_{n}", params={"n": n})
    ctx.place("loft/cue", at=(x + 0.359, y - 0.202, Z + 0.7434), rot=(0, 0.2, 163.1), id="cue_table"); ctx.place("loft/chalk", at=(x + 0.420, y - 0.655, Z + 0.7867), rot=22, id="chalk_table"); ctx.place("loft/ball_triangle", at=(x - 0.340, y + 0.120, Z + G), rot=26, id="ball_triangle")
    # cue rack: the first cup stays empty, that cue leans on the wall north of the window
    ctx.place("loft/cue_rack", at=(W, 2.720, Z), rot=90, id="cue_rack"); [ctx.place("loft/cue", on="cue_rack", at=c[:3], rot=c[3], id=f"rack_cue_{i + 1}", params={"look": i % 2}, seed=i + 1) for i, c in enumerate(CUES)]; ctx.place("loft/chalk", on="cue_rack", at=(-0.060, -0.036, 0.6768), rot=15, id="chalk_rack", seed=2)
    
    # darts: cabinet open, three red ones in the board (20, 5 and 1: the usual), three green ones on the bar
    ctx.place("loft/throw_line", at=(W + 0.0425 + 2.370 - 0.0060, 3.690, Z + G / 2), rot=90, id="throw_line_brass")
    ctx.place("loft/dart_board", at=(W, 3.690, Z), rot=90, id="dart_cabinet", open={"left door": 1.0, "right door": 1.0})
    for i, (a, b, t) in enumerate(((0.012, 1.848, 4), (-0.052, 1.832, -7), (0.047, 1.795, 2))): ctx.place("loft/dart", on="dart_cabinet", at=(a, -0.109, b), rot=(0, -3 + 0.6 * i, 90 + t), id=f"dart_red_{i + 1}", params={"look": 0, "stuck": True}, seed=i)
    # foosball under the window, the ball waits in the cup of the red side
    ctx.place("loft/foosball_table", at=(1.620, 5.900, Z), rot=90, id="foosball"); ctx.place("loft/foosball_ball", on="foosball", at=(0.737, 0, 0.6754), rot=30, id="foosball_ball")
    # arcade machine, the quarters stand on it, the stool is turned away, the high scores hang on their nail
    ctx.place("loft/arcade_cabinet", at=(W + 0.440, 8.670, Z), rot=90, id="arcade"); ctx.place("loft/quarter_cup", on="arcade", at=(0.190, -0.130, 1.7685), rot=20, id="quarter_cup"); ctx.place("kitchen/counter_stool", at=(1.760, 8.240, Z + G), rot=205, id="arcade_stool", seed=2); ctx.place("loft/score_note", at=(W + 0.0004, 8.020, Z + 1.6215), rot=90, id="score_note")

def film(ctx):
    ctx.place("loft/projector_screen", at=(E, 5.850, Z), rot=-90, id="projector_screen"); ctx.place("loft/projector", at=(9.560, 5.768, CEIL), rot=90, id="projector"); ctx.place("loft/media_bench", at=(E - 0.232, 5.850, Z), rot=-90, id="media_bench")
    # calm loop rug below the front feet of the sofa, everything on it stands RUG higher
    ctx.place("living/rug", at=(11.040, 5.950, Z), rot=0, id="loft_rug", params={"kind": "dining", "size": [2.80, 3.30]}, seed=3); ctx.place("living/coffee_table", at=(10.880, 5.540, Z + RUG), rot=14, id="low_table", seed=5); ctx.place("loft/projector_remote", at=(10.720, 5.290, Z + RUG + 0.3798), rot=-90, id="projector_remote")
    ctx.place("loft/sofa_sectional", at=(9.710, 6.100, Z), rot=90, id="sofa_loft", params={"rug": RUG}); ctx.place("loft/bean_bag", at=(12.020, 8.200, Z + G), rot=26, id="bean_bag_blue", params={"look": 0}); ctx.place("loft/bean_bag", at=(10.980, 8.180, Z + G), rot=40, id="bean_bag_rust", params={"look": 1}, seed=1)

def bar(ctx):
    ctx.place("loft/bar_cabinet", at=(7.600, N - 0.030 - 0.310, Z), rot=0, id="loft_bar"); ctx.place("loft/bar_fridge", on="loft_bar", at=(-0.610, 0.020, 0), rot=0, id="bar_fridge"); j = lambda *k: __import__("hl").stable("loft", *k) / 999 - 0.5
    def rowed(asset, kinds, shelf, xs, ys, **q):
        for i, k in enumerate(kinds): x, y = xs[i % len(xs)], ys[i // len(xs)]; ctx.place(asset, on="bar_fridge", at=(x + 0.006 * j(shelf, i), y + 0.008 * j(shelf, i, 1), shelf + G), rot=40 * j(shelf, i, 2), id=f"fridge_{k}_{round(shelf * 100)}_{i}", params={"kind": k, **q}, seed=i)
    a, b, c = 0.1226, 0.3796, 0.5846; rowed("food/pack_bottle", ["beer"] * 4, a, [-0.186, -0.110, 0.030, 0.106], [-0.160, -0.080]); rowed("food/pack_soda", ["rill_lime", "rill_lime", "rill_orange", "rill_lemon", "rill_lemon"], b, [-0.200, -0.132, 0.040, 0.108], [-0.165, -0.092]); rowed("food/pack_soda", ["lemonade", "lemonade", "rootbeer", "rootbeer"], c, [-0.190, 0.034, 0.112], [-0.160, -0.080])

def layout(ctx): games(ctx); film(ctx); bar(ctx)
