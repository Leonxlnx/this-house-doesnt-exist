"""Tax papers. kind:
box     archive box of cardboard without its lid, 390 x 312 x 254 mm: eight manila folders with tabs, three thick envelopes behind them. The label side looks to -Y, the length runs along Y.
        The folder of 2021 was pulled up 45 mm and stands askew. 7.5 kg, so it gets a baked shadow
lid     its lid, 398 x 320 x 42 mm, lies with the open side down, length along Y; the layout may lean it
magfile holder of cardboard for journals, 92 x 248 x 300 mm, stands on a shelf with its high side at the back, the label looks to -Y; label = mf_a, mf_b. Journals and thin reports in it, one looks out
folder  one folder that was taken out, lying, 298 x 241 x 11 mm, tab `n` (0 = 2019 ... 5 = 2024, 6 doctors, 7 donations) at +Y, sheets look out at the side"""
from ls_common import Kit, PAPER, RAD, Matrix, hl, join, lay, limp, math, move, np, paint, prop, random, reading, rest, slab  # noqa: F401
META = {"id": "ls_box", "size": [0.312, 0.390, 0.300], "room": "f2_office"}
W, D, H, T = 0.312, 0.390, 0.254, 0.004                                          # x, y, z, double cardboard
TAB = 0.014

def _tab(ctx, i, x, y, z, w=0.088, axis="-y"):
    """Tab with row i of the written strip: stands on z, 88 x 14 mm."""
    o = hl.box("tab", (w, 0.0006, TAB), (x, y, z + TAB / 2), None, None, 0, 1); hl.update(); move(o); return lay(ctx, o, "tabs", axis, (x - w / 2, z - (7 - i) * TAB, x + w / 2, z + TAB + i * TAB), "manila")

def box(ctx, seed):
    root = ctx.root("ls_box"); k = Kit(ctx, seed); r = random.Random(seed + 15)
    k.box((-W / 2 + 0.001, -D / 2 + 0.001, 0), (W / 2 - 0.001, D / 2 - 0.001, T), "box_white", 0, 1)
    for s in (-1, 1): k.box((s * W / 2, -D / 2, 0.0003), (s * (W / 2 - T), D / 2, H), "box_white", 0.0010, 1)
    # short sides with a hole for the hand, 90 x 26 mm, 45 mm below the rim
    for s in (-1, 1):
        for x0, x1, z0, z1 in ((-W / 2 + T, W / 2 - T, 0.0003, H - 0.058), (-W / 2 + T, W / 2 - T, H - 0.032, H - 0.0004), (-W / 2 + T, -0.045, H - 0.058, H - 0.032), (0.045, W / 2 - T, H - 0.058, H - 0.032)): k.box((x0, s * D / 2, z0), (x1, s * (D / 2 - T), z1), "box_white", 0, 1)
    lab = hl.box("label", (0.130, 0.0004, 0.080), (0.012, -D / 2 - 0.0002, 0.112), None, None, 0, 1, (0, 1.5, 0)); k.add(lay(ctx, move(lab), "taxlabel", "-y", rest="label")); tp = hl.box("tape", (0.048, 0.0003, H * 0.55), (0.004, D / 2 + 0.0001, H * 0.28), None, None, 0, 1); k.add(tp, "tape")
    # folders: 298 x 238 mm, they lean 9 to 15 degrees, the last one touches the envelopes (222 mm of bottom edge + 60 mm of lean). y = place of the lower edge of the front side
    y, hf = -D / 2 + T + 0.002, 0.232; F = ((5, 0.034), (4, 0.052), (3, 0.021), (2, 0.019), (1, 0.016), (0, 0.011), (6, 0.031), (7, 0.006))
    for j, (i, t) in enumerate(F):
        a = 9.0 + 0.85 * j; up = 0.045 if i == 2 else 0.0; sk = 1.4 if i == 2 else r.uniform(-0.5, 0.5); xt = (-0.098, 0.0, 0.098)[j % 3] * 0.95; xo = -0.003 if i == 2 else r.uniform(-0.002, 0.002); P = []
        P.append(paint(ctx, hl.box("front", (0.296, 0.0006, hf - 0.006), (0, 0.0003, (hf - 0.006) / 2), None, None, 0, 1), "manila_old" if j % 3 == 1 else "manila", seed=j)); P.append(paint(ctx, hl.box("back", (0.296, 0.0006, hf), (0, t - 0.0003, hf / 2), None, None, 0, 1), "manila", seed=j + 9)); P.append(_tab(ctx, i, xt, t - 0.0003, hf - 0.0002))
        n = 3 if t > 0.015 else 1
        for q in range(n): u = 0.0008 + (t - 0.0016) * q / n; P.append(paint(ctx, hl.box("sheets", (0.279, (t - 0.0016) / n - 0.0004, 0.2155), (r.uniform(-0.005, 0.005), u + (t - 0.0016) / n / 2, 0.2155 / 2 + 0.0008 + r.uniform(0, 0.005)), None, None, 0, 1), "paper_edge" if q % 2 else "paper", seed=q))
        for o in P: k.add(move(o, (xo, y, T + 0.0006 + up + t * math.sin(RAD(a))), (-a, sk * (1 if up else 0.4), 0)))
        y += (t + 0.0012) / math.cos(RAD(a))
    # three envelopes with receipts and old checks fill the rest, the last stands against the back wall
    y1 = D / 2 - T - 0.002; back = 0.0
    for j, (t, h, m) in enumerate(((0.046, 0.226, "box_kraft"), (0.038, 0.219, "box_kraft"), (0.030, 0.229, "manila_old"))):
        o = hl.box("envelope", (0.262 - 0.012 * j, t - 0.002, h), (0.010 * (j - 1), y1 - back - t / 2, T + 0.0006 + h / 2), None, None, min(0.012, t * 0.36), 2); back += t; k.add(o, m)
    k.done("tax_box", root)
    ctx.col(root, (W, D, 0.010), (0, 0, 0.005)); ctx.col(root, (0.292, 0.372, 0.214), (0, 0, 0.112))
    for s in (-1, 1): ctx.col(root, (0.008, D, H), (s * (W / 2 - 0.004), 0, H / 2)); ctx.col(root, (W, 0.008, H), (0, s * (D / 2 - 0.004), H / 2))
    return prop(ctx, root, 7.5, "cardboard", "box of tax papers")

