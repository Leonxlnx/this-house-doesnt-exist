"""Little scenes as somebody left them, for the room dressers: every thing in them stays its own prop. All SETs, flat on one surface, front = -Y (where the person sat or stood).
kind = pocket (what comes out of a pocket at the door: keys, coins, receipt, gum foil), bills (paying them: bill, torn envelope, calculator, pen, glasses), homework (sheet, chewed pencil, eraser, shavings),
night (magazine with reading glasses on it, phone beside it), gaming (two controllers, spare batteries, earbuds), craft (scissors, tape, open felt pens, scraps), office (laptop, notebook, sticky notes, phone, pen),
mail_day (today's letters, one opened, sunglasses beside them). n = 0..1 mirrors the scene and changes colours, seed moves everything a little. Sizes are in the table of cook/lanes/D/small_desk.md."""
import math, random
import hl
META = {"id": "desk_sets", "size": [0.50, 0.32, 0.05], "room": "f1_kitchen"}
# [module, params, x, y, z, turn]: metres and degrees, z = height of what lies below it (0 = the table)
SCENE = {
    "pocket": [("key_ring", {"n": 0}, -0.060, 0.030, 0, 24), ("coins", {"kind": "few", "n": 0}, 0.066, -0.066, 0, 0), ("receipt", {"n": 1}, 0.098, 0.074, 0, -31), ("desk_bits", {"kind": "wrapper"}, -0.040, -0.084, 0, 57), ("wallet", {"n": 0}, 0.226, -0.022, 0, 12)],
    "bills": [("sheet", {"n": 1, "state": "fold"}, -0.060, 0.030, 0, 4), ("mail", {"n": 4}, 0.222, 0.128, 0, -19), ("calculator", {"n": 0}, 0.128, -0.088, 0, -11), ("pen", {"kind": "click", "n": 1}, -0.010, -0.172, 0, 21), ("glasses", {"kind": "reading", "n": 0}, 0.290, -0.110, 0, 148), ("desk_bits", {"kind": "corner"}, 0.352, 0.018, 0, 40)],
    "homework": [("sheet", {"n": 5, "state": "curl"}, 0, 0, 0, -9), ("pen", {"kind": "pencil", "n": 3}, 0.165, -0.030, 0, 66), ("stationery", {"kind": "eraser"}, 0.178, 0.100, 0, -24), ("stationery", {"kind": "sharpener"}, -0.165, 0.110, 0, 35), ("desk_bits", {"kind": "shavings"}, -0.185, 0.035, 0, 0), ("pen", {"kind": "crayon_pencil", "n": 4}, -0.170, -0.085, 0, 103)],
    "night": [("magazine", {"n": 0}, 0, 0, 0, 7), ("glasses", {"kind": "reading", "n": 0, "state": "folded"}, -0.020, -0.045, 0.0062, -23), ("phone", {"n": 1}, 0.185, -0.030, 0, -5), ("clips", {"kind": "band", "n": 0}, 0.176, 0.112, 0, 30)],
    "gaming": [("gamepad", {"n": 1}, -0.090, 0.010, 0, 21), ("gamepad", {"n": 0}, 0.115, 0.040, 0, -34), ("battery", {"kind": "pair"}, 0.030, -0.080, 0, -12), ("earbuds", {"n": 0}, 0.235, -0.050, 0, 15)],
    "craft": [("sheet", {"n": 6, "state": "flat"}, 0, 0.010, 0, 13), ("scissors", {"n": 0}, 0.262, -0.040, 0, 63), ("pen", {"kind": "marker", "n": 2, "cap": False}, -0.182, 0.084, 0, 74), ("pen", {"kind": "marker", "n": 4}, -0.204, -0.078, 0, 96), ("tape", {"kind": "washi", "n": 1}, 0.178, 0.128, 0, 0), ("tape", {"kind": "washi", "n": 0}, 0.236, 0.141, 0, 40), ("desk_bits", {"kind": "scrap", "n": 2}, 0.050, -0.196, 0, -17), ("desk_bits", {"kind": "scrap", "n": 1}, -0.078, -0.202, 0, 38), ("stationery", {"kind": "glue"}, -0.115, 0.196, 0, 9)],
    "office": [("laptop", {"n": 0}, 0, 0.040, 0, 3), ("notebook", {"kind": "spiral", "n": 0, "state": "open"}, 0.295, 0.000, 0, -10), ("pen", {"kind": "click", "n": 0}, 0.300, -0.020, 0.0102, 58), ("note", {"kind": "pad"}, -0.225, 0.094, 0, 9), ("phone", {"n": 0}, -0.225, -0.050, 0, -6), ("clips", {"kind": "clip"}, -0.196, 0.168, 0, 70)],
    "mail_day": [("mail", {"kind": "stack"}, 0, 0.010, 0, 6), ("mail", {"n": 4}, 0.258, -0.076, 0, 41), ("magazine", {"n": 1}, -0.282, 0.020, 0, -4), ("glasses", {"kind": "sun", "n": 0}, 0.246, 0.122, 0, 196)],
}

def build(ctx, seed=0, kind="pocket", n=0):
    root = ctx.root("desk_set"); r = random.Random(seed * 13 + n * 5 + 1); flip = -1 if n % 2 else 1
    for i, (mod, params, x, y, z, a) in enumerate(SCENE[kind]):
        p = dict(params)
        if n % 2 and "n" in p and mod in ("gamepad", "phone", "pen", "wallet", "calculator", "glasses", "notebook", "scissors", "laptop"): p["n"] += 1
        o = hl.load_asset(f"small/{mod}").build(ctx, seed=seed + i, **p); o.parent = root; k = 0 if z else 1                   # what lies on something else keeps its place
        o.location = (flip * x + k * r.uniform(-0.003, 0.003), y + k * r.uniform(-0.003, 0.003), z); o.rotation_euler = (0, 0, math.radians(flip * a + r.uniform(-3, 3))); o.name = f"{mod}_{i}"
    return root
