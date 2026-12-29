"""Magazines. n = 0 Porchlight (houses), 1 Field & Row (garden), 2 Long Way (travel), 3 Supper (food). state = closed (read, corners curl up), open (at a double page), rolled. flat=True: closed, pressed by what lies on it or fresh from the mail, corners up to 1.5 mm: for piles."""
import math, random
import numpy as np
import hl
from desk_common import bend, dogear, join, limp, move, noise2, prop, rest, slab, reading
META = {"id": "magazine", "size": [0.216, 0.276, 0.006], "room": "f1_living"}
W, H = 0.216, 0.276

def build(ctx, seed=0, n=0, state="closed", flat=False):
    n %= 4; root = ctx.root("magazine"); r = random.Random(seed * 3 + n); under = limp(seed + n, 0.0004, 8); T = [0.0052, 0.0044, 0.0060, 0.0048][n]; cover = f"mag_{n}"
    if state == "open":
        parts = []; lean = r.uniform(0.35, 0.65)
        for s, page in ((-1, "mag_left"), (1, "mag_right")):
            t0 = T * (lean if s < 0 else 1 - lean) + 0.0006; swell = 0.013 + 0.005 * r.random()
            def th(x, y, s=s, t0=t0, swell=swell):                              # pages rise out of the spine and fall to the outer edge
                d = np.clip((x * s + W / 2) / W, 0, 1); return t0 * np.clip(d * 26, 0.15, 1) + swell * np.clip(d * 11, 0, 1) ** 0.6 * np.exp(-d * 3.9) + 0.0010 * d ** 4 * (1 + noise2(x, y, 9, seed + s)) + under(x, y) * 0.5
            o = slab(ctx, "half", W - 0.003, H, page, "mag_back" if s < 0 else cover, "pages", th=th, nx=16, ny=8, lines=True, fn=lambda x, y, s=s: (x + 0.0012 * np.sin(y * 9) * (x * s > 0.09), y, 0 * x)); move(o, (s * (W - 0.003) / 2 + s * 0.0003, 0, 0)); parts.append(o)
        if r.random() < 0.6:                                                    # one page does not lie down
            up = r.uniform(24, 40); f = bend([(-W / 2 + 0.006, up, 0.010)], lambda q: -3.4 + 0 * q, W + 0.02, anchor=-W / 2)
            def page(x, y): X, Z = f(x); return X + W / 2 + 0.001, y, Z + 0.006 + 0.0006 * noise2(x, y, 7, 3)
            parts.append(slab(ctx, "page", W - 0.006, H - 0.001, "mag_left", "mag_right", "paper", t=0.00015, fn=page, nx=14, ny=3))
        o = rest(join(parts, "magazine")); o.parent = root; ctx.col(root, (W * 2 - 0.02, H - 0.01, T * 0.6 + 0.003), (0, 0, (T * 0.6 + 0.003) / 2)); return prop(ctx, root, 0.24, "paper", "magazine", behavior="use_target", **reading(0.46, 58))
    if state == "rolled":
        R0 = 0.024; th0 = T; f = bend((), lambda s: 1 / (R0 + 0.010 * (s / W + 0.5)), W + 0.02, anchor=0)
        def fn(x, y): X, Z = f(x); return X, y + 0.004 * (x / W) * np.sin(y * 3 + 1), Z
        o = slab(ctx, "magazine", W, H, "mag_back", cover, "pages", t=th0 * 0.8, fn=fn, nx=40, ny=2, lines=True, angle=50); c = np.array([v.co[:] for v in o.data.vertices]); mid = (c.max(0) + c.min(0)) / 2; move(o, (-mid[0], 0, 0)); move(o, (0, 0, 0), (0, 0, 90)); rest(o); o.parent = root; c = np.array([v.co[:] for v in o.data.vertices]); ex = c.max(0) - c.min(0); rr = max(ex[1], ex[2]) / 2
        q = hl.cyl("col_roll", rr, H - 0.01, (0, 0, ex[2] / 2), None, root, 0, 14, axis="x", origin="center"); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True; return prop(ctx, root, 0.24, "paper", "magazine", rolls=True)
    kf = 0.12 if flat else 1.0; ear = [(W / 2, -H / 2, r.uniform(0.05, 0.11), r.uniform(0.003, 0.012) * kf), (W / 2, H / 2, r.uniform(0.03, 0.07), r.uniform(0.001, 0.006) * kf)]
    lo = slab(ctx, "body", W - 0.001, H - 0.001, "mag_right", "mag_back", "pages", th=lambda x, y: T * (0.62 + 0.36 * np.clip((x / W + 0.5) * 18, 0, 1)) + under(x, y) * 0.4, nx=8, ny=6, lines=True)
    def fn(x, y):                                                              # the cover has a life of its own
        z = T * (0.62 + 0.36 * np.clip((x / W + 0.5) * 18, 0, 1)) + 0.0003 + under(x, y) * 0.4 + 0.0022 * kf * np.clip(x / W + 0.5, 0, 1) ** 3
        for cx, cy, s, l in ear: z = dogear(x, y, z, cx, cy, s, l)
        return x, y, z
    up = slab(ctx, "cover", W, H, cover, "paper_big", "paper", t=0.00020, fn=fn, nx=18, ny=20); spine = slab(ctx, "spine", 0.0014, H, cover, cover, cover, t=T * 0.64, fn=lambda x, y: (x - W / 2 + 0.0004, y, 0 * x), nx=1, ny=4, crop=(0.0, 0.3, 0.02, 0.6)); o = rest(join([lo, up, spine], "magazine")); o.parent = root; ctx.col(root, (W, H, T), (0, 0, T / 2)); return prop(ctx, root, 0.24, "paper", "magazine", behavior="use_target", **reading(0.40))
