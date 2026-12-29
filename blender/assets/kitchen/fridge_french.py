"""36 inch French-door refrigerator, stainless, with ice and water dispenser and a full interior. Front faces -Y.
Origin: floor, centre of the footprint without handles. Case back at local y +0.35, case front -0.265, door fronts -0.345 at the edges and -0.357 in the middle, handles to -0.42.
Parts (hs.part, see cook/lanes/B/INTERFACE.md): door_l, door_r, freezer, mullion, crisper_l, crisper_r, deli, dairy_lid, ice_bucket, freezer_basket, humidity_l/_r, light_*, dispenser_*.
Light groups: fridge_l (fresh food), fridge_f (freezer), fridge_d (dispenser).
decor=False leaves the drawings, notes and magnets off the doors. Helpers and all dimensions: fridge_common.py, everything behind the doors: fridge_inside.py, food: fridge_item.py.
"""
import sys, math, random, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import fridge_common as fc, fridge_inside as fi
from fridge_common import (YB, YF, DB, DZ0, DZ1, CZ0, CZ1, GZ0, GZ1, LW, CBACK, GBACK, PIV_Y, DX, DW, DOZ0, DOZ1, CHUTE, DF,
                           front_y, bend, bake, pivoted, child, loft, rr_xz, rr_xy, tub, band, rect, quads, picture, label)
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "fridge_french", "size": [0.908, 0.769, 1.786], "room": "f1_kitchen"}
RAD = math.radians

@lean.tight(0.0003, 0.25, skip=("letters",), over=700)
def build(ctx, seed=0, decor=True):
    M = ctx.mat; root = ctx.root("fridge_french"); S, W, G, C = M("fridge_steel"), M("fridge_white"), M("fridge_glass"), M("fridge_clear"); ctx.hs(root, {"behavior": "fridge", "name": "refrigerator"}); fc.front_is("doors")
    case(ctx, root, M); fi.interior(ctx, root, M, W, G); fi.drawers(ctx, root, M, W, C); fi.ice_maker(ctx, root, M, W, seed); fi.freezer(ctx, root, M, S, W, seed, decor)
    door_left(ctx, root, M, S, W, C, decor); door_right(ctx, root, M, S, W, C, decor); return root

