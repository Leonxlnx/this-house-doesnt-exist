"""The striped cotton rug of the child's room (colours and stripes of kids/rug_kid), lying flat: no wrinkle, no curled corner. w x d, 7 mm, fixed."""
import os, sys
import numpy as np
import hl
if f"{hl.ROOT}/blender/assets/kids" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/kids")
from kid_common import K, sheet, loops, uv_get, join_at, noise
from rug_kid import BANDS
META = {"id": "u_rug_kid", "size": [2.0, 1.6, 0.008], "room": "f2_kid"}

def build(ctx, seed=0, w=2.0, d=1.6):
    root = ctx.root("u_rug_kid"); T = 0.007; f = d / sum(b for b, _ in BANDS); Y, row, y = [-d / 2], [], -d / 2
    for b, m in BANDS: y += b * f; Y.append(y); row.append(m)
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, 21), np.array(Y)); q = np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1); r = 0.0009 * np.maximum(0, noise(q, 2.2, 5 + seed)).reshape(x.shape); edge = 0.0016 * noise(q, 3.1, 9).reshape(x.shape); P = np.stack([x + edge * (np.abs(x) > w / 2 - 0.01), y, r + T], 2)
    o = sheet("rug", P, t=T, uv=np.stack([x, y], 2), angle=60, side=-1); o.data.materials.clear()
    for m in ("liv_rug_plain", "kid_rug_green", "kid_rug_orange"): o.data.materials.append(ctx.mat(m))
    lv, lf, lt, n = loops(o); v = np.bincount(lf, uv_get(o)[:, 1]) / lt; Ya = np.array(Y)
    for p, vm in zip(o.data.polygons, v): p.material_index = row[int(np.clip(np.searchsorted(Ya, vm) - 1, 0, len(row) - 1))]
    join_at([o], "rug_body", root); ctx.col(root, (w, d, T), (0, 0, T / 2 - 0.0008)); return root
