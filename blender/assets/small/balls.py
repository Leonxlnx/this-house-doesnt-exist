"""Balls that roll and bounce with their real numbers. kind: play (rubber ball of a child, color 0..1), tennis, baseball, soccer, basketball, bouncy (color 0..3), pingpong (color 0..1), marbles (n). Scuffed, a little dirty."""
from small_home_common import *
from mathutils import Quaternion
META = {"id": "balls", "size": [0.215, 0.215, 0.215], "room": "ext_yard"}

def seam_curve(R, n=72, b=0.42):
    """The curve on a tennis ball or baseball."""
    t = np.arange(n) / n * 2 * math.pi; a = 1 - b; x = a * np.cos(t) + b * np.cos(3 * t); y = a * np.sin(t) - b * np.sin(3 * t); z = 2 * math.sqrt(a * b) * np.sin(2 * t); p = np.stack([x, y, z], 1); return p / np.linalg.norm(p, axis=1, keepdims=True) * R

def cube_sphere(name, R, n):
    o = softbox(name, (2, 2, 2), 0.02, 2 / n, 1); c = coords(o); m = np.abs(c).max(1, keepdims=True); c = np.tan(c / m * math.pi / 4); return set_coords(o, c / np.linalg.norm(c, axis=1, keepdims=True) * R)

def done(ctx, k, root, P, R, mass, mat, name, rest, **more):
    o = hl.join(P, "ball"); q = Quaternion((k.r.gauss(0, 1), k.r.gauss(0, 1), k.r.gauss(0, 1), k.r.gauss(0, 1))).normalized(); o.data.transform(Matrix.Translation((0, 0, R + GAP)) @ q.to_matrix().to_4x4()); o.data.update(); join_at([o], name.replace(" ", "_"), root)
    e = R + GAP; ctx.hs(root, {}); return k.prop(root, mass, mat, name, "sphere", restitution=rest, rolls=True, com=[0, 0, e], **more)

def tennis(ctx, k, root, **_):
    R = 0.0333; o = k.scrap(cube_sphere("felt", R, 7), "tennis", 0.0335); s = k.c(hl.sweep("seam", [tuple(p) for p in seam_curve(R - 0.00015)], hl.rounded_rect(0.0026, 0.0010, 0.0003, 1), closed=True, up=(0, 0, 1)), "white"); return done(ctx, k, root, [o, _flat_seam(s, R)], R, 0.058, "rubber", "tennis ball", 0.72, friction=0.6)

def _flat_seam(o, R, lift=0.0002):
    """Presses a band onto the sphere: every point goes to a radius, the profile stays only as a small relief."""
    c = coords(o); r = np.linalg.norm(c, axis=1, keepdims=True); return set_coords(o, c / r * np.clip(r, R - 0.0006, R + lift))

