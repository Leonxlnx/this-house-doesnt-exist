"""Rugs of the upper floor, drawn on the sheet `rug`. kind: runner (0.66 x 3.66, hall, low wool pile, 8 mm; one corner is turned over, a ripple where people start to run) | flat (1.20 x 1.80, teal stripes, 5 mm) | kilim (1.20 x 1.80, fringe).
Origin: floor, middle; length along Y. flip = distance of the fold from the corner (0 = lies flat), corner = which one (+-1, +-1), ripple = (y, height) of the wave; only the runner has both by itself, () = none. size = another width and length.
The kilim must keep flip = 0: its fringe does not fold with it. under = (x, y0, y1): from x to the +X edge something lies under the wave, there the collider has a gap between y0 and y1."""
from decor_common import *
META = {"id": "rug", "size": [0.66, 3.66, 0.030], "room": "f2_hall"}
KIND = {"runner": ((0.66, 3.66), 0.0080, "runner"), "flat": ((1.20, 1.80), 0.0050, "flat"), "kilim": ((1.20, 1.80), 0.0050, "kilim")}
G = 0.0006

def _steps(half, coarse, fine):
    """Grid lines from -half to half: `coarse` apart, about 22 mm apart inside the ranges of `fine` [(a, b), ...]."""
    out = [-half]
    while out[-1] < half - 1e-6:
        y = out[-1]; near = any(a - 0.001 <= y <= b for a, b in fine); d = 0.022 if near else coarse
        if not near: ahead = [a - y for a, _ in fine if y < a]; d = min([d] + ahead) if ahead else d
        out.append(min(y + max(d, 0.004), half))
    if len(out) > 2 and out[-1] - out[-2] < 0.006: out.pop(-2)
    return np.array(out)

def build(ctx, seed=0, kind="runner", size=None, flip=None, corner=(1, 1), ripple=None, under=None):
    k = K(ctx, seed); root = ctx.root("rug"); (w, h), t, name = KIND[kind]; w, h = size or (w, h); run_ = kind == "runner"; flip = (0.15 if run_ else 0.0) if flip is None else flip; ripple = ((-0.62, 0.011) if run_ else ()) if ripple is None else ripple; hw, hh = w / 2, h / 2; sx, sy = corner; fine = []; R = 0.0165; leg = flip * 1.62
    if flip: fine.append((hh - leg - 0.03, hh + 0.01) if sy > 0 else (-hh, -hh + leg + 0.03))
    if ripple: fine.append((ripple[0] - 0.14, ripple[0] + 0.14))
    X = _steps(hw, 0.075, [(hw - leg - 0.03, hw + 0.01) if sx > 0 else (-hw, -hw + leg + 0.03)] if flip else []); Y = _steps(hh, 0.095, fine); x, y = np.meshgrid(X, Y); J, I = x.shape; P = np.stack([x, y, np.full_like(x, G)], 2); lay = lambda q: np.stack([q[..., 0].ravel(), q[..., 1].ravel(), np.zeros(q[..., 0].size)], 1)
    low = np.zeros_like(x)
    if ripple: low = ripple[1] * np.exp(-((y - ripple[0] - 0.05 * x / hw) / 0.052) ** 2) * np.clip(0.62 + 0.48 * x / hw, 0, 1)          # higher at one side, it runs out before the other
    P[..., 2] += low; N = np.zeros_like(P); N[..., 2] = 1; gy = np.gradient(P[..., 2], axis=0) / np.gradient(y, axis=0); N[..., 1] = -gy; N /= np.linalg.norm(N, axis=2, keepdims=True); fold = np.zeros_like(x)
    if flip:                                                       # the corner bends round a loose roll of radius R and comes down on the pile again
        a = RAD(50); d = np.array([sx * math.cos(a), sy * math.sin(a)]); s = (x - sx * hw) * d[0] + (y - sy * hh) * d[1] + flip; on = s > 0; reach = flip - math.pi * R; more = math.asin(min(0.5, (2 * R - 2 * t - 0.001) / reach)); tm = math.pi + more
        th = np.clip(s / R, 0, tm); rest_ = np.maximum(s - R * tm, 0); off = R * np.sin(th) + rest_ * math.cos(tm); z = R * (1 - np.cos(th)) + rest_ * math.sin(tm); z = np.where(s > R * tm, np.maximum(z, 2 * t + 0.0012), z)
        Q = P.copy(); Q[..., 0] = x - d[0] * s + d[0] * off; Q[..., 1] = y - d[1] * s + d[1] * off; Q[..., 2] = G + z; P = np.where(on[..., None], Q, P); n = np.stack([-d[0] * np.sin(th), -d[1] * np.sin(th), np.cos(th)], 2); N = np.where(on[..., None], n, N); fold = np.clip(s + 0.03, 0, 1)
    wave = 0.0009 * noise(lay(np.stack([x, y], 2)) + seed, 5, 3).reshape(J, I) + 0.0005 * noise(lay(np.stack([x, y], 2)) + seed, 22, 4).reshape(J, I); topv = P + N * (t + wave)[..., None]; V = np.concatenate([topv.reshape(-1, 3), P.reshape(-1, 3)]); B = I * J; F, UV, M = [], [], []
    _, u0, v0, u1, v1, pw, ph = CELL[name]; e = 1.5 / 2048; uu = u0 + e + (x / w + 0.5) * (u1 - u0 - 2 * e); vv = v0 + e + (y / h + 0.5) * (v1 - v0 - 2 * e)
    for j in range(J - 1):
        for i in range(I - 1):
            c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * I + b for a, b in c]); UV += [(uu[p], vv[p]) for p in c]; M.append(0)
            if any(fold[p] > 0 or low[p] > 0.0010 for p in c): c = c[::-1]; F.append([B + a * I + b for a, b in c]); UV += [(x[p], y[p]) for p in c]; M.append(1)          # underside only where it can be seen
    rim = [(0, i) for i in range(I - 1)] + [(j, I - 1) for j in range(J - 1)] + [(J - 1, i) for i in range(I - 1, 0, -1)] + [(j, 0) for j in range(J - 1, 0, -1)]; run = 0.0
    for i, a in enumerate(rim):
        b = rim[(i + 1) % len(rim)]; F.append([a[0] * I + a[1], B + a[0] * I + a[1], B + b[0] * I + b[1], b[0] * I + b[1]]); q = run + math.hypot(x[a] - x[b], y[a] - y[b]); UV += [(t, run), (0, run), (0, q), (t, q)]; run = q; M.append(2)
    parts = [np_mesh("rug_body", V, F, UV, [k.m("decor_rug"), k.m("liv_rug_back"), k.m("liv_yarn_ivory")], None, angle=60, mat_index=M)]
    if kind == "kilim": parts.append(hl.load_asset("living/rug")._fringe(w, hh, t, 0.055, 0.024, k.m("liv_yarn_ivory"), random.Random(seed + 4)))
    join_at(parts, "rug_body", root); 
    if under: xs, y0, y1 = under; k.cols(root, ((w, hh + y0, t), (0, (y0 - hh) / 2, t / 2)), ((w, hh - y1, t), (0, (hh + y1) / 2, t / 2)), ((xs + hw, y1 - y0, t), ((xs - hw) / 2, (y0 + y1) / 2, t / 2)))
    else: k.cols(root, ((w, h, t), (0, 0, t / 2)))
    return root
