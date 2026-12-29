"""Upholstered platform bed: tall headboard with upright channels in oat linen, padded rails, oak feet, slats, mattress with a fitted percale sheet.
size "king" (mattress 1.93 x 2.03) or "queen" (1.52 x 2.03). Origin: floor, middle of the footprint; the head end is +Y (its back is the wall plane minus 5 mm at y = HEAD), the foot faces -Y.
Bedding and pillows are separate assets with the same origin: bedroom/bedding, bedroom/bed_pillow. Numbers shared by all of them: bed_spec.py."""
import math
import numpy as np
import hl
from bed_common import block, join_at, noise, np_mesh, simdata, softbox, thread
from bed_spec import BOARD_H, FOOT_Y, HEAD, MAT, MAT_L, MAT_LOW, RAIL_H, RAIL_LOW, RAIL_T, TOP, spec
META = {"id": "bed_king", "size": [2.08, 2.20, 1.42], "room": "f2_primary"}

def _headboard(ctx, W, fabric, channels):
    """Channels run up the front and roll over the top edge. The cover is taut and smooth, what one sees is its weave; only right at the seams it puckers, 5 to 10 mm long, every 2 to 4 cm."""
    hw = W / 2; t0, bulge, R = 0.052, 0.0325, 0.030; zb, zt = 0.135, BOARD_H; pitch = W / channels; k = 10; X = []
    for c in range(channels):
        for i in range(k if c < channels - 1 else k + 1): X.append(-hw + pitch * (c + 0.5 - 0.5 * math.cos(math.pi * (i / k)) ))
    X = np.array(X); Zs = np.concatenate([np.linspace(zb, zt - 0.10, 44), np.linspace(zt - 0.075, zt - R, 4)]); path = [(HEAD - t0, z, 0, -1, 0.0) for z in Zs]          # y, z, normal
    for a in np.linspace(0, math.pi / 2, 7)[1:]: path.append((HEAD - t0 + R * (1 - math.cos(a)), zt - R + R * math.sin(a), math.sin(a), -math.cos(a), 0.0))
    path += [(HEAD - 0.010, zt, 1, 0, 0), (HEAD - 0.004, zt - 0.006, 0.7, 0.7, 0), (HEAD - 0.002, zt - 0.05, 0, 1, 1)]
    ph = np.array(path); acc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ph[:, 0]), np.diff(ph[:, 1])))]); m = len(ph)
    x, s = np.meshgrid(X, acc); f = ((x + hw) / pitch) % 1; f = np.where(np.isclose(x, hw), 1, f); t = np.abs(f * 2 - 1); seam = (1 - t) * pitch / 2; c = np.minimum(((x + hw) / pitch).astype(int), channels - 1)
    P3 = np.stack([x.ravel(), s.ravel(), c.ravel() * 3.1], 1); pk = noise(P3, (3, 33, 1), 3).reshape(x.shape); fold = np.exp(-seam / 0.0065) * np.clip(seam / 0.002, 0, 1)
    h = bulge * (1 - t ** 2) * (1 + 0.05 * noise(P3, (1, 1.7, 1), 5).reshape(x.shape)) + 0.0009 * pk * fold          # an arc: its flanks stay under 41 degrees, so the front is ONE piece of the light map (before: 60 narrow ones, bright and dark flakes in the seams)
    h *= np.clip((m - 1 - np.arange(m)) / 3, 0, 1)[:, None]; low = np.clip(s / 0.03, 0, 1) ** 0.5; h = h * (0.35 + 0.65 * low)
    V = np.stack([x, ph[:, 0][:, None] + ph[:, 3][:, None] * h, ph[:, 1][:, None] + ph[:, 2][:, None] * h], 2); n = len(X) - 1; F, UV = [], []
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(h[5])))])
    for j in range(m - 1):
        for i in range(n): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * (n + 1) + b for a, b in q]); UV += [(arc[b], s[a, b]) for a, b in q]
    P = [np_mesh("channels", V.reshape(-1, 3), F, UV, fabric)]
    slab = softbox("slab", (W - 0.004, t0 + 0.004, zt - zb - 0.012), 0.010, 0.09, 2, None, fabric, None, (0, HEAD - (t0 + 0.004) / 2 - 0.001, (zb + zt) / 2 - 0.004), seed=4); P.append(slab)          # sides and back
    for sx in (-1, 1): P.append(thread("side_w", [(sx * (hw - 0.002), HEAD - t0 - 0.001, z) for z in np.linspace(zb + 0.01, zt - R, 24)] + [(sx * (hw - 0.002), HEAD - t0 + R * (1 - math.cos(a)), zt - R + R * math.sin(a)) for a in np.linspace(0.2, math.pi / 2, 6)], 0.0032, fabric, 6))
    return P

