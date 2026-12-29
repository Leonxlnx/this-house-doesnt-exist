"""Chalk on the driveway and on the Hendersons' walk. kind: draw (what = picture 2.20 x 1.50 m, hopscotch 0.95 x 3.00, lemonade 1.50 x 0.36, arrow 0.60 x 0.26, tictactoe, names, rainbow, dust;
joints = [[left, right], ...]: expansion joints that cross the picture, heights above its middle at the left and the right border in metres, nothing is drawn over the 10 mm of a joint), stub (stick of sidewalk chalk, colour pink blue yellow green, length 0.02 to 0.10, worn end at +Y).
Pictures lie at z 0, top to +Y: put them 3.8 mm above the concrete, the stains of the driveway reach 3.2 mm."""
import math
import numpy as np
from out_kit import assembler, get_co, np_mesh, set_co
META = {"id": "out_chalk", "size": [2.2, 1.5, 0.001], "room": "ext_yard"}
INKS = {"pink": "#e88fa8", "yellow": "#efd565", "blue": "#86b7e0", "green": "#93c98f"}          # what the stick leaves (use_write.js reads hs.ink.color)

def draw(k, what="picture", joints=(), scale=1.0, gap=0.010, **_):
    w, h = (v * scale for v in k.size_of("~" + what)); L = [[-h / 2, -h / 2]] + sorted([float(a), float(b)] for a, b in joints if -h / 2 + 0.03 < min(a, b) and max(a, b) < h / 2 - 0.03) + [[h / 2, h / 2]]; P, F, UV = [], [], []; g = gap / 2
    for i in range(len(L) - 1):          # one sheet between every two joints
        lo, hi = [v + (g if i else 0) for v in L[i]], [v - (g if i + 2 < len(L) else 0) for v in L[i + 1]]; b = len(P); Q = [(-w / 2, lo[0]), (w / 2, lo[1]), (w / 2, hi[1]), (-w / 2, hi[0])]; P += [(x, y, 0.0) for x, y in Q]; F.append([b, b + 1, b + 2, b + 3]); UV += [(x / w + 0.5, y / h + 0.5) for x, y in Q]
    k.keep(np_mesh("p", P, F, UV, None), "~" + what, "cover", dens=0.0); k.static()

def stub(k, colour="pink", length=0.045, **_):
    r = k.r; R = 0.0125; k.lathe("#chalk_" + colour, [(0, 0), (R - 0.0012, 0), (R, 0.0012), (R * 0.985, length * 0.6), (R * 0.95, length - 0.0015), (R * 0.88, length), (0, length)], (0, -length / 2, 0), (0, 0, 180), axis="y", n=18)      # 25 mm thick, axis 'y' grows to -Y, turned round: worn end at +Y
    n = np.array([math.sin(r.uniform(-0.5, 0.5)), math.cos(0.5), math.sin(0.55)]); n /= np.linalg.norm(n); d = length / 2 - 0.004
    def rub(P): s = np.maximum(P @ n - d, 0); return P - s[:, None] * n          # drawn flat on one side
    set_co(k.parts[-1], rub(get_co(k.parts[-1])), 35); k.done(round(490 * length * 1.75 / 1000, 4), "stone", "chalk", collider="hull", ink={"color": INKS.get(colour, "#eceae6")})          # 4.9 cm2 of plaster, 1.75 kg per litre: 39 g for 45 mm. The name must be exactly "chalk": use_table.js finds use_write by it

build = assembler({"draw": draw, "stub": stub})
