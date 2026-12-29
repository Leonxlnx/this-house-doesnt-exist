"""Reading lamp in aged brass, 1.30 m: weighted base (247 mm), telescopic stem, horizontal swing arm with a ball weight, dome shade (rolled rim, white enamel inside, a real A19 bulb) on a yoke, knurled socket ring, 14 mm ball switch. One prop.
Joints: "riser" (slide 0..0.20 m), "arm" (rotary about the stem), "head" (tilt of the shade), "switch" (0 off, 90 on). Behaviour: app/src/behaviors/lamp_study.js
Light: `group` carries the soft glow for the lightmap; the moving pool of light is a small spot that the behaviour hangs on the node "beam".
The cord is a kitchen/appliance_cord that the layout lays from EXIT (back of the base, own frame) to the wall."""
import math
import hl
from study_common import join_at, rod, slotted, thin
import lean
META = {"id": "lamp_reading", "size": [0.30, 0.55, 1.32], "room": "f1_study"}
EXIT = (0.0, 0.1370, 0.0095)

def knurl(name, r, h, at, mat, teeth=52, axis="z"):
    """Ring with a real straight knurl: a toothed outline pushed up h."""
    pts = [((r + (0.00032 if i % 2 else -0.00032)) * math.cos(math.pi * i / teeth), (r + (0.00032 if i % 2 else -0.00032)) * math.sin(math.pi * i / teeth)) for i in range(2 * teeth)]
    return hl.extrude(name, pts, h, at, mat, None, 0.0004, 1, plane="xy" if axis == "z" else "xz")

