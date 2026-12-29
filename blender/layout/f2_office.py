"""Mark's office with the gym corner on a Saturday at four: desk under the north wall, chair turned to the window as he got up, shelves on the west wall, printer on the filing cabinet, whiteboard on the south wall,
treadmill, weights and bench in the east half. World metres, F2 floor z = 3.40; assets face -Y at rot 0. Things on furniture are given in the frame of that furniture (on=).
Inner faces: x 9.46 to 15.90, y 0.10 to 4.74. Kept free: the swing of the French door (x 9.9 to 11.7, y 3.9 to 4.74) and the way from it to the windows, the chair and the treadmill.
Receptacles used (middle 0.40 over the floor, one plug 19 mm above, one below): N 12.594 desk and computer, N 14.626 printer, W 3.466 router, E 1.374 treadmill and fan."""
import math
import hl
F = 3.40; W, E, S, N = 9.46, 15.90, 0.10, 4.74
T = 0.0005                                                    # gap under everything loose
UP, DOWN = 0.419, 0.381                                       # the two plugs of a receptacle
DESK, SHELF = (13.35, 4.325), 9.662                           # the ladders of the shelves (32 cm deep) stay 42 mm off the wall: baseboard and shoe are 27 mm, the leads of the router fall behind the boards

def back(o, rot, p):
    """World point p = (x, y) in the frame of a thing at o turned by rot."""
    a = math.radians(rot); c, s = math.cos(a), math.sin(a); x, y = p[0] - o[0], p[1] - o[1]; return x * c + y * s, y * c - x * s

