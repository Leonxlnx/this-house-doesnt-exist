"""Inside of fridge_french: shelves, LEDs, crispers, deli drawer, ice maker, freezer drawer with bin and basket. Called by fridge_french.py, coordinates of the fridge root."""
import sys, math, random, json, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import fridge_common as fc
from fridge_common import (YB, YF, DB, FZ0, FZ1, CZ0, CZ1, GZ0, GZ1, LW, CBACK, GBACK, SF, SB, DRY, SHELVES_R, SHELF_L, CHUTE,
                           bake, bend, pivoted, child, loft, rr_xz, rr_xy, band, rect, quads, picture, label)
from mathutils import Quaternion, Matrix, Vector, noise
RAD = math.radians

def led(M, w, h, at, ceiling=True):
    """LED strip: moulded frame, 4 mm proud, the frosted lens lies 3 mm deep in it. Returns (frame, lens)."""
    x, y, z = at; S = ((0.024, 0.0090, 0), (0.0225, 0.0085, 0.0030), (0.0190, 0.0075, 0.0040), (0.0030, 0.0040, 0.0040), (0, 0.0030, 0.0030), (0, 0.0030, 0.0004))
    if ceiling: return loft("led", [rr_xy(w + a, h + a, r, x, y, z - d, 3) for a, r, d in S], M("fridge_white"), False, False, flip=True), picture("lens", w, h, M("fridge_led"), (x, y, z - 0.0009), face="-z")
    return loft("led", [rr_xz(w + a, h + a, r, x, z, y - d, 3) for a, r, d in S], M("fridge_white"), False, False), picture("lens", w, h, M("fridge_led"), (x, y - 0.0009, z))

# ------------------------------------------------------------------ fresh food compartment
def shelf(ctx, root, M, W, G, x0, x1, z, name):
    """Cantilever shelf: 4 mm glass lying on a white rim, its ground front edge open to the eye, on two steel arms hooked into the ladder strips."""
    w, cx, d = x1 - x0, (x0 + x1) / 2, SB - SF; SL = M("fridge_slot"); zg = z - 0.0040
    P = [hl.box(name, (w, 0.0150, 0.0118), (cx, SF + 0.0075, zg - 0.0064), W, None, 0.0034, 2), hl.box(name, (w - 0.010, 0.0100, 0.0008), (cx, SF + 0.0070, zg - 0.0004), SL, None, 0), hl.box(name, (w, 0.010, 0.019), (cx, SB - 0.005, z - 0.0045), W, None, 0.0025)]
    for s in (-1, 1):
        P.append(hl.box(name, (0.0095, d - 0.030, 0.0125), (cx + s * (w / 2 - 0.0048), (SF + SB) / 2 + 0.005, z - 0.0046), W, None, 0.0028)); P.append(hl.box(name, (0.0125, 0.0170, 0.0185), (cx + s * (w / 2 - 0.0060), SF + 0.0080, z - 0.0070), W, None, 0.0034, 2))
        P.append(hl.extrude(name + "_arm", [(SB + 0.014, z - 0.0105), (SF + 0.10, z - 0.0105), (SF + 0.10, z - 0.018), (SB - 0.16, z - 0.026), (SB + 0.004, z - 0.056), (SB + 0.014, z - 0.056)], 0.0022, (cx + s * (w / 2 - 0.0085) - 0.0011, 0, 0), W, None, 0.0006, 1, plane="yz"))
    P.append(quads(name + "_edge", [(cx, SF + 0.0010, z - 0.0020, w - 0.0245, 0.0036)], M("fridge_glass_edge"))); hl.join([bake(p) for p in P], name).parent = root
    hl.box(name + "_glass", (w - 0.0190, d - 0.0102, 0.0040), (cx, SF + 0.0012 + (d - 0.0102) / 2, z - 0.0020), G, root, 0.0005, 1); ctx.col(root, (w, d, 0.014), (cx, (SF + SB) / 2, z - 0.007))

