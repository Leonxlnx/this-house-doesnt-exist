"""Long bell door chime over the entry bench: white cover with a fine moulding and a brass sound slot, below it three hanging brass tubes that swing a little when one touches them. Origin: wall plane, middle of the cover; front -Y."""
import hl, sys
if hl.ROOT + "/blender/assets/living" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/living")
from living_common import join_at
import lean
META = {"id": "g_door_chime", "size": [0.21, 0.07, 0.56], "room": "f1_foyer"}
W, D, H = 0.205, 0.062, 0.135; TUBES = ((-0.050, 0.300), (0.0, 0.350), (0.050, 0.250))

@lean.on
def build(ctx, seed=0):
    root = ctx.root("door_chime"); white, br, dark = ctx.mat("liv_painted_white"), ctx.mat("liv_brass"), ctx.mat("liv_black_wood"); P = [hl.box("cover", (W, D, H), (0, -D / 2, 0), white, None, 0.0030, 2)]
    for z, o in ((H / 2 - 0.004, 1), (-H / 2 + 0.004, -1)): P.append(hl.box("lip", (W + 0.012, D + 0.006, 0.009), (0, -(D + 0.006) / 2, z), white, None, 0.0032, 2)); P.append(hl.box("bead", (W + 0.004, D + 0.002, 0.004), (0, -(D + 0.002) / 2, z - o * 0.0062), white, None, 0.0014, 1))
    P.append(hl.extrude("plate", hl.rounded_rect(0.092, 0.050, 0.004, 3), 0.0016, (0, -D + 0.0002, 0.002), br, None, 0.0005, 1, plane="xz"))
    P += [hl.box("slot", (0.070, 0.0006, 0.0034), (0, -D - 0.0015, 0.002 + (i - 2) * 0.0084), dark, None, 0) for i in range(5)]; P += [hl.screw(ctx, "screw", 0.0018, (s * 0.0405, -D - 0.0014, 0.002), br) for s in (-1, 1)]
    P += [hl.box("bar", (0.150, 0.012, 0.004), (0, -0.034, -H / 2 - 0.0030), br, None, 0.0008, 1)]; join_at(P, "chime_cover", root); ctx.col(root, (W, D, H), (0, -D / 2, 0))
    for i, (x, L) in enumerate(TUBES):
        z = -H / 2 - 0.005; Q = [hl.lathe("tube", [(0.0078, -0.030), (0.0095, -0.030), (0.0095, -0.030 - L), (0.0078, -0.030 - L), (0.0078, -0.030)][::-1], mat=br, n=16), hl.lathe("cap", [(0, -0.0260), (0.0060, -0.0268), (0.0099, -0.0300), (0.0099, -0.0360), (0.0094, -0.0364)][::-1], mat=br, n=16)]
        Q += [hl.tube("cord", [(s * 0.0004, 0, 0.001), (s * 0.0030, 0, -0.0275)], 0.0006, mat=ctx.mat("liv_rope"), n=4) for s in (-1, 1)]; o = join_at(Q, f"tube_{i}", root, (x, -0.034, z)); ctx.col(o, (0.019, 0.019, L), (0, 0, -0.030 - L / 2))
        ctx.hs(o, {"joint": "hinge", "axis": "x", "min": -9, "max": 3, "name": "chime tube", "feel": "generic", "gravity": True, "mass": 0.3})
    return root
