"""Small things around the coffee machine and the mixer. kind: "beans" (bag of Cardinal coffee, rolled down once and held by a clip), "vitamins" (Norrvale bottle), "scoop" (steel measure), "crumbs" (loose, w x d), "flour" (dust on the counter), "mark" (any trace of the atlas, cell and width w; wall = on a wall), "bean" (one loose bean, flip = groove up), "filters" (nest of basket filters), "note" (sticky note on a wall), "teabag" (wet, for a side plate), "vanilla" and "vanilla_cap", "dough_hook".
Origin: middle of the footprint on the counter, front -Y. Texts: cook/FAMILY.md.
"""
import sys, math, random
import bpy, bmesh
import hl
from mathutils import Matrix, Vector
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "nook_bits", "size": [0.10, 0.07, 0.16], "room": "f1_kitchen"}

def beans(ctx, root, seed):
    """Side gusset bag, two thirds full: the upper part is empty, folded over and rolled."""
    q = random.Random(seed + 3); S = [(0.0820, 0.0520, 0.0050, 0.0), (0.0900, 0.0600, 0.0090, 0.0030), (0.0930, 0.0640, 0.0130, 0.0200), (0.0935, 0.0650, 0.0140, 0.0480), (0.0925, 0.0610, 0.0120, 0.0760), (0.0912, 0.0480, 0.0080, 0.0980), (0.0905, 0.0280, 0.0045, 0.1160), (0.0900, 0.0110, 0.0025, 0.1290), (0.0900, 0.0050, 0.0015, 0.1370)]
    o = ac.skin(ctx, "bag", [ac.rr(w, d, r, z, 0.0012 * math.sin(z * 70), 0.0016 * math.sin(z * 55 + 1), 5) for w, d, r, z in S], "appliances_label", root, cap1=False, angle=60)
    hl.subsurf(o, 1); phase = q.uniform(0, 6)
    for v in o.data.vertices:                                    # beans press from inside, the empty top has folds
        x, y, z = v.co; k = min(max((z - 0.004) / 0.012, 0), 1); full = 1 - min(max((z - 0.070) / 0.030, 0), 1); s = 1 if y > 0 else -1
        v.co.y += s * k * (0.0008 * full * math.sin(x * 520 + phase) * math.sin(z * 480 + phase * 2) + (1 - full) * 0.0016 * math.sin(x * 160 + s * z * 210 + phase)); v.co.x += k * 0.0010 * math.sin(z * 130 + phase)
    o.data.update(); u0, v0, u1, v1 = ac.ATLAS["beans_front"]["uv"]; me = o.data; uv = me.uv_layers.active.data; du, dv = u1 - u0, v1 - v0
    for p in me.polygons:                                        # the front carries the picture, the other sides its plain edge
        front = p.normal.y < -0.35
        for li in p.loop_indices:
            x, y, z = me.vertices[me.loops[li].vertex_index].co; f = min(max((x + 0.0465) / 0.093, 0.01), 0.99) if front else 0.012 + 0.018 * min(max((y + 0.033) / 0.066, 0), 1); uv[li].uv = (u0 + du * f, v0 + dv * min(max(z / 0.150, 0.004), 0.99))
    hl.smooth(o, 60)
    # the roll: one and a half turns of the flat top, seen from the end
    sp = [(0.0062 * (0.55 + 0.45 * t) * math.cos(-1.4 + 8.6 * t), 0.0062 * (0.55 + 0.45 * t) * math.sin(-1.4 + 8.6 * t)) for t in (i / 26 for i in range(27))]; sec = sp + [(y * 0.90, z * 0.90) for y, z in sp[::-1]]
    r = ac.skin(ctx, "roll", [[(x, y - 0.0040, z * 1.10 + 0.1390) for y, z in sec] for x in (-0.0452, -0.0150, 0.0150, 0.0452)], "appliances_label", root, angle=70)
    for l in r.data.uv_layers.active.data: l.uv = (u0 + du * 0.02, v0 + dv * 0.93)
    # bag clip, not quite level and not in the middle
    c = [hl.box("clip", (0.1060, 0.0050, 0.0130), (0.0050, -0.0135, 0.1385), ctx.mat("k_silicone_red"), None, 0.0018, 3), hl.box("clip", (0.1060, 0.0050, 0.0130), (0.0050, 0.0060, 0.1385), ctx.mat("k_silicone_red"), None, 0.0018, 3), hl.cyl("clip", 0.0080, 0.0150, (0.0570, -0.0038, 0.1310), ctx.mat("k_silicone_red"), None, 0.0008, 16)]
    k = ac.one(c, "clip", root); k.data.transform(Matrix.Translation((0, 0, 0.1385)) @ Matrix.Rotation(math.radians(-3.5), 4, "Y") @ Matrix.Translation((0, 0, -0.1385)))
    kc.prop(ctx, root, 0.25, "paper", "bag of coffee beans", "hull", com=[0, 0, 0.048], friction=0.6)

