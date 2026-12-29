"""Street trees in the planting strip (y -14.6 to -12.6) and trees of the neighbours, seen from the front door, the study and the sidewalk. World metres.
Leaves have the same size in metres on every tree: lod 0 up to about 20 m from the study and the front door, lod 1 up to 50 m, lod 2 only beyond."""
import math

def place(ctx):
    S = "green/tree"; Z = -0.74
    ctx.place(S, at=(-1.9, -13.6, Z), rot=20, id="g_street_w", params={"species": "maple", "lod": 0, "height": 7.4, "width": 5.2}, seed=6)
    ctx.place(S, at=(14.9, -13.6, Z), rot=140, id="g_street_e", params={"species": "maple", "lod": 0, "height": 6.6, "width": 4.7}, seed=7)
    for i, (x, k, r) in enumerate([(-1.9, "w", 0.27), (14.9, "e", 0.25)]):          # grass, leaves and twigs at the foot
        ctx.place("green/grass_tuft", at=(x, -13.6, Z), rot=70 * i, id=f"g_street_tuft_{k}", params={"ring": [r, 16], "h": 0.11}, seed=2 + i); ctx.place("green/leaf_litter", at=(x, -13.6, Z), rot=90 * i, id=f"g_street_litter_{k}", params={"kind": "maple", "n": 34, "r": 1.0, "hole": 0.26, "foot": 0.55, "twigs": 3}, seed=2 + i)
    # one model per species and seed, different sizes by scale
    H = {"maple": 7.6, "oak": 7.6}
    for i, (x, h, k) in enumerate([(-14.5, 8.0, "maple"), (-26, 7.4, "oak"), (31.2, 7.6, "maple"), (39, 8.2, "oak"), (51, 7.5, "maple"), (-38, 8.0, "maple")]): ctx.place(S, at=(x, -13.6, Z), rot=(i * 137) % 360, scale=round(h / H[k], 3), id=f"g_street_{i}", params={"species": k, "lod": 1, "height": H[k], "width": 5.4}, seed=1 + i % 2)
    for i, (x, h, k) in enumerate([(-9, 7.8, "maple"), (3.5, 7.2, "oak"), (17, 8.0, "maple"), (30, 7.5, "oak"), (43, 8.2, "maple"), (-22, 7.6, "oak")]): ctx.place(S, at=(x, -24.7, Z), rot=(i * 97 + 40) % 360, scale=round(h / H[k], 3), id=f"g_street_s{i}", params={"species": k, "lod": 1, "height": H[k], "width": 5.4}, seed=1 + i % 2)
