"""Dining table in solid white oak for eight, 2.40 x 1.05 x 0.75 m: glued-up top with rounded corners, four stout turned legs, slim apron.
The long side runs along X."""
import math
import hl
from living_common import board_top, densify, join_at, turned
import lean
META = {"id": "dining_table", "size": [2.40, 1.05, 0.75], "room": "f1_dining"}
L, W, H, T = 2.40, 1.05, 0.75, 0.042

@lean.on
def build(ctx, seed=0):
    root = ctx.root("dining_table"); oak, end = ctx.mat("liv_oak"), ctx.mat("liv_oak_end"); lx, ly = L / 2 - 0.105, W / 2 - 0.105; P = []
    P.append(board_top("top", densify(hl.rounded_rect(L, W, 0.075, 10), 0.10), T, 8, oak, end, None, (0, 0, H), edge=0.0055, under=(0.014, 0.012), seed=seed + 3, grain="x"))
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        P.append(turned("leg", 0, [(0.003, 0.0455), (0.10, 0.0475), (0.40, 0.0520), (H - T + 0.0005, 0.0545)], oak, None, (x * lx, y * ly, 0), 48, seed=seed + 11 + i, rot=(0, 0, 40 * i), bev=0.005))
        P.append(hl.cyl("pad", 0.036, 0.003, (x * lx, y * ly, 0), ctx.mat("liv_felt"), None, 0.0006, 24))
    for s in (-1, 1):
        P.append(hl.box("apron_long", (2 * lx - 0.09, 0.022, 0.066), (0, s * (ly + 0.012), H - T - 0.0325), oak, None, 0.0025, 2, grain="x", seed=seed + 21 + s))
        P.append(hl.box("apron_short", (0.022, 2 * ly - 0.09, 0.066), (s * (lx + 0.012), 0, H - T - 0.0325), oak, None, 0.0025, 2, grain="y", seed=seed + 25 + s))
        P.append(hl.box("batten", (0.060, W - 0.26, 0.022), (s * 0.55, 0, H - T - 0.0105), oak, None, 0.003, 2, grain="y", seed=seed + 29 + s))
    # underneath, seen from a chair or the floor: at every leg a steel plate across the corner of the apron with its bolt and wing nut, the top on figure-eight washers, the brass mark of the maker
    st, br, zu = ctx.mat("liv_steel"), ctx.mat("liv_brass"), H - T
    for x in (-1, 1):
        for y in (-1, 1):
            a = math.degrees(math.atan2(y, x)); P.append(hl.box("corner_plate", (0.0030, 0.190, 0.052), (x * (lx - 0.068), y * (ly - 0.068), zu - 0.034), st, None, 0, rot=(0, 0, a)))
            P.append(hl.cyl("bolt", 0.0042, 0.056, (x * (lx - 0.0755), y * (ly - 0.0755), zu - 0.034), st, None, 0, 8, axis="x", rot=(0, 0, a))); P.append(hl.box("wing_nut", (0.007, 0.028, 0.011), (x * (lx - 0.0725), y * (ly - 0.0725), zu - 0.034), st, None, 0.0012, 1, rot=(0, 0, a)))
    for s in (-1, 1): P += [hl.cyl("washer", 0.0095, 0.0022, (x, s * (ly - 0.004), zu - 0.0024), st, None, 0, 12) for x in (-0.80, -0.27, 0.27, 0.80)]
    P.append(hl.cyl("mark", 0.019, 0.0014, (0.18, 0.12, zu - 0.0014), br, None, 0.0003, 24))
    join_at(P, "table_body", root)
    ctx.col(root, (L, W - 0.10, T), (0, 0, H - T / 2)); ctx.col(root, (L - 0.10, W, T), (0, 0, H - T / 2))
    for x in (-1, 1):
        for y in (-1, 1): ctx.col(root, (0.092, 0.092, H - T), (x * lx, y * ly, (H - T) / 2))
    for s in (-1, 1): ctx.col(root, (2 * lx, 0.022, 0.066), (0, s * (ly + 0.012), H - T - 0.0325)); ctx.col(root, (0.022, 2 * ly, 0.066), (s * (lx + 0.012), 0, H - T - 0.0325))
    return root