def baseball(ctx, k, root, **_):
    R = 0.0368; o = k.scrap(cube_sphere("skin", R, 8), "ballskin", 0.074); cv = seam_curve(R, 216, 0.40); P = [o]; T = np.roll(cv, -1, 0) - np.roll(cv, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = cv / R; B = np.cross(N, T); st = []
    for i in range(0, 216, 2):
        for a in (1, -1): p, q = cv[i] + B[i] * a * 0.0002, cv[i] + B[i] * a * 0.0042 + T[i] * 0.0021; m = (p + q) / 2; pts = [v / np.linalg.norm(v) * (R + h) for v, h in ((p, 0.0000), (m, 0.0007), (q, -0.0002))]; st.append(hl.sweep("s", pts, [(0.00055, 0), (0, 0.0005), (-0.00055, 0)], up=tuple(N[i]), caps=False))
    P.append(k.c(hl.join(st, "stitches"), "red")); g = hl.sweep("gap", [tuple(p * 1.0004) for p in cv[::3]], hl.circle(0.00035, 4), closed=True); P.append(k.c(g, "brown")); return done(ctx, k, root, P, R, 0.145, "leather", "baseball", 0.40, friction=0.5)

def soccer(ctx, k, root, **_):
    R = 0.1075; ph = (1 + 5 ** 0.5) / 2; V = []
    for a, b, c in ((0, 1, 3 * ph), (1, 2 + ph, 2 * ph), (ph, 2, 2 * ph + 1)):
        for s in range(8): p = (a * (1 if s & 1 else -1), b * (1 if s & 2 else -1), c * (1 if s & 4 else -1)); V += [p, (p[1], p[2], p[0]), (p[2], p[0], p[1])]
    V = np.array(sorted({tuple(round(x, 6) for x in v) for v in V})); D = np.linalg.norm(V[:, None] - V[None], axis=2); nb = [np.nonzero((d > 0.1) & (d < 2.01))[0] for d in D]; faces = set()
    for i in range(len(V)):                       # walk around every face, always turning the same way
        for j in nb[i]:
            f = [i, j]
            while True:
                a, b = f[-2], f[-1]; n = V[b]; o = [c for c in nb[b] if c != a]; ang = [math.atan2(np.dot(np.cross(V[a] - V[b], V[c] - V[b]), n / np.linalg.norm(n)), np.dot(V[a] - V[b], V[c] - V[b])) % 6.2832 for c in o]; c = o[int(np.argmin(ang))]
                if c == i or len(f) > 7: break
                f.append(c)
            m = f.index(min(f)); faces.add(tuple(f[m:] + f[:m]))
    W, B = [], []
    for f in faces:
        n = len(f)
        if n not in (5, 6): continue
        P = V[list(f)]; c = P.mean(0); edge = np.concatenate([[P[i] + (P[(i + 1) % n] - P[i]) * q / 3 for q in range(3)] for i in range(n)]); on = lambda p, r: p / np.linalg.norm(p, axis=-1, keepdims=True) * r; M = len(edge); vs = np.concatenate([on(edge, R - 0.0016), on(c + (edge - c) * 0.955, R), on(c + (edge - c) * 0.55, R + 0.0002), on(c[None], R + 0.0003)]); F = []
        for q in range(2): F += [[q * M + i, q * M + (i + 1) % M, (q + 1) * M + (i + 1) % M, (q + 1) * M + i] for i in range(M)]
        F += [[2 * M + i, 2 * M + (i + 1) % M, 3 * M] for i in range(M)]
        if np.dot(np.cross(vs[1] - vs[0], c), c - vs[0]) * 0 + np.dot(np.cross(P[1] - P[0], P[2] - P[1]), c) < 0: F = [q[::-1] for q in F]
        (B if n == 5 else W).append(np_mesh("panel", vs, F, None, None, angle=70))
    w, b = hl.join(W, "white"), hl.join(B, "dark"); k.scrap(w, "leather", 0.12); k.c(b, "navy"); return done(ctx, k, root, [w, b], R, 0.42, "rubber", "soccer ball", 0.62, friction=0.55)

def basketball(ctx, k, root, **_):
    R = 0.1195; o = k.scrap(cube_sphere("skin", R, 9), "basket", 0.058); L = []; n = 56; t = np.arange(n) / n * 2 * math.pi
    for c in (np.stack([np.cos(t), np.sin(t), 0 * t], 1), np.stack([np.cos(t), 0 * t, np.sin(t)], 1), seam_curve(1.0, 72, 0.24)): q = c / np.linalg.norm(c, axis=1, keepdims=True); s = hl.sweep("line", [tuple(p * (R - 0.0002)) for p in q], hl.rounded_rect(0.0068, 0.0016, 0.0004, 1), closed=True, up=(0, 0, 1) if abs(q[:, 2]).max() < 0.1 else (0, 1, 0)); L.append(_flat_seam(s, R, 0.00035))
    v = hl.cyl("valve", 0.0030, 0.0006, (0, 0, R - 0.0002), None, None, 0.0002, 12); return done(ctx, k, root, [o, k.c(hl.join(L, "lines"), "blackmatte"), k.c(v, "black")], R, 0.60, "rubber", "basketball", 0.76, friction=0.7)

def play(ctx, k, root, color=None, **_):
    R = 0.105; c = (k.seed if color is None else color) % 2; o = hl.sphere("ball", R, n=40); names = [("red", "white", "blue", "yellow"), ("teal", "cream", "pink", "cream")][c]; g = lambda n, q: (np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 // 45).astype(int) % 4
    for i, nm in enumerate(names): k.c(o, nm, faces=lambda n, q, i=i: g(n, q) == i)
    k.c(o, names[0], faces=lambda n, q: np.abs(q[:, 2]) > R * 0.955); v = hl.cyl("valve", 0.0045, 0.0008, (0, 0, R - 0.0004), None, None, 0.0003, 12); P = [o, k.c(v, "white")]; bend(o, lambda q: q * (1 + 0.004 * noise(q, 14, k.seed))[:, None]); return done(ctx, k, root, P, R, 0.12, "rubber", "ball", 0.70, friction=0.6)

def _twist(o, R, turn):
    """The colour borders follow the meridians, then the ball is wrung: clean swirls without extra triangles."""
    def f(q): a = q[:, 2] / R * turn + 0.25 * np.sin(q[:, 2] / R * 4); c, s = np.cos(a), np.sin(a); return np.column_stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c, q[:, 2]])
    return bend(o, f)

