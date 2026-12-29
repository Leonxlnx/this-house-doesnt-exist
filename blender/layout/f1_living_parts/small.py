"""The living room on a Saturday afternoon, everybody has just left for a quarter of an hour (lane D, dress_living; story: cook/FAMILY.md f1_living).
World metres. Three places tell who was here: Nora with her bracelet at the round table, Theo with track and a tipped tub of bricks on the south-east corner of the rug, Jess with laptop and knitting at the two chairs.
Things lie in heaps by use, not spread out: play things and popcorn at the sofa side of the table, mug on the magazines, the rest of the table is empty.
Free on purpose: the way along the south wall, between sofa and table, from the table to the fire, along the windows. Rest tested with cook/lanes/D/tools_dress (settle.sh f1_living after EVERY change here)."""
import json, math, os, random

E, RUG = 0.0005, 0.0122                                              # E: things that do not float by themselves. RUG: where feet and toys stand in the pile
# Kept out for a tidy room. These are not built any more; take a name out and it is back
GONE = ("ls_cardigan", "ls_blanket", "ls_cord_sofa", "ls_cord_laptop", "ls_charger", "ls_laptop", "ls_book_open", "ls_glasses", "ls_remote_tuner", "ls_rope", "ls_tennis", "ls_mug", "ls_coaster", "ls_car_sill", "ls_glass_sill", "ls_plane",
        "ls_tealight_0", "ls_tealight_1", "ls_frame_2", "ls_petals", "ls_hydrangea", "ls_matches", "ls_disc", "ls_film_a0", "ls_film_a1", "ls_film_a2", "ls_film_b0", "ls_film_b1", "ls_junk_0", "ls_junk_1", "ls_junk_2", "ls_junk_3", "ls_junk_4", "ls_mail", "ls_mail_top", "ls_yarn")

def settled(ctx, file):
    """ctx.place, but a thing that has not been moved since the physics settled it (cook/lanes/D/tools_dress/keep.mjs, small_rest.json) starts in exactly that pose: nothing drops or turns when the room appears."""
    f = os.path.join(os.path.dirname(os.path.abspath(file)), "small_rest.json"); rest = json.load(open(f)) if os.path.exists(f) and not getattr(ctx, "no_rest", False) else {}
    def P(asset, at, rot, id, on=None, fresh=False, **k):
        if id in GONE: return None
                                              # fresh: on a seat cushion that gives way things start just above it, a pose kept in the pressed state is kicked out again
        r = None if fresh else rest.get(id); r3 = rot if isinstance(rot, (tuple, list)) else (0, 0, rot)
        if r and r["on"] == on and all(abs(a - b) < 2e-5 for a, b in zip([*at, *r3], [*r["was"][0], *r["was"][1]])): at, rot = tuple(r["at"]), tuple(r["rot"])
        return ctx.place(asset, tuple(at), rot, id=id, on=on, **{a: b for a, b in k.items() if b is not None})
    return P

def bricks(F, T, yaw):
    """Theo tipped the tub over: 24 bricks are still in it, 36 lie in a heap before its mouth, 14 went further, fewer and fewer. Heights are only a start: the physics lets them fall on each other (small_rest.json)."""
    r = random.Random(41); a = math.radians(yaw); ax, sd = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a)); at = lambda s, o: (T[0] + ax[0] * s + sd[0] * o, T[1] + ax[1] * s + sd[1] * o); done = []; n = 0
    S = [(4, 2), (4, 2), (4, 2), (2, 2), (2, 2), (3, 2), (6, 2), (2, 1), (4, 1), (1, 1)]; C = ["brickred", "brickyellow", "brickblue", "brickgreen", "brickwhite", "brickgrey", "brickorange", "brickred", "brickblue", "brickwhite"]
    for zone, many, s0, s1, w in ((0, 24, -0.060, 0.085, 0.052), (1, 36, 0.108, 0.262, 0.088), (2, 14, 0.262, 0.560, 0.190)):
        for i in range(many):
            nx, ny = r.choice(S); low = r.random() < 0.18
            for _ in range(60):
                q = r.random(); s, o = s0 + (s1 - s0) * q ** (1.0 if zone == 0 else 1.35), r.gauss(0, 0.42) * w * (1 if zone == 0 else 0.75 + 1.1 * q); x, y = at(s, o); over = sum(math.dist((x, y), d) < 0.030 for d in done)
                if over <= (0 if zone == 2 else 4) and (zone or abs(o) < 0.050): break
            done.append((x, y)); lie = r.choice((0, 180)) if low else r.choice((0, 0, 180, 90)); z = {0: 0.0, 180: 0.0124 if not low else 0.0060, 90: 0.0086}[lie]
            F("small/family_play", round(x, 4), round(y, 4), (lie, 0, round(r.uniform(0, 360))), f"ls_brick_{n}", RUG + 0.0005 + z + (0.0062 if zone == 0 else 0) + 0.0185 * over, kind="brick", nx=nx, ny=ny, color=r.choice(C), low=low); n += 1

