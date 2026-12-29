"""Shared parts of topic bath_fixtures: china outlines, escutcheons, stop valves and hoses, pop-up drains, vessels with colliders.
Local frame as everywhere: front faces -Y. Things on a wall: finished wall at y = 0, origin on the floor."""
import sys, math, random
import bpy, bmesh, hl
from mathutils import Vector, Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, surfaces_common as sc
RAD, PI = math.radians, math.pi
P_ = "bath_fixtures_"
skin = sc.skin

# ------------------------------------------------------------------ plan outlines, all counter-clockwise seen from above, starting at the front centre
def mirror(right):
    """Right half from the front centre to the back centre -> closed loop."""
    return right + [(-x, y) for x, y in right[-2:0:-1]]

def egg(yf, yb, yc, hw, wb, yk, r=0.03, e=2.0, nf=14, nb=7, ns=2, nr=4, nc=3):
    """Toilet bowl outline: half an ellipse in front of yc (e > 2 is fuller), then the sides run in to the narrow back wb wide that starts at yk."""
    k = 2 / e; R = [(hw * math.sin(t) ** k, yc + (yf - yc) * math.cos(t) ** k) for t in [i / nf * PI / 2 for i in range(nf)]] + [(hw, yc)]
    yk = min(yk, yb - r - 0.004); a, b, c, d = (hw, yc), (hw, yc + 0.50 * (yk - yc)), (wb, yk - 0.45 * (yk - yc)), (wb, yk)
    for i in range(1, nb + 1):
        t = i / nb; s = 1 - t; R.append(tuple(a[q] * s ** 3 + 3 * b[q] * s * s * t + 3 * c[q] * s * t * t + d[q] * t ** 3 for q in (0, 1)))
    for i in range(1, ns + 1): R.append((wb, yk + (yb - r - yk) * i / ns))
    for i in range(1, nr + 1): t = i / nr * PI / 2; R.append((wb - r + r * math.cos(t), yb - r + r * math.sin(t)))
    for i in range(1, nc + 1): R.append(((wb - r) * (1 - i / nc), yb))
    return mirror(R)

def oval(yf, yb, yc, hw, e=2.0, nf=14, nback=16, eb=None):
    """Egg shaped opening with the same number of points as egg()."""
    k, kb = 2 / e, 2 / (eb or e); R = [(hw * math.sin(t) ** k, yc + (yf - yc) * math.cos(t) ** k) for t in [i / nf * PI / 2 for i in range(nf)]] + [(hw, yc)]
    for i in range(1, nback + 1): t = i / nback * PI / 2; R.append((hw * max(0.0, math.cos(t)) ** kb, yc + (yb - yc) * math.sin(t) ** kb))
    R[-1] = (0.0, yb); return mirror(R)

def superoval(L, W, e=2.4, n=96, dx=0.0):
    """Long side along X."""
    k = 2 / e; out = []
    for i in range(n):
        a = 2 * PI * i / n; c, s = math.cos(a), math.sin(a); out.append((dx + L / 2 * abs(c) ** k * (1 if c >= 0 else -1), W / 2 * abs(s) ** k * (1 if s >= 0 else -1)))
    return out

def at(z, pts): return [(x, y, z) for x, y in pts]

def table(rows, steps=3):
    """Rows of numbers -> smooth curve through them (Catmull-Rom on every column). Used for lofts: one row per height."""
    if steps < 2: return rows
    out = []
    for i in range(len(rows) - 1):
        p0, p1, p2, p3 = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        for s in range(steps):
            t = s / steps; out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(rows[-1])]

