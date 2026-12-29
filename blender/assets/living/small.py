"""Small styled things of the living pack, one prop each. kind:
tray (oak, 46 x 30 cm, holds things), candle (ceramic jar with wax, behaviour `candle`), taper (candle in a brass holder, behaviour `candle`), coaster,
magazine (n = 0..3), beads (wooden bead garland, lies), arch (ceramic sculpture), knot (oak chain link, two rings), box (oak box with a lifting lid),
frame (standing photo frame, n = 1 | 2), stones (three stacked pebbles), basket (seagrass, 42 cm), umbrella_stand, umbrella, keys (ring with three keys),
hat (straw, brim down; hangs on a hook with rot (90, 0, r)), tote (canvas bag, stands upright, straps up; the inside of the straps is TOTE_STRAP above the origin)."""
import math, random
import numpy as np
import hl
from living_common import join_at, noise, np_mesh, softbox, thin, wood_sweep
import lean
META = {"id": "small", "size": [0.4, 0.3, 0.1], "room": "f1_living"}

def _prop(ctx, root, mass, mat, name, collider="compound", **more): ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "collider": collider, "name": name, **more}); return root

def tray(ctx, root, seed, n):
    oak, W, D, H, t = ctx.mat("liv_walnut"), 0.46, 0.30, 0.044, 0.010; P = [hl.extrude("bottom", hl.rounded_rect(W - 0.012, D - 0.012, 0.034, 8), 0.007, (0, 0, 0.0018), oak, None, 0.0008, grain="x", seed=5)]
    path = [(x, y, H / 2) for x, y in hl.rounded_rect(W - t, D - t, 0.040, 10)]; P.append(wood_sweep("wall", path, t, H - 0.002, oak, None, 0.0032, closed=True, seed=8))
    for s in (-1, 1): P.append(hl.tube("handle", [(s * (W / 2 - 0.004), -0.048, H - 0.006), (s * (W / 2 + 0.002), -0.044, H + 0.020), (s * (W / 2 + 0.003), 0, H + 0.0225), (s * (W / 2 + 0.002), 0.044, H + 0.020), (s * (W / 2 - 0.004), 0.048, H - 0.006)], 0.0042, mat=ctx.mat("liv_brass"), n=14, fillet=0.014))
    P += [hl.cyl("pad", 0.008, 0.0022, (x, y, 0), ctx.mat("liv_felt"), None, 0.0004, 12) for x in (-0.19, 0.19) for y in (-0.11, 0.11)]
    join_at(P, "tray_body", root); ctx.col(root, (W - 0.01, D - 0.01, 0.0088), (0, 0, 0.0044))
    for s in (-1, 1): ctx.col(root, (t, D - 0.03, H), (s * (W - t) / 2, 0, H / 2)); ctx.col(root, (W - 0.03, t, H), (0, s * (D - t) / 2, H / 2))
    return _prop(ctx, root, 0.9, "wood", "tray")

def _flame_point(ctx, root, z): ctx.fx("wick_tip", {"fx": "flame", "part": "wick"}, (0, 0, z), root)