# ------------------------------------------------------------------ cabinet
def case(ctx, root, M):
    K, D, L, GR, Z, DU, CP = M("fridge_case"), M("fridge_dark"), M("fridge_liner"), M("fridge_grille"), M("fridge_zinc"), M("fridge_dust"), M("fridge_cap"); P = []
    for s in (-1, 1): P.append(hl.box("case", (0.003, YB - YF - 0.001, 1.727), (s * 0.4505, (YB + YF) / 2 + 0.0005, 0.8935), K, None, 0.0008, seed=s + 2))
    P.append(hl.box("case", (0.898, YB - YF - 0.001, 0.003), (0, (YB + YF) / 2 + 0.0005, 1.7555), K, None, 0.0008, seed=4)); P.append(hl.box("case", (0.898, 0.012, 1.60), (0, YB - 0.007, 0.955), K, None, 0.001, seed=5)); P.append(hl.box("case", (0.898, YB - YF - 0.04, 0.012), (0, (YB + YF) / 2 + 0.017, 0.036), D, None, 0.001))
    # painted front frame with the two openings, seen when a door is open
    hole = lambda w, z0, z1, r: [(a, b + (z0 + z1) / 2) for a, b in hl.rounded_rect(w, z1 - z0, r, 5)]
    P.append(hl.extrude("case", rect(-0.452, 0.452, 0.094, 1.757), 0.012, (0, YF + 0.012, 0), K, None, 0.0008, 2, plane="xz", holes=(hole(LW * 2 + 0.024, CZ0 - 0.012, CZ1 + 0.012, 0.034), hole(LW * 2 + 0.024, GZ0 - 0.012, GZ1 + 0.012, 0.034))))
    for z0, z1, yb in ((CZ0, CZ1, CBACK), (GZ0, GZ1, GBACK)):
        w, h, zc = LW * 2, z1 - z0, (z0 + z1) / 2; R = []
        for g, y, r in ((0.028, YF + 0.0012, 0.037), (0.026, YF - 0.0010, 0.036), (0.012, YF - 0.0010, 0.031), (0.004, YF + 0.0015, 0.027), (0, YF + 0.007, 0.025), (0, yb - 0.024, 0.025), (-0.007, yb - 0.010, 0.024), (-0.020, yb - 0.002, 0.018), (-0.036, yb, 0.012)): R.append(rr_xz(w + g, h + g, r, 0, zc, y, 6))
        P.append(loft("liner", R, L))
    # toe grille: level slats 4 mm thick at 9 mm pitch, dark behind them, dust on their upper faces and on the floor
    P.append(hl.box("grille", (0.812, 0.004, 0.074), (0, YF + 0.034, 0.053), M("fridge_hole2"), None, 0))
    for i in range(8): z = 0.0185 + i * 0.0092; P.append(hl.box("grille", (0.812, 0.0115, 0.0040), (0, YF + 0.0080, z), GR, None, 0.0010, 1)); P.append(picture("gdust", 0.806, 0.0105, DU, (0, YF + 0.0078, z + 0.0021), (0, 0.55 - i * 0.04, 2.0, 0.65 - i * 0.04), "z"))
    for x in (-0.27, 0, 0.27): P.append(hl.box("grille", (0.004, 0.012, 0.072), (x, YF + 0.017, 0.052), GR, None, 0.0006))
    P.append(picture("fdust", 0.880, 0.060, DU, (0, YF + 0.004, 0.0006), (0.1, 0, 2.3, 0.6), "z"))
    for s in (-1, 1):          # folded brackets with a levelling leg and a roller in them
        x = s * 0.4290
        P.append(hl.box("brk", (0.0460, 0.0600, 0.0020), (x, YF + 0.022, 0.0920), Z, None, 0.0005, 1))
        for q in (-1, 1): P.append(hl.extrude("brk", fc.poly_round([(YF - 0.006, 0.0920), (YF - 0.006, 0.0500), (YF + 0.012, 0.0180), (YF + 0.050, 0.0180), (YF + 0.050, 0.0920)][::1], [0, 0.012, 0.010, 0.006, 0], 3), 0.0020, (x + q * 0.0220 - 0.0010, 0, 0), Z, None, 0.0004, 1, plane="yz"))
        P.append(hl.cyl("leg", 0.0052, 0.0800, (x - s * 0.006, YF + 0.0060, 0.0100), Z, None, 0.0006, 14)); P.append(hl.cyl("leg", 0.0105, 0.0070, (x - s * 0.006, YF + 0.0060, 0.0800), Z, None, 0.0010, 6)); P.append(hl.lathe("leg", [(0, 0), (0.0150, 0), (0.0162, 0.0018), (0.0150, 0.0070), (0.0090, 0.0110), (0, 0.0110)], (x - s * 0.006, YF + 0.0060, 0.0002), D, None, 22)); P.append(hl.cyl("wheel", 0.0185, 0.0180, (x - 0.009 + s * 0.004, YF + 0.0360, 0.0187), GR, None, 0.0030, 20, axis="x"))
        P.append(hl.cyl("wheel", 0.021, 0.022, (s * 0.40 - 0.011, YB - 0.05, 0.021), D, None, 0.002, 20, axis="x"))
        # hinge cover on top: 1 mm above the case on a dark seat, screw in a recess, cable to the case
        pts = fc.poly_round([(s * 0.448, -0.326), (s * 0.448, -0.150), (s * 0.372, -0.150), (s * 0.372, -0.215), (s * 0.404, -0.326)][::s], 0.012, 4); hx, hy = s * 0.4100, -0.1850
        P.append(hl.extrude("hinge", pts, 0.0175, (0, 0, 1.7670), CP, None, 0.0020, 3, holes=([(hx + a, hy + b) for a, b in hl.circle(0.0062, 18)],))); P.append(hl.box("hinge", (0.0700, 0.0900, 0.0080), (s * 0.4100, -0.2030, 1.7620), CP, None, 0.0015)); P.append(hl.box("hinge", (0.0640, 0.0840, 0.0030), (s * 0.4100, -0.2030, 1.7575), D, None, 0))
        P.append(hl.cyl("hinge", 0.0066, 0.0120, (hx, hy, 1.7668), CP, None, 0, 18)); P.append(fc.screw("hscrew", 0.0040, (hx, hy, 1.7788), Z, M("fridge_slot"), "z")); P.append(hl.tube("cable", [(s * 0.392, -0.153, 1.7715), (s * 0.390, -0.136, 1.7705), (s * 0.384, -0.120, 1.7630), (s * 0.380, -0.110, 1.7560)], 0.0026, mat=D, n=8, fillet=0.010)); P.append(hl.cyl("cable", 0.0055, 0.0030, (s * 0.3805, -0.111, 1.7568), GR, None, 0.0010, 14))
        P.append(picture("hdust", 0.034, 0.140, DU, (s * 0.4270, -0.235, 1.78475), (0.2, 0.1, 0.3, 0.9), "z")); P.append(hl.box("hinge2", (0.050, 0.066, 0.0030), (s * 0.426, -0.291, 0.7015), Z, None, 0.0006)); P.append(hl.cyl("pin", 0.005, 0.0085, (s * 0.437, PIV_Y, 0.6975), Z, None, 0.0006, 16))
    P.append(picture("cdust", 0.880, 0.420, DU, (0, 0.100, 1.7573), (0, 0, 2.2, 1), "z"))
    # back: compressor cover with louvres, water line, power cord
    P.append(hl.box("rear", (0.84, 0.004, 0.24), (0, YB + 0.001, 0.17), D, None, 0.001)); P.append(quads("rear", [(-0.28 + i * 0.022, YB + 0.0032, 0.17, 0.006, 0.12) for i in range(12)], M("fridge_slot"), "y"))
    P.append(hl.tube("line", [(0.30, YB + 0.008, 0.10), (0.30, YB + 0.012, 0.75), (0.24, YB + 0.012, 0.95), (0.24, YB + 0.010, 1.70)], 0.0032, mat=M("fridge_white"), n=8, fillet=0.05)); P.append(hl.tube("cord", [(-0.33, YB + 0.004, 0.12), (-0.33, YB + 0.020, 0.10), (-0.36, YB + 0.022, 0.012), (-0.10, YB + 0.022, 0.008)], 0.0042, mat=D, n=8, fillet=0.03))
    hl.join([bake(p) for p in P], "case").parent = root
    T = 0.06; ym, yl = (YB + YF) / 2, YB - YF
    for s in (-1, 1): ctx.col(root, (T, yl, 1.757), (s * (LW + T / 2), ym, 0.8785))
    for z0, z1 in ((0.02, GZ0), (GZ1, CZ0), (CZ1, 1.757)): ctx.col(root, (LW * 2, yl, z1 - z0), (0, ym, (z0 + z1) / 2))
    ctx.col(root, (LW * 2, YB - GBACK, GZ1 - GZ0), (0, (YB + GBACK) / 2, (GZ0 + GZ1) / 2)); ctx.col(root, (LW * 2, YB - CBACK, CZ1 - CZ0), (0, (YB + CBACK) / 2, (CZ0 + CZ1) / 2))

