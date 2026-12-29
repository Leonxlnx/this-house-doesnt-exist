"""Light probes of a room: a grid of second order spherical harmonics, baked together with the lightmaps (see bake.py).

Every probe is a ball of 32 tiny white squares. Baking them gives irradiance / pi for 32 directions, a least squares fit gives the 9 coefficients.
Probes inside furniture or walls come out black; the app fills them from their lit neighbours (app/src/world/light.js, repair).
"""
import json, math
import numpy as np
import scenelib as sl

MOST = 2500                       # probes per room
DIRS, TEX, HALF, RADIUS = 32, 3, 0.004, 0.012          # directions, texels per square and axis, half size and distance of a square

def directions(n=DIRS):
    k = np.arange(n) + 0.5; z = 1 - 2 * k / n; r = np.sqrt(1 - z * z); a = np.pi * (1 + 5 ** 0.5) * k; return np.stack([r * np.cos(a), r * np.sin(a), z], 1)

def basis(d):
    """The 9 real harmonics in the order of app/src/core/README.md, Blender axes."""
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    return np.stack([0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y, 1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)], 1)

NEAR = ((-6.0, -14.0, -1.4), (30.0, 24.0, 3.4))        # outdoors only the part of the lot where a person walks, further away the app uses the sky alone
def region(room, box, step):
    """Box and step of the grid of a room."""
    if not sl.is_outdoor(room): return box, step
    lo, hi = np.maximum(box[0], NEAR[0]), np.minimum(box[1], NEAR[1]); return ([box[0], box[1]] if (hi - lo).min() < 0.5 else [lo.tolist(), hi.tolist()]), 2.5 * step

class Grid:
    def __init__(self, box, step=0.8, margin=0.35):
        lo, hi = np.array(box[0], float), np.array(box[1], float); lo[2] += 0.3; self.count, self.step, self.origin = [], [], []          # aabb starts 0.3 below the floor
        while np.prod(np.maximum((hi - lo) / step, 0) + 1) > MOST: step *= 1.15
        for i in range(3):
            m = min((0.22 if i == 2 else margin), (hi[i] - lo[i]) / 2); a, b = lo[i] + m, hi[i] - m; n = max(1, int(math.ceil((b - a) / (step if i < 2 else step * 1.1) - 0.15)) + 1); self.count.append(n); self.step.append((b - a) / (n - 1) if n > 1 else step); self.origin.append(a)
        self.total = int(np.prod(self.count)); self.dark = 0

    def points(self):
        nx, ny, nz = self.count; i = np.arange(self.total); g = np.stack([i % nx, i // nx % ny, i // (nx * ny)], 1); return np.array(self.origin) + g * np.array(self.step)

    def side(self): return int(math.ceil(math.sqrt(self.total * DIRS)))

    def quads(self):
        """Triangles (2 per square): positions, normals, uv, and the size of their picture."""
        D = directions(); up = np.where(np.abs(D[:, 2:3]) < 0.9, [[0.0, 0, 1]], [[1.0, 0, 0]]); X = np.cross(up, D); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(D, X); s = self.side()
        c = (self.points()[:, None] + D[None] * RADIUS).reshape(-1, 3); X, Y, D = [np.tile(v, (self.total, 1)) for v in (X, Y, D)]; n = len(c); i = np.arange(n); corner = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        p = np.stack([c + (X * a + Y * b) * HALF for a, b in corner], 1); e = 0.01; uv = np.stack([np.stack([(i % s) * TEX + (TEX if a > 0 else 0) + e * a, (i // s) * TEX + (TEX if b > 0 else 0) + e * b], 1) for a, b in corner], 1) / (s * TEX)
        t = np.array([[0, 1, 2], [0, 2, 3]]); P = p[:, t].reshape(-1, 3, 3); U = uv[:, t].reshape(-1, 3, 2); N = np.repeat(np.repeat(D[:, None], 2, 1).reshape(-1, 3)[:, None], 3, 1); return P.astype(np.float32), N.astype(np.float32), U.astype(np.float32), s * TEX

    def fit(self, pic, mask):
        """Baked picture (first row at the bottom) -> (probes, 9, 3)."""
        s = self.side(); a = np.where(mask[..., None], pic, 0).reshape(s, TEX, s, TEX, 3).sum((1, 3)); w = mask.reshape(s, TEX, s, TEX).sum((1, 3)); v = (a / np.maximum(w, 1)[..., None]).reshape(-1, 3)[:self.total * DIRS].reshape(self.total, DIRS, 3)
        k = np.linalg.pinv(basis(directions())); return np.einsum("qd,pdc->pqc", k, v)

    def write(self, room, files):
        sh = {}
        for g, f in files.items():
            try: a = np.load(f)
            except OSError: continue
            if a.shape == (self.total, 9, 3): sh[g] = a
        if "sky" not in sh: sh["sky"] = np.zeros((self.total, 9, 3), np.float32)
        m = sh["sky"][:, 0].mean(1); self.dark = int((m < np.median(m) * 0.04).sum()); flat = lambda a: [float(f"{x:.4g}") for x in a.reshape(-1)]
        doc = {"origin": [round(x, 4) for x in self.origin], "step": [round(x, 5) for x in self.step], "count": self.count, "axes": "blender", "kind": "irradiance", "sh": flat(sh["sky"]), "groups": {g: flat(a) for g, a in sh.items() if g != "sky"}}
        path = f"probes/{room}.json"; sl.write_atomic(f"{sl.BUILD}/{path}", json.dumps(doc, separators=(",", ":"))); return path
