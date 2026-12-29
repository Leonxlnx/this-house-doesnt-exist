"""Dishwasher with last night's and this morning's dishes, and the small machines on the counters (topic appliances, cook/lanes/B/appliances.md). World metres.
The day of cook/FAMILY.md: pancakes at 8, half a pot of coffee left, a loaf baked with the stand mixer, the blender jar still soaking. Every machine has its cord in an outlet of the topics surfaces and cabinetry.
Free for others: north counter x 1.30 to 1.95, the shelf of the nook without x 3.92 to 4.05 (filters)."""
import math, sys
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import appliances_common as ac
K = "kitchen/"; TOP = 0.92; COUNTER = TOP + 0.0032      # middle of a cord that lies on the stone (radius 3 mm)

# machine: (x, y), turn. All seen from the front of their counter; nothing stands square to the wall
COFFEE = ((3.800, 5.062), 178.0)                        # back 64 mm in front of the oak, room for the sleeve and the cord; lid opens to z 1.451, the shelf hangs at 1.462
TOASTER = ((4.180, 5.130), 155.0)
KETTLE = ((4.220, 11.470), 6.0)
MIXER = ((0.420, 11.350), 38.0)                         # in the corner, its head towards the middle of the kitchen
BLENDER = ((1.060, 11.475), 8.0)

def turned(rot, x, y): a = math.radians(rot); return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)

# ------------------------------------------------------------------ cords
OUT = 0.0056 + 0.0009                                   # the insert of an outlet stands so far in front of the tile (surfaces_plate.T + 0.9 mm)
MID = {"gfci": 0.0205, "duplex": 0.0178}                # middle of a receptacle above and below the middle of the plate
OUTLET = {"nook": ((4.205, 4.8728, 1.155), 180, "duplex"), "n1": ((1.20, 11.6904, 1.13), 0, "gfci"), "n3": ((3.95, 11.6904, 1.13), 0, "gfci"), "w2": ((0.1096, 10.95, 1.13), 90, "duplex")}      # same numbers as in surfaces.py and cabinetry.py

def cord(ctx, name, of, machine, exit, outlet, upper, path=None, **p):
    """Cord of a machine that stands on a counter. machine: its place, exit: CORD of its asset. path(a, b): own points in world metres from machine to plug instead of drape()."""
    C = hl.load_asset(K + "appliance_cord"); (ox, oy, oz), rot, kind = OUTLET[outlet]; fx, fy = turned(rot, 0, -1); straight = p.pop("straight", False); earth = p.pop("earth", True)
    o = (ox + fx * OUT, oy + fy * OUT, oz + (MID[kind] if upper else -MID[kind]) + 0.0040)                  # the blades sit 4 mm above the middle of a receptacle
    t = C.STRAIGHT if straight else C.TAIL; tx, ty = turned(rot, t[0], t[1]); b = (o[0] + tx, o[1] + ty, o[2] + t[2])
    (mx, my), mr = machine; ex, ey = turned(mr, exit[0], exit[1]); dx, dy = turned(mr, 0, 1); a = (mx + ex, my + ey, TOP + exit[2], dx, dy)
    line = path(a, b) if path else ac.drape(a, b, COUNTER, leave=(fx, fy) if straight else None, **p); q = []
    for x, y, z in reversed(line): lx, ly = turned(-rot, x - o[0], y - o[1]); q.append([round(lx, 4), round(ly, 4), round(z - o[2], 4)])
    ctx.place(K + "appliance_cord", at=tuple(round(v, 5) for v in o), rot=rot, id="cord_" + name, params={"path": q, "of": of, "exit": [round(v, 4) for v in exit], "earth": earth, "straight": straight, "floor": round(COUNTER - o[2], 4)})

