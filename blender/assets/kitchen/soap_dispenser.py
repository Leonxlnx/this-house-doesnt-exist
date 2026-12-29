"""Deck-mounted soap dispenser in satin brass with its bottle under the stone. Origin: on the deck, spout towards -Y (reach 0.106)."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "soap_dispenser", "size": [0.048, 0.13, 0.074], "room": "f1_kitchen"}

@lean.on
def build(ctx, seed=0, mat="k_brass"):
    root = ctx.root("soap_dispenser"); ctx.hs(root, {"behavior": "soap_pump", "id": "kitchen_soap", "name": "soap dispenser"}); m, blk = ctx.mat(mat), ctx.mat("k_rubber_black")
    hl.lathe("gasket", [(0, 0), (0.0228, 0), (0.0228, 0.0008), (0.0215, 0.0010)], mat=blk, parent=root, n=40)
    # flange 47 mm wide and 4.4 mm high, slim neck, guide bushing that leaves 0.4 mm around the stem
    hl.lathe("collar", [(0.0215, 0.0009), (0.0231, 0.0011), (0.0235, 0.0016), (0.0235, 0.0032), (0.0231, 0.0040), (0.0221, 0.0044), (0.0136, 0.0045), (0.0132, 0.0049), (0.0130, 0.0058), (0.0130, 0.0286), (0.0126, 0.0298), (0.0116, 0.0304), (0.0084, 0.0305), (0.0081, 0.0308), (0.0079, 0.0312), (0.0072, 0.0312), (0.0070, 0.0308), (0.0070, 0.0200)], mat=m, parent=root, n=52)
    hl.lathe("gap", [(0.0060, 0.0300), (0.0071, 0.0300)], mat=blk, parent=root, n=32)
    p = hl.lathe("pump", [(0.0066, -0.0260), (0.0066, 0.0118), (0.0072, 0.0123), (0.0108, 0.0126), (0.0121, 0.0132), (0.0125, 0.0146), (0.0125, 0.0276), (0.0121, 0.0290), (0.0108, 0.0297), (0.0070, 0.0300), (0, 0.0301)], (0, 0, 0.0400), m, root, 48)
    # nozzle: nearly straight, 11 mm at the head and 8 mm at the tip, one bend of 30 mm radius, bored outlet of 4 mm
    zc, r, a1, y1 = 0.0216, 0.0300, 72, -0.0720; S = [(0, -0.0060 + (y1 + 0.0060) * i / 6, zc + 0.0024 * i / 6) for i in range(6)]; A0 = 2.0; c = (y1, zc + 0.0024 - r)
    B = [(0, c[0] - r * math.sin(math.radians(A0 * 0 + a1 * i / 12)), c[1] + r * math.cos(math.radians(a1 * i / 12))) for i in range(13)]; path = S + B; k = len(path) - 1
    n = hl.tube("pump", path, 0.0055, mat=m, parent=p, n=24, scale=[1 - 0.27 * (i / k) ** 1.1 for i in range(k + 1)]); tip = B[-1]
    e = hl.lathe("pump", [(0.0040, 0.0030), (0.0040, 0.0004), (0.0037, 0.0000), (0.0026, -0.0001), (0.0021, 0.0002), (0.0020, 0.0008), (0.0020, 0.0024)], (0, 0, 0), m, p, 28); e.location = (0, tip[1] - 0.0012 * math.cos(math.radians(a1)), tip[2] - 0.0012 * math.sin(math.radians(a1))); e.rotation_euler = (math.radians(-(90 - a1)), 0, 0)
    q = hl.cyl("pump", 0.0020, 0.0004, (0, 0, 0.0010), blk, e, 0, 20); hl.update(); hl.join([p, n, e, q], "pump")
    ctx.hs(p, {"part": "pump", "joint": "press", "axis": "-z", "depth": 0.0100, "name": "soap", "feel": "button"}); ctx.col(p, (0.026, 0.026, 0.020), (0, 0, 0.021)); ctx.col(p, (0.011, 0.090, 0.012), (0, -0.056, 0.022))
    ctx.fx("outlet", {"part": "outlet", "fx": "soap_outlet", "radius": 0.0022}, (0, tip[1] - 0.0014 * math.cos(math.radians(a1)), tip[2] - 0.0020), p)
    pl = ctx.mat("surfaces_pvc")
    hl.join([hl.lathe("bottle", [(0, -0.260), (0.030, -0.260), (0.0335, -0.257), (0.0345, -0.252), (0.0345, -0.105), (0.0325, -0.094), (0.0200, -0.080), (0.0170, -0.076), (0.0170, -0.040)], mat=pl, parent=root, n=32),
             hl.lathe("bottle", [(0.0120, -0.0600), (0.0225, -0.0600), (0.0235, -0.0585), (0.0235, -0.0425), (0.0225, -0.0405), (0.0120, -0.0405)], mat=ctx.mat("k_plastic_black"), parent=root, n=12)], "bottle")
    ctx.col(root, (0.030, 0.030, 0.030), (0, 0, 0.0155)); return root