def interior(ctx, root, M, W, G):
    L, SL, LB = M("fridge_liner"), M("fridge_slot"), M("fridge_labels"); P = []
    # air tower in the middle of the back wall, vents, ladder strips
    P.append(loft("tower", [rr_xz(0.232, 0.654, 0.024, 0, 1.378, CBACK - 0.0002), rr_xz(0.226, 0.648, 0.021, 0, 1.378, CBACK - 0.006), rr_xz(0.212, 0.634, 0.016, 0, 1.378, CBACK - 0.011), rr_xz(0.200, 0.622, 0.012, 0, 1.378, CBACK - 0.0125)], L))
    P.append(quads("vents", [(sx * 0.060, CBACK - 0.0128, 1.575 + i * 0.0125, 0.072, 0.0052) for i in range(6) for sx in (-1, 1)] + [(sx * 0.060, CBACK - 0.0128, 1.125 + i * 0.0125, 0.072, 0.0052) for i in range(3) for sx in (-1, 1)], SL))
    for x, y in ((-0.372, CBACK - 0.0002), (0, CBACK - 0.0126), (0.372, CBACK - 0.0002)):
        P.append(hl.box("strip", (0.0165, 0.0032, 0.560), (x, y - 0.0014, 1.372), W, None, 0.0008)); P.append(quads("slots", [(x, y - 0.0032, 1.105 + i * 0.0125, 0.0046, 0.0082) for i in range(43)], SL))
    # crisper zone: ledges with runners left and right, divider, cover shelf, shelf over the deli drawer
    ym, yd = (DRY + 0.258) / 2, 0.258 - DRY
    for s in (-1, 1):
        P.append(hl.box("ledge", (0.044, 0.408, 0.306), (s * 0.3745, 0.0745, 0.884), L, None, 0.005, 3))
        for z in (0.9960, 0.8330): P.append(hl.box("runner", (0.006, yd - 0.006, 0.0045), (s * 0.3510, ym, z - 0.0052), W, None, 0.0012))
    P.append(hl.box("divider", (0.009, yd - 0.012, 0.156), (0, ym, 0.938), W, None, 0.0015)); P.append(hl.box("divider", (0.016, yd - 0.012, 0.0045), (0, ym, 0.9908), W, None, 0.0012))
    P.append(hl.box("mid", (0.706, 0.012, 0.017), (0, DRY + 0.010, 0.8545), W, None, 0.0045, 3)); P.append(hl.box("mid", (0.706, yd - 0.014, 0.004), (0, ym, 0.8565), W, None, 0.001)); P.append(hl.box("mid", (0.706, 0.012, 0.012), (0, 0.2500, 0.8560), W, None, 0.002))
    # cover over the crispers: glass on a deep front rail that carries the humidity controls
    z = 1.050; yr = SF - 0.0150; P.append(hl.box("cover", (0.778, 0.0170, 0.0350), (0, yr + 0.0085, z - 0.0221), W, None, 0.0052, 4)); P.append(hl.box("cover", (0.768, 0.0120, 0.0008), (0, yr + 0.0085, z - 0.0044), SL, None, 0)); P.append(hl.box("cover", (0.778, 0.018, 0.012), (0, 0.262, z - 0.005), W, None, 0.0025))
    for x in (-0.3835, 0, 0.3835): P.append(hl.box("cover", (0.011 if x else 0.020, 0.372, 0.0125), (x, 0.074, z - 0.0047), W, None, 0.0026)); P.append(hl.box("cover", (0.013 if x else 0.021, 0.0180, 0.0170), (x, yr + 0.0095, z - 0.0062), W, None, 0.0034, 3))
    P.append(quads("cover_edge", [(sx * 0.194, yr + 0.0013, z - 0.0020, 0.360, 0.0036) for sx in (-1, 1)], M("fridge_glass_edge")))
    for sx in (-1, 1):          # inset strip with a real slot, printed ends
        x, zc = sx * 0.194, z - 0.0230; hole = [(a, b + 0.0022) for a, b in hl.rounded_rect(0.0660, 0.0042, 0.0020, 3)]; P.append(hl.extrude("hum", hl.rounded_rect(0.1420, 0.0212, 0.0040, 4), 0.0028, (x, yr + 0.0002, zc), W, None, 0.0006, 1, plane="xz", holes=(hole,))); P.append(quads("hum", [(x, yr - 0.0001, zc + 0.0022, 0.0672, 0.0054)], SL)); y = yr - 0.0027
        P += [label("lbl", LB, (32, 28, 232, 66), 0.0207, (x - 0.0465, y, zc + 0.0015)), label("lbl", LB, (760, 28, 108, 66), 0.0097, (x + 0.0410, y, zc + 0.0015)), label("lbl", LB, (290, 90, 204, 48), 0.0243, (x - 0.0170, y, zc - 0.0062)), label("lbl", LB, (580, 90, 64, 48), 0.0076, (x + 0.0280, y, zc - 0.0062))]
    # water filter in its housing, top right corner
    P.append(hl.box("filter", (0.118, 0.150, 0.150), (0.327, 0.203, 1.636), L, None, 0.016, 5)); P.append(hl.cyl("filter", 0.0285, 0.150, (0.318, 0.190, 1.655), W, None, 0.004, 36, axis="y", rot=(0, 0, -14))); P.append(hl.box("filter", (0.008, 0.012, 0.040), (0.2825, 0.046, 1.655), W, None, 0.003, 3, rot=(0, 0, -14))); P.append(label("lbl", LB, (40, 200, 740, 140), 0.080, (0.325, 0.1274, 1.592)))
    # guide for the hinged centre seal, sensor cap, rating plate on the left wall under the ice maker
    P.append(hl.box("guide", (0.074, 0.040, 0.016), (0.012, -0.232, 1.7085), M("fridge_cap"), None, 0.004, 3)); P.append(hl.box("guide", (0.030, 0.012, 0.010), (-0.012, -0.249, 1.6985), M("fridge_cap"), None, 0.002)); P.append(hl.box("sensor", (0.004, 0.050, 0.032), (LW - 0.0012, 0.06, 1.448), W, None, 0.0014)); P.append(quads("sensor", [(LW - 0.0035, 0.044 + i * 0.008, 1.448, 0.004, 0.020) for i in range(5)], SL, "-x"))
    P.append(picture("plate", 0.092, 0.092 * 620 / 1100, M("fridge_plate"), (-LW + 0.0004, -0.186, 1.352), face="x"))
    # LEDs: three in the ceiling, two behind the drawers
    F, N = [], []
    for x, y in ((-0.050, -0.165), (0.200, -0.165), (0.075, 0.030)): a, b = led(M, 0.110, 0.040, (x, y, CZ1)); F.append(a); N.append(b)
    for sx in (-1, 1): a, b = led(M, 0.090, 0.018, (sx * 0.18, CBACK, 0.950), False); F.append(a); N.append(b)
    hl.join([bake(p) for p in P + F], "interior").parent = root; o = hl.join([bake(p) for p in N], "lens_l"); o.parent = root; ctx.hs(o, {"part": "lens_l", "group": "fridge_l"})
    for sx in (-1, 1): hl.box("cover_glass", (0.3640, 0.3880, 0.0040), (sx * 0.194, yr + 0.0015 + 0.194, z - 0.0020), G, root, 0.0005, 1)
    ctx.col(root, (LW * 2, 0.41, 0.014), (0, 0.065, z - 0.007)); ctx.col(root, (0.706, yd, 0.012), (0, ym, 0.853))
    for s in (-1, 1): ctx.col(root, (0.044, 0.41, 0.306), (s * 0.3745, 0.0745, 0.884))
    shelf(ctx, root, M, W, G, -0.384, -0.005, SHELF_L, "shelf_l")
    for i, zs in enumerate(SHELVES_R): shelf(ctx, root, M, W, G, 0.005, 0.384, zs, f"shelf_r{i}")
    ctx.fx("light_top", {"part": "light_top", "light": {"group": "fridge_l", "type": "rect", "size": [0.40, 0.05], "watts": 13, "kelvin": 5600}}, (0.07, -0.13, CZ1 - 0.008), root); ctx.fx("light_low", {"part": "light_low", "light": {"group": "fridge_l", "type": "rect", "size": [0.45, 0.13], "watts": 5, "kelvin": 5600}}, (0, CBACK - 0.008, 0.885), root, (-90, 0, 0))

