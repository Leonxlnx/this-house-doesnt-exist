"""Fills drawers and cupboards the way people do. Pure Python (no bpy), so it can be checked without Blender: python blender/assets/small/inside_kit.py [room ...]

In a layout part (blender/layout/<room>_parts/inside.py):
    import importlib.util, os; spec = importlib.util.spec_from_file_location("inside_kit", os.path.join(..., "assets", "small", "inside_kit.py")) ...
    K.fill(ctx, "cab_w4", K.base(0.75, 1), [K.I("inside_linen.towel", 0.2, 0.5, 4, n=0), K.I("tape_rolls.masking"), ...], "tow", seed=3)
Box = one compartment in the frame of its cabinet, everything closed: x0 x1 y0 y1 (inside of the walls), z (floor), top (nothing may be higher).
I(what, u, v, rot, ...): what = "module.kind" of assets/small (or "folder/module.kind"), u v = wished place as a fraction of the box (0 = left, front; None = anywhere), rot in degrees (None = any).
Every thing takes the first free place near its wish: on the floor, or on top of flat things that carry its middle; 0.5 mm of air is inside the assets. What finds no place is left out (and reported by the check).
Contents are props: they ride along because the walls of the drawer push them."""
import json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
GAP = 0.0015                                    # air between two things and to the walls

# ------------------------------------------------------------------ bamboo inserts
TRAY = {"h": 0.050, "t": 0.008, "floor": 0.005}
PLANS = {"cutlery": ("rows", ((0.585, (1, 1, 1, 1, 1)), (0.415, (3, 2)))),                                   # five long cells in front (knives are 232 mm), two behind
         "utensils": ("cols", ((0.39, (1,)), (0.35, (1,)), (0.26, (0.5, 0.5)))),                               # two wide cells over the whole depth, one parted
         "vanity": ("cols", ((0.30, (1,)), (0.34, (0.45, 0.55)), (0.36, (0.60, 0.40))))}
def tray_cells(plan, w, d):
    """(cells [(x0, x1, y0, y1)], walls [(sx, sy, x, y)]) of an insert w x d, middle over the origin."""
    way, parts = PLANS[plan]; t = TRAY["t"]; X, Y = (w, d) if way == "rows" else (d, w); cells, walls = [], [(t, d, s * (w - t) / 2, 0.0) for s in (-1, 1)] + [(w - 2 * t, t, 0.0, s * (d - t) / 2) for s in (-1, 1)]; flip = way == "cols"
    b = -Y / 2 + t; free = Y - t * (len(parts) + 1); tot = sum(p[0] for p in parts)
    for i, (f, cols) in enumerate(parts):
        e = b + free * f / tot; a = -X / 2 + t; fa = X - t * (len(cols) + 1); s = sum(cols)
        for j, c in enumerate(cols):
            q = a + fa * c / s; cells.append((b, e, a, q) if flip else (a, q, b, e))
            if j < len(cols) - 1: walls.append((e - b, t, (b + e) / 2, q + t / 2) if flip else (t, e - b, q + t / 2, (b + e) / 2))
            a = q + t
        if i < len(parts) - 1: walls.append((t, X - 2 * t, e + t / 2, 0.0) if flip else (X - 2 * t, t, 0.0, e + t / 2))
        b = e + t
    return cells, walls

