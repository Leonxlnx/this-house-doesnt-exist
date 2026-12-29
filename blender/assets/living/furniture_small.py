"""Small furniture of living room and foyer. kind:
side_table (turned oak pedestal, 42 cm across, 52 high), side_table_metal (slim round table in blackened steel with a stone top, 34 across, 55 high),
bench (oak entry bench 0.92 x 0.36 x 0.46 with a wool pad), hook_rail (oak board with five brass hooks, wall mounted, 0.86 wide),
mirror (round, 80 cm, slim oak ring, wall mounted at its centre), art (framed picture, params image, w, h, mat, frame; wall mounted at its centre)."""
import math
import hl
from living_common import block, board_top, box_cushion, densify, join_at, thin
import lean
META = {"id": "furniture_small", "size": [0.42, 0.42, 0.52], "room": "f1_living"}

def side_table(ctx, root, seed, **p):
    oak = ctx.mat("liv_oak"); h, r = 0.52, 0.21; P = [board_top("top", hl.circle(r, 72), 0.026, 4, oak, ctx.mat("liv_oak_end"), None, (0, 0, h), by_board=True, edge=0.0055, under=(0.010, 0.009), seed=seed + 4)]
    prof = hl.catmull([(0.128, 0.004), (0.134, 0.012), (0.134, 0.055), (0.126, 0.110), (0.098, 0.190), (0.058, 0.245), (0.0400, 0.300), (0.0370, 0.380), (0.0480, 0.440), (0.0850, 0.480), (0.0950, h - 0.0262)], 5)
    b = hl.lathe("pedestal", [(0, 0.004), (0.120, 0.004)] + prof + [(0, h - 0.0262)], mat=oak, n=72); P.append(b); P.append(hl.cyl("felt", 0.115, 0.0042, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0006, 48))
    join_at(P, "side_table_body", root); ctx.hs(root, {"prop": True, "mass": 9.0, "mat": "wood", "collider": "compound", "name": "side table"})
    ctx.col(root, (0.225, 0.225, 0.20), (0, 0, 0.10)); ctx.col(root, (0.085, 0.085, 0.31), (0, 0, 0.345))
    for i in range(3): ctx.col(root, (0.405, 0.232, 0.026), (0, 0, h - 0.013), (0, 0, 60 * i))

def side_table_metal(ctx, root, seed, **p):
    iron, st = ctx.mat("liv_metal_black"), ctx.mat("liv_limestone"); h, r = 0.55, 0.165; P = [hl.lathe("base", [(0, 0.002), (0.118, 0.002), (0.121, 0.004), (0.121, 0.0085), (0.118, 0.0105), (0.020, 0.0115), (0.0120, 0.016), (0, 0.016)], mat=iron, n=64), hl.cyl("stem", 0.0095, h - 0.024, (0, 0, 0.010), iron, None, 0.001, 24)]
    P.append(hl.lathe("dish", [(0, h - 0.020), (0.060, h - 0.020), (0.062, h - 0.0175), (0.150, h - 0.0165), (r - 0.002, h - 0.0165), (r, h - 0.0145), (r, h - 0.0005), (r - 0.0012, h + 0.0006), (r - 0.0030, h - 0.0005), (r - 0.0030, h - 0.0140), (0, h - 0.0140)], mat=iron, n=72)); P.append(hl.cyl("stone", r - 0.0034, 0.0125, (0, 0, h - 0.0139), st, None, 0.0012, 72)); P.append(hl.cyl("felt", 0.112, 0.0025, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0004, 40))
    join_at(P, "side_table_body", root); ctx.hs(root, {"prop": True, "mass": 5.5, "mat": "metal", "collider": "compound", "name": "side table"}); ctx.col(root, (0.205, 0.205, 0.012), (0, 0, 0.006)); ctx.col(root, (0.020, 0.020, h - 0.03), (0, 0, h / 2))
    for i in range(3): ctx.col(root, (0.318, 0.184, 0.019), (0, 0, h - 0.0105), (0, 0, 60 * i))

