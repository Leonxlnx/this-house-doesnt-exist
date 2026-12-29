"""What lies at a basin and hangs beside a tub. kind:
paste: Mintwell, rolled up from the end, cap off (lies beside it as a loose thing), a bit of paste at the mouth. fox: the tube of the children, squeezed in the middle, cap off and beside it.
goggles: swim goggles, hang by their strap on a hook (hang=True, origin = where the strap rests, front -Y, the wall 5 cm behind) or lie on a counter.
tie: hair tie pushed over the spout of a single lever faucet (bar 36 x 18 mm), hangs there; origin = top of the spout, spout along -Y, drift = how far its lower end swings forward.
letter: foam letter for the tub (ch N O R T H E, colour by n), 62 mm high, 8 mm thick; stuck=True sticks to the wet tiles by itself (origin at its back, upright, front -Y, `hang` near its top), else it lies.
Origin of the tubes: middle of the outline on the counter, mouth to -X."""
import math
import numpy as np
import hl
import st_common as st
from lw_bottles import Kit, assembler
META = {"id": "lw_sink", "size": [0.150, 0.050, 0.020], "room": "f2_primary_bath"}

def label(k, cell, w, h, at, u0, u1, nx, ny, fn):
    """Print that shows only the part u0..u1 of its picture (the rest is rolled up). Looks up before fn."""
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); P = np.stack([(u.ravel() - 0.5) * w + at[0], (v.ravel() - 0.5) * h + at[1], np.zeros(u.size)], 1); F, UV = [], []
    for j in range(ny):
        for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * (nx + 1) + a for a, b in q]); UV += [(u0 + (u1 - u0) * a / nx, b / ny) for a, b in q]
    return k.keep(st.np_mesh("p", fn(P), F, UV, None), cell, "cover", dens=0.0)

def tube(k, cell, pic, mouth, squeeze, roll, share, L, cap, paste):
    """Tube on its back: round at the shoulder, flat at the end. squeeze = (place 0..1, depth, width) of the thumb; roll = radius of the rolled end or 0; share = part of the print that still shows; L = length that is left."""
    x0 = -0.056; hb = lambda t: (0.0165 * np.maximum(1 - t, 0) ** 0.6 + 0.0010) * (1 - squeeze[1] * np.exp(-((t - squeeze[0]) / squeeze[2]) ** 2)); ha = lambda t: 0.0172 + 0.0068 * np.minimum(1, t * 1.15); T = np.array([0, 0.08, 0.18, 0.3, 0.42, 0.54, 0.66, 0.78, 0.9, 1.0]); lift = hb; zc = float(hb(0.0))          # the soft tube lies flat with its whole underside: every section is centred half its thickness above the counter
    k.loft(cell, [[(x0 + L * t, float(ha(t)) * math.cos(q), float(hb(t)) * math.sin(q) + float(lift(t))) for q in [2 * math.pi * j / 16 for j in range(16)]] for t in T], angle=60, dens=0.8)
    def fn(P): P = P.copy(); t = np.clip((P[:, 0] - x0) / L, 0, 1); P[:, 2] = hb(t) * np.sqrt(np.clip(1 - (P[:, 1] / ha(t)) ** 2, 0, 1)) + lift(t) + 0.0004; return P
    w = L * 0.95 - 0.006; label(k, pic, w, 0.0320, (x0 + 0.006 + w / 2, 0, 0), 0.0, share, 16, 6, fn)
    if roll: xe = x0 + L; sp = [(xe + (roll - 0.0011 * a) * math.sin(a), 0.0, roll + 0.0012 - (roll - 0.0011 * a) * math.cos(a)) for a in np.linspace(0, 3.0 * math.pi, 26)]; k.sweep(cell, sp, hl.rounded_rect(0.0014, 0.0470, 0.0005, 1), up=(0, 1, 0), dens=0.8)          # the end, rolled one and a half times round itself
    else: k.box(cell, (0.0090, 0.0482, 0.0012), (x0 + L + 0.0035, 0, float(lift(1.0))), bev=0.0004, segs=1)
    k.lathe(cell, [(0, 0.0), (0.0062, 0.0), (0.0062, 0.0070), (0.0166, 0.0100), (0.0170, 0.0125), (0, 0.0125)], (x0 - 0.0115, 0, zc), axis="x", n=20)
    for i in range(3): k.lathe(cell, [(0.0062, 0.0), (0.0068, 0.0006), (0.0062, 0.0012)], (x0 - 0.0112 + 0.0021 * i, 0, zc), axis="x", n=16)
    b = x0 - 0.0115; k.sphere(paste, 0.0040, (b - 0.0012, 0, zc - 0.0008), 10, (0.9, 1.0, 1.0)); k.sphere(paste, 0.0026, (b - 0.0044, 0.0014, zc - 0.0032), 8, (1.3, 0.9, 0.8))

