"""Household scissors, 8 in. n = 0 orange handles, 1 black. open = angle between the blades in degrees (0 to 60). Lie flat, points to -X, the middle of the rivet is at x = -0.012."""
import math, random
import hl
from desk_common import join, move, paint, prop, rest, thin
META = {"id": "scissors", "size": [0.205, 0.078, 0.011], "room": "f1_kitchen"}

def half(ctx, s, sw, big):
    """One half in its own plane, pivot at the origin, blade along -X, handle along +X. s = +1: handle on the +Y side."""
    L = 0.103; w = 0.0088; blade = hl.extrude("blade", [(0.020, -s * 0.0060), (0.016, s * 0.0066), (0.004, s * 0.0086), (-0.030, s * w), (-0.070, s * 0.0066), (-L + 0.003, s * 0.0016), (-L, -s * 0.0002), (-L + 0.004, -s * 0.0018), (-0.050, -s * 0.0030), (-0.012, -s * 0.0048), (0.004, -s * 0.0072)], 0.0017, (0, 0, 0), None, None, 0.0004, 1); paint(ctx, blade, "m_steel")
    cx, cy, rx, ry = (0.073, 0.0215, 0.0275, 0.0165) if big else (0.069, 0.0205, 0.0195, 0.0160); tilt = math.radians(16 * s); ring = []
    for i in range(26): a = 2 * math.pi * i / 26; x, y = rx * math.cos(a) * (1 + 0.07 * math.sin(a * 2)), ry * math.sin(a); ring.append((cx + x * math.cos(tilt) - y * math.sin(tilt), s * cy + x * math.sin(tilt) + y * math.cos(tilt), 0))
    loop = hl.sweep("loop", ring, hl.rounded_rect(0.0066, 0.0088, 0.0030, 2), closed=True); shank = hl.sweep("shank", hl.catmull([(0.006, s * 0.0008, 0), (0.022, s * 0.0036, 0), (0.038, s * 0.0110, 0), (0.049, s * 0.0170, 0)], 4), hl.rounded_rect(0.0125, 0.0082, 0.0030, 2), scale=[1.0 - 0.22 * abs(k / 12 - 0.5) for k in range(13)]); paint(ctx, loop, sw); paint(ctx, shank, sw); return blade, [loop, shank]

def build(ctx, seed=0, n=0, open=None):
    root = ctx.root("scissors"); r = random.Random(seed + n); sw = ["p_orange", "p_soft"][n % 2]; a = r.uniform(0, 26) if open is None else open; P = []
    for s, z in ((1, 0.0036), (-1, 0.0054)):
        blade, grip = half(ctx, s, sw, s < 0); move(blade, (0, 0, z)); [move(g, (0, 0, 0.0048)) for g in grip]; o = join([blade, *grip], "half"); move(o, (0, 0, 0), (0, 0, s * a / 2)); P.append(o)
    rv = hl.lathe("rivet", [(0, 0.0022), (0.0042, 0.0022), (0.0046, 0.0030), (0.0046, 0.0078), (0.0040, 0.0086), (0.0012, 0.0088), (0.0010, 0.0083), (0, 0.0083)], n=18); paint(ctx, rv, "m_steel_dark"); P.append(rv); o = join(P, "scissors"); move(o, (-0.012, 0, 0)); rest(o); thin(o, 0.8); o.parent = root; t = math.radians(a / 2)
    for s in (-1, 1): ctx.col(root, (0.104, 0.012, 0.0030), (-0.012 - 0.052 * math.cos(t), -s * 0.052 * math.sin(t), 0.0045), (0, 0, s * a / 2)); d = (0.056, s * 0.018); ctx.col(root, (0.060, 0.034, 0.0086), (-0.012 + d[0] * math.cos(t) - d[1] * math.sin(t) * s, d[0] * math.sin(t) * s + d[1] * math.cos(t), 0.0046), (0, 0, s * (a / 2 + 14)))
    return prop(ctx, root, 0.095, "metal", "scissors", behavior="use_scissors")
