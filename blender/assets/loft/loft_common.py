"""Shared helpers of the loft pack. Upholstery, wood blocks and meshes from arrays come from the living pack, panels, rods and screws from the study pack.

POOL: the numbers of the pool table, the only place where they stand. The asset pool_table writes them into its hs, app/src/behaviors/pool_physics.js has the same as defaults."""
import math, os, random, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
import hl
_here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("living", "study"):
    if os.path.join(_here, _p) not in sys.path: sys.path.append(os.path.join(_here, _p))
from living_common import block, box_cushion, creases, edge_loop, join_at, noise, np_mesh, plump, simulated, softbox, thin, turned, welt, wood_sweep  # noqa: E402,F401
from study_common import B, arc, bead, even, lettering, merged, nails, rod, rounded_run, side_panel, slotted  # noqa: E402,F401
RAD = math.radians
POOL = {"bed": 0.746, "L": 2.2352, "W": 1.1176, "R": 0.028575, "m": 0.17, "nose": 0.0363, "rail": 0.0408, "corner": 0.08535, "side": 0.0667, "cornerCut": 38, "sideCut": 76, "depth": 0.050, "cornerIn": 0.0267, "cornerR": 0.060, "sideIn": 0.0635, "sideR": 0.0585, "back": 0.004}
BALL_R = POOL["R"]

def pockets():
    """(x, y, radius, angle of the way out in degrees) of the six pockets."""
    p = POOL; a, b, s = p["L"] / 2 + p["cornerIn"], p["W"] / 2 + p["cornerIn"], p["W"] / 2 + p["sideIn"]
    return [(-a, -b, p["cornerR"], -135), (0, -s, p["sideR"], -90), (a, -b, p["cornerR"], -45), (a, b, p["cornerR"], 45), (0, s, p["sideR"], 90), (-a, b, p["cornerR"], 135)]

def strip(name, pts, nrm, w, t, mat, closed=False, uv0=0.0, uw=1.0):
    """Flat strap: pts = points of its middle line, nrm = outward normal of each point, w wide across, t thick. One mesh, rounded edges by a chamfered section."""
    P = [Vector(p) for p in pts]; n = len(P); N = [Vector(q).normalized() for q in nrm]; sec = [(-w / 2, 0.25 * t), (-w / 2 + 0.3 * t, 0), (w / 2 - 0.3 * t, 0), (w / 2, 0.25 * t), (w / 2, 0.75 * t), (w / 2 - 0.3 * t, t), (-w / 2 + 0.3 * t, t), (-w / 2, 0.75 * t)]; m = len(sec)
    V, F, U = [], [], []; L = [0.0]; per = [0.0]
    for a, b in zip(sec, sec[1:] + sec[:1]): per.append(per[-1] + math.dist(a, b))
    for i in range(1, n + (1 if closed else 0)): L.append(L[-1] + (P[i % n] - P[i - 1]).length)
    for i in range(n):
        T = (P[(i + 1) % n] - P[i - 1]) if closed or 0 < i < n - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); T = T.normalized(); q = (N[i] - T * N[i].dot(T)).normalized(); S = T.cross(q)
        V += [tuple(P[i] + S * a + q * b) for a, b in sec]
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(m): j2 = (j + 1) % m; F.append((i * m + j, k * m + j, k * m + j2, i * m + j2)); U += [(per[j] * uw + uv0, L[i]), (per[j] * uw + uv0, L[i + 1]), (per[j + 1] * uw + uv0, L[i + 1]), (per[j + 1] * uw + uv0, L[i])]
    if not closed:
        for o, s in ((0, 1), ((n - 1) * m, -1)): f = [o + j for j in range(m)][::s]; F.append(tuple(f)); U += [(sec[j][0] + uv0, sec[j][1]) for j in range(m)][::s]
    return np_mesh(name, V, F, U, mat, None, angle=50)

def ring(name, r, w, h, at, mat, a0=0.0, a1=360.0, n=32, sec=None):
    """Band on a circle round Z: w thick (outwards from r), h high, from angle a0 to a1; at = its middle. sec: other section [(out, up), ...]."""
    full = abs(a1 - a0) >= 359.9; k = n if full else n + 1; sec = sec or [(0, -h / 2), (w, -h / 2), (w, h / 2), (0, h / 2)]
    path = [(at[0] + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), at[1] + r * math.sin(RAD(a0 + (a1 - a0) * i / n)), at[2]) for i in range(k)]
    return hl.sweep(name, path, [(x, y) for x, y in sec], mat=mat, closed=full)

def cells(o, u0, v0, u1, v1):
    """Squeezes UVs that run 0..1 into a cell of an atlas."""
    d = o.data.uv_layers["UVMap"].data; u = np.empty(len(d) * 2, np.float32); d.foreach_get("uv", u); u = u.reshape(-1, 2); u[:, 0] = u0 + (u1 - u0) * u[:, 0]; u[:, 1] = v0 + (v1 - v0) * u[:, 1]; d.foreach_set("uv", u.ravel()); return o

