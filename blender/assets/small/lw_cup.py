"""A cup with toothbrushes in it; every brush can be taken out. kind:
mug: thrown by Ellie, lumpy, blue glaze that ran over the bare clay, handle to +X. tumbler: plastic, a little wider at the top.
brushes: list of (colour of the handle, colour of the grip, length, chewed). Default: two of the grown-ups / one of Nora and the chewed one of Theo.
Origin: middle of the cup on the counter. The brushes lean against the rim in two parallel planes 9 mm beside the middle, so they never cross; pose computed below (handle end on the floor of the cup, handle on the rim)."""
import math
import numpy as np
import hl
import st_common as st
from lw_bottles import Kit, assembler
META = {"id": "lw_cup", "size": [0.12, 0.09, 0.19], "room": "f2_primary_bath"}
GROWN = (("white", "green", 0.190, False), ("$paper", "$lilac", 0.186, False)); KIDS = (("mint", "&coral_plastic", 0.166, False), ("&orange_cloth", "blue", 0.152, True))

def brush(k, c, grip, L, chewed=False):
    """Lies along Y, head at +Y, bristles up. Returns half the thickness of the handle."""
    r = 0.0056; s = L / 0.190; q = 1.18 if L < 0.175 else 1.0; P = [(-0.095, 0.0060, 0.0060), (-0.091, 0.0105, 0.0095), (-0.040, 0.0125, 0.0112), (0.005, 0.0110, 0.0090), (0.035, 0.0060, 0.0056), (0.062, 0.0056, 0.0050), (0.069, 0.0112, 0.0050), (0.090, 0.0122, 0.0050), (0.095, 0.0070, 0.0040)]
    k.loft(c, [[(x, y * s, r + z) for x, z in hl.rounded_rect(w * q, t * q, t * q * 0.45, 1)] for y, w, t in P]); k.box(grip, (0.0062 * q, 0.052 * s, 0.0012), (0, -0.046 * s, r + 0.0056 * q), bev=0.0004, segs=1); y0, z0 = 0.080 * s, r + 0.0022
    if chewed:                                                     # the bristles of Theo's brush have given up and point everywhere
        for i in range(5):
            for j in (-1, 1): x, y = j * 0.0026, y0 + (i - 2) * 0.0046; k.lathe("white" if i % 2 else "mint", [(0.0021, 0.0), (0.0029, 0.0060), (0.0040, 0.0088), (0, 0.0090)], (x, y, z0), (-(i - 2) * 11 + k.r.uniform(-9, 9), j * 24 + k.r.uniform(-9, 9), 0), n=6)
    else: k.box("white", (0.0098, 0.0240 * s, 0.0098), (0, y0, z0 + 0.0049), bev=0.0014, segs=1); k.box(grip, (0.0101, 0.0062, 0.0100), (0, y0 + 0.0084 * s, z0 + 0.0050), bev=0.0010, segs=1)
    return 0.0062 * q

def stand(k, root_seed, items, ri, h, fl, base):
    """Puts the brushes in. ri = clear radius at the rim, rb at the floor the same or smaller, h = height of the rim, fl = floor."""
    for i, (c, g, L, bad) in enumerate(items):
        s = k.child(f"brush_{i}", seed=root_seed + i); t = brush(s, c, g, L, bad); s.done(0.016 if L > 0.175 else 0.013, "plastic", "toothbrush", collider="hull")
        off = 0.0088 * (1 if i % 2 else -1); ch = math.sqrt(ri[1] ** 2 - (abs(off) + t) ** 2); cb = math.sqrt(ri[0] ** 2 - (abs(off) + t) ** 2); b = 0.5; z0 = fl + 0.0010
        for _ in range(12): lo = -cb + t * math.cos(b) + 0.0012; up = ch - t / math.cos(b) - 0.0012; b = math.atan2(up - lo, h - z0 - t * math.sin(b))          # tilt from the vertical
        a = base + math.pi * i + (0.12 if i else 0.0); ea = np.array([math.cos(a), math.sin(a), 0]); eh = np.array([-math.sin(a), math.cos(a), 0]); off *= 1 if i % 2 == 0 else -1          # the second one leans the other way: its own sideways axis is turned with it
        u = math.sin(b) * ea + math.cos(b) * np.array([0, 0, 1.0]); n2 = np.cross(eh, u); rho = math.radians((38, -64)[i % 2]); zz = math.cos(rho) * n2 + math.sin(rho) * eh; xx = np.cross(u, zz)
        foot = lo * ea + off * eh + np.array([0, 0, z0 + t * math.sin(b)]); mid = 0.0005 + 0.0056 * (1.18 if L < 0.175 else 1.0); at = foot + u * (0.095 * L / 0.190) - zz * mid          # origin of the brush: under its middle, the axis of the handle lies `mid` above it
        s.root.matrix_basis = hl.Matrix([[xx[0], u[0], zz[0], at[0]], [xx[1], u[1], zz[1], at[1]], [xx[2], u[2], zz[2], at[2]], [0, 0, 0, 1]])