def bowed(x0, x1, y0, y1, r, bow, seg=5, nx=12, ny=5, side=0.0):
    """Rounded rectangle whose front (y0) swells by bow towards -Y in the middle, its sides by `side`."""
    hw, hd, cx, cy = (x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2; out = []
    for x, y in sc.rrect(x0, x1, y0, y1, r, seg, nx, ny):
        u, v = (x - cx) / hw, (y - cy) / hd; out.append((x + side * u * (1 - v * v), y - bow * (1 - u * u) * max(0.0, 0.5 - v / 2)))
    return out

# ------------------------------------------------------------------ surfaces
CHROME, BRASS = P_ + "chrome", "k_brass"

def wave(amp=0.00015, L=0.105, seed=0):
    """fn for skin(): fired china and pressed acrylic are never quite flat. Moves points by amp metres in waves about L long, so a window bends a little in the reflection."""
    r = random.Random(4000 + seed); W = [[(r.uniform(0.7, 1.35) * r.choice((-1, 1)) / L * 2 * PI * 0.6, r.uniform(0, 6.28)) for _ in range(6)] for _ in range(3)]
    def fn(p):
        q = [sum(math.sin(p[i % 3] * f + p[(i + 1) % 3] * f * 0.55 + h) for i, (f, h) in enumerate(w)) / 3.0 for w in W]; return Vector((p[0] + amp * q[0], p[1] + amp * q[1], p[2] + amp * q[2]))
    return fn

def spin(o, prof, axis="z"):
    """Turned metal shows fine circles: V of a lathe object runs round the axis, U along the profile. Metres at the largest radius."""
    me = o.data; uv = me.uv_layers["UVMap"].data; R = max(p[0] for p in prof); A = [0.0]
    for p, q in zip(prof, prof[1:]): A.append(A[-1] + math.dist(p, q))
    def back(c): return (c[0], c[2], -c[1]) if axis == "y" else (-c[2], c[1], c[0]) if axis == "x" else (c[0], c[1], c[2])
    W = [l.vertex_index for l in me.loops]; P = [back(v.co) for v in me.vertices]; S = [A[min(range(len(prof)), key=lambda i: abs(prof[i][0] - math.hypot(p[0], p[1])) + abs(prof[i][1] - p[2]))] for p in P]
    for f in me.polygons:
        L = list(f.loop_indices); V = [W[i] for i in L]; mx, my = sum(P[v][0] for v in V), sum(P[v][1] for v in V); m = math.atan2(my, mx)
        for i, v in zip(L, V):
            x, y = P[v][:2]; a = m if math.hypot(x, y) < 1e-6 else m + (math.atan2(y, x) - m + PI) % (2 * PI) - PI; uv[i].uv = (S[v], a * R)
    return o

def turned(name, prof, at_=(0, 0, 0), mat=None, parent=None, n=48, rot=(0, 0, 0), axis="z"):
    return spin(hl.lathe(name, prof, at_, mat, parent, n, rot, axis), prof, axis)

def outward(P, closed=True):
    """Unit normals of a plan outline that runs counter-clockwise."""
    n = len(P); out = []
    for i in range(n):
        a, b = P[(i - 1) % n if closed else max(i - 1, 0)], P[(i + 1) % n if closed else min(i + 1, n - 1)]; x, y = b[0] - a[0], b[1] - a[1]; l = math.hypot(x, y) or 1e-9; out.append((y / l, -x / l))
    return out

def bead(name, P, z, w, h, mat, parent, closed=True, back=0.003, var=0.25, seed=1, out=1):
    """Tooled line of caulk round the foot of something: P = outline, counter-clockwise. w wide on the floor, h high on the wall of the thing, uneven by var. out = -1: on the inside of the outline."""
    N = outward(P, closed); r = random.Random(seed); ph = [r.uniform(0, 6.28) for _ in range(3)]; s = 0.0; R = []; Q = list(P) + ([P[0]] if closed else []); L = sum(math.dist(p, q) for p, q in zip(Q, Q[1:])); k = 2 * PI / L if closed else 9.0
    for i, p in enumerate(Q):
        if i: s += math.dist(p, Q[i - 1])
        nx, ny = N[i % len(P)]; e = 1 + var * (0.5 * math.sin(round(L / 0.31) * k * s + ph[0]) + 0.35 * math.sin(round(L / 0.12) * k * s + ph[1]) + 0.15 * math.sin(round(L / 0.05) * k * s + ph[2])) if closed else 1 + var * (0.5 * math.sin(s * 20 + ph[0]) + 0.35 * math.sin(s * 52 + ph[1]) + 0.15 * math.sin(s * 125 + ph[2])); a, b = w * e, h * (0.6 + 0.4 * e)
        R.append([(p[0] + out * nx * u, p[1] + out * ny * u, z + v) for u, v in ((-back, 0.0001), (a, 0.0001), (a * 0.62, b * 0.14), (a * 0.30, b * 0.42), (a * 0.06, b * 0.82), (-0.0002, b), (-back, b))])
    return skin(name, R, mat, parent, closed=False, flip=out > 0)

def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(RAD(a0 + (a1 - a0) * i / n)), cy + r * math.sin(RAD(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ------------------------------------------------------------------ small parts of plumbing
def escutcheon(name, r, t, at_, mat, parent, axis="y", bore=0.0, n=64, edge=0.0015):
    """Round cover plate: straight side, edge rounded with edge, a face that rises a hair to the middle. Turned on a lathe, so its brushing runs in circles."""
    e = min(edge, t * 0.45); return turned(name, [(r, 0), (r, t - e)] + [(r - e + e * math.cos(RAD(a)), t - e + e * math.sin(RAD(a))) for a in (30, 60, 90)] + [(r * 0.55, t * 1.03), (max(bore, 0.0), t * 1.05)], at_, mat, parent, n, axis=axis)

def dome_plate(name, r, h, at_, mat, parent, axis="y", neck=0.0095, n=56):
    """Domed cover plate of a pipe, closed up to the pipe."""
    return turned(name, [(r, 0), (r, 0.0010), (r * 0.985, 0.0018), (r * 0.90, h * 0.42), (r * 0.74, h * 0.68), (r * 0.55, h * 0.86), (neck * 1.35, h * 0.98), (neck * 1.05, h * 1.06), (neck, h * 1.25), (0, h * 1.25)], at_, mat, parent, n, axis=axis)

def set_screw(ctx, name, at_, parent, rot, r=0.0016):
    """Socket set screw flush in a hub: looks along its own +Z after rot."""
    a = hl.cyl(name, r, 0.0004, at_, ctx.mat("k_steel"), parent, 0.0001, 18, rot=rot); b = hl.cyl(name, r * 0.52, 0.00005, (0, 0, 0.0004), ctx.mat(P_ + "shadow"), a, 0, 6); return hl.join([a, b], name)

def stop_valve(ctx, x, z, to, parent, wall=0.0, name="supply", kind=CHROME, hose=P_ + "braid", bend=0.05):
    """Angle stop on the wall with a domed plate, an oval handle (32 x 18) and a braided hose in one soft curve up to the point to (x, y, z)."""
    m = ctx.mat(kind); y = wall; P = [dome_plate(name, 0.030, 0.0085, (x, y, z), m, parent, n=32), hl.cyl(name, 0.0080, 0.040, (x, y - 0.004, z), m, parent, 0, 14, axis="y")]
    P.append(hl.lathe(name, [(0, 0), (0.0110, 0), (0.0118, 0.001), (0.0118, 0.030), (0.0110, 0.031), (0.0085, 0.031), (0.0085, 0.036), (0, 0.036)], (x, y - 0.036, z), m, parent, 18, axis="y"))
    h = hl.lathe(name, [(0, 0), (0.0060, 0), (0.0075, 0.002), (0.0145, 0.0036), (0.0157, 0.0050), (0.0160, 0.0070), (0.0155, 0.0095), (0.0135, 0.0114), (0.0070, 0.0126), (0, 0.0128)], (x, y - 0.070, z), m, parent, 24, axis="y"); h.data.transform(Matrix.Diagonal((1.0, 1.0, 0.5625, 1))); P.append(h)
    P.append(hl.cyl(name, 0.0066, 0.018, (x, y - 0.051, z + 0.010), m, parent, 0, 12)); P.append(hl.cyl(name, 0.0086, 0.011, (x, y - 0.051, z + 0.026), m, parent, 0.0007, 6))
    a = Vector((x, y - 0.051, z + 0.034)); b = Vector(to); L = max(0.05, (b - a).length); sag = Vector((0, -bend * 0.45, 0))
    P.append(hl.tube(name, bezier([tuple(a), tuple(a + Vector((0, 0, L * 0.52)) + sag), tuple(b - Vector((0, 0, L * 0.58)) + sag * 0.6), tuple(b)], 16), 0.0054, mat=ctx.mat(hose), parent=parent, n=9))
    for q, d in ((a, 1), (b, -1)): P.append(hl.lathe(name, [(0.0057, 0), (0.0070, 0.0006), (0.0071, 0.0020), (0.0071, 0.0140), (0.0066, 0.0154), (0.0058, 0.0160)], (q.x, q.y, q.z + (0 if d > 0 else -0.016)), m, parent, 14))
    return hl.join(P, name)

def popup(ctx, name, at_, mat, parent, r=0.032, part=True, lift=0.011, lime=1.0):
    """Pop-up drain: polished flange and a domed plug. Returns the plug (part stopper, a slide)."""
    m = ctx.mat(mat); d = turned(name + "_drain", [(r, -0.0008), (r, 0.0006), (r * 0.97, 0.0016), (r * 0.90, 0.0019), (r * 0.76, 0.0008), (r * 0.70, -0.0020), (r * 0.68, -0.0100), (r * 0.68, -0.0460)], at_, m, parent, 44)
    hl.cyl(name + "_pit", r * 0.68, 0.001, (at_[0], at_[1], at_[2] - 0.044), ctx.mat(P_ + "shadow"), parent, 0, 24)
    if part: ctx.hs(d, {"part": "drain"})
    if lime:          # a hair of lime where the flange meets the bowl: uneven, missing in places
        n = 72; w = [max(0.0, 0.45 + 0.35 * math.sin(3 * a + at_[0] * 9 + 1) + 0.30 * math.sin(7 * a + 2) + 0.2 * math.sin(13 * a)) * 0.0011 * lime for a in [2 * PI * i / n for i in range(n)]]
        R = [[((r + k * (0.00005 + w[i])) * math.cos(2 * PI * i / n), (r + k * (0.00005 + w[i])) * math.sin(2 * PI * i / n), at_[2] + z) for i in range(n)] for k, z in ((1.0, 0.00015), (0.5, 0.00055), (-0.35, 0.00085))]
        skin(name + "_lime", R, ctx.mat(P_ + "lime"), parent, at=(at_[0], at_[1], 0))
    s = turned(name + "_plug", [(0, -0.030), (0.0040, -0.030), (0.0040, -0.0045), (r * 0.60, -0.0040), (r * 0.655, -0.0028), (r * 0.700, 0.0008), (r * 0.700, 0.0024), (r * 0.66, 0.0040), (r * 0.50, 0.0052), (r * 0.25, 0.0059), (0, 0.0061)], (at_[0], at_[1], at_[2] + 0.0002), m, parent, 40)
    if part: ctx.hs(s, {"part": "stopper", "joint": "slide", "axis": "z", "min": 0, "max": lift, "name": "drain plug", "feel": "lid"}); ctx.col(s, (r * 1.3, r * 1.3, 0.005), (0, 0, 0.002))
    return s

def nozzles(name, mat, rings, r=0.0010, h=0.0015, n=8, fine=True):
    """Soft rubber nipples, 2 mm wide and 1.5 mm high, that stand on the plane z = 0 and look along +Z: rings = [(radius, count, turn), ...]. One mesh at the origin."""
    prof = [(r * 1.40, 0.0), (r * 1.02, h * 0.35), (r * 0.86, h), (r * 0.42, h), (0, h * 0.55)] if fine else [(r * 1.35, 0.0), (r * 0.98, h * 0.4), (r * 0.80, h), (0, h * 0.9)]; P = []
    for R, k, t in rings:
        for i in range(k): a = 2 * PI * i / k + t; P.append(hl.lathe(name, prof, (R * math.cos(a), R * math.sin(a), 0), mat, None, n))
    o = hl.join(P, name); o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0); return o

def spray_face(ctx, name, R, rings, at_, rot, parent=None, fine=True):
    """Light grey face plate of a shower head with its nipples: [disc, nipples], both looking along +Z after rot."""
    d = hl.lathe(name, [(0, 0), (R * 0.96, 0), (R, -0.0006)], at_, ctx.mat(P_ + "face"), parent, 64, rot=rot); q = nozzles(name, ctx.mat(P_ + "nozzle"), rings, fine=fine); q.parent = parent; q.location = at_; q.rotation_euler = [RAD(v) for v in rot]; return [d, q]

def flat_screw(ctx, name, at_, mat, parent, rot, r=0.0046):
    """Countersunk screw flush in a plate, cross recess, thin shadow line round it. Looks along +Z after rot."""
    s = hl.lathe(name, [(r * 1.10, -0.0002), (r * 1.08, 0.00005), (r * 1.01, 0.00005)], at_, ctx.mat(P_ + "shadow"), parent, 32, rot=rot); P = [s, hl.lathe(name, [(r, 0), (r * 0.97, 0.0003), (r * 0.60, 0.0005), (0, 0.0005)], (0, 0, 0), mat, s, 32)]
    t = 0.45 + at_[0] * 9          # screws never stand alike
    for i in (0, 1): P.append(hl.box(name, (r * 1.06, r * 0.20, 0.0001), (0, 0, 0.00052), ctx.mat(P_ + "shadow"), s, 0, rot=(0, 0, math.degrees(t) + 90 * i)))
    return hl.join(P, name)

def arc_strip(name, r, a0, a1, w0, w1, mat, parent, at_=(0, 0, 0), rot=(0, 0, 0), n=48):
    """Printed or engraved line on a circle, w0 wide at a0 and w1 at a1 (degrees)."""
    P = []; z = 0.00006
    for i in range(n + 1): t = i / n; a = RAD(a0 + (a1 - a0) * t); w = (w0 + (w1 - w0) * t) / 2; P.append([((r - w) * math.cos(a), (r - w) * math.sin(a), z), ((r + w) * math.cos(a), (r + w) * math.sin(a), z)])
    return skin(name, P, mat, parent, closed=False, at=at_, rot=rot, flip=a1 < a0)

def wall_bead(ctx, r, at_, parent, w=0.0016, h=0.0014, seed=1, name="caulk", mat=P_ + "caulk"):
    """Thin uneven line of silicone round a round plate on the wall."""
    o = bead(name, [(r * math.cos(2 * PI * i / 72), r * math.sin(2 * PI * i / 72)) for i in range(72)], 0.0, w, h, ctx.mat(mat), parent, seed=seed); o.data.transform(Matrix.Rotation(PI / 2, 4, "X")); o.location = at_; return o

def cross_handle(part, m, turn=0.0, R=0.0330, arm=0.0047, z=0.0100):
    """Four-arm handle that turns about its own Z axis: hub with a cap, four plain turned arms with rounded ends, a fine line on the first arm's side of the cap. Arms are 2 x arm thick, 2 x R across."""
    h = hl.lathe(part, [(0.0100, 0.0002), (0.0122, 0.0004), (0.0127, 0.0014), (0.0127, 0.0160), (0.0123, 0.0178), (0.0112, 0.0190), (0.0098, 0.0194), (0.0095, 0.0204), (0.0088, 0.0216), (0.0060, 0.0226), (0, 0.0230)], mat=m, n=48); P = [h]
    prof = [(0.0090, arm * 1.16), (0.0128, arm * 1.08), (0.0150, arm * 0.96), (0.0190, arm * 0.90), (R - 0.0095, arm * 0.94), (R - 0.0060, arm * 1.06), (R - 0.0030, arm * 1.08), (R - 0.0012, arm * 0.90), (R - 0.0003, arm * 0.55), (R, arm * 0.20)]
    for a in range(4): u = PI / 2 * a + RAD(turn); P.append(hl.sweep(part, [(math.cos(u) * r, math.sin(u) * r, z) for r, _ in prof], hl.circle(1.0, 20), (0, 0, 0), m, h, scale=[q for _, q in prof]))
    return hl.join(P, part)

def bezier(p, n):
    return [tuple(Vector(p[0]) * (1 - t) ** 3 + Vector(p[1]) * 3 * t * (1 - t) ** 2 + Vector(p[2]) * 3 * t * t * (1 - t) + Vector(p[3]) * t ** 3) for t in [i / n for i in range(n + 1)]]

def loft_tube(name, path, radii, mat, parent=None, n=24, flat=None, caps=True):
    """Tube whose radius changes along the path. flat: height / width of the section per point (1 = round)."""
    if flat is None: return hl.sweep(name, path, hl.circle(1.0, n), (0, 0, 0), mat, parent, scale=radii, caps=caps)
    P = [Vector(p) for p in path]; rings = []
    for i, p in enumerate(P):
        t = ((P[i + 1] if i + 1 < len(P) else p) - (P[i - 1] if i else p)).normalized(); s = Vector((1, 0, 0)); u = t.cross(s).normalized()
        rings.append([tuple(p + s * (radii[i] * math.cos(a)) + u * (radii[i] * flat[i] * math.sin(a))) for a in [2 * PI * k / n for k in range(n)]])
    return skin(name, rings, mat, parent, cap0=caps, cap1=caps)

def wall_ring(ctx, parent, pts, z0, z1, t=0.012, every=1):
    """Box colliders along a closed plan outline (tub, bowl)."""
    n = len(pts); idx = list(range(0, n, every))
    for k, i in enumerate(idx):
        a, b = Vector(pts[i]), Vector(pts[idx[(k + 1) % len(idx)]]); c = (a + b) / 2; d = b - a
        ctx.col(parent, (d.length + 0.004, t, z1 - z0), (c.x, c.y, (z0 + z1) / 2), rot=(0, 0, math.degrees(math.atan2(d.y, d.x))))

# ------------------------------------------------------------------ vanities: numbers that belong together
CAB_H, TOP_T, TOP_Z, TOP_D = 0.862, 0.030, 0.892, 0.562        # top of the cabinet, stone, counter height and depth (from the finished wall)
YF, SERVICE = -0.525, 0.030                                     # front edge of the carcase, free space for pipes and baseboard behind its back panel
SINK_Y, FAUCET_Y = -0.322, -0.098                               # middle of the basin and of the spout, from the wall
BASIN = {"rect": (0.236, 0.1675, 0.062), "oval": (0.222, 0.1700, 0.0)}      # half width, half depth of the opening, corner radius

def basin_ring(kind, d, r=None, n=(6, 10, 5)):
    """Outline of the basin opening, drawn in by d."""
    a, b, c = BASIN[kind]
    if kind == "rect": return sc.rrect(-a + d, a - d, -b + d, b - d, max(0.012, (c if r is None else r) - max(d, -0.02) * 0.5), *n)
    m = 2 * (n[0] + n[1]) + 2 * (n[0] + n[2]); return superoval(2 * (a - d), 2 * (b - d), 2.15, m)

# ------------------------------------------------------------------ solid wood fronts: every board its own piece of the veneer picture
WOODS = {"walnut": {"key": "bath_fixtures_walnut", "cath": ((0.2415, 0.540), (0.8415, 0.450), (1.3000, 0.720)), "calm": (0.450, 1.050, 0.640), "v": 1.50, "end": "bath_fixtures_walnut_end"},
         "oak": {"key": "bath_fixtures_oak", "cath": ((0.1600, 1.030), (0.0320, 1.050), (0.2750, 1.010)), "calm": (0.2180, 0.1000, 0.3300), "v": 2.10, "end": "cabinetry_oak_end"}}
def wood_of(mat): return next((w for w in WOODS.values() if w["key"] == mat), None)

def lane(o, u, v):
    """Box from hl.box(seed=None): moves its texture so that the middle of the front shows the place (u, v) of the picture, in metres."""
    for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] - 0.37 + u, l.uv[1] - 0.53 + v)
    return o

