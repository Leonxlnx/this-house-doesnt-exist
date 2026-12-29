"""Sponge, cloths and scrubbing brush. kind: sponge (n 0 yellow with green scouring side, 1 blue; worn 0..1), microfibre (colour blue / yellow / grey, pose: folded, dropped, edge = hangs over an edge:
origin ON the edge, the cloth falls down on the -Y side by `drop` metres), scrub_brush."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise, np_mesh
META = {"id": "cloths", "size": [0.11, 0.07, 0.03], "room": "f1_kitchen"}

def sponge(k, n=0, worn=0.6, **_):
    L, W, H = 0.108, 0.068, 0.021; s = k.seed
    def bent(P):
        u, v = P[:, 0] / (L / 2), P[:, 1] / (W / 2); q = P.copy(); f = 1 - 0.07 * worn * (np.abs(u) ** 6 * np.abs(v) ** 6 > 0.1); q[:, 0] *= f * (1 - 0.03 * worn * v ** 2); q[:, 1] *= f * (1 - 0.06 * worn * (1 - u ** 2)); q[:, 2] += worn * (0.0030 * u ** 2 + 0.0016 * u * v) + worn * 0.0014 * noise(P, 38, s) + 0.0005 * noise(P, 160, s + 1); return q
    base = "sponge_yellow" if n == 0 else "sponge_blue"; k.soft(base, (L, W, H), r=0.0042, step=0.0085, segs=2, deform=bent)
    if n == 0: k.keep(_pad(L, W, H, bent), "scour")
    if k.seed % 3 == 2: k.turn(Matrix.Rotation(math.pi, 4, "X"))
    k.done(0.018, "foam", "sponge", collider="box")

def _pad(L, W, H, bent):
    from st_common import softbox
    o = softbox("p", (L * 0.997, W * 0.994, 0.0068), 0.0020, 0.0085, 1, lambda P: bent(P) + np.stack([0.0007 * noise(P, 210, 3), 0.0007 * noise(P, 210, 4), 0.0004 * noise(P, 240, 5)], 1)); o.location = (0, 0, H / 2 + 0.0031); return o

def _dropped(seed, size, res=32):
    """A cloth that was let go: a handful of folds in all directions, each swallows some of its width. Every point keeps roughly its distance to its neighbours."""
    import random; r = random.Random(seed * 13 + 5); o = hl.grid("cloth", size[0], size[1], res, int(res * size[1] / size[0])); P = np.array([v.co[:] for v in o.data.vertices]); q = P.copy(); z = np.zeros(len(P)); Q = q[:, :2]
    a0 = r.uniform(0, math.pi)
    for i in range(9):
        a = a0 + (r.gauss(0, 0.55) if i < 6 else r.uniform(0, math.pi)); n = np.array([math.cos(a), math.sin(a)]); t = np.array([-n[1], n[0]]); off = ((i % 6) / 5 - 0.5) * size[0] * 0.78 + r.uniform(-0.012, 0.012); w = r.uniform(0.010, 0.019); bow = r.uniform(-1.4, 1.4); s = Q @ t; d = Q @ n - off - bow * s * s - 0.010 * np.sin(s * r.uniform(14, 28) + i); mid = r.uniform(-0.05, 0.05); amp = np.exp(-(np.abs(s - mid) / r.uniform(0.09, 0.19)) ** 3) if i >= 3 else 0.55 + 0.45 * np.exp(-((s - mid) / 0.12) ** 2)
        eat = w * r.uniform(1.0, 1.5) * amp; Q = Q - n[None] * (eat * np.tanh(d / w))[:, None]; lean = r.uniform(-0.7, 0.7); h = eat * 0.95 / np.cosh(d / w) ** 2; Q = Q + n[None] * (lean * h)[:, None]; z = np.maximum(z, 0.72 * z + h)
    q[:, :2] = Q; e = np.maximum(np.abs(P[:, 0]) / size[0], np.abs(P[:, 1]) / size[1]) * 2; q[:, 2] = z * (1 - 0.35 * np.clip((e - 0.75) / 0.25, 0, 1)) + 0.0016 * (1 + noise(P, 26, seed)) + 0.0010 * noise(P, 70, seed + 1); o.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); o.data.update(); return o

def microfibre(k, colour="blue", pose="folded", size=(0.32, 0.30), drop=0.13, **_):
    cell = {"blue": "terry_blue", "yellow": "terry_yellow", "grey": "terry_grey"}[colour]; s = k.seed
    if pose == "folded":
        W, D, n = size[0] / 2, size[1] / 2, 4; t = 0.0036
        for i in range(n):
            f = lambda P, i=i: P + np.stack([0.0045 * noise(P * [0, 1, 0], 11, s + i) + 0.0026 * i * (P[:, 0] > 0), 0.0045 * noise(P * [1, 0, 0], 11, s + i + 9) - 0.0022 * i * (P[:, 1] < 0), 0.0009 * noise(P * [1, 1, 0], 17, s) * (1 + i) + 0.0007 * noise(P * [1, 1, 0], 60, s + i) - 0.0034 * (np.abs(P[:, 0] / W * 2) ** 8 + np.abs(P[:, 1] / D * 2) ** 8) * i / n], 1)
            k.soft(cell, (W - 0.0015 * (i % 2), D - 0.0025 * (i // 2), t), (0.0012 * (i % 2), 0.0015 * (i // 2), t * 0.92 * (i + 0.5)), r=0.0017, step=0.019, segs=1, deform=f)
        k.done(0.045, "fabric", "microfibre cloth", collider="box")
    elif pose == "edge":
        w, up = size[0] * 0.62, size[1] - drop; nx, ny = 18, 26; R = 0.004; V, F, UV = [], [], []
        for j in range(ny + 1):
            l = up - (up + drop) * j / ny          # length measured from the edge, negative = hanging
            for i in range(nx + 1):
                u = (i / nx - 0.5); h = max(0.0, -l); wv = 0.006 * math.sin(u * 17 + s) * min(1, h / 0.05) + 0.0045 * math.sin(u * 31 + 1.7 * s) * min(1, h / 0.03); x = u * w * (1 - 0.10 * min(1, h / 0.12)) + 0.003 * math.sin(j * 0.5 + s)
                if l > 0: y, z = l, 0.0022 + 0.0038 * max(0, math.sin(u * 11 + j * 0.45 + s)) ** 2 * min(1, l / 0.03)
                else: a = min(h / R, math.pi / 2); y = -R * math.sin(a) - 0.0012 + (wv if h > R * 1.6 else 0) * -1 - 0.006 * min(1, h / 0.05); z = 0.0022 - R * (1 - math.cos(a)) - max(0, h - R * 1.57) + 0.004 * u * (h / 0.1)
                V.append((x, y, z)); UV.append((u * size[0], l))
        for j in range(ny):
            for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + nx + 1, a + nx + 2, a + 1))
        o = np_mesh("p", V, F, [UV[i] for f in F for i in f], None); k.sheet(o, cell, 0.0018); k.col((w, up * 0.96, 0.006), (0, up / 2, 0.0036)); k.col((w * 0.92, 0.010, drop), (0, -0.0100, -drop / 2)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.045, "mat": "fabric", "collider": "compound", "name": "microfibre cloth", "friction": 1.1})
    else:
        o = _dropped(s % 4, size); P = np.array([v.co[:] for v in o.data.vertices]); c = (P.min(0) + P.max(0)) / 2; k.sheet(o, cell, 0.0016); k.turn(Matrix.Translation((-c[0], -c[1], 0))); P = np.array([v.co[:] for v in k.parts[0].data.vertices]); w = np.ptp(P, axis=0); k.col((w[0] * 0.62, w[1] * 0.62, max(0.008, w[2] * 0.42)), (0, 0, max(0.004, w[2] * 0.21) + 0.0005)); k.done(0.045, "fabric", "microfibre cloth", friction=0.9)

def scrub_brush(k, colour="sky", **_):
    from brooms import _bristles
    _bristles(k, "bristle_tan", (0, 0, 0.024), 0.128, 0.048, 0.024, 230, 0.07, 0, 0.0008); S = []
    for t, z, w, d in ((0, 0.023, 0.142, 0.058), (0.2, 0.027, 0.146, 0.062), (0.6, 0.037, 0.140, 0.056), (1, 0.041, 0.120, 0.040)): S.append([(x, y, z) for x, y in hl.rounded_rect(w, d, d * 0.42, 5)])
    k.loft(colour, S, angle=50); k.sweep(colour, [(-0.052, 0, 0.036), (-0.040, 0, 0.066), (0.0, 0, 0.078), (0.040, 0, 0.066), (0.052, 0, 0.036)], hl.rounded_rect(0.024, 0.0100, 0.0042, 3), up=(0, 0, 1), smooth=4); k.col((0.142, 0.058, 0.040), (0, 0, 0.021)); k.col((0.090, 0.024, 0.040), (0, 0, 0.060)); k.done(0.13, "plastic", "scrubbing brush", friction=0.6)

build = assembler({"sponge": sponge, "microfibre": microfibre, "scrub_brush": scrub_brush})