def desk(ctx):
    top = hl.load_asset("office/desk_office").TOP + T; mat = top + 0.0030 + T; D = "office_desk"; P = lambda a, x, y, r, i, z=top, **k: ctx.place(a, on=D, at=(x, y, z), rot=r, id=f"office_{i}", **k)
    pc, PC = (12.435, 4.40), hl.load_asset("office/pc_tower"); a = math.radians(1.5); port = lambda x, y, z: [round(pc[0] + x * math.cos(a) - y * math.sin(a) - DESK[0], 4), round(pc[1] + x * math.sin(a) + y * math.cos(a) - DESK[1], 4), z]
    ctx.place("office/desk_office", at=(*DESK, F), id=D, params={"plug": [12.594 - DESK[0], N - DESK[1], UP], "pc": [port(*p) for p in PC.PORTS]})
    ctx.place("office/pc_tower", at=(*pc, F), rot=1.5, id="office_pc", params={"wall": [*(round(v, 4) for v in back(pc, 1.5, (12.594, N))), DOWN]})
    ctx.place("office/pedestal", at=(13.68, 4.255, F), rot=-1, id="office_pedestal")
    # work place: the second monitor is turned towards him. edge = way to the back edge of the top, there the leads go down
    P("office/monitor_27", -0.260, 0.120, 3, "monitor_1", params={"n": 0, "cam": True, "edge": 0.264}); P("office/monitor_27", 0.380, 0.100, -18, "monitor_2", params={"n": 1, "edge": 0.303}, seed=2)
    P("office/office_things", -0.130, -0.185, 0.6, "mat", params={"kind": "mat"}); P("office/mouse_office", 0.125, -0.180, -7, "mouse", mat)
    P("office/keyboard_mech", -0.260, -0.190, 1.5, "keyboard", mat, params={"cable": [[0.012, 0.105, 0.0040], [0.060, 0.150, 0.0018], [0.120, 0.176, 0.0018], [0.155, 0.206, 0.0002], [0.185, 0.270, -0.0012], [0.192, 0.360, -0.0012], [0.215, 0.450, -0.0012], [0.272, 0.498, -0.0008], [0.322, 0.509, 0.0010], [0.3325, 0.5115, -0.0080]]})
    P("office/desk_lamp", -0.710, 0.215, -15, "lamp", params={"edge": 0.1764})
    # left: the print of the deck under the bolt, the mug of this morning; right: the second mug, calculator, his own laptop with the headphones on it
    P("office/office_paper", -0.637, -0.145, 84, "deck", params={"kind": "deck"}); P("office/office_things", -0.590, -0.271, 38, "bolt", top + 0.0032, params={"kind": "bolt"})
    P("kitchenware/mug", -0.520, 0.185, 200, "mug_dry", params={"kind": "classic", "print": "mug_county", "used": True}); P("kitchenware/mug", 0.300, -0.100, 40, "mug", params={"kind": "diner", "content": "coffee", "level": 0.35, "used": True}, seed=4)
    P("small/calculator", 0.385, -0.250, -8, "calculator", params={"n": 0}); P("small/laptop", 0.615, -0.220, 8, "laptop", params={"n": 1}); P("small/headphones", 0.600, -0.215, 74, "headphones", top + 0.0172, params={"n": 1, "state": "flat"})
    P("office/office_paper", 0.700, 0.085, -20, "photo", params={"kind": "photo"}); P("office/office_things", 0.060, 0.062, 10, "badge", params={"kind": "badge"}); P("office/office_things", 0.220, 0.345, -4, "cable_knot", params={"kind": "ties"}, seed=3)
    P("small/clips", 0.560, -0.030, 25, "clips", params={"kind": "dish"}, seed=2); P("small/usb_stick", 0.252, -0.325, 72, "usb", params={"n": 0})
    pencil = lambda x, y, r, i, z=top: P("small/pen", x, y, r, f"pencil_{i}", z, params={"kind": "pencil", "n": 2}, seed=i)
    pencil(-0.020, -0.312, 12, 1, mat); pencil(0.532, 0.062, 61, 2); pencil(0.398, -0.348, 185, 3); pencil(-0.300, 0.006, 2, 4)
    ctx.place("small/pen", at=(13.200, 3.860, F + T), rot=130, id="office_pencil_5", params={"kind": "pencil", "n": 2}, seed=5)                                   # rolled off, nobody saw it
    # notes on the lower rims of the monitors (front plane 10 mm before the origin, rim from 0.204 to 0.2225 over the desk)
    for m, n, x, r in ((1, 0, -0.205, 3.5), (2, 1, -0.180, -5)): ctx.place("office/office_paper", on=f"office_monitor_{m}", at=(x, -0.0104, 0.2205), rot=(0, r, 0), id=f"office_note_{m}", params={"kind": "sticky", "n": n})

    # second round: the flag of this morning, his watch (he takes it off to type), what fell out of a pocket on the foot of the monitor, a sharpener that nobody empties
    P("small/kd_bits", -0.450, 0.335, 4, "flag", params={"kind": "paper_flag"}, seed=2); P("small/watch", -0.056, 0.076, 24, "watch", params={"kind": "analog", "n": 1, "state": "closed"}); P("small/stationery", 0.602, 0.262, 33, "sharpener", params={"kind": "sharpener"}); P("small/desk_bits", 0.545, 0.232, 80, "shavings", params={"kind": "shavings"}, seed=3)
    P("small/clips", 0.445, -0.052, 50, "band", params={"kind": "band", "n": 1}, seed=1); P("small/note", 0.655, -0.043, 9, "note_pad", params={"kind": "pad"}); P("small/clips", 0.505, -0.058, 70, "clip_1", params={"kind": "clip", "n": 0}); P("small/clips", 0.588, 0.040, 15, "clip_2", params={"kind": "clip", "n": 5}, seed=1)
    for i, (k, x, y, r) in enumerate((("quarter", -0.088, -0.050, 40), ("penny", -0.060, -0.068, 200))): ctx.place("small/coins", on="office_monitor_2", at=(x, y, 0.0120 + T), rot=r, id=f"office_coin_{i}", params={"kind": k, "n": 1})
    ctx.place("small/mail", on="office_pc", at=(0.014, 0.066, 0.4000 + T), rot=83, id="office_letter", params={"kind": "envelope", "n": 2})                          # the top of the tower is a shelf, too

