"""Things of the children. kind: bricks (n loose building bricks over `spread` metres, every one a prop), brick_house (half built), car (model 0 sedan, 1 pickup, 2 van, 3 racer; color 0..3),
bear (color 0..1, lying), crayons (n), crayon_box, drawing (art 0 house, 1 rainbow, 2 dino; curl)."""
from small_home_common import *
META = {"id": "toys", "size": [0.35, 0.35, 0.03], "room": "f2_kid"}
BC = ["brickred", "brickyellow", "brickblue", "brickgreen", "brickwhite", "brickgrey", "brickorange", "brickblack"]; PITCH, BH = 0.008, 0.0096

def brick(k, nx, ny, col, h=BH, studs=True, hollow=True):
    """Building brick, bottom at z = 0, long side along x. The underside is open with its tubes."""
    w, d, t = nx * PITCH - 0.0002, ny * PITCH - 0.0002, 0.0013; P = []
    if hollow:
        o = hl.box("b", (w, d, h), (0, 0, h / 2), bev=0.00022, segs=1); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); f = min(bm.faces, key=lambda f: f.calc_center_median().z - f.calc_area() * 1e3); r = bmesh.ops.inset_region(bm, faces=[f], thickness=t); ex = bmesh.ops.extrude_discrete_faces(bm, faces=[f]); bmesh.ops.translate(bm, vec=(0, 0, h - t), verts=ex["faces"][0].verts[:]); bm.to_mesh(o.data); bm.free(); hl.smooth(o, 30); P.append(o)
        for i in range(1, nx):
            for j in range(1, ny): P.append(hl.cyl("tube", 0.00325, h - 0.0012, ((i - nx / 2) * PITCH, (j - ny / 2) * PITCH, 0.0002), n=9, bev=0))
    else: P.append(hl.box("b", (w, d, h), (0, 0, h / 2), bev=0.00022, segs=1))
    if studs:
        for i in range(nx):
            for j in range(ny): P.append(hl.lathe("stud", [(0.0024, 0), (0.0024, 0.0015), (0.00215, 0.0018), (0, 0.0018)], ((i + 0.5 - nx / 2) * PITCH, (j + 0.5 - ny / 2) * PITCH, h - 0.00002), n=8))
    o = hl.join(P, "brick"); return k.c(o, col)

def bricks(ctx, k, root, n=8, spread=0.35, **_):
    r = k.r; S = [(4, 2), (4, 2), (2, 2), (2, 2), (3, 2), (6, 2), (2, 1), (4, 1), (1, 1), (4, 2)]; spots = []
    for i in range(n):
        nx, ny = r.choice(S); h = BH if r.random() < 0.8 else BH / 3; o = brick(k, nx, ny, r.choice(BC[:7] if r.random() < 0.9 else BC), h); w = r.random(); rot = (0, 0, 0) if w < 0.42 else (180, 0, 0) if w < 0.66 else (90, 0, 0) if w < 0.86 or h < BH else (0, 90, 0); pose(o, rot); center(o)
        for t in range(60):
            a, q = r.uniform(0, 6.283), spread / 2 * r.random() ** 0.62; p = (q * math.cos(a), q * math.sin(a)); rad = 0.55 * math.hypot(nx * PITCH, ny * PITCH) + 0.002
            if all(math.dist(p, s[:2]) > rad + s[2] for s in spots): break
        spots.append((*p, rad)); k.child(root, o, f"brick_{i}", 0.0003 * nx * ny * (1 if h == BH else 0.45), "plastic", (p[0], p[1], 0), (0, 0, r.uniform(0, 360)), "brick", "hull", friction=0.32, behavior=["use_target", "use_brick"])
    return root

