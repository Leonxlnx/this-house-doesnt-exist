"""Kit of the topic "yard" (cook/lanes/C/yard.md): the numpy mesh builder of site_common plus sheets with cells, planks with grain, cushions, chains and cloth.
Material names: "name" = material, UV in metres. "#cell" = yard_atlas (plain colours and prints), "$cell" = yard_cloth, "%cell" = yard_ink (marks with alpha). Plain cells are folded over any size,
a "!" behind the name ("#dial!") means: the UV 0 to 1 is the whole print. Everything works without Blender up to done(), so cook/tools and plain Python can build and measure it.

Frame of all things: origin on the ground in the middle of the footprint, front -Y."""
import json, math, os, sys
import numpy as np
import site_common as S
from site_common import move, unit, TAU

HERE = os.path.dirname(os.path.abspath(__file__)); GEN = os.path.normpath(os.path.join(HERE, "..", "..", "..", "assets-src", "generated", "yard")); DATA = os.path.join(HERE, "_data")
_sheet = {}
FILES = {"#": ("atlas", "yard_atlas"), "$": ("cloth", "yard_cloth"), "%": ("ink", "yard_ink")}
def sheet(n):
    if n not in _sheet:
        with open(os.path.join(GEN, n + ".json"), encoding="utf-8") as f: _sheet[n] = json.load(f)
    return _sheet[n]
def cell_size(name):
    """Width and height of a print in metres, as it was drawn."""
    c = sheet(FILES[name[0]][0])["cells"][name[1:].rstrip("!")]; return c["w"] / c["ppm"], c["h"] / c["ppm"]
def rng(*key): return S.rng("yard", *key)
def frame(p, z, x=(1, 0, 0)):
    """Matrix with its Z axis along z and its X axis near x."""
    z = unit(np.asarray(z, float)); x = np.asarray(x, float); x = x if abs(unit(x).dot(z)) < 0.98 else np.array([0, 1.0, 0]); y = unit(np.cross(z, x)); T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = np.cross(y, z), y, z, p; return T
def euler(T):
    """Degrees (x, y, z) of a rotation matrix, order X then Y then Z."""
    R = np.asarray(T)[:3, :3]; return (math.degrees(math.atan2(R[2, 1], R[2, 2])), math.degrees(-math.asin(max(-1, min(1, R[2, 0])))), math.degrees(math.atan2(R[1, 0], R[0, 0])))

