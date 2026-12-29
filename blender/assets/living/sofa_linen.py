"""Three seat sofa in warm white linen, 2.44 x 1.05 m, seat 0.46 high: slim track arms, tight padded frame with piping, closed back, tapered walnut legs, three boxed seat cushions and
three boxed back cushions, all piped (covers blown up by a cloth simulation, sofa_common.py).
The six cushions are props (behaviour sofa_cushion: a click sits down, holding the button lifts the cushion)."""
import math
import numpy as np
import hl
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from living_common import leg, np_mesh
from sofa_common import box_inflated, cord, few, frame_box, noise, ss
META = {"id": "sofa_linen", "size": [2.44, 1.06, 0.92], "room": "f1_living"}
W, D, ARM, LOW, SEAT = 2.44, 1.00, 0.150, 0.118, 0.281          # width, depth, arm width, lower edge of the frame, top of the deck
ARM_TOP, BACK_TOP, CUSHION = 0.620, 0.770, 0.150                # heights of arm and back frame, height of the seat cushions at their seams
BACK_Y, SLOPE, LEAN = D / 2 - 0.175, 0.130, 6.5                 # front of the back frame at the deck; how it leans (y per z) and the same in degrees
FRONT = -D / 2                                                  # front of the arms
rear = lambda z: 0.450 + SLOPE * (z - LOW)                      # outside of the back and of the arms behind, one plane
front = lambda z: BACK_Y + SLOPE * (z - SEAT)                   # inside of the back frame

def _path(corners, step=0.06):
    """Points along a line with corners, dense enough to follow the padding."""
    out = [corners[0]]
    for a, b in zip(corners, corners[1:]):
        a, b = np.array(a, float), np.array(b, float); n = max(1, int(np.linalg.norm(b - a) / step)); out += [tuple(a + (b - a) * i / n) for i in range(1, n + 1)]
    return np.array(out, float)

def _on(o, pts, reach=0.03):
    """Moves points onto the surface of an object."""
    me = o.data; T = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); out = []
    for p in pts: q = T.find_nearest(Vector(p), reach)[0]; out.append(tuple(q) if q is not None else tuple(p))
    return np.array(out, float)

def _body(linen):
    P = []; ix = W / 2 - ARM; r = 0.016
    def slant(q):          # the rear end of arms and deck follows the outside of the back
        k = np.clip((q[:, 1] - 0.10) / 0.35, 0, 1); q[:, 1] += k * (rear(q[:, 2]) - 0.450); return q
    for s in (-1, 1):
        lo, hi = (ix, FRONT, LOW), (W / 2, 0.450, ARM_TOP); lo, hi = (lo, hi) if s > 0 else ((-W / 2, FRONT, LOW), (-ix, 0.450, ARM_TOP))
        arm = frame_box("arm", lo, hi, linen, 0.020, 0.105, (0.0025, 0.0035, 0.0060), slant, seed=5 + s); P.append(arm); a, b, e = s * (ix + 0.0045), s * (W / 2 - 0.0045), 0.0045
        for y, oy in ((FRONT + e, -1), (0.450 - e, 1)):          # piping round the front and round the rear end
            pts = _path([(a, y, LOW + 0.012), (a, y, ARM_TOP - e), (b, y, ARM_TOP - e), (b, y, LOW + 0.006)]); side = np.where(np.abs(pts[:, 0:1] - a) < 1e-6, -s, 0) + np.where(np.abs(pts[:, 0:1] - b) < 1e-6, s, 0)
            out = np.concatenate([side * 0.8, np.full((len(pts), 1), oy * 0.8), (pts[:, 2:] > ARM_TOP - e - 1e-6) * 0.8], 1); pts = slant(pts) if oy > 0 else pts; P.append(cord("arm_w", _on(arm, pts), out, linen))
    def lean(q): k = ss(-0.079, 0.079, q[:, 1]); z = q[:, 2]; q[:, 1] += (1 - k) * (front(z) + 0.079) + k * (rear(z) - 0.0735); return q
    back = frame_box("back", (-ix - 0.002, -0.075, LOW), (ix + 0.002, 0.075, BACK_TOP), linen, 0.022, 0.110, (0.0, 0.0040, 0.0040), lean, seed=9); P.append(back); e = 0.0050
    top = _path([(-ix + 0.004, 0.075 - e, LOW + 0.006), (-ix + 0.004, 0.075 - e, BACK_TOP - e), (ix - 0.004, 0.075 - e, BACK_TOP - e), (ix - 0.004, 0.075 - e, LOW + 0.006)]); out = np.stack([np.where(top[:, 0] < -ix + 0.0041, -0.8, 0) + np.where(top[:, 0] > ix - 0.0041, 0.8, 0), np.full(len(top), 0.9), (top[:, 2] > BACK_TOP - e - 1e-6) * 0.8], 1); P.append(cord("back_w", _on(back, lean(top)), out, linen))
    t = _path([(-ix + 0.004, -0.075 + e, BACK_TOP - e), (ix - 0.004, -0.075 + e, BACK_TOP - e)]); P.append(cord("back_f", _on(back, lean(t)), np.tile([0, -0.7, 0.7], (len(t), 1)), linen))
    for s in (-1, 1):          # linen is woven 1.4 m wide: the outside of the back is sewn from three widths, each seam pressed open and stitched down on both sides
        x = s * ix / 3; q = _path([(x, 0.075, LOW + 0.012), (x, 0.075, BACK_TOP - 0.016)]); q = _on(back, lean(q), 0.05); P.append(cord("back_seam", q, np.tile([0, 1, 0], (len(q), 1)), linen, 0.0017))
    rail = frame_box("rail", (-ix - 0.002, FRONT + 0.006, LOW), (ix + 0.002, 0.40, SEAT), linen, 0.014, 0.120, (0.0, 0.0035, 0.0), None, seed=3); P.append(rail)
    b = _path([(-ix, FRONT + 0.010, LOW + 0.004), (ix, FRONT + 0.010, LOW + 0.004)]); P.append(cord("rail_w", _on(rail, b), np.tile([0, -0.8, -0.6], (len(b), 1)), linen))
    return hl.join(P, "sofa_body")