def brick_house(ctx, k, root, **_):
    r = k.r; P = []; top_row = lambda x, y: 4 if x >= 8 else 5 if x >= 6 else 6 if x >= 4 else 7; base = brick(k, 12, 10, "brickgreen", BH / 3, True, False); base.data.transform(Matrix.Translation((0, 0, GAP))); P.append(base); z0 = GAP + BH / 3
    for row in range(8):
        off = 2 * (row % 2); top = [12, 12, 12, 12, 12, 10, 8, 4][row]; put = lambda nx, ny, x, y, c: (lambda o: (o.data.transform(Matrix.Translation(((x + nx / 2 - 6) * PITCH, (y + ny / 2 - 5) * PITCH, z0 + row * BH))), P.append(o)))(brick(k, nx, ny, c, BH, row >= top_row(x, y), False))
        x = 0
        while x < top:
            L = min(r.choice([2, 4, 4, 3]) if x or not off else 2, top - x)
            if L >= 1 and not (row < 5 and 7 <= x < 10): put(L, 2, x, 8, r.choice(["brickred", "brickred", "brickwhite", "brickyellow"]))
            x += L
        y = 0
        while y < 8:
            L = min(r.choice([2, 4]), 8 - y)
            if row < 7 - y * 0.35 and not (row in (2, 3) and y == 2):
                o = brick(k, L, 2, r.choice(["brickred", "brickwhite", "brickblue"]), BH, row >= int(6.99 - y * 0.35), False); o.data.transform(Matrix.Translation(((1 - 6) * PITCH, (y + L / 2 - 5) * PITCH, z0 + row * BH)) @ Matrix.Rotation(math.pi / 2, 4, "Z")); P.append(o)
            y += L
    o = hl.join(P, "house"); join_at([o], "brick_house", root); w, d = 12 * PITCH, 10 * PITCH; k.cols(root, ((w, d, BH / 3), (0, 0, GAP + BH / 6)), ((w, 2 * PITCH, 7 * BH), (0, 4 * PITCH, z0 + 3.5 * BH)), ((2 * PITCH, 8 * PITCH, 5 * BH), (-5 * PITCH, -PITCH, z0 + 2.5 * BH))); return k.prop(root, 0.085, "plastic", "brick house", "compound")

