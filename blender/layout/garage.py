"""Garage (interior x 16.10-22.90, y 1.30-8.30, slab at -0.40, ceiling 2.75). The SUV stands in the east bay with its nose to the north, the west bay is empty: the pickup is at the lumber yard, its oil spot is not.
North wall: water heater, workbench under the pegboard, tool chest, freezer, back door. West wall: the three bikes on their hooks, door to the house with its landing (x 16.10-16.96, y 3.10-4.40), two shelves. East wall: mower, skis, window, rakes, ladder, snow shovel.
World metres; rot about +Z, assets face -Y at rot 0 (90 = faces +X, -90 = faces -X, 180 = faces +Y). Opener, wall button, photo eyes and lamps are part of the shell (blender/shell/openings.py). What lies in the drawers and the dirt and scribbles come from the parts of lane D (inside, traces), which run after this file.
`python cook/tools/layoutcheck.py garage` measures it without Blender."""
import math, os
import hl
G, E = -0.40, 0.0005                                     # slab; loose things stand half a millimetre above their support
W, X1, S, N = 16.10, 22.90, 1.30, 8.30                   # inner wall faces; the concrete stem stands 12 mm proud up to 0.13 above the slab
STEM = 0.012
P, B, T, LF, M = "garage/storage", "garage/bench_things", "garage/peg_tools", "garage/garage_life", hl.load_asset; GW, GS = "garage/gd_wall", "garage/gd_store"          # the last two: blender/assets/garage/gd_*.py (cook/lanes/E/detail_small.md)
BENCH = (18.20, N - STEM - 0.305 - 0.003, G + 0.915)     # middle of the bench, height of its top
RADIO, CHARGER = (0.600, 0.175, -13), (0.905, 0.150, -9)          # on the bench: x, y, turn (their cords need it again)

TILT = (0.6, -1.1, 1.4, -0.8, 0.5, -0.3, 1.0, -0.5, 0.9, 0.7, -0.4)      # degrees out of plumb for a tool on a single hook; the free room of peg_plan.py holds up to 1.4

def _put(ctx, a, kind, id, at, rot=0, on=None, open=None, seed=None, **p):
    ctx.place(a, at=at, rot=rot, id=id, on=on, open=open, seed=seed, params={"kind": kind, **p} if kind else p)

def bench(ctx):
    """2.20 m of bench, its front edge at y 7.68. Lately: the porch step, and a remote that needs a cell."""
    b = "workbench"; ctx.place("garage/workbench", at=(BENCH[0], BENCH[1], G), id=b); z = 0.915 + E; q = lambda kind, id, x, y, rot=0, h=0.0, **k: _put(ctx, B, kind, id, (x, y, z + h), rot, on=b, **k)
    ctx.place("garage/vise", on=b, at=(-0.800, -0.251, 0.9152), id="vise", open={"vise jaw": 0.385}); _put(ctx, B, "offcut", "vise_offcut", (0.004, -0.05925, 0.0832), (0, 2.0, 0), on="vise")
    q("drill", "drill", -0.330, -0.060, 38); q("charger", "drill_charger", *CHARGER); q("brush_mug", "brush_mug", -0.525, 0.215, 40); q("radio", "garage_radio", *RADIO)
    for n, (x, y, note, fill) in enumerate(((-0.020, 0.230, "j_8", 0.62), (0.081, 0.237, "j_washers", 0.35), (0.187, 0.226, "j_what", 0.80), (0.318, 0.234, "j_brass", 0.22))): q("jar", f"jar_{n}", x, y, (6, -14, 21, -3)[n], note=note, fill=fill, seed=n)
    q("step_note", "step_note", -0.040, -0.165, 8); q("book", "bk_porches", -0.245, 0.137, -9, n=0); q("book", "bk_engine", 0.955, -0.135, 24, n=1); q("hand_plane", "hand_plane", -0.590, -0.045, 11)
    _put(ctx, "small/fasteners", "screw_box", "bench_screw_box", (0.215, 0.085, z), 31, on=b, fill=0.6); _put(ctx, "small/fasteners", "screws", "bench_screws", (0.215, -0.035, z), 12, on=b, n=7, r=0.065, seed=3)
    _put(ctx, "small/pen", "pencil", "bench_pencil", (-0.015, -0.115, z + 0.0068), 34, on=b, n=1)          # no tape measure anywhere in here: everybody has been looking for it since Thursday (it lies in the dining room)
    q("remote_open", "garage_remote_2", 0.440, -0.140, 26); q("remote_cover", "garage_remote_cover", 0.512, -0.092, -41); _put(ctx, "small/hand_tools", "screwdriver", "bench_driver", (0.440, -0.235, z), 9, on=b, n=3)
    q("teacup", "doll_cup_glue", 0.345, 0.115, 63); q("glue_bottle", "wood_glue", 0.405, 0.150, -22); q("caps_tin", "caps_tin", 0.740, 0.015, 14)
    for n, (x, y, r) in enumerate(((0.660, -0.045, 10), (0.690, -0.085, 72), (0.640, -0.098, 140))): q("cap", f"loose_cap_{n}", x, y, r, amber=n < 2, seed=n)
    for n, (x, y, r) in enumerate(((-0.985, 0.205, 8), (-0.975, 0.080, -6), (-0.995, -0.140, 81))): q("scrap", f"bench_scrap_{n}", x, y, r, n=n, seed=n)
    _put(ctx, "small/gloves", "work", "bench_gloves", (-0.757, 0.160, z), 118, on=b)
    # lower board: what is used twice a year
    z = 0.2365 + E; c = lambda a, kind, id, x, y, rot=0, h=0.0, **k: _put(ctx, a, kind, id, (x, y, z + h), rot, on=b, **k)
    c("small/extension_cord", "reel", "bench_cord_reel", -0.800, 0.020, 14); c("small/paint_things", "tray", "bench_paint_tray", -0.330, 0.050, -7); c("small/paint_things", "roller", "bench_roller", -0.330, 0.050, 171, h=0.052)
    c("small/bucket", "plain", "bench_bucket", 0.080, 0.040, 25, colour="orange"); c("small/power_strip", None, "bench_power_strip", 0.440, -0.110, 5, n=1, loose=True); c("small/tape_rolls", "duct", "bench_duct", 0.350, 0.110, 30, left=0.4); c("small/old_things", "tin", "bench_tin", 0.560, 0.110, -12)
    for n, (x, y, r) in enumerate(((0.795, 0.085, 4), (0.858, -0.070, -5), (0.925, 0.120, 31))): c(B, "scrap", f"wood_left_{n}", x, y, r, n=3 + n % 2, seed=5 + n)