def end_grain(ctx, o, w, grain="z", seed=0):
    """The sawn ends of a board show end grain, a little darker, as on real boards."""
    me = o.data; a = "xyz".index(grain); b, c = [i for i in range(3) if i != a]; k = len(me.materials); me.materials.append(ctx.mat(w["end"])); uv = me.uv_layers["UVMap"].data; r = random.Random(seed); u0, v0 = r.uniform(0, 0.4), r.uniform(0, 0.4); V = [v.co for v in me.vertices]; W = [l.vertex_index for l in me.loops]
    for f in me.polygons:
        if abs(f.normal[a]) > 0.8:
            f.material_index = k
            for i in f.loop_indices: q = V[W[i]]; uv[i].uv = (u0 + q[b], v0 + q[c])
    return o

def board(ctx, name, size, at_, mat, parent=None, grain="z", key=0, figure=False, bev=0.0012, segs=2, tone=None, ends=False):
    """One board. Boards differ by one of three tones (value 7 percent, hue 2 to 3 degrees) and by their place in the veneer: figure = a cathedral in the middle, else calm straight grain."""
    w = wood_of(mat); s = hl.stable(name, key, mod=99991)
    if not w: return hl.box(name, size, at_, ctx.mat(mat), parent, bev, segs, grain=grain, seed=s)
    r = random.Random(s); t = r.randrange(3) if tone is None else tone; o = hl.box(name, size, at_, ctx.mat(w["key"] + ("", "_b", "_c")[t]), parent, bev, segs, grain=grain)
    if ends: end_grain(ctx, o, w, grain, s)
    if figure: u, v = w["cath"][r.randrange(3) if figure is True else figure - 1]; return lane(o, u + r.uniform(-0.012, 0.012), v + r.uniform(-0.05, 0.05))
    return lane(o, w["calm"][r.randrange(3)] + r.uniform(-0.010, 0.010), r.uniform(0, w["v"]))

