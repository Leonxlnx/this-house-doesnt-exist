"""The small things outside, our lot (lane D, outside_small): chalk and scooter on the driveway, Dave's sawhorses on the lawn, toys, the corner where Jess was weeding, bird bath, string lights over the patio. World metres.
Heights and slopes: blender/assets/small/out_place.py. Saturday, July 11, about four: cook/FAMILY.md. Kept free for topic yard (cook/lanes/C/yard.md): table, grill, loungers, fire pit circle 2.4 m round 8.20, 19.50, swings, pool, hoop x 22.6 to 23.6, tools at the garage up to x 20.6, the way from the patio door.
The collider of the driveway is flat across at the height of its crown while the concrete sheds 6 mm to each side: loose things stay within 1.7 m of x 19.6 (2.2 mm), stones and gravel at the edge are fixed.
DISCS = [x, y, radius] of what stands or lies in the grass: meant for lawn_field in site.py of this folder, so that no blade grows through it."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "small"))
if PACK not in sys.path: sys.path.insert(0, PACK)
import out_place as O

INK = O.INK
FEEDER = (8.35, 22.35, -28); BATH = (18.35, 23.70); HORSES = ((3.40, -3.70, 2.5), (3.44, -4.60, -3.0)); BAG = (19.10, 14.80, 205)
POSTS = ((4.70, 16.83), (15.22, 16.78))
DISCS = [[18.35, 23.70, 0.17], [8.35, 22.35, 0.05], [8.58, 22.23, 0.34], [4.70, 16.83, 0.08], [15.22, 16.78, 0.08], [19.78, 13.28, 0.17], [20.46, 13.02, 0.17], [20.22, 13.74, 0.05], [19.96, 12.70, 0.13], *[[x, y, 0.045] for x, y in ((4.74, -5.35), (4.74, -7.55), (4.74, -9.70), (6.88, -6.40), (6.88, -8.70))]]          # only of what is still there: fit.json leaves the rest out (26 Dec). All others: cook/snapshots/dress_up

def drive(p):
    P = p.put
    # Nora's bridge with all of them and the dog, the hopscotch to nine beside it, games that were finished, games that were not
    P("out_chalk", "drive", 18.15, -6.55, -3, "chalk_picture", 0, INK, kind="draw", what="picture"); x, y, a = 21.25, -7.35, 2.0; P("out_chalk", "drive", x, y, a, "chalk_hopscotch", 0, INK, kind="draw", what="hopscotch", joints=O.joints(x, y, a, 0.95, [-8.05]))
    P("out_chalk", "drive", 18.90, -4.10, 16, "chalk_tictactoe", 0, INK, kind="draw", what="tictactoe"); P("out_chalk", "drive", 20.35, -9.70, -8, "chalk_rainbow", 0, INK, kind="draw", what="rainbow"); P("out_chalk", "drive", 17.62, -9.25, 6, "chalk_names", 0, INK, kind="draw", what="names")
    P("out_chalk", "drive", 19.33, -7.04, 24, "chalk_dust", 0, INK + 0.0005, kind="draw", what="dust")
    for i, (c, l, x, y, r) in enumerate((("pink", 0.045, 19.415, -6.960, 14), ("yellow", 0.062, 19.300, -6.215, -21), ("blue", 0.031, 20.560, -6.020, 171))): P("out_chalk", "drive", x, y, r, "stub_" + c, 3 + i, kind="stub", colour=c, length=l)          # along the fall of the drive, else they roll away
    P("out_scooter", "drive", 17.96, -3.06, 24, "scooter", 0, side="right"); P("out_toys", "drive", 18.72, -2.42, 152, "helmet", 0, kind="helmet", colour="red_faded")
    # what grows, crawls and rolls about by itself
    for i, (x, y, r, l, n, t) in enumerate(((20.90, -5.00, 0, 1.30, 9, 0.060), (17.45, -8.05, 180, 1.00, 6, 0.045), (19.60, -9.05, 90, 0.90, 5, 0.050), (19.60, -1.15, 90, 0.60, 4, 0.070))): P("out_bits", "drive", x, y, r, f"weeds{i}", 11 + i, -0.001, kind="weeds", length=l, n=n, tall=t)
    P("out_bits", "drive", 19.60, -4.30, 90, "ants", 2, 0.0004, kind="ants", length=0.90); P("out_toys", "drive", 19.80, -4.21, 63, "sharpener", 0, kind="sharpener")          # Theo's, for math. Nobody knows
    P("out_bits", "drive", 16.90, -7.15, -90, "grit0", 4, kind="grit", w=1.10, n=30); P("out_bits", "drive", 22.30, -1.30, 90, "grit1", 5, kind="grit", w=0.80, n=21)
    for i, (x, y, s, t, r) in enumerate(((18.02, -5.02, 0.046, 0, 33), (17.92, -7.86, 0.031, 1, 201), (21.12, -2.21, 0.038, 0, 118), (20.13, -3.37, 0.022, 1, 77), (18.77, -10.46, 0.027, 0, 290))): P("out_bits", "drive", x, y, r, f"stone{i}", 21 + i, kind="stone", size=s, tone=t)
    P("out_bits", "drive", 17.20, -1.20, 40, "dropping0", 1, 0.0034, kind="dropping")

def games(p):
    """What else the two of them did in front of the house since breakfast: Theo traced by Nora, free throws against Dad, a scooter race, water balloons, ants under Mark's reading glass."""
    P = p.put; M = lambda what, x, y, a, id: P("out_chalk", "drive", x, y, a, id, 0, INK, kind="draw", what=what)
    M("outline", 21.15, -4.205, 7, "chalk_theo"); M("hands", 18.52, -7.64, -11, "chalk_hands"); M("score", 21.94, -5.42, -4, "chalk_score"); M("start", 20.52, -0.70, -2, "chalk_start")          # none of them crosses a joint (x 19.6, y -1.95, -5.0, -8.05); the outline ends at y -3.415, because the drive gets steeper at -3.4 and a flat picture over that edge would hover 8 mm
    P("out_more", "drive", 19.73, -6.60, 17, "chalk_box", 0, kind="chalk_box"); P("out_chalk", "drive", 19.97, -6.33, 9, "stub_green", 7, kind="stub", colour="green", length=0.052); P("out_chalk", "drive", 20.47, -8.68, -13, "stub_blue1", 8, kind="stub", colour="blue", length=0.088)
    P("out_more", "drive", 19.87, -4.54, 57, "magnifier", 0, kind="magnifier"); P("out_more", "drive", 18.55, -1.10, 22, "jump_rope", 0, kind="rope"); P("clothes", "drive", 18.27, -1.72, 131, "cap", 2, kind="cap", color=0); P("drink_bottles", "drive", 19.03, -5.42, 40, "bottle", 0, kind="steel", color=0); P("out_more", "drive", 19.39, -6.53, 30, "hair_tie", 0, kind="hair_tie", colour="mint")
    P("out_more", "drive", 19.12, -9.70, 94, "skid", 0, INK - 0.0004, kind="skid"); P("out_more", "drive", 17.72, -4.52, 0, "leaf_prints0", 3, INK - 0.0006, kind="prints", n=7, w=1.0, d=0.86); P("out_more", "drive", 21.86, -10.30, 15, "scraps0", 1, 0.0012, kind="bits", n=12, w=0.8, d=0.9)
    # beside the steps, which end at y -2.995: Theo's sticks (he sorts them by length; every one is bent its own way, the turns make them nearly parallel with 10 to 40 mm of air), stones of the camp; the one with the sky went for a walk
    for i, (x, y, r, l, q) in enumerate(((5.060, -3.40, 81, 0.62, 0.0105), (5.150, -3.45, 71, 0.55, 0.0080), (5.215, -3.38, 89, 0.41, 0.0090), (5.285, -3.50, 104, 0.36, 0.0065), (5.375, -3.31, 65, 0.27, 0.0075))): P("out_more", "path", x, y, r, f"stick{i}", i, kind="stick", length=l, r=q)
    for i, (w, x, y, r) in enumerate((("ladybug", 6.46, -3.18, 160), ("bee", 6.37, -3.32, -35), ("sky", 5.15, -4.66, 81))): P("out_more", "path", x, y, r, f"rock_{w}", i, kind="rock", look=w)
    P("out_more", "path", 5.86, -4.36, 0, "leaf_prints1", 5, INK - 0.0006, kind="prints", n=5, w=1.1, d=1.0); P("out_more", "path", 6.06, -8.95, 70, "scraps1", 2, 0.0012, kind="bits", n=8, w=0.7, d=0.6)
    P("out_more", "lawn", 7.42, -8.62, 200, "balloon0", 0, kind="balloon", colour="blue"); P("out_more", "lawn", 9.15, -9.85, -5, "sign_otter", 0, flat=True, kind="sign", what="otter", lean=(1.5, -3.0)); P("out_more", "lawn", 12.35, -7.35, 35, "plane", 0, kind="plane"); P("fasteners", "lawn", 3.92, -4.62, 0, "lost_screws", 6, kind="screws", n=3, r=0.045)

