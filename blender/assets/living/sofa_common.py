"""Upholstery that is really filled: covers cut to size, sewn along their seams and blown up by a cloth simulation (cached in _data), piping as a thin strip that costs six triangles per piece.
box_inflated(): boxed cushion with piped seams (seats, backs, leather). knife_inflated(): throw pillow with one seam. cord(): piping. frame_box(): firm, padded parts of a frame."""
import bpy, math, zlib
import numpy as np
import hl
from living_common import noise, np_mesh, simulated, softbox

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ------------------------------------------------------------------ piping
def _spaced(p, tol):
    """Fewest points of a line that keep it within tol (Douglas and Peucker)."""
    keep = np.zeros(len(p), bool); keep[[0, -1]] = True; todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = p[b] - p[a]; L = np.linalg.norm(d); q = p[a + 1:b] - p[a]; far = np.linalg.norm(q - np.outer(q @ d / max(L * L, 1e-12), d), axis=1) if L > 1e-9 else np.linalg.norm(q, axis=1); i = int(far.argmax())
        if far[i] > tol: keep[a + 1 + i] = True; todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.nonzero(keep)[0]

def cord(name, pts, out, mat, r=0.0030, closed=False, piece=0.17, tol=0.0006, sit=0.35, open_angle=112):
    """Piping along pts (n,3); out (n,3) = where it looks. Only the three visible sides are built. It comes in pieces of 17 cm, each beginning half a millimetre inside the one before,
    because blender/scene/thin.py gives threads under 25 cm the light of the cloth beside them (a whole cord of 2 m got light map triangles of 0.04 texel, seen as dark dashes)."""
    p, o = np.asarray(pts, float), np.asarray(out, float)
    if closed: p, o = np.concatenate([p, p[:1]]), np.concatenate([o, o[:1]])
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); n = max(1, math.ceil(way[-1] / piece)); s = np.unique(np.concatenate([way, np.linspace(0, way[-1], n + 1)])); at = lambda A: np.stack([np.interp(s, way, A[:, k]) for k in range(3)], 1)
    p, o = at(p), at(o); cut = [int(np.argmin(np.abs(s - way[-1] * i / n))) for i in range(n + 1)]; V, F, UV, T = [], [], [], []; ang = np.radians([-open_angle, -open_angle * 0.36, open_angle * 0.36, open_angle])
    t = np.gradient(p, axis=0)
    if closed: t[0] = t[-1] = p[1] - p[-2]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); o = o - (o * t).sum(1, keepdims=True) * t; o /= np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-9); b = np.cross(t, o); mid = p + o * r * sit
    for a, e in zip(cut, cut[1:]):
        if e - a < 1: continue
        k = a + _spaced(mid[a:e + 1], tol); c = mid[k].copy(); c[0] -= t[k[0]] * 0.0005 * (a > 0 or closed); base = len(V)
        for i, j in enumerate(k):
            for n_, q in enumerate(ang): V.append(c[i] + (o[j] * math.cos(q) + b[j] * math.sin(q)) * r); T.append((s[j], n_ * r * 1.3))
        for i in range(len(k) - 1):
            for q in range(3): f = [base + i * 4 + q + 1, base + (i + 1) * 4 + q + 1, base + (i + 1) * 4 + q, base + i * 4 + q]; F.append(f); UV += [T[g] for g in f]
    ob = np_mesh(name, V, F, UV, mat, None, angle=100); me = ob.data; f0 = me.polygons[0]; m = np.array(f0.center) - mid[cut[0]]          # faces look outwards
    if np.dot(np.array(f0.normal), m) < 0: me.flip_normals(); hl.split_normals(me)
    return ob

# ------------------------------------------------------------------ cloth filled from inside
def _blow(o, pins, frames, pressure, slack, stiff, bend, mass=0.06):
    """Cloth simulation without weight: the cover is `slack` larger than its pattern and is pressed outwards until it is taut."""
    sc = bpy.context.scene; g = sc.use_gravity; sc.use_gravity = False; sc.frame_set(1); hl.update(); m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = 7; s.mass = mass; s.air_damping = 4
    s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * 0.45; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.shrink_min = -slack; s.use_pressure = True; s.uniform_pressure_force = pressure
    if pins is not None:
        vg = o.vertex_groups.new(name="pin"); vg.add([int(i) for i in np.nonzero(pins)[0]], 1.0, "REPLACE"); s.vertex_group_mass = "pin"
    m.collision_settings.use_collision = False; m.collision_settings.use_self_collision = False; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc.frame_start = 1; sc.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    hl.apply_mods(o); o.vertex_groups.clear(); sc.frame_set(1); sc.use_gravity = g; return o

def get_co(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
def set_co(o, P): o.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); o.data.update(); return o