def toaster_cord(a, b):
    """The toaster stands right in front of its outlet, so the cord lies in a loop in the wedge behind it (its back runs from 4.27, 5.00 to 4.02, 5.12), crosses itself and climbs to the upper receptacle."""
    z = COUNTER; bx, by, bz = b; P = [a[:3], (a[0] + a[3] * 0.013, a[1] + a[4] * 0.013, a[2] - 0.004), (a[0] + a[3] * 0.024, a[1] + a[4] * 0.024, z + 0.010), (4.2110, 4.9790, z), (4.1860, 4.9450, z), (4.1420, 4.9280, z), (4.0980, 4.9340, z), (4.0720, 4.9640, z), (4.0850, 4.9990, z), (4.1230, 5.0110, z), (4.1580, 4.9930, z), (4.1810, 4.9730, z + 0.0035), (4.1990, 4.9640, z + 0.0085)]
    return P + [(bx + 0.003, by + 0.0370, z + (bz - z) * 0.24), (bx - 0.004, by + 0.0410, z + (bz - z) * 0.50), (bx - 0.002, by + 0.0340, z + (bz - z) * 0.76), (bx, by + 0.0230, bz - 0.0140), (bx, by + 0.0110, bz - 0.0025), b]

def mixer_cord(a, b):
    """From the back of the mixer round its left corner and along the west wall, between the wall and the speaker (0.185, 11.05, radius 38 mm), up to the lower receptacle. The wall is at x 0.1096."""
    z = COUNTER; bx, by, bz = b; s = lambda k, h: (a[0] + a[3] * k, a[1] + a[4] * k, h)
    P = [a[:3], s(0.013, a[2] - 0.004), s(0.026, z + (a[2] - z) * 0.35), (0.2960, 11.5610, z), (0.2560, 11.5780, z), (0.2080, 11.5230, z), (0.1700, 11.3900, z), (0.1440, 11.2400, z), (0.1310, 11.1150, z), (0.1330, 11.0200, z), (bx + 0.0030, by + 0.0160, z)]
    return P + [(bx, by + 0.0040, z + (bz - z) * 0.22), (bx, by - 0.0050, z + (bz - z) * 0.50), (bx, by + 0.0020, z + (bz - z) * 0.78), (bx, by, bz - 0.0120), b]

# ------------------------------------------------------------------ small things and traces
def bit(ctx, id, kind, x, y, rot, z=TOP, seed=None, on=None, **p):
    ctx.place(K + "nook_bits", at=(x, y, z), rot=rot, id=id, params={"kind": kind, **p}, **({} if seed is None else {"seed": seed}), **({} if on is None else {"on": on}))

def mark(ctx, id, cell, w, x, y, rot, z=TOP, **p): return None          # drips, rings, dust, splashes: not built since 26 Dec (STYLE.md: never in view). It was: bit(ctx, id, "mark", x, y, rot, z, cell=cell, w=w, **p)

def used(ctx, id, kind, x, y, rot, **p): ctx.place(K + "used_dish", at=(x, y, TOP), rot=rot, id=id, params={"kind": kind, **p})