# ------------------------------------------------------------------ crispers and deli drawer
def pull_drawer(ctx, root, M, W, C, name, x0, x1, z0, h, title, lab, travel):
    """Clear moulded box, slightly bowed in front, in a narrow white frame with a grip lip over the whole width."""
    w, cx, d, bow, t = x1 - x0, (x0 + x1) / 2, 0.353, 0.005, 0.0085; piv = (cx, DRY, z0 + h / 2); F = M("fridge_frost")
    parts = [fc.window_front(name, w, h, t, cx, DRY + 0.0006, z0 + h / 2, (0.0140, 0.0210, 0.0105), bow, W), fc.pull_lip(name + "_lip", x0 + 0.0040, x1 - 0.0040, DRY - t + 0.0014, z0 + h - 0.0006, bow, W)]
    for s in (-1, 1): parts.append(hl.box(name + "_rail", (0.0085, d - 0.012, 0.0035), (cx + s * (w / 2 - 0.0045), DRY + d / 2 + 0.004, z0 + h - 0.0125), W, None, 0.001))
    parts.append(label(name + "_lbl", M("fridge_labels"), lab, 0.0185 * lab[2] / 200, (cx, DRY - t + 0.0014 - 0.0200 - bow - 0.0001, z0 + h - 0.0056))); f = pivoted(name, parts, piv, root)
    pts, pat = fc.bowed(x0 + 0.0060, x1 - 0.0060, DRY + 0.0008, DRY + d, bow); rr = fc.radii(pat, 0.0130)
    child(fc.shell(name + "_box", pts, h - 0.012, 0.0025, z0 + 0.003, C, rr, 0.0080, 0.0030, 3), f, piv); child(band(name + "_rim", pts, z0 + h - 0.0125, z0 + h - 0.0088, 0.0009, F, rr), f, piv)
    n = int((w - 0.05) / 0.028); child(quads(name + "_ribs", [(cx + (i - (n - 1) / 2) * 0.028, DRY + d / 2, z0 + 0.0058, 0.0016, d - 0.05) for i in range(n)], F, "z"), f, piv)
    zc = 0; ctx.col(f, (w - 0.012, d, 0.005), (0, d / 2, -h / 2 + 0.0045)); ctx.col(f, (w, 0.014, h), (0, -0.0055, zc)); ctx.col(f, (w - 0.012, 0.005, h - 0.014), (0, d - 0.002, zc)); ctx.col(f, (w - 0.008, 0.020, 0.010), (0, -0.0220, h / 2 - 0.006))
    for s in (-1, 1): ctx.col(f, (0.005, d, h - 0.014), (s * (w / 2 - 0.008), d / 2, zc))
    ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": title, "feel": "drawer_old", "part": name, "mat": "plastic"}); f["inside"] = z0 + 0.006 - piv[2]; return f