def bouncy(ctx, k, root, color=None, **_):
    """The little rubber ball from the machine, two colours in a swirl, scuffed."""
    R = 0.0136; c = (k.seed if color is None else color) % 4; a, b = [("purple", "lime"), ("orange", "sky"), ("pink", "yellow"), ("teal", "white")][c]; o = hl.sphere("ball", R, n=26); k.c(o, a); k.c(o, b, faces=lambda n, q: np.isin(np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 // (360 / 26), [0, 1, 2, 3, 4, 9, 10, 15, 16, 17, 18, 19, 20])); _twist(o, R, 1.7); return done(ctx, k, root, [o], R, 0.0115, "rubber", "bouncy ball", 0.86, friction=0.75)

def pingpong(ctx, k, root, color=None, **_):
    R = 0.0200; o = hl.sphere("ball", R, n=30); k.c(o, ["white", "orange"][(k.seed if color is None else color) % 2]); return done(ctx, k, root, [o], R, 0.0027, "plastic", "ping pong ball", 0.84, friction=0.3)

def marbles(ctx, k, root, n=5, **_):
    """Opaque glass marbles, one of them a big one. Each is a prop of its own."""
    r = k.r; spots = []
    for i in range(n):
        R = 0.0125 if i == 0 and n > 2 else 0.0079; a, b = r.choice([("teal", "white"), ("crimson", "white"), ("navy", "sky"), ("forest", "yellow"), ("white", "orange"), ("blackgloss", "cream")]); o = hl.sphere("marble", R, n=22); k.c(o, a); k.c(o, b, faces=lambda n_, q: np.isin(np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 // (360 / 22), [0, 1, 7, 11, 12, 13, 18])); _twist(o, R, r.uniform(1.2, 2.4)); pose(o, (r.uniform(0, 360), r.uniform(0, 360), 0))
        for _ in range(60):
            d = 0.10 * math.sqrt(r.random()); t = r.uniform(0, 6.28); p = (d * math.cos(t), d * math.sin(t))
            if all(math.dist(p, s[:2]) > R + s[2] + 0.001 for s in spots): break
        spots.append((*p, R)); k.child(root, center(o), f"marble_{i}", 0.0205 if R > 0.01 else 0.0052, "glass", (*p, 0), (0, 0, 0), "marble", "sphere", restitution=0.6, friction=0.25, rolls=True)
    return root

KINDS = {f.__name__: f for f in (play, tennis, baseball, soccer, basketball, bouncy, pingpong, marbles)}
def build(ctx, seed=0, kind="play", **p): return KINDS[kind](ctx, Kit(ctx, seed), ctx.root("ball_" + kind), **p)
