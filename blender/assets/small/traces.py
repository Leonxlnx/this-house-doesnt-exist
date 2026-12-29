"""Traces of life on the house: thin marks 0.3 mm above a surface (pencil, scuffs, tape rests, dents, stickers, cobweb) and tiny solid bits (cable with clips, nail, plugs, fly, wax).
One instance carries a whole list of marks of one room, so a room costs one node and one draw call per material. Layout parts collect the list with the class Sheet below and call
place(). Everything is drawn from assets-src/generated/d_traces/marks.png, the real sizes stand in marks.json next to it.
kind: room (marks and bits from the list), felt (a lost felt pad, loose), loose (one other small thing one can pick up, bit = plug or clip), sheet (every cell side by side on the floor, to look at), demo (a wall with some of it)."""
import json, math, os, sys
import numpy as np
import hl
if f"{hl.ROOT}/blender/assets/living" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/living")
from living_common import noise, np_mesh
META = {"id": "traces", "size": [1.90, 1.16, 0.001], "room": "f1_foyer"}
GEN = f"{hl.ROOT}/assets-src/generated/d_traces"
LIFT = 0.0003                        # height of a mark over its surface
BASE, SHOE, CASE = 0.015, 0.019, 0.018   # face of the baseboard, height of its shoe moulding, face of a door casing (blender/shell/common_shell.py, openings.py)
GLOSS = {"tape_a", "tape_b", "tape_c", "masking", "ring", "glitter", "star_l", "star_m", "star_gold", "st_dino", "st_ball", "st_fruit", "st_tooth", "run", "polish"}
THREAD = {"web", "thread", "lint", "wing"}
RECT = {"f1_study": (0.10, 4.54, 0.10, 4.74), "f1_foyer": (4.66, 9.34, 0.10, 4.74), "f1_kitchen": (0.10, 5.80, 4.86, 11.70), "f1_dining": (5.80, 9.60, 4.86, 11.70), "f1_living": (9.60, 15.90, 4.86, 11.70),
        "f1_mudhall": (9.46, 15.90, 2.66, 4.74), "f1_powder": (9.46, 11.54, 0.10, 2.54), "f1_laundry": (11.66, 15.90, 0.10, 2.54), "garage": (16.10, 22.90, 1.30, 8.30), "f2_hall": (4.66, 15.90, 4.86, 6.34),
        "f2_primary": (0.10, 5.54, 6.46, 11.70), "f2_primary_bath": (0.10, 4.54, 3.26, 6.34), "f2_closet": (0.10, 4.54, 0.10, 3.14), "f2_hallbath": (5.66, 8.34, 6.46, 11.70), "f2_kid": (8.46, 12.14, 6.46, 11.70),
        "f2_guest": (12.26, 15.90, 6.46, 11.70), "f2_office": (9.46, 15.90, 0.10, 4.74), "f3_loft": (0.10, 12.94, 2.06, 9.74)}           # finished wall faces, as in blender/shell/interior.py
FLOOR = {"f1": 0.0, "f2": 3.40, "f3": 6.49, "ga": -0.40}
CEIL = {"f1": 3.05, "f2": 6.14, "f3": 9.09, "ga": 2.75}          # world height of the ceilings; in the loft only between y 3.65 and 8.15, in the foyer only below the upper hall
FACES = {"W": (1, 0, 0), "E": (-1, 0, 0), "S": (0, 1, 0), "N": (0, -1, 0)}       # the wall on this side of the room looks this way
_cells = {}

def cells():
    if not _cells: _cells.update(json.load(open(f"{GEN}/marks.json", encoding="utf-8"))["cells"])
    return _cells

def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)

def frame(n, up=None, roll=0.0):
    """Right, up and out of a surface as seen by somebody who looks at it. roll in degrees, counterclockwise. up: default z on a wall, y on a floor."""
    n = unit(n); up = np.asarray(up if up is not None else ((0, 0, 1) if abs(n[2]) < 0.9 else (0, 1, 0)), float); u = unit(up - n * np.dot(up, n)); r = np.cross(u, n); a = math.radians(roll); c, s = math.cos(a), math.sin(a)
    return r * c + u * s, u * c - r * s, n