# ------------------------------------------------------------------ nook
def nook(ctx):
    A = lambda n: hl.load_asset(K + n); (x, y), r = COFFEE; c = A("coffee_machine"); ctx.place(K + "coffee_machine", at=(x, y, TOP), rot=r, id="coffee_machine", params={"piece": "machine"})
    ctx.place(K + "coffee_machine", at=c.SPOT, rot=9, id="coffee_pot", on="coffee_machine", params={"piece": "carafe", "level": 0.44})
    (x, y), r = TOASTER; t = A("toaster"); ctx.place(K + "toaster", at=(x, y, TOP), rot=r, id="toaster")
    # crumbs lie in front of the long side where the toast is taken out and a few under the machine
    ctx.place(K + "nook_bits", at=(4.205, 5.205, TOP), rot=151, id="toast_crumbs", params={"kind": "crumbs", "w": 0.29, "d": 0.21, "n": 64}, seed=2); ctx.place(K + "nook_bits", at=(4.045, 5.300, TOP), rot=20, id="toast_crumbs_far", params={"kind": "crumbs", "w": 0.17, "d": 0.12, "n": 13}, seed=5)
    ctx.place(K + "nook_bits", at=(3.703, 5.296, TOP), rot=195, id="coffee_beans", params={"kind": "beans"}, seed=1); ctx.place(K + "nook_bits", at=(3.822, 5.338, TOP), rot=24, id="coffee_scoop", params={"kind": "scoop"})
    ctx.place(K + "nook_bits", at=(3.966, 5.034, TOP), rot=163, id="vitamins", params={"kind": "vitamins"})
    # the second cup: mug put down wet beside the machine, spoon where the hand was, beans that jumped out of the scoop. The butter knife of the toast waits for the next slice
    mark(ctx, "coffee_ring", "mk_ring", 0.090, 3.945, 5.318, 40); mark(ctx, "coffee_drips", "mk_drips", 0.052, 3.835, 5.262, 155); used(ctx, "coffee_spoon", "tea", 4.035, 5.352, 96, dirt="coffee"); used(ctx, "butter_knife", "knife", 4.332, 5.345, 8, dirt="butter")
    for i, (x, y, r, f) in enumerate(((3.781, 5.282, 25, False), (3.765, 5.355, 140, True), (3.801, 5.367, 78, False), (3.846, 5.301, 200, True), (3.752, 5.391, 303, False), (3.870, 5.331, 11, False))): bit(ctx, f"coffee_bean_{i + 1}", "bean", x, y, r, TOP, flip=f)
    bit(ctx, "coffee_filters", "filters", 3.985, 5.015, 24, 1.4897); bit(ctx, "coffee_note", "note", 3.6195, 5.352, (0, 2.2, 90), 1.262)          # on the oak side, at the height of the eyes of nobody but Theo when he stands on a stool
    mark(ctx, "nook_dust_a", "mk_dust", 0.110, 3.679, 4.934, 5); mark(ctx, "nook_dust_b", "mk_dust", 0.070, 4.343, 4.928, 171)                      # behind the machines the cloth never gets there
    cord(ctx, "coffee", "coffee_machine", COFFEE, c.CORD, "nook", False, bow=0.012, side=1, loop=0.040, at=0.37, seed=3)
    cord(ctx, "toaster", "toaster", TOASTER, t.CORD, "nook", True, path=toaster_cord, straight=True, earth=False)

# ------------------------------------------------------------------ north counter, corner
def north(ctx):
    A = lambda n: hl.load_asset(K + n)
    # kettle on its base, handle towards the hand of somebody who comes from the range; the sharpener was used and stayed out
    (x, y), r = KETTLE; k = A("kettle"); ctx.place(K + "kettle", at=(x, y, TOP), rot=r, id="kettle_base", params={"piece": "base"}); ctx.place(K + "kettle", at=(0, 0, k.SEAT), rot=-33, id="kettle", on="kettle_base", params={"piece": "kettle", "level": 0.30})
    ctx.place(K + "knife_sharpener", at=(4.052, 11.232, TOP), rot=13, id="knife_sharpener"); cord(ctx, "kettle", "kettle_base", KETTLE, k.CORD, "n3", False, bow=0.010, side=1, loop=0.040, at=0.46, seed=5)
    # the loaf of this morning: mixer with its bowl, flour that nobody saw, the spatula put down where the hand was
    (x, y), r = MIXER; m = A("stand_mixer"); ctx.place(K + "stand_mixer", at=(x, y, TOP), rot=r, id="stand_mixer", params={"piece": "mixer"}); ctx.place(K + "stand_mixer", at=m.SEAT, rot=-31, id="mixer_bowl", on="stand_mixer", params={"piece": "bowl"})
    ctx.place(K + "nook_bits", at=(0.585, 11.155, TOP), rot=66, id="mixer_flour", params={"kind": "flour", "w": 0.17}); ctx.place(K + "nook_bits", at=(0.690, 11.415, TOP), rot=205, id="mixer_flour_2", params={"kind": "flour", "w": 0.07})
    ctx.place(K + "used_dish", at=(0.672, 11.262, TOP), rot=27, id="mixer_spatula", params={"kind": "spatula"}); cord(ctx, "mixer", "stand_mixer", MIXER, m.CORD, "w2", False, path=mixer_cord)
    # beside it: the dough hook was changed for the beater, vanilla for the pancakes stands open, its cap did not go back; batter on the stone and one splash on the tile that will be found in spring
    bit(ctx, "dough_hook", "dough_hook", 0.800, 11.575, 63); bit(ctx, "vanilla", "vanilla", 0.815, 11.395, -24); bit(ctx, "vanilla_cap", "vanilla_cap", 0.772, 11.352, 50)
    mark(ctx, "batter_drop", "mk_batter", 0.055, 0.400, 11.120, 118); mark(ctx, "batter_wall", "mk_batter", 0.065, 0.620, 11.6904, 0, 1.052, wall=True); mark(ctx, "corner_dust", "mk_dust", 0.115, 0.187, 11.617, 48)
    # blender: base, jar with soapy water that soaks since lunch, the lid beside it
    (x, y), r = BLENDER; b = A("blender_jug"); ctx.place(K + "blender_jug", at=(x, y, TOP), rot=r, id="blender_base", params={"piece": "base"}); ctx.place(K + "blender_jug", at=(0, 0, b.SEAT), rot=21, id="blender_jar", on="blender_base", params={"piece": "jug", "level": 0.16})
    ctx.place(K + "blender_jug", at=(0.916, 11.328, TOP), rot=-52, id="blender_lid", params={"piece": "lid"}); cord(ctx, "blender", "blender_base", BLENDER, b.CORD, "n1", True, bow=0.030, side=-1, seed=4); mark(ctx, "blender_water", "mk_water", 0.080, 0.985, 11.232, 20)
    # Jess's tea, right of the kettle: box left open, the bag on the nearest plate with its tag over the edge, the spoon, a few drops on the way. The mug went along to wherever she was
    ctx.place("food/pack_box", at=(4.475, 11.590, 0.9205), rot=-12, id="tea_box_open", params={"kind": "tea", "opened": 104}, seed=4); px, py, r = 4.452, 11.405, -125.0; ctx.place("kitchenware/plate", at=(px, py, TOP), rot=77, id="tea_plate", params={"kind": "bread", "glaze": "speckled"})
    b = A("nook_bits"); dx, dy = turned(r, -b.BAG_X, 0); bit(ctx, "tea_bag", "teabag", px + dx, py + dy, r, TOP + b.BAG_Z)
    used(ctx, "tea_spoon", "tea", 4.478, 11.262, 118); mark(ctx, "tea_drips", "mk_drips", 0.046, 4.398, 11.268, 60); mark(ctx, "kettle_drips", "mk_water", 0.072, 4.228, 11.342, 195); mark(ctx, "sharpener_dust", "mk_metal", 0.040, 3.990, 11.180, 21)

