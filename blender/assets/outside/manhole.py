"""Sewer manhole: cast ring and lid, raised lozenge pattern worn bright by the tyres, two pick holes, lettering. Origin: centre, z 0 = road surface. build(ctx, seed)."""
import math
import numpy as np
import site_common as S
META = {"id": "manhole", "size": [0.70, 0.70, 0.05], "room": "ext_street"}

def build(ctx, seed=0, text="ASHBY FALLS"):
    import hl
    root = ctx.root("manhole"); M = S.Mesh(); R = 0.305
    M.lathe([(0.352, -0.05), (0.352, 0.0015), (0.349, 0.0035), (0.315, 0.0040), (0.312, 0.0025), (0.312, -0.028)], "site_iron_worn", 72, sharp=35)      # ring
    M.lathe([(0.3135, -0.0120), (0.3085, -0.0135), (R - 0.0015, -0.0125)], "site_crack", 48)                                                                                 # dirt in the gap
    prof = [(R, -0.03), (R, 0.0005), (R - 0.0025, 0.0030), (0.288, 0.0032), (0.286, 0.0002), (0.0, 0.0002)]; M.lathe(prof, "site_iron", 72, sharp=35)
    k = 0; p = 0.030; zz = 0.0002
    for i in range(-10, 11):              # lozenges, all of them in two directions like a tread plate
        for j in range(-10, 11):
            x, y = i * p, j * p; r = math.hypot(x, y)
            if r > 0.268 or 0.150 < r < 0.222 and abs(y) > 0.045: continue
            if math.hypot(abs(x) - 0.245, y) < 0.032: continue
            a = 45 if (i + j) % 2 else -45; L, w = 0.026, 0.0095; o = np.array([(-L / 2, 0), (-L / 4, -w / 2), (L / 4, -w / 2), (L / 2, 0), (L / 4, w / 2), (-L / 4, w / 2)]); M.prism(o, zz, 0.0036, "site_iron_worn" if r < 0.2 or (x * 0.8 + y * 0.6 > 0.12 and (i * 7 + j * 3) % 4) else ("site_iron", "site_rust", "site_iron", "site_iron")[(i * 5 + j * 11 + i * j) % 4], bev=0.0014, M=S.move((x, y, 0), a), sharp=50); k += 1
    for s in (-1, 1): M.lathe([(0.013, -0.02), (0.013, 0.0006), (0.017, 0.0010), (0.0175, 0.0003)][::-1], "site_crack", 16, M=S.move((s * 0.245, 0, 0)), sharp=60)
    a, q = np.meshgrid(np.linspace(0, S.TAU, 49), np.array([0.002, 0.10, 0.20, 0.2845]), indexing="ij"); x, y = q * np.cos(a), q * np.sin(a); M.patch(np.stack([x, y, np.full(x.shape, 0.0013)], 2), 3, flip=True, uv=(0.5 + x / 0.6, 0.5 + y / 0.6))      # what the street leaves between the lozenges
    a, q = np.meshgrid(np.linspace(0, S.TAU, 73), np.array([0.3155, 0.3485]), indexing="ij"); x, y = q * np.cos(a), q * np.sin(a); M.patch(np.stack([x, y, 0.0044 - 0.0004 * (q - 0.3155) / 0.033], 2), 3, flip=True, uv=(0.5 + x / 1.4, 0.5 + y / 1.4), mat="site_wear_thin")
    S.obj(ctx, M, "manhole", root)
    for body, rr, sgn in ((text, 0.186, 1), ("SANITARY SEWER", 0.186, -1)):           # letters on a circle
        n = len(body); step = 0.026 / rr
        for q, ch in enumerate(body):
            if ch == " ": continue
            a = math.pi / 2 - (q - (n - 1) / 2) * step if sgn > 0 else -math.pi / 2 + (q - (n - 1) / 2) * step; hl.text(f"mh_{sgn}_{q}", ch, 0.034, 0.0030, (rr * math.cos(a), rr * math.sin(a), 0.0014), ctx.mat("site_iron_worn"), root, rot=(0, 0, math.degrees(a) - 90 * sgn))
    S.col(ctx, root, (0.62, 0.62, 0.05), (0, 0, -0.022), mat="metal")
    return root