# ------------------------------------------------------------------ collecting, used by the layout parts (all numbers in world metres)
class Sheet:
    """Marks and bits of one room. at = a free point on the floor of the room, the instance stands there."""
    def __init__(self, room, at): self.room, self.at, self.marks, self.bits = room, np.array(at, float), [], []; self.x0, self.x1, self.y0, self.y1 = RECT[room]; self.z = FLOOR[room[:2]]; self.c = CEIL[room[:2]]
    def _loc(self, P): return [round(float(v), 5) for p in P for v in (np.asarray(p, float) - self.at)]
    # -- marks
    def grid(self, cell, nu, nv, pts, flip=False):
        """Mark over nu x nv points: from left to right, then from the lower to the upper border of the picture; the lift is already in the points."""
        assert cell in cells() and len(pts) == nu * nv, cell; self.marks.append([cell, nu, nv, self._loc(pts), 1 if flip else 0]); return self
    def face(self, cell, p, n, roll=0.0, s=1.0, flip=False, up=None, w=None, h=None, lift=LIFT):
        """Flat mark, middle at p on a surface with the normal n. Size = the real one times s, or w and h in metres."""
        r, u, n = frame(n, up, roll); mm = cells()[cell]["mm"]; a, b = (w or mm[0] * s / 1000) / 2, (h or mm[1] * s / 1000) / 2; p = np.asarray(p, float) + n * lift
        return self.grid(cell, 2, 2, [p - r * a - u * b, p + r * a - u * b, p - r * a + u * b, p + r * a + u * b], flip)
    def spot(self, side, u, z, out=0.0):
        """Point on a wall of the room: u = the world x (walls S, N) or y (walls W, E), z above the floor of the room, out = distance from the wall."""
        n = FACES[side]; k = {"W": (self.x0, u), "E": (self.x1, u), "S": (u, self.y0), "N": (u, self.y1)}[side]; return np.array([k[0] + n[0] * out, k[1] + n[1] * out, self.z + z])
    def wall(self, cell, side, u, z, roll=0.0, s=1.0, out=0.0, **k): return self.face(cell, self.spot(side, u, z, out), FACES[side], roll, s, **k)
    def base(self, cell, side, u, z=0.062, roll=0.0, s=1.0, **k): """On the flat part of the baseboard (0.019 to 0.103 above the floor)."""; return self.wall(cell, side, u, z, roll, s, BASE, **k)
    def case(self, cell, side, u, z, roll=0.0, s=1.0, **k): """On a door casing: flat from 5 to 94 mm beside the opening."""; return self.wall(cell, side, u, z, roll, s, CASE, **k)
    def floor(self, cell, x, y, roll=0.0, s=1.0, z=0.0, **k): return self.face(cell, (x, y, self.z + z), (0, 0, 1), roll, s, **k)
    def ceil(self, cell, x, y, roll=0.0, s=1.0, **k): """On the ceiling, seen from below with north at the top (east is then on the left)."""; return self.face(cell, (x, y, self.c), (0, 0, -1), roll, s, **k)
    def caulk(self, side, u, s=1.0, flip=False):
        """Hair crack between wall and baseboard. The crack wanders 1.8 mm up and down around the middle of its picture, the top of the baseboard is at 0.1400."""
        return self.wall("caulk", side, u, 0.1424, s=s, flip=flip)
    def rug(self, cell, x, y, at, thick, roll=0.0, s=1.0, turn=0):
        """Dent in the pile: follows the waves of the rug of living/rug.py (seed 0) that lies at `at` with the rotation turn."""
        r, u, _n = frame((0, 0, 1), None, roll); mm = cells()[cell]["mm"]; a, b = mm[0] * s / 2000, mm[1] * s / 2000; c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn)); P = np.array([np.array([x, y, self.z]) + r * a * i + u * b * j for j in (-1, -1 / 3, 1 / 3, 1) for i in (-1, -1 / 3, 1 / 3, 1)])
        q = P - np.array([at[0], at[1], self.z]); L = np.stack([q[:, 0] * c + q[:, 1] * d, -q[:, 0] * d + q[:, 1] * c, q[:, 2] * 0], 1); P[:, 2] += thick - 0.0012 + noise(L, 1.6, 5) * 0.0011 + noise(L, 6, 6) * 0.0005 + 0.0008; return self.grid(cell, 4, 4, list(P))
    def rail(self, cell, p, d, half=0.28, flip=False):
        """Worn place on the oak hand rail: p = centre line of the rail, d = direction of the rail (up the stairs). Wraps over the top of the profile."""
        d = unit(d); up = unit(np.array([0, 0, 1.0]) - d * d[2]); v = np.cross(up, d); prof = [(-0.0290, 0.0095), (-0.0255, 0.0175), (-0.0195, 0.0245), (-0.0110, 0.0292), (0, 0.0310), (0.0110, 0.0292), (0.0195, 0.0245), (0.0255, 0.0175), (0.0290, 0.0095)]; p = np.asarray(p, float)
        return self.grid(cell, 2, 9, [p + d * i * half + v * (a * (1 + LIFT / 0.029)) + up * (h + LIFT) for a, h in prof for i in (-1, 1)], flip)
    def height(self, cell, side_y, inches, x=9.902):
        """Growth mark on the west jamb of the opening between living room and mudhall (x 9.902, looks east). The pencil line is 2 mm above the lower border of the picture."""
        return self.face(cell, (x, side_y, inches * 0.0254 + cells()[cell]["mm"][1] / 2000 - 0.002), (1, 0, 0))
    def web(self, corner, along, down, size=0.26, sag=0.02, cell="web"):
        """Cobweb in a corner of the room: starts at the corner and spans between the directions along and down (both lean away from it)."""
        a, b = unit(along), unit(down); c = np.asarray(corner, float); return self.grid(cell, 3, 3, [c + a * size * i / 2 + b * size * (2 - j) / 2 - np.array([0, 0, sag if i == 1 and j == 1 else 0]) for j in range(3) for i in range(3)])
    def strand(self, p, q, sag=0.015, w=0.005):
        """One spider thread from p to q, hanging a little."""
        p, q = np.asarray(p, float), np.asarray(q, float); m = [p + (q - p) * t - np.array([0, 0, 4 * sag * t * (1 - t)]) for t in (0, 0.25, 0.5, 0.75, 1)]; return self.grid("thread", 5, 2, [x + np.array([0, 0, k * w / 2]) for k in (-1, 1) for x in m])
    # -- solid bits
    def bit(self, kind, p=(0, 0, 0), n=(0, 0, 1), roll=0.0, up=None, **k):
        r, u, n = frame(n, up, roll); self.bits.append({"kind": kind, "at": self._loc([p]), "R": [round(float(v), 6) for v in (*r, *u, *n)], **k}); return self
    def on_wall(self, kind, side, u, z, out=0.0, roll=0.0, **k): return self.bit(kind, self.spot(side, u, z, out), FACES[side], roll, **k)
    def cable(self, pts, r=0.0021, cell="sw_painted", clips=(), side=None, clip="sw_white"):
        """Fixed cable along world points. clips = places u on the wall `side` where a nail clip holds it; the cable has to run level there."""
        self.bits.append({"kind": "cable", "pts": self._loc(pts), "r": r, "cell": cell})
        for u in clips:
            k = 1 if side in "WE" else 0; a, b = next((a, b) for a, b in zip(pts, pts[1:]) if min(a[k], b[k]) - 1e-6 <= u <= max(a[k], b[k]) + 1e-6 and abs(a[k] - b[k]) > 1e-6); t = (u - a[k]) / (b[k] - a[k]); self.on_wall("clip", side, u, a[2] + (b[2] - a[2]) * t - self.z, r=r, cell=clip)
        return self
    def plug(self, side, u, z=0.40, low=False, **k):
        """Child safety plug in one of the two receptacles of a wall plate that stands at z."""
        return self.on_wall("safety", side, u, z + (-0.0178 if low else 0.0178), 0.0058, **k)
    def place(self, ctx, id=None): return ctx.place("small/traces", at=tuple(float(v) for v in self.at), id=id or f"traces_{self.room}", params={"kind": "room", "marks": self.marks, "bits": self.bits})

