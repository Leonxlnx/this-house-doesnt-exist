"""Clothes on hangers. kind: shirt, blouse, tee, sweater, cardigan, blazer, coat, denim, dress, maxi, skirt, trousers. mat = cloth, trim = buttons (and rib for knitwear), wood = hanger.
Origin: middle of the rod (rod along Y, radius 15.5 mm), the garment is wide along X and faces -Y. "hang": it hangs on the rod, swings when it is touched, can be taken and hung back (app/src/behaviors/tumble.js).
The drape comes from bedroom/_sim/garments.mjs, the details are sewn on here. room = thickness it needs on the rod: PACK[kind]."""
import math
import numpy as np
import hl
import lighter
from garment_kit import HPS, ROD_R, Cloth, grid_normals, join_at, lattice, line, noise, np_mesh, reseat, shoulder_line, thin, used
META = {"id": "garment", "size": [0.60, 0.06, 0.95], "room": "f2_closet"}
PACK = {"shirt": 0.046, "blouse": 0.050, "tee": 0.040, "sweater": 0.062, "cardigan": 0.062, "blazer": 0.078, "coat": 0.095, "denim": 0.070, "dress": 0.056, "maxi": 0.066, "skirt": 0.058, "trousers": 0.040, "empty": 0.036}
THICK = {"shirt": 0.0006, "blouse": 0.0005, "tee": 0.0009, "sweater": 0.0032, "cardigan": 0.0032, "blazer": 0.0030, "coat": 0.0048, "denim": 0.0014, "dress": 0.0006, "maxi": 0.0006, "skirt": 0.0016}          # cloth, metres
MATS = {"shirt": ("bed_shirt_white", "bed_button_white"), "blouse": ("bed_silk_cream", "bed_pearl"), "tee": ("bed_jersey_white", None), "sweater": ("bed_knit_oat", "bed_rib_oat"), "cardigan": ("bed_knit_moss", "bed_rib_moss"), "blazer": ("bed_wool_navy", "bed_button_horn"), "coat": ("bed_wool_camel", "bed_button_horn"),
        "denim": ("bed_denim_mid", "metal_brass_aged"), "dress": ("bed_crepe_red", "bed_crepe_red"), "maxi": ("bed_floral", "bed_button_white"), "skirt": ("bed_wool_tweed", "bed_button_horn"), "trousers": ("bed_wool_grey", "bed_button_horn"), "empty": (None, None)}

def other_hanger(ctx, how, width=0.436):
    """What else hangs in every closet between the good wooden ones: how = "wire" (from the cleaners, thin and a little bent) or the material of a moulded tube hanger. The shoulders lie on the same line as on the wood."""
    wire = how == "wire"; m = ctx.mat("chrome" if wire else how); r, rk = (0.0012, 0.0012) if wire else (0.0042, 0.0031); hw = width / 2 - r; rh = 0.0215; zc = ROD_R - rh + rk; a = [math.radians(q) for q in np.linspace(205, -90, 18)]
    P = [hl.tube("hook", lighter.path([(rh * math.cos(q), 0, zc + rh * math.sin(q)) for q in a] + [(0, 0, zc - rh - 0.012), (0, 0, -0.081 - r)], 0.0007), rk, mat=m, n=8)]
    x = np.linspace(0.0, hw, 12); z = shoulder_line(x) - r; zb = float(z[-1]) - (0.012 if wire else 0.019); c = 0.006 if wire else 0.0095; sag = 0.004 if wire else 0.0; half = [(float(q), 0, float(w)) for q, w in zip(x, z)] + [(hw + c * 0.6, 0, (float(z[-1]) + zb) / 2 + c * 0.25), (hw - c * 0.4, 0, zb), (hw * 0.45, 0, zb - sag * 0.8)]
    ring = half + [(0, 0, zb - sag)] + [(-q, 0, w) for q, _, w in half[:0:-1]] + [half[0]]; P.append(hl.tube("arms", lighter.path(ring, 0.0005), r, mat=m, n=6 if wire else 8))
    P.append(hl.cyl("twist", 0.0027, 0.024, (0, 0, -0.083), m, None, 0.0006, 8) if wire else hl.cyl("neck", 0.0056, 0.014, (0, 0, -0.092), m, None, 0.0012, 10)); return P

def which_hanger(kind, mat, seed):
    """Heavy things on wood; t-shirts on plastic; shirts, blouses on whatever was free. Always the same for the same piece."""
    q = hl.stable("hanger", kind, mat, seed); return {"tee": ("plastic_white", "plastic_black", "plastic_white")[q % 3], "shirt": ("wire", None, "plastic_white", None, "wire")[q % 5], "blouse": (None, "plastic_black", None)[q % 3], "maxi": ("plastic_white", None)[q % 2]}.get(kind)

