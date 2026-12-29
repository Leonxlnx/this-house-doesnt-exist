"""Pull-through knife sharpener (Edgeley), two slots. Origin middle of the footprint, long side to -Y, slots at the -X end: the knife is drawn towards -Y. 0.196 x 0.050 x 0.066.
Parts for behaviors/knife_sharpener.js: slot_1 (coarse), slot_2 (fine): empties at the bottom of the V.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "knife_sharpener", "size": [0.196, 0.050, 0.066], "room": "f1_kitchen"}
SLOT = (-0.0740, -0.0420); VZ, TOP = 0.0300, 0.0590       # middles of the slots, bottom of the V, top of the head

@lean.on
def build(ctx, seed=0):
    M = ctx.mat; root = ctx.root("knife_sharpener"); bk = "k_plastic_black"
    ac.soft_box(ctx, "sole", 0.192, 0.050, 0.0100, 0.012, 0.0016, bk, root, (0, 0, 0.0014), top=0.0030); rc.loft(ctx, "grip_pad", [(0.184, 0.042, 0.010, 0), (0.184, 0.042, 0.010, 0.0016)], "k_silicone_grey", root, cap0=True)
    h = ac.soft_box(ctx, "head", 0.0800, 0.0460, TOP - 0.0100, 0.010, 0.0010, "k_plastic_black_gloss", root, (-0.0560, 0, 0.0100), top=0.0060, taper=0.0080)
    for x in SLOT: hl.boolean(h, hl.extrude("v_cut", [(x - 0.0009, VZ), (x + 0.0009, VZ), (x + 0.0046, TOP - 0.0030), (x + 0.0080, TOP + 0.0060), (x - 0.0080, TOP + 0.0060), (x - 0.0046, TOP - 0.0030)], 0.0700, (0, 0.0350, 0), M("k_plastic_grey"), None, 0, plane="xz"), uv_grain="x")
    rc.tidy("v_cut")
    # what does the grinding: crossed carbide strips in slot 1, white ceramic rods in slot 2
    for i, (x, mat, w) in enumerate(zip(SLOT, ("k_steel", "k_porcelain"), (0.0040, 0.0034))):
        for s in (-1, 1): hl.box(f"stone_{i + 1}", (0.0016, w, 0.0230), (x + s * 0.0021, s * w * 0.55, VZ + 0.0130), M(mat), root, 0.0004, 1, rot=(0, s * 11, 0))
        ctx.fx(f"slot_{i + 1}", {"part": f"slot_{i + 1}"}, (x, 0, VZ + 0.0035), root)
    path = hl.fillet_path([(-0.0300, 0, 0.0480), (0.0560, 0, 0.0500), (0.0830, 0, 0.0380), (0.0860, 0, 0.0070)], 0.018, 6); n = len(path); hl.sweep("handle", path, hl.rounded_rect(0.0290, 0.0190, 0.0080, 4), mat=M(bk), parent=root, up=(0, 0, 1), scale=[1.0 - 0.10 * math.sin(math.pi * i / (n - 1)) for i in range(n)])
    hl.box("grip", (0.0520, 0.0200, 0.0024), (0.0180, 0, 0.0585), M("k_silicone_grey"), root, 0.0010, 2, rot=(0, -1.3, 0))
    # the front of the head leans back by 4 mm on 49 mm
    a = -math.degrees(math.atan2(0.0040, TOP - 0.0100)); yf = lambda z: -0.0230 + 0.0040 * (z - 0.0100) / (TOP - 0.0100) - 0.0004
    for i, x in enumerate(SLOT): ac.prints(ctx, "number", [(f"sharp_{i + 1}", 0, 0, 0, 0.90)], root, (x, yf(0.0200), 0.0200), (a, 0, 0))
    ac.prints(ctx, "brand", [("edgeley", 0, 0, 0, 0.72)], root, (0.0300, -0.0254, 0.0066))
    ctx.col(root, (0.1920, 0.0500, 0.0114), (0, 0, 0.0057)); ctx.col(root, (0.0780, 0.0430, 0.0190), (-0.0560, 0, 0.0205))
    for x, w in ((-0.0890, 0.0110), (-0.0580, 0.0180), (-0.0260, 0.0180)): ctx.col(root, (w, 0.0400, TOP - 0.0300), (x, 0, (TOP + 0.0300) / 2))
    ctx.col(root, (0.0880, 0.0260, 0.0190), (0.0260, 0, 0.0490)); ctx.col(root, (0.0190, 0.0260, 0.0380), (0.0840, 0, 0.0300))
    return kc.prop(ctx, root, 0.21, "plastic", "knife sharpener", "compound", behavior="knife_sharpener", friction=0.9)