def vitamins(ctx, root):
    M = ctx.mat; body = [(0.0260, 0.0040), (0.0260, 0.0580)]
    hl.lathe("bottle", [(0, 0.0014), (0.0205, 0.0012), (0.0225, 0), (0.0248, 0.0006), (0.0260, 0.0030)] + body + [(0.0252, 0.0620), (0.0225, 0.0668), (0.0196, 0.0690), (0.0190, 0.0700), (0.0190, 0.0730), (0, 0.0730)], mat=M("k_plastic_white"), parent=root, n=48)
    a = ac.label_deg("vitamin_label", 0.0260) / 2; ac.wrap(ctx, "label", "vitamin_label", [(0.0260, 0.0100), (0.0260, 0.0520)], -a, a, root, n=44, lift=0.00015).data.materials[0] = M("appliances_label")
    n = 72; ring = lambda r, z, k=0.0: [((r - (k if i % 2 else 0)) * math.cos(2 * math.pi * i / n), (r - (k if i % 2 else 0)) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    ac.skin(ctx, "cap", [ring(0.0212, 0.0702), ring(0.0216, 0.0710, 0.0004), ring(0.0214, 0.0850, 0.0004), ring(0.0204, 0.0868), ring(0.0180, 0.0872)], "k_plastic_white", root, angle=35)
    kc.prop(ctx, root, 0.085, "plastic", "vitamins", "hull", com=[0, 0, 0.026])

def scoop(ctx, root):
    """Lies on the edge of its bottom that is nearer to the handle and on the end of the handle: tilted by the angle that belongs to that, then set down."""
    M = ctx.mat; st = "k_steel_brushed"; H = 0.0230
    P = [hl.lathe("cup", [(0, 0), (0.0165, 0), (0.0178, 0.0012), (0.0205, H - 0.0006), (0.0211, H), (0.0200, H), (0.0172, 0.0020), (0, 0.0009)], mat=M(st), n=36), hl.sweep("handle", hl.fillet_path([(0.0198, 0, H - 0.0010), (0.0400, 0, H - 0.0008), (0.1080, 0, H - 0.0030)], 0.03, 4), hl.rounded_rect(0.0115, 0.0011, 0.0005, 1), mat=M(st), up=(0, 0, 1)), ac.prints(ctx, "stain", [("st_coffee", 0, 0, 0, 0.42, 15)], None, (0, 0, 0.0022), (-90, 0, 0))]
    o = ac.one(P, "scoop", root); t = math.degrees(math.atan2(H - 0.0036, 0.1080 - 0.0165)); o.data.transform(Matrix.Rotation(math.radians(t), 4, "Y")); ac.rest(o); o.data.transform(Matrix.Translation((-0.040, 0, 0))); hl.smooth(o, 40)
    kc.prop(ctx, root, 0.045, "metal_thin", "coffee scoop", "hull", friction=0.4)

def bean(ctx, root, flip):
    """One roasted bean, 11 x 8 x 5.6 mm: flat side with its groove down, or (flip) lying on a cheek of the round side with the groove up."""
    a, b = 0.0040, 0.0056; S = []
    for x, k in ((-0.0055, 0.22), (-0.0048, 0.58), (-0.0030, 0.88), (0, 1.0), (0.0030, 0.90), (0.0048, 0.60), (0.0055, 0.22)):
        up = 0.30 * b * (1 - k); S.append([(x, y * k, up + z * k) for y, z in ((0, 0.0013), (0.0009, 0), (0.72 * a, 0), (a, 0.30 * b), (0.72 * a, 0.78 * b), (0, b), (-0.72 * a, 0.78 * b), (-a, 0.30 * b), (-0.72 * a, 0), (-0.0009, 0))])
    o = ac.skin(ctx, "bean", S, "appliances_grounds", root, angle=50)
    if flip: o.data.transform(Matrix.Rotation(math.radians(180 - 23.2), 4, "X"))          # 23.2 degrees: slope of the cheek between the ridge and 0.72 of the width
    ac.rest(o, 0.0001); kc.prop(ctx, root, 0.0015, "food_hard", "coffee bean", "hull", friction=0.5)                          # ten times its true weight, otherwise the solver throws it about

def filters(ctx, root):
    """What is left of a pack of basket filters: a nest of fluted papers; two were pulled up, the last one stands crooked in it. 40 pleats at three points each, all in step, so the papers fit into each other."""
    n = 120; f = lambda r, z, wave=0.0, ph=0.0: [(r * (1 + 0.028 * math.cos(40 * t)) * math.cos(t), r * (1 + 0.028 * math.cos(40 * t)) * math.sin(t), z + wave * math.sin(3 * t + ph)) for t in (2 * math.pi * i / n for i in range(n))]
    P = [ac.skin(ctx, "nest", [f(0.0405, 0), f(0.0420, 0.0016), f(0.0495, 0.0320), f(0.0570, 0.0600, 0.0008), f(0.0532, 0.0606, 0.0008), f(0.0455, 0.0340), f(0.0375, 0.0085)], "appliances_filter", angle=28)]
    for z, tilt, ph in ((0.0130, 1.1, 1.0), (0.0310, 3.3, 2.6)):         # the walls widen by 0.308 per metre of height: a paper that is 4.5 mm higher has 1.4 mm of air, enough for its tilt
        c = ac.skin(ctx, "paper", [f(0.0372, 0), f(0.0530, 0.0520, 0.0012, ph), f(0.0527, 0.0521, 0.0012, ph), f(0.0369, 0.0003)], "appliances_filter", angle=28); c.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(tilt), 4, Vector((math.cos(ph), math.sin(ph), 0)))); P.append(c)
    ac.one(P, "filters", root); kc.prop(ctx, root, 0.035, "paper", "coffee filters", "hull", friction=0.7)

