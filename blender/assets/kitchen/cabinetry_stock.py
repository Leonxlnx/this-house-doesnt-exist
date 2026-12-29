"""What stands in the cupboards: tins, packets, jars, bottles, spices, a basket, crockery and glasses. One prop per call, `kind` picks it, `n` the label or
the glaze. Origin on the bottom, front faces -Y. SIZE[kind] = (width, depth, height) for the layout. Printed art: cook/tools_b/cabinetry_goods.mjs.
Stands in until the topics packaged, tableware and cookware bring their own (see layout part cabinetry_stock).
"""
import sys, math, random, json
import bmesh, hl
from mathutils import Matrix, Vector, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "cabinetry_stock", "size": [0.19, 0.06, 0.28], "room": "f1_kitchen"}
SIZE = {"can": (0.074, 0.074, 0.110), "cereal": (0.190, 0.060, 0.277), "granola": (0.190, 0.060, 0.277), "cracker": (0.150, 0.053, 0.212), "spaghetti": (0.082, 0.034, 0.270), "tea": (0.120, 0.080, 0.128), "broth": (0.094, 0.058, 0.197),
        "flour": (0.140, 0.096, 0.215), "sugar": (0.130, 0.085, 0.165), "jar": (0.112, 0.112, 0.205), "jar_s": (0.092, 0.092, 0.135), "sauce": (0.084, 0.084, 0.165), "nut": (0.084, 0.084, 0.118), "oil": (0.072, 0.072, 0.285), "vinegar": (0.066, 0.066, 0.250),
        "spice": (0.045, 0.045, 0.104), "basket": (0.300, 0.210, 0.165), "plates": (0.272, 0.272, 0.086), "sides": (0.208, 0.208, 0.074), "bowls": (0.158, 0.158, 0.128), "mug": (0.118, 0.086, 0.094), "tumbler": (0.076, 0.076, 0.112), "wine": (0.082, 0.082, 0.206), "pitcher": (0.165, 0.115, 0.215), "canister": (0.120, 0.120, 0.185)}
_R = None
def region(name):
    """Label area as (u0, v0, u1, v1), a hair inside its edge."""
    global _R
    if _R is None: _R = json.load(open(hl.ROOT + "/assets-src/generated/b_cabinetry/goods.json"))
    x, y, w, h = _R[name]; e = 0.7; return ((x + e) / 2048, 1 - (y + h - e) / 2048, (x + w - e) / 2048, 1 - (y + e) / 2048)