def wall_of_tools(ctx):
    """Board 2.24 x 1.02 m; its lower edge (z 0.768) stays above the outlet (cover plate up to 0.758) whose two places feed the radio and the charger."""
    x0, z0 = 18.20, 1.276; ctx.place("garage/pegboard", at=(x0, N, z0), id="pegboard"); pp = M("garage/peg_plan")
    for n, (id, kind, par, x, z, *_r) in enumerate(pp.PLAN):
        hx, hz = pp.hole(x, z); _put(ctx, T, kind, f"peg_{id}", (x0 + hx, N - pp.FACE, z0 + hz + pp.WIRE), (0, TILT[n % len(TILT)] if _r[0] == "one" else 0, 0), seed=n % 3, **par)
    _put(ctx, B, "shop_light", "shop_light", (18.33, 7.60, 2.75), 2)

def north(ctx):
    ctx.place("garage/water_heater", at=(W + 0.400, N - STEM - 0.312 - 0.030, G), id="water_heater", params={"up": 2.75 - G})
    ctx.place("garage/tool_chest", at=(19.760, N - 0.065 - 0.235, G), id="tool_chest", rot=1.0); h = 1.3140 + E
    _put(ctx, "small/gloves", "work", "chest_gloves", (0.150, 0.070, h), -35, on="tool_chest", seed=1, single=True); _put(ctx, "small/tape_rolls", "masking", "chest_masking", (-0.190, 0.040, h), 0, on="tool_chest", left=0.5); _put(ctx, "small/flashlight", "metal", "chest_flashlight", (-0.045, -0.045, h), 17, on="tool_chest"); _put(ctx, "small/bottles", "oil_spray", "chest_oil_spray", (-0.050, 0.125, h), 64, on="tool_chest", cap=False)          # the lid of the chest reaches from y -0.093 to 0.220
    _put(ctx, B, "plate", "old_plate", (W, 4.700, 1.790), 90)          # over the schedule since the electrical panel hangs in its place
    _put(ctx, P, "charcoal", "charcoal", (21.432, 8.150, G + E), -6); _put(ctx, "small/garden_things", "watering_can", "garage_watering_can", (22.715, 8.010, G + E), 98, n=1)          # both sides of the back door, out of the way of its leaf (hinge x 22.5, opens to the south)
    # freezer with the week's dinner; the good stuff lies on top, the thing without a date at the bottom
    F = "garage/freezer"; f = "freezer"; ctx.place(F, at=(20.770, N - STEM - 0.066 - 0.280, G), id=f, params={"kind": "chest"}); fz = M(F); x0, x1, y0, y1, z = fz.INSIDE; z += E; u = fz.STEP[4] + E; q = lambda kind, id, x, y, h, rot=0, **k: _put(ctx, F, kind, id, (x, y, h), rot, on=f, **k)
    q("pizza", "frozen_pizza_a", -0.252, -0.020, z, 3); q("pizza", "frozen_pizza_b", -0.246, 0.012, z + 0.0372, -5); q("bag", "freezer_bag_corn", -0.292, -0.108, z + 0.0745, 8, label="f_corn"); q("peas", "frozen_peas", -0.258, 0.108, z + 0.0745, 82)
    q("bag", "freezer_bag_what", 0.040, 0.105, z, 12, label="f_what", seed=1); q("bag", "freezer_bag_patties_a", 0.030, -0.110, z, 95, label="f_patties", seed=2); q("bag", "freezer_bag_patties_b", 0.040, -0.105, z + 0.0360, 72, label="f_patties", seed=3); q("loaf", "freezer_heels", 0.100, 0.090, z + 0.0447, 82)
    q("bag", "freezer_bag_chili", -0.275, 0.000, z + 0.1190, -13, label="f_chili", seed=4); q("bag", "freezer_bag_stock", 0.060, -0.125, z + 0.0725, 88, label="f_stock", seed=5)
    q("ice_cream", "ice_cream", 0.318, -0.120, u, -20); q("waffles", "frozen_waffles", 0.318, 0.085, u, 84)
    q("magnet", "harbor_point_magnet", -0.090, -0.2803, 0.590, (0, -7, 0)); h = 0.8490 + E; _put(ctx, "small/clothes", "cap", "freezer_cap", (-0.250, 0.060, h), -150, on=f, color=1); _put(ctx, "small/parcel", None, "freezer_parcel", (0.190, 0.050, h), 14, on=f, size="s", open=True, paper=False, label="c", dent=0.4); _put(ctx, "small/drink_bottles", "steel", "freezer_bottle", (-0.040, -0.130, h), 33, on=f, color=2)

