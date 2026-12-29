"""Table lamp: hand-thrown ceramic body on a small oak or brass foot, linen drum shade, turn switch. kind: "gourd" (blue glaze) | "column" (white speckled).
One prop (2.6 kg, breakable). Behaviour `lamp`. Origin at the base."""
import hl
from living_common import join_at, thin
from lamp_common import bulb, fitter, lights, shade
import lean
META = {"id": "table_lamp", "size": [0.36, 0.36, 0.60], "room": "f1_living"}
KIND = {"gourd": dict(glaze="liv_ceramic_blue", h=0.300, r=(0.180, 0.150), sh=0.215, prof=[(0, 0.012), (0.052, 0.012), (0.058, 0.016), (0.071, 0.040), (0.086, 0.080), (0.092, 0.118), (0.085, 0.158), (0.062, 0.196), (0.038, 0.226), (0.026, 0.250), (0.0235, 0.275), (0.0275, 0.292), (0.0250, 0.299), (0, 0.300)]),
        "column": dict(glaze="liv_ceramic_white", h=0.285, r=(0.175, 0.155), sh=0.205, prof=[(0, 0.010), (0.056, 0.010), (0.061, 0.0135), (0.0635, 0.030), (0.0620, 0.090), (0.0645, 0.150), (0.0630, 0.215), (0.0600, 0.245), (0.0500, 0.268), (0.0330, 0.279), (0.0220, 0.2835), (0, 0.285)])}

@lean.on
def build(ctx, seed=0, kind="gourd", group="f1_living_accent", watts=9):
    k = KIND[kind]; root = ctx.root("table_lamp"); br = ctx.mat("liv_brass"); h, (r0, r1), sh = k["h"], k["r"], k["sh"]; zs = h + 0.022; z0 = h + 0.058; P = []
    P.append(hl.lathe("pot", k["prof"], mat=ctx.mat(k["glaze"]), n=64, smooth_profile=True, steps=4)); rb = k["prof"][1][0]
    P.append(hl.lathe("foot", [(0, 0.0015), (rb + 0.006, 0.0015), (rb + 0.008, 0.0035), (rb + 0.008, 0.0095), (rb + 0.006, 0.0118), (0, 0.0118)], mat=br, n=56)); P.append(hl.cyl("felt", rb, 0.0016, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0003, 36))
    P.append(hl.lathe("cap", [(0, h - 0.003), (0.024, h - 0.003), (0.0250, h), (0.0120, h + 0.004), (0.0065, h + 0.007), (0.0060, h + 0.016), (0.0150, h + 0.018), (0.0185, h + 0.022), (0.0190, h + 0.026), (0.0190, h + 0.056), (0.0172, h + 0.060), (0.0172, h + 0.078), (0, h + 0.080)], mat=br, n=36))
    for s in (-1, 1): P.append(hl.tube("harp", [(s * 0.012, 0, h + 0.020), (s * 0.046, 0, h + 0.055), (s * 0.052, 0, h + 0.130), (s * 0.028, 0, z0 + sh - 0.045), (0, 0, z0 + sh - 0.017)], 0.0015, mat=br, n=8, fillet=0.03))
    zt = z0 + sh; P += fitter(ctx, r1 - 0.0015, zt - 0.015, br, 0.011); P.append(hl.lathe("finial", [(0, zt - 0.016), (0.0060, zt - 0.015), (0.0048, zt - 0.008), (0.0080, zt), (0.0084, zt + 0.006), (0.0052, zt + 0.011), (0, zt + 0.0122)], mat=br, n=24))
    pts = [(0.0, rb - 0.002, 0.006), (0.002, rb + 0.030, 0.0030), (0.012, rb + 0.070, 0.0028)]; P.append(hl.tube("cord", hl.catmull(pts, 6), 0.0026, mat=ctx.mat("liv_yarn_ivory"), n=8))
    join_at(P, "lamp_body", root); s = shade(ctx, r0, r1, sh, z0, group); s.parent = root; bulb(ctx, h + 0.076, group, root, 0.95); lights(ctx, root, h + 0.130, r0, group, watts)
    t = join_at([hl.cyl("k1", 0.0022, 0.016, (0, 0, 0), br, None, 0.0003, 10, axis="y"), hl.box("k2", (0.0125, 0.0085, 0.0045), (0, -0.0190, 0), ctx.mat("liv_plastic_black"), None, 0.0016, 3)], "lamp_switch", root, (0, -0.0180, h + 0.040))
    ctx.hs(t, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(t, (0.016, 0.022, 0.012), (0, -0.013, 0))
    ctx.hs(root, {"prop": True, "mass": 2.6, "mat": "ceramic", "collider": "compound", "behavior": "lamp", "group": group, "name": "table lamp"})
    ctx.col(root, (rb * 2.0, rb * 2.0, 0.012), (0, 0, 0.006)); rm = max(r for r, _ in k["prof"]); ctx.col(root, (rm * 1.6, rm * 1.6, h - 0.05), (0, 0, h / 2 - 0.005)); ctx.col(root, (r0 * 1.55, r0 * 1.55, sh), (0, 0, z0 + sh / 2))
    return thin(root, 0.42, bulb=0.6, lamp_switch=1, shade=1)          # shade: two skins 2 mm apart, a collapse would push one through the other
