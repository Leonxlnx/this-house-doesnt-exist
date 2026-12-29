"""Baking things. Origin: middle of the underside, long side along X.
kind: half and quarter (aluminium sheets, used), loaf (crumbs=True leaves a few in it), baker (9 x 13 stoneware dish made by the potter of the family), cake (round 9 inch), pie (fluted, stoneware),
muffin (12 cups), rack (cooling rack). Two sheets lie in each other cookware_sizes_common.TRAYS[kind]["pitch"] apart."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "sheet_pan", "size": [0.46, 0.33, 0.03], "room": "f1_kitchen"}
np, G = cw.np, cw.GAP

def planar(o, w, d):
    """One picture over the whole pan, seen from above."""
    lv, lf, lt, n = cw.loops(o); c = cw.coords(o)[lv]; return cw.uv_set(o, np.stack([np.clip(c[:, 0] / w + 0.5, 0.002, 0.998), np.clip(c[:, 1] / d + 0.5, 0.002, 0.998)], 1))

def tray(name, d, mat, segs=6):
    """Pressed tray: outside up, rolled or round rim, inside down. Same wall thickness everywhere."""
    w, l, h, s, r, t, lip = d["w"], d["d"], d["h"], d["slope"], d["r"], d["t"], d["lip"]; fr = 0.0045 if t < 0.004 else 0.012; R = []; W, L = w - 2 * lip, l - 2 * lip
    def ring(inset, z): R.append([(x, y, z) for x, y in hl.rounded_rect(W - 2 * inset, L - 2 * inset, max(r - inset * 0.4, 0.004), segs)])
    side = lambda z: s * (1 - z / h)                                   # inset of the outer face at height z
    ring(s + fr, 0.0); ring(s + fr * 0.45, fr * 0.16); ring(side(fr * 0.62), fr * 0.62)
    if lip > 0:                                                        # wire in the rim: a small bead that hangs outside
        b = lip / 2; ring(0.0002, h - lip * 0.80); ring(-b * 0.45, h - lip * 0.98); ring(-b * 1.50, h - lip * 0.86); ring(-lip, h - b); ring(-b * 1.50, h - b * 0.20); ring(-b * 0.5, h); ring(b * 0.10, h - b * 0.22); ring(t + 0.0002, h - b)
    else:
        ring(0.0, h - t * 0.5); ring(t * 0.14, h - t * 0.15); ring(t * 0.5, h); ring(t * 0.86, h - t * 0.15); ring(t, h - t * 0.5)
    ring(side(t + fr * 0.62) + t, t + fr * 0.62); ring(s + t + fr * 0.45, t + fr * 0.16); ring(s + t + fr, t); o = cw.loft(name, R, mat, angle=50); return o

def tray_cols(ctx, root, d, t=0.0030):
    w, l, h, s = d["w"] - 2 * d["lip"], d["d"] - 2 * d["lip"], d["h"], d["slope"]; t = max(t, d["t"]); a = cw.math.degrees(cw.math.atan2(s, h)); H = cw.math.hypot(s, h) * 0.97; ctx.col(root, (w - 2 * s, l - 2 * s, max(0.0025, d["t"])), (0, 0, max(0.0025, d["t"]) / 2 + G))
    for q in (-1, 1): ctx.col(root, (t, l - s, H), (q * (w / 2 - s / 2 - t / 2), 0, h / 2 + G), (0, q * a, 0)); ctx.col(root, (w - s, t, H), (0, q * (l / 2 - s / 2 - t / 2), h / 2 + G), (-q * a, 0, 0))

def build(ctx, seed=0, kind="half", crumbs=False, glaze="k_stoneware_blue"):
    k = cw.Kit(ctx, seed); root = ctx.root("bake_" + kind); P = []; col = "compound"; mat = "metal_thin"
    if kind in S.TRAYS:
        d = S.TRAYS[kind]; m = {"baker": glaze, "loaf": "cookware_nonstick"}.get(kind, "cookware_alu"); o = tray("tray", d, ctx.mat(m)); P.append(planar(o, d["w"], d["d"]) if m == "cookware_alu" else o); tray_cols(ctx, root, d); mass, name = d["mass"], d["name"]
        if kind == "loaf": ends = [((0.012, 0.070, 0.0035), (s * (d["w"] / 2 + 0.004), 0, d["h"] - 0.0035)) for s in (-1, 1)]; P += [hl.box("grip", a, b, ctx.mat(m), None, 0.0012) for a, b in ends]; [ctx.col(root, a, (b[0], b[1], b[2] + G)) for a, b in ends]
        if kind == "baker":
            mat = "ceramic"
            for s in (-1, 1): P.append(cw.bar("lug", [(s * (d["w"] / 2 - 0.004), 0, d["h"] - 0.0100), (s * (d["w"] / 2 + 0.010), 0, d["h"] - 0.0092), (s * (d["w"] / 2 + 0.019), 0, d["h"] - 0.0085)], [0.112, 0.098, 0.078], [0.012, 0.0105, 0.0090], ctx.mat(m), steps=3, n=16, p=3.2, round_ends=(0, 0.9))); ctx.col(root, (0.023, 0.095, 0.010), (s * (d["w"] / 2 + 0.010), 0, d["h"] - 0.0092 + G))
        if crumbs:
            for i in range(17):
                r = k.r.uniform(0.0008, 0.0024); x, y = k.r.uniform(-0.088, 0.088), k.r.choice((-1, 1)) * k.r.uniform(0.008, 0.045); b = hl.sphere("crumb", r, (0, 0, 0), k.sheet, None, 6, (1, k.r.uniform(0.6, 1), 0.62)); cw.rot(b, z=k.r.uniform(0, 180), at=(x, y, d["t"] + r * 0.60)); P.append(k.scrap(b, "crust", 0.03))
            for i in range(3): r = (0.0062, 0.0050, 0.0036)[i]; b = hl.sphere("crumb", r, (0, 0, 0), k.sheet, None, 8, (1, 0.7, 0.42)); cw.rot(b, z=40 + i * 77, at=((-0.071, 0.034, 0.083)[i], (0.031, -0.037, 0.012)[i], d["t"] + r * 0.41)); P.append(k.scrap(b, "crust", 0.03))
    elif kind == "cake": d = S.CAKE; o = k.vessel("tin", d["shell"], ctx.mat("cookware_alu"), None, 64); P.append(planar(o, 0.236, 0.236)); mass, name, col = d["mass"], "cake tin", "hull"
    elif kind == "pie":
        d = S.PIE; o = k.vessel("dish", d["shell"], ctx.mat(glaze), None, 96); mass, name, col, mat = d["mass"], "pie dish", "hull", "ceramic"
        def flute(P): a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); g = np.clip((P[:, 2] - 0.022) / 0.021, 0, 1) * (r > 0.095); q = P.copy(); f = 1 + 0.020 * g * np.cos(a * 16); q[:, 0] *= f; q[:, 1] *= f; q[:, 2] += 0.0012 * g * np.cos(a * 16); return q
        P.append(cw.bend(o, flute))
    elif kind == "muffin":
        d = S.MUFFIN; w, l, h = d["w"], d["d"], d["h"]; m = ctx.mat("cookware_nonstick"); C = [((i - 1.5) * 0.0925, (j - 1) * 0.0820) for i in range(4) for j in range(3)]; t = 0.0010; ro, ri = 0.0360, 0.0262
        P.append(hl.extrude("plate", hl.rounded_rect(w, l, 0.020, 5), t, (0, 0, h - t - 0.0010), m, None, 0, holes=[[(x + (ro - 0.0002) * a, y + (ro - 0.0002) * b) for a, b in hl.circle(1.0, 24)] for x, y in C])); P.append(hl.tube("rim", [(x, y, h - 0.0016) for x, y in hl.rounded_rect(w, l, 0.020, 5)], 0.0016, mat=m, n=6, closed=True))
        cup = [(0, 0.0), (ri - 0.002, 0.0), (ri, 0.0015), (ro, h - 0.0016), (ro + 0.0008, h - 0.0010), (ro + 0.0004, h - 0.0004), (ro - t, h - 0.0012), (ri - t * 0.6, 0.0022), (ri - 0.0030, t), (0, t)]
        for x, y in C: P.append(hl.lathe("cup", cup, (x, y, 0), m, None, 24))
        ctx.col(root, (w, l, 0.0040), (0, 0, h - 0.0030 + G)); ctx.col(root, (0.330, 0.216, h - 0.004), (0, 0, (h - 0.004) / 2 + G)); mass, name = d["mass"], "muffin tin"
    else:
        d = S.RACK; w, l, h = d["w"], d["d"], d["h"]; m = k.steel(); z = h - 0.0026; P.append(hl.tube("frame", [(x, y, z) for x, y in hl.rounded_rect(w - 0.005, l - 0.005, 0.018, 4)], 0.0025, mat=m, n=8, closed=True))
        for i in range(24): x = (i - 11.5) * (w - 0.026) / 23.5; P.append(cw.rod("wire", (x, -l / 2 + 0.0035, z + 0.0016), (x, l / 2 - 0.0035, z + 0.0016), 0.0010, m, 6, 0))
        for y in (-0.068, 0.068): P.append(cw.rod("bar", (-w / 2 + 0.004, y, z - 0.0012), (w / 2 - 0.004, y, z - 0.0012), 0.0018, m, 6, 0))
        for sx in (-1, 1):
            for sy in (-1, 1): x, y = sx * (w / 2 - 0.040), sy * (l / 2 - 0.0030); P.append(hl.tube("foot", [(x - 0.012, y, z), (x - 0.007, y, 0.0022), (x + 0.007, y, 0.0022), (x + 0.012, y, z)], 0.0022, mat=m, n=6, fillet=0.005)); ctx.col(root, (0.018, 0.006, h - 0.004), (x, y, (h - 0.004) / 2 + G))
        ctx.col(root, (w, l, 0.0052), (0, 0, z + G)); mass, name, mat = d["mass"], "cooling rack", "metal_thin"
    o = k.body(root, P, "bake"); o.location = (0, 0, G); return k.done(root, mass, mat, name, col)
