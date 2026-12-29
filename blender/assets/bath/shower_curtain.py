"""Shower curtain on a chrome tension rod in front of the tub: 1.80 m of off-white waffle cotton on twelve hooks with metal grommets, stitched hems, and a frosted liner that hangs inside the tub.
Origin: middle of the span on the floor, rod exactly above it; outside of the cloth faces -Y, tub at +Y (its apron 22 mm behind the rod). Drawn open towards +X (away from the faucet).
The cloth keeps its length: every height is a curve whose direction swings (drape() below), twelve folds at the hooks run together into eight at the hem. Behaviour `shower_curtain`
(app/src/behaviors/shower_curtain.js) lays it again from the UVs with the SAME formula while it is drawn: U = place along the cloth from the leading edge (m), V = height above the hem (m), the back side has V - BACK, the seams V - 2 BACK."""
import os, sys, math, hl
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
META = {"id": "shower_curtain", "size": [1.50, 0.16, 2.03], "room": "f2_hallbath"}
L, N, M, BACK = 1.80, 12, 8, 7.2                      # length of the cloth, folds at the hooks and at the hem, shift of the back side in V (30 repeats of the weave)
COLS, W_MAX = 14 * N, 2.10                            # points along the cloth; more swing than this and a fold would run into its neighbour
S = np.linspace(0, L, COLS + 1); PI = math.pi; MEAN = 11                          # half the window, in points, of the mean line of the folds

def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def drape(h, H, left, right, seed, liner=False):
    """One height of the cloth between x = left and x = right: (x, y, drop) at every point S. y = 0 at the hooks, folds stand out to -y (the liner: +y); drop = sag between the hooks."""
    k = S / L * N; b = 0.97 * float(ease((H - 0.10 - h) / (H * 0.70))); u = 2 * PI * S / L; sd = seed
    fa, fb = 2 * PI * k, 2 * PI * (S / L * M + 0.26 * np.sin(u + sd) + 0.10 * np.sin(2.7 * u + 2 * sd) + 0.17 * sd) + 0.60 * (1 - h / H) * np.sin(0.7 * u + 1.3 * sd)
    aa, ab = (1 - b) * (1 + 0.07 * np.sin(0.9 * k + sd)), b * (1 + 0.13 * np.sin(1.3 * u + 1.7 * sd + 1.1 * h) + 0.08 * np.sin(3.1 * u + sd)); re, im = aa * np.cos(fa) + ab * np.cos(fb), aa * np.sin(fa) + ab * np.sin(fb)
    q = im * np.maximum(np.hypot(re, im), 0.06) ** -0.80 + 0.04 * b * np.sin(1.6 * u + 3 * sd); ds = L / COLS; lo, hi = 0.0, W_MAX
    def run(f, w): c = f(w * q); return np.concatenate([[0.0], np.cumsum((c[1:] + c[:-1]) * ds / 2)])
    for _ in range(12):
        w = (lo + hi) / 2; lo, hi = (w, hi) if run(np.cos, w)[-1] > right - left else (lo, w)
    w = (lo + hi) / 2; x, y = run(np.cos, w), run(np.sin, w); x = right - x[-1] + x                       # the outer edge stays at the wall
    hook = np.interp(k, np.arange(N) + 0.5, y[7::14]); c = np.concatenate([[0.0], np.cumsum((y[1:] + y[:-1]) / 2)]); i = np.arange(COLS + 1); lo, hi = np.maximum(i - MEAN, 0), np.minimum(i + MEAN, COLS); mid = y - 0.8 * (c[hi] - c[lo]) / (hi - lo); y = (1 - b) * (y - hook) + b * (mid - mid.max()); y = y - max(0.0, y.max() - 0.004)
    g = float(np.clip((1 - (right - left) / L) * 2.2, 0.25, 1)); f = float(np.clip((h - H + 0.28) / 0.28, 0, 1)) ** 2; drop = g * f * (0.0115 + 0.0030 * np.sin(1.9 * k + sd)) * (1 - np.cos(2 * PI * (k - 0.5))) / 2 + 0.0035 * b * np.sin(2.3 * u + 2.2 * sd)
    return x, -y if liner else y, drop

def edges(h, H, width, liner):
    """x of the leading and of the outer edge at height h, for a curtain that is width wide on the rod. Gathered, the hem spreads by 18 percent; the liner runs in at both ends to clear the tub."""
    f = 1 - h / H; full = 1.464
    if not liner: return -0.17 * min(width, 0.60) * float(ease(f * 1.15)) * float(np.clip((full - width) / 0.6, 0, 1)), width
    c = float(np.clip((width - 0.90) / 0.55, 0, 1)); return f * (0.150 * c - 0.140 * (1 - c)), width - 0.158 * f

def lean(h, H, liner):
    """How far the liner leans in over the rim of the tub: 0.135 at the rim, 0.172 at its lower edge."""
    return 0.0 if not liner else 0.003 + 0.172 * (1 - h / H) ** 0.96

def rows_of(H, liner):
    if liner: return [0.0, 0.012] + list(np.linspace(0.10, H - 0.12, 13)) + [H - 0.05, H - 0.012, H]
    return [0.0, 0.004, 0.025, 0.0494, 0.0506] + list(np.linspace(0.13, H - 0.11, 17)) + [H - 0.062, H - 0.0258, H - 0.0246, H - 0.012, H - 0.003, H]

def thick(h, H, liner): return 0.0 if liner else 0.0016 if h < 0.050 or h > H - 0.0252 else 0.0006

