"""Linen as a family folds it: nothing square, no two alike. kind:
towel (tone white purple green grey sand; n), sheets (n 0..4: flat sheet over the fitted one, two pillowcases on top), fitted (the fitted sheet nobody can fold, a soft lump), quilt (Carol's mother's, with her note pinned on),
flannel (winter sheets), beach (rolled beach towel), mat (bath mat), cloth (washcloth, folded in four), case (one pillowcase whose set is somewhere else), pillow (an old one without a case). The round fold looks to -Y. size(kind, n) -> w, d, h: put the next thing at z + h + 0.0006."""
import math
import hl
from hall_kit import assembler
META = {"id": "hall_linen", "size": [0.25, 0.32, 0.052], "room": "f2_hall"}
# bath towel 27 x 52 in, 500 g/m2, folded in three and twice over: 25 x 32 x 5 cm. Queen set, percale: 30 x 31 x 10. Quilt 60 x 80 in: 56 x 28 x 13
SIZE = {"towel": (0.250, 0.318, 0.052), "sheets": (0.296, 0.310, 0.098), "fitted": (0.310, 0.270, 0.105), "quilt": (0.560, 0.285, 0.132), "flannel": (0.290, 0.310, 0.084), "beach": (0.360, 0.116, 0.112), "mat": (0.255, 0.300, 0.044), "cloth": (0.150, 0.160, 0.017), "case": (0.182, 0.300, 0.015), "pillow": (0.640, 0.400, 0.140)}
SETS = ("%perc_white", "%perc_stripe", "%perc_sage", "%perc_floral", "%perc_star")

def size(kind, n=0):
    """Outer size of number n: every one is a little wider, deeper, thicker than the last."""
    w, d, h = SIZE[kind]; f = 1 if kind in ("towel", "sheets", "flannel", "mat", "cloth", "case") else 0; return (w + f * 0.004 * ((n * 7) % 5 - 2), d + f * 0.004 * ((n * 3) % 5 - 2), round(h * (1 + f * 0.055 * ((n * 4) % 5 - 2)), 5))

def _box(k, w, d, h, mass, name, com=None): k.col((w * 0.97, d * 0.97, h * 0.996), (0, 0, h * 0.498)); k.done(mass, "fabric", name, com=com, friction=1.0)

def towel(k, tone="white", n=0, **_):
    w, d, h = size("towel", n); k.fold("%terry_" + tone, w, d, h, 2, soft=1.0 + 0.15 * (n % 3), ragged=0.016)
    _box(k, w, d, h, 0.55, "bath towel")

def mat(k, tone="sand", n=0, **_): w, d, h = size("mat", n); k.fold("%terry_" + tone, w, d, h, 1, soft=0.8, ragged=0.010); _box(k, w, d, h, 0.60, "bath mat")

def sheets(k, n=0, **_):
    """From below: the fitted sheet, folded as well as it goes, the flat one, two pillowcases a little askew."""
    c = SETS[n % 5]; w, d, h = size("sheets", n); a, b = h * 0.46, h * 0.32; e = h - a - b
    k.fold(c, w * 0.985, d * 0.97, a, 2, (0.002, 0.004, 0), k.r.uniform(-1.5, 1.5), soft=1.9, ragged=0.022); k.fold(c, w, d, b, 3, (0, 0, a - 0.002), k.r.uniform(-1.2, 1.2), soft=0.7, ragged=0.008)
    k.fold(c, w * 0.74, d * 0.92, e + 0.002, 2, (0.014 * (1 if n % 2 else -1), -0.006, a + b - 0.003), k.r.uniform(-4, 4), soft=0.8, ragged=0.010)
    if n % 5 == 2: k.stick("%label_moss", (-w * 0.26, -d / 2 - 0.0016, a + b * 0.5), (0, 2, 0), w=0.036)          # woven label in the fold
    _box(k, w, d, h, 1.35, "sheet set")

def cloth(k, tone="white", n=0, **_): w, d, h = size("cloth", n); k.fold("%terry_" + tone, w, d, h, 2, soft=1.3, ragged=0.010, arc=5, nx=3); _box(k, w, d, h, 0.060, "washcloth")
def case(k, n=0, **_): w, d, h = size("case", n); k.fold(SETS[n % 5], w, d, h, 2, soft=1.0, ragged=0.012, arc=5, nx=4); _box(k, w, d, h, 0.130, "pillowcase")

def flannel(k, n=0, **_):
    w, d, h = size("flannel", n); a = h * 0.60; k.fold("%flannel", w, d, a, 2, soft=1.5, ragged=0.018); k.fold("%flannel", w * 0.95, d * 0.95, h - a + 0.002, 2, (0.004, 0.002, a - 0.002), 2.0, soft=1.1); _box(k, w, d, h, 1.60, "flannel sheets")

