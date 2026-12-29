"""Storm drain at the curb: cast grate in the gutter pan, frame, curb hood with the opening behind it, concrete box below with a little water and leaves at the bottom.
Origin: curb line in the middle of the opening (d = 4.35 from the middle of the street) at z 0 of the world; -Y looks to the street. build(ctx, seed)."""
import math
import numpy as np
import site_common as S
META = {"id": "storm_drain", "size": [1.24, 0.75, 0.9], "room": "ext_street"}
W, D0, D1 = 0.60, -0.43, 0.0          # grate: length along the curb, from the gutter to the curb face

def build(ctx, seed=0):
    root = ctx.root("storm_drain"); M = S.Mesh(); G = S.rng("drain", seed); z = -0.888; pan = lambda x, y: -0.879 - 0.017 * np.clip((np.asarray(y) + 0.45) / 0.42, 0, 1); hw = W / 2
    # concrete round the frame (the rest of the pan inside the gap of the curb), warped down to the grate
    warp = lambda x, y: pan(x, y) - 0.012 * S.smooth(1 - (np.maximum(np.abs(x) - hw, 0) / 0.28)) * S.smooth((y + 0.46) / 0.12)
    for a, b, c, d in ((-0.62, -hw - 0.035, -0.45, 0.0), (hw + 0.035, 0.62, -0.45, 0.0), (-hw - 0.035, hw + 0.035, -0.45, D0 - 0.02)):
        M.sheet(S.lines(a, b, 0.09), S.lines(c, d, 0.07), warp, "site_conc_gutter")
    f = lambda x, y: np.full(np.shape(x), z - 0.012)
    for x in (-1, 1): M.box((0.034, 0.44, 0.05), (x * (hw + 0.018), -0.215, z - 0.034), "site_iron", 0.003, seed=1)
    for y in (D0 - 0.006, D1 - 0.004): M.box((W + 0.07, 0.030, 0.05), (0, y, z - 0.034), "site_iron", 0.003, seed=2)
    n = 11                                 # bars run along the wheel path crosswise, so a bicycle tyre does not fall in
    for k in range(n): x = -hw + W * (k + 0.5) / n; M.box((0.024, 0.395, 0.038), (x, -0.215, z - 0.029), "site_iron_worn" if 2 < k < 9 else "site_iron", 0.004, seed=k)
    for y in (-0.30, -0.13): M.box((W, 0.020, 0.026), (0, y, z - 0.038), "site_iron", 0.003, seed=5)
    # curb hood: cast plate with a rounded nose, letters on its top, opening of 11 cm below
    top = -0.752; P = np.array([(-0.004, top - 0.036), (-0.010, top - 0.022), (-0.004, top - 0.008), (0.010, top - 0.001), (0.03, top), (0.150, top), (0.150, top - 0.05), (0.020, top - 0.05)]); X = S.lines(-0.62, 0.62, 0.31); M.loft(np.stack([np.stack([np.full(len(P), x), P[:, 0], P[:, 1]], 1) for x in X]), "site_iron", closed=True, flip=True, caps=True, sharp=40, seed=3)
    for x in (-1, 1): M.box((0.20, 0.15, 0.125), (x * 0.52, 0.077, -0.862), "site_conc_curb", 0.008, seed=4 + x)
    for x in (-0.14, 0.14): M.box((0.030, 0.040, 0.105), (x, 0.030, -0.852), "site_iron", 0.004, seed=6)
    # the pit, seen through the bars and the opening. Its walls carry years of mud: clean concrete glowed in there
    bz = -1.62; bx, y0, y1 = 0.43, -0.44, 0.34; c = [(-bx, y0), (bx, y0), (bx, y1), (-bx, y1)]
    for i in range(4): a, b = np.array(c[i]), np.array(c[(i + 1) % 4]); M.add(np.array([(*a, bz), (*b, bz), (*b, z - 0.055), (*a, z - 0.055)]), np.array([(3, 2, 1, 0)]), np.array([[(0, 0.75), (0.8, 0.75), (0.8, 0), (0, 0)]]), "site_joint")
    M.add(np.array([(-bx, y0, bz), (bx, y0, bz), (bx, y1, bz), (-bx, y1, bz)]), np.array([(0, 1, 2, 3)]), np.array([[(0, 0), (0.86, 0), (0.86, 0.78), (0, 0.78)]]), "site_soil"); M.add(np.array([(-bx, 0.02, -0.80), (bx, 0.02, -0.80), (bx, y1, -0.80), (-bx, y1, -0.80)]), np.array([(3, 2, 1, 0)]), np.array([[(0, 0), (0.86, 0), (0.86, 0.3), (0, 0.3)]]), "site_joint")
    for x in (-1, 1):                      # dirt in the joints to the curb on both sides, and the chamber behind the opening closed to the top
        M.sheet(sorted((x * 0.605, x * 0.640)), [-0.455, -0.03], lambda x, y: pan(x, y) - 0.016, "site_joint"); V = np.array([(x * 0.622, 0.001, -0.93), (x * 0.622, 0.156, -0.93), (x * 0.622, 0.156, -0.766), (x * 0.622, 0.001, -0.766)]); F = np.array([(0, 1, 2, 3), (3, 2, 1, 0)]); M.add(V, F, S.box_uv(V, F), "site_joint", sharp=20)
        V = np.array([(x * bx, 0.0, z - 0.056), (x * bx, y1, z - 0.056), (x * bx, y1, -0.80), (x * bx, 0.0, -0.80)]); F = np.array([(3, 2, 1, 0) if x > 0 else (0, 1, 2, 3)]); F = F[:, ::-1]; M.add(V, F, S.box_uv(V, F), "site_joint", sharp=20)
    V = np.array([(-bx, y1, z - 0.056), (bx, y1, z - 0.056), (bx, y1, -0.80), (-bx, y1, -0.80)]); F = np.array([(0, 1, 2, 3)]); M.add(V, F, S.box_uv(V, F), "site_joint", sharp=20)
    S.obj(ctx, M, "drain", root); D = S.Mesh()      # silt that every rain leaves on both sides of the grate, more on the side the water comes from (east)
    for x0, x1, v0, v1 in ((-0.615, -hw - 0.036, 0.62, 0.86), (hw + 0.036, 0.615, 0.12, 0.42)): u, v = np.meshgrid(np.linspace(-0.40, -0.002, 5), np.linspace(x0, x1, 4), indexing="ij"); D.patch(np.stack([v, u, warp(v, u) + 0.0012], 2), 0, "site_stain_b", flip=True, box=(0, 1, v0, v1))
    S.obj(ctx, D, "drain_silt", root, shadow=False)
    T = "DUMP NO WASTE   DRAINS TO MILL RIVER"
    import hl; hl.text("drain_text", T, 0.030, 0.002, (0, 0.092, top + 0.001), ctx.mat("site_iron"), root, rot=(0, 0, 0))
    S.col(ctx, root, (1.24, 0.45, 0.10), (0, -0.225, z - 0.05), mat="metal"); S.col(ctx, root, (1.24, 0.15, 0.14), (0, 0.075, top - 0.07), mat="metal")
    return root
