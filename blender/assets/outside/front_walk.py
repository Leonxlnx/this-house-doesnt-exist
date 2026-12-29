"""Front walk from the porch steps to the sidewalk (six squares of concrete, framed and divided by bluestone), stoop of the garage back door and the stepping stones from there to the patio.
build(ctx, part="walk" | "stoop" | "stones", seed). World metres: place at (0, 0, 0)."""
import math
import numpy as np
import site_common as S
from stone_band import stones
META = {"id": "front_walk", "size": [1.6, 8.1, 0.4], "room": "ext_yard"}

def build(ctx, part="walk", seed=0):
    root = ctx.root("front_" + part); M = S.Mesh(); D = S.Mesh(); G = S.rng("fwalk", part, seed); ctx.hs(root, {"write": True}) if part != "stones" else None          # chalk
    if part == "walk":
        x0, x1 = S.WALK; ys = np.linspace(-11.1, S.WALK_Y, 7); g = 0.0035; T = []
        for k in range(6):
            t = (G.normal(0, 0.0008), G.normal(0, 0.0008), G.normal(0, 0.0008)) if k != 3 else (-0.0012, 0.0012, 0.0006); T.append(t); M.slab(x0, x1, ys[k] + g, ys[k + 1] - g * (k < 5), S.path_z, ("site_conc", "site_conc_c", "site_conc_b", "site_conc_d")[(k * 3 + 1) % 4], "site_conc_edge", "site_conc_side", nx=2, ny=2, seed=k, tilt=t, skirt=0.08, across=False, worn=(x0 + x1) / 2)
        for y in ys[1:6]: M.sheet([x0 + 0.003, x1 - 0.003], [y - 0.010, y + 0.010], lambda x, y: S.path_z(5.8, y) - 0.0048, "site_joint")
        M.sheet([x0, x1], [-11.112, -11.088], lambda x, y: np.full(np.shape(x), -0.7415), "site_felt")
        def own(x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); k = np.clip(np.searchsorted(ys, y) - 1, 0, 5); t = np.array(T)[k]; return S.path_z(x, y) + t[..., 0] + t[..., 1] * (x - (x0 + x1) / 2) + t[..., 2] * (y - (ys[k] + ys[k + 1]) / 2)          # top of the squares as they really lie
        # bluestone frame: 19 cm along both edges, a header of the same width over every joint, the same stone as porch and steps. The front three millimetres of the concrete under it are never seen
        w, j, B = 0.19, 0.008, S.Mesh(); end = S.WALK_Y - 0.004; pz = S.path_z
        for a, b in ((x0, x0 + w), (x1 - w, x1)): B.sheet([a + 0.004, b - 0.002], np.linspace(-11.09, end, 7), lambda x, y: pz(x, y) + 0.0018, "ext_mortar")
        heads = [(-11.09, -11.09 + w), *[(y - w / 2, y + w / 2) for y in ys[1:6]], (end - w, end)]
        for a, b in heads: B.sheet([x0 + w, (x0 + x1) / 2, x1 - w], [a + 0.002, b - 0.002], lambda x, y: pz(x, y) + 0.0018, "ext_mortar")
        stones(B, G, [(x0 - 0.003, -11.09, x0 + w, end, 13), (x1 - w, -11.09, x1 + 0.003, end, 13)], pz, ("ext_bluestone", "ext_bluestone_b", "ext_bluestone_c"), (5, 3, 3), lift=0.0045); stones(B, G, [(x0 + w + j, a, x1 - w - j, b, 2) for a, b in heads], pz, ("ext_bluestone", "ext_bluestone_b", "ext_bluestone_c"), (5, 3, 3), lift=0.0042); S.obj(ctx, B, "walk_border", root)
        for x, y, s, c, r in ((5.62, -7.1, 0.6, 3, 0), (6.0, -9.7, 0.6, 5, 100)): D.stain(c, (x, y), (s, s), own, rot=r, lift=0.0014, nx=3, ny=3)
        for a, b in ((-11.1, -3.2), (-3.2, S.WALK_Y)): S.col_slab(ctx, root, x0, x1, a, b, lambda x, y: S.path_z(5.8, y), 0.12, "stone", "concrete_walk")
    elif part == "stoop":
        x0, x1, y0, y1 = S.STOOP; M.slab(x0, x1, y0, y1, lambda x, y: S.STOOP_Z - 0.010 * (np.asarray(y) - y0), "site_conc_b", "site_conc_edge", "site_conc_side", r=0.014, band=0.055, skirt=0.16, seed=1); D.stain(3, (22.0, 9.1), (0.9, 0.7), lambda x, y: S.STOOP_Z - 0.010 * (np.asarray(y) - S.STOOP[2]), lift=0.0018, nx=1, ny=1); S.col(ctx, root, (x1 - x0, y1 - y0, 0.18), ((x0 + x1) / 2, (y0 + y1) / 2, S.STOOP_Z - 0.095), mat="stone", name="concrete_stoop")
    else:
        for k, (x, y) in enumerate(S.STONES):       # natural cleft stones, set by hand: no two alike, each a little off level
            n = int(G.integers(6, 9)); a = np.sort(np.arange(n) / n * S.TAU + G.uniform(-0.22, 0.22, n)); r = G.uniform(0.21, 0.275, n) * (1.08 if k % 3 else 0.96); o = S.catmull(np.stack([r * np.cos(a) * 1.12, r * np.sin(a) * 0.92], 1), 3, closed=True); z = float(S.ground(x, y)) + float(S.uneven(x, y)); T = S.move((x, y, z + 0.011), G.uniform(0, 360), G.normal(0, 0.55), G.normal(0, 0.55)); M.prism(o, -0.05, 0.0, "site_paver_" + "abcd"[(k * 5 + 1) % 4], bev=0.006, M=T, seed=k, sharp=50)
            S.col(ctx, root, (0.44, 0.38, 0.05), (x, y, z - 0.014), mat="stone", name="concrete_stone")
    S.obj(ctx, M, part, root, planar=part == "walk"); S.obj(ctx, D, part + "_stains", root, shadow=False); return root
