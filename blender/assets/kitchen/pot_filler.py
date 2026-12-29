"""Pot filler over the range: brass, wall flange on the tile, a valve with a lever, two arms that fold against the wall and swing out over the burners, an aerator at the end.
Origin: wall plane behind the tile (tile face 9.7 mm in front of it), height of the wall valve; front -Y. Folded it reaches from x -0.155 to 0.165 and 0.095 from the wall; the outlet hangs 0.142 below the origin.
Joints: lever (0 = shut), first arm (0..110 degrees away from the wall), second arm (0..178 against the first). Works through the behaviour faucet."""
import sys, math, hl
from mathutils import Matrix
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import surfaces_common as sc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "pot_filler", "size": [0.33, 0.10, 0.20], "room": "f1_kitchen"}
FX, OUT, L1, L2, R = 0.135, -0.066, 0.270, 0.248, 0.0092          # middle of the flange, distance of the upright axis from the wall, arms, tube

def knuckle(m, z0, z1, r=0.0155):
    """Upright swivel body between z0 and z1 with a fine groove near both ends."""
    return hl.lathe("knuckle", [(0, z0), (r - 0.0016, z0), (r - 0.0004, z0 + 0.0005), (r, z0 + 0.0016), (r, z0 + 0.0042), (r - 0.0007, z0 + 0.0046), (r - 0.0007, z0 + 0.0052), (r, z0 + 0.0056), (r, z1 - 0.0056), (r - 0.0007, z1 - 0.0052), (r - 0.0007, z1 - 0.0046), (r, z1 - 0.0042), (r, z1 - 0.0016), (r - 0.0004, z1 - 0.0005), (r - 0.0016, z1), (0, z1)], (0, 0, 0), m, None, 40)

