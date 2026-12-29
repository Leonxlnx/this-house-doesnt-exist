"""What else lives in a walk-in closet. kind: shoe_box (n 0..3, hinged lid, tissue paper inside), hat_box, bin (linen basket with leather handles), tote, handbag, hat, belt (rolled), hamper (coiled rope), suitcase,
ottoman (round, bouclé), hook_rail (oak, brass hooks), scarf (hangs from a hook: origin = the hook). Origin otherwise: base, middle; front -Y."""
import math, random
import numpy as np
import hl, lighter
from bed_common import join_at, noise, softbox, thin, welt, edge_loop
from garment_kit import lattice, np_mesh
from mathutils import Matrix
META = {"id": "things", "size": [0.34, 0.24, 0.13], "room": "f2_closet"}
BOX = (0.205, 0.325, 0.122)                     # shoe box: width (label side, front), depth, height

def _wall(Z, x, z, s):
    """y of the front (s = -1) or back wall (s = 1) of a bag or basket made of rings Z (rows, points, 3) at x, z. Rings have corners only, the skin runs straight between them."""
    def at(R): q = R[np.sign(R[:, 1]) == s]; q = q[np.argsort(q[:, 0])]; return float(np.interp(x, q[:, 0], q[:, 1])), float(np.interp(x, q[:, 0], q[:, 2]))
    P = [at(np.asarray(R)) for R in Z]
    for (y0, z0), (y1, z1) in zip(P[:-1], P[1:]):
        if min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9 and abs(z1 - z0) > 1e-9: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return P[-1][0]

def _prop(ctx, root, mass, mat, name, **k): ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "collider": "compound", "name": name, **k})

def shoe_box(ctx, root, n):
    w, d, h = BOX; t = 0.0016; a = ctx.mat(("bed_box_rust", "bed_box_cream", "bed_box_green", "bed_box_ink")[n % 4]); inn = ctx.mat("cardboard"); P = [hl.box("s", (w, t, h), (0, s * (d / 2 - t / 2), h / 2), a, None, 0.0004, 1) for s in (-1, 1)] + [hl.box("s", (t, d - 2 * t, h), (s * (w / 2 - t / 2), 0, h / 2), a, None, 0.0004, 1) for s in (-1, 1)]
    P.append(hl.box("in", (w - 2 * t, 0.0004, h - 0.002), (0, d / 2 - t - 0.0003, h / 2), inn, None, 0)); P += [hl.box("in", (0.0004, d - 2 * t, h - 0.002), (s * (w / 2 - t - 0.0003), 0, h / 2), inn, None, 0) for s in (-1, 1)]; P.append(hl.box("in", (w - 2 * t, 0.0004, h - 0.002), (0, -d / 2 + t + 0.0003, h / 2), inn, None, 0)); P.append(hl.box("floor", (w - 2 * t, d - 2 * t, t), (0, 0, t / 2 + 0.0002), inn, None, 0))
    lb = np_mesh("label", [(-w * 0.44, -d / 2 - 0.0003, h * 0.13), (w * 0.44, -d / 2 - 0.0003, h * 0.13), (w * 0.44, -d / 2 - 0.0003, h * 0.13 + w * 0.22), (-w * 0.44, -d / 2 - 0.0003, h * 0.13 + w * 0.22)], [[0, 1, 2, 3]], [((n % 4) / 4 + 0.002, 0), ((n % 4) / 4 + 0.248, 0), ((n % 4) / 4 + 0.248, 1), ((n % 4) / 4 + 0.002, 1)], ctx.mat("bed_shoebox")); P.append(lb); join_at(P, "box_body", root); k = 18; q = []
    for j in range(k + 1): q.append([((i / k - 0.5) * (w - 0.012), (j / k - 0.5) * (d - 0.012), h * 0.62 + 0.010 * noise(np.array([[i * 0.33 + n, j * 0.5, 0]]), 1.1, 3)[0] + 0.006 * noise(np.array([[i * 0.9, j * 1.2, n]]), 1, 4)[0]) for i in range(k + 1)])
    ts = lattice("tissue", np.array(q), ctx.mat("bed_tissue"), angle=30); ts.parent = root; lh = 0.034; L = [hl.box("top", (w + 0.005, d + 0.005, t), (0, 0, lh - t / 2), a, None, 0.0004, 1)] + [hl.box("s", (w + 0.005, t, lh - 0.0005), (0, s * (d / 2 + 0.0017), lh / 2), a, None, 0.0004, 1) for s in (-1, 1)] + [hl.box("s", (t, d + 0.0016, lh - 0.0005), (s * (w / 2 + 0.0017), 0, lh / 2), a, None, 0.0004, 1) for s in (-1, 1)]
    o = join_at(L, "box_lid", root, (0, d / 2 + 0.0025, h - lh + 0.0022), pivot=(0, d / 2 + 0.0025, 0)); ctx.hs(o, {"joint": "hinge", "axis": "-x", "min": 0, "max": 105, "name": "shoe box", "feel": "lid"}); ctx.col(o, (w + 0.004, d + 0.004, 0.005), (0, -d / 2 - 0.0025, lh - 0.0025)); ctx.col(root, (w, d, h * 0.60), (0, 0, h * 0.30)); [ctx.col(root, (w, 0.004, h), (0, s * (d / 2 - 0.002), h / 2)) for s in (-1, 1)]; [ctx.col(root, (0.004, d, h), (s * (w / 2 - 0.002), 0, h / 2)) for s in (-1, 1)]; _prop(ctx, root, 0.55, "cardboard", "shoe box")

