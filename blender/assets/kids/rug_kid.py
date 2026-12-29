"""Flat-woven cotton rug of the kid's room, w x d, 7 mm: stripes of unequal width in green, orange and plain, one long wrinkle where the feet push it, corner (0..3 anticlockwise from -x -y) curls up. Lies on the floor, fixed."""
from kid_common import *
META = {"id": "rug_kid", "size": [2.0, 1.6, 0.03], "room": "f2_kid"}
BANDS = [(0.105, 1), (0.200, 0), (0.045, 2), (0.030, 0), (0.045, 2), (0.275, 0), (0.150, 1), (0.030, 0), (0.060, 2), (0.220, 0), (0.090, 1), (0.045, 0), (0.030, 2), (0.170, 0), (0.105, 1)]          # depth of every stripe, material: 0 plain, 1 green, 2 orange; sum 1.6

def build(ctx, seed=0, w=2.0, d=1.6, corner=1):
    k = K(ctx, seed); root = ctx.root("rug_kid"); T = 0.007; f = d / sum(b for b, _ in BANDS); Y, row, y = [-d / 2], [], -d / 2
    for b, m in BANDS:
        n = max(1, round(b * f / 0.055)); Y += [y + b * f * (i + 1) / n for i in range(n)]; row += [m] * n; y += b * f
    X = np.linspace(-w / 2, w / 2, 41); x, y = np.meshgrid(X, np.array(Y)); q = np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1); r = 0.0012 * np.maximum(0, noise(q, 2.2, 5 + seed)).reshape(x.shape); c = -0.30 + 0.10 * np.sin(y * 2.6 + 0.6) + 0.12 * y; r += 0.0160 * np.exp(-((x - c) / 0.030) ** 2) * np.clip((0.55 - np.abs(y + 0.25)) / 0.25, 0, 1)
    sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[corner % 4]; e = np.hypot(np.maximum(0, x * sx - (w / 2 - 0.26)), 0) + np.maximum(0, y * sy - (d / 2 - 0.26)); e = np.clip((e - 0.24) / 0.28, 0, 1); r += 0.046 * e ** 1.7; edge = 0.0035 * noise(q, 3.1, 9).reshape(x.shape); P = np.stack([x + edge * (np.abs(x) > w / 2 - 0.01) - sx * 0.022 * e ** 2, y - sy * 0.022 * e ** 2, r + T], 2)
    o = sheet("rug", P, t=T, uv=np.stack([x, y], 2), angle=60, side=-1); mats = ["liv_rug_plain", "kid_rug_green", "kid_rug_orange"]; o.data.materials.clear()
    for m in mats: o.data.materials.append(ctx.mat(m))
    lv, lf, lt, n = loops(o); v = np.bincount(lf, uv_get(o)[:, 1]) / lt; Ya = np.array(Y)
    for f_, vm in zip(o.data.polygons, v): f_.material_index = row[int(np.clip(np.searchsorted(Ya, vm) - 1, 0, len(row) - 1))]
    join_at([o], "rug_body", root); ctx.col(root, (w, d, T), (0, 0, T / 2 - 0.0008)); return root
