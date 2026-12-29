"""Drawer unit on castors for under the desk, 40 x 52 x 55 cm, pale steel, three drawers (6, 6 and 30 cm), a lock that never had a key. Origin: floor, middle. Front -Y.
Parts drawer_1 (top) to drawer_3. INNER: (half width, depth from, to, floor of each drawer above the floor) for things in the drawers: place them with on=<id>, at=(x, y, FLOOR[i] + 0.0005)."""
import math
import hl
from office_common import Kit
META = {"id": "pedestal", "size": [0.40, 0.52, 0.55], "room": "f2_office"}
W, D, H, Z0 = 0.40, 0.50, 0.55, 0.055
FRONTS = ((0.405, 0.115), (0.283, 0.115), (0.072, 0.204))          # lower edge and height of the drawer fronts: 7 mm gaps between them, top panel 22 mm
FLOOR = tuple(z + 0.016 for z, _ in FRONTS); INNER = (0.172, -0.225, 0.195)

def drawer(ctx, k, root, i, z, h):
    y = -D / 2; w = W - 0.006; f = 0.0009; hi = h - 0.030; b = z + 0.015                # sheet of 0.9 mm
    k.box((-w / 2, y - 0.018, z), (w / 2, y, z + h), "office_powder", 0.0025)
    # sunk grip at the upper edge: a dark hollow under a rolled lip
    k.box((-0.075, y - 0.0186, z + h - 0.030), (0.075, y - 0.0176, z + h - 0.010), "p_soft", 0.0003, 1); k.box((-0.078, y - 0.0215, z + h - 0.012), (0.078, y - 0.0170, z + h - 0.0065), "office_powder", 0.002)
    k.box((-0.1765, y, b), (0.1765, 0.205, b + f), "office_powder", 0, 1); k.box((-0.1765, 0.204, b), (0.1765, 0.205, b + hi), "office_powder", 0, 1)
    for s in (-1, 1): k.box((s * 0.1765, y, b), (s * 0.1756, 0.205, b + hi), "office_powder", 0, 1); k.box((s * 0.1768, y + 0.02, b + 0.020), (s * 0.1850, 0.190, b + 0.046), "steel", 0.001, 1)
    if i == 0: k.cyl(0.0085, 0.0022, (0.160, y - 0.018, z + h - 0.020), "chrome", "y", 0.0006, 20); k.box((0.1592, y - 0.0205, z + h - 0.0245), (0.1608, y - 0.0200, z + h - 0.0155), "p_soft", 0, 1)
    if i == 2: k.print("sticky_a", 0.050, 0.050, (-0.085, y - 0.0181, z + 0.110), "-y", 0.00015)                          # one of his notes came along with the old desk
    o = k.done(f"drawer_{i + 1}", root); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.36, "feel": "drawer_soft" if i != 1 else "drawer_old", "mass": [2.4, 2.4, 5.2][i], "part": "drawer", "name": "drawer"})
    ctx.col(o, (w, 0.018, h), (0, y - 0.009, z + h / 2)); ctx.col(o, (0.353, 0.455, 0.004), (0, -0.0225, b - 0.0011)); ctx.col(o, (0.353, 0.004, hi), (0, 0.203, b + hi / 2))
    for s in (-1, 1): ctx.col(o, (0.004, 0.455, hi), (s * 0.1745, -0.0225, b + hi / 2))
    return o

def build(ctx, seed=0):
    root = ctx.root("pedestal"); k = Kit(ctx, seed); t = 0.0012; y0, y1 = -D / 2, D / 2 - 0.0
    k.box((-W / 2, y0 - 0.018, H - 0.022), (W / 2, y1, H), "office_powder", 0.003); k.box((-W / 2, y0, Z0), (W / 2, y1, Z0 + 0.012), "office_powder", 0.001)
    for s in (-1, 1): k.box((s * W / 2, y0, Z0), (s * (W / 2 - t), y1, H - 0.020), "office_powder", 0.0005, 1); k.box((s * (W / 2 - t), y0 + 0.02, Z0 + 0.03), (s * 0.186, y1 - 0.03, Z0 + 0.034), "steel", 0, 1)
    k.box((-W / 2, y1 - t, Z0), (W / 2, y1, H - 0.020), "office_powder", 0.0005, 1)
    for sx in (-1, 1):
        for sy in (-1, 1):                         # twin wheel castors, each turned the way it was last pushed
            x, y = sx * 0.155, sy * 0.200; k.cyl(0.011, 0.014, (x, y, Z0 - 0.0138), "steel_dark", n=14); a = {(-1, -1): -31, (1, -1): 52, (-1, 1): 14, (1, 1): 9}[sx, sy]
            for q in (-1, 1): u, v = math.cos(math.radians(a)), math.sin(math.radians(a)); k.cyl(0.0205, 0.012, (x + (q * 0.0095 - 0.006) * u, y + (q * 0.0095 - 0.006) * v, 0.0205), "p_black", "x", 0.004, 20, rot=(0, 0, a))
            k.box((x - 0.013, y - 0.016, 0.022), (x + 0.013, y + 0.016, Z0 - 0.012), "p_dark", 0.005, rot=(0, 0, a))
    k.done("case", root)
    for i, (z, h) in enumerate(FRONTS): drawer(ctx, k, root, i, z, h)
    ctx.col(root, (W, D + 0.018, 0.022), (0, -0.009, H - 0.011)); ctx.col(root, (W, D, 0.012), (0, 0, Z0 + 0.006)); ctx.col(root, (W, 0.004, H - Z0), (0, y1 - 0.002, (H + Z0) / 2)); ctx.col(root, (0.35, 0.44, Z0), (0, 0, Z0 / 2))
    for s in (-1, 1): ctx.col(root, (0.004, D, H - Z0), (s * (W / 2 - 0.002), 0, (H + Z0) / 2))
    return ctx.hs(root, {"name": "drawer unit"})
