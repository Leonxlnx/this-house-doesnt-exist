"""Things to remember with. kind: album (n 0 red, Brookhaven 1996 to 2001; 1 green, Nora's first year; 2 tan without a label), photo (one print, n 0..5, 127 x 89 mm, a little curled), envelope (from the one hour lab, prints look out). Origin: base, middle; front -Y (the spine of an album is on its left, -X)."""
import math
import numpy as np
from hall_kit import Matrix, assembler
META = {"id": "hall_album", "size": [0.30, 0.29, 0.05], "room": "f1_foyer"}
SIZE = {0: (0.300, 0.286, 0.052), 1: (0.292, 0.300, 0.040), 2: (0.268, 0.240, 0.034)}
PHOTO = (0.127, 0.0889)

def album(k, n=0, **_):
    """Padded covers that stand 5 mm out over the pages, a round spine, thick pages with prints: they do not close flat, a page and one photo look out."""
    n %= 3; w, d, h = SIZE[n]; c = ("%book_red", "%book_green", "%book_tan")[n]; r = k.r; t = 0.0052; gape = 0.0035
    k.box(c, (w, d, t), (0, 0, t / 2), bev=0.0020, segs=2); k.box(c, (w, d, t), (0.0010, 0, h - t / 2 - gape / 2), (0, -math.degrees(gape / w), 0), bev=0.0020, segs=2); k.cyl(c, h * 0.485, d, (-w / 2 + 0.0035, 0, h / 2 - 0.0008), axis="y", n=16, bev=0.0015, origin="center")
    m = 7; z = t; q = (h - 2 * t - gape) / m
    for i in range(m): k.box("%page" if i % 3 else "%ribbon_white", (w - 0.016 - 0.003 * (i % 2), d - 0.012 - 0.002 * (i % 3), q * 0.90), (0.0030 + r.uniform(-0.001, 0.0015), r.uniform(-0.0015, 0.0015), z + q / 2), (0, 0, r.uniform(-0.6, 0.6)), bev=0.0005, segs=1); z += q
    k.picture("%photo_e", *PHOTO, (w / 2 - 0.050, -d / 2 + 0.030, t + q * 4.02), (-90, 0, 84)); k.box("$paper", (PHOTO[0], PHOTO[1], 0.0003), (w / 2 - 0.050, -d / 2 + 0.030, t + q * 4.02 - 0.0003), (0, 0, 84), bev=0, segs=1)
    top = lambda x: h - gape / 2 + (x / w) * gape + 0.0004          # the upper cover rises to the open side
    if n < 2: k.picture("%album_a" if n == 0 else "%album_b", 0.090, 0.036, (0.030, 0.052, top(0.030) + 0.0003), (-90, -math.degrees(gape / w), 1.5))
    for y in (-d / 2 + 0.012, d / 2 - 0.012): k.box("$gold", (w * 0.86, 0.0012, 0.0004), (0.012, y, top(0.012)), (0, -math.degrees(gape / w), 0), bev=0, segs=1)
    k.col((w, d, h - 0.002), (0, 0, h / 2 - 0.001)); k.done((1.55, 1.20, 0.80)[n], "cardboard", "photo album", friction=0.7)

def _print(k, n, at, yaw, curl=0.004):
    w, d = PHOTO; c = "%photo_" + "abcdef"[n % 6]; a, b = np.linspace(-1, 1, 5), np.linspace(-1, 1, 3); q = len(k.parts); k.grid(c, [[(u * w / 2, v * d / 2, 0.0004 + curl * u ** 4 + curl * 0.3 * v * v) for u in a] for v in b], 0.0003, "cover", dens=1.0, back="$paper")
    k.turn(Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z"), q)

def photo(k, n=0, **_): _print(k, n, (0, 0, 0), 0, (0.004, 0.007, 0.002)[n % 3]); k.col((PHOTO[0] * 0.98, PHOTO[1] * 0.98, 0.0020), (0, 0, 0.0010)); k.done(0.003, "paper", "photo", friction=0.6)

def envelope(k, n=0, **_):
    """170 x 120 mm paper wallet, a finger thick, three prints half pulled out of the open side (+X)."""
    w, d = 0.170, 0.1196; h = 0.011; r = k.r; k.soft("yellow", (w, d, h), (0, 0, h / 2), r=0.004, step=0.09, segs=1, dens=0.5); k.picture("%photo_env", w - 0.004, d - 0.004, (0, 0, h + 0.0003), (-90, 0, 0)); k.grid("yellow", [[(w / 2 - 0.004 + 0.034 * v, y, h * 0.5 + 0.010 * v * (1 - 0.3 * v)) for y in (-d / 2 + 0.003, 0, d / 2 - 0.003)] for v in (0, 0.5, 1)], 0.0005, dens=0)
    for i, (e, a) in enumerate(((0.060, 1.5), (0.045, -3.0), (0.052, 5.0))): _print(k, (n + i) % 6, (e, r.uniform(-0.008, 0.008), 0.0030 + 0.0012 * i), a, 0.0008)
    k.col((w, d, h), (0, 0, h / 2)); k.done(0.085, "paper", "photo envelope", friction=0.6)

build = assembler({"album": album, "photo": photo, "envelope": envelope})
TRY = [{"kind": "album"}, {"kind": "album", "n": 1}, {"kind": "album", "n": 2}, {"kind": "photo", "n": 1}, {"kind": "envelope"}]
