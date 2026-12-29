"""Small things on the shelves and the nightstand. kind: xylophone (eight painted steel bars on two rails, long bar on the left; the bars sound, behaviour toys), mallet (its stick; lies), trophy (plastic cup of the camp, plate "Most Muddy 2025"),
magbox (the box of the magnifying glass, lies on its back, the end flap open, empty), snail (shell of a garden snail, 28 mm), stone (n = 0 flat grey, 1 speckled), stick (24 cm, with bark, a twig broken off), top (spinning top, lies on its side), yoyo (its string loose around it), feather (of a jay).
Origin under the middle, everything a prop on z = 0."""
from kid_common import *
META = {"id": "toybits", "size": [0.27, 0.15, 0.03], "room": "f2_kid"}

BAR0, BARD, BARN, BARW = -0.112, 0.032, 8, 0.0262
def bar_len(i): return 0.150 - 0.0095 * i
def xylophone(ctx, k, root, **_):
    """Rails run where a free bar has its nodes, 0.224 of the length from its ends, so they come closer together to the right."""
    P = []; y0, y1 = 0.276 * bar_len(0), 0.276 * bar_len(7); a = math.degrees(math.atan2(y0 - y1, 7 * BARD)); ym = (y0 + y1) / 2; H = 0.0200
    for s in (-1, 1): P.append(k.beech(hl.box("rail", (0.258, 0.0140, H), (0, s * ym, H / 2), None, None, 0.0016, 2, (0, 0, -s * a), grain="x"), 3 + s))
    for x in (-0.112, 0.112): w = 2 * (ym - s_(x, a)) - 0.0140; P.append(k.beech(hl.box("cross", (0.0160, w + 0.004, 0.0150), (x, 0, 0.0085), None, None, 0.0010, 1, grain="y"), 7))
    cols = ["kred", "korange", "kyellow", "kgreen", "kteal", "kblue", "kpurple", "kred"]; zb = H + 0.0020
    for i in range(BARN):
        x = BAR0 + i * BARD; L = bar_len(i); P.append(k.c(hl.box("bar", (BARW, L, 0.0032), (x, 0, zb + 0.0016), None, None, 0.0007, 1), cols[i]))
        for s in (-1, 1): P += [k.c(hl.cyl("felt", 0.0042, 0.0022, (x, s * 0.276 * L, H - 0.0001), None, None, 0, 10), "kfelt"), k.c(hl.cyl("pin", 0.0034, 0.0016, (x, s * 0.276 * L, zb + 0.0031), None, None, 0.0006, 12), "ksteel")]
    cc = [((0.262, 2 * y0 + 0.012, H), (0, 0, H / 2 + GAP))]
    for j in range(4): x = BAR0 + (2 * j + 0.5) * BARD; cc.append(((2 * BARD, (bar_len(2 * j) + bar_len(2 * j + 1)) / 2, 0.0052), (x, 0, zb + 0.0006 + GAP)))
    return k.one(root, P, "xylophone", 0.62, "metal", "xylophone", cols=cc, behavior="toys", toy="xylophone", bars={"x0": BAR0, "dx": BARD, "n": BARN})
def s_(x, a): return x * math.tan(RAD(a))

def mallet(ctx, k, root, **_):
    L, r, R = 0.165, 0.0028, 0.0105; P = [k.beech(hl.cyl("stick", r, L, (0, 0, 0), None, None, 0.0006, 12, axis="x"), 2), k.c(blob("head", R, (0, 0, 0), 18), "kred")]; a = math.asin((R - r) / L); o = bake(hl.join([bake(p) for p in P], "mallet"))
    o.data.transform(Matrix.Translation((-L / 2, 0, R)) @ Matrix.Rotation(a, 4, "Y")); o.data.update(); return k.one(root, [o], "mallet", 0.012, "wood", "mallet", rolls=True)