def note(ctx, root):
    """Sticky note, 76 mm. The glued upper quarter holds, the rest has come away from the wall, one corner more than the other. Origin: its middle on the wall, front -Y."""
    u0, v0, u1, v1 = ac.ATLAS["note_coffee"]["uv"]; W = 0.076; nx, nz = 3, 9; bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    def p(i, j, back): u, t = i / nx, 1 - j / nz; k = max(0.0, (t - 0.25) / 0.75); return (W * (u - 0.5), -0.0005 - 0.0150 * k ** 2.1 * (0.72 + 0.5 * u) + (0.0002 if back else 0), W * (0.5 - t) + 0.0016 * k * k)
    for back in (False, True):
        V = [[bm.verts.new(p(i, j, back)) for i in range(nx + 1)] for j in range(nz + 1)]
        for j in range(nz):
            for i in range(nx):
                q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q[::-1] if back else q; g = bm.faces.new([V[a][b] for a, b in q])
                for l, (a, b) in zip(g.loops, q): l[uvl].uv = (u0 + (u1 - u0) * (0.03 if back else b / nx), v0 + (v1 - v0) * (0.96 if back else a / nz))          # the back is blank: the plain edge of the note
    hl.mesh_obj("note", bm, ctx.mat("appliances_label"), root, uv="keep", angle=math.radians(80))

