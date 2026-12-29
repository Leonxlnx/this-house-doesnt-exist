"""Linen table runner lying along X, both ends hang over the edge of the table. Origin on the table top, centre. Params: length of the table, width.
Sewn like a real one: a hem all round (13 mm on the sides, 26 mm at the ends, half a millimetre thicker than the cloth) with the ditch of the seam beside it, creases where it lay folded in the
drawer, long sides that are no ruler and lift off the wood here and there, ends that roll over the edge in a soft bend, fall straight and open into shallow folds towards the hem.
Under the things that stand on it (the middle 24 cm) it stays below 2.6 mm: that is the height of its collision box."""
import math
import numpy as np
import hl
from living_common import noise, np_mesh
META = {"id": "runner", "size": [2.44, 0.36, 0.20], "room": "f1_dining"}
HEM, END, SEAM, FOLD, THICK, R = 0.013, 0.026, 0.0026, 0.0045, 0.0011, 0.0135        # hem at the sides, at the ends; the ditch of the seam; half width of a crease; the cloth; the bend over the edge

def build(ctx, seed=0, length=2.40, width=0.36, hang=0.19, cloth="liv_linen_oat"):
    root = ctx.root("runner"); flat = length / 2 + 0.0072 - R; arc = math.pi / 2 * R; S = flat + arc + hang; e = HEM / width; f = SEAM / width; marks = [q * S / 3 for q in (-2, -1, 1, 2)]           # folded in half, then in three
    lines = [m + d for m in marks for d in (-FOLD, 0.0, FOLD)]; top = sorted([v for v in np.linspace(-flat, flat, 27) if all(abs(v - m) > 0.024 for m in marks)] + lines)
    out = [*(flat + arc * k / 5 for k in (1, 2, 3, 4)), *(flat + arc + (hang - END - SEAM) * k / 6 for k in range(7)), S - END, S]
    s = np.array([-v for v in out[::-1]] + top + out); inner = np.linspace(-0.5 + e + f, 0.5 - e - f, 13); t = np.array([-0.5, -0.5 + e, *inner, 0.5 - e, 0.5]); n, m = len(s), len(t)

    def sheet(s, t, off):
        """The surface over the unrolled cloth, off = distance from its underside."""
        A, Q = (v.ravel() for v in np.meshgrid(s, t, indexing="ij")); G, B, Y = np.abs(A), np.where(A > 0, 1.0, -1.0), Q * width; P = np.stack([A + seed, Y, A * 0], 1); near = lambda x, y: np.abs(x - y) < 1e-6
        side, last = np.abs(Q) > 0.5 - e - 1e-6, G > S - END - 1e-6; ditch = (near(np.abs(Q), 0.5 - e - f) & (G < S - END - SEAM + 1e-6)) | (near(G, S - END - SEAM) & (np.abs(Q) < 0.5 - e))
        hem = np.where(side | last, 0.0005, np.where(ditch, -0.0003, 0.0)) if off else 0.0; edge = np.clip((np.abs(Q) - 0.34) / 0.13, 0, 1) ** 1.6; calm = np.clip((G - 0.10) / 0.12, 0.2, 1.0)
        lift = 0.0005 + hem + 0.00055 * np.clip(noise(P, (8.5, 5, 1), 3) + 0.35, 0, 1.2) * calm + sum(0.0006 * np.clip(1 - np.abs(A - q) / FOLD, 0, 1) for q in marks) + edge * 0.0050 * np.clip(noise(P, (5.2, 1.5, 1), 11) + 0.1, 0, 1) * np.clip((flat - G) / 0.03, 0, 1) + off
        yy = Y + 0.0032 * noise(P, (2.6, 0.7, 1), 21) * np.abs(Q) * 2; X, Z = G.copy(), lift.copy(); a = (G > flat) & (G < flat + arc - 1e-9); th = (G - flat) / R
        X[a] = flat + np.sin(th[a]) * (R + lift[a]); Z[a] = -R + np.cos(th[a]) * (R + lift[a]); h = G >= flat + arc - 1e-9; d = np.clip((G - flat - arc) / hang, 0, 1); ph = np.where(B > 0, 0.55, 2.35)
        wave = np.sin(Q * 8.6 + ph) + 0.42 * np.sin(Q * 17.0 + 2.1 * ph) + 0.25 * edge * np.sin(3 * ph + 5 * Q); w = d ** 1.3
        X[h] = (flat + R + lift + w * (0.0165 + 0.0140 * wave))[h]; Z[h] = (-R - d * hang + w * (0.0028 * wave + 0.0020 * np.sin(Q * 5 + ph)))[h]; yy[h] = (yy * (1 - 0.035 * w) + 0.0040 * B * w)[h]
        return np.stack([B * X, yy, Z], 1), np.stack([Y, A], 1)
    V, UV = sheet(s, t, THICK); W, UW = sheet(s, t, 0.0); F, uv, seam = [], [], []; P = np.concatenate([V, W]); T = np.concatenate([UV, UW]); k = n * m; at = lambda i, j: i * m + j
    add = lambda *c, mat=0: (F.append(c), uv.extend(T[list(c)]), seam.append(mat)); r0 = list(np.where(np.abs(np.abs(s) - (S - END - SEAM)) < 1e-6)[0])
    for i in range(n - 1):
        for j in range(m - 1): add(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1), mat=int((j in (1, m - 3) and r0[0] <= i < r0[1]) or (i in (r0[0] - 1, r0[1]) and 1 <= j < m - 2)))     # the ditch of the seam is one tone deeper
        add(k + at(i, 0), k + at(i + 1, 0), at(i + 1, 0), at(i, 0)); add(at(i, m - 1), at(i + 1, m - 1), k + at(i + 1, m - 1), k + at(i, m - 1))                  # the edge of the cloth
    for j in range(m - 1): add(at(0, j), at(0, j + 1), k + at(0, j + 1), k + at(0, j)); add(k + at(n - 1, j), k + at(n - 1, j + 1), at(n - 1, j + 1), at(n - 1, j))
    lo, hi = len(out), n - 1 - len(out); rows = [*range(lo + 1), *[i for i in range(lo + 1, hi) if (i - lo) % 4 == 0], *range(hi, n)]                              # the underside: coarse where it lies on the wood
    for a, b in zip(rows[:-1], rows[1:]):
        cols = [0, 1, 5, 8, 11, m - 2, m - 1] if a >= lo and b <= hi else [*range(m)]
        for p, q in zip(cols[:-1], cols[1:]): add(k + at(a, p), k + at(a, q), k + at(b, q), k + at(b, p))
    o = np_mesh("runner_body", P, F, uv, [ctx.mat(cloth), ctx.mat("liv_linen_oat_seam" if cloth == "liv_linen_oat" else cloth)], None, mat_index=seam, normals=False); hl.smooth(o, 60); o.parent = root
    ctx.col(root, (length - 0.03, width - 0.02, 0.0026), (0, 0, 0.0013))          # dishes stand on the cloth, not in it
    ctx.hs(root, {"prop": True, "mass": 0.3, "mat": "fabric", "collider": "compound", "strip": 14, "name": "table runner"}); return root
