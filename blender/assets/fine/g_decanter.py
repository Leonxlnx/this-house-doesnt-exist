"""Things of the drinks tray on the sideboard. kind: tray (round brass gallery tray, 34 cm), decanter (heavy clear glass, square shoulders, ground stopper, a third full), stopper lies in its neck as a prop of its own (kind stopper)."""
import math
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_decanter", "size": [0.10, 0.10, 0.24], "room": "f1_dining"}
TRAY = 0.0052; NECK = 0.2030                                           # inner floor of the tray; where the stopper sits (origin of the stopper), above the foot of the decanter

@lean.on
def build(ctx, seed=0, kind="decanter"):
    root = ctx.root("drinks_" + kind); m = ctx.mat
    if kind == "tray":
        r = 0.170; P = [hl.lathe("tray", [(0, 0.0022), (r - 0.012, 0.0022), (r - 0.004, 0.0034), (r, 0.0080), (r, 0.0270), (r + 0.0012, 0.0286), (r, 0.0300), (r - 0.0022, 0.0290), (r - 0.0026, 0.0270), (r - 0.0026, 0.0092), (r - 0.0060, 0.0060), (r - 0.013, 0.0050), (0, 0.0050)], mat=m("liv_brass"), n=72)]
        P += [hl.tube("handle", hl.catmull([(s * (r - 0.001), -0.038, 0.022), (s * (r + 0.006), -0.036, 0.034), (s * (r + 0.009), 0, 0.041), (s * (r + 0.006), 0.036, 0.034), (s * (r - 0.001), 0.038, 0.022)], 4), 0.0032, mat=m("liv_brass"), n=10) for s in (-1, 1)]; P += [hl.cyl("pad", 0.007, 0.0024, (0.13 * math.cos(q), 0.13 * math.sin(q), 0), m("liv_felt"), None, 0.0003, 10) for q in (0.5, 2.07, 3.64, 5.21)]
        join_at(P, "tray", root); ctx.col(root, (0.24, 0.24, 0.0050), (0, 0, 0.0026)); ctx.col(root, (0.330, 0.120, 0.0050), (0, 0, 0.0026)); ctx.col(root, (0.120, 0.330, 0.0050), (0, 0, 0.0026))
        for i in range(8): a = i * 45; q = math.radians(a); ctx.col(root, (0.006, 0.138, 0.026), ((r - 0.002) * math.cos(q), (r - 0.002) * math.sin(q), 0.0165), (0, 0, a))
        ctx.hs(root, {"prop": True, "mass": 0.85, "mat": "metal", "collider": "compound", "name": "brass tray"}); return root
    g = m("liv_glass")
    if kind == "stopper":
        P = [hl.lathe("plug", [(0, -0.0280), (0.0088, -0.0280), (0.0096, -0.0265), (0.0112, -0.0010), (0.0125, 0.0010), (0.0130, 0.0040), (0.0090, 0.0065)], mat=g, n=20)]
        b = hl.lathe("ball", [(0.0090, 0.0065), (0.0120, 0.0090), (0.0205, 0.0170), (0.0230, 0.0260), (0.0205, 0.0350), (0.0120, 0.0425), (0, 0.0440)], mat=g, n=10); b.data.shade_flat(); P.append(b); o = join_at(P, "stopper", root); o.visible_shadow = False
        ctx.col(root, (0.036, 0.036, 0.036), (0, 0, 0.026)); ctx.col(root, (0.017, 0.017, 0.026), (0, 0, -0.0125)); ctx.hs(root, {"prop": True, "mass": 0.13, "mat": "glass", "collider": "compound", "name": "stopper", "breakable": True}); return root
    # outer and inner skin in one closed form: a square body with softly rounded edges and a round neck
    def ring(h, x, z, n=40):                                           # h: half width of the square, x: share of the square (0 = circle)
        out = []
        for i in range(n): a = 2 * math.pi * (i + 0.5) / n; c, s = math.cos(a), math.sin(a); k = (abs(c) ** 7 + abs(s) ** 7) ** (-1 / 7); r = h * (1 + (k - 1) * x); out.append((r * c, r * s, z))
        return out
    prof = [(0.036, 1, 0.0006), (0.0390, 1, 0.0020), (0.0410, 1, 0.0050), (0.0410, 1, 0.1200), (0.0395, 0.9, 0.1330), (0.0330, 0.6, 0.1470), (0.0210, 0.1, 0.1580), (0.0165, 0, 0.1690), (0.0155, 0, 0.1850), (0.0170, 0, 0.1960), (0.0215, 0, 0.2010), (0.0215, 0, 0.2035), (0.0190, 0, 0.2045), (0.0128, 0, 0.2030), (0.0112, 0, 0.1980), (0.0110, 0, 0.1750), (0.0125, 0, 0.1640), (0.0180, 0.1, 0.1530), (0.0290, 0.6, 0.1420), (0.0350, 0.9, 0.1300), (0.0365, 1, 0.1200), (0.0365, 1, 0.0200), (0.0330, 1, 0.0150)]
    from living_common import np_mesh
    import numpy as np
    V = [p for q in prof for p in ring(*q)]; n = 40; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(prof) - 1) * n + i for i in range(n))]
    o = np_mesh("decanter", np.array(V), F, None, g, root, angle=40); o.visible_shadow = False
    L = [(0.0330, 1, 0.0153), (0.0361, 1, 0.0203), (0.0361, 1, 0.0640), (0.0361, 1, 0.0641)]; V = [p for q in L for p in ring(*q)]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)] + [tuple(range(n))[::-1], tuple(2 * n + i for i in range(n))]
    w = np_mesh("whisky", np.array(V[: 3 * n]), F, None, m("glass_amber"), root, angle=40); hl.uv_box(w); hl.uv_box(o); w.visible_shadow = False
    ctx.col(root, (0.080, 0.080, 0.016), (0, 0, 0.0086)); ctx.col(root, (0.030, 0.030, 0.030), (0, 0, 0.170))
    for i in range(4): a = i * 90; q = math.radians(a); ctx.col(root, (0.0045, 0.080, 0.125), (0.0388 * math.cos(q), 0.0388 * math.sin(q), 0.078), (0, 0, a)); ctx.col(root, (0.006, 0.030, 0.018), (0.0165 * math.cos(q), 0.0165 * math.sin(q), 0.1945), (0, 0, a))
    ctx.hs(root, {"prop": True, "mass": 0.95, "mat": "glass", "collider": "compound", "name": "decanter", "breakable": True}); return root
