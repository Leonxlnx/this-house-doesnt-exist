"""Food and packages for the refrigerator, one loose thing per call: `kind` picks it, `fill` (0..1) how much is left in bottles and jars, `seed` small differences.
Origin on the bottom, front faces -Y. Prints: cook/tools_b/fridge_food.mjs (food_a/b.png, food.json), plain colours: one palette (food_plain.png), fruit: CC0 scans of Poly Haven.
What stands where: fridge_stock.py. All brands are invented.
"""
import sys, math, random, json
import bmesh, hl
from mathutils import Matrix, Vector, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
from fridge_common import loft, rr_xy, picture
META = {"id": "fridge_item", "size": [0.095, 0.095, 0.226], "room": "f1_kitchen"}
RAD = math.radians
PAL = {n: i for i, n in enumerate(("white", "cream", "red", "darkred", "mustard", "mayo", "jam", "brine", "soy", "chili", "ranch", "juice", "pulp", "navy", "blue", "green", "leaf", "leaf2", "carrot", "stalk", "foil", "black", "orange", "yellow", "pasta", "sauce", "hummus", "berry", "ice", "pickle", "teal", "brown"))}
_R = None

def region(name):
    global _R
    if _R is None: _R = json.load(open(hl.ROOT + "/assets-src/generated/b_fridge/food.json", encoding="utf-8"))
    s, x, y, w, h = _R[name]; e = 1.0; return "fridge_food_" + s, ((x + e) / 2048, 1 - (y + h - e) / 2048, (x + w - e) / 2048, 1 - (y + e) / 2048)