def chair(ctx):
    at, r = (13.10, 3.62), 180; h = hl.load_asset("office/jacket_chair").HOOK; a = math.radians(r); ctx.place("office/office_chair", at=(*at, F), rot=r, id="office_chair", seed=2)
    ctx.place("office/jacket_chair", at=(at[0] + h[0] * math.cos(a) - h[1] * math.sin(a), at[1] + h[0] * math.sin(a) + h[1] * math.cos(a), F + h[2] + T), rot=r, id="office_jacket")
    ctx.place("small/rest_bits", at=(12.165, 4.465, F + T), rot=40, id="office_bin", params={"kind": "bin_steel"}); ball = lambda x, y, z, r, i: ctx.place("small/sheet", at=(x, y, F + z), rot=r, id=f"office_paper_ball_{i}", params={"n": 6 if i != 2 else 0, "state": "ball"}, seed=i)
    ctx.place("office/office_bits", at=(12.235, 4.205, F + T), rot=-28, id="office_wrapper", params={"kind": "wrapper"}, seed=1); ctx.place("office/office_bits", at=(12.755, N - T, F + 1.66), rot=(0, 0.5, 0), id="office_cork_board", params={"kind": "board"})
    ball(12.150, 4.480, 0.0060, 30, 1); ball(12.330, 4.020, T, 100, 2); ball(12.010, 4.235, T, 230, 3)

def cabinet(ctx):
    c = (14.62, 4.485); M = hl.load_asset("office/filing_cabinet"); z = M.TOP + T; ctx.place("office/filing_cabinet", at=(*c, F), id="office_cabinet"); C = "office_cabinet"; R = hl.load_asset("office/printer")
    ctx.place("office/printer", on=C, at=(0.160, 0, z), id="office_printer", params={"wall": [round(14.626 - c[0] - 0.160, 4), round(N - c[1], 4), round(UP - z, 4)]})
    for i, dx, dy in ((0, 0.002, 0), (1, -0.006, -0.011)): p, r = R.page(i, dx, dy); ctx.place("office/office_paper", on="office_printer", at=p, rot=(r[0], r[1], 1.6 * i), id=f"office_page_{i}", params={"kind": "bus", "n": i}, seed=i)
    ctx.place("office/office_paper", on="office_printer", at=(-0.012, 0.100, R.FLAT + T), rot=-3, id="office_catalog", params={"kind": "catalog"})                    # Jess was here
    ctx.place("office/office_paper", on=C, at=(-0.238, -0.080, z), rot=-85, id="office_paper_pack", params={"kind": "ream"}); ctx.place("small/stapler", on=C, at=(-0.215, 0.140, z), rot=14, id="office_stapler", params={"n": 0})
    ctx.place("small/pen", on=C, at=(-0.074, -0.150, z), rot=86, id="office_pencil_6", params={"kind": "pencil", "n": 2}, seed=6)
    ctx.place("office/office_paper", at=(14.60, N - T, F + 1.625), rot=0, id="office_print", params={"kind": "print"})                                    # drawing of the bridge, hangs a little crooked

    # Nora printed the plan and left a note; tablets against the knee; the sheet that the printer pushed over the edge went with the wind of the fan
    ctx.place("office/office_paper", on="office_printer", at=(-0.2002, -0.050, 0.212), rot=(0, 4, -90), id="office_note_3", params={"kind": "sticky", "n": 2}, seed=4); ctx.place("small/tape", on=C, at=(-0.322, 0.140, z), rot=97, id="office_tape", params={"kind": "dispenser", "n": 1})
    ctx.place("small/toiletries", on=C, at=(-0.088, 0.150, z), rot=68, id="office_pills", params={"kind": "pill_bottle", "art": 1}); ctx.place("small/sheet", at=(14.660, 3.200, F + T), rot=-38, id="office_sheet", params={"n": 6, "state": "flat"}, seed=7)

