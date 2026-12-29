"""Clothes of the grown-ups where they were dropped today (cook/lanes/D/life_bedrooms.md). The fall was solved once by cook/lanes/D/life_bedrooms/cloth.mjs on the very furniture they lie on, so each one belongs to ONE place:
kind = jeans (over the bench of the primary bed), shirt (work shirt over its end), dress (across the king bed), belt (tie belt of the dress, beside it), iron (two shirts that wait for the iron, over the closet ottoman and the sweater on it). Put them at AT[kind] in the frame of that furniture, same turn as the furniture.
kind = tie (on any floor, 0.62 x 0.42 m, origin middle). Origin of all: on the support, so nothing of the body that carries lies below z = 0; sleeves and legs hang lower."""
import math
import numpy as np
import hl
from garment_small_home_common import *
META = {"id": "lb_cloth", "size": [0.45, 0.60, 0.11], "room": "f2_primary"}
# support in the frame of the furniture: seat of bench_bed 0.4645 (its collider), upper side of the duvet 0.650, seat of the ottoman 0.4325
AT = {"jeans": (-0.110, 0.000, 0.4645), "shirt": (0.560, 0.000, 0.4645), "dress": (-0.140, -0.420, 0.6500), "belt": (0.520, -0.600, 0.6500), "iron": (0.0, 0.0, 0.4325)}
TRIS = {"jeans": 2200, "shirt": 2300, "dress": 2300, "iron": 3000}

class Skin:
    """The flat pattern of a dropped garment: p(x, y, side) says where a point of the pattern has come to lie and where its outer side looks. Pattern: x across, y = 0 the collar or the waist, side 1 the front, -1 the back."""
    def __init__(self, d, piece=0):
        self.V = d["co"]; F = d["lv"].reshape(-1, 4)[d["tag"] == piece]; R = d["rest"].copy(); R[:, 0] -= 10 * piece; self.F, self.R = F, R; a, b, c, e = (self.V[F[:, i]] for i in range(4)); n = np.cross(c - a, e - b); N = np.zeros_like(self.V)
        for i in range(4): np.add.at(N, F[:, i], n)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); self.z = R[F][:, :, 2].mean(1); self.A = R[F][:, :, :2]
    def p(self, x, y, side=1):
        k = np.flatnonzero((self.z > 0) == (side > 0)); A = self.A[k]; q = np.array([x, y]); lo, hi = A.min(1) - 1e-6, A.max(1) + 1e-6
        for j in np.flatnonzero(((q >= lo) & (q <= hi)).all(1)):
            for t in ((0, 1, 2), (0, 2, 3)):
                a, b, c = (A[j, i] for i in t); M = np.array([b - a, c - a]).T; det = np.linalg.det(M)
                if abs(det) < 1e-12: continue
                u, v = np.linalg.solve(M, q - a)
                if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0002: f = self.F[k[j]]; w = np.array([1 - u - v, u, v]); f = f[list(t)]; n = w @ self.N[f]; return w @ self.V[f], n / max(np.linalg.norm(n), 1e-9)
        f = self.F[k]; c = A.mean(1); j = int(np.argmin(((c - q) ** 2).sum(1))); i = int(np.argmin(((A[j] - q) ** 2).sum(1))); v = f[j, i]; return self.V[v], self.N[v]          # beside the pattern: the nearest corner of its edge
    def patch(self, mat, fn, nu, nv, side=1, lift=0.0012, t=0.0012, name="patch"):
        """Cloth sewn on: fn(u, v) -> x, y of the pattern, u and v from 0 to 1. lift = how far its middle stands off the outer side of the garment."""
        G, U = [], []
        for v in np.linspace(0, 1, nv + 1):
            row, ur = [], []
            for u in np.linspace(0, 1, nu + 1): x, y = fn(u, v); P, n = self.p(x, y, side); row.append(P + n * lift); ur.append((x + 0.37, y + 0.11))
            G.append(row); U.append(ur)
        return sheet(name, np.array(G), mat, t=t, uv=np.array(U), angle=70)
    def seam(self, mat, pts, side=1, r=0.0006, lift=0.0004, step=0.015):
        """Thread or piping along points of the pattern."""
        Q = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, round(math.hypot(bx - ax, by - ay) / step)); Q += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
        out = []
        for x, y in [*Q, pts[-1]]: P, n = self.p(x, y, side); out.append(tuple(P + n * lift))
        return hl.tube("seam", out, r, mat=mat, n=4)
    def button(self, mat, x, y, side=1, r=0.0056, h=0.0020, lift=0.0018):
        P, n = self.p(x, y, side); o = hl.lathe("button", [(0, h * 0.72), (r * 0.62, h * 0.66), (r * 0.80, h), (r, h * 0.72), (r, h * 0.18), (r * 0.8, 0)], mat=mat, n=12); o.data.transform(Matrix.Translation(Vector(P + n * lift)) @ Vector((0, 0, 1)).rotation_difference(Vector(n)).to_matrix().to_4x4()); return o

