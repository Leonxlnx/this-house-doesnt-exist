"""What a toy tub (kids/tub_kid, its parameter fill) is full of: one heap, every piece on the ones below it, none in another. As a part of the tub: who grabs it carries the tub; alone (build) it is one loose thing. kind: bricks (big building bricks), blocks (wooden blocks, natural and painted).
Origin: middle of the floor of the tub. base: from where the heap is really laid (below it nobody sees anything), rows: about how many pieces. TOP(kind) = its height."""
import bmesh, bpy
from kid_common import *
META = {"id": "tub_fill", "size": [0.25, 0.26, 0.13], "room": "f2_kid"}
PX = 0.016; BH = 0.0192; IN = (0.262, 0.270)

def _brick(k, nx, ny, col, have={}):
    """One brick, middle in the origin; every size is made once and copied."""
    try: src = have[nx, ny]; src.name
    except (KeyError, ReferenceError):
        w, d = nx * PX - 0.0003, ny * PX - 0.0003; P = [hl.box("b", (w, d, BH), (0, 0, 0), None, None, 0.0006, 1)]
        for i in range(nx):
            for j in range(ny): P.append(hl.cyl("stud", 0.0047, 0.0036, ((i + 0.5 - nx / 2) * PX, (j + 0.5 - ny / 2) * PX, BH / 2 - 0.0002), None, None, 0, 9))
        src = have[nx, ny] = hl.join([bake(p) for p in P], "brick")
    o = src.copy(); o.data = src.data.copy(); bpy.context.scene.collection.objects.link(o); return k.c(o, col)

def _hits(c, R, h, C, Q, S):
    """Does the box (centre c, axes R as columns, halves h) cut one of the boxes C, Q, S? Separating axes, all at once."""
    if not len(C): return False
    D = C - c; A = np.concatenate([np.repeat(R.T[None], len(C), 0), Q.transpose(0, 2, 1)], 1); X = np.cross(np.repeat(R.T[None], len(C), 0)[:, :, None], Q.transpose(0, 2, 1)[:, None, :]).reshape(len(C), 9, 3); A = np.concatenate([A, X], 1); n = np.linalg.norm(A, axis=2); ok = n > 1e-4
    ra = np.abs(np.einsum("nai,ij->naj", A, R) * h).sum(2); rb = np.abs(np.einsum("nai,nij->naj", A, Q) * S[:, None]).sum(2); return bool((~((np.abs(np.einsum("nai,ni->na", A, D)) > ra + rb + 1e-5) & ok).any(1)).any())

def heap(sizes, base, r, tilt=16):
    """Drops boxes one after the other at the place out of nine where it comes to rest lowest."""
    C, Q, S = np.zeros((0, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3)); out = []
    for s in sizes:
        h = np.array(s) / 2; best = None
        for _ in range(9):
            M = Matrix.Rotation(RAD(r.uniform(0, 360)), 3, "Z") @ Matrix.Rotation(RAD(r.uniform(-tilt, tilt)), 3, "X") @ Matrix.Rotation(RAD(r.uniform(-tilt, tilt) + (180 if r.random() < 0.3 else 0)), 3, "Y"); R = np.array(M); e = np.abs(R) @ h
            x, y = (r.uniform(-1, 1) * (IN[i] / 2 - e[i]) for i in (0, 1)); near = np.hypot(C[:, 0] - x, C[:, 1] - y) < np.linalg.norm(h) + np.linalg.norm(S, axis=1) if len(C) else np.zeros(0, bool); c, q, z_ = C[near], Q[near], S[near]; lo = base + e[2]; hi = max([lo] + [float(v) for v in (c[:, 2] + np.linalg.norm(z_, axis=1) + np.linalg.norm(h))])
            z = hi; step = (hi - lo) / 24 or 1
            while z - step >= lo - 1e-9 and not _hits(np.array([x, y, z - step]), R, h, c, q, z_): z -= step
            for _ in range(5):
                step /= 2
                if z - step >= lo and not _hits(np.array([x, y, z - step]), R, h, c, q, z_): z -= step
            if best is None or z + e[2] < best[0]: best = (z + e[2], np.array([x, y, z]), R)
        C, Q, S = np.concatenate([C, best[1][None]]), np.concatenate([Q, best[2][None]]), np.concatenate([S, h[None]]); out.append((best[1], best[2]))
    return out

