"""Wall calendar, open at July 2026, on a nail in the wall (the nail stays, the calendar swings when it is bumped and can be taken off). Origin = the nail at the wall plane, front -Y, hangs down 440 mm."""
import math, random
import numpy as np
import hl
from desk_common import child, join, limp, move, paint, prop, reading, slab
META = {"id": "wall_calendar", "size": [0.28, 0.01, 0.44], "room": "f1_kitchen"}

def build(ctx, seed=0, n=0):
    root = ctx.root("wall_calendar"); W, H = 0.280, 0.215; u = limp(seed + 2, 0.0008, 7); r = random.Random(seed); lift = 0.010 + 0.006 * r.random()
    up = slab(ctx, "photo", W, H, "cal_photo", "paper_big", "pages", t=0.0011, fn=lambda x, y: (x, y, u(x, y) * 0.6 + 0.0004), nx=8, ny=6, lines=True); move(up, (0, -0.010 - H / 2, 0))
    lo = slab(ctx, "month", W, H, "cal_month", "paper_big", "pages", t=0.0006, fn=lambda x, y: (x, y, u(x, y) + lift * np.clip(0.5 - y / H, 0, 1) ** 2.4 * (0.75 + 0.5 * x / W)), nx=10, ny=12, lines=True); move(lo, (0, -0.010 - H - 0.0065 - H / 2, 0)); parts = [up, lo]
    under = slab(ctx, "next", W - 0.001, H - 0.0015, "paper_big", "paper_big", "pages", t=0.0008, fn=lambda x, y: (x, y, 0 * x), nx=4, ny=4, lines=True); move(under, (0, -0.010 - H - 0.0065 - H / 2, 0)); parts.append(under)
    n = 26; x0 = -W / 2 + 0.012; step = (W - 0.024) / n; c = []                          # double loop wire binding between the pages
    for i in range(n + 1): x = x0 + i * step; c.append(hl.tube("loop", [(x, -0.0135 - H + 0.0075 * math.cos(a) , 0.0016 + 0.0042 * math.sin(a)) for a in np.linspace(-0.25, math.pi + 0.25, 7)], 0.00045, n=4))
    c.append(hl.tube("wire", [(-W / 2 + 0.010, -0.0135 - H, 0.0058), (W / 2 - 0.010, -0.0135 - H, 0.0058)], 0.0006, n=5)); wire = join(c, "wire"); paint(ctx, wire, "p_white"); parts.append(wire)
    nail = hl.lathe("nail", [(0, 0.0092), (0.0026, 0.0088), (0.0030, 0.0078), (0.0012, 0.0070), (0.0011, 0)], (0, 0.0006, 0), n=12); paint(ctx, nail, "m_steel"); hole = hl.cyl("hole", 0.0034, 0.0002, (0, -0.0168, 0.0016), None, None, 0, 14); paint(ctx, hole, "p_black"); move(nail, (0, 0, 0), (90, 0, 0)); nail.parent = root
    hang = hl.tube("loop", [(-0.010, -0.011, 0.0014), (-0.003, -0.0004, 0.0036), (0.003, -0.0004, 0.0036), (0.010, -0.011, 0.0014)], 0.0008, n=6, fillet=0.004); paint(ctx, hang, "p_white"); parts.append(hang); hl.delete(hole)
    o = join(parts, "calendar"); move(o, (0, 0, 0), (90, 0, 0)); move(o, (0, 0, 0), (0, r.uniform(-0.9, 0.9), 0)); c = child(ctx, root, "calendar"); o.parent = c
    ctx.col(c, (W - 0.004, 0.0050, 2 * H - 0.004), (0, -0.0032, -0.0135 - H)); prop(ctx, c, 0.19, "paper", "calendar", hang=[0, 0, 0], behavior="use_target", **reading(0.50, -14)); return root
