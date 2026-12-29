"""Coats that hang by the loop in their neck on a wall hook, back towards the room. kind: rain (Mark, navy rain jacket with hood) | jean (Jess, denim jacket) | hoodie (Nora, red zip hoodie) | kidrain (Theo, yellow raincoat with cape and hood).
The cloth is draped by cook/tools_b/laundry_mud_cloth.mjs (flat patterns, gravity, wall and hook), data in _data/coat_<kind>.*; seams, bands, cuffs, collar, yoke and hood are laid onto it here with the sewing kit of the closet pack.
Origin: where the loop rests on the hook, room side -Y. The wall is 61 mm behind (coat_rail.WALL_ROOM). Hangs ("hang"), swings, comes off."""
import sys, math, json, os
import numpy as np
import hl
from mathutils import Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/mud"); sys.path.append(hl.ROOT + "/blender/assets/closet")
import garment_kit as gk
META = {"id": "coat", "size": [0.447, 0.176, 0.901], "room": "f1_mudhall"}
# cloth, second cloth (ribs, trims), inside, share of triangles that stays, name, mass, thickness
WHAT = {"rain": ("laundry_mud_coat_navy", "laundry_mud_coat_navy", "laundry_mud_lining", 0.46, "rain jacket", 0.72, 0.0016), "jean": ("laundry_mud_denim", "laundry_mud_denim", "laundry_mud_denim", 0.60, "denim jacket", 0.85, 0.0016),
        "hoodie": ("laundry_mud_fleece_red", "laundry_mud_rib", "laundry_mud_fleece_red", 0.80, "hoodie", 0.38, 0.0026), "kidrain": ("laundry_mud_coat_yellow", "laundry_mud_coat_yellow", "laundry_mud_lining", 0.60, "yellow raincoat", 0.42, 0.0016)}

class Hung(gk.Cloth):
    """Draped coat in the frame of the kit (front -y, back +y); the signs of the normals follow from the pattern, not from the pose."""
    def __init__(s, kind):
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data", "coat_" + kind)
        with open(f + ".json", encoding="utf-8") as h: j = json.load(h)
        a = np.fromfile(f + ".f32", np.float32).astype(float); d = {k: a[v["at"]:v["at"] + int(np.prod(v["shape"]))].reshape(v["shape"]) for k, v in j["arrays"].items()}
        s.p = dict(j["p"]); s.Ju = j["Ju"]; s.L = s.p["L"]; s.F, s.B, s.uF, s.uB = d["F"], d["B"], d["uF"], d["uB"]; s.S = {1: (d["SlF"], d["SlB"]), -1: (d["SrF"], d["SrB"])}; s.hood = {k: d[k] for k in ("HI", "HO", "uHI", "uHO")} if "HO" in d else None; s._layers(); s.nF, s.nB = gk.grid_normals(s.F), -gk.grid_normals(s.B)
    def _layers(s, g=0.0030):
        """The drape knows its layers only to a few millimetres: 3 to 7 % of the hood lay in the back, a piece of the front came out through the back of the yellow coat (seen 26 Dec 08:47). Here every layer goes clearly before or behind the next one; seams stay where they are."""
        F, B, top = s.F, s.B, np.where(np.abs(s.uF[..., 0]) > s.p["wn"], np.clip((s.L - s.uF[..., 1] - 0.004) / 0.05, 0, 1), 1.0); n = F.shape[1]; k = np.arange(n); side = np.clip(np.minimum(k, n - 1 - k) / 3, 0, 1)[None]
        lo, hi = levels(B, F)
        for j in range(len(lo) - 2, -1, -1): lo[j] = np.where(np.isfinite(lo[j]), lo[j], lo[j + 1])          # where the front hangs lower than the back it follows the row above
        F[..., 1] -= spread(np.where(np.isfinite(lo), F[..., 1] - (lo - 2 * g), 0) * side * top) * side * top
        if s.hood:
            I, O = s.hood["HI"], s.hood["HO"]; m, n = I.shape[:2]; nk = B[-1][np.abs(s.uB[-1, :, 0]) <= s.p["wn"] + 1e-6]; q = np.linspace(0, len(nk) - 1, n); seam = np.stack([np.interp(q, np.arange(len(nk)), nk[:, d]) for d in range(3)], 1) + [0, 0.0022, 0.0004]
            I += (seam - I[0])[None] * (np.clip(1 - np.arange(m) / 6, 0, 1) ** 1.5)[:, None, None]                  # the hood begins at the neck seam, not 9 mm below it
            lo, hi = levels(B, I); up = spread(np.where(np.isfinite(hi), hi + g - I[..., 1], 0)); I[..., 1] += up; O[..., 1] += up; lo, hi = levels(I, O); w = np.minimum(np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 2, 0, 1)[None], np.clip((m - 1 - np.arange(m)) / 2, 0, 1)[:, None]); O[..., 1] += spread(np.where(np.isfinite(hi), hi + g - O[..., 1], 0) * w) * w
            f = np.clip(1 - np.arange(n) / 4, 0, 1)[None, :, None]; O += (I[:, :1] - O[:, :1]) * f; O += (I[:, -1:] - O[:, -1:]) * f[:, ::-1]; f = np.clip(1 - np.arange(m)[::-1] / 4, 0, 1)[:, None, None]; O += (I[-1:] - O[-1:]) * f
        for A in [G for pr in s.S.values() for G in pr]:
            lo, hi = levels(B, A); d = A[..., 1] - hi; r = np.clip(np.arange(len(A)) / (0.10 * (len(A) - 1)), 0, 1)[:, None]; A[..., 1] += np.where(np.isfinite(hi) & (np.abs(np.nan_to_num(d, nan=1.0)) < 2 * g), (np.where(d >= 0, 1, -1) * (g + np.abs(d) / 2) - d) * r, 0)