def bench(ctx, root, seed, w=0.92, d=0.36, **p):
    oak, end = ctx.mat("liv_oak"), ctx.mat("liv_oak_end"); h = 0.430; P = [board_top("seat", densify(hl.rounded_rect(w, d, 0.018, 5), 0.1), 0.032, 3, oak, end, None, (0, 0, h), edge=0.0045, seed=seed + 2, grain="x")]
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        X, Y = x * (w / 2 - 0.060), y * (d / 2 - 0.052); q = lambda a, b, s, z: [(a - s / 2, b - s / 2, z), (a + s / 2, b - s / 2, z), (a + s / 2, b + s / 2, z), (a - s / 2, b + s / 2, z)]
        P.append(block("leg", q(X + x * 0.022, Y + y * 0.012, 0.030, 0.003), q(X, Y, 0.042, h - 0.0315), oak, None, bev=0.0045, segs=3, seed=seed + 5 + i)); P.append(hl.cyl("pad", 0.011, 0.0035, (X + x * 0.022, Y + y * 0.012, 0), ctx.mat("liv_felt"), None, 0.0006, 12))
    for y in (-1, 1): P.append(hl.box("rail", (w - 0.150, 0.020, 0.052), (0, y * (d / 2 - 0.052), h - 0.057), oak, None, 0.003, grain="x", seed=seed + 12 + y))
    for x in (-1, 1): P.append(hl.box("rail", (0.020, d - 0.135, 0.052), (x * (w / 2 - 0.060), 0, h - 0.057), oak, None, 0.003, grain="y", seed=seed + 15 + x)); P.append(hl.box("low", (0.018, d - 0.110, 0.026), (x * (w / 2 - 0.046), 0, 0.150), oak, None, 0.003, grain="y", seed=seed + 18 + x))
    P.append(hl.box("stretcher", (w - 0.105, 0.026, 0.018), (0, 0, 0.150), oak, None, 0.003, grain="x", seed=seed + 21)); join_at(P, "bench_body", root)
    c = box_cushion("bench_pad", (w - 0.030, d - 0.020, 0.034), ctx.mat("liv_wool_cream"), root, (0, 0, h + 0.0185), crown=0.010, crown_low=0.001, bulge=0.004, wrinkle=0.0016, seed=seed + 2, step=0.030, cord=0.0022, plan=0.02, welt_mat=ctx.mat("liv_wool_cream")); del c
    ctx.hs(root, {"prop": True, "mass": 11, "mat": "wood", "collider": "compound", "name": "bench"}); ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "bench"}, (0, -0.02, h + 0.045), root); ctx.col(root, (w, d, 0.072), (0, 0, h + 0.006))
    for x in (-1, 1):
        for y in (-1, 1): ctx.col(root, (0.040, 0.040, h - 0.03), (x * (w / 2 - 0.049), y * (d / 2 - 0.046), (h - 0.03) / 2))

def hook_rail(ctx, root, seed, w=0.86, hooks=5, **p):
    oak, br = ctx.mat("liv_oak"), ctx.mat("liv_brass"); P = [hl.box("board", (w, 0.020, 0.095), (0, -0.0102, 0), oak, None, 0.0032, 3, grain="x", seed=seed + 3)]
    for i in range(hooks):
        x = (i - (hooks - 1) / 2) * (w - 0.150) / (hooks - 1); P.append(hl.extrude("plate", hl.rounded_rect(0.026, 0.070, 0.0125, 8), 0.0035, (x, -0.0200, 0), br, None, 0.0010, 2, plane="xz"))
        P.append(hl.tube("upper", hl.catmull([(x, -0.022, 0.012), (x, -0.040, 0.014), (x, -0.062, 0.026), (x, -0.075, 0.050)], 6), 0.0044, mat=br, n=12)); P.append(hl.sphere("ball", 0.0075, (x, -0.0755, 0.053), br, None, 18))
        P.append(hl.tube("lower", hl.catmull([(x, -0.022, -0.010), (x, -0.036, -0.024), (x, -0.050, -0.026), (x, -0.058, -0.012), (x, -0.058, -0.002)], 6), 0.0040, mat=br, n=12)); P.append(hl.sphere("ball", 0.0062, (x, -0.058, 0.000), br, None, 16)); P += [hl.screw(ctx, "screw", 0.0028, (x, -0.0236, z), br) for z in (0.026, -0.027)]
        ctx.col(root, (0.010, 0.038, 0.0088), (x, -0.0400, 0.0152), (-12, 0, 0)); ctx.col(root, (0.010, 0.040, 0.0088), (x, -0.0668, 0.0400), (-58, 0, 0)); ctx.fx(f"hook_{i}", {"socket": "hook"}, (x, -0.066, 0.030), root)
    join_at(P, "hook_rail_body", root); ctx.col(root, (w, 0.022, 0.095), (0, -0.011, 0))

def mirror(ctx, root, seed, w=0.80, **p):
    r = w / 2; P = [hl.lathe("frame", [(r - 0.022, -0.001), (r, -0.001), (r + 0.0005, 0.002), (r, 0.024), (r - 0.0025, 0.0265), (r - 0.0175, 0.0265), (r - 0.0205, 0.0235), (r - 0.022, 0.012), (r - 0.022, -0.001)], mat=ctx.mat("liv_oak"), n=128, axis="y"), hl.cyl("back", r - 0.010, 0.006, (0, -0.0010, 0), ctx.mat("liv_black_wood"), None, 0.0005, 72, axis="y")]
    f = P[0]                                                           # grain runs round the ring: V along the circumference
    for l in f.data.uv_layers["UVMap"].data: l.uv = (l.uv[1], l.uv[0])
    join_at(P, "mirror_frame", root); hl.cyl("mirror_glass", r - 0.0205, 0.004, (0, -0.0085, 0), ctx.mat("liv_mirror"), root, 0, 128, axis="y"); ctx.col(root, (w * 0.80, 0.028, w * 0.80), (0, -0.014, 0))

