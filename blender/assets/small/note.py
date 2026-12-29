"""Notes. kind = sticky (n = 0 plumber, 1 milk, 2 dentist, 3 wifi, 4 from mom, 5 library), pad (block of sticky notes), grocery (n = 0..1, torn from a pad), index (pancake recipe card), jotter (list pad).
stuck=True (sticky, grocery, index): hangs on a wall or fridge, origin = upper edge middle on the surface, front -Y. It sticks to what is behind it (rides on a door, peels off: behaviour gadget_stuck). grocery and index get a small magnet."""
import math, random
import numpy as np
import hl
from desk_common import bend, dogear, join, lay, limp, move, noise2, paint, prop, rest, size_of, slab, reading, PAPER as SHEET
META = {"id": "note", "size": [0.076, 0.076, 0.004], "room": "f1_kitchen"}
PAPER = ["paper_yellow", "p_pink", "p_lightblue", "p_sage", "paper_yellow", "p_orange"]

def build(ctx, seed=0, kind="sticky", n=0, stuck=False):
    root = ctx.root("note"); r = random.Random(seed * 3 + n); under = limp(seed + n, 0.0003, 22)
    if kind == "sticky":
        n %= 6; w = h = 0.0762; k = r.uniform(5, 13) if stuck else r.uniform(3, 7); f = bend((), lambda s: k * np.clip((0.022 - s) / 0.06, 0, 1) ** 0.8 * (1 if stuck else 1.2), 0.1, anchor=0.036); sk = r.uniform(-0.25, 0.25)
        def fn(x, y): Y, Z = f(y + sk * x * 0.4 * (y < 0.02)); return x, y + (Y - y) * 0.9, Z + under(x, y) * 0.4 * (y < 0.02)
        o = slab(ctx, "note", w, h, f"sticky_{n}", PAPER[n], PAPER[n], fn=fn, nx=5, ny=12); name = "note"; mass = 0.0009
    elif kind == "grocery":
        n %= 2; w, h = size_of(f"list_{n}"); rag = lambda x: 0.0009 * noise2(x, x * 0, 420, n + 2) + 0.0012 * noise2(x, x * 0, 90, n + 3); f = bend([(-0.002, r.uniform(8, 18), 0.002)], lambda s: 1.5 * np.sin(s * 14 + n), h + 0.02, anchor=h * 0.3 if stuck else -h * 0.3)
        def fn(x, y): Y, Z = f(y); return x, Y - np.where(y > h / 2 - 0.002, 0.0012 + rag(x), 0), np.abs(Z) * (1 if stuck else 0.6) + under(x, y)
        o = slab(ctx, "note", w, h, f"list_{n}", "paper_big", fn=fn, nx=24, ny=12); name = "shopping list"; mass = 0.0018
    elif kind == "index":
        w, h = size_of("index"); f = lambda x, y: (x, y, 0.0022 * (x / w * 2) ** 2 + under(x, y) * 0.5); o = slab(ctx, "note", w, h, "index", "paper_big", t=0.0003, fn=f, nx=8, ny=5); name = "recipe card"; mass = 0.0024
    elif kind == "pad":
        a = 0.0762; T = 0.0085 if seed % 2 else 0.0055; c = pick_pad(n); o = slab(ctx, "pad", a, a, c, c, c, t=T, fn=lambda x, y: (x + 0.0006 * np.sin(y * 60), y, 0 * x), th=lambda x, y: T + 0.0012 * np.clip(-y / a * 2, 0, 1) ** 3 * (0.6 + x / a), nx=4, ny=8); ctx.col(root, (a, a, T), (0, 0, T / 2)); rest(o); o.parent = root; return prop(ctx, root, 0.030, "paper", "sticky notes", behavior="use_notepad")
    else:                                                                      # jotter with a glued head
        w, h = size_of("jotter"); T = 0.0075; o = slab(ctx, "pad", w, h, "jotter", "board_grey", "pages", t=T, fn=lambda x, y: (x, y, 0 * x), th=lambda x, y: T + 0.0030 * np.clip((-y / h * 2 - 0.3) / 0.7, 0, 1) ** 2 * (1.0 + 0.8 * x / w), nx=6, ny=12, lines=True); head = hl.box("head", (w + 0.0006, 0.0016, T + 0.0006), (0, h / 2 + 0.0002, T / 2), None, None, 0.0003, 1); paint(ctx, head, "p_navy"); o = join([o, head], "pad"); rest(o); o.parent = root; ctx.col(root, (w, h, T), (0, 0, T / 2)); return prop(ctx, root, 0.095, "paper", "notepad", behavior="use_target", **reading(0.34))
    if not stuck: rest(o); o.parent = root; ctx.col(root, (w - 0.004, h - 0.004, 0.0012), (0, 0, 0.0008)); return prop(ctx, root, mass, "paper", name, behavior=["use_sticky", "use_target"] if kind == "sticky" else SHEET, **reading(0.30, 64, -0.07))
    rest(o); move(o, (0, -h / 2, 0.0002)); parts = [o]
    if kind != "sticky":
        c = ["p_red", "p_teal", "p_yellow"][seed % 3]; mg = hl.lathe("magnet", [(0, 0), (0.0095, 0), (0.0102, 0.0010), (0.0100, 0.0045), (0.0080, 0.0062), (0, 0.0066)], (r.uniform(-0.012, 0.012), -0.014, 0.0012), n=22); paint(ctx, mg, c); parts.append(mg)
    o = join(parts, "note"); move(o, (0, 0, 0), (90, 0, 0)); o.parent = root          # up the wall: the page's up (+Y) becomes +Z, its face looks to -Y
    ctx.col(root, (w - 0.004, 0.0012, h - 0.004), (0, -0.0012, -h / 2)); return prop(ctx, root, mass + (0 if kind == "sticky" else 0.006), "paper", name, behavior=["gadget_stuck", "use_sticky", "use_target"], hang=[0, 0, 0], **reading(0.30, -14, -0.07))

def pick_pad(n): return ["paper_yellow", "p_lightblue", "p_pink"][n % 3]
