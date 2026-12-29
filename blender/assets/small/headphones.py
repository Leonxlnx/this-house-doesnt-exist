"""Over-ear headphones. n = 0 black, 1 cream. state = flat (lies on the table, band towards +Y) or hang (from a hook: origin = highest point inside the band, cups hang down)."""
import math
import numpy as np
import hl
from desk_common import join, move, paint, prop, rest, thin
from desk_device import loft, oval, patch
META = {"id": "headphones", "size": [0.176, 0.196, 0.080], "room": "f2_office"}

def cup(ctx, s, sw):
    """Ear cup, s = side. Oval, tall along y (as it hangs), the ear looks to -s x."""
    ring = lambda x, a, b, dy=0: [(s * x, u, v) if s > 0 else (s * x, -u, v) for u, v in [(p + dy, q) for p, q in oval(a, b, 28, 2.3)]]
    shell = loft(ctx, "shell", [ring(x, a, b) for x, a, b in ((0.0500, 0.0425, 0.0355), (0.0530, 0.0440, 0.0370), (0.0640, 0.0440, 0.0370), (0.0700, 0.0428, 0.0358), (0.0760, 0.0385, 0.0315), (0.0785, 0.0320, 0.0255), (0.0792, 0.0230, 0.0170))], sw, {3: "m_aludark", -2: sw}, angle=30)
    pad = loft(ctx, "pad", [ring(x, a, b) for x, a, b in ((0.0505, 0.0400, 0.0330), (0.0480, 0.0438, 0.0368), (0.0410, 0.0450, 0.0380), (0.0340, 0.0425, 0.0352), (0.0312, 0.0370, 0.0300), (0.0325, 0.0310, 0.0240), (0.0380, 0.0275, 0.0205), (0.0470, 0.0270, 0.0200))][::-1], "p_soft", {-1: "felt"}, angle=60)
    ax = hl.cyl("boss", 0.0060, 0.0100, (s * 0.0700, 0.0430, 0), None, None, 0.0010, 18, axis="x", origin="center"); paint(ctx, ax, "m_aludark"); arm = hl.sweep("arm", hl.catmull([(s * 0.0705, 0.0400, 0), (s * 0.0735, 0.0560, 0), (s * 0.0745, 0.0740, 0), (s * 0.0742, 0.0900, 0)], 3), hl.rounded_rect(0.0030, 0.0125, 0.0010, 2), up=(0, 0, 1)); paint(ctx, arm, "m_aludark"); return [shell, pad, ax, arm]

def build(ctx, seed=0, n=0, state="flat"):
    root = ctx.root("headphones"); n %= 2; sw = ["p_soft", "p_offwhite"][n]; P = []; tw = {-1: 5, 1: -8}
    for s in (-1, 1):
        q = cup(ctx, s, sw)
        for o in q[:2]: o.data.transform(hl.Matrix.Translation((s * 0.070, 0.043, 0)) @ hl.Matrix.Rotation(math.radians(tw[s]), 4, "Z") @ hl.Matrix.Translation((-s * 0.070, -0.043, 0)))
        P += q
    P += [patch(ctx, "button", 0.0110, 0.0032, 0.0015, (0.0745, -0.0290, -0.0100 + i * 0.0085), "p_black", 0.0040, 2, "x", 0.0004) for i in range(3)]; P.append(patch(ctx, "led", 0.0014, 0.0014, 0.0006, (0.0640, -0.0436, 0.0040), "p_lightblue", 0.0004, 3, "-y"))
    t = np.linspace(math.radians(6), math.radians(174), 25); band = [(0.0752 * math.cos(a) * (1 + 0.03 * math.sin(a) ** 8), 0.0720 + 0.0760 * math.sin(a) ** 0.92, 0) for a in t]; sc = [0.80 + 0.20 * math.sin(a) ** 1.5 for a in t]
    o = hl.sweep("band", band, hl.rounded_rect(0.0042, 0.0300, 0.0018, 2), up=(0, 0, 1), scale=sc); P.append(paint(ctx, o, sw)); k = slice(5, 20); inner = [(x * 0.940, 0.0720 + (y - 0.0720) * 0.940, 0) for x, y, _ in band[k]]; c = hl.sweep("cushion", inner, hl.rounded_rect(0.0095, 0.0285, 0.0042, 3), up=(0, 0, 1), scale=[0.55 + 0.45 * math.sin(math.pi * i / 14) ** 0.5 for i in range(15)]); P.append(paint(ctx, c, "felt" if n else "p_black")); o = join(P, "headphones"); thin(o, 0.85)
    cols = [((0.0480, 0.0900, 0.0760), (s * 0.0550, 0, 0), (0, 0, 0)) for s in (-1, 1)] + [((0.0400, 0.0100, 0.0300), (0.0720 * math.cos(math.radians(a)), 0.0720 + 0.0740 * math.sin(math.radians(a)), 0), (0, 0, a + 90)) for a in (18, 48, 74, 106, 132, 162)]
    if state == "hang": m = hl.Matrix.Rotation(math.radians(90), 4, "X"); m = hl.Matrix.Translation((0, 0, -0.1385)) @ m; rot = 90
    else: m = hl.Matrix.Translation((0, -0.052, 0.0380)); rot = 0
    o.data.transform(m); o.data.update(); o.parent = root; lo = 0 if rot else -min(v.co.z for v in o.data.vertices)
    if lo: o.data.transform(hl.Matrix.Translation((0, 0, lo)))
    for size, at, ro in cols: e = m @ hl.Vector(at); ctx.col(root, size if not rot else (size[0], size[2], size[1]), (e.x, e.y, e.z + lo), ro if not rot else (0, -ro[2], 0))
    return prop(ctx, root, 0.254, "plastic", "headphones", **({"hang": [0, 0, 0]} if rot else {}))
