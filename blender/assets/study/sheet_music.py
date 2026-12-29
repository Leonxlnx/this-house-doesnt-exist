"""Printed music, props. kind "score": the prelude, open as a stapled booklet of 460 x 305 mm, lying (origin: middle, underside) - on the desk of the piano the layout stands it up.
Used paper: the outer edges curl forward by 5 to 8 mm, more at the top, the lower right corner has a soft fold from turning, two staples show their closed ends in the gutter.
kind "sheet": one loose page (page = 0 | 1). kind "stack": a closed pile of three editions from the book atlas is made of study/book items, not here."""
import math
import hl
from study_common import np_mesh
import lean
META = {"id": "sheet_music", "size": [0.46, 0.305, 0.013], "room": "f1_study"}
W, H = 0.230, 0.305

@lean.on
def build(ctx, seed=0, kind="score", page=0):
    root = ctx.root("sheet_music"); m = ctx.mat("study_score")
    if kind == "sheet":
        nx, ny = 14, 8; z = lambda x, y: 0.0012 + 0.0068 * max(0.0, (x / W + 0.5 - 0.62) / 0.38) ** 2 * (0.5 + y / H) + 0.0007 * math.sin(x * 21 + y * 9); xs = [-W / 2 + W * i / nx for i in range(nx + 1)]; ys = [-H / 2 + H * j / ny for j in range(ny + 1)]
        V, F, U = _sheet(xs, ys, z, lambda x: 0.5 * page + (x / W + 0.5) * 0.5, 0.00012); o = np_mesh("sheet", V, F, U, m, root, angle=60); ctx.hs(root, {"prop": True, "mass": 0.02, "mat": "paper", "name": "sheet of music"}); ctx.col(root, (W, H, 0.004), (0, 0, 0.002)); return root
    # booklet: four leaves on each side fan out a little, the spine lies on the desk; left and right differ
    P = []; near = (0.0, 0.0045, 0.009, 0.0135, 0.018, 0.024, 0.032)
    for s in (-1, 1):
        for k, lift in enumerate((0.0042, 0.0026, 0.0012, 0.0002)):
            w = W - 0.0006 * k; xs = [w * (i / 11) ** 1.35 for i in range(12)]; xs = [x for x in xs if x < w - 0.036] + [w - q for q in near[::-1]] if s > 0 and k < 2 else xs; xs = [s * x for x in xs][::s]
            ys = ([-H / 2 + q for q in near] + [-H / 2 + H * j / 7 for j in range(1, 8)]) if s > 0 and k < 2 else [-H / 2 + H * j / (6 if k == 0 else 3) for j in range(7 if k == 0 else 4)]
            tip = (0.0070 if s > 0 else 0.0052) * (1, 0.72, 0.45, 0.10)[k]
            z = lambda x, y, L=lift, c=tip, kk=k, ss=s: L * (1 - math.exp(-abs(x) / 0.010)) + 0.0045 * (1 - kk * 0.22) * math.sin(math.pi * min(1, abs(x) / W) ** 0.55) + c * max(0.0, abs(x) / W - 0.55) ** 2 / 0.2025 * (0.42 + 0.58 * (y / H + 0.5)) + 0.0003 * math.sin(y * 31 + ss * 1.3) * abs(x) / W
            V, F, U = _sheet(xs, ys, z, lambda x: 0.5 + x / W * 0.5, 0.00025 if k else 0.00016, _corner(w, 0.017 - 0.005 * k, math.radians(42 - 14 * k)) if s > 0 and k < 2 else None); P.append(np_mesh("leaf", V, F, U, m, None, angle=60))
    st = ctx.mat("study_steel")
    for y in (-0.0905, 0.0885):
        for s in (-1, 1): P.append(hl.tube("staple", hl.catmull([(0.0, y + s * 0.0060, -0.0002), (0.0, y + s * 0.0059, 0.0006), (0.0001 * s, y + s * 0.0050, 0.0010), (0.0004 * s, y + s * 0.0012, 0.0007)], 3), 0.00027, mat=st, n=6))
    o = hl.join(P, "score"); o.parent = root; ctx.hs(root, {"prop": True, "mass": 0.16, "mat": "paper", "name": "Prelude in C"}); ctx.col(root, (2 * W, H, 0.009), (0, 0, 0.0045)); return root

def _corner(w, L, a, r=0.0055):
    """Soft fold of the lower right corner: beyond a line L before the corner the paper bends up round radius r as far as angle a."""
    c = math.sqrt(0.5)
    def f(x, y, z):
        s = ((x - w) - (y + H / 2)) * c + L
        if s <= 0: return x, y, z
        t = min(s / r, a); run = r * math.sin(t) + max(0.0, s - r * a) * math.cos(a); up = r * (1 - math.cos(t)) + max(0.0, s - r * a) * math.sin(a); d = (run - s) * c; return x + d, y - d, z + up
    return f

def _sheet(xs, ys, z, u, t, warp=None):
    """Curved leaf with a front and a back face."""
    n, ny = len(xs), len(ys) - 1; f = warp or (lambda x, y, q: (x, y, q)); V = [f(x, y, z(x, y)) for y in ys for x in xs]; k = len(V); V += [(x, y, q - t) for x, y, q in V]; F, U = [], []; v = [y / H + 0.5 for y in ys]
    for j in range(ny):
        for i in range(n - 1):
            a = j * n + i; q = (a, a + 1, a + n + 1, a + n); uv = [(u(xs[i]), v[j]), (u(xs[i + 1]), v[j]), (u(xs[i + 1]), v[j + 1]), (u(xs[i]), v[j + 1])]; F.append(q); U += uv; F.append(tuple(p + k for p in q[::-1])); U += [(0.012 + 0.02 * p[0], 0.02 + 0.96 * p[1]) for p in uv[::-1]]
    return V, F, U
