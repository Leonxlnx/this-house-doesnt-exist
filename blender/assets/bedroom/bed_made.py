"""The bed linen of a made bed, drawn, not simulated: a plump duvet that hangs down evenly on three sides and round both corners of the foot, piped hem and a stitched line above it; its upper end turned back over the
bed in the colour of the lining; the white flat sheet turned over that, with a hem and two rows of stitches; a blanket folded in thirds across the foot. Same origin as bedroom/bed_king (place it at the same spot with
the same turn). size "king" | "queen", mat: duvet, lining: turned back end, throw_mat: blanket (None: no blanket), sheet: turned over sheet.
Why not the simulation of bedroom/bedding any more: 555 pieces in the light map, 479 of them narrower than 6 texels, gave black and shining flakes; its cut edges were ragged. Here every side is one smooth surface.
UVs are metres of the flat cloth in one piece (lm_unwrap: see build/t/detail_up/apply_unwrap.py). heights(size) as in bedding: strips (y0, y1, z) one can lay things on; the pillows of bed_pillow rest on them."""
import math
import numpy as np
import hl
from bed_common import join_at, noise, np_mesh, thread as sewn
from bed_spec import MAT, TOP, spec
META = {"id": "bed_made", "size": [2.12, 1.57, 0.45], "room": "f2_primary"}
R0 = 0.085; Z0 = 0.647; END = 0.440; FOLD = (0.050, 0.452); SHEET = (0.235, 0.454)          # R0: from where the top begins to bend down, Z0: upper side of the duvet, END: its head end; y of the turned back end and of the sheet
PROF = np.array([(0, 0), (0.022, -0.0022), (0.044, -0.0085), (0.064, -0.0195), (0.081, -0.036), (0.094, -0.058), (0.104, -0.085), (0.113, -0.125), (0.124, -0.175), (0.137, -0.225), (0.151, -0.270), (0.163, -0.305), (0.169, -0.335), (0.1705, -0.365), (0.170, -0.390), (0.1685, -0.412)])          # one side: outwards, down
ARC = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PROF, axis=0).T))]); HEM = float(ARC[-1])

THROW = (-0.800, -0.330)          # y of the blanket
def heights(size, blanket=False):
    """blanket: with the folded blanket, 22 mm more where it lies."""
    a = [(MAT[0], THROW[0], Z0), (*THROW, Z0 + 0.0222), (THROW[1], -0.25, Z0)] if blanket else [(MAT[0], -0.55, Z0), (-0.55, -0.25, Z0)]; return a + [(-0.25, FOLD[0], Z0), (FOLD[0], SHEET[0], Z0 + 0.0125), (SHEET[0], 0.42, Z0 + 0.0155)]

class Form:
    """The upper side of the duvet as a function of the flat cloth."""
    def __init__(self, size, seed=0): self.a = spec(size)["mattress"] / 2 - R0; self.y0 = MAT[0] + R0; self.seed = seed + (7 if size == "queen" else 0)
    def loft(self, x, y):
        """Filling: long soft hollows, a little lower under the turned back end."""
        q = lambda f, s: noise(np.stack([x.ravel() * f[0], y.ravel() * f[1], 0 * x.ravel()], 1), 1.0, s + self.seed).reshape(x.shape); w = np.clip(1.15 - np.abs(x / self.a) ** 8, 0, 1)
        return (0.0046 * q((1.9, 1.3), 5) + 0.0022 * q((4.6, 2.6), 6)) * w - 0.0040 * np.clip((y - 0.02) / 0.08, 0, 1)
    def across(self, k):
        """k (metres along the cloth from the middle, signed) -> x, z over Z0, how far down the side (0 to 1)."""
        d = np.maximum(np.abs(k) - self.a, 0); x = np.minimum(np.abs(k), self.a) + np.interp(d, ARC, PROF[:, 0]); return np.sign(k) * x, np.interp(d, ARC, PROF[:, 1]), np.clip(d / HEM, 0, 1)
    def wave(self, s, d): return d ** 1.4 * (0.0060 * np.sin(TAU * s / 0.43 + self.seed) + 0.0036 * np.sin(TAU * s / 0.27 + 2.1 + self.seed * 1.7))          # the hanging part in soft waves, s along the hem
    def at(self, k, y):
        """Point and normal for the part between the corners and the head end."""
        def p(k, y): x, z, d = self.across(k); return np.stack([x + np.sign(k) * self.wave(y + (k > 0) * 0.9, d), y, Z0 + z + self.loft(x, y) * (1 - d) ** 2], -1)
        P = p(k, y); e = 0.004; n = np.cross(p(k + e, y) - p(k - e, y), p(k, y + e) - p(k, y - e)); return P, n / np.linalg.norm(n, axis=-1, keepdims=True)
TAU = 2 * math.pi