def hanger(ctx, wood="oak_furniture", bar=False, clips=False, width=0.436):
    """Shaped wooden hanger with a swivel hook that sits on the rod."""
    w, ch = ctx.mat(wood), ctx.mat("chrome"); P = []; rh = 0.0215; zc = ROD_R - rh + 0.0019; hw = width / 2
    a = [math.radians(q) for q in np.linspace(205, -90, 22)]; pts = [(rh * math.cos(q), 0, zc + rh * math.sin(q)) for q in a] + [(0, 0, zc - rh - 0.012), (0, 0, -0.082)]
    P.append(hl.tube("hook", lighter.path(pts, 0.0007), 0.0019, mat=ch, n=8)); P.append(hl.sphere("tip", 0.0028, pts[0], ch, None, 8)); P.append(hl.cyl("ferrule", 0.0042, 0.006, (0, 0, -0.0805), ch, None, 0.0006, 10))
    if clips: x = np.linspace(-hw * 0.82, hw * 0.82, 15); z = -0.092 - 0.010 * (np.abs(x) / hw) ** 1.5
    else: x = np.linspace(-hw, hw, 27); z = shoulder_line(x) - 0.0095
    k = np.abs(x) / hw; r = 0.0052 + 0.0045 * k ** 2; h = np.where(k > 0.9, 0.0075, 0.0105 - 0.002 * k); V, F, UV, n = [], [], [], 10; acc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
    for i in range(len(x)):
        e = 0.35 if i in (0, len(x) - 1) else 1
        for j in range(n): q = 2 * math.pi * j / n; V.append((x[i], r[i] * e * math.copysign(abs(math.cos(q)) ** 0.8, math.cos(q)), z[i] + h[i] * e * math.copysign(abs(math.sin(q)) ** 0.8, math.sin(q)) - (h[i] - 0.0095 if not clips else 0)))
    stay = lighter.pick(np.swapaxes(np.array(V).reshape(len(x), n, 3), 0, 1), 0.0004, must=(1, len(x) - 2))          # stations along the wood that carry its curve
    for i, i1 in zip(stay[:-1], stay[1:]):
        for j in range(n): q = [(i, j), (i, j + 1), (i1, j + 1), (i1, j)]; F.append([a_ * n + b % n for a_, b in q]); UV += [(b * 0.005, acc[a_]) for a_, b in q]
    F += [list(range(n))[::-1], [(len(x) - 1) * n + j for j in range(n)]]; UV += [(0, 0)] * (2 * n); V, F = used(V, F); o = np_mesh("arms", V, F, UV, w, angle=60); P.append(o)
    if bar: zb = -0.268; P.append(hl.cyl("bar", 0.0052, 2 * hw - 0.030, (-hw + 0.015, 0, zb), w, None, 0.0008, 12, axis="x")); P += [hl.tube("post", [(s * (hw - 0.022), 0, shoulder_line(hw - 0.022) - 0.012), (s * (hw - 0.022), 0, zb)], 0.0030, mat=ch, n=8) for s in (-1, 1)]
    if clips:
        P.append(hl.tube("clipbar", [(-0.185, 0, -0.112), (0.185, 0, -0.112)], 0.0020, mat=ch, n=8)); P += [hl.tube("tie", [(s * 0.03, 0, -0.095), (s * 0.03, 0, -0.112)], 0.0016, mat=ch, n=6) for s in (-1, 1)]
        for s in (-1, 1): P += [hl.box("clip", (0.040, 0.0022, 0.040), (s * 0.150, y * 0.0062, -0.1345), ch, None, 0.0009, 2) for y in (-1, 1)]; P.append(hl.cyl("spring", 0.0036, 0.020, (s * 0.150 - 0.010, 0, -0.117), ch, None, 0.0005, 10, axis="x"))
    return P

