"""USB stick, lies along X, plug towards -X. n = 0 black with a steel swivel cover, 1 blue with its cap on, 2 red without a cap (the cap is lost)."""
import hl
from desk_common import join, move, paint, prop, rest
from desk_device import edge, patch, shell
META = {"id": "usb_stick", "size": [0.057, 0.019, 0.0088], "room": "f2_office"}

def build(ctx, seed=0, n=0):
    root = ctx.root("usb_stick"); n %= 3; sw = ["p_soft", "p_blue", "p_red"][n]; b = shell(ctx, "body", 0.0380, 0.0172, 0.0050, edge(0.0006, 0.0082, 0.0016, 0.0016), sw, None, 4); move(b, (0.0085, 0, 0)); P = [b]
    if n != 1:
        p = hl.box("plug", (0.0142, 0.0121, 0.0046), (-0.0172, 0, 0.0044), None, None, 0.0003, 1); paint(ctx, p, "m_steel"); P.append(p); P += [patch(ctx, "hole", 0.0022, 0.0024, 0, (-0.0190, s * 0.0030, 0.0067 if q > 0 else 0.0021), "p_black", 0.00005, 3, "z" if q > 0 else "-z") for s in (-1, 1) for q in (-1, 1)]; P.append(patch(ctx, "tongue", 0.0098, 0.0017, 0, (-0.0243, 0, 0.0036), "p_white", 0.00005, 3, "-x")); P.append(patch(ctx, "gap", 0.0106, 0.0020, 0, (-0.0243, 0, 0.0055), "p_black", 0.00004, 3, "-x"))
    if n == 0:
        for z in (0.0001, 0.0083): c = hl.extrude("cover", [(-0.0110, -0.0088), (0.0190, -0.0088), (0.0235, -0.0070), (0.0262, 0), (0.0235, 0.0070), (0.0190, 0.0088), (-0.0110, 0.0088)], 0.0006, (0.0035, 0, z), None, None, 0.0001, 1); paint(ctx, c, "m_alu"); P.append(c)
        w = hl.box("bow", (0.0006, 0.0170, 0.0088), (-0.0072, 0, 0.0045), None, None, 0, 1); paint(ctx, w, "m_alu"); q = hl.cyl("rivet", 0.0028, 0.0092, (0.0215, 0, 0), None, None, 0.0004, 16); paint(ctx, q, "m_steel"); P += [w, q]
        P = [move(o, (0, 0, 0)) for o in P]
    if n == 1: c = shell(ctx, "cap", 0.0190, 0.0172, 0.0046, edge(0.0006, 0.0082, 0.0016, 0.0016), sw, None, 4); move(c, (-0.0202, 0, 0)); P += [c, patch(ctx, "label", 0.020, 0.0110, 0.001, (0.0100, 0, 0.0082), "p_offwhite", 0.00004)]
    loop = hl.sweep("eye", [(0.0262 + 0.0030 * a, 0.0030 * b, 0.0044) for a, b in hl.circle(1, 12)], hl.circle(0.0007, 6), closed=True); paint(ctx, loop, "m_steel" if n == 0 else sw); P.append(loop); o = join(P, "stick"); rest(o); o.parent = root; ctx.col(root, (0.0380, 0.0172, 0.0084), (0.0085, 0, 0.0042)); ctx.col(root, (0.018, 0.0125 if n != 1 else 0.0172, 0.0084), (-0.0180, 0, 0.0042)); return prop(ctx, root, 0.0095, "plastic", "USB stick")
