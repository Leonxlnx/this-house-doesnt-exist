"""Fitted closet joinery in white lacquer with brass rods, shelves and working drawers. run: west (hanging, one tower), drawers (chest under the window with an oak top), bags (open shelves), shoes (slanted shelves).
Origin: wall plane, left end (seen from the front), floor; the front faces -Y. Numbers for the layout: RUNS, rods(run), shelves(run), drawer_floors(run): all in the frame of the unit."""
import math
import hl
from mathutils import Matrix
from garment_kit import ROD_R, join_at
from bed_common import board_top
from nightstand import drawer
META = {"id": "closet_case", "size": [3.04, 0.58, 2.34], "room": "f2_closet"}
T, H, KICK = 0.019, 2.34, 0.070
# depth, height, sections: (inner width, kind, numbers). hang: rod heights, shelves above; tower: shelf heights (upper faces) and drawer heights from below
RUNS = {"west": (0.56, H, [(0.955, "hang", {"rods": (0.985, 1.985), "shelves": (2.085,)}), (0.560, "tower", {"drawers": (0.215, 0.215, 0.180), "shelves": (0.985, 1.255, 1.525, 1.795, 2.085)}), (0.760, "hang", {"rods": (1.985,), "shelves": (2.085, 0.340)}), (0.670, "hang", {"rods": (0.985, 1.985), "shelves": (2.085,)})]),
        "drawers": (0.50, 0.925, [(0.575, "tower", {"drawers": (0.250, 0.225, 0.150, 0.130), "shelves": ()}), (0.575, "tower", {"drawers": (0.250, 0.225, 0.150, 0.130), "shelves": ()})]),
        "bags": (0.40, H, [(0.905, "tower", {"drawers": (), "shelves": (0.420, 0.780, 1.140, 1.500, 1.850)})]),
        "shoes": (0.34, H, [(0.640, "shoes", {"shelves": (0.300, 0.520, 0.740, 0.960, 1.180, 1.400), "flat": (1.660, 1.960)}), (0.640, "shoes", {"shelves": (0.300, 0.520, 0.740, 0.960, 1.180, 1.400), "flat": (1.660, 1.960)})])}
SLANT = 14.0                                    # degrees of the shoe shelves, front edge low
def width(run): return sum(s[0] for s in RUNS[run][2]) + T * (len(RUNS[run][2]) + 1)
def _sections(run):
    x = T
    for w, kind, k in RUNS[run][2]: yield x, w, kind, k; x += w + T
def rods(run):
    """(x0, x1, y, z) of every rod axis."""
    return [(x, x + w, -RUNS[run][0] * 0.5 - 0.010, z) for x, w, kind, k in _sections(run) if kind == "hang" for z in k["rods"]]
def shelves(run):
    """(section, x0, x1, z of the upper face) of every flat shelf, the case floor first."""
    return [(i, x, x + w, z) for i, (x, w, kind, k) in enumerate(_sections(run)) for z in ((KICK + T,) if not k.get("drawers") else ()) + tuple(k["shelves"] if kind != "shoes" else k["flat"])]
def _stack(k): z, out = KICK + T + 0.0025, []; return [(out.append((z + sum(k[:i]) + i * 0.0055, h)) or out[-1]) for i, h in enumerate(k)]
def drawer_floors(run): return [(i, j, x + w / 2, z + 0.014 + 0.014, w - 0.060, RUNS[run][0] - 0.09) for i, (x, w, kind, k) in enumerate(_sections(run)) for j, (z, h) in enumerate(_stack(k.get("drawers", ())))]

