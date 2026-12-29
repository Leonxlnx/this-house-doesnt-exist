"""Phone charging. kind = brick (plugged into an outlet: origin on the face of the outlet, front -Y, cable hangs down and is cut by `drop` m, static), plug (loose brick, prop), cable (loose coil, prop),
cord (static cable along points=[[x, y, z], ...], end="usb" shows its plug at the last point), dock (round pad, prop)."""
import math
import hl
from desk_common import cable, join, move, paint, prop, rest
from desk_device import edge, patch, shell
META = {"id": "charger", "size": [0.100, 0.100, 0.008], "room": "f1_kitchen"}

def usbc(ctx, p, d, sw="p_white"):
    """Cable end: p = where the cable leaves the plug, d = direction the plug points to."""
    a = hl.extrude("plug", hl.rounded_rect(0.0112, 0.0058, 0.0024, 3), 0.0165, (0, 0, 0), None, None, 0.0006, 1); paint(ctx, a, sw); b = hl.extrude("metal", hl.rounded_rect(0.0084, 0.0026, 0.0012, 3), 0.0065, (0, 0, 0.0163), None, None, 0, 1); paint(ctx, b, "m_steel"); s = hl.lathe("relief", [(0.0018, -0.0100), (0.0024, -0.0090), (0.0026, 0.0002)], n=10); paint(ctx, s, sw); o = join([a, b, s], "usb"); d = hl.Vector(d).normalized(); w = d.cross(hl.Vector((0, 0, 1))); w = w.normalized() if w.length > 1e-3 else hl.Vector((1, 0, 0)); h = d.cross(w)                 # lies flat: the wide side is level
    o.data.transform(hl.Matrix.Translation(p) @ hl.Matrix((w, h, d)).transposed().to_4x4()); o.data.update(); return o

def block(ctx, depth=0.030):
    q = hl.extrude("brick", hl.rounded_rect(0.0320, 0.0400, 0.0060, 4), depth, (0, 0, 0), None, None, 0.0028, 2, rot=(90, 0, 0)); paint(ctx, q, "p_white"); return q

def build(ctx, seed=0, kind="cable", points=None, drop=0.45, end="usb", n=0, r=0.0017):
    root = ctx.root("charger"); sw = ["cord_white", "cord_black"][n % 2]; pl = ["p_white", "p_soft"][n % 2]
    if kind == "brick":
        P = [block(ctx), usbc(ctx, (0, -0.0455, -0.004), (0, 1, 0)), cable(ctx, "cable", [(0, -0.0500, -0.004), (0, -0.0640, -0.008), (0.003, -0.0690, -0.030), (0.004, -0.0560, -0.090), (-0.002, -0.0300, -0.190), (0.003, -0.0120, -0.300), (0, -0.0070, -drop)], r, sw, 8, 6)]; join(P, "charger", root); ctx.col(root, (0.032, 0.031, 0.040), (0, -0.0155, 0)); return ctx.hs(root, {"mat": "plastic", "name": "charger"})
    if kind == "plug":
        b = block(ctx, 0.0300); P = [b, patch(ctx, "port", 0.0092, 0.0034, 0.0016, (0, -0.0300, 0), "p_black", 0.0001, 3, "-y")]; P += [paint(ctx, hl.box("blade", (0.0015, 0.0165, 0.0063), (s * 0.0064, 0.0082, 0.0030), None, None, 0.0003, 1), "m_brass") for s in (-1, 1)]; o = join(P, "charger"); move(o, (0, 0.007, 0), (0, 90, 0)); rest(o); o.parent = root; ctx.col(root, (0.040, 0.030, 0.032), (0, -0.008, 0.016)); return prop(ctx, root, 0.041, "plastic", "charger")
    if kind == "cord":
        p = [tuple(q) for q in (points or [(0, 0, 0.002), (0.12, 0.03, 0.002), (0.2, -0.05, 0.002)])]; P = [cable(ctx, "cable", p, r, sw, 8, 8)]
        if end == "usb": a, b = hl.Vector(p[-2]), hl.Vector(p[-1]); d = (b - a).normalized(); d.z = 0; P.append(usbc(ctx, tuple(b + hl.Vector((0, 0, 0.0014))), tuple(d), pl))
        join(P, "cord", root); return ctx.hs(root, {"mat": "rubber", "name": "charging cable"})
    if kind == "dock":
        b = shell(ctx, "pad", 0, 0, 0, [(0.0030, 0), (0.0006, 0.0008), (0, 0.0026), (0.0004, 0.0052), (0.0022, 0.0066), (0.0040, 0.0068)], "p_soft", {-1: "rubber_black"}, outline=lambda i: hl.circle(0.0490 - i, 40)); ring = hl.lathe("ring", [(0.0300, 0.00685), (0.0300, 0.0070), (0.0307, 0.0070), (0.0307, 0.00685)], n=36); paint(ctx, ring, "p_grey"); lamp = patch(ctx, "lamp", 0.0050, 0.0012, 0.0005, (0, -0.0485, 0.0036), "p_lightblue", 0.0003, 2, "-y"); P = [b, ring, lamp, cable(ctx, "tail", [(0, 0.0480, 0.0036), (0.002, 0.0600, 0.0034), (0.010, 0.0760, 0.0022), (0.030, 0.0820, 0.0020), (0.046, 0.0720, 0.0020)], 0.0019, "cord_black", 8, 5)]; join(P, "dock", root); q = hl.cyl("col_dock", 0.0490, 0.0068, (0, 0, 0), None, root, 0, 18); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, 0.088, "plastic", "charging pad")
    pts = []; k = 3.3                                                             # a coil that sprang open, both ends stick out
    for i in range(46): t = i / 45; a = -0.6 + t * k * 2 * math.pi; q = 0.047 + 0.007 * math.sin(t * 9 + 1) + 0.004 * math.sin(t * 23); pts.append((q * 1.22 * math.cos(a) + 0.006 * math.sin(t * 7), q * math.sin(a) + 0.004 * math.cos(t * 5), 0.0019 + 0.0062 * abs(math.sin(t * k * math.pi + 0.4)) * (0.35 + 0.65 * t) * (0 < i < 45)))
    pts = [(pts[0][0] + 0.004, pts[0][1] - 0.040, 0.0022), (pts[0][0] + 0.006, pts[0][1] - 0.020, 0.0019)] + pts + [(pts[-1][0] - 0.026, pts[-1][1] + 0.010, 0.0030), (pts[-1][0] - 0.048, pts[-1][1] + 0.008, 0.0022)]
    d0 = hl.Vector(pts[0]) - hl.Vector(pts[1]); d1 = hl.Vector(pts[-1]) - hl.Vector(pts[-2]); d0.z = d1.z = 0; P = [cable(ctx, "cable", pts, r, sw, 7, 2), usbc(ctx, (pts[0][0], pts[0][1], 0.0030), tuple(d0), pl), usbc(ctx, (pts[-1][0], pts[-1][1], 0.0030), tuple(d1), pl)]; o = join(P, "cable"); rest(o); o.parent = root
    for i in range(12): a = 2 * math.pi * i / 12; ctx.col(root, (0.022, 0.030, 0.0075), (0.0560 * math.cos(a), 0.0470 * math.sin(a), 0.0042), (0, 0, math.degrees(a)))
    return prop(ctx, root, 0.027, "rubber", "charging cable")