def walk(p):
    """Front walk: the second paper of today in its bag, sun lights on both sides that nobody ever put straight, weeds at the edge."""
    P = p.put; P("out_bits", "path", 5.55, -7.90, 62, "paper", 0, kind="sleeve")
    for i, (x, y, r, l) in enumerate(((4.74, -5.35, 10, (0, 0)), (4.74, -7.55, 95, (0, 0)), (4.74, -9.70, 200, (0, 0)), (6.88, -6.40, 31, (0, 0)), (6.88, -8.70, 260, (0, 0)))): P("outside/fixtures", "lawn", x, y, r, f"solar{i}", 0, flat=True, kind="path_light")          # 27 Dec: bronze path lights instead of the sun lights on sticks, at the same places
    for i, (x, y, r, a) in enumerate(((1.30, -1.88, 190, 66), (1.98, -1.83, 146, 64))): P("outside/fixtures", "lawn", x, y, r, f"spot{i}", 0, 0.045, flat=True, kind="spot", lean=a)          # in the bed under the study window: they wash the front gable
    P("out_bits", "path", 5.012, -6.25, 90, "weeds_walk0", 31, -0.006, kind="weeds", length=1.20, n=8, tall=0.055); P("out_bits", "path", 6.590, -9.40, -90, "weeds_walk1", 32, -0.006, kind="weeds", length=0.80, n=5, tall=0.050)