def candle(ctx, root, seed, n):
    g = ctx.mat(["liv_ceramic_plain", "liv_ceramic_black", "liv_ceramic_green"][n % 3]); r, h, t = 0.0425, 0.098, 0.0036
    P = [hl.lathe("jar", [(0, 0.0012), (r - 0.007, 0.0012), (r - 0.005, 0), (r - 0.002, 0.0010), (r, 0.0045), (r, h - 0.002), (r - 0.0008, h - 0.0003), (r - t / 2, h), (r - t + 0.0008, h - 0.0003), (r - t, h - 0.002), (r - t, 0.012), (0, 0.012)], mat=g, n=44)]
    P.append(hl.lathe("wax", [(0, 0.072), (0.010, 0.0718), (0.026, 0.0735), (r - t - 0.0025, 0.0745), (r - t + 0.0001, 0.0760), (r - t + 0.0001, 0.0705)], mat=ctx.mat("liv_wax"), n=36)); P.append(hl.tube("wick", [(0, 0, 0.070), (0.0002, 0, 0.0765), (0.0016, 0.0004, 0.0825)], 0.0010, mat=ctx.mat("liv_wick"), n=8))
    lab = hl.extrude("label", hl.rounded_rect(0.040, 0.028, 0.0012, 2), 0.0002, (0, 0, 0), ctx.mat("liv_label"), None, 0, plane="xz")
    for v in lab.data.vertices: a = v.co.x / r; d = r + 0.0002 - v.co.y; v.co = (d * math.sin(a), -d * math.cos(a), v.co.z + 0.046)
    P.append(lab); tx = hl.text("label_text", "fig & cedar", 0.0062, 0.0001, (0, 0, 0.046), ctx.mat("liv_wick")); thin(tx, 0.45); hl.update()
    M = hl.world(tx); tx.data.transform(M); tx.matrix_basis.identity()
    for v in tx.data.vertices: a = v.co.x / r; v.co = ((r + 0.0005) * math.sin(a), -(r + 0.0005) * math.cos(a), v.co.z)
    P.append(tx); join_at(P, "candle_body", root); _flame_point(ctx, root, 0.0825); ctx.col(root, (r * 1.75, r * 1.75, h), (0, 0, h / 2)); return _prop(ctx, root, 0.46, "ceramic", "candle", behavior="candle", breakable=True)

def taper(ctx, root, seed, n):
    br, wax = ctx.mat("liv_brass"), ctx.mat(["liv_wax_rust", "liv_wax"][n % 2]); h = [0.150, 0.115, 0.190][seed % 3]; L = 0.215
    P = [hl.lathe("holder", hl.catmull([(0.0, 0.0010), (0.043, 0.0010), (0.0450, 0.0030), (0.0435, 0.0060), (0.030, 0.0095), (0.0110, 0.0150), (0.0058, 0.0260), (0.0050, h * 0.45), (0.0070, h * 0.55), (0.0052, h * 0.66), (0.0055, h - 0.028), (0.0140, h - 0.020), (0.0150, h - 0.017), (0.0125, h - 0.013), (0.0128, h)], 4) + [(0.0115, h + 0.0004), (0.0108, h - 0.001), (0.0108, h - 0.012), (0, h - 0.012)], mat=br, n=48)]
    P.append(hl.lathe("taper", [(0, h - 0.012), (0.0105, h - 0.012), (0.0107, h + 0.02), (0.0098, h + L * 0.6), (0.0080, h + L - 0.018), (0.0058, h + L - 0.006), (0.0028, h + L - 0.0005), (0, h + L)], mat=wax, n=28)); P.append(hl.tube("wick", [(0, 0, h + L - 0.002), (0.0003, 0, h + L + 0.006), (0.0018, 0.0003, h + L + 0.0115)], 0.0009, mat=ctx.mat("liv_wick"), n=8))
    join_at(P, "taper_body", root); _flame_point(ctx, root, h + L + 0.0115); ctx.col(root, (0.074, 0.074, 0.010), (0, 0, 0.005)); ctx.col(root, (0.020, 0.020, h + L - 0.01), (0, 0, (h + L) / 2)); return _prop(ctx, root, 0.42, "metal", "candle", behavior="candle", low=True)

def coaster(ctx, root, seed, n):
    o = hl.lathe("coaster_body", [(0, 0.0004), (0.0470, 0.0004), (0.0482, 0.0016), (0.0482, 0.0062), (0.0470, 0.0074), (0.0445, 0.0074), (0.0435, 0.0066), (0, 0.0066)], mat=ctx.mat("liv_limestone"), n=56, parent=root); del o
    ctx.col(root, (0.082, 0.082, 0.0072), (0, 0, 0.0036)); return _prop(ctx, root, 0.12, "stone", "coaster")

