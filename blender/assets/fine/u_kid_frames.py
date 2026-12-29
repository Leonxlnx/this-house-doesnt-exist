"""A drawing of the child in a plain oak frame with a white mat, under glass. Origin: middle of the picture on the wall, front -Y, tilt 0. cell: art_bug, art_dig, art_train, art_worm (assets/kids sheet).
All frames have one outer size (W x H), the drawing sits in the mat with its own proportions, so three in a row look like one set."""
import math, os, sys
import numpy as np
import hl
for _p in ("kids", "decor"):
    if f"{hl.ROOT}/blender/assets/{_p}" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/{_p}")
from kid_common import K, mm, sheet, join_at
META = {"id": "u_kid_frames", "size": [0.40, 0.024, 0.32], "room": "f2_kid"}
W, H, FW, D, Y0 = 0.400, 0.320, 0.016, 0.022, 0.0015          # outer size, width and depth of the moulding, air behind it

def _plate(name, hw, hh, y, cz=0.0): return sheet(name, np.array([[(-hw, y, cz - hh), (hw, y, cz - hh)], [(-hw, y, cz + hh), (hw, y, cz + hh)]], float))

def build(ctx, seed=0, cell="art_train"):
    root = ctx.root("u_kid_frames"); k = K(ctx, seed); oak = ctx.mat("oak_furniture"); P = []; y = -(Y0 + D / 2)
    for s in (-1, 1):
        P.append(hl.box("rail", (W, D, FW), (0, y, s * (H - FW) / 2), oak, None, 0.0012, 2, grain="x", seed=seed + s)); P.append(hl.box("stile", (FW, D, H - 2 * FW), (s * (W - FW) / 2, y, 0), oak, None, 0.0012, 2, grain="z", seed=seed + 4 + s))
    iw, ih = W / 2 - FW + 0.001, H / 2 - FW + 0.001; w, h = mm(cell); f = min((2 * iw - 0.080) / w, (2 * ih - 0.076) / h); w, h = w * f / 2, h * f / 2; face = -(Y0 + D - 0.0070)
    P.append(hl.box("mat", (2 * iw, 0.0030, 2 * ih), (0, face + 0.0030, 0), ctx.mat("liv_mat_board"), None, 0.0002, 1)); q = _plate("drawing", w, h, face + 0.0010, 0.003); P.append(k.pic(q, cell, "-y", rect=(-w, w, 0.003 - h, 0.003 + h), faces=lambda n, c: np.ones(len(n), bool)))
    join_at(P, "frame", root); join_at([hl.box("glass", (2 * iw, 0.0012, 2 * ih), (0, face - 0.0030, 0), ctx.mat("glass_thin"), None, 0, 1)], "glass", root)
    ctx.col(root, (W, D, H), (0, y, 0)); ctx.hs(root, {"prop": True, "mass": 0.9, "mat": "wood", "collider": "compound", "name": "picture", "hang": [0, 0, H * 0.40]}); return root