def cap(k, cell, R, h, at):
    c = k.child("cap", at); c.lathe(cell, [(0, h - 0.0010), (R * 0.72, h - 0.0010), (R * 0.70, 0.0), (R, 0.0), (R * 0.90, h - 0.0008), (R * 0.84, h), (0, h)], n=24)
    for i in range(12): a = math.pi / 6 * i; c.box(cell, (0.0008, 0.0008, h * 0.7), (R * 0.965 * math.cos(a), R * 0.965 * math.sin(a), h * 0.42), (0, 0, 30 * i), bev=0, segs=1)
    c.col((R * 1.9, R * 1.9, h), (0, 0, h / 2), kind="cylinder"); c.done(0.003, "plastic", "cap")

def _tube_done(k, mass): k.middle(); P = np.concatenate([st.get_co(o) for o in k.parts]); lo, hi = P.min(0), P.max(0); k.col((hi[0] - lo[0] - 0.024, 0.036, 0.0120), (0.010, 0, lo[2] + 0.0060)); k.col((0.020, 0.030, hi[2] - lo[2] - 0.002), (lo[0] + 0.026, 0, (hi[2] + lo[2]) / 2 - 0.001)); k.done(mass, "plastic", "toothpaste", uses=False)          # uses: the cap is off and lies beside it, use_screwcap would unscrew the shoulder of the tube

def paste(k, **_):
    p = k.child("tube"); tube(p, "white", "$toothpaste", 0, (0.55, 0.30, 0.20), 0.0085, 0.70, 0.098, False, "&mint_paste"); _tube_done(p, 0.052); cap(k, "white", 0.0140, 0.0200, (-0.062 + 0.012 * (k.seed % 2), 0.050 + 0.004 * (k.seed % 3), 0))

def fox(k, **_):
    p = k.child("tube"); tube(p, "&orange_cloth", "&fox", 0, (0.46, 0.80, 0.13), 0, 1.0, 0.128, False, "&pink_paste"); _tube_done(p, 0.074); cap(k, "&coral_plastic", 0.0130, 0.0180, (-0.040, -0.052 - 0.004 * (k.seed % 3), 0))

def goggles(k, hang=True, cell="&saltblue", **_):
    """Two cups of silicone and tinted lens, 158 mm wide, flat strap."""
    zg = -0.205 if hang else 0.0; yg = 0.018 if hang else 0.0; a = len(k.parts); E = lambda w, h, y, cx, tilt=0.0: [(cx + w / 2 * math.cos(q), y + tilt * math.cos(q), h / 2 * math.sin(q)) for q in [2 * math.pi * i / 20 for i in range(20)]]
    for s in (-1, 1):
        c = s * 0.0360; k.loft(cell, [E(0.0560, 0.0420, 0.0100, c, s * 0.0060), E(0.0580, 0.0440, 0.0040, c, s * 0.0050), E(0.0540, 0.0400, -0.0080, c, s * 0.0030), E(0.0500, 0.0360, -0.0100, c, s * 0.0030), E(0.0470, 0.0330, -0.0070, c, s * 0.0030), E(0.0480, 0.0350, 0.0090, c, s * 0.0050), E(0.0560, 0.0420, 0.0100, c, s * 0.0060)], caps=False, angle=60); k.loft("&swim", [E(0.0475, 0.0335, -0.0072, c, s * 0.0030), E(0.0475, 0.0335, -0.0084, c, s * 0.0030)], angle=40)
        k.box(cell, (0.0110, 0.0040, 0.0140), (s * 0.0680, 0.0070, 0), (0, 0, s * 20), bev=0.0012, segs=1)
    k.tube(cell, [(-0.0100, -0.0030, 0.004), (0, -0.0060, 0.007), (0.0100, -0.0030, 0.004)], 0.0030, 8, smooth=3)
    for o in k.parts[a:]: o.data.transform(hl.Matrix.Translation((0, yg, zg)) @ hl.Matrix.Rotation(math.radians(8 if hang else 90), 4, "X")); o.data.update()
    prof = hl.rounded_rect(0.0110, 0.0018, 0.0008, 1)
    if hang:                                                      # the strap runs over the hook, two strands go down to the cups
        for y, w in ((-0.0010, 0.0), (0.0022, 0.004)): k.sweep(cell, [(-0.0740, yg + 0.006 + y, zg + 0.004), (-0.0660 + w, yg + 0.004 + y, zg + 0.050), (-0.0400 + w, 0.008 + y, -0.070), (-0.0140, 0.002 + y, -0.0060 - w * 0.4), (-0.0050, y, 0.0012 - w * 0.4), (0.0050, y, 0.0012 - w * 0.4), (0.0140, 0.002 + y, -0.0060 - w * 0.4), (0.0440 - w, 0.008 + y, -0.075), (0.0690 - w, yg + 0.004 + y, zg + 0.050), (0.0740, yg + 0.006 + y, zg + 0.004)], prof, up=(0, 1, 0), smooth=3)
        k.col((0.140, 0.026, 0.046), (0, yg - 0.001, zg)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.048, "mat": "rubber", "collider": "compound", "name": "swim goggles", "hang": [0, 0, 0]}); return
    k.sweep(cell, [(-0.0740, 0.004, 0.0010), (-0.0980, 0.030, -0.0060), (-0.0800, 0.070, -0.0064), (-0.0200, 0.086, -0.0064), (0.0300, 0.074, -0.0064), (0.0620, 0.090, -0.0064), (0.0980, 0.050, -0.0060), (0.0740, 0.004, 0.0010)], hl.rounded_rect(0.0018, 0.0100, 0.0008, 1), smooth=4); k.middle(); k.col((0.140, 0.040, 0.0170), (0, -0.030, 0.0060)); k.done(0.048, "rubber", "swim goggles")

