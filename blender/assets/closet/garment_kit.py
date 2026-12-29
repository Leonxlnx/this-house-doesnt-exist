"""Sewing kit of the closet: takes the draped cloth of a garment (simulated by bedroom/_sim/garments.mjs) and lays everything else onto it in pattern space: plackets, buttons, collars, cuffs, pockets, bands.
Frame of a garment: origin = middle of the rod, the rod runs along Y, the garment is wide along X and faces -Y, everything hangs down (-Z)."""
import math, sys
import numpy as np
import hl
import lighter
from mathutils import Matrix, Vector
if f"{hl.ROOT}/blender/assets/bedroom" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/bedroom")
from bed_common import grid_normals, join_at, noise, np_mesh, simdata, thin, upsample  # noqa: F401
HPS = -0.088                                    # height of the neck point of a garment on its hanger
ROD_R = 0.0155

def shoulder_line(x, slope=0.074, half=0.215):
    """Upper edge of the hanger: nearly level at the neck, then falling (same as shoulder() in garments.mjs)."""
    a = np.abs(x) / half; return -0.081 - slope * (a ** 1.25) - 0.006 * np.clip((a - 0.85) / 0.15, 0, 1)

def oriented(V, F, UV, N):
    """Turns all faces round when they look against the wanted normals N (one per vertex)."""
    V = np.asarray(V, float); s = 0.0
    for f in F: a, b, c = V[f[0]], V[f[1]], V[f[2]]; d = V[f[-1]]; s += float(np.dot(np.cross(c - a, d - b), N[f[0]]))
    if s >= 0: return F, UV
    G, W, i = [], [], 0
    for f in F: G.append(list(f)[::-1]); W += list(UV[i:i + len(f)])[::-1]; i += len(f)
    return G, W

def used(V, F):
    """Only the corners that a face uses, in the old order."""
    k = sorted({i for f in F for i in f}); to = {i: j for j, i in enumerate(k)}; return [V[i] for i in k], [[to[i] for i in f] for f in F]

def crossed(A, B):
    """How often the outline of a sleeve cuts through itself, row by row (front and back together are a closed line across the arm)."""
    mid = (A.mean(1) + B.mean(1)) / 2; t = np.gradient(mid, axis=0); w = np.cross(t, [0.0, 1.0, 0.0]); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9); d = np.cross(w, t); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); out = np.zeros(len(A), int)
    side = lambda o, p, s: (p[:, 0] - o[:, 0]) * (s[:, 1] - o[:, 1]) - (p[:, 1] - o[:, 1]) * (s[:, 0] - o[:, 0]); n = 2 * A.shape[1] - 2; i, j = np.triu_indices(n, 2); k = ~((i == 0) & (j == n - 1)); i, j = i[k], j[k]
    for r in range(1, len(A)): P = np.concatenate([A[r], B[r][::-1][1:-1]]); a = np.stack([P @ w[r], P @ d[r]], 1); b = np.roll(a, -1, 0); out[r] = ((side(a[i], b[i], a[j]) * side(a[i], b[i], b[j]) < 0) & (side(a[j], b[j], a[i]) * side(a[j], b[j], b[i]) < 0)).sum()
    return out

def uncross(d, n, rounds=6):
    """Front and back of a sleeve out of the simulation. In a few rows of the long ones (14 of 49 in the right one of the shirt, 11 in the cardigan) the cloth runs through itself; such a row takes its shape from the next good ones above and below, its place stays.
    Not the short ones: their rows differ too much, that would pull the cloth. Done once per kind."""
    key = f"_ok{n}"
    if key not in d:
        A, B = d[f"S{n}F"].copy(), d[f"S{n}B"].copy()
        for _ in range(rounds if len(A) > 30 else 0):
            x = crossed(A, B); ok = np.nonzero(x == 0)[0]; ok = ok[ok > 0]
            if not x.any() or not len(ok): break
            for r in np.nonzero(x)[0]:
                lo, hi = ok[ok < r], ok[ok > r]; lo, hi = (lo[-1] if len(lo) else hi[0]), (hi[0] if len(hi) else lo[-1]); t = 0.5 if hi == lo else (r - lo) / (hi - lo)
                for G in (A, B): G[r] = (G[lo] - G[lo].mean(0)) * (1 - t) + (G[hi] - G[hi].mean(0)) * t + G[r].mean(0)
        d[key] = (A, B)
    return d[key]

