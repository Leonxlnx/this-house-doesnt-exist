"""Post top street lamp, 4.2 m: cast base with a hand hole, fluted aluminium shaft, four-sided lantern with clear panes, LED plate under the roof, photocell. Origin: ground, centre of the post. build(ctx, light=True, seed)."""
import math
import numpy as np
import site_common as S
META = {"id": "street_lamp", "size": [0.42, 0.42, 4.2], "room": "ext_street"}

def build(ctx, light=True, seed=0, lod=0, watts=34):
    root = ctx.root("street_lamp"); M = S.Mesh(); B = "site_lamp"; n = 48 if not lod else 16; fl = lambda t: 1 - 0.035 * np.clip(np.cos(t * 12) * 1.6, 0, 1) if not lod else 1 + 0 * t
    M.lathe([(0.205, -0.05), (0.205, 0.035), (0.195, 0.050), (0.180, 0.055)], "site_conc_curb", n, sharp=40)                       # foundation collar
    M.lathe([(0.168, 0.054), (0.168, 0.072), (0.160, 0.084), (0.148, 0.088), (0.146, 0.11), (0.138, 0.17), (0.129, 0.38), (0.124, 0.56), (0.122, 0.60), (0.130, 0.612), (0.134, 0.628), (0.130, 0.644), (0.112, 0.656), (0.092, 0.69), (0.078, 0.74), (0.071, 0.80)], B, n, sharp=38, wobble=lambda t: 1 + 0.018 * np.cos(t * 8) * (n > 16))
    M.lathe([(0.0655, 0.79), (0.0655, 0.80), (0.0600, 2.0), (0.0520, 3.42)], B, n * 2 if not lod else n, wobble=fl, sharp=70)
    for z, r in ((0.80, 0.074), (3.42, 0.060)): M.lathe([(r - 0.012, z - 0.022), (r, z - 0.012), (r + 0.003, z), (r, z + 0.012), (r - 0.012, z + 0.022)], B, n, sharp=60)
    M.lathe([(0.050, 3.42), (0.052, 3.46), (0.040, 3.50), (0.036, 3.545), (0.056, 3.575), (0.095, 3.592), (0.104, 3.600), (0.104, 3.612), (0.0, 3.612)], B, n, sharp=40)
    M.box((0.066, 0.012, 0.13), (0, -0.1345, 0.27), B, 0.004, M=S.move(rx=-2.0), seed=1)
    for z in (0.222, 0.318): M.nut((0, -0.143, z), 0.005, 0.004, "site_steel", 6, axis=(90, 0, 0))
    a0, a1, z0, z1 = 0.098, 0.152, 3.612, 3.930; c = lambda a, z: np.array([(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)]); lo, hi = c(a0, z0), c(a1, z1)
    dust = []
    for i in range(4):
        j = (i + 1) % 4; M.tube([lo[i], hi[i]], 0.0095, B, 4, caps=False)
        for P, r in ((lo, 0.0095), (hi, 0.012)): M.tube([P[i], P[j]], r, B, 4, caps=True)
        u, v = lo[j] - lo[i], hi[i] - lo[i]; nr = S.unit(np.cross(u, v)); k = 0.05; q = np.array([lo[i] + u * k, lo[j] - u * k, hi[j] - (hi[j] - hi[i]) * k, hi[i] + (hi[j] - hi[i]) * k]); M.tube([(lo[i] + hi[i]) / 2, (lo[j] + hi[j]) / 2], 0.0055, B, 4, caps=False)
        if not lod: M.hexa(q - nr * 0.0045, q - nr * 0.0015, "site_lamp_glass")
        if not lod: dust.append(np.array([[q[0] + (q[3] - q[0]) * t, q[1] + (q[2] - q[1]) * t] for t in (0.0, 0.25, 0.52)]).transpose(1, 0, 2) - nr * 0.0012)
    roof = [(0.166, 3.925), (0.176, 3.930), (0.178, 3.942), (0.160, 3.965), (0.118, 4.010), (0.082, 4.055), (0.060, 4.085), (0.058, 4.100), (0.0, 4.104)]; sq = lambda r, z: np.array([(*p, z) for p in S.rounded(2 * r, 2 * r, r * 0.16, 3)])
    R = np.array([sq(r if r else 1e-4, z) for r, z in roof]); M.loft(R, B, closed=True, sharp=42); M.loft(np.array([sq(0.166, 3.925), sq(0.02, 3.924)]), B, closed=True, flip=True)
    M.lathe([(0.030, 4.098), (0.034, 4.110), (0.026, 4.124), (0.014, 4.130), (0.010, 4.142), (0.017, 4.152), (0.020, 4.166), (0.015, 4.182), (0.004, 4.200), (0.0, 4.204)], B, 20 if not lod else 8, sharp=60)
    S.obj(ctx, M, "lamp", root)
    if not lod:                              # splashes, and the bright marks of the string trimmer above the collar
        W = S.Mesh(); [W.patch(p, 1, box=(0.24 * k + 0.02, 0.24 * k + 0.25, 0.10, 0.92)) for k, p in enumerate(dust)]          # rain leaves its dust low on the panes
        wb = lambda t: 1 + 0.018 * np.cos(t * 8)
        for k in (0, 1): W.wrap([(0.146, 0.110), (0.138, 0.170), (0.129, 0.380), (0.124, 0.560)], 1, (180 * k, 180 * k + 180), box=(0, 1, 0.04, 0.96), wobble=wb); W.wrap([(0.205, -0.004), (0.205, 0.034)], 1, (180 * k, 180 * k + 180), box=(0, 1, 0.0, 0.30)); W.wrap([(0.204, 0.0385), (0.195, 0.0502), (0.180, 0.0552)], 1, (180 * k + 90, 180 * k + 270), box=(0, 1, 0.02, 0.36))
        W.wrap([(0.146, 0.110), (0.138, 0.170), (0.1345, 0.250)], 2, (195, 345), n=21, lift=0.0009, box=(0.1, 0.9, 0.30, 0.62), wobble=wb); S.obj(ctx, W, "lamp_wear", root, shadow=False)
    E = S.Mesh(); E.prism(S.rounded(0.20, 0.20, 0.02, 3), 0.0, 0.010, "site_lamp", M=S.move((0, 0, 3.912)), bottom=True); E.prism(S.rounded(0.165, 0.165, 0.012, 3), -0.004, 0.0, "site_lamp_led", M=S.move((0, 0, 3.9119)), bottom=True); e = S.obj(ctx, E, "lamp_led", root)
    if e is not None: ctx.hs(e, {"group": "ext_street_lamps"})
    if light: ctx.fx("lamp_light", {"light": {"group": "ext_street_lamps", "type": "point", "watts": watts, "kelvin": 3000, "size": 0.10}}, (0, 0, 3.86), root)
    S.col(ctx, root, (0.27, 0.27, 0.70), (0, 0, 0.35), mat="metal"); S.col(ctx, root, (0.12, 0.12, 2.8), (0, 0, 2.1), mat="metal"); S.col(ctx, root, (0.32, 0.32, 0.6), (0, 0, 3.88), mat="metal_thin"); return root
