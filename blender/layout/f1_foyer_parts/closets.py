"""The cupboard under the stairs: coats, suitcases, the vacuum for downstairs, and what has no other place. World metres, floor z 0. Arranged so that one can get in: the door
(blender/shell/stairs.py, _cupboard) swings outwards now, and EVERYTHING STANDS OR HANGS AT THE WALLS. Free from the door to y 2.53: the whole width on the floor, x 8.57 to 9.24 between the coats and the east wall.
Inside x 8.27-9.34, y 2.04-3.76, ceiling 1.7492 + (y - 2.04) * 0.6702. Of the shell: the shelf at the back (y 2.04-2.42, upper side z 1.319), the high shelf along the west wall (x 8.27-8.57, y 2.50-3.735, upper
side z PEG_TOP) and below it a rail with two pegs for coats (axis z PEG_Z, y PEGS, from x 8.289 to 8.583, as thick as a closet rod)."""
import math
import hl
C = "closet/"; X0, X1, Y0, Y1 = 8.270, 9.340, 2.040, 3.760; AIR = 0.0005
PEG_Z, TOP, PEGS, BACK = 1.700, 1.960, (2.800, 3.440), 1.319          # the same numbers as PEG_Z, PEG_TOP, PEGS in blender/shell/stairs.py
ceil = lambda y: 1.7492 + (y - Y0) * 0.6702

def place(ctx):
    P = lambda asset, x, y, z, rot=0, id=None, seed=None, open=None, **p: ctx.place(asset, at=(x, y, z + AIR), rot=rot, id="cl_" + id, params=p or None, seed=seed, open=open)
    ctx.place("mud/gd_hall", at=(8.940, 3.150, round(ceil(3.150), 4)), rot=180, id="cl_push_light", params={"kind": "light", "tilt": round(math.degrees(math.atan(0.6702)), 2)})          # in the middle of the slope: the puck below the high shelf (until 28 Dec) burned the shoulders of the coats 20 cm under it and left the rest black. Goes on with the door (app/src/behaviors/door_light.js)
    coats(ctx); high_shelf(P); back_shelf(P); floor(P); walls(ctx, P)

def coats(ctx):
    """Two on each peg, from the wall outwards; they look into the room. Neighbours never differ by more than 3 degrees, more would push the sleeves through each other."""
    N, G = hl.load_asset(C + "hall_coat"), hl.load_asset(C + "garment").PACK
    for y, row in ((PEGS[0], [("coat_3", "garment", {"kind": "coat", "mat": "bed_wool_camel"}, G["coat"], 6, 1.0), ("coat_2", "hall_coat", {"kind": "puffer", "look": "orange"}, N.PACK["puffer"], 5, -0.8)]),
                   (PEGS[1], [("coat_1", "garment", {"kind": "coat", "mat": "bed_wool_navy", "wood": "walnut"}, G["coat"], 3, -0.6), ("vest", "hall_coat", {"kind": "vest"}, N.PACK["vest"], 7, 1.2)])):
        x = X0 + 0.021
        for i, (id, a, p, t, s, r) in enumerate(row): x += t / 2 + 0.007; ctx.place(C + a, at=(x + N.BACK.get(p["kind"], 0) / 2, y + (0.0015, -0.0015)[i], PEG_Z), rot=90 + r, id="cl_" + id, params=p, seed=s); x += t / 2

def high_shelf(P):
    """The sleeping bag, three games for a rainy Sunday, a woollen hat on them, tennis balls."""
    P(C + "hall_case", 8.418, 3.500, TOP, 91, "sleeping_bag", 1, kind="sleep"); z = TOP
    for i, (kind, art, h, dy, r) in enumerate((("board_game", 1, 0.0545, 0, 90.4), ("puzzle_box", 0, 0.0522, 0.006, 89.2), ("puzzle_box", 1, 0.0515, -0.004, 90.8))): P("small/games", 8.4200, 3.025 + dy, z, r, f"game_{i}", i + 3, kind=kind, art=art); z += h + 0.0012
    P(C + "hall_more", 8.418, 3.030, z, 84, "hat_orange", 1, kind="beanie", tone="orange", pom=False, n=1); P(C + "hall_sport", 8.400, 2.735, TOP, 25, "tennis_balls", kind="can")
    P("small/battery", 8.515, 2.660, TOP, 12, "battery_dead_0", 1, kind="aaa"); P("small/battery", 8.520, 2.625, TOP, -71, "battery_dead_1", 2, kind="aaa", n=1)