def _data(name):
    import base64, json
    with open(os.path.join(DATA, f"lb_{name}.json")) as f: raw = json.load(f)
    d = shape(f"lb_{name}"); d["rest"] = np.frombuffer(base64.b64decode(raw["rest"]), np.float32).reshape(-1, 3).astype(float); d["belt"] = raw.get("belt"); return d

def _finish(k, root, kind, P, mass, name, boxes, com=None):
    """Everything into the frame of AT, boxes = colliders ((w, d, h), (x, y, z)) in the frame of the furniture."""
    a = Vector(AT[kind]); o = join_at(P, name.replace(" ", "_"), root); o.data.transform(Matrix.Translation(-a)); o.data.update(); k.cols(root, *[(s, tuple(c[i] - a[i] for i in range(3))) for s, c in boxes]); k.ctx.hs(root, {"prop": True, "mass": mass, "mat": "fabric", "collider": "compound", "friction": 1.1, "name": name, **({"com": [round(com[i] - a[i], 4) for i in range(3)]} if com else {})}); return root

def _shirt(k, d, piece, S, cloth_, button, W, SL, AH, CU, down, neck, L, pocket=True, front=0.044):
    """Sewn on: placket with its buttons, collar, cuffs, breast pocket. The numbers are those of the pattern in cloth.mjs."""
    P = [S.patch(cloth_, lambda u, v: ((u - 0.5) * 0.033, -neck[1] - 0.006 - v * (L - neck[1] - 0.014)), 1, 26, name="placket")]; NX, ND, NB = neck
    P += [S.button(button, 0, -neck[1] - 0.022 - 0.088 * i) for i in range(7)]
    for s in (-1, 1):                                  # collar: lies on the front from the shoulder to its point
        def leaf(u, v, s=s): a = u * math.pi / 2; ix, iy = NX * math.cos(a), -ND * math.sin(a); ox, oy = (NX + front) * (1 - u) + 0.056 * u, -0.006 - (ND + 0.050) * u ** 1.15; return s * (ix + (ox - ix) * v), iy + (oy - iy) * v
        P.append(S.patch(cloth_, leaf, 7, 3, lift=0.0038, t=0.0022, name="collar"))
        q = math.radians(down); c = np.array([W * 0.4875, -0.040 - AH / 2]); dr = np.array([math.cos(q), -math.sin(q)]); up = np.array([math.sin(q), math.cos(q)])
        for side in (1, -1):
            def cuff(u, v, s=s): e = SL - 0.060 + 0.058 * v; w = AH + (CU - AH) * e / SL; p = c + dr * e + up * (u - 0.5) * w * 0.985; return s * p[0], p[1]
            P.append(S.patch(cloth_, cuff, 6, 3, side, lift=0.0013, t=0.0018, name="cuff"))
        e = SL - 0.030; w = AH + (CU - AH) * e / SL; p = c + dr * e - up * 0.34 * w; P.append(S.button(button, s * p[0], p[1], -1, r=0.0052, lift=0.0026))
    P.append(S.patch(cloth_, lambda u, v: ((2 * u - 1) * NX, -NB * (1 - (2 * u - 1) ** 2) - 0.002 - 0.036 * v), 9, 2, -1, lift=0.0032, t=0.0022, name="collar_back")); P.append(S.patch(k.m("bed_labels"), lambda u, v: ((u - 0.5) * 0.034, -NB - 0.012 - 0.018 * v), 2, 1, -1, lift=-0.0016, t=0.0005, name="label"))
    if pocket: P += [S.patch(cloth_, lambda u, v: (0.062 + 0.105 * u, -0.190 - 0.118 * v - 0.014 * v * (1 - abs(2 * u - 1))), 5, 5, lift=0.0012, t=0.0010, name="pocket"), S.seam(cloth_, [(0.062, -0.206), (0.167, -0.206)], lift=0.0024)]
    return P

