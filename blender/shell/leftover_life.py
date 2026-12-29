"""What people and door technicians leave on the shell (part "leftovers"): labels and stickers on the garage door and its opener, the wiring of the opener, a note at its button,
label tape on one switch plate, a date sticker. One material for all prints: lo_print (assets-src/generated/d_leftovers/make.mjs, cells in atlas.json there).

Works with both mesh builders of the shell: hardware.MB and common_shell.Buf (both have face(points, normals, uvs, material)).
A print is drawn in the XZ plane of its own frame M, middle at the origin, and looks to local -Y, like every wall device. Nothing here has a collider."""
import json, math, random
from mathutils import Matrix, Vector
import hl

RAD, MAT, TAU = math.radians, "lo_print", 2 * math.pi
with open(f"{hl.ROOT}/assets-src/generated/d_leftovers/atlas.json", encoding="utf-8") as _f: ATLAS = json.load(_f)

def place(x, y, z, yaw=0.0, roll=0.0):
    """Frame of a print: middle, yaw in degrees about Z (0 looks to -Y, 180 to +Y, -90 to -X), roll = how crooked it was stuck on."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(RAD(yaw), 4, "Z") @ Matrix.Rotation(RAD(roll), 4, "Y")

def _uv(name, u, v):
    c = ATLAS[name]; return c["x"] + min(max(u, 0.004), 0.996) * c["w"], 1.0 - (c["y"] + c["h"] - min(max(v, 0.004), 0.996) * c["h"])      # the list counts from the top, pictures in Blender from the bottom

def size(name): return ATLAS[name]["mm"][0] / 1000, ATLAS[name]["mm"][1] / 1000

def _new(b): getattr(b, "_new", lambda: None)()      # hardware.MB welds equal points of one solid; every print is a solid of its own

def label(b, name, M, off=0.0003, bend=None, nx=1, nz=1, back=None, scale=1.0):
    """A whole print. off = how far it stands off the wall (its thickness), bend(u, v) adds to that (u to the right, v up, 0..1); back = cell of the rear side when it can be seen."""
    w, h = (q * scale for q in size(name)); f = lambda u, v: -(off + (bend(u, v) if bend else 0.0)); e = 1e-3; R = M.to_3x3()
    def at(u, v): return M @ Vector(((u - 0.5) * w, f(u, v), (v - 0.5) * h))
    def normal(u, v):
        if not bend: return R @ Vector((0, -1, 0))
        a, c = (f(min(u + e, 1), v) - f(max(u - e, 0), v)) / ((min(u + e, 1) - max(u - e, 0)) * w), (f(u, min(v + e, 1)) - f(u, max(v - e, 0))) / ((min(v + e, 1) - max(v - e, 0)) * h); return (R @ Vector((a, -1, c))).normalized()
    for side in (0, 1) if back else (0,):
        _new(b)
        for i in range(nx):
            for j in range(nz):
                q = [(i / nx, j / nz), ((i + 1) / nx, j / nz), ((i + 1) / nx, (j + 1) / nz), (i / nx, (j + 1) / nz)]; n = [normal(*p) for p in q]
                if side: b.face([tuple(at(*p) - k * 0.0002) for p, k in zip(q, n)][::-1], [tuple(-k) for k in n][::-1], [_uv(back, *p) for p in q][::-1], MAT)
                else: b.face([tuple(at(*p)) for p in q], [tuple(k) for k in n], [_uv(name, *p) for p in q], MAT)

def cut(b, name, M, outline, off=0.0003):
    """A print of any convex or star-shaped outline [(u, v), ...] around its middle (u, v in 0..1): round stickers, torn pieces."""
    w, h = size(name); n = tuple(M.to_3x3() @ Vector((0, -1, 0))); P = [tuple(M @ Vector(((u - 0.5) * w, -off, (v - 0.5) * h))) for u, v in outline]; U = [_uv(name, u, v) for u, v in outline]
    mu, mv = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline); c, cu = tuple(M @ Vector(((mu - 0.5) * w, -off, (mv - 0.5) * h))), _uv(name, mu, mv); _new(b)
    for i in range(len(P)): j = (i + 1) % len(P); b.face([c, P[i], P[j]], [n, n, n], [cu, U[i], U[j]], MAT)

def disc(b, name, M, r=0.455, n=22, off=0.0003): cut(b, name, M, [(0.5 + r * math.cos(TAU * i / n), 0.5 + r * math.sin(TAU * i / n)) for i in range(n)], off)

def _torn(seed, u0, u1, n=9, amp=0.05):
    """A torn edge from bottom to top: [(u, v), ...] between u0 and u1."""
    r = random.Random(seed); return [(u0 + (u1 - u0) * i / n + (r.uniform(-amp, amp) if 0 < i < n else 0), i / n) for i in range(n + 1)]

# ------------------------------------------------------------------ garage door. Frame of the opening: X to the east, Y into the garage, Z = 0 on the slab
def section(b, i, x_panel, yb, DW, mrg):
    """Prints on the back of section i. x_panel(c) = middle of panel c, yb = the back sheet; the panels are stamped 3 mm into it."""
    y = yb - 0.0030
    if i == 0:
        label(b, "bracket", place(DW - mrg - 0.058, y, 0.1400, 180, 1.3))                                # beside the bracket of the cable, right side whole
        M = place(-DW + mrg + 0.060, y, 0.1420, 180, -2.2); e = _torn(3, 0.40, 0.56)                      # left side: somebody tried to pull it off and gave up. What faces the wall is seen from behind, so u = 0 is the side towards the middle of the door
        cut(b, "bracket", M, [(0, 1), (0, 0)] + e, 0.0006); cut(b, "back", M @ Matrix.Diagonal((0.048 / 0.022, 1, 0.045 / 0.038, 1)) @ Matrix.Translation((0.0061, 0, 0)), [(0.02, 0.03), (0.98, 0.10), (0.90, 0.52), (0.99, 0.93), (0.05, 0.97)], 0.0003)
    if i == 1:
        label(b, "maker", place(x_panel(6) - 0.09, y, 0.3000, 180, 1.7))                                  # of the maker, by hand, in a panel nobody looks at
        x = x_panel(1); disc(b, "planet", place(x - 0.112, y, 0.232, 180, 14)); disc(b, "digger", place(x + 0.031, y, 0.206, 180, -9))        # Theo, 0.85 m above the floor: as high as he likes to reach
        r = random.Random(12); cut(b, "residue", place(x - 0.024, y, 0.321, 180, 40), [(0.5 + (0.40 + r.uniform(-0.09, 0.04)) * math.cos(TAU * k / 13), 0.5 + (0.38 + r.uniform(-0.12, 0.05)) * math.sin(TAU * k / 13)) for k in range(13)], 0.0002)      # and one that came off, all but the paper

# softball marks on the outside (x from the west end, z from the lower edge of the section, radius, depth): Nora pitches against the door, the foam behind the sheet gives a little and stays that way
def dents(i, mrg, step):
    return {1: ((mrg + 4 * step + 0.205, 0.298, 0.040, 0.0028), (mrg + 3 * step + 0.428, 0.214, 0.034, 0.0018)), 2: ((mrg + 4 * step + 0.117, 0.187, 0.036, 0.0022),)}.get(i, ())

def dented(b, sides, y, dent, mat, off, n=10):
    """Floor of a panel that looks to -Y with one round dent. sides: its four edges as lists of (x, z), counter-clockwise from the lower left corner, each from corner to corner. off = UV offset of the plain floor."""
    x0, z0, r, d = dent; uv = lambda p: (p[0] + off[0], p[1] + off[1]); g = [-r + 2 * r * k / n for k in range(n + 1)]
    def deep(x, z): q = math.hypot(x, z) / r; return d * (0.5 + 0.5 * math.cos(math.pi * q)) if q < 1 else 0.0
    def slope(x, z): q = math.hypot(x, z); s = -d * 0.5 * math.pi / r * math.sin(math.pi * q / r) if 1e-9 < q < r else 0.0; return (s * x / q, s * z / q) if s else (0.0, 0.0)
    def nrm(x, z): a, c = slope(x, z); l = math.sqrt(a * a + c * c + 1); return (a / l, -1 / l, c / l)
    inner = [[(x0 + q, z0 - r) for q in g], [(x0 + r, z0 + q) for q in g], [(x0 - q, z0 + r) for q in g], [(x0 - r, z0 - q) for q in g]]
    _new(b)
    for a, c in zip(sides, inner): P = [*a, *reversed(c)]; b.face([(x, y, z) for x, z in P], [(0, -1, 0)] * len(P), [uv(p) for p in P], mat)
    for i in range(n):
        for j in range(n): Q = [(g[i], g[j]), (g[i + 1], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j + 1])]; b.face([(x0 + p, y + deep(p, q), z0 + q) for p, q in Q], [nrm(p, q) for p, q in Q], [uv((x0 + p, z0 + q)) for p, q in Q], mat)

def opener(fr, mo, tr, op, face, yv, tx, ceil, za, zr, ym, zs):
    """Wiring and labels of the opener. fr = what stands still, mo = the motor unit (its frame is at zr), tr = the trolley (its frame is at za).
    Bell wire from both photo eyes up the wall, along the corner under the ceiling and across it to the motor, held by staples where somebody could reach; the power cord to an outlet in the ceiling."""
    r = random.Random(29)
    for s in (-1, 1):
        x = s * (tx + 0.095); up = [0.33, *(0.62 + 0.415 * k + r.uniform(-0.09, 0.09) for k in range(6)), ceil - 0.060]; top = ceil - 0.0085; xs = [s * (tx + 0.02), s * 1.96, s * 1.21, s * 0.58, s * 0.075]
        P = [(s * (tx + 0.049), yv + 0.058, 0.186), (s * (tx + 0.050), yv + 0.058, 0.212), (s * (tx + 0.072), face + 0.045, 0.262), *((x + r.uniform(-0.004, 0.004), face + 0.0018, z) for z in up), (x - s * 0.022, face + 0.0018, top)]
        for a, c in zip(xs, xs[1:]): P += [(a, face + 0.0018, top), ((a + c) / 2, face + 0.0018, top - r.uniform(0.002, 0.009))]                       # it hangs a little between two staples
        P += [(xs[-1], face + 0.0018, top), (s * 0.052, face + 0.022, ceil - 0.0018), (s * 0.047, 1.05, ceil - 0.0018), (s * 0.044, 1.62, ceil - 0.0060), (s * 0.040, 2.24, ceil - 0.0018), (s * 0.033, ym + 0.010, ceil - 0.0022), (s * 0.028, ym + 0.046, ceil - 0.022), (s * 0.026, ym + 0.052, zr + 0.066)]
        fr.tube(hl.catmull(P, 2), (0.0013, 0.0013), "plastic_white", 5, up=(0.31, 0.95, 0.03), caps=False)
        for z in up[2 if s < 0 else 1:-1]: fr.box((x - 0.0062, face - 0.0002, z - 0.0012), (x + 0.0062, face + 0.0036, z + 0.0012), "op_galv", 0.0004)
        for q in xs[1:-1]: fr.box((q - 0.0012, face - 0.0002, top - 0.0062), (q + 0.0012, face + 0.0036, top + 0.0062), "op_galv", 0.0004)
        for q in (1.05, 2.24): fr.box((s * 0.045 - 0.0062, q - 0.0012, ceil - 0.0036), (s * 0.045 + 0.0062, q + 0.0012, ceil + 0.0002), "op_galv", 0.0004)
    z = 0.64; label(fr, "tape", place(-(tx + 0.095) + 0.006, face, z, 180, 4), 0.0005, lambda u, v: 0.0028 * math.exp(-((u - 0.58) / 0.045) ** 2) + 0.004 * max(0, u - 0.90) * 10 * v, 14, 1, scale=0.62)       # the staples were empty: masking tape
    label(fr, "warn", place(0.420, face, zs + 0.130, 180, -1.8), 0.0004, lambda u, v: 0.011 * max(0.0, 1 - math.hypot(u - 1, v) / 0.42) ** 2, 6, 4, back="back")          # over the spring, one corner has let go
    for u, v in ((-0.047, 0.026), (0.048, 0.024)): fr.box((0.420 + u - 0.0060, face, zs + 0.130 + v - 0.0009), (0.420 + u + 0.0060, face + 0.0014, zs + 0.130 + v + 0.0009), "op_galv", 0.0003)
    # outlet in the ceiling behind the motor, plug and cord
    x, y = 0.310, ym + 0.500; fr.box((x - 0.0373, y - 0.0583, ceil - 0.0052), (x + 0.0373, y + 0.0583, ceil), "plastic_white", 0.0018); fr.box((x - 0.0166, y - 0.0333, ceil - 0.0070), (x + 0.0166, y + 0.0333, ceil - 0.0050), "plastic_white", 0.0008)
    for q in (-0.0063, 0.0063): fr.box((x + q - 0.0011, y - 0.0220, ceil - 0.0071), (x + q + 0.0011, y - 0.0136, ceil - 0.0069), "plastic_black", 0)
    fr.box((x - 0.0140, y + 0.0040, ceil - 0.0330), (x + 0.0140, y + 0.0316, ceil - 0.0071), "plastic_grey", 0.0040); fr.cyl(0.0050, 0.020, "plastic_grey", (x, y + 0.018, ceil - 0.0520), "z", 10, 0.001, r2=0.0068)
    fr.tube(hl.catmull([(-0.040, ym + 0.356, zr + 0.030), (-0.040, ym + 0.392, zr + 0.027), (0.004, ym + 0.446, zr - 0.034), (0.108, ym + 0.492, zr - 0.086), (0.226, ym + 0.528, zr - 0.058), (0.298, ym + 0.529, zr + 0.022), (x, y + 0.018, ceil - 0.0505)], 5), (0.0034, 0.0034), "plastic_grey", 8, caps=False)
    mo.cyl(0.0062, 0.014, "plastic_black", (-0.040, ym + 0.352, 0.030), "y", 12, 0.001)                     # where it leaves the housing
    label(mo, "service", place(-0.150, ym + 0.205, 0.004, -90, 2.4))                                        # the overdue service, on the side one sees from the house door
    tr.tube([(0.005, 0.014, -0.272), (0.003, 0.020, -0.290), (0.004, 0.0232, -0.3115)], (0.0007, 0.0007), "plastic_white", 4, caps=False); label(tr, "pull", place(0.004, 0.0232, -0.3390, 180, 7), 0.0002, lambda u, v: 0.0030 * (1 - v) ** 2, 1, 4, back="back")      # tag on the red cord, in front of the handle

def note(b):
    """At the button inside the garage: Jess, and Mark below it. Frame of the button: its middle on the wall, looks to -Y; the plate ends 57.5 mm below it."""
    h = size("note")[1]; z = -0.0575 - 0.0105 - h / 2; label(b, "note", place(-0.003, 0, z, 0, -2.6), 0.0004, lambda u, v: 0.0075 * (1 - v) ** 2 + 0.006 * max(0.0, u + (1 - v) - 1.45), 5, 7, back="back")
    label(b, "tape", place(-0.006, 0, z + h / 2 - 0.0045, 0, 2.0), 0.0010, lambda u, v: 0.0022 * max(0.0, 0.10 - u) * 10, 6, 1, scale=0.66)

def on_switch(b, M, names, gang=0.0465):
    """Label tape above the rockers of a switch plate. M = frame of the plate (common_shell._by_hand), its flat front is 5.2 mm off the wall and has 25 mm above every rocker."""
    r = random.Random(len(names) * 7 + 1)
    for k, n in enumerate(names): label(b, n, M @ Matrix.Translation(((k - (len(names) - 1) / 2) * gang + r.uniform(-0.0012, 0.0012), -0.0052, 0.0452)) @ Matrix.Rotation(RAD((-1.6, 1.1, -0.7)[k % 3]), 4, "Y"), 0.0003)

def on_cover(b, name, M, r, z, tilt, at=0.0):
    """Round sticker on the sloping cover of a ceiling device. M: local +Z points down out of the ceiling; r, z = where on the cover, tilt = its slope there in degrees, at = direction in degrees."""
    a, t = RAD(at), RAD(tilt); c, s = math.cos(a), math.sin(a); n = Vector((c * math.sin(t), s * math.sin(t), math.cos(t))); ex = Vector((-s, c, 0)); ey = -n; ez = ex.cross(ey); F = Matrix.Identity(4)
    for i in range(3): F[i][0], F[i][1], F[i][2], F[i][3] = ex[i], ey[i], ez[i], (r * c, r * s, z)[i]
    disc(b, name, M @ F, 0.49, 18, 0.00025)