def shelves(ctx):
    L = hl.load_asset("office/office_shelf").LEVELS; B = hl.load_asset("office/binder"); K = "office/binder"
    # ---- tall: router and manuals in reach, bridge files in the middle, what nobody needs above and below. +X of the shelf = north
    H = "office_shelf_tall"; ctx.place("office/office_shelf", at=(SHELF, 2.75, F), rot=90, id=H, params={"kind": "tall"}); L0, L1, L2, L3, L4, L5 = (v + T for v in L["tall"]); P = lambda a, x, y, z, r, i, **k: ctx.place(a, on=H, at=(x, y, z), rot=r, id=f"office_{i}", **k)
    def lean(x, t, h, a): q = math.radians(a); return x + t / 2 * math.cos(q) + h * math.sin(q) + 0.0010, t / 2 * math.sin(q)          # upright thing that leans by a degrees against a face at x on its left: (middle, lift)
    P(K, -0.395, -0.014, L3, 0.4, "binder_0", params={"kind": "binder", "n": 0}); P(K, -0.340, -0.005, L3, -0.6, "binder_1", params={"kind": "binder", "n": 1}); x, dz = lean(-0.3125, *(B.size("manual")[i] for i in (0, 2)), 7)
    P(K, x + 0.002, -0.026, L3 + dz, (0, -7, 0), "manual", params={"kind": "manual"}); P("small/speaker", 0.075, 0.020, L3, 14, "speaker", params={"n": 0}); P("small/photo_frame", 0.270, 0.030, L3, -13, "photo_shelf", params={"kind": "stand", "size": 1, "art": 1, "frame": 1}, seed=2)
    z = L2
    for n, r, dx in ((0, 2, 0), (1, -7, 0.006), (2, 12, -0.010)): P(K, -0.265 + dx, -0.012 + 0.004 * n, z, r, f"book_{n}", params={"kind": "book", "n": n, "pose": "flat"}); z += B.size("book", n)[0] + 0.0010
    # router towards the back: its two leads fall behind the boards (24 mm behind their edge, 18 mm before the wall) down to the shoe moulding and run on it to the boxes at y 3.466 and 3.602
    rx, ry = 0.250, 0.034; P("small/router", rx, ry, L2, 0, "router", params={"n": 0, "drop": round(L["tall"][2] - 0.026, 3)}); net, pw = 2.75 + rx - 0.036, 2.75 + rx + 0.052; b = SHELF - ry - 0.150; y1, y2 = 3.602, 3.466
    ctx.place("small/extension_cord", at=(0, 0, F), id="office_net", params={"kind": "run", "colour": "blue", "r": 0.0027, "wander": 0, "ends": [None, None], "pts": [[b, net, 0.0275], [b, net + 0.05, 0.0222], [b, 3.30, 0.0219], [b, 3.545, 0.0235], [b, y1 - 0.004, 0.080], [b, y1, 0.150], [W + 0.0060, y1, 0.215], [W + 0.0060, y1, 0.277]]})
    ctx.place("small/extension_cord", at=(0, 0, F), id="office_router_lead", params={"kind": "run", "colour": "black", "r": 0.0019, "wander": 0, "ends": [None, "plug"], "pts": [[b, pw, 0.0275], [b + 0.004, pw + 0.06, 0.0213], [b + 0.004, 3.20, 0.0213], [b + 0.007, 3.395, 0.0215], [b + 0.018, 3.448, 0.100], [b + 0.045, y2 + 0.002, 0.260], [b + 0.062, y2, 0.385], [b + 0.050, y2, 0.4170], [W + 0.0395, y2, UP]]})
    P("green/house_plant", -0.245, -0.030, L5, 0, "snake", params={"kind": "snake", "size": 0.45}, seed=5); P("office/office_paper", 0.180, 0.040, L5, 6, "plans_0", params={"kind": "roll", "n": 0})
    P("small/magazine", -0.225, -0.015, L4, 4, "magazine_0", params={"n": 2}, seed=1); P("small/notebook", -0.215, -0.012, L4 + 0.0085, -9, "notebook", params={"kind": "spiral", "n": 2}, seed=2); P("small/games", 0.250, 0.010, L4, -6, "puzzle", params={"kind": "puzzle_box", "art": 1})
    P("small/extension_cord", 0.130, 0.006, L1, 0, "cord_coil", params={"kind": "coil", "colour": "orange"}, seed=1); P("small/flashlight", -0.270, -0.060, L1, 24, "flashlight", params={"kind": "metal"}); P("small/parcel", -0.250, 0.010, L0, 3, "parcel", params={"kind": "m", "label": "b"}, seed=2); P("small/gloves", 0.200, -0.010, L0, 100, "gloves", params={"kind": "work"}, seed=1)
    # second round: Theo's pickup, a jar with three pens, pocket money, an old camera, duct tape; dust where no vacuum reaches
    M = "small/inside_misc"; P("small/toys", -0.068, -0.072, L3, 28, "pickup", params={"kind": "car", "model": 1, "color": 0}, seed=2); P("small/pen_cup", -0.045, -0.050, L2, 15, "pen_jar", params={"kind": "jar", "n": 2}, seed=1); P("small/coins", 0.062, -0.098, L2, 30, "pocket", params={"kind": "few", "n": 1}); P(M, 0.058, 0.050, L2, 14, "mints", params={"kind": "mint_tin"})
    P(M, 0.018, -0.020, L4, -14, "camera", params={"kind": "camera"}); P("small/tape_rolls", -0.124, -0.096, L1, 50, "duct_tape", params={"kind": "duct", "left": 0.35}); P("office/office_things", 0.020, -0.075, L0, 160, "old_cable", params={"kind": "ties"}, seed=5)
    ctx.place("small/rest_bits", at=(9.610, 2.205, F + T), rot=20, id="office_dust_1", params={"kind": "lint"}, seed=1)
    # ---- low, under the old pin holes: hat, bridge of Theo, steel sample
    H = "office_shelf_low"; ctx.place("office/office_shelf", at=(SHELF, 1.66, F), rot=90, id=H, params={"kind": "low"}, seed=3); L0, L1, L2 = (v + T for v in L["low"])
    P("office/office_things", 0.245, -0.004, L2, 12, "hard_hat", params={"kind": "hat"}); P("office/office_things", -0.055, -0.020, L2, 24, "steel_sample", params={"kind": "sample"}); P("small/family_things", -0.300, -0.015, L2, -14, "bridge_theo", params={"kind": "bridge"}, seed=6)
    P("small/pen", 0.030, -0.128, L2, -6, "marker_red", params={"kind": "marker", "n": 0})                                                                          # belongs to the whiteboard
    P(K, -0.390, -0.010, L1, -0.5, "binder_2", params={"kind": "binder", "n": 2}); P(K, -0.337, -0.018, L1, 0.8, "binder_3", params={"kind": "binder", "n": 3}); z = L1
    for i, (n, r) in enumerate(((22, 88), (4, 97), (17, 82))): P("living/book", 0.060 + 0.006 * i, 0.004 - 0.005 * i, z, r, f"novel_{i}", params={"n": n, "pose": "flat"}); z += hl.load_asset("living/book").size(n)[2] + 0.0010
    P("small/tissues", 0.330, 0.020, L1, 82, "tissues", params={"kind": "flat"}); P("small/games", -0.220, 0.000, L0, 3, "board_game", params={"kind": "board_game", "art": 2}, seed=1)
    P("office/office_bits", 0.222, 0.000, L0, -2.5, "shoe_box", params={"kind": "shoebox"}); P("small/toys", -0.180, -0.075, L1, 0, "bricks", params={"kind": "bricks", "n": 4, "spread": 0.05}, seed=5)                                                  # left over from the bridge above
    # two plans too long for every shelf lean in the south west corner, the edge of their foot 7 cm off the wall. LL, R: length and radius of the rolls
    for i, (y, a, LL, R) in enumerate(((0.62, 9, 0.633, 0.0330), (0.745, 14, 0.469, 0.0240))): q = math.radians(a); ctx.place("office/office_paper", at=(W + R * math.cos(q) + LL * math.sin(q) + 0.0020, y, F + R * math.sin(q) + T), rot=(0, -a, 0), id=f"office_plans_{i + 1}", params={"kind": "roll", "n": i, "stand": True}, seed=i + 2)

