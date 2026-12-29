"""Two tall pull-out larders side by side (0.80 wide): each front carries a chrome frame with five maple shelves in wire galleries, on a floor runner and
a roller carriage in a rail under the fixed shelf. Small double doors above.
Shelf surfaces (z): 0.165, 0.525, 0.840, 1.125, 1.385, usable 0.295 x 0.505, free height 0.34, 0.30, 0.27, 0.24, 0.32.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "pantry_pullout", "size": [0.80, 0.66, 2.52], "room": "f1_kitchen"}
SHELVES = (0.165, 0.525, 0.840, 1.125, 1.385)

def unit(ctx, root, x, w, side, color, label):
    """One larder. Its origin is the centre of the back of the front panel."""
    yf = cc.TF; z0, z1 = cc.KICK, cc.TALL_LINE; h = z1 - z0 - cc.G; zc = (z0 + z1) / 2; ch = ctx.mat("cabinetry_chrome"); zn = ctx.mat("k_zinc"); s = 1 if side == "left" else -1
    f = cc.front(ctx, f"pull_{side}", w - cc.G, h, color, (x, yf - 0.0002, zc + (0.0004 if s > 0 else -0.0004)), root, key=(label, side, 7 if s > 0 else 9)); f.rotation_euler = (0, 0.0005 * s, 0)
    cc.pull(ctx, f"pull_{side}_pull", 0.32, (s * (w / 2 - 0.030), -cc.T, 1.10 - zc), f, vertical=True)          # on the stile next to the middle
    ctx.hs(f, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.50, "name": f"{label} {side} pull-out", "feel": "drawer_soft"}); ctx.col(f, (w - cc.G, cc.T, h), (0, -cc.T / 2, 0))
    bw, bd, y0 = 0.310, 0.520, 0.045; ym = y0 + bd / 2; cx = s * 0.0045; P = []; W = []; ring = hl.rounded_rect(bw - 0.004, bd - 0.004, 0.014, 4); per = 2 * (bw + bd) - 0.03; posts = cc.even(ring, round(per / 0.028))
    for i, zs in enumerate(SHELVES):
        z = zs - zc
        hl.box(f"shelf_{side}", (bw - 0.008, bd - 0.008, 0.012), (cx, ym, z - 0.006), ctx.mat(cc.WOOD if (i + (s > 0)) % 2 else "cabinetry_maple_b"), f, 0.0015, grain="y", seed=70 + i + 9 * s)
        for dz, r, n in ((0.080, 0.0030, 10), (-0.0105, 0.0024, 8)): P.append(hl.tube("wire", [(cx + a, ym + b, z + dz) for a, b in ring], r, mat=ch, parent=f, n=n, closed=True))      # heavy rim, wire around the foot
        W += [((cx + a, ym + b, z - 0.0105), (cx + a, ym + b, z + 0.0800)) for a, b in posts]
        for b in (-1, 1): P.append(hl.box("clip", (0.262, 0.0030, 0.016), (cx, ym + b * (bd / 2 + 0.0015), z - 0.006), ch, f, 0.0006))                                  # flat bar to the posts
        ctx.col(f, (bw, bd, 0.012), (cx, ym, z - 0.006))
        for a in (-1, 1): ctx.col(f, (0.006, bd, 0.080), (cx + a * (bw / 2 - 0.003), ym, z + 0.040)); ctx.col(f, (bw, 0.006, 0.080), (cx, ym + a * (bd / 2 - 0.003), z + 0.040))
    P.append(cc.rods("wire", W, 0.0015, ch, f, 6)); lo, hi = 0.128 - zc, 1.7300 - zc
    for a in (-1, 1):                                     # frame of 20 x 10 mm tube: posts behind the front and at the back, rails at the bottom and top
        for y in (0.0145, y0 + bd + 0.0130): P.append(hl.box("frame", (0.010, 0.020, hi - lo), (cx + a * 0.121, y, (hi + lo) / 2), ch, f, 0.0022))
        P.append(hl.box("frame", (0.010, y0 + bd - 0.0115, 0.020), (cx + a * 0.121, (y0 + bd + 0.0275) / 2, lo + 0.010), ch, f, 0.0022)); P.append(hl.box("frame", (0.010, y0 + bd - 0.0115, 0.020), (cx + a * 0.121, (y0 + bd + 0.0275) / 2, hi - 0.010), ch, f, 0.0022))
        for zp in (z0 + 0.12, 0.92, 1.62):                # angle plates that hold the front, two screws each
            P.append(hl.box("plate", (0.046, 0.0020, 0.060), (cx + a * 0.140, 0.0012, zp - zc), zn, f, 0.0006))
            for d in (-0.018, 0.018): q = cc.screw(ctx, 0.0040); cc.put(q, (cx + a * 0.152, 0.0022, zp - zc + d), f, (-90, 0, 0)); P.append(q)
    yb = y0 + bd + 0.0130; P.append(hl.box("frame", (0.252, 0.020, 0.010), (cx, yb, hi - 0.005), ch, f, 0.0022))
    # carriage: steel plate with two nylon rollers that run in the top rail
    P.append(hl.box("carriage", (0.0030, 0.060, 1.8240 - 1.7280), (cx, yb - 0.030, (1.8240 + 1.7280) / 2 - zc), zn, f, 0.0008)); P.append(hl.box("carriage", (0.030, 0.060, 0.0030), (cx, yb - 0.030, 1.7315 - zc), zn, f, 0.0008))
    for dy in (-0.018, 0.018): P.append(hl.cyl("roller", 0.0075, 0.028, (cx, yb - 0.030 + dy, 1.8190 - zc), ctx.mat("k_plastic_white"), f, 0.0010, 18, axis="x", origin="center"))
    hl.join(P, f"frame_{side}"); hl.box("runner_in", (0.052, 0.560, 0.0100), (cx, 0.290, 0.1380 - zc), zn, f, 0.0012)
    # fixed parts: floor runner, C-shaped top rail 45 x 20 mm
    hl.box("runner", (0.070, 0.575, 0.0090), (x + cx, yf + 0.300, cc.KICK + cc.S + 0.0046), zn, root, 0.0012); X = x + cx; R = [hl.box("rail", (0.045, 0.560, 0.0020), (X, yf + 0.300, 1.8300), zn, root, 0.0004)]
    for a in (-1, 1): R.append(hl.box("rail", (0.0020, 0.560, 0.0200), (X + a * 0.0215, yf + 0.300, 1.8210), zn, root, 0.0004)); R.append(hl.box("rail", (0.0120, 0.560, 0.0018), (X + a * 0.0155, yf + 0.300, 1.8105), zn, root, 0.0004))
    hl.join(R, "rail")

@lean.tight(0.0003, 0.2)
def build(ctx, seed=0, w=0.80, color=cc.WHITE, label="larder"):
    root = cc.tall(ctx, "pantry_pullout", w, floors=(1.849,), shelves=(2.180,), color=color); yf = cc.TF
    H = cc.TALL_LINE - 0.009 - cc.KICK - cc.S; hl.box("divider", (cc.S, 0.625, H), (0, 0.008, cc.KICK + cc.S + H / 2), ctx.mat(cc.WOOD), root, 0.0006, grain="z", seed=52); ctx.col(root, (cc.S, 0.625, H), (0, 0.008, cc.KICK + cc.S + H / 2))
    cc.bores(ctx, root, w, yf + 0.037, 0.26, [(2.19, 5)])
    for side, x in (("left", -w / 4), ("right", w / 4)): unit(ctx, root, x, w / 2, side, color, label)
    cc.doors2(ctx, root, "top", w, cc.TALL_LINE, cc.TALL_TOP, yf, color, "bottom", f"{label} top", deg={"right": 86})
    return root
