"""Powder room: ONE botanical print, wide mat, walnut, straight, middle at 1.50 (STYLE.md, powder 1), over the toilet: at y 1.93 the open door leaf (hinge x 10.10) hid it; linen towel in a brass ring beside the vanity (2). World metres; origin of a picture = wall plane, middle.
The small poppy, the old holes and the crooked towel of before: cook/snapshots/dress_ground."""

W, E, S, N = 9.46, 11.54, 0.10, 2.54; YM, XM = 1.32, 10.50; LO, HI, RAIL = 0.245, 0.920, 1.045          # wall planes, middles; panels from LO (over the rosette of the toilet valve, 0.230) to HI, upper edge of the chair rail: over the splash of the vanity (0.992), under its outlet (1.052)

def panels(ctx):
    """Picture-frame panels under a chair rail on all four walls: 85 mm from corner, casing and rail; on the west wall one panel stands behind the toilet, in line with it and with the print; none behind the vanity."""
    P = lambda id, at, rot, frames, rails: ctx.place("mud/wall_frames", at=(*at, 0), rot=rot, id="panels_powder_" + id, params={"frames": [[round(a, 4), round(b, 4), LO, HI] for a, b in frames], "rails": [[round(a, 4), round(b, 4), z] for a, b, z in rails]})
    e = 0.0002; y = (N - S) / 2 - e; x = (E - W) / 2 - e; low = RAIL - 0.0004          # two rails cross in every corner: never in one plane
    P("w", (W, YM), 90, [(a - YM, b - YM) for a, b in ((0.185, 0.515), (0.600, 1.120), (1.205, 1.790), (1.875, 2.455))], [(-y, y, low)])
    P("e", (E, YM), -90, [(YM - b, YM - a) for a, b in ((0.185, 0.555), (1.685, 2.455))], [(-y, y, low)])
    P("s", (XM, S), 180, [(-0.955, -0.345), (-0.260, 0.260), (0.345, 0.955)], [(-x, x, RAIL)])          # the paper holder (rosette x 10.060 to 10.113) sits inside the western one
    P("n", (XM, N), 0, [(-0.955, -0.580), (0.580, 0.955)], [(-x, -0.4945, RAIL), (0.4945, x, RAIL)])          # the casing of the door between them

def place(ctx):
    panels(ctx)
    ctx.place("decor/frame_art", at=(9.46, 0.86, 1.50), rot=90, id="art_powder", params={"art": "lavender", "w": 0.36, "mat": 0.07, "kind": "walnut", "tilt": 0}, seed=11)
    ctx.place("bath/towel_ring", at=(11.54, 1.80, 1.28), rot=-90, id="towel_ring_powder", params={"metal": "k_brass"})          # east wall, 20 cm past the end of the vanity (y 1.60): one step from the basin, clear of the door
    ctx.place("decor/vase", at=(10.545, 0.090, 1.345), rot=30, id="vase_powder", params={"kind": "bud", "stems": "grass", "count": 2, "length": 0.15}, seed=6)
