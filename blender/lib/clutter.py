"""Natural placement: puts small things on surfaces the way people do. Pure Python (no bpy, no numpy), the same seed always gives the same result.

  import clutter as cl
  top = cl.table(1.02, 0.32, z=0.78, gap=0.019, on="console_foyer")               1. a surface in the frame of an instance (on=) or in the world (at=, rot=). +Y = back / wall, -Y = the side people stand on
  cl.dress(ctx, "entry_console", top, seed=3, prefix="foyer")                     2. a recipe on it: places everything with ctx.place, ids "foyer_<thing>", returns the arrangement
  cl.dress(..., taken=[cl.disc(-.35, .01, .11, name="lamp")], skip=("umbrella",)) 3. things that stand there already (the followers find "lamp" by name); things you do not want
  cl.dress(..., flip=True, density=0.6, add=[cl.I("keys", "near", of="lamp")])    4. mirrored left / right, sparser or fuller, more things of your own, put after the recipe
  cl.thing("moon_vase", "living/vessel", (0.24, 0.24), 1.2, kind="moon")           5. your own thing: (diameter, height) or (w, d, h) as it lies, kg, its parameters. Then use its name in I(...)
  a = cl.arrange([cl.I("book", "back", x=-.5), cl.I("glasses", "on", of="book")], top, seed=1); cl.put(ctx, a, "x")      6. your own list instead of a recipe
  HOW: back front at hand near on in fan stack pile scatter fill line row lean corner hook edge cable one (see the verbs _v_* of class Arr)      7. x, y in I(...) = -1..1 of the surface (left..right, front..back)
  Surfaces: table disc_table shelf shelves drawer floor corner rail steps         8. keep=[cl.rect(...)]: where hands work, stays free. users=[(x, y)]: where people sit (things aim at them)
  cl.check(a) -> list of problems (empty = fine); a.left = what found no room     9. a["book"] = the placement of that name (at, rot, solids) in the frame of the surface
  Test: python cook/lanes/D/clutter_test.py [recipe] [seeds]                      10. Recipes: 40, see RECIPES at the end (desk, kid_desk, nora_desk, dining_table, counter_end, coffee_table, nightstand, entry_console, sill, mantel, dryer_top, drawer_junk, stairs, ...). Lamps are never placed here (they belong to light groups): give them as taken=.
A second dress() on the same surface object knows what the first one put there: nothing cuts it, near / on / lean may follow it by name, looks that are used stay used.
The papers and toys with a story (fam_tax, order_book, money_jar, trophy ...) are in KINDS but in no recipe: each exists once in the house (cook/FAMILY.md), put it down with add=[cl.I("fam_tax", "on", of="letter")] where it belongs.

How it works: a thing is a few boxes and upright cylinders (KINDS), 0.5 mm of air below it like everywhere in the house. Box, height, centre of mass, lowest point and the curled corners of paper come from clutter_sizes.py, measured on the real
geometry code per look and seed; when an asset changed its size: python cook/lanes/D/clutter_measure.py write <asset>. A look without an entry falls back to the size in KINDS. Flat things that land on others get their
true resting plane (the lowest plane that touches nothing from below: _rest), so a letter that slid half off a magazine leans on its edge and on the table. Standing things need a flat
support below their centre of mass. Leaning things are pushed until they touch, at an angle at which they stay. Nothing cuts anything, and what looks arranged (equal
angles, equal gaps) is thrown again."""
import copy, json, math, os, random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
try: from clutter_sizes import SIZES          # what the assets really measure: made by  python cook/lanes/D/clutter_measure.py write
except Exception: SIZES = {}
AIR = 0.0005          # below every thing (spec/CONTRACT.md: at rest with 0.5 mm clearance)
TOUCH = 0.0004        # between things that lean on or lie against each other
APART = 0.0018        # between things that just stand beside each other
INF = float("inf")
rad, deg = math.radians, math.degrees

# Who put it there (cook/FAMILY.md). hand: +1 right, -1 left (Nora is left-handed: decided here). neat 0..1: how straight things lie.
WHO = {"mark": (1, 0.45), "jess": (1, 0.70), "nora": (-1, 0.40), "theo": (1, 0.05), "": (1, 0.55)}

# ------------------------------------------------------------------ plan geometry (convex polygons, counter-clockwise)
def _hull(pts):
    P = sorted(pts); out = []
    if len(P) < 3: return P
    for seq in (P, P[::-1]):
        h = []
        for p in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 1e-13: h.pop()
            h.append(p)
        out += h[:-1]
    return out

def _clip(P, Q):
    """The part of P inside Q."""
    out = P
    for i in range(len(Q)):
        ax, ay = Q[i - 1]; bx, by = Q[i]; ex, ey = bx - ax, by - ay; src = out; out = []
        if not src: return []
        px, py = src[-1]; sp = ex * (py - ay) - ey * (px - ax)
        for qx, qy in src:
            sq = ex * (qy - ay) - ey * (qx - ax)
            if (sp < 0) != (sq < 0): t = sp / (sp - sq); out.append((px + (qx - px) * t, py + (qy - py) * t))
            if sq >= 0: out.append((qx, qy))
            px, py, sp = qx, qy, sq
    return out

def _area(P): return 0.5 * sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) if len(P) > 2 else 0.0

def _depth(P, x, y):
    """How far (x, y) lies inside P, negative = outside."""
    d = INF
    for i in range(len(P)):
        ax, ay = P[i - 1]; bx, by = P[i]; ex, ey = bx - ax, by - ay; L = math.hypot(ex, ey)
        if L > 1e-9: d = min(d, (ex * (y - ay) - ey * (x - ax)) / L)
    return d if d < INF else -INF

def _centre(P): n = len(P); return sum(p[0] for p in P) / n, sum(p[1] for p in P) / n

def _hit(px, py, dx, dy, poly):
    b = INF
    for i in range(len(poly)):
        ax, ay = poly[i - 1]; bx, by = poly[i]; ex, ey = bx - ax, by - ay; det = dx * ey - dy * ex
        if abs(det) < 1e-12: continue
        wx, wy = ax - px, ay - py; t = (wx * ey - wy * ex) / det
        if -1e-7 < t < b and -1e-9 <= (wx * dy - wy * dx) / det <= 1 + 1e-9: b = t
    return b

def _slide(P, Q, ux, uy):
    """How far P can move along the unit vector (ux, uy) until it touches Q."""
    return min(min(_hit(x, y, ux, uy, Q) for x, y in P), min(_hit(x, y, -ux, -uy, P) for x, y in Q))

def _ring(r, n=14, cx=0.0, cy=0.0): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def _rect(w, d, cx=0.0, cy=0.0, yaw=0.0):
    c, s = math.cos(rad(yaw)), math.sin(rad(yaw)); return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]

# ------------------------------------------------------------------ the resting plane
def _bary(a, b, c, x, y):
    d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(d) < 1e-12: return None
    u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d; return 1 - u - v, u, v

