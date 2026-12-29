"""Washing that hangs over the treadmill since Wednesday. Origin = upper side of the round bar (radius `r`) that carries it, the bar runs along X, front -Y. kind:
shirt   training shirt, n = 0 grey, 1 dark blue; thrown over at half its length, the sleeves hang
towel   gym towel, 42 x 86 cm, one side longer
tight: how far the cloth is drawn together along the bar (1 = lies flat over it, 0.72 = bunched up on the 41 cm of a hand rail; what it loses in width goes into deeper folds).
The drape is simulated by cook/lanes/C_tools/office_sim.py (cloth relaxes on the bar); until that ran, the shape drawn here by hand is used."""
import numpy as np
import hl
from office_common import Kit, cache_cloth, math, over_rail, prop, settle
META = {"id": "gym_cloth", "size": [0.60, 0.075, 0.42], "room": "f2_office"}
V = {"shirt": ((0.300, 0.380, "bed_jersey_grey", 0.16), (0.405, 0.270, "bed_jersey_navy", 0.15)), "towel": ((0.300, 0.555, "k_terry", 0.31),)}        # front, back, material, kg

def _shirt(n, seed, r, tight=1.0):
    """Body 50 cm wide, 68 long; the shoulders are at the end of the longer side, the sleeves stick out there and droop."""
    f, b = V["shirt"][n][:2]; t = np.linspace(-1, 1, 23); end = b if n == 0 else -f
    def x(s): d = abs(s - end); w = 0.235 + 0.004 * math.sin(s * 11) + (0.165 * np.clip((0.205 - d) / 0.03, 0, 1) - 0.07 * np.clip((0.06 - d) / 0.06, 0, 1) if d < 0.205 else 0.0); return t * w
    o = over_rail(f"shirt_{n}", x, f, b, r, (0.017, 0.013)[n] + 0.070 * (1 - tight), seed + n * 5, 1.0, 34, 0.10, 0.02)
    c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3); e = np.maximum(np.abs(c[:, 0]) - 0.205, 0); c[:, 0] = np.sign(c[:, 0]) * (np.minimum(np.abs(c[:, 0]), 0.205) + e * 0.34); c[:, 2] -= e * 0.86; c[:, 0] *= tight; o.data.vertices.foreach_set("co", c.ravel()); o.data.update(); return o

def build(ctx, seed=0, kind="shirt", n=0, r=0.0165, tight=1.0):
    root = ctx.root(kind); f, b, m, kg = V[kind][n]
    hand = (lambda: _shirt(n, seed, r, tight)) if kind == "shirt" else (lambda: over_rail("towel", np.linspace(-0.205, 0.205, 17), f, b, r, 0.012, seed + 21, 1.0, 34, 0.05, 0.05))
    bar = [((0.80, 2 * r * 0.86, 2 * r * 0.86), (0, 0, -r), (q, 0, 0)) for q in (0, 45)]; o = cache_cloth(f"{kind}_{n}" + (f"_{round(tight * 100)}" if tight < 1 else ""), lambda: settle(hand(), bar, 40, 0.0030, 0.25, 8, 0.4), hand, ctx.mat(m)); o.parent = root
    o.data.materials.clear(); o.data.materials.append(ctx.mat(m))
    hl.solidify(o, 0.0018 if kind == "shirt" else 0.0034, 0); hl.smooth(o, 80); W = 0.44 * tight if kind == "shirt" else 0.40; t = 0.012; y = r + 0.003 + t / 2
    ctx.col(root, (W, 2 * r, t), (0, 0, 0.0020 + t / 2)); ctx.col(root, (W, t, f * 0.94), (0, -y, -f * 0.47)); ctx.col(root, (W, t, b * 0.94), (0, y, -b * 0.47)); return prop(ctx, root, kg, "fabric", {"shirt": "training shirt", "towel": "gym towel"}[kind], friction=0.9)
