"""Hand-thrown vessels and turned bowls, all props with a real inside. kind:
moon (round vase, 24 cm), bottle (tall slim, 30), bud (small, 14), urn (terracotta, 32), jar (lidded ginger jar, 26), bowl (wide ceramic, 30 across),
bowl_wood (walnut, 36 across), dish (key dish, 15 across), cup (13 cm planter).
stems: None | "olive" | "blossom" puts branches into a vase (part of the same prop). height(kind) gives the height."""
import math, random
import numpy as np
import hl
from living_common import np_mesh, thin
import lean
META = {"id": "vessel", "size": [0.24, 0.24, 0.24], "room": "f1_living"}
# outer profile (r, z) from the foot up to the lip, wall thickness, default glaze, mass
KIND = {
    "moon": ([(0.050, 0), (0.054, 0.003), (0.085, 0.030), (0.112, 0.075), (0.118, 0.115), (0.105, 0.160), (0.075, 0.195), (0.048, 0.212), (0.042, 0.224), (0.046, 0.236)], 0.0055, "liv_ceramic_white", 1.7),
    "bottle": ([(0.040, 0), (0.043, 0.003), (0.055, 0.040), (0.060, 0.095), (0.054, 0.150), (0.036, 0.195), (0.022, 0.225), (0.0185, 0.265), (0.0215, 0.292), (0.0250, 0.298)], 0.0045, "liv_ceramic_clay", 1.1),
    "bud": ([(0.028, 0), (0.030, 0.002), (0.041, 0.024), (0.045, 0.052), (0.036, 0.084), (0.018, 0.104), (0.0130, 0.120), (0.0155, 0.136)], 0.0038, "liv_ceramic_green", 0.35),
    "urn": ([(0.062, 0), (0.066, 0.004), (0.090, 0.050), (0.118, 0.120), (0.128, 0.185), (0.112, 0.245), (0.086, 0.278), (0.080, 0.296), (0.092, 0.312), (0.095, 0.320)], 0.0075, "liv_ceramic_raw", 3.4),
    "jar": ([(0.052, 0), (0.056, 0.003), (0.068, 0.040), (0.088, 0.100), (0.096, 0.145), (0.086, 0.182), (0.060, 0.200), (0.050, 0.205), (0.050, 0.214)], 0.0050, "liv_ceramic_blue", 1.5),
    "bowl": ([(0.045, 0), (0.048, 0.002), (0.047, 0.010), (0.080, 0.024), (0.118, 0.048), (0.142, 0.076), (0.150, 0.094)], 0.0060, "liv_ceramic_plain", 1.0),
    "bowl_wood": ([(0.070, 0), (0.075, 0.002), (0.105, 0.016), (0.150, 0.042), (0.175, 0.068), (0.181, 0.086)], 0.0090, "liv_walnut", 0.95),
    "dish": ([(0.032, 0), (0.034, 0.0015), (0.034, 0.005), (0.055, 0.012), (0.070, 0.022), (0.0755, 0.034)], 0.0045, "liv_ceramic_white", 0.28),
    "cup": ([(0.044, 0), (0.047, 0.002), (0.056, 0.040), (0.061, 0.090), (0.0625, 0.126)], 0.0050, "liv_ceramic_raw", 0.55)}

def height(kind): return KIND[kind][0][-1][1]

LENS, KITE = [(0, 0.12), (0.30, 0.92), (0.65, 0.86)], [(0, 0.12), (0.42, 1.0)]          # stations (share of the length, share of the width) before the tip

def _leaf(V, F, UV, p, d, up, L, w, curl, st=LENS):
    """Leaf with a folded midrib, upper side and underside. LENS: 20 triangles, KITE: 12, for crowns and petals."""
    d = d / np.linalg.norm(d); s = np.cross(d, up); s /= max(np.linalg.norm(s), 1e-6); n = np.cross(s, d); b = len(V); m = len(st); tip = b + 3 * m
    for t, k in st: c = p + d * L * t + n * (-curl * L * t * t); V.extend([c - s * w * k + n * w * 0.30 * k, c, c + s * w * k + n * w * 0.30 * k])
    V.append(p + d * L - n * curl * L)
    for under in (0, 1):
        at = lambda a, c: (0.5 * under + 0.02 + 0.46 * (0.5 + (a - 1) * 0.5 * st[c][1]), st[c][0]); end = (0.5 * under + 0.25, 1.0)          # left half of the texture: upper side, right half: silver underside
        for j in (0, 1):
            for i in range(m - 1): c = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)][::-1 if under else 1]; F.append([b + r * 3 + a for a, r in c]); UV.extend(at(*q) for q in c)
            f, uv = [tip - 3 + j, tip - 2 + j, tip], [at(j, m - 1), at(j + 1, m - 1), end]; F.append(f[::-1] if under else f); UV.extend(uv[::-1] if under else uv)

