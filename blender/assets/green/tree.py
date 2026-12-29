"""Garden trees. build(ctx, species, lod, seed, height, width, clear, open_)
species: oak (white oak: wider than tall, heavy level limbs, separate leaf masses), maple (red maple: egg-shaped, dense, forks low), crepe (crape myrtle, white, several stems), pine (loblolly), dogwood (kousa, in bloom, level layers).
lod 0: up to about 20 m from a camera (25 to 45 000 triangles), 1: 20 to 50 m (8 to 12 000), 2: only beyond 50 m (about 2000). Leaves have the same size in metres on every lod.
Origin: foot of the trunk at ground level. The trunk goes 12 cm into the ground."""
import math
import numpy as np
import hl
from green_common import UP, Bones, Mesh, bark, blobs, cards, deadwood, depth_of, fill, leaves, rng, roots, suckers, trunk_line, unit, PIECE, florets
META = {"id": "tree", "size": [10, 10, 12], "room": "ext_yard"}

# cards: number of leaf cards per lod; size: edge of a card in metres (lod 0 and 1: single sprays, lod 2: pieces of crown drawn at true scale); relief: bark plates (width, length, depth, segments round the trunk)
SPEC = {
    "oak": dict(h=12.0, w=13.0, clear=2.6, r0=0.262, lean=0.06, trunk=0.66, limbs=8, cards=(11000, 4400, 950), size=(0.44, 0.52, 0.95), bark="green_bark_oak", damp="green_bark_oak_damp", wood="green_twig_oak", leaf="green_oak_leaf", tile=(1.0, 1.0), up=0.10, step=0.27, flare=0.78, power=0.50, wave=0.12, look=(0.75, 0.62, 0.55), relief=(0.045, 0.13, 0.020, 60), roots=6, suckers=3),
    "maple": dict(h=11.0, w=8.2, clear=2.0, r0=0.185, lean=0.04, trunk=0.36, blobs=44, z=0.57, rz=0.43, low=-0.80, cards=(12000, 4200, 900), size=(0.40, 0.48, 0.90), bark="green_bark_maple", damp="green_bark_maple_damp", wood="green_twig_maple", leaf="green_maple_leaf", tile=(1.0, 1.0), up=0.30, step=0.25, flare=0.45, power=0.48, wave=0.07, look=(0.70, 0.66, 0.55), relief=(0.036, 0.16, 0.009, 54), roots=5, suckers=2),
    "dogwood": dict(h=4.6, w=4.8, clear=0.95, r0=0.070, lean=0.06, trunk=0.42, blobs=24, z=0.62, rz=0.36, cards=(5800, 2100, 460), size=(0.34, 0.42, 0.78), bark="green_bark_dogwood", wood="green_twig_maple", leaf="green_dogwood_leaf", tile=(0.4, 0.4), up=0.02, step=0.15, flare=0.25, look=(1.15, 0.38, 0.34), layers=0.52),
    "crepe": dict(h=5.6, w=5.0, clear=1.95, r0=0.052, lean=0.0, trunk=0.3, blobs=26, z=0.67, rz=0.34, vase=0.55, cards=(7400, 2200, 480), size=(0.30, 0.38, 0.72), bark="green_bark_crepe", wood="green_twig_crepe", leaf="green_crepe_leaf", tile=(1.1, 1.1), up=0.26, step=0.16, flare=0.15, look=(0.70, 0.66, 0.50)),
}

