"""Cards and prints. kind = business (n = 0 plumber, 1 dentist, 2 hairdresser), postcard (n = 0 beach, 1 hill, 2 autumn; back=True: writing up), photo (n = 0..2), gift, loyalty, id (library card), bank."""
import random
import hl
from desk_common import dogear, limp, prop, rest, size_of, slab, reading
META = {"id": "card", "size": [0.089, 0.051, 0.002], "room": "f1_kitchen"}
KIND = {"business": (["biz_0", "biz_1", "biz_2"], "paper", 0.0004, 0.0, 0.0016, "business card"), "postcard": (["post_0", "post_1", "post_2"], "post_back", 0.0004, 0.0, 0.0050, "postcard"), "photo": (["photo_0", "photo_1", "photo_2"], "paper_big", 0.00028, 0.0, 0.0042, "photo"), "gift": (["gift"], "p_offwhite", 0.00076, 0.0032, 0.0050, "gift card"), "loyalty": (["loyal"], "paper", 0.0004, 0.0, 0.0016, "coffee card"), "id": (["libcard"], "p_white", 0.00076, 0.0032, 0.0050, "library card"), "bank": (["bank"], "p_offwhite", 0.00076, 0.0032, 0.0050, "bank card")}

def build(ctx, seed=0, kind="business", n=0, back=False):
    root = ctx.root("card"); fronts, bk, t, r, mass, name = KIND[kind]; c = fronts[n % len(fronts)]; w, h = size_of(c); q = random.Random(seed * 5 + n); stiff = r > 0; under = limp(seed + n, 0.00005 if stiff else 0.0003, 20); bow = q.uniform(0.0002, 0.0006) if stiff else q.uniform(0.0008, 0.0030) * w / 0.09; ear = [(sx * w / 2, sy * h / 2, w * 0.10, 0 if stiff else q.choice((0, 0, 0.0012, 0.0022))) for sx in (-1, 1) for sy in (-1, 1)]
    def fn(x, y):
        z = bow * (x / w * 2) ** 2 + under(x, y)
        for cx, cy, s, l in ear: z = dogear(x, y, z, cx, cy, s, l)
        return x, y, z
    a, b = (bk, c) if back else (c, bk); o = slab(ctx, "card", w, h, a, b, "p_offwhite" if stiff else "paper", t=t, fn=fn, nx=8, ny=6, r=r); rest(o); o.parent = root; ctx.col(root, (w - 0.002, h - 0.002, 0.0011), (0, 0, 0.0007)); return prop(ctx, root, mass, "plastic" if stiff else "paper", name, **({} if stiff else {"behavior": "use_target"}), **reading(0.28, 66, -0.07))