def hat_box(ctx, root, n):
    r, h = 0.190, 0.175; a, b = ctx.mat("bed_box_cream" if n % 2 == 0 else "bed_box_green"), ctx.mat("bed_leather_brown"); P = [hl.lathe("body", [(0, 0), (r - 0.002, 0), (r, 0.0015), (r, h - 0.012)], mat=a, n=64), hl.lathe("lid", [(r, h - 0.045), (r + 0.004, h - 0.0455), (r + 0.0045, h - 0.044), (r + 0.0045, h - 0.002), (r + 0.002, h), (0, h + 0.0008)], mat=a, n=64)]
    P += [hl.sphere("eyelet", 0.005, (s * (r + 0.001), 0, h * 0.55), ctx.mat("metal_brass_aged"), None, 12, (0.4, 1, 1)) for s in (-1, 1)]; P.append(hl.tube("cord", hl.catmull([(-r - 0.003, 0, h * 0.55), (-r - 0.007, -0.02, h * 0.8), (-r - 0.004, -0.02, h + 0.004), (-0.10, -0.035, h + 0.0045), (0.02, 0.02, h + 0.0045), (0.12, -0.01, h + 0.0045), (r + 0.004, 0.02, h + 0.004), (r + 0.007, 0.01, h * 0.8), (r + 0.003, 0, h * 0.55)], 5), 0.0028, mat=b, n=8)); join_at(P, "hat_box", root); ctx.col(root, (r * 1.6, r * 1.6, h), (0, 0, h / 2)); ctx.col(root, (r * 1.98, r * 0.9, h), (0, 0, h / 2)); ctx.col(root, (r * 0.9, r * 1.98, h), (0, 0, h / 2)); _prop(ctx, root, 0.7, "cardboard", "hat box")