def wrap(name, prof, reg, mat, parent, n=32, front=0.27, a0=0.0, a1=1.0):
    """Printed sleeve around +Z along prof [(r, z), ...]; `front` = the part of the label that looks to -Y."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); u0, v0, u1, v1 = reg; L = [0.0]
    for p, q in zip(prof, prof[1:]): L.append(L[-1] + math.dist(p, q))
    ang = lambda i: math.radians(-90) + 2 * math.pi * (a0 + (a1 - a0) * i / n - front); V = [[bm.verts.new((r * math.cos(ang(i)), r * math.sin(ang(i)), z)) for i in range(n + 1)] for r, z in prof]
    for k in range(len(prof) - 1):
        for i in range(n):
            f = bm.faces.new((V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l[uv].uv = (u0 + (u1 - u0) * a / n, v0 + (v1 - v0) * L[b] / L[-1])
    return hl.mesh_obj(name, bm, mat, parent, uv="keep")

def fill(ctx, reg, r, z0, z1, parent, n=24, tile=0.062):
    """Loose goods behind the glass: a cylinder that repeats one tile of the sheet, with an uneven top."""
    m = ctx.mat("cabinetry_goods"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); u0, v0, u1, v1 = region(reg); rows = max(1, round((z1 - z0) / tile)); per = max(2, round(2 * math.pi * r / tile)); n = per * max(3, round(n / per)); k = n // per
    top = [z1 + 0.004 * noise.noise(Vector((math.cos(6.283 * i / n) * 1.7, math.sin(6.283 * i / n) * 1.7, r * 90))) for i in range(n)]; P = lambda i, j: (r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), z0 + (top[i % n] - z0) * j / rows)
    for j in range(rows):
        for i in range(n):
            f = bm.faces.new([bm.verts.new(P(*q)) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]); a = (i % k) / k; b = (i % k + 1) / k
            for l, (s, t) in zip(f.loops, ((a, 0), (b, 0), (b, 1), (a, 1))): l[uv].uv = (u0 + (u1 - u0) * s, v0 + (v1 - v0) * t)
    c = [bm.verts.new((r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), top[i])) for i in range(n)]; f = bm.faces.new(c); 
    for l in f.loops: l[uv].uv = ((u0 + u1) / 2 + (u1 - u0) * 0.49 * l.vert.co.x / r, (v0 + v1) / 2 + (v1 - v0) * 0.49 * l.vert.co.y / r)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); return hl.mesh_obj("fill", bm, m, parent, uv="keep")

def carton(ctx, name, w, d, h, parent, opened=False, seed=0, tea=False):
    """Folded board box: printed front, back and sides, glued flaps on top; opened = two flaps up and the inner bag looks out."""
    m = ctx.mat("cabinetry_goods"); F = region(name + "_front"); G = F if tea else region(name + "_side"); q = random.Random(seed); o = hl.box(name, (w, d, h), (0, 0, h / 2), m, parent, 0.0011, 1); uv = o.data.uv_layers["UVMap"].data; c = (F[0] + (F[2] - F[0]) * 0.03, F[3] - (F[3] - F[1]) * 0.012)
    for f in o.data.polygons:
        n = f.normal; k = max(range(3), key=lambda i: abs(n[i])); s = 1 if n[k] > 0 else -1
        for li in f.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co + o.location - Vector((0, 0, h / 2)); t = p.z / h + 0.5
            if k == 1: a = 0.5 - s * p.x / w; uv[li].uv = (F[0] + (F[2] - F[0]) * a, F[1] + (F[3] - F[1]) * t)
            elif k == 0: a = 0.5 + s * p.y / d; uv[li].uv = (G[0] + (G[2] - G[0]) * a, G[1] + (G[3] - G[1]) * t)
            else: uv[li].uv = (c[0] + 0.002 * p.x / w, c[1] + 0.002 * p.y / d)
    P = [o]
    if opened:
        for s in (-1, 1):
            a = math.radians(q.uniform(48, 80)) * s; f = hl.box("flap", (w - 0.004, 0.0007, d * 0.62), (0, 0, 0), ctx.mat("cabinetry_board"), None, 0); f.data.transform(Matrix.Translation((0, 0, d * 0.31))); f.data.transform(Matrix.Rotation(-a, 4, "X")); f.location = (0, s * (d / 2 - 0.0004), h - 0.0006); f.parent = parent; P.append(f)
        secs = [(w - 0.010, d - 0.010, 0.008, h + 0.0004), (w - 0.016, d - 0.016, 0.008, h + 0.012), (w - 0.022, d * 0.42, 0.005, h + 0.026), (w - 0.030, d * 0.10, 0.002, h + 0.040)]
        P.append(cc.loft("bag", secs, ctx.mat("cabinetry_wax"), parent, seg=3, cap0=False, n=40, closed=False, fn=lambda k, i, co: co + Vector((0.0, 0.0050 * noise.noise(co * 55 + Vector((seed, 0, 0))), 0.0045 * noise.noise(co * 38) * (k > 0)))))
    return hl.join(P, name)

def sack(ctx, name, w, d, h, parent, seed=0, rolled=False):
    """Paper bag: soft block with pressed creases, top folded over (or rolled down when it is in use)."""
    m = ctx.mat("cabinetry_goods_matt"); F, G = region(name + "_front"), region(name + "_side"); hb = h * (0.80 if not rolled else 0.72); S = [(w * 0.965, d * 0.95, 0.006, 0.0), (w, d, 0.008, 0.004), (w * 1.012, d * 1.03, 0.012, hb * 0.35), (w * 1.0, d * 1.0, 0.010, hb * 0.80), (w * 0.99, d * 0.93, 0.008, hb), (w * 0.992, d * 0.40, 0.005, hb + d * 0.26), (w * 0.99, 0.010, 0.0025, hb + d * 0.42)]; e = 0.0015 if rolled else 0.0012
    def fn(k, i, co):
        a = 0.0022 * noise.noise(co * 42 + Vector((seed * 3.1, 0, 0))) + 0.0012 * abs(noise.noise(co * 95 + Vector((0, seed, 0)))); return co + Vector((a * (1 if co.x > 0 else -1), a * (1 if co.y > 0 else -1), 0)) if 0 < k < 6 else co
    o = cc.loft(name, S, m, parent, seg=2, n=56, fn=fn); top = hb + d * 0.42; uv = o.data.uv_layers["UVMap"].data; full = top * 1.10; c = (F[0] + 0.004, F[3] - 0.004)
    for f in o.data.polygons:
        n = f.normal; side = abs(n.x) > abs(n.y) * 1.4 and abs(n.z) < 0.75; s = (1 if n.x > 0 else -1) if side else (1 if n.y > 0 else -1)
        for li in f.loop_indices:
            p = o.data.vertices[o.data.loops[li].vertex_index].co; t = min(max(p.z / full, 0), 1); a = 0.5 + s * p.y / (d * 1.06) if side else 0.5 - s * p.x / (w * 1.04); a = min(max(a, 0.004), 0.996); Q = G if side else F; uv[li].uv = (Q[0] + (Q[2] - Q[0]) * a, Q[1] + (Q[3] - Q[1]) * t) if n.z > -0.8 else c
    f = hl.box("fold", (w * 0.988, 0.011 if rolled else 0.0065, 0.024), (0, -0.0065 if rolled else -0.0052, top - 0.0105), m, parent, 0.0028, 2)
    for l in f.data.uv_layers["UVMap"].data: l.uv = (F[0] + (F[2] - F[0]) * 0.5 + l.uv[0] * 0.02, F[3] - 0.006 - abs(l.uv[1]) * 0.01 % 0.01)
    P = [o, f]
    if rolled:
        for x in (-0.36, 0.36): P.append(hl.box("clip", (0.010, 0.016, 0.034), (w * x, -0.0060, top - 0.006), ctx.mat("cabinetry_maple"), parent, 0.0016, 2))
    return hl.join(P, name)

def round_box(ctx, r, h, parent, mat, n=30):
    """Tin: rolled rims, countersunk lid with two beads."""
    p = [(0, h - 0.0028), (r * 0.55, h - 0.0028), (r * 0.58, h - 0.0020), (r * 0.62, h - 0.0028), (r * 0.80, h - 0.0028), (r * 0.83, h - 0.0018), (r - 0.0034, h - 0.0034), (r - 0.0026, h - 0.0008), (r - 0.0012, h), (r + 0.0004, h - 0.0008), (r + 0.0005, h - 0.0026), (r - 0.0006, h - 0.0040), (r - 0.0006, 0.0040), (r + 0.0005, 0.0026), (r + 0.0004, 0.0008), (r - 0.0012, 0), (r - 0.0030, 0.0022), (0, 0.0022)]
    return hl.lathe("tin", p, mat=mat, parent=parent, n=n)

def lid(ctx, r, z, h, parent, mat, n=40, knurl=True):
    P = hl.lathe("lid", [(r, z), (r + 0.0004, z + 0.0008), (r + 0.0004, z + h - 0.0022), (r - 0.0004, z + h - 0.0008), (r - 0.0020, z + h), (r - 0.0050, z + h - 0.0003), (r - 0.0064, z + h - 0.0012), (0, z + h - 0.0012)], mat=mat, parent=parent, n=n); return P

def glass_jar(ctx, r, h, parent, neck=None, mat="cabinetry_glass"):
    """Single wall is enough for a thin material; heavy foot and lip are drawn."""
    n = neck or r * 0.86; p = [(0, 0.0012), (r * 0.72, 0.0012), (r * 0.80, 0), (r - 0.0030, 0.0008), (r, 0.0050), (r, h * 0.78), (r - 0.0010, h * 0.84), (n + 0.0010, h * 0.92), (n, h * 0.94), (n, h - 0.0010), (n - 0.0012, h), (n - 0.0026, h - 0.0010), (n - 0.0026, h * 0.93), (r - 0.0030, h * 0.83), (r - 0.0028, 0.0085), (r * 0.80, 0.0055), (0, 0.0055)]; return hl.lathe("glass", p, mat=ctx.mat(mat), parent=parent, n=36)

@lean.on
def build(ctx, seed=0, kind="can", n=0, opened=False, count=0):
    root = ctx.root(f"stock_{kind}"); w, d, h = SIZE[kind]; r = w / 2; q = random.Random(seed * 7 + n); M = ctx.mat; goods, gloss = M("cabinetry_goods"), M("cabinetry_goods_gloss"); C = lambda s, z=h / 2: ctx.col(root, s, (0, 0, z)); P = []

    def end(mass, mat, name, shape="cylinder"):           # one mesh per thing, several materials
        ms = [o for o in root.children if o.type == "MESH" and not o.name.startswith("col_")]
        if len(ms) > 1: hl.join(ms, kind)
        return kc.prop(ctx, root, mass, mat, name, shape)
    if kind == "can":
        nm = ("can_tomato", "can_beans", "can_chick", "can_soup")[n % 4]; P = [round_box(ctx, r - 0.0004, h, root, M("k_steel"))]; k = [(r - 0.0002, 0.0046), (r - 0.0002, h - 0.0046)]; P.append(wrap("label", k, region(nm), gloss, root, 30))
        hl.join(P, "can"); return end(0.48, "metal", ("crushed tomatoes", "black beans", "chickpeas", "tomato soup")[n % 4])
    if kind in ("cereal", "granola", "cracker", "spaghetti", "broth", "tea"):
        o = carton(ctx, kind, w, d, h, root, opened, seed, kind == "tea")
        if kind == "broth": hl.lathe("cap", [(0.0135, 0), (0.0135, 0.010), (0.0125, 0.0115), (0, 0.0115)], (0.018, 0, h - 0.0004), M("k_plastic_white"), root, 24)
        return end({"cereal": 0.46, "granola": 0.40, "cracker": 0.29, "spaghetti": 0.49, "broth": 1.0, "tea": 0.14}[kind], "cardboard", {"cereal": "honey oat rings", "granola": "maple granola", "cracker": "sea salt crackers", "spaghetti": "spaghetti", "broth": "vegetable broth", "tea": "breakfast tea"}[kind], "box")
    if kind in ("flour", "sugar"): sack(ctx, kind, w, d, h, root, seed, opened); return end(2.1 if kind == "flour" else 1.7, "cardboard", kind, "box")
    if kind in ("jar", "jar_s", "canister"):
        what = ("rice", "beans", "lentils", "oats", "pasta", "coffee")[n % 6]; big = kind != "jar_s"; hh = h - 0.020; glass_jar(ctx, r - 0.0010, hh, root, r * 0.90)
        fill(ctx, what, r - 0.0052, 0.0062, hh * q.uniform(0.52, 0.80), root); t = {"oats": 2, "rice": 3, "pasta": 4, "coffee": 5}.get(what); lid(ctx, r * 0.90 + 0.0022, hh - 0.013, 0.033 if big else 0.028, root, M("cabinetry_lid_oak" if kind == "jar" else "cabinetry_lid_steel"))
        if t is not None and big: a = 0.056 / (2 * math.pi * r); wrap("tag", [(r - 0.0006, h * 0.36), (r - 0.0006, h * 0.36 + 0.028)], region(f"tag_{t}"), M("cabinetry_goods_matt"), root, 8, front=a / 2, a0=0, a1=a)
        return end(0.9 if big else 0.4, "glass", f"jar of {what}")
    if kind in ("sauce", "nut"):
        k = 0.146 if kind == "sauce" else 0.100; body = M("cabinetry_sauce" if kind == "sauce" else "cabinetry_nut"); z = h - 0.016; nk = r * 0.80 if kind == "sauce" else r * 0.92
        hl.lathe(kind, [(0, 0.0015), (r * 0.80, 0.0015), (r * 0.86, 0), (r - 0.0014, 0.0030), (r - 0.0004, 0.0070), (r - 0.0004, h * 0.66), (r - 0.0030, h * 0.76), (nk + 0.0030, h * 0.84), (nk, h * 0.87), (nk, z), (0, z)], mat=body, parent=root, n=32)
        lo, hi = (0.020, 0.020 + 0.078) if kind == "sauce" else (0.014, 0.014 + 0.062); wrap("label", [(r, lo), (r, hi)], region("jar_" + kind), gloss, root, 40); lid(ctx, nk + 0.0018, h - 0.0165, 0.0165, root, M("cabinetry_lid_gold" if kind == "sauce" else "cabinetry_lid_red")); return end(0.95 if kind == "sauce" else 0.52, "glass", "marinara sauce" if kind == "sauce" else "peanut butter")
    if kind in ("oil", "vinegar"):
        o = [(0, 0.0030), (r * 0.62, 0.0030), (r * 0.84, 0), (r - 0.0012, 0.0024), (r, 0.0070), (r, h * 0.62), (r * 0.93, h * 0.69), (r * 0.62, h * 0.77), (r * 0.42, h * 0.83), (0.0135, h * 0.88), (0.0135, h * 0.915), (0.0150, h * 0.920), (0.0150, h * 0.932), (0.0130, h * 0.936), (0, h * 0.936)]; hl.lathe(kind, o, mat=M("cabinetry_bottle_green" if kind == "oil" else "cabinetry_bottle_red"), parent=root, n=32)
        k = 0.42 if kind == "oil" else 0.44; wrap("label", [(r + 0.0002, h * 0.13), (r + 0.0002, h * 0.13 + 2 * math.pi * r * k * (170 / 330 if kind == "oil" else 170 / 252))], region(kind), M("cabinetry_goods_matt"), root, 16, front=k / 2, a1=k)
        hl.lathe("cap", [(0.0145, h * 0.925), (0.0148, h * 0.935), (0.0148, h - 0.0020), (0.0135, h - 0.0004), (0.0120, h), (0, h)], mat=M("cabinetry_lid_black"), parent=root, n=28); return end(1.15 if kind == "oil" else 0.8, "glass", "olive oil" if kind == "oil" else "red wine vinegar")
    if kind == "spice":
        i = n % 8; g = region(f"spice_{i}"); band = (g[0] + 0.004, g[3] - 0.0030, g[0] + 0.008, g[3] - 0.0012); wrap("spice", [(r * 0.90, 0.0), (r - 0.0006, 0.0030), (r - 0.0006, h * 0.62), (r * 0.80, h * 0.72)], band, gloss, root, 24)
        k = 0.62; wrap("label", [(r - 0.0002, 0.016), (r - 0.0002, 0.016 + 0.052)], g, M("cabinetry_goods_matt"), root, 16, front=k / 2, a1=k); lid(ctx, r * 0.86, h * 0.72, h * 0.28, root, M("cabinetry_lid_black"), 28); return end(0.09, "glass", ("paprika", "cumin", "oregano", "black pepper", "cinnamon", "turmeric", "basil", "sea salt")[i])
    if kind == "basket":
        g = region("weave"); S = [(w * 0.88, d * 0.86, 0.030, 0.0), (w * 0.90, d * 0.88, 0.034, 0.006), (w * 0.96, d * 0.95, 0.038, h * 0.5), (w * 0.985, d * 0.98, 0.040, h - 0.006), (w, d, 0.042, h), (w * 0.985, d * 0.975, 0.038, h + 0.001), (w * 0.955, d * 0.94, 0.034, h - 0.008), (w * 0.90, d * 0.88, 0.030, 0.012)]
        o = cc.loft("basket", S, goods, root, seg=5, fn=lambda k, i, co: co * (1 + 0.004 * noise.noise(co * 40))); uv = o.data.uv_layers["UVMap"].data; per = 2 * (w + d) * 0.93; rep = 4
        for f in o.data.polygons:
            s0 = None
            for li in f.loop_indices:
                p = o.data.vertices[o.data.loops[li].vertex_index].co; a = (math.atan2(p.y / d, p.x / w) / (2 * math.pi)) % 1; s0 = a if s0 is None else s0; a = a + 1 if a - s0 < -0.5 else a - 1 if a - s0 > 0.5 else a; t = a * rep; base = math.floor(s0 * rep - 1e-4) if s0 is not None else 0; t = min(max(t - base, 0.0), 1.0); uv[li].uv = (g[0] + (g[2] - g[0]) * t, g[1] + (g[3] - g[1]) * min(max(p.z / (h * 1.02), 0.01), 0.99))
        hl.sweep("rim", [(x, y, h) for x, y in hl.rounded_rect(w * 0.988, d * 0.98, 0.040, 6)], hl.circle(0.0062, 8), (0, 0, 0), M("cabinetry_rattan"), root, True)
        for s in (-1, 1): hl.tube("handle", [(s * (w / 2 - 0.004), -0.034, h - 0.004), (s * (w / 2 + 0.004), -0.030, h + 0.026), (s * (w / 2 + 0.006), 0, h + 0.034), (s * (w / 2 + 0.004), 0.030, h + 0.026), (s * (w / 2 - 0.004), 0.034, h - 0.004)], 0.0048, mat=M("cabinetry_rattan"), parent=root, n=8, fillet=0.010)
        cc.loft("cloth", [(w * 1.012, d * 1.015, 0.046, h - 0.045), (w * 1.018, d * 1.022, 0.046, h - 0.020), (w * 1.022, d * 1.030, 0.048, h + 0.006), (w * 1.000, d * 1.000, 0.044, h + 0.0105), (w * 0.945, d * 0.925, 0.038, h + 0.002), (w * 0.90, d * 0.87, 0.050, h * 0.55), (w * 0.5, d * 0.45, 0.03, h * 0.50)], M("linen_white"), root, seg=6, n=84, cap0=False, closed=False, fn=lambda k, i, co: co + Vector((co.x, co.y, 0)).normalized() * (0.0052 * noise.noise(Vector((co.x * 40, co.y * 40, 2 + seed))) * (1.3 if k < 2 else 0.6)) + Vector((0, 0, 0.010 * noise.noise(Vector((co.x * 16, co.y * 16, 7 + seed))) if k == 0 else 0)))
        return end(0.55, "wood", "basket", "box")
    glaze = M(("porcelain_white", "ceramic_speckled", "ceramic_glaze_blue")[n % 3])
    if kind in ("plates", "sides", "bowls"):
        cnt = count or {"plates": 6, "sides": 6, "bowls": 4}[kind]; step = {"plates": 0.0125, "sides": 0.0100, "bowls": 0.0220}[kind]
        prof = {"plates": [(0, 0.0040), (r * 0.52, 0.0040), (r * 0.56, 0.0002), (r * 0.60, 0), (r * 0.64, 0.0030), (r * 0.74, 0.0085), (r * 0.98, 0.0205), (r, 0.0222), (r * 0.988, 0.0236), (r * 0.74, 0.0135), (r * 0.62, 0.0080), (0, 0.0078)], "sides": [(0, 0.0035), (r * 0.52, 0.0035), (r * 0.57, 0.0002), (r * 0.61, 0), (r * 0.66, 0.0030), (r * 0.98, 0.0165), (r, 0.0180), (r * 0.986, 0.0194), (r * 0.70, 0.0090), (r * 0.60, 0.0070), (0, 0.0068)],
                "bowls": [(0, 0.0045), (r * 0.42, 0.0045), (r * 0.45, 0.0002), (r * 0.50, 0), (r * 0.53, 0.0040), (r * 0.74, 0.0160), (r * 0.92, 0.0380), (r * 0.985, 0.0600), (r * 0.985, 0.0625), (r * 0.962, 0.0628), (r * 0.945, 0.0600), (r * 0.88, 0.0390), (r * 0.70, 0.0200), (r * 0.40, 0.0095), (0, 0.0090)]}[kind]
        for i in range(cnt): o = cc.shared(f"cab_{kind}_{n % 3}", lambda: hl.lathe(kind, prof, mat=glaze, n=56)); cc.put(o, (q.uniform(-1, 1) * 0.0012, q.uniform(-1, 1) * 0.0012, i * step), root, (0, 0, q.uniform(0, 360)))
        top = (cnt - 1) * step + {"plates": 0.0236, "sides": 0.0194, "bowls": 0.0628}[kind]; hl.join([o for o in list(root.children) if o.type == "MESH"], kind); ctx.col(root, (w * 0.72, w * 0.72, top), (0, 0, top / 2)); ctx.col(root, (w * 0.94, w * 0.94, top - 0.012), (0, 0, 0.012 + (top - 0.012) / 2), rot=(0, 0, 45))
        return end(cnt * {"plates": 0.62, "sides": 0.33, "bowls": 0.36}[kind], "ceramic", {"plates": "stack of dinner plates", "sides": "stack of side plates", "bowls": "stack of bowls"}[kind], "compound")
    if kind == "mug":
        R = 0.0425; p = [(0, 0.0030), (R * 0.66, 0.0030), (R * 0.72, 0.0004), (R * 0.80, 0), (R * 0.90, 0.0040), (R * 0.985, 0.0140), (R, 0.0300), (R, h - 0.0025), (R - 0.0010, h - 0.0004), (R - 0.0024, h), (R - 0.0038, h - 0.0010), (R - 0.0042, h - 0.0040), (R - 0.0042, 0.0180), (R * 0.70, 0.0075), (0, 0.0070)]
        P = [hl.lathe("mug", p, mat=glaze, parent=root, n=44), hl.tube("ear", [(R - 0.002, 0, 0.074), (R + 0.014, 0, 0.078), (R + 0.026, 0, 0.068), (R + 0.0285, 0, 0.050), (R + 0.022, 0, 0.033), (R + 0.010, 0, 0.0235), (R - 0.002, 0, 0.0215)], 0.0046, mat=glaze, parent=root, n=10, fillet=0.010)]; hl.join(P, "mug"); return end(0.34, "ceramic", "mug", "hull")
    if kind == "tumbler":
        p = [(0, 0.0030), (r * 0.62, 0.0030), (r * 0.70, 0), (r * 0.80, 0.0008), (r * 0.84, 0.0045), (r - 0.0008, h - 0.0010), (r - 0.0014, h), (r - 0.0022, h - 0.0010), (r * 0.80, 0.0140), (r * 0.70, 0.0105), (0, 0.0100)]; hl.lathe("tumbler", p, mat=M("cabinetry_glass"), parent=root, n=40); return end(0.24, "glass", "glass")
    if kind == "wine":
        p = [(0, 0.0010), (0.0300, 0), (0.0335, 0.0006), (0.0338, 0.0016), (0.0300, 0.0026), (0.0120, 0.0062), (0.0050, 0.0120), (0.0036, 0.0240), (0.0036, 0.0780), (0.0060, 0.0880), (0.0180, 0.0960), (0.0320, 0.1120), (0.0405, 0.1370), (0.0395, 0.1620), (0.0330, 0.2050), (0.0324, 0.2060), (0.0317, 0.2050), (0.0384, 0.1620), (0.0393, 0.1370), (0.0310, 0.1132), (0.0170, 0.0980), (0, 0.0935)]; hl.lathe("wine", p, mat=M("cabinetry_glass"), parent=root, n=44); return end(0.17, "glass", "wine glass")
    R = 0.054; p = [(0, 0.0035), (R * 0.70, 0.0035), (R * 0.76, 0), (R * 0.86, 0.0010), (R * 0.98, 0.0160), (R * 1.03, 0.0620), (R * 0.92, 0.1180), (R * 0.72, 0.1600), (R * 0.70, 0.1820), (R * 0.80, 0.2120), (R * 0.78, 0.2145), (R * 0.74, 0.2125), (R * 0.63, 0.1820), (R * 0.65, 0.1600), (R * 0.84, 0.1180), (R * 0.95, 0.0620), (R * 0.88, 0.0180), (0, 0.0090)]      # pitcher
    o = hl.lathe("pitcher", p, mat=glaze, parent=root, n=52)
    for v in o.data.vertices:                             # pulled lip on the side opposite the handle
        k = max(0.0, (v.co.z - 0.170) / 0.044); a = math.atan2(v.co.y, -v.co.x); s = math.exp(-(a / 0.42) ** 2) * k * k; v.co.x -= 0.022 * s; v.co.z += 0.005 * s
    e = hl.tube("ear", [(0.036, 0, 0.176), (0.066, 0, 0.186), (0.088, 0, 0.166), (0.090, 0, 0.130), (0.078, 0, 0.090), (0.050, 0, 0.066)], 0.0062, mat=glaze, parent=root, n=12, fillet=0.016); hl.join([o, e], "pitcher"); return end(1.05, "ceramic", "pitcher", "hull")