def magazine(ctx, root, seed, n):
    w, h, t = 0.218, 0.286, 0.0062; r = random.Random(seed); lift = r.uniform(0.0015, 0.004); nx, ny = 16, 6; V, F, UV = [], [], []; col, row = n % 2, n // 2; cell = lambda u, v: ((col + 0.004 + u * 0.992) / 2, 1 - (row + 0.004 + (1 - v) * 0.992) / 2)
    f = lambda u: t * (0.62 + 0.34 * min(1, u * 20)) + lift * u ** 3                                    # the cover rises a little towards the open edge
    for j in range(ny + 1):
        for i in range(nx + 1): u, v = i / nx, j / ny; V.append(((u - 0.5) * w, (v - 0.5) * h, f(u) + 0.0006 * math.sin(v * 5 + n)))
    for j in range(ny):
        for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a for a, b in q]); UV += [cell(a / nx, b / ny) for a, b in q]
    top = np_mesh("cover", V, F, UV, ctx.mat("liv_magazines"), None); pages = hl.box("pages", (w - 0.012, h - 0.002, t * 0.80), (0.0050, 0, t * 0.40 + 0.0002), ctx.mat("liv_pages"), None, 0.0005, 1); spine = hl.box("spine", (0.0012, h, t * 0.62), (-w / 2 + 0.0006, 0, t * 0.33), ctx.mat("liv_magazines"), None, 0.0004, 1); hl.uv_unit(spine, "x")
    for l in spine.data.uv_layers["UVMap"].data: l.uv = cell(0.01, l.uv[1])
    for p in pages.data.polygons:
        for li in p.loop_indices: v = pages.data.vertices[pages.data.loops[li].vertex_index].co; pages.data.uv_layers["UVMap"].data[li].uv = (v.z, v.x if abs(p.normal.y) > 0.5 else v.y)
    o = hl.join([top, pages, spine], "magazine_body"); hl.update(); o.data.transform(hl.world(o)); o.matrix_basis.identity(); o.parent = root; ctx.col(root, (w, h, t), (0, 0, t / 2 + 0.0002)); return _prop(ctx, root, 0.34, "paper", "magazine")

def beads(ctx, root, seed, n):
    r = 0.0125; pts = hl.catmull([(-0.16, 0.02, r), (-0.10, -0.045, r), (-0.01, -0.050, r), (0.06, -0.010, r), (0.05, 0.050, r), (-0.03, 0.062, r), (-0.09, 0.030, r), (-0.12, -0.02, r * 2.6), (-0.19, -0.05, r)], 30); P, d, last = [], 0, None; R = random.Random(seed)
    for p in pts:
        if last is None or math.dist(p, last) >= 2 * r * 0.985: P.append(hl.sphere("bead", r, p, ctx.mat("liv_oak" if R.random() < 0.8 else "liv_oak_dark"), None, 14)); last = p
    P.append(hl.tube("string", pts, 0.0012, mat=ctx.mat("liv_rope"), n=5)); e = pts[-1]; T = [hl.tube("tassel", [e, (e[0] - 0.02, e[1] - 0.012 + i * 0.002, 0.006), (e[0] - 0.062 - R.uniform(0, 0.008), e[1] - 0.026 + i * 0.0045, 0.0022)], 0.0013, mat=ctx.mat("liv_rope"), n=5) for i in range(9)]
    join_at(P + T, "beads_body", root); ctx.col(root, (0.24, 0.13, 0.025), (-0.05, 0.005, 0.0125)); return _prop(ctx, root, 0.18, "wood", "bead garland")

def arch(ctx, root, seed, n):
    p = hl.catmull([(-0.062, 0, 0.0), (-0.064, 0, 0.055), (-0.055, 0, 0.115), (0.0, 0, 0.158), (0.055, 0, 0.115), (0.064, 0, 0.055), (0.062, 0, 0.0)], 9)
    a = hl.sweep("arch_a", p, hl.rounded_rect(0.052, 0.036, 0.015, 5), mat=ctx.mat("liv_ceramic_raw"), up=(-1, 0, 0)); q = [(x * 0.40, y, z * 0.60) for x, y, z in p]; b = hl.sweep("arch_b", q, hl.rounded_rect(0.046, 0.020, 0.009, 5), mat=ctx.mat("liv_ceramic_black"), up=(-1, 0, 0))
    join_at([a, b], "arch_body", root); ctx.col(root, (0.17, 0.050, 0.175), (0, 0, 0.0875)); return _prop(ctx, root, 0.9, "ceramic", "sculpture", breakable=True)

