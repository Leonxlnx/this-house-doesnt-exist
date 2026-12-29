"""Where two rooms are open to each other, one wall, floor or ceiling runs through both light maps. Each map has noise and corrections of its own, and the eye
finds a step of two percent on a wall at once. So near the border both maps are drawn to their common middle.

bake.py keeps the cleaned maps in build/lm/raw/<room>_<group>_clean.npy. meet() makes the map the app gets (<room>_<group>.npy) from it, for the room itself
and again for its neighbours, always from the clean maps, so nothing adds up.
"""
import json, math, os, shutil, traceback
import numpy as np
import scenelib as sl
import carry
from scenelib import BUILD, log

WIDE = 0.40                       # metres on both sides in which the two maps are drawn together
EDGE, BOX, AROUND = 0.10, 0.06, 2                  # the values at the border: mean over this depth, in boxes of this size, smoothed over so many boxes to each side
MOST = 1.6                        # larger steps are no noise: something else is wrong, and it should stay visible

def lines(H=None):
    """Borders between the rooms of a floor where there is no wall, or an opening without a door:
    {(a, b): (axis, position, lo, hi of the other axis, height up to which surfaces go on)}."""
    H = H or sl.house(); out = {}
    for i, a in enumerate(H["rooms"]):
        for b in H["rooms"][i + 1:]:
            if a["level"] != b["level"]: continue
            for k, (u, v) in enumerate((("x", "y"), ("y", "x"))):
                for p, q in ((a[u][1], b[u][0]), (b[u][1], a[u][0])):
                    lo, hi = max(a[v][0], b[v][0]), min(a[v][1], b[v][1])
                    if abs(p - q) > 0.02 or hi - lo < 0.5: continue
                    walls = [w for w in H["walls"] if w["level"] == a["level"] and w["a"][k] == w["b"][k] and abs(w["a"][k] - p) < 0.12]
                    if not any(min(w["a"][1 - k], w["b"][1 - k]) < hi - 0.3 and max(w["a"][1 - k], w["b"][1 - k]) > lo + 0.3 for w in walls): out[a["id"], b["id"]] = (k, p, lo, hi, math.inf)
                    for w in walls:                                        # through an opening without a door only the floor goes on
                        s = 1 if w["b"][1 - k] > w["a"][1 - k] else -1
                        for o in H["openings"]:
                            if o["wall"] != w["id"] or o["type"] != "cased": continue
                            c, d = sorted(w["a"][1 - k] + s * o[e] for e in ("from", "to")); c, d = max(c, lo), min(d, hi)
                            if d - c > 0.5: out[a["id"], b["id"]] = (k, p, c, d, H["levels"][a["level"]]["floor"] + 0.05)
    return out

def _load(room, group):
    """(clean map, its texels, state) of a room when they belong together, else None."""
    state = sl.read_json(f"{BUILD}/lm/{room}.json"); raw = f"{BUILD}/lm/raw/{room}"
    if not state or group not in state.get("maps", {}): return None
    try:
        with np.load(f"{raw}_geo.npz") as z: geo = {k: z[k] for k in z.files}
        pic = np.load(f"{raw}_{group}_clean.npy").astype(np.float32)
    except (OSError, ValueError, KeyError): return None
    return (pic, carry.texels(geo), state) if str(geo["layout"]) == state["layout"] and pic.shape[0] == int(geo["size"]) else None