# ------------------------------------------------------------------ geometry
class Soup:
    """Vertices, faces and UVs per material. Local axes of a bit: x to the right, y up, z out of the surface."""
    def __init__(self): self.m = {}
    def add(self, mat, V, F, UV):
        s = self.m.setdefault(mat, ([], [], [])); b = len(s[0]); s[0].extend(np.asarray(V, float)); s[1].extend([[i + b for i in f] for f in F]); s[2].extend(UV)
    def mark(self, cell, nu, nv, P, flip=0):
        c = cells()[cell]; S = 2048.0; mat = "dtr_gloss" if cell in GLOSS else "dtr_thread" if cell in THREAD else "dtr_marks"; F, UV = [], []; P = np.asarray(P, float).reshape(-1, 3)
        uv = lambda i, j: ((c["x"] + (1 - i / (nu - 1) if flip else i / (nu - 1)) * c["w"]) / S, 1 - (c["y"] + (1 - j / (nv - 1)) * c["h"]) / S)
        for j in range(nv - 1):
            for i in range(nu - 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append([b * nu + a for a, b in q]); UV += [uv(a, b) for a, b in q]
        self.add(mat, P, F, UV)
    def loft(self, cell, rings, M, caps=(True, True), o=None):
        """Skin over rings of the same number of points, each counterclockwise as seen from the end of the way. M = 3x3 rows (right, up, out) and o = place."""
        c = cells()[cell]; S = 2048.0; R = [np.asarray(r, float) for r in rings]; n, m = len(R[0]), len(R); V = np.concatenate(R) @ M + (0 if o is None else o); F, UV = [], []
        uv = lambda a, b: ((c["x"] + (0.15 + 0.7 * a) * c["w"]) / S, 1 - (c["y"] + (0.15 + 0.7 * b) * c["h"]) / S)
        for i in range(m - 1):
            for j in range(n): k = (j + 1) % n; F.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j]); UV += [uv(j / n, i / m), uv((j + 1) / n, i / m), uv((j + 1) / n, (i + 1) / m), uv(j / n, (i + 1) / m)]
        disc = [uv(0.5 + 0.5 * math.cos(2 * math.pi * j / n), 0.5 + 0.5 * math.sin(2 * math.pi * j / n)) for j in range(n)]
        if caps[0]: F.append(list(range(n))[::-1]); UV += disc[::-1]
        if caps[1]: F.append([(m - 1) * n + j for j in range(n)]); UV += disc
        self.add("dtr_bits", V, F, UV)
    def meshes(self, ctx, root):
        for k, (V, F, UV) in self.m.items(): np_mesh(k.replace("dtr_", "traces_"), np.array(V), F, UV, ctx.mat(k), root, angle=40)