def _rails(W, y1, fabric):
    """Padded rails in one piece: the cover runs up one side, round both corners of the foot end and back. Foam gives a full face and a big rounded edge; a sewn seam before each corner, three small pleats below it."""
    hw, h, zc, Rc = W / 2, RAIL_H - RAIL_LOW, (RAIL_H + RAIL_LOW) / 2, 0.046; ro, ri = 0.024, 0.012; T = RAIL_T; hh = h / 2; yc = FOOT_Y + Rc; xc = hw - Rc; St = []                 # stations: (kind, x or y or angle)
    side = np.concatenate([[y1 - 0.0005, y1 - 0.02], np.linspace(y1 - 0.06, yc + 0.045, 38), [yc + 0.022, yc + 0.012, yc + 0.0085, yc + 0.0065, yc + 0.0045, yc]]); arc = np.linspace(0, math.pi / 2, 11)[1:-1]; front = np.linspace(-xc, xc, 42)
    St += [("s", -1, y) for y in side] + [("a", -1, a) for a in arc] + [("f", 0, x) for x in front] + [("a", 1, a) for a in arc[::-1]] + [("s", 1, y) for y in side[::-1]]
    sec = [(ro - ro * math.cos(a), hh - ro + ro * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)] + [(T * 0.55, hh)] + [(T - ri + ri * math.sin(a), hh - ri + ri * math.cos(a)) for a in np.linspace(0, math.pi / 2, 4)]; sec += [(T, 0.0)] + [(o, -z) for o, z in sec[::-1]] + [(0.0, z) for z in np.linspace(-hh + ro, hh - ro, 9)[1:-1]]
    V, L = [], [0.0]; prev = None
    for kind, s, q in St:
        acc = L[-1]
        for o, z in sec:
            f = max(0.0, 1 - o / 0.030); full = 0.0085 * f * (1 - min(1, abs(z) / hh) ** 2.4) * (1 + 0.16 * float(noise(np.array([[acc * 3.1 if prev is None else L[-1] * 3.1, z * 3, s]]), 1, 7)[0])); seam = 0.0028 * math.exp(-(((q - yc - 0.0065) / 0.0022) ** 2)) * f if kind == "s" else 0.0; dz = 0.0
            if kind == "a" and z < -hh + 0.002: dz = -0.0042 * abs(math.sin(q * 6)) * min(1, o / 0.006) * max(0.0, 1 - o / 0.050)          # pleats of the underside
            d = o - full + seam
            if kind == "s": x, y = s * (hw - d), max(q, yc + (d - Rc)) if d > Rc else q
            elif kind == "f": x, y = max(-xc + (d - Rc), min(xc - (d - Rc), q)) if d > Rc else q, FOOT_Y + d
            else: x, y = (s * (xc + (Rc - d) * math.cos(q)), yc - (Rc - d) * math.sin(q)) if d <= Rc else (s * (xc - (d - Rc)), yc + (d - Rc))
            V.append((x, y, zc + z + dz))
        P0 = np.array(V[-len(sec) + 1]); L.append(L[-1] + (0 if prev is None else float(np.linalg.norm(P0 - prev)))); prev = P0
    L = L[1:]; n, m = len(sec), len(St); a = np.array(sec); pl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([a, a[:1]]), axis=0), axis=1))]); F, UV = [], []
    for i in range(m - 1):
        for j in range(n): k = (j + 1) % n; F.append([i * n + j, (i + 1) * n + j, (i + 1) * n + k, i * n + k]); UV += [(L[i], -pl[j]), (L[i + 1], -pl[j]), (L[i + 1], -pl[j + 1]), (L[i], -pl[j + 1])]
    F += [list(range(n)), [(m - 1) * n + j for j in range(n)][::-1]]; UV += [(0, 0)] * (2 * n); low = len(sec) - 8                                        # low: the lower outer edge, where the cord runs
    O = [np_mesh("rails", V, F, UV, fabric, angle=70)]; O.append(thread("rail_cord", [V[i * n + low] for i in range(1, m - 1)], 0.0022, fabric, 6)); return O