def knot(ctx, root, seed, n):
    R, r = 0.058, 0.0135; ring = lambda f: [f(2 * math.pi * i / 48) for i in range(48)]
    a = hl.tube("link_a", ring(lambda t: (R * 1.25 * math.cos(t), R * 0.80 * math.sin(t), r)), r, mat=ctx.mat("liv_oak"), n=16, closed=True); b = hl.tube("link_b", ring(lambda t: (R * 0.95 + R * 1.25 * math.cos(t), 0.004 + R * 0.30 * math.sin(t), r + 0.045 + (R * 0.74) * math.sin(t))), r, mat=ctx.mat("liv_oak"), n=16, closed=True)
    join_at([a, b], "knot_body", root); ctx.col(root, (0.17, 0.10, 0.030), (0.0, 0, 0.015)); ctx.col(root, (0.15, 0.040, 0.105), (0.055, 0.004, 0.056)); return _prop(ctx, root, 0.35, "wood", "wooden links")

def box(ctx, root, seed, n):
    m = ctx.mat("liv_walnut" if n else "liv_oak"); W, D, H, t = 0.225, 0.150, 0.075, 0.009; P = [hl.box("floor", (W - 0.004, D - 0.004, 0.006), (0, 0, 0.0035), m, None, 0.0006, grain="x", seed=2)]
    for s in (-1, 1): P.append(hl.box("long", (W, t, H), (0, s * (D - t) / 2, H / 2 + 0.0006), m, None, 0.0016, grain="x", seed=s + 4)); P.append(hl.box("short", (t, D - 2 * t + 0.001, H), (s * (W - t) / 2, 0, H / 2 + 0.0006), m, None, 0.0012, grain="y", seed=s + 8))
    join_at(P, "box_body", root); lid = join_at([hl.box("lid", (W + 0.002, D + 0.002, 0.012), (0, -D / 2, 0.006), m, None, 0.0022, 2, grain="x", seed=11), hl.box("lip", (W - 2 * t - 0.002, D - 2 * t - 0.002, 0.006), (0, -D / 2, -0.0025), m, None, 0.0008, grain="x", seed=12), hl.cyl("knob", 0.0085, 0.011, (0, -D + 0.020, 0.012), ctx.mat("liv_brass"), None, 0.0020, 24)], "lid", root, (0, D / 2, H + 0.0010))
    ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 105, "name": "lid", "feel": "lid"}); ctx.col(lid, (W, D, 0.012), (0, -D / 2, 0.006)); ctx.col(root, (W - 0.004, D - 0.004, 0.006), (0, 0, 0.0035))
    for s in (-1, 1): ctx.col(root, (W, t, H), (0, s * (D - t) / 2, H / 2)); ctx.col(root, (t, D, H), (s * (W - t) / 2, 0, H / 2))
    return _prop(ctx, root, 0.85, "wood", "wooden box")

def frame(ctx, root, seed, n):
    k = 1 if n < 2 else 2; w, h, b = 0.170, 0.220, 0.016; m = ctx.mat("liv_brass" if k == 1 else "liv_black_wood"); tilt = 12; P = [hl.extrude("rim", hl.rounded_rect(w, h, 0.0015, 1), 0.013, (0, 0, h / 2), m, None, 0.0016, 2, plane="xz", holes=[hl.rounded_rect(w - 2 * b, h - 2 * b, 0.0008, 1)])]
    P.append(hl.extrude("mat", hl.rounded_rect(w - 2 * b + 0.004, h - 2 * b + 0.004, 0.0005, 1), 0.0016, (0, -0.0040, h / 2), ctx.mat("liv_mat_board"), None, 0.0004, 1, plane="xz", holes=[hl.rounded_rect(0.090, 0.120, 0.0005, 1)])); ph = hl.box("photo", (0.094, 0.001, 0.1253), (0, -0.0036, h / 2), ctx.mat(f"liv_photo_{k}"), None, 0); hl.uv_unit(ph, "y"); P.append(ph)
    P.append(hl.box("back", (w - 0.006, 0.003, h - 0.006), (0, -0.0010, h / 2), ctx.mat("liv_black_wood"), None, 0.0005)); g = hl.box("glass", (w - 2 * b + 0.002, 0.0015, h - 2 * b + 0.002), (0, -0.0078, h / 2), ctx.mat("liv_glass_pane"), None, 0); P.append(g)
    o = join_at(P, "frame_body", root, rot=(-tilt, 0, 0)); o.location = (0, -0.030, 0.0030); s = hl.box("strut", (0.034, 0.0022, 0.150), (0, 0.044, 0.0725), ctx.mat("liv_black_wood"), root, 0.0006, rot=(18, 0, 0)); hl.join([o, s], "frame_body")
    a = math.radians(tilt); ctx.col(root, (w, 0.014, h), (0, -0.034 + math.sin(a) * h / 2, h / 2 * math.cos(a) + 0.002), (-tilt, 0, 0)); ctx.col(root, (0.034, 0.004, 0.150), (0, 0.044, 0.0745), (18, 0, 0)); return _prop(ctx, root, 0.45, "wood", "photo", breakable=True)

