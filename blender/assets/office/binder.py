"""Things with a spine for the office shelf. kind: binder (n = 0 MILL ST 2021-24, 1 MILL ST 2025-26, 2 QUARRY RD, 3 HOUSE), manual (Bridge Inspection Field Manual, tabs stick out), book (n = 0 Steel, Fatigue and Time, 1 Spreadsheets That Tell the Truth, 2 Teaching Music to the Restless).
pose: up (stands, spine to -Y, thickness along X), flat (lies, front cover up, spine to -Y). Origin: middle of the footprint. size(kind, n) = (thickness, depth, height) for the layout."""
import hl
from office_common import Kit, lay, math, prop, random
META = {"id": "binder", "size": [0.052, 0.262, 0.292], "room": "f2_office"}
BIND = (("sp_a", "p_soft", 0.052), ("sp_b", "p_blue", 0.052), ("sp_c", "p_white", 0.040), ("sp_d", "p_red", 0.052)); BOOKS = ((0.0290, "p_mid", "book_a"), (0.0235, "p_white", "book_b"), (0.0180, "p_blue", "book_c"))
MASS = {"binder": (2.3, 1.5, 1.1, 1.9), "manual": (1.7,), "book": (0.71, 0.48, 0.36)}

def size(kind, n=0): return (BIND[n % 4][2], 0.262, 0.292) if kind == "binder" else (0.044, 0.226, 0.279) if kind == "manual" else (BOOKS[n % 3][0], 0.170, 0.240)

def binder(ctx, k, n):
    cell, sw, _ = BIND[n % 4]; t, d, h = size("binder", n); c = 0.0028; r = k.rng
    for s in (-1, 1): k.box((s * t / 2, -d / 2 + 0.001, 0), (s * (t / 2 - c), d / 2, h), sw, 0.0012, 1)
    o = k.box((-t / 2, -d / 2, 0), (t / 2, -d / 2 + c, h), sw, 0.0012, 1); lay(k.ctx, o, cell, "-y"); full = (0.90, 0.55, 0.42, 0.78)[n % 4]; q = t - 2 * c - 0.002; w = q * full       # the sheets lie at the side of the front cover
    for i in range(3): k.box((-q / 2 + i * w / 3, -d / 2 + 0.018 + r.uniform(0, 0.003), 0.0065 + r.uniform(0, 0.002)), (-q / 2 + (i + 1) * w / 3 - 0.0003, -d / 2 + 0.234 + r.uniform(0, 0.004), 0.0065 + 0.2794), "paper_edge", 0.0003, 1)
    for z in (0.080, 0.150, 0.220): k.tube([(q * 0.42 * math.cos(a), -d / 2 + 0.024 + 0.019 * math.sin(a), z) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.0016, "steel", 6, closed=True)
    for i in range(3 if n != 2 else 1): k.box((-q / 2 + w * (0.2 + 0.3 * i), d / 2 - 0.032, 0.05 + 0.075 * i), (-q / 2 + w * (0.2 + 0.3 * i) + 0.0006, d / 2 - 0.004, 0.075 + 0.075 * i), ("p_yellow", "p_red", "p_green")[i], 0, 1)

def manual(ctx, k):
    t, d, h = size("manual"); d = 0.216; y0 = -0.113
    for s, c in ((1, "manual"), (-1, None)): o = k.box((s * t / 2, y0, 0), (s * (t / 2 - 0.0012), y0 + d, h), "p_orange", 0.0004, 1); (lay(ctx, o, c, "x") if c else None)
    o = k.box((-t / 2, y0 - 0.0006, 0), (t / 2, y0 + 0.0010, h), "p_orange", 0.0004, 1); lay(ctx, o, "sp_manual", "-y"); k.box((-t / 2 + 0.0020, y0 + 0.006, 0.002), (t / 2 - 0.0020, y0 + 0.209, h - 0.002), "paper_edge", 0.0008, 1)
    for i in range(9): c = ("p_yellow", "p_red", "p_blue", "p_green", "p_yellow", "p_orange", "p_blue", "p_red", "p_yellow")[i]; x = -t / 2 + 0.005 + i * 0.0042; k.box((x, y0 + 0.200, 0.020 + i * 0.026), (x + 0.0003, y0 + 0.2235 - 0.003 * (i % 3), 0.034 + i * 0.026), c, 0, 1)
    k.box((0.004, y0 + 0.150, h - 0.004), (0.0044, y0 + 0.166, h + 0.012), "p_yellow", 0, 1)

def book(ctx, k, n):
    t, sw, face = BOOKS[n % 3]; _, d, h = size("book", n); c = 0.0022 if n != 2 else 0.0006
    for s in (-1, 1):
        o = k.box((s * t / 2, -d / 2, 0), (s * (t / 2 - c), d / 2, h), sw, 0.0005, 1)
        if s > 0: lay(ctx, o, face, "x")
    o = k.box((-t / 2, -d / 2 - 0.0008, 0), (t / 2, -d / 2 + 0.0014, h), sw, 0.0006, 1); lay(ctx, o, "sp_books", "-y", rect=(-t / 2 - t * (n % 3), 0, -t / 2 - t * (n % 3) + 3 * t, h)); k.box((-t / 2 + c, -d / 2 + 0.001, 0.003), (t / 2 - c, d / 2 - 0.004, h - 0.003), "paper_edge", 0.0004, 1)

def build(ctx, seed=0, kind="binder", n=0, pose="up"):
    root = ctx.root(kind); k = Kit(ctx, seed); t, d, h = size(kind, n); {"binder": lambda: binder(ctx, k, n), "manual": lambda: manual(ctx, k), "book": lambda: book(ctx, k, n)}[kind]()
    o = k.done(kind, root)
    if pose == "flat":                                          # front cover (+X) up, the head of the book to -X
        o.data.transform(hl.Matrix.Translation((h / 2, 0, t / 2)) @ hl.Matrix.Rotation(math.radians(-90), 4, "Y")); o.data.update(); ctx.col(root, (h, d, t), (0, 0, t / 2))
    else: ctx.col(root, (t, d, h), (0, 0, h / 2))
    m = MASS[kind]; return prop(ctx, root, m[n % len(m)], "paper", {"binder": "binder", "manual": "field manual", "book": "book"}[kind])