def jeans(ctx, k, root, cloth_="bed_denim_mid", **_):
    d = _data("jeans"); S = Skin(d); m, th, br = k.m(cloth_), k.m("bed_stitch_tan"), k.m("metal_brass_aged"); P = [cloth(d, "jeans", m, TRIS["jeans"], 0.0013)]
    for side in (1, -1):
        P.append(S.patch(m, lambda u, v: ((2 * u - 1) * 0.2215, -0.040 + 0.040 * v), 22, 2, side, lift=0.0014, t=0.0020, name="waistband")); P.append(S.seam(th, [(-0.222, -0.0385), (0.222, -0.0385)], side, r=0.0005, lift=0.0026))
        for x in ((-0.120, 0.120) if side > 0 else (-0.150, 0.0, 0.150)): P.append(S.patch(m, lambda u, v, x=x: (x + (u - 0.5) * 0.013, -0.050 + 0.049 * v), 1, 4, side, lift=0.0038, t=0.0016, name="loop"))
    for s in (-1, 1):
        def pocket(u, v, s=s): return s * (0.035 + 0.148 * u - 0.006 * v * (2 * u - 1)), -0.098 - 0.142 * v - 0.026 * v * (1 - abs(2 * u - 1))
        P.append(S.patch(m, pocket, 6, 6, -1, lift=0.0014, t=0.0014, name="pocket")); P.append(S.seam(th, [pocket(0.03, 0.02), pocket(0.03, 0.97), pocket(0.5, 0.97), pocket(0.97, 0.97), pocket(0.97, 0.02)], -1, r=0.0005, lift=0.0023)); P.append(S.seam(th, [pocket(0.03, 0.12), pocket(0.97, 0.12)], -1, r=0.0005, lift=0.0023))
        P.append(S.seam(th, [(s * 0.118, -0.041), (s * 0.124, -0.075), (s * 0.150, -0.103), (s * 0.190, -0.118), (s * 0.255, -0.122)], 1, r=0.0008, lift=0.0006, step=0.012))          # front pocket
        for side in (1, -1): P.append(S.seam(th, [(s * 0.049, -1.086), (s * 0.150, -1.086), (s * 0.251, -1.086)], side, r=0.0005))                                                   # hem
    P.append(S.seam(th, [(0.0, -0.041), (0.0, -0.215)], 1, r=0.0007)); P.append(S.seam(th, [(0.034, -0.041), (0.034, -0.140), (0.024, -0.172), (0.004, -0.190)], 1, r=0.0005, step=0.010)); P.append(S.button(br, 0.004, -0.020, 1, r=0.0085, h=0.0036, lift=0.0024))
    P.append(S.patch(k.m("bed_leather_brown"), lambda u, v: (-0.112 + 0.062 * u, -0.044 + 0.040 * v), 4, 2, -1, lift=0.0032, t=0.0014, name="patch_leather"))
    V = d["co"]; on, front = V[(V[:, 2] > 0.44) & (V[:, 1] > -0.20)], V[(V[:, 1] < -0.225) & (V[:, 2] < 0.42)]; x0, x1 = np.percentile(on[:, 0], [6, 94]); a, b = np.percentile(front[:, 0], [6, 94]); x0 = max(x0, -0.160)          # the throw beside it keeps its own room
    return _finish(k, root, "jeans", P, 0.72, "jeans", [((x1 - x0, 0.400, 0.036), ((x0 + x1) / 2, 0.010, 0.4645 + 0.0185)), ((b - a, 0.026, 0.380), ((a + b) / 2, -0.247, 0.245))], com=(float((x0 + x1) / 2), 0.02, 0.470))

def shirt(ctx, k, root, cloth_="bed_shirt_check", **_):
    d = _data("shirt"); S = Skin(d); m = k.m(cloth_); P = [cloth(d, "shirt", m, TRIS["shirt"], 0.0008), *_shirt(k, d, 0, S, m, k.m("bed_button_white"), 0.57, 0.60, 0.225, 0.115, 58, (0.080, 0.075, 0.020), 0.75)]
    V = d["co"]; end = V[(V[:, 0] > 0.722) & (V[:, 2] < 0.42)]; a, b = np.percentile(end[:, 1], [6, 94]); h = 0.44 - float(end[:, 2].min()) - 0.03
    return _finish(k, root, "shirt", P, 0.29, "shirt", [((0.235, 0.400, 0.022), (0.582, 0.004, 0.4645 + 0.0115)), ((0.016, b - a, h), (0.734, (a + b) / 2, 0.44 - h / 2))], com=(0.60, 0.0, 0.466))