BAG_Z = 0.0074                                              # where a tea bag lies in the frame of kitchenware/plate "bread": its flat is 6.9 mm high, half a millimetre of air
BAG_X = 0.0100                                              # the bag lies so far from the middle of the plate, away from the string
def teabag(ctx, root):
    """Wet tea bag on a side plate (r 83 mm, rim 12.3 mm above the bag's underside), its string over the rim, the tag on the counter. Origin under the bag, string towards +X, middle of the plate at (BAG_X, 0)."""
    u0, v0, u1, v1 = ac.ATLAS["teabag_wet"]["uv"]; w, d = 0.050, 0.040; nx, ny = 10, 8; bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); T = {}; B = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = 2 * i / nx - 1, 2 * j / ny - 1; edge = i in (0, nx) or j in (0, ny); f = (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6); x, y = w / 2 * u * (1 - 0.04 * v * v), d / 2 * v * (1 - 0.05 * u * u)
            T[i, j] = bm.verts.new((x, y, 0.0007 + f * (0.0072 - 0.0016 * u + 0.0007 * math.sin(9 * u + 4 * v)))); B[i, j] = T[i, j] if edge else bm.verts.new((x, y, 0))          # the wet leaves have slid to -X, the lower side
    for j in range(ny):
        for i in range(nx):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for S, order in ((T, q), (B, q[::-1])):
                g = bm.faces.new([S[c] for c in order])
                for l, (a, b) in zip(g.loops, order): l[uvl].uv = (u0 + (u1 - u0) * (0.04 + 0.92 * a / nx), v0 + (v1 - v0) * (0.04 + 0.92 * b / ny))
    P = [hl.mesh_obj("bag", bm, ctx.mat("appliances_label"), None, uv="keep", angle=math.radians(70))]; z = -BAG_Z; tx, ty, turn = 0.1290, 0.0100, 38.0
    # the plate is hollow there, so a string between two points on it is always above it
    S = [(0.0235, 0.0015, 0.0024), (0.0330, 0.0050, 0.0011), (0.0480, 0.0075, 0.0009), (0.0650, 0.0050, 0.0022), (0.0790, 0.0010, 0.0067), (0.0915, 0.0, 0.0130), (0.0945, 0.0, 0.0118), (0.0962, 0.0004, 0.0040), (0.0985, 0.0012, -0.0040), (0.1035, 0.0032, z + 0.0009), (0.1120, 0.0058, z + 0.0008), (0.1200, 0.0055, z + 0.0012)]
    P.append(hl.tube("string", hl.catmull(S, 3), 0.0005, mat=ctx.mat("k_paper_white"), n=5)); P.append(hl.box("tag", (0.0200, 0.0240, 0.0004), (tx, ty, z + 0.0006), ctx.mat("k_paper_white"), None, 0, rot=(0, 0, turn)))
    t = ac.prints(ctx, "tag_print", [("tea_tag", 0, 0, 0, 0.98, -turn)], None, (tx, ty, z + 0.0009), (-90, 0, 0)); t.data.materials[0] = ctx.mat("appliances_label"); P.append(t); ac.one(P, "teabag", root)
    ctx.col(root, (0.0460, 0.0360, 0.0066), (0, 0, 0.0033)); ctx.col(root, (0.0200, 0.0240, 0.0020), (tx, ty, z + 0.0014), (0, 0, turn)); kc.prop(ctx, root, 0.012, "paper", "tea bag", "compound", com=[0.004, 0, 0.0025], friction=0.9)

def vanilla(ctx, root):
    """Bottle of vanilla extract, 118 ml, the size of a real 4 oz bottle (48 x 112 mm), dark, open: its cap lies beside it."""
    M = ctx.mat; hl.lathe("bottle", [(0, 0.0016), (0.0190, 0.0014), (0.0212, 0), (0.0233, 0.0006), (0.0243, 0.0026), (0.0243, 0.0700), (0.0233, 0.0745), (0.0170, 0.0815), (0.0125, 0.0865), (0.0112, 0.0900), (0.0112, 0.0925), (0.0124, 0.0930), (0.0124, 0.0950), (0.0112, 0.0956), (0.0112, 0.1105), (0.0104, 0.1120), (0.0088, 0.1120), (0.0082, 0.1110), (0.0082, 0.0960), (0, 0.0958)], mat=M("k_glass_dark"), parent=root, n=40)
    a = ac.label_deg("vanilla_label", 0.0243) / 2; ac.wrap(ctx, "label", "vanilla_label", [(0.0243, 0.0140), (0.0243, 0.0580)], -a, a, root, n=40, lift=0.00015).data.materials[0] = M("appliances_label"); ac.wrap(ctx, "run", "st_drip", [(0.0243, 0.0570), (0.0243, 0.0690)], 96, 118, root, n=5, lift=0.0004)
    kc.prop(ctx, root, 0.165, "glass", "vanilla extract", "hull", com=[0, 0, 0.040], friction=0.5, breakable=True)