def _zip(ctx, c, y, linen, L=0.44):
    """The zip in the rear band of a seat cushion, seen when one lifts it: two tapes of the cover, brass teeth between them, slider with its pull at the end."""
    name = c.name; line = _on(c, _path([(-L / 2, y, 0), (L / 2, y, 0)]), 0.04); V, F, UV, MI = [], [], [], []; n = len(line)
    for k, (z0, z1, off) in enumerate(((0.0030, 0.0135, 0.0008), (-0.0135, -0.0030, 0.0008), (-0.0026, 0.0026, 0.0011))):
        a, b = _on(c, line + [0, 0, z0], 0.04), _on(c, line + [0, 0, z1], 0.04); a[:, 0] = b[:, 0] = line[:, 0]; m = len(V)
        for p in (a, b): V += [(q[0], q[1] + off, q[2]) for q in p]
        for i in range(n - 1): F.append([m + i + 1, m + i, m + n + i, m + n + i + 1]); UV += [(V[j][0], V[j][2]) for j in F[-1]]; MI.append(1 if k == 2 else 0)
    brass = ctx.mat("liv_brass"); e = line[-1]; Z = [np_mesh("zip", np.array(V), F, UV, [linen, brass], mat_index=MI), hl.box("slider", (0.0100, 0.0022, 0.0080), (e[0] - 0.006, e[1] + 0.0014, e[2]), brass, None, 0), hl.box("pull", (0.0055, 0.0009, 0.0200), (e[0] - 0.006, e[1] + 0.0021, e[2] - 0.0120), brass, None, 0)]
    return hl.join([c, *Z], name)

def _surface(objs):
    """Height of the seat cushions: z(x, y) or None."""
    V, F = [], []
    for o in objs: n = len(V); M = o.matrix_basis; V += [M @ v.co for v in o.data.vertices]; F += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
    T = BVHTree.FromPolygons(V, F); return lambda x, y: (lambda h: h[0].z if h[0] is not None else None)(T.ray_cast(Vector((x, y, 0.80)), Vector((0, 0, -1)), 0.6))