def levels(G, P):
    """Lowest and highest y of the lattice G at the x and z of the points P (nan where it does not reach)."""
    m, n = G.shape[:2]; j, i = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij"); a = (j * n + i).ravel(); T = np.concatenate([np.stack([a, a + 1, a + n + 1], 1), np.stack([a, a + n + 1, a + n], 1)]); A, B, C = (G.reshape(-1, 3)[T[:, c]] for c in range(3)); Q = P.reshape(-1, 3); lo = np.full(len(Q), np.nan); hi = lo.copy()
    D = (B[:, 2] - C[:, 2]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 2] - C[:, 2]); D = np.where(np.abs(D) < 1e-12, 1e-12, D)
    for c in range(0, len(Q), 256):
        X, Z = Q[c:c + 256, 0][:, None] - C[:, 0], Q[c:c + 256, 2][:, None] - C[:, 2]; u = ((B[:, 2] - C[:, 2]) * X + (C[:, 0] - B[:, 0]) * Z) / D; v = ((C[:, 2] - A[:, 2]) * X + (A[:, 0] - C[:, 0]) * Z) / D; k = (u >= 0) & (v >= 0) & (u + v <= 1); y = u * A[:, 1] + v * B[:, 1] + (1 - u - v) * C[:, 1]; h = k.any(1)
        lo[c:c + 256] = np.where(h, np.where(k, y, 1e9).min(1), np.nan); hi[c:c + 256] = np.where(h, np.where(k, y, -1e9).max(1), np.nan)
    return lo.reshape(P.shape[:2]), hi.reshape(P.shape[:2])

def spread(q):
    """What a lattice has to give way (only where it is positive), carried softly into its surroundings."""
    q = np.maximum(q, 0); t = q
    for _ in range(3): e = np.pad(t, 1, mode="edge"); t = np.maximum(q, (e[1:-1, 1:-1] * 2 + e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) / 6)
    return t

def sheet(name, G, U, mat, lift, N, flip=False):
    """Mesh of a lattice moved by lift along its normals N, looking along N (or against it)."""
    m, n = G.shape[:2]; P = (G + N * lift).reshape(-1, 3); F = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(m - 1) for i in range(n - 1)]; W = (-N if flip else N).reshape(-1, 3); uv = U.reshape(-1, 2); F, UV = gk.oriented(P, F, [tuple(uv[i]) for f in F for i in f], W); return gk.np_mesh(name, P, F, UV, mat, angle=85)

def hood(C, out, lin, t):
    """Pouch that lies on the back: shell outside, lining inside, a rolled edge round the opening."""
    H = C.hood; O, I = H["HO"], H["HI"]; nO, nI = gk.grid_normals(O), gk.grid_normals(I); P = [sheet("hood", O, H["uHO"], out, 0.0, nO), sheet("hood_in", O, H["uHO"], lin, -t, nO, True), sheet("hood_in", I, H["uHI"], lin, 0.0, nI), sheet("hood", I, H["uHI"], out, -t, nI, True)]
    e = O[0] - nO[0] * t * 0.5; P.append(hl.tube("hood", [tuple(p) for p in e], 0.0030, mat=out, n=8))                   # channel of the cord
    w = I[0] + np.array([0, 0.0010, 0.0004]); P.append(hl.sweep("hood", [tuple(p) for p in w], hl.rounded_rect(0.0036, 0.0080, 0.0014, 2), (0, 0, 0), out, None, up=(0, 0, 1)))            # tape over the seam where the hood is sewn to the neck
    s = O[2] + nO[2] * 0.0006; P.append(hl.tube("hood", [tuple(p) for p in s], 0.0007, mat=out, n=4)); return P