# ------------------------------------------------------------------ sizes in the resting pose: width, depth, height (with the 0.5 mm of air), flags, middle of the outline as seen from the origin
# flags: r = round or uneven, nothing lies on it; s = stands, only on the floor; f = flat enough for anything on top (default when it is wide and low)
SIZE = {
    # utensils (inside_utensils)
    "inside_utensils.fork": (0.026, 0.200, 0.017), "inside_utensils.knife": (0.022, 0.235, 0.009), "inside_utensils.spoon": (0.043, 0.197, 0.018), "inside_utensils.teaspoon": (0.033, 0.144, 0.016), "inside_utensils.turner": (0.082, 0.322, 0.034, "r"),
    "inside_utensils.spoon_wood": (0.060, 0.302, 0.017), "inside_utensils.whisk": (0.058, 0.284, 0.058, "r"), "inside_utensils.tongs": (0.048, 0.246, 0.023), "inside_utensils.peeler": (0.064, 0.126, 0.021, "r"), "inside_utensils.can_opener": (0.060, 0.178, 0.037, "r"),
    "inside_utensils.corkscrew": (0.034, 0.116, 0.015), "inside_utensils.measuring_spoons": (0.130, 0.128, 0.026, "r"), "inside_utensils.pizza_wheel": (0.068, 0.200, 0.023, "r"), "inside_utensils.grater": (0.030, 0.308, 0.022, "r"), "inside_utensils.bottle_opener": (0.040, 0.142, 0.004),
    "inside_utensils.scoop": (0.050, 0.172, 0.048, "r"), "inside_utensils.pastry_brush": (0.041, 0.212, 0.019), "inside_utensils.chopsticks": (0.026, 0.222, 0.008), "inside_utensils.rolling_pin": (0.420, 0.053, 0.053, "r"), "inside_utensils.masher": (0.084, 0.222, 0.058, "r"), "inside_utensils.ladle": (0.082, 0.318, 0.037, "r"),
    "inside_utensils.bin": (0.075, 0.150, 0.046, "s"),
    # rolls, bags, dry stuff (inside_wraps)
    "inside_wraps.roll_box": (0.332, 0.056, 0.056), "inside_wraps.zip_box": (0.272, 0.088, 0.058), "inside_wraps.zip_bag": (0.176, 0.158, 0.006), "inside_wraps.napkins": (0.168, 0.168, 0.040), "inside_wraps.filters": (0.172, 0.112, 0.024), "inside_wraps.teabag": (0.064, 0.068, 0.006),
    "inside_wraps.tea_row": (0.066, 0.110, 0.062, "s"), "inside_wraps.soda": (0.077, 0.047, 0.108, "s"), "inside_wraps.food_box": (0.186, 0.136, 0.064), "inside_wraps.food_lid": (0.190, 0.140, 0.011), "inside_wraps.sauce": (0.038, 0.058, 0.007), "inside_wraps.menu": (0.102, 0.212, 0.007), "inside_wraps.treats": (0.152, 0.075, 0.205, "s"),
    "inside_wraps.liners": (0.074, 0.074, 0.036, "r"), "inside_wraps.straws": (0.034, 0.215, 0.030, "r"),
    # cloth (inside_linen, inside_clothes)
    "inside_linen.towel": (0.246, 0.176, 0.026, "f"), "inside_linen.towel_roll": (0.180, 0.066, 0.058, "r"), "inside_linen.napkin": (0.136, 0.136, 0.014, "f"), "inside_linen.mitt": (0.176, 0.306, 0.036), "inside_linen.potholder": (0.194, 0.194, 0.015, "f"), "inside_linen.tablecloth": (0.366, 0.286, 0.046, "f"),
    "inside_linen.hand_towel": (0.286, 0.206, 0.046, "f"), "inside_linen.washcloth": (0.156, 0.156, 0.021, "f"), "inside_linen.apron": (0.246, 0.206, 0.028, "f"),
    "inside_clothes.sock_roll": (0.092, 0.074, 0.058, "r"), "inside_clothes.sock_flat": (0.096, 0.150, 0.024, "f"), "inside_clothes.sock_one": (0.100, 0.200, 0.018), "inside_clothes.brief": (0.112, 0.092, 0.030), "inside_clothes.boxer": (0.166, 0.206, 0.026, "f"), "inside_clothes.bra": (0.196, 0.136, 0.072, "r"), "inside_clothes.tights": (0.112, 0.092, 0.058, "r"),
    "inside_clothes.camisole": (0.186, 0.156, 0.016, "f"), "inside_clothes.pyjama": (0.256, 0.216, 0.044, "f"), "inside_clothes.swim": (0.146, 0.116, 0.024), "inside_clothes.tee": (0.274, 0.316, 0.032, "f"), "inside_clothes.shorts": (0.242, 0.274, 0.040, "f"),
    # medicine
    "inside_medicine.plasters": (0.102, 0.042, 0.070, "s"), "inside_medicine.plasters_flat": (0.102, 0.070, 0.041), "inside_medicine.strip": (0.074, 0.021, 0.004), "inside_medicine.blister": (0.094, 0.042, 0.008), "inside_medicine.syrup": (0.064, 0.040, 0.150, "s"), "inside_medicine.pain": (0.100, 0.053, 0.026), "inside_medicine.allergy": (0.094, 0.045, 0.022),
    "inside_medicine.ointment": (0.142, 0.048, 0.026, "r"), "inside_medicine.drops": (0.114, 0.096, 0.026), "inside_medicine.bandage": (0.076, 0.050, 0.050, "r"), "inside_medicine.thermometer": (0.022, 0.134, 0.013), "inside_medicine.vitamins": (0.052, 0.052, 0.096, "s"), "inside_medicine.cold_pack": (0.256, 0.126, 0.020, "f"), "inside_medicine.dropper": (0.030, 0.030, 0.082, "s"),
    # bathroom, make-up
    "inside_bath.toothpaste": (0.184, 0.052, 0.038, "r"), "inside_bath.toothpaste_box": (0.182, 0.054, 0.038), "inside_bath.toothbrush": (0.016, 0.194, 0.021, "r"), "inside_bath.razor": (0.044, 0.142, 0.026, "r"), "inside_bath.shave": (0.055, 0.055, 0.156, "s"), "inside_bath.deodorant": (0.064, 0.036, 0.142, "s"), "inside_bath.floss": (0.047, 0.052, 0.020),
    "inside_bath.hairspray": (0.054, 0.054, 0.202, "s"), "inside_bath.swabs": (0.087, 0.047, 0.072, "s"), "inside_bath.pads": (0.062, 0.182, 0.062, "r"), "inside_bath.pads_stand": (0.064, 0.064, 0.162, "s"), "inside_bath.soap_box": (0.097, 0.062, 0.062), "inside_bath.toilet_roll": (0.120, 0.120, 0.104, "s"), "inside_bath.comb": (0.042, 0.184, 0.006),
    "inside_bath.pins": (0.090, 0.080, 0.006, "f"), "inside_bath.clipper": (0.017, 0.064, 0.017), "inside_bath.tweezers": (0.014, 0.094, 0.010), "inside_bath.dryer": (0.250, 0.230, 0.092, "r"), "inside_bath.lens_case": (0.068, 0.034, 0.018), "inside_bath.lotion": (0.072, 0.050, 0.196, "s"), "inside_bath.razor_heads": (0.110, 0.030, 0.026), "inside_bath.elastics": (0.094, 0.090, 0.006),
    "inside_makeup.shadows": (0.134, 0.126, 0.016, "f"), "inside_makeup.blush": (0.064, 0.064, 0.017), "inside_makeup.mascara": (0.019, 0.128, 0.018, "r"), "inside_makeup.lipstick": (0.021, 0.076, 0.020, "r"), "inside_makeup.brush": (0.032, 0.184, 0.024, "r"), "inside_makeup.polish": (0.032, 0.032, 0.076, "s"), "inside_makeup.foundation": (0.038, 0.030, 0.104, "s"),
    "inside_makeup.mirror": (0.112, 0.242, 0.016), "inside_makeup.sponge": (0.044, 0.062, 0.044, "r"), "inside_makeup.pouch": (0.216, 0.126, 0.086, "r"), "inside_makeup.concealer": (0.017, 0.110, 0.016, "r"), "inside_makeup.powder_brush": (0.042, 0.150, 0.036, "r"),
    # odds and ends, media, sink
    "inside_misc.stamps": (0.092, 0.064, 0.004), "inside_misc.waste_bags": (0.066, 0.036, 0.036, "r"), "inside_misc.birthday": (0.084, 0.054, 0.020), "inside_misc.tealight": (0.040, 0.040, 0.018), "inside_misc.taper": (0.026, 0.204, 0.024, "r"), "inside_misc.super_glue": (0.022, 0.094, 0.018, "r"), "inside_misc.felt_pads": (0.102, 0.062, 0.005), "inside_misc.padlock": (0.042, 0.076, 0.020),
    "inside_misc.ticket": (0.092, 0.047, 0.004), "inside_misc.manual": (0.142, 0.202, 0.010, "f"), "inside_misc.mint_tin": (0.097, 0.062, 0.023), "inside_misc.carabiner": (0.044, 0.074, 0.010), "inside_misc.magnet": (0.026, 0.026, 0.009), "inside_misc.adapter": (0.046, 0.046, 0.040, "r"), "inside_misc.remote_old": (0.050, 0.182, 0.024), "inside_misc.film": (0.192, 0.137, 0.017, "f"),
    "inside_misc.disc": (0.127, 0.127, 0.004, "f"), "inside_misc.album": (0.266, 0.306, 0.054, "f"), "inside_misc.camera": (0.108, 0.040, 0.068, "s"), "inside_misc.console": (0.266, 0.206, 0.062, "f"), "inside_misc.binder": (0.292, 0.322, 0.070, "f"), "inside_misc.whistle": (0.032, 0.056, 0.024, "r"), "inside_misc.string": (0.060, 0.060, 0.066, "r"), "inside_misc.timer": (0.062, 0.062, 0.036, "r"),
    "inside_misc.tag_ring": (0.034, 0.052, 0.006), "inside_misc.shoe_polish": (0.072, 0.072, 0.024),
    "inside_sink.tabs": (0.128, 0.102, 0.142, "s"), "inside_sink.dish_soap": (0.082, 0.052, 0.232, "s"), "inside_sink.bowl": (0.246, 0.246, 0.092, "s"), "inside_sink.vinegar": (0.112, 0.082, 0.256, "s"), "inside_sink.rag": (0.226, 0.186, 0.052, "r"), "inside_sink.brush_long": (0.066, 0.246, 0.056, "r"), "inside_sink.caddy": (0.262, 0.182, 0.202, "s"),
    # finished packs small_home, small_tools, small_desk (sizes from their status files, 1 to 5 mm added)
    "battery.aa": (0.052, 0.016, 0.016, "r"), "battery.aaa": (0.046, 0.012, 0.012, "r"), "battery.nine": (0.050, 0.028, 0.019), "battery.coin": (0.022, 0.022, 0.004), "battery.pack": (0.100, 0.130, 0.020), "flashlight.metal": (0.172, 0.040, 0.038, "r", -0.002), "tape.clear": (0.060, 0.060, 0.021), "tape.washi": (0.046, 0.046, 0.017), "tape.roll": (0.100, 0.100, 0.026), "tape.dispenser": (0.150, 0.060, 0.062, "r"),
    "tape_rolls.duct": (0.142, 0.142, 0.052), "tape_rolls.masking": (0.132, 0.132, 0.030), "tape_rolls.packing": (0.124, 0.124, 0.052), "tape_rolls.electrical": (0.076, 0.076, 0.021), "fasteners.picture_hooks": (0.082, 0.128, 0.014), "fasteners.cable_ties": (0.200, 0.092, 0.012), "fasteners.wall_plugs": (0.100, 0.100, 0.012, "r"), "fasteners.screw_box": (0.098, 0.078, 0.055, "s"),
    "hand_tools.hammer": (0.346, 0.136, 0.036, "r", 0.157, 0.008), "hand_tools.screwdriver.0": (0.219, 0.038, 0.036, "r", 0.107), "hand_tools.screwdriver.1": (0.229, 0.038, 0.036, "r", 0.112), "hand_tools.screwdriver.2": (0.089, 0.038, 0.036, "r", 0.042), "hand_tools.screwdriver.3": (0.164, 0.017, 0.016, "r", 0.075), "hand_tools.pliers.0": (0.180, 0.090, 0.022, "r", 0.043),
    "hand_tools.pliers.1": (0.200, 0.090, 0.022, "r", 0.032), "hand_tools.tape_measure": (0.092, 0.048, 0.072, "s"), "hand_tools.utility_knife": (0.176, 0.032, 0.018, "", -0.003), "hand_tools.hex_keys": (0.120, 0.130, 0.026, "r"), "hand_tools.wrench": (0.232, 0.056, 0.014, "", 0.0685),
    "clips.clip": (0.036, 0.011, 0.003), "clips.binder": (0.036, 0.032, 0.018), "clips.band": (0.066, 0.046, 0.004), "clips.band_ball": (0.048, 0.048, 0.047, "r"), "clips.pin": (0.028, 0.014, 0.014, "r"), "coins.quarter": (0.026, 0.026, 0.0035), "coins.dime": (0.020, 0.020, 0.003), "coins.nickel": (0.023, 0.023, 0.0035), "coins.penny": (0.021, 0.021, 0.003), "coins.few": (0.110, 0.110, 0.006),
    "key.": (0.030, 0.062, 0.005), "key_ring.": (0.100, 0.150, 0.016, "r"), "pen.click": (0.150, 0.015, 0.014, "r"), "pen.stick": (0.176, 0.013, 0.013, "r"), "pen.gel": (0.168, 0.014, 0.014, "r"), "pen.marker": (0.150, 0.020, 0.020, "r"), "pen.permanent": (0.150, 0.016, 0.016, "r"), "pen.highlighter": (0.150, 0.020, 0.020, "r"), "pen.pencil": (0.190, 0.010, 0.010, "r"), "pen.crayon_pencil": (0.180, 0.010, 0.010, "r"),
    "scissors.": (0.212, 0.086, 0.012), "stationery.glue": (0.100, 0.028, 0.027, "r", 0.045), "stationery.ruler": (0.314, 0.036, 0.005), "stationery.eraser": (0.058, 0.024, 0.014), "stationery.sharpener": (0.028, 0.018, 0.013), "stationery.correction": (0.084, 0.036, 0.018), "stapler.staples": (0.122, 0.032, 0.030), "stapler.stapler": (0.154, 0.040, 0.062, "r"),
    "receipt.": (0.090, 0.270, 0.022, "r"), "note.pad": (0.080, 0.080, 0.013), "note.index": (0.130, 0.080, 0.004), "note.grocery": (0.108, 0.204, 0.008), "note.jotter": (0.132, 0.204, 0.011), "card.business": (0.092, 0.054, 0.004), "card.postcard": (0.155, 0.105, 0.005), "card.photo": (0.155, 0.105, 0.005), "card.gift": (0.089, 0.057, 0.004), "card.loyalty": (0.089, 0.057, 0.004),
    "sheet.": (0.290, 0.226, 0.030, "r"), "mail.envelope": (0.245, 0.112, 0.006), "mail.stack": (0.290, 0.230, 0.022), "magazine.": (0.222, 0.282, 0.010, "f"), "notebook.composition": (0.196, 0.254, 0.014, "f"), "notebook.spiral": (0.210, 0.272, 0.016, "f"), "notebook.journal": (0.146, 0.216, 0.019, "f"), "charger.plug": (0.044, 0.052, 0.036, "r"), "charger.cable": (0.190, 0.160, 0.016, "r"),
    "earbuds.": (0.066, 0.050, 0.028), "usb_stick.": (0.060, 0.022, 0.011), "glasses.reading": (0.150, 0.052, 0.028, "r"), "glasses.sun": (0.152, 0.056, 0.032, "r"), "calculator.": (0.084, 0.154, 0.016), "gamepad.": (0.164, 0.112, 0.064, "r"), "headphones.": (0.180, 0.205, 0.088, "r"), "tablet.bare": (0.182, 0.252, 0.010, "f"), "watch.closed": (0.052, 0.064, 0.062, "r"),
    "desk_bits.twist_tie": (0.080, 0.020, 0.008, "r"), "desk_bits.bread_clip": (0.026, 0.026, 0.004), "light_bulbs.box": (0.124, 0.124, 0.116, "s"), "light_bulbs.bulb": (0.064, 0.114, 0.064, "r"), "light_bulbs.sleeve": (0.068, 0.068, 0.116, "s"), "gloves.rubber": (0.240, 0.310, 0.076, "r"), "cloths.sponge": (0.116, 0.076, 0.034), "cloths.scrub_brush": (0.150, 0.070, 0.066, "r"),
    "bottles.glass_cleaner": (0.112, 0.072, 0.286, "s"), "bottles.all_purpose": (0.112, 0.072, 0.286, "s"), "bottles.bleach": (0.140, 0.100, 0.290, "s"), "bottles.wood_polish": (0.062, 0.062, 0.246, "s"), "bottles.oil_spray": (0.062, 0.062, 0.246, "s"), "bin_bags.roll": (0.236, 0.082, 0.076, "r"), "bin_bags.box": (0.236, 0.076, 0.100, "s"), "paint_things.brush": (0.060, 0.240, 0.026, "r"),
    "toiletries.hand_cream": (0.062, 0.156, 0.042, "r"), "toiletries.lip_balm": (0.020, 0.070, 0.019, "r"), "toiletries.hair_tie": (0.054, 0.054, 0.008), "toiletries.hairbrush": (0.078, 0.238, 0.048, "r"), "toiletries.pill_bottle": (0.044, 0.088, 0.044, "r"), "toiletries.claw_clip": (0.084, 0.046, 0.046, "r"), "tissues.flat": (0.236, 0.126, 0.130, "s"), "tissues.cube": (0.120, 0.120, 0.196, "s"),
    "fire_things.matches": (0.062, 0.044, 0.018), "fire_things.lighter": (0.028, 0.086, 0.015), "fire_things.jar_candle": (0.084, 0.084, 0.094, "s"), "coasters.cork": (0.108, 0.108, 0.030), "drink_bottles.travel_mug": (0.088, 0.088, 0.194, "s"), "drink_bottles.water": (0.068, 0.068, 0.206, "s"), "drink_bottles.steel": (0.077, 0.077, 0.265, "s"), "bags.shopper_flat": (0.390, 0.430, 0.026, "f"), "clothes.cap": (0.200, 0.280, 0.124, "r"),
    "umbrella.folded": (0.066, 0.290, 0.066, "r"), "yarn.ball": (0.096, 0.096, 0.090, "r"), "yarn.skein": (0.078, 0.188, 0.064, "r"), "games.cards": (0.068, 0.094, 0.021), "games.dice": (0.110, 0.110, 0.018, "r"), "games.board_game.0": (0.405, 0.280, 0.060, "f"), "games.board_game.1": (0.280, 0.280, 0.075, "f"), "games.board_game.2": (0.405, 0.280, 0.060, "f"), "games.puzzle_box": (0.336, 0.256, 0.055, "f"),
    "toys.crayon_box": (0.080, 0.126, 0.030), "toys.car": (0.036, 0.078, 0.030, "r"), "balls.tennis": (0.070, 0.070, 0.070, "r"), "dog_things.leash": (0.250, 0.210, 0.034, "r"), "dog_things.bone": (0.060, 0.166, 0.038, "r"), "dog_things.rope": (0.068, 0.280, 0.054, "r"), "garden_things.seed_packet": (0.086, 0.126, 0.008), "laundry_bits.clothes_peg": (0.078, 0.016, 0.015, "r"), "laundry_bits.lint_roller": (0.070, 0.240, 0.064, "r"),
    "balls.bouncy": (0.029, 0.029, 0.028, "r"),
    "power_strip.": (0.300, 0.110, 0.055, "r"), "wallet.": (0.118, 0.098, 0.024), "alarm_clock.digital": (0.146, 0.076, 0.076, "s"),
    "extension_cord.coil": (0.34, 0.30, 0.055, "r"), "extension_cord.heap": (0.36, 0.32, 0.080, "r"), "flashlight.lantern": (0.130, 0.130, 0.140, "s"), "cloths.microfibre": (0.180, 0.180, 0.030), "coasters.felt": (0.108, 0.108, 0.030),
    "bedroom/small.jewel_box": (0.180, 0.130, 0.090, "s"),
    "living/remote.": (0.041, 0.155, 0.018), "kitchenware/sheet_pan.half": (0.461, 0.334, 0.027, "r"), "kitchenware/sheet_pan.loaf": (0.239, 0.139, 0.072, "r"), "closet/things.scarf": (0.30, 0.20, 0.06, "r"), "gloves.work": (0.250, 0.320, 0.080, "r"),
    # toys and office things of other packs (measured with dry.py; the last two numbers are the middle of the outline)
    "kids/toybits.stone": (0.041, 0.033, 0.021), "kids/toybits.snail": (0.029, 0.028, 0.015, "r", -0.0008, 0.0024), "kids/toybits.top": (0.042, 0.046, 0.039, "r"), "kids/toybits.yoyo": (0.113, 0.110, 0.031, "r", -0.0050, 0.0256), "kids/blocks.cube": (0.047, 0.047, 0.047), "kids/blocks.plank": (0.142, 0.037, 0.019),
    "kids/blocks.pillar": (0.037, 0.037, 0.072, "s"), "kids/blocks.arch": (0.107, 0.037, 0.054), "coasters.print": (0.114, 0.114, 0.030), "balls.play": (0.212, 0.212, 0.212, "r"), "balls.baseball": (0.078, 0.078, 0.077, "r"), "office/office_things.ties": (0.183, 0.083, 0.020, "r", 0.0304, -0.0245), "office/office_things.bolt": (0.096, 0.044, 0.038, "r"),
    # packages, jars, pitchers (measured with dry.py, 1.5 mm and more added)
    "food/pack_sack.sugar": (0.132, 0.092, 0.171, "s"), "food/pack_box.tea": (0.136, 0.072, 0.076, "s"), "food/pack_bottle.balsamic": (0.069, 0.069, 0.246, "s"), "food/pack_bottle.olio": (0.068, 0.068, 0.266, "s"), "food/pack_jar.peanut": (0.084, 0.084, 0.128, "s"), "food/pack_squeeze.honey": (0.071, 0.058, 0.166, "s"),
    "kitchenware/pitcher.glass": (0.178, 0.115, 0.222, "s", 0.0130, 0.0), "kitchenware/pitcher.ceramic": (0.166, 0.126, 0.223, "s", 0.0166, 0.0), "kitchenware/storage_jar.mason": (0.085, 0.085, 0.120, "s"),
    # kitchen/cabinetry_stock: stand-ins, only while cookware and tableware do not exist
    "kitchen/cabinetry_stock.tea": (0.122, 0.082, 0.130, "s"), "kitchen/cabinetry_stock.plates": (0.276, 0.276, 0.088, "r"), "kitchen/cabinetry_stock.sides": (0.212, 0.212, 0.076, "r"), "kitchen/cabinetry_stock.bowls": (0.162, 0.162, 0.130, "r"), "kitchen/cabinetry_stock.pitcher": (0.168, 0.118, 0.217, "s"),
    "kitchen/cabinetry_stock.oil": (0.075, 0.075, 0.287, "s"), "kitchen/cabinetry_stock.vinegar": (0.069, 0.069, 0.252, "s"), "kitchen/cabinetry_stock.jar": (0.115, 0.115, 0.207, "s"), "kitchen/cabinetry_stock.jar_s": (0.095, 0.095, 0.137, "s"), "kitchen/cabinetry_stock.nut": (0.087, 0.087, 0.120, "s"), "kitchen/cabinetry_stock.sugar": (0.133, 0.088, 0.167, "s"),
    "kitchen/cabinetry_stock.basket": (0.304, 0.214, 0.167, "s"), "kitchen/cabinetry_stock.canister": (0.123, 0.123, 0.187, "s"), "kitchen/cabinetry_stock.wine": (0.085, 0.085, 0.208, "s"),
}

