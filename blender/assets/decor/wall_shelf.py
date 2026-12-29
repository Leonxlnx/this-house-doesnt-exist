"""Short oak shelf on two flat steel brackets, 0.56 x 0.145 m: "Nora's shelf" over the corner of her desk. Fixed to the wall. Origin: wall plane, middle of the board, TOP side at z = 0 (things stand on z = 0), front -Y.
w, d = width and depth of the board. IN(w, d) = free half width and the range of y for what stands on it."""
from decor_common import *
META = {"id": "wall_shelf", "size": [0.56, 0.145, 0.13], "room": "f2_guest"}
T = 0.020
def IN(w=0.56, d=0.145): return w / 2 - 0.006, (-d + 0.006, -0.004)

def build(ctx, seed=0, w=0.56, d=0.145):
    k = K(ctx, seed); root = ctx.root("wall_shelf"); oak, end, iron = k.m("oak_furniture"), k.m("cabinetry_oak_end"), k.m("liv_metal_black"); P = [board_top("plank", hl.rounded_rect(w, d - 0.002, 0.004, 2), T, 1, oak, end, None, (0, -0.002 - (d - 0.002) / 2, 0), edge=0.0020, seed=seed + 6, grain="x")]
    for s in (-1, 1):                                              # L of flat steel, 25 x 3 mm, a round brace; two screws in the wall, one of them a different one
        x = s * (w / 2 - 0.085); L = d - 0.026; P += [hl.box("up", (0.025, 0.003, 0.105), (x, -0.0015, -T - 0.0525), iron, None, 0.0006, 1), hl.box("out", (0.025, L, 0.003), (x, -L / 2, -T - 0.0015), iron, None, 0.0006, 1), hl.tube("brace", [(x, -0.0030, -T - 0.0800), (x, -L + 0.030, -T - 0.0040)], 0.0034, mat=iron, n=8)]
        P += [hl.screw(ctx, "screw", 0.0040, (x, -0.0030, -T - z), iron if (s, i) != (1, 1) else k.m("liv_brass"), axis="-y") for i, z in enumerate((0.024, 0.095))]
    join_at([bake(p) for p in P], "wall_shelf_body", root); k.cols(root, ((w, d - 0.002, T), (0, -0.002 - (d - 0.002) / 2, -T / 2)), *[((0.025, 0.030, 0.105), (s * (w / 2 - 0.085), -0.015, -T - 0.0525)) for s in (-1, 1)]); return root
