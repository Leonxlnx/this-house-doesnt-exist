"""Piano bench, 0.76 x 0.36 x 0.495 m: tufted leather top on a hinged lid, music box below it, four tapered legs in the wood of the piano. A prop to push; the lid opens (hinge at the back).
Origin: floor, middle; front (towards the player's knees) faces -Y. music = True puts two editions in the box."""
import math
import numpy as np
import hl
from study_common import B, block, creases, decimate, join_at, noise, softbox, thin, welt, edge_loop
import lean
META = {"id": "piano_bench", "size": [0.76, 0.37, 0.50], "room": "f1_study"}
W, D, Z = 0.760, 0.355, 0.432                                                 # upper edge of the apron

@lean.on
def build(ctx, seed=0, music=True):
    root = ctx.root("piano_bench"); wood, br, lea = ctx.mat("study_walnut"), ctx.mat("study_brass"), ctx.mat("study_leather"); P = []; t = 0.018; hw, hd = W / 2 - 0.016, D / 2 - 0.014; za = 0.352
    for s in (-1, 1): B(P, "apron", (-hw + 0.030, s * hd - (t if s > 0 else 0), za), (hw - 0.030, s * hd + (t if s < 0 else 0), Z), wood, 0.0018, 2, "x", 3 + s); B(P, "cheek", (s * hw - (t if s > 0 else 0), -hd + 0.030, za), (s * hw + (t if s < 0 else 0), hd - 0.030, Z), wood, 0.0018, 2, "y", 6 + s)
    B(P, "floor", (-hw + 0.010, -hd + 0.010, za + 0.006), (hw - 0.010, hd - 0.010, za + 0.012), ctx.mat("study_spruce"), 0.0006, 1, "x", 9)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, y = sx * (hw - 0.0165), sy * (hd - 0.0165); q = lambda a, z, ox=0.0, oy=0.0: [(x + ox - a, y + oy - a, z), (x + ox + a, y + oy - a, z), (x + ox + a, y + oy + a, z), (x + ox - a, y + oy + a, z)]
        P.append(block("leg_top", q(0.0205, za - 0.012), q(0.0205, Z), wood, bev=0.0025, segs=3, seed=11 + i)); P.append(block("leg", q(0.0125, 0.012), q(0.0185, za - 0.011), wood, bev=0.0025, segs=3, seed=11 + i)); P.append(block("ring", q(0.0205, za - 0.030), q(0.0225, za - 0.018), wood, bev=0.0022, segs=2, seed=21 + i)); P.append(hl.cyl("glide", 0.0110, 0.0125, (x, y, 0), br, None, 0.0012, 18))
    for x in (-0.24, 0.24): B(P, "hinge", (x - 0.025, hd + 0.0002, Z - 0.020), (x + 0.025, hd + 0.0016, Z - 0.001), br, 0.0004, 1); P.append(hl.cyl("pin", 0.0028, 0.050, (x - 0.025, hd + 0.0030, Z + 0.0004), br, None, 0.0005, 10, axis="x"))
    if music:
        for i, (n, x, r) in enumerate((("study_books_c", -0.17, 4), ("study_books_b", 0.13, -7))): c = (9, 5)[i]; col, row = c % 3, c // 3; o = hl.box("edition", (0.226, 0.300, 0.0090), (x, 0, za + 0.0170 + 0.0004), ctx.mat(n), None, 0.0004, 1, rot=(0, 0, 90 + r)); uv = o.data.uv_layers["UVMap"].data; [setattr(uv[l], "uv", ((col * 682 + 374 + (o.data.vertices[o.data.loops[l].vertex_index].co.x / 0.226 + 0.5) * 304) / 2048, 1 - (row * 512 + (0.5 - o.data.vertices[o.data.loops[l].vertex_index].co.y / 0.300) * 508) / 2048)) for p in o.data.polygons for l in p.loop_indices]; P.append(o)
    join_at(P, "bench_body", root)
    # lid: board and tufted cushion with 2 x 6 covered buttons
    Q = []; B(Q, "board", (-W / 2 + 0.004, -D + 0.012, 0.0008), (W / 2 - 0.004, 0.002, 0.0170), wood, 0.0030, 3, "x", 31); w, d, h = W - 0.020, D - 0.022, 0.050; TX = [(-0.5 + (i + 0.5) / 6) * w for i in range(6)]; TY = (-0.082, 0.082); cy = -D / 2 + 0.007
    def tuft(q):
        x, y = q[:, 0].copy(), q[:, 1].copy(); u, v, z = np.abs(x) / (w / 2), np.abs(y) / (d / 2), np.clip(q[:, 2] / (h / 2), 0, 1); top = z ** 3; dome = (1 - np.minimum(u, 1) ** 5) * (1 - np.minimum(v, 1) ** 4); dent = np.zeros(len(q)); fold = np.zeros(len(q))
        for a in TX:
            for b in TY:
                r = np.hypot(x - a, y - b); dent += np.exp(-(r / 0.0165) ** 1.3)
                for c, e in ((1, 0), (0, 1), (-1, 0), (0, -1)): al = (x - a) * c + (y - b) * e; ac = np.abs((x - a) * e - (y - b) * c); fold += np.exp(-(ac / (0.0045 + 0.03 * np.clip(al, 0, 1))) ** 1.4) * np.clip(al / 0.012, 0, 1) * np.exp(-np.clip(al, 0, 1) / 0.040)
        q[:, 2] += top * (dome * 0.0165 - dent * 0.0215 - fold * 0.0065 + noise(q, 11, 5) * 0.0010 - creases(q, (9, 9, 5), 7, 0.2) * 0.0012); side = 1 - z * 0; ex, ey = np.minimum(u, 1) ** 16, np.minimum(v, 1) ** 16; b2 = 0.005 * (1 - np.minimum(np.abs(q[:, 2] / (h / 2)), 1) ** 3); q[:, 0] += np.sign(x) * ex * b2 * side; q[:, 1] += np.sign(y) * ey * b2 * side; return q
    zc = 0.0172 + h / 2; Q.append(decimate(softbox("pad", (w, d, h), 0.009, 0.0125, 2, tuft, lea, None, (0, cy, zc), seed=5, skip="-z"), 0.55)); Q.append(welt("cord", edge_loop((w, d), h / 2 - 0.0012, 0.02, 0.006, 0.0012), 0.0025, None, lea, None, (0, cy, zc))); Q.append(welt("cord2", edge_loop((w, d), -h / 2 + 0.0012, 0.02, 0.006, 0.0002), 0.0025, None, lea, None, (0, cy, zc)))
    for a in TX: Q += [hl.lathe("button", [(0, 0.0034), (0.0060, 0.0026), (0.0088, 0.0006), (0.0092, -0.0020)], (a, cy + b, zc + h / 2 - 0.0060), lea, None, 14) for b in TY]
    l = join_at(Q, "bench_lid", root, (0, hd + 0.0030, Z + 0.0004)); ctx.hs(l, {"joint": "hinge", "axis": "-x", "min": 0, "max": 78, "name": "bench lid", "part": "lid", "feel": "lid", "mass": 3.0, "friction": 12.0, "damping": 8.0}); ctx.col(l, (W - 0.01, D - 0.01, 0.066), (0, -D / 2 + 0.007, 0.034))
    ctx.fx("seat", {"seat": True, "eye": 0.78, "name": "piano bench", "stand": True}, (0, 0, Z + 0.078), root); C = lambda s, a: ctx.col(root, s, a)
    for s in (-1, 1): C((2 * hw, t, Z - za), (0, s * (hd - t / 2), (Z + za) / 2)); C((t, 2 * hd, Z - za), (s * (hw - t / 2), 0, (Z + za) / 2)); [C((0.040, 0.040, za), (s * (hw - 0.0165), y * (hd - 0.0165), za / 2)) for y in (-1, 1)]
    C((2 * hw - 0.02, 2 * hd - 0.02, 0.010), (0, 0, za + 0.008)); ctx.hs(root, {"prop": True, "mass": 12, "mat": "wood", "collider": "compound", "name": "piano bench"}); return thin(root, 0.8, bench_body=1.0)
