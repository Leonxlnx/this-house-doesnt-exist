"""Air switch for the garbage disposal: a push button in the deck next to the faucet. Flange 42 mm, button 26 mm, 5 mm proud, slightly hollow. Origin: on the deck."""
import sys, hl
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
META = {"id": "air_switch", "size": [0.042, 0.042, 0.009], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, mat="k_brass"):
    root = ctx.root("air_switch"); ctx.hs(root, {"behavior": "disposal_switch", "id": "disposal_switch", "target": "kitchen_sink", "name": "disposal"}); m, blk = ctx.mat(mat), ctx.mat("k_rubber_black")
    hl.lathe("ring", [(0.0200, 0.0004), (0.0208, 0.0006), (0.0210, 0.0011), (0.0210, 0.0022), (0.0206, 0.0028), (0.0197, 0.0030), (0.0141, 0.0030), (0.0137, 0.0028), (0.0136, 0.0024), (0.0136, -0.0100)], mat=m, parent=root, n=56); hl.lathe("gasket", [(0, 0), (0.0203, 0), (0.0203, 0.0005)], mat=blk, parent=root, n=40)
    hl.lathe("gap", [(0.0100, -0.0010), (0.0136, -0.0010)], mat=blk, parent=root, n=40)
    b = hl.lathe("switch", [(0.0131, -0.0100), (0.0131, 0.0042), (0.0129, 0.0047), (0.0123, 0.0050), (0.0112, 0.0048), (0.0080, 0.0045), (0.0040, 0.0043), (0, 0.0043)], (0, 0, 0.0030), m, root, 56)
    ctx.hs(b, {"part": "switch", "joint": "press", "axis": "-z", "depth": 0.0035, "name": "garbage disposal", "feel": "button"}); ctx.col(b, (0.026, 0.026, 0.010), (0, 0, 0)); ctx.col(root, (0.040, 0.040, 0.003), (0, 0, 0.0015))
    hl.cyl("stem", 0.0150, 0.050, (0, 0, -0.090), ctx.mat("k_plastic_black"), root, 0.001, 20); return root
