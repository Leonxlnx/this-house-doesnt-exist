"""Paper tissues. kind: cube (box 11.5 cm), flat (box 23 x 12 cm), crumpled (a used one). art 0 leaves, 1 waves. low=True: nearly empty box, no tissue pulled up."""
from garment_small_home_common import *
META = {"id": "tissues", "size": [0.115, 0.115, 0.19], "room": "f1_living"}

def pulled(k, z, seed, w0=0.052, H=0.075):
    """The tissue that stands in the slot: narrow and folded below, open like a sail above, two corners stick out."""
    r = random.Random(seed + 3); nx, ny = 34, 11; u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); f1, f2, f3 = (r.uniform(0, 6.28) for _ in range(3)); a, b = r.uniform(0.18, 0.32), r.uniform(0.70, 0.88)
    W = w0 * (1 + 0.75 * v ** 0.8); x = (u - 0.5) * W + 0.010 * v ** 1.5 * np.sin(6 * u + f3); fold = np.sin(2 * math.pi * 1.35 * u + f1 + 0.6 * v) + 0.55 * np.sin(2 * math.pi * 3.1 * u + f2 - 1.1 * v) * (1 - 0.5 * v); y = (0.0045 + 0.0165 * v ** 1.2) * fold + 0.016 * v ** 2 * math.sin(f1)
    top = 0.62 + 0.40 * np.exp(-((u - a) / 0.13) ** 2) + 0.30 * np.exp(-((u - b) / 0.10) ** 2) - 0.10 * np.exp(-((u - 0.5) / 0.09) ** 2); zz = z - 0.016 + (H + 0.016) * v * (top * v + 0.62 * (1 - v)); P = np.stack([x, y, zz], 2); n = noise(P.reshape(-1, 3), (70, 70, 34), seed + 9).reshape(P.shape[:2]); P[..., 1] += 0.0028 * n * v; P[..., 0] += 0.0022 * np.roll(n, 5, 1) * v
    return k.c(sheet("tissue", P, t=0.0005, angle=48), "white")

def build(ctx, seed=0, kind="cube", art=None, low=False):
    root = ctx.root("tissues"); k = Kit(ctx, seed); art = (seed % 2 if art is None else art) % 2
    if kind == "crumpled":
        o = cloth(shape("tissue_ball"), "tissue", k.sheet, 1000, 0.0004, angle=50, squash=0.95); pose(o, (0, 0, k.r.uniform(0, 360)), scale=0.72 + 0.10 * k.r.random()); center(o); k.c(o, "white"); join_at([o], "crumpled", root)
        return k.prop(root, 0.002, "paper", "tissue", friction=0.7)
    w, d, h = (0.115, 0.115, 0.127) if kind == "cube" else (0.230, 0.118, 0.074); pat = f"tissue{art}"; sub = lambda a, b: (0, 0, min(1, a / 0.115), min(1, b / 0.115)); P = []
    body = carton(k, "walls", (w, d, h), 0.0009, 0.03, bulge=0.0016 + 0.0012 * k.r.random(), seed=seed, skip="+z", at=(0, 0, GAP))
    for look, L in (("-y", w), ("y", w), ("x", d), ("-x", d)): k.pic(body, pat, look, sub=sub(L, h))
    if kind == "flat":                                  # the picture is 11.5 cm wide: the long sides take it twice
        for look in ("-y", "y"):
            for s in (0, 1): k.pic(body, pat, look, faces=lambda n, c, s=s, q=(-1 if look == "-y" else 1): (n[:, 1] * q > 0.5) & ((c[:, 0] > 0) == bool(s)), sub=(0, 0, 1, sub(d, h)[3]) if s else (1, 0, 0, sub(d, h)[3]))
    k.c(body, "white", faces=lambda n, c: n[:, 2] < -0.5); P.append(body)
    slot = superellipse(0.036 if kind == "cube" else 0.062, 0.021 if kind == "cube" else 0.026, 28, 2.4); top = hl.extrude("top", hl.rounded_rect(w - 0.0006, d - 0.0006, 0.0012, 1), 0.0007, (0, 0, h + GAP - 0.0007), k.sheet, None, 0, holes=[[tuple(p) for p in slot[::-1]]])
    k.pic(top, pat, "z", rect=(-w / 2, w / 2, -d / 2, d / 2)); k.c(top, "white", faces=lambda n, c: n[:, 2] < 0.5); P.append(top)
    film = k.r.uniform(0.0002, 0.0012); f = sheet("film", [[(x * w * 0.48, y * d * 0.44, h - 0.0016 - film * (1 - abs(y)) * 3 * (abs(y) < 0.9)) for x in np.linspace(-1, 1, 7)] for y in np.linspace(-1, 1, 7)]); P.append(k.c(f, "white" if not low else "lightgrey")); a_ = (0.027, 0.0034) if kind == "cube" else (0.050, 0.0042); sl = sheet("slit", [[(q * a_[0], s_ * a_[1] * max(0.02, 1 - q * q) ** 0.5, h - 0.0012) for q in np.linspace(-1, 1, 13)] for s_ in (-1, 0, 1)]); P.append(k.c(sl, "charcoal"))
    P = [hl.join(P, "box")]; c = coords(P[0]); hx = k.r.choice((-1, 1)); q = np.array([hx * w / 2, -d / 2 if k.r.random() < 0.6 else d / 2, h]); e = np.exp(-(np.linalg.norm(c - q, axis=1) / 0.017) ** 2)[:, None]; set_coords(P[0], c - e * np.sign(q) * [0.0052, 0.0044, 0.0062])        # one corner is bumped
    if not low: t = pulled(k, h, seed, 0.050 if kind == "cube" else 0.066, 0.070 if kind == "cube" else 0.056); pose(t, (0, 0, k.r.uniform(-9, 9)), (0, 0, -0.004)); P.append(t)
    join_at(P, "tissue_box", root); k.cols(root, ((w, d, h), (0, 0, GAP + h / 2)))
    return k.prop(root, (0.17 if kind == "cube" else 0.20) * (0.4 if low else 1), "cardboard", "tissue box", "compound", com=[0, 0, h * 0.4])
