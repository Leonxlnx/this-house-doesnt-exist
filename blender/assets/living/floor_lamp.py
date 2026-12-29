"""Floor lamp, 1.55 m: weighted round base, slim aged-brass stem, linen cone shade, turn switch at the socket, cloth cord. One prop (6.5 kg, low centre of mass).
Behaviour `lamp`: the knob (or a click on the lamp) switches its light group."""
import hl
from living_common import join_at, thin
from lamp_common import bulb, fitter, lights, shade
import lean
META = {"id": "floor_lamp", "size": [0.44, 0.44, 1.55], "room": "f1_living"}

@lean.on
def build(ctx, seed=0, group="f1_living_accent", watts=13):
    root = ctx.root("floor_lamp"); br, blk = ctx.mat("liv_brass"), ctx.mat("liv_plastic_black"); P = []; h = 1.55; r0, r1, sh = 0.215, 0.130, 0.250; z0 = h - 0.012 - sh; zs = z0 - 0.010
    P.append(hl.lathe("base", [(0, 0.003), (0.132, 0.003), (0.140, 0.006), (0.1415, 0.011), (0.1400, 0.0165), (0.134, 0.0195), (0.030, 0.0240), (0.0170, 0.0275), (0.0140, 0.036), (0.0115, 0.046), (0, 0.046)], mat=br, n=72))
    P.append(hl.tube("stem", [(0, 0, 0.040), (0, 0, 0.75), (0, 0, zs)], 0.0085, mat=br, n=24))
    for z in (0.62, 1.12): P.append(hl.lathe("ring", [(0.0085, z), (0.0110, z + 0.001), (0.0112, z + 0.009), (0.0085, z + 0.010)], mat=br, n=24))
    P.append(hl.lathe("socket", [(0, zs - 0.006), (0.0150, zs - 0.006), (0.0185, zs), (0.0190, zs + 0.004), (0.0190, zs + 0.036), (0.0172, zs + 0.040), (0.0172, zs + 0.060), (0.0150, zs + 0.062), (0, zs + 0.062)], mat=br, n=32))
    for s in (-1, 1): P.append(hl.tube("harp", [(s * 0.012, 0, zs + 0.004), (s * 0.050, 0, zs + 0.045), (s * 0.055, 0, zs + 0.125), (s * 0.030, 0, zs + 0.215), (0, 0, z0 + sh - 0.018)], 0.0016, mat=br, n=8, fillet=0.03))
    P += fitter(ctx, r1 - 0.0015, z0 + sh - 0.016, br, 0.011); P.append(hl.lathe("finial", [(0, z0 + sh - 0.017), (0.0065, z0 + sh - 0.016), (0.0050, z0 + sh - 0.008), (0.0085, z0 + sh - 0.001), (0.0092, z0 + sh + 0.006), (0.0060, z0 + sh + 0.012), (0, z0 + sh + 0.0135)], mat=br, n=24))
    P.append(hl.cyl("felt", 0.130, 0.003, (0, 0, 0), ctx.mat("liv_felt"), None, 0.0005, 48))
    pts = [(0.0, 0.128, 0.010), (0.004, 0.160, 0.0045), (0.030, 0.230, 0.0035), (0.085, 0.290, 0.0035), (0.10, 0.350, 0.0035)]; P.append(hl.tube("cord", hl.catmull(pts, 6), 0.0031, mat=ctx.mat("liv_yarn_ivory"), n=8))
    join_at(P, "lamp_body", root); s = shade(ctx, r0, r1, sh, z0, group, fabric="liv_shade_floor"); s.parent = root; bulb(ctx, zs + 0.058, group, root); lights(ctx, root, zs + 0.120, r0, group, watts)
    k = join_at([hl.cyl("k1", 0.0022, 0.016, (0, 0, 0), br, None, 0.0003, 10, axis="y"), hl.box("k2", (0.0125, 0.0085, 0.0045), (0, -0.0190, 0), blk, None, 0.0016, 3)], "lamp_switch", root, (0, -0.0180, zs + 0.020))
    ctx.hs(k, {"joint": "rotary", "axis": "y", "min": 0, "max": 90, "detents": [0, 90], "name": "lamp switch", "feel": "knob_click", "part": "switch"}); ctx.col(k, (0.016, 0.022, 0.012), (0, -0.013, 0))
    ctx.hs(root, {"prop": True, "mass": 6.5, "mat": "metal", "collider": "compound", "behavior": "lamp", "group": group, "name": "floor lamp", "cord": {"length": 3.0}})        # 10 ft cord: the outlet beside the north window is 2.9 m away
    ctx.col(root, (0.25, 0.25, 0.022), (0, 0, 0.0125)); ctx.col(root, (0.018, 0.018, z0 - 0.02), (0, 0, z0 / 2 + 0.01)); ctx.col(root, (0.30, 0.30, sh), (0, 0, z0 + sh / 2))
    return thin(root, 0.5, bulb=0.6, lamp_switch=1, shade=1)