def drawers(ctx, root, M, W, C):
    pull_drawer(ctx, root, M, W, C, "crisper_l", -0.3480, -0.0060, 0.8665, 0.1400, "left crisper", (1044, 30, 200, 72), 0.30)
    pull_drawer(ctx, root, M, W, C, "crisper_r", 0.0060, 0.3480, 0.8665, 0.1400, "right crisper", (1044, 30, 200, 72), 0.30)
    pull_drawer(ctx, root, M, W, C, "deli", -0.3480, 0.3480, 0.7420, 0.1000, "deli drawer", (1044, 158, 300, 72), 0.30)
    for s, n in ((-1, "l"), (1, "r")):          # humidity sliders, 3 mm proud of their strip
        o = hl.join([hl.box("hs", (0.0140, 0.0032, 0.0080), (0, -0.0016, 0), M("fridge_cap"), None, 0.0011, 2), quads("hs", [(i * 0.0026, -0.0033, 0, 0.0007, 0.0056) for i in (-1, 0, 1)], M("fridge_slot"))], "humidity_" + n); o.parent = root; o.location = (s * 0.194 - 0.0250, SF - 0.0176, 1.050 - 0.0208)
        ctx.hs(o, {"joint": "slide", "axis": "x", "min": 0, "max": 0.050, "name": "crisper humidity", "feel": "generic", "part": "humidity_" + n})

# ------------------------------------------------------------------ ice maker, top left
def crescents(J):
    """(outer shell, cloudy core) for every shape of the settled pile: half moons with melted edges."""
    out = []
    for k, (c, h, t, _) in enumerate(J["variants"]):
        o = [(c / 2 * math.cos(math.pi * i / 9), -h * math.sin(math.pi * i / 9) ** 0.75 + 0.008) for i in range(10)]; a = hl.extrude("ice", o, t, (0, 0, -t / 2), None, None, 0.0030, 1); hl.smooth(a, 75)
        for v in a.data.vertices: v.co += Vector(noise.noise_vector(v.co * 90 + Vector((k * 7, 0, 0)))) * 0.0007
        my = 0.008 - h * 0.45; q = [(c * 0.36 * math.cos(math.pi * i / 5), (-h * math.sin(math.pi * i / 5) ** 0.75 + 0.008 - my) * 0.62 + my) for i in range(6)]; b = hl.extrude("ice_core", q, t * 0.46, (0, 0, -t * 0.23), None, None, 0); hl.smooth(b, 179); out.append((bake(a), bake(b)))
    return out