I3 = np.eye(3)
def ell(cx, cy, rx, ry, z, n=12): return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n), z) for i in range(n)]
def slab(x0, x1, y0, y1, z0, z1, c=0.0008):
    """Block out of the wall from z0 to z1 with a chamfer c in front and at the corners."""
    def oct(e, z): a, b, p, q = x0 + e, x1 - e, y0 + e, y1 - e; return [(b, p + c, z), (b, q - c, z), (b - c, q, z), (a + c, q, z), (a, q - c, z), (a, p + c, z), (a + c, p, z), (b - c, p, z)]
    return [oct(0, z0), oct(0, z1 - c), oct(c, z1)]
def along(path, radii, n=6):
    """Rings around a way, for wires and legs."""
    P = [np.asarray(p, float) for p in path]; out = []; e = None
    for i, (p, r) in enumerate(zip(P, radii)):
        t = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); e = unit(np.cross((0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0), t)) if e is None else unit(e - t * np.dot(e, t)); f = np.cross(t, e); out.append([p + r * (math.cos(a) * e + math.sin(a) * f) for a in (2 * math.pi * k / n for k in range(n))])
    return out
def rounded(path, r=0.012, k=3):
    """Corners of a cable become small bends."""
    P = [np.asarray(p, float) for p in path]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); d = min(r, lu * 0.45, lv * 0.45)
        if np.dot(u, v) / max(lu * lv, 1e-9) < -0.985: out.append(b); continue
        p, q = b + u / lu * d, b + v / lv * d; out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in (i / k for i in range(k + 1))]
    return out + [P[-1]]

def _cable(s, b, M, o): P = rounded(np.asarray(b["pts"], float).reshape(-1, 3)); s.loft(b.get("cell", "sw_painted"), along(P, [b["r"]] * len(P)), I3)
def _clip(s, b, M, o):
    """Nail clip: a small saddle over the cable, its nail above."""
    r = b.get("r", 0.0021); c = b.get("cell", "sw_white"); s.loft(c, slab(-0.0032, 0.0032, -r - 0.0012, r + 0.0055, 0, 2 * r + 0.0013), M, (False, True), o); y = r + 0.0032; z = 2 * r + 0.0013
    s.loft("sw_zinc", [ell(0, y, 0.0017, 0.0017, z, 8), ell(0, y, 0.0017, 0.0017, z + 0.0007, 8), ell(0, y, 0.0010, 0.0010, z + 0.0011, 8)], M, (False, True), o)
def _nail(s, b, M, o):
    """Forgotten nail, stands L out of the wall, tipped up a little, head bent by the hammer."""
    L = b.get("L", 0.013); c = b.get("cell", "sw_zinc"); t = math.tan(math.radians(b.get("tip", 9.0))); at = lambda z, r: ell(0, z * t, r, r, z, 8); s.loft(c, [at(-0.002, 0.00105), at(L - 0.0009, 0.00105)], M, (False, False), o); s.loft(c, [at(L - 0.0010, 0.0026), at(L - 0.0002, 0.0029), at(L, 0.0024)], M, (True, True), o)
def _pin(s, b, M, o):
    """Push pin, its paper is gone."""
    c = b.get("cell", "sw_blue"); s.loft("sw_zinc", [ell(0, 0, 0.0005, 0.0005, -0.001, 6), ell(0, 0, 0.0005, 0.0005, 0.004, 6)], M, (False, False), o); s.loft(c, [ell(0, 0, r, r, z, 10) for r, z in ((0.0046, 0.0035), (0.0048, 0.0048), (0.0029, 0.0062), (0.0026, 0.0120), (0.0042, 0.0140), (0.0040, 0.0152), (0.0024, 0.0160))], M, (True, True), o)