def lid(ctx, seed):
    root = ctx.root("ls_lid"); k = Kit(ctx, seed); w, d, h, t = 0.320, 0.398, 0.042, 0.003
    k.box((-w / 2, -d / 2, h - t), (w / 2, d / 2, h), "box_white", 0.0012, 1)
    for s in (-1, 1): k.box((s * w / 2, -d / 2, 0), (s * (w / 2 - t), d / 2, h - 0.001), "box_white", 0.0008, 1); k.box((-w / 2 + t, s * d / 2, 0), (w / 2 - t, s * (d / 2 - t), h - 0.001), "box_white", 0, 1)
    k.box((-w / 2 + 0.02, -0.030, h - 0.0001), (w / 2 - 0.02, 0.030, h + 0.0001), "box_blue", 0, 1); k.done("box_lid", root); ctx.col(root, (w, d, 0.006), (0, 0, h - 0.003))
    for s in (-1, 1): ctx.col(root, (0.006, d, h), (s * (w / 2 - 0.003), 0, h / 2)); ctx.col(root, (w, 0.006, h), (0, s * (d / 2 - 0.003), h / 2))
    return prop(ctx, root, 0.24, "cardboard", "lid of the box")

def magfile(ctx, seed, label="mf_a"):
    """Walls of 2.5 mm. The sides are cut from 105 mm at the front up to 300 mm at 60 % of the depth. The journals (216 x 280 mm) stand with their backs to the front."""
    root = ctx.root("ls_magfile"); k = Kit(ctx, seed); r = random.Random(seed + 23); w, d, h, t, f = 0.092, 0.248, 0.300, 0.0025, 0.105; m = "box_kraft" if seed % 2 else "box_white"
    for s in (-1, 1): k.ext([(-d / 2, 0), (d / 2, 0), (d / 2, h), (0.030, h), (-d / 2, f)], t, (-w / 2 if s < 0 else w / 2 - t, 0, 0), m, "yz", 0.0004, 1)
    k.box((-w / 2 + t, -d / 2, 0.0003), (w / 2 - t, d / 2, t), m, 0, 1); k.box((-w / 2 + t, -d / 2, t), (w / 2 - t, -d / 2 + t, f), m, 0.0004, 1); k.box((-w / 2 + t, d / 2 - t, t), (w / 2 - t, d / 2, h - 0.0004), m, 0, 1)
    k.add(slab(ctx, "label", 0.070, 0.040, label, "label2", "label2", t=0.0003, nx=2, ny=2, fn=lambda x, y: (x, 0 * x - d / 2 - 0.0001, y + 0.056)))
    x = -w / 2 + t + 0.0012; B = (("cover_blue", 0.0065, 0.279), ("sleeve_in", 0.0042, 0.276), ("folder_green", 0.0088, 0.262), ("manila", 0.0032, 0.279), ("cover_blue", 0.0065, 0.279), ("cover_red", 0.0110, 0.270), ("box_kraft", 0.0046, 0.279), ("cover_blue", 0.0065, 0.279), ("sheet_white", 0.0052, 0.248), ("egg_teal", 0.0078, 0.279))
    for i, (c, q, z) in enumerate(B):
        if x + q > w / 2 - t - 0.001: break
        up = 0.014 if i == (seed + 2) % 7 else 0.0; dy = r.uniform(0, 0.006); y0 = -d / 2 + t + 0.004 + dy; P = [paint(ctx, hl.box("cover", (q, 0.216, z), (x + q / 2, y0 + 0.108, t + 0.0004 + z / 2 + up), None, None, 0.0006, 1), c, seed=i), paint(ctx, hl.box("leaves", (q - 0.0014, 0.2150, 0.0006), (x + q / 2, y0 + 0.1085, t + 0.0004 + z + up), None, None, 0, 1), "paper_edge", seed=i)]; k.P += [move(o) for o in P]; x += q + r.uniform(0.0003, 0.0016)
    k.done("magfile", root); ctx.col(root, (w, d, f), (0, 0, f / 2)); ctx.col(root, (w - 0.004, d * 0.62, h - f), (0, d * 0.19, f + (h - f) / 2)); return prop(ctx, root, 1.9, "cardboard", "journals of the county")