def stones(ctx, root, seed, n):
    z = 0; P = []
    for i, (a, b, c) in enumerate(((0.062, 0.045, 0.021), (0.046, 0.036, 0.017), (0.030, 0.026, 0.012))):
        o = hl.sphere("pebble", 1, (0.003 * (i % 2), 0.002 * i, z + c), ctx.mat("liv_limestone" if i != 1 else "liv_concrete_pot"), None, 40, (a, b, c)); co = np.array([v.co for v in o.data.vertices]); k = 1 + 0.05 * noise(co, 22, i + 4)[:, None]
        for v, q in zip(o.data.vertices, co * k): v.co = q
        u = o.data.uv_layers[0].data; t = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", t); u.foreach_set("uv", t * np.float32((a * b * c) ** (1 / 3)))          # hl.sphere maps the ball of 1 m: back to metres of the stone
        z += 2 * c - 0.0012; P.append(o); ctx.col(root, (a * 1.6, b * 1.6, 2 * c - 0.002), (0, 0, z - c))
    join_at(P, "stones_body", root); return _prop(ctx, root, 0.75, "stone", "stones")

def basket(ctx, root, seed, n):
    m = ctx.mat("liv_seagrass"); r0, r1, h = 0.180, 0.215, 0.330; N = 60; K = 22; V, F, UV = [], [], []
    for inner in (0, 1):
        for j in range(K + 1):
            z = h * j / K; r = r0 + (r1 - r0) * math.sin(j / K * 1.75) / math.sin(1.75) * 1.0 + 0.010 * math.sin(math.pi * j / K) - inner * 0.008
            for i in range(N): a = 2 * math.pi * i / N; w = r + 0.0035 * math.sin(3 * a + 2.0 * j / K) + 0.0022 * math.sin(math.pi * 2 * j / 2.2 + (i % 2) * math.pi) * (1 - inner); V.append((w * math.cos(a), w * math.sin(a), max(z, 0.004 * inner + 0.002)))
        b = inner * (K + 1) * N
        for j in range(K):
            for i in range(N): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if inner else q; F.append([b + y * N + x % N for x, y in q]); UV += [(x / N * 1.28, y / K * h) for x, y in q]
    P = [np_mesh("wall", np.array(V), F, UV, m, None)]
    for z, r in ((h, r1 + 0.002), (0.0092, r0 - 0.002)): P.append(hl.sweep("rim", [((r - 0.003) * math.cos(a), (r - 0.003) * math.sin(a), z + 0.002 * math.sin(5 * a)) for a in [2 * math.pi * i / 64 for i in range(64)]], hl.circle(0.0085, 10, 0.0070), mat=m, closed=True))
    P.append(hl.lathe("floor", [(0, 0.0015), (r0 - 0.004, 0.0015), (r0 - 0.004, 0.009), (0, 0.009)], mat=m, n=48))
    for s in (-1, 1): P.append(hl.tube("handle", [(0.055 * k, s * (r1 + 0.004 + 0.012 * (abs(k) < 1)), h + z) for k, z in ((-1, -0.035), (-0.95, 0.02), (-0.5, 0.062), (0.5, 0.062), (0.95, 0.02), (1, -0.035))], 0.0085, mat=m, n=10, fillet=0.03))
    join_at(P, "basket_body", root); ctx.col(root, (0.33, 0.33, 0.010), (0, 0, 0.005))
    for i in range(10): a = 2 * math.pi * i / 10; ctx.col(root, (0.008, 0.14, h), (0.203 * math.cos(a), 0.203 * math.sin(a), h / 2), (0, 6, 36 * i))
    return _prop(ctx, root, 1.1, "fabric", "basket")

