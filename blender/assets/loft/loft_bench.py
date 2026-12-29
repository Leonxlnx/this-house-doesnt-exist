"""Two long pieces of the loft.
kind bench: bench for those who watch the game, walnut box with three drawers (ring pulls, dovetailed look from inside: real sides and floor), cognac leather cushion with a welt and two rows of buttons; seat 0.475 high, one sits in two places. Origin floor, back plane at y = 0, front -Y.
kind console: narrow table behind the sofa, walnut top and lower board, two frames of brass finished square tube, brass stretcher. Origin floor, middle, front -Y. TOP = 0.745, LOW = 0.170 height of the boards."""
import math
import numpy as np
import hl
from loft_common import *
META = {"id": "loft_bench", "size": [1.80, 0.44, 0.475], "room": "f3_loft"}
TOP, LOW = 0.745, 0.170

def bench(ctx, root, w=1.800, d=0.430, n=3, **_):
    m = ctx.mat; wood, hide, seam, brass, ply = m("walnut"), m("liv_leather"), m("liv_leather_seam"), m("metal_brass_aged"), m("study_maple"); P = []; b = 0.022; y0, y1 = -d + 0.004, -b; H = 0.395; T = 0.020
    c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    B(P, "lid", (-w / 2, y0 - 0.004, H - 0.024), (w / 2, y1, H), wood, 0.0016, 2, grain="x", seed=3); B(P, "floor", (-w / 2 + T, y0 + 0.004, 0.070), (w / 2 - T, y1, 0.088), wood, 0.0008, 1, grain="x", seed=4); B(P, "back", (-w / 2 + T, y1 - 0.008, 0.088), (w / 2 - T, y1, H - 0.024), wood, 0, 1, grain="x", seed=5); B(P, "kick", (-w / 2 + T, y0 + 0.050, 0.0005), (w / 2 - T, y0 + 0.066, 0.070), wood, 0.0008, 1, grain="x", seed=6)
    iw = (w - 2 * T - (n - 1) * T) / n; X = [(-w / 2 + T + i * (iw + T), -w / 2 + T + i * (iw + T) + iw) for i in range(n)]
    for i in range(n + 1): x = -w / 2 + i * (iw + T); B(P, "side", (x, y0 + (0.004 if 0 < i < n else 0), 0.0005 if i in (0, n) else 0.088), (x + T, y1, H - 0.024), wood, 0.0012, 1, grain="z", seed=11 + i)
    one(P, "bench_body", root); c((-w / 2, y0, H - 0.024), (w / 2, y1, H + 0.060)); c((-w / 2, y0 + 0.004, 0.0), (w / 2, y1, 0.088)); c((-w / 2, y1 - 0.010, 0.088), (w / 2, y1, H - 0.024))
    for i, (a, e) in enumerate(X):          # drawers: inset fronts with an even gap, box behind
        g = 0.0025; fw, z0, z1 = e - a - 2 * g, 0.0905, H - 0.0265; hh, cx, dl = z1 - z0, (a + e) / 2, 0.330; Q = [hl.box("front", (fw, 0.018, hh), (0, 0.009, hh / 2), wood, None, 0.0016, 2, grain="x", seed=21 + i)]
        for s in (-1, 1): Q.append(hl.box("dside", (0.011, dl, hh - 0.050), (s * (fw / 2 - 0.014), 0.018 + dl / 2, 0.012 + (hh - 0.050) / 2), ply, None, 0.0008, 1, grain="y", seed=31 + s))
        Q.append(hl.box("dback", (fw - 0.040, 0.011, hh - 0.060), (0, 0.018 + dl - 0.006, 0.012 + (hh - 0.060) / 2), ply, None, 0.0006, 1, grain="x", seed=33)); Q.append(hl.box("dfloor", (fw - 0.040, dl - 0.012, 0.007), (0, 0.018 + dl / 2 - 0.004, 0.0190), ply, None, 0, 1, grain="x", seed=34))
        z = hh * 0.56; Q.append(hl.lathe("rose", [(0.0170, 0), (0.0170, 0.0016), (0.0120, 0.0030), (0.0070, 0.0034), (0.0060, 0.0090), (0, 0.0096)], (0, 0, z), brass, None, 18, axis="y")); Q.append(hl.tube("ring", [(0.0210 * math.sin(t), -0.0062 - 0.0022 * (1 - math.cos(t)) / 2, z - 0.0205 + 0.0210 * math.cos(t)) for t in [2 * math.pi * k / 20 for k in range(20)]], 0.0023, mat=brass, n=6, closed=True))
        o = join_at(Q, f"bench_drawer_{i + 1}", root, (cx, y0 + 0.0005, z0)); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.270, "name": "drawer", "feel": "drawer_soft", "part": f"drawer_{i + 1}"}); ctx.col(o, (fw, 0.018, hh), (0, 0.009, hh / 2)); ctx.col(o, (fw - 0.030, dl, 0.010), (0, 0.018 + dl / 2, 0.0180)); ctx.col(o, (fw - 0.030, 0.011, hh - 0.060), (0, 0.012 + dl, hh / 2 - 0.02)); [ctx.col(o, (0.011, dl, hh - 0.050), (s * (fw / 2 - 0.014), 0.018 + dl / 2, hh / 2 - 0.012)) for s in (-1, 1)]
    bx = [(-w / 2 + w * (k + 0.5) / 9, y) for k in range(9) for y in (0.070, -0.070)]; hx, hy, hz = w / 2 - 0.004, (d - b) / 2 - 0.004, 0.036
    def pad(Q):
        q = Q.copy(); u, v = np.abs(q[:, 0]) / hx, np.abs(q[:, 1]) / hy; up = q[:, 2] > 0; q[:, 2] += up * 0.012 * np.clip(1 - np.maximum(u ** 14, v ** 4), 0, 1)
        for x, y in bx: q[:, 2] -= up * 0.013 * np.exp(-((q[:, 0] - x) ** 2 + (q[:, 1] - y) ** 2) / 0.032 ** 2)
        return q
    s = (2 * hx, 2 * hy, 2 * hz); at = (0, (y0 + y1) / 2, H + hz + 0.0004); C = [softbox("cushion", s, 0.014, 0.040, 2, pad, hide, None, at)]; C.append(welt("welt", edge_loop(s, hz - 0.0045, 0.10), 0.0030, pad, seam, None, at, n=5)); C.append(merged("button", (hl.lathe("bt", [(0.0088, -0.002), (0.0084, 0.0012), (0.0050, 0.0036), (0, 0.0042)], mat=seam, n=9), [Matrix.Translation((x, at[1] + y, at[2] + hz - 0.0022)) for x, y in bx]), seam)); one(C, "bench_cushion", root)
    for i, x in enumerate((-0.45, 0.45)): ctx.fx(f"seat_{i + 1}", {"seat": True, "eye": 0.76, "slot": i + 1, "name": "bench"}, (x, at[1], H + 2 * hz + 0.004), root)
    ctx.hs(root, {"name": "bench", "mat": "wood"}); return root

