"""Laundry layout (lane B, topic laundry_mud). World metres. Everything stands along the south wall and faces +Y (rot 180, so local +x is west):
x 11.66 to 14.27 cabinets under one stone top with the sink below the window, then washer and dryer: the door of the washer opens to the dryer side, that of the dryer is changed over and opens to the east wall, so both can stand open. Wall cabinets left and right of the window, a rod between them.
The floor register at x 13.80 blows out through the grille in the toe kick. Small things come from the parts folder of this room (lane D)."""
import random
import hl
S = 0.10; W = 11.66                            # south wall, west wall
CY = S + 0.016 + 0.31                          # middle of the base cabinets: 16 mm off the wall, in front of the baseboard
SINK = 13.80; END = 14.269                     # middle of the sink, east end of the run with its panel
MY = S + 0.100 + 0.370                         # middle of the machines: 10 cm for hoses and pipes
WX, DX = 14.640, 15.345                        # washer and dryer, 19 mm between them
BLUE = "laundry_mud_blue"; O = 0.0005; TOP = 0.92

def base(ctx, x0, x1, kind, id, **p):
    ctx.place("kitchen/base_cabinet", at=((x0 + x1) / 2, CY, 0), rot=180, id=id, params={"w": round(x1 - x0, 4), "kind": kind, "color": BLUE, **p})

def upper(ctx, x0, x1, id, **p):
    ctx.place("kitchen/upper_cabinet", at=((x0 + x1) / 2, S, 1.42), rot=180, id=id, params={"w": round(x1 - x0, 4), "kind": "doors2", "color": BLUE, "light": False, **p})

def pile(ctx, id, x, y, z, turn, things, drift=0.0018, loose=3):
    """Folded things on top of each other: each at its real height, a little turned and shifted. things: (asset, kind, n)."""
    r = random.Random(hl.stable(id)); z += O
    for i, (a, kind, n) in enumerate(things):
        ctx.place(a, at=(round(x + drift * i + r.uniform(-0.003, 0.003), 4), round(y - 0.4 * drift * i + r.uniform(-0.003, 0.003), 4), round(z, 5)), rot=round(turn + r.uniform(-loose, loose), 1), id=f"{id}{i + 1}", params={"kind": kind, "n": n}, seed=n); z += hl.load_asset(a).size(kind, n)[2] + 0.0006