MEASURED, SHAPELESS = {}, ("seed", "colour", "color", "level", "open_")
_f = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "assets-src", "generated", "d_drawers", "sizes.json")          # written by dry.py there: python assets-src/generated/d_drawers/dry.py --measure
if os.path.exists(_f):
    with open(_f, encoding="utf-8") as _h: MEASURED.update(json.load(_h))
def key_of(what, p): return what + "|" + json.dumps({k: v for k, v in p.items() if k not in SHAPELESS and k != "kind"}, sort_keys=True)

def size_of(what, p):
    """Measured size of exactly this variant, else the table."""
    m = MEASURED.get(key_of(what, p)); s = table_size(what, p); return (*m[:3], s[3], *m[3:]) if m else s
def table_size(what, p):
    for key in (f"{what}.{p.get('n', p.get('art', 0))}", what):
        if key in SIZE: s = SIZE[key]; return s[0], s[1], s[2], (s[3] if len(s) > 3 else ""), (s[4] if len(s) > 4 else 0.0), (s[5] if len(s) > 5 else 0.0)
    raise KeyError(f"no size for {what}: add it to inside_kit.SIZE")

# ------------------------------------------------------------------ compartments
class Box:
    def __init__(self, x0, x1, y0, y1, z, top, name=""): self.x0, self.x1, self.y0, self.y1, self.z, self.top, self.name = x0, x1, y0, y1, z, top, name
    def part(self, u0=0.0, u1=1.0, v0=0.0, v1=1.0, top=None):
        w, d = self.x1 - self.x0, self.y1 - self.y0; return Box(self.x0 + w * u0, self.x0 + w * u1, self.y0 + d * v0, self.y0 + d * v1, self.z, self.top if top is None else self.z + top, self.name)
