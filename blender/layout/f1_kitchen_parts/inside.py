"""What is in the drawers and cupboards of the kitchen (part "drawers", cook/lanes/D/drawers.md). Boxes and packing: blender/assets/small/inside_kit.py. Check: python blender/assets/small/inside_kit.py f1_kitchen
Runs after appliances and cookware and before packaged and tableware: what they bring stays, stand-ins stay away as soon as their file exists."""
import importlib.util, os, sys
def _kit():
    if "inside_kit" not in sys.modules:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "small", "inside_kit.py"); s = importlib.util.spec_from_file_location("inside_kit", f); m = importlib.util.module_from_spec(s); sys.modules["inside_kit"] = m; s.loader.exec_module(m)
    return sys.modules["inside_kit"]
K = _kit(); I = K.I; ROOM = "f1_kitchen"; STOCK = "kitchen/cabinetry_stock."

PLANS = {"baking": ("cols", ((0.44, (1,)), (0.56, (0.33, 0.33, 0.34)))), "coffee": ("cols", ((0.28, (1,)), (0.24, (1,)), (0.48, (0.5, 0.5))))}
def tray(ctx, on, box, plan, prefix):
    """A bamboo divider (kitchen/organizer.py) that fills the drawer to 3 mm; returns its cells as boxes, as inside_kit.insert does."""
    w, d = round(box.x1 - box.x0 - 0.006, 3), round(box.y1 - box.y0 - 0.006, 3); cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2; K.PLANS[plan] = PLANS[plan]; cells, walls = K.tray_cells(plan, w, d)
    ctx.place("kitchen/organizer", on=on, at=(cx, cy, box.z), rot=0, id=f"in_{prefix}_insert", params={"kind": "tray", "w": w, "d": d, "walls": [[round(v, 5) for v in q] for q in walls]})
    return [K.Box(cx + a, cx + b, cy + c, cy + e, box.z + 0.0005 + K.TRAY["floor"], box.top, box.name + f".{i}") for i, (a, b, c, e) in enumerate(cells)]

def cutlery(ctx):
    """Bamboo insert: forks, knives, spoons, teaspoons, the odd cell. Never ten in line: they slide over each other in a loose pile. All of it stays away when tableware.py brings its own insert."""
    if K.has(ROOM, "tableware"): return
    c = K.insert(ctx, "cab_w3", K.base(0.75, 0), "cutlery", "cut"); U = "inside_utensils."
    if not c: return
    for cell, kind, n in ((0, "knife", 8), (1, "fork", 8), (2, "spoon", 6), (3, "spoon", 4)):
        K.fill(ctx, "cab_w3", c[cell], [I(U + kind, 0.27 + 0.46 * (q % 2) + 0.02 * (q % 3), 0.44 + 0.03 * (q % 4), (0, 180)[q == n - 1] + (2, -3, 4, -1, 3, -4, 1)[q % 7], n=1 if q % 4 == 3 else 0, seed=0) for q in range(n)], f"cut{cell}", seed=cell + 1, share=True)
    K.fill(ctx, "cab_w3", c[5], [I(U + "teaspoon", 0.12 + 0.075 * q, 0.5, (4, -6, 9, 1, -3, 12, 185, 2, -9)[q], n=int(q % 5 == 4), seed=0) for q in range(9)] + [I(U + "spoon", 0.82, 0.5, 88, n=1, seed=0)], "cut5", seed=8, share=True)
    # the cell where everything ends up that is no cutlery
    K.fill(ctx, "cab_w3", c[4], [I(U + "corkscrew", 0.4, 0.22, 12, seed=0), I(U + "bottle_opener", 0.6, 0.72, -14, seed=0), I("inside_wraps.straws", 0.25, 0.5, 4, seed=0), I(U + "chopsticks", 0.8, 0.5, -3, seed=0), I("clips.clip", 0.6, 0.45, None, n=0)], "cut4", seed=4, share=True)
    K.fill(ctx, "cab_w3", c[6], [I(U + "peeler", 0.2, 0.5, 96, seed=0), I("inside_misc.timer", 0.8, 0.55, 20, seed=0), I("inside_wraps.sauce", 0.5, 0.3, 40, n=1), I("inside_wraps.sauce", 0.55, 0.7, 15, n=0)], "cut6", seed=5, share=True)

def utensils(ctx):
    c = K.insert(ctx, "cab_w4", K.base(0.75, 0), "utensils", "ute"); U = "inside_utensils."
    if not c: return
    rows = ([I(U + "turner", 0.20, 0.42, 1.5), I(U + "spoon_wood", 0.52, 0.45, -1.5, n=0), I(U + "spoon_wood", 0.82, 0.40, 1, n=1), I(U + "corkscrew", 0.6, 0.93, 84), I("clips.binder", 0.15, 0.93, 25)],
            [I(U + "ladle", 0.22, 0.45, -1), I(U + "whisk", 0.55, 0.40, 2), I(U + "pastry_brush", 0.86, 0.50, 181, colour="red"), I("clips.band", 0.5, 0.92, 12)],
            [I(U + "can_opener", 0.24, 0.5, 3), I(U + "pizza_wheel", 0.72, 0.5, 182)],
            [I("scissors.", 0.30, 0.5, 89, n=0), I(U + "peeler", 0.80, 0.45, 180), I("clips.clip", 0.9, 0.95, 80)])
    for i, r in enumerate(rows): K.fill(ctx, "cab_w4", c[i], r, f"ute{i}", seed=i + 11, share=True)

