"""Drapes of the bedrooms, and of the living room (living/curtain.py): two panels of open linen on an iron rod with rings, pinch-pleated at the top, floor length. Origin: wall plane, middle of the window, at the floor; front faces -Y.
On the way down the even pleats run together into fewer folds of unequal width (about 60 to 140 mm) and depth, the panel gets wider towards its hem (90 mm, side hems 28 mm).
span = covered width, height = rod above the floor, stack = width of one open panel. Behaviour `drape` (app/src/behaviors/drape.js) rebuilds the cloth from the UVs with the SAME
formula as shape() below: U = arc length from the leading edge (m), V = height (m), the lining has V shifted by -BACK."""
import math
import numpy as np
import hl
from bed_common import join_at, np_mesh, smooth01
META = {"id": "curtain_panel", "size": [2.9, 0.18, 2.6], "room": "f2_primary"}
TILE = 0.50; BACK = 20 * TILE; TAU = 2 * math.pi

def amplitude(pitch, arc):
    lo, hi = 0.0, arc
    for _ in range(26):
        A = (lo + hi) / 2; t = np.linspace(0, 1, 49); L = np.hypot(np.diff(pitch * t - 0.06 * pitch * np.sin(2 * TAU * t)), np.diff(A * np.sin(TAU * t))).sum(); lo, hi = (A, hi) if L < arc else (lo, A)
    return lo

def setting(width, n, arc, hem, deep, stack, H, seed): return dict(n=n, H=H, seed=seed, width=width, stack=stack, hem=hem, A0=amplitude(width / n, arc), A1=min(deep, 0.9 * amplitude(width / hem, n * arc / hem)))

def shape(q, h, n, H, seed, width, stack, hem, A0, A1):
    """q = pleat number 0..n from the leading edge (array), h = height above the hem. Returns x from the leading edge outwards, y into the room, y of the lining."""
    f = 1 - h / H; b = float(smooth01(0.08, 0.85, f)); t = q / n; e = np.clip(np.minimum(q, n - q), 0, 1); ka, kb = (1 - b) ** 0.8, b ** 0.8
    w = t + 0.30 * np.sin(2 * TAU * t + seed) / (2 * TAU) + 0.25 * np.sin(3 * TAU * t + seed * 2.3) / (3 * TAU) + 0.12 * np.sin(5 * TAU * t + seed * 0.7) / (5 * TAU)
    p, r = TAU * q, TAU * hem * w + 0.9 + 0.35 * b * math.sin(h * 1.3 + seed); a0 = A0 * (0.72 + 0.28 * min(max(f * 9, 0), 1)); a1 = A1 * (1 + 0.36 * np.sin(q * 2.1 + seed) + 0.16 * np.sin(q * 0.9 + seed * 1.7 + h * 0.9))
    fold = ka * a0 * np.sin(p) + kb * a1 * np.sin(r); y = fold + b * (0.012 + 0.010 * np.sin(q * 0.8 + h * 2.1 + seed))
    x = width * t - 0.06 * e * ((1 - b) * width / n * np.sin(2 * p) + b * width / hem * np.sin(2 * r)) + stack * b * (0.075 * t - 0.025)
    return x, y, y - np.clip(2 * np.minimum(q, n - q), 0, 1) * (0.012 + 0.65 * np.maximum(0, ka * a0 + kb * a1 + fold))

def thick(q, h, n, arc):
    """Half the thickness: two layers more in the hems, pulled in at their stitches."""
    side = np.minimum(q, n - q) * arc; seam = ((h > 0.0885) & (h < 0.0935) & (side > 0.028)) | ((side > 0.0265) & (side < 0.0295) & (h > 0.09)); return np.where(seam, 0.0001, np.where((h < 0.0885) | (side < 0.0265), 0.0018, 0.0005))

def lattice(n, arc, H):
    s = np.linspace(0, n * arc, n * 10 + 1); a = np.array([0.0250, 0.0280, 0.0310]); s = np.concatenate([s[(np.minimum(s, n * arc - s) > 0.036) | (np.minimum(s, n * arc - s) < 0.021)], a, n * arc - a]); s.sort()
    return s / arc, [0, 0.086, 0.091, 0.096, *np.linspace(0.20, H - 0.10, max(14, round((H - 0.30) / 0.105))), H - 0.03, H]          # a row every 10 cm: the folds wander, with 18 cm between the rows they broke