def console(ctx, root, w=2.200, d=0.270, **_):
    m = ctx.mat; wood, brass, felt = m("walnut"), m("metal_brass_aged"), m("liv_felt"); P = []; t = 0.022; B(P, "top", (-w / 2, -d / 2, TOP - 0.028), (w / 2, d / 2, TOP), wood, 0.0022, 2, grain="x", seed=3); B(P, "low", (-w / 2 + 0.075, -d / 2 + 0.024, LOW - 0.018), (w / 2 - 0.075, d / 2 - 0.024, LOW), wood, 0.0016, 1, grain="x", seed=4)
    for s in (-1, 1):
        x = s * (w / 2 - 0.110)
        for y in (-d / 2 + 0.020, d / 2 - 0.020): P.append(hl.box("post", (t, t, TOP - 0.0292), (x, y, (TOP - 0.0280 + 0.0012) / 2), brass, None, 0.0018, 1)); P.append(hl.cyl("pad", 0.0100, 0.0014, (x, y, 0), felt, None, 0, 8))
        for z in (LOW - 0.018 - t / 2 - 0.0002, TOP - 0.028 - t / 2 - 0.0002): P.append(hl.box("cross", (t * 0.92, d - 0.040 - t + 0.0004, t * 0.96), (x, 0, z), brass, None, 0.0012, 1))
    P.append(hl.cyl("stretcher", 0.0065, w - 0.220 - t + 0.002, (-w / 2 + 0.110 + t / 2 - 0.001, d / 2 - 0.020, 0.440), brass, None, 0, 10, axis="x")); one(P, "console_body", root); c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3))); c((-w / 2, -d / 2, TOP - 0.028), (w / 2, d / 2, TOP)); c((-w / 2 + 0.075, -d / 2 + 0.02, LOW - 0.018), (w / 2 - 0.075, d / 2 - 0.02, LOW)); [c((s * (w / 2 - 0.110) - 0.012, -d / 2 + 0.008, 0), (s * (w / 2 - 0.110) + 0.012, d / 2 - 0.008, TOP - 0.028)) for s in (-1, 1)]
    ctx.hs(root, {"name": "sofa table", "mat": "wood"}); return root

def build(ctx, seed=0, kind="bench", **p):
    root = ctx.root("loft_" + kind); return {"bench": bench, "console": console}[kind](ctx, root, **p)
