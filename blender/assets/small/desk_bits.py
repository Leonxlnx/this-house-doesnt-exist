"""The tiny leftovers of a desk or a kitchen drawer. kind = shaving (curl from a pencil sharpener, n = 0 yellow, 1 red, 2 blue paint), scrap (torn off strip of paper, n = 0..2), wrapper (chewing gum foil),
twist_tie, bread_clip, sticky_ball (crumpled sticky note), corner (torn off corner of an envelope); shavings: SET of 5 curls and a broken lead under a sharpener."""
import math, random
import numpy as np
import hl
from desk_common import bend, cell, child, limp, noise2, np_mesh, paint, pick, prop, rest, slab
META = {"id": "desk_bits", "size": [0.016, 0.016, 0.004], "room": "f2_office"}

def shaving(ctx, root, n=0, seed=0):
    """A thin cone of cedar, open on one side, with the scallops of paint at its rim. Two skins, because it is seen from both sides."""
    r = random.Random(seed * 7 + n); k = 22; turn = math.radians(r.uniform(230, 330)); ri, ro = 0.0021, r.uniform(0.0058, 0.0078); rise = r.uniform(0.45, 0.85); V, F, UV = [], [], []; paint_ = pick(["p_yellow", "p_red", "p_blue"], n)
    for side in (0, 1):
        for q, base in ((0.0, ri), (0.80, None), (1.0, None)):
            for i in range(k + 1):
                a = turn * i / k; scal = 0.0005 * abs(math.sin(i * math.pi / 3.7)); R = base or (ri + (ro - ri) * q + scal * (1 if q == 1 else 0.7)); z = (ro - R) * rise + 0.0011 * i / k + 0.00016 * side; V.append((R * math.cos(a), R * math.sin(a), z))
    row = k + 1
    for side in (0, 1):
        for b in (0, 1):
            for i in range(k):
                o = side * 3 * row; f = [o + b * row + i, o + (b + 1) * row + i, o + (b + 1) * row + i + 1, o + b * row + i + 1]; f = f if side else f[::-1]; F.append(f); sw = "cedar" if b == 0 or side == 0 else paint_
                UV += [cell(sw, 0.15 + 0.7 * ((v % row) / k), 0.2 + 0.5 * ((v // row) % 3) / 2) for v in f]
    o = rest(np_mesh("shaving", V, F, UV, ctx.mat("dsk_atlas"), None, 60)); o.parent = root; H = max(v.co.z for v in o.data.vertices); ctx.col(root, (ro * 1.7, ro * 1.7, max(H, 0.0012)), (0, 0, max(H, 0.0012) / 2)); return prop(ctx, root, 0.0001, "paper", "pencil shaving")

def scrap(ctx, root, n=0, seed=0, corner=False):
    """A torn strip: one long edge is ragged, both ends curl a little."""
    r = random.Random(seed * 5 + n); w, h = [(0.074, 0.021), (0.052, 0.030), (0.098, 0.016)][n % 3] if not corner else (0.046, 0.034); c = pick(["page_ruled", "sheet_1", "paper_big"], n) if not corner else "env_0"; u0, v0 = (r.uniform(0.1, 0.5), r.uniform(0.3, 0.7)) if not corner else (0.80, 0.68); u = limp(seed + n, 0.0006, 30)
    def fn(x, y):
        t = np.clip(0.5 - y / h, 0, 1); jag = 0.0022 * noise2(x, 0 * x, 190, seed) + 0.0011 * noise2(x, 0 * x, 520, seed + 1); cut = 0.42 * h * np.clip(0.5 - x / w, 0, 1) if corner else 0; return x + 0.0006 * noise2(y, x, 260, seed), y + t ** 3 * (jag + cut), u(x, y) + 0.0030 * np.abs(x / w * 2) ** 3 * (1 + 0.5 * noise2(x, y, 40, seed))
    o = slab(ctx, "scrap", w, h, c, "paper", t=0.00012, fn=fn, nx=22, ny=4, crop=(u0, v0, min(1, u0 + w / 0.216), min(1, v0 + h / 0.279)) if not corner else (0.80, 0.66, 1, 1)); rest(o); o.parent = root; ctx.col(root, (w * 0.86, h * 0.8, 0.0011), (0, 0, 0.0006)); return prop(ctx, root, 0.0002, "paper", "scrap of paper")

def wrapper(ctx, root, n=0, seed=0):
    """Gum foil, folded twice and opened again: sharp little creases."""
    f = bend([(-0.012, 11, 0.0006), (0.013, 17, 0.0006), (0.024, -13, 0.0006)], None, 0.09)       # both ends rise, the middle lies on the table
    def fn(x, y): X, Z = f(x); return X, y, Z + 0.0009 * np.abs(noise2(x, y, 130, seed)) + 0.0005 * noise2(x, y, 300, seed + 2)
    o = slab(ctx, "wrapper", 0.071, 0.019, "m_alu", "paper", "paper", 0.00008, fn, nx=26, ny=7, angle=18); rest(o); o.parent = root; H = max(v.co.z for v in o.data.vertices); ctx.col(root, (0.060, 0.018, max(0.0012, H * 0.6)), (0, 0, max(0.0012, H * 0.6) / 2)); return prop(ctx, root, 0.0004, "paper", "gum wrapper")

def twist_tie(ctx, root, n=0, seed=0):
    r = random.Random(seed + n); p = [(-0.046, 0.004, 0.0006), (-0.030, -0.002, 0.0006), (-0.014, 0.0035, 0.0012), (-0.004, 0.0060, 0.0024), (0.002, 0.0010, 0.0030), (-0.003, -0.0035, 0.0018), (-0.010, 0.0010, 0.0010), (0.006, 0.0050, 0.0014), (0.022, r.uniform(-0.006, 0.008), 0.0008), (0.041, r.uniform(-0.012, 0.012), 0.0006)]
    o = hl.sweep("tie", hl.catmull(p, 4), hl.rounded_rect(0.0036, 0.0005, 0.0002, 1), up=(0, 0, 1)); paint(ctx, o, pick(["p_green", "p_white", "p_red"], n)); rest(o); o.parent = root; ctx.col(root, (0.078, 0.011, 0.0026), (-0.002, 0.001, 0.0013)); return prop(ctx, root, 0.0004, "paper", "twist tie")

def bread_clip(ctx, root, n=0, seed=0):
    out = [(-0.0110, -0.0100), (0.0110, -0.0100), (0.0110, 0.0085), (0.0092, 0.0110), (0.0034, 0.0110), (0.0022, 0.0092), (0.0032, 0.0066), (0.0042, 0.0026), (0.0030, -0.0006), (0.0000, -0.0018), (-0.0030, -0.0006), (-0.0042, 0.0026), (-0.0032, 0.0066), (-0.0022, 0.0092), (-0.0034, 0.0110), (-0.0092, 0.0110), (-0.0110, 0.0085)]
    o = hl.extrude("clip", out, 0.0010, (0, 0, 0), None, None, 0.0002, 1); paint(ctx, o, pick(["p_lightblue", "p_white", "p_orange", "p_green"], n)); rest(o); o.parent = root; ctx.col(root, (0.022, 0.021, 0.0011), (0, 0.0005, 0.0006)); return prop(ctx, root, 0.0005, "plastic", "bread clip")

def build(ctx, seed=0, kind="scrap", n=0):
    root = ctx.root("desk_bits"); r = random.Random(seed * 3 + n)
    if kind == "sticky_ball": from sheet import ball; return ball(ctx, root, f"sticky_{n % 6}", seed + 11, 0.0125, 0.0008, "crumpled note")
    if kind == "corner": return scrap(ctx, root, 0, seed, True)
    if kind != "shavings": return {"shaving": shaving, "scrap": scrap, "wrapper": wrapper, "twist_tie": twist_tie, "bread_clip": bread_clip}[kind](ctx, root, n, seed)
    at = []
    for i in range(5):
        for t in range(300):
            a, d = r.uniform(0, 6.28), r.random() ** 0.8 * (0.026 + 0.0001 * t); x, y = d * math.cos(a) * 1.3, d * math.sin(a)
            if all(math.hypot(x - X, y - Y) > 0.0185 for X, Y in at): break
        at.append((x, y)); shaving(ctx, child(ctx, root, f"curl_{i}", (x, y, 0), (0, 0, r.uniform(0, 360))), n, seed + i)
    c = child(ctx, root, "lead", (0.031, -0.024, 0), (0, 0, 35)); o = hl.lathe("lead", [(0, 0), (0.0002, 0), (0.0010, 0.0042), (0.0009, 0.0050), (0, 0.0052)], n=10, axis="x"); paint(ctx, o, "graphite"); rest(o); o.parent = c; ctx.col(c, (0.0052, 0.0020, 0.0020), (0.0026, 0, 0.0010)); prop(ctx, c, 0.0001, "stone", "broken pencil lead"); return root
