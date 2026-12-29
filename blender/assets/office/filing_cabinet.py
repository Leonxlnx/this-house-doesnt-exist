"""Lateral filing cabinet, 76 x 46 x 70 cm, two drawers with hanging files. Origin: floor, middle, front -Y. TOP = 0.70. Parts drawer_1 (upper), drawer_2."""
import math
import hl
from office_common import Kit
META = {"id": "filing_cabinet", "size": [0.76, 0.46, 0.70], "room": "f2_office"}
W, D, TOP = 0.760, 0.440, 0.700
FRONT = ((0.378, 0.296), (0.074, 0.296))

def build(ctx, seed=0):
    root = ctx.root("filing_cabinet"); k = Kit(ctx, seed); h, y0, y1, m = W / 2, -D / 2 - 0.010, D / 2 - 0.010, "office_powder"
    k.box((-h, y0 - 0.020, TOP - 0.024), (h, y1, TOP), m, 0.004); k.box((-h + 0.004, y0 + 0.018, 0), (h - 0.004, y1 - 0.004, 0.070), "p_dark", 0.002); k.box((-h, y0, 0.068), (h, y1, 0.072), m, 0.0006, 1); k.box((-h, y1 - 0.0012, 0.070), (h, y1, TOP - 0.020), m, 0.0004, 1)
    for s in (-1, 1): k.box((s * h, y0, 0.068), (s * (h - 0.0012), y1, TOP - 0.020), m, 0.0004, 1); k.box((s * (h - 0.0012), y0, 0.072), (s * (h - 0.016), y0 + 0.014, TOP - 0.024), m, 0.0006, 1)
    k.done("case", root); r = k.rng
    for i, (z, fh) in enumerate(FRONT):
        y = y0; b = z + 0.018; k.box((-h + 0.002, y - 0.020, z), (h - 0.002, y, z + fh), m, 0.003); k.box((-0.110, y - 0.0205, z + fh - 0.048), (0.110, y - 0.0196, z + fh - 0.020), "p_soft", 0.0004, 1); k.box((-0.114, y - 0.0240, z + fh - 0.022), (0.114, y - 0.0190, z + fh - 0.0150), m, 0.002)
        k.box((-0.300, y - 0.0212, z + fh - 0.052), (-0.215, y - 0.0198, z + fh - 0.018), "steel", 0.0006, 1); k.print(("steel_tag", "spec")[i], 0.074, 0.026, (-0.2575, y - 0.0212, z + fh - 0.035), "-y")
        if i == 0: k.cyl(0.0090, 0.0024, (0.330, y - 0.020, z + fh - 0.034), "chrome", "y", 0.0006, 20); k.box((0.3292, y - 0.0229, z + fh - 0.039), (0.3308, y - 0.0223, z + fh - 0.029), "p_soft", 0, 1)
        x1 = h - 0.022; k.box((-x1, y, b), (x1, y + 0.395, b + 0.0012), m, 0, 1); k.box((-x1, y + 0.394, b), (x1, y + 0.395, b + 0.120), m, 0, 1)
        for s in (-1, 1): k.box((s * x1, y, b), (s * (x1 - 0.0012), y + 0.395, b + 0.120), m, 0, 1); k.box((s * (x1 + 0.0004), y + 0.01, b + 0.03), (s * (x1 + 0.0068), y + 0.380, b + 0.07), "steel", 0.0006, 1)
        # hanging files, read from the side: a dense left half, the rest leans
        for q in (0.030, 0.345): k.rod((-x1, y + q, b + 0.246), (x1, y + q, b + 0.246), 0.0022, "steel", 6); [k.box((s * x1, y + q - 0.005, b + 0.100), (s * (x1 - 0.0022), y + q + 0.005, b + 0.2495), "steel", 0.0006, 1) for s in (-1, 1)]        # rails, and the uprights that carry them
        x = -x1 + 0.012
        while x < x1 - 0.040:
            t = r.uniform(0.003, 0.016); lean = r.uniform(-3, 3) + (7 if x > 0.12 else 0); k.box((x, y + 0.034, b + 0.020), (x + t, y + 0.341, b + 0.243), r.choice(("kraft", "p_green", "p_green", "p_green", "kraft")), 0.0006, 1, rot=(0, lean * 0.35, 0)); w = math.radians(lean * 0.35) * 0.113; k.box((x + t / 2 + w - 0.0007, y + 0.022, b + 0.2360), (x + t / 2 + w + 0.0007, y + 0.353, b + 0.2508), "steel_dark", 0, 1)       # its rod lies on both rails
            if r.random() < 0.55: q = r.uniform(0.05, 0.27); k.box((x + t * 0.3, y + q, b + 0.238), (x + t * 0.3 + 0.0012, y + q + 0.050, b + 0.255), r.choice(("p_white", "p_yellow", "p_white")), 0, 1)
            x += t + r.uniform(0.004, 0.010) + (0.022 if x > 0.12 else 0)
        o = k.done(f"drawer_{i + 1}", root); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.330, "feel": "drawer_soft", "mass": 16 if i else 12, "part": "drawer", "name": "file drawer"}); ctx.col(o, (W - 0.004, 0.020, fh), (0, y - 0.010, z + fh / 2)); ctx.col(o, (2 * x1, 0.392, 0.235), (0, y + 0.197, b + 0.120))
    ctx.col(root, (W, D + 0.020, 0.024), (0, -0.020, TOP - 0.012)); ctx.col(root, (W, D - 0.02, 0.070), (0, 0, 0.035)); ctx.col(root, (W, 0.004, TOP - 0.07), (0, y1 - 0.002, (TOP + 0.07) / 2))
    for s in (-1, 1): ctx.col(root, (0.006, D, TOP - 0.07), (s * (h - 0.003), -0.010, (TOP + 0.07) / 2))
    return ctx.hs(root, {"name": "filing cabinet"})