def boxes(ctx):
    """Food boxes: more lids than boxes, one lid on a box of another colour. Below: what the dog and the lunch bags need."""
    W = "inside_wraps."
    K.fill(ctx, "cab_w4", K.base(0.75, 1), [I(W + "food_box", 0.16, 0.20, 3, n=0), I(W + "food_box", 0.17, 0.21, -4, n=0, seed=1), I(W + "food_box", 0.16, 0.20, 5, n=2), I(W + "food_box", 0.48, 0.18, -6, n=1), I(W + "food_box", 0.49, 0.19, 3, n=2, seed=1), I(W + "food_box", 0.20, 0.72, 92, n=1, seed=1), I(W + "food_box", 0.52, 0.70, 8, n=0, seed=2, open=True)]
        + [I(W + "food_lid", 0.82 + 0.02 * (q % 2), 0.24 + 0.02 * (q % 3), (88, 95, 83, 101, 79)[q], n=q % 3, seed=q % 2) for q in range(5)] + [I(W + "food_lid", 0.80, 0.80, 24, n=1, seed=2), I(W + "sauce", 0.94, 0.62, 40, n=0)], "fbx", seed=21)
    K.fill(ctx, "cab_w4", K.base(0.75, 2), [I(W + "treats", 0.14, 0.14, 6), I(W + "treats", 0.17, 0.36, -14, seed=1), I("dog_things.bone", 0.12, 0.70, 78), I("inside_misc.waste_bags", 0.26, 0.88, 12), I("drink_bottles.travel_mug", 0.44, 0.16, 30, color=0), I("drink_bottles.travel_mug", 0.60, 0.22, 190, color=2), I("drink_bottles.water", 0.46, 0.40, 0, level=0.0), I(W + "napkins", 0.82, 0.24, 4, n=0), I(W + "napkins", 0.83, 0.25, -9, n=1), I(STOCK + "basket", 0.66, 0.74, 3)], "dog", seed=22)

def cloth(ctx):
    L = "inside_linen."
    K.fill(ctx, "cab_w3", K.base(0.75, 1), [I(L + "towel", 0.20, 0.24, 2, n=0), I(L + "towel", 0.21, 0.23, -4, n=3), I(L + "towel", 0.19, 0.26, 5, n=1), I(L + "towel", 0.21, 0.25, -2, n=4), I(L + "towel", 0.58, 0.24, -3, n=2), I(L + "towel", 0.60, 0.26, 6, n=0, seed=1), I(L + "towel", 0.58, 0.25, 1, n=3, seed=1), I(L + "towel_roll", 0.22, 0.80, 7, n=1), I(L + "towel_roll", 0.50, 0.82, -9, n=0),
        I(L + "potholder", 0.88, 0.25, 12, n=0), I(L + "potholder", 0.86, 0.28, -7, n=2), I(L + "washcloth", 0.86, 0.75, 20, n=0), I(L + "washcloth", 0.87, 0.77, -13, n=2), I("cloths.microfibre", 0.6, 0.6, 30, over=True, size=(0.17, 0.17, 0.03), pose="folded")], "tow", seed=2)
    K.fill(ctx, "cab_w3", K.base(0.75, 2), [I(L + "tablecloth", 0.27, 0.40, 3, n=0), I(L + "tablecloth", 0.28, 0.42, -5, n=1), I(L + "apron", 0.30, 0.44, 8), I(L + "mitt", 0.80, 0.45, -10, n=0), I(L + "mitt", 0.78, 0.50, 24, n=1)], "lin", seed=3)
    K.fill(ctx, "cab_w5", K.base(0.625, 0), [I(L + "napkin", 0.14, 0.22, 4, n=0), I(L + "napkin", 0.15, 0.22, -6, n=0, seed=1), I(L + "napkin", 0.14, 0.24, 9, n=0, seed=2), I(L + "napkin", 0.42, 0.24, -3, n=1), I(L + "napkin", 0.43, 0.23, 5, n=1, seed=1), I("inside_wraps.napkins", 0.80, 0.26, -5, n=1), I("coasters.print", 0.18, 0.72, 11, n=4),
        I("inside_misc.taper", 0.45, 0.74, 3, n=0), I("inside_misc.taper", 0.52, 0.74, -2, n=0, seed=1), I("inside_misc.taper", 0.60, 0.80, 9, n=2), I("inside_misc.tealight", 0.78, 0.62, 0, n=0), I("inside_misc.tealight", 0.88, 0.66, 0, n=1), I("inside_misc.tealight", 0.80, 0.80, 0, n=2), I("fire_things.matches", 0.92, 0.85, 34)], "nap", seed=4)
    K.fill(ctx, "cab_w5", K.base_door(0.625, True), [I(L + "hand_towel", 0.27, 0.32, 3, n=0), I(L + "hand_towel", 0.28, 0.33, -4, n=2), I(L + "hand_towel", 0.27, 0.34, 6, n=3), I("inside_wraps.napkins", 0.80, 0.25, 9, n=0), I("inside_wraps.napkins", 0.81, 0.26, -4, n=2), I("light_bulbs.box", 0.80, 0.72, 13), I("light_bulbs.sleeve", 0.55, 0.85, -20)], "lsh", seed=5)
    K.fill(ctx, "cab_w5", K.base_door(0.625), [I("bags.shopper_flat", 0.45, 0.42, 88, art=0), I("bags.shopper_flat", 0.48, 0.40, 93, art=1), I("inside_wraps.treats", 0.86, 0.84, -12), I("inside_wraps.napkins", 0.42, 0.45, 11, n=1, seed=2)], "lfl", seed=6)

