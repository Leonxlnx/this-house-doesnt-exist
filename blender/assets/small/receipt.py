"""Shop receipts on thermal paper. n = 0 groceries (260 mm long), 1 hardware store, 2 coffee. state = curl (as it comes off the roll), flat, ball."""
import random
import numpy as np
import hl
from desk_common import bend, limp, prop, rest, size_of, slab, reading, PAPER
from sheet import ball
META = {"id": "receipt", "size": [0.08, 0.15, 0.02], "room": "f1_kitchen"}

def build(ctx, seed=0, n=0, state="curl"):
    n %= 3; root = ctx.root("receipt"); w, h = size_of(f"receipt_{n}"); r = random.Random(seed + n * 3)
    if state == "ball": return ball(ctx, root, f"receipt_{n}", seed + 3, 0.016, 0.0012, "receipt")
    k = r.uniform(16, 26); lie = r.uniform(-0.2, 0.1) * h; under = limp(seed, 0.0003, 18)
    roll = (lambda s: k * np.clip(np.abs(s - lie) / (h * 0.5) - 0.12, 0, 1) ** 1.1) if state == "curl" else (lambda s: 1.2 + 0 * s); f = bend([(0.022, -5, 0.002)] if state == "flat" else [], roll, h + 0.02, anchor=lie); tw = r.uniform(-0.05, 0.05)
    def fn(x, y): Y, Z = f(y); return x + tw * (y - lie) * abs(y - lie) * 2, Y, Z * (1 + 0.05 * x / w) + under(x, y)
    o = slab(ctx, "receipt", w, h, f"receipt_{n}", "paper", t=0.00016, fn=fn, nx=4, ny=34, angle=45); low = -min(v.co.z for v in o.data.vertices); rest(o); o.parent = root; top = max(v.co.z for v in o.data.vertices); ys = [v.co.y for v in o.data.vertices if v.co.z < 0.004]
    ctx.col(root, (w - 0.004, max(ys) - min(ys), 0.0012), (0, (max(ys) + min(ys)) / 2, 0.0008))
    if top > 0.008:                                                            # the rolled up ends
        for e in (-1, 1):
            (y0, z0), (y1, z1) = [tuple(float(q) for q in f(np.array(s))) for s in (e * h * 0.32, e * h * 0.5)]
            if max(z0, z1) > 0.004: ctx.col(root, (w - 0.004, abs(y1 - y0) + 0.002, abs(z1 - z0) + 0.001), (0, (y0 + y1) / 2, (z0 + z1) / 2 + low + 0.0008))
    return prop(ctx, root, 0.0011 * h / 0.15, "paper", "receipt", behavior=PAPER, **reading(0.30, 58))