@lean.tight(0.0002, 0.4, over=1500)
def build(ctx, seed=0, group="f1_study_accent", watts=9, grommet=True):
    root = ctx.root("lamp_reading"); br, dl, bk, wh, st = ctx.mat("study_brass_lamp"), ctx.mat("study_brass_dull"), ctx.mat("study_black_metal"), ctx.mat("study_enamel"), ctx.mat("study_steel"); P = []; zs = 0.760
    P.append(hl.lathe("base", [(0, 0.003), (0.1145, 0.003), (0.1215, 0.0055), (0.1235, 0.0105), (0.1220, 0.0158), (0.1160, 0.0188), (0.1090, 0.0200), (0.0400, 0.0262), (0.0250, 0.0300)], mat=br, n=80)); P.append(hl.cyl("felt", 0.1135, 0.0032, (0, 0, 0), ctx.mat("study_felt_black"), None, 0.0005, 48))
    P.append(hl.lathe("foot_ring", [(0.0250, 0.0296), (0.0262, 0.0306), (0.0258, 0.0326), (0.0200, 0.0350), (0.0172, 0.0400), (0.0165, 0.0470), (0.0172, 0.0486), (0.0168, 0.0506), (0.0135, 0.0520), (0, 0.0520)], mat=dl, n=48))
    P.append(hl.lathe("tube", [(0.0095, 0.050), (0.0095, zs), (0.0070, zs)], mat=br, n=24)); P.append(hl.lathe("collar", [(0.0095, zs - 0.030), (0.0122, zs - 0.0292), (0.0128, zs - 0.027), (0.0128, zs - 0.0235), (0.0118, zs - 0.0225)], mat=dl, n=32)); P.append(knurl("collar_ring", 0.0129, 0.0165, (0, 0, zs - 0.0225), dl, 38)); P.append(hl.lathe("collar_top", [(0.0118, zs - 0.0062), (0.0126, zs - 0.0052), (0.0126, zs - 0.0014), (0.0116, zs), (0.0068, zs + 0.0015)], mat=dl, n=32))
    rod(P, (0.012, 0, zs - 0.015), (0.022, 0, zs - 0.015), 0.0030, st, 10); P.append(hl.lathe("wing", [(0, 0), (0.0070, 0), (0.0078, 0.0010), (0.0078, 0.0075), (0.0070, 0.0085), (0, 0.0088)], (0.0215, 0, zs - 0.015), dl, None, 16, axis="x"))
    if grommet: P.append(hl.lathe("grommet", [(0.0060, 0), (0.0062, 0.0018), (0.0050, 0.0030), (0.0046, 0.0120), (0.0034, 0.0140)], (0, 0.1222, 0.0095), ctx.mat("study_cord"), None, 14, axis="y"))
    join_at(P, "lamp_body", root)
    # riser: inner tube with the swivel on top
    q = []; zt = 1.205; q.append(hl.lathe("inner", [(0.0066, zs - 0.330), (0.0066, zt - 0.016)], mat=br, n=20)); q.append(hl.lathe("swivel", [(0.0066, zt - 0.020), (0.0112, zt - 0.018), (0.0120, zt - 0.014), (0.0120, zt - 0.0085), (0.0100, zt - 0.0070), (0, zt - 0.0070)], mat=dl, n=28))
    rz = join_at(q, "lamp_riser", root, (0, 0, 0)); ctx.hs(rz, {"joint": "slide", "axis": "z", "min": 0, "max": 0.20, "name": "lamp height", "part": "riser", "feel": "generic", "friction": 9, "mass": 0.8}); ctx.col(rz, (0.026, 0.026, zt - zs - 0.02), (0, 0, (zt + zs) / 2))
    # swing arm towards -Y, with a ball as counterweight; its end is a turned block with a yoke
    a = [hl.cyl("hub", 0.0112, 0.0225, (0, 0, -0.0065), dl, None, 0.0016, 26), hl.lathe("cap", [(0.0112, 0.0150), (0.0090, 0.0185), (0.0050, 0.0205), (0, 0.0210)], mat=dl, n=26)]; rod(a, (0, 0.105, 0.0045), (0, -0.262, 0.0045), 0.0050, br, 18)
    a.append(hl.sphere("weight", 0.0175, (0, 0.118, 0.0045), br, None, 26)); a.append(hl.lathe("stop", [(0.0050, 0), (0.0078, 0.0006), (0.0078, 0.0080), (0.0050, 0.0086)], (0, 0.0935, 0.0045), dl, None, 20, axis="y"))
    a.append(hl.lathe("end", [(0, 0), (0.0080, 0.0004), (0.0086, 0.0020), (0.0086, 0.0150), (0.0072, 0.0165), (0.0050, 0.0170)], (0, -0.2750, 0.0045), dl, None, 24, axis="y"))
    yoke = [(0.0100, -0.0062), (0.0100, 0.0062)] + [(-0.0066 * math.sin(math.radians(t)), 0.0066 * math.cos(math.radians(t))) for t in range(0, 181, 15)]
    for s in (-1, 1): a.append(hl.extrude("fork", yoke, 0.0024, (0.0060 if s > 0 else -0.0084, -0.2830, 0.0045), dl, None, 0.0005, 1, plane="yz"))
    ar = join_at(a, "lamp_arm", rz, (0, 0, zt)); ctx.hs(ar, {"joint": "rotary", "axis": "z", "min": -110, "max": 110, "name": "lamp arm", "part": "arm", "feel": "knob", "friction": 1.6, "mass": 0.7}); ctx.col(ar, (0.016, 0.375, 0.018), (0, -0.080, 0.0045)); ctx.col(ar, (0.036, 0.036, 0.036), (0, 0.118, 0.0045))
    # head: eye in the yoke, short neck that flares into the side of the socket cap, knurled ring, dome with a rolled rim, white inside
    h = [hl.cyl("knuckle", 0.0066, 0.0116, (0, 0, 0), dl, None, 0.0008, 24, axis="x", origin="center"), slotted("bolt", [((0.0084, 0, 0), (1, 0, 0), 24)], 0.0046, 0.0019, st, n=12), hl.lathe("nut", [(0.0050, 0), (0.0050, 0.0022), (0.0040, 0.0030), (0.0024, 0.0034), (0, 0.0035)], (-0.0084, 0, 0), st, None, 6, axis="x", rot=(0, 0, 180))]; oy = -0.0300
    rod(h, (0, -0.0040, 0), (0, oy + 0.0150, 0), 0.0050, dl, 16); h.append(hl.lathe("saddle", [(0.0112, 0), (0.0112, 0.0014), (0.0088, 0.0026), (0.0062, 0.0050), (0.0050, 0.0074)], (0, oy + 0.0142, 0), dl, None, 28, axis="y"))
    h.append(hl.lathe("socket", [(0, 0.0230), (0.0135, 0.0225), (0.0172, 0.0190), (0.0180, 0.0140), (0.0180, -0.0275), (0.0172, -0.0285)], (0, oy, 0), br, None, 40)); h.append(knurl("socket_ring", 0.0203, 0.0066, (0, oy, -0.0350), dl, 58)); h.append(hl.lathe("lip", [(0.0172, -0.0283), (0.0196, -0.0283)], (0, oy, 0), dl, None, 40))
    R = [(0.0180, -0.0350), (0.0300, -0.0385), (0.0480, -0.0480), (0.0640, -0.0640), (0.0755, -0.0850), (0.0815, -0.1080), (0.0832, -0.1260)]; h.append(hl.lathe("dome", R, (0, oy, 0), br, None, 72)); h.append(hl.lathe("dome_in", [(r - 0.0010, z - 0.0003) for r, z in R][::-1], (0, oy, 0), wh, None, 72)); h.append(hl.tube("rim", [(0.0830 * math.cos(math.tau * i / 72), oy + 0.0830 * math.sin(math.tau * i / 72), -0.1262) for i in range(72)], 0.0016, mat=br, n=10, closed=True))
    for i in range(10): t = math.tau * i / 10 + 0.31; h.append(hl.box("vent", (0.0022, 0.0008, 0.0120), (0.01795 * math.cos(t), oy + 0.01795 * math.sin(t), -0.0130), bk, None, 0, 1, rot=(0, 0, math.degrees(t) + 90)))
    h.append(hl.lathe("screw_shell", [(0.0128, -0.0340)] + [(0.0132 - 0.0006 * (i % 2), -0.0350 - 0.0018 * i) for i in range(8)] + [(0.0120, -0.0496)], (0, oy, 0), st, None, 28))
    hd = join_at(h, "lamp_head", ar, (0, -0.2830, 0.0045)); ctx.hs(hd, {"joint": "rotary", "axis": "x", "min": -35, "max": 55, "name": "lamp shade", "part": "head", "feel": "knob", "friction": 1.4, "mass": 0.4}); ctx.col(hd, (0.150, 0.150, 0.090), (0, oy, -0.083)); ctx.col(hd, (0.040, 0.040, 0.060), (0, oy, -0.008))
    b = hl.lathe("bulb", hl.catmull([(0.0136, -0.0480), (0.0150, -0.0550), (0.0208, -0.0660), (0.0278, -0.0790), (0.0300, -0.0905), (0.0272, -0.1030), (0.0185, -0.1125), (0.0080, -0.1166)], 2) + [(0, -0.1175)], (0, oy, 0), ctx.mat("study_bulb"), hd, 30); b["group"] = group; b.visible_shadow = False
    ctx.fx("beam", {"part": "beam", "watts": watts}, (0, oy, -0.085), hd); ctx.fx("glow", {"light": {"group": group, "type": "point", "size": [0.16, 0.16], "watts": round(watts * 0.5, 2), "kelvin": 2700}}, (0, oy, -0.160), hd)
    # switch: ball on a stem; the engraved line round the ball lies flat when the lamp is off and stands upright when it is on
    k = [hl.lathe("bush", [(0.0042, 0.0016), (0.0042, -0.0012), (0.0032, -0.0020), (0.0021, -0.0020)], (0, 0, 0), dl, None, 18, axis="y")]; rod(k, (0, 0, 0), (0, -0.0120, 0), 0.0021, br, 10); k.append(hl.sphere("ball", 0.0070, (0, -0.0168, 0), br, None, 22)); k.append(hl.tube("line", [(0.00705 * math.cos(math.tau * i / 28), -0.0168 + 0.00705 * math.sin(math.tau * i / 28), 0) for i in range(28)], 0.00030, mat=bk, n=5, closed=True))
    k = join_at(k, "lamp_switch", hd, (0, oy - 0.0175, 0.0040)); ctx.hs(k, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(k, (0.018, 0.026, 0.018), (0, -0.0125, 0))
    ctx.hs(root, {"prop": True, "mass": 6.0, "mat": "metal", "collider": "compound", "behavior": "lamp_study", "group": group, "name": "reading lamp"}); ctx.col(root, (0.222, 0.222, 0.022), (0, 0, 0.0125)); ctx.col(root, (0.022, 0.022, zs - 0.03), (0, 0, zs / 2 + 0.012)); return thin(root, 0.55, lamp_switch=1, bulb=0.7)