def umbrella_stand(ctx, root, seed, n):
    m = ctx.mat("liv_ceramic_white"); r, h = 0.108, 0.46; P = [hl.lathe("stand", [(0, 0.004), (0.094, 0.004), (0.098, 0.0), (0.103, 0.004), (0.104, 0.020), (0.101, 0.035), (r - 0.002, 0.10), (r, 0.30), (r - 0.003, h - 0.03), (r + 0.003, h - 0.012), (r + 0.004, h - 0.004), (r, h), (r - 0.007, h - 0.003), (r - 0.010, h - 0.03), (r - 0.010, 0.020), (0, 0.018)], mat=m, n=72)]
    join_at(P, "stand_body", root); ctx.col(root, (0.19, 0.19, 0.018), (0, 0, 0.009))
    for i in range(12): a = 2 * math.pi * i / 12; ctx.col(root, (0.010, 0.058, h), ((r - 0.005) * math.cos(a), (r - 0.005) * math.sin(a), h / 2), (0, 0, 30 * i))
    return _prop(ctx, root, 4.2, "ceramic", "umbrella stand")

def umbrella(ctx, root, seed, n):
    """Furled umbrella standing on its tip, crook handle of walnut."""
    cl = ctx.mat(["liv_linen_blue", "liv_wool_charcoal"][n % 2]); wd, br = ctx.mat("liv_walnut"), ctx.mat("liv_steel"); N, K = 48, 26; V, F, UV = [], [], []; L0, L1 = 0.075, 0.640
    for j in range(K + 1):
        t = j / K; z = L0 + (L1 - L0) * t; r = 0.0070 + 0.0190 * math.sin(math.pi * min(1, t * 0.62 + 0.10)) ** 0.8 * (1 - 0.35 * max(0, t - 0.80) / 0.2) if t < 0.985 else 0.012
        for i in range(N): a = 2 * math.pi * i / N; k = 1 + 0.20 * math.sin(8 * a + 2.6 * t) ** 3 + 0.05 * math.sin(3 * a + 9 * t); q = a + 1.5 * t; V.append((r * k * math.cos(q), r * k * math.sin(q), z))
    for j in range(K):
        for i in range(N): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([y * N + x % N for x, y in q]); UV += [(x / N * 0.16, y / K * 0.565) for x, y in q]
    F.append([K * N + i for i in range(N)]); UV += [(0, 0)] * N; P = [np_mesh("canopy", np.array(V), F, UV, cl, None, angle=70), hl.lathe("tip", [(0, 0.0), (0.0030, 0.0008), (0.0046, 0.010), (0.0052, 0.060), (0.0090, 0.072), (0.0085, 0.080), (0, 0.082)], mat=br, n=16), hl.cyl("shaft", 0.0045, 0.12, (0, 0, 0.625), br, None, 0.0005, 14)]
    P.append(hl.lathe("collar", [(0.0045, 0.690), (0.0098, 0.691), (0.0100, 0.704), (0.0045, 0.705)], mat=ctx.mat("liv_brass"), n=20)); crook = [(0, 0, 0.700), (0, 0, 0.770)] + [(0.032 - 0.032 * math.cos(math.radians(a)), 0, 0.800 + 0.032 * math.sin(math.radians(a))) for a in range(0, 200, 15)]; P.append(wood_sweep("crook", crook, 0.018, 0.018, wd, None, 0.0088, up=(0, 1, 0), segs=5, seed=4))
    P.append(hl.lathe("strap", [(0.0245, 0.40), (0.0258, 0.400), (0.0258, 0.418), (0.0245, 0.418), (0.0245, 0.40)], mat=cl, n=40)); P.append(hl.sphere("snap", 0.0042, (0.0258, 0, 0.409), br, None, 12, (0.4, 1, 1)))
    join_at(P, "umbrella_body", root); ctx.col(root, (0.040, 0.040, 0.60), (0, 0, 0.365)); ctx.col(root, (0.012, 0.012, 0.83), (0, 0, 0.415)); return _prop(ctx, root, 0.52, "fabric", "umbrella")