# ------------------------------------------------------------------ doors
def door_shell(ctx, M, S, side, hole=None):
    """Steel skin, end caps, seal and the white inner pan of one door. side -1 left, 1 right. Returns parts in root coordinates."""
    x0, x1 = (-0.453, -0.0028) if side < 0 else (0.0028, 0.453); xm, w = (x0 + x1) / 2, x1 - x0; K = M("fridge_cap"); zc = (DZ0 + DZ1) / 2; P = []
    hl_ = ([(DX - DW / 2 + 0.002 - xm, 1.004 - zc), (DX + DW / 2 - 0.002 - xm, 1.004 - zc), (DX + DW / 2 - 0.002 - xm, 1.30 - zc), (DX - DW / 2 + 0.002 - xm, 1.30 - zc)],) if hole else ()
    P.append(hl.extrude("back", rect(-w / 2 + 0.004, w / 2 - 0.004, -(DZ1 - DZ0) / 2 + 0.004, (DZ1 - DZ0) / 2 - 0.004), 0.002, (xm, DB, zc), K, None, 0.0005, 1, plane="xz", holes=hl_)); P.append(fc.skin("skin", x0, x1, DZ0, DZ1, DB - 0.0008, S, hole=hole, wave=0.00036, seed=2 + side))
    P.append(fc.end_cap("cap", x0, x1, DB - 0.0004, DZ1 - 0.0124, 0.0120, K)); P.append(fc.end_cap("cap", x0, x1, DB - 0.0004, DZ0 + 0.0004, 0.0120, K, False)); P.append(fc.gasket("gasket", x0 + 0.0125, x1 - 0.0105, DZ0 + 0.0125, DZ1 - 0.0125, DB, YF - 0.0011, M("fridge_gasket"), 5 + side))
    cx = side * 0.2130; h, z = 0.966, 1.2285
    P.append(loft("pan", [rr_xz(a, b, r, cx, z, y, 6) for a, b, r, y in ((0.3990, 0.9950, 0.034, DB + 0.0004), (0.3950, 0.9910, 0.032, DB + 0.0030), (0.3480, h, 0.030, DB + 0.0045), (0.3420, h - 0.006, 0.028, DB + 0.0120), (0.3360, h - 0.012, 0.025, DB + 0.0300), (0.3300, h - 0.018, 0.022, DB + 0.0350), (0.3220, h - 0.026, 0.020, DB + 0.0360), (0.3140, h - 0.034, 0.018, DB + 0.0330), (0.3080, h - 0.040, 0.016, DB + 0.0120), (0.3020, h - 0.046, 0.014, DB + 0.0060), (0.2940, h - 0.054, 0.012, DB + 0.0045))], M("fridge_liner"), flip=True, cap1=not hole))
    if hole: P.append(hl.extrude("pan_floor", hl.rounded_rect(0.2950, h - 0.053, 0.012, 6), 0.0015, (cx, DB + 0.0045, z), M("fridge_liner"), None, 0, plane="xz", holes=([(DX - DW / 2 - cx, 1.006 - z), (DX + DW / 2 - cx, 1.006 - z), (DX + DW / 2 - cx, 1.275 - z), (DX - DW / 2 - cx, 1.275 - z)],)))
    hx = side * 0.0470; P += bend(*fc.bow_handle("handle", (hx, 0.815), (hx, 1.641), 0.048, 0.007, M("fridge_handle"), M("fridge_dark"), side=-side)); return P

def bin_(M, W, C, cx, z, d, h):
    """Door bin: clear moulded tray with sweeping corners in a white hoop, hung with two hooks over ribs of the door. The corner on the hinge side is cut further, so the drawers pass it."""
    hw, y0, t = 0.1490, DB + 0.0052, 0.0028; side = 1 if cx > 0 else -1; c = 0.060; F, B = M("fridge_frost"), M("fridge_bin")
    P0 = [(-hw, y0), (hw, y0), (hw, y0 + d - c), (hw - c * 0.8, y0 + d), (-hw, y0 + d)]; r = [0.004, 0.004, 0.085, 0.085, 0.032]
    if side < 0: P0 = [(-x, y) for x, y in reversed(P0)]; r = r[::-1]
    pts = [(cx + x, y) for x, y in P0]; zt = z + h
    P = [fc.shell("bin", pts, h, t, z, B, r, 0.0100, 0.0040, 4), fc.hoop("bin_hoop", pts, zt - 0.0215, zt + 0.0020, 0.0032, 0.0048, W, r)]
    for s in (-1, 1):          # hook over a moulded rib
        x = cx + s * (hw - 0.0040); P.append(hl.extrude("bin_hook", fc.poly_round([(y0 + 0.0005, zt + 0.0060), (y0 + 0.0005, zt - 0.0060), (y0 + 0.0165, zt - 0.0060), (y0 + 0.0165, zt - 0.0420), (y0 + 0.0245, zt - 0.0420), (y0 + 0.0245, zt - 0.0020), (y0 + 0.0165, zt + 0.0060)], [0.0015, 0.0015, 0.0040, 0.0030, 0.0030, 0.0080, 0.0080], 3), 0.0085, (x - 0.00425, 0, 0), W, None, 0.0012, 1, plane="yz")); P.append(hl.box("bin_rib", (0.0110, 0.0140, 0.0260), (cx + s * (hw + 0.0015), y0 + 0.0072, zt - 0.0195), M("fridge_liner"), None, 0.0030, 2))
    P.append(quads("bin_ribs", [(cx + i * 0.030, y0 + d / 2, z + 0.0031, 0.0016, d * 0.62) for i in range(-3, 4)], F, "z")); return P, pts

