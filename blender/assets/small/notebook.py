"""Notebooks. kind = spiral (n = 0 blue, 1 red, 2 green), composition, journal (n = 0 brown, 1 black leather, elastic band), legal (yellow pad, first page written). state = closed, open (spiral folded open on a written page, journal and composition lie open)."""
import math, random
import numpy as np
import hl
from desk_common import dogear, join, lay, limp, move, noise2, paint, prop, rest, slab, thin, use, reading
META = {"id": "notebook", "size": [0.203, 0.267, 0.014], "room": "f2_office"}

def coil(ctx, x, h, T, seed, pitch=0.0085, r=0.0062):
    """Wire spiral along Y: one helix with a kink of play, plus the punched holes read as small shadows where it dives in."""
    n = int((h - 0.016) / pitch); q = random.Random(seed); pts = [(x + r * math.cos(2 * math.pi * i / 7) * (1 + 0.03 * math.sin(i)), -h / 2 + 0.008 + pitch * i / 7, T / 2 + r * math.sin(2 * math.pi * i / 7)) for i in range(n * 7 + 1)]; o = hl.tube("coil", pts, 0.0006, n=4); return paint(ctx, o, "m_steel")

def build(ctx, seed=0, kind="spiral", n=0, state="closed"):
    root = ctx.root("notebook"); r = random.Random(seed + n); u = limp(seed, 0.0004, 8); parts = []; name = "notebook"
    if kind == "spiral":
        n %= 3; W, H, T = 0.203, 0.267, 0.0092; mass = 0.30; c = f"book_{n}"; ear = r.uniform(0.004, 0.011)
        if state == "open":                                                    # cover turned round to the back
            parts.append(slab(ctx, "cover", W, H, "board_grey", c, "board_grey", t=0.0005, fn=lambda x, y: (x, y, u(x, y) * 0.5), nx=6, ny=6)); parts.append(slab(ctx, "block", W - 0.004, H - 0.004, "page_note", "board_grey", "pages", fn=lambda x, y: (x, y, 0.0008 + 0 * x), th=lambda x, y: T - 0.001 + dogear(x, y, u(x, y), W / 2, -H / 2, 0.06, ear), nx=12, ny=12, lines=True, r=0.004))
        else:
            parts.append(slab(ctx, "back", W, H, "board_grey", "board_grey", "board_grey", t=0.0007, nx=1, ny=1, r=0.006)); parts.append(slab(ctx, "block", W - 0.003, H - 0.003, "page_ruled", "board_grey", "pages", fn=lambda x, y: (x, y, 0.0009 + 0 * x), th=lambda x, y: T - 0.0014 + u(x, y) * 0.4, nx=5, ny=5, lines=True, r=0.005)); parts.append(slab(ctx, "cover", W, H, c, "p_offwhite", "board_grey", t=0.0004, fn=lambda x, y: (x, y, dogear(x, y, T - 0.0002 + u(x, y) + 0.0016 * np.clip(x / W + 0.5, 0, 1) ** 2, W / 2, -H / 2, 0.07, ear)), nx=12, ny=12, r=0.006))
        parts.append(coil(ctx, -W / 2 + 0.0030, H, T, seed)); size = (W, H, T)
    elif kind == "legal":
        W, H, T, mass = 0.216, 0.298, 0.0075, 0.21; name = "legal pad"; curl = r.uniform(0.004, 0.010); parts.append(slab(ctx, "pad", W, H, "page_legal", "board_grey", "pages", th=lambda x, y: T + dogear(x, y, u(x, y), W / 2, -H / 2, 0.09, curl) * np.clip((0.40 - y / H) * 3, 0, 1), nx=12, ny=14, lines=True)); size = (W, H, T)
    else:
        comp = kind == "composition"; W, H, T, mass = (0.190, 0.248, 0.0115, 0.33) if comp else (0.140, 0.210, 0.0160, 0.31); n %= 2; name = "notebook" if comp else "journal"; cov = "book_comp" if comp else None; hide = "leather_cognac" if n == 0 else "leather_black"
        def skin(o):                                                           # leather in metres instead of the atlas
            hl.uv_box(o, "y", seed + 2); return use(ctx, o, hide)
        if state == "open":
            for s in (-1, 1):
                t0 = T * (0.42 if s < 0 else 0.55); f = lambda x, y, s=s, t0=t0: t0 * np.clip(((x * s) / W + 0.5) * 22, 0.2, 1) + 0.0050 * np.exp(-((x * s) / W + 0.42) ** 2 / 0.02) + u(x, y) * 0.6
                b = slab(ctx, "half", W - 0.004, H - 0.006, "page_ruled" if s > 0 else "page_note", "paper", "pages", fn=lambda x, y: (x, y, 0.0022 + 0 * x), th=f, nx=14, ny=6, lines=True, r=0.003); move(b, (s * (W - 0.003) / 2, 0, 0)); parts.append(b); c = slab(ctx, "cover", W, H, "board_grey", cov or "p_black", "p_black", t=0.0020, nx=1, ny=1, r=0.006); move(c, (s * W / 2, 0, 0)); parts.append(c if comp else skin(c))
            size = (W * 2, H, T * 0.55)
        else:
            a = slab(ctx, "back", W, H, "board_grey", "book_comp" if comp else "p_black", "p_black", t=0.0020, nx=1, ny=1, r=0.006); b = slab(ctx, "block", W - 0.008, H - 0.006, "page_ruled", "page_ruled", "pages", fn=lambda x, y: (x - 0.001, y, 0.0020 + 0 * x), th=lambda x, y: T - 0.004 + 0.0008 * noise2(x, y, 8, seed) * (x > 0), nx=6, ny=6, lines=True, r=0.004); lift = r.uniform(0.0005, 0.0030); c = slab(ctx, "cover", W, H, cov or "p_black", "board_grey", "p_black", t=0.0020, fn=lambda x, y: (x, y, T - 0.0020 + lift * np.clip(x / W + 0.5, 0, 1) ** 2 + u(x, y) * 0.3), nx=8, ny=8, r=0.006)
            sp = hl.sweep("spine", [(-W / 2 + 0.0008, -H / 2 + 0.0004, T / 2), (-W / 2 + 0.0008, H / 2 - 0.0004, T / 2)], hl.rounded_rect(0.0040, T - 0.0002, 0.0019, 3)); paint(ctx, sp, "p_black")
            if not comp: skin(a); skin(c); skin(sp); e = hl.box("elastic", (0.006, H + 0.0012, T + lift * 0.7 + 0.0012), (W / 2 - 0.016, 0, (T + lift * 0.7) / 2), None, None, 0.0004, 1); paint(ctx, e, "felt"); m = slab(ctx, "ribbon", 0.006, 0.040, "p_red", "p_red", "p_red", fn=lambda x, y: (x + 0.015 + 8 * (y + 0.02) ** 2, y - H / 2 - 0.012, 0.0046 - 0.0042 * np.clip((0.02 - y) / 0.03, 0, 1)), nx=1, ny=6); parts += [e, m]
            parts += [a, b, c, sp]; size = (W, H, T)
    o = rest(join(parts, "notebook")); o.parent = root; ctx.col(root, (size[0] - 0.002, size[1] - 0.002, size[2]), (0, 0, size[2] / 2)); return prop(ctx, root, mass, "paper", name, behavior="use_target", **reading(0.42))