def ice_maker(ctx, root, M, W, seed):
    L, LB, Z, SL = M("fridge_liner"), M("fridge_labels"), M("fridge_zinc"), M("fridge_slot"); x0, x1, yf, yb = -0.3885, -0.2050, -0.180, 0.235; cx, w, ym = (x0 + x1) / 2, x1 - x0, (yf + yb) / 2; fx, fy = CHUTE; P = []
    P.append(hl.box("ice_top", (w, yb - yf, 0.068), (cx, ym, 1.6790), L, None, 0.007, 4)); P.append(hl.box("ice_side", (0.006, yb - yf - 0.006, 0.205), (x1 - 0.003, ym + 0.003, 1.5480), L, None, 0.002)); P.append(hl.box("ice_floor", (w, yb - yf - 0.006, 0.006), (cx, ym + 0.003, 1.4480), L, None, 0.002)); P.append(hl.box("ice_back", (w, 0.006, 0.20), (cx, yb - 0.003, 1.547), L, None, 0.001))
    # stepped underside with the outlet that meets the mouth in the door
    P.append(hl.box("ice_step", (w - 0.020, 0.150, 0.0110), (cx, yf + 0.080, 1.4402), L, None, 0.0040, 3)); P.append(loft("outlet", [rr_xy(0.0960 - a, 0.0660 - a, 0.026 - a / 2, fx, fy, z, 5) for a, z in ((0, 1.4350), (0.0012, 1.4322), (0.0040, 1.4312), (0.0080, 1.4312), (0.0100, 1.4326), (0.0130, 1.4430))], M("fridge_cap"), False, False, flip=True)); P.append(quads("outlet", [(fx, fy, 1.4344, 0.0800, 0.0500)], M("fridge_grille"), "-z"))
    P.append(quads("ice_vent", [(x1 + 0.0003, 0.06 + i * 0.011, 1.665, 0.004, 0.026) for i in range(9)], M("fridge_hole"), "x")); hl.join([bake(p) for p in P], "ice_maker").parent = root
    ctx.col(root, (w, yb - yf, 0.068), (cx, ym, 1.679)); ctx.col(root, (w, yb - yf, 0.017), (cx, ym, 1.4425)); ctx.col(root, (0.006, yb - yf, 0.2), (x1 - 0.003, ym, 1.548))
    # bucket: thick front with a finger recess, moulded tub with draft and a rolled rim, coiled auger
    z0, h, bw = 1.4525, 0.1875, w - 0.014; bx = cx - 0.003; piv = (bx, yf, z0 + h / 2); zh = 0.036
    parts = [hl.extrude("ib", hl.rounded_rect(bw + 0.004, h - 0.002, 0.0090, 5), 0.0160, (bx, yf + 0.016, z0 + h / 2), W, None, 0.0040, 3, plane="xz", holes=([(a, b + zh) for a, b in hl.rounded_rect(0.0880, 0.0180, 0.0085, 5)],)), hl.box("ib", (0.0960, 0.0016, 0.0260), (bx, yf + 0.0152, z0 + h / 2 + zh), W, None, 0), label("ib", LB, (60, 500, 330, 210), 0.044, (bx, yf - 0.0002, z0 + 0.052))]
    pts = rect(bx - bw / 2 + 0.002, bx + bw / 2 - 0.004, yf + 0.014, yf + 0.335); zt = z0 + 0.002 + h - 0.034; parts.append(fc.shell("ib", pts, h - 0.034, 0.0028, z0 + 0.002, W, 0.014, 0.010, 0.004, 4)); parts.append(hl.tube("ib", [(x, y, zt - 0.0012) for x, y in fc.poly_round(fc.poly_inset(pts, 0.0006), 0.0134, 3)], 0.0030, mat=W, n=8, closed=True))
    f0 = z0 + 0.0048; za = f0 + 0.0365; n = 66; parts.append(hl.tube("auger", [(bx - 0.001 + 0.0285 * math.cos(2 * math.pi * i / 11), yf + 0.030 + 0.044 * i / 11, za + 0.0285 * math.sin(2 * math.pi * i / 11)) for i in range(n)], 0.0030, mat=Z, n=6)); parts.append(hl.cyl("auger", 0.0300, 0.0035, (bx - 0.001, yf + 0.0245, za), Z, None, 0.0008, 28, axis="y"))
    b = pivoted("ice_bucket", parts, piv, root); ctx.hs(b, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.24, "name": "ice bucket", "feel": "drawer_old", "part": "ice_bucket", "mat": "plastic"})
    ctx.col(b, (bw, 0.33, 0.005), (0, 0.17, -h / 2 + 0.004)); ctx.col(b, (bw, 0.016, h), (0, 0.008, 0)); ctx.col(b, (bw, 0.004, h - 0.036), (0, 0.332, -0.017))
    for s in (-1, 1): ctx.col(b, (0.004, 0.33, h - 0.036), (s * (bw / 2 - 0.003), 0.17, -0.017))
    # crescent ice, settled with the physics engine (cook/tools_b/fridge_ice.mjs)
    J = json.load(open(hl.ROOT + "/assets-src/generated/b_fridge/ice_pile.json", encoding="utf-8")); K = crescents(J); o0 = Vector((bx - 0.001, yf + 0.0208, f0)); A, B = [], []; I, F = M("fridge_ice"), M("fridge_ice_core")
    for p in J["pieces"]:
        T = Matrix.Translation(o0 + Vector(p["p"])) @ Quaternion(p["q"]).to_matrix().to_4x4()
        for src, L_, m in ((K[p["v"]][0], A, I), (K[p["v"]][1], B, F)): q = hl.copy(src, linked=False, parent=None); q.data.transform(T); q.data.materials.clear(); q.data.materials.append(m); L_.append(q)
    r = random.Random(7 + seed)
    for i in range(26): s = r.uniform(0.0035, 0.0080); B.append(hl.box("chip", (s, s * r.uniform(0.5, 0.9), s * r.uniform(0.4, 0.7)), (bx + r.uniform(-0.068, 0.066), yf + 0.024 + r.random() ** 1.4 * 0.10, f0 + s * 0.3), F, None, 0, rot=(r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 90))))
    for a, c in K: hl.delete(a); hl.delete(c)
    child(hl.join([bake(q) for q in A], "ice"), b, piv); child(hl.join([bake(q) for q in B], "ice_core"), b, piv)

