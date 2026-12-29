"""Oak key ledge: a board on the wall with five small brass hooks and a narrow shelf with a lip for sunglasses and letters. Origin: wall plane, middle of the board; front -Y.
HOOKS = where a ring rests, local (x, y, z); LEDGE = height of the shelf, its free depth from y -0.020 to -0.080. Every hook is a socket ("key_hook")."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "key_rack", "size": [0.340, 0.092, 0.106], "room": "f1_mudhall"}
W, H, T = 0.340, 0.088, 0.0160; XS = (-0.120, -0.060, 0.0, 0.060, 0.120); HZ = -0.0180
HOOKS = tuple((x, -T - 0.0250, HZ - 0.0103) for x in XS); LEDGE = H / 2 + 0.0140

def small_hook(ctx, parent, x):
    m = ctx.mat(mk.BRASS); p = hl.catmull([(0, -0.0006, 0.0006), (0, -0.0090, 0.0002), (0, -0.0170, -0.0062), (0, -0.0250, -0.0124), (0, -0.0325, -0.0085), (0, -0.0352, 0.0020)], 5); k = len(p) - 1
    P = [hl.lathe("key_hook", [(0, 0), (0.0082, 0), (0.0084, 0.0008), (0.0078, 0.0016), (0.0050, 0.0022), (0.0034, 0.0032), (0, 0.0034)], (0, 0, 0), m, None, 24, axis="y"), hl.tube("key_hook", p, 0.0021, mat=m, n=12, scale=[1.25 - 0.25 * min(1, i / (k * 0.3)) for i in range(k + 1)]), hl.sphere("key_hook", 0.0032, p[-1], m, None, 14)]
    o = mk.ac.one(P, "key_hook", parent); o.location = (x, -T, HZ); return o

def build(ctx, seed=0):
    root = ctx.root("key_rack"); m = ctx.mat(mk.OAK)
    hl.extrude("board", hl.rounded_rect(W, H, 0.0050, 4), T - 0.0004, (0, -0.0004, 0), m, root, 0.0022, 3, plane="xz", grain="x", seed=3)
    P = [hl.box("ledge", (W, 0.0900, 0.0140), (0, -0.0454, LEDGE - 0.0070), m, None, 0.0020, 3, grain="x", seed=8), hl.box("ledge", (W, 0.0090, 0.0100), (0, -0.0859, LEDGE + 0.0046), m, None, 0.0020, 3, grain="x", seed=9)]
    mk.ac.one(P, "ledge", root)
    for x in (-0.150, 0.150): s = mk.rc.small_screw(ctx, "rack_screw", 0.0034, (x, -T, 0.0250), ctx.mat(mk.BRASS), None); s.parent = root
    for i, (x, h) in enumerate(zip(XS, HOOKS)):
        small_hook(ctx, root, x); ctx.fx(f"key_hook_{i + 1}", {"socket": "key_hook"}, h, root); ctx.col(root, (0.0060, 0.0340, 0.0140), (x, -T - 0.0170, HZ - 0.0050))
    ctx.col(root, (W, T, H), (0, -T / 2, 0)); ctx.col(root, (W, 0.0900, 0.0140), (0, -0.0454, LEDGE - 0.0070)); ctx.col(root, (W, 0.0090, 0.0100), (0, -0.0859, LEDGE + 0.0046))
    ctx.hs(root, {"name": "key rack", "body": "static", "mat": "wood"}); return root
