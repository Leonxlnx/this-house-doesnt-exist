"""The small things outside, street and sidewalk (lane D, outside_small): what the gas company sprayed, flags, gutter leaves, the paper flag of the fourth, the empty lemonade stand of the Hendersons, crumbs of every day (gum, leaf prints, can, cups). World metres.
Sidewalk y -12.6 to -11.1 with a joint every 1.5 m (x = 0, 1.5, 3 ...), planting strip to y -14.6, gutter pan y -14.75 to -15.2, frame of the drain x 10.38 to 11.62: heights in blender/assets/small/out_place.py."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "small"))
if PACK not in sys.path: sys.path.insert(0, PACK)
import out_place as O

INK = O.INK

def survey(p):
    """Yellow = gas, blue = water, orange = cable. The gas pipe runs beside the drive to the meter at the garage."""
    P = p.put; M = lambda what, s, x, y, r, id, **k: P("out_utility", s, x, y, r, id, 0, INK, kind="mark", what=what, **k)
    M("gas_line", "side", 23.72, -11.84, 88, "gas_line0"); M("gas_text", "side", 24.62, -11.70, 3, "gas_text"); M("gas_arrow", "side", 23.36, -11.98, 86, "gas_arrow"); M("gas_line", "road", 23.66, -17.15, 91, "gas_line1")
    M("water_line", "side", 3.12, -11.88, 93, "water_line"); M("comm_line", "side", 27.90, -11.90, 85, "comm_line")
    for i, (w, x, y, r, l) in enumerate((("gas", 23.76, -13.10, 20, (4, 6)), ("gas", 23.90, -14.20, 205, (-9, 2)), ("water", 3.36, -13.18, 130, (3, -4)), ("comm", 27.62, -13.02, 300, (-2, 11)))): P("out_utility", "strip", x, y, r, f"flag{i}", 7 + i, flat=True, kind="flag", what=w, lean=l)
    P("out_utility", "turf", 30.60, -10.00, 1.5, "transformer", 0, flat=True, kind="transformer")

def gutter(p):
    """Maple leaves that the storm of Tuesday washed together above the drain (x 11.0) and under the trees, gravel, the little flag from the parade."""
    P = p.put; slope = [0, -0.0444]
    for i, (x, y, w, d, n, t) in enumerate(((12.65, -14.93, 1.9, 0.26, 36, 2), (-1.55, -14.92, 2.6, 0.24, 30, 1), (15.30, -14.94, 1.7, 0.22, 17, 0), (31.05, -14.93, 2.3, 0.26, 24, 2))): p.at("green/leaf_litter", x, y, O.height("gutter", x, y) + 0.001, 0, f"leaves{i}", 51 + i, kind="maple", n=n, area=[w, d], slope=slope, twigs=t)
    P("out_bits", "gutter", 8.55, -14.95, 78, "paper_flag", 0, kind="paper_flag"); P("out_bits", "gutter", 9.70, -14.99, 2, "grit0", 6, kind="grit", w=1.30, n=34, big=0.010); P("out_bits", "gutter", 26.10, -14.98, 181, "grit1", 5, kind="grit", w=0.80, n=21)
    for i, (s, x, y, r, l, n) in enumerate((("side", 12.00, -11.86, 90, 1.20, 7), ("side", -4.50, -11.80, -90, 1.00, 6), ("gutter", 6.20, -15.196, 0, 1.50, 8), ("gutter", 28.40, -15.196, 180, 1.10, 6))): P("out_bits", s, x, y, r, f"weeds{i}", 61 + i, -0.002, kind="weeds", length=l, n=n, tall=0.045)          # in joints of the sidewalk, in the seam between pan and asphalt

def lemonade(p):
    """Hendersons', sold out since noon. Arrows on the sidewalk say where it was."""
    P = p.put; D = lambda what, x, y, r, id, **k: P("out_chalk", "side", x, y, r, id, 0, INK, kind="draw", what=what, **k)
    D("arrow", 26.22, -11.98, 4, "arrow0"); D("lemonade", 30.75, -11.82, 1.5, "lemonade", scale=0.94); D("arrow", 32.25, -11.78, -7, "arrow1"); P("out_patio", "lawn", 34.20, -10.45, -6, "lemon_table", 0, kind="lemon_table"); P("out_chalk", "side", 31.62, -12.17, 12, "stub", 6, kind="stub", colour="yellow", length=0.038)
    # one shoe of a grown man. It stood on the hydrant until the storm
    P("small/shoes", "strip", 27.76, -13.86, 34, "shoe", 1, kind="sneakers", single=True)

