"""Applied wall mouldings: picture-frame panels and a chair rail, painted like the trim, straight on the plaster. Flat profiles, mitred corners, a hairline of caulk at the wall.
Origin: wall plane on the floor, front -Y. frames: [(x0, x1, z0, z1), ...] outer edges; rails: [(x0, x1, z), ...] z = upper edge of the rail; ends: which rail ends are free and get a return, as a string per rail: "l", "r", "lr" or ""."""
import hl
META = {"id": "wall_frames", "size": [2.0, 0.022, 1.05], "room": "f1_powder"}
# (from the outer edge inwards, distance from the wall): fillet, ogee, cove down to a thin inner edge
MOULD = [(0.0, 0.0), (0.0, 0.0088), (0.0012, 0.0100), (0.0046, 0.0100), (0.0058, 0.0092), (0.0070, 0.0090), (0.0095, 0.0112), (0.0130, 0.0118), (0.0165, 0.0104), (0.0200, 0.0072), (0.0236, 0.0052), (0.0262, 0.0048), (0.0270, 0.0038), (0.0270, 0.0)]
# chair rail in section: (height below the upper edge, distance from the wall)
RAIL = [(0.0, 0.0), (0.0, 0.0165), (0.0016, 0.0190), (0.0050, 0.0200), (0.0090, 0.0194), (0.0112, 0.0172), (0.0122, 0.0140), (0.0150, 0.0132), (0.0165, 0.0126), (0.0240, 0.0100), (0.0330, 0.0088), (0.0410, 0.0086), (0.0424, 0.0076), (0.0430, 0.0058), (0.0450, 0.0050), (0.0450, 0.0)]

def frame(r):
    """One closed run with four mitres as a mesh list (vertices, faces)."""
    x0, x1, z0, z1 = r; V, F = [], []; n = len(MOULD)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        for d, y in MOULD: V.append(((x0 + d) if sx < 0 else (x1 - d), -y, (z0 + d) if sz < 0 else (z1 - d)))
    for c in range(4):
        e = (c + 1) % 4
        for i in range(n - 1): F.append((c * n + i, e * n + i, e * n + i + 1, c * n + i + 1))
    return V, F

def build(ctx, seed=0, frames=(), rails=(), ends=(), mat="paint_trim_white"):
    import bmesh
    from mathutils import Vector
    root = ctx.root("wall_frames"); m = ctx.mat(mat); bm = bmesh.new()
    for r in frames:
        V, F = frame(r); v = [bm.verts.new(p) for p in V]; mid = Vector(((r[0] + r[1]) / 2, 0.02, (r[2] + r[3]) / 2))
        for f in F: bm.faces.new([v[i] for i in f])
    if frames: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); out = sum(f.normal.y * f.calc_area() for f in bm.faces); [f.normal_flip() for f in bm.faces] if out > 0 else None; hl.weighted(hl.mesh_obj("frames", bm, m, root, grain="long", seed=3, angle=hl.RAD(32)))
    P = []
    for k, (x0, x1, z) in enumerate(rails):
        P.append(hl.extrude("rail", [(-y, z - h) for h, y in RAIL], x1 - x0, (x0, 0, 0), m, None, 0, 1, plane="yz", grain="x", seed=7 + k)); ctx.col(root, (x1 - x0, 0.020, 0.045), ((x0 + x1) / 2, -0.010, z - 0.0225))
    if P: o = hl.join(P, "chair_rail"); o.parent = root
    ctx.hs(root, {"name": "wall moulding", "body": "static", "mat": "wood"}); return root