def wood_front(ctx, name, w, h, mat, at=(0, 0, 0), parent=None, origin="center", rail=0.0575, cups=(), key=None, t=0.020, recess=0.0075):
    """Framed door or drawer front from five boards, pivot as hl.shaker_front. Doors carry a cathedral in the panel, low drawers run their grain across."""
    dx = {"center": 0, "left": w / 2, "right": -w / 2}[origin]; b = 0.0012; r = min(rail, w * 0.3, h * 0.3); k = key if key is not None else (name, round(w * 1e4)); low = w > 1.7 * h; q = random.Random(hl.stable(k, 5, mod=99991)); P = []
    for sx in (-1, 1): P.append(board(ctx, name, (r, t, h), (dx + sx * (w - r) / 2, -t / 2, 0), mat, None, "z", (k, sx)))
    for sz in (-1, 1): P.append(board(ctx, name, (w - 2 * r + 2 * b, t, r), (dx, -t / 2, sz * (h - r) / 2), mat, None, "x", (k, sz, 1)))
    P.append(board(ctx, name, (w - 2 * r + 0.004, t - recess - 0.004, h - 2 * r + 0.004), (dx, -(t - recess - 0.004) / 2 - 0.002, 0), mat, None, "x" if low else "z", (k, 2), 1 + q.randrange(3), 0.0006))
    o = hl.join(P, name); o.data.transform(Matrix.Translation(o.location)); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at; return o

