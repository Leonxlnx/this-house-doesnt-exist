"""Folded clothes for shelves and drawers: a garment folded in thirds and then over, soft rounded fold in front, the layers showing at the sides. kind: knit, jeans, tee, sweat, shirt.
Prop, origin: base, middle; the fold faces -Y. size(kind, n) -> width, depth, height."""
import math
import numpy as np
import hl
from mathutils import Matrix
from garment_kit import lattice, noise, np_mesh, thin
META = {"id": "folded", "size": [0.26, 0.32, 0.05], "room": "f2_closet"}
SIZE = {"knit": (0.262, 0.325, 0.052), "jeans": (0.232, 0.330, 0.040), "tee": (0.246, 0.310, 0.024), "sweat": (0.268, 0.325, 0.058), "shirt": (0.236, 0.315, 0.030)}
MATS = {"knit": "bed_knit_oat", "jeans": "bed_denim_mid", "tee": "bed_jersey_white", "sweat": "bed_jersey_grey", "shirt": "bed_shirt_blue"}
def size(kind, n=0): w, d, h = SIZE[kind]; return w + 0.004 * ((n * 7) % 5 - 2), d + 0.003 * ((n * 3) % 5 - 2), h * (1 + 0.05 * ((n * 5) % 3 - 1))

def build(ctx, seed=0, kind="knit", mat=None, n=0, keep=0.36):
    root = ctx.root("folded"); W, D, H = size(kind, n); m = ctx.mat(mat or MATS[kind]); lay = {"knit": 2, "jeans": 2, "tee": 2, "sweat": 2, "shirt": 3}[kind]; t = H / 2 - 0.0006; P = []; r = np.random.default_rng(n * 31 + 5); s0 = n * 1.7
    # path of the fold in y, z (middle of one thickness): back below -> front -> over -> back above
    R = t / 2 + 0.0003; yf = -D / 2 + H / 2; path = [(y, t / 2) for y in np.linspace(D / 2, yf, 15)] + [(yf - R * math.sin(a) * 1.10, H / 2 - R * math.cos(a)) for a in np.linspace(0, math.pi, 9)[1:-1]] + [(y, H - t / 2) for y in np.linspace(yf, D / 2 - 0.006, 15)]
    path = np.array(path); tan = np.gradient(path, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True); nor = np.stack([-tan[:, 1], tan[:, 0]], 1); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])            # nor: outwards (below, in front, above)
    # section across x: rounded slab with a groove between its layers
    sec = []; q = t / lay
    for i, u in enumerate(np.linspace(-1, 1, 13)): sec.append((u * (W / 2 - q * 0.8), t / 2, 0))
    for l in range(lay):
        for a in np.linspace(80, -80, 6): sec.append((W / 2 - q * 0.8 + q * 0.72 * math.cos(math.radians(a)) - 0.0035 * (l % 2) * 0.6, t / 2 - q * (l + 0.5) + q * 0.5 * math.sin(math.radians(a)), 1))
    for u in np.linspace(1, -1, 13): sec.append((u * (W / 2 - q * 0.8), -t / 2, 2))
    for l in range(lay)[::-1]:
        for a in np.linspace(-80, 80, 6): sec.append((-(W / 2 - q * 0.8) - q * 0.72 * math.cos(math.radians(a)) + 0.0035 * ((l + 1) % 2) * 0.6, t / 2 - q * (l + 0.5) + q * 0.5 * math.sin(math.radians(a)), 3))
    sec = np.array(sec); k = len(sec); G = np.zeros((len(path), k, 3)); soft = {"knit": 1.0, "sweat": 0.9, "tee": 0.55, "jeans": 0.5, "shirt": 0.4}[kind]
    for j in range(len(path)):
        x = sec[:, 0] * (1 + 0.010 * noise(np.array([[acc[j] * 7, s0, 0]]), 1, 3)[0]) + 0.0025 * soft * noise(np.array([[acc[j] * 9, s0, 4.0]]), 1, 4)[0]; p = np.stack([x, np.full(k, path[j, 0]), np.full(k, path[j, 1])], 1); off = sec[:, 1]; wob = noise(np.stack([x * 1.0, np.full(k, acc[j]), np.full(k, s0)], 1), 9, 6) * 0.0016 + noise(np.stack([x, np.full(k, acc[j]), np.full(k, s0 + 3)], 1), 22, 7) * 0.0007
        free = np.where(sec[:, 1] > 0, 1.0, 0.25) * (1 if acc[j] > D * 0.85 else 0.0); edge = (np.abs(sec[:, 0]) / (W / 2)) ** 6; off = off + free * soft * (wob * 1.6 - 0.0030 * edge * (acc[j] > D)); off = np.where(acc[j] <= D * 0.85, np.minimum(off, t / 2 - 0.0), off); p[:, 1] += nor[j, 0] * off; p[:, 2] += nor[j, 1] * off; G[j] = p
    o = lattice("folded", G, m, True, False, (s0 * 0.13, s0 * 0.07), 65, caps=True); P.append(o)
    z = coords_min(o); o.data.transform(Matrix.Translation((0, 0, -z)))
    if kind == "jeans":
        st = ctx.mat("bed_stitch_tan"); P.append(hl.box("patch", (0.074, 0.048, 0.0012), (0.045, -D / 2 + 0.075, H - z + 0.0006), ctx.mat("bed_leather_brown"), None, 0.0005, 1)); P += [hl.box("st", (0.0010, D * 0.80, 0.0008), (x, 0.012, H - z + 0.0006), st, None, 0) for x in (-0.062, -0.0555)]
    if kind == "shirt":                                    # collar on top, folded shirt from the shop shelf
        b = ctx.mat("bed_button_white"); C = [(0.052 * math.sin(a), 0.020 - 0.030 * math.cos(a) * 1.0, 0.0) for a in np.linspace(-2.6, 2.6, 21)]; Gc = np.array([[(x * s, y * s + 0.05, H - z + zz) for x, y, _ in C] for s, zz in ((1.0, 0.0002), (0.97, 0.013), (0.99, 0.015), (1.12, 0.012), (1.42, 0.0022))]); P.append(lattice("collar", Gc, m, False, True, angle=70, both=0.0012)); P += [hl.cyl("button", 0.0055, 0.0014, (0, y, H - z + 0.0002), b, None, 0.0004, 12) for y in (0.012, -0.060, -0.130)]
    body = thin(P[0], keep); g = hl.join([body, *P[1:]], "folded_body"); g.parent = root; ctx.col(root, (W, D, H), (0, 0, H / 2))
    ctx.hs(root, {"prop": True, "mass": {"knit": 0.45, "jeans": 0.6, "tee": 0.18, "sweat": 0.55, "shirt": 0.22}[kind], "mat": "fabric", "collider": "compound", "friction": 1.0, "name": {"knit": "sweater", "tee": "t-shirt", "sweat": "sweatshirt"}.get(kind, kind)}); return root

def coords_min(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return float(a.reshape(-1, 3)[:, 2].min())
