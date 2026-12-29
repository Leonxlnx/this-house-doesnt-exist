"""Mud hall bench for four: painted frame with V-groove back, bays open to the floor (the floor register blows out through the third one), shoe shelf in three of them, oak seat glued from four boards.
Origin: wall plane, middle, on the floor; front -Y. 1.40 wide, 0.40 deep, seat top 0.460. The panels are cut out around baseboard and shoe moulding.
SHELF, FLOOR: heights to stand shoes on, BAY: middles of the four bays (local x)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
META = {"id": "bench", "size": [1.424, 0.402, 0.460], "room": "f1_mudhall"}
W, H, T, YF = mk.WC, 0.426, 0.019, -0.360          # width, top of the frame, panel thickness, back of the face frame
SEAT, SHELF = 0.460, 0.2000; BAY = mk.BAY

def build(ctx, seed=0, tall=0):
    """tall: number of the bay without a shelf (0 = local -x)."""
    root = ctx.root("bench"); m = ctx.mat(mk.PAINT); side = mk.BASE + [(-0.0004, H), (YF, H), (YF, 0.0)]; inner = [(-0.0275, 0.0), (-0.0275, 0.0200), (-0.0158, 0.0200), (-0.0158, 0.1408), (-0.0068, 0.1408), (-0.0068, H), (YF, H), (YF, 0.0)]
    P = [hl.extrude("panel", side if i in (0, 4) else inner, T, (x - T / 2 + (0.0095 if i == 0 else -0.0095 if i == 4 else 0) * -1, 0, 0), m, None, 0.0006, 1, plane="yz", grain="z", seed=i) for i, x in enumerate(mk.POST)]
    for i, x in enumerate(mk.BAY):               # nailers under the seat, shelves on cleats
        P.append(hl.box("rail", (mk.PITCH - T - 0.0004, 0.0190, 0.060), (x, -0.0068 - 0.0098, H - 0.0301), m, None, 0.0008, 1, grain="x", seed=40 + i))
        if i == tall: continue
        a, b = x - (mk.PITCH - T) / 2 + 0.0002, x + (mk.PITCH - T) / 2 - 0.0002
        if i == 0: a -= 0.0
        P.append(hl.box("shelf", (b - a, 0.3290, 0.0185), ((a + b) / 2, -0.0168 - 0.1645, SHELF - 0.00925), m, None, 0.0014, 2, grain="x", seed=50 + i))
        for s in (-1, 1): P.append(hl.box("cleat", (0.0120, 0.290, 0.0200), ((b - 0.0062) if s > 0 else (a + 0.0062), -0.1900, SHELF - 0.0185 - 0.0101), m, None, 0.0010, 1, grain="y", seed=60 + i))
    mk.ac.one(P, "bench_case", root); mk.vgroove(ctx, "bench_back", W - 2 * T - 0.0010, H - 0.1412, 0.0062, (0, -0.0004, 0.1411), root)
    mk.frame(ctx, "bench_frame", 0.0, H, 0.0480, 0.0, YF - 0.0001, root); mk.staves(ctx, "bench_seat", W + 0.024, 0.4015, SEAT - H - 0.0002, (0, -0.0005, SEAT), root, 4, seed=2)
    c = root; ctx.col(c, (W + 0.024, 0.401, SEAT - H), (0, -0.2010, (SEAT + H) / 2)); ctx.col(c, (W, 0.0190, 0.0480), (0, YF - 0.0095, H - 0.0240)); ctx.col(c, (W, 0.0066, H - 0.141), (0, -0.0035, (H + 0.141) / 2))
    for x in mk.POST: ctx.col(c, (T, 0.330, H), (x, -0.1950, H / 2)); ctx.col(c, (mk.STILE, 0.0190, H), (x, YF - 0.0095, H / 2))
    for i, x in enumerate(mk.BAY):
        if i != tall: ctx.col(c, (mk.PITCH - T, 0.3290, 0.0185), (x, -0.1813, SHELF - 0.00925))
    for i, x in enumerate((-0.46, 0.0, 0.46)): ctx.fx(f"seat_{i + 1}", {"seat": True, "eye": 0.76, "name": "bench"}, (x, -0.215, SEAT), root)
    ctx.hs(root, {"name": "bench", "body": "static", "mat": "wood"}); return root