def collar(C, mat, stand=0.024, back=0.040, side=0.034, front=0.030, lift=0.0055):
    """Turned-down collar: stands up along the direction of the cloth at the neckline, folds over and lies on back and shoulders."""
    p = C.p; L, wn, ws, sd = C.L, p["wn"], p["ws"], p["sd"]; zs = lambda x: L - sd * (abs(x) - wn) / (ws - wn); X = []
    f = C.uF[-1]; mid = len(f) // 2; e = int(np.argmin(np.abs(f[:, 0] - wn))); xf = f[mid:e + 1, 0]; zf = f[mid:e + 1, 1]
    def col(x, z, bk, X2, Z2, bk2): a, n = C.at(x, z - 0.0005, bk); b, _ = C.at(x * (0.99 if bk else 1.0), z - 0.018, bk); d = a - b; d /= max(np.linalg.norm(d), 1e-9); X.append((a, d, n, C.at(X2, Z2, bk2, lift)[0]))
    for t in np.linspace(0.35, 1, 6): x = wn * t; col(x, float(np.interp(x, xf, zf)), False, wn * 0.55 + (wn + side - wn * 0.55) * t, zs(wn + side) - (front + 0.02) * (1 - t) - 0.012 * (1 - t), False)
    for t in np.linspace(0, 1, 13)[1:-1]: x = wn * math.cos(math.pi * t); x2 = (wn + side) * math.cos(math.pi * t); g = abs(math.sin(math.pi * t)); z = L - p["nb"] * math.sqrt(max(0, 1 - (abs(x) / wn) ** 2.2)); z2 = (zs(x2) if abs(x2) > wn else L - p["nb"] * 0.6) - (back - 0.004) * min(1, g * 1.35) ** 1.5; col(x, z, True, x2, z2, True)
    for t in np.linspace(1, 0.35, 6): x = wn * t; col(-x, float(np.interp(x, xf, zf)), False, -(wn * 0.55 + (wn + side - wn * 0.55) * t), zs(wn + side) - (front + 0.02) * (1 - t) - 0.012 * (1 - t), False)
    N, D, M, E = (np.array([q[i] for q in X]) for i in range(4))
    for _ in range(4):
        for A in (D, M): A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4; A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
    top = N + D * stand; rid = N + D * (stand + 0.0022) + M * 0.0046; G = [N - D * 0.004 - M * 0.001, N + D * stand * 0.5, top, rid]
    for q in (0.22, 0.5, 0.78, 1.0): b = 4 * q * (1 - q); G.append(rid * (1 - q) + E * q + M * 0.0045 * b)
    return [gk.lattice("collar", np.array(G), mat, False, True, angle=70, both=0.0016)]

def loop(mat, y=0.0125, z=-0.037, x=0.0120, w=0.0076):
    pts = [(-x, y, z), (-0.0095, y * 0.45, z * 0.55), (-0.0064, 0.0008, -0.0082), (-0.0045, 0.0, -0.0022), (0.0, 0.0, 0.0006), (0.0045, 0.0, -0.0022), (0.0064, 0.0008, -0.0082), (0.0095, y * 0.45, z * 0.55), (x, y, z)]
    return hl.sweep("loop", hl.catmull(pts, 4), hl.rounded_rect(0.0012, w, 0.0004, 1), (0, 0, 0), mat, None, up=(0, 1, 0), smooth_angle=hl.RAD(60))

def tab(C, s, m, h, w=0.030, lift=0.0044):
    """Tab of a cuff, laid over the band on the outer side of the sleeve."""
    A = C.S[s][1]; k = A.shape[1] // 2; r = A.shape[0] - 1; j = max(1, r - 2); n = gk.grid_normals(A); n = n if s > 0 else -n; P = []
    for v in (0.0, 1.0): P.append([A[j if v else r, min(A.shape[1] - 1, max(0, k + i))] + n[j if v else r, k] * lift for i in (-2, -1, 0, 1, 2)])
    return gk.lattice("tab", np.array(P), m, angle=60, both=0.0016)