# ------------------------------------------------------------------ details in pattern space
def collar(C, mat, stand=0.031, fall=0.040, point=0.052, spread=0.046, f0=0.0, lift=0.0042, back=0.040, side=0.036, closed=True):
    """Turned-down collar: a stand on the neckline and a fall that lies on front, shoulders and back. f0 > 0: starts higher up the neckline (notched collar of a jacket)."""
    p = C.p; L, wn, ws, sd = C.L, p["wn"], p["ws"], p["sd"]; f = C.uF[-1, :, 0]; mid = len(f) // 2; e = int(np.argmin(np.abs(f - wn))); cols = []                 # column = (point on the neckline, outer edge in the pattern)
    zs = lambda x: L - sd * (x - wn) / (ws - wn); zf = C.uF[-1, :, 1]; x0 = np.interp(f0, np.linspace(0, 1, e - mid + 1), f[mid:e + 1]); z0 = float(np.interp(x0, f[mid:e + 1], zf[mid:e + 1])); A = (x0 + spread, z0 - point); S = (wn + side, zs(wn + side)); O = []
    for t in np.linspace(0, 1, 9): x = x0 + (wn - x0) * t; q = t ** 1.15; O.append((C.at(x, float(np.interp(x, f[mid:e + 1], zf[mid:e + 1])) - 0.0005)[0], C.at(A[0] + (S[0] - A[0]) * q, A[1] + (S[1] - A[1]) * q - 0.006 * math.sin(math.pi * t), False, lift)[0], t))
    for t in np.linspace(0, 1, 11)[1:-1]: x = wn * math.cos(math.pi * t); X = S[0] * math.cos(math.pi * t); g = abs(math.sin(math.pi * t)); z = zs(abs(X)) if abs(X) > wn else L - p["nb"] * 0.6; O.append((C.at(x, L - p["nb"] * math.sqrt(max(0, 1 - (abs(x) / wn) ** 2.2)) - 0.0005, True)[0], C.at(X, z - (back - 0.004) * min(1, g * 1.35) ** 1.5, True, lift)[0], 1.0))
    for t in np.linspace(1, 0, 9): x = -(x0 + (wn - x0) * t); q = t ** 1.15; O.append((C.at(x, float(np.interp(-x, f[mid:e + 1], zf[mid:e + 1])) - 0.0005)[0], C.at(-(A[0] + (S[0] - A[0]) * q), A[1] + (S[1] - A[1]) * q - 0.006 * math.sin(math.pi * t), False, lift)[0], t))
    N, E = np.array([o[0] for o in O]), np.array([o[1] for o in O]); fr = np.array([o[2] for o in O]); c = N.mean(0); out = (N - c) * [1, 2.2, 0]; out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9); up = np.array([0, 0, 1.0]); h = (stand * (0.62 + 0.38 * fr))[:, None]
    top = N + up * h + out * 0.0015; rid = N + up * (h + 0.0030) + out * 0.0052; G = [N - up * 0.004 - out * 0.001, N + up * h * 0.5 - out * 0.0002, top, rid]
    for q in (0.22, 0.5, 0.78, 1.0): b = 4 * q * (1 - q); G.append(rid * (1 - q) + E * q + out * 0.004 * b + up * 0.004 * b)
    G = np.array(G); o = lattice("collar", G, mat, False, True, angle=70, both=0.0016, err=0.0012); return [o]

def lapels(C, mat, gorge=0.74, width=0.085, drop=0.012, lift=0.0030, uv=(0, 0)):
    p = C.p; L, nf, wn = C.L, p["nf"], p["wn"]; P = []
    for s in (1, -1): P.append(C.patch("lapel", 0, 0, 0, 0, mat, lambda u, v: lift + 0.0045 * (1 - u) ** 2 * math.sin(math.pi * min(1, v * 0.9 + 0.1)), nx=5, nz=9, warp=lambda u, v, s=s: (s * (wn * gorge * v + 0.001 + u * width * (v ** 0.75) * (1 - 0.10 * v)), L - nf + 0.002 + nf * gorge * v * (1 - 0.0 * u) - u * drop * v), uv=uv))
    return P

def placket(C, mat, w=0.0165, z0=0.004, z1=None, lift=0.0019, x=0.0): return C.patch("placket", x - w, x + w, z0, z1 or C.L - C.p["nf"] - 0.001, mat, lift, nx=2, nz=18, uv=(0.21, 0), swap=False)
def buttons(C, mat, zs, r=0.0056, x=0.0, lift=0.0030): return [C.button(x, z, mat, r, lift=lift) for z in zs]
def label(ctx, C, k, t):
    """Woven label inside the neck, on the back. 42 x 21 mm: its picture is 2 : 1 (it was 52 x 13, the writing was squashed), and it lies on the lining (in sweaters, blazers and coats it was buried under it)."""
    p = C.p; z = C.L - p["nb"] - 0.018; a = [C.at(x, y, True, -max(0.0024, t + 0.0022))[0] for x, y in ((-0.021, z - 0.0105), (0.021, z - 0.0105), (0.021, z + 0.0105), (-0.021, z + 0.0105))]; return np_mesh("label", a, [[0, 1, 2, 3]], [(k / 4 + 0.002, 0), (k / 4 + 0.248, 0), (k / 4 + 0.248, 1), (k / 4 + 0.002, 1)], ctx.mat("bed_labels"))