def _safety(s, b, M, o):
    """Child safety plug: oval cap with a finger notch, 34 x 25 mm, 3 mm thick."""
    c = b.get("cell", "sw_yellowed"); s.loft(c, [ell(0, 0, 0.0170, 0.0126, 0, 20), ell(0, 0, 0.0170, 0.0126, 0.0018, 20), ell(0, 0, 0.0158, 0.0114, 0.0030, 20)], M, (False, True), o); s.loft(c, slab(-0.0060, 0.0060, -0.0106, -0.0082, 0.0024, 0.0048, 0.0005), M, (False, True), o)
def _raceway(s, b, M, o):
    """Cable cover 20 x 11 mm, stands along y from 0 to L, lid seam on both sides, end cap below."""
    L, w = b["L"], 0.010; s.loft("sw_white", [[(x, y, z) for x, z in ((-w, 0), (-w, 0.0104), (-w + 0.0008, 0.0112), (w - 0.0008, 0.0112), (w, 0.0104), (w, 0))] for y in (0.004, L)], M, (True, True), o)
    s.loft("sw_white", slab(-w - 0.0008, w + 0.0008, 0, 0.022, 0, 0.0120), M, (False, True), o)
    for x in (-1, 1): s.mark_line(M, o, x * (w + 0.0002), L)
def _box(s, b, M, o):
    """Small surface box: telephone jack, door bell button."""
    w, h, d = b["size"]; s.loft(b.get("cell", "sw_yellowed"), slab(-w / 2, w / 2, -h / 2, h / 2, 0, d, 0.0016), M, (False, True), o)
    if b.get("button"): s.loft(b["button"], [ell(0, 0.004, 0.0085, 0.0085, d - 0.0002, 14), ell(0, 0.004, 0.0085, 0.0085, d + 0.0014, 14), ell(0, 0.004, 0.0074, 0.0074, d + 0.0022, 14)], M, (False, True), o)
    else: s.loft("sw_black", slab(-0.0058, 0.0058, -h / 2 + 0.0035, -h / 2 + 0.0105, d - 0.0008, d + 0.0002, 0.0002), M, (False, True), o)
def _wax(s, b, M, o):
    """Candle wax: one big drop and two that jumped."""
    for x, y, r, h in ((0, 0, 0.0068, 0.0017), (0.0125, 0.0052, 0.0034, 0.0011), (0.0092, -0.0088, 0.0021, 0.0008)): s.loft("sw_wax", [ell(x, y, r * k, r * k * 0.9, z * h, 12) for k, z in ((1, 0), (0.94, 0.55), (0.72, 0.90), (0.36, 1.0))], M, (False, True), o)
def _felt(s, b, M, o):
    r = b.get("r", 0.0125); s.loft("sw_felt", [ell(0, 0, r, r, 0, 16), ell(0, 0, r * 1.01, r * 1.01, 0.0018, 16), ell(0, 0, r * 0.95, r * 0.95, 0.0027, 16)], M, (True, True), o)
def _fly(s, b, M, o):
    """Dead house fly on its back, 7 mm, head to +x, legs folded over the belly, the wings under it."""
    k = b.get("k", 1.0); T = lambda P: [np.asarray(p, float) * k / 1000 for p in P]; body = lambda x, l, r, z, m=(0.35, 0.80, 1.0, 0.86, 0.42): [T([(x + l * t, r * q * math.cos(a), z + r * q * 0.92 * math.sin(a)) for a in (2 * math.pi * i / 8 for i in range(8))]) for t, q in zip((-1, -0.62, 0, 0.62, 1), m)]
    s.loft("sw_fly", body(-1.9, 2.1, 1.40, 1.30), M, (True, True), o); s.loft("sw_fly", body(1.0, 1.35, 1.28, 1.22, (0.55, 0.90, 1, 0.9, 0.55)), M, (True, True), o); s.loft("sw_black", body(2.85, 0.62, 1.02, 1.20, (0.6, 0.95, 1, 0.9, 0.55)), M, (True, True), o)
    for i, (x, dx) in enumerate(((1.8, 0.9), (1.0, 0.1), (0.2, -1.0))):
        for q in (-1, 1): s.loft("sw_fly", along(T([(x, 0.45 * q, 2.1), (x + dx * 0.7, (1.35 + 0.1 * i) * q, 3.0), (x + dx * 0.4, 0.35 * q, 3.6 - 0.2 * i)]), [0.00013 * k, 0.00011 * k, 0.00006 * k], 3), M, (False, False), o)
    for q in (-1, 1): # wings: root at the chest, spread 24 degrees, 0.12 mm over the sill
        a = math.radians(180 - 24 * q); d, e = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); r = np.array([1.2, 0.5 * q, 0.12]); s.mark("wing", 2, 2, np.array(T([r - e * 1.6, r + d * 6.4 - e * 1.6, r + e * 1.6, r + d * 6.4 + e * 1.6])) @ M + o)
