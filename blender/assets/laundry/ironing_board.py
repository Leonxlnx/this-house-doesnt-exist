"""Ironing board, folded flat, hanging on a wall hook by its frame, cover to the room. 1.37 x 0.38. Origin: wall plane, lower end (wide end with the iron rest) at z 0, nose up, front -Y, 0.115 deep.
Hangs from one hook: hs "hang". The hook itself is fixed (laundry/ironing_board, hook=True puts it behind the frame)."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, surfaces_common as sc, appliances_common as ac, range_common as rc
META = {"id": "ironing_board", "size": [0.385, 0.115, 1.42], "room": "f1_laundry"}
Z0, Z1, W, YB = 0.035, 1.405, 0.380, -0.076          # lower end, nose, width, back of the board

def shape(d=0.0, n=16):
    """Outline (x, z), counter-clockwise from the lower right: straight sides, then a long taper to a round nose. d: inset."""
    R = [(W / 2 - 0.030, Z0), (W / 2 - 0.012, Z0 + 0.004), (W / 2 - 0.003, Z0 + 0.014), (W / 2, Z0 + 0.032), (W / 2, Z0 + 0.45), (W / 2, Z0 + 0.86)]
    for i in range(1, n + 1): t = i / n; k = (1 - t ** 2.1); R.append(((0.045 + (W / 2 - 0.045) * k), Z0 + 0.86 + 0.445 * t))
    x, z = R[-1]; R += [(x * math.cos(a), z + (Z1 - z) * math.sin(a)) for a in (math.radians(q) for q in (20, 40, 60, 78))]; P = R + [(0.0, Z1)] + [(-a, b) for a, b in R[::-1]]
    if not d: return P
    out = []; m = len(P)
    for i in range(m):
        a, b = P[i - 1], P[(i + 1) % m]; tx, tz = b[0] - a[0], b[1] - a[1]; q = math.hypot(tx, tz); out.append((P[i][0] - tz / q * d, P[i][1] + tx / q * d))
    return out

def build(ctx, seed=0, hook=True):
    root = ctx.root("ironing_board"); cover = "laundry_mud_cover"
    # padded cover: flat face, round edge, drawn tight behind the rim with a wavy hem
    R = [[(x, y, z) for x, z in shape(d)] for d, y in ((0.022, YB - 0.0205), (0.010, YB - 0.0195), (0.0035, YB - 0.0160), (0.0, YB - 0.0100), (0.0012, YB - 0.0040), (0.0060, YB - 0.0004), (0.0170, YB + 0.0010))]
    hem = [(x + 0.0, YB + 0.0022 + 0.0016 * math.sin(i * 2.4), z) for i, (x, z) in enumerate(shape(0.050))]; R.append([(x, YB + 0.0018 + 0.0014 * math.sin(i * 1.7), z) for i, (x, z) in enumerate(shape(0.034))]); R.append(hem)
    b = sc.skin("board", R[::-1], ctx.mat(cover), None, cap0=False, cap1=True); hl.uv_box(b, "z")
    # expanded steel top seen from behind, rim tube
    s = sc.skin("board", [[(x, y, z) for x, z in shape(0.020)] for y in (YB - 0.0005, YB - 0.0030)], ctx.mat("range_steel_soft"), None, cap0=True, cap1=True)
    P = [b, s]; w = ctx.mat("k_enamel_white"); tr = 0.0105
    # two leg frames folded behind the board, crossing at a rivet; feet with grey caps; the lever for the height
    ya, yb = YB + 0.0170, YB + 0.0400
    P.append(hl.tube("legs", [(-0.115, ya, 0.0320), (0.115, ya, 0.0320)], tr, mat=w, n=16)); P.append(hl.tube("legs", [(-0.028, ya, 0.0320), (-0.028, ya, 0.980), (0.028, ya, 0.980), (0.028, ya, 0.0320)], tr, mat=w, n=16, fillet=0.030))
    P.append(hl.tube("legs", [(-0.165, yb, 0.1000), (0.165, yb, 0.1000)], tr, mat=w, n=16)); P.append(hl.tube("legs", [(-0.062, yb, 0.1000), (-0.062, yb, 1.120), (0.062, yb, 1.120), (0.062, yb, 0.1000)], tr, mat=w, n=16, fillet=0.036))
    for x, y, z in ((-0.115, ya, 0.032), (0.115, ya, 0.032), (-0.165, yb, 0.100), (0.165, yb, 0.100)): q = 1 if x > 0 else -1; P.append(hl.cyl("feet", 0.0125, 0.034, (x - (0.017 if q > 0 else 0.017), y, z), ctx.mat("k_rubber_black"), None, 0.003, 18, axis="x"))
    P.append(hl.cyl("rivet", 0.0060, 0.150, (-0.075, (ya + yb) / 2, 0.560), ctx.mat("k_zinc"), None, 0.001, 14, axis="x")); P.append(hl.box("rail", (0.022, 0.0100, 0.420), (0, YB + 0.0060, 0.90), ctx.mat("k_zinc"), None, 0.002)); P.append(hl.tube("lever", [(0.050, YB + 0.010, 0.940), (0.150, YB + 0.010, 0.930), (0.165, YB + 0.010, 0.910)], 0.0045, mat=w, n=10, fillet=0.01))
    # wire rest for the iron at the wide end, folded back
    P += [rc.rods(ctx, "rest", [((x, YB + 0.0105, 0.150), (x, YB + 0.0105, 0.330), 0.0021) for x in (-0.09, -0.054, -0.018, 0.018, 0.054, 0.09)], "k_steel", n=8), hl.tube("rest", [(-0.105, YB + 0.0105, 0.145), (0.105, YB + 0.0105, 0.145), (0.105, YB + 0.0105, 0.335), (-0.105, YB + 0.0105, 0.335)], 0.0032, mat=ctx.mat("k_steel"), n=10, closed=True, fillet=0)]
    o = ac.one(P, "board", root); hz = 1.120
    ctx.col(o, (W, 0.022, 0.92), (0, YB - 0.010, 0.49)); ctx.col(o, (0.24, 0.022, 0.45), (0, YB - 0.010, 1.175)); ctx.col(o, (0.33, 0.040, 1.05), (0, YB + 0.030, 0.60))
    ctx.hs(o, {"prop": True, "mass": 5.4, "mat": "metal", "collider": "compound", "name": "ironing board", "hang": [0, round(yb, 4), round(hz - tr, 4)], "part": "board"})
    if hook:                                 # double hook: plate, two flat arms that carry the cross bar of the leg frame
        k = ctx.mat("k_enamel_white"); H = [hl.box("board_hook", (0.090, 0.0030, 0.070), (0, -0.0017, hz - 0.010), k, None, 0.0010)]
        for x in (-0.015, 0.015): H.append(hl.sweep("board_hook", hl.fillet_path([(x, -0.0030, hz - tr - 0.0024), (x, yb - 0.0165, hz - tr - 0.0024), (x, yb - 0.0165, hz + 0.012)], 0.006, 5), hl.rounded_rect(0.0160, 0.0036, 0.0010, 1), (0, 0, 0), k, None, up=(0, 0, 1)))
        for x in (-0.034, 0.034): H.append(rc.small_screw(ctx, "board_hook", 0.0040, (x, -0.0032, hz + 0.014), ctx.mat("k_steel"), None))
        ac.one(H, "board_hook", root); ctx.col(root, (0.090, 0.004, 0.070), (0, -0.002, hz - 0.010))
    return root