mid = lambda cx, w, y0, y1, z, h, name="": Box(cx - w / 2, cx + w / 2, y0, y1, z, z + h, name)
D3 = ((0.765, 0.076), (0.455, 0.236), (0.145, 0.236)); D4 = ((0.765, 0.076), (0.565, 0.116), (0.355, 0.140), (0.145, 0.140))          # floor, usable height: rim, or the lid above a low drawer minus 20 mm
def base(w, i, n=3):
    """Drawer i (0 = top) of kitchen/base_cabinet of width w."""
    z, h = (D3 if n == 3 else D4)[i]; return mid(0, w - 0.086, -0.272, 0.194, z, h, f"drawer{i}")
def base_door(w, shelf=False): return mid(0, w - 0.050, -0.255, 0.300, 0.423 if shelf else 0.123, 0.290 if shelf else 0.275, "shelf" if shelf else "floor")
def island(run, i):
    cx, w, d = {"tools": (-1.15, 0.50, D4), "mixing": (-0.45, 0.90, D3), "serving": (0.45, 0.90, D3), "wrap": (1.15, 0.50, D4)}[run]; return mid(cx, w - 0.086, -0.587, -0.121, d[i][0], d[i][1], f"dr_{run}{i}")
def nook(i): return mid(0, 0.714, -0.252, 0.214, (0.765, 0.455, 0.145)[i], (0.072, 0.232, 0.232)[i], f"drawer{i}")
def high(z, h, w, y0=-0.290, y1=0.300, name="top"): return mid(0, w, y0, y1, z, h, name)
def vanity(i): return mid(0, 0.423, -0.507, -0.083, (0.7515, 0.5555, 0.3595, 0.1445)[i], (0.074, 0.122, 0.122, 0.122)[i], f"drawer{i}")
def vanity_bay(s, back=-0.130): return mid(s * 0.576, 0.590, -0.500, back, 0.123, 0.340, "bay")
def nightstand(i): return mid(0, 0.450, -0.176, 0.158, (0.4805, 0.3035)[i], (0.124, 0.108)[i], ("nightstand_drawer_1", "nightstand_drawer_0")[i])
def dresser(row, col): return mid((-0.370, 0.370)[col], 0.658, -0.196, 0.182, (0.2205, 0.4535, 0.6725)[row], (0.180, 0.166, 0.126)[row], f"dresser_drawer_{row}{col}")
def console(which, side):
    cx, w, y0, y1, z = {"foyer": (0.245, 0.430, -0.134, 0.124, 0.6508), "living": (0.365, 0.670, -0.154, 0.144, 0.6708)}[which]; return mid(side * cx, w, y0, y1, z, 0.078, "drawer_left" if side < 0 else "drawer_right")
