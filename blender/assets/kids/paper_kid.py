"""Paper of the kid's room. kind: sheet (cell = bridge drawing in work, tooth letter, parking, stickers, blank ...; lies, one corner curls), wall (cell art_train, art_bug, art_dig, art_worm, log = reading log of the library, award: hangs on two strips of tape, origin = middle of the upper edge on the wall, front -Y),
card (birthday card 127 x 178, stands half open), snip (one scrap of cut paper, seed picks shape and colour). Behaviours of other lanes: use_paper, gadget_stuck."""
from kid_common import *
META = {"id": "paper_kid", "size": [0.28, 0.22, 0.004], "room": "f2_kid"}
NAMES = {"bridge": "drawing", "tooth": "letter to the tooth fairy", "log": "reading log", "award": "award", "art_dig": "drawing", "art_worm": "drawing", "parking": "parking sign", "stickers": "stickers", "art_train": "drawing", "art_bug": "drawing", "bugpage": "page"}
WORK = ["use_target", "use_paper"]

def sheet_(ctx, k, root, cell="bridge", curl=0.006, corner=1, fold=None, **_):
    w, h = mm(cell); o = leaf(k, "paper", w, h, cell, "blank" if MINE[cell] == "kid_print" else "c_kpaper", curl, corner, nx=max(5, round(w / 0.022)), ny=max(5, round(h / 0.022)), seed=k.seed, fold=fold); return k.one(root, [o], "paper", w * h * 0.09, "paper", NAMES.get(cell, "paper"), cols=[((w, h, 0.0014), (0, 0, 0.0007 + GAP))], behavior=WORK)

def wall(ctx, k, root, cell="art_train", tape=True, **_):
    w, h = mm(cell); r = k.r; u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 0, 11)); low = np.clip(-v - 0.45, 0, 1) / 0.55; out = 0.0010 + 0.0030 * np.sin(-v * math.pi) * (0.6 + 0.4 * np.cos(u * 2 + k.seed)) + (0.010 + 0.006 * r.random()) * low ** 2 * (0.75 + 0.35 * u * (1 if k.seed % 2 else -1))
    g = np.stack([u * w / 2, -out, v * h], 2); o = sheet("paper", g, t=0.00025, angle=60); al = lambda n, c: np.ones(len(n), bool); k.pic(o, "blank", "y", faces=al); P = [k.pic(o, cell, "-y", rect=(-w / 2, w / 2, -h, 0), faces=lambda n, c: n[:, 1] < -0.2)]
    if tape:
        for s in (-1, 1): a = -s * r.uniform(30, 56); P.append(k.c(hl.box("tape", (r.uniform(0.034, 0.048), 0.0002, 0.0180), (s * (w / 2 - 0.003), -0.0017, -0.004 + r.uniform(-0.002, 0.002)), None, None, 0, 1, (0, a, 0)), "ktape"))
    join_at([bake(p) for p in P], "paper", root); ctx.col(root, (w - 0.004, 0.0012, h - 0.004), (0, -0.0010, -h / 2)); ctx.hs(root, {"prop": True, "mass": round(w * h * 0.10, 5), "mat": "paper", "collider": "compound", "name": NAMES.get(cell, "drawing"), "behavior": ["gadget_stuck", "use_target"], "hang": [0, 0, 0], "grip": {"rot": [-14, 0, 0], "dist": 0.42, "right": 0.03, "up": round(0.5 * h - 0.06, 3), "upright": True}}); return root

def card(ctx, k, root, **_):
    """The fold stands at -x. Front panel turned 10 degrees to the viewer, back panel 42 degrees away."""
    w, h = mm("card_front"); P = []
    for a, front in ((-10, True), (42, False)):
        c, s = math.cos(RAD(a)), math.sin(RAD(a)); z = np.linspace(0, h, 6); x = np.linspace(0, 1, 7); bow = 0.0030 * np.sin(np.pi * x) * (1 if front else -1); g = np.stack([np.stack([-w / 2 + c * x * w - s * bow, s * x * w + c * bow, 0 * x + q], 1) for q in z]); o = sheet("panel", g, t=0.0005, angle=60); al = lambda n, q: np.ones(len(n), bool); k.pic(o, "blank", "y", faces=al)
        if front: k.pic(o, "card_front", "-y", faces=lambda n, q: n[:, 1] < -0.5); k.pic(o, "card_in", "y", faces=lambda n, q: n[:, 1] > 0.5, sub=(0, 0, 0.5, 1))
        else: k.pic(o, "card_in", "-y", faces=lambda n, q: n[:, 1] < -0.5, sub=(0.5, 0, 1, 1))
        P.append(o)
    ca, sa, cb, sb = math.cos(RAD(-10)), math.sin(RAD(-10)), math.cos(RAD(42)), math.sin(RAD(42)); return k.one(root, P, "birthday_card", 0.011, "paper", "birthday card", cols=[((w, 0.0020, h), (-w / 2 + ca * w / 2, sa * w / 2, h / 2 + GAP), (0, 0, -10)), ((w, 0.0020, h), (-w / 2 + cb * w / 2, sb * w / 2, h / 2 + GAP), (0, 0, 42))])

def snip(ctx, k, root, **_):
    r = k.r; n = r.choice([3, 4, 4, 5]); R = r.uniform(0.006, 0.015); a0 = r.random() * 6; pts = [(R * r.uniform(0.6, 1.25) * math.cos(a0 + 2 * math.pi * i / n), R * r.uniform(0.35, 0.9) * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]; A = np.array(pts); q = np.linspace(0, 1, 4); V = [(0.0, 0.0, 0.0)] + [(x * t, y * t, 0.0) for t in q[1:] for x, y in A]; bend = r.uniform(0.0008, 0.0030) / R ** 2; V = np.array(V); V[:, 2] = bend * (V[:, 0] * math.cos(a0) + V[:, 1] * math.sin(a0)) ** 2; F = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)] + [[1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n] for j in range(2) for i in range(n)]
    t = 0.0002; m = len(V); W = np.concatenate([V + [0, 0, t], V]); F2 = F + [[i + m for i in f][::-1] for f in F] + [[1 + 2 * n + i, m + 1 + 2 * n + i, m + 1 + 2 * n + (i + 1) % n, 1 + 2 * n + (i + 1) % n] for i in range(n)]; o = np_mesh("snip", W, F2, [(W[i][0], W[i][1]) for f in F2 for i in f], angle=40); k.c(o, r.choice(["sred", "sblue", "syellow", "sgreen", "sorange", "spink", "kwhite"])); lo, hi = A.min(0), A.max(0)
    return k.one(root, [o], "scrap", 0.0001, "paper", "scrap of paper", cols=[((max(hi[0] - lo[0], 0.004), max(hi[1] - lo[1], 0.004), 0.0012), ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0006 + GAP))])

build = assembler({"sheet": sheet_, "wall": wall, "card": card, "snip": snip}, "paper_")
