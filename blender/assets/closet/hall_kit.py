"""Drawing kit of the hall_* modules (cook/lanes/D/closets.md): the kit of the drawers (inside_parts, st_common) plus one more picture sheet.

Cells: "%name" = my sheet (assets-src/generated/d_closets/atlas.json, material clo_atlas), "$name" = ins_atlas, "name" = dt_atlas, "!name" = dt_ink, "@name" = any normal material with metre UVs.
Frame of everything: origin at the middle of the footprint, front -Y. Hanging things: origin where the hook or the rod carries them. After a change here build the hall_* modules with --force."""
import json, math, random, sys
import hl
for _p in ("small", "living"):
    _d = f"{hl.ROOT}/blender/assets/{_p}"
    if _d not in sys.path: sys.path.append(_d)
import numpy as np                                     # noqa: E402
import st_common as st                                 # noqa: E402  (the modules take it from here: the path is set above)
import inside_parts as ip                              # noqa: E402
from st_common import LIFT, get_co, noise, np_mesh, ring_xy, set_co      # noqa: E402,F401
from mathutils import Matrix, Vector                   # noqa: E402

GEN = f"{hl.ROOT}/assets-src/generated/d_closets/atlas.json"
ROD_R = 0.0155                                         # closet rod, the same as garment_kit
_sheet = {}

def sheet():
    if not _sheet:
        with open(GEN, encoding="utf-8") as f: _sheet.update(json.load(f))
    return _sheet

# How far a drawn pattern has to be moved to lie on itself again (m, across and along). Cells that are not here are plain cloth, paper or tint: they may be moved by any amount.
PERIOD = {"perc_stripe": (0.022, 0), "perc_star": (0.030, 0.060), "flannel": (0.080, 0.080), "quilt": (0.120, 0.120), "wrap_a": (0.100, 0.050), "wrap_b": (0.0661, 0.0661), "wrap_d": (0.015, 0), "shade_linen": (0.01496, 0), "heat_cloth": (0.0225, 0.0225), "knit_rib": (0.010, 0), "mop_paper": (0.0098, 0.0098), "knit_purple": (0.005, 0.00363), "knit_orange": (0.005, 0.00363), "knit_grey": (0.005, 0.00363)}

def tile(o, uv, C, per, r):
    """Metre UVs -> 0..1 of a cell C = (w, h), face by face: every face is moved as a whole until it lies inside the cell, a pattern only by whole repeats, so it runs on across the seam.
    (Mirroring every corner by itself, as the older kits do, squeezes the picture of each face that crosses the border: it shows as smears as soon as faces are as large as the cell.) A face larger than the cell gets the whole cell."""
    n = len(o.data.polygons); a, m = np.empty(n, np.int32), np.empty(n, np.int32); o.data.polygons.foreach_get("loop_start", a); o.data.polygons.foreach_get("loop_total", m); C = np.array(C)
    uv = uv + [r.uniform(0, C[0]), r.uniform(0, C[1])]; lo = np.minimum.reduceat(uv, a, axis=0); e = np.maximum(np.maximum.reduceat(uv, a, axis=0) - lo, 1e-9); q = np.minimum(1.0, C / e); w = e * q; at = np.empty_like(lo)
    for i in (0, 1):
        P = max(1, int(C[i] / per[i] + 0.02)) * per[i] if per[i] else C[i]; x = lo[:, i] - np.floor(lo[:, i] / P) * P; over = np.maximum(x + w[:, i] - C[i], 0); x -= np.ceil(over / per[i] - 1e-6) * per[i] if per[i] else over; at[:, i] = np.maximum(x, 0)
    f = np.repeat(np.arange(n), m); return (at[f] + (uv - lo[f]) * q[f]) / C

def to_sheet(o, A, name, mode="fold", seed=0, turn=False, scale=1.0):
    """fold: metre UVs, face by face into the cell (cloth, tints, patterns), fit: once along the cell, cover: UV 0-1 = the whole picture."""
    c = A["cells"][name]; S = A["size"]; uv = st.get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]; uv = uv * scale
        if mode == "fit": lo = uv.min(0); e = np.maximum(uv.max(0) - lo, 1e-6); q = np.minimum(1.0, np.array([W, H]) / e); uv = ((uv - lo) * q + np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * q, 0)) / [W, H]
        else: uv = tile(o, uv, (W, H), PERIOD.get(name, (0, 0)), r)
    uv = 0.004 + np.clip(uv, 0, 1) * 0.992
    st.set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1)); return o

