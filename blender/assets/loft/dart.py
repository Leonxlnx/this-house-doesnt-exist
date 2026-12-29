"""Steel tip dart, 23 g: ground point, knurled barrel, white stem, four paper-thin flights. Lies along X, tip at +X (TIP), origin = centre of mass. look 0 red, 1 green flights. stuck: sits in the board at the start."""
import math
import hl
from loft_common import *
META = {"id": "dart", "size": [0.150, 0.036, 0.036], "room": "f3_loft"}
TIP = 0.0660

def build(ctx, seed=0, look=0, stuck=False):
    m = ctx.mat; root = ctx.root("dart"); steel, tung = m("chrome"), m("loft_tungsten"); fl = m("loft_flight_green" if look else "loft_flight_red"); L = lambda n, p, mt, k=18: at_rot(hl.lathe(n, p, (0, 0, 0), mt, None, min(k, 11)), (0, 0, 0), (0, 90, 0)); P = []
    P.append(L("point", [(0, TIP), (0.0004, TIP - 0.0014), (0.0011, TIP - 0.0110), (0.00115, 0.0340)][::-1], steel, 12)); b = [(0.0011, 0.0345), (0.0024, 0.0338), (0.0032, 0.0310)]; z = 0.0290
    for i in range(16): b += ([(0.0034, z), (0.0034, z - 0.0011), (0.0030, z - 0.0013), (0.0030, z - 0.0021)] if i % 3 == 0 else [(0.0034, z)]); z -= 0.0023
    b += [(0.0034, z), (0.0033, z - 0.0030), (0.0026, z - 0.0050), (0.0022, z - 0.0052)]; P.append(L("barrel", b[::-1], tung)); zb = z - 0.0050
    P.append(L("stem", [(0.0022, zb), (0.0024, zb - 0.0030), (0.0018, zb - 0.0080), (0.0019, zb - 0.0200), (0.0027, zb - 0.0250), (0.0024, zb - 0.0300), (0, zb - 0.0310)][::-1], m("loft_white_plastic"), 14)); x0 = zb - 0.0245; out = [(x0, 0.0008), (x0 - 0.0100, 0.0135), (x0 - 0.0185, 0.0180), (x0 - 0.0270, 0.0178), (x0 - 0.0330, 0.0130), (x0 - 0.0345, 0.0008)]; out = out[::-1]
    for i in range(4):
        a = RAD(90 * i + 45); V = [(x, r * math.cos(a) + s * 0.00016 * -math.sin(a), r * math.sin(a) + s * 0.00016 * math.cos(a)) for s in (-1, 1) for x, r in out]; n = len(out); P.append(np_mesh("flight", V, [tuple(range(n)), tuple(n + k for k in range(n))[::-1]] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], [(0, 0)] * (6 * n), fl, None, angle=30))
    one(P, "dart_mesh", root); ctx.hs(root, {"prop": True, "mass": 0.023, "mat": "metal", "collider": "compound", "behavior": "dart", "name": "dart", "tip": TIP, "stuck": bool(stuck), "grip": {"rot": [0, 90, 0]}}); ctx.col(root, (0.098, 0.0066, 0.0066), (0.012, 0, 0)); ctx.col(root, (0.036, 0.0250, 0.0250), (x0 - 0.0170, 0, 0), (45, 0, 0)); return root
