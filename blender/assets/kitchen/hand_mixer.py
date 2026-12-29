"""Cordless hand mixer (Ansley): stands on its heel as people put it down, nose up, beaters to -Y, handle to +Y. Origin on the floor under the middle of the body. 0.086 x 0.302 x 0.197.
Parts for behaviors/hand_mixer.js: knob_speed (slide on the handle, 0 to 0.044 = 0 to 5), btn_eject, beater_1, beater_2 (rotary, driven). hs "beater_tip": lowest point of the beaters in use, in the frame of the mixer.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "hand_mixer", "size": [0.086, 0.302, 0.197], "room": "f1_kitchen"}
ZB, XB = 0.1420, 0.0195                                   # axis of the beaters: height, half their distance
YB = -0.0370                                              # where they come out of the body
TIP = -0.1660                                             # end of a beater from there

def beater(ctx, name, root, x, spin):
    """Stem with two crossed loops of flat steel, along -Y."""
    M = ctx.mat("k_steel"); n = hl.empty(name, (x, YB, ZB), root); loop = hl.catmull([(0.0032, -0.0900), (0.0130, -0.1010), (0.0200, -0.1200), (0.0205, -0.1400), (0.0130, -0.1580), (0, -0.1640), (-0.0130, -0.1580), (-0.0205, -0.1400), (-0.0200, -0.1200), (-0.0130, -0.1010), (-0.0032, -0.0900)], 3); f = hl.rounded_rect(0.0013, 0.0052, 0.0005, 1)
    P = [rc.rods(ctx, name, [((0, 0.0120, 0), (0, TIP, 0), 0.0030)], "k_steel", n=12), hl.sweep(name, [(q[0], q[1], 0) for q in loop], f, mat=M, up=(0, 0, 1)), hl.sweep(name, [(0, q[1], q[0]) for q in loop], f, mat=M, up=(1, 0, 0)), hl.lathe(name, [(0.0044, 0.0820), (0.0052, 0.0835), (0.0052, 0.0900), (0.0044, 0.0915)], mat=M, n=14, axis="y")]
    ac.one(P, name + "_mesh", n); ctx.hs(n, {"joint": "rotary", "axis": "y" if x < 0 else "-y", "min": 0, "max": 360, "endless": True, "driven": True, "start": spin, "name": "beater", "part": name}); return n

@lean.on
def build(ctx, seed=0):
    M = ctx.mat; root = ctx.root("hand_mixer"); en = "appliances_enamel"; gr = "k_plastic_white"
    C = hl.catmull([(0.066, 0.058, 0.0000, 0.0), (0.076, 0.068, 0.0040, 0.0), (0.083, 0.075, 0.0350, 0.0), (0.086, 0.080, 0.0900, 0.0), (0.085, 0.079, 0.1400, 0.0), (0.076, 0.070, 0.1740, 0.0), (0.056, 0.052, 0.1910, 0.0), (0.030, 0.028, 0.1965, 0.0)], 3); C = [(w, d, max(z, 0), y) for w, d, z, y in C]
    ac.skin(ctx, "body", [ac.egg(w, d, z, 0, y, 40, 2.6) for w, d, z, y in C], en, root)
    # the two loops stand a quarter turn apart, otherwise the beaters would hit each other
    beater(ctx, "beater_1", root, -XB, 45); beater(ctx, "beater_2", root, XB, 0)
    for s in (-1, 1): hl.lathe("socket", [(0.0120, 0.0300), (0.0120, 0.0410), (0.0105, 0.0430), (0.0060, 0.0430), (0.0055, 0.0380)], (s * XB, 0, ZB), M("k_plastic_grey"), root, 24, axis="y")
    path = hl.fillet_path([(0, 0.0280, 0.1770), (0, 0.0850, 0.1750), (0, 0.0850, 0.0520), (0, 0.0280, 0.0340)], 0.014, 6); hl.sweep("handle", path, hl.rounded_rect(0.0240, 0.0340, 0.0090, 4), mat=M(gr), parent=root, up=(1, 0, 0)); ctx.fx("handle", {"part": "handle"}, (0, 0.0850, 0.1050), root)
    y = 0.0970; rc.slots(ctx, "slit", [(0.0070, y + 0.0001, 0.1158, 0.0036, 0.0004, 0.0560)], root); ac.prints(ctx, "speeds", [("hand_speed", 0, 0, 0, 1.0)], root, (-0.0045, y + 0.0002, 0.1150), (0, 0, 180))
    k = hl.box("knob_speed", (0.0090, 0.0080, 0.0130), (0.0070, y + 0.0030, 0.1378), M("k_plastic_grey"), root, 0.0022, 3); ctx.hs(k, {"joint": "slide", "axis": "-z", "min": 0, "max": 0.0440, "detents": [round(0.0088 * i, 4) for i in range(6)], "name": "speed", "feel": "knob_click", "part": "knob_speed", "latch": False})
    b = ac.push_key(ctx, "btn_eject", 0.0230, 0.0110, 0.0024, (0, y, 0.1560), root, "eject the beaters", "k_plastic_white", "hand_eject", "y", 0.0018, scale=0.92); b.rotation_euler = (0, 0, math.pi)
    for s in (-1, 1): ac.prints(ctx, "brand", [("ansley", 0, 0, 0, 0.88, 90 * s)], root, (s * 0.0434, 0, 0.0880), (0, 0, 90 * s))
    rc.slots(ctx, "port", [(0, -0.0372, 0.0280, 0.0090, 0.0010, 0.0034)], root); rc.slots(ctx, "vents", [(s * (0.0415), (i - 2) * 0.0060, 0.0300, 0.0010, 0.0022, 0.0160) for s in (-1, 1) for i in range(5)], root)
    ctx.col(root, (0.0840, 0.0760, 0.1900), (0, 0, 0.0950)); ctx.col(root, (0.0820, 0.1250, 0.0420), (0, -0.0370 - 0.1030, ZB)); ctx.col(root, (0.0340, 0.0240, 0.1450), (0, 0.0850, 0.1080)); ctx.col(root, (0.0340, 0.0400, 0.0240), (0, 0.0560, 0.1750)); ctx.col(root, (0.0340, 0.0400, 0.0240), (0, 0.0560, 0.0430))
    return kc.prop(ctx, root, 0.98, "plastic", "hand mixer", "compound", behavior="hand_mixer", friction=0.7, com=[0, 0.004, 0.090], beater_tip=[0, YB + TIP, ZB], grip={"rot": [90, 0, 180], "dist": 0.52, "right": 0.10, "up": -0.12, "upright": False})