def crown(G, s, h, w):
    c = np.array([0, 0, s["z"] * h]); R = np.array([w / 2, w / 2, s["rz"] * h])
    if s.get("lifted"): top = (s["z"] + s["rz"]) * h; R[2] = (top - s["clear"]) / 2; c[2] = s["clear"] + R[2]
    v = s.get("vase", 0.0); C, r = blobs(G, s["blobs"], c, R, (0.58, 0.92), (0.115, 0.215), low=s.get("low", -0.55), skip=0.16 + 0.45 * s.get("gap", 0.0)); az = np.arctan2(C[:, 1], C[:, 0]); a1, a2, a3 = G.uniform(0, 6.28, 3); q = (C[:, 2] - c[2]) / R[2]; C[:, :2] *= (1 + 0.13 * np.sin(az + a1) + 0.09 * np.sin(az * 2 + a2) + 0.07 * np.sin(az * 3 + a3 + C[:, 2]))[:, None] * (1 + v * np.clip(q, -1, 0.5))[:, None]
    if not v and "trunk" in s and s["trunk"] < 0.40: C[:, :2] *= (1.10 - 0.42 * np.clip(q + 0.35, 0, 1.3) ** 1.5)[:, None]          # egg: widest below the middle
    inner = max(5, s["blobs"] // 5); C = np.concatenate([C, c + unit(G.normal(0, 1, (inner, 3))) * G.uniform(0.1, 0.4, (inner, 1)) * R]); r = np.concatenate([r, np.full(inner, 0.20 * w)])
    low = s["clear"] + 0.55 * (1 + np.sin(np.arctan2(C[:, 1], C[:, 0]) + a2)) * min(1.0, h / 11) * (1 if h > 7 else 0.5); ok = C[:, 2] - r * 0.7 > low; C[~ok, 2] = low[~ok] + r[~ok] * 0.7; return c, C, r          # the lower edge rises and falls by a metre round the tree

def limb(G, p, az, el, el_end, L, step, kink=0.30, sag=0.0):
    """A heavy branch that changes its direction by 10 to 25 degrees every two or three steps."""
    X = [np.array(p, float)]; k = max(3, int(L / step)); a, e = az, el; da = de = 0.0
    for i in range(k):
        if i % 2 == 0: da, de = G.normal(0, kink) * (1 if G.random() < 0.8 else 1.5), G.normal(0, kink * 0.6)
        q = (i + 1) / k; a += da * 0.5; e = el + (el_end - el) * min(1, q * 1.8) + de - sag * q; a += (az - a) * 0.10; X.append(X[-1] + np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]) * L / k)
    return np.array(X[1:])

def oak_frame(G, B, s, h, w, step):
    """Trunk with a leader and heavy limbs, each of them carries its own mass of leaves. Returns centres and radii of the leaf balls."""
    T = trunk_line(G, h * s["trunk"], s["lean"], step, s["wave"]); ids = B.line(T); n = s["limbs"]; C, r = [], []; az = G.uniform(0, 6.28); lo = s["clear"] * (0.98 if s.get("lifted") else 0.88); gap = s.get("gap", 0.0)
    def mass(c, R, k, flat=0.62):
        d = unit(G.normal(0, 1, (k, 3))); C.append(np.concatenate([[c], c + d * R * G.uniform(0.55, 0.85, (k, 1)) * np.array([1, 1, flat])])); r.append(np.concatenate([[R * 0.62], R * G.uniform(0.40, 0.60, k)]))
    for i in range(n):
        f = i / (n - 1); z = lo + (h * 0.55 - lo) * f ** 1.1 + G.uniform(-0.25, 0.25); j = int(np.clip(np.searchsorted(T[:, 2], z), 1, len(T) - 1)); az += 2.399 + G.uniform(-0.35, 0.35); L = w / 2 * (0.86 - 0.24 * f) * G.uniform(0.80, 1.08); el = 0.42 + 0.50 * f; X = limb(G, T[j], az, el, 0.05 + 0.60 * f, L, step, sag=0.0 if s.get("lifted") else 0.22 * (i % 3 == 0)); q = B.line(X, ids[j]); R = w * G.uniform(0.135, 0.18) * (1 - 0.12 * f)
        mass(X[-1] + UP * R * 0.25, R, 6); m = X[int(len(X) * 0.58)]; b = az + G.choice([-1, 1]) * G.uniform(0.5, 0.95); Y = limb(G, m, b, 0.30 + 0.4 * f, 0.25, L * G.uniform(0.38, 0.52), step); B.line(Y, q[int(len(X) * 0.58)]); mass(Y[-1] + UP * R * 0.2, R * 0.80, 4)
        if G.random() > 0.08 + gap: mass(X[int(len(X) * 0.5)] + UP * (R * 0.95), R * 0.62, 3)
    top = T[-1]; mass(top + UP * w * 0.06, w * 0.17, 7, 0.8)
    for i in range(3 if gap < 0.3 else 2): a = az + 1.1 + i * 2.2; X = limb(G, T[int(len(T) * 0.88)], a, 0.95, 0.75, w * G.uniform(0.20, 0.27), step); B.line(X, ids[int(len(T) * 0.88)]); mass(X[-1], w * G.uniform(0.12, 0.15), 5, 0.75)
    C, r = np.concatenate(C), np.concatenate(r); low = lo + 0.25 if s.get("lifted") else s["clear"] * 0.95; bad = C[:, 2] - r * 0.55 < low; C[bad, 2] = low + r[bad] * 0.55; return C, r, len(ids)

