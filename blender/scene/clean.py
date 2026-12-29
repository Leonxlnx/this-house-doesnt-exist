"""Noisy light map -> clean light map, in numpy plus the denoiser that ships with Blender. No scene is needed, so it can be tried on stored maps in seconds.

A bake keeps two independent halves of its samples (a and b). Their difference tells how large the noise is, everywhere and by measurement:
  1  Texels inside of something (inside.py) or without light get no vote and are filled at the end.
  2  The denoiser runs on both halves and on the sum. It is good at edges and contact shadows, but it leaves soft blotches ("leaves") in large walls.
  3  A wide filter then runs along every chart, about 0.3 m on a wall. It mixes only texels whose difference is within what the measured noise
     explains, so blotches go and real shadows stay. With more samples the noise is smaller and it does less by itself.
  4  Every chart gets back the mean its samples had: denoisers lose a little energy in heavy noise.
All arrays have their first row at the bottom, as Blender stores them.
"""
import copy, ctypes, os, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

LUM = np.array([0.2126, 0.7152, 0.0722])
WIDE = 0.22                       # metres: the widest step of the filter (up to four times that along thin mouldings)
GOOD = 0.004                      # noise relative to the light that nobody sees: from here on nothing is smoothed any more
TOLERANCE = 2.2                   # differences up to this many standard deviations of the noise count as noise
QUALITY = 6                       # of the denoiser: 6 high, 5 balanced
NOWHERE = 2                       # texels at the lower left corner of the atlas that stand for everything hidden (lightmap.NOWHERE)

THREADS = int(os.environ.get("HOUSE_THREADS", 4)); POOL = ThreadPoolExecutor(THREADS)

def lum(a): return a @ LUM.astype(a.dtype)

# ------------------------------------------------------------------ denoiser (called directly, Blender's own node would need a render)
class Denoiser:
    def __init__(self, blender_dir):
        d = os.path.join(blender_dir, "blender.shared"); self.lib = None; err = None
        for p in ("OpenImageDenoise.dll", os.path.join(d, "OpenImageDenoise.dll")):
            try: self.lib = ctypes.CDLL(p); break
            except OSError as e: err = e
        if not self.lib: raise RuntimeError(f"OpenImageDenoise not found: {err}")
        L, V = self.lib, ctypes.c_void_p; self.V = V
        for f, res, args in (("oidnNewDevice", V, [ctypes.c_int]), ("oidnCommitDevice", None, [V]), ("oidnSetDeviceInt", None, [V, ctypes.c_char_p, ctypes.c_int]), ("oidnNewFilter", V, [V, ctypes.c_char_p]), ("oidnSetFilterBool", None, [V, ctypes.c_char_p, ctypes.c_bool]), ("oidnSetFilterInt", None, [V, ctypes.c_char_p, ctypes.c_int]),
                             ("oidnSetSharedFilterImage", None, [V, ctypes.c_char_p, V, ctypes.c_int, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]), ("oidnCommitFilter", None, [V]), ("oidnExecuteFilter", None, [V]), ("oidnReleaseFilter", None, [V]), ("oidnGetDeviceError", ctypes.c_int, [V, ctypes.POINTER(ctypes.c_char_p)])):
            g = getattr(L, f); g.restype = res; g.argtypes = args
        self.dev = L.oidnNewDevice(1); L.oidnSetDeviceInt(self.dev, b"numThreads", THREADS); L.oidnCommitDevice(self.dev)
    def __call__(self, a, guide):
        """guide: (a grey, a direction) per chart. It tells the network where a new surface begins, else it takes the noise of large walls next to small charts for texture."""
        L = self.lib; src = np.ascontiguousarray(a, np.float32); out = np.empty_like(src); h, w = src.shape[:2]; f = L.oidnNewFilter(self.dev, b"RT"); aux = [np.ascontiguousarray(g, np.float32) for g in guide]
        for n, x in ((b"color", src), (b"output", out), (b"albedo", aux[0]), (b"normal", aux[1])): L.oidnSetSharedFilterImage(f, n, x.ctypes.data_as(self.V), 3, w, h, 0, 0, 0)
        L.oidnSetFilterBool(f, b"hdr", True); L.oidnSetFilterBool(f, b"cleanAux", True); L.oidnSetFilterInt(f, b"quality", QUALITY); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); L.oidnReleaseFilter(f); m = ctypes.c_char_p()
        if L.oidnGetDeviceError(self.dev, ctypes.byref(m)): raise RuntimeError(f"denoiser: {m.value}")
        return np.maximum(out, 0)

