"""Small things of Theo's room and the loft that no other list has. Origin = middle of the footprint on the support, 0.5 mm above it.
kind: jar (a jar with a milkweed twig and a chrysalis, cloth and rubber band over it, "do not shake, he is changing"; breaks), can (empty Fizzwick can that a hand has crushed, lies), pick (guitar pick),
pier (one side of the brick bridge: 4 x 4 studs, five rows, the road sticks out 40 mm to +X; bricks come off one by one like on kids/brickset; TOP = height of its road with the studs), man (brick man, 5 cm, green hat; looks to -Y)."""
import math, os, sys
import numpy as np
import hl
for _p in ("kids", "food"):
    _d = f"{hl.ROOT}/blender/assets/{_p}"
    if _d not in sys.path: sys.path.append(_d)
import kid_common as kc                                # noqa: E402
import brickset as bs                                  # noqa: E402
from packaged_common import pack                       # noqa: E402
from toys import BH, PITCH, brick                      # noqa: E402
from lk_kit import Kit, LIFT, Matrix, Vector, get_co, noise, np_mesh, set_co, st          # noqa: E402
META = {"id": "lk_bits", "size": [0.08, 0.08, 0.135], "room": "f2_kid"}
PLATE = BH / 3; ROWS = 5; TOP = LIFT + PLATE + (ROWS + 1) * BH + 0.0018          # plate, five rows, the road, its studs: 62.9 mm