def fan(axis, n, low):
    """n directions evenly over the half round `axis`, none flatter than `low` against it."""
    q = Vector(axis).normalized().to_track_quat("Z", "Y"); D = []
    for i in range(n): z = low + (0.98 - low) * (i + 0.5) / n; a = i * 2.39996; s = math.sqrt(1 - z * z); D.append(q @ Vector((s * math.cos(a), s * math.sin(a), z)))
    return D

def _seen(o, D):
    """Takes away what nobody can see: faces from which no ray in one of the directions D gets out."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); t = BVHTree.FromBMesh(bm)
    bad = [f for f in bm.faces if not any(d.dot(f.normal) > 0.02 and all(t.ray_cast(c + f.normal * 2e-5, d)[0] is None for c in (f.calc_center_median(),)) for d in D) and not any(d.dot(f.normal) > 0.02 and t.ray_cast(v.co * 0.9 + f.calc_center_median() * 0.1 + f.normal * 2e-5, d)[0] is None for v in f.verts for d in D[::3])]
    bmesh.ops.delete(bm, geom=bad, context="FACES"); bm.to_mesh(o.data); bm.free(); return o

COLS = {"bricks": ["kred", "kyellow", "kblue", "kgreen", "kwhite", "korange", "ksky"], "blocks": ["kred", "kblue", "kyellow", "kgreen"]}
def content(ctx, seed=0, kind="bricks", n=0, base=0.050):
    """(mesh, height of its collider) over the floor of the tub."""
    k = K(ctx, seed); r = random.Random(seed * 17 + 5); P = []
    if kind == "bricks": S = [r.choice([(4, 2), (4, 2), (2, 2), (2, 2), (3, 2), (6, 2), (4, 1)]) for _ in range(n or 40)]; sizes = [(a * PX, b * PX, BH + 0.0036) for a, b in S]
    else: S = sorted((r.choice([(0.088, 0.044, 0.022), (0.044, 0.044, 0.044), (0.066, 0.044, 0.022), (0.044, 0.044, 0.022), (0.110, 0.022, 0.022), (0.033, 0.033, 0.066)]) for _ in range(n or 26)), key=lambda s: -s[0] * s[1] * s[2] + r.uniform(0, 1e-4)); sizes = S
    top = 0
    for i, (s, z, (c, R)) in enumerate(zip(S, sizes, heap(sizes, base, r))):
        o = _brick(k, *s, r.choice(COLS[kind])) if kind == "bricks" else (k.c(hl.box("block", s, (0, 0, 0), None, None, 0.0014, 2), r.choice(COLS[kind])) if r.random() < 0.55 else k.beech(hl.box("block", s, (0, 0, 0), None, None, 0.0014, 2, seed=i), i)); bake(o)
        o.data.transform(Matrix.Translation(tuple(c)) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation((0, 0, -0.0018 if kind == "bricks" else 0))); o.data.update(); P.append(o); top = max(top, float(c[2]))
    for q in _brick.__defaults__[0].values(): bpy.data.objects.remove(q)
    _brick.__defaults__[0].clear()
    P.append(k.c(hl.box("under", (IN[0] - 0.030, IN[1] - 0.030, 0.004), (0, 0, base - 0.004), None, None, 0, 1), "kdark")); return _seen(hl.join([bake(p) for p in P], "heap"), fan((0, 0, 1), 24, 0.12)), max(0.03, top - 0.012)

def build(ctx, seed=0, kind="bricks", n=0, base=0.050):
    root = ctx.root("tub_fill"); k = K(ctx, seed); o, z1 = content(ctx, seed, kind, n, base); return k.one(root, [o], "tub_" + kind, 0.9, "plastic" if kind == "bricks" else "wood", "building bricks" if kind == "bricks" else "wooden blocks", cols=[((IN[0] - 0.024, IN[1] - 0.024, z1), (0, 0, z1 / 2))], lift=False)