def west(ctx):
    """Two shelves of 2x4 studs, bikes, everything on the way into the house."""
    x = W + 0.2435
    for i, y in enumerate((5.575, 6.845)): ctx.place("garage/shelf", at=(x, y, G), rot=90, id=("shelf_a", "shelf_b")[i], seed=i)
    sh, bn = M("garage/shelf"), M(P).BIN; L = [z + E for z in sh.LEVELS]; q = lambda s, a, kind, id, lv, u, v, rot=0, h=0.0, **k: _put(ctx, a, kind, id, (u, v, L[lv] + h), rot, on=s, **k)
    def tote(s, name, lv, u, v, rot, label, fill, lid=True, clear=True):
        q(s, P, "bin", name, lv, u, v, rot, label=label, fill=fill, clear=clear)
        if lid: q(s, P, "bin_lid", name + "_lid", lv, u, v, rot, h=bn["lid_at"])
    # left shelf (seen from the car): the cooler half of the league borrows
    a = "shelf_a"; q(a, P, "cooler", "cooler", 0, -0.232, -0.010, 3); q(a, P, "moving_box", "box_clock", 0, 0.352, -0.020, -6, size="s", note="c_clock")
    tote(a, "bin_lights", 1, -0.296, -0.012, 0, "t_lights", "lights", lid=False); aj = M(P).AJAR; q(a, P, "bin_lid", "bin_lights_lid", 1, -0.2944, -0.009 + aj[2], (-aj[0], 0, 0), h=aj[1])          # does not close over the cables: its front edge stands 4.6 degrees up
    tote(a, "bin_skirt", 1, 0.297, 0.004, 0, "t_skirt", "cloth"); tote(a, "bin_ski", 2, -0.298, 0.006, 0, "t_ski", "gear", clear=False)
    q(a, P, "camp_stove", "camp_stove", 2, 0.300, -0.010, 4); q(a, P, "tent_bag", "tent_bag", 2, 0.2755, 0.0195, -3, h=0.1090)
    q(a, P, "moving_box", "box_slides", 3, -0.355, 0.005, 3, size="s", note="c_slides"); q(a, "small/parcel", None, "attic_box", 3, -0.330, 0.010, -9, h=0.3060, size="m", mark="attic", label="a"); K = "garage/ski"
    for n, (u, v, r, sd, w) in enumerate(((0.020, -0.050, -9, -1, "mark"), (0.150, -0.035, 6, 1, "mark"), (0.335, -0.030, 22, 1, "jess"), (0.4745, 0.010, -12, -1, "jess"))): q(a, K, "boot", f"ski_boot_{n}", 3, u, v, r, side=sd, who=w)
    # right shelf: paint, cables, children's clothes
    b = "shelf_b"
    for n, (u, v, r, note, drip) in enumerate(((-0.470, -0.090, 12, "p_hall", "sage"), (-0.272, -0.105, -25, "p_trim", "paint_white"), (-0.383, 0.092, 48, "p_kitchen", "cream"))): q(b, P, "paint_can", f"paint_{n}", 0, u, v, r, note=note, drip=drip, seed=n)
    _put(ctx, "small/paint_things", "can_small", "paint_quart", (-0.470, -0.090, L[0] + 0.1848), 80, on=b); q(b, P, "oil_bottle", "oil_a", 0, -0.085, -0.100, 16); q(b, P, "oil_bottle", "oil_b", 0, -0.060, 0.030, -31, open=True); q(b, P, "fuel_can", "fuel_can", 0, 0.160, -0.040, -14)
    q(b, "small/garden_things", "pot_stack", "pot_stack", 0, 0.455, 0.080, 40, n=4); q(b, "small/garden_things", "seed_packet", "seed_packet", 0, 0.330, 0.120, -22, n=2, torn=True)
    q(b, P, "bin", "bin_cables", 1, -0.290, -0.006, 0, label="t_cables", fill="cables"); q(b, "small/old_things", "cassette", "cassette_94", 1, -0.260, -0.030, 38, h=0.1774, seed=1); tote(b, "bin_nora", 1, 0.293, 0.002, 0, "t_nora", "cloth")
    q(b, P, "moving_box", "box_kitchen", 2, -0.365, 0.005, 4, size="s", note="c_kitchen"); tote(b, "bin_theo", 2, 0.250, -0.004, 0, "t_theo", "cloth", clear=False)
    q(b, P, "moving_box", "box_jess", 3, -0.310, 0.004, -3, size="m", note="c_jess", dust=True); q(b, P, "moving_box", "box_photos", 3, 0.275, -0.006, 4, size="m", note="c_photos", dust=True); q(b, "small/magazine", None, "bin_magazine", 2, 0.210, -0.030, 23, h=bn["stack"], n=1); q(b, P, "sled", "sled", 3, 0.020, 0.000, 2, h=0.3322)
    # floor before and between them
    _put(ctx, P, "recycling", "recycling", (16.425, 4.690, G + E), 4); r = "recycling"; R = "small/parcel"
    _put(ctx, R, None, "recycle_box_a", (-0.070, 0.020, 0.0085), 82, on=r, size="s", open=True, paper=False, label="b", dent=0.5); _put(ctx, R, None, "recycle_box_b", (0.100, 0.010, 0.0085), 96, on=r, size="s", paper=False, label="a", dent=0.9, seed=1); _put(ctx, R, None, "recycle_box_c", (0.010, 0.000, 0.1375), -4, on=r, size="m", open=True, paper=False, label="c", dent=0.7)
    ctx.place("small/fire_extinguisher", at=(W, 4.720, G + 0.75), rot=90, id="garage_extinguisher", params={"bracket": True}); _put(ctx, B, "schedule", "otters_schedule", (W, 4.700, 1.370), (0, -1.2, 90))
    _put(ctx, P, "dog_food", "dog_food", (W + STEM + 0.105, 2.835, G + E), 87); _put(ctx, "small/shoes", "boots", "garage_boots", (16.330, 4.255, -0.02 + E), 74, seed=1); _put(ctx, "small/dog_things", "rope", "garage_dog_rope", (16.780, 3.225, -0.02 + E), 38)
    ctx.place("small/doormat", at=(16.500, 3.715, -0.02 + E), rot=91.5, id="garage_doormat", params={"w": 0.75, "d": 0.45}, scale=(1, 1, 0.62)); _put(ctx, "small/shoes", "sneakers", "theo_cleats", (16.800, 4.270, -0.02 + E), 112, size=0.62, color=2, seed=2)          # 11 mm mat: the leaf passes 18 mm over the floor
    for n, (y, roll) in enumerate(((2.310, -1.0), (2.590, 2.5))): _put(ctx, "small/wall_things", "hook", f"garage_hook_{n}", (W, y, 1.330), (0, roll, 90), n=1)
    _put(ctx, "small/on_hook", "tote", "garage_tote", (W + 0.0525, 2.310, 1.3575), 90, art=1); _put(ctx, "small/drink_bottles", "water", "bottle_missed", (16.830, 4.560, G + E), 63, level=0.0)
    ctx.place("small/step_stool", at=(16.930, 7.130, G + E), rot=81, id="garage_stool")