def baking(ctx):
    U, W = "inside_utensils.", "inside_wraps."
    c = tray(ctx, "cab_w1", K.base(0.43, 0), "baking", "bk")          # a divider like the one of the cutlery; loose things of before: cook/snapshots/detail_kitchen
    for q, T in enumerate(([I(U + "measuring_spoons", 0.50, 0.16, 90), I(U + "pastry_brush", 0.30, 0.72, 3, colour="mint")], [I(W + "liners", 0.26, 0.50, 0), I(W + "liners", 0.74, 0.50, 0, seed=1)], [I("inside_misc.birthday", 0.50, 0.50, 0)], [I("inside_misc.timer", 0.50, 0.50, 0)])): K.fill(ctx, "cab_w1", c[q], T, f"bk0{'abcd'[q]}", seed=7 + q, share=True)
    K.fill(ctx, "cab_w1", K.base(0.43, 1), [I(U + "rolling_pin", 0.14, 0.5, 91), I(W + "soda", 0.45, 0.85, 8), I("food/pack_sack.sugar", 0.75, 0.80, -6, opened=True), I("kitchenware/storage_jar.mason", 0.45, 0.50, 0, what="almonds", full=0.35), I(W + "food_box", 0.68, 0.22, 89, n=1, open=False)], "bk1", seed=8)
    K.fill(ctx, "cab_w1", K.base(0.43, 2), [I("inside_linen.apron", 0.5, 0.26, 92), I("inside_linen.mitt", 0.45, 0.70, 78, n=1), I("inside_linen.towel", 0.5, 0.3, 86, n=2), I(W + "roll_box", 0.84, 0.5, 90, n=2)], "bk2", seed=9)