def horses(p):
    """Mark cuts the last boards of the porch step here: pencil line and a cut begun, the saw where he let go of it, coffee of two o'clock, Theo's gloves. The lawn falls 2.1 degrees to the street, horses, boards and all on them lean with it."""
    for i, (x, y, r) in enumerate(HORSES): p.put("out_horse", "lawn", x, y, r, f"horse{i}", i, kind="horse", tone=i)
    def on(asset, x, y, h, r, id, seed=0, **k): q = O.above("lawn", x, y, h); return p.at(asset, *q, O.tilt("lawn", x, y, r), id, seed, **k)
    T, B = 0.6805, 0.7064          # top of the beams (0.680 + 0.5 mm of rest), top of the boards
    on("out_horse", 3.30, -4.10, T, 1.5, "board0", 0, kind="board", length=1.42); on("out_horse", 3.50, -4.00, T, -2.0, "board1", 1, kind="board", length=1.42, cut=True)
    on("kitchenware/mug", 3.315, -3.620, B, 128, "mug", 3, kind="classic", print="mug_county", content="coffee", level=0.28, used=True); on("out_horse", 3.425, -3.915, B, 86, "rule", 0, kind="rule"); on("out_horse", 3.300, -4.440, B, 88, "saw", 0, kind="saw")
    on("small/gloves", 3.505, -4.430, B, 27, "kid_gloves", 2, size_=0.72, kind="work")
    p.put("out_horse", "lawn", 3.78, -3.14, 37, "offcut", 0, kind="offcut", length=0.19); p.put("extension_cord", "lawn", 2.50, -4.50, 12, "cord", 4, kind="heap", colour="orange", length=7.0)
    p.put("out_bits", "turf", 3.86, -3.50, -6, "sawdust0", 0, 0.010, kind="sawdust")          # the wind comes from the west