def _hook(s, b, M, o):
    """Brass cup hook, 7/8 inch, screwed into a wall or a casing. j: in a ceiling or below a board, then it goes down first."""
    c = b.get("cell", "sw_brass"); s.loft(c, [ell(0, 0, 0.0050, 0.0050, 0, 12), ell(0, 0, 0.0050, 0.0050, 0.0010, 12), ell(0, 0, 0.0034, 0.0034, 0.0018, 12)], M, (False, True), o)
    P = [(0, 0, 0.001), (0, 0, 0.010), (0, 0.0035, 0.0165), (0, 0.0100, 0.0190), (0, 0.0160, 0.0155), (0, 0.0170, 0.0085)] if b.get("j") else [(0, 0, 0.0010), (0, 0, 0.0070), (0, -0.0040, 0.0110), (0, -0.0105, 0.0125), (0, -0.0150, 0.0170), (0, -0.0140, 0.0230), (0, -0.0085, 0.0262), (0, -0.0030, 0.0255)]
    s.loft(c, along(P, [0.0011] * len(P)), M, (False, True), o)
def _staple(s, b, M, o):
    """Staple of a garland, 10 mm. shred: a bit of green plastic is still in it."""
    P = [(-0.0050, 0, -0.0008), (-0.0050, 0, 0.0011), (0.0050, 0, 0.0014), (0.0050, 0, -0.0008)]; s.loft("sw_zinc", along(P, [0.00045] * 4, 4), M, (False, False), o)
    if b.get("shred"): s.loft("sw_green", along([(0.0002, 0.0028, 0.0006), (0.0012, -0.0004, 0.0007), (0.0030, -0.0042, 0.0014), (0.0026, -0.0085, 0.0010)], [0.0003, 0.0005, 0.0004, 0.0002], 4), M, (True, True), o)
def _anchor(s, b, M, o):
    """Plastic wall anchor, its screw is gone: a flat rim with a hole."""
    s.loft(b.get("cell", "sw_yellowed"), [ell(0, 0, 0.0043, 0.0043, 0, 10), ell(0, 0, 0.0043, 0.0043, 0.0006, 10), ell(0, 0, 0.0038, 0.0038, 0.0009, 10)], M, (False, True), o); s.loft("sw_black", [ell(0, 0, 0.0021, 0.0021, 0.0006, 8), ell(0, 0, 0.0021, 0.0021, 0.0010, 8)], M, (False, True), o)
def _screw(s, b, M, o):
    """Drywall screw that stands out by L, cross slot."""
    L = b.get("L", 0.006); c = b.get("cell", "sw_black"); s.loft(c, [ell(0, 0, 0.0018, 0.0018, -0.001, 8), ell(0, 0, 0.0018, 0.0018, L - 0.0024, 8), ell(0, 0, 0.0042, 0.0042, L - 0.0003, 8), ell(0, 0, 0.0040, 0.0040, L, 8)], M, (False, True), o)
    for w, h in ((0.0023, 0.0005), (0.0005, 0.0023)): s.loft("sw_zinc", slab(-w, w, -h, h, L - 0.0002, L + 0.00008, 0.0001), M, (False, True), o)
def _plate(s, b, M, o):
    """Cover plate 70 x 115 mm with two screws. coax: with the thread of the old television line."""
    c = b.get("cell", "sw_yellowed"); s.loft(c, slab(-0.0350, 0.0350, -0.0575, 0.0575, 0, 0.0050, 0.0022), M, (False, True), o)
    for y in (-0.0417, 0.0417): s.loft(c, [ell(0, y, 0.0034, 0.0034, 0.0048, 10), ell(0, y, 0.0034, 0.0034, 0.0056, 10), ell(0, y, 0.0024, 0.0024, 0.0061, 10)], M, (False, True), o)
    if b.get("coax"): s.loft("sw_zinc", [ell(0, 0, 0.0064, 0.0064, 0.0048, 6), ell(0, 0, 0.0064, 0.0064, 0.0074, 6)], M, (False, True), o); s.loft("sw_zinc", [ell(0, 0, 0.0047, 0.0047, 0.0072, 12), ell(0, 0, 0.0047, 0.0047, 0.0135, 12)], M, (False, True), o); s.loft("sw_white", [ell(0, 0, 0.0033, 0.0033, 0.0134, 10), ell(0, 0, 0.0033, 0.0033, 0.0138, 10)], M, (False, True), o)