def _slim(V, F, UV, p, d, up, L, w, curl, bent=False):
    """Light leaf for crowns: a diamond folded along its midrib, upper and under side, 4 triangles; bent: 8, the blade also curves along its length."""
    d = d / np.linalg.norm(d); s = np.cross(d, up); s /= max(np.linalg.norm(s), 1e-6); n = np.cross(s, d); b = len(V); t = 0.44; c = p + d * L * t - n * curl * L * t * t; e = n * w * 0.32
    V.extend([p, p + d * L - n * curl * L, c - s * w + e, c + s * w + e] + ([c] if bent else [])); T = ((0, 2, 4), (4, 2, 1), (0, 4, 3), (4, 1, 3)) if bent else ((0, 2, 1), (0, 1, 3)); at = ((0.25, 0.0), (0.25, 1.0), (0.02, t), (0.48, t), (0.25, t))
    for under in (0, 1):
        for f in T:          # seen from above base, right, tip run counter-clockwise
            f = f if under else f[::-1]; F.append([b + i for i in f]); UV.extend((at[i][0] + 0.5 * under, at[i][1]) for i in f)

def branches(ctx, kind, z0, r_neck, seed, spread=1.0, scale=1.0, count=5):
    """Arching stems out of a vase neck: olive (long narrow leaves in pairs) or blossom (bare twigs with small flowers)."""
    R = random.Random(seed); stems, LV, LF, LU = [], [], [], []; bark = ctx.mat("liv_twig"); up = np.array([0, 0, 1.0])
    def limb(p, d, L, r, depth):
        n = 7; pts = [p]; d = d / np.linalg.norm(d)
        for i in range(n): d = d + np.array([R.gauss(0, 0.10), R.gauss(0, 0.10), R.gauss(0, 0.06) - 0.035 * (i > 2)]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
        stems.append(hl.tube("stem", [tuple(q) for q in pts], r, mat=bark, n=4, scale=[1 - 0.72 * i / n for i in range(n + 1)]))
        for i in range(2 if depth == 0 else 1, n + 1):
            a, t = pts[i], pts[i] - pts[i - 1]; t = t / np.linalg.norm(t); e = np.cross(t, up); e /= max(np.linalg.norm(e), 1e-6); g = np.cross(e, t)
            if kind == "olive":
                for q in range(3 if i < n else 5):
                    ph = i * 1.57 + q * math.pi * (1 if q < 2 else 0.5) + R.uniform(-0.4, 0.4); o = e * math.cos(ph) + g * math.sin(ph); LL = R.uniform(0.030, 0.068) * scale; _slim(LV, LF, LU, a - t * R.uniform(0, L / n), t * R.uniform(0.5, 0.95) + o * R.uniform(0.6, 1.0), up + o * 0.2 + e * R.gauss(0, 0.2), LL, LL * R.uniform(0.09, 0.14), R.uniform(0.0, 0.30), True)
            elif i % 1 == 0:
                for q in range(R.choice((1, 2, 2, 3))):
                    ph = R.uniform(0, 6.28); o = e * math.cos(ph) + g * math.sin(ph); c = a - t * R.uniform(0, L / n) + o * 0.0012; nn = o + t * 0.3; nn /= np.linalg.norm(nn); x = np.cross(nn, up + 0.1); x /= np.linalg.norm(x); y = np.cross(nn, x); rr = R.uniform(0.008, 0.013) * scale
                    for k in range(5): th = 2 * math.pi * k / 5 + ph; dd = (x * math.cos(th) + y * math.sin(th)); _slim(LV, LF, LU, c, dd + nn * R.uniform(0.40, 0.70), nn, rr * R.uniform(0.90, 1.08), rr * 0.50, -0.25)
            if depth < 1 and i in (3, 4, 6) and R.random() < 0.85: ph = R.uniform(0, 6.28); limb(a, t + (e * math.cos(ph) + g * math.sin(ph)) * 0.85, L * R.uniform(0.32, 0.50), r * 0.55, depth + 1)
    for i in range(count):
        a = 2 * math.pi * i / count + R.uniform(-0.5, 0.5); lean = R.uniform(0.25, 0.62) * spread; o = np.array([math.cos(a), math.sin(a), 0]); p = np.array([0, 0, z0 * 0.25]) - o * r_neck * 0.3; q = np.array([0, 0, z0]) + o * r_neck * 0.55
        stems.append(hl.tube("stem", [tuple(p), tuple(q)], 0.0026 * scale, mat=bark, n=6)); limb(q, up + o * lean, R.uniform(0.30, 0.46) * scale, 0.0026 * scale, 0)
    leaf = np_mesh("leaves", np.array(LV), LF, LU, ctx.mat("liv_olive_leaf" if kind == "olive" else "liv_blossom"), None, angle=60)
    return [hl.join(stems, "stems"), leaf]

@lean.on
def build(ctx, seed=0, kind="moon", glaze=None, stems=None, scale=1.0, stem_scale=1.0, count=5, spread=1.0):
    root = ctx.root("vessel"); prof, t, mat, mass = KIND[kind]; mat = ctx.mat(glaze or mat); r_in = [(max(r - t, 0.001), max(z, t * 1.3)) for r, z in prof]
    out = hl.catmull(prof, 4); inn = hl.catmull([(0.0, t * 1.25), *[p for p in r_in if p[1] > t * 1.3 or p[0] > prof[0][0] * 0.5][1:]], 3); (rl, zl), (ri, zi) = out[-1], inn[-1]
    lip = [(rl - t * 0.10, zl + t * 0.32), (rl - t * 0.45, zl + t * 0.50), (rl - t * 0.80, zl + t * 0.30)]; base = [(0, 0.0012), (prof[0][0] - 0.006, 0.0012), (prof[0][0] - 0.004, 0)]
    P = [hl.lathe("vessel", [(r * scale, z * scale) for r, z in base + out + lip + inn[::-1]], mat=mat, n=48)]; h = prof[-1][1] * scale; rm = max(r for r, _ in prof) * scale
    if kind == "jar": P.append(hl.lathe("lid", [(r * scale, z * scale) for r, z in hl.catmull([(0.0, 0.2145), (0.0535, 0.2145), (0.0555, 0.2170), (0.0530, 0.2230), (0.0400, 0.2345), (0.0180, 0.2430), (0.0085, 0.2460), (0.0090, 0.2520), (0.0125, 0.2580), (0.0095, 0.2650), (0.0, 0.2670)], 3)], mat=mat, n=40)); h = 0.267 * scale
    for q, k in zip(P, (0.38, 0.45)): thin(q, k)
    if stems: P += branches(ctx, stems, h, (prof[-1][0] - t) * scale, seed + 5, spread, stem_scale, count)
    o = hl.join(P, "vessel_body"); o.parent = root; wood = kind == "bowl_wood"; open_ = kind in ("bowl", "bowl_wood", "dish")
    ctx.hs(root, {"prop": True, "mass": round(mass * scale ** 2 + (0.25 if stems else 0), 2), "mat": "wood" if wood else "ceramic", "collider": "compound", "breakable": not wood, "name": {"bowl": "bowl", "bowl_wood": "wooden bowl", "dish": "dish", "jar": "ginger jar"}.get(kind, "vase")})
    if open_:                                                    # floor and eight wall boards, so things lie inside
        fr, fz = [(r, z) for r, z in prof if z < 0.03][-1]; ctx.col(root, (fr * 1.5 * scale, fr * 1.5 * scale, 0.010), (0, 0, max(0.005, t * 0.9) * scale)); rt = prof[-1][0]; ht = prof[-1][1]; sl = math.atan2(rt - fr * 0.75, ht); L = math.hypot(rt - fr * 0.75, ht)
        for i in range(10): a = 2 * math.pi * i / 10; rr = (rt + fr * 0.75) / 2 * scale; ctx.col(root, (0.006, 2 * rt * math.tan(math.pi / 10) * scale, L * scale), (rr * math.cos(a), rr * math.sin(a), ht / 2 * scale + 0.001), (0, math.degrees(sl), 36 * i))
    else:
        zs = [z for _, z in prof]; mid = zs[-1] / 2; lo = max(r for r, z in prof if z <= mid * 1.2); hi = max(r for r, z in prof if z >= mid * 1.2); hh = h if kind == "jar" else zs[-1] * scale
        ctx.col(root, (lo * 1.72 * scale, lo * 1.72 * scale, hh * 0.6 - 0.006), (0, 0, hh * 0.3 + 0.004)); ctx.col(root, (hi * 1.45 * scale, hi * 1.45 * scale, hh * 0.4), (0, 0, hh * 0.8)); ctx.col(root, (prof[0][0] * 1.55 * scale, prof[0][0] * 1.55 * scale, 0.01), (0, 0, 0.005))
    del rm
    return root
