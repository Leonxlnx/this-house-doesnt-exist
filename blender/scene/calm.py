"""Last step of the clean-up of a light map: the stains that are left on frames, mouldings and walls.

A casing or a crown moulding is two to four texels wide. The denoiser sees no surface there, only a line, and leaves streaks of 10 to 30 percent; the wide filter
of clean.py stays inside one chart and has little to mix. Here all charts of a room help each other: the light is added up in flat boxes (wide along the surface, thin
across it, separate for every direction a surface faces) and read back between the box centres. Where a texel differs from this calm light by no more than stains do, it
takes the calm light. Where it differs by more (sun, the shadow of a table) it stays as it is, and it does not count in the second round, so nothing gets a halo.
Only numpy: can be tried on stored maps (build/lm/raw/<room>_sky_clean.npy)."""
import numpy as np

NARROW = 9                                   # texels: charts thinner than this are frames, mouldings, legs, edges
#            box along, box across, difference that is a stain for certain, difference that is real light for certain
FINE, BROAD = (0.30, 0.035, 0.35, 0.90), (0.32, 0.05, 0.15, 0.38)
PATCH = 0.12                                 # metres: real light comes in patches. A spot smaller than this that stands alone is a stain however strong it is

def boxes(p, n, along, across, lo):
    """For every place its 8 boxes in each of the 3 directions it faces: yields (direction, axis, box numbers, weights). Dense numbers, no search."""
    for ax in range(3):
        w = n[:, ax] ** 2; on = np.nonzero(w > 0.03)[0]
        if not len(on): continue
        size = np.full(3, along); size[ax] = across; g = (p[on] - lo) / size + 0.5; b = np.floor(g).astype(np.int64); yield ax, on, b, g - b, w[on], n[on, ax] < 0, size

def calm_light(p, n, v, weight, q, m, along, across):
    """(light around the places q with the normals m, how much is known there) from the texels p, n with the light v."""
    lo, hi = np.minimum(p.min(0), q.min(0)) - 1e-3, np.maximum(p.max(0), q.max(0)) + 1e-3; out, know, used = np.zeros((len(q), v.shape[1])), np.zeros(len(q)), np.zeros(len(q)); there = {ax: x for ax, *x in boxes(q, m, along, across, lo)}
    for ax, on, b, f, w, neg, size in boxes(p, n, along, across, lo):
        if ax not in there: continue
        dim = np.ceil((hi - lo) / size).astype(np.int64) + 3; N = int(dim.prod()) * 2; num = lambda b, neg: ((b[:, 0] * dim[1] + b[:, 1]) * dim[2] + b[:, 2]) * 2 + neg; s, c = np.zeros((N, v.shape[1])), np.zeros(N); corners = [np.array(((k >> 2) & 1, (k >> 1) & 1, k & 1)) for k in range(8)]
        for o in corners:
            i = num(b + o, neg); h = np.prod(np.where(o, f, 1 - f), 1) * w * weight[on]; c += np.bincount(i, h, N)
            for k in range(v.shape[1]): s[:, k] += np.bincount(i, h * v[on, k], N)
        on2, b2, f2, w2, neg2, _ = there[ax]; got, c2 = np.zeros((len(on2), v.shape[1])), np.zeros(len(on2))
        for o in corners: i = num(b2 + o, neg2); h = np.prod(np.where(o, f2, 1 - f2), 1); got += s[i] * h[:, None]; c2 += c[i] * h
        a = w2 * (c2 > 1e-6); out[on2] += got / np.maximum(c2, 1e-9)[:, None] * a[:, None]; know[on2] += np.minimum(c2 / 4, 1) * a; used[on2] += a
    total = np.zeros(len(q))
    for ax, (on2, b2, f2, w2, neg2, _) in there.items(): total[on2] += w2
    return out / np.maximum(used, 1e-9)[:, None], know / np.maximum(total, 1e-9)

