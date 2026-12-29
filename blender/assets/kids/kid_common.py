"""Shared helper of the pack kids (lane C, topic kid). K = the kit of small_home (cook/lanes/D/small_home.md) plus my two picture sheets.

k.c(o, "kred") a plain colour of kid_atlas, k.c(o, "brickred") one of shm_print (small_home); k.pic / k.wrap take my cells by name ("bildo", "book_bugs", "f_A") or theirs. One object may mix sheets, every part has one.
Wood that shows its grain uses kid_beech with metre UVs (k.beech), painted furniture kid_paint. Units metres, things stand on z = 0 and are lifted by GAP (k.prop does it).
Cells: assets-src/generated/kid/atlas.json. Everything is deterministic: seeds go through random.Random."""
import json, math, os, sys
import numpy as np
import bmesh, bpy
import hl
for _d in ("living", "small", "bedroom"):
    _p = f"{hl.ROOT}/blender/assets/{_d}"
    if _p not in sys.path: sys.path.append(_p)
import small_home_common as sh
from small_home_common import *  # noqa: F401,F403  (coords, set_coords, bake, pose, rest, press, center, loops, uv_get, uv_set, loft, sheet, blob, ribbon, softbox, np_mesh, join_at, noise, thin, carton, RAD, GAP, RECT, Matrix, Vector)
from small_home_common import Kit, RECT
from living_common import board_top, leg  # noqa: F401

GEN = f"{hl.ROOT}/assets-src/generated/kid"
with open(f"{GEN}/atlas.json", encoding="utf-8") as _f: SHEET = json.load(_f)
MINE = {}
for _n, _c in SHEET["cells"].items():
    _S, _e = _c["S"], 0.75                                                       # three quarters of a pixel inside the cell
    RECT[_n] = ((_c["x"] + _e) / _S, 1 - (_c["y"] + _c["h"] - _e) / _S, (_c["x"] + _c["w"] - _e) / _S, 1 - (_c["y"] + _e) / _S); MINE[_n] = {"atlas": "kid_atlas", "print": "kid_print", "ink": "kid_ink"}[_c["sheet"]]
BOOKS = SHEET["books"]
def mm(cell): return [v / 1000 for v in SHEET["cells"][cell]["mm"]]

class K(Kit):
    def __init__(self, ctx, seed=0): super().__init__(ctx, seed); self.other = self.sheet
    def _of(self, name): self.sheet = self.ctx.mat(MINE[name]) if name in MINE else self.other
    def c(self, o, name, faces=None): self._of("c_" + name); return super().c(o, name, faces)
    def pic(self, o, name, *a, **k): self._of(name); return super().pic(o, name, *a, **k)
    def wrap(self, o, name, *a, **k): self._of(name); return super().wrap(o, name, *a, **k)
    def scrap(self, o, name, *a, **k): self._of(name); return super().scrap(o, name, *a, **k)
    def both(self, o, base, name, look, **k):
        """Colour everywhere, a picture on the faces that look along `look`. base and name have to lie on the same sheet."""
        return self.pic(self.c(o, base), name, look, **k)
    def m_(self, o, mat): o.data.materials.clear(); o.data.materials.append(self.ctx.mat(mat)); return o
    def beech(self, o, seed=0):
        """Natural wood: keeps the metre UVs of the shape (grain along V), moved to another place of the picture."""
        self.m_(o, "kid_beech"); uv = uv_get(o); r = random.Random(seed * 31 + self.seed * 7 + 3); return uv_set(o, uv + [r.random(), r.random()])
    def tri(self, o, n):
        """Not more than n triangles."""
        t = hl.tris(o)
        if t > n: m = o.modifiers.new("d", "DECIMATE"); m.ratio = n / t; hl.apply_mods(o)
        return o
    def one(self, root, parts, name, mass, mat, label=None, collider="hull", cols=(), lift=True, **more):
        """Loose thing from finished parts: joined, set down on GAP, colliders, prop data."""
        o = hl.join([bake(p) for p in parts], name) if len(parts) > 1 else bake(parts[0])
        if lift: o.data.transform(Matrix.Translation((0, 0, GAP - coords(o)[:, 2].min()))); o.data.update()
        join_at([o], name + "_body", root); self.cols(root, *cols); return self.prop(root, mass, mat, label or name, "compound" if cols else collider, **more)
    def tub(self, root, w, d, h, t=0.004, floor=0.004, z=0.0, slope=0.0):
        """Colliders of an open box: floor and four walls. slope: the walls lean out (metres over the height)."""
        a = math.degrees(math.atan2(slope, h)); self.cols(root, ((w, d, floor), (0, 0, z + floor / 2)))
        for s in (-1, 1): self.cols(root, ((t, d + slope, h), (s * ((w - t) / 2 + slope / 2), 0, z + h / 2), (0, s * a, 0)), ((w + slope, t, h), (0, s * ((d - t) / 2 + slope / 2), z + h / 2), (-s * a, 0, 0)))