def built_in(shelf): return Box(-0.525, 0.525, -0.342 if shelf else -0.368, -0.014, 0.459 if shelf else 0.114, 0.750 if shelf else 0.430, "shelf" if shelf else "floor")
def library(bay, shelf): return mid((bay - 2) * 0.88, 0.780, -0.386 if shelf else -0.420, -0.014, 0.481 if shelf else 0.121, 0.310 if shelf else 0.335, f"door_{bay}")
def closet(run, i, j):
    """Drawer j (0 = bottom) of section i of closet/closet_case (numbers of its RUNS: section, floor, depth, rim)."""
    if run == "drawers": return mid((0.3065, 0.9005)[i], 0.508, -0.4640, -0.0500, (0.1195, 0.375, 0.6055, 0.761)[j], (0.182, 0.157, 0.082, 0.062)[j], f"closet {i}{j}")
    return mid(1.273, 0.493, -0.5240, -0.0500, (0.1195, 0.340, 0.5605)[j], (0.146, 0.146, 0.112)[j], f"tower {j}")
def chest(i):
    """garage/tool_chest: drawer 0..5 from above (its DRAWERS), 6 = the tray under the lid."""
    if i == 6: return Box(-0.306, 0.306, -0.075, 0.206, 1.2025, 1.2025 + 0.075, "tray under the lid")
    w = 0.290 if i < 3 else 0.298; y = (-0.082, 0.198) if i < 3 else (-0.212, 0.194); z, h = ((1.1355, 0.046), (1.0615, 0.050), (0.9075, 0.130), (0.7295, 0.126), (0.5275, 0.178), (0.1535, 0.330))[i]; return Box(-w + 0.002, w - 0.002, *y, z, z + h, f"chest_drawer_{i}")
