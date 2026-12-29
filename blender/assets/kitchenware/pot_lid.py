"""Lids for kitchenware/pot. Origin: lower edge of the collar, so a lid lying on a table and a lid in a pot (z = cookware_sizes_common.lid_z(kind)) use the same mesh.
kind as in pot; pot = id of its pot (the app then keeps steam in). saucepan_l has a glass lid with a steel rim."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "pot_lid", "size": [0.20, 0.20, 0.06], "room": "f1_kitchen"}

def build(ctx, seed=0, kind="saucepan", pot=None, enamel="red"):
    k = cw.Kit(ctx, seed); d = S.LIDS[kind]; root = ctx.root("lid_" + kind); c, R, rc, D, t = d["collar"], d["flange"], d["rc"], d["dome"], d["t"]; st = k.steel(); P = []; G = cw.GAP
    under = lambda r: c + D * (1 - (r / R) ** 2)
    top = lambda r: c + t + D * (1 - (r / R) ** 2)
    if d["glass"]:
        rg = R - 0.0045; gl = ctx.mat("k_glass_thin")
        P.append(hl.lathe("glass", [(0, under(0))] + [(rg * i / 9, under(rg * i / 9)) for i in range(1, 10)] + [(rg + 0.0010, top(rg) - 0.0012)] + [(rg * i / 9, top(rg * i / 9)) for i in range(9, 0, -1)] + [(0, top(0))], mat=gl, n=56))
        ri = rc - 0.0012; q = [(rc, 0.0004), (rc, c - 0.0003), (R, c), (R + 0.0012, c + 0.0014), (R + 0.0010, c + t + 0.0010), (R - 0.0010, c + t + 0.0022), (rg - 0.0020, top(rg) + 0.0009), (rg - 0.0022, top(rg) + 0.0003), (rg + 0.0012, c + t + 0.0004), (rg + 0.0012, under(rg) - 0.0003), (ri, c + 0.0004), (ri, 0.0004), (rc - 0.0006, 0.0)]
        P.append(hl.lathe("rim", q + [q[0]], mat=st, n=56)); P.append(hl.lathe("vent", [(0.0014, 0), (0.0038, 0), (0.0036, 0.0010), (0.0016, 0.0010), (0.0014, 0)], (0.052, 0, top(0.052) - 0.0002), st, None, 12))
    else:
        m = 9; ri = rc - max(0.0009, t * 0.9); prof = [(0, under(0))] + [(ri * i / m, under(ri * i / m)) for i in range(1, m + 1)] + [(ri, 0.0006), ((ri + rc) / 2, 0.0), (rc, 0.0006), (rc, c - 0.0004), (rc + 0.0004, c), (R - t * 0.3, c), (R, c + t * 0.3), (R, c + t * 0.7), (R - t * 0.3, c + t)] + [(rc * i / m, top(rc * i / m)) for i in range(m, 0, -1)] + [(0, top(0))]
        if kind == "dutch":                                         # two raised rings and a cream inside with small drip studs
            en = ctx.mat("cookware_enamel" if enamel == "red" else "cookware_enamel_teal"); o = hl.lathe("lid", prof, mat=en, n=64); o.data.materials.append(ctx.mat("k_enamel_white")); idx = (cw.np.arange(len(o.data.polygons)) // 64 < m).astype(cw.np.int32); o.data.polygons.foreach_set("material_index", idx); o.data.update(); P.append(o)
            for r, w in ((0.070, 0.0030), (0.098, 0.0030)): P.append(hl.lathe("ring", [(r - w, top(r - w) - 0.0008), (r - w * 0.6, top(r) + 0.0007), (r, top(r) + 0.0012), (r + w * 0.6, top(r) + 0.0006), (r + w, top(r + w) - 0.0008), (r - w, top(r - w) - 0.0008)], mat=en, n=64))
            for i in range(9): a = cw.RAD(40 * i + 11); r = 0.052 + 0.030 * (i % 2); P.append(hl.sphere("stud", 0.0042, (r * cw.math.cos(a), r * cw.math.sin(a), under(r) - 0.0002), ctx.mat("k_enamel_white"), None, 8, (1, 1, 0.55)))
        else: P.append(hl.lathe("lid", prof, mat=st, n=64))
    z = top(0)
    if kind in ("stock", "saute"):                                   # arch of flat steel
        x = 0.036; q = top(x); P.append(cw.bar("arch", [(-x - 0.006, 0, q + 0.0004), (-x + 0.004, 0, q + 0.0020), (-x + 0.010, 0, q + 0.0140), (-0.014, 0, z + 0.0270), (0.014, 0, z + 0.0270), (x - 0.010, 0, q + 0.0140), (x - 0.004, 0, q + 0.0020), (x + 0.006, 0, q + 0.0004)], 0.0036, [0.020, 0.018, 0.015, 0.017, 0.017, 0.015, 0.018, 0.020], st, up=(0, 1, 0), steps=4, n=10, p=3.4, round_ends=(0.6, 0.6))); knob = ((0.074, 0.018, 0.034), (0, 0, z + 0.0125 + G)); P += cw.rivets(k, [(s * x, 0, q + 0.0022) for s in (-1, 1)], (0, 0, 1), 0.0028)
    elif kind == "dutch": P.append(hl.lathe("knob", [(0, z - 0.0012), (0.0125, z - 0.0012), (0.0120, z + 0.0020), (0.0085, z + 0.0060), (0.0085, z + 0.0090), (0.0195, z + 0.0130), (0.0212, z + 0.0160), (0.0212, z + 0.0200), (0.0190, z + 0.0225), (0, z + 0.0232)], mat=st, n=32)); knob = ((0.032, 0.032, 0.025), (0, 0, z + 0.0112 + G))
    else: P.append(k.c(hl.lathe("knob", [(0, z + 0.0020), (0.0090, z + 0.0020), (0.0085, z + 0.0080), (0.0100, z + 0.0110), (0.0185, z + 0.0160), (0.0196, z + 0.0190), (0.0180, z + 0.0225), (0.0110, z + 0.0245), (0, z + 0.0248)], n=26), "black")); P.append(hl.lathe("washer", [(0, z - 0.0006), (0.0150, z - 0.0010), (0.0145, z + 0.0012), (0.0095, z + 0.0022), (0, z + 0.0022)], mat=st, n=24)); knob = ((0.030, 0.030, 0.026), (0, 0, z + 0.0120 + G))
    o = k.body(root, P, "lid"); o.location = (0, 0, G)
    ang = [cw.math.pi * 2 * i / 16 for i in range(16)]; ring = lambda r, z: [(r * cw.math.cos(a), r * cw.math.sin(a), z + G) for a in ang]
    k.hull(root, pts=ring(rc - 0.0006, 0) + ring(rc - 0.0006, c)); k.hull(root, pts=ring(R, c) + ring(R, c + t) + ring(R * 0.55, top(R * 0.55))); ctx.col(root, *knob)
    more = {"lid_for": pot} if pot else {}
    return k.done(root, d["mass"], "metal", "lid" if kind != "dutch" else "heavy lid", "compound", **more)