def keys(ctx, root, seed, n):
    st, br = ctx.mat("liv_steel"), ctx.mat("liv_brass"); P = [hl.tube("ring", [(0.0135 * math.cos(a), 0.0135 * math.sin(a), 0.0014 + 0.0006 * math.sin(a)) for a in [2 * math.pi * i / 36 for i in range(36)]], 0.0009, mat=st, n=8, closed=True)]
    for i, (rot, m, L) in enumerate(((10, br, 0.032), (52, st, 0.029), (-38, br, 0.026))):
        head = hl.extrude("head", hl.circle(0.0115, 20, 0.0100), 0.0020, (0, 0, 0), m, None, 0.0004, holes=[hl.circle(0.0028, 10)]); bl = [(-0.0038, 0.008), (0.0038, 0.008)]; y = 0.010
        while y < L + 0.008: bl += [(0.0038 - 0.0014 * ((len(bl) // 2) % 3) * 0.7, y), (0.0026, y + 0.0014)]; y += 0.0030
        bl += [(0.0012, L + 0.0115), (-0.0038, L + 0.0085)]; blade = hl.extrude("blade", bl, 0.0019, (0, 0, 0), m, None, 0.0002, 1); k = join_at([head, blade], "key"); a = math.radians(rot); k.rotation_euler = (0, math.radians(3 * (i - 1)), a); k.location = (-math.sin(a) * 0.0215, math.cos(a) * 0.0215, 0.0004 + 0.0021 * i); P.append(k)
    fob = softbox("fob", (0.021, 0.062, 0.0050), 0.0020, 0.006, 2, None, ctx.mat("liv_leather"), None, (0.012, -0.047, 0.0028), (0, 0, 14)); P += [fob, hl.cyl("rivet", 0.0030, 0.0012, (0.0068, -0.0245, 0.0050), br, None, 0.0004, 14)]
    join_at(P, "keys_body", root); ctx.col(root, (0.050, 0.110, 0.008), (0, -0.010, 0.004)); return _prop(ctx, root, 0.075, "metal", "keys")

def hat(ctx, root, seed, n):
    straw, rib = ctx.mat("liv_straw"), ctx.mat("liv_ribbon"); out = [(0.0, 0.1120), (0.050, 0.1115), (0.069, 0.1060), (0.0785, 0.0900), (0.0830, 0.0500), (0.0865, 0.0140), (0.0935, 0.0052), (0.1200, 0.0034), (0.1500, 0.0040), (0.1650, 0.0058)]; inn = [(0.1652, 0.0030), (0.1500, 0.0012), (0.1200, 0.0006), (0.0920, 0.0016), (0.0835, 0.0130), (0.0800, 0.0500), (0.0755, 0.0880), (0.0665, 0.1030), (0.050, 0.1085), (0.0, 0.1090)]
    f = lambda p: hl.catmull([(r, z, 0) for r, z in p], 3); P = [hl.lathe("straw", [(max(r, 0), z) for r, z, _ in f(out) + f(inn)], mat=straw, n=72), hl.lathe("ribbon", [(0.0840, 0.0440), (0.0862, 0.0438), (0.0884, 0.0160), (0.0868, 0.0155), (0.0840, 0.0440)], mat=rib, n=72)]
    P.append(hl.box("bow", (0.004, 0.030, 0.024), (0.0872, 0, 0.0300), rib, None, 0.0014, 2, (0, -5, 0)))
    for o in P:
        for v in o.data.vertices:                              # pinched crown, a brim that dips in front and rises at the sides
            c = v.co; r = math.hypot(c.x, c.y); k = min(1, max(0, (c.z - 0.055) / 0.055)); c.z -= k * 0.020 * math.exp(-(c.y / 0.021) ** 2) * math.exp(-(c.x / 0.060) ** 4); c.y *= 1 - 0.10 * k; c.z += 0.0085 * max(0, (r - 0.092) / 0.073) ** 1.4 * (1 - math.cos(2 * math.atan2(c.y, c.x))) / 2
    join_at(P, "hat_body", root); ctx.col(root, (0.130, 0.120, 0.006), (0, 0, 0.099))
    for i in range(8): a = math.pi / 4 * i; ctx.col(root, (0.006, 0.066, 0.082), (0.084 * math.cos(a), 0.084 * math.sin(a), 0.047), (0, 0, 45 * i)); ctx.col(root, (0.070, 0.100, 0.005), (0.128 * math.cos(a), 0.128 * math.sin(a), 0.0030), (0, 0, 45 * i))
    return _prop(ctx, root, 0.12, "fabric", "straw hat")

TOTE_STRAP = 0.6050

def tote(ctx, root, seed, n):
    w, h, t = 0.350, 0.380, 0.050; cloth, strap = ctx.mat("liv_linen_oat"), ctx.mat("liv_leather_dark"); top = TOTE_STRAP + 0.0011
    def form(p):
        q = p.copy(); k = np.clip(p[:, 2] / h + 0.5, 0, 1); u = p[:, 0] / (w / 2); side = np.sign(p[:, 1]); q[:, 1] *= (1 - 0.80 * k ** 1.6) * (1 - 0.55 * np.abs(u) ** 3); fold = noise(p, (15, 1, 4), 5) * 0.0070 + noise(p, (34, 1, 9), 6) * 0.0022; q[:, 1] += fold * (0.35 + 0.65 * np.abs(2 * k - 1)) + side * 0.0040 * noise(p + side[:, None], (8, 1, 8), 7); q[:, 0] *= 1 - 0.035 * np.sin(k * math.pi); q[:, 2] -= 0.014 * k ** 6 * np.cos(u * math.pi / 2) * (np.abs(u) < 0.45) + 0.010 * k ** 4 * np.abs(u) ** 2; return q
    P = [softbox("bag", (w, t, h), 0.0055, 0.016, 2, form, cloth, None, (0, 0, h / 2 + 0.0005), seed=3)]
    for s in (-1, 1):
        y = s * 0.0078; path = hl.catmull([(-0.082, y, h - 0.075), (-0.080, y, h - 0.012), (-0.062, y, h + 0.060), (-0.030, y * 0.8, h + 0.160), (-0.013, y * 0.6, top - 0.008), (0, y * 0.55, top), (0.013, y * 0.6, top - 0.008), (0.030, y * 0.8, h + 0.160), (0.062, y, h + 0.060), (0.080, y, h - 0.012), (0.082, y, h - 0.075)], 6)
        P.append(hl.sweep("strap", path, hl.rounded_rect(0.0024, 0.024, 0.0010, 2), mat=strap, up=(0, 1, 0)))
        for x in (-0.081, 0.081): P += [hl.sphere("rivet", 0.0042, (x, y + s * 0.0014, h - 0.060 + z), ctx.mat("liv_brass"), None, 12, (1, 0.4, 1)) for z in (0, 0.022)]
    join_at(P, "tote_body", root); ctx.col(root, (w - 0.02, 0.034, h - 0.02), (0, 0, h / 2)); ctx.col(root, (0.030, 0.026, 0.0040), (0, 0, TOTE_STRAP + 0.0020))
    for s in (-1, 1): ctx.col(root, (0.005, 0.022, 0.150), (s * 0.034, 0, h + 0.130), (0, -s * 20, 0))
    return _prop(ctx, root, 0.62, "fabric", "tote bag")

KINDS = {f.__name__: f for f in (tray, candle, taper, coaster, magazine, beads, arch, knot, box, frame, stones, basket, umbrella_stand, umbrella, keys, hat, tote)}

KEEP = {"tray": 0.6, "taper": 0.40, "coaster": 0.6, "beads": 0.42, "arch": 0.35, "knot": 0.5, "stones": 0.32, "basket": 0.42, "umbrella_stand": 0.6, "umbrella": 0.6, "hat": 0.42, "tote": 0.5}          # share of the triangles that stays

@lean.on
def build(ctx, seed=0, kind="tray", n=0):
    return thin(KINDS[kind](ctx, ctx.root(kind), seed, n), KEEP.get(kind, 1))
