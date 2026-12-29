"""The store cupboard of the back hall (lane D, part closets, cook/lanes/D/closets.md): white, 124 x 34 x 198 cm, on the west wall opposite the laundry. World metres, floor z 0.
There is no closet in this wall (spec/house.json), so it is furniture: y 3.06-4.30, back 28 mm off the wall (shoe moulding), front at x 9.83. The walkway of the hall begins at x 9.95; the doors, 62 cm each, swing over it as doors do.
Everything inside is placed in the frame of the cupboard and turned with it: x runs to the north (left door = south = negative), y to the wall, z over the floor. On a shelf y stays between -0.137 and 0.160; left x -0.602 to -0.009, right 0.009 to 0.602. Heights from shelves(), size() and the drawings of the things."""
import math
import hl
C = "closet/"; S = "small/"; K = C + "hall_more"; PX, PY, YAW = 9.658, 3.680, 90; AIR = 0.0005

def place(ctx):
    def P(asset, x, y, z, rot, id, seed=None, open=None, tilt=0.0, lift=AIR, **p): ctx.place(asset, at=(PX - y, PY + x, z + lift), rot=(tilt, 0, YAW + rot), id="cl_" + id, params=p or None, seed=seed, open=open)
    ctx.place(C + "hall_press", at=(PX, PY, 0), rot=YAW, id="cl_store_cupboard", params={"kind": "store"}, seed=2)          # shut (STYLE.md: no open doors and drawers)
    M = hl.load_asset(C + "hall_press"); L = [s[0] for s in M.shelves("store")]; left(P, L[:5]); right(P, L[5:]); on_top(P, M.CASE["store"][2]); outside(ctx, M.CASE["store"][0])

def left(P, z):
    """From below: power cuts and bulbs; PAPER GOODS; BALLS ETC; PICNIC; what nobody could give a name."""
    P(S + "power_strip", -0.430, 0.062, z[0], 9, "power_strip", 3, n=0, loose=True); P(S + "flashlight", -0.158, -0.074, z[0], 17, "lantern", 4, kind="lantern"); P(S + "light_bulbs", -0.083, 0.060, z[0], -12, "bulbs_hall", 5, kind="sleeve"); P(S + "light_bulbs", -0.076, -0.080, z[0], 63, "bulb_hall", 6, kind="bulb", n=0)
    P(S + "fire_things", -0.548, -0.106, z[0], 13, "matches_store", 5, kind="matches", open=0.35); P(S + "fire_things", -0.300, -0.112, z[0], 82, "lighter", 2, kind="lighter", color=2)          # for the lantern candle; the list "POWER OUT?" is taped inside the left door
    H = C + "hall_paper"; P(H, -0.522, 0.082, z[1], 40, "kitchen_roll_0", 1, kind="mopsy", n=0); P(H, -0.379, 0.068, z[1], 205, "kitchen_roll_1", 2, kind="mopsy", n=0); P(H, -0.496, -0.072, z[1], 118, "kitchen_roll_2", 3, kind="mopsy", n=1)          # one is half used: it came back from the porch
    P(S + "tissues", -0.217, 0.086, z[1], 4, "tissues_0", 2, kind="cube", art=0, low=True); P(S + "tissues", -0.076, 0.072, z[1], -9, "tissues_1", 3, kind="cube", art=1, low=True)
    P(H, -0.348, -0.071, z[1], 77, "spare_roll_0", 5, kind="roll", n=0); P(H, -0.171, -0.066, z[1], 201, "spare_roll_1", 6, kind="roll", n=2); P(S + "out_toys", -0.062, -0.080, z[1], 20, "bubbles", 4, kind="bubbles"); P(S + "laundry_bits", -0.262, -0.092, z[1], 79, "clothes_peg", 3, kind="clothes_peg", n=0)
    P(S + "balls", -0.480, 0.030, z[2], 0, "ball_play", 3, kind="play", color=1); P(C + "hall_sport", -0.336, 0.106, z[2], 50, "can_of_balls", 2, kind="can"); P(S + "balls", -0.295, -0.040, z[2], 0, "ball_baseball", 5, kind="baseball"); P(S + "out_toys", -0.146, 0.060, z[2], -21, "football", 2, kind="football"); P(S + "out_toys", -0.110, -0.070, z[2], 70, "dog_ball", 4, kind="squeaky"); P(S + "balls", -0.212, -0.098, z[2], 0, "ball_pingpong", 6, kind="pingpong", color=0)
    P(S + "inside_linen", -0.402, 0.0135, z[3], 4, "tablecloth", 4, kind="tablecloth"); P(S + "balls", -0.046, -0.072, z[3], 0, "ball_bouncy", 2, kind="bouncy", color=2); P(S + "drink_bottles", -0.058, 0.062, z[3], 30, "picnic_bottle", 3, kind="steel", color=1); P(C + "hall_bits", -0.408, -0.073, z[3] + 0.0436, 3, "candles_picnic", 7, kind="candles")
    P(S + "inside_wraps", -0.486, 0.072, z[3] + 0.0436, -2, "napkins", 3, kind="napkins"); P(K, -0.158, 0.026, z[3], 4, "picnic_cups", 2, kind="cups", n=7)
    P(C + "hall_bits", -0.445, -0.015, z[4], -5, "sewing_basket", 3, kind="sewing"); P(C + "hall_bits", -0.232, 0.076, z[4], 25, "button_jar", 2, kind="buttons"); P(S + "games", -0.110, 0.050, z[4], 12, "playing_cards", 3, kind="cards"); P(S + "battery", -0.036, 0.016, z[4], 78, "battery_aa", 2, kind="aa"); P(K, -0.243, -0.080, z[4], 24, "porch_candle", 2, kind="porchcandle"); P(K, -0.150, 0.130, z[4], 38, "bug_spray", 3, kind="spray"); P(K, -0.048, 0.128, z[4], -14, "sunscreen", 1, kind="sunscreen"); P(S + "hand_tools", -0.105, -0.078, z[4], 7, "tape_measure", 2, kind="tape_measure", out=0.0)