class Cloth:
    """Draped garment: grids of front, back and sleeves, lookups in pattern space (x, height above the hem), and pieces laid on it."""
    def __init__(self, kind, cut=0, t=0.0006):
        """cut: number that makes this piece its own: which way round the folds lie, length, width, depth of the folds, how far it turns on the hanger."""
        d = simdata("garment_" + kind); r = lambda k: hl.stable(kind, cut, k) / 499 - 1; self.p = dict(d["meta"]["p"]); self.Ju = d["meta"]["Ju"]; self.L = self.p["L"]; self.F, self.B, self.uF, self.uB = (d[k].copy() for k in ("F", "B", "uF", "uB")); self.S = {s: tuple(G.copy() for G in uncross(d, n)) for s, n in ((1, "l"), (-1, "r")) if f"S{n}F" in d}
        if hl.stable(kind, cut, "side") % 2:                  # the same drape seen in a mirror; collar, pocket and buttons are sewn on afterwards and stay on their side
            m = np.array([-1.0, 1, 1]); self.F, self.B = self.F[:, ::-1] * m, self.B[:, ::-1] * m; self.uF, self.uB = self.uF[:, ::-1] * m[:2], self.uB[:, ::-1] * m[:2]; self.S = {-k: (a * m, b * m) for k, (a, b) in self.S.items()}
        lo, wd, dp = 1 + 0.045 * r("len"), 1 + 0.022 * r("wide") - 0.012, 1 + 0.14 * r("deep"); z0 = HPS - 0.10; turn = math.radians(4.6 + 1.6 * r("turn")); L = self.L
        for G in (self.F, self.B, *[g for pr in self.S.values() for g in pr]):
            z = G[..., 2]; f = np.clip((z0 - z) / 0.15, 0, 1); f = f * f * (3 - 2 * f); G[..., 0] *= 1 + (wd - 1) * f; G[..., 1] *= 1 + (dp - 1) * f; G[..., 2] = np.where(z < z0, z0 + (z - z0) * lo, z)
            a = turn * np.clip((z0 - z) / max(L - 0.1, 0.3), 0, 1.1) ** 0.8; x, y = G[..., 0].copy(), G[..., 1].copy(); G[..., 0], G[..., 1] = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
        self._slim(); self._before(); self._open(max(0.0040, 2 * t + 0.0015)); self._cross(); self.nF, self.nB = grid_normals(self.F), -grid_normals(self.B); self.nF *= -1 if self.nF[..., 1].mean() > 0 else 1; self.nB *= -1 if self.nB[..., 1].mean() < 0 else 1
    def _slim(self, lim=0.278, soft=0.258):
        """A row of clothes in a closet 56 cm deep: the sleeves hang down at the sides instead of standing off, wide hems fold in. Lengths stay."""
        for G in (self.F, self.B): a = np.abs(G[..., 0]); G[..., 0] = np.sign(G[..., 0]) * np.where(a > soft, soft + (0.284 - soft) * (1 - np.exp(-(a - soft) / (0.284 - soft))), a)
        for s, (A, B) in self.S.items():
            need = np.maximum.accumulate(np.maximum(0, np.maximum(np.abs(A[..., 0]).max(1), np.abs(B[..., 0]).max(1)) - lim)); m = len(need); pad = np.pad(need, 3, mode="edge"); need = np.maximum(np.convolve(pad, np.ones(7) / 7, "valid"), need); need[0] = 0
            c = (A.mean(1) + B.mean(1)) / 2; v = np.diff(c, axis=0); L2 = (v ** 2).sum(1); w = v.copy(); w[:, 0] -= s * np.diff(need); w[:, 2] = -np.sqrt(np.maximum(L2 - w[:, 0] ** 2 - w[:, 1] ** 2, (0.25 * v[:, 2]) ** 2)); d = np.concatenate([np.zeros((1, 3)), np.cumsum(w - v, axis=0)])
            A += d[:, None]; B += d[:, None]
    def _before(self, gap=0.0022):
        """Short sleeves hang in front of the side of the garment. The simulation left them half inside it: corners of the cuff stood out of the chest of the tee (seen 26 Dec 01:31). Long ones are free from the elbow on and stay."""
        for s, (A, B) in self.S.items():
            m, n = A.shape[:2]
            if m > 30: continue
            need = np.zeros((m, n)); sb, sf = np.argsort(self.F[..., 0], 1), self.F
            for a in range(m):
                for c in range(n):
                    x, z = B[a, c, 0], B[a, c, 2]; j = int(np.argmin(np.abs(sf[..., 2].mean(1) - z))); r = sf[j][sb[j]]; edge = r[-1, 0] if s > 0 else -r[0, 0]; f = float(np.interp(x, r[:, 0], r[:, 1])); far = max(0.0, abs(x) - edge); need[a, c] = max(0.0, max(B[a, c, 1], A[a, c, 1] + 0.0015) - f + gap) * max(0.0, 1 - far / 0.035)
            q = np.clip(np.arange(m) / (0.34 * (m - 1)), 0, 1)[:, None]; k = np.array([0.25, 0.5, 0.25]); top = need
            for _ in range(2): top = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, mode="edge"), k, "valid"), 0, np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, mode="edge"), k, "valid"), 1, top))
            push = np.maximum(top, need) * q * q * (3 - 2 * q); A[..., 1] -= push; B[..., 1] -= push
    def _open(self, body=0.0040):
        """Front and back of the body lie where they belong: in the simulation 5 % of the front of a shirt lay behind its back, by up to 5 mm; its checks came through in shards (seen 26 Dec 06:10). Both sides have the same rows and columns, so each pair of
        points is put a gap apart along the way between them; at the seams the gap closes. Thick cloth needs more: both sides have their inner side and lining in there (the lining of the camel coat came out at the front hem, seen 26 Dec 10:05). Sleeves stay out of it: they hang in folds, inside a fold "in front" turns round."""
        F, B = self.F, self.B
        if F.shape != B.shape: return
        def blur(q): e = np.pad(q, 1, mode="edge"); return (e[1:-1, 1:-1] * 2 + e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) / 6
        nf, nb = grid_normals(F), grid_normals(B); nf = nf * (-1 if nf[..., 1].mean() > 0 else 1); nb = nb * (-1 if nb[..., 1].mean() < 0 else 1); d = nb - nf; d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
        n = F.shape[1]; k = np.arange(n); g = body * np.clip(np.minimum(k, n - 1 - k) / (0.05 * n), 0, 1)[None] * np.where(np.abs(self.uF[..., 0]) > self.p["wn"], np.clip((self.L - self.uF[..., 1] - 0.004) / 0.05, 0, 1), 1.0)
        same = np.clip((0.016 - np.linalg.norm(self.uF - self.uB, axis=2)) / 0.010, 0, 1); g = g * same          # above the point of a V-neck the rows of the front crowd at its edge, the back goes on: there a row is not the same place, and the collar of the blazer was pulled to rags
        for _ in range(3): c = np.maximum(0, g - ((B - F) * d).sum(-1)) / 2; c = np.minimum(np.maximum(blur(blur(c)), c), 0.02) * (g > 1e-6) * same; F -= d * c[..., None]; B += d * c[..., None]
    def _cross(self, g=0.0030):
        """The simulation knew nothing of sleeve against body: the sleeves lie partly inside it. That may stay (nobody sees the inside, and clear of each other every piece would be 2 to 4 cm thicker than its place on the rod), but where the two only graze each other, corners of the
        sleeve came out of the chest of the checked shirt like shards (seen 26 Dec 08:20). There the sleeve now goes clearly in or clearly out; which sheet lies in front of which does not change."""
        zs = self.F[..., 2].mean(1); sides = []
        for G, out in ((self.F, -1.0), (self.B, 1.0)): o = np.argsort(G[..., 0], 1); sides.append((np.take_along_axis(G[..., 0], o, 1), np.take_along_axis(G[..., 1], o, 1), out))
        for A, B in self.S.values():
            m = len(A); q = np.clip(np.arange(m) / (0.08 * (m - 1)), 0, 1)
            for S in (A, B):
                for a in range(1, m):
                    for c in range(S.shape[1]):
                        x, y, z = S[a, c]
                        if z < zs.min() - 0.005: continue
                        j = int(np.argmin(np.abs(zs - z)))
                        for X, Y, out in sides:
                            w = min(1.0, min(x - X[j, 0], X[j, -1] - x) / 0.012) * q[a]
                            if w <= 0: continue
                            d = (y - float(np.interp(x, X[j], Y[j]))) * out
                            if abs(d) < 2 * g: S[a, c, 1] += out * w * ((1 if d >= 0 else -1) * (g + abs(d) / 2) - d)          # 0 to 6 mm off become 3 to 6 mm off
    def at(self, x, z, back=False, lift=0.0):
        """Point on the front (or back) at pattern x, z, lifted off the cloth, and the normal."""
        U, G, N = (self.uB, self.B, self.nB) if back else (self.uF, self.F, self.nF); n = U.shape[1]; q = np.array([np.interp(x, U[j, :, 0], np.arange(n)) for j in (0, U.shape[0] // 2, U.shape[0] - 1)]); c = q[1]
        for _ in range(3):                                   # row and column of the point: the lattice is regular enough for a few alternating steps
            i = int(min(c, n - 2)); s = c - i; col = U[:, i, 1] * (1 - s) + U[:, i + 1, 1] * s; r = float(np.interp(z, col, np.arange(len(col)))); j = int(min(r, len(col) - 2)); t = r - j; c = float(np.interp(x, U[j, :, 0] * (1 - t) + U[j + 1, :, 0] * t, np.arange(n)))
        i = int(min(c, n - 2)); s = c - i; mix = lambda A: (A[j, i] * (1 - s) + A[j, i + 1] * s) * (1 - t) + (A[j + 1, i] * (1 - s) + A[j + 1, i + 1] * s) * t; v = mix(N); v = v / max(np.linalg.norm(v), 1e-9); return mix(G) + v * lift, v
    def patch(self, name, x0, x1, z0, z1, mat, lift=0.0018, back=False, nx=4, nz=6, warp=None, uv=(0, 0), swap=False):
        """Piece of cloth sewn on top: a lattice in pattern space, its rim turned down to the garment. warp(u, v) -> (x, z) replaces the rectangle, lift may be a function of (u, v)."""
        q = np.array([warp(u, v) if warp else (x0 + (x1 - x0) * u, z0 + (z1 - z0) * v) for u, v in ((0, 0), (1, 0), (0, 1), (1, 1))]); wx, wz = max(abs(q[1] - q[0])[0], abs(q[3] - q[2])[0]), max(abs(q[2] - q[0])[1], abs(q[3] - q[1])[1])
        nx, nz = max(nx, math.ceil(wx / 0.0135)), max(nz, math.ceil(wz / 0.034))          # the cloth lies in folds: a coarse piece would cut through them
        us, vs = [0, *np.linspace(0, 1, nx + 1), 1], [0, *np.linspace(0, 1, nz + 1), 1]; V, UV, F, N = [], [], [], []; W = len(us)
        for b, v in enumerate(vs):
            for a, u in enumerate(us): rim = a in (0, W - 1) or b in (0, len(vs) - 1); x, z = warp(u, v) if warp else (x0 + (x1 - x0) * u, z0 + (z1 - z0) * v); p, nn = self.at(x, z, back, -0.0012 if rim else lift(u, v) if callable(lift) else lift); V.append(p); N.append(nn); UV.append((z + uv[1], x + uv[0]) if swap else (x + uv[0], z + uv[1]))
        ro, co = lighter.loft(np.array(V).reshape(len(vs), W, 3), 0.0008, must_rows=(1, len(vs) - 2), must_cols=(1, W - 2))          # laid out dense, kept where it bends: 0.8 mm, the rim always
        for b, d in zip(ro[:-1], ro[1:]):
            for a, c in zip(co[:-1], co[1:]): F.append([b * W + a, b * W + c, d * W + c, d * W + a])
        F, UV = oriented(V, F, [UV[i] for f in F for i in f], N); V, F = used(V, F); return np_mesh(name, V, F, UV, mat, angle=60)
    def button(self, x, z, mat, r=0.0056, back=False, lift=0.0026, pos=None):
        p, n = pos or self.at(x, z, back, lift); o = hl.lathe("button", [(0, 0.0009), (r * 0.80, 0.0019), (r, 0.0010), (r * 0.94, -0.0006)], mat=mat, n=lighter.sides(r, 0.00028)); o.data.transform(Matrix.Translation(Vector(p)) @ Vector((0, 0, 1)).rotation_difference(Vector(n)).to_matrix().to_4x4()); return o
    def hem(self, mat, h=0.020, lift=0.0009, trim=0.0):
        """Turned-up hem, front and back: the band and the step of its seam, following the lower edge of the pattern."""
        out = []
        for back, U in ((False, self.uB if False else self.uF), (True, self.uB)): x, z = U[0, :, 0], U[0, :, 1]; w = x.max() - 0.003 - trim; out.append(self.patch("hem", 0, 0, 0, 0, mat, lift, back, 24, 1, lambda u, v, x=x, z=z, w=w: ((2 * u - 1) * w, float(np.interp((2 * u - 1) * w, x, z)) + 0.0006 + h * v), uv=(0.27, 0.41)))
        return out
    def neck(self):
        """Neckline as a closed ring: from the middle of the front to +x, round the back, and home."""
        wn = self.p["wn"]; f = self.uF[-1, :, 0]; mid = len(f) // 2; e = int(np.argmin(np.abs(f - wn))); return np.concatenate([self.F[-1, mid:e + 1], self.B[-1, e - 1:len(f) - 1 - e:-1], self.F[-1, len(f) - 1 - e:mid]])
    def cuff(self, s, h, lift, mat, name="cuff", mirror_uv=0.0):
        """Overlay round the lower end of a sleeve, h high."""
        A, B = self.S[s]; ns = A.shape[0] - 1; r0 = ns * (1 - h / self.p["sl"]); rows = [r0, r0, *np.linspace(r0, ns, 4)[1:], ns]; N = []; loop = lambda G, j: G[int(j)] * (1 - (j - int(j))) + G[min(int(j) + 1, ns)] * (j - int(j))
        nA, nB = grid_normals(A), grid_normals(B); nA *= -1 if nA[..., 1].mean() > 0 else 1; nB *= -1 if nB[..., 1].mean() < 0 else 1; V = []; k = A.shape[1]
        for a, j in enumerate(rows):
            R = np.concatenate([loop(A, j), loop(B, j)[-2:0:-1]]); M = np.concatenate([loop(nA, j), loop(nB, j)[-2:0:-1]]); M[0], M[k - 1] = loop(A, j)[0] - loop(A, j)[1], loop(A, j)[-1] - loop(A, j)[-2]; M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9); V.append(R + M * (-0.0012 if a in (0, len(rows) - 1) else lift)); N.append(M)
        m = len(V[0]); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(V[1], -1, 0) - V[1], axis=1))]); F, UV = [], []; hs = [(r - r0) / ns * self.p["sl"] for r in rows]
        ro, co = lighter.loft(np.array(V), 0.0012, True, must_rows=(1, len(rows) - 2), must_cols=(0, k - 1))
        for a, d in zip(ro[:-1], ro[1:]):
            for i, b in enumerate(co): c = co[(i + 1) % len(co)]; e = c if i + 1 < len(co) else m + c; F.append([a * m + b, a * m + c, d * m + c, d * m + b]); UV += [(acc[b], hs[a]), (acc[m] + acc[c] if e >= m else acc[e], hs[a]), (acc[m] + acc[c] if e >= m else acc[e], hs[d]), (acc[b], hs[d])]
        V, N = np.concatenate(V), np.concatenate(N); F, UV = oriented(V, F, UV, N); V, F = used(V, F); return np_mesh(name, V, F, UV, mat, angle=60)
    def shell(self, name, mats, bands=None, inside=0.30, hem=0.04, cuff=0.035, lining=None, t=0.0013, uv_off=(0, 0), skin=False):
        """The garment itself: outside, the inner side near all openings, and turned edges. mats[0] cloth, mats[1] rib. bands = {"hem": h, "cuff": h} heights that get mats[1]; lining = material number of the inside.
        skin: only the outside; line() gives it the inside after the thinning."""
        bands = bands or {}; V, F, UV, MI = [], [], [], []; L, p = self.L, self.p; ln = 0 if lining is None else lining; cnt = [0]
        def put(G, N, U, row_mat, keep, flip, inner):
            base = cnt[0]; m, n = G.shape[0], G.shape[1]; V.append((G - N * (t if inner else 0)).reshape(-1, 3)); cnt[0] += m * n; fl = flip != inner
            for j in range(m - 1):
                for i in range(n - 1):
                    if keep(j, i): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q[::-1] if fl else q; F.append([base + a * n + b for a, b in q]); UV.extend([(U[a, b, 0] + uv_off[0] + (0.37 if inner else 0), U[a, b, 1] + uv_off[1]) for a, b in q]); MI.append(ln if inner else row_mat(j, i))
            return base
        def rim(b0, b1, ids, flip, m):
            for a, b in zip(ids[:-1], ids[1:]): q = [b0 + a, b0 + b, b1 + b, b1 + a]; F.append(q[::-1] if flip else q); UV.extend([(0, 0), (0.01, 0), (0.01, 0.002), (0, 0.002)]); MI.append(m)
        clip = p.get("clip")
        for G, N, U, back in ((self.F, self.nF, self.uF, False), (self.B, self.nB, self.uB, True)):
            z = U[..., 1]; n = G.shape[1]; M = G.shape[0] - 1; hm = bands.get("hem", 0); mt = lambda j, i: 1 if hm and z[j + 1, i] <= hm + 0.006 else 0; ao = not self.S and not clip; xs = np.abs(U[..., 0])
            b0 = put(G, N, U + (0.53 if back else 0), mt, lambda j, i: True, back, False)
            if skin: continue
            b1 = put(G, N, U + (0.53 if back else 0), mt, lambda j, i: z[j, i] > L - inside or z[j + 1, i] <= hem + 0.01 + p.get("tail", 0) * (abs(i * 2 / (n - 1) - 1)) ** 3.5 or (ao and j >= self.Ju - 1 and xs[j, i] > p["ws"] * 0.7), back, True)
            rim(b0, b1, list(range(n)), not back, 1 if hm else 0); rim(b0, b1, [M * n + i for i in range(n) if xs[-1, i] <= p["wn"] + 1e-6 or clip], back, 0)
            if ao:
                for i, s in ((0, 0), (n - 1, 1)): rim(b0, b1, [j * n + i for j in range(self.Ju, M + 1)], (s == 0) == (not back), 0)
        for s, pr in self.S.items():
            for G, back in zip(pr, (False, True)):
                N = grid_normals(G); N *= -1 if (N[..., 1].mean() > 0) != back else 1; fl = (s > 0) != back; m, n = G.shape[0], G.shape[1]; sl = p["sl"]; a = np.arange(m)[:, None] / (m - 1); U = np.zeros((m, n, 2)); U[..., 1] = 0.9 - a * sl; U[..., 0] = (np.arange(n)[None] / (n - 1) - 0.5) * (p["ad"] + (p["wc"] - p["ad"]) * a) + 1.3 + 0.6 * back + s; cu = bands.get("cuff", 0)
                b0 = put(G, N, U, lambda j, i: 1 if cu and (m - 1 - j) / (m - 1) * sl <= cu + 0.006 else 0, lambda j, i: True, fl, False)
                if skin: continue
                b1 = put(G, N, U, lambda j, i: 0, lambda j, i: (m - 1 - j) / (m - 1) * sl <= cuff + 0.01, fl, True); rim(b0, b1, [(m - 1) * n + i for i in range(n)], fl, 1 if cu else 0)
        A = np.concatenate(V); used = np.unique([i for f in F for i in f]); ren = np.zeros(len(A), int); ren[used] = np.arange(len(used)); return np_mesh(name, A[used], [[ren[i] for i in f] for f in F], UV, mats, mat_index=MI, angle=85)