def build(ctx, seed=0, run="west"):
    root = ctx.root("closet_case"); D, Hh, S = RUNS[run]; W = width(run); m, br, box = ctx.mat("cabinet_white"), ctx.mat("metal_brass_aged"), ctx.mat("oak_cabinet"); P, R = [], []; top = Hh - (0.026 if run == "drawers" else 0)
    def slab(size, at, bev=0.0012, col=True, **k): P.append(hl.box("p", size, at, m, None, bev, 2, seed=len(P), **k)); (ctx.col(root, size, at) if col else None)
    X = [0.0] + [x + w for x, w, _, _ in _sections(run)]
    for x in X: slab((T, D, top), (x + T / 2, -D / 2, top / 2))
    P.append(hl.box("back", (W - 0.004, 0.006, top - KICK), (W / 2, -0.004, (top + KICK) / 2), m, None, 0)); ctx.col(root, (W, 0.008, top - KICK), (W / 2, -0.004, (top + KICK) / 2))
    for x, w, kind, k in _sections(run):
        c = x + w / 2; slab((w - 0.0004, D - 0.006, T), (c, -D / 2 - 0.0, KICK + T / 2)); P.append(hl.box("kick", (w, 0.016, KICK), (c, -D + 0.060, KICK / 2), m, None, 0.0008, 1)); slab((w - 0.0004, D - 0.004, T), (c, -D / 2, top - T / 2))
        if kind != "shoes":
            for z in k["shelves"]: slab((w - 0.0004, D - (0.016 if kind == "hang" else 0.010), T), (c, -D / 2 + 0.002, z - T / 2)); P += [hl.cyl("pin", 0.0025, 0.007, (x + 0.0004 if s < 0 else x + w - 0.0074, -D * q, z - T - 0.0026), ctx.mat("chrome"), None, 0, 8, axis="x") for s in (-1, 1) for q in (0.18, 0.84)]
        else:
            a = math.radians(SLANT)
            for z in k["flat"]: slab((w - 0.0004, D - 0.010, T), (c, -D / 2 + 0.002, z - T / 2))
            for z in k["shelves"]:
                L = D * 0.96; o = hl.box("slant", (w - 0.0006, L, T * 0.9), (0, 0, -T * 0.45), m, None, 0.0012, 2, seed=len(P)); o.data.transform(Matrix.Translation((c, -D / 2, z)) @ Matrix.Rotation(a, 4, "X")); P.append(o); ctx.col(root, (w, L, T * 0.9), (c, -D / 2 + T * 0.45 * math.sin(a), z - T * 0.45 * math.cos(a)), (SLANT, 0, 0))
                y, zz = -D / 2 - math.cos(a) * L * 0.47, z - math.sin(a) * L * 0.47; R.append(hl.cyl("fence", 0.0032, w - 0.030, (x + 0.015, y, zz + 0.022), br, None, 0.0004, 12, axis="x")); R += [hl.cyl("post", 0.0026, 0.024, (x + 0.03 + q * (w - 0.06), y, zz - 0.003), br, None, 0, 10) for q in (0, 0.5, 1)]; ctx.col(root, (w - 0.03, 0.006, 0.026), (c, y, zz + 0.013))
        if kind == "hang":
            for z in k["rods"]:
                y = -D * 0.5 - 0.010; R.append(hl.cyl("rod", ROD_R, w - 0.002, (x + 0.001, y, z), br, None, 0, 28, axis="x")); ctx.col(root, (w, 0.022, 0.022), (c, y, z))
                for s in (0, 1): R.append(hl.lathe("cup", [(0, 0), (0.028, 0), (0.028, 0.003), (0.0215, 0.005), (0.0200, 0.012), (ROD_R + 0.0004, 0.012)], (0, 0, 0), br, None, 32, axis="x")); R[-1].data.transform(Matrix.Translation((x if s == 0 else x + w, y, z)) @ (Matrix.Rotation(math.pi if s else 0, 4, "Z")))
        for j, (z, h) in enumerate(_stack(k.get("drawers", ()))): drawer(ctx, root, f"{run}_drawer_{int(x * 100)}_{j}", w - 0.005, h, D - 0.030, (c, -D + 0.0015, z + h / 2), m, box, 60 + j, 0.36 if D > 0.45 else 0.28, ctx.mat("cabinetry_oak_end"), knobs=(-w * 0.24, w * 0.24), label="drawer", box_h=h - 0.05)
        if k.get("drawers") and k["shelves"]: z = k["shelves"][0]
    if run == "drawers": P.append(board_top("top", [(p[0], p[1]) for p in hl.rounded_rect(W + 0.024, D + 0.016, 0.004, 3)], 0.026, 4, ctx.mat("oak_furniture"), ctx.mat("cabinetry_oak_end"), None, (W / 2, -D / 2 - 0.006, Hh), edge=0.003, seed=5, grain="x")); ctx.col(root, (W + 0.024, D + 0.016, 0.026), (W / 2, -D / 2 - 0.006, Hh - 0.013))
    join_at(P, "case", root); (join_at(R, "case_brass", root) if R else None); return root