def folder(ctx, seed, n=5):
    root = ctx.root("ls_folder"); w, h, t = 0.298, 0.238, 0.0085; r = random.Random(seed + n); L = limp(seed, 0.0003, 9); P = [slab(ctx, "under", w, h, "manila", "manila_old", "manila", t=0.0004, nx=2, ny=2)]; z = 0.0005
    for i in range(4): e = (t - 0.001) / 4; P.append(move(paint(ctx, hl.box("sheets", (0.279, 0.2155, e - 0.0001), (0, 0, z + e / 2), None, None, 0, 1), "paper" if i % 2 else "paper_edge", seed=i), (r.uniform(-0.004, 0.012), r.uniform(-0.006, 0.004), 0), (0, 0, r.uniform(-1.6, 1.6)))); z += e
    P.append(slab(ctx, "cover", w, h, "manila", "manila", "manila", t=0.0004, nx=9, ny=8, fn=lambda x, y: (x, y, z + 0.0003 + L(x, y) + 0.013 * np.clip((-y - 0.02) / 0.099, 0, 1) ** 1.6 * (0.75 + 1.2 * x))))
    x = (-0.095, 0.0, 0.095)[n % 3]; tb = hl.box("tab", (0.088, TAB, 0.0005), (x, h / 2 + TAB / 2 - 0.0005, 0.0003), None, None, 0, 1); move(tb); y0 = h / 2 - 0.0005; P.append(lay(ctx, tb, "tabs", "z", (x - 0.044, y0 - (7 - n) * TAB, x + 0.044, y0 + TAB + n * TAB), "manila"))
    join(P, "folder", root); ctx.col(root, (0.294, 0.234, t + 0.0010), (0, 0, (t + 0.0010) / 2)); return prop(ctx, root, 0.31, "paper", "folder", behavior=PAPER, **reading(0.42, 60))

def build(ctx, seed=0, kind="box", **p): return {"box": box, "lid": lid, "folder": folder, "magfile": magfile}[kind](ctx, seed, **p)