def right(P, z):
    """The tall one: camp chairs one before the other, paper bags from the market leaning at the back, the ball of plastic bags. Above: hats and mittens as they were stuffed in in March; the space heater and two beach towels."""
    P(C + "hall_chair", 0.112, 0.082, z[0], 3, "camp_chair_0", 1, kind="camp", look="green"); P(C + "hall_chair", 0.126, -0.062, z[0], -8, "camp_chair_1", 4, kind="camp", look="orange")
    a = 5.0; q = math.radians(a); P(C + "hall_paper", 0.425, 0.159 - 0.0215 * math.cos(q) - 0.340 * math.sin(q), z[0], 1.5, "market_bags", 2, tilt=-a, lift=0.0215 * math.sin(q) + 0.0008, kind="bagstack"); P(C + "hall_bags", 0.428, -0.020, z[0], 171, "bag_of_plastic_bags", 5, kind="floor"); P(S + "household_bits", 0.247, 0.016, z[0], 86, "door_wedge", 2, kind="door_wedge"); P(S + "coins", 0.252, -0.112, z[0], 0, "quarter", 3, kind="quarter")
    P(C + "hall_bits", 0.178, 0.014, z[1], 4, "woollies", 6, kind="woollies"); P(S + "gloves", 0.440, 0.011, z[1], 101, "gloves_work", 3, kind="work")
    P(C + "hall_care", 0.114, 0.036, z[2], -8, "space_heater", 1, kind="heater"); P(C + "hall_linen", 0.412, 0.088, z[2], 2, "beach_towel_0", 2, kind="beach", n=1); P(C + "hall_linen", 0.410, -0.044, z[2], -3, "beach_towel_1", 3, kind="beach", n=0); P(S + "out_toys", 0.404, 0.020, z[2] + 0.1142, 25, "frisbee", 3, kind="frisbee")          # it lies across both rolls

def on_top(P, z):
    """Above eye level: a basket with things for the thrift shop, since Easter, and Theo's puzzle, put there for a day; on it the plates that were left over from the 4th, the jump rope between the two."""
    P(C + "things", -0.330, 0.004, z, 5, "basket_thrift", 1, kind="bin", n=1); P(S + "games", 0.300, 0.010, z, -8, "puzzle_top", 6, kind="puzzle_box", art=0); P(K, 0.292, 0.004, z + 0.0535, 33, "paper_plates", 2, kind="plates", n=11); P(K, 0.034, 0.020, z, 93, "jump_rope", 1, kind="jumprope")

def outside(ctx, w):
    """On the north side of the cupboard, where one passes to the yard: a nail and the fly swatter."""
    y = PY + w / 2; ctx.place(C + "hall_xmas", at=(PX - 0.020, y, 1.640), rot=180, id="cl_nail_swatter", params={"kind": "nail", "long": 0.022}); ctx.place(S + "household_bits", at=(PX - 0.020, y + 0.0120, 1.640), rot=180 + 1.5, id="cl_fly_swatter", params={"kind": "fly_swatter", "hung": True}, seed=2)