def _lady(s, b, M, o):
    """Lady beetle of the kind that comes in every October and is found on the sill in spring, 7 mm, head to +x."""
    a, q, h = 0.0035, 0.0028, 0.0029; s.loft("sw_lady", [ell(0, 0, a * k, q * k, h * z, 12) for k, z in ((0.93, 0), (1, 0.18), (0.88, 0.52), (0.60, 0.82), (0.24, 0.98))], M, (False, True), o); s.loft("sw_black", [ell(0.0034, 0, 0.0013 * k, 0.0015 * k, 0.0017 * z, 8) for k, z in ((0.8, 0), (1, 0.4), (0.5, 1))], M, (False, True), o)
    for x, y in ((-0.0008, 0.0013), (-0.0009, -0.0013), (0.0013, 0.0011), (0.0012, -0.0012), (-0.0023, 0.0002)): z = h * math.sqrt(1 - (x / a) ** 2 - (y / q) ** 2); s.loft("sw_black", [ell(x, y, 0.0005, 0.0005, z - 0.0007, 6), ell(x, y, 0.0005, 0.0005, z + 0.0002, 6)], M, (False, True), o)
def _bead(s, b, M, o):
    """Seed bead of a bracelet, 2.4 mm, wedged into the bevel of a floor joint."""
    r = 0.0012; s.loft(b.get("cell", "sw_teal"), [ell(0, 0, r * math.cos(a), r * math.cos(a), 0.0009 + r * math.sin(a), 8) for a in (-0.85, -0.3, 0.3, 0.85)], M, (True, True), o)
def _lclip(s, b, M, o):
    """Glued clip of a string of lights."""
    s.loft("sw_white", slab(-0.0050, 0.0050, -0.0070, 0.0070, 0, 0.0014, 0.0005), M, (False, True), o); s.loft("sw_white", slab(-0.0026, 0.0026, -0.0040, 0.0008, 0.0012, 0.0054, 0.0007), M, (False, True), o)
def _tack(s, b, M, o): """Brass thumb tack. scrap: the corner of a paper is still under it."""; (_scrap(s, b, M, o) if b.get("scrap") else None); s.loft("sw_brass", [ell(0, 0, r, r, z, 12) for r, z in ((0.0050, 0.0004), (0.0049, 0.0008), (0.0036, 0.0015), (0.0014, 0.0018))], M, (True, True), o)
def _scrap(s, b, M, o): P = [(-0.0085, 0.0070), (-0.0092, -0.0020), (-0.0035, -0.0068), (0.0040, -0.0038), (0.0078, 0.0062)]; s.loft(b.get("paper", "sw_white"), [[(x, y, 0.0001) for x, y in P], [(x, y, 0.0004) for x, y in P]], M, (False, True), o)

# loose things, closed on all sides because one can turn them in the hand: name, mass, physics material
def _loose_plug(s):
    """Child safety plug beside its outlet: it lies on its cap, the two prongs look up."""
    s.loft("sw_yellowed", [ell(0, 0, 0.0158, 0.0114, 0, 20), ell(0, 0, 0.0170, 0.0126, 0.0012, 20), ell(0, 0, 0.0170, 0.0126, 0.0030, 20)], I3)
    for x in (-0.00635, 0.00635): s.loft("sw_yellowed", slab(x - 0.0007, x + 0.0007, -0.0031, 0.0031, 0.0029, 0.0165, 0.0003), I3)
def _loose_clip(s):
    """Nail clip that let go of its cable: lies on its side, nail along the floor."""
    M = np.array([(0, 0, 1), (1, 0, 0), (0, 1, 0)], float); o = np.array([0, 0, 0.0032]); r = 0.0021; s.loft("sw_white", slab(-0.0032, 0.0032, -r - 0.0012, r + 0.0055, 0, 2 * r + 0.0013), M, (True, True), o); y = r + 0.0032
    s.loft("sw_zinc", [ell(0, y, q, q, z, 8) for q, z in ((0.0002, -0.0135), (0.0007, -0.0115), (0.0007, 2 * r + 0.0012), (0.0017, 2 * r + 0.0013), (0.0017, 2 * r + 0.0020), (0.0010, 2 * r + 0.0024))], M, (True, True), o)
LOOSE = {"plug": (_loose_plug, "outlet plug cover", 0.004, "plastic"), "clip": (_loose_clip, "cable clip", 0.002, "plastic")}
KINDS = {"hook": _hook, "staple": _staple, "anchor": _anchor, "screw": _screw, "plate": _plate, "lady": _lady, "bead": _bead, "lclip": _lclip, "tack": _tack,
         "cable": _cable, "clip": _clip, "nail": _nail, "pin": _pin, "safety": _safety, "raceway": _raceway, "box": _box, "wax": _wax, "felt": _felt, "fly": _fly}