def assembler(table, prefix=""):
    """build() of a module with several kinds: every function gets (ctx, k, root, **params)."""
    def build(ctx, seed=0, kind=None, **p): kind = kind or next(iter(table)); return table[kind](ctx, K(ctx, seed), ctx.root(prefix + kind), **p)
    return build

# ------------------------------------------------------------------ bodies grown out of ellipsoids (plush, plastic animals)
def grow(name, E, voxel=0.005, melt=9, tris=3000, soft=0.6):
    """E: [(centre, radii) or (centre, radii, (rx, ry, rz) degrees)] or ("limb", [(point, radius), ...]): melted into one skin (voxel remesh, smoothing), like toys.bear."""
    P = []
    for e in E:
        if e[0] == "limb":
            pts = e[1]
            for (a, ra), (b, rb) in zip(pts, pts[1:]):
                a, b = Vector(a), Vector(b); n = max(2, int((b - a).length / (0.45 * min(ra, rb))) + 1)
                for i in range(n): q = i / (n - 1); P.append(hl.sphere("e", ra + (rb - ra) * q, tuple(a.lerp(b, q)), None, None, 14))
        else:
            o = hl.sphere("e", 1, (0, 0, 0), None, None, 20, e[1]); bake(o)
            if len(e) > 2: o.data.transform(Matrix.Rotation(RAD(e[2][2]), 4, "Z") @ Matrix.Rotation(RAD(e[2][1]), 4, "Y") @ Matrix.Rotation(RAD(e[2][0]), 4, "X"))
            o.data.transform(Matrix.Translation(e[0])); o.data.update(); P.append(o)
    o = bake(hl.join(P, name)); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; hl.apply_mods(o); m = o.modifiers.new("s", "SMOOTH"); m.factor = soft; m.iterations = melt; hl.apply_mods(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris / max(1, hl.tris(o))); hl.apply_mods(o); hl.smooth(o, 180); return o

def tree(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([tuple(p) for p in coords(o)], [tuple(p.vertices) for p in o.data.polygons])

def stick(bvh, p, d):
    """Where a ray from p along d meets the skin (p itself when it misses)."""
    h = bvh.ray_cast(Vector(p), Vector(d).normalized()); return h[0] or Vector(p)

# ------------------------------------------------------------------ paper
def leaf(k, name, w, h, front, back="c_kpaper", curl=0.004, corner=1, t=0.00025, nx=10, ny=12, seed=0, fold=None, sub=(0, 0, 1, 1)):
    """Sheet lying on the table, x right, y up the page, print on top. curl: height of the lifted corner (corner 0..3 anticlockwise from the lower left). fold: (axis, position 0..1, height) = a ridge from having been folded."""
    X, Y = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, ny + 1)); sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[corner % 4]; q = np.clip(X * sx * 0.62 + Y * sy * 0.62 - 0.35, 0, 1) ** 2 / 0.79
    Z = curl * q + 0.0009 * np.maximum(0, noise(np.stack([X.ravel() * 2, Y.ravel() * 2, 0 * X.ravel() + seed], 1), 1, seed + 1)).reshape(X.shape)
    if fold: a = X if fold[0] == "x" else Y; Z = Z + fold[2] * np.maximum(0, 1 - np.abs(a - (fold[1] * 2 - 1)) * (w if fold[0] == "x" else h) / 2 / 0.045)
    o = sheet(name, np.stack([X * w / 2, Y * h / 2, Z], 2), t=t, angle=60, side=1); fm = MINE.get(front); same = fm == MINE.get(back); 
    if same: k.c(o, back[2:]) if back.startswith("c_") else k.pic(o, back, "-z", faces=lambda n, c: n[:, 2] <= 0.3)
    else: k.pic(o, "blank", "z", rect=(-w / 2, w / 2, -h / 2, h / 2), faces=lambda n, c: np.ones(len(n), bool))
    return k.pic(o, front, "z", rect=(-w / 2, w / 2, -h / 2, h / 2), faces=lambda n, c: n[:, 2] > 0.3, sub=sub)