@lean.on
def build(ctx, seed=0, mat="k_brass"):
    root = ctx.root("pot_filler"); ctx.hs(root, {"behavior": "faucet", "kind": "kitchen", "cold": True, "id": "pot_filler", "name": "pot filler"}); m, blk = ctx.mat(mat), ctx.mat("k_rubber_black"); F = sc.FACE; W = lambda prof, n=48, mm=None: hl.lathe("wall", prof, (FX, 0, 0), mm or m, None, n, rot=(90, 0, 0))
    # flange on a thin gasket, stub, the fixed valve body on it
    P = [W([(0.0300, F - 0.0008), (0.0318, F - 0.0004), (0.0320, F + 0.0012), (0.0320, F + 0.0052), (0.0314, F + 0.0064), (0.0300, F + 0.0070), (0.0165, F + 0.0078), (0.0140, F + 0.0092), (0.0128, F + 0.0120), (0.0126, F + 0.0180), (0.0126, -OUT - 0.010)]),
         W([(0.0136, -OUT - 0.0225), (0.0146, -OUT - 0.0215), (0.0146, -OUT - 0.0160), (0.0136, -OUT - 0.0150)], 40)]
    b = knuckle(m, -0.0200, 0.0220, 0.0172); b.data.transform(Matrix.Translation((FX, OUT, 0))); P.append(b); body = hl.join(P, "body"); body.parent = root; sc.aged(ctx, body)
    hl.lathe("gasket", [(0.0126, F - 0.0006), (0.0326, F - 0.0006), (0.0326, F + 0.0004), (0.0310, F + 0.0006)], (FX, 0, 0), blk, root, 40, rot=(90, 0, 0))
    # lever on top: hub, bar towards the room side of the valve, small red and blue are missing: there is only cold water here
    h = [hl.lathe("lever", [(0.0120, 0.0002), (0.0142, 0.0004), (0.0148, 0.0014), (0.0148, 0.0100), (0.0140, 0.0116), (0.0110, 0.0124), (0, 0.0128)], (0, 0, 0), m, None, 40),
         hl.lathe("lever", [(0.0052, 0.0130), (0.0052, 0.0165), (0.0044, 0.0178), (0.0040, 0.0190), (0.0039, 0.0300), (0.0045, 0.0660), (0.0047, 0.0720), (0.0044, 0.0736), (0.0030, 0.0746), (0, 0.0748)], (0, 0, 0.0062), m, None, 24, rot=(0, 90, 0))]
    lv = hl.join(h, "lever"); lv.parent = root; lv.location = (FX, OUT, 0.0226); ctx.hs(lv, {"part": "lever", "joint": "rotary", "axis": "-z", "min": 0, "max": 90, "name": "pot filler", "feel": "faucet_lever"}); ctx.col(lv, (0.092, 0.018, 0.018), (0.030, 0, 0.0070))
    # first arm: swivel under the valve, tube, end knuckle
    a = [knuckle(m, -0.0140, 0.0140, 0.0160), hl.tube("arm", [(-0.010, 0, 0), (-L1 * 0.5, 0, 0), (-L1 + 0.008, 0, 0)], R, mat=m, n=24), hl.lathe("arm", [(0.0102, 0), (0.0116, 0.0010), (0.0116, 0.0052), (0.0102, 0.0062)], (-0.0150, 0, 0), m, None, 28, rot=(0, -90, 0)), hl.lathe("arm", [(0.0102, 0), (0.0116, 0.0010), (0.0116, 0.0052), (0.0102, 0.0062)], (-L1 + 0.0212, 0, 0), m, None, 28, rot=(0, -90, 0))]
    e = knuckle(m, -0.0140, 0.0150, 0.0160); e.data.transform(Matrix.Translation((-L1, 0, 0))); a.append(e); a.append(hl.lathe("arm", [(0.0118, 0.0148), (0.0118, 0.0165), (0.0104, 0.0186), (0.0060, 0.0200), (0, 0.0204)], (-L1, 0, 0), m, None, 32))
    A = hl.join(a, "arm"); A.parent = root; A.location = (FX, OUT, -0.0352); sc.aged(ctx, A); ctx.hs(A, {"part": "arm", "joint": "rotary", "axis": "z", "min": 0, "max": 110, "name": "pot filler arm", "feel": "knob"}); ctx.col(A, (L1, 0.020, 0.020), (-L1 / 2, 0, 0)); ctx.col(A, (0.032, 0.032, 0.034), (-L1, 0, 0.002))
    for p, z in ((root, -0.0206), (A, -0.0146)): hl.cyl("seam", 0.0140, 0.0014, (FX, OUT, z - 0.0007) if p is root else (-L1, 0, z - 0.0007), blk, p, 0, 28)
    # second arm: folded back below the first; elbow, collar, aerator
    z2 = -0.0300; q = [knuckle(m, -0.0140, 0.0140, 0.0160), hl.tube("spout", hl.fillet_path([(0.010, 0, 0), (L2, 0, 0), (L2, 0, -0.0560)], 0.030, 9), R, mat=m, n=24), hl.lathe("spout", [(0.0102, 0), (0.0116, 0.0010), (0.0116, 0.0052), (0.0102, 0.0062)], (0.0150, 0, 0), m, None, 28, rot=(0, 90, 0)),
       hl.lathe("spout", [(0.0094, -0.0450), (0.0120, -0.0456), (0.0126, -0.0466), (0.0126, -0.0560), (0.0118, -0.0572), (0.0118, -0.0590), (0.0132, -0.0596), (0.0134, -0.0606), (0.0134, -0.0730), (0.0126, -0.0744), (0.0106, -0.0746), (0.0104, -0.0720)], (L2, 0, 0), m, None, 40)]
    S = hl.join(q, "spout"); S.parent = A; S.location = (-L1, 0, z2); sc.aged(ctx, S); ctx.hs(S, {"part": "spout", "joint": "rotary", "axis": "-z", "min": 0, "max": 178, "name": "pot filler arm", "feel": "knob"})
    hl.lathe("aerator", [(0, -0.0722), (0.0104, -0.0722)], (L2, 0, 0), ctx.mat("surfaces_sprayface"), S, 28); hl.join([hl.tube("mesh", [(L2 + r * math.cos(t), r * math.sin(t), -0.0727) for t in [2 * math.pi * i / 16 for i in range(16)]], 0.0004, mat=ctx.mat("k_steel"), parent=S, n=4, closed=True) for r in (0.0030, 0.0060, 0.0088)], "mesh")
    ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0080}, (L2, 0, -0.0748), S); ctx.col(S, (L2, 0.020, 0.020), (L2 / 2, 0, 0)); ctx.col(S, (0.028, 0.028, 0.070), (L2, 0, -0.040))
    ctx.col(root, (0.066, 0.012, 0.066), (FX, -F - 0.005, 0)); ctx.col(root, (0.036, 0.060, 0.044), (FX, OUT + 0.014, 0.001)); return root
