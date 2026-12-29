"""Tiled alcove around tub_alcove: white 75 x 150 glazed tile in running bond on three sides, 26 whole courses from the tub up to 2.46 m, 10 mm chrome profile along the top and both free edges, the short plumbing wall at the faucet end, silicone lines.
Origin like tub_alcove: finished wall (y = 0) on the floor, middle of the 1.524 long side, plumbing wall at -X. ceiling = height of the room. Tile face 11 mm in front of the walls. The right wall is the wall of the room: it goes on behind the profile."""
import os, sys, math, hl
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc, bath_fixtures_tile as bt
META = {"id": "tub_surround", "size": [1.65, 0.90, 2.74], "room": "f2_hallbath"}
L, D, RIM, FACE, STUB = 1.524, 0.768, 0.455, 0.0110, 0.120
PROF, ROWS = 0.0100, 26

def frame(o, u, v): u, v = hl.Vector(u), hl.Vector(v); n = u.cross(v); return Matrix(((u.x, v.x, n.x, o[0]), (u.y, v.y, n.y, o[1]), (u.z, v.z, n.z, o[2]), (0, 0, 0, 1)))

def build(ctx, seed=0, ceiling=2.740, tw=0.150, th=0.075, trim=bc.CHROME):
    root = ctx.root("tub_surround"); mats = ("bath_fixtures_tile", "bath_fixtures_tile_b", "bath_fixtures_tile_c", "bath_fixtures_grout"); X = L / 2; E = D + 0.102; a = X - FACE; F = D + 0.0015; LEG = 0.1440; j = 0.0020; back = FACE - 0.0080; pv = th + j; Z0 = RIM + 0.0025; H = ROWS * pv - j / 2; top = Z0 + H; k = dict(ch=0.0012, tilt=0.0020, lift=0.00012, gd=0.0010)
    # the back wall starts with a full tile in the middle, side walls with a full tile at the front edge; courses line up through both corners
    bt.wall(ctx, "tile_back", frame((-a, -back, Z0), (1, 0, 0), (0, 0, 1)), 2 * a, H, tw, th, mats, root, j, seed=3 + seed, phase=a - (tw + j) / 2, **k)
    # both side walls run on in front of the tub: on the right down to the baseboard of the room, on the plumbing wall down to the floor
    n1 = math.floor((Z0 - LEG) / pv) + 1; b1 = Z0 - n1 * pv; n0 = math.floor(Z0 / pv) + 1; b0 = Z0 - n0 * pv
    bt.wall(ctx, "tile_right", frame((X - back, 0, b1), (0, -1, 0), (0, 0, 1)) @ Matrix.Translation((FACE, 0, 0)), E - FACE, H + Z0 - b1, tw, th, mats, root, j, seed=4 + seed, phase=E - FACE + (tw + j) / 2 * (n1 % 2), z0=0.0, holes=[(-0.01, F - FACE, -0.01, Z0 - b1), (-0.01, E, -0.01, LEG - b1)], **k)
    bt.wall(ctx, "tile_left", frame((-X + back, -E, b0), (0, 1, 0), (0, 0, 1)), E - FACE, H + Z0 - b0, tw, th, mats, root, j, seed=5 + seed, phase=(tw + j) / 2 * (n0 % 2), holes=[(E - F, E + 0.01, -0.01, Z0 - b0), (-0.01, E, -0.01, 0.0010 - b0)], **k)
    m, cr, wall = ctx.mat("paint_wall_white"), ctx.mat(trim), ctx.mat("bath_fixtures_cement"); dp = FACE + 0.0008
    # beds of the tile, and the metal profile up both free edges and along the top
    for s in (-1, 1):
        lo = LEG if s > 0 else 0.0005; hl.box("tile_bed", (back + 0.001, E, H), (s * (X - back / 2), -E / 2, Z0 + H / 2), wall, root, 0); hl.box("tile_bed", (back + 0.001, E - F, Z0 - lo), (s * (X - back / 2), -(E + F) / 2, (Z0 + lo) / 2), wall, root, 0); q = s * (X - 0.0002)
        bt.profile(ctx, "edge", (q, -E, lo), (q, -E, top + PROF), PROF, dp, cr, root, (-s, 0, 0), (0, -1, 0)); bt.profile(ctx, "edge", (q, -E, top), (q, -FACE - 0.0002, top), PROF, dp, cr, root, (-s, 0, 0), (0, 0, 1))
        bc.sc.skin("paint_line", [[(q - s * u, -E - PROF - v + 0.0002, z) for u, v in ((-0.0002, 0.0016), (0.0004, 0.0008), (0.0016, 0.0))] for z in (lo, top + PROF)], ctx.mat("bath_fixtures_caulk"), root, closed=False, flip=True) if s > 0 else None
    bt.profile(ctx, "edge", (-a - 0.0005, -0.0002, top), (a + 0.0005, -0.0002, top), PROF, dp, cr, root, (0, -1, 0), (0, 0, 1)); hl.box("tile_bed", (2 * X, back + 0.001, H), (0, -back / 2, Z0 + H / 2), wall, root, 0)
    # silicone: 3 mm between tub and tile, and up the two inside corners
    c = bc.sc.cove(0.0032); hl.sweep("bead", [(-a, -E + 0.105, RIM - 0.0004), (-a, -FACE, RIM - 0.0004), (a, -FACE, RIM - 0.0004), (a, -E + 0.105, RIM - 0.0004)], [(-p, q) for p, q in c][::-1], mat=ctx.mat("bath_fixtures_caulk"), parent=root)
    for s in (-1, 1): bt.corner_bead(ctx, "bead", s * a, -FACE, Z0, top, -s, -1, root)
    # plumbing wall, 12 cm thick, painted; its baseboard runs round the corner in one piece and ends at the metal profile
    x = -X - STUB / 2; W = E + PROF - 0.0006; hl.box("stub_wall", (STUB - 0.0005, W, ceiling + 0.02), (x, -W / 2, (ceiling + 0.02) / 2), m, root, 0.0035, 3); bt.skirt(ctx, [(-X - STUB, -0.0005, 0), (-X - STUB, -W, 0), (-X + dp, -W, 0)], root)
    ctx.col(root, (STUB, W, ceiling), (x, -W / 2, ceiling / 2)); ctx.col(root, (L, FACE, top - RIM), (0, -FACE / 2, RIM + H / 2)); ctx.col(root, (FACE, E, top - RIM), (X - FACE / 2, -E / 2, RIM + H / 2)); ctx.col(root, (FACE, E, top - RIM), (-X + FACE / 2, -E / 2, RIM + H / 2))
    return root
