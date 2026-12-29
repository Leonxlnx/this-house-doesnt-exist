"""Hand-woven wool rug, lying on the floor. kind: living (2.74 x 3.66 m, lattice field, border), foyer (flat vintage rug), dining (plain loops).
Real thickness, slightly wavy, the pile rolls over the edge down to a corded selvedge, knotted fringe on the two short ends. The field of the living room
rug is woven in bands from slightly different dye lots (abrash)."""
import math, random
import numpy as np
import hl
from living_common import noise, np_mesh
META = {"id": "rug", "size": [2.74, 3.80, 0.012], "room": "f1_living"}
KIND = {"living": dict(size=(2.74, 3.66), t=0.013, field="liv_rug_field", border="liv_rug_border", bw=0.28, tile=0.8, fringe=0.062, gap=0.0164, lots=("liv_rug_field", "liv_rug_field_b", "liv_rug_field_c")),
        "dining": dict(size=(2.44, 3.35), t=0.009, field="liv_rug_plain", border=None, bw=0.0, tile=0.4, fringe=0.0, gap=0.0145),
        "foyer": dict(size=(1.50, 2.25), t=0.006, field="liv_rug_foyer", border="liv_rug_foyer_border", bw=0.20, tile=0.75, fringe=0.045, gap=0.0160)}

def _panel(name, X, Y, z, uv, mat, lot=None):
    """lot: number of the material for every row of the grid."""
    nx, ny = len(X), len(Y); gx, gy = np.meshgrid(X, Y); x, y = gx.ravel(), gy.ravel(); F, UV = [], []
    for j in range(ny - 1):
        for i in range(nx - 1):
            f = [j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i]; F.append(f); UV += [uv(x[k], y[k]) for k in f]
    return np_mesh(name, np.stack([x, y, z(x, y)], 1), F, UV, mat, normals=False, mat_index=None if lot is None else [lot[j] for j in range(ny - 1) for _ in range(nx - 1)])

def _bands(hh, r):
    """Rows of the field: dye lots change every 0.12 to 0.6 m, always on a weft line."""
    Y, lot, y, k = [-hh], [], -hh, 0
    while y < hh - 1e-6:
        end = y + r.uniform(0.12, 0.60); end = hh if end > hh - 0.12 else end; n = max(1, round((end - y) / 0.20)); Y += [y + (end - y) * (i + 1) / n for i in range(n)]; lot += [k] * n; y = end; k = r.choice([q for q in (0, 0, 1, 2) if q != k])
    return np.array(Y), lot

def _border(name, side, hw, hh, bw, z, mat):
    """One of four mitred strips. u runs along the edge, v from the outer edge inwards."""
    L, off = (hw, hh) if side % 2 == 0 else (hh, hw); n = max(2, int(2 * L / 0.18)); rows = 2; V, F, uv, UV = [], [], [], []
    for j in range(rows + 1):
        q = j / rows * bw; a = L - q
        for i in range(n + 1): u = -a + 2 * a * i / n; V.append({0: (u, -off + q), 1: (off - q, u), 2: (-u, off - q), 3: (-off + q, -u)}[side]); uv.append((u, bw - q))
    V = np.array(V, float); V = np.stack([V[:, 0], V[:, 1], z(V[:, 0], V[:, 1])], 1)
    for j in range(rows):
        for i in range(n): f = [j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i]; F.append(f); UV += [uv[c] for c in f]
    return np_mesh(name, V, F, UV, mat, normals=False)

def _binding(hw, hh, z, mat, e=0.0045, over=0.0):
    """The edge, down to the floor. mat = yarn: a whipped lip. over = depth of the border pattern: the pile itself rolls over the edge."""
    loop = []; c = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    for a, b in zip(c, c[1:] + c[:1]): n = max(2, int(math.dist(a, b) / 0.18)); loop += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    L = np.array(loop); top = z(L[:, 0], L[:, 1]); n = len(L); out = np.stack([np.sign(L[:, 0]) * (np.abs(L[:, 0]) > hw - 1e-6), np.sign(L[:, 1]) * (np.abs(L[:, 1]) > hh - 1e-6)], 1); V, F, UV = [], [], []
    rings = [(0.0, top), (e * 0.55, top - 0.0008), (e * 0.95, top * 0.62), (e * 0.8, top * 0.2), (e * 0.3, top * 0 + 0.0006)]; tv = [j * 0.004 for j in range(5)]
    if over: puff = 0.0011 * noise(np.stack([L[:, 0], L[:, 1], top * 0], 1), 24, 9); rings = [(0.0, top), (0.0042, top - 0.0008 + puff), (0.0078, top * 0.74 + puff), (0.0086, top * 0.42), (0.0062, top * 0.16)]; tv = [over, over + 0.0044, over + 0.0088, over + 0.0132, over + 0.0170]
    acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(L, -1, 0) - L, axis=1))])
    for d, zz in rings: V += [(x + ox * d, y + oy * d, q) for (x, y), (ox, oy), q in zip(L, out, zz)]
    for j in range(len(rings) - 1):
        for i in range(n): k = (i + 1) % n; F.append([(j + 1) * n + i, (j + 1) * n + k, j * n + k, j * n + i]); UV += [(acc[i], tv[j + 1]), (acc[i + 1], tv[j + 1]), (acc[i + 1], tv[j]), (acc[i], tv[j])]
    return np_mesh("binding", np.array(V), F, UV, mat, normals=False)

