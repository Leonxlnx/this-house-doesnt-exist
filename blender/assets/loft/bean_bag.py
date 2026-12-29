"""Bean bag, 0.92 m across and 0.66 m high, sewn from six gores with a round top, a handle and a double seam; heavy canvas. It has been sat in: a hollow in front, a back that stands up behind it, folds that run from the hollow into the seams, and it lies flat on the floor.
look 0 blue, 1 rust. Origin on the floor, one sits looking to -Y. Prop (mass 4.5), behaviour seat with soft beanbag: the cover gives where somebody sits."""
import math
import numpy as np
import hl
from loft_common import *
META = {"id": "bean_bag", "size": [0.94, 0.98, 0.68], "room": "f3_loft"}
GORES = 6

def build(ctx, seed=0, look=0, hollow=1.0):
    root = ctx.root("bean_bag"); cloth = ctx.mat(("loft_beanbag", "loft_beanbag_rust")[look % 2]); web = ctx.mat("loft_webbing"); Q = 14; nu, nv = GORES * Q, 32; sd = seed * 3.1 + look * 1.7; u = np.linspace(0, 2 * np.pi, nu + 1); t = np.linspace(0, 1, nv + 1)
    # outline of the filled bag: polar angle from the floor pole to the top pole
    A, T = np.meshgrid(u, t); phi = T * np.pi; r = 0.455 * np.sin(phi) ** 0.62; z = 0.300 - 0.300 * np.cos(phi); r = r * (1 - 0.30 * np.clip((z - 0.24) / 0.36, 0, 1) ** 1.35) * (1 + 0.060 * np.exp(-((z - 0.13) / 0.09) ** 2)); x, y = r * np.sin(A), r * np.cos(A)
    # the back stands up, the front is pressed down
    k = np.clip((z - 0.18) / 0.42, 0, 1); back = np.clip(y / 0.36, -1, 1); y = y + 0.085 * k ** 1.5; z = z + 0.115 * k ** 1.8 * np.clip(back, 0, 1) ** 1.2 - 0.030 * k * np.clip(-back, 0, 1)
    d2 = (x / 0.225) ** 2 + ((y + 0.060) / 0.235) ** 2; z = z - hollow * 0.190 * np.exp(-d2 ** 1.25 * 0.95) * np.clip(k * 2.2, 0, 1); ring = np.exp(-((np.sqrt(d2) - 1.45) / 0.42) ** 2) * np.clip(k * 2, 0, 1); z = z + hollow * 0.022 * ring; x = x * (1 + 0.030 * ring)
    P = np.stack([x.ravel(), y.ravel(), z.ravel()], 1); s = np.array([sd, sd * 0.6, 0.0]); Ak, kz = A.ravel(), T.ravel(); out = np.stack([np.sin(Ak), np.cos(Ak), 0 * Ak], 1); low = np.clip(1 - P[:, 2] / 0.10, 0, 1); body = np.sin(np.clip(kz, 0, 1) * np.pi) ** 0.8
    # seams pull in, the panels between them bulge; folds from the hollow down the sides, crumples above the floor
    g = (Ak * GORES / (2 * np.pi) + 0.5) % 1.0; seam = np.minimum(g, 1 - g) * 2 * np.pi / GORES * np.maximum(np.hypot(P[:, 0], P[:, 1]), 0.03); pull = 0.0085 * np.exp(-seam / 0.016) - 0.0040 * np.exp(-((seam - 0.045) / 0.030) ** 2)
    wav = noise(np.stack([Ak * 5.2 + sd, P[:, 2] * 3.0, 0 * Ak + sd], 1), 1, 3) * 0.0120 + noise(P + s, 6.0, 5) * 0.0095 + noise(P + s, 15, 6) * 0.0032; fold = creases(np.stack([Ak * 1.5 + 0.5 * P[:, 2] + sd, P[:, 2] * 1.1, 0 * Ak + sd], 1), (2.1, 2.4, 1), 7, 0.24) * 0.0150 + creases(P + s, (6, 6, 9), 9, 0.18) * 0.0055
    pucker = np.sin(P[:, 2] * 260 + 5 * noise(P + s, 7, 11)) * 0.0014 * np.exp(-seam / 0.012) * body; crumple = low * noise(np.stack([Ak * 11 + sd, P[:, 2] * 14, 0 * Ak], 1), 1, 13) * 0.0100
    P = P + out * ((wav - fold - pull + pucker + crumple) * body)[:, None]; P[:, 2] += (0.6 * wav - 0.7 * fold) * np.clip(kz - 0.45, 0, 1) * 1.6 * (kz < 0.995); P[:, 2] = np.maximum(P[:, 2], 0.0) ; flat_ = P[:, 2] < 0.012; P[flat_, 2] = 0.0008 + 0.25 * P[flat_, 2]
    G = P.reshape(nv + 1, nu + 1, 3); G[:, -1] = G[:, 0]; V, idx = [], np.zeros((nv + 1, nu + 1), int)
    for j in range(nv + 1):
        for i in range(nu + 1):
            if j in (0, nv): 
                if i == 0: V.append(tuple(G[j].mean(0)))
                idx[j, i] = len(V) - 1
            elif i == nu: idx[j, i] = idx[j, 0]
            else: idx[j, i] = len(V); V.append(tuple(G[j, i]))
    vlen = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G.mean(1) * 0 + G[:, 0], axis=0), axis=1))]); F, U = [], []
    for j in range(nv):
        w = 0.5 * (np.hypot(G[j, :, 0], G[j, :, 1]) + np.hypot(G[j + 1, :, 0], G[j + 1, :, 1]))
        for i in range(nu):
            q = [idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]]; c = (i // Q + 0.5) * Q; uv = lambda jj, ii: ((ii - c) * 2 * np.pi / nu * max(np.hypot(*G[jj, ii % nu, :2]), 0.004) + (i // Q) * 0.61, vlen[jj]); co = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; a = [(q[m], uv(*co[m])) for m in range(4)]; a = [p for m, p in enumerate(a) if p[0] != a[m - 1][0]]
            if len(a) > 2: a = a[::-1]; F.append(tuple(p[0] for p in a)); U += [tuple(map(float, p[1])) for p in a]
    skin = np_mesh("bean_bag_cover", V, F, U, cloth, root, angle=80); ctx.hs(skin, {"behavior": "seat", "soft": "beanbag"})
    # piping on the seams, round patch and handle at the top
    S = [hl.tube("piping", [tuple(G[j, i * Q + Q // 2] + np.array([math.sin(u[i * Q + Q // 2]), math.cos(u[i * Q + Q // 2]), 0.35]) * 0.0006) for j in range(3, nv - 1)], 0.0026, mat=cloth, n=6) for i in range(GORES)]; topc = np.array(G[nv].mean(0)); j = nv - 2; nrm = np.cross(G[j, nu // 4] - topc, G[j, 0] - topc); nrm /= np.linalg.norm(nrm); nrm *= 1 if nrm[2] > 0 else -1; nrm = Vector([float(a) for a in nrm]); q = nrm.to_track_quat("Z", "Y").to_matrix().to_4x4(); M = Matrix.Translation([float(a) for a in topc + np.array(nrm) * 0.004]) @ q
    S.append(tilt(hl.lathe("patch", [(0, 0.0042), (0.030, 0.0040), (0.052, 0.0022), (0.0555, 0.0006), (0.0550, -0.0040)][::-1], (0, 0, 0), cloth, None, 36), M)); S.append(tilt(hl.tube("stitch", [(0.0490 * math.cos(2 * math.pi * i / 40), 0.0490 * math.sin(2 * math.pi * i / 40), 0.0032) for i in range(40)], 0.0007, mat=web, n=5, closed=True), M))
    path = hl.catmull([(-0.075, 0, 0.0035), (-0.050, 0, 0.0055), (-0.030, 0, 0.0240), (0.004, 0, 0.0330), (0.034, 0, 0.0230), (0.052, 0, 0.0055), (0.078, 0, 0.0035)], 5); S.append(tilt(strip("handle", path, [(-(path[min(i + 1, len(path) - 1)][2] - path[max(i - 1, 0)][2]), 0, path[min(i + 1, len(path) - 1)][0] - path[max(i - 1, 0)][0]) for i in range(len(path))], 0.030, 0.0022, web), M))
    [S.append(tilt(hl.box("bar_tack", (0.004, 0.026, 0.0008), (x_, 0, 0.0066), cloth, None, 0.0002, 1), M)) for x_ in (-0.066, 0.068)]; one(S, "bean_bag_trim", root); top = float(np.min([p[2] for p in V if abs(p[0]) < 0.05 and abs(p[1] + 0.06) < 0.05 and p[2] > 0.1]))
    ctx.col(root, (0.80, 0.80, top - 0.008), (0, 0.0, (top - 0.008) / 2 + 0.0002)); ctx.col(root, (0.56, 0.20, 0.30), (0, 0.250, top + 0.135), (-10, 0, 0)); [ctx.col(root, (0.13, 0.46, 0.16), (s_ * 0.315, 0.02, top + 0.055), (0, s_ * 8, 0)) for s_ in (-1, 1)]
    ctx.fx("seat_1", {"seat": True, "eye": 0.68, "name": "bean bag"}, (0, -0.060, top + 0.006), root); ctx.hs(root, {"prop": True, "mass": 4.5, "mat": "fabric", "collider": "compound", "name": "bean bag", "soft": "beanbag"}); return root
