"""Stair runner: cream wool with an ink blue border, laid over the treads like a waterfall, held in every corner by a brass rod with turned ends. Follows the treads of blender/shell/stairs.py (28 mm nose, half round, 32 mm thick); it ends below the nose of the floor above.
Origin: foot of the first riser, middle of the runner, on the floor; it climbs towards +Y. Params: n = risers, run, rise, w = width, border. Nothing to bump into: 6.5 mm of wool lie on the steps the feet already know."""
import math
import numpy as np
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import np_mesh, join_at
META = {"id": "g_stair_runner", "size": [0.76, 2.4, 1.79], "room": "f1_foyer"}
NOSE, R, T = 0.028, 0.016, 0.0065

def _path(n, run, rise):
    """Outer face of the wool and the face that lies on the wood, both as (y, z), from the floor to below the last nose."""
    out, back = [], []
    for k in range(n):
        y, z, top = k * run, k * rise, (k + 1) * rise; a = (y - 0.0090, z + (T if k else 0.0004)); out.append(a); back.append((y - 0.0015, z + 0.0003))
        if k == n - 1:
            for u in (0.35, 0.9, 1.0): out.append((y - 0.0078, z + T + (rise - 0.0365 - T) * u)); back.append((y - 0.0008, out[-1][1]))
            break
        c = (y - NOSE + R, top - R); ang = [math.radians(q) for q in (192, 172, 150, 128, 108, 90)]; first = (c[0] + (R + T) * math.cos(ang[0]), c[1] + (R + T) * math.sin(ang[0])); m = (a[0] + (first[0] - a[0]) * 0.5 + 0.0030, a[1] + (first[1] - a[1]) * 0.45)          # hangs in a shallow curve from the nose into the corner
        out.append(m); back.append((m[0] + T * 0.98, m[1] + 0.0010))
        for q in ang: out.append((c[0] + (R + T) * math.cos(q), c[1] + (R + T) * math.sin(q))); back.append((c[0] + (R + 0.0002) * math.cos(q), c[1] + (R + 0.0002) * math.sin(q)))
        out.append((y + run * 0.55, top + T + 0.0004)); back.append((y + run * 0.55, top + 0.0002))
    return np.array(out), np.array(back)

def build(ctx, seed=0, n=10, run=0.26667, rise=0.178947, w=0.70, border=0.052):
    root = ctx.root("stair_runner"); O, B = _path(n, run, rise); way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(O, axis=0).T))]); hw = w / 2; P = []; N = len(O)
    def strip(name, xa, xb, A, C, mat, turned=False):
        V = [(xa, *p) for p in A] + [(xb, *p) for p in C]; F, UV = [], []
        for i in range(N - 1): f = [i, N + i, N + i + 1, i + 1]; F.append(f); UV += [((way[v % N], (V[v][0] if not turned else (0.0 if v < N else T))) if not turned else (way[v % N], 0.0 if v < N else T)) for v in f]
        P.append(np_mesh(name, np.array(V), F, [(b, a) for a, b in UV], mat, angle=70))
    cream, blue = ctx.mat("liv_wool_cream"), ctx.mat("bed_wool_navy"); r = 0.0022; I = O + (B - O) * 0.30
    strip("field", -hw + border, hw - border, O, O, cream); strip("border", -hw + r, -hw + border, O, O, blue); strip("border", hw - border, hw - r, O, O, blue)
    strip("lip", -hw, -hw + r, I, O, blue); strip("lip", hw - r, hw, O, I, blue); strip("edge", -hw, -hw, B, I, blue, True); strip("edge", hw, hw, I, B, blue, True)
    br = ctx.mat("liv_brass"); x = hw + 0.020
    for k in range(n):
        y, z = k * run - 0.0090 - 0.0066, k * rise + (T if k else 0.0006) + 0.0056; P.append(hl.cyl("rod", 0.0052, 2 * x, (-x, y, z), br, None, 0, 8, axis="x"))
        for s in (-1, 1):
            P.append(hl.lathe("finial", [(0.0052, 0), (0.0078, 0.0010), (0.0078, 0.0034), (0.0046, 0.0052), (0.0084, 0.0105), (0.0074, 0.0165), (0.0032, 0.0205), (0, 0.0212)], (s * x, y, z), br, None, 10, rot=(0, 0, 0 if s > 0 else 180), axis="x"))
            P.append(hl.box("eye", (0.0090, 0.0150, 0.0125), (s * (hw + 0.010), k * run - 0.0076, z), br, None, 0.0010, 1))          # the eye that holds the rod, screwed to the riser beside the wool
    join_at(P, "stair_runner", root); return root
