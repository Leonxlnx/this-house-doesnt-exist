"""10 inch tablet. kind = bare (lies, screen up), folio (closed in its cover), stand (leans in the folded cover, landscape, looks to -Y). n = 0 grey with navy cover, 1 silver with cognac cover. Touch: it wakes (gadget_screen)."""
import math
import hl
from desk_common import join, move, paint, prop, rest, slab, reading
from desk_device import edge, patch, screen, shell
META = {"id": "tablet", "size": [0.178, 0.248, 0.007], "room": "f1_living"}
W, H, T, R = 0.178, 0.248, 0.0066, 0.0110

def body(ctx, n):
    """Parts of the bare tablet, screen side +z, plus the size of the picture."""
    sw = ["m_aludark", "m_alu"][n % 2]; P = [shell(ctx, "body", W, H, R, edge(0, T, 0.0026, 0.0009), sw, {-2: "p_blackgloss"}, 6)]
    P.append(patch(ctx, "camera", 0.0100, 0.0100, 0.0048, (W / 2 - 0.0165, H / 2 - 0.0165, 0), "p_blackgloss", 0.0009, 5, "-z", 0.0003)); P.append(patch(ctx, "port", 0.0092, 0.0032, 0.0015, (0, -H / 2, T * 0.5), "p_black", 0.0001, 3, "-y")); P.append(patch(ctx, "power", 0.0110, 0.0024, 0.0011, (0.060, H / 2 - 0.0001, T * 0.5), sw, 0.0006, 3, "y", 0.0002)); P.append(patch(ctx, "eye", 0.0030, 0.0030, 0.0014, (0, H / 2 - 0.0050, T), "p_soft", 0.00003, 3)); return P

def build(ctx, seed=0, kind="bare", n=0):
    root = ctx.root("tablet"); hs = {"behavior": "gadget_screen", "kind": "tablet", "look": n % 2}; cover = ["p_navy", "tan_leather"][n % 2]
    if kind == "stand":
        t = 0.0024; a = math.radians(64); c, s = math.cos(a), math.sin(a); y0 = -0.040; P = body(ctx, n)
        for q in P: q.data.transform(hl.Matrix.Rotation(math.radians(90), 4, "Z"))                                   # landscape: the long side is level
        tilt = hl.Matrix.Translation((0, y0, t + 0.0010)) @ hl.Matrix.Rotation(a, 4, "X") @ hl.Matrix.Translation((0, W / 2, 0))
        back = shell(ctx, "back", H + 0.006, W * 0.62, 0.006, edge(0, t, 0.0007, 0.0007, 2), cover, {-2: "felt"}, 4); back.data.transform(hl.Matrix.Translation((0, W * 0.19, -t))); P.append(back)
        for q in P: q.data.transform(tilt)
        base = shell(ctx, "base", H + 0.006, 0.150, 0.006, edge(0, t, 0.0007, 0.0007, 2), cover, {-2: "felt"}, 4); base.data.transform(hl.Matrix.Translation((0, y0 - 0.012 + 0.075, 0))); P.append(base); y1 = y0 - 0.012 + 0.150; mid = W * 0.42; top = (y0 + mid * c + t, t + 0.001 + mid * s - t); foot = (y1 - 0.0010, t * 0.7)
        L = math.dist(top, foot); strut = shell(ctx, "strut", H + 0.004, L, 0.003, edge(0, t, 0.0007, 0.0007, 2), cover, {-1: "felt"}, 3); b = math.atan2(top[1] - foot[1], top[0] - foot[0]); strut.data.transform(hl.Matrix.Translation((0, (top[0] + foot[0]) / 2, (top[1] + foot[1]) / 2)) @ hl.Matrix.Rotation(b, 4, "X") @ hl.Matrix.Rotation(math.pi, 4, "Z")); P.append(strut); o = join(P, "tablet"); o.parent = root
        e = hl.Matrix.Translation((0, y0, t + 0.0010)) @ hl.Matrix.Rotation(a, 4, "X"); at = e @ hl.Vector((0, W / 2, T)); scr = screen(ctx, root, H - 0.018, W - 0.018, 0.005, tuple(at), (64, 0, 0), 0.0003); m = e @ hl.Vector((0, W / 2, T / 2 - t / 2)); ctx.col(root, (H, W, T + t), tuple(m), (64, 0, 0)); ctx.col(root, (H, 0.150, t), (0, y0 - 0.012 + 0.075, t / 2)); ctx.col(root, (H, L * 0.92, t), (0, (top[0] + foot[0]) / 2, (top[1] + foot[1]) / 2), (math.degrees(b), 0, 0)); return prop(ctx, root, 0.72, "plastic", "tablet", landscape=True, **reading(0.46, 0), **hs)
    P = body(ctx, n); z = 0.0
    if kind == "folio":
        t = 0.0024; z = t; low = shell(ctx, "under", W + 0.007, H + 0.007, 0.0125, edge(0, t, 0.0008, 0.0004, 2), cover, None, 5); lid = shell(ctx, "lid", W + 0.007, H + 0.007, 0.0125, edge(z + T + 0.0004, z + T + 0.0004 + t, 0.0004, 0.0008, 2), cover, {-1: "felt"}, 5); spine = shell(ctx, "spine", 0.0030, H + 0.004, 0.0014, edge(0.0006, z + T + t, 0.0008, 0.0008, 2), cover, None, 3); spine.data.transform(hl.Matrix.Translation((-W / 2 - 0.0036, 0, 0)))
        [move(q, (0, 0, z)) for q in P]; groove = [patch(ctx, "crease", 0.0011, H + 0.0062, 0, (-W / 2 + W * k, 0, z + T + 0.0004 + t), ["p_black", "tan_leather"][n % 2], 0.00004) for k in (1 / 3, 2 / 3)]; P += [low, lid, spine, *groove]; o = join(P, "tablet"); o.parent = root; D = z + T + t + 0.0004; ctx.col(root, (W + 0.007, H + 0.007, D), (0, 0, D / 2)); return prop(ctx, root, 0.71, "plastic", "tablet in its cover")
    o = join(P, "tablet"); move(o, (0, 0, 0.0009)); o.parent = root; screen(ctx, root, W - 0.018, H - 0.018, 0.005, (0, 0, T + 0.0009), (0, 0, 0), 0.0003); ctx.col(root, (W, H, T + 0.0009), (0, 0, (T + 0.0009) / 2)); return prop(ctx, root, 0.47, "metal_thin", "tablet", **reading(0.38), **hs)