def lumpy(a1, a2, p):
    """The wall of a pot from the wheel of a beginner."""
    def fn(P): P = P.copy(); a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]; q = 1 + a1 * np.sin(3 * a + p + 30 * z) + a2 * np.sin(2 * a - p) * z / 0.1; P[:, 0] *= q; P[:, 1] *= q; P[:, 2] = z + 0.0016 * np.sin(2 * a + p) * np.clip(z / 0.09, 0, 1) ** 3; return P
    return fn

def mug(k, brushes=GROWN, lean=35.0, **_):
    c = k.child("mug"); R, H, t, fl = 0.0430, 0.0980, 0.0046, 0.0080; rings = [z for i in range(7) for z in (0.0150 + 0.0118 * i, 0.0195 + 0.0118 * i)]; out = [(R - (0.0006 if j % 2 else 0.0), z) for j, z in enumerate(rings)]
    c.lathe("&ellie_clay", [(0, 0.0022), (R - 0.0100, 0.0022), (R - 0.0080, 0.0), (R - 0.0050, 0.0), (R - 0.0016, 0.0050)] + out + [(R - 0.0006, H - 0.0030), (R - t / 2, H), (R - t, H - 0.0030)], n=36, dens=2.0); c.bend(lumpy(0.012, 0.010, 1.1)); c.lathe("&ellie_blue", [(R - t + 0.0001, H - 0.0032), (R - t, 0.030), (R - t - 0.0006, 0.0140), (R - t - 0.0070, fl), (0, fl)], n=36, dens=2.0); c.bend(lumpy(0.012, 0.010, 1.1))
    c.wrap("&ellie", R + 0.0004, H - 0.0110, (0, 0, 0.0080), -90, 270, 36, 6); c.bend(lumpy(0.012, 0.010, 1.1), angle=80)
    c.sweep("&ellie_blue", [(R - 0.0030, 0.0, H - 0.0200), (R + 0.0140, 0.0010, H - 0.0140), (R + 0.0290, 0.0020, H - 0.0300), (R + 0.0280, 0.0020, H - 0.0540), (R + 0.0120, 0.0010, H - 0.0720), (R - 0.0030, 0, H - 0.0740)], hl.rounded_rect(0.0150, 0.0086, 0.0038, 2), up=(0, 1, 0), smooth=3, dens=2.0)
    c.cup(R + 0.0002, H, t + 0.0006, 12, 0.0, fl); c.col((0.0130, 0.0130, 0.0620), (R + 0.0220, 0.001, H - 0.0440)); c.done(0.365, "ceramic", "mug", breakable=True); stand(k, k.seed * 10, brushes, (R - t - 0.0070, R - t - 0.0010), H, fl, math.radians(lean))

def tumbler(k, brushes=KIDS, lean=35.0, cell="&lilac_plastic", **_):
    c = k.child("tumbler"); R0, R1, H, t, fl = 0.0315, 0.0375, 0.0980, 0.0018, 0.0040; f = lambda z: R0 + (R1 - R0) * z / H
    c.lathe(cell, [(0, 0.0016), (R0 - 0.0040, 0.0016), (R0 - 0.0030, 0.0), (R0, 0.0010), (f(0.060), 0.060), (f(0.0605) + 0.0006, 0.0610), (f(0.064) + 0.0006, 0.0640), (f(0.0645), 0.0646), (R1, H - 0.0010), (R1 - t / 2, H), (R1 - t, H - 0.0010), (R0 - t, fl + 0.0010), (R0 - t - 0.0010, fl), (0, fl)], n=36)
    ang = math.degrees(math.atan2(R1 - R0, H)); c.col((R0 * 1.70, R0 * 1.70, fl), (0, 0, fl / 2)); w = 2 * R1 * math.tan(math.pi / 12)
    for i in range(12): a = math.pi / 6 * i; m = f(H / 2) - 0.0013; c.col((0.0026, w, H - 0.0010), (m * math.cos(a), m * math.sin(a), H / 2), (0, ang, 30 * i))
    c.done(0.042, "plastic", "tumbler"); stand(k, k.seed * 10, brushes, (R0 - 0.0036, R1 - 0.0032), H, fl, math.radians(lean))

build = assembler({"mug": mug, "tumbler": tumbler})