class Y(S.Mesh):
    def add(self, V, F, UV, mat, N=None, sharp=48, M=None, z=None):
        if mat[:1] in FILES:
            fn, mt = FILES[mat[0]]; A = sheet(fn); whole = mat.endswith("!"); c = A["cells"][mat[1:].rstrip("!")]; Q = A["size"]; W, H = c["w"] / c["ppm"], c["h"] / c["ppm"]
            def cv(u):
                u = np.array(u, float)
                if not whole: u = (u / [W, H]) % 2.0; u = np.where(u > 1, 2 - u, u)
                u = 0.006 + np.clip(u, 0, 1) * 0.988; return np.stack([(c["x"] + u[..., 0] * c["w"]) / Q, 1 - (c["y"] + (1 - u[..., 1]) * c["h"]) / Q], -1)
            UV = [cv(u) for u in UV] if isinstance(UV, list) else cv(UV); mat = mt
        return super().add(V, F, UV, mat, N, sharp, M, z)

    # ---- bars and boards
    def rod(self, a, b, r, mat, n=12, r2=None, M=None):
        return self.tube([a, b], [r, r if r2 is None else r2], mat, n, M=M)
    def pipe(self, pts, r, mat, n=12, bend=0.04, M=None, k=4, closed=False, flat=1.0):
        """Bent tube: straight pieces with round corners of the radius `bend`."""
        P = [np.asarray(p, float) for p in pts]; out = [] if closed else [P[0]]; m = len(P)
        for i in range(0 if closed else 1, m if closed else m - 1):
            a, b, c = P[i - 1], P[i], P[(i + 1) % m]; u, v = unit(a - b), unit(c - b); t = min(bend, np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49); p, q = b + u * t, b + v * t; s = np.linspace(0, 1, k + 1)[:, None]; out += list((1 - s) ** 2 * p + 2 * s * (1 - s) * b + s ** 2 * q)
        if not closed: out.append(P[-1])
        return self.tube(out, r, mat, n, M=M, closed=closed, flat=flat)
    def beam(self, a, b, w, h, mat, up=(0, 0, 1), bev=0.003, M=None, round_=False, seed=None):
        """Square bar from a to b: w across, h along `up`."""
        a, b = np.asarray(a, float), np.asarray(b, float); T = frame((a + b) / 2, up, b - a); d = unit(b - a); T[:3, 0] = d; y = unit(np.cross(np.asarray(up, float), d)); T[:3, 1], T[:3, 2] = y, np.cross(d, y)
        return self.box((np.linalg.norm(b - a), w, h), (0, 0, 0), mat, bev, M=T if M is None else M @ T, round_=round_, seed=seed)
    def plank(self, a, b, w, t, mat, up=(0, 0, 1), bev=0.004, seed=0, M=None, taper=1.0):
        """Board from a to b, w wide, t thick (along up), grain along its length, end grain at the ends. taper: width at b / width at a."""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = unit(b - a); x = unit(np.cross(d, np.asarray(up, float))); T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, d, np.cross(x, d), (a + b) / 2
        q = S.Mesh(); q.box((w, L, t), (0, 0, 0), mat, bev); V, Fs, _, _, _ = q.parts[0]; o = rng("plank", seed).uniform(0, 3, 2); U = []; V = V.copy(); V[:, 0] *= 1 + (taper - 1) * (V[:, 1] / L + 0.5)
        for F in Fs:
            P = V[F]; n = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); e = n.argmax(1)[:, None]; u = np.where(e == 0, P[..., 2] + w, P[..., 0]); v = np.where(e == 1, P[..., 2] * 0.4, P[..., 1]); U.append(np.stack([u, v], 2) + o)
        return self.add(V, Fs, U, mat, M=T if M is None else M @ T, sharp=60)
    def screw(self, at, d=(0, 0, 1), r=0.0045, mat="#steel", M=None):
        return self.lathe([(r, 0), (r * 0.9, r * 0.35), (r * 0.35, r * 0.55), (0, r * 0.5)], mat, 10, M=S.S_(frame(at, d), M), sharp=50)
    def foot(self, at, r=0.017, h=0.012, mat="#black", M=None):
        """Plastic glide under a tube; at = middle on the ground."""
        return self.lathe([(0, 0), (r * 0.86, 0), (r, h * 0.25), (r, h), (0, h)], mat, 14, M=S.S_(move(at), M), sharp=50)

    # ---- sheets
    def card(self, cell, w, h, M=None, nx=1, ny=1, fn=None, back=None, uv=None):
        """Print w x h around the origin, lying in XY, face +Z, its top towards +Y. fn(X, Y) -> (x, y, z) bends it. back: cell of the reverse side."""
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing="ij"); X, Z = (u - 0.5) * w, (v - 0.5) * h; P = np.stack([X, Z, 0 * X], 2) if fn is None else np.stack(fn(X, Z), 2); return self.skin(P, cell, u, v, M, back) if uv is None else self.skin(P, cell, *uv(u, v), M, back)
    def skin(self, P, mat, u, v, M=None, back=None, gap=0.0015, sharp=80):
        """Surface P (n, m, 3), n along u, m along v, its face is u x v. back: material of the reverse side, `gap` behind it (closed cloth needs no rim at 1.5 mm)."""
        n, m = P.shape[:2]; i, j = (t.ravel() for t in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")); F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 1); V = P.reshape(-1, 3); UV = np.stack([u, v], 2).reshape(-1, 2)
        if back:
            N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))).reshape(-1, 3); e = np.concatenate([np.arange(m), np.arange(1, n) * m + m - 1, (n - 1) * m + np.arange(m - 2, -1, -1), np.arange(n - 2, 0, -1) * m]); k = len(V); q = np.roll(e, -1); self.add(np.concatenate([V, V - N * gap]), np.stack([e, q, q + k, e + k], 1), np.stack([UV[e], UV[q], UV[q], UV[e]], 1), mat, M=M, sharp=30); self.add(V - N * gap, F[:, ::-1], UV[F[:, ::-1]], back, M=M, sharp=sharp)
        return self.add(V, F, UV[F], mat, M=M, sharp=sharp)
    def pad(self, w, d, h, mat, M=None, seed=0, n=16, dent=0.25, edge=5.0, welt=None, scale=1.0, wrinkle=0.0022, bend=None, r=0.035):
        """Cushion w x d x h lying in XY around the origin, bottom at z = 0: two bulged sides with a seam at half height. dent: how far the middle is sat in (share of h). bend(P) -> P moves the finished points. welt: material of the piping."""
        g = rng("pad", seed); t = np.linspace(-1, 1, n + 1); t = np.sign(t) * (1 - (1 - np.abs(t)) ** 1.45); m = max(6, int(round(n * d / w))); s = np.linspace(-1, 1, m + 1); s = np.sign(s) * (1 - (1 - np.abs(s)) ** 1.45); U, V = np.meshgrid(t, s, indexing="ij"); c = np.minimum(1.0, 2 * r / min(w, d)); sq = lambda a, b: a * np.sqrt(np.maximum(1 - c * np.clip((np.abs(b) - (1 - c)) / c, 0, 1) ** 2, 0.02)); X, Yy = sq(U, V) * w / 2, sq(V, U) * d / 2
        f = np.clip(1 - np.abs(U) ** edge, 0, 1) ** 0.42 * np.clip(1 - np.abs(V) ** edge, 0, 1) ** 0.42; ph = g.uniform(0, 6, 6); wr = wrinkle * (np.sin(9 * U + 4 * V + ph[0]) * np.sin(5 * V + ph[1]) + 0.6 * np.sin(17 * U + ph[2]) * np.sin(13 * V + ph[3]) + 1.2 * np.exp(-((np.minimum(1 - np.abs(U), 1 - np.abs(V)) - 0.12) / 0.08) ** 2) * np.sin(26 * (U + V) + ph[4])); a, b = g.uniform(-0.12, 0.12, 2)
        top = h / 2 * f * (1 - dent * np.exp(-(((U - a) / 0.55) ** 2 + ((V - b) / 0.55) ** 2))) + wr * f; low = -h / 2 * np.clip(f * 1.25, 0, 1)
        for Z, flip in ((top, False), (low, True)):
            P = np.stack([X, Yy, Z + h / 2], 2); P = P if bend is None else bend(P); k = P if not flip else P[::-1]; uu, vv = (U + 1) * w / 2 * scale, (V + 1) * d / 2 * scale; uu, vv = (uu, vv) if not flip else (uu[::-1], vv[::-1]); self.skin(k, mat, uu + (0.31 if flip else 0), vv, M)
        if welt:
            e = [(X[i, 0], Yy[i, 0]) for i in range(n)] + [(X[-1, j], Yy[-1, j]) for j in range(m)] + [(X[i, -1], Yy[i, -1]) for i in range(n, 0, -1)] + [(X[0, j], Yy[0, j]) for j in range(m, 0, -1)]; P = np.array([[x, y, h / 2] for x, y in e]); P = P if bend is None else bend(P[None])[0]; self.tube(P, 0.0032, welt, 5, closed=True, M=M)
        return self
    def strap(self, path, w, t, mat, side=(1, 0, 0), M=None, scale=1.0):
        """Flat band along a path, w wide along `side`."""
        P = np.asarray(path, float); s = unit(np.asarray(side, float)); T = unit(np.gradient(P, axis=0)); N = unit(np.cross(T, s[None])); q = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]; return self.loft(np.stack([P + s * a + N * b for a, b in q], 1), mat, closed=True, caps=True, M=M, sharp=30)
    def chain(self, a, b, mat="site_chain", r=0.0028, pitch=0.030, n=4, every=1, M=None, seg=6):
        """Chain of welded links from a to b (straight). Every second link is turned by 90 degrees."""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); k = max(1, int(round(L / pitch))); T0 = frame(a, b - a); p = L / k; w, h = 0.0085, p / 2 + r * 0.95
        ov = np.array([(w * math.copysign(1, math.cos(t)) * abs(math.cos(t)) ** 0.9, h * math.copysign(1, math.sin(t)) * abs(math.sin(t)) ** 0.8) for t in (np.arange(seg) + 0.5) / seg * TAU])
        for i in range(0, k, every): T = T0 @ move((0, 0, (i + 0.5) * p), rz=90 * (i % 2) + 11 * math.sin(i)); self.tube(np.column_stack([ov[:, 0], 0 * ov[:, 0], ov[:, 1]]), r, mat, n, closed=True, M=T if M is None else M @ T)
        return self
    def mark(self, cell, w, h, at=(0, 0, 0), rz=0.0, lift=0.0032, zf=None, nx=1, ny=1):
        """A stain lying on the ground, zf(x, y) -> height."""
        T = move((at[0], at[1], 0), rz=rz)
        if zf is None: return self.card("%" + cell + "!", w, h, T @ move((0, 0, at[2] + lift)), nx, ny)
        u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing="ij"); P = np.stack([(u - 0.5) * w, (v - 0.5) * h, 0 * u], 2) @ T[:3, :3].T + T[:3, 3]; P[..., 2] = zf(P[..., 0], P[..., 1]) + lift; return self.skin(P, "%" + cell + "!", u, v)
    def done(self, ctx, name, parent, at=(0, 0, 0), rot=(0, 0, 0), **kw): return S.obj(ctx, self, name, parent, at=at, rot=rot, **kw)