def kid(which):
    """Furniture of kids/storage and kids/desk_kid (inner sizes of kid_common.drawer): nightstand, desk, dresser 0 (below), 1, 2l, 2r (above), chest."""
    if which == "chest": return Box(-0.402, 0.402, -0.202, 0.202, 0.0665, 0.0665 + 0.360, "chest")
    cx, w, y0, y1, z, h, n = {"nightstand": (0, 0.292, -0.1585, 0.1405, 0.3460, 0.108, "kid_nightstand_drawer"), "desk": (0.262, 0.365, -0.2220, 0.1470, 0.4895, 0.036, "desk_kid_drawer"), "0": (0, 0.808, -0.1960, 0.1810, 0.1180, 0.178, "kid_dresser_drawer_0"),
        "1": (0, 0.808, -0.1960, 0.1810, 0.3720, 0.178, "kid_dresser_drawer_1"), "2l": (-0.2205, 0.367, -0.1960, 0.1810, 0.6260, 0.122, "kid_dresser_drawer_2l"), "2r": (0.2205, 0.367, -0.1960, 0.1810, 0.6260, 0.122, "kid_dresser_drawer_2r")}[which]; return mid(cx, w, y0, y1, z, h, n)
def pedestal(i): return Box(-0.170, 0.170, -0.223, 0.193, (0.4215, 0.2995, 0.0885)[i], (0.4215, 0.2995, 0.0885)[i] + (0.082, 0.082, 0.170)[i], f"pedestal_drawer_{i + 1}")          # office/pedestal FLOOR, INNER
def upper(w, i):
    """Wall cabinet of width w (kitchen/upper_cabinet, doors2): 0 = floor, 1 and 2 = its shelves (tops 0.378 and 0.738 over the bottom, 27 mm shorter in front; 0.342 clear, 0.320 used)."""
    z = (0.018, 0.378, 0.738)[i]; return Box(-w / 2 + 0.025, w / 2 - 0.025, -0.290 if i else -0.314, -0.016, z, z + 0.320, ("doors, floor", "doors, shelf 1", "doors, shelf 2")[i])
def chest_guest(row, side=0):
    """decor/chest_drawers: row 0 = two small ones (side -1 or 1), 1 to 3 wide. Floor = floor_z(row) of the module (front height 132, 172, 195, 214 mm), used up to the rim 48 mm below the height of the front, less 4 mm."""
    z, h = ((0.7915, 0.080), (0.5985, 0.120), (0.3825, 0.143), (0.1475, 0.162))[row]; return mid(side * 0.2145, 0.352 if row == 0 else 0.778, -0.177, 0.165, z, h, f"chest_drawer_{(0 if side < 0 else 1) if row == 0 else row + 1}")
def desk_guest(side): return mid(side * 0.251, 0.411, -0.193, 0.174, 0.6655, 0.038, "desk_drawer_left" if side < 0 else "desk_drawer_right")          # decor/writing_desk: sides 35 mm, 57 mm to the top
def find(ctx, asset, kind=None):
    """Id of the first instance of this asset in the room, whatever its name is. For furniture of builders who still write their layout."""
    return next((i["id"] for i in getattr(ctx, "items", ()) if i["asset"] == asset and (kind is None or (i.get("params") or {}).get("kind") == kind)), None)
LATER = [{"asset": a, "id": "t_" + a + (k or ""), "params": {"kind": k} if k else {}} for a, k in (("garage/tool_chest", None), ("garage/workbench", None), ("kids/storage", "nightstand"), ("kids/storage", "dresser"), ("kids/storage", "chest"), ("kids/desk_kid", "desk"), ("office/pedestal", None))]          # what find() finds in the offline checks
def bench(): return Box(0.388, 0.867, -0.248, 0.129, 0.8065, 0.8065 + 0.050, "bench_drawer")                     # garage/workbench DRAWER
def powder(side=0): return Box(-0.392, 0.392, -0.500, -0.130, 0.348, 0.348 + 0.112, "doors") if not side else mid(side * 0.262, 0.260, -0.500, -0.300, 0.348, 0.320, "doors, front corner")

# ------------------------------------------------------------------ packing
class I:
    """One wish. n, seed, colour ... = parameters of the asset. over=False: only on the floor of the box. reach: how far it may move from the wished place (m)."""
    def __init__(self, what, /, u=None, v=None, rot=None, over=True, reach=0.16, size=None, **p): self.what, self.u, self.v, self.rot, self.over, self.reach, self.size, self.p = what, u, v, rot, over, reach, size, p

