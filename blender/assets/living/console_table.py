"""Console table in oak: waterfall frame bent in one piece, two working drawers with brass knobs, lower shelf. Origin at the floor, back edge at y=+d/2.
Params: w, d, h."""
import hl
from living_common import join_at, wood_sweep
import lean
META = {"id": "console_table", "size": [1.10, 0.33, 0.78], "room": "f1_foyer"}

@lean.on
def build(ctx, seed=0, w=1.10, d=0.33, h=0.78):
    root = ctx.root("console_table"); N = hl.load_asset("bedroom/nightstand"); oak, brass, t = ctx.mat("liv_oak"), ctx.mat("liv_brass"), 0.030; hw = w / 2; P = []; r = 0.075; c = t / 2
    path = hl.fillet_path([(-hw + c, 0, 0.003), (-hw + c, 0, h - c), (hw - c, 0, h - c), (hw - c, 0, 0.003)], r, 10); P.append(wood_sweep("waterfall", path, d, t, oak, None, 0.0040, up=(-1, 0, 0), seed=seed + 3))
    iw = w - 2 * t; z1 = h - t; dh = 0.118; z0 = z1 - dh - 0.014
    P.append(hl.box("shelf", (iw + 0.001, d - 0.024, 0.022), (0, 0.004, 0.170), oak, None, 0.0025, 2, grain="x", seed=seed + 5)); P.append(hl.box("drawer_bottom", (iw + 0.001, d - 0.020, 0.014), (0, 0.003, z0 + 0.007), oak, None, 0.0016, 2, grain="x", seed=seed + 6))
    P.append(hl.box("back", (iw + 0.001, 0.010, dh), (0, d / 2 - 0.012, z1 - dh / 2), oak, None, 0.0006, grain="x", seed=seed + 7)); P.append(hl.box("divider", (0.020, d - 0.026, dh), (0, 0.005, z1 - dh / 2), oak, None, 0.0012, grain="y", seed=seed + 8))
    for s in (-1, 1): P.append(hl.cyl("pad", 0.010, 0.003, (s * (hw - c), 0.11, 0), ctx.mat("liv_felt"), None, 0.0006, 14)); P.append(hl.cyl("pad", 0.010, 0.003, (s * (hw - c), -0.11, 0), ctx.mat("liv_felt"), None, 0.0006, 14))
    # corner filler behind the rounded shoulders so nothing shows between drawer and bend
    join_at(P, "console_body", root); gap = 0.0028; dw = (iw - 0.020) / 2 - 2 * gap; fh = dh - 2 * gap; depth = d - 0.050
    for s, side in ((-1, "left"), (1, "right")):
        x = s * (0.010 + gap + dw / 2); fy = -d / 2 + 0.007; Q = [hl.box("front", (dw, 0.018, fh), (0, 0.009, 0), oak, None, 0.0016, 2, grain="x", seed=seed + 15 + s)]
        b = fh - 0.022; zb = -0.004
        for q in (-1, 1): Q.append(hl.box("side", (0.010, depth, b), (q * (dw / 2 - 0.011), 0.018 + depth / 2, zb), oak, None, 0.0010, grain="y", seed=seed + 17 + q))
        Q.append(hl.box("rear", (dw - 0.030, 0.010, b), (0, 0.018 + depth - 0.005, zb), oak, None, 0.0010, grain="x", seed=seed + 19)); Q.append(hl.box("floor", (dw - 0.024, depth, 0.006), (0, 0.018 + depth / 2, zb - b / 2 + 0.006), oak, None, 0.0004, grain="x", seed=seed + 20))
        for q in (-1, 1):          # through dovetails at both ends of the sides, a steel runner along them
            Q.append(N._dovetails("dove", q * (dw / 2 - 0.0058), q, 0.0184, 0.0176 + depth, zb - b / 2 + 0.001, zb + b / 2 - 0.001, 0.010, 4, oak, ctx.mat("cabinetry_oak_end"))); k = q * (dw / 2 - 0.0057)
            Q.append(hl.sweep("runner", [(k, 0.022, zb - 0.004), (k, depth + 0.006, zb - 0.004)], [(u * q, v) for u, v in ((0.0, -0.0070), (0.0062, -0.0070), (0.0062, -0.0046), (0.0022, -0.0046), (0.0022, 0.0046), (0.0062, 0.0046), (0.0062, 0.0070), (0.0, 0.0070))][::q], mat=ctx.mat("stainless_brushed"), smooth_angle=30))
        Q.append(hl.lathe("knob", [(0.0080, 0), (0.0080, 0.0015), (0.0050, 0.003), (0.0045, 0.010), (0.0055, 0.0135), (0.0105, 0.0165), (0.0120, 0.0200), (0.0110, 0.0230), (0.0065, 0.0246), (0, 0.0250)], (0, 0, 0), brass, None, 28, axis="y"))
        o = join_at(Q, f"drawer_{side}", root, (x, fy, z1 - dh / 2)); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": round(depth * 0.72, 3), "name": f"{side} drawer", "feel": "drawer_old"})
        ctx.col(o, (dw, 0.018, fh), (0, 0.009, 0)); ctx.col(o, (dw - 0.024, depth, 0.008), (0, 0.018 + depth / 2, zb - b / 2 + 0.005)); ctx.col(o, (dw - 0.024, 0.010, b), (0, 0.018 + depth - 0.005, zb))
        for q in (-1, 1): ctx.col(o, (0.010, depth, b), (q * (dw / 2 - 0.011), 0.018 + depth / 2, zb))
    for s in (-1, 1): ctx.col(root, (t, d, h - 0.05), (s * (hw - c), 0, (h - 0.05) / 2))
    ctx.col(root, (w - 0.06, d, t), (0, 0, h - c)); ctx.col(root, (iw, d - 0.024, 0.022), (0, 0.004, 0.170)); ctx.col(root, (iw, d - 0.02, 0.014), (0, 0.003, z0 + 0.007)); ctx.col(root, (0.020, d - 0.03, dh), (0, 0.005, z1 - dh / 2)); ctx.col(root, (iw, 0.010, dh), (0, d / 2 - 0.012, z1 - dh / 2))
    return root