def line(C, body, bands=None, inside=0.30, hem=0.04, cuff=0.035, lining=None, t=0.0013, uv_off=(0, 0)):
    """The inner side near the openings and the turned edges, laid under a skin that is thinned already: the same triangles, one cloth thickness further in. Thinning both sides
    together let them cut through each other wherever the cloth is thin: black holes at the hem of shirts and dresses (seen 26 Dec 01:18)."""
    me = body.data; ln = 0 if lining is None else lining; p, L = C.p, C.L; nv, nf = len(me.vertices), len(me.polygons); V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); W = np.empty(nv * 3); me.vertices.foreach_get("normal", W); W = W.reshape(-1, 3)
    F = [list(f.vertices) for f in me.polygons]; UV = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", UV); UV = UV.reshape(-1, 2); MI = [f.material_index for f in me.polygons]; at = np.cumsum([0] + [len(f) for f in F]); par = list(range(nv)); bands = bands or {}
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for f in F:
        for q in f[1:]: a, b = root(f[0]), root(q); par[max(a, b)] = min(a, b)
    ids = sorted({root(f[0]) for f in F}); sheets = [("body", 0, C.uF), ("body", 1, C.uB)] + [("sleeve", (s, b), None) for s in C.S for b in (0, 1)]          # shell() lays the sheets one after the other, none is joined to its neighbour
    if len(ids) < len(sheets): print(f"GARMENT {C.p}: {len(ids)} sheets of cloth, {len(sheets)} expected, left without inside"); return body
    size = {}; of = {}; i = -1
    for f in F: q = root(f[0]); size[q] = size.get(q, 0) + 1
    big = set(sorted(ids, key=lambda q: -size[q])[:len(sheets)])          # a crumb that came off belongs to the sheet before it
    for r in ids: i += r in big; of[r] = sheets[max(i, 0)]
    lead = [of[root(f[0])] for f in F]
    if bands:                                                # ribbed hem and cuffs: the triangles are cut along the seam, otherwise it has teeth (the thinning knows no border between two cloths; seen 26 Dec 01:29)
        F2, UV2, MI2, L2, new, VV, WW = [], [], [], [], {}, list(V), list(W)
        for k, f in enumerate(F):
            what, w = lead[k][:2]; u = UV[at[k]:at[k + 1]]; h = bands.get("hem" if what == "body" else "cuff", 0); z = u[:, 1] - uv_off[1] - (0.53 * w if what == "body" else 0.9 - p["sl"]) - h - 0.003; low, up = [], []
            for i, a in enumerate(f):
                j = (i + 1) % len(f); b = f[j]; (low if z[i] <= 0 else up).append((a, u[i]))
                if (z[i] <= 0) != (z[j] <= 0):
                    e = (min(a, b), max(a, b)); s = z[i] / (z[i] - z[j])
                    if e not in new: new[e] = len(VV); VV.append(V[a] + (V[b] - V[a]) * s); q = W[a] + (W[b] - W[a]) * s; WW.append(q / max(np.linalg.norm(q), 1e-9))
                    c = (new[e], u[i] + (u[j] - u[i]) * s); low.append(c); up.append(c)
            for part, m in ((low, 1), (up, 0)):
                if len(part) > 2: F2.append([q[0] for q in part]); UV2 += [q[1] for q in part]; MI2.append(m); L2.append(lead[k])
        V, W, F, UV, MI, lead, nv = np.array(VV), np.array(WW), F2, np.array(UV2), MI2, L2, len(VV); at = np.cumsum([0] + [len(f) for f in F])
    clip = p.get("clip"); ao = not C.S and not clip; tail = p.get("tail", 0); G, GU, GM, hems = [], [], [], {"body": bands.get("hem"), "sleeve": bands.get("cuff")}; to = {}; X = []
    def inner(i):
        if i not in to: to[i] = nv + len(X); X.append(V[i] - W[i] * t)
        return to[i]
    cnt = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): cnt[(min(a, b), max(a, b))] = cnt.get((min(a, b), max(a, b)), 0) + 1
    for k, f in enumerate(F):
        what, w, U = lead[k]; u = UV[at[k]:at[k + 1]] - uv_off
        if what == "body":
            q = u - 0.53 * w; x, z = q[:, 0], q[:, 1]; half = np.abs(U[0, :, 0]).max(); low = z <= hem + 0.01 + tail * np.clip(np.abs(x) / half, 0, 1) ** 3.5; side = U[C.Ju:, 0, :]
            arm = np.array([z[i] >= side[0, 1] - 0.002 and min(np.hypot(np.abs(side[:, 0]) - abs(x[i]), side[:, 1] - z[i])) < 0.012 for i in range(len(f))]) if ao else np.zeros(len(f), bool); take = (z > L - inside).any() or low.any() or arm.any()
            edge_z = np.interp(x, U[0, :, 0], U[0, :, 1]); hemline = np.abs(z - edge_z) < 0.004; top = np.interp(x, U[-1, :, 0], U[-1, :, 1]); neck = (np.abs(z - top) < 0.004) & ((np.abs(x) <= p["wn"] + 0.003) | bool(clip)); sets = [hemline, neck, arm]
        else: z = u[:, 1]; end = 0.9 - p["sl"]; take = (z <= end + cuff + 0.012).any(); sets = [z <= end + 0.003]
        if not take: continue
        G.append([inner(i) for i in f][::-1]); GU += [(a + uv_off[0] + 0.37, b + uv_off[1]) for a, b in u[::-1]]; GM.append(ln)
        for i, (a, b) in enumerate(zip(f, f[1:] + f[:1])):
            j = (i + 1) % len(f)
            if cnt[(min(a, b), max(a, b))] == 1 and any(e[i] and e[j] for e in sets): G.append([b, a, inner(a), inner(b)]); GU += [(0.01, 0), (0, 0), (0, 0.002), (0.01, 0.002)]; GM.append(1 if hems[what] else 0)
    o = np_mesh(body.name, np.concatenate([V, np.array(X).reshape(-1, 3)]), F + G, np.concatenate([UV, np.array(GU).reshape(-1, 2)]), list(me.materials), mat_index=MI + GM, angle=60); body.data = o.data; import bpy; bpy.data.objects.remove(o); return body

