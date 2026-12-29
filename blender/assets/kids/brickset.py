"""Building bricks of the brand Bildo (8 mm raster, the same bricks as small/toys kind=bricks, so everything clicks together). kind:
bucket (yellow tub 0.25 across the rim, 0.235 high, red print; lying=True: on its side, mouth to -Y; hollow, a prop), lid (red, up=True: it landed on its back), base (green plate 16 x 16 studs, build = tower | dino | none),
crawler (a machine with too many wheels that he calls finished). What is built on a base or a crawler are single bricks: behaviour bricks makes them come off one by one (app/src/behaviors/bricks.js)."""
from kid_common import *
from toys import BH, PITCH, brick
META = {"id": "brickset", "size": [0.25, 0.25, 0.235], "room": "f2_kid"}
R0, R1, H = 0.100, 0.1185, 0.235; TILT = math.degrees(math.atan2(0.1250 - 0.1000, 0.2290))          # lying it rests on the bottom edge and on the rim

def bucket(ctx, k, root, lying=False, **_):
    t = 0.0022; r = lambda z: R0 + (R1 - R0) * z / H
    P = [k.c(hl.lathe("tub", [(0, 0.004), (R0 - 0.010, 0.004), (R0 - 0.008, 0.0), (R0 - 0.002, 0.0006), (R0, 0.003), (r(0.222), 0.222), (0.1250, 0.2235), (0.1254, 0.2290), (0.1240, H), (0.1205, H), (0.1185, 0.2330), (r(0.225) - t, 0.225), (R0 - t, 0.0075), (R0 - 0.006, 0.0062), (0, 0.0062)], n=64), "kyellow")]
    z0, z1 = 0.046, 0.192; lab = hl.lathe("label", [(r(z0) + 0.0003, z0), (r(z1) + 0.0003, z1)], n=64); aim = np.sign(np.mean([(p.normal.x * p.center.x + p.normal.y * p.center.y) for p in lab.data.polygons]))
    if aim < 0: lab.data.flip_normals()
    P.append(k.wrap(lab, "bildo", z0, z1))
    # wire bail with a red grip, it hangs down on the back of the tub
    for s in (-1, 1): P.append(k.c(hl.cyl("ear", 0.011, 0.007, (s * (r(0.205) + 0.0015), 0, 0.205), None, None, 0.0015, 18, axis="x", origin="center"), "kyellow"))
    q = [(r(0.205) * 1.05 * math.cos(a), 0.012 + 0.118 * math.sin(a) ** 0.85, 0.205 - 0.088 * math.sin(a)) for a in np.linspace(0, math.pi, 25)]; P += [k.c(hl.tube("bail", q, 0.0019, n=7), "kwhite"), k.c(hl.tube("grip", q[9:16], 0.0062, n=12), "kred")]
    o = bake(hl.join(P, "bucket")); M = Matrix.Identity(4)
    if lying: M = Matrix.Rotation(RAD(90 - TILT), 4, "X"); o.data.transform(M); z = coords(o)[:, 2].min(); T = Matrix.Translation((0, H / 2, GAP - z)); o.data.transform(T); o.data.update(); M = T @ M
    else: o.data.transform(Matrix.Translation((0, 0, GAP))); o.data.update(); M = Matrix.Translation((0, 0, GAP))
    join_at([o], "bucket_body", root); n = 12; w = 2 * 1.06 * R0 * math.tan(math.pi / n); C = [ctx.col(root, (R0 * 1.75, R0 * 1.75, 0.006), (0, 0, 0.0031))]; lean = math.degrees(math.atan2(R1 - R0, H))
    for i in range(n): a = 2 * math.pi * i / n; C.append(ctx.col(root, (0.0035, w, H), (((R0 + R1) / 2 - 0.0018) * math.cos(a), ((R0 + R1) / 2 - 0.0018) * math.sin(a), H / 2), (0, lean, math.degrees(a))))
    for c in C: c.matrix_basis = M @ c.matrix_basis
    return ctx.hs(root, {"prop": True, "mass": 0.24, "mat": "plastic", "collider": "compound", "name": "bucket of bricks"})

def lid(ctx, k, root, up=False, **_):
    o = k.c(hl.lathe("lid", [(0, 0.0125), (0.106, 0.0125), (0.110, 0.0135), (0.1150, 0.0150), (0.1262, 0.0150), (0.1285, 0.0135), (0.1290, 0.0005), (0.1275, 0.0), (0.1268, 0.0130), (0.1145, 0.0128), (0.1090, 0.0108), (0, 0.0106)], n=64), "kred"); P = [o] + [k.c(hl.cyl("stud", 0.020, 0.0035, (0.052 * math.cos(a), 0.052 * math.sin(a), 0.0122), n=20, bev=0.001), "kred") for a in (0.3, 1.87, 3.44, 5.01)]
    o = bake(hl.join(P, "lid")); pose(o, (180, 0, 0) if up else (0, 0, 0)); join_at([o], "lid_body", root); k.cols(root, ((0.18, 0.18, 0.0150), (0, 0, 0.0080)), ((0.18, 0.18, 0.0150), (0, 0, 0.0080), (0, 0, 45))); return k.prop(root, 0.085, "plastic", "lid of the bucket", "compound")