def plate(name, pts, uvs, mat, at=(0, 0, 0), t=0.0):
    """One flat picture: corner points and their UVs, one face."""
    return np_mesh(name, pts, [tuple(range(len(pts)))], uvs, mat, None, at, angle=30)

def tilt(o, M):
    """Turns or moves the mesh itself."""
    o.data.transform(M); o.data.update(); return o

def at_rot(o, at=(0, 0, 0), rot=(0, 0, 0)):
    return tilt(o, Matrix.Translation(at) @ Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X"))

def one(parts, name, root, at=(0, 0, 0)):
    """Joins the list to one object below root, its origin at `at`."""
    return join_at(parts, name, root, at, pivot=at)

def round_poly(pts, r, n=5):
    """Closed outline with rounded corners. r = one radius or a list, 0 keeps the corner."""
    out = []; m = len(pts); R = r if isinstance(r, (list, tuple)) else [r] * m
    for i in range(m):
        p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % m]); q = R[i]
        if q <= 0: out.append(tuple(p)); continue
        u, v = (a - p).normalized(), (b - p).normalized(); half = u.angle(v) / 2; t = min(q / math.tan(half), 0.48 * (a - p).length, 0.48 * (b - p).length); q = t * math.tan(half); c = p + (u + v).normalized() * (q / math.sin(half)); s, e = p + u * t - c, p + v * t - c
        ang = s.angle(e); w = s.x * e.y - s.y * e.x; k = max(1, round(n * ang / 1.5708))
        for j in range(k + 1): f = ang * j / k * (1 if w > 0 else -1); out.append((c.x + s.x * math.cos(f) - s.y * math.sin(f), c.y + s.x * math.sin(f) + s.y * math.cos(f)))
    return out

def out_normals(pts):
    """Outward normals of a closed outline in the plane, whatever its direction."""
    P = np.asarray(pts, float); a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P; a /= np.linalg.norm(a, axis=1)[:, None] + 1e-12; b /= np.linalg.norm(b, axis=1)[:, None] + 1e-12; t = a + b; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); s = 1 if area > 0 else -1; return np.stack([t[:, 1] * s, -t[:, 0] * s], 1)

def side_faces(name, pts, x0, x1, mats, uv=None):
    """Board in the plane YZ between x0 and x1 without its edge: outline pts (y, z). uv(y, z) for the face at x1 (0-1 picture); the other face gets metres. mats = (face x0, face x1)."""
    P = list(pts); area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])); P = P if area > 0 else P[::-1]; n = len(P); out = []        # counter-clockwise seen from +X
    for x, m, s in ((x0, mats[0], -1), (x1, mats[1], 1)):
        if m is None: continue
        q = P if (s > 0) == (x1 > x0) else P[::-1]; art = uv and s > 0; out.append(np_mesh(name, [(x, a, b) for a, b in q], [tuple(range(n))], [uv(a, b) if art else (a, b) for a, b in q], m, None, angle=30))
    return out

def edge_band(name, pts, x0, x1, mat, bulge=0.0028, over=0.0):
    """Edge of such a board: plastic T-moulding with a soft crown. over = how far it sticks out."""
    P = np.asarray(pts, float); N = out_normals(P); w = x1 - x0; sec = [(0, 0), (0.10 * w, 0.62 * bulge), (0.28 * w, 0.93 * bulge), (0.5 * w, bulge), (0.72 * w, 0.93 * bulge), (0.90 * w, 0.62 * bulge), (w, 0)]; n, m = len(P), len(sec); V, F, U = [], [], []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]); area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    for p, q in zip(P, N): V += [(x0 + a, p[0] + q[0] * (b + over), p[1] + q[1] * (b + over)) for a, b in sec]
    for i in range(n):
        k = (i + 1) % n
        for j in range(m - 1):
            f = [(i * m + j, (sec[j][0], L[i])), (i * m + j + 1, (sec[j + 1][0], L[i])), (k * m + j + 1, (sec[j + 1][0], L[i + 1])), (k * m + j, (sec[j][0], L[i + 1]))]; f = f if area < 0 else f[::-1]; F.append(tuple(a for a, _ in f)); U += [b for _, b in f]
    return np_mesh(name, V, F, U, mat, None, angle=50)

def planar(o, fn):
    """UVs from the place of each corner: fn(x, y, z) -> (u, v) on arrays."""
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); ix = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", ix); c = co[ix]; u, v = fn(c[:, 0], c[:, 1], c[:, 2]); me.uv_layers["UVMap"].data.foreach_set("uv", np.stack([u, v], 1).astype(np.float32).ravel()); return o

def frame_m(at, rot):
    """Matrix of a local frame: place and Euler degrees."""
    return Matrix.Translation(at) @ Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X")

def flat(o):
    """Moves place and rotation of the object into its mesh, so that tilt() and planar() see the real points."""
    hl.update(); tilt(o, hl.world(o)); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); hl.update(); return o

def put(o, M):
    """flat() and then tilt(): the object as it stands, moved by M."""
    return tilt(flat(o), M)
