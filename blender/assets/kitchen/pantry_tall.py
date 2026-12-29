"""Pantry cupboard, 0.95 wide: tall double doors with three roll-out trays and two shelves behind them, small double doors on top.
Inner floors (z of the surface things stand on): trays 0.151, 0.456, 0.761 (roll out), shelves 1.068 and 1.438, upper compartment 1.849 and 2.198.
"""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, cabinetry_common as cc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "pantry_tall", "size": [0.95, 0.66, 2.52], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, w=0.95, color=cc.WHITE, label="pantry"):
    root = cc.tall(ctx, "pantry_tall", w, floors=(1.849,), shelves=(1.050, 1.420, 2.180), color=color); yf = cc.TF; L = cc.TALL_LINE
    # behaviour pantry_trays: trays and doors push each other. edge = tray edge to hinge line, rest = tray front behind the inside of the closed doors, door = thickness
    ctx.hs(root, {"behavior": "pantry_trays", "edge": 0.0455, "rest": 0.026, "door": cc.T})
    cc.bores(ctx, root, w, yf + 0.037, 0.26, [(1.08, 5), (1.43, 5), (2.19, 5)])
    tw = w - 2 * 0.052
    for i, z in enumerate((0.132, 0.437, 0.742)):
        for s in (-1, 1):                                 # spacer blocks that bring the slides past the hinges, and the fixed half of the slide
            hl.box("spacer", (0.021, 0.52, 0.055), (s * (w / 2 - cc.S - 0.0105), 0.0, z + 0.030), ctx.mat(cc.WOOD), root, 0.001, grain="y", seed=60 + i)
            hl.box("slide", (0.0035, 0.50, 0.040), (s * (w / 2 - cc.S - 0.0225), 0.0, z + 0.030), ctx.mat("k_zinc"), root, 0.0006)
        cc.rollout(ctx, f"tray{i}", tw - 0.012, (0, yf + 0.040 + 0.001, z), root, label=f"{label} tray {i + 1}", part=f"tray_{i + 1}")
    # the coffee nook on the left is shallower, its neighbour sees the outside of this wall (the run stands with rot 180)
    cc.doors2(ctx, root, "door", w, cc.KICK, L, yf, color, 1.10 - (cc.KICK + L) / 2, label, pull_len=0.32, bare=("left", "right"), deg={"right": 92}, parts=True)      # the fridge stands proud there
    cc.doors2(ctx, root, "top", w, L, cc.TALL_TOP, yf, color, "bottom", f"{label} top")
    return root
