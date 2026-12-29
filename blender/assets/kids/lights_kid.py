"""Lamps of the kid's room. kind: lamp (orange desk lamp with two arms, pulled low over the drawing; joints arm, fore, head, switch; behaviour lamp_study: the pool of light is a small spot on the node "beam", the group carries the soft glow),
night (night light: a glowing mushroom of silicone on a wooden foot, 0.11 high; behaviour toys, a tap switches it, it burns the whole day because nobody turned it off).
Origin under the middle of the foot, light to -Y."""
from kid_common import *
from lamp_common import bulb
EXIT = (0.0, 0.0845, 0.0075)                                                               # where the cord leaves the foot of the lamp, own frame
META = {"id": "lights_kid", "size": [0.16, 0.42, 0.33], "room": "f2_kid"}
S = Vector((0, 0.020, 0.052)); LA, LF = 0.240, 0.260                                      # shoulder; lengths of the two arms
E = S + Vector((0, LA * math.sin(RAD(20)), LA * math.cos(RAD(20)))); H = E + Vector((0, -LF * math.cos(RAD(8)), -LF * math.sin(RAD(8))))      # elbow z 0.278, head z 0.241: the rim of the shade stays 0.13 over the desk

def lamp(ctx, k, root, group="f2_kid_desk", watts=6, **_):
    o_, st, bk = "korange", "ksteel", "kblack"; P = [k.c(hl.lathe("base", [(0, 0.0018), (0.0770, 0.0018), (0.0800, 0.0040), (0.0800, 0.0120), (0.0770, 0.0155), (0.0200, 0.0175), (0, 0.0175)], (0, 0, 0), None, None, 40), o_), k.c(hl.cyl("pad", 0.0740, 0.0020, (0, 0, 0), None, None, 0.0003, 32), bk)]
    P.append(k.c(hl.cyl("post", 0.0110, S.z - 0.016, (0, S.y, 0.0165), None, None, 0.0012, 24), o_)); P += [k.c(hl.box("cheek", (0.0030, 0.0200, 0.0260), (s * 0.0095, S.y, S.z), None, None, 0.0012, 2), st) for s in (-1, 1)]; P.append(k.c(hl.cyl("bolt", 0.0052, 0.0290, tuple(S), None, None, 0.0010, 16, axis="x", origin="center"), bk))
    P.append(k.c(hl.tube("sleeve", [(0, EXIT[1] - 0.0055 + 0.0014 * i, EXIT[2]) for i in range(5)], 0.0040, n=10, scale=[1.15, 1.0, 1.1, 0.9, 0.95]), bk)); join_at([bake(p) for p in P], "lamp_body", root)

    def arm(a, b, name):                                                                      # two rods side by side with a hinge plate at the far end; everything relative to a
        d = b - a; Q = [k.c(hl.tube("rod", [(s * 0.0050, 0, 0), (s * 0.0050, d.y, d.z)], 0.0030, n=10), o_) for s in (-1, 1)]; Q.append(k.c(hl.cyl("eye", 0.0085, 0.0150, (0, 0, 0), None, None, 0.0010, 20, axis="x", origin="center"), st)); Q.append(k.c(hl.cyl("joint", 0.0095, 0.0180, tuple(d), None, None, 0.0012, 20, axis="x", origin="center"), bk))
        for s in (-1, 1): Q.append(k.c(hl.lathe("spring", [(0.0021, 0), (0.0036, 0.0010), (0.0036, 0.0500), (0.0021, 0.0510)], tuple(d * 0.16 + Vector((s * 0.0115, 0, 0))), None, None, 10, rot=(math.degrees(math.atan2(-d.y, d.z)), 0, 0)), st))
        return join_at([bake(q) for q in Q], name), d
    a, d = arm(S, E, "lamp_arm"); a.parent = root; a.location = S; ang = math.degrees(math.atan2(-d.y, d.z)); ctx.hs(a, {"joint": "rotary", "axis": "x", "min": -20, "max": 15, "name": "lamp arm", "part": "arm", "feel": "knob", "friction": 1.4, "mass": 0.25}); ctx.col(a, (0.020, 0.014, LA - 0.03), tuple(d / 2), (ang, 0, 0))
    f, e = arm(E, H, "lamp_fore"); f.parent = a; f.location = E - S; ang = math.degrees(math.atan2(-e.y, e.z)); ctx.hs(f, {"joint": "rotary", "axis": "x", "min": -40, "max": 8, "name": "lamp arm", "part": "riser", "feel": "knob", "friction": 1.2, "mass": 0.22}); ctx.col(f, (0.020, 0.014, LF - 0.03), tuple(e / 2), (ang, 0, 0))
    R = [(0.0190, 0.0060), (0.0205, 0.0000), (0.0205, -0.0220), (0.0300, -0.0330), (0.0480, -0.0480), (0.0620, -0.0700), (0.0690, -0.0920), (0.0705, -0.1080)]; Q = [k.c(hl.lathe("shade", [(0, 0.0075), (0.0170, 0.0075)] + R, (0, -0.0180, 0), None, None, 40), o_), k.c(hl.lathe("inner", [(r - 0.0010, z - 0.0004) for r, z in R[3:]][::-1] + [(0.0150, -0.0260), (0, -0.0260)], (0, -0.0180, 0), None, None, 40), "kwhite")]
    Q.append(k.c(hl.tube("rim", [(0.0705 * math.cos(math.tau * i / 40), -0.0180 + 0.0705 * math.sin(math.tau * i / 40), -0.1082) for i in range(40)], 0.0014, n=6, closed=True), o_)); Q.append(k.c(hl.cyl("neck", 0.0062, 0.0200, (0, 0.002, 0), None, None, 0.0008, 14, axis="y"), st)); Q.append(k.c(hl.cyl("socket", 0.0150, 0.0160, (0, -0.0180, -0.0400), None, None, 0.0006, 24), "kwhite"))
    h = join_at([bake(q) for q in Q], "lamp_head", f, H - E); ctx.hs(h, {"joint": "rotary", "axis": "x", "min": -45, "max": 45, "name": "lamp shade", "part": "head", "feel": "knob", "friction": 1.0, "mass": 0.2}); ctx.col(h, (0.128, 0.128, 0.070), (0, -0.0180, -0.0730)); ctx.col(h, (0.044, 0.044, 0.050), (0, -0.0180, -0.0170))
    bulb(ctx, -0.0380, group, h, 0.72, (0, -0.0180), up=False); ctx.fx("beam", {"part": "beam", "watts": watts}, (0, -0.0180, -0.070), h); ctx.fx("glow", {"light": {"group": group, "type": "point", "size": [0.13, 0.13], "watts": round(watts * 0.5, 2), "kelvin": 2700}}, (0, -0.0180, -0.135), h)
    s = join_at([bake(k.c(hl.lathe("key", [(0, 0), (0.0100, 0), (0.0108, 0.0012), (0.0100, 0.0085), (0.0090, 0.0098), (0, 0.0100)], (0, 0, 0), None, None, 18), "kwhite")), bake(k.c(hl.box("mark", (0.0016, 0.0085, 0.0008), (0, -0.0045, 0.0101), None, None, 0.0002, 1), bk))], "lamp_switch", root, (0.0320, -0.0400, 0.0166)); ctx.hs(s, {"joint": "rotary", "axis": "z", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(s, (0.020, 0.020, 0.011), (0, 0, 0.0055))
    ctx.col(root, (0.142, 0.142, 0.0165), (0, 0, 0.00875)); ctx.col(root, (0.024, 0.024, 0.044), (0, S.y, 0.038)); ctx.hs(root, {"prop": True, "mass": 1.7, "mat": "metal", "collider": "compound", "behavior": "lamp_study", "group": group, "name": "desk lamp", "com": [0, 0, 0.03]}); return root

def night(ctx, k, root, group="f2_kid_night", **_):
    foot = k.beech(hl.lathe("foot", [(0, 0), (0.0370, 0), (0.0385, 0.0015), (0.0385, 0.0115), (0.0365, 0.0135), (0, 0.0135)], (0, 0, 0), None, None, 40), 4); stem = k.c(hl.lathe("stem", hl.catmull([(0.0260, 0.0130), (0.0245, 0.0220), (0.0200, 0.0400), (0.0185, 0.0560), (0.0200, 0.0640)], 3), (0, 0, 0), None, None, 32), "kwhite"); join_at([bake(foot), bake(stem)], "night_foot", root)
    pr = hl.catmull([(0.0190, 0.0600), (0.0380, 0.0575), (0.0465, 0.0605), (0.0485, 0.0680), (0.0450, 0.0830), (0.0330, 0.0980), (0.0170, 0.1060)], 4) + [(0, 0.1085)]; cap = bake(hl.lathe("cap", pr, (0, 0, 0), ctx.mat("kid_night"), None, 44)); dots = []
    T = tree(cap)
    for a, z, r in ((-90, 0.082, 0.0066), (-38, 0.092, 0.0050), (20, 0.079, 0.0060), (75, 0.090, 0.0046), (128, 0.076, 0.0064), (185, 0.091, 0.0054), (232, 0.077, 0.0048), (-62, 0.0685, 0.0036), (150, 0.0980, 0.0032)):                             # printed dots: thin lenses on the skin
        d = Vector((math.cos(RAD(a)), math.sin(RAD(a)), 0)); h = T.ray_cast(Vector((0, 0, z)) + d * 0.09, -d); p, n = h[0], h[1]
        if p is None: continue
        o = hl.lathe("dot", [(r, -0.0004), (r * 0.8, 0.00045), (0, 0.00075)], (0, 0, 0), None, None, 14); bake(o); n = Vector(n) if Vector(n).dot(d) > 0 else -Vector(n); u = Vector((0, 0, 1)).cross(n).normalized(); v = n.cross(u); M = Matrix(((u.x, v.x, n.x, p[0]), (u.y, v.y, n.y, p[1]), (u.z, v.z, n.z, p[2]), (0, 0, 0, 1))); o.data.transform(M); o.data.update(); dots.append(k.c(o, "korange"))
    c = join_at([cap], "night_cap", root); c["group"] = group; join_at(dots, "night_dots", root)
    ctx.fx("light", {"light": {"group": group, "type": "point", "size": [0.09, 0.09], "watts": 0.35, "kelvin": 2200}}, (0, 0, 0.125), root); k.cols(root, ((0.066, 0.066, 0.058), (0, 0, 0.029 + GAP)), ((0.080, 0.080, 0.036), (0, 0, 0.076))); return k.prop(root, 0.16, "rubber", "night light", "compound", behavior="toys", toy="night_light", group=group)

build = assembler({"lamp": lamp, "night": night}, "kid_")