LOOSE = {"part": "brick", "name": "brick"}                                     # not a prop yet: bricks.js turns it into one when it is taken off
def stack(ctx, k, root, below, items):
    """items: [(name, below, nx, ny, x, y, row, colour, turned)], x and y in studs from the middle of the root, rows counted above it. Every brick is a child of the one that carries it. root part has its upper side at z = below."""
    at, nodes, cols = {None: (0.0, 0.0, 0.0)}, {None: root}, []
    for nm, on, nx, ny, x, y, row, c, turned in items:
        o = brick(k, nx, ny, "brick" + c, BH, True, False); p = (x * PITCH, y * PITCH, below + row * BH); q = at[on]; e = hl.empty(nm, tuple(p[i] - q[i] for i in range(3)), nodes[on], (0, 0, 0))
        if turned: bake(o); o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z")); o.data.update()
        join_at([o], nm + "_body", e); m = round(0.0003 * nx * ny, 5); ctx.hs(e, {**LOOSE, "mass": m}); at[nm], nodes[nm] = p, e; a, b = (ny, nx) if turned else (nx, ny); ctx.col(root, (a * PITCH - 0.0002, b * PITCH - 0.0002, BH), (p[0], p[1], p[2] + BH / 2)); cols.append(m)
    return sum(cols)

BUILD = {"tower": [("b0", None, 4, 2, -3, 3, 0, "red", 0), ("b1", None, 4, 2, 1, 3, 0, "white", 0), ("b2", "b0", 6, 2, -1, 3, 1, "red", 0), ("b3", "b2", 2, 2, -3, 3, 2, "yellow", 0), ("b4", "b2", 2, 2, 1, 3, 2, "blue", 0), ("b5", "b3", 4, 2, -2, 3, 3, "white", 0), ("b6", "b5", 2, 2, -1, 3, 4, "orange", 0), ("b7", None, 4, 2, 4, -4, 0, "blue", 1), ("b8", "b7", 2, 2, 4, -3, 1, "green", 0)],
         "dino": [("d0", None, 2, 2, -4, 0, 0, "green", 0), ("d1", None, 2, 2, 2, 0, 0, "green", 0), ("d2", "d0", 8, 2, -1, 0, 1, "green", 0), ("d3", "d2", 4, 2, 1, 0, 2, "green", 0), ("d4", "d3", 2, 2, 2, 0, 3, "yellow", 0), ("d5", "d4", 3, 2, 2.5, 0, 4, "green", 0), ("d6", "d2", 2, 2, -4, 0, 2, "orange", 0)], "none": []}

def base(ctx, k, root, build="tower", **_):
    h = BH / 3; P = [hl.box("plate", (16 * PITCH - 0.0002, 16 * PITCH - 0.0002, h), (0, 0, h / 2), None, None, 0.0003, 1)]
    P += [hl.lathe("stud", [(0.0024, 0), (0.0023, 0.0018), (0, 0.0018)], ((i - 7.5) * PITCH, (j - 7.5) * PITCH, h - 0.00002), n=6) for i in range(16) for j in range(16)]
    o = k.c(hl.join(P, "base"), "brickgreen"); bake(o); o.data.transform(Matrix.Translation((0, 0, GAP))); o.data.update(); join_at([o], "base_body", root); ctx.col(root, (16 * PITCH, 16 * PITCH, h), (0, 0, GAP + h / 2)); m = stack(ctx, k, root, GAP + h, BUILD[build])
    return ctx.hs(root, {"prop": True, "mass": round(0.024 + m, 4), "mat": "plastic", "collider": "compound", "name": "bricks on a plate" if build != "none" else "brick plate", "friction": 0.4, "behavior": ["use_target", "use_brick", "bricks"]})

def crawler(ctx, k, root, **_):
    """8 x 4 chassis on six wheels, a cab, an arm that ends in a claw."""
    R = 0.0078; zc = 0.0098; P = []
    for s in (-1, 1): o = brick(k, 4, 4, "brickgrey", BH, True, False); bake(o); o.data.transform(Matrix.Translation((s * 2 * PITCH, 0, zc))); P.append(o)
    for x in (-3, 0, 3):
        for s in (-1, 1): P += [k.c(hl.cyl("tyre", R, 0.0072, (x * PITCH, s * 0.0205, R + GAP), None, None, 0.0014, 20, axis="y", origin="center"), "brickblack"), k.c(hl.cyl("hub", R * 0.52, 0.0078, (x * PITCH, s * 0.0205, R + GAP), None, None, 0.0006, 12, axis="y", origin="center"), "brickyellow")]
        P.append(k.c(hl.cyl("axle", 0.0022, 0.040, (x * PITCH, 0, R + GAP), None, None, 0, 8, axis="y", origin="center"), "brickgrey"))
    join_at([hl.join(P, "crawler")], "crawler_body", root); ctx.col(root, (8 * PITCH, 4 * PITCH, BH), (0, 0, zc + BH / 2))
    for x in (-3, 0, 3): ctx.col(root, (2 * R * 0.8, 0.0480, 2 * R), (x * PITCH, 0, R + GAP))
    m = stack(ctx, k, root, zc + BH, [("c0", None, 4, 2, 2, 1, 0, "yellow", 0), ("c1", None, 4, 2, 2, -1, 0, "yellow", 0), ("c2", "c0", 4, 4, 2, 0, 1, "yellow", 0), ("c3", None, 2, 4, -3, 0, 0, "blue", 0), ("c4", "c3", 6, 2, -4, 0, 1, "red", 0), ("c5", "c4", 2, 2, -6, 0, 2, "black", 0), ("c6", "c2", 2, 2, 1, 0, 2, "white", 0)])
    return ctx.hs(root, {"prop": True, "mass": round(0.034 + m, 4), "mat": "plastic", "collider": "compound", "name": "brick machine", "friction": 0.25, "rolls": True, "behavior": ["use_target", "use_brick", "bricks"]})

build = assembler({"bucket": bucket, "lid": lid, "base": base, "crawler": crawler})
