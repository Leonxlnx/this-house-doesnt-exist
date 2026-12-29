"""Built-in dishwasher, 24 inch, Halvorn (same maker as the fridge): steel front with a bar handle, keys on the upper edge of the door, steel tub, two racks and a cutlery tray.
Origin: middle of the footprint on the floor, front -Y, for a slot 0.60 wide and 0.88 high whose cabinet fronts stand at y -0.31. Door front y -0.322, handle to y -0.388.
Parts for behaviors/dishwasher.js: door, rack_low, rack_up, tray, spray_low, spray_up, btn_start, btn_mode, indicator, light; soap_lid opens by hand, sign (dirty or clean) turns by hand.
Dishes are loose props of the layout: stand(), down(), lay() give place and rotation in the frame of the dishwasher with the racks pushed in.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Matrix
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
RAD = math.radians
META = {"id": "dishwasher", "size": [0.594, 0.69, 0.872], "room": "f1_kitchen"}
W = 0.594; YF = -0.262; T = 0.060                       # width, front edge of the tub, thickness of the door
DZ0, DZ1, HZ = 0.120, 0.868, 0.1528                     # door from .. to, hinge height: the rim of the open door lies at HZ - 0.0022 = 0.1506, a hair under the floor of the tub (0.152, no flicker where they overlap) and 1.9 mm under the wheels of the rack (0.1525)
CW, CD, CB, CT = 0.546, 0.545, 0.152, 0.845             # tub: width, depth, floor, ceiling
RW = 0.500                                              # all racks
LOW = {"z": 0.198, "d": 0.500, "y": 0.012, "h": 0.115}  # floor wires (upper edge), depth, middle, height of the sides
UP = {"z": 0.534, "d": 0.470, "y": 0.004, "h": 0.085}
TRAY = {"z": 0.756, "d": 0.440, "y": -0.010, "h": 0.030}
TILT = 10.0; TINE = 0.0018; TINE_H = 0.095; PITCH = 0.030  # rows of tines: 30 mm apart, a plate with its 24 mm fits with 2 mm to spare
COL = {"l": -0.106, "r": 0.1375}                        # middle of the plates on the left, of the small plates on the right
ROWS = {"l": 14, "r": 7}; Y0 = -0.205                   # first row, in the frame of the rack
XW = [-0.226, -0.196, -0.166, -0.136, -0.106, -0.076, -0.046, -0.016, 0.0145, 0.045, 0.076, 0.1065, 0.1375, 0.168, 0.198, 0.228]      # wires front to back, one under the middle of every plate
RIB = 0.046                                             # cutlery tray: lanes 43 mm wide, a spoon needs 41

# ------------------------------------------------------------------ where dishes stand (used by the layout)
def euler(R):
    """Blender XYZ angles in degrees of a rotation matrix (rows)."""
    b = -math.asin(max(-1, min(1, R[2][0]))); return tuple(math.degrees(v) for v in (math.atan2(R[2][1], R[2][2]), b, math.atan2(R[1][0], R[0][0])))

def turn(a, spin, yaw=0.0):
    """Rz(yaw) Rx(a) Rz(spin): tilts a thing about X after it was turned on its own axis."""
    ca, sa, cs, ss, cy, sy = math.cos(RAD(a)), math.sin(RAD(a)), math.cos(RAD(spin)), math.sin(RAD(spin)), math.cos(RAD(yaw)), math.sin(RAD(yaw))
    M = [[cs, -ss, 0], [ca * ss, ca * cs, -sa], [sa * ss, sa * cs, ca]]; return euler([[cy * M[0][k] - sy * M[1][k] for k in range(3)], [sy * M[0][k] + cy * M[1][k] for k in range(3)], M[2]])

def stand(col, row, profile, spin=0.0, dx=0.0, gap=0.0004):
    """Plate in the lower rack, leaning with its back against tine row `row` of column `col`, eating side to the front. profile: [(r, z), ...] of the plate."""
    c, s = math.cos(RAD(TILT)), math.sin(RAD(TILT)); up = max(r * c - z * s for r, z in profile) + 0.0005
    y = Y0 + row * PITCH + up * s / c - (TINE + gap) / c; return (COL[col] + dx, LOW["y"] + y, LOW["z"] + up), turn(90 - TILT, spin)

def down(x, y, height, yaw=0.0, rack=UP):
    """Mug, glass or bowl upside down on the wires of a rack, x and y in the frame of that rack."""
    return (x, rack["y"] + y, rack["z"] + height + 0.0005), (180.0, 0.0, yaw)

def lay(lane, y, yaw=0.0, dx=0.0):
    """Cutlery flat in lane 0 (left) to 8 of the tray; yaw 180 turns the head to the front."""
    return ((lane - 4) * RIB + dx, TRAY["y"] + y, TRAY["z"] + 0.0005), (0.0, 0.0, yaw)

# ------------------------------------------------------------------ racks
def basket(ctx, name, d, h, xs, ys, dip=0.0):
    """Coated wire basket, floor wires with their upper edge at z 0. Parts without a parent, in the frame of the rack."""
    w = RW; zr = -0.0036; P = [hl.tube(name, ac.wire_ring(w, d, 0.030, h, dip), 0.0027, mat=ctx.mat("appliances_rack"), n=8, closed=True), hl.tube(name, ac.wire_ring(w, d, 0.030, h * 0.46, 0), 0.0019, mat=ctx.mat("appliances_rack"), n=6, closed=True), hl.tube(name, ac.wire_ring(w, d, 0.030, zr, 0), 0.0027, mat=ctx.mat("appliances_rack"), n=8, closed=True)]
    a, b = w / 2 - 0.0036, d / 2 - 0.0036; L = []; top = {round(p[0], 4): p[2] for p in ac.wire_ring(w, d, 0.030, h, dip) if p[1] < -d / 2 + 0.002}
    def front(x):                                            # height of the dipped front rim at x
        k = sorted(top.items()); return next((z0 + (z1 - z0) * (x - x0) / max(x1 - x0, 1e-6) for (x0, z0), (x1, z1) in zip(k, k[1:]) if x0 <= x <= x1), h)
    for x in xs: L += [((x, -b, -0.0017), (x, b, -0.0017), 0.0017), ((x, -b, -0.0017), (x, -b, front(x)), 0.0017), ((x, b, -0.0017), (x, b, h), 0.0017)]
    for y in ys: L += [((-a, y, -0.0053), (a, y, -0.0053), 0.0019), ((-a, y, -0.0053), (-a, y, h), 0.0017), ((a, y, -0.0053), (a, y, h), 0.0017)]
    return P + [rc.rods(ctx, name, L, "appliances_rack", n=6, caps=False)]

def sides(ctx, o, d, h, dip=0.0):
    """Colliders of a basket: floor and four thin walls."""
    ctx.col(o, (RW, d, 0.005), (0, 0, -0.0025))
    for s in (-1, 1): ctx.col(o, (0.005, d, h), (s * (RW / 2 - 0.0025), 0, h / 2))
    ctx.col(o, (RW, 0.005, h - dip), (0, -d / 2 + 0.0025, (h - dip) / 2)); ctx.col(o, (RW, 0.005, h), (0, d / 2 - 0.0025, h / 2))

def grip(ctx, w, y, z, mat="k_plastic_grey"):
    """Plastic handle clipped over the front rim."""
    return rc.loft(ctx, "grip", rc.rounded([(w, 0.017, 0.006, -0.0045), (w, 0.017, 0.006, 0.0050), (w - 0.010, 0.009, 0.003, 0.0050)], {1: 0.0028}, 3), mat, None, (0, y, z), "front", cap0=True, segs=4)

def lower_rack(ctx, root):
    d, h = LOW["d"], LOW["h"]; ys = [-0.232 + i * 0.0357 for i in range(14)]; P = basket(ctx, "rack_low", d, h, XW, ys, 0.028); L = []; t = math.tan(RAD(TILT))
    for c in "lr":
        half = 0.052 if c == "l" else 0.044
        for i in range(ROWS[c]):
            y = Y0 + i * PITCH
            for s in (-1, 1): L.append(((COL[c] + s * half, y - 0.004 * t, -0.004), (COL[c] + s * half, y + TINE_H * t, TINE_H), TINE))
        for s in (-1, 1): L.append(((COL[c] + s * half, Y0 - 0.012, -0.0035), (COL[c] + s * half, Y0 + (ROWS[c] - 1) * PITCH + 0.012, -0.0035), 0.0019))      # the wire a row of tines is welded on
    P.append(rc.rods(ctx, "tines", L, "appliances_rack", n=6)); P.append(grip(ctx, 0.150, -d / 2 - 0.0006, h - 0.028))
    for s in (-1, 1):
        for y in (-0.165, 0.165):
            P.append(hl.lathe("wheel", [(0.0045, -0.0004), (0.0165, 0.0006), (0.0180, 0.0020), (0.0180, 0.0080), (0.0165, 0.0094), (0.0060, 0.0104), (0.0040, 0.0120), (0, 0.0122)], (s * 0.2395, y, -0.0275), ctx.mat("k_plastic_grey"), None, 24, rot=(0, 0, 0 if s > 0 else 180), axis="x"))
            P.append(hl.box("fork", (0.0024, 0.022, 0.034), (s * 0.2372, y, -0.0165), ctx.mat("k_plastic_grey"), None, 0.0008)); P.append(hl.box("clip", (0.012, 0.030, 0.0085), (s * 0.2425, y, 0.0005), ctx.mat("k_plastic_grey"), None, 0.0016))
    o = ac.one(P, "rack_low", root); o.location = (0, LOW["y"], LOW["z"]); sides(ctx, o, d, h, 0.028)
    for c in "lr":
        for i in range(ROWS[c]): ctx.col(o, (0.112 if c == "l" else 0.096, 2 * TINE, TINE_H), (COL[c], Y0 + i * PITCH + TINE_H / 2 * t, TINE_H / 2), (-TILT, 0, 0))
    ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.46, "name": "lower rack", "feel": "generic", "part": "rack_low", "mass": 2.6, "friction": 5}); return o

def spray(ctx, parent, part, R, at, name):
    """Flat pressed-steel arm with slanted jets, turned a little so that it does not stand parallel to the wires."""
    S = [ac.along_x(ac.egg(w, t, 0, cx=c, n=18, e=3.0), x) for x, w, t, c in ((-R, 0.012, 0.0040, -0.007), (-R + 0.005, 0.027, 0.0085, -0.006), (-R * 0.5, 0.042, 0.0110, 0.002), (-0.030, 0.052, 0.0125, 0), (0.030, 0.052, 0.0125, 0), (R * 0.5, 0.042, 0.0110, -0.002), (R - 0.005, 0.027, 0.0085, 0.006), (R, 0.012, 0.0040, 0.007))]
    P = [ac.skin(ctx, part, S, "appliances_steel"), hl.lathe("hub", [(0.0165, -0.0115), (0.0230, -0.0100), (0.0245, -0.0040), (0.0245, 0.0068), (0.0215, 0.0092), (0.0120, 0.0098), (0.0100, 0.0128), (0, 0.0132)], (0, 0, 0), ctx.mat("k_plastic_grey"), None, 28)]
    J = []
    for i, k in enumerate((0.90, 0.72, 0.55, 0.36, 0.20)):
        for s in (-1, 1): x = s * R * (k - 0.03 * (s > 0)); J.append((x, (0.006 if i % 2 else -0.007) * s, 0.0044 if k > 0.8 else 0.0058, 0.0110, 0.0024, 0.0008))
    P.append(rc.slots(ctx, "jets", J, None)); o = ac.one(P, part, parent); o.location = at; o.rotation_euler = (0, 0, RAD(31 if part == "spray_low" else -54))
    ctx.hs(o, {"joint": "rotary", "axis": "z", "min": 0, "max": 360, "endless": True, "driven": True, "name": name, "feel": "generic", "part": part}); return o

def upper_rack(ctx, root):
    d, h = UP["d"], UP["h"]; xs = [-0.226 + i * 0.0323 for i in range(15)]; ys = [-0.214 + i * 0.0389 for i in range(12)]; P = basket(ctx, "rack_up", d, h, xs, ys, 0.022); L = []
    for x in (-0.122, 0.0):                                    # two rows of short tines make lanes for mugs and glasses, the right half stays open for bowls
        for i in range(11): L.append(((x, -0.195 + i * 0.039, -0.004), (x + 0.004, -0.195 + i * 0.039, 0.045), 0.0017))
        L.append(((x, -0.205, -0.0035), (x, 0.205, -0.0035), 0.0019))
    P.append(rc.rods(ctx, "tines", L, "appliances_rack", n=6)); P.append(grip(ctx, 0.120, -d / 2 - 0.0006, h - 0.022))
    for s in (-1, 1):
        P.append(hl.box("runner", (0.0070, 0.462, 0.0150), (s * 0.2575, 0, 0.036), ctx.mat("appliances_steel"), None, 0.0014, grain="y"))
        for y in (-0.170, 0.150): P.append(hl.box("hook", (0.0060, 0.040, 0.0560), (s * 0.2515, y, 0.0450), ctx.mat("k_plastic_grey"), None, 0.0016))
    za = -0.024; P.append(hl.tube("feed", [(0, 0.004, za - 0.0005), (0, 0.10, za - 0.0005), (0, d / 2 + 0.018, za - 0.0005)], 0.0085, mat=ctx.mat("k_plastic_grey"), n=14)); P.append(hl.cyl("feed_ring", 0.0125, 0.016, (0, d / 2 + 0.019, za - 0.0005), ctx.mat("k_plastic_grey"), None, 0.0016, 22, axis="y"))
    for y in (0.055, 0.165): P.append(hl.box("feed_clip", (0.024, 0.007, 0.0150), (0, y, -0.0120), ctx.mat("k_plastic_grey"), None, 0.0014))
    o = ac.one(P, "rack_up", root); o.location = (0, UP["y"], UP["z"]); sides(ctx, o, d, h, 0.022)
    for x in (-0.122, 0.0): ctx.col(o, (0.0040, 0.405, 0.045), (x + 0.002, 0, 0.0225))
    ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.42, "name": "upper rack", "feel": "generic", "part": "rack_up", "mass": 2.0, "friction": 4})
    hl.cyl("hub_post", 0.0110, 0.0165, (0, 0, za - 0.0060), ctx.mat("k_plastic_grey"), o, 0.001, 20); spray(ctx, o, "spray_up", 0.205, (0, 0, za - 0.0180), "upper spray arm"); return o

def tray(ctx, root):
    d, h = TRAY["d"], TRAY["h"]; xs = [-0.230 + i * 0.023 for i in range(21)]; ys = [-0.200 + i * 0.050 for i in range(9)]; P = basket(ctx, "tray", d, h, xs, ys, 0.0)
    for i in range(10):
        x = (i - 4.5) * RIB; P.append(hl.box("rib", (0.0024, 0.370, 0.0130), (x, -0.005, 0.0064), ctx.mat("k_plastic_grey"), None, 0.0008, 1))
    for y in (-0.190, -0.005, 0.180): P.append(hl.box("bar", (0.440, 0.0050, 0.0030), (0, y, -0.0086), ctx.mat("k_plastic_grey"), None, 0.0008, 1))
    P.append(grip(ctx, 0.110, -d / 2 - 0.0006, h - 0.004))
    for s in (-1, 1): P.append(hl.box("runner", (0.0070, 0.420, 0.0120), (s * 0.2575, 0, 0.0140), ctx.mat("appliances_steel"), None, 0.0014, grain="y"))
    o = ac.one(P, "tray", root); o.location = (0, TRAY["y"], TRAY["z"]); sides(ctx, o, d, h)
    for i in range(10): ctx.col(o, (0.0024, 0.370, 0.0130), ((i - 4.5) * RIB, -0.005, 0.0065))
    ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.40, "name": "cutlery tray", "feel": "generic", "part": "tray", "mass": 0.9, "friction": 2.5}); return o

# ------------------------------------------------------------------ door
def door(ctx, root):
    M = ctx.mat; H = DZ1 - DZ0; zc = (DZ0 + DZ1) / 2 - HZ; top = DZ1 - HZ; d = hl.empty("dw_door", (0, YF, HZ), root)
    R = [(W - 0.016, H - 0.016, 0.003, 0.016, 0, zc), (W, H, 0.003, 0.016, 0, zc), (W, H, 0.003, T, 0, zc), (W - 0.030, H - 0.030, 0.002, T, 0, zc)]
    rc.loft(ctx, "dw_front", rc.rounded(R, {1: 0.001, 2: 0.0034}, 4), "fridge_steel", d, face="front", grain="z", segs=5, seed=21)
    R = [(W - 0.006, H - 0.006, 0.004, -0.017, 0, zc), (W - 0.006, H - 0.006, 0.004, -0.0022, 0, zc), (0.450, 0.630, 0.040, -0.0022, 0, zc - 0.010), (0.430, 0.610, 0.030, -0.0200, 0, zc - 0.010)]
    rc.loft(ctx, "dw_liner", rc.rounded(R, {1: 0.002, 2: 0.006}, 3), "appliances_tub", d, face="back", grain="z", segs=6, seed=5)
    rc.handle(ctx, "dw_handle", 0.500, d, (0, -T, top - 0.078)); ac.prints(ctx, "dw_brand", [("halvorn", -0.214, -T - 0.0004, top - 0.030, 0.88)], d)
    # keys, words and lamps on the upper edge: they face up while the door is shut and look at the person when it is open
    hl.box("dw_strip", (0.300, 0.046, 0.0016), (0, -0.0360, top + 0.0002), M("range_glass_black"), d, 0.0005); zs = top + 0.0010
    ac.prints(ctx, "dw_legend", [("dw_legend", 0, 0, 0, 1.0)], d, (0.004, -0.0450, zs + 0.0003), (-90, 0, 0)); rc.slots(ctx, "dw_dots", [(0.004 + 0.049 + i * 0.017, -0.0300, zs + 0.0002, 0.0022, 0.0022, 0.0003) for i in range(4)], d, "k_print_white")
    for part, x, label in (("btn_start", -0.091, "start dishwasher"), ("btn_mode", 0.029, "programme")):
        b = rc.loft(ctx, part, rc.rounded([(0.022, 0.0105, 0.0030, -0.0010), (0.022, 0.0105, 0.0030, 0.0021), (0.017, 0.0055, 0.0015, 0.0021)], {1: 0.0007}, 2), "fridge_key", d, (x, -0.0250, zs), segs=3)
        ctx.hs(b, {"joint": "press", "axis": "-z", "depth": 0.0016, "name": label, "feel": "button", "part": part})
    ac.lamp(ctx, "indicator", 0.0019, (0.268, -T + 0.0001, top - 0.022), d, "dishwasher_on", "appliances_led_blue")
    # inside of the door: detergent flap, rinse aid cap, vent, screws, rating plate on the left edge
    y = -0.0200; x0, z0 = -0.030, zc - 0.030; rc.loft(ctx, "dispenser", rc.rounded([(0.206, 0.108, 0.012, y - 0.0005), (0.206, 0.108, 0.012, y + 0.0110), (0.194, 0.096, 0.008, y + 0.0110)], {1: 0.003}, 3), "k_plastic_grey", d, (x0, 0, z0), "back", segs=4)
    f = hl.empty("soap_lid", (x0 + 0.043, y + 0.0112, z0 - 0.036), d); rc.loft(ctx, "soap_flap", rc.rounded([(0.088, 0.072, 0.006, 0.0002, 0, 0.036), (0.088, 0.072, 0.006, 0.0048, 0, 0.036), (0.080, 0.064, 0.004, 0.0048, 0, 0.036)], {1: 0.0014}, 2), "k_plastic_liner", f, face="back", cap0=True, segs=3)
    rc.slots(ctx, "soap_cup", [(x0 + 0.043, y + 0.0110, z0, 0.0740, 0.0002, 0.0580)], d)          # dark cup behind the flap
    hl.box("soap_latch", (0.018, 0.0040, 0.0070), (0, 0.0068, 0.0670), M("k_plastic_grey"), f, 0.0010); ac.prints(ctx, "soap_print", [("dw_soap", 0, 0, 0, 0.86)], f, (0, 0.0051, 0.0330), (0, 0, 180))
    ctx.hs(f, {"joint": "hinge", "axis": "-x", "min": 0, "max": 100, "name": "detergent lid", "feel": "lid", "gravity": False, "part": "soap_lid"})
    hl.lathe("rinse_cap", [(0.0235, 0), (0.0235, 0.0030), (0.0225, 0.0042), (0.0150, 0.0044), (0.0145, 0.0062), (0, 0.0062)], (x0 - 0.056, y + 0.0110, z0), M("k_plastic_grey"), d, 30, rot=(0, 0, 180), axis="y"); ac.prints(ctx, "rinse_print", [("dw_rinse", 0, 0, 0, 0.80)], d, (x0 - 0.056, y + 0.0174, z0 - 0.002), (0, 0, 180))
    hl.lathe("vent", [(0.0290, 0), (0.0290, 0.0022), (0.0270, 0.0038), (0.0215, 0.0038), (0.0205, 0.0018), (0, 0.0018)], (-0.150, y + 0.0001, zc + 0.220), M("k_plastic_grey"), d, 30, rot=(0, 0, 180), axis="y"); rc.slots(ctx, "vent_slots", [(-0.150, y + 0.0021, zc + 0.220 + (i - 2) * 0.0068, 0.034 - abs(i - 2) * 0.008, 0.0004, 0.0026) for i in range(5)], d)
    s = rc.small_screw(ctx, "door_screw", 0.0036, (-0.283, -0.0022, zc - 0.250), M("range_wire"), d, "y")
    for x, z in ((-0.283, zc + 0.020), (-0.283, zc + 0.330), (0.283, zc - 0.250), (0.283, zc + 0.020), (0.283, zc + 0.330)): hl.copy(s, (x, -0.0022, z))
    ac.prints(ctx, "dw_plate", [("plate_dw", 0, 0, 0, 0.54)], d, (-W / 2 - 0.0003, -0.0390, zc + 0.150), (0, 0, -90))
    hl.box("strike", (0.026, 0.0140, 0.0060), (0, 0.0050, top - 0.0110), M("k_zinc"), d, 0.0010)           # goes into the latch in the upper frame
    # Nora's sign, cut from a cereal box, on a strip of magnet: one word for each way up. Nobody hangs it straight. Fingers beside the handle, drops low down where the floor is mopped, dried runs inside
    g = hl.empty("sign", (0.1720, -T - 0.0009, top - 0.2050), d, (0, 4.5, 0)); q = ac.prints(ctx, "sign_print", [("magnet", 0, -0.00095, 0, 0.985)], None); q.data.materials[0] = M("appliances_label")
    ac.one([hl.box("sign_card", (0.1000, 0.0016, 0.0440), (0, 0, 0), M("k_paper_white"), None, 0.0003, 1), q], "sign_mesh", g); ctx.hs(g, {"joint": "rotary", "axis": "y", "min": 0, "max": 180, "detents": [0, 180], "name": "dishwasher sign", "feel": "knob_click", "part": "sign", "mat": "cardboard"})
    ctx.col(d, (W, T - 0.024, H), (0, -T / 2 - 0.012, zc)); ctx.col(d, (W, 0.0215, 0.046), (0, -0.0130, zc + H / 2 - 0.023)); ctx.col(d, (W, 0.0215, 0.040), (0, -0.0130, zc - H / 2 + 0.020))
    for k in (-1, 1): ctx.col(d, (0.070, 0.0215, H - 0.090), (k * (W / 2 - 0.035), -0.0130, zc))
    ctx.hs(d, {"joint": "hinge", "axis": "x", "min": 0, "max": 90, "name": "dishwasher", "feel": "dishwasher_door", "part": "door"}); return d

# ------------------------------------------------------------------ body
def body(ctx, root):
    M = ctx.mat; fz = (0.110 + 0.866) / 2; cz = (CB + CT) / 2; ch = CT - CB; yb = YF + CD
    rc.loft(ctx, "casing", [(0.588, 0.754, 0.004, 0.004, 0, fz), (0.588, 0.754, 0.004, CD + 0.017, 0, fz)], "k_zinc", root, (0, YF, 0), "back")
    R = [(0.590, 0.756, 0.003, -0.010, 0, fz), (0.590, 0.756, 0.003, 0, 0, fz), (CW, ch, 0.022, 0, 0, cz), (CW, ch, 0.022, -CD, 0, cz), (CW - 0.12, ch - 0.12, 0.020, -CD, 0, cz)]
    rc.loft(ctx, "tub", rc.rounded(R, {1: 0.0015, 2: 0.005, 3: 0.016}, 4), "appliances_tub", root, (0, YF, 0), "front", segs=6, grain="z", seed=2)
    hl.tube("dw_gasket", [(x, YF + 0.0014, z + cz) for x, z in hl.rounded_rect(0.568, 0.715, 0.034, 7)], 0.0030, mat=M("k_gasket"), parent=root, n=8, closed=True)
    hl.box("latch", (0.044, 0.0008, 0.0100), (0, YF - 0.0003, DZ1 - 0.0110), M("range_void"), root, 0)
    rc.kick_plate(ctx, root, W, 0.003, 0.104, -0.223)
    # sump with filter, lower arm on its post, feed pipe for the upper arm, spray head in the ceiling
    hl.lathe("sump", [(0.110, 0), (0.108, 0.0014), (0.094, 0.0020), (0.0500, 0.0020), (0.0490, 0.0006), (0, 0.0006)], (0, 0.012, CB), M("appliances_steel"), root, 48); rc.slots(ctx, "sump_holes", [(math.cos(a) * r, 0.012 + math.sin(a) * r, CB + 0.0022, 0.0030, 0.0030, 0.0003) for r, n in ((0.058, 20), (0.068, 24), (0.078, 28), (0.088, 32)) for a in (2 * math.pi * i / n for i in range(n))], root)
    hl.lathe("filter", [(0.0360, 0), (0.0360, 0.0060), (0.0345, 0.0078), (0.0320, 0.0078), (0.0310, 0.0020), (0, 0.0020)], (0.058, -0.052, CB + 0.0004), M("k_plastic_grey"), root, 32); hl.box("filter_grip", (0.056, 0.0040, 0.0060), (0.058, -0.052, CB + 0.0050), M("k_plastic_grey"), root, 0.0010, rot=(0, 0, 24))
    hl.cyl("post", 0.0150, 0.0080, (0, 0.012, CB + 0.0004), M("k_plastic_grey"), root, 0.001, 24); spray(ctx, root, "spray_low", 0.218, (0, 0.012, 0.1710), "lower spray arm")
    hl.box("riser", (0.048, 0.0140, 0.336), (0, yb - 0.0072, CB + 0.172), M("k_plastic_grey"), root, 0.0040, 3); hl.cyl("riser_socket", 0.0165, 0.0170, (0, yb - 0.0070, UP["z"] - 0.0245), M("k_plastic_grey"), root, 0.0020, 26, axis="y")
    hl.lathe("top_spray", [(0.0300, 0), (0.0300, 0.0030), (0.0250, 0.0110), (0.0120, 0.0140), (0, 0.0145)], (0, 0.020, CT), M("k_plastic_grey"), root, 28, rot=(180, 0, 0)); rc.slots(ctx, "top_holes", [(math.cos(a) * 0.015, 0.020 + math.sin(a) * 0.015, CT - 0.0137, 0.0028, 0.0028, 0.0016) for a in (2 * math.pi * i / 6 for i in range(6))], root)
    for s in (-1, 1):
        for z, w in ((UP["z"] + 0.036, 0.500), (TRAY["z"] + 0.014, 0.470)): hl.box("rail", (0.0105, w, 0.0190), (s * (CW / 2 - 0.0053), -0.004, z), M("appliances_steel"), root, 0.0016, grain="y"); hl.box("rail_stop", (0.0112, 0.012, 0.0215), (s * (CW / 2 - 0.0057), -0.004 - w / 2 + 0.0058, z), M("k_plastic_grey"), root, 0.0016)
    l = rc.loft(ctx, "tub_lens", rc.rounded([(0.060, 0.026, 0.006, 0), (0.060, 0.026, 0.006, 0.0030), (0.048, 0.014, 0.004, 0.0040)], {1: 0.0014}), "k_led_white", root, (0.150, -0.140, CT - 0.0002)); l.rotation_euler = (math.pi, 0, 0); l["group"] = "dishwasher"
    ctx.fx("dw_light", {"part": "light", "light": {"group": "dishwasher", "type": "point", "watts": 2.4, "kelvin": 5000}}, (0.120, -0.150, CT - 0.045), root)
    t = 0.020; ym = (YF + 0.300) / 2; dy = 0.300 - YF
    for s in (-1, 1): ctx.col(root, (t, dy, 0.756), (s * (CW / 2 + t / 2), ym, fz))
    ctx.col(root, (CW, dy, CB - 0.110), (0, ym, (CB + 0.110) / 2)); ctx.col(root, (CW, dy, t), (0, ym, CT + t / 2)); ctx.col(root, (CW, 0.016, ch), (0, yb + 0.008, cz)); ctx.col(root, (W, 0.500, 0.100), (0, 0.027, 0.052))

@lean.tight(0.0003, 0.2)
def build(ctx, seed=0):
    root = ctx.root("dishwasher"); ctx.hs(root, {"behavior": "dishwasher"}); body(ctx, root); lower_rack(ctx, root); upper_rack(ctx, root); tray(ctx, root); door(ctx, root); return root