# ------------------------------------------------------------------ dishwasher
def dishes(ctx):
    """Nobody loads a dishwasher evenly: plates of last night in two groups with gaps, the pancake plates sticky, mugs and glasses where a lane was free, one bowl for the batter. White porcelain, a few pieces of Ellie's stoneware, one enamel mug."""
    D = hl.load_asset(K + "dishwasher"); U = hl.load_asset(K + "used_dish"); P, S = U.profile("plate"), U.profile("side"); H = lambda k: U.SIZE[k][1]; n = [0]
    def put(kind, where, glaze=0, dirt=None):
        n[0] += 1; at, rot = where; p = {"kind": kind, "glaze": glaze}      # equal pieces share one mesh, their spin turns the stain
        if dirt: p["dirt"] = dirt
        ctx.place(K + "used_dish", at=tuple(round(v, 5) for v in at), rot=tuple(round(v, 3) for v in rot), id=f"dw_{kind}_{n[0]}", on="dishwasher", params=p)
    # lower rack, left: dinner plates. A row is 30 mm deep, a dinner plate 24 mm, so neighbours never touch
    for row, glaze, dirt, spin, dx in ((0, 0, "sauce", 70, 0.002), (1, 0, "sauce", 205, -0.0015), (2, 1, "crumbs", 330, 0.001), (4, 0, "sauce", 285, -0.0008), (5, 0, "syrup", 15, -0.002), (6, 0, None, 120, 0.003), (8, 2, "syrup", 250, 0.0), (9, 0, "crumbs", 160, -0.0018)): put("plate", D.stand("l", row, P, spin, dx), glaze, dirt)
    for row, glaze, dirt, spin, dx in ((11, 0, None, 40, 0.014), (12, 3, "crumbs", 290, -0.022)): put("side", D.stand("l", row, S, spin, dx), glaze, dirt)
    # lower rack, right: small plates and the lid of a food box in the front rows, behind them, where there are no tines, the batter bowl upside down
    for row, glaze, dirt, spin, dx in ((0, 0, "crumbs", 95, 0.002), (1, 0, "syrup", 230, -0.001), (2, 0, "milk", 310, -0.003), (3, 1, None, 180, 0.001)): put("side", D.stand("r", row, S, spin, dx), glaze, dirt)
    put("lid", D.stand("r", 5, [(0.0530, 0.0), (0.0570, 0.0012), (0.0580, 0.0070)], 0, 0.0), 2); put("mixing", D.down(0.1310, 0.1250, H("mixing"), 40, D.LOW), 1, "oats")
    # upper rack, left lanes (middle x -0.183 and -0.061): mugs with their handles along the lane, glasses in what was left
    for kind, x, y, yaw, glaze, dirt in (("mug", -0.186, -0.150, -79, 0, "coffee"), ("mug", -0.180, -0.060, 74, 2, None), ("tall", -0.173, 0.046, 10, 0, "milk"), ("tumbler", -0.194, 0.124, 200, 0, None), ("wine", -0.063, -0.182, 0, 0, None), ("wine", -0.057, -0.094, 0, 0, None), ("mug", -0.064, 0.008, 104, 1, "coffee"), ("mug", -0.058, 0.150, 68, 4, None)):
        put(kind, D.down(x, y, H(kind), yaw), glaze, dirt)
    # upper rack, right: cereal bowls, a food box, a small glass, one mug more
    for kind, x, y, yaw, glaze, dirt in (("bowl", 0.0865, -0.1460, 30, 0, "milk"), ("bowl", 0.1630, -0.0050, 200, 3, "oats"), ("box", 0.0665, 0.1450, 88.5, 0, None), ("mug", 0.1850, 0.1520, 100, 0, None), ("tumbler", 0.2050, -0.1740, 0, 0, "milk")): put(kind, D.down(x, y, H(kind), yaw), glaze, dirt)
    # what the children had: a plastic cup, two small bowls that held berries and chocolate chips, squeezed in between
    for kind, x, y, yaw, glaze in (("kid", 0.042, -0.036, 15, 1), ("prep", 0.042, 0.030, 0, 0), ("prep", -0.170, 0.198, 0, 0)): put(kind, D.down(x, y, H(kind), yaw), glaze)
    # one teaspoon slipped through on Thursday and lies on the floor of the tub, behind the arm
    put("tea", ((-0.150, 0.248, D.CB + 0.0005), (0, 0, 97)))
    # cutlery tray: lanes 43 mm wide, two pieces behind each other; turned a little as far as the lane allows
    for kind, lane, y, yaw, dx in (("fork", 0, -0.104, 1.6, 0.002), ("fork", 0, 0.101, 182.0, -0.003), ("knife", 1, -0.100, -3.1, 0.001), ("fork", 1, 0.114, -1.4, 0.004), ("spoon", 2, -0.108, 0.4, 0.0), ("knife", 3, 0.074, 177.2, -0.002), ("tea", 4, 0.092, -3.0, 0.001), ("fork", 6, -0.090, 179.0, 0.0), ("knife", 7, -0.099, 2.4, -0.004), ("spoon", 7, 0.113, 180.4, 0.0), ("knife", 5, -0.100, 2.9, 0.002)):
        put(kind, D.lay(lane, y, yaw, dx))
    for kind, lane, y, yaw, dx, glaze, dirt in (("tea", 4, -0.066, 2.6, 0.0, 0, "coffee"), ("spoon", 2, 0.106, 180.2, 0.0004, 0, "milk"), ("fork", 5, 0.112, 1.9, -0.001, 0, None), ("straw", 8, -0.1065, 0.6, -0.004, 0, None), ("straw", 8, 0.1070, 179.2, 0.001, 1, None)): put(kind, D.lay(lane, y, yaw, dx), glaze, dirt)

def place(ctx):
    ctx.place(K + "dishwasher", at=(0.41, 7.25, 0), rot=90, id="dishwasher"); dishes(ctx); nook(ctx); north(ctx)
    ctx.place(K + "hand_mixer", at=(0.330, 6.655, TOP), rot=62, id="hand_mixer"); mark(ctx, "cream_drops", "mk_batter", 0.048, 0.505, 6.562, 250)          # taken out of its drawer and never put back
