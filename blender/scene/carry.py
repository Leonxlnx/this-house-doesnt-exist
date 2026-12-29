"""After a change in a room: the old light on the new surfaces, so that the room is not dark until the next bake.

bake.py keeps the geometry its maps belong to (build/lm/raw/<room>_geo.npz). When assemble.py writes a new atlas, every texel looks up what the old maps
say about its place: exactly where the triangle is still there, else from the light around it that falls on surfaces facing the same way. New things
have no shadow yet and the place of old things keeps one, until bake.py has done its first passes. Such maps are marked "moved": true.
The samples of bake.py survive as well, everywhere but near the change (samples()).
"""
import glob, json, os
import numpy as np
import scenelib as sl
import calm, clean, inside
from scenelib import BUILD

CELLS = (0.06, 0.25, 1.0, 5.0)              # metres: sizes of the boxes in which light is averaged for surfaces that are new
NEAR, CHANGE = (0.25, 0.5, 1.0, 2.0), 0.4   # boxes of these sizes, in metres, in which new and gone surfaces add up to more than CHANGE * size^2 count as changed, together with the boxes around
                                            # them. Why 0.4: A square metres at a distance d change about A / (4 pi d^2) of the light, less than 5 % beyond 1.3 * sqrt(A)

def keep(room, npz, layout):
    """Called by bake.py together with the first map of a layout."""
    f = f"{BUILD}/lm/raw/{room}_geo.npz"
    try:
        with np.load(f) as z:
            if str(z["layout"]) == layout: return
    except (OSError, ValueError, KeyError): pass
    np.savez_compressed(f + ".tmp.npz", layout=layout, P=npz["P"].astype(np.float32), uv=npz["uv"].astype(np.float32), **{k: npz[k] for k in ("size", "chart", "inner", "kind", "rects", "rest") if k in npz}); os.replace(f + ".tmp.npz", f)

def texels(npz):
    """(triangle, place, direction class) of every texel with a surface, and its index in the flat map."""
    tid, O, Jx, Jy = inside.raster(npz); y, x = np.nonzero(tid >= 0); t = tid[y, x]; P = npz["P"].astype(np.float64); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); k = np.argmax(np.abs(n), 1); d = k * 2 + (n[np.arange(len(n)), k] < 0); return t, O[t] + x[:, None] * Jx[t] + y[:, None] * Jy[t], d[t], y * int(npz["size"]) + x

def lookup(pic, uv):
    """Bilinear, uv in texels (centres at whole numbers)."""
    S = pic.shape[0]; q = np.clip(uv, 0, S - 1.001); i = q.astype(np.int64); f = (q - i).astype(np.float32); g = lambda x, y: pic[y, x]; a, b, x, y = f[:, :1], f[:, 1:], i[:, 0], i[:, 1]; return (g(x, y) * (1 - a) + g(x + 1, y) * a) * (1 - b) + (g(x, y + 1) * (1 - a) + g(x + 1, y + 1) * a) * b

def matching(old, new):
    """For every triangle of the new atlas the same one in the old atlas, or -1."""
    ia, ib = sl.triangle_ids(old["P"]), sl.triangle_ids(new["P"]); o = np.argsort(ia, kind="stable"); k = np.minimum(np.searchsorted(ia[o], ib), len(ia) - 1); return np.where(ia[o][k] == ib, o[k], -1)

def places(old, tri, p):
    """Where points on triangles of the old atlas lie in its map, 0 to 1."""
    A, uv = old["P"].astype(np.float64)[tri], old["uv"].astype(np.float64)[tri]; u, v, w = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0], p - A[:, 0]; uu, uw, vv, wu, wv = [(a * b).sum(1) for a, b in ((u, u), (u, v), (v, v), (w, u), (w, v))]; D = np.maximum(uu * vv - uw * uw, 1e-20)
    s, r = np.clip((vv * wu - uw * wv) / D, 0, 1)[:, None], np.clip((uu * wv - uw * wu) / D, 0, 1)[:, None]; return uv[:, 0] + s * (uv[:, 1] - uv[:, 0]) + r * (uv[:, 2] - uv[:, 0])

