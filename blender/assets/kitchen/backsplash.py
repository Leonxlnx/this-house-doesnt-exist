"""Backsplash of handmade white tiles 203 x 69 mm in running bond, every tile modelled, grout 1.6 to 2.6 mm wide and 0.5 to 1.7 mm deep.
The bond is shifted so that no cut piece is narrower than 80 mm (north) or 50 mm (west).
wall "north": origin wall plane at the middle of the range (world 2.90, 11.70, 0), rot 0. wall "west": origin at the middle of the sink (0.10, 8.00, 0), rot 90."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "backsplash", "size": [4.5, 0.011, 2.13], "room": "f1_kitchen"}
Z = 0.9205; TOP = Z + 7 * sc.PZ          # 1.42

def edge(ctx, root, a, b):
    """Slim white edge profile along a free edge, from a to b (x, z)."""
    (x0, z0), (x1, z1) = a, b; v = abs(x1 - x0) < 1e-6; t, d = 0.0024, 0.0112
    return hl.box("edge", (t if v else x1 - x0, d, z1 - z0 if v else t), ((x0 + x1) / 2, -d / 2, (z0 + z1) / 2), ctx.mat("surfaces_edge"), root, 0.0006)

def bead(ctx, root, x0, x1, z=0.92):
    """Silicone between tile and stone."""
    hl.sweep("bead", [(x0, 0, z), (x1, 0, z)], [(sc.FACE + a, b) for a, b in sc.cove()], mat=ctx.mat("surfaces_silicone"), parent=root)

@lean.on
def build(ctx, seed=0, wall="north"):
    root = ctx.root("backsplash_" + wall); C = lambda x0, x1, z0, z1: ctx.col(root, (x1 - x0, sc.FACE, z1 - z0), ((x0 + x1) / 2, -sc.FACE / 2, (z0 + z1) / 2))
    if wall == "north":
        L, R, N = -2.7905, 1.6976, 0.6490
        def hidden(a, b, c, d):          # behind the hood
            if c < sc.HOOD_Z + 0.02: return False
            w = sc.HOOD_W if d < sc.HOOD_Z + sc.BAND else sc.hood_section(d)[0]; return max(abs(a), abs(b)) < w - 0.012
        P = sc.pieces([(-0.457, 0.457, Z - sc.PZ, Z), (L, R, Z, TOP), (-N, N, TOP, 3.0495)], Z, 0.0560, hidden); sc.tiles(ctx, "tiles", P, root, 11 + seed)
        edge(ctx, root, (R + 0.0012, 0.9202), (R + 0.0012, 1.4205))
        for s in (-1, 1): edge(ctx, root, (s * (N + 0.0002), 2.520), (s * (N + 0.0002), 3.050))
        hl.sweep("bead", [(0, 0, 0.9225), (0, 0, TOP)], [(-sc.FACE - a, L + 0.0002 + b) for a, b in sc.cove(0.0030)], mat=ctx.mat("surfaces_silicone"), parent=root); bead(ctx, root, L, -0.460); bead(ctx, root, 0.460, R); C(L, R, 0.85, TOP); C(-N, N, TOP, 3.05)
    else:
        L, R, W, A = -1.4976, 3.6995, 1.2943, 1.0447      # ends of the run, half width of the window casing, underside of the window apron
        P = sc.pieces([(L, -W, Z, TOP), (-W, W, Z, A), (W, R, Z, TOP)], Z, 0.0780, pu=0.2033); sc.tiles(ctx, "tiles", P, root, 47 + seed)
        edge(ctx, root, (L - 0.0012, 0.9202), (L - 0.0012, 1.4224)); edge(ctx, root, (L, TOP + 0.0012), (-W, TOP + 0.0012)); edge(ctx, root, (W, TOP + 0.0012), (R - 0.010, TOP + 0.0012))
        bead(ctx, root, L, R - 0.010); C(L, -W, Z, TOP); C(-W, W, Z, A); C(W, R, Z, TOP)
    print(f"  tiles {wall}: {len(P)}, narrowest {min(p[1] - p[0] for p in P):.3f}, lowest {min(p[3] - p[2] for p in P):.3f}")
    return root