def south_side(ctx):
    B = "office_whiteboard"; Y, Z = hl.load_asset("office/whiteboard").TRAY; ctx.place("office/whiteboard", at=(12.62, S, F + 1.70), rot=180, id=B)
    for i, (x, n, r) in enumerate(((-0.230, 4, 1.5), (-0.086, 2, 182))): ctx.place("small/pen", on=B, at=(x, Y + 0.004 * i, Z + T), rot=r, id=f"office_marker_{i}", params={"kind": "marker", "n": n})
    ctx.place("office/whiteboard", on=B, at=(0.053, Y + 0.002, Z + T), rot=-1.5, id="office_eraser", params={"kind": "eraser"})
    # what goes down to the car again, and the blanket of Biscuit in the sun
    ctx.place("office/work_bag", at=(12.36, 0.425, F + T), rot=187, id="office_work_bag"); ctx.place("small/shoes", at=(12.88, 0.420, F + T), rot=171, id="office_boots", params={"kind": "boots"}, seed=1); ctx.place("small/blanket", at=(11.15, 0.95, F + T), rot=8, id="office_dog_blanket", params={"kind": "heap", "color": 0}, seed=1)
    # umbrella behind the bag, dry mud where the boots were knocked together, a thin rug in the empty half (its corner has turned over), a plane made of page 4, a winged seed that the dog brought in
    ctx.place("small/umbrella", at=(12.660, 0.184, F + T), rot=94, id="office_umbrella", params={"kind": "folded", "color": 0}); ctx.place("small/kd_bits", at=(12.900, 0.690, F + T), rot=0, id="office_mud", params={"kind": "crumbs", "n": 16, "r": 0.10}, seed=3)
    ctx.place("decor/rug", at=(10.980, 2.420, F), rot=0, id="office_rug", params={"kind": "flat"}, seed=2)
    ctx.place("small/toys", at=(13.420, 2.720, F + T), rot=-52, id="office_plane", params={"kind": "paper_plane"}, seed=2); ctx.place("small/family_things", at=(11.830, 1.500, F + T), rot=110, id="office_maple", params={"kind": "maple"}, seed=1)
    # blinds in both windows (opening 1.40 x 1.60, the stool is 45 mm high): both nearly up, equal
    for i, x, lift, tilt, skew in ((1, 11.20, 0.98, 8, 0.0), (2, 14.20, 0.98, 8, 0.0)): ctx.place("decor/blind", at=(x, S, 4.195), rot=180, id=f"office_blind_{i}", params={"W": 1.396, "H": 1.553, "lift": lift, "tilt": tilt, "skew": skew}, seed=i + 4)

