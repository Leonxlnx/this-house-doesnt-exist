"""Paper, tape and stickers of the loft and of Theo's room (words: cook/FAMILY.md). Drawn size, picture up, top of the page = +Y, origin under the middle, 0.5 mm above the support.
kind: votes (film for tonight: N I, T IIIII, "ONE vote each!!"), score (501 between Mark and Jess, seven visits each, 162 against 177), jmove (sticky note at the chess board), tomorrow (sticky note from Jess on the clothes), agenda (MEETING of the plush animals), chords (Mark's unfinished song), slip (library, due the 29th), ticket (Theo sells seats for the loft),
sticker (n = dino, rocket, river, star; fixed: origin ON a surface, front -Y), strip (cell = beatmom, meteor, jarlabel, cables; fixed, the same), road (grey tape with a chalk line along pts = [(x, y), ...] on the floor, fixed).
wall=True (score, chords, votes): it hangs from two strips of tape, origin = middle of the upper edge ON the wall, front -Y; a hand takes it off."""
import math
import numpy as np
import hl
from lk_kit import Kit, LIFT, Matrix, Vector, assembler, mm, np_mesh
META = {"id": "lk_paper", "size": [0.108, 0.165, 0.004], "room": "f3_loft"}
#        back,          curl,  corner, fold,               name,                    kg per m2
SHEET = {"votes": ("#white", 0.006, 2, ("y", 0.49, 0.0024), "votes for the movie", 0.08), "score": ("#white", 0.009, 1, ("y", 0.50, 0.0022), "dart scores", 0.08), "jmove": ("#back_yellow", 0.011, 0, None, "note: J to move", 0.08), "tomorrow": ("#back_pink", 0.013, 1, None, "note for tomorrow", 0.08),
         "agenda": ("#white", 0.008, 3, ("x", 0.50, 0.0030), "MEETING", 0.09), "chords": ("#white", 0.007, 1, ("y", 0.50, 0.0026), "a song, not finished", 0.08), "slip": ("#white", 0.012, 2, ("y", 0.50, 0.0020), "library slip", 0.06), "ticket": ("#back_orange", 0.003, 2, None, "ticket for the loft", 0.16)}

def sheet(k, kind, wall=False, **_):
    back, curl, corner, fold, name, g = SHEET[kind]; w, h = mm(kind)
    if wall: return _wall(k, kind, back, name, g, w, h)
    k.paper("#" + kind, back, curl=curl * k.r.uniform(0.7, 1.2), corner=corner, fold=fold, nx=6 if w < 0.08 else 8, ny=4 if h < 0.05 else 10); k.slim(w * 0.96, h * 0.96, 0.002); k.done(round(max(0.0008, w * h * g), 4), "paper", name, com=(0, 0, 0.0008))

def _wall(k, kind, back, name, g, w, h):
    """The lower edge stands off the wall a little; two strips of masking tape over the upper corners."""
    r = k.r; nx, ny = 6, 9; u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(0, 1, ny + 1)); low = np.clip((0.55 - v) / 0.55, 0, 1); Y = 0.0011 + 0.0022 * np.sin(v * math.pi) + (0.006 + 0.006 * r.random()) * low ** 2.2 * (0.8 + 0.4 * u); k.grid("#" + kind, np.stack([u * w, -Y, (v - 1) * h], 2), 0.00024, "cover", dens=0.1, back=back)
    for s in (-1, 1): k.picture("%tape_mask", 0.042, 0.019, (s * (w / 2 - 0.003), -0.0021, -0.005), (0, s * r.uniform(30, 52), 0))
    k.col((w - 0.004, 0.0012, h - 0.004), (0, -0.0010, -h / 2)); k.join(rest=None)
    k.ctx.hs(k.root, {"prop": True, "mass": round(w * h * g + 0.0004, 4), "mat": "paper", "collider": "compound", "name": name, "behavior": ["gadget_stuck", "use_target"], "hang": [0, 0, 0], "grip": {"rot": [-14, 0, 0], "dist": 0.36, "right": 0.03, "up": round(0.5 * h - 0.10, 3), "upright": True}})

def sticker(k, n="dino", w=0.044, **_):
    """Die cut sticker, one corner no longer holds."""
    def fn(P): u, v = P[:, 0] / w + 0.5, P[:, 2] / w + 0.5; q = np.clip(u + v - 1.72, 0, 1); return np.stack([P[:, 0], P[:, 1] - 0.012 * q ** 1.6, P[:, 2]], 1)
    k.picture("#st_" + n, w, w, (0, -0.00035, 0), (0, 0, 0), 6, 6, fn); k.fixed()

def strip(k, cell="beatmom", w=None, **_): k.tape("#" + cell, (0, -0.00015, 0), w=w); k.fixed()

def road(k, pts=((0, 0), (0, -0.84)), width=0.046, **_):
    """Strips of tape, each laid over the end of the last one, pressed down by a hand: 0.6 mm above the floor. The picture is 420 x 46 mm and starts again on every strip, at another place of its line."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        A, B = Vector((*a, 0)), Vector((*b, 0)); d = B - A; L = d.length; d.normalize(); s = Vector((-d.y, d.x, 0)); A = A - d * width * 0.28; L += width * 0.56; m = max(1, math.ceil(L / 0.42)); z = 0.0006 + 0.00025 * i
        for j in range(m):                             # one picture per 42 cm, squeezed by a few per cent so that it always ends at the end of a strip
            p, q = A + d * (L * j / m), A + d * (L * (j + 1) / m); n = 4; V, F, UV = [], [], []; f = min(1.0, (L / m) / 0.42)
            for e in range(n + 1): c = p.lerp(q, e / n) + Vector((0, 0, z + 0.0003 * abs(math.sin(e * 2.1 + i + j)))); V += [tuple(c - s * width / 2), tuple(c + s * width / 2)]
            for e in range(n): F.append((2 * e, 2 * e + 2, 2 * e + 3, 2 * e + 1)); UV += [(e / n * f, 0), ((e + 1) / n * f, 0), ((e + 1) / n * f, 1), (e / n * f, 1)]
            k.keep(np_mesh("p", V, F, UV, None, angle=60), "#road", "cover", dens=0.0)
    k.fixed()

_of = lambda n: lambda k, **p: sheet(k, n, **p)
build = assembler({"votes": _of("votes"), "score": _of("score"), "jmove": _of("jmove"), "tomorrow": _of("tomorrow"), "agenda": _of("agenda"), "chords": _of("chords"), "slip": _of("slip"), "ticket": _of("ticket"), "sticker": sticker, "strip": strip, "road": road})
