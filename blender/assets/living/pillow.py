"""Throw pillow with a down insert and a corded seam (cover blown up by a cloth simulation, sofa_common.py). Prop. Lies flat, centre at the origin; the layout leans it.
kind: rust | blue | cream | oat | herringbone | ochre | teddy | green, size (w, d), seed: another filling, chop: dent of a hand in the upper edge, 0 = none."""
import hl
from sofa_common import knife_inflated
META = {"id": "pillow", "size": [0.50, 0.50, 0.17], "room": "f1_living"}
KIND = {"rust": ("liv_linen_rust",) * 2, "blue": ("liv_linen_blue",) * 2, "cream": ("liv_linen_white",) * 2, "oat": ("liv_linen_oat",) * 2, "green": ("liv_linen_green",) * 2,
        "herringbone": ("liv_wool_herringbone", "liv_linen_blue"), "ochre": ("liv_velvet_ochre",) * 2, "teddy": ("liv_teddy", "liv_linen_white")}

def build(ctx, seed=0, kind="rust", size=(0.50, 0.50), chop=0.0):
    root = ctx.root("pillow"); fab, trim = (ctx.mat(m) for m in KIND[kind]); w, d = size
    o = knife_inflated("pillow", w, d, 0.30 * min(w, d) + 0.025, fab, 1400, seed=seed % 3, cord_mat=trim, top_dent=chop); o.name = "pillow_body"; o.parent = root
    ctx.hs(root, {"prop": True, "mass": 0.65, "mat": "fabric", "friction": 1.2, "collider": "hull", "name": "pillow"}); ctx.col_hull(o, root, 40)          # friction: a down cushion sinks in and holds; with the 0.58 of plain cloth its hard hull slid down the seat
    return root
