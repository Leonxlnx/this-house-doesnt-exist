"""Bifold wallet, worn to the shape of a pocket, lies closed, the fold at -X. n = 0 cognac, 1 black. Cards, a receipt and a few notes look out."""
import math, random
import numpy as np
import hl
from desk_common import RAD, join, move, noise2, paint, prop, rest, slab
from desk_device import shell
META = {"id": "wallet", "size": [0.113, 0.092, 0.021], "room": "f1_entry"}

def leaf(ctx, name, mat, z, bulge, side, seed, t=0.0021):
    """One leather half: flat below, domed above, round corners at the open side."""
    W, H = 0.108, 0.090; o = shell(ctx, name, W, H, 0.0080, [(0.0006, 0), (0, 0.0005), (0, t - 0.0005), (0.0006, t)], mat=mat, seg=5, caps=(False, False)); hl.delete(o); nx, ny = 14, 10
    ax, ay = np.linspace(-W / 2, W / 2, nx + 1), np.linspace(-H / 2, H / 2, ny + 1); X, Y = np.meshgrid(ax, ay); r = 0.0085; dx, dy = np.abs(X) - (W / 2 - r), np.abs(Y) - (H / 2 - r); c = (X > 0) & (dx > 0) & (dy > 0); d = np.hypot(dx, dy); m = np.maximum(dx, dy); X = np.where(c, W / 2 - r + dx / np.maximum(d, 1e-9) * m, X); Y = np.where(c, np.sign(Y) * (H / 2 - r + dy / np.maximum(d, 1e-9) * m), Y)
    f = np.clip((1 - (X / (W / 2 + 0.004)) ** 4) * (1 - (Y / (H / 2 + 0.003)) ** 4), 0, 1) ** 0.6; Z = z + side * (bulge * f + 0.0007 * noise2(X, Y, 55, seed) * f); Z += (0.0042 if side > 0 else 0) * np.clip(-X / (W / 2), 0, 1) ** 1.5; A = np.stack([X, Y, Z + t / 2], -1).reshape(-1, 3); B = np.stack([X, Y, Z - t / 2], -1).reshape(-1, 3); I = nx + 1; n = len(A); V = np.concatenate([A, B]); F = []
    for j in range(ny):
        for i in range(nx): a = j * I + i; F += [[a, a + 1, a + I + 1, a + I], [n + a, n + a + I, n + a + I + 1, n + a + 1]]
    ring = [i for i in range(nx)] + [j * I + nx for j in range(ny)] + [ny * I + i for i in range(nx, 0, -1)] + [j * I for j in range(ny, 0, -1)]
    for k in range(len(ring)): a, b = ring[k], ring[(k + 1) % len(ring)]; F.append([n + a, n + b, b, a])
    from desk_common import np_mesh
    q = np_mesh(name, V, F, np.zeros((sum(map(len, F)), 2)), ctx.mat(mat), None, 50); hl.uv_box(q); return q, A

def build(ctx, seed=0, n=0):
    root = ctx.root("wallet"); n %= 2; mat = ["leather_cognac", "leather_black"][n]; r = random.Random(seed + n); W, H = 0.108, 0.090; lo, _ = leaf(ctx, "low", mat, 0.0036, 0.0018, -1, seed + 1); up, _ = leaf(ctx, "up", mat, 0.0132, 0.0046, 1, seed + 2)
    p = [(-0.0535, 0.0034)] + [(-0.0535 - 0.0062 * math.sin(math.pi * i / 8) ** 0.8, 0.0034 + 0.0140 * (1 - math.cos(math.pi * i / 8)) / 2) for i in range(1, 8)] + [(-0.0535, 0.0174)]; t = 0.0021; inner = [(x + t * (0.9 if 0 < i < 8 else 0), z + (t * 0.5 if i == 0 else -t * 0.5 if i == 8 else t * 0.3 * (4 - i) / 4)) for i, (x, z) in enumerate(p)]; outer = [(x, z - (t * 0.5 if i == 0 else -t * 0.5 if i == 8 else 0)) for i, (x, z) in enumerate(p)]
    sp = hl.extrude("spine", (outer + inner[::-1])[::-1], H, (0, H / 2, 0), None, None, 0, plane="xz"); sp.data.materials.append(ctx.mat(mat)); hl.uv_box(sp); move(sp); mid = [shell(ctx, "pocket", 0.103, 0.0845, 0.007, [(0, z), (0, z + 0.0011)], mat=mat, seg=4) for z in (0.0060, 0.0112)]; L = join([lo, up, sp, *mid], "leather"); P = []
    for i, (cellname, x, y, z, a) in enumerate((("bank", 0.0135, 0.0020, 0.0073, 0.8), ("libcard", 0.0105, -0.0030, 0.0082, -0.7), ("loyal", 0.0150, -0.0010, 0.0091, 1.4), ("gift", 0.0118, 0.0015, 0.0124, -0.5))): c = slab(ctx, "card", 0.0856, 0.0540 if i != 2 else 0.0508, cellname, "p_offwhite", "p_offwhite", 0.0008, nx=2, ny=2, r=0.003); move(c, (x, y * 3, z), (0, 0, a)); P.append(c)
    for i, z in enumerate((0.0102, 0.0105, 0.0108)): c = slab(ctx, "note", 0.0780, 0.0665, "p_sage", "p_sage", "paper_cream", 0.0002, lambda x, y: (x, y, 0.0004 * np.sin(x * 90 + i)), nx=5, ny=1); move(c, (0.0155 + 0.0012 * i, 0.0128 + 0.0012 * i, z), (0, 0, r.uniform(-1, 1))); P.append(c)
    c = slab(ctx, "slip", 0.060, 0.050, "receipt_1", "paper", "paper", 0.0002, lambda x, y: (x, y, 0.0015 * np.clip((x - 0.018) / 0.012, 0, 1) ** 2), nx=6, ny=1); move(c, (0.0290, -0.0150, 0.0118), (0, 0, 4)); P.append(c); I = join(P, "inside"); dz = -min(v.co.z for v in L.data.vertices)
    for o in (L, I): o.data.transform(hl.Matrix.Translation((0.002, 0, dz))); o.data.update(); o.parent = root
    ctx.col(root, (0.112, 0.088, 0.0150), (0, 0, 0.0082)); ctx.col(root, (0.080, 0.062, 0.0050), (-0.008, 0, 0.0180)); return prop(ctx, root, 0.142, "leather", "wallet")
