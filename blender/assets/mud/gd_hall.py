"""Mudroom hall, store cupboard, powder room (cook/lanes/E/detail_small.md). kind:
cushion   long seat pad for mud/bench, 1.34 x 0.34 x 0.055, linen with piping and seven tufts. Origin: middle, on the seat. Fixed. TOP = its height
tray      low black metal tray for wet boots, w x d, with a ribbed mat in it. Origin on the floor. Fixed
board     family board 0.86 x 0.56: oak frame, on the left the month on linen with four pins, on the right three slots for letters. Origin: wall, middle
wraps     oak board 0.62 x 0.40 with three rods: rolls of wrapping paper, below them spools of ribbon. Origin: wall, middle
light     flat round ceiling light for the slope over the store cupboard (tilt = angle of the slope), shines straight down; behaviour flashlight, the door switches it. Origin on the ceiling
brush     toilet brush in a white canister with a brass rod. Loose"""
import hl, sys
if hl.ROOT + "/blender/assets/garage" not in sys.path: sys.path.append(hl.ROOT + "/blender/assets/garage")
from gd_common import *
META = {"id": "gd_hall", "size": [1.34, 0.34, 0.055], "room": "f1_mudhall"}
OAK, BRASS, LINEN = "@oak_furniture", "@metal_brass_aged", "@linen_natural"
TOP = 0.0510

def cushion(k, w=1.340, d=0.335, **_):
    h = 0.050; tuft = [(-w / 2 + w * (i + 0.5) / 7, 0.0) for i in range(7)]
    def press(P):
        q = P.copy(); top = P[:, 2] > 0
        for x, y in tuft: q[:, 2] -= top * 0.0100 * np.exp(-(((P[:, 0] - x) / 0.034) ** 2 + ((P[:, 1] - y) / 0.050) ** 2))
        return q
    k.soft(LINEN, (w, d, h), (0, 0, h / 2 + 0.0008), r=0.016, step=0.045, segs=2, deform=press)
    for z in (0.0085, h - 0.0070): k.tube(LINEN, [(x, y, z) for x, y in hl.rounded_rect(w + 0.0016, d + 0.0016, 0.016, 3)], 0.0030, 6, closed=True)
    for x, y in tuft: k.lathe(LINEN, [(0.0090, -0.0015), (0.0084, 0.0014), (0.0050, 0.0034), (0, 0.0040)], (x, y, h - 0.0095), n=10)
    k.col((w, d, h), (0, 0, h / 2)); k.static()

def tray(k, w=0.360, d=0.330, **_):
    k.keep(st.tray_mesh("p", [(w - 0.022, d - 0.022, 0.0004, 0.016), (w - 0.016, d - 0.016, 0.0030, 0.018), (w - 0.004, d - 0.004, 0.0260, 0.024), (w, d, 0.0275, 0.026)], 0.0016), "@metal_black"); k.box("@rubber_black", (w - 0.040, d - 0.040, 0.0024), (0, 0, 0.0034), bev=0)
    for i in range(9): k.box("@rubber_black", (0.0080, d - 0.044, 0.0022), (-w / 2 + 0.040 + (w - 0.080) * i / 8, 0, 0.0056), bev=0)
    k.col((w - 0.02, d - 0.02, 0.0062), (0, 0, 0.0032)); k.static()