def quad(cx, cy, w, d, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
def cut(A, B, gap=GAP):
    """Do two rectangles come nearer than gap (separating axes)?"""
    for P in (A, B):
        for i in (0, 1):
            nx, ny = P[i + 1][1] - P[i][1], P[i][0] - P[i + 1][0]; l = math.hypot(nx, ny); nx /= l; ny /= l; a = [x * nx + y * ny for x, y in A]; b = [x * nx + y * ny for x, y in B]
            if max(a) + gap <= min(b) or max(b) + gap <= min(a): return False
    return True
def inside(P, x, y):
    return all((P[(i + 1) % 4][0] - P[i][0]) * (y - P[i][1]) - (P[(i + 1) % 4][1] - P[i][1]) * (x - P[i][0]) >= 0 for i in range(4))

def carried(P, c, low):
    """Do the things below carry the middle c of the outline P? Points of contact all around it, or it is a small thing with its middle on one."""
    pts = [];
    for i in range(7):
        for j in range(7):
            u, v = (i + 0.5) / 7, (j + 0.5) / 7; x = P[0][0] + (P[1][0] - P[0][0]) * u + (P[3][0] - P[0][0]) * v; y = P[0][1] + (P[1][1] - P[0][1]) * u + (P[3][1] - P[0][1]) * v
            if any(inside(q, x, y) for q in low): pts.append((x - c[0], y - c[1]))
    if len(pts) < 5: return False
    r = 0.18 * min(math.dist(P[0], P[1]), math.dist(P[1], P[2]))
    return all(max(x * math.cos(a) + y * math.sin(a) for x, y in pts) > r for a in [k * math.pi / 8 for k in range(16)])

def pack(box, items, seed=1, solid=()):
    """[(item, x, y, z, rot, outline, z0, z1)] plus the names of what found no place. solid: outlines [(x0, x1, y0, y1, height)] that are taken already."""
    r = random.Random(seed * 101 + 7); put, lost = [], []; W, D = box.x1 - box.x0, box.y1 - box.y0
    taken = [(quad((a + b) / 2, (c + d) / 2, b - a, d - c, 0), box.z, box.z + h, "r", 0.0) for a, b, c, d, h in solid]
    for it in items:
        w, d, h, fl, ox, oy = size_of(it.what, it.p); 
        if it.size and key_of(it.what, it.p) not in MEASURED: w, d, h = it.size
        if it.size: fl = "r" if fl == "s" else fl            # another pose than in the table
        ux, uy = box.x0 + W * (r.uniform(0.06, 0.94) if it.u is None else it.u), box.y0 + D * (r.uniform(0.06, 0.94) if it.v is None else it.v); free = it.rot is None; rot0 = r.uniform(0, 360) if free else it.rot; best = None
        over = it.over and "s" not in fl and h < 1.6 * min(w, d); turns = [rot0] + ([rot0 + 90, rot0 + 37] if free else [rot0 + 90] if abs(w - d) > 0.01 and min(w, d) * 1.02 < min(W, D) < max(w, d) else [])
        for k, a in enumerate(turns):
            c, s = abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a))); hx, hy = (w * c + d * s) / 2 + 0.002, (w * s + d * c) / 2 + 0.002
            if 2 * hx > W or 2 * hy > D: continue
            cx0, cy0 = min(max(ux, box.x0 + hx), box.x1 - hx), min(max(uy, box.y0 + hy), box.y1 - hy); step = 0.007; n = 0; reach = it.reach
            while True:                                  # a spiral of even density
                q = step * 0.62 * math.sqrt(n); t = n * 2.39996; n += 1
                if q > reach or (best and q + 0.02 * k > best[0]): break
                x, y = cx0 + q * math.cos(t), cy0 + q * math.sin(t)
                if x < box.x0 + hx or x > box.x1 - hx or y < box.y0 + hy or y > box.y1 - hy: continue
                P = quad(x, y, w, d, a); R = math.hypot(w, d) / 2; low = [o for o in taken if abs(o[0][0][0] + o[0][2][0] - 2 * x) < 2 * (R + 0.35) and cut(P, o[0])]
                if low and (not over or any("r" in o[3] or "s" in o[3] or (o[4] < 0.05 and "f" not in o[3] and w * d > 0.004) for o in low)): continue
                z = max((o[2] for o in low), default=box.z)
                if low and not any(o[2] == z and cut(P, o[0], 0) for o in low): continue      # the highest neighbour only stands close by
                if z + h > box.top + 1e-6: continue
                if low and not carried(P, (x, y), [o[0] for o in low if o[2] > z - 0.0025]): continue
                cost = q + 0.02 * k + 0.6 * (z - box.z)
                if best is None or cost < best[0]: best = (cost, x, y, z, a, P)
        if best is None: lost.append(it.what); continue
        _, x, y, z, a, P = best; flag = fl if fl else ("f" if h < 0.7 * min(w, d) else "r"); taken.append((P, z, z + h, flag, min(w, d))); c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        put.append((it, x - (ox * c - oy * s), y - (ox * s + oy * c), z, a, P, z, z + h))
    return put, lost

SEEDS, SEEN = 3, {}
# Poses in which the physics of the app let the things come to rest (ride.py --raw, then ride.mjs --rest). The key holds the place the packer chose: after any change of a drawer its old poses no longer fit and simply are not used.
RESTS, _f = {}, os.path.join(os.path.dirname(_f), "rests.json")
if os.path.exists(_f):
    with open(_f, encoding="utf-8") as _h: RESTS.update(json.load(_h))
def rest_key(name, asset, p, at, rot): return f"{name}|{asset}|" + json.dumps(p, sort_keys=True) + "|" + " ".join(f"{float(v):.4f}" for v in (*at, *(rot if isinstance(rot, (tuple, list)) else (rot,))))
def there(ctx, on, box):
    """Is something of this room standing in the box already?"""
    try:
        M = ctx.ids.get(on)
        if M is None: return False
        V = M.inverted()
        for i in ctx.items:
            p = (V @ i["M"]).translation
            if i["id"] != on and box.x0 < p[0] < box.x1 and box.y0 < p[1] < box.y1 and box.z - 0.010 < p[2] < box.top: return True
    except AttributeError: pass
    return False

LOG = []                                        # (on, box name, wished, placed, lost, outlines) for the check
def fill(ctx, on, box, items, prefix, seed=1, solid=(), share=False):
    """Puts the items into a compartment of the instance `on`. share=False: leaves a compartment alone in which another part has put something."""
    ids = getattr(ctx, "ids", None)
    if ids is not None and on not in ids: LOG.append((on, box.name, len(items), 0, ["no such cabinet"], [], box)); return []
    if not share and there(ctx, on, box): LOG.append((on, box.name, len(items), 0, ["taken by another part"], [], box)); return []
    put, lost = pack(box, items, seed, solid); out = []
    for n, (it, x, y, z, a, *_r) in enumerate(put):
        path, _, kind = it.what.rpartition("."); p = dict(it.p)
        if kind: p["kind"] = kind
        if path.startswith("inside_") and "seed" not in p: key = (id(ctx), path, repr(sorted(p.items()))); p["seed"] = SEEN[key] = (SEEN.get(key, -1) + 1) % SEEDS       # the second one of a kind looks different, the fourth is the first again: few meshes
        p.setdefault("seed", 0)
        asset, at, rot, name = path if "/" in path else "small/" + path, (round(x, 5), round(y, 5), round(z, 5)), round(a % 360, 1), f"in_{prefix}_{n}"
        if (rest := RESTS.get(rest_key(name, asset, p, at, rot))): at, rot = tuple(rest[:3]), tuple(rest[3:])
        out.append(ctx.place(asset, on=on, at=at, rot=rot, id=name, params=p))
    LOG.append((on, box.name, len(items), len(put), lost, put, box)); return out

