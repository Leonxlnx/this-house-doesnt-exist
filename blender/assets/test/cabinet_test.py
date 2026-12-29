import hl
META = {"id": "cabinet_test", "size": [0.6, 0.62, 0.9], "room": "test"}
def build(ctx, seed=0):
    r = ctx.root("cabinet_test"); g = ctx.mat("_test_green"); m = ctx.mat("_test_brass"); w = ctx.mat("_test_wood"); s = ctx.mat("_test_stone")
    for x in (-0.291, 0.291): hl.box("side", (0.018, 0.58, 0.76), (x, 0.01, 0.48), w, r, grain="z")
    hl.box("bottom", (0.564, 0.58, 0.018), (0, 0.01, 0.11), w, r); hl.box("back", (0.564, 0.006, 0.76), (0, 0.297, 0.48), w, r); hl.box("kick", (0.6, 0.018, 0.1), (0, -0.22, 0.05), g, r)
    d = hl.shaker_front(ctx, "door", 0.594, 0.55, g, at=(-0.297, -0.285, 0.385), parent=r, origin="left"); ctx.hs(d, {"joint": "hinge", "axis": "-z", "min": 0, "max": 100, "name": "cabinet", "feel": "cabinet_soft"})
    hl.bar_pull(ctx, "pull", 0.14, m, (0.55, -0.02, 0.17), d, vertical=True)
    dr = hl.shaker_front(ctx, "drawer", 0.594, 0.17, g, at=(0, -0.285, 0.755), parent=r); ctx.hs(dr, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.42, "name": "drawer", "feel": "drawer_soft"})
    hl.bar_pull(ctx, "pull2", 0.16, m, (0, -0.02, 0), dr)
    for x in (-0.255, 0.255): hl.box("ds", (0.013, 0.48, 0.11), (x, 0.24, -0.01), w, dr)
    hl.box("db", (0.50, 0.48, 0.008), (0, 0.24, -0.06), w, dr)
    top = hl.extrude("top", hl.rounded_rect(0.64, 0.64, 0.004, 3), 0.03, (0, -0.005, 0.865), s, r, 0.003, 3, holes=[hl.circle(0.12, 40)])
    hl.lathe("bowl", [(0, 0), (0.03, 0), (0.05, 0.004), (0.085, 0.03), (0.1, 0.07), (0.097, 0.07), (0.08, 0.032), (0.045, 0.008), (0, 0.006)], (0.18, 0.16, 0.8955), s, r, 48)
    hl.cushion("pillow", (0.3, 0.3, 0.1), (-0.15, 0.13, 0.95), ctx.mat("_test_linen"), r)
    hl.tube("faucet", [(0.22, -0.2, 0.895), (0.22, -0.2, 1.2), (0.05, -0.2, 1.2), (0.05, -0.2, 1.1)], 0.011, mat=m, parent=r, fillet=0.06)
    hl.screw(ctx, "scr", 0.004, (0.2, -0.33, 0.88), m, r)
    hl.text("label", "Hello 123", 0.02, 0.0005, (0, -0.0215, 0.05), m, dr)
    return r
