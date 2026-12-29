"""Rolls, bags and dry stuff of a kitchen drawer. kind:
roll_box (n 0 foil, 1 cling film, 2 parchment; along X, half used ones have a loose end), zip_box (n 0 sandwich, 1 freezer), zip_bag (empty, crumpled flat), napkins, filters (coffee, nested), teabag (n), tea_row (n: ten sachets standing in a cut box),
soda (n: baking soda carton), food_box (n 0..2, open=False with its lid on), food_lid (n), sauce (n 0 soy, 1 ketchup), menu, treats (dog training bites), liners (baking cups), straws."""
import math
import numpy as np
import hl
import st_common as st
from inside_parts import assembler
META = {"id": "inside_wraps", "size": [0.31, 0.055, 0.055], "room": "f1_kitchen"}

def roll_box(k, n=0, **_):
    n %= 3; w = [0.310, 0.310, 0.330][n]; q = 0.0530; cell = ["$foil", "$cling", "$parchment"][n]; side = ["$navy", "$paper", "$tan"][n]; r = k.r
    k.carton(cell, w, q, q, side, top=cell, dent=0.004 + 0.004 * r.random())
    k.box(side, (w - 0.0015, 0.0010, 0.020), (0, -q / 2 - 0.0011, q - 0.0095), (-4, 0, 0), bev=0.0002, segs=1)          # the tongue of the lid stands off a little
    if n != 1:                                                                                                  # the torn end of the roll looks out under the lid
        a = r.uniform(-0.02, 0.02); k.sweep("$foil_plain" if n == 0 else "$tan", [(a, -q / 2 - 0.0020, q - 0.019), (a, -q / 2 - 0.0026, q - 0.026), (a, -q / 2 - 0.0016, q - 0.033 - 0.004 * r.random())], [(-w * 0.44, 0), (w * 0.44, 0), (w * 0.44, 0.0002), (-w * 0.44, 0.0002)], up=(0, 1, 0))
    k.col((w, q, q), (0, 0, q / 2)); k.done([0.34, 0.42, 0.24][n], "cardboard", ["aluminum foil", "cling film", "parchment paper"][n])

def zip_box(k, n=0, **_):
    n %= 2; w, d, h = [(0.190, 0.085, 0.048), (0.270, 0.083, 0.055)][n]; e = 0.00025; side = ["$paper", "$paper"][n]
    k.box(side, (w, d, h), (0, 0, h / 2), bev=0.0009, segs=1); k.picture(["$zip_a", "$zip_b"][n], w - 0.002, d - 0.002, (0, 0, h + e), (-90, 0, 0))
    k.box("dark_grey", (w * 0.46, 0.0002, 0.013), (0.01, -d / 2 - 0.0002, h * 0.55), bev=0, segs=1); k.film(w * 0.40, 0.034, (0.01, -d / 2 - 0.004, h * 0.50), 5, 2, 0.006)          # the slot, a bag hanging out
    k.col((w, d, h), (0, 0, h / 2)); k.done([0.16, 0.24][n], "cardboard", ["sandwich bags", "freezer bags"][n])

def zip_bag(k, **_):
    k.film(0.168, 0.150, nx=7, ny=6, h=0.0036); k.box(["green", "sky"][k.seed % 2], (0.166, 0.0024, 0.0012), (0, 0.068, 0.0018), bev=0, segs=1); k.slim(0.160, 0.145, 0.0030); k.done(0.004, "plastic", "zip bag")

def napkins(k, n=0, **_):
    c = ["$paper", "$coral", "sage"][n % 3]; z = 0.0
    for i, t in enumerate((0.012, 0.014, 0.010)): k.box(c, (0.163, 0.163, t), (k.r.uniform(-1, 1) * 0.0016, k.r.uniform(-1, 1) * 0.0016, z + t / 2), (0, 0, k.r.uniform(-1.4, 1.4)), bev=0.0016, segs=1); z += t * 0.985
    k.done(0.110, "paper", "paper napkins", collider="hull")

def filters(k, **_):
    S = []
    for i, (z, e) in enumerate(((0.0, 1.0), (0.007, 0.998), (0.014, 1.004), (0.0205, 0.996))):          # a pack of cone filters, folded flat: half a disc with a cut-off tip
        S.append([(x * e + 0.001 * math.sin(i * 2.1), y * e, z) for x, y in [(-0.028, -0.054), (0.028, -0.054), (0.062, 0.010), (0.083, 0.044), (0.060, 0.052), (0.0, 0.0545), (-0.060, 0.052), (-0.083, 0.044), (-0.062, 0.010)]])
    k.loft("$paper", S, angle=40); k.done(0.055, "paper", "coffee filters")

