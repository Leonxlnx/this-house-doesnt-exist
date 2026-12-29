"""Round mirror with a thin brass ring, hung on a peg by a leather strap. w = 0.46 across the ring. Origin: wall plane, middle of the mirror; the peg sits PEG above it. A picture on a nail for the physics ("hang"): it swings when it is pushed and falls when it is torn off."""
from decor_common import *
META = {"id": "mirror_round", "size": [0.47, 0.045, 0.66], "room": "f2_hall"}
PEG = 0.390

def build(ctx, seed=0, w=0.46, tilt=0.6, strap="liv_leather"):
    k = K(ctx, seed); root = ctx.root("mirror_round"); R = w / 2; br, le = k.m("decor_gilt"), k.m(strap); y = -0.0145; e = hl.empty("mirror_hung", (0, 0, 0), root)
    ring = hl.lathe("ring", [(R - 0.0060, -0.0125), (R - 0.0012, -0.0125), (R, -0.0113), (R, 0.0113), (R - 0.0012, 0.0125), (R - 0.0045, 0.0125), (R - 0.0060, 0.0113), (R - 0.0060, -0.0125)], (0, y, 0), br, None, 80, axis="y"); back = hl.cyl("back", R - 0.0058, 0.0050, (0, y + 0.0060, 0), k.m("liv_black_wood"), None, 0, 64, axis="y"); glass = hl.cyl("glass", R - 0.0058, 0.0030, (0, y - 0.0010, 0), k.m("liv_mirror"), None, 0.0006, 72, axis="y")
    P = [bake(ring), bake(back), bake(glass)]; r = 0.0125; b = math.asin((R + 0.0012 - r) / PEG)          # the strap leaves the ring as a tangent (b = angle of its normal above the horizontal) and goes over the peg: one closed loop
    A = [(R + 0.0012, 0.0, b - q) for q in np.linspace(0, 2 * b + math.pi, 41)] + [(r, PEG, math.pi - b - q) for q in np.linspace(0, math.pi - 2 * b, 11)]; path = [(rr * math.cos(q), zz + rr * math.sin(q)) for rr, zz, q in A]; nrm = [(math.cos(q), math.sin(q)) for _, _, q in A]; path.append(path[0]); nrm.append(nrm[0])
    P.append(web("strap", [(x, y, z) for x, z in path], [(x, 0, z) for x, z in nrm], 0.0190, 0.0022, le, steps=0)); join_at(P, "mirror_body", e); ctx.col(e, (w * 0.70, 0.024, w * 0.70), (0, y, 0)); ctx.col(e, (w * 0.98, 0.024, w * 0.36), (0, y, 0)); ctx.col(e, (w * 0.36, 0.024, w * 0.98), (0, y, 0))
    e.rotation_euler = (0, RAD(tilt), 0); q = Matrix.Rotation(RAD(tilt), 4, "Y") @ Vector((0, 0, PEG + r)); e.location = (-q.x, 0, PEG + r - q.z); ctx.hs(e, {"prop": True, "mass": 2.3, "mat": "glass", "collider": "compound", "name": "mirror", "hang": [0, round(y, 4), PEG + r], "breakable": True})
    peg = hl.lathe("peg", [(0, 0), (0.0110, 0), (0.0110, 0.0020), (0.0085, 0.0040), (r - 0.0013, 0.0060), (r - 0.0013, 0.0240), (0.0150, 0.0255), (0.0160, 0.0290), (0.0145, 0.0325), (0, 0.0335)], (0, 0, PEG), br, None, 28, axis="-y"); join_at([bake(peg)], "peg", root); return root