def dress(ctx, k, root, cloth_="bed_linen_rust", **_):
    d = _data("dress"); S = Skin(d); m, bt = k.m(cloth_), k.m("bed_button_horn"); P = [cloth(d, "dress", m, TRIS["dress"], 0.0010)]; NX, ND = 0.088, 0.170
    P.append(S.patch(m, lambda u, v: ((u - 0.5) * 0.030, -ND - 0.004 - v * (1.112 - ND)), 1, 34, name="placket")); P += [S.button(bt, 0, -ND - 0.020 - 0.098 * i, r=0.0065) for i in range(9)]
    for s in (-1, 1): P.append(S.patch(m, lambda u, v, s=s: (s * (NX * (1 - v) + 0.0015 + 0.013 * u), -ND * v - 0.002), 1, 9, lift=0.0012, t=0.0014, name="binding"))
    for side in (1, -1): P.append(S.seam(m, [(-0.206, -0.420), (0.206, -0.420)], side, r=0.0012)); P.append(S.seam(m, [(-0.350, -1.090), (0.0, -1.090), (0.350, -1.090)], side, r=0.0007))
    V = d["co"]; H = hl.load_asset("bedroom/bed_made").heights("king", True); B = []
    for y0, y1, z in H:                                # one plate per strip of the duvet collider, as wide as the dress lies there
        q = V[(V[:, 1] > y0) & (V[:, 1] < y1)]
        if len(q) < 60: continue
        x0, x1 = np.percentile(q[:, 0], [8, 92]); a, b = max(y0, float(np.percentile(q[:, 1], 4))) + 0.004, min(y1, float(np.percentile(q[:, 1], 96))) - 0.004
        if b - a > 0.05: B.append(((x1 - x0, b - a, 0.018), ((x0 + x1) / 2, (a + b) / 2, z + 0.0005 + 0.009)))
    return _finish(k, root, "dress", P, 0.34, "dress", B)

def strap(name, path, w, t, mat, tilt=0.5, most=0.5, points=0.0, seed=0):
    """A band that was dropped: path [(x, y, z of the support)], w = width or one per point. Where it curves it cannot lie flat, there it stands up on its outer edge. points = length of the pointed ends."""
    p = np.array(hl.catmull([tuple(q) for q in path], 5), float); W = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w) if isinstance(w, (list, tuple)) else np.full(len(p), float(w)); T = np.gradient(p, axis=0); T[:, 2] = 0; T /= np.linalg.norm(T, axis=1, keepdims=True); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    a = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = np.gradient(a, s); K = np.convolve(np.pad(K, 3, mode="edge"), np.ones(7) / 7, "valid"); q = np.clip(K * W * tilt, -most, most) + 0.05 * np.sin(s * 23 + seed); S = np.stack([-T[:, 1], T[:, 0], 0 * s], 1)          # left of the way; in a left turn the right edge is the longer one and rises
    if points: e = np.minimum(np.minimum(s, s[-1] - s) / points, 1); W = W * np.maximum(e, 0.03)
    up = np.array([0, 0, 1.0]); D = S * np.cos(q)[:, None] - up * np.sin(q)[:, None]; mid = p + up * (np.abs(np.sin(q)) * W / 2 + t / 2)[:, None]; bow = -np.stack([0 * s, 0 * s, 0.10 * np.abs(q) * W], 1)          # the middle sags a little
    G = np.stack([mid - D * W[:, None] / 2, mid + bow, mid + D * W[:, None] / 2], 1); U = np.stack([np.stack([-W / 2, s], 1), np.stack([0 * s, s], 1), np.stack([W / 2, s], 1)], 1); return sheet(name, G, mat, t=t, uv=U + 0.4, angle=50)

def belt(ctx, k, root, cloth_="bed_linen_rust", **_):
    p = np.array(_data("dress")["belt"], float); o = strap("belt", p, 0.034, 0.0024, k.m(cloth_), tilt=0.7, most=0.42, points=0.030, seed=3); H = hl.load_asset("bedroom/bed_made").heights("king", True); B = []
    for y0, y1, z in H:
        q = p[(p[:, 1] >= y0) & (p[:, 1] < y1)]
        if len(q) > 3: a, b = q.min(0), q.max(0); B.append(((b[0] - a[0] + 0.02, max(0.03, b[1] - a[1]), 0.005), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.0005 + 0.0025)))
    return _finish(k, root, "belt", [o], 0.045, "belt of the dress", B)