def jar(ctx, k, **_):
    R, H = 0.0375, 0.122; r = k.r
    a = k.lathe("@glass_thin", [(0, 0.0022), (0.0240, 0.0022), (0.0295, 0.0004), (0.0335, 0), (R - 0.0008, 0.0030), (R, 0.0075), (R, H - 0.026), (R - 0.0018, H - 0.0195), (0.0330, H - 0.0135), (0.0326, H - 0.0110), (0.0326, H)], n=40, dens=0.9)
    k.lathe("@glass_thin", [(0, 0.0060), (0.0290, 0.0064), (R - 0.0030, 0.0105), (R - 0.0024, 0.0150), (R - 0.0024, H - 0.027), (0.0309, H - 0.0140), (0.0309, H)], n=40, dens=0.0)
    # cloth over the mouth, held by a rubber band 9 mm below the rim; the hem stands off in folds
    n, V, F, UV = 48, [], [], []; rows = [(0.0001, -0.0016), (0.016, -0.0010), (0.0300, 0.0), (0.0334, 0.0006), (0.0341, -0.0030), (0.0340, -0.0090), (0.0356, -0.0125), (0.0415, -0.0205), (0.0460, -0.0290)]
    for j, (q, z) in enumerate(rows):
        for i in range(n): t = 2 * math.pi * i / n; f = max(0.0, (j - 5) / 3); V.append(((q + 0.0034 * f * math.sin(9 * t + 0.6)) * math.cos(t), (q + 0.0034 * f * math.sin(9 * t + 0.6)) * math.sin(t), H + 0.0008 + z + f * 0.0045 * math.cos(4 * t)))
    for j in range(len(rows) - 1):
        for i in range(n): m = (i + 1) % n; f = (j * n + i, (j + 1) * n + i, (j + 1) * n + m, j * n + m); F.append(f); UV += [(V[e][0] * (1 + 0.25 * j / 8), V[e][1] * (1 + 0.25 * j / 8)) for e in f]
    P = np.array(V); lid = k.keep(np_mesh("p", P, F, UV, None, angle=70), "%perc_star", dens=0.2); k.keep(np_mesh("p", P - [0, 0, 0.0004], [f[::-1] for f in F], [u for f in range(len(F)) for u in UV[4 * f:4 * f + 4][::-1]], None, angle=70), "%perc_star", dens=0.0)
    k.tube("%rubber_red", [(0.0353 * math.cos(t), 0.0353 * math.sin(t), H - 0.0082 + 0.0012 * math.sin(2 * t)) for t in np.linspace(0, 2 * math.pi, 33)[:-1]], 0.0013, 5, closed=True, dens=0.0)
    # twig from the floor to the shoulder, the chrysalis hangs from its upper part, a leaf with two bites
    tw = [(-0.024, 0.010, 0.0088), (-0.012, 0.005, 0.040), (0.004, -0.002, 0.072), (0.022, -0.009, 0.0985)]; k.tube("#twig", tw, 0.0019, 7, smooth=4, scale=[1.15 - 0.045 * i for i in range(13)], dens=0.3); k.tube("#twig", [(0.0, -0.001, 0.064), (-0.010, -0.010, 0.078), (-0.017, -0.017, 0.0860)], 0.0010, 6, smooth=2, dens=0.0)
    cx, cy, cz = 0.0135, -0.0057, 0.0853                # just under the twig, which passes there at z = 0.0860
    prof = [(0.0, 0.0002), (0.10, 0.0036), (0.24, 0.0052), (0.40, 0.0049), (0.60, 0.0052), (0.80, 0.0040), (0.93, 0.0017), (1.0, 0.0006)]; Lc = 0.0250
    def shape(Q): u = np.clip(Q[:, 2] / Lc, 0, 1); q = np.interp(u, [a for a, _ in prof], [b for _, b in prof]); return np.stack([Q[:, 0] / 0.005 * q, Q[:, 1] / 0.005 * q - 0.0006 * np.sin(u * 3.1), Q[:, 2]], 1)
    k.wrap("#chrysalis", 0.005, Lc, (cx, cy, cz - Lc - 0.0010), n=14, ny=12, fn=shape); k.cyl("black", 0.0005, 0.0026, (cx, cy, cz - 0.0014), n=6, bev=0, dens=0.0)
    g = []
    for j, u in enumerate(np.linspace(0, 1, 13)):      # the leaf stands on the floor of the jar and leans on the wall: length along g rows
        w = 0.0155 * math.sin(math.pi * min(1.0, 0.06 + 0.94 * u)) ** 0.7 + 0.0004; w2 = w * (0.35 if j in (5, 6) else 0.55 if j == 9 else 1.0); g.append([(-0.0040 + s * (w if s < 0 else w2) * 0.88 + 0.004 * u, 0.012 + 0.0150 * u - 0.0045 * s * s, 0.0095 + 0.066 * u + 0.0012 * math.sin(u * 9) * s) for s in np.linspace(-1, 1, 7)])
    G = np.array(g); L = k.grid("#leaf", np.transpose(G, (1, 0, 2)), 0.0004, "cover", dens=0.0, back="#leaf")          # the picture lies along the leaf: columns = length
    k.wrap("#jarlabel", R + 0.0004, 0.025, (0, 0, 0.040), -47.5, 47.5, 12); k.col_of(a, lid); k.done(0.26, "glass", "jar: he is changing", breakable=True)

def can(ctx, k, **_):
    """The can of food/pack_soda, pressed in with the thumbs, bent over the dent and 18 mm shorter; all marks of the print stay on it."""
    p = pack(ctx, "rootbeer", 3, opened=True, level=0.0); hl.update(); M = []
    for o in list(hl.walk(p)):
        if o.type == "MESH" and not o.name.startswith("col_"): M.append(o)
    Q = [get_co(st.bake(o)) for o in M]
    H, zc = 0.1222, 0.060
    def fn(P):
        x, y, z = P.T; t = np.arctan2(y, x); g = np.exp(-((z - zc) / 0.020) ** 2); dent = 0.0145 * g * np.clip(-np.sin(t), 0, 1) ** 1.5 + 0.0075 * g * np.clip(np.sin(t + 0.5), 0, 1) ** 3; q = np.maximum(np.hypot(x, y), 1e-6); wr = 0.0016 * g * np.sin(z * 520 + 2.0 * np.sin(2 * t)); s = 1 - (dent + wr * (q > 0.024)) / 0.0331
        x, y = x * s * (1 + 0.10 * g), y * s; u = np.clip((z - zc + 0.024) / 0.048, 0, 1); u = u * u * (3 - 2 * u); z = z - 0.018 * u; a = math.radians(-23) * u; yy, zz = y, z - (zc - 0.009); return np.stack([x + 0.004 * u, yy * np.cos(a) - zz * np.sin(a) * (u > 0), (zc - 0.009) + zz * np.cos(a) + yy * np.sin(a)], 1)
    for o, q in zip(M, Q): set_co(o, fn(q), 40); k.parts.append(o); k.weights.append(2700.0)
    for o in M: o.parent = None                        # else they go with the tree that is thrown away now
    hl.delete(p)
    k.thin(0.45, len(k.parts)); k.turn(Matrix.Rotation(math.radians(90), 4, "X")); k.middle(); k.done(0.014, "metal_thin", "crushed can", rest="lie")