def board(k, **_):
    W, H, t, f = 0.860, 0.560, 0.022, 0.030; x1 = 0.128
    for s in (-1, 1): k.box(OAK, (W, t, f), (0, -t / 2 - 0.0004, s * (H - f) / 2), bev=0.0018, segs=2, grain="x"); k.box(OAK, (f, t - 0.0004, H - 2 * f), (s * (W - f) / 2, -t / 2 - 0.0002, 0), bev=0.0014, segs=1, grain="z")
    k.box(OAK, (f, t - 0.0006, H - 2 * f), (x1, -t / 2 - 0.0002, 0), bev=0.0014, segs=1, grain="z"); a, b = -W / 2 + f, x1 - f / 2; k.box(LINEN, (b - a, 0.0100, H - 2 * f), ((a + b) / 2, -0.0056, 0), bev=0)
    w, h = (1.20 * q for q in k.size_of("&month")); xm, zm = (a + b) / 2, 0.012; k.picture("&month", w, h, (xm, -0.0114, zm), t=0)
    for sx, c in ((-1, "brass"), (1, "brass")): k.lathe(c, [(0, 0.0095), (0.0042, 0.0085), (0.0048, 0.0060), (0.0024, 0.0040), (0.0022, 0.0), (0, 0)], (xm + sx * (w / 2 - 0.012), -0.0112, zm + h / 2 - 0.010), (90, 0, 0), n=10)
    a, b = x1 + f / 2, W / 2 - f; xm, w = (a + b) / 2, b - a - 0.0006; k.box("@laundry_mud_blue", (w, 0.0060, H - 2 * f), (xm, -0.0036, 0), bev=0)
    for i, (n, z, let) in enumerate((("mail", 0.092, ((0.200, 0.105, "white", 1.5, 0.010), (0.190, 0.120, "cream", -2.0, -0.012))), ("school", -0.070, ((0.205, 0.150, "aged_white", 1.0, 0.004),)), ("todo", -0.232, ((0.150, 0.110, "cream", -1.5, -0.016),)))):
        k.box(OAK, (w, 0.0100, 0.112), (xm, -0.0560, z + 0.060), (-9, 0, 0), bev=0.0016, segs=1, grain="x"); k.box(OAK, (w, 0.0440, 0.0090), (xm, -0.0290, z + 0.0050), bev=0.0010, segs=1, grain="x")
        for s in (-1, 1): k.extrude(OAK, [(-0.0066, 0.0096), (-0.0465, 0.0096), (-0.0620, 0.110), (-0.0066, 0.110)][::-1], 0.0080, (xm + s * (w / 2 - 0.0041) - 0.0040, 0, z), plane="yz", bev=0.0006, segs=1)
        n0 = len(k.parts); k.label("&slot_" + n, (0, 0, 0), 0.048, BRASS, 0.0035); k.turn(Matrix.Translation((xm, -0.0616, z + 0.062)) @ Matrix.Rotation(RAD(-9), 4, "X"), n0)
        for j, (lw, lh, cell, roll, dx) in enumerate(let): k.box(cell, (lw, 0.0022, lh), (xm + dx, -0.0150 - 0.0110 * j, z + 0.0112 + lh / 2 + 0.004), (-3 - 2 * j, roll, 0), bev=0)
    k.col((W, 0.022, H), (0, -0.0112, 0)); k.col((b - a, 0.060, 0.450), (xm, -0.034, 0.0)); k.static(name="family board")