def lay(H, width, seed, liner=False, rows=None, off=None):
    """Points and normals of the whole cloth: [(h, xyz (n,3), normal (n,3))]."""
    R = rows if rows is not None else rows_of(H, liner); P = []
    for h in R: x, y, d = drape(h, H, *edges(h, H, width, liner), seed, liner); P.append(np.stack([x, y + lean(h, H, liner), h - d], 1))
    P = np.array(P); du = np.gradient(P, axis=1); dv = np.gradient(P, np.array(R), axis=0) if len(R) > 1 else np.tile((0, 0, 1.0), (1, P.shape[1], 1)); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); return R, P, n

def cloth(ctx, name, H, width, seed, mat, liner=False):
    R, P, n = lay(H, width, seed, liner); out = []
    for back in ((0,) if liner else (0, 1)):
        t = np.array([thick(h, H, liner) for h in R])[:, None, None]; Q = P + n * t * (-1 if back else 1)
        out.append(bc.skin(name, [[tuple(p) for p in r] for r in Q], mat, None, closed=False, uv=[[(s, h - BACK * back) for s in S] for h in R], angle=PI, flip=bool(back)))
    o = hl.join(out, name) if len(out) > 1 else out[0]; o["lm_unwrap"] = 40.0; return o          # its UVs are metres along the cloth: one strip of baked light per side, see bedroom/curtain_panel.py

def seams(ctx, H, width, seed, mat):
    """The two lines of stitches, 2 mm inside the edge of each hem, on the outside."""
    out = []
    for h in (0.0474, H - 0.0228):
        R, P, n = lay(H, width, seed, rows=[h - 0.00035, h + 0.00035]); Q = P + n * 0.00185; out.append(bc.skin("stitch", [[tuple(p) for p in r] for r in Q], mat, None, closed=False, uv=[[(s, q - 2.8 * BACK) for s in S] for q in R], angle=PI))
    return hl.join(out, "stitch")

def build(ctx, seed=0, span=1.500, height=2.000, stack=0.460, hem=0.110, metal=bc.CHROME, cloth_mat="bath_fixtures_curtain", liner="bath_fixtures_liner"):
    root = ctx.root("shower_curtain"); m = ctx.mat(metal); hw = span / 2; r = 0.0125; P = [hl.cyl("rod", r, span - 0.030, (-hw + 0.015, 0, height), m, None, 0, 40, axis="x")]
    for s in (-1, 1): P.append(hl.lathe("rod", [(0.0300, 0), (0.0310, 0.0010), (0.0310, 0.0060), (0.0295, 0.0085), (0.0215, 0.0110), (0.0190, 0.0140), (0.0185, 0.0320), (0.0170, 0.0340), (r, 0.0345)], (s * hw, 0, height), m, None, 48, rot=(0, -90 * s, 0)))
    P.append(hl.lathe("rod", [(r, -0.0015), (r + 0.0012, -0.0008), (r + 0.0012, 0.0)], (0.05, 0, height), m, None, 40, axis="x")); hl.join(P, "curtain_rod").parent = root
    top = height - 0.0204; H = top - hem; sd = 1.3 + 0.7 * seed; W = span - 0.036; o = cloth(ctx, "curtain", H, stack, sd, ctx.mat(cloth_mat)); o.parent = root; o.location = (hw - 0.018 - stack, 0, hem)
    ctx.hs(o, {"joint": "slide", "axis": "-x", "min": 0, "max": round(W - stack, 4), "name": "shower curtain", "feel": "generic", "behavior": "shower_curtain", "side": 1, "stack": stack, "height": round(H, 4), "seed": round(sd, 4), "part": "curtain"}); ctx.col(o, (stack - 0.03, 0.060, H - 0.10), (stack / 2, -0.030, H / 2 + 0.05))
    q = seams(ctx, H, stack, sd, ctx.mat("bath_fixtures_thread")); q.parent = o; ctx.hs(q, {"part": "stitch"})
    if liner: hl_ = height - 0.0204 - 0.300; q = cloth(ctx, "liner", hl_, stack, sd + 2.1, ctx.mat(liner), True); q.parent = o; q.location = (0, 0, 0.300 - hem); ctx.hs(q, {"part": "liner", "height": round(hl_, 4), "seed": round(sd + 2.1, 4)})
    # hooks: an oval wire loop with five beads that roll on the rod, through a grommet 12 mm below the edge of the cloth
    x = lay(H, stack, sd, rows=[H - 0.0125, H - 0.0115])[1][0][7::14, 0]; zc = 0.0083; ry, rz = 0.0190, 0.0224
    for i in range(N):
        a = 2 * PI / 28; g = [hl.tube("ring", [(0, ry * math.cos(a * q), rz * math.sin(a * q)) for q in range(28)], 0.0016, mat=m, n=8, closed=True)] + [hl.sphere("ball", 0.0033, (0, ry * 1.02 * math.cos(a), rz * 1.08 * math.sin(a)), m, None, 12) for a in (0.97, 1.27, 1.57, 1.87, 2.17)]
        for s in (-1, 1): g.append(hl.lathe("eye", [(0.0038, -0.0014), (0.0040, 0.0010), (0.0046, 0.0016), (0.0054, 0.0015), (0.0061, 0.0008), (0.0063, 0.0)], (0, 0.0002 + s * 0.0014, -0.0246), m, None, 24, rot=(90 if s < 0 else -90, 0, 0)))
        t = 7 * math.sin(i * 2.4 + sd); g = hl.join(g, f"ring_{i}"); g.parent = o; g.location = (float(x[i]), 0, height - hem - zc); g.rotation_euler = (math.radians(0.6 * t), 0, 0); ctx.hs(g, {"part": "ring", "i": i})
    return root