def broadleaf(ctx, root, sp, s, lod, G, h, w):
    step = s["step"] * (1.0, 1.25, 2.0)[lod]; per = (46, 26, 9)[lod]; B = Bones(); c = np.array([0, 0, s.get("z", 0.60) * h]); tk = None
    if sp == "oak": C, r, tk = oak_frame(G, B, s, h, w, step); c = np.array([0, 0, h * 0.52]); per = (30, 17, 6)[lod]; first = tk
    else:
        c, C, r = crown(G, s, h, w)
        if sp == "crepe":                 # five or six stems out of one stool half a metre wide, each forks two or three times
            n = 6
            for i in range(n):
                a = i / n * 2 * math.pi + G.uniform(-0.3, 0.3); L = s["clear"] * G.uniform(0.62, 0.95); z = np.linspace(-0.12, L, 8); q = (z + 0.12) / (L + 0.12); d = G.uniform(0.15, 0.25) + (0.40 + G.uniform(-0.16, 0.2)) * q ** 1.25; b = a + 0.28 * np.sin(q * 3 + i); ids = B.line(np.stack([np.cos(b) * d, np.sin(b) * d, z], 1))
                for sd in (-1, 1): X = limb(G, B.P[ids[-1]], float(b[-1]) + sd * G.uniform(0.3, 0.8), 1.12, 0.85, h * G.uniform(0.17, 0.25), step, 0.22); B.line(X, ids[-1])
            first = 0
        elif sp == "maple":               # the trunk splits into three or four steep stems of unequal weight
            zf = max(s["clear"] * 0.95, h * 0.22) if not s.get("lifted") else s["clear"] * 0.86; ids = B.line(trunk_line(G, zf, s["lean"], step, s["wave"])); tk = len(ids); a = G.uniform(0, 6.28); n = 4
            for i in range(n): a += 2 * math.pi / n * G.uniform(0.75, 1.25); j = ids[-1 - min(i, 2) * (1 if i else 0)]; L = (h * 0.80 - zf) * (1.0, 0.86, 0.74, 0.62)[i]; X = limb(G, B.P[j], a, 1.02 - 0.10 * i, 1.30 - 0.12 * i, L, step, 0.20); B.line(X, j)
            first = tk - 2
        else: B.line(trunk_line(G, max(s["clear"] * 1.15, h * s["trunk"]), s["lean"], step, s.get("wave", 0.05))); lim = s["clear"] * (0.80 if sp != "dogwood" else 0.45); first = next((i for i, p in enumerate(B.P) if p[2] > lim), 0); tk = len(B.P)
    A, _ = fill(G, C, r, per); A = A[A[:, 2] > s["clear"]]; fixed = len(B.P)
    if s.get("layers"): q = s["layers"] * h / 4.6; k = np.floor(A[:, 2] / q); A[:, 2] = (k + 0.5) * q + (A[:, 2] / q - k - 0.5) * q * 0.30 + 0.10 * np.linalg.norm(A[:, :2], axis=1)          # level storeys that rise a little to the outside
    B.grow(A, G, step, reach=max(1.8, 0.30 * w) if lod < 2 else 0.5 * w, kill=step * (1.75, 1.7, 1.5)[lod], up=s["up"], first=first)
    if fixed < len(B.P) and h > 6:          # twigs wander too
        P = np.array(B.P); f = np.clip((np.linalg.norm(P[:, :2], axis=1) - 0.4) / 1.0, 0, 1)[:, None] * 0.075; ph = G.uniform(0, 6.28, 6); W = np.stack([np.sin(P[:, 1] * 4.1 + ph[0]) + np.sin(P[:, 2] * 5.3 + ph[1]), np.sin(P[:, 2] * 4.4 + ph[2]) + np.sin(P[:, 0] * 5.1 + ph[3]), np.sin(P[:, 0] * 4.3 + ph[4]) + np.sin(P[:, 1] * 5.6 + ph[5])], 1); P[fixed:] += (W * f)[fixed:]; B.P = list(P)
    r0 = s["r0"] * h / s["h"]; B.finish(r0, s.get("power", 0.46) if sp != "crepe" else 0.40, 2, tk or 0)
    if tk: t = np.arange(tk); zt = B.X[t, 2]; B.r[t] *= 1.06 - 0.14 * np.clip(zt / max(zt.max(), 0.1), 0, 1)
    M = Mesh(); rel = s.get("relief") if lod == 0 and h > 5.5 else None
    if rel and r0 < 0.15: rel = (rel[0] * 0.8, rel[1] * 0.8, rel[2] * 0.6, 48)
    bark(M, B, ctx.mat(s["bark"]), ctx.mat(s["wood"]), least=(0.0085, 0.013, 0.050)[lod] * (r0 / 0.2) ** 0.5, tile=s["tile"], flare=s["flare"], G=G, lod=lod, relief=rel, damp=ctx.mat(s["damp"]) if s.get("damp") else None)
    if lod == 0 and s.get("roots"): roots(M, G, r0 * 1.15, ctx.mat(s.get("damp", s["bark"])), s["roots"], s["tile"], (0.35, 0.85) if r0 > 0.16 else (0.15, 0.40))
    if lod == 0 and s.get("suckers"): suckers(M, rng("suckers", sp, int(h * 100)), B, ctx.mat(s["wood"]), ctx.mat(s["leaf"]), s["suckers"], 1.7, max(2.6, s["clear"]), size=s["size"][0] * 0.72)
    wood = M.tris(); n = int(s["cards"][lod] * min(1.35, max(0.32, h * w / (s["h"] * s["w"])))); sz = s["size"][lod] * (min(1.0, h / s["h"]) ** 0.25 if lod < 2 else 1.0); up, out, wild = s["look"]; thin = np.quantile(B.r, 0.86 if lod < 2 else 0.95); special = None
    if sp == "crepe" and lod < 2:          # flower panicles stand at the ends of the outermost shoots
        def special(ce, q, p, u): return np.where((q < 0.26) & (u < 0.50), np.array([2, 3, 6, 7])[(u * 7.99).astype(int) % 4], np.where((ce == 2) | (ce == 3), 0, np.where((ce == 6) | (ce == 7), 5, ce)))
    if sp == "dogwood":                    # bracts only on top of the storeys; close to the eye they are single flowers, see below
        def special(ce, q, p, u): return np.where((ce < 8) & (q > (0.30 if lod else -1.0)) & np.isin(ce, (1, 2, 3, 5, 6, 7)), np.where(u < 0.5, 0, 4), ce)
    leaves(M, B, G, n, sz, ctx.mat(s["leaf"]), c, C, thin, bough=lod == 2, up=up, out=out, wild=wild, floor=s["clear"] * {"oak": 0.92, "maple": 0.92, "crepe": 0.98}.get(sp, 0.72), cell=0.055 * w, dark=(0.40, 0.74), prune=(0.90, 0.92, 0.97)[lod], fold=(0.14, 0.30), droop=(0.02, 0.26) if sp != "dogwood" else (0.0, 0.10), special=special, cross=2 if sp != "dogwood" and lod < 2 else 1)
    if sp == "dogwood" and lod == 0:          # four broad bracts, 7 to 10 cm across, lying on the storeys and looking up
        g = rng("bracts", int(h * 100)); p, t, nn, a_, q = B.sprays; nn = unit(nn - t * (nn * t).sum(1, keepdims=True)); i = np.nonzero((q < 0.50) & (nn[:, 2] > 0.15))[0]; i = np.repeat(i[g.random(len(i)) < 0.21], 2); i = i[g.random(len(i)) < 0.75]; k = len(i); side = np.cross(nn[i], t[i]); u = g.uniform(0.52, 0.84, (k, 1)); florets(M, p[i] + t[i] * a_[i][:, None] * 1.414 * u + side * a_[i][:, None] * g.normal(0, 0.09, (k, 1)) + nn[i] * 0.022, unit(nn[i] * 0.8 + UP * 0.25 + g.normal(0, 0.14, (k, 3))), g.uniform(0.036, 0.050, k), PIECE["kousa"][0], ctx.mat("green_bract"), g)
    return M, wood, B

