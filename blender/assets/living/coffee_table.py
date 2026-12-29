"""Round coffee table in solid oak, 1.10 m across, 0.38 m high: glued-up top with a soft edge on two crossed plank frames with wedged through tenons."""
import math
import hl
from living_common import block, board_top, join_at
import lean
META = {"id": "coffee_table", "size": [1.10, 1.10, 0.38], "room": "f1_living"}
R, H, T = 0.55, 0.38, 0.042

def _frame(ctx, rot, z_rail, seed):
    """Two uprights and one stretcher; the stretcher goes through the uprights and shows its end grain."""
    oak, end = ctx.mat("liv_oak"), ctx.mat("liv_oak_end"); parts = []; L = 0.375; h = H - T; w, t = 0.150, 0.056
    for s in (-1, 1):
        q = lambda x, z: [(x - t / 2, -w / 2, z), (x + t / 2, -w / 2, z), (x + t / 2, w / 2, z), (x - t / 2, w / 2, z)]
        parts.append(block("upright", q(s * (L + 0.018), 0.002), q(s * L, h), oak, None, bev=0.0035, seed=seed + s))
    x = 2 * L + t + 0.050; parts.append(hl.box("stretcher", (x, 0.034, 0.105), (0, 0, z_rail), oak, None, 0.003, grain="x", seed=seed + 5))
    for s in (-1, 1):
        parts.append(hl.box("tenon", (0.004, 0.0335, 0.1045), (s * (x / 2 + 0.0004), 0, z_rail), end, None, 0.0018, seed=seed + 6 + s))
        for y in (-0.0085, 0.0085): parts.append(hl.box("wedge", (0.0016, 0.0030, 0.1035), (s * (x / 2 + 0.0024), y, z_rail), ctx.mat("liv_walnut"), None, 0.0004, grain="z", seed=seed + 9))
        parts.append(hl.box("felt", (0.045, w - 0.02, 0.002), (s * (L + 0.018), 0, 0.0011), ctx.mat("liv_felt"), None, 0.0004))
    return join_at(parts, "frame", rot=(0, 0, rot))

@lean.on
def build(ctx, seed=0):
    root = ctx.root("coffee_table"); oak, end = ctx.mat("liv_oak"), ctx.mat("liv_oak_end"); n = 8
    top = board_top("top", hl.circle(R, 128), T, 9, oak, end, None, (0, 0, H), edge=0.007, under=(0.022, 0.018), seed=seed + 21, by_board=True)
    o = join_at([top, _frame(ctx, 45, 0.170, seed + 1), _frame(ctx, -45, 0.170, seed + 31)], "table_body", root)
    for i in range(n // 2): ctx.col(root, (2 * R * math.cos(math.pi / n), 2 * R * math.sin(math.pi / n), T), (0, 0, H - T / 2), (0, 0, 180 * i / (n // 2)))
    for r in (45, -45): ctx.col(root, (0.86, 0.15, H - T), (0, 0, (H - T) / 2), (0, 0, r))
    return root