def few(o, tris):
    """Down to about so many triangles, where the shape is flattest first; fresh soft normals."""
    now = hl.tris(o)
    if now > tris:
        m = o.modifiers.new("few", "DECIMATE"); m.ratio = tris / now
        if "keep" in o.vertex_groups: m.vertex_group = "keep"; m.invert_vertex_group = True          # a seam keeps all its points: otherwise a corner is cut off and a hole shows beside the piping
    hl.weighted(o); o.vertex_groups.clear(); return o

def _edges(o): e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); return e.reshape(-1, 2)

def _calm(P, E, free, rounds, keep):
    """Takes the small buckles out of a simulated cover: `rounds` times to the middle of the neighbours, then `keep` of what was there comes back. Only the points of `free` move."""
    Q = P.copy(); n = np.bincount(E.ravel(), minlength=len(P))[:, None]
    for _ in range(rounds):
        S = np.zeros_like(Q); np.add.at(S, E[:, 0], Q[E[:, 1]]); np.add.at(S, E[:, 1], Q[E[:, 0]]); Q[free] += 0.7 * (S / np.maximum(n, 1) - Q)[free]
    Q[free] += keep * (P - Q)[free]; return Q

def _corner(P, hw, hd, R):
    """Square plan to one with round corners: the corner zone becomes a quarter disc."""
    a = np.clip((np.abs(P[:, 0]) - (hw - R)) / R, 0, None); b = np.clip((np.abs(P[:, 1]) - (hd - R)) / R, 0, None); m = (a > 0) & (b > 0); q = P.copy(); a, b = np.minimum(a, 1), np.minimum(b, 1)
    q[m, 0] = np.sign(P[m, 0]) * (hw - R + R * a[m] * np.sqrt(1 - b[m] ** 2 / 2)); q[m, 1] = np.sign(P[m, 1]) * (hd - R + R * b[m] * np.sqrt(1 - a[m] ** 2 / 2)); return q