def flap(C, mat, x0, x1, z, h, lift=0.0028, slope=0.0): return C.patch("flap", 0, 0, 0, 0, mat, lift, nx=4, nz=2, warp=lambda u, v: (x0 + (x1 - x0) * u, z - h * (1 - v) + slope * (u - 0.5)))
def neck_band(C, mat, h=0.020, t=0.0026):
    """Ribbed neckband, doubled."""
    N = C.neck(); n = len(N); c = N.mean(0); o = (N - c) * [1, 2.2, 0]; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); up = np.array([0, 0, 1.0]); inw = -np.array([N[(i + 1) % n] - N[i - 1] for i in range(n)]); inw /= np.linalg.norm(inw, axis=1, keepdims=True); d = np.cross(o, inw); d *= np.where(d[:, 2:] < 0, -1, 1); d[:, 2] = np.abs(d[:, 2]); d = d + up * 0.4; d /= np.linalg.norm(d, axis=1, keepdims=True)
    G = np.array([N - d * 0.004 + o * t, N + d * h * 0.4 + o * t, N + d * h * 0.92 + o * t * 0.8, N + d * h, N + d * h * 0.92 - o * t * 0.6, N + d * h * 0.4 - o * t * 0.4, N - d * 0.004 - o * t * 0.4]); G = np.concatenate([G]); return [lattice("neck", G, mat, True, False, angle=80, err=0.0006)]          # the ribs stand up from the neckline, they ran round it like rings
def v_band(C, mat, w=0.030, lift=0.0030):
    """Button band of a cardigan: up the front, along the V and round the neck."""
    p = C.p; L, nf, wn = C.L, p["nf"], p["wn"]; P = [C.patch("band", -w / 2, w / 2, 0.002, L - nf + 0.004, mat, lift, nx=2, nz=14)]
    for s in (1, -1): P.append(C.patch("band_v", 0, 0, 0, 0, mat, lift, nx=2, nz=10, warp=lambda u, v, s=s: (s * (wn * v + (u - 0.12) * w * 0.98 + 0.0 * v), L - nf * (1 - v) - 0.006 * (1 - v) + (0.0 if v < 1 else 0) - abs(u) * 0.012 * v)))
    N = C.neck(); P += neck_band(C, mat, 0.016, 0.0026); return P

def shirt(ctx, C, m, t, k):
    L = C.L; zb = [0.115 + i * 0.090 for i in range(6) if not (i == 1 and m.name == LOST)] + [L - C.p["nf"] - 0.052]; P = [placket(C, m), *collar(C, m), *buttons(C, t, zb), C.button(0, L - C.p["nf"] + 0.010, t, lift=0.004), C.patch("pocket", 0.050, 0.158, L - 0.335, L - 0.212, m, 0.0026, nx=6, nz=6, uv=(0.4, 0.13)), C.patch("yoke", 0, 0, 0, 0, m, 0.0012, True, 10, 2, lambda u, v: ((u - 0.5) * 2 * 0.205 * (1 - 0.0 * v), L - 0.118 + 0.062 * v))]
    for s in (1, -1): P.append(C.cuff(s, 0.062, 0.0019, m))
    return P + C.hem(m, 0.016, 0.0009)
def denim(ctx, C, m, t, k):
    L = C.L; st = ctx.mat("bed_stitch_tan"); P = [placket(C, m, 0.020, 0.012, lift=0.0030), *collar(C, m, 0.028, point=0.055, spread=0.050, back=0.055, side=0.044, lift=0.0055), *buttons(C, t, [0.030, 0.128, 0.218, 0.308, 0.398, L - C.p["nf"] - 0.022], 0.0082, lift=0.0042), C.patch("waist", -0.2385, 0.2385, 0.002, 0.044, m, 0.0032, nx=20, nz=2), C.patch("waist_b", -0.2385, 0.2385, 0.002, 0.044, m, 0.0032, True, 20, 2)]
    for s in (1, -1):
        P += [C.patch("pocket", 0, 0, 0, 0, m, 0.0020, nx=4, nz=4, warp=lambda u, v, s=s: (s * (0.112 + (u - 0.5) * (0.100 + 0.022 * v)), L - 0.340 + 0.130 * v - 0.012 * (1 - v) * abs(u - 0.5) * 2 + 0.012 * (1 - v))), flap(C, m, s * 0.055, s * 0.170, L - 0.192, 0.050, 0.0044), C.button(s * 0.112, L - 0.226, t, 0.0082, lift=0.0056)]
        P += [C.patch("st", 0, 0, 0, 0, st, 0.0008, nx=1, nz=8, warp=lambda u, v, s=s, q=q: (s * (0.040 + 0.030 * v) + (u - 0.5) * 0.0011 + q, 0.048 + (L - 0.290) * v)) for q in (0.0, 0.0070)]; P.append(C.cuff(s, 0.048, 0.0030, m)); P.append(C.patch("st", s * 0.045, s * 0.212, L - 0.186, L - 0.1849, st, 0.0009, nx=6, nz=1))
    return P
