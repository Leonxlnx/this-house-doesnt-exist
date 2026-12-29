"""Three more soft animals for the meeting under Theo's desk. kind: elephant (grey terry, sits, 0.20 m, one ear chewed flat, a patch on the belly), owl (sewn by Linda from a flowered sheet, felt wings, two buttons that do not match, 0.15 m), snake (green terry, 0.86 m long, lies in a bend, a red tongue; three of its spots are gone).
Grown out of ellipsoids like kids/plush, but in the cloths of the closet sheet (clo_atlas), so they cost no new material. Origin under the middle, front -Y. Loose, hull; the snake is a chain of boxes, so its bend stays open."""
import math, os, sys
import numpy as np
import hl
_d = f"{hl.ROOT}/blender/assets/kids"
if _d not in sys.path: sys.path.append(_d)
import kid_common as kc                                # noqa: E402
from lk_kit import Kit, Matrix, Vector, assembler, get_co, noise, np_mesh, set_co      # noqa: E402
META = {"id": "lk_plush", "size": [0.19, 0.20, 0.205], "room": "f2_kid"}

def _body(k, E, cell, voxel=0.0048, melt=7, tris=2600, worn=0.016, flat=0.004, seed=1):
    """Skin of a filled cloth animal: uneven filling, a flat seat. Returns it and a tree to stick eyes on."""
    o = kc.grow("body", E, voxel, melt, tris); c = kc.coords(o); m = c.mean(0); kc.set_coords(o, m + (c - m) * (1 + worn * noise(c, 22, seed))[:, None]); kc.press(o, flat); hl.uv_box(o); T = kc.tree(o); k.keep(o, cell, dens=0.09); return T

def _hit(T, p, d, out=0.0): q = kc.stick(T, p, d); return Vector(q) - Vector(d).normalized() * out

def _button(k, p, d, r, cell, thread="white"):
    """Button of the shirt box: disc with a rim, two threads. p on the skin, d = direction from outside to the skin."""
    n = -Vector(d).normalized(); M = Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4(); a = len(k.parts); k.lathe(cell, [(0, 0.0), (r, 0.0), (r, 0.0020), (r * 0.80, 0.0026), (r * 0.72, 0.0018), (0, 0.0018)], n=14, dens=0.0)
    for s in (-1, 1): k.box(thread, (0.0009, r * 0.62, 0.0006), (s * r * 0.20, 0, 0.0021), bev=0, segs=1, dens=0.0)
    k.turn(M, a)

def elephant(k, **_):
    E = [((0, 0.006, 0.066), (0.052, 0.050, 0.064)), ((0, 0.000, 0.034), (0.056, 0.054, 0.034)), ((0, -0.014, 0.146), (0.044, 0.042, 0.042)), ((0, 0.052, 0.040), (0.012, 0.014, 0.012))]
    for s in (-1, 1): E += [((s * 0.042, -0.050, 0.022), (0.022, 0.044, 0.021)), ((s * 0.045, -0.088, 0.024), (0.021, 0.012, 0.022)), ("limb", [((s * 0.040, -0.014, 0.108), 0.0145), ((s * 0.056, -0.040, 0.086), 0.0130), ((s * 0.052, -0.058, 0.074), 0.0135)])]
    E += [("limb", [((0.000, -0.050, 0.142), 0.0165), ((0.002, -0.074, 0.118), 0.0135), ((0.006, -0.084, 0.092), 0.0115), ((0.012, -0.096, 0.076), 0.0105), ((0.017, -0.110, 0.074), 0.0100)]), ((-0.060, 0.004, 0.150), (0.036, 0.0095, 0.040), (0, 8, -18)), ((0.058, 0.002, 0.140), (0.034, 0.0095, 0.038), (0, -26, 24))]
    T = _body(k, E, "%terry_grey", tris=3200, seed=4); c = [[tuple(_hit(T, (0.028 * a * math.sqrt(max(0, 1 - 0.8 * b * b)), -0.2, 0.076 + 0.034 * b), (0, 1, 0), 0.0012)) for a in np.linspace(-1, 1, 7)] for b in np.linspace(-1, 1, 8)]; k.grid("%perc_stripe", c, 0.0005, dens=0.0)          # patch on the belly, from an old shirt
    for s in (-1, 1): p = _hit(T, (s * 0.021, -0.25, 0.158), (0, 1, 0), -0.0014); k.sphere("black", 0.0046, tuple(p), 10, dens=0.0)
    x = [tuple(_hit(T, (-0.040 + 0.006 * i, -0.25, 0.098 + 0.004 * math.sin(i)), (0, 1, 0), 0.0004)) for i in range(5)]; k.tube("aged_white", x, 0.0007, 4, dens=0.0)          # where Jess closed a hole
    k.done(0.15, "fabric", "elephant")