def build(ctx, seed=0):
    root = ctx.root("sofa_linen"); linen = ctx.mat("liv_linen"); inner = W - 2 * ARM; w = inner / 3; hl.update(); body = _body(linen); body.parent = root
    L = [leg("leg", LOW + 0.006, (0.050, 0.050), (0.030, 0.030), ctx.mat("liv_walnut"), None, (x, y, 0), (sx * 0.012, sy * 0.012), 0.0035, seed=i) for i, (x, y, sx, sy) in enumerate(((-1.150, -0.430, -1, -1), (1.150, -0.430, 1, -1), (-1.150, 0.385, -1, 1), (1.150, 0.385, 1, 1), (0, -0.400, 0, 0), (0, 0.360, 0, 0)))]
    o = hl.join(L, "sofa_legs"); o.data.transform(hl.world(o)); o.matrix_basis.identity(); o.parent = root; hl.box("sofa_under", (W - 0.05, 0.90, 0.004), (0, -0.030, LOW + 0.0005), ctx.mat("liv_felt"), root, 0)
    y0, y1 = FRONT - 0.010, front(SEAT + 0.08) - 0.004; seats = []; half = w / 2; zc = SEAT + 0.002 + CUSHION / 2
    for k in (1, 2, 3):
        x = (k - 2) * w; dent = (0.0035, 0.0050, 0.0100)[k - 1]
        def after(P, P0, dent=dent, k=k):
            up = P0[:, 2] > 0; P[up, 2] -= dent * np.exp(-((P[up, 0] - 0.02) / 0.19) ** 2 - ((P[up, 1] + 0.02) / 0.18) ** 2); return P
        def finish(P):          # neighbours press each other flat, the deck and the back frame do the same
            lim = half - 0.0006; P[:, 0] = np.clip(P[:, 0], -lim, lim); P[:, 1] = np.minimum(P[:, 1], (y1 - y0) / 2 + 0.002); P[:, 2] = np.maximum(P[:, 2], -CUSHION / 2 - 0.0005); return P
        c = box_inflated(f"seat_cushion_{k}", (w - 0.0065, y1 - y0, CUSHION), linen, 1500, 0.031, 0.0, 0.011, 0.030, 0.023, (0, 0, 0.006, 0), 0.016, 0.35, seed=seed * 7 + k, after=after, finish=finish, calm=(7, 0.30, 60, 0.02))
        c = _zip(ctx, c, (y1 - y0) / 2, linen); c.parent = root; c.matrix_basis = Matrix.Translation((x, (y0 + y1) / 2, zc)); seats.append(c)
        ctx.hs(c, {"prop": True, "mass": 3.4, "mat": "foam", "collider": "compound", "behavior": "sofa_cushion", "role": "seat", "slot": k, "name": "seat cushion"}); ctx.col(c, (w - 0.014, y1 - y0 - 0.012, CUSHION + 0.0255), (0, 0, 0.01075))          # stands on the deck (0.281), its top at 0.4565: that is where things lie on the sofa
        ctx.fx(f"seat_{k}", {"seat": True, "eye": 0.73, "slot": k, "name": "sofa"}, (x, -0.17, SEAT + CUSHION + 0.022), root)
    seat_z = _surface(seats); H, T, tilt = 0.455, 0.150, math.radians(80.5)
    for k in (1, 2, 3):
        x = (k - 2) * w; yaw = (0.5, -0.4, -0.6)[k - 1]
        M = Matrix.Translation((x, front(SEAT + CUSHION + 0.24) - 0.004 - T / 2, SEAT + CUSHION + 0.022 + H / 2 * math.sin(tilt))) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Rotation(math.radians(yaw), 4, "Z"); A, B = np.array(M), np.array(M.inverted()); lim = half - 0.0006
        def after(P, P0, k=k):          # one hollow where somebody leans, the filling sits a little lower than the middle
            up = P0[:, 2] > 0; P[up, 2] += -(0.006, 0.004, 0.011)[k - 1] * np.exp(-((P[up, 0] + 0.02) / 0.17) ** 2 - ((P[up, 1] - 0.05) / 0.13) ** 2) + 0.007 * np.exp(-(P[up, 0] / 0.26) ** 2 - ((P[up, 1] + 0.10) / 0.09) ** 2); return P
        def finish(P, x=x, A=A, B=B, lim=lim):
            Q = P @ A[:3, :3].T + A[:3, 3]; Q[:, 0] = np.clip(Q[:, 0], x - lim, x + lim); z = Q[:, 2]; y = front(z) - 0.0012; hit = (z < BACK_TOP + 0.004) & (Q[:, 1] > y); Q[hit, 1] = y[hit]
            for i in np.nonzero(z < SEAT + CUSHION + 0.075)[0]:
                s = seat_z(min(max(Q[i, 0], x - lim + 0.004), x + lim - 0.004), min(Q[i, 1], y1 - 0.006))
                if s is not None and Q[i, 2] < s + 0.0012: Q[i, 2] = s + 0.0012 + 0.06 * max(0.0, 0.03 - (s - Q[i, 2]))
            return (Q - A[:3, 3]) @ A[:3, :3]
        b = box_inflated(f"back_cushion_{k}", (w - 0.0065, H, T), linen, 1300, 0.050, 0.014, 0.012, 0.034, 0.023, (0, 0, 0, 0.004), 0.020, 0.35, seed=seed * 7 + 20 + k, after=after, finish=finish, calm=(7, 0.30, 60, 0.02)); b.parent = root; b.matrix_basis = M
        ctx.hs(b, {"prop": True, "mass": 1.6, "mat": "fabric", "collider": "compound", "behavior": "sofa_cushion", "role": "back", "slot": k, "name": "back cushion"}); to = M.inverted()          # collider: a foot that stands flat on the seat and a head that touches the frame, so it tips neither way
        for d, h, y, z, a in ((0.205, 0.200, 0.2625, SEAT + CUSHION + 0.1257, 0), (0.190, 0.240, 0.3115, 0.765, -LEAN)): ctx.col(b, (w - 0.040, d, h), tuple(to @ Vector((x, y, z))), tuple(math.degrees(q) for q in (to @ Matrix.Rotation(math.radians(a), 4, "X")).to_euler()))
    ctx.col(root, (inner, D - 0.02, SEAT - LOW), (0, 0, (SEAT + LOW) / 2))
    for s in (-1, 1): ctx.col(root, (ARM, D, ARM_TOP - LOW), (s * (W - ARM) / 2, 0, (ARM_TOP + LOW) / 2))
    ctx.col(root, (inner, 0.160, BACK_TOP - LOW), (0, D / 2 - 0.042, (BACK_TOP + LOW) / 2), (-LEAN, 0, 0))
    for x in (-1.15, 1.15):
        for y in (-0.43, 0.385): ctx.col(root, (0.05, 0.05, LOW), (x, y, LOW / 2))
    return root
