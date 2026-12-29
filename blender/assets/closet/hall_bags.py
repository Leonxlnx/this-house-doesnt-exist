"""kind: bagbag (the bag full of bags: a canvas tote on a hook, stuffed with grocery bags; origin = where the handle lies on the hook, 52 mm in front of the wall, front -Y, "hang"), floor (the same thought in small: one plastic bag full of others, tied up, lies on the floor; origin base). FLAT = how far the hanging bag reaches back from its origin."""
import math
import numpy as np
import hl
from hall_kit import assembler
META = {"id": "hall_bags", "size": [0.40, 0.24, 0.74], "room": "f1_foyer"}
FLAT, LOW = 0.046, -0.681

def bagbag(k, **_):
    """36 x 38 cm tote. Filled to the brim it is round in front (15 cm) and flat behind, the bottom hangs through."""
    c = "%canvas_natural"; r = k.r; top, h = -0.310, 0.370; M = 28; ph = r.uniform(0, 6)
    prof = [(0.00, 0.055, 0.030), (0.02, 0.110, 0.052), (0.08, 0.158, 0.078), (0.25, 0.180, 0.098), (0.50, 0.184, 0.102), (0.75, 0.180, 0.092), (0.93, 0.176, 0.080), (1.00, 0.176, 0.078)]
    def ring(v, a, b, inn=0.0):
        z = top - h * (1 - v); q = []
        for i in range(M): t = 2 * math.pi * i / M; cx, sy = math.cos(t), math.sin(t); y = b * math.copysign(abs(sy) ** 0.8, sy); y = min(y, 0.0) * 1.42 + max(y, 0.0) * 0.44; w = 1 + 0.020 * math.sin(5 * t + 6 * v + ph) * (sy < 0.3); q.append(((a - inn) * math.copysign(abs(cx) ** 0.8, cx) * w, (y + (inn if y < 0 else -inn)) * w, z - 0.012 * (cx * cx < 0.4) * (v > 0.9) * (sy < 0)))
        return q
    S = [ring(*p) for p in prof] + [ring(1.0, 0.176, 0.078, 0.0022), ring(0.90, 0.174, 0.076, 0.003), ring(0.86, 0.150, 0.060, 0.003)]; k.loft(c, S, angle=66, dens=0.10)
    for y0, s in ((-0.108, -1), (0.0325, 1)):          # handles: webbing 25 mm, both over the hook
        o = 0.0022 * s; P = [(-0.080, y0, top - 0.050), (-0.078, y0, top + 0.010), (-0.050, y0 * 0.62 + o, top + 0.120), (-0.020, y0 * 0.20 + o, top + 0.240), (-0.006, o, top + 0.303), (0.006, o, top + 0.3115), (0.018, o, top + 0.301), (0.030, y0 * 0.25 + o, top + 0.230), (0.056, y0 * 0.65 + o, top + 0.115), (0.080, y0, top + 0.010), (0.082, y0, top - 0.050)]
        k.sweep(c, hl.catmull(P, 3), hl.rounded_rect(0.0030, 0.024, 0.001, 1), up=(0, 1, 0), dens=0.1)
    # what looks out of it
    k.crumple("%film_white", (0.170, 0.120, 0.130), (-0.075, -0.050, top + 0.025), (10, 20, 15), 0.20, 0.026, 17, 1); k.crumple("%film_blue", (0.120, 0.100, 0.110), (0.030, -0.060, top + 0.020), (30, 0, 50), 0.22, 0.026, 19, 2); k.crumple("$tan", (0.110, 0.090, 0.120), (0.108, -0.040, top + 0.012), (0, 25, 80), 0.20, 0.028, 17, 3)
    G = [[((u - 0.5) * 0.190 - 0.030, -0.118 - 0.018 * math.sin(math.pi * u) + 0.016 * v + 0.006 * math.sin(9 * u + 4 * v), top - 0.030 + 0.125 * v - 0.022 * math.sin(6.5 * u + 1.0) * v) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 5)]; k.grid("%bag_print", k.in_front(G), 0.0006, "cover", dens=0.0, back="%film_white")          # one falls out over the front, the print can be read
    k.box("kraft_paper", (0.250, 0.016, 0.300), (0.020, 0.004, top - 0.020), (0, 7, 0), bev=0.003, segs=1, dens=0.2); k.picture("%bag_kraft", 0.244, 0.294, (0.020, -0.0045, top - 0.020), (0, 7, 0))
    k.col((0.330, 0.135, h * 0.94), (0, -0.045, top - h / 2)); k.col((0.260, 0.100, 0.090), (0, -0.045, top + 0.040)); k.join(rest=None)
    k.ctx.hs(k.root, {"prop": True, "mass": 0.75, "mat": "fabric", "collider": "compound", "name": "bag full of bags", "hang": [0, 0, 0], "com": [0, -0.020, top - 0.170], "friction": 0.8})

def floor(k, **_):
    """One bag stuffed with a dozen others, handles knotted on top: a ball of 26 x 20 x 20 cm."""
    k.crumple("%film_white", (0.250, 0.195, 0.170), (0, 0, 0.085), (0, 0, 0), 0.10, 0.030, 14, 5, flat=0.9, dens=0.06); G = [[((u - 0.5) * 0.150, -0.099 - 0.016 * math.cos((u - 0.5) * 2.6) - 0.004 * math.sin(7 * u + 3 * v), 0.045 + 0.095 * v) for u in np.linspace(0, 1, 7)] for v in np.linspace(0, 1, 6)]; k.grid("%bag_print", k.in_front(G), 0.0006, "cover", dens=0, back="%film_white")
    for s in (-1, 1): k.crumple("%film_white", (0.060, 0.030, 0.075), (s * 0.026, 0.004 * s, 0.195), (0, s * 24, s * 20), 0.25, 0.016, 26, 7 + s)
    k.crumple("%film_white", (0.036, 0.034, 0.030), (0, 0, 0.168), (0, 0, 30), 0.20, 0.012, 30, 9); k.col((0.200, 0.150, 0.150), (0, 0, 0.076)); k.done(0.09, "plastic", "bag of bags", friction=0.8)

build = assembler({"bagbag": bagbag, "floor": floor})
TRY = [{"kind": "bagbag"}, {"kind": "floor"}]
