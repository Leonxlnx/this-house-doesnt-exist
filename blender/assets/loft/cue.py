"""Two piece billiard cue, 58 inches: maple shaft with ferrule and leather tip, steel and ivory coloured rings at the joint, forearm with points, linen wrap, sleeve, rubber bumper.
Lies along X, tip at +X; origin in the middle of its length, below the middle line by the radius of the butt. look 0 wine red, 1 black."""
import math
import hl
from loft_common import *
META = {"id": "cue", "size": [1.473, 0.0296, 0.0296], "room": "f3_loft"}
AX, HALF = 0.0148, 0.7365

def radius(x):
    """Radius at x (metres from the middle, + = towards the tip): the shaft keeps its thickness for the last 32 cm."""
    if x > HALF - 0.32: return 0.00648 + 0.00012 * (HALF - x) / 0.32
    if x > 0: t = (HALF - 0.32 - x) / (HALF - 0.32); return 0.0066 + (0.0106 - 0.0066) * (t * 0.8 + 0.2 * t * t)
    return 0.0107 + (AX - 0.0003 - 0.0107) * (-x / HALF) ** 0.92

def tube_x(name, xs, mat, n=14, uv=None, extra=0.0):
    """Round body along X. uv(x, turn) -> UV."""
    V, F, U = [], [], []; m = len(xs)
    for x, r in xs: V += [(x, r * math.cos(2 * math.pi * i / n), AX + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for k in range(m - 1):
        for i in range(n): j = (i + 1) % n; F.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j)); U += [uv(xs[k][0], i / n), uv(xs[k + 1][0], i / n), uv(xs[k + 1][0], (i + 1) / n), uv(xs[k][0], (i + 1) / n)]
    for o, s in ((0, 1), ((m - 1) * n, -1)):
        if xs[0 if s > 0 else -1][1] > 1e-6: f = tuple(o + i for i in range(n))[::s]; F.append(f); U += [uv(xs[0 if s > 0 else -1][0], 0.5)] * n
    F = [f[::-1] for f in F]; out = []; p = 0
    for f in F: out += U[p:p + len(f)][::-1]; p += len(f)
    return np_mesh(name, V, F, out, mat, None, angle=40)

def build(ctx, seed=0, look=0):
    root = ctx.root("cue"); P = []; metre = lambda x, t: (t * 0.055 + 0.13 * seed, x); r = radius; H = HALF; art = lambda x, t: (max(0.0, min(1.0, (-x + 0.0) / 0.716)), 1 - (0.5 * look + 0.5 * (0.004 + 0.992 * t)))
    P.append(tube_x("shaft", [(0.0105, r(0.01))] + [(x, r(x)) for x in np.linspace(0.02, H - 0.032, 9)], ctx.mat("loft_maple"), uv=metre))
    P.append(tube_x("joint", [(-0.0002, 0.0106), (0.0, 0.01085), (0.0100, 0.01085), (0.0105, 0.0106)], ctx.mat("chrome"), uv=metre)); P.append(tube_x("ferrule", [(H - 0.0322, 0.00655), (H - 0.0070, 0.00648)], ctx.mat("loft_ferrule"), uv=metre))
    P.append(tube_x("tip", [(H - 0.0071, 0.00655), (H - 0.0030, 0.0066), (H - 0.0014, 0.0053), (H - 0.0004, 0.0028), (H, 0.0004)], ctx.mat("loft_tip"), uv=metre))
    wrap = (-0.306, -0.534); P.append(tube_x("butt", [(x, r(x)) for x in np.linspace(0, wrap[0], 5)][::-1], ctx.mat("loft_cue"), uv=art)); P.append(tube_x("sleeve", [(-0.716, r(-0.716))] + [(x, r(x)) for x in np.linspace(-0.70, wrap[1], 5)], ctx.mat("loft_cue"), uv=art))
    P.append(tube_x("wrap", [(wrap[1], r(wrap[1]) - 0.0004), (wrap[1] + 0.0008, r(wrap[1]) + 0.0002)] + [(x, r(x) + 0.0002) for x in np.linspace(wrap[1] + 0.02, wrap[0] - 0.02, 5)] + [(wrap[0] - 0.0008, r(wrap[0]) + 0.0002), (wrap[0], r(wrap[0]) - 0.0004)], ctx.mat("loft_wrap"), uv=lambda x, t: (t * 0.080, x)))
    P.append(tube_x("bumper", [(-H, 0.0085), (-H + 0.0014, 0.0112), (-H + 0.0060, 0.0126), (-H + 0.0120, 0.0130), (-H + 0.0135, 0.0142), (-0.7160, r(-0.716))], ctx.mat("rubber_black"), uv=metre))
    for x0, x1, h in ((-H, -0.30, 0.0142), (-0.30, 0.12, 0.0116), (0.12, H, 0.0072)): ctx.col(root, (x1 - x0, h * 2 * 0.9, h * 2), ((x0 + x1) / 2, 0, AX))
    one(P, "cue_body", root); ctx.hs(root, {"prop": True, "mass": 0.54, "mat": "wood", "collider": "compound", "behavior": "pool_cue", "tip": H, "axis": AX, "name": "cue", "grip": {"rot": [0, -65, 105]}}); return root