def vanilla_cap(ctx, root):
    """Its cap, put down on its top: the open side looks up."""
    n = 60; ring = lambda r, z, k=0.0: [((r - (k if i % 2 else 0)) * math.cos(2 * math.pi * i / n), (r - (k if i % 2 else 0)) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    ac.skin(ctx, "cap", [ring(0.0118, 0), ring(0.0132, 0.0010, 0.0003), ring(0.0135, 0.0130, 0.0004), ring(0.0132, 0.0140), ring(0.0118, 0.0140), ring(0.0116, 0.0022)], "k_plastic_black", root, angle=35); kc.prop(ctx, root, 0.004, "plastic", "bottle cap", "hull")

def dough_hook(ctx, root):
    """The other tool of the stand mixer. Lies on its collar and on its bend: level it would hang in the air at the thin end, so it is tilted until the second place touches."""
    M = ctx.mat("k_aluminium"); C = hl.catmull([(0.030, 0, 0, 0.0085), (0.046, 0.006, 0, 0.0086), (0.066, 0.022, 0, 0.0084), (0.094, 0.036, 0, 0.0080), (0.122, 0.034, 0, 0.0076), (0.143, 0.016, 0, 0.0071), (0.147, -0.008, 0, 0.0065), (0.136, -0.028, 0, 0.0056), (0.122, -0.036, 0, 0.0040)], 4)
    P = [hl.tube("hook", [c[:3] for c in C], 0.0080, mat=M, n=14, scale=[c[3] / 0.0080 for c in C]), hl.lathe("shaft", [(0, -0.0180), (0.0052, -0.0180), (0.0060, -0.0170), (0.0060, 0.0080), (0.0105, 0.0090), (0.0105, 0.0300), (0.0085, 0.0330), (0, 0.0330)], mat=M, n=24, axis="x")]
    t = min(math.atan2(0.0105 - c[3], c[0] - 0.0300) for c in C if c[0] > 0.080); o = ac.one(P, "dough_hook", root); o.data.transform(Matrix.Rotation(t, 4, "Y")); ac.rest(o, 0.0002); o.data.transform(Matrix.Translation((-0.064, 0, 0))); hl.smooth(o, 45); kc.prop(ctx, root, 0.21, "metal", "dough hook", "hull", friction=0.4)

def mark(ctx, root, cell, w, wall):
    """A trace of use from the atlas, w wide: on the counter (readable from the front), or on a wall that is seen from -Y."""
    ac.prints(ctx, "mark", [(cell, 0, 0, 0, w / ac.ATLAS[cell]["size"][0])], root, (0, -0.0004, 0) if wall else (0, 0, 0.0003), (0, 0, 0) if wall else (-90, 0, 0))

@lean.on
def build(ctx, seed=0, kind="beans", w=0.30, d=0.22, n=60, cell="mk_ring", wall=False, flip=False):
    root = ctx.root("nook_" + kind)
    if kind == "beans": beans(ctx, root, seed)
    elif kind in SIMPLE: SIMPLE[kind](ctx, root)
    elif kind == "bean": bean(ctx, root, flip)
    elif kind == "crumbs": ac.crumbs(ctx, root, seed, w, d, n)
    elif kind == "mark": mark(ctx, root, cell, w, wall)
    elif kind == "flour": mark(ctx, root, "st_flour", w, False)
    else: raise ValueError(f"nook_bits: unknown kind {kind}")
    return root
SIMPLE = {"vitamins": vitamins, "scoop": scoop, "filters": filters, "note": note, "teabag": teabag, "vanilla": vanilla, "vanilla_cap": vanilla_cap, "dough_hook": dough_hook}
