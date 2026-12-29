"""Drip coffee machine for 12 cups (Corvane) and its glass carafe. piece "machine" | "carafe": two loose things, the carafe stands on the warming plate.
Machine: origin middle of the footprint, front -Y, 0.200 x 0.250 x 0.351, lid opens 52 degrees (under the shelf of the nook there is no room for more). Carafe: origin middle of its foot, handle to -Y, spout to +Y.
Place of the carafe in the frame of the machine: SPOT. Behaviours: coffee_machine, coffee_carafe.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "coffee_machine", "size": [0.200, 0.262, 0.351], "room": "f1_kitchen"}
W = 0.200; HOT = (0.0, -0.046); PLATE = 0.0494          # middle of the warming plate and its upper side
SPOT = (0.0, -0.046, PLATE + 0.0005)
CORD = (-0.060, 0.147, 0.030)                           # where the cord begins, behind its rubber sleeve
GLASS = [(0.0480, 0.0), (0.0520, 0.0010), (0.0565, 0.0060), (0.0640, 0.0260), (0.0660, 0.0480), (0.0650, 0.0800), (0.0610, 0.1060), (0.0530, 0.1260), (0.0475, 0.1340), (0.0465, 0.1420)]      # outside of the carafe

def machine(ctx, root):
    M = ctx.mat; bk = "k_plastic_black"
    side = rc.fil([(-0.125, 0.006), (0.125, 0.006), (0.125, 0.290), (-0.121, 0.290), (-0.121, 0.236), (0.034, 0.236), (0.034, 0.046), (-0.125, 0.046)], [0.004, 0.006, 0.0005, 0.0005, 0.009, 0.013, 0.010, 0.010], 4)
    hl.extrude("body", side, W, (-W / 2, 0, 0), M(bk), root, 0.0045, 3, plane="yz", grain="z")
    # steel band under the lid, dark well inside it with the filter basket and the opening of the tank
    R = [(W - 0.0012, 0.2448, 0.010, 0.2902, 0, 0.002), (W + 0.0008, 0.2468, 0.011, 0.2912, 0, 0.002), (W + 0.0008, 0.2468, 0.011, 0.3380, 0, 0.002), (0.1880, 0.2340, 0.008, 0.3380, 0, 0.002), (0.1880, 0.2340, 0.008, 0.3360, 0, 0.002)]
    rc.loft(ctx, "band", rc.rounded(R, {2: 0.0032, 3: 0.0012}, 3), "appliances_steel", root, cap1=False, grain="x", segs=5)
    rc.loft(ctx, "well", [(0.1884, 0.2344, 0.008, 0.3372, 0, 0.002), (0.1884, 0.2344, 0.008, 0.2952, 0, 0.002)], bk, root, segs=5)
    hx, hy = HOT; hl.lathe("basket", [(0, 0), (0.0590, 0), (0.0600, 0.0010), (0.0600, 0.0360), (0.0590, 0.0372), (0.0565, 0.0372), (0.0555, 0.0360), (0.0500, 0.0030), (0, 0.0030)], (hx, hy, 0.2954), M(bk), root, 48)
    hl.box("basket_grip", (0.030, 0.005, 0.008), (hx, hy - 0.0610, 0.3270), M(bk), root, 0.0015)
    def flute(r, z, a=0.026): return [(hx + r * (1 + a * math.cos(30 * t)) * math.cos(t), hy + r * (1 + a * math.cos(30 * t)) * math.sin(t), z + (0.0012 * math.sin(3 * t) if z > 0.32 else 0)) for t in (2 * math.pi * i / 120 for i in range(120))]
    ac.skin(ctx, "filter_paper", [flute(0.0470, 0.2990), flute(0.0528, 0.3330), flute(0.0523, 0.3331), flute(0.0466, 0.2996)], "appliances_filter", root)
    g = hl.lathe("grounds", [(0, 0), (0.0470, 0), (0.0492, 0.0150), (0.0450, 0.0168), (0.0300, 0.0135), (0.0120, 0.0118), (0, 0.0116)], (hx, hy, 0.2998), M("appliances_grounds"), root, 40, steps=1); hl.displace(g, 0.0010, 260, 3); hl.smooth(g, 60)
    rc.loft(ctx, "tank_rim", rc.rounded([(0.160, 0.070, 0.008, 0.2952, 0, 0.076), (0.160, 0.070, 0.008, 0.3010, 0, 0.076), (0.150, 0.060, 0.006, 0.3010, 0, 0.076), (0.150, 0.060, 0.006, 0.2962, 0, 0.076)], {1: 0.0014, 2: 0.0010}, 2), bk, root, cap1=False)
    rc.slots(ctx, "tank_dark", [(0, 0.076, 0.2958, 0.149, 0.059, 0.0008)], root); rc.rods(ctx, "tank_bars", [((-0.074 + i * 0.0185, 0.047, 0.2985), (-0.074 + i * 0.0185, 0.105, 0.2985), 0.0011) for i in range(1, 8)], bk, root, n=6)
    # warming plate, drip stop under the basket
    hl.lathe("hotplate", [(0.0680, 0), (0.0680, 0.0016), (0.0665, 0.0030), (0.0640, 0.0034), (0, 0.0034)], (hx, hy, 0.0460), M("k_enamel_black"), root, 52)
    hl.lathe("drip_stop", [(0.0210, 0), (0.0200, 0.0030), (0.0110, 0.0040), (0.0090, 0.0080), (0.0045, 0.0085), (0.0040, 0.0060), (0, 0.0060)], (hx, hy, 0.2362), M(bk), root, 26, rot=(180, 0, 0))
    ctx.fx("outlet", {"fx": "coffee_outlet", "part": "outlet"}, (hx, hy, 0.2290), root); ctx.fx("cup_spot", {"part": "cup_spot"}, (hx, hy, PLATE), root); ctx.fx("steam", {"part": "steam"}, (0.060, 0.090, 0.3390), root); ctx.fx("tank", {"part": "tank", "profile": [[0.055, 0], [0.055, 0.186]]}, (0, 0.076, 0.1090), root)      # water vessel inside the housing, 1.77 litres, its surface stays under the dark opening
    # front of the head: hour, minute, clock, brew, power
    y = -0.1210; z = 0.2640; rc.loft(ctx, "panel", rc.rounded([(0.186, 0.040, 0.005, 0.1206, 0, z), (0.186, 0.040, 0.005, 0.1216, 0, z), (0.184, 0.038, 0.004, 0.1216, 0, z)], {1: 0.0005}, 2), "k_plastic_black_gloss", root, face="front"); y = -0.1216
    q = kc.quad("display", 0.050, 0.0151, M("appliances_clock"), root, (-0.004, y - 0.0003, z)); ctx.hs(q, {"part": "display", "screen": [0.050, 0.0151]})
    for part, x, w, cell, label in (("btn_hour", -0.0740, 0.019, "ic_clock", "set the hour"), ("btn_min", -0.0500, 0.019, "ic_min", "set the minute"), ("btn_brew", 0.0440, 0.020, "ic_brew", "brew")): ac.push_key(ctx, part, w, 0.0125, 0.0014, (x, y, z), root, label, "k_plastic_black", cell, "y", 0.0010, scale=0.66 if w < 0.020 else 0.74)
    P = [hl.lathe("btn_power", [(0.0085, -0.0010), (0.0085, 0.0010), (0.0078, 0.0016), (0, 0.0014)], (0, 0, 0), M("k_plastic_black"), None, 30, axis="y"), ac.prints(ctx, "p", [("ic_power", 0, -0.0018, 0, 1.0)], None)]
    b = ac.one(P, "btn_power", root); b.location = (0.0740, y, z); ctx.hs(b, {"joint": "press", "axis": "y", "depth": 0.0010, "name": "coffee machine", "feel": "button", "part": "btn_power"}); ac.lamp(ctx, "lamp", 0.0014, (0.0740, y, z + 0.0132), root, "coffee_led", "appliances_led_red")
    ac.prints(ctx, "brand", [("corvane_dark", -0.056, -0.1218, 0.3130, 0.90)], root)
    # tank window on the right side: a red ball shows the level
    P = [rc.loft(ctx, "window", rc.rounded([(0.016, 0.100, 0.005, 0, 0, 0), (0.016, 0.100, 0.005, 0.0020, 0, 0), (0.012, 0.096, 0.004, 0.0020, 0, 0)], {1: 0.0008}, 2), "appliances_clear", None, face="front")]; w = ac.one(P, "window", root); w.location = (W / 2 + 0.0042, 0.0930, 0.1900); w.rotation_euler = (0, 0, math.pi / 2)
    rc.slots(ctx, "window_dark", [(W / 2 + 0.0001, 0.0930, 0.1900, 0.0004, 0.0110, 0.0930)], root); hl.box("window_rim", (0.0042, 0.0200, 0.1040), (W / 2 + 0.0020, 0.0930, 0.1900), M(bk), root, 0.0010); rc.slots(ctx, "window_back", [(W / 2 + 0.0042, 0.0930, 0.1900, 0.0003, 0.0110, 0.0930)], root, "k_plastic_grey")
    o = hl.sphere("level", 0.0009, (W / 2 + 0.0053, 0.0930, 0.1480), M("k_silicone_red"), root, 12, (0.9, 5.0, 5.0)); ctx.hs(o, {"part": "level", "travel": 0.0840, "tank": 1.8, "fill": 0.18})
    ac.prints(ctx, "tank_scale", [("coffee_tank", 0, 0, 0, 0.96)], root, (W / 2 + 0.0003, 0.0720, 0.1905), (0, 0, 90)); ac.prints(ctx, "plate", [("plate_coffee", 0, 0, 0, 0.84)], root, (0.040, 0.1254, 0.0900), (0, 0, 180))
    # lid with a finger edge at the front
    l = hl.empty("lid", (0, 0.1200, 0.3386), root); R = [(W - 0.006, 0.2400, 0.009, 0, 0, -0.118), (W, 0.2460, 0.011, 0.0010, 0, -0.118), (W, 0.2460, 0.011, 0.0100, 0, -0.118), (W - 0.016, 0.2300, 0.006, 0.0120, 0, -0.118)]
    P = [rc.loft(ctx, "lid_top", rc.rounded(R, {1: 0.0008, 2: 0.0034}, 3), bk, None, cap0=True, segs=5), hl.box("lid_edge", (0.050, 0.009, 0.0060), (0, -0.2440, 0.0045), M(bk), None, 0.0020, 3), hl.lathe("lid_shower", [(0.034, 0), (0.033, 0.0060), (0, 0.0070)], (0, HOT[1] - 0.120, 0), M(bk), None, 26, rot=(180, 0, 0))]
    ac.one(P, "lid_mesh", l); ctx.col(l, (W, 0.246, 0.012), (0, -0.118, 0.006)); ctx.hs(l, {"joint": "hinge", "axis": "-x", "min": 0, "max": 52, "name": "coffee machine lid", "feel": "lid", "gravity": False, "part": "lid"})
    ac.feet(ctx, [(sx * 0.078, sy * 0.100) for sx in (-1, 1) for sy in (-1, 1)], 0.0095, 0.0070, root); ac.boot(ctx, (CORD[0], 0.1240, CORD[2]), (0, 1, 0), root)
    ctx.col(root, (W, 0.250, PLATE), (0, 0, PLATE / 2))          # up to the warming plate over the whole foot: a step of 3 mm beside the plate makes the solver choose wrong contacts, the pot then sinks in at one side (measured)
    ctx.col(root, (W, 0.091, 0.190), (0, 0.0795, 0.141)); ctx.col(root, (W, 0.246, 0.102), (0, 0.002, 0.287))          # solid head on purpose: with an open well here a pitcher that is let go over the open lid falls into it and tips the machine over (tried in props.real.test.mjs)
    kc.prop(ctx, root, 2.4, "plastic", "coffee machine", "compound", behavior="coffee_machine", friction=0.75)

def carafe(ctx, root, level):
    M = ctx.mat; t = 0.0021; ins = [(max(r - t, 0), z + (0.0028 if z < 0.004 else 0)) for r, z in GLASS]
    hl.lathe("glass", [(0, 0.0012)] + GLASS + [(GLASS[-1][0] - t, GLASS[-1][1])] + ins[::-1][1:] + [(0, 0.0040)], mat=M("k_glass_thin"), parent=root, n=60)
    ac.wrap(ctx, "scale", "carafe_scale", [(ac.radius(GLASS, z), z) for z in (0.030, 0.048, 0.064, 0.080, 0.095)], 118, 118 + ac.label_deg("carafe_scale", 0.066, 0.76), root, n=6)
    # collar with the spout, handle, lid
    c = hl.lathe("collar", [(0.0478, 0.1320), (0.0500, 0.1325), (0.0505, 0.1345), (0.0500, 0.1500), (0.0490, 0.1512), (0.0474, 0.1505), (0.0470, 0.1425), (0.0472, 0.1330), (0.0478, 0.1320)], mat=M("k_plastic_black"), parent=None, n=52)
    for v in c.data.vertices:
        k = max(0.0, (v.co.z - 0.136) / 0.0152); s = math.exp(-(math.atan2(v.co.x, v.co.y) / 0.30) ** 2) * k; v.co.y += 0.0100 * s; v.co.z += 0.0010 * s
    c.data.update(); hl.smooth(c, 45); path = hl.fillet_path([(0, -0.0480, 0.1400), (0, -0.0720, 0.1465), (0, -0.0980, 0.1420), (0, -0.1050, 0.1040), (0, -0.0960, 0.0480)], 0.022, 6)
    h = hl.sweep("handle", path, hl.rounded_rect(0.0230, 0.0120, 0.0050, 3), mat=M("k_plastic_black"), up=(0, 0, 1)); strap = hl.box("strap", (0.0160, 0.0050, 0.0170), (0, -0.0505, 0.1410), M("k_steel_brushed"), None, 0.0012); ac.one([c, h, strap], "collar", root)
    l = hl.empty("lid", (0, -0.0440, 0.1518), root); L = [hl.lathe("lid_mesh", [(0, 0), (0.0455, 0), (0.0488, 0.0006), (0.0490, 0.0040), (0.0475, 0.0062), (0.0300, 0.0072), (0.0150, 0.0060), (0.0140, 0.0030), (0, 0.0030)], (0, 0.0440, 0), M("k_plastic_black"), None, 48), hl.box("thumb", (0.0200, 0.0220, 0.0040), (0, -0.0090, 0.0070), M("k_plastic_black"), None, 0.0014, rot=(-14, 0, 0))]
    ac.one(L, "lid_mesh", l); ctx.hs(l, {"joint": "hinge", "axis": "x", "min": 0, "max": 78, "name": "carafe lid", "feel": "lid", "gravity": False, "part": "lid"}); ctx.fx("spout", {"part": "spout", "fx": "pour"}, (0, 0.0580, 0.1520), root)
    kc.col_vessel(ctx, root, 0.0530, 0.1500, 0.004, 0, 10, 0.0600); ctx.col(root, (0.022, 0.046, 0.012), (0, -0.0730, 0.1420)); ctx.col(root, (0.022, 0.012, 0.080), (0, -0.1000, 0.0980), (-7, 0, 0))
    prof = [[0.0455, 0.0042], [0.0618, 0.0260], [0.0638, 0.0480], [0.0628, 0.0800], [0.0588, 0.1060], [0.0508, 0.1260], [0.0450, 0.1390]]
    kc.prop(ctx, root, 0.42, "glass", "coffee pot", "compound", behavior=["coffee_carafe", "pour"], breakable=True, strength=2.0, container={"capacity": 1.6, "inner": [0.0455, 0.0450, 0.135], "base": 0.0042, "content": "coffee", "level": level, "profile": prof, "drink": False}, grip={"rot": [0, 0, 90], "dist": 0.46, "right": 0.12, "up": -0.14, "upright": True})

@lean.tight(0.00025, 0.3, over=500)
def build(ctx, seed=0, piece="machine", level=0.44):
    root = ctx.root("coffee_" + piece)
    if piece == "machine": machine(ctx, root)
    else: carafe(ctx, root, level)
    return root