def car(ctx, k, root, model=None, color=None, **_):
    m = (k.seed if model is None else model) % 4; c = ["carred", "carblue", "caryellow", "cargreen"][(k.seed // 4 + m if color is None else color) % 4]; L = 0.073; W = 0.0295; wr = [0.0053, 0.0062, 0.0056, 0.0058][m]; ax = [(-0.0225, 0.0215), (-0.0225, 0.0225), (-0.0235, 0.0220), (-0.0240, 0.0205)][m]
    # top line of the body and of the cabin along y (front = -y): height, half width
    body = [[(-.5, .0070, .80), (-.485, .0105, .90), (-.42, .0128, .97), (-.22, .0145, 1), (-.16, .0150, 1), (.0, .0152, 1), (.28, .0152, 1), (.36, .0150, 1), (.46, .0138, .97), (.5, .0095, .88)], [(-.5, .0080, .84), (-.485, .0125, .93), (-.42, .0150, .98), (-.20, .0162, 1), (.0, .0165, 1), (.3, .0165, 1), (.47, .0162, .99), (.5, .0120, .95)], [(-.5, .0080, .84), (-.485, .0130, .93), (-.43, .0160, .98), (-.3, .0170, 1), (.0, .0172, 1), (.3, .0172, 1), (.485, .0170, .98), (.5, .0125, .95)], [(-.5, .0035, .62), (-.46, .0058, .80), (-.30, .0098, .90), (-.12, .0125, .97), (.05, .0135, 1), (.25, .0140, 1), (.42, .0140, .98), (.5, .0110, .90)]][m]
    cab = [[(-.185, .0, 1), (-.055, .0092, .84), (.03, .0100, .82), (.17, .0092, .82), (.30, .0, .96)], [(-.215, .0, 1), (-.115, .0112, .86), (.02, .0116, .85), (.075, .0106, .86), (.095, .0, .96)], [(-.37, .0, .98), (-.255, .0125, .90), (.0, .0135, .88), (.40, .0130, .89), (.47, .0, .97)], [(-.09, .0, .60), (.0, .0070, .50), (.10, .0078, .48), (.26, .0, .60)]][m]
    z0 = 0.0036; rings = []
    for y, h, w in body:
        q = []; hw = W / 2 * w
        for a, b in ((-.90, 0), (-1, .16), (-1.0, .55), (-.965, .84), (-.86, 1.0), (-.4, 1.03), (.4, 1.03), (.86, 1.0), (.965, .84), (1.0, .55), (1, .16), (.90, 0)): q.append((a * hw, y * L, z0 + max(h - z0, 0.001) * b))
        rings.append(q)
    o = loft("body", rings, angle=38); k.c(o, c); P = [o]; ztop = lambda y: np.interp(y, [b[0] for b in body], [z0 + (b[1] - z0) * 1.02 for b in body]); g = []
    for y, h, w in cab: base = ztop(y); hw = W / 2 * 0.93; q = [(-hw, y * L, base - 0.0012), (-hw * (1 - (1 - w) * 0.10), y * L, base + h * 0.08), (-hw * w, y * L, base + h * 0.86), (-hw * w * 0.80, y * L, base + h), (hw * w * 0.80, y * L, base + h), (hw * w, y * L, base + h * 0.86), (hw * (1 - (1 - w) * 0.10), y * L, base + h * 0.08), (hw, y * L, base - 0.0012)]; g.append(q)
    ca = loft("cabin", g, angle=30); k.c(ca, "glassdark"); hr = max(h for _, h, _ in cab); k.c(ca, c, faces=lambda n, q: (n[:, 2] > 0.80) & (q[:, 2] > np.max(q[:, 2]) - 0.0022)); P.append(ca)
    for s in (-1, 1):
        for y in ([cab[1][0] + 0.005, (cab[1][0] + cab[-2][0]) / 2 + 0.01, cab[-2][0] - 0.005] if m != 3 else []): b0 = ztop(y); w1 = np.interp(y, [q[0] for q in cab], [q[2] for q in cab]); hh = np.interp(y, [q[0] for q in cab], [q[1] for q in cab]); P.append(k.c(hl.tube("post", [(s * W / 2 * 0.932, y * L, b0), (s * W / 2 * (w1 + 0.004), y * L, b0 + hh * 0.86), (s * W / 2 * w1 * 0.80, y * L, b0 + hh * 1.005)], 0.00055, n=5), c))
        for y in ax: P += [k.c(hl.cyl("tyre", wr, 0.0052, (s * (W / 2 - 0.0021), y, wr), None, None, 0.0009, 12, axis="x", origin="center"), "blackmatte"), k.c(hl.cyl("rim", wr * 0.62, 0.0056, (s * (W / 2 - 0.0021), y, wr), None, None, 0.0006, 10, axis="x", origin="center"), "silver"), k.c(hl.cyl("arch", wr * 1.17, 0.0010, (s * (W / 2 - 0.0002), y, wr + 0.0003), None, None, 0, 14, axis="x", origin="center"), "blackmatte")]
        fz = z0 + (body[1][1] - z0) * 0.72; P.append(k.c(hl.cyl("lamp", 0.0017, 0.0012, (s * W * 0.33, -L * 0.488, fz), None, None, 0.0003, 8, axis="y"), "shine")); P.append(k.c(hl.box("tail", (0.0042, 0.0010, 0.0018), (s * W * 0.34, L * 0.495, z0 + (body[-2][1] - z0) * 0.70), None, None, 0.0003, 1), "redlens"))
    P += [k.c(hl.box("bumper", (W * 0.86, 0.0016, 0.0020), (0, y * L, z0 + 0.0016), None, None, 0.0006, 1), "silver") for y in (-.500, .500)]; P.append(k.c(hl.box("grille", (W * 0.36, 0.0010, 0.0024), (0, -L * 0.4965, z0 + 0.0042), None, None, 0.0003, 1), "black")); P.append(k.c(hl.box("under", (W * 0.82, L * 0.92, 0.0012), (0, 0, z0 - 0.0001), None, None, 0.0003, 1), "black"))
    if m == 1: P.append(k.c(hl.box("bed", (W * 0.80, L * 0.33, 0.0008), (0, L * 0.295, ztop(.3) + 0.0002), None, None, 0), "blackmatte")); P += [k.c(hl.box("wall", s, p, None, None, 0.0005, 1), c) for s, p in (((0.0016, L * 0.385, 0.0036), (W * 0.445, L * 0.295, ztop(.3) + 0.0014)), ((0.0016, L * 0.385, 0.0036), (-W * 0.445, L * 0.295, ztop(.3) + 0.0014)), ((W * 0.9, 0.0016, 0.0036), (0, L * 0.482, ztop(.3) + 0.0014)))]
    if m == 3: P.append(k.c(hl.box("wing", (W * 0.94, 0.0070, 0.0010), (0, L * 0.455, 0.0205), None, None, 0.0004, 1), "white")); P += [k.c(hl.box("post", (0.0009, 0.004, 0.007), (s * W * 0.3, L * 0.45, 0.0172), None, None, 0.0002, 1), "white") for s in (-1, 1)]
    if m in (0, 3): P += [k.c(hl.box("stripe", (0.0032, L * 0.24, 0.0003), (x, -L * 0.30, ztop(-.30) + 0.00015), None, None, 0, rot=(math.degrees(math.atan2(ztop(-.18) - ztop(-.42), L * 0.24)), 0, 0)), "white") for x in (-0.0028, 0.0028)]
    o = hl.join(P, "car"); worn = [k.c(blob("chip", 0.0006, (s * W * 0.47, k.r.uniform(-.40, .40) * L, k.r.uniform(.008, .0125)), 6, (0.25, 1.4, 0.8)), "silver") for s in (-1, 1) for _ in range(3)]; o = hl.join([o] + worn, "car"); bake(o); o.data.transform(Matrix.Translation((0, 0, GAP))); o.data.update(); join_at([o], "toy_car", root); H = coords_max(root); k.cols(root, ((W, L, 0.011), (0, 0, wr * 0.75 + 0.0055 + GAP)), ((W * 0.85, L * 0.42, H - 0.012), (0, 0.004, 0.012 + (H - 0.012) / 2)), *[((W, 0.0062, wr * 1.5), (0, y, wr * 0.75 + GAP)) for y in ax]); return k.prop(root, 0.042, "metal", "toy car", "compound", friction=0.10, rolls=True, com=[0, 0, 0.008])

def coords_max(root): return max(float(coords(o)[:, 2].max()) for o in hl.walk(root) if o.type == "MESH")

def bear(ctx, k, root, color=0, lying=False, **_):
    """Worn soft bear: ellipsoids grown together, plush, stitched nose."""
    E = [((0, 0, .088), (.074, .064, .086)), ((0, -.004, .045), (.078, .072, .046)), ((0, -.010, .212), (.071, .064, .062)), ((0, -.066, .197), (.030, .029, .024))]
    for s in (-1, 1): E += [((s * .058, .004, .262), (.026, .013, .026)), ((s * .078, -.012, .128), (.029, .029, .036)), ((s * .103, -.032, .097), (.026, .029, .034)), ((s * .112, -.056, .070), (.026, .026, .026)), ((s * .062, -.062, .034), (.036, .054, .033)), ((s * .077, -.112, .036), (.031, .030, .036))]
    P = [hl.sphere("e", 1, c, None, None, 20, r) for c, r in E]; o = bake(hl.join(P, "bear")); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.0052; hl.apply_mods(o); m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.6; m.iterations = 9; hl.apply_mods(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, 3300 / max(1, hl.tris(o))); hl.apply_mods(o)
    c = coords(o); hl.smooth(o, 180); lean = 0.10 * math.sin(k.seed * 1.7 + 0.8); c = c * (1 + 0.020 * noise(c, 24, k.seed))[:, None]; up = np.clip((c[:, 2] - .15) / .06, 0, 1); ax_ = up * (0.16 + lean); y, z = c[:, 1].copy(), c[:, 2] - .16; rx = up * 0.16; c[:, 1] = y * np.cos(rx) - z * np.sin(rx); z = y * np.sin(rx) + z * np.cos(rx); x = c[:, 0].copy(); an = up * lean * 1.4; c[:, 0] = x * np.cos(an) + z * np.sin(an); c[:, 2] = np.where(up > 0, z * np.cos(an) - x * np.sin(an) + .16, c[:, 2]); c[:, 2] = np.maximum(c[:, 2], .004 + .002 * noise(c, 30, 2)); set_coords(o, c); fur = k.m(["shm_plush", "liv_teddy"][color % 2]); o.data.materials.clear(); o.data.materials.append(fur); hl.uv_box(o)
    bvh = BVH(o); parts = [o]
    def head(p): q = Vector(p); rx, an = -0.16, lean * 1.4; z = q.z - .16; y2 = q.y * math.cos(.16) - z * math.sin(.16); z2 = q.y * math.sin(.16) + z * math.cos(.16); return Vector((q.x * math.cos(an) + z2 * math.sin(an), y2, z2 * math.cos(an) - q.x * math.sin(an) + .16))
    def stick(p, d=(0, 1, 0)): h = bvh.ray_cast(head(p), Vector(d)); return h[0] or head(p)
    for s in (-1, 1): e = stick((s * .026, -.12, .222)); parts.append(k.c(blob("eye", .0062, e + Vector((0, .0016, 0)), 12), "blackgloss"))
    n = stick((0, -.13, .207)); parts.append(k.c(blob("nose", .0098, n + Vector((0, .0018, 0)), 12, (1.15, .75, .72)), "nose")); m0 = [stick((x, -.13, z)) + Vector((0, -.0006, 0)) for x, z in ((0, .200), (0, .1925))]; parts.append(k.c(hl.tube("mouth", [tuple(p) for p in m0], .0009, n=5), "nose"))
    for s in (-1, 1): parts.append(k.c(hl.tube("mouth", hl.catmull([tuple(stick((x, -.13, z)) + Vector((0, -.0005, 0))) for x, z in ((0, .1925), (s * .008, .1885), (s * .0145, .1915))], 3), .0009, n=5), "nose"))
    for s in (-1, 1): g = [[(bvh.ray_cast(Vector((s * .077 + .0205 * a, -.2, .036 + .0225 * b)), Vector((0, 1, 0)))[0] or Vector((s * .077, -.142, .036))) + Vector((0, -.0008, 0)) for a in np.array([-1, -.5, 0, .5, 1]) * math.sqrt(max(0, 1 - b * b * .92))] for b in (-1, -.6, 0, .6, 1)]; parts.append(k.scrap(sheet("sole", g, angle=80), "suede0", 0.06, keep=True))
    neck = [(0.055 * math.cos(a), -.004 + .051 * math.sin(a) - .006, .158 + .003 * math.sin(2 * a)) for a in np.arange(30) / 30 * 6.283]; rb = hl.sweep("ribbon", neck, hl.rounded_rect(.0022, .013, .0008, 1), closed=True); parts.append(k.c(rb, "crimson" if color % 2 == 0 else "navy")); f = lambda *q: [(a * 1.0, -.062 - b, .154 + c) for a, b, c in q]; parts += [k.c(ribbon("bow", f((0, 0, 0), (s * .016, .006, .010), (s * .032, .004, .008), (s * .034, .002, -.004), (s * .018, .004, -.006), (0, 0, 0)), .012, .0014, up=(0, 1, .2), steps=3), "crimson" if color % 2 == 0 else "navy") for s in (-1, 1)] + [k.c(blob("knot", .0062, (0, -.064, .154), 8), "crimson" if color % 2 == 0 else "navy")]
    o = bake(hl.join(parts, "bear")); pose(o, (-86, 0, 0) if lying else (0, 0, 0)); rest(o) if lying else None; press(o, 0.004); center(o); join_at([o], "bear", root); return k.prop(root, 0.30, "fabric", "bear", "hull")

def BVH(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([tuple(p) for p in coords(o)], [tuple(p.vertices) for p in o.data.polygons])

CR = ["red", "orange", "yellow", "green", "blue", "purple", "brown", "black"]
def _crayon(k, c, L):
    r = 0.0039; o = hl.lathe("crayon", [(0, 0), (r * 0.93, 0.0002), (r * 0.93, 0.004), (r, 0.0041), (r, L - 0.0125), (r * 0.93, L - 0.0124), (r * 0.90, L - 0.0095), (r * 0.42, L - 0.0006), (0, L)], n=12); k.c(o, CR[c]); k.wrap(o, "crayon", 0.0041, 0.0041 + 0.052, sub=(0.02, 1 - (c + 0.98) / 8, 0.98, 1 - (c + 0.02) / 8), faces=lambda n, q: (q[:, 2] > 0.0041) & (q[:, 2] < L - 0.0125) & (np.abs(n[:, 2]) < 0.5)); lv = o.data
    uv = uv_get(o); co = coords(o); l, lf, _, nn = loops(o); z = np.bincount(lf, co[l, 2]) / np.bincount(lf); on = ((z > 0.0041) & (z < L - 0.0125) & (np.abs(nn[:, 2]) < 0.5))[lf]; u0, v0, u1, v1 = RECT["crayon"]; ang = (np.degrees(np.arctan2(co[l, 0], -co[l, 1])) + 180) / 360; uv[on] = np.stack([u0 + (0.03 + 0.94 * np.clip((co[l, 2] - 0.0041) / (L - 0.0166), 0, 1)) * (u1 - u0), v1 - (c + 0.06 + 0.88 * np.abs(ang * 2 - 1)) / 8 * (v1 - v0)], 1)[on]; return uv_set(o, uv)          # the wrapper reads along the stick

def crayons(ctx, k, root, n=4, **_):
    spots = []
    for i in range(n):
        L = k.r.choice([0.090, 0.082, 0.070, 0.048]); o = _crayon(k, (k.seed * 3 + i * 5) % 8, L); pose(o, (-90, k.r.uniform(0, 360), 0)); center(o); d = 0 if n == 1 else 0.028 + 0.017 * i; a = i * 2.4 + k.r.uniform(-0.4, 0.4); k.child(root, o, f"crayon_{i}", 0.0048 * L / 0.09, "plastic", (d * math.cos(a), d * math.sin(a), 0), (0, 0, k.r.uniform(-9, 9) if n == 1 else k.r.uniform(0, 360) if i % 2 else math.degrees(a) + 90 + k.r.uniform(-25, 25)), "crayon", "hull", behavior="use_write")
    return root

def crayon_box(ctx, k, root, **_):
    w, d, h = 0.074, 0.028, 0.086; o = carton(k, "box", (w, d, h), 0.0008, 0.03, bulge=0.0014, seed=k.seed, skip="+z", at=(0, 0, 0), crush=0.0022); k.c(o, "yellow"); k.pic(o, "crayonbox", "-y", sub=(0, 0, 1, 0.80)); k.pic(o, "crayonbox", "y", sub=(0, 0, 1, 0.80)); P = [o]; i2 = carton(k, "in", (w - 0.0012, d - 0.0012, h - 0.001), 0.0006, 0.04, skip="+z", at=(0, 0, 0.0006)); i2.data.flip_normals(); P.append(k.c(i2, "board"))
    for i in range(24):
        if k.r.random() < 0.22: continue
        L = k.r.choice([0.090, 0.089, 0.088, 0.078]); c = _crayon(k, k.r.randrange(8), L); c.data.transform(Matrix.Translation((-w / 2 + 0.0052 + (i % 8) * 0.0091, -d / 2 + 0.0055 + (i // 8) * 0.0088, 0.0012)) @ Matrix.Rotation(k.r.uniform(0, 6.28), 4, "Z")); c.data.update(); P.append(_top(c, 0.055))
    P.append(k.c(sheet("lid", [[(x * w / 2, d / 2 + q * 0.012, h - 0.0010 + q * 0.040 - 0.006 * q * q) for x in (-1, -0.5, 0, 0.5, 1)] for q in (0, 0.35, 0.7, 1)], t=0.0005), "yellow")); o = hl.join(P, "box"); lay = k.seed % 2; pose(o, (-90, 0, 0) if lay else (0, 0, 0)); center(o); join_at([o], "crayon_box", root); return k.prop(root, 0.115, "cardboard", "crayons", "hull")

def _top(o, z):
    """Only what sticks out above z is kept: nobody sees the rest in the box."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) < z], context="FACES"); bm.to_mesh(o.data); bm.free(); return o

def drawing(ctx, k, root, art=None, curl=None, **_):
    a = (k.seed if art is None else art) % 3; cu = k.r.uniform(0.003, 0.009) if curl is None else curl; W, D = 0.279, 0.2155; s = k.seed; X, Y = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 10)); q = np.stack([X * W / 2, Y * D / 2, GAP + 0.0002 + cu * np.clip(X * (1 if s % 2 else -1) * 0.6 + Y * 0.6 - 0.15, 0, 1) ** 2 * 1.6 + 0.0012 * np.maximum(0, noise(np.stack([X.ravel() * 2, Y.ravel() * 2, 0 * X.ravel() + s], 1), 1, s)).reshape(X.shape)], 2)
    o = sheet("paper", q, t=0.00025, angle=60, side=1); k.c(o, "paper"); k.pic(o, f"drawing{a}", "z", rect=(-W / 2, W / 2, -D / 2, D / 2), faces=lambda n, c: n[:, 2] > 0.5); join_at([o], "drawing", root); k.cols(root, ((W, D, 0.0016), (0, 0, GAP + 0.0008))); return k.prop(root, 0.0045, "paper", "drawing", "compound", behavior=["use_target", "use_paper"])

def paper_plane(ctx, k, root, art=None, **_):
    """The dart every child folds, from a used sheet (one side is a drawing), its nose is blunt from the wall. Nose to -Y."""
    a = (k.seed if art is None else art) % 4; r = k.r; L, H, B = 0.140, 0.030, 0.066 + r.uniform(-0.004, 0.006); P = []; blunt = r.uniform(0.002, 0.009); up = [r.uniform(0.002, 0.012) for _ in range(2)]
    for s, lift in ((-1, up[0]), (1, up[1])):
        q = np.linspace(0, 1, 9)[:, None]; low = np.array([0, -L + blunt, 0.016]) * (1 - q) + np.array([0, L, 0.0]) * q; top = np.array([s * 0.0012, -L + blunt * 0.4, 0.027]) * (1 - q) + np.array([s * 0.0050, L, H]) * q; tip = np.array([s * 0.0060, -L + blunt * 0.4 + 0.004, 0.0275]) * (1 - q) + np.array([s * B, L, H + lift + 0.004]) * q
        body = np.stack([low, (low + top) / 2 + [s * 0.0010, 0, 0], top], 1); wing = np.stack([top + (tip - top) * w + [0, 0, 0.0022 * math.sin(3 * w + a) * w] for w in (0, 0.33, 0.66, 1)], 1); wing[:, -1, 2] += 0.004 * np.sin(q[:, 0] * 5 + r.uniform(0, 6)) * q[:, 0]
        for g, nm in ((body, "body"), (wing, "wing")): o = sheet(nm, g if s < 0 else g[:, ::-1], t=0.0005, angle=35); k.c(o, "paper"); P.append(o)
        if a < 3: k.pic(P[-1], f"drawing{a}", "z", rect=(-0.14, 0.14, -L, L), faces=lambda n, c: n[:, 2] > 0.3)
    o = bake(hl.join(P, "plane")); rest(o, com=(0, 0.010, 0.022)); center(o); join_at([o], "paper_plane", root); return k.prop(root, 0.0045, "paper", "paper plane", "hull", restitution=0.1)

KINDS = {f.__name__: f for f in (bricks, brick_house, car, bear, crayons, crayon_box, drawing, paper_plane)}
def build(ctx, seed=0, kind="bricks", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("toy_" + kind), **p)
