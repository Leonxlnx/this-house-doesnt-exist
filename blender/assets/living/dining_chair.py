"""Dining chair: turned oak legs, bent crest rail, seat woven from paper cord. 0.50 x 0.53 x 0.79 m, seat at 0.455. One prop (5.2 kg) with felt pads."""
import math
import numpy as np
import hl
from living_common import join_at, np_mesh, thin, turned, wood_sweep
import lean
META = {"id": "dining_chair", "size": [0.50, 0.53, 0.79], "room": "f1_dining"}
FW, BW, FY, BY, SZ = 0.222, 0.186, -0.215, 0.205, 0.452            # half width at the front and back legs, their y, top of the seat rails

def _seat(ctx):
    """Envelope weave: in every quadrant the cords run over their rail and meet the neighbours on the diagonal."""
    n = 28; r = 0.0135; V, UV, F = [], [], []; hx = lambda y: FW + (BW - FW) * (y - FY) / (BY - FY); s = [-1.0 + 2 * i / n for i in range(n + 1)]; cy, hy = (FY + BY) / 2, (BY - FY) / 2
    def point(u, v):
        y = cy + v * hy; x = u * hx(y); e = max(abs(u), abs(v)); d = min((1 - abs(u)) * hx(y), (1 - abs(v)) * hy); dip = -0.0095 * math.cos(u * 1.35) * math.cos(v * 1.35)
        x_ridge = 0.0016 * math.exp(-abs(abs(u) - abs(v)) * 14) * (1 - e)                       # the crossings along the diagonals stand up a little
        return (x, y, SZ + r * 0.96 + dip * min(1, d / 0.06) + x_ridge)
    for j in range(n + 1):
        for i in range(n + 1): V.append(point(s[i], s[j]))
    for j in range(n):
        for i in range(n):
            f = [j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i]; uc, vc = (s[i] + s[i + 1]) / 2, (s[j] + s[j + 1]) / 2; quads = [f]
            if abs(abs(uc) - abs(vc)) < 1e-6: quads = [[f[0], f[1], f[2]], [f[0], f[2], f[3]]] if uc * vc > 0 else [[f[0], f[1], f[3]], [f[1], f[2], f[3]]]
            for q in quads:
                F.append(q); a, b = np.mean([[s[k % (n + 1)], s[k // (n + 1)]] for k in q], axis=0); side = abs(a) > abs(b); UV += [((V[k][1], V[k][0]) if side else (V[k][0], V[k][1])) for k in q]
    parts = [np_mesh("seat_top", np.array(V), F, UV, ctx.mat("liv_cord_weave"), None)]
    # cord wrapped round the four rails, and the underside
    for a, b, nx, ny in (((-FW, FY), (FW, FY), 0, -1), ((BW, BY), (-BW, BY), 0, 1), ((FW, FY), (BW, BY), 1, 0), ((-BW, BY), (-FW, FY), -1, 0)):
        L = math.dist(a, b); m = 14; k = 9; V, F, UV = [], [], []; ox, oy = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        for i in range(m + 1):
            t = i / m; x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            for q in range(k + 1): th = math.pi / 2 - math.pi * q / k; V.append((x + ox * r * 1.02 * math.cos(th), y + oy * r * 1.02 * math.cos(th), SZ + r * 0.96 * math.sin(th)))
        for i in range(m):
            for q in range(k): f = [i * (k + 1) + q, i * (k + 1) + q + 1, (i + 1) * (k + 1) + q + 1, (i + 1) * (k + 1) + q]; F.append(f); UV += [(L * i / m, -q * r * math.pi / k), (L * i / m, -(q + 1) * r * math.pi / k), (L * (i + 1) / m, -(q + 1) * r * math.pi / k), (L * (i + 1) / m, -q * r * math.pi / k)]
        parts.append(np_mesh("wrap", np.array(V), F, UV, ctx.mat("liv_cord_weave"), None))
    low = [(-FW, FY), (FW, FY), (BW, BY), (-BW, BY)]; parts.append(np_mesh("seat_low", np.array([(x, y, SZ - r * 0.96) for x, y in low]), [[3, 2, 1, 0]], [(x, y) for x, y in low[::-1]], ctx.mat("liv_cord_weave"), None))
    return parts

@lean.tight(0.0004, 0.3)
def build(ctx, seed=0):
    root = ctx.root("dining_chair"); oak = ctx.mat("liv_oak"); P = _seat(ctx); rnd = hl.stable("chair", seed) * 0.01
    for i, s in enumerate((-1, 1)):
        P.append(turned("front_leg", 0, [(0.002, 0.0105), (0.12, 0.0132), (0.30, 0.0162), (0.470, 0.0168)], oak, None, (s * (FW + 0.004), FY - 0.003, 0), 20, seed=seed + 3 + i, bev=0.0025))
        path = [(s * (BW + 0.010), BY + 0.052, 0.002), (s * (BW + 0.006), BY + 0.022, 0.16), (s * (BW + 0.003), BY + 0.004, 0.33), (s * (BW + 0.002), BY + 0.003, 0.455), (s * (BW + 0.004), BY + 0.026, 0.60), (s * (BW + 0.010), BY + 0.066, 0.745)]
        p = hl.catmull(path, 5); k = [0.70 + 0.32 * min(1, (q[2] / 0.44)) - 0.32 * max(0, (q[2] - 0.47) / 0.28) for q in p]
        o = hl.sweep("back_leg", p, hl.circle(0.0170, 20), mat=oak, scale=k, up=(1, 0, 0)); P.append(o)
        for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] + rnd + s, l.uv[1] + rnd * 0.7 + i)
        for z, r in ((0.205, 0.0092), (0.300, 0.0088)):                                      # side stretchers
            P.append(hl.tube("stretcher", [(s * (FW + 0.002), FY, z), (s * (FW + BW + 0.012) / 2, 0, z + 0.004), (s * (BW + 0.006), BY + 0.010, z + 0.008)], r, mat=oak, n=14, scale=[0.72, 1.12, 0.72]))
    for y, z, w in ((FY, 0.245, FW), (BY + 0.012, 0.262, BW)): P.append(hl.tube("stretcher", [(-w, y, z), (0, y, z), (w, y, z)], 0.0090, mat=oak, n=14, scale=[0.72, 1.12, 0.72]))
    # crest rail, bent and hollowed for the back
    y0, z0 = BY + 0.052, 0.722; n = 12; path = []
    for i in range(n + 1): u = -1 + 2 * i / n; path.append((u * (BW + 0.050), y0 + 0.040 * (1 - u * u) - 0.010, z0 + 0.010 * (1 - u * u)))
    c = wood_sweep("crest", path, 0.019, 0.098, oak, None, 0.0085, up=(0, 0.17, 0.985), seed=seed + 31, steps=2, segs=4)
    for v in c.data.vertices: u = min(1, abs(v.co.x) / (BW + 0.050)); k = 1 - 0.40 * u ** 4; v.co.z = z0 + (v.co.z - z0) * k
    hl.smooth(c); P.append(c)
    P += [hl.cyl("pad", 0.0095, 0.002, p, ctx.mat("liv_felt"), None, 0.0004, 14) for p in ((-FW - 0.004, FY - 0.003, 0), (FW + 0.004, FY - 0.003, 0), (-BW - 0.010, BY + 0.052, 0), (BW + 0.010, BY + 0.052, 0))]
    join_at(P, "chair_body", root)
    ctx.hs(root, {"prop": True, "mass": 5.2, "mat": "wood", "collider": "compound", "name": "chair"}); ctx.fx("seat", {"seat": True, "eye": 0.76, "name": "chair"}, (0, -0.02, SZ + 0.008), root)
    ctx.col(root, (0.42, 0.44, 0.030), (0, -0.005, SZ + 0.0005)); ctx.col(root, (0.44, 0.045, 0.098), (0, BY + 0.066, z0 + 0.005), (-9, 0, 0))
    for s in (-1, 1): ctx.col(root, (0.026, 0.026, SZ), (s * (FW + 0.004), FY - 0.003, SZ / 2)); ctx.col(root, (0.026, 0.030, SZ), (s * (BW + 0.007), BY + 0.027, SZ / 2), (6, 0, 0)); ctx.col(root, (0.026, 0.028, 0.25), (s * (BW + 0.006), BY + 0.033, 0.585), (-12, 0, 0))
    return thin(root, 0.6)