def bikes(ctx):
    """All three on the west wall, front wheel over a hook: jess by the big door, then nora, theo by the door to the house. Three heights, so that the handlebars pass each other; the lowest wheel is 25 cm over the slab, the broom goes under it."""
    for kind, y, h in (("jess", 1.760, 1.140), ("nora", 2.270, 1.340), ("theo", 2.710, 0.960)): ctx.place("fine/u_bike_wall", at=(W, y, G + h), rot=90, id="wall_bike_" + kind, params={"kind": kind})          # not bike_<kind>: spec/moves/garage.json hides "bike_theo" by its name and would take the one on the wall as well

def east(ctx):
    """Only 80 cm between car and wall: flat things, and the mower for which there is no better place."""
    ctx.place("garage/mower", at=(22.590, 2.080, G + 0.0054), rot=1.5, id="lawn_mower"); K = "garage/ski"; sk = M(K); y = 3.500; _put(ctx, K, "rack", "ski_rack", (X1, y, G + sk.RACK_Z), -90)
    for who, g, kind, par, yaw in (("mark", 0, "pair", {"who": "mark"}, 2), ("kid", 1, "pair", {"who": "kid"}, -3), ("poles", 2, "poles", {}, 4)): _put(ctx, K, kind, "skis_" + who, (X1 - sk.LEAN[1][who] - (0.0165 if who == "poles" else 0), y - sk.GAPS[g], G + E), (-sk.LEAN[0], 0, -90 + yaw), **par)
    Y = "garage/yard_tools"; yt = M(Y); y, z = 5.930, G + 1.500; _put(ctx, Y, "rail", "yard_rail", (X1, y, z), -90)
    for x, kind in yt.RAIL: _put(ctx, Y, kind, f"yard_{kind}", (X1 - yt.FACE, y - x, z + yt.WIRE), -90)
    Q = "garage/ladder"; a, d, h = M(Q).LEAN; _put(ctx, Q, "step6", "step_ladder", (X1 - d - 0.006, 6.840, G + h), (-a, 0, -90 + 2)); _put(ctx, Q, "hooks", "ladder_hooks", (X1, 5.950, 2.180), -90)
    a, d, h = yt.LEAN; _put(ctx, Y, "snow_shovel", "snow_shovel", (X1 - d - 0.012, 7.330, G + h), (-a, 0, -90 - 5))
    _put(ctx, "small/balls", "soccer", "garage_soccer_ball", (22.745, 1.450, G + E), 40); _put(ctx, "small/balls", "basketball", "garage_basketball", (22.470, 1.500, G + E), 115); _put(ctx, "small/balls", "baseball", "garage_baseball", (22.255, 1.450, G + E), 20); _put(ctx, "small/balls", "tennis", "garage_tennis_ball", (22.120, 4.830, G + E), 10)
    _put(ctx, P, "flat_boxes", "flat_cartons", (X1 - 0.137, 4.690, G + 0.0012), (-12, 0, -90 + 2), n=4)          # on the way to the recycling center since November
    car = "car_suv"          # lane C builds it; until then the east bay is empty
    if os.path.exists(f"{hl.ROOT}/blender/assets/outside/{car}.py"): ctx.place(f"outside/{car}", at=(20.950, 4.100, G), rot=179.2, id="car_suv")          # its bumper stands 13 cm behind the hinges of the big door (until 27 Dec it was 4 mm inside them)