def trophy(ctx, k, root, **_):
    P = [k.c(hl.box("base", (0.060, 0.045, 0.024), (0, 0, 0.012), None, None, 0.0015, 2), "kblack")]; p = k.pic(k.c(hl.box("plate", (0.050, 0.0008, 0.0183), (0, -0.0228, 0.0120), None, None, 0.0002, 1), "kgold"), "trophy", "-y"); P.append(p)
    cup = hl.lathe("cup", [(0, 0), (0.0170, 0), (0.0175, 0.0020), (0.0110, 0.0060), (0.0050, 0.0130), (0.0043, 0.0220), (0.0075, 0.0265), (0.0045, 0.0300), (0.0120, 0.0360), (0.0225, 0.0480), (0.0275, 0.0640), (0.0290, 0.0860), (0.0305, 0.0930), (0.0290, 0.0932), (0.0270, 0.0860), (0.0255, 0.0650), (0.0200, 0.0500), (0.0090, 0.0410), (0, 0.0395)], (0, 0, 0), None, None, 36, steps=2, smooth_profile=False); parts = [cup]
    for s in (-1, 1): parts.append(hl.tube("ear", hl.catmull([(s * 0.0270, 0, 0.0800), (s * 0.0400, 0, 0.0830), (s * 0.0440, 0, 0.0700), (s * 0.0350, 0, 0.0560), (s * 0.0250, 0, 0.0530)], 4), 0.0021, n=8))
    c = k.c(bake(hl.join([bake(x) for x in parts], "cup")), "kgold"); c.data.transform(Matrix.Translation((0, 0, 0.0236)) @ Matrix.Rotation(RAD(2.0), 4, "Y") @ Matrix.Rotation(RAD(11), 4, "Z")); c.data.update(); P.append(c)          # glued on by a camp counselor, not quite straight
    return k.one(root, P, "trophy", 0.095, "plastic", "trophy", cols=[((0.060, 0.045, 0.024), (0, 0, 0.012 + GAP)), ((0.030, 0.030, 0.034), (0.0008, 0, 0.041)), ((0.086, 0.050, 0.058), (0.0024, 0, 0.087))], com=[0, 0, 0.040])

def magbox(ctx, k, root, **_):
    W, H, t = 0.112, 0.038, 0.0008; w = W / 2; P = []; T = lambda n, s, p, rot=(0, 0, 0): k.c(hl.box(n, s, p, None, None, 0.0002, 1, rot), "kboard")
    top = k.pic(T("front", (W, W, t), (0, 0, H - t / 2)), "magbox", "z"); P += [top, k.pic(T("back", (W, W, t), (0, 0, t / 2)), "c_kpaper", "-z")]
    for s in (-1, 1): P.append(k.c(T("side", (W, t, H - 2 * t), (0, s * (w - t / 2), H / 2)), "kpaper", faces=(lambda n, c, s=s: n[:, 1] * s > 0.5)))
    P.append(k.c(T("end", (t, W - 2 * t, H - 2 * t), (-w + t / 2, 0, H / 2)), "kpaper", faces=lambda n, c: n[:, 0] < -0.5)); a = 24; L = H - 0.002                      # flap on the upper edge of the open end, bent up, its tuck bent down
    P.append(T("flap", (L, W - 0.002, t), (w + L / 2 * math.cos(RAD(a)), 0, H - t / 2 + L / 2 * math.sin(RAD(a))), (0, -a, 0))); e = (w + L * math.cos(RAD(a)), H - t / 2 + L * math.sin(RAD(a))); b = -38; P.append(T("tuck", (0.014, W - 0.010, t), (e[0] + 0.007 * math.cos(RAD(b)), 0, e[1] + 0.007 * math.sin(RAD(b))), (0, -b, 0)))
    for s, q in ((-1, 58), (1, 30)): P.append(T("ear", (0.022, t, H - 0.004), (w + 0.011 * math.cos(RAD(q)), s * (w - t / 2 + 0.011 * math.sin(RAD(q))), H / 2), (0, 0, s * q)))
    c = 0.002; return k.one(root, P, "magnifier_box", 0.024, "cardboard", "box of the magnifying glass", cols=[((W, W, c), (0, 0, c / 2 + GAP)), ((W, W, c), (0, 0, H - c / 2 + GAP)), ((W, c, H), (0, w - c / 2, H / 2 + GAP)), ((W, c, H), (0, -w + c / 2, H / 2 + GAP)), ((c, W, H), (-w + c / 2, 0, H / 2 + GAP))])