# ------------------------------------------------------------------ cloth: a grid with a hand made shape, replaced by a simulated one when cook/lanes/C_tools/yard_sim.py has run
def cloth(name, hand):
    """hand() -> P (n, m, 3). If _data/yard_<name>.npz exists and has the same grid, its shape is used."""
    P = hand(); f = os.path.join(DATA, f"yard_{name}.npz")
    if os.path.exists(f):
        with np.load(f) as d: Q = d["P"].astype(float)
        if Q.shape == P.shape: return Q
    return P
def along(path, n):
    """n points at equal distances on a path of points, and the length of it."""
    P = np.asarray(path, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1), L[-1]
def drape(prof, w, nx, ny, seed=0, amp=0.012, waves=2.6, skew=0.0, slide=0.0, free=(True, True), narrow=0.06):
    """Cloth w wide over a rail that runs along X. prof: [(y, z), ...] of the cloth from one hem over the rail to the other. Folds grow towards free hems, one hem hangs lower (slide), the cloth lies turned (skew)."""
    g = rng("drape", seed); pr, L = along(prof, ny); top = int(np.argmax(pr[:, 1])); u = np.linspace(-0.5, 0.5, nx); k = np.arange(ny); d = np.where(k < top, (top - k) / max(top, 1), (k - top) / max(ny - 1 - top, 1)); ph = g.uniform(0, 6, 4); P = np.zeros((nx, ny, 3)); T = np.gradient(pr, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); Nn = np.stack([T[:, 1], -T[:, 0]], 1)
    for j in range(ny):
        side = 0 if j < top else 1; a = amp * d[j] ** 1.2 * (1 if free[side] else 0.25); fold = a * (np.sin(TAU * waves * u + ph[side] + 0.5 * d[j]) + 0.45 * np.sin(TAU * waves * 1.9 * u + ph[2 + side])); x = u * w * (1 - narrow * d[j]) + skew * (j / (ny - 1) - 0.5) + slide * u * 0
        P[:, j, 0] = x; P[:, j, 1] = pr[j, 0] + Nn[j, 0] * fold; P[:, j, 2] = pr[j, 1] + Nn[j, 1] * fold * 0.4 + slide * u * (1 if side else -1) * min(1, d[j] * 1.4)
    return P
def settle(P, floor=0.0): P[..., 2] = np.maximum(P[..., 2], floor); return P

# ------------------------------------------------------------------ meaning
def prop(ctx, root, name, mass, mat, com=None, collider="compound", **kw):
    d = {"prop": True, "mass": mass, "mat": mat, "collider": collider, "name": name}; d.update({"com": list(com)} if com is not None else {}); d.update(kw); ctx.hs(root, d); return root
def rail_col(ctx, parent, a, b, w, h=None, mat=None, up=(0, 0, 1)):
    """Box collider along a bar from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); y = np.cross(np.asarray(up, float), d); y = unit(y) if np.linalg.norm(y) > 1e-6 else np.array([0, 1.0, 0]); T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2] = d, y, np.cross(d, y); return S.col(ctx, parent, (float(np.linalg.norm(b - a)), w, h or w), tuple(float(v) for v in (a + b) / 2), euler(T), mat)
def assembler(kinds):
    """build(ctx, kind=..., seed=0, **params) for a module with several things."""
    def build(ctx, kind=None, seed=0, **p): return kinds[kind or next(iter(kinds))](ctx, seed=seed, **p)
    return build
