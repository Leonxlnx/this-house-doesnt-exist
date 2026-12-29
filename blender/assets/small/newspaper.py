"""The Ashby Falls Courier of today. state = fold (front half up, 305 x 280), quarter (folded again, crossword up), rolled (with a rubber band, as it is thrown on the porch)."""
import math, random
import numpy as np
import hl
from desk_common import bend, join, limp, move, noise2, paint, prop, rest, slab, reading
META = {"id": "newspaper", "size": [0.305, 0.28, 0.009], "room": "f1_kitchen"}

def around(Q, y, n=36, gap=0.0004):
    """A tight band: the convex outline of the points Q (x, z), as path points at height y."""
    Q = sorted(set((round(float(a), 5), round(float(b), 5)) for a, b in Q)); hull = []
    for seq in (Q, Q[::-1]):
        part = []
        for p in seq:
            while len(part) > 1 and (part[-1][0] - part[-2][0]) * (p[1] - part[-2][1]) - (part[-1][1] - part[-2][1]) * (p[0] - part[-2][0]) <= 0: part.pop()
            part.append(p)
        hull += part[:-1]
    h = np.array(hull + hull[:1]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(h, axis=0).T))]); t = np.linspace(0, s[-1], n, endpoint=False); x, z = np.interp(t, s, h[:, 0]), np.interp(t, s, h[:, 1]); m = h[:-1].mean(0); k = 1 + gap / np.hypot(x - m[0], z - m[1])
    return [(m[0] + (a - m[0]) * q, y + 0.002 * math.sin(i * 0.17), m[1] + (b - m[1]) * q) for i, (a, b, q) in enumerate(zip(x, z, k))]

def leaf(ctx, w, h, top, bottom, z, t, seed, spring, crop=(0, 0, 1, 1), shift=(0, 0)):
    """One folded section: the fold is at +y, the open side at -y springs up a little."""
    u = limp(seed, 0.0006, 9); return slab(ctx, "section", w, h, top, bottom, "pages", t=t, fn=lambda x, y: (x + shift[0] + 0.0012 * np.sin(y * 17 + seed), y + shift[1], z + u(x, y) + spring * np.clip(0.5 - y / h, 0, 1) ** 2 * (1 + 0.35 * noise2(x, y, 6, seed))), th=lambda x, y: t * (1 + 0.25 * np.clip(0.5 - y / h, 0, 1)), nx=16, ny=14, crop=crop, lines=True, angle=45)

def build(ctx, seed=0, state="fold"):
    root = ctx.root("newspaper"); r = random.Random(seed)
    if state == "rolled":
        W, H = 0.280, 0.305; f = bend((), lambda s: 1 / (0.0185 + 0.030 * (s / W + 0.5)), W + 0.02)
        def fn(x, y): X, Z = f(x); return X, y + 0.006 * (x / W) * (1 + 0.3 * np.sin(y * 21)), Z + 0.0008 * noise2(x, y, 26, seed)
        o = slab(ctx, "roll", W, H, "news", "news_front", "pages", t=0.0052, fn=fn, nx=46, ny=6, lines=True, angle=50); c = np.array([v.co[:] for v in o.data.vertices]); m = (c.max(0) + c.min(0)) / 2; move(o, (-m[0], 0, -m[2])); c = np.array([v.co[:] for v in o.data.vertices]); mid = np.abs(c[:, 1]) < 0.05; rx, rz = np.abs(c[mid, 0]).max(), np.abs(c[mid, 2]).max()
        for v in o.data.vertices: k = 1 - 0.10 * np.exp(-((v.co.y - 0.02) / 0.022) ** 2); v.co.x *= k; v.co.z *= k          # the band pulls it in
        band = hl.sweep("band", around(np.array([(v.co.x, v.co.z) for v in o.data.vertices if abs(v.co.y - 0.02) < 0.032]), 0.02), hl.rounded_rect(0.0012, 0.0055, 0.0004, 1), closed=True, up=(0, 1, 0)); paint(ctx, band, "rubber_tan"); o = join([o, band], "newspaper"); move(o, (0, 0, 0), (0, 0, 90)); rest(o); o.parent = root; c = hl.cyl("col_roll", (rx + rz) * 0.46, H - 0.01, (0, 0, (rx + rz) * 0.46), None, root, 0, 14, axis="x", origin="center"); ctx.hs(c, {"collider": "cylinder"}); c.hide_render = True; return prop(ctx, root, 0.19, "paper", "newspaper", rolls=True)
    if state == "quarter": w, h, T, top, bot, crop = 0.155, 0.280, 0.0135, "news_back", "news_front", (0, 0, 0.51, 1)
    else: w, h, T, top, bot, crop = 0.305, 0.280, 0.0072, "news_front", "news_back", (0, 0, 1, 1)
    parts = [leaf(ctx, w, h, "news_back", bot, 0, T * 0.45, seed + 1, 0.0010), leaf(ctx, w - 0.004, h - 0.003, "news_back", "news_back", T * 0.45, T * 0.30, seed + 2, 0.0035, shift=(0.003, -0.004 + r.uniform(-0.002, 0.002))), leaf(ctx, w, h, top, "news_back", T * 0.76, T * 0.20, seed + 3, 0.0070, crop, shift=(r.uniform(-0.002, 0.002), 0.001))]
    o = rest(join(parts, "newspaper")); o.parent = root; ctx.col(root, (w - 0.006, h - 0.006, T), (0, 0, T / 2)); return prop(ctx, root, 0.19, "paper", "newspaper", behavior="use_target", **reading(0.44))
