"""Stoneware crock (made by the potter of the family) with too many tools in it. A set: the crock and every tool are loose things of their own.
All tools lean the same way round, like straws in a cup (straight lines of one hyperboloid), so none runs through another: a tool stands on the floor at angle a - turn / 2 and leans on the rim at a + turn / 2.
params: tools = list of kinds (cookware_tools_common.KINDS), default the ones of the range counter."""
import hl
import cookware_common as cw, cookware_sizes_common as S, cookware_tools_common as ct
META = {"id": "utensil_crock", "size": [0.19, 0.19, 0.34], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
TOOLS = ("old_spoon", "ladle", "wood_spatula", "nylon_turner", "silicone_spatula", "whisk", "olive_spoon", "tongs", "paint_brush")
TURN = 64.0                                                         # degrees between the foot and the rim contact
ANGLES = (0.0, 39.8, 277.7, 75.3, 154.9, 311.8, 190.1, 117.4, 232.3)  # of the nine tools above: cook/tools_b/cookware_check.py crock searched them, smallest gap between two of their colliders 3.7 mm

def build(ctx, seed=0, tools=None, glaze="k_stoneware", crock=True):
    k = cw.Kit(ctx, seed); root = ctx.root("utensil_crock"); C = S.CROCK; tools = tools or TOOLS; n = len(tools)
    if crock:
        e = hl.empty("crock", (0, 0, 0), root); b = 0.0045
        w = C["ri"] - 0.0620; prof = [(0, 0.0012), (0.040, 0.0012), (0.046, 0), (0.058, 0), (0.0618, 0.0012), (0.0655, 0.0060), (0.0672, 0.0200), (0.0676, 0.0600), (0.0672, 0.1300), (0.0662, 0.1480), (0.0672, 0.1540), (C["ro"], 0.1615), (C["ro"], 0.1650), (0.0668, 0.1674), (0.0648, C["h"]), (0.0628, 0.1674), (0.0620, 0.1645), (0.0616, 0.1300), (0.0620, 0.0600), (0.0612, 0.0160), (0.0580, 0.0100), (0.0500, C["floor"]), (0, C["floor"])]; prof = [(r + w if r > 0.030 and z not in (C["ro"],) and r != C["ro"] else r, z) for r, z in prof]
        o = hl.lathe("body", prof, mat=ctx.mat(glaze), n=60); raw = ctx.mat("k_stoneware_raw"); o.data.materials.append(raw); idx = (np.arange(len(o.data.polygons)) // 60 < 5).astype(np.int32); o.data.polygons.foreach_set("material_index", idx); o.data.update()                          # the foot is bare clay
        cw.bend(o, lambda P: P * np.stack([1 + 0.0050 * np.sin(2 * np.arctan2(P[:, 1], P[:, 0]) + 0.7) * np.clip(P[:, 2] / 0.12, 0, 1), 1 + 0.0050 * np.sin(2 * np.arctan2(P[:, 1], P[:, 0]) + 0.7) * np.clip(P[:, 2] / 0.12, 0, 1), np.ones(len(P))], 1))      # thrown by hand: not quite round
        o = k.body(e, [o], "crock"); o.location = (0, 0, G); sh = ([(0, 0), (0.058 + w, 0), (0.0672 + w, 0.012), (0.0676 + w, 0.08), (C["ro"], C["h"])], [(0.0628 + w, 0.1674), (0.0616 + w, 0.13), (0.060 + w, 0.012), (0.0, C["floor"])]); k.cols_round(e, sh, 14, 0.0052, tiers=(0.07, 1.0)); k.done(e, 0.94, "ceramic", "utensil crock", "compound", breakable=True, com=[0, 0, 0.066])
    da = 360 / n
    for i, kind in enumerate(tools):
        P, d = ct.make(k, kind); a = ANGLES[i] if tuple(tools) == TOOLS else i * da + k.r.uniform(-0.08, 0.08) * da; A, X = S.lean(d, a, TURN, C["floor"] + G); M = cw.Matrix.Translation(A) @ cw.Matrix([list(c) for c in X.T]).to_4x4(); e = hl.empty(f"tool_{i + 1}", (0, 0, 0), root); e.matrix_basis = M; k.body(e, P, kind)
        for size, at, *_ in d["cols"]: ctx.col(e, size, at)
        v = [b[0] * b[1] * b[2] for b, *_ in d["cols"]]; z = min(0.142, sum(q * c[1][2] for q, c in zip(v, d["cols"])) / sum(v)); k.done(e, d["mass"], d["mat"], d["name"], "compound", com=[0, 0, round(z, 4)])      # below the rim contact (0.168 from the foot), else it tips out
    return root
