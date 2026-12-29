"""Flashlight that works (behaviour flashlight: click = on / off). kind: metal (aluminium tube, lies along X, beam to -X), lantern (yellow box lamp with a handle, stands, beam to -Y)."""
import math
import hl
from st_common import Kit, assembler
META = {"id": "flashlight", "size": [0.17, 0.036, 0.036], "room": "garage"}

def _lens(k, r, at, rot, axis):
    """Reflector bowl, emitter and glass, all looking along `axis` = 'x' (to -X) or 'y' (to -Y)."""
    d = 0.7 * r; bowl = [(0.14 * r, d), (0.40 * r, 0.62 * d), (0.70 * r, 0.30 * d), (0.98 * r, 0.02 * d), (1.0 * r, 0.0), (0.98 * r, 0.10 * d), (0.45 * r, 0.75 * d), (0.14 * r, d + 0.001), (0.14 * r, d)]
    k.lathe("chrome", bowl, at, rot, axis=axis, n=20); k.lathe("@dt_lamp", [(0, 0.62 * d), (0.13 * r, 0.66 * d), (0.13 * r, d), (0, d)], at, rot, axis=axis, n=12)
    k.lathe("@dt_clear", [(0, -0.0012), (r * 0.99, -0.0012), (r * 0.99, 0.0004), (0, 0.0004)], at, rot, axis=axis, n=20)

def metal(k, colour="black_enamel", **_):
    p = [(0, 0.166), (0.0118, 0.166), (0.0132, 0.1645), (0.0132, 0.1500), (0.0124, 0.1490), (0.0124, 0.1470)]
    for i in range(9): x = 0.144 - i * 0.0075; p += [(0.0128, x), (0.0128, x - 0.0052), (0.0120, x - 0.0058), (0.0120, x - 0.0068)]
    p += [(0.0124, 0.0745), (0.0124, 0.0480), (0.0136, 0.0460), (0.0140, 0.0420), (0.0165, 0.0290), (0.0172, 0.0250), (0.0172, 0.0220), (0.0166, 0.0212), (0.0166, 0.0190), (0.0174, 0.0180), (0.0176, 0.0030), (0.0168, 0.0010), (0.0158, 0.0010), (0.0156, 0.0040), (0.0152, 0.0160), (0, 0.0160)]
    k.lathe(colour, p, (-0.083, 0, 0), axis="x", n=20); k.box("rubber", (0.0140, 0.0098, 0.0040), (-0.026, 0, 0.0126), bev=0.0018, segs=3); k.box("grey", (0.0180, 0.0125, 0.0024), (-0.026, 0, 0.0118), bev=0.0010)
    _lens(k, 0.0155, (-0.0795, 0, 0), (0, 0, 0), "x"); k.fx("beam", {"fx": "beam"}, (-0.0812, 0, 0), (0, 0, -90))
    k.done(0.21, "metal_thin", "flashlight", collider="hull", rest="lie", heavy=True, behavior="flashlight", watts=40, lens=0.0155, grip={"rot": [0, 0, -90]})

def lantern(k, colour="yellow", **_):
    k.box(colour, (0.098, 0.070, 0.082), (0, 0.030, 0.043), bev=0.007, segs=3); k.box("black", (0.102, 0.076, 0.010), (0, 0.030, 0.0052), bev=0.003); k.box("black", (0.100, 0.0020, 0.006), (0, 0.0300, 0.068), bev=0.0008)
    k.lathe("black", [(0.030, 0.0), (0.0440, 0.004), (0.0500, 0.024), (0.0520, 0.040), (0.0510, 0.0425), (0.0480, 0.0425), (0.0465, 0.036), (0.030, 0.012), (0.030, 0.0)], (0, 0.000, 0.0530), axis="y", n=36); _lens(k, 0.0470, (0, -0.0385, 0.0530), (0, 0, 180), "y")
    k.sweep("black", [(0, -0.002, 0.083), (0, -0.004, 0.108), (0, 0.010, 0.120), (0, 0.045, 0.122), (0, 0.062, 0.112), (0, 0.063, 0.083)], hl.rounded_rect(0.020, 0.0095, 0.003, 2), up=(0, 1, 0.3), smooth=4); k.box("red", (0.011, 0.016, 0.0055), (0, 0.022, 0.1275), bev=0.0018)
    k.col((0.10, 0.074, 0.084), (0, 0.030, 0.042)); k.col((0.090, 0.040, 0.090), (0, -0.020, 0.053)); k.col((0.018, 0.070, 0.010), (0, 0.029, 0.118)); k.fx("beam", {"fx": "beam"}, (0, -0.0402, 0.053))
    k.done(0.62, "plastic", "lantern", rest="drop", behavior="flashlight", watts=75, angle=26, lens=0.047, grip={"rot": [0, 0, 180]})

build = assembler({"metal": metal, "lantern": lantern})