# ------------------------------------------------------------------ atlas helpers
class Atlas:
    """What the filters need to know about the charts of a room."""
    def __init__(self, npz):
        S = self.size = int(npz["size"]); self.rects = npz["rects"]; self.n = n = len(self.rects); self.ids = np.full((S, S), -1, np.int32)
        for i, (x, y, w, h) in enumerate(self.rects.tolist()): self.ids[y:y + h, x:x + w] = i
        P, uv, c = npz["P"].astype(np.float64), npz["uv"].astype(np.float64) * S, npz["chart"]; self.on = self.ids >= 0; self.at = np.maximum(self.ids, 0)
        a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); e, f = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; a2 = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0])
        self.density = np.sqrt(np.bincount(c, weights=a2, minlength=n) / np.maximum(np.bincount(c, weights=a3, minlength=n), 1e-12))          # texels per metre
        self.reach = WIDE * self.density * np.clip(WIDE * self.density / np.maximum(self.rects[:, 2:4].min(1), 1), 1, 4)          # texels: mouldings are too thin to average across, so the filter goes further along them
        N = npz["N"].mean(1); m = np.stack([np.bincount(c, weights=N[:, k], minlength=n) for k in range(3)], 1); self.normal = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        grey = 0.3 + 0.6 * ((np.arange(n) * 0.61803) % 1); self.guide = np.repeat(np.where(self.on, grey[self.at], 0)[..., None], 3, 2).astype(np.float32), np.where(self.on[..., None], self.normal[self.at], 0).astype(np.float32)
    def cut(self):
        """The same without the empty rows on top."""
        c = copy.copy(self); u = c.used = int((self.rects[:, 1] + self.rects[:, 3]).max()) if self.n else 1; c.ids, c.on, c.at = self.ids[:u], self.on[:u], self.at[:u]; c.guide = tuple(g[:u] for g in self.guide); return c
    def per_chart(self, v, m): return np.bincount(self.ids[m], weights=v[m], minlength=self.n)

def shifts(h, w, dy, dx):
    """Slices (here, there): there = here moved by (dy, dx)."""
    a = lambda d, n: (slice(max(-d, 0), max(n - max(d, 0), 0)), slice(max(d, 0), max(n - max(-d, 0), 0))); (y, Y), (x, X) = a(dy, h), a(dx, w); return (y, x), (Y, X)

def strips(f, halo, *arrays, rows=96):
    """f(*arrays) -> tuple of arrays, computed in strips that overlap by halo rows: several threads, and everything stays in the cache of the processor."""
    h = len(arrays[0]); run = lambda y: [r[y - max(y - halo, 0):][:min(rows, h - y)] for r in f(*(a[max(y - halo, 0):y + rows + halo] for a in arrays))]; return [np.concatenate(x) for x in zip(*POOL.map(run, range(0, h, rows)))]

AROUND = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
def spread(a, ok, n):
    """Grows valid texels into invalid ones, across charts: a rim for the block compression of the graphics card."""
    def f(a, ok):
        a, ok = a.copy(), ok.copy(); h, w = ok.shape
        for _ in range(n):
            if ok.all(): break
            s, c = np.zeros_like(a), np.zeros(ok.shape, a.dtype)
            for dy, dx in AROUND: i, j = shifts(h, w, dy, dx); k = ok[j].astype(a.dtype); s[i] += a[j] * k[..., None]; c[i] += k
            new = ~ok & (c > 0); a[new] = s[new] / c[new][:, None]; ok |= new
        return a,
    return strips(f, n, a, ok)[0]

NEAR = [(dy, dx) for dy in range(-2, 3) for dx in range(-2, 3) if dy or dx]
def fill(a, ok, A, rounds=14):
    """Texels without a vote take the mean of the valid ones next to them in the same chart, round after round from the edge inwards; what is still
    empty then lies deep under something and gets the mean of the chart. a may have any number of channels."""
    h, w = ok.shape; out = a.reshape(h * w, -1).copy(); good = ok.copy(); ids = A.ids.ravel(); count = A.per_chart(np.ones(ok.shape), ok); empty = ~ok & A.on & (count[A.at] > 0)
    def touching(good):
        t = np.zeros_like(good)
        for dy, dx in NEAR: i, j = shifts(*good.shape, dy, dx); t[i] |= good[j]
        return t,
    for r in range(rounds):
        need = np.nonzero((strips(touching, 2, good)[0] & empty).ravel())[0]
        if not len(need): break
        flat = good.ravel(); y, x = np.divmod(need, w); c = np.zeros(len(need), np.float32); s = np.zeros((len(need), out.shape[1]), np.float32)
        for dy, dx in NEAR:
            yy, xx = y + dy, x + dx; k = np.nonzero((yy >= 0) & (yy < h) & (xx >= 0) & (xx < w))[0]; j = yy[k] * w + xx[k]; q = flat[j] & (ids[j] == ids[need[k]]); k, j = k[q], j[q]; c[k] += 1; s[k] += out[j]
        full = c >= (4 if r < 2 else 1); at = need[full]; out[at] = s[full] / c[full][:, None]; flat[at] = True; empty.ravel()[at] = False
    need = np.nonzero(empty.ravel())[0]
    if len(need): m = ok.ravel(); mean = np.stack([np.bincount(ids[m], weights=a.reshape(h * w, -1)[m, i], minlength=A.n) for i in range(out.shape[1])], 1) / np.maximum(count, 1)[:, None]; out[need] = mean[ids[need]]
    return out.reshape(a.shape)