def play(p):
    """Toys on the lawn and the patio, a ball in the porch bed. Balls in the bed lie on a small support, the mulch has no collider of its own."""
    P = p.put; soil = lambda x, y: O.height("lawn", x, y) + 0.055
    for i, (n, x, y, w) in enumerate((("football", 11.98, -4.46, 0.34), ("basketball", 8.66, -4.21, 0.26))): p.at("out_bits", x, y, soil(x, y), 40 * i, f"pad{i}", 41 + i, kind="pad", w=w, d=w)
    p.at("out_toys", 11.98, -4.46, soil(11.98, -4.46), 163, "football", 0, kind="football"); p.at("small/balls", 8.66, -4.21, soil(8.66, -4.21), 71, "basketball", 0, kind="basketball")
    P("out_toys", "lawn", 18.25, 20.45, 77, "frisbee", 0, kind="frisbee"); P("out_toys", "patio", 10.14, 16.20, 40, "squirt", 0, kind="squirt"); P("out_toys", "patio", 11.35, 16.26, 210, "chewed", 1, kind="chewed"); P("out_toys", "lawn", 12.90, 17.60, 15, "squeaky", 0, kind="squeaky")
    P("out_toys", "patio", 14.55, 12.47, 24, "bubbles", 0, kind="bubbles"); P("out_toys", "patio", 14.31, 12.59, 70, "bubble_lid", 0, kind="bubble_lid"); P("out_toys", "patio", 14.67, 12.74, 118, "bubble_wand", 0, kind="bubble_wand"); P("out_bits", "patio", 14.62, 12.66, 66, "bubble_wet", 0, 0.0022, kind="wet")
    P("out_garden", "patio", 13.02, 16.29, 25, "candle", 0, kind="candle"); P("out_bits", "patio", 12.83, 16.20, 0, "rust_ring", 0, 0.0022, kind="rust_ring"); P("out_bits", "patio", 9.36, 16.40, 190, "dropping1", 2, 0.0022, kind="dropping"); P("out_bits", "patio", 12.70, 16.535, 180, "weeds_patio", 33, -0.004, kind="weeds", length=0.90, n=6, tall=0.045)
    # the old lawn chair in front of the maple, turned to the swings (its front is -Y, so 96 degrees looks east), the small cooler at its right hand, what is left of the ice beside it
    P("out_patio", "lawn", 4.35, 20.55, 96, "chair", 0, kind="chair"); P("out_patio", "lawn", 4.51, 19.94, 71, "cooler", 0, kind="cooler"); P("out_patio", "turf", 4.83, 19.79, 0, "ice", 3, 0.002, kind="ice", n=3)

def weeding(p):
    """East of the stepping stones Jess repots what the storm of Tuesday broke, and stopped in the middle of it. Her second pair of gloves; the trowel is gone (it lies in the foyer)."""
    P = p.put; x, y, a = BAG; P("out_garden", "lawn", x, y, a, "soil_bag", 0, kind="soil_bag"); dx, dy = O.turn(a, 0.0, -0.200); P("out_garden", "turf", x + dx, y + dy, a, "soil_heap", 1, kind="soil_heap")          # runs out of the mouth of the bag
    P("out_garden", "lawn", 19.35, 15.42, 35, "pot_broken", 0, kind="pot_broken")
    for n, (x, y, r) in enumerate(((19.505, 15.245, 80), (19.205, 15.600, 214), (19.480, 15.655, 331))): P("out_garden", "lawn", x, y, r, f"shard{n}", n, kind="shard", n=n)
    P("out_garden", "lawn", 19.64, 15.47, 12, "root_ball", 0, kind="root_ball"); P("garden_things", "lawn", 19.86, 15.04, 143, "pots", 2, kind="pot_stack", n=3)
    P("out_garden", "lawn", 18.72, 16.15, 70, "pail", 0, kind="pail"); P("out_garden", "lawn", 18.455, 16.545, 20, "weed0", 0, kind="weed", n=0); P("out_garden", "lawn", 19.050, 15.905, 156, "weed1", 1, kind="weed", n=1); P("out_garden", "lawn", 18.800, 16.500, 251, "weed2", 0, kind="weed", n=0)
    P("out_garden", "lawn", 18.52, 15.72, 47, "secateurs", 0, kind="secateurs"); P("gloves", "lawn", 19.14, 16.42, 118, "garden_gloves", 4, kind="garden")
    P("out_garden", "lawn", 19.40, 14.05, 0, "tomato_cage", 0, flat=True, kind="tomato_cage", lean=(4.0, -8.0))

