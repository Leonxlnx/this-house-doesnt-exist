"""One sheet of letter paper, 8.5 x 11 in. n = 0 neighbourhood letter, 1 electric bill, 2 school notice, 3 permission slip, 4 recipe, 5 maths homework, 6 blank, 7 takeout menu.
state = flat (was folded, corners up), fold (folded in three, stands open), half (folded once, lies closed), curl (from the printer), ball (thrown away). flat=True: the flat sheet pressed in a pile, folds and corners under 1.5 mm."""
import math, random
import bmesh
import numpy as np
import hl
from desk_common import bend, cell, dogear, limp, noise2, np_mesh, prop, rest, slab, reading, PAPER as SHEET
META = {"id": "sheet", "size": [0.216, 0.279, 0.004], "room": "f1_kitchen"}
W, H = 0.2159, 0.2794

def ball(ctx, root, cellname, seed, R=0.031, mass=0.0045, name="crumpled paper"):
    """Crumpled paper: many flat facets between sharp ridges."""
    r = np.random.default_rng(seed + 5); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); P = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    C = r.normal(size=(64, 3)); C /= np.linalg.norm(C, axis=1, keepdims=True); d = R * r.uniform(0.78, 1.08, 64); dots = P @ C.T; plane = np.where(dots > 0.25, d / np.maximum(dots, 0.25), 9); rad = np.minimum(plane.min(1), R * 1.12); near = np.sort(plane, axis=1); seam = np.clip((near[:, 1] - near[:, 0]) / 0.0016, 0, 1)
    C2 = r.normal(size=(150, 3)); C2 /= np.linalg.norm(C2, axis=1, keepdims=True); q = np.sort(np.arccos(np.clip(P @ C2.T, -1, 1)), axis=1); ridge = np.clip((q[:, 1] - q[:, 0]) / 0.16, 0, 1); rad = rad + R * (0.050 * (1 - seam) - 0.115 * (1 - ridge) ** 2 + 0.085 * ridge) * r.uniform(-1, 1, 150)[np.argmax(P @ C2.T, axis=1)]
    V = P * rad[:, None] * [1.06, 0.97, 0.90]; UV = []
    for f in F: c = V[f].mean(0); k = int(np.argmax(C2 @ (c / np.linalg.norm(c)))); a = (k * 0.618) % 1; ou, ov = (k * 0.37) % 0.7, (k * 0.71) % 0.7; e1 = np.cross(C2[k], [0.3, 0.5, 0.81]); e1 /= np.linalg.norm(e1); e2 = np.cross(C2[k], e1); ca, sa = math.cos(a * 6.28), math.sin(a * 6.28); UV += [cell(cellname, ou + 0.15 + (V[i] @ e1 * ca + V[i] @ e2 * sa) / W, ov + 0.15 + (V[i] @ e2 * ca - V[i] @ e1 * sa) / H) for i in f]
    o = rest(np_mesh("ball", V, F, UV, ctx.mat("dsk_atlas"), None, 24)); o.parent = root; ctx.col_hull(o, root, 40); return prop(ctx, root, mass, "paper", name, restitution=0.25, rolls=True)

def build(ctx, seed=0, n=0, state="flat", flat=False):
    n %= 8; root = ctx.root("sheet"); r = random.Random(seed * 13 + n); front = "paper_big" if n == 6 else f"sheet_{n}"
    if state == "ball": return ball(ctx, root, front, seed)
    name = {1: "electric bill", 2: "school notice", 3: "permission slip", 4: "recipe", 5: "homework", 6: "sheet of paper", 7: "takeout menu"}.get(n, "letter"); under = limp(seed + n, 0.0005, 9); a, b = H / 2 - 0.0931, H / 2 - 0.1863
    if state == "fold":                                                        # C fold: the lower third comes up, the upper third over it, both spring open
        up, dn = r.uniform(24, 34), r.uniform(9, 17); f = bend([(b, dn, 0.003), (a, up, 0.003)], lambda s: 0.9 * np.sin(s * 22), H + 0.02)
        def fn(x, y): Y, Z = f(y); return x, Y, Z + 0.0006 * noise2(x, y, 8, seed)
        o = slab(ctx, "sheet", W, H, front, "paper_big", fn=fn, nx=6, ny=30, angle=30); low = -min(v.co.z for v in o.data.vertices); rest(o); o.parent = root; zs = [v.co.z for v in o.data.vertices]; ctx.col(root, (W - 0.01, 0.092, 0.0014), (0, 0, 0.0010))
        for s0, s1 in ((a, H / 2), (-H / 2, b)): (y0, z0), (y1, z1) = [tuple(float(q) for q in f(np.array(s))) for s in (s0, s1)]; ctx.col(root, (W - 0.01, math.hypot(y1 - y0, z1 - z0), 0.0014), (0, (y0 + y1) / 2, (z0 + z1) / 2 + low + 0.0008), (math.degrees(math.atan2(z1 - z0, y1 - y0)), 0, 0))
        return prop(ctx, root, 0.0045, "paper", name, behavior=SHEET, **reading(0.40))
    if state == "half":                                                        # folded once with the print outside, springs a little
        f = bend([(0, 173, 0.0012)], None, H + 0.02, anchor=-H / 4)
        def fn(x, y): Y, Z = f(y); return x, Y + H / 4, Z + under(x, y) * 0.5 + 0.0002
        o = slab(ctx, "sheet", W, H, "paper_big", front, fn=fn, nx=5, ny=34, angle=30); rest(o); o.parent = root; ctx.col(root, (W - 0.01, H / 2 - 0.01, 0.0022), (0, 0, 0.0013)); return prop(ctx, root, 0.0045, "paper", name, behavior=SHEET, **reading(0.40))
    if state == "curl":
        k = r.uniform(1.6, 2.6); f = bend((), lambda s: k * (0.4 + (np.abs(s) / 0.14) ** 2), H + 0.02)
        def fn(x, y): Y, Z = f(y); return x, Y, Z + under(x, y)
    else:
        kf = 0.2 if flat else 1.0; e1, e2 = r.uniform(3, 7) * kf, r.uniform(2, 5) * kf; f = bend([(b, -e1, 0.002), (a, e2, 0.002)] if n not in (4, 5, 6) else [], None, H + 0.02); cor = [(sx * W / 2, sy * H / 2, r.uniform(0.02, 0.05), r.choice((0, 0, 0.002, 0.006)) * kf) for sx in (-1, 1) for sy in (-1, 1)]
        def fn(x, y):
            Y, Z = f(y); Z = Z * 0.30 + under(x, y)
            for cx, cy, s, l in cor: Z = dogear(x, y, Z, cx, cy, s, l)
            return x, Y, Z
    o = slab(ctx, "sheet", W, H, front, "paper_big", fn=fn, nx=10, ny=16, angle=30); rest(o); o.parent = root; ctx.col(root, (W - 0.012, H - 0.012, 0.0012), (0, 0, 0.0008)); return prop(ctx, root, 0.0045, "paper", name, behavior=SHEET, **reading(0.40))
