"""Bin for the dry dog food, powder-coated steel, cream, flip lid with a black seal, wooden scoop on the food. Origin: middle of the footprint on the floor, front -Y. Label Good Hollow. level: 0..1 how full."""
import sys, math, random, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Matrix
META = {"id": "food_bin", "size": [0.300, 0.300, 0.430], "room": "f1_laundry"}
W, D, H = 0.292, 0.270, 0.395

def build(ctx, seed=0, level=0.62):
    root = ctx.root("food_bin"); m = "laundry_mud_hdpe"; r = random.Random(seed); t = 0.0016
    rc.loft(ctx, "bin", rc.rounded([(W - 0.012, D - 0.012, 0.030, 0.0060), (W, D, 0.036, 0.0120), (W, D, 0.036, H - 0.006), (W + 0.0050, D + 0.0050, 0.038, H - 0.0030), (W + 0.0050, D + 0.0050, 0.038, H), (W - 2 * t, D - 2 * t, 0.035, H), (W - 2 * t, D - 2 * t, 0.035, 0.0120), (W - 0.016, D - 0.016, 0.028, 0.0085)], {1: 0.005}, 3), m, root, cap0=True, cap1=True, segs=8)
    rc.loft(ctx, "plinth", [(W - 0.004, D - 0.004, 0.034, 0), (W - 0.004, D - 0.004, 0.034, 0.0100)], "k_rubber_black", root, cap0=True, cap1=True, segs=6)
    # lid on a hinge at the back, soft crown, black seal under it, wooden knob in front
    l = rc.loft(ctx, "lid", rc.rounded([(W - 0.010, D - 0.010, 0.032, 0.0014, 0, -D / 2), (W + 0.008, D + 0.008, 0.040, 0.0014, 0, -D / 2), (W + 0.008, D + 0.008, 0.040, 0.0180, 0, -D / 2), (W - 0.020, D - 0.020, 0.030, 0.0240, 0, -D / 2), (W * 0.45, D * 0.45, 0.030, 0.0268, 0, -D / 2)], {2: 0.0060, 3: 0.012}, 4), m, root, (0, D / 2 + 0.0075, H + 0.0030), cap0=True, cap1=True, segs=8); l.data.transform(Matrix.Translation((0, -0.0075, -0.0030)))
    rc.loft(ctx, "seal", [(W + 0.001, D + 0.001, 0.036, 0.0002, 0, -D / 2), (W + 0.001, D + 0.001, 0.036, 0.0016, 0, -D / 2)], "k_rubber_black", l, (0, -0.0075, -0.0030), cap0=True, cap1=False, segs=6)
    hl.lathe("lid_knob", [(0.0085, 0.0225), (0.0080, 0.0350), (0.0110, 0.0420), (0.0160, 0.0450), (0.0170, 0.0500), (0.0140, 0.0560), (0, 0.0575)], (0, -D / 2 - 0.0075, 0.0010), ctx.mat("oak_furniture"), l, 32); [hl.cyl("hinge", 0.0048, 0.050, (x - 0.025, 0, 0), ctx.mat("k_steel"), l, 0.0008, 14, axis="x") for x in (-0.080, 0.080)]
    ctx.col(l, (W, D, 0.024), (0, -D / 2 - 0.0075, 0.010)); ctx.hs(l, {"joint": "hinge", "axis": "-x", "min": 0, "max": 100, "name": "lid of the dog food", "feel": "lid", "part": "lid"})
    lm.prints(ctx, "label", [("food_tag", 0, 0, 0, 1.15)], root, (0, -D / 2 - 0.0003, 0.215))
    # food: a lumpy bed (picture of heaped pieces, laundry_mud_kibble.mjs) with single kibbles on top, the scoop sticks in it
    z0 = 0.012 + (H - 0.06) * level; w, d = W - 0.010, D - 0.010
    def fit(x, y, q=0.0, rr=0.0340):         # into the rounded corners of the bin, q away from the wall (the square bed came out through them: seen 26 Dec 10:05)
        a, b = w / 2 - q - rr, d / 2 - q - rr; dx, dy = max(0.0, abs(x) - a), max(0.0, abs(y) - b); k = min(1.0, rr / max(math.hypot(dx, dy), 1e-9)); return math.copysign(min(abs(x), a) + dx * k, x), math.copysign(min(abs(y), b) + dy * k, y)
    top = lambda u, v: 0.018 * math.sin(3.1 * u + 0.6) * math.cos(2.4 * v)
    hl.grid("food", w, d, 22, 20, lambda u, v: (*fit((u - 0.5) * w, (v - 0.5) * d), top(u, v) + 0.0030 * math.sin(41 * u + 3 * v) * math.sin(37 * v)), (0, 0, z0), ctx.mat("laundry_mud_kibble_bed"), root)
    K = []
    for i in range(110):
        u, v = r.random(), r.random(); x, y = fit((u - 0.5) * w, (v - 0.5) * d, 0.0090); s = r.uniform(0.0050, 0.0072); k = hl.lathe("kibbles", [(0, -s * 0.42), (s * 0.7, -s * 0.38), (s, 0), (s * 0.7, s * 0.38), (0, s * 0.42)], (x, y, z0 + 0.018 * math.sin(3.1 * u + 0.6) * math.cos(2.4 * v) + 0.0040), ctx.mat("laundry_mud_kibble"), None, 7, rot=(r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(0, 90))); K.append(k)
    ac.one(K, "kibbles", root)
    ctx.col(root, (W, D, z0), (0, 0, z0 / 2))
    for s in (-1, 1): ctx.col(root, (0.006, D, H), (s * (W / 2 - 0.003), 0, H / 2)); ctx.col(root, (W, 0.006, H), (0, s * (D / 2 - 0.003), H / 2))
    S = ac.one([hl.lathe("scoop", [(0, 0), (0.0260, 0.0010), (0.0310, 0.0060), (0.0330, 0.0300), (0.0340, 0.0620), (0.0318, 0.0620), (0.0305, 0.0300), (0.0285, 0.0075), (0, 0.0050)], (0, 0, 0), ctx.mat("k_steel"), None, 36), hl.sweep("scoop", hl.fillet_path([(0, 0.0325, 0.0520), (0, 0.0560, 0.0560), (0, 0.1400, 0.0600)], 0.01, 5), hl.rounded_rect(0.0200, 0.0100, 0.0042, 4), (0, 0, 0), ctx.mat("oak_furniture"), None, up=(0, 0, 1))], "scoop", root)
    S.location = (0.030, -0.010, z0 + 0.0060); S.rotation_euler = [hl.RAD(a) for a in (24, 12, 160)]; kc.prop(ctx, S, 0.14, "metal", "scoop", "hull", part="scoop")
    ctx.hs(root, {"name": "dog food bin", "prop": True, "mass": 6.5, "mat": "metal", "collider": "compound"}); return root
