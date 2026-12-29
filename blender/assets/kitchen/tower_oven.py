"""Tall housing for a built-in oven and a microwave, 0.80 wide: deep drawer at the bottom, one painted front panel with two openings, doors on top.
oven / micro: (z of the lower edge, height) of the openings, 0.724 wide. The appliances are assets of their own (topic range): support shelves at the
lower edges, free depth 0.60 behind the front plane y = -0.33. Their face plates (0.756 wide, 15 mm lower and higher than the opening) sit in a routed
bed with a 2.5 mm dark reveal all around, so they look built in and not glued on.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "tower_oven", "size": [0.80, 0.66, 2.52], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.80, color=cc.WHITE, oven=(0.445, 0.700), micro=(1.215, 0.450), open_w=0.724, label="oven cabinet"):
    root = cc.tall(ctx, "tower_oven", w, floors=(oven[0], micro[0], micro[0] + micro[1] + 0.030, 1.849), shelves=(2.180,), color=color); yf = cc.TF
    cc.bores(ctx, root, w, yf + 0.037, 0.26, [(2.19, 5)])
    zd = 0.400; z1 = cc.TALL_LINE - cc.G / 2; z0 = zd + cc.G / 2; zc = (z0 + z1) / 2; H = z1 - z0; W = w - cc.G; p = cc.paint(ctx, color); bed, gap = 0.0055, 0.0025
    rect = lambda q, g: (-open_w / 2 - g, open_w / 2 + g, q[0] - g - zc, q[0] + q[1] + g - zc); k = 0.016 + gap      # the plate laps the opening by 16 mm at the sides, 15 mm above and below
    wide = lambda q: (-0.378 - gap, 0.378 + gap, q[0] - 0.015 - gap - zc, q[0] + q[1] + 0.015 + gap - zc)
    cc.panel("front_panel", W, H, p, root, (0, yf - (cc.T - bed), zc), through=(wide(oven), wide(micro)), t=bed, arris=0.0014, inner=0.0008, seed=3)
    cc.panel("front_core", W, H, p, root, (0, yf, zc), through=(rect(oven, 0), rect(micro, 0)), t=cc.T - bed, arris=0.0006, inner=0.0006, seed=4)
    black = ctx.mat("cabinetry_slot")
    for q in (oven, micro):                               # foam seal at the bottom of the reveal
        x0, x1, a, b = wide(q); y = yf - (cc.T - bed) - 0.0004
        for x in (x0 + 0.003, x1 - 0.003): hl.box("seal", (0.006, 0.0008, b - a), (x, y, (a + b) / 2 + zc), black, root, 0)
        for z in (a + 0.003, b - 0.003): hl.box("seal", (x1 - x0, 0.0008, 0.006), (0, y, z + zc), black, root, 0)
    s = (W - open_w) / 2                                 # colliders of the panel: two stiles and three rails
    for a in (-1, 1): ctx.col(root, (s, cc.T, H), (a * (W - s) / 2, yf - cc.T / 2, zc))
    for a, b in ((z0, oven[0]), (oven[0] + oven[1], micro[0]), (micro[0] + micro[1], z1)): ctx.col(root, (open_w, cc.T, b - a), (0, yf - cc.T / 2, (a + b) / 2))
    dh = zd - cc.KICK; cc.drawer(ctx, "drawer", w, dh - cc.G, color, (0, yf, cc.KICK + dh / 2), root, depth=0.52, travel=0.47, label="baking sheet drawer", box_h=0.205)
    cc.doors2(ctx, root, "top", w, cc.TALL_LINE, cc.TALL_TOP, yf, color, "bottom", label)
    return root