def reseat(parts, V0, F0, body):
    """The cloth loses four fifths of its triangles after everything is cut to it, and its surface moves by up to some millimetres. Takes the sewn parts along, so that none of them sinks in."""
    from mathutils.bvhtree import BVHTree
    P = [tuple(v.co) for v in body.data.vertices]; A, B = BVHTree.FromPolygons([tuple(map(float, v)) for v in V0], F0), BVHTree.FromPolygons(P, [list(p.vertices) for p in body.data.polygons])
    for o in parts:
        for v in o.data.vertices:
            a = A.find_nearest(v.co, 0.015)
            if a[0] is None: continue
            b = min((q for q in B.find_nearest_range(a[0], 0.015) if q[1].dot(a[1]) > 0.2), key=lambda q: q[3], default=None)          # of the same sheet: the other one lies 2 mm behind it and looks the other way
            if b is not None: v.co = v.co + (b[0] - a[0])
        o.data.update()

def ring_dirs(R):
    """Outwards (level) and upwards at every point of the neckline."""
    c = R.mean(0); o = R - c; o[:, 2] = 0; o[:, 1] *= 2.0; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); o = (np.roll(o, 1, 0) + 2 * o + np.roll(o, -1, 0)) / 4; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); return o, np.tile([0.0, 0.0, 1.0], (len(R), 1))

