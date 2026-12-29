"""Dried flowers: wheat, lavender and bunny tails. kind: vase (stoneware, stems lean every way), bunch (tied with string, lies)."""
from small_home_common import *
META = {"id": "dried_flowers", "size": [0.30, 0.30, 0.48], "room": "f1_living"}

def _octa(p, d, l, w, r, slim=False):
    """Eight triangles (six when slim): a grain that points along d."""
    d = Vector(d).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); a = r.uniform(0, 1.57); u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a); p = Vector(p); m = p + d * l * 0.42
    if slim: return [p] + [m + (u * math.cos(q) + v * math.sin(q)) * w for q in (0, 2.094, 4.189)] + [p + d * l], [(0, 2, 1), (0, 3, 2), (0, 1, 3), (4, 1, 2), (4, 2, 3), (4, 3, 1)]
    V = [p, m + u * w, m + v * w, m - u * w, m - v * w, p + d * l]; return V, [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)]

class Heap:
    def __init__(self): self.V, self.F = [], []
    def add(self, V, F): b = len(self.V); self.V += [tuple(q) for q in V]; self.F += [tuple(b + i for i in f) for f in F]
    def obj(self, name): return np_mesh(name, np.array(self.V), self.F, None, None, None, angle=70)

def stem(k, kind, path, H):
    """path = list of points from the cut end to the head. H = heaps by colour."""
    r = k.r; o = hl.tube("stem", path, 0.0011 if kind != "bunny" else 0.0009, n=4, scale=[1.0 - 0.35 * i / (len(path) - 1) for i in range(len(path))]); k.c(o, {"wheat": "wheat", "lavender": "stem", "bunny": "leafdry"}[kind]); P, Q = Vector(path[-1]), Vector(path[-2]); d = (P - Q).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    if kind == "wheat":
        L = r.uniform(0.070, 0.092); nod = Vector((0, 0, -1)) * 0.012
        for i in range(17):
            t = i / 16; a = i * 2.4 if i % 2 else i * 2.4 + 3.0; c = P + d * L * t * 0.88 + nod * t * t; o2 = u * math.cos(a) + v * math.sin(a); g = d * 0.93 + o2 * 0.42; H["wheat"].add(*_octa(c + o2 * 0.0016, g, 0.0125 * (1 - 0.35 * t), 0.0027 * (1 - 0.3 * t), r))
            e = c + g * 0.012; tip = e + (d * 0.95 + o2 * r.uniform(0.16, 0.36)) * r.uniform(0.045, 0.080); w = o2.cross(d) * 0.00045; H["wheat"].add([e - w, e + w, tip], [(0, 1, 2), (2, 1, 0)])
    elif kind == "lavender":
        L = r.uniform(0.045, 0.065)
        for w in range(7):
            t = w / 6; c = P + d * L * (t + (0.05 if w else -0.14)); n = 5 if w < 6 else 3
            for j in range(n): a = j / n * 6.283 + w * 0.6; o2 = u * math.cos(a) + v * math.sin(a); H["lavender"].add(*_octa(c + o2 * 0.0006, d * 0.80 + o2 * 0.72, 0.0082 * (1 - 0.25 * t), 0.0022, r, True))
    else:
        L = r.uniform(0.026, 0.036); b = blob("tail", 1, n=10, scale=(0.0085, 0.0085, L / 2)); M = d.to_track_quat("Z", "Y").to_matrix().to_4x4(); bake(b); c = coords(b); q = np.array(M.to_3x3()); c = c @ q.T + np.array(P + d * L * 0.42); set_coords(b, c); k.c(b, "cream"); H["parts"].append(b)
        for j in range(44): z = r.uniform(-0.9, 1.0); a = r.uniform(0, 6.28); s = math.sqrt(max(0, 1 - z * z)); o2 = u * math.cos(a) + v * math.sin(a); f = P + d * L * (0.42 + 0.5 * z) + o2 * 0.0080 * s; tip = f + (o2 * (0.5 * s + 0.15) + d * (0.75 + 0.3 * z)) * r.uniform(0.006, 0.012); w = d.cross(o2) * 0.0005; H["cream"].add([f - w, f + w, tip], [(0, 1, 2), (2, 1, 0)])
    return o