def finish(pic, ok, npz, atlas, texels, clean):
    """For bake.py: the calm map with the texels that have no light of their own filled again and a new rim. Returns (map, report)."""
    spot = pic[:clean.NOWHERE, :clean.NOWHERE].copy(); report = calm(pic, ok, npz, texels)
    try: report["stairs"] = flights(pic, ok, npz, texels)
    except Exception as e: report["stairs"] = "left alone: " + repr(e)[:200]      # a stair is never worth the light of a whole room
    own = atlas.per_chart(np.ones(ok.shape), ok & atlas.on) > 0; again = clean.fill(np.where(ok[..., None], pic, 0).astype(np.float32), ok & atlas.on, atlas)
    pic = np.where((atlas.on & ~ok & own[atlas.at])[..., None], again, pic); pic = clean.spread(np.where(atlas.on[..., None], pic, 0).astype(np.float32), atlas.on, 3); pic[:clean.NOWHERE, :clean.NOWHERE] = spot; return pic, report

def calm(pic, ok, npz, texels, rounds=2):
    """Changes pic where it is stained and returns a report. ok: texels with light of their own; texels: carry.texels."""
    t, p, d, at = texels(npz); good = ok.ravel()[at]; t, p, at = t[good], p[good], at[good]; P = npz["P"].astype(np.float64); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))[t]
    flat = pic.reshape(-1, 3); v = flat[at].astype(np.float64); L = v.sum(1); r = npz["rects"]; thin = (np.minimum(r[:, 2], r[:, 3]) < NARROW)[npz["chart"][t]]; kind = np.asarray(npz["kind"] if "kind" in npz else npz["inner"])[npz["chart"][t]]; report = {}
    slant = (n * n).max(1) < 0.9          # a slope under the roof faces two directions at once: among upright and level surfaces it took the light of the skylight wells, a white ring round each of them (27 Dec)
    for name, part, (along, across, stain, real) in (("narrow", thin & ~slant & (kind == 0), FINE), ("broad", ~thin & ~slant & (kind == 0), BROAD), ("narrow slopes", thin & slant & (kind == 0), FINE), ("broad slopes", ~thin & slant & (kind == 0), BROAD)):
        i = np.nonzero(part)[0]
        if len(i) < 50: continue
        w = np.ones(len(i))
        for _ in range(rounds):
            W, know = calm_light(p[i], n[i], v[i], w, p[i], n[i], along, across); B = np.maximum(W.sum(1), 1e-9); x = np.clip((np.abs(L[i] - B) / B - stain) / (real - stain), 0, 1); keep = x * x * (3 - 2 * x); near = calm_light(p[i], n[i], keep[:, None], np.ones(len(i)), p[i], n[i], PATCH, across)[0][:, 0]; near = np.clip((near - 0.25) / 0.35, 0, 1); keep = keep * near * near * (3 - 2 * near); w = np.maximum(1 - keep, 1e-3)
        a = (1 - keep) * np.clip(know, 0, 1); flat[at[i]] = (v[i] + (W - v[i]) * a[:, None]).astype(flat.dtype); report[name] = [len(i), round(float(a.mean()), 3), round(float((np.abs(L[i] - B) / B * a).mean()), 4)]
    return report