def tie(k, cell="&coral_plastic", r=0.0022, L=0.0440, drift=0.004, **_):
    """The top lies flat on the bar and runs round its two corners (radius 6.2 mm) with 0.4 mm of air, below it hangs through."""
    e = r + 0.0004; c = [(0.0118 + (0.0062 + e) * math.sin(a), -0.0062 + (0.0062 + e) * math.cos(a)) for a in np.linspace(0, math.pi / 2, 5)]; half = [(0.0, e)] + c + [(0.0210, -0.0140), (0.0203, -0.0240), (0.0158, -0.0350 * L / 0.044), (0.0080, -0.0420 * L / 0.044)]; P = half + [(0.0, -L)] + [(-x, z) for x, z in half[:0:-1]]
    k.tube(cell, [(x + 0.0022 * math.sin(z * 90) * (z < -0.02), z / L * drift, z) for x, z in P], r, 7, closed=True); k.col((0.0340, 0.0060, 0.0180), (0, -0.8 * drift, -0.8 * L)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.002, "mat": "rubber", "collider": "compound", "name": "hair tie", "hang": [0, 0, round(e, 4)]})

LETTER = {"N": ([(0, 0), (12, 0), (12, 34), (32, 0), (46, 0), (46, 62), (34, 62), (34, 28), (14, 62), (0, 62)], []), "T": ([(17, 0), (31, 0), (31, 49), (48, 49), (48, 62), (0, 62), (0, 49), (17, 49)], []), "H": ([(0, 0), (13, 0), (13, 24), (33, 24), (33, 0), (46, 0), (46, 62), (33, 62), (33, 37), (13, 37), (13, 62), (0, 62)], []), "E": ([(0, 0), (40, 0), (40, 13), (13, 13), (13, 25), (34, 25), (34, 37), (13, 37), (13, 49), (40, 49), (40, 62), (0, 62)], []),
          "O": ([(14, 0), (34, 0), (48, 14), (48, 48), (34, 62), (14, 62), (0, 48), (0, 14)], [[(19, 13), (13, 19), (13, 43), (19, 49), (29, 49), (35, 43), (35, 19), (29, 13)]]), "R": ([(0, 0), (13, 0), (13, 22), (18, 22), (31, 0), (46, 0), (31, 24), (43, 32), (46, 42), (43, 54), (32, 62), (0, 62)], [[(13, 34), (13, 50), (28, 50), (32, 46), (32, 38), (28, 34)]])}
def letter(k, ch="N", n=0, stuck=True, tilt=0.0, **_):
    p, holes = LETTER[ch]; w = max(x for x, _y in p); q = lambda P: [((x - w / 2) * 0.001, (y - 31) * 0.001) for x, y in P]; cell = ("red", "blue", "yellow", "green", "orange", "&lilac_plastic")[n % 6]; T = 0.0080
    k.extrude(cell, q(p), T, (0, 0, 0), (90, 0, 0) if stuck else (0, 0, 0), bev=0.0012, segs=1, holes=[q(h) for h in holes], dens=0.09)          # rot 90 about X: the drawing stands up, its thickness goes from y 0 to -T
    if stuck: k.col((w * 0.00096, T, 0.0600), (0, -T / 2, 0)); k.join(rest=None); k.ctx.hs(k.root, {"prop": True, "mass": 0.003, "mat": "rubber", "collider": "compound", "name": "foam letter", "hang": [round(-0.022 * math.sin(math.radians(tilt)), 5), -T / 2, round(0.022 * math.cos(math.radians(tilt)), 5)]}); return        # tilt = the roll it stands at: the point where it sticks is right above its middle
    k.col((w * 0.00096, 0.0600, T), (0, 0, T / 2)); k.done(0.003, "rubber", "foam letter")

build = assembler({"paste": paste, "fox": fox, "goggles": goggles, "tie": tie, "letter": letter})
