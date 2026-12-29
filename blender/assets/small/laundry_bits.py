"""Small things of the laundry. kind: clothes_peg (n 0 wood, 1 blue plastic, 2 pink plastic; clipped=True hangs on a line at the origin, wire along X), peg_basket (basket with pegs, some of them loose), lint_roller (used, last sheet half torn)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise
META = {"id": "laundry_bits", "size": [0.075, 0.012, 0.012], "room": "f1_laundry"}

def _peg(k, n=0, at=None, low=False):
    i0 = len(k.parts); wood = n == 0; cell = ("pine_bare", "blue", "pink", "yellow")[n % 4]; L = 0.073
    for s in (-1, 1):
        q = [(-L / 2, 0.0004), (-L / 2, 0.0054), (0.004, 0.0060), (0.010, 0.0056), (L / 2, 0.0098), (L / 2, 0.0066), (0.0085, 0.0010), (0.0050, 0.0022), (0.0020, 0.0010), (-0.0165, 0.0002), (-0.0195, 0.0022), (-0.0235, 0.0002)]; k.extrude(cell, [(x, s * y) for x, y in q][::s], 0.0098 if wood else 0.0085, (0, 0, -0.0049), bev=0 if low else 0.0005, segs=1, **({"mode": "fit"} if wood else {}))
    if low:
        k.cyl("zinc_screw", 0.0034, 0.0124, (0.0046, 0, 0), n=6, origin="center", bev=0)
        if at is not None: k.turn(at, i0)
        return
    H = [(0.0046 + 0.0031 * math.cos(a), 0.0031 * math.sin(a), -0.0062 + 0.0124 * a / (2 * math.pi * 4)) for a in [2 * math.pi * 4 * i / 32 for i in range(33)]]; k.tube("zinc_screw", H, 0.00062, 4); [k.tube("zinc_screw", [(0.0046, s * 0.0031, s * 0.006), (-0.006, s * 0.0064, s * 0.0052), (-0.0085, s * 0.0062, 0)], 0.00062, 4) for s in (-1, 1)]
    if at is not None: k.turn(at, i0)

def clothes_peg(k, n=0, clipped=False, **_):
    _peg(k, n)
    if clipped: k.turn(Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((0.0198, 0, 0))); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.007, "mat": "wood" if n == 0 else "plastic", "collider": "box", "name": "clothes peg", "hang": [0, 0, 0]})
    else: k.done(0.007 if n == 0 else 0.005, "wood" if n == 0 else "plastic", "clothes peg", rest="lie", collider="box")

def peg_basket(k, loose=5, **_):
    r = k.r; W, D, H = 0.215, 0.150, 0.085; bars = 26; f = lambda z: 0.86 + 0.14 * z / H; ring = lambda z, e=0: [(x, y, z) for x, y in hl.rounded_rect(W * f(z) + e, D * f(z) + e, 0.030, 6)]
    k.loft("white", [ring(0), ring(0.0025), ring(0.0025, -0.004), ring(0.0010, -0.004)], angle=40); k.box("white", (W * 0.84, D * 0.84, 0.0024), (0, 0, 0.0015), bev=0.0008, segs=1)
    for z, e in ((0.030, 0.0022), (0.056, 0.0022), (H - 0.004, 0.0060)): k.sweep("white", ring(z), hl.rounded_rect(0.0055 if e > 0.004 else 0.0030, 0.0080 if e > 0.004 else 0.0042, 0.0012, 1), closed=True)
    a, b = np.array(ring(0.001)), np.array(ring(H - 0.004)); m = len(a); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(a, -1, 0) - a, axis=1))]); L = per[-1]; pick = lambda P, s: [np.interp(s, per, np.append(P[:, c], P[0, c])) for c in range(3)]
    for i in range(bars * 2): s = L * i / (bars * 2); p, q = pick(a, s), pick(b, s); nrm = (p[0], p[1], 0); k.sweep("white", [tuple(p), tuple(q)], hl.rounded_rect(0.0048, 0.0022, 0.0006, 1), up=nrm)
    for i in range(26):          # the fixed heap
        t = i / 26; z = 0.0135 + 0.030 * t + 0.005 * r.random(); x = r.uniform(-0.062, 0.062); y = r.uniform(-0.036, 0.036); _peg(k, r.choice([0, 0, 0, 1, 2, 3]), Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(-0.34, 0.34) * t, 4, "Y") @ Matrix.Rotation(r.uniform(0, 6.28), 4, "X"), True)
    k.tub(W * 0.92, D * 0.92, H, 0.004, 0.044); k.done(0.31, "plastic", "basket of clothes pegs", friction=0.7)
    for i in range(loose): c = k.child(f"peg_{i}", (r.uniform(-0.050, 0.050), (i / max(1, loose - 1) - 0.5) * 0.072, 0.0455), (0, 0, r.uniform(-30, 30)), seed=0); clothes_peg(c, [0, 1, 0, 2, 0, 3][i % 6])

def lint_roller(k, **_):
    k.lathe("sky", [(0, 0), (0.0100, 0.0010), (0.0135, 0.006), (0.0140, 0.030), (0.0118, 0.062), (0.0130, 0.092), (0.0125, 0.112), (0.0090, 0.118), (0.0055, 0.122), (0.0055, 0.128), (0, 0.128)], n=20); k.lathe("white", [(0.0140, 0.128), (0.0185, 0.129), (0.0185, 0.131), (0.0150, 0.133), (0.0150, 0.229), (0.0185, 0.231), (0.0170, 0.233), (0, 0.233)], n=20); R = 0.0232; k.lathe("white", [(0.0186, 0.131), (R - 0.0006, 0.131), (R - 0.0006, 0.231), (0.0186, 0.231), (0.0186, 0.131)], n=28)
    k.wrap("roller_band", R, 0.0995, (0, 0, 0.1313), -178, 150, 30, 1); P = [(math.radians(150 + a), e) for a, e in ((0, 0), (6, 0.0008), (13, 0.0040), (20, 0.0095))]; V = [[((R + e) * math.sin(a), -(R + e) * math.cos(a), z) for z in (0.132, 0.165, 0.198, 0.2305)] for a, e in P]; from st_common import np_mesh
    F = [(j * 4 + i, j * 4 + i + 1, (j + 1) * 4 + i + 1, (j + 1) * 4 + i) for j in range(3) for i in range(3)]; Q = [p for row in V for p in row]; k.keep(hl.solidify(np_mesh("p", Q, F, [(Q[i][0], Q[i][2]) for f in F for i in f], None), 0.0003, 0), "white", dens=0); k.turn(Matrix.Rotation(math.radians(90), 4, "Y")); k.done(0.115, "plastic", "lint roller", rest="lie", friction=0.9)

build = assembler({"clothes_peg": clothes_peg, "peg_basket": peg_basket, "lint_roller": lint_roller})
