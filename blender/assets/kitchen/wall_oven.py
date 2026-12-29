"""Built-in electric wall oven, 30 inch, same invented brand as the range.
Origin: back plane of the face plate (the cabinet front), centre, lower edge of the plate. Plate 0.756 x 0.730, cabinet opening 0.724 x 0.700 at z 0.015.
Door front y -0.044, handle to y -0.110, body to y +0.52 behind the cabinet front.
"""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "wall_oven", "size": [0.756, 0.63, 0.73], "room": "f1_kitchen"}
W = 0.756; T = 0.044; DZ = 0.022; DH = 0.573

def element(ctx, root, name, pts, z, part, clips, up):
    """Sheathed heating rod with its feet and the terminal plate on the back wall."""
    o = hl.tube(name, [(x, y, z) for x, y in pts], 0.0033, mat=ctx.mat("range_element"), n=10, fillet=0.018); P = [o]
    for x, y in clips: P.append(hl.box(name, (0.004, 0.012, 0.016), (x, y, z + (0.008 if up else -0.008)), ctx.mat("range_wire"), None, 0.0004))
    x = (pts[0][0] + pts[-1][0]) / 2; P.append(hl.box(name, (abs(pts[0][0] - pts[-1][0]) + 0.045, 0.0025, 0.026), (x, pts[0][1] - 0.004, z), ctx.mat("range_alu"), None, 0.0008))
    o = hl.join(P, name); o.parent = root; ctx.hs(o, {"part": part}); return o

@lean.tight(0.0003, 0.2)
def build(ctx, seed=0):
    root = ctx.root("wall_oven"); ctx.hs(root, {"behavior": "wall_oven"}); M = ctx.mat; steel = M("range_steel")
    cw, ch, cd, cz = 0.620, 0.415, 0.470, 0.300; bot, top, yb = cz - ch / 2, cz + ch / 2, cd
    rc.cavity(ctx, root, cw, ch, cd, cz, 0.0, (0.718, 0.582, 0.309))
    rc.loft(ctx, "casing", [(0.716, 0.690, 0.004, 0.0125, 0, 0.365), (0.716, 0.690, 0.004, 0.520, 0, 0.365)], "range_alu", root, face="back")
    rungs = [bot + 0.048 + i * 0.054 for i in range(6)]; rc.ladders(ctx, root, cw, 0.0, cd, rungs, bot + 0.030, bot + 0.345)
    for i, k in enumerate((0, 2, 4)): rc.rack(ctx, root, f"rack_{i + 1}", cw - 0.022, 0.415, (0, 0.026 + 0.2075, rungs[k] + 0.0057), 0.31, label=("lower", "middle", "upper")[i] + " oven rack")
    xs = [-0.225, -0.135, -0.045, 0.045, 0.135, 0.225]; p = [(-0.03, yb), (-0.03, yb - 0.045), (-0.225, yb - 0.045)]        # broil element: five passes
    ya, yz = 0.075, yb - 0.085; q = [(-0.225, yb), (-0.225, ya), (-0.135, ya), (-0.135, yz), (-0.045, yz), (-0.045, ya), (0.045, ya), (0.045, yz), (0.135, yz), (0.135, ya), (0.225, ya), (0.225, yb)]
    element(ctx, root, "element_top", q, top - 0.021, "element_top", [(x, y) for x in (-0.225, 0.225, -0.045, 0.045) for y in (0.15, 0.32)], True)
    q = [(-0.035, yb), (-0.035, 0.36), (-0.235, 0.36), (-0.235, 0.085), (0.235, 0.085), (0.235, 0.36), (0.035, 0.36), (0.035, yb)]
    element(ctx, root, "element_bottom", q, bot + 0.021, "element_bottom", [(-0.235, 0.2), (0.235, 0.2), (0, 0.085)], False)
    for s in (-1, 1): rc.lamp(ctx, root, "oven_lamp", (s * 0.236, yb - 0.0005, top - 0.068))
    ctx.fx("oven_light", {"part": "oven_light", "light": {"group": "wall_oven", "type": "point", "watts": 5, "kelvin": 2900}}, (0, yb - 0.12, top - 0.05), root)
    rc.hinge_slots(ctx, root, W - 0.0043, 0.600, 0.0, DZ)
    rc.prints(ctx, "rating_plate", [("plate_oven", 0.262, -0.0004, 0.0565, 0.72)], root)
    hl.box("vent_low", (0.722, 0.010, 0.0165), (0, 0.0035, 0.0095), M("metal_black"), root, 0.0008); rc.slots(ctx, "vent_low_slots", [((i - 9.5) * 0.034, -0.0016, 0.0095, 0.024, 0.0003, 0.0055) for i in range(20)], root)
    # ---- door: steel skin, black printed glass
    d = rc.oven_door(ctx, root, W - 0.0043, DH, (0.0003, 0, DZ), T, (0.612, 0.372, 0.272), (0.500, 0.250, 0.264), (0.600, 0.395, 0.278, 0.009), DH - 0.042, 0.700, border=0.050)
    hl.box("badge", (0.104, 0.0024, 0.019), (0, -T - 0.0010, 0.042), M("range_steel_soft"), d, 0.0007, grain="x"); rc.prints(ctx, "badge_print", [("brand", 0, -T - 0.0024, 0.042, 0.88)], d)
    # ---- control panel: steel surround, one flat pane of black glass, everything on it is print
    ph = 0.130; pz = 0.600 + ph / 2; P = hl.empty("controls", (0, -T, pz), root)
    R = [(W - 0.016, ph - 0.012, 0.003, 0.0002 - T), (W, ph, 0.003, 0.0002 - T), (W, ph, 0.003, 0), (0.726, 0.098, 0.004, 0), (0.726, 0.098, 0.004, -0.0062)]
    rc.loft(ctx, "panel_frame", rc.rounded(R, {1: 0.001, 2: 0.0034, 3: 0.0008}, 4), "range_steel", P, face="front", cap1=False, grain="x", segs=4, seed=7)
    yd = rc.touch_glass(ctx, "panel_glass", 0.7252, 0.0972, 0.0036, P, 0.0006)
    q = kc.quad("display", 0.160, 0.050, M("range_disp_oven"), P, (0, yd, 0.004)); ctx.hs(q, {"part": "display", "screen": [0.160, 0.050]})
    rc.prints(ctx, "panel_brand", [("brand_small", 0, 0.0001, -0.0355, 0.72)], P)
    keys = [("bake", "bake"), ("broil", "broil"), ("convection", "convection"), ("light", "oven light")], [("timer", "timer"), ("down", "lower temperature"), ("up", "higher temperature"), ("cancel", "cancel"), ("start", "start")]
    for row, x0, dx in ((keys[0], -0.327, 0.0595), (keys[1], 0.117, 0.0535)):
        for i, (k, label) in enumerate(row):
            rc.touch_key(ctx, "btn_" + k, "ok_" + k, label, "btn_" + k, P, (x0 + i * dx, 0.0006, 0), (0.0535 if x0 < 0 else 0.0475, 0.034))
    ctx.col(root, (W, T, ph), (0, -T / 2, pz)); ctx.col(root, (0.718, 0.50, 0.200), (0, 0.27, 0.61)); ctx.col(root, (0.718, 0.50, 0.070), (0, 0.27, 0.050))
    return root
