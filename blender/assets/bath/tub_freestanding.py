"""Freestanding soaking tub, white acrylic: full oval (superellipse 2.5), 24 mm rim with a flat top, one lounge end at 28 degrees (+X) and one steeper end, flat floor 1.0 x 0.37, centre drain, brass slot overflow on the long side.
Origin: middle of the footprint on the floor, long side along X, overflow (and filler) side +Y. 1.70 x 0.78 x 0.58, stands on a set back foot with a 2.6 mm shadow gap. Inner floor z 0.128, brim-full at z 0.424 (the overflow).
Behaviour: sink_basin (parts basin, drain, stopper). Seat: tub floor at the +X end, looking along -X."""
import os, sys, math, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import at, skin, sc, table, superoval
META = {"id": "tub_freestanding", "size": [1.70, 0.78, 0.58], "room": "f2_primary_bath"}
FLOOR, OVER = 0.1275, 0.424
RAD = math.radians

def build(ctx, seed=0, mat="k_brass", id="tub_primary"):
    root = ctx.root("tub_freestanding"); ctx.hs(root, {"behavior": "sink_basin", "name": "bathtub", "kind": "tub", "drain": 0.9, "id": id}); m = ctx.mat("bath_fixtures_acrylic"); N = 128; O = lambda q: at(q[0], superoval(q[1], q[2], q[3], N)); I = lambda q: at(q[0], superoval(q[2] - q[1], q[3], q[4], N, (q[1] + q[2]) / 2)); G = 0.0026
    circ = lambda r, z: at(z, [(r * math.cos(2 * math.pi * i / N), r * math.sin(2 * math.pi * i / N)) for i in range(N)])
    # outside: foot edge with a 5 mm radius, belly, up to the rim
    out = [(0.0100, 1.3920, 0.5860, 2.60), (0.060, 1.404, 0.594, 2.60), (0.130, 1.432, 0.612, 2.58), (0.220, 1.482, 0.643, 2.56), (0.320, 1.546, 0.683, 2.54), (0.420, 1.612, 0.725, 2.52), (0.500, 1.660, 0.755, 2.51), (0.548, 1.688, 0.7725, 2.50)]
    R = [O((G, 1.3400, 0.5340, 2.60)), O((G, 1.3790, 0.5730, 2.60)), O((G + 0.0007, 1.3850, 0.5790, 2.60)), O((G + 0.0025, 1.3892, 0.5832, 2.60))] + [O(q) for q in table(out, 2)]
    # rim: 7 mm radius outside, 10 mm of nearly flat top that sheds water inwards, 7 mm radius inside
    W, H, r = 0.0240, 0.5800, 0.0070; rim = lambda z, d: O((z, 1.700 - 2 * d, 0.780 - 2 * d, 2.50)); R += [rim(H - 0.0150, 0.0010)] + [rim(H - r + r * math.sin(RAD(a)), r - r * math.cos(RAD(a))) for a in (0, 22.5, 45, 67.5, 90)] + [rim(H - 0.0001, W / 2), rim(H - 0.0004, W - r)] + [rim(H - 0.0004 - r + r * math.cos(RAD(a)), W - r + r * math.sin(RAD(a))) for a in (22.5, 45, 67.5, 90)]
    ins = [(0.5600, -0.8230, 0.8210, 0.7270, 2.50), (0.5000, -0.8060, 0.7960, 0.6990, 2.50), (0.4200, -0.7830, 0.7560, 0.6640, 2.52), (0.3400, -0.7570, 0.7140, 0.6310, 2.55), (0.2700, -0.7290, 0.6760, 0.6000, 2.58), (0.2150, -0.7030, 0.6430, 0.5710, 2.62), (0.1750, -0.6760, 0.6100, 0.5380, 2.66), (0.1500, -0.6500, 0.5780, 0.5020, 2.70), (0.1380, -0.6280, 0.5500, 0.4650, 2.72), (0.1318, -0.6000, 0.5150, 0.4210, 2.74), (0.1298, -0.5700, 0.4800, 0.3750, 2.74), (0.1290, -0.4300, 0.3500, 0.2600, 2.60), (0.1282, -0.1900, 0.1700, 0.1350, 2.30)]
    R += [I(q) for q in table(ins, 2)] + [circ(0.0345, FLOOR), circ(0.0335, FLOOR - 0.012)]
    skin("tub", R, m, root, cap1=True, fn=bc.wave(0.00017, 0.110, 11 + seed)); F = lambda z, d: at(z, superoval(1.3780 - 2 * d, 0.5720 - 2 * d, 2.60, N)); skin("foot", [F(0.0, 0.016), F(0.0060, 0.016)], ctx.mat("k_rubber_black"), root, cap0=True)
    # slot overflow: 60 x 11 mm dark opening in a 2 mm brass frame that stands 2.5 mm proud, lies on the sloping wall
    zo = 0.4340; yo = (0.6640 + (zo - 0.4200) / 0.0800 * (0.6990 - 0.6640)) / 2; e = hl.empty("over", (0, yo, zo), root, (-12.3, 0, 0)); S = lambda y, d: [(x, y, z) for x, z in sc.rrect(-0.0320 + d, 0.0320 - d, -0.0075 + d, 0.0075 - d, 0.0072 - d, 7, 6, 1)]
    skin("overflow", [S(0.0030, 0.0), S(-0.0018, 0.0), S(-0.0024, 0.0004), S(-0.0026, 0.0009), S(-0.0025, 0.0014), S(-0.0021, 0.0019), S(-0.0012, 0.0020), S(0.0030, 0.0020)], ctx.mat(mat), e, cap0=False, cap1=False)
    skin("overflow_gap", [S(-0.0004, 0.0016), S(-0.0005, 0.0040)], ctx.mat("bath_fixtures_shadow"), e, cap1=True)
    bc.popup(ctx, "popup", (0, 0, FLOOR + 0.0006), mat, root, 0.0350, lift=0.013)
    ctx.fx("basin", {"part": "basin", "fx": "basin", "shape": [1.45, 0.60], "max": round(OVER - FLOOR, 3), "basin": {"type": "ellipse", "size": [1.555, 0.670], "depth": 0.310, "corner": 0.2, "taper": 0.78, "center": [-0.012, 0]}}, (0, 0, FLOOR), root)
    ctx.fx("seat_1", {"seat": True, "eye": 0.70, "name": "tub"}, (0.40, 0, FLOOR + 0.004), root, (0, 0, -90))
    ctx.col(root, (1.20, 0.44, 0.030), (0, 0, 0.115)); bc.wall_ring(ctx, root, superoval(1.330, 0.545, 2.6, 48), 0.0, 0.30, 0.075, 4); bc.wall_ring(ctx, root, superoval(1.610, 0.715, 2.5, 48), 0.30, 0.578, 0.055, 4); ctx.col(root, (0.060, 0.42, 0.44), (0.742, 0, 0.346), rot=(0, 28, 0))
    return root