def _line(self, M, o, x, L):
    """Seam between channel and lid of the cable cover: a dark hair line, 0.5 mm."""
    q = 1 if x > 0 else -1; P = np.array([(x, 0.022, 0.0034), (x, 0.022, 0.0039), (x, L, 0.0034), (x, L, 0.0039)]); P = P if q < 0 else P[[1, 0, 3, 2]]; c = cells()["sw_zinc"]; S = 2048.0; a = ((c["x"] + c["w"] / 2) / S, 1 - (c["y"] + c["h"] / 2) / S)
    self.add("dtr_bits", P @ M + o, [[0, 1, 3, 2]], [a] * 4)
Soup.mark_line = _line

def on_leaf(ctx, leaf, marks, T=0.035, y=0.0):
    """For the owner of the doors (openings.py): marks that ride with a leaf. leaf = its object, marks = [(cell, x, z, side, roll, s)] in the leaf's own axes, side -1 or 1 = the face at y - T/2 or y + T/2."""
    s = Soup()
    for cell, x, z, side, roll, k in marks:
        n = (0, side, 0); r, u, n = frame(n, None, roll); mm = cells()[cell]["mm"]; a, b = mm[0] * k / 2000, mm[1] * k / 2000; p = np.array([x, y + side * (T / 2 + LIFT), z]); s.mark(cell, 2, 2, [p - r * a - u * b, p + r * a - u * b, p - r * a + u * b, p + r * a + u * b])
    s.meshes(ctx, leaf)

# ------------------------------------------------------------------ the asset
def build(ctx, seed=0, kind="sheet", marks=(), bits=(), bit="plug"):
    root = ctx.root("traces"); s = Soup()
    if kind == "sheet":
        x = y = row = 0.0
        for n, c in sorted(cells().items(), key=lambda q: -q[1]["mm"][1]):
            w, h = c["mm"][0] / 1000, c["mm"][1] / 1000
            if x + w > 1.9: x, y, row = 0.0, y + row + 0.02, 0.0
            s.mark(n, 2, 2, [(x - 0.95, y - 0.58, LIFT), (x + w - 0.95, y - 0.58, LIFT), (x - 0.95, y + h - 0.58, LIFT), (x + w - 0.95, y + h - 0.58, LIFT)]); x += w + 0.02; row = max(row, h)
    if kind == "demo":
        d = Sheet("f1_foyer", (0, 0, 0)); N = (0, -1, 0)                          # a piece of wall at y = 0, looks to the front
        for i, n in enumerate(("hm_n6", "hm_t6", "dent_lever", "fill_a", "fill_b", "hole_chip", "tape_a", "rip", "st_ball", "crayon")): d.face(n, (-0.42 + 0.21 * (i % 5) if i < 9 else 0.0, 0, 0.55 - 0.16 * (i // 5) if i < 9 else 0.18), N, 3 * i - 9)
        for i, (n, k) in enumerate((("nail", {}), ("pin", {}), ("safety", {}), ("clip", {}), ("box", {"size": [0.045, 0.045, 0.018]}), ("wax", {}), ("felt", {}), ("fly", {}))): d.bit(n, (-0.42 + 0.12 * i, 0, 0.75), N, **k)
        for i, (n, k) in enumerate((("hook", {}), ("staple", {"shred": True}), ("anchor", {}), ("screw", {}), ("plate", {"coax": True}), ("lady", {}), ("bead", {}), ("lclip", {}), ("tack", {"scrap": True}))): d.bit(n, (-0.42 + 0.10 * i, 0, 0.90), N, **k)
        d.bit("raceway", (0.55, 0, 0.05), N, L=0.70); marks, bits = d.marks, d.bits
    if kind == "felt":
        _felt(s, {}, I3, np.array([0, 0, 0.0])); s.meshes(ctx, root); ctx.hs(root, {"prop": True, "mass": 0.002, "mat": "fabric", "collider": "hull", "name": "felt pad"}); return root
    if kind == "loose": f, name, mass, mat = LOOSE[bit]; f(s); s.meshes(ctx, root); ctx.hs(root, {"prop": True, "mass": mass, "mat": mat, "collider": "hull", "name": name}); return root
    for cell, nu, nv, P, flip in marks: s.mark(cell, nu, nv, P, flip)
    for b in bits: KINDS[b["kind"]](s, b, np.array(b.get("R", [1, 0, 0, 0, 1, 0, 0, 0, 1]), float).reshape(3, 3), np.array(b.get("at", (0, 0, 0)), float))
    s.meshes(ctx, root); return root