def slab(w, t, nx=5, segs=2):
    """Cross section of a flat strip with round edges, its long sides divided so that they can wave."""
    p = hl.rounded_rect(w, t, t * 0.46, segs); out = []
    for i, a in enumerate(p):
        b = p[(i + 1) % len(p)]; out.append(a)
        if abs(b[0] - a[0]) > w * 0.5: out += [(a[0] + (b[0] - a[0]) * j / nx, a[1]) for j in range(1, nx)]
    return out

class Kit(ip.Kit):
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] not in "%$": return super().keep(o, cell, mode, turn, scale, dens)
        st.bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat("clo_atlas" if cell[0] == "%" else "ins_atlas")); to_sheet(o, sheet() if cell[0] == "%" else ip.sheet(), cell[1:], mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((1.0 if dens is None else dens) * 1000); return o

    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)

    def joint(self, **hs):
        """This kit (a child) becomes a moving part: its parts are joined, the pivot is the empty."""
        if self.parts: self.join(rest=None)
        self.ctx.hs(self.root, hs); return self.root

    # -- prints in the size they were drawn in
    def size_of(self, cell): c = sheet()["cells"][cell[1:]]; return c["w"] / c["ppm"], c["h"] / c["ppm"]
    def stick(self, cell, at, rot=(0, 0, 0), w=None, nx=1, ny=1, fn=None):
        """A print standing upright, facing -Y. Put it 0.3 to 0.6 mm in front of its surface."""
        a, b = self.size_of(cell); q = w / a if w else 1.0; return self.picture(cell, a * q, b * q, at, rot, nx, ny, fn)
    def lay(self, cell, at, turn=0.0, w=None):
        """A print lying face up, its top to +Y before the turn (degrees about Z)."""
        a, b = self.size_of(cell); q = w / a if w else 1.0; return self.picture(cell, a * q, b * q, at, (-90, 0, turn))

    def disc(self, cell, u, v, ru, rv, r, at, rot=(0, 0, 0), n=20):
        """A round piece cut out of a picture: circle of radius r (m) facing -Y, middle at `at`, showing the ellipse ru x rv round (u, v) of the cell (all 0..1)."""
        P = [(0.0, 0.0, 0.0)] + [(r * math.cos(a), 0.0, r * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n))]; F, UV = [], []
        for i in range(n): q = (0, i + 1, (i + 1) % n + 1); F.append(list(q)); UV += [(u + ru * P[j][0] / r, v + rv * P[j][2] / r) for j in q]
        return self.keep(np_mesh("p", np.array(P), F, UV, None, None, at, rot), cell, "cover", dens=0.0)

    # -- cloth and thin sheets
    def grid(self, cell, G, t=0.0006, mode="fold", dens=0.3, scale=1.0, back=None):
        """Thin sheet through a grid of points (rows, columns, 3) with a front and a back, t apart. The front looks along d(column) x d(row). mode "cover": the picture once over the front (row 0 = below), the back mirrored or in the cell `back`.
        Front and back begin every quad at the same corner: both are cut along the same diagonal, otherwise the back shows through where a thin sheet is bent."""
        G = np.asarray(G, float); R, C = G.shape[0] - 1, G.shape[1] - 1; n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); out = []
        ac = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))]); ar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
        U = (lambda j, i: (i / C, j / R)) if mode == "cover" else (lambda j, i: (ac[i], ar[j]))
        for s in (1, -1):
            P = (G + n * s * t / 2).reshape(-1, 3); F, UV = [], []
            for j in range(R):
                for i in range(C):
                    q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q if s > 0 else [q[0], q[3], q[2], q[1]]; F.append([a * (C + 1) + b for a, b in q]); UV += [U(a, b) for a, b in q]
            out.append(self.keep(np_mesh("p", P, F, UV, None, angle=70), cell if s > 0 or not back else back, mode if s > 0 or not back else "fold", scale=scale, dens=dens if s > 0 else 0.0))
        return out

    def in_front(self, G, gap=0.0015, r=0.014, first=0):
        """Moves the points of a sheet (rows, columns, 3) towards -Y until they lie before everything built so far, then takes the dents out: for a print on something crumpled."""
        G = np.array(G, float); Q = []
        for o in self.parts[first:]:
            P = get_co(o)
            for p in o.data.polygons: q = P[list(p.vertices)]; m = q.mean(0); Q += [q, (q + m) / 2, (q + np.roll(q, -1, 0)) / 2, m[None]]
        Q = np.concatenate(Q); R, C = G.shape[:2]
        for j in range(R):
            for i in range(C):
                n = Q[np.hypot(Q[:, 0] - G[j, i, 0], Q[:, 2] - G[j, i, 2]) < r]
                if len(n): G[j, i, 1] = min(G[j, i, 1], n[:, 1].min() - gap)
        for _ in range(3): y = np.pad(G[:, :, 1], 1, mode="edge"); G[:, :, 1] = np.minimum(G[:, :, 1], (y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:]) / 4)
        return G

    def fold(self, cell, w, d, h, m=2, at=(0, 0, 0), yaw=0.0, soft=1.0, ragged=0.012, arc=6, nx=5, dens=0.22):
        """Folded cloth as it lies on a shelf: m layers laid round each other like the pages of a booklet, the round fold in front (-Y), the edges behind. w x d x h outside, `at` = middle of the underside, nothing is higher than h.
        soft: how much it sags and waves (0.4 sheet from the shop, 1 towel, 2 fitted sheet), ragged: how far the edges behind stand back (m). About 250 * m quads."""
        r = self.r; t = h / (2 * m); a0 = len(self.parts); ry = min(h * 0.44, 0.045); yc = -d / 2 + ry; ny = max(4, math.ceil((d - ry) / 0.070) + 1)
        for i in range(m):
            q = h / 2 - t * (i + 0.5); e = max(ry - t * (i + 0.5), t * 0.35); b1, b2 = d / 2 - ragged * r.random(), d / 2 - ragged * r.random(); dx = r.uniform(-1, 1) * 0.0025 * soft * (i > 0)
            path = [(dx, y, h / 2 - q) for y in np.linspace(b1, yc, ny)] + [(dx, yc - e * math.sin(u), h / 2 - q * math.cos(u)) for u in np.linspace(0, math.pi, arc + 1)[1:-1]] + [(dx, y, h / 2 + q) for y in np.linspace(yc, b2, ny)]
            self.sweep(cell, path, slab(w * (1 - 0.018 * r.random() * (i > 0)), t * 0.985, nx), dens=dens)
        s, k, tw = r.uniform(0, 50), r.uniform(-1, 1) * 0.030 * soft, r.uniform(-1, 1) * 0.0022 * soft
        def fn(P):
            Q = P.copy(); x, y, z = P.T; v = np.clip(z / h, 0, 1); u = np.abs(x) / (w / 2); p = np.stack([x, y, np.full(len(x), s)], 1)
            Q[:, 2] = z - v * soft * (0.055 * h * u ** 5 + 0.0012 * (1 + noise(p, 14, 3)) + 0.0006 * (1 + noise(p, 34, 5)))
            Q[:, 0] += k * v * y + 0.0016 * soft * noise(np.stack([z * 3, y, x * 0 + s], 1), 18, 7) + tw * np.sin(z / h * 7); Q[:, 1] += -k * v * x * (y > 0) + 0.0014 * soft * noise(np.stack([x, z * 2, x * 0 + s + 9], 1), 13, 9); Q[:, 2] = np.maximum(Q[:, 2], 0.0); return Q
        Q = [fn(get_co(o)) for o in self.parts[a0:]]; top = h / max(q[:, 2].max() for q in Q)
        for o, q in zip(self.parts[a0:], Q): q[:, 2] *= top; set_co(o, q, 66)
        self.turn(Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z"), a0); return self.parts[a0:]

    def top_at(self, x, y, r=0.05, first=0):
        """How high the parts reach near (x, y): the highest point within r, else the highest of all."""
        P = np.concatenate([get_co(o) for o in self.parts[first:]]); q = P[np.hypot(P[:, 0] - x, P[:, 1] - y) < r]; return float((q if len(q) else P)[:, 2].max())

    def flat(self, cell, path, wide, thick, n=12, wave=0.0, dens=0.15, angle=72):
        """Soft hollow thing pressed flat (sock, mitten, hat): lies on z 0 along the line path = [(x, y), ...]; wide = half width and thick = height at every point (one number or a list). wave: bumps of the upper side in metres."""
        P = np.asarray(path, float); m = len(P); W, H = np.broadcast_to(np.asarray(wide, float), m), np.broadcast_to(np.asarray(thick, float), m); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]; N = np.stack([T[:, 1], -T[:, 0]], 1); s = self.r.uniform(0, 50); S = []
        for i in range(m):
            q = []
            for j in range(n):
                a = 2 * math.pi * j / n; c, u = math.cos(a), math.sin(a); b = W[i] * math.copysign(abs(c) ** 0.8, c); z = H[i] / 2 * (1 + math.copysign(abs(u) ** 0.7, u)); q.append((P[i, 0] + N[i, 0] * b, P[i, 1] + N[i, 1] * b, z + (wave * math.sin(61 * (P[i, 1] + b) + s) * math.sin(47 * P[i, 0] + 38 * b + s) if u > 0.3 else 0)))
            S.append(q)
        return self.loft(cell, S, angle=angle, dens=dens)

    def mitten(self, cell, cuff, size=1.0, side=1):
        """Knitted mitten of a child, 17 cm, flat on z 0, finger tips to -Y, the thumb on the side `side`. Returns the number of the first part."""
        a0 = len(self.parts); q = size; self.flat(cell, [(0, y * q) for y in (0.030, 0.010, -0.012, -0.035, -0.056, -0.074, -0.086, -0.0905)], [0.0300 * q, 0.0355 * q, 0.0390 * q, 0.0400 * q, 0.0370 * q, 0.0290 * q, 0.0165 * q, 0.0040 * q], [0.014, 0.017, 0.019, 0.019, 0.018, 0.016, 0.013, 0.008], wave=0.0008)
        self.flat(cell, [(side * x * q, y * q) for x, y in ((0.026, 0.006), (0.040, -0.008), (0.052, -0.024), (0.057, -0.036), (0.0585, -0.0415))], [0.0125 * q, 0.0140 * q, 0.0130 * q, 0.0085 * q, 0.0025 * q], [0.015, 0.0165, 0.016, 0.012, 0.007], n=10)
        self.flat(cuff, [(0, y * q) for y in (0.082, 0.078, 0.055, 0.032, 0.027)], [0.0290 * q, 0.0315 * q, 0.0305 * q, 0.0320 * q, 0.0295 * q], [0.0150, 0.0175, 0.0170, 0.0180, 0.0150]); return a0

    def crumple(self, cell, size, at=(0, 0, 0), rot=(0, 0, 0), amp=0.16, step=0.03, f=16.0, seed=0, flat=0.0, dens=0.08, r=0.4):
        """A thing pressed together by hand (plastic bag, balled sheet): a soft box whose skin goes in and out in folds. at = its middle. flat: 0..1 how much the underside stays level."""
        s = self.seed * 3.7 + seed * 11.3; h = np.array(size) / 2
        def fn(P):
            q = P / h; L = np.maximum(np.linalg.norm(q, axis=1), 1e-6)[:, None]; n = P / np.maximum(np.linalg.norm(P, axis=1), 1e-6)[:, None]; p = P + s
            a = np.abs(noise(p, f, 3)) * 1.5 - 0.62; b = noise(p, f * 2.3, 5) * 0.34; g = (a + b)[:, None] * amp * min(size); w = 1 - flat * np.clip((-q[:, 2:3] - 0.55) / 0.4, 0, 1); return P + n * g * w * np.minimum(L, 1.0)
        return self.soft(cell, size, at, rot, min(size) * r, step, 2, fn, dens=dens)

    def cord(self, cell, pts, r=0.0028, n=5, smooth=4, **kw):
        """Flex, string, strap: a curve through the points."""
        return self.tube(cell, pts, r, n, smooth=smooth, dens=0.0, **kw)

    def coil(self, cell, at, a, b, turns=2.5, r=0.0028, n=5, step=16, lift=1.9, tail=()):
        """Cord laid down in loops: ellipse a x b, every turn on top of the last (lift * r higher) and a little beside it. at = middle on the support."""
        q = self.r; P = []
        for i in range(int(turns * step) + 1): u = 2 * math.pi * i / step; g = u / (2 * math.pi); o = 1 + 0.07 * math.sin(g * 5.1 + self.seed); P.append((at[0] + a * o * math.cos(u) + 0.004 * math.sin(3 * u + g), at[1] + b * o * math.sin(u) + q.uniform(-0.001, 0.001), at[2] + r + lift * r * g))
        return self.tube(cell, P + [tuple(p) for p in tail], r, n, dens=0.0)

def assembler(table):
    """build() of a module: kind picks the function, every function gets (kit, **params)."""
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build
