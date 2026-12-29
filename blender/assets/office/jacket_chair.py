"""Work jacket over the back of the desk chair: the back of the chair stands inside it, one front panel lies on the seat, the sleeves hang.
Everything is computed in the frame of office_chair.py and then moved: origin = HOOK, the middle of the upper edge of the back. In a layout: chair at (x, y) turned by r -> jacket at chair + R(r) * HOOK, same angle.
The drape relaxes in Blender (cook/lanes/C_tools/office_sim.py); until that ran, the shape drawn here by hand is used."""
import numpy as np
import hl
from office_common import Kit, cache_cloth, join, math, noise, np_mesh, prop, settle, sheet_mesh
from office_chair import SEAT, back_y
META = {"id": "jacket_chair", "size": [0.620, 0.330, 0.760], "room": "f2_office"}
HOOK = (0.0, 0.330, 1.0375)                                 # upper side of the col boxes of the chair back; the bent tube itself reaches 1.0475
W2 = 0.250            # half width of the jacket

def ztop(x):
    """Upper edge of the frame at x; beyond its side the cloth falls away like a shoulder."""
    x = np.abs(np.asarray(x, float)); z = np.interp(x, [0, 0.100, 0.150, 0.180, 0.200, 0.212, 0.225], [1.038, 1.034, 1.022, 1.008, 0.975, 0.930, 0.860]); s = 1.0475 - 0.33 * np.maximum(x - 0.10, 0) ** 1.25 * 1.5; return np.maximum(np.where(x < 0.21, z + 0.0105, 0), s) + 0.0055

def back_line(d, x, seed):
    """Point of the back panel d metres below the shoulder: it falls plumb from the upper edge, the spine of the chair stays 5 cm away."""
    z0 = ztop(x); y0 = back_y(np.minimum(np.abs(x), 0.21), z0 - 0.02); a = np.clip(d / 0.018, 0, 1); q = np.clip((d - 0.06) / 0.60, 0, 1); p = noise(np.stack([x * 1.0, 0 * x, d + 0 * x], 1), (11, 1, 3.2), seed)
    y = y0 + 0.0215 * np.sin(a * math.pi / 2) + q * (0.010 + 0.017 * (0.5 + 0.5 * np.sin(x * 31 + 1.2 * p + 3 * d)) + 0.010 * p); return np.stack([x * (1 + 0.05 * q), np.maximum(y, y0 + 0.016 * a), z0 - np.maximum(d - 0.010, 0) - 0.004 * np.sin(a * math.pi / 2)], 1)

def front_line(d, x, seed, side):
    """Front panel: lies on the net, comes down to the seat and slides forward on it."""
    z0 = ztop(x); a = np.clip(d / 0.018, 0, 1); free = z0 - (SEAT + 0.034); over = np.maximum(d - free, 0); z = z0 - np.maximum(np.minimum(d, free) - 0.010, 0) - 0.004 * np.sin(a * math.pi / 2); soft = 0.045 * np.exp(-((d - free) / 0.05) ** 2); p = noise(np.stack([x, 0 * x + side, d + 0 * x], 1), (13, 1, 4), seed + 5); q = np.clip((d - 0.05) / 0.5, 0, 1)
    ax = np.minimum(np.abs(x), 0.222); y = back_y(ax, np.maximum(z, 0.56)) - 0.0205 * np.sin(a * math.pi / 2) - q * (0.004 + 0.016 * (0.5 + 0.5 * np.sin(x * 36 * side + p + 4 * d)) + 0.006 * np.abs(p)) - over * 0.94 - soft * 0.35; w = 1 + 0.10 * q
    return np.stack([x * w, y, np.maximum(z + soft * 0.25 - 0.012 * (over > 0) * np.minimum(over / 0.05, 1), SEAT + 0.012 + 0.006 * np.abs(p))], 1)

