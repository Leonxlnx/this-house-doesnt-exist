"""Two-slice toaster (Tilbrook), brushed steel with black end caps. Origin middle of the footprint, long side to -Y, keys and lever on the +X end.
0.279 x 0.161 x 0.183, slots 0.150 x 0.034, 32 mm left and right of the middle, open down to z 0.035. The carriage carries the bread: z 0.110 up, 0.048 down.
Parts for behaviors/toaster.js: lever (slide, down 0.062), slot_1, slot_2, element_1, element_2, knob_brown, btn_cancel, btn_bagel, btn_defrost, lamp, crumb_tray.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "toaster", "size": [0.302, 0.170, 0.186], "room": "f1_kitchen"}
SX, SL, SW, SY, FLOOR = -0.018, 0.150, 0.034, 0.032, 0.035      # slots: middle, length, width, distance from the middle plane, bottom
XE = 0.1395                                                       # outside of the end caps
UP, DOWN = 0.110, 0.062                                           # upper side of the carriage at rest, travel
CORD = (-0.092, 0.092, 0.031)                                     # behind the sleeve, at the back

def outline(o=0.0):
    """Cross section (y, z), o metres larger than the steel shell."""
    return rc.fil([(-0.079 - o, 0.014 - o), (0.079 + o, 0.014 - o), (0.079 + o, 0.182 + o), (-0.079 - o, 0.182 + o)], [0.006 + o, 0.006 + o, 0.034 + o, 0.034 + o] if o > -0.005 else [0.003, 0.003, 0.027, 0.027], 8)

@lean.on
def build(ctx, seed=0):
    M = ctx.mat; root = ctx.root("toaster"); bk = "k_plastic_black"; sec = lambda x, o=0.0: [(x, y, z) for y, z in outline(o)]
    shell = ac.skin(ctx, "shell", [sec(-0.1135), sec(0.1135)], "appliances_steel", root)
    for s in (-1, 1): hl.boolean(shell, hl.box("slot_cut", (SL, SW, 0.170), (SX, s * SY, FLOOR + 0.085), M("k_zinc"), None, 0.0030, 2), uv_grain="x")
    rc.tidy("slot_cut")
    for s in (-1, 1): ac.skin(ctx, "end_cap", [sec(s * 0.1120, 0.0013), sec(s * 0.1330, 0.0013), sec(s * 0.1368, 0.0002), sec(s * 0.1388, -0.0022), sec(s * XE, -0.0056)], bk, root, angle=40)
    for s in (-1, 1): hl.tube("slot_rim", [(SX + x, s * SY + y, 0.1819) for x, y in hl.rounded_rect(SL + 0.0010, SW + 0.0010, 0.0036, 3)], 0.0011, mat=M("k_steel"), parent=root, n=6, closed=True)
    # heating: mica sheets left and right of every slot with flat wire on them, bread guides in front of them
    for i, s in enumerate((-1, 1)):
        e = []; g = []
        for k in (-1, 1):
            y = s * SY + k * (SW / 2 - 0.0008); hl.box("mica", (0.142, 0.0006, 0.112), (SX, y, 0.100), M("range_mica"), root, 0)
            e += [((SX - 0.068, y - k * 0.0007, z), (SX + 0.068, y - k * 0.0007, z), 0.0006) for z in (0.050 + 0.0125 * j for j in range(9))]
            e += [((SX + q * 0.068, y - k * 0.0007, z), (SX + q * 0.068, y - k * 0.0007, z + 0.0125), 0.0006) for j, z in enumerate(0.050 + 0.0125 * j for j in range(8)) for q in ((1,) if j % 2 else (-1,))]      # the wire turns round at the ends, left and right in turn
            a, b = s * SY + k * (SW / 2 - 0.0002), s * SY + k * (SW / 2 - 0.0056)
            for x in (SX - 0.060 + 0.024 * j for j in range(6)): g += [((x, a, 0.1780), (x, b, 0.1640), 0.0008), ((x, b, 0.1640), (x, b, 0.0440), 0.0008), ((x, b, 0.0440), (x, a, 0.0370), 0.0008)]
        o = rc.rods(ctx, f"element_{i + 1}", e, "appliances_coil", root, n=4, caps=False); ctx.hs(o, {"part": f"element_{i + 1}"}); rc.rods(ctx, "guides", g, "range_wire", root, n=5, caps=False)
        ctx.fx(f"slot_{i + 1}", {"part": f"slot_{i + 1}"}, (SX, s * SY, FLOOR), root)
    # +X end: lever left, keys and dial right (seen by somebody who stands there)
    turn = (0, 0, 90); rc.slots(ctx, "lever_slit", [(XE + 0.0001, -0.036, 0.111, 0.0004, 0.0052, 0.080)], root)
    l = hl.empty("lever", (XE, -0.036, 0.142), root); P = [hl.box("knob", (0.0170, 0.0320, 0.0125), (0.0125, 0, 0), M(bk), None, 0.0042, 4), hl.box("stem", (0.0130, 0.0032, 0.0100), (0.0005, 0, 0), M("k_zinc"), None, 0.0004)]
    for s in (-1, 1): y = 0.036 + s * SY; P += [hl.box("carriage", (0.142, 0.0110, 0.0026), (SX - XE, y, UP - 0.142 - 0.0013), M("k_zinc"), None, 0.0005, 1)] + [hl.box("tooth", (0.0016, 0.0150, 0.0060), (SX - XE + x, y, UP - 0.142 - 0.0034), M("k_zinc"), None, 0) for x in (-0.050, -0.017, 0.017, 0.050)]
    ac.one(P, "lever_mesh", l); ctx.col(l, (0.0200, 0.0320, 0.0125), (0.0110, 0, 0))
    for s in (-1, 1): ctx.col(l, (0.142, 0.0130, 0.0040), (SX - XE, 0.036 + s * SY, UP - 0.142 - 0.0020))
    ctx.hs(l, {"joint": "slide", "axis": "-z", "min": 0, "max": DOWN, "name": "toaster lever", "feel": "generic", "part": "lever", "latch": False, "mass": 0.12, "friction": 1.5, "spring": 14})
    k = hl.empty("knob_brown", (XE, 0.020, 0.062), root, rot=turn); ac.put(ac.dial(ctx, 0.0160, 0.0150, bk, "k_print_white", "brown_mesh"), k)
    ctx.hs(k, {"joint": "rotary", "axis": "y", "min": -135, "max": 135, "start": -22.5, "detents": [-135 + 22.5 * j for j in range(13)], "name": "browning", "feel": "knob_click", "part": "knob_brown"})
    ac.prints(ctx, "dial_ring", [("toaster_dial", 0, 0, 0, 1.0)], root, (XE + 0.0002, 0.020, 0.062), turn)
    for part, z, cell, label in (("btn_cancel", 0.1480, "t_cancel", "stop"), ("btn_bagel", 0.1300, "t_bagel", "bagel"), ("btn_defrost", 0.1120, "t_defrost", "defrost")):
        b = ac.push_key(ctx, part, 0.0240, 0.0110, 0.0022, (XE, 0.020, z), root, label, "fridge_key", cell, "y", 0.0016, scale=0.86); b.rotation_euler = (0, 0, math.pi / 2)
    ac.lamp(ctx, "lamp", 0.0016, (XE, -0.036, 0.1620), root, "toaster_led", "appliances_led_red").rotation_euler = (0, 0, math.pi / 2)
    ac.prints(ctx, "brand", [("tilbrook", -0.066, -0.0793, 0.0440, 0.86)], root)
    # underside, feet, crumb tray that comes out at the other end
    rc.loft(ctx, "base", [(0.262, 0.140, 0.020, 0.0098), (0.262, 0.140, 0.020, 0.0150)], bk, root, cap0=True, segs=5); ac.feet(ctx, [(sx * 0.108, sy * 0.054) for sx in (-1, 1) for sy in (-1, 1)], 0.0090, 0.0105, root); ac.prints(ctx, "plate", [("plate_toaster", 0, 0, 0, 0.90, 180)], root, (0.018, 0.0, 0.0096), (90, 0, 0))
    t = hl.empty("crumb_tray", (-XE, 0, 0.0245), root); P = [hl.box("tray", (0.205, 0.122, 0.0012), (0.1040, 0, 0), M("k_zinc"), None, 0.0003, 1, grain="x")] + [hl.box("tray_side", (0.205, 0.0012, 0.0060), (0.1040, s * 0.0610, 0.0030), M("k_zinc"), None, 0.0003, 1) for s in (-1, 1)]
    P += [hl.box("tray_front", (0.0050, 0.1280, 0.0150), (-0.0024, 0, 0.0010), M(bk), None, 0.0016), hl.box("tray_grip", (0.0070, 0.0460, 0.0040), (-0.0066, 0, -0.0010), M(bk), None, 0.0016), ac.prints(ctx, "tray_crumbs", [("st_crumbs", 0, 0, 0, 0.98, 23)], None, (0.0580, 0.0040, 0.0009), (-90, 0, 0))]
    ac.one(P, "tray_mesh", t); ctx.hs(t, {"joint": "slide", "axis": "-x", "min": 0, "max": 0.160, "name": "crumb tray", "feel": "generic", "part": "crumb_tray", "mass": 0.10, "friction": 1.2})
    ac.boot(ctx, (CORD[0], 0.0780, CORD[2]), (0, 1, 0), root, length=0.016)
    # colliders that leave the slots open
    ctx.col(root, (0.270, 0.140, 0.035), (0, 0, 0.0175)); ctx.col(root, (SL, 0.030, 0.147), (SX, 0, 0.1085))
    for s in (-1, 1): ctx.col(root, (SL, 0.030, 0.140), (SX, s * 0.064, 0.105))
    ctx.col(root, (0.0465, 0.158, 0.140), (-0.11625, 0, 0.105)); ctx.col(root, (0.0825, 0.158, 0.140), (0.09825, 0, 0.105))
    return kc.prop(ctx, root, 1.9, "metal_thin", "toaster", "compound", behavior="toaster", friction=0.75)