def box_inflated(name, size, mat, tris, top=0.045, low=0.006, band=0.010, round_=0.035, step=0.022, bow=(0, 0, 0, 0), slack=0.016, bend=0.35, seed=0, r=0.0032, cord_mat=None, after=None, version=1, finish=None, calm=(7, 0.30, 26, 0.10), fill=0.80):
    """Boxed cushion lying flat, middle at the origin. size = width, depth, height at the seams. top, low = crown of the upper and lower panel, band = how far the sides swell,
    bow = how far the seams of the sides -x, +x, -y, +y curve outwards. after(P, P0) -> P shapes the finished cover (dent of a person, flat side against a neighbour); the piping follows it.
    calm = rounds and share kept (_calm) for the panels, then for the sides. fill = how plump the upper panel is at least, right from the seam (share of the crown): no hollow and no pinch beside the piping.
    finish(P): like after, but for cover and piping (whole thing against its neighbours). Returns the joined object."""
    w, d, h = size; hw, hd, hh = w / 2, d / 2, h / 2; rs = 0.004; flat = []
    def plan(P):
        flat.append(P.copy()); q = _corner(P, hw, hd, round_); u, v = np.clip(P[:, 0] / hw, -1, 1), np.clip(P[:, 1] / hd, -1, 1)
        q[:, 0] += (np.clip(u, 0, 1) ** 6 * bow[1] - np.clip(-u, 0, 1) ** 6 * bow[0]) * (1 - v ** 2) ** 0.8; q[:, 1] += (np.clip(v, 0, 1) ** 6 * bow[3] - np.clip(-v, 0, 1) ** 6 * bow[2]) * (1 - u ** 2) ** 0.8; return q
    ring = lambda P: (np.abs(P[:, 2]) > hh - rs * 0.5) & ((np.abs(P[:, 0]) > hw - rs * 0.5) | (np.abs(P[:, 1]) > hd - rs * 0.5))
    def make():
        flat.clear(); o = softbox(name, size, rs, step, 1, plan, seed=seed); P0 = flat[0]; q = get_co(o); r3 = np.random.default_rng(seed + 5)          # a breath of unevenness, so that the folds are not mirrored
        face = ~ring(P0); q[face, 2] += np.sign(P0[face, 2]) * (0.0015 + 0.0010 * noise(P0[face] + seed * 3.1, 9, seed)); q += r3.normal(0, 0.0002, q.shape) * face[:, None]; set_co(o, q)
        return _blow(o, ring(P0), 30, 0.9, slack, 45, bend)
    key = zlib.crc32(repr((size, round_, step, bow, slack, bend, seed, version, "b2")).encode()); o = simulated(name, make, mat, version=key); flat.clear(); probe = softbox("probe", size, rs, step, 1, plan, seed=seed); hl.delete(probe); P0 = flat[0]; P = get_co(o); is_ring = ring(P0)
    up = (P0[:, 2] > hh - rs * 0.5) & ~is_ring; dn = (P0[:, 2] < -hh + rs * 0.5) & ~is_ring; side = ~is_ring & ~up & ~dn; E = _edges(o); P = _calm(P, E, side, calm[2], calm[3]); P = _calm(P, E, up | dn, calm[0], calm[1]); base = plan(P0); lie = up | dn; P[lie, :2] = base[lie, :2] + 0.2 * (P[lie, :2] - base[lie, :2]); P[side, 2] = base[side, 2] + 0.4 * (P[side, 2] - base[side, 2])          # a panel only rises: hanging over its own seam it would lie crumpled between two cushions
    P[up, 2] = hh + np.maximum(P[up, 2] - hh, -0.0005) * top / max(np.percentile(P[up, 2] - hh, 99.5), 1e-4); P[dn, 2] = -hh - np.maximum(-hh - P[dn, 2], 0) * low / max(np.percentile(-hh - P[dn, 2], 99.5), 1e-4)
    if fill:          # the simulated panel climbs slowly from the seam and has hollows there that look like damage: a full cushion is round from the piping on
        g = lambda q: 1 - (1 - np.clip(q / 0.20, 0, 1)) ** 2.4; e = g(hw - np.abs(P0[up, 0])) * g(hd - np.abs(P0[up, 1])); z = (P[up, 2] - hh) / top; f = fill * e; P[up, 2] = hh + top * (f + 0.05 * np.logaddexp(0, (z - f) / 0.05) * np.clip(e / 0.25, 0, 1))
    D = P[side, :2] - base[side, :2]; L = np.linalg.norm(D, axis=1); k = band / max(np.percentile(L, 99), 1e-4); P[side, :2] = base[side, :2] + D * k
    if after is not None: P = after(P, P0)
    # ring in order, for the piping
    parts = []; n2 = np.stack([P0[:, 0] / hw, P0[:, 1] / hd], 1)
    for s in (1, -1):
        i = np.nonzero(is_ring & (np.sign(P0[:, 2]) == s))[0]; a, b = n2[i, 0], n2[i, 1]; e = np.where(np.abs(b) >= np.abs(a), np.where(b < 0, a, 4 - a), np.where(a > 0, 2 + b, 6 - b)); i = i[np.argsort(e)]; p = P[i]; t = np.roll(p, -1, 0) - np.roll(p, 1, 0); out = np.stack([t[:, 1], -t[:, 0], np.zeros(len(t))], 1); out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
        out[:, 2] = 0.62 * s; parts.append(cord(name + "_w", p, out, cord_mat or mat, r, closed=True))
    if finish is not None:
        P = finish(P)
        for c in parts: set_co(c, finish(get_co(c))); hl.split_normals(c.data)
    set_co(o, P); few(o, tris); return hl.join([o, *parts], name)

