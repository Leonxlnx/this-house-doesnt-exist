"""Tape. kind = dispenser (desk dispenser, n = 0 black, 1 grey; heavy, stands), roll (painter's tape, n = 0 blue, 1 tan masking tape), washi (small patterned rolls, n = 0..3), clear (a loose refill roll). Rolls lie flat."""
import math, random
import numpy as np
import hl
from desk_common import bend, join, move, noise2, paint, pick, prop, rest, slab, use
META = {"id": "tape", "size": [0.145, 0.058, 0.058], "room": "f2_office"}

def ring(ctx, R, r, w, sw, core, loose_end=0.0, seed=0):
    """A roll lying flat: the wound tape is not quite even, the core is board."""
    t = 0.0016; q = random.Random(seed); d = [q.uniform(-0.0002, 0.0002) for _ in range(4)]; k = [(r + t, 0.0004), (r + t + 0.0004, 0)] + [(r + t + (R - r - t) * u, d[i] if d[i] > 0 else 0) for i, u in enumerate((0.3, 0.6, 0.85))] + [(R - 0.0002, 0.0001), (R, 0.0006), (R + 0.0001, w / 2), (R, w - 0.0006), (R - 0.0002, w - 0.0001)] + [(r + t + (R - r - t) * u, w - (d[i] if d[i] > 0 else 0)) for i, u in enumerate((0.85, 0.6, 0.3))] + [(r + t + 0.0004, w), (r + t, w - 0.0004), (r + t, 0.0004)]
    a = hl.lathe("wound", k, n=44); paint(ctx, a, sw); c = hl.lathe("core", [(r, 0.0006), (r + t, 0.0002), (r + t, w - 0.0002), (r, w - 0.0006), (r, 0.0006)], n=40); paint(ctx, c, core); P = [a, c]
    if loose_end:                                                              # the end that somebody folded back
        f = slab(ctx, "end", loose_end, w - 0.0004, sw, sw, sw, t=0.0002, fn=lambda x, y: (x, y, 9 * np.clip(x + loose_end / 2, 0, 1) ** 2 * 1.0), nx=6, ny=1); a0 = q.uniform(0, 6.28); move(f, (loose_end / 2, 0, 0)); move(f, (0, 0, 0), (90, 0, 0)); move(f, (0, R + 0.0002, w / 2), (0, 0, 0)); move(f, (0, 0, 0), (0, 0, math.degrees(a0))); P.append(f)
    return P

def build(ctx, seed=0, kind="dispenser", n=0):
    root = ctx.root("tape")
    if kind in ("roll", "washi", "clear"):
        R, r, w, sw, mass, name = {"roll": (0.0490, 0.0382, 0.024, ["p_blue", "paper_cream"][n % 2], 0.085, "painter's tape" if n % 2 == 0 else "masking tape"), "washi": (0.0215, 0.0165, 0.015, pick(["p_teal", "p_pink", "p_yellow", "p_sage"], n), 0.012, "paper tape"), "clear": (0.0290, 0.0130, 0.019, "tape_core", 0.028, "tape")}[kind]; o = rest(join(ring(ctx, R, r, w, sw, "kraft" if kind != "clear" else "p_offwhite", 0.016 if kind == "roll" else 0, seed + n), "tape")); o.parent = root
        for i in range(12): a = math.pi / 6 * i; m = (R + r) / 2; ctx.col(root, (R - r, 2 * m * math.sin(math.pi / 12) + 0.001, w), (m * math.cos(a), m * math.sin(a), w / 2 + 0.0002), (0, 0, 30 * i))
        return prop(ctx, root, mass, "cardboard", name, rolls=True)
    sw = ["p_black", "p_grey"][n % 2]; W = 0.056; P = []; side = hl.catmull([(-0.070, 0.004), (-0.071, 0.020), (-0.066, 0.031), (-0.055, 0.031), (-0.043, 0.0235), (-0.024, 0.0175), (0.000, 0.0230), (0.020, 0.0330), (0.036, 0.0390), (0.052, 0.0360), (0.066, 0.0200), (0.071, 0.004)], 3)
    side = [(x, max(z, 0.002)) for x, z in side] + [(0.0695, 0.0015), (-0.0685, 0.0015)]; side = side[::-1]
    for s in (-1, 1): c = hl.extrude("cheek", side, 0.0125, (0, 0, 0), None, None, 0.0016, 2, plane="xz"); move(c, (0, s * (W / 2 - 0.00625) + 0.00625, 0)); P.append(c)       # extrude 'xz' grows to -Y
    low = [(x, min(z, 0.0135 if x > -0.040 else 0.0300)) for x, z in side]; P.append(hl.extrude("tray", low, W - 0.024, (0, (W - 0.024) / 2, 0), None, None, 0.0008, 1, plane="xz"))
    for q in P: paint(ctx, q, sw)
    base = hl.box("foot", (0.134, W - 0.004, 0.0022), (0, 0, 0.0009), None, None, 0.0006, 1); paint(ctx, base, "rubber_black"); P.append(base); hub = hl.cyl("hub", 0.0124, 0.030, (0.026, 0.015, 0.0345), None, None, 0.001, 24, axis="y"); paint(ctx, hub, "p_offwhite"); P.append(hub)
    roll = join(ring(ctx, 0.0265, 0.0128, 0.019, "tape_core", "p_offwhite", 0, seed), "roll"); move(roll, (0, 0, 0), (90, 0, 0)); move(roll, (0.026, 0.0095, 0.0345)); P.append(roll)
    knife = hl.extrude("knife", [(-0.0095 + i * 0.001 * 0.95, 0.0016 * (i % 2)) for i in range(21)] + [(0.0095, -0.0090), (-0.0095, -0.0090)][::1], 0.0006, (0, 0, 0), None, None, 0, plane="yz"); paint(ctx, knife, "m_steel"); move(knife, (-0.0668, 0, 0.0318), (0, -24, 0)); P.append(knife)
    tr = np.array([(0.026 - 0.0265 * 0.35, 0.0345 + 0.0265 * 0.94), (-0.010, 0.0535), (-0.040, 0.0425), (-0.0640, 0.0326), (-0.0705, 0.0296)]); xs = np.linspace(0, 1, 5)
    tp = slab(ctx, "tape", 1.0, 0.0185, "tape_core", "tape_core", "tape_core", t=0.00015, fn=lambda x, y: (np.interp(x + 0.5, xs, tr[:, 0]), y, np.interp(x + 0.5, xs, tr[:, 1])), nx=8, ny=1); use(ctx, tp, "dsk_tape"); hl.uv_box(tp); P.append(tp)
    o = join(P, "dispenser"); rest(o); o.parent = root; ctx.col(root, (0.138, W, 0.0215), (0, 0, 0.0108)); ctx.col(root, (0.060, W, 0.018), (0.030, 0, 0.0290)); ctx.col(root, (0.048, 0.019, 0.030), (0.026, 0, 0.046)); ctx.col(root, (0.016, W, 0.0100), (-0.062, 0, 0.0265)); return prop(ctx, root, 0.62 if n % 2 == 0 else 0.54, "plastic", "tape dispenser")
