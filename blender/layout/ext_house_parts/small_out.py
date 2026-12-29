"""The small things outside, on the house itself and on the porch (lane D, outside_small): the gas meter at the garage, the wind chime at the patio. World metres, deck -0.02.
Faces: siding 0.1035 outside the wall lines (porch wall y -0.1035, garage front y 1.0965, garage east x 23.1035, back wall y 11.9035). What the porch had already: small.py of this folder."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PACK = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "small"))
if PACK not in sys.path: sys.path.insert(0, PACK)
import out_place as O

def place(ctx):
    p = O.Out(ctx, "os_h"); P = p.put
    # gas meter at the east wall of the garage: its front faces +X, its middle stays between window (y 4.0 to 5.2) and disconnect (y 6.6)
    p.at("out_utility", 23.1035, 5.86, O.height("lawn", 23.30, 5.86), 90, "gas_meter", 0, kind="gas_meter")
    # wind chime between the patio lantern and the window of the great room, 24 cm off the wall
    p.at("out_garden", 10.02, 11.9035, 2.22, 180, "chime_hook", 0, kind="chime_hook"); p.at("out_garden", 10.02, 12.1435, 2.2228, 180, "chime", 0, kind="chime")