def bin_cols(ctx, f, piv, cx, z, d, h):
    c = lambda s, a, rot=(0, 0, 0): ctx.col(f, s, (a[0] - piv[0], a[1] - piv[1], a[2] - piv[2]), rot); y0 = DB + 0.004; k = 1 if cx > 0 else -1; q = 0 if h < 0.05 else 0.060     # q: cut corner on the hinge side (not the dairy box)
    c((0.298, d - q, 0.005), (cx, y0 + (d - q) / 2, z + 0.0025)); c((0.298 - q * 0.8, 0.005, h), (cx - k * q * 0.4, y0 + d - 0.002, z + h / 2))
    for s in (-1, 1): e = d - (q if s == k else 0); c((0.005, e, h), (cx + s * 0.1475, y0 + e / 2, z + h / 2))
    if q: c((0.298 - q * 0.8, q, 0.005), (cx - k * q * 0.4, y0 + d - q / 2, z + 0.0025)); c((0.005, q * 1.28, h), (cx + k * (0.1475 - q * 0.4), y0 + d - q / 2, z + h / 2), (0, 0, k * math.degrees(math.atan(0.8))))

def hang_bins(ctx, f, piv, M, W, C, cx, L, name):
    parts = [q for z, d, h in L for q in bin_(M, W, C, cx, z, d, h)[0]]; child(hl.join([bake(q) for q in parts], name), f, piv)
    for z, d, h in L: bin_cols(ctx, f, piv, cx, z, d, h)

def door_right(ctx, root, M, S, W, C, decor):
    piv = (0.437, PIV_Y, (DZ0 + DZ1) / 2); cx = 0.2130; P = door_shell(ctx, M, S, 1); P.append(badge(M)); A = M("fridge_smudge")
    # dairy compartment: white body, cheeks and shelf
    y0 = DB + 0.0052; zd, d = 1.5560, 0.104; prof = [(y0, 0), (y0 + d - 0.006, 0), (y0 + d, 0.006), (y0 + d - 0.004, 0.050), (y0 + d - 0.026, 0.098), (y0 + 0.052, 0.126), (y0, 0.132)]
    for s in (-1, 1): P.append(hl.extrude("dairy", [(a, zd + b) for a, b in prof], 0.0045, (cx + s * 0.1475 - 0.00225, 0, 0), W, None, 0.0014, 2, plane="yz")); P.append(hl.cyl("pin", 0.0050, 0.0034, (cx + s * 0.1436 - 0.0017, y0 + 0.050, zd + 0.1275), W, None, 0.0008, 16, axis="x"))
    P.append(tub("dairy", rect(cx - 0.1452, cx + 0.1452, y0, y0 + d - 0.004), 0.030, 0.0028, zd - 0.001, W, 0.006, 0.003, 0.001)); P.append(hl.box("dairy", (0.291, 0.046, 0.0045), (cx, y0 + 0.023, zd + 0.1290), W, None, 0.0015)); P.append(label("lbl", M("fridge_labels"), (1044, 286, 150, 72), 0.0150, (cx, y0 + d - 0.0036, zd + 0.0140), "y"))
    f = pivoted("door_r", P, piv, root); ctx.hs(f, {"joint": "hinge", "axis": "z", "min": 0, "max": 116, "name": "right fridge door", "feel": "fridge_door", "part": "door_r"})
    # clear lid of the dairy box, 2.5 mm thick, turns on two pins at its upper back edge
    hp = (cx, y0 + 0.050, zd + 0.1275); arc = [(y0 + 0.052, zd + 0.1326), (y0 + 0.062, zd + 0.1312), (y0 + 0.082, zd + 0.1160), (y0 + 0.0985, zd + 0.0900), (y0 + 0.1050, zd + 0.0620), (y0 + 0.1065, zd + 0.0310)]; fine = hl.catmull(arc, 4); pts = [(a, b) for a, b in fine] + [(a - 0.0025 * n[0], b - 0.0025 * n[1]) for (a, b), n in reversed(list(zip(fine, normals2(fine))))]
    L = [hl.extrude("lid", pts, 0.2820, (cx - 0.1410, 0, 0), M("fridge_lid"), None, 0.0008, 2, plane="yz"), hl.box("lid_lip", (0.1300, 0.0115, 0.0040), (cx, y0 + 0.1105, zd + 0.0330), M("fridge_frost"), None, 0.0015, 3)] + [hl.cyl("lid_pin", 0.0025, 0.0060, (cx + s * 0.1405 - 0.0030, y0 + 0.050, zd + 0.1275), M("fridge_frost"), None, 0.0006, 12, axis="x") for s in (-1, 1)] + [hl.box("lid_ear", (0.0030, 0.0110, 0.0100), (cx + s * 0.1390, y0 + 0.0525, zd + 0.1285), M("fridge_frost"), None, 0.0012, 2) for s in (-1, 1)]
    lid = pivoted("dairy_lid", L, hp, None); child(lid, f, piv); ctx.hs(lid, {"joint": "hinge", "axis": "x", "min": 0, "max": 78, "name": "dairy lid", "feel": "lid", "part": "dairy_lid", "mat": "plastic"}); ctx.col(lid, (0.287, 0.060, 0.004), (0, 0.032, -0.030), (-58, 0, 0))
    hang_bins(ctx, f, piv, M, W, C, cx, ((0.7750, 0.122, 0.112), (1.0460, 0.100, 0.086), (1.3000, 0.088, 0.074)), "bins_r")
    child(picture("crumbs", 0.090, 0.090, M("fridge_crumbs"), (cx - 0.060, y0 + 0.049, 1.0494), face="z"), f, piv)          # crumbs and a dried drip in the middle bin
    bin_cols(ctx, f, piv, cx, zd, d, 0.030); ctx.col(f, (0.450, 0.074, DZ1 - DZ0), (0.228 - piv[0], (DB + DF) / 2 - 0.004 - piv[1], 0))
    child(hl.join([fc.film("marks", A, x, z, 0.150, 0.150, uv, turn=t) for x, z, uv, t in ((0.105, 1.150, (0, 0.5, 0.5, 1), 90), (0.112, 0.985, (0.5, 0.5, 1, 1), 14))], "marks_r"), f, piv)
    if decor:
        D, B = [], M("fridge_paper"); mg = lambda x, z, m, y=0.0014, **k: D.append(fc.magnet("mag", x, z, M(m), y=y, **k)); L1 = 0.0011
        D.append(fc.paper("art_dino", M("fridge_art_dino"), B, 0.184, 0.2392, 0.1830, 1.2800, 3.4, lift=0.0006, curl=(0.013, 0.009, 0, 0), bow=0.004)); mg(0.1870, 1.3740, "fridge_mag_yellow", 0.0010)
        D.append(fc.paper("art_house", M("fridge_art_house"), B, 0.290, 0.2175, 0.2580, 1.4980, -2.3, lift=L1, curl=(0.004, 0.014, 0.0012, 0.0020), bow=0.003)); mg(0.1440, 1.5890, "fridge_mag_red", 0.0019); mg(0.3720, 1.5810, "fridge_mag_blue", 0.0016)
        D.append(fc.paper("menu", M("fridge_menu"), B, 0.140, 0.2160, 0.3680, 1.1880, -1.4, lift=0.0006, curl=(0, 0.011, 0, 0), bow=0.0016, nx=8)); D.append(fc.paper("pizza", M("fridge_mag_pizza"), M("fridge_mag_ferrite"), 0.0890, 0.0510, 0.3710, 1.2790, -4.6, lift=0.0014, thick=0.0008, nx=5, ny=3))
        D.append(fc.paper("photo_old", M("fridge_photo_old"), B, 0.0890, 0.0640, 0.2780, 1.0900, 5.2, lift=0.0027, curl=(0.006, 0.005, 0, 0.002), bow=0.002, thick=0.0003, nx=8, ny=6)); mg(0.2830, 1.1110, "fridge_mag_green", 0.0033, r=0.0104)
        child(hl.join(D, "decor_r"), f, piv)

