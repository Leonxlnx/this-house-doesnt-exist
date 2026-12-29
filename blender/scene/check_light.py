"""Checks finished light maps with numbers: seams between charts, overlapping charts, values that make no sense, probes against the walls next to them.

node tools/job.mjs blender/scene/check_light.py -- --rooms f1_kitchen,f1_foyer        (or tools/bl.mjs instead of job.mjs)
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelib as sl
import numpy as np
import probes
from scenelib import BUILD, SCENE

LUM = np.array([0.2126, 0.7152, 0.0722])

def sample(pic, uv):
    """Bilinear, like the graphics card. pic: first row at the bottom."""
    S = pic.shape[0]; q = uv * S - 0.5; i = np.floor(q).astype(int); f = q - i; g = lambda x, y: pic[np.clip(y, 0, S - 1), np.clip(x, 0, S - 1)]; x, y = i[:, 0], i[:, 1]; a, b = f[:, :1], f[:, 1:]
    return (g(x, y) * (1 - a) + g(x + 1, y) * a) * (1 - b) + (g(x, y + 1) * (1 - a) + g(x + 1, y + 1) * a) * b

def seams(z, pic):
    """Edges shared by two triangles of one flat or smooth surface that lie in different charts: how far apart are the two values?"""
    P, N, uv, ch = z["P"].astype(np.float64), z["N"], z["uv"].astype(np.float64), z["chart"]; T = len(P); a = np.concatenate([P[:, k] for k in range(3)]); b = np.concatenate([P[:, (k + 1) % 3] for k in range(3)]); t = np.tile(np.arange(T), 3); ua = np.concatenate([uv[:, k] for k in range(3)]); ub = np.concatenate([uv[:, (k + 1) % 3] for k in range(3)])
    na = np.concatenate([N[:, k] for k in range(3)]); q = lambda v: (np.rint(v * 5000).astype(np.int64) * [73856093, 19349663, 83492791]).sum(1); ha, hb = q(a), q(b); flip = ha > hb; key = np.minimum(ha, hb) * 31 + np.maximum(ha, hb); long = np.linalg.norm(a - b, axis=1) > 0.04
    ua, ub = np.where(flip[:, None], ub, ua), np.where(flip[:, None], ua, ub); o = np.lexsort((t, key)); i, j = o[:-1], o[1:]; m = (key[i] == key[j]) & (ch[t[i]] != ch[t[j]]) & ((na[i] * na[j]).sum(1) > 0.995) & long[i]; i, j = i[m], j[m]
    if not len(i): return None
    d = [];  w = []
    for s in (0.25, 0.5, 0.75): x, y = [sample(pic, ua[k] * (1 - s) + ub[k] * s) @ LUM for k in (i, j)]; d.append(np.abs(x - y) / np.maximum(np.maximum(x, y), 1e-6)); w.append(np.maximum(x, y))
    G = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); G /= np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-12); flat = np.tile((G[t[i]] * G[t[j]]).sum(1) > 0.999, 3); d, w = np.concatenate(d), np.concatenate(w); lit = w > 0.1 * np.median(pic[..., 1][pic[..., 1] > 0]); at = np.tile((a[i] + b[i]) / 2, (3, 1)); return d[lit], at[lit], flat[lit]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rooms", required=True); a = ap.parse_args(sl.args_after_dashes())
    for r in a.rooms.split(","):
        st = sl.read_json(f"{BUILD}/lm/{r}.json"); doc = sl.read_json(f"{SCENE}/{r}.json")
        if not st or not doc: print(r, "has no light maps"); continue
        z = {k: v for k, v in np.load(f"{SCENE}/{r}.bake.npz").items()}; print(f"{r}: maps belong to this geometry: {st['layout'] == doc['bake']}"); x, y, w, h = z["rects"].T; S = int(z["size"]); cover = np.zeros((S, S), np.int16)
        for i in range(len(x)): cover[y[i]:y[i] + h[i], x[i]:x[i] + w[i]] += 1
        print(f"  charts {len(x)}, overlapping texels {(cover > 1).sum()}, atlas filled {(cover > 0).mean():.2f}")
        for g, m in st["maps"].items():
            pic = np.load(f"{BUILD}/lm/raw/{r}_{g}.npy").astype(np.float64); bad = int((~np.isfinite(pic)).sum() + (pic < 0).sum()); s = seams(z, pic); L = pic @ LUM
            print(f"  {g}: bad values {bad}, median {np.median(L[cover > 0]):.4f}, brightest {L.max():.3f}")
            for name, keep in (("on flat surfaces", True), ("at bevels and curves", False)) if s is not None else ():
                d, at = s[0][s[2] == keep], s[1][s[2] == keep]; o = np.argsort(-d)[:4]
                if len(d): print(f"    {len(d)} points on seams {name}: difference median {np.median(d):.1%}, 90 % below {np.quantile(d, 0.9):.1%}, 99 % below {np.quantile(d, 0.99):.1%}; worst at", [at[k].round(2).tolist() for k in o])
        p = sl.read_json(f"{BUILD}/probes/{r}.json"); n = int(np.prod(p["count"])); sh = np.array(p["sh"]).reshape(n, 9, 3); up = probes.basis(np.array([[0, 0, 1.0], [0, 0, -1.0]])); e = np.einsum("dq,pqc->pdc", up, sh) @ LUM
        print(f"  probes {p['count']}, step {p['step']}: light from above (median) {np.median(e[:, 0]):.4f}, from below {np.median(e[:, 1]):.4f}, negative {(e < -1e-3).mean():.1%}")

if __name__ == "__main__": main()