def _mattress(size, W, mat):
    """Quilted mattress in its fitted sheet: upright corners of 7 cm radius, upper edge 4.5 cm (the same form the duvet was simulated on), sides that bulge against the rails, gathers at the corners, hollows under the pillows."""
    h = TOP - MAT_LOW; hw, hl2, hh = W / 2, MAT_L / 2, (TOP - MAT_LOW) / 2; rv, re = 0.070, 0.045; d = simdata("bed_" + size); pr, M = d["press"], d["meta"]["press"]; yc = (MAT[0] + MAT[1]) / 2
    def press(x, y):
        a, b = (x - M["x0"]) / M["step"], (y + yc - M["y0"]) / M["step"]; i, j = np.clip(np.floor(a).astype(int), 0, pr.shape[1] - 2), np.clip(np.floor(b).astype(int), 0, pr.shape[0] - 2); s, t = np.clip(a - i, 0, 1), np.clip(b - j, 0, 1)
        return ((pr[j, i] * (1 - s) + pr[j, i + 1] * s) * (1 - t) + (pr[j + 1, i] * (1 - s) + pr[j + 1, i + 1] * s) * t) * (b > -1)
    def form(P):
        q = P.copy(); z = P[:, 2] / hh; low = z < -1 + re / hh * 1.05
        for k, L in ((0, hw), (1, hl2)): i = L - np.abs(q[:, k]); e = low & (i < re) ; q[e, k] = np.sign(q[e, k]) * (L - 0.22 * i[e])          # below only a small radius: no dark slit above the rails
        a, b = np.abs(q[:, 0]) - (hw - rv), np.abs(q[:, 1]) - (hl2 - rv); c = (a > 0) & (b > 0); f = np.maximum(a[c], b[c]) / np.maximum(np.hypot(a[c], b[c]), 1e-9); q[c, 0] = np.sign(q[c, 0]) * (hw - rv + a[c] * f); q[c, 1] = np.sign(q[c, 1]) * (hl2 - rv + b[c] * f)
        u, v = np.minimum(np.abs(P[:, 0]) / hw, 1), np.minimum(np.abs(P[:, 1]) / hl2, 1); side = np.maximum(u ** 40, v ** 40); belly = np.clip(1 - np.abs(z) ** 2.6, 0, 1) * side; bump = 0.0065 * belly * (1 + 0.35 * noise(P, (2.4, 2.4, 0.1), 5)); r = np.hypot(q[:, 0] / hw, q[:, 1] / hl2) + 1e-9
        on_x = u ** 40 > v ** 40; q[:, 0] += np.sign(P[:, 0]) * bump * on_x; q[:, 1] += np.sign(P[:, 1]) * bump * ~on_x * 0.55
        cu, cv = hw - np.abs(P[:, 0]), hl2 - np.abs(P[:, 1]); corner = np.exp(-(cu + cv) / 0.11); al = np.where(on_x, P[:, 1], P[:, 0]); g = np.sin(al * 135 + 3 * noise(P, (6, 6, 2), 3)) * corner * side * 0.0042 * np.clip(0.95 - z, 0, 1) * np.clip(1.25 + z, 0, 1); q[:, 0] += np.sign(P[:, 0]) * g * on_x; q[:, 1] += np.sign(P[:, 1]) * g * ~on_x      # gathers of the elastic
        top = np.clip(z, 0, 1) ** 6; pull = 1 - np.abs(noise(P + [0.13 * P[:, 1].mean(), 0, 0], (3.2, 9.5, 1), 9)) / 0.20; q[:, 2] += top * (0.0030 * (1 - u ** 6) * (1 - v ** 6) - 0.0030 + 0.0011 * noise(P, (4, 6, 1), 7) + 0.0022 * np.clip(pull, 0, 1) ** 1.6 * np.clip((P[:, 1] - 0.1) / 0.3, 0, 1) - press(q[:, 0], q[:, 1])); return q
    return softbox("mattress", (W, MAT_L, h), re, 0.040, 4, form, mat, skip="-z")