def tint(o, c):
    """All UVs into the middle of one field of the palette."""
    i = PAL[c]; u, v = (i % 8 + 0.5) / 8, 1 - (i // 8 + 0.5) / 4
    for l in o.data.uv_layers["UVMap"].data: l.uv = (u, v)
    return o

class Maker:
    def __init__(s, ctx, name, root): s.ctx, s.name, s.root, s.P = ctx, name, root, []
    def mat(s, n): return s.ctx.mat(n)
    def add(s, o): s.P.append(o); return o
    def turn(s, prof, c, n=28, sy=1.0, at=(0, 0, 0)):
        o = tint(hl.lathe(s.name, prof, mat=s.mat("fridge_food_plain"), n=n), c); o.data.transform(Matrix.Translation(at) @ Matrix.Diagonal((1, sy, 1, 1))); return s.add(o)
    def clear(s, prof, n=28, sy=1.0, mat="fridge_pet"):
        o = hl.lathe(s.name, prof, mat=s.mat(mat), n=n); o.data.transform(Matrix.Diagonal((1, sy, 1, 1))); return s.add(o)
    def wrap(s, reg, prof, n=28, sy=1.0, front=0.5, lift=0.0003, part=1.0):
        """Printed sleeve along prof, the middle of the print looks to the front. part: how far it goes round."""
        m, (u0, v0, u1, v1) = region(reg); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = [0.0]
        for p, q in zip(prof, prof[1:]): L.append(L[-1] + math.dist(p, q))
        a = lambda i: RAD(-90) + 2 * math.pi * part * (i / n - front); V = [[bm.verts.new(((r + lift) * math.cos(a(i)), (r + lift) * math.sin(a(i)) * sy, z)) for i in range(n + 1)] for r, z in prof]
        for k in range(len(prof) - 1):
            for i in range(n):
                f = bm.faces.new((V[k][i], V[k][i + 1], V[k + 1][i + 1], V[k + 1][i]))
                for l, (x, y) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))): l[uv].uv = (u0 + (u1 - u0) * x / n, v0 + (v1 - v0) * L[y] / L[-1])
        return s.add(hl.mesh_obj(s.name, bm, s.mat(m), None, uv="keep"))
    def box(s, size, at, c, bev=0.001, rot=(0, 0, 0), segs=2): return s.add(tint(hl.box(s.name, size, at, s.mat("fridge_food_plain"), None, bev, segs, rot=rot), c))
    def carton(s, w, d, h, front, side=None, at=(0, 0, 0), bev=0.0012, top=None, plain="white"):
        """Folded box: print on front and back, side print on the narrow sides, top print or plain on top and bottom."""
        F = region(front); G = region(side or front); T = region(top) if top else None; o = hl.box(s.name, (w, d, h), (0, 0, h / 2), None, None, bev, 1); hl.bpy.context.view_layer.update(); mats = [s.mat(F[0]), s.mat("fridge_food_plain")] + ([s.mat(G[0])] if G[0] != F[0] else []) + ([s.mat(T[0])] if T and T[0] not in (F[0], G[0]) else [])
        for m in mats: o.data.materials.append(m)
        names = [m.name for m in mats]; uv = o.data.uv_layers["UVMap"].data; i = PAL[plain]; pu = ((i % 8 + 0.5) / 8, 1 - (i // 8 + 0.5) / 4)
        for f in o.data.polygons:
            n = f.normal; k = max(range(3), key=lambda q: abs(n[q])); g = 1 if n[k] > 0 else -1; R = T if k == 2 else F if k == 1 else (G if side else None); f.material_index = names.index(R[0]) if R else 1
            for li in f.loop_indices:
                p = o.data.vertices[o.data.loops[li].vertex_index].co; z = p.z / h + 0.5
                if not R: uv[li].uv = pu; continue
                a, b = (0.5 - g * p.x / w, z) if k == 1 else (0.5 + g * p.y / d, z) if k == 0 else (0.5 + g * p.x / w, 0.5 + p.y / d); r = R[1]; uv[li].uv = (r[0] + (r[2] - r[0]) * a, r[1] + (r[3] - r[1]) * b)
        o.data.transform(Matrix.Translation(Vector(at) + Vector((0, 0, h / 2)))); o.location = (0, 0, 0); return s.add(o)
    def scan(s, asset, mat, size, tris=900):
        o = kc.scan(s.ctx, asset, mat, None, tris, size); return s.add(o)

# ------------------------------------------------------------------ bottles and jars
def bottle(k, prof, label, c, cap, fill, n=28, sy=1.0, wall=0.0016, clear="fridge_pet", part=1.0, meniscus=0.0):
    """Clear bottle with its content up to `fill` of the inner height, sleeve, cap. prof: outline from the foot to the mouth, cap: (radius, height, z, colour)."""
    H = prof[-1][1]; top = 0.004 + (H * 0.97 - 0.004) * fill; q = [(0, 0.004)]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 < 0.004: continue
        if z0 >= top: break
        q.append((max(r0 - wall, 0.001), z0))
        if z1 > top: t = (top - z0) / (z1 - z0); q.append((r0 + (r1 - r0) * t - wall, top)); break
    q[0] = (0, q[1][1] if len(q) > 1 else 0.004); q.append((0, q[-1][1])); k.turn(q, c, n, sy); k.clear([(0, 0.0012)] + prof, n, sy, clear)
    if label: k.wrap(label[0], label[1], n, sy, part=part)
    r, h, z, cc = cap; rib = [(r - 0.0010, 0), (r, 0.0010), (r, h - 0.0018), (r - 0.0014, h - 0.0003), (0, h)]; k.turn([(0, 0)] + rib, cc, n, 1.0, (0, 0, z))

def crease(o, amp, scale, seed):
    for v in o.data.vertices: v.co += Vector(noise.noise_vector(v.co * scale + Vector((seed * 5.3, 0, 0)))) * amp
    o.data.update(); return o

def pillow(k, w, h, t, front, seed=0, seal=0.012):
    """Printed bag lying on its back: two bulged sheets with crimped ends, lumpy from what is in it. Front looks up."""
    m, (u0, v0, u1, v1) = region(front); nx, ny = 14, 16; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = {}
    for s in (0, 1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                a, b = i / nx, j / ny; e = max(0.0, min(1.0, min((h * min(b, 1 - b) - seal) / 0.045, 1))); g = (math.sin(math.pi * a) ** 0.55) * math.sin(math.pi * 0.5 * e) ** 0.8; q = noise.noise(Vector((a * 7 + seed * 3, b * 8, s * 5))) * 0.14; z = t / 2 * g * (1 + q) * (1 if s else -1) + t * 0.42; V[s, i, j] = bm.verts.new(((a - 0.5) * w * (1 - 0.05 * g), (b - 0.5) * h, max(z, 0.0004 * (1 + s))))
    for s in (0, 1):
        for j in range(ny):
            for i in range(nx):
                c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; c = c if s else c[::-1]; f = bm.faces.new([V[s, a, b] for a, b in c])
                for l, (a, b) in zip(f.loops, c): l[uv].uv = (u0 + (u1 - u0) * (a / nx if s else 1 - a / nx), v0 + (v1 - v0) * b / ny)
    bmesh.ops.remove_doubles(bm, verts=[v for (s, i, j), v in V.items() if i in (0, nx)], dist=0.0015); return k.add(hl.mesh_obj(k.name, bm, k.mat(m), None, uv="keep", angle=RAD(80)))

def build(ctx, kind="milk", fill=0.7, seed=0):
    nm = "fridge_" + kind; root = ctx.root(nm); k = Maker(ctx, nm, root); r = random.Random(seed * 13 + PAL["ice"]); hs = lambda mass, mat, name, col="cylinder", **q: (mass, mat, name, col, q)
    if kind in ("milk", "cream"):
        w, h, g = (0.095, 0.175, 0.040) if kind == "milk" else (0.070, 0.108, 0.030); fr, sd = ("milk_front", "milk_side") if kind == "milk" else ("cream", None); k.carton(w, w, h, fr, sd, bev=0.0014); F = region(fr); a = w / 2 - 0.0008; m = F[1]; vt = m[3] - (m[3] - m[1]) * 0.012; vb = m[3] - (m[3] - m[1]) * 0.10
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); v = lambda x, y, z: bm.verts.new((x, y, z)); A, B, C, D = v(-a, -a, h - 0.0006), v(a, -a, h - 0.0006), v(a, a, h - 0.0006), v(-a, a, h - 0.0006); E, G = v(-a, -0.0012, h + g), v(a, -0.0012, h + g); E2, G2 = v(-a, 0.0012, h + g), v(a, 0.0012, h + g); I, J = v(-a + g * 0.72, 0, h + g * 0.80), v(a - g * 0.72, 0, h + g * 0.80); ft = h + g + 0.0165; T = [v(-a, -0.0012, ft), v(a, -0.0012, ft), v(a, 0.0012, ft), v(-a, 0.0012, ft)]
        for f in ((A, B, G, E), (C, D, E2, G2), (D, A, I), (A, E, I), (E2, D, I), (B, C, J), (G, B, J), (C, G2, J), (E, I, E2), (G2, J, G), (E, G, T[1], T[0]), (G2, E2, T[3], T[2]), (T[0], T[1], T[2], T[3]), (G, G2, T[2], T[1]), (E2, E, T[0], T[3])):
            f = bm.faces.new(f)
            for l in f.loops: l[uv].uv = (m[0] + (m[2] - m[0]) * (0.5 + l.vert.co.x / w * 0.96), vb + (vt - vb) * min(1, max(0, (l.vert.co.z - h) / (g + 0.0165))))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); k.add(hl.mesh_obj(nm, bm, k.mat(F[0]), None, uv="keep", angle=RAD(25)))
        if kind == "milk": q = hl.lathe(nm, [(0.0185, 0), (0.0185, 0.0020), (0.0165, 0.0024), (0.0165, 0.0125), (0.0152, 0.0140), (0, 0.0140)], mat=k.mat("fridge_food_plain"), n=26); q.data.transform(Matrix.Translation((0, -a * 0.52, h + g * 0.50)) @ Matrix.Rotation(math.atan2(g, a), 4, "X")); k.add(tint(q, "navy"))
        out = hs(1.1 if kind == "milk" else 0.42, "cardboard", "milk carton" if kind == "milk" else "half and half", "box")
    elif kind == "juice":
        P = [(0.0400, 0.0014), (0.0432, 0.0045), (0.0440, 0.0110), (0.0440, 0.0800), (0.0425, 0.0860), (0.0440, 0.0920), (0.0440, 0.1350), (0.0420, 0.1550), (0.0340, 0.1780), (0.0240, 0.1980), (0.0190, 0.2080), (0.0185, 0.2150)]
        bottle(k, P, ("juice", [(0.0442, 0.0140), (0.0442, 0.0780)]), "juice", (0.0200, 0.0200, 0.2110, "orange"), fill, 32); out = hs(0.35 + 1.2 * fill, "plastic", "orange juice")
    elif kind == "ketchup":
        S = 0.66; k.turn([(0, 0), (0.0270, 0), (0.0290, 0.0015), (0.0290, 0.0300), (0.0265, 0.0330), (0, 0.0330)], "white", 28, 0.80); k.turn([(0.0230, 0.0325), (0.0360, 0.0400), (0.0425, 0.0560), (0.0430, 0.0800), (0.0400, 0.1150), (0.0425, 0.1450), (0.0410, 0.1680), (0.0340, 0.1790), (0.0160, 0.1830), (0, 0.1832)], "red", 32, S); k.wrap("ketchup", [(0.0433, 0.0580), (0.0436, 0.0800), (0.0420, 0.1000), (0.0406, 0.1150), (0.0420, 0.1300), (0.0430, 0.1430)], 32, S, lift=0.0002, part=0.92); out = hs(0.5, "plastic", "ketchup")
    elif kind == "mustard":
        k.turn([(0, 0), (0.0290, 0), (0.0308, 0.0020), (0.0310, 0.0060), (0.0310, 0.1050), (0.0290, 0.1200), (0.0200, 0.1310), (0.0150, 0.1330), (0, 0.1330)], "mustard", 28); k.wrap("mustard", [(0.0312, 0.0200), (0.0312, 0.0830)]); k.turn([(0.0170, 0), (0.0172, 0.0120), (0.0120, 0.0160), (0.0062, 0.0310), (0.0050, 0.0350), (0, 0.0352)], "red", 24, 1, (0, 0, 0.1320)); out = hs(0.4, "plastic", "mustard")
    elif kind in ("mayo", "pickle", "jam"):
        R, H, lb, c, cap, lab = {"mayo": (0.0420, 0.1300, (0.030, 0.0930), "mayo", "blue", "mayo"), "pickle": (0.0420, 0.1420, (0.030, 0.0880), "brine", "green", "pickle"), "jam": (0.0340, 0.0980, (0.018, 0.0660), "jam", "white", "jam")}[kind]
        P = [(R - 0.0050, 0.0010), (R - 0.0012, 0.0035), (R, 0.0090), (R, H - 0.0260), (R - 0.0025, H - 0.0170), (R - 0.0075, H - 0.0110), (R - 0.0085, H - 0.0080), (R - 0.0085, H)]; bottle(k, P, (lab, [(R + 0.0002, lb[0]), (R + 0.0002, lb[1])]), c, (R - 0.0035, 0.0170, H - 0.0120, cap), fill, 30, wall=0.0024, clear="fridge_jar")
        if kind == "pickle":
            for i in range(9): t = i / 9 * 6.283; k.turn([(0, 0.008), (0.0085, 0.012), (0.0095, 0.040), (0.0088, H * fill * 0.86), (0, H * fill * 0.90)], "pickle", 10, 1, (0.0290 * math.cos(t), 0.0290 * math.sin(t), 0))
        out = hs(0.3 + 0.5 * fill, "glass", {"mayo": "mayonnaise", "pickle": "pickles", "jam": "strawberry jam"}[kind])
    elif kind in ("soy", "hot", "dressing"):
        R, H, neck, zl, c, cap, lab = {"soy": (0.0300, 0.1650, 0.0130, (0.022, 0.0840), "soy", "red", "soy"), "hot": (0.0220, 0.1500, 0.0095, (0.018, 0.0750), "chili", "orange", "hot"), "dressing": (0.0320, 0.1850, 0.0150, (0.030, 0.1120), "ranch", "green", "dressing")}[kind]
        zs = H * 0.60; P = [(R - 0.0045, 0.0010), (R - 0.0010, 0.0030), (R, 0.0080), (R, zs), (R * 0.93, zs + H * 0.06), (R * 0.66, zs + H * 0.15), (neck + 0.0015, zs + H * 0.23), (neck, zs + H * 0.28), (neck, H)]; bottle(k, P, (lab, [(R + 0.0002, zl[0]), (R + 0.0002, zl[1])]), c, (neck + 0.0025, 0.0200, H - 0.0130, cap), fill, 26, wall=0.0018, clear="fridge_jar" if kind != "dressing" else "fridge_pet"); out = hs(0.2 + 0.35 * fill, "glass", {"soy": "soy sauce", "hot": "hot sauce", "dressing": "ranch dressing"}[kind])
    elif kind in ("yogurt_a", "yogurt_b"):
        k.turn([(0, 0.0015), (0.0270, 0.0010), (0.0290, 0.0025), (0.0370, 0.0660), (0.0385, 0.0672), (0.0385, 0.0688)], "white", 28); k.wrap(kind, [(0.0300, 0.0070), (0.0364, 0.0600)]); k.turn([(0.0392, 0.0686), (0.0390, 0.0694), (0.0350, 0.0690), (0.0200, 0.0686), (0, 0.0688)], "foil", 28); k.box((0.016, 0.012, 0.0003), (0, -0.0430, 0.0690), "foil", 0, (-14, 0, 0)); out = hs(0.16, "plastic", "yogurt")
    elif kind == "butter": k.carton(0.125, 0.065, 0.065, "butter", None, plain="yellow", top="butter"); out = hs(0.46, "cardboard", "butter", "box")
    elif kind == "cheese":
        o = hl.box(nm, (0.130, 0.040, 0.062), (0, 0, 0.031), k.mat("fridge_food_plain"), None, 0.0040, 2); k.add(tint(o, "yellow")); m, q = region("cheese"); k.add(picture(nm, 0.122, 0.055, k.mat(m), (0, -0.0203, 0.031), q)); w = hl.box(nm, (0.150, 0.0410, 0.0640), (0, 0, 0.0320), k.mat("fridge_pet"), None, 0.0060, 2); k.add(crease(w, 0.0008, 60, seed)); out = hs(0.23, "plastic", "cheddar", "box")
    elif kind == "ham":
        o = hl.box(nm, (0.148, 0.103, 0.0110), (0, 0, 0.0060), k.mat("fridge_food_plain"), None, 0.0040, 2); k.add(tint(o, "foil")); m, q = region("ham"); k.add(crease(hl.grid(nm, 0.146, 0.101, 10, 7, lambda u, v: (((u - 0.5) * 0.146), ((v - 0.5) * 0.101), 0.0122 + 0.0016 * math.sin(math.pi * u) * math.sin(math.pi * v)), mat=k.mat(m)), 0.0005, 45, seed)); uv = k.P[-1].data.uv_layers["UVMap"].data
        for l in uv: l.uv = (q[0] + (q[2] - q[0]) * l.uv[0] / 0.146, q[1] + (q[3] - q[1]) * l.uv[1] / 0.101)
        out = hs(0.27, "plastic", "sliced ham", "box")
    elif kind == "can":
        k.turn([(0, 0.0055), (0.0205, 0.0040), (0.0240, 0.0004), (0.0262, 0.0004), (0.0290, 0.0050), (0.0325, 0.0110)], "foil", 24); k.wrap("can", [(0.0325, 0.0110), (0.0330, 0.0140), (0.0330, 0.1050), (0.0322, 0.1090), (0.0282, 0.1175)], 24, lift=0); k.turn([(0.0282, 0.1175), (0.0274, 0.1195), (0.0282, 0.1212), (0.0270, 0.1220), (0.0252, 0.1206), (0.0240, 0.1165), (0, 0.1168)], "foil", 24); t = hl.extrude(nm, hl.rounded_rect(0.0150, 0.0235, 0.0070, 5), 0.0010, (0, -0.0045, 0.1174), k.mat("fridge_food_plain"), None, 0.0003, 1, holes=([(a, b - 0.0055) for a, b in hl.rounded_rect(0.0085, 0.0075, 0.0036, 4)],)); k.add(tint(t, "foil")); out = hs(0.37 if fill > 0.1 else 0.014, "metal_thin", "sparkling water")
    elif kind == "hummus":
        k.turn([(0, 0.0010), (0.0440, 0.0006), (0.0460, 0.0030), (0.0530, 0.0400), (0.0548, 0.0420)], "white", 32); k.turn([(0.0555, 0.0385), (0.0565, 0.0395), (0.0565, 0.0465), (0.0550, 0.0478), (0.0510, 0.0476), (0.0500, 0.0464), (0, 0.0464)], "cream", 32); m, q = region("hummus"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new((0.0480 * math.cos(6.2832 * i / 32), 0.0480 * math.sin(6.2832 * i / 32), 0.04655)) for i in range(32)]); 
        for l in f.loops: l[uv].uv = ((q[0] + q[2]) / 2 + (q[2] - q[0]) * 0.49 * l.vert.co.x / 0.048, (q[1] + q[3]) / 2 + (q[3] - q[1]) * 0.49 * l.vert.co.y / 0.048)
        k.add(hl.mesh_obj(nm, bm, k.mat(m), None, uv="keep")); out = hs(0.30, "plastic", "hummus")
    elif kind in ("salad", "leftovers", "pasta"):
        w, d, h, rr = (0.190, 0.130, 0.078, 0.022) if kind == "salad" else (0.170, 0.130, 0.062, 0.020); t = 0.0012 if kind == "salad" else 0.0032; ring = lambda i, z: rr_xy(w - 2 * i, d - 2 * i, max(rr - i, 0.002), 0, 0, z, 4); g = k.mat("fridge_pet" if kind == "salad" else "fridge_jar"); s = 0.009
        k.add(loft(nm, [ring(s + 0.004, 0.0006), ring(s, 0.0040), ring(0.0010, h - 0.004), ring(-0.0030, h - 0.0030), ring(-0.0030, h), ring(t, h), ring(s + t, 0.0060), ring(s + t + 0.003, 0.0040)], g, True, True))
        n = 34 if kind == "salad" else 30; leaf = hl.grid("leaf", 1, 1, 4, 5, lambda u, v: ((u - 0.5) * math.sin(math.pi * min(0.97, v + 0.08)) ** 0.7, v - 0.5, 0.16 * (2 * u - 1) ** 2 - 0.25 * (v - 0.4) ** 2), mat=k.mat("fridge_leaf"))
        if kind == "salad":
            for i in range(n): L = r.uniform(0.045, 0.062); a, b = r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5); q = hl.copy(leaf, linked=False, parent=None); lay = i / n; q.data.transform(Matrix.Translation((a * (w - 0.075), b * (d - 0.070), 0.012 + lay * (h - 0.030))) @ hl.Euler((r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), r.uniform(0, 6.3))).to_matrix().to_4x4() @ Matrix.Diagonal((L * 0.62, L, L, 1))); k.add(tint(q, "leaf" if r.random() < 0.6 else "leaf2")); q.data.materials.clear(); q.data.materials.append(k.mat("fridge_leaf"))
            k.add(loft(nm, [ring(-0.0034, h - 0.0036), ring(-0.0040, h + 0.0004), ring(-0.0020, h + 0.0014), ring(0.0060, h + 0.0016), ring(0.0110, h + 0.0080), ring(0.0160, h + 0.0085)], g, False, True)); m, q = region("salad"); k.add(picture(nm, 0.112, 0.112 * 300 / 520, k.mat(m), (0, 0, h + 0.0088), q, "z")); out = hs(0.32, "plastic", "baby spinach", "box")
        else:
            c, c2 = ("sauce", "pasta") if kind == "leftovers" else ("pasta", "sauce"); o = loft(nm, [ring(s + t + 0.0036, 0.0046), ring(s + t + 0.0008, 0.0066), ring(s * 0.42 + t + 0.0008, h * 0.58), ring(0.030, h * 0.64)], k.mat("fridge_food_plain"), True, True); k.add(tint(crease(o, 0.0022, 70, seed), c))
            for i in range(16): a, b = r.uniform(-0.056, 0.056), r.uniform(-0.038, 0.038); L = r.uniform(0.026, 0.038); q = hl.tube(nm, [(-L / 2, 0, 0), (0, 0, 0.004), (L / 2, 0, 0)], 0.0044, mat=k.mat("fridge_food_plain"), n=7); q.data.transform(Matrix.Translation((a, b, h * 0.61 + r.uniform(0, 0.005))) @ hl.Euler((r.uniform(-0.3, 0.3), r.uniform(-0.35, 0.35), r.uniform(0, 6.3))).to_matrix().to_4x4()); k.add(tint(q, c2 if r.random() < 0.8 else c))
            lid = loft(nm, [ring(-0.0044, h - 0.0070), ring(-0.0050, h - 0.0060), ring(-0.0050, h + 0.0030), ring(-0.0036, h + 0.0046), ring(0.0080, h + 0.0046), ring(0.0100, h + 0.0030), ring(0.0160, h + 0.0030)], k.mat("fridge_food_plain"), False, True); k.add(tint(lid, "blue" if kind == "leftovers" else "teal"))
            for sx in (-1, 1): k.box((0.0030, 0.050, 0.0180), (sx * (w / 2 + 0.0062), 0, h - 0.0030), "blue" if kind == "leftovers" else "teal", 0.0011)
            out = hs(0.85, "glass", "leftovers", "box", breakable=True)
        hl.delete(leaf)
    elif kind == "eggs":
        m, q = region("eggs"); w, d, h = 0.290, 0.100, 0.064; ring = lambda i, z, a=0.012: rr_xy(w - 2 * i, d - 2 * i, a, 0, 0, z, 3); body = loft(nm, [ring(0.0100, 0), ring(0.0085, 0.0020), ring(0.0015, 0.0300), ring(0, 0.0310), ring(0, 0.0335), ring(0.0010, 0.0345), ring(0.0050, h - 0.0060), ring(0.0085, h - 0.0008), ring(0.0120, h)], k.mat("fridge_food_plain"), True, True); k.add(tint(crease(body, 0.0005, 120, 3), "pulp"))
        for i in range(6): k.box((0.0070, d - 0.004, 0.0240), (-0.1210 + i * 0.0484, 0, 0.0150), "pulp", 0.0025)
        k.add(picture(nm, 0.262, 0.0576, k.mat(m), (0, 0, h + 0.0006), q, "z")); k.box((0.030, 0.0022, 0.0170), (0, -d / 2 - 0.0002, 0.0330), "pulp", 0.0008); out = hs(0.72, "cardboard", "egg carton", "box")
    elif kind == "pizza": k.carton(0.270, 0.270, 0.028, "pizza_side", "pizza_side", top="pizza", bev=0.0010); out = hs(0.55, "cardboard", "frozen pizza", "box")
    elif kind == "waffles": k.carton(0.190, 0.038, 0.130, "waffles", "waffles_side", top="waffles_side", bev=0.0010); out = hs(0.36, "cardboard", "frozen waffles", "box")
    elif kind == "peas": pillow(k, 0.180, 0.210, 0.040, "peas", seed); out = hs(0.34, "plastic", "frozen peas", "box")
    elif kind == "icecream":
        k.turn([(0, 0.0015), (0.0520, 0.0010), (0.0540, 0.0030), (0.0600, 0.0900)], "cream", 34); k.wrap("icecream", [(0.0545, 0.0100), (0.0594, 0.0800)], 34); k.turn([(0.0612, 0.0860), (0.0622, 0.0870), (0.0628, 0.1010), (0.0615, 0.1024), (0.0575, 0.1024), (0.0565, 0.1006), (0, 0.1006)], "brown", 34); out = hs(0.75, "cardboard", "ice cream")
    elif kind == "carrots":
        for i in range(5):
            L = r.uniform(0.135, 0.170); R = r.uniform(0.0105, 0.0140); o = hl.lathe(nm, [(0, 0), (R * 0.30, 0.002), (R * 0.48, L * 0.22), (R * 0.80, L * 0.62), (R, L * 0.90), (R * 0.82, L * 0.985), (R * 0.3, L), (0, L)], mat=k.mat("fridge_food_plain"), n=12); o.data.transform(Matrix.Translation(((i - 2) * 0.0265 + r.uniform(-0.001, 0.001), -L / 2 + r.uniform(-0.006, 0.006), 0.0142)) @ Matrix.Rotation(RAD(r.uniform(-3, 3)), 4, "Z") @ Matrix.Rotation(RAD(-90), 4, "X")); k.add(tint(crease(o, 0.0007, 90, i), "carrot")); s = hl.cyl(nm, 0.0035, 0.012, (0, 0, 0), k.mat("fridge_food_plain"), None, 0.0006, 8); s.data.transform(Matrix.Translation(((i - 2) * 0.0265, L / 2 - 0.004, 0.0142)) @ Matrix.Rotation(RAD(-90), 4, "X")); k.add(tint(s, "leaf2"))
        out = hs(0.42, "food_hard", "carrots", "box")
    elif kind in ("apple", "lemon", "lime", "avocado"):
        s, a = {"apple": (0.080, "food_apple_01"), "lemon": (0.080, "lemon"), "lime": (0.062, "food_lime_01"), "avocado": (0.110, "food_avocado_01")}[kind]; o = k.scan(a, "fridge_" + kind, s * r.uniform(0.94, 1.05), 700); q = Matrix.Rotation(RAD(90 if kind == "avocado" else r.uniform(-12, 12)), 4, "X"); o.data.transform(q); z = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, -z))); out = hs(0.17, "food_hard", kind, "hull")
    else: raise ValueError("fridge_item: unknown kind " + str(kind))
    o = hl.join([hl_bake(q) for q in k.P], nm); o.parent = root; mass, mat, name, col, q = out; ctx.hs(root, {"prop": True, "mass": round(mass, 3), "mat": mat, "name": name, "collider": col, **q}); return root

def hl_bake(o):
    M = hl.world(o); hl._own_mesh(o).transform(M); o.parent = None; o.matrix_basis = Matrix.Identity(4); return o
