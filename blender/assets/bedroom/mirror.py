"""Mirrors with a slim metal frame. kind "arch": full length, stands on the floor and leans on the wall (origin: floor at the wall plane, front -Y).
kind "round" / "pill": hangs on the wall (origin: wall plane, middle of the mirror). Glass with a 14 mm bevel and a dark line where it goes under the lip,
frame with rounded edges (metal="bed_brass": the brushing runs along the frame), back board, cleat."""
import math
import hl
from bed_common import join_at, rounded
from mathutils import Matrix
META = {"id": "mirror", "size": [0.80, 0.24, 1.90], "room": "f2_primary"}

def _outline(kind, w, h, n=40):
    if kind == "round": return hl.circle(w / 2, 96)
    if kind == "pill": return hl.rounded_rect(w, h, w / 2 - 1e-4, 32)
    a = [(w / 2 * math.cos(math.pi * i / n), h / 2 - w / 2 + w / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)]; r = 0.012; low = lambda s: [(s * w / 2 - s * r + s * r * math.cos(q), -h / 2 + r - r * math.sin(q)) for q in (0, 0.52, 1.05, 1.5708)]
    return a + low(-1) + low(1)[::-1]

def _whole(o, tile):
    """Stretches the picture along a closed ring to whole tiles: no joint where the ring ends."""
    lay = getattr(o.data, "uv_layers", None)
    if not lay or not len(lay.active.data): return
    uv = lay.active.data; top = max(l.uv[1] for l in uv); k = max(1, round(top / tile)) * tile / top
    for l in uv: l.uv[1] *= k

def build(ctx, seed=0, kind="arch", w=0.80, h=1.90, metal="liv_metal_black", lean=6.0):
    root = ctx.root("mirror"); fr = ctx.mat(metal); O = _outline(kind, w, h); O = O if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(O, O[1:] + O[:1])) > 0 else O[::-1]; t = 0.026; P = []
    # section: x outwards, y towards the room; every edge rounded, so a thin light runs round the frame
    sec = rounded([(-0.0085, 0), (0.0045, 0), (0.0045, t), (-0.0085, t)], [0.0004, 0.0012, 0.0016, 0.0014], 3)
    ring = hl.sweep("frame", [(x, 0, z) for x, z in O], sec, mat=fr, closed=True, up=(0, -1, 0)); _whole(ring, 0.25); P.append(ring)
    P.append(hl.sweep("line", [(x, 0, z) for x, z in O], [(-0.0097, 0.0150), (-0.0084, 0.0150), (-0.0084, 0.0211), (-0.0097, 0.0207)], mat=ctx.mat("op_dark"), closed=True, up=(0, -1, 0)))
    s = 1 - 0.005 / (w / 2); I = [(x * s, z * s) for x, z in O]; P.append(hl.extrude("board", I, 0.004, (0, -0.002, 0), ctx.mat("liv_felt"), None, 0, plane="xz")); join_at(P, "mirror_frame", root)
    b = 0.014; k = 1 - (0.005 + b) / (w / 2); J = [(x - math.copysign(min(abs(x), b + 0.005), x) if kind == "x" else x * k, z * (1 - (0.005 + b) / (h / 2 if kind != "round" else w / 2))) for x, z in O]
    g = hl.extrude("glass", J, 0.0008, (0, -0.0205, 0), ctx.mat("mirror"), None, 0, plane="xz"); import bmesh; bm = bmesh.new(); n = len(I); A = [bm.verts.new((x, -0.0190, z)) for x, z in I]; B = [bm.verts.new((x, -0.0213, z)) for x, z in J]
    for i in range(n): j = (i + 1) % n; bm.faces.new((A[i], A[j], B[j], B[i]))
    bev = hl.mesh_obj("bevel", bm, ctx.mat("mirror"), smooth=True); m = join_at([g, bev], "mirror_glass", root)
    ctx.col(root, (w, t, h if kind != "round" else w), (0, -t / 2, 0))
    if kind == "arch":
        a = math.radians(lean); M = Matrix.Translation((0, -h * math.sin(a) - 0.002, 0.0)) @ Matrix.Rotation(-a, 4, "X") @ Matrix.Translation((0, 0, h / 2 + 0.0045))
        for c in list(root.children): c.matrix_basis = M @ c.matrix_basis
    return root