def art(ctx, root, seed, w=1.20, h=0.80, image="liv_art_field", mat=0.0, frame="liv_oak", fw=0.022, depth=0.034, glass=False, **p):
    """Picture without mat = canvas in a floater frame; with mat (metres) = paper behind glass."""
    m = ctx.mat(frame); W, H = w + 2 * (mat + fw + (0.006 if not mat else 0)), h + 2 * (mat + fw + (0.006 if not mat else 0)); P = []; y = -depth
    for a, b, g in (((W, fw), (0, (H - fw) / 2), "x"), ((W, fw), (0, -(H - fw) / 2), "x"), ((fw, H - 2 * fw + 0.0006), ((W - fw) / 2, 0), "z"), ((fw, H - 2 * fw + 0.0006), (-(W - fw) / 2, 0), "z")):
        P.append(hl.box("rail", (a[0], depth - 0.002, a[1]), (b[0], y / 2 - 0.001, b[1]), m, None, 0.0014, 2, grain=g, seed=hl.stable(b, seed)))
    P.append(hl.box("back", (W - 0.010, 0.004, H - 0.010), (0, -0.0045, 0), ctx.mat("liv_black_wood"), None, 0.0004))
    if mat:
        P.append(hl.extrude("mat", hl.rounded_rect(W - 2 * fw + 0.004, H - 2 * fw + 0.004, 0.0005, 1), 0.0020, (0, y + 0.0115, 0), ctx.mat("liv_mat_board"), None, 0.0008, 1, plane="xz", holes=[hl.rounded_rect(w, h, 0.0004, 1)])); s = hl.box("sheet", (w + 0.006, 0.001, h + 0.006), (0, y + 0.0125, 0), ctx.mat(image), None, 0)
    else: s = hl.box("canvas", (w, depth - 0.008, h), (0, y / 2 + 0.002, 0), ctx.mat(image), None, 0.0016, 2)
    hl.uv_unit(s, "y"); P.append(s)
    if not mat:                                                        # the canvas wraps round its stretcher: repeat the rim of the picture on the sides
        for q in s.data.polygons:
            if abs(q.normal.y) < 0.5:
                for l in q.loop_indices: v = s.data.vertices[s.data.loops[l].vertex_index].co; s.data.uv_layers["UVMap"].data[l].uv = (min(max(v.x / w * 0.985 + 0.5, 0.004), 0.996), min(max(v.z / h * 0.985 + 0.5, 0.004), 0.996))
    # the back, seen when the picture is taken off its nail: brown paper, two rings with a wire over the nail, felt points at the lower corners, the framer's label
    zn = H * 0.36; br, st = ctx.mat("liv_brass"), ctx.mat("liv_steel"); xr = W * 0.32; zr = zn - min(0.055, H * 0.09); P.append(hl.box("dust_paper", (W - 0.018, 0.0003, H - 0.018), (0, -0.00238, 0), ctx.mat("liv_cord"), None, 0))
    for sx in (-1, 1):
        P.append(hl.box("strap", (0.0110, 0.0008, 0.0240), (sx * xr, -0.00195, zr - 0.010), br, None, 0, rot=(0, sx * 35, 0))); P.append(hl.tube("dring", [(sx * xr + 0.0072 * math.cos(q), -0.00130, zr + 0.0072 * math.sin(q)) for q in [2 * math.pi * i / 12 for i in range(12)]], 0.0009, mat=br, n=5, closed=True))
        P.append(hl.tube("wire", [(sx * xr, -0.0012, zr + 0.004), (0, -0.0012, zn)], 0.0006, mat=st, n=4)); P.append(hl.cyl("bumper", 0.0050, 0.0020, (sx * (W / 2 - 0.014), -0.0004, -H / 2 + 0.014), ctx.mat("liv_felt"), None, 0.0003, 10, axis="y"))
    P.append(hl.box("framer_label", (min(0.090, W * 0.3), 0.0002, min(0.050, H * 0.16)), (W * 0.22, -0.0021, -H * 0.30), ctx.mat("liv_label"), None, 0))
    join_at(P, "art_body", root)
    if mat or glass: g = hl.box("art_glass", (W - 2 * fw + 0.003, 0.002, H - 2 * fw + 0.003), (0, y + 0.0065, 0), ctx.mat("liv_glass_pane"), root, 0); g.visible_shadow = False
    ctx.col(root, (W, depth, H), (0, y / 2, 0))
    ctx.hs(root, {"prop": True, "mass": round(min(2.9, 2.4 * W * H + 0.4), 2), "mat": "wood", "collider": "compound", "name": "picture", "hang": [0, 0, round(H * 0.36, 4)]})         # its nail (tumble.js); glass and mitres break by panes.js and damage.js

KINDS = {f.__name__: f for f in (side_table, side_table_metal, bench, hook_rail, mirror, art)}

KEEP = {"side_table": 0.40, "side_table_metal": 0.55, "bench": 0.5, "hook_rail": 0.36, "mirror": 0.6}          # share of the triangles that stays

@lean.on
def build(ctx, seed=0, kind="side_table", **p):
    root = ctx.root(kind); KINDS[kind](ctx, root, seed, **p); return thin(root, KEEP.get(kind, 1))
