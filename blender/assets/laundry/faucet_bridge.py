"""Bridge faucet on the deck behind the laundry sink: two pillars 8 inches apart, cross tube, gooseneck that swings, two levers (left hot, right cold as you stand in front of it; shut they point outwards, open towards you). Brushed nickel.
Origin: middle between the pillars on the stone (z 0 = deck), front -Y, outlet 0.205 in front and 0.185 above."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, appliances_common as ac
META = {"id": "faucet_bridge", "size": [0.30, 0.25, 0.32], "room": "f1_laundry"}
HX, ZB, R, TOP = 0.1016, 0.064, 0.0105, 0.300                 # pillars, height of the cross tube, radius of the spout, top of the bow

def build(ctx, seed=0, mat="nickel_brushed"):
    root = ctx.root("faucet_bridge"); m = ctx.mat(mat); P = []; blk = ctx.mat("k_rubber_black")
    for s in (-1, 1):
        x = s * HX
        P.append(hl.lathe("bridge", [(0.0265, 0.0008), (0.0268, 0.0030), (0.0255, 0.0062), (0.0200, 0.0085), (0.0150, 0.0110), (0.0132, 0.0160), (0.0130, 0.0480), (0.0150, 0.0510), (0.0165, 0.0540), (0.0170, ZB), (0.0165, 0.0740), (0.0150, 0.0770), (0.0138, 0.0800), (0.0138, 0.0860), (0.0130, 0.0872), (0, 0.0872)], (x, 0, 0), m, None, 36))
        P.append(hl.lathe("bridge", [(0.0262, 0), (0.0262, 0.0010), (0, 0.0010)], (x, 0, 0), blk, None, 28))
    P.append(hl.cyl("bridge", 0.0090, 2 * HX, (-HX, 0, ZB), m, None, 0, 28, axis="x"))
    for s in (-1, 1): P.append(hl.lathe("bridge", [(0.0092, 0), (0.0112, 0.0010), (0.0112, 0.0060), (0.0092, 0.0070)], (s * 0.0260 - 0.0035, 0, ZB), m, None, 28, axis="x"))
    P.append(hl.lathe("bridge", [(0.0100, -0.0220), (0.0120, -0.0205), (0.0145, -0.0120), (0.0172, -0.0040), (0.0175, 0.0040), (0.0150, 0.0130), (0.0140, 0.0175), (0.0140, 0.0220), (0, 0.0220)], (0, 0, ZB), m, None, 36)); ac.one(P, "bridge", root)
    z1 = ZB + 0.0224; rb = 0.1025; path = [(0, 0, 0), (0, 0, TOP - rb - z1)] + [(0, -rb + rb * math.cos(math.radians(a)), TOP - rb - z1 + rb * math.sin(math.radians(a))) for a in range(9, 181, 9)] + [(0, -2 * rb, TOP - rb - z1 - 0.014)]
    S = [hl.tube("spout", path, R, mat=m, n=24), hl.lathe("spout", [(0.0130, 0), (0.0150, 0.0012), (0.0150, 0.0100), (0.0128, 0.0130), (0.0108, 0.0140)], (0, 0, 0), m, None, 32)]; zo = TOP - rb - z1 - 0.014
    S.append(hl.lathe("spout", [(0.0104, 0.0160), (0.0128, 0.0150), (0.0132, 0.0130), (0.0132, -0.0040), (0.0122, -0.0056), (0.0092, -0.0056), (0.0088, -0.0030), (0, -0.0030)], (0, -2 * rb, zo), m, None, 32)); S.append(hl.lathe("spout", [(0.0086, -0.0034), (0, -0.0034)], (0, -2 * rb, zo), ctx.mat("laundry_mud_mesh"), None, 20))
    s = ac.one(S, "spout", root); s.location = (0, 0, z1); ctx.hs(s, {"part": "spout", "joint": "rotary", "axis": "z", "min": -75, "max": 75, "name": "spout", "feel": "knob"})
    ctx.fx("outlet", {"part": "outlet", "fx": "water_outlet", "radius": 0.0080}, (0, -2 * rb, zo - 0.0060), s)
    ctx.col(s, (0.024, 0.024, TOP - z1), (0, 0, (TOP - z1) / 2)); ctx.col(s, (0.022, 2 * rb, 0.050), (0, -rb, TOP - z1 - 0.020)); ctx.col(s, (0.026, 0.026, 0.09), (0, -2 * rb, zo + 0.030))
    for sx, part, dot, name in ((-1, "handle_hot", "k_silicone_red", "hot water"), (1, "handle_cold", "ceramic_glaze_blue", "cold water")):
        H = [hl.lathe(part, [(0.0110, 0), (0.0150, 0.0010), (0.0158, 0.0030), (0.0150, 0.0150), (0.0125, 0.0200), (0.0085, 0.0225), (0, 0.0232)], (0, 0, 0), m, None, 32), hl.lathe(part, [(0.0050, 0.0228), (0.0046, 0.0240), (0, 0.0243)], (0, 0, 0), ctx.mat(dot), None, 20)]
        S2 = [[(x, y, z + 0.0105 + 0.012 * ((x - 0.008) / 0.072) ** 1.4) for (y, z) in [(w / 2 * math.cos(q), h / 2 * math.sin(q)) for q in (2 * math.pi * i / 16 for i in range(16))]] for x, w, h in ((0.008, 0.0120, 0.0100), (0.030, 0.0105, 0.0080), (0.060, 0.0125, 0.0070), (0.074, 0.0135, 0.0064), (0.0795, 0.0090, 0.0040))]
        H.append(ac.skin(ctx, part, [[(sx * p[0], p[1], p[2]) for p in r] for r in S2], mat)); h = ac.one(H, part, root); h.location = (sx * HX, 0, 0.0874)
        ctx.hs(h, {"part": part, "joint": "rotary", "axis": "z" if sx < 0 else "-z", "min": 0, "max": 90, "name": name, "feel": "faucet_lever"}); ctx.col(h, (0.072, 0.016, 0.020), (sx * 0.044, 0, 0.0170)); ctx.col(h, (0.030, 0.030, 0.024), (0, 0, 0.012))
    ctx.col(root, (0.24, 0.034, 0.088), (0, 0, 0.044)); ctx.hs(root, {"behavior": "faucet", "kind": "laundry", "id": "laundry_faucet", "name": "faucet"}); return root