def normals2(P):
    """Left-hand normals along a 2D line."""
    out = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy); out.append((-dy / n, dx / n))
    return out

def badge(M):
    """Cast letters 100 mm wide, 1.4 mm proud, polished edge."""
    o = fc.glyphs("badge", "Halvorn", 0.0190, 0.0014, 0.0003, M("fridge_badge"), spacing=1.18); w = max(v.co.x for v in o.data.vertices) * 2; k = 0.100 / w
    for v in o.data.vertices: v.co.x *= k; v.co.z *= k
    return fc.on_front(o, 0.3780, 1.7240, 0.0002)

# ------------------------------------------------------------------ dispenser
def dispenser(ctx, M, S):
    """Everything that sits in the opening of the left door. Built flat, then bent. Returns (static parts, [(kind, object)])."""
    K, Q, T, KY, SL, P = M("fridge_cavity"), M("fridge_grille"), M("fridge_trim"), M("fridge_key"), M("fridge_slot"), []; x, w = DX, DW; pic = lambda *a, **k: picture(*a, **k)
    fr = [(x + a, 0, (DOZ0 + DOZ1) / 2 + b) for a, b in hl.rounded_rect(w, DOZ1 - DOZ0, 0.0090, 6)]
    P.append(hl.sweep("bezel", fr, [(-0.0030, -0.004), (0.0030, -0.004), (0.0030, 0.0008), (0.0020, 0.0018), (-0.0020, 0.0018), (-0.0030, 0.0008)], mat=T, closed=True, up=(0, -1, 0)))
    P.append(hl.extrude("glass", hl.rounded_rect(w - 0.0070, 0.1330, 0.0070, 5), 0.0040, (x, 0.0030, 1.3545), M("fridge_panel"), None, 0.0008, 2, plane="xz")); P.append(hl.box("strip", (w - 0.0065, 0.0110, 0.0245), (x, 0.0055, 1.2742), M("fridge_hole2"), None, 0.0006, 1))
    P.append(loft("cavity", [rr_xz(a, b, r, x, 1.1365, y, 6) for a, b, r, y in ((w - 0.0050, 0.2510, 0.0075, 0.0000), (w - 0.0050, 0.2510, 0.0075, 0.0220), (w - 0.0110, 0.2470, 0.0160, 0.0600), (w - 0.0220, 0.2370, 0.0260, 0.0850), (w - 0.0400, 0.2200, 0.0300, 0.0970), (w - 0.0640, 0.1960, 0.0280, 0.1015), (w - 0.0800, 0.1800, 0.0240, 0.1030))], K, angle=RAD(75)))
    # drip tray: dark pan under a grille of 3 mm slats, shaped sill in front
    P.append(hl.box("tray", (w - 0.0240, 0.0560, 0.0012), (x, 0.0360, 1.0160), M("fridge_hole2"), None, 0)); P += [hl.box("tray", (w - 0.0300, 0.0030, 0.0040), (x, 0.0135 + i * 0.0060, 1.0184), Q, None, 0.0006, 1) for i in range(9)]; P += [hl.box("tray", (0.0040, 0.0560, 0.0046), (x + s * (w / 2 - 0.0130), 0.0370, 1.0183), Q, None, 0.0008, 1) for s in (-1, 1)] + [hl.box("tray", (0.0030, 0.0520, 0.0036), (x + s * 0.0300, 0.0370, 1.0176), Q, None, 0.0004, 1) for s in (-1, 1)]
    P.append(hl.sweep("sill", [(x - w / 2 + 0.0036, 0.0050, 1.0140), (x + w / 2 - 0.0036, 0.0050, 1.0140)], [(0.0060, -0.0030), (0.0060, 0.0022), (0.0048, 0.0048), (0.0020, 0.0064), (-0.0035, 0.0064), (-0.0050, 0.0050), (-0.0050, -0.0030)], mat=T, up=(0, 0, 1)))
    # ice chute, water outlet in its collar, lamp
    ch = [rr_xy(a, b, r, x, 0.0560, z, 5) for a, b, r, z in ((0.0880, 0.0620, 0.0200, 1.2620), (0.0860, 0.0600, 0.0200, 1.2440), (0.0600, 0.0500, 0.0180, 1.2140), (0.0590, 0.0490, 0.0175, 1.2098), (0.0575, 0.0475, 0.0170, 1.2090), (0.0545, 0.0445, 0.0160, 1.2090), (0.0530, 0.0430, 0.0155, 1.2100), (0.0540, 0.0440, 0.0160, 1.2300), (0.0600, 0.0480, 0.0160, 1.2560))]; P.append(loft("chute", ch, Q, flip=True))
    P.append(hl.lathe("nozzle", [(0.0098, 0.0480), (0.0098, 0.0200), (0.0092, 0.0184), (0.0078, 0.0180), (0.0066, 0.0186), (0.0062, 0.0300)], (x, 0.0190, 1.2140), M("fridge_cap"), None, 24)); P.append(hl.lathe("nozzle", [(0.0026, 0.0200), (0.0030, 0.0030), (0.0033, 0.0025), (0.0044, 0.0026), (0.0053, 0.0044), (0.0055, 0.0070), (0.0055, 0.0230)], (x, 0.0190, 1.2140), M("fridge_nozzle"), None, 20))
    lz, ly = 1.2608, 0.0350; P.append(loft("lamp", [rr_xy(0.0440 + a, 0.0095 + a, 0.0030 + a / 3, x, ly - 0.0020, lz + dz, 3) for a, dz in ((0.0040, 0.0008), (0.0034, -0.0018), (0.0020, -0.0026), (0, -0.0026), (-0.0010, -0.0016), (-0.0010, 0.0004))], M("fridge_cap"), False, False, flip=True))
    P.append(hl.box("bracket", (0.0560, 0.0120, 0.0140), (x, 0.0940, 1.2070), Q, None, 0.0030, 3))
    WS = M("fridge_water"); P.append(pic("spots", 0.1180, 0.1720, WS, (x, 0.1022, 1.1420), (0.02, 0.05, 0.98, 0.78))); P.append(pic("spots", 0.1500, 0.0500, WS, (x, 0.0375, 1.0207), (0, 0.02, 1, 0.24), "z")); P = bend(*P)
    dot = bend(hl.cyl("dot", 0.0011, 0.0006, (x - 0.0700, -0.0009, 1.2925), M("fridge_led_dot"), None, 0, 12, axis="y"))[0]; lens = bend(pic("lens_d", 0.0430, 0.0088, M("fridge_led"), (x, ly - 0.0020, lz - 0.0012), face="-z"))[0]
    disp = pic("dispenser_display", 0.1920, 0.1920 * 854 / 1414, M("fridge_display"), (x, -0.0013, 1.3560)); bend(disp); parts = [("display", disp), ("dot", dot), ("lens", lens)]
    for i, n in enumerate(("water", "cubed", "crushed", "light")):          # keys in one line, 1 mm apart, 0.8 mm proud
        bx = x + (i - 1.5) * 0.0485; b = hl.box("btn", (0.0475, 0.0060, 0.0190), (bx, 0.0022, 1.2742), KY, None, 0.0005, 2); t = pic("btn", 0.0430, 0.01536, M("fridge_keys"), (bx + 0.0006, -0.0009, 1.2742), (0, 0.75 - i * 0.25, 1, 1 - i * 0.25)); parts.append((n, hl.join(bend(b, t), "dispenser_btn_" + n)))
    # paddle: broad bevelled plate, leaning 9 degrees, bright lower end, gap under its hinge
    pad = hl.extrude("paddle", hl.rounded_rect(0.0480, 0.1000, 0.0060, 4), 0.0070, (0, 0.0035, 0), Q, None, 0.0015, 2, plane="xz"); end = hl.extrude("paddle", hl.rounded_rect(0.0440, 0.0400, 0.0045, 4), 0.0016, (0, -0.0034, -0.0270), T, None, 0.0007, 2, plane="xz"); rib = [hl.box("paddle", (0.0300, 0.0014, 0.0014), (0, -0.0038, 0.016 + i * 0.006), Q, None, 0.0005, 1) for i in range(4)]
    pad = hl.join([bake(q) for q in [pad, end, *rib]], "paddle"); pad.data.transform(hl.Matrix.Translation((x, 0.0800, 1.1480)) @ hl.Matrix.Rotation(RAD(-9), 4, "X")); parts.append(("paddle", bend(pad)[0])); pad.name = "dispenser_paddle"
    return P, parts