def blouse(ctx, C, m, t, k):
    p = C.p; L, nf, wn = C.L, p["nf"], p["wn"]; P = [placket(C, m, 0.013), *buttons(C, t, [0.10 + 0.088 * i for i in range(5)], 0.0050)]
    for s in (1, -1): P += [C.patch("facing", 0, 0, 0, 0, m, 0.0016, nx=2, nz=9, warp=lambda u, v, s=s: (s * (wn * v + u * 0.017 - 0.001), L - nf * (1 - v) - 0.010 * u - 0.002)), C.cuff(s, 0.045, 0.0018, m), C.button(s * 0.0, L, t) if False else C.cuff(s, 0.004, 0.0022, m)]
    return P + neck_band(C, m, 0.010, 0.0014) + C.hem(m, 0.018, 0.0008)
def tee(ctx, C, m, t, k): return neck_band(C, t or m, 0.018, 0.0018) + C.hem(m, 0.021, 0.0010) + [C.cuff(s, 0.020, 0.0012, m) for s in (1, -1)]
def sweater(ctx, C, m, t, k): return neck_band(C, t, 0.026, 0.0042)
def cardigan(ctx, C, m, t, k):
    b = ctx.mat("bed_button_horn"); P = v_band(C, t, 0.032) + buttons(C, b, [0.034 + 0.088 * i for i in range(5)], 0.0098, lift=0.0048)
    for s in (1, -1): P += [C.patch("pocket", s * 0.075 if s > 0 else -0.195, 0.195 if s > 0 else -0.075, 0.070, 0.190, m, 0.0030, nx=4, nz=4), C.patch("pocket_rib", 0.075 if s > 0 else -0.195, 0.195 if s > 0 else -0.075, 0.190, 0.213, t, 0.0036, nx=4, nz=1)]
    return P
def tailored(ctx, C, m, t, k, long=False):
    p = C.p; L, nf = C.L, p["nf"]; zb = L - nf; f0 = 0.72; P = [C.patch("front", 0, 0, 0, 0, m, lambda u, v: 0.0034 * (1 - u) ** 0.7, nx=5, nz=16, warp=lambda u, v: (-0.020 + 0.075 * u + 0.030 * (1 - v) ** 8 * (1 - u), (0.003 if not long else 0.002) + (zb + 0.012 - 0.003) * v)), *lapels(C, m, 0.72, 0.088 if not long else 0.100, uv=(0.1, 0.05)), *collar(C, m, 0.026, point=0.020, spread=0.060, f0=f0, lift=0.0060, back=0.046, side=0.046)]
    P += buttons(C, t, [zb - 0.012, zb - 0.122] if not long else [zb - 0.015, zb - 0.150, zb - 0.285], 0.0108 if not long else 0.0135, -0.002, 0.0058); y = L * (0.37 if not long else 0.50)
    for s in (1, -1):
        if s > 0 or m.name != TUCKED: P.append(flap(C, m, s * 0.085 if s > 0 else -0.230, 0.230 if s > 0 else -0.085, y, 0.052 if not long else 0.062, 0.0036, s * -0.010)); continue
        P.append(C.patch("welt", 0, 0, 0, 0, m, 0.0022, nx=5, nz=1, warp=lambda u, v: (-0.230 + 0.145 * u, y - 0.005 + 0.007 * v + 0.010 * (u - 0.5))))          # his hand was in it last: the flap stayed inside, one sees the edge of the pocket
    if not long: P.append(C.patch("welt", 0, 0, 0, 0, m, 0.0026, nx=4, nz=1, warp=lambda u, v: (0.085 + 0.100 * u, L - 0.268 + 0.022 * v + 0.014 * u)))
    for s in (1, -1):
        A, B = C.S[s]; G = B; N = grid_normals(G); N *= 1 if N[..., 1].mean() > 0 else -1; j0 = G.shape[0]; col = 1
        P += C.hem(m, 0.034, 0.0016, 0.004) if s > 0 else []
        for q in range(3 if not long else 1): i = j0 - 3 - q; pt = (A[i, 1] + A[i, 2]) / 2; P.append(C.button(0, 0, t, 0.0075 if not long else 0.0100, pos=(pt + np.array([0, -0.0030, 0]), np.array([0, -1.0, 0]))))
    return P