COVERED = 0.15                              # of the light within a metre on surfaces facing the same way: darker than this means that something lay on it or in it before
def even(out, new, t, p, at, same, shown):
    """New surfaces were chequered (every box one value), and what came out from under something was black: both read the light around them, without steps (calm.calm_light)."""
    P = new["P"].astype(np.float64); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))[t]; v = out[at].astype(np.float64); L = v.sum(1); i = np.nonzero(shown)[0]
    if len(i) < 50: return out
    key = ((np.floor(p[i]).astype(np.int64) + 5000) * [1, 100003, 10000600009]).sum(1) * 6 + np.argmax(np.abs(n[i]), 1) * 2 + (n[i, np.argmax(np.abs(n[i]), 1)] < 0); _, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1); black = L[i] < COVERED * (np.bincount(inv, weights=L[i]) / np.bincount(inv))[inv]
    sure, todo = i[same[i] & ~black], i[~same[i] | black]
    if len(sure) < 50 or not len(todo): return out
    got, left = np.zeros((len(todo), 3)), np.ones(len(todo))
    for size in (0.12, 0.3, 0.8, 2.0):
        r, know = calm.calm_light(p[sure], n[sure], v[sure], np.ones(len(sure)), p[todo], n[todo], size, size); a = left * np.clip(know * 2, 0, 1); got += r * a[:, None]; left -= a
    ok = left < 0.8; out[at[todo[ok]]] = (got[ok] / (1 - left[ok])[:, None]).astype(out.dtype); return out

def plan(old, new):
    """How to fill the new atlas from the old one: function (old map) -> new map, and the share of texels that kept their triangle."""
    S0, S1 = int(old["size"]), int(new["size"]); t, p, d, at = texels(new); t0, p0, d0, at0 = texels(old); match = matching(old, new)[t]; same = match >= 0; shown = (np.asarray(new["kind"] if "kind" in new else new["inner"]) == 0)[new["chart"][t]]; q = places(old, match[same], p[same]) * S0 - 0.5; levels = []
    for c in CELLS:
        h = lambda x, e: ((np.floor(x / c).astype(np.int64) + 5000) * [1, 100003, 10000600009]).sum(1) * 6 + e
        key, inv = np.unique(h(p0, d0), return_inverse=True); want = h(p[~same], d[~same]); j = np.minimum(np.searchsorted(key, want), len(key) - 1); levels.append((inv.reshape(-1), len(key), np.where(key[j] == want, j, -1)))
    def apply(pic):
        pic = pic.astype(np.float32); out = np.zeros((S1 * S1, 3), np.float32); out[at[same]] = lookup(pic, q); v0 = pic.reshape(-1, 3)[at0]; lit = v0.sum(1) > 0; new_at = at[~same]; todo = np.ones(len(new_at), bool)
        for inv, n, j in levels:
            c = np.bincount(inv[lit], minlength=n); mean = np.stack([np.bincount(inv[lit], weights=v0[lit, i], minlength=n) for i in range(3)], 1) / np.maximum(c, 1)[:, None]; m = todo & (j >= 0); m[m] = c[j[m]] > 0; out[new_at[m]] = mean[j[m]]; todo &= ~m
        if todo.any() and lit.any(): out[new_at[todo]] = np.median(v0[lit], 0)
        return even(out, new, t, p, at, same, shown).reshape(S1, S1, 3)
    return apply, float(same.mean())

