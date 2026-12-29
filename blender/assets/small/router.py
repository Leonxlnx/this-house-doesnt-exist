"""Wireless router, stands on a shelf, front with the lamps towards -Y. n = 0 black, 1 white. Lamps blink (gadget_desk; parts led_a, led_b). Behind it a power and a network cable, cut where they go down behind the furniture (cables=False: none)."""
import math
import hl
from desk_common import cable, join, lay, move, paint, prop
from desk_device import patch, shell, edge
META = {"id": "router", "size": [0.230, 0.150, 0.170], "room": "f2_office"}

def build(ctx, seed=0, n=0, cables=True, drop=0.30):
    root = ctx.root("router"); n %= 2; sw = ["p_soft", "p_offwhite"][n]; W, D = 0.230, 0.140; b = shell(ctx, "body", W, D, 0.016, [(0.0060, 0.0030), (0.0010, 0.0050), (0, 0.0090), (0, 0.0190), (0.0020, 0.0245), (0.0070, 0.0275)], sw, None, 5)
    for v in b.data.vertices: v.co.z = max(v.co.z, 0) * (1 + 0.25 * (v.co.y + D / 2) / D) if v.co.z > 0.012 else v.co.z                 # rises to the back
    slope = 0.0275 * 0.25 / D; zt = lambda y: 0.0275 * (1 + 0.25 * (y + D / 2) / D); P = [b]
    for i in range(9): y = -0.018 + i * 0.0072; P.append(patch(ctx, "vent", 0.150 - 0.010 * abs(i - 4), 0.0026, 0.0012, (0, y, zt(y) + 0.00004), "p_black" if n == 0 else "p_grey", 0.00005))
    bar = patch(ctx, "bar", 0.0600, 0.0080, 0.0010, (-0.060, -D / 2 + 0.0145, 0), "p_black", 0.0003); bar.data.transform(hl.Matrix.Translation((0, 0, zt(-D / 2 + 0.0145) - 0.00005)) ); lay(ctx, bar, "router_leds", "z"); P.append(bar); P += [patch(ctx, "foot", 0.014, 0.014, 0.006, (x, y, 0.0035), "rubber_black", 0.0035, 3, "-z") for x in (-0.09, 0.09) for y in (-0.05, 0.05)]
    for i, x in enumerate((-0.098, -0.040, 0.040, 0.098)):                       # antennas, never quite parallel
        lean, back = [-9, 2, -3, 14][i], [-4, 3, 0, -7][i]; hub = hl.cyl("hub", 0.0060, 0.0130, (x, D / 2 - 0.001, 0.0180), None, None, 0.0010, 14, axis="y"); hub.data.transform(hl.Matrix.Translation((0, 0.0130, 0))); paint(ctx, hub, sw); a = hl.sweep("antenna", [(0, 0, 0), (0, 0, 0.012), (0, 0, 0.060), (0, 0, 0.1480), (0, 0, 0.1500)], hl.rounded_rect(0.0125, 0.0066, 0.0026, 2), up=(0, 1, 0), scale=[0.92, 1.0, 1.0, 0.86, 0.60]); paint(ctx, a, sw); move(a, (x, D / 2 + 0.0080, 0.0160), (-back, lean, 0)); P += [hub, a]
    P += [patch(ctx, "socket", 0.0135, 0.0115, 0.0008, (-0.060 + i * 0.0165 + (0.006 if i else 0), D / 2 + 0.0001, 0.0140), ["p_blue", "p_yellow", "p_yellow", "p_yellow"][i], 0.0004, 2, "y") for i in range(4)] + [patch(ctx, "hole", 0.0112, 0.0070, 0, (-0.060 + i * 0.0165 + (0.006 if i else 0), D / 2 + 0.0005, 0.0136), "p_black", 0.0001, 2, "y") for i in range(4)]
    if cables:
        e = [(-0.060, D / 2 + 0.010, 0.0140), (-0.060, D / 2 + 0.034, 0.0125), (-0.052, D / 2 + 0.055, 0.0030), (-0.040, D / 2 + 0.075, -0.030), (-0.036, D / 2 + 0.080, -drop)]; plug = hl.box("rj", (0.0112, 0.0190, 0.0078), (-0.060, D / 2 + 0.0070, 0.0136), None, None, 0.0006, 1); paint(ctx, plug, "p_clearblue"); P += [plug, cable(ctx, "net", e, 0.0027, "p_blue", 8, 5)]; f = [(0.066, D / 2 + 0.014, 0.0135), (0.066, D / 2 + 0.032, 0.0110), (0.058, D / 2 + 0.052, 0.0020), (0.050, D / 2 + 0.076, -0.034), (0.052, D / 2 + 0.080, -drop)]; jack = hl.cyl("jack", 0.0050, 0.0170, (0.066, D / 2 + 0.0165, 0.0135), None, None, 0.0008, 12, axis="y"); paint(ctx, jack, "p_black"); P += [jack, cable(ctx, "power", f, 0.0019, "cord_black", 8, 5)]
    join(P, "router", root); y = -D / 2 + 0.0145 + 0.0012
    def lamp(i): o = hl.cyl("lamp", 0.0011, 0.0003, (-0.060 - 0.030 + 0.006 + i * 0.012, y, zt(y) + 0.00022), None, None, 0, 10); o.data.materials.append(ctx.mat("dsk_led")); return o
    join([lamp(0), lamp(1), lamp(2)], "leds", root)
    for part, i in (("led_a", 3), ("led_b", 4)): o = join([lamp(i)], part, root); ctx.hs(o, {"part": part})
    ctx.col(root, (W, D, 0.0330), (0, 0, 0.0165)); [ctx.col(root, (0.014, 0.012, 0.145), (x + [-0.012, 0.003, -0.004, 0.018][i], D / 2 + 0.0080, 0.0920), (0, [-9, 2, -3, 14][i], 0)) for i, x in enumerate((-0.098, -0.040, 0.040, 0.098))]
    ctx.hs(root, {"mat": "plastic", "name": "router", "behavior": "gadget_desk", "kind": "router"}) if cables else prop(ctx, root, 0.46, "plastic", "router", behavior="gadget_desk", kind="router"); return root