def gym(ctx):
    G, C = "office/gym_weights", "office/gym_soft"; ctx.place(C, at=(15.35, 2.62, F), id="office_floor_mat", params={"kind": "floor_mat"}); M = "office_treadmill"; A = hl.load_asset("office/treadmill"); ctx.place("office/treadmill", at=(15.35, 2.62, F + 0.0062), id=M)
    ctx.place("decor/frame_art", at=(E, 2.62, F + 1.80), rot=-90, id="art_office_gym", params={"art": "tide", "w": 0.72, "mat": 0, "kind": "wide", "tilt": 0}, seed=3)          # one large picture on the long bare wall beside the treadmill
    # two shirts bunched up on the hand rails, the towel on the cross bar beside the cord of the safety key
    for n, s, y, r in ((0, 1, -0.168, 90), (1, -1, -0.176, 91.5)): ctx.place("office/gym_cloth", on=M, at=(s * A.RAIL[0], y, A.RAIL[1] + T), rot=r, id=f"office_shirt_{n}", params={"kind": "shirt", "n": n, "tight": 0.72})
    ctx.place("office/gym_cloth", on=M, at=(0.150, A.BAR[1], A.BAR[0] + T), id="office_towel", params={"kind": "towel"})
    # lead of the treadmill: from under the hood over the mat to the lower outlet
    q = lambda kind, i, pts, ends=(None, "plug"), r=0.0036: ctx.place("small/extension_cord", at=(0, 0, F), id=i, params={"kind": "run", "colour": "black", "r": r, "wander": 0, "ends": list(ends), "pts": pts})
    q("run", "office_treadmill_lead", [[15.590, 1.960, 0.0300], [15.600, 1.880, 0.0110], [15.612, 1.800, 0.0100], [15.640, 1.620, 0.0100], [15.672, 1.520, 0.0040], [15.745, 1.425, 0.0038], [15.800, 1.375, 0.0100], [15.822, 1.364, 0.0700], [15.826, 1.366, 0.2600], [15.830, 1.371, 0.3500], [15.8605, 1.374, DOWN]])
    fan, a = (15.600, 0.950), 172; f = lambda x, y, z: [*(round(v, 4) for v in back(fan, a, (x, y))), z]; ctx.place("office/floor_fan", at=(*fan, F + T), rot=a, id="office_fan", params={"tilt": 9, "cord": [f(15.400, 0.765, 0.0032), f(15.275, 0.900, 0.0032), f(15.270, 1.150, 0.0032), f(15.450, 1.330, 0.0032), f(15.690, 1.398, 0.0032), f(15.778, 1.392, 0.030), f(15.792, 1.386, 0.200), f(15.800, 1.375, 0.4185)]})
    q("run", "office_fan_plug", [[15.800, 1.375, UP], [15.830, 1.374, UP], [15.8605, 1.374, UP]], r=0.0030)
    # weights: rack on the south wall; one 25 lies where the last set ended, the second 10 is in the bedroom since March (there is its empty place)
    R = "office_dumbbell_rack"; ctx.place(G, at=(14.90, S + 0.034 + 0.181, F), rot=180, id=R, params={"kind": "rack"}); low, up = hl.load_asset(G).TRAYS
    for i, (n, x, y, r, z) in enumerate(((0, -0.350, 0.004, 1.5, up), (1, -0.105, -0.003, -2, up), (1, 0.012, 0.006, 1, up), (2, 0.152, 0.000, -1, up), (2, 0.283, -0.004, 1.5, up), (3, -0.300, 0.003, 2, low), (4, 0.090, 0.001, -1, low), (4, 0.243, -0.002, 0.5, low))): ctx.place(G, on=R, at=(x, y, z + T), rot=r, id=f"office_dumbbell_{i}", params={"kind": "dumbbell", "n": n}, seed=i)
    ctx.place(G, on=R, at=(-0.115, 0.002, low + T), rot=-1, id="office_dumbbell_8", params={"kind": "dumbbell", "n": 3}, seed=8); ctx.place(G, at=(14.235, 0.455, F + T), rot=205, id="office_kettlebell", params={"kind": "kettlebell"})
    ctx.place(G, at=(13.900, 1.550, F + T), rot=20, id="office_bench", params={"kind": "bench"}); ctx.place(C, at=(13.450, 0.230, F + T), rot=0, id="office_yoga_mat", params={"kind": "mat_roll"}); ctx.place(C, at=(15.600, 0.350, F + T), rot=79, id="office_foam_roller", params={"kind": "roller"})
    ctx.place(C, at=(15.500, 4.300, F + T), rot=35, id="office_exercise_ball", params={"kind": "ball"}); ctx.place("small/drink_bottles", at=(14.440, 1.740, F + T), rot=70, id="office_water_bottle", params={"kind": "steel", "color": 1}); ctx.place("small/shoes", at=(14.620, 2.390, F + T), rot=158, id="office_running_shoes", params={"kind": "sneakers", "color": 1}, seed=4)
    # second round: the plan that stopped in May, chalk, a loop, the pump for the soft ball, a charger whose phone is not here, ear buds on the bench, a hair tie of Jess, dust behind the treadmill
    B = "office/office_bits"; ctx.place(B, at=(15.220, S + T, F + 1.62), rot=(0, -1.2, 180), id="office_training_plan", params={"kind": "plan"}); ctx.place(B, at=(14.075, 0.285, F + T), rot=17, id="office_chalk", params={"kind": "chalk"}); ctx.place(B, at=(13.420, 1.730, F + T), rot=35, id="office_loop", params={"kind": "loop"}); ctx.place(B, at=(15.180, 3.990, F + T), rot=152, id="office_pump", params={"kind": "pump"})
    ctx.place("small/earbuds", on="office_bench", at=(0.030, -0.470, 0.4360 + T), rot=38, id="office_earbuds", params={"n": 1}); ctx.place("small/toiletries", at=(14.450, 2.640, F + T), rot=0, id="office_hair_tie", params={"kind": "hair_tie"}, seed=2); ctx.place("small/plugged", at=(E - 0.0058, 3.813, F + 0.4178), rot=-90, id="office_phone_charger", params={"kind": "charger", "n": 1, "h": 0.4178, "path": [[0.060, -0.080], [0.118, -0.196], [0.150, -0.372], [0.020, -0.478]]}); ctx.place("small/rest_bits", at=(15.840, 3.300, F + T), rot=70, id="office_dust_2", params={"kind": "lint"}, seed=2)
    H = "office_gym_hooks"; h = hl.load_asset(C).HOOKS; ctx.place(C, at=(E, 0.940, F + 1.60), rot=-90, id=H, params={"kind": "hooks"}); ctx.place(C, on=H, at=(h[0], -0.010, -0.0095), id="office_jump_rope", params={"kind": "rope"}); ctx.place(C, on=H, at=(h[1], -0.010, -0.0125), id="office_bands", params={"kind": "bands"}); ctx.place(B, on=H, at=(h[2], -0.010, -0.0125), id="office_medal", params={"kind": "medal"})

def layout(ctx): desk(ctx); chair(ctx); cabinet(ctx); shelves(ctx); south_side(ctx); gym(ctx)