class _Side:
    """Texels of one room near a border, sorted into boxes on the border plane."""
    def __init__(self, pic, texels, line):
        k, pos, lo, hi, top = line; _, p, d, at = texels; far = np.abs(p[:, k] - pos); m = (far < WIDE) & (d // 2 != k) & (p[:, 1 - k] > lo) & (p[:, 1 - k] < hi) & (p[:, 2] < top)
        q = np.floor(p[m][:, [1 - k, 2]] / BOX).astype(np.int64) + 5000; self.at, self.far, self.key = at[m], far[m], (q[:, 0] * 20011 + q[:, 1]) * 6 + d[m]
        v = pic.reshape(-1, 3)[self.at]; e = (self.far < EDGE) & (v.sum(1) > 0); self.keys, inv = np.unique(self.key[e], return_inverse=True); inv = inv.reshape(-1); n = len(self.keys)
        self.sum, self.n = np.stack([np.bincount(inv, weights=v[e, i], minlength=n) for i in range(3)], 1), np.bincount(inv, minlength=n).astype(float)
    def at_border(self, keys):
        """Mean light at the border around some boxes, and where there is any."""
        s, n = np.zeros((len(keys), 3)), np.zeros(len(keys))
        if not len(self.keys): return s, n > 0
        for i in range(-AROUND, AROUND + 1):
            for j in range(-AROUND, AROUND + 1):
                want = keys + (i * 20011 + j) * 6; f = np.minimum(np.searchsorted(self.keys, want), len(self.keys) - 1); ok = self.keys[f] == want; s[ok] += self.sum[f[ok]]; n[ok] += self.n[f[ok]]
        return s / np.maximum(n, 1)[:, None], n > 0

def _write(room, group, near, borders):
    """The map for the app: the clean one, drawn to its neighbours. Returns the median step at its borders before."""
    pic, texels, state = near[room]; out = pic.copy(); steps, met = [], []
    for (a, b), line in borders.items():
        o = b if a == room else a if b == room else None
        if o is None or near.get(o) is None: continue
        me, you = _Side(pic, texels, line), _Side(near[o][0], near[o][1], line); keys, inv = np.unique(me.key, return_inverse=True)
        va, ha = me.at_border(keys); vb, hb = you.at_border(keys); both = ha & hb
        if not both.any(): continue
        r = np.where(both[:, None], 0.5 * (va + vb) / np.maximum(va, 1e-9), 1); r = np.where((r > 1 / MOST) & (r < MOST), r, 1); f = np.clip(1 - me.far / WIDE, 0, 1); f = f * f * (3 - 2 * f)          # 1 at the border, 0 at WIDE
        out.reshape(-1, 3)[me.at] *= (1 + (r[inv.reshape(-1)] - 1) * f[:, None]).astype(np.float32); steps.append(np.abs(va[both] / np.maximum(vb[both], 1e-9) - 1).mean(1)); m = near[o][2]["maps"][group]; met.append([o, m.get("key"), m.get("spp")])
    raw = f"{BUILD}/lm/raw/{room}_{group}"; np.save(raw + ".tmp.npy", out.astype(np.float16)); os.replace(raw + ".tmp.npy", raw + ".npy")
    state["maps"][group]["border"] = sl.sha(met)[:4] if met else ""; sl.write_atomic(f"{BUILD}/lm/{room}.json", json.dumps(state, indent=1)); return float(np.median(np.concatenate(steps))) if steps else None          # the name of the packed file has this in it, so no browser shows an old one

def meet(room, group):
    """Writes the maps of a room and of the rooms open to it. If that fails, the room gets its clean map as it is."""
    try: _meet(room, group)
    except Exception as e:
        raw = f"{BUILD}/lm/raw/{room}_{group}"; log(f"{room} {group}: not evened out at the borders: {e!r}"); traceback.print_exc(); shutil.copyfile(raw + "_clean.npy", raw + ".tmp.npy"); os.replace(raw + ".tmp.npy", raw + ".npy")

def _meet(room, group):
    borders = lines(); others = [b if a == room else a for a, b in borders if room in (a, b)]; near = {r: _load(r, group) for r in {room, *others, *(b if a in others else a for a, b in borders if a in others or b in others)}}
    if near[room] is None: raise ValueError(f"no clean map of {room} {group}")
    step = _write(room, group, near, borders)
    for r in others:
        if near[r]: _write(r, group, near, borders)
    if step is not None: log(f"{room} {group}: steps to the neighbours evened out, they were {step:.1%} (median)")