def bar_pull(ctx, name, length, at, parent, vertical=False, mat=BRASS):
    """Bar pull: 10 mm bar, 8 mm posts of the same metal on an 11 mm foot, soft joints, front of the bar 31 mm from the wood."""
    import cabinetry_common as cc
    r, so, L = 0.0050, 0.0260, length
    def make():
        m = ctx.mat(mat); P = [hl.lathe(name, [(0, 0), (r * 0.60, 0.0001), (r * 0.90, 0.0006), (r, 0.0018), (r, L / 2), (r, L - 0.0018), (r * 0.90, L - 0.0006), (r * 0.60, L - 0.0001), (0, L)], (-L / 2, -so, 0), m, None, 16, axis="x")]
        for s in (-1, 1): P.append(hl.lathe(name, [(0.0053, 0), (0.00555, 0.0003), (0.00555, 0.0010), (0.0052, 0.0015), (0.0045, 0.0019), (0.0040, 0.0030), (0.0040, so - 0.0060), (0.0042, so - 0.0050), (0.0047, so - 0.0040)], (s * (L / 2 - min(0.018, L * 0.2)), 0, 0), m, None, 14, axis="y"))
        o = hl.join(P, name); o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0)
        if vertical: o.data.transform(Matrix.Rotation(RAD(90), 4, "Y"))
        return o
    o = cc.put(cc.shared(f"bath_fixtures_pull_{L * 1e4:.0f}{'v' if vertical else 'h'}_{mat}", make), at, parent); o.name = name; return o

