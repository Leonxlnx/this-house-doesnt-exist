"""Delivery parcels with labels of invented senders. size: s 25x18x12, m 38x28x22, l 52x36x34, flat 33x24x5 (tuck lid), mailer 28x21 (padded envelope).
open=True: tape cut, flaps up, packing paper inside, holds things (floor 6 mm above the origin). paper=False: empty. label: a, b, c. mark: arrows, glass, rain, brand, garage, xmas, misc, attic, None.
dent 0..1. brand=True: printed paper tape."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from st_common import Kit, assembler, noise, np_mesh, softbox
META = {"id": "parcel", "size": [0.38, 0.28, 0.22], "room": "f1_foyer"}
SIZE = {"s": (0.25, 0.18, 0.12, 0.55), "m": (0.38, 0.28, 0.22, 2.1), "l": (0.52, 0.36, 0.34, 4.6), "flat": (0.33, 0.24, 0.052, 0.45), "mailer": (0.28, 0.21, 0.022, 0.18)}
T = 0.004                         # single wall board

def _board(k, w, h, nx, ny, M, warp=0.0, seed=0, edges="tblr", at=(0, 0)):
    """Sheet of corrugated board in the XY plane (thickness down), moved by M. The cut edges show the wave."""
    s = seed + k.seed * 17; u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(-0.5, 0.5, ny + 1)); P = np.stack([u.ravel() * w + at[0], v.ravel() * h + at[1], np.zeros(u.size)], 1); z = warp * noise(P + s, 7, s); up = P + np.stack([0 * z, 0 * z, z], 1); dn = up - [0, 0, T]; n = len(P); F, UV = [], []
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; q = (a, a + 1, a + nx + 2, a + nx + 1); F.append(q); UV += [(P[t][0] + s * 0.13, P[t][1] + s * 0.07) for t in q]; q2 = tuple(t + n for t in q[::-1]); F.append(q2); UV += [(P[t - n][0] + s * 0.21, P[t - n][1] + 1.3) for t in q2]
    R = np.array(M)[:3, :3]; t = np.array(M)[:3, 3]; o = np_mesh("p", np.concatenate([up, dn]) @ R.T + t, F, UV, None, angle=40); k.keep(o, "@cardboard"); F, UV, V = [], [], []
    for e, a0, a1 in (("b", (0, 0), (1, 0)), ("r", (1, 0), (1, 1)), ("t", (1, 1), (0, 1)), ("l", (0, 1), (0, 0))):
        if e not in edges: continue
        m = nx if e in "bt" else ny; L = w if e in "bt" else h
        for i in range(m):
            pt = []
            for g in (i, i + 1): f = g / m; x = round((a0[0] + (a1[0] - a0[0]) * f) * nx); y = round((a0[1] + (a1[1] - a0[1]) * f) * ny); pt.append(y * (nx + 1) + x)
            b = len(V); V += [dn[pt[0]], dn[pt[1]], up[pt[1]], up[pt[0]]]; F.append((b, b + 1, b + 2, b + 3)); per = 0.064; f0, f1 = i / m * L / per, (i + 1) / m * L / per; f1 = f0 % 1 + min(f1 - f0, 1 - f0 % 1 if f0 % 1 < 0.5 else 1); f0 = f0 % 1; f1 = min(f1, 1.0); UV += [(f0, 0), (f1, 0), (f1, 1), (f0, 1)]
    if V: k.keep(np_mesh("p", np.array(V) @ R.T + t, F, UV, None), "corrugate", "cover")

def _tape(k, path, w=0.050, cell="brown_tape", lift=0.0004):
    """Strip of tape along a path; every point = (position, normal). Printed paper tape repeats every 30 cm."""
    V, F, UV = [], [], []; L = 0.0; r = k.r; tear = [r.uniform(-0.0015, 0.0015) for _ in range(12)]
    for i, (p, n, side) in enumerate(path):
        p, n, side = Vector(p), Vector(n).normalized(), Vector(side).normalized(); L += (p - Vector(path[i - 1][0])).length if i else 0
        for s in (-0.5, 0.5): V.append(tuple(p + n * lift + side * s * w + (n * 0.0004 * math.sin(i * 2.3)))); UV.append((L, s * w))
    for i in range(len(path) - 1): a = 2 * i; F.append((a, a + 1, a + 3, a + 2))
    if cell == "tape_brand": uv = [((UV[i][0] / 0.30) % 1.0001, UV[i][1] / w + 0.5) for f in F for i in f]; k.keep(np_mesh("p", V, F, uv, None, angle=80), cell, "cover", dens=0)
    else: k.keep(np_mesh("p", V, F, [UV[i] for f in F for i in f], None, angle=80), cell, dens=0)
    me = k.parts[-1].data; me.calc_loop_triangles(); f0 = me.polygons[0]; n = Vector(path[0][1])
    if f0.normal.dot(n) < 0: me.flip_normals()

def _on(k, cell, w, h, q, x, z, box, warp, roll=0.0):
    """Print on wall q (0 front, 1 right, 2 back, 3 left) of a box (w, d, h), it follows the bulges of the board. x along the wall, z above the floor, both to the middle."""
    a, b = (box[0], box[1]) if q % 2 == 0 else (box[1], box[0]); H = box[2]; s = q + k.seed * 17; c, t = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    def fn(P): X, Z = x + P[:, 0] * c + P[:, 2] * t, z - P[:, 0] * t + P[:, 2] * c; L = np.stack([X, Z - H / 2, 0 * X], 1); return np.stack([X, -b / 2 - 0.0009 - warp * noise(L + s, 7, s), Z], 1)
    k.picture(cell, w, h, nx=max(2, int(w / 0.03)), ny=max(2, int(h / 0.03)), fn=fn); k.turn(Matrix.Rotation(math.radians(90 * q), 4, "Z"), len(k.parts) - 1)

def _stick(k, w, d, h, label, mark, warp):
    """Marks on the walls."""
    r = k.r; B = (w, d, h); on = lambda cell, a, b, q, x, z, roll=0.0: _on(k, cell, a, b, q, x, z, B, warp, roll)
    if mark in ("arrows", "glass", "rain"):
        a = min(0.075, h * 0.50); e = a * {"arrows": 1.5, "glass": 0.875, "rain": 1.0}[mark]; on("!" + mark, e, a, 0, w / 2 - e / 2 - 0.022, h - a / 2 - 0.022); on("!" + mark, e, a, 1, -d / 2 + e / 2 + 0.022, h - a / 2 - 0.022)
        if h > 0.18: on("!cert", 0.072, 0.072, 0, -w / 2 + 0.055, 0.052)
    elif mark == "brand": e = min(w * 0.62, 0.26); on("!brand", e, e * 0.4, 0, 0, h * 0.52)
    elif mark in ("garage", "xmas", "misc", "attic"): e = min(w * 0.74, 0.34); on("!" + mark, e, e * {"garage": 0.34, "xmas": 0.354, "misc": 0.30, "attic": 0.3125}[mark], 0, r.uniform(-0.03, 0.01), h * 0.55, r.uniform(-2.5, 2.5))
    if h > 0.1: on("!recycle", 0.045, 0.045, 2, 0.0, h * 0.35); on("!size", 0.130, 0.0325, 2, w * 0.18, 0.030)
    if k.seed % 2: on("!scuff", d * 0.8, h * 0.6, 1, 0.0, h * 0.4)

def _label(k, label, at, rot, s=1.0):
    c, w, h = {"a": ("label_a", 0.102, 0.153), "b": ("label_b", 0.102, 0.153), "c": ("label_c", 0.096, 0.060)}[label]; k.picture(c, w * s, h * s, at, rot, 4, 4, lambda P: P + np.stack([0 * P[:, 0], -0.0010 * np.clip((P[:, 0] + P[:, 2]) / (w + h) * 2, 0, 1) ** 6 * 3, 0 * P[:, 0]], 1))

def box(k, size="m", open=False, label="a", mark="arrows", dent=0.5, paper=True, brand=False, full=1.0, **_):
    w, d, h, m = SIZE[size]; r = k.r; tape = "tape_brand" if brand else "brown_tape"; warp = 0.0016 * dent * (w / 0.38); rx = lambda a: Matrix.Rotation(math.radians(a), 4, "X"); rz = lambda a: Matrix.Rotation(math.radians(a), 4, "Z"); Tr = Matrix.Translation
    for q, (a, b) in enumerate(((w, d), (d, w), (w, d), (d, w))):          # four walls, then the flaps
        W = rz(90 * q); n = max(3, int(a / 0.05)); _board(k, a - 0.0006, h, n, max(3, int(h / 0.05)), W @ Tr((0, -b / 2, h / 2)) @ rx(90), warp, q, "" if not open else "t")
        fl = d / 2 - 0.0008; major = q % 2 == 0
        if not open:
            if major: _board(k, a - 0.001, fl, n, 3, W @ Tr((0, -b / 2 + fl / 2 + 0.0004, h + T * 1.02 + 0.0010 * dent * q)), 0.0007 * dent, 10 + q, "tb")
        elif not (q == 0 and mark in ("garage", "xmas", "misc", "attic")):          # an old box has lost its front flap
            an = ([r.uniform(100, 128), r.uniform(150, 205), r.uniform(92, 118), r.uniform(165, 215)][q]) if major or True else 0; f2 = fl if major else min(fl, b / 2 - 0.004); H = W @ Tr((0, -b / 2 - T * 0.2, h)) @ rx(-an + 180 - 180) @ Tr((0, f2 / 2, 0)); _board(k, a - 0.004, f2, n, 3, H, 0.0014, 20 + q, "tlr")
            if major:          # half of the cut tape stays on each long flap
                e = [((x * (a / 2 - 0.004), f2 / 2 - 0.013 + 0.0 * x, 0), (0, 0, 1), (0, 1, 0)) for x in (-1, -0.5, 0, 0.5, 1)]; i0 = len(k.parts); _tape(k, e, 0.024, tape); k.turn(H, i0)
    _board(k, w - 0.002, d - 0.002, 4, 3, Tr((0, 0, T + 0.0006)), 0, 30, "")
    if not open:
        z = h + T * 1.02 + 0.0012; ov = min(0.065, h * 0.45); p = [((-w / 2 - 0.0008, 0, h - ov), (-1, 0, 0), (0, 1, 0)), ((-w / 2 - 0.0008, 0, h), (-1, 0, 0), (0, 1, 0)), ((-w / 2, 0, z), (-0.6, 0, 1), (0, 1, 0))] + [((x * w, 0, z), (0, 0, 1), (0, 1, 0)) for x in (-0.45, -0.25, 0, 0.25, 0.45)] + [((w / 2, 0, z), (0.6, 0, 1), (0, 1, 0)), ((w / 2 + 0.0008, 0, h), (1, 0, 0), (0, 1, 0)), ((w / 2 + 0.0008, 0, h - ov), (1, 0, 0), (0, 1, 0))]
        k.box("rubber", (w * 0.995, 0.0016, 0.0012), (0, 0, h + 0.0008), bev=0); y0 = r.uniform(-0.004, 0.004); p = [((a[0], a[1] + y0, a[2]), b, c) for a, b, c in p]; _tape(k, p, 0.050, tape)
        s = 1.0 if size != "s" else 0.86; lx = -w / 2 + 0.153 * s / 2 + 0.018; _label(k, label, (lx + r.uniform(0, 0.02), -d * 0.10 + (0.0 if size == "s" else -0.02), z + 0.0012), (-90, 0, 90 + r.uniform(-3, 3)) if label != "c" else (-90, 0, r.uniform(-4, 4)), s)
        if size in ("m", "l"): k.picture("fragile" if mark == "glass" else "lot", 0.064 if mark != "glass" else 0.100, 0.0347 if mark != "glass" else 0.0555, (w * 0.30, d * 0.30, z + 0.0010), (-90, 0, r.uniform(-8, 8)))
        k.col((w, d, h + 0.003), (0, 0, (h + 0.003) / 2))
    else:
        _label(k, label, (w * 0.12, -d / 2 - 0.0012, h * 0.52), (0, r.uniform(-3, 3), 0), 1.0 if h > 0.17 else 0.7) if mark not in ("garage", "xmas", "misc", "attic") else None; k.tub(w, d, h, T, T + 0.002)
        if paper: _paper(k, w - 0.014, d - 0.014, T + 0.001, h * 0.34)
    _stick(k, w, d, h, label, mark, warp); k.done((0.10 + 0.9 * w * d * 2 + (m if not open else 0) * full), "cardboard", "parcel" if not open else "cardboard box", com=(0, 0, h * (0.42 if not open else 0.36)))

def _paper(k, w, d, z, h):
    """Crumpled packing paper on the floor of a box."""
    nx, ny = 28, 20; s = k.seed + 3; u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(-0.5, 0.5, ny + 1)); P = np.stack([u.ravel() * w, v.ravel() * d, 0 * u.ravel()], 1); a, b, c = noise(P, 9, s), noise(P, 21, s + 1), noise(P, 44, s + 2); e = np.minimum(1, np.minimum(0.5 - np.abs(u.ravel()), 0.5 - np.abs(v.ravel())) * 14)
    P[:, 2] = z + h * (0.98 + 0.35 * a - 0.75 * np.abs(b) - 0.42 * np.abs(c) - 0.12 * np.abs(noise(P * [1, 1, 0], 85, s + 4))) * (0.62 + 0.38 * e); P[:, 0] += 0.006 * b * e; P[:, 1] += 0.006 * c * e; F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    P[:, 2] = np.maximum(P[:, 2], z + 0.0015); k.keep(np_mesh("p", P, F, [(P[i][0], P[i][1]) for f in F for i in f], None, angle=11), "kraft_paper", dens=0.02); k.col((w, d, h * 0.45), (0, 0, z + h * 0.24))

def flat(k, label="c", mark="brand", **_):
    w, d, h, m = SIZE["flat"]; k.soft("@cardboard", (w, d, h - T), (0, 0, (h - T) / 2), r=0.0022, step=0.045, segs=1, deform=lambda P: P + 0.0012 * noise(P, 8, k.seed)[:, None] * [1, 1, 0.6]); k.soft("@cardboard", (w - 0.002, d - 0.001, T), (0, 0.0002, h - T * 0.52), r=0.0014, step=0.045, segs=1, deform=lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], 0.0010 + 0.0012 * noise(P, 7, k.seed + 1)], 1))
    k.box("rubber", (w * 0.96, 0.0010, 0.0012), (0, -d / 2 - 0.00005, h - T * 1.06), bev=0); lid = lambda P: np.stack([P[:, 0], P[:, 1], h - T * 0.02 + 0.0010 + 0.0012 * noise(np.stack([P[:, 0], P[:, 1] - 0.0002, 0 * P[:, 0] + T / 2], 1), 7, k.seed + 1) + 0.0004], 1); k.picture("!brand", 0.17, 0.068, (0.03, 0.03, 0), (-90, 0, 0), 6, 4); k.bend(lid); _label(k, label, (-w / 2 + 0.066, -d / 2 + 0.050, 0), (-90, 0, k.r.uniform(-3, 3))); k.bend(lid); k.picture("tape_brand", 0.075, 0.0125, (0.0, -d / 2 - 0.0008, h - 0.006)); k.done(m, "cardboard", "parcel", collider="box")

def mailer(k, label="c", kraft=True, **_):
    w, d, h, m = SIZE["mailer"]; s = k.seed
    def pil(P): u, v = np.abs(P[:, 0]) / (w / 2), np.abs(P[:, 1]) / (d / 2); e = np.clip((1 - u ** 3) * (1 - v ** 3), 0, 1) ** 0.6; q = P.copy(); q[:, 2] = P[:, 2] * (0.10 + 0.90 * e * (0.8 + 0.4 * noise(P * [1, 1, 0], 11, s))) + 0.0016 * noise(P * [1, 1, 0], 40, s + 3) * e * (P[:, 2] > 0) - 0.0018 * np.abs(noise(P * [1, 1, 0], 24, s + 6)) * e * (P[:, 2] > 0); return q
    k.soft("kraft_paper" if kraft else "white", (w, d, h), r=0.0030, step=0.0135, segs=1, deform=pil); z = lambda x, y: h / 2 * (0.10 + 0.90 * max(0, (1 - abs(x / w * 2) ** 3) * (1 - abs(y / d * 2) ** 3)) ** 0.6) * 1.12 + 0.0006
    k.box("kraft_paper" if kraft else "white", (w * 0.992, 0.030, 0.0012), (0, d / 2 - 0.018, h / 2 * 0.62), (-13, 0, 0), bev=0); k.picture({"a": "label_a", "b": "label_b", "c": "label_c"}[label], 0.102 if label == "c" else 0.090, 0.0637 if label == "c" else 0.135, (-0.02, -0.012, 0), (-90, 0, (90 if label != "c" else 0) + k.r.uniform(-4, 4)), 8, 6, None); k.bend(lambda P: pil(P * [1, 1, 0] + [0, 0, h / 2]) + [0, 0, 0.0005]); k.done(m, "paper", "padded envelope", collider="box")

def build(ctx, kind=None, size="m", seed=0, **p):
    root = ctx.root("parcel"); k = Kit(ctx, root, seed)
    if size == "flat": flat(k, **p)
    elif size == "mailer": mailer(k, **p)
    else: box(k, size, **p)
    return root