def door_left(ctx, root, M, S, W, C, decor):
    piv = (-0.437, PIV_Y, (DZ0 + DZ1) / 2); cx = -0.2130; L = M("fridge_liner"); P = door_shell(ctx, M, S, -1, hole=(DX - DW / 2 + 0.0015, DX + DW / 2 - 0.0015, DOZ0 + 0.0015, DOZ1 - 0.0015)); stat, mov = dispenser(ctx, M, S); P += stat
    # housing of the dispenser on the inside: flat faces with 10 mm edges, screwed cover, oval mouth for the ice on top
    y0 = DB + 0.0040; bx, bw = -0.2500, 0.2360; fx, fy = CHUTE; side = hl.fillet_path([(0, 0.004, 0.9860), (0, 0.048, 0.9900), (0, 0.054, 1.2620), (0, 0.166, 1.3520), (0, 0.168, 1.4240), (0, 0.120, 1.4245)], 0.011, 4)
    def ring(w, d, r, z, n=9): return [(bx - w / 2 + w * i / n, y0, z) for i in range(n + 1)] + fc.rd_xy(w, d, r, bx, y0, z)[2:]
    def oval(a, b, z): return [(fx + math.cos(t) * k, fy + math.sin(t) * k, z) for t in (RAD(202.5 + 15 * i) for i in range(24)) for k in ((abs(math.cos(t) / a) ** 3.4 + abs(math.sin(t) / b) ** 3.4) ** (-1 / 3.4),)]
    R = [ring(bw - 2 * (max(0, 0.168 - p) if z > 1.40 else 0), p, 0.012 - (min(0.009, max(0, 0.168 - p)) if z > 1.40 else 0), z) for _, p, z in side[:-1]]; nh = len(R) - 1
    R += [oval(0.0470, 0.0320, 1.4242), oval(0.0450, 0.0300, 1.4240), oval(0.0436, 0.0286, 1.4215), oval(0.0400, 0.0250, 1.4000), oval(0.0330, 0.0210, 1.3720)]
    P.append(loft("housing", R, L, True, True, skip=lambda k, i: i < 9 and k < nh)); P.append(quads("mouth", [(fx, fy, 1.3724, 0.0480, 0.0300)], M("fridge_hole2"), "z"))
    P.append(hl.sweep("mouth_ring", oval(0.0496, 0.0346, 1.4240), [(-0.0046, 0), (0.0046, 0), (0.0046, 0.0020), (0.0032, 0.0040), (0, 0.0046), (-0.0032, 0.0040), (-0.0046, 0.0020)], mat=M("fridge_rubber"), closed=True, up=(0, 0, 1)))
    yp = lambda z: y0 + 0.048 + (z - 0.990) * 0.0221; sl = M("fridge_hole"); P.append(fc.seam("cover", [(bx + a, yp(1.128 + b), 1.128 + b) for a, b in hl.rounded_rect(0.2040, 0.2300, 0.0100, 4)][::-1], sl, 0.0009)); P += [fc.screw("cap", 0.0058, (bx + s * 0.0860, yp(1.2260) - 0.0002, 1.2260), W, sl, "y", 0.0016) for s in (-1, 1)] + [hl.box("grip", (0.040, 0.0030, 0.0070), (bx, yp(1.032), 1.0320), L, None, 0.0014, 3)]
    f = pivoted("door_l", P, piv, root); ctx.hs(f, {"joint": "hinge", "axis": "-z", "min": 0, "max": 122, "name": "left fridge door", "feel": "fridge_door", "part": "door_l"})
    names = {"display": "dispenser_display", "dot": "dispenser_dot", "lens": "lens_d", "paddle": "dispenser_paddle", "water": "dispenser_btn_water", "cubed": "dispenser_btn_cubed", "crushed": "dispenser_btn_crushed", "light": "door_btn_light"}
    for k, o in mov:
        lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]; p = tuple((a + b) / 2 for a, b in zip(lo, hi)); pivoted(names[k], [o], p, None); child(o, f, piv); h = {"part": names[k], **({"screen": [0.192, 0.11596]} if k == "display" else {})}
        if k == "paddle": h.update({"joint": "press", "axis": "y", "depth": 0.009, "name": "dispenser", "feel": "button"}); ctx.col(o, (0.048, 0.022, 0.100))
        elif k in ("water", "cubed", "crushed", "light"): h.update({"joint": "press", "axis": "y", "depth": 0.0012, "name": {"water": "water", "cubed": "cubed ice", "crushed": "crushed ice", "light": "dispenser light"}[k], "feel": "button"}); ctx.col(o, (0.0475, 0.007, 0.0190))
        elif k in ("dot", "lens"): h["group"] = "fridge_d"
        ctx.hs(o, h)
    yf = front_y(DX); r = lambda a: (a[0] - piv[0], a[1] - piv[1], a[2] - piv[2]); ctx.fx("dispenser_water", {"part": "dispenser_water", "fx": "water_outlet", "radius": 0.0024}, r((DX, yf + 0.0190, 1.2165)), f); ctx.fx("dispenser_ice", {"part": "dispenser_ice", "fx": "ice_outlet"}, r((DX, yf + 0.0560, 1.2080)), f)
    ctx.fx("light_dispenser", {"part": "light_dispenser", "light": {"group": "fridge_d", "type": "rect", "size": [0.042, 0.008], "watts": 1.1, "kelvin": 5000}}, r((DX, yf + 0.0330, 1.2575)), f)
    # hinged centre seal: turns out of the way of the other door
    mp = (-0.0280, -0.2510, (CZ0 + CZ1) / 2 - 0.004); mu = pivoted("mullion", [hl.box("mu", (0.0560, 0.0140, 0.9440), (0, -0.2570, mp[2]), M("fridge_cap"), None, 0.0030, 3), hl.box("mu", (0.0500, 0.0100, 0.9360), (0, -0.2460, mp[2]), W, None, 0.0030, 3), hl.cyl("mu", 0.0050, 0.014, (0.0100, -0.2500, mp[2] + 0.471), M("fridge_cap"), None, 0.001, 14)], mp, None); child(mu, f, piv)
    ctx.hs(mu, {"joint": "hinge", "axis": "z", "min": 0, "max": 86, "name": "centre seal", "feel": "generic", "part": "mullion", "driven": True})
    hang_bins(ctx, f, piv, M, W, C, cx, ((0.7750, 0.122, 0.112), (1.5050, 0.075, 0.086)), "bins_l")          # upper bin: rail 86 mm, higher than the middle of a slim can (78 mm), else the swing of the door throws the bottles out
    # colliders leave the dispenser niche free, a glass fits in
    ym, t = (DB + DF) / 2 - 0.004, 0.074; xl, xr, dl, dr = -0.453, -0.0028, DX - DW / 2, DX + DW / 2
    for a, b, z0, z1 in ((xl, xr, DZ0, DOZ0 + 0.006), (xl, xr, 1.258, DZ1), (xl, dl, DOZ0, 1.26), (dr, xr, DOZ0, 1.26)): ctx.col(f, (b - a, t, z1 - z0), r(((a + b) / 2, ym, (z0 + z1) / 2)))
    ctx.col(f, (DW, 0.030, 0.26), r((DX, -0.238, 1.136))); ctx.col(f, (DW, 0.05, 0.010), r((DX, -0.268, DOZ0 + 0.003))); ctx.col(f, (bw, 0.090, 0.090), r((bx, y0 + 0.045, 1.300))); ctx.col(f, (bw, 0.166, 0.078), r((bx, y0 + 0.083, 1.385)))
    A = M("fridge_smudge"); child(hl.join([fc.film("marks", A, xx, z, 0.150, 0.150, uv, turn=t) for xx, z, uv, t in ((-0.100, 1.290, (0, 0.5, 0.5, 1), 80), (-0.098, 1.090, (0, 0, 0.5, 0.5), 0))] + bend(fc.film("marks", A, DX + 0.012, 1.3560, 0.085, 0.085, (0.5, 0, 1, 0.5), 0.0017, 4, y=0.0)), "marks_l"), f, piv)
    if decor:
        D, B = [], M("fridge_paper"); mg = lambda x, z, m, y=0.0016, **k: D.append(fc.magnet("mag", x, z, M(m), y=y, **k))
        D.append(fc.paper("photo_kids", M("fridge_photo_kids"), B, 0.1520, 0.1020, -0.3480, 1.6330, -3.2, lift=0.0006, curl=(0.012, 0, 0, 0), bow=0.0012, thick=0.0003, nx=10, ny=8)); mg(-0.3520, 1.6690, "fridge_mag_black", 0.0011)
        D.append(fc.paper("photo_instant", M("fridge_photo_instant"), B, 0.0880, 0.1070, -0.2430, 1.6000, 5.0, lift=0.0014, curl=(0.007, 0.005, 0, 0), bow=0.003, thick=0.0005, nx=7, ny=8)); mg(-0.2470, 1.6440, "fridge_mag_red", 0.0021, r=0.0104)
        pad = hl.box("pad", (0.0800, 0.0052, 0.1420), (0, -0.0031, 0), B, None, 0.0004, 1); top = picture("pad", 0.0797, 0.1417, M("fridge_list"), (0, -0.00578, 0)); pd = hl.join([pad, top], "pad"); pd.data.transform(hl.Matrix.Rotation(RAD(-1.8), 4, "Y")); D.append(fc.on_front(pd, -0.1250, 1.5400)); D.append(fc.paper("sticky", M("fridge_sticky"), M("fridge_sticky"), 0.0760, 0.0760, -0.1500, 0.9100, -3.4, curl=(0.004, 0.009, 0, 0), bow=0.0100, thick=0.0001, nx=8, ny=10))
        D.append(fc.paper("card", M("fridge_card"), B, 0.0890, 0.0510, -0.3300, 0.9050, 2.6, lift=0.0006, curl=(0.002, 0.005, 0, 0), bow=0.0015, thick=0.0003, nx=6, ny=4)); sv = hl.extrude("souvenir", hl.circle(0.0350, 32, 0.0250), 0.0050, (0, 0.0025, 0), M("fridge_mag_souvenir"), None, 0.0014, 2, plane="xz"); hl.uv_unit(bake(sv), "y"); sv.data.transform(hl.Matrix.Translation((0, -0.0025, 0)) @ hl.Matrix.Rotation(RAD(4), 4, "Y")); D.append(fc.on_front(sv, -0.3310, 0.9400, 0.0014))
        child(hl.join(D, "decor_l"), f, piv)
