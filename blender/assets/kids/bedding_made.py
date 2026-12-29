"""The made bed of the child: a plump printed duvet that disappears behind the footboard, lies up to the wall and hangs down in front with a piped hem; its upper end is covered by the white sheet that is turned over it, with
a hem and a row of stitches. Same origin as kids/bed_twin (place both at the same spot with the same turn). One smooth surface with its UVs along the cloth (see bedroom/bed_made.py for the why).
Z = where something rests that lies on the duvet, ZF on the turned over sheet (y FOLD to END, frame of the bed, head +Y)."""
import math, os, sys
import numpy as np
import hl
for _d in ("bedroom", "kids"):
    _p = f"{hl.ROOT}/blender/assets/{_d}"
    if _p not in sys.path: sys.path.append(_p)
from bed_common import join_at, noise, thread
import bed_made as bm
import bed_twin as B
META = {"id": "bedding_made", "size": [1.05, 1.46, 0.28], "room": "f2_kid"}
TOP = B.TOP; H = 0.047; END = 0.392; V0 = B.MY - B.ML / 2 + 0.020; FOLD = 0.160; Z, ZF = TOP + H, TOP + H + 0.0095
WAY = np.array([(-0.4790, 0.006), (-0.4785, 0.020), (-0.4735, 0.032), (-0.4630, 0.041), (-0.4470, 0.046), (-0.4250, H), (0.4200, H), (0.4420, 0.0455), (0.4640, 0.0400), (0.4840, 0.0300), (0.5000, 0.0155), (0.5120, -0.003), (0.5200, -0.027), (0.5260, -0.062), (0.5310, -0.105), (0.5345, -0.150), (0.5360, -0.190), (0.5360, -0.215)])          # from the wall across the bed and down in front: x, z over the mattress
ARC = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(WAY, axis=0).T))]); LEN = float(ARC[-1]); KNEE = float(ARC[7])

class Form:
    def __init__(self, seed=0): self.seed = seed; self.a = 0
    def at(self, k, y):
        def p(k, y):
            x, z = np.interp(k, ARC, WAY[:, 0]), np.interp(k, ARC, WAY[:, 1]); d = np.clip((k - KNEE) / (LEN - KNEE), 0, 1); q = lambda f, s: noise(np.stack([np.ravel(k * f[0]), np.ravel(y * f[1]), np.ravel(0 * k)], 1), 1.0, s + self.seed).reshape(np.shape(k)); top = np.clip(k / 0.10, 0, 1) * (1 - d) ** 2
            return np.stack([x + d ** 1.4 * (0.0055 * np.sin(2 * math.pi * y / 0.41) + 0.0030 * np.sin(2 * math.pi * y / 0.24 + 1.3)), y, TOP + z + top * (0.0042 * q((2.3, 1.7), 5) + 0.0020 * q((5.2, 3.4), 6)) - 0.004 * top * np.clip((y - FOLD) / 0.05, 0, 1)], -1)
        P = p(k, y); e = 0.004; n = np.cross(p(np.minimum(k + e, LEN), y) - p(np.maximum(k - e, 0), y), p(k, y + e) - p(k, y - e)); return P, n / np.linalg.norm(n, axis=-1, keepdims=True)

def build(ctx, seed=0, mat="kid_duvet", sheet="bed_percale_white", trim="bed_percale_white"):
    root = ctx.root("bedding_made"); f = Form(seed); k = np.concatenate([ARC[:6], np.linspace(ARC[5], ARC[6], 19)[1:-1], ARC[6:]]); y = np.linspace(V0, END, 27)
    # both ends are round: the cloth turns down by the thickness of the filling
    roll = [(0.000, 0.0), (0.0070, -0.0022), (0.0125, -0.0085), (0.0150, -0.0180), (0.0150, -0.0300), (0.0120, -0.0400)]; rows, way = [], []
    for v, h in roll[::-1]: rows.append((V0, -v, h))
    rows += [(v, 0.0, 0.0) for v in y[1:-1]] + [(END, v, h) for v, h in roll]; G = []
    for v, dv, h in rows: P, N = f.at(k, np.full(len(k), v)); thin = np.interp(k, [0, 0.06, KNEE, KNEE + 0.09, LEN - 0.02, LEN], [0.15, 1, 1, 0.45, 0.30, 0.10])[:, None]; G.append(P + N * h * thin + np.array([0, dv, 0]))
    G = np.array(G); mid = G[:, 12]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]); lip = [G[:, -1:] + np.array([a, 0, b]) for a, b in ((-0.0030, -0.0036), (-0.0058, -0.0022), (-0.0066, 0.0050), (-0.0066, 0.0140))]; hem = G[:, -1]; G = np.concatenate([G] + lip, 1); kk = np.concatenate([k, LEN + np.array([0.005, 0.009, 0.016, 0.025])])
    o = bm._lattice("duvet", G, np.stack([np.repeat(kk[None], len(G), 0), np.repeat(s[:, None], len(kk), 1)], 2), ctx.mat(mat)); o.parent = root; o["lm_unwrap"] = 60.0
    band, T = bm.band(f, "sheet", FOLD, END + 0.014, 0.0010, 0.0125, ctx.mat(sheet), K=np.concatenate([k[1:-1], [LEN - 0.012]]), thread=ctx.mat("bed_linen_oat"), lines=(FOLD + 0.055, FOLD + 0.061)); t = join_at(band, "sheet_turned", root); t["lm_unwrap"] = 60.0
    join_at(T + [thread("piping", hem + np.array([0.0014, 0, -0.0008]), 0.0030, ctx.mat(trim), 6)], "bed_seams", root); ctx.hs(root, {"soft": "bed", "name": "bed"})
    for q in (o, t): ctx.hs(q, {"soft": "bed", "behavior": "seat", "name": "bed"})
    ctx.col(root, (0.94, FOLD - V0, H - 0.004), (0, (V0 + FOLD) / 2, TOP + 0.002 + (H - 0.004) / 2)); ctx.col(root, (0.94, END - FOLD, H + 0.0075), (0, (FOLD + END) / 2, TOP + 0.002 + (H + 0.0075) / 2)); ctx.col(root, (0.030, END - V0 - 0.02, 0.19), (0.522, (V0 + END) / 2, TOP - 0.11)); return root