DIM, ASIDE = 0.7, 0.35            # what a surface in a narrow gap gets of the light in front of the gap; and where nothing near it faces the same way (the underside of the only shelf), of the light on whatever is there
def blind(pic, ok, npz):
    """Charts of which not one texel has light of its own (they lie in gaps as a whole: the edge of a rug, a strip behind a leg, a book pressed against its neighbour)
    were a tenth of the usual light, and that is black in a bright room. Those that can be seen take the light that falls around them on surfaces facing the
    same way, else less of the light on any surface within a metre. Those behind doors stay dark. Changes pic, returns the number of charts."""
    S = int(npz["size"]); n = len(npz["rects"]); t, p, d, at = texels(npz); c = npz["chart"][t]; good = ok.ravel()[at]; kind = npz["kind"] if "kind" in npz else npz["inner"]; dark = (np.bincount(c[good], minlength=n) == 0) & (np.asarray(kind) == 0); need = dark[c]
    if not need.any() or not good.any(): return 0
    flat = pic.reshape(-1, 3); v = flat[at[good]]; todo = np.nonzero(need)[0]; took, got = np.zeros(n, bool), np.zeros((S, S), bool)
    for size, way, part in [(c, 1, DIM) for c in CELLS[:3]] + [(c, 0, ASIDE) for c in CELLS[1:3]]:
        h = lambda x, e: ((np.floor(x / size).astype(np.int64) + 5000) * [1, 100003, 10000600009]).sum(1) * 6 + e * way
        key, inv = np.unique(h(p[good], d[good]), return_inverse=True); inv = inv.reshape(-1); m = np.bincount(inv, minlength=len(key)); mean = np.stack([np.bincount(inv, weights=v[:, i], minlength=len(key)) for i in range(3)], 1) / m[:, None]; want = h(p[todo], d[todo]); j = np.minimum(np.searchsorted(key, want), len(key) - 1); hit = key[j] == want
        flat[at[todo[hit]]] = (mean[j[hit]] * part).astype(flat.dtype); took[c[todo[hit]]] = True; got.reshape(-1)[at[todo[hit]]] = True; todo = todo[~hit]
        if not len(todo): break
    for i in np.nonzero(took)[0]:                                          # corners of the chart without a surface: bilinear filtering reads them too
        x, y, w, h = npz["rects"][i]; box, own = pic[y:y + h, x:x + w], got[y:y + h, x:x + w]; box[~own] = box[own].mean(0)
    return int(took.sum())

def behind(npz):
    """Which triangles are behind doors and drawer fronts."""
    return npz["inner"].astype(bool)[npz["chart"]] if "chart" in npz and "inner" in npz else np.zeros(len(npz["P"]), bool)

def changed(old, new):
    """Test for places whose light may be another one, because something near them is new or gone: function (places, are they behind doors) -> bool.
    What changes in a cupboard matters only in there. "rest" are the surfaces without a chart: one that only came into view or left it is no change."""
    ids = [sl.triangle_ids(z["P"]) for z in (old, new)]; everything = [np.concatenate((i, z["rest"])) if "rest" in z else i for i, z in zip(ids, (old, new))]; other = [~np.isin(ids[0], everything[1]), ~np.isin(ids[1], everything[0])]
    front, back = [near(np.concatenate([z["P"][m & (behind(z) == b)] for z, m in zip((old, new), other)]).astype(np.float64)) for b in (False, True)]; return lambda p, inner: front(p) | (inner & back(p))

def near(P):
    """Test for places near these triangles: function (places) -> bool. The larger they are together, the further it reaches."""
    if not len(P): return lambda p: np.zeros(len(p), bool)
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; n = np.clip(np.ceil(np.sqrt(area) / (0.4 * NEAR[0])), 1, 40).astype(int); at, w = [], []
    for k in np.unique(n):                                                 # large triangles count in every box they cross
        T = P[n == k]; g = [((i + 1 / 3) / k, (j + 1 / 3) / k) for i in range(k) for j in range(k - i)]
        for u, v in g: at.append(T[:, 0] * (1 - u - v) + T[:, 1] * u + T[:, 2] * v); w.append(area[n == k] / len(g))
    at, w = np.concatenate(at), np.concatenate(w); code = lambda c: c[:, 0] + c[:, 1] * 20011 + c[:, 2] * 400440121; boxes = lambda p, size: code(np.floor(p / size).astype(np.int64) + 5000); r = (-1, 0, 1); around = code(np.array([[x, y, z] for x in r for y in r for z in r])); hot = []
    for size in NEAR: key, inv = np.unique(boxes(at, size), return_inverse=True); q = key[np.bincount(inv.reshape(-1), weights=w) > CHANGE * size * size]; hot.append(np.unique((q[:, None] + around[None]).ravel()))
    return lambda p: np.any([np.isin(boxes(p, size), h) for size, h in zip(NEAR, hot)], 0)