def build(ctx, size="king", fabric="bed_upholstery", seed=0):
    S = spec(size); W, wm = S["frame"], S["mattress"]; root = ctx.root("bed_king"); fab, oak = ctx.mat(fabric), ctx.mat("oak_furniture"); hw = W / 2; P = _headboard(ctx, W, fab, S["channels"])
    zc = (RAIL_H + RAIL_LOW) / 2; y1 = HEAD - 0.056
    P += _rails(W, y1, fab)
    hl.update(); join_at(P, "bed_frame", root)
    F = []; q = lambda w, d, x, y, z: [(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z)]
    for i, (sx, y) in enumerate([(-1, FOOT_Y + 0.085), (1, FOOT_Y + 0.085), (-1, HEAD - 0.09), (1, HEAD - 0.09)]): F.append(block("foot", q(0.044, 0.044, sx * (hw - 0.075), y, 0.0), q(0.066, 0.066, sx * (hw - 0.082), y, RAIL_LOW + 0.003), oak, None, bev=0.003, seed=i))
    join_at(F, "bed_feet", root)
    B = [hl.box("ledge", (wm + 0.05, 0.060, 0.022), (0, y, 0.300), oak, None, 0.002, seed=1) for y in (FOOT_Y + RAIL_T + 0.05, y1 - 0.05)]
    for i in range(11): B.append(hl.box("slat", (wm + 0.06, 0.085, 0.018), (0, FOOT_Y + 0.17 + i * 0.185, 0.313), oak, None, 0.0015, 1, seed=10 + i))
    B.append(hl.box("beam", (0.045, y1 - FOOT_Y - 0.12, 0.070), (0, (y1 + FOOT_Y) / 2, 0.267), oak, None, 0.002, seed=3)); B += [hl.cyl("post", 0.018, 0.232, (0, y, 0), ctx.mat("metal_black"), None, 0.001, 16) for y in (-0.35, 0.35)]
    join_at(B, "bed_slats", root)
    m = _mattress(size, wm, ctx.mat("bed_percale_white")); m.parent = root; m.location = (0, (MAT[0] + MAT[1]) / 2, (TOP + MAT_LOW) / 2)
    ctx.hs(root, {"soft": "bed", "name": "bed"})
    sink = 0.0185; ym = 0.42; ctx.col(root, (wm, ym - MAT[0], TOP - 0.30), (0, (ym + MAT[0]) / 2, (TOP + 0.30) / 2)); ctx.col(root, (wm, MAT[1] - ym, TOP - sink - 0.30), (0, (MAT[1] + ym) / 2, (TOP - sink + 0.30) / 2))          # lower under the pillows, which press that far into it
    ctx.col(root, (W, y1 - FOOT_Y, RAIL_H - RAIL_LOW), (0, (y1 + FOOT_Y) / 2, zc)); ctx.col(root, (W, 0.085, BOARD_H - 0.135), (0, HEAD - 0.045, (BOARD_H + 0.135) / 2))
    for i, (sx, y) in enumerate([(-1, 0.05), (-1, -0.62), (1, 0.05), (1, -0.62)]): ctx.fx(f"bed_seat_{i}", {"seat": True, "eye": 0.72, "name": "bed"}, (sx * (wm / 2 - 0.25), y, TOP + 0.045), root, (0, 0, 90 * sx))
    for i, sx in enumerate((-1, 1)): ctx.fx(f"bed_lie_{i}", {"seat": True, "lie": True, "eye": 0.17, "name": "bed"}, (sx * wm * 0.25, 0.60, TOP + 0.10), root)
    return root
