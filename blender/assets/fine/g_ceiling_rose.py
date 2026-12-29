"""Plaster rose round the canopy of a chandelier: three turned rings with a flat field, painted like the ceiling. Origin: ceiling plane, centre; hangs down 26 mm. Params: r = radius, hole = radius that stays free for the canopy."""
import hl
META = {"id": "g_ceiling_rose", "size": [0.72, 0.72, 0.026], "room": "f1_foyer"}
PROF = [(0, -0.0008), (0, -0.0100), (0.05, -0.0165), (0.14, -0.0145), (0.19, -0.0225), (0.27, -0.0260), (0.33, -0.0185), (0.60, -0.0120), (0.68, -0.0205), (0.77, -0.0225), (0.82, -0.0140), (0.94, -0.0110), (0.98, -0.0055), (1, 0.0005)]

def build(ctx, seed=0, r=0.36, hole=0.0705, mat="paint_ceiling_white"):
    root = ctx.root("ceiling_rose"); hl.lathe("rose", [(hole + (r - hole) * a, z) for a, z in PROF], mat=ctx.mat(mat), parent=root, n=56); return root