def back_shelf(P):
    """The deep one at the end: bulbs, bags for the vacuum above the vacuum, the box with the photographs and two albums."""
    P(C + "hall_paper", 8.440, 2.200, BACK, 184, "vacuum_bags", kind="vacbags"); P("small/light_bulbs", 8.7435, 2.190, BACK, 178, "bulbs", 4, kind="box", left=2); P("small/light_bulbs", 8.640, 2.330, BACK, 121, "bulb_dead", 1, kind="bulb", n=2)
    P("garage/gd_store", 9.105, 2.235, BACK, 180, "box_photos", 5, kind="box", label="photos", metal="@metal_brass_aged"); z = BACK + 0.2215; A = hl.load_asset(C + "hall_album").SIZE
    P(C + "hall_album", 9.100, 2.262, z, 180, "album_red", 1, kind="album", n=0); z += A[0][2] + 0.0012; P(C + "hall_album", 9.096, 2.268, z, 181.5, "album_green", 2, kind="album", n=1)
    P(C + "hall_album", 8.808, 2.375, BACK, 196, "photo_0", 1, kind="photo", n=3)

def floor(P):
    """Below the shelf at the end, side by side: the vacuum, the big suitcase (the small ones travel in it), grandfather's. In front of them there is nothing on the floor. From untidiness 4 on: what fell out of pockets."""
    P("small/vacuum", 8.4650, 2.3300, 0, 172, "vac", 7, colour="blue")          # footprint there: x -0.164 to 0.176, y -0.26 to 0.19
    P(C + "hall_case", 8.9000, 2.2300, 0, 180, "case_big", 3, kind="shell", size="l", look="teal", tag="name"); P(C + "hall_case", 9.2350, 2.3000, 0, 270.4, "case_old", 2, kind="old")
    K = C + "hall_more"; P(C + "hall_xmas", 8.430, 3.120, 0, 87, "lights", 2, kind="lights"); P(K, 8.360, 3.440, 0, 118, "mitten", 3, kind="mitten", tone="orange"); P("small/balls", 9.285, 3.060, 0, 40, "tennis_ball", 3, kind="tennis"); P(C + "hall_wrap", 9.240, 2.660, 0, 15, "bow", 3, kind="bow", look="red")
    P(C + "hall_album", 8.660, 2.690, 0, 23, "photo_1", 2, kind="photo", n=0); P("small/coins", 8.716, 3.531, 0, 200, "penny", 2, kind="penny"); P("small/toiletries", 8.782, 3.402, 0, 60, "hair_tie_stairs", 4, kind="hair_tie", color=1)

def walls(ctx, P):
    """East wall, flat things only: the winter coat of the dog on its hook, wrapping paper and ribbon on their board (7 cm deep), the wreath above all heads."""
    ctx.place("mud/gd_hall", at=(X1, 3.405, 1.480), rot=-90, id="cl_wraps", params={"kind": "wraps"})
    ctx.place("small/wall_things", at=(X1, 2.860, 1.690), rot=(0, -0.6, -90), id="cl_hook_dog", params={"kind": "hook", "n": 1}); ctx.place(C + "hall_more", at=(X1 - 0.0525, 2.860, 1.7170), rot=-91.0, id="cl_dog_coat", params={"kind": "dogcoat"}, seed=1)
    ctx.place(C + "hall_xmas", at=(X1, 3.440, 2.520), rot=-90, id="cl_nail_wreath", params={"kind": "nail"}); ctx.place(C + "hall_xmas", at=(X1 - 0.0005, 3.440, 2.520), rot=-90, id="cl_wreath", params={"kind": "wreath", "state": "hang"}, seed=2)
    used(ctx)

def used(ctx):
    """What twenty years of coats and cases leave on the walls: rubbed paint, a web where the ceiling comes down, lint in the corners. One node (small/traces); the marks lie 0.3 mm over their wall. From untidiness 4 on."""
    s = hl.load_asset("small/traces").Sheet("f1_foyer", (8.700, 3.400, 0.0)); W, E = (1, 0, 0), (-1, 0, 0); F = lambda cell, p, n, roll=0.0, k=1.0, **kw: s.face(cell, p, n, roll, k, **kw)
    F("scuff_wall", (X0, 3.270, 0.330), W, -8, 0.6, flip=True); F("shoe_b", (X0, 3.560, 0.360), W, 31); F("scuff_chair", (X1, 3.420, 0.930), E, -3, 0.9); F("base_a", (X0 + 0.015, 3.420, 0.066), W, 1); F("base_b", (X1 - 0.015, 3.160, 0.058), E, -2)
    F("lint", (8.312, 3.560, 0), (0, 0, 1), 40); F("lint", (9.296, 3.690, 0), (0, 0, 1), 165, 0.8); F("shoe_c", (8.840, 3.480, 0), (0, 0, 1), 78, 0.9)
    s.web((X0 + 0.002, Y0 + 0.002, ceil(Y0) - 0.003), (1, 0.10, 0.0), (0.05, 0.35, -1), 0.22); s.strand((X1 - 0.002, 3.600, ceil(3.600) - 0.010), (X1 - 0.060, 3.752, ceil(3.752) - 0.060), 0.02)
    s.place(ctx, id="cl_traces")
