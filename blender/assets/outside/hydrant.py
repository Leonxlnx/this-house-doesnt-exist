"""Fire hydrant, 76 cm: buried flange, barrel, upper flange with bolts, ribbed bonnet with the five-sided nut, two hose caps and the pumper cap on chains. Origin: ground, centre; the pumper side looks to -Y (the street). build(ctx, seed)."""
import math
import numpy as np
import site_common as S
META = {"id": "hydrant", "size": [0.42, 0.40, 0.78], "room": "ext_street"}

def chain(M, a, b, sag, n):
    """Links between two points, hanging, every second one turned."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n + 1); P = a + (b - a) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t); C = (P[1:] + P[:-1]) / 2; d = S.unit(np.diff(P, axis=0))
    for k, (c, e) in enumerate(zip(C, d)):
        s = S.unit(np.cross(e, S.UP if abs(e[2]) < 0.9 else (1, 0, 0))); q = np.cross(s, e); s, q = (s, q) if k % 2 else (q, s); u = np.arange(8) / 8 * S.TAU; M.tube(c + e * (0.0105 * np.cos(u))[:, None] + s * (0.0052 * np.sin(u))[:, None], 0.0017, "site_chain", 5, closed=True)

def build(ctx, seed=0):
    root = ctx.root("hydrant"); M = S.Mesh(); R, C = "site_hydrant", "site_hydrant_cap"; n = 48
    M.lathe([(0.102, -0.06), (0.102, 0.018), (0.108, 0.028), (0.150, 0.032), (0.153, 0.036), (0.153, 0.052), (0.150, 0.055)], R, n, sharp=40); M.lathe([(0.150, 0.0552), (0.153, 0.0585), (0.153, 0.074), (0.150, 0.077), (0.112, 0.080), (0.103, 0.090), (0.097, 0.110), (0.0945, 0.150), (0.0945, 0.470), (0.098, 0.500), (0.106, 0.512), (0.132, 0.516), (0.135, 0.520), (0.135, 0.534), (0.132, 0.537)], R, n, sharp=40)
    M.lathe([(0.132, 0.5385), (0.135, 0.5415), (0.135, 0.556), (0.132, 0.559), (0.112, 0.562), (0.109, 0.575), (0.107, 0.600), (0.098, 0.640), (0.080, 0.674), (0.056, 0.697), (0.040, 0.704), (0.038, 0.716), (0.033, 0.720), (0.0, 0.7205)], C, n, sharp=40)
    for k in range(8):                       # ribs of the bonnet
        a = k * 45 + 22.5; P = np.array([(0.1085, 0.570), (0.108, 0.602), (0.099, 0.642), (0.081, 0.676), (0.058, 0.698)]); M.tube(np.column_stack([P[:, 0], 0 * P[:, 0], P[:, 1]]) + 0.0, 0.0062, C, 8, M=S.move(rz=a))
    M.nut((0, 0, 0.7200), 0.0225, 0.044, C, 5)
    for z, m, r in ((0.077, R, 0.131), (0.559, C, 0.1225)):
        for k in range(8): a = math.radians(k * 45 + (0 if m == R else 22.5) + 11); x, y = r * math.cos(a), r * math.sin(a); M.nut((x, y, z), 0.0112, 0.0095, m, 6, axis=(0, 0, k * 13))
    side = (((1, 0), 0.415, 0.0475, 0.064, (0, 90, 0)), ((-1, 0), 0.415, 0.0475, 0.064, (0, -90, 0)), ((0, -1), 0.385, 0.072, 0.091, (90, 0, 0)))
    for (dx, dy), z, r, rc, ax in side:       # nozzles with caps
        T = S.move((0, 0, z), rx=ax[0], ry=ax[1]); M.lathe([(r + 0.017, 0.070), (r + 0.013, 0.096), (r + 0.004, 0.106), (r, 0.112), (r, 0.126)], R, 36, M=T, sharp=40); L = 0.126
        M.lathe([(rc - 0.006, L - 0.004), (rc - 0.001, L - 0.002), (rc, L + 0.002), (rc - 0.001, L + 0.006), (rc - 0.0035, L + 0.008), (rc - 0.0035, L + 0.024), (rc - 0.0055, L + 0.0295), (rc - 0.0105, L + 0.0325), (rc * 0.72, L + 0.0355), (rc * 0.71, L + 0.0385), (rc * 0.66, L + 0.0395), (rc * 0.40, L + 0.0405), (0.029, L + 0.0415), (0.0275, L + 0.0455), (0.0, L + 0.046)], C, 64, M=T, sharp=38); M.lathe([(r - 0.002, L - 0.0045), (rc - 0.006, L - 0.004)], C, 36, M=T)          # cap: bead, skirt, crowned face with a cast ring and a boss
        for q in range(2 if r < 0.06 else 4): M.box((0.017, 0.012, 0.018), (rc + 0.001, 0, L + 0.0165), C, 0.0045, M=T @ S.move(rz=(28, 118, 208, 298)[q * (2 if r < 0.06 else 1)]), seed=q, round_=True)          # lugs for the spanner
        M.nut((0, 0, L + 0.044), 0.0215, 0.030, C, 5, M=T)
        c = np.array([dx * (L + 0.018), dy * (L + 0.018), z]); perp = np.array([-dy, dx, 0.0]); a = c + perp * (rc + 0.004) + (0, 0, -0.004); an = math.atan2(dy, dx) + 0.72; b = np.array([math.cos(an) * 0.100, math.sin(an) * 0.100, 0.475]); chain(M, a, b, 0.055, 15 if r < 0.06 else 17); u = np.arange(8) / 8 * S.TAU; M.tube(b + np.outer(0.009 * np.cos(u), (-math.sin(an), math.cos(an), 0)) + np.outer(0.009 * np.sin(u), S.UP), 0.0028, "site_chain", 6, closed=True)      # ring on the barrel
    S.obj(ctx, M, "hydrant", root); W = S.Mesh()      # spray of the road from below, rust that runs from chips, dust and clippings on the flange
    for k in (0, 1): W.wrap([(0.097, 0.110), (0.0945, 0.150), (0.0945, 0.300), (0.0945, 0.440)], 1, (180 * k + 200, 180 * k + 380), box=(0, 1, 0.02, 1)); W.wrap([(0.1505, 0.0772), (0.130, 0.0787), (0.112, 0.0802)], 1, (180 * k + 40, 180 * k + 220), box=(0, 1, 0.05, 0.42), lift=0.0004)
    for k, u in enumerate(((0.0, 0.57), (1.0, 0.43), (0.20, 0.77))): W.wrap([(0.0945, 0.150), (0.0945, 0.310), (0.0945, 0.470), (0.098, 0.498)], 0, (120 * k + 215, 120 * k + 335), n=17, lift=0.0008, box=(*u, 0.0, 1.0))
    for k, u in enumerate(((0.45, 0.95), (0.5, 0.0))): W.wrap([(0.110, 0.569), (0.109, 0.575), (0.107, 0.600), (0.098, 0.640), (0.080, 0.674)], 0, (180 * k + 10, 180 * k + 190), n=25, lift=0.0006, box=(*u, 0.02, 0.24))
    S.obj(ctx, W, "hydrant_wear", root, shadow=False)
    import hl
    for k, ch in enumerate("1998"): a = math.radians(-128 + k * 11.5); hl.text(f"hy_{k}", ch, 0.028, 0.0035, (0.0955 * math.cos(a), 0.0955 * math.sin(a), 0.250), ctx.mat(R), root, rot=(90, 0, math.degrees(a) + 90))
    S.col(ctx, root, (0.22, 0.22, 0.72), (0, 0, 0.36), mat="metal"); S.col(ctx, root, (0.34, 0.12, 0.13), (0, 0, 0.415), mat="metal"); S.col(ctx, root, (0.17, 0.2, 0.17), (0, -0.09, 0.385), mat="metal"); S.col(ctx, root, (0.29, 0.29, 0.08), (0, 0, 0.04), mat="metal"); return root
