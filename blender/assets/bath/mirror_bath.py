"""Framed bath mirror. shape 'rect' (rounded corners r) or 'pill'. A 9 mm metal frame, 27 mm deep, hangs 4 mm off the wall (shadow line). The glass sits 4 mm behind the front edge of the frame with a 1 mm dark joint and a polished, slightly green edge.
Origin: finished wall, on the floor below the middle; z = height of the middle. Front of the frame at y -0.031, glass at y -0.027."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
META = {"id": "mirror_bath", "size": [0.70, 0.031, 0.95], "room": "f2_primary_bath"}

def build(ctx, seed=0, w=0.700, h=0.950, z=1.560, r=0.045, shape="rect", frame=0.0090, depth=0.0270, mat="k_brass", patina=None, off=0.0040):
    root = ctx.root("mirror_bath"); r = w / 2 - 0.0005 if shape == "pill" else r; m = ctx.mat(mat); f = frame; F = -off - depth; yg = F + 0.0040
    S = lambda d, y: [(x, y, z + q) for x, q in hl.rounded_rect(w - 2 * d, h - 2 * d, max(r - d, 0.002), 28 if shape == "pill" else 10)]
    # frame: brushed along its length (V runs round the outline), 1 mm edges
    sec = [(0.0060, -off), (0.0008, -off), (0.0, -off - 0.0008), (0.0, F + 0.0010), (0.0003, F + 0.0003), (0.0010, F), (f - 0.0010, F), (f - 0.0003, F + 0.0003), (f, F + 0.0010), (f, F + 0.0085)]; R, U = [], []; a0 = 0.0
    for i, (d, y) in enumerate(sec):
        if i: a0 += math.dist(sec[i], sec[i - 1])
        P = S(d, y); P.append(P[0]); L = [0.0]
        for p, q in zip(S(0, 0), S(0, 0)[1:] + S(0, 0)[:1]): L.append(L[-1] + math.dist(p, q))
        R.append(P); U.append([(a0, v) for v in L])
    n = len(R[0]) - 1; a = sum(R[0][i][0] * R[0][i + 1][2] - R[0][i + 1][0] * R[0][i][2] for i in range(n)); o = bc.skin("frame", R, m, root, closed=False, uv=U, flip=a < 0)
    if (mat == "k_brass") if patina is None else patina: bc.sc.aged(ctx, o)
    # back box (also the 4 mm spacer on the wall), then the glass with its polished edge
    P = [(x, q - z) for x, _, q in S(f - 0.0010, 0)]; hl.extrude("backing", P, -off - (yg + 0.0016), (0, -off, z), ctx.mat("k_plastic_black"), root, 0, plane="xz")
    Q = [(x, q - z) for x, _, q in S(0.0350, 0)]; hl.extrude("backing", Q, off + 0.0010, (0, -0.0002, z), ctx.mat("k_plastic_black"), root, 0, plane="xz")
    e = 0.0007; bc.skin("glass_edge", [S(f + 0.0010, yg + 0.0020), S(f + 0.0010, yg + e), S(f + 0.0010 + e, yg)], ctx.mat("bath_fixtures_mirror_edge"), root, flip=a < 0)
    import bmesh
    bm = bmesh.new(); v = [bm.verts.new((x, yg, q - z)) for x, _, q in S(f + 0.0010 + e, 0)]; fc = bm.faces.new(v); fc.normal_update()
    if fc.normal.y > 0: fc.normal_flip()
    g = hl.mesh_obj("glass", bm, ctx.mat("mirror"), root, (0, 0, z), smooth=False); ctx.hs(g, {"part": "mirror", "mirror": True})
    ctx.col(root, (w, depth, h), (0, -off - depth / 2, z)); return root
