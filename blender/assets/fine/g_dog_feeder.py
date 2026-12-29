"""Raised feeder for the dog: one oak board on two solid oak sides with a rail, two steel bowls that hang in it by their rims, water in one, the other washed and empty.
0.52 wide, 0.28 deep, 0.17 high. Origin on the floor, middle; front -Y, back to the wall."""
import math, sys
import hl
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import join_at, thin
META = {"id": "g_dog_feeder", "size": [0.52, 0.28, 0.175], "room": "f1_dining"}
W, D, H, T = 0.520, 0.280, 0.165, 0.021; HOLE = 0.0905; PITCH = 0.122          # board thickness, radius of the holes, their middles left and right of the centre

def _bowl(x, m):
    """Spun steel: flat bottom, steep side, a rolled rim that lies on the board. Closed outside and inside."""
    z = H; r = HOLE - 0.0020
    prof = [(0, z - 0.0585), (0.058, z - 0.0585), (0.066, z - 0.0565), (0.071, z - 0.0500), (r - 0.0035, z - 0.0060), (r - 0.0020, z + 0.0004), (0.0975, z + 0.0004), (0.0992, z + 0.0016), (0.0990, z + 0.0034), (0.0972, z + 0.0044), (r + 0.0010, z + 0.0046), (r - 0.0020, z + 0.0036), (r - 0.0046, z - 0.0010), (0.0690, z - 0.0480), (0.0640, z - 0.0545), (0.0570, z - 0.0565), (0, z - 0.0565)]
    return hl.lathe("bowl", prof, (x, 0.0, 0), m, None, 32)

def build(ctx, seed=0):
    root = ctx.root("g_dog_feeder"); oak = ctx.mat("liv_oak"); steel = ctx.mat("k_steel_brushed")
    P = [hl.extrude("board", hl.rounded_rect(W, D, 0.012, 5), T, (0, 0, H - T), oak, None, 0.0035, 3, holes=[[(x + px, py) for px, py in hl.circle(HOLE, 32)] for x in (-PITCH, PITCH)], grain="x", seed=seed + 1)]
    for s in (-1, 1): P.append(hl.box("side", (0.022, D - 0.036, H - T - 0.0032), (s * (W / 2 - 0.045), 0, (H - T + 0.0032) / 2), oak, None, 0.0030, 2, grain="y", seed=seed + 4 + s)); P += [hl.cyl("pad", 0.0085, 0.0034, (s * (W / 2 - 0.045), y, 0), ctx.mat("liv_felt"), None, 0.0005, 12) for y in (-0.095, 0.095)]
    P.append(hl.box("rail", (W - 0.112, 0.018, 0.052), (0, D / 2 - 0.040, H - T - 0.026), oak, None, 0.0025, 2, grain="x", seed=seed + 9))
    P += [_bowl(-PITCH, steel), _bowl(PITCH, steel), hl.cyl("water", 0.0772, 0.0010, (-PITCH, 0, H - 0.0265), ctx.mat("k_water"), None, 0, 28)]
    join_at(P, "g_dog_feeder_body", root); ctx.hs(root, {"prop": True, "mass": 3.4, "mat": "wood", "collider": "compound", "name": "dog feeder"})
    ctx.col(root, (W, D, 0.024), (0, 0, H - 0.012))
    for s in (-1, 1): ctx.col(root, (0.024, D - 0.036, H - T), (s * (W / 2 - 0.045), 0, (H - T) / 2))
    return root
