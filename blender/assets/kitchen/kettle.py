"""Cordless electric kettle, 1.7 litres, brushed steel (Corvane) and its base. piece "kettle" | "base": two loose things, the kettle stands on the base at SEAT.
Kettle: origin middle of the foot, spout -X, handle +X, water window -Y, 0.0775 radius, 0.202 high with the knob of the lid. Base: disc of 0.080 radius, cord to +Y.
Parts for behaviors/kettle.js (after "pour"): lid (hinge), switch (toggle, 0 off, 18 on), lamp, spout, level (red float, hs travel up, lean towards the axis), base = the loose thing with "kettle_base".
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "kettle", "size": [0.215, 0.158, 0.202], "room": "f1_kitchen"}
SEAT = 0.0185                                             # where the kettle stands on its base: the disc is 18 mm high
CORD = (0.020, 0.0950, 0.0085)                            # on the base, behind the sleeve
LINE = [(0.0752, 0.0200), (0.0765, 0.0260), (0.0760, 0.0500), (0.0720, 0.0900), (0.0680, 0.1300), (0.0645, 0.1650), (0.0624, 0.1780), (0.0618, 0.1835)]      # outside, nearly straight so the float runs along it
T = 0.0010; FLOOR = 0.0290; PULL = 0.0260

def kettle(ctx, root, level):
    M = ctx.mat; bk = "k_plastic_black"; zs = [0.0200, 0.0230, 0.0260, 0.0380, 0.0500, 0.0700, 0.0900, 0.1100, 0.1300, 0.1400, 0.1480, 0.1560, 0.1630, 0.1690, 0.1740, 0.1780, 0.1810, 0.1835]
    out = [(ac.radius(LINE, z), z) for z in zs]; ins = [(r - T, z) for r, z in out if z > 0.0370]; inner = [(0.0700, FLOOR), (0.0742, 0.0318)] + ins
    body = hl.lathe("body", out + inner[::-1] + [(0, FLOOR)], mat=M("appliances_steel"), parent=root, n=72); ac.lip(body, 0.1300, 0.1835, PULL, 0.30, 0.0004)
    hl.lathe("skirt", [(0, 0.0190), (0.0165, 0.0190), (0.0165, 0.0010), (0.0175, 0), (0.0760, 0), (0.0775, 0.0016), (0.0775, 0.0200), (0.0768, 0.0222), (0.0740, 0.0224)], mat=M(bk), parent=root, n=72)
    # water window with its float
    w = [z for z in zs if 0.036 < z < 0.150]; ac.patch(ctx, "window", "k_glass_dark", [(ac.radius(LINE, z), z) for z in w], -10.5, 10.5, root); a = ac.label_deg("kettle_scale", 0.0715) / 2; ac.wrap(ctx, "scale", "kettle_scale", [(ac.radius(LINE, z), z) for z in (0.047, 0.070, 0.090, 0.110, 0.130, 0.139)], -a, a, root, n=6, lift=0.0008)
    r0, r1 = ac.radius(LINE, 0.046), ac.radius(LINE, 0.146); o = hl.sphere("level", 0.0042, (0.0040, -r0 - 0.0006, 0.0460), M("k_silicone_red"), root, 12, (1, 0.28, 1)); ctx.hs(o, {"part": "level", "travel": 0.100, "lean": round(r0 - r1, 5)})
    b = ac.label_deg("corvane", 0.0775, 0.80); ac.wrap(ctx, "brand", "corvane", [(0.0775, 0.0072), (0.0775, 0.0144)], 17, 17 + b, root, n=8); ac.lamp(ctx, "lamp", 0.0020, (0, -0.0774, 0.0110), root, "kettle_led", "appliances_led_blue")
    # handle and the switch under it
    path = hl.fillet_path([(0.0612, 0, 0.1780), (0.1010, 0, 0.1790), (0.1130, 0, 0.1500), (0.1080, 0, 0.0520), (0.0720, 0, 0.0200)], 0.024, 6); h = hl.sweep("handle", path, hl.rounded_rect(0.0170, 0.0270, 0.0070, 3), mat=M(bk), parent=root, up=(0, 1, 0))
    ctx.fx("handle", {"part": "handle"}, (0.1110, 0, 0.1100), root); s = hl.empty("switch", (0.0950, 0, 0.0330), root); hl.box("switch_mesh", (0.0300, 0.0170, 0.0062), (0.0160, 0, -0.0010), M("k_plastic_grey"), s, 0.0022, 3)
    ctx.hs(s, {"joint": "toggle", "axis": "y", "min": 0, "max": 18, "name": "kettle", "feel": "switch", "part": "switch"})
    # lid: pivot beside the handle, the spout side rises
    l = hl.empty("lid", (0.0560, 0, 0.1800), root); P = [hl.lathe("lid_mesh", [(0, -0.0050), (0.0550, -0.0050), (0.0590, -0.0036), (0.0597, -0.0010), (0.0597, 0.0030), (0.0580, 0.0052), (0.0400, 0.0078), (0.0200, 0.0092), (0, 0.0096)], (-0.0560, 0, 0), M(bk), None, 56)]
    P += [hl.lathe("lid_knob", [(0.0120, 0.0080), (0.0095, 0.0110), (0.0090, 0.0150), (0.0115, 0.0185), (0.0110, 0.0205), (0, 0.0215)], (-0.0560, 0, 0), M(bk), None, 28), hl.cyl("lid_hinge", 0.0036, 0.0300, (0.0010, 0, 0.0045), M(bk), None, 0.0006, 14, axis="y", origin="center")]
    ac.one(P, "lid_mesh", l); ctx.col(l, (0.0860, 0.0860, 0.0120), (-0.0560, 0, 0.0010)); ctx.hs(l, {"joint": "hinge", "axis": "y", "min": 0, "max": 80, "name": "kettle lid", "feel": "lid", "gravity": False, "part": "lid"})
    ctx.fx("spout", {"part": "spout", "fx": "steam_spout"}, (-0.0618 - PULL, 0, 0.1828), root)
    kc.col_vessel(ctx, root, 0.0750, 0.1800, 0.004, 0, 10, 0.0620); ctx.col(root, (0.1300, 0.1300, 0.0250), (0, 0, 0.0155)); ctx.col(root, (0.0480, 0.0270, 0.0170), (0.0850, 0, 0.1785)); ctx.col(root, (0.0170, 0.0270, 0.1080), (0.1105, 0, 0.1010), (0, 3, 0)); ctx.col(root, (0.0420, 0.0270, 0.0170), (0.0900, 0, 0.0360), (0, -41, 0))
    prof = [[0.0700, FLOOR], [0.0742, 0.0318]] + [[round(r, 5), z] for r, z in ins if z in (0.0500, 0.0900, 0.1300, 0.1630, 0.1835)]
    kc.prop(ctx, root, 0.95, "metal", "kettle", "compound", behavior=["kettle", "pour"], container={"capacity": 1.7, "inner": [0.0700, 0.0608, 0.1545], "base": FLOOR, "content": "water", "level": level, "profile": prof, "drink": False}, grip={"rot": [0, 0, 0], "dist": 0.48, "right": 0.12, "up": -0.16, "upright": True})

def base(ctx, root):
    M = ctx.mat; bk = "k_plastic_black"
    hl.lathe("disc", [(0, 0.0014), (0.0740, 0.0014), (0.0785, 0.0030), (0.0800, 0.0065), (0.0800, 0.0125), (0.0785, 0.0165), (0.0750, 0.0180), (0.0170, 0.0180), (0.0160, 0.0174), (0, 0.0174)], mat=M(bk), parent=root, n=64)
    hl.lathe("post", [(0.0130, 0.0170), (0.0130, 0.0268), (0.0118, 0.0292), (0.0085, 0.0300), (0.0080, 0.0285), (0.0040, 0.0282), (0.0036, 0.0300), (0, 0.0302)], mat=M(bk), parent=root, n=28); hl.lathe("contact", [(0.0133, 0.0212), (0.0134, 0.0216), (0.0134, 0.0236), (0.0133, 0.0240)], mat=M("k_brass"), parent=root, n=28)
    ac.feet(ctx, [(0.062 * math.cos(q), 0.062 * math.sin(q)) for q in (0.5, 2.59, 4.71)], 0.0060, 0.0022, root); ac.prints(ctx, "plate", [("plate_kettle", 0, 0, 0, 0.80, 180)], root, (0, -0.006, 0.0012), (90, 0, 0))
    ac.boot(ctx, (CORD[0], 0.0765, CORD[2]), (0, 1, 0), root, length=0.0180)
    for q in range(4): ctx.col(root, (0.1580, 0.0620, 0.0180), (0, 0, 0.0090), (0, 0, 45 * q))
    kc.prop(ctx, root, 0.35, "plastic", "kettle base", "compound", behavior="kettle", kettle_base=True, friction=0.75)

@lean.on
def build(ctx, seed=0, piece="kettle", level=0.30):
    root = ctx.root("kettle" if piece == "kettle" else "kettle_base")
    if piece == "kettle": kettle(ctx, root, level)
    else: base(ctx, root)
    return root
