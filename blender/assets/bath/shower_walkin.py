"""Walk-in shower, 1.74 x 1.12, marble and frameless glass: furred back wall with a lined niche, short plumbing wall, L-shaped curb, hexagon mosaic falling to a square drain, 10 mm glass with door, brass hinges, clamps and pull.
Origin: finished wall (y = 0) on the floor, middle of the width; plumbing wall at -X (thickness 0.12), glass at +X and in front (-Y). Trim (shower_set) is placed by the layout on the tile face at x -0.7390, looking to +X.
Joint: door (hinge at the plumbing wall, opens out). Behaviour: none of its own, shower_set carries it; parts door, drain, floor."""
import os, sys, math, hl
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc, bath_fixtures_tile as bt
from tub_surround import frame
META = {"id": "shower_walkin", "size": [1.74, 1.12, 2.74], "room": "f2_primary_bath"}
W, D, STUB, FUR, FACE = 1.740, 1.120, 0.120, 0.100, 0.0110; CURB, CH = 0.115, 0.100; GT, GH = 0.0100, 2.050
XT = -W / 2 + STUB + FACE; YT = -FUR - FACE                                  # tile faces: plumbing wall, back wall
XG, YG = W / 2 - CURB / 2, -D + CURB / 2                                     # middle of the glass
DOOR = 0.690; NICHE = (0.602, 0.3015, 1.2060)                                # width, height, lower edge

def pane(ctx, name, w, h, parent, at=(0, 0, 0), rot=(0, 0, 0), x0=0.0):
    """Tempered glass, corners eased 1 mm, polished green edges. x from x0 to x0 + w, z 0..h, middle of the thickness at y = 0."""
    t = GT / 2; c = 0.0012; S = bt.Mesh(); q = (x0, x0 + w, 0.0, h)
    for s in (-1, 1): P = [(q[0] + c, s * t, c), (q[1] - c, s * t, c), (q[1] - c, s * t, h - c), (q[0] + c, s * t, h - c)][::-s]; S.poly(P, [(0, s, 0)] * 4, [(p[0], p[2]) for p in P], 0)
    for a, b, n in (((q[0], 0), (q[1], 0), (0, -1)), ((q[1], 0), (q[1], h), (1, 0)), ((q[1], h), (q[0], h), (0, 1)), ((q[0], h), (q[0], 0), (-1, 0))):
        L = math.dist(a, b); d = Vector((b[0] - a[0], b[1] - a[1])) / L; pr = [(-t, c, -0.8), (-t + c, 0, -0.25), (t - c, 0, 0.25), (t, c, 0.8)]
        for (y0, i0, n0), (y1, i1, n1) in zip(pr, pr[1:]):
            f = lambda p, i, y, e: (p[0] - n[0] * i + d.x * e, y, p[1] - n[1] * i + d.y * e); Q = [f(a, i0, y0, c), f(b, i0, y0, -c), f(b, i1, y1, -c), f(a, i1, y1, c)]; N = [(n[0], n0, n[1]), (n[0], n0, n[1]), (n[0], n1, n[1]), (n[0], n1, n[1])]; S.poly(Q[::-1], N[::-1], [(0, y1), (L, y1), (L, y0), (0, y0)], 1)
    o = S.make(name, [ctx.mat("bath_fixtures_glass"), ctx.mat("bath_fixtures_glass_edge")], parent); o.location = at; o.rotation_euler = [math.radians(r) for r in rot]; return o

def plate(ctx, name, sx, sz, m, parent, at, t=0.0055, gap=GT, seg=3):
    """Pair of brass plates left and right of the glass with a gasket line and two countersunk screws."""
    P = []
    for s in (-1, 1):
        y = s * (gap / 2 + 0.0006 + t / 2); P.append(hl.box(name, (sx, t, sz), (at[0], at[1] + y, at[2]), m, parent, 0.0013, seg)); P.append(hl.box(name, (sx - 0.002, 0.0008, sz - 0.002), (at[0], at[1] + s * (gap / 2 + 0.0003), at[2]), ctx.mat("k_rubber_black"), parent, 0))
    return P