def samples(old, new):
    """For the raw samples: function ([maps of the old atlas], mask) -> ([maps of the new one], texels where they still hold), and the share of those."""
    S0, S1 = int(old["size"]), int(new["size"]); t, p, d, at = texels(new); match = matching(old, new)[t]; good = match >= 0; good[good] = ~changed(old, new)(p[good], behind(new)[t[good]]); q = places(old, match[good], p[good]) * S0 - 0.5; i = np.clip(np.rint(q).astype(np.int64), 0, S0 - 1); src, dst = i[:, 1] * S0 + i[:, 0], at[good]
    def apply(maps, mask):
        ok = mask.ravel()[src]; out = []
        for m in maps: o = np.zeros((S1 * S1, *m.shape[2:]), m.dtype); o[dst[ok]] = m.reshape(S0 * S0, *m.shape[2:])[src[ok]]; out.append(o.reshape(S1, S1, *m.shape[2:]))
        have = np.zeros(S1 * S1, bool); have[dst[ok]] = True; return out, have.reshape(S1, S1)
    return apply, float(good.mean())

def move(paths, old, new, was, layout):
    """Rewrites files with raw samples (bake.Samples) of the layout was for the new one. What still holds counts three quarters, so that light that did change a little fades out."""
    files = []
    for p in paths:
        try:
            with np.load(p) as f:
                if "layout" in f.files and str(f["layout"]) == was: files.append((p, {k: f[k] for k in f.files}))
        except (OSError, ValueError, KeyError): pass
    if not files: return 0.0
    apply, share = samples(old, new)
    for p, z in files:
        (a, b, ca, cb), have = apply([z["a"], z["b"], z["ca"], z["cb"]], z["mask"]); less = lambda c: (c * 0.75).astype(np.uint16); z.update(a=a, b=b, ca=less(ca), cb=less(cb), mask=have, pn=z["pn"] * 0.75, n=np.zeros(2, np.int64), layout=layout); np.savez(p + ".tmp.npz", **z); os.replace(p + ".tmp.npz", p)
    return share

def finished(pic):
    """Rim around the charts and the dark spot for hidden surfaces, as clean.finish makes them."""
    have = pic.sum(2) > 0; pic = clean.spread(pic, have, 4); pic[:clean.NOWHERE, :clean.NOWHERE] = 0.1 * np.median(pic[have], 0) if have.any() else 0; return pic.astype(np.float16)

def carry(room, npz, layout):
    """Moves the maps of a room to a new layout. Returns a note, or None when there is nothing to move."""
    f = f"{BUILD}/lm/{room}.json"; state = sl.read_json(f); raw = f"{BUILD}/lm/raw/{room}"
    if not state or state.get("layout") == layout or not state.get("maps"): return None
    try:
        with np.load(f"{raw}_geo.npz") as z: old = {k: z[k] for k in z.files}
    except (OSError, ValueError): return None
    if str(old["layout"]) != state["layout"]: return None
    apply, same = plan(old, npz)
    for g, m in state["maps"].items():
        src = f"{raw}_{g}_clean.npy"; pic = finished(apply(np.load(src if os.path.exists(src) else f"{raw}_{g}.npy"))); [(np.save(f"{raw}_{g}.tmp.npy", pic), os.replace(f"{raw}_{g}.tmp.npy", to)) for to in (src, f"{raw}_{g}.npy")]; m.update(key=f"carried-{layout[:6]}", spp=0, moved=True, carried=round(same, 3))
    rest = move(glob.glob(f"{raw}_*_noisy.npz"), old, npz, str(old["layout"]), layout); keep(room, npz, layout); state["layout"], state["size"] = layout, int(npz["size"]); sl.write_atomic(f, json.dumps(state, indent=1)); return f"old light moved to the new atlas, {same:.0%} of the texels kept their triangle, {rest:.0%} their samples"