def decal(k, cell, w, h, at, look="-y", turn=0.0, oval=True):
    """Sticker or plaster on a flat board: at = its middle on the surface, look = where the board faces (-y, y, x, -x, z), turn = degrees anticlockwise. Stands 0.5 mm proud."""
    o = bake(hl.extrude("decal", hl.circle(w / 2, 14, h / 2) if oval else hl.rounded_rect(w, h, min(w, h) * 0.48, 3), 0.0006, (0, 0, -0.0001), None, None, 0, 1)); k.pic(o, cell, "z", rect=(-w / 2, w / 2, -h / 2, h / 2), faces=lambda n, c: np.ones(len(n), bool))
    M = Matrix.Rotation(RAD(turn), 4, "Z")
    if look != "z": M = Matrix.Rotation(RAD({"-y": 0, "x": 90, "y": 180, "-x": -90}[look]), 4, "Z") @ Matrix.Rotation(RAD(90), 4, "X") @ M
    o.data.transform(Matrix.Translation(at) @ M); o.data.update(); return o

# ------------------------------------------------------------------ furniture parts
def panel(name, size, at, mat, grain="long", seed=0, bev=0.0014, rot=(0, 0, 0)): return hl.box(name, size, at, mat, None, bev, 2, rot, "center", grain, seed=seed)

def ball_knob(mat, at=(0, 0, 0), r=0.0165):
    """Turned wooden knob, its foot on the plane y = at[1], 29 mm deep."""
    return hl.lathe("knob", [(0, 0), (0.0085, 0), (0.0088, 0.0010), (0.0070, 0.0040), (0.0066, 0.0085), (0.0095, 0.0115), (r * 0.86, 0.0150), (r, 0.0200), (r * 0.94, 0.0245), (r * 0.66, 0.0278), (0, 0.0290)], at, mat, None, 24, axis="y", steps=2, smooth_profile=False)

BOX_T, FRONT_T = 0.012, 0.016
def drawer(k, root, name, w, h, depth, at, front, box, travel, label, knobs=(0.0,), knob="kid_beech", seed=0, feel="drawer_old"):
    """Inset drawer of plain furniture. Front w x h, its outer face at y = at[1]; box behind it to `depth`. Upper side of the bottom: drawer_floor(at z, h)."""
    ctx = k.ctx; bw, bh = w - 0.024, h - 0.040; zb = -h / 2 + 0.014 + bh / 2; y0, y1 = FRONT_T, depth; F, B = ctx.mat(front), ctx.mat(box); P = [panel("front", (w, FRONT_T, h), (0, FRONT_T / 2, 0), F, "x", seed, 0.0018)]
    for s in (-1, 1): P.append(panel("side", (BOX_T, y1 - y0, bh), (s * (bw - BOX_T) / 2, (y0 + y1) / 2, zb), B, "y", seed + 3 + s, 0.001))
    P.append(panel("back", (bw - 2 * BOX_T, BOX_T, bh - 0.012), (0, y1 - BOX_T / 2, zb), B, "x", seed + 5, 0.001)); P.append(panel("bottom", (bw - 2 * BOX_T + 0.002, y1 - y0 - BOX_T, 0.005), (0, (y0 + y1 - BOX_T) / 2, zb - bh / 2 + 0.0085), B, "y", seed + 6, 0.0))
    P += [ball_knob(ctx.mat(knob), (x, 0, 0)) for x in knobs]; o = join_at(P, name, root, at); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label, "feel": feel}); z = zb - bh / 2
    ctx.col(o, (w, FRONT_T, h), (0, FRONT_T / 2, 0)); ctx.col(o, (bw, y1 - y0, 0.011), (0, (y0 + y1) / 2, z + 0.0055)); ctx.col(o, (bw, BOX_T, bh), (0, y1 - BOX_T / 2, zb))
    for s in (-1, 1): ctx.col(o, (BOX_T, y1 - y0, bh), (s * (bw - BOX_T) / 2, (y0 + y1) / 2, zb))
    return o

def drawer_floor(z, h): return z - h / 2 + 0.014 + 0.011