class style:
    """with style(pull=CHROME, wood=True): cabinet fronts of topic cabinetry with the bar pulls of this topic, and with wood in boards of solid wood."""
    def __init__(self, pull=None, wood=False): self.p, self.w = pull, wood
    def __enter__(self):
        import cabinetry_common as cc
        self.cc, self.old = cc, (cc.pull, cc.front); pm = self.p or BRASS
        cc.pull = lambda ctx, name, length, at, parent, vertical=False, mat=pm: bar_pull(ctx, name, length, (at[0], at[1] + (0.0025 if self.w and not vertical and at[1] > 0.0005 - cc.T else 0), at[2]), parent, vertical, pm)          # low drawers: the field of wood_front lies 2.5 mm deeper than that of cc.front
        if self.w: cc.front = lambda ctx, name, w, h, mat, at=(0, 0, 0), parent=None, origin="center", rail=0.0575, cups=(), key=None: wood_front(ctx, name, w, h, mat, at, parent, origin, rail, cups, key)
        return cc
    def __exit__(self, *a): self.cc.pull, self.cc.front = self.old

def hang(root, seed, tilt=0.16, gap=0.00025):
    """Doors and drawers of a used vanity: gaps 2.5 to 3.5 mm, one door hangs visibly lower than its neighbour."""
    r = random.Random(600 + seed); D = [o for o in hl.walk(root) if hl.hs_of(o).get("joint") in ("hinge", "slide") and o.type == "MESH"]; one = r.randrange(max(1, sum(1 for o in D if hl.hs_of(o)["joint"] == "hinge"))); k = 0
    for o in D:
        l = o.location; o.location = (l[0] + r.uniform(-gap, gap), l[1], l[2] + r.uniform(-gap, gap))
        if hl.hs_of(o)["joint"] == "hinge":
            if k == one: e = o.rotation_euler; o.rotation_euler = (e[0], RAD(tilt) * (1 if hl.hs_of(o).get("axis") == "-z" else -1), e[2])
            k += 1