def _lattice(name, P, UV, mat, close=False, flip=False, angle=180):
    """Quads over points (m, n, 3). close: the second direction runs round."""
    m, n = P.shape[:2]; j, i = np.meshgrid(np.arange(m - 1), np.arange(n if close else n - 1), indexing="ij"); k = (i + 1) % n; F = np.stack([j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i], -1).reshape(-1, 4); U = np.stack([UV[j, i], UV[j, i + 1], UV[j + 1, i + 1], UV[j + 1, i]], 2).reshape(-1, 4, 2)
    if flip: F, U = F[:, ::-1], U[:, ::-1]
    return np_mesh(name, P.reshape(-1, 3), F.tolist(), U.reshape(-1, 2), mat, angle=angle)

def duvet(f, mat, trim):
    """Top, three hanging sides and both corners: rows from the middle outwards. The outline of a row is the rectangle of the top, moved out by PROF, its corners round."""
    a, y0 = f.a, f.y0; nx, ny, nc = 20, 15, 9; X, Y = np.linspace(-a, a, nx + 1), np.linspace(y0, END, ny + 1); O = []
    x, y = np.meshgrid(X, Y); O.append(_lattice("top", np.stack([x, y, Z0 + f.loft(x, y)], 2), np.stack([x, y], 2), mat))
    th = np.linspace(0, math.pi / 2, nc + 1)[1:-1]; C = [(-a, v, -1, 0, 0.0) for v in Y[::-1]] + [(-a, y0, -math.cos(t), -math.sin(t), 1.0) for t in th] + [(v, y0, 0, -1, 0.0) for v in X] + [(a, y0, math.sin(t), -math.cos(t), 1.0) for t in th] + [(a, v, 1, 0, 0.0) for v in Y]; C = np.array(C); o, dz = PROF[:, 0][:, None], PROF[:, 1][:, None]; d = (ARC / HEM)[:, None]          # (corner or edge point, direction, corner)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C[:, :2] + 0.16 * C[:, 2:4], axis=0).T))]); n = len(C); s = np.where(C[:, 3] == 0, C[:, 1] + (C[:, 2] > 0) * 0.9, s + 0.37); ang = np.arctan2(np.abs(C[:, 3]), np.abs(C[:, 2]))          # at the sides the waves are those of Form.at, so that what lies on top follows them
    w = np.where(C[:, 3] == 0, f.wave(np.where(C[:, 3] == 0, s, 0), d), f.wave(s, d)); fade = np.clip((C[:, 1] - y0) / 0.20, 0, 1) * (C[:, 3] == 0) + np.clip((a - np.abs(C[:, 0])) / 0.20, 0, 1) * (C[:, 3] == -1) * (C[:, 4] == 0); w = w * fade + C[:, 4] * d ** 1.3 * 0.0075 * (1 - np.cos(ang * 8)); sq = 2 / (2.1 + 4.4 * np.clip(d / 0.45, 0, 1)); rnd = np.maximum(np.abs(C[:, 2]) ** sq, 0) * np.sign(C[:, 2]), np.abs(C[:, 3]) ** sq * np.sign(C[:, 3])          # two soft folds in the corner, where the cloth has too much; round at the top, below nearly as square as the padded frame it hangs over
    r = o + w; L = f.loft(C[:, 0], C[:, 1]) * (1 - d) ** 2; lift = 0.0035 * noise(np.stack([C[:, 0], C[:, 1], 0 * s], 1), 3.1, 4 + f.seed) * d; P = np.stack([C[:, 0] + rnd[0] * r, C[:, 1] + rnd[1] * r, Z0 + dz + L + lift], 2); A = ARC[:, None]; UV = np.stack([C[:, 0] + C[:, 2] * A, C[:, 1] + C[:, 3] * A], 2)
    lip = np.stack([P[-1] - np.stack([C[:, 2] * q, C[:, 3] * q, 0 * s - z], 1) for q, z in ((0.0030, -0.0036), (0.0058, -0.0022), (0.0066, 0.0050), (0.0066, 0.0140))]); P = np.concatenate([P, lip]); UV = np.concatenate([UV, UV[-1] + np.stack([np.stack([C[:, 2] * q, C[:, 3] * q], 1) for q in (0.005, 0.009, 0.016, 0.025)])])
    O.append(_lattice("skirt", P, UV, mat, flip=True)); T = []; h = len(ARC) - 1; row = P[h] + np.stack([C[:, 2] * 0.0016, C[:, 3] * 0.0016, 0 * s - 0.0008], 1); T.append(sewn("piping", row, 0.0032, trim, 6))
    q = P[h - 1] * 0.80 + P[h - 2] * 0.20; q = q + np.stack([C[:, 2] * 0.0004, C[:, 3] * 0.0004, 0 * s], 1); T.append(sewn("stitch", q, 0.0008, trim))
    k = np.concatenate([-(a + ARC[::-1]), np.linspace(-a, a, nx + 1)[1:-1], a + ARC]); e = [(0.000, 0.0), (0.0065, -0.0022), (0.0110, -0.0090), (0.0120, -0.0190), (0.0095, -0.0290), (0.0030, -0.0350), (-0.010, -0.0370)]; B, N = f.at(k, np.full(len(k), END)); th = np.interp(np.abs(k), [a + 0.045, a + 0.120, a + HEM], [0.95, 0.33, 0.25])[:, None]; G = np.stack([B + N * z * th + np.array([0, v, 0]) for v, z in e]); v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(e), axis=0).T))])          # head end: thick and round, thin at the sides, where only 2 cm are left beside the mattress
    O.append(_lattice("end", G, np.stack([np.stack([k, 0 * k + END + b], 1) for b in v]), mat)); return hl.join(O, "duvet"), T