def knife_inflated(name, w, d, loft, mat, tris, n=26, seed=0, cord_mat=None, r=0.0030, bend=0.25, top_dent=0.0, version=1, calm=(4, 0.40), pull=0.055, full=0.60):
    """Throw pillow with a down insert: two panels, one seam, blown up and then pressed to its thickness. Lies flat, y = up when it stands.
    full: 1 = the simulated cover, which climbs to the middle like a tent; smaller = rounder right from the seam, as a pillow with too large an insert is."""
    m = max(8, round(n * d / w)); u, v = np.meshgrid(np.linspace(-1, 1, n + 1), np.linspace(-1, 1, m + 1)); soft = lambda t: 0.45 * t + 0.55 * np.sin(t * math.pi / 2); x, y = soft(u) * w / 2, soft(v) * d / 2; on = np.zeros(u.shape, bool); on[0] = on[-1] = True; on[:, 0] = on[:, -1] = True
    V, F, UV, ids = [], [], [], {}; rng = np.random.default_rng(seed + 11); thick = 0.012 * np.clip((1 - u ** 2) * (1 - v ** 2), 0, 1) ** 0.5
    for s in (1, -1):
        wob = 0.004 * noise(np.stack([x.ravel(), y.ravel(), np.full(x.size, s + seed * 1.7)], 1), 9, seed).reshape(x.shape)
        for j in range(m + 1):
            for i in range(n + 1):
                key = (i, j, 0 if on[j, i] else s)
                if key not in ids: ids[key] = len(V); V.append((x[j, i], y[j, i], 0 if on[j, i] else s * (thick[j, i] + 0.002) + wob[j, i] * (not on[j, i])))
        at = lambda i, j: ids[(i, j, 0 if on[j, i] else s)]
        for j in range(m):
            for i in range(n): c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)][::s]; F.append([at(*p) for p in c]); UV += [(x[b, a] * s + (s < 0) * 0.77 + seed * 0.13, y[b, a] + seed * 0.09) for a, b in c]
    rim = [ids[(i, 0, 0)] for i in range(n)] + [ids[(n, j, 0)] for j in range(m)] + [ids[(i, m, 0)] for i in range(n, 0, -1)] + [ids[(0, j, 0)] for j in range(m, 0, -1)]
    V = np.array(V, float); V[:, 2] += rng.normal(0, 0.0003, len(V))
    make = lambda: _blow(np_mesh(name, V, F, UV), None, 34, 0.8, 0.0, 45, bend); key = zlib.crc32(repr((w, d, n, seed, bend, version, "k2")).encode()); o = simulated(f"{name}_{round(w * 100)}x{round(d * 100)}_{seed}", make, mat, version=key); o.name = name; P = _calm(get_co(o), _edges(o), np.ones(len(V), bool), *calm)
    # the seam: sides drawn in evenly, corners out; what the simulation bent or folded there goes, and the cloth beside it follows
    at0 = V[:, :2] / [w / 2, d / 2]; goal = V[rim].copy(); g = at0[rim]; goal[:, 0] *= 1 - pull * (1 - g[:, 1] ** 2) ** 1.2 * np.abs(g[:, 0]) ** 1.5; goal[:, 1] *= 1 - pull * (1 - g[:, 0] ** 2) ** 1.2 * np.abs(g[:, 1]) ** 1.5; goal[:, 2] = 0; c4 = np.array([0, n, n + m, 2 * n + m]); goal[c4] = 0.42 * goal[c4] + 0.29 * (goal[c4 - 1] + goal[(c4 + 1) % len(rim)]); P -= P[rim].mean(0); off = P[rim] - goal; off -= 0.10 * (off - np.stack([np.roll(off, k, 0) for k in range(-3, 4)]).mean(0))
    far = np.linalg.norm(V[:, None, :2] - V[rim][None, :, :2], axis=2); near = far.argmin(1); P -= off[near] * np.exp(-(far.min(1) / 0.085) ** 2)[:, None]
    P[:, 2] /= max(np.percentile(np.abs(P[:, 2]), 99.5), 1e-4); P[:, 2] = np.sign(P[:, 2]) * np.abs(P[:, 2]) ** full * loft / 2
    body = np.ones(len(P), bool); body[rim] = False; q = np.clip(P[:, :2] / [w / 2, d / 2], -1, 1); lim = np.stack([w / 2 * (1 - pull * (1 - q[:, 1] ** 2) ** 1.2), d / 2 * (1 - pull * (1 - q[:, 0] ** 2) ** 1.2)], 1) - 0.0022; P[body, :2] = np.clip(P[body, :2], -lim[body], lim[body])          # seen from the front the cover never swells over its own piping
    if top_dent: P[:, 1] -= top_dent * np.exp(-(P[:, 0] / (w * 0.20)) ** 2) * ss(0.05 * d, 0.5 * d, P[:, 1])
    set_co(o, P); p = P[rim]; t = np.roll(p, -1, 0) - np.roll(p, 1, 0); out = np.stack([t[:, 1], -t[:, 0], np.zeros(len(t))], 1); c = cord(name + "_w", p, out, cord_mat or mat, r, closed=True, sit=0.75, open_angle=140); o.vertex_groups.new(name="keep").add([int(i) for i in rim], 1.0, "REPLACE"); few(o, tris); return hl.join([o, c], name)

# ------------------------------------------------------------------ padded frame
def frame_box(name, lo, hi, mat, r=0.014, step=0.11, swell=(0.003, 0.003, 0.004), lean=None, seed=0, wave=0.0007, skip="", segs=2):
    """Firm padded box between the corners lo and hi; swell = how far the middle of every pair of sides stands out; lean(P) -> P moves the finished points (world of the asset)."""
    lo, hi = np.array(lo, float), np.array(hi, float); c, s = (lo + hi) / 2, hi - lo; h = s / 2
    def form(P):
        q = P.copy(); n = [np.clip(np.abs(P[:, k]) / h[k], 0, 1) for k in range(3)]
        for k in range(3):
            a, b = [j for j in range(3) if j != k]; q[:, k] += np.sign(P[:, k]) * n[k] ** 10 * (swell[k] * (1 - n[a] ** 3.5) * (1 - n[b] ** 3.5) + wave * noise(P + seed * 2.7, 4.5, seed + k) * (1 - n[a] ** 8) * (1 - n[b] ** 8))
        q += c; return lean(q) if lean else q
    o = softbox(name, tuple(s), r, step, segs, form, mat, None, seed=seed, skip=skip); return o