def lattice(name, G, mat, closed=False, swap=False, uv0=(0, 0), angle=70, both=0.0, caps=False, err=None):
    """Mesh of a lattice (rows, columns, 3), looking along columns x rows. closed: the columns form a ring, caps closes its ends. UVs = metres along both ways. both > 0: thickness, with a back side.
    err: rows and columns that carry the shape by less than this (metres) are left out."""
    if err: G = np.asarray(G, float); G = G[np.ix_(*lighter.loft(G, err, closed))]
    m, n = G.shape[0], G.shape[1]; k = n if closed else n - 1; mid = G[m // 2]; du = np.concatenate([[0], np.cumsum(np.linalg.norm((np.roll(mid, -1, 0) - mid)[:k], axis=1))]); dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, n // 2], axis=0), axis=1))]); F, UV = [], []
    for j in range(m - 1):
        for i in range(k): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * n + b % n for a, b in q]); UV += [((dv[a], du[b]) if swap else (du[b], dv[a])) for a, b in q]
    if caps:
        for r, st in ((0, -1), (m - 1, 1)): F.append([r * n + i for i in range(n)][::st]); UV += [(du[i % len(du)], 0.0) for i in range(n)][::st]
    UV = np.array(UV) + uv0; o = np_mesh(name, G.reshape(-1, 3), F, UV, mat, angle=angle); return hl.solidify(o, both, 0) if both else o