def sheet_on(ctx, C, name, x, z, w, h, mat, turn=0.0, curl=0.004, lift=0.0012, uv=None, staple=None):
    """A stiff scrap (slip, tag) in front of the clothes, w long and h high, its upper left corner at (x, z) of the pattern, then turned by some degrees (90: the writing runs upwards). It is a plane of its own in front of all folds behind it,
    held at its right end, the left end stands off by curl. uv: (u0, v0, u1, v1) of its picture. staple: material of the wire that holds it."""
    o, q = C.at(x, z); d = np.array([0, 0, -1.0]); d = d - q * (d @ q); d /= np.linalg.norm(d); e = np.cross(d, q); e = e if e[0] > 0 else -e; c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn)); e, d = e * c - d * s_, d * c + e * s_; us, vs = np.linspace(0, 1, 6), (0.0, 0.5, 1.0); nu = len(us)
    A = np.array([o + e * (u * w) + d * (v * h) for v in vs for u in us]); high = max(float((C.at(a[0], z - (o[2] - a[2]))[0] - a) @ q) for a in A); A = A + q * (max(high, 0) + lift); A += np.array([q * (curl * (1 - u) ** 2 + 0.0006 * math.sin(5 * u + 2 * v)) for v in vs for u in us])          # high: what stands farthest forward behind it
    U = uv or (0, 0, w, h); T = [(U[0] + (U[2] - U[0]) * u, U[3] + (U[1] - U[3]) * v) for v in vs for u in us]; F = [[(j + 1) * nu + i, (j + 1) * nu + i + 1, j * nu + i + 1, j * nu + i] for j in range(len(vs) - 1) for i in range(nu - 1)]; f = F[0]
    if np.cross(A[f[1]] - A[f[0]], A[f[2]] - A[f[0]]) @ q < 0: F = [k[::-1] for k in F]
    m = len(A); B = [[i + m for i in k[::-1]] for k in F]; P = [np_mesh(name, [*A, *(A - q * 0.0003)], F + B, [T[i % m] for k in F + B for i in k], mat, angle=40)]
    if staple: P.append(hl.tube("staple", [tuple(o + e * (0.93 * w) + d * (v * h) + q * (max(high, 0) + lift + g)) for v, g in ((0.15, -0.0004), (0.18, 0.0005), (0.80, 0.0005), (0.83, -0.0004))], 0.00028, mat=staple, n=4))
    return P
def print_of(cell):
    """Place of a picture on the sheet of the closets (material clo_atlas), for sheet_on()."""
    import json
    with open(f"{hl.ROOT}/assets-src/generated/d_closets/atlas.json", encoding="utf-8") as f: A = json.load(f)
    c, S = A["cells"][cell], A["size"]; return (c["x"] + 1) / S, 1 - (c["y"] + c["h"] - 1) / S, (c["x"] + c["w"] - 1) / S, 1 - (c["y"] + 1) / S
LOST, TUCKED = "bed_shirt_check", "bed_wool_grey"          # his checked shirt lacks the second button from below, the grey blazer has one flap inside
def lived(ctx, C, kind, mat, how):
    """What is on clothes that somebody wears. Always the same for the same piece."""
    L = C.L; P = []
    if kind == "shirt" and how == "wire":          # just back from the cleaners: their slip still hangs at the lowest button, held by a staple
        P += sheet_on(ctx, C, "slip", -0.0094, 0.0877, 0.052, 0.0155, ctx.mat("clo_atlas"), 64 + hl.stable(mat, mod=17), 0.0050, 0.0026, print_of("cleaners"), ctx.mat("chrome"))
    if kind == "shirt" and mat == LOST:            # two ends of thread where the button was
        a, q = C.at(0, 0.205, lift=0.0021); P += [hl.tube("thread", [tuple(a), tuple(a + q * 0.0022 + np.array([x * 0.4, 0, -0.001])), tuple(a + q * 0.0030 + np.array([x, 0, z]))], 0.00022, mat=ctx.mat("bed_button_white"), n=4) for x, z in ((0.0032, -0.0050), (-0.0018, -0.0066))]
    if kind == "cardigan" and mat == "bed_knit_charcoal":          # a used tissue looks out of the left pocket
        n = 9; G = np.array([[C.at(0.112 + 0.050 * u, 0.203 + (0.030 + 0.012 * math.sin(7 * u + 0.6) + 0.006 * math.sin(17 * u)) * v, lift=0.0024 + 0.0030 * v + 0.0040 * v * math.sin(11 * u + 1.0) ** 2)[0] for u in np.linspace(0, 1, n)] for v in (0, 0.35, 0.7, 1.0)]); P.append(lattice("tissue", G, ctx.mat("paper_white"), angle=75, both=0.0004))
    if kind == "tee" and mat == "bed_jersey_olive":          # pulled on in a hurry: the label stands up out of the neck at the back (from behind one reads it upside down, as it is with these)
        c, _ = C.at(0, L - C.p["nb"] - 0.004, True, 0.0); R = ((0.0040, -0.0030, 1.0), (0.0185, -0.0022, 1.0), (0.0290, 0.0016, 0.48), (0.0385, 0.0085, 0.0)); b = [c + np.array((x, y + x * 0.05, z)) for z, y, _ in R for x in (-0.020, 0.020)]; w = [(u, v) for _, _, v in R for u in (0.252, 0.498)]; f = [[2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1] for k in range(3)]
        P.append(np_mesh("label_out", b, f + [q[::-1] for q in f], [w[i] for q in f for i in q] + [(0.258, 0.04)] * 12, ctx.mat("bed_labels"), angle=80))          # 40 mm wide, the picture is 2 : 1; its back is plain
    return P

