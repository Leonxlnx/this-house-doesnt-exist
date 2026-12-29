"""Things around the sink. kind: dish_soap (clear bottle, blue soap; level 0..1; label to the front, so rot turns it), brush_pot (stoneware pot with the dish brush in it, two loose things), dish_brush (lying), scraper (pan scraper),
drying_mat (long side along X, one corner a little up). Origin: middle of the base. The sponge itself is kitchen/sink_sponge (topic surfaces)."""
import hl
import cookware_common as cw, cookware_sizes_common as S, cookware_tools_common as ct
META = {"id": "dish_things", "size": [0.066, 0.066, 0.215], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
R0 = 0.0330                                                        # soap bottle: 66 mm round, 215 mm with the cap, 0.71 l to the shoulder

def soap(ctx, k, root, level):
    out = [(0, 0.0036), (0.0180, 0.0030), (0.0270, 0), (0.0300, 0.0002), (0.0322, 0.0022), (R0, 0.0060), (R0, 0.0500), (0.0318, 0.0900), (0.0318, 0.1200), (R0, 0.1520), (0.0318, 0.1680), (0.0262, 0.1810), (0.0170, 0.1880), (0.0128, 0.1900), (0.0128, 0.1960)]; t = 0.0010
    ins = [(max(0.0, r - t), z + (t if z < 0.004 else 0)) for r, z in out[::-1]]; ins[-1] = (0, 0.0046); P = [hl.lathe("bottle", out + ins, mat=ctx.mat("k_plastic_clear"), n=36)]
    for name, a0 in (("soap_front", -90), ("soap_back", 90)):
        r = 0.0332; w = math.degrees(0.050 / r); lab = cw.sheet("label", [[(rr * math.cos(cw.RAD(a)), rr * math.sin(cw.RAD(a)), z) for a in np.linspace(a0 - w / 2, a0 + w / 2, 13)] for z, rr in [(0.0620 + 0.0665 * i / 6, S.r_at(out[5:12], 0.0620 + 0.0665 * i / 6) + 0.00025) for i in range(7)]], None); mid = 0 if a0 < 0 else 180; k.wrap(lab, name, 0.0620, 0.1285, arc=w, mid=mid); P.append(lab)
    cap = k.c(hl.lathe("cap", [(0.0126, 0.1880), (0.0160, 0.1880), (0.0168, 0.1890), (0.0162, 0.2030), (0.0150, 0.2050), (0.0085, 0.2070), (0.0075, 0.2140), (0.0060, 0.2150), (0, 0.2150)], n=28), "white"); P.append(cap); o = k.body(root, P, "bottle"); o.location = (0, 0, G)
    prof = [(0.0, 0.0048), (0.0170, 0.0044), (0.0290, 0.0024), (R0 - t - 0.0003, 0.0062), (R0 - t - 0.0003, 0.0500), (0.0305, 0.0900), (0.0305, 0.1200), (R0 - t - 0.0003, 0.1520), (0.0305, 0.1680)]; zt = 0.0060 + (0.1680 - 0.0060) * level; w = S.cut(prof, zt) if zt < 0.168 else prof; s = hl.lathe("soap", w + [(0, w[-1][1])], mat=ctx.mat("cookware_soap"), n=32); e = k.body(root, [s], "soap"); e.location = (0, 0, G); ctx.hs(e, {"part": "water_still"})
    q = [[0.028, round(0.0045 + G, 4)], [0.0317, 0.0080], [0.0317, 0.050], [0.0305, 0.090], [0.0305, 0.120], [0.0317, 0.152], [0.0305, 0.168]]; return k.done(root, 0.045 + 0.55 * level, "plastic", "dish soap", "cylinder", behavior="half_full", level=round(level, 3), profile=q, liquid="detergent", com=[0, 0, round(0.018 + 0.075 * level, 4)])

def brush(k):
    """Along Z, handle end at 0, bristles look to -Y."""
    st = k.steel(); P = [k.wood(ct.B("handle", [(0, 0, 0.003), (0, 0, 0.030), (0, 0, 0.110), (0, 0, 0.176), (0, 0, 0.186)], [0.0190, 0.0225, 0.0165, 0.0190, 0.0150], [0.0110, 0.0125, 0.0110, 0.0100, 0.0080], None, steps=4, n=14, p=2.6, round_ends=(1, 0.6)), "beech", "z")]
    head = hl.lathe("head", [(0, 0), (0.0235, 0), (0.0255, 0.0016), (0.0255, 0.0080), (0.0225, 0.0110), (0, 0.0120)], n=36); cw.rot(head, x=-90, at=(0, -0.0050, 0.2060)); P.append(k.wood(head, "beech", "z")); hair = hl.lathe("bristles", [(0, 0), (0.0215, 0), (0.0232, -0.0100), (0.0262, -0.0215), (0.0240, -0.0238), (0.0120, -0.0250), (0, -0.0246)], n=36); cw.rot(hair, x=-90, at=(0, -0.0048, 0.2060)); P.append(k.scrap(hair, "bristle", 0.050))
    P.append(cw.rod("wire", (0.0060, -0.0010, 0.1760), (0.0060, 0.0030, 0.1960), 0.0010, st, 6)); P.append(cw.rod("wire", (-0.0060, -0.0010, 0.1760), (-0.0060, 0.0030, 0.1960), 0.0010, st, 6)); return P, dict(L=0.2315, r=0.0110, mass=0.056, mat="wood", name="dish brush", cols=[((0.0210, 0.0120, 0.180), (0, 0, 0.0900)), ((0.050, 0.0120, 0.0500), (0, 0.0010, 0.2060)), ((0.044, 0.0240, 0.0440), (0, -0.0170, 0.2060))])

def build(ctx, seed=0, kind="dish_soap", level=0.33, glaze="k_stoneware_blue"):
    k = cw.Kit(ctx, seed); root = ctx.root(kind)
    if kind == "dish_soap": return soap(ctx, k, root, level)
    if kind == "dish_brush":
        P, d = brush(k); o = k.body(root, P, "brush"); M = cw.Matrix([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]); o.data.transform(M); o.data.update(); com = cw.settle(o, np.array(M.to_3x3()) @ np.array([0, -0.006, 0.135])); return k.done(root, d["mass"], d["mat"], d["name"], "hull", com=[round(float(c), 4) for c in com])
    if kind == "brush_pot":
        r, h, f = 0.0430, 0.1050, 0.0060; e = hl.empty("pot", (0, 0, 0), root); prof = [(0, 0.0012), (r - 0.0130, 0.0012), (r - 0.0100, 0), (r - 0.0040, 0), (r - 0.0010, 0.0020), (r, 0.0090), (r + 0.0012, h * 0.55), (r + 0.0002, h - 0.0060), (r + 0.0010, h - 0.0020), (r - 0.0002, h), (r - 0.0030, h), (r - 0.0046, h - 0.0022), (r - 0.0040, h * 0.55), (r - 0.0052, 0.0110), (r - 0.0090, f), (0, f)]; o = k.body(e, [hl.lathe("pot", prof, mat=ctx.mat(glaze), n=44)], "pot"); o.location = (0, 0, G)
        sh = ([(0, 0), (r - 0.004, 0), (r, 0.009), (r, h)], [(r - 0.0046, h), (r - 0.005, 0.012), (0, f)]); k.cols_round(e, sh, 12, 0.0046, tiers=(0.06, 1.0)); k.done(e, 0.31, "ceramic", "brush pot", "compound", breakable=True)
        P, d = brush(k); ri = r - 0.0050; foot = np.array([-(ri - 0.0130), 0, f + G]); rim = np.array([ri - 0.0066, 0, h - 0.003]); u = (rim - foot) / np.linalg.norm(rim - foot); foot[2] += 0.0062 * math.sqrt(1 - u[2] ** 2) + 0.0005; u = (rim - foot) / np.linalg.norm(rim - foot); a = math.degrees(math.atan2(u[0], u[2]))         # leans straight across the pot, bristles to the inside
        b = hl.empty("brush", tuple(float(v) for v in foot), root, (0, a, 0)); o = k.body(b, P, "brush"); o.rotation_euler = (0, 0, math.radians(-90))
        for size, at in d["cols"]: ctx.col(b, (size[1], size[0], size[2]), (at[1], -at[0], at[2]))
        k.done(b, d["mass"], d["mat"], d["name"], "compound", com=[0, 0, 0.092]); return root          # the middle of the mass stays below the rim contact (0.113 from the foot)
    if kind == "scraper": o = k.body(root, [k.c(cw.plate("scraper", hl.rounded_rect(0.0620, 0.0500, 0.0120, 5), 0.0036, 0, None, 0.0009, segs=2), "teal")], "scraper"); o.location = (0, 0, G); return k.done(root, 0.012, "plastic", "pan scraper", "hull")
    w, l, t = 0.400, 0.300, 0.0055; nx, ny = 21, 16; X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(-l / 2, l / 2, ny)); e = np.minimum(w / 2 - np.abs(X), l / 2 - np.abs(Y)); Z = t / 2 + 0.0011 * np.clip(cw.noise(np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1), 9, seed + 4).reshape(X.shape), 0, 1) * np.clip(e / 0.03, 0, 1); c = np.clip((X / (w / 2) + Y / (l / 2) - 1.45) / 0.55, 0, 1); Z += 0.0120 * c ** 1.7
    o = cw.sheet("mat", np.stack([X, Y, Z], 2), None, t=t * 0.86, angle=70); k.scrap(o, "mat", 0.060); edge = [(x, y, z) for x, y, z in np.concatenate([np.stack([X, Y, Z], 2)[0, :-1], np.stack([X, Y, Z], 2)[:-1, -1], np.stack([X, Y, Z], 2)[-1, :0:-1], np.stack([X, Y, Z], 2)[:0:-1, 0]])]; b = k.c(hl.tube("binding", [tuple(map(float, p)) for p in edge], t * 0.56, n=8, closed=True), "dark"); o = k.body(root, [o, b], "mat"); z = cw.low([o]); o.location = (0, 0, G - z)
    ctx.col(root, (w, l, t), (0, 0, t / 2 + G)); return k.done(root, 0.165, "fabric", "drying mat", "compound")