def bin(ctx, on, box, u, v, w, d, h, prefix, colour="white", rot=0):
    """An open plastic box on the floor of a compartment (straight, so that its inside can be packed). Returns (its inside as a Box, its outline as `solid` for the things beside it)."""
    cx, cy = box.x0 + (box.x1 - box.x0) * u, box.y0 + (box.y1 - box.y0) * v; cx = min(max(cx, box.x0 + w / 2 + 0.004), box.x1 - w / 2 - 0.004); cy = min(max(cy, box.y0 + d / 2 + 0.004), box.y1 - d / 2 - 0.004); solid = (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, h + 0.001)
    if getattr(ctx, "ids", None) is not None and on not in ctx.ids: return None, solid
    ctx.place("small/inside_utensils", on=on, at=(round(cx, 5), round(cy, 5), box.z), rot=0, id=f"in_{prefix}_bin", params={"kind": "bin", "w": w, "d": d, "h": h, "colour": colour})
    return Box(cx - w / 2 + 0.006, cx + w / 2 - 0.006, cy - d / 2 + 0.006, cy + d / 2 - 0.006, box.z + 0.0030, box.top, box.name + ".bin"), solid

def insert(ctx, on, box, plan, prefix):
    """The bamboo insert that fills a drawer to 3 mm; returns its cells as boxes (floor of the insert, height as before)."""
    w, d = round(box.x1 - box.x0 - 0.006, 3), round(box.y1 - box.y0 - 0.006, 3); cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
    if getattr(ctx, "ids", None) is not None and on not in ctx.ids or there(ctx, on, box): LOG.append((on, box.name, 1, 0, ["insert left out"], [], box)); return []
    ctx.place("small/inside_utensils", on=on, at=(cx, cy, box.z), rot=0, id=f"in_{prefix}_insert", params={"kind": "tray", "plan": plan, "w": w, "d": d})
    return [Box(cx + a, cx + b, cy + c, cy + e, box.z + 0.0005 + TRAY["floor"], box.top, box.name + f".{i}") for i, (a, b, c, e) in enumerate(tray_cells(plan, w, d)[0])]

def has(room, *topics):
    """Does one of these builder parts exist for the room? Then its own things stand there and the stand-ins stay away."""
    d = os.path.join(os.path.dirname(os.path.dirname(HERE)), "layout", room + "_parts"); return any(os.path.exists(os.path.join(d, t + ".py")) for t in topics)

# ------------------------------------------------------------------ the check without Blender
SHORT = "-s" in sys.argv                         # -s: only what is left out or wrong
def _check(rooms):
    import ast, glob, importlib.util, re
    root = os.path.dirname(os.path.dirname(HERE)); sys.modules["inside_kit"] = sys.modules["__main__"]; known = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(root, "layout", "**", "*.py"), recursive=True) if os.path.basename(f) != "inside.py"); bad = 0; total = 0; src = {}
    def params_ok(asset, text, p):
        """Does the module know this kind, and the kind these parameters?"""
        if asset not in tree: tree[asset] = {n.name: n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef)}
        fs = tree[asset]; names = lambda n: {a.arg for a in n.args.args + n.args.kwonlyargs}; b, kind = fs.get("build"), p.get("kind"); anything = b is None or b.args.kwarg
        if kind and f'"{kind}"' not in text and kind not in fs and not any(f'"{kind}"' in open(q, encoding="utf-8").read() for q in glob.glob(os.path.join(root, "assets", os.path.dirname(asset), "*_common.py"))) and (asset, kind) not in (("small/battery", "pack"), ("small/umbrella", "folded")): print("  NO KIND", asset, kind); return 1
        ok = (names(b) if b else {"seed", "kind", "s"}) | (names(fs[kind]) if kind in fs else set())
        lost = [q for q in p if q not in ok and not (kind not in fs and anything)]
        if lost and (asset, kind) not in told: told.add((asset, kind)); print("  parameter not used" if anything else "  NO PARAMETER", asset, kind, lost)
        return 0 if anything else len(lost)
    tree, told = {}, set()
    class Any(dict):
        def __contains__(self, k): return True
        def get(self, k, d=None): return None
    class Ctx:
        def __init__(self): self.ids, self.n, self.mesh, self.items = Any(), set(), {}, list(LATER)
        def place(self, asset, at=(0, 0, 0), rot=0, id=None, on=None, params=None, **kw):
            nonlocal bad
            if id in self.n: print("  TWICE", id); bad += 1
            self.n.add(id); p = dict(params or {}); self.mesh[(asset, repr(sorted(p.items())))] = self.mesh.get((asset, repr(sorted(p.items()))), 0) + 1
            if asset not in src:
                f = os.path.join(root, "assets", asset + ".py"); src[asset] = open(f, encoding="utf-8").read() if os.path.exists(f) else None
            if src[asset] is None: print("  NO ASSET", asset); bad += 1
            else: bad += params_ok(asset, src[asset], p)
            if on and on not in known and not re.search(r"nightstand_|built_in_|^t_", on): print("  NO CABINET", on); bad += 1
    for f in sorted(glob.glob(os.path.join(root, "layout", "*_parts", "inside.py"))):
        room = os.path.basename(os.path.dirname(f))[:-6]
        if rooms and room not in rooms: continue
        LOG.clear(); c = Ctx(); sp = importlib.util.spec_from_file_location("part_" + room, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.place(c); print(f"{room}: {len(c.n)} things, {len(c.mesh)} meshes"); total += len(c.n)
        for on, name, want, got, lost, put, box in LOG:
            err = []
            for i, a in enumerate(put):
                if a[7] > box.top + 1e-5: err.append(f"{a[0].what} too high")
                if any(not (box.x0 - 1e-6 <= x <= box.x1 + 1e-6 and box.y0 - 1e-6 <= y <= box.y1 + 1e-6) for x, y in a[5]): err.append(f"{a[0].what} outside")
                if abs(a[6] - box.z) > 1e-6 and not any(abs(b[7] - a[6]) < 1e-6 and cut(a[5], b[5], 0) for b in put[:i]): err.append(f"{a[0].what} floats")
                for b in put[:i]:
                    if min(a[7], b[7]) - max(a[6], b[6]) > 2e-4 and cut(a[5], b[5], 0): err.append(f"{a[0].what} cuts {b[0].what}")
            bad += len(err)
            if not SHORT or err or lost: print(f"  {on:18s} {name:22s} {got:3d}/{want:<3d}", ("left out: " + ", ".join(lost) if lost else ""), ("ERROR " + "; ".join(err) if err else ""))
    print("total", total, "things,", bad, "problems"); return bad

if __name__ == "__main__": sys.exit(1 if _check([a for a in sys.argv[1:] if a != "-s"]) else 0)