def place(ctx):
    P = settled(ctx, __file__)
    def F(asset, x, y, yaw, id, z=RUG, seed=None, scale=None, open=None, fresh=False, **p): return P(asset, (x, y, z), yaw, id=id, params=p or None, seed=seed, scale=scale, open=open, fresh=fresh)

    # ================================================================ coffee table, round, radius 0.55. Its own frame: +x to the fire, +y to the chairs, the sofa is at -x; top 0.3806
    T = 0.3806; on = lambda a, x, y, yaw, id, z=0.0, seed=None, **p: P(a, (x, y, T + z), yaw, id=id, on="coffee_table", params=p or None, seed=seed)
    on("kitchenware/mug", 0.236, -0.176, 152, "ls_mug", 0.0166, kind="studio", glaze="blue", content="tea", level=0.45)        # gone cold, on the cover of the magazine
    on("small/coasters", 0.417, -0.052, 17, "ls_coaster", kind="cork", n=1)                                                   # a hand beside it, unused
    # last night: popcorn and one more round of the game. Both pads, the battery cover and the empty cells in one heap at the sofa side
    on("kitchenware/bowl", -0.292, -0.036, 60, "ls_bowl", kind="cereal", glaze="white"); on("small/family_things", -0.292, -0.036, 10, "ls_popcorn", 0.0085, kind="popcorn_heap")
    for i, (x, y) in enumerate(((-0.306, -0.048), (-0.281, -0.044), (-0.298, -0.023), (-0.276, -0.020))): on("small/family_things", x, y, 77 * i + 20, f"ls_corn_{i}", 0.0400, seed=i, kind="popcorn")      # loose ones on the heap
    for i, (x, y) in enumerate(((-0.199, -0.072), (-0.212, -0.104), (-0.398, -0.029), (-0.186, 0.001))): on("small/family_things", x, y, 50 * i, f"ls_corn_t{i}", seed=i + 1, kind="popcorn")
    on("small/gamepad", -0.226, 0.262, 38, "ls_pad_black", E, n=1); on("small/gamepad", -0.176, 0.318, 171, "ls_pad_white", 0.046, n=0)
    on("small/family_things", -0.338, 0.246, 112, "ls_battery_lid", kind="battery_lid"); on("small/battery", -0.322, 0.300, 63, "ls_aa_0", E, kind="aa", n=0); on("small/battery", -0.300, 0.327, 84, "ls_aa_1", E, kind="aa", n=0)
    # Nora sat on the rug: the threads hang over the edge, tape and scissors where her hand was
    a = 287; on("small/family_things", round(0.547 * math.cos(math.radians(a)), 5), round(0.547 * math.sin(math.radians(a)), 5), a + 90, "ls_strings", kind="strings")
    on("small/scissors", 0.036, -0.452, 203, "ls_scissors", E, n=1); on("small/tape", 0.262, -0.424, 40, "ls_washi_0", E, kind="washi", n=0); on("small/tape", 0.281, -0.410, 10, "ls_washi_1", 0.0170, kind="washi", n=2)

    # ================================================================ sofa: seat 0.456, free between the two pairs of pillows and along the front edge
    S = 0.456
    F("study/book", 12.005, 7.512, 99, "ls_book_open", S + E, fresh=True, n=35, pose="open"); F("small/glasses", 12.018, 7.483, (36.4, 0.5, 118.5), "ls_glasses", S + 0.0175, fresh=True, kind="reading", n=0, state="folded")
    F("living/remote", 11.828, 7.640, 38, "ls_remote_tuner", S + 0.021); F("small/toiletries", 12.148, 7.752, 33, "ls_claw_clip", S + E, fresh=True, kind="claw_clip", color=0); F("small/family_play", 12.160, 6.985, 27, "ls_brick_sofa", S + 0.010, fresh=True, kind="brick", nx=4, ny=2, color="brickgreen")
    F("small/family_things", 11.334, 8.062, 91.2, "ls_cardigan", 0.737, kind="cardigan_sofa")                                    # Jess was cold this morning
    F("small/blanket", 12.585, 8.700, 96, "ls_blanket", kind="heap", color=1, scale=0.86)                                        # slid off the arm, she never noticed
    P("small/charger", (12.24, 6.93, RUG), 0, id="ls_cord_sofa", params={"kind": "cord", "points": [[-0.10, 0.02, 0.003], [0, 0, 0.003], [0.115, 0.035, 0.003], [0.185, 0.130, 0.003], [0.130, 0.225, 0.003], [0.170, 0.330, 0.003], [0.265, 0.372, 0.003]]})
    F("small/toiletries", 11.742, 6.182, 140, "ls_cream", 0.520, kind="hand_cream", art=1); F("small/toiletries", 11.560, 5.965, 0, "ls_hair_tie", 0.520, kind="hair_tie", n=1, color=3)

    # ================================================================ Theo: the tub fell over, the digger clears the heap, the train waits because the track came apart
    tub, ty = (14.425, 6.930), -50; F("small/family_play", *tub, ty, "ls_tub", kind="tub", color="teal"); bricks(F, tub, ty)
    for i, (x, y, yaw, sd) in enumerate(((13.985, 6.905, 18, 3), (14.310, 6.455, 131, 7), (13.745, 6.930, 77, 12))): F("small/family_play", x, y, yaw, f"ls_stuck_{i}", seed=sd, kind="stuck", n=(3, 2, 2)[i])
    F("small/family_things", 13.872, 6.722, 46, "ls_excavator", kind="excavator", turn=28)
    cx, cy, R = 14.085, 6.330, 0.182; at = lambda d, r=R: (round(cx + r * math.cos(math.radians(d)), 4), round(cy + r * math.sin(math.radians(d)), 4))
    F("small/family_play", at(100)[0] + 0.047, at(100)[1] + 0.012, 117, "ls_track_0", kind="track", seed=1)                    # broken off, one can see the peg
    for i, d in enumerate((145, 190)): F("small/family_play", *at(d), d, f"ls_track_{i + 1}", kind="track", seed=i + 2, dark=i == 1)
    e, d = at(212.5), math.radians(212.5); u = (-math.sin(d), math.cos(d)); go = lambda s, o=0.0: (round(e[0] + u[0] * s + u[1] * o, 4), round(e[1] + u[1] * s - u[0] * o, 4))
    F("small/family_play", *go(0.072), 212.5, "ls_track_3", kind="track", shape="straight", seed=4); F("small/family_play", *go(0.216), 212.5, "ls_track_4", kind="track", shape="straight", seed=5)
    F("small/family_play", 13.905, 6.055, (0, 0, 97), "ls_track_loose", RUG + 0.013, kind="track", shape="straight", seed=6, dark=True); F("small/family_play", 13.868, 6.052, 30, "ls_brick_under", kind="brick", nx=2, ny=2, color="brickorange", low=True)
    F("small/family_things", *go(0.196), 212.5, "ls_bridge", kind="bridge")
    F("small/family_play", *at(150), 150, "ls_engine", RUG + 0.0118, kind="engine"); F("small/family_things", *at(176), 176, "ls_wagon", RUG + 0.0118, kind="wagon", color=1); F("small/family_things", 14.106, 6.560, (0, 90, 64), "ls_wagon_tipped", RUG + 0.0175, kind="wagon", color=2)
    F("small/toys", 13.612, 6.418, 247, "ls_car_0", kind="car", model=1, color=0); F("small/toys", 13.417, 7.334, 71, "ls_car_table", kind="car", model=0, color=2); F("small/toys", 15.246, 7.108, 166, "ls_car_hearth", 0.0240, kind="car", model=3, color=1)
    F("small/toys", 15.268, 8.092, -107, "ls_drawing", 0.0240, kind="drawing", art=2); F("small/toys", 15.312, 7.900, 63, "ls_crayon_box", 0.0240, kind="crayon_box"); F("small/toys", 15.190, 7.842, 200, "ls_crayons", 0.0240, kind="crayons", n=4, seed=3)      # smooth stone, one can draw on it
    F("small/family_soft", 14.418, 7.708, 57, "ls_sock", kind="sock", seed=1)
    F("small/family_things", 13.392, 6.985, 70, "ls_thread_0", kind="thread", seed=1); F("small/family_things", 12.905, 7.118, 0, "ls_corn_r0", kind="popcorn", seed=2)      # both right below the edge of the table

    # ================================================================ a cushion on the rug in front of the fire: somebody lay here with a film
    F("small/family_soft", 14.262, 8.560, 24, "ls_pillow_floor", kind="cushion", cover="green", seed=3)
    F("small/tablet", 14.012, 8.432, 109, "ls_tablet", 0.112, kind="bare", n=1); F("small/headphones", 13.908, 8.655, 214, "ls_headphones", RUG + E, n=0)

    # ================================================================ the two chairs. Seat about 0.41, side table 0.551
    F("small/laptop", 11.948, 9.965, 104, "ls_laptop", E, n=0)                                                                                                         # shut, charging, where nobody steps on it
    P("small/charger", (10.058, 11.700, 0.40), 0, id="ls_charger", params={"kind": "brick", "drop": 0.392})
    P("small/charger", (10.058, 11.693, 0), 0, id="ls_cord_laptop", params={"kind": "cord", "points": [[0, 0, 0.012], [0.004, -0.030, 0.003], [0.060, -0.190, 0.003], [0.290, -0.335, 0.003], [0.780, -0.395, 0.003], [1.240, -0.520, 0.003], [1.520, -0.860, 0.003], [1.590, -1.230, 0.003], [1.690, -1.480, 0.003], [1.770, -1.560, 0.0055]]})
    F("small/yarn", 14.222, 9.822, 196, "ls_knitting", 0.424, kind="knitting"); F("small/yarn", 13.744, 10.052, 40, "ls_yarn", 0.0, kind="ball", color=1)
    F("kitchenware/glass", 13.458, 10.306, 0, "ls_glass", 0.5595, kind="tumbler", content="water", level=0.22)

    # ================================================================ Biscuit: bed in the sun of the east window, his things where he let go of them
    F("small/dog_things", 15.492, 10.128, -96, "ls_dog_bed", 0.0, kind="bed"); F("small/dog_things", 15.452, 10.172, 35, "ls_bone", 0.062, kind="bone"); F("small/dog_things", 13.702, 9.182, 118, "ls_rope", kind="rope"); F("small/balls", 14.842, 10.262, 0, "ls_tennis", 0.0, kind="tennis")
    for i, (x, y) in enumerate(((14.982, 10.842), (15.108, 11.302), (15.334, 10.702), (14.871, 11.115))): F("small/family_things", x, y, 83 * i + 20, f"ls_leaf_{i}", 0.0, kind="leaf", seed=i)

    # ================================================================ beside the way in: Theo's shoes, kicked off on the run. The wall is at y 4.86, the opening ends at x 11.10
    F("small/shoes", 11.560, 5.128, 212, "ls_shoes_theo", 0.0, seed=2, kind="sneakers", size=0.62, color=0)

    # ================================================================ mantel (1.265, 0.20 deep) below the television (its lower edge at 1.421): nothing higher than 11 cm there. Faces the room at -90
    M = 1.265
    F("small/family_things", 15.392, 6.948, -97, "ls_clock", M, scale=0.76, kind="clock"); F("small/fire_things", 15.352, 7.088, 20, "ls_candle", M, kind="jar_candle", level=0.35); F("small/fire_things", 15.398, 7.206, -20, "ls_matches", M, kind="matches")
    F("small/dried_flowers", 15.362, 7.560, 183, "ls_hydrangea", M, kind="bunch"); P("small/family_play", (15.334, 7.455, M), 80, id="ls_petals", params={"kind": "petals", "n": 13}, seed=2)
    F("small/photo_frame", 15.398, 8.186, -90, "ls_frame_0", M, kind="stand", size=0, art=1, frame=0); F("small/photo_frame", 15.340, 8.290, -78, "ls_frame_1", M, kind="stand", size=0, art=3, frame=2); F("small/photo_frame", 15.404, 8.262, 71, "ls_frame_2", M, kind="stand", size=0, art=1, frame=1)

    # ================================================================ built-ins (top 0.80) and the shelf under the console (0.181): films, one disc without its box, games that were pushed in with a foot
    B = 0.800
    for i, (dx, yaw, n) in enumerate(((0, 3, 0), (0.006, -5, 2), (-0.010, 9, 1))): F("small/inside_misc", 15.650 + dx, 6.158, yaw, f"ls_film_a{i}", B + 0.0152 * i, kind="film", n=n)
    for i, (dx, yaw, n) in enumerate(((0, -8, 3), (0.012, 14, 1))): F("small/inside_misc", 15.642 + dx, 5.665, yaw, f"ls_film_b{i}", B + 0.0152 * i, kind="film", n=n, seed=1)
    F("small/inside_misc", 15.645, 6.150, 0, "ls_disc", B + 0.0462, kind="disc", n=1)
    F("small/games", 15.672, 8.985, -86, "ls_game_0", B, kind="board_game", art=0); F("small/games", 15.640, 9.012, -61, "ls_cards", B + 0.0712, kind="cards")
    F("small/games", 13.560, 5.062, 184, "ls_game_1", 0.181, kind="board_game", art=1); F("small/games", 13.585, 5.082, 171, "ls_puzzle", 0.2368, kind="puzzle_box", art=0); F("small/games", 14.120, 5.075, 95, "ls_game_2", 0.181, kind="board_game", art=2)
    # what came with the post and out of the school bag lies under the lamp until somebody reads it
    F("small/mail", 13.448, 5.048, 188, "ls_mail", B, kind="stack"); F("small/mail", 13.462, 5.100, 151, "ls_mail_top", B + 0.016, kind="envelope", n=4)
    # the bowl on the console collects what has no place
    for i, (a_, dx, dy, z, yaw, p) in enumerate((("balls", 0.030, 0.012, 0.050, 0, dict(kind="bouncy", color=1)), ("toiletries", -0.035, 0.020, 0.045, 30, dict(kind="lip_balm")), ("toys", -0.010, -0.040, 0.013, 100, dict(kind="crayons", n=1)), ("toiletries", 0.010, 0.045, 0.0135, 0, dict(kind="hair_tie", n=1, color=1)), ("key", -0.050, -0.020, 0.060, 200, dict(n=1)))): F("small/" + a_, 13.730 + dx, 5.039 + dy, yaw, f"ls_junk_{i}", B + z, **p)
    # window sills: 0.495 in the north, 0.695 in the east
    F("small/toys", 12.884, 11.709, 97, "ls_car_sill", 0.495, kind="car", model=2, color=3); F("kitchenware/glass", 13.362, 11.712, 0, "ls_glass_sill", 0.4955, kind="tumbler"); F("small/toys", 11.985, 11.700, 84, "ls_plane", 0.495, kind="paper_plane")
    F("small/fire_things", 15.908, 10.292, 0, "ls_tealight_0", 0.695, kind="tealight"); F("small/fire_things", 15.916, 10.351, 0, "ls_tealight_1", 0.695, kind="tealight", burnt=0.8)