def pots(p):
    """Two of the three tomatoes live in black pots, the cage of the third stands empty beside the earth. The first two are ripe."""
    P = p.put; P("out_more", "lawn", 19.78, 13.28, 0, "tomato0", 1, kind="tomato", fruit=2); P("out_more", "lawn", 20.46, 13.02, 100, "tomato1", 4, kind="tomato", fruit=1); P("garden_things", "lawn", 19.96, 12.70, 118, "can_green", 1, kind="watering_can", n=1); P("out_more", "lawn", 20.22, 13.74, -20, "rain_gauge", 0, flat=True, kind="gauge", lean=(2.0, 4.0))
    for i, (x, y, r, q, a) in enumerate(((20.02, 14.42, 70, 0.055, {"fallen": True}), (20.17, 14.63, 15, 0.048, {"soil": True}), (20.10, 15.48, 214, 0.075, {"fallen": True}))): P("out_more", "lawn", x, y, r, f"nursery{i}", i, kind="nursery_pot", r=q, **a)
    P("out_more", "lawn", 19.66, 16.02, 12, "kneeler", 0, kind="kneeler")

def wet(p):
    """On the patio: bare feet from the pool to the door, drying on the way; Biscuit came the same way from his hole and was not wiped. Both stay in the free way x 6.5 to 9.1."""
    P = p.put; F, D = [], []
    for i in range(10): t = i / 9; s = -1 if i % 2 else 1; F.append([round(0.24 - 0.46 * t + 0.03 * math.sin(i * 2.1) + s * 0.055, 3), round(1.90 - 0.415 * i + 0.02 * math.sin(i * 3.7), 3), round(180 - 7 + s * 7 + 5 * math.sin(i), 1), min(2, i // 3), "l" if s > 0 else "r"])          # stride 41 cm; walking to -Y the left foot is at +X, toes turned out
    for i in range(15): s = -1 if i % 2 else 1; D.append([round(-0.32 + 0.045 * i + 0.05 * math.sin(i * 0.9) + s * 0.062, 3), round(2.00 - 0.285 * i + 0.012 * math.sin(i * 2.9), 3), round(180 + 8 + 6 * math.sin(i * 1.7), 1), 0 if i < 5 else 1, ""])
    P("out_more", "patio", 8.86, 14.45, 0, "wet_feet", 0, 0.0026, kind="steps", what="foot", P=F); P("out_more", "patio", 7.35, 14.40, 0, "paw_prints", 0, 0.0028, kind="steps", what="paw", P=D)
    P("out_more", "patio", 10.72, 16.36, 148, "flipflop0", 0, kind="flipflop", side=1); P("out_more", "patio", 10.93, 16.04, 33, "flipflop1", 1, kind="flipflop", side=-1, over=True); P("out_more", "patio", 12.12, 16.02, 10, "scraps2", 4, 0.0012, kind="bits", n=9, w=0.7, d=0.5); P("out_more", "patio", 9.24, 15.93, 75, "crown0", 0, kind="crown", up=True)
    P("dog_things", "patio", 9.34, 12.17, 25, "water_bowl", 2, kind="bowl", fill=2); P("out_more", "patio", 9.40, 11.985, -90, "snail", 0, kind="snail"); P("out_more", "patio", 9.625, 11.985, 0, "snail_trail", 0, 0.0024, kind="trail")          # along the foot of the wall behind the water of the dog

def lost(p):
    """Carried off, thrown too far, forgotten. The dog had the sock, the bone and the excavator."""
    P = p.put; P("family_things", "lawn", 25.93, 23.24, 140, "excavator", 0, kind="excavator", turn=-35); P("dog_things", "lawn", 24.72, 23.18, 64, "bone", 1, kind="bone"); P("shoes", "lawn", 23.85, 21.30, 205, "sock", 3, kind="socks", color=3, single=True); P("balls", "lawn", 28.25, 20.55, 0, "tennis", 1, kind="tennis"); P("balls", "lawn", -3.35, 4.55, 48, "soccer", 0, kind="soccer")
    P("out_more", "lawn", 15.10, 18.72, 95, "balloon1", 1, kind="balloon", colour="orange"); P("out_more", "lawn", 4.86, 20.98, 0, "crown1", 1, kind="crown"); P("out_more", "lawn", 11.62, 19.42, 128, "pouch", 0, kind="pouch")
    P("out_more", "lawn", 23.42, 1.72, 84, "leaf_bag", 0, kind="leaf_bag")          # beside the bins, about 10 cm off the garage wall
    z = O.height("turf", *POSTS[1]); p.at("out_more", POSTS[1][0] + 0.006, POSTS[1][1] - 0.0438, z + 1.22, (0, 13, 0), "cicada", 0, kind="husk")          # face of the post 44.5 mm before its middle; it leans 0.5 degrees about its middle at 1.33 m, that is 0.9 mm here

def birds(p):
    x, y, a = FEEDER; h = 1.98; z = O.height("turf", x, y); dx, dy = O.turn(a, 0.262, 0.0); p.at("out_garden", x, y, z, a, "feeder_pole", 0, kind="feeder_pole", h=h); p.at("out_garden", x + dx, y + dy, z + h - 0.113, a + 90, "feeder", 0, kind="feeder"); p.at("out_bits", x + dx, y + dy, O.height("turf", x + dx, y + dy) + 0.004, 17, "seed", 0, kind="seed", r=0.36)
    x, y = BATH; z = O.height("lawn", x, y); p.at("out_garden", x, y, z, 11, "bath_foot", 0, kind="bath_foot"); p.at("out_garden", x, y, z + 0.5125, 64, "bath_basin", 0, kind="bath_basin")          # 0.5125 = BATH_H: the socket of the basin sits on the pin of the foot
    p.put("out_bits", "lawn", 18.74, 23.31, 200, "feather", 0, kind="feather")

def lights(p):
    """String lights over the patio: hook in the wall, post, post, hook in the wall, down to the outlet beside the window. One bulb has been dead since May."""
    H = 2.75; wall = 11.912; A = (4.20, wall, 2.72); E = (15.56, wall, 2.78); zs = [O.height("turf", x, y) for x, y in POSTS]
    for i, ((x, y), z) in enumerate(zip(POSTS, zs)): p.at("out_patio", x, y, z, 0, f"post{i}", i, kind="post", h=H)
    for i, ((x, y), z) in enumerate(zip(POSTS, zs)): p.at("outside/fixtures", x, y, z, 0, f"post_dress{i}", i, kind="post_dress", h=H)          # cedar sleeve at the foot, black cap
    hook = [(x, y - 0.068, z + H - 0.0469) for (x, y), z in zip(POSTS, zs)]; rel = lambda q: [round(q[i] - A[i], 4) for i in range(3)]          # cord 5.4 mm thick in the bottom of the hook
    down = [(15.560, wall, 2.40), (15.470, wall, 1.20), (15.432, wall + 0.001, 0.430), (15.408, 11.926, 0.330), (15.366, 11.950, 0.318), (15.350, 11.956, 0.366)]          # up into the notch of the cover (exterior.py: x 15.35, y 11.944 to 11.970, z 0.358)
    p.at("out_patio", *A, 0, "string", 2, kind="string", pts=[rel(q) for q in (A, *hook, E)], sag=[0.22, 0.42, 0.22], step=0.62, dead=13, tail=[rel(q) for q in down])

def rest(p):
    """What the dog and the weather did, and the can for ash and bird seed at the back door of the garage (between the tools of topic yard and the stoop) with its lid bent since somebody stood on it."""
    P = p.put; p.at("out_bits", 25.30, 23.50, O.height("turf", 25.30, 23.50) + 0.004, 14, "dog_hole", 0, kind="hole"); P("out_bits", "lawn", 27.40, 19.20, 128, "branch", 1, kind="branch")
    P("out_garden", "lawn", 20.95, 8.80, 200, "can", 0, kind="can"); P("out_garden", "lawn", 21.02, 9.32, 55, "can_lid", 0, kind="can_lid")
    for i, (x, y, l) in enumerate(((23.50, -9.20, (6, -3)), (23.56, -6.10, (-4, 9)), (23.52, -1.55, (2, 3)))): P("out_utility", "lawn", x, y, 80 + 70 * i, f"flag_gas{i}", i, flat=True, kind="flag", what="gas", lean=l)          # the gas company marked the pipe on Thursday
    P("out_utility", "lawn", 27.75, -10.70, 15, "flag_comm", 5, flat=True, kind="flag", what="comm", lean=(-3, -7)); P("out_utility", "turf", 27.55, -10.35, 4, "pedestal", 0, flat=True, kind="pedestal")

def place(ctx):
    p = O.Out(ctx, "os_y")
    for part in (drive, games, walk, horses, play, wet, weeding, pots, birds, lights, rest, lost): part(p)