PIECES, REAL = 8, 2.6                        # places along a tread; how many times lighter or darker than its flight a place must be to be sun or shadow and no noise
def flights(pic, ok, npz, texels):
    """Treads of one flight: every place gets the light that the treads above and below it (two each way) agree on, as a straight line up the flight. Changes pic, returns [flights, treads, largest step between
    two neighbours before, after]. A tread is a level chart 0.18 to 0.40 m deep and at least 0.7 m wide; three or more of them, each 0.12 to 0.23 m above the last and 0.18 to 0.36 m further on, are a flight."""
    t, p, d, at = texels(npz); good = ok.ravel()[at]; t, p, at = t[good], p[good], at[good]; P = npz["P"].astype(np.float64); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    ch = npz["chart"]; on = np.nonzero(n[t, 2] > 0.95)[0]; c = ch[t[on]]; o = np.argsort(c, kind="stable"); on, c = on[o], c[o]; flat = pic.reshape(-1, 3); T = []
    for i in np.split(np.arange(len(c)), np.nonzero(np.diff(c))[0] + 1):
        if len(i) < 24: continue
        q = p[on[i]]; lo, hi = q.min(0), q.max(0); e = hi - lo; ax = int(e[1] > e[0])
        if e[2] < 0.02 and 0.15 < e[1 - ax] < 0.42 and e[ax] > 0.65: T.append(dict(i=on[i], mid=(lo + hi) / 2, ax=ax, lo=lo[ax], hi=hi[ax]))
    T.sort(key=lambda x: x["mid"][2]); runs, used = [], set(); stats = [0, 0, 1.0, 1.0]
    for a in range(len(T)):
        if a in used: continue
        run = [a]; used.add(a)
        for b in range(a + 1, len(T)):
            u, v = T[run[-1]], T[b]; k = u["ax"]
            if b not in used and v["ax"] == k and 0.12 < v["mid"][2] - u["mid"][2] < 0.23 and 0.18 < abs(v["mid"][1 - k] - u["mid"][1 - k]) < 0.36 and abs(v["mid"][k] - u["mid"][k]) < 0.3: run.append(b); used.add(b)
        if len(run) > 2: runs.append(run)
    for run in runs:
        k = T[run[0]]["ax"]; lo, hi = min(T[a]["lo"] for a in run), max(T[a]["hi"] for a in run); m = len(run); L = np.full((m, PIECES, 3), np.nan)
        for j, a in enumerate(run):
            x = np.clip(((p[T[a]["i"], k] - lo) / (hi - lo) * PIECES).astype(int), 0, PIECES - 1); v = flat[at[T[a]["i"]]].astype(np.float64)
            for s in range(PIECES):
                if (x == s).any(): L[j, s] = v[x == s].mean(0)
        Y = L.sum(2); know = np.isfinite(Y); z = np.arange(m, dtype=float); want = np.where(know[..., None], L, 0.0); real = np.zeros((m, PIECES), bool)
        for again in range(2):          # what is sun or a deep shadow does not count for the others in the second round, and stays
            for j in range(m):
                for s in range(PIECES):
                    w = np.maximum(0, 1 - np.abs(z - j) / 3)[:, None] * np.maximum(0, 1 - np.abs(np.arange(PIECES) - s) / 2)[None] * (know & ~real)
                    if w.sum() < 1.2: want[j, s] = np.where(know[j, s], L[j, s], 0); continue
                    dz = np.broadcast_to((z - j)[:, None], w.shape); S0, S1, S2 = w.sum(), (w * dz).sum(), (w * dz * dz).sum(); D = S0 * S2 - S1 * S1; vl = np.where(know[..., None], L, 0)
                    a0, a1 = (w[..., None] * vl).sum((0, 1)), ((w * dz)[..., None] * vl).sum((0, 1)); want[j, s] = np.clip((S2 * a0 - S1 * a1) / D, 0.5 * a0 / S0, 1.6 * a0 / S0) if D > 1e-6 else a0 / S0
            if again: break
            q = np.where(know, Y, 1) / np.maximum(want.sum(2), 1e-12); real = know & ((q > REAL) | (q < 1 / REAL))
        gain = np.where((know & ~real)[..., None], want / np.maximum(np.where(know[..., None], L, 1), 1e-9), 1.0); step = lambda q: float(np.nanmax(np.abs(np.diff(np.log(np.maximum(np.nanmean(q, 1), 1e-9)), axis=0)))); after = np.where(know[..., None], L * gain, np.nan).sum(2)
        for j, a in enumerate(run):
            i = T[a]["i"]; x = np.clip((p[i, k] - lo) / (hi - lo) * PIECES - 0.5, 0, PIECES - 1); s = np.minimum(x.astype(int), PIECES - 2); f = (x - s)[:, None]; flat[at[i]] = (flat[at[i]] * (gain[j, s] * (1 - f) + gain[j, s + 1] * f)).astype(flat.dtype)
        stats = [stats[0] + 1, stats[1] + m, round(max(stats[2], float(np.exp(step(Y)))), 2), round(max(stats[3], float(np.exp(step(after)))), 2)]
    return stats