def shape(seed):
    P = []; X = np.linspace(-W2, W2, 21); D = np.concatenate([[0, 0.006, 0.012, 0.018, 0.045], np.linspace(0.080, 0.735, 16)]); B = np.array([back_line(d, X, seed) for d in D]); hem = 0.010 * np.sin(X * 14 + 1)[None, :] * (D[:, None] / 0.7) ** 3; B[..., 2] += hem; P.append(sheet_mesh("back", B[:, ::-1], 1.0, None))            # seen from behind
    for s in (-1, 1):
        L = 0.620 if s < 0 else 0.560; Df = np.concatenate([[0, 0.006, 0.012, 0.018, 0.045], np.linspace(0.085, L, 14)]); rows = []
        for d in Df:
            inner = 0.074 + 0.022 * math.sin(d * 7 + (1 if s > 0 else 0)) + (0.030 * d / 0.6 if s > 0 else -0.018 * d / 0.6); x = s * np.linspace(inner, W2, 9); rows.append(front_line(d, x, seed, s))
        F = np.array(rows); P.append(sheet_mesh("front", F if s > 0 else F[:, ::-1], 1.0, None))
        # side: from the outer edge of the front to that of the back, bulges out; stops above the seat
        m = [i for i, d in enumerate(Df) if d < 0.50]; e = np.array([[(1 - t) * F[i, -1] + t * B[int(np.argmin(np.abs(D - Df[i])))][-1 if s > 0 else 0] + [s * 0.030 * math.sin(math.pi * t) * min(1, Df[i] / 0.1), 0, 0] for t in np.linspace(0, 1, 5)] for i in m]); P.append(sheet_mesh("side", e if s > 0 else e[:, ::-1], 1.0, None))
        # sleeve: empty, flat, hangs from the shoulder, folds at the elbow, cuff
        n = 13; path = hl.catmull([(s * 0.222, 0.336, 0.975), (s * 0.262, 0.337, 0.925), (s * 0.279, 0.338 - 0.008 * (s > 0), 0.800), (s * 0.283, 0.334 - 0.020 * (s > 0), 0.660), (s * (0.276 + 0.018 * (s > 0)), 0.322 - 0.026 * (s > 0), 0.520), (s * 0.279, 0.316, 0.405 + 0.05 * (s > 0))], 3); R = []
        for i, c in enumerate(path):
            u = i / (len(path) - 1); rx, ry = 0.024 - 0.006 * u + 0.008 * math.sin(u * 21 + s), 0.078 - 0.030 * u; a = np.linspace(0, 2 * math.pi, n + 1); w = 1 + 0.06 * np.sin(a * 3 + u * 19 + s) + 0.05 * np.sin(a * 5 - u * 13); wave = 0.007 * math.sin(u * 24 + 2 * s) * min(1, 3 * u)
            R.append(np.stack([c[0] + rx * w * np.cos(a) + wave * s, c[1] + ry * w * np.sin(a), np.full(n + 1, c[2]) + 0.012 * np.cos(a) * s * (u < 0.2)], 1))
        P.append(sheet_mesh("sleeve", np.array(R)[:, ::-1], 1.0, None))
    # collar: stands at the back of the neck and folds outwards
    C = []
    for h, o in ((-0.014, 0.0045), (0.012, 0.002), (0.036, 0.004), (0.042, 0.011), (0.034, 0.018), (0.012, 0.026), (-0.010, 0.030)):
        t = np.linspace(-1, 1, 17); x = 0.094 * np.sin(t * 1.35) * (1 + 0.6 * o); y = 0.338 + 0.030 * np.cos(t * 1.35) - 0.020 * np.abs(t) ** 2 * (h < 0.02) + o - 0.045 * np.abs(t) ** 3; C.append(np.stack([x, y, 1.0535 + h - 0.010 * np.abs(t) ** 2.5 + 0.003 * np.sin(t * 5)], 1))
    P.append(sheet_mesh("collar", np.array(C), 1.0, None)); return join(P, "jacket")

def sewn(seed):
    """The same shape for the simulation: panels, sides, sleeves and collar are single sheets, here points that lie together (3 mm) become one, so nothing drops off."""
    import bmesh
    o = shape(seed); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=0.003); b.to_mesh(o.data); b.free(); o.data.update(); return o

def held(p):
    """What does not move: the shoulder line on the frame with the collar, and the tops of the sleeves, which are not sewn to the panels."""
    return 1.0 if p.z > 1.005 or (abs(p.x) > 0.205 and p.z > 0.930) else 0.0

def build(ctx, seed=0):
    root = ctx.root("jacket"); to = hl.Matrix.Translation([-v for v in HOOK]); m = ctx.mat("office_jacket")
    solids = [((0.430, 0.044, 0.300), (0, 0.246, 0.720), (-3, 0, 0)), ((0.420, 0.044, 0.180), (0, 0.308, 0.947), (-14, 0, 0)), ((0.480, 0.440, 0.064), (0, -0.012, SEAT - 0.035), (0, 0, 0))]
    o = cache_cloth("jacket", lambda: settle(sewn(seed), solids, 40, 0.003, 0.4, 14, 1.2, held), lambda: shape(seed), m)
    o.data.materials.clear(); o.data.materials.append(m)
    hl.solidify(o, 0.0026, 0); hl.smooth(o, 75); k = Kit(ctx, seed); hl.apply_mods(o); k.P.append(o)
    # zip along the left front edge and a button placket on the right one, county patch on the sleeve
    for s, c in ((-1, "brass"), (1, "p_dark")):
        Q = []
        for d in np.linspace(0.050, 0.540 if s > 0 else 0.600, 22): inner = 0.074 + 0.022 * math.sin(d * 7 + (1 if s > 0 else 0)) + (0.030 * d / 0.6 if s > 0 else -0.018 * d / 0.6); p = front_line(d, np.array([s * inner]), seed, s)[0]; Q.append((p[0] - s * 0.002, p[1] - 0.0012, p[2]))
        k.sweep(Q, hl.rounded_rect(0.0105, 0.0024, 0.0008, 1), c, (0, -1, 0.2))
    x = 0.150; p = front_line(0.170, np.array([x]), seed, 1)[0]; k.print("county", 0.052, 0.052, (p[0], p[1] - 0.0085, p[2]), "-y", 0.0008, 0.024)
    j = k.done("jacket", root); j.data.transform(to); j.data.update()
    # boxes around the back of the chair, 4 mm away from its own boxes: front, top, rear
    X, Y, Z = HOOK; ctx.col(root, (0.400, 0.075, 0.016), (0, 0.330 - Y, 1.0495 - Z)); ctx.col(root, (0.420, 0.016, 0.190), (0, 0.2770 - Y, 0.9527 - Z), (-14, 0, 0)); ctx.col(root, (0.420, 0.016, 0.270), (0, 0.2140 - Y, 0.7217 - Z), (-3, 0, 0)); ctx.col(root, (0.460, 0.016, 0.640), (0, 0.3645 - Y, 0.7200 - Z))
    return prop(ctx, root, 0.95, "fabric", "work jacket", friction=0.9, com=[0, 0, -0.25])
