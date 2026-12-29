"""Drawing kit of the lk_* modules (cook/lanes/D/life_kid_loft.md): the kit of the closets (hall_kit) plus one more picture sheet.

Cells: "#name" = my sheet matt (assets-src/generated/d_life_kid_loft/atlas.json, material lk_sheet), "=name" = the same cell under varnish (lk_gloss), "$name" = ins_atlas, "name" = dt_atlas, "@name" = any normal material with metre UVs.
Sheets of paper: Kit.paper(). Origin = middle of the footprint, everything stands 0.5 mm above z = 0 (Kit.done does it). Not called *_common.py on purpose (that would rebuild the whole pack small)."""
import json, math, random, sys
import hl
_d = f"{hl.ROOT}/blender/assets/closet"
if _d not in sys.path: sys.path.append(_d)
import numpy as np                                     # noqa: E402
import hall_kit as hk                                  # noqa: E402
from hall_kit import LIFT, get_co, noise, np_mesh, ring_xy, set_co, st      # noqa: E402,F401  (the modules take them from here)
from mathutils import Matrix, Vector                   # noqa: E402,F401

GEN = f"{hl.ROOT}/assets-src/generated/d_life_kid_loft/atlas.json"
_sheet = {}

def sheet():
    if not _sheet:
        with open(GEN, encoding="utf-8") as f: _sheet.update(json.load(f))
    return _sheet

def mm(cell):
    """Real size of a picture in metres (width, height)."""
    a, b = sheet()["cells"][cell]["mm"]; return a / 1000, b / 1000

def to_lk(o, name, mode="fold", seed=0, turn=False, scale=1.0):
    """fold: metre UVs mirrored into the cell (carton, wood), fit: once along the cell, cover: UV 0-1 = the whole picture. Half a pixel stays free at the edges."""
    A = sheet(); c = A["cells"][name]; S = A["size"]; uv = st.get_uv(o); r = random.Random(hl.stable(name, seed, mod=99991))
    if turn: uv = uv[:, ::-1]
    if mode != "cover":
        W, H = c["mm"][0] / 1000, c["mm"][1] / 1000; uv = uv * scale
        if mode == "fit": lo = uv.min(0); e = np.maximum(uv.max(0) - lo, 1e-6); q = np.minimum(1.0, np.array([W, H]) / e); uv = ((uv - lo) * q + np.array([r.random(), r.random()]) * np.maximum(np.array([W, H]) - e * q, 0)) / [W, H]
        else: q = (uv / [W, H] + [r.uniform(0, 2), r.uniform(0, 2)]) % 2.0; uv = np.where(q > 1, 2 - q, q)
    uv = 0.003 + np.clip(uv, 0, 1) * 0.994
    st.set_uv(o, np.stack([(c["x"] + uv[:, 0] * c["w"]) / S, 1 - (c["y"] + (1 - uv[:, 1]) * c["h"]) / S], 1)); return o

class Kit(hk.Kit):
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        if cell[0] not in "#=": return super().keep(o, cell, mode, turn, scale, dens)
        st.bake(o); self._n += 1; o.data.materials.clear(); o.data.materials.append(self.ctx.mat("lk_sheet" if cell[0] == "#" else "lk_gloss")); to_lk(o, cell[1:], mode, self.seed * 31 + self._n, turn, scale)
        for p in o.data.polygons: p.material_index = 0
        self.parts.append(o); self.weights.append((1.0 if dens is None else dens) * 1000); return o

    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)

    def size_of(self, cell): return mm(cell[1:]) if cell[0] in "#=" else super().size_of(cell)

    def paper(self, cell, back="#white", w=None, curl=0.0, corner=2, fold=None, wave=0.0006, nx=8, ny=10, t=0.00024):
        """A written sheet that lies: x to the right, y up the page, picture up. w: other width than drawn. curl: height of the lifted corner (0..3 anticlockwise from the lower left). fold: (axis "x" or "y", position 0..1, height of the ridge)."""
        a, b = self.size_of(cell); q = w / a if w else 1.0; W, H = a * q, b * q; X, Y = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, ny + 1)); sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[corner % 4]
        lift = np.clip(X * sx * 0.62 + Y * sy * 0.62 - 0.35, 0, 1) ** 2 / 0.79; r = self.r; p1, p2 = r.uniform(0, 6), r.uniform(0, 6); Z = curl * lift + wave * (1 + np.sin(X * 2.6 + p1) * np.sin(Y * 3.1 + p2))
        if fold: s = X if fold[0] == "x" else Y; Z = Z + fold[2] * np.maximum(0, 1 - np.abs(s - (fold[1] * 2 - 1)) * (W if fold[0] == "x" else H) / 2 / 0.045)
        return self.grid(cell, np.stack([X * W / 2, Y * H / 2, Z], 2), t, "cover", dens=0.1, back=back)

    def tape(self, cell, at, rot=(0, 0, 0), w=None, sub=1.0):
        """A strip of tape or a sticker on a surface: facing -Y before rot, 0.25 mm in front of it."""
        a, b = self.size_of(cell); q = w / a if w else 1.0; M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X"); n = M.to_3x3() @ Vector((0, -0.00025, 0)); return self.picture(cell, a * q * sub, b * q, tuple(Vector(at) + n), rot)

def assembler(table):
    """build() of a module: kind picks the function, every function gets (kit, **params)."""
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build