def pick(ctx, k, **_):
    k.extrude("%rubber_red", [(0.0128 * math.sin(a) * (1 + 0.10 * math.cos(3 * a)), 0.0142 * math.cos(a) * (1 + 0.12 * math.cos(3 * a + math.pi))) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.0009, (0, 0, 0), bev=0.0002, segs=1); k.done(0.001, "plastic", "guitar pick", collider="box")

def pier(ctx, k, **_):
    q = kc.K(ctx, k.seed); root = k.root; o = brick(q, 6, 4, "brickgrey", PLATE, True, False); kc.bake(o); o.data.transform(Matrix.Translation((0, 0, LIFT))); o.data.update(); kc.join_at([o], "pier_body", root); ctx.col(root, (6 * PITCH, 4 * PITCH, PLATE), (0, 0, LIFT + PLATE / 2)); C = [["red", "white", "orange", "blue", "yellow", "red", "green"], ["blue", "red", "yellow", "green", "white", "grey", "orange"]][k.seed % 2]; I = []
    for row in range(ROWS):                            # crosswise like real masonry: two along, two across
        for s in (0, 1):
            on = f"r{row - 1}_{s}" if row else None; nm = f"r{row}_{s}"; e = 1 if s == 0 else -1; I.append((nm, on, 4, 2, 0, e, row, C[(row * 2 + s) % 7], 0) if row % 2 == 0 else (nm, on, 4, 2, e, 0, row, C[(row * 2 + s) % 7], 1))
    I += [("road_0", f"r{ROWS - 1}_0", 8, 2, 3, 1, ROWS, "grey", 0), ("road_1", f"r{ROWS - 1}_1", 8, 2, 3, -1, ROWS, "grey" if k.seed % 2 else "black", 0)]
    m = bs.stack(ctx, q, root, LIFT + PLATE, I); ctx.hs(root, {"prop": True, "mass": round(0.008 + m, 4), "mat": "plastic", "collider": "compound", "name": "half a bridge", "friction": 0.4, "behavior": ["use_target", "use_brick", "bricks"]})

def man(ctx, k, **_):
    q = kc.K(ctx, k.seed); root = k.root; P = []; z = 0.0
    for nx, ny, h, c in ((2, 2, BH, "brickblue"), (2, 2, BH, "brickblue"), (4, 2, PLATE, "brickred"), (2, 2, BH, "brickred")): o = brick(q, nx, ny, c, h, True, False); kc.bake(o); o.data.transform(Matrix.Translation((0, 0, z))); o.data.update(); P.append(o); z += h
    P.append(q.c(hl.cyl("head", 0.0066, 0.0100, (0, 0, z), None, None, 0.0012, 18), "brickyellow")); P += [q.c(kc.blob("eye", 0.0010, (s * 0.0024, -0.0062, z + 0.0062), 6), "kblack") for s in (-1, 1)]; z += 0.0100; o = brick(q, 2, 2, "brickgreen", PLATE, True, False); kc.bake(o); o.data.transform(Matrix.Rotation(0.2, 4, "Z")); o.data.transform(Matrix.Translation((0, 0, z))); o.data.update(); P.append(o)
    q.one(root, P, "man", 0.006, "plastic", "brick man", "hull", friction=0.5)

KINDS = {"jar": jar, "can": can, "pick": pick, "pier": pier, "man": man}
def build(ctx, kind="jar", seed=0, **p): root = ctx.root("lk_" + kind); KINDS[kind](ctx, Kit(ctx, root, seed), **p); return root