def fitted(k, n=0, **_):
    """Rolled up in despair: a lump with folds, one elastic corner lies over it."""
    c = SETS[n % 5]; w, d, h = SIZE["fitted"]; k.crumple(c, (w * 0.94, d * 0.94, h * 0.86), (0, 0, h * 0.47), (0, 0, 6), amp=0.15, step=0.022, f=13, seed=n, flat=1.0, dens=0.16, r=0.46)
    q = []                                             # the corner: a tongue of cloth over the top, its hem gathered
    for j in range(6):
        v = j / 5; row = []
        for i in range(9): u = i / 8 * 2 - 1; ww = 0.075 * (1 - 0.35 * v) + 0.01; row.append((0.03 + u * ww + 0.02 * v, -d * 0.44 + 0.20 * v, h * (0.60 + 0.42 * math.sin(math.pi * min(1, v * 0.62 + 0.08))) + 0.004 * math.sin(u * 13 + 5 * v) * v))
        q.append(row)
    k.grid(c, q, 0.0014, dens=0.05); k.col((w * 0.84, d * 0.84, h * 0.80), (0, 0, h * 0.40)); k.done(0.62, "fabric", "fitted sheet", friction=1.0)

def quilt(k, **_):
    """Two layers round each other, the padding stands out between the stitches (normal map), a note with a safety pin."""
    w, d, h = SIZE["quilt"]; k.fold("%quilt", w, d, h, 2, soft=1.5, ragged=0.030, arc=8); h = k.top_at(-0.12, -0.05, 0.07); k.lay("%quilt_note", (-0.120, -0.050, h + 0.0003), 7, w=0.100)
    k.tube("steel", [(-0.148, -0.030, h + 0.0012), (-0.120, -0.0275, h + 0.0016)], 0.0006, 4); k.tube("steel", [(-0.148, -0.034, h + 0.0012), (-0.120, -0.0315, h + 0.0016)], 0.0006, 4); k.sphere("steel", 0.0030, (-0.1190, -0.0295, h + 0.0016), 8, (1.2, 1, 0.5)); _box(k, w, d, h, 2.10, "quilt")

def beach(k, n=0, **_):
    """Rolled up, still from last summer: a drum lying along X, the spiral shows at the ends."""
    w, d, h = SIZE["beach"]; c = ("$towel_stripe", "%terry_sand", "%perc_stripe")[n % 3]; r = h / 2; S = []
    for i in range(9): u = i / 8 * 2 - 1; q = r * (1 - 0.07 * abs(u) ** 6); S.append([(u * w / 2 + 0.003 * math.sin(3 * a + n), q * math.cos(a) * d / h, r + q * math.sin(a) * (1 if math.sin(a) > -0.9 else 0.985)) for a in [2 * math.pi * j / 16 for j in range(16)]])
    k.loft(c, S, angle=66, dens=0.22); k.fold(c, w * 0.97, 0.060, 0.012, 1, (0.004, -0.012, h - 0.0095), 2, soft=0.5)
    for s in (-1, 1): k.tube(c, [(s * (w / 2 + 0.0006), (r - 0.010 - 0.0030 * j / 2) * math.cos(j * 0.8) * d / h, r + (r - 0.010 - 0.0030 * j / 2) * math.sin(j * 0.8)) for j in range(26)], 0.0026, 4, dens=0)
    k.done(0.48, "fabric", "beach towel", collider="hull", friction=1.0)

def pillow(k, **_):
    w, d, h = SIZE["pillow"]; k.keep(hl.cushion("p", (w, d, h), (0, 0, h / 2), None, None, 0.42, 0.003, 14, 0.007, k.seed), "%perc_stripe", scale=0.8, dens=0.05); k.col((w * 0.80, d * 0.74, h * 0.80), (0, 0, h * 0.46)); k.done(0.90, "fabric", "old pillow", friction=1.0)

build = assembler({"towel": towel, "sheets": sheets, "fitted": fitted, "quilt": quilt, "flannel": flannel, "beach": beach, "mat": mat, "cloth": cloth, "case": case, "pillow": pillow})
TRY = [{"kind": "towel", "tone": "white"}, {"kind": "towel", "tone": "purple", "n": 3}, {"kind": "sheets", "n": 1}, {"kind": "sheets", "n": 3}, {"kind": "fitted", "n": 4}, {"kind": "quilt"}, {"kind": "flannel"}, {"kind": "beach", "n": 1}, {"kind": "mat"}, {"kind": "cloth", "tone": "purple", "n": 1}, {"kind": "case", "n": 3}, {"kind": "pillow"}]          # for measure.py