def snail(ctx, k, root, **_):
    R, r, N, n = 0.0117, 0.0049, 3.4, 10; G = []; m = 44                                # every turn doubles: whorls touch when r = R / 3, a little more lets them grow together
    for i in range(m + 1):
        q = i / m; f = 2 ** ((q - 1) * N); th = q * N * 2 * math.pi; e = r * f * (1 + 0.22 * max(0, (q - 0.95) / 0.05)); c = Vector((R * f * math.cos(th), R * f * math.sin(th), 0.62 * R * (1 - f))); u = Vector((math.cos(th), math.sin(th), 0)); G.append([tuple(c + u * e * math.cos(p) * 1.02 + Vector((0, 0, 1)) * e * math.sin(p)) for p in np.arange(n) / n * 2 * math.pi])
    o = k.scrap(loft("shell", G, angle=70), "snail", 0.060); return k.one(root, [o], "snail_shell", 0.0014, "ceramic", "snail shell", rolls=True)

def stone(ctx, k, root, n=0, **_):
    s = [(0.0200, 0.0155, 0.0098), (0.0140, 0.0122, 0.0092), (0.0115, 0.0098, 0.0080), (0.0170, 0.0105, 0.0066), (0.0150, 0.0142, 0.0050)][n % 5]; o = bake(blob("stone", 1, (0, 0, 0), 18, s)); c = coords(o); c = c * (1 + 0.075 * noise(c, 70, 4 + n))[:, None]; set_coords(o, c); press(o, 0.0006); hl.smooth(o, 180); k.scrap(o, ["stone_a", "stone_b"][n % 2], 0.060); return k.one(root, [o], "stone", 4.19 * s[0] * s[1] * s[2] * 2650, "stone", "pebble", rolls=True)

def stick(ctx, k, root, L=0.24, **_):
    x = np.linspace(-L / 2, L / 2, 11); r = 0.0058 - 0.0022 * (x / L + 0.5); y = 0.0065 * np.sin(x * 21 + 1) + 0.002 * np.sin(x * 60); z = r + 0.0014 * (1 + np.sin(x * 33)); P = [k.scrap(hl.sweep("stick", [tuple(p) for p in np.stack([x, y, z], 1)], hl.circle(0.0050, 9), scale=[float(q / 0.0050 * (1 + 0.10 * math.sin(i * 2.4))) for i, q in enumerate(r)]), "bark", 0.060)]
    i = 6; b = Vector((x[i], y[i], z[i])); P.append(k.scrap(hl.sweep("twig", [tuple(b), tuple(b + Vector((0.010, 0.014, 0.002))), tuple(b + Vector((0.016, 0.026, 0.003)))], hl.circle(0.0024, 7), scale=[1, 0.9, 0.8]), "bark", 0.060)); return k.one(root, P, "stick", 0.0085, "wood", "good stick", rolls=True)