def armhole(C, s, m, st=None):
    """Seam where the sleeve is set in: a ridge around the armhole, with two rows of thread beside it on denim."""
    A, B = C.S[s]; nA, nB = gk.grid_normals(A), gk.grid_normals(B); nA *= -1 if nA[..., 1].mean() > 0 else 1; nB *= -1 if nB[..., 1].mean() < 0 else 1; step = C.p["sl"] / (A.shape[0] - 1); out = []
    def ring(d, lift): j = d / step; i = int(j); f = j - i; g = lambda G: G[i] * (1 - f) + G[i + 1] * f; return np.concatenate([g(A) + g(nA) * lift, (g(B) + g(nB) * lift)[-2:0:-1]])
    out.append(hl.tube("seam", [tuple(p) for p in ring(0.0015, 0.0002)], 0.0013, mat=m, n=5, closed=True))
    if st:
        for d in (0.0060, 0.0125): out.append(hl.tube("seam", [tuple(p) for p in ring(d, 0.0004)], 0.00055, mat=st, n=4, closed=True))
    return out

def rain(ctx, C, m, t, lin):
    L = C.L; P = [C.patch("cape", 0, 0, 0, 0, m, 0.0022, True, 18, 5, lambda u, v: ((u - 0.5) * 2 * 0.225, L - 0.215 + 0.018 * (2 * u - 1) ** 2 + (0.150 - 0.018 * (2 * u - 1) ** 2) * v)), C.patch("piping", 0, 0, 0, 0, m, 0.0030, True, 18, 1, lambda u, v: ((u - 0.5) * 2 * 0.223, L - 0.2185 + 0.018 * (2 * u - 1) ** 2 + 0.0030 * v))]
    for s in (1, -1): P += [C.cuff(s, 0.030, 0.0018, m), tab(C, s, m, 0.026), *armhole(C, s, m)]
    return P + C.hem(m, 0.028, 0.0012) + hood(C, m, lin, 0.0014) + zip_(ctx, C, m)
def kidrain(ctx, C, m, t, lin):
    L = C.L; P = [C.patch("cape", 0, 0, 0, 0, m, 0.0030, True, 16, 5, lambda u, v: ((u - 0.5) * 2 * 0.158, L - 0.180 + 0.014 * (2 * u - 1) ** 2 + (0.130 - 0.014 * (2 * u - 1) ** 2) * v)), C.patch("strip", -0.196, 0.196, 0.120, 0.142, ctx.mat("plastic_grey"), 0.0016, True, 18, 1)]
    for s in (1, -1): P += [C.cuff(s, 0.024, 0.0016, m), *armhole(C, s, m)]; P += [C.button(s * 0.030, L - 0.150, ctx.mat("metal_brass_aged"), 0.0052, True, 0.0046)]
    return P + C.hem(m, 0.024, 0.0012) + hood(C, m, lin, 0.0014) + zip_(ctx, C, m)
def hoodie(ctx, C, m, t, lin): return hood(C, m, lin, 0.0026) + zip_(ctx, C, m) + armhole(C, 1, m) + armhole(C, -1, m)
def jean(ctx, C, m, t, lin):
    L = C.L; st = ctx.mat("bed_stitch_tan"); br = ctx.mat("metal_brass_aged"); yoke = lambda x: L - 0.150 - 0.020 * (1 - min(1, abs(x) / 0.19)); w = 0.222
    P = [C.patch("yoke", 0, 0, 0, 0, m, 0.0016, True, 16, 4, lambda u, v: ((u - 0.5) * 0.380, yoke((u - 0.5) * 0.380) + (L - 0.030 - yoke((u - 0.5) * 0.380)) * v), uv=(0.2, 0.3)), C.patch("waist", -w, w, 0.002, 0.044, m, 0.0030, True, 20, 2, uv=(0.1, 0.6)), C.patch("waist_f", -w, w, 0.002, 0.044, m, 0.0030, False, 20, 2)]
    for q in (0.0045, 0.0110): P.append(C.patch("st", 0, 0, 0, 0, st, 0.0020 if q < 0.005 else 0.0010, True, 16, 1, lambda u, v, q=q: ((u - 0.5) * 0.376, yoke((u - 0.5) * 0.376) + 0.0045 * (1 if q < 0.005 else -1) + 0.0011 * v)))
    for s in (1, -1):
        for q in (0.0, 0.0070): P.append(C.patch("st", 0, 0, 0, 0, st, 0.0008, True, 1, 9, lambda u, v, s=s, q=q: (s * (0.052 + 0.048 * v + q) + (u - 0.5) * 0.0011, 0.047 + (L - 0.225) * v)))
        P += [C.patch("tab", 0.128 if s > 0 else -0.198, 0.198 if s > 0 else -0.128, 0.012, 0.034, m, 0.0052, True, 4, 1), C.button(s * 0.142, 0.023, br, 0.0076, True, 0.0066), C.cuff(s, 0.046, 0.0028, m), *armhole(C, s, m, st)]
    for z in (0.0060, 0.0400): P.append(C.patch("st", -w + 0.004, w - 0.004, z, z + 0.0011, st, 0.0038, True, 20, 1))
    return P + collar(C, m) + zip_(ctx, C, m, st)