def floor(ctx):
    _put(ctx, B, "floor_mark", "oil_spot", (18.610, 4.150, G), 24, n=0); _put(ctx, B, "cardboard", "oil_cardboard", (18.710, 4.050, G + 0.0006), 13)
    _put(ctx, B, "floor_mark", "tyre_mark_a", (17.780, 2.700, G), 91, n=1); _put(ctx, B, "floor_mark", "tyre_mark_b", (19.380, 2.450, G), 88, n=1)
    _put(ctx, B, "heap", "swept_heap", (17.620, 7.180, G + 0.0004), 40); _put(ctx, "small/brooms", "dustpan", "garage_dustpan", (17.960, 7.080, G + E), -118); ctx.place("small/brooms", at=(17.665, 7.675 - 0.153, G + E), rot=(-9, 0, -3), id="garage_broom", params={"kind": "broom"})          # leans on the edge of the bench (0.915 high, handle 0.151 behind the head there), the heap is still waiting

def _nailed(ctx, pins, kind, id, at, rot, L=0.034, hook=False, roll=0.0, seed=None, **p):
    """What hangs on a nail (or screw hook) in the wall; pins collects the nails of each wall, _nails puts them in as one mesh. L: long enough for the loop, which stands `thickness of the thing + 4 mm` in front of the wall."""
    pins.setdefault(rot, []).append((*at, L, hook)); _put(ctx, LF, kind, id, (at[0], at[1], at[2] + M(LF).NAIL), (0, roll, rot), seed=seed, **p)

def _nails(ctx, pins):
    for rot, spots in pins.items():
        x, y, z = spots[0][:3]; a = math.radians(rot); u = lambda p: round((p[0] - x) * math.cos(a) + (p[1] - y) * math.sin(a), 4); ctx.place(LF, at=(x, y, z), rot=rot, id=f"wall_nails_{rot % 360}", params={"kind": "nail", "spots": [(u(p), round(p[2] - z, 4), p[3], p[4]) for p in spots]})