# ------------------------------------------------------------------ freezer drawer
def basket(name, x0, x1, y0, y1, z0, z1, t, mat, holes, rim=0.008, pitch=0.045):
    """White moulded basket: walls with real openings, ribbed floor, hollow fillets where the walls meet it, rolled rim. holes(w, h) -> outlines."""
    w, d, h = x1 - x0, y1 - y0, z1 - z0; cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2; P = []; wall = lambda a: hl.extrude(name, hl.rounded_rect(a, h, 0.006, 2), t, mat=mat, bev=0, plane="xz", holes=holes(a, h))
    for s, y in ((-1, y0 + t), (1, y1)): o = wall(w); o.location = (cx, y, cz); P.append(bake(o))
    for x in (x0 + t, x1): o = wall(d - 2 * t); o.rotation_euler[2] = RAD(90); o.location = (x - t, cy, cz); P.append(bake(o))
    P.append(hl.box(name, (w - t, d - t, 0.0030), (cx, cy, z0 + 0.0015), mat, None, 0)); n = int((w - 0.04) / pitch); P += [hl.box(name, (0.0032, d - 0.030, 0.0030), (cx + (i - (n - 1) / 2) * pitch, cy, z0 + 0.0030), mat, None, 0.0009, 1) for i in range(n)]
    f = 0.0070; q = rect(x0 + t, x1 - t, y0 + t, y1 - t); P.append(hl.sweep(name, [(x, y, z0 + 0.0029) for x, y in fc.poly_round(q, 0.010, 3)], [(0, 0), (0, f), (-f * 0.13, f * 0.5), (-f * 0.5, f * 0.13), (-f, 0)], mat=mat, closed=True))
    P.append(band(name, rect(x0, x1, y0, y1), z1 - 0.012, z1 + 0.001, rim, mat, 0.008, 3)); return P

def cols_box(ctx, f, piv, x0, x1, y0, y1, z0, z1, t=0.006):
    c = lambda s, a: ctx.col(f, s, (a[0] - piv[0], a[1] - piv[1], a[2] - piv[2])); xm, ym, zm = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    c((x1 - x0, y1 - y0, t), (xm, ym, z0 + t / 2))
    for x in (x0, x1): c((t, y1 - y0, z1 - z0), (x, ym, zm))
    for y in (y0, y1): c((x1 - x0, t, z1 - z0), (xm, y, zm))

def track(name, s, x, y0, y1, z, h, mat, deep=0.0055):
    """One member of a ball slide: rolled beads above and below a groove, open to the outside (s = side)."""
    a = h / 2; p = [(0, -a), (deep - 0.0010, -a), (deep, -a + 0.0010), (deep, -a * 0.62), (deep * 0.42, -a * 0.44), (deep * 0.42, a * 0.44), (deep, a * 0.62), (deep, a - 0.0010), (deep - 0.0010, a), (0, a)]
    return hl.sweep(name, [(x, y0, z), (x, y1, z)], p if s > 0 else [(-u, v) for u, v in reversed(p)], mat=mat, caps=True, smooth_angle=RAD(35))

