"""Pillows of the made bed, simulated by _sim/pillows.mjs: filled, leaned on the headboard and on each other, resting on mattress and duvet. Each is a prop whose origin is its middle
and whose shape already is the resting one: place it with the rotation of the bed at pose(size, piece) (bed frame). piece: one of PIECES[size]."""
import math
import numpy as np
import hl
from bed_common import bag_index, grid_normals, join_at, np_mesh, pillow_surface, simdata, thin
META = {"id": "bed_pillow", "size": [0.9, 0.3, 0.5], "room": "f2_primary"}
PIECES = {"king": {"euro_l": ("bed_linen_sage", 0.040), "euro_r": ("bed_linen_sage", 0.040), "sleep_l": ("bed_percale_white", 0), "sleep_r": ("bed_percale_white", 0), "lumbar": ("bed_linen_rust", 0)},
          "queen": {"sleep_l": ("bed_percale_white", 0), "sleep_r": ("bed_percale_white", 0), "square": ("bed_linen_blue", 0)}}          # cloth, width of the flange of a sham

def _shape(size, piece):
    d = simdata("bed_" + size); f, b = d[piece + "_f"], d[piece + "_b"]; k = d["meta"]["pillows"][piece]; return np.concatenate([f.reshape(-1, 3), b[1:-1, 1:-1].reshape(-1, 3)]), f.shape[1] - 1, f.shape[0] - 1, k["w"], k["d"]

def _case_end(size, piece, c0, mat, t=0.0007):
    """The open end of a pillow case: front and back of the loose cloth beyond the filling, each with its inner side and a 4 cm hem."""
    d = simdata("bed_" + size); M = d["meta"]["pillows"][piece]; st, dd = np.array(M["case"]), M["d"]; P = []; mid = (d[piece + "_cf"] + d[piece + "_cb"]) / 2; face = (d[piece + "_f"] - d[piece + "_b"]).mean((0, 1)); face /= np.linalg.norm(face)
    for q, k in enumerate(("_cf", "_cb")):
        G = d[piece + k] - c0; N = grid_normals(G); N *= 1 if (N @ face).mean() * (1 if q == 0 else -1) > 0 else -1; h = np.where(np.isclose(st, st[4]), -0.0006, np.where(st > st[4], 0.0005, 0))[:, None, None]; O = G + N * (t + h); I = G - N * t; R = np.concatenate([O, I[::-1]]); m, n = R.shape[0] - 1, R.shape[1] - 1
        s = np.concatenate([st, 2 * st[-1] - st[::-1]]); v = np.linspace(0, dd, n + 1); F, UV = [], []; c = np.cross(R[1, n // 2] - R[0, n // 2], R[0, n // 2 + 1] - R[0, n // 2]) @ N[0, n // 2] > 0
        for j in range(m):
            for i in range(n): e = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]; e = e if c else e[::-1]; F.append([a * (n + 1) + b for a, b in e]); UV += [(s[a] + 0.9 + 0.31 * q, v[b]) for a, b in e]
        P.append(np_mesh("case_end", R.reshape(-1, 3), F, UV, mat, angle=140))
    return P

def pose(size, piece):
    P = _shape(size, piece)[0]; return (P.min(0) + P.max(0)) / 2

def colliders(size, piece, nx=5, ny=4):
    """Boxes along the middle surface of the pillow (centre, axes, sizes). A hull would reach into the neighbours, because leaning pillows are bent round each other."""
    d = simdata("bed_" + size); f, b = d[piece + "_f"].astype(float), d[piece + "_b"].astype(float); P = _shape(size, piece)[0]; c0 = (P.min(0) + P.max(0)) / 2; f, b = f - c0, b - c0; M = (f + b) / 2; m, n = M.shape[0] - 1, M.shape[1] - 1; out = []; box_ = (P - c0).min(0), (P - c0).max(0)
    for j in range(ny):
        for i in range(nx):
            a, e, g, h = round(m * (0.06 + 0.88 * j / ny)), round(m * (0.06 + 0.88 * (j + 1) / ny)), round(n * (0.05 + 0.90 * i / nx)), round(n * (0.05 + 0.90 * (i + 1) / nx)); Q = M[a:e + 1, g:h + 1]; u = (Q[:, -1] - Q[:, 0]).mean(0); v = (Q[-1] - Q[0]).mean(0); w = np.cross(u, v); w /= np.linalg.norm(w); lu = np.linalg.norm(u); u /= lu; v = np.cross(w, u)
            c = Q.reshape(-1, 3).mean(0); s = 1 if ((f - b)[a:e + 1, g:h + 1].reshape(-1, 3) @ w).mean() > 0 else -1; top, low = (((G[a:e + 1, g:h + 1].reshape(-1, 3) - c) @ w * s) for G in (f, b)); hi, lo = float(np.percentile(top, 8)), float(np.percentile(low, 92))          # the slab that fits between both sides
            if hi - lo < 0.012: hi, lo = (hi + lo) / 2 + 0.006, (hi + lo) / 2 - 0.006
            c, A, z = c + w * s * (hi + lo) / 2, np.stack([u, v, w], 1), np.array([lu * 0.96, float(np.linalg.norm((Q[-1] - Q[0]).mean(0))) * 0.96, (hi - lo) * 0.85])
            for _ in range(12):                              # no corner below the pillow or behind it
                e = np.abs(A) @ z / 2
                if c[2] - e[2] >= box_[0][2] and c[1] + e[1] <= box_[1][1]: break
                z = z * [1, 0.88, 0.92]
            out.append((c, A, tuple(map(float, z))))
    return out

def euler(R): return [math.degrees(a) for a in (math.atan2(R[2, 1], R[2, 2]), -math.asin(max(-1, min(1, R[2, 0]))), math.atan2(R[1, 0], R[0, 0]))]

def build(ctx, size="king", piece="lumbar", mat=None, keep=0.36):
    P, n, m, w, d = _shape(size, piece); cloth, fl = PIECES[size][piece]; root = ctx.root("bed_pillow"); c0 = (P.min(0) + P.max(0)) / 2; P = P - c0; seed = hl.stable(size, piece) % 97; front, back = bag_index(m, n)
    o = pillow_surface(P, n, m, front, back, ctx.mat(mat or cloth), name="pillow_body", flange=fl, welt_r=0.0019 if piece in ("lumbar", "square") else 0.0013, seed=seed, shift=(seed * 0.013, seed * 0.007), w=w, d=d); thin(o, keep)
    if simdata("bed_" + size)["meta"]["pillows"][piece].get("open"): o = join_at([o, *_case_end(size, piece, c0, ctx.mat(mat or cloth))], "pillow_body")
    o.parent = root; ctx.hs(root, {"prop": True, "mass": round(1.9 * w * d, 2), "mat": "fabric", "collider": "compound", "friction": 1.1, "name": "pillow"})
    for c, A, z in colliders(size, piece): ctx.col(root, z, tuple(map(float, c)), euler(A))
    return root