def bin_(ctx, root, n):
    w, d, h = 0.36, 0.28, 0.22; m, le = ctx.mat("bed_canvas_bin" if n % 2 == 0 else "bed_linen_oat"), ctx.mat("bed_leather_brown"); rr = lambda k, z, q=12: [(x * k, y * k, z) for x, y in hl.rounded_rect(w, d, 0.045, 6)]; Z = np.array([rr(0.93, 0.0), rr(0.945, 0.004), rr(0.965, 0.07), rr(0.99, 0.15), rr(1.0, h - 0.045), rr(1.018, h - 0.042), rr(1.020, h - 0.004), rr(1.012, h), rr(0.996, h - 0.004), rr(0.975, 0.14), rr(0.94, 0.03)])
    for j in range(len(Z)): p = Z[j]; e = np.linalg.norm(p[:, :2], axis=1, keepdims=True); p[:, :2] *= 1 + 0.018 * noise(np.stack([p[:, 0] * 1.0, p[:, 1], p[:, 2] + n], 1), 7, 3)[:, None] * min(1, p[0, 2] / 0.05)
    P = [lattice("bin", Z, m, True, False, angle=70), np_mesh("bottom", Z[0], [list(range(Z.shape[1]))[::-1]], [(p[0], p[1]) for p in Z[0][::-1]], m), np_mesh("inside", Z[-1], [list(range(Z.shape[1]))], [(p[0], p[1]) for p in Z[-1]], m)]
    for s in (-1, 1):                                        # leather grip: both ends lie on the canvas, the middle stands off 12 mm; one rivet through each end
        y0, y1 = (_wall(Z[:8], x, h * 0.62, s) + s * 0.0021 for x in (-0.055, 0.055)); y2, y3 = (_wall(Z[:8], x, h * 0.74, s) + s * 0.0060 for x in (-0.050, 0.050)); ym = _wall(Z[:8], 0, h * 0.80, s) + s * 0.0125
        P.append(hl.sweep("grip", lighter.path(hl.catmull([(-0.055, y0, h * 0.62), (-0.050, y2, h * 0.74), (0, ym, h * 0.80), (0.050, y3, h * 0.74), (0.055, y1, h * 0.62)], 5), 0.0004), hl.rounded_rect(0.004, 0.022, 0.0015, 1), mat=le)); P += [hl.sphere("rivet", 0.0052, (x, y + s * 0.0022, h * 0.645), ctx.mat("metal_brass_aged"), None, 8, (1, 0.5, 1)) for x, y in ((-0.0545, y0), (0.0545, y1))]
    join_at(P, "bin", root); c = ("bed_knit_cream", "bed_jersey_navy", "bed_linen_rust")[n % 3]; k = 22; G = np.array([[((i / k - 0.5) * w * 0.93, (j / k - 0.5) * d * 0.92, h * 0.80 + 0.030 * (1 - (2 * i / k - 1) ** 4) * (1 - (2 * j / k - 1) ** 4) + 0.013 * noise(np.array([[i * 0.28 + n * 3, j * 0.36, 0]]), 1, 7)[0] + 0.008 * noise(np.array([[i * 0.7, j * 0.5, n + 2]]), 1, 8)[0]) for i in range(k + 1)] for j in range(k + 1)]); lattice("content", G, ctx.mat(c), angle=80).parent = root
    ctx.col(root, (w * 0.95, d * 0.95, h * 0.86), (0, 0, h * 0.43)); _prop(ctx, root, 1.1, "fabric", "storage basket")

