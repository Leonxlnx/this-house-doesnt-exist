"""Shared forms of the small electronics (key small_desk): moulded bodies from outline rings, touch screens, plugs, keys."""
import math
import numpy as np
import hl
from desk_common import RAD, join, np_mesh, paint, use
AT = "dsk_atlas"

def oval(a, b, n=28, k=2.0):
    """Superellipse outline: k = 2 ellipse, 4 nearly a rounded box."""
    out = []
    for i in range(n): t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); out.append((a * math.copysign(abs(c) ** (2 / k), c), b * math.copysign(abs(s) ** (2 / k), s)))
    return out

def loft(ctx, name, rings, sw="p_black", bands=None, caps=(True, True), angle=38, mat=None):
    """Skin over rings of 3D points (same count, seen from the end of the path they run counter clockwise around the direction of travel). bands: {ring index: swatch} colours the strip behind that ring; -1 = first cap, -2 = last cap."""
    n = len(rings[0]); V = [p for r in rings for p in r]; F = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(rings) - 1) for i in range(n)]; m = len(F)
    if caps[0]: F.append(list(range(n))[::-1])
    if caps[1]: F.append([(len(rings) - 1) * n + i for i in range(n)])
    loops = sum(len(f) for f in F); o = np_mesh(name, V, F, np.zeros((loops, 2)), ctx.mat(mat or AT), None, angle)
    if mat: hl.uv_box(o); return o
    paint(ctx, o, sw)
    for k, s in (bands or {}).items():
        mask = np.zeros(loops, bool)
        if k >= 0: mask[k * n * 4:(k + 1) * n * 4] = True
        elif k == -1: mask[m * 4:m * 4 + n] = True
        else: mask[loops - n:] = True
        paint(ctx, o, s, mask)
    return o

def shell(ctx, name, w, h, r, prof, sw="p_black", bands=None, seg=5, mat=None, angle=38, caps=(True, True), outline=None):
    """Flat body lying on the table: prof = [(inset, z), ...] from the bottom up."""
    if outline: rings = [[(*p, z) for p in outline(i)] for i, z in prof]
    else: rings = [[(x, y, z) for x, y in hl.rounded_rect(w - 2 * i, h - 2 * i, max(r - i, 0.0003), seg)] for i, z in prof]
    return loft(ctx, name, rings, sw, bands, caps, angle, mat)

def edge(z0, z1, r0, r1, seg=3):
    """Profile of a slab with rounded lower (r0) and upper (r1) edge."""
    a = [(r0 * (1 - math.sin(math.pi / 2 * i / seg)), z0 + r0 * (1 - math.cos(math.pi / 2 * i / seg))) for i in range(seg + 1)] if r0 > 0 else [(0, z0)]
    b = [(r1 * (1 - math.cos(math.pi / 2 * i / seg)), z1 - r1 * (1 - math.sin(math.pi / 2 * i / seg))) for i in range(seg + 1)] if r1 > 0 else [(0, z1)]; return a + b

def patch(ctx, name, w, h, r, at, sw, t=0.0001, seg=3, axis="z", bev=0):
    """Thin plate on a surface that looks along axis ('z', '-z', 'y', '-y', 'x', '-x'); w runs level, h up."""
    o = hl.extrude(name, hl.rounded_rect(w, h, r, seg) if r else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], t, (0, 0, 0), None, None, bev, 1); rot = {"z": (0, 0, 0), "-z": (180, 0, 0), "-y": (90, 0, 0), "y": (90, 0, 180), "x": (90, 0, 90), "-x": (90, 0, -90)}[axis]
    paint(ctx, o, sw); from_ = hl.Matrix.Translation(at) @ hl.Matrix.Rotation(RAD(rot[2]), 4, "Z") @ hl.Matrix.Rotation(RAD(rot[0]), 4, "X"); o.data.transform(from_); o.data.update(); return o

def screen(ctx, parent, w, h, r, at, rot=(0, 0, 0), t=0.0005, part="screen", mat="dsk_screen", name="screen"):
    """Glass with a picture that app/src/behaviors/gadget_screen.js draws: lies in x, y, looks along +z, top of the picture towards +y."""
    o = hl.extrude(name, hl.rounded_rect(w, h, r, 4), t, (0, 0, 0), None, None, 0.0002, 1); use(ctx, o, mat); hl.uv_unit(o, "z"); o.parent = parent; o.location = at; o.rotation_euler = [RAD(a) for a in rot]; ctx.hs(o, {"part": part}); return o

def outlet(ctx, at=(0, 0, 0), axis="z", sw="p_soft"):
    """The three holes of a US outlet, as dark plates on a face. Width 14 mm, the round hole towards -v."""
    P = [patch(ctx, "slot", 0.0018, 0.0082, 0, (-0.0064, 0.0036, 0), sw), patch(ctx, "slot", 0.0018, 0.0068, 0, (0.0064, 0.0036, 0), sw), patch(ctx, "earth", 0.0050, 0.0052, 0.0024, (0, -0.0072, 0), sw)]; o = join(P, "outlet"); r = {"z": (0, 0, 0), "-y": (90, 0, 0)}[axis]
    o.data.transform(hl.Matrix.Translation(at) @ hl.Matrix.Rotation(RAD(r[0]), 4, "X")); o.data.update(); return o

def pyramid(x, y, w, h, z0, z1, inset):
    """Key top with sloped sides: 4 lower and 4 upper points, 5 faces."""
    lo = [(x - w / 2, y - h / 2, z0), (x + w / 2, y - h / 2, z0), (x + w / 2, y + h / 2, z0), (x - w / 2, y + h / 2, z0)]; a, b = w / 2 - inset, h / 2 - inset
    return lo + [(x - a, y - b, z1), (x + a, y - b, z1), (x + a, y + b, z1), (x - a, y + b, z1)], [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
