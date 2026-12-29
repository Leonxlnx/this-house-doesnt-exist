"""Bathroom scale, pushed against the wall with a foot. 300 x 300 x 24 mm: white tempered plate 6 mm with a dead display, grey body, four rubber feet, dust and one hair on the plate of nobody (the plate is clean where the feet stand).
Origin: middle of the footprint, front -Y (the display is at the back, +Y). Loose, 1.6 kg."""
import math
import hl
from lw_bottles import Kit, assembler
META = {"id": "lw_scale", "size": [0.300, 0.300, 0.0245], "room": "f2_primary_bath"}

def scale(k, **_):
    W = 0.300; rr = lambda e, z, r=0.028: [(x, y, z) for x, y in hl.rounded_rect(W - 2 * e, W - 2 * e, r, 5)]
    for x in (-1, 1):
        for y in (-1, 1): k.lathe("rubber", [(0, 0.0), (0.0100, 0.0), (0.0112, 0.0012), (0.0104, 0.0050), (0, 0.0050)], (x * 0.112, y * 0.112, 0), n=16)
    k.loft("dark_grey", [rr(0.030, 0.0040, 0.020), rr(0.0240, 0.0050, 0.022), rr(0.0200, 0.0170, 0.022), rr(0.0220, 0.0180, 0.022)], angle=40)
    k.loft("white", [rr(0.0012, 0.0180), rr(0.0, 0.0192), rr(0.0, 0.0226), rr(0.0012, 0.0238)], angle=40); k.picture("&scale", W - 0.0100, W - 0.0100, (0, 0, 0.02395), (-90, 0, 0))
    k.box("&hair", (0.0002, 0.0520, 0.0002), (0.0600, 0.0200, 0.0241), (0, 0, 37), bev=0, segs=1); k.box("&hair", (0.0002, 0.0400, 0.0002), (0.0860, -0.0180, 0.0241), (0, 0, 62), bev=0, segs=1)
    k.col((0.236, 0.236, 0.0180), (0, 0, 0.0090)); k.col((W - 0.002, W - 0.002, 0.0060), (0, 0, 0.0209)); k.done(1.60, "glass", "bathroom scale", friction=0.9)

build = assembler({"scale": scale})