def crumbs(p):
    """What nobody sees who lives here: old gum, prints of last year's leaves, a can, a ball that got away, the sign of the gutter man, cups and a quarter where the lemonade was."""
    # No square of the sidewalk lies quite level (outside_small/slabs.py lists them): prints stay on squares that are at most 1.7 mm high, never on x -3.0 to 0.0, where the root of the maple lifts the edge by 14 mm
    P = p.put; P("out_more", "side", 10.75, -11.85, 0, "gum0", 1, INK - 0.0006, kind="gum", n=13, w=3.4, d=1.10); P("out_more", "side", 21.30, -11.90, 0, "gum1", 2, INK - 0.0006, kind="gum", n=8, w=2.0, d=1.0)
    P("out_more", "side", 13.70, -11.85, 0, "leaf_prints0", 7, INK - 0.0004, kind="prints", n=9, w=2.4, d=1.10); P("out_more", "side", -4.62, -11.82, 0, "leaf_prints1", 8, INK - 0.0004, kind="prints", n=7, w=1.9, d=1.05); P("out_more", "side", 16.05, -11.62, 40, "scraps", 6, 0.0030, kind="bits", n=7, w=0.9, d=0.7)
    P("out_more", "gutter", 24.72, -14.99, 71, "crushed_can", 0, kind="tin"); P("balls", "gutter", 13.86, -14.792, 20, "tennis", 2, kind="tennis"); P("out_more", "gutter", 27.05, -15.03, 12, "crown", 2, kind="crown", up=True)          # the ball lies at the foot of the curb, where the pan is lowest
    for i, (x, y, r, l) in enumerate(((29.42, -14.94, 5, 0.38), (29.66, -15.04, 163, 0.24))): P("out_more", "gutter", x, y, r, f"stick{i}", 11 + i, kind="stick", length=l, r=0.0070)
    for i, (x, y, q, t, r) in enumerate(((3.92, -12.38, 0.024, 0, 12), (14.86, -11.30, 0.031, 1, 100), (25.36, -12.21, 0.019, 0, 250))): P("out_bits", "side", x, y, r, f"stone{i}", 31 + i, kind="stone", size=q, tone=t)
    P("out_more", "strip", -11.80, -13.55, 9, "sign_gutter", 1, flat=True, kind="sign", what="gutter", lean=(3.0, -5.0))
    T = 0.7118; q = O.above("lawn", 34.34, -10.58, T); p.at("out_more", *q, O.tilt("lawn", 34.34, -10.58, 40), "cup0", 0, kind="cup", stand=True); P("out_more", "side", 33.71, -11.42, 118, "cup1", 1, kind="cup", crushed=True); P("out_more", "lawn", 34.83, -10.12, 250, "cup2", 2, kind="cup")          # T: cream cloth of the table 0.7113 + 0.5 mm
    P("small/coins", "side", 34.62, -11.74, 40, "quarter", 0, kind="quarter")          # the square from 33.0 to 34.5 lies 2.4 mm high and would swallow a coin of 1.75 mm

def place(ctx):
    p = O.Out(ctx, "os_s")
    for part in (survey, gutter, lemonade, crumbs): part(p)