def top(ctx, k, root, **_):
    pr = [(0, 0), (0.0020, 0.0014), (0.0050, 0.0070), (0.0150, 0.0145), (0.0215, 0.0205), (0.0218, 0.0245), (0.0150, 0.0290), (0.0050, 0.0315), (0.0034, 0.0360), (0.0032, 0.0480), (0, 0.0486)]; o = bake(hl.lathe("top", pr, (0, 0, 0), None, None, 36, steps=2, smooth_profile=False)); k.c(o, "kbeech"); r = lambda c: np.hypot(c[:, 0], c[:, 1]); k.c(o, "kred", faces=lambda n, c: (c[:, 2] > 0.0145) & (c[:, 2] < 0.0246)); k.c(o, "kyellow", faces=lambda n, c: (c[:, 2] >= 0.0246) & (r(c) > 0.0095) & (c[:, 2] < 0.031))
    # lies on its rim (r 21.8, z 24.5) and on the end of the handle (r 3.2, z 48.4)
    a = math.pi - math.atan2(0.0239, 0.0186); o.data.transform(Matrix.Rotation(a, 4, "Y")); o.data.update(); center(o); return k.one(root, [o], "spinning_top", 0.018, "wood", "spinning top", rolls=True, behavior="toys", toy="top", axis=[round(math.sin(a), 5), 0.0, round(math.cos(a), 5)])

def yoyo(ctx, k, root, **_):
    pr = [(0, 0.0014), (0.0070, 0.0014), (0.0240, 0.0030), (0.0278, 0.0052), (0.0285, 0.0085), (0.0270, 0.0118), (0.0160, 0.0142), (0, 0.0148)]; P = [k.c(hl.lathe("half", pr, (0, 0, 0.0148), None, None, 40, steps=2, smooth_profile=False), "kblue"), k.c(hl.lathe("half", [(r, -z) for r, z in pr[::-1]], (0, 0, 0.0148), None, None, 40, steps=2, smooth_profile=False), "kblue"), k.c(hl.cyl("coil", 0.0120, 0.0030, (0, 0, 0.0133), None, None, 0.0004, 20), "kcream")]
    w = [(0.0120 * math.cos(-0.3), 0.0120 * math.sin(-0.3), 0.0148), (0.034, 0.004, 0.0100), (0.050, 0.018, 0.0018), (0.040, 0.046, 0.0010), (0.006, 0.050, 0.0010), (-0.026, 0.044, 0.0010), (-0.052, 0.056, 0.0010), (-0.060, 0.072, 0.0010), (-0.046, 0.079, 0.0010), (-0.043, 0.066, 0.0010), (-0.053, 0.057, 0.0024)]; P.append(k.c(hl.tube("string", hl.catmull(w, 4), 0.0007, n=5), "kcream"))
    return k.one(root, P, "yoyo", 0.052, "plastic", "yo-yo", cols=[((0.040, 0.054, 0.0272), (0, 0, 0.0142 + GAP)), ((0.054, 0.040, 0.0272), (0, 0, 0.0142 + GAP))], rolls=True)

def feather(ctx, k, root, **_):
    L = 0.105; v = np.linspace(0, 1, 15); w = 0.0115 * np.sin(np.pi * np.clip((v - 0.16) / 0.84, 0, 1) ** 0.75) ** 0.6; bend = 0.013 * (v - 0.5) ** 2 * 4; g = []
    for i, q in enumerate(v): ww = max(w[i], 0.0004); g.append([(bend[i] + ww * a * (0.80 if a < 0 else 1.1), (q - 0.5) * L, 0.0006 + 0.010 * (2 * q - 1) ** 2 * 0.35 + 0.0016 * abs(a)) for a in (-1, -0.5, 0, 0.5, 1)])
    P = [k.c(sheet("vane", g, t=0.0003, angle=50), "kblue")]; P[0] = k.c(P[0], "kwhite", faces=lambda n, c: c[:, 1] > L * 0.43); P.append(k.c(hl.tube("quill", [(bend[i], (q - 0.5) * L, 0.0009 + 0.0035 * (2 * q - 1) ** 2) for i, q in enumerate(v)], 0.0006, n=5), "kdark")); return k.one(root, P, "feather", 0.0004, "paper", "jay feather", cols=[((0.022, L, 0.0030), (0.004, 0, 0.0015 + GAP))])

build = assembler({"xylophone": xylophone, "mallet": mallet, "trophy": trophy, "magbox": magbox, "snail": snail, "stone": stone, "stick": stick, "top": top, "yoyo": yoyo, "feather": feather}, "toy_")