def needles(M, G, p, t, o, sz, ce, mat, k=8):
    """Brushes 20 to 50 m away: k bundles of needles that stand out of the twig all round, one narrow triangle each, longer and steeper towards the tip. A card with a picture of a brush became one closed
    shape there (its picture is only 64 points wide in the far stack), and the pines looked like trees with large flat leaves. p foot, t direction, o out of the crown, sz size (as for the cards), ce cell of the atlas."""
    n = len(p); a = unit(np.cross(t, unit(G.normal(0, 1, (n, 3))))); b = np.cross(t, a); s = (np.arange(k) + 0.5) / k; g = np.arange(k) * 2.39996 + G.uniform(0, 6.28, (n, 1)) + G.normal(0, 0.25, (n, k)); f = np.radians(74 - 56 * s) + G.normal(0, 0.12, (n, k)); q = sz[:, None]
    d = t[:, None] * np.cos(f)[..., None] + (a[:, None] * np.cos(g)[..., None] + b[:, None] * np.sin(g)[..., None]) * np.sin(f)[..., None]; d[..., 2] -= 0.10; d = unit(d.reshape(-1, 3)).reshape(n, k, 3); foot = p[:, None] + t[:, None] * (q * (-0.16 + 0.44 * s))[..., None]; L = q * (0.45 + 0.10 * s) * G.uniform(0.82, 1.15, (n, k)); w = q * 0.066 * G.uniform(0.8, 1.2, (n, k))
    x = unit(np.cross(d.reshape(-1, 3), unit(G.normal(0, 1, (n * k, 3))))).reshape(n, k, 3); V = np.stack([foot - x * w[..., None], foot + x * w[..., None], foot + d * L[..., None]], 2).reshape(-1, 3)
    c = np.repeat(ce[:, None], k, 1); u0, v0 = (c % 4) / 4, 1 - (c // 4 + 1) / 4; e = math.pi / 4 + G.uniform(-0.62, 0.62, (n, k)); m = 0.40 + 0.14 * G.random((n, k)); P = lambda r, z: np.stack([u0 + (m + np.cos(e) * r - np.sin(e) * z) / 4, v0 + (m + np.sin(e) * r + np.cos(e) * z) / 4], -1); uv = np.stack([P(0.0, -0.030), P(0.0, 0.030), P(0.25, 0.0)], 2).reshape(-1, 3, 2)
    N = unit(np.repeat(unit(o + UP * 0.6), k, 0) * 0.55 + d.reshape(-1, 3) * 0.45); M.add(V, np.arange(len(V)).reshape(-1, 3), uv, np.repeat(N[:, None], 3, 1), mat)

def pine(ctx, root, lod, G, h, w):
    """Loblolly pine: straight trunk, bare for the lower half with stubs of dead branches, then 9 to 11 storeys of branches with air between them. The needles stand in round brushes at the ends of the twigs."""
    B = Bones(); T = trunk_line(G, h, 0.03, 0.45, 0.10); ids = B.line(T); z0 = h * 0.46; az = G.uniform(0, 6.28); top = len(ids); nl = 10; tuft = []
    def at(z): i = min(int(np.searchsorted(T[:, 2], z)), len(T) - 1); return ids[i], T[i]
    for y in range(nl):
        f = y / (nl - 1); z = z0 + (h * 0.965 - z0) * f ** 0.88 + G.uniform(-0.15, 0.15); L = w / 2 * (0.62 + 0.62 * math.sin(math.pi * min(1, 0.20 + f * 0.75)) ** 1.2) * (1 - 0.74 * f ** 2.0); m = int(G.integers(3, 6)) if y else 2; az += 1.0
        for b_ in range(m):
            az += 2 * math.pi / m * G.uniform(0.65, 1.35); q, p = at(z + G.uniform(-0.12, 0.12)); l = L * G.uniform(0.55, 1.15); el = 0.10 + 0.70 * f + G.uniform(-0.12, 0.15); d = np.array([math.cos(az), math.sin(az), 0]); k = max(3, int(l / (0.32 if lod < 2 else 0.7))); node = q; pos = p.copy(); side = 1; cv = G.uniform(-0.35, 0.35)
            for i in range(k):
                s = (i + 1) / k; e = el - 0.22 * math.sin(math.pi * s) + 0.50 * s * s; a = cv * s + G.normal(0, 0.10); dd = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), 0]); pos = pos + (dd * math.cos(e) + UP * math.sin(e)) * l / k + G.normal(0, 0.02, 3); node = B.add(pos, node)
                if s > 0.36 and lod < 2:
                    for sd in ((side,) if G.random() < 0.15 else (1, -1)):
                        g = l * 0.30 * (1.15 - 0.62 * s) * G.uniform(0.7, 1.25); b = unit(dd * 0.80 + np.cross(UP, dd) * sd * G.uniform(0.6, 1.0) + UP * G.uniform(0.10, 0.45)); n2, q2 = node, pos.copy(); kk = max(1, int(g / 0.28))
                        for j in range(kk):
                            b = unit(b + UP * 0.16 + G.normal(0, 0.08, 3)); q2 = q2 + b * g / kk; n2 = B.add(q2, n2)
                            if lod == 0 or j % 2: b2 = unit(b * 0.6 + np.cross(UP, b) * G.choice([-1, 1]) * 0.7 + UP * G.uniform(0.1, 0.5)); B.add(q2 + b2 * G.uniform(0.13, 0.24), n2)
                    side = -side
    B.finish(0.155 * h / 15, 0.47, 1, top); t = np.arange(top); B.r[t] = 0.185 * h / 15 * (1 - 0.93 * np.clip(B.X[t, 2] / h, 0, 1) ** 1.25); M = Mesh(); bark(M, B, ctx.mat("green_bark_pine"), ctx.mat("green_twig_pine"), least=(0.0085, 0.013, 0.030)[lod], tile=(1.25, 1.25), flare=0.26, G=G, lod=lod, relief=(0.085, 0.17, 0.014, 52) if lod == 0 else None)
    if lod < 2: deadwood(M, G, B, ctx.mat("green_twig_pine"), (18, 9)[lod], h * 0.20, h * 0.48, (0.10, 0.60), (0.008, 0.019), 0.35)
    wood = M.tris(); ok = np.nonzero((np.arange(len(B.X)) >= top) & (B.kids == 0))[0]; near = np.nonzero((np.arange(len(B.X)) >= top) & (B.kids > 0) & (B.r < 0.016))[0]; more = near[G.random(len(near)) < (0.75, 0.60, 0.0)[lod]]; i = np.concatenate([ok, more]); n = len(i); a, b = B.X[B.parent[i]], B.X[i]; t = unit(unit(b - a) * 0.8 + UP * 0.32 + G.normal(0, 0.24, (n, 3))); p = b + 0; c = np.array([0, 0, h * 0.75]); o = unit(p - np.array([0, 0, 1]) * p[:, 2:3]); q = depth_of(p, c, 0.45).argsort().argsort() / n; r = G.random(n); sz = (0.50, 0.58, 0.95)[lod] * G.uniform(0.82, 1.16, n)
    ce = np.where(q < 0.50, (r * 8).astype(int), np.where(q < 0.80, 8 + (r * 2).astype(int), 10 + (r * 2).astype(int))) if lod < 2 else np.where(q < 0.45, 12 + (r * 2).astype(int), np.where(q < 0.8, 14, 15)); m = (3, 2, 2)[lod]; ax = unit(np.cross(t, unit(G.normal(0, 1, (n, 3))))); ay = np.cross(t, ax)
    if lod == 1: needles(M, G, p, t, o, sz, ce, ctx.mat("green_pine_needles")); return M, wood, B
    for k in range(m):          # a brush: cards through one axis, turned against each other
        g = math.pi * k / m + 0.2; cards(M, p - t * (sz * 0.62)[:, None], t, ax * math.cos(g) + ay * math.sin(g), sz, np.where((ce < 8), (ce + 3 * k) % 8, ce), ctx.mat("green_pine_needles"), 0.05, 0.0, unit(o + UP * 0.6), 0.45, G.random(n) < 0.5)
    return M, wood, B

