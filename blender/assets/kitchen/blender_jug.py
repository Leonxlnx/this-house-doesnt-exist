"""Stand blender (Vorrell): black base with one dial, clear jug, rubber lid. piece "base" | "jug" | "lid": three loose things, the jug stands on the base at SEAT, the lid in the jug at LID.
Base: origin middle of the footprint, dial to -Y, 0.165 x 0.180 x 0.134. Jug: origin middle of its foot, handle +X, lip -X, scale -Y, 0.205 high. Lid: origin middle of the plug's underside, 0.034 high.
The marks on the jug are true: inner radius 57 to 67 mm gives 250 ml for every 20.6 mm.
Parts for behaviors/blender_jug.js (on the base): knob_speed (P -60, 0 -20, 1 20 .. 5 180), lamp. On the jug: blades (rotary, driven). hs: jug "blender_jar", lid "lid_for".
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "blender_jug", "size": [0.165, 0.214, 0.141], "room": "f1_kitchen"}
SEAT = 0.1305                                             # foot of the jug above the counter
LID = 0.1965                                              # origin of the lid above the foot of the jug: the flange (underside 0.0097 to 0.0099 where it meets the glass) lies on the rim at 0.2060. Same number in blender_jug.js
CORD = (0.040, 0.1080, 0.030)
OUT = [(0.0560, 0.0200), (0.0590, 0.0300), (0.0600, 0.0340), (0.0628, 0.0700), (0.0663, 0.1100), (0.0693, 0.1500), (0.0718, 0.1900), (0.0728, 0.2050)]      # outside of the jug
T = 0.0028; FLOOR = 0.0250

def base(ctx, root):
    M = ctx.mat; bk = "k_plastic_black"
    R = [(0.153, 0.168, 0.024, 0.0050), (0.165, 0.180, 0.030, 0.0100), (0.165, 0.180, 0.030, 0.0980), (0.140, 0.140, 0.062, 0.1270), (0.132, 0.132, 0.062, 0.1290)]; rc.loft(ctx, "case", rc.rounded(R, {1: 0.004, 2: 0.011, 3: 0.0035}, 4), "k_plastic_black_gloss", root, cap0=True, segs=9)
    hl.lathe("collar", [(0.0665, 0.1285), (0.0665, 0.1325), (0.0650, 0.1340), (0.0630, 0.1340), (0.0618, 0.1325), (0.0618, 0.1285)], mat=M(bk), parent=root, n=56); hl.lathe("gear", [(0.0110, 0.1280), (0.0110, 0.1390), (0.0095, 0.1410), (0.0040, 0.1410), (0, 0.1405)], mat=M("k_rubber_black"), parent=root, n=12)
    ac.prints(ctx, "ring", [("blender_dial", 0, 0, 0, 1.0)], root, (0, -0.0902, 0.0580)); k = hl.empty("knob_speed", (0, -0.0900, 0.0580), root); ac.put(ac.dial(ctx, 0.0160, 0.0120, "k_plastic_grey", "k_print_dark", "speed_mesh", 0.0070), k)
    ctx.hs(k, {"joint": "rotary", "axis": "y", "min": -60, "max": 180, "start": -20, "detents": [-60, -20, 20, 60, 100, 140, 180], "name": "blender", "feel": "knob_click", "part": "knob_speed"})
    ac.lamp(ctx, "lamp", 0.0018, (0.0560, -0.0899, 0.0580), root, "blender_led", "appliances_led_blue"); ac.prints(ctx, "brand", [("vorrell", 0, 0, 0, 0.90)], root, (0, -0.0903, 0.0205))
    ac.feet(ctx, [(sx * 0.060, sy * 0.067) for sx in (-1, 1) for sy in (-1, 1)], 0.0100, 0.0058, root); ac.prints(ctx, "plate", [("plate_blender", 0, 0, 0, 1.0, 180)], root, (0, 0.004, 0.0048), (90, 0, 0)); ac.boot(ctx, (CORD[0], 0.0880, CORD[2]), (0, 1, 0), root, length=0.0200)
    ctx.col(root, (0.1650, 0.1800, 0.1000), (0, 0, 0.0500)); ctx.col(root, (0.1400, 0.1400, 0.0300), (0, 0, 0.1150))
    kc.prop(ctx, root, 2.7, "plastic", "blender", "compound", behavior="blender_jug", friction=0.8)

def jug(ctx, root, level):
    M = ctx.mat; bk = "k_plastic_black"; ins = [(0.0500, FLOOR), (0.0560, 0.0290)] + [(r - T, z) for r, z in OUT if z > 0.0320]
    o = hl.lathe("jar", [(0, 0.0200), (0.0540, 0.0200)] + OUT + [(0.0724, 0.2060), (0.0704, 0.2060)] + ins[::-1] + [(0, FLOOR)], mat=M("appliances_clear"), parent=root, n=64)
    hl.lathe("foot", [(0, 0.0160), (0.0200, 0.0160), (0.0200, 0.0010), (0.0210, 0), (0.0585, 0), (0.0600, 0.0015), (0.0608, 0.0290), (0.0600, 0.0325), (0.0570, 0.0335)], mat=M(bk), parent=root, n=56)
    ac.lip(o, 0.1600, 0.2050, 0.0120, 0.34); a = ac.label_deg("jug_scale", 0.0640, 1.20) / 2; ac.wrap(ctx, "scale", "jug_scale", [(ac.radius(OUT, z), z) for z in (0.0214, 0.0340, 0.0700, 0.1100, 0.1500, 0.1605)], -a, a, root, n=14)
    path = hl.fillet_path([(0.0708, 0, 0.1850), (0.1170, 0, 0.1800), (0.1110, 0, 0.0700), (0.0600, 0, 0.0550)], 0.022, 6); hl.sweep("handle", path, hl.rounded_rect(0.0150, 0.0260, 0.0060, 3), mat=M(bk), parent=root, up=(0, 1, 0)); ctx.fx("handle", {"part": "handle"}, (0.1140, 0, 0.1250), root); ctx.fx("spout", {"part": "spout", "fx": "pour"}, (-0.0820, 0, 0.2050), root)
    b = hl.empty("blades", (0, 0, FLOOR), root); P = [hl.lathe("hub", [(0.0120, 0), (0.0120, 0.0030), (0.0070, 0.0045), (0.0065, 0.0130), (0.0050, 0.0150), (0, 0.0155)], mat=M("k_steel"), n=20)]
    for i, (tilt, L) in enumerate(((-24, 0.0290), (18, 0.0270), (-20, 0.0280), (22, 0.0290))):             # two wings point up, two down
        q = hl.extrude("wing", [(0, -0.0045), (L * 0.75, -0.0050), (L, 0.0010), (L * 0.60, 0.0045), (0, 0.0045)], 0.0012, (0, 0, 0), M("k_steel"), None, 0.0003, 1); q.data.transform(hl.Matrix.Translation((0, 0, 0.0100)) @ hl.Matrix.Rotation(math.radians(90 * i), 4, "Z") @ hl.Matrix.Rotation(math.radians(tilt), 4, "Y")); P.append(q)
    ac.one(P, "blade_mesh", b); ctx.hs(b, {"joint": "rotary", "axis": "z", "min": 0, "max": 360, "endless": True, "driven": True, "start": 33, "name": "blades", "part": "blades"})
    kc.col_vessel(ctx, root, 0.0595, 0.2060, 0.004, 0, 10, 0.0725); ctx.col(root, (0.0960, 0.0960, FLOOR), (0, 0, FLOOR / 2)); ctx.col(root, (0.0500, 0.0260, 0.0150), (0.0930, 0, 0.1810), (0, 5, 0)); ctx.col(root, (0.0150, 0.0260, 0.0900), (0.1135, 0, 0.1230), (0, 3, 0)); ctx.col(root, (0.0480, 0.0260, 0.0150), (0.0840, 0, 0.0630), (0, -16, 0))
    kc.prop(ctx, root, 0.72, "glass", "blender jar", "compound", behavior=["blender_jug", "pour"], blender_jar=True, breakable=True, strength=3.2, container={"capacity": 1.75, "inner": [0.0560, 0.0700, 0.1800], "base": FLOOR, "content": "soapy" if level else None, "level": level, "profile": [[round(r, 5), z] for r, z in ins], "drink": False}, grip={"rot": [0, 0, 0], "dist": 0.50, "right": 0.12, "up": -0.17, "upright": True})

def lid(ctx, root):
    M = ctx.mat; hl.lathe("lid", [(0, 0), (0.0640, 0), (0.0680, 0.0012), (0.0690, 0.0040), (0.0685, 0.0095), (0.0735, 0.0100), (0.0748, 0.0120), (0.0740, 0.0160), (0.0715, 0.0172), (0.0300, 0.0180), (0.0270, 0.0195), (0.0225, 0.0195), (0.0222, 0.0160), (0, 0.0160)], mat=M("k_rubber_black"), parent=root, n=56)
    hl.lathe("lid_cap", [(0, 0.0165), (0.0195, 0.0165), (0.0205, 0.0175), (0.0212, 0.0325), (0.0205, 0.0340), (0.0190, 0.0335), (0.0186, 0.0190), (0, 0.0185)], mat=M("appliances_clear"), parent=root, n=32); hl.box("lid_tab", (0.0180, 0.0260, 0.0060), (0.0780, 0, 0.0130), M("k_rubber_black"), root, 0.0024, 3)
    # plug and flange apart: a hull over both bulges between them and would stand on the rim 6 mm too high
    ctx.col(root, (0.0880, 0.0880, 0.0090), (0, 0, 0.0045))          # much smaller than the plug one sees: a close fit catches the rim when the lid is lifted at an angle and tips the full jug over (measured)
    for k in range(4): ctx.col(root, (0.1460, 0.0600, 0.0075), (0, 0, 0.01345), (0, 0, 45 * k))
    ctx.col(root, (0.0400, 0.0400, 0.0170), (0, 0, 0.0255)); kc.prop(ctx, root, 0.12, "rubber", "blender lid", "compound", lid_for="blender_jug")

@lean.on
def build(ctx, seed=0, piece="base", level=0.0):
    root = ctx.root("blender_" + piece)
    if piece == "base": base(ctx, root)
    elif piece == "jug": jug(ctx, root, level)
    else: lid(ctx, root)
    return root