def walls(ctx):
    """What came up on nails in twelve years: over the freezer the winter tyres, by the big door the camping chairs and the wreath of last Christmas."""
    lf, pins = M(LF), {}; x, z = 20.785, 1.500; _put(ctx, LF, "tyre_rack", "tyre_rack", (x, N, z))
    for n, (note, spin, flip) in enumerate((("w_rf", -9, False), ("w_lf", 24, False), ("w_rr", 163, True), ("w_lr", 6, False))): _put(ctx, LF, "tyre", f"winter_tyre_{n}", (x + lf.SPOTS[n], N + lf.SEAT[0], z + lf.SEAT[1]), note=note, spin=spin, flip=flip, seed=n)
    _nailed(ctx, pins, "calendar", "shop_calendar", (20.150, N, 1.6650), 0, 0.016, roll=0.7); _put(ctx, LF, "thermometer", "garage_thermometer", (21.390, N, 1.360), (0, -2.0, 0))
    pins[0].append((21.375, N, 1.150, 0.018, False)); _put(ctx, "small/household_bits", "fly_swatter", "garage_fly_swatter", (21.375, N - 0.006, 1.1493), (0, 1.5, 0), colour="mint", hung=True)
    _nailed(ctx, pins, "camp_chair", "camp_chair_a", (X1, 1.610, 1.850), -90, 0.080, True, seed=1); _nailed(ctx, pins, "camp_chair", "camp_chair_b", (X1, 1.815, 1.835), -90, 0.080, True, roll=1.2, seed=4, cell="blue", length=0.82)
    _nailed(ctx, pins, "wreath", "christmas_wreath", (X1, 2.300, 1.860), -90, 0.048, roll=-4); _nailed(ctx, pins, "cord_coil", "garage_cord_coil", (X1, 2.770, 1.700), -90, 0.055, True, seed=2); _nailed(ctx, pins, "scraper", "ice_scraper", (X1, 2.990, 1.480), -90)
    # west wall, between the corner and the door to the house: rods over everything, below them what goes to the lake
    y, z = 2.200, 1.920; _put(ctx, LF, "rod_rack", "rod_rack", (W, y, z), 90); _put(ctx, LF, "rod", "fishing_rod_a", (W + 0.042, y - 0.020, z), 90, n=0); _put(ctx, LF, "rod", "fishing_rod_b", (W + 0.044, y + 0.035, z - 0.115), 90, n=1, flip=True, seed=1)
    _nailed(ctx, pins, "vest", "life_jacket", (W, 1.720, 1.300), 90, seed=3); _put(ctx, LF, "bungees", "bungee_cords", (W - 0.0021, 2.5876, 1.3603), 90)
    _nails(ctx, pins); a, d, h = lf.BAT; _put(ctx, LF, "bat", "old_bat", (W + d, 1.390, G + h), (-a, 0, 90 + 5))

def leaning(ctx):
    """In the gap of 12 cm between bench and chest: rest of the trim from the porch, a two by two, a water pipe. All stand on their lower back edge."""
    lf = M(LF); y0 = lambda d: N - d; a, d, h = lf.lean(1.62, 0.018, 12); s, c = math.sin(math.radians(a)), math.cos(math.radians(a)); x = 19.3505
    _put(ctx, LF, "stick", "trim_rest", (x, y0(d), G + h + E), (-a, 0, 0), L=1.62, w=0.057, t=0.018, cell="aged_white")
    k = 0.009 + 0.019 + 0.001; u = ((0.019 - 0.009 - k) * s) / c; _put(ctx, LF, "stick", "two_by_two", (x + 0.004, y0(d) - k * c + u * s, G + 0.019 * s + E), (-a, 0, 0), L=1.20, w=0.038, t=0.038, cell="@garage_lumber", seed=1)          # in front of the board, 1 mm of air
    a, d, h = lf.lean(1.85, 0.0268, 9); _put(ctx, LF, "pipe", "water_pipe", (19.3975, y0(d), G + h + E), (-a, 0, 0), L=1.85)

