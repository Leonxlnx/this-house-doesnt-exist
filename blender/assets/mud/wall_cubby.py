"""Four open cubbies for the wall above the bench: painted case, V-groove back, face frame, crown, a brass card holder with a name under every one.
Origin: wall plane, middle, lower edge; front -Y. 1.40 wide, 0.30 deep, 0.385 high with the crown. FLOOR = height a basket stands on, BAY = middles of the bays, IN = free width, depth, height."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "wall_cubby", "size": [1.484, 0.343, 0.385], "room": "f1_mudhall"}
W, H, T, YF = mk.WC, 0.340, 0.019, -0.281; FLOOR = 0.0380; BAY = mk.BAY; IN = (mk.OPEN, 0.270, H - 0.050 - FLOOR)
CROWN = [(0.0, 0.0), (0.0055, 0.0), (0.0062, 0.0050), (0.0085, 0.0075), (0.0120, 0.0130), (0.0190, 0.0215), (0.0285, 0.0285), (0.0345, 0.0310), (0.0355, 0.0350), (0.0420, 0.0360), (0.0420, 0.0445), (0.0, 0.0445)]

def build(ctx, seed=0, names=("nora", "mark", "theo", "jess")):
    """names: cards from local -x to +x."""
    root = ctx.root("wall_cubby"); m = ctx.mat(mk.PAINT); P = []
    for i, x in enumerate(mk.POST): e = 0.0095 if i == 0 else -0.0095 if i == 4 else 0; P.append(hl.box("side", (T, -YF - (0.0004 if e else 0.0068), H - 0.0004), (x - e, (YF - (0.0004 if e else 0.0068)) / 2, H / 2), m, None, 0.0006, 1, grain="z", seed=i))
    for i, x in enumerate(mk.BAY):
        for k, z in enumerate((FLOOR - 0.00925, H - 0.0096)): P.append(hl.box("board", (mk.PITCH - T - 0.0002, 0.2740, 0.0185), (x, -0.0069 - 0.1370, z), m, None, 0.0006, 1, grain="x", seed=20 + 4 * k + i))
        P.append(hl.box("cleat", (mk.PITCH - T - 0.0002, 0.0180, 0.0190), (x, -0.0160, 0.0096), m, None, 0.0008, 1, grain="x", seed=30 + i))
    mk.ac.one(P, "cubby_case", root); mk.vgroove(ctx, "cubby_back", W - 2 * T - 0.0010, H - 0.0010, 0.0062, (0, -0.0004, 0.0005), root); mk.frame(ctx, "cubby_frame", 0.0, H, 0.0500, FLOOR, YF - 0.0001, root)
    y1 = YF - 0.0192; hl.sweep("crown", [(-W / 2, -0.0005, H - 0.0010), (-W / 2, y1, H - 0.0010), (W / 2, y1, H - 0.0010), (W / 2, -0.0005, H - 0.0010)], CROWN, (0, 0, 0), m, root, smooth_angle=hl.RAD(35)); hl.box("crown_top", (W + 0.004, -y1, 0.0080), (0, y1 / 2, H + 0.0392), m, root, 0.0004, 1, grain="x", seed=44)
    for x, n in zip(mk.BAY, names): mk.card(ctx, root, "tag_" + n, (x, y1 + 0.0003, FLOOR / 2))
    for x in mk.POST: ctx.col(root, (T, 0.300, H), (x, -0.150, H / 2))
    ctx.col(root, (W, 0.300, 0.0185), (0, -0.150, FLOOR - 0.00925)); ctx.col(root, (W, 0.019, FLOOR), (0, YF - 0.0095, FLOOR / 2)); ctx.col(root, (W, 0.019, 0.050), (0, YF - 0.0095, H - 0.025)); ctx.col(root, (W, 0.0070, H), (0, -0.0035, H / 2)); ctx.col(root, (W + 0.084, 0.342, 0.064), (0, -0.171, H + 0.0120))
    ctx.hs(root, {"name": "cubbies", "body": "static", "mat": "wood"}); return root
