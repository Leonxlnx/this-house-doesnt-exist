"""Light for things thinner than a finger: fringe of rugs and throws, tassels, straws, twigs, thin wire. And enough texels for a sheet of paper.

A strand of yarn is 3 to 10 mm thick and 5 cm long. In a light map it is three strips of less than one texel, half of them pressed against the floor: noise,
or black. Nobody can tell the light on a strand from the light on what it lies on, so such a piece gets no texels of its own. All its corners point at one
place in the map: the closest place on a real surface near it (host). Where there is none (a straw high in the air) it gets no light map at all, and the app
lights it with the probes of the room.
Plain numpy. The search tree is handed in (seen.tree in Blender, anything with find_nearest in a test).
"""
import numpy as np
import lightmap

THICK = 0.009                    # metres: mean diameter (area of the skin / pi / length). Strands of our rugs have 4.5 to 8.3 mm, tassels 2.8 mm, a drinking straw 6 mm
LONG = 0.25                      # metres: a longer one (cable, selvedge of a rug) crosses light and shade and keeps a chart
SLENDER = 5.0                    # length / diameter: tiles of a mosaic, screws and letters are no strands, lightmap.TINY takes care of those
REACH = (0.09, 0.25)             # metres to the host: a fringe lies 0 to 2 cm from its rug, a tassel hangs 5 cm below its cloth. The second try is better than the probes, which cost a draw call
RECT = 4                         # texels: a host with a smaller chart than this has no light of its own worth borrowing
FLAT, SHEET = 0.004, (0.05, 0.36)    # metres: a piece flatter than FLAT whose short side is in SHEET is a sheet of paper, a card, a photo
CURL = 0.03                      # metres: paper does not lie flat. A drawing on the fridge with a corner standing off, a letter that was folded, a photo that bends: up to this height a piece still is a sheet if its skin
                                 # is that of one side or two sides of its rectangle and nothing more (a box of 8 mm has 2.2 times its rectangle, a saucer 1.6 times)

def islands(P, part, frames=None):
    """Connected pieces of the parts: (piece per triangle, their number, skin in m2, lower and upper corner of their boxes in the axes of the part)."""
    V = lightmap._weld(P, part); T = len(P); e = np.concatenate([V[:, [0, 1]], V[:, [1, 2]], V[:, [2, 0]]]); who = np.tile(np.arange(T), 3); key = e.min(1).astype(np.int64) * (int(V.max()) + 1) + e.max(1)
    o = np.argsort(key, kind="stable"); same = key[o][1:] == key[o][:-1]; isl, n = lightmap.compact(lightmap.components(T, who[o][:-1][same], who[o][1:][same])); Q = P.astype(np.float64)
    skin = np.bincount(isl, weights=np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) / 2, minlength=n)
    if frames is not None: Q = np.einsum("tci,tij->tcj", Q, frames.astype(np.float64)[part])
    lo = np.stack([lightmap.group_min(Q[..., k].min(1), isl, n) for k in range(3)], 1); hi = np.stack([lightmap.group_max(Q[..., k].max(1), isl, n) for k in range(3)], 1); return isl, n, skin, lo, hi

def strands(P, part, frames, planar, kind, nobody=2):
    """What gets no chart. kind: class per triangle (seen.py). Returns (strand per triangle or -1, class of every strand, sheet per triangle or -1).
    A strand that shows nowhere stays with the hidden surfaces; one that shows somewhere is taken as a whole, with its hidden side."""
    isl, n, skin, lo, hi = islands(P, part, frames); size = np.sort(hi - lo, 1); long = np.linalg.norm(hi - lo, axis=1); thick = skin / np.pi / np.maximum(long, 1e-9); best = np.full(n, nobody); np.minimum.at(best, isl, kind)
    sheet = np.zeros(n, bool); sheet[isl[planar[part]]] = True; free = ~sheet & (best < nobody)
    slim = free & (thick < THICK) & (long < LONG) & (long > SLENDER * thick); side = skin / np.maximum(size[:, 1] * size[:, 2], 1e-9); bent = (size[:, 0] < CURL) & ((side > 0.9) & (side < 1.15) | (side > 1.8) & (side < 2.15)); paper = free & ~slim & ((size[:, 0] < FLAT) | bent) & (size[:, 1] > SHEET[0]) & (size[:, 1] < SHEET[1]) & (size[:, 2] < 2.2 * size[:, 1])
    num = np.where(slim, np.cumsum(slim) - 1, -1); return num[isl], best[slim], np.where(paper[isl], isl, -1)

def middles(P, strand, n):
    """Middle of every strand, by area."""
    m = strand >= 0; T, s = P[m].astype(np.float64), strand[m]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) + 1e-15; w = np.bincount(s, weights=a, minlength=n); c = T.mean(1)
    return np.stack([np.bincount(s, weights=a * c[:, k], minlength=n) for k in range(3)], 1) / np.maximum(w, 1e-15)[:, None]

def on_triangle(P, uv, p):
    """uv of a point on one triangle."""
    u, v, w = P[1] - P[0], P[2] - P[0], p - P[0]; uu, uw, vv, a, b = u @ u, u @ v, v @ v, w @ u, w @ v; D = max(uu * vv - uw * uw, 1e-20); s = min(max((vv * a - uw * b) / D, 0), 1); r = min(max((uu * b - uw * a) / D, 0), 1 - s); return uv[0] + s * (uv[1] - uv[0]) + r * (uv[2] - uv[0])

def borrow(P, strand, cls, mover, host, tree):
    """Where every strand reads its light: uv (n,2), nan = nowhere near. mover (T): number of the door or drawer a triangle belongs to, -1 = stands still: nothing
    borrows from a thing that can move away. host: {"P", "uv", "mover", "kind", "rect" (short side of the chart in texels)} per triangle that has a chart. tree: function (triangles) -> search tree."""
    n = len(cls); out = np.full((n, 2), np.nan); c = middles(P, strand, n); mine = np.full(n, -1); m = strand >= 0; mine[strand[m]] = mover[m]; good = host["rect"] >= RECT
    for mv in np.unique(mine):
        for k in np.unique(cls[mine == mv]):
            who = np.nonzero((mine == mv) & (cls == k))[0]; lo, hi = c[who].min(0) - REACH[1], c[who].max(0) + REACH[1]; near = (host["P"].max(1) > lo).all(1) & (host["P"].min(1) < hi).all(1); ix = np.nonzero(good & near & (host["mover"] == mv) & (host["kind"] <= k))[0]          # what shows takes no light from inside a cupboard
            if not len(ix): continue
            T, uv = host["P"][ix].astype(np.float64), host["uv"][ix].astype(np.float64); near = tree(T).find_nearest
            for i in who:
                for far in REACH:
                    at, _, j, _ = near(tuple(c[i]), far)
                    if at is not None: out[i] = on_triangle(T[j], uv[j], np.array(tuple(at))); break
    return out