def life(ctx):
    """The rest of a Saturday: what was put down, dropped, blown in."""
    b = "workbench"; z = 0.915 + E; q = lambda a, kind, id, x, y, rot=0, h=0.0, **k: _put(ctx, a, kind, id, (x, y, z + h), rot, on=b, **k)
    q("kitchenware/mug", "classic", "bench_mug", 0.640, -0.205, 158, print="mug_beetle", used=True); _put(ctx, LF, "safety_glasses", "safety_glasses", (0.004, -0.015, 0.0250), 21, on="bk_porches")
    q(LF, "sand_block", "sand_block", 0.765, -0.205, 12); q(LF, "sand_sheet", "sand_sheet", -0.625, -0.225, -16); q(LF, "shavings", "plane_shavings", -0.470, -0.195, 9, spread=0.065, seed=2); q(LF, "slip", "lumber_slip", 0.262, -0.200, 8); q(LF, "towel_roll", "shop_towels", 0.015, 0.085, -37)
    q("small/tape_rolls", "masking", "bench_masking", 0.350, 0.015, 40, left=0.25, seed=2)
    for n, (x, y, r) in enumerate(((0.158, -0.172, 41), (0.177, -0.248, -78))): q(LF, "ear_plug", f"ear_plug_{n}", x, y, r)
    for n, (x, y, R) in enumerate(((0.101, 0.002, 0.0095), (0.119, 0.021, 0.0095), (0.127, 0.150, 0.0125))): q(LF, "washer", f"bench_washer_{n}", x, y, 0, R=R)
    # opener on the front apron between the leg and the drawer, two caps that missed the tin
    x, y = BENCH[0] + 0.215, BENCH[1] - 0.285; _put(ctx, LF, "bottle_opener", "bottle_opener", (x, y, G + 0.822), (0, 1.5, 0)); _put(ctx, B, "cap", "floor_cap_0", (x + 0.030, 7.585, G + E), 20, amber=True, seed=4); _put(ctx, B, "cap", "floor_cap_1", (x - 0.105, 7.790, G + E), 130, amber=False, seed=5)
    _put(ctx, LF, "bug_spray", "bug_spray", (0.385, -0.150, 0.8490 + E), -24, on="freezer"); _put(ctx, "small/coins", "penny", "freezer_penny", (-0.030, 0.090, 0.8490 + E), 0, on="freezer", n=1)
    # floor
    _put(ctx, LF, "shop_vac", "shop_vac", (17.105, 2.420, G + E), 52)          # rolled aside after the pickup was cleaned; its hose keeps to its casters
    _put(ctx, LF, "tackle_box", "tackle_box", (16.320, 1.720, G + E), 90); _put(ctx, LF, "jug", "washer_fluid", (22.790, 5.200, G + E), -70, level=0.45); _put(ctx, P, "ice_melt", "ice_melt", (22.800, 7.722, G + E), -88)
    for n, (x, y, c, sp) in enumerate(((17.240, 1.480, 7, 0.26), (21.180, 1.460, 5, 0.30), (21.960, 1.640, 3, 0.18))): _put(ctx, LF, "leaves", f"blown_leaves_{n}", (x, y, G), (0, 0, (12, -8, 47)[n]), n=c, spread=sp, seed=n + 1)
    _put(ctx, LF, "pop_stick", "pop_stick", (17.400, 4.940, G + E), 67); _put(ctx, "small/family_soft", "sock", "garage_sock", (17.115, 3.330, -0.21 + E), 118, seed=2); _put(ctx, "small/rest_bits", "dart", "garage_dart", (22.640, 3.010, G + E), 33, colour="blue"); _put(ctx, "small/balls", "pingpong", "garage_pingpong", (18.870, 7.830, G + E), 0)
    # round the bike of Theo and wherever something rolled to
    _put(ctx, "small/hand_tools", "pliers", "floor_cutter", (18.225, 5.795, G + E), 48, n=2); _put(ctx, LF, "washer", "floor_washer", (18.192, 5.935, G + E), 0, R=0.0085); _put(ctx, B, "scrap", "floor_scrap", (17.365, 7.785, G + E), 63, n=1, seed=9); _put(ctx, LF, "leaves", "blown_leaves_3", (16.215, 1.760, G), (0, 0, 101), n=3, spread=0.09, seed=6)
    _put(ctx, "small/balls", "bouncy", "garage_bouncy_ball", (16.640, 5.060, G + E), 77, color=2); _put(ctx, "small/coins", "dime", "floor_dime", (20.165, 7.455, G + E), 31); _put(ctx, "small/pen", "permanent", "freezer_marker", (0.105, -0.195, 0.8490 + E), 13, on="freezer")          # the marker the bags were labelled with
    q("small/pen", "pencil", "scrap_pencil", -1.000, 0.208, 17, h=0.0380, n=2)
    _put(ctx, "food/pack_soda", "rootbeer", "bike_soda", (18.965, 5.700, G + E), 75, opened=True, level=0.0); _put(ctx, "small/bottles", "glass_cleaner", "garage_glass_cleaner", (20.330, 6.780, G + E), -125, level=0.35); _put(ctx, "small/light_bulbs", "bulb", "dead_bulb", (0.060, 0.0, 0.4835), 24, on="garage_stool", n=2)