def build(ctx, seed=0, kind="vase"):
    root = ctx.root("dried_" + kind); k = Kit(ctx, seed); r = k.r; H = {"wheat": Heap(), "lavender": Heap(), "cream": Heap(), "parts": []}; P = []; kinds = ["wheat"] * 6 + ["lavender"] * 7 + ["bunny"] * 7; r.shuffle(kinds)
    if kind == "vase":
        h, neck = 0.170, 0.0205; prof = [(a, b) for a, b, _ in hl.catmull([(0.030, 0.0008, 0), (0.038, 0.004, 0), (0.050, 0.030, 0), (0.0535, 0.062, 0), (0.046, 0.098, 0), (0.029, 0.128, 0), (0.0215, 0.146, 0), (0.0230, 0.164, 0), (0.0262, h, 0)], 3)]; v = hl.lathe("vase", [(0, 0.003), (0.026, 0.0030), (0.029, 0)] + prof + [(0.0245, h + 0.0006), (0.0215, h - 0.004), (0.0180, 0.147), (0.0180, 0.120), (0, 0.115)], n=32); c = coords(v); c *= (1 + 0.012 * noise(c, 16, seed))[:, None]; set_coords(v, c); k.c(v, ["offwhite", "sage", "terracotta"][seed % 3]); k.c(v, "charcoal", faces=lambda n, q: (np.hypot(q[:, 0], q[:, 1]) < 0.0195) & (q[:, 2] > 0.10)); P.append(v)
        for i, t in enumerate(kinds):
            a = i * 2.39996 + r.uniform(-0.4, 0.4); q = math.sqrt((i + 0.6) / len(kinds)); le = 0.06 + 0.27 * q + r.uniform(-0.05, 0.07); L = {"wheat": 0.265, "lavender": 0.215, "bunny": 0.235}[t] * r.uniform(0.82, 1.08) * (1 - 0.10 * q); o = np.array([math.cos(a), math.sin(a), 0]); p0 = np.array([0, 0, 0.128]) - o * 0.010 * q; p1 = np.array([0, 0, h]) + o * 0.0165 * q; pts = [tuple(p0), tuple(p1)]; e = le; p = p1
            for s in range(4): p = p + (o * math.sin(e) + np.array([0, 0, math.cos(e)])) * L / 4 + [r.gauss(0, 0.0028), r.gauss(0, 0.0028), 0]; e += 0.075 * (1 if t != "lavender" else 0.4) * (0.3 + q); pts.append(tuple(p))
            P.append(stem(k, t, pts, H))
        mass, col = 0.62, [((0.074, 0.074, 0.105), (0, 0, 0.054)), ((0.040, 0.040, 0.066), (0, 0, 0.138)), ((0.13, 0.13, 0.20), (0, 0, 0.30))]
    else:
        for i, t in enumerate(kinds):
            q = i / len(kinds); a = i * 2.39996; s = math.sqrt(q); x, z = 0.013 * s * math.cos(a), 0.010 * s * math.sin(a); L = {"wheat": 0.31, "lavender": 0.27, "bunny": 0.28}[t] * r.uniform(0.88, 1.05); fan = (2.6 * s * math.cos(a)); rise = 1.4 * s * math.sin(a); pts = []
            for w in np.linspace(-0.12, L - 0.12, 6): g = abs(w) ** 1.1 * (1 if w > 0 else 0.55); pts.append((x + x * g * 12 * r.uniform(0.9, 1.1), w, max(0.0015 - 0.012, z + z * g * 9 - 0.10 * g * g)))
            P.append(stem(k, t, pts, H))
        for i in range(4): P.append(k.c(hl.tube("string", [(0.0150 * math.cos(a), 0.0030 * (i - 1.5) + 0.001 * math.sin(a * 2 + i), 0.0125 * math.sin(a)) for a in np.arange(16) / 16 * 6.283], 0.0011, n=4, closed=True), "string"))
        for s in (-1, 1): P.append(k.c(hl.tube("bow", hl.catmull([(0, 0, 0.0128), (0.016 * s, -0.012, 0.018), (0.038 * s, -0.016, 0.010), (0.030 * s, 0.006, 0.004), (0.006 * s, 0.002, 0.0132)], 4), 0.0011, n=4), "string")); P.append(k.c(hl.tube("end", hl.catmull([(0, 0, 0.0130), (0.012 * s, 0.018, 0.012), (0.030 * s, 0.034, -0.004), (0.036 * s, 0.058, -0.011)], 4), 0.0010, n=4), "string"))
        mass, col = 0.05, None
    P += H.pop("parts"); P += [k.c(h_.obj(c), c) for c, h_ in H.items() if h_.V]; o = bake(hl.join(P, "dried")); pose(o)
    if kind != "vase": rest(o); press(o, 0.006); center(o)               # the heads and the cut stems touch the table
    join_at([o], "dried_flowers", root)
    if col: k.cols(root, *col); return k.prop(root, mass, "ceramic", "vase with dried flowers", "compound", breakable=True, com=[0, 0, 0.09])
    return k.prop(root, mass, "food_soft", "dried flowers", "hull")