def freezer(ctx, root, M, S, W, seed, decor):
    fc.front_is("drawer"); Z, K, SL = M("fridge_zinc"), M("fridge_cap"), M("fridge_slot"); piv = (0, DB, (FZ0 + FZ1) / 2); zc = piv[2]; H = FZ1 - FZ0; P = []
    P.append(hl.box("fz", (0.896, 0.002, H - 0.008), (0, DB - 0.001, zc), K, None, 0.0006)); P.append(fc.skin("fz_skin", -0.453, 0.453, FZ0, FZ1, DB - 0.0008, S, wave=0.00036, seed=5)); P.append(fc.end_cap("fz_cap", -0.453, 0.453, DB - 0.0004, FZ1 - 0.0124, 0.0120, K)); P.append(fc.end_cap("fz_cap", -0.453, 0.453, DB - 0.0004, FZ0 + 0.0004, 0.0120, K, False))
    P.append(fc.gasket("fz_gasket", -0.4380, 0.4380, FZ0 + 0.016, FZ1 - 0.016, DB, YF - 0.0011, M("fridge_gasket"), 3))
    P.append(loft("fz_pan", [rr_xz(w, h, r, 0, (GZ0 + GZ1) / 2, y) for w, h, r, y in ((0.852, 0.552, 0.030, DB + 0.0004), (0.848, 0.548, 0.028, DB + 0.003), (0.768, 0.494, 0.026, DB + 0.004), (0.760, 0.486, 0.024, DB + 0.018), (0.750, 0.476, 0.020, DB + 0.024), (0.708, 0.434, 0.016, DB + 0.024), (0.694, 0.420, 0.014, DB + 0.012))], M("fridge_liner"), flip=True))
    P += bend(*fc.bow_handle("fz_handle", (-0.351, 0.634), (0.351, 0.634), 0.048, 0.007, M("fridge_handle"), M("fridge_dark")))
    # moving members of the slides carry the bin
    y0, y1, zs = DB + 0.028, 0.142, 0.292; Y = M("fridge_white")
    for s in (-1, 1):
        P.append(track("fz_rail", s, s * 0.3705, DB + 0.0235, y1, zs, 0.0360, Z)); P.append(hl.box("fz_ball", (0.0016, 0.300, 0.0085), (s * 0.3734, -0.060, zs), Y, None, 0.0005, 1)); P.append(quads("fz_ball", [(s * 0.37435, -0.195 + i * 0.022, zs, 0.0065, 0.0065) for i in range(13)], Z, "x" if s > 0 else "-x")); P.append(quads("fz_dirt", [(s * 0.3767, -0.140, zs - 0.0142, 0.150, 0.007)], M("fridge_dust"), "x" if s > 0 else "-x"))
        P.append(hl.extrude("fz_brk", hl.rounded_rect(0.0300, 0.0700, 0.0050, 3), 0.0016, (s * 0.3570, DB + 0.0258, zs), Z, None, 0.0003, 1, plane="xz")); P += [fc.screw("fz_scr", 0.0042, (s * 0.3560, DB + 0.0258, zs + q), Z, SL, "y") for q in (-0.022, 0.022)]; P += [fc.screw("fz_scr", 0.0036, (s * 0.3728, q, zs), Z, SL, "x" if s > 0 else "-x") for q in (-0.232, 0.120)]
    slots = lambda w, h: [[(a + x, b + 0.012) for a, b in hl.rounded_rect(0.0064, 0.086, 0.0026, 1)] for n in (int((w - 0.10) / 0.022),) for x in [(i - (n - 1) / 2) * 0.022 for i in range(n)] if n < 20 or i_gap(x, 0.022)]
    P += basket("fz_bin", -0.352, 0.352, y0, y1, 0.176, 0.398, 0.0028, W, slots, 0.009)
    f = pivoted("freezer", P, piv, root); ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.385, "name": "freezer drawer", "feel": "freezer_drawer", "part": "freezer"}); ctx.col(f, (0.906, 0.072, H), (0, -0.036, 0)); cols_box(ctx, f, piv, -0.352, 0.352, y0, y1, 0.176, 0.398); child(divider(W, 0.062, y0, y1, 0.1815, 0.388), f, piv); ctx.col(f, (0.006, y1 - y0 - 0.01, 0.200), (0.062, (y0 + y1) / 2 - DB, 0.283 - zc))
    # fixed: outer slides, runners of the upper basket, vents, light
    P = []
    for s in (-1, 1): P.append(track("rail", s, s * 0.3800, YF + 0.012, 0.150, zs, 0.0410, Z, 0.0100)); P.append(hl.box("runner", (0.014, 0.42, 0.010), (s * 0.3845, -0.030, 0.572), W, None, 0.002))
    P.append(quads("fvent", [(sx * 0.12 + i * 0.024, GBACK - 0.0006, 0.545, 0.010, 0.056) for sx in (-1, 1) for i in range(-3, 4)], SL)); a, lens = led(M, 0.140, 0.030, (0, -0.180, GZ1)); P.append(a); hl.join([bake(p) for p in P], "freezer_in").parent = root; lens.name = "lens_f"; lens.parent = root; ctx.hs(lens, {"part": "lens_f", "group": "fridge_f"})
    bz0, bz1, by0, by1 = 0.4420, 0.5880, -0.236, 0.140; piv2 = (0, by0, (bz0 + bz1) / 2); hw = 0.3625
    row = lambda w, h: [[(a + x, b + 0.010) for a, b in hl.rounded_rect(0.0040, 0.0140, 0.0017, 1)] for n in (int((w - 0.05) / 0.020),) for x in [(i - (n - 1) / 2) * 0.020 for i in range(n)]]
    B = basket("fb", -hw, hw, by0 + 0.006, by1, bz0, bz1, 0.0026, W, row, 0.010); B.append(hl.box("fb", (0.744, 0.012, 0.062), (0, by0 + 0.004, bz1 - 0.020), W, None, 0.0050, 4)); B.append(fc.pull_lip("fb", -0.180, 0.180, by0 - 0.0010, bz1 + 0.0100, 0.0, W, 0.018, 0.012)); B += [hl.box("fb", (0.0085, 0.300, 0.0050), (s * 0.3758, -0.040, 0.5798), W, None, 0.0012) for s in (-1, 1)]
    b = pivoted("freezer_basket", B, piv2, root); ctx.hs(b, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.36, "name": "freezer basket", "feel": "drawer_old", "part": "freezer_basket", "mat": "plastic"}); cols_box(ctx, b, piv2, -hw, hw, by0 + 0.004, by1, bz0, bz1); child(divider(W, -0.080, by0 + 0.006, by1, bz0 + 0.0050, bz1 - 0.004), b, piv2)
    ctx.fx("light_freezer", {"part": "light_freezer", "light": {"group": "fridge_f", "type": "rect", "size": [0.30, 0.04], "watts": 3, "kelvin": 5600}}, (0, -0.180, GZ1 - 0.008), root)
    if decor:
        D = [fc.letter("ltr", ch, x, z, M("fridge_letters"), a, cell=c) for ch, x, z, a, c in (("N", 0.128, 0.470, 7, 0), ("O", 0.170, 0.478, 0, 7), ("R", 0.209, 0.466, -9, 1), ("A", 0.252, 0.474, 5, 2), ("M", 0.150, 0.385, -6, 3), ("A", 0.196, 0.392, 11, 4), ("X", 0.236, 0.380, -4, 5), ("S", 0.330, 0.436, 24, 8), ("7", 0.052, 0.418, -17, 9), ("E", 0.302, 0.330, 78, 6), ("3", 0.092, 0.322, 9, 10))]
        child(hl.join(D, "letters"), f, piv)
    A = M("fridge_smudge"); child(hl.join([fc.film("marks", A, x, z, 0.17, 0.17, uv, turn=t) for x, z, uv, t in ((-0.170, 0.560, (0.5, 0.5, 1, 1), 6), (0.030, 0.585, (0, 0.5, 0.5, 1), -4), (0.300, 0.545, (0, 0.5, 0.5, 1), 176))], "marks_fz"), f, piv); fc.front_is("doors")

def i_gap(x, p): return int(abs(x) / p + 0.5) % 8 != 7
def divider(W, x, y0, y1, z0, z1):
    """Loose partition: a plate with a rounded grip on top that hooks over both rims."""
    ym, d = (y0 + y1) / 2, y1 - y0; return hl.join([hl.box("divider", (0.0030, d - 0.008, z1 - z0), (x, ym, (z0 + z1) / 2), W, None, 0.0010, 1), hl.box("divider", (0.0110, d + 0.004, 0.0090), (x, ym, z1 + 0.0030), W, None, 0.0032, 3), hl.box("divider", (0.0100, d - 0.016, 0.0030), (x, ym, z0 + 0.0014), W, None, 0.0010, 1)], "divider")