def band(f, name, y0, y1, low, t, mat, cut=0.0, sheet=0, K=None, r=None, drift=0.0, seed=0, thread=None, lines=()):
    """A layer of cloth across the bed and down both sides, `low` over the duvet, `t` thick, both edges round. cut: that much shorter than the duvet on either side. lines: y of rows of stitches."""
    e = f.a + HEM - cut; k = np.concatenate([-np.linspace(e, f.a, 13), np.linspace(-f.a, f.a, 17)[1:-1], np.linspace(f.a, e, 13)]) if K is None else np.asarray(K, float); r = min(t / 2, 0.012) if r is None else r; w = y1 - y0; h = np.linspace(-math.pi / 2, math.pi / 2, 6)
    pr = [(r - r * math.cos(b), t / 2 + t / 2 * math.sin(b)) for b in h] + [(w * q, t) for q in (0.2, 0.4, 0.6, 0.8)] + [(w - r + r * math.cos(b), t / 2 + t / 2 * math.sin(b)) for b in h[::-1]]; pr = np.array(pr); v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.concatenate([pr, pr[:1]]), axis=0).T))]); m, n = len(k), len(pr)
    yy = y0 + pr[None, :, 0] + drift * noise(np.stack([k * 1.3, 0 * k + seed, 0 * k], 1), 1.0, 3)[:, None]; kk = np.repeat(k[:, None], n, 1); B, N = f.at(kk, yy); up = low + pr[None, :, 1]; pull = np.zeros(m); pull[[0, -1]] = 1; up = up * (1 - 0.35 * pull[:, None]) + 0.35 * pull[:, None] * (low + t / 2); P = B + N * up[..., None]; UV = np.stack([np.repeat(k[:, None], n + 1, 1), np.repeat(v[None], m, 0) + y0 + 10 * sheet], 2); O = [_lattice(name, P, UV, mat, close=True, angle=80)]
    for j, s in ((0, 1), (m - 1, -1)): F = list(range(n))[::s]; O.append(np_mesh(name + "_end", P[j], [F], [(float(k[j]), float(v[q]) + y0 + 10 * sheet) for q in F], mat))
    T = []
    for y in lines: B, N = f.at(k, np.full(m, y)); T.append(sewn(name + "_st", B + N * (low + t + 0.0001), 0.0007, thread or mat))
    return O, T

def build(ctx, size="king", mat="bed_linen_white", lining="bed_linen_oat", sheet="bed_percale_white", throw_mat="bed_waffle", seed=0, throw=THROW, hang=0.265):
    root = ctx.root("bed_made"); f = Form(size, seed); M = ctx.mat; (o, T) = duvet(f, M(mat), M(lining)); o.parent = root; o["lm_unwrap"] = 60.0
    (A, Ta), (B, Tb) = band(f, "turned", *FOLD, 0.0010, 0.0150, M(lining), cut=0.004, thread=M(lining), lines=(FOLD[0] + 0.022,)), band(f, "sheet", *SHEET, 0.0163, 0.0032, M(sheet), cut=0.030, sheet=1, r=0.0016, thread=M(lining), lines=(SHEET[0] + 0.060, SHEET[0] + 0.066)); top = join_at(A + B, "bed_turned", root); join_at(T + Ta + Tb, "bed_seams", root)          # threads and piping apart: their UVs run round them, not along the cloth
    ctx.hs(root, {"soft": "bed", "name": "bed"}); top["lm_unwrap"] = 60.0
    for q in (o, top): ctx.hs(q, {"soft": "bed", "behavior": "seat", "name": "bed"})
    if throw_mat:
        O = []; ARCH = HEM - hang - 0.02
        for i in range(3): O += band(f, "layer", throw[0] + 0.0025 * i + 0.002 * (i % 2), throw[1] - 0.0020 * i - 0.004 * (i % 2), 0.0012 + 0.0070 * i, 0.0070, M(throw_mat), cut=ARCH + 0.004 * i, sheet=i, r=0.0034, drift=0.004, seed=i * 3)[0]
        b = join_at(O, "bed_blanket", root); b["lm_unwrap"] = 60.0; ctx.hs(b, {"soft": "bed", "behavior": "seat", "name": "blanket"}); ctx.col(root, (2 * f.a, throw[1] - throw[0], 0.0215), (0, (throw[0] + throw[1]) / 2, Z0 + 0.0115))
    w = spec(size)["mattress"]
    for y0, y1, z in heights(size): ctx.col(root, (w, y1 - y0, z - TOP), (0, (y0 + y1) / 2, (z + TOP) / 2))
    return root