def coat(ctx, C, m, t, k): return tailored(ctx, C, m, t, k, True)
def dress(ctx, C, m, t, k):
    p = C.p; L, nf, wn = C.L, p["nf"], p["wn"]; zw = 0.78 * (L - p["sd"] - p["ad"]); P = [C.patch("waist", -0.215, 0.215, zw - 0.016, zw + 0.016, m, 0.0018, b, 18, 2, uv=(0.3, 0.2)) for b in (False, True)]
    for s in (1, -1): P.append(C.patch("facing", 0, 0, 0, 0, m, 0.0014, nx=2, nz=8, warp=lambda u, v, s=s: (s * (wn * v + u * 0.012), L - nf * (1 - v) - 0.008 * u - 0.001)))
    return P + neck_band(C, m, 0.006, 0.0012) + C.hem(m, 0.020, 0.0008)
def maxi(ctx, C, m, t, k):
    p = C.p; L = C.L; zw = 0.80 * (L - p["sd"] - p["ad"]); return [placket(C, m, 0.012), *buttons(C, t, [zw - 0.36 + 0.075 * i for i in range(int((L - p["nf"] - zw + 0.34) / 0.075))], 0.0055), *[C.patch("waist", -0.222, 0.222, zw - 0.012, zw + 0.012, m, 0.0016, b, 18, 2, uv=(0.1, 0.3)) for b in (False, True)], *[C.cuff(s, 0.018, 0.0013, m) for s in (1, -1)]] + neck_band(C, m, 0.012, 0.0016) + C.hem(m, 0.022, 0.0009)
def skirt(ctx, C, m, t, k):
    L = C.L; return [C.patch("band", -0.1775, 0.1775, L - 0.036, L - 0.0005, m, 0.0022, b, 14, 2, uv=(0.2, 0.1)) for b in (False, True)] + buttons(C, t, [L - 0.05 - 0.062 * i for i in range(5)], 0.0100, 0.095, 0.0030) + C.hem(m, 0.030, 0.0012)

# last number: share of the 20 000 to 30 000 triangles of the simulated cloth that stays. Six tenths of the first version: a row on a rod is seen from a metre and more, and only edge on
KINDS = dict(shirt=(shirt, {}, 0.105), blouse=(blouse, {}, 0.13), tee=(tee, {}, 0.14), sweater=(sweater, {"hem": 0.055, "cuff": 0.060}, 0.125), cardigan=(cardigan, {"hem": 0.055, "cuff": 0.060}, 0.11), blazer=(tailored, {}, 0.105), coat=(coat, {}, 0.1), denim=(denim, {}, 0.105), dress=(dress, {}, 0.13), maxi=(maxi, {}, 0.12), skirt=(skirt, {}, 0.16))

def trousers(ctx, m, t, seed):
    """Pressed trousers folded over the bar of the hanger: two legs on each other, creases at the edges, waistband on the shorter side."""
    zb = -0.268 + 0.0052; Lf, Lb = 0.520, 0.545; P = []; n = 18; rows = [(-1, z) for z in np.linspace(-Lf, -0.004, 16)] + [(q, 0) for q in np.linspace(-0.8, 0.8, 5)] + [(1, z) for z in np.linspace(-0.004, -Lb, 16)]; acc = 0; last = None
    for leg_, (t0, dx) in enumerate(((0.0030, 0.0), (0.0092, 0.004))):
        G = []; dist = []
        for a, z in rows:
            r = 0.0052 + t0
            if abs(a) == 1: y, zz = a * (r + 0.0035 * min(1, -z / 0.2)), zb - 0.0052 + z
            else: y, zz = math.sin(a * math.pi / 2) * r, zb - 0.0052 + math.cos(a * math.pi / 2) * r
            s = (Lf + z) if a == -1 else (Lf + 0.02 * (a + 1) / 2 * 1.6) if abs(a) < 1 else Lf + 0.03 - z; w = 0.112 - 0.018 * min(1, s / 0.95) + 0.012 * max(0, 1 - s / 0.25); hide = 1 if a == 1 else -1; row = []
            for i in range(n + 1): u = i / n * 2 - 1; q = np.array([[u * 0.6 + seed, s * 4, leg_ * 3]]); row.append((u * w + dx + 0.004 * noise(np.array([[s * 3, leg_, seed]]), 1, 2)[0], y + math.copysign(1, a or 1) * (0.0016 * (1 - u ** 6) + 0.0022 * noise(q, 1.6, 5)[0] * min(1, abs(z) / 0.1)), zz))
            G.append(row); dist.append(s)
        G = np.array(G); P.append(lattice(f"leg{leg_}", G, m, False, False, (leg_ * 0.31, seed * 0.17), 70, both=0.0026, err=0.0007))
    fr = P[1]; V = lambda u, z, l: (u, -(0.0052 + 0.0092 + 0.0035 + 0.0032 + l), zb - 0.0052 + z)
    b = [V(-0.122, -Lf - 0.001, 0), V(0.128, -Lf - 0.001, 0), V(0.127, -Lf + 0.036, 0), V(-0.121, -Lf + 0.036, 0)]; o = np_mesh("band", [*b, *[(x, y + 0.004, z) for x, y, z in b]], [[0, 1, 2, 3], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7], [4, 5, 1, 0]], [(0, 0), (0.25, 0), (0.25, 0.037), (0, 0.037)] * 5, m, angle=40); P.append(o)
    for x in (-0.055, 0.065): P.append(hl.box("loop", (0.009, 0.0016, 0.044), (x, V(0, 0, 0.0008)[1], zb - 0.0052 - Lf + 0.018), m, None, 0.0005, 1))
    return P