def tote(ctx, root, n):
    le = ctx.mat(("leather_cognac", "bed_leather_brown")[n % 2]); w, d, h = 0.36, 0.135, 0.275; Z = []
    for f in (0.0, 0.02, 0.2, 0.45, 0.7, 0.9, 1.0): z = h * f; kd = 1.0 - 0.62 * f ** 1.7; kw = 0.90 + 0.10 * f; Z.append([(x * kw + 0.004 * noise(np.array([[x * 5, y * 5, z * 6]]), 1, 5)[0] * f, y * kd + 0.012 * f * math.sin(x * 9 + (1 if y > 0 else 0)) * (1 if abs(y) > d * 0.3 else 0.2), z) for x, y in hl.rounded_rect(w, d, 0.022, 4)])
    top = np.array(Z[-1]); inner = top * [0.985, 0.90, 1] + [0, 0, -0.0005]; low = np.array(Z[2]) * [0.98, 0.96, 1]; Z = np.array([*Z, inner, np.array(Z[3]) * [0.98, 0.95, 1], low]); N = Z.shape[1]; P = [lattice("bag", Z, le, True, False, angle=60), np_mesh("base", Z[0], [list(range(N))[::-1]], [(p[0], p[1]) for p in Z[0][::-1]], le), np_mesh("in", low, [list(range(N))], [(p[0], p[1]) for p in low], ctx.mat("bed_suede_tan"))]
    W = lambda x, z, s: _wall(Z[:7], x, z, s)
    for s in (-1, 1):                                        # tabs sewn flat on the wall (it leans in by 16 degrees), the round handles come out from under them. The back one stands, the front one has fallen over
        for x in (-0.085, 0.085): P.append(lattice("tab", np.array([[(x + s * e * 0.012, W(x + s * e * 0.012, z, s) + s * 0.0016, z) for e in (1, -1)] for z in (h - 0.070, h - 0.045, h - 0.020)]), le, False, False, angle=40, both=0.0030))
        a, b = ((x, W(x, h - 0.040, s) + s * 0.0050, h - 0.040) for x in (-0.085, 0.085)); c_, e_ = ((x, W(x, h, s) + s * 0.0056, h + 0.008) for x in (-0.083, 0.083)); f = lambda x, z, o: (x, W(x, z, s) + s * o, z)
        mid = [(-0.067, c_[1] + 0.009, h + 0.112), (-0.010, c_[1] * 0.5 + e_[1] * 0.5 + 0.017, h + 0.172), (0.064, e_[1] + 0.010, h + 0.116)] if s > 0 else [(-0.080, c_[1] - 0.018, h + 0.014), f(-0.070, h - 0.045, 0.0085), f(0.004, h - 0.118, 0.0066), f(0.072, h - 0.040, 0.0085), (0.081, e_[1] - 0.017, h + 0.015)]
        P.append(hl.tube("handle", lighter.path(hl.catmull([a, c_, *mid, e_, b], 6), 0.0004), 0.0048, mat=le, n=8))
    y = W(0.085, h - 0.045, -1) - 0.0046; P += [hl.tube("ring", [(0.085 + 0.012 * math.cos(a), y, h - 0.030 + 0.012 * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.0014, mat=ctx.mat("metal_brass_polished"), n=6, closed=True)]; join_at(P, "tote", root); ctx.col(root, (w * 0.95, d * 0.85, h * 0.95), (0, 0, h * 0.475)); _prop(ctx, root, 0.9, "fabric", "tote bag")

def handbag(ctx, root, n):
    le = ctx.mat(("leather_black", "bed_leather_wine", "bed_leather_brown")[n % 3]); br = ctx.mat("metal_brass_polished"); w, d, h = 0.245, 0.095, 0.170; P = [softbox("body", (w, d, h - 0.0042), 0.018, 0.022, 3, None, le, None, (0, 0, h / 2 + 0.0021), seed=n)]; f = []          # stands on its four feet, 4 mm free
    for a, (y, z) in enumerate([(d / 2 + 0.001, h - 0.055), (d / 2 + 0.002, h - 0.020), (d / 2 - 0.010, h + 0.0015), (0, h + 0.0040), (-d / 2 + 0.010, h + 0.0015), (-d / 2 - 0.0035, h - 0.018), (-d / 2 - 0.0050, h - 0.060), (-d / 2 - 0.0045, h - 0.098)]): k = 1.0 if a < 6 else (0.985 if a == 6 else 0.90); f.append([(u * w / 2 * k * 1.004, y, z - (0.012 * (1 - abs(u) ** 2.2) if a == 7 else 0)) for u in np.linspace(-1, 1, 17)[::-1]])
    P.append(lattice("flap", np.array(f), le, False, True, angle=60, both=0.0034)); P.append(hl.box("clasp", (0.034, 0.006, 0.022), (0, -d / 2 - 0.0085, h - 0.100), br, None, 0.0025, 3)); P.append(hl.tube("handle", lighter.path(hl.catmull([(-0.075, 0, h + 0.004), (-0.074, 0.002, h + 0.030), (-0.050, 0.008, h + 0.073), (0.002, 0.011, h + 0.089), (0.051, 0.007, h + 0.074), (0.074, 0.001, h + 0.030), (0.075, 0, h + 0.004)], 6), 0.0004), 0.0058, mat=le, n=8))          # leans back a little, the leather is soft by now
    P += [hl.tube("ring", [(x, 0.011 * math.cos(a), h + 0.008 + 0.011 * math.sin(a)) for a in [2 * math.pi * i / 16 for i in range(16)]], 0.0017, mat=br, n=6, closed=True) for x in (-0.075, 0.075)]
    P += [hl.sphere("foot", 0.0045, (sx * 0.09, sy * 0.028, 0.0027), br, None, 8, (1, 1, 0.6)) for sx in (-1, 1) for sy in (-1, 1)]; P.append(welt("piping", edge_loop((w, d), -h / 2 + 0.004, 0.024, 0.004, 0.0), 0.0016, None, le, None, (0, 0, h / 2)) if False else hl.tube("piping", [(x, y, 0.006) for x, y in hl.rounded_rect(w - 0.012, d - 0.012, 0.014, 4)], 0.0018, mat=le, n=6, closed=True)); join_at(P, "handbag", root); ctx.col(root, (w, d, h), (0, 0, h / 2)); _prop(ctx, root, 0.8, "fabric", "handbag")

def hat(ctx, root, n):
    m = ctx.mat(("bed_felt_camel", "bed_straw")[n % 2]); V = []; k = 64; prof = [(0.150, 0.0085), (0.1495, 0.0100), (0.130, 0.0070), (0.108, 0.0055), (0.094, 0.0065), (0.0885, 0.012), (0.0875, 0.040), (0.0855, 0.075), (0.0800, 0.098), (0.0660, 0.1085), (0.0420, 0.1060), (0.0200, 0.1000), (0.0010, 0.0980)]
    for r, z in prof:
        row = []
        for i in range(k):
            a = 2 * math.pi * i / k; c, s = math.cos(a), math.sin(a); br = np.clip((r - 0.094) / 0.056, 0, 1); cr = np.clip((z - 0.055) / 0.045, 0, 1) if r < 0.09 else 0; zz = z + br ** 1.5 * (0.012 * abs(c) ** 2 - 0.006 * max(0, -s) ** 2) - (0.026 * math.exp(-(r * c / 0.017) ** 2) * (1 if r < 0.075 else 0.4 * (r < 0.083)) * (0.55 + 0.45 * abs(s) if n % 2 == 0 else 0.25)); x = r * c * 0.90; y = r * s * 1.06; pin = cr * math.exp(-((s + 0.72) / 0.35) ** 2) * (0.013 if n % 2 == 0 else 0); row.append((x - math.copysign(pin, c) * min(1, abs(c) * 3), y, zz))
        V.append(row)
    P = [lattice("hat", np.array(V), m, True, False, angle=80, both=0.0024)]; P.append(hl.lathe("ribbon", [(0.0890, 0.0095), (0.0900, 0.0105), (0.0893, 0.034), (0.0880, 0.035)], mat=ctx.mat("bed_ribbon"), n=56)); P[-1].data.transform(Matrix.Diagonal((0.902, 1.062, 1, 1))); P.append(hl.box("bow", (0.004, 0.034, 0.022), (0.0815, 0.0, 0.0220), ctx.mat("bed_ribbon"), None, 0.0015, 2)); join_at(P, "hat", root); ctx.col(root, (0.27, 0.31, 0.012), (0, 0, 0.0075)); ctx.col(root, (0.15, 0.17, 0.09), (0, 0, 0.055)); _prop(ctx, root, 0.12, "fabric", "hat")

def belt(ctx, root, n):
    le = ctx.mat(("bed_leather_brown", "leather_black", "leather_cognac")[n % 3]); br = ctx.mat("metal_brass_aged" if n % 2 == 0 else "chrome"); pts = []; w, zc = 0.032, 0.0195; tn = (3.60, 3.28, 3.82, 3.46)[n % 4]; lo = (0.0046, 0.0051, 0.0042, 0.0049)[n % 4]                          # the coil rests on the edge of the buckle
    for i in range(97): a = i / 96 * 2 * math.pi * tn; r = 0.024 + lo * a / (2 * math.pi) * 1.08; pts.append((r * math.cos(a), r * math.sin(a), zc))
    P = [hl.sweep("strap", pts, hl.rounded_rect(0.0036, w, 0.0012, 1), mat=le, up=(0, 0, 1))]; e = pts[-1]; t = math.atan2(e[1], e[0]); B = hl.sweep("buckle", [(x, 0, z + zc) for x, z in hl.rounded_rect(0.034, 0.0350, 0.006, 3)], hl.rounded_rect(0.0036, 0.0030, 0.001, 2), mat=br, closed=True, up=(0, 1, 0)); q = hl.cyl("prong", 0.0013, 0.0325, (0, 0, 0), br, None, 0.0003, 8, axis="x"); q.data.transform(Matrix.Translation((-0.0165, 0, zc)))          # moved in the mesh, not by the object: the next line turns the mesh
    for o in (B, q): o.data.transform(Matrix.Translation((e[0] * 1.03 - math.sin(t) * 0.014, e[1] * 1.03 + math.cos(t) * 0.014, 0)) @ Matrix.Rotation(t + math.pi / 2, 4, "Z")); P.append(o)
    join_at(P, "belt", root); ctx.col(root, (0.080, 0.080, 2 * zc), (0, 0, zc)); _prop(ctx, root, 0.2, "leather", "belt")

def hamper(ctx, root, n):
    m = ctx.mat("bed_rope"); r0, r1, h = 0.185, 0.215, 0.46; p = 0.0118; k = int(h / p); prof = [(0, 0.004), (r0 - 0.01, 0.004)]
    for i in range(k):
        z = (i + 0.5) * p; f = i / k; r = r0 + (r1 - r0) * math.sin(f * 1.7) / math.sin(1.7) + 0.0016 * math.sin(i * 1.9); prof += [(min(r, prof[-1][0] - 0.0052 if i else r) + 0.0010, z - p * (0.5 if i else 0.46)), (r + 0.0052, z)]          # one corner in the groove between two turns, not two 1 mm apart
    prof += [(r + 0.0010, z + p * 0.46), (r + 0.0052, h - 0.001), (r, h + 0.002), (r - 0.0055, h - 0.001), (r - 0.006, h * 0.6), (r0 - 0.012, 0.012), (0, 0.012)]; P = [hl.lathe("hamper", prof, mat=m, n=36)]; le = ctx.mat("bed_leather_brown")          # 36 sides: 0.8 mm inside the circle, less than a pixel from 1.2 m (it stands on the floor)
    for s in (-1, 1): P.append(hl.tube("grip", hl.catmull([(s * 0.216, -0.055, h - 0.05), (s * 0.226, -0.050, h + 0.01), (s * 0.222, -0.028, h + 0.055), (s * 0.220, 0.028, h + 0.055), (s * 0.226, 0.050, h + 0.01), (s * 0.216, 0.055, h - 0.05)], 5), 0.0058, mat=m, n=8)); P.append(hl.box("tag", (0.0025, 0.05, 0.03), (s * 0.2215, 0, h * 0.72), le, None, 0.0008, 2))
    join_at(P, "hamper", root); q = 20; rr = r1 * 0.95; G = np.array([[(rr * j / 8 * math.cos(a), rr * j / 8 * math.sin(a), h * 0.86 + 0.045 * (1 - (j / 8) ** 2) + 0.022 * noise(np.array([[j * 0.4 * math.cos(a), j * 0.4 * math.sin(a), 3]]), 1.1, 4)[0]) for a in [2 * math.pi * i / 40 for i in range(40)]] for j in range(1, 9)])[::-1]; o = lattice("towel", G, ctx.mat("bed_shirt_white"), True, False, angle=90, caps=False); o.parent = root; c = np_mesh("cap", G[-1], [list(range(40))], [(p[0], p[1]) for p in G[-1]], ctx.mat("bed_shirt_white")); c.parent = root
    # a shirt sleeve hangs over the rim, front right: comes out of the heap, over the rope edge (top 0.462, outside 0.221), then straight down
    a0 = math.radians(-66); e, t = np.array([math.cos(a0), math.sin(a0), 0]), np.array([-math.sin(a0), math.cos(a0), 0]); up = np.array([0, 0, 1.0]); S = []
    for i, (r, z) in enumerate(((0.158, 0.380), (0.190, 0.437), (0.204, 0.4662), (0.216, 0.4680), (0.2275, 0.4600), (0.2300, 0.438), (0.2302, 0.390), (0.2318, 0.335), (0.2310, 0.296), (0.2325, 0.291))): wd = 0.049 - 0.0016 * i; S.append([e * (r + (0.0035 * math.sin(u * 4 + i * 0.7) + 0.0030 if i > 3 else 0.0012 * (1 - u * u))) + t * (u * wd + 0.0022 * i * (0.3 + 0.1 * i)) + up * (z + 0.004 * u * (i > 7)) for u in np.linspace(-1, 1, 7)])
    lattice("sleeve", np.array(S), ctx.mat("bed_shirt_blue"), False, False, angle=80, both=0.0034).parent = root
    ctx.col(root, (r1 * 1.5, r1 * 1.5, h * 0.9), (0, 0, h * 0.45)); ctx.col(root, (r1 * 1.95, r1 * 0.8, h * 0.9), (0, 0, h * 0.45)); ctx.col(root, (r1 * 0.8, r1 * 1.95, h * 0.9), (0, 0, h * 0.45)); _prop(ctx, root, 2.6, "fabric", "laundry basket")

def suitcase(ctx, root, n):
    m, bk, ch = ctx.mat("bed_case_shell"), ctx.mat("plastic_black"), ctx.mat("chrome"); w, d, h, z0 = 0.375, 0.235, 0.530, 0.050
    # shell: rounded box (radius 34 mm), front and back pressed into ribs 20 mm wide and 3.2 mm out or in. Nothing changes along the ribs, so they are two rows high: 1.6 k triangles, the fine net of the first version had 11 k
    r, D, X = 0.034, 0.0032, 0.0030; sg = lambda q: 0.0 if abs(q + 0.5) > 7 else (1.0 if q % 2 == 0 else -1.0); ribs = [(0.020 * q + e, D * sg(q if e > 0 else q - 1)) for q in range(-7, 8) for e in (-X, X)]
    def plan(cut, rc, rib): c = hl.rounded_rect(w - 2 * cut, d - 2 * cut, rc, 4); y = d / 2 - cut; return c[:5] + [(x, y + o * rib) for x, o in ribs[::-1]] + c[5:15] + [(x, -y - o * rib) for x, o in ribs] + c[15:]          # counter-clockwise, from the corner +x +y
    R = [(r * (1 - math.sin(a)), max(r * math.sin(a), 0.0015), 0, r * (1 - math.cos(a))) for a in np.radians([0, 30, 60, 90])] + [(0, r, 1, r + 0.012)]; R += [(c, q, b, h - z) for c, q, b, z in R[::-1]]
    G = np.array([[(x, y, z0 + z) for x, y in plan(c, q, b)] for c, q, b, z in R]); k = G.shape[1]; P = [lattice("shell", G, m, True, False, angle=60), np_mesh("under", G[0], [list(range(k))[::-1]], [(p[0], p[1]) for p in G[0][::-1]], m), np_mesh("over", G[-1], [list(range(k))], [(p[0], p[1]) for p in G[-1]], m)]; P.append(hl.tube("zip", [(x, 0, z + z0 + h / 2) for x, z in hl.rounded_rect(w + 0.001, h + 0.001, 0.034, 6)], 0.0042, mat=bk, n=6, closed=True))
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * (w / 2 - 0.045), sy * (d / 2 - 0.042); P.append(hl.cyl("fork", 0.017, 0.022, (x, y, z0 - 0.016), bk, None, 0.004, 14)); P += [hl.cyl("wheel", 0.0235, 0.0095, (x + q, y, 0.0240), bk, None, 0.0007, 20, axis="x") for q in (-0.0115, 0.002)]
    P += [hl.cyl("rod", 0.0055, 0.030, (sx * 0.075, d / 2 - 0.050, z0 + h - 0.004), ch, None, 0.0005, 10) for sx in (-1, 1)]; P.append(hl.box("grip", (0.185, 0.024, 0.020), (0, d / 2 - 0.050, z0 + h + 0.030), bk, None, 0.007, 3)); P.append(hl.tube("carry", lighter.path(hl.catmull([(-0.075, -0.010, z0 + h - 0.004), (-0.066, -0.010, z0 + h + 0.014), (0, -0.010, z0 + h + 0.019), (0.066, -0.010, z0 + h + 0.014), (0.075, -0.010, z0 + h - 0.004)], 5), 0.0004), 0.0085, mat=bk, n=10))
    # how one knows it on the belt: a ribbon round the handle, its two ends not the same length, and the leather tag that fell over the front edge. H = top of the shell
    H = z0 + h; rb = ctx.mat("bed_ribbon"); ring = [(-0.010 + 0.0096 * math.cos(a), 0.0183 + 0.0096 * math.sin(a)) for a in np.radians([-90, -30, 30, 90, 150, 205])]
    for x0, dx, Y in ((0.026, 0.010, [(-0.030, 0.0120), (-0.050, 0.0042), (-0.074, 0.0030), (-0.092, 0.0022)]), (0.030, 0.030, [(-0.028, 0.0135), (-0.040, 0.0060), (-0.052, 0.0040)])):
        L = (ring if dx < 0.02 else ring[-1:]) + Y; n_ = len(L); P.append(lattice("ribbon", np.array([[(x0 + dx * max(0, i - n_ + len(Y)) / len(Y) + e * 0.0065, y, H + z + 0.0010 * e * (i % 2)) for e in (1, -1)] for i, (y, z) in enumerate(L)]), rb, False, False, angle=80, both=0.0006))
    P.append(hl.tube("strap", [(-0.050, -0.0100, H + 0.0170), (-0.052, -0.0450, H + 0.0060), *[(-0.054 - 0.0006 * q, -0.0835 - 0.0372 * math.sin(math.radians(a)), H - 0.034 + 0.0372 * math.cos(math.radians(a))) for q, a in enumerate((8, 36, 64, 90))], (-0.056, -0.1236, H - 0.0540)], 0.0016, mat=ctx.mat("bed_leather_brown"), n=6)); P.append(hl.box("tag", (0.060, 0.0032, 0.098), (-0.0600, -0.1236, H - 0.0990), ctx.mat("bed_leather_brown"), None, 0.0008, 1, rot=(0, 5, 0))); join_at(P, "suitcase", root); ctx.col(root, (w, d, h), (0, 0, z0 + h / 2)); ctx.col(root, (w * 0.86, d * 0.86, 0.05), (0, 0, 0.025)); _prop(ctx, root, 3.4, "plastic", "suitcase")

def ottoman(ctx, root, n):
    fab, wd = ctx.mat("bed_boucle"), ctx.mat("walnut"); r, h = 0.29, 0.43; pr = hl.catmull([(r - 0.030, 0.052), (r - 0.006, 0.060), (r + 0.003, 0.090), (r + 0.008, 0.20), (r + 0.006, 0.330), (r - 0.004, 0.385), (r - 0.035, 0.414), (r - 0.11, 0.427), (0.05, 0.432)], 4); P = [hl.lathe("pouf", [(0, 0.052), *lighter.profile([(a, b) for a, b, *_ in pr], 0.0006), (0, 0.432)], mat=fab, n=48), hl.lathe("base", [(0, 0), (r - 0.034, 0), (r - 0.030, 0.003), (r - 0.030, 0.052)], mat=wd, n=48)]; P += [hl.tube("seam", [((r + 0.0045) * math.cos(a), (r + 0.0045) * math.sin(a), 0.352) for a in [2 * math.pi * i / 48 for i in range(48)]], 0.0036, mat=fab, n=6, closed=True)]; join_at(P, "ottoman", root)
    ctx.col(root, (r * 1.45, r * 1.45, h), (0, 0, h / 2)); ctx.col(root, (r * 1.95, r * 0.8, h), (0, 0, h / 2)); ctx.col(root, (r * 0.8, r * 1.95, h), (0, 0, h / 2)); ctx.fx("ottoman_seat", {"seat": True, "eye": 0.76, "name": "ottoman"}, (0, 0, h - 0.006), root); ctx.hs(root, {"soft": "sofa", "name": "ottoman"})

def hook_rail(ctx, root, n):
    w = 1.20; P = [hl.box("board", (w, 0.020, 0.088), (0, -0.0102, 0), ctx.mat("oak_furniture"), None, 0.003, 3, grain="x", seed=9)]; br = ctx.mat("metal_brass_aged")
    for i in range(6): x = -0.475 + 0.19 * i; P.append(hl.cyl("plate", 0.013, 0.003, (x, -0.0202, 0.006), br, None, 0.0006, 16, axis="y")); P.append(hl.tube("hook", lighter.path(hl.catmull([(x, -0.021, 0.006), (x, -0.040, 0.000), (x, -0.058, -0.010), (x, -0.066, 0.004), (x, -0.066, 0.022)], 5), 0.0003), 0.0042, mat=br, n=8)); P.append(hl.sphere("ball", 0.0078, (x, -0.066, 0.025), br, None, 12)); ctx.col(root, (0.010, 0.048, 0.016), (x, -0.044, 0.0))
    join_at(P, "hook_rail", root); ctx.col(root, (w, 0.02, 0.088), (0, -0.0102, 0))

def scarf(ctx, root, n):
    m = ctx.mat(("bed_shirt_check", "bed_knit_cream")[n % 2]); P = []; w0 = 0.135
    for s, L, y0 in ((-1, 0.62, 0.012), (1, 0.74, -0.012)):
        G = []
        for j in range(25):
            f = j / 24; z = 0.010 - f * L; k = 0.20 + 0.80 * min(1, (f / 0.30)) ** 0.7; row = []
            for i in range(21): u = i / 20 * 2 - 1; fold = math.sin(u * 7.5 + s) * 0.013 * (1.25 - 0.55 * f); row.append((s * 0.020 * min(1, f * 4) + u * w0 / 2 * k, y0 * min(1, f * 5) - 0.008 + fold + 0.004 * noise(np.array([[u * 2, f * 3, s]]), 1, 3)[0], z - 0.010 * (1 - f) * abs(u)))
            G.append(row)
        G = np.array(G)[::-1]; P.append(lattice("scarf", G, m, False, False, (0.1 * s, 0), 80, both=0.0024, err=0.0008)); rr = random.Random(3 + s)
        for i in range(0, 21): p = G[0, i]; P.append(hl.tube("fringe", [tuple(p), tuple(p + [rr.uniform(-0.002, 0.002), 0, -0.028]), tuple(p + [rr.uniform(-0.005, 0.005), rr.uniform(-0.003, 0.003), -0.058])], 0.0016, mat=m, n=4))
    P.append(hl.tube("loop", [(-0.028, 0.006, 0.002), (-0.012, 0.0, 0.017), (0.012, 0.0, 0.017), (0.028, -0.010, 0.002)], 0.012, mat=m, n=8)); join_at(P, "scarf", root); ctx.col(root, (0.13, 0.05, 0.64), (0, 0, -0.33)); _prop(ctx, root, 0.2, "fabric", "scarf", hang=[0, 0, 0.010])

KINDS = {"shoe_box": shoe_box, "hat_box": hat_box, "bin": bin_, "tote": tote, "handbag": handbag, "hat": hat, "belt": belt, "hamper": hamper, "suitcase": suitcase, "ottoman": ottoman, "hook_rail": hook_rail, "scarf": scarf}
def build(ctx, seed=0, kind="shoe_box", n=0): root = ctx.root("things"); KINDS[kind](ctx, root, n); return root