def teabag(k, n=0, **_):
    w, d = 0.060, 0.064
    P, UV, F = [], [], []; m = 4
    for s in (1, -1):
        b = len(P)
        for j in range(m + 1):
            for i in range(m + 1): u, v = i / m, j / m; P.append(((u - 0.5) * w, (v - 0.5) * d, 0.0024 + s * (0.0021 * math.sin(math.pi * u) ** 0.6 * math.sin(math.pi * v) ** 0.6 + 0.0002)))
        for j in range(m):
            for i in range(m): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q if s > 0 else q[::-1]; F.append([b + y * (m + 1) + x for x, y in q]); UV += [(x / m, y / m) for x, y in q]
    k.keep(st.np_mesh("p", np.array(P), F, UV, None), ["$tea_a", "$tea_b"][n % 2], "cover", dens=0.2); k.slim(w, d, 0.0046); k.done(0.003, "paper", "tea bag")

def tea_row(k, n=0, **_):
    c = ["$tea_a", "$tea_b"][n % 2]; side = ["green", "yellow"][n % 2]; w, d, h = 0.066, 0.106, 0.036; t = 0.0008; m = 7 + k.seed % 3
    for s in (-1, 1): k.box(side, (t, d, h), (s * (w - t) / 2, 0, h / 2), bev=0, segs=1); k.box(side, (w, t, h), (0, s * (d - t) / 2, h / 2), bev=0, segs=1); k.col((0.003, d, h), (s * (w - 0.003) / 2, 0, h / 2)); k.col((w, 0.003, h), (0, s * (d - 0.003) / 2, h / 2))
    k.box(side, (w, d, t), (0, 0, t / 2), bev=0, segs=1)
    for i in range(m): a = -8 - 7 * k.r.random(); y = -d / 2 + 0.014 + i * 0.0100; k.box("$paper", (0.0600, 0.0024, 0.056), (k.r.uniform(-1, 1) * 0.0015, y, 0.0300), (a, 0, 0), bev=0.0006, segs=1); k.picture(c, 0.0585, 0.0545, (0, y - 0.0016, 0.0300), (a, 0, 0))
    k.col((w - 0.006, 0.010 * m, 0.050), (0, -d / 2 + 0.012 + 0.005 * m, 0.029)); k.done(0.030, "cardboard", "tea bags")

def soda(k, n=0, **_):
    k.carton("$bicarb", 0.075, 0.045, 0.105, "orange", back="$bicarb", dent=0.005); k.col((0.075, 0.045, 0.105), (0, 0, 0.0525)); k.done(0.32, "cardboard", "baking soda")

BOX = [(0.180, 0.130, 0.058), (0.140, 0.100, 0.052), (0.110, 0.110, 0.060)]; LID = ["$coral", "sky", "green", "red"]
def _lid(k, w, d, z, c):
    k.loft(c, [st.ring_xy(w * e, d * e, z + h, 0.018, 3) for e, h in ((1.0, 0.0), (1.012, 0.0010), (1.012, 0.0085), (0.996, 0.0100), (0.90, 0.0100), (0.885, 0.0086))])
def food_box(k, n=0, open=False, **_):
    w, d, h = BOX[n % 3]; k.keep(st.tray_mesh("p", [(w - 0.024, d - 0.024, 0.0005, 0.014), (w - 0.016, d - 0.016, 0.004, 0.018), (w - 0.004, d - 0.004, h - 0.006, 0.020), (w, d, h - 0.005, 0.020), (w, d, h - 0.001, 0.020)], 0.0014), "@dt_film", dens=0.9)
    if open: k.tub(w - 0.004, d - 0.004, h, 0.003, 0.0035)
    else: _lid(k, w, d, h - 0.004, LID[(n + k.seed) % 4]); k.col((w, d, h + 0.005), (0, 0, (h + 0.005) / 2))
    k.done(0.050 + 1.1 * w * d, "plastic", "food box")

def food_lid(k, n=0, **_):
    w, d, _h = BOX[n % 3]; _lid(k, w, d, 0.0, LID[(n + 1 + k.seed) % 4]); k.col((w, d, 0.0100), (0, 0, 0.0050)); k.done(0.020 + 0.5 * w * d, "plastic", "lid")

