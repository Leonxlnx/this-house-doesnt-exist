"""Motor screen for the wall, picture 2.214 x 1.245 m (100 inch): white steel housing 2.46 m, matt white cloth with a black border, black weight bar. Hangs on a wall at +Y (back at y = 0).
Origin: floor level below the middle; top = upper edge of the housing. Modelled lowered. Behaviour projector_screen: the part "sheet" is a slide joint, 0 = down; the cloth above the slot disappears in the housing."""
import math
import hl
from loft_common import *
META = {"id": "projector_screen", "size": [2.460, 0.110, 1.560], "room": "f3_loft"}
PW, PH, EDGE = 2.214, 1.245, 0.040; L, HH = 2.460, 0.092

def build(ctx, seed=0, top=2.450, lead=0.160):
    m = ctx.mat; root = ctx.root("projector_screen"); white, black, cloth, dark = m("loft_enamel_white"), m("loft_screen_black"), m("loft_screen_cloth"), m("loft_dark"); P = []; zs = top - HH + 0.0040; yc = -0.0560                # slot height, plane of the cloth
    # housing: folded steel, open slot below, end caps, two wall brackets, cable
    sec = round_poly([(-0.0060, 0.0), (-0.0060, HH), (-0.0980, HH), (-0.0980, 0.0)], [0.002, 0.004, 0.022, 0.018], 6)
    P.append(hl.extrude("case", [(y, z + top - HH) for y, z in sec], L - 0.012, (-L / 2 + 0.006, 0, 0), white, None, 0.0004, 1, plane="yz")); P.append(hl.box("slot", (L - 0.050, 0.0130, 0.0012), (0, yc, top - HH + 0.0001), dark, None, 0.0002, 1))
    cap = round_poly([(-0.0045, -0.0015), (-0.0045, HH + 0.0015), (-0.0995, HH + 0.0015), (-0.0995, -0.0015)], [0.003, 0.005, 0.0235, 0.0195], 6)
    for s in (-1, 1): P.append(hl.extrude("cap", [(y, z + top - HH) for y, z in cap], 0.0075, (min(s * (L / 2 - 0.0075), s * L / 2), 0, 0), m("loft_white_plastic"), None, 0.0014, 2, plane="yz")); P.append(hl.box("bracket", (0.045, 0.0062, 0.050), (s * 0.92, -0.0031, top - 0.018), white, None, 0.0010, 2)); P.append(hl.cyl("bolt", 0.0050, 0.0026, (s * 0.92, -0.0060, top - 0.003), m("stainless_brushed"), None, 0.0005, 6, rot=(90, 0, 0)))
    P.append(at_rot(flat(hl.text("brand", "orvane", 0.0110, 0.0002, (0, 0, 0), m("loft_plastic_black"), None, (90, 0, 0))), (L / 2 - 0.080, -0.0981, top - 0.062)))
    # the cable goes into a flat white channel on the wall, down to the baseboard
    P.append(hl.tube("wire", hl.catmull([(-L / 2 + 0.004, -0.030, top - 0.050), (-L / 2 - 0.014, -0.024, top - 0.056), (-L / 2 - 0.022, -0.0075, top - 0.080), (-L / 2 - 0.022, -0.0060, top - 0.100)], 4), 0.0030, mat=white, n=6)); P.append(hl.box("channel", (0.026, 0.0110, top - 0.092 - 0.1405), (-L / 2 - 0.022, -0.0056, (top - 0.092 + 0.1405) / 2), white, None, 0.0022, 2))
    o = one(P, "case", root); ctx.hs(o, {"part": "housing"}); ctx.col(o, (L, 0.092, HH), (0, -0.052, top - HH / 2))
    # sheet: origin in the slot
    zt, drop = -lead, lead + PH + EDGE; hw = PW / 2; hc = hw + EDGE; Q = []; quad = lambda name, x0, x1, z0, z1, y, mt: np_mesh(name, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], mt, None, angle=30)
    back = quad("back", -hc, hc, -drop, 0, 0, black); back.data.flip_normals(); Q.append(back); Q.append(quad("side", -hc, -hw, zt - PH, zt, -0.0004, black)); Q.append(quad("side", hw, hc, zt - PH, zt, -0.0004, black)); Q.append(quad("upper", -hc, hc, zt, zt + EDGE, -0.0004, black)); Q.append(quad("lower", -hc, hc, -drop, zt - PH, -0.0004, black)); Q.append(quad("leader", -hc, hc, zt + EDGE, 0, -0.0004, cloth))
    sheet = join_at(Q, "sheet", root, (0, yc, zs)); zb = -drop - 0.0110
    bar = join_at([hl.cyl("bar", 0.0110, 2 * hc + 0.016, (-hc - 0.008, 0, zb), m("loft_powder"), None, 0.0008, 28, axis="x")] + [hl.cyl("end", 0.0122, 0.0100, (s * (hc + 0.008) - 0.005, 0, zb), black, None, 0.0016, 28, axis="x") for s in (-1, 1)], "bar", sheet); ctx.hs(bar, {"part": "bar"}); ctx.col(bar, (2 * hc, 0.030, 0.030), (0, 0, zb))
    pic = np_mesh("picture", [(-hw, 0, zt - PH), (hw, 0, zt - PH), (hw, 0, zt), (-hw, 0, zt)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], m("loft_screen_picture"), sheet, (0, -0.0005, 0), angle=30); ctx.hs(pic, {"part": "picture"}); ctx.col(pic, (2 * hc, 0.006, drop), (0, 0, -drop / 2))
    ctx.hs(sheet, {"joint": "slide", "axis": "z", "min": 0, "max": round(drop - 0.012, 3), "feel": "generic", "part": "sheet", "name": "screen"}); ctx.fx("glow", {"part": "glow"}, (0, yc - 0.10, zs - lead - PH / 2), root)
    ctx.hs(root, {"behavior": "projector_screen", "travel": round(drop - 0.012, 3), "name": "projector screen", "mat": "fabric"}); return root