def smooth(v, w, A, steps):
    """Blur inside the charts, only between texels with a weight. Every step adds step^2 / 2 to its variance."""
    def f(v, w, ids):
        v = v * w; c = w.astype(np.float32); hh, ww = w.shape
        for z in steps:
            s, k = v * 0.25, c * 0.25
            for dy, dx in AROUND:
                i, j = shifts(hh, ww, dy * z, dx * z)
                q = (ids[i] == ids[j]) * np.float32(0.125 if dy == 0 or dx == 0 else 0.0625); s[i] += v[j] * q; k[i] += c[j] * q
            v, c = s, k
        return v / np.maximum(c, 1e-12),
    return strips(f, sum(steps), v, w, A.ids)[0]

def unlit(raw, ok, A):
    """Texels with next to no light compared with the rest of their chart: gaps behind furniture. Judged on a blurred picture, single samples say nothing."""
    L = smooth(lum(raw).astype(np.float32), ok.astype(np.float32), A, (1, 1, 2)); m = ok; i, v = A.ids[m], L[m]; o = np.lexsort((v, i)); i, v = i[o], v[o]; cnt = np.bincount(i, minlength=A.n); st = np.concatenate(([0], np.cumsum(cnt)[:-1])); q = np.zeros(A.n); h = cnt > 0
    q[h] = v[(st + (cnt * 0.8).astype(np.int64)).clip(0, max(len(v) - 1, 0))[h]]; return ok & (L <= 0.025 * q[A.at])

# ------------------------------------------------------------------ the wide filter
def widen(p, d, ok, A):
    """p: denoised map, d: half the difference of the two denoised halves (what is left of the noise, one sample of it). Returns both, filtered with the same weights."""
    reach = A.reach[A.at].astype(np.float32); o = ok.astype(np.float32); f = 0.5 / TOLERANCE ** 2; step = 1
    while step <= reach[ok].max(initial=0):
        L = lum(p); s2 = smooth(lum(d) ** 2, o, A, (1, 2, 4, 8)) + np.float32(1e-14); k = np.clip(np.sqrt(s2) / np.maximum(L, 1e-9) / GOOD - 0.5, 0, 1).astype(np.float32) * o          # quiet places stay as they are
        def mix(p, d, L, s2, k, live, ok, ids):
            h, w = ok.shape; P, D, W = p * 0.25, d * 0.25, np.full(ok.shape, 0.25, np.float32)
            for dy, dx in AROUND:
                i, j = shifts(h, w, dy * step, dx * step)
                g = (live[i] & ok[j] & (ids[i] == ids[j])) * np.float32(0.125 if dy == 0 or dx == 0 else 0.0625) * np.exp((L[i] - L[j]) ** 2 * np.float32(-f) / (0.5 * (s2[i] + s2[j]))); P[i] += p[j] * g[..., None]; D[i] += d[j] * g[..., None]; W[i] += g
            k, W = k[..., None], W[..., None]; return p + (P / W - p) * k, d + (D / W - d) * k
        p, d = strips(mix, step, p, d, L, s2, k, ok & (step <= reach), ok, A.ids); step *= 2
    return p, d