def build(ctx, seed=0, kind="shirt", mat=None, trim=None, wood="oak_furniture", lining="bed_satin", keep=1.0):
    root = ctx.root("garment"); a, b = MATS[kind]; m = ctx.mat(mat or a) if (mat or a) else None; t = ctx.mat(trim or b) if (trim or b) else None; wide = {"maxi": 0.376, "dress": 0.402, "blouse": 0.396}.get(kind, 0.436); how = which_hanger(kind, mat or a, seed) if wood == "oak_furniture" else None; hung = how; H = other_hanger(ctx, how, wide) if how else hanger(ctx, wood, kind == "trousers", kind == "skirt", wide)          # a dress is narrow in the shoulders: the wide hanger stood 26 mm out of the sleeves of the maxi; the sleeveless one shows 2 cm of wood, as they do
    if kind == "empty": o = join_at(H, "garment_hanger", root); ctx.col(root, (0.42, 0.016, 0.05), (0, 0, -0.115)); ctx.col(root, (0.016, 0.006, 0.070), (0, 0, -0.056)); ctx.hs(root, {"prop": True, "mass": 0.12, "mat": "wood", "collider": "compound", "hang": [0, 0, ROD_R], "name": "hanger"}); return root
    if kind == "trousers": P = trousers(ctx, m, t, seed % 7); L, W, top, D = 0.545, 0.235, -0.255, 0.034
    else:
        fn, bands, k = KINDS[kind]; C = Cloth(kind, f"{mat or a} {seed}", THICK[kind]); rib = t if bands else m; ln = {"blazer": 2, "coat": 2}.get(kind); mats = [m, rib] + ([ctx.mat(lining)] if ln else []); how = dict(lining=ln, t=THICK[kind], hem=0.03 if kind not in ("dress", "maxi", "skirt") else 0.05, uv_off=((seed * 0.137) % 1, (seed * 0.071) % 1)); body = C.shell("body", mats, bands, skin=True, **how); V0, F0 = [tuple(v.co) for v in body.data.vertices], [list(p.vertices) for p in body.data.polygons]; thin(body, k * keep)          # only the outside is thinned: line() lays the inside under it afterwards
        D_ = fn(ctx, C, m, t, seed) + lived(ctx, C, kind, mat or a, hung); P = [body, *[o for o in D_ if o is not None]]
        if kind != "skirt" and not any(o is not None and o.name.startswith("label_out") for o in D_): P.append(label(ctx, C, seed % 4, THICK[kind]))
        reseat(P[1:], V0, F0, body); line(C, body, bands, **how)
        L, W, top, D = C.L, 2 * float(np.abs(C.F[..., 0]).max()), HPS, PACK[kind] * 0.8
    g = join_at(P, "garment_cloth", root); h = join_at(H, "garment_hanger", root)
    ctx.col(root, (W * 0.92, D, L - 0.03), (0, 0, top - 0.02 - (L - 0.03) / 2)); ctx.hs(root, {"prop": True, "mass": {"coat": 1.7, "blazer": 1.0, "denim": 1.0}.get(kind, 0.45), "mat": "fabric", "collider": "compound", "hang": [0, 0, ROD_R], "name": {"tee": "t-shirt", "maxi": "summer dress", "denim": "denim jacket"}.get(kind, kind)}); return root
