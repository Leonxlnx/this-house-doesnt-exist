"""Power cord of a small machine with its plug in the wall. Origin: middle of the plug's face on the cover plate; turned like the outlet, so the wall is at +Y and the plug comes out to -Y.
path: points of the cord in this frame, from the back end of the plug's sleeve (TAIL, with straight=True STRAIGHT) to the sleeve of the machine; the layout makes them with appliances_common.drape.
straight: plug whose cord comes out towards the room: the only one that fits above an angled plug in the same outlet. earth False: two blades, no pin. floor: height of a cord that lies on the counter, in this frame.
of: id of the machine in the house, exit: where the cord leaves it, in its own frame (Blender axes). behaviors/appliance_cord.js moves the cord when the machine is moved and pulls the plug.
"""
import sys, math
import hl
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc, range_common as rc, appliances_common as ac
from mathutils import Vector
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "appliance_cord", "size": [0.40, 0.25, 0.30], "room": "f1_kitchen"}
TAIL = (0.0, -0.0170, -0.0410)                            # back end of the sleeve
STRAIGHT = (0.0, -0.0520, 0.0)

def straight_plug(ctx, mat):
    """Small plug of a toaster: rounded grip 25 mm wide and 20 mm high, soft sleeve out of its end."""
    return [rc.loft(ctx, "plug", rc.rounded([(0.0230, 0.0180, 0.0070, 0.0003), (0.0250, 0.0200, 0.0080, 0.0016), (0.0250, 0.0200, 0.0080, 0.0120), (0.0165, 0.0150, 0.0070, 0.0290), (0.0090, 0.0090, 0.0044, 0.0290)], {1: 0.001, 2: 0.005, 3: 0.003}, 3), mat, None, face="front", cap0=True, segs=5),
            hl.tube("sleeve", [(0, -0.0280 - 0.0040 * i, 0) for i in range(7)], 0.0034, mat=ctx.mat(mat), n=12, scale=[1.45, 1.40, 1.25, 1.32, 1.15, 1.20, 1.08])]

def plug(ctx, root, mat, earth, straight=False):
    """Flat angled plug as on kitchen machines: the cord leaves downwards. Its blades are inside the wall, one sees them when it is pulled."""
    P = straight_plug(ctx, mat) if straight else [rc.loft(ctx, "plug", rc.rounded([(0.0270, 0.0360, 0.0110, 0.0003, 0, -0.0045), (0.0300, 0.0390, 0.0125, 0.0016, 0, -0.0045), (0.0300, 0.0390, 0.0125, 0.0100, 0, -0.0045), (0.0250, 0.0340, 0.0110, 0.0240, 0, -0.0060), (0.0190, 0.0270, 0.0090, 0.0240, 0, -0.0065)], {1: 0.001, 2: 0.004, 3: 0.004}, 3), mat, None, face="front", cap0=True, segs=5)]
    if not straight: P.append(hl.tube("sleeve", [(0, TAIL[1], -0.0170 - (0.0240 * i / 6)) for i in range(7)], 0.0034, mat=ctx.mat(mat), n=12, scale=[2.1, 2.05, 1.7, 1.8, 1.4, 1.5, 1.15]))
    P += [hl.box("blade", (0.0015, 0.0165, 0.0079 if s < 0 else 0.0064), (s * 0.00635, 0.0080, 0), ctx.mat("k_brass"), None, 0.0004, 1) for s in (-1, 1)]
    if earth: P.append(hl.cyl("pin", 0.0024, 0.0190, (0, 0.0190, -0.0119), ctx.mat("k_brass"), None, 0.0008, 12, axis="y"))
    o = ac.one(P, "plug", root); ctx.hs(o, {"part": "plug", "name": "plug"})
    # without a collider of its own the whole cord would become one hull, and nobody could take hold of the plug (physics/index.js, "pick")
    ctx.col(o, (0.026, 0.034, 0.021) if straight else (0.030, 0.026, 0.048), (0, -0.0170, 0) if straight else (0, -0.0130, -0.0080)); return o

@lean.on
def build(ctx, seed=0, path=None, of="", exit=(0, 0, 0), r=0.0030, mat="k_rubber_black", earth=True, straight=False, floor=None):
    root = ctx.root("appliance_cord"); path = [tuple(p) for p in path] if path else [(0, -0.052, 0), (0, -0.066, -0.004), (0, -0.080, -0.026), (0.004, -0.092, -0.10), (0.012, -0.086, -0.205), (0.05, -0.09, -0.2070), (0.15, -0.13, -0.2070)] if straight else [TAIL, (0.004, -0.018, -0.10), (0.012, -0.030, -0.205), (0.05, -0.09, -0.2070), (0.15, -0.13, -0.2070), (0.22, -0.12, -0.2070)]
    line = [Vector(p) for p in hl.catmull(path, 6)]; keep = [line[0]]
    if floor is not None: line = [Vector((p.x, p.y, max(p.z, floor))) for p in line]; keep = [line[0]]        # the curve must not dip into the counter where it turns up the wall
    for p in line[1:]:
        if (p - keep[-1]).length > 0.0045: keep.append(p)
    c = hl.tube("cord", [tuple(p) for p in keep], r, mat=ctx.mat(mat), parent=root, n=7); ctx.hs(c, {"part": "cord"}); plug(ctx, root, mat, earth, straight)
    d = [0.0]
    for a, b in zip(keep, keep[1:]): d.append(d[-1] + (b - a).length)
    L = d[-1]; N = 27; pts = []; k = 0                        # the same line in 27 even steps: that is what moves in the browser
    for i in range(N):
        t = L * i / (N - 1)
        while k < len(d) - 2 and d[k + 1] < t: k += 1
        p = keep[k].lerp(keep[k + 1], (t - d[k]) / max(d[k + 1] - d[k], 1e-9)); pts += [round(v, 4) for v in p]
    ctx.hs(root, {"behavior": "appliance_cord", "of": of, "from": [round(v, 5) for v in exit], "length": round(L, 4), "path": pts, "r": r, "tail": list(STRAIGHT if straight else TAIL), "leave": [0, -1, 0] if straight else [0, 0, -1], "name": "cord"}); return root