def _panel(name, side, width, n, arc, H, seed, hem, deep, mat):
    k, rows = lattice(n, arc, H); m = len(k); R = len(rows); S = setting(width, n, arc, hem, deep, width, H, seed); G = np.array([shape(k, h, **S) for h in rows]); hh = np.array(rows); V, uv, F, UV = [], [], [], []          # G: row, (x, y, lining), column
    half = np.array(sorted({0, 1, 2, 3, m - 4, m - 3, m - 2, m - 1, *range(4, m - 4, 2)})); cols = (np.arange(m), half); base = (0, R * m)          # nobody looks at the lining: every second column there
    for back in (0, 1):
        X, Y, c = G[:, 0], G[:, 2 if back else 1], cols[back]; ax, ay = np.gradient(X, axis=1), np.gradient(Y, axis=1); bx, by, bh = np.gradient(X, axis=0), np.gradient(Y, axis=0), np.gradient(hh)[:, None]
        N = np.stack([-ay * bh, ax * bh, ay * bx - ax * by], 2); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); N *= -1 if back else 1          # (x, into the room, up)
        t = np.array([thick(k, h, n, arc) for h in rows]); w = len(c); V.append(np.stack([-side * (X + N[..., 0] * t), -(Y + N[..., 1] * t), np.repeat(hh[:, None], m, 1)], 2)[:, c].reshape(-1, 3)); uv.append(np.stack([np.tile(k[c] * arc, R), np.repeat(hh, w) - BACK * back], 1))
        for j in range(R - 1):
            for i in range(w - 1): a = base[back] + j * w + i; f = [a, a + 1, a + w + 1, a + w]; F.append(f if (side < 0) == (back == 0) else f[::-1])
    V, uv = np.concatenate(V), np.concatenate(uv); o, w = base[1], len(half)          # the two layers are joined at the leading and the outer edge
    for i, e, out in ((0, 0, side), (m - 1, w - 1, -side)):
        for j in range(R - 1): f = [j * m + i, (j + 1) * m + i, o + (j + 1) * w + e, o + j * w + e]; P = V[f]; F.append(f if np.cross(P[2] - P[0], P[3] - P[1])[0] * out > 0 else f[::-1])
    return np_mesh(name, V, F, [uv[q] for f in F for q in f], mat, None, angle=180)

def build(ctx, seed=0, span=2.70, height=2.57, stack=0.55, proj=0.112, n=10, fullness=2.0, cloth="bed_linen_drape", hems=(0.70, 0.64), deep=0.040, name="curtain_panel"):
    root = ctx.root(name); iron, lin = ctx.mat("liv_metal_black"), ctx.mat(cloth); hw = span / 2; r = 0.0125; H = height - 0.062; ends = hw + 0.06; P = []; arc = hw / n * fullness; ring = [2 * math.pi * q / 10 for q in range(10)]
    P.append(hl.cyl("rod", r, 2 * ends, (-ends, -proj, height), iron, None, 0.001, 12, axis="x"))
    for s in (-1, 1): P.append(hl.sphere("finial", 0.021, (s * (ends + 0.017), -proj, height), iron, None, 12)); P.append(hl.cyl("neck", 0.0150, 0.012, (s * ends - 0.006, -proj, height), iron, None, 0.002, 12, axis="x"))
    for x in (-ends + 0.030, 0.0, ends - 0.030):
        P.append(hl.lathe("rose", [(0, -0.0002), (0.026, -0.0002), (0.0275, 0.0015), (0.0270, 0.0045), (0.0240, 0.0060), (0.0120, 0.0070), (0.0085, 0.010), (0.0080, proj - 0.022), (0, proj - 0.022)], (x, 0, height - 0.018), iron, None, 14, axis="y"))
        P.append(hl.tube("cradle", [(x, -proj + 0.022, height - 0.018), (x, -proj + 0.012, height - 0.0205), (x, -proj, height - 0.0190), (x, -proj - 0.0125, height - 0.0130), (x, -proj - 0.0175, height - 0.001)], 0.0042, mat=iron, n=6))
    join_at(P, "curtain_rod", root)
    for side, nm in ((-1, "left"), (1, "right")):
        sd = seed * 1.3 + side * 2.0 + 3; hem = round(n * hems[0 if side < 0 else 1], 2); o = _panel(f"panel_{nm}", -side, stack, n, arc, H, sd, hem, deep, lin); o["lm_unwrap"] = 40.0; o.parent = root; o.location = (side * (hw - stack), -proj, 0.006)
        ctx.hs(o, {"joint": "slide", "axis": "x" if side < 0 else "-x", "min": 0, "max": round(hw - stack + 0.003, 4), "name": "curtain", "feel": "generic", "behavior": "drape", "side": side, "stack": stack, "pleats": n, "arc": round(arc, 5), "height": round(H, 4), "seed": sd, "hem": hem, "deep": deep, "tile": TILE})
        ctx.col(o, (stack - 0.04, 0.10, H - 0.10), (side * stack / 2, 0, H / 2 + 0.05))
        for i in range(n):                                    # one ring per pleat, hung at the back of the pinch
            x = (i + 0.25) * stack / n; g = hl.tube("ring", [(0, 0.0205 * math.cos(a), 0.0205 * math.sin(a)) for a in ring], 0.0021, mat=iron, n=3, closed=True)
            g = join_at([g, hl.box("clip", (0.004, 0.006, 0.030), (0, 0, -0.0365), iron, None, 0)], f"ring_{nm}_{i}", o, (side * x, 0, height - 0.006 - 0.0078)); ctx.hs(g, {"part": "ring", "i": i})
    return root