def build(ctx, species="oak", lod=0, seed=0, height=None, width=None, clear=None, open_=0.0):
    """clear: height of the lowest branches. open_: 0 dense, 0.5 a crown with large gaps and half of the leaves."""
    G = rng(species, seed); root = ctx.root(f"tree_{species}"); s = dict(SPEC.get(species, SPEC["oak"]))
    if clear: s.update(clear=clear, lifted=True)
    if open_: s.update(gap=open_, cards=tuple(int(c * (1 - 0.55 * open_)) for c in s["cards"]))
    h = height or (s["h"] if species != "pine" else 15.0); w = width or ((s["w"] * h / s["h"]) if species != "pine" else 6.4)
    if not clear and species in ("oak", "maple") and h < 9: s["clear"] = max(1.7, s["clear"] * h / s["h"] * 1.15)          # street trees: nobody bumps his head
    M, wood, B = pine(ctx, root, lod, G, h, w) if species == "pine" else broadleaf(ctx, root, species, s, lod, G, h, w)
    M.obj("tree", root); print(f"tree {species} lod {lod}: {M.tris()} triangles, wood {wood}, {len(B.X)} nodes")
    if lod < 2:
        if species == "crepe": ctx.col(root, (0.55, 0.55, 1.6), (0, 0, 0.8))
        else: r = float(B.r[0]) * 1.7; ctx.col(root, (r, r, 2.4), (0, 0, 1.1)); ctx.col(root, (r, r, 2.4), (0, 0, 1.1), (0, 0, 45))
    return root