def bay(ctx, root, x, w, z0, z1, top=False, shelves=(), name="carcase"):
    """One plywood box of a vanity, open at the top under a sink, its back panel SERVICE in front of the wall."""
    d = -YF - SERVICE; b = hl.empty("bay", (x, (YF - SERVICE) / 2, 0), root); kc.carcase(ctx, w, z1 - z0, d, z0, b, shelves=shelves, top=top, name=name); return b

STONE_AT = {"surfaces_quartz": (0.4875, 1.575), "bath_fixtures_marble_top": (0.250, 0.600)}          # which part of the slab a top is cut from: u at the wall, v at its middle

def slab_uv(o, at_, off, wall=False):
    """The picture of the stone lies on the top and folds over the edges: a vein that reaches the front runs on down the front edge, and up the backsplash."""
    me = o.data; uv = me.uv_layers["UVMap"].data; V = [v.co for v in me.vertices]; W = [l.vertex_index for l in me.loops]
    for f in me.polygons:
        n = f.normal; side = abs(n[2]) < 0.7
        for i in f.loop_indices:
            c = V[W[i]]; x, y, z = c[0] + at_[0], c[1] + at_[1], c[2] + at_[2]; d = TOP_Z - z
            if wall: uv[i].uv = (off[0] + d - (y + 0.0200 if side is False else 0.0), off[1] + x); continue
            uv[i].uv = (off[0] - y + (d if side and abs(n[1]) >= abs(n[0]) else 0.0), off[1] + x + (d if side and abs(n[0]) > abs(n[1]) else 0.0))
    return o

