"""Mown lawn: the ground itself with mowing lanes, trimmed trenches of soil along every hard edge, grass that leans over them, dry and lush clouds. The standing blades near the eye are made by the behaviour `lawn` (app/src/behaviors/lawn.js).
build(ctx, rect=[x0, x1, y0, y1], kind="lot" | "strip", side=1|-1, holes=[[x0, x1, y0, y1], ...] with a trimmed edge, cut=[...] just left out, lanes=degrees of the mowing direction from +Y, cuts=[[s0, s1], ...] lowered curb, taper=[[c0, c1, w0, w1], ...] aprons (at the curb, at the sidewalk) that the strip follows, far, tone="", step, fringe=blades per metre, clouds, col, seed)
World metres (stations along the street where it bends): place at (0, 0, 0)."""
import math
import numpy as np
import site_common as S
META = {"id": "lawn", "size": [16, 11, 0.4], "room": "ext_yard"}
SOIL, EDGE = 0.024, 0.046                       # width of the flat bottom of the trench, start of the grass

def build(ctx, rect=(-6, 11, -11.1, 1.3), kind="lot", side=1, holes=(), cut=(), lanes=0.0, cuts=(), taper=(), far=False, tone="", step=0.9, fringe=0, clouds=0, col=True, seed=0):
    root = ctx.root("lawn_far" if far else "lawn"); M = S.Mesh(); G = S.rng("lawn", tuple(round(float(q), 2) for q in rect), seed); x0, x1, y0, y1 = rect; holes = [tuple(h) for h in holes]; ca, sa = math.cos(math.radians(lanes)), math.sin(math.radians(lanes)); o = S.lawn_offset(rect, seed)
    def follow(x, y):                                # moves the lines of the strip along the slanted sides of the aprons; it fades out over 1.5 m
        x = np.asarray(x, float); k = np.clip((np.abs(np.asarray(y, float) - S.MID) - S.D_CURB) / (S.D_WALK0 - S.D_CURB), 0, 1); out = x + 0.0
        for c0, c1, w0, w1 in taper: out = out + k * np.where(x < c0, (w0 - c0) * (1 - S.smooth((c0 - x) / 1.5)), np.where(x > c1, (w1 - c1) * (1 - S.smooth((x - c1) / 1.5)), S.lerp(w0 - c0, w1 - c1, (x - c0) / (c1 - c0))))
        return out
    put = (lambda x, y: S.bend(follow(x, y), y)) if taper else S.bend
    base = (lambda x, y: S.strip_top(x, np.abs(np.asarray(y) - S.MID), cuts)) if kind == "strip" else (lambda x, y: S.terrain(x, y) + (S.uneven(x, y) if not far else 0.0)); dist = lambda x, y: np.min([S.near_rect(x, y, h) for h in holes], axis=0) if holes else np.full(np.shape(x), 9.0)
    def z(x, y): d = dist(x, y); q = 0.62 + 0.38 * np.sin(2.7 * np.asarray(x, float) + 1.9 * np.sin(1.1 * np.asarray(y, float)) + 2.3 * np.asarray(y, float)); return base(follow(x, y), y) - np.interp(d, [0, SOIL, EDGE, EDGE + 0.25], [0.034, 0.030, 0.004, 0.0]) * np.where(d < EDGE - 1e-4, q, 1.0)          # the trench of the edger, half filled in places
    H = [v + s * e for h in holes for v, s in ((h[0], -1), (h[1], 1)) for e in (0, SOIL, EDGE)]; K = [v + s * e for h in holes for v, s in ((h[2], -1), (h[3], 1)) for e in (0, SOIL, EDGE)]; profile = [S.MID + s * d for s in (-1, 1) for d in (S.D_CURB, 4.8, 5.1, 5.5, 5.9, 6.2, S.D_WALK0)] if kind == "strip" else [v if side > 0 else 2 * S.MID - v for v in (-3.0, 0.0, 5.0, 6.5, 8.0, 9.0, 10.0, 11.5, 13.0)]
    X = S.lines(x0, x1, step, *H, *[v for c in cut for v in c[:2]], *[v for c in cuts for v in (c[0] - 0.9, c[0] - 0.6, c[0] - 0.3, c[0], c[1], c[1] + 0.3, c[1] + 0.6, c[1] + 0.9)]); Y = S.lines(y0, y1, step, *K, *[v for c in cut for v in c[2:]], *profile)
    gone = lambda x, y: (dist(x, y) < 0) | (np.min([S.near_rect(x, y, c) for c in cut], axis=0) < 0 if len(cut) else False); uv = lambda x, y: (follow(x, y) * ca - y * sa + o[0], follow(x, y) * sa + y * ca + o[1]); lawn = ("site_lawn_far" if far else "site_lawn") + tone
    M.sheet(X, Y, z, lawn, uv=uv, skip=lambda x, y: gone(x, y) | (dist(x, y) < EDGE - 1e-4), place=put)
    if holes: M.sheet(X, Y, z, "site_soil", skip=lambda x, y: gone(x, y) | (dist(x, y) >= EDGE - 1e-4), place=put)
    S.obj(ctx, M, "lawn_far" if far else "lawn", root, planar=True)
    if fringe:                                       # the rim that the string trimmer leaves: grass hangs over the trench
        P, O = [], []
        for h in holes:
            for a, b, n in (((h[0], h[2]), (h[1], h[2]), (0, -1)), ((h[1], h[2]), (h[1], h[3]), (1, 0)), ((h[1], h[3]), (h[0], h[3]), (0, 1)), ((h[0], h[3]), (h[0], h[2]), (-1, 0))):
                a, b, n = np.array(a, float), np.array(b, float), np.array(n, float); k = int(np.linalg.norm(b - a) * fringe)
                if not k: continue
                k = int(k * 1.7); t = G.random((k, 1)); q = a + (b - a) * t + n * (EDGE - 0.014 + G.gamma(1.6, 0.011, (k, 1))); ok = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1) & (dist(q[:, 0], q[:, 1]) > SOIL) & ~gone(q[:, 0], q[:, 1]); thin = 0.70 + 0.34 * np.sin(q @ np.array([1.7, 2.3])) > G.random(k) * 0.9; q = q[ok & thin]; P.append(q); O.append(np.repeat(-n[None], len(q), 0) * 1.1)
        P, O = np.concatenate(P), np.concatenate(O); W = np.column_stack([*put(P[:, 0], P[:, 1]), z(P[:, 0], P[:, 1])]); B = S.Mesh(); B.blades(W, G, h=0.054, w=0.0038, out=O * 1.3, lean=(0.35, 1.25), mat="site_blade"); S.obj(ctx, B, "lawn_edge", root, shadow=False)
    if clouds:                                       # drier on the crown and at the sun side, greener where the water stays
        D = S.Mesh()
        for x, y, s, a, c, dry in S.lawn_clouds(rect, seed, clouds, [*holes, *cut]):
            n = max(2, int(math.ceil(s / 0.7))); u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1), indexing="ij"); ca_, sa_ = math.cos(math.radians(a)), math.sin(math.radians(a)); lx, ly = (u - 0.5) * s, (v - 0.5) * s; wx, wy = x + lx * ca_ - ly * sa_, y + lx * sa_ + ly * ca_; D.patch(np.stack([*S.bend(wx, wy), z(wx, wy) + 0.006], 2), c, "site_tone_dry" if dry > 0 else "site_tone_lush", grid=(4, 2))
        S.obj(ctx, D, "lawn_tone", root, shadow=False)
    if col:                                          # what you walk on: planes between the lines where the slope changes
        cy = sorted({y0, y1, *[v for v in ([-3.0, 5.0, 7.0, 9.0, 11.0, 13.0] if side > 0 else [2 * S.MID - v for v in (-3.0, 5.0, 7.0, 9.0, 11.0, 13.0)]) if y0 + 0.2 < v < y1 - 0.2]}); cx = sorted({x0, x1, *[v for v in (0.0, 16.6, 18.0, 23.4, 24.8) if kind == "lot" and side > 0 and x0 + 0.2 < v < x1 - 0.2]}); flat = lambda x, y: base(x, y) if kind == "strip" else S.terrain(x, y)
        for a, b in zip(cx[:-1], cx[1:]):
            for c, d in zip(cy[:-1], cy[1:]):
                if any(h[0] <= a + 0.05 and h[1] >= b - 0.05 and h[2] <= c + 0.05 and h[3] >= d - 0.05 for h in [*cut, *holes]): continue
                e = 0.02; S.col_slab(ctx, root, a, b, c, d, lambda x, y: flat(np.clip(x, a + e, b - e), np.clip(y, c + e, d - e)), 0.14, "food_soft", "lawn")
    return root