def zip_(ctx, C, m, teeth=None):
    """Front edge, seen when somebody takes the coat: placket with the zip, or a button band."""
    z1 = C.L - C.p["nf"] - 0.002; return [C.patch("placket", -0.017, 0.017, 0.003, z1, m, 0.0020, nx=2, nz=20, uv=(0.33, 0)), C.patch("zip", -0.0032, 0.0032, 0.004, z1 - 0.004, teeth or ctx.mat("laundry_mud_dark"), 0.0030, nx=1, nz=20)]

KINDS = {"rain": (rain, {}), "jean": (jean, {}), "hoodie": (hoodie, {"hem": 0.045, "cuff": 0.050}), "kidrain": (kidrain, {})}

def build(ctx, seed=0, kind="rain", keep=1.0):
    root = ctx.root("coat_" + kind); C = Hung(kind); a, b, c, k, name, mass, t = WHAT[kind]; m, rib, lin = ctx.mat(a), ctx.mat(b), ctx.mat(c); fn, bands = KINDS[kind]
    how = dict(inside=0.22, hem=0.050, cuff=0.045, lining=2, t=t, uv_off=((seed * 0.137) % 1, 0.0)); body = C.shell("coat", [m, rib, lin], bands, skin=True, **how); V0, F0 = [tuple(v.co) for v in body.data.vertices], [list(p.vertices) for p in body.data.polygons]; D = fn(ctx, C, m, rib, lin)
    if k * keep < 1:
        gk.thin(body, k * keep); gk.reseat([o for o in D if not o.name.startswith("hood")], V0, F0, body)
        for o in D:
            if o.name.startswith("hood"): gk.thin(o, 0.75)
    gk.line(C, body, bands, **how)                 # the inside comes last: thinned together with the outside it left teeth at the neck and at the ribs (seen 26 Dec 03:00)
    if kind == "rain":                             # woven label of the maker inside the neck, seen when somebody puts the jacket on
        import laundry_mud_kit as mk
        w, h = mk.lm.ATLAS["coat_label"]["size"]; z = C.L - C.p["nb"] - 0.010 - h; D.append(mk.lm.bent(ctx, "neck_label", "coat_label", w, h, lambda x, q: tuple(C.at(x, z + q, True, -(t + 0.0008))[0]), None, nx=6, ny=3))
    o = gk.join_at([body, *D, loop(ctx.mat("canvas") if kind == "jean" else lin)], "coat", root); o.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    for v in o.data.vertices:                      # bands and hems lie on the cloth: none of them goes into the wall
        if v.co.y > 0.0602: v.co = (v.co.x, 0.0602, v.co.z)
    o.data.update()
    # what other things touch: a flat box for shoulders, one for the body, one for each sleeve; from the drape, turned like the mesh
    def box(G, z0, z1, grow=0.9):
        P = np.concatenate([g.reshape(-1, 3) for g in G]); P = P[(P[:, 2] < z0) & (P[:, 2] > z1)]
        if len(P) < 4: return
        lo, hi = np.percentile(P, 4, axis=0), np.percentile(P, 96, axis=0); z0, z1 = min(z0, float(P[:, 2].max())), max(z1, float(P[:, 2].min())); ctx.col(root, tuple(max(0.02, float(v)) for v in ((hi[0] - lo[0]) * grow, (hi[1] - lo[1]) * grow, z0 - z1)), (-float(lo[0] + hi[0]) / 2, -float(lo[1] + hi[1]) / 2, (z0 + z1) / 2))
    H = [C.hood["HO"], C.hood["HI"]] if C.hood else []; zm = float(C.F[..., 2].min()); box([C.F, C.B, *H], -0.040, -0.240); box([C.F, C.B, *H], -0.240, zm / 2 - 0.12); box([C.F, C.B], zm / 2 - 0.12, zm)
    for s in (1, -1): box(C.S[s], -0.300, -2.0)
    ctx.hs(root, {"prop": True, "mass": mass, "mat": "fabric", "collider": "compound", "name": name, "hang": [0, 0, 0], "com": [0, 0, round(zm * 0.52, 3)], "friction": 0.9}); return root