def sauce(k, n=0, **_):
    c = ["$soy", "$ketchup"][n % 2]; w, d = 0.0350, 0.0540; k.loft("$brown_glass" if n % 2 == 0 else "$pill_red", [[(x, y, z + 0.0028) for x, z in hl.circle(w / 2 * a, 8, b)] for y, a, b in ((-d / 2, 0.98, 0.0003), (-d / 2 + 0.006, 1.0, 0.0004), (0, 0.97, 0.0026), (d / 2 - 0.006, 1.0, 0.0004), (d / 2, 0.98, 0.0003))], dens=1.0)
    def fn(P): P = P.copy(); u, v = P[:, 0] / (w / 2), P[:, 2] / (d / 2); P[:, 1] = -0.0027 * np.clip(1 - v ** 4, 0, 1) * np.sqrt(np.clip(1 - u ** 2, 0, 1)) - 0.0004; return P
    k.picture(c, w * 0.98, d * 0.98, (0, 0, 0.0028), (-90, 0, 0), 6, 6, fn); k.slim(w, d, 0.0055); k.done(0.010, "plastic", ["soy sauce", "ketchup"][n % 2])

def menu(k, **_):
    k.print_flat("$menu", 0.100, 0.208, h=0.0012, curl=0.0036); k.picture("$paper", 0.0985, 0.206, (0.0012, 0.0010, 0.0005), (-90, 0, 0)); k.slim(0.100, 0.208, 0.0030); k.done(0.012, "paper", "takeout menu")

def treats(k, **_):
    w, h = 0.146, 0.190; f = [(0.0, 0.92, 0.030), (0.010, 0.97, 0.034), (0.070, 0.98, 0.033), (0.130, 1.0, 0.020), (0.165, 1.0, 0.006), (h, 1.0, 0.0012), (h + 0.010, 1.0, 0.0012)]
    k.loft("green", [[(x * a, y, z) for x, y in [(w / 2 * math.copysign(abs(math.cos(t)) ** 0.55, math.cos(t)), b * math.copysign(abs(math.sin(t)) ** 0.8, math.sin(t))) for t in [2 * math.pi * i / 16 for i in range(16)]]] for z, a, b in f], dens=0.5)
    zs = np.array([q[0] for q in f]); bs = np.array([q[2] for q in f])
    for s in (1, -1):
        def fn(P): P = P.copy(); u = np.clip(np.abs(P[:, 0]) / (w / 2 * 0.985), 0, 1); b = np.interp(P[:, 2] + 0.100, zs, bs); P[:, 1] = -b * np.clip(1 - u ** (2 / 0.55), 0, 1) ** 0.4 - 0.0008; return P
        k.picture("$treats", w * 0.93, h * 0.94, (0, 0, 0.100), (0, 0, 0 if s > 0 else 180), 10, 8, fn)
    k.col((w * 0.95, 0.060, 0.120), (0, 0, 0.060)); k.col((w, 0.012, 0.070), (0, 0, 0.160)); k.done(0.21, "paper", "dog treats", heavy=True, com=(0, 0, 0.055))

def liners(k, **_):
    m = 24; ring = lambda r, z, f: [((r + f * (i % 2)) * math.cos(2 * math.pi * i / m), (r + f * (i % 2)) * math.sin(2 * math.pi * i / m), z) for i in range(m)]
    k.loft(["$paper", "$coral", "$lilac"][k.seed % 3], [ring(0.0250, 0.0, 0.0002), ring(0.0320, 0.018, 0.0016), ring(0.0355, 0.034, 0.0022), ring(0.0340, 0.034, 0.0020), ring(0.0305, 0.018, 0.0014), ring(0.0240, 0.008, 0.0002)], angle=25); k.done(0.022, "paper", "baking cups", collider="hull")

def straws(k, **_):
    cs = ["$coral", "sky", "yellow", "white"]
    for i, (x, z) in enumerate(((-0.0090, 0.0030), (-0.0026, 0.0030), (0.0040, 0.0031), (0.0104, 0.0030), (-0.0058, 0.0086), (0.0008, 0.0086), (0.0072, 0.0087), (-0.0024, 0.0142), (0.0040, 0.0142))): k.cyl(cs[i % 4], 0.0029, 0.205, (x, 0.1025 + k.r.uniform(-1, 1) * 0.004, z), axis="y", n=6, bev=0)
    k.box("green", (0.0270, 0.0040, 0.0006), (0, 0.020, 0.0178), bev=0, segs=1); k.col((0.026, 0.205, 0.0175), (0, 0, 0.0088)); k.done(0.012, "plastic", "straws")

build = assembler({"roll_box": roll_box, "zip_box": zip_box, "zip_bag": zip_bag, "napkins": napkins, "filters": filters, "teabag": teabag, "tea_row": tea_row, "soda": soda, "food_box": food_box, "food_lid": food_lid, "sauce": sauce, "menu": menu, "treats": treats, "liners": liners, "straws": straws})