def layout(ctx):
    base(ctx, W, 11.70, "filler", "ld_fill"); base(ctx, 11.70, 12.45, "drawers3", "ld_drawers", label="cleaning"); base(ctx, 12.45, 13.35, "doors2", "ld_doors", label="laundry")
    base(ctx, 13.35, 14.25, "sink", "ld_sink", sink_apron=0.0, left_end=True, label="sink", deg={"left": 95})            # local left is east here: the painted end stands beside the washer, and its door must not open into the machine
    ctx.place("laundry/counter", at=(SINK, S, 0), rot=180, id="ld_top", params={"x0": -(END + 0.004 - SINK), "x1": SINK - W, "kick_y": -(CY - S + 0.223), "wall_end": 0})
    ctx.place("laundry/tile_splash", at=(SINK, S, 0), rot=180, id="ld_tiles"); ctx.place("kitchen/outlet_plate", at=(12.080, S + 0.0096, 1.130), rot=180, id="ld_outlet", params={"kind": "gfci"})          # tiles between stone and wall cabinets; the outlet of the iron
    ctx.place("laundry/sink_utility", at=(SINK, S, 0), rot=180, id="laundry_sink"); ctx.place("laundry/faucet_bridge", at=(SINK, S + 0.076, TOP + 0.0002), rot=180, id="laundry_faucet")
    ctx.place("laundry/washer", at=(WX, MY, 0), rot=180, id="washer", open={"washer door": 0.13}); ctx.place("laundry/dryer", at=(DX, MY, 0), rot=180, id="dryer", params={"hand": "left"})
    # a small load that nobody took out: two rags over the paddle at the bottom of the drum, two balls of socks on them (washer.js tumbles what lies in the drum). Local y of the drum -0.262 to 0.232, paddle top z 0.2575
    for a, dx, dy, z, turn, id, p in (("cloths", 0.004, -0.122, 0.2620, 14, "ld_drum_rag1", {"kind": "microfibre", "pose": "dropped", "colour": "grey"}), ("cloths", -0.006, 0.0875, 0.2620, 97, "ld_drum_rag2", {"kind": "microfibre", "pose": "dropped", "colour": "yellow"}),
                                      ("shoes", -0.028, -0.095, 0.2916, 40, "ld_drum_sock1", {"kind": "socks", "balled": True, "color": 1}), ("shoes", 0.030, 0.085, 0.2781, 205, "ld_drum_sock2", {"kind": "socks", "balled": True, "color": 3})):
        ctx.place("small/" + a, at=(round(WX - dx, 4), round(MY - dy, 4), z + O), rot=turn, id=id, params=p, seed=hl.stable(id) % 3)
    # wall cabinets; the free ends beside the window have panels, there the rod is screwed on
    upper(ctx, 11.665, 12.355, "ld_up1", label="upper", deg={"right": 88}); upper(ctx, 12.355, 13.045, "ld_up2", label="upper", left_end=True)
    upper(ctx, 14.559, 15.225, "ld_up3", label="upper", right_end=True); upper(ctx, 15.225, 15.891, "ld_up4", label="upper", deg={"left": 88})
    x0, x1 = 13.064, 14.540; ctx.place("laundry/hang_rail", at=((x0 + x1) / 2, S + 0.215, 2.140), rot=180, id="ld_rail", params={"length": round(x1 - x0, 4)})
    # drying: three things pushed to the dark side of the window
    for i, (x, k, m, turn) in enumerate(((13.320, "shirt", "bed_shirt_chambray", 90), (13.460, "tee", "bed_jersey_grey", 90), (13.600, "shirt", "bed_shirt_stripe", 90))): ctx.place("closet/garment", at=(x, S + 0.215, 2.1375), rot=turn, id=f"ld_dry{i + 1}", params={"kind": k, "mat": m}, seed=20 + i)
    # on the stone: three glass jars with oak lids left of the sink, the iron further back; bottles and boxes stand behind the doors (STYLE.md, laundry)
    c = "ld_top"; put = lambda a, x, y, r, id, z=TOP + O, **p: ctx.place(a, at=(x, y, z), rot=r, id=id, params=p)
    for i, (x, kind, what, full) in enumerate(((13.230, "wood_l", "flour", 0.74), (13.072, "wood_l", "sugar", 0.55), (12.934, "wood_s", "flour", 0.60))): put("kitchenware/storage_jar", x, 0.210, 180, f"ld_glass_{i + 1}", TOP, kind=kind, what=what, full=full)
    put("laundry/iron", 11.800, 0.235, 158, "ld_iron"); put("laundry/pocket_jar", 14.215, 0.215, 200, "ld_jar")
    # folded shirts in one straight stack, a willow basket on the washer
    pile(ctx, "ld_fold", 12.400, 0.330, TOP, 180, [("closet/folded", k, n) for k, n in (("sweat", 0), ("shirt", 1), ("tee", 2), ("shirt", 3))], drift=0, loose=0.5)
    ctx.place("decor/basket", at=(WX, 0.470, 0.985 + O), rot=0, id="ld_basket", params={"kind": "market"}, seed=3)
    # behind the doors: inner floors at 1.438, shelves at 1.798 and 2.158; under the counter 0.123 and the shelf
    pile(ctx, "ld_tw_a", 12.130, 0.2655, 1.438, 180, [("closet/hall_linen", "towel", n) for n in (0, 5, 0, 5)], loose=0.4); pile(ctx, "ld_tw_b", 11.850, 0.2655, 1.438, 180, [("closet/hall_linen", "towel", n) for n in (0, 5)], loose=0.4); pile(ctx, "ld_sh_a", 12.010, 0.2655, 1.798, 180, [("closet/hall_linen", "sheets", n) for n in (0, 5)], loose=0.4)
    for a, k, x, y, z, t in (("ld_sheets2", {"kind": "sheets"}, 12.460, 0.250, 1.438, 187), ("ld_jug2", {"kind": "jug"}, 12.640, 0.260, 1.438, 178), ("ld_soft2", {"kind": "softener"}, 12.830, 0.240, 1.438, 174)): ctx.place("laundry/detergent", at=(x, y, z + O), rot=t, id=a, params=k)
    for a, k, x, y, z, t in (("ld_bleach", "bleach", 14.700, 0.250, 1.438, 172), ("ld_glass", "glass_cleaner", 14.870, 0.260, 1.438, 193), ("ld_polish", "wood_polish", 15.000, 0.230, 1.438, 180), ("ld_all", "all_purpose", 15.090, 0.270, 1.438, 201)): ctx.place("small/bottles", at=(x, y, z + O), rot=t, id=a, params={"kind": k})
    ctx.place("small/light_bulbs", at=(15.420, 0.255, 1.438 + O), rot=171, id="ld_bulbs", params={"kind": "box"}); pile(ctx, "ld_beach", 15.660, 0.2655, 1.438, 180, [("closet/hall_linen", "towel", n) for n in (5, 0, 5)], loose=0.4)
    pile(ctx, "ld_quilt", 12.720, 0.440, 0.123, 178, [("closet/hall_linen", "mat", 0), ("closet/hall_linen", "mat", 1)]); ctx.place("small/bucket", at=(13.110, 0.430, 0.123 + O), rot=24, id="ld_bucket"); pile(ctx, "ld_rags", 12.900, 0.430, 0.523, 183, [("closet/hall_linen", "towel", n) for n in (9, 10, 11)])
    # 28 Dec: the east wall, bare until then: drying rack that folds down, over it a shelf with two boxes; one large print on the west wall
    LG = "laundry/gd_laundry"; EW = 15.900; y = 1.500
    ctx.place(LG, at=(EW, y, 1.060), rot=-90, id="drying_rack", params={"kind": "rack"}); ctx.place("garage/gd_wall", at=(EW, y, 2.120), rot=-90, id="laundry_shelf", params={"kind": "shelf", "L": 0.92, "D": 0.30, "metal": "@metal_brass_aged", "n": 2, "edge": 0.14, "drop": 0.15})
    for i, l in enumerate(("beach", "pets")): ctx.place("garage/gd_store", on="laundry_shelf", at=(-0.200 + 0.400 * i, -0.1550, O), rot=0, id="laundry_box_" + l, params={"kind": "box", "label": l, "metal": "@metal_brass_aged"})
    ctx.place("decor/frame_art", at=(W, 1.620, 1.500), rot=90, id="art_laundry_fern", params={"art": "fern", "w": 0.50, "mat": 0.080, "kind": "box", "tilt": 0}, seed=9)
    ctx.place("laundry/ironing_board", at=(14.170, 2.54, 0.060), rot=0, id="ironing_board")
    ctx.place("laundry/food_bin", at=(11.890, 1.745, 0), rot=90, id="food_bin")          # its lid needs 0.226 to the wall behind it when it stands open