def _selvedge(hw, hh, mat):
    """Two wool cords along the long sides, half hidden under the pile."""
    return [hl.tube("selvedge", [(s * (hw + q), -hh + 2 * hh * i / 14, 0.0030) for i in range(15)], 0.0030, mat=mat, n=5) for s in (-1, 1) for q in (0.0065, 0.0115)]

def _fringe(w, hh, t, length, gap, mat, r):
    """Knotted tassels: cord, knot, twisted end that frays into two plies. Each lies a little differently. Three-sided, ridge up, the two plies as flat ribbons: 22 triangles."""
    V, F, UV = [], [], []
    def strand(P, R, k):
        b = len(V); up = np.array([0, 0, 1.0])
        for i, (p, rr) in enumerate(zip(P, R)):
            T = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; T = T / np.linalg.norm(T); S = np.cross(T, up); S /= max(np.linalg.norm(S), 1e-6); N = np.cross(S, T)
            for q in range(k): a = 2 * math.pi * (q + 0.25 * k) / k; V.append(p + S * math.cos(a) * rr + N * math.sin(a) * rr * 0.8)
        for i in range(len(P) - 1):
            for q in range(k): c = (q + 1) % k; F.append([b + (i + 1) * k + q, b + (i + 1) * k + c, b + i * k + c, b + i * k + q]); UV.extend([(q * 0.002, i * 0.01 + 0.01), (q * 0.002 + 0.002, i * 0.01 + 0.01), (q * 0.002 + 0.002, i * 0.01), (q * 0.002, i * 0.01)])
    n = int(w / gap)
    for end in (-1, 1):
        for i in range(n):
            x = -w / 2 + (i + 0.5) * w / n + r.uniform(-0.001, 0.001); lean = r.gauss(0, 0.14) + 0.10 * math.sin(i * 0.11 + end); fl = length * r.uniform(0.86, 1.10); bend = r.gauss(0, 0.25)
            d = np.array([math.sin(lean), end * math.cos(lean), 0]); s = np.array([d[1], -d[0], 0]); o = np.array([x, end * (hh + 0.002), 0.0]); q = lambda a, z: o + d * a * fl + s * bend * a * a * fl * 0.6 + np.array([0, 0, z])
            strand([q(0, t * 0.45), q(0.17, 0.0046), q(0.29, 0.0034), q(0.84, 0.0027)], [0.0029, 0.0052, 0.0036, 0.0031], 3)
            for g in (-1, 1):
                a = r.uniform(0.96, 1.10); sp = g * 0.0030 + r.uniform(-0.0016, 0.0016); b = len(V); m0, m1 = q(0.80, 0.0036), q(a, 0.0014) + s * sp * 1.6; V.extend([m0 - s * 0.0021, m0 + s * 0.0021, m1 + s * 0.0010, m1 - s * 0.0010])
                f = [b, b + 1, b + 2, b + 3]; f = f if float(np.cross(V[b + 1] - V[b], V[b + 2] - V[b])[2]) > 0 else f[::-1]; F.append(f); UV.extend((V[k][0], V[k][1]) for k in f)
    return np_mesh("fringe", np.array(V), F, UV, mat, normals=False)

def build(ctx, seed=0, kind="living", size=None):
    k = KIND[kind]; root = ctx.root("rug"); w, h = size or k["size"]; t, bw, tile = k["t"], k["bw"], k["tile"]; hw, hh = w / 2, h / 2; m = ctx.mat; yarn = m("liv_yarn_ivory")
    def z(x, y): p = np.stack([x, y, np.zeros_like(x)], 1) + [seed * 3.7, seed, 0]; return t - 0.0012 + noise(p, 1.6, 5) * 0.0011 + noise(p, 6, 6) * 0.0005
    iw, ih = hw - bw, hh - bw; lin = lambda a: np.linspace(-a, a, max(2, int(round(2 * a / 0.18)) + 1))
    Y, lot = _bands(ih, random.Random(seed + 9)) if "lots" in k else (lin(ih), None)
    parts = [_panel("field", lin(iw), Y, z, lambda x, y: (x + tile / 2, y + tile / 2), [m(q) for q in k["lots"]] if lot else m(k["field"]), lot)]          # pattern centred in the field
    if bw: parts += [_border(f"border{s}", s, hw, hh, bw, z, m(k["border"])) for s in range(4)]
    if kind == "living": parts += [_binding(hw, hh, z, m(k["border"]), over=bw), *_selvedge(hw, hh, yarn)]
    else: parts.append(_binding(hw, hh, z, yarn))
    if k["fringe"]: parts.append(_fringe(w, hh, t, k["fringe"], k["gap"], yarn, random.Random(seed + 4)))
    o = hl.join(parts, "rug_body"); me = o.data; P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); Q = np.stack([P[:, 0], P[:, 1], P[:, 0] * 0], 1) + [seed * 1.9 + 4, 7, 0]; edge = np.maximum(np.abs(P[:, 0]) / hw, np.abs(P[:, 1]) / hh) ** 3
    # woven by hand: no edge is a ruler, it wanders by 4 mm over a metre; the middle stays where it is
    P[:, 0] += 0.0055 * noise(Q, 0.9, 31) * edge + 0.0016 * noise(Q, 3.1, 32) * edge; P[:, 1] += 0.0055 * noise(Q, 0.9, 33) * edge + 0.0016 * noise(Q, 3.1, 34) * edge; me.vertices.foreach_set("co", P.ravel()); me.update()
    o.parent = root; ctx.col(root, (w, h, t), (0, 0, t / 2 - 0.0008))
    return root
