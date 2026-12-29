"""The family car as the page of today draws it when one drives: builds blender/assets/outside/car_suv.py without Blender and writes build/car/suv.bin + suv.json (read by src/behaviors/car_cabin.js).
    python app/car.py [--fast] [--out dir]      --fast: only what lies inside (for looking at it), nothing is written into build/car
Needed as long as the car in the rooms is older than CABIN in car_suv.py; after the next assembly of all rooms nothing reads it any more.
The places of the moving parts are those of the car in the rooms (cook/snapshots/car_inside/frames.json), so the copy can hang on its joints."""
import sys, os, json, time, types, importlib.util
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.dont_write_bytecode = True; FAST = "--fast" in sys.argv; OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ("build/t/car_inside" if FAST else "build/car")
for d in ("blender/assets/cars", "blender/assets/outside"): sys.path.insert(0, f"{ROOT}/{d}")
sys.modules.setdefault("hl", types.SimpleNamespace(ROOT=ROOT))

class Ctx:
    def __init__(self): self.rows, self.cols, self.data = [], [], {}
    def root(self, name): return name
    def hs(self, o, d): self.data[o] = d
    def col(self, parent, size, at, rot=(0, 0, 0), **k): self.cols.append((parent, size, at, rot))
    def mat(self, n): return n
def asset(path, fast=False):
    """All parts of the car: [(part, name of the parent or None, hs, group)]."""
    import cars_common as cc
    sp = importlib.util.spec_from_file_location("car_suv_" + str(abs(hash(path)) % 9999), path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); ctx = Ctx()
    def obj(p, ctx, parent=None, base=None, hs=None, group=None): ctx.rows.append((p, base.name if base is not None else None, hs, group)); return p.name
    cc.Part.obj = obj
    if fast:
        for k in ("outside", "gate", "hood", "fuel"): setattr(m.Suv, k, lambda self: None)
        old = m.Suv.__init__
        def init(self, *a, **k): old(self, *a, **k); self.flap = None
        m.Suv.__init__ = init
        if "--front" in sys.argv: d0 = m.Suv.door; m.Suv.door = lambda self, k, s: d0(self, k, s) if k == "f" else None
    m.build(ctx); return ctx, m
def merge(p):
    """Triangles of a part by material: position, normal, uv, index; equal corners once."""
    by = {}
    for P, N, U, G, m in p.d: by.setdefault(m, []).append((P, N, U, G))
    out = []
    for m, l in by.items():
        V, I, at = [], [], 0
        for P, N, U, G in l:
            V.append(np.concatenate([P, N, U], 1))
            for f in G: k = f.shape[1]; I += [f[:, [0, i, i + 1]] + at for i in range(1, k - 1)]
            at += len(P)
        V = np.concatenate(V); I = np.concatenate(I); q = np.concatenate([np.rint(V[:, :3] * 20000), np.rint(V[:, 3:6] * 60), np.rint(V[:, 6:] * 16384)], 1).astype(np.int64); _, first, ix = np.unique(q, axis=0, return_index=True, return_inverse=True); I = ix.reshape(-1)[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
        order = np.full(len(first), -1); seq = I.ravel(); _, fi = np.unique(seq, return_index=True); used = seq[np.sort(fi)]; order[used] = np.arange(len(used)); out.append((m, V[first][used], order[I]))
    return out
def three(v): return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
def write(ctx, out, frames):
    os.makedirs(out, exist_ok=True); blob, parts, at, tris = [], [], 0, 0; F = {p.name: p for p, *_ in ctx.rows}; parent = {p.name: q for p, q, *_ in ctx.rows}
    def put(a):
        nonlocal at; b = a.tobytes(); b += b"\0" * (-len(b) % 4); o = at; blob.append(b); at += len(b); return o
    for p, base, hs, group in ctx.rows:
        if not p.d or p.name in ("cluster", "screen"): continue
        name = p.name
        while name and name != "car_body" and frames is not None and name not in frames: name = parent.get(name)          # a part the rooms do not know yet lies on what carries it
        R, a = (np.array(frames[name][0]), np.array(frames[name][1])) if frames and name in frames and name != "car_body" else (np.eye(3), np.zeros(3))
        for m, V, I in merge(p):
            P, N = (V[:, :3] - a) @ R, V[:, 3:6] @ R; P, N = three(P), three(N); lo, hi = P.min(0), P.max(0); s = np.maximum(hi - lo, 1e-5); U = V[:, 6:8] * [1, 1]; ul, uh = U.min(0), U.max(0); us = np.maximum(uh - ul, 1e-6)
            q = np.rint((P - lo) / s * 65535).astype(np.uint16); n = np.rint(np.concatenate([N, np.zeros((len(N), 1))], 1) * 127).astype(np.int8); u = np.rint((U - ul) / us * 65535).astype(np.uint16); ix = I.astype(np.uint16 if len(V) < 65536 else np.uint32); tris += len(I)
            parts.append({"part": None if name == "car_body" else name, "mat": m, "group": group, "n": len(V), "i": int(ix.size), "wide": ix.dtype == np.uint32, "lo": np.round(lo, 6).tolist(), "s": np.round(s, 6).tolist(), "ul": np.round(ul, 6).tolist(), "us": np.round(us, 6).tolist(), "at": [put(q), put(n), put(u), put(ix)]})
    import gzip; data = b"".join(blob); open(f"{out}/suv.bin", "wb").write(gzip.compress(data, 9)); return parts, tris, len(data)
def frames_of(ctx):
    r = {}
    for p, *_ in ctx.rows: R, a = p.frame(); r[p.name] = [np.asarray(R).tolist(), np.asarray(a).tolist()]
    return r
if __name__ == "__main__":
    t = time.time(); os.chdir(ROOT); fr = "cook/snapshots/car_inside/frames.json"; ctx, m = asset("blender/assets/outside/car_suv.py", FAST); frames = json.load(open(fr)) if os.path.exists(fr) else None
    parts, tris, raw = write(ctx, OUT, frames); json.dump({"cabin": m.CABIN, "tris": tris, "parts": parts}, open(f"{OUT}/suv.json", "w")); print(f"{tris} triangles in {len(parts)} pieces, {raw / 1e6:.2f} MB, packed {os.path.getsize(OUT + '/suv.bin') / 1e6:.2f} MB, {time.time() - t:.0f} s")
