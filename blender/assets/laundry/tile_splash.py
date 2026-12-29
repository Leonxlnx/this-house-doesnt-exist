"""Tiles of the laundry: the handmade white ones of the kitchen (every tile modelled, see kitchen/surfaces_common.py) from the low stone splash up to the wall cabinets, under the window, and behind washer and dryer.
Origin as laundry/counter: wall plane at the middle of the sink, on the floor, front -Y (in the room rot 180, so local +x is west)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "tile_splash", "size": [4.23, 0.011, 0.54], "room": "f1_laundry"}
Z, TOP = 1.0205, 1.41995; LOW = Z - 2 * sc.PZ          # upper side of the stone splash, underside of the wall cabinets, first course behind the machines (their tops stand at 0.985)

@lean.on
def build(ctx, seed=0, x0=-2.0995, x1=2.1395, stone=-0.4735, window=0.6943, apron=1.0947):
    """x0, x1: walls east and west; stone: where counter and splash end; window: half width of its casing; apron: underside of the apron."""
    root = ctx.root("tile_splash"); w = window; R = [(x0, -w, LOW, TOP), (-w, stone, LOW, apron), (stone, w, Z, apron), (w, x1, Z, TOP)]; P = sc.pieces(R, Z, 0.0340); sc.tiles(ctx, "tiles", P, root, 23 + seed); e = ctx.mat("surfaces_edge"); d = 0.0112
    for a, b, z in ((x0, -w, TOP + 0.0012), (w, x1, TOP + 0.0012)): hl.box("edge", (b - a, d, 0.0024), ((a + b) / 2, -d / 2, z), e, root, 0.0006)
    hl.box("edge", (0.0024, d, Z - LOW + 0.001), (stone + 0.0004, -d / 2, (Z + LOW) / 2), e, root, 0.0006)
    si = ctx.mat("surfaces_silicone"); prof = [(sc.FACE + a, b) for a, b in sc.cove()]; hl.sweep("bead", [(stone, 0, Z - 0.0003), (x1, 0, Z - 0.0003)], prof, mat=si, parent=root)
    for a, b, c, f in R: ctx.col(root, (b - a, sc.FACE, f - c), ((a + b) / 2, -sc.FACE / 2, (c + f) / 2))
    print(f"  laundry tiles: {len(P)}, narrowest {min(p[1] - p[0] for p in P):.3f}, lowest {min(p[3] - p[2] for p in P):.3f}"); return root