def counter(ctx, root, w, mat, sinks=(), kind="rect", grain="x", seed=3, splash=0.100, name="counter"):
    """Stone top with polished cut-outs (3 mm of the china stay visible), an eased front edge and a low backsplash with 2 mm silicone joints. sinks: x of the basins."""
    D = TOP_D; o = [(w / 2, 0.0), (-w / 2, 0.0), (-w / 2, -D), (w / 2, -D)]; H = [[(x + p[0], SINK_Y + p[1]) for p in basin_ring(kind, -0.0030)] for x in sinks]; off = STONE_AT.get(mat, (0.25, 0.6)); off = (off[0], off[1] + 0.02 * (seed % 5)); J = ctx.mat(P_ + "joint")
    t = slab_uv(hl.extrude(name, [(a, b - 0.001) for a, b in o[::-1]], TOP_T, (0, 0, CAB_H), ctx.mat(mat), root, 0.0025, 3, holes=H, grain=grain), (0, 0, CAB_H), off)
    if splash:
        s = (0, -0.0110, TOP_Z + splash / 2 + 0.0020); slab_uv(hl.box("splash", (w, 0.0180, splash), s, ctx.mat(mat), root, 0.0020, 3, grain=grain), s, off, True); ctx.col(root, (w, 0.019, splash), (0, -0.0105, TOP_Z + splash / 2))
        hl.box("joint", (w - 0.001, 0.0164, 0.0022), (0, -0.0110, TOP_Z + 0.0010), J, root, 0); hl.sweep("joint", [(-w / 2, -0.0200, TOP_Z), (w / 2, -0.0200, TOP_Z)], [(-0.0010, 0.0), (0.0016, 0.0), (0.0006, 0.0006), (0.0, 0.0020), (-0.0010, 0.0020)], mat=J, parent=root)
        hl.box("joint", (w - 0.004, 0.0030, 0.0020), (0, -0.0014, TOP_Z + splash + 0.0010), J, root, 0.0007)
    a, b = BASIN[kind][:2]; xs = [-w / 2]
    for x in sorted(sinks): xs += [x - a, x + a]
    xs.append(w / 2); zc = CAB_H + TOP_T / 2          # colliders around the holes
    for p, q in zip(xs[::2], xs[1::2]): ctx.col(root, (q - p, D, TOP_T), ((p + q) / 2, -D / 2, zc))
    for x in sinks: ctx.col(root, (2 * a, D + SINK_Y - b, TOP_T), (x, (-D + SINK_Y - b) / 2, zc)); ctx.col(root, (2 * a, -SINK_Y - b, TOP_T), (x, (SINK_Y + b) / 2, zc))
    return t
