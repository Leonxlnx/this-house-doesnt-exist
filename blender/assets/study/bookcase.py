"""Free-standing bookcase in oak, 1.10 x 0.30 x 1.92 m: solid sides on a plinth, five adjustable shelves on brass pins, frame-and-panel back, simple cap. Static. Front faces -Y, back at y = +0.15.
SHELVES = upper faces for the layout; clear width 1.056, clear depth 0.262 from y = -0.140 to +0.122."""
import hl
from study_common import B as _B, join_at
import lean
META = {"id": "bookcase", "size": [1.10, 0.30, 1.92], "room": "f1_study"}
W, D, H, T = 1.10, 0.300, 1.920, 0.022
SHELVES = [0.106, 0.460, 0.800, 1.120, 1.440, 1.715]

@lean.on
def build(ctx, seed=0):
    root = ctx.root("bookcase"); oak, br = ctx.mat("study_oak"), ctx.mat("study_brass_satin"); P = []; hw, hd = W / 2, D / 2
    def B(n, a, b, g, sd, bev=0.0022): _B(P, n, a, b, oak, bev, 3, g, sd)
    for s in (-1, 1): B("side", (s * hw - (T if s > 0 else 0), -hd + 0.004, 0), (s * hw + (T if s < 0 else 0), hd, H - 0.024), "z", 3 + s)
    B("cap", (-hw - 0.010, -hd - 0.008, H - 0.024), (hw + 0.010, hd, H), "x", 7, 0.0040); B("plinth", (-hw + T, -hd + 0.022, 0), (hw - T, -hd + 0.040, 0.084), "x", 8); B("cap_rail", (-hw + T, -hd + 0.010, H - 0.066), (hw - T, -hd + 0.028, H - 0.0245), "x", 9)
    for i, z in enumerate(SHELVES): B("shelf", (-hw + T + (0.0008 if i else 0), -hd + 0.010, z - 0.022), (hw - T - (0.0008 if i else 0), hd - 0.028, z), "x", 11 + i, 0.0026)
    for i in range(8): w = (W - 2 * T) / 8; B("back", (-hw + T + i * w + 0.0004, hd - 0.0270, 0.02), (-hw + T + (i + 1) * w - 0.0004, hd - 0.0170, H - 0.03), "z", 21 + i, 0.0014)
    for s in (-1, 1):
        for y in (-hd + 0.050, hd - 0.070):
            for z in SHELVES[1:]: P.append(hl.cyl("pin", 0.0030, 0.0095, (s * (hw - T) - (0.0095 if s > 0 else 0), y, z - 0.0252), br, None, 0.0005, 8, axis="x"))
            for z in SHELVES[1:]: P += [hl.cyl("hole", 0.0026, 0.0002, (s * (hw - T) - (0.0002 if s > 0 else 0), y, z - 0.0252 + k * 0.032), ctx.mat("study_felt_black"), None, 0, 8, axis="x") for k in (-2, -1, 1, 2)]
    join_at(P, "bookcase_body", root)
    for s in (-1, 1): ctx.col(root, (T, D, H - 0.024), (s * (hw - T / 2), 0, (H - 0.024) / 2))
    ctx.col(root, (W + 0.02, D, 0.024), (0, 0, H - 0.012)); ctx.col(root, (W, 0.027, H), (0, hd - 0.0135, H / 2)); ctx.col(root, (W, 0.05, 0.084), (0, -hd + 0.04, 0.042))
    for z in SHELVES: ctx.col(root, (W - 2 * T, D - 0.036, 0.022), (0, -0.008, z - 0.011))
    ctx.hs(root, {"name": "bookcase"}); return root