def island(ctx):
    U, W, M = "inside_utensils.", "inside_wraps.", "inside_misc."
    # the junk drawer: 45 things and more, nothing belongs together; two little boxes from an attempt to tidy up
    b = K.island("tools", 0); a, s1 = K.bin(ctx, "island", b, 0.02, 0.98, 0.092, 0.200, 0.046, "jnk_a", "white"); e, s2 = K.bin(ctx, "island", b, 0.355, 0.98, 0.092, 0.140, 0.046, "jnk_b", "sky")
    if a:
        K.fill(ctx, "island", a, [I("battery.aa", 0.4, 0.2, 80, n=0), I("battery.aa", 0.6, 0.35, 95, n=0), I("battery.aa", 0.4, 0.45, 70, n=1), I("battery.aaa", 0.5, 0.6, 100, n=0), I("battery.aaa", 0.45, 0.7, 60, n=1), I("battery.coin", 0.8, 0.1, 0)], "jna", seed=1, share=True)
        K.fill(ctx, "island", e, [I("clips.binder", 0.3, 0.2, 20), I("clips.clip", 0.7, 0.3, None), I("clips.clip", 0.6, 0.5, None, seed=1), I("clips.pin", 0.3, 0.7, None), I("coins.penny", 0.7, 0.8, 0), I("coins.dime", 0.5, 0.85, 0), I(M + "magnet", 0.3, 0.45, 0, n=1), I("key.", 0.5, 0.5, 30, n=0)], "jnb", seed=2, share=True)
        K.fill(ctx, "island", b, [I(W + "menu", 0.76, 0.62, 97), I("scissors.", 0.55, 0.30, 12, n=1), I("tape.clear", 0.88, 0.14, 0), I("tape_rolls.electrical", 0.70, 0.12, 0), I("hand_tools.screwdriver", 0.45, 0.07, 3, n=1), I("hand_tools.screwdriver", 0.2, 0.18, 24, n=2), I("flashlight.metal", 0.62, 0.86, 8), I("fire_things.lighter", 0.10, 0.28, 60), I("pen.stick", 0.52, 0.42, -14, n=0), I("pen.pencil", 0.55, 0.50, 6, n=1),
            I("pen.permanent", 0.2, 0.38, 168, n=0), I("note.pad", 0.60, 0.62, -20), I("clips.band_ball", 0.93, 0.93, 0), I("stationery.glue", 0.85, 0.42, 72), I(M + "super_glue", 0.9, 0.6, 15), I("card.business", 0.30, 0.5, 33, n=1), I("card.loyalty", 0.70, 0.60, 8), I("card.gift", 0.76, 0.52, -31), I("toys.car", 0.08, 0.45, 110, model=1), I("games.dice", 0.35, 0.5, 0, n=1, size=(0.022, 0.022, 0.018)),
            I(M + "felt_pads", 0.5, 0.75, 14), I(M + "magnet", 0.95, 0.30, 0, n=3), I(M + "carabiner", 0.93, 0.75, 40, n=0), I("usb_stick.", 0.4, 0.2, 200, n=1), I("clips.band", 0.6, 0.2, None, seed=1), I("clips.band", 0.3, 0.3, None), I("desk_bits.twist_tie", 0.8, 0.3, None), I("desk_bits.bread_clip", 0.5, 0.55, None), I("desk_bits.bread_clip", 0.75, 0.75, None, seed=1), I("coins.quarter", 0.4, 0.6, 0), I("coins.nickel", 0.85, 0.7, 0), I(M + "ticket", 0.3, 0.44, -22),
            I(W + "sauce", 0.65, 0.35, 75, n=0), I("toiletries.hair_tie", 0.15, 0.35, 0, n=1, color=3), I("stationery.sharpener", 0.95, 0.5, 25), I("inside_medicine.strip", 0.7, 0.66, 52), I("battery.nine", 0.5, 0.75, 10)], "jnk", seed=3, solid=(s1, s2), share=True)
    K.fill(ctx, "island", K.island("tools", 1), [I("battery.pack", 0.18, 0.30, 12), I("flashlight.metal", 0.55, 0.12, 176), I("tape_rolls.masking", 0.82, 0.30, 0), I("tape_rolls.duct", 0.80, 0.72, 0), I("tape.roll", 0.50, 0.42, 0, n=1), I("fire_things.jar_candle", 0.14, 0.82, 0, level=0.35), I(M + "taper", 0.36, 0.80, 82, n=1), I(M + "taper", 0.40, 0.88, 96, n=2), I(M + "tealight", 0.36, 0.60, 0, n=0), I(M + "tealight", 0.48, 0.64, 0, n=1), I("fire_things.matches", 0.30, 0.52, 20), I(M + "string", 0.08, 0.60, 0), I("fasteners.cable_ties", 0.5, 0.2, 8), I("battery.nine", 0.25, 0.7, 70)], "bat", seed=4)
    K.fill(ctx, "island", K.island("tools", 2), [I("hand_tools.hammer", 0.50, 0.14, 4, n=0), I("hand_tools.screwdriver", 0.30, 0.42, 6, n=0), I("hand_tools.screwdriver", 0.75, 0.46, 174, n=3), I("hand_tools.pliers", 0.30, 0.62, -8, n=0), I("hand_tools.pliers", 0.75, 0.68, 190, n=1), I("fasteners.screw_box", 0.12, 0.88, 12), I(M + "padlock", 0.60, 0.90, 40)], "too", seed=5)
    K.fill(ctx, "island", K.island("tools", 3), [I(M + "manual", 0.24, 0.30, 4), I(M + "manual", 0.27, 0.32, -7, seed=1), I(M + "manual", 0.24, 0.33, 12, seed=2), I("mail.envelope", 0.68, 0.18, 6, n=1), I("mail.envelope", 0.66, 0.22, -5, n=2), I(W + "menu", 0.70, 0.55, 84, seed=1), I("receipt.", 0.75, 0.55, 80, n=1), I("dog_things.bone", 0.12, 0.84, 70), I(M + "waste_bags", 0.42, 0.86, 10), I(M + "waste_bags", 0.60, 0.90, 80, n=1), I("yarn.ball", 0.86, 0.86, 0, color=1), I("note.jotter", 0.3, 0.3, 30)], "man", seed=6)
    # wraps
    K.fill(ctx, "island", K.island("wrap", 0), [I(W + "roll_box", 0.46, 0.09, 2, n=0), I(W + "roll_box", 0.52, 0.27, -3, n=1), I(W + "roll_box", 0.44, 0.45, 1, n=2), I(W + "zip_box", 0.36, 0.74, 3, n=1), I(W + "zip_bag", 0.82, 0.80, 84), I("clips.band", 0.95, 0.4, None), I("scissors.", 0.8, 0.85, 88, n=0)], "wr0", seed=7)
    K.fill(ctx, "island", K.island("wrap", 1), [I(W + "zip_box", 0.34, 0.14, -2, n=0, size=(0.194, 0.088, 0.050)), I(W + "zip_box", 0.36, 0.40, 5, n=1, seed=1), I("bin_bags.roll", 0.30, 0.68, 92), I(W + "zip_bag", 0.85, 0.3, 8, seed=1), I(W + "liners", 0.88, 0.66, 0, seed=2), I(W + "straws", 0.90, 0.60, 4), I("clips.binder", 0.7, 0.55, 60)], "wr1", seed=8)
    K.fill(ctx, "island", K.island("wrap", 2), [I(W + "food_box", 0.24, 0.20, 4, n=0), I(W + "food_box", 0.25, 0.21, -5, n=0, seed=1), I(W + "food_box", 0.72, 0.18, 88, n=1), I(W + "food_box", 0.73, 0.18, 94, n=1, seed=2), I(W + "food_box", 0.78, 0.52, 10, n=2), I(W + "food_lid", 0.28, 0.66, 12, n=0), I(W + "food_lid", 0.30, 0.68, -20, n=0, seed=1), I(W + "food_lid", 0.27, 0.70, 41, n=1)], "box", seed=9)
    K.fill(ctx, "island", K.island("wrap", 3), [I(W + "food_box", 0.26, 0.18, 3, n=0, seed=2), I(W + "food_lid", 0.70, 0.20, 60, n=0, seed=2), I(W + "food_lid", 0.72, 0.24, 10, n=2, seed=1), I(W + "food_box", 0.24, 0.52, -6, n=2, seed=1), I("drink_bottles.water", 0.75, 0.62, 80, lying=True, level=0.0, size=(0.068, 0.210, 0.068)), I(W + "napkins", 0.24, 0.84, 9, n=0), I("inside_misc.ticket", 0.6, 0.9, 25)], "bx3", seed=10)
    # takeout drawer, linen for the table, bowls
    K.fill(ctx, "island", K.island("mixing", 0), [I(W + "menu", 0.12, 0.40, 8), I(W + "menu", 0.14, 0.42, -15, seed=1), I(U + "chopsticks", 0.30, 0.45, 4), I(U + "chopsticks", 0.34, 0.45, -9, seed=1), I(U + "chopsticks", 0.38, 0.50, 172, seed=2)] + [I(W + "sauce", 0.46 + 0.03 * (q % 4), 0.20 + 0.13 * (q // 2), None, n=(0, 0, 1, 0, 1, 1, 0, 0)[q], seed=0) for q in range(8)]
        + [I(W + "napkins", 0.70, 0.26, 6, n=0), I(W + "straws", 0.66, 0.78, 78), I("inside_misc.timer", 0.92, 0.82, 0), I(U + "pizza_wheel", 0.90, 0.36, 12), I("card.loyalty", 0.55, 0.85, 20), I("receipt.", 0.2, 0.5, 3, n=0), I("coins.quarter", 0.6, 0.6, 0)], "tko", seed=11)
    K.fill(ctx, "island", K.island("serving", 0), [I("inside_linen.napkin", 0.10, 0.24, 3, n=2), I("inside_linen.napkin", 0.11, 0.25, -7, n=2, seed=1), I("inside_linen.napkin", 0.30, 0.22, 10, n=1), I("coasters.print", 0.52, 0.20, 7, n=3), I("coasters.print", 0.68, 0.22, -11, n=2, art=1), I("inside_misc.taper", 0.16, 0.74, 88, n=1), I("inside_misc.taper", 0.18, 0.86, 93, n=1, seed=1), I("inside_utensils.corkscrew", 0.45, 0.62, 30), I("inside_utensils.spoon_wood", 0.72, 0.68, 85, n=1),
        I("inside_utensils.ladle", 0.70, 0.90, 92), I("inside_misc.tealight", 0.88, 0.16, 0, n=0), I("inside_misc.tealight", 0.95, 0.24, 0, n=0), I("inside_misc.tealight", 0.90, 0.34, 0, n=1), I("fire_things.matches", 0.40, 0.88, 12), I("games.cards", 0.55, 0.50, -30)], "srv", seed=12)

def nook(ctx):
    W, M, U = "inside_wraps.", "inside_medicine.", "inside_utensils."
    c = tray(ctx, "nook", K.nook(0), "coffee", "nk")          # filters, tea by its boxes, spoons, scoop
    for q, T in enumerate(([I(W + "filters", 0.50, 0.24, 0), I(W + "filters", 0.50, 0.25, 0, seed=1)], [I(W + "tea_row", 0.26, 0.20, 0, n=0), I(W + "tea_row", 0.75, 0.20, 0, n=1), I(W + "tea_row", 0.26, 0.55, 0, n=1, seed=1), I(W + "tea_row", 0.75, 0.55, 0, n=0, seed=1)], [I(U + "teaspoon", 0.20 + 0.16 * k, 0.5, 0, n=0, seed=0) for k in range(4)], [I(U + "scoop", 0.20, 0.50, 2), I("coasters.cork", 0.66, 0.50, 0, n=2)])): K.fill(ctx, "nook", c[q], T, f"nk0{'abcd'[q]}", seed=21 + q, share=True)
    K.fill(ctx, "nook", K.nook(1), [I("food/pack_box.tea", 0.10, 0.22, 95), I("food/pack_box.tea", 0.30, 0.20, 82, seed=1), I("drink_bottles.travel_mug", 0.56, 0.20, 40, color=0), I("drink_bottles.travel_mug", 0.72, 0.26, 200, color=2), I(M + "vitamins", 0.90, 0.14, 30), I(M + "vitamins", 0.92, 0.32, 200, seed=1), I("food/pack_sack.sugar", 0.14, 0.76, 11), I(W + "tea_row", 0.38, 0.72, 86, n=1, seed=1), I("inside_linen.towel", 0.72, 0.76, 7, n=1), I(W + "napkins", 0.72, 0.75, -12, n=0)], "nk1", seed=2)
    K.fill(ctx, "nook", K.nook(2), [I("bags.shopper_flat", 0.40, 0.45, 91, art=1), I("cloths.microfibre", 0.80, 0.20, 5, pose="folded", size=(0.17, 0.17, 0.03)), I("cloths.sponge", 0.92, 0.70, 60, n=1), I("inside_misc.manual", 0.70, 0.20, 14)], "nk2", seed=3)
    # out of reach of children: medicine in two open boxes, what did not fit beside them
    b = K.high(1.8585, 0.300, 0.720); a, s1 = K.bin(ctx, "nook", b, 0.10, 0.20, 0.270, 0.190, 0.080, "med_a", "white"); e, s2 = K.bin(ctx, "nook", b, 0.66, 0.16, 0.230, 0.170, 0.080, "med_b", "aged_white")
    if a:
        K.fill(ctx, "nook", K.Box(a.x0, a.x1, a.y0, a.y1, a.z, a.z + 0.16), [I(M + "syrup", 0.12, 0.60, 8), I(M + "plasters", 0.45, 0.80, 4), I(M + "pain", 0.60, 0.25, 12), I(M + "blister", 0.62, 0.28, -14), I(M + "bandage", 0.86, 0.72, 80), I(M + "ointment", 0.55, 0.50, 172), I(M + "strip", 0.4, 0.3, None), I(M + "strip", 0.7, 0.4, None, seed=1)], "mda", seed=4, share=True)
        K.fill(ctx, "nook", K.Box(e.x0, e.x1, e.y0, e.y1, e.z, e.z + 0.16), [I(M + "allergy", 0.30, 0.20, 5), I(M + "allergy", 0.32, 0.22, 20, seed=1), I(M + "dropper", 0.90, 0.80, 0), I("toiletries.pill_bottle", 0.20, 0.72, 96, art=0, lying=True), I(M + "strip", 0.5, 0.7, None), I(M + "blister", 0.4, 0.5, 100, seed=1)], "mdb", seed=5, share=True)
        K.fill(ctx, "nook", b, [I(M + "cold_pack", 0.30, 0.62, 6), I(M + "plasters", 0.92, 0.55, -20, seed=1), I(M + "vitamins", 0.80, 0.55, 12), I("inside_bath.swabs", 0.66, 0.60, 9), I("tissues.flat", 0.30, 0.88, 4), I("fire_things.jar_candle", 0.85, 0.85, 0, level=0.8), I(M + "drops", 0.62, 0.92, 6), I(M + "thermometer", 0.32, 0.60, 80)], "mdc", seed=6, solid=(s1, s2), share=True)
    K.fill(ctx, "nook", K.high(2.1985, 0.260, 0.720), [I(STOCK + "basket", 0.24, 0.42, 5), I("kitchenware/pitcher.glass", 0.62, 0.45, -30), I("kitchenware/storage_jar.mason", 0.86, 0.50, 0, what="rice", full=0.0)], "nkt", seed=7)

def sink(ctx):
    """Under the sink: tall bottles left and right, where no pipe is; an old bowl below the trap, because the slip nut weeps a little."""
    S = "inside_sink."; Z = 0.123; L = K.Box(-0.425, -0.120, -0.262, 0.080, Z, Z + 0.300, "left"); R = K.Box(0.205, 0.425, -0.262, 0.230, Z, Z + 0.300, "right"); C = K.Box(-0.112, 0.196, -0.262, 0.230, Z, Z + 0.112, "middle")
    K.fill(ctx, "cab_w_sink", L, [I("bottles.glass_cleaner", 0.20, 0.72, 24, level=0.35), I("bottles.all_purpose", 0.62, 0.76, -18, level=0.7), I(S + "vinegar", 0.80, 0.30, 12), I(S + "tabs", 0.26, 0.24, -7), I(S + "dish_soap", 0.55, 0.45, 100, level=0.95)], "snl", seed=1)
    K.fill(ctx, "cab_w_sink", C, [I(S + "bowl", 0.80, 0.553, 0, water=True, reach=0.02), I("cloths.sponge", 0.20, 0.10, 12, n=0), I("cloths.sponge", 0.22, 0.11, -9, n=1), I("cloths.scrub_brush", 0.72, 0.13, 171)], "snc", seed=2)
    K.fill(ctx, "cab_w_sink", R, [I("bin_bags.box", 0.18, 0.24, 91), I("bin_bags.roll", 0.72, 0.25, 2), I(S + "rag", 0.5, 0.80, 90, n=0)], "snr", seed=3)

def rest(ctx):
    """Cabinets by the range: small things always, stand-ins for pans, bowls and plates only until cookware.py and tableware.py exist."""
    U, L = "inside_utensils.", "inside_linen."; pans, china = K.has(ROOM, "cookware"), K.has(ROOM, "tableware")
    K.fill(ctx, "cab_n1", K.base(0.80, 0), [I(L + "potholder", 0.16, 0.28, 8, n=0), I(L + "potholder", 0.17, 0.30, -11, n=1), I(L + "mitt", 0.46, 0.52, 4, n=1), I(U + "tongs", 0.68, 0.52, -6), I(U + "turner", 0.82, 0.50, 172), I("inside_misc.timer", 0.10, 0.80, 0), I("inside_misc.string", 0.26, 0.82, 0), I("fire_things.lighter", 0.92, 0.12, 80, color=1), I(U + "bottle_opener", 0.94, 0.5, 5)], "n1d", seed=1)
    K.fill(ctx, "cab_n2", K.base(0.84, 0), [I(L + "towel", 0.20, 0.30, 4, n=0), I(U + "grater", 0.46, 0.45, 3), I(U + "masher", 0.60, 0.40, -6), I(U + "scoop", 0.92, 0.55, 3), I(U + "measuring_spoons", 0.76, 0.24, -20), I(U + "ladle", 0.72, 0.85, 88), I(U + "pastry_brush", 0.18, 0.85, 95, colour="sky")], "n2a", seed=7)
    K.fill(ctx, "cab_n3", K.base(0.44, 0), [I(U + "spoon_wood", 0.20, 0.5, 3, n=1), I(U + "ladle", 0.55, 0.5, -4), I(U + "pastry_brush", 0.88, 0.45, 2, colour="red"), I("clips.binder", 0.85, 0.9, 20)], "n3d", seed=2)
    K.fill(ctx, "cab_n3", K.base_door(0.44), [I("food/pack_bottle.balsamic", 0.20, 0.30, -40, level=0.3), I("food/pack_bottle.olio", 0.48, 0.38, 70, level=0.25), I("food/pack_squeeze.honey", 0.80, 0.30, 24, level=0.7), I("kitchenware/storage_jar.mason", 0.35, 0.75, 0, what="lentils", full=0.35)], "n3f", seed=5)
    K.fill(ctx, "cab_n3", K.base_door(0.44, True), [I("food/pack_bottle.olio", 0.22, 0.35, 20), I("food/pack_jar.peanut", 0.55, 0.30, -50), I("kitchenware/storage_jar.mason", 0.70, 0.72, 0, what="popcorn", full=0.6)], "n3s", seed=6)
    if not china: K.fill(ctx, "cab_n4", K.base(0.78, 0), [I(L + "napkin", 0.14, 0.26, -5, n=1, seed=2), I(U + "spoon_wood", 0.42, 0.55, 4, n=0), I("inside_wraps.straws", 0.60, 0.5, -3), I("coasters.print", 0.84, 0.28, 12, n=2), I("games.cards", 0.82, 0.75, 33), I("glasses.reading", 0.20, 0.80, 14, state="folded")], "n4a", seed=11)
    # wide drawer under the ovens: two used baking sheets in each other, a small one, paper, gloves
    b = K.Box(-0.352, 0.352, -0.248, 0.210, 0.145, 0.145 + 0.180, "drawer")
    if not K.there(ctx, "oven_tower", b):
        x, y = b.x0 + 0.2335, b.y0 + 0.170
        for q in (0,): ctx.place("kitchenware/sheet_pan", on="oven_tower", at=(x + 0.0008 * q, y + 0.0006 * q, b.z + 0.0080 * q), rot=0, id=f"in_ovn_sheet_{q}", params={"kind": "half", "seed": q})
        K.fill(ctx, "oven_tower", b, [I("kitchenware/sheet_pan.loaf", 0.88, 0.40, 86), I("inside_wraps.roll_box", 0.30, 0.905, 2, n=2, seed=1), I("inside_wraps.liners", 0.75, 0.94, 0, seed=1), I("inside_wraps.liners", 0.90, 0.92, 0, seed=2)], "ovn", seed=14, solid=((b.x0, x + 0.2300, b.y0, y + 0.1665, 0.036),), share=True)
    if not pans:
        K.fill(ctx, "cab_n1", K.base_door(0.80), [I(STOCK + "plates", 0.20, 0.45, 0), I(STOCK + "bowls", 0.60, 0.35, 0), I(STOCK + "pitcher", 0.88, 0.60, 35)], "n10", seed=3); K.fill(ctx, "cab_n1", K.base_door(0.80, True), [I(STOCK + "sides", 0.18, 0.40, 0), I(STOCK + "canister", 0.52, 0.50, 0), I("inside_wraps.food_box", 0.82, 0.35, 5, n=0)], "n11", seed=4)
        for i in (1, 2): K.fill(ctx, "cab_n2", K.base(0.84, i), [I(STOCK + "bowls", 0.14, 0.35, 0, n=i % 2), I(STOCK + "plates" if i == 1 else STOCK + "sides", 0.50, 0.50, 0), I(STOCK + "jar", 0.86, 0.40, 0)], f"n2{i}", seed=8 + i)
        K.fill(ctx, "island", K.island("mixing", 1), [I(STOCK + "bowls", 0.14, 0.30, 0), I(STOCK + "bowls", 0.36, 0.62, 0, n=1), I(STOCK + "sides", 0.68, 0.40, 0)], "mx1", seed=13)
        K.fill(ctx, "island", K.island("mixing", 2), [I(STOCK + "jar_s", 0.12, 0.25, 0), I(STOCK + "jar_s", 0.28, 0.40, 0, n=1), I(STOCK + "jar", 0.48, 0.30, 0), I(STOCK + "canister", 0.72, 0.60, 0), I("inside_wraps.soda", 0.92, 0.25, 12)], "mx2", seed=14)
    if not china:
        for i in (1, 2): K.fill(ctx, "cab_n4", K.base(0.78, i), [I(STOCK + "plates", 0.22, 0.45, 0), I(STOCK + "sides", 0.62, 0.35, 0), I(STOCK + "bowls", 0.88, 0.75, 0)], f"n4{i}", seed=12 + i)
        for z, h, n in ((0.123, 0.280, "a"), (0.418, 0.290, "b")): K.fill(ctx, "island", K.mid(0.45, 0.850, -0.570, -0.130, z, h, "doors " + n), [I(STOCK + ("pitcher" if n == "a" else "wine"), 0.12, 0.45, 40), I(STOCK + ("pitcher" if n == "a" else "wine"), 0.32, 0.55, 15, n=1), I(STOCK + "bowls", 0.62, 0.45, 0), I(STOCK + ("canister" if n == "a" else "wine"), 0.88, 0.60, 0)], "sd" + n, seed=15)

def seldom(ctx):
    """High cupboards over oven, fridge and larder: things one needs twice a year."""
    L, W = "inside_linen.", "inside_wraps."
    K.fill(ctx, "oven_tower", K.high(1.8495, 0.310, 0.720), [I(L + "tablecloth", 0.27, 0.32, 3, n=1), I(L + "tablecloth", 0.28, 0.33, -4, n=0), I(W + "napkins", 0.72, 0.20, 8, n=1), I(W + "napkins", 0.73, 0.21, -6, n=2), I("inside_misc.birthday", 0.90, 0.10, 20), I("fire_things.jar_candle", 0.70, 0.62, 0, level=0.9), I("fire_things.jar_candle", 0.86, 0.66, 0, level=0.5)], "ot1", seed=1)
    K.fill(ctx, "oven_tower", K.high(2.1985, 0.260, 0.720), [I(STOCK + "basket", 0.26, 0.40, -4), I("inside_misc.manual", 0.72, 0.25, 11), I("inside_misc.manual", 0.73, 0.26, -8, seed=1), I("umbrella.folded", 0.75, 0.75, 84)], "ot2", seed=2)
    K.fill(ctx, "fridge_surround", K.high(1.8185, 0.330, 0.860), [I("kitchenware/storage_jar.mason", 0.09, 0.27, 0, what="rice", full=0.0), I("drink_bottles.travel_mug", 0.21, 0.40, 125, color=2), I("drink_bottles.travel_mug", 0.34, 0.22, 60, color=1), I("kitchenware/pitcher.ceramic", 0.49, 0.36, -25, glaze="blue"), I(STOCK + "basket", 0.82, 0.38, 6), I("clothes.cap", 0.24, 0.80, 200, color=2)], "fs1", seed=3)
    K.fill(ctx, "fridge_surround", K.high(2.1985, 0.260, 0.860), [I(L + "tablecloth", 0.28, 0.40, -3, n=1), I("games.puzzle_box", 0.74, 0.40, 5, art=1), I(W + "napkins", 0.28, 0.40, 10, n=0)], "fs2", seed=4)
    K.fill(ctx, "larder", K.high(1.8495, 0.310, 0.700), [I("bin_bags.box", 0.22, 0.16, 6), I("light_bulbs.box", 0.55, 0.22, -9), I("light_bulbs.sleeve", 0.74, 0.18, 14), I(W + "treats", 0.90, 0.20, 5, seed=1), I("bottles.bleach", 0.18, 0.72, 20), I(L + "hand_towel", 0.62, 0.72, 4, n=2), I(L + "hand_towel", 0.63, 0.71, -5, n=1)], "ld1", seed=5)
    K.fill(ctx, "larder", K.high(2.1985, 0.260, 0.700), [I("bags.shopper_flat", 0.30, 0.42, 91, art=0), I(STOCK + "basket", 0.80, 0.45, 95)], "ld2", seed=6)

def place(ctx):
    for part in (cutlery, utensils, boxes, cloth, baking, island, nook, sink, rest, seldom): part(ctx)