def build(ctx, seed=0, ceiling=2.740, metal="k_brass", stone="bath_fixtures_marble", id="shower_primary"):
    root = ctx.root("shower_walkin"); mats = (stone, "bath_fixtures_grout"); m, wl, tr, si = ctx.mat(metal), ctx.mat("paint_wall_white"), ctx.mat("paint_trim_white"), ctx.mat("bath_fixtures_joint"); old = lambda o: bc.sc.aged(ctx, o); j = 0.0020; tw, th = 0.6000, 0.2995; bk = FACE - 0.0080
    # walls: furred back wall up to the ceiling, plumbing wall
    x0, x1 = -W / 2 + STUB, W / 2; w = x1 - x0; nw, nh, nz = NICHE; un = (w / 2 + 0.040 - nw / 2, w / 2 + 0.040 + nw / 2); xs = -W / 2 + STUB / 2
    hx = (x0 + un[0], x0 + un[1]); hl.extrude("furring", [(x0, 0.0), (x1 - 0.0005, 0.0), (x1 - 0.0005, ceiling + 0.02), (x0, ceiling + 0.02)], FUR, (0, -0.0005, 0), wl, root, 0.0020, 2, plane="xz", holes=[[(hx[0] - 0.009, nz - 0.009), (hx[1] + 0.009, nz - 0.009), (hx[1] + 0.009, nz + nh + 0.009), (hx[0] - 0.009, nz + nh + 0.009)]])
    hl.box("stub_wall", (STUB - 0.0005, D, ceiling + 0.02), (xs, -D / 2, (ceiling + 0.02) / 2), wl, root, 0.0035, 3)
    H = ceiling - 0.0030; bt.wall(ctx, "tile_back", frame((x0, -FUR - bk, 0), (1, 0, 0), (0, 0, 1)), w - 0.0014, H, tw, th, mats, root, j, seed=11 + seed, phase=un[0], holes=[(un[0], un[1], nz, nz + nh)], tilt=0.00025, lift=0.0002, ch=0.0006)
    bt.wall(ctx, "tile_side", frame((-W / 2 + STUB + bk, -D, 0), (0, 1, 0), (0, 0, 1)), D - FUR - FACE + 0.001, H, tw, th, mats, root, j, seed=12 + seed, phase=0.0, tilt=0.00025, lift=0.0002, ch=0.0006)
    for sz, p in (((bk + 0.0015, D - 0.001, ceiling), (-W / 2 + STUB + bk / 2, -D / 2, ceiling / 2)),): hl.box("tile_bed", sz, p, ctx.mat("bath_fixtures_cement"), root, 0)
    # free edges of the tile: brass profile
    hl.box("edge", (0.0026, FACE + 0.0010, ceiling), (x1 - 0.0006, -FUR - FACE / 2, ceiling / 2), m, root, 0.0004, 1); hl.box("edge", (FACE + 0.0010, 0.0026, ceiling), (-W / 2 + STUB + FACE / 2, -D - 0.0004, ceiling / 2), m, root, 0.0004, 1)
    # niche: marble boards, back tile, sill falls a little to the front
    ym = -(FUR + FACE + 0.0015) ; dp = 0.0900; mb = ctx.mat(stone); cx = (hx[0] + hx[1]) / 2; N = [hl.box("niche", (nw + 0.018, 0.0100, nh + 0.018), (cx, ym + dp + 0.0050, nz + nh / 2), mb, root, 0.0004, 1, grain="x", seed=21)]
    N += [hl.box("niche", (nw + 0.0180, dp + 0.004, 0.0100), (cx, ym + dp / 2, nz + s * nh + (0.0050 if s else -0.0050) * -1 + (0.0 if s else 0.0)), mb, root, 0.0009, 2, grain="x", seed=22 + s, rot=(0.0 if s else 2.0, 0, 0)) for s in (0, 1)] + [hl.box("niche", (0.0100, dp + 0.0036, nh - 0.0204), (cx + s * (nw / 2 - 0.0050), ym + dp / 2, nz + nh / 2), mb, root, 0.0009, 2, grain="z", seed=25 + s) for s in (-1, 1)]; hl.join(N, "niche")
    # curb: painted core, marble cap that hangs over 6 mm, marble faces
    core = ctx.mat("bath_fixtures_cement"); cap = 0.0200; runs = ((x0, x1, -D, -D + CURB), (x1 - CURB, x1, -D + CURB, -FUR)); hl.extrude("curb", [(x0 + 0.002, -D), (x1, -D), (x1, -FUR - 0.002), (x1 - CURB, -FUR - 0.002), (x1 - CURB, -D + CURB), (x0 + 0.002, -D + CURB)], CH - cap, (0, 0, 0), mb, root, 0.0010, 2, seed=31)
    o = 0.0060; miter = [(x0 + FACE - 0.0005, -D - o), (x1 + o, -D - o), (x1 - CURB - o, -D + CURB + o), (x0 + FACE - 0.0005, -D + CURB + o)], [(x1 + o, -D - o + 0.0004), (x1 + o, -FUR - FACE + 0.0005), (x1 - CURB - o, -FUR - FACE + 0.0005), (x1 - CURB - o, -D + CURB + o + 0.0004)]
    for i, P in enumerate(miter): hl.extrude("curb_cap", P, cap, (0, 0, CH - cap), mb, root, 0.0022, 3, grain="xy"[i], seed=33 + i)
    # floor: falls 2 % to the drain
    fx0, fx1, fy0, fy1 = XT, x1 - CURB - 0.0005, -D + CURB + 0.0005, YT; dc = ((fx0 + fx1) / 2, (fy0 + fy1) / 2); dh = 0.0540; fall = lambda x, y: 0.0060 + 0.020 * max(0.0, max(abs(x - dc[0]), abs(y - dc[1])) - dh)
    bt.hexes(ctx, "floor_mosaic", fx0, fx1, fy0, fy1, 0.0500, ("bath_fixtures_mosaic", "bath_fixtures_grout"), root, fn=fall, hole=(dc[0] - dh, dc[0] + dh, dc[1] - dh, dc[1] + dh), seed=41)
    z = fall(*dc) + 0.0054; f = hl.extrude("drain", [(dc[0] + sx * (dh - 0.0015), dc[1] + sy * (dh - 0.0015)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.0030, (0, 0, z - 0.0030), m, root, 0.0006, 1, holes=[[(dc[0] + (a - 3.0) * 0.0140 + 0.0040 * math.cos(q), dc[1] + (b - 3.0) * 0.0140 + 0.0040 * math.sin(q)) for q in [2 * math.pi * k / 10 for k in range(10)]] for a in range(7) for b in range(7)]); ctx.hs(f, {"part": "drain"})
    hl.box("drain_pit", (2 * dh - 0.004, 2 * dh - 0.004, 0.0010), (*dc, z - 0.0060), ctx.mat("bath_fixtures_shadow"), root, 0); ctx.fx("shower_drain", {"part": "shower_drain", "fx": "floor_drain", "size": [round(fx1 - fx0, 3), round(fy1 - fy0, 3)]}, (*dc, z), root)
    # silicone in the inside corners
    c = bc.sc.cove(0.0040); rim = [(XT, fy0), (XT, YT), (fx1, YT), (fx1, fy0)]; ring = [(a[0] + (b[0] - a[0]) * i / 12, a[1] + (b[1] - a[1]) * i / 12) for a, b in zip(rim, rim[1:] + rim[:1]) for i in range(12)]; hl.sweep("bead", [(x, y, fall(x, y) + 0.0058) for x, y in ring], [(-p, q) for p, q in c][::-1], mat=si, parent=root, closed=True); bt.corner_bead(ctx, "bead", XT, YT, 0.012, H, 1, -1, root)
    # baseboard on the outside of the plumbing wall
    bt.skirt(ctx, [(-W / 2, -0.0005, 0), (-W / 2, -D, 0), (x0 - 0.0005, -D, 0)], root)
    # glass
    g0 = CH + 0.0012; hg = GH - g0; xh = XT + 0.0280; xe = -0.0235; xd = xh + DOOR + xe; xf = xd + 0.0045; wf = XG + GT / 2 - xf
    pane(ctx, "glass_front", wf, hg, root, (xf, YG, g0)); y1 = YG + GT / 2 + 0.0008; pane(ctx, "glass_side", YT - 0.0012 - y1, hg, root, (XG, y1, g0), (0, 0, 90))
    ctx.col(root, (wf, 0.022, hg), (xf + wf / 2, YG, g0 + hg / 2)); ctx.col(root, (0.022, YT - y1, hg), (XG, (YT + y1) / 2, g0 + hg / 2))
    for a, b in (((xf, YG - GT / 2, g0 - 0.001), (XG, YG - GT / 2, g0 - 0.001)), ((XG + GT / 2, YG, g0 - 0.001), (XG + GT / 2, YT, g0 - 0.001)), ((xf, YG + GT / 2, g0 - 0.001), (XG - GT / 2, YG + GT / 2, g0 - 0.001)), ((XG - GT / 2, YG + GT / 2, g0 - 0.001), (XG - GT / 2, YT, g0 - 0.001))): d = Vector(b) - Vector(a); hl.box("bead", (d.length, 0.0030, 0.0026), tuple((Vector(a) + Vector(b)) / 2 + Vector((0, 0, 0.0008))), si, root, 0.0009, 1, rot=(0, 0, math.degrees(math.atan2(d.y, d.x))))
    hl.box("bead", (GT + 0.003, 0.0022, hg), (XG, YT - 0.0008, g0 + hg / 2), si, root, 0.0006, 1); hl.box("bead", (0.0022, 0.0022, hg), (XG + GT / 2 - 0.0012, y1 - 0.0004, g0 + hg / 2), ctx.mat("bath_fixtures_sweep"), root, 0.0005, 1)
    # dried drops on the inside of the panes, dense at the foot
    marks = lambda name, A, B, h, parent, u: bc.skin(name, [[(*A, z) for A in (A, B)] for z in (0.004, h)], ctx.mat("bath_fixtures_marks"), parent, closed=False, uv=[[(u[0], v), (u[1], v)] for v in (0.0, 1.0)])
    dy = GT / 2 + 0.0005; mk = marks("marks", (xf + 0.004, YG + dy), (XG - GT / 2 - 0.004, YG + dy), 0.85, root, (0.0, min(1.0, wf / 1.0))); mk.location = (0, 0, g0); mk = marks("marks", (XG - dy, y1 + 0.004), (XG - dy, YT - 0.006), 0.80, root, (1.0, 0.15)); mk.location = (0, 0, g0)
    # clamps: glass to curb, glass to wall, corner clamp on top
    P = []
    for x in (xf + 0.075, XG - 0.110): P += plate(ctx, "clamp", 0.0450, 0.0450, m, root, (x, YG, g0 + 0.0205))
    G = hl.empty("side", (XG, 0, 0), root, (0, 0, 90)); L = []
    for y, zc in ((YG + 0.110, g0 + 0.0205), (YT - 0.0220, 0.42), (YT - 0.0220, GH - 0.26)): L += plate(ctx, "clamp", 0.0450, 0.0450, m, G, (y, 0, zc))
    L += [hl.box("clamp", (0.056, 0.0055, 0.045), (YG + 0.0230, -GT / 2 - 0.0034, GH - 0.30), m, G, 0.0013, 3)]; P += [hl.box("clamp", (0.056, 0.0055, 0.045), (XG - 0.0230 + 0.0060, YG - GT / 2 - 0.0034, GH - 0.30), m, root, 0.0013, 3)]; hl.join(P, "clamps"); hl.join(L, "clamps")
    # door: opens out
    d = pane(ctx, "door", DOOR, hg - 0.0100, root, (xh, YG, g0 + 0.0100), x0=xe); hd = hg - 0.0100; P = []
    for zc in (0.290, hd - 0.290):
        for s in (-1, 1):
            y = s * (GT / 2 + 0.0034); P.append(hl.box("hinge", (0.0520, 0.0056, 0.0890), (0.0140, y, zc), m, d, 0.0013, 3)); P.append(hl.box("hinge", (0.050, 0.0008, 0.0870), (0.0140, s * (GT / 2 + 0.0003), zc), ctx.mat("k_rubber_black"), d, 0))
            for k in (-1, 1): hl.screw(ctx, "hinge_screw", 0.0042, (0.0220, y + s * 0.0028, zc + k * 0.026), m, d, axis="-y" if s < 0 else "y")
        hl.box("hinge_arm", (0.0300, 0.0112, 0.0400), (XT + 0.0170, YG, g0 + 0.0100 + zc), m, root, 0.0010, 2); hl.box("hinge_wall", (0.0060, 0.0560, 0.0890), (XT + 0.0030, YG, g0 + 0.0100 + zc), m, root, 0.0013, 3)
        for k in (-1, 1): hl.screw(ctx, "hinge_screw", 0.0042, (XT + 0.0060, YG + 0.018 * k, g0 + 0.0100 + zc + k * 0.026), m, root, axis="x")
    hl.join(P, "hinges"); r = 0.0095; xp, zp, hp = DOOR + xe - 0.0650, 0.950, 0.2030; P = []
    for s in (-1, 1): P.append(hl.tube("pull", [(xp, s * GT / 2, zp - hp / 2), (xp, s * 0.0520, zp - hp / 2), (xp, s * 0.0520, zp + hp / 2), (xp, s * GT / 2, zp + hp / 2)], r, mat=m, parent=d, n=24, fillet=0.0160)); P += [hl.lathe("pull", [(0.0128, 0.0002), (0.0132, 0.0008), (0.0132, 0.0024), (0.0126, 0.0032), (0.0096, 0.0036)], (xp, s * GT / 2, zp + k * hp / 2), m, d, 32, rot=(90 if s < 0 else -90, 0, 0)) for k in (-1, 1)]
    h = old(hl.join(P, "pull")); hl.box("sweep", (DOOR - 0.012, GT + 0.0024, 0.0110), (DOOR / 2 + xe, 0, 0.0040), ctx.mat("bath_fixtures_sweep"), d, 0.0008, 1); hl.box("sweep", (DOOR - 0.012, 0.0008, 0.0170), (DOOR / 2 + xe, 0.0040, -0.0060), ctx.mat("bath_fixtures_sweep"), d, 0, 1, rot=(-24, 0, 0)); hl.box("strike", (0.0060, GT + 0.0022, hd), (DOOR + xe - 0.0010, 0, hd / 2), ctx.mat("bath_fixtures_sweep"), d, 0.0008, 1)
    marks("marks", (xe + 0.030, GT / 2 + 0.0005), (DOOR + xe - 0.010, GT / 2 + 0.0005), 0.90, d, (0.25, 0.95))
    ctx.hs(d, {"part": "door", "joint": "hinge", "axis": "-z", "min": 0, "max": 95, "name": "shower door", "feel": "fridge_door", "mass": 32}); ctx.col(d, (DOOR - 0.006, 0.022, hd), (DOOR / 2 + xe, 0, hd / 2)); ctx.col(d, (0.030, 0.110, 0.220), (xp, 0, zp))
    # colliders
    for sz, p in (((STUB + FACE, D, ceiling), (-W / 2 + (STUB + FACE) / 2, -D / 2, ceiling / 2)), ((w, FUR + FACE, nz + 0.010), (x0 + w / 2, YT / 2, nz / 2 + 0.005)), ((w, FUR + FACE, ceiling - nz - nh), (x0 + w / 2, YT / 2, (ceiling + nz + nh) / 2)), ((hx[0] - x0, FUR + FACE, nh), ((hx[0] + x0) / 2, YT / 2, nz + nh / 2)), ((x1 - hx[1], FUR + FACE, nh), ((hx[1] + x1) / 2, YT / 2, nz + nh / 2)), ((nw, 0.020, nh), (cx, ym + dp + 0.010, nz + nh / 2)), ((w, CURB, CH), (x0 + w / 2, -D + CURB / 2, CH / 2)), ((CURB, D - FUR, CH), (x1 - CURB / 2, -(D + FUR) / 2, CH / 2)), ((fx1 - fx0, fy1 - fy0, 0.012), (*dc, 0.010))): ctx.col(root, sz, p)
    return root