def cords(ctx):
    """Radio and charger share the outlet over the left end of the bench, their cords lie along the wall behind everything; the freezer has its own outlet. Pull a plug and the thing is dead."""
    C, (bx, by, bz), cd, y = "kitchen/appliance_cord", BENCH, M(B).CORD, N - 0.0056
    def run(id, of, o, pts, exit, **k): ctx.place(C, at=o, id=id, params={"path": [(round(p[0] - o[0], 4), round(p[1] - o[1], 4), round(p[2] - o[2], 4)) for p in pts], "of": of, "exit": exit, **k})
    def out(at, e): a = math.radians(at[2]); return (at[0] + e[0] * math.cos(a) - e[1] * math.sin(a), at[1] + e[0] * math.sin(a) + e[1] * math.cos(a), e[2] + E)
    on = lambda pts: [(bx + p[0], by + p[1], bz + (p[2] if len(p) > 2 else 0.0032)) for p in pts]; X = 17.5618
    o = (X, y, 0.7000 - 0.0178 + 0.0040); L = on([(-0.6380, 0.2790, 0.0900), (-0.6360, 0.2880, 0.0350), (-0.6180, 0.2925, 0.0060), (-0.550, 0.2928), (-0.300, 0.2920), (0.0, 0.2930), (0.300, 0.2922), (0.560, 0.2945), (0.800, 0.2925), (0.900, 0.2925), (0.9480, 0.2880), (0.9660, 0.2720, 0.0060), (0.9620, 0.2500, 0.0120), out(CHARGER, cd["charger"])])
    run("cord_charger", "drill_charger", o, [(X, y - 0.0170, o[2] - 0.0410)] + L, cd["charger"], earth=False, r=0.0028, floor=round(bz + 0.0032 - o[2], 4))
    o = (X, y, 0.7000 + 0.0178 + 0.0040); L = on([(-0.6382, 0.2484, 0.2028), (-0.6340, 0.2364, 0.1808), (-0.6200, 0.2344, 0.1268), (-0.6040, 0.2464, 0.0568), (-0.5920, 0.2664, 0.0118), (-0.5680, 0.2784), (-0.460, 0.2815), (-0.300, 0.2812), (-0.120, 0.2818), (0.080, 0.2806), (0.260, 0.2816), (0.420, 0.2810), (0.4780, 0.2850), (0.5120, 0.2865, 0.0080), (0.5240, 0.2740, 0.0200), out(RADIO, cd["radio"])])
    run("cord_radio", "garage_radio", o, [(X, y - 0.0520, o[2])] + L, cd["radio"], earth=False, straight=True, r=0.0026, floor=round(bz + 0.0030 - o[2], 4))
    o = (20.0000, y, 0.7000 - 0.0178 + 0.0040); run("cord_freezer", "freezer", o, [(o[0] + a, o[1] + b, o[2] + c) for a, b, c in ((0, -0.0170, -0.0410), (0.002, -0.018, -0.200), (0.015, -0.024, -0.480), (0.055, -0.034, -0.780), (0.130, -0.040, -0.960), (0.220, -0.044, -1.020), (0.300, -0.050, -1.000), (0.335, -0.048, -0.978), (0.350, -0.0674, -0.9662))], (-0.420, 0.285, 0.120), r=0.0036, mat="k_rubber_black")

def details(ctx):
    """28 Dec: what makes it the garage of a well kept house. North wall: a long shelf with five equal boxes over the pegboard, cabinet for small parts and the electrical panel beside it (upper edges in line with the board, over the pipe of leaning()).
    Straps on the water heater, reel over the free bay, rack with three equal totes under the ceiling in front of the car (deck 2.41 over the slab), ladder on the two hooks of the east wall, wheel stops 2 cm in front of the tyres, shelf with three helmets over the bikes, mat before the bench, drain."""
    _put(ctx, GW, "shelf", "bench_shelf", (18.200, N, 1.960), 0)
    for n, l in enumerate(("paint", "sanding", "plumbing", "electric", "garden")): _put(ctx, GS, "box", "bench_box_" + l, (round(-0.860 + 0.430 * n, 3), -0.1650, E), 0, on="bench_shelf", label=l)
    _put(ctx, GW, "drawers", "parts_cabinet", (19.455, N, 1.620), 0); _put(ctx, GW, "panel", "electrical_panel", (19.790, N, 1.550), 0, up=1.200)
    _put(ctx, GW, "straps", "heater_straps", (W + 0.400, N - STEM - 0.312 - 0.030, G), 0); _put(ctx, GW, "reel", "cord_reel", (18.200, 6.500, 2.750), 0)
    x, y = 21.150, 6.850; _put(ctx, GW, "rack", "ceiling_rack", (x, y, 2.750), 0)
    for n, l in enumerate(("fall", "party", "skiwear")): _put(ctx, GS, "tote", "rack_tote_" + l, (x - 0.750 + 0.750 * n, y, 2.750 - M(GW).DECK + E), 0, label=l)
    _put(ctx, GW, "ladder", "extension_ladder", (X1 - 0.0080, 5.950, 2.2180), -90)
    for n, sx in enumerate((-0.812, 0.812)): _put(ctx, GS, "stop", f"wheel_stop_{n}", (20.971 + sx, 5.920, G), 0)
    _put(ctx, GW, "shelf", "bike_shelf", (W, 2.240, 1.960), 90, L=1.50, n=3)          # over the bikes, as high as the one over the bench: one helmet for each
    for n, (l, kid, c) in enumerate((("theo", True, "#orange"), ("nora", True, "cream"), ("jess", False, "#teal"))): _put(ctx, P, "helmet", "bike_helmet_" + l, (0.480 - 0.480 * n, -0.1500, E), 0, on="bike_shelf", kid=kid, cell=c)
    _put(ctx, GS, "mat", "bench_mat", (18.420, 7.350, G), 0); _put(ctx, GS, "drain", "floor_drain", (18.900, 3.400, G), 0)

def layout(ctx):
    for part in (north, bench, wall_of_tools, west, bikes, east, floor, walls, leaning, life, cords, details): part(ctx)