def iron(ctx, k, root, cloths=("bed_shirt_stripe", "bed_shirt_pink"), **_):
    d = _data("iron"); ms = [k.m(c) for c in cloths]; P = [cloth(d, "ironing", ms, TRIS["iron"], 0.0008)]; w = k.m("bed_button_white")
    P += _shirt(k, d, 0, Skin(d, 0), ms[0], w, 0.56, 0.59, 0.22, 0.11, 60, (0.080, 0.075, 0.020), 0.74); P += _shirt(k, d, 1, Skin(d, 1), ms[1], w, 0.47, 0.53, 0.19, 0.095, 62, (0.085, 0.100, 0.020), 0.60, pocket=False)
    V = d["co"]; B = [((0.235, 0.295, 0.016), (-0.0342, -0.0116, 0.4325 + 0.0463 + 0.008))]; ang = np.degrees(np.arctan2(V[:, 1], V[:, 0])); low = (V[:, 2] < 0.38) & (np.hypot(V[:, 0], V[:, 1]) > 0.29)          # one plate on the sweater, boards outside the ottoman for what hangs down
    for c in range(-180, 180, 60):
        q = V[low & (np.abs((ang - c + 180) % 360 - 180) < 30)]
        if len(q) < 90: continue
        u = np.array([math.cos(RAD(c)), math.sin(RAD(c))]); n = np.array([-u[1], u[0]]); s0, s1 = np.percentile(q[:, :2] @ n, [8, 92]); z0 = max(0.02, float(q[:, 2].min())); m = u * 0.322 + n * (s0 + s1) / 2; B.append((((0.018, max(0.05, s1 - s0), 0.40 - z0), (float(m[0]), float(m[1]), (0.40 + z0) / 2)), (0, 0, c)))
    a = Vector(AT["iron"]); o = join_at(P, "ironing", root); o.data.transform(Matrix.Translation(-a)); o.data.update()
    for b in B: (s, c), r = (b if isinstance(b[0][0], tuple) else (b, (0, 0, 0))); ctx.col(root, s, tuple(c[i] - a[i] for i in range(3)), r)
    ctx.hs(root, {"prop": True, "mass": 0.44, "mat": "fabric", "collider": "compound", "friction": 1.1, "com": [0, 0, 0.02], "name": "shirts to be ironed"}); return root

TIE = [(-0.30, 0.10), (-0.21, 0.135), (-0.10, 0.10), (0.0, 0.02), (0.10, -0.08), (0.20, -0.14), (0.285, -0.095), (0.285, 0.0), (0.20, 0.055), (0.09, 0.045), (-0.02, -0.03), (-0.13, -0.115), (-0.22, -0.155), (-0.30, -0.165)]          # 1.42 m along the way: dropped in one loop, the narrow end crosses over the wide one
def tie(ctx, k, root, cloth_="bed_silk_ink", **_):
    p = np.array(TIE); z = [0.0006 + 0.0125 * math.exp(-((i - 9.6) / 0.75) ** 2) for i in range(len(p))]; q = [(x, y, h) for (x, y), h in zip(p, z)]; W = [0.086, 0.084, 0.078, 0.068, 0.056, 0.046, 0.038, 0.036, 0.036, 0.037, 0.039, 0.042, 0.045, 0.047]
    o = strap("tie", q, W, 0.0034, k.m(cloth_), tilt=0.5, most=0.26, points=0.040, seed=1); join_at([o], "tie", root); c = coords(o); lo = c[:, 2].min(); o.data.transform(Matrix.Translation((0, 0, GAP - lo))); o.data.update()
    [ctx.col(root, (w, d, 0.0055), (x, y, 0.0033), (0, 0, r)) for w, d, x, y, r in ((0.250, 0.070, -0.185, 0.105, -14), (0.290, 0.055, 0.075, -0.045, -40), (0.300, 0.040, -0.160, -0.120, 24), (0.150, 0.130, 0.220, -0.030, 0))]; ctx.hs(root, {"prop": True, "mass": 0.055, "mat": "fabric", "collider": "compound", "friction": 0.9, "name": "tie"}); return root

KINDS = {"jeans": jeans, "shirt": shirt, "dress": dress, "belt": belt, "iron": iron, "tie": tie}
def build(ctx, seed=0, kind="jeans", **p):
    p = {("cloth_" if q == "mat" else q): v for q, v in p.items()}; return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("lb_" + kind), **p)