def wraps(k, **_):
    W, H, t = 0.620, 0.400, 0.016; k.box(OAK, (W, t, H), (0, -t / 2 - 0.0004, 0), bev=0.0024, segs=2, grain="x"); turn = lambda y, z: Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    for s in (-1, 1):
        k.extrude(OAK, [(-t - 0.0004, -0.176), (-t - 0.040, -0.176), (-t - 0.052, -0.160), (-t - 0.052, 0.140), (-t - 0.040, 0.160), (-t - 0.0004, 0.160)][::-1], 0.014, (s * 0.288 - 0.007, 0, 0), plane="yz", bev=0.0012, segs=1)
        for z in (0.182, -0.186): k.lathe(BRASS, [(0, 0.0014), (0.0034, 0.0010), (0.0040, 0), (0, 0)], (s * 0.290, -t - 0.0006, z), (90, 0, 0), n=8)
    y = -t - 0.0290
    for i, (z, c, r) in enumerate(((0.110, "paper_b", 0.0235), (0.030, "paper_a", 0.0215), (-0.050, "paper_c", 0.0225))):
        L = 0.500; k.rod(BRASS, (-0.2806, y, z), (0.2806, y, z), 0.0045, 8); k.at(turn(y, z - r + 0.0130), k.wrap, "&" + c, r, L, (0, 0, -L / 2), -180, 180, 20)
        for s in (-1, 1): k.at(turn(y, z - r + 0.0130), k.lathe, "@k_cardboard", [(0.0125, s * L / 2), (r, s * L / 2)][::s], n=20)
        k.at(turn(y, z - r + 0.0130), k.lathe, "@k_cardboard", [(0.0125, L / 2), (0.0125, -L / 2)], n=14)
    z = -0.130; k.rod(BRASS, (-0.2806, y, z), (0.2806, y, z), 0.0045, 8); x = -0.235
    for w, cell in ((0.026, "red"), (0.040, "bristle_green"), (0.018, "cream"), (0.030, "blue"), (0.040, "cream"), (0.022, "bristle_green")):
        q = 0.0040; k.at(Matrix.Translation((x + w / 2, y, z - 0.0040)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), k.lathe, "aged_white", [(0.0085, -w / 2), (0.0265, -w / 2), (0.0265, -w / 2 + 0.0014), (0.0085, -w / 2 + 0.0014)], n=18); k.at(Matrix.Translation((x + w / 2, y, z - 0.0040)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), k.lathe, "aged_white", [(0.0085, w / 2 - 0.0014), (0.0265, w / 2 - 0.0014), (0.0265, w / 2), (0.0085, w / 2)], n=18)
        k.at(Matrix.Translation((x + w / 2, y, z - 0.0040)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), k.lathe, cell, [(0.0085, -w / 2 + 0.0014), (0.0225, -w / 2 + 0.0014), (0.0225, w / 2 - 0.0014), (0.0085, w / 2 - 0.0014)], n=18); x += w + 0.030
    k.col((W, 0.070, H), (0, -0.036, 0)); k.static(name="wrapping paper")

def light(k, tilt=33.83, watts=60, angle=78, kelvin=3500, **_):
    M = Matrix.Rotation(RAD(-tilt), 4, "X"); k.at(M, k.lathe, "white", [(0, -0.0004), (0.0920, -0.0004), (0.0930, -0.0030), (0.0930, -0.0160), (0.0900, -0.0200), (0.0800, -0.0210), (0.0790, -0.0180), (0, -0.0180)], n=36); k.at(M, k.lathe, "aged_white", [(0.0788, -0.0181), (0.0740, -0.0235), (0.0560, -0.0290), (0.0300, -0.0318), (0, -0.0326)], n=32)
    n = M @ Vector((0, 0, -0.0420)); k.fx("beam", {"fx": "beam"}, (0, n.y, n.z), (90, 0, 0)); c = M @ Vector((0, 0, -0.0160)); k.col((0.170, 0.170, 0.030), tuple(c), (-tilt, 0, 0)); k.fixed("closet light", behavior="flashlight", watts=watts, angle=angle, kelvin=kelvin, lens=0.0300)

def brush(k, **_):
    w = "@ceramic_glaze_white"; k.lathe(w, [(0, 0), (0.0440, 0), (0.0465, 0.0025), (0.0470, 0.0060), (0.0470, 0.1480), (0.0450, 0.1510), (0.0430, 0.1490), (0.0425, 0.0080), (0, 0.0070)], n=30); k.lathe(BRASS, [(0, 0.1500), (0.0440, 0.1505), (0.0445, 0.1520), (0.0440, 0.1535), (0.0080, 0.1545), (0.0052, 0.1580), (0.0050, 0.3700), (0.0085, 0.3740), (0.0105, 0.3810), (0.0085, 0.3880), (0, 0.3905)], n=20)
    k.col((0.080, 0.080, 0.152), (0, 0, 0.076)); k.col((0.012, 0.012, 0.236), (0, 0, 0.272)); k.done(0.9, "ceramic", "toilet brush", com=(0, 0, 0.060))

build = table({"cushion": cushion, "tray": tray, "board": board, "wraps": wraps, "light": light, "brush": brush})