def finish(a, b, na, nb, ok, A, denoise):
    """a, b: means of two independent halves, na, nb: their samples (numbers, or one per texel), ok: texels that count. Returns (clean map, report, ok)."""
    clock = [time.time()]; full, A = ok.shape, A.cut(); u = A.used; ok = ok[:u] & A.on; na, nb = [np.broadcast_to(np.asarray(n, np.float32), full)[:u, :, None] for n in (na, nb)]; a, b = np.where(na > 0, a[:u], b[:u]), np.where(nb > 0, b[:u], a[:u])          # a texel with one half only: its noise is unknown
    ok &= np.isfinite(a).all(2) & np.isfinite(b).all(2); both = lambda x, y: ((x * na + y * nb) / np.maximum(na + nb, 1)).astype(np.float32); bad = unlit(np.where(ok[..., None], both(a, b), 0), ok, A); lit = A.per_chart(np.ones(ok.shape), ok & ~bad) > 0; ok &= ~bad | ~lit[A.at]
    a, b = [np.where(ok[..., None], x, 0).astype(np.float32) for x in (a, b)]; raw = both(a, b); filled = spread(fill(np.concatenate((a, b), 2), ok, A), A.on, 3); clock.append(time.time())
    pa, pb = denoise(filled[..., :3], A.guide), denoise(filled[..., 3:], A.guide); clock.append(time.time()); out, d = widen(both(pa, pb), (pa - pb) / 2, ok, A); clock.append(time.time())
    # the mean of every chart: only as far as the samples know it better than the denoiser
    n = np.maximum(A.per_chart(np.ones(ok.shape), ok), 1); mean = A.per_chart(lum(raw), ok) / n; got = A.per_chart(lum(out), ok) / n; noise = lum(a - b) / 2; e = np.sqrt(A.per_chart(noise ** 2, ok)) / n / np.maximum(mean, 1e-12); gain = 1 + (np.clip(mean / np.maximum(got, 1e-12), 0.7, 1.4) - 1) / (1 + (e / 0.03) ** 2)
    out = np.maximum(out * np.where(A.on, gain[A.at], 1)[..., None], 0).astype(np.float32); out = spread(fill(np.where(ok[..., None], out, 0), ok, A), A.on, 3); out[~np.isfinite(out)] = 0
    dark = 0.10 * (float(np.median(lum(out)[ok])) if ok.any() else 0.0); blind = A.per_chart(np.ones(ok.shape), ok) == 0; out[A.on & blind[A.at]] = dark; out[:NOWHERE, :NOWHERE] = dark          # blind: charts that lie in gaps as a whole
    big = ok & (A.density[A.at] > 30); share = lambda x: float(np.sqrt((x[big] ** 2).sum() / max((lum(out)[big] ** 2).sum(), 1e-20))) if big.any() else 0.0; rep = {"texels": round(float(ok.sum() / (full[0] * full[1])), 3), "raw_noise": round(share(noise), 3), "noise": round(share(lum(d)), 4), "gain": [round(float(x), 3) for x in np.quantile(gain[lit], (0.05, 0.5, 0.95))] if lit.any() else None, "blind": int(blind.sum())}
    pad = lambda x: np.concatenate((x, np.zeros((full[0] - u, *x.shape[1:]), x.dtype))); out, ok = pad(out), pad(ok); rep["seconds"] = dict(zip(("fill", "denoise", "widen", "rest"), np.diff([*clock, time.time()]).round(1).tolist())); return out, rep, ok

# ------------------------------------------------------------------ the number to judge a map by
def gauss(v, s):
    r = int(3 * s + 1); k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); f = lambda x: np.apply_along_axis(lambda q: np.convolve(q, k)[r:r + len(q)], 0, x); return f(f(v).T).T          # mode "same" would give the length of the kernel where a wall is narrower than that

def blotches(pic, ok, A, box=None, npz=None, top=3):
    """Standard deviation of what is 0.05 to 0.4 m large in the empty middle of large flat charts, relative to their mean: [(chart, normal, size in m, mean, blotches)].
    Real light on a wall changes slower than that, so all of it is noise."""
    area = A.per_chart(np.ones(ok.shape), ok) / np.maximum(A.density, 1e-9) ** 2; wall = np.abs(A.normal).max(1) > 0.99; order = np.argsort(-area * wall)[:40]; out = []
    if box is not None: c = npz["chart"]; mid = npz["P"].mean(1); hit = ((mid > box[0]) & (mid < box[1])).all(1); order = [i for i in order if hit[c == i].any()]
    for i in order:
        x, y, w, h = A.rects[i]; o = ok[y:y + h, x:x + w].astype(float); L = lum(pic[y:y + h, x:x + w].astype(np.float64)); q = A.density[i]; lo, hi = 0.05 / 2.355 * q, 0.4 / 2.355 * q
        if min(w, h) < 3 * hi or not o.any(): continue                             # o.any(): a large wall that lies in the dark as a whole (all behind a cabinet) stopped the bake of its room here
        o *= gauss(L * o, hi) / np.maximum(gauss(o, hi), 1e-6) > 0.35 * np.quantile(L[o > 0], 0.8)          # not the part that lies in the dark under a stair
        band = [gauss(L * o, s) / np.maximum(gauss(o, s), 1e-6) for s in (lo, hi)]; inner = (gauss(o, hi) > 0.97) & (o > 0); yy, xx = np.mgrid[:h, :w]; e = int(1.3 * hi); inner &= (yy > e) & (yy < h - e) & (xx > e) & (xx < w - e)
        if inner.sum() < 0.06 * q * q: continue
        out.append((int(i), A.normal[i].round(2).tolist(), [round(float(v / q), 2) for v in (w, h)], round(float(L[inner].mean()), 5), round(float((band[0] - band[1])[inner].std() / L[inner].mean()), 4)))
        if len(out) >= top: break
    return out
