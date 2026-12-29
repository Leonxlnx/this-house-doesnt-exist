"""Letters. kind = envelope (n = 0 handwritten, 1 gas bill, 2 bank, 3 greeting card, 4 torn open, 5 kraft mailer) or stack (a SET: what came today, fanned).
Lies on its back, address up, the flap is below."""
import math, random
import numpy as np
import hl
from desk_common import bend, cell, child, dogear, join, limp, noise2, np_mesh, prop, rest, slab, reading
META = {"id": "mail", "size": [0.241, 0.105, 0.003], "room": "f1_kitchen"}

FORM = {0: (0.241, 0.105, 0.0014, 0.008), 1: (0.241, 0.105, 0.0012, 0.007), 2: (0.241, 0.105, 0.0018, 0.009), 3: (0.184, 0.133, 0.0026, 0.016), 4: (0.241, 0.105, 0.0010, 0.006), 5: (0.230, 0.150, 0.0100, 0.072)}

def envelope(ctx, root, n, seed=0, thick=None):
    n %= 6; r = random.Random(seed * 7 + n); w, h, t, mass = FORM[n]; flap = "kraft" if n == 5 else {3: "p_sage"}.get(n, "paper_big"); bow = r.uniform(-1, 1); amp = 0.0006 if n < 5 else 0.0012
    under = limp(seed * 5 + n, amp * 0.6, 11)
    def fn(x, y): z = under(x, y) + 0.0022 * max(bow, 0) * (x / w * 2) ** 2 + 0.0014 * max(-bow, 0) * (y / h * 2) ** 2; z = dogear(x, y, z, w / 2, -h / 2, 0.030, 0.0035 * r_ear); return x, y, z
    r_ear = r.choice((0, 0.4, 1.0)); inner = 0.94 if n != 5 else 0.90
    def th(x, y):                                                              # what is inside does not reach the edges
        u, v = np.abs(x) / (w / 2) / inner, np.abs(y) / (h / 2) / inner; k = np.clip(1 - u ** 10, 0, 1) * np.clip(1 - v ** 8, 0, 1); return 0.0003 + (t - 0.0003) * k ** (0.5 if n == 5 else 0.7) * (1 + 0.10 * noise2(x, y, 26, seed + 3))
    P = []
    if n == 4:                                                                 # torn open along the top: the letter looks out, the rim is ragged
        rag = lambda x: 0.0016 * noise2(x, x * 0, 160, 5) + 0.0024 * noise2(x, x * 0, 45, 6)
        def body(x, y): X, Y, Z = fn(x, y); top = np.clip((y / h * 2 - 0.55) / 0.45, 0, 1); return X, Y - top * (0.0035 + rag(x)), Z
        P.append(slab(ctx, "back", w, h, "paper_big", flap, t=0.00025, fn=body, nx=26, ny=6))
        def lid(x, y): X, Y, Z = body(x, y); return X, Y, Z + th(x, y) + 0.0016 * np.clip((y / h * 2 - 0.2) / 0.8, 0, 1) ** 2 * (1 - (x / w * 2) ** 2)
        P.append(slab(ctx, "front", w, h, "env_4", "paper_big", t=0.00025, fn=lid, nx=26, ny=6))
        P.append(slab(ctx, "letter", w - 0.026, 0.094, "paper_big", "paper_big", "pages", t=0.0007, fn=lambda x, y: (x + 0.004, y * 1.0 + 0.0125 + 0.02 * x, 0.0007 + under(x, y) + 0.0004), nx=6, ny=3, lines=True))
    else:
        P.append(slab(ctx, "envelope", w, h, f"env_{n}", flap, t=t, fn=fn, th=th, nx=12, ny=8, r=0.004 if n != 5 else 0.007))
    if n != 5:                                                                 # flap and side seams on the back
        lo = h * 0.10; pts = [(-w / 2 + 0.002, h / 2 - 0.002), (w / 2 - 0.002, h / 2 - 0.002), (w * 0.10, -lo), (w * 0.06, -lo - 0.004), (-w * 0.06, -lo - 0.004), (-w * 0.10, -lo)]; pts = pts[::-1]; z = np.stack(fn(np.array([p[0] for p in pts]), np.array([p[1] for p in pts])), -1); V = [(a, b, c - 0.00035) for a, b, c in z]
        N = len(V); cx, cy, cz = np.mean(np.array(V), axis=0); V.append((cx, cy + 0.01, float(fn(np.array(0.0), np.array(0.0))[2]) - 0.00035)); F = [[i, (i + 1) % N, N] for i in range(N)]; UV = [cell("paper" if n != 3 else "p_sage", 0.5 + V[k][0], 0.5 + V[k][1]) for f in F for k in f]; P.append(np_mesh("flap", V, F, UV, ctx.mat("dsk_atlas")))
    else:                                                                      # flattened seam and the rolled end of the mailer
        P.append(slab(ctx, "seam", 0.018, h - 0.016, "kraft", "kraft", "kraft", t=0.0003, fn=lambda x, y: (x + 0.095, y, fn(x + 0.095, y)[2] + th(x + 0.095, y) + 0.0001), nx=2, ny=6))
    o = rest(join(P, "letter")); o.parent = root; q = thick or max(t, 0.0012); ctx.col(root, (w - 0.006, h - 0.006, q), (0, 0, q / 2 + (0 if thick else 0.0002))); return prop(ctx, root, mass, "cardboard" if n == 5 else "paper", {3: "card", 5: "small parcel"}.get(n, "letter"), behavior="use_target", **reading(0.36))

def stack(ctx, root, seed=0):
    r = random.Random(seed + 40); z = 0.0; order = [2, "flyer", 1, 0, 3, 4]
    for i, n in enumerate(order):
        a, x, y = r.uniform(-16, 16) + (4 if i % 2 else -5), r.uniform(-0.018, 0.018), r.uniform(-0.014, 0.014); c = child(ctx, root, f"mail_{i}", (x, y, z), (0, 0, a))
        if n == "flyer":
            under = limp(9, 0.0005, 12); o = slab(ctx, "flyer", 0.216, 0.140, "paper_big", "paper_big", t=0.0004, fn=lambda x, y: (x, y, under(x, y)), nx=6, ny=6); from desk_common import lay; lay(ctx, o, "flyer", "z", turn=1); o.parent = c; ctx.col(c, (0.210, 0.134, 0.0021), (0, 0, 0.00105)); prop(ctx, c, 0.012, "paper", "flyer", behavior="use_target", **reading(0.38)); z += 0.0022
        else: envelope(ctx, c, n, seed + i, FORM[n][2] + 0.0013); z += FORM[n][2] + 0.0014             # each collider reaches up to the next letter
    return root

def build(ctx, seed=0, kind="envelope", n=0):
    root = ctx.root("mail"); return stack(ctx, root, seed) if kind == "stack" else envelope(ctx, root, n, seed)