def owl(k, **_):
    E = [((0, 0, 0.060), (0.052, 0.040, 0.060)), ((0, -0.002, 0.094), (0.046, 0.037, 0.040))]
    for s in (-1, 1): E.append(("limb", [((s * 0.026, 0.002, 0.120), 0.0150), ((s * 0.037, 0.002, 0.146), 0.0062)]))
    T = _body(k, E, "%perc_floral", tris=1500, worn=0.024, flat=0.005, seed=9); d = (0, 1, 0)
    # felt: two discs for the eyes, a beak, two wings that are only sewn on along their upper edge
    def disc(cx, cz, rx, rz, cell, out, m=9):
        g = [[tuple(_hit(T, (cx + rx * a * math.sqrt(max(0.0, 1 - 0.94 * b * b)), -0.2, cz + rz * b), d, out)) for a in np.linspace(-1, 1, m)] for b in np.linspace(-1, 1, m)]; k.grid(cell, g, 0.0010, dens=0.0)
    disc(-0.0195, 0.104, 0.0185, 0.0190, "%canvas_natural", 0.0010); disc(0.0200, 0.105, 0.0180, 0.0182, "%canvas_natural", 0.0010); _button(k, _hit(T, (-0.0180, -0.2, 0.104), d, 0.0012), d, 0.0085, "%book_red"); _button(k, _hit(T, (0.0205, -0.2, 0.1055), d, 0.0012), d, 0.0068, "black", "red")
    b = [_hit(T, (0.0015 + x, -0.2, z), d, 0.0008) for x, z in ((-0.0075, 0.0935), (0.0078, 0.0942), (0.0006, 0.0775))]; t = b[2] + Vector((0, -0.0035, 0.002)); k.keep(np_mesh("p", [tuple(v) for v in (b[0], b[1], t)] + [tuple(v + Vector((0, 0.0012, 0))) for v in (b[0], b[1], t)], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], [(0, 0.015), (0.007, 0), (0.015, 0.015), (0, 0), (0.015, 0), (0.007, 0.015)] + [(0, 0), (0.015, 0), (0.015, 0.001), (0, 0.001)] * 3, None, angle=20), "%nylon_orange", dens=0.0)
    for s in (-1, 1):
        g = []
        for v in np.linspace(0, 1, 7):
            w = 0.030 * math.sin(math.pi * min(1, 0.22 + 0.80 * v)) ** 0.7 * (1 - 0.25 * v); z = 0.090 - 0.058 * v; row = []
            for a in np.linspace(-1, 1, 5):
                p = _hit(T, (s * 0.2, 0.004 + a * w * 0.5, z), (-s, 0, 0), 0.0010 + 0.010 * v ** 2); row.append(tuple(p))
            g.append(row[::-1] if s > 0 else row)
        k.grid("%felt_red" if s < 0 else "%terry_purple", g, 0.0012, dens=0.0)
    for s in (-1, 1): k.sphere("%nylon_orange", 0.0110, (s * 0.021, -0.034, 0.0075), 10, (1.15, 1.35, 0.62), dens=0.0)
    k.done(0.10, "fabric", "owl")

SNAKE = [(-0.215, 0.070), (-0.190, 0.010), (-0.120, -0.030), (-0.040, -0.010), (0.010, 0.050), (0.070, 0.078), (0.140, 0.050), (0.165, -0.015), (0.215, -0.060)]
def snake(k, **_):
    """Body: a tube of cloth, thickest in the middle, resting on the floor; head to the right front, raised on its own bend."""
    P = [Vector((x, y, 0)) for x, y in SNAKE]; C = hl.catmull([tuple(p) for p in P], 7); n = len(C); r = []; pts = []
    for i, p in enumerate(C): u = i / (n - 1); q = 0.0225 * min(1.0, 0.22 + 2.6 * u) * (1 - 0.30 * max(0, u - 0.80) / 0.20) * (1 + 0.05 * math.sin(i * 1.7)); r.append(q / 0.0225); pts.append((p[0], p[1], q * 0.94 + 0.0002))
    o = k.tube("%terry_green", pts, 0.0225, 12, scale=r, dens=0.09); c = get_co(o); c[:, 2] = np.maximum(c[:, 2], 0.0004); set_co(o, c, 80)
    x, y, z = pts[-1]; d = (Vector(pts[-1]) - Vector(pts[-4])).normalized(); a = math.degrees(math.atan2(d.y, d.x)); h = Vector((x, y, 0.0225)) + d * 0.016; k.sphere("%terry_green", 0.0235, tuple(h), 14, (1.30, 1.02, 0.92), dens=0.09); q = k.parts[-1]; M = Matrix.Translation(h) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation(-h); q.data.transform(M); q.data.update()
    s = Vector((-d.y, d.x, 0))
    for e in (-1, 1): k.sphere("white", 0.0052, tuple(h + d * 0.012 + s * e * 0.0110 + Vector((0, 0, 0.0170))), 10, dens=0.0); k.sphere("black", 0.0030, tuple(h + d * 0.0150 + s * e * 0.0125 + Vector((0, 0, 0.0198))), 8, dens=0.0)
    m = h + d * 0.029; k.tube("%ribbon_red", [tuple(m), tuple(m + d * 0.016 + Vector((0, 0, -0.004))), tuple(m + d * 0.026 + s * 0.006 + Vector((0, 0, -0.012)))], 0.0014, 4, dens=0.0); k.tube("%ribbon_red", [tuple(m + d * 0.015 + Vector((0, 0, -0.0038))), tuple(m + d * 0.027 - s * 0.006 + Vector((0, 0, -0.010)))], 0.0014, 4, dens=0.0)
    for i in range(5, n - 5, 6):                       # spots of felt, some came off in the wash
        if i in (17, 35): continue
        p = Vector(pts[i]); w = 0.0225 * r[i]; k.sphere("%nylon_orange", 0.0100, (p.x, p.y, p.z + w * 0.985), 10, (1.0, 0.8 + 0.1 * (i % 3), 0.16), dens=0.0)
    for i in range(0, n - 1, 7):
        j = min(n - 1, i + 7); A, B = Vector(pts[i]), Vector(pts[j]); w = 2 * 0.0225 * max(r[i], r[j]) * 0.88; k.col(((B - A).length + 0.004, w, w), ((A.x + B.x) / 2, (A.y + B.y) / 2, w / 2), (0, 0, math.degrees(math.atan2(B.y - A.y, B.x - A.x))))
    k.col((0.058, 0.040, 0.038), (h.x, h.y, 0.019), (0, 0, a)); k.done(0.13, "fabric", "snake")

build = assembler({"elephant": elephant, "owl": owl, "snake": snake})