def _rest(pts, x, y):
    """A flat thing with its centre of mass over (x, y) sinks until it lies on three of the points (x, y, z) around it: the lowest plane above all of them (dual simplex).
    -> (c, p, q, contacts) with z = c + p x + q y, or None when the centre has no support around it."""
    H = _hull(pts); T = None
    for i in range(1, len(H) - 1):
        l = _bary(H[0], H[i], H[i + 1], x, y)
        if l and min(l) >= -1e-9: T = [H[0], H[i], H[i + 1]]; break
    if not T: return None
    for _ in range(40):
        a, b, c = T; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-12: return None
        p = ((c[1] - a[1]) * (b[2] - a[2]) - (b[1] - a[1]) * (c[2] - a[2])) / d; q = ((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / d; k = a[2] - p * a[0] - q * a[1]
        e, m = None, 1e-7
        for t in pts:
            v = t[2] - (k + p * t[0] + q * t[1])
            if v > m: e, m = t, v
        if e is None: return k, p, q, [t for t in pts if k + p * t[0] + q * t[1] - t[2] < 2e-5]
        l, u = _bary(a, b, c, x, y), _bary(a, b, c, e[0], e[1]); j, r = -1, INF
        for i in range(3):
            if u[i] > 1e-9 and l[i] / u[i] < r: j, r = i, l[i] / u[i]
        if j < 0: return None
        T[j] = e
    return None

# ------------------------------------------------------------------ solids
def _axes(rx, ry, rz):
    """Columns of Rz Ry Rx, the order of ctx.place(rot=(x, y, z))."""
    a, b, c = rad(rx), rad(ry), rad(rz); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return (cb * cc, cb * sc, -sb), (sa * sb * cc - ca * sc, sa * sb * sc + ca * cc, sa * cb), (ca * sb * cc + sa * sc, ca * sb * sc - sa * cc, ca * cb)

def _tilt(p, q, cs, sn):
    """The two tilt angles (rot x, rot y) of a thing with yaw (cs, sn) lying on the plane z = p x + q y."""
    L = math.sqrt(1 + p * p + q * q); u, v = (-p * cs - q * sn) / L, (p * sn - q * cs) / L; return deg(math.asin(-v)), deg(math.atan2(u, 1 / L))

def _blocked(near, low, x, y, c, s, z):
    """Would the lower parts of a thing at (x, y) on height z cut what is there? Flat boxes and cylinders in plan only, before anything is built."""
    for r, px, py, hx, hy, h in low:
        mx, my = x + px * c - py * s, y + px * s + py * c; R0 = r or math.hypot(hx, hy)
        for q in near:
            for t in q.solids:
                if t.z0 >= z + h or t.z1 <= z + 0.0007 or not t.flat: continue
                dx, dy = t.c[0] - mx, t.c[1] - my
                if dx * dx + dy * dy >= (R0 + t.rad) ** 2: continue
                u, v = abs(dx * c + dy * s), abs(dy * c - dx * s)
                if t.r:
                    if r: return True
                    u, v = max(u - hx, 0.0), max(v - hy, 0.0)
                    if u * u + v * v < t.r * t.r: return True
                    continue
                a = t.ax[0]; k = abs(a[0] * c + a[1] * s); w = abs(a[1] * c - a[0] * s); e, f = t.h[0], t.h[1]; g, i = abs(dx * a[0] + dy * a[1]), abs(dy * a[0] - dx * a[1])
                if r:
                    g, i = max(g - e, 0.0), max(i - f, 0.0)
                    if g * g + i * i < r * r: return True
                elif u < hx + e * k + f * w and v < hy + e * w + f * k and g < e + hx * k + hy * w and i < f + hx * w + hy * k: return True
    return False

class Solid:
    """Box, or cylinder around its own z axis (r > 0)."""
    __slots__ = ("c", "ax", "h", "r", "flat", "rad", "z0", "z1")
    def __init__(s, c, ax, h, r=0.0):
        s.c, s.ax, s.h, s.r = c, ax, h, r; s.flat = ax[2][2] > 0.9999999; e = h[2] if s.flat else s.reach(0, 0, 1) - c[2]; s.z0, s.z1 = c[2] - e, c[2] + e
        if s.flat: s.rad = r or math.hypot(h[0], h[1])
        else: s.rad = math.hypot(sum(h[i] * abs(ax[i][0]) for i in (0, 1, 2)), sum(h[i] * abs(ax[i][1]) for i in (0, 1, 2)))
    def reach(s, nx, ny, nz=0.0):
        """Largest coordinate along the unit vector n."""
        c, ax, h = s.c, s.ax, s.h; w = ax[2][0] * nx + ax[2][1] * ny + ax[2][2] * nz; v = c[0] * nx + c[1] * ny + c[2] * nz + h[2] * abs(w)
        if s.r: return v + s.r * math.sqrt(max(0.0, 1 - w * w))
        return v + h[0] * abs(ax[0][0] * nx + ax[0][1] * ny + ax[0][2] * nz) + h[1] * abs(ax[1][0] * nx + ax[1][1] * ny + ax[1][2] * nz)
    def far(s, nx, ny, nz=0.0):
        """The points of the surface that lie farthest along n (corners of a box, one point of a cylinder)."""
        if s.r:
            a = s.ax[2]; w = a[0] * nx + a[1] * ny + a[2] * nz; q = (nx - w * a[0], ny - w * a[1], nz - w * a[2]); L = math.sqrt(sum(v * v for v in q)); k = (s.r / L) if L > 1e-9 else 0.0; e = math.copysign(s.h[2], w) if abs(w) > 1e-9 else 0.0
            return [tuple(s.c[i] + e * a[i] + k * q[i] for i in range(3))]
        m = s.reach(nx, ny, nz); return [p for p in s.corners() if p[0] * nx + p[1] * ny + p[2] * nz > m - 1e-5]
    def corners(s):
        (X, Y, Z), (e, f, g), (x, y, z), out = s.ax, s.h, s.c, []
        for a in (-e, e):
            for b in (-f, f):
                u, v, w = x + a * X[0] + b * Y[0], y + a * X[1] + b * Y[1], z + a * X[2] + b * Y[2]; out += [(u - g * Z[0], v - g * Z[1], w - g * Z[2]), (u + g * Z[0], v + g * Z[1], w + g * Z[2])]
        return out
    def plan(s): return _hull([(p[0], p[1]) for p in s.corners()]) if not (s.r and s.flat) else _ring(s.r * 1.013, 14, s.c[0], s.c[1])

def _obb(a, b, gap):
    d = (b.c[0] - a.c[0], b.c[1] - a.c[1], b.c[2] - a.c[2]); A, B = a.ax, b.ax
    if a.r and a.flat: L = math.hypot(d[0], d[1]) or 1.0; x = (d[0] / L, d[1] / L, 0.0); A = (x, (-x[1], x[0], 0.0), (0.0, 0.0, 1.0))        # a round thing shows a flat side to the other one
    if b.r and b.flat: L = math.hypot(d[0], d[1]) or 1.0; x = (d[0] / L, d[1] / L, 0.0); B = (x, (-x[1], x[0], 0.0), (0.0, 0.0, 1.0))
    ha, hb = a.h, b.h
    N = list(A) + list(B)
    for u in A:
        for v in B:
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); L = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
            if L > 1e-6: N.append((n[0] / L, n[1] / L, n[2] / L))
    for n in N:
        r = abs(d[0] * n[0] + d[1] * n[1] + d[2] * n[2])
        for h, X, k in ((ha, A, a.r), (hb, B, b.r)):
            w = X[2][0] * n[0] + X[2][1] * n[1] + X[2][2] * n[2]; r -= h[2] * abs(w) + (k * math.sqrt(max(0.0, 1 - w * w)) if k else h[0] * abs(X[0][0] * n[0] + X[0][1] * n[1] + X[0][2] * n[2]) + h[1] * abs(X[1][0] * n[0] + X[1][1] * n[1] + X[1][2] * n[2]))
        if r >= gap: return False
    return True

def hits(a, b, gap=0.0):
    """Do two solids cut each other (or come closer than gap beside each other)?"""
    if a.z1 <= b.z0 + 1e-4 or b.z1 <= a.z0 + 1e-4: return False
    dx, dy = b.c[0] - a.c[0], b.c[1] - a.c[1]; R = a.rad + b.rad + gap
    if dx * dx + dy * dy >= R * R: return False
    if not (a.flat and b.flat): return _obb(a, b, min(gap, 0.0006) - 1e-4)
    if a.r and b.r: return True
    if a.r: a, b, dx, dy = b, a, -dx, -dy
    X, Y = a.ax[0], a.ax[1]
    if b.r: u, v = max(abs(dx * X[0] + dy * X[1]) - a.h[0], 0.0), max(abs(dx * Y[0] + dy * Y[1]) - a.h[1], 0.0); return u * u + v * v < (b.r + gap) ** 2
    for p, q in ((a, b), (b, a)):
        for i in (0, 1):
            nx, ny = p.ax[i][0], p.ax[i][1]
            if abs(dx * nx + dy * ny) >= p.h[i] + q.h[0] * abs(q.ax[0][0] * nx + q.ax[0][1] * ny) + q.h[1] * abs(q.ax[1][0] * nx + q.ax[1][1] * ny) + gap: return False
    return True

# ------------------------------------------------------------------ what there is: kinds of things
def B(w, d, z0, z1, cx=0.0, cy=0.0, yaw=0.0): return ("b", cx, cy, w, d, z0, z1, yaw)
def C(r, z0, z1, cx=0.0, cy=0.0): return ("c", cx, cy, r, z0, z1)

# modules of small_desk rest at z = 0 and want 0.5 mm of air from the layout; those of small_home, small_tools and the kitchenware bring it along (only used for things that are not in clutter_sizes.py)
_DESK = set("battery calculator card charger clips coins earbuds gamepad glasses headphones key key_ring laptop magazine mail newspaper note notebook pen pen_cup phone power_strip receipt router scissors sheet speaker stapler stationery tablet tape usb_stick wall_calendar wallet watch".split())
KINDS = {}

class Kind:
    """One kind of thing. size (diameter, h) or (w, d, h) as it lies, front -Y: the numbers of a thing that clutter_sizes.py does not know; what is measured there (box, where it sits round the origin,
    turn, weight) wins, except over solids given with parts=. foot: what it stands on, in the middle of that box. var: [(more params, size or None, parts if they differ), ...] = the looks to choose from, each only once per arrangement (many=True: things that are the same in real life, coins and clips)."""
    def __init__(k, name, asset, size, kg, p=None, var=None, seeds=3, parts=None, foot=None, at=(0.0, 0.0), com=0.5, bears=False, tilt=0.1, over=None, aim="user", spread=9.0, lean=None, up=False, inner=None, hang=False, port=None, open=None, scale=None, lift=None, many=False):
        k.name, k.asset, k.size, k.kg, k.p, k.var, k.seeds, k.parts, k.foot, k.at, k.com, k.bears, k.tilt = name, asset, size, kg, p or {}, var or [({}, None)], seeds, parts, foot, at, com, bears, tilt
        k.over = over if over is not None else (0.030 if tilt > 4 else -0.008); k.aim, k.spread, k.lean, k.up, k.inner, k.hang, k.port, k.open, k.scale, k.many = aim, spread, lean, up, inner, hang, port, open, scale, many; k.shapes = {}; k.sizes = {}; k.fix = lift is not None; m = k.real(0, 0)
        k.lift = lift if lift is not None else (0.0 if m[10] > 2 else AIR) if m and not hang else (0.0 if asset.startswith(("small/", "kitchenware/")) and asset[6:] not in _DESK else AIR)
    def real(k, i, seed):
        """The measured numbers of a look (clutter_sizes.py, tenths of a millimetre and degree): x, y of the middle, w, d, turn, height of what carries, full height, gram, x, y of the mass, lowest point, corners that curl up."""
        if i not in k.sizes: k.sizes[i] = SIZES.get(k.asset, {}).get(json.dumps({**k.p, **k.var[i][0]}, sort_keys=True))
        t = k.sizes[i]; return t[seed % len(t)] if t else None
    def shape(k, i, seed=0):
        n = len(k.sizes.get(i) or (0,)); key = (i, seed % n)
        if key not in k.shapes: k.shapes[key] = Shape(k, k.var[i][1] or k.size, k.var[i][2] if len(k.var[i]) > 2 else None, k.real(i, seed))
        return k.shapes[key]

class Shape:
    """Numbers of one look, in the frame of the asset."""
    __slots__ = ("parts", "low", "foot", "line", "com", "h", "bed", "ear", "kg", "lift", "rad", "round", "margin", "size", "top")
    def __init__(s, k, size, parts=None, real=None):
        x, y = k.at; yaw = 0.0; s.kg = real[7] / 1000 if real and real[7] else k.kg; s.ear = 0.0; z0 = real[10] / 10000 if real and not k.fix else None; s.lift = max(0.0, AIR - z0) if z0 is not None and not k.hang and abs(z0) < 0.004 else k.lift; s.parts = parts or (k.parts if k.parts and size == k.size else None); bed = None
        if s.parts is None and real:
            x, y, w, d = (v / 10000 for v in real[:4]); yaw = real[4] / 10; bed, h = real[5] / 10000, real[6] / 10000; bed = h if h > 0.022 else bed          # folded clothes, books and boxes carry on their highest place; only paper has corners that curl
            if k.hang: size = (w, d, h); s.parts = [B(w, d, real[10] / 10000, real[10] / 10000 + h, x, y)]
            elif len(size) == 2: size = (max(w, d), h); s.parts = [C(size[0] / 2, 0, h, x, y)]
            else:                                                        # the box of what carries; corners of paper that stand up are little boxes of their own: nothing may lie on them
                size = (w, d, bed); s.parts = [B(w, d, 0, bed, x, y, yaw)]; s.ear = h - bed; c, q = math.cos(rad(yaw)), math.sin(rad(yaw))
                for n, e in enumerate(real[11:]):
                    if e: e /= 10000; u, v = ((w - e) / 2) * (1 if n & 1 else -1), ((d - e) / 2) * (1 if n & 2 else -1); s.parts.append(B(e, e, bed, h, x + u * c - v * q, y + u * q + v * c, yaw))
        elif s.parts is None: s.parts = [C(size[0] / 2, 0, size[1], x, y)] if len(size) == 2 else [B(size[0], size[1], 0, size[2], x, y)]
        s.size = size; s.h = max(p[5] if p[0] == "c" else p[6] for p in s.parts); s.bed = bed or s.h; low = [p for p in s.parts if (p[4] if p[0] == "c" else p[5]) < 0.002]; plan = lambda p, m=1.0: _ring(p[3] * m, 12, p[1], p[2]) if p[0] == "c" else _rect(p[3], p[4], p[1], p[2], p[7])
        s.line = _hull([q for p in s.parts for q in plan(p, 1.035)]); f = k.foot
        s.foot = _hull([q for p in low for q in plan(p)]) if f is None or not low else _ring(min(f, size[0] / 2 if len(size) == 2 else INF), 12, x, y) if not isinstance(f, (tuple, list)) else _rect(min(f[0], size[0]), min(f[1], size[-2] if len(size) > 2 else size[0]), x, y, yaw)
        s.low = [(p[3], p[1], p[2], 0, 0, p[5]) if p[0] == "c" else (0, p[1], p[2], p[3] / 2, p[4] / 2, p[6]) for p in low if p[0] == "c" or not p[7]]; c = _centre(s.foot); g = (real[8] / 10000, real[9] / 10000) if real and (real[8] or real[9]) else c; c = g if _depth(s.foot, *g) > 0.004 else c; s.com = (c[0], c[1], s.h * k.com); s.rad = max(math.hypot(px - c[0], py - c[1]) for px, py in s.line + s.foot); s.round = all(p[0] == "c" for p in s.parts); m = min(_depth(s.foot, *c), 0.05)
        s.margin = max(0.0006, 0.25 * m if k.tilt < 1 else min(0.12 * m, 0.005)); w, d = (size[0] * 0.70, size[0] * 0.70) if len(size) == 2 else size[:2]; s.top = _rect(w * 0.985, d * 0.985, x, y, yaw) if k.bears else None

class Item:
    """One thing in the hand: a kind, a look and a seed."""
    __slots__ = ("k", "s", "name", "params", "seed")
    def __init__(i, k, look, seed): i.k, i.s, i.name, i.seed = k, k.shape(look, seed), k.name, seed; i.params = {**k.p, **k.var[look][0]}

def thing(name, asset, size, kg, look=None, parts=None, foot=None, at=(0.0, 0.0), com=0.5, bears=False, tilt=0.1, over=None, aim="user", spread=9.0, lean=None, up=False, inner=None, hang=False, port=None, open=None, scale=None, lift=None, seeds=1, many=False, p=None, **params):
    """Your own thing (or another version of one that exists): registers it under `name`. **params (or p={...} when one of them has the name of an argument, like size) go to the asset. See class Kind."""
    KINDS[name] = Kind(name, asset, size, kg, {**params, **(p or {})}, look, seeds, parts, foot, at, com, bears, tilt, over, aim, spread, lean, up, inner, hang, port, open, scale, lift, many); return name

_there = {}
def exists(asset):
    if asset not in _there: _there[asset] = os.path.exists(f"{ROOT}/blender/assets/{asset}.py")
    return _there[asset]
def _has(asset, text):
    try: return text in open(f"{ROOT}/blender/assets/{asset}.py", encoding="utf8").read()
    except OSError: return False
def _n(key, *n, **more): return [({key: i, **more}, None) for i in n]
def _catalogue():
    def T(name, asset, size, kg, **k): KINDS[name] = Kind(name, asset, size, kg, **k)
    S, L, R = "small/", "living/", "bedroom/"
    paper = dict(tilt=5.5, bears=True, aim="page", spread=8); pocket = dict(aim="any"); lies = dict(tilt=3.5, spread=16)
    # paper (small_desk.md)
    T("letter", S + "mail", (0.241, 0.105, 0.0022), 0.012, p={"kind": "envelope"}, var=[({"n": 0}, None), ({"n": 1}, None), ({"n": 2}, None), ({"n": 3}, (0.184, 0.133, 0.0026)), ({"n": 4}, None)], up=True, lean=(12, 24), **paper)
    T("mailer", S + "mail", (0.230, 0.150, 0.009), 0.06, p={"kind": "envelope", "n": 5}, up=True, lean=(9, 16), **paper); T("mail_stack", S + "mail", (0.275, 0.205, 0.018), 0.08, p={"kind": "stack"}, aim="page", spread=8)
    T("sheet", S + "sheet", (0.216, 0.279, 0.003), 0.0045, var=_n("n", 0, 1, 2, 3, 4, 5, 7), **paper); T("bill", S + "sheet", (0.216, 0.100, 0.040), 0.0045, p={"state": "fold"}, var=_n("n", 0, 1, 2), aim="page"); T("homework", S + "sheet", (0.216, 0.279, 0.003), 0.0045, p={"n": 5}, **paper); T("menu", S + "sheet", (0.216, 0.143, 0.004), 0.0045, p={"n": 7, "state": "half"}, **paper); T("recipe", S + "sheet", (0.216, 0.279, 0.003), 0.0045, p={"n": 4}, **paper)
    T("paper_ball", S + "sheet", (0.066, 0.062), 0.0045, p={"state": "ball"}, var=_n("n", 1, 5, 6), foot=0.015, **pocket); T("receipt", S + "receipt", (0.082, 0.190, 0.020), 0.0014, var=[({"n": 0}, (0.082, 0.150, 0.020)), ({"n": 1}, (0.082, 0.210, 0.020)), ({"n": 2}, (0.082, 0.255, 0.020))], aim="any", tilt=5); T("receipt_flat", S + "receipt", (0.082, 0.260, 0.003), 0.0014, p={"state": "flat"}, var=_n("n", 0, 1, 2), **{**paper, "bears": False, "aim": "any"}); T("receipt_ball", S + "receipt", (0.036, 0.032), 0.0012, p={"state": "ball"}, var=_n("n", 0, 1, 2), foot=0.008, **pocket)
    T("note_pad", S + "note", (0.077, 0.077, 0.012), 0.07, p={"kind": "pad"}, spread=14); T("grocery_list", S + "note", (0.105, 0.200, 0.003), 0.003, p={"kind": "grocery"}, var=_n("n", 0, 1), **paper); T("index_card", S + "note", (0.127, 0.076, 0.0015), 0.002, p={"kind": "index"}, **paper); T("jotter", S + "note", (0.128, 0.200, 0.009), 0.11, p={"kind": "jotter"}, **paper); T("sticky", S + "note", (0.076, 0.076, 0.005), 0.0006, p={"kind": "sticky"}, var=_n("n", 0, 1, 2, 3, 4, 5), aim="page", tilt=3)
    T("business_card", S + "card", (0.089, 0.051, 0.0020), 0.002, p={"kind": "business"}, var=_n("n", 0, 1, 2), tilt=9, aim="any"); T("postcard", S + "card", (0.152, 0.102, 0.0025), 0.005, p={"kind": "postcard"}, var=_n("n", 0, 1, 2), up=True, lean=(10, 20), **paper); T("photo", S + "card", (0.152, 0.102, 0.0025), 0.004, p={"kind": "photo"}, var=_n("n", 0, 1, 2), up=True, lean=(10, 18), **paper); T("plastic_card", S + "card", (0.086, 0.054, 0.0018), 0.005, var=[({"kind": "gift"}, None), ({"kind": "loyalty"}, None)], tilt=9, aim="any")
    T("magazine", S + "magazine", (0.216, 0.276, 0.0085), 0.24, var=_n("n", 0, 1, 2, 3), **{**paper, "over": 0.045}); T("magazine_open", S + "magazine", (0.430, 0.276, 0.022), 0.24, p={"state": "open"}, var=_n("n", 0, 1, 2, 3), aim="page", spread=10, over=0.02); T("magazine_rolled", S + "magazine", (0.276, 0.064, 0.062), 0.24, p={"state": "rolled"}, var=_n("n", 0, 2), aim="along")
    T("newspaper", S + "newspaper", (0.305, 0.280, 0.011), 0.21, p={"state": "fold"}, **paper); T("newspaper_quarter", S + "newspaper", (0.152, 0.280, 0.018), 0.21, p={"state": "quarter"}, **paper)
    T("notebook", S + "notebook", (0.203, 0.267, 0.015), 0.30, var=[({"kind": "spiral", "n": 0}, None), ({"kind": "spiral", "n": 1}, None), ({"kind": "composition"}, (0.190, 0.248, 0.013)), ({"kind": "legal"}, (0.216, 0.298, 0.011))], **paper); T("journal", S + "notebook", (0.140, 0.210, 0.018), 0.27, p={"kind": "journal"}, var=_n("n", 0, 1), **paper)
    # books: flat and standing. L0..L31 = living/book, S0..S39 = study/book
    lb = lambda n: (lambda r: (round(r.uniform(0.215, 0.250), 3), round(r.uniform(0.265, 0.305), 3), round(r.uniform(0.024, 0.036), 3)) if n in (5, 9, 10, 11, 21, 23, 24, 29) else (round(r.uniform(0.140, 0.165), 3), round(r.uniform(0.205, 0.240), 3), round(r.uniform(0.018, 0.036), 3)))(random.Random(n * 7 + 1))        # = size(n) of living/book.py
    BIG = (5, 9, 10, 11, 21, 23, 24, 29); small = [n for n in range(32) if n not in BIG]; flat = dict(tilt=12, bears=True, over=0.025, aim="page", spread=13, seeds=1); st = lambda q: (q[2], q[0], q[1])
    T("book", L + "book", lb(0), 0.45, p={"pose": "flat"}, var=[({"n": n}, lb(n)) for n in small], up=True, lean=(9, 16), **flat); T("book_big", L + "book", lb(5), 1.3, p={"pose": "flat"}, var=[({"n": n}, lb(n)) for n in BIG], up=True, lean=(9, 15), **flat); T("book_up", L + "book", st(lb(0)), 0.5, p={"pose": "stand"}, var=[({"n": n}, st(lb(n))) for n in range(32)], seeds=1, aim=0, spread=0.7)
    try: sb = [tuple(v / 1000 for v in b["size"]) for b in json.load(open(ROOT + "/blender/assets/study/study_books.json", encoding="utf8"))["books"]]
    except Exception: sb = [(0.15, 0.225, 0.028)] * 40
    T("novel", "study/book", sb[0], 0.45, p={"pose": "flat"}, var=[({"n": n}, q) for n, q in enumerate(sb) if q[1] < 0.236 and q[2] > 0.017], up=True, lean=(9, 16), **flat); T("novel_up", "study/book", st(sb[0]), 0.5, p={"pose": "stand"}, var=[({"n": n}, st(q)) for n, q in enumerate(sb) if q[2] > 0.013 and q[1] < 0.27], seeds=1, aim=0, spread=0.7)
    T("record", "study/record", (0.315, 0.0042, 0.315), 0.22, p={"pose": "stand"}, var=_n("n", 0, 1, 2, 3, 4, 5, 6, 7), seeds=1, lean=(6, 11), aim=0)
    # writing and desk
    pen = dict(aim="pen", spread=22, tilt=4, over=-0.004); T("pen", S + "pen", (0.150, 0.013, 0.012), 0.010, var=[({"kind": "click", "n": 0}, None), ({"kind": "click", "n": 1}, None), ({"kind": "stick", "n": 0}, None), ({"kind": "stick", "n": 1}, None), ({"kind": "gel", "n": 0, "cap": False}, (0.172, 0.013, 0.013))], **pen); T("pencil", S + "pen", (0.185, 0.009, 0.0085), 0.005, p={"kind": "pencil"}, var=[({"n": 0}, None), ({"n": 1}, (0.138, 0.009, 0.0085)), ({"n": 2}, (0.083, 0.009, 0.0085)), ({"n": 3}, (0.160, 0.009, 0.0085))], **pen); T("marker", S + "pen", (0.138, 0.017, 0.017), 0.012, var=[({"kind": "marker", "n": 0}, None), ({"kind": "marker", "n": 2}, None), ({"kind": "marker", "n": 4}, None), ({"kind": "permanent"}, None), ({"kind": "highlighter"}, None)], **pen); T("colour_pencil", S + "pen", (0.178, 0.009, 0.0085), 0.005, p={"kind": "crayon_pencil"}, var=_n("n", 0, 2, 4, 5, 7), **pen)
    T("pen_cup", S + "pen_cup", (0.120, 0.090, 0.190), 0.45, var=[({"kind": "mug", "n": 0}, (0.139, 0.174, 0.164), [C(0.0405, 0, 0.094), B(0.036, 0.012, 0.020, 0.090, 0.057), B(0.100, 0.158, 0.093, 0.131, -0.0065, -0.0290), B(0.108, 0.056, 0.130, 0.164, -0.0115, 0.0385)]), ({"kind": "tin", "n": 1}, (0.112, 0.100, 0.159), [C(0.0387, 0, 0.095), B(0.112, 0.100, 0.094, 0.159, 0.0015, -0.0033)]), ({"kind": "jar", "n": 2}, (0.081, 0.080, 0.148), [C(0.0402, 0, 0.0965), B(0.032, 0.059, 0.0965, 0.148, -0.0245, 0.0115)])], foot=0.031, aim="any", seeds=1); T("scissors", S + "scissors", (0.207, 0.080, 0.012), 0.09, var=_n("n", 0, 1), **{**lies, "spread": 40}); T("tape", S + "tape", (0.147, 0.058, 0.062), 0.19, p={"kind": "dispenser"}, var=_n("n", 0, 1), spread=16); T("washi", S + "tape", (0.045, 0.016), 0.012, p={"kind": "washi"}, var=_n("n", 0, 1, 2, 3), **pocket); T("stapler", S + "stapler", (0.151, 0.039, 0.061), 0.21, var=_n("n", 0, 1), spread=28); T("staples", S + "stapler", (0.060, 0.045, 0.024), 0.04, p={"kind": "staples"}, **pocket)
    T("clip", S + "clips", (0.034, 0.009, 0.0016), 0.0005, many=True, p={"kind": "clip"}, var=_n("n", 0, 1, 3, 5), tilt=9, **pocket); T("binder_clip", S + "clips", (0.033, 0.026, 0.015), 0.005, p={"kind": "binder"}, var=_n("n", 0, 1), **pocket); T("rubber_band", S + "clips", (0.068, 0.050, 0.004), 0.0005, many=True, p={"kind": "band"}, var=_n("n", 0, 1, 2), tilt=9, **pocket); T("band_ball", S + "clips", (0.044, 0.044), 0.034, p={"kind": "band_ball"}, foot=0.012, **pocket); T("clips_scatter", S + "clips", (0.170, 0.130, 0.016), 0.02, p={"kind": "scatter"}, var=_n("n", 0, 1, 2), **pocket); T("clip_dish", S + "clips", (0.081, 0.024), 0.09, p={"kind": "dish"}, foot=0.023, seeds=1, **pocket)
    T("glue", S + "stationery", (0.100, 0.028, 0.028), 0.03, p={"kind": "glue"}, **pocket); T("ruler", S + "stationery", (0.311, 0.033, 0.004), 0.02, p={"kind": "ruler"}, tilt=9, aim="any"); T("eraser", S + "stationery", (0.056, 0.023, 0.013), 0.018, p={"kind": "eraser"}, tilt=3, **pocket); T("sharpener", S + "stationery", (0.026, 0.016, 0.012), 0.010, p={"kind": "sharpener"}, tilt=3, **pocket); T("correction", S + "stationery", (0.081, 0.033, 0.017), 0.02, p={"kind": "correction"}, **pocket)
    # electronics
    T("phone", S + "phone", (0.076, 0.152, 0.0125), 0.19, var=_n("n", 0, 1, 2), port=(0.0, -0.0754, 0.0062), up=True, lean=(16, 24), **lies); T("phone_down", S + "phone", (0.076, 0.152, 0.0125), 0.19, p={"face": "down"}, var=_n("n", 0, 1, 2), port=(0.0, -0.0754, 0.0062), **lies); T("cable_coil", S + "charger", (0.165, 0.125, 0.011), 0.027, p={"kind": "cable"}, var=_n("n", 0, 1), tilt=3, **pocket); T("charger_plug", S + "charger", (0.036, 0.052, 0.034), 0.041, p={"kind": "plug"}, **pocket); T("charging_pad", S + "charger", (0.100, 0.135, 0.008), 0.09, p={"kind": "dock"}, at=(0, 0.017), seeds=1, spread=20)
    T("laptop", S + "laptop", (0.304, 0.215, 0.017), 1.3, var=_n("n", 0, 1), parts=[B(0.304, 0.215, 0, 0.017), B(0.304, 0.088, 0.012, 0.222, 0, 0.138)], open={"lid": 0.84}, spread=5, port=(-0.152, 0.060, 0.0070), seeds=1); T("laptop_shut", S + "laptop", (0.304, 0.215, 0.017), 1.3, var=_n("n", 0, 1), bears=True, spread=7, port=(-0.152, 0.060, 0.0070), seeds=1); T("tablet", S + "tablet", (0.179, 0.249, 0.009), 0.47, p={"kind": "bare"}, var=_n("n", 0, 1), bears=True, up=True, lean=(15, 24), aim="page", tilt=6, seeds=1); T("headphones", S + "headphones", (0.180, 0.200, 0.086), 0.26, var=_n("n", 0, 1), aim="any", seeds=1); T("headphones_hang", S + "headphones", (0.180, 0.080, 0.200), 0.26, p={"state": "hang"}, parts=[B(0.158, 0.078, -0.184, -0.060), B(0.156, 0.032, -0.062, 0.012)], hang=True, seeds=1)
    T("earbuds", S + "earbuds", (0.063, 0.048, 0.028), 0.05, var=_n("n", 0, 1), spread=30, seeds=1); T("lost_earbud", S + "earbuds", (0.034, 0.022, 0.018), 0.005, p={"kind": "bud"}, **pocket); T("gamepad", S + "gamepad", (0.160, 0.107, 0.064), 0.27, var=_n("n", 0, 1, 2), spread=35, seeds=1); T("battery", S + "battery", (0.0505, 0.0145, 0.0145), 0.023, many=True, var=[({"kind": "aa", "n": 0}, None), ({"kind": "aa", "n": 1}, None), ({"kind": "aaa"}, (0.0445, 0.0105, 0.0105))], **pocket); T("battery_nine", S + "battery", (0.027, 0.018, 0.049), 0.045, p={"kind": "nine"}, **pocket); T("battery_pack", S + "battery", (0.115, 0.095, 0.020), 0.13, p={"kind": "pack"}, seeds=1, bears=True, **pocket); T("coin_cell", S + "battery", (0.0205, 0.0034), 0.003, p={"kind": "coin"}, tilt=9, **pocket)
    T("usb_stick", S + "usb_stick", (0.058, 0.020, 0.010), 0.01, var=_n("n", 0, 1, 2), **pocket); T("speaker", S + "speaker", (0.090, 0.077, 0.099), 0.42, var=_n("n", 0, 1), parts=[C(0.038, 0, 0.099), B(0.016, 0.040, 0.035, 0.099, 0.0445, 0.018)], seeds=1); T("router", S + "router", (0.266, 0.160, 0.167), 0.46, p={"cables": False}, parts=[B(0.230, 0.154, 0, 0.034, 0, 0.007), B(0.240, 0.044, 0.030, 0.068, 0.004, 0.063), B(0.266, 0.034, 0.030, 0.167, 0.006, 0.0718)], seeds=1); T("calculator", S + "calculator", (0.081, 0.151, 0.016), 0.11, var=_n("n", 0, 1), **lies); T("remote", L + "remote", (0.040, 0.153, 0.016), 0.10, **{**lies, "spread": 30, "seeds": 1})
    # pockets and bags
    T("glasses", S + "glasses", (0.144, 0.148, 0.047), 0.03, p={"kind": "reading"}, var=_n("n", 0, 1), spread=30, seeds=1); T("glasses_folded", S + "glasses", (0.146, 0.048, 0.026), 0.03, p={"kind": "reading", "state": "folded"}, var=_n("n", 0, 1), spread=30, tilt=2, seeds=1); T("sunglasses", S + "glasses", (0.146, 0.048, 0.026), 0.03, p={"kind": "sun", "state": "folded"}, var=_n("n", 0, 1), spread=35, tilt=2, seeds=1); T("wallet", S + "wallet", (0.114, 0.093, 0.022), 0.15, var=_n("n", 0, 1), aim="any", tilt=2)
    keys = dict(at=(-0.011, 0.002), aim="any", tilt=4); T("keys", S + "key_ring", (0.124, 0.152, 0.013), 0.058, p={"n": 0}, **keys); T("car_keys", S + "key_ring", (0.110, 0.160, 0.0145), 0.082, p={"n": 1}, **keys); T("kid_key", S + "key_ring", (0.090, 0.180, 0.012), 0.021, p={"n": 2}, **{**keys, "at": (0.0, 0.015)}); T("shed_key", S + "key_ring", (0.105, 0.150, 0.012), 0.020, p={"n": 3}, **keys)
    for q, n in (("keys", 0), ("car_keys", 1), ("kid_key", 2), ("shed_key", 3)): T(q + "_hang", S + "key_ring", (0.044, 0.014, 0.096), 0.06, p={"n": n, "hang": True}, hang=True, seeds=1)
    T("old_key", S + "key", (0.026, 0.057, 0.003), 0.012, var=_n("n", 0, 1, 2), tilt=6, **pocket); T("coins", S + "coins", (0.135, 0.115, 0.0025), 0.03, p={"kind": "few"}, var=_n("n", 0, 1, 2), **pocket)
    for q, w, h, m in (("quarter", 0.0244, 0.0018, 0.0057), ("dime", 0.0180, 0.0014, 0.0023), ("nickel", 0.0213, 0.0020, 0.005), ("penny", 0.0191, 0.0016, 0.0025)): T(q, S + "coins", (w, h), m, p={"kind": q}, tilt=9, seeds=1, many=True, **pocket)
    T("watch", S + "watch", (0.045, 0.245, 0.013), 0.05, var=[({"kind": "analog", "n": 0}, None), ({"kind": "analog", "n": 1}, None)], spread=35, seeds=1); T("watch_shut", S + "watch", (0.044, 0.052, 0.061), 0.05, var=[({"kind": "analog", "n": 0, "state": "closed"}, None), ({"kind": "smart", "state": "closed"}, None)], spread=30, seeds=1)
    # drinks and dishes (kitchenware/, sizes measured from tableware_shapes_common.py)
    W = "kitchenware/"; ear = [C(0.0443, 0, 0.0966), B(0.034, 0.018, 0.014, 0.084, 0.0600)]
    T("mug", W + "mug", (0.1206, 0.0886, 0.0966), 0.33, var=[({"kind": "classic", "print": "mug_county", "content": "coffee", "level": 0.3}, None), ({"kind": "studio", "glaze": "speckled", "used": True}, None), ({"kind": "diner", "content": "coffee", "level": 0.55}, None), ({"kind": "classic", "print": "mug_school", "used": True}, None), ({"kind": "diner", "used": True}, None)], parts=ear, foot=0.029, aim="any", seeds=1); T("tea_mug", W + "mug", (0.1206, 0.0886, 0.0966), 0.33, var=[({"kind": "studio", "glaze": "blue", "content": "tea", "level": 0.45}, None), ({"kind": "studio", "glaze": "green", "content": "tea", "level": 0.2}, None)], parts=ear, foot=0.029, aim="any", seeds=1)
    T("glass", W + "glass", (0.0815, 0.0986), 0.25, var=[({"kind": "tumbler", "content": "water", "level": 0.4}, None), ({"kind": "tumbler"}, None), ({"kind": "highball", "content": "water", "level": 0.6}, (0.0729, 0.1464)), ({"kind": "juice", "used": "milk"}, (0.0655, 0.0864))], foot=0.020, aim="any", seeds=1); T("kid_cup", W + "glass", (0.079, 0.119), 0.10, p={"kind": "straw", "content": "juice", "level": 0.35}, parts=[C(0.0395, 0, 0.119), B(0.052, 0.022, 0.112, 0.191, 0.0300, 0.0060)], foot=0.024, aim="any", seeds=1)
    T("teaspoon", W + "cutlery", (0.034, 0.160, 0.0138), 0.041, p={"kind": "teaspoon"}, tilt=3, aim="any", foot=(0.020, 0.130), seeds=1); T("small_bowl", W + "bowl", (0.1166, 0.0515), 0.20, p={"kind": "small", "glaze": "blue"}, foot=0.026, inner=(0.026, 0.0092), aim="any", seeds=1); T("cereal_bowl", W + "bowl", (0.1562, 0.0690), 0.41, p={"kind": "cereal"}, foot=0.032, aim="any", seeds=1); T("bread_plate", W + "plate", (0.1664, 0.0196), 0.21, p={"kind": "bread", "used": True}, foot=0.042, aim="any", seeds=1)
    T("water_bottle", S + "drink_bottles", (0.067, 0.211), 0.30, p={"kind": "water"}, var=[({"level": 0.6}, None), ({"level": 0.2}, None)], foot=0.028, aim="any"); T("steel_bottle", S + "drink_bottles", (0.075, 0.262), 0.36, p={"kind": "steel"}, var=_n("color", 0, 1, 2), foot=0.033, aim="any"); T("travel_mug", S + "drink_bottles", (0.092, 0.192), 0.31, p={"kind": "travel_mug"}, var=_n("color", 0, 1, 2), foot=0.032, aim="any")
    T("coaster", S + "coasters", (0.101, 0.0055), 0.02, var=[({"kind": "cork", "n": 1}, None), ({"kind": "print", "n": 1, "art": 0}, (0.100, 0.100, 0.0075)), ({"kind": "felt", "n": 1}, None)], bears=True, tilt=6, aim="any"); T("coaster_pile", S + "coasters", (0.112, 0.022), 0.08, p={"kind": "cork", "n": 4}, foot=0.048, aim="any")
    T("dish", L + "vessel", (0.152, 0.0365), 0.28, p={"kind": "dish"}, foot=0.034, inner=(0.050, 0.0100), aim="any", seeds=1); T("ring_dish", R + "small", (0.126, 0.015), 0.14, p={"kind": "dish"}, foot=0.050, aim="any", seeds=1); T("tray", L + "small", (0.476, 0.302, 0.072), 0.9, p={"kind": "tray"}, inner=(0.425, 0.265, 0.0092), spread=9, seeds=1); T("bowl", L + "vessel", (0.302, 0.098), 1.0, p={"kind": "bowl"}, foot=0.046, inner=(0.070, 0.022), aim="any", seeds=1)
    T("carafe", R + "small", (0.095, 0.244), 0.95, p={"kind": "carafe"}, foot=0.040, seeds=1); T("bud_vase", L + "vessel", (0.092, 0.140), 0.35, p={"kind": "bud"}, foot=0.029, aim="any", seeds=1)
    # bathroom, bed, handbag
    T("tissue_cube", S + "tissues", (0.117, 0.117, 0.195), 0.18, p={"kind": "cube"}, var=_n("art", 0, 1), com=0.35, spread=14); T("tissue_flat", S + "tissues", (0.232, 0.122, 0.128), 0.21, p={"kind": "flat"}, var=_n("art", 0, 1), com=0.35, spread=12); T("tissue_used", S + "tissues", (0.078, 0.068, 0.045), 0.002, p={"kind": "crumpled"}, foot=(0.040, 0.034), **pocket)
    T("hand_cream", S + "toiletries", (0.062, 0.147, 0.042), 0.07, p={"kind": "hand_cream"}, var=_n("art", 0, 1), aim="any"); T("hand_cream_up", S + "toiletries", (0.062, 0.042, 0.147), 0.07, p={"kind": "hand_cream", "stand": True}, var=_n("art", 0, 1), foot=0.016, spread=25); T("lip_balm", S + "toiletries", (0.019, 0.069, 0.019), 0.012, p={"kind": "lip_balm"}, **pocket); T("lip_balm_up", S + "toiletries", (0.019, 0.069), 0.012, p={"kind": "lip_balm", "stand": True}, foot=0.0085, aim="any"); T("hair_tie", S + "toiletries", (0.056, 0.056, 0.007), 0.002, p={"kind": "hair_tie", "n": 1}, var=_n("color", 0, 1, 2, 3, 4), tilt=9, **pocket); T("hairbrush", S + "toiletries", (0.072, 0.232, 0.042), 0.09, p={"kind": "hairbrush"}, var=_n("color", 0, 1), foot=(0.050, 0.200), **pocket); T("claw_clip", S + "toiletries", (0.082, 0.042, 0.042), 0.02, p={"kind": "claw_clip"}, var=_n("color", 0, 1), foot=(0.060, 0.026), **pocket)
    T("pill_bottle", S + "toiletries", (0.043, 0.081), 0.05, p={"kind": "pill_bottle", "art": 0}, foot=0.018, spread=40); T("pill_bottle_lying", S + "toiletries", (0.046, 0.090, 0.046), 0.05, p={"kind": "pill_bottle", "art": 0, "lying": True}, foot=(0.030, 0.075), aim="any"); T("vitamins", S + "toiletries", (0.061, 0.111), 0.14, p={"kind": "pill_bottle", "art": 1}, foot=0.026, spread=35); T("perfume", R + "small", (0.054, 0.042, 0.132), 0.24, p={"kind": "perfume"}, var=[({"n": 0}, None), ({"n": 1}, (0.062, 0.100)), ({"n": 2}, (0.042, 0.042, 0.132))], spread=25, seeds=1); T("cream", R + "small", (0.061, 0.045), 0.16, p={"kind": "cream"}, aim="any", seeds=1); T("jewel_box", R + "small", (0.226, 0.156, 0.078), 0.9, p={"kind": "jewel_box"}, spread=7, seeds=1); T("alarm_clock", S + "alarm_clock", (0.142, 0.072, 0.071), 0.25, p={"kind": "digital"}, spread=10, seeds=1); T("bell_clock", S + "alarm_clock", (0.094, 0.064, 0.132), 0.32, p={"kind": "bell"}, var=_n("color", 0, 1), spread=12, seeds=1)
    # fire, plants, frames
    T("candle", S + "fire_things", (0.082, 0.091), 0.42, p={"kind": "jar_candle"}, var=[({"level": 0.8}, None), ({"level": 0.35}, None)], aim="any"); T("matches", S + "fire_things", (0.086, 0.040, 0.0165), 0.012, p={"kind": "matches"}, tilt=3, **pocket); T("match", S + "fire_things", (0.005, 0.050, 0.004), 0.0003, many=True, p={"kind": "match"}, tilt=6, **pocket); T("lighter", S + "fire_things", (0.026, 0.083, 0.014), 0.021, p={"kind": "lighter"}, var=_n("color", 0, 1, 2, 3), tilt=3, **pocket)
    T("herb", S + "herb_pot", (0.190, 0.290), 0.75, var=[({"kind": "thyme", "pot": 0}, (0.208, 0.175), [C(0.058, 0, 0.040), C(0.104, 0.040, 0.175)])] + [({"kind": q, "pot": n}, None) for q, n in (("basil", 2), ("rosemary", 1)) if _has("green/house_plant", "def herb(")], parts=[C(0.066, 0, 0.115), C(0.095, 0.115, 0.29)], foot=0.045, aim="any", com=0.25); T("photo_frame", S + "photo_frame", (0.133, 0.100, 0.172), 0.24, p={"kind": "stand", "size": 0}, var=[({"art": 0, "frame": 1}, None), ({"art": 1, "frame": 0}, (0.171, 0.085, 0.133)), ({"art": 2, "frame": 2}, None), ({"art": 3, "frame": 1}, (0.171, 0.085, 0.133))], com=0.4, spread=13, seeds=1); T("photo_frame_big", S + "photo_frame", (0.183, 0.125, 0.233), 0.41, p={"kind": "stand", "size": 1}, var=[({"art": 0, "frame": 0}, None), ({"art": 1, "frame": 2}, (0.233, 0.105, 0.183)), ({"art": 2, "frame": 1}, None), ({"art": 3, "frame": 0}, (0.233, 0.105, 0.183))], com=0.4, spread=12, seeds=1)
    T("diffuser", S + "household_bits", (0.100, 0.084, 0.228), 0.26, p={"kind": "reed_diffuser"}, com=0.15, aim="any"); T("wedge", S + "household_bits", (0.128, 0.091, 0.033), 0.11, p={"kind": "door_wedge"}, aim="any")
    # cloth and clothes
    T("cap", S + "clothes", (0.195, 0.275, 0.122), 0.09, p={"kind": "cap"}, var=_n("color", 0, 1, 2), spread=35); T("sweater", S + "clothes", (0.325, 0.385, 0.072), 0.45, p={"kind": "sweater_folded"}, var=_n("color", 0, 1, 2, 3), bears=True, over=0.03, aim=0, spread=5); T("tees", S + "clothes", (0.255, 0.325, 0.078), 0.48, p={"kind": "tees", "n": 3}, var=_n("color", 0, 1, 2), bears=True, over=0.03, aim=0, spread=6, seeds=2); T("tee_floor", S + "clothes", (0.620, 0.470, 0.072), 0.16, p={"kind": "tee"}, var=_n("color", 1, 2, 3), aim="any", seeds=2); T("cardigan", S + "clothes", (0.720, 0.570, 0.145), 0.5, p={"kind": "cardigan"}, var=_n("color", 0, 1, 3), aim="any", seeds=2)
    F = {"knit": (0.266, 0.331, 0.0548), "jeans": (0.236, 0.336, 0.0422), "tee": (0.250, 0.316, 0.0254), "sweat": (0.272, 0.331, 0.0611), "shirt": (0.240, 0.321, 0.0317)}
    T("knits", "closet/folded", F["sweat"], 0.45, var=[({"kind": q, "n": n}, F[q]) for q in ("knit", "sweat") for n in (0, 1, 2)], bears=True, aim=0, over=0.03, spread=5, seeds=1); T("folded", "closet/folded", F["knit"], 0.4, var=[({"kind": q, "n": n}, F[q]) for q in F for n in (0, 1, 2)], bears=True, over=0.03, aim=0, spread=4, seeds=1); T("folded_tee", "closet/folded", F["tee"], 0.16, p={"kind": "tee"}, var=_n("n", 0, 1, 2, 3), bears=True, over=0.03, aim=0, spread=5, seeds=1); T("jeans", "closet/folded", F["jeans"], 0.6, p={"kind": "jeans"}, var=_n("n", 0, 1, 2), bears=True, over=0.03, aim=0, spread=5, seeds=1)
    T("sock", S + "shoes", (0.270, 0.300, 0.032), 0.028, p={"kind": "socks", "single": True}, var=_n("color", 0, 1, 2, 3), aim="any", seeds=5); T("sock_ball", S + "shoes", (0.115, 0.105, 0.088), 0.055, p={"kind": "socks", "balled": True}, var=_n("color", 0, 1, 2, 3), foot=(0.05, 0.05), aim="any"); T("blanket", S + "blanket", (0.485, 0.385, 0.112), 1.1, over=0.03, p={"kind": "folded"}, var=_n("color", 0, 1, 2), bears=True, spread=8, seeds=2)
    T("cloth", S + "cloths", (0.192, 0.182, 0.020), 0.045, p={"kind": "microfibre", "pose": "folded"}, var=_n("colour", "blue", "yellow", "grey"), aim="any", tilt=3, over=0.02, bears=True); T("rag", S + "cloths", (0.250, 0.240, 0.150), 0.045, p={"kind": "microfibre", "pose": "dropped"}, var=_n("colour", "grey", "yellow"), aim="any"); T("cloth_edge", S + "cloths", (0.206, 0.196, 0.140), 0.045, p={"kind": "microfibre", "pose": "edge"}, var=_n("colour", "grey", "blue"), parts=[B(0.206, 0.172, 0, 0.012, 0, 0.086), B(0.206, 0.026, -0.130, 0.012, 0, -0.012)], seeds=2); T("sponge", S + "cloths", (0.117, 0.095, 0.032), 0.018, p={"kind": "sponge"}, var=_n("n", 0, 1), aim="any")
    # shoes: a pair is two props under one root, the box covers every seed
    T("sneakers", S + "shoes", (0.330, 0.380, 0.125), 0.7, p={"kind": "sneakers"}, var=_n("color", 0, 1, 2), aim="shoe", spread=10, seeds=6); T("kid_sneakers", S + "shoes", (0.225, 0.270, 0.085), 0.2, p={"kind": "sneakers", "size": 0.68}, var=_n("color", 0, 1, 2), aim="shoe", spread=26, seeds=6); T("boots", S + "shoes", (0.340, 0.390, 0.270), 1.5, p={"kind": "boots"}, aim="shoe", spread=8, seeds=4); T("slippers", S + "shoes", (0.330, 0.370, 0.095), 0.3, p={"kind": "slippers"}, var=_n("color", 0, 1), aim="shoe", spread=16, seeds=4)
    T("one_shoe", "closet/shoe", (0.115, 0.300, 0.130), 0.35, var=[({"kind": q, "side": s}, None) for q in ("runner", "loafer") for s in (1, -1)], aim="any", seeds=1)
    # play
    T("yarn", S + "yarn", (0.100, 0.088), 0.05, p={"kind": "ball"}, var=_n("color", 0, 1, 2), foot=0.022, aim="any"); T("knitting", S + "yarn", (0.350, 0.370, 0.095), 0.14, p={"kind": "knitting"}, aim="any"); T("cards_box", S + "games", (0.066, 0.092, 0.021), 0.1, p={"kind": "cards"}, tilt=3, bears=True, **pocket); T("card_deck", S + "games", (0.082, 0.112, 0.018), 0.09, p={"kind": "deck"}, **pocket); T("playing_card", S + "games", (0.066, 0.092, 0.0015), 0.002, p={"kind": "card"}, var=_n("face", -1, 0, 3, 6), tilt=9, **pocket); T("dice", S + "games", (0.090, 0.090, 0.018), 0.01, p={"kind": "dice", "n": 2}, **pocket)
    T("board_game", S + "games", (0.402, 0.272, 0.058), 0.9, p={"kind": "board_game"}, var=[({"art": 1}, None), ({"art": 2}, None), ({"art": 0}, (0.272, 0.272, 0.073))], bears=True, aim=0, spread=5, seeds=1); T("puzzle_box", S + "games", (0.332, 0.252, 0.053), 0.6, p={"kind": "puzzle_box"}, var=_n("art", 0, 1), bears=True, aim=0, spread=6, seeds=1); T("puzzle", S + "games", (0.560, 0.460, 0.006), 0.2, p={"kind": "puzzle", "n": 40}, aim="any", seeds=1)
    T("brick", S + "toys", (0.032, 0.016, 0.0113), 0.0023, p={"kind": "bricks", "n": 1, "spread": 0.001}, var=[({"seed": q}, None) for q in range(22)], aim="any", seeds=1); T("bricks", S + "toys", (0.410, 0.410, 0.050), 0.03, p={"kind": "bricks", "n": 14, "spread": 0.34}, aim="any", seeds=4); T("brick_house", S + "toys", (0.098, 0.082, 0.088), 0.09, p={"kind": "brick_house"}, aim="any"); T("toy_car", S + "toys", (0.033, 0.075, 0.028), 0.045, p={"kind": "car"}, var=[({"model": m, "color": c}, None) for m, c in ((0, 1), (1, 0), (2, 3), (3, 2), (0, 2), (3, 0))], aim="any", seeds=1)
    T("bear", S + "toys", (0.270, 0.250, 0.325), 0.32, p={"kind": "bear"}, var=_n("color", 0, 1), foot=(0.18, 0.17), spread=30, com=0.35, seeds=1); T("bear_lying", S + "toys", (0.330, 0.270, 0.200), 0.32, p={"kind": "bear", "lying": True}, var=_n("color", 0, 1), foot=(0.2, 0.16), aim="any", seeds=1); T("crayon", S + "toys", (0.024, 0.094, 0.0105), 0.005, p={"kind": "crayons", "n": 1}, foot=(0.008, 0.045), aim="any", seeds=8); T("crayon_box", S + "toys", (0.078, 0.124, 0.030), 0.13, p={"kind": "crayon_box"}, aim="any"); T("drawing", S + "toys", (0.282, 0.218, 0.006), 0.005, p={"kind": "drawing"}, var=_n("art", 0, 1, 2), **paper)
    T("play_ball", S + "balls", (0.212, 0.211), 0.12, p={"kind": "play"}, var=_n("color", 0, 1), foot=0.03, aim="any", seeds=1); T("tennis_ball", S + "balls", (0.068, 0.067), 0.058, p={"kind": "tennis"}, foot=0.012, aim="any", seeds=2); T("softball", S + "balls", (0.075, 0.074), 0.145, p={"kind": "baseball"}, foot=0.012, aim="any", seeds=2); T("soccer_ball", S + "balls", (0.217, 0.216), 0.42, p={"kind": "soccer"}, foot=0.03, aim="any", seeds=1)
    T("leash", S + "dog_things", (0.250, 0.210, 0.032), 0.16, p={"kind": "leash"}, aim="any"); T("leash_hang", S + "dog_things", (0.063, 0.027, 0.657), 0.16, p={"kind": "leash", "hang": True}, hang=True); T("dog_rope", S + "dog_things", (0.070, 0.275, 0.052), 0.11, p={"kind": "rope"}, aim="any"); T("dog_bone", S + "dog_things", (0.057, 0.162, 0.036), 0.13, p={"kind": "bone"}, aim="any"); T("dog_bowl", S + "dog_things", (0.212, 0.066), 0.42, p={"kind": "bowl"}, var=_n("fill", 0, 1, 2), foot=0.09, aim="any")
    # bags
    T("tote", S + "bags", (0.410, 0.210, 0.380), 0.6, p={"kind": "tote"}, var=_n("art", 0, 1), foot=(0.33, 0.12), com=0.35, spread=20); T("tote_hang", S + "bags", (0.390, 0.095, 0.690), 0.4, p={"kind": "tote_hang"}, var=_n("art", 0, 1), parts=[B(0.385, 0.092, -0.690, -0.290, 0, -0.053), B(0.200, 0.050, -0.290, 0.006, 0, -0.026)], hang=True); T("backpack", S + "bags", (0.335, 0.265, 0.450), 1.9, p={"kind": "backpack"}, var=_n("color", 0, 1), com=0.4, foot=(0.28, 0.18), spread=12, aim=0); T("shopper", S + "bags", (0.370, 0.270, 0.500), 0.12, p={"kind": "shopper"}, var=_n("art", 0, 1), com=0.3, foot=(0.30, 0.17), spread=16); T("shopper_flat", S + "bags", (0.385, 0.425, 0.022), 0.12, p={"kind": "shopper_flat"}, var=_n("art", 0, 1), tilt=5, bears=True, over=0.03, aim=0); T("umbrella_folded", S + "umbrella", (0.070, 0.395, 0.064), 0.31, p={"kind": "folded"}, var=_n("color", 0, 1), aim="any"); T("scarf_hang", "closet/things", (0.182, 0.060, 0.818), 0.2, p={"kind": "scarf"}, var=_n("n", 0, 1), parts=[B(0.182, 0.060, -0.789, 0.030, 0.001, -0.008)], hang=True, seeds=1)
    T("basket", L + "small", (0.480, 0.402), 1.1, p={"kind": "basket"}, foot=0.18, inner=(0.150, 0.0130), aim="any", seeds=1); T("box_wood", L + "small", (0.230, 0.172, 0.101), 0.85, p={"kind": "box"}, var=_n("n", 0, 1), spread=8, seeds=1); T("hat_box", "closet/things", (0.345, 0.175), 0.7, p={"kind": "hat_box"}, aim="any", foot=0.16, seeds=1); T("shoe_box", "closet/things", (0.345, 0.245, 0.135), 0.55, p={"kind": "shoe_box"}, var=_n("n", 0, 1, 2, 3), bears=True, aim=0, spread=4, seeds=1); T("handbag", "closet/things", (0.310, 0.150, 0.330), 0.8, p={"kind": "handbag"}, com=0.35, spread=12, seeds=1)
    T("laundry_basket", S + "laundry_basket", (0.605, 0.435, 0.400), 3.6, p={"fill": 0.8}, var=_n("color", 0, 1), com=0.4, aim="any", foot=(0.5, 0.34), seeds=2)
    # tools and cleaning (measured, small_tools)
    tool = dict(aim="any", tilt=3); H = S + "hand_tools"
    T("hammer", H, (0.350, 0.139, 0.033), 0.62, p={"kind": "hammer"}, var=_n("n", 0, 1, 2), foot=(0.30, 0.09), **tool); T("mallet", H, (0.325, 0.112, 0.059), 0.55, p={"kind": "mallet"}, foot=(0.30, 0.09), **tool); T("screwdriver", H, (0.226, 0.037, 0.035), 0.105, p={"kind": "screwdriver"}, var=[({"n": 0}, None), ({"n": 1}, None)], **tool); T("stubby", H, (0.086, 0.039, 0.036), 0.06, p={"kind": "screwdriver", "n": 2}, **tool); T("small_driver", H, (0.160, 0.024, 0.015), 0.028, p={"kind": "screwdriver", "n": 3}, **tool); T("pliers", H, (0.190, 0.084, 0.0145), 0.21, p={"kind": "pliers"}, var=[({"n": 0}, None), ({"n": 1, "gap": 0.6}, None), ({"n": 2, "gap": 0.1}, None)], **tool); T("wrench", H, (0.223, 0.050, 0.012), 0.27, p={"kind": "wrench"}, **tool)
    T("tape_measure", H, (0.080, 0.040, 0.076), 0.31, p={"kind": "tape_measure"}, aim="any"); T("tape_measure_out", H, (0.080, 0.040, 0.076), 0.33, p={"kind": "tape_measure", "out": 0.25}, parts=[B(0.080, 0.040, 0, 0.076), B(0.254, 0.022, 0, 0.016, -0.163)], foot=(0.070, 0.034), aim="any"); T("utility_knife", H, (0.163, 0.058, 0.015), 0.13, p={"kind": "utility_knife"}, **tool); T("level", H, (0.232, 0.034, 0.042), 0.26, p={"kind": "level"}, aim="any"); T("hex_keys", H, (0.186, 0.094, 0.026), 0.17, p={"kind": "hex_keys"}, **tool); T("flashlight", S + "flashlight", (0.169, 0.065, 0.037), 0.21, p={"kind": "metal"}, foot=(0.15, 0.036), aim="any"); T("lantern", S + "flashlight", (0.139, 0.143, 0.132), 0.62, p={"kind": "lantern"}, spread=25)
    fa = S + "fasteners"; T("screw_box", fa, (0.120, 0.124, 0.125), 0.295, p={"kind": "screw_box"}, com=0.2, aim="any", seeds=2); T("screws", fa, (0.170, 0.150, 0.010), 0.015, p={"kind": "screws", "n": 5}, aim="any", seeds=4); T("nail_jar", fa, (0.066, 0.097), 0.31, p={"kind": "nail_jar"}, aim="any", seeds=3); T("picture_hooks", fa, (0.097, 0.137, 0.020), 0.045, p={"kind": "picture_hooks"}, **tool); T("cable_ties", fa, (0.212, 0.063, 0.022), 0.07, p={"kind": "cable_ties"}, **tool); T("cable_tie", fa, (0.055, 0.050, 0.008), 0.0015, p={"kind": "cable_tie"}, aim="any", tilt=3, seeds=5); T("wall_plugs", fa, (0.075, 0.078, 0.010), 0.006, p={"kind": "wall_plugs"}, aim="any", seeds=3)
    tr = S + "tape_rolls"; T("duct_tape", tr, (0.118, 0.050), 0.40, p={"kind": "duct"}, bears=True, aim="any", seeds=2); T("masking_tape", tr, (0.112, 0.026), 0.12, p={"kind": "masking", "left": 0.4}, bears=True, aim="any", seeds=2); T("packing_tape", tr, (0.112, 0.050), 0.23, p={"kind": "packing"}, aim="any", seeds=2); T("electrical_tape", tr, (0.063, 0.020), 0.04, p={"kind": "electrical"}, aim="any", seeds=2)
    T("glove", S + "gloves", (0.230, 0.300, 0.078), 0.16, var=[({"kind": "work"}, None), ({"kind": "garden"}, None)], foot=(0.16, 0.22), aim="any"); T("rubber_gloves", S + "gloves", (0.230, 0.300, 0.078), 0.10, p={"kind": "rubber"}, foot=(0.16, 0.22), aim="any"); pa = S + "paint_things"; T("paint_can", pa, (0.176, 0.200), 4.6, p={"kind": "can"}, foot=0.080, aim="any", seeds=2); T("paint_can_small", pa, (0.121, 0.142, 0.142), 0.85, p={"kind": "can_small"}, foot=0.050, aim="any", seeds=2); T("paint_brush", pa, (0.281, 0.090, 0.021), 0.105, p={"kind": "brush"}, var=[({"used": True}, None), ({"used": False}, None)], **tool); T("roller", pa, (0.304, 0.263, 0.048), 0.42, p={"kind": "roller"}, foot=(0.26, 0.2), aim="any"); T("stir_stick", pa, (0.302, 0.056, 0.007), 0.022, p={"kind": "stir_stick"}, **{**tool, "tilt": 6})
    bo = S + "bottles"; T("glass_cleaner", bo, (0.107, 0.080, 0.279), 0.52, p={"kind": "glass_cleaner"}, var=[({"level": 0.6}, None), ({"level": 0.25}, None)], com=0.3, spread=28, seeds=2); T("all_purpose", bo, (0.099, 0.074, 0.262), 0.32, p={"kind": "all_purpose"}, com=0.3, spread=28, seeds=2); T("bleach", bo, (0.172, 0.126, 0.275), 1.69, p={"kind": "bleach"}, com=0.3, spread=20, seeds=2); T("wood_polish", bo, (0.056, 0.222), 0.27, p={"kind": "wood_polish"}, aim="any"); T("oil_spray", bo, (0.060, 0.188), 0.24, p={"kind": "oil_spray"}, aim="any"); T("room_spray", bo, (0.055, 0.191), 0.22, p={"kind": "room_spray"}, var=[({"cap": True}, None), ({"cap": False}, None)], aim="any")
    T("peg_basket", S + "laundry_bits", (0.229, 0.172, 0.090), 0.31, p={"kind": "peg_basket"}, aim="any", seeds=2); T("peg", S + "laundry_bits", (0.076, 0.060, 0.0155), 0.007, p={"kind": "clothes_peg"}, var=_n("n", 0, 1, 2), foot=(0.06, 0.012), **pocket); T("lint_roller", S + "laundry_bits", (0.236, 0.064, 0.048), 0.115, p={"kind": "lint_roller"}, aim="any"); T("scrub_brush", S + "cloths", (0.150, 0.093, 0.086), 0.13, p={"kind": "scrub_brush"}, foot=(0.11, 0.05), aim="any")
    g = S + "garden_things"; T("watering_can", g, (0.420, 0.194, 0.281), 0.72, p={"kind": "watering_can"}, var=_n("n", 0, 1), foot=(0.17, 0.15), com=0.35, aim="any", seeds=1); T("trowel", g, (0.329, 0.086, 0.032), 0.21, p={"kind": "trowel"}, foot=(0.30, 0.06), **tool); T("hand_fork", g, (0.326, 0.101, 0.034), 0.2, p={"kind": "hand_fork"}, foot=(0.29, 0.06), **tool); T("pot", g, (0.152, 0.142), 1.0, p={"kind": "pot", "r": 0.075}, var=[({"soil": False}, None), ({"soil": True}, None)], foot=0.048, aim="any", seeds=2); T("small_pot", g, (0.112, 0.106), 0.4, p={"kind": "pot", "r": 0.055}, var=[({"soil": True}, None), ({"soil": False}, None)], foot=0.036, aim="any", seeds=2); T("pot_stack", g, (0.158, 0.222), 2.4, p={"kind": "pot_stack"}, foot=0.048, aim="any", seeds=2); T("saucer", g, (0.142, 0.024), 0.32, p={"kind": "saucer"}, foot=0.056, aim="any", seeds=2); T("seed_bag", g, (0.256, 0.144, 0.320), 2.56, p={"kind": "seed_bag"}, com=0.3, spread=18, seeds=2)
    T("seed_packet", g, (0.107, 0.138, 0.0065), 0.012, p={"kind": "seed_packet"}, var=_n("n", 0, 1, 2), up=True, lean=(12, 22), bears=True, tilt=9, aim="any"); T("hose_nozzle", g, (0.188, 0.054, 0.090), 0.19, p={"kind": "nozzle"}, foot=(0.12, 0.04), aim="any")
    T("bulb_box", S + "light_bulbs", (0.215, 0.207, 0.256), 0.22, p={"kind": "box"}, com=0.25, aim="any", seeds=2); T("bulb", S + "light_bulbs", (0.107, 0.078, 0.062), 0.05, p={"kind": "bulb"}, var=_n("n", 0, 1, 2), foot=(0.08, 0.03), aim="any", seeds=2); T("bulb_sleeve", S + "light_bulbs", (0.125, 0.147, 0.158), 0.012, p={"kind": "sleeve"}, foot=(0.07, 0.07), aim="any", seeds=2); T("old_box", S + "old_things", (0.830, 0.520, 0.352), 4.4, com=0.31, spread=6, seeds=1)
    T("parcel_s", S + "parcel", (0.260, 0.190, 0.128), 0.73, p={"size": "s"}, var=[({"label": "a"}, None), ({"label": "b"}, None)], bears=True, spread=8, seeds=2); T("parcel_m", S + "parcel", (0.395, 0.295, 0.226), 2.2, p={"size": "m"}, var=[({"mark": "misc"}, None), ({"mark": "xmas"}, None), ({"mark": "attic"}, None)], bears=True, spread=6, seeds=2); T("parcel_l", S + "parcel", (0.566, 0.430, 0.350), 5.0, p={"size": "l"}, var=[({"mark": "garage"}, None), ({"mark": "misc"}, None)], bears=True, spread=5, seeds=2); T("parcel_flat", S + "parcel", (0.354, 0.273, 0.060), 0.45, p={"size": "flat"}, bears=True, up=True, lean=(10, 18), spread=10, seeds=2); T("parcel_mailer", S + "parcel", (0.322, 0.271, 0.026), 0.18, p={"size": "mailer"}, var=[({"kraft": True}, None), ({"kraft": False}, None)], bears=True, up=True, lean=(10, 18), tilt=5, spread=14, seeds=2)
    T("cord_coil", S + "extension_cord", (0.412, 0.306, 0.052), 1.35, p={"kind": "coil"}, foot=(0.32, 0.26), aim="any", seeds=1); T("cord_reel", S + "extension_cord", (0.386, 0.297, 0.373), 3.4, p={"kind": "reel"}, foot=(0.28, 0.17), com=0.45, aim="any", seeds=1); T("bin_roll", S + "bin_bags", (0.180, 0.228, 0.078), 0.24, p={"kind": "roll"}, foot=(0.07, 0.18), aim="any", seeds=2); T("bin_box", S + "bin_bags", (0.244, 0.122, 0.143), 0.42, p={"kind": "box"}, spread=12, seeds=1); T("bucket", S + "bucket", (0.316, 0.308, 0.275), 0.62, p={"kind": "plain"}, foot=0.10, aim="any", seeds=2)
    # tall things that lean: solids up to the grip, centre of mass measured
    ht = lambda r, z0, z1, x=0.0: C(r, z0, z1, x, 0.0)
    T("broom", S + "brooms", (0.295, 0.068, 1.389), 0.62, p={"kind": "broom"}, parts=[B(0.295, 0.068, 0, 0.180, 0.011), ht(0.0118, 0.18, 1.389, 0.034)], com=0.31, lean=(5, 10), seeds=2); T("push_broom", S + "brooms", (0.462, 0.080, 1.419), 1.05, p={"kind": "push_broom"}, parts=[B(0.464, 0.081, 0, 0.145, 0, -0.001), ht(0.0135, 0.145, 1.420)], com=0.317, lean=(6, 11), seeds=1); T("mop", S + "brooms", (0.456, 0.452, 1.422), 1.15, p={"kind": "mop"}, parts=[C(0.2335, 0, 0.055), C(0.100, 0.055, 0.29), ht(0.0132, 0.29, 1.422)], foot=0.12, com=0.254, lean=(13, 18), seeds=1); T("flat_mop", S + "brooms", (0.300, 0.120, 1.299), 0.72, p={"kind": "flat_mop"}, parts=[B(0.300, 0.118, 0, 0.034), ht(0.0132, 0.034, 1.299)], com=0.308, lean=(8, 12), seeds=1)
    T("umbrella", S + "umbrella", (0.090, 0.881), 0.48, p={"kind": "long", "stand": True}, var=_n("color", 0, 1), parts=[C(0.0085, 0, 0.09), C(0.0360, 0.09, 0.665), ht(0.0165, 0.665, 0.881)], com=0.48, lean=(9, 15), seeds=2); T("step_stool_flat", S + "step_stool", (0.442, 0.077, 0.927), 5.2, p={"folded": True}, com=0.453, lean=(7, 10), aim=0, seeds=1)
_catalogue()

def _more():
    """The small stuff that makes a table look lived on: packs that came later (small_home inside_*, desk_bits, family_things, rest_bits, kids, kitchen_extras). Their sizes come from clutter_sizes.py, the ones here are only the nominal size.
    The papers and toys with a story (tax letter, Rex, Nora's price list) are known too, but in no recipe: each exists once in the house and the dresser of its room puts it down."""
    def T(name, asset, size, kg, kind=None, **k): KINDS[name] = Kind(name, asset, size, kg, {**({"kind": kind} if kind else {}), **k.pop("p", {})}, **k)
    fam, bit, mis, med, bat, mak, res, S = "small/family_things", "small/desk_bits", "small/inside_misc", "small/inside_medicine", "small/inside_bath", "small/inside_makeup", "small/rest_bits", "small/"
    tiny = dict(aim="any", tilt=9); low = dict(aim="any", tilt=3); up = dict(aim="any", com=0.45)
    # pots with something growing in them (green/house_plant: pot and leaves apart, so that a pot can stand under the leaves of its neighbour)
    # crown: basil 27 cm wide from 100 mm up, mint 32 x 20 cm, rosemary slim (measured, two seeds each). Pothos and parsley stay out: the shoots of the first hang 25 cm below its pot, two sprays of the second reach 4 mm below the table
    T("plant", "green/house_plant", (0.24, 0.27), 0.8, foot=0.040, com=0.40, aim="any", seeds=1, var=[({"kind": "basil", "seed": 3}, (0.27, 0.27), [C(0.0605, 0, 0.113), C(0.135, 0.092, 0.270)]), ({"kind": "mint", "seed": 1}, (0.32, 0.246), [C(0.0605, 0, 0.116), B(0.320, 0.206, 0.078, 0.246, 0.012, 0.008)]),
        ({"kind": "rosemary", "seed": 2}, (0.20, 0.318), [C(0.0515, 0, 0.113), B(0.176, 0.202, 0.100, 0.318, 0.018, 0.027)])])
    # what falls out of pockets and off things
    T("button", fam, (0.018, 0.004), 0.001, "button", **tiny); T("dog_tag", fam, (0.028, 0.034, 0.003), 0.005, "dog_tag", **tiny); T("maple_seed", fam, (0.045, 0.020, 0.004), 0.0002, "maple", many=True, **tiny); T("thread", fam, (0.060, 0.050, 0.002), 0.0002, "thread", p={"n": 0}, var=_n("n", 0, 1, 2, 3), many=True, **tiny); T("popcorn", fam, (0.020, 0.018, 0.014), 0.0003, "popcorn", p={"n": 1}, seeds=9, many=True, aim="any")
    T("battery_lid", fam, (0.045, 0.030, 0.005), 0.004, "battery_lid", **low); T("twist_tie", bit, (0.060, 0.030, 0.004), 0.0003, "twist_tie", seeds=5, many=True, **tiny); T("bread_clip", bit, (0.022, 0.022, 0.002), 0.0004, "bread_clip", seeds=4, many=True, **tiny); T("gum_wrapper", bit, (0.050, 0.030, 0.006), 0.0004, "wrapper", seeds=5, **tiny)
    T("scrap", bit, (0.080, 0.040, 0.004), 0.0003, "scrap", var=_n("n", 0, 1, 2), many=True, **tiny); T("envelope_corner", bit, (0.050, 0.040, 0.003), 0.0003, "corner", many=True, **tiny); T("shaving", bit, (0.018, 0.018, 0.010), 0.0001, "shaving", var=_n("n", 0, 1, 2), seeds=5, many=True, aim="any"); T("sticky_ball", bit, (0.027, 0.025), 0.0008, "sticky_ball", var=_n("n", 0, 2, 4), foot=0.006, aim="any")
    T("bottle_cap", "garage/bench_things", (0.032, 0.0065), 0.0022, "cap", var=[({"amber": True}, None), ({"amber": False}, None)], aim="any", tilt=4); T("jar_lid", "small/kd_bits", (0.070, 0.014), 0.010, "jar_lid", aim="any"); T("lint", res, (0.058, 0.044, 0.034), 0.002, "lint", foot=(0.02, 0.016), aim="any"); T("tube", res, (0.102, 0.0424, 0.043), 0.005, "tube", aim="any")
    # the junk drawer proper (small/inside_misc)
    T("stamps", mis, (0.090, 0.062, 0.003), 0.002, "stamps", tilt=5, aim="page"); T("ticket", mis, (0.090, 0.040, 0.003), 0.001, "ticket", var=_n("n", 0, 1), **tiny); T("manual", mis, (0.105, 0.148, 0.004), 0.030, "manual", var=_n("n", 0, 1, 2), tilt=5, bears=True, aim="page"); T("mint_tin", mis, (0.095, 0.060, 0.021), 0.050, "mint_tin", var=_n("n", 0, 1), bears=True, **low); T("padlock", mis, (0.040, 0.070, 0.020), 0.110, "padlock", **low)
    T("carabiner", mis, (0.035, 0.070, 0.006), 0.020, "carabiner", var=_n("n", 0, 1), **low); T("magnet", mis, (0.030, 0.030, 0.008), 0.012, "magnet", var=_n("n", 0, 1, 2), **low); T("adapter", mis, (0.035, 0.050, 0.035), 0.040, "adapter", aim="any"); T("super_glue", mis, (0.030, 0.090, 0.018), 0.008, "super_glue", **low); T("felt_pads", mis, (0.080, 0.110, 0.004), 0.008, "felt_pads", tilt=5, aim="any")
    T("string_ball", mis, (0.070, 0.065), 0.060, "string", foot=0.018, aim="any"); T("egg_timer", mis, (0.060, 0.065), 0.090, "timer", aim="any"); T("whistle", mis, (0.050, 0.025, 0.022), 0.012, "whistle", aim="any"); T("tealight", mis, (0.039, 0.016), 0.014, "tealight", var=_n("n", 0, 1, 2), **low); T("taper", mis, (0.022, 0.250, 0.022), 0.055, "taper", var=_n("n", 0, 1), aim="any"); T("birthday_candles", mis, (0.060, 0.090, 0.016), 0.030, "birthday", **low)
    T("shoe_polish", mis, (0.075, 0.025), 0.070, "shoe_polish", var=_n("n", 0, 1), aim="any"); T("waste_bags", mis, (0.040, 0.070, 0.040), 0.040, "waste_bags", aim="any"); T("tag_ring", mis, (0.040, 0.060, 0.006), 0.010, "tag_ring", **low); T("remote_old", mis, (0.045, 0.170, 0.022), 0.090, "remote_old", var=_n("n", 0, 1), **low); T("camera", mis, (0.100, 0.035, 0.060), 0.190, "camera", spread=30); T("film", mis, (0.135, 0.190, 0.015), 0.110, "film", var=_n("n", 0, 1, 2, 3), bears=True, over=0.02, aim="page", spread=14); T("disc", mis, (0.125, 0.125, 0.003), 0.018, "disc", var=_n("n", 0, 1), tilt=6, bears=True, aim="any")
    # medicine, bath, make-up
    T("plasters", med, (0.090, 0.040, 0.095), 0.040, "plasters", spread=30); T("plaster_box", med, (0.095, 0.080, 0.040), 0.040, "plasters_flat", bears=True, **low); T("plaster", med, (0.075, 0.022, 0.002), 0.0008, "strip", var=_n("n", 0, 1, 2), many=True, **tiny); T("blister", med, (0.095, 0.040, 0.007), 0.008, "blister", var=_n("n", 0, 1), **low); T("syrup", med, (0.061, 0.037, 0.1455), 0.210, "syrup", foot=(0.050, 0.030), spread=40); T("pain_pills", med, (0.098, 0.051, 0.025), 0.022, "pain", bears=True, **low); T("allergy_pills", med, (0.092, 0.043, 0.021), 0.016, "allergy", bears=True, **low)
    T("ointment", med, (0.040, 0.110, 0.022), 0.025, "ointment", **low); T("throat_drops", med, (0.100, 0.130, 0.030), 0.090, "drops", aim="any"); T("bandage", med, (0.060, 0.085, 0.060), 0.045, "bandage", aim="any"); T("thermometer", med, (0.020, 0.125, 0.012), 0.012, "thermometer", **low); T("dropper", med, (0.032, 0.085), 0.045, "dropper", aim="any"); T("cold_pack", med, (0.250, 0.130, 0.025), 0.300, "cold_pack", aim="any")
    T("toothpaste", bat, (0.045, 0.170, 0.035), 0.090, "toothpaste", var=_n("n", 0, 1), aim="any"); T("toothbrush", bat, (0.015, 0.190, 0.018), 0.018, "toothbrush", var=_n("n", 0, 1, 2, 3), aim="any", spread=40); T("razor", bat, (0.045, 0.140, 0.025), 0.015, "razor", var=_n("n", 0, 1), aim="any"); T("shaving_foam", bat, (0.053, 0.155), 0.235, "shave", aim="any"); T("hairspray", bat, (0.052, 0.200), 0.210, "hairspray", aim="any"); T("deodorant", bat, (0.060, 0.035, 0.140), 0.080, "deodorant", spread=40); T("floss", bat, (0.045, 0.045, 0.020), 0.020, "floss", var=_n("n", 0, 1), **low)
    T("swabs", bat, (0.090, 0.070, 0.050), 0.040, "swabs", aim="any"); T("cotton_pads", bat, (0.070, 0.190, 0.065), 0.050, "pads", aim="any"); T("soap_box", bat, (0.095, 0.060, 0.060), 0.235, "soap_box", var=_n("n", 0, 1), bears=True, spread=25); T("hair_pins", bat, (0.080, 0.090, 0.003), 0.004, "pins", aim="any", tilt=5); T("elastics", bat, (0.090, 0.080, 0.006), 0.004, "elastics", aim="any", tilt=5); T("nail_clipper", bat, (0.020, 0.060, 0.012), 0.020, "clipper", **low); T("tweezers", bat, (0.012, 0.095, 0.008), 0.012, "tweezers", var=_n("n", 0, 1), **low); T("hair_dryer", bat, (0.200, 0.240, 0.090), 0.520, "dryer", aim="any"); T("lens_case", bat, (0.065, 0.032, 0.016), 0.010, "lens_case", **low)
    T("comb", bat, (0.041, 0.179, 0.005), 0.014, "comb", var=_n("n", 0, 1), aim="any", tilt=5); T("lotion", bat, (0.068, 0.056, 0.190), 0.26, "lotion", var=_n("n", 0, 1, 2), foot=(0.060, 0.038), spread=30)
    T("mascara", mak, (0.016, 0.120, 0.016), 0.022, "mascara", var=_n("n", 0, 1, 2), aim="any"); T("lipstick", mak, (0.020, 0.075, 0.020), 0.022, "lipstick", var=_n("n", 0, 1, 2), aim="any"); T("makeup_brush", mak, (0.022, 0.160, 0.014), 0.008, "brush", var=_n("n", 0, 1, 2), aim="any"); T("powder_brush", mak, (0.045, 0.150, 0.040), 0.030, "powder_brush", aim="any"); T("nail_polish", mak, (0.030, 0.075), 0.040, "polish", var=_n("n", 0, 1, 2), aim="any"); T("blush", mak, (0.065, 0.065, 0.015), 0.040, "blush", var=[({"open": False}, None), ({"open": True}, None)], aim="any", spread=40)
    T("concealer", mak, (0.015, 0.090, 0.015), 0.015, "concealer", var=_n("n", 0, 1), aim="any"); T("hand_mirror", mak, (0.120, 0.240, 0.015), 0.190, "mirror", aim="any"); T("makeup_pouch", mak, (0.200, 0.120, 0.060), 0.140, "pouch", aim="any"); T("eyeshadow", mak, (0.120, 0.090, 0.012), 0.080, "shadows", spread=25)
    # play
    T("pawn", res, (0.030, 0.051), 0.022, "pawn", aim="any"); T("dart", res, (0.070, 0.0137, 0.0137), 0.0013, "dart", var=[({"colour": "blue"}, None), ({"colour": "green"}, None)], aim="any", seeds=1); T("bouncy", "small/balls", (0.028, 0.028), 0.0115, "bouncy", var=_n("color", 0, 1, 2), foot=0.003, aim="any"); T("pingpong", "small/balls", (0.040, 0.040), 0.0027, "pingpong", foot=0.003, aim="any")
    T("track", fam, (0.140, 0.060, 0.012), 0.040, "track", many=True, seeds=3, aim="any", bears=True); T("track_straight", fam, (0.040, 0.144, 0.012), 0.040, "track", p={"shape": "straight"}, many=True, seeds=3, aim="any", bears=True); T("wagon", fam, (0.034, 0.078, 0.040), 0.052, "wagon", aim="any", seeds=1); T("train_engine", "small/family_play", (0.040, 0.095, 0.060), 0.080, "engine", aim="any", seeds=1); T("bricks_stuck", "small/family_play", (0.050, 0.040, 0.035), 0.010, "stuck", p={"n": 3}, aim="any", seeds=6)
    dn = lambda **q: [({"kind": n, "skin": s, **q}, None) for n, s in (("trex", 0), ("tricer", 1), ("sauro", 2), ("stego", 0), ("trex", 2), ("stego", 1))]; T("dino", "kids/figures", (0.050, 0.110, 0.070), 0.030, var=dn(), aim="any", seeds=1); T("dino_down", "kids/figures", (0.090, 0.110, 0.045), 0.030, var=dn(side=True), aim="any", seeds=1)
    T("block", "kids/blocks", (0.045, 0.045, 0.045), 0.045, var=[({"kind": "cube"}, None), ({"kind": "plank"}, None), ({"kind": "brick", "paint": "pblue"}, None), ({"kind": "arch", "paint": "pred"}, None), ({"kind": "roof", "paint": "pgreen"}, None), ({"kind": "half", "paint": "pyellow"}, None), ({"kind": "pillar"}, None), ({"kind": "pillar", "side": True, "paint": "porange"}, None), ({"kind": "brick"}, None)], many=True, aim="any", seeds=4)
    toy = "kids/toybits"; T("snail_shell", toy, (0.030, 0.026, 0.018), 0.004, "snail", aim="any"); T("stone", toy, (0.055, 0.040, 0.018), 0.060, "stone", var=_n("n", 0, 1), **low); T("stick", toy, (0.240, 0.050, 0.014), 0.012, "stick", aim="any"); T("spinning_top", toy, (0.040, 0.050, 0.040), 0.025, "top", aim="any"); T("yoyo", toy, (0.080, 0.080, 0.035), 0.055, "yoyo", aim="any"); T("feather", toy, (0.110, 0.030, 0.008), 0.0005, "feather", aim="any", tilt=5)
    T("kid_book", "kids/book_kid", (0.215, 0.270, 0.012), 0.35, p={"pose": "flat"}, var=[({"title": f"plain{n}"}, None) for n in range(14)], bears=True, tilt=12, over=0.03, aim="page", spread=17, seeds=1); T("kid_book_up", "kids/book_kid", (0.012, 0.215, 0.270), 0.35, p={"pose": "stand"}, var=[({"title": f"plain{n}"}, None) for n in range(14)], aim=0, spread=0.7, seeds=1); T("story_book", "kids/book_kid", (0.230, 0.230, 0.010), 0.40, p={"pose": "flat"}, var=[({"title": n}, None) for n in ("machines", "pelican", "moon", "sticky", "atlas", "trains")], bears=True, tilt=12, over=0.03, aim="page", spread=17, seeds=1)
    T("stickers", "kids/paper_kid", (0.110, 0.150, 0.006), 0.004, "sheet", p={"cell": "stickers"}, tilt=5, aim="any"); T("snip", "kids/paper_kid", (0.040, 0.030, 0.002), 0.0001, "snip", seeds=9, many=True, **tiny); T("broken_crayon", "small/kd_bits", (0.050, 0.060, 0.010), 0.005, "broken_crayon", aim="any")
    T("bracelet", "decor/nora_things", (0.075, 0.070, 0.006), 0.004, "bracelet", var=_n("n", 0, 1, 2, 3), aim="any", tilt=5, seeds=1); T("kid_sock", "small/family_soft", (0.090, 0.170, 0.030), 0.018, "sock", aim="any", seeds=3); T("flip_flop", "small/kd_bits", (0.095, 0.250, 0.060), 0.110, "flip_flop", aim="any")
    # kitchen
    kx = "kitchenware/kitchen_extras"; T("cookie_cutter", kx, (0.080, 0.080, 0.025), 0.020, "cookie_cutter", var=_n("n", 0, 1, 2, 3), aim="any", seeds=1); T("kernel", kx, (0.0084, 0.0068, 0.005), 0.00016, "goods", p={"what": "kernel"}, many=True, seeds=4, **tiny); T("almond", kx, (0.023, 0.013, 0.008), 0.0012, "goods", p={"what": "almond"}, many=True, seeds=4, aim="any"); T("magnifier", "small/kd_bits", (0.080, 0.190, 0.018), 0.090, "magnifier", aim="any"); T("coffee_bag", "small/kd_bits", (0.220, 0.150, 0.050), 0.010, "muffin_bag", aim="any")
    ut, wr = "small/inside_utensils", "small/inside_wraps"; T("bottle_opener", ut, (0.040, 0.120, 0.012), 0.040, "bottle_opener", **low); T("corkscrew", ut, (0.060, 0.120, 0.025), 0.080, "corkscrew", aim="any"); T("chopsticks", ut, (0.030, 0.230, 0.008), 0.012, "chopsticks", aim="any"); T("teabag", wr, (0.065, 0.075, 0.005), 0.003, "teabag", var=_n("n", 0, 1), tilt=5, aim="any"); T("sauce_packet", wr, (0.035, 0.054, 0.006), 0.010, "sauce", var=_n("n", 0, 1), tilt=5, aim="any"); T("napkins", wr, (0.165, 0.165, 0.020), 0.040, "napkins", var=_n("n", 0, 1, 2), aim="any", bears=True, over=0.01)
    # workbench
    gb = "garage/bench_things"; T("screw_jar", gb, (0.075, 0.110), 0.35, "jar", var=[({"note": "j_8"}, None), ({"note": "j_washers", "fill": 0.35}, None), ({"note": "j_what", "fill": 0.8}, None), ({"note": "j_brass", "fill": 0.2}, None)], spread=60, com=0.35); T("wood_glue", gb, (0.062, 0.040, 0.180), 0.210, "glue_bottle", spread=35, com=0.35); T("wood_scrap", gb, (0.210, 0.089, 0.038), 0.300, "scrap", var=_n("n", 0, 1, 2, 3, 4), bears=True, many=True, seeds=1, **low); T("doll_cup", gb, (0.052, 0.045, 0.040), 0.021, "teacup", aim="any")
    # cloth, floor, hooks
    T("towel", "small/family_soft", (0.345, 0.235, 0.040), 0.300, "towel", var=[({"fabric": "blue"}, None), ({"fabric": "sand"}, None)], bears=True, over=0.02, aim=0, spread=7, seeds=3); T("washcloth", "small/inside_linen", (0.156, 0.150, 0.021), 0.045, bears=True, aim="any", p={"kind": "washcloth"}, var=_n("n", 0, 1, 2), seeds=1) if exists("small/inside_linen") and _has("small/inside_linen", '"washcloth"') else None
    T("jacket_hang", "small/family_jacket", (0.42, 0.16, 0.80), 0.7, p={"over": None}, hang=True, seeds=1); T("dumbbell", res, (0.236, 0.100, 0.087), 4.54, "dumbbell", foot=(0.23, 0.048), aim="any")
    # paper with a story: known by name, in no recipe
    for n, kg in (("tax", 0.005), ("bridge", 0.012), ("vet", 0.005), ("otters", 0.003), ("seeds", 0.09), ("coupon", 0.004), ("gutter", 0.004), ("colloway", 0.012), ("camp_env", 0.006), ("week", 0.004), ("photo_snow", 0.004), ("photo_beach", 0.004)): T("fam_" + n, "small/kd_paper", (0.216, 0.279, 0.005), kg, n, bears=n != "camp_env", tilt=5.5, aim="page", seeds=1)
    T("money_jar", "decor/nora_things", (0.090, 0.140), 0.45, "jar", spread=30, seeds=1); T("order_book", "decor/nora_things", (0.150, 0.210, 0.015), 0.15, "order_book", bears=True, tilt=4, aim="page", seeds=1); T("trophy", toy, (0.091, 0.061, 0.118), 0.06, "trophy", spread=25, seeds=1); T("bug_jar", "small/kd_bits", (0.075, 0.110), 0.20, "bug_jar", spread=30, seeds=1)
_more()

# ------------------------------------------------------------------ surfaces
class Board:
    """One horizontal support: poly in plan at height z. closed: walls as half planes (nx, ny, d): nothing may pass n.p = d. top: free height above it."""
    def __init__(b, poly, z=0.0, closed=(), top=None, name="", inset=()):
        b.poly, b.z, b.closed, b.top, b.name = poly, z, list(closed), top, name; b.x0, b.x1, b.y0, b.y1 = min(p[0] for p in poly), max(p[0] for p in poly), min(p[1] for p in poly), max(p[1] for p in poly); b.open = []
        for i in range(len(poly)):
            (ax, ay), (bx, by) = poly[i - 1], poly[i]; L = math.hypot(bx - ax, by - ay); n = ((by - ay) / L, (ax - bx) / L); d = n[0] * ax + n[1] * ay
            if not any(abs(n[0] - c[0]) + abs(n[1] - c[1]) < 1e-6 and c[2] < d + 0.004 for c in b.closed): b.open.append((n[0], n[1], d))

class Block:
    """Something that stands there already."""
    def __init__(q, solids, name="", bears=None):
        q.name = q.tag = name; q.solids = solids; q.c = (solids[0].c[0], solids[0].c[1]); q.line = _hull([p for s in solids for p in s.plan()]); q.rad = max(math.hypot(x - q.c[0], y - q.c[1]) for x, y in q.line); q.top = bears; q.board = None; q.yaw = 0.0; q.h = max(s.z1 for s in solids)
        q.item = None; q.loads = []; q.on = []; q.kg = 1e3; q.contact = q.line; q.inside = None; q.group = 0; q.at = (q.c[0], q.c[1], min(s.z0 for s in solids)); q.fixed = True; q.lean = None

def disc(x, y, r, h=0.5, z=0.0, name="", bears=False):
    """taken= entry: a round thing, r = the radius other things have to keep off (z, h relative to the surface)."""
    return ("c", x, y, r, h, z, name, bears)
def block(x, y, w, d, h=0.5, rot=0.0, z=0.0, name="", bears=False):
    """taken= entry: a box. bears=True: things may be put on it."""
    return ("b", x, y, w, d, h, rot, z, name, bears)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

class Surface:
    """boards and pegs in one frame. at / rot (degrees about +Z) / on place that frame: in the world, or in the frame of the instance `on`."""
    def __init__(s, boards, at=(0, 0, 0), rot=0.0, on=None, pegs=(), keep=(), users=None, taken=(), zone=None):
        s.boards, s.at, s.rot, s.on, s.pegs, s.keep, s.taken, s.kind = list(boards), at, rot, on, list(pegs), list(keep), list(taken), zone or "table"; s.turn = None; s.done, s.inner = [], {}; b = s.boards[0]; s.users = users or [((b.x0 + b.x1) / 2, b.y0 - 0.40)]
    def world(s, at, rot):
        a = rad(s.rot); c, q = math.cos(a), math.sin(a); return (s.at[0] + at[0] * c - at[1] * q, s.at[1] + at[0] * q + at[1] * c, s.at[2] + at[2]), (rot[0], rot[1], rot[2] + s.rot)

def _walls(w, d, back=None, left=None, right=None, front=None):
    out = []
    for n, v, half in (((0.0, 1.0), back, d / 2), ((-1.0, 0.0), left, w / 2), ((1.0, 0.0), right, w / 2), ((0.0, -1.0), front, d / 2)):
        if v is not None: out.append((n[0], n[1], half + v))
    return out

def table(w, d, z=0.0, gap=0.0, wall=True, left=None, right=None, **k):
    """Rectangle, middle at 0. wall=True: a wall `gap` behind the back edge. left / right = distance of a side wall or cupboard."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, gap if wall else None, left, right))], **k)
def disc_table(r, z=0.0, **k): return Surface([Board(_ring(r, 40), z)], **k)
def shelf(w, d, h, z=0.0, **k):
    """Board between two sides, back wall, h = free height."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, 0.0, 0.0, 0.0), h)], zone="shelf", **k)
def shelves(w, d, levels, **k):
    """levels: [(z, free height), ...] from below, one board each; I(..., board=1) picks one."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, 0.0, 0.0, 0.0), h, str(i)) for i, (z, h) in enumerate(levels)], zone="shelf", **k)
def drawer(w, d, h, z=0.0, **k):
    """Inside of a drawer: four walls, h = up to where things may stand."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, 0.0, 0.0, 0.0, 0.0), h)], zone="drawer", **k)
def floor(w, d, z=0.0, left=None, right=None, wall=True, **k):
    """Floor along a wall (+Y), w long, d deep. Give the face of the baseboard as the wall, that is where shoes stop."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, 0.0 if wall else None, left, right))], zone="floor", **k)
def corner(w, d, side="right", z=0.0, **k):
    """Room corner at the back right (or left)."""
    return Surface([Board(_rect(w, d), z, _walls(w, d, 0.0, 0.0 if side == "left" else None, 0.0 if side == "right" else None))], zone="corner", **k)
def rail(pegs, w=1.2, **k):
    """Hooks on a wall (the plane y = 0). pegs: [(x, y, z) of the lowest point where a loop rests, ...]. hook_rail of living/furniture_small: (x, -0.066, 0.0215 above its middle)."""
    return Surface([Board(_rect(w, 0.6, 0, -0.3), -9.0, [(0.0, 1.0, 0.0)])], pegs=pegs, zone="rail", **k)
def steps(w, n=4, run=0.267, rise=0.179, nose=0.028, side="right", lane=0.62, **k):
    """The lowest n treads: origin on the floor, middle of the first riser, +Y = up the stairs. Things stand on `side`, `lane` metres beside them stay free to walk. Board i = tread i with its nose, a back wall = the next riser. x of a recipe: 0..1 = the side where things stand."""
    t = [Board(_rect(w, run + nose, 0, (i + 0.5) * run - nose / 2), (i + 1) * rise, [(0.0, 1.0, (i + 1) * run)] + [(1.0, 0.0, w / 2), (-1.0, 0.0, w / 2)], None, str(i)) for i in range(n)]; a, b = (-w / 2, -w / 2 + lane) if side == "right" else (w / 2 - lane, w / 2); s = Surface(t, keep=[rect(a, -0.1, b, n * run)], zone="steps", **k); s.users = [(0.0, -0.8)]; s.turn = 1 if side == "right" else -1; return s

# ------------------------------------------------------------------ one placement
class Put:
    __slots__ = ("name", "tag", "asset", "params", "seed", "scale", "open", "at", "rot", "yaw", "item", "who", "solids", "foot", "line", "c", "rad", "kg", "top", "contact", "on", "loads", "inside", "board", "lean", "hang", "group", "h", "fixed", "axes", "parallel", "tilt", "old")
    def __repr__(p): return f"<{p.tag} at {tuple(round(v, 4) for v in p.at)} rot {tuple(round(v, 2) for v in p.rot)}>"

def I(thing, how="at", p=1.0, n=1, of=None, **more):
    """One line of a recipe. thing: a name of KINDS, "a|b|c" = one of them. p: how often it is there. n or (from, to): how many. of: name of the thing it follows ("a|b" = the first that is there).
    who: mark, jess, nora, theo. x, y: a number (about there) or (from, to) in -1..1. aim: "user" (faces who sits there), "page", "any", "along", "pen", "wall" or degrees; spread: degrees. More options stand at the verbs."""
    return {"thing": thing, "how": how, "p": p, "n": n, "of": of, **more}

class Arr:
    """An arrangement: a surface and what lies on it."""
    def __init__(a, surface, seed=0, name="", flip=False, density=1.0, skip=(), seen=None):
        a.seen = {} if seen is None else seen
        a.s, a.seed, a.name, a.m, a.density, a.skip = surface, seed, name, surface.turn or (-1 if flip else 1), density, set(skip); a.puts, a.left, a.used, a.count, a.pegs, a.inner, a.where, a.group, a.keep = [], [], {}, {}, set(), {}, {}, 0, list(surface.keep)
        b = surface.boards[0]; up = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
        for t in surface.taken:
            if t[0] == "c": _, x, y, r, h, z, nm, bears = t; so = Solid((x, y, b.z + z + h / 2), up, (r, r, h / 2), r); pl = _ring(r * 0.95, 14, x, y)
            else: _, x, y, w, d, h, rot, z, nm, bears = t; so = Solid((x, y, b.z + z + h / 2), _axes(0, 0, rot), (w / 2, d / 2, h / 2)); pl = _rect(w * 0.98, d * 0.98, x, y, rot)
            q = Block([so], nm, (pl, (b.z + z + h, 0.0, 0.0)) if bears else None); q.board = b; q.yaw = 0.0 if t[0] == "c" else t[6]; a.puts.append(q); a.where.setdefault(b, []).append((*q.c, q.rad, q))
        old = {id(q): copy.copy(q) for q in surface.done}; a.inner = dict(surface.inner)                          # what an earlier dress() put here: copies, because loads grow while we try
        for q in old.values():
            q.loads = list(q.loads); q.on = [old.get(id(t), t) for t in q.on]; q.inside = old.get(id(q.inside), q.inside); q.old = True; a.puts.append(q); a.where.setdefault(q.board, []).append((*q.c, q.rad, q)); a.count[q.name] = a.count.get(q.name, 0) + 1
            a.used.setdefault(q.asset, set()).add((json.dumps(q.params, sort_keys=True), q.seed))
            if q.lean and q.lean[0] == "hook": a.pegs.add(q.lean[1])
    def rng(a, *key): return random.Random(f"{a.seed}|{a.name}|{key}")
    def __getitem__(a, name):
        for q in a.puts:
            if q.tag == name: return q
        for q in a.puts:
            if q.name == name: return q
        raise KeyError(name)
    def find(a, names):
        """The last thing with one of the names "a|b" (first name first), or None."""
        for n in (names or "").split("|"):
            for q in reversed(a.puts):
                if n and n in (q.name, q.tag): return q
        return None
    @property
    def things(a): return [p for p in a.puts if isinstance(p, Put) and not p.old]

    # .............................................................. taking a thing in the hand
    def take(a, sp, rng, name=None, flat=False):
        """An item for this line. flat: something will lie on it, so rather a look whose corners do not stand up."""
        names = [n for n in (name or sp["thing"]).split("|") if n in KINDS and exists(KINDS[n].asset)]
        if not names: return None
        k = KINDS[rng.choice(names)]; looks = list(range(len(k.var))) if sp.get("look") is None else [sp["look"] % len(k.var)]; rng.shuffle(looks); s0 = rng.randrange(k.seeds); used = a.used.setdefault(k.asset, set())
        seen = a.seen.setdefault(k.asset, set()); ok = []
        for s in range(k.seeds):                                       # another look first, then another seed: never the same thing twice in here, and if it can be not twice in the room
            for i in looks:
                key = (json.dumps({**k.p, **k.var[i][0]}, sort_keys=True), (s0 + s) % k.seeds)
                if key not in used and (s or not any(u[0] == key[0] for u in used)): ok.append((flat and k.shape(i, key[1]).ear > 0.0015, key in seen, len(ok), key, i))
        if ok: _, _, _, key, i = min(ok); used.add(key); seen.add(key); return Item(k, i, key[1])
        return Item(k, looks[0], s0) if k.many or sp.get("again") else None

    def yaw(a, it, x, y, rng, sp):
        """The angle people leave it at: pages turned a little to the writing hand, screens towards the eyes, pens along the forearm. Never exactly straight."""
        k = it.k; aim, spread = sp.get("aim", k.aim), sp.get("spread", k.spread); hand, neat = WHO[sp.get("who", "")]; f = 1.5 - neat
        if aim == "any": return rng.uniform(0, 360)
        if aim in ("user", "page"):
            u = min(a.s.users, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2); base = (0.75 if len(a.s.users) == 1 and aim == "user" else 0.6 if aim == "page" else 1.0) * deg(math.atan2(u[0] - x, y - u[1])) if abs(u[0] - x) + abs(y - u[1]) > 0.02 else 0.0; base += hand * 6 if aim == "page" else 0
        elif aim == "pen": base = -35 if hand > 0 else 215
        elif aim == "along": base = rng.choice((0, 180))
        elif aim == "shoe": base = 180 if rng.random() < neat else rng.choice((0, 0, 180, 90, 250))        # toes to the wall when somebody was careful
        else: base = float(aim) if aim != "wall" else 0.0
        for _ in range(20):
            v = rng.gauss(0, spread * f); v = max(-2.4 * spread * f, min(2.4 * spread * f, v))
            if abs(v) > 0.45 or spread < 0.8: break
        return base + v

    # .............................................................. physics of one thing
    def make(a, it, o, rot, b, sp=None, **more):
        """A Put with its solids: o = where the origin (the underside) is, rot = (x, y, z) degrees."""
        p = Put(); k, s = it.k, it.s; X, Y, Z = _axes(*rot); w = lambda x, y, z: (o[0] + x * X[0] + y * Y[0] + z * Z[0], o[1] + x * X[1] + y * Y[1] + z * Z[1], o[2] + AIR + x * X[2] + y * Y[2] + z * Z[2])
        so = []
        for q in s.parts:
            if q[0] == "c": _, x, y, r, z0, z1 = q; so.append(Solid(w(x, y, (z0 + z1) / 2), (X, Y, Z), (r, r, (z1 - z0) / 2), r))
            else:
                _, x, y, wi, d, z0, z1, yw = q; ax = (X, Y, Z)
                if yw: c, n = math.cos(rad(yw)), math.sin(rad(yw)); ax = (tuple(c * X[i] + n * Y[i] for i in (0, 1, 2)), tuple(c * Y[i] - n * X[i] for i in (0, 1, 2)), Z)
                so.append(Solid(w(x, y, (z0 + z1) / 2), ax, (wi / 2, d / 2, (z1 - z0) / 2)))
        p.solids = so; p.name = it.name; p.tag = None; p.asset = k.asset; p.params = it.params; p.seed = it.seed; p.scale = k.scale; p.open = k.open; g = AIR - s.lift; p.at = (o[0] - g * Z[0], o[1] - g * Z[1], o[2] + AIR - g * Z[2]); p.rot = rot; p.yaw = rot[2]; p.item = it; p.who = (sp or {}).get("who", ""); p.kg = s.kg; p.board = b; p.axes = (X, Y, Z)
        c = w(*s.com); p.c = (c[0], c[1]); p.rad = s.rad; p.foot = [w(x, y, 0)[:2] for x, y in s.foot]; p.line = _hull([w(x, y, 0)[:2] for x, y in s.line]) if rot[0] == rot[1] == 0 else _hull([q[:2] for t in so for q in (t.corners())]); p.h = max(t.z1 for t in so); p.on, p.loads, p.contact, p.inside, p.lean, p.hang, p.group, p.top, p.fixed, p.parallel, p.tilt = [], [], None, None, None, None, a.group, None, False, False, 0.0; p.old = False
        if rot[0] or rot[1]: p.rad = max(math.hypot(x - p.c[0], y - p.c[1]) for x, y in p.line)
        if s.top:
            P = [w(x, y, s.bed) for x, y in s.top]; n = Z; m = w(s.com[0], s.com[1], s.bed); p.top = ([q[:2] for q in P], (m[2] + (n[0] * m[0] + n[1] * m[1]) / n[2], -n[0] / n[2], -n[1] / n[2])) if n[2] > 0.5 else None
        for key, v in more.items(): setattr(p, key, v)
        return p

    def fits(a, p, gap=APART, keep=True, near=(), skip=()):
        """No wall, no lid, no hand space, no other thing in the way. near: things it may touch."""
        b = p.board
        for nx, ny, d in b.closed:
            if any(s.reach(nx, ny) > d - 0.0002 for s in p.solids): return False
        if b.top is not None and p.h > b.z + b.top: return False
        if keep and a.keep and any(_area(_clip(p.line, k)) > 2e-5 for k in a.keep): return False
        for q in a.puts:
            if q in skip: continue
            if math.hypot(q.c[0] - p.c[0], q.c[1] - p.c[1]) > q.rad + p.rad + gap: continue
            g = 0.0 if q in near else gap
            for s in p.solids:
                for t in q.solids:
                    if hits(s, t, g): return False
        return True

    def burden(a, on, kg, done):
        """Puts kg on the things `on` = [(thing, (x, y)), ...] in equal parts, and through them on what is below. done: list of the load lists that grew."""
        for q, (x, y) in on:
            if not q.fixed: q.loads.append((kg / len(on), x, y)); done.append(q.loads); a.burden([(t, (x, y)) for t in q.on], kg / len(on), done)
        return done

    def steady(a, q):
        """Is the common centre of mass of q and its load still above what carries q (and so on down)?"""
        if q.fixed: return True
        M = q.kg + sum(l[0] for l in q.loads); x, y = (q.kg * q.c[0] + sum(l[0] * l[1] for l in q.loads)) / M, (q.kg * q.c[1] + sum(l[0] * l[2] for l in q.loads)) / M; return bool(q.contact) and _depth(q.contact, x, y) > 0.0015 and all(a.steady(t) for t in q.on)

    def settle(a, it, x, y, yaw, b, may=None, inside=None, gap=APART, keep=True, over=None, sp=None):
        """Lets a thing down at (x, y, yaw) on board b: a Put at rest, or None. may: the things it may lie on (True = every flat one)."""
        s, k = it.s, it.k; cs, sn = math.cos(rad(yaw)), math.sin(rad(yaw)); foot = [(x + u * cs - v * sn, y + u * sn + v * cs) for u, v in s.foot]; cx, cy = x + s.com[0] * cs - s.com[1] * sn, y + s.com[0] * sn + s.com[1] * cs; below = []
        m = s.rad; near = [q for u, v, r, q in a.where.get(b, ()) if (u - cx) * (u - cx) + (v - cy) * (v - cy) < (r + m) * (r + m) and q is not inside]
        if near and _blocked(near, s.low, x, y, cs, sn, max([b.z] + [q.h for q in near if q.top is not None] if may is not None else [b.z])): return None                # the quick no: most tries end here
        for q in near:
            if q.top is None: continue
            Q = _clip(foot, q.top[0])
            if len(Q) > 2 and _area(Q) > 1e-6:
                if may is None or (may is not True and q not in may): return None
                below.append((q, Q))
        lim = k.over if over is None else over; out = max((nx * u + ny * v - d for nx, ny, d in b.open for u, v in foot), default=-1.0)
        if out > lim and not below: return None
        if out > max(lim, 0.0): return None
        for nx, ny, d in b.closed:
            if any(nx * u + ny * v > d for u, v in foot): return None
        F = foot if out <= 0 else _clip(foot, b.poly)
        if not below:
            if len(F) < 3: return None
            c, p, q_, con = b.z, 0.0, 0.0, F; hull = F
        else:
            pts = [(u, v, b.z) for u, v in F] + [(u, v, t[0] + t[1] * u + t[2] * v) for q, Q in below for t in (q.top[1],) for u, v in Q]; r = _rest(pts, cx, cy)
            if r is None: return None
            c, p, q_, con = r; hull = _hull([(t[0], t[1]) for t in con])
        tl = math.hypot(p, q_)
        if tl > math.tan(rad(k.tilt)): return None
        if tl > 0.02:                                                     # a tilted thing covers less ground: once more with the true edges
            X, Y, _z = _axes(*_tilt(p, q_, cs, sn), yaw); foot = [(x + u * X[0] + v * Y[0], y + u * X[1] + v * Y[1]) for u, v in s.foot]; F = foot if out <= 0 else _clip(foot, b.poly); below = [(q, Q) for q, Q in ((q, _clip(foot, q.top[0])) for q, _ in below) if len(Q) > 2]
            r = _rest([(u, v, b.z) for u, v in F] + [(u, v, t[0] + t[1] * u + t[2] * v) for q, Q in below for t in (q.top[1],) for u, v in Q], cx, cy)
            if r is None: return None
            c, p, q_, con = r; hull = _hull([(t[0], t[1]) for t in con]); tl = math.hypot(p, q_)
        if tl < 2e-5: c, p, q_ = c + p * cx + q_ * cy, 0.0, 0.0
        if (F is not foot or below) and _depth(hull, cx, cy) < s.margin: return None
        if below and k.tilt < 1 and _area(hull) < 0.82 * _area(foot): return None
        rx, ry = _tilt(p, q_, cs, sn) if p or q_ else (0.0, 0.0)
        P = a.make(it, (x, y, c + p * x + q_ * y), (rx, ry, yaw), b, sp, contact=hull, inside=inside, tilt=deg(math.atan(tl))); on = []
        for q, Q in below:
            t = q.top[1]; T = [(u, v) for u, v in Q if c + p * u + q_ * v - (t[0] + t[1] * u + t[2] * v) < 3e-5]
            if T: on.append((q, _centre(T)))
        if (p or q_) and any(t[2] < b.z + AIR - 1.5e-4 and _depth(b.poly, t[0], t[1]) > 0 for u in P.solids if u.z0 < b.z + AIR - 1.5e-4 for t in u.far(0, 0, -1)): return None                # tilted, and a part that is wider than the foot would dip into the table
        touch = [q for q, _ in on]
        if not a.fits(P, gap, keep, [q for q, _ in below], (inside,) if inside else ()): return None
        if on:                                                            # would the things below tip? try it, then take the weight off again
            done = a.burden(on, s.kg, []); ok = all(a.steady(q) for q, _ in on)
            for l in done: l.pop()
            if not ok: return None
        P.on = touch; P.hang = [m for _, m in on]; return P

    def add(a, p, sp=None):
        a.burden(list(zip(p.on, p.hang or [])), p.kg, []); p.hang = None; n = a.count.get(p.name, 0) + 1; a.count[p.name] = n; p.tag = (sp or {}).get("id") or (p.name if n == 1 else f"{p.name}_{n}")
        if any(q.tag == p.tag for q in a.puts): p.tag = f"{p.name}_{n}"
        a.puts.append(p); a.where.setdefault(p.board, []).append((*p.c, p.rad, p)); return p

    def dull(a, p, soft=True):
        """Looks arranged: the same angle as a neighbour, or three things in a row with equal gaps. soft=False: only the exact same angle."""
        if not p.item.s.round and not p.parallel and any(q.board is p.board and not (q.fixed or q.lean or q.parallel or q.item.s.round) and abs((p.yaw - q.yaw + 45) % 90 - 45) < 0.06 for q in a.puts): return True
        if not soft: return False
        near = [q for q in a.puts[-9:] if q.board is p.board and not q.fixed and not q.lean and math.hypot(q.c[0] - p.c[0], q.c[1] - p.c[1]) < 0.45]
        if not p.item.s.round and not p.parallel:
            for q in near:
                if not q.item.s.round and not q.parallel and abs((p.yaw - q.yaw + 45) % 90 - 45) < 0.8: return True
        for i, q in enumerate(near):
            for r in near[:i]:
                P = sorted((p.c, q.c, r.c)) if abs(p.c[0] - q.c[0]) + abs(p.c[0] - r.c[0]) > abs(p.c[1] - q.c[1]) + abs(p.c[1] - r.c[1]) else sorted((p.c, q.c, r.c), key=lambda t: t[1]); u, v = math.dist(P[0], P[1]), math.dist(P[1], P[2]); L = math.dist(P[0], P[2])
                if min(u, v) > 0.03 and u + v < L * 1.012 and abs(u - v) < 0.05 * L: return True
        return False

    # .............................................................. where
    def board(a, sp, rng):
        B_ = a.s.boards; i = sp.get("board")
        if i is None: return B_[0] if len(B_) == 1 else rng.choices(B_, [0.6 ** j for j in range(len(B_))])[0] if a.s.kind == "steps" else rng.choice(B_)
        return B_[(rng.choice(i) if isinstance(i, (tuple, list)) else i) % len(B_)]

    def spot(a, it, b, yaw, rng, sp, t):
        """x, y for a thing with this angle: how = back (pushed against the back edge), front, hand (where the hand drops it), at. t 0..1: how desperate the search is."""
        how = sp["how"]; c, s = math.cos(rad(yaw)), math.sin(rad(yaw)); L = it.s.line; X = [u * c - v * s for u, v in L]; Y = [u * s + v * c for u, v in L]; hand = WHO[sp.get("who", "")][0]
        def pick(r, wide):
            if not isinstance(r, (tuple, list)): r = (r - 0.10, r + 0.10)
            m, h = (r[0] + r[1]) / 2, (r[1] - r[0]) / 2; h = h * (1 + 1.2 * t) + wide * t; f = m + h * (rng.uniform(-1, 1) * 0.7 + rng.uniform(-1, 1) * 0.3); return max(-1.0, min(1.0, f))
        rx = sp.get("x", (0.12 * hand, 0.80 * hand) if how == "hand" else (-0.92, 0.92)); fx = pick(rx, 0.25) * (a.m if how != "hand" or "x" in sp else 1); o = min(it.k.over, 0.0) if it.k.over < 0 else 0.0
        def span(lo, hi, U, f): lo, hi = lo - min(U) - o, hi - max(U) + o; return (lo + hi) / 2 + f * (hi - lo) / 2 if hi > lo else (lo + hi) / 2
        x = span(b.x0, b.x1, X, fx)
        if how == "back" and "y" not in sp:
            lim = min([d for nx, ny, d in b.closed if ny > 0.9] + [b.y1]); return x, lim - max(Y) - 0.0012 - min(0.05, rng.lognormvariate(-4.9, 0.75)) - (rng.uniform(0, 0.10) * t if t > 0.5 else 0)
        ry = sp.get("y", (-0.95, -0.45) if how == "front" else (-0.80, 0.05) if how == "hand" else (-0.85, 0.85)); y = span(b.y0, b.y1, Y, pick(ry, 0.25)); lim = [d for nx, ny, d in b.closed if ny > 0.9]; return x, min(y, lim[0] - max(Y) - 0.0012) if lim else y

    def free(a, sp, rng, it=None, tries=44, **kw):
        """Puts one thing down somewhere its line allows; the first natural spot that works."""
        own = it is None; it = it or a.take(sp, rng)
        if it is None: a.left.append(sp["thing"] + ": no such asset, or every look of it is used"); return None
        flat = it.k.tilt >= 2 and not it.k.name.startswith("puzzle")
        for i in range(tries):
            t = i / tries; b = kw.get("b") or a.board(sp, rng); y0 = a.yaw(it, 0.0, 0.0, rng, sp); x, y = a.spot(it, b, y0, rng, sp, t)
            if it.k.aim in ("user", "page") and "aim" not in sp: y0 = a.yaw(it, x, y, rng, sp); x, y = a.spot(it, b, y0, rng, sp, t) if sp["how"] == "back" else (x, y)
            may = kw.get("may") or (True if flat and sp.get("over", rng.random() < 0.22 + 0.5 * t) else None); p = a.settle(it, x, y, y0, b, may, kw.get("inside"), keep=not sp.get("work"), sp=sp)
            if p and not a.dull(p, t < 0.9): return a.add(p, sp)
        rest = [q for q in sp["thing"].split("|") if q != it.name] if own else []
        if rest and len(rest) < sp["thing"].count("|") + 1: return a.free({**sp, "thing": "|".join(rest)}, rng, tries=tries, **kw)         # "a|b": where a is too big, b may fit
        a.left.append(it.name + ": no room"); return None

    # .............................................................. the verbs (sp = the line of the recipe, n = how many)
    def _v_at(a, sp, n, rng):
        for _ in range(n): a.group += 1; a.free(sp, rng)
    _v_back = _v_front = _v_hand = _v_at

    def _v_near(a, sp, n, rng):
        """Beside the thing `of`. side: right, left, front, back (as the user sees it; flip mirrors it), gap: usual distance in metres."""
        for _ in range(n):
            T = a.find(sp["of"])
            if T is None or T.board not in a.s.boards: a.free({**sp, "how": "at"}, rng); continue
            it = a.take(sp, rng)
            if it is None: a.left.append(sp["thing"] + ": used up"); continue
            sd = sp.get("side"); sd = rng.choice(sd.split("|")) if sd else None; base = {"right": 0.0, "back": 90.0, "left": 180.0, "front": 270.0}.get(sd); g0 = sp.get("gap", 0.020); done = False; base = 180 - base if base is not None and a.m < 0 else base
            for i in range(48):
                t = i / 48; phi = rad(rng.gauss(base, 24 + 60 * t) if base is not None else rng.uniform(0, 360)); ux, uy = math.cos(phi), math.sin(phi); yw = a.yaw(it, T.c[0] + ux * 0.1, T.c[1] + uy * 0.1, rng, sp); c, s = math.cos(rad(yw)), math.sin(rad(yw)); far = 2.5; ox, oy = T.c[0] + ux * far, T.c[1] + uy * far
                d = _slide([(ox + u * c - v * s, oy + u * s + v * c) for u, v in it.s.line], T.line, -ux, -uy)
                if d == INF: continue
                m = far - d + min(0.14, g0 * rng.lognormvariate(0, 0.65)) + 0.0021 + 0.05 * t; p = a.settle(it, T.c[0] + ux * m, T.c[1] + uy * m, yw, T.board, True if it.k.tilt > 3 and rng.random() < 0.25 + 0.6 * t else None, keep=not sp.get("work"), sp=sp)
                if p and not a.dull(p, t < 0.8): p.group = T.group; a.add(p, sp); done = True; break
            if not done: a.free({**sp, "how": "at"}, rng, it, 24)

    def _v_on(a, sp, n, rng, flat=False):
        """On top of `of`, never in its middle. slip=0.3: three of ten slide off its edge and lean on it."""
        for _ in range(n):
            T = a.find(sp["of"]); it = a.take(sp, rng, None, flat) if T and T.top else None
            if not it: a.free({**sp, "how": "at"}, rng) if T is None or not T.top else a.left.append(sp["thing"] + ": used up"); continue
            P = T.top[0]; cx, cy = _centre(P); done = False; slip = rng.random() < sp.get("slip", 0.0)
            for i in range(40):
                j = rng.randrange(len(P)); (ax, ay), (bx, by) = P[j - 1], P[j]; e = rng.random(); f = rng.uniform(0.95, 1.45) if slip and i < 28 else min(0.95, abs(rng.gauss(0.18, 0.24))); x, y = cx + (ax + (bx - ax) * e - cx) * f, cy + (ay + (by - ay) * e - cy) * f; yw = a.yaw(it, x, y, rng, sp) if it.k.aim in ("any", "pen") or "aim" in sp or rng.random() < 0.3 else T.yaw + rng.gauss(0, 9)
                p = a.settle(it, x, y, yw, T.board, True, keep=False, over=0.05 if it.k.tilt > 3 else None, sp=sp)
                if p and T in p.on: p.group = T.group; p.parallel = True; a.add(p, sp); done = True; break
            if not done: a.free({**sp, "how": "at"}, rng, it, 24)

    def _v_in(a, sp, n, rng):
        """Inside the thing `of` (dish, tray, basket, bowl)."""
        for _ in range(n):
            T = a.find(sp["of"]); inn = T.item.k.inner if T is not None and not T.fixed else None
            if not inn: a.free({**sp, "how": "at"}, rng); continue
            b = a.inner.get(T.tag)
            if b is None:
                kx, ky = T.item.k.at; c, s = math.cos(rad(T.yaw)), math.sin(rad(T.yaw)); poly = _ring(inn[0], 14, *T.c) if len(inn) == 2 else _rect(inn[0], inn[1], T.c[0], T.c[1], T.yaw); z = T.at[2] - T.item.s.lift + AIR + inn[-1]; e = []
                for i in range(len(poly)): (ax, ay), (bx, by) = poly[i - 1], poly[i]; L = math.hypot(bx - ax, by - ay); q = ((by - ay) / L, (ax - bx) / L); e.append((q[0], q[1], q[0] * ax + q[1] * ay))
                b = Board(poly, z, e, None, T.tag); a.inner[T.tag] = b
            a.group = T.group; a.free({**sp, "how": "at", "over": sp.get("over", True)}, rng, None, 40, b=b, inside=T, may=True)

    def _v_fan(a, sp, n, rng):
        """n papers in a loose fan: every next one turned a few degrees about a corner and pushed on. of: the first lies on that thing."""
        a.group += 1; first = None
        if sp["of"] and a.find(sp["of"]): m = len(a.puts); a._v_on({**sp, "slip": 0.0}, 1, rng, n > 1); first = a.puts[-1] if len(a.puts) > m else None
        else: first = a.free({**sp, "how": sp.get("at", "at")}, rng, a.take(sp, rng, None, n > 1))
        if first is None: return
        hand = WHO[sp.get("who", "")][0]; w = rng.choice((1, 1, -1)) * hand; last = first
        for i in range(n - 1):
            it = a.take(sp, rng, None, i < n - 2)
            if it is None: return
            for t in range(30):
                turn = w * rng.uniform(2.5, 15) + rng.gauss(0, 3); st = rng.uniform(0.012, 0.045); phi = rad(last.yaw + (0 if w > 0 else 180) + rng.gauss(-20, 30)); d = max(v for _, v in it.s.line) - max(v for _, v in last.item.s.line); x, y = last.at[0] + st * math.cos(phi) - 0.3 * d * math.sin(rad(last.yaw)), last.at[1] + st * math.sin(phi) + rng.gauss(0, 0.008); p = a.settle(it, x, y, last.yaw + turn, last.board, True, keep=False, over=0.045, sp=sp)
                if p and abs(turn) > 1.2 and not a.dull(p, False): p.group = a.group; a.add(p, sp); last = p; break
            else: a.free({**sp, "how": "at", "over": True}, rng, it, 20)

    def _v_stack(a, sp, n, rng):
        """Things lying on each other, the largest mostly below, none straight. at: where the first goes (back, at, ...). loose: usual offset in metres. of: on top of that thing. things: names from below to the top instead of n times the same."""
        a.group += 1; names = sp.get("things"); its = [a.take(sp, rng, q, True) for q in names] if names else [a.take(sp, rng, None, True) for _ in range(n)]; its = [i for i in its if i]; neat = WHO[sp.get("who", "")][1]; off = sp.get("loose", 0.006) * (1.7 - neat)
        if not its: a.left.append(sp["thing"] + ": used up"); return
        if not names: its.sort(key=lambda i: -i.s.size[0] * i.s.size[1] * rng.uniform(0.92, 1.08))
        T = a.find(sp["of"]) if sp["of"] else None
        if T is not None and T.top is not None: last = T
        else:
            last = None; w = {**sp, "how": sp.get("at", "at")}
            while its and last is None: last = a.free(w, rng, its.pop(0))
            if last is None and "|" in sp["thing"]: last = a.free(w, rng)
        if last is None: return
        for it in its:
            big = rng.random() < 0.16
            for t in range(26):
                q = 1 / (1 + t * 0.24); yw = last.yaw + (rng.choice((-1, 1)) * rng.uniform(14, 38) if big and t < 9 else rng.gauss(0, sp.get("turn", 4.2) * (1.6 - neat))) * q; s = off * (2.4 if big else 1) * q; sh = _centre(it.s.foot); lc = _centre(last.top[0]) if last.top else last.c; c, sn = math.cos(rad(yw)), math.sin(rad(yw)); x, y = lc[0] + rng.gauss(0, s) - sh[0] * c + sh[1] * sn, lc[1] + rng.gauss(0, s) - sh[0] * sn - sh[1] * c
                p = a.settle(it, x, y, yw, last.board, True, keep=False, over=0.02, sp=sp)
                if p and last in p.on and p.tilt < 0.02 and abs(yw - last.yaw) > 0.25: p.group = a.group; p.parallel = True; last = a.add(p, sp); break
            else: a.left.append(it.name + ": does not stay on the stack"); continue
            if last.top is None: return

    def _v_pile(a, sp, n, rng):
        """n flat things dropped around one point, each where it comes to rest. size: radius of the heap."""
        a.group += 1; r = sp.get("size", 0.06); first = a.free({**sp, "how": sp.get("at", "at")}, rng, a.take(sp, rng, None, n > 1))
        if first is None: return
        cx, cy = first.c
        for i in range(n - 1):
            it = a.take(sp, rng, None, i < n - 2)
            if it is None: return
            for t in range(36):
                x, y = cx + rng.gauss(0, r * (1 + t / 18)), cy + rng.gauss(0, r * (1 + t / 18)); p = a.settle(it, x, y, a.yaw(it, x, y, rng, {"aim": "any", **sp}), first.board, True, keep=False, over=0.04 if it.k.tilt > 3 else None, sp=sp)
                if p and not a.dull(p, False): p.group = a.group; a.add(p, sp); break
            else: a.left.append(it.name + ": no rest in the pile")

    def _v_scatter(a, sp, n, rng):
        """n small things that lie about: dense in one place (at `of` or anywhere), the last one far away. size: usual distance."""
        a.group += 1; r = sp.get("size", 0.07); T = a.find(sp["of"]) if sp["of"] else None; b = T.board if T and T.board in a.s.boards else a.board(sp, rng)
        if T: cx, cy = T.c
        else: cx, cy = a.spot(Item(Kind("", "", (0.02, 0.01), 1), 0, 0), b, 0, rng, {**sp, "how": sp.get("at", "at")}, 0)
        for i in range(n):
            it = a.take(sp, rng)
            if it is None: a.left.append(sp["thing"] + ": used up"); return
            for t in range(40):
                q = (rng.uniform(1.7, 2.9) if i == n - 1 and n > 2 else abs(rng.gauss(0.55, 0.42))) * r * (1 + t / 20) + (T.rad if T else 0) * 0.8; phi = rng.uniform(0, 2 * math.pi); x, y = cx + q * math.cos(phi) * sp.get("wide", 1.0), cy + q * math.sin(phi); p = a.settle(it, x, y, a.yaw(it, x, y, rng, sp), b, True if it.k.tilt > 3 and rng.random() < 0.3 + t / 60 else None, keep=not sp.get("work"), sp=sp)
                if p and not a.dull(p, t < 30): p.group = a.group; a.add(p, sp); break
            else: a.left.append(it.name + ": no room")

    def _v_fill(a, sp, n, rng):
        """A drawer that was filled over years and slid to and fro: `things` go in one by one, big ones first, about half of them slid to the back until they hit something; when the floor is full they lie on flat things. most=0.85: every thing is there with this chance (no two drawers hold the same)."""
        names = [q for q in sp.get("things") or [sp["thing"]] * n if rng.random() < sp.get("most", 1.0)]; its = [i for i in (a.take(sp, rng, q) for q in names) if i]; its.sort(key=lambda i: -i.s.rad * rng.uniform(0.7, 1.35)); b = a.board(sp, rng); full = set()
        for it in its:
            if it.name in full: a.left.append(it.name + ": drawer full"); continue
            a.group += 1; done = False; L = it.s.line
            for t in range(60 if it.s.rad > 0.05 else 100):
                yw = rng.gauss(rng.choice((0, 180, 90, 270)), 13) if rng.random() < 0.55 else rng.uniform(0, 360); c, q = math.cos(rad(yw)), math.sin(rad(yw)); X, Y = [u * c - v * q for u, v in L], [u * q + v * c for u, v in L]; ex, ey = b.x1 - b.x0 - max(X) + min(X) - 0.003, b.y1 - b.y0 - max(Y) + min(Y) - 0.003
                if ex < 0 or ey < 0: continue
                x, y = b.x0 - min(X) + 0.0015 + ex * rng.random(), b.y0 - min(Y) + 0.0015 + ey * rng.random(); may = True if t > 14 or rng.random() < 0.3 else None; p = a.settle(it, x, y, yw, b, may, gap=0.0008, sp=sp)
                if not p: continue
                if not p.on:                                            # the drawer slides: to the back, then to a side, until something stops it
                    for ux, uy in ((0.0, 1.0), (rng.choice((-1.0, 1.0)), 0.0)):
                        if rng.random() < 0.55:
                            e = [u * uy - v * ux for u, v in p.line]; e0, e1 = min(e), max(e); m = min([d - max(ux * u + uy * v for u, v in p.line) for nx, ny, d in b.closed if nx * ux + ny * uy > 0.9] + [_slide(p.line, q.line, ux, uy) for q in a.puts if q.board is b and (q.top is None or not q.on) and q.c[0] * ux + q.c[1] * uy + q.rad > x * ux + y * uy and e0 - q.rad < q.c[0] * uy - q.c[1] * ux < e1 + q.rad and max(u * uy - v * ux for u, v in q.line) > e0 and min(u * uy - v * ux for u, v in q.line) < e1]) - 0.0013
                            if 0.002 < m < 1: q = a.settle(it, x + ux * m, y + uy * m, yw, b, None, gap=0.0008, sp=sp); p, x, y = (q, x + ux * m, y + uy * m) if q else (p, x, y)
                if a.dull(p, t < 44): continue
                a.add(p, sp); done = True; break
            if not done: a.left.append(it.name + ": drawer full"); full.add(it.name)

    def _v_line(a, sp, n, rng):
        """Bottles, boxes, jars side by side on a board, pushed back by eye, one turned away, gaps of every size. things: names, or n of `thing`. from: -1..1 where it starts, dense 0..1."""
        names = list(sp.get("things") or [sp["thing"]] * n); b = a.board(sp, rng); a.group += 1; x = b.x0 + (b.x1 - b.x0) * (sp.get("start", -1) + 1) / 2 + rng.uniform(0.004, 0.030); lim = min([d for nx, ny, d in b.closed if ny > 0.9] + [b.y1]); away = rng.randrange(len(names) + 2); w = b.x1 - b.x0; order = names[:]
        if sp.get("mix", True): rng.shuffle(order)
        for i, q in enumerate(order):
            it = a.take(sp, rng, q)
            if it is None: continue
            for t in range(40):
                yw = a.yaw(it, x, 0, rng, {"aim": 0, **sp}) + (rng.uniform(110, 230) if i == away and it.k.aim != 0 else 0); c, s = math.cos(rad(yw)), math.sin(rad(yw)); X = [u * c - v * s for u, v in it.s.line]; Y = [u * s + v * c for u, v in it.s.line]; ex = max(X) - min(X)
                if x + ex > b.x1 - 0.001: break
                y = lim - max(Y) - 0.0015 - min(rng.expovariate(1 / 0.014), max(0.0, (b.y1 - b.y0) - (max(Y) - min(Y)) - 0.012)); xx = x - min(X); p = a.settle(it, a.m * xx if a.m < 0 else xx, y, yw, b, gap=0.0010, sp=sp)
                if p and not a.dull(p, t < 30): a.add(p, sp); x += ex + (rng.uniform(0.002, 0.020) if rng.random() < 0.72 else rng.uniform(0.03, 0.10)) * (1.5 - sp.get("dense", 0.5)); break
                x += 0.004
            else: a.left.append(it.name + ": no room in the line")
            if x > b.x1: a.left.append(it.name + ": line full"); break

    def _v_row(a, sp, n, rng):
        """Standing books: straight ones first (from `side` left or right), then one to three that slumped against them at the angle where they stay. x: part of the board, front: where the spines are (metres from the front edge), slump: how often."""
        b = a.board(sp, rng); s = (1 if sp.get("side", rng.choice(("left", "right"))) == "left" else -1) * a.m; r = sp.get("x", (-1, 1)); r = r if a.m > 0 else (-r[1], -r[0]); W = b.x1 - b.x0; xa, xb = b.x0 + W * (r[0] + 1) / 2 + 0.0015, b.x0 + W * (r[1] + 1) / 2 - 0.0015; front = b.y0 + sp.get("front", 0.020); back = min([d for nx, ny, d in b.closed if ny > 0.9] + [b.y1]); X = xa if s > 0 else xb; room = xb - xa; a.group += 1
        lean = (rng.choice((1, 1, 2, 3)) if n > 3 else 1) if n > 1 and rng.random() < sp.get("slump", 0.8) else 0; prev = None; ang = 0.0; odd = rng.randrange(max(1, n)); turned = rng.randrange(n) if n > 5 and rng.random() < 0.15 else -1
        for i in range(n):
            it = a.take(sp, rng)
            if it is None: a.left.append(sp["thing"] + ": used up"); return
            t, w, h = it.s.size; j = rng.gauss(0, 0.0035) + (rng.choice((-0.011, 0.012, 0.018)) if i == odd else 0); y = min(back - w / 2 - 0.0015, max(b.y0 + w / 2 - 0.006, front + w / 2 + j))
            if w > back - b.y0 + 0.012 or (b.top and h > b.top - 0.004): continue
            if i < n - lean:
                yw = rng.gauss(0, 0.55) if i < n - lean - 1 else 0.0; yw = max(-1.4, min(1.4, yw)); ex = t * math.cos(rad(yw)) + w * abs(math.sin(rad(yw))); x = X + s * (ex / 2 + TOUCH + (rng.uniform(0, 0.0016) if i else 0.0002)); rot = (0.0, 0.0, yw + (180.0 if i == turned else 0.0)); zz = 0.0
                if abs(x - (xa if s > 0 else xb)) + ex / 2 > room: a.left.append(it.name + ": shelf full"); return
                p = a.make(it, (x, y, b.z), rot, b, sp, contact=None, parallel=True); p.contact = p.foot
                if not a.fits(p, 0.0): a.left.append(it.name + ": something stands there"); return
                X = x + s * ex / 2; prev = [(x - ex / 2, 0.0), (x + ex / 2, 0.0), (x + ex / 2, h), (x - ex / 2, h)]
            else:
                if prev is None: return
                low = deg(math.atan(t / h)) + 1.8; ang = max(low, rng.uniform(9, 17) if ang == 0 else ang + rng.uniform(0.0, 3.0)); co, si = math.cos(rad(ang)), math.sin(rad(ang)); up = t / 2 * si                      # below `low` it would fall back upright
                if ang > 27 or (b.top and up + h * co + t / 2 * si > b.top - 0.004): a.left.append(it.name + ": cannot lean here"); continue
                pts = [(s * (u * co - v * si), up + u * si + v * co) for u, v in ((-t / 2, 0), (t / 2, 0), (t / 2, h), (-t / 2, h))]; pts = pts if s > 0 else pts[::-1]; far = X + s * 3.0; d = _slide([(far + u, v) for u, v in pts], prev, -s, 0.0)
                if d == INF: return
                x = far - s * (d - TOUCH)
                if (max(u for u, _ in pts) + x > xb) if s > 0 else (min(u for u, _ in pts) + x < xa): a.left.append(it.name + ": shelf full"); return
                p = a.make(it, (x, y, b.z + up), (0.0, -s * ang, 0.0), b, sp, parallel=True, lean=("book", ang)); p.contact = p.foot
                if not a.fits(p, 0.0): a.left.append(it.name + ": something stands there"); return
                prev = [(x + u, v) for u, v in pts]
            a.add(p, sp)

    def stand_against(a, it, walls, b, along, rng, sp, T=None, face=None):
        """Leans a thing against one or two half planes (nx, ny, d). along: where on the wall. Pushed until it touches with its upper part; None when it would tip away or stand by itself.
        face: the thing T leans itself: (horizontal part, z part, distance, tilt) of its front, the new one lies on it a little flatter."""
        n = (sum(w[0] for w in walls), sum(w[1] for w in walls)); L = math.hypot(*n); n = (n[0] / L, n[1] / L); base = deg(math.atan2(-n[0], n[1])); lo, hi = (face[3] + 2, face[3] + 6) if face else it.k.lean or (8, 14)
        for t in range(8):
            ang = rng.uniform(lo, hi) + 0.9 * t; yw = base + (rng.gauss(0, 7) if len(walls) > 1 else rng.gauss(0, 3.0) if not it.k.up and it.s.parts[-1][0] == "c" else 0.0); rot = (90 - ang if it.k.up else -ang, 0.0, yw); q = a.make(it, (0.0, 0.0, 0.0), rot, b, sp); z = AIR - min(s.z0 for s in q.solids); R = [max(s.reach(w[0], w[1]) for s in q.solids) for w in walls]
            if face: nx, ny, _d = walls[0]; m = max(q.solids, key=lambda s: s.reach(nx, ny)); walls = [(nx, ny, (face[1] * (max(c[2] for c in m.far(nx, ny)) + z + b.z) - face[2]) / face[0])]
            if len(walls) == 1: nx, ny, d = walls[0]; tx, ty = -ny, nx; k = d - R[0] - TOUCH; m = along if T is None else T.c[0] * tx + T.c[1] * ty + along; x, y = nx * k + tx * m, ny * k + ty * m; x, y = (x, y) if T is not None or abs(ny) < 0.5 else (along, y)
            else: (ax, ay, ad), (bx, by, bd) = walls; u, v = ad - R[0] - TOUCH, bd - R[1] - TOUCH; det = ax * by - ay * bx; x, y = (u * by - ay * v) / det, (ax * v - u * bx) / det
            p = a.make(it, (x, y, b.z + z), rot, b, sp, parallel=True); H = p.h - b.z; ok = True; zc = []
            for nx, ny, d in walls: m = max(p.solids, key=lambda s: s.reach(nx, ny)); zc.append(max(c[2] for c in m.far(nx, ny)) - b.z)
            foot = [c for s in p.solids if s.z0 < b.z + AIR + 2e-4 for c in s.far(0, 0, -1)]; piv = max(c[0] * n[0] + c[1] * n[1] for c in foot); w = p.axes; com = it.s.com; g = (p.at[0] + sum(com[i] * w[i][0] for i in (0, 1, 2)), p.at[1] + sum(com[i] * w[i][1] for i in (0, 1, 2)))
            if min(zc) < 0.55 * H or g[0] * n[0] + g[1] * n[1] < piv + 0.002 or (T is not None and max(zc) > T.h - b.z - 0.002): continue
            if min(_depth(b.poly, c[0], c[1]) for c in foot) < (0.004 if not b.closed else -0.0005): continue
            p.c = (sum(c[0] for c in foot) / len(foot), sum(c[1] for c in foot) / len(foot)); p.rad = max(math.hypot(u - p.c[0], v - p.c[1]) for u, v in p.line); p.contact = p.line; p.lean = ("wall", walls, zc, T)
            if a.fits(p, 0.0012, keep=not sp.get("work"), near=(T,) if T else ()): return p
        return None

    def _v_lean(a, sp, n, rng):
        """Leaning against the back wall, or against the thing `of` (a pot, a box, a lamp foot). Flat things stand on their lower edge and show their face. wall: back, left, right."""
        for _ in range(n):
            a.group += 1; it = a.take(sp, rng)
            if it is None: a.left.append(sp["thing"] + ": used up"); continue
            T = a.find(sp["of"]) if sp["of"] else None; done = None; b = T.board if T else a.board(sp, rng); b = b if b in a.s.boards else a.s.boards[0]
            for i in range(12):
                if T is not None:
                    s0 = max(T.solids, key=lambda s: s.h[0] * s.h[1] * s.h[2] if s.flat else 0); face = None
                    if T.lean and T.lean[0] == "wall":
                        o = T.lean[1][0]; m, h = min((((e * s0.ax[j][0], e * s0.ax[j][1], e * s0.ax[j][2]), s0.h[j]) for j in (0, 1, 2) for e in (1, -1)), key=lambda v: v[0][0] * o[0] + v[0][1] * o[1]); mh = math.hypot(m[0], m[1]); nx, ny = -m[0] / mh, -m[1] / mh; face = (mh, m[2], sum(m[q] * s0.c[q] for q in (0, 1, 2)) + h, deg(math.asin(m[2])))
                    elif T.lean: break
                    elif s0.r: phi = rad(rng.gauss(90, 14)); nx, ny = math.cos(phi), math.sin(phi)
                    else: nx, ny = max(((s0.ax[j][0] * f, s0.ax[j][1] * f) for j in (0, 1) for f in (1, -1)), key=lambda v: v[1])
                    w = (nx, ny, -max(s.reach(-nx, -ny) for s in ([s0] if s0.r else T.solids))); done = a.stand_against(it, [w], b, rng.gauss(0, 0.012 if s0.r else 0.03), rng, sp, T, face)
                else:
                    side = sp.get("wall", "back"); side = {"left": "right", "right": "left"}.get(side, side) if a.m < 0 else side; W = {"back": (0, 1), "left": (-1, 0), "right": (1, 0)}[side]; w = [c for c in b.closed if abs(c[0] - W[0]) + abs(c[1] - W[1]) < 0.01]
                    if not w: a.left.append(it.name + ": no wall to lean on"); break
                    e = it.s.size[0] / 2; r = sp.get("x", (-0.9, 0.9)); r = r if isinstance(r, (tuple, list)) else (r - 0.12, r + 0.12); f = rng.uniform(max(-1, r[0] - i * 0.06), min(1, r[1] + i * 0.06)) * a.m
                    if side == "back": done = a.stand_against(it, w[:1], b, (b.x0 + b.x1) / 2 + f * max(0, (b.x1 - b.x0) / 2 - e - 0.003), rng, sp)
                    else: done = a.stand_against(it, w[:1], b, W[0] * ((b.y0 + b.y1) / 2 + f * max(0, (b.y1 - b.y0) / 2 - e - 0.003)), rng, sp)
                if done: a.add(done, sp); break
            if not done: a.left.append(it.name + ": nothing to lean on")

    def _v_corner(a, sp, n, rng):
        """Tall things in the corner of two walls (broom, umbrella, folded step stool), the next one in front of or beside the first."""
        for _ in range(n):
            a.group += 1; it = a.take(sp, rng); b = a.board(sp, rng); p = None
            if it is None: a.left.append(sp["thing"] + ": used up"); continue
            side = [c for c in b.closed if abs(c[0]) > 0.9]; back = [c for c in b.closed if c[1] > 0.9]
            if side and back and not it.k.aim == 0: p = a.stand_against(it, [side[0], back[0]], b, 0.0, rng, sp)
            if p: a.add(p, sp); continue
            for i in range(18):                                                       # the corner is taken: along one of the walls
                e = it.s.size[0] / 2; w = rng.choice(back + side) if back or side else None
                if w is None: break
                q = min(1.0, 0.25 + i / 16); m = (b.x1 - e - rng.uniform(0.0, q) * (b.x1 - b.x0 - 2 * e)) if not side or side[0][0] > 0 else (b.x0 + e + rng.uniform(0.0, q) * (b.x1 - b.x0 - 2 * e))
                if abs(w[0]) > 0.9: m = w[0] * (b.y1 - e - rng.uniform(0.0, q) * (b.y1 - b.y0 - 2 * e))
                p = a.stand_against(it, [w], b, m, rng, sp)
                if p: a.add(p, sp); break
            if not p: a.left.append(it.name + ": no room to lean")

    def _v_hook(a, sp, n, rng):
        """On a free hook. peg: preferred hook (number from the left)."""
        for _ in range(n):
            a.group += 1; it = a.take(sp, rng); free = [i for i in range(len(a.s.pegs)) if i not in a.pegs]
            if it is None or not free: a.left.append(sp["thing"] + ": no hook left"); continue
            rng.shuffle(free); want = sp.get("peg"); want = [len(a.s.pegs) - 1 - i if a.m < 0 else i for i in (want if isinstance(want, (tuple, list)) else [want])] if want is not None else []; free.sort(key=lambda i: i not in want); done = False
            for i in free:
                for t in range(8):
                    p = a.make(it, (a.s.pegs[i][0], a.s.pegs[i][1], a.s.pegs[i][2] - AIR), (0.0, 0.0, rng.gauss(0, 3.6) * (1 - t / 9)), a.s.boards[0], sp, parallel=True); p.lean = ("hook", i)
                    if a.fits(p, 0.002, keep=False): a.add(p, sp); a.pegs.add(i); done = True; break
                if done: break
            if not done: a.left.append(it.name + ": its neighbours are too wide")

    def _v_edge(a, sp, n, rng):
        """A cloth that hangs over the front edge (side="left", "right": over that edge)."""
        for _ in range(n):
            a.group += 1; it = a.take(sp, rng); b = a.board(sp, rng); sd = sp.get("side", "front"); sd = {"left": "right", "right": "left"}.get(sd, sd) if a.m < 0 else sd; yw = {"front": 0.0, "left": -90.0, "right": 90.0}[sd]
            if it is None: continue
            for t in range(24):
                r = sp.get("x", (-0.85, 0.85)); r = r if isinstance(r, (tuple, list)) else (r - 0.12, r + 0.12); f = rng.uniform(*r) * (a.m if sd == "front" else 1); e = it.s.size[0] / 2
                o = ((b.x0 + b.x1) / 2 + f * ((b.x1 - b.x0) / 2 - e), b.y0, b.z) if sd == "front" else ((b.x0 if sd == "left" else b.x1), (b.y0 + b.y1) / 2 + f * ((b.y1 - b.y0) / 2 - e), b.z); p = a.make(it, o, (0.0, 0.0, yw), b, sp, parallel=True); p.contact = p.solids[0].plan(); p.c = _centre(p.contact); p.lean = ("edge", sd)
                if a.fits(p, keep=False): a.add(p, sp); break
            else: a.left.append(it.name + ": no free edge")

    def free_of(a, s, T):
        """Is the solid clear of everything but T?"""
        return not any(hits(s, u, 0.0004) for q in a.puts if q is not T and math.dist(q.c, s.c[:2]) < q.rad + s.rad for u in q.solids)

    def _v_cable(a, sp, n, rng):
        """Charging cable from the thing `of` (its port) across the surface and over an edge: exit = back, left, right, front; drop = how far it hangs; end = (x, y, z) of an outlet, in the frame of the surface, instead of hanging."""
        T = a.find(sp["of"])
        if T is None or T.fixed or T.lean or not exists("small/charger"): return
        b = T.board; r = 0.0017; X, Y, _z = T.axes; pt = T.item.k.port or (0.0, T.item.s.size[1] / 2, min(0.006, T.item.s.h / 2)); dx, dy = (0.0, math.copysign(1, pt[1])) if abs(pt[0]) < 0.01 else (math.copysign(1, pt[0]), 0.0); w = lambda q: (T.at[0] + (pt[0] + dx * q) * X[0] + (pt[1] + dy * q) * Y[0], T.at[1] + (pt[0] + dx * q) * X[1] + (pt[1] + dy * q) * Y[1])
        zp = T.at[2] - T.item.s.lift + AIR + pt[2]; p0, p1, p2 = w(0.0168), w(0.0290), w(0.0520); z = b.z + r + 0.0003; drop = sp.get("drop", rng.uniform(0.32, 0.62)); m = w(0.0084); plug = Solid((*m, zp), _axes(0, 0, deg(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))), (0.0084, 0.0056, 0.0029))        # charger.usbc: 16.5 mm of plug in front of the last point, 1.4 mm above the cable
        if _depth(b.poly, *p0) < 0 or not a.free_of(plug, T): a.left.append("cable: something stands at the port"); return
        for t in range(60):
            ex = sp.get("exit") or ("back" if t < 24 else rng.choice(("back", "left", "right"))); ex = {"left": "right", "right": "left"}.get(ex, ex) if a.m < 0 else ex; nx, ny = {"back": (0, 1), "front": (0, -1), "left": (-1, 0), "right": (1, 0)}[ex]; lim = [d for u, v, d in b.closed if abs(u - nx) + abs(v - ny) < 0.01]; e = {"back": b.y1, "front": -b.y0, "left": -b.x0, "right": b.x1}[ex]
            if lim and lim[0] < e + 2 * r + 0.0012:
                if t > 40 or sp.get("exit"): a.left.append("cable: no gap at that edge"); return
                continue
            m = rng.gauss(p2[0] if ny else p2[1], 0.10); lo, hi = ((b.x0, b.x1) if ny else (b.y0, b.y1)); m = max(lo + 0.02, min(hi - 0.02, m)); E = lambda out, zz: (m, ny * (e + out), zz) if ny else (nx * (e + out), m, zz); q0, q1 = p2, E(-0.022, z)[:2]; D = math.dist(q0, q1); k = max(1, min(3, round(D / 0.14))); mid = []
            for i in range(1, k + 1): f = i / (k + 1); s = rng.gauss(0, 0.16 * D + 0.004); ux, uy = (q1[0] - q0[0]) / max(D, 1e-6), (q1[1] - q0[1]) / max(D, 1e-6); mid.append((q0[0] + (q1[0] - q0[0]) * f - uy * s, q0[1] + (q1[1] - q0[1]) * f + ux * s, z))
            f = mid[0]; u, v, g, h = p2[0] - p1[0], p2[1] - p1[1], f[0] - p2[0], f[1] - p2[1]
            if t < 45 and u * g + v * h < -0.35 * math.hypot(u, v) * math.hypot(g, h): continue                # a cable does not turn on the spot
            down = [E(-0.004, z), E(0.0014, b.z + 0.0010), E(r + 0.0008, b.z - 0.004), E(r + 0.0010, b.z - 0.030)]; end = sp.get("end"); down += [((down[-1][0] + end[0]) / 2, (down[-1][1] + end[1]) / 2, min(down[-1][2], end[2]) - 0.10), tuple(end)] if end else [E(r + rng.uniform(0.0008, 0.003), b.z - drop * 0.5), E(r + rng.uniform(0.0008, 0.003), b.z - drop)]
            pts = [(*p0, zp - 0.0014), (*p1, max(z, zp - 0.0018)), (*p2, z)] + mid + [E(-0.022, z)] + down; path = _spline(pts, 8); ok = True
            for u, v, h in path:
                if h > b.z and (_depth(b.poly, u, v) < -0.006 or (t < 40 and any(_depth(K, u, v) > 0 for K in a.keep))): ok = False; break
                if math.dist((u, v), T.c) < T.rad + 0.01 and _depth(T.line, u, v) > -0.001 and (u, v) != path[0][:2] and math.dist((u, v), p0) > 0.004: ok = False; break
            if not ok: continue
            so = []
            for q, s in zip(path[::2], path[2::2] + path[-1:]):
                if q == s: continue
                c = tuple((q[i] + s[i]) / 2 for i in range(3)); g = max(abs(q[2] - s[2]) / 2, r); so.append(Solid(c, _axes(0, 0, deg(math.atan2(s[1] - q[1], s[0] - q[0]))), (math.dist(q[:2], s[:2]) / 2 + 0.001, r, g)))
            P = _hull([q[:2] for q in path]); m = _centre(P); g = max(math.dist(m, q[:2]) for q in path) + 0.002; so = [plug] + [s for s in so if s.z1 > b.z]
            if any(hits(s, u, 0.0004) for q in a.puts if q is not T and math.dist(q.c, m) < q.rad + g for u in q.solids for s in so): continue
            it = Item(Kind("cable", "small/charger", (0.01, 0.01), 0.02, {"kind": "cord", "n": sp.get("look", rng.randrange(2)), "end": "usb", "points": [[round(c, 4) for c in q] for q in reversed(pts)]}, seeds=1), 0, 0); p = a.make(it, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), b, sp, parallel=True); p.at = (0.0, 0.0, 0.0); p.solids = so; p.c = m; p.line = P; p.rad = g; p.contact = P; p.lean = ("cable", T.tag); p.h = b.z + 0.01; p.group = T.group; p.fixed = True; a.add(p, sp); return
        a.left.append("cable: no way through")

    def _v_one(a, sp, n, rng):
        """One of `things` (lines of a recipe): the thing that does not belong here."""
        a.line(rng.choice(sp["things"]), rng)

    def line(a, sp, rng):
        n = sp["n"]; n = rng.randint(*n) if isinstance(n, (tuple, list)) else n; n = n if n < 2 or a.density == 1 else max(1, round(n * a.density)); getattr(a, "_v_" + sp["how"])(sp, n, rng)

    def run(a, lines):
        seen = {}
        for sp in lines:
            names = (sp["thing"] or "").split("|"); keep = [n for n in names if n not in a.skip]; key = (sp["how"], sp["thing"]); seen[key] = seen.get(key, 0) + 1
            if sp["thing"] and not keep: continue
            sp = {**sp, "thing": "|".join(keep)}; rng = a.rng(*key, seen[key]); p = sp["p"]; p = p if p >= 1 and a.density >= 1 else p * a.density if a.density < 1 else 1 - (1 - p) ** a.density
            if "things" in sp: sp["things"] = [q for q in sp["things"] if (q if isinstance(q, str) else q["thing"]) not in a.skip]
            if sp["how"] == "one" and not sp["things"]: continue
            if rng.random() < p: a.line(sp, rng)
        return a

def _spline(P, steps):                                                     # = hl.catmull
    out = []; n = len(P)
    for i in range(n - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for s in range(steps): t = s / steps; out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1, 2)))
    return out + [tuple(P[-1])]

# ------------------------------------------------------------------ use
def arrange(recipe, surface, seed=0, flip=False, density=1.0, skip=(), add=(), only=None, name=None, seen=None):
    """recipe: a name of RECIPES or a list of I(...). flip mirrors the wishes of the recipe, not what you gave (taken, keep). only: names. seen: the looks that are used up elsewhere (dress keeps them per room). -> Arr"""
    lines = RECIPES[recipe] if isinstance(recipe, str) else list(recipe); lines = [l for l in lines if only is None or set((l["thing"] or "").split("|")) & set(only)]
    return Arr(surface, seed, name or (recipe if isinstance(recipe, str) else "own"), flip, density, skip, seen).run(lines + list(add))

def put(ctx, a, prefix):
    """Places an arrangement; ids = prefix_<tag>. -> {tag: id}"""
    out = {}
    for p in a.things:
        at, rot = a.s.world(p.at, p.rot); kw = {}
        if a.s.on is not None: kw["on"] = a.s.on
        if p.params: kw["params"] = dict(p.params)
        if p.item.k.seeds > 1: kw["seed"] = p.seed
        if p.open: kw["open"] = p.open
        if p.scale: kw["scale"] = p.scale
        out[p.tag] = ctx.place(p.asset, at=tuple(round(v, 5) for v in at), rot=round(rot[2], 3) if rot[0] == rot[1] == 0 else tuple(round(v, 3) for v in rot), id=f"{prefix}_{p.tag}", **kw) or f"{prefix}_{p.tag}"
    return out

def dress(ctx, recipe, surface, seed=0, prefix=None, taken=(), keep=(), **k):
    """arrange + check + put. taken: disc(...) / block(...) of what stands there already. More arguments: see arrange. An arrangement in which check finds something is thrown away (three more tries, then it is reported)."""
    surface.taken = surface.taken + [q for q in taken if q not in surface.taken]; surface.keep = surface.keep + [q for q in keep if q not in surface.keep]; known = getattr(ctx, "clutter_seen", {})
    for t in range(4):
        seen = {q: set(v) for q, v in known.items()}; a = arrange(recipe, surface, f"{seed}+{t}" if t else seed, seen=seen, **k); bad = check(a)
        if not bad: break
    ctx.clutter_seen = seen; name = prefix or (recipe if isinstance(recipe, str) else "things")
    if bad and hasattr(ctx, "report"): ctx.report.append(f"clutter {name}: {bad[0]}")
    a.ids = put(ctx, a, name); surface.done = [q for q in a.puts if isinstance(q, Put)]; surface.inner = a.inner
    return a

# ------------------------------------------------------------------ check: written against the result, not against the way it was made
def check(a):
    """Problems of an arrangement as plain sentences: cuts, floating, tipping, walls, hand space, twins, equal angles."""
    out = []; P = a.things; E = 0.00035
    for i, p in enumerate(P):
        for q in a.puts[:a.puts.index(p)]:
            if q is p.inside or (p.inside is not None and q is p.inside.inside) or p.name == "cable" and q.tag == p.lean[1]: continue
            if any(hits(s, t, -E) for s in p.solids for t in q.solids): out.append(f"{p.tag} cuts {q.tag}")
        b = p.board; z0 = min(s.z0 for s in p.solids); kind = p.lean[0] if p.lean else None
        for nx, ny, d in b.closed:
            if any(s.reach(nx, ny) > d + 1e-4 for s in p.solids): out.append(f"{p.tag} is in the wall")
        if b.top is not None and p.h > b.z + b.top + 1e-6: out.append(f"{p.tag} hits the board above")
        if kind in ("hook", "cable", "edge"): continue
        if z0 < b.z + AIR - 2e-4 and any(c[2] < b.z + AIR - 2e-4 and _depth(b.poly, c[0], c[1]) > 0 for s in p.solids for c in s.far(0, 0, -1)): out.append(f"{p.tag} sinks in: {1000 * (z0 - b.z):.2f} mm")
        if kind == "wall":
            _, walls, zc, T = p.lean
            for nx, ny, d in walls:
                if not -1e-5 < d - max(s.reach(nx, ny) for s in p.solids) < 0.001: out.append(f"{p.tag} does not touch what it leans on")
            if z0 > b.z + AIR + 2e-4: out.append(f"{p.tag} floats {1000 * (z0 - b.z):.2f} mm")
            continue
        if kind == "book":
            if z0 > b.z + AIR + 2e-4: out.append(f"{p.tag} floats")
            s = p.solids[0]
            if not any(_obb(s, t, 0.0016) for q in a.puts if q is not p and q.group == p.group for t in q.solids): out.append(f"{p.tag} leans on nothing")
            continue
        # rest: the points of the underside that something carries must surround the centre of mass
        n = p.axes[2]; o = p.at; lift = p.item.s.lift; plane = lambda x, y: o[2] - lift - (n[0] * (x - o[0]) + n[1] * (y - o[1])) / n[2]; con = [(x, y) for x, y in _clip(p.foot, b.poly) if abs(plane(x, y) - b.z) < 1.2e-4]
        for q in a.puts:
            if q is p or q.top is None or q.board is not b: continue
            t = q.top[1]
            for x, y in _clip(p.foot, q.top[0]):
                g = plane(x, y) - (t[0] + t[1] * x + t[2] * y)
                if abs(g) < 1.2e-4: con.append((x, y))
        H = _hull(con)
        if len(H) < 3 or _depth(H, *p.c) < 0.0004: out.append(f"{p.tag} is not carried ({len(H)} points)")
        M = p.kg + sum(l[0] for l in p.loads); cx, cy = (p.kg * p.c[0] + sum(l[0] * l[1] for l in p.loads)) / M, (p.kg * p.c[1] + sum(l[0] * l[2] for l in p.loads)) / M
        if len(H) > 2 and _depth(H, cx, cy) < 0.0002: out.append(f"{p.tag} tips under what lies on it")
    for i, p in enumerate(P):
        for q in P[:i]:
            if not p.item.k.many and p.asset == q.asset and p.params == q.params and (p.item.k.seeds == 1 or p.seed == q.seed): out.append(f"{p.tag} is the same thing as {q.tag}")
            if p.board is q.board and not (p.parallel or q.parallel or p.lean or q.lean or p.item.s.round or q.item.s.round) and math.dist(p.c, q.c) < 0.45 and abs((p.yaw - q.yaw + 45) % 90 - 45) < 0.05: out.append(f"{p.tag} lies exactly as {q.tag}")
    return out

# ------------------------------------------------------------------ recipes (who lives here and what happened today: cook/FAMILY.md). First the leading things, then what follows them.
# Every recipe has one thing out of place ("one"). Stand-ins for things other packs bring later: register the better one under the same name with thing(...).
def _odd(*lines, p=0.85): return {"thing": "", "how": "one", "p": p, "n": 1, "of": None, "things": list(lines)}
RECIPES = {
    # the paper lies where the chair was, the cold mug where the other hand was
    "desk": [I("laptop", x=(-0.12, 0.10), y=(-0.15, 0.10), work=True, who="mark"), I("cable", "cable", 0.8, of="laptop"), I("pen_cup", "back", x=(0.35, 0.80)), I("photo_frame|photo_frame_big", "back", 0.75, x=(-0.85, -0.3)), I("sheet", "fan", n=(3, 4), x=(-0.90, -0.42), y=(-0.35, 0.35), who="mark"),
             I("notebook", x=(0.45, 0.80), y=(-0.55, -0.10), who="mark"), I("pencil|pen", "on", of="notebook", who="mark"), I("mug", "near", of="laptop", side="right|left", gap=0.05, who="mark"), I("mug", "back", 0.6, x=(-0.6, 0.9), who="mark"), I("phone", "near", 0.7, of="notebook|laptop", side="right|front", who="mark"), I("calculator", "near", 0.75, of="notebook", side="back|left", who="mark"), I("pencil", "scatter", n=(2, 4), at="at", x=(-0.6, 0.8), size=0.10, who="mark"),
             I("receipt", "near", 0.6, of="mug"), I("note_pad", "near", 0.7, of="laptop", gap=0.03), I("sticky", "on", 0.5, of="notebook|sheet"), I("eraser", "near", 0.7, of="pencil"), I("stapler", "back", 0.55), I("clip", "scatter", 0.7, n=(3, 4), size=0.05, x=(0.0, 0.9)), I("glasses|headphones", x=(-0.8, 0.9), y=(0.1, 0.9), p=0.8, who="mark"), I("paper_ball|receipt_ball", "front", 0.4), I("usb_stick|earbuds", p=0.6, y=(0.0, 0.9)),
             _odd(I("toy_car", "back"), I("brick", "on", of="notebook|sheet"), I("drawing", "near", of="pen_cup", who="theo"), I("hair_tie", "near", of="mug", who="jess"), I("tape_measure", who="mark"), I("stubby", "back", who="mark"))],
    # the dump at the end of the counter: today's mail, pockets emptied in passing, things on their way elsewhere
    "counter_end": [I("herb|plant", "back", 0.7, x=(-0.95, -0.6)), I("vitamins|pill_bottle", "back", 0.75, x=(-0.4, 0.9)), I("speaker", "back", 0.5, x=(0.5, 0.95)), I("magazine", x=(-0.35, 0.25), y=(-0.10, 0.60), who="jess"), I("letter", "fan", n=(3, 5), of="magazine", who="jess"), I("bill", "near", 0.6, of="magazine", side="right|back"), I("sheet", "near", 0.7, of="magazine", side="left|front", who="jess"), I("pen", "on", 0.8, of="sheet|letter|magazine", who="jess"), I("pen", "near", 0.5, of="magazine"),
                    I("car_keys", "hand", 0.85, who="jess"), I("sunglasses", "near", 0.75, of="car_keys|magazine", gap=0.04, who="jess"), I("phone", "near", 0.7, of="car_keys|sheet", who="mark"), I("cable", "cable", 0.6, of="phone"), I("receipt|receipt_flat", "scatter", n=(1, 2), of="magazine", size=0.05), I("receipt_ball", p=0.35), I("grocery_list", p=0.7, x=(-0.9, 0.9), who="jess"), I("rubber_band", "near", 0.7, of="magazine|letter"), I("coins", p=0.45, y=(-0.3, 0.8), who="mark"), I("mug|travel_mug", p=0.8, who="mark"), I("teaspoon", "near", 0.35, of="mug"), I("bread_plate", p=0.25), I("hand_cream|lip_balm", "back", 0.5, who="jess"), I("hair_tie", p=0.5, who="jess"), I("plastic_card", "near", 0.4, of="receipt"),
                    _odd(I("small_driver|stubby", who="mark"), I("toy_car"), I("battery", "near", of="speaker|magazine"), I("tennis_ball", "back"), I("paint_brush", "back", who="mark"), I("sock_ball", "back"))],
    # everybody sits around it: things lie towards the one who had them last
    "coffee_table": [I("book_big|book", "stack", n=(2, 3), x=(-0.65, -0.20), y=(0.0, 0.6), who="jess"), I("magazine", "pile", n=2, x=(0.05, 0.60), y=(-0.5, 0.4), size=0.07, who="jess"), I("remote", p=0.9, x=(-0.7, 0.5), y=(-0.75, -0.2)), I("coaster", x=(0.2, 0.8), y=(-0.8, 0.2)), I("tea_mug", "near", of="coaster", gap=0.012, who="jess"), I("mug|glass", "on", 0.45, of="coaster"), I("teaspoon", "near", 0.45, of="tea_mug", gap=0.012), I("kid_cup", p=0.5, x=(-0.8, 0.0), y=(-0.8, -0.1), who="theo"), I("glasses|glasses_folded", "on", 0.7, of="book_big|book|magazine", who="jess"), I("gamepad", p=0.8, y=(-0.9, 0.3), who="theo"), I("gamepad", "near", 0.6, of="gamepad", who="nora"), I("battery", "scatter", 0.8, n=2, of="gamepad", size=0.05), I("candle", p=0.75), I("matches", "near", 0.8, of="candle"),
                     I("card_deck", p=0.6, who="nora"), I("playing_card", "scatter", 0.6, n=(3, 5), of="card_deck", size=0.07, who="nora"), I("tissue_used", p=0.3), I("yarn", "near", 0.6, of="book_big|magazine"), I("brick", "scatter", 0.7, n=(2, 5), size=0.10, who="theo"), _odd(I("tape_measure", who="mark"), I("hairbrush"), I("sock", who="theo"), I("screwdriver", who="mark"), I("peg"), I("brick_house", who="theo"))],
    "side_table": [I("novel|book", x=(-0.5, 0.4), y=(-0.6, 0.1)), I("coaster", x=(-0.2, 0.8), y=(-0.6, 0.6)), I("tea_mug|glass", "on", 0.55, of="coaster", who="jess"), I("tea_mug|glass", "near", 0.6, of="coaster", gap=0.01, who="jess"), I("glasses_folded|glasses", "on", 0.7, of="novel|book", who="jess"), I("remote", p=0.4), I("lip_balm|hair_tie", p=0.5, who="jess"), I("pencil", "on", 0.4, of="novel|book"), _odd(I("brick"), I("peg"), I("battery"), p=0.5)],
    # Jess: reads, creams her hands, takes her hair down last
    "nightstand": [I("postcard|photo", "lean", 0.6, of="lamp", who="theo"), I("tissue_cube", "back", 0.45), I("novel|book", x=(-0.75, 0.2), y=(-0.55, 0.3), who="jess"), I("novel|book", "stack", 0.7, of="novel|book", n=1, who="jess"), I("glasses|glasses_folded", "on", 0.75, of="novel|book", who="jess"), I("phone|phone_down", "near", 0.7, of="novel|book|lamp", side="right|front", who="jess"), I("cable", "cable", 0.9, of="phone|phone_down"), I("glass", "back", 0.75, who="jess"), I("ring_dish", p=0.55, y=(-0.1, 0.8)), I("hand_cream", "near", 0.8, of="lamp|glass", who="jess"), I("lip_balm|lip_balm_up", "near", 0.8, of="hand_cream|glass"), I("hair_tie", "scatter", n=(2, 3), size=0.06, x=(-0.8, 0.8), who="jess"), I("tissue_used", "front", 0.35), I("earbuds", p=0.4), I("bell_clock|alarm_clock", "back", 0.5), I("pill_bottle", "back", 0.35), _odd(I("brick", who="theo"), I("pencil"), I("battery"), I("peg"), p=0.7)],
    # Mark: empties his pockets
    "nightstand_mark": [I("alarm_clock", "back", x=(-0.8, 0.8)), I("novel", x=(-0.7, 0.4), y=(-0.5, 0.3), who="mark"), I("watch|watch_shut", "near", of="novel|alarm_clock", side="right|front", who="mark"), I("coins", p=0.9, x=(-0.9, 0.9), y=(-0.8, 0.0), who="mark"), I("cable_coil", p=0.7), I("pencil", "on", 0.8, of="novel", who="mark"), I("note_pad|index_card", "near", 0.7, of="novel", who="mark"), I("pill_bottle", "back", 0.7), I("glass|mug", "back", 0.7), I("receipt|receipt_ball", p=0.6, who="mark"), I("wallet", p=0.4, who="mark"), I("lip_balm", p=0.2), I("photo_frame", "back", 0.45), _odd(I("tape_measure", "back"), I("stubby"), I("toy_car", "back"), p=0.8)],
    # 12 to 16 cm deep: one row, labels every way
    "bath_shelf": [I("", "line", things=["perfume", "cream", "hand_cream_up", "vitamins", "pill_bottle", "candle", "lip_balm_up", "perfume", "bud_vase"], dense=0.7, spread=22), I("claw_clip", "front", 0.7, who="jess"), I("hair_tie", "scatter", n=(1, 3), size=0.05, y=(-0.8, 0.0), who="jess"), I("ring_dish", p=0.3), I("lip_balm", "front", 0.4), _odd(I("brick"), I("battery"), I("toy_car"), p=0.45)],
    # the corner of the vanity top
    "bath_counter": [I("hand_cream_up", "back"), I("hairbrush", x=(-0.8, 0.6), y=(-0.6, 0.3), who="jess"), I("perfume", "back", n=(1, 2)), I("cream", "near", 0.8, of="perfume"), I("candle|diffuser", "back", 0.7), I("claw_clip", "near", 0.7, of="hairbrush", who="jess"), I("hair_tie", "scatter", n=(2, 4), of="hairbrush", size=0.06, who="jess"), I("vitamins", "back", 0.6), I("lip_balm", p=0.7), I("tissue_flat|tissue_cube", "back", 0.4), I("watch_shut", p=0.35, who="mark"), I("cloth", p=0.35), _odd(I("toy_car", "back", who="theo"), I("mug", who="mark"), I("pencil"), I("tennis_ball", "back"))],
    # everybody comes and goes: pockets, mail, what must not be forgotten
    "entry_console": [I("letter", "lean", 0.6, of="lamp|vase", who="jess"), I("dish", x=(0.10, 0.55), y=(-0.5, 0.1)), I("quarter|nickel", "in", of="dish"), I("dime|penny", "in", of="dish"), I("penny", "in", 0.6, of="dish"), I("old_key|clip", "in", 0.7, of="dish"), I("letter", "fan", n=(2, 4), x=(-0.40, 0.0), y=(-0.5, 0.4), who="jess"),
                      _odd(I("trowel", "back", aim="along", spread=14, who="jess"), I("trowel", "front", aim="along", spread=20, who="jess"), I("tennis_ball", "back"), I("toy_car", who="theo"), I("glove", "back"), I("battery"), p=1.0),
                      I("keys", "near", 0.9, of="dish", who="jess"), I("sunglasses", "near", 0.8, of="dish|letter", who="jess"), I("wallet", p=0.7, who="mark"), I("receipt", "near", 0.75, of="dish|wallet", who="mark"), I("cap", "back", 0.3, who="nora"), I("leash", p=0.3), I("umbrella_folded", "back", 0.4, aim="along", spread=10), I("photo_frame_big|photo_frame", "back", 0.5), I("pen", "near", 0.8, of="letter", who="jess"), I("lip_balm", p=0.6, who="jess"), I("hair_tie", p=0.7, who="nora"), I("sticky", "on", 0.5, of="letter"), I("washi|shed_key", p=0.4, who="nora"), I("receipt_ball", p=0.5, who="mark"), I("plastic_card|business_card", p=0.5), I("coins", p=0.3, who="mark"), I("matches", "back", 0.4)],
    # what gets stranded in the light; 9 to 15 cm deep
    "sill": [I("small_pot", "back", n=(1, 2), x=(-0.9, 0.9)), I("herb", "back", 0.25, x=(-0.9, 0.9)), I("bud_vase|glass|pot", "back", 0.7, x=(0.1, 0.9)), I("seed_packet", "lean", 0.7, x=(-0.9, 0.9), who="jess"), I("candle", p=0.4), I("photo_frame", "back", 0.3), I("toy_car", p=0.6, who="theo"), I("crayon", p=0.5, who="theo"), I("hair_tie", p=0.6, who="jess"), I("battery|coin_cell", p=0.35), I("peg", p=0.3), I("lost_earbud", p=0.25), I("matches|lighter", p=0.35), I("penny|dime", p=0.4), I("brick", "scatter", 0.5, n=(1, 3), size=0.06, who="theo"), I("saucer", p=0.25)],
    # 45 things of eleven years
    "drawer_junk": [I("", "fill", things=["scissors", "tape", "note_pad", "cable_coil", "flashlight", "calculator", "stubby", "screwdriver", "pliers", "masking_tape", "electrical_tape", "charger_plug", "battery_pack", "menu", "menu", "cards_box", "hex_keys", "picture_hooks", "tape_measure"]),
                    I("", "fill", things=["pen", "pen", "pencil", "pencil", "marker", "lighter", "matches", "glue", "washi", "washi", "eraser", "sharpener", "correction", "usb_stick", "lip_balm", "peg", "binder_clip", "band_ball", "old_key", "shed_key"]), I("", "fill", things=["battery", "battery", "battery_nine", "coin_cell", "quarter", "penny", "penny", "dime", "clip", "clip", "clip", "rubber_band", "rubber_band", "hair_tie", "cable_tie", "business_card", "business_card", "plastic_card", "plastic_card", "playing_card", "brick", "crayon", "match", "lost_earbud", "seed_packet", "wall_plugs"])],
    "drawer_desk": [I("", "fill", things=["notebook", "stapler", "calculator", "scissors", "tape", "note_pad", "ruler", "cable_coil", "staples", "headphones"], p=1.0), I("", "fill", things=["pen", "pen", "pencil", "pencil", "pencil", "marker", "marker", "glue", "correction", "eraser", "sharpener", "usb_stick", "usb_stick", "washi", "business_card", "business_card", "binder_clip", "binder_clip", "battery", "battery", "clip", "clip", "clip", "clip", "rubber_band", "rubber_band", "old_key", "penny", "sticky", "receipt_flat"])],
    "drawer_night": [I("", "fill", things=["novel", "journal", "cable_coil", "glasses_folded", "hand_cream", "pill_bottle_lying", "tissue_used", "photo", "postcard", "letter", "watch", "earbuds"]), I("", "fill", things=["pen", "lip_balm", "hair_tie", "hair_tie", "battery", "battery", "matches", "quarter", "penny", "claw_clip", "receipt_flat", "old_key", "plastic_card", "charger_plug", "flashlight"])],
    "drawer_bath": [I("", "fill", things=["hairbrush", "hand_cream", "hand_cream", "claw_clip", "claw_clip", "cream", "pill_bottle_lying", "scissors", "lip_balm", "lip_balm"]), I("", "fill", things=["hair_tie"] * 5 + ["battery", "penny", "matches", "watch_shut", "band_ball", "coin_cell"])],
    # stacks that were straight on the day of the washing
    "closet_shelf": [I("folded", "stack", n=(4, 6), x=(-0.98, -0.84), y=(-0.1, 0.6), who="jess"), I("jeans", "stack", n=(2, 4), x=(-0.44, -0.32), y=(-0.1, 0.6), who="mark"), I("knits", "stack", 0.95, n=(2, 4), x=(0.10, 0.20), y=(-0.1, 0.4), who="jess"), I("shoe_box|hat_box", "stack", n=(1, 2), x=(0.76, 0.98), y=(0.0, 0.8), at="at"), I("folded_tee", "stack", 0.6, n=(1, 2), of="jeans|knits", who="nora"), I("shoe_box", "on", 0.5, of="shoe_box"), I("cap", "on", 0.6, of="shoe_box|jeans|knits", who="nora"), I("handbag|blanket", p=0.5, x=(0.2, 0.9)), I("sock_ball", "scatter", 0.7, n=(2, 3), size=0.08, x=(-0.4, 0.9), y=(-0.9, -0.3)), I("sock_ball", "on", 0.5, of="folded|jeans"), I("lint_roller", "front", 0.5), _odd(I("flashlight", "front"), I("tennis_ball"), I("novel", "on", of="folded|knits"), I("bulb", "back"), p=0.75)],
    "garage_shelf": [I("cord_coil", p=0.6, x=(0.55, 0.95), y=(-0.6, 0.6), who="mark"), I("", "line", things=["paint_can", "paint_can_small", "paint_can", "wood_polish", "oil_spray", "bleach", "glass_cleaner", "screw_box", "nail_jar", "pot_stack", "seed_bag", "watering_can", "bulb_box", "lantern", "parcel_m", "bucket"], dense=0.6), I("masking_tape", "on", 0.7, of="parcel_m|parcel_s"), I("duct_tape", "front", 0.8), I("paint_brush", "on", 0.6, of="parcel_m|duct_tape"), I("glove", "front", 0.8, who="mark"), I("hose_nozzle", "front", 0.6), I("stir_stick", p=0.6), I("saucer", "front", 0.5), I("electrical_tape", "front", 0.5), I("sponge|rag", "front", 0.6), I("cable_ties", "front", 0.4), I("trowel|hand_fork", "front", 0.5), _odd(I("softball", "front"), I("mug", "front", who="mark"), I("toy_car", "front"), I("bear", "back"), p=0.8)],
    # he was in the middle of something: a clear place in the middle, everything else around it
    "kid_floor": [I("bricks", x=(-0.45, 0.25), y=(-0.35, 0.35), who="theo"), I("brick_house", "near", of="bricks", gap=0.03, who="theo"), I("brick", "scatter", n=(5, 8), of="bricks", size=0.22, who="theo"), I("toy_car", "scatter", n=(4, 5), size=0.20, x=(0.2, 0.8), y=(-0.6, 0.6), who="theo"), I("bear|bear_lying", "back", x=(-0.9, 0.9)), I("drawing", p=0.9, x=(-0.9, 0.0), y=(-0.9, 0.1), who="theo"), I("crayon", "scatter", n=(4, 6), of="drawing", size=0.09, who="theo"), I("crayon_box", "near", 0.8, of="drawing"), I("book|book_big", p=0.9, aim="any", who="theo"), I("book", "near", 0.5, of="book|book_big", aim="any", who="theo"), I("sock", n=(1, 2), who="theo"), I("play_ball|soccer_ball", "back", 0.75), I("tee_floor", "back", 0.6, who="theo"), I("puzzle", p=0.35), I("dice", p=0.35), I("board_game|puzzle_box", "back", 0.5), I("water_bottle|steel_bottle|kid_cup", p=0.5, who="theo"), I("flashlight", p=0.4, who="theo"), I("dog_rope", p=0.35), _odd(I("tape_measure"), I("masking_tape"), I("hairbrush"), I("remote"))],
    "hook_rail": [I("tote_hang", "hook", peg=(0, 1, 4), who="jess"), I("leash_hang", "hook", 0.95, who="mark"), I("keys_hang|kid_key_hang", "hook", 0.75), I("scarf_hang", "hook", 0.5), I("tote_hang", "hook", 0.45, peg=(4, 3)), I("headphones_hang", "hook", 0.25)],
    # one job in the middle, the last three jobs at the edges
    "workbench": [I("parcel_m|parcel_s", "back", x=(-0.95, -0.6), who="mark"), I("nail_jar", "back", n=(2, 3), x=(-0.4, 0.6)), I("screw_box", "back"), I("paint_can_small", "back", 0.8), I("brick_house|photo_frame", x=(-0.2, 0.2), y=(-0.5, 0.0), work=True, who="mark"), I("wood_scrap", "scatter", 0.85, n=(1, 3), size=0.16, x=(-0.9, 0.9), y=(-0.2, 0.9), who="mark"), I("pliers", "near", of="brick_house|photo_frame", gap=0.04, who="mark"), I("screwdriver", "near", n=(1, 2), of="brick_house|photo_frame", gap=0.04, side="right|front", who="mark"), I("screws", "near", of="brick_house|photo_frame", gap=0.03, who="mark"), I("hammer", p=0.7, x=(0.2, 0.9), who="mark"), I("tape_measure|tape_measure_out", p=0.8, who="mark"), I("wrench", p=0.7), I("level", "back", 0.5, aim="along", spread=8), I("hex_keys", p=0.55), I("utility_knife", p=0.7, who="mark"), I("masking_tape", p=0.8), I("electrical_tape", p=0.6), I("duct_tape", "back", 0.7), I("pencil", "near", 0.95, of="brick_house|photo_frame", gap=0.06, who="mark"), I("stir_stick", p=0.6), I("paint_brush", p=0.7), I("oil_spray", "back", 0.7), I("glove", p=0.6, who="mark"), I("cloth_edge", "edge", 0.35, x=(0.5, 0.95)), I("rag", p=0.4), I("mug", p=0.85, who="mark"), I("coin_cell", p=0.5), I("wall_plugs", p=0.5), I("cable_tie", "scatter", 0.6, n=(2, 3), size=0.10), I("receipt", p=0.5, who="mark"), I("glasses", p=0.4, who="mark"), _odd(I("hair_tie", who="jess"), I("toy_car", who="theo"), I("crayon"), I("claw_clip"), p=0.9)],
    "laundry_shelf": [I("", "line", things=["bleach", "all_purpose", "peg_basket", "glass_cleaner", "wood_polish", "bin_box", "room_spray"], dense=0.6), I("cloth", "stack", 0.8, n=(2, 3), x=(-0.9, 0.9), at="at"), I("kid_sock", "on", 0.5, of="cloth"), I("kid_sock", p=0.5, y=(-0.95, 0.3)), I("cloth_edge", "edge", 0.45, x=(-0.8, 0.8)), I("lint_roller", "front", 0.8, aim="along", spread=20), I("sponge", "front", 0.6), I("sock_ball", "front", 0.6, who="theo"), I("peg", "scatter", 0.8, n=(2, 3), size=0.06, y=(-0.95, -0.4)), I("coins", "front", 0.6), I("scrub_brush", "front", 0.6), I("bulb|bulb_sleeve", "back", 0.4), I("rubber_gloves", "front", 0.4), I("brick", "front", 0.7, who="theo"), I("receipt_ball", "front", 0.5), _odd(I("toy_car", "front"), I("pencil", "front"), I("small_driver", "front"), p=0.5)],
    # things that wait to be carried up: on one side, so that one can still pass
    "stairs": [I("tees|folded_tee", "stack", n=(2, 3), board=(1, 1, 0), at="at", x=(0.45, 0.8), aim=90, who="jess"), I("book|novel", board=(2, 2, 0), x=(0.3, 0.95), aim=0, spread=16, who="theo"), I("book|novel", "on", 0.4, of="book|novel"), I("sock_ball", "on", 0.6, of="tees|folded_tee", who="jess"), I("toy_car", board=(2, 3, 0), x=(0.3, 0.95), who="theo"), I("bulb_sleeve", p=0.7, board=(3, 2), x=(0.4, 0.95)), I("brick", "scatter", 0.8, n=(1, 3), board=(3, 4, 2), size=0.04, x=(0.3, 0.9), who="theo"), I("hair_tie|claw_clip", p=0.6, x=(0.2, 0.95), who="nora"), I("kid_key|earbuds", p=0.35, x=(0.3, 0.95)), I("play_ball|bear", p=0.35, board=(0, 1, 3), x=(0.4, 0.95)), I("tissue_flat|hand_cream", p=0.4, board=(0, 3), x=(0.3, 0.95))],
    # shoes of four people and where they were when the shoes came off
    "shoes_wall": [I("sneakers", "back", x=(-0.9, -0.3), who="mark"), I("boots", "back", 0.8, x=(-0.2, 0.6), who="mark"), I("kid_sneakers", "at", x=(-0.3, 0.8), y=(-0.5, 0.6), who="theo"), I("kid_sneakers", "back", 0.8, x=(0.2, 0.95), who="nora"), I("slippers", "back", 0.6, who="jess"), I("sneakers", "back", 0.6, who="jess"), I("one_shoe", "front", 0.35), I("backpack", "back", 0.7, x=(0.3, 0.95), spread=5, who="theo"), I("softball|tennis_ball", p=0.7), I("sock", p=0.7, who="theo"), I("umbrella", "lean", 0.5), I("dog_rope|dog_bone", p=0.5), I("shopper|parcel_s", "back", 0.45), _odd(I("tape_measure"), I("trowel", "back"), I("wedge"), p=0.5)],
    "book_shelf": [I("book_up", "row", n=(7, 12), side="left", x=(-1, 0.35)), I("book_up", "row", 0.7, n=(3, 6), side="right", x=(0.45, 1)), I("book", "stack", 0.7, n=(1, 3), x=(0.2, 0.9), y=(-0.4, 0.4)), I("photo_frame|bud_vase|box_wood", "on", 0.6, of="book"), I("photo_frame", "back", 0.5), I("toy_car|yarn|tennis_ball", "front", 0.4), I("postcard", "lean", 0.4), I("hair_tie|pencil", "front", 0.35)],
    "tool_corner": [I("broom", "corner"), I("flat_mop|mop", "corner", 0.8), I("umbrella", "corner", 0.5), I("step_stool_flat", "lean", 0.6, x=(-0.8, 0.0)), I("push_broom", "corner", 0.35), I("bucket", p=0.7, x=(-0.9, 0.2), y=(-0.6, 0.5)), I("rag|sponge", p=0.4), I("bin_roll", p=0.4)],
    # the bench in the hall, a chest at the end of the bed
    "bench": [I("tote", "back", 0.8, x=(-0.9, -0.2), who="jess"), I("sweater|blanket", p=0.75, x=(0.2, 0.9), aim=0, spread=9, who="jess"), I("cap", p=0.7, who="nora"), I("shopper|handbag", "back", 0.4), I("tees|folded", "stack", 0.4, n=1), I("cap", "on", 0.4, of="sweater|blanket", who="mark"), I("novel|magazine", p=0.5, who="jess"), I("sunglasses|hair_tie", p=0.7, who="nora"), I("parcel_mailer|letter", p=0.6), I("leash|keys", p=0.5, who="mark"), I("water_bottle|steel_bottle", "back", 0.4, who="nora"), _odd(I("softball", "back"), I("dog_rope"), I("steel_bottle", "back"))],
}
# The second layer: small stuff that drifts into the gaps between the things above. Nobody puts it down on purpose, so it comes last and takes what room is left.
for _r, _l in {
    "desk": [I("letter", "pile", 0.55, n=(2, 3), at="back", size=0.030, x=(-0.7, 0.9), who="mark"), I("shaving", "scatter", 0.65, n=(2, 4), of="eraser|pencil", size=0.045), I("coins", "back", 0.4, who="mark"), I("sticky_ball|receipt_ball", "scatter", 0.6, n=(1, 2), size=0.09, x=(-0.2, 0.95), who="mark"), I("mint_tin", "near", 0.5, of="phone|mug|notebook", who="mark"), I("business_card", "scatter", 0.5, n=(1, 2), of="note_pad|notebook", size=0.05), I("binder_clip", "scatter", 0.65, n=(1, 2), size=0.06, y=(0.1, 0.9)), I("rubber_band", "scatter", 0.6, n=(1, 2), size=0.06), I("marker|pen", "near", 0.7, of="sheet", who="mark"), I("battery", p=0.4, y=(0.2, 0.9)), I("almond", "scatter", 0.35, n=(3, 5), of="mug", size=0.035), I("tape|washi", "back", 0.45), I("coaster", p=0.45, who="mark"), I("old_key|screws", "back", 0.3), I("gum_wrapper", p=0.45), I("scrap", "scatter", 0.5, n=(1, 2), of="sheet", size=0.07), I("lip_balm|plaster", p=0.3)],
    "counter_end": [I("stamps", "near", 0.5, of="letter|pen"), I("envelope_corner", "scatter", 0.7, n=(1, 2), of="letter|magazine", size=0.05), I("bread_clip", p=0.6, y=(-0.6, 0.9)), I("twist_tie", "scatter", 0.6, n=(1, 2), size=0.05), I("button", p=0.35), I("magnet", "back", 0.4), I("mint_tin|gum_wrapper", p=0.55, who="mark"), I("ticket", p=0.4), I("teabag", "near", 0.35, of="mug|teaspoon"), I("kernel", "scatter", 0.4, n=(2, 4), size=0.05, y=(0.0, 0.9)), I("plaster", p=0.3), I("sauce_packet", "scatter", 0.4, n=(1, 2), size=0.03, y=(0.2, 0.9)), I("maple_seed", p=0.3, who="theo"), I("coins", "near", 0.4, of="receipt|receipt_flat"), I("napkins", "back", 0.25), I("crayon", p=0.4, who="theo"), I("throat_drops", "back", 0.3)],
    "coffee_table": [I("popcorn", "scatter", 0.8, n=(4, 7), of="kid_cup|remote|magazine", size=0.09), I("coaster", "near", 0.6, of="coaster", gap=0.05), I("story_book|kid_book", p=0.6, y=(-0.7, 0.5), who="theo"), I("wagon|dino", p=0.6, who="theo"), I("thread", "scatter", 0.6, n=(2, 3), size=0.07, who="nora"), I("nail_polish", p=0.35, who="nora"), I("gum_wrapper", p=0.4, who="nora"), I("pencil|marker", p=0.6, who="theo"), I("napkins", p=0.35), I("elastics|hair_tie", p=0.6, who="nora"), I("battery_lid", "near", 0.55, of="gamepad"), I("almond", "scatter", 0.3, n=(2, 4), size=0.04), I("button", p=0.25), I("bracelet", p=0.4, who="nora"), I("receipt|ticket", p=0.4), I("snip", "scatter", 0.45, n=(2, 5), size=0.05, who="theo")],
    "side_table": [I("ticket|index_card", "on", 0.4, of="novel|book"), I("popcorn", "scatter", 0.45, n=(1, 3), size=0.05), I("thread|button", p=0.5, who="nora"), I("tealight|candle", p=0.45), I("gum_wrapper|tissue_used", p=0.4), I("battery|penny", p=0.4), I("bracelet|earbuds", p=0.45, who="nora"), I("film|magazine_rolled", p=0.2)],
    "nightstand": [I("hair_pins", p=0.45, who="jess"), I("throat_drops|pain_pills|blister", "back", 0.5, who="jess"), I("ticket|index_card", "on", 0.5, of="novel|book"), I("tweezers|nail_clipper", p=0.45, y=(-0.7, 0.4), who="jess"), I("button", p=0.35), I("bracelet", p=0.4, who="jess"), I("elastics|comb", p=0.35, who="jess"), I("pen|pencil", "near", 0.5, of="novel|book", who="jess"), I("penny|dime", p=0.35), I("thread", p=0.35), I("lens_case|thermometer", p=0.3), I("sticky|receipt_ball", p=0.35), I("tealight", p=0.3)],
    "nightstand_mark": [I("penny|dime", "scatter", 0.7, n=(1, 2), of="coins", size=0.05), I("blister|pain_pills", p=0.45, who="mark"), I("button", p=0.45), I("gum_wrapper|sticky_ball", p=0.5, who="mark"), I("earbuds|lost_earbud", p=0.45), I("mint_tin", p=0.35), I("ticket", "on", 0.5, of="novel"), I("screws|binder_clip", p=0.4, who="mark"), I("tweezers|nail_clipper", p=0.35), I("plaster", p=0.35), I("sticky", "near", 0.45, of="note_pad|index_card|novel", who="mark"), I("hair_tie", p=0.3, who="jess")],
    "bath_shelf": [I("nail_polish", "scatter", 0.7, n=(1, 2), size=0.05, y=(-0.6, 0.6)), I("tweezers|floss", "front", 0.5), I("elastics|hair_pins", "front", 0.4), I("lipstick|mascara", "front", 0.6, who="jess"), I("tealight", p=0.4), I("bracelet|button", "front", 0.4), I("cotton_pads", "back", 0.2), I("lens_case", "front", 0.35)],
    "bath_counter": [I("toothpaste", p=0.7, y=(-0.6, 0.4)), I("floss", p=0.5), I("mascara", p=0.6, who="jess"), I("lipstick|concealer", "scatter", 0.6, n=(1, 2), size=0.05, who="jess"), I("makeup_brush", p=0.5, who="jess"), I("nail_polish", "back", 0.5), I("hair_pins", p=0.5, who="jess"), I("tweezers|nail_clipper", p=0.5), I("lens_case", p=0.4), I("bracelet", p=0.35), I("plaster|blister", p=0.4), I("razor", p=0.4, who="mark"), I("deodorant", "back", 0.45, who="mark"), I("tealight", p=0.3)],
    "entry_console": [I("stamps", "near", 0.45, of="lamp|letter"), I("dog_tag", "near", 0.45, of="dish|vase"), I("button|bread_clip", "in", 0.6, of="dish"), I("maple_seed", "scatter", 0.6, n=(1, 2), size=0.06, y=(-0.9, 0.0), who="theo"), I("gum_wrapper", p=0.45, who="nora"), I("waste_bags", "back", 0.4), I("bracelet", p=0.4, who="nora"), I("carabiner|tag_ring", "near", 0.4, of="keys|dish"), I("mint_tin", p=0.35, who="mark"), I("ticket", p=0.4, who="mark"), I("stone|feather", p=0.45, who="theo"), I("twist_tie", p=0.35), I("screws", p=0.3, who="mark"), I("envelope_corner", "near", 0.4, of="letter"), I("nail_polish|hand_cream", "back", 0.25)],
    "sill": [I("stone", "scatter", 0.6, n=(1, 2), size=0.05, who="theo"), I("snail_shell|feather", p=0.5, who="theo"), I("dino|dino_down", p=0.45, who="theo"), I("maple_seed", p=0.4, who="theo"), I("string_ball", "back", 0.3), I("button|thread", p=0.45), I("tealight", p=0.35), I("twist_tie", p=0.4), I("pawn|bouncy|bottle_cap", p=0.35), I("nail_polish", "back", 0.25, who="nora"), I("shaving", p=0.2)],
    "drawer_junk": [I("", "fill", things=["mint_tin", "string_ball", "manual", "super_glue", "padlock", "adapter", "carabiner", "magnet", "whistle", "tealight", "stamps", "ticket", "bottle_opener", "birthday_candles", "sauce_packet", "twist_tie", "twist_tie", "bread_clip", "button", "gum_wrapper", "plaster", "thread", "pawn", "bouncy"])],
    "drawer_desk": [I("", "fill", things=["manual", "mint_tin", "padlock", "adapter", "sticky_ball", "ticket", "magnet", "gum_wrapper", "button", "scrap", "shaving", "shaving", "twist_tie", "lip_balm", "throat_drops", "coin_cell"])],
    "drawer_night": [I("", "fill", things=["throat_drops", "comb", "nail_clipper", "tweezers", "blister", "tealight", "hair_pins", "ticket", "button", "thread", "gum_wrapper", "mint_tin", "bracelet", "plaster", "film"])],
    "drawer_bath": [I("", "fill", things=["floss", "tweezers", "nail_clipper", "lens_case", "hair_pins", "elastics", "plaster", "plaster", "toothbrush", "nail_polish", "mascara", "lipstick", "comb", "button", "razor", "ointment"])],
    "closet_shelf": [I("towel", "on", 0.4, of="shoe_box|knits"), I("camera|film", "back", 0.35), I("button", "front", 0.5), I("lint", "front", 0.4), I("kid_sock", "front", 0.45), I("coins|receipt_ball", "front", 0.4), I("comb|hair_tie", "front", 0.4), I("shoe_polish", "front", 0.35), I("bin_roll|umbrella_folded", "front", 0.35, aim="along", spread=20), I("feather|ticket", "front", 0.3)],
    "garage_shelf": [I("screw_jar", "front", 0.7, n=(1, 2)), I("wood_glue", "front", 0.5), I("wood_scrap", p=0.6), I("bottle_cap", "scatter", 0.6, n=(1, 3), size=0.10, y=(-0.95, -0.2)), I("string_ball|padlock", "front", 0.6), I("tube|peg", "front", 0.5), I("stone", "front", 0.35, who="theo"), I("screws", "front", 0.6), I("flip_flop", "front", 0.3), I("receipt_ball", "front", 0.5, who="mark"), I("battery", "front", 0.45), I("super_glue|shoe_polish", "front", 0.4)],
    "kid_floor": [I("dino", "scatter", n=(2, 4), size=0.17, x=(-0.8, 0.3), y=(-0.6, 0.6), who="theo"), I("dino_down", "near", 0.7, of="dino", gap=0.03, who="theo"), I("block", "scatter", 0.9, n=(4, 8), size=0.16, x=(-0.7, 0.7), who="theo"), I("track", "scatter", 0.6, n=(2, 3), size=0.15, who="theo"), I("wagon", "near", 0.6, of="track|toy_car", who="theo"), I("kid_book|story_book", "scatter", 0.85, n=(1, 3), size=0.22, aim="any", who="theo"), I("snip", "scatter", 0.7, n=(4, 8), of="drawing|crayon_box", size=0.09, who="theo"), I("stickers", "near", 0.5, of="drawing"), I("broken_crayon", "near", 0.6, of="crayon_box|drawing"), I("kid_sock", "scatter", 0.7, n=(1, 2), size=0.5, who="theo"), I("dart", "scatter", 0.6, n=(1, 3), size=0.35), I("bouncy|pingpong", p=0.6), I("stick|stone|feather", p=0.6, who="theo"), I("popcorn|kernel", "scatter", 0.4, n=(1, 3), size=0.10), I("spinning_top|yoyo", p=0.5, who="theo"), I("bricks_stuck", "near", 0.8, of="bricks", gap=0.05, who="theo")],
    "hook_rail": [I("jacket_hang", "hook", 0.7, peg=(0, 4)), I("shed_key_hang|car_keys_hang", "hook", 0.5)],
    "workbench": [I("screw_jar", "back", n=(1, 3), x=(-0.6, 0.9), who="mark"), I("wood_glue", "back", 0.8, who="mark"), I("bottle_cap", "scatter", 0.7, n=(1, 3), size=0.09, who="mark"), I("padlock|carabiner", "back", 0.45), I("super_glue", p=0.45), I("sticky|index_card", p=0.45, who="mark"), I("battery", "scatter", 0.6, n=(1, 2), size=0.05), I("small_driver|stubby", p=0.6, who="mark"), I("picture_hooks|cable_ties", "back", 0.5), I("scrub_brush|sponge", "back", 0.3), I("rubber_band", p=0.4), I("nail_jar|bulb", "back", 0.35), I("gum_wrapper|receipt_ball", p=0.5, who="mark"), I("magnet", p=0.35), I("manual", "back", 0.45)],
    "laundry_shelf": [I("lint", "scatter", 0.8, n=(1, 2), size=0.10, y=(-0.95, 0.0)), I("button", "scatter", 0.7, n=(1, 2), size=0.05, y=(-0.95, -0.2)), I("washcloth", p=0.5), I("hair_tie|bracelet", "front", 0.6), I("stone", "front", 0.5, who="theo"), I("ticket|gum_wrapper", "front", 0.5), I("thread", "front", 0.45), I("pawn|bouncy", "front", 0.4), I("tube", "front", 0.35)],
    "stairs": [I("towel", "stack", 0.5, n=(1, 2), board=(0, 1, 2), at="at", x=(0.45, 0.85), aim=90), I("story_book|kid_book", p=0.6, board=(2, 1, 3), x=(0.3, 0.95), aim=0, spread=18, who="theo"), I("wagon|dino|dino_down", p=0.7, board=(3, 4, 0), x=(0.3, 0.95), who="theo"), I("kid_sock", p=0.6, board=(0, 1, 2, 3), x=(0.25, 0.95), who="theo"), I("block", p=0.5, board=(4, 3), x=(0.3, 0.95), who="theo"), I("bracelet|button", p=0.4, x=(0.2, 0.95), who="nora"), I("lotion|deodorant", p=0.3, board=(0, 3), x=(0.4, 0.95)), I("comb|hairbrush", p=0.35, board=(1, 2, 3), x=(0.3, 0.95), who="nora")],
    "shoes_wall": [I("flip_flop", p=0.6, who="nora"), I("maple_seed", "scatter", 0.8, n=(1, 3), size=0.25), I("stone|stick", p=0.55, who="theo"), I("kid_sock", p=0.6, who="theo"), I("one_shoe", "near", 0.4, of="one_shoe"), I("gum_wrapper|receipt_ball", p=0.4), I("bouncy", p=0.3), I("glove", p=0.35), I("shoe_polish", "back", 0.3)],
    "book_shelf": [I("stone|snail_shell", "front", 0.45, who="theo"), I("pawn|bouncy", "front", 0.35), I("ticket|pencil", "on", 0.45, of="book"), I("candle|tealight", "front", 0.45), I("film", "stack", 0.35, n=(1, 3), x=(0.3, 0.9)), I("button|old_key", "front", 0.35), I("feather|thread", "front", 0.3)],
    "tool_corner": [I("dart|tennis_ball|bouncy", p=0.5), I("lint", "scatter", 0.6, n=(1, 2), size=0.20), I("twist_tie|bottle_cap", p=0.4), I("peg|kid_sock", p=0.5), I("waste_bags|sponge", p=0.35), I("shopper_flat", "back", 0.3)],
    "bench": [I("kid_sock", p=0.5, who="theo"), I("maple_seed", "scatter", 0.5, n=(1, 2), size=0.08), I("bracelet|gum_wrapper", p=0.5, who="nora"), I("tennis_ball|stick", p=0.4), I("waste_bags|dog_tag", "near", 0.4, of="leash|keys"), I("coins|ticket", p=0.4), I("towel", p=0.35, spread=16), I("stone", p=0.3, who="theo"), I("receipt", p=0.35)],
}.items(): RECIPES[_r] = RECIPES[_r] + _l

RECIPES.update({
    # half craft place, half office: homework at one end, breakfast at the other, somebody pushed the middle together
    "dining_table": [I("napkins", p=0.6, x=(0.4, 0.8), y=(-0.8, -0.4)), I("homework", x=(-0.80, -0.55), y=(-0.70, -0.35), who="theo"), I("pencil", "on", 0.9, of="homework", who="theo"), I("eraser", "near", 0.9, of="homework", who="theo"), I("shaving", "scatter", 0.8, n=(2, 5), of="eraser", size=0.04), I("sharpener", "near", 0.6, of="eraser"), I("crayon_box", "near", 0.9, of="homework", side="back|left", who="theo"), I("crayon", "scatter", n=(3, 5), of="crayon_box", size=0.08, who="theo"), I("broken_crayon", "near", 0.5, of="crayon_box"), I("drawing", p=0.7, x=(-0.7, -0.1), y=(-0.4, 0.6), who="theo"),
                     I("bread_plate", x=(0.35, 0.75), y=(-0.75, -0.35), who="nora"), I("glass|kid_cup", "near", 0.9, of="bread_plate", side="back|right"), I("coffee_bag", "near", 0.6, of="bread_plate|glass", gap=0.06), I("tissue_used", "near", 0.6, of="bread_plate"), I("cereal_bowl", p=0.5, x=(0.0, 0.6), y=(0.3, 0.8), who="theo"), I("teaspoon", "near", 0.8, of="cereal_bowl", gap=0.02), I("mug", p=0.7, x=(-0.2, 0.9), y=(0.2, 0.8), who="mark"),
                     I("letter", "pile", 0.8, n=(2, 4), at="at", x=(-0.2, 0.25), y=(-0.2, 0.5), size=0.04, who="jess"), I("pen", "on", 0.7, of="letter", who="jess"), I("glasses_folded", "near", 0.7, of="letter", who="jess"), I("grocery_list", "near", 0.6, of="letter", who="jess"), I("magazine|newspaper", p=0.6, x=(-0.4, 0.6), y=(0.1, 0.8)), I("peg|bread_clip", "near", 0.7, of="coffee_bag"), I("jar_lid", p=0.5), I("candle", p=0.4, x=(-0.2, 0.3), y=(0.2, 0.8)), I("kernel|almond", "scatter", 0.5, n=(2, 4), size=0.06), I("hair_tie", p=0.5, who="nora"), I("toy_car|dino", p=0.6, who="theo"), I("snip", "scatter", 0.5, n=(3, 6), of="drawing", size=0.06), I("rubber_band|twist_tie", p=0.5), _odd(I("tape_measure", who="mark"), I("screwdriver", who="mark"), I("tennis_ball"), I("washi", who="nora"), p=0.9)],
    # Theo's desk: the work in the middle, a collection at the back, everything else where it fell
    "kid_desk": [I("drawing", x=(-0.15, 0.15), y=(-0.75, -0.35), work=True, who="theo"), I("marker", "scatter", n=(3, 5), of="drawing", size=0.06, who="theo"), I("colour_pencil", "scatter", 0.8, n=(2, 4), of="drawing", size=0.08, who="theo"), I("pen_cup", "back", 0.9, x=(0.3, 0.9)), I("glue", "near", 0.8, of="drawing", who="theo"), I("scissors", "near", 0.8, of="drawing|glue", who="theo"), I("snip", "scatter", n=(4, 9), of="scissors|glue|drawing", size=0.07, who="theo"), I("story_book|kid_book", "stack", 0.9, n=(2, 4), x=(-0.9, -0.5), y=(0.2, 0.9), who="theo"), I("dino", "on", 0.6, of="kid_book|story_book"), I("dino", "back", 0.8, n=(1, 2), who="theo"),
                 I("stone", "back", 0.9, n=(1, 2), who="theo"), I("snail_shell", "near", 0.7, of="stone", gap=0.02), I("feather", "near", 0.5, of="stone|snail_shell"), I("toy_car", "scatter", 0.8, n=(1, 3), size=0.10, who="theo"), I("brick", "scatter", 0.8, n=(2, 5), size=0.09, who="theo"), I("stickers", p=0.7, who="theo"), I("eraser", p=0.7, who="theo"), I("shaving", "scatter", 0.6, n=(2, 4), of="eraser", size=0.03), I("sharpener", "near", 0.5, of="eraser"), I("crayon", "scatter", 0.7, n=(2, 4), size=0.07, who="theo"), I("kid_cup", "back", 0.4), I("spinning_top|yoyo|bouncy", p=0.6, who="theo"), I("paper_ball", p=0.3), I("sticky", p=0.4), _odd(I("peg"), I("hairbrush", "back"), I("remote", "back"), I("bandage", "back"), p=0.8)],
    "kid_nightstand": [I("story_book|kid_book", "stack", n=(1, 3), x=(-0.6, 0.2), y=(-0.4, 0.4), who="theo"), I("water_bottle|kid_cup", "back", 0.8, who="theo"), I("stone", "scatter", 0.9, n=2, size=0.05, who="theo"), I("dino", "on", 0.5, of="story_book|kid_book"), I("flashlight", p=0.5, who="theo"), I("plaster", p=0.5), I("toy_car|wagon", p=0.7, who="theo"), I("brick", "scatter", 0.6, n=(1, 3), size=0.05, who="theo"), I("tissue_used", p=0.45), I("snail_shell|feather|maple_seed", p=0.6, who="theo"), I("crayon", p=0.5, who="theo"), I("quarter", "scatter", 0.6, n=2, size=0.03), I("dart|bouncy", p=0.5), I("lip_balm|throat_drops", "back", 0.3), _odd(I("sock_ball"), I("peg"), I("teaspoon"), p=0.7)],
    # Nora makes bracelets and hands; she writes with the left
    "nora_desk": [I("notebook|journal", x=(-0.2, 0.2), y=(-0.6, -0.1), work=True, who="nora"), I("pencil|pen", "on", 0.9, of="notebook|journal", who="nora"), I("phone", "near", 0.8, of="notebook|journal", side="left|front", who="nora"), I("cable", "cable", 0.9, of="phone"), I("headphones", p=0.7, x=(-0.9, 0.9), y=(0.0, 0.9), who="nora"), I("pen_cup", "back", 0.9, x=(-0.9, 0.0)), I("washi", "scatter", n=(3, 4), size=0.05, x=(0.3, 0.9), y=(0.0, 0.9), who="nora"), I("thread", "scatter", n=(4, 7), size=0.08, x=(0.2, 0.9), y=(-0.6, 0.4), who="nora"), I("bracelet", "scatter", n=(2, 3), of="thread", size=0.07, who="nora"), I("scissors", "near", 0.9, of="thread|bracelet", who="nora"), I("marker", "scatter", 0.8, n=(2, 4), size=0.08, who="nora"),
                  I("nail_polish", "scatter", 0.8, n=(1, 2), size=0.05, y=(0.0, 0.9), who="nora"), I("hair_tie", "scatter", n=(2, 4), size=0.07, who="nora"), I("lip_balm", p=0.8, who="nora"), I("sticky", "scatter", 0.7, n=(1, 3), size=0.06, who="nora"), I("mug|glass", p=0.7, y=(0.0, 0.9), who="nora"), I("book|novel", "stack", 0.8, n=(1, 3), at="back", x=(-0.9, -0.3), who="nora"), I("earbuds", p=0.5, who="nora"), I("gum_wrapper", "scatter", 0.6, n=(1, 2), size=0.06, who="nora"), I("hand_mirror|hairbrush", p=0.6, who="nora"), I("photo", p=0.5, who="nora"), I("candle|tealight", "back", 0.5), I("claw_clip", p=0.6, who="nora"), I("shaving", "scatter", 0.5, n=(1, 3), size=0.04), I("sheet", p=0.5, x=(-0.9, -0.3), who="nora"), _odd(I("softball", "back"), I("dog_rope", "back"), I("brick", who="theo"), I("battery"), p=0.8)],
    # what comes out of pockets and off the body
    "dresser_top": [I("photo_frame_big|photo_frame", "back", x=(-0.8, -0.2)), I("photo_frame", "back", 0.8, x=(-0.4, 0.6)), I("photo_frame", "back", 0.5, x=(0.2, 0.9)), I("jewel_box", "back", 0.8, x=(0.2, 0.8), who="jess"), I("ring_dish", p=0.8, x=(-0.3, 0.8), who="jess"), I("perfume", "back", n=(1, 2), who="jess"), I("receipt", "pile", 0.8, n=(2, 3), x=(-0.9, -0.2), y=(-0.7, 0.2), size=0.05, who="mark"), I("coins", "near", 0.9, of="receipt", who="mark"), I("lint_roller", p=0.7, aim="along", spread=25), I("folded_tee|tees", "stack", 0.6, n=(1, 3), x=(-0.9, 0.0), y=(-0.5, 0.3), who="jess"), I("hairbrush", p=0.6, who="jess"), I("hair_tie", "scatter", 0.8, n=(1, 3), size=0.06, who="jess"), I("lotion|hand_cream_up", "back", 0.7), I("deodorant", "back", 0.4, who="mark"), I("button", "scatter", 0.7, n=(1, 2), size=0.05), I("sock", p=0.5), I("bracelet", p=0.5, who="jess"), I("watch_shut", p=0.4), I("hair_pins", p=0.5), I("candle", "back", 0.5), I("ticket", p=0.5, who="mark"), I("wallet", p=0.3, who="mark"), I("lipstick|nail_polish", p=0.6, who="jess"), I("thread", p=0.4), I("tissue_flat", "back", 0.4), I("pen", p=0.5, who="mark"), _odd(I("screwdriver", who="mark"), I("mug", who="mark"), I("toy_car", who="theo"), I("tape_measure", who="mark"), p=0.85)],
    # the machine is a table: single socks, things out of trouser pockets, one stack that was folded
    "dryer_top": [I("tees|folded_tee", "stack", n=(2, 3), x=(-0.8, -0.3), y=(-0.2, 0.5), who="jess"), I("towel", "stack", 0.8, n=(1, 3), x=(0.3, 0.9), y=(0.0, 0.7), aim=90, who="jess"), I("kid_sock", "on", 0.75, of="towel|tees|folded_tee"), I("kid_sock", p=0.8, y=(-0.95, 0.3)), I("sock", p=0.7, y=(-0.9, 0.0)), I("sock_ball", "on", 0.6, of="tees|folded_tee|towel"), I("coins", "front", 0.8), I("button", "scatter", 0.7, n=(1, 2), size=0.04, y=(-0.95, -0.3)), I("stone", "front", 0.6, who="theo"), I("brick", "front", 0.6), I("lint", "scatter", 0.7, n=(1, 2), size=0.08), I("peg", "scatter", 0.7, n=(1, 3), size=0.06), I("receipt_ball|ticket", "front", 0.6), I("lint_roller", "back", 0.4), I("gum_wrapper", "front", 0.4), I("hair_tie", p=0.6), I("rag|washcloth", p=0.5), _odd(I("pawn", "front"), I("stubby", "front", who="mark"), I("sunglasses", "front"), p=0.95)],
    # over the fireplace, 15 to 20 cm deep: frames that somebody dusted round
    "mantel": [I("photo_frame_big", "back", x=(-0.75, -0.3)), I("photo_frame", "back", x=(-0.35, 0.1)), I("photo_frame", "back", 0.8, x=(0.3, 0.8), aim=150, spread=14), I("candle", "back", n=(1, 2), x=(0.0, 0.9)), I("tealight", "scatter", 0.8, n=(2, 3), size=0.06), I("matches", "near", 0.8, of="candle|tealight"), I("match", "near", 0.5, of="matches|tealight"), I("bud_vase", "back", 0.7), I("postcard|photo", "lean", 0.7, x=(-0.9, 0.9)), I("stone|feather", p=0.6, who="theo"), I("dino|toy_car", "front", 0.5, who="theo"), I("old_key|button", "front", 0.4), I("yarn", "back", 0.3), I("hair_tie|pen", "front", 0.4), I("letter", "lean", 0.4, of="candle|bud_vase"), _odd(I("tennis_ball", "back"), I("remote", "front", aim="along", spread=14), I("tape_measure", "back"), p=0.7)],
    "piano_top": [I("photo_frame_big|photo_frame", "back", x=(-0.8, -0.3)), I("photo_frame", "back", 0.6, x=(0.0, 0.5)), I("sheet", "pile", 0.8, n=(2, 4), at="at", x=(-0.3, 0.5), y=(-0.5, 0.3), size=0.05, who="jess"), I("book_big|notebook", "stack", 0.9, n=(1, 3), x=(0.4, 0.9), y=(-0.3, 0.4), who="jess"), I("pencil", "scatter", n=(1, 2), size=0.08, who="jess"), I("eraser", "near", 0.7, of="pencil"), I("coaster", p=0.8), I("tea_mug", "on", 0.4, of="coaster", who="jess"), I("glasses_folded|glasses", p=0.6, who="jess"), I("stickers", p=0.6), I("bud_vase", "back", 0.4), I("candle", "back", 0.4), I("yarn", p=0.3), I("shaving", "scatter", 0.4, n=(1, 3), size=0.03), I("hair_tie", p=0.5, who="nora"), I("rubber_band|clip", "scatter", 0.6, n=(1, 3), size=0.05), I("thread|button", p=0.4), I("throat_drops", "back", 0.4, who="jess"), _odd(I("brick", who="theo"), I("playing_card"), I("softball", "back"), p=0.85)],
    # nobody is tall enough to see it
    "fridge_top": [I("shopper_flat", "stack", 0.6, n=(1, 2), at="back"), I("napkins", "stack", 0.8, n=(1, 3), at="back", x=(-0.8, 0.2)), I("bulb_box|bin_box", "back", 0.6), I("flashlight", p=0.7), I("throat_drops|vitamins", "back", 0.6), I("birthday_candles", p=0.7), I("taper", "scatter", 0.6, n=(1, 2), size=0.05), I("matches|lighter", p=0.7), I("playing_card|pawn", p=0.4), I("rubber_band", p=0.5), I("magnet", "front", 0.6), I("string_ball", p=0.4), I("manual", "pile", 0.6, n=(1, 3), size=0.04), I("parcel_s", "back", 0.3), _odd(I("play_ball"), I("dart"), I("paint_brush", who="mark"), p=0.7)],
    # outside after lunch, a little wind: paper lies under something
    "patio_table": [I("glass", n=2, y=(-0.7, 0.7)), I("napkins", p=0.8), I("stone", "on", 0.9, of="napkins"), I("tealight|candle", x=(-0.2, 0.2), y=(-0.2, 0.3)), I("sunglasses", p=0.8, who="jess"), I("magazine", p=0.6, who="jess"), I("card_deck", p=0.5, who="nora"), I("playing_card", "scatter", 0.5, n=(2, 4), of="card_deck", size=0.06), I("bottle_cap", "scatter", 0.8, n=(1, 3), size=0.09), I("maple_seed", "scatter", 0.8, n=(2, 4), size=0.20), I("lighter|matches", "near", 0.8, of="tealight|candle", who="mark"), I("glove", p=0.4, who="jess"), I("seed_packet", p=0.5, who="jess"), I("plant", p=0.6, y=(-0.3, 0.9)), I("small_pot|pot", p=0.5), I("trowel|hand_fork", p=0.25), I("bread_plate", p=0.5), I("sauce_packet", "scatter", 0.6, n=(1, 3), size=0.04), I("hair_tie", p=0.5, who="nora"), I("steel_bottle|water_bottle", p=0.5), _odd(I("sharpener", who="theo"), I("dino_down", who="theo"), I("screws", who="mark"), p=0.9)],
    # the lid of the tank, 45 x 18 cm
    "toilet_tank": [I("novel|magazine_rolled", p=0.6, spread=16), I("tissue_flat|room_spray", "back", 0.8), I("candle|tealight", p=0.6), I("matches", "near", 0.7, of="candle|tealight"), I("hair_tie", p=0.7), I("hair_pins|bracelet", p=0.4), I("toy_car", p=0.5, who="theo"), I("tube", p=0.4), I("bouncy|brick", p=0.3), I("pencil", p=0.35, who="mark"), I("cotton_pads", "back", 0.2)],
    # medicine cupboard, 12 cm deep, not sorted since winter
    "medicine_shelf": [I("", "line", things=["vitamins", "pill_bottle", "syrup", "plasters", "deodorant", "dropper", "nail_polish", "hand_cream_up", "shaving_foam", "bandage"], dense=0.7, spread=28), I("plaster_box|pain_pills", "front", 0.7), I("allergy_pills", "on", 0.6, of="plaster_box|pain_pills"), I("ointment", "front", 0.7), I("blister", "front", 0.7), I("thermometer", "front", 0.7, aim="along", spread=10), I("plaster", "scatter", 0.7, n=(1, 3), size=0.04, y=(-0.9, 0.2)), I("tweezers", "front", 0.5), I("elastics|hair_tie", "front", 0.5), I("button|penny", "front", 0.4), _odd(I("toy_car", "front"), I("battery", "front"), p=0.4)],
    "drawer_medicine": [I("", "fill", things=["cold_pack", "throat_drops", "plaster_box", "bandage", "pain_pills", "allergy_pills", "ointment", "thermometer", "pill_bottle_lying", "blister", "blister", "scissors"]), I("", "fill", things=["plaster", "plaster", "plaster", "plaster", "tweezers", "nail_clipper", "dropper", "lip_balm", "hair_tie", "button", "penny", "receipt_ball", "lens_case", "dice"])],
    "drawer_makeup": [I("", "fill", things=["makeup_pouch", "hand_mirror", "hairbrush", "eyeshadow", "blush", "powder_brush", "comb", "claw_clip", "cotton_pads"]), I("", "fill", things=["mascara", "mascara", "lipstick", "lipstick", "lipstick", "makeup_brush", "makeup_brush", "makeup_brush", "concealer", "nail_polish", "nail_polish", "nail_polish", "tweezers", "nail_clipper", "hair_pins", "elastics", "lip_balm", "lip_balm", "hair_tie", "hair_tie", "hair_tie", "penny", "plaster", "bracelet"])],
    # under a bed (shelf(w, d, h) with h = free height, or floor()): what rolled there
    "under_bed": [I("parcel_flat|shoe_box", x=(-0.8, 0.8), y=(0.0, 0.8)), I("lint", "scatter", n=(3, 6), size=0.35), I("kid_sock", "scatter", 0.9, n=(1, 3), size=0.40), I("sock", p=0.6), I("dart", "scatter", 0.6, n=(1, 2), size=0.4), I("tennis_ball|bouncy", p=0.8), I("brick", "scatter", 0.8, n=(1, 3), size=0.3), I("pencil", p=0.7), I("kid_book|novel", p=0.6, aim="any"), I("hair_tie", "scatter", 0.7, n=(1, 2), size=0.3), I("toy_car|dino_down", p=0.7), I("popcorn|penny", p=0.5), I("slippers", p=0.3, spread=40), I("gum_wrapper|receipt_ball", p=0.6), I("dog_bone", p=0.3)],
})
# A drawer is filled once, big things first: all "fill" lines become one, and about every seventh thing is missing, another one in every drawer.
for _r in [q for q in RECIPES if q.startswith("drawer_")]:
    _f = [q for q in RECIPES[_r] if q.get("how") == "fill"]; RECIPES[_r] = [I("", "fill", things=[w for q in _f for w in q["things"]], most=0.86)] + [q for q in RECIPES[_r] if q.get("how") != "fill"]
